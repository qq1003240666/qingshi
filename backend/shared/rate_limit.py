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
RATE_LIMIT_RULES = [
    ('/login/sms_send', 5, 60),          # 发验证码：60 秒 5 次，防短信轰炸
    ('/login/sms_login', 10, 60),        # 短信登录
    ('/login/sms_bind', 10, 60),
    ('/login/sms_unbind', 10, 60),
    ('/login/wx_login', 20, 60),
    ('/login/dy_login', 20, 60),
    ('/get_token', 30, 60),              # 刷新 token
    ('/get_userinfo', 60, 60),           # 用户资料查询
    ('/redeem_code', 10, 60),            # 兑换码
]
DEFAULT_LIMIT = (120, 60)                 # 默认：60 秒 120 次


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
        # 顺手清理空桶，防止内存无限增长
        if not bucket:
            _buckets.pop(key, None)
        return True, 0


def cleanup_stale_buckets() -> int:
    """清理已过期（整个窗口外）的空桶，返回清理数量。供定时任务或手动调用。"""
    now = time.time()
    max_window = max(window for _, _, window in RATE_LIMIT_RULES) if RATE_LIMIT_RULES else 60
    cutoff = now - max_window
    removed = 0
    with _lock:
        for key in list(_buckets.keys()):
            bucket = _buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if not bucket:
                _buckets.pop(key, None)
                removed += 1
    return removed
