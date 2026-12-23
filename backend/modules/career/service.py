"""
Career module service - 生涯业务逻辑。

依赖说明：
- organization 模块已迁移，组织生涯访问走 is_org_member / is_org_manager
- family 模块尚未迁移，家族隐私设置兜底：show_career=True, default_career=True（完全开放）
"""
from typing import Any, Dict, List, Optional
import datetime
import re

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from config import CAREER_EVENT_CONTENT_PREVIEW_LIMIT
from shared.response import build_api_response
from shared.time_utils import (
    now_ts, format_time_text, parse_request_int_field, parse_flexible_date_tuple,
)
from shared.uid_utils import (
    generate_career_event_id, generate_career_event_comment_id,
    generate_message_id, ensure_existing_user_uid,
)
from shared.user_lookup import (
    get_userinfo_by_uid, get_userinfos_by_uids, can_manage_target_user,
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
from modules.organization.service import is_org_member, is_org_manager, get_org_profile
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('CAREER')


# ------------------------------------------------------------------
# 目标解析
# ------------------------------------------------------------------
def resolve_career_target(request_data: Dict[str, Any], current_uid: str = '') -> Dict[str, str]:
    safe_of_type = str(request_data.get('of_type') or request_data.get('type') or '').strip().lower()
    safe_org_id = str(request_data.get('org_id') or '').strip()
    # 个人生涯从组织成员入口进入时也携带 org_id，显式 type=user 时必须保持个人目标
    if safe_of_type == 'organization' or (safe_of_type != 'user' and safe_org_id.startswith('org_')):
        return {'of_type': 'organization', 'of_id': safe_org_id}
    safe_uid = get_career_target_uid(request_data, current_uid)
    return {'of_type': 'user', 'of_id': safe_uid}


def get_career_target_uid(request_data: Dict[str, Any], current_uid: str = '') -> str:
    for field_name in ['of_id', 'uid', 'target_uid', 'targetUid', 'get_uid', 'id', 'of_uid']:
        safe_value = str(request_data.get(field_name, '')).strip()
        if safe_value:
            return safe_value
    return str(current_uid or '').strip()


# ------------------------------------------------------------------
# 访问控制（organization 模块已迁移；family 模块未迁移，做兜底）
# ------------------------------------------------------------------
def resolve_org_career_visibility_access(current_uid: str, org_id: str) -> Dict[str, Any]:
    """
    按组织级隐私（career_visibility）判定能否查看组织的生涯/组织事件。

    - public（默认）：登录用户即可查看，与是否为组织成员无关
    - members_only：组织成员、组织管理员
    - manage_only ：仅组织管理员

    注意：searchable 只控制组织是否出现在陌生人搜索结果中，不影响生涯读取。
    """
    safe_current_uid = str(current_uid or '').strip()
    safe_org_id = str(org_id or '').strip()
    if not safe_org_id:
        return {'allowed': False, 'message': '缺少组织编号', 'visibility': ''}
    org_profile = get_org_profile(safe_org_id) or {}
    visibility = str(org_profile.get('career_visibility') or 'public').strip() or 'public'
    if visibility == 'public':
        return {'allowed': True, 'message': '', 'visibility': visibility}
    if not safe_current_uid:
        return {'allowed': False, 'message': '请先登录后查看该组织生涯', 'visibility': visibility}
    if is_org_manager(safe_current_uid, safe_org_id):
        return {'allowed': True, 'message': '', 'visibility': visibility}
    if visibility == 'manage_only':
        return {'allowed': False, 'message': '该组织生涯仅管理员可见', 'visibility': visibility}
    if is_org_member(safe_current_uid, safe_org_id):
        return {'allowed': True, 'message': '', 'visibility': visibility}
    return {'allowed': False, 'message': '该组织生涯仅组织成员可见', 'visibility': visibility}


def can_access_career_target(current_uid: str, of_type: str, of_id: str, require_manage: bool = False) -> bool:
    safe_current_uid = str(current_uid or '').strip()
    safe_of_type = str(of_type or 'user').strip().lower() or 'user'
    safe_of_id = str(of_id or '').strip()
    if not safe_current_uid or not safe_of_id:
        return False
    if safe_of_type == 'organization':
        # 管理操作（新增/编辑/删除事件、创建分享）始终要求组织管理员
        if require_manage:
            return is_org_manager(safe_current_uid, safe_of_id)
        return resolve_org_career_visibility_access(safe_current_uid, safe_of_id)['allowed']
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


def resolve_user_career_access(current_uid: str, target_uid: str, entry: str = '', org_id: str = '') -> Dict[str, Any]:
    """
    判断 current_uid 对 target_uid 个人生涯的访问方式。

    访问入口 entry 决定走哪个模块的隐私链：
    - entry='family' → 调 familytree.resolve_family_career_access（族谱隐私）
    - entry='org'    → 调 organization.resolve_org_career_access（组织隐私，需 org_id）
    - 无 entry       → 仅本人或替身管理员（manage_uids）可进，其余 denied（带提示）

    返回 {'mode': 'manage'|'full'|'shared'|'denied', 'share_id': str, 'message': str}
    """
    safe_current = str(current_uid or '').strip()
    safe_target = str(target_uid or '').strip()
    safe_entry = str(entry or '').strip().lower()
    safe_org_id = str(org_id or '').strip()
    if not safe_target:
        return {'mode': 'denied', 'share_id': '', 'message': '缺少目标用户'}
    # ① 本人 / 替身管理员 → 直接 manage（不需要 entry）
    if safe_current == safe_target or can_manage_target_user(safe_current, safe_target):
        return {'mode': 'manage', 'share_id': '', 'message': ''}
    # ② entry='family' → 族谱隐私链
    if safe_entry == 'family':
        from modules.familytree.service import resolve_family_career_access
        return resolve_family_career_access(safe_current, safe_target)
    # ③ entry='org' → 组织隐私链
    if safe_entry == 'org':
        from modules.organization.service import resolve_org_career_access
        if not safe_org_id:
            return {'mode': 'denied', 'share_id': '', 'message': '组织入口缺少 org_id 参数'}
        return resolve_org_career_access(safe_current, safe_target, safe_org_id)
    # ④ 无 entry → 若目标设置了「默认分享」，按该分享只读查看（好友/陌生人搜索场景）
    default_share_result = db_operator.find_many(
        'share_career',
        {'uid': safe_target, 'is_default': True},
        sort=[('updated_at', -1)],
        limit=1,
    )
    default_shares = default_share_result.get('data') or []
    if default_shares:
        default_share = default_shares[0] or {}
        default_share_id = str(default_share.get('share_id', '')).strip()
        if default_share_id:
            return {'mode': 'shared', 'share_id': default_share_id, 'message': ''}
    return {
        'mode': 'denied',
        'share_id': '',
        'message': '对方暂未开放生涯查看',
    }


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
# 事件互动：读取鉴权、评论树、每日额度与计数
# ------------------------------------------------------------------
def resolve_career_event_read_access(current_uid: str, event_id: str, request_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    safe_event_id = str(event_id or '').strip()
    request_data = request_data if isinstance(request_data, dict) else {}
    event_result = db_operator.find_one('career_events', {'event_id': safe_event_id})
    if not event_result['success']:
        return {'code': 500, 'message': '查询事件失败', 'event_data': {}, 'career_link_item': {}}
    event_document = event_result['data'] or {}
    if not event_document:
        return {'code': 404, 'message': '事件不存在', 'event_data': {}, 'career_link_item': {}}
    event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
    event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
    owner_uid = str(event_document.get('of_uid', '')).strip()
    # 共同经历人可从自己或受托管理的时间轴进入此事件，不授予原作者其他生涯的读取权限。
    if event_of_type == 'user' and current_uid:
        career_uid = str(request_data.get('career_uid') or current_uid).strip()
        if (career_uid != owner_uid and career_uid in (event_document.get('share_uids') or [])
                and can_manage_target_user(current_uid, career_uid)):
            participant_link = get_career_event_link_item(career_uid, safe_event_id)
            if participant_link:
                return {'code': 200, 'message': '', 'event_data': event_document, 'career_link_item': participant_link}
    career_link_item = get_career_event_link_item(owner_uid, safe_event_id, event_of_type, event_of_id)
    if event_of_type == 'organization':
        # 组织事件不再要求"必须是组织成员"：由组织级 career_visibility 决定
        org_access = resolve_org_career_visibility_access(current_uid, event_of_id)
        if not org_access['allowed']:
            return {'code': 400, 'message': org_access['message'] or '没有查看该事件的权限', 'event_data': {}, 'career_link_item': {}}
        view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
    else:
        entry = str(request_data.get('entry', '') or '').strip().lower()
        org_id = str(request_data.get('org_id', '') or '').strip()
        user_access = resolve_user_career_access(current_uid, owner_uid, entry=entry, org_id=org_id)
        if user_access['mode'] == 'denied':
            return {'code': 400, 'message': user_access.get('message') or '没有查看该事件的权限', 'event_data': {}, 'career_link_item': {}}
        if user_access['mode'] == 'shared':
            view_allowed = safe_event_id in set(get_shared_career_event_ids(user_access['share_id']))
        else:
            view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
    if not view_allowed:
        return {'code': 400, 'message': '没有查看该事件的权限', 'event_data': {}, 'career_link_item': {}}
    return {'code': 200, 'message': '', 'event_data': event_document, 'career_link_item': career_link_item}


def can_manage_career_event(current_uid: str, event_document: Dict[str, Any]) -> bool:
    event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
    event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
    if event_of_type == 'organization':
        return is_org_manager(current_uid, event_of_id)
    return can_manage_career_target(current_uid, str(event_document.get('of_uid', '')).strip())


def _get_daily_limit_context(uid: str, count_field: str) -> Dict[str, Any]:
    shanghai_timezone = datetime.timezone(datetime.timedelta(hours=8), name='Asia/Shanghai')
    now_datetime = datetime.datetime.now(shanghai_timezone)
    current_date = now_datetime.date()
    expire_local = datetime.datetime.combine(
        current_date + datetime.timedelta(days=2), datetime.time.min, tzinfo=shanghai_timezone,
    )
    return {
        'uid': str(uid or '').strip(),
        'date': current_date.isoformat(),
        'count_field': count_field,
        'now_text': format_time_text(),
        'expire_at': expire_local.astimezone(datetime.timezone.utc).replace(tzinfo=None),
    }


def reserve_daily_interaction_limit(uid: str, count_field: str) -> Dict[str, Any]:
    if count_field not in {'comment_count', 'like_count'}:
        return {'success': False, 'code': 500, 'message': '额度类型无效', 'context': {}}
    collection = db_operator.get_collection('user_daily_limits')
    if collection is None:
        return {'success': False, 'code': 500, 'message': '数据库连接不可用', 'context': {}}
    context = _get_daily_limit_context(uid, count_field)
    query = {'uid': context['uid'], 'date': context['date']}
    try:
        collection.update_one(
            query,
            {'$setOnInsert': {
                'uid': context['uid'], 'date': context['date'],
                'comment_count': 0, 'like_count': 0,
                'created_at': context['now_text'], 'updated_at': context['now_text'],
                'expire_at': context['expire_at'],
            }},
            upsert=True,
        )
    except DuplicateKeyError:
        pass
    reserved_document = collection.find_one_and_update(
        {**query, count_field: {'$lt': 30}},
        {'$inc': {count_field: 1}, '$set': {'updated_at': context['now_text']}},
        return_document=ReturnDocument.AFTER,
    )
    if reserved_document:
        return {'success': True, 'code': 200, 'message': '', 'context': context}
    existing_document = collection.find_one(query) or {}
    try:
        used_count = int(existing_document.get(count_field, 0) or 0)
    except (TypeError, ValueError):
        used_count = 0
    if used_count >= 30:
        message = '今日评论次数已达上限' if count_field == 'comment_count' else '今日点赞次数已达上限'
        return {'success': False, 'code': 429, 'message': message, 'context': context}
    return {'success': False, 'code': 500, 'message': '预留每日额度失败', 'context': context}


def release_daily_interaction_limit(context: Dict[str, Any]) -> bool:
    if not context:
        return False
    count_field = str(context.get('count_field', '')).strip()
    if count_field not in {'comment_count', 'like_count'}:
        return False
    try:
        result = db_operator.update_one(
            'user_daily_limits',
            {'uid': context.get('uid', ''), 'date': context.get('date', ''), count_field: {'$gt': 0}},
            {'$inc': {count_field: -1}, '$set': {'updated_at': format_time_text()}},
            upsert=False,
            use_set=False,
        )
        return bool(result['success'] and result['data'].get('matched_count', 0) > 0)
    except Exception:
        logger.exception('补偿每日互动额度失败 | uid=%s | field=%s', context.get('uid', ''), count_field)
        return False


def increment_career_interaction_count(collection_name: str, query: Dict[str, Any], count_field: str, increment: int = 1, require_positive: bool = False) -> Dict[str, Any]:
    collection = db_operator.get_collection(collection_name)
    if collection is None:
        return {'success': False, 'document': {}}
    safe_query = dict(query)
    if require_positive:
        safe_query[count_field] = {'$gt': 0}
    updated_document = collection.find_one_and_update(
        safe_query,
        {'$inc': {count_field: int(increment)}},
        return_document=ReturnDocument.AFTER,
    )
    return {'success': bool(updated_document), 'document': updated_document or {}}


def build_career_comment_output(comment_document: Dict[str, Any], author_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    uid = str(comment_document.get('uid', '')).strip()
    userinfo = (author_map or {}).get(uid, {})
    reply_to_uid = str(comment_document.get('reply_to_uid', '')).strip()
    reply_userinfo = (author_map or {}).get(reply_to_uid, {}) if reply_to_uid else {}
    try:
        like_count = max(int(comment_document.get('like_count', 0) or 0), 0)
    except (TypeError, ValueError):
        like_count = 0
    return {
        'comment_id': str(comment_document.get('comment_id', '')).strip(),
        'event_id': str(comment_document.get('event_id', '')).strip(),
        'parent_comment_id': str(comment_document.get('parent_comment_id', '')).strip(),
        'root_comment_id': str(comment_document.get('root_comment_id', '')).strip(),
        'uid': uid,
        'author': {
            'uid': uid,
            'nickname': str(userinfo.get('nickname') or userinfo.get('username') or '青史用户').strip() or '青史用户',
            'avatar': str(userinfo.get('avatar_display_url') or userinfo.get('avatar') or userinfo.get('avatar_url') or '').strip(),
        },
        'reply_to_uid': reply_to_uid,
        'reply_to_nickname': (
            str(reply_userinfo.get('nickname') or reply_userinfo.get('username') or '').strip()
            if reply_to_uid else ''
        ),
        'content': str(comment_document.get('content', '') or ''),
        'like_count': like_count,
        'created_at': str(comment_document.get('created_at', '') or ''),
        'reply_count': 0,
    }


def get_career_event_comment_page(event_document: Dict[str, Any], page: int, page_size: int) -> Dict[str, Any]:
    """分页返回顶层评论，附带每条评论的回复总数；回复按需另行请求。"""
    collection = db_operator.get_collection('career_event_comments')
    if collection is None:
        return {'success': False, 'message': '数据库连接不可用', 'data': {}}
    event_id = str(event_document.get('event_id', '')).strip()
    root_query = {'event_id': event_id, 'parent_comment_id': ''}
    total = int(collection.count_documents(root_query))
    root_documents = list(collection.find(root_query).sort('created_at', -1).skip((page - 1) * page_size).limit(page_size))
    root_ids = [str(item.get('comment_id', '')).strip() for item in root_documents if str(item.get('comment_id', '')).strip()]
    reply_counts: Dict[str, int] = {}
    if root_ids:
        reply_cursor = collection.find(
            {
                'event_id': event_id,
                'root_comment_id': {'$in': root_ids},
                'parent_comment_id': {'$ne': ''},
            },
            {'root_comment_id': 1},
        )
        for reply_document in reply_cursor:
            root_id = str(reply_document.get('root_comment_id', '')).strip()
            if root_id:
                reply_counts[root_id] = reply_counts.get(root_id, 0) + 1
    author_map = get_userinfos_by_uids([str(item.get('uid', '')).strip() for item in root_documents])
    comment_list = []
    for document in root_documents:
        comment = build_career_comment_output(document, author_map)
        comment['reply_count'] = reply_counts.get(comment['comment_id'], 0)
        comment_list.append(comment)
    normalized_event = normalize_career_event_interaction_counts(event_document)
    return {
        'success': True,
        'message': '获取评论列表成功',
        'data': {
            'list': comment_list,
            'page': page,
            'page_size': page_size,
            'total': total,
            'has_more': page * page_size < total,
            'event_comment_count': normalized_event['comment_count'],
        },
    }


def get_career_event_comment_replies(event_document: Dict[str, Any], root_comment_id: str) -> Dict[str, Any]:
    """返回某条顶层评论下的全部回复，按创建时间正序。"""
    collection = db_operator.get_collection('career_event_comments')
    if collection is None:
        return {'success': False, 'code': 500, 'message': '数据库连接不可用', 'data': {}}
    event_id = str(event_document.get('event_id', '')).strip()
    root_document = collection.find_one({'comment_id': root_comment_id, 'event_id': event_id})
    if not root_document:
        return {'success': False, 'code': 404, 'message': '评论不存在', 'data': {}}
    if str(root_document.get('parent_comment_id', '')).strip():
        return {'success': False, 'code': 400, 'message': '仅支持查询顶层评论的回复', 'data': {}}
    reply_documents = list(collection.find({
        'event_id': event_id,
        'root_comment_id': root_comment_id,
        'parent_comment_id': {'$ne': ''},
    }).sort('created_at', 1))
    author_uids = []
    for document in reply_documents:
        author_uids.append(str(document.get('uid', '')).strip())
        author_uids.append(str(document.get('reply_to_uid', '')).strip())
    author_map = get_userinfos_by_uids(author_uids)
    reply_list = [build_career_comment_output(document, author_map) for document in reply_documents]
    normalized_event = normalize_career_event_interaction_counts(event_document)
    return {
        'success': True,
        'message': '获取回复列表成功',
        'data': {
            'root_comment_id': root_comment_id,
            'list': reply_list,
            'total': len(reply_list),
            'event_comment_count': normalized_event['comment_count'],
        },
    }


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


def remove_career_event_link_from_user_timeline(uid: str, event_id: str) -> bool:
    """从指定用户时间轴移除事件链接；时间轴或链接不存在时视为成功。"""
    safe_uid = str(uid or '').strip()
    safe_event_id = str(event_id or '').strip()
    if not safe_uid or not safe_event_id:
        return True
    timeline_document = get_career_timeline_document(safe_uid, 'user', safe_uid)
    if not timeline_document:
        return True
    event_list = timeline_document.get('event_list') if isinstance(timeline_document.get('event_list'), list) else []
    if not any(isinstance(item, dict) and str(item.get('event_id', '')).strip() == safe_event_id for item in event_list):
        return True
    next_event_list = remove_career_event_link(event_list, safe_event_id)
    timeline_query = {'uid': safe_uid} if timeline_document.get('uid') else {'of_type': 'user', 'of_id': safe_uid}
    result = db_operator.update_one(
        'career_timeline', timeline_query,
        {'event_list': next_event_list}, upsert=False, use_set=True
    )
    return bool(result.get('success'))


def update_career_event_link_item_for_user(uid: str, event_id: str, next_link_item: Dict[str, Any]) -> bool:
    """同步指定用户时间轴中的事件链接项；时间轴或链接不存在时视为成功。"""
    safe_uid = str(uid or '').strip()
    safe_event_id = str(event_id or '').strip()
    if not safe_uid or not safe_event_id:
        return True
    timeline_document = get_career_timeline_document(safe_uid, 'user', safe_uid)
    if not timeline_document:
        return True
    event_list = timeline_document.get('event_list') if isinstance(timeline_document.get('event_list'), list) else []
    if not any(isinstance(item, dict) and str(item.get('event_id', '')).strip() == safe_event_id for item in event_list):
        return True
    next_event_list = replace_career_event_link_item(event_list, safe_event_id, next_link_item)
    timeline_query = {'uid': safe_uid} if timeline_document.get('uid') else {'of_type': 'user', 'of_id': safe_uid}
    result = db_operator.update_one(
        'career_timeline', timeline_query,
        {'event_list': next_event_list}, upsert=False, use_set=True
    )
    return bool(result.get('success'))


# ------------------------------------------------------------------
# 内容预览 & 事件列表构建
# ------------------------------------------------------------------
def resolve_career_content_preview_limit(content_preview_limit: Any = None) -> int:
    parsed_limit = parse_request_int_field(content_preview_limit, default=CAREER_EVENT_CONTENT_PREVIEW_LIMIT)
    if parsed_limit is None or parsed_limit <= 0:
        return CAREER_EVENT_CONTENT_PREVIEW_LIMIT
    return min(parsed_limit, 5000)


def normalize_career_event_interaction_counts(event_document: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(event_document) if isinstance(event_document, dict) else {}
    for field_name in ('comment_count', 'like_count'):
        try:
            result[field_name] = max(int(result.get(field_name, 0) or 0), 0)
        except (TypeError, ValueError):
            result[field_name] = 0
    return result


def build_career_event_summary_for_list(event_document: Dict[str, Any], content_preview_limit: Any = None) -> Dict[str, Any]:
    result = normalize_career_event_interaction_counts(event_document)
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


def _parse_career_year_bound(raw: Any, is_end: bool):
    """
    把 'YYYY' / 'YYYY-MM' / 'YYYY-MM-DD'（支持公元前负数，如 '-2500'）转成可比较的数值键 (year, month, day)。
    仅传年份时：起点默认该年 1 月 1 日，终点默认该年 12 月 31 日。不合法返回 None。
    """
    text = str(raw or '').strip().replace('/', '-')
    if not text:
        return None
    is_bc = text.startswith('-')
    body = text[1:] if is_bc else text
    parts = [p.strip() for p in body.split('-') if p.strip() != '']
    if not parts or not parts[0].isdigit():
        return None
    try:
        year = int(parts[0])
        if is_bc:
            year = -year
        if len(parts) >= 2 and parts[1].isdigit():
            month = int(parts[1])
            if len(parts) >= 3 and parts[2].isdigit():
                day = int(parts[2])
            else:
                day = 31 if is_end else 1
        else:
            month = 12 if is_end else 1
            day = 31 if is_end else 1
    except Exception:
        return None
    return (year, month, day)


def _career_date_numeric_key(date_str: Any):
    """把事件 start_date 文本转成可比较的数值键 (year, month, day)，无法解析返回 None。"""
    text = str(date_str or '').strip().replace('/', '-')
    if not text:
        return None
    is_bc = text.startswith('-')
    body = text[1:] if is_bc else text
    parts = [p.strip() for p in body.split('-') if p.strip() != '']
    if not parts or not parts[0].isdigit():
        return None
    try:
        year = int(parts[0])
        if is_bc:
            year = -year
        month = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 1
        day = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 1
    except Exception:
        return None
    return (year, month, day)


def build_career_event_list_from_link_items(career_link_list: Any, current_uid: str, target_uid: str, of_type: str = 'user', of_id: str = '', content_preview_limit: Any = None, apply_privacy_filter: bool = True, date_filter: Any = None) -> List[Dict[str, Any]]:
    if not isinstance(career_link_list, list) or not career_link_list:
        return []
    # 请求已经加载并筛选过的时间轴。按事件索引，避免每条重复读整条时间轴和线性查找排序。
    links = {str(item['event_id']).strip(): item for item in career_link_list
             if isinstance(item, dict) and str(item.get('event_id') or '').strip()}
    positions = {event_id: index for index, event_id in enumerate(links)}
    event_id_list = list(links)
    if not event_id_list:
        return []
    collection = db_operator.get_collection('career_events')
    if collection is None:
        return []
    query_filter: Dict[str, Any] = {'event_id': {'$in': event_id_list}}
    # 日期区间在 Python 层用数值键比较：公元前年份的字符串字典序与数值序相反，不能交给 MongoDB 做字符串比较
    date_lower = None
    date_upper = None
    if isinstance(date_filter, dict):
        date_lower = _parse_career_year_bound(date_filter.get('year_start'), is_end=False)
        date_upper = _parse_career_year_bound(date_filter.get('year_end'), is_end=True)
    document_list = list(collection.find(query_filter))
    # 共同经历的历史副本可能没有同步最新隐私。按归属人批量核对，不逐事件读时间轴。
    other_owners = {str(doc['of_uid']).strip() for doc in document_list
                    if doc.get('of_uid') and doc.get('of_uid') != target_uid
                    and doc.get('of_type', 'user') == 'user'}
    owner_links = {}
    if other_owners:
        owner_ids = list(other_owners)
        timelines = db_operator.find_many('career_timeline', {
            '$or': [{'uid': {'$in': owner_ids}}, {'of_type': 'user', 'of_id': {'$in': owner_ids}}],
        }, projection={'uid': 1, 'of_id': 1, 'event_list': 1})
        for timeline in timelines.get('data') or []:
            owner = timeline.get('uid') or timeline.get('of_id')
            for link in timeline.get('event_list') or []:
                if isinstance(link, dict) and link.get('event_id') in links:
                    owner_links[(owner, link['event_id'])] = link
    event_list = []
    for item in document_list:
        if not isinstance(item, dict):
            continue
        if date_lower is not None or date_upper is not None:
            start_key = _career_date_numeric_key(item.get('start_date', ''))
            end_key = _career_date_numeric_key(item.get('end_date', ''))
            # 无法解析 start_date 的事件不做过滤，避免静默丢数据
            if start_key is not None:
                is_range_event = (
                    end_key is not None
                    and end_key > start_key
                )
                if is_range_event:
                    # 区间事件：只要 [start, end] 与请求窗口 [date_lower, date_upper] 有重叠就保留
                    # 否则像“西汉(-202~+8)”这种跨段长阶段会在非起始段被整体丢掉
                    if date_lower is not None and end_key < date_lower:
                        continue
                    if date_upper is not None and start_key > date_upper:
                        continue
                else:
                    # 点事件：start_date 落在窗口内
                    if date_lower is not None and start_key < date_lower:
                        continue
                    if date_upper is not None and start_key > date_upper:
                        continue
        item.pop('_id', None)
        event_of_type = str(item.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(item.get('of_id', item.get('of_uid', ''))).strip() or str(item.get('of_uid', '')).strip()
        event_id = str(item.get('event_id') or '').strip()
        owner = str(item.get('of_uid') or '').strip()
        if event_of_type == 'user' and owner in other_owners:
            if target_uid not in (item.get('share_uids') or []):
                continue
            career_link_item = owner_links.get((owner, event_id))
        else:
            career_link_item = links.get(event_id)
        if not career_link_item:
            continue
        if apply_privacy_filter and not can_view_career_event_link_item(current_uid, target_uid, career_link_item, event_of_type, event_of_id):
            continue
        item['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
        item['designated_uid'] = [str(uid).strip() for uid in (career_link_item.get('designated_uid') or []) if str(uid).strip()]
        item = build_career_event_summary_for_list(item, content_preview_limit=content_preview_limit)
        item['media_list'] = sanitize_career_media_list_for_output(item.get('media_list', []), str(item.get('of_uid', '')).strip())
        event_list.append(item)
    event_list.sort(key=lambda item: positions[str(item['event_id']).strip()])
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
    content = str(request_data.get('content', '') or '').strip()
    raw_start_date = str(request_data.get('start_date', '')).strip()
    raw_end_date = str(request_data.get('end_date', '')).strip()
    if not title:
        return {'success': False, 'message': '缺少标题', 'data': {}}
    if len(content) > 2000:
        return {'success': False, 'message': '事件内容不能超过 2000 字', 'data': {}}
    if not raw_start_date:
        return {'success': False, 'message': '缺少开始时间', 'data': {}}
    # 统一日期格式：接受 -YYYY / -YYYY-MM-DD / YYYY / YYYY-MM-DD，转成 -YYYY-MM-DD / YYYY-MM-DD
    start_date = _normalize_date_string(raw_start_date)
    if not start_date:
        return {'success': False, 'message': '开始时间格式不合法（示例：-551-05-01 / 1999-01-01 / -551）', 'data': {}}
    is_stage = bool(request_data.get('is_Stage', False))
    end_date = ''
    if is_stage:
        end_date = _normalize_date_string(raw_end_date)
        if not end_date:
            return {'success': False, 'message': '阶段事件需要合法的结束时间', 'data': {}}
        # 阶段事件：end 不能早于 start
        start_tuple = parse_flexible_date_tuple(start_date)
        end_tuple = parse_flexible_date_tuple(end_date)
        if start_tuple and end_tuple and end_tuple < start_tuple:
            return {'success': False, 'message': '结束时间不能早于开始时间', 'data': {}}
    elif raw_end_date:
        # 非阶段事件但传了 end_date → 拒绝，保证语义一致
        return {'success': False, 'message': '普通事件不应有结束时间', 'data': {}}
    return {
        'success': True,
        'data': {
            'title': title,
            'content': content,
            'location': normalize_career_event_location(request_data.get('location', {})),
            'start_date': start_date,
            'end_date': end_date,
            'is_Stage': is_stage,
            'event_tag': str(request_data.get('event_tag', '') or 'record').strip() or 'record',
            'share_uids': normalize_career_uid_list(request_data.get('share_uids', [])),
            'invite_uids': normalize_career_uid_list(request_data.get('invite_uids', [])),
            'media_list': normalize_career_media_list(request_data.get('media_list', []))
        }
    }


def _normalize_date_string(raw: str) -> str:
    """
    统一日期格式，兼容公元前负数。
    输入: '-551' / '-551-5-1' / '-551-05-01' / '1999' / '1999-06-15'
    输出: '-0551-01-01' / '-0551-05-01' / '1999-01-01' / '1999-06-15'
    不合法返回 ''
    """
    if not isinstance(raw, str):
        return ''
    text = raw.strip().replace('/', '-')
    if not text:
        return ''
    is_bc = text.startswith('-')
    body = text[1:] if is_bc else text
    # 拒绝空 body、非数字开头
    if not body or not body.split('-')[0].isdigit():
        return ''
    # 允许仅年份、或年-月、或年-月-日
    parts = [p.strip() for p in body.split('-') if p.strip() != '']
    if not (1 <= len(parts) <= 3):
        return ''
    year_str = parts[0]
    # 年份 1-4 位数字
    if not re.fullmatch(r'\d{1,4}', year_str):
        return ''
    year_int = int(year_str)
    if is_bc:
        if year_int < 1 or year_int > 9999:
            return ''
    else:
        if year_int < 1 or year_int > 9999:
            return ''
    month_int = 1
    day_int = 1
    if len(parts) >= 2:
        if not re.fullmatch(r'\d{1,2}', parts[1]):
            return ''
        month_int = int(parts[1])
        if not (1 <= month_int <= 12):
            return ''
    if len(parts) >= 3:
        if not re.fullmatch(r'\d{1,2}', parts[2]):
            return ''
        day_int = int(parts[2])
        if not (1 <= day_int <= 31):
            return ''
    # 组装：年份保持原样（公元前直接加 -），月日补零
    year_out = f"{year_int:04d}"
    month_out = f"{month_int:02d}"
    day_out = f"{day_int:02d}"
    prefix = '-' if is_bc else ''
    return f"{prefix}{year_out}-{month_out}-{day_out}"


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
        'comment_count': 0,
        'like_count': 0,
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


def pending_event_invite_uids(event: Dict[str, Any]) -> list:
    """兼容旧版本拒绝后留在 invite_uids 的人，已有新邀请时仍按待处理显示。"""
    uids = list(dict.fromkeys(event.get('invite_uids') or []))
    if not uids:
        return []
    prefix = f"event_participant_invite:{event['event_id']},"
    result = db_operator.find_many(
        'messages', {'biz_key': {'$in': [prefix + uid for uid in uids]}},
        projection={'biz_key': 1, 'message_status': 1, 'executed_status': 1},
    )
    rows = result.get('data') or []
    pending = {row['biz_key'] for row in rows if not row.get('executed_status')}
    refused = {row['biz_key'] for row in rows if row.get('message_status') == 'refuse'}
    return [uid for uid in uids if prefix + uid not in refused or prefix + uid in pending]


def apply_event_participant_invite_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """生成共同经历审批的数据库操作，由消息调度层连同审批状态一起提交。"""
    payload = message_document.get('payload') or {}
    event_id = str(payload.get('event_id') or '').strip()
    target_uid = str(payload.get('target_uid') or '').strip()
    if not event_id or not target_uid:
        return {'success': False, 'message': '邀请缺少事件或参与人', 'data': {'executed_status': False}}
    change = {'$pull': {'invite_uids': target_uid}}
    operations = [{
        'collection': 'career_events', 'operation': 'update_one',
        'query': {'event_id': event_id, 'invite_uids': target_uid},
        'update_data': change, 'require_match': approved,
    }]
    if approved:
        event = db_operator.find_one('career_events', {'event_id': event_id}).get('data') or {}
        if target_uid not in (event.get('invite_uids') or []):
            return {'success': False, 'message': '事件不存在或邀请已失效', 'data': {'executed_status': False}}
        timeline = ensure_career_timeline_document(target_uid)
        if not timeline:
            return {'success': False, 'message': '参与人生涯不存在', 'data': {'executed_status': False}}
        change['$addToSet'] = {'share_uids': target_uid}
        if not any(link.get('event_id') == event_id for link in timeline.get('event_list', []) if isinstance(link, dict)):
            # 与原时间轴的隐私设置保持一致，避免邀请时把私密事件变为公开。
            link = get_career_event_link_item(event.get('of_uid'), event_id) or build_career_link_item(event)
            query = {'uid': target_uid} if timeline.get('uid') else {'of_type': 'user', 'of_id': target_uid}
            operations.append({
                'collection': 'career_timeline', 'operation': 'update_one',
                'query': {**query, 'event_list.event_id': {'$ne': event_id}},
                'update_data': {'$push': {'event_list': link}}, 'require_match': True,
            })
    return {'success': True, 'message': '共同经历邀请处理成功',
            'data': {'executed_status': True}, 'operations': operations}
