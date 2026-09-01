"""统一的定时任务调度脚本（Cron Worker，纯标准库实现，不引入新依赖）。

包含三条定时规则：
1. 每 10 秒：轮询 homepage_ai_pending 集合，拉取待 AI 审核的个人主页任务并处理
2. 每月 1 号 00:00（当天首个 1 秒窗口内，天然幂等）：批量重置所有用户的
   免费审核配额（audit_free_used=0，audit_free_month=当月）；充值的永久额度保留
3. 每月 1 号 00:00（与 Rule 2 同窗口）：批量重置所有用户 TTS 语音合成用量
   （ai_tts_usage.chars_used=0，month=当月）；接口侧另做月份不一致的懒重置兜底

调度机制说明（避免新依赖，不使用 APScheduler/schedule 等第三方库）：
    - 主循环以 1 秒粒度 tick（保证 SIGINT/SIGTERM 响应及时）
    - Rule 1（间隔型）：tick 计数 % 10 == 0 执行一次 AI 审核轮询
    - Rule 2/3（Cron 型）：检测「当前是本月 1 号，且处于 00:00~00:01 窗口，且本月份
      的重置还未执行过」——通过条件 + 内存 last_executed_month + 数据库幂等
      update_many 三重保证，即使重复触发也不会重复写库

使用方式（生产环境建议用 supervisor / systemd 守护）：
    cd backend
    python ai_worker.py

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

from utils.logging_utils import setup_logging, get_logger  # noqa: E402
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

# ---- 初始化 ----
setup_logging()
logger = get_logger('AI_WORKER')
init_mongodb_collections()

WORKER_ID = f'ai_worker_{secrets.token_hex(4)}'

# ---- 定时规则配置 ----
RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS = 5  # 规则0：每 5s 做一次 ZIP 处理轮询（用户提交后尽快开始）
RULE_AI_AUDIT_INTERVAL_SECONDS = 10       # 规则1：每 10s 做一次 AI 审核轮询
RULE_QUOTA_RESET_WINDOW_SECONDS = 60      # 规则2：每月1号 00:00 起 60 秒内的触发窗口

# ---- 优雅退出控制 ----
_shutdown_event = threading.Event()


def _handle_signal(signum, frame):
    signame = signal.Signals(signum).name if hasattr(signal, 'Signals') else str(signum)
    logger.info('[AI_WORKER] 收到退出信号 %s，等待当前任务完成后退出...', signame)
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
        logger.exception('[AI_WORKER] 拉取ZIP处理任务异常: %s', err)
        return

    if not pull_result.get('success'):
        logger.warning('[AI_WORKER] pull_next_audit_task 返回失败: %s', pull_result.get('message', ''))
        return

    task = pull_result.get('data')
    if not task:
        return

    task_id = str(task.get('task_id', '') or '').strip()
    homepage_id = str(task.get('homepage_id', '') or '').strip()
    uid = str(task.get('uid', '') or '').strip()
    logger.info('[AI_WORKER] 抢到ZIP处理任务 | task_id=%s | homepage_id=%s | uid=%s',
                task_id, homepage_id, uid)

    try:
        result = run_audit_task(task_id, WORKER_ID)
        if result.get('success'):
            data = result.get('data') or {}
            final_stage = data.get('final_stage')
            task_status = data.get('status')
            pending_id = data.get('pending_id', '')
            logger.info('[AI_WORKER] ZIP任务完成 | task_id=%s | stage=%s | status=%s | pending_id=%s',
                        task_id, final_stage, task_status, pending_id)
        else:
            logger.warning('[AI_WORKER] ZIP任务处理失败 | task_id=%s | message=%s',
                           task_id, result.get('message', ''))
    except Exception as err:
        logger.exception('[AI_WORKER] 处理ZIP任务发生未捕获异常 | task_id=%s | error=%s',
                         task_id, err)
        # 兜底：把 task 标回 failed，避免永远卡在 processing 等 180s 超时
        try:
            from modules.homepage.service import _mark_audit_task_failed
            _mark_audit_task_failed(task_id, f'未捕获异常: {str(err)[:500]}')
            logger.info('[AI_WORKER] 已兜底标回ZIP任务为 failed 可重试 | task_id=%s', task_id)
        except Exception as err2:
            logger.exception('[AI_WORKER] 兜底写回ZIP任务失败异常: %s', err2)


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
                '[AI_WORKER] 诊断: DB 有未处理任务但本轮 pull 未抢到 | pending=%s(%s) processing=%s(%s,worker=%s)',
                has_pending, pending_id, has_processing, proc_id, proc_worker,
            )
    except Exception as err:
        logger.warning('[AI_WORKER] 诊断检查异常: %s', err)


# ============================================================
# 任务 1：每 10 秒一次 —— AI 审核轮询
# ============================================================
def _task_ai_audit_cycle() -> None:
    try:
        pull_result = pull_next_ai_pending(WORKER_ID)
    except Exception as err:
        logger.exception('[AI_WORKER] 拉取待审核任务异常: %s', err)
        return

    if not pull_result.get('success'):
        logger.warning('[AI_WORKER] pull_next_ai_pending 返回失败: %s', pull_result.get('message', ''))
        return

    task = pull_result.get('data')
    if not task:
        # 诊断：DB 里若仍有 pending/processing 但本轮没抢到，说明 pull 链路有问题
        _diag_check_pending_stuck()
        return

    pending_id = str(task.get('pending_id', '') or '').strip()
    homepage_id = str(task.get('homepage_id', '') or '').strip()
    uid = str(task.get('uid', '') or '').strip()
    logger.info('[AI_WORKER] 抢到审核任务 | pending_id=%s | homepage_id=%s | uid=%s',
                pending_id, homepage_id, uid)

    try:
        result = run_ai_audit_for_pending_id(pending_id, WORKER_ID)
        if result.get('success'):
            data = result.get('data') or {}
            if data.get('retry'):
                logger.info('[AI_WORKER] 任务临时失败已标回重试 | pending_id=%s', pending_id)
            else:
                logger.info('[AI_WORKER] 任务完成 | pending_id=%s | decision=%s | reason=%s',
                            pending_id, data.get('decision'), data.get('reason'))
        else:
            logger.warning('[AI_WORKER] 任务处理失败 | pending_id=%s | message=%s',
                           pending_id, result.get('message', ''))
    except Exception as err:
        logger.exception('[AI_WORKER] 处理任务发生未捕获异常 | pending_id=%s | error=%s',
                         pending_id, err)
        # 兜底：把 ai_pending 文档标回 pending + retry_count++，避免永远卡在 processing
        try:
            from modules.homepage.service import _mark_ai_pending_retry
            _mark_ai_pending_retry(pending_id, f'未捕获异常: {str(err)[:500]}')
            logger.info('[AI_WORKER] 已兜底标回AI待审核为 pending 可重试 | pending_id=%s', pending_id)
        except Exception as err2:
            logger.exception('[AI_WORKER] 兜底写回AI待审核失败: %s', err2)


# ============================================================
# 任务 2：每月 1 号 00:00 —— 批量重置免费审核配额
# ============================================================
def _is_first_day_of_month_midnight_window(now: _dt.datetime) -> bool:
    """判定是否落在「本月1号 00:00 ~ 00:01」的触发窗口内。"""
    return (now.day == 1
            and now.hour == 0
            and now.minute == 0)


def _task_reset_monthly_audit_quota() -> None:
    logger.info('[AI_WORKER] ================ [Cron @monthly] 开始执行月初审核配额重置 ================')
    try:
        result = reset_monthly_audit_quota_for_all()
        if result.get('success'):
            data = result.get('data') or {}
            logger.info('[AI_WORKER] [Cron @monthly] 月初配额重置完成 | month=%s | matched=%s | modified=%s | msg=%s',
                        data.get('month'), data.get('matched_count'), data.get('modified_count'),
                        result.get('message', ''))
        else:
            logger.warning('[AI_WORKER] [Cron @monthly] 月初配额重置失败: %s', result.get('message', ''))
    except Exception as err:
        logger.exception('[AI_WORKER] [Cron @monthly] 月初配额重置异常: %s', err)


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
    logger.info('[AI_WORKER] ================ [Cron @monthly] 开始执行月初 TTS 用量重置 ================')
    try:
        collection = db_operator.get_collection(config.TTS_USAGE_COLLECTION)
        if collection is None:
            logger.warning('[AI_WORKER] [Cron @monthly] TTS 用量集合不可用，跳过重置')
            return
        update_result = collection.update_many(
            {},
            {'$set': {'chars_used': 0, 'month': current_month, 'reset_at': _dt.datetime.now()}},
        )
        logger.info('[AI_WORKER] [Cron @monthly] 月初 TTS 用量重置完成 | month=%s | matched=%s | modified=%s',
                    current_month, getattr(update_result, 'matched_count', 0),
                    getattr(update_result, 'modified_count', 0))
    except Exception as err:
        logger.exception('[AI_WORKER] [Cron @monthly] 月初 TTS 用量重置异常: %s', err)


# ============================================================
# 主循环：1s tick 驱动所有定时规则
# ============================================================
def main() -> None:
    logger.info('[AI_WORKER] ============================================')
    logger.info('[AI_WORKER] 定时任务调度脚本启动 | worker_id=%s', WORKER_ID)
    logger.info('[AI_WORKER] 注册定时规则:')
    logger.info('[AI_WORKER]   [Rule 0] 每 %s 秒：ZIP 处理（下载/解压/静态扫描/重打包/入AI）', RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS)
    logger.info('[AI_WORKER]   [Rule 1] 每 %s 秒：AI 审核个人主页任务', RULE_AI_AUDIT_INTERVAL_SECONDS)
    logger.info('[AI_WORKER]   [Rule 2] 每月 1 号 00:00：批量重置所有用户免费审核配额（2次/月）')
    logger.info('[AI_WORKER]   [Rule 3] 每月 1 号 00:00：批量重置所有用户 TTS 语音合成用量')
    logger.info('[AI_WORKER] ============================================')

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

    logger.info('[AI_WORKER] 初始化 | 当前月标记: %s（本月已过 1号0点窗口则不再执行重置）', last_reset_month)

    while not _shutdown_event.is_set():
        tick_start = time.time()
        tick_counter += 1
        now_dt = _dt.datetime.now()
        current_month_text = now_dt.strftime('%Y-%m')

        # ---------------- Rule 0: 每 5 秒的 ZIP 处理轮询 ----------------
        if tick_counter % RULE_ZIP_AUDIT_TASK_INTERVAL_SECONDS == 0:
            try:
                _task_zip_audit_task_cycle()
            except Exception as err:
                logger.exception('[AI_WORKER] [Rule0] ZIP处理轮询未捕获异常: %s', err)

        # ---------------- Rule 1: 每 10 秒的 AI 审核轮询 ----------------
        if tick_counter % RULE_AI_AUDIT_INTERVAL_SECONDS == 0:
            try:
                _task_ai_audit_cycle()
            except Exception as err:
                logger.exception('[AI_WORKER] [Rule1] AI审核轮询未捕获异常: %s', err)

        # ---------------- Rule 2: 每月 1 号 00:00 批量重置审核配额 ----------------
        if _is_first_day_of_month_midnight_window(now_dt):
            # 只在「换了新月」且「窗口内首次命中」时触发一次
            if last_reset_month != current_month_text:
                try:
                    _task_reset_monthly_audit_quota()
                    last_reset_month = current_month_text
                except Exception as err:
                    logger.exception('[AI_WORKER] [Rule2] 月初配额重置未捕获异常: %s', err)

        # ---------------- Rule 3: 每月 1 号 00:00 批量重置 TTS 用量 ----------------
        if _is_first_day_of_month_midnight_window(now_dt):
            # 与 Rule 2 独立去重，互不阻塞
            if last_tts_reset_month != current_month_text:
                try:
                    _task_reset_monthly_tts_usage()
                    last_tts_reset_month = current_month_text
                except Exception as err:
                    logger.exception('[AI_WORKER] [Rule3] 月初TTS用量重置未捕获异常: %s', err)

        # ---------------- 精准休眠到下一秒（可被 shutdown 打断） ----------------
        elapsed = time.time() - tick_start
        sleep_seconds = max(0.0, 1.0 - elapsed)
        slept = 0.0
        while slept < sleep_seconds and not _shutdown_event.is_set():
            chunk = min(0.2, sleep_seconds - slept)
            time.sleep(chunk)
            slept += chunk

    logger.info('[AI_WORKER] Worker 已安全退出 | 总计运行 tick=%s', tick_counter)


if __name__ == '__main__':
    main()
