"""
Career module service - 生涯业务逻辑。

依赖说明：
- organization 模块已迁移，组织生涯访问走 is_org_member / is_org_manager
- family 模块尚未迁移，家族隐私设置兜底：show_career=True, default_career=True（完全开放）
"""
from typing import Any, Dict, List, Optional

from config import CAREER_EVENT_CONTENT_PREVIEW_LIMIT
from shared.response import build_api_response
from shared.time_utils import (
    now_ts, format_time_text, parse_request_int_field, parse_flexible_date_tuple,
)
from shared.uid_utils import (
    generate_career_event_id, generate_message_id, ensure_existing_user_uid,
)
from shared.user_lookup import (
    get_userinfo_by_uid, can_manage_target_user,
)
from shared.auth_deps import ensure_experience_user_action_allowed
from shared.audit_trigger import audit_text_fields_before_save
from shared.file_lifecycle import (
    batch_set_upload_files_usage_status, cleanup_upload_files_and_release_quota,
    build_upload_file_status_query,
)
from modules.message.builders import (
    build_event_participant_invite_message,
    create_event_invite_messages,
)
from modules.organization.service import is_org_member, is_org_manager
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('CAREER')


# ------------------------------------------------------------------
# 目标解析
# ------------------------------------------------------------------
def resolve_career_target(request_data: Dict[str, Any], current_uid: str = '') -> Dict[str, str]:
    safe_of_type = str(request_data.get('of_type') or request_data.get('type') or '').strip().lower()
    safe_org_id = str(request_data.get('org_id') or '').strip()
    if safe_of_type == 'organization' or safe_org_id.startswith('org_'):
        return {'of_type': 'organization', 'of_id': safe_org_id}
    safe_uid = get_career_target_uid(request_data, current_uid)
    return {'of_type': 'user', 'of_id': safe_uid}


def get_career_target_uid(request_data: Dict[str, Any], current_uid: str = '') -> str:
    for field_name in ['uid', 'get_uid', 'id', 'of_uid']:
        safe_value = str(request_data.get(field_name, '')).strip()
        if safe_value:
            return safe_value
    return str(current_uid or '').strip()


# ------------------------------------------------------------------
# 访问控制（organization 模块已迁移；family 模块未迁移，做兜底）
# ------------------------------------------------------------------
def can_access_career_target(current_uid: str, of_type: str, of_id: str, require_manage: bool = False) -> bool:
    safe_current_uid = str(current_uid or '').strip()
    safe_of_type = str(of_type or 'user').strip().lower() or 'user'
    safe_of_id = str(of_id or '').strip()
    if not safe_current_uid or not safe_of_id:
        return False
    if safe_of_type == 'organization':
        # 组织生涯：require_manage 走 is_org_manager，否则 is_org_member
        return is_org_manager(safe_current_uid, safe_of_id) if require_manage else is_org_member(safe_current_uid, safe_of_id)
    return can_manage_target_user(safe_current_uid, safe_of_id) if require_manage else True


def can_manage_career_target(current_uid: str, target_uid: str) -> bool:
    """
    统一判定当前用户是否有权管理目标生涯归属，按目标 ID 前缀区分档案集合：
    - `org_` 开头 → org_profile，校验当前用户是否在 manage_uids 中
    - `2` 开头   → tmp_user_profile（虚拟用户），校验 manage_uids
    - 其他（含 `1` 开头正式用户）→ user_profile，校验 manage_uids
    - 目标即本人时直接放行
    """
    safe_current_uid = str(current_uid or '').strip()
    safe_target_uid = str(target_uid or '').strip()
    if not safe_current_uid or not safe_target_uid:
        return False
    if safe_target_uid == safe_current_uid:
        return True
    if safe_target_uid.startswith('org_'):
        return is_org_manager(safe_current_uid, safe_target_uid)
    return can_manage_target_user(safe_current_uid, safe_target_uid)


def resolve_user_career_access(current_uid: str, target_uid: str) -> Dict[str, Any]:
    """
    判断 current_uid 对 target_uid 个人生涯的访问方式。
    family 模块未迁移，默认完全开放（show_career=True, default_career=True）。
    """
    safe_current = str(current_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    if not safe_target:
        return {'mode': 'denied', 'share_id': '', 'message': '缺少目标用户'}
    if safe_current == safe_target or can_manage_target_user(safe_current, safe_target):
        return {'mode': 'manage', 'share_id': '', 'message': ''}
    # family 模块未迁移，兜底为完全开放
    return {'mode': 'full', 'share_id': '', 'message': ''}


def get_shared_career_event_ids(share_id: str) -> list:
    safe_share_id = str(share_id or '').strip()
    if not safe_share_id:
        return []
    share_result = db_operator.find_one('share_career', {'share_id': safe_share_id})
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return []
    return [str(item).strip() for item in (share.get('event_ids') or []) if str(item).strip()]


# ------------------------------------------------------------------
# 时间轴文档
# ------------------------------------------------------------------
def get_career_timeline_document(target_uid: str, of_type: str = 'user', of_id: str = '') -> Dict[str, Any]:
    safe_of_type = str(of_type or 'user').strip().lower() or 'user'
    safe_of_id = str(of_id or target_uid or '').strip()
    if safe_of_type == 'organization':
        result = db_operator.find_one('career_timeline', {'of_type': 'organization', 'of_id': safe_of_id})
        if result['success'] and result['data']:
            return result['data']
        return {}
    result = db_operator.find_one('career_timeline', {'uid': str(target_uid or safe_of_id).strip()})
    if result['success'] and result['data']:
        return result['data']
    result = db_operator.find_one('career_timeline', {'of_type': 'user', 'of_id': str(target_uid or safe_of_id).strip()})
    if result['success'] and result['data']:
        return result['data']
    return {}


def ensure_career_timeline_document(target_uid: str, of_type: str = 'user', of_id: str = '') -> Dict[str, Any]:
    safe_of_type = str(of_type or 'user').strip().lower() or 'user'
    safe_of_id = str(of_id or target_uid or '').strip()
    if safe_of_type == 'organization':
        if not safe_of_id:
            return {}
        timeline_document = get_career_timeline_document('', 'organization', safe_of_id)
        if timeline_document:
            return timeline_document
        db_operator.update_one('career_timeline', {'of_type': 'organization', 'of_id': safe_of_id}, {'uid': safe_of_id, 'of_type': 'organization', 'of_id': safe_of_id, 'event_list': []}, upsert=True, use_set=True)
        return get_career_timeline_document('', 'organization', safe_of_id)
    safe_uid = ensure_existing_user_uid(target_uid)
    if not safe_uid:
        return {}
    timeline_document = get_career_timeline_document(safe_uid, 'user', safe_uid)
    if timeline_document:
        return timeline_document
    db_operator.update_one('career_timeline', {'uid': safe_uid}, {'uid': safe_uid, 'of_type': 'user', 'of_id': safe_uid, 'event_list': []}, upsert=True, use_set=True)
    return get_career_timeline_document(safe_uid, 'user', safe_uid)


# ------------------------------------------------------------------
# 事件链接项 & 隐私过滤
# ------------------------------------------------------------------
def get_career_event_link_item(target_uid: str, event_id: str, of_type: str = 'user', of_id: str = '') -> Dict[str, Any]:
    timeline_document = get_career_timeline_document(target_uid, of_type, of_id)
    event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
    for item in event_list:
        if isinstance(item, dict) and str(item.get('event_id', '')).strip() == str(event_id or '').strip():
            return item
    return {}


def can_view_career_event_link_item(current_uid: str, target_uid: str, career_link_item: Dict[str, Any], of_type: str = 'user', of_id: str = '') -> bool:
    if not isinstance(career_link_item, dict):
        return False
    safe_of_type = str(of_type or 'user').strip().lower() or 'user'
    safe_of_id = str(of_id or target_uid or '').strip()
    safe_current_uid = str(current_uid or '').strip()
    privacy_setting = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
    if safe_of_type == 'organization':
        # 组织生涯：all 可见；其他仅组织管理者可见
        if privacy_setting == 'all':
            return True
        if not safe_current_uid:
            return False
        return is_org_manager(safe_current_uid, safe_of_id)
    safe_target_uid = str(target_uid or '').strip()
    if privacy_setting == 'all':
        return True
    if not safe_current_uid:
        return False
    if safe_current_uid == safe_target_uid:
        return True
    if privacy_setting == 'private':
        return can_manage_target_user(safe_current_uid, safe_target_uid)
    if privacy_setting == 'selected':
        designated_uid_list = [str(item).strip() for item in (career_link_item.get('designated_uid') or []) if str(item).strip()]
        if safe_current_uid in designated_uid_list:
            return True
        return can_manage_target_user(safe_current_uid, safe_target_uid)
    return True


def filter_career_event_link_list_by_permission(event_list: Any, current_uid: str, target_uid: str, of_type: str = 'user', of_id: str = '') -> list:
    if not isinstance(event_list, list):
        return []
    filtered_list = []
    for item in event_list:
        if not isinstance(item, dict):
            continue
        if can_view_career_event_link_item(current_uid, target_uid, item, of_type, of_id):
            filtered_list.append(item)
    return filtered_list


def replace_career_event_link_item(event_list: Any, event_id: str, next_item: Dict[str, Any]) -> list:
    if not isinstance(event_list, list):
        return []
    result = []
    for item in event_list:
        if isinstance(item, dict) and str(item.get('event_id', '')).strip() == str(event_id or '').strip():
            result.append(next_item)
        else:
            result.append(item)
    return result


def build_career_link_item(event_document: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'event_id': str(event_document.get('event_id', '')).strip(),
        'privacy_setting': 'all',
        'designated_uid': []
    }


def remove_career_event_link(event_list: Any, event_id: str) -> list:
    if not isinstance(event_list, list):
        return []
    return [item for item in event_list if isinstance(item, dict) and str(item.get('event_id', '')).strip() != str(event_id or '').strip()]


# ------------------------------------------------------------------
# 内容预览 & 事件列表构建
# ------------------------------------------------------------------
def resolve_career_content_preview_limit(content_preview_limit: Any = None) -> int:
    parsed_limit = parse_request_int_field(content_preview_limit, default=CAREER_EVENT_CONTENT_PREVIEW_LIMIT)
    if parsed_limit is None or parsed_limit <= 0:
        return CAREER_EVENT_CONTENT_PREVIEW_LIMIT
    return min(parsed_limit, 5000)


def build_career_event_summary_for_list(event_document: Dict[str, Any], content_preview_limit: Any = None) -> Dict[str, Any]:
    result = dict(event_document) if isinstance(event_document, dict) else {}
    preview_limit = resolve_career_content_preview_limit(content_preview_limit)
    content_text = str(result.get('content', '') or '')
    if len(content_text) > preview_limit:
        result['content'] = content_text[:preview_limit]
        result['content_truncated'] = True
        result['content_full_length'] = len(content_text)
    else:
        result['content_truncated'] = False
    return result


def sanitize_career_media_list_for_output(media_list: Any, target_uid: str = '') -> list:
    result = []
    existed_upload_file_ids = set()
    for item in media_list or []:
        item_data = item if isinstance(item, dict) else {}
        upload_file_id = str(item_data.get('upload_file_id', '')).strip()
        if not upload_file_id or upload_file_id in existed_upload_file_ids:
            continue
        existed_upload_file_ids.add(upload_file_id)
        result.append({
            'upload_file_id': upload_file_id,
            'url': str(item_data.get('url', '')).strip(),
            'content_type': str(item_data.get('content_type', '')).strip().lower(),
            'media_type': str(item_data.get('media_type', '')).strip().lower(),
        })
    return result


def build_career_event_list_from_link_items(career_link_list: Any, current_uid: str, target_uid: str, of_type: str = 'user', of_id: str = '', content_preview_limit: Any = None, apply_privacy_filter: bool = True) -> List[Dict[str, Any]]:
    if not isinstance(career_link_list, list) or not career_link_list:
        return []
    event_id_list = [str(item.get('event_id', '')).strip() for item in career_link_list if isinstance(item, dict) and str(item.get('event_id', '')).strip()]
    if not event_id_list:
        return []
    collection = db_operator.get_collection('career_events')
    if collection is None:
        return []
    document_list = list(collection.find({'event_id': {'$in': event_id_list}}))
    event_list = []
    for item in document_list:
        if not isinstance(item, dict):
            continue
        item.pop('_id', None)
        event_of_type = str(item.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(item.get('of_id', item.get('of_uid', ''))).strip() or str(item.get('of_uid', '')).strip()
        career_link_item = get_career_event_link_item(str(item.get('of_uid', '')).strip(), str(item.get('event_id', '')).strip(), event_of_type, event_of_id)
        if apply_privacy_filter and career_link_item and not can_view_career_event_link_item(current_uid, target_uid, career_link_item, event_of_type, event_of_id):
            continue
        if career_link_item:
            item['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
            item['designated_uid'] = [str(uid).strip() for uid in (career_link_item.get('designated_uid') or []) if str(uid).strip()]
        item = build_career_event_summary_for_list(item, content_preview_limit=content_preview_limit)
        item['media_list'] = sanitize_career_media_list_for_output(item.get('media_list', []), str(item.get('of_uid', '')).strip())
        event_list.append(item)
    event_list.sort(key=lambda item: event_id_list.index(str(item.get('event_id', '')).strip()) if str(item.get('event_id', '')).strip() in event_id_list else 999999)
    return event_list


# ------------------------------------------------------------------
# 事件 payload 规范化 & 媒体校验（add/edit 事件用）
# ------------------------------------------------------------------
def normalize_career_media_list(media_list: Any) -> list:
    if not isinstance(media_list, list):
        return []
    result = []
    for item in media_list:
        if not isinstance(item, dict):
            continue
        upload_file_id = str(item.get('upload_file_id', '')).strip()
        url = str(item.get('url', '')).strip()
        if not upload_file_id or not url:
            continue
        content_type = str(item.get('content_type', '')).strip().lower()
        result.append({'upload_file_id': upload_file_id, 'url': url, 'content_type': content_type})
    return result


def normalize_career_uid_list(uid_list: Any) -> list:
    if not isinstance(uid_list, list):
        return []
    return [str(item).strip() for item in uid_list if str(item).strip()]


def normalize_career_event_location(location_data: Any) -> Dict[str, Any]:
    location_document = location_data if isinstance(location_data, dict) else {}
    location_name = str(location_document.get('name', '')).strip()
    location_address = str(location_document.get('address', '')).strip()
    try:
        latitude = float(location_document.get('latitude', 0) or 0)
        longitude = float(location_document.get('longitude', 0) or 0)
    except (TypeError, ValueError):
        return {}
    if not location_name and not location_address:
        return {}
    if abs(latitude) > 90 or abs(longitude) > 180:
        return {}
    return {'name': location_name, 'address': location_address, 'latitude': latitude, 'longitude': longitude}


def validate_career_media_assets(target_uid: str, media_list: Any) -> Dict[str, Any]:
    if not isinstance(media_list, list):
        return {'success': True, 'message': '生涯媒体校验通过', 'data': {'media_list': []}}
    validated_media_list = []
    existed_upload_file_ids = set()
    safe_target_uid = str(target_uid or '').strip()
    for media_item in media_list:
        item_data = media_item if isinstance(media_item, dict) else {}
        upload_file_id = str(item_data.get('upload_file_id', '')).strip()
        if not upload_file_id or upload_file_id in existed_upload_file_ids:
            return {'success': False, 'message': '生涯媒体缺少有效 upload_file_id', 'data': {}}
        upload_file_result = db_operator.find_one('upload_files', {'upload_file_id': upload_file_id, 'biz_type': 'career_media', 'of_uid': safe_target_uid})
        if not upload_file_result['success']:
            return {'success': False, 'message': '查询生涯媒体资源失败', 'data': {}}
        upload_file_document = upload_file_result['data'] or {}
        if not upload_file_document:
            return {'success': False, 'message': '存在无效的生涯媒体资源', 'data': {}}
        request_url = str(item_data.get('url', '')).strip()
        asset_url = str(upload_file_document.get('url', '')).strip()
        if request_url and asset_url and request_url != asset_url:
            return {'success': False, 'message': '生涯媒体地址与上传记录不一致', 'data': {}}
        existed_upload_file_ids.add(upload_file_id)
        validated_media_list.append({'upload_file_id': upload_file_id, 'url': asset_url, 'content_type': str(upload_file_document.get('content_type', '')).strip().lower(), 'file_size': int(upload_file_document.get('file_size', 0) or 0)})
    return {'success': True, 'message': '生涯媒体校验通过', 'data': {'media_list': validated_media_list}}


def normalize_career_event_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
    title = str(request_data.get('title', '')).strip()
    start_date = str(request_data.get('start_date', '')).strip()
    if not title:
        return {'success': False, 'message': '缺少标题', 'data': {}}
    if not start_date:
        return {'success': False, 'message': '缺少开始时间', 'data': {}}
    return {
        'success': True,
        'data': {
            'title': title,
            'content': str(request_data.get('content', '')).strip(),
            'location': normalize_career_event_location(request_data.get('location', {})),
            'start_date': start_date,
            'end_date': str(request_data.get('end_date', '')).strip(),
            'is_Stage': bool(request_data.get('is_Stage', False)),
            'event_tag': str(request_data.get('event_tag', '') or 'record').strip() or 'record',
            'share_uids': normalize_career_uid_list(request_data.get('share_uids', [])),
            'invite_uids': normalize_career_uid_list(request_data.get('invite_uids', [])),
            'media_list': normalize_career_media_list(request_data.get('media_list', []))
        }
    }


def build_career_event_document(event_id: str, current_uid: str, target_uid: str, normalized_data: Dict[str, Any], created_at_text: str) -> Dict[str, Any]:
    return {
        'event_id': event_id,
        'uid': str(current_uid or '').strip(),
        'of_type': str(normalized_data.get('of_type', 'user')).strip() or 'user',
        'of_id': str(normalized_data.get('of_id', target_uid)).strip() or str(target_uid or '').strip(),
        'of_uid': str(target_uid or '').strip(),
        'title': normalized_data.get('title', ''),
        'content': normalized_data.get('content', ''),
        'location': normalized_data.get('location', {}),
        'media_list': normalized_data.get('media_list', []),
        'is_Stage': bool(normalized_data.get('is_Stage', False)),
        'start_date': normalized_data.get('start_date', ''),
        'end_date': normalized_data.get('end_date', ''),
        'share_uids': normalized_data.get('share_uids', []),
        'invite_uids': normalized_data.get('invite_uids', []),
        'event_tag': normalized_data.get('event_tag', 'record'),
        'created_at': created_at_text
    }


def cleanup_career_event_media(media_list: Any, target_uid: str) -> None:
    if not isinstance(media_list, list):
        return
    for media_item in media_list:
        if not isinstance(media_item, dict):
            continue
        upload_file_id = str(media_item.get('upload_file_id', '')).strip()
        if not upload_file_id:
            continue
        cleanup_upload_files_and_release_quota([upload_file_id])


# ------------------------------------------------------------------
# 共同经历邀请（event_participant_invite）
# ------------------------------------------------------------------

def validate_event_invitee_date_range(event_document: Dict[str, Any], invite_uid_list: Any) -> Dict[str, Any]:
    """校验被邀请人的存在日期是否覆盖事件时间范围"""
    invite_uids = [str(item).strip() for item in (invite_uid_list or []) if str(item).strip()]
    if not invite_uids:
        return {'success': True, 'invalid_users': []}
    event_start = parse_flexible_date_tuple(str(event_document.get('start_date', '')).strip(), use_period_end=False)
    event_end = parse_flexible_date_tuple(str(event_document.get('end_date', '')).strip(), use_period_end=True) or event_start
    if not event_start:
        return {'success': True, 'invalid_users': []}
    now_date = parse_flexible_date_tuple(format_time_text()[:10], use_period_end=True)
    invalid_user_list = []
    for invite_uid in invite_uids:
        userinfo = get_userinfo_by_uid(invite_uid)
        if not userinfo:
            invalid_user_list.append({'uid': invite_uid, 'name': invite_uid})
            continue
        birthday = parse_flexible_date_tuple(str(userinfo.get('birthday', '')).strip(), use_period_end=False)
        deathday = parse_flexible_date_tuple(str(userinfo.get('deathday', '')).strip(), use_period_end=True) or now_date
        if not birthday:
            invalid_user_list.append({'uid': invite_uid, 'name': str(userinfo.get('nickname') or userinfo.get('username') or invite_uid).strip() or invite_uid})
            continue
        if event_start < birthday or (event_end and deathday and event_end > deathday):
            invalid_user_list.append({'uid': invite_uid, 'name': str(userinfo.get('nickname') or userinfo.get('username') or invite_uid).strip() or invite_uid})
    if invalid_user_list:
        invalid_names = '、'.join([item['name'] for item in invalid_user_list if item.get('name')])
        return {'success': False, 'invalid_users': invalid_user_list, 'message': f'{invalid_names} 的存在日期不符合，无法为其添加对应经历'}
    return {'success': True, 'invalid_users': []}


def add_invite_uids_to_event(event_id: str, next_invite_uids: Any) -> Dict[str, Any]:
    """将邀请人 uid 追加到 career_events.invite_uids"""
    safe_event_id = str(event_id or '').strip()
    event_result = db_operator.find_one('career_events', {'event_id': safe_event_id})
    if not event_result['success']:
        return {'success': False, 'message': '查询事件失败', 'data': {}}
    event_document = event_result['data'] or {}
    if not event_document:
        return {'success': False, 'message': '事件不存在', 'data': {}}
    invite_uids = [str(item).strip() for item in (event_document.get('invite_uids') or []) if str(item).strip()]
    share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
    safe_next = [str(item).strip() for item in (next_invite_uids or []) if str(item).strip()]
    merged_invite_uids = invite_uids + [uid for uid in safe_next if uid not in invite_uids and uid not in share_uids]
    update_result = db_operator.update_one('career_events', {'event_id': safe_event_id}, {'invite_uids': merged_invite_uids}, upsert=False, use_set=True)
    if not update_result['success']:
        return {'success': False, 'message': '更新邀请列表失败', 'data': {}}
    return {'success': True, 'message': '更新邀请列表成功', 'data': {'invite_uids': merged_invite_uids, 'event_document': event_document}}


# 事件参与邀请消息构建已迁移至 modules.message.builders.career_event_invite
# build_event_participant_invite_message / create_event_invite_messages 通过顶部 import 引入


def apply_event_participant_invite_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """
    事件参与邀请审批通过时的业务执行：
    - 从 invite_uids 移除目标用户
    - 若同意则追加到 share_uids，并将事件加入目标用户生涯
    """
    payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
    event_id = str(payload.get('event_id', '')).strip()
    target_uid = str(payload.get('target_uid', '')).strip()
    if not event_id or not target_uid:
        return {'success': False, 'message': '消息 payload 缺少 event_id 或 target_uid', 'data': {'executed_status': False}}
    event_result = db_operator.find_one('career_events', {'event_id': event_id})
    if not event_result['success']:
        return {'success': False, 'message': '查询事件失败', 'data': {'executed_status': False}}
    event_document = event_result['data'] or {}
    if not event_document:
        return {'success': False, 'message': '事件不存在', 'data': {'executed_status': False}}
    share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
    invite_uids = [str(item).strip() for item in (event_document.get('invite_uids') or []) if str(item).strip()]
    invite_uids = [uid for uid in invite_uids if uid != target_uid]
    if approved and target_uid not in share_uids:
        share_uids.append(target_uid)
    update_result = db_operator.update_one('career_events', {'event_id': event_id}, {'share_uids': share_uids, 'invite_uids': invite_uids}, upsert=False, use_set=True)
    if not update_result['success']:
        return {'success': False, 'message': '更新事件共同经历人失败', 'data': {'executed_status': False}}
    if approved:
        invitee_timeline = ensure_career_timeline_document(target_uid)
        invitee_event_list = invitee_timeline.get('event_list', []) if isinstance(invitee_timeline.get('event_list'), list) else []
        if not any(isinstance(item, dict) and str(item.get('event_id', '')).strip() == event_id for item in invitee_event_list):
            invitee_event_list = list(invitee_event_list) + [build_career_link_item(event_document)]
            db_operator.update_one('career_timeline', {'uid': target_uid}, {'event_list': invitee_event_list}, upsert=False, use_set=True)
    return {'success': True, 'message': '共同经历邀请处理成功', 'data': {'executed_status': True}}
