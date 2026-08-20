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
from shared.wechat_openapi import generate_platform_qrcode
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
ENGRAVING_POSITION_LOCK = threading.RLock()
BACKGROUND_TILE_MAX_SIZE = 500
BACKGROUND_MAX_SPLIT_COUNT = 100


def normalize_engraving_rect(x: Any, y: Any, width: Any, height: Any) -> Dict[str, int]:
    try:
        safe_x = parse_request_number_field(x, default=None)
        safe_y = parse_request_number_field(y, default=None)
        safe_width = parse_request_number_field(width, default=None)
        safe_height = parse_request_number_field(height, default=None)
        if None in {safe_x, safe_y, safe_width, safe_height}:
            return {}
        left = int(safe_x)
        top = int(safe_y)
        rect_width = max(int(safe_width), 72)
        rect_height = max(int(safe_height), 72)
        return {
            'left': left,
            'top': top,
            'width': rect_width,
            'height': rect_height,
            'right': left + rect_width,
            'bottom': top + rect_height,
        }
    except Exception:
        logger.exception('雕刻图片矩形参数解析失败 | x=%s | y=%s | width=%s | height=%s', x, y, width, height)
        return {}


def is_engraving_rect_overlapped(first: Dict[str, int], second: Dict[str, int]) -> bool:
    return (
        int(first.get('left', 0)) < int(second.get('right', 0))
        and int(first.get('right', 0)) > int(second.get('left', 0))
        and int(first.get('top', 0)) < int(second.get('bottom', 0))
        and int(first.get('bottom', 0)) > int(second.get('top', 0))
    )


def find_engraving_position_conflict(rect: Dict[str, int], exclude_image_id: str = '', background_only: bool = False, exclude_background_group_id: str = '') -> Dict[str, Any]:
    if not rect:
        return {'success': False, 'message': '雕刻坐标或尺寸格式无效', 'conflict': False, 'item': {}}
    try:
        query = {
            'image_url': {'$exists': True, '$ne': ''},
            'x': {'$lt': int(rect.get('right', 0))},
            'y': {'$lt': int(rect.get('bottom', 0))},
            'is_background': True if background_only else {'$ne': True},
        }
        safe_exclude_image_id = str(exclude_image_id or '').strip()
        if safe_exclude_image_id:
            query['image_id'] = {'$ne': safe_exclude_image_id}
        safe_exclude_background_group_id = str(exclude_background_group_id or '').strip()
        if safe_exclude_background_group_id:
            query['background_group_id'] = {'$ne': safe_exclude_background_group_id}
        result = db_operator.find_many(
            'engrave',
            query=query,
            projection={'image_id': 1, 'uid': 1, 'x': 1, 'y': 1, 'width': 1, 'height': 1, 'image_url': 1, 'is_background': 1, 'background_group_id': 1},
        )
        if not result.get('success'):
            logger.error('检测雕刻图片位置失败 | message=%s', result.get('message', ''))
            return {'success': False, 'message': '检测图片位置失败', 'conflict': False, 'item': {}}
        for item in (result.get('data') or []):
            existing_rect = normalize_engraving_rect(
                item.get('x', 0),
                item.get('y', 0),
                item.get('width', 72),
                item.get('height', 72),
            )
            if not existing_rect:
                continue
            if is_engraving_rect_overlapped(rect, existing_rect):
                return {'success': True, 'message': '当前位置已有图片，不能摆放', 'conflict': True, 'item': item}
        return {'success': True, 'message': '位置可用', 'conflict': False, 'item': {}}
    except Exception as error:
        logger.exception('检测雕刻图片位置异常 | error=%s | rect=%s | exclude_image_id=%s', error, rect, exclude_image_id)
        return {'success': False, 'message': '检测图片位置失败', 'conflict': False, 'item': {}}


def ensure_engraving_position_available(rect: Dict[str, int], exclude_image_id: str = '', background_only: bool = False, exclude_background_group_id: str = '') -> Dict[str, Any]:
    conflict_result = find_engraving_position_conflict(
        rect,
        exclude_image_id=exclude_image_id,
        background_only=background_only,
        exclude_background_group_id=exclude_background_group_id,
    )
    if not conflict_result.get('success'):
        return build_api_response(400, conflict_result.get('message') or '检测图片位置失败')
    if conflict_result.get('conflict'):
        conflict_item = conflict_result.get('item') or {}
        message = '当前位置已有背景图，不能摆放' if background_only else '当前位置已有图片，不能摆放'
        return build_api_response(409, message, {
            'conflict_image_id': str(conflict_item.get('image_id', '')).strip(),
            'conflict_background_group_id': str(conflict_item.get('background_group_id', '')).strip(),
        })
    return build_api_response(200, '位置可用')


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
    link_homepage_id = str(document.get('link_homepage_id', '')).strip()
    link_homepage_title = str(document.get('link_homepage_title', '')).strip()
    related_org_career = str(document.get('related_org_career', '')).strip()
    related_org_event = str(document.get('related_org_event', '')).strip()
    related_org_event_id = str(document.get('related_org_event_id', '')).strip()
    related_org_event_title = str(document.get('related_org_event_title', '')).strip()
    related_org_name = str(document.get('related_org_name', '')).strip()
    related_org_career_share_id = str(document.get('related_org_career_share_id', '')).strip()
    related_org_career_share_title = str(document.get('related_org_career_share_title', '')).strip()
    line_list = normalize_engraving_line_list(document)
    first_line_item = line_list[0] if line_list else {}
    uploader_userinfo = get_userinfo_by_uid(uploader_uid) if uploader_uid else {}
    def safe_int(value: Any, default: int = 0) -> int:
        try:
            return int(float(value or default))
        except Exception:
            return int(default)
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
        'background_group_id': str(document.get('background_group_id', '')).strip(),
        'background_row': safe_int(document.get('background_row', 0)),
        'background_col': safe_int(document.get('background_col', 0)),
        'background_rows': safe_int(document.get('background_rows', 0)),
        'background_cols': safe_int(document.get('background_cols', 0)),
        'background_source_width': safe_int(document.get('background_source_width', 0)),
        'background_source_height': safe_int(document.get('background_source_height', 0)),
        'background_width': safe_int(document.get('background_width', 0)),
        'background_height': safe_int(document.get('background_height', 0)),
        'related_type': str(document.get('related_type', '')).strip(),
        'related_person': related_person,
        'related_event': related_event,
        'related_person_career': str(document.get('related_person_career', related_person)).strip(),
        'related_person_event': str(document.get('related_person_event', related_event)).strip(),
        'related_share_id': related_share_id,
        'related_share_password': related_share_password,
        'related_share_title': related_share_title,
        'link_homepage_id': link_homepage_id,
        'link_homepage_title': link_homepage_title,
        'related_org_career': related_org_career,
        'related_org_event': related_org_event,
        'related_org_event_id': related_org_event_id,
        'related_org_event_title': related_org_event_title,
        'related_org_name': related_org_name,
        'related_org_career_share_id': related_org_career_share_id,
        'related_org_career_share_title': related_org_career_share_title,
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
    link_homepage_id = str(request_data.get('link_homepage_id', '')).strip()
    link_homepage_title = str(request_data.get('link_homepage_title', '')).strip()
    # 组织关联字段
    related_org_career = str(request_data.get('related_org_career', '')).strip()
    related_org_event = str(request_data.get('related_org_event', '')).strip()
    related_org_event_id = str(request_data.get('related_org_event_id', '')).strip()
    related_org_event_title = str(request_data.get('related_org_event_title', '')).strip()
    related_org_name = str(request_data.get('related_org_name', '')).strip()
    related_org_career_share_id = str(request_data.get('related_org_career_share_id', '')).strip()
    related_org_career_share_title = str(request_data.get('related_org_career_share_title', '')).strip()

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

    # 组织关联互斥：如果设置了组织关联，清除个人关联
    if related_org_career or related_org_event:
        related_person_career = ''
        related_person_event = ''
        related_share_id = ''
        related_share_password = ''
        related_share_title = ''
        if related_org_event:
            related_org_career = ''
            related_org_career_share_id = ''
            related_org_career_share_title = ''
        elif related_org_career:
            related_org_event = ''
            related_org_event_id = ''
            related_org_event_title = ''

    related_type = 'org_event' if related_org_event else ('org_career' if related_org_career else ('event' if related_event else ('career' if related_person_career or related_person else '')))

    return {
        'related_type': related_type,
        'related_person': related_person,
        'related_event': related_event,
        'related_person_career': related_person_career,
        'related_person_event': related_person_event,
        'related_share_id': related_share_id,
        'related_share_password': related_share_password,
        'related_share_title': related_share_title,
        'link_homepage_id': link_homepage_id,
        'link_homepage_title': link_homepage_title,
        'related_org_career': related_org_career,
        'related_org_event': related_org_event,
        'related_org_event_id': related_org_event_id,
        'related_org_event_title': related_org_event_title,
        'related_org_name': related_org_name,
        'related_org_career_share_id': related_org_career_share_id,
        'related_org_career_share_title': related_org_career_share_title,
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
        'background_group_id': str(request_data.get('background_group_id', '')).strip(),
        'background_row': int(parse_request_number_field(request_data.get('background_row', 0), default=0) or 0),
        'background_col': int(parse_request_number_field(request_data.get('background_col', 0), default=0) or 0),
        'background_rows': int(parse_request_number_field(request_data.get('background_rows', 0), default=0) or 0),
        'background_cols': int(parse_request_number_field(request_data.get('background_cols', 0), default=0) or 0),
        'background_source_width': int(parse_request_number_field(request_data.get('background_source_width', 0), default=0) or 0),
        'background_source_height': int(parse_request_number_field(request_data.get('background_source_height', 0), default=0) or 0),
        'background_width': int(parse_request_number_field(request_data.get('background_width', 0), default=0) or 0),
        'background_height': int(parse_request_number_field(request_data.get('background_height', 0), default=0) or 0),
        **relation_fields,
        'line_list': line_list,
        'upload_file_id': str(upload_file_document.get('upload_file_id', '')).strip(),
        'created_at': now_text,
        'updated_at': now_text,
    }


def generate_background_group_id() -> str:
    return f'bg_{format_ymdhms_for_id()}_{secrets.token_hex(3)}'


def build_background_rect_from_request(request_data: Dict[str, Any]) -> Dict[str, int]:
    return normalize_engraving_rect(
        request_data.get('x', request_data.get('left', 0)),
        request_data.get('y', request_data.get('top', 0)),
        request_data.get('width', 0),
        request_data.get('height', 0),
    )


def check_engraving_background_position(request_data: Dict[str, Any]) -> Dict[str, Any]:
    rect = build_background_rect_from_request(request_data or {})
    if not rect:
        return build_api_response(400, '背景图坐标或尺寸格式无效')
    return ensure_engraving_position_available(
        rect,
        background_only=True,
        exclude_background_group_id=str((request_data or {}).get('background_group_id', '')).strip(),
    )


def get_valid_background_split_value(value: Any, default: int = 1) -> int:
    safe_value = int(parse_request_number_field(value, default=default) or default)
    return safe_value if 1 <= safe_value <= BACKGROUND_MAX_SPLIT_COUNT else 0


def is_background_tile_size_valid(total_width: int, total_height: int, rows: int, cols: int) -> bool:
    max_tile_width = (int(total_width or 0) + int(cols or 1) - 1) // int(cols or 1)
    max_tile_height = (int(total_height or 0) + int(rows or 1) - 1) // int(rows or 1)
    return max_tile_width <= BACKGROUND_TILE_MAX_SIZE and max_tile_height <= BACKGROUND_TILE_MAX_SIZE


def get_background_tile_rect(base_x: int, base_y: int, total_width: int, total_height: int, rows: int, cols: int, row: int, col: int) -> Dict[str, int]:
    base_tile_width = total_width // cols
    base_tile_height = total_height // rows
    tile_x = base_x + base_tile_width * col
    tile_y = base_y + base_tile_height * row
    tile_width = total_width - base_tile_width * col if col == cols - 1 else base_tile_width
    tile_height = total_height - base_tile_height * row if row == rows - 1 else base_tile_height
    return {
        'x': tile_x,
        'y': tile_y,
        'width': max(int(tile_width), 1),
        'height': max(int(tile_height), 1),
    }


def save_engraving_background_batch(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(current_uid or '').strip()
    if not safe_uid:
        return build_api_response(400, '缺少用户标识')
    safe_request_data = request_data or {}
    rect = build_background_rect_from_request(safe_request_data)
    if not rect:
        return build_api_response(400, '背景图坐标或尺寸格式无效')
    rows = get_valid_background_split_value(safe_request_data.get('split_rows', safe_request_data.get('background_rows', 1)), default=1)
    cols = get_valid_background_split_value(safe_request_data.get('split_cols', safe_request_data.get('background_cols', 1)), default=1)
    if not rows or not cols:
        return build_api_response(400, '背景图拆分参数无效')
    if not is_background_tile_size_valid(rect['width'], rect['height'], rows, cols):
        return build_api_response(400, '背景图单个分片不能超过500px')
    item_list = safe_request_data.get('items') if isinstance(safe_request_data.get('items'), list) else []
    if len(item_list) != rows * cols:
        return build_api_response(400, '背景图分片数量不匹配')
    group_id = str(safe_request_data.get('background_group_id', '')).strip() or generate_background_group_id()
    source_width = int(parse_request_number_field(safe_request_data.get('source_width', safe_request_data.get('background_source_width', rect['width'])), default=rect['width']) or rect['width'])
    source_height = int(parse_request_number_field(safe_request_data.get('source_height', safe_request_data.get('background_source_height', rect['height'])), default=rect['height']) or rect['height'])
    occupied_cells = set()
    documents = []
    upload_file_ids = []
    now_text = format_time_text()
    for raw_item in item_list:
        item = raw_item if isinstance(raw_item, dict) else {}
        row = int(parse_request_number_field(item.get('row', item.get('background_row', 0)), default=0) or 0)
        col = int(parse_request_number_field(item.get('col', item.get('background_col', 0)), default=0) or 0)
        if row < 0 or row >= rows or col < 0 or col >= cols:
            return build_api_response(400, '背景图分片行列无效')
        cell_key = f'{row}-{col}'
        if cell_key in occupied_cells:
            return build_api_response(400, '背景图分片重复')
        occupied_cells.add(cell_key)
        upload_file_id = str(item.get('upload_file_id', '')).strip()
        image_url = str(item.get('image_url', '')).strip()
        upload_file_document = get_available_engraving_upload_file(safe_uid, upload_file_id, image_url)
        if not upload_file_document:
            return build_api_response(400, '未找到可用的背景图上传文件')
        tile_rect = get_background_tile_rect(rect['left'], rect['top'], rect['width'], rect['height'], rows, cols, row, col)
        document = build_engraving_document(safe_uid, {
            'upload_file_id': upload_file_id,
            'image_url': image_url,
            'x': tile_rect['x'],
            'y': tile_rect['y'],
            'width': tile_rect['width'],
            'height': tile_rect['height'],
            'style': 'none',
            'is_background': True,
            'background_group_id': group_id,
            'background_row': row,
            'background_col': col,
            'background_rows': rows,
            'background_cols': cols,
            'background_source_width': source_width,
            'background_source_height': source_height,
            'background_width': rect['width'],
            'background_height': rect['height'],
        }, upload_file_document)
        document['created_at'] = now_text
        document['updated_at'] = now_text
        documents.append(document)
        upload_file_ids.append(str(upload_file_document.get('upload_file_id', '')).strip())
    with ENGRAVING_POSITION_LOCK:
        position_result = ensure_engraving_position_available(rect, background_only=True)
        if position_result.get('code') != 200:
            return position_result
        insert_result = db_operator.insert_many('engrave', documents, ordered=True)
        if not insert_result.get('success'):
            return build_api_response(500, '保存背景图失败')
        usage_result = batch_set_upload_files_usage_status(upload_file_ids, 'active')
        if not usage_result.get('success'):
            db_operator.delete_many('engrave', {'background_group_id': group_id, 'uid': safe_uid})
            return build_api_response(500, usage_result.get('message') or '更新背景图文件状态失败')
    return build_api_response(200, '保存背景图成功', {
        'background_group_id': group_id,
        'items': [build_engraving_item_response(item) for item in documents],
        'count': len(documents),
    })


def update_engraving_background_group(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(current_uid or '').strip()
    safe_request_data = request_data or {}
    group_id = str(safe_request_data.get('background_group_id', '')).strip()
    if not safe_uid or not group_id:
        return build_api_response(400, '缺少背景图组标识')
    rect = build_background_rect_from_request(safe_request_data)
    if not rect:
        return build_api_response(400, '背景图坐标或尺寸格式无效')
    result = db_operator.find_many('engrave', {
        'uid': safe_uid,
        'is_background': True,
        'background_group_id': group_id,
    }, limit=20)
    if not result.get('success'):
        return build_api_response(500, '查询背景图失败')
    background_items = [item for item in (result.get('data') or []) if str(item.get('image_id', '')).strip()]
    if not background_items:
        return build_api_response(404, '未找到可调整的背景图')
    first_item = background_items[0]
    rows = int(first_item.get('background_rows', 1) or 1)
    cols = int(first_item.get('background_cols', 1) or 1)
    if not is_background_tile_size_valid(rect['width'], rect['height'], rows, cols):
        return build_api_response(400, '背景图单个分片不能超过500px')
    source_width = int(first_item.get('background_source_width', rect['width']) or rect['width'])
    source_height = int(first_item.get('background_source_height', rect['height']) or rect['height'])
    now_text = format_time_text()
    updated_items = []
    with ENGRAVING_POSITION_LOCK:
        position_result = ensure_engraving_position_available(
            rect,
            background_only=True,
            exclude_background_group_id=group_id,
        )
        if position_result.get('code') != 200:
            return position_result
        for item in background_items:
            row = int(item.get('background_row', 0) or 0)
            col = int(item.get('background_col', 0) or 0)
            tile_rect = get_background_tile_rect(rect['left'], rect['top'], rect['width'], rect['height'], rows, cols, row, col)
            update_data = {
                'x': tile_rect['x'],
                'y': tile_rect['y'],
                'width': tile_rect['width'],
                'height': tile_rect['height'],
                'background_width': rect['width'],
                'background_height': rect['height'],
                'background_source_width': source_width,
                'background_source_height': source_height,
                'updated_at': now_text,
            }
            update_result = db_operator.update_one('engrave', {'image_id': item.get('image_id'), 'uid': safe_uid, 'background_group_id': group_id}, update_data, upsert=False, use_set=True)
            if not update_result.get('success'):
                return build_api_response(500, '调整背景图失败')
            merged_item = dict(item)
            merged_item.update(update_data)
            updated_items.append(merged_item)
    return build_api_response(200, '调整背景图成功', {
        'background_group_id': group_id,
        'items': [build_engraving_item_response(item) for item in updated_items],
        'count': len(updated_items),
    })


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
    rect = normalize_engraving_rect(x, y, width, height)
    update_data = {
        'x': int(x),
        'y': int(y),
        'width': max(int(width), 72),
        'height': max(int(height), 72),
        'style': normalize_engraving_style(request_data.get('style', image_document.get('style', 'rounded'))),
        **build_engraving_relation_fields(request_data or {}),
        'updated_at': format_time_text(),
    }

    with ENGRAVING_POSITION_LOCK:
        position_result = ensure_engraving_position_available(rect, exclude_image_id=safe_image_id)
        if position_result.get('code') != 200:
            return position_result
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


def generate_engraving_qrcode(center_x: Any, center_y: Any, client_platform: str = 'mp-weixin') -> Dict[str, Any]:
    safe_center_x = parse_request_number_field(center_x, default=None)
    safe_center_y = parse_request_number_field(center_y, default=None)
    if safe_center_x is None or safe_center_y is None:
        return build_api_response(400, '雕刻分享坐标格式无效')
    scene = f'g={int(safe_center_x)}_{int(safe_center_y)}'
    result = generate_platform_qrcode(
        client_platform=client_platform,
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


def get_or_create_engraving_home_coord(current_uid: str) -> Dict[str, Any]:
    """获取或生成用户的专属坐标，使用 engraving_home_coords 集合存储"""
    import random
    safe_uid = str(current_uid or '').strip()
    if not safe_uid:
        return build_api_response(400, '缺少用户标识')
    # 查找已有专属坐标
    result = db_operator.find_one('engraving_home_coords', {'uid': safe_uid})
    if result.get('success') and result.get('data'):
        doc = result['data']
        return build_api_response(200, '获取专属坐标成功', {
            'uid': safe_uid,
            'home_x': int(doc.get('home_x', 0)),
            'home_y': int(doc.get('home_y', 0)),
            'is_new': False,
        })
    # 生成随机专属坐标：范围 [-1000000, +100000]
    home_x = random.randint(-1000000, 100000)
    home_y = random.randint(-1000000, 100000)
    now_text = format_time_text()
    doc = {
        'uid': safe_uid,
        'home_x': home_x,
        'home_y': home_y,
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_result = db_operator.insert_one('engraving_home_coords', doc)
    if not insert_result.get('success'):
        return build_api_response(500, '生成专属坐标失败')
    return build_api_response(200, '生成专属坐标成功', {
        'uid': safe_uid,
        'home_x': home_x,
        'home_y': home_y,
        'is_new': True,
    })
