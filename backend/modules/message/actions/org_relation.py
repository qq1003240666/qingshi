"""
组织关系添加/删除 - 审批执行
消息类型: add_org_member, del_org_member
"""
from typing import Any, Dict

from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')


def apply_org_relation_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
    """
    处理添加/删除组织关系的同意/拒绝。
    根据 message_type 分派到对应的 organization 模块执行函数。
    """
    message_type = str(message_document.get('message_type', '')).strip()
    if not approved:
        return {'success': True, 'message': f'已拒绝{message_type} 申请', 'data': {'executed_status': True}}
    try:
        if message_type == 'add_org_member':
            from modules.organization.orgtree_service import apply_add_org_relation_member_action as _apply
        elif message_type == 'del_org_member':
            from modules.organization.orgtree_service import apply_delete_org_relation_member_action as _apply
        else:
            return {'success': False, 'message': f'不支持的消息类型: {message_type}', 'data': {'executed_status': False}}
    except ImportError:
        logger.exception('organization 关系树处理函数加载失败: %s', message_type)
        return {'success': False, 'message': 'organization 关系树模块功能尚未就绪', 'data': {'executed_status': False}}
    try:
        return _apply(message_document, approved=True)
    except Exception:
        logger.exception('组织关系审批执行失败: %s', message_type)
        return {'success': False, 'message': '组织关系处理失败，请稍后重试', 'data': {'executed_status': False}}
