"""
组织加入邀请/申请 - 审批执行
消息类型: add_org_member_invite, add_org_member_apply
"""
from typing import Any, Dict

from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')


def apply_org_join_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """
    处理组织加入邀请/申请的同意/拒绝。
    """
    if not approved:
        return {'success': True, 'message': '已拒绝组织加入申请', 'data': {'executed_status': True}}
    try:
        from modules.organization.service import apply_org_member_message_action as _apply
    except Exception:
        logger.warning('organization 模块的 apply_org_member_message_action 尚未迁移，跳过执行')
        return {'success': False, 'message': 'organization 模块功能尚未就绪', 'data': {'executed_status': False}}
    try:
        return _apply(message_document, approved=True)
    except Exception:
        logger.exception('组织加入审批执行失败')
        return {'success': False, 'message': '组织加入处理失败，请稍后重试', 'data': {'executed_status': False}}
