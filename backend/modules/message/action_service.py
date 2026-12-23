"""
消息审批 - 调度服务
负责 message_action 接口的审批流程：
1. 校验消息状态与审批人权限
2. 更新 approval_groups 决策记录
3. 审批通过时调用对应消息类型的业务执行函数（见 actions/）
4. 拒绝共同经历邀请时同步撤销待邀请状态
"""
from typing import Any, Dict

from shared.time_utils import format_time_text
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger
from modules.message.service import (
    apply_message_group_decision,
    build_message_detail_data,
)
from modules.message.actions.career_event_invite import apply_event_participant_invite_action
from modules.message.actions.family_member import apply_family_member_action
from modules.message.actions.org_join import apply_org_join_action
from modules.message.actions.org_relation import apply_org_relation_action

logger = get_logger('MESSAGE')


# message_type → 业务执行函数 映射
ACTION_APPLICATOR_MAP = {
    'event_participant_invite': apply_event_participant_invite_action,
    'add_family_member': apply_family_member_action,
    'del_family_member': apply_family_member_action,
    'add_org_member_invite': apply_org_join_action,
    'add_org_member_apply': apply_org_join_action,
    'add_org_member': apply_org_relation_action,
    'del_org_member': apply_org_relation_action,
}


def handle_message_action(current_uid: str, message_id: str, action: str, comment: str = '') -> Dict[str, Any]:
    """
    处理消息审批操作。
    action: 'approved' | 'refuse'
    返回 API 响应格式 dict。
    """
    safe_message_id = str(message_id or '').strip()
    safe_action = str(action or '').strip().lower()
    if not safe_message_id:
        return {'code': 400, 'message': '缺少 message_id', 'data': {}}
    if safe_action not in {'approved', 'refuse'}:
        return {'code': 400, 'message': 'action 取值无效', 'data': {}}
    message_result = db_operator.find_one('messages', {'message_id': safe_message_id})
    if not message_result.get('success'):
        return {'code': 500, 'message': '查询消息失败', 'data': {}}
    message_document = message_result.get('data') or {}
    if not message_document:
        return {'code': 404, 'message': '消息不存在', 'data': {}}
    if str(message_document.get('executed_status', '')).strip() in {'true', 'True'} or message_document.get('executed_status') is True:
        return {'code': 409, 'message': '该消息已处理完成', 'data': {}}
    message_type = str(message_document.get('message_type', '')).strip()
    now_text = format_time_text()
    decision_result = apply_message_group_decision(message_document, current_uid, safe_action, comment, now_text)
    if not decision_result.get('success'):
        # 特殊处理：当前用户不在任何审批组（如三组审批人全为空的自动通过场景），
        # 但所有组已 approver_status='approved'，则视为全部通过，直接进入执行流程。
        all_groups = message_document.get('approval_groups', []) if isinstance(message_document.get('approval_groups'), list) else []
        all_approved = bool(all_groups) and all(str(g.get('approver_status', 'pending')).strip() == 'approved' for g in all_groups)
        if not (safe_action == 'approved' and all_approved):
            return {'code': 400, 'message': decision_result.get('message', '消息处理失败'), 'data': {}}
        next_groups = all_groups
    else:
        next_groups = (decision_result.get('data') or {}).get('approval_groups') or []
    pending_group_exists = any(str(group.get('approver_status', 'pending')).strip() in {'pending', 'approval'} for group in next_groups)
    updated_status = 'approval'
    execute_success = False
    executed_status = bool(message_document.get('executed_status', False))
    execute_message = ''
    event_ops = []
    if safe_action == 'approved':
        if pending_group_exists:
            updated_status = 'approval'
            executed_status = False
        else:
            applicator = ACTION_APPLICATOR_MAP.get(message_type)
            if applicator is None:
                execute_message = f'未找到消息类型 {message_type} 的处理函数'
                updated_status = 'error'
                executed_status = False
            else:
                apply_result = applicator(message_document, approved=True)
                event_ops = apply_result.get('operations', [])
                execute_success = bool(apply_result.get('success', False))
                executed_status = bool((apply_result.get('data') or {}).get('executed_status', execute_success))
                execute_message = str(apply_result.get('message', '')).strip()
                updated_status = 'approved' if execute_success else 'error'
    else:
        if message_type == 'event_participant_invite':
            rejection = apply_event_participant_invite_action(message_document, approved=False)
            if not rejection.get('success'):
                return {'code': 500, 'message': rejection.get('message', '拒绝邀请失败'), 'data': {}}
            event_ops = rejection['operations']
        updated_status = 'refuse'
        executed_status = True
    update_fields = {
        'approval_groups': next_groups,
        'message_status': updated_status,
    }
    if executed_status or safe_action == 'refuse':
        update_fields['executed_status'] = True
        update_fields['executed_at'] = now_text
    if execute_message:
        update_fields['execute_message'] = execute_message
    if event_ops:
        # 首先锁定尚未处理的消息，确保并发的同意/拒绝只有一个生效。
        update_result = db_operator.transaction_operation([{
            'collection': 'messages', 'operation': 'update_one',
            'query': {'message_id': safe_message_id, 'executed_status': {'$ne': True}},
            'update_data': update_fields, 'require_match': True,
        }, *event_ops])
    else:
        update_result = db_operator.update_one('messages', {'message_id': safe_message_id}, update_fields, upsert=False, use_set=True)
    if not update_result.get('success'):
        return {'code': 500, 'message': '更新消息状态失败', 'data': {}}
    latest_result = db_operator.find_one('messages', {'message_id': safe_message_id})
    latest_document = latest_result.get('data') if latest_result.get('success') else message_document
    if isinstance(latest_document, dict):
        latest_document.update(update_fields)
    message_data = build_message_detail_data(latest_document or message_document)
    return {
        'code': 200,
        'message': '消息操作成功',
        'data': {
            'message_data': message_data,
            'execute_success': execute_success,
            'executed_status': executed_status,
            'execute_message': execute_message,
        }
    }
