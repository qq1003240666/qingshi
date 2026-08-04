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


def get_user_manager_uids(target_uid: str) -> list:
    target_userinfo = get_userinfo_by_uid(target_uid)
    if not isinstance(target_userinfo, dict):
        return []
    return [str(item).strip() for item in (target_userinfo.get('manage_uids') or []) if str(item).strip()]


def get_current_pending_approval_group_index(message_document: Dict[str, Any], current_uid: str) -> int:
    approval_groups = message_document.get('approval_groups', []) if isinstance(message_document.get('approval_groups'), list) else []
    for index, group_item in enumerate(approval_groups):
        approver_uids = [str(item).strip() for item in (group_item.get('approver_uids') or []) if str(item).strip()]
        if str(current_uid or '').strip() not in approver_uids:
            continue
        if str(group_item.get('approver_status', 'pending')).strip() not in {'pending', 'approval'}:
            continue
        decision_list = group_item.get('approver_decisions', []) if isinstance(group_item.get('approver_decisions'), list) else []
        current_decision = next((item for item in decision_list if str(item.get('uid', '')).strip() == str(current_uid or '').strip()), None)
        if not current_decision or str(current_decision.get('action', 'pending')).strip() in {'pending', ''}:
            return index
    return -1


def apply_message_group_decision(message_document: Dict[str, Any], current_uid: str, action: str, comment: str, action_at: str) -> Dict[str, Any]:
    try:
        approval_groups = message_document.get('approval_groups', []) if isinstance(message_document.get('approval_groups'), list) else []
        target_group_indexes = []
        for index, group_item in enumerate(approval_groups):
            approver_uids = [str(item).strip() for item in (group_item.get('approver_uids') or []) if str(item).strip()]
            if str(current_uid or '').strip() not in approver_uids:
                continue
            if str(group_item.get('approver_status', 'pending')).strip() not in {'pending', 'approval'}:
                continue
            decision_list = group_item.get('approver_decisions', []) if isinstance(group_item.get('approver_decisions'), list) else []
            current_decision = next((item for item in decision_list if str(item.get('uid', '')).strip() == str(current_uid or '').strip()), None)
            if current_decision and str(current_decision.get('action', 'pending')).strip() not in {'pending', ''}:
                continue
            target_group_indexes.append(index)
        if not target_group_indexes:
            return {'success': False, 'message': '当前没有可处理的审批组', 'data': {}}
        next_groups = []
        for index, group_item in enumerate(approval_groups):
            next_group = dict(group_item)
            if index in target_group_indexes:
                decision_list = next_group.get('approver_decisions', []) if isinstance(next_group.get('approver_decisions'), list) else []
                decision_list = [item for item in decision_list if str(item.get('uid', '')).strip() != str(current_uid or '').strip()]
                decision_list.append({
                    'uid': str(current_uid or '').strip(),
                    'action': action,
                    'action_at': action_at,
                    'comment': comment,
                })
                next_group['approver_decisions'] = decision_list
                next_group['approver_status'] = action
            next_groups.append(next_group)
        return {'success': True, 'message': '更新审批组成功', 'data': {'approval_groups': next_groups, 'group_indexes': target_group_indexes}}
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f'消息审批决策异常: {e}', exc_info=True)
        return {'success': False, 'message': '消息处理异常，请稍后重试', 'data': {}}


def build_message_list_query(tab: str, current_uid: str) -> Dict[str, Any]:
    safe_tab = str(tab or 'all').strip().lower() or 'all'
    safe_current_uid = str(current_uid or '').strip()
    if safe_tab == 'received':
        return {'recv_uids': safe_current_uid}
    if safe_tab == 'sent':
        return {'sender_uid': safe_current_uid}
    if safe_tab == 'system':
        return {'$or': [{'sender_uid': 'system'}, {'message_type': {'$regex': '^system_', '$options': 'i'}}], 'recv_uids': safe_current_uid}
    return {'$or': [{'sender_uid': safe_current_uid}, {'recv_uids': safe_current_uid}]}


def build_message_list_item(message_document: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'message_id': str(message_document.get('message_id', '')).strip(),
        'sender_uid': str(message_document.get('sender_uid', '')).strip(),
        'carete_at': str(message_document.get('carete_at', '')).strip(),
        'recv_uids': [str(item).strip() for item in (message_document.get('recv_uids') or []) if str(item).strip()],
        'read_uids': [str(item).strip() for item in (message_document.get('read_uids') or []) if str(item).strip()],
        'approval_groups': message_document.get('approval_groups', []) if isinstance(message_document.get('approval_groups'), list) else [],
        'biz_key': str(message_document.get('biz_key', '')).strip(),
        'message_type': str(message_document.get('message_type', '')).strip(),
        'message_status': str(message_document.get('message_status', '')).strip() or 'approval',
        'executed_status': bool(message_document.get('executed_status', False)),
        'executed_at': str(message_document.get('executed_at', '')).strip(),
        'execute_message': str(message_document.get('execute_message', '')).strip(),
        'payload': message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
    }


def build_message_detail_data(message_document: Dict[str, Any]) -> Dict[str, Any]:
    from modules.career.service import get_career_event_link_item
    message_data = build_message_list_item(message_document)
    if str(message_data.get('message_type', '')).strip() == 'event_participant_invite':
        event_id = str(message_data.get('payload', {}).get('event_id', '')).strip()
        if event_id:
            event_result = db_operator.find_one('career_events', {'event_id': event_id})
            if event_result['success'] and event_result['data']:
                event_data = event_result['data']
                career_link_item = get_career_event_link_item(str(event_data.get('of_uid', '')).strip(), event_id)
                if career_link_item:
                    event_data['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
                    event_data['designated_uid'] = [str(uid).strip() for uid in (career_link_item.get('designated_uid') or []) if str(uid).strip()]
                message_data['event_data'] = event_data
    return message_data


def get_unread_message_count_for_user(current_uid: str) -> Dict[str, Any]:
    safe_current_uid = str(current_uid or '').strip()
    if not safe_current_uid:
        return {'success': False, 'message': '缺少用户标识', 'data': {}}
    collection = db_operator.get_collection('messages')
    if collection is None:
        return {'success': False, 'message': 'messages 集合不可用', 'data': {}}
    query = {
        'recv_uids': safe_current_uid,
        '$or': [
            {'read_uids': {'$exists': False}},
            {'read_uids': {'$size': 0}},
            {'read_uids': {'$nin': [safe_current_uid]}},
        ],
    }
    unread_document_list = list(
        collection.find(query, {
            '_id': 0,
            'message_id': 1,
            'message_type': 1,
            'message_status': 1,
            'sender_uid': 1,
            'recv_uids': 1,
            'read_uids': 1,
            'carete_at': 1,
            'created_at': 1,
            'biz_key': 1,
            'payload': 1,
        }).sort([('carete_at', -1), ('message_id', -1)])
    )
    unread_count = len(unread_document_list)
    return {
        'success': True,
        'message': '获取未读消息数量成功',
        'data': {
            'unread_count': unread_count,
            'unread_message_list': unread_document_list,
        }
    }


def build_system_content_audit_reject_message(target_uid: str, upload_file: Dict[str, Any], scene_name: str = '') -> Dict[str, Any]:
    now_text = format_time_text()
    safe_target_uid = str(target_uid or '').strip()
    safe_scene_name = str(scene_name or '').strip() or '媒体内容'
    safe_upload_file = upload_file if isinstance(upload_file, dict) else {}
    upload_file_id = str(safe_upload_file.get('upload_file_id', '')).strip()
    file_name = str(safe_upload_file.get('file_name', '')).strip()
    file_url = str(safe_upload_file.get('url', '')).strip()
    biz_type = str(safe_upload_file.get('biz_type', '')).strip().lower()
    content_type = str(safe_upload_file.get('content_type', '')).strip().lower()
    media_label = '视频' if content_type.startswith('video/') else '图片'
    return {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [safe_target_uid] if safe_target_uid else [],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f'system_content_audit_reject:{upload_file_id}',
        'message_type': 'system_content_audit_reject',
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'title': '内容审核未通过',
            'content': f'您上传的{media_label}未通过内容审核，系统已自动删除该文件并释放对应配额，请在相关页面手动清理记录。',
            'audit_kind': 'media',
            'scene_name': safe_scene_name,
            'biz_type': biz_type,
            'upload_file_id': upload_file_id,
            'file_name': file_name,
            'file_url': file_url,
            'content_type': content_type,
            'action_text': '前往处理',
            'action_type': 'cleanup_invalid_media'
        }
    }
