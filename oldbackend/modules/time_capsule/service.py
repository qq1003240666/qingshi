"""
Service module - business logic functions.
Auto-extracted from app.py. Review and verify imports.
"""
import base64
import datetime
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import threading
import time
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from config import *
from shared.response import build_api_response
from shared.time_utils import now_ts, now_ms, format_time_text, format_ymdhms_for_id, parse_time_text_to_ts, parse_request_int_field, parse_request_number_field, parse_flexible_date_tuple, build_future_time_text
from shared.uid_utils import generate_uid, generate_tmp_user_uid, generate_upload_file_id, generate_career_event_id, generate_family_layer_id, generate_message_id, generate_time_capsule_id, generate_time_capsule_receiver_record_id, generate_storage_quota_pay_order_no, generate_storage_quota_pay_log_id, generate_engraving_image_id, generate_engraving_report_id, is_tmp_user_uid, is_normal_user_uid, is_valid_user_uid, ensure_existing_user_uid
from shared.user_lookup import get_user_profile, get_tmp_user_profile, get_userinfo_by_uid, get_userinfo_by_phone, get_user_auth_by_field, get_user_auth_by_uid, update_user_login_time, format_userinfo_manage_data, can_manage_target_user, ensure_existing_user_uid
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed, build_experience_user_forbidden_response
from shared.file_lifecycle import get_or_init_user_storage_quota, update_upload_file_lifecycle, update_upload_file_audit_fields, batch_set_upload_files_usage_status, cleanup_upload_files_and_release_quota, resolve_upload_file_usage_status, resolve_upload_file_audit_status, build_upload_file_status, build_upload_file_status_query, get_upload_file_by_id
from shared.media_utils import normalize_media_type
from shared.audit_trigger import audit_text_fields_before_save
from utils.mongodb_utils import db_operator
from utils.jwt_utils import generate_jwt_token, verify_jwt_token
from utils.logging_utils import get_logger, get_rotating_file_logger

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

logger = get_logger(__name__.split('.')[-1].upper())
content_audit_logger = get_rotating_file_logger('CONTENT_AUDIT', 'content_audit.log')


def is_valid_date_text(date_text: str) -> bool:
    safe_date_text = str(date_text or '').strip()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', safe_date_text):
        return False
    try:
        time.strptime(safe_date_text, '%Y-%m-%d')
        return True
    except Exception:
        return False

def format_time_capsule_datetime_text(value: Any) -> str:
    if isinstance(value, datetime.datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(value, (int, float)):
        return format_time_text(int(value))
    return str(value or '').strip()


def normalize_time_capsule_unlock_at(raw_unlock_at: Any) -> str:
    if isinstance(raw_unlock_at, datetime.datetime):
        return raw_unlock_at.strftime('%Y-%m-%d %H:%M:%S')
    safe_unlock_text = str(raw_unlock_at or '').strip()
    if not safe_unlock_text:
        return ''
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', safe_unlock_text):
        return f'{safe_unlock_text} 00:00:00'
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}', safe_unlock_text):
        return safe_unlock_text
    match = re.fullmatch(r'(\d{4})-(\d{1,2})-(\d{1,2})(?:[T\s](\d{1,2}):(\d{1,2}):(\d{1,2}))?(?:Z|[+-]\d{2}:?\d{2})?', safe_unlock_text)
    if not match:
        return ''
    year, month, day, hour, minute, second = match.groups()
    return f'{int(year):04d}-{int(month):02d}-{int(day):02d} {int(hour or 0):02d}:{int(minute or 0):02d}:{int(second or 0):02d}'


def build_time_capsule_unlock_datetime(date_text: str) -> str:
    if not is_valid_date_text(date_text):
        return ''
    return f"{str(date_text).strip()} 00:00:00"


def is_time_capsule_unlockable(unlock_at: Any) -> bool:
    normalized_unlock_at = normalize_time_capsule_unlock_at(unlock_at)
    if not normalized_unlock_at:
        return False
    unlock_ts = parse_time_text_to_ts(normalized_unlock_at)
    if unlock_ts <= 0:
        return False
    return now_ts() >= unlock_ts


def normalize_time_capsule_receiver_uid_list(uid_list: Any) -> List[str]:
    normalized_uid_list = []
    existed_uid_set = set()
    for uid in uid_list or []:
        safe_uid = str(uid or '').strip()
        if not safe_uid or safe_uid in existed_uid_set:
            continue
        if not re.fullmatch(r'1\d+', safe_uid):
            continue
        existed_uid_set.add(safe_uid)
        normalized_uid_list.append(safe_uid)
    return normalized_uid_list


def normalize_time_capsule_media_items(media_items: Any) -> List[Dict[str, Any]]:
    normalized_media_list = []
    existed_upload_file_ids = set()
    for item in media_items or []:
        item_data = item if isinstance(item, dict) else {}
        upload_file_id = str(item_data.get('upload_file_id', '')).strip()
        media_url = str(item_data.get('url', '')).strip()
        if not upload_file_id or not media_url or upload_file_id in existed_upload_file_ids:
            continue
        existed_upload_file_ids.add(upload_file_id)
        file_size = parse_request_int_field(item_data.get('file_size', 0), default=0)
        if file_size is None:
            file_size = 0
        normalized_media_list.append({
            'upload_file_id': upload_file_id,
            'url': media_url,
            'media_type': str(item_data.get('media_type', 'image')).strip().lower() or 'image',
            'content_type': str(item_data.get('content_type', '')).strip().lower(),
            'file_size': max(file_size, 0)
        })
    return normalized_media_list


def get_time_capsule_cover_url(media_list: List[Dict[str, Any]]) -> str:
    for media_item in media_list or []:
        media_type = str(media_item.get('media_type', '')).strip().lower()
        media_url = str(media_item.get('url', '')).strip()
        if media_type == 'image' and media_url:
            return media_url
    return ''


def get_time_capsule_content_type(text_content: str, media_list: List[Dict[str, Any]]) -> str:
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


def build_time_capsule_response(capsule_document: Dict[str, Any]) -> Dict[str, Any]:
    media_list = sanitize_time_capsule_media_list_for_output(capsule_document.get('media_list', []))
    receiver_uid_list = capsule_document.get('receiver_uid_list', []) if isinstance(capsule_document.get('receiver_uid_list', []), list) else []
    unlock_at = capsule_document.get('unlock_at')
    return {
        'capsule_id': str(capsule_document.get('capsule_id', '')).strip(),
        'sender_uid': str(capsule_document.get('sender_uid', '')).strip(),
        'title': str(capsule_document.get('title', '')).strip(),
        'content_type': get_time_capsule_content_type(str(capsule_document.get('text_content', '')).strip(), media_list),
        'text_content': str(capsule_document.get('text_content', '')).strip(),
        'media_list': media_list,
        'cover_url': get_time_capsule_cover_url(media_list),
        'receiver_uid_list': [str(uid or '').strip() for uid in receiver_uid_list if str(uid or '').strip()],
        'receiver_count': int(capsule_document.get('receiver_count', len(receiver_uid_list)) or 0),
        'unlock_date': str(capsule_document.get('unlock_date', '')).strip(),
        'unlock_at': format_time_capsule_datetime_text(unlock_at),
        'status': str(capsule_document.get('status', 'active')).strip() or 'active',
        'create_time': format_time_capsule_datetime_text(capsule_document.get('created_at') or capsule_document.get('create_time')),
        'updated_at': format_time_capsule_datetime_text(capsule_document.get('updated_at')),
        'can_view_content': is_time_capsule_unlockable(unlock_at),
        'is_unlocked': is_time_capsule_unlockable(unlock_at)
    }


def build_time_capsule_list_item(capsule_item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'capsule_id': str(capsule_item.get('capsule_id', '')).strip(),
        'sender_uid': str(capsule_item.get('sender_uid', '')).strip(),
        'title': str(capsule_item.get('title', '')).strip(),
        'content_type': str(capsule_item.get('content_type', 'mixed_media')).strip() or 'mixed_media',
        'cover_url': str(capsule_item.get('cover_url', '')).strip(),
        'receiver_uid_list': capsule_item.get('receiver_uid_list', []),
        'receiver_count': int(capsule_item.get('receiver_count', 0) or 0),
        'unlock_date': str(capsule_item.get('unlock_date', '')).strip(),
        'unlock_at': format_time_capsule_datetime_text(capsule_item.get('unlock_at')),
        'status': str(capsule_item.get('status', 'active')).strip() or 'active',
        'create_time': format_time_capsule_datetime_text(capsule_item.get('create_time')),
        'updated_at': format_time_capsule_datetime_text(capsule_item.get('updated_at')),
        'can_view_content': False,
        'is_unlocked': bool(capsule_item.get('is_unlocked', False))
    }


def normalize_create_time_capsule_request(request_data: Dict[str, Any], current_uid: str) -> Dict[str, Any]:
    del current_uid
    title = str(request_data.get('title', '')).strip()
    text_content = str(request_data.get('text_content', '')).strip()
    receiver_uid_list = normalize_time_capsule_receiver_uid_list(request_data.get('receiver_uid_list', []))
    media_list = normalize_time_capsule_media_items(request_data.get('media_list', []))
    unlock_date = str(request_data.get('unlock_date', '')).strip()
    if not title:
        return {'success': False, 'message': '请输入胶囊标题', 'data': {}}
    if not text_content and not media_list:
        return {'success': False, 'message': '请至少填写文字、上传图片或视频', 'data': {}}
    if not receiver_uid_list:
        return {'success': False, 'message': '请选择至少一位接收人', 'data': {}}
    if not is_valid_date_text(unlock_date):
        return {'success': False, 'message': '解锁日期格式不正确', 'data': {}}
    today_text = format_time_text()[:10]
    if unlock_date < today_text:
        return {'success': False, 'message': '解锁日期不能早于今天', 'data': {}}
    unlock_at = build_time_capsule_unlock_datetime(unlock_date)
    if not unlock_at:
        return {'success': False, 'message': '解锁时间无效', 'data': {}}
    return {
        'success': True,
        'message': '时光胶囊参数校验通过',
        'data': {
            'title': title,
            'text_content': text_content,
            'receiver_uid_list': receiver_uid_list,
            'receiver_count': len(receiver_uid_list),
            'media_list': media_list,
            'cover_url': get_time_capsule_cover_url(media_list),
            'unlock_date': unlock_date,
            'unlock_at': unlock_at,
            'content_type': get_time_capsule_content_type(text_content, media_list)
        }
    }


def validate_time_capsule_receivers(current_uid: str, receiver_uid_list: List[str]) -> Dict[str, Any]:
    del current_uid
    for receiver_uid in receiver_uid_list:
        receiver_document = get_userinfo_by_uid(receiver_uid)
        if not receiver_document:
            return {'success': False, 'message': f'接收人不存在: {receiver_uid}', 'data': {}}
    return {'success': True, 'message': '接收人校验通过', 'data': {}}


def validate_time_capsule_media_assets(current_uid: str, media_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    validated_media_list = []
    for media_item in media_list or []:
        upload_file_id = str(media_item.get('upload_file_id', '')).strip()
        if not upload_file_id:
            return {'success': False, 'message': '媒体资源缺少 upload_file_id', 'data': {}}
        upload_file_query = {'upload_file_id': upload_file_id, 'uid': current_uid, 'biz_type': 'time_capsule'}
        upload_file_result = db_operator.find_one('upload_files', upload_file_query)
        if not upload_file_result['success']:
            return {'success': False, 'message': '查询媒体资源失败', 'data': {}}
        upload_file_document = upload_file_result['data'] or {}
        if not upload_file_document:
            return {'success': False, 'message': '存在未上传成功或无权限的媒体资源', 'data': {}}
        media_url = str(media_item.get('url', '')).strip()
        asset_url = str(upload_file_document.get('url', '')).strip()
        if media_url and asset_url and media_url != asset_url:
            return {'success': False, 'message': '媒体资源地址与上传记录不一致', 'data': {}}
        content_type = str(upload_file_document.get('content_type', '')).strip().lower()
        media_type = 'video' if content_type.startswith('video/') else 'image'
        validated_media_list.append({
            'upload_file_id': upload_file_id,
            'url': asset_url,
            'media_type': media_type,
            'content_type': content_type,
            'file_size': int(upload_file_document.get('file_size', 0) or 0)
        })
    return {'success': True, 'message': '时光胶囊资源校验通过', 'data': {'media_list': validated_media_list}}


def build_time_capsule_document(capsule_id: str, current_uid: str, normalized_data: Dict[str, Any]) -> Dict[str, Any]:
    now_text = format_time_text()
    return {
        'capsule_id': capsule_id,
        'sender_uid': current_uid,
        'title': normalized_data.get('title', ''),
        'content_type': normalized_data.get('content_type', 'image_text'),
        'text_content': normalized_data.get('text_content', ''),
        'media_list': normalized_data.get('media_list', []),
        'cover_url': normalized_data.get('cover_url', ''),
        'receiver_uid_list': normalized_data.get('receiver_uid_list', []),
        'receiver_count': int(normalized_data.get('receiver_count', 0) or 0),
        'unlock_date': normalized_data.get('unlock_date', ''),
        'unlock_at': normalized_data.get('unlock_at', ''),
        'status': 'active',
        'created_at': now_text,
        'updated_at': now_text,
        'deleted_at': ''
    }


def build_time_capsule_receiver_documents(capsule_document: Dict[str, Any]) -> List[Dict[str, Any]]:
    now_text = format_time_text()
    receiver_documents = []
    for receiver_uid in capsule_document.get('receiver_uid_list', []) or []:
        receiver_documents.append({
            'receiver_record_id': generate_time_capsule_receiver_record_id(),
            'capsule_id': str(capsule_document.get('capsule_id', '')).strip(),
            'sender_uid': str(capsule_document.get('sender_uid', '')).strip(),
            'receiver_uid': str(receiver_uid or '').strip(),
            'unlock_at': capsule_document.get('unlock_at', ''),
            'read_status': 'unread',
            'read_at': '',
            'created_at': now_text,
            'updated_at': now_text
        })
    return receiver_documents


def get_deletable_time_capsule(current_uid: str, capsule_id: str) -> Dict[str, Any]:
    safe_capsule_id = str(capsule_id or '').strip()
    if not safe_capsule_id:
        return {'success': False, 'message': '缺少 capsule_id', 'data': {}}
    capsule_result = db_operator.find_one('time_capsules', {'capsule_id': safe_capsule_id, 'sender_uid': current_uid, 'status': 'active'})
    if not capsule_result['success']:
        return {'success': False, 'message': '查询时光胶囊失败', 'data': {}}
    capsule_document = capsule_result['data'] or {}
    if not capsule_document:
        return {'success': False, 'message': '未找到可删除的时光胶囊', 'data': {}}
    media_list = capsule_document.get('media_list', []) if isinstance(capsule_document.get('media_list', []), list) else []
    upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in media_list if str(item.get('upload_file_id', '')).strip()]
    upload_file_map = {}
    if upload_file_id_list:
        upload_file_query = {'upload_file_id': {'$in': upload_file_id_list}, 'uid': current_uid, 'biz_type': 'time_capsule'}
        upload_file_result = db_operator.find_many('upload_files', query=upload_file_query, limit=len(upload_file_id_list))
        if not upload_file_result['success']:
            return {'success': False, 'message': '查询胶囊媒体资产失败', 'data': {}}
        upload_file_map = {str(item.get('upload_file_id', '')).strip(): item for item in (upload_file_result.get('data') or []) if str(item.get('upload_file_id', '')).strip()}
    return {'success': True, 'message': '时光胶囊删除校验通过', 'data': {'capsule': capsule_document, 'upload_file_map': upload_file_map}}


def sanitize_time_capsule_media_list_for_output(media_list: Any) -> list:
    """直接返回 time_capsules 中已有的 media_list 数据，不查 upload_files 表。"""
    result = []
    existed_upload_file_ids = set()
    for item in media_list or []:
        item_data = item if isinstance(item, dict) else {}
        upload_file_id = str(item_data.get('upload_file_id', '')).strip()
        if not upload_file_id or upload_file_id in existed_upload_file_ids:
            continue
        existed_upload_file_ids.add(upload_file_id)
        content_type = str(item_data.get('content_type', '')).strip().lower()
        result.append({
            'upload_file_id': upload_file_id,
            'url': str(item_data.get('url', '')).strip(),
            'media_type': 'video' if content_type.startswith('video/') else 'image',
            'content_type': content_type,
            'file_size': int(item_data.get('file_size', 0) or 0),
        })
    return result


