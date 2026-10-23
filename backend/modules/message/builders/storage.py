"""
存储相关系统消息构建
message_type:
  - system_storage_quota_recharge_success
  - system_storage_sync
"""
from typing import Any, Dict

from shared.time_utils import format_time_text, now_ts
from shared.uid_utils import generate_message_id


def build_storage_quota_recharge_success_message(order_document: Dict[str, Any], paid_at: str = '') -> Dict[str, Any]:
    """构建存储配额充值成功系统消息"""
    from modules.profile.service import format_storage_quota_size
    safe_order_document = order_document if isinstance(order_document, dict) else {}
    now_text = str(paid_at or '').strip() or format_time_text()
    target_uid = str(safe_order_document.get('uid', '')).strip()
    package_name = str(safe_order_document.get('package_name', '')).strip() or '存储配额包'
    quota_bytes = max(int(safe_order_document.get('quota_bytes', 0) or 0), 0)
    amount_fen = max(int(safe_order_document.get('amount_fen', 0) or 0), 0)
    amount_yuan_text = f'{amount_fen / 100:.2f}'
    quota_display_text = format_storage_quota_size(quota_bytes)
    order_no = str(safe_order_document.get('order_no', '')).strip()
    return {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [target_uid] if target_uid else [],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f'system_storage_quota_recharge_success:{order_no}',
        'message_type': 'system_storage_quota_recharge_success',
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'title': '存储配额充值成功',
            'content': f'您已成功充值 {package_name}，到账配额 {quota_display_text}，支付金额 {amount_yuan_text} 元，新的存储额度已生效。',
            'order_no': order_no,
            'package_id': str(safe_order_document.get('package_id', '')).strip(),
            'package_name': package_name,
            'quota_bytes': quota_bytes,
            'quota_display': quota_display_text,
            'amount_fen': amount_fen,
            'amount_yuan': amount_yuan_text,
            'action_text': '查看存储相册',
            'action_type': 'view_storage_gallery',
            'action_url': '/pages/profile/sub/storageGallery/storageGallery'
        }
    }


def build_storage_sync_message(
    uid: str,
    upload_files_total: int,
    oss_files_total: int,
    db_orphan_deleted: int,
    oss_orphan_deleted: int,
    released_bytes: int,
    reaudit_submitted: int,
    actual_used_bytes: int,
    quota_info: Dict[str, Any],
) -> Dict[str, Any]:
    """构建存储空间校验结果系统消息"""
    from modules.profile.service import format_storage_quota_size
    now_text = format_time_text()
    safe_uid = str(uid or '').strip()

    summary_lines = []
    summary_lines.append(f'数据库记录 {upload_files_total} 条，OSS 文件 {oss_files_total} 个')
    if db_orphan_deleted > 0:
        summary_lines.append(f'清理无效记录 {db_orphan_deleted} 条（回收 {format_storage_quota_size(released_bytes)}）')
    if oss_orphan_deleted > 0:
        summary_lines.append(f'清理 OSS 孤儿文件 {oss_orphan_deleted} 个')
    if reaudit_submitted > 0:
        summary_lines.append(f'重新提交审核 {reaudit_submitted} 个文件')
    if db_orphan_deleted == 0 and oss_orphan_deleted == 0 and reaudit_submitted == 0:
        summary_lines.append('数据一致，无需修复')

    content_text = '\n'.join(summary_lines)
    title_text = '存储空间校验完成'

    return {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [safe_uid] if safe_uid else [],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f'system_storage_sync:{safe_uid}:{int(now_ts())}',
        'message_type': 'system_storage_sync',
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'title': title_text,
            'content': content_text,
            'audit_kind': 'storage_sync',
            'upload_files_total': upload_files_total,
            'oss_files_total': oss_files_total,
            'db_orphan_deleted': db_orphan_deleted,
            'oss_orphan_deleted': oss_orphan_deleted,
            'released_bytes': released_bytes,
            'released_bytes_text': format_storage_quota_size(released_bytes),
            'reaudit_submitted': reaudit_submitted,
            'actual_used_bytes': actual_used_bytes,
            'actual_used_bytes_text': format_storage_quota_size(actual_used_bytes),
            'quota_info': quota_info,
            'action_text': '前往查看',
            'action_type': 'view_storage_gallery'
        }
    }
