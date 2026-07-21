import json
import time
import uuid

from fastapi import Request

from utils.logging_utils import get_logger


request_logger = get_logger('REQUEST')
REQUEST_ID_HEADER = 'X-Request-ID'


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
            body_text = body_bytes.decode('utf-8', errors='ignore') if body_bytes else '{}'
        except Exception:
            body_text = '{}'

        request_logger.info('接收请求 | request_id=%s | %s | %s | %s', request_id, request.method, request.url.path, body_text)
        response = await call_next(request)

        response_body = b''
        async for chunk in response.body_iterator:
            response_body += chunk

        response_text = response_body.decode('utf-8', errors='ignore') or '{}'
        try:
            body_json = json.loads(response_text)
            if isinstance(body_json, dict) and 'request_id' not in body_json:
                body_json['request_id'] = request_id
                response_text = json.dumps(body_json, ensure_ascii=False)
        except Exception:
            # 响应体非 JSON 格式（如文件流），无法注入 request_id，跳过
            pass

        encoded_response = response_text.encode('utf-8')
        response.body_iterator = _async_body_iterator([encoded_response])
        response.headers[REQUEST_ID_HEADER] = request_id
        response.headers['Content-Length'] = str(len(encoded_response))

        cost = round(time.time() - start_time, 3)
        request_logger.info('返回响应 | request_id=%s | %s | %s | %s秒', request_id, request.method, request.url.path, cost)
        return response

    return log_middleware
