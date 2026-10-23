"""
内容审核未通过系统消息构建
message_type: system_content_audit_reject
"""
from typing import Any, Dict

from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id


def build_system_content_audit_reject_message(target_uid: str, upload_file: Dict[str, Any], scene_name: str = '') -> Dict[str, Any]:
    """构建内容审核未通过系统消息"""
    now_text = format_time_text()
    safe_target_uid = str(target_uid or '').strip()
    safe_scene_name = str(scene_name or '').strip() or '媒体内容'
    safe_upload_file = upload_file if isinstance(upload_file, dict) else {}
    upload_file_id = str(safe_upload_file.get('upload_file_id', '')).strip()
    file_name = str(safe_upload_file.get('file_name', '')).strip()
    file_url = str(safe_upload_file.get('url', '')).strip()
    biz_type = str(safe_upload_file.get('biz_type', '')).strip().lower()
    content_type = str(safe_upload_file.get('content_type', '')).strip().lower()
    media_label = '视频' if content_type.startswith('video/') else '图片'
    return {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [safe_target_uid] if safe_target_uid else [],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f'system_content_audit_reject:{upload_file_id}',
        'message_type': 'system_content_audit_reject',
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'title': '内容审核未通过',
            'content': f'您上传的{media_label}未通过内容审核，系统已自动删除该文件并释放对应配额，请在相关页面手动清理记录。',
            'audit_kind': 'media',
            'scene_name': safe_scene_name,
            'biz_type': biz_type,
            'upload_file_id': upload_file_id,
            'file_name': file_name,
            'file_url': file_url,
            'content_type': content_type,
            'action_text': '前往处理',
            'action_type': 'cleanup_invalid_media'
        }
    }
