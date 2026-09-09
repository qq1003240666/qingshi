"""统一的定时任务调度脚本（Cron Worker，纯标准库实现，不引入新依赖）。

包含五条定时规则：
0. 每 5 秒：轮询 homepage_audit_tasks，拉取待处理的 ZIP 代码包并处理
   （下载/解压/静态扫描/重打包/入AI pending）
1. 每 10 秒：轮询 homepage_ai_pending 集合，拉取待 AI 审核的个人主页任务并处理
2. 每月 1 号 00:00（当天首个 1 秒窗口内，天然幂等）：批量重置所有用户的
   免费审核配额（audit_free_used=0，audit_free_month=当月）；充值的永久额度保留
3. 每月 1 号 00:00（与 Rule 2 同窗口）：批量重置所有用户 TTS 语音合成用量
   （ai_tts_usage.chars_used=0，month=当月）；接口侧另做月份不一致的懒重置兜底
4. 每周一 00:00：MongoDB 全量备份（mongodump --oplog → tar.gz → 上传 OSS）
5. 每小时整点（避开全量时段）：MongoDB 增量备份（读 oplog.rs → tar.gz → 上传 OSS）

调度机制说明（避免新依赖，不使用 APScheduler/schedule 等第三方库）：
    - 主循环以 1 秒粒度 tick（保证 SIGINT/SIGTERM 响应及时）
    - Rule 1（间隔型）：tick 计数 % 10 == 0 执行一次 AI 审核轮询
    - Rule 2/3（Cron 型）：检测「当前是本月 1 号，且处于 00:00~00:01 窗口，且本月份
      的重置还未执行过」——通过条件 + 内存 last_executed_month + 数据库幂等
      update_many 三重保证，即使重复触发也不会重复写库

使用方式（生产环境建议用 supervisor / systemd 守护）：
    cd backend
    python worker.py

退出：Ctrl+C（会等待当前任务完成后优雅退出）
"""
import os
import sys
import time
import signal
import secrets
import threading
import datetime as _dt
from pathlib import Path

# ---- 让脚本无论从哪个 cwd 启动都能正确 import backend 包 ----
BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
PROJECT_ROOT = BACKEND_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(BACKEND_ROOT)

from utils.logging_utils import setup_logging, get_rotating_file_logger  # noqa: E402
from db.init_mongodb import init_mongodb_collections  # noqa: E402
from modules.homepage.service import (  # noqa: E402
    pull_next_ai_pending,
    run_ai_audit_for_pending_id,
    reset_monthly_audit_quota_for_all,
    pull_next_audit_task,
    run_audit_task,
    HOMEPAGE_AUDIT_TASK_COLLECTION,
    HOMEPAGE_AI_PENDING_COLLECTION,
)
from utils.backup_utils import run_full_backup, run_incremental_backup  # noqa: E402
import config  # noqa: E402

# ---- 初始化 ----
setup_logging()
# 日志同时输出到控制台和 logs/worker.log
logger = get_rotating_file_logger('WORKER', 'worker.log')
logger.info('[WORKER] ============================================')
logger.info('[WORKER] 定时任务调度脚本初始化中...')
logger.info('[WORKER] 初始化 MongoDB 集合...')
init_mongodb_collections()
logger.info('[WORKER] MongoDB 集合初始化完成')
logger.info('[WORKER] 初始化完成，等待启动主循环')
logger.info('[WORKER] ============================================')

WORKER_ID = f'worker_{secrets.token_hex(4)}'
logger.info('[WORKER] Worker ID 已生成 | worker_id=%s', WORKER_ID)

# ---- 定时规则配置 ----
RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS = 5  # 规则0：每 5s 做一次 ZIP 处理轮询（用户提交后尽快开始）
RULE_AI_AUDIT_INTERVAL_SECONDS = 10       # 规则1：每 10s 做一次 AI 审核轮询
RULE_QUOTA_RESET_WINDOW_SECONDS = 60      # 规则2：每月1号 00:00 起 60 秒内的触发窗口

# ---- 优雅退出控制 ----
_shutdown_event = threading.Event()


def _handle_signal(signum, frame):
    signame = signal.Signals(signum).name if hasattr(signal, 'Signals') else str(signum)
    logger.info('[WORKER] 收到退出信号 %s，等待当前任务完成后退出...', signame)
    _shutdown_event.set()


signal.signal(signal.SIGINT, _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


# ============================================================
# 任务 0：每 5 秒一次 —— ZIP 处理轮询（下载/解压/静态扫描/重打包/入AI pending）
# ============================================================
def _task_zip_audit_task_cycle() -> None:
    try:
        pull_result = pull_next_audit_task(WORKER_ID)
    except Exception as err:
        logger.exception('[WORKER] 拉取ZIP处理任务异常: %s', err)
        return

    if not pull_result.get('success'):
        logger.warning('[WORKER] pull_next_audit_task 返回失败: %s', pull_result.get('message', ''))
        return

    task = pull_result.get('data')
    if not task:
        return

    task_id = str(task.get('task_id', '') or '').strip()
    homepage_id = str(task.get('homepage_id', '') or '').strip()
    uid = str(task.get('uid', '') or '').strip()
    logger.info('[WORKER] 抢到ZIP处理任务 | task_id=%s | homepage_id=%s | uid=%s',
                task_id, homepage_id, uid)

    try:
        result = run_audit_task(task_id, WORKER_ID)
        if result.get('success'):
            data = result.get('data') or {}
            final_stage = data.get('final_stage')
            task_status = data.get('status')
            pending_id = data.get('pending_id', '')
            logger.info('[WORKER] ZIP任务完成 | task_id=%s | stage=%s | status=%s | pending_id=%s',
                        task_id, final_stage, task_status, pending_id)
        else:
            logger.warning('[WORKER] ZIP任务处理失败 | task_id=%s | message=%s',
                           task_id, result.get('message', ''))
    except Exception as err:
        logger.exception('[WORKER] 处理ZIP任务发生未捕获异常 | task_id=%s | error=%s',
                         task_id, err)
        # 兜底：把 task 标回 failed，避免永远卡在 processing 等 180s 超时
        try:
            from modules.homepage.service import _mark_audit_task_failed
            _mark_audit_task_failed(task_id, f'未捕获异常: {str(err)[:500]}')
            logger.info('[WORKER] 已兜底标回ZIP任务为 failed 可重试 | task_id=%s', task_id)
        except Exception as err2:
            logger.exception('[WORKER] 兜底写回ZIP任务失败异常: %s', err2)


# ============================================================
# 诊断：DB 里有 pending 但 pull 没拿到时打一条警告（节流 60 秒一次）
# ============================================================
_diag_pending_stuck_last_log_ts = 0.0


def _diag_check_pending_stuck() -> None:
    """检查 DB 里是否仍有 pending/processing 的 AI 审核任务，但本轮 pull 没抢到。
    节流 60 秒打一次，避免刷屏。"""
    global _diag_pending_stuck_last_log_ts
    now = time.time()
    if now - _diag_pending_stuck_last_log_ts < 60:
        return
    _diag_pending_stuck_last_log_ts = now
    try:
        from utils.mongodb_utils import db_operator
        pending_doc = db_operator.find_one(HOMEPAGE_AI_PENDING_COLLECTION, {'status': 'pending'})
        proc_doc = db_operator.find_one(HOMEPAGE_AI_PENDING_COLLECTION, {'status': 'processing'})
        has_pending = bool((pending_doc or {}).get('data'))
        has_processing = bool((proc_doc or {}).get('data'))
        if has_pending or has_processing:
            pending_id = str((pending_doc or {}).get('data', {}).get('pending_id', '?') or '?')
            proc_id = str((proc_doc or {}).get('data', {}).get('pending_id', '?') or '?')
            proc_worker = str((proc_doc or {}).get('data', {}).get('processing_worker_id', '?') or '?')
            logger.warning(
                '[WORKER] 诊断: DB 有未处理任务但本轮 pull 未抢到 | pending=%s(%s) processing=%s(%s,worker=%s)',
                has_pending, pending_id, has_processing, proc_id, proc_worker,
            )
    except Exception as err:
        logger.warning('[WORKER] 诊断检查异常: %s', err)


# ============================================================
# 任务 1：每 10 秒一次 —— AI 审核轮询
# ============================================================
def _task_ai_audit_cycle() -> None:
    try:
        pull_result = pull_next_ai_pending(WORKER_ID)
    except Exception as err:
        logger.exception('[WORKER] 拉取待审核任务异常: %s', err)
        return

    if not pull_result.get('success'):
        logger.warning('[WORKER] pull_next_ai_pending 返回失败: %s', pull_result.get('message', ''))
        return

    task = pull_result.get('data')
    if not task:
        # 诊断：DB 里若仍有 pending/processing 但本轮没抢到，说明 pull 链路有问题
        _diag_check_pending_stuck()
        return

    pending_id = str(task.get('pending_id', '') or '').strip()
    homepage_id = str(task.get('homepage_id', '') or '').strip()
    uid = str(task.get('uid', '') or '').strip()
    logger.info('[WORKER] 抢到审核任务 | pending_id=%s | homepage_id=%s | uid=%s',
                pending_id, homepage_id, uid)

    try:
        result = run_ai_audit_for_pending_id(pending_id, WORKER_ID)
        if result.get('success'):
            data = result.get('data') or {}
            if data.get('retry'):
                logger.info('[WORKER] 任务临时失败已标回重试 | pending_id=%s', pending_id)
            else:
                logger.info('[WORKER] 任务完成 | pending_id=%s | decision=%s | reason=%s',
                            pending_id, data.get('decision'), data.get('reason'))
        else:
            logger.warning('[WORKER] 任务处理失败 | pending_id=%s | message=%s',
                           pending_id, result.get('message', ''))
    except Exception as err:
        logger.exception('[WORKER] 处理任务发生未捕获异常 | pending_id=%s | error=%s',
                         pending_id, err)
        # 兜底：把 ai_pending 文档标回 pending + retry_count++，避免永远卡在 processing
        try:
            from modules.homepage.service import _mark_ai_pending_retry
            _mark_ai_pending_retry(pending_id, f'未捕获异常: {str(err)[:500]}')
            logger.info('[WORKER] 已兜底标回AI待审核为 pending 可重试 | pending_id=%s', pending_id)
        except Exception as err2:
            logger.exception('[WORKER] 兜底写回AI待审核失败: %s', err2)


# ============================================================
# 任务 2：每月 1 号 00:00 —— 批量重置免费审核配额
# ============================================================
def _is_first_day_of_month_midnight_window(now: _dt.datetime) -> bool:
    """判定是否落在「本月1号 00:00 ~ 00:01」的触发窗口内。"""
    return (now.day == 1
            and now.hour == 0
            and now.minute == 0)


def _task_reset_monthly_audit_quota() -> None:
    logger.info('[WORKER] ================ [Cron @monthly] 开始执行月初审核配额重置 ================')
    try:
        result = reset_monthly_audit_quota_for_all()
        if result.get('success'):
            data = result.get('data') or {}
            logger.info('[WORKER] [Cron @monthly] 月初配额重置完成 | month=%s | matched=%s | modified=%s | msg=%s',
                        data.get('month'), data.get('matched_count'), data.get('modified_count'),
                        result.get('message', ''))
        else:
            logger.warning('[WORKER] [Cron @monthly] 月初配额重置失败: %s', result.get('message', ''))
    except Exception as err:
        logger.exception('[WORKER] [Cron @monthly] 月初配额重置异常: %s', err)


# ============================================================
# 任务 3：每月 1 号 00:00 —— 批量重置 TTS 语音合成用量
# ============================================================
def _task_reset_monthly_tts_usage() -> None:
    """把 ai_tts_usage 集合里所有记录的 chars_used 重置为 0，month 更新为当月。

    幂等性：直接 update_many 所有文档，重复执行也只是把已经为 0 的值再置一次，
    不会造成数据错误。接口侧另有月份不一致的懒重置兜底。
    """
    import datetime as _dt
    from utils.mongodb_utils import db_operator
    import config

    current_month = _dt.datetime.now().strftime('%Y-%m')
    logger.info('[WORKER] ================ [Cron @monthly] 开始执行月初 TTS 用量重置 ================')
    try:
        collection = db_operator.get_collection(config.TTS_USAGE_COLLECTION)
        if collection is None:
            logger.warning('[WORKER] [Cron @monthly] TTS 用量集合不可用，跳过重置')
            return
        update_result = collection.update_many(
            {},
            {'$set': {'chars_used': 0, 'month': current_month, 'reset_at': _dt.datetime.now()}},
        )
        logger.info('[WORKER] [Cron @monthly] 月初 TTS 用量重置完成 | month=%s | matched=%s | modified=%s',
                    current_month, getattr(update_result, 'matched_count', 0),
                    getattr(update_result, 'modified_count', 0))
    except Exception as err:
        logger.exception('[WORKER] [Cron @monthly] 月初 TTS 用量重置异常: %s', err)


# ============================================================
# 任务 4：每周一 —— MongoDB 全量备份（mongodump --oplog + 上传 OSS）
# ============================================================
# 备份运行锁：避免上一次备份还没完成时重复触发
_full_backup_running = threading.Lock()


def _is_weekly_full_backup_window(now: _dt.datetime) -> bool:
    """判定是否落在每周全量备份触发窗口（周一 配置的时:分 起 60 秒内）。"""
    return (now.weekday() == config.BACKUP_FULL_WEEKLY_DAY
            and now.hour == config.BACKUP_FULL_HOUR
            and now.minute == config.BACKUP_FULL_MINUTE)


def _task_weekly_full_backup() -> None:
    """执行每周全量 MongoDB 备份（含 --oplog），在独立线程中运行。"""
    if not config.BACKUP_ENABLED:
        logger.info('[WORKER] [Rule4] 备份未启用（BACKUP_ENABLED=False），跳过本次触发')
        return

    acquired = _full_backup_running.acquire(blocking=False)
    if not acquired:
        logger.warning('[WORKER] [Rule4] 上一次全量备份仍在进行中，跳过本次触发')
        return

    def _run():
        try:
            result = run_full_backup()
            if result.get('success'):
                logger.info('[WORKER] [Rule4] 全量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] [Rule4] 全量备份失败 | message=%s',
                               result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] [Rule4] 全量备份未捕获异常: %s', err)
        finally:
            _full_backup_running.release()

    t = threading.Thread(target=_run, name='full-backup-worker', daemon=True)
    t.start()
    logger.info('[WORKER] [Rule4] 已启动全量备份线程')


# ============================================================
# 任务 5：每小时整点 —— MongoDB 增量备份（oplog.rs 变更导出 + 上传 OSS）
# ============================================================
_incr_backup_running = threading.Lock()


def _is_incr_backup_window(now: _dt.datetime) -> bool:
    """判定是否落在增量备份触发窗口（每小时整点，避开全量备份时段）。"""
    # 在整点的 0 分钟触发
    if now.minute != 0:
        return False
    # 如果当前小时和星期恰巧是全量备份窗口，跳过增量（被全量覆盖）
    if _is_weekly_full_backup_window(now):
        return False
    return True


def _task_hourly_incremental_backup() -> None:
    """执行增量备份：导出近 1 小时间 oplog 变更 → 打包 → 上传 OSS。"""
    if not config.BACKUP_ENABLED:
        return   # 增量静默跳过，不打日忘记以免刷屏
    if not config.BACKUP_INCR_ENABLED:
        return

    acquired = _incr_backup_running.acquire(blocking=False)
    if not acquired:
        logger.warning('[WORKER] [Rule5] 上一次增量备份仍在进行中，跳过本次触发')
        return

    def _run():
        try:
            result = run_incremental_backup()
            if result.get('success'):
                logger.info('[WORKER] [Rule5] 增量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] [Rule5] 增量备份失败 | message=%s',
                               result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] [Rule5] 增量备份未捕获异常: %s', err)
        finally:
            _incr_backup_running.release()

    t = threading.Thread(target=_run, name='incr-backup-worker', daemon=True)
    t.start()
    logger.info('[WORKER] [Rule5] 已启动增量备份线程')


# ============================================================
# 任务执行日志包装器：统一记录 任务名 + 开始/结束 + 耗时
# ============================================================
def run_task_with_log(task_name: str, task_func, *args, **kwargs):
    """执行任务并统一打印开始/结束日志，附带耗时统计。

    日志格式：
        [WORKER] [任务名] 开始
        [WORKER] [任务名] 结束 | 耗时=X.XXs | 状态=成功/失败
    """
    logger.info('[WORKER] [%s] 开始', task_name)
    start_ts = time.time()
    try:
        result = task_func(*args, **kwargs)
        elapsed = time.time() - start_ts
        logger.info('[WORKER] [%s] 结束 | 耗时=%.2fs | 状态=成功', task_name, elapsed)
        return result
    except Exception as err:
        elapsed = time.time() - start_ts
        logger.exception('[WORKER] [%s] 结束 | 耗时=%.2fs | 状态=失败 | 异常=%s',
                         task_name, elapsed, err)
        raise


# ============================================================
# 主循环：1s tick 驱动所有定时规则
# ============================================================
def main() -> None:
    # ---- 命令行参数：支持手动触发单次备份 ----
    import argparse
    arg_parser = argparse.ArgumentParser(description='定时任务调度脚本')
    arg_parser.add_argument('--backup-now', action='store_true',
                            help='立即执行一次 MongoDB 全量备份后退出（用于手动测试）')
    arg_parser.add_argument('--backup-now-incr', action='store_true',
                            help='立即执行一次 MongoDB 增量备份后退出（用于手动测试）')
    cli_args = arg_parser.parse_args()

    if cli_args.backup_now:
        logger.info('[WORKER] ================ 手动触发全量备份（--backup-now） ================')
        try:
            result = run_full_backup()
            if result.get('success'):
                logger.info('[WORKER] 手动全量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] 手动全量备份失败 | message=%s', result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] 手动全量备份异常: %s', err)
        return

    if cli_args.backup_now_incr:
        logger.info('[WORKER] ================ 手动触发增量备份（--backup-now-incr） ================')
        try:
            result = run_incremental_backup()
            if result.get('success'):
                logger.info('[WORKER] 手动增量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] 手动增量备份失败 | message=%s', result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] 手动增量备份异常: %s', err)
        return

    logger.info('[WORKER] ============================================')
    logger.info('[WORKER] 定时任务调度脚本启动 | worker_id=%s', WORKER_ID)
    logger.info('[WORKER] 注册定时规则:')
    logger.info('[WORKER]   [Rule 0] 每 %s 秒：ZIP 处理（下载/解压/静态扫描/重打包/入AI）', RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS)
    logger.info('[WORKER]   [Rule 1] 每 %s 秒：AI 审核个人主页任务', RULE_AI_AUDIT_INTERVAL_SECONDS)
    logger.info('[WORKER]   [Rule 2] 每月 1 号 00:00：批量重置所有用户免费审核配额（2次/月）')
    logger.info('[WORKER]   [Rule 3] 每月 1 号 00:00：批量重置所有用户 TTS 语音合成用量')
    logger.info('[WORKER]   [Rule 4] 每周%s %02d:%02d：MongoDB 全量备份（mongodump --oplog + OSS）',
                ['一', '二', '三', '四', '五', '六', '日'][config.BACKUP_FULL_WEEKLY_DAY],
                config.BACKUP_FULL_HOUR, config.BACKUP_FULL_MINUTE)
    if config.BACKUP_INCR_ENABLED:
        logger.info('[WORKER]   [Rule 5] 每 %d 分钟：MongoDB 增量备份（oplog.rs 导出 + OSS）',
                    config.BACKUP_INCR_INTERVAL_MINUTES)
    else:
        logger.info('[WORKER]   [Rule 5] 增量备份已禁用（BACKUP_INCR_ENABLED=False）')
    logger.info('[WORKER] ============================================')

    tick_counter = 0

    # 规则2/3 执行去重：内存级 last_reset_month + DB update_many 幂等，双重保险
    # 即使 worker 在 00:00 窗口内重启，只要当前月已执行过，也不会重复写库
    last_reset_month = ''  # 初始空字符串，启动时不触发
    try:
        from modules.homepage.service import _current_month_text
        # 启动时先读取当前月：如果本月 1 号已经过了，说明启动时就不该重置
        # （只有刚好落在 1号0点的窗口才会触发）
        last_reset_month = _current_month_text()
    except Exception:
        pass
    # TTS 用量重置使用独立的去重标记，避免与审核配额重置互相影响
    last_tts_reset_month = last_reset_month

    # 规则4（每周全量备份）去重：记录上次执行日期，同日只执行一次
    last_full_backup_date = ''
    # 规则5（每小时增量备份）去重：记录上次执行小时，同小时只执行一次
    last_incr_backup_hour = ''

    logger.info('[WORKER] 初始化 | 当前月标记: %s（本月已过 1号0点窗口则不再执行重置）', last_reset_month)

    while not _shutdown_event.is_set():
        tick_start = time.time()
        tick_counter += 1
        now_dt = _dt.datetime.now()
        current_month_text = now_dt.strftime('%Y-%m')

        # ---------------- Rule 0: 每 5 秒的 ZIP 处理轮询 ----------------
        # 高频轮询：仅在抢到任务时由任务函数内部输出日志，无任务时静默
        if tick_counter % RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS == 0:
            try:
                _task_zip_audit_task_cycle()
            except Exception as err:
                logger.exception('[WORKER] [Rule0] ZIP处理轮询未捕获异常: %s', err)

        # ---------------- Rule 1: 每 10 秒的 AI 审核轮询 ----------------
        # 高频轮询：仅在抢到任务时由任务函数内部输出日志，无任务时静默
        if tick_counter % RULE_AI_AUDIT_INTERVAL_SECONDS == 0:
            try:
                _task_ai_audit_cycle()
            except Exception as err:
                logger.exception('[WORKER] [Rule1] AI审核轮询未捕获异常: %s', err)

        # ---------------- Rule 2: 每月 1 号 00:00 批量重置审核配额 ----------------
        if _is_first_day_of_month_midnight_window(now_dt):
            # 只在「换了新月」且「窗口内首次命中」时触发一次
            if last_reset_month != current_month_text:
                try:
                    run_task_with_log('Rule2-月初审核配额重置', _task_reset_monthly_audit_quota)
                    last_reset_month = current_month_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule2] 月初配额重置未捕获异常: %s', err)

        # ---------------- Rule 3: 每月 1 号 00:00 批量重置 TTS 用量 ----------------
        if _is_first_day_of_month_midnight_window(now_dt):
            # 与 Rule 2 独立去重，互不阻塞
            if last_tts_reset_month != current_month_text:
                try:
                    run_task_with_log('Rule3-月初TTS用量重置', _task_reset_monthly_tts_usage)
                    last_tts_reset_month = current_month_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule3] 月初TTS用量重置未捕获异常: %s', err)

        # ---------------- Rule 4: 每周一 MongoDB 全量备份 ----------------
        if _is_weekly_full_backup_window(now_dt):
            current_date_text = now_dt.strftime('%Y-%m-%d')
            if last_full_backup_date != current_date_text:
                try:
                    run_task_with_log('Rule4-每周MongoDB全量备份', _task_weekly_full_backup)
                    last_full_backup_date = current_date_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule4] 全量备份触发未捕获异常: %s', err)

        # ---------------- Rule 5: 每小时整点 MongoDB 增量备份 ----------------
        if _is_incr_backup_window(now_dt):
            current_hour_text = now_dt.strftime('%Y-%m-%d-%H')
            if last_incr_backup_hour != current_hour_text:
                try:
                    run_task_with_log('Rule5-每小时MongoDB增量备份', _task_hourly_incremental_backup)
                    last_incr_backup_hour = current_hour_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule5] 增量备份触发未捕获异常: %s', err)

        # ---------------- 精准休眠到下一秒（可被 shutdown 打断） ----------------
        elapsed = time.time() - tick_start
        sleep_seconds = max(0.0, 1.0 - elapsed)
        slept = 0.0
        while slept < sleep_seconds and not _shutdown_event.is_set():
            chunk = min(0.2, sleep_seconds - slept)
            time.sleep(chunk)
            slept += chunk

    logger.info('[WORKER] Worker 已安全退出 | 总计运行 tick=%s', tick_counter)


if __name__ == '__main__':
    main()
