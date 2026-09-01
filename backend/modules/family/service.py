"""
Service module - business logic functions.
Auto-extracted from app.py. Review and verify imports.
"""
import base64
import datetime
import hashlib
import hmac
import importlib.util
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

logger = get_logger('FAMILY')
content_audit_logger = get_rotating_file_logger('CONTENT_AUDIT', 'content_audit.log')

# ── dynamic import for calculate_kinship ──────────────────────────────
calculate_kinship = None
for _candidate_path in [
    Path(__file__).resolve().parent.parent.parent / 'utils' / 'calculate_appellation.py',
    Path(__file__).resolve().parent.parent.parent.parent / 'oldbackend' / 'utils' / 'calculate_appellation.py',
]:
    if not _candidate_path.exists():
        continue
    _calculate_appellation_spec = importlib.util.spec_from_file_location('old_calculate_appellation', _candidate_path)
    _calculate_appellation_module = importlib.util.module_from_spec(_calculate_appellation_spec) if _calculate_appellation_spec and _calculate_appellation_spec.loader else None
    if not (_calculate_appellation_module and _calculate_appellation_spec and _calculate_appellation_spec.loader):
        continue
    _calculate_appellation_spec.loader.exec_module(_calculate_appellation_module)
    calculate_kinship = getattr(_calculate_appellation_module, 'calculate_kinship', None)
    if calculate_kinship:
        break


# ══════════════════════════════════════════════════════════════════════════
#  FAMILY  UID  COLLATION
# ══════════════════════════════════════════════════════════════════════════

def init_family_uid_collation_layer(uid: str) -> Dict[str, Any]:
    safe_uid = ensure_existing_user_uid(uid)
    if not safe_uid:
        return {'success': False, 'message': 'uid 不存在或格式无效', 'data': {}}
    document = {
        'parent_layer_ids': [],
        'child_layer_ids': [],
		'privacy_setting': {'show_career': True, 'visible_level': 99, 'share_id': '', 'share_title': '', 'default_career': True},
        'uid': safe_uid
    }
    return db_operator.update_one('family_uid_collation_layer', {'uid': document['uid']}, document, upsert=True, use_set=True)


def get_family_uid_collation_document(target_uid: str) -> Dict[str, Any]:
    result = db_operator.find_one('family_uid_collation_layer', {'uid': str(target_uid or '').strip()})
    return result['data'] if result['success'] and result['data'] else {}


def ensure_family_uid_collation_document(target_uid: str) -> Dict[str, Any]:
    safe_uid = ensure_existing_user_uid(target_uid)
    if not safe_uid:
        return {}
    document = get_family_uid_collation_document(safe_uid)
    if document:
        return document
    init_family_uid_collation_layer(safe_uid)
    return get_family_uid_collation_document(safe_uid)


# ══════════════════════════════════════════════════════════════════════════
#  FAMILY  LAYER  OPERATIONS
# ══════════════════════════════════════════════════════════════════════════

def get_family_layer_document(layer_id: str) -> Dict[str, Any]:
    result = db_operator.find_one('family_layer', {'layer_id': str(layer_id or '').strip()})
    return result['data'] if result['success'] and result['data'] else {}


def normalize_family_uid_list(uid_list: Any) -> list:
    if not isinstance(uid_list, list):
        return []
    return [str(item).strip() for item in uid_list if str(item).strip()]


def normalize_family_privacy_setting(privacy_setting: Any) -> Dict[str, Any]:
    safe_privacy_setting = privacy_setting if isinstance(privacy_setting, dict) else {}
    show_career = bool(safe_privacy_setting.get('show_career', True))
    share_id = str(safe_privacy_setting.get('share_id', '') or '').strip()
    default_career = bool(safe_privacy_setting.get('default_career', True))
    try:
        raw_visible_level = safe_privacy_setting.get('visible_level', 99)
        if raw_visible_level in (None, ''):
            raw_visible_level = 99
        visible_level = int(raw_visible_level)
    except Exception:
        visible_level = 99
    visible_level = max(0, min(visible_level, 99))
    share_title = ''
    if show_career and not default_career and share_id:
        share_doc = db_operator.find_one('share_career', {'share_id': share_id})
        if share_doc['success'] and share_doc['data']:
            share_title = str(share_doc['data'].get('title', '')).strip() or share_id
    else:
        share_id = ''
    return {
        'show_career': show_career,
        'visible_level': visible_level,
        'share_id': share_id,
        'share_title': share_title,
        'default_career': bool(show_career and default_career)
    }


def get_family_privacy_setting(target_uid: str) -> Dict[str, Any]:
    document = get_family_uid_collation_document(target_uid)
    return normalize_family_privacy_setting(document.get('privacy_setting', {}))


def resolve_family_career_access(current_uid: str, target_uid: str) -> Dict[str, Any]:
    """
    判断 current_uid 对 target_uid 个人生涯在族谱中的访问方式（用于「查看此人生涯」）。

    依据 family_uid_collation_layer 中 privacy_setting 决定：
    返回 {'mode': 'manage'|'full'|'shared'|'denied', 'share_id': str, 'message': str}
    - manage：本人或管理者，可直接查看全部
    - full  ：非管理者，对方 show_career=true 且 default_career=true，查看全部非隐私生涯
    - shared：非管理者，对方 default_career=false，依据 share_id 查看指定分享
    - denied：无访问权限
    """
    safe_current = str(current_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    if not safe_target:
        return {'mode': 'denied', 'share_id': '', 'message': '缺少目标用户'}
    if safe_current == safe_target or can_manage_target_user(safe_current, safe_target):
        return {'mode': 'manage', 'share_id': '', 'message': ''}
    privacy = get_family_privacy_setting(safe_target)
    if not privacy.get('show_career'):
        return {'mode': 'denied', 'share_id': '', 'message': '对方未开启生涯展示'}
    if privacy.get('default_career'):
        return {'mode': 'full', 'share_id': '', 'message': ''}
    share_id = str(privacy.get('share_id', '') or '').strip()
    if share_id:
        return {'mode': 'shared', 'share_id': share_id, 'message': ''}
    return {'mode': 'denied', 'share_id': '', 'message': '对方未配置可查看的生涯'}


def can_family_member_be_visible(target_uid: str, current_distance: int) -> bool:
    privacy_setting = get_family_privacy_setting(target_uid)
    raw_visible_level = privacy_setting.get('visible_level', 99)
    if raw_visible_level in (None, ''):
        raw_visible_level = 99
    visible_level = int(raw_visible_level)
    return int(current_distance or 0) <= visible_level


def get_selected_family_layer_id(family_uid_document: Dict[str, Any], select_family_type: str, select_child_family_index: int = 0) -> str:
    if select_family_type == 'parent':
        parent_layer_ids = normalize_family_uid_list(family_uid_document.get('parent_layer_ids', []))
        return parent_layer_ids[0] if parent_layer_ids else ''
    child_layer_ids = normalize_family_uid_list(family_uid_document.get('child_layer_ids', []))
    if not child_layer_ids:
        return ''
    safe_index = max(0, min(int(select_child_family_index or 0), len(child_layer_ids) - 1))
    return child_layer_ids[safe_index]


def get_family_member_birthday(uid: str) -> str:
    userinfo = get_userinfo_by_uid(uid)
    return str(userinfo.get('birthday', '')).strip() if isinstance(userinfo, dict) else ''


def get_family_member_gender(uid: str) -> int:
    userinfo = get_userinfo_by_uid(uid)
    try:
        return int(userinfo.get('gender', 0) or 0) if isinstance(userinfo, dict) else 0
    except Exception:
        return 0


def get_sibling_relation_key(select_uid: str, sibling_uid: str) -> str:
    select_birthday = get_family_member_birthday(select_uid)
    sibling_birthday = get_family_member_birthday(sibling_uid)
    sibling_gender = get_family_member_gender(sibling_uid)
    is_older = False
    if select_birthday and sibling_birthday:
        is_older = sibling_birthday < select_birthday
    if sibling_gender == 2:
        return 'bigsister' if is_older else 'smallsister'
    return 'bigbrother' if is_older else 'smallbrother'


def build_next_relation_chain(select_family_type: str, select_uid: str, member_uid: str, member_role: str, current_relation_chain: Any) -> list:
    base_chain = [str(item).strip() for item in (current_relation_chain or []) if str(item).strip()]
    if member_uid == select_uid:
        return base_chain
    if select_family_type == 'parent':
        if member_role == 'man':
            return base_chain + ['father']
        if member_role == 'woman':
            return base_chain + ['mother']
        if member_role == 'child':
            return base_chain + [get_sibling_relation_key(select_uid, member_uid)]
    if select_family_type == 'child':
        if member_role in {'man', 'woman'}:
            return base_chain + ['spouse']
        member_gender = get_family_member_gender(member_uid)
        return base_chain + ['daughter' if member_gender == 2 else 'son']
    return base_chain


def get_appellation_by_relation_chain(relation_chain: Any, select_uid: str = '', member_uid: str = '') -> str:
    safe_chain = [str(item).strip() for item in (relation_chain or []) if str(item).strip()]
    if not safe_chain:
        return '我'
    if calculate_kinship and select_uid and member_uid:
        select_userinfo = get_userinfo_by_uid(select_uid)
        member_userinfo = get_userinfo_by_uid(member_uid)
        if isinstance(select_userinfo, dict) and isinstance(member_userinfo, dict) and select_userinfo and member_userinfo:
            try:
                return str(calculate_kinship(safe_chain, select_userinfo, member_userinfo) or '').strip() or '亲属'
            except Exception:
                logger.exception('旧版称谓计算失败: select_uid=%s member_uid=%s relation_chain=%s', select_uid, member_uid, safe_chain)
    if safe_chain == ['father']:
        return '父亲'
    if safe_chain == ['mother']:
        return '母亲'
    if safe_chain == ['spouse']:
        return '伴侣'
    if safe_chain == ['son']:
        return '儿子'
    if safe_chain == ['daughter']:
        return '女儿'
    if safe_chain == ['bigbrother']:
        return '哥哥'
    if safe_chain == ['smallbrother']:
        return '弟弟'
    if safe_chain == ['bigsister']:
        return '姐姐'
    if safe_chain == ['smallsister']:
        return '妹妹'
    return '亲属'


def get_next_family_distance(select_family_type: str, current_distance: int, member_uid: str, select_uid: str, member_role: str) -> int:
    safe_distance = int(current_distance or 0)
    if member_uid == select_uid:
        return safe_distance
    if safe_distance == 0:
        if select_family_type == 'parent' and member_role in {'man', 'woman'}:
            return 0
        if select_family_type == 'child' and member_role == 'child':
            return 0
    return safe_distance + 1


def get_member_of_direction(select_family_type: str, member_uid: str, select_uid: str, member_role: str) -> str:
    if member_uid == select_uid:
        return 'root'
    if select_family_type == 'parent':
        return 'child' if member_role in {'man', 'woman'} else 'parent'
    if select_family_type == 'child':
        return 'parent' if member_role == 'child' else 'child'
    return 'root'


def build_family_member_output(select_family_type: str, select_uid: str, member_uid: str, member_role: str, current_distance: int, relation_chain: Any) -> Dict[str, Any]:
    if not member_uid:
        return {}
    next_relation_chain = build_next_relation_chain(select_family_type, select_uid, member_uid, member_role, relation_chain)
    next_distance = get_next_family_distance(select_family_type, current_distance, member_uid, select_uid, member_role)
    return {
        'uid': member_uid,
        'appellation': get_appellation_by_relation_chain(next_relation_chain, select_uid, member_uid),
        'current_distance': next_distance,
        'relation_chain': next_relation_chain,
        'of_direction': get_member_of_direction(select_family_type, member_uid, select_uid, member_role)
    }


def normalize_parent_uid_slots(parent_uids: Any) -> list:
    if isinstance(parent_uids, list):
        result = []
        for index in range(2):
            result.append(str(parent_uids[index] if index < len(parent_uids) else '').strip())
        return result
    return []


def normalize_family_layer_members(layer_document: Dict[str, Any]) -> Dict[str, Any]:
    parent_uids_list = normalize_parent_uid_slots(layer_document.get('parent_uids_list', []))
    child_uids_list = normalize_family_uid_list(layer_document.get('child_uids_list', []))
    if not parent_uids_list:
        parent_uids_list = [
            str(layer_document.get('man_uid', '')).strip(),
            str(layer_document.get('woman_uid', '')).strip(),
        ]
    if not child_uids_list:
        child_uids_list = normalize_family_uid_list(layer_document.get('child_uids', []))
    return {
        'layer_id': str(layer_document.get('layer_id', '') or layer_document.get('family_id', '')).strip(),
        'parent_uids_list': parent_uids_list[:2],
        'child_uids_list': child_uids_list,
    }


def save_family_layer_document(layer_document: Dict[str, Any]) -> Dict[str, Any]:
    normalized_layer = normalize_family_layer_members(layer_document)
    if not normalized_layer.get('layer_id'):
        return {'success': False, 'message': '缺少 layer_id', 'data': {}}
    update_document = {
        '$set': {
            'layer_id': normalized_layer['layer_id'],
            'parent_uids_list': normalized_layer['parent_uids_list'],
            'child_uids_list': normalized_layer['child_uids_list'],
        },
        '$unset': {
            'man_uid': '',
            'woman_uid': '',
            'child_uids': '',
            'child_index': '',
        }
    }
    return db_operator.update_one('family_layer', {'layer_id': normalized_layer['layer_id']}, update_document, upsert=True, use_set=False)


def append_unique_value(target_list: Any, value: str) -> list:
    base_list = [str(item).strip() for item in (target_list or []) if str(item).strip()]
    safe_value = str(value or '').strip()
    if safe_value and safe_value not in base_list:
        base_list.append(safe_value)
    return base_list


def remove_value_from_list(target_list: Any, value: str) -> list:
    safe_value = str(value or '').strip()
    return [str(item).strip() for item in (target_list or []) if str(item).strip() and str(item).strip() != safe_value]


def update_family_uid_layer_membership(target_uid: str, layer_id: str, family_role_type: str, action: str = 'add') -> Dict[str, Any]:
    document = ensure_family_uid_collation_document(target_uid)
    if not document:
        return {'success': False, 'message': '族谱索引不存在', 'data': {}}
    parent_layer_ids = normalize_family_uid_list(document.get('parent_layer_ids', []))
    child_layer_ids = normalize_family_uid_list(document.get('child_layer_ids', []))
    if family_role_type == 'child':
        parent_layer_ids = append_unique_value(parent_layer_ids, layer_id) if action == 'add' else remove_value_from_list(parent_layer_ids, layer_id)
    else:
        child_layer_ids = append_unique_value(child_layer_ids, layer_id) if action == 'add' else remove_value_from_list(child_layer_ids, layer_id)
    return db_operator.update_one('family_uid_collation_layer', {'uid': str(target_uid or '').strip()}, {
        'parent_layer_ids': parent_layer_ids,
        'child_layer_ids': child_layer_ids,
    }, upsert=False, use_set=True)


def create_tmp_family_user(manager_uid: str, tmp_user_data: Dict[str, Any]) -> Dict[str, Any]:
    uid = generate_uid('2')
    now_text = format_time_text()
    document = {
        'uid': uid,
        'of_uid': str(manager_uid or '').strip(),
        'avatar': str(tmp_user_data.get('avatar', '') or tmp_user_data.get('avatar_url', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
        'nickname': str(tmp_user_data.get('nickname', '') or tmp_user_data.get('username', '') or f'临时成员{uid[-4:]}').strip(),
        'birthday': str(tmp_user_data.get('birthday', '')).strip(),
        'gender': int(tmp_user_data.get('gender', tmp_user_data.get('gender_index', 0)) or 0),
        'bio': '',
        'manage_uids': [str(manager_uid or '').strip()],
        'phone': '',
        'region': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    if not db_operator.insert_one('tmp_user_profile', document)['success']:
        return {'success': False, 'message': '创建临时成员失败', 'data': {}}
    init_family_uid_collation_layer(uid)
    return {'success': True, 'message': '创建临时成员成功', 'data': document}


def add_user_to_family_layer(layer_document: Dict[str, Any], target_uid: str, relationship: str) -> Dict[str, Any]:
    normalized_layer = normalize_family_layer_members(layer_document)
    safe_uid = str(target_uid or '').strip()
    if relationship == 'man':
        if normalized_layer['parent_uids_list'][0] and normalized_layer['parent_uids_list'][0] != safe_uid:
            return {'success': False, 'message': '当前家庭已存在父角色', 'data': {}}
        normalized_layer['parent_uids_list'][0] = safe_uid
    elif relationship == 'woman':
        if normalized_layer['parent_uids_list'][1] and normalized_layer['parent_uids_list'][1] != safe_uid:
            return {'success': False, 'message': '当前家庭已存在母角色', 'data': {}}
        normalized_layer['parent_uids_list'][1] = safe_uid
    else:
        normalized_layer['child_uids_list'] = append_unique_value(normalized_layer['child_uids_list'], safe_uid)
    return {'success': True, 'message': '添加家庭成员成功', 'data': normalized_layer}


def remove_user_from_family_layer(layer_document: Dict[str, Any], target_uid: str) -> Dict[str, Any]:
    normalized_layer = normalize_family_layer_members(layer_document)
    safe_uid = str(target_uid or '').strip()
    if normalized_layer['parent_uids_list'][0] == safe_uid:
        normalized_layer['parent_uids_list'][0] = ''
    if normalized_layer['parent_uids_list'][1] == safe_uid:
        normalized_layer['parent_uids_list'][1] = ''
    normalized_layer['child_uids_list'] = remove_value_from_list(normalized_layer['child_uids_list'], safe_uid)
    return {'success': True, 'message': '移除家庭成员成功', 'data': normalized_layer}


# ══════════════════════════════════════════════════════════════════════════
#  FAMILY  VALIDATION  HELPERS
# ══════════════════════════════════════════════════════════════════════════

def normalize_tmp_family_user_data(tmp_user_data: Any) -> Dict[str, Any]:
    if not isinstance(tmp_user_data, dict):
        return {}
    try:
        gender = int(tmp_user_data.get('gender', tmp_user_data.get('gender_index', 0)) or 0)
    except Exception:
        gender = 0
    try:
        gender_index = int(tmp_user_data.get('gender_index', tmp_user_data.get('gender', 0)) or 0)
    except Exception:
        gender_index = 0
    return {
        'username': str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip(),
        'nickname': str(tmp_user_data.get('nickname', '') or tmp_user_data.get('username', '')).strip(),
        'birthday': str(tmp_user_data.get('birthday', '')).strip(),
        'gender': gender,
        'gender_index': gender_index,
        'avatar': str(tmp_user_data.get('avatar', '')).strip(),
        'avatar_url': str(tmp_user_data.get('avatar_url', '')).strip(),
    }


def shift_birth_date_years(date_tuple: tuple, years: int) -> tuple:
    if not date_tuple or len(date_tuple) < 3:
        return ()
    return (int(date_tuple[0]) + int(years or 0), int(date_tuple[1]), int(date_tuple[2]))


def format_birthday_date_text(date_tuple: tuple) -> str:
    if not date_tuple or len(date_tuple) < 3:
        return ''
    return f"{int(date_tuple[0]):04d}-{int(date_tuple[1]):02d}-{int(date_tuple[2]):02d}"


def build_allowed_birthday_range_message(min_date: tuple = (), max_date: tuple = ()) -> str:
    if min_date and max_date:
        return f'如需添加，对方生日应保持在 {format_birthday_date_text(min_date)} 至 {format_birthday_date_text(max_date)} 之间'
    if min_date:
        return f'如需添加，对方生日应不早于 {format_birthday_date_text(min_date)}'
    if max_date:
        return f'如需添加，对方生日应不晚于 {format_birthday_date_text(max_date)}'
    return ''


def build_family_age_limit_message(base_message: str, min_date: tuple = (), max_date: tuple = ()) -> str:
    range_message = build_allowed_birthday_range_message(min_date, max_date)
    if not range_message:
        return base_message
    return f'{base_message}，{range_message}'


def is_more_than_years_apart(first_birthday: tuple, second_birthday: tuple, max_years: int) -> bool:
    if not first_birthday or not second_birthday:
        return False
    max_years = max(0, int(max_years or 0))
    earlier_birthday, later_birthday = (first_birthday, second_birthday) if first_birthday <= second_birthday else (second_birthday, first_birthday)
    return shift_birth_date_years(earlier_birthday, max_years) < later_birthday


def is_at_least_years_older(older_birthday: tuple, younger_birthday: tuple, min_years: int) -> bool:
    if not older_birthday or not younger_birthday:
        return False
    return shift_birth_date_years(older_birthday, max(0, int(min_years or 0))) <= younger_birthday


def build_family_member_validation_list(source_family_data: Dict[str, Any]) -> Dict[str, list]:
    parent_uids_list = normalize_family_uid_list(source_family_data.get('parent_uids_list', []))
    child_uids_list = normalize_family_uid_list(source_family_data.get('child_uids_list', []))
    return {
        'parent_uids_list': parent_uids_list[:2],
        'child_uids_list': child_uids_list,
    }


def get_add_family_target_profile(add_user_status: str, add_user_uid: str, tmp_user_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_add_user_status = str(add_user_status or '').strip().lower()
    if safe_add_user_status == 'tmp':
        return normalize_tmp_family_user_data(tmp_user_data)
    userinfo = get_userinfo_by_uid(add_user_uid)
    return userinfo if isinstance(userinfo, dict) else {}


def validate_add_family_member_request(from_uid: str, family_type: str, from_family_type: str, relationship: str, family_id: str, add_user_status: str, add_user_uid: str, tmp_user_data: Dict[str, Any]) -> Dict[str, Any]:
    del from_family_type
    normalized_tmp_user_data = normalize_tmp_family_user_data(tmp_user_data)
    safe_add_user_status = str(add_user_status or '').strip().lower()
    if safe_add_user_status == 'tmp' and len(normalized_tmp_user_data.get('username', '')) > 8:
        return {'success': False, 'message': '临时用户名字过长', 'data': {}}
    target_profile = get_add_family_target_profile(safe_add_user_status, add_user_uid, normalized_tmp_user_data)
    if not target_profile:
        return {'success': False, 'message': '被添加成员不存在', 'data': {}}
    try:
        target_gender = int(target_profile.get('gender', target_profile.get('gender_index', 0)) or 0)
    except Exception:
        target_gender = 0
    if relationship in {'man', 'woman'}:
        if target_gender not in {1, 2}:
            return {'success': False, 'message': '被添加成员缺少有效性别信息', 'data': {}}
        expected_gender = 1 if relationship == 'man' else 2
        if target_gender != expected_gender:
            return {'success': False, 'message': '被添加成员性别与家庭身份不匹配', 'data': {}}
    target_birthday = parse_flexible_date_tuple(str(target_profile.get('birthday', '')).strip(), use_period_end=False)
    if not target_birthday:
        return {'success': False, 'message': '被添加成员缺少有效生日信息', 'data': {}}
    source_family_data = build_family_source_snapshot(from_uid, family_id, family_type)
    family_members = build_family_member_validation_list(source_family_data)
    parent_uids_list = family_members['parent_uids_list']
    child_uids_list = family_members['child_uids_list']
    spouse_uid_list = [uid for uid in parent_uids_list if uid]
    if relationship in {'man', 'woman'}:
        for spouse_uid in spouse_uid_list:
            spouse_birthday = parse_flexible_date_tuple(get_family_member_birthday(spouse_uid), use_period_end=False)
            if not spouse_birthday:
                return {'success': False, 'message': '当前家庭成员缺少有效生日信息，暂时无法添加', 'data': {}}
            if is_more_than_years_apart(target_birthday, spouse_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP):
                min_allowed_birthday = shift_birth_date_years(spouse_birthday, -ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                max_allowed_birthday = shift_birth_date_years(spouse_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                return {'success': False, 'message': build_family_age_limit_message(f'伴侣年龄差不能超过{ADD_FAMILY_SPOUSE_MAX_AGE_GAP}岁', min_allowed_birthday, max_allowed_birthday), 'data': {}}
        for child_uid in child_uids_list:
            child_birthday = parse_flexible_date_tuple(get_family_member_birthday(child_uid), use_period_end=False)
            if not child_birthday:
                return {'success': False, 'message': '当前家庭成员缺少有效生日信息，暂时无法添加', 'data': {}}
            if not is_at_least_years_older(target_birthday, child_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP):
                max_allowed_birthday = shift_birth_date_years(child_birthday, -ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP)
                return {'success': False, 'message': build_family_age_limit_message(f'父母必须比子女至少大{ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP}岁', (), max_allowed_birthday), 'data': {}}
    else:
        for parent_uid in spouse_uid_list:
            parent_birthday = parse_flexible_date_tuple(get_family_member_birthday(parent_uid), use_period_end=False)
            if not parent_birthday:
                return {'success': False, 'message': '当前家庭成员缺少有效生日信息，暂时无法添加', 'data': {}}
            if not is_at_least_years_older(parent_birthday, target_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP):
                min_allowed_birthday = shift_birth_date_years(parent_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP)
                return {'success': False, 'message': build_family_age_limit_message(f'父母必须比子女至少大{ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP}岁', min_allowed_birthday, ()), 'data': {}}
    return {'success': True, 'message': '校验通过', 'data': {'source_family_data': source_family_data, 'tmp_user_data': normalized_tmp_user_data}}


# ══════════════════════════════════════════════════════════════════════════
#  FAMILY  MESSAGE  BUILDERS
# ══════════════════════════════════════════════════════════════════════════

def build_family_source_snapshot(from_uid: str, family_id: str, family_type: str) -> Dict[str, Any]:
    safe_from_uid = str(from_uid or '').strip()
    safe_family_id = str(family_id or '').strip()
    safe_family_type = str(family_type or '').strip()
    if safe_family_id and safe_family_id != 'new_child_family':
        layer_document = get_family_layer_document(safe_family_id)
        if layer_document:
            normalized_layer = normalize_family_layer_members(layer_document)
            return {
                'child_uids_list': normalized_layer['child_uids_list'],
                'parent_uids_list': normalized_layer['parent_uids_list'],
            }
    from_gender = get_family_member_gender(safe_from_uid)
    if safe_family_type == 'parent':
        return {
            'child_uids_list': [safe_from_uid] if safe_from_uid else [],
            'parent_uids_list': ['', ''],
        }
    parent_uids_list = ['', '']
    if from_gender == 2:
        parent_uids_list[1] = safe_from_uid
    else:
        parent_uids_list[0] = safe_from_uid
    return {
        'child_uids_list': [],
        'parent_uids_list': parent_uids_list,
    }


def build_family_message_receivers(target_uid: str) -> list:
    from modules.message.service import get_user_manager_uids
    return get_user_manager_uids(target_uid)


def resolve_from_family_role(from_uid: str, family_snapshot: Dict[str, Any], family_type: str) -> str:
    safe_from_uid = str(from_uid or '').strip()
    parent_uids_list = normalize_family_uid_list(family_snapshot.get('parent_uids_list', []))
    child_uids_list = normalize_family_uid_list(family_snapshot.get('child_uids_list', []))
    if parent_uids_list[:1] and safe_from_uid == parent_uids_list[0]:
        return 'man'
    if len(parent_uids_list) >= 2 and safe_from_uid == parent_uids_list[1]:
        return 'woman'
    if safe_from_uid in child_uids_list:
        return 'child'
    if str(family_type or '').strip() == 'child':
        return 'woman' if get_family_member_gender(safe_from_uid) == 2 else 'man'
    return 'child'


def build_add_family_appellation(family_type: str, relationship: str) -> str:
    safe_family_type = str(family_type or '').strip()
    safe_relationship = str(relationship or '').strip()
    if safe_family_type == 'parent':
        if safe_relationship == 'man':
            return '父亲'
        if safe_relationship == 'woman':
            return '母亲'
        return '兄弟姐妹'
    if safe_relationship == 'man':
        return '丈夫'
    if safe_relationship == 'woman':
        return '妻子'
    return '子女'


def build_family_approval_groups_for_add(payload_data: Dict[str, Any]) -> list:
    family_snapshot = payload_data.get('source_family_data', {}) if isinstance(payload_data.get('source_family_data'), dict) else {}
    parent_uids_list = normalize_family_uid_list(family_snapshot.get('parent_uids_list', []))
    father_uid = parent_uids_list[0] if parent_uids_list else ''
    mother_uid = parent_uids_list[1] if len(parent_uids_list) >= 2 else ''
    approval_groups = []
    if father_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(father_uid),
            'group_name': '家庭父角色管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    if mother_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(mother_uid),
            'group_name': '家庭母角色管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    add_user_status = str(payload_data.get('add_user_status', '')).strip().lower()
    add_user_uid = str(payload_data.get('add_user_uid', '') or payload_data.get('target_uid', '')).strip()
    if add_user_status == 'created' and add_user_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(add_user_uid),
            'group_name': '被邀请人管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    if approval_groups:
        return approval_groups
    receiver_uids = build_family_message_receivers(str(payload_data.get('from_uid', '')).strip())
    return [{
        'approval_mode': 'any_one',
        'approver_uids': receiver_uids,
        'group_name': '添加家庭成员审批',
        'approver_decisions': [],
        'approver_status': 'pending',
    }]


def build_family_approval_groups_for_delete(payload_data: Dict[str, Any]) -> list:
    family_snapshot = payload_data.get('source_family_data', {}) if isinstance(payload_data.get('source_family_data'), dict) else {}
    parent_uids_list = normalize_family_uid_list(family_snapshot.get('parent_uids_list', []))
    father_uid = parent_uids_list[0] if parent_uids_list else ''
    mother_uid = parent_uids_list[1] if len(parent_uids_list) >= 2 else ''
    approval_groups = []
    if father_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(father_uid),
            'group_name': '家庭父角色管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    if mother_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(mother_uid),
            'group_name': '家庭母角色管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    delete_uid = str(payload_data.get('del_user_uid', '') or payload_data.get('delete_uid', '') or payload_data.get('target_uid', '')).strip()
    if delete_uid:
        approval_groups.append({
            'approval_mode': 'any_one',
            'approver_uids': build_family_message_receivers(delete_uid),
            'group_name': '被删除成员管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    if approval_groups:
        return approval_groups
    receiver_uids = build_family_message_receivers(str(payload_data.get('from_uid', '')).strip())
    return [{
        'approval_mode': 'any_one',
        'approver_uids': receiver_uids,
        'group_name': '删除家庭成员审批',
        'approver_decisions': [],
        'approver_status': 'pending',
    }]


def build_add_family_member_message(sender_uid: str, payload_data: Dict[str, Any]) -> Dict[str, Any]:
    now_text = format_time_text()
    target_uid = str(payload_data.get('target_uid', '')).strip()
    approval_groups = build_family_approval_groups_for_add(payload_data)
    receiver_uids = []
    for group_item in approval_groups:
        receiver_uids.extend(normalize_family_uid_list(group_item.get('approver_uids', [])))
    receiver_uids = list(dict.fromkeys(receiver_uids))
    tmp_user_data = payload_data.get('tmp_user_data', {}) if isinstance(payload_data.get('tmp_user_data'), dict) else {}
    target_key = str(payload_data.get('add_user_uid', '')).strip() or f"{str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip()}_{str(tmp_user_data.get('birthday', '')).strip()}_{str(tmp_user_data.get('gender', tmp_user_data.get('gender_index', ''))).strip()}"
    biz_key = f"add_family_member:{str(payload_data.get('family_id', '')).strip()}:{str(payload_data.get('from_uid', '')).strip()}:{target_key}"
    return {
        'message_id': generate_message_id(),
        'sender_uid': str(sender_uid or '').strip(),
        'carete_at': now_text,
        'recv_uids': receiver_uids,
        'read_uids': [],
        'approval_groups': approval_groups,
        'biz_key': biz_key,
        'message_type': 'add_family_member',
        'message_status': 'approval',
        'executed_status': False,
        'executed_at': '',
        'payload': payload_data,
    }


def build_delete_family_member_message(sender_uid: str, payload_data: Dict[str, Any]) -> Dict[str, Any]:
    now_text = format_time_text()
    target_uid = str(payload_data.get('delete_uid', '')).strip()
    approval_groups = build_family_approval_groups_for_delete(payload_data)
    receiver_uids = []
    for group_item in approval_groups:
        receiver_uids.extend(normalize_family_uid_list(group_item.get('approver_uids', [])))
    receiver_uids = list(dict.fromkeys(receiver_uids))
    biz_key = f"del_family_member:{str(payload_data.get('family_id', '')).strip()}:{str(payload_data.get('from_uid', '')).strip()}:{target_uid}"
    return {
        'message_id': generate_message_id(),
        'sender_uid': str(sender_uid or '').strip(),
        'carete_at': now_text,
        'recv_uids': receiver_uids,
        'read_uids': [],
        'approval_groups': approval_groups,
        'biz_key': biz_key,
        'message_type': 'del_family_member',
        'message_status': 'approval',
        'executed_status': False,
        'executed_at': '',
        'payload': payload_data,
    }


def build_family_message_frontend_action(target_uid: str, direction: str) -> Dict[str, Any]:
    safe_uid = str(target_uid or '').strip()
    safe_direction = str(direction or '').strip()
    if not safe_uid or safe_direction not in {'parent', 'child'}:
        return {}
    return {
        'type': 'refresh_family_card',
        'uid': safe_uid,
        'direction': safe_direction,
    }


# ══════════════════════════════════════════════════════════════════════════
#  FAMILY  ACTION  APPLICATORS
# ══════════════════════════════════════════════════════════════════════════

def build_parent_family_unique_violation_message(target_uid: str, parent_layer_ids: List[str]) -> str:
    safe_target = str(target_uid or '').strip()
    if not parent_layer_ids:
        return '当前成员已绑定父家庭'
    preview_layer_id = str(parent_layer_ids[0]).strip()
    layer_document = get_family_layer_document(preview_layer_id)
    layer_desc = ''
    if layer_document:
        normalized_layer = normalize_family_layer_members(layer_document)
        parent_slots = [str(item or '').strip() for item in (normalized_layer.get('parent_uids_list') or [])]
        children = [str(item or '').strip() for item in (normalized_layer.get('child_uids_list') or []) if str(item or '').strip()]
        other_children = [item for item in children if item and item != safe_target]
        father_name = ''
        mother_name = ''
        if parent_slots[:1] and parent_slots[0]:
            father_profile = get_userinfo_by_uid(parent_slots[0]) or {}
            father_name = str(father_profile.get('nickname', '') or father_profile.get('username', '')).strip() or parent_slots[0]
        if len(parent_slots) >= 2 and parent_slots[1]:
            mother_profile = get_userinfo_by_uid(parent_slots[1]) or {}
            mother_name = str(mother_profile.get('nickname', '') or mother_profile.get('username', '')).strip() or parent_slots[1]
        parts = []
        if father_name:
            parts.append(f'父亲：{father_name}')
        if mother_name:
            parts.append(f'母亲：{mother_name}')
        if other_children:
            parts.append(f'兄弟姐妹 {len(other_children)} 人')
        if parts:
            layer_desc = '（' + '；'.join(parts) + '）'
    return (
        '你目前不能同意此消息，因为当前成员已存在父家庭' + layer_desc + '。'
        '请先让管理员从原父家庭中移除该成员，或先同意删除当前父家庭中的其他成员，再重新执行此操作。'
    )


def apply_add_family_member_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    if not approved:
        return {'success': True, 'message': '添加家庭成员申请已拒绝'}
    payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
    sender_uid = str(message_document.get('sender_uid', '')).strip()
    from_uid = str(payload.get('from_uid', '')).strip()
    family_id = str(payload.get('family_id', '')).strip()
    family_type = str(payload.get('family_type', '')).strip()
    from_family_type = str(payload.get('from_family_type', '') or family_type).strip()
    is_new_family = bool(payload.get('is_new_family', False))
    relationship = str(payload.get('relationship', '') or payload.get('add_role', '')).strip()
    add_user_uid = str(payload.get('add_user_uid', '') or payload.get('target_uid', '')).strip()
    add_user_status = str(payload.get('add_user_status', '')).strip().lower()
    tmp_user_data = payload.get('tmp_user_data', {}) if isinstance(payload.get('tmp_user_data'), dict) else {}
    if not from_uid or from_family_type not in {'parent', 'child'} or relationship not in {'man', 'woman', 'child'}:
        return {'success': False, 'message': '添加家庭成员消息 payload 不完整', 'data': {}}
    if add_user_status == 'tmp' or (tmp_user_data and not add_user_uid):
        create_result = create_tmp_family_user(sender_uid or from_uid, tmp_user_data)
        if not create_result['success']:
            return create_result
        add_user_uid = str(create_result['data'].get('uid', '')).strip()
    if not add_user_uid:
        return {'success': False, 'message': '缺少被添加成员 uid', 'data': {}}
    # 父家庭唯一性校验：若被添加人将以 child 角色登记到父家庭索引（parent_layer_ids），
    # 需先确认其目前没有绑定任何父家庭，除非其原父家庭除了本人之外已无其他成员
    # （说明：临时用户刚创建，不会有绑定的父家庭，因此不会误拦）
    if relationship == 'child':
        existing_collation = get_family_uid_collation_document(add_user_uid)
        if existing_collation:
            existing_parent_layer_ids = [str(item or '').strip() for item in (existing_collation.get('parent_layer_ids') or []) if str(item or '').strip()]
            if existing_parent_layer_ids:
                # 如果原目标家庭和已有父家庭是同一个 layer，说明是重复添加/回补，不阻拦
                target_layer_id = ''
                if not is_new_family and family_id and family_id != 'new_child_family':
                    target_layer_id = family_id
                if target_layer_id and target_layer_id in existing_parent_layer_ids:
                    pass
                else:
                    # 检查"原父家庭除了被添加人之外是否已无其他成员"
                    only_target_left = True
                    for old_layer_id in existing_parent_layer_ids:
                        old_layer = get_family_layer_document(old_layer_id)
                        if not old_layer:
                            continue
                        normalized_old_layer = normalize_family_layer_members(old_layer)
                        other_member_count = 0
                        parent_slots = [str(item or '').strip() for item in (normalized_old_layer.get('parent_uids_list') or [])]
                        for slot_uid in parent_slots:
                            if slot_uid and slot_uid != add_user_uid:
                                other_member_count += 1
                        child_list = [str(item or '').strip() for item in (normalized_old_layer.get('child_uids_list') or [])]
                        for child_uid in child_list:
                            if child_uid and child_uid != add_user_uid:
                                other_member_count += 1
                        if other_member_count > 0:
                            only_target_left = False
                            break
                    if not only_target_left:
                        return {
                            'success': False,
                            'message': build_parent_family_unique_violation_message(add_user_uid, existing_parent_layer_ids),
                            'data': {
                                'block_reason': 'parent_family_not_unique',
                                'existing_parent_layer_ids': existing_parent_layer_ids,
                                'add_user_uid': add_user_uid,
                            }
                        }
    from_user_role_type = 'child' if from_family_type == 'parent' else 'parent'
    new_member_role_type = 'child' if relationship == 'child' else 'parent'
    if is_new_family or family_id == 'new_child_family' or not family_id:
        family_id = generate_family_layer_id()
        parent_uids_list = ['', '']
        child_uids_list = []
        if from_family_type == 'parent':
            child_uids_list = [from_uid] if from_uid else []
        else:
            from_gender = get_family_member_gender(from_uid)
            if from_gender == 2:
                parent_uids_list[1] = from_uid
            else:
                parent_uids_list[0] = from_uid
        layer_document = {
            'layer_id': family_id,
            'parent_uids_list': parent_uids_list,
            'child_uids_list': child_uids_list,
        }
    else:
        from_uid_collation = ensure_family_uid_collation_document(from_uid)
        if not from_uid_collation:
            return {'success': False, 'message': '发起人的族谱索引不存在', 'data': {}}
        allowed_family_ids = normalize_family_uid_list(from_uid_collation.get('parent_layer_ids' if from_family_type == 'parent' else 'child_layer_ids', []))
        if family_id not in allowed_family_ids:
            return {'success': False, 'message': '目标家庭不属于发起人的对应家庭层', 'data': {}}
        layer_document = get_family_layer_document(family_id)
        if not layer_document:
            return {'success': False, 'message': '目标家庭不存在', 'data': {}}
    add_result = add_user_to_family_layer(layer_document, add_user_uid, relationship)
    if not add_result['success']:
        return add_result
    normalized_layer = add_result['data']
    if not save_family_layer_document(normalized_layer)['success']:
        return {'success': False, 'message': '写入家庭层失败', 'data': {}}
    if not update_family_uid_layer_membership(add_user_uid, family_id, new_member_role_type, 'add')['success']:
        return {'success': False, 'message': '更新被添加成员族谱索引失败', 'data': {}}
    if is_new_family or family_id == 'new_child_family' or not str(payload.get('family_id', '')).strip():
        if not update_family_uid_layer_membership(from_uid, family_id, from_user_role_type, 'add')['success']:
            return {'success': False, 'message': '更新发起人成员族谱索引失败', 'data': {}}
    return {'success': True, 'message': '添加家庭成员处理成功', 'data': {
        'family_id': family_id,
        'add_user_uid': add_user_uid,
        'frontend_action': build_family_message_frontend_action(from_uid, from_family_type),
    }}


def apply_delete_family_member_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    if not approved:
        return {'success': True, 'message': '删除家庭成员申请已拒绝'}
    payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
    from_uid = str(payload.get('from_uid', '')).strip()
    family_id = str(payload.get('family_id', '')).strip()
    delete_uid = str(payload.get('del_user_uid', '') or payload.get('delete_uid', '')).strip()
    if not from_uid or not family_id or not delete_uid:
        return {'success': False, 'message': '删除家庭成员消息 payload 不完整', 'data': {}}
    layer_document = get_family_layer_document(family_id)
    if not layer_document:
        return {'success': False, 'message': '目标家庭不存在', 'data': {}}
    remove_result = remove_user_from_family_layer(layer_document, delete_uid)
    if not remove_result['success']:
        return remove_result
    normalized_layer = remove_result['data']
    update_family_uid_layer_membership(delete_uid, family_id, 'parent', 'remove')
    update_family_uid_layer_membership(delete_uid, family_id, 'child', 'remove')
    remaining_uid_list = [uid for uid in normalized_layer['parent_uids_list'] + normalized_layer['child_uids_list'] if uid]
    if remaining_uid_list == [from_uid]:
        db_operator.delete_one('family_layer', {'layer_id': family_id})
        update_family_uid_layer_membership(from_uid, family_id, 'parent', 'remove')
        update_family_uid_layer_membership(from_uid, family_id, 'child', 'remove')
        return {'success': True, 'message': '删除家庭成员处理成功', 'data': {
            'family_id': family_id,
            'deleted_layer': True,
            'frontend_action': build_family_message_frontend_action(from_uid, str(payload.get('family_type', '')).strip()),
        }}
    if not save_family_layer_document(normalized_layer)['success']:
        return {'success': False, 'message': '更新家庭层失败', 'data': {}}
    return {'success': True, 'message': '删除家庭成员处理成功', 'data': {
        'family_id': family_id,
        'deleted_layer': False,
        'frontend_action': build_family_message_frontend_action(from_uid, str(payload.get('family_type', '')).strip()),
    }}


# ══════════════════════════════════════════════════════════════════════════
#  UID  REPLACEMENT  HELPERS
# ══════════════════════════════════════════════════════════════════════════

def replace_uid_in_unique_list(value_list: Any, old_uid: str, new_uid: str) -> List[str]:
    safe_old_uid = str(old_uid or '').strip()
    safe_new_uid = str(new_uid or '').strip()
    result = []
    for item in (value_list or []):
        safe_item = str(item or '').strip()
        if not safe_item:
            continue
        if safe_old_uid and safe_item == safe_old_uid:
            safe_item = safe_new_uid
        if safe_item and safe_item not in result:
            result.append(safe_item)
    return result


def replace_uid_in_family_layer_document(layer_document: Dict[str, Any], old_uid: str, new_uid: str) -> Dict[str, Any]:
    normalized_layer = normalize_family_layer_members(layer_document)
    parent_uids_list = normalize_parent_uid_slots(normalized_layer.get('parent_uids_list', []))
    child_uids_list = replace_uid_in_unique_list(normalized_layer.get('child_uids_list', []), old_uid, new_uid)
    for index in range(2):
        if str(parent_uids_list[index] if index < len(parent_uids_list) else '').strip() == str(old_uid or '').strip():
            parent_uids_list[index] = str(new_uid or '').strip()
    return {
        'layer_id': str(normalized_layer.get('layer_id', '')).strip(),
        'parent_uids_list': parent_uids_list,
        'child_uids_list': child_uids_list,
    }


# ══════════════════════════════════════════════════════════════════════════
#  称谓定位（通过称谓在家族层中递归查找亲属）
#  依赖 family_uid_collation_layer（用户索引）与 family_layer（家庭层）
#  最多递归两层（例如 爷爷 = 爸爸的爸爸、二姑 = 爸爸的第二个姐妹）
# ══════════════════════════════════════════════════════════════════════════

def _dedupe_uid_list(uid_list: Any) -> list:
    result = []
    for item in (uid_list or []):
        safe_item = str(item or '').strip()
        if safe_item and safe_item not in result:
            result.append(safe_item)
    return result


def get_family_parent_uids(target_uid: str) -> tuple:
    """返回某用户的 (父亲uid, 母亲uid)，缺失则为空串。"""
    document = get_family_uid_collation_document(target_uid)
    parent_layer_ids = normalize_family_uid_list(document.get('parent_layer_ids', []))
    for layer_id in parent_layer_ids:
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            continue
        members = normalize_family_layer_members(layer_document)
        parents = members.get('parent_uids_list') or ['', '']
        if parents[0] or parents[1]:
            return parents[0], parents[1]
    return '', ''


def get_family_spouse_uids(target_uid: str) -> list:
    """返回某用户的配偶 uid 列表（作为父母的子家庭中的另一方）。"""
    document = get_family_uid_collation_document(target_uid)
    child_layer_ids = normalize_family_uid_list(document.get('child_layer_ids', []))
    safe_uid = str(target_uid or '').strip()
    spouses = []
    for layer_id in child_layer_ids:
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            continue
        members = normalize_family_layer_members(layer_document)
        for parent_uid in (members.get('parent_uids_list') or []):
            safe_parent = str(parent_uid or '').strip()
            if safe_parent and safe_parent != safe_uid:
                spouses.append(safe_parent)
    return _dedupe_uid_list(spouses)


def get_family_child_uids(target_uid: str) -> list:
    """返回某用户的子女 uid 列表。"""
    document = get_family_uid_collation_document(target_uid)
    child_layer_ids = normalize_family_uid_list(document.get('child_layer_ids', []))
    children = []
    for layer_id in child_layer_ids:
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            continue
        members = normalize_family_layer_members(layer_document)
        children.extend(members.get('child_uids_list') or [])
    return _dedupe_uid_list(children)


def get_family_sibling_uids(target_uid: str) -> list:
    """返回与某用户同父同母的兄弟姐妹 uid 列表（不含自己）。"""
    document = get_family_uid_collation_document(target_uid)
    parent_layer_ids = normalize_family_uid_list(document.get('parent_layer_ids', []))
    safe_uid = str(target_uid or '').strip()
    siblings = []
    for layer_id in parent_layer_ids:
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            continue
        members = normalize_family_layer_members(layer_document)
        for child_uid in (members.get('child_uids_list') or []):
            safe_child = str(child_uid or '').strip()
            if safe_child and safe_child != safe_uid:
                siblings.append(safe_child)
    return _dedupe_uid_list(siblings)


def get_family_relations_summary(target_uid: str) -> Dict[str, Any]:
    """汇总某用户的直系亲属信息（父母、配偶、子女、兄弟姐妹），供 AI 回答家庭关系问题。"""
    target_uid = str(target_uid or '').strip()

    def _brief(uid_value: Any) -> Optional[Dict[str, Any]]:
        safe_uid = str(uid_value or '').strip()
        if not safe_uid:
            return None
        userinfo = get_userinfo_by_uid(safe_uid) or {}
        gender = get_family_member_gender(safe_uid)
        return {
            'uid': safe_uid,
            'nickname': str(userinfo.get('nickname', '')).strip(),
            'birthday': str(userinfo.get('birthday', '')).strip(),
            'gender': gender,
            'genderText': '男' if gender == 1 else ('女' if gender == 2 else ''),
        }

    father_uid, mother_uid = get_family_parent_uids(target_uid)
    children = [b for b in (_brief(u) for u in get_family_child_uids(target_uid)) if b]
    siblings = [b for b in (_brief(u) for u in get_family_sibling_uids(target_uid)) if b]
    spouses = [b for b in (_brief(u) for u in get_family_spouse_uids(target_uid)) if b]

    children.sort(key=lambda x: x.get('birthday') or '9999-12-31')
    siblings.sort(key=lambda x: x.get('birthday') or '9999-12-31')

    return {
        'target': _brief(target_uid) or {'uid': target_uid, 'nickname': '', 'birthday': '', 'gender': 0, 'genderText': ''},
        'father': _brief(father_uid),
        'mother': _brief(mother_uid),
        'spouses': spouses,
        'children': children,
        'siblings': siblings,
        'counts': {
            'children': len(children),
            'siblings': len(siblings),
            'spouses': len(spouses),
        },
    }


def _filter_uid_list_by_gender(uid_list: list, gender: int) -> list:
    result = []
    for item in uid_list:
        if get_family_member_gender(item) == gender:
            result.append(item)
    return result


def _sort_uid_list_by_birthday_ascending(uid_list: list) -> list:
    def _key(item_uid):
        birthday = get_family_member_birthday(item_uid)
        return birthday or '9999-12-31'
    return sorted(uid_list, key=_key)


# 排行前缀映射：大=1，二=2，……，小/老/幺=最小
_RANK_PREFIX_MAP = {
    '大': 1, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
    '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
    '小': 'youngest', '老': 'youngest', '幺': 'youngest', '末': 'youngest',
}

# 亲属称谓 -> 规范化类型（不含排行前缀）
_APPellation_ALIASES = {
    'father': ['爸爸', '爸', '父亲', '爹', '老爸', '阿爸'],
    'mother': ['妈妈', '妈', '母亲', '娘', '老妈', '阿妈'],
    'spouse': ['老公', '老婆', '丈夫', '妻子', '对象', '伴侣', '爱人'],
    'son': ['儿子', '仔', '小子'],
    'daughter': ['女儿', '闺女', '丫头'],
    'brother': ['哥哥', '哥', '弟弟', '弟', '兄弟'],
    'sister': ['姐姐', '姐', '妹妹', '妹', '姐妹'],
    'grandfather_paternal': ['爷爷', '祖父'],
    'grandmother_paternal': ['奶奶', '祖母'],
    'grandfather_maternal': ['外公', '外祖父', '姥爷'],
    'grandmother_maternal': ['外婆', '外祖母', '姥姥'],
    'uncle_paternal': ['伯父', '伯伯', '伯', '叔叔', '叔', '叔父', '大爷'],
    'aunt_paternal': ['姑姑', '姑', '姑妈'],
    'uncle_maternal': ['舅舅', '舅'],
    'aunt_maternal': ['姨妈', '姨', '小姨', '阿姨'],
}


def parse_appellation_text(appellation: str) -> Dict[str, Any]:
    """把用户输入的称谓解析为 {term, rank}，rank 为 None / int / 'youngest'。"""
    text = str(appellation or '').strip()
    if not text:
        return {}
    term = ''
    rank = None

    # 先尝试剥离排行前缀（如"二姑"中的"二"）
    if text and text[0] in _RANK_PREFIX_MAP:
        rank = _RANK_PREFIX_MAP[text[0]]
        base = text[1:]
        for candidate_name, aliases in _APPellation_ALIASES.items():
            if base in aliases:
                term = candidate_name
                break
        if not term:
            rank = None

    # 未剥离前缀或未命中时，直接全量匹配未去前缀的原文
    if not term:
        for candidate_name, aliases in _APPellation_ALIASES.items():
            if text in aliases:
                term = candidate_name
                rank = None
                break

    if not term:
        return {}
    return {'term': term, 'rank': rank}


def _apply_rank_to_uid_list(uid_list: list, rank: Any) -> list:
    uid_list = _dedupe_uid_list(uid_list)
    if not uid_list:
        return []
    sorted_list = _sort_uid_list_by_birthday_ascending(uid_list)
    if rank is None:
        return sorted_list
    if rank == 'youngest':
        return [sorted_list[-1]]
    idx = int(rank) - 1
    if idx < 0 or idx >= len(sorted_list):
        return sorted_list
    return [sorted_list[idx]]


def _resolve_parent_of_parent(target_uid: str, parent_term: str, gender: int) -> list:
    """祖辈定位：target -> 父/母 -> 父/母。gender: 1=父(男)，2=母(女)。"""
    if parent_term == 'father':
        father_uid, _ = get_family_parent_uids(target_uid)
        parent_uid = father_uid
    else:
        _, parent_uid = get_family_parent_uids(target_uid)
    if not parent_uid:
        return []
    gp_father, gp_mother = get_family_parent_uids(parent_uid)
    if gender == 1:
        return [gp_father] if gp_father else []
    return [gp_mother] if gp_mother else []


def _resolve_parent_siblings(target_uid: str, parent_term: str, sibling_gender: int, rank: Any) -> list:
    """父/母的兄弟姐妹定位（伯/叔/姑/舅/姨），支持排行。"""
    if parent_term == 'father':
        father_uid, _ = get_family_parent_uids(target_uid)
        parent_uid = father_uid
    else:
        _, parent_uid = get_family_parent_uids(target_uid)
    if not parent_uid:
        return []
    siblings = get_family_sibling_uids(parent_uid)
    filtered = _filter_uid_list_by_gender(siblings, sibling_gender)
    return _apply_rank_to_uid_list(filtered, rank)


def _grandfather_candidates(target_uid: str) -> list:
    """祖父辈歧义候选："爷爷"在不同地区既可能指爸爸的爸爸（祖父），也可能指妈妈的爸爸（外公）。
    返回 [{uid, relation}]，供前端展示关系说明。"""
    father_uid, mother_uid = get_family_parent_uids(target_uid)
    result = []
    if father_uid:
        gf, _ = get_family_parent_uids(father_uid)
        if gf:
            result.append({'uid': gf, 'relation': '爸爸的爸爸'})
    if mother_uid:
        mgf, _ = get_family_parent_uids(mother_uid)
        if mgf:
            result.append({'uid': mgf, 'relation': '妈妈的爸爸'})
    return result


def resolve_appellation_term_to_uid_list(target_uid: str, term: str, rank: Any = None) -> list:
    """根据标准称谓类型 term 与可选排行 rank，递归定位亲属 uid 列表。

    term 取值见 _APPellation_ALIASES 的 key；rank 为 None / int / 'youngest'。
    供 AI 解析出的关系链候选直接调用（如 term='aunt_maternal', rank=3 表示"妈妈的第三个姐妹"）。
    """
    target_uid = str(target_uid or '').strip()
    term = str(term or '').strip()
    if not term or not target_uid:
        return []

    if term == 'father':
        father_uid, _ = get_family_parent_uids(target_uid)
        return [father_uid] if father_uid else []
    if term == 'mother':
        _, mother_uid = get_family_parent_uids(target_uid)
        return [mother_uid] if mother_uid else []
    if term == 'spouse':
        return get_family_spouse_uids(target_uid)
    if term == 'son':
        return _apply_rank_to_uid_list(_filter_uid_list_by_gender(get_family_child_uids(target_uid), 1), rank)
    if term == 'daughter':
        return _apply_rank_to_uid_list(_filter_uid_list_by_gender(get_family_child_uids(target_uid), 2), rank)
    if term == 'brother':
        return _apply_rank_to_uid_list(_filter_uid_list_by_gender(get_family_sibling_uids(target_uid), 1), rank)
    if term == 'sister':
        return _apply_rank_to_uid_list(_filter_uid_list_by_gender(get_family_sibling_uids(target_uid), 2), rank)
    if term == 'grandfather_paternal':
        return _dedupe_uid_list([c['uid'] for c in _grandfather_candidates(target_uid)])
    if term == 'grandmother_paternal':
        return _resolve_parent_of_parent(target_uid, 'father', 2)
    if term == 'grandfather_maternal':
        return _resolve_parent_of_parent(target_uid, 'mother', 1)
    if term == 'grandmother_maternal':
        return _resolve_parent_of_parent(target_uid, 'mother', 2)
    if term == 'uncle_paternal':
        return _resolve_parent_siblings(target_uid, 'father', 1, rank)
    if term == 'aunt_paternal':
        return _resolve_parent_siblings(target_uid, 'father', 2, rank)
    if term == 'uncle_maternal':
        return _resolve_parent_siblings(target_uid, 'mother', 1, rank)
    if term == 'aunt_maternal':
        return _resolve_parent_siblings(target_uid, 'mother', 2, rank)
    return []


def resolve_appellation_to_uid_list(target_uid: str, appellation: str) -> list:
    """通过称谓在家族层中递归定位亲属 uid 列表（最多两层）。

    返回候选 uid 列表（去重、按生日升序），可能为空；歧义称谓会返回多个候选。
    """
    parsed = parse_appellation_text(appellation)
    if not parsed:
        return []
    return resolve_appellation_term_to_uid_list(target_uid, parsed['term'], parsed['rank'])


def resolve_appellation_candidates_with_relation(target_uid: str, appellation: str) -> list:
    """返回带关系描述的候选 [{uid, relation}]，便于前端在歧义时展示"爸爸的爸爸/妈妈的爸爸"等。
    仅对存在父系/母系歧义的祖辈称谓补充 relation，其余称谓 relation 为空。"""
    parsed = parse_appellation_text(appellation)
    if not parsed:
        return []
    term = parsed['term']
    target_uid = str(target_uid or '').strip()

    if term == 'grandfather_paternal':
        return _grandfather_candidates(target_uid)

    uid_list = resolve_appellation_to_uid_list(target_uid, appellation)
    return [{'uid': u, 'relation': ''} for u in uid_list]
