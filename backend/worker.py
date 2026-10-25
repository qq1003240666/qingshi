"""定时任务调度脚本（精简版：数据库备份 + OSS 上传 + 过期清理，纯标准库实现）。

包含三条定时规则：
1. 每周 BACKUP_FULL_WEEKLY_DAY 的 BACKUP_FULL_HOUR:BACKUP_FULL_MINUTE：
   MongoDB 全量备份（mongodump --oplog → tar.gz → 上传 OSS）
2. 每小时整点（避开全量时段）：MongoDB 增量备份（导出近 1 小时 oplog.rs 变更 → 上传 OSS）
3. 每 10 秒：个人主页 ZIP 异步解压轮询（homepage_unpack_tasks 任务表 → 解压 + 静态安全扫描 → 改写上传 OSS）

每次备份流程内部已包含（shared/backup_utils.py）：
- OSS 上传：mongodb/{周一日期}/full|incr/mongo-*.tar.gz
- 本地过期清理：删除超过 BACKUP_LOCAL_RETAIN_DAYS 天的本地 tar.gz
- OSS 轮转清理：仅保留最近 BACKUP_OSS_RETAIN_WEEKS 个周一周期目录

与老版 worker.py 的差异（迁移说明）：
- homepage ZIP 处理改为任务表轮询（homepage_unpack_tasks），由 modules/homepage/service.py 执行，
  不再依赖 OSS 函数计算与 AI 审核轮询
- 移除月初 TTS 用量重置（modules/ai/router.py 接口侧已有月份懒重置兜底）

调度机制（不引入 APScheduler 等新依赖）：
- 主循环以 1 秒粒度 tick（保证 SIGINT/SIGTERM 响应及时）
- 全量/增量各自通过「窗口判定 + 内存去重标记」触发，同窗口重复命中只执行一次
- 备份在独立线程运行，运行锁保证同一类备份不并发

使用方式（生产环境建议用 supervisor / systemd 守护）：
    cd backend
    python worker.py

手动触发（执行完立即退出，用于测试）：
    python worker.py --backup-now          # 立即全量备份
    python worker.py --backup-now-incr     # 立即增量备份

退出：Ctrl+C（等待当前任务完成后优雅退出）

前置条件：
- 容器需安装 mongodb-database-tools（mongodump 命令）
- 增量备份依赖 MongoDB 副本集（需要读取 local.oplog.rs）
- .env 需配置 MONGODB_URI 与备份 OSS 凭证（未配置时自动回退业务 OSS 凭证）
"""
import os
import sys
import time
import signal
import argparse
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
from shared.backup_utils import run_full_backup, run_incremental_backup  # noqa: E402
import config  # noqa: E402
from modules.homepage.service import process_pending_unpack_tasks  # noqa: E402

# ---- 初始化 ----
setup_logging()
# 日志同时输出到控制台和 logs/worker.log
logger = get_rotating_file_logger('WORKER', 'worker.log')
logger.info('[WORKER] ============================================')
logger.info('[WORKER] 定时任务调度脚本（备份精简版）初始化完成')
logger.info('[WORKER] ============================================')

# ---- 优雅退出控制 ----
_shutdown_event = threading.Event()


def _handle_signal(signum, frame):
    signame = signal.Signals(signum).name if hasattr(signal, 'Signals') else str(signum)
    logger.info('[WORKER] 收到退出信号 %s，等待当前任务完成后退出...', signame)
    _shutdown_event.set()


signal.signal(signal.SIGINT, _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


# ============================================================
# 触发窗口判定
# ============================================================

def _is_weekly_full_backup_window(now: _dt.datetime) -> bool:
    """判定是否落在每周全量备份触发窗口（配置的星期 时:分 起 60 秒内）。"""
    return (now.weekday() == config.BACKUP_FULL_WEEKLY_DAY
            and now.hour == config.BACKUP_FULL_HOUR
            and now.minute == config.BACKUP_FULL_MINUTE)


def _is_incr_backup_window(now: _dt.datetime) -> bool:
    """判定是否落在增量备份触发窗口（每小时整点，避开全量备份时段）。"""
    if now.minute != 0:
        return False
    # 当前小时恰逢全量备份窗口则跳过（被全量覆盖）
    if _is_weekly_full_backup_window(now):
        return False
    return True


# ============================================================
# 任务：每周全量备份 / 每小时增量备份（独立线程 + 运行锁防并发）
# ============================================================
_full_backup_running = threading.Lock()
_incr_backup_running = threading.Lock()


def _task_weekly_full_backup() -> None:
    """执行每周全量 MongoDB 备份，在独立线程中运行。"""
    if not config.BACKUP_ENABLED:
        logger.info('[WORKER] [Rule1] 备份未启用（BACKUP_ENABLED=False），跳过本次触发')
        return

    acquired = _full_backup_running.acquire(blocking=False)
    if not acquired:
        logger.warning('[WORKER] [Rule1] 上一次全量备份仍在进行中，跳过本次触发')
        return

    def _run():
        try:
            result = run_full_backup()
            if result.get('success'):
                logger.info('[WORKER] [Rule1] 全量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] [Rule1] 全量备份失败 | message=%s',
                               result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] [Rule1] 全量备份未捕获异常: %s', err)
        finally:
            _full_backup_running.release()

    t = threading.Thread(target=_run, name='full-backup-worker', daemon=True)
    t.start()
    logger.info('[WORKER] [Rule1] 已启动全量备份线程')


def _task_hourly_incremental_backup() -> None:
    """执行增量备份：导出近 1 小时间 oplog 变更 → 打包 → 上传 OSS。"""
    if not config.BACKUP_ENABLED or not config.BACKUP_INCR_ENABLED:
        return  # 增量静默跳过，避免刷屏

    acquired = _incr_backup_running.acquire(blocking=False)
    if not acquired:
        logger.warning('[WORKER] [Rule2] 上一次增量备份仍在进行中，跳过本次触发')
        return

    def _run():
        try:
            result = run_incremental_backup()
            if result.get('success'):
                logger.info('[WORKER] [Rule2] 增量备份成功 | archive=%s | oss_key=%s',
                            result.get('archive'), result.get('oss_key'))
            else:
                logger.warning('[WORKER] [Rule2] 增量备份失败 | message=%s',
                               result.get('message', ''))
        except Exception as err:
            logger.exception('[WORKER] [Rule2] 增量备份未捕获异常: %s', err)
        finally:
            _incr_backup_running.release()

    t = threading.Thread(target=_run, name='incr-backup-worker', daemon=True)
    t.start()
    logger.info('[WORKER] [Rule2] 已启动增量备份线程')


# ============================================================
# 任务：每 10 秒个人主页 ZIP 异步解压轮询（独立线程 + 运行锁防并发）
# ============================================================
_homepage_unpack_running = threading.Lock()


def _task_homepage_unpack_poll() -> None:
    """轮询 homepage_unpack_tasks 任务表，逐个执行解压+静态扫描+改写上传。"""
    acquired = _homepage_unpack_running.acquire(blocking=False)
    if not acquired:
        logger.warning('[WORKER] [Rule3] 上一次主页解压轮询仍在进行中，跳过本次触发')
        return

    def _run():
        try:
            processed = process_pending_unpack_tasks(max_count=1)
            if processed > 0:
                logger.info('[WORKER] [Rule3] 主页解压任务处理完成 | processed=%s', processed)
        except Exception as err:
            logger.exception('[WORKER] [Rule3] 主页解压轮询未捕获异常: %s', err)
        finally:
            _homepage_unpack_running.release()

    t = threading.Thread(target=_run, name='homepage-unpack-worker', daemon=True)
    t.start()


# ============================================================
# 任务执行日志包装器：统一记录 任务名 + 开始/结束 + 耗时
# ============================================================
def run_task_with_log(task_name: str, task_func, *args, **kwargs):
    """执行任务并统一打印开始/结束日志，附带耗时统计。"""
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
    arg_parser = argparse.ArgumentParser(description='定时任务调度脚本（备份精简版）')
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
    logger.info('[WORKER] 定时任务调度脚本启动')
    logger.info('[WORKER] 注册定时规则:')
    logger.info('[WORKER]   [Rule1] 每周%s %02d:%02d：MongoDB 全量备份（mongodump --oplog + OSS）',
                ['一', '二', '三', '四', '五', '六', '日'][config.BACKUP_FULL_WEEKLY_DAY],
                config.BACKUP_FULL_HOUR, config.BACKUP_FULL_MINUTE)
    if config.BACKUP_ENABLED and config.BACKUP_INCR_ENABLED:
        logger.info('[WORKER]   [Rule2] 每 %d 分钟：MongoDB 增量备份（oplog.rs 导出 + OSS）',
                    config.BACKUP_INCR_INTERVAL_MINUTES)
    else:
        logger.info('[WORKER]   [Rule2] 增量备份已禁用（BACKUP_ENABLED/BACKUP_INCR_ENABLED=False）')
    logger.info('[WORKER]   [Rule3] 每 10 秒：个人主页 ZIP 异步解压轮询（homepage_unpack_tasks）')
    logger.info('[WORKER] ============================================')

    tick_counter = 0
    # 规则去重：记录上次执行日期/小时，同窗口只执行一次
    last_full_backup_date = ''
    last_incr_backup_hour = ''

    while not _shutdown_event.is_set():
        tick_start = time.time()
        tick_counter += 1
        now_dt = _dt.datetime.now()

        # ---------------- Rule1: 每周 MongoDB 全量备份 ----------------
        if _is_weekly_full_backup_window(now_dt):
            current_date_text = now_dt.strftime('%Y-%m-%d')
            if last_full_backup_date != current_date_text:
                try:
                    run_task_with_log('Rule1-每周MongoDB全量备份', _task_weekly_full_backup)
                    last_full_backup_date = current_date_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule1] 全量备份触发未捕获异常: %s', err)

        # ---------------- Rule2: 每小时 MongoDB 增量备份 ----------------
        if _is_incr_backup_window(now_dt):
            current_hour_text = now_dt.strftime('%Y-%m-%d-%H')
            if last_incr_backup_hour != current_hour_text:
                try:
                    run_task_with_log('Rule2-每小时MongoDB增量备份', _task_hourly_incremental_backup)
                    last_incr_backup_hour = current_hour_text
                except Exception as err:
                    logger.exception('[WORKER] [Rule2] 增量备份触发未捕获异常: %s', err)

        # ---------------- Rule3: 每 10 秒个人主页 ZIP 解压轮询 ----------------
        if tick_counter % 10 == 0:
            try:
                _task_homepage_unpack_poll()
            except Exception as err:
                logger.exception('[WORKER] [Rule3] 主页解压轮询触发未捕获异常: %s', err)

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
