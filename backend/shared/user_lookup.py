from typing import Any, Dict, List

from shared.uid_utils import is_normal_user_uid, is_tmp_user_uid
from utils.mongodb_utils import db_operator


# 邀请相关字段白名单：仅在处理邀请/替换邀请功能时才需要返回
INVITE_RELATED_FIELDS = {
    'invite_info',
    'replace_invite_qrcode',
    'replace_invite_scene',
    'replace_invite_page',
    'replace_invite_updated_at',
    'invite_code',
    'invite_count',
    'total_quota_granted',
}


def _strip_invite_fields(userinfo: Dict[str, Any]) -> Dict[str, Any]:
    """从用户文档中剔除邀请相关字段"""
    if not isinstance(userinfo, dict) or not userinfo:
        return userinfo
    return {key: value for key, value in userinfo.items() if key not in INVITE_RELATED_FIELDS}


def get_user_profile(uid: str, include_invite_fields: bool = False) -> Dict[str, Any]:
    result = db_operator.find_one('user_profile', {'uid': str(uid or '').strip()})
    userinfo = result['data'] if result['success'] else {}
    return userinfo if include_invite_fields else _strip_invite_fields(userinfo)


def get_tmp_user_profile(uid: str, include_invite_fields: bool = False) -> Dict[str, Any]:
    result = db_operator.find_one('tmp_user_profile', {'uid': str(uid or '').strip()})
    userinfo = result['data'] if result['success'] else {}
    return userinfo if include_invite_fields else _strip_invite_fields(userinfo)


def get_userinfo_by_uid(uid: str, include_invite_fields: bool = False) -> Dict[str, Any]:
    userinfo = get_user_profile(uid, include_invite_fields=include_invite_fields)
    if userinfo:
        return userinfo
    tmp_userinfo = get_tmp_user_profile(uid, include_invite_fields=include_invite_fields)
    if tmp_userinfo:
        return tmp_userinfo
    return {}


def get_userinfos_by_uids(uids: List[str]) -> Dict[str, Dict[str, Any]]:
    """批量查询用户信息（user_profile 优先，缺失的再从 tmp_user_profile 补齐）

    返回 {uid: userinfo}，一次查询可替代 N 次单条查询，供族谱称谓批量计算使用。
    """
    safe_uids = [str(uid or '').strip() for uid in (uids or []) if str(uid or '').strip()]
    if not safe_uids:
        return {}
    result_map: Dict[str, Dict[str, Any]] = {}
    for collection_name in ('user_profile', 'tmp_user_profile'):
        query = {'uid': {'$in': [uid for uid in safe_uids if uid not in result_map]}}
        if not query['uid']['$in']:
            break
        query_result = db_operator.find_many(collection_name, query)
        for document in (query_result.get('data') or []):
            if not isinstance(document, dict):
                continue
            uid = str(document.get('uid', '')).strip()
            if uid and uid not in result_map:
                result_map[uid] = document
    return result_map


def get_userinfo_by_phone(phone: str, include_invite_fields: bool = False) -> Dict[str, Any]:
    result = db_operator.find_one('user_profile', {'phone': str(phone or '').strip()})
    if result['success'] and result['data']:
        return result['data'] if include_invite_fields else _strip_invite_fields(result['data'])
    result = db_operator.find_one('tmp_user_profile', {'phone': str(phone or '').strip()})
    if result['success'] and result['data']:
        return result['data'] if include_invite_fields else _strip_invite_fields(result['data'])
    return {}


def get_user_auth_by_field(field_name: str, field_value: str) -> Dict[str, Any]:
    result = db_operator.find_one('user_auth', {str(field_name or '').strip(): str(field_value or '').strip()})
    return result['data'] if result['success'] else {}


def get_user_auth_by_uid(uid: str) -> Dict[str, Any]:
    return get_user_auth_by_field('uid', uid)


def update_user_login_time(uid: str) -> Dict[str, Any]:
    from shared.time_utils import format_time_text
    return db_operator.update_one('user_auth', {'uid': str(uid or '').strip()}, {'last_login_at': format_time_text()}, upsert=False, use_set=True)


def format_userinfo_manage_data(userinfo: Dict[str, Any], current_uid: str = '') -> Dict[str, Any]:
    if not isinstance(userinfo, dict) or not userinfo:
        return {}
    result = dict(userinfo)
    # 对外返回时统一剔除邀请相关字段，避免泄漏 base64 二维码等敏感数据
    for field in INVITE_RELATED_FIELDS:
        result.pop(field, None)
    safe_current_uid = str(current_uid or '').strip()
    manage_uids = [str(uid).strip() for uid in (result.get('manage_uids') or []) if str(uid).strip()]
    if safe_current_uid and (safe_current_uid == str(result.get('uid', '')).strip() or safe_current_uid in manage_uids):
        result['manage'] = True
        return result
    result.pop('manage_uids', None)
    # 手机号仅本人或代管者可见：非本人/非代管一律剔除，防止任意登录用户通过 uid/手机号查询拿到他人手机号
    result.pop('phone', None)
    return result


def get_profile_by_uid_prefix(uid: str, include_invite_fields: bool = False) -> Dict[str, Any]:
    """按 uid 前缀定位用户档案：1 开头 → user_profile；2 开头 → tmp_user_profile；其他按正式/虚拟顺序回退"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {}
    if is_normal_user_uid(safe_uid):
        return get_user_profile(safe_uid, include_invite_fields=include_invite_fields)
    if is_tmp_user_uid(safe_uid):
        return get_tmp_user_profile(safe_uid, include_invite_fields=include_invite_fields)
    return get_userinfo_by_uid(safe_uid, include_invite_fields=include_invite_fields)


def can_manage_target_user(current_uid: str, target_uid: str) -> bool:
    safe_current_uid = str(current_uid or '').strip()
    safe_target_uid = str(target_uid or '').strip()
    if not safe_current_uid or not safe_target_uid:
        return False
    target_userinfo = get_profile_by_uid_prefix(safe_target_uid)
    if not target_userinfo:
        return False
    manage_uids = [str(uid).strip() for uid in (target_userinfo.get('manage_uids') or []) if str(uid).strip()]
    return safe_current_uid in manage_uids


def ensure_existing_user_uid(uid: str) -> str:
    from shared.uid_utils import is_valid_user_uid
    safe_uid = str(uid or '').strip()
    if not safe_uid or not is_valid_user_uid(safe_uid):
        return ''
    return safe_uid if get_userinfo_by_uid(safe_uid) else ''
