import base64
import datetime
import hashlib
import hmac
import io
import json
import mimetypes
import re
import secrets
import sys
import threading
import time
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
try:
    import importlib.metadata as _metadata
    _green_pkg_version = _metadata.version('alibabacloud_green20220302')
    _tea_openapi_version = _metadata.version('alibabacloud_tea_openapi')
    _tea_util_version = _metadata.version('alibabacloud_tea_util')
except Exception:
    _green_pkg_version = 'unknown'
    _tea_openapi_version = 'unknown'
    _tea_util_version = 'unknown'

try:
    import alibabacloud_tea_openapi as _tea_openapi_pkg
    try:
        from alibabacloud_tea_openapi import websocket_utils_models as _ws_models
        from alibabacloud_tea_openapi import websocket_utils as _ws_pkg
        setattr(_tea_openapi_pkg, 'websocketUtils_models', _ws_models)
        setattr(_tea_openapi_pkg, 'websocketUtils', _ws_pkg)
        sys.modules['alibabacloud_tea_openapi.websocketUtils_models'] = _ws_models
        sys.modules['alibabacloud_tea_openapi.websocketUtils'] = _ws_pkg
    except Exception:
        pass

    from alibabacloud_green20220302.client import Client as AliyunGreenClient
    from alibabacloud_green20220302 import models as green_models
    from alibabacloud_tea_openapi import models as open_api_models
    from alibabacloud_tea_util import models as tea_util_models
except Exception as _green_sdk_import_error:
    import logging as _logging
    import traceback as _traceback
    _logging.getLogger('COMMON').error(
        '阿里云 Green SDK 导入失败 | error=%s | error_type=%s\n'
        '已安装版本: green20220302=%s, tea_openapi=%s, tea_util=%s\n'
        '完整堆栈:\n%s',
        _green_sdk_import_error,
        type(_green_sdk_import_error).__name__,
        _green_pkg_version,
        _tea_openapi_version,
        _tea_util_version,
        _traceback.format_exc(),
    )
    AliyunGreenClient = None
    green_models = None
    open_api_models = None
    tea_util_models = None

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except Exception:
    x509 = None
    hashes = None
    serialization = None
    padding = None
    AESGCM = None

from config import (
    AGREEMENT_DIR,
    ALIBABA_CLOUD_ACCESS_KEY_ID,
    ALIBABA_CLOUD_ACCOUNT_UID,
    ALIBABA_CLOUD_ACCESS_KEY_SECRET,
    ALIBABA_CLOUD_ENDPOINT,
    ALIBABA_CLOUD_REGION_ID,
    ALIBABA_CLOUD_SECURITY_TOKEN,
    ALIYUN_CONTENT_AUDIT_ENABLE,
    DY_CONTENT_AUDIT_ENABLE,
    DY_MEDIA_AUDIT_MAX_FILE_SIZE,
    GREEN_BIZ_TYPE,
    GREEN_CALLBACK_CRYPT_TYPE,
    GREEN_CALLBACK_SEED,
    GREEN_IMAGE_SERVICE,
    GREEN_VIDEO_SERVICE,
    IMAGE_EXTENSIONS,
    MEDIA_AUDIT_ENABLE,
    OSS_ACCESS_KEY_ID,
    OSS_ACCESS_KEY_SECRET,
    OSS_ALLOWED_AUDIO_EXTENSIONS,
    OSS_ALLOWED_BIZ_TYPES,
    OSS_ALLOWED_FILE_EXTENSIONS,
    OSS_ALLOWED_IMAGE_EXTENSIONS,
    OSS_ALLOWED_VIDEO_EXTENSIONS,
    OSS_BUCKET,
    OSS_ENDPOINT,
    OSS_MAX_SINGLE_FILE_SIZE,
    OSS_PUBLIC_BASE_URL,
    OSS_UPLOAD_EXPIRE_SECONDS,
    POSTER_DIR,
    TEXT_AUDIT_ENABLE,
    VIDEO_EXTENSIONS,
    WECHAT_TOKEN_CACHE,
    WX_APPID,
    WX_APPSECRET,
    WX_CONTENT_AUDIT_ENABLE,
    WX_MEDIA_AUDIT_MAX_FILE_SIZE,
    WX_MESSAGE_PUSH_TOKEN,
)
from shared.file_lifecycle import (
    get_upload_file_by_id,
    resolve_upload_file_audit_status,
    resolve_upload_file_usage_status,
    update_upload_file_audit_fields,
    update_upload_file_lifecycle,
)
from shared.media_utils import normalize_media_type
from shared.response import build_api_response
from shared.time_utils import (
    format_time_text,
    format_ymdhms_for_id,
    now_ts,
    parse_request_int_field,
    parse_time_text_to_ts,
)
from shared.uid_utils import (
    generate_message_id,
    generate_upload_file_id,
    is_tmp_user_uid,
)
from shared.user_lookup import (
    get_user_auth_by_uid,
    get_userinfo_by_uid,
)
from modules.message.builders import build_system_content_audit_reject_message
from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('COMMON')
content_audit_logger = get_logger('CONTENT_AUDIT')


def normalize_media_type(content_type: str, file_ext: str) -> str:
    """返回简化类型: 'image' / 'video' / 'file'（前端模板直接匹配）"""
    safe_content_type = str(content_type or '').strip().lower()
    safe_file_ext = str(file_ext or '').strip().lower()
    if safe_content_type.startswith('image/') or safe_file_ext in IMAGE_EXTENSIONS:
        return 'image'
    if safe_content_type.startswith('video/') or safe_file_ext in VIDEO_EXTENSIONS:
        return 'video'
    return 'file'


# ============================================================
# Utility functions
# ============================================================

def read_agreement_text(file_name: str) -> str:
    target_file = AGREEMENT_DIR / file_name
    if not target_file.exists():
        return ''
    return target_file.read_text(encoding='utf-8')


def _read_image_as_base64(file_path: Path, max_width: int = 720, quality: int = 82) -> str:
    """
    读取图片文件并返回base64 data URI。
    如果Pillow可用，则缩放并压缩后编码，减小传输体积；否则直接读取原文件编码。
    """
    mime_type, _ = mimetypes.guess_type(str(file_path))
    if not mime_type:
        ext = file_path.suffix.lower().lstrip('.')
        mime_map = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png',
                    'webp': 'image/webp', 'gif': 'image/gif'}
        mime_type = mime_map.get(ext, 'image/jpeg')

    try:
        from PIL import Image
        img = Image.open(file_path)
        # 转为RGB（去除alpha通道，兼容JPEG输出）
        if img.mode in ('RGBA', 'P', 'LA'):
            background = Image.new('RGB', img.size, (0, 0, 0))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        # 等比缩放
        w, h = img.size
        if w > max_width:
            ratio = max_width / w
            new_h = int(h * ratio)
            img = img.resize((max_width, new_h), Image.LANCZOS)
        # 输出为JPEG到内存
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode('ascii')
        return f'data:image/jpeg;base64,{b64}'
    except ImportError:
        # 服务器未安装Pillow时降级：直接读取原文件
        raw = file_path.read_bytes()
        b64 = base64.b64encode(raw).decode('ascii')
        return f'data:{mime_type};base64,{b64}'
    except Exception:
        logger.exception('图片base64编码失败，降级读取原文件 | file_path=%s', file_path)
        raw = file_path.read_bytes()
        b64 = base64.b64encode(raw).decode('ascii')
        return f'data:{mime_type};base64,{b64}'


def build_launch_poster_list() -> List[Dict[str, Any]]:
    """
    构建启动海报列表，每张海报直接返回base64编码的图片数据。
    海报元数据配置：POSTER_DIR 下的 poster_config.json，格式：
    {
        "version": "20260821",
        "posters": [
            {
                "file_name": "poster-main.jpg",
                "title": "青史",
                "subtitle": "记录生涯 · 传承族谱 · AI智能回顾",
                "slogan": "保留我们来过这个世界的痕迹"
            }
        ]
    }
    """
    if not POSTER_DIR.exists() or not POSTER_DIR.is_dir():
        return []

    # 读取海报配置
    config_path = POSTER_DIR / 'poster_config.json'
    poster_list = []
    config_file_names = []
    poster_meta_map = {}
    version = '20260821'
    if config_path.exists():
        try:
            config_data = json.loads(config_path.read_text(encoding='utf-8'))
            version = str(config_data.get('version', version)).strip() or version
            for item in (config_data.get('posters') or []):
                fn = str(item.get('file_name', '')).strip()
                if fn:
                    config_file_names.append(fn)
                    poster_meta_map[fn] = {
                        'title': str(item.get('title', '')).strip(),
                        'subtitle': str(item.get('subtitle', '')).strip(),
                        'slogan': str(item.get('slogan', '')).strip(),
                    }
        except Exception:
            logger.exception('读取海报配置失败，将使用默认方式')

    for file_name in config_file_names:
        file_path = POSTER_DIR / file_name
        if not file_path.exists() or not file_path.is_file():
            continue
        file_ext = file_path.suffix.lower().lstrip('.')
        if file_ext not in IMAGE_EXTENSIONS:
            continue
        try:
            meta = poster_meta_map.get(file_name, {})
            poster_list.append({
                'id': file_path.stem,
                'image_base64': _read_image_as_base64(file_path),
                'title': meta.get('title', ''),
                'subtitle': meta.get('subtitle', ''),
                'slogan': meta.get('slogan', ''),
            })
        except Exception:
            logger.exception('读取启动海报失败 | file_path=%s', file_path)

    configured_files = set(config_file_names)

    # 再添加配置中未定义的图片（按文件名排序）
    for file_path in sorted([item for item in POSTER_DIR.iterdir() if item.is_file()], key=lambda item: item.name.lower()):
        if file_path.name in configured_files:
            continue
        if file_path.name == 'poster_config.json':
            continue
        file_ext = file_path.suffix.lower().lstrip('.')
        if file_ext not in IMAGE_EXTENSIONS:
            continue
        try:
            poster_list.append({
                'id': file_path.stem,
                'image_base64': _read_image_as_base64(file_path),
                'title': '',
                'subtitle': '',
                'slogan': '',
            })
        except Exception:
            logger.exception('读取启动海报失败 | file_path=%s', file_path)

    return poster_list


def get_launch_poster_version() -> str:
    """获取当前海报版本号"""
    config_path = POSTER_DIR / 'poster_config.json'
    if config_path.exists():
        try:
            config_data = json.loads(config_path.read_text(encoding='utf-8'))
            v = str(config_data.get('version', '')).strip()
            if v:
                return v
        except Exception:
            pass
    return '20260821'


# ============================================================
# OSS Upload functions
# ============================================================

def validate_oss_runtime_config() -> Dict[str, Any]:
    if not OSS_ACCESS_KEY_ID or not OSS_ACCESS_KEY_SECRET or not OSS_BUCKET or not OSS_ENDPOINT:
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    return {'success': True, 'message': 'OSS 运行配置有效'}


def get_oss_upload_host() -> str:
    normalized_endpoint = OSS_ENDPOINT.strip()
    if normalized_endpoint.startswith('http://') or normalized_endpoint.startswith('https://'):
        if '.aliyuncs.com' not in normalized_endpoint:
            return f"{normalized_endpoint.rstrip('/')}/{OSS_BUCKET}"
        return f"https://{OSS_BUCKET}.{normalized_endpoint.split('://', 1)[1].rstrip('/')}"
    return f'https://{OSS_BUCKET}.{normalized_endpoint}'


def build_oss_public_url(object_key: str) -> str:
    normalized_object_key = str(object_key or '').strip().lstrip('/')
    if not normalized_object_key:
        return ''
    if OSS_PUBLIC_BASE_URL:
        return f"{OSS_PUBLIC_BASE_URL.rstrip('/')}/{normalized_object_key}"
    return f"{get_oss_upload_host().rstrip('/')}/{normalized_object_key}"


def extract_file_extension(file_name: str) -> str:
    safe_file_name = str(file_name or '').strip()
    if '.' not in safe_file_name:
        return ''
    return safe_file_name.rsplit('.', 1)[-1].strip().lower()


def build_oss_object_key(uid: str, biz_type: str, of_uid: str, file_ext: str) -> str:
    now_text = format_ymdhms_for_id()
    random_text = secrets.token_hex(3)
    safe_uid = str(uid or '').strip()
    safe_biz_type = str(biz_type or '').strip().lower()
    safe_of_uid = str(of_uid or '').strip()
    return f'{safe_uid}/{safe_of_uid}/{safe_biz_type}/{now_text}_{random_text}.{file_ext}'


def build_oss_post_signature(object_key: str, expire_ts: int, max_file_size: int) -> Dict[str, Any]:
    expire_time = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(int(expire_ts)))
    policy_dict = {
        'expiration': expire_time,
        'conditions': [
            {'bucket': OSS_BUCKET},
            {'key': object_key},
            {'success_action_status': '200'},
            ['content-length-range', 0, max_file_size],
        ]
    }
    policy_text = json.dumps(policy_dict, separators=(',', ':'))
    policy_base64 = base64.b64encode(policy_text.encode('utf-8')).decode('utf-8')
    signature = base64.b64encode(hmac.new(OSS_ACCESS_KEY_SECRET.encode('utf-8'), policy_base64.encode('utf-8'), hashlib.sha1).digest()).decode('utf-8')
    return {
        'policy': policy_base64,
        'signature': signature,
        'OSSAccessKeyId': OSS_ACCESS_KEY_ID,
        'success_action_status': '200',
        'key': object_key,
    }


def format_file_size_limit_text(file_size: int) -> str:
    safe_file_size = max(int(file_size or 0), 0)
    if safe_file_size >= 1024 * 1024 * 1024:
        value = safe_file_size / (1024 * 1024 * 1024)
        return f'{value:.0f}GB' if float(value).is_integer() else f'{value:.1f}GB'
    if safe_file_size >= 1024 * 1024:
        value = safe_file_size / (1024 * 1024)
        return f'{value:.0f}MB' if float(value).is_integer() else f'{value:.1f}MB'
    if safe_file_size >= 1024:
        value = safe_file_size / 1024
        return f'{value:.0f}KB' if float(value).is_integer() else f'{value:.1f}KB'
    return f'{safe_file_size}B'


def build_oss_http_date() -> str:
    return time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())


def build_oss_authorization_header(object_key: str, method: str, date_text: str) -> str:
    canonical_resource = f"/{OSS_BUCKET}/{str(object_key or '').lstrip('/')}"
    canonical_string = f'{method}\n\n\n{date_text}\n{canonical_resource}'
    signature = base64.b64encode(hmac.new(OSS_ACCESS_KEY_SECRET.encode('utf-8'), canonical_string.encode('utf-8'), hashlib.sha1).digest()).decode('utf-8')
    return f'OSS {OSS_ACCESS_KEY_ID}:{signature}'


def list_oss_objects(prefix: str, max_keys: int = 100) -> Dict[str, Any]:
    safe_prefix = str(prefix or '').strip().lstrip('/')
    if not safe_prefix:
        return {'success': False, 'message': 'prefix 不能为空', 'data': {'object_key_list': []}}
    runtime_result = validate_oss_runtime_config()
    if not runtime_result['success']:
        return {'success': False, 'message': runtime_result['message'], 'data': {'object_key_list': []}}
    safe_max_keys = max(1, min(int(max_keys or 100), 1000))
    date_text = build_oss_http_date()
    authorization_header = build_oss_authorization_header('', 'GET', date_text)
    request_url = f"{get_oss_upload_host().rstrip('/')}/"
    try:
        response = requests.get(
            request_url,
            params={'prefix': safe_prefix, 'max-keys': str(safe_max_keys)},
            headers={
                'Date': date_text,
                'Authorization': authorization_header,
                'Host': f"{OSS_BUCKET}.{OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')}"
            },
            timeout=10
        )
        if response.status_code != 200:
            logger.warning('OSS 列举文件失败 | prefix: %s | status_code: %s | body: %s', safe_prefix, response.status_code, (response.text or '')[:500])
            return {'success': False, 'message': 'OSS 列举文件失败', 'data': {'object_key_list': []}}
        root = ET.fromstring(response.text or '')
        object_key_list = []
        for contents_node in root.findall('.//{*}Contents'):
            key_text = contents_node.findtext('{*}Key', default='')
            safe_key = str(key_text or '').strip().lstrip('/')
            if safe_key:
                object_key_list.append(safe_key)
        return {'success': True, 'message': 'OSS 列举文件成功', 'data': {'object_key_list': object_key_list}}
    except Exception:
        logger.exception('OSS 列举对象异常 | prefix: %s', safe_prefix)
        return {'success': False, 'message': 'OSS 列举文件异常', 'data': {'object_key_list': []}}


def delete_oss_object(object_key: str) -> Dict[str, Any]:
    safe_object_key = str(object_key or '').strip().lstrip('/')
    if not safe_object_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    runtime_result = validate_oss_runtime_config()
    if not runtime_result['success']:
        return runtime_result
    date_text = build_oss_http_date()
    authorization_header = build_oss_authorization_header(safe_object_key, 'DELETE', date_text)
    request_url = f"{get_oss_upload_host().rstrip('/')}/{safe_object_key}"
    try:
        response = requests.delete(
            request_url,
            headers={'Date': date_text, 'Authorization': authorization_header, 'Host': f"{OSS_BUCKET}.{OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')}"},
            timeout=10
        )
        if response.status_code not in {200, 204, 404}:
            return {'success': False, 'message': 'OSS 删除文件失败'}
        return {'success': True, 'message': 'OSS 删除成功'}
    except Exception:
        logger.exception('OSS 删除对象异常 | object_key: %s', safe_object_key)
        return {'success': False, 'message': 'OSS 删除文件异常'}


def check_user_storage_quota(quota_document: Dict[str, Any], upload_size: int) -> Dict[str, Any]:
    storage_limit_bytes = int(quota_document.get('storage_limit_bytes', 0) or 0)
    used_bytes = int(quota_document.get('used_bytes', 0) or 0)
    reserved_bytes = int(quota_document.get('reserved_bytes', 0) or 0)
    if storage_limit_bytes <= 0:
        return {'success': False, 'message': '当前用户未配置有效存储配额'}
    if used_bytes + reserved_bytes + int(upload_size or 0) > storage_limit_bytes:
        return {'success': False, 'message': '上传后将超过当前用户存储上限'}
    return {'success': True, 'message': '配额校验通过'}


def can_operate_upload_target(current_uid: str, target_document: Dict[str, Any], target_type: str = 'user_profile') -> bool:
	safe_target_type = str(target_type or '').strip()
	if safe_target_type == 'org_profile':
		manage_uids = [str(uid).strip() for uid in (target_document.get('manage_uids') or []) if str(uid).strip()]
		return bool(current_uid and current_uid in manage_uids)
	target_uid = str(target_document.get('uid', '')).strip()
	if not current_uid or not target_uid:
		return False
	if current_uid == target_uid:
		return True
	manage_uids = [str(uid).strip() for uid in (target_document.get('manage_uids') or []) if str(uid).strip()]
	return current_uid in manage_uids


def get_upload_target_document(target_type: str, of_uid: str) -> Dict[str, Any]:
	safe_target_type = str(target_type or '').strip()
	safe_of_uid = str(of_uid or '').strip()
	if not safe_target_type or not safe_of_uid:
		return {}
	if safe_target_type == 'org_profile':
		from modules.organization.service import get_org_profile
		return get_org_profile(safe_of_uid)
	return get_userinfo_by_uid(safe_of_uid)


def get_allowed_upload_extensions(biz_type: str) -> set:
	"""按业务类型返回允许的上传扩展名集合，防止上传 html/js/svg 等可执行内容。"""
	safe_biz_type = str(biz_type or '').strip().lower()
	image_ext_set = set(OSS_ALLOWED_IMAGE_EXTENSIONS)
	video_ext_set = set(OSS_ALLOWED_VIDEO_EXTENSIONS)
	file_ext_set = set(OSS_ALLOWED_FILE_EXTENSIONS)
	audio_ext_set = set(OSS_ALLOWED_AUDIO_EXTENSIONS)
	if safe_biz_type in {'avatar', 'tmp_avatar', 'family_image', 'engraving', 'homepage', 'ai_avatar_icon'}:
		return image_ext_set
	if safe_biz_type in {'career_media', 'time_capsule'}:
		return image_ext_set | video_ext_set
	if safe_biz_type == 'ai_avatar_voice':
		return audio_ext_set
	if safe_biz_type == 'attachment':
		return file_ext_set
	return image_ext_set | video_ext_set | audio_ext_set | file_ext_set


def validate_single_upload_request(request_data: Dict[str, Any], current_uid: str) -> Dict[str, Any]:
	biz_type = str(request_data.get('biz_type', '')).strip().lower()
	of_uid = str(request_data.get('of_uid', '')).strip()
	target_type = str(request_data.get('target_type', '')).strip() or ('user_profile' if biz_type in {'avatar', 'tmp_avatar'} else 'user_profile')
	custom_object_key = str(request_data.get('custom_object_key', '')).strip().lstrip('/')
	if biz_type not in OSS_ALLOWED_BIZ_TYPES:
		return {'success': False, 'message': 'biz_type 不允许上传'}
	if not of_uid:
		return {'success': False, 'message': '缺少 of_uid'}
	if target_type == 'homepage_zip':
		return {'success': False, 'message': '主页 ZIP 请改用 /homepage/get_zip_upload_signature 专用上传接口'}
	if target_type not in {'user_profile', 'tmp_user_profile', 'org_profile'}:
		return {'success': False, 'message': 'target_type 不支持'}
	if target_type == 'org_profile' and biz_type not in {'avatar', 'career_media'}:
		return {'success': False, 'message': '组织当前仅支持头像和生涯事件图片上传'}
	file_name = str(request_data.get('file_name', '')).strip()
	file_size = parse_request_int_field(request_data.get('file_size', 0), default=0)
	content_type = str(request_data.get('content_type', '')).strip().lower()
	file_ext = extract_file_extension(file_name)
	if not file_name or not file_ext:
		return {'success': False, 'message': '文件名或扩展名无效'}
	if file_ext in {'heic', 'heif'}:
		return {'success': False, 'message': '暂不支持 HEIC/HEIF 格式，请先转成 JPG 再上传（可用青史插件自带的 heic2jpg.py，或在手机相机设置里改为「兼容性最佳」）'}
	if file_ext not in get_allowed_upload_extensions(biz_type):
		return {'success': False, 'message': f'不支持的文件类型：{file_ext}'}
	if file_size is None or file_size <= 0:
		return {'success': False, 'message': '文件大小必须大于 0'}
	if file_size > OSS_MAX_SINGLE_FILE_SIZE:
		return {'success': False, 'message': f'文件大小超过单文件限制 {format_file_size_limit_text(OSS_MAX_SINGLE_FILE_SIZE)}'}
	if custom_object_key:
		safe_current_uid = str(current_uid or '').strip()
		if not safe_current_uid or not custom_object_key.startswith(f'{safe_current_uid}/'):
			return {'success': False, 'message': 'custom_object_key 必须位于当前用户目录下'}
		if '..' in custom_object_key or '\\' in custom_object_key:
			return {'success': False, 'message': 'custom_object_key 包含非法路径'}
		if not custom_object_key.endswith(f'.{file_ext}'):
			return {'success': False, 'message': 'custom_object_key 扩展名与文件不匹配'}
	return {'success': True, 'message': '上传请求校验通过', 'data': {'biz_type': biz_type, 'of_uid': of_uid, 'file_name': file_name, 'file_ext': file_ext, 'content_type': content_type, 'file_size': file_size, 'target_type': target_type, 'custom_object_key': custom_object_key}}


def build_uploaded_file_info(upload_file: Dict[str, Any], uploaded_at_text: str) -> Dict[str, Any]:
    return {
        'upload_file_id': str(upload_file.get('upload_file_id', '')).strip(),
        'url': build_oss_public_url(str(upload_file.get('object_key', '')).strip()),
        'object_key': str(upload_file.get('object_key', '')).strip(),
        'file_name': str(upload_file.get('file_name', '')).strip(),
        'file_size': int(upload_file.get('file_size', 0) or 0),
        'content_type': str(upload_file.get('content_type', '')).strip(),
        'uploaded_at': uploaded_at_text
    }


def build_upload_file_document(upload_file: Dict[str, Any], uploaded_at_text: str, usage_status: str = 'pending', audit_status: str = 'pending') -> Dict[str, Any]:
    return {
        'upload_file_id': str(upload_file.get('upload_file_id', '')).strip(),
        'uid': str(upload_file.get('uid', '')).strip(),
        'biz_type': str(upload_file.get('biz_type', '')).strip(),
        'object_key': str(upload_file.get('object_key', '')).strip(),
        'file_name': str(upload_file.get('file_name', '')).strip(),
        'file_ext': str(upload_file.get('file_ext', '')).strip(),
        'content_type': str(upload_file.get('content_type', '')).strip(),
        'file_size': int(upload_file.get('file_size', 0) or 0),
        'usage_status': usage_status, 'audit_status': audit_status, 'status': 'active',
        'target_type': str(upload_file.get('target_type', '')).strip(),
        'of_uid': str(upload_file.get('of_uid', '')).strip(),
        'url': build_oss_public_url(str(upload_file.get('object_key', '')).strip()),
        'created_at': str(upload_file.get('created_at', uploaded_at_text)).strip() or uploaded_at_text,
        'updated_at': uploaded_at_text
    }


def get_upload_file_for_delete(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    upload_file_id = str(request_data.get('upload_file_id', '')).strip()
    file_url = str(request_data.get('url', '')).strip()
    query = {'uid': current_uid}
    if upload_file_id:
        query['upload_file_id'] = upload_file_id
    elif file_url:
        query['url'] = file_url
    else:
        return {}
    result = db_operator.find_one('upload_files', query)
    return result['data'] if result['success'] and result['data'] else {}


def is_pending_upload_file_expired(upload_file: Dict[str, Any]) -> bool:
    created_at = parse_time_text_to_ts(upload_file.get('created_at', ''))
    if created_at <= 0:
        return False
    return now_ts() > created_at + OSS_UPLOAD_EXPIRE_SECONDS + 120


def resolve_target_update_data(biz_type: str, file_url: str, remove: bool = False) -> Optional[Dict[str, Any]]:
    """头像类上传直接更新 user_profile.avatar；其他类型只记录到 upload_files，
    后续创建事件/胶囊/雕刻时再关联 URL。"""
    if biz_type in {'avatar', 'tmp_avatar'}:
        return {'avatar': '' if remove else file_url}
    # 非头像类型：不需要更新目标文档，返回空 dict 表示跳过
    return {'__skip__': True}


def build_avatar_object_prefix(uid: str, of_uid: str, biz_type: str) -> str:
    """构建用户头像 OSS 对象前缀"""
    safe_uid = str(uid or '').strip()
    safe_of_uid = str(of_uid or '').strip()
    safe_biz_type = str(biz_type or '').strip().lower()
    return f'{safe_uid}/{safe_of_uid}/{safe_biz_type}/'


def cleanup_avatar_directory_history(upload_file: Dict[str, Any]) -> Dict[str, Any]:
    """头像上传后清理历史头像：删除 OSS 文件 + upload_files 记录 + 扣减配额

    查询条件：uid=操作者, of_uid=被修改用户, biz_type=avatar/tmp_avatar
    排除当前 upload_file_id，其余全部走统一删除逻辑。
    """
    if not isinstance(upload_file, dict) or not upload_file:
        return {'success': False, 'message': '上传文件信息无效'}
    uid = str(upload_file.get('uid', '')).strip()
    of_uid = str(upload_file.get('of_uid', '')).strip()
    biz_type = str(upload_file.get('biz_type', '')).strip().lower()
    current_upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    if not uid or not of_uid or not current_upload_file_id:
        return {'success': False, 'message': '上传文件信息不完整'}
    # 直接从 upload_files 查询同 uid + of_uid + biz_type 的历史头像记录
    query = {
        'uid': uid,
        'of_uid': of_uid,
        'biz_type': biz_type,
        'upload_file_id': {'$ne': current_upload_file_id},
    }
    old_upload_files_result = db_operator.find_many('upload_files', query)
    old_upload_file_list = old_upload_files_result.get('data', []) if old_upload_files_result.get('success') else []
    if not old_upload_file_list:
        return {'success': True, 'message': '无历史头像需要清理', 'data': {'deleted_count': 0, 'released_bytes': 0}}
    cleanup_result = cleanup_upload_files_and_release_quota(old_upload_file_list, scene_name='历史头像')
    if not cleanup_result.get('success'):
        logger.warning('历史头像统一清理失败 | message: %s', cleanup_result.get('message', ''))
    return cleanup_result


# ============================================================
# Content Audit functions
# ============================================================

def get_wechat_audit_openid(uid: str) -> str:
    auth_document = get_user_auth_by_uid(uid)
    return str(auth_document.get('wx_openid', '')).strip() if isinstance(auth_document, dict) else ''


def get_douyin_audit_openid(uid: str) -> str:
    auth_document = get_user_auth_by_uid(uid)
    return str(auth_document.get('dy_openid', '')).strip() if isinstance(auth_document, dict) else ''


def _detect_audit_platform(uid: str) -> str:
    """根据用户绑定的 openid 判断所属平台: wechat / douyin / unknown"""
    wx_openid = get_wechat_audit_openid(uid)
    if wx_openid:
        return 'wechat'
    dy_openid = get_douyin_audit_openid(uid)
    if dy_openid:
        return 'douyin'
    return 'unknown'


def get_text_audit_scene_value(scene_name: str) -> int:
    safe_scene_name = str(scene_name or '').strip().lower()
    scene_map = {
        'profile': 1, 'edit_userinfo': 1, 'report': 2, 'report_image': 2,
        'comment': 2, 'message_action': 2, 'family': 4, 'send_add_family_member': 4,
        'career': 4, 'add_event': 4, 'edit_event': 4, 'time_capsule': 4, 'time_capsule_create': 4,
    }
    return int(scene_map.get(safe_scene_name, 4))


def build_text_audit_fields(field_mapping: Dict[str, Any]) -> List[Dict[str, str]]:
    result = []
    if not isinstance(field_mapping, dict):
        return result
    for field_name, field_value in field_mapping.items():
        safe_field_name = str(field_name or '').strip()
        safe_text = str(field_value or '').strip()
        if not safe_field_name or not safe_text:
            continue
        result.append({'field': safe_field_name, 'text': safe_text})
    return result


def wechat_msg_sec_check(uid: str, content: str, scene: int = 4, title: str = '', nickname: str = '', signature: str = '') -> Dict[str, Any]:
    safe_content = str(content or '').strip()
    if not safe_content:
        content_audit_logger.info('📤 微信文本审核 | uid=%s | scene=%s | 跳过=文本为空', uid, scene)
        return {'success': True, 'message': '无文本需要审核', 'data': {'suggest': 'pass'}}
    if not TEXT_AUDIT_ENABLE or not WX_CONTENT_AUDIT_ENABLE:
        content_audit_logger.info('📤 微信文本审核 | uid=%s | scene=%s | 跳过=未启用审核', uid, scene)
        return {'success': True, 'message': '未启用微信内容审核', 'data': {'suggest': 'pass'}}
    from modules.profile.service import get_wechat_access_token as _get_wx_token
    access_token_result = _get_wx_token()
    if not access_token_result.get('success'):
        return {'success': False, 'message': access_token_result.get('message') or '微信 access_token 获取失败', 'data': {}}
    openid = get_wechat_audit_openid(uid)
    if not openid:
        content_audit_logger.warning(
            '📤 微信文本审核 | uid=%s | scene=%s | 跳过=无微信openid | content_len=%s',
            uid, scene, len(safe_content or ''),
        )
        return {'success': True, 'message': '当前账号未绑定微信 openid，跳过微信文本审核', 'data': {'suggest': 'pass', 'skipped': True}}
    request_url = f"https://api.weixin.qq.com/wxa/msg_sec_check?access_token={str(access_token_result.get('data', {}).get('access_token', '')).strip()}"
    request_body = {'openid': openid, 'scene': int(scene or 4), 'version': 2, 'content': safe_content}
    if title:
        request_body['title'] = str(title).strip()
    if nickname:
        request_body['nickname'] = str(nickname).strip()
    if signature:
        request_body['signature'] = str(signature).strip()
    content_audit_logger.info(
        '📤 微信文本审核请求 | uid=%s | scene=%s | body_len=%s',
        uid, scene, len(json.dumps(request_body, ensure_ascii=False)),
    )
    try:
        response_data = requests.post(request_url, json=request_body, timeout=3).json()
    except requests.exceptions.Timeout:
        content_audit_logger.warning(
            '📤 微信文本审核超时自动放行 | uid=%s | scene=%s | content_len=%s',
            uid, scene, len(safe_content or ''),
        )
        return {'success': True, 'message': '内容审核超时，已自动放行', 'data': {'suggest': 'pass', 'skipped': True, 'reason': 'timeout'}}
    except Exception:
        logger.exception('微信文本内容审核请求失败 | uid: %s | scene: %s', uid, scene)
        return {'success': False, 'message': '微信文本内容审核请求失败', 'data': {}}

    # 仅记录结果标识，不打印第三方响应正文
    _wechat_response_text = json.dumps(response_data, ensure_ascii=False, default=str)
    content_audit_logger.info(
        '📤 微信文本审核返回 | uid=%s | scene=%s | errcode=%s | response_len=%s',
        uid, scene, response_data.get('errcode'), len(_wechat_response_text),
    )

    _raw_errcode = response_data.get('errcode')
    errcode = int(_raw_errcode) if _raw_errcode is not None else 0
    if errcode != 0:
        return {'success': False, 'message': str(response_data.get('errmsg') or '微信文本内容审核失败'), 'data': {'response': response_data}}
    result_data = response_data.get('result', {}) if isinstance(response_data.get('result'), dict) else {}
    suggest = str(result_data.get('suggest', '')).strip().lower() or 'pass'
    label = int(result_data.get('label', 100) or 100)
    content_audit_logger.info(
        '📤 微信文本审核结果 | uid=%s | scene=%s | suggest=%s | label=%s | trace_id=%s',
        uid, scene, suggest, label, str(response_data.get('trace_id', '')).strip(),
    )
    if suggest in {'risky', 'review'}:
        return {'success': False, 'message': '提交内容未通过平台内容审核，请修改后重试', 'data': {'suggest': suggest, 'label': label, 'trace_id': str(response_data.get('trace_id', '')).strip(), 'detail': result_data.get('detail', []) if isinstance(result_data.get('detail'), list) else []}}
    return {'success': True, 'message': '微信文本内容审核通过', 'data': {'suggest': suggest, 'label': label, 'trace_id': str(response_data.get('trace_id', '')).strip()}}


def _submit_douyin_text_antidirt(content: str) -> Dict[str, Any]:
    """调用抖音 api/v2/tags/text/antidirt 文本安全检测"""
    safe_content = str(content or '').strip()
    if not safe_content:
        return {'success': True, 'message': '无文本需要审核', 'data': {'suggest': 'pass'}}
    if not DY_CONTENT_AUDIT_ENABLE:
        content_audit_logger.info('🎵 抖音文本审核 | 跳过=未启用审核')
        return {'success': True, 'message': '未启用抖音内容审核', 'data': {'suggest': 'pass'}}
    from modules.profile.service import get_douyin_access_token as _get_dy_token
    access_token_result = _get_dy_token()
    if not access_token_result.get('success'):
        return {'success': False, 'message': access_token_result.get('message') or '抖音 access_token 获取失败', 'data': {}}
    access_token = str(access_token_result.get('data', {}).get('access_token', '')).strip()
    if not access_token:
        return {'success': False, 'message': '抖音 access_token 为空', 'data': {}}
    request_url = 'https://developer.toutiao.com/api/v2/tags/text/antidirt'
    request_body = {'tasks': [{'content': safe_content}]}
    content_audit_logger.info(
        '🎵 抖音文本审核请求 | content_len=%s',
        len(safe_content or ''),
    )
    try:
        response_data = requests.post(
            request_url,
            json=request_body,
            headers={'X-Token': access_token, 'Content-Type': 'application/json'},
            timeout=5,
        ).json()
    except requests.exceptions.Timeout:
        content_audit_logger.warning('🎵 抖音文本审核超时自动放行 | content_len=%s', len(safe_content or ''))
        return {'success': True, 'message': '内容审核超时，已自动放行', 'data': {'suggest': 'pass', 'skipped': True, 'reason': 'timeout'}}
    except Exception:
        logger.exception('抖音文本内容审核请求失败')
        return {'success': False, 'message': '抖音文本内容审核请求失败', 'data': {}}
    content_audit_logger.info(
        '🎵 抖音文本审核返回 | response_len=%s | log_id=%s',
        len(json.dumps(response_data, ensure_ascii=False, default=str)), response_data.get('log_id', ''),
    )
    log_id = str(response_data.get('log_id', '')).strip()
    data_list = response_data.get('data', [])
    if not isinstance(data_list, list) or not data_list:
        return {'success': True, 'message': '抖音文本审核通过（无结果）', 'data': {'suggest': 'pass', 'log_id': log_id}}
    for item in data_list:
        item_code = int(item.get('code', 0) or 0)
        if item_code != 0:
            return {'success': False, 'message': f'抖音文本审核失败: code={item_code}, msg={item.get("msg", "")}', 'data': {'log_id': log_id}}
        predicts = item.get('predicts', []) or []
        for predict in predicts:
            if predict.get('hit') is True:
                model_name = str(predict.get('model_name', '')).strip()
                content_audit_logger.warning('🎵 抖音文本审核命中 | log_id=%s | model=%s', log_id, model_name)
                return {'success': False, 'message': '提交内容未通过平台内容审核，请修改后重试', 'data': {'suggest': 'block', 'log_id': log_id, 'task_id': str(item.get('task_id', '')).strip()}}
    return {'success': True, 'message': '抖音文本审核通过', 'data': {'suggest': 'pass', 'log_id': log_id}}


def _submit_aliyun_text_moderation(content: str, data_type: str = 'comment_detection') -> Dict[str, Any]:
    """调用阿里云 Green TextModeration 接口审核文本"""
    if not content or not ALIYUN_CONTENT_AUDIT_ENABLE:
        return {'success': True, 'message': '跳过阿里云文本审核', 'data': {'suggest': 'pass', 'skipped': True}}
    try:
        client = create_aliyun_green_client()
        request = green_models.TextModerationRequest(
            service=data_type,
            service_parameters=json.dumps({
                'content': content,
            }, ensure_ascii=False),
        )
        runtime = tea_util_models.RuntimeOptions(read_timeout=8000, connect_timeout=3000)
        response = client.text_moderation_with_options(request, runtime)
        if int(response.status_code or 0) != 200:
            content_audit_logger.warning('阿里云文本审核 HTTP 异常 | status=%s | 放行', response.status_code)
            return {'success': True, 'message': '阿里云文本审核请求异常，已放行', 'data': {'suggest': 'pass', 'skipped': True}}
        body = response.body
        body_code = int(getattr(body, 'code', 0) or 0)
        if body_code != 200:
            content_audit_logger.warning('阿里云文本审核 code=%s | 放行', body_code)
            return {'success': True, 'message': '阿里云文本审核服务异常，已放行', 'data': {'suggest': 'pass', 'skipped': True}}
        body_data = getattr(body, 'data', None)
        if not body_data:
            return {'success': True, 'message': '阿里云文本审核通过', 'data': {'suggest': 'pass'}}
        labels = str(getattr(body_data, 'labels', '') or '').strip()
        risk_words = str(getattr(body_data, 'risk_words', '') or '').strip()
        content_audit_logger.info('阿里云文本审核结果 | labels=%s | risk_word_count=%s', labels, len(risk_words))
        if labels or risk_words:
            return {'success': False, 'message': '提交内容未通过平台内容审核，请修改后重试', 'data': {'suggest': 'block', 'labels': labels, 'risk_words': risk_words}}
        return {'success': True, 'message': '阿里云文本审核通过', 'data': {'suggest': 'pass'}}
    except Exception as error:
        content_audit_logger.warning('阿里云文本审核异常，自动放行 | error=%s', error)
        return {'success': True, 'message': '阿里云文本审核异常，已自动放行', 'data': {'suggest': 'pass', 'skipped': True, 'reason': str(error)}}


def audit_text_fields_before_save(uid: str, scene_name: str, field_mapping: Dict[str, Any]) -> Dict[str, Any]:
    if not TEXT_AUDIT_ENABLE:
        content_audit_logger.info('⏭️ 文本审核已关闭，跳过 | uid=%s | scene=%s', uid, scene_name)
        return {'success': True, 'message': '文本审核已关闭', 'data': {'suggest': 'pass', 'skipped': True}}
    audit_fields = build_text_audit_fields(field_mapping)
    if not audit_fields:
        return {'success': True, 'message': '无需要审核的文本字段', 'data': {'fields': []}}
    content_audit_logger.info(
        '📝 文字审核入口 | uid=%s | scene=%s | fields=%s',
        uid, scene_name, json.dumps([{f['field']: f['text'][:50]} for f in audit_fields], ensure_ascii=False),
    )
    scene_value = get_text_audit_scene_value(scene_name)
    title_text = next((item['text'] for item in audit_fields if item['field'] in {'title', 'nickname'}), '')
    nickname_text = next((item['text'] for item in audit_fields if item['field'] == 'nickname'), '')
    signature_text = next((item['text'] for item in audit_fields if item['field'] in {'bio', 'signature'}), '')
    merged_content = '\n'.join(item['text'] for item in audit_fields)

    audit_platform = _detect_audit_platform(uid)

    # 微信用户 → 微信文本审核
    if audit_platform == 'wechat':
        return wechat_msg_sec_check(uid, merged_content, scene=scene_value, title=title_text, nickname=nickname_text, signature=signature_text)

    # 抖音用户 → 抖音文本安全检测
    if audit_platform == 'douyin':
        content_audit_logger.info('🎵 文字审核 → 抖音 | uid=%s', uid)
        dy_result = _submit_douyin_text_antidirt(merged_content)
        if dy_result.get('success'):
            return dy_result
        content_audit_logger.warning('🎵 抖音文本审核失败，回退阿里云 | uid=%s | reason=%s', uid, dy_result.get('message', ''))
        if ALIYUN_CONTENT_AUDIT_ENABLE:
            return _submit_aliyun_text_moderation(merged_content)
        return {'success': True, 'message': '抖音审核失败，当前无备用审核通道，已放行', 'data': {'suggest': 'pass', 'skipped': True}}

    # 未知平台 → 阿里云文本审核兜底
    if ALIYUN_CONTENT_AUDIT_ENABLE:
        content_audit_logger.info('📝 文字审核 → 阿里云 | uid=%s | platform=%s', uid, audit_platform)
        return _submit_aliyun_text_moderation(merged_content)

    content_audit_logger.info('📝 文字审核 | uid=%s | platform=%s | 跳过=无可用审核通道', uid, audit_platform)
    return {'success': True, 'message': '无可用审核通道，已放行', 'data': {'suggest': 'pass', 'skipped': True}}


def should_start_media_audit_for_upload_file(upload_file: Dict[str, Any]) -> bool:
    if not MEDIA_AUDIT_ENABLE:
        return False
    if not WX_CONTENT_AUDIT_ENABLE and not ALIYUN_CONTENT_AUDIT_ENABLE and not DY_CONTENT_AUDIT_ENABLE:
        return False
    content_type = str(upload_file.get('content_type', '')).strip().lower()
    if content_type.startswith('image/') or content_type.startswith('video/'):
        return True
    file_ext = str(upload_file.get('file_ext', '')).strip().lower()
    if file_ext in IMAGE_EXTENSIONS:
        return True
    return False


def get_upload_file_audit_scene_name(upload_file: Dict[str, Any]) -> str:
    biz_type = str(upload_file.get('biz_type', '')).strip().lower()
    scene_map = {'career_media': 'career', 'family_image': 'family', 'attachment': 'general', 'time_capsule': 'time_capsule', 'engraving': 'engraving', 'homepage': 'homepage'}
    return scene_map.get(biz_type, 'general')


def _submit_wx_media_check_async(upload_file: Dict[str, Any], file_url: str, media_type: str) -> Dict[str, Any]:
    """调用微信 media_check_async 接口发起异步媒体审核

    微信 errcode=-1 的特殊情况：实测表明即使 errcode=-1（系统繁忙），
    微信仍会受理审核任务并通过异步回调返回结果。因此 errcode=-1 不应视为失败，
    不重试、不回退阿里云，标记为已提交等待回调即可。
    """
    from modules.profile.service import get_wechat_access_token as _get_wx_token
    access_token_result = _get_wx_token()
    if not access_token_result.get('success'):
        return {'success': False, 'message': f'获取微信 access_token 失败: {access_token_result.get("message", "")}'}
    access_token = str(access_token_result.get('data', {}).get('access_token', '')).strip()
    if not access_token:
        return {'success': False, 'message': '微信 access_token 为空'}
    operator_uid = str(upload_file.get('uid', '')).strip()
    openid = get_wechat_audit_openid(operator_uid)
    if not openid:
        return {'success': False, 'message': '当前用户未绑定微信 openid，无法发起微信审核'}
    wx_media_type = 2 if media_type == 'image' else 3
    request_url = f'https://api.weixin.qq.com/wxa/media_check_async?access_token={access_token}'
    request_body = {
        'media_url': file_url,
        'media_type': wx_media_type,
        'version': 2,
        'openid': openid,
        'scene': 3,
    }
    try:
        response_data = requests.post(request_url, json=request_body, timeout=12).json()
    except Exception:
        logger.exception('微信 media_check_async 请求异常')
        return {'success': False, 'message': '微信 media_check_async 请求异常'}

    # 完整打印微信接口返回
    content_audit_logger.info(
        '📤 微信审核接口返回 | upload_file_id=%s | response=%s',
        upload_file.get('upload_file_id', ''),
        json.dumps(response_data, ensure_ascii=False, default=str),
    )

    _raw_errcode = response_data.get('errcode')
    errcode = int(_raw_errcode) if _raw_errcode is not None else -1
    errmsg = str(response_data.get('errmsg', '')).strip()
    trace_id = str(response_data.get('trace_id', '')).strip()

    if errcode == 0:
        # 正常成功
        if not trace_id:
            return {'success': False, 'message': '微信 media_check_async errcode=0 但未返回 trace_id'}
        return {'success': True, 'message': '微信审核任务已提交', 'trace_id': trace_id}

    if errcode == -1:
        # 微信系统繁忙，但实测仍会受理任务并推送回调。不重试，不回退。
        content_audit_logger.warning(
            '⚠️ 微信审核 errcode=-1（系统繁忙），仍视为已提交，等待回调 | upload_file_id=%s | errmsg=%s | trace_id=%s',
            upload_file.get('upload_file_id', ''), errmsg, trace_id or '(空)',
        )
        return {
            'success': True,
            'message': '微信审核已提交(errcode=-1，等待回调)',
            'trace_id': trace_id,  # 可能为空，回调处理需兼容
            'errcode': -1,
        }

    # 其他错误码（40001/40003/43104 等真实失败），回退阿里云
    logger.error('微信 media_check_async 真实失败 | errcode=%s | errmsg=%s', errcode, errmsg)
    return {'success': False, 'message': f'微信 media_check_async 失败: errcode={errcode}, errmsg={errmsg}'}


def _submit_aliyun_image_sync_audit(upload_file: Dict[str, Any], file_url: str) -> Dict[str, Any]:
    """调用阿里云内容安全 2.0 图片同步审核接口（ImageModeration），直接返回审核结果"""
    if green_models is None or tea_util_models is None:
        return {'success': False, 'message': '阿里云 Green Python SDK 未安装'}
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    if not upload_file_id:
        return {'success': False, 'message': '上传记录缺少 upload_file_id'}
    if not file_url:
        return {'success': False, 'message': '图片地址为空'}
    data_id = f'{upload_file_id}_{int(time.time())}'
    try:
        client = create_aliyun_green_client()
        request = green_models.ImageModerationRequest(
            service='baselineCheck',
            service_parameters=json.dumps({
                'imageUrl': file_url,
                'dataId': data_id,
            }, ensure_ascii=False),
        )
        runtime = tea_util_models.RuntimeOptions(read_timeout=15000, connect_timeout=5000)
        response = client.image_moderation_with_options(request, runtime)
        if int(response.status_code or 0) != 200:
            return {'success': False, 'message': f'阿里云图片审核 HTTP {response.status_code}'}
        body = response.body
        body_code = int(getattr(body, 'code', 0) or 0)
        if body_code != 200:
            body_msg = getattr(body, 'message', '') or getattr(body, 'msg', '')
            return {'success': False, 'message': f'阿里云图片审核返回错误: code={body_code}, msg={body_msg}'}
        body_data = getattr(body, 'data', None)
        if not body_data:
            return {'success': False, 'message': '阿里云图片审核返回 data 为空'}
        results = getattr(body_data, 'result', []) or []
        if not results:
            return {'success': True, 'message': '阿里云审核通过（无风险结果）', 'suggest': 'pass', 'results': [], 'data_id': data_id}
        result_list = []
        all_pass = True
        for item in results:
            label = str(getattr(item, 'label', '') or '').strip()
            confidence = float(getattr(item, 'confidence', 0) or 0)
            risk_level = str(getattr(item, 'risk_level', '') or '').strip()
            result_list.append({'label': label, 'confidence': confidence, 'riskLevel': risk_level})
            if label and label.lower() not in {'nonlabel', 'normal', ''}:
                all_pass = False
        if all_pass:
            return {'success': True, 'message': '阿里云审核通过', 'suggest': 'pass', 'results': result_list, 'data_id': data_id}
        return {'success': True, 'message': '阿里云审核不通过', 'suggest': 'block', 'results': result_list, 'data_id': data_id}
    except Exception as error:
        logger.exception('阿里云图片审核请求异常 | upload_file_id=%s', upload_file_id)
        return {'success': False, 'message': f'阿里云图片审核请求异常: {error}'}


def get_aliyun_green_video_endpoint() -> str:
    safe_region = str(ALIBABA_CLOUD_REGION_ID or '').strip() or 'cn-shanghai'
    return f'green-cip.{safe_region}.aliyuncs.com'


def get_aliyun_video_callback_url() -> str:
    # 阿里云审核回调一律走阿里云专用端点（/aliyun/message_push），不得借用微信推送地址：
    # 微信端点是纯 wxa_media_check 处理，收到阿里云格式回调会静默丢弃导致审核结果不落库
    return str(GREEN_CALLBACK_URL or '').strip()


def get_aliyun_video_callback_seed() -> str:
    return str(GREEN_CALLBACK_SEED or WX_MESSAGE_PUSH_TOKEN or '').strip()


def create_aliyun_green_client() -> Any:
    if AliyunGreenClient is None or open_api_models is None:
        raise RuntimeError('阿里云 Green Python SDK 未安装')
    config = open_api_models.Config(
        access_key_id=ALIBABA_CLOUD_ACCESS_KEY_ID,
        access_key_secret=ALIBABA_CLOUD_ACCESS_KEY_SECRET,
        security_token=ALIBABA_CLOUD_SECURITY_TOKEN or None,
        region_id=ALIBABA_CLOUD_REGION_ID,
        endpoint=get_aliyun_green_video_endpoint(),
        read_timeout=10000,
        connect_timeout=5000,
    )
    return AliyunGreenClient(config)


def _submit_aliyun_video_detection_task(upload_file: Dict[str, Any], file_url: str) -> Dict[str, Any]:
    """按新版 VideoModeration 接口提交 videoDetection 任务。"""
    if green_models is None or tea_util_models is None:
        return {'success': False, 'message': '阿里云 Green Python SDK 未安装'}
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    if not upload_file_id:
        return {'success': False, 'message': '上传记录缺少 upload_file_id'}
    if not file_url:
        return {'success': False, 'message': '视频地址为空'}
    callback_url = get_aliyun_video_callback_url()
    callback_seed = get_aliyun_video_callback_seed()
    if not callback_url:
        return {'success': False, 'message': '阿里云视频审核 callback 地址未配置'}
    if not callback_seed:
        return {'success': False, 'message': '阿里云视频审核 callback seed 未配置'}
    try:
        client = create_aliyun_green_client()
        request = green_models.VideoModerationRequest(
            service=GREEN_VIDEO_SERVICE,
            service_parameters=json.dumps({
                'url': file_url,
                'dataId': upload_file_id,
                'callback': callback_url,
                'seed': callback_seed,
                'cryptType': str(GREEN_CALLBACK_CRYPT_TYPE or 'SHA256').strip() or 'SHA256',
            }, ensure_ascii=False),
        )
        runtime = tea_util_models.RuntimeOptions(read_timeout=10000, connect_timeout=5000)
        response = client.video_moderation_with_options(request, runtime)
        if int(response.status_code or 0) != 200:
            return {'success': False, 'message': f'阿里云视频审核提交 HTTP {response.status_code}'}
        body = response.body
        body_code = int(getattr(body, 'code', 0) or 0)
        if body_code != 200:
            return {'success': False, 'message': f'阿里云视频审核提交失败: code={body_code}, msg={getattr(body, "message", "")}' }
        body_data = getattr(body, 'data', None)
        task_id = str(getattr(body_data, 'task_id', '') or '').strip()
        if not task_id:
            return {'success': False, 'message': '阿里云视频审核提交成功但未返回 taskId'}
        data_id = str(getattr(body_data, 'data_id', '') or upload_file_id).strip() or upload_file_id
        return {
            'success': True,
            'message': '阿里云视频审核任务已提交',
            'task_id': task_id,
            'data_id': data_id,
            'request_id': str(getattr(body, 'request_id', '') or '').strip(),
            'callback_url': callback_url,
        }
    except Exception as error:
        logger.exception('阿里云 VideoModeration 提交异常 | upload_file_id=%s', upload_file_id)
        return {'success': False, 'message': f'阿里云视频审核提交异常: {error}'}


def _query_aliyun_video_detection_result(task_id: str) -> Dict[str, Any]:
    if green_models is None or tea_util_models is None:
        return {'success': False, 'message': '阿里云 Green Python SDK 未安装', 'completed': False}
    safe_task_id = str(task_id or '').strip()
    if not safe_task_id:
        return {'success': False, 'message': '缺少 taskId', 'completed': False}
    try:
        client = create_aliyun_green_client()
        request = green_models.VideoModerationResultRequest(
            service=GREEN_VIDEO_SERVICE,
            service_parameters=json.dumps({'taskId': safe_task_id}, ensure_ascii=False),
        )
        runtime = tea_util_models.RuntimeOptions(read_timeout=10000, connect_timeout=5000)
        response = client.video_moderation_result_with_options(request, runtime)
        if int(response.status_code or 0) != 200:
            return {'success': False, 'message': f'阿里云视频结果查询 HTTP {response.status_code}', 'completed': False}
        body = response.body
        body_code = int(getattr(body, 'code', 0) or 0)
        if body_code != 200:
            return {'success': False, 'message': f'阿里云视频结果查询失败: code={body_code}, msg={getattr(body, "message", "")}', 'completed': False}
        body_data = getattr(body, 'data', None)
        data_map = body_data.to_map() if body_data and hasattr(body_data, 'to_map') else {}
        frame_result = data_map.get('FrameResult') or {}
        audio_result = data_map.get('AudioResult') or {}
        risk_level = str(data_map.get('RiskLevel', '') or '').strip().lower()
        completed = bool(data_map) and bool(risk_level or frame_result or audio_result)
        return {
            'success': True,
            'message': '阿里云视频结果获取成功',
            'completed': completed,
            'data': data_map,
            'request_id': str(getattr(body, 'request_id', '') or '').strip(),
        }
    except Exception as error:
        logger.exception('阿里云 VideoModerationResult 查询异常 | task_id=%s', safe_task_id)
        return {'success': False, 'message': f'阿里云视频结果查询异常: {error}', 'completed': False}


def _normalize_aliyun_video_result_suggest(result_data: Dict[str, Any]) -> str:
    if not isinstance(result_data, dict):
        return 'review'
    risk_level_list = []
    for value in [result_data.get('RiskLevel')]:
        safe_value = str(value or '').strip().lower()
        if safe_value:
            risk_level_list.append(safe_value)
    frame_result = result_data.get('FrameResult') or {}
    audio_result = result_data.get('AudioResult') or {}
    for value in [frame_result.get('RiskLevel'), audio_result.get('RiskLevel')]:
        safe_value = str(value or '').strip().lower()
        if safe_value:
            risk_level_list.append(safe_value)
    if any(level in {'high', 'risky', 'block'} for level in risk_level_list):
        return 'risky'
    if any(level in {'medium', 'review'} for level in risk_level_list):
        return 'review'
    if any(level in {'low', 'none', 'pass', 'normal'} for level in risk_level_list):
        return 'pass'
    frame_summarys = frame_result.get('FrameSummarys') or []
    audio_summarys = audio_result.get('AudioSummarys') or []
    if frame_summarys or audio_summarys:
        return 'review'
    return 'review'


def build_aliyun_callback_checksum(account_uid: str, seed: str, content_text: str, crypt_type: str = 'SHA256') -> str:
    source_text = f'{str(account_uid or "").strip()}{str(seed or "").strip()}{str(content_text or "")}'
    safe_crypt_type = str(crypt_type or 'SHA256').strip().upper() or 'SHA256'
    if safe_crypt_type == 'SM3':
        return hashlib.new('sm3', source_text.encode('utf-8')).hexdigest()
    return hashlib.sha256(source_text.encode('utf-8')).hexdigest()


def parse_aliyun_callback_form_payload(body_text: str) -> Dict[str, str]:
    parsed_query = urllib.parse.parse_qs(str(body_text or '').strip(), keep_blank_values=True)
    return {
        'checksum': str((parsed_query.get('checksum') or [''])[0] or '').strip(),
        'content': str((parsed_query.get('content') or [''])[0] or '').strip(),
    }


def verify_aliyun_video_callback_signature(checksum: str, content_text: str) -> Dict[str, Any]:
    safe_checksum = str(checksum or '').strip().lower()
    safe_content_text = str(content_text or '')
    callback_seed = get_aliyun_video_callback_seed()
    account_uid = str(ALIBABA_CLOUD_ACCOUNT_UID or '').strip()
    crypt_type = str(GREEN_CALLBACK_CRYPT_TYPE or 'SHA256').strip().upper() or 'SHA256'
    if not safe_checksum or not safe_content_text:
        return {'success': False, 'verified': False, 'message': '阿里云 callback 缺少 checksum 或 content'}
    if not callback_seed:
        return {'success': True, 'verified': False, 'message': '阿里云 callback seed 未配置，跳过验签'}
    if not account_uid:
        return {'success': True, 'verified': False, 'message': '阿里云账号 UID 未配置，跳过验签'}
    try:
        expected_checksum = build_aliyun_callback_checksum(account_uid, callback_seed, safe_content_text, crypt_type)
    except Exception as error:
        return {'success': False, 'verified': False, 'message': f'阿里云 callback 验签异常: {error}'}
    is_verified = safe_checksum == str(expected_checksum or '').strip().lower()
    return {
        'success': is_verified,
        'verified': is_verified,
        'message': '阿里云 callback 验签成功' if is_verified else '阿里云 callback checksum 校验失败',
        'data': {'expected_checksum': expected_checksum, 'crypt_type': crypt_type},
    }


def parse_aliyun_video_callback_content(content_text: str) -> Dict[str, Any]:
    try:
        parsed_data = json.loads(str(content_text or '').strip())
        return parsed_data if isinstance(parsed_data, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def handle_aliyun_video_callback_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
    content_audit_logger.info('阿里云视频审核回调处理 | data=%s', json.dumps(request_data, ensure_ascii=False, default=str))
    callback_code = int(request_data.get('Code', request_data.get('code', 0)) or 0)
    if callback_code in {280, 288}:
        return {'success': True, 'message': f'阿里云视频审核仍在处理中: code={callback_code}'}
    if callback_code != 200:
        return {'success': False, 'message': f'阿里云视频回调 code 异常: {callback_code}'}
    result_data = request_data.get('Data') if isinstance(request_data.get('Data'), dict) else request_data.get('data', {})
    if not isinstance(result_data, dict) or not result_data:
        return {'success': False, 'message': '阿里云视频回调缺少 Data'}
    task_id = str(result_data.get('TaskId', result_data.get('taskId', '')) or '').strip()
    data_id = str(result_data.get('DataId', result_data.get('dataId', '')) or '').strip()
    upload_file = None
    if task_id:
        upload_file_result = db_operator.find_one('upload_files', {'audit_task_id': task_id})
        if upload_file_result.get('success') and upload_file_result.get('data'):
            upload_file = upload_file_result['data']
    if not upload_file and data_id:
        upload_file = get_upload_file_by_id(data_id)
    if not upload_file and data_id:
        upload_file_result = db_operator.find_one('upload_files', {'audit_data_id': data_id})
        if upload_file_result.get('success') and upload_file_result.get('data'):
            upload_file = upload_file_result['data']
    if not upload_file:
        return {'success': False, 'message': f'阿里云视频回调未匹配上传记录: task_id={task_id}, data_id={data_id}'}
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    scene_name = get_upload_file_audit_scene_name(upload_file)
    update_upload_file_audit_fields(upload_file_id, {
        'audit_task_id': task_id or str(upload_file.get('audit_task_id', '')).strip(),
        'audit_data_id': data_id or str(upload_file.get('audit_data_id', '')).strip(),
        'audit_request_id': str(request_data.get('RequestId', request_data.get('requestId', '')) or '').strip(),
        'audit_result_risk_level': str(result_data.get('RiskLevel', result_data.get('riskLevel', '')) or '').strip(),
        'audit_result_audio': result_data.get('AudioResult', result_data.get('audioResult', {})) if isinstance(result_data.get('AudioResult', result_data.get('audioResult', {})), dict) else {},
        'audit_result_frame': result_data.get('FrameResult', result_data.get('frameResult', {})) if isinstance(result_data.get('FrameResult', result_data.get('frameResult', {})), dict) else {},
        'audit_result_ext': result_data.get('Ext', result_data.get('ext', {})) if isinstance(result_data.get('Ext', result_data.get('ext', {})), dict) else {},
    })
    refreshed_upload_file = get_upload_file_by_id(upload_file_id) or upload_file
    suggest = _normalize_aliyun_video_result_suggest(result_data)
    if suggest == 'pass':
        _process_audit_pass(refreshed_upload_file, scene_name, 'aliyun')
        return {'success': True, 'message': '阿里云视频审核通过已处理'}
    _process_audit_reject(refreshed_upload_file, scene_name, 'aliyun', suggest)
    return {'success': True, 'message': f'阿里云视频审核不通过已处理: {suggest}'}


def _poll_aliyun_video_result_and_process(upload_file_id: str, task_id: str, scene_name: str, interval_seconds: int = 10, max_attempts: int = 90) -> None:
    safe_upload_file_id = str(upload_file_id or '').strip()
    safe_task_id = str(task_id or '').strip()
    if not safe_upload_file_id or not safe_task_id:
        return
    for attempt in range(1, max_attempts + 1):
        time.sleep(max(int(interval_seconds or 10), 1))
        upload_file = get_upload_file_by_id(safe_upload_file_id)
        if not upload_file:
            logger.warning('阿里云视频轮询结束：上传记录不存在 | upload_file_id=%s', safe_upload_file_id)
            return
        if resolve_upload_file_audit_status(upload_file) == 'invalid':
            logger.info('阿里云视频轮询结束：上传记录已失效 | upload_file_id=%s', safe_upload_file_id)
            return
        result = _query_aliyun_video_detection_result(safe_task_id)
        if not result.get('success'):
            logger.warning('阿里云视频结果查询失败 | upload_file_id=%s | attempt=%s | message=%s', safe_upload_file_id, attempt, result.get('message', ''))
            continue
        if not result.get('completed'):
            logger.info('阿里云视频结果未就绪 | upload_file_id=%s | attempt=%s', safe_upload_file_id, attempt)
            continue
        result_data = result.get('data', {}) if isinstance(result.get('data'), dict) else {}
        suggest = _normalize_aliyun_video_result_suggest(result_data)
        update_upload_file_audit_fields(safe_upload_file_id, {
            'audit_request_id': result.get('request_id', ''),
            'audit_result_risk_level': str(result_data.get('RiskLevel', '') or '').strip(),
            'audit_result_audio': result_data.get('AudioResult', {}),
            'audit_result_frame': result_data.get('FrameResult', {}),
            'audit_result_ext': result_data.get('Ext', {}),
        })
        refreshed_upload_file = get_upload_file_by_id(safe_upload_file_id) or upload_file
        if suggest == 'pass':
            _process_audit_pass(refreshed_upload_file, scene_name, 'aliyun')
        else:
            _process_audit_reject(refreshed_upload_file, scene_name, 'aliyun', suggest)
        return
    logger.error('阿里云视频结果轮询超时 | upload_file_id=%s | task_id=%s', safe_upload_file_id, safe_task_id)
    update_upload_file_lifecycle(
        safe_upload_file_id,
        extra_data={
            'audit_submit_failed': True,
            'audit_submit_failed_reason': f'aliyun_video: result polling timeout | task_id={safe_task_id}',
            'audit_submit_failed_at': now_ts(),
        },
    )


def _process_audit_pass(upload_file: Dict[str, Any], scene_name: str, audit_source: str) -> Dict[str, Any]:
    """审核通过：更新 audit_status 为 active"""
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    update_result = update_upload_file_lifecycle(
        upload_file_id,
        audit_status='active',
        extra_data={
            'audit_result_suggest': 'pass',
            'audit_source': audit_source,
        },
    )
    content_audit_logger.info(
        '%s审核通过 | upload_file_id=%s | source=%s',
        scene_name, upload_file_id, audit_source,
    )
    return update_result


def _process_audit_reject(upload_file: Dict[str, Any], scene_name: str, audit_source: str, suggest: str = 'risky') -> Dict[str, Any]:
    """审核不通过：失效文件 + 释放配额 + 清理业务引用 + 发送系统通知"""
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    operator_uid = str(upload_file.get('uid', '')).strip()
    invalidate_result = invalidate_upload_file_after_audit_reject(upload_file, scene_name)
    if operator_uid:
        try:
            message_document = build_system_content_audit_reject_message(operator_uid, upload_file, scene_name)
            insert_result = db_operator.insert_one('messages', message_document)
            if not insert_result.get('success'):
                content_audit_logger.warning('审核拒绝系统消息写入失败 | upload_file_id=%s', upload_file_id)
        except Exception:
            logger.exception('发送审核拒绝系统消息异常 | upload_file_id=%s', upload_file_id)
    content_audit_logger.info(
        '%s审核不通过 | upload_file_id=%s | source=%s | suggest=%s | invalidate=%s',
        scene_name, upload_file_id, audit_source, suggest, invalidate_result.get('success'),
    )
    return invalidate_result


def start_media_audit_jobs(upload_file_ids: List[str], scene_name: str) -> None:
    """发起媒体审核任务：按平台优先选择审核通道（微信→微信审核，抖音→阿里云兜底），均失败则阿里云兜底。"""
    if not upload_file_ids:
        return
    if not MEDIA_AUDIT_ENABLE:
        logger.info('媒体审核已关闭，跳过媒体审核任务 | count=%s | scene=%s', len(upload_file_ids), scene_name)
        return
    logger.info('开始媒体审核任务 | count=%s | scene=%s', len(upload_file_ids), scene_name)
    for upload_file_id in upload_file_ids:
        safe_id = str(upload_file_id or '').strip()
        if not safe_id:
            continue
        upload_file_result = db_operator.find_one('upload_files', {'upload_file_id': safe_id})
        if not upload_file_result.get('success') or not upload_file_result.get('data'):
            logger.warning('审核任务：未找到上传记录 | upload_file_id=%s', safe_id)
            continue
        upload_file = upload_file_result['data']
        file_size = int(upload_file.get('file_size', 0) or 0)
        file_url = str(upload_file.get('url', '')).strip()
        if not file_url:
            logger.warning('审核任务：文件URL为空 | upload_file_id=%s', safe_id)
            continue
        media_type = normalize_media_type(
            str(upload_file.get('content_type', '')).strip(),
            str(upload_file.get('file_ext', '')).strip(),
        )
        audit_started = False

        # 阶段一：根据用户登录平台选择优先审核通道
        operator_uid = str(upload_file.get('uid', '')).strip()
        audit_platform = _detect_audit_platform(operator_uid)

        if audit_platform == 'wechat' and file_size <= WX_MEDIA_AUDIT_MAX_FILE_SIZE:
            wx_result = _submit_wx_media_check_async(upload_file, file_url, media_type)
            if wx_result.get('success'):
                trace_id = str(wx_result.get('trace_id', '')).strip()
                update_upload_file_lifecycle(
                    safe_id,
                    extra_data={'audit_task_id': trace_id, 'audit_task_type': 'wechat'},
                )
                content_audit_logger.info(
                    '📤 媒体审核 → 微信 | upload_file_id=%s | file_size=%sKB | trace_id=%s',
                    safe_id, round(file_size / 1024, 1), trace_id,
                )
                logger.info('微信审核已提交 | upload_file_id=%s | trace_id=%s', safe_id, trace_id)
                audit_started = True
            else:
                content_audit_logger.warning(
                    '⚠️ 微信审核提交失败，回退阿里云 | upload_file_id=%s | reason=%s',
                    safe_id, wx_result.get('message', ''),
                )
                logger.warning('微信审核提交失败，回退阿里云 | upload_file_id=%s | reason=%s', safe_id, wx_result.get('message', ''))
        elif audit_platform == 'douyin':
            content_audit_logger.info(
                '🎵 抖音用户 → 阿里云审核 | upload_file_id=%s | uid=%s | platform=douyin',
                safe_id, operator_uid,
            )
        elif audit_platform == 'wechat' and file_size > WX_MEDIA_AUDIT_MAX_FILE_SIZE:
            content_audit_logger.info(
                '📤 微信用户文件>10MB → 阿里云审核 | upload_file_id=%s | file_size=%sKB',
                safe_id, round(file_size / 1024, 1),
            )
        else:
            content_audit_logger.info(
                '⏭️ 未识别平台 → 阿里云审核 | upload_file_id=%s | uid=%s | platform=unknown',
                safe_id, operator_uid,
            )

        # 阶段二：阿里云兜底审核（微信不可用/抖音用户/未识别平台均走此通道）
        if not audit_started:
            fallback_reason = '微信审核失败' if audit_platform == 'wechat' else ('抖音平台' if audit_platform == 'douyin' else '未识别平台')
            if media_type == 'image':
                content_audit_logger.info(
                    '📤 图片审核 → 阿里云 | upload_file_id=%s | file_size=%sKB | platform=%s | reason=%s',
                    safe_id, round(file_size / 1024, 1), audit_platform, fallback_reason,
                )
                threading.Thread(
                    target=_run_aliyun_audit_and_process,
                    args=(safe_id, file_url, scene_name, upload_file),
                    daemon=True,
                ).start()
            elif media_type == 'video':
                content_audit_logger.info(
                    '📤 视频审核 → 阿里云 | upload_file_id=%s | file_size=%sKB | platform=%s | reason=%s',
                    safe_id, round(file_size / 1024, 1), audit_platform, fallback_reason,
                )
                aliyun_video_result = _submit_aliyun_video_detection_task(upload_file, file_url)
                if aliyun_video_result.get('success'):
                    audit_task_id = str(aliyun_video_result.get('task_id', '') or safe_id).strip()
                    update_upload_file_lifecycle(
                        safe_id,
                        extra_data={
                            'audit_task_id': audit_task_id,
                            'audit_task_type': 'aliyun_video_callback',
                            'audit_source': 'aliyun',
                            'audit_data_id': str(aliyun_video_result.get('data_id', '') or safe_id).strip(),
                            'audit_request_id': str(aliyun_video_result.get('request_id', '') or '').strip(),
                            'audit_callback_url': str(aliyun_video_result.get('callback_url', '') or '').strip(),
                            'audit_submit_failed': False,
                        },
                    )
                    logger.info('阿里云视频审核已提交 | upload_file_id=%s | audit_task_id=%s', safe_id, audit_task_id)
                else:
                    fail_reason = aliyun_video_result.get('message', '阿里云视频审核提交失败')
                    logger.error('阿里云视频审核提交失败 | upload_file_id=%s | reason=%s', safe_id, fail_reason)
                    content_audit_logger.warning(
                        '⚠️ 视频审核提交失败 | upload_file_id=%s | reason=%s',
                        safe_id, fail_reason,
                    )
                    update_upload_file_lifecycle(
                        safe_id,
                        extra_data={
                            'audit_submit_failed': True,
                            'audit_submit_failed_reason': f'aliyun_video: {fail_reason}',
                            'audit_submit_failed_at': now_ts(),
                        },
                    )
            else:
                fail_reason = f'media_type={media_type}，不支持自动审核'
                logger.warning(
                    '审核任务：全部审核通道不可用 | upload_file_id=%s | type=%s | size=%s',
                    safe_id, media_type, file_size,
                )
                content_audit_logger.warning(
                    '⚠️ 审核提交失败 | upload_file_id=%s | reason=%s',
                    safe_id, fail_reason,
                )
                update_upload_file_lifecycle(
                    safe_id,
                    extra_data={
                        'audit_submit_failed': True,
                        'audit_submit_failed_reason': fail_reason,
                        'audit_submit_failed_at': now_ts(),
                    },
                )


def _run_aliyun_audit_and_process(upload_file_id: str, file_url: str, scene_name: str, upload_file: Dict[str, Any]) -> None:
    """后台线程执行阿里云同步审核并处理结果"""
    try:
        content_audit_logger.info('🔍 阿里云审核开始 | upload_file_id=%s | file_url=%s', upload_file_id, file_url)
        aliyun_result = _submit_aliyun_image_sync_audit(upload_file, file_url)
        if aliyun_result.get('success'):
            suggest = aliyun_result.get('suggest', 'pass')
            if suggest == 'pass':
                _process_audit_pass(upload_file, scene_name, 'aliyun')
            else:
                _process_audit_reject(upload_file, scene_name, 'aliyun', suggest)
        else:
            fail_reason = aliyun_result.get('message', '阿里云审核提交失败')
            logger.error('阿里云图片审核失败 | upload_file_id=%s | reason=%s', upload_file_id, fail_reason)
            update_upload_file_lifecycle(
                upload_file_id,
                extra_data={
                    'audit_submit_failed': True,
                    'audit_submit_failed_reason': f'aliyun: {fail_reason}',
                    'audit_submit_failed_at': now_ts(),
                },
            )
    except Exception:
        logger.exception('阿里云审核后台线程异常 | upload_file_id=%s', upload_file_id)
        update_upload_file_lifecycle(
            upload_file_id,
            extra_data={
                'audit_submit_failed': True,
                'audit_submit_failed_reason': 'aliyun: 审核线程异常',
                'audit_submit_failed_at': now_ts(),
            },
        )


# ============================================================
# WeChat message push verification (for audit callback)
# ============================================================

def verify_wechat_message_push_signature(signature: str, timestamp: str, nonce: str) -> bool:
    if not WX_MESSAGE_PUSH_TOKEN:
        return False
    tmp_list = sorted([WX_MESSAGE_PUSH_TOKEN, str(timestamp or ''), str(nonce or '')])
    tmp_str = ''.join(tmp_list)
    return signature == hashlib.sha1(tmp_str.encode('utf-8')).hexdigest()


def parse_wechat_message_push_payload(body_text: str) -> Dict[str, Any]:
    """解析微信消息推送 body，兼容 JSON 和 XML 两种格式。
    微信 wxa_media_check 事件推送使用 JSON 格式（version=2），
    其他传统消息推送使用 XML 格式。
    """
    if not body_text or not body_text.strip():
        return {}
    text = body_text.strip()
    # 优先尝试 JSON 解析（wxa_media_check 等新接口）
    if text.startswith('{') or text.startswith('['):
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, TypeError):
            pass
    # 回退 XML 解析（传统消息推送）
    try:
        root = ET.fromstring(text)
        result = {}
        for child in root:
            result[child.tag] = child.text or ''
        return result
    except Exception:
        return {}


def handle_wechat_media_audit_callback_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """处理微信媒体审核异步回调（wxa_media_check 事件推送）

    微信 version=2 回调为 JSON 格式，字段示例：
      - Event/event: "wxa_media_check"
      - trace_id: 审核任务追踪 ID，对应于 upload_files.audit_task_id
      - result.suggest: 综合建议（pass/risky/review）
      - detail: 数组（非字符串），每项含 suggest/label/errcode
      - errcode: 回调错误码，0 表示有效
    """
    content_audit_logger.info('微信审核回调处理 | data=%s', json.dumps(request_data, ensure_ascii=False, default=str))
    # 兼容大小写（XML 用 Event，JSON 可能用 Event 或 event）
    event_type = str(request_data.get('Event', '') or request_data.get('event', '')).strip()
    if event_type != 'wxa_media_check':
        content_audit_logger.info('非媒体审核事件，跳过 | Event=%s', event_type)
        return {'success': True, 'message': f'非媒体审核事件: {event_type}'}

    trace_id = str(request_data.get('trace_id', '')).strip()
    upload_file = None

    if trace_id:
        # 正常路径：通过 trace_id 精确匹配
        upload_file_result = db_operator.find_one('upload_files', {'audit_task_id': trace_id})
        if upload_file_result.get('success') and upload_file_result.get('data'):
            upload_file = upload_file_result['data']
        else:
            content_audit_logger.warning('回调未通过 trace_id 匹配上传记录 | trace_id=%s', trace_id)
    else:
        content_audit_logger.warning('回调缺少 trace_id，无法精确匹配')

    # 降级匹配：trace_id 为空或未匹配时，尝试通过回调时间窗口内的 pending 审核记录匹配
    if not upload_file:
        recent_window = int(time.time()) - 300  # 5分钟窗口
        fallback_result = db_operator.find_many(
            'upload_files',
            {
                'audit_task_type': 'wechat',
                'audit_status': 'pending',
            },
			limit=1,
            sort=[('created_at', -1)],
        )
        if fallback_result.get('success') and fallback_result.get('data'):
            candidate = fallback_result['data'][0]
            created_ts = int(candidate.get('created_at', 0) or 0)
            if created_ts >= recent_window:
                upload_file = candidate
                content_audit_logger.info(
                    '降级匹配成功 | upload_file_id=%s | 匹配方式=时间窗口(wechat pending)',
                    candidate.get('upload_file_id', ''),
                )

    if not upload_file:
        content_audit_logger.error('回调完全无法匹配上传记录 | trace_id=%s | data=%s', trace_id, json.dumps(request_data, ensure_ascii=False))
        return {'success': False, 'message': f'未匹配上传记录: trace_id={trace_id}'}

    upload_file_id = str(upload_file.get('upload_file_id', ''))
    scene_name = get_upload_file_audit_scene_name(upload_file)

    # 回调 errcode=-1008 表示下载错误（媒体链接无效），也视为审核不通过
    callback_errcode = int(request_data.get('errcode', 0) or 0)
    if callback_errcode == -1008:
        content_audit_logger.warning('微信回调下载错误 | upload_file_id=%s | trace_id=%s', upload_file_id, trace_id)
        _process_audit_reject(upload_file, scene_name, 'wechat', 'download_error')
        return {'success': True, 'message': '微信审核下载错误已处理'}

    # 提取审核建议：优先从 result.suggest 取，降级从 detail 数组中取
    suggest = ''
    result_obj = request_data.get('result')
    if isinstance(result_obj, dict):
        suggest = str(result_obj.get('suggest', '')).strip().lower()

    if not suggest:
        detail_raw = request_data.get('detail')
        if isinstance(detail_raw, list) and detail_raw:
            # JSON 格式：detail 是数组
            for item in detail_raw:
                if isinstance(item, dict):
                    item_suggest = str(item.get('suggest', '')).strip().lower()
                    if item_suggest in ('risky', 'review'):
                        suggest = item_suggest
                        break
                    elif item_suggest == 'pass':
                        suggest = 'pass'
            if not suggest and isinstance(detail_raw[0], dict):
                suggest = str(detail_raw[0].get('suggest', '')).strip().lower()
        elif isinstance(detail_raw, str):
            # XML 格式：detail 是 JSON 字符串
            try:
                detail_list = json.loads(detail_raw)
                if isinstance(detail_list, list) and detail_list:
                    suggest = str(detail_list[0].get('suggest', '')).strip().lower()
            except (json.JSONDecodeError, TypeError):
                pass

    if not suggest:
        content_audit_logger.warning('回调无法提取 suggest | upload_file_id=%s | trace_id=%s | data=%s', upload_file_id, trace_id, json.dumps(request_data, ensure_ascii=False))
        return {'success': False, 'message': '回调缺少 suggest'}

    content_audit_logger.info('微信审核结果 | upload_file_id=%s | trace_id=%s | suggest=%s', upload_file_id, trace_id, suggest)

    # 匹配成功后，确保更新 trace_id（如果是降级匹配的）
    if trace_id and not str(upload_file.get('audit_task_id', '')).strip():
        update_upload_file_audit_fields(upload_file_id, {'audit_task_id': trace_id})

    if suggest == 'pass':
        _process_audit_pass(upload_file, scene_name, 'wechat')
        return {'success': True, 'message': '微信审核通过已处理'}
    else:
        _process_audit_reject(upload_file, scene_name, 'wechat', suggest)
        return {'success': True, 'message': f'微信审核不通过已处理: {suggest}'}


def handle_aliyun_media_audit_callback_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """处理阿里云 Green 媒体审核异步回调
    回调 JSON 结构：
      - code: 状态码，200 表示成功
      - data[].dataId: 审核任务 ID，对应于 upload_files.audit_task_id
      - data[].results[].suggestion: pass/block/review
    """
    content_audit_logger.info('阿里云审核回调 | data=%s', json.dumps(request_data, ensure_ascii=False, default=str))

    result_data = request_data.get('Data') if isinstance(request_data.get('Data'), dict) else request_data.get('data')
    if isinstance(result_data, dict):
        return handle_aliyun_video_callback_payload(request_data)

    callback_code = int(request_data.get('code', 0) or 0)
    if callback_code != 200:
        return {'success': False, 'message': f'阿里云回调 code 异常: {callback_code}'}

    data_list = request_data.get('data', [])
    if not isinstance(data_list, list) or not data_list:
        return {'success': True, 'message': '阿里云回调 data 为空'}

    for item in data_list:
        if not isinstance(item, dict):
            continue
        data_id = str(item.get('dataId', '')).strip()
        task_id = str(item.get('taskId', '')).strip()
        match_id = data_id or task_id
        if not match_id:
            content_audit_logger.warning('阿里云回调缺少 dataId/taskId | item=%s', json.dumps(item, ensure_ascii=False, default=str))
            continue

        upload_file_result = db_operator.find_one('upload_files', {'audit_task_id': match_id})
        if not upload_file_result.get('success') or not upload_file_result.get('data'):
            content_audit_logger.warning('阿里云回调未匹配上传记录 | match_id=%s', match_id)
            continue

        upload_file = upload_file_result['data']
        scene_name = get_upload_file_audit_scene_name(upload_file)

        results = item.get('results', [])
        if not isinstance(results, list):
            results = []
        if not results:
            result_obj = item.get('result')
            if isinstance(result_obj, dict):
                results = [result_obj]

        normalized_suggestion_list = []
        for result_item in results:
            if not isinstance(result_item, dict):
                continue
            direct_suggestion = str(result_item.get('suggestion', '') or result_item.get('suggest', '')).strip().lower()
            if direct_suggestion:
                normalized_suggestion_list.append(direct_suggestion)
            frame_results = result_item.get('frames') or result_item.get('frameResults') or []
            if isinstance(frame_results, list):
                for frame_item in frame_results:
                    if not isinstance(frame_item, dict):
                        continue
                    frame_suggestion = str(frame_item.get('suggestion', '') or frame_item.get('suggest', '')).strip().lower()
                    if frame_suggestion:
                        normalized_suggestion_list.append(frame_suggestion)

        if not normalized_suggestion_list:
            content_audit_logger.warning('阿里云回调缺少审核建议 | match_id=%s | item=%s', match_id, json.dumps(item, ensure_ascii=False, default=str))
            continue

        all_pass = all(suggestion == 'pass' for suggestion in normalized_suggestion_list)

        if all_pass:
            _process_audit_pass(upload_file, scene_name, 'aliyun')
        else:
            worst = next((suggestion for suggestion in normalized_suggestion_list if suggestion != 'pass'), 'block')
            _process_audit_reject(upload_file, scene_name, 'aliyun', worst)

    return {'success': True, 'message': '阿里云审核回调处理完成'}

# ---------------------------------------------------------------------------
# Helper functions (dependencies not yet available in shared modules)
# ---------------------------------------------------------------------------

def build_upload_file_status(usage_status, audit_status):
    safe_usage_status = str(usage_status or '').strip().lower() or 'pending'
    safe_audit_status = str(audit_status or '').strip().lower() or 'pending'
    if safe_usage_status == 'invalid' or safe_audit_status == 'invalid':
        return 'invalid'
    if safe_usage_status == 'active' and safe_audit_status == 'active':
        return 'active'
    if safe_usage_status == 'active' and safe_audit_status == 'pending':
        return 'checking'
    return 'pending'


def build_upload_file_status_query(usage_status_list=None, audit_status_list=None):
    safe_usage_status_list = [str(item).strip().lower() for item in (usage_status_list or []) if str(item).strip()]
    safe_audit_status_list = [str(item).strip().lower() for item in (audit_status_list or []) if str(item).strip()]
    lifecycle_query = {}
    if safe_usage_status_list:
        lifecycle_query['usage_status'] = {'$in': safe_usage_status_list}
    if safe_audit_status_list:
        lifecycle_query['audit_status'] = {'$in': safe_audit_status_list}
    if not lifecycle_query:
        return {}
    legacy_status_mapping = {
        'pending': ('pending', 'pending'),
        'checking': ('active', 'pending'),
        'active': ('active', 'active'),
        'invalid': ('invalid', 'invalid')
    }
    matched_legacy_status_list = []
    for legacy_status, (legacy_usage_status, legacy_audit_status) in legacy_status_mapping.items():
        usage_match = legacy_usage_status in safe_usage_status_list if safe_usage_status_list else True
        audit_match = legacy_audit_status in safe_audit_status_list if safe_audit_status_list else True
        if usage_match and audit_match:
            matched_legacy_status_list.append(legacy_status)
    if matched_legacy_status_list:
        lifecycle_query['$or'] = lifecycle_query.get('$or', [])
        lifecycle_query['$or'].append({'status': {'$in': matched_legacy_status_list}})
    return lifecycle_query


def build_upload_file_lifecycle_update(current_upload_file, usage_status=None, audit_status=None, extra_data=None):
    next_usage_status = str(usage_status or resolve_upload_file_usage_status(current_upload_file)).strip().lower() or 'pending'
    next_audit_status = str(audit_status or resolve_upload_file_audit_status(current_upload_file)).strip().lower() or 'pending'
    update_data = {
        'usage_status': next_usage_status,
        'audit_status': next_audit_status,
        'status': build_upload_file_status(next_usage_status, next_audit_status),
        'updated_at': format_time_text()
    }
    if isinstance(extra_data, dict) and extra_data:
        update_data.update(extra_data)
    return update_data


def get_time_capsule_cover_url(media_list):
    for media_item in media_list or []:
        media_type = str(media_item.get('media_type', '')).strip().lower()
        media_url = str(media_item.get('url', '')).strip()
        if media_type == 'image' and media_url:
            return media_url
    return ''


def get_time_capsule_content_type(text_content, media_list):
    safe_text_content = str(text_content or '').strip()
    normalized_media_list = media_list if isinstance(media_list, list) else []
    has_image = any(str(item.get('media_type', '')).strip().lower() == 'image' for item in normalized_media_list if isinstance(item, dict))
    has_video = any(str(item.get('media_type', '')).strip().lower() == 'video' for item in normalized_media_list if isinstance(item, dict))
    if has_video:
        return 'video_capsule'
    if has_image and safe_text_content:
        return 'image_text'
    if has_image:
        return 'image_only'
    if safe_text_content:
        return 'text_only'
    return 'text_only'


def cleanup_upload_file_business_references(upload_file):
    if not isinstance(upload_file, dict) or not upload_file:
        return {'success': False, 'message': '上传文件不存在', 'data': {}}
    biz_type = str(upload_file.get('biz_type', '')).strip().lower()
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    file_url = str(upload_file.get('url', '')).strip()
    of_uid = str(upload_file.get('of_uid', '')).strip()
    target_type = str(upload_file.get('target_type', '')).strip()
    if not biz_type or not upload_file_id:
        return {'success': False, 'message': '上传文件业务信息无效', 'data': {}}
    try:
        if biz_type in {'avatar', 'tmp_avatar'} and target_type and of_uid and file_url:
            target_query = {'org_id': of_uid, 'avatar': file_url} if target_type == 'org_profile' else {'uid': of_uid, 'avatar': file_url}
            db_operator.update_one(target_type, target_query, {'avatar': ''}, upsert=False, use_set=True)
            return {'success': True, 'message': '头像业务引用清理成功', 'data': {'upload_file_id': upload_file_id}}
        if target_type and of_uid and file_url:
            target_update_data = resolve_target_update_data(biz_type, file_url, remove=True)
            if target_update_data:
                target_query = {'org_id': of_uid} if target_type == 'org_profile' else {'uid': of_uid}
                db_operator.update_one(target_type, target_query, target_update_data, upsert=False, use_set=False)
        if biz_type == 'career_media':
            collection = db_operator.get_collection('career_events')
            if collection is None:
                return {'success': False, 'message': 'career_events 集合不可用', 'data': {'upload_file_id': upload_file_id}}
            collection.update_many({'media_list.upload_file_id': upload_file_id}, {'$pull': {'media_list': {'upload_file_id': upload_file_id}}})
            return {'success': True, 'message': '生涯事件媒体引用清理成功', 'data': {'upload_file_id': upload_file_id}}
        if biz_type == 'time_capsule':
            collection = db_operator.get_collection('time_capsules')
            if collection is None:
                return {'success': False, 'message': 'time_capsules 集合不可用', 'data': {'upload_file_id': upload_file_id}}
            capsule_document_list = list(collection.find({'media_list.upload_file_id': upload_file_id}))
            for capsule_document in capsule_document_list:
                capsule_id = str(capsule_document.get('capsule_id', '')).strip()
                if not capsule_id:
                    continue
                current_media_list = capsule_document.get('media_list', []) if isinstance(capsule_document.get('media_list'), list) else []
                next_media_list = [item for item in current_media_list if not (isinstance(item, dict) and str(item.get('upload_file_id', '')).strip() == upload_file_id)]
                collection.update_one({'capsule_id': capsule_id}, {'$set': {
                    'media_list': next_media_list,
                    'cover_url': get_time_capsule_cover_url(next_media_list),
                    'content_type': get_time_capsule_content_type(str(capsule_document.get('text_content', '')).strip(), next_media_list),
                    'updated_at': format_time_text()
                }})
            return {'success': True, 'message': '时光胶囊媒体引用清理成功', 'data': {'upload_file_id': upload_file_id}}
        if biz_type == 'engraving':
            delete_result = db_operator.delete_many('engrave', {'upload_file_id': upload_file_id})
            if not delete_result.get('success'):
                return {'success': False, 'message': '雕刻业务引用清理失败', 'data': {'upload_file_id': upload_file_id}}
            return {'success': True, 'message': '雕刻业务引用清理成功', 'data': {'upload_file_id': upload_file_id}}
    except Exception:
        logger.exception('清理上传文件业务引用失败 | upload_file_id: %s | biz_type: %s', upload_file_id, biz_type)
        return {'success': False, 'message': '清理上传文件业务引用异常', 'data': {'upload_file_id': upload_file_id, 'biz_type': biz_type}}
    return {'success': True, 'message': '无需清理业务引用', 'data': {'upload_file_id': upload_file_id, 'biz_type': biz_type}}


def cleanup_upload_files_and_release_quota(upload_file_list, scene_name='文件'):
    valid_upload_file_list = [item for item in (upload_file_list or []) if isinstance(item, dict)]
    if not valid_upload_file_list:
        return {'success': True, 'message': f'{scene_name}无关联文件需要清理', 'data': {'deleted_count': 0, 'released_bytes': 0}}
    deleted_upload_file_ids = []
    deleted_object_keys = []
    released_bytes_map = {}
    for upload_file in valid_upload_file_list:
        object_key = str(upload_file.get('object_key', '')).strip()
        upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
        operator_uid = str(upload_file.get('uid', '')).strip()
        file_size = int(upload_file.get('file_size', 0) or 0)
        if not object_key or not upload_file_id:
            continue
        delete_result = delete_oss_object(object_key)
        if not delete_result['success']:
            logger.warning('%s OSS 删除失败 | object_key: %s', scene_name, object_key)
            continue
        deleted_upload_file_ids.append(upload_file_id)
        deleted_object_keys.append(object_key)
        if operator_uid and file_size > 0:
            released_bytes_map[operator_uid] = released_bytes_map.get(operator_uid, 0) + file_size
    if not deleted_upload_file_ids:
        return {'success': False, 'message': f'{scene_name}文件删除失败', 'data': {'deleted_count': 0, 'released_bytes': 0}}
    transaction_operations = [{'collection': 'upload_files', 'operation': 'delete_many', 'query': {'upload_file_id': {'$in': deleted_upload_file_ids}}}]
    for quota_uid, released_bytes in released_bytes_map.items():
        transaction_operations.append({'collection': 'user_storage_quota', 'operation': 'update_one', 'query': {'uid': quota_uid}, 'update_data': {'$inc': {'used_bytes': -released_bytes}}, 'upsert': False, 'use_set': False})
    transaction_result = db_operator.transaction_operation(transaction_operations)
    if not transaction_result['success']:
        return {'success': False, 'message': f'{scene_name}文件记录与配额回收失败', 'data': {'deleted_count': len(deleted_upload_file_ids), 'released_bytes': 0}}
    return {'success': True, 'message': f'{scene_name}附件清理成功', 'data': {'deleted_count': len(deleted_upload_file_ids), 'released_bytes': sum(released_bytes_map.values()), 'object_keys': deleted_object_keys}}


def invalidate_upload_file_after_audit_reject(upload_file, scene_name='媒体内容'):
    if not isinstance(upload_file, dict) or not upload_file:
        return {'success': False, 'message': f'{scene_name}上传记录不存在', 'data': {}}
    upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
    object_key = str(upload_file.get('object_key', '')).strip()
    operator_uid = str(upload_file.get('uid', '')).strip()
    file_size = max(int(upload_file.get('file_size', 0) or 0), 0)
    if not upload_file_id or not object_key or not operator_uid:
        return {'success': False, 'message': f'{scene_name}上传记录无效', 'data': {}}
    delete_result = delete_oss_object(object_key)
    if not delete_result['success']:
        return {'success': False, 'message': delete_result.get('message') or f'{scene_name} OSS 删除失败', 'data': {}}
    business_cleanup_result = cleanup_upload_file_business_references(upload_file)
    if not business_cleanup_result.get('success'):
        logger.warning('%s 业务引用清理失败 | upload_file_id: %s | message: %s', scene_name, upload_file_id, business_cleanup_result.get('message', ''))
    transaction_result = db_operator.transaction_operation([
        {
            'collection': 'upload_files',
            'operation': 'update_one',
            'query': {'upload_file_id': upload_file_id},
            'update_data': build_upload_file_lifecycle_update(upload_file, usage_status='invalid', audit_status='invalid', extra_data={
                'file_size': 0,
                'audit_result_suggest': 'risky',
                'audit_task_status': 'rejected',
            }),
            'upsert': False,
            'use_set': True
        },
        {
            'collection': 'user_storage_quota',
            'operation': 'update_one',
            'query': {'uid': operator_uid},
            'update_data': {'$inc': {'used_bytes': -file_size}},
            'upsert': False,
            'use_set': False
        }
    ])
    if not transaction_result['success']:
        return {'success': False, 'message': f'{scene_name}失效化处理失败', 'data': {'upload_file_id': upload_file_id}}
    return {'success': True, 'message': f'{scene_name}已标记为失效', 'data': {'upload_file_id': upload_file_id, 'released_bytes': file_size}}


# 内容审核未通过消息构建已迁移至 modules.message.builders.system_audit
# build_system_content_audit_reject_message 通过顶部 import 引入


