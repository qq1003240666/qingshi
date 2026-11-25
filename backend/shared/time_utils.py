import datetime
import re
import time
from typing import Any, Optional


def now_ts() -> int:
    return int(time.time())


def now_ms() -> int:
    return int(time.time() * 1000)


def format_time_text(timestamp_value: Optional[int] = None) -> str:
    if timestamp_value is None:
        timestamp_value = now_ts()
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(int(timestamp_value)))


def format_ymdhms_for_id(timestamp_value: Optional[int] = None) -> str:
    if timestamp_value is None:
        timestamp_value = now_ts()
    return time.strftime('%Y%m%d%H%M%S', time.localtime(int(timestamp_value)))


def parse_time_text_to_ts(time_text: Any) -> int:
    if isinstance(time_text, datetime.datetime):
        if time_text.tzinfo is None:
            return int(time_text.replace(tzinfo=datetime.timezone.utc).timestamp())
        return int(time_text.timestamp())
    if isinstance(time_text, (int, float)):
        return int(time_text)
    if not isinstance(time_text, str) or not time_text.strip():
        return 0
    try:
        return int(time.mktime(time.strptime(time_text.strip(), '%Y-%m-%d %H:%M:%S')))
    except Exception:
        return 0


def parse_request_int_field(field_value: Any, default: Optional[int] = None) -> Optional[int]:
    if field_value is None or field_value == '':
        return default
    if isinstance(field_value, bool):
        return int(field_value)
    if isinstance(field_value, int):
        return field_value
    if isinstance(field_value, float):
        return int(field_value)
    if isinstance(field_value, str):
        safe_value = field_value.strip()
        if not safe_value:
            return default
        if re.fullmatch(r'-?\d+', safe_value):
            return int(safe_value)
    return None


def parse_request_number_field(field_value: Any, default: Optional[float] = None) -> Optional[float]:
    if field_value is None or field_value == '':
        return default
    if isinstance(field_value, bool):
        return float(int(field_value))
    if isinstance(field_value, (int, float)):
        return float(field_value)
    if isinstance(field_value, str):
        safe_value = field_value.strip()
        if not safe_value:
            return default
        if re.fullmatch(r'-?\d+(?:\.\d+)?', safe_value):
            return float(safe_value)
    return None


def parse_flexible_date_tuple(date_value: Any, use_period_end: bool = False) -> tuple:
    if not isinstance(date_value, str) or not date_value.strip():
        return ()
    safe_value = date_value.strip().replace('/', '-').split(' ')[0]
    # 保留开头的负号（支持公元前年份 "-551-1-1"）
    neg = 1
    if safe_value.startswith('-'):
        neg = -1
        safe_value = safe_value[1:]
    date_parts = [part for part in safe_value.split('-') if part != '']
    if not date_parts:
        return ()
    try:
        year = neg * int(date_parts[0])
        month = int(date_parts[1]) if len(date_parts) >= 2 else (12 if use_period_end else 1)
        day = int(date_parts[2]) if len(date_parts) >= 3 else (31 if use_period_end else 1)
        month = min(max(month, 1), 12)
        day = min(max(day, 1), 31)
        return (year, month, day)
    except Exception:
        return ()


def build_future_time_text(minutes: int = 0, timestamp_value: Optional[int] = None) -> str:
    if timestamp_value is None:
        timestamp_value = now_ts()
    future_ts = int(timestamp_value) + int(minutes or 0) * 60
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(future_ts))


def build_future_datetime(minutes: int = 0) -> datetime.datetime:
    return datetime.datetime.utcnow() + datetime.timedelta(minutes=int(minutes or 0))
