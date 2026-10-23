"""
消息模块 - 基础服务
负责消息列表、详情、已读、未读数等基础功能，以及消息文档构建和审批组决策工具。
各消息类型的同意/拒绝业务执行逻辑见 actions/ 子目录。
"""
from typing import Any, Dict, List

from shared.response import build_api_response
from shared.time_utils import format_time_text, parse_request_int_field
from shared.uid_utils import generate_message_id
from shared.user_lookup import get_userinfo_by_uid
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')


def _parse_bool_field(value: Any) -> bool:
    """兼容字符串/数字/布尔的布尔字段解析，避免 bool('false') == True 的陷阱"""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in ('true', '1', 'yes')
    return bool(value)


def get_user_manager_uids(target_uid: str) -> list:
    """获取目标用户的管理员 uid 列表（用于组织共同经历邀请等审批人）"""
    target_userinfo = get_userinfo_by_uid(target_uid)
    if not isinstance(target_userinfo, dict):
        return []
    return [str(item).strip() for item in (target_userinfo.get('manage_uids') or []) if str(item).strip()]


def get_current_pending_approval_group_index(message_document: Dict[str, Any], current_uid: str) -> int:
    """返回当前用户待处理的审批组索引，没有则返回 -1"""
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
    """
    更新审批组决策记录。
    返回 {'success', 'message', 'data': {'approval_groups', 'group_indexes'}}
    """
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
    except Exception:
        logger.exception('消息审批决策异常')
        return {'success': False, 'message': '消息处理异常，请稍后重试', 'data': {}}


def build_message_list_query(tab: str, current_uid: str) -> Dict[str, Any]:
    """根据 tab 构建消息列表查询条件"""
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
    """消息列表项字段标准化"""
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
        'executed_status': _parse_bool_field(message_document.get('executed_status', False)),
        'executed_at': str(message_document.get('executed_at', '')).strip(),
        'execute_message': str(message_document.get('execute_message', '')).strip(),
        'payload': message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
    }


def build_message_detail_data(message_document: Dict[str, Any]) -> Dict[str, Any]:
    """消息详情字段标准化，event_participant_invite 类型额外补充 event_data"""
    message_data = build_message_list_item(message_document)
    if str(message_data.get('message_type', '')).strip() == 'event_participant_invite':
        from modules.career.service import get_career_event_link_item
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
    # 富化虚拟用户预设信息：add_family_member / del_family_member 消息
    enrich_family_member_payload(message_data)
    return message_data


def enrich_family_member_payload(message_data: Dict[str, Any]) -> None:
    """add_family_member / del_family_member 消息富化虚拟用户预设信息

    当 target_uid 对应虚拟用户（tmp_user_profile）时，将完整字段
    （uid/nickname/username/avatar/avatar_url/gender/gender_index/birthday）
    合并回 payload.tmp_user_data / payload.del_user_data，确保前端
    RelationGraph 卡片渲染能拿到虚拟用户头像/昵称/性别等信息。
    """
    message_type = str(message_data.get('message_type', '')).strip()
    if message_type not in {'add_family_member', 'del_family_member'}:
        return
    payload = message_data.get('payload') if isinstance(message_data.get('payload'), dict) else None
    if not payload:
        return
    target_uid = str(payload.get('target_uid') or payload.get('add_user_uid') or payload.get('del_user_uid') or '').strip()
    if not target_uid:
        return
    try:
        from shared.user_lookup import get_tmp_user_profile
        tmp_userinfo = get_tmp_user_profile(target_uid)
    except Exception:
        tmp_userinfo = {}
    if not tmp_userinfo:
        return
    slim_tmp_user = {
        'uid': target_uid,
        'nickname': str(tmp_userinfo.get('nickname', '') or tmp_userinfo.get('username', '')).strip(),
        'username': str(tmp_userinfo.get('username', '') or tmp_userinfo.get('nickname', '')).strip(),
        'avatar': str(tmp_userinfo.get('avatar', '') or tmp_userinfo.get('avatar_url', '')).strip(),
        'avatar_url': str(tmp_userinfo.get('avatar_url', '') or tmp_userinfo.get('avatar', '')).strip(),
        'gender': int(tmp_userinfo.get('gender', tmp_userinfo.get('gender_index', 0)) or 0),
        'gender_index': int(tmp_userinfo.get('gender_index', tmp_userinfo.get('gender', 0)) or 0),
        'birthday': str(tmp_userinfo.get('birthday', '')).strip(),
    }
    if message_type == 'add_family_member':
        existing = payload.get('tmp_user_data') if isinstance(payload.get('tmp_user_data'), dict) else {}
        merged = {**slim_tmp_user}
        for key, value in existing.items():
            if value not in (None, '', 0):
                merged[key] = value
        merged['uid'] = target_uid
        payload['tmp_user_data'] = merged
    elif message_type == 'del_family_member':
        existing = payload.get('del_user_data') if isinstance(payload.get('del_user_data'), dict) else {}
        merged = {**slim_tmp_user}
        for key, value in existing.items():
            if value not in (None, '', 0):
                merged[key] = value
        merged['uid'] = target_uid
        payload['del_user_data'] = merged
    message_data['payload'] = payload


def get_unread_message_count_for_user(current_uid: str) -> Dict[str, Any]:
    """获取用户未读消息数量"""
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


# 内容审核未通过消息构建已迁移至 modules.message.builders.system_audit
# build_system_content_audit_reject_message 通过 from modules.message.builders import 引入
