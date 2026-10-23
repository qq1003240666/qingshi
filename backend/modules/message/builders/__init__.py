"""
消息构建函数 - 按类型分类
各消息类型的消息体构建函数集中在此目录，便于统一维护和查找。
"""
from modules.message.builders.career_event_invite import (
    build_event_participant_invite_message,
    create_event_invite_messages,
)
from modules.message.builders.system_audit import build_system_content_audit_reject_message
from modules.message.builders.storage import (
    build_storage_quota_recharge_success_message,
    build_storage_sync_message,
)
from modules.message.builders.homepage import (
    build_homepage_recharge_success_message,
    build_homepage_audit_pass_message,
    build_homepage_audit_reject_message,
    build_homepage_audit_failed_message,
)

__all__ = [
    'build_event_participant_invite_message',
    'create_event_invite_messages',
    'build_system_content_audit_reject_message',
    'build_storage_quota_recharge_success_message',
    'build_storage_sync_message',
    'build_homepage_recharge_success_message',
    'build_homepage_audit_pass_message',
    'build_homepage_audit_reject_message',
    'build_homepage_audit_failed_message',
]
