"""
主页相关系统消息构建
message_type:
  - homepage_recharge_success
  - homepage_audit_pass
  - homepage_audit_reject
  - homepage_audit_failed

注意：homepage 模块尚未迁移到新项目，这些构建函数供迁移时直接调用。
"""
from typing import Any, Dict

from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id


def _build_homepage_system_message(uid: str, message_type: str, biz_key: str,
                                    title: str, content: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """主页系统消息通用构建"""
    now_text = format_time_text()
    safe_uid = str(uid or '').strip()
    return {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [safe_uid] if safe_uid else [],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': biz_key,
        'message_type': message_type,
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {'title': title, 'content': content, **(payload or {})}
    }


def build_homepage_recharge_success_message(uid: str, order_no: str, quota_type: str, quota_count: int) -> Dict[str, Any]:
    """构建主页配额充值成功消息"""
    quota_label = '主页额度' if str(quota_type or '').strip() == 'homepage_quota' else str(quota_type or '额度')
    return _build_homepage_system_message(
        uid=uid,
        message_type='homepage_recharge_success',
        biz_key=f'homepage_recharge:{order_no}',
        title='充值成功',
        content=f'您已成功充值 {quota_count} 个{quota_label}。',
        payload={'order_no': str(order_no or '').strip(), 'quota_type': str(quota_type or '').strip(), 'quota_count': int(quota_count or 0)}
    )


def build_homepage_audit_pass_message(uid: str, homepage_id: str) -> Dict[str, Any]:
    """构建主页审核通过消息"""
    return _build_homepage_system_message(
        uid=uid,
        message_type='homepage_audit_pass',
        biz_key=f'homepage_audit_pass:{homepage_id}',
        title='个人主页审核通过',
        content='您的个人主页已审核通过并发布，可以分享给他人查看。',
        payload={'homepage_id': str(homepage_id or '').strip()}
    )


def build_homepage_audit_reject_message(uid: str, homepage_id: str, reason: str) -> Dict[str, Any]:
    """构建主页审核未通过消息"""
    return _build_homepage_system_message(
        uid=uid,
        message_type='homepage_audit_reject',
        biz_key=f'homepage_audit_reject:{homepage_id}',
        title='个人主页审核未通过',
        content=f'您的个人主页审核未通过，原因：{reason}。可修改后重新上传。',
        payload={'homepage_id': str(homepage_id or '').strip(), 'reason': str(reason or '').strip()}
    )


def build_homepage_audit_failed_message(uid: str, homepage_id: str, reason: str = '') -> Dict[str, Any]:
    """构建主页审核异常消息"""
    safe_reason = str(reason or '').strip() or '审核服务异常，请稍后重试'
    return _build_homepage_system_message(
        uid=uid,
        message_type='homepage_audit_failed',
        biz_key=f'homepage_audit_failed:{homepage_id}',
        title='个人主页审核异常',
        content=f'您的个人主页审核过程中出现异常：{safe_reason}。请稍后重新提交审核。',
        payload={'homepage_id': str(homepage_id or '').strip(), 'reason': safe_reason}
    )
