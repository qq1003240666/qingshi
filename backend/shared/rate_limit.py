"""全站限流：基于内存滑动窗口的轻量实现。

说明：
- 适合单进程 / 单 uvicorn worker 部署；若后续多实例水平扩容，请改用 Redis 共享计数。
- 滑动窗口：每个 key 维护一个时间戳 deque，新请求入队前清理窗口外的旧时间戳。
- 敏感接口（短信发送/登录/绑定/解绑/刷新 token）单独配置更严格的次数。
"""
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple

from utils.logging_utils import get_logger

logger = get_logger('RATE_LIMIT')

_lock = threading.Lock()
_buckets: Dict[str, Deque[float]] = defaultdict(deque)

# 规则：(匹配子串, 限次, 窗口秒)。列表按顺序匹配，命中即停。
# 注意：路径必须与 backend/modules/profile/router.py 的实际路由一致（如 /login/wxlogin）
RATE_LIMIT_RULES = [
    ('/login/sms_send', 5, 60),          # 发验证码：60 秒 5 次，防短信轰炸
    ('/login/sms_register', 5, 60),      # 短信注册
    ('/login/sms_login', 10, 60),        # 短信登录
    ('/login/sms_bind', 10, 60),
    ('/login/sms_unbind', 10, 60),
    ('/login/wxlogin', 20, 60),          # 微信小程序登录
    ('/login/dylogin', 20, 60),          # 抖音小程序登录
    ('/login/h5_qr_create', 10, 60),     # H5 扫码：生成二维码，防刷
    ('/login/h5_qr_query', 60, 60),      # H5 扫码：轮询状态（前端 2 秒一次）
    ('/login/h5_qr_confirm', 20, 60),    # H5 扫码：小程序确认
    ('/get_token', 30, 60),              # 刷新 token
    ('/get_userinfo', 60, 60),           # 用户资料查询
    ('/redeem_code', 10, 60),            # 兑换码
]
DEFAULT_LIMIT = (120, 60)                 # 默认：60 秒 120 次
MAX_WINDOW_SECONDS = max(window for _, _, window in RATE_LIMIT_RULES) if RATE_LIMIT_RULES else 60
# 每累计这么多次请求，顺手清理一次已过期的空桶，避免 key 无限增长
_PRUNE_EVERY_CALLS = 1000
_call_counter = 0


def _prune_locked(now: float) -> int:
    """调用方需持有 _lock；清理窗口外记录并移除空桶。"""
    cutoff = now - MAX_WINDOW_SECONDS
    removed = 0
    for key in list(_buckets.keys()):
        bucket = _buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if not bucket:
            _buckets.pop(key, None)
            removed += 1
    return removed


def get_limit_rule(path: str) -> Tuple[int, int]:
    safe_path = str(path or '').strip()
    for keyword, limit, window in RATE_LIMIT_RULES:
        if keyword in safe_path:
            return limit, window
    return DEFAULT_LIMIT


def is_allowed(key: str, limit: int, window_seconds: int) -> Tuple[bool, int]:
    """判断 key 在 window_seconds 内是否还能请求 limit 次。

    返回 (是否允许, 建议重试等待秒数)。
    """
    global _call_counter
    now = time.time()
    cutoff = now - window_seconds
    with _lock:
        bucket = _buckets[key]
        # 清理窗口外的旧记录
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            oldest = bucket[0] if bucket else now
            retry_after = int(window_seconds - (now - oldest)) + 1
            return False, max(retry_after, 1)
        bucket.append(now)
        _call_counter += 1
        if _call_counter >= _PRUNE_EVERY_CALLS:
            _call_counter = 0
            _prune_locked(now)
        return True, 0


def cleanup_stale_buckets() -> int:
    """清理已过期（整个窗口外）的空桶，返回清理数量。供定时任务或手动调用。"""
    with _lock:
        return _prune_locked(time.time())
