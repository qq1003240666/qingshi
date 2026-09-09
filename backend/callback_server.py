from pathlib import Path

import json
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse

load_dotenv(Path(__file__).resolve().parent / '.env')

from modules.common.service import (
    parse_aliyun_callback_form_payload,
    parse_aliyun_video_callback_content,
    verify_aliyun_video_callback_signature,
    handle_aliyun_media_audit_callback_payload,
    handle_wechat_media_audit_callback_payload,
    parse_wechat_message_push_payload,
    verify_wechat_message_push_signature,
)
from utils.logging_utils import setup_logging, get_rotating_file_logger
from db.init_mongodb import init_mongodb_collections

# ---- 初始化 ----
setup_logging()
content_audit_logger = get_rotating_file_logger('CONTENT_AUDIT', 'callback_server.log')
content_audit_logger.info('[CONTENT_AUDIT] ============================================')
content_audit_logger.info('[CONTENT_AUDIT] 青史审核回调服务初始化中...')
content_audit_logger.info('[CONTENT_AUDIT] 初始化 MongoDB 集合...')
init_mongodb_collections()
content_audit_logger.info('[CONTENT_AUDIT] MongoDB 集合初始化完成')

callback_app = FastAPI(title='Qingshi Audit Callback Server')
content_audit_logger.info('[CONTENT_AUDIT] FastAPI 应用创建 | title=%s', 'Qingshi Audit Callback Server')
content_audit_logger.info('[CONTENT_AUDIT] 注册回调端点:')
content_audit_logger.info('[CONTENT_AUDIT]   GET  /                            微信回调验签')
content_audit_logger.info('[CONTENT_AUDIT]   GET  /wechat/message_push        微信回调验签')
content_audit_logger.info('[CONTENT_AUDIT]   POST /                          混合回调接收（微信/阿里云）')
content_audit_logger.info('[CONTENT_AUDIT]   POST /wechat/message_push        微信消息推送接收')
content_audit_logger.info('[CONTENT_AUDIT]   POST /aliyun/media_audit_notify  阿里云媒体审核回调')
content_audit_logger.info('[CONTENT_AUDIT] 审核回调服务已就绪，等待接收回调...')
content_audit_logger.info('[CONTENT_AUDIT] ============================================')


async def handle_wechat_message_push_verify(signature: str = '', timestamp: str = '', nonce: str = '', echostr: str = ''):
    content_audit_logger.info('[CONTENT_AUDIT] 收到微信验签请求 | timestamp=%s | nonce=%s', timestamp, nonce)
    if verify_wechat_message_push_signature(signature, timestamp, nonce):
        content_audit_logger.info('[CONTENT_AUDIT] 微信验签通过')
        return PlainTextResponse(str(echostr or ''))
    content_audit_logger.warning('[CONTENT_AUDIT] 微信验签失败 | signature=%s', (signature or '')[:20])
    return PlainTextResponse('invalid signature', status_code=403)


async def handle_mixed_audit_callback_receive(request: Request):
    # 完整记录请求信息，方便排障
    req_url = str(request.url)
    req_query = dict(request.query_params)
    req_headers = dict(request.headers)
    body_bytes = await request.body()
    body_text = body_bytes.decode('utf-8') if isinstance(body_bytes, (bytes, bytearray)) else str(body_bytes or '')
    content_audit_logger.info(
        '📥 混合审核回调请求 | url=%s | query=%s | headers=%s | body=%s',
        req_url,
        json.dumps(req_query, ensure_ascii=False),
        json.dumps({k: v for k, v in req_headers.items()
                    if k.lower() not in ('authorization', 'cookie')}, ensure_ascii=False),
        body_text[:2000],
    )

    aliyun_form_data = parse_aliyun_callback_form_payload(body_text)
    if aliyun_form_data.get('checksum') and aliyun_form_data.get('content'):
        content_audit_logger.info(
            '📥 识别为阿里云回调表单 | url=%s | checksum=%s | content_preview=%s',
            req_url,
            aliyun_form_data.get('checksum', '')[:20],
            aliyun_form_data.get('content', '')[:500],
        )
        verify_result = verify_aliyun_video_callback_signature(
            aliyun_form_data.get('checksum', ''),
            aliyun_form_data.get('content', ''),
        )
        content_audit_logger.info('📥 阿里云回调验签结果 | url=%s | result=%s', req_url, json.dumps(verify_result, ensure_ascii=False, default=str))
        if not verify_result.get('success') and verify_result.get('verified') is False:
            return PlainTextResponse(verify_result.get('message', 'invalid signature'), status_code=403)
        request_data = parse_aliyun_video_callback_content(aliyun_form_data.get('content', ''))
        content_audit_logger.info('📥 阿里云回调解析结果 | parsed_data=%s', json.dumps(request_data, ensure_ascii=False, default=str))
        handle_result = handle_aliyun_media_audit_callback_payload(request_data if isinstance(request_data, dict) else {})
        if not handle_result.get('success'):
            content_audit_logger.error('独立服务处理阿里云媒体审核回调失败 | message=%s | parsed_data=%s', handle_result.get('message', ''), request_data)
            return PlainTextResponse(handle_result.get('message', 'failed'), status_code=500)
        return PlainTextResponse('success')

    request_data = parse_wechat_message_push_payload(body_text)
    if isinstance(request_data, dict) and (
        'Code' in request_data or 'code' in request_data or (
            ('Data' in request_data or 'data' in request_data)
            and 'Event' not in request_data and 'event' not in request_data
        )
    ):
        content_audit_logger.info('📥 识别为阿里云 JSON 回调 | parsed_data=%s', json.dumps(request_data, ensure_ascii=False, default=str))
        handle_result = handle_aliyun_media_audit_callback_payload(request_data)
        if not handle_result.get('success'):
            content_audit_logger.error('独立服务处理阿里云媒体审核回调失败 | message=%s | parsed_data=%s', handle_result.get('message', ''), request_data)
            return PlainTextResponse(handle_result.get('message', 'failed'), status_code=500)
        return PlainTextResponse('success')
    content_audit_logger.info('📥 微信回调解析结果 | parsed_data=%s', json.dumps(request_data, ensure_ascii=False, default=str))
    handle_result = handle_wechat_media_audit_callback_payload(request_data)
    if not handle_result.get('success'):
        content_audit_logger.error('独立服务处理微信消息推送失败 | message=%s | parsed_data=%s', handle_result.get('message', ''), request_data)
        return PlainTextResponse(handle_result.get('message', 'failed'), status_code=500)
    return PlainTextResponse('success')


@callback_app.get('/')
async def verify_wechat_message_push_root(signature: str = '', timestamp: str = '', nonce: str = '', echostr: str = ''):
    return await handle_wechat_message_push_verify(signature, timestamp, nonce, echostr)


@callback_app.get('/wechat/message_push')
async def verify_wechat_message_push(signature: str = '', timestamp: str = '', nonce: str = '', echostr: str = ''):
    return await handle_wechat_message_push_verify(signature, timestamp, nonce, echostr)


@callback_app.post('/')
async def receive_wechat_message_push_root(request: Request):
    return await handle_mixed_audit_callback_receive(request)


@callback_app.post('/wechat/message_push')
async def receive_wechat_message_push(request: Request):
    return await handle_mixed_audit_callback_receive(request)


@callback_app.post('/aliyun/media_audit_notify')
async def receive_aliyun_media_audit_notify(request: Request):
    return await handle_mixed_audit_callback_receive(request)


if __name__ == '__main__':
    import uvicorn
    content_audit_logger.info('[CONTENT_AUDIT] 启动 uvicorn 服务 | host=0.0.0.0 | port=8001')
    uvicorn.run('callback_server:callback_app', host='0.0.0.0', port=8001, reload=True)
