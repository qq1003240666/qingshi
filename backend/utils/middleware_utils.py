import json
import os
import time
import uuid
from functools import lru_cache
from ipaddress import ip_address, ip_network

from fastapi import Request

from shared.rate_limit import get_limit_rule, is_allowed
from config import REQUEST_LOG_BODY, REQUEST_LOG_RESPONSE
from utils.logging_utils import get_logger, mask_sensitive


request_logger = get_logger('REQUEST')
REQUEST_ID_HEADER = 'X-Request-ID'
RATE_LIMIT_LOGGER = get_logger('RATE_LIMIT')
# 仅对体积较小的 JSON 响应做 request_id 注入，避免缓冲大响应或破坏二进制正文
MAX_JSON_INJECT_BYTES = 512 * 1024


def _normalize_ip(ip: str) -> str:
    """兼容 IPv4-mapped IPv6 地址（如 ::ffff:127.0.0.1）。"""
    safe_ip = str(ip or '').strip()
    return safe_ip[7:] if safe_ip.startswith('::ffff:') else safe_ip


@lru_cache(maxsize=8)
def _parse_trusted_networks(raw: str) -> tuple:
    """把 TRUSTED_PROXY_IPS 解析为网段元组，支持单个 IP 和 CIDR。"""
    networks = []
    for item in str(raw or '').split(','):
        safe_item = item.strip()
        if not safe_item:
            continue
        try:
            networks.append(ip_network(safe_item, strict=False))
        except ValueError:
            continue
    return tuple(networks)


def _get_trusted_networks() -> tuple:
    """可信代理网段。

    默认信任本机与私网网段：容器化部署时对端是网桥内网地址（如 172.18.0.x），
    不信任它们会导致所有用户共用一个限流桶。公网来源不在默认列表内，
    因此直连公网伪造 X-Forwarded-For 仍然无效。需要更严格时用 TRUSTED_PROXY_IPS 覆盖。
    """
    default_networks = '127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,fc00::/7'
    return _parse_trusted_networks(str(os.getenv('TRUSTED_PROXY_IPS', default_networks) or default_networks))


def _is_trusted_ip(ip: str, networks: tuple) -> bool:
    try:
        addr = ip_address(ip)
    except ValueError:
        return False
    return any(addr in network for network in networks)


def _get_client_ip(request: Request) -> str:
    """获取真实客户端 IP。

    仅当直连对端属于可信代理网段时才解析转发头，并从右往左取第一个非代理地址：
    nginx 用 $proxy_add_x_forwarded_for 追加真实 IP，左侧内容可能是客户端伪造的。
    直连部署下转发头会被完全忽略，无法用于绕过限流。
    """
    peer = _normalize_ip(request.client.host if request.client else '')
    trusted_networks = _get_trusted_networks()
    if not peer or not _is_trusted_ip(peer, trusted_networks):
        return peer or 'unknown'

    forwarded = request.headers.get('x-forwarded-for', '')
    for hop in reversed([_normalize_ip(part) for part in forwarded.split(',') if part.strip()]):
        if hop and not _is_trusted_ip(hop, trusted_networks):
            return hop

    # 兜底：部分反代只写 X-Real-IP 不写 X-Forwarded-For
    real_ip = _normalize_ip(request.headers.get('x-real-ip', ''))
    if real_ip and not _is_trusted_ip(real_ip, trusted_networks):
        return real_ip
    return peer or 'unknown'


def create_rate_limit_middleware():
    """全站限流中间件：按接口规则对 IP（敏感接口）或 IP+路径（默认）计数。"""
    async def rate_limit_middleware(request: Request, call_next):
        path = request.url.path or ''
        # 放行健康检查与静态资源，避免被限流拖垮
        if path in ('/health', '/docs', '/openapi.json', '/redoc') or path.startswith('/posters'):
            return await call_next(request)
        client_ip = _get_client_ip(request)
        limit, window = get_limit_rule(path)
        # 按 IP + 路径计数：不同接口互不挤占；登录/短信等敏感接口已单独配置更严格限次
        key = f'ip:{client_ip}:{path}'
        allowed, retry_after = is_allowed(key, limit, window)
        if not allowed:
            request_id = str(uuid.uuid4())
            RATE_LIMIT_LOGGER.warning('触发限流 | request_id=%s | ip=%s | path=%s | limit=%s/%ss | retry_after=%ss',
                                      request_id, client_ip, path, limit, window, retry_after)
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=429,
                content={'code': 429, 'message': f'请求过于频繁，请在 {retry_after} 秒后重试', 'data': {}, 'request_id': request_id},
                headers={'Retry-After': str(retry_after), 'X-Request-ID': request_id},
            )
        return await call_next(request)
    return rate_limit_middleware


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

        # 默认不读取请求正文：常规访问日志只保留最小元数据，避免隐私正文落盘
        body_text = ''
        if REQUEST_LOG_BODY:
            try:
                body_bytes = await request.body()
                body_text = body_bytes.decode('utf-8', errors='ignore') if body_bytes else ''
                body_text = mask_sensitive(body_text)
            except Exception:
                body_text = ''

        if REQUEST_LOG_BODY:
            request_logger.info('接收请求 | request_id=%s | %s | %s | body=%s',
                                request_id, request.method, request.url.path, _truncate(body_text))
        else:
            request_logger.info('接收请求 | request_id=%s | %s | %s',
                                request_id, request.method, request.url.path)
        response = await call_next(request)

        content_type = str(response.headers.get('content-type', '') or '').lower()
        is_streaming = 'ndjson' in content_type or 'stream' in content_type
        is_json = 'application/json' in content_type or '+json' in content_type
        try:
            content_length = int(response.headers.get('content-length') or 0)
        except (TypeError, ValueError):
            content_length = 0

        # 只缓冲「非流式 + JSON + 体积可控」的响应，用于注入 request_id；
        # 其它响应（二进制、大文件、流式）不读取不重建，避免内存开销与内容损坏
        can_inject_request_id = (
            not is_streaming
            and is_json
            and 0 < content_length <= MAX_JSON_INJECT_BYTES
        )
        if can_inject_request_id:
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
            response.headers['Content-Length'] = str(len(encoded_response))
        else:
            response_text = ''

        response.headers[REQUEST_ID_HEADER] = request_id

        cost = round(time.time() - start_time, 3)
        status_code = getattr(response, 'status_code', 0)
        if REQUEST_LOG_RESPONSE:
            log_text = response_text if can_inject_request_id else '[not buffered]'
            request_logger.info('返回响应 | request_id=%s | %s | %s | status=%s | %s秒 | resp=%s',
                                request_id, request.method, request.url.path, status_code, cost,
                                _truncate(mask_sensitive(log_text)))
        else:
            request_logger.info('返回响应 | request_id=%s | %s | %s | status=%s | %s秒',
                                request_id, request.method, request.url.path, status_code, cost)
        return response

    return log_middleware
