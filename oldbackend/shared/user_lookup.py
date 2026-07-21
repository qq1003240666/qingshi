from typing import Any, Dict

from utils.mongodb_utils import db_operator


def get_user_profile(uid: str) -> Dict[str, Any]:
    result = db_operator.find_one('user_profile', {'uid': str(uid or '').strip()})
    return result['data'] if result['success'] else {}


def get_tmp_user_profile(uid: str) -> Dict[str, Any]:
    result = db_operator.find_one('tmp_user_profile', {'uid': str(uid or '').strip()})
    return result['data'] if result['success'] else {}


def get_userinfo_by_uid(uid: str) -> Dict[str, Any]:
    userinfo = get_user_profile(uid)
    if userinfo:
        return userinfo
    tmp_userinfo = get_tmp_user_profile(uid)
    if tmp_userinfo:
        return tmp_userinfo
    return {}


def get_userinfo_by_phone(phone: str) -> Dict[str, Any]:
    result = db_operator.find_one('user_profile', {'phone': str(phone or '').strip()})
    if result['success'] and result['data']:
        return result['data']
    result = db_operator.find_one('tmp_user_profile', {'phone': str(phone or '').strip()})
    if result['success'] and result['data']:
        return result['data']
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
    safe_current_uid = str(current_uid or '').strip()
    manage_uids = [str(uid).strip() for uid in (result.get('manage_uids') or []) if str(uid).strip()]
    if safe_current_uid and (safe_current_uid == str(result.get('uid', '')).strip() or safe_current_uid in manage_uids):
        result['manage'] = True
        return result
    result.pop('manage_uids', None)
    return result


def can_manage_target_user(current_uid: str, target_uid: str) -> bool:
    safe_current_uid = str(current_uid or '').strip()
    safe_target_uid = str(target_uid or '').strip()
    if not safe_current_uid or not safe_target_uid:
        return False
    target_userinfo = get_userinfo_by_uid(safe_target_uid)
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
