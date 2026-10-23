"""
事件参与邀请 - 审批执行
消息类型: event_participant_invite
"""
from typing import Any, Dict

from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')


def apply_event_participant_invite_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """
    处理事件参与邀请的同意/拒绝。
    approved=True: 将事件加入目标用户生涯，追加 share_uids、移除 invite_uids
    approved=False: 不做业务写入，由调度层标记 executed_status=True
    """
    if not approved:
        return {'success': True, 'message': '已拒绝事件参与邀请', 'data': {'executed_status': True}}
    try:
        from modules.career.service import apply_event_participant_invite_action as _apply
    except Exception:
        logger.exception('加载 career.apply_event_participant_invite_action 失败')
        return {'success': False, 'message': 'career 模块功能异常', 'data': {'executed_status': False}}
    try:
        return _apply(message_document, approved=True)
    except Exception:
        logger.exception('事件参与邀请审批执行失败')
        return {'success': False, 'message': '事件参与邀请处理失败，请稍后重试', 'data': {'executed_status': False}}
