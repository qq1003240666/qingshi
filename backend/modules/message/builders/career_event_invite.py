"""
事件参与邀请消息构建
message_type: event_participant_invite
"""
from typing import Any, Dict

from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger
from modules.message.service import get_user_manager_uids

logger = get_logger('MESSAGE_BUILDER')


def build_event_participant_invite_message(event_document: Dict[str, Any], sender_uid: str, target_uid: str) -> Dict[str, Any]:
    """构建事件参与邀请消息（遵循 messages 集合标准字段模板）"""
    now_text = format_time_text()
    event_id = str(event_document.get('event_id', '')).strip()
    receiver_uids = get_user_manager_uids(target_uid)
    return {
        'message_id': generate_message_id(),
        'sender_uid': str(sender_uid or '').strip(),
        'carete_at': now_text,
        'recv_uids': receiver_uids,
        'read_uids': [],
        'approval_groups': [{
            'approval_mode': 'any_one',
            'approver_uids': receiver_uids,
            'group_name': '共同经历邀请审批',
            'approver_decisions': [],
            'approver_status': 'pending'
        }],
        'biz_key': f"event_participant_invite:{event_id},{str(target_uid or '').strip()}",
        'message_type': 'event_participant_invite',
        'message_status': 'approval',
        'executed_status': False,
        'executed_at': '',
        'payload': {
            'event_id': event_id,
            'target_uid': str(target_uid or '').strip(),
            'from_uid': str(sender_uid or '').strip(),
            'of_uid': str(event_document.get('of_uid', '')).strip()
        }
    }


def create_event_invite_messages(event_document: Dict[str, Any], sender_uid: str, invite_uids: Any) -> None:
    """为每个被邀请人创建一条 event_participant_invite 消息（按 biz_key 防重复）"""
    for target_uid in [str(item).strip() for item in (invite_uids or []) if str(item).strip()]:
        biz_key = f"event_participant_invite:{str(event_document.get('event_id', '')).strip()},{target_uid}"
        existing = db_operator.find_one('messages', {'biz_key': biz_key, 'executed_status': False})
        if existing['success'] and existing['data']:
            continue
        message_document = build_event_participant_invite_message(event_document, sender_uid, target_uid)
        db_operator.insert_one('messages', message_document)
