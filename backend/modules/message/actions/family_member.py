"""
家庭成员添加/删除 - 审批执行
消息类型: add_family_member, del_family_member
"""
from typing import Any, Dict

from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')


def apply_family_member_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """
    处理添加/删除家庭成员的同意/拒绝。
    根据 message_type 分派到对应的 family 模块执行函数。
    """
    message_type = str(message_document.get('message_type', '')).strip()
    if not approved:
        return {'success': True, 'message': f'已拒绝{message_type} 申请', 'data': {'executed_status': True}}
    try:
        if message_type == 'add_family_member':
            from modules.familytree.service import apply_add_family_member_action as _apply
        elif message_type == 'del_family_member':
            from modules.familytree.service import apply_delete_family_member_action as _apply
        else:
            return {'success': False, 'message': f'不支持的消息类型: {message_type}', 'data': {'executed_status': False}}
    except Exception:
        logger.warning('family 模块的 %s 处理函数尚未迁移，跳过执行', message_type)
        return {'success': False, 'message': 'family 模块功能尚未就绪', 'data': {'executed_status': False}}
    try:
        return _apply(message_document, approved=True)
    except Exception:
        logger.exception('家庭成员审批执行失败: %s', message_type)
        return {'success': False, 'message': '家庭成员处理失败，请稍后重试', 'data': {'executed_status': False}}
