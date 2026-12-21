import base64
from typing import Any, Dict

import requests

from config import DY_APPID
from utils.logging_utils import get_logger

logger = get_logger('WECHAT_OPENAPI')


def _attach_h5_qrcode(result: Dict[str, Any], scene: str, page: str) -> Dict[str, Any]:
    """小程序码生成成功后，附带同 scene 的 H5 二维码。"""
    from shared.h5_qrcode import generate_h5_page_qrcode

    h5_result = generate_h5_page_qrcode(scene, page)
    if not h5_result.get('success'):
        return h5_result
    result.setdefault('data', {}).update(h5_result.get('data', {}))
    return result


def generate_wechat_unlimited_qrcode(scene: str, page: str, width: int = 430, is_hyaline: bool = True, check_path: bool = False, timeout: int = 15, env_version: str = 'release') -> Dict[str, Any]:
    """统一封装微信不限制小程序码生成。"""
    from modules.profile.service import get_wechat_access_token

    access_token_result = get_wechat_access_token()
    if not access_token_result.get('success'):
        message = str(access_token_result.get('message') or '微信 access_token 获取失败').strip()
        logger.error('微信小程序码获取 access_token 失败 | page=%s | scene_len=%s | message=%s', page, len(str(scene or '')), message)
        return {'success': False, 'data': {}, 'message': message}

    access_token = str(access_token_result.get('data', {}).get('access_token', '')).strip()
    if not access_token:
        logger.error('微信小程序码获取 access_token 失败 | page=%s | scene_len=%s | access_token 为空', page, len(str(scene or '')))
        return {'success': False, 'data': {}, 'message': '微信 access_token 为空'}

    request_url = f'https://api.weixin.qq.com/wxa/getwxacodeunlimit?access_token={access_token}'
    request_body = {
        'scene': str(scene or '').strip(),
        'page': str(page or '').strip(),
        'width': int(width or 430),
        'is_hyaline': bool(is_hyaline),
        'check_path': bool(check_path),
        'env_version': str(env_version or 'release').strip(),
    }
    try:
        response = requests.post(request_url, json=request_body, timeout=timeout)
    except Exception:
        logger.exception('微信小程序码请求异常 | page=%s | scene_len=%s', page, len(str(scene or '')))
        return {'success': False, 'data': {}, 'message': '微信小程序码请求失败'}

    content_type = str(response.headers.get('Content-Type', '')).lower()
    if 'image' in content_type:
        qr_code_base64 = f"data:image/png;base64,{base64.b64encode(response.content).decode('utf-8')}"
        logger.info('微信小程序码生成成功 | page=%s | scene=%s | status=%s', page, scene, response.status_code)
        result = {'success': True, 'data': {'qr_code_base64': qr_code_base64}, 'message': '微信小程序码生成成功'}
        return _attach_h5_qrcode(result, scene, page)

    try:
        response_data = response.json()
        logger.error('微信小程序码生成失败 | page=%s | scene=%s | status=%s | response=%s', page, scene, response.status_code, response_data)
        return {'success': False, 'data': {'response': response_data}, 'message': str(response_data.get('errmsg') or '微信小程序码生成失败')}
    except Exception:
        logger.error('微信小程序码生成失败 | page=%s | scene=%s | status=%s | raw=%s', page, scene, response.status_code, response.text[:500])
        return {'success': False, 'data': {}, 'message': '微信小程序码生成失败'}


def generate_douyin_qrcode(scene: str, page: str, width: int = 430, timeout: int = 15) -> Dict[str, Any]:
    """生成抖音小程序二维码"""
    from modules.profile.service import get_douyin_access_token

    token_result = get_douyin_access_token()
    if not token_result.get('success'):
        message = str(token_result.get('message') or '抖音 access_token 获取失败').strip()
        logger.error('抖音小程序码获取 access_token 失败 | page=%s | scene_len=%s | message=%s', page, len(str(scene or '')), message)
        return {'success': False, 'data': {}, 'message': message}

    access_token = str(token_result.get('data', {}).get('access_token', '')).strip()
    if not access_token:
        logger.error('抖音小程序码获取 access_token 失败 | page=%s | scene_len=%s | access_token 为空', page, len(str(scene or '')))
        return {'success': False, 'data': {}, 'message': '抖音 access_token 为空'}

    full_path = f"{str(page or '').strip()}?scene={str(scene or '').strip()}"
    request_body = {
        'appname': DY_APPID,
        'path': full_path,
        'width': int(width or 430),
    }
    try:
        response = requests.post(
            'https://developer.toutiao.com/api/apps/qrcode',
            headers={'X-Token': access_token, 'Content-Type': 'application/json'},
            json=request_body,
            timeout=timeout,
        )
    except Exception:
        logger.exception('抖音小程序码请求异常 | page=%s | scene=%s', page, scene)
        return {'success': False, 'data': {}, 'message': '抖音小程序码请求失败'}

    content_type = str(response.headers.get('Content-Type', '')).lower()
    if 'image' in content_type:
        qr_code_base64 = f"data:image/png;base64,{base64.b64encode(response.content).decode('utf-8')}"
        logger.info('抖音小程序码生成成功 | page=%s | scene=%s | status=%s', page, scene, response.status_code)
        result = {'success': True, 'data': {'qr_code_base64': qr_code_base64}, 'message': '抖音小程序码生成成功'}
        return _attach_h5_qrcode(result, scene, page)

    try:
        response_data = response.json()
        err_no = response_data.get('err_no', 0)
        err_msg = str(response_data.get('err_tips', '') or response_data.get('message', '')).strip()
        logger.error('抖音小程序码生成失败 | page=%s | scene=%s | err_no=%s | err_tips=%s', page, scene, err_no, err_msg)
        return {'success': False, 'data': {'response': response_data}, 'message': err_msg or '抖音小程序码生成失败'}
    except Exception:
        logger.error('抖音小程序码生成失败 | page=%s | scene=%s | status=%s | raw=%s', page, scene, response.status_code, response.text[:500])
        return {'success': False, 'data': {}, 'message': '抖音小程序码生成失败'}


def generate_platform_qrcode(client_platform: str, scene: str, page: str, width: int = 430, is_hyaline: bool = True, check_path: bool = False, timeout: int = 15, env_version: str = 'release') -> Dict[str, Any]:
    """根据平台生成对应的小程序二维码"""
    if str(client_platform or '').strip() == 'mp-toutiao':
        return generate_douyin_qrcode(scene, page, width, timeout)
    return generate_wechat_unlimited_qrcode(scene, page, width, is_hyaline, check_path, timeout, env_version)
