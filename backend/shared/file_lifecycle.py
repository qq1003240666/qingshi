from typing import Any, Dict, Optional, List

from config import DEFAULT_USER_STORAGE_LIMIT_BYTES
from shared.time_utils import format_time_text
from utils.mongodb_utils import db_operator


def get_storage_quota(uid: str) -> Dict[str, Any]:
    """获取用户存储配额记录。
    所有用户在注册时已创建 user_storage_quota 记录，此处只读取不初始化。
    """
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {}
    result = db_operator.find_one('user_storage_quota', {'uid': safe_uid})
    return result['data'] if result['success'] and result['data'] else {}


def get_or_init_user_storage_quota(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {}
    result = db_operator.find_one('user_storage_quota', {'uid': safe_uid})
    if result['success'] and result['data']:
        return result['data']
    quota_document = {
        'base_storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES,
        'last_pay_order_no': '',
        'reserved_bytes': 0,
        'storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES,
        'total_gift_quota_bytes': 0,
        'total_paid_quota_bytes': 0,
        'total_invited_quota_bytes': 0,
        'uid': safe_uid,
        'used_bytes': 0,
        # 邀请相关字段（原 user_invite_codes / invite_records 合并入此）
        'invite_code': '',
        'invite_count': 0,
        'invite_records': [],
        'invite_code_created_at': '',
        'invited_by_uid': '',
        'invited_by_code': '',
        'invited_at': '',
    }
    db_operator.update_one('user_storage_quota', {'uid': safe_uid}, quota_document, upsert=True, use_set=True)
    result = db_operator.find_one('user_storage_quota', {'uid': safe_uid})
    return result['data'] if result['success'] else {}


def update_upload_file_lifecycle(upload_file_id: str, usage_status: Optional[str] = None, audit_status: Optional[str] = None, extra_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    update_data = {}
    if usage_status is not None:
        update_data['usage_status'] = str(usage_status or '').strip()
    if audit_status is not None:
        update_data['audit_status'] = str(audit_status or '').strip()
    if isinstance(extra_data, dict) and extra_data:
        update_data.update(extra_data)
    if not update_data:
        return {'success': False, 'message': '无更新字段'}
    return db_operator.update_one('upload_files', {'upload_file_id': str(upload_file_id or '').strip()}, update_data, upsert=False, use_set=True)


def update_upload_file_audit_fields(upload_file_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
    return db_operator.update_one('upload_files', {'upload_file_id': str(upload_file_id or '').strip()}, update_data, upsert=False, use_set=True)


def batch_set_upload_files_usage_status(upload_file_ids: List[str], usage_status: str) -> Dict[str, Any]:
    safe_ids = [str(fid or '').strip() for fid in (upload_file_ids or []) if str(fid or '').strip()]
    if not safe_ids:
        return {'success': False, 'message': '无文件ID'}
    collection = db_operator.get_collection('upload_files')
    if collection is None:
        return {'success': False, 'message': '集合不可用'}
    collection.update_many({'upload_file_id': {'$in': safe_ids}}, {'$set': {'usage_status': str(usage_status or '').strip()}})
    return {'success': True, 'message': '批量更新成功'}


def cleanup_upload_files_and_release_quota(upload_file_list: List[Any], scene_name: str = '文件') -> Dict[str, Any]:
    normalized_upload_files = [item for item in (upload_file_list or []) if isinstance(item, dict)]
    if not normalized_upload_files:
        safe_ids = [str(fid or '').strip() for fid in (upload_file_list or []) if str(fid or '').strip()]
        if not safe_ids:
            return {'success': False, 'message': '无文件ID'}
        for upload_file_id in safe_ids:
            upload_file = db_operator.find_one('upload_files', {'upload_file_id': upload_file_id})
            if upload_file['success'] and upload_file['data']:
                normalized_upload_files.append(upload_file['data'])
    if not normalized_upload_files:
        return {'success': True, 'message': '无匹配文件需要清理'}
    from modules.common.service import cleanup_upload_files_and_release_quota as cleanup_upload_files_with_documents

    return cleanup_upload_files_with_documents(normalized_upload_files, scene_name)


def resolve_upload_file_usage_status(upload_file: Dict[str, Any]) -> str:
    return str(upload_file.get('usage_status', '') or upload_file.get('status', '')).strip().lower()


def resolve_upload_file_audit_status(upload_file: Dict[str, Any]) -> str:
    return str(upload_file.get('audit_status', '')).strip().lower()


def normalize_upload_file_status_filter(status_filter: Any) -> list:
    if isinstance(status_filter, list):
        return [str(item or '').strip().lower() for item in status_filter if str(item or '').strip()]
    safe_value = str(status_filter or '').strip().lower()
    return [safe_value] if safe_value else []


def build_upload_file_status(usage_status: Any, audit_status: Any = None) -> str:
    safe_usage_status = str(usage_status or '').strip().lower() or 'pending'
    safe_audit_status = str(audit_status or '').strip().lower() or 'pending'
    if safe_usage_status == 'deleted' or safe_audit_status == 'deleted':
        return 'deleted'
    if safe_usage_status == 'invalid' or safe_audit_status == 'invalid':
        return 'invalid'
    if safe_usage_status == 'active' and safe_audit_status == 'active':
        return 'active'
    if safe_usage_status == 'active' and safe_audit_status == 'pending':
        return 'checking'
    return 'pending'


def build_upload_file_status_query(usage_status_filter: Any, audit_status_filter: Any) -> Dict[str, Any]:
    query = {}
    usage_list = normalize_upload_file_status_filter(usage_status_filter)
    audit_list = normalize_upload_file_status_filter(audit_status_filter)
    if usage_list:
        if len(usage_list) == 1:
            query['usage_status'] = usage_list[0]
        else:
            query['usage_status'] = {'$in': usage_list}
    if audit_list:
        if len(audit_list) == 1:
            query['audit_status'] = audit_list[0]
        else:
            query['audit_status'] = {'$in': audit_list}
    return query


def get_upload_file_by_id(upload_file_id: str) -> Dict[str, Any]:
    result = db_operator.find_one('upload_files', {'upload_file_id': str(upload_file_id or '').strip()})
    return result['data'] if result['success'] and result['data'] else {}
