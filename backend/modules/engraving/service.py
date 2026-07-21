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
from shared.wechat_openapi import generate_wechat_unlimited_qrcode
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


def normalize_engraving_style(style_value: Any) -> str:
    safe_style = str(style_value or '').strip().lower()
    return safe_style if safe_style in {'circle', 'rounded', 'none'} else 'none'


def normalize_engraving_line_type(line_type_value: Any) -> str:
    safe_line_type = str(line_type_value or '').strip().lower()
    if safe_line_type == 'quadratic_bezier':
        return 'smooth_curve_up'
    if safe_line_type == 'cubic_bezier':
        return 's_curve'
    if safe_line_type == 'smooth_curve':
        return 'smooth_curve_up'
    return safe_line_type if safe_line_type in {'straight', 'smooth_curve_up', 'smooth_curve_down', 's_curve', 'polyline_up', 'polyline_down'} else ''


def normalize_engraving_line_item(line_item: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(line_item, dict) or not line_item:
        return {}
    target_image_id = str(line_item.get('target_image_id', line_item.get('line_target_image_id', ''))).strip()
    line_type = normalize_engraving_line_type(line_item.get('line_type', line_item.get('line_target_type', '')))
    if not target_image_id or not line_type:
        return {}
    return {
        'target_image_id': target_image_id,
        'line_type': line_type,
        'target_x': int(line_item.get('target_x', line_item.get('line_target_x', 0)) or 0),
        'target_y': int(line_item.get('target_y', line_item.get('line_target_y', 0)) or 0),
        'target_width': max(int(float(line_item.get('target_width', line_item.get('line_target_width', 0)) or 0)), 0),
        'target_height': max(int(float(line_item.get('target_height', line_item.get('line_target_height', 0)) or 0)), 0),
    }


def normalize_engraving_line_list(document: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not isinstance(document, dict) or not document:
        return []
    line_list: List[Dict[str, Any]] = []
    raw_line_list = document.get('line_list') if isinstance(document.get('line_list'), list) else []
    for item in raw_line_list:
        normalized_item = normalize_engraving_line_item(item)
        if normalized_item:
            line_list.append(normalized_item)
    if line_list:
        return line_list
    legacy_item = normalize_engraving_line_item({
        'line_target_image_id': document.get('line_target_image_id', ''),
        'line_target_type': document.get('line_target_type', ''),
        'line_target_x': document.get('line_target_x', 0),
        'line_target_y': document.get('line_target_y', 0),
        'line_target_width': document.get('line_target_width', 0),
        'line_target_height': document.get('line_target_height', 0),
    })
    return [legacy_item] if legacy_item else []


def build_engraving_line_reset_fields() -> Dict[str, Any]:
    return {
        'line_target_image_id': '',
        'line_target_type': '',
        'line_target_x': 0,
        'line_target_y': 0,
        'line_target_width': 0,
        'line_target_height': 0,
    }


def remove_target_from_engraving_line_list(document: Dict[str, Any], target_image_id: str) -> List[Dict[str, Any]]:
    safe_target_image_id = str(target_image_id or '').strip()
    if not safe_target_image_id:
        return normalize_engraving_line_list(document)
    return [
        item for item in normalize_engraving_line_list(document)
        if str(item.get('target_image_id', '')).strip() != safe_target_image_id
    ]


def cleanup_deleted_engraving_line_references(current_uid: str, deleted_image_id: str) -> int:
    safe_uid = str(current_uid or '').strip()
    safe_deleted_image_id = str(deleted_image_id or '').strip()
    if not safe_uid or not safe_deleted_image_id:
        return 0
    collection = db_operator.get_collection('engrave')
    if collection is None:
        return 0
    matched_documents = list(collection.find({
        'uid': safe_uid,
        '$or': [
            {'line_target_image_id': safe_deleted_image_id},
            {'line_list.target_image_id': safe_deleted_image_id},
        ]
    }))
    cleaned_count = 0
    for document in matched_documents:
        if not isinstance(document, dict) or not document:
            continue
        image_id = str(document.get('image_id', '')).strip()
        if not image_id:
            continue
        next_line_list = remove_target_from_engraving_line_list(document, safe_deleted_image_id)
        update_data = {
            'line_list': next_line_list,
            'updated_at': format_time_text(),
            **build_engraving_line_reset_fields(),
        }
        update_result = db_operator.update_one('engrave', {'image_id': image_id, 'uid': safe_uid}, update_data, upsert=False, use_set=True)
        if update_result.get('success'):
            cleaned_count += 1
    return cleaned_count


def build_engraving_item_response(document: Dict[str, Any]) -> Dict[str, Any]:
    from modules.time_capsule.service import format_time_capsule_datetime_text
    uploader_uid = str(document.get('uid', '')).strip()
    related_person = str(document.get('related_person', document.get('related_person_career', ''))).strip()
    related_event = str(document.get('related_event', document.get('related_person_event', ''))).strip()
    related_share_id = str(document.get('related_share_id', '')).strip()
    related_share_password = str(document.get('related_share_password', '')).strip()
    related_share_title = str(document.get('related_share_title', '')).strip()
    line_list = normalize_engraving_line_list(document)
    first_line_item = line_list[0] if line_list else {}
    uploader_userinfo = get_userinfo_by_uid(uploader_uid) if uploader_uid else {}
    return {
        'image_id': str(document.get('image_id', '')).strip(),
        'image_url': str(document.get('image_url', '')).strip(),
        'uid': uploader_uid,
        'x': int(document.get('x', 0) or 0),
        'y': int(document.get('y', 0) or 0),
        'width': max(int(float(document.get('width', 0) or 0)), 60),
        'height': max(int(float(document.get('height', 0) or 0)), 60),
        'style': normalize_engraving_style(document.get('style', 'none')),
        'is_background': bool(document.get('is_background', False)),
        'related_type': str(document.get('related_type', '')).strip(),
        'related_person': related_person,
        'related_event': related_event,
        'related_person_career': str(document.get('related_person_career', related_person)).strip(),
        'related_person_event': str(document.get('related_person_event', related_event)).strip(),
        'related_share_id': related_share_id,
        'related_share_password': related_share_password,
        'related_share_title': related_share_title,
        'line_list': line_list,
        'line_target_image_id': str(first_line_item.get('target_image_id', '')).strip(),
        'line_target_type': str(first_line_item.get('line_type', '')).strip(),
        'line_target_x': int(first_line_item.get('target_x', 0) or 0),
        'line_target_y': int(first_line_item.get('target_y', 0) or 0),
        'line_target_width': max(int(float(first_line_item.get('target_width', 0) or 0)), 0),
        'line_target_height': max(int(float(first_line_item.get('target_height', 0) or 0)), 0),
        'uploader_name': str(uploader_userinfo.get('nickname') or uploader_userinfo.get('username') or uploader_uid).strip(),
        'uploader_avatar': str(uploader_userinfo.get('avatar') or uploader_userinfo.get('avatar_url') or DEFAULT_AVATAR).strip(),
        'created_at': format_time_capsule_datetime_text(document.get('created_at')),
        'updated_at': format_time_capsule_datetime_text(document.get('updated_at')),
    }


def get_available_engraving_upload_file(current_uid: str, upload_file_id: str, image_url: str = '') -> Dict[str, Any]:
    safe_upload_file_id = str(upload_file_id or '').strip()
    query = {
        'uid': str(current_uid or '').strip(),
        'biz_type': 'engraving',
    }
    if safe_upload_file_id:
        query['upload_file_id'] = safe_upload_file_id
    elif image_url:
        query['url'] = str(image_url or '').strip()
    else:
        return {}
    result = db_operator.find_one('upload_files', query)
    return result['data'] if result['success'] else {}


def build_engraving_relation_fields(request_data: Dict[str, Any]) -> Dict[str, Any]:
    related_person = str(request_data.get('related_person', '')).strip()
    related_event = str(request_data.get('related_event', '')).strip()
    related_person_career = str(request_data.get('related_person_career', '')).strip()
    related_person_event = str(request_data.get('related_person_event', '')).strip()
    related_share_id = str(request_data.get('related_share_id', '')).strip()
    related_share_password = str(request_data.get('related_share_password', '')).strip()
    related_share_title = str(request_data.get('related_share_title', '')).strip()

    if related_event and not related_person_event:
        related_person_event = related_person
    if related_person_event and not related_person:
        related_person = related_person_event

    if related_person_career and not related_person:
        related_person = related_person_career

    if related_event:
        related_person_career = ''
        related_share_id = ''
        related_share_password = ''
        related_share_title = ''
    elif related_person_career:
        related_person_event = ''
    else:
        related_share_id = ''
        related_share_password = ''
        related_share_title = ''

    related_type = 'event' if related_event else ('career' if related_person_career or related_person else '')

    return {
        'related_type': related_type,
        'related_person': related_person,
        'related_event': related_event,
        'related_person_career': related_person_career,
        'related_person_event': related_person_event,
        'related_share_id': related_share_id,
        'related_share_password': related_share_password,
        'related_share_title': related_share_title,
    }


def build_engraving_document(current_uid: str, request_data: Dict[str, Any], upload_file_document: Dict[str, Any]) -> Dict[str, Any]:
    now_text = format_time_text()
    relation_fields = build_engraving_relation_fields(request_data or {})
    line_list = []
    raw_line_list = request_data.get('line_list') if isinstance(request_data.get('line_list'), list) else []
    for item in raw_line_list:
        normalized_line_item = normalize_engraving_line_item(item)
        if normalized_line_item:
            line_list.append(normalized_line_item)
    width = max(int(parse_request_number_field(request_data.get('width', 180), default=180) or 180), 72)
    height = max(int(parse_request_number_field(request_data.get('height', width), default=width) or width), 72)
    x = int(parse_request_number_field(request_data.get('x', 0), default=0) or 0)
    y = int(parse_request_number_field(request_data.get('y', 0), default=0) or 0)
    return {
        'image_id': generate_engraving_image_id(),
        'image_url': str(upload_file_document.get('url', '')).strip() or str(request_data.get('image_url', '')).strip(),
        'uid': current_uid,
        'x': x,
        'y': y,
        'width': width,
        'height': height,
        'style': normalize_engraving_style(request_data.get('style', 'rounded')),
        'is_background': bool(request_data.get('is_background', False)),
        **relation_fields,
        'line_list': line_list,
        'upload_file_id': str(upload_file_document.get('upload_file_id', '')).strip(),
        'created_at': now_text,
        'updated_at': now_text,
    }


def update_engraving_image(current_uid: str, image_id: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(current_uid or '').strip()
    safe_image_id = str(image_id or '').strip()
    if not safe_uid or not safe_image_id:
        return build_api_response(400, '缺少图片标识')

    image_result = db_operator.find_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid})
    image_document = image_result.get('data', {}) if image_result.get('success') else {}
    if not image_document:
        return build_api_response(404, '未找到可更新的图片')

    x = parse_request_number_field(request_data.get('x', image_document.get('x', 0)), default=image_document.get('x', 0))
    y = parse_request_number_field(request_data.get('y', image_document.get('y', 0)), default=image_document.get('y', 0))
    width = parse_request_number_field(request_data.get('width', image_document.get('width', 180)), default=image_document.get('width', 180))
    height = parse_request_number_field(request_data.get('height', image_document.get('height', image_document.get('width', 180))), default=image_document.get('height', image_document.get('width', 180)))
    if None in {x, y, width, height}:
        return build_api_response(400, '雕刻坐标或尺寸格式无效')

    update_data = {
        'x': int(x),
        'y': int(y),
        'width': max(int(width), 72),
        'height': max(int(height), 72),
        'style': normalize_engraving_style(request_data.get('style', image_document.get('style', 'rounded'))),
        **build_engraving_relation_fields(request_data or {}),
        'updated_at': format_time_text(),
    }

    update_result = db_operator.update_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid}, update_data, upsert=False, use_set=True)
    if not update_result.get('success'):
        return build_api_response(500, '更新雕刻内容失败')

    merged_document = dict(image_document)
    merged_document.update(update_data)
    return build_api_response(200, '更新雕刻内容成功', {
        'image_id': safe_image_id,
        'item': build_engraving_item_response(merged_document)
    })


def sanitize_engraving_document_for_output(document: Dict[str, Any]) -> Dict[str, Any]:
    """直接返回 engrave 文档中已有的数据，不查 upload_files 表。"""
    if not isinstance(document, dict) or not document:
        return {}
    if str(document.get('image_url', '')).strip():
        return dict(document)
    return {}


def generate_engraving_qrcode(center_x: Any, center_y: Any) -> Dict[str, Any]:
    safe_center_x = parse_request_number_field(center_x, default=None)
    safe_center_y = parse_request_number_field(center_y, default=None)
    if safe_center_x is None or safe_center_y is None:
        return build_api_response(400, '雕刻分享坐标格式无效')
    scene = f'g={int(safe_center_x)}_{int(safe_center_y)}'
    result = generate_wechat_unlimited_qrcode(
        scene=scene,
        page='pages/discover/engraving/engraving',
        width=430,
        is_hyaline=True,
        check_path=False,
        timeout=15,
    )
    if not result.get('success'):
        return build_api_response(500, result.get('message') or '二维码生成失败', result.get('data', {}))
    return build_api_response(200, '二维码生成成功', {
        'qrcode_base64': result.get('data', {}).get('qr_code_base64', ''),
        'scene': scene,
        'center_x': int(safe_center_x),
        'center_y': int(safe_center_y),
        'page': 'pages/discover/engraving/engraving',
    })


def get_nearby_my_engraving_images(current_uid: str, image_id: str, range_x: int = 1000, range_y: int = 2000) -> Dict[str, Any]:
    safe_image_id = str(image_id or '').strip()
    safe_uid = str(current_uid or '').strip()
    if not safe_uid or not safe_image_id:
        return build_api_response(400, '缺少图片标识')
    source_result = db_operator.find_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid})
    source_document = source_result.get('data', {}) if source_result.get('success') else {}
    if not source_document:
        return build_api_response(404, '未找到可操作的雕刻图片')
    source_x = int(source_document.get('x', 0) or 0)
    source_y = int(source_document.get('y', 0) or 0)
    query = {
        'uid': safe_uid,
        'image_id': {'$ne': safe_image_id},
        'x': {'$gte': source_x - int(range_x or 1000), '$lte': source_x + int(range_x or 1000)},
        'y': {'$gte': source_y - int(range_y or 2000), '$lte': source_y + int(range_y or 2000)},
    }
    result = db_operator.find_many('engrave', query=query, sort=[('created_at', -1)], limit=100)
    if not result.get('success'):
        return build_api_response(500, '查询附近图片失败')
    image_list = []
    for item in (result.get('data') or []):
        safe_item = sanitize_engraving_document_for_output(item)
        if not safe_item:
            continue
        safe_item['_distance_score'] = abs(int(safe_item.get('x', 0) or 0) - source_x) + abs(int(safe_item.get('y', 0) or 0) - source_y)
        image_list.append(safe_item)
    image_list.sort(key=lambda item: (int(item.get('_distance_score', 0) or 0), -int(parse_time_text_to_ts(item.get('created_at')) or 0)))
    return build_api_response(200, '获取附近图片成功', {
        'source_image_id': safe_image_id,
        'list': [build_engraving_item_response(item) for item in image_list],
        'range_x': int(range_x or 1000),
        'range_y': int(range_y or 2000),
    })


def save_engraving_line(current_uid: str, image_id: str, target_image_id: str, line_type: Any) -> Dict[str, Any]:
    safe_uid = str(current_uid or '').strip()
    safe_image_id = str(image_id or '').strip()
    safe_target_image_id = str(target_image_id or '').strip()
    safe_line_type = normalize_engraving_line_type(line_type)
    if not safe_uid or not safe_image_id or not safe_target_image_id:
        return build_api_response(400, '缺少连线图片标识')
    if safe_image_id == safe_target_image_id:
        return build_api_response(400, '不能给同一张图片添加连线')
    if not safe_line_type:
        return build_api_response(400, '连线类型无效')
    source_result = db_operator.find_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid})
    source_document = source_result.get('data', {}) if source_result.get('success') else {}
    if not source_document:
        return build_api_response(404, '未找到可操作的源图片')
    target_result = db_operator.find_one('engrave', {'image_id': safe_target_image_id, 'uid': safe_uid})
    target_document = target_result.get('data', {}) if target_result.get('success') else {}
    if not target_document:
        return build_api_response(404, '未找到可连线的目标图片')
    source_x = int(source_document.get('x', 0) or 0)
    source_y = int(source_document.get('y', 0) or 0)
    target_x = int(target_document.get('x', 0) or 0)
    target_y = int(target_document.get('y', 0) or 0)
    if abs(target_x - source_x) > 1000 or abs(target_y - source_y) > 2000:
        return build_api_response(400, '目标图片不在允许的连线范围内')
    next_line_item = {
        'target_image_id': safe_target_image_id,
        'line_type': safe_line_type,
        'target_x': target_x,
        'target_y': target_y,
        'target_width': max(int(float(target_document.get('width', 0) or 0)), 0),
        'target_height': max(int(float(target_document.get('height', 0) or 0)), 0),
    }
    existing_line_list = normalize_engraving_line_list(source_document)
    next_line_list = [item for item in existing_line_list if str(item.get('target_image_id', '')).strip() != safe_target_image_id]
    next_line_list.append(next_line_item)
    update_data = {
        'line_list': next_line_list,
        **build_engraving_line_reset_fields(),
        'updated_at': format_time_text(),
    }
    update_result = db_operator.update_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid}, update_data, use_set=True)
    if not update_result.get('success'):
        return build_api_response(500, '保存连线失败')
    merged_document = dict(source_document)
    merged_document.update(update_data)
    return build_api_response(200, '保存连线成功', {
        'item': build_engraving_item_response(merged_document)
    })


def delete_engraving_line(current_uid: str, image_id: str, target_image_id: str) -> Dict[str, Any]:
    safe_uid = str(current_uid or '').strip()
    safe_image_id = str(image_id or '').strip()
    safe_target_image_id = str(target_image_id or '').strip()
    if not safe_uid or not safe_image_id or not safe_target_image_id:
        return build_api_response(400, '缺少连线图片标识')
    source_result = db_operator.find_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid})
    source_document = source_result.get('data', {}) if source_result.get('success') else {}
    if not source_document:
        return build_api_response(404, '未找到可操作的源图片')
    existing_line_list = normalize_engraving_line_list(source_document)
    next_line_list = remove_target_from_engraving_line_list(source_document, safe_target_image_id)
    if len(next_line_list) == len(existing_line_list):
        return build_api_response(404, '未找到要删除的连线')
    update_data = {
        'line_list': next_line_list,
        **build_engraving_line_reset_fields(),
        'updated_at': format_time_text(),
    }
    update_result = db_operator.update_one('engrave', {'image_id': safe_image_id, 'uid': safe_uid}, update_data, upsert=False, use_set=True)
    if not update_result.get('success'):
        return build_api_response(500, '删除连线失败')
    merged_document = dict(source_document)
    merged_document.update(update_data)
    return build_api_response(200, '删除连线成功', {
        'item': build_engraving_item_response(merged_document),
        'target_image_id': safe_target_image_id,
    })
