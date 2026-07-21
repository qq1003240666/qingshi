import base64
from typing import Any, Dict

import requests

from utils.logging_utils import get_logger

logger = get_logger('WECHAT_OPENAPI')


def generate_wechat_unlimited_qrcode(scene: str, page: str, width: int = 430, is_hyaline: bool = True, check_path: bool = False, timeout: int = 15) -> Dict[str, Any]:
    """统一封装微信不限制小程序码生成。"""
    from modules.profile.service import get_wechat_access_token

    access_token_result = get_wechat_access_token()
    if not access_token_result.get('success'):
        message = str(access_token_result.get('message') or '微信 access_token 获取失败').strip()
        logger.error('微信小程序码获取 access_token 失败 | page=%s | scene=%s | message=%s', page, scene, message)
        return {'success': False, 'data': {}, 'message': message}

    access_token = str(access_token_result.get('data', {}).get('access_token', '')).strip()
    if not access_token:
        logger.error('微信小程序码获取 access_token 失败 | page=%s | scene=%s | access_token 为空', page, scene)
        return {'success': False, 'data': {}, 'message': '微信 access_token 为空'}

    request_url = f'https://api.weixin.qq.com/wxa/getwxacodeunlimit?access_token={access_token}'
    request_body = {
        'scene': str(scene or '').strip(),
        'page': str(page or '').strip(),
        'width': int(width or 430),
        'is_hyaline': bool(is_hyaline),
        'check_path': bool(check_path),
    }
    try:
        response = requests.post(request_url, json=request_body, timeout=timeout)
    except Exception:
        logger.exception('微信小程序码请求异常 | page=%s | scene=%s', page, scene)
        return {'success': False, 'data': {}, 'message': '微信小程序码请求失败'}

    content_type = str(response.headers.get('Content-Type', '')).lower()
    if 'image' in content_type:
        qr_code_base64 = f"data:image/png;base64,{base64.b64encode(response.content).decode('utf-8')}"
        logger.info('微信小程序码生成成功 | page=%s | scene=%s | status=%s', page, scene, response.status_code)
        return {'success': True, 'data': {'qr_code_base64': qr_code_base64}, 'message': '微信小程序码生成成功'}

    try:
        response_data = response.json()
        logger.error('微信小程序码生成失败 | page=%s | scene=%s | status=%s | response=%s', page, scene, response.status_code, response_data)
        return {'success': False, 'data': {'response': response_data}, 'message': str(response_data.get('errmsg') or '微信小程序码生成失败')}
    except Exception:
        logger.error('微信小程序码生成失败 | page=%s | scene=%s | status=%s | raw=%s', page, scene, response.status_code, response.text[:500])
        return {'success': False, 'data': {}, 'message': '微信小程序码生成失败'}
