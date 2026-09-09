import json
import re
import time
import uuid

from fastapi import Request

from utils.logging_utils import get_logger


request_logger = get_logger('REQUEST')
REQUEST_ID_HEADER = 'X-Request-ID'

_SENSITIVE_PATTERNS = [
    re.compile(r'"accessToken"\s*:\s*"[^"]*"'),
    re.compile(r'"access_token"\s*:\s*"[^"]*"'),
    re.compile(r'"refreshToken"\s*:\s*"[^"]*"'),
    re.compile(r'"refresh_token"\s*:\s*"[^"]*"'),
    re.compile(r'"token"\s*:\s*"[^"]*"'),
    re.compile(r'Bearer\s+[\w\-\.]+'),
    re.compile(r'"secret"\s*:\s*"[^"]*"'),
    re.compile(r'"password"\s*:\s*"[^"]*"'),
]


def _mask_sensitive(text):
    for pattern in _SENSITIVE_PATTERNS:
        text = pattern.sub('"***"***"', text)
    return text


def _truncate(text, max_len=500):
    """截断日志内容，超长只保留前 max_len 字符并用省略号标记。"""
    if text is None:
        return ''
    s = str(text)
    if len(s) <= max_len:
        return s
    return s[:max_len] + '……'


async def _async_body_iterator(chunks):
    for chunk in chunks:
        yield chunk


def create_request_log_middleware():
    async def log_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.time()

        try:
            body_bytes = await request.body()
            body_text = body_bytes.decode('utf-8', errors='ignore') if body_bytes else ''
            body_text = _mask_sensitive(body_text)
        except Exception:
            body_text = ''

        request_logger.info('接收请求 | request_id=%s | %s | %s | body=%s',
                            request_id, request.method, request.url.path, _truncate(body_text))
        response = await call_next(request)

        response_body = b''
        async for chunk in response.body_iterator:
            response_body += chunk

        response_text = response_body.decode('utf-8', errors='ignore') or ''
        try:
            body_json = json.loads(response_text)
            if isinstance(body_json, dict) and 'request_id' not in body_json:
                body_json['request_id'] = request_id
                response_text = json.dumps(body_json, ensure_ascii=False)
        except Exception:
            pass

        encoded_response = response_text.encode('utf-8')
        response.body_iterator = _async_body_iterator([encoded_response])
        response.headers[REQUEST_ID_HEADER] = request_id
        response.headers['Content-Length'] = str(len(encoded_response))

        cost = round(time.time() - start_time, 3)
        status_code = getattr(response, 'status_code', 0)
        request_logger.info('返回响应 | request_id=%s | %s | %s | status=%s | %s秒 | resp=%s',
                            request_id, request.method, request.url.path, status_code, cost,
                            _truncate(response_text))
        return response

    return log_middleware
