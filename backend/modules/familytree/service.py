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
from pymongo.errors import DuplicateKeyError

from config import *
from shared.response import build_api_response
from shared.time_utils import now_ts, now_ms, format_time_text, format_ymdhms_for_id, parse_time_text_to_ts, parse_request_int_field, parse_request_number_field, parse_flexible_date_tuple, build_future_time_text
from shared.uid_utils import generate_uid, generate_tmp_user_uid, generate_upload_file_id, generate_career_event_id, generate_family_layer_id, generate_message_id, generate_time_capsule_id, generate_time_capsule_receiver_record_id, generate_storage_quota_pay_order_no, generate_storage_quota_pay_log_id, generate_engraving_image_id, generate_engraving_report_id, is_tmp_user_uid, is_normal_user_uid, is_valid_user_uid, ensure_existing_user_uid
from shared.user_lookup import get_user_profile, get_tmp_user_profile, get_userinfo_by_uid, get_userinfos_by_uids, get_userinfo_by_phone, get_user_auth_by_field, get_user_auth_by_uid, update_user_login_time, format_userinfo_manage_data, can_manage_target_user, ensure_existing_user_uid
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed, build_experience_user_forbidden_response
from shared.file_lifecycle import get_or_init_user_storage_quota, update_upload_file_lifecycle, update_upload_file_audit_fields, batch_set_upload_files_usage_status, cleanup_upload_files_and_release_quota, resolve_upload_file_usage_status, resolve_upload_file_audit_status, build_upload_file_status, build_upload_file_status_query, get_upload_file_by_id
from shared.media_utils import normalize_media_type
from shared.audit_trigger import audit_text_fields_before_save
from utils.mongodb_utils import db_operator
from utils.jwt_utils import generate_jwt_token, verify_jwt_token
from utils.logging_utils import get_logger, get_rotating_file_logger, log_info, log_warning, log_error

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
    Path(__file__).resolve().parent.parent.parent / 'shared' / 'calculate_appellation.py',
    Path(__file__).resolve().parent.parent.parent / 'utils' / 'calculate_appellation.py',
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
		'privacy_setting': {
			'show_career': True,
			'member_show_career': True,
			'member_show_userinfo': True,
			'visible_level': 99,
			'share_id': '',
			'share_title': '',
			'default_career': True,
		},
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
    # 族谱中无访客概念，仅有族谱成员维度；兼容旧数据：仅有 show_career 时同步到 member_show_career
    legacy_show_career = bool(safe_privacy_setting.get('show_career', True))
    member_show_career = bool(safe_privacy_setting.get('member_show_career', legacy_show_career))
    member_show_userinfo = bool(safe_privacy_setting.get('member_show_userinfo', True))
    show_career = member_show_career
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
        'member_show_career': member_show_career,
        'member_show_userinfo': member_show_userinfo,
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

    依据 family_uid_collation_layer 中 privacy_setting 决定（族谱中无访客概念，仅 member_show_career 一个维度）：
    返回 {'mode': 'manage'|'full'|'shared'|'denied', 'share_id': str, 'message': str}
    - manage：本人或管理者，可直接查看全部
    - full  ：非管理者，member_show_career=true 且 default_career=true，查看全部非隐私生涯
    - shared：非管理者，member_show_career=true 且 default_career=false，依据 share_id 查看指定分享
    - denied：无访问权限
    """
    safe_current = str(current_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    if not safe_target:
        return {'mode': 'denied', 'share_id': '', 'message': '缺少目标用户'}
    if safe_current == safe_target or can_manage_target_user(safe_current, safe_target):
        return {'mode': 'manage', 'share_id': '', 'message': ''}
    privacy = get_family_privacy_setting(safe_target)
    if not bool(privacy.get('member_show_career')):
        return {'mode': 'denied', 'share_id': '', 'message': '该用户隐私设置不允许查看相关内容'}
    if privacy.get('default_career'):
        return {'mode': 'full', 'share_id': '', 'message': ''}
    share_id = str(privacy.get('share_id', '') or '').strip()
    if share_id:
        return {'mode': 'shared', 'share_id': share_id, 'message': ''}
    return {'mode': 'denied', 'share_id': '', 'message': '对方未配置可查看的生涯'}


def resolve_family_userinfo_access(current_uid: str, target_uid: str) -> Dict[str, Any]:
    """
    判断 current_uid 是否可在族谱中查看 target_uid 的个人信息（用于「查看此人信息」）。
    返回 {'allowed': bool, 'message': str}（族谱中无访客概念，仅 member_show_userinfo 一个维度）
    - 本人或管理者：始终允许
    - 其余成员：member_show_userinfo
    """
    safe_current = str(current_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    if not safe_target:
        return {'allowed': False, 'message': '缺少目标用户'}
    if safe_current == safe_target or can_manage_target_user(safe_current, safe_target):
        return {'allowed': True, 'message': ''}
    privacy = get_family_privacy_setting(safe_target)
    allowed = bool(privacy.get('member_show_userinfo'))
    return {'allowed': allowed, 'message': '' if allowed else '该用户隐私设置不允许查看相关内容'}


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


_FAMILY_SIBLING_RELATIONS = ('bigbrother', 'smallbrother', 'bigsister', 'smallsister')


def get_family_member_birthday(uid: str, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> str:
    safe_uid = str(uid or '').strip()
    if userinfo_map is not None:
        return str((userinfo_map.get(safe_uid) or {}).get('birthday', '')).strip()
    userinfo = get_userinfo_by_uid(safe_uid)
    return str(userinfo.get('birthday', '')).strip() if isinstance(userinfo, dict) else ''


def get_family_member_gender(uid: str, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> int:
    safe_uid = str(uid or '').strip()
    if userinfo_map is not None:
        userinfo = userinfo_map.get(safe_uid) or {}
    else:
        userinfo = get_userinfo_by_uid(safe_uid)
    try:
        return int(userinfo.get('gender', userinfo.get('gender_index', 0)) or 0) if isinstance(userinfo, dict) else 0
    except Exception:
        return 0


def get_sibling_relation_key(select_uid: str, sibling_uid: str, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> str:
    select_birthday = get_family_member_birthday(select_uid, userinfo_map)
    sibling_birthday = get_family_member_birthday(sibling_uid, userinfo_map)
    sibling_gender = get_family_member_gender(sibling_uid, userinfo_map)
    is_older = False
    if select_birthday and sibling_birthday:
        select_date = parse_flexible_date_tuple(select_birthday)
        sibling_date = parse_flexible_date_tuple(sibling_birthday)
        if select_date and sibling_date:
            is_older = sibling_date < select_date
        else:
            is_older = sibling_birthday < select_birthday
    if sibling_gender == 2:
        return 'bigsister' if is_older else 'smallsister'
    return 'bigbrother' if is_older else 'smallbrother'


def _build_birthday_sort_key(birthday_value: Any) -> tuple:
    text = str(birthday_value or '').strip()
    for ch in ('年', '月', '日'):
        text = text.replace(ch, '-')
    return parse_flexible_date_tuple(text) or (9999, 99, 99)


def build_sibling_rank_map(child_uids: Any, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, int]:
    """按生日生成同一家庭层子女的排行（1 起），用于 大姨/三姨/三姨父 等排行称谓

    排行按性别分组排序：姐妹按姐妹、兄弟按兄弟，避免舅舅/叔叔影响姨/姑的排行。
    """
    safe_uids = [str(uid or '').strip() for uid in (child_uids or []) if str(uid or '').strip()]
    if not safe_uids:
        return {}
    entries = []
    for index, uid in enumerate(safe_uids):
        entries.append((_build_birthday_sort_key(get_family_member_birthday(uid, userinfo_map)), index, uid))
    entries.sort()
    rank_map: Dict[str, int] = {}
    gender_counter: Dict[int, int] = {}
    for _, _, uid in entries:
        gender = get_family_member_gender(uid, userinfo_map)
        bucket = gender if gender in (1, 2) else 0
        gender_counter[bucket] = gender_counter.get(bucket, 0) + 1
        rank_map[uid] = gender_counter[bucket]
    return rank_map


def normalize_relation_ranks(relation_ranks: Any, chain_length: int) -> list:
    result = []
    for item in (relation_ranks or [])[:max(int(chain_length or 0), 0)]:
        try:
            result.append(int(item or 0))
        except (TypeError, ValueError):
            result.append(0)
    result.extend([0] * max(int(chain_length or 0) - len(result), 0))
    return result


def get_chain_sibling_rank(relation_chain: Any, relation_ranks: Any) -> Optional[int]:
    """取关系链中最后一个兄弟/姐妹关系对应的排行数字"""
    safe_chain = [str(item).strip() for item in (relation_chain or []) if str(item).strip()]
    ranks = normalize_relation_ranks(relation_ranks, len(safe_chain))
    for index in range(len(safe_chain) - 1, -1, -1):
        if safe_chain[index] in _FAMILY_SIBLING_RELATIONS:
            return ranks[index] or None
    return None


def _drop_sibling_tail(chain: list) -> list:
    if chain and chain[-1] in _FAMILY_SIBLING_RELATIONS:
        return chain[:-1]
    return chain


def build_next_relation_chain(select_family_type: str, select_uid: str, member_uid: str, member_role: str, current_relation_chain: Any, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> list:
    base_chain = [str(item).strip() for item in (current_relation_chain or []) if str(item).strip()]
    if member_uid == select_uid:
        return base_chain
    if select_family_type == 'parent':
        if member_role == 'man':
            return _drop_sibling_tail(base_chain) + ['father']
        if member_role == 'woman':
            return _drop_sibling_tail(base_chain) + ['mother']
        if member_role == 'child':
            return base_chain + [get_sibling_relation_key(select_uid, member_uid, userinfo_map)]
    if select_family_type == 'child':
        if member_role in {'man', 'woman'}:
            return base_chain + ['spouse']
        member_gender = get_family_member_gender(member_uid, userinfo_map)
        return base_chain + ['daughter' if member_gender == 2 else 'son']
    return base_chain


def build_next_relation_ranks(select_family_type: str, select_uid: str, member_uid: str, member_role: str, current_relation_chain: Any, current_relation_ranks: Any, sibling_rank_map: Optional[Dict[str, int]] = None) -> list:
    base_chain = [str(item).strip() for item in (current_relation_chain or []) if str(item).strip()]
    base_ranks = normalize_relation_ranks(current_relation_ranks, len(base_chain))
    if member_uid == select_uid:
        return base_ranks
    if select_family_type == 'parent':
        if member_role in {'man', 'woman'}:
            # 父/母的父家庭：去掉关系链末尾的兄弟/姐妹节点（兄弟姐妹共享同一对父母）
            if base_chain and base_chain[-1] in _FAMILY_SIBLING_RELATIONS:
                base_ranks = base_ranks[:-1]
            return base_ranks + [0]
        if member_role == 'child':
            return base_ranks + [int((sibling_rank_map or {}).get(member_uid, 0) or 0)]
    if select_family_type == 'child':
        return base_ranks + [0]
    return base_ranks


def build_slim_userinfo(userinfo: Any) -> Dict[str, Any]:
    """只保留称谓计算需要的字段，避免 base64 等大字段在内存中流转"""
    safe_userinfo = userinfo if isinstance(userinfo, dict) else {}
    try:
        gender = int(safe_userinfo.get('gender', safe_userinfo.get('gender_index', 0)) or 0)
    except (TypeError, ValueError):
        gender = 0
    return {
        'birthday': str(safe_userinfo.get('birthday', '')).strip(),
        'gender': gender,
    }


def get_appellation_by_relation_chain(relation_chain: Any, root_userinfo: Any = None, member_userinfo: Any = None, relation_ranks: Any = None) -> str:
    safe_chain = [str(item).strip() for item in (relation_chain or []) if str(item).strip()]
    if not safe_chain:
        return '我'
    if calculate_kinship:
        sibling_rank = get_chain_sibling_rank(safe_chain, relation_ranks)
        try:
            return str(calculate_kinship(safe_chain, build_slim_userinfo(root_userinfo), build_slim_userinfo(member_userinfo), sibling_rank) or '').strip() or '亲属'
        except Exception:
            logger.exception('称谓计算失败: relation_chain=%s relation_ranks=%s', safe_chain, relation_ranks)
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


def build_family_member_output(select_family_type: str, select_uid: str, member_uid: str, member_role: str, current_distance: int, relation_chain: Any, relation_ranks: Any = None, root_userinfo: Any = None, member_userinfo: Any = None, sibling_rank_map: Optional[Dict[str, int]] = None, userinfo_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    if not member_uid:
        return {}
    next_relation_chain = build_next_relation_chain(select_family_type, select_uid, member_uid, member_role, relation_chain, userinfo_map)
    next_relation_ranks = build_next_relation_ranks(select_family_type, select_uid, member_uid, member_role, relation_chain, relation_ranks, sibling_rank_map)
    next_distance = get_next_family_distance(select_family_type, current_distance, member_uid, select_uid, member_role)
    if member_userinfo is None and userinfo_map is not None:
        member_userinfo = userinfo_map.get(member_uid)
    return {
        'uid': member_uid,
        'appellation': get_appellation_by_relation_chain(next_relation_chain, root_userinfo, member_userinfo, next_relation_ranks),
        'current_distance': next_distance,
        'relation_chain': next_relation_chain,
        'relation_ranks': next_relation_ranks,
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


def set_primary_child_family(target_uid: str, family_id: str) -> Dict[str, Any]:
    """把指定 family_id 在 child_layer_ids 中置首（设为主要子家庭）。

    用于重组/离婚家庭场景：用户存在多个子家庭时，可指定其中一个为主要家庭，
    前端切换子家庭面板默认显示该家庭。仅调整 child_layer_ids 顺序，不改动 parent_layer_ids。
    """
    safe_uid = str(target_uid or '').strip()
    safe_family_id = str(family_id or '').strip()
    if not safe_uid or not safe_family_id:
        return {'success': False, 'message': '参数不完整', 'data': {}}
    document = get_family_uid_collation_document(safe_uid)
    if not document:
        return {'success': False, 'message': '族谱索引不存在', 'data': {}}
    child_layer_ids = normalize_family_uid_list(document.get('child_layer_ids', []))
    if not child_layer_ids:
        return {'success': False, 'message': '当前成员尚无子家庭', 'data': {}}
    if safe_family_id not in child_layer_ids:
        return {'success': False, 'message': '指定的家庭层不属于该成员的子家庭', 'data': {}}
    # 已经是首位则无需更新
    if child_layer_ids[0] == safe_family_id:
        return {'success': True, 'message': '该子家庭已是主要家庭', 'data': {'child_layer_ids': child_layer_ids}}
    reordered_ids = [safe_family_id] + [item for item in child_layer_ids if item != safe_family_id]
    update_result = db_operator.update_one('family_uid_collation_layer', {'uid': safe_uid}, {
        'child_layer_ids': reordered_ids,
    }, upsert=False, use_set=True)
    if not update_result['success']:
        return update_result
    return {'success': True, 'message': '设为主要子家庭成功', 'data': {'child_layer_ids': reordered_ids}}


def join_family_by_invite(inviter_uid: str, anchor_uid: str, target_uid: str, family_id: str, family_type: str, relationship: str) -> Dict[str, Any]:
    """扫码注册后自动加入家庭（邀请人直接同意，无需审批）

    anchor_uid 为被点击卡片的用户（被修改关系的用户）：管理员代管场景下与 inviter_uid 不同。

    family_id 特殊占位：
    - 'new_parent'：锚点成员尚无父家庭，新建 family_layer 后把锚点成员(孩子)与新用户(父母)加入
    - 'new_child'：锚点成员尚无子家庭，新建 family_layer 后把锚点成员(父母)与新用户(孩子)加入
    """
    safe_inviter = str(inviter_uid or '').strip()
    safe_anchor = str(anchor_uid or '').strip() or safe_inviter
    safe_target = str(target_uid or '').strip()
    safe_family_id = str(family_id or '').strip()
    safe_family_type = str(family_type or '').strip()
    safe_relationship = str(relationship or '').strip()
    if not safe_inviter or not safe_target or not safe_family_id:
        return {'success': False, 'message': '家庭邀请参数不完整', 'data': {}}
    if safe_family_type not in {'parent', 'child'}:
        return {'success': False, 'message': '家庭类型无效', 'data': {}}
    if safe_relationship not in {'man', 'woman', 'child'}:
        return {'success': False, 'message': '家庭角色无效', 'data': {}}

    # 处理 new_parent / new_child 占位 family_id：以锚点成员为配对对象创建新的 family_layer 文档
    if safe_family_id in {'new_parent', 'new_child'}:
        return _join_family_by_invite_with_new_layer(safe_anchor, safe_target, safe_family_id, safe_family_type, safe_relationship)

    layer_document = get_family_layer_document(safe_family_id)
    if not layer_document:
        return {'success': False, 'message': '家庭数据不存在', 'data': {}}

    add_result = add_user_to_family_layer(layer_document, safe_target, safe_relationship)
    if not add_result.get('success'):
        return add_result
    normalized_layer = add_result.get('data', {})

    update_result = db_operator.update_one(
        'family_layer',
        {'layer_id': safe_family_id},
        {
            'parent_uids_list': normalized_layer.get('parent_uids_list', []),
            'child_uids_list': normalized_layer.get('child_uids_list', []),
        },
        use_set=True,
    )
    if not update_result.get('success'):
        return {'success': False, 'message': '更新家庭数据失败', 'data': {}}

    # 更新新成员的族谱索引
    membership_result = update_family_uid_layer_membership(safe_target, safe_family_id, safe_relationship, action='add')
    if not membership_result.get('success'):
        return {'success': False, 'message': '更新族谱索引失败', 'data': {}}

    logger.info('用户通过扫码邀请加入家庭 | inviter=%s | target=%s | family_id=%s | family_type=%s | relationship=%s',
                safe_inviter, safe_target, safe_family_id, safe_family_type, safe_relationship)
    return {'success': True, 'message': '已加入家庭', 'data': {'family_id': safe_family_id}}


def _join_family_by_invite_with_new_layer(anchor_uid: str, target_uid: str, placeholder: str, family_type: str, relationship: str) -> Dict[str, Any]:
    """处理 new_parent / new_child 占位 family_id：新建 family_layer 并把双方加入（anchor 为被点击用户）。

    - new_parent：锚点成员作为孩子，新用户被邀请为父亲/母亲。新家庭 parent_uids_list 含新用户，child_uids_list 含锚点成员。
    - new_child：锚点成员作为父母，新用户被邀请为子女。新家庭 parent_uids_list 含锚点成员，child_uids_list 含新用户。
    """
    safe_anchor = str(anchor_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    safe_relationship = str(relationship or '').strip()

    # 获取锚点成员性别（用于 new_child 时把锚点成员填入 parent_uids_list 正确槽位）
    anchor_gender = 1
    try:
        anchor_profile = get_user_profile(safe_anchor) or {}
        anchor_gender = int(anchor_profile.get('gender', 1) or 1)
        if anchor_gender not in (1, 2):
            anchor_gender = 1
    except Exception:
        anchor_gender = 1

    # 生成新 layer_id
    new_layer_id = generate_family_layer_id()

    if placeholder == 'new_parent':
        # 新家庭：锚点成员是孩子，新用户是父母
        parent_uids_list = ['', '']
        if safe_relationship == 'man':
            parent_uids_list[0] = safe_target
        elif safe_relationship == 'woman':
            parent_uids_list[1] = safe_target
        else:
            # 新用户被邀请为孩子（兄弟姐妹）—— 罕见但兜底
            return {'success': False, 'message': 'new_parent 仅支持邀请父亲/母亲', 'data': {}}
        child_uids_list = [safe_anchor]
        anchor_role_in_layer = 'child'  # 锚点成员在该家庭的角色
        target_role_in_layer = safe_relationship  # 新用户在该家庭的角色
    elif placeholder == 'new_child':
        # 新家庭：锚点成员是父母，新用户是孩子
        parent_uids_list = ['', '']
        if anchor_gender == 1:
            parent_uids_list[0] = safe_anchor
        else:
            parent_uids_list[1] = safe_anchor
        if safe_relationship != 'child':
            return {'success': False, 'message': 'new_child 仅支持邀请子女', 'data': {}}
        child_uids_list = [safe_target]
        anchor_role_in_layer = 'man' if anchor_gender == 1 else 'woman'
        target_role_in_layer = 'child'
    else:
        return {'success': False, 'message': '占位 family_id 无效', 'data': {}}

    # 创建 family_layer 文档
    new_layer_document = {
        'layer_id': new_layer_id,
        'parent_uids_list': parent_uids_list,
        'child_uids_list': child_uids_list,
    }
    save_result = save_family_layer_document(new_layer_document)
    if not save_result.get('success'):
        return {'success': False, 'message': save_result.get('message') or '创建家庭数据失败', 'data': {}}

    # 更新锚点成员族谱索引（把新 layer_id 加入对应列表）
    anchor_membership = update_family_uid_layer_membership(safe_anchor, new_layer_id, anchor_role_in_layer, action='add')
    if not anchor_membership.get('success'):
        return {'success': False, 'message': '更新锚点成员族谱索引失败', 'data': {}}

    # 更新新成员族谱索引
    target_membership = update_family_uid_layer_membership(safe_target, new_layer_id, target_role_in_layer, action='add')
    if not target_membership.get('success'):
        return {'success': False, 'message': '更新新成员族谱索引失败', 'data': {}}

    logger.info('扫码邀请创建新家庭并加入 | anchor=%s | target=%s | placeholder=%s | new_layer_id=%s | anchor_role=%s | target_role=%s',
                safe_anchor, safe_target, placeholder, new_layer_id, anchor_role_in_layer, target_role_in_layer)
    return {'success': True, 'message': '已加入新建家庭', 'data': {'family_id': new_layer_id, 'is_new_layer': True}}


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
        # relationship == 'child'：target 加入后是 child 角色
        if str(family_type or '').strip() == 'parent':
            # 兄弟姐妹场景：target 加入父家庭后与已有 children 互为兄弟姐妹
            # 同代原则：与兄弟姐妹年龄差 ≤ ADD_FAMILY_SPOUSE_MAX_AGE_GAP（同配偶规则）
            # 跳过 from_uid 自己（from_uid 也是该 parent family 的 child）
            sibling_uids = [uid for uid in child_uids_list if uid and str(uid).strip() != str(from_uid or '').strip()]
            for sibling_uid in sibling_uids:
                sibling_birthday = parse_flexible_date_tuple(get_family_member_birthday(sibling_uid), use_period_end=False)
                if not sibling_birthday:
                    return {'success': False, 'message': '当前家庭成员缺少有效生日信息，暂时无法添加', 'data': {}}
                if is_more_than_years_apart(target_birthday, sibling_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP):
                    min_allowed_birthday = shift_birth_date_years(sibling_birthday, -ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                    max_allowed_birthday = shift_birth_date_years(sibling_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                    return {'success': False, 'message': build_family_age_limit_message(f'兄弟姐妹年龄差不能超过{ADD_FAMILY_SPOUSE_MAX_AGE_GAP}岁', min_allowed_birthday, max_allowed_birthday), 'data': {}}
        else:
            # 添加子女场景：自己是父母，target 是子女，校验父母比 target 大 ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP 岁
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
    """构建添加家庭成员消息的审批组（固定三组：父角色、母角色、被添加人）。

    规则：
    - 父角色管理员：family_layer.parent_uids_list[0] 的管理员
    - 母角色管理员：family_layer.parent_uids_list[1] 的管理员
    - 被添加人管理员：被添加人 uid 的管理员（虚拟用户无 uid → 自动通过）
    - 任一组审批人为空（角色不存在或该角色无管理员）时，该组 approver_status 置为 'approved'，
      在最终判定是否执行动作时视为通过。三组全部通过后方执行最终添加动作。
    """
    family_snapshot = payload_data.get('source_family_data', {}) if isinstance(payload_data.get('source_family_data'), dict) else {}
    parent_uids_list = normalize_family_uid_list(family_snapshot.get('parent_uids_list', []))
    father_uid = parent_uids_list[0] if parent_uids_list else ''
    mother_uid = parent_uids_list[1] if len(parent_uids_list) >= 2 else ''
    add_user_uid = str(payload_data.get('add_user_uid', '') or payload_data.get('target_uid', '')).strip()

    def _build_group(group_name: str, role_uid: str) -> dict:
        safe_role_uid = str(role_uid or '').strip()
        # tmp: 占位符不是真实 uid，直接视为无审批人
        if safe_role_uid.startswith('tmp:'):
            safe_role_uid = ''
        approver_uids = build_family_message_receivers(safe_role_uid) if safe_role_uid else []
        # 审批人为空（角色不存在或无管理员）→ 自动通过
        status = 'approved' if not approver_uids else 'pending'
        return {
            'approval_mode': 'any_one',
            'approver_uids': approver_uids,
            'group_name': group_name,
            'approver_decisions': [],
            'approver_status': status,
        }

    return [
        _build_group('家庭父角色管理员', father_uid),
        _build_group('家庭母角色管理员', mother_uid),
        _build_group('被邀请人管理员', add_user_uid),
    ]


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
    # 重组家庭标记：向子家庭添加配偶时，若被添加人已有子家庭（离婚/重组过），
    # 同意后将新建子家庭。存入 payload 供前端在审批时向"被邀请人管理员"组展示提示。
    relationship_for_check = str(payload_data.get('relationship', '') or payload_data.get('add_role', '')).strip()
    from_family_type_for_check = str(payload_data.get('from_family_type', '') or payload_data.get('family_type', '')).strip()
    add_user_uid_for_check = str(payload_data.get('add_user_uid', '')).strip()
    will_create_new_child_family = False
    if relationship_for_check in {'man', 'woman'} and from_family_type_for_check == 'child' and add_user_uid_for_check and not add_user_uid_for_check.startswith('tmp:'):
        target_collation = get_family_uid_collation_document(add_user_uid_for_check)
        target_child_layer_ids = normalize_family_uid_list(target_collation.get('child_layer_ids', [])) if target_collation else []
        will_create_new_child_family = bool(target_child_layer_ids)
    payload_data['will_create_new_child_family'] = will_create_new_child_family
    tmp_user_data = payload_data.get('tmp_user_data', {}) if isinstance(payload_data.get('tmp_user_data'), dict) else {}
    target_key = str(payload_data.get('add_user_uid', '')).strip() or f"{str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip()}_{str(tmp_user_data.get('birthday', '')).strip()}_{str(tmp_user_data.get('gender', tmp_user_data.get('gender_index', ''))).strip()}"
    # biz_key 含 relationship（role 标识）：相同发起人+目标但不同角色（如先加父亲再加为兄弟姐妹）不算重复
    relationship_key = str(payload_data.get('relationship', '') or payload_data.get('add_role', '')).strip()
    biz_key = f"add_family_member:{str(payload_data.get('family_id', '')).strip()}:{str(payload_data.get('from_uid', '')).strip()}:{target_key}:{relationship_key}"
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
    # biz_key 含 relationship（role 标识）：相同发起人+目标但不同角色不算重复
    relationship_key = str(payload_data.get('relationship', '') or payload_data.get('add_role', '')).strip()
    biz_key = f"del_family_member:{str(payload_data.get('family_id', '')).strip()}:{str(payload_data.get('from_uid', '')).strip()}:{target_uid}:{relationship_key}"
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
    # 二次校验：防止消息发送后、同意前 target 改了生日/性别导致原校验失效
    # tmp 用户刚创建，资料就是 tmp_user_data；正式用户从 user_profile 重新读最新资料
    # 统一传 add_user_status='created'，让 get_add_family_target_profile 走 get_userinfo_by_uid 路径
    # （get_userinfo_by_uid 会自动路由：先查 user_profile，找不到再查 tmp_user_profile）
    recheck_result = validate_add_family_member_request(
        from_uid,
        family_type,
        from_family_type,
        relationship,
        family_id,
        'created',
        add_user_uid,
        {},
    )
    if not recheck_result.get('success'):
        return {
            'success': False,
            'message': recheck_result.get('message', '家庭成员关系校验失败'),
            'data': {'executed_status': False, 'block_reason': 'validation_failed'},
        }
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
                # new_ 占位符不是真实 layer_id，不能用来跟 existing_parent_layer_ids 比对
                if not is_new_family and family_id and family_id not in {'new_child_family', 'new_parent', 'new_child'}:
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
    # 重组家庭场景：当向自己的子家庭添加配偶（man/woman + from_family_type='child'）时，
    # 若被添加人已拥有子家庭（离婚/重组过），则强制新建一个 family_layer，
    # 不并入其原有家庭层，避免关系错乱。审批同意后响应将提示"已新建子家庭"。
    created_new_child_family_for_reorganization = False
    if relationship in {'man', 'woman'} and from_family_type == 'child' and add_user_uid:
        target_collation = get_family_uid_collation_document(add_user_uid)
        target_child_layer_ids = normalize_family_uid_list(target_collation.get('child_layer_ids', [])) if target_collation else []
        if target_child_layer_ids:
            is_new_family = True
            family_id = ''
            created_new_child_family_for_reorganization = True
    if is_new_family or family_id in {'new_child_family', 'new_parent', 'new_child'} or not family_id:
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
    # 仅当原本是占位/新建家庭时，才需要把发起人也登记到新家庭层（否则发起人已在既有家庭层里）
    original_family_id = str(payload.get('family_id', '')).strip()
    if is_new_family or original_family_id in {'new_child_family', 'new_parent', 'new_child'} or not original_family_id:
        if not update_family_uid_layer_membership(from_uid, family_id, from_user_role_type, 'add')['success']:
            return {'success': False, 'message': '更新发起人成员族谱索引失败', 'data': {}}

    # tab2/tab3 不再发送"添加家庭成员成功"通知消息：
    # - tab2（搜索正式用户添加）/ tab3（添加虚拟用户）：发起人本人有 manage 权限会自动同意审批，
    #   消息中心已有 add_family_member 审批消息 + 自动同意后的 family-tree-refresh 通知画布刷新，
    #   无需再重复发系统通知。
    # - tab1（扫码注册加入家庭）走的是 join_family_by_invite 流程，由 modules/profile/service.py
    #   在扫码注册完成后调用 _send_qrcode_family_added_notify 给双方发系统通知。

    return {'success': True, 'message': '添加家庭成员处理成功' + ('（已新建子家庭）' if created_new_child_family_for_reorganization else ''), 'data': {
        'family_id': family_id,
        'add_user_uid': add_user_uid,
        'frontend_action': build_family_message_frontend_action(from_uid, from_family_type),
        'created_new_child_family': created_new_child_family_for_reorganization,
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


# 中文角色标签 → (family_type, relationship) 映射（与 FamilyAddMemberPopup.addTargetLabel 反向一致）
_FAMILY_ROLE_LABEL_MAP = {
    'parent_man': '父亲',
    'parent_woman': '母亲',
    'parent_child': '兄弟姐妹',
    'child_man': '丈夫',
    'child_woman': '妻子',
    'child_child': '子女',
}


# 中文 family_role → (family_type, relationship) 反向映射
_FAMILY_ROLE_REVERSE_MAP = {
    '父亲': ('parent', 'man'),
    '母亲': ('parent', 'woman'),
    '兄弟姐妹': ('parent', 'child'),
    '丈夫': ('child', 'man'),
    '妻子': ('child', 'woman'),
    '子女': ('child', 'child'),
}


def _check_invite_manage_permission(inviter_uid: str, family_id: str) -> Dict[str, Any]:
    """生成邀请前校验：被修改的家庭层 parent_uids_list 中每个父母的 manage_uids 必须包含邀请人。

    规则：管理权限按用户维度存在于各自的 user_profile.manage_uids 中。家庭层里谁是父母就校验谁。
    - new_parent / new_child 占位（还没层）：无父母可校验 → 直接通过
    - 真实层：parent_uids_list 中每个非空 uid 都必须把 inviter_uid 放在其 manage_uids 数组里；
      任一父母没有管理权限都不能生成扫码邀请，让用户改走搜索添加 / 让该父母自行生成。

    返回：{'success': True} 或 {'success': False, 'message': '具体原因（含父母名）'}。
    """
    from shared.user_lookup import get_profile_by_uid_prefix

    safe_inviter = str(inviter_uid or '').strip()
    safe_family_id = str(family_id or '').strip()
    if not safe_inviter or not safe_family_id:
        return {'success': False, 'message': '参数不完整'}

    # 占位层：还没有父母，直接通过（二维码扫描后由后端建层）
    if safe_family_id in ('new_parent', 'new_child'):
        return {'success': True}

    layer_doc = get_family_layer_document(safe_family_id)
    if not layer_doc:
        return {'success': False, 'message': '该家庭关系层不存在，无法生成邀请二维码'}

    parent_uids = [
        str(uid or '').strip()
        for uid in (layer_doc.get('parent_uids_list') or [])
        if str(uid or '').strip()
    ]
    if not parent_uids:
        # 没有父母 → 不需要管理权限（理论上子家庭层总会有配偶之一，这里兜底）
        return {'success': True}

    missing_names = []
    for parent_uid in parent_uids:
        profile = get_profile_by_uid_prefix(parent_uid)
        if not profile:
            missing_names.append('未知成员')
            continue
        manage_uids = [str(uid).strip() for uid in (profile.get('manage_uids') or []) if str(uid).strip()]
        if safe_inviter not in manage_uids:
            display_name = str(profile.get('nickname') or profile.get('username') or parent_uid).strip()
            missing_names.append(display_name)

    if missing_names:
        if len(missing_names) == 1:
            reason = f"你不拥有该家庭中父母「{missing_names[0]}」的管理权限，无法生成扫码邀请"
        else:
            reason = f"你不拥有该家庭中父母「{'、'.join(missing_names)}」的管理权限，无法生成扫码邀请"
        return {
            'success': False,
            'message': reason + '。请让具有管理权限的父母生成邀请，或改用搜索添加方式。',
        }
    return {'success': True}


def _release_stale_family_invite_key(unique_key: str, now_unix: int) -> None:
    """清理占用 unique_key 的失效邀请记录，避免再次生成二维码时唯一键冲突。

    已过期且未被扫码使用 → 直接删除记录；历史遗留已消费但 unique_key 未释放 → 仅置空 unique_key。
    """
    safe_key = str(unique_key or '').strip()
    if not safe_key:
        return
    try:
        existing = db_operator.find_one('family_invite_records', {'unique_key': safe_key})
        rec = (existing.get('data') or {}) if existing.get('success') else {}
        record_id = str(rec.get('record_id', '') or '').strip()
        if not record_id:
            return
        is_consumed = bool(str(rec.get('consumed_uid', '') or '').strip() or str(rec.get('consumed_at', '') or '').strip())
        is_expired = int(rec.get('expires_at_ts') or 0) <= now_unix
        if is_expired and not is_consumed:
            deleted = db_operator.delete_one('family_invite_records', {
                'record_id': record_id,
                'unique_key': safe_key,
                'consumed_at': {'$in': ['', None]},
                'consumed_uid': {'$in': ['', None]},
            })
            log_info('删除过期未使用的家庭邀请记录', {
                'record_id': record_id,
                'unique_key': safe_key,
                'expires_at_ts': rec.get('expires_at_ts', 0),
                'deleted_count': deleted.get('data', {}).get('deleted_count', 0),
            }, logger_name='FAMILY')
        elif is_consumed:
            db_operator.update_one('family_invite_records', {
                'record_id': record_id,
                'unique_key': safe_key,
            }, {
                'unique_key': '',
            }, upsert=False, use_set=True)
            log_info('释放已消费家庭邀请记录的 unique_key', {
                'record_id': record_id,
                'unique_key': safe_key,
            }, logger_name='FAMILY')
    except Exception:
        logger.exception('清理失效家庭邀请记录失败 | unique_key=%s', safe_key)


def _insert_family_invite_record(invite_record: Dict[str, Any], unique_key: str, now_unix: int) -> Dict[str, Any]:
    """写入邀请记录；并发场景撞唯一键时清理失效占用后重试一次。"""
    try:
        return db_operator.insert_one('family_invite_records', invite_record)
    except DuplicateKeyError:
        log_warning('家庭邀请记录 unique_key 冲突，清理失效占用后重试', {'unique_key': unique_key}, logger_name='FAMILY')
        _release_stale_family_invite_key(unique_key, now_unix)
        try:
            return db_operator.insert_one('family_invite_records', invite_record)
        except DuplicateKeyError:
            log_error('家庭邀请记录写入唯一键冲突', {'unique_key': unique_key}, exc_info=True, logger_name='FAMILY')
            return {'success': False, 'data': {}, 'message': '邀请记录写入失败'}


def generate_family_invite_qrcode(inviter_uid: str, anchor_uid: str, family_id: str, family_type: str, role: str, client_platform: str = 'mp-weixin') -> Dict[str, Any]:
    """生成家庭邀请二维码，扫码后可注册并加入对应家庭角色

    微信小程序码 scene 长度限制为 32 字符，因此将完整邀请信息存入 family_invite_records 集合，
    scene 仅保留短 record_id（格式：fir={record_id}），扫码后由前端调 /family_tree/get_invite_info 反查。

    anchor_uid：被点击卡片的用户，即被修改关系的用户；代管场景下与 inviter_uid 不同，
    且 family_id 为 new_parent/new_child 占位时需以该成员为配对对象建层。
    """
    from shared.wechat_openapi import generate_platform_qrcode
    import secrets

    safe_inviter = str(inviter_uid or '').strip()
    safe_anchor = str(anchor_uid or '').strip() or safe_inviter
    safe_family_id = str(family_id or '').strip()
    safe_family_type = str(family_type or '').strip()
    safe_role = str(role or '').strip()
    if not safe_inviter or not safe_family_id or safe_family_type not in {'parent', 'child'} or safe_role not in {'man', 'woman', 'child'}:
        return {'success': False, 'data': {}, 'message': '邀请参数不完整'}

    # 管理权限校验：被修改的家庭层 parent_uids_list 中每个父母的 manage_uids 必须包含邀请人
    # 使用 400 而非 403：request.js 把所有 403 都当成登录失效清鉴权，这里是业务层权限不足，前端可直接 toast 提示
    perm_check = _check_invite_manage_permission(safe_inviter, safe_family_id)
    if not perm_check.get('success'):
        return {'success': False, 'data': {}, 'message': perm_check.get('message') or '无权生成扫码邀请二维码', 'code': 400}

    # 中文角色标签（与 FamilyAddMemberPopup.addTargetLabel 一致）
    family_role_label = _FAMILY_ROLE_LABEL_MAP.get(f'{safe_family_type}_{safe_role}', '家庭成员')

    # 邀请人的 invite_code（懒生成，用于扫码注册后发放邀请配额奖励；直接读字段可能为空）
    inviter_invite_code = ''
    try:
        from modules.profile.service import get_or_create_user_invite_code
        code_result = get_or_create_user_invite_code(safe_inviter)
        if code_result.get('success'):
            inviter_invite_code = str(code_result.get('data', {}).get('invite_code', '') or '').strip()
    except Exception:
        logger.exception('获取邀请人 invite_code 失败 | inviter=%s', safe_inviter)

    # 唯一 key：锚点用户不同则视为不同邀请，避免复用错记录
    unique_key = f"{safe_inviter}:{safe_anchor}:{safe_family_id}:{safe_family_type}:{safe_role}"

    # 复用未消费且未过期的旧记录
    now_unix = now_ts()
    try:
        existing = db_operator.find_one('family_invite_records', {'unique_key': unique_key})
        if existing.get('success') and existing.get('data'):
            rec = existing['data'] or {}
            is_consumed = bool(rec.get('consumed_uid'))
            is_expired = int(rec.get('expires_at_ts') or 0) <= now_unix
            if not is_consumed and not is_expired:
                # 复用旧 record_id，重新生成二维码
                scene = f"fir={rec.get('record_id', '')}"
                result = generate_platform_qrcode(
                    client_platform=client_platform,
                    scene=scene,
                    page='pages/profile/inviteAccept/inviteAccept',
                    width=500,
                    is_hyaline=True,
                    check_path=False,
                )
                if not result.get('success'):
                    return {'success': False, 'data': {}, 'message': result.get('message', '二维码生成失败')}
                return {
                    'success': True,
                    'data': {
                        'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
                        'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
                        'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
                        'scene': scene,
                        'record_id': rec.get('record_id', ''),
                        'reused': True,
                    },
                    'message': '邀请已生成，请扫码加入',
                }
            # 旧记录已过期或已被使用：先清理其 unique_key 占用，避免插入新记录时触发唯一键冲突
            _release_stale_family_invite_key(unique_key, now_unix)
    except Exception:
        logger.exception('查询复用邀请记录失败 | unique_key=%s', unique_key)

    # 生成新短 record_id（10 字符 hex，碰撞概率极低）
    record_id = f"fir_{secrets.token_hex(5)}"
    now_text = format_time_text()
    # 默认 7 天过期
    expires_at_ts = now_unix + 7 * 24 * 3600
    invite_record = {
        'record_id': record_id,
        'unique_key': unique_key,
        'invite_type': 'register_join',  # 邀请扫码注册加入家庭
        'inviter_uid': safe_inviter,
        'anchor_uid': safe_anchor,
        'family_id': safe_family_id,
        'family_type': safe_family_type,
        'role': safe_role,
        'family_role': family_role_label,
        'tmp_uid': '',
        'invite_code': inviter_invite_code,
        'created_at': now_text,
        'expires_at_ts': expires_at_ts,
        'consumed_at': '',
        'consumed_uid': '',
    }
    insert_result = _insert_family_invite_record(invite_record, unique_key, now_unix)
    if not insert_result.get('success'):
        return {'success': False, 'data': {}, 'message': '邀请记录写入失败'}

    # scene = fir={record_id}，长度约 14-16 字符，远低于 32 字符限制
    # 落地页为邀请接受页：已登录可直接同意加入，未登录再跳登录/注册流程
    scene = f"fir={record_id}"
    result = generate_platform_qrcode(
        client_platform=client_platform,
        scene=scene,
        page='pages/profile/inviteAccept/inviteAccept',
        width=500,
        is_hyaline=True,
        check_path=False,
        timeout=10,
    )
    if not result.get('success'):
        return {'success': False, 'data': {}, 'message': result.get('message') or '邀请二维码生成失败'}
    return {
        'success': True,
        'data': {
            'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
            'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
            'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
            'scene': scene,
            'record_id': record_id,
            'invite_info': {
                'inviter_uid': safe_inviter,
                'anchor_uid': safe_anchor,
                'family_id': safe_family_id,
                'family_type': safe_family_type,
                'role': safe_role,
                'family_role': family_role_label,
                'invite_code': inviter_invite_code,
            },
        },
        'message': '家庭邀请二维码生成成功',
    }


def _resolve_tmp_user_family_role(tmp_uid: str) -> Dict[str, Any]:
    """根据 tmp_uid 所在的家庭层，判断新用户替换后应该以什么 family_type / role 进入家庭。

    优先级：parent_layer_ids 中的第一个家庭层（父母角色优先），如果没有再用 child_layer_ids。
    返回 { family_id, family_type, role, family_role }，找不到则空字符串。
    family_role 为前端展示用标签：父亲/母亲/兄弟姐妹/丈夫/妻子/子女。
    """
    safe_tmp_uid = str(tmp_uid or '').strip()
    empty = {'family_id': '', 'family_type': '', 'role': '', 'family_role': ''}
    if not safe_tmp_uid:
        return empty
    collation = get_family_uid_collation_document(safe_tmp_uid)
    if not collation:
        return empty
    parent_layer_ids = normalize_family_uid_list(collation.get('parent_layer_ids', []))
    child_layer_ids = normalize_family_uid_list(collation.get('child_layer_ids', []))

    # 候选家庭层列表：(layer_id, family_type)，父家庭优先
    candidates = []
    for layer_id in parent_layer_ids:
        candidates.append((layer_id, 'parent'))
    for layer_id in child_layer_ids:
        candidates.append((layer_id, 'child'))

    for layer_id, family_type in candidates:
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            continue
        normalized_layer = normalize_family_layer_members(layer_document)
        parent_uid_slots = normalize_parent_uid_slots(normalized_layer.get('parent_uids_list', []))
        child_uid_list = normalize_family_uid_list(normalized_layer.get('child_uids_list', []))
        # 判断 tmp_uid 在该家庭层中的角色
        if parent_uid_slots and str(parent_uid_slots[0] or '').strip() == safe_tmp_uid:
            role = 'man'
        elif len(parent_uid_slots) > 1 and str(parent_uid_slots[1] or '').strip() == safe_tmp_uid:
            role = 'woman'
        else:
            matched_child = any(str(c or '').strip() == safe_tmp_uid for c in child_uid_list)
            if not matched_child:
                continue
            role = 'child'
        # family_role 标签
        role_label_map = {
            ('parent', 'man'): '父亲',
            ('parent', 'woman'): '母亲',
            ('parent', 'child'): '兄弟姐妹',
            ('child', 'man'): '丈夫',
            ('child', 'woman'): '妻子',
            ('child', 'child'): '子女',
        }
        family_role = role_label_map.get((family_type, role), '家庭成员')
        return {
            'family_id': layer_id,
            'family_type': family_type,
            'role': role,
            'family_role': family_role,
        }
    return empty


def generate_family_replace_invite_qrcode(current_uid: str, tmp_uid: str, client_platform: str = 'mp-weixin', replace_mode: str = 'new_user') -> Dict[str, Any]:
    """为虚拟临时用户生成替换二维码，扫码注册后可替换该虚拟用户

    新逻辑：将邀请信息统一存入 family_invite_records（invite_type=tmp_replace），
    不再向 tmp_user_profile 写入 replace_invite_qrcode/replace_invite_scene/invite_info 字段。
    scene 格式与 register_join 一致：fir={record_id}

    邀请记录会自动判断 tmp_uid 所在的家庭层，填入 family_id / family_type / role / family_role，
    用于前端展示"你将以 [角色] 加入 [inviter] 的 [父/子] 家庭"。

    replace_mode（替换模式）：
    - 'new_user'（默认）：扫码用户未注册，创建新账号 + 数据迁移 + uid 替换
    - 'existing_user'：扫码用户已注册，直接做 uid 替换（不创建新账号）
    """
    from shared.wechat_openapi import generate_platform_qrcode
    from shared.uid_utils import is_tmp_user_uid, generate_tmp_user_replace_secret
    from shared.user_lookup import can_manage_target_user
    import secrets

    safe_current_uid = str(current_uid or '').strip()
    safe_tmp_uid = str(tmp_uid or '').strip()
    safe_replace_mode = str(replace_mode or 'new_user').strip() or 'new_user'
    if safe_replace_mode not in {'new_user', 'existing_user'}:
        safe_replace_mode = 'new_user'
    if not safe_current_uid or not safe_tmp_uid:
        return {'success': False, 'data': {}, 'message': '缺少必要参数'}
    if not is_tmp_user_uid(safe_tmp_uid):
        return {'success': False, 'data': {}, 'message': '仅支持为虚拟临时用户生成替换邀请'}
    if not can_manage_target_user(safe_current_uid, safe_tmp_uid):
        return {'success': False, 'data': {}, 'message': '你没有权限操作该虚拟成员'}

    # 查询管理员的 invite_code（注册成功后发放配额奖励）
    manager_invite_code = ''
    try:
        quota_result = db_operator.find_one('user_storage_quota', {'uid': safe_current_uid})
        if quota_result.get('success') and quota_result.get('data'):
            manager_invite_code = str(quota_result['data'].get('invite_code', '') or '').strip()
    except Exception:
        logger.exception('查询虚拟用户管理员 invite_code 失败 | manager=%s', safe_current_uid)

    # 解析 tmp_uid 在家庭层中的角色（用于邀请记录展示）
    family_role_info = _resolve_tmp_user_family_role(safe_tmp_uid)

    # 唯一 key：避免为同一虚拟用户重复写入替换邀请
    unique_key = f"tmp_replace:{safe_tmp_uid}"

    # 复用未消费且未过期的旧记录
    now_unix = now_ts()
    try:
        existing = db_operator.find_one('family_invite_records', {'unique_key': unique_key})
        if existing.get('success') and existing.get('data'):
            rec = existing['data'] or {}
            is_consumed = bool(rec.get('consumed_uid'))
            is_expired = int(rec.get('expires_at_ts') or 0) <= now_unix
            if not is_consumed and not is_expired:
                # 若旧记录缺 family_id/family_type/role，回填一次（兼容老数据）
                needs_backfill = not str(rec.get('family_id', '') or '').strip()
                if needs_backfill and family_role_info.get('family_id'):
                    try:
                        db_operator.update_one('family_invite_records', {'record_id': rec.get('record_id', '')}, {
                            'family_id': family_role_info['family_id'],
                            'family_type': family_role_info['family_type'],
                            'role': family_role_info['role'],
                            'family_role': family_role_info['family_role'],
                        }, use_set=True)
                        rec.update(family_role_info)
                    except Exception:
                        logger.exception('回填虚拟用户替换邀请家庭角色失败 | record_id=%s', rec.get('record_id', ''))
                scene = f"fir={rec.get('record_id', '')}"
                result = generate_platform_qrcode(
                    client_platform=client_platform,
                    scene=scene,
                    page='pages/profile/login/login',
                    width=500,
                    is_hyaline=True,
                    check_path=False,
                    timeout=10,
                )
                if not result.get('success'):
                    return {'success': False, 'data': {}, 'message': result.get('message', '二维码生成失败')}
                return {
                    'success': True,
                    'data': {
                        'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
                        'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
                        'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
                        'scene': scene,
                        'record_id': rec.get('record_id', ''),
                        'tmp_uid': safe_tmp_uid,
                        'family_id': str(rec.get('family_id', '') or family_role_info.get('family_id', '') or ''),
                        'family_type': str(rec.get('family_type', '') or family_role_info.get('family_type', '') or ''),
                        'role': str(rec.get('role', '') or family_role_info.get('role', '') or ''),
                        'family_role': str(rec.get('family_role', '') or family_role_info.get('family_role', '') or ''),
                        'reused': True,
                    },
                    'message': '替换邀请已生成，请扫码注册',
                }
            # 旧记录已过期或已被使用：先清理其 unique_key 占用，避免插入新记录时触发唯一键冲突
            _release_stale_family_invite_key(unique_key, now_unix)
    except Exception:
        logger.exception('查询复用虚拟用户替换邀请记录失败 | unique_key=%s', unique_key)

    # 生成新短 record_id + invite_secret
    record_id = f"fir_{secrets.token_hex(5)}"
    invite_secret = generate_tmp_user_replace_secret()
    now_text = format_time_text()
    expires_at_ts = now_unix + 7 * 24 * 3600
    invite_record = {
        'record_id': record_id,
        'unique_key': unique_key,
        'invite_type': 'tmp_replace',  # 虚拟用户替换二维码
        'inviter_uid': safe_current_uid,  # 虚拟用户的管理员（用于配额发放 + 通知）
        'family_id': family_role_info.get('family_id', ''),
        'family_type': family_role_info.get('family_type', ''),
        'role': family_role_info.get('role', ''),
        'family_role': family_role_info.get('family_role', ''),
        'tmp_uid': safe_tmp_uid,  # 被替换的虚拟用户 uid
        'invite_secret': invite_secret,  # 替换校验密钥
        'replace_mode': safe_replace_mode,  # 替换模式：new_user / existing_user
        'invite_code': manager_invite_code,
        'created_at': now_text,
        'expires_at_ts': expires_at_ts,
        'consumed_at': '',
        'consumed_uid': '',
    }
    insert_result = _insert_family_invite_record(invite_record, unique_key, now_unix)
    if not insert_result.get('success'):
        return {'success': False, 'data': {}, 'message': '替换邀请记录写入失败'}

    scene = f"fir={record_id}"
    result = generate_platform_qrcode(
        client_platform=client_platform,
        scene=scene,
        page='pages/profile/login/login',
        width=500,
        is_hyaline=True,
        check_path=False,
        timeout=10,
    )
    if not result.get('success'):
        return {'success': False, 'data': {}, 'message': result.get('message') or '替换二维码生成失败'}
    return {
        'success': True,
        'data': {
            'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
            'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
            'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
            'scene': scene,
            'record_id': record_id,
            'tmp_uid': safe_tmp_uid,
            'replace_mode': safe_replace_mode,
            'family_id': family_role_info.get('family_id', ''),
            'family_type': family_role_info.get('family_type', ''),
            'role': family_role_info.get('role', ''),
            'family_role': family_role_info.get('family_role', ''),
        },
        'message': '虚拟用户替换二维码生成成功',
    }


def get_family_invite_record(record_id: str) -> Dict[str, Any]:
    """根据 record_id 查询邀请记录，自动剔除已过期/已消费的记录。"""
    safe_id = str(record_id or '').strip()
    if not safe_id:
        return {}
    result = db_operator.find_one('family_invite_records', {'record_id': safe_id})
    if not result.get('success') or not result.get('data'):
        return {}
    record = result.get('data') or {}
    # 过期检查
    try:
        expires_ts = float(record.get('expires_at_ts') or 0)
        if expires_ts and now_ts() > expires_ts:
            return {}
    except Exception:
        pass
    return record


def mark_family_invite_consumed(record_id: str, consumed_uid: str) -> None:
    """标记邀请记录为已消费（防重复使用）"""
    safe_id = str(record_id or '').strip()
    if not safe_id:
        return
    db_operator.update_one('family_invite_records', {'record_id': safe_id}, {
        'consumed_at': format_time_text(),
        'consumed_uid': str(consumed_uid or '').strip(),
        # 邀请消费后释放业务唯一键（unique_key 为部分唯一索引，仅非空值受唯一约束），
        # 否则同一关系再次生成二维码时会因旧记录占位而触发 E11000 冲突
        'unique_key': '',
    }, upsert=False, use_set=True)


def build_invite_used_message() -> str:
    """邀请已被消费时的统一提示文案。"""
    return '该邀请码已被使用，请邀请人重新生成'


def claim_family_invite(record_id: str, consumed_uid: str) -> Dict[str, Any]:
    """原子抢占邀请（保证一个邀请只能被一个人使用）。

    仅当记录尚未被消费时才写入 consumed_uid；多人同时扫码时，只有第一个
    update 能匹配到记录（consumed_uid 仍为空），其余请求 matched_count=0，
    从而拿不到邀请。消费同时清空 unique_key，允许邀请人重新生成同一关系的二维码。

    Returns:
        {'success': True} 抢占成功；{'success': False, 'message': 提示文案} 已被使用。
    """
    safe_id = str(record_id or '').strip()
    safe_uid = str(consumed_uid or '').strip()
    if not safe_id or not safe_uid:
        return {'success': False, 'message': '参数不完整'}
    result = db_operator.update_one('family_invite_records', {'record_id': safe_id, 'consumed_uid': {'$in': ['', None]}}, {
        'consumed_at': format_time_text(),
        'consumed_uid': safe_uid,
        'unique_key': '',
    }, upsert=False, use_set=True)
    if not result.get('success'):
        return {'success': False, 'message': '邀请消费失败'}
    if int(result.get('data', {}).get('matched_count', 0)) != 1:
        return {'success': False, 'message': build_invite_used_message()}
    return {'success': True, 'message': ''}


def release_family_invite(record_id: str, consumed_uid: str) -> None:
    """加入家庭失败时释放抢占，让邀请码恢复为未消费、可再次使用。"""
    safe_id = str(record_id or '').strip()
    safe_uid = str(consumed_uid or '').strip()
    if not safe_id or not safe_uid:
        return
    db_operator.update_one('family_invite_records', {'record_id': safe_id, 'consumed_uid': safe_uid}, {
        'consumed_at': '',
        'consumed_uid': '',
    }, upsert=False, use_set=True)


def accept_family_invite(current_uid: str, record_id: str) -> Dict[str, Any]:
    """已注册用户扫码接受家庭邀请：校验通过后直接构建家庭关系（二维码即邀请人授权，无需审批）。

    与注册流程的区别：不发放邀请配额奖励（invite_code 奖励仅属于注册拉新）。
    """
    safe_uid = str(current_uid or '').strip()
    safe_record_id = str(record_id or '').strip()
    if not safe_uid or not safe_record_id:
        return {'success': False, 'message': '参数不完整', 'data': {}}
    record = get_family_invite_record(safe_record_id)
    if not record:
        return {'success': False, 'message': '邀请已失效或已过期', 'data': {}}
    if str(record.get('consumed_uid', '')).strip():
        return {'success': False, 'message': build_invite_used_message(), 'data': {}}
    if str(record.get('invite_type', '') or 'register_join').strip() != 'register_join':
        return {'success': False, 'message': '邀请类型不支持', 'data': {}}
    inviter_uid = str(record.get('inviter_uid', '')).strip()
    anchor_uid = str(record.get('anchor_uid', '') or inviter_uid).strip()
    if not inviter_uid:
        return {'success': False, 'message': '邀请数据异常', 'data': {}}
    if inviter_uid == safe_uid or anchor_uid == safe_uid:
        return {'success': False, 'message': '不能加入自己发起的邀请', 'data': {}}
    family_id = str(record.get('family_id', '')).strip()
    family_type = str(record.get('family_type', '')).strip()
    role = str(record.get('role', '')).strip()
    # 幂等：当前用户已在该家庭层 → 记为已加入（邀请仍会被原子消费，避免名额被他人占用）
    already_member = False
    if family_id and family_id not in {'new_parent', 'new_child'}:
        layer_document = get_family_layer_document(family_id)
        if layer_document:
            normalized = normalize_family_layer_members(layer_document)
            if safe_uid in normalized.get('parent_uids_list', []) or safe_uid in normalized.get('child_uids_list', []):
                already_member = True

    # 原子抢占：一个邀请码只能被一个人使用，并发扫码时只有第一个请求能抢占成功
    claim_result = claim_family_invite(safe_record_id, safe_uid)
    if not claim_result.get('success'):
        return {'success': False, 'message': claim_result.get('message') or build_invite_used_message(), 'data': {}}
    if already_member:
        return {'success': True, 'message': '你已在该家庭中', 'data': {'family_id': family_id, 'already_joined': True}}

    join_result = join_family_by_invite(inviter_uid, anchor_uid, safe_uid, family_id, family_type, role)
    if not join_result.get('success'):
        # 加入家庭失败则释放抢占，邀请码恢复为可用
        release_family_invite(safe_record_id, safe_uid)
        return join_result
    joined_family_id = str(join_result.get('data', {}).get('family_id', '') or family_id).strip()
    # 给双方发系统通知（复用注册流程的通知函数）
    try:
        from modules.profile.service import _send_qrcode_family_added_notify
        _send_qrcode_family_added_notify(inviter_uid, safe_uid, joined_family_id, family_type, role)
    except Exception:
        logger.exception('扫码接受邀请发送通知失败 | inviter=%s | target=%s', inviter_uid, safe_uid)
    logger.info('已注册用户扫码接受家庭邀请 | inviter=%s | target=%s | family_id=%s', inviter_uid, safe_uid, joined_family_id)
    return {'success': True, 'message': '已加入家庭', 'data': {'family_id': joined_family_id}}


def resolve_family_invite(scene: str) -> Dict[str, Any]:
    """解析 family_invite scene 字符串为完整邀请信息。

    支持三种格式：
    1. 短格式（推荐）：fir={record_id} → 查 family_invite_records 集合
    2. 完整格式：family_invite={inviter};family_id=...;family_role=...;invite_code=...
    3. 旧格式：family_invite:{inviter}:{family_id}:{family_type}:{role}

    返回 dict：{inviter_uid, family_id, family_type, relationship, family_role, invite_code, record_id?}
    """
    raw = str(scene or '').strip()
    if not raw:
        return {}

    # 短格式：fir={record_id}
    if raw.startswith('fir='):
        record_id = raw[4:].strip()
        record = get_family_invite_record(record_id)
        if not record:
            return {}
        family_role = str(record.get('family_role', '')).strip()
        family_type, relationship = '', ''
        if family_role in _FAMILY_ROLE_REVERSE_MAP:
            family_type, relationship = _FAMILY_ROLE_REVERSE_MAP[family_role]
        return {
            'invite_type': str(record.get('invite_type', '') or 'register_join').strip(),
            'inviter_uid': str(record.get('inviter_uid', '')).strip(),
            'anchor_uid': str(record.get('anchor_uid', '') or record.get('inviter_uid', '')).strip(),
            'family_id': str(record.get('family_id', '')).strip(),
            'family_type': family_type or str(record.get('family_type', '')).strip(),
            'relationship': relationship or str(record.get('role', '')).strip(),
            'family_role': family_role,
            'tmp_uid': str(record.get('tmp_uid', '')).strip(),
            'invite_secret': str(record.get('invite_secret', '')).strip(),
            'invite_code': str(record.get('invite_code', '')).strip(),
            'record_id': record_id,
        }

    # 兼容旧两种完整格式
    return parse_family_invite_scene(raw)


def parse_family_invite_scene(scene: str) -> Dict[str, Any]:
    """解析家庭邀请 scene 字符串（仅兼容旧两种完整格式，不查数据库）。

    支持两种格式：
    1. 新格式（key=value，分号分隔）：family_invite={inviter};family_id={family_id};family_role={family_role};invite_code={invite_code}
    2. 旧格式（冒号分隔）：family_invite:{inviter}:{family_id}:{family_type}:{role}

    返回 dict：{inviter_uid, family_id, family_type, relationship, family_role, invite_code}
    若解析失败返回空 dict。
    """
    raw = str(scene or '').strip()
    if not raw:
        return {}

    # 旧格式兜底：family_invite:{inviter}:{family_id}:{family_type}:{role}
    if raw.startswith('family_invite:'):
        parts = raw.split(':')
        if len(parts) >= 5 and parts[0] == 'family_invite':
            return {
                'inviter_uid': str(parts[1] or '').strip(),
                'family_id': str(parts[2] or '').strip(),
                'family_type': str(parts[3] or '').strip(),
                'relationship': str(parts[4] or '').strip(),
                'family_role': '',
                'invite_code': '',
            }
        return {}

    # 新格式：family_invite={inviter};family_id=...;family_role=...;invite_code=...
    if not raw.startswith('family_invite='):
        return {}

    fields = {}
    for kv in raw.split(';'):
        if '=' not in kv:
            continue
        k, v = kv.split('=', 1)
        fields[str(k).strip()] = str(v).strip()

    inviter_uid = fields.get('family_invite', '').strip()
    family_id = fields.get('family_id', '').strip()
    family_role = fields.get('family_role', '').strip()
    invite_code = fields.get('invite_code', '').strip()

    if not inviter_uid or not family_id:
        return {}

    # family_role 中文 → (family_type, relationship)
    family_type, relationship = '', ''
    if family_role in _FAMILY_ROLE_REVERSE_MAP:
        family_type, relationship = _FAMILY_ROLE_REVERSE_MAP[family_role]

    return {
        'inviter_uid': inviter_uid,
        'family_id': family_id,
        'family_type': family_type,
        'relationship': relationship,
        'family_role': family_role,
        'invite_code': invite_code,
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


# ══════════════════════════════════════════════════════════════════════════
#  USERINFO  CHANGE  FAMILY  VALIDATION
# ══════════════════════════════════════════════════════════════════════════

# 角色 → 中文标签 映射（用于校验失败提示）
_FAMILY_ROLE_LABEL_FOR_CHANGE_MAP = {
    ('parent', 'man'): '父亲',
    ('parent', 'woman'): '母亲',
    ('child', 'man'): '丈夫',
    ('child', 'woman'): '妻子',
}


def validate_userinfo_change_against_family(uid: str, next_userinfo: Dict[str, Any]) -> Dict[str, Any]:
    """edit_userinfo 改性别/生日时的家庭关系回环校验。

    遍历用户参与的所有 family_layer，模拟修改后是否仍满足所有关系约束：
    - 若 uid 在某 layer 的 parent_uids_list（父母/夫妻角色）：
      * 性别回环：next_userinfo.gender 与该 parent 位期望性别不同 → 禁止（角色错位）
      * 生日回环：与 co-parent 年龄差 ≤ ADD_FAMILY_SPOUSE_MAX_AGE_GAP；
        与每个 child 年龄差 ≥ ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP
    - 若 uid 在某 layer 的 child_uids_list（子女/兄弟姐妹角色）：
      * 性别回环：不校验（兄弟姐妹/子女不校验性别）
      * 生日回环：与每个 parent 年龄差 ≥ ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP；
        与每个 sibling（除自己）年龄差 ≤ ADD_FAMILY_SPOUSE_MAX_AGE_GAP

    返回：{'success': bool, 'message': str, 'data': {...}}
    """
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': True, 'message': '无 uid，跳过家庭关系校验', 'data': {}}

    next_birthday_str = str(next_userinfo.get('birthday', '') or '').strip()
    next_birthday = parse_flexible_date_tuple(next_birthday_str, use_period_end=False) if next_birthday_str else ()
    try:
        next_gender = int(next_userinfo.get('gender', next_userinfo.get('gender_index', 0)) or 0)
    except Exception:
        next_gender = 0

    collation = get_family_uid_collation_document(safe_uid)
    if not collation:
        # 无任何家庭关系，自由修改
        return {'success': True, 'message': '未参与任何家庭，无需校验', 'data': {}}

    parent_layer_ids = normalize_family_uid_list(collation.get('parent_layer_ids', []))
    child_layer_ids = normalize_family_uid_list(collation.get('child_layer_ids', []))
    all_layer_ids = [lid for lid in (parent_layer_ids + child_layer_ids) if lid]

    for layer_id in all_layer_ids:
        layer_doc = get_family_layer_document(layer_id)
        if not layer_doc:
            continue
        normalized = normalize_family_layer_members(layer_doc)
        parent_uids_list = normalized.get('parent_uids_list', [])[:2]
        child_uids_list = normalized.get('child_uids_list', [])
        is_parent_family = layer_id in parent_layer_ids

        # 判断 uid 在该 layer 中的角色
        parent_uids_str_list = [str(u or '').strip() for u in parent_uids_list]
        child_uids_str_list = [str(u or '').strip() for u in child_uids_list]
        uid_in_parent = safe_uid in parent_uids_str_list
        uid_in_child = safe_uid in child_uids_str_list

        if uid_in_parent:
            # 性别回环：parent 角色不能改性别（用户原话"已成为丈夫了不能改性别"）
            if next_gender != 0:
                parent_index = parent_uids_str_list.index(safe_uid)
                expected_gender = 1 if parent_index == 0 else 2  # [0]=男 [1]=女
                if next_gender != expected_gender:
                    role_key = ('parent' if is_parent_family else 'child', 'man' if parent_index == 0 else 'woman')
                    role_label = _FAMILY_ROLE_LABEL_FOR_CHANGE_MAP.get(role_key, '父母')
                    return {
                        'success': False,
                        'message': f'您已是某家庭的{role_label}，不能修改性别',
                        'data': {'block_reason': 'gender_locked_by_family_role', 'layer_id': layer_id},
                    }
            # 生日回环：用新生日校验
            if next_birthday:
                # 与 co-parent 年龄差 ≤ 30
                for co_parent_uid in parent_uids_list:
                    co_safe = str(co_parent_uid or '').strip()
                    if not co_safe or co_safe == safe_uid:
                        continue
                    co_birthday = parse_flexible_date_tuple(get_family_member_birthday(co_safe), use_period_end=False)
                    if not co_birthday:
                        continue
                    if is_more_than_years_apart(next_birthday, co_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP):
                        min_allowed = shift_birth_date_years(co_birthday, -ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                        max_allowed = shift_birth_date_years(co_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                        return {
                            'success': False,
                            'message': build_family_age_limit_message(
                                f'修改生日后与伴侣年龄差超过{ADD_FAMILY_SPOUSE_MAX_AGE_GAP}岁', min_allowed, max_allowed),
                            'data': {'block_reason': 'birthday_breaks_spouse_age_gap', 'layer_id': layer_id},
                        }
                # 与每个 child 年龄差 ≥ 14
                for child_uid in child_uids_list:
                    c_safe = str(child_uid or '').strip()
                    if not c_safe:
                        continue
                    c_birthday = parse_flexible_date_tuple(get_family_member_birthday(c_safe), use_period_end=False)
                    if not c_birthday:
                        continue
                    if not is_at_least_years_older(next_birthday, c_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP):
                        min_allowed = shift_birth_date_years(c_birthday, -ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP)
                        return {
                            'success': False,
                            'message': build_family_age_limit_message(
                                f'修改生日后父母必须比子女至少大{ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP}岁', min_allowed, ()),
                            'data': {'block_reason': 'birthday_breaks_parent_child_age_gap', 'layer_id': layer_id},
                        }
        elif uid_in_child:
            # 性别回环：child 角色不校验性别（兄弟姐妹/子女都不校验性别）
            # 生日回环：用新生日校验
            if next_birthday:
                # 与每个 parent 年龄差 ≥ 14（parent 比 child 大 14）
                for parent_uid in parent_uids_list:
                    p_safe = str(parent_uid or '').strip()
                    if not p_safe:
                        continue
                    p_birthday = parse_flexible_date_tuple(get_family_member_birthday(p_safe), use_period_end=False)
                    if not p_birthday:
                        continue
                    if not is_at_least_years_older(p_birthday, next_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP):
                        min_allowed = shift_birth_date_years(p_birthday, ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP)
                        return {
                            'success': False,
                            'message': build_family_age_limit_message(
                                f'修改生日后父母必须比子女至少大{ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP}岁', min_allowed, ()),
                            'data': {'block_reason': 'birthday_breaks_parent_child_age_gap', 'layer_id': layer_id},
                        }
                # 与每个 sibling（除自己）年龄差 ≤ 30
                sibling_uids = [str(u or '').strip() for u in child_uids_list if u and str(u or '').strip() != safe_uid]
                for sibling_uid in sibling_uids:
                    s_birthday = parse_flexible_date_tuple(get_family_member_birthday(sibling_uid), use_period_end=False)
                    if not s_birthday:
                        continue
                    if is_more_than_years_apart(next_birthday, s_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP):
                        min_allowed = shift_birth_date_years(s_birthday, -ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                        max_allowed = shift_birth_date_years(s_birthday, ADD_FAMILY_SPOUSE_MAX_AGE_GAP)
                        return {
                            'success': False,
                            'message': build_family_age_limit_message(
                                f'修改生日后与兄弟姐妹年龄差超过{ADD_FAMILY_SPOUSE_MAX_AGE_GAP}岁', min_allowed, max_allowed),
                            'data': {'block_reason': 'birthday_breaks_sibling_age_gap', 'layer_id': layer_id},
                        }
    return {'success': True, 'message': '家庭关系校验通过', 'data': {}}
