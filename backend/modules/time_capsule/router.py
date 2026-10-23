"""time_capsule FastAPI 路由注册。

路由前缀：/time_capsule
接口：
- POST /time_capsule/create        创建胶囊
- POST /time_capsule/my_list        我发送的胶囊列表
- POST /time_capsule/received_list  我收到的胶囊列表
- POST /time_capsule/detail         胶囊详情（send/receive 两视角）
- POST /time_capsule/mark_read      接收人标记已读
- POST /time_capsule/delete         删除胶囊（仅发送人）
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.audit_trigger import audit_text_fields_before_save
from shared.file_lifecycle import batch_set_upload_files_usage_status
from shared.time_utils import format_time_text
from shared.uid_utils import generate_time_capsule_id
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

from modules.time_capsule.service import (
    normalize_create_time_capsule_request,
    validate_time_capsule_receivers,
    validate_time_capsule_media_assets,
    get_time_capsule_cover_url,
    build_time_capsule_document,
    build_time_capsule_receiver_documents,
    build_time_capsule_response,
    build_time_capsule_list_item,
    is_time_capsule_unlockable,
    get_deletable_time_capsule,
    format_time_capsule_datetime_text,
)
from modules.common.service import cleanup_upload_files_and_release_quota  # 2-arg version with OSS deletion

logger = get_logger('TIME_CAPSULE')

router = APIRouter(prefix='/time_capsule', tags=['Time Capsule'])


@router.post('/create')
async def create_time_capsule(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """创建时光胶囊：参数归一化 → 文本审核 → 接收人校验 → 媒体校验 → 写入主表与接收关系表 → 标记媒体为 active"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        normalized_result = normalize_create_time_capsule_request(request_data or {}, current_uid)
        if not normalized_result['success']:
            return build_api_response(400, normalized_result['message'])
        text_audit_result = audit_text_fields_before_save(current_uid, 'time_capsule_create', {
            'title': normalized_result['data'].get('title', ''),
            'text_content': normalized_result['data'].get('text_content', '')
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        receiver_validate_result = validate_time_capsule_receivers(current_uid, normalized_result['data'].get('receiver_uid_list', []))
        if not receiver_validate_result['success']:
            return build_api_response(400, receiver_validate_result['message'])
        media_validate_result = validate_time_capsule_media_assets(current_uid, normalized_result['data'].get('media_list', []))
        if not media_validate_result['success']:
            return build_api_response(400, media_validate_result['message'])
        normalized_data = {**normalized_result['data'], 'media_list': media_validate_result['data'].get('media_list', [])}
        media_upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in (normalized_data.get('media_list') or []) if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()]
        normalized_data['cover_url'] = get_time_capsule_cover_url(normalized_data.get('media_list', []))
        capsule_id = generate_time_capsule_id()
        capsule_document = build_time_capsule_document(capsule_id, current_uid, normalized_data)
        receiver_documents = build_time_capsule_receiver_documents(capsule_document)
        transaction_result = db_operator.transaction_operation([
            {'collection': 'time_capsules', 'operation': 'insert_one', 'document': capsule_document},
            {'collection': 'time_capsule_receivers', 'operation': 'insert_many', 'documents': receiver_documents, 'ordered': True}
        ])
        if not transaction_result['success']:
            return build_api_response(500, '创建时光胶囊失败')
        if media_upload_file_id_list:
            usage_result = batch_set_upload_files_usage_status(media_upload_file_id_list, 'active')
            if not usage_result['success']:
                return build_api_response(500, usage_result['message'])
        logger.info('创建时光胶囊成功 | sender_uid: %s | capsule_id: %s | receiver_count: %s | media_count: %s', current_uid, capsule_id, len(receiver_documents), len(normalized_data.get('media_list', [])))
        capsule_response = build_time_capsule_response(capsule_document)
        return build_api_response(200, '时光胶囊创建成功', {'capsule_id': capsule_id, 'capsule_data': capsule_response})
    except Exception:
        logger.exception('创建时光胶囊接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/my_list')
async def get_my_time_capsule_list(token: Optional[str] = Depends(oauth2_scheme)):
    """查询我发送的胶囊列表（按 created_at 倒序，最多 200 条）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        capsule_result = db_operator.find_many('time_capsules', query={'sender_uid': current_uid, 'status': 'active'}, sort=[('created_at', -1)], limit=200)
        if not capsule_result['success']:
            return build_api_response(500, '查询时光胶囊列表失败')
        capsule_list = []
        for capsule_document in capsule_result.get('data') or []:
            capsule_item = build_time_capsule_response(capsule_document)
            capsule_list.append(build_time_capsule_list_item(capsule_item))
        return build_api_response(200, '获取时光胶囊列表成功', {'list': capsule_list})
    except Exception:
        logger.exception('获取我发送的时光胶囊列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/received_list')
async def get_received_time_capsule_list(token: Optional[str] = Depends(oauth2_scheme)):
    """查询我收到的胶囊：先查 time_capsule_receivers，再批量关联 time_capsules 主表，组装解锁/已读状态"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        receiver_result = db_operator.find_many('time_capsule_receivers', query={'receiver_uid': current_uid}, sort=[('unlock_at', -1), ('created_at', -1)], limit=200)
        if not receiver_result['success']:
            return build_api_response(500, '查询收到的时光胶囊失败')
        capsule_id_list = [str(item.get('capsule_id', '')).strip() for item in (receiver_result.get('data') or []) if str(item.get('capsule_id', '')).strip()]
        capsule_data_map = {}
        if capsule_id_list:
            capsule_document_result = db_operator.find_many('time_capsules', query={'capsule_id': {'$in': capsule_id_list}, 'status': 'active'}, projection={'capsule_id': 1, 'sender_uid': 1, 'title': 1, 'cover_url': 1, 'unlock_date': 1, 'unlock_at': 1, 'receiver_uid_list': 1, 'receiver_count': 1, 'created_at': 1, 'updated_at': 1, 'content_type': 1}, limit=len(capsule_id_list))
            if not capsule_document_result['success']:
                return build_api_response(500, '查询时光胶囊解锁时间失败')
            capsule_data_map = {str(item.get('capsule_id', '')).strip(): item for item in (capsule_document_result.get('data') or []) if str(item.get('capsule_id', '')).strip()}
        receiver_list = []
        for receiver_document in receiver_result.get('data') or []:
            capsule_id = str(receiver_document.get('capsule_id', '')).strip()
            capsule_document = capsule_data_map.get(capsule_id, {}) or {}
            if not capsule_document:
                continue
            receiver_unlock_at = receiver_document.get('unlock_at')
            actual_unlock_at = capsule_document.get('unlock_at', receiver_unlock_at)
            is_unlocked = is_time_capsule_unlockable(actual_unlock_at)
            receiver_list.append({
                'capsule_id': capsule_id,
                'sender_uid': str(capsule_document.get('sender_uid', receiver_document.get('sender_uid', ''))).strip(),
                'content_type': str(capsule_document.get('content_type', 'mixed_media')).strip() or 'mixed_media',
                'cover_url': str(capsule_document.get('cover_url', '')).strip(),
                'receiver_uid_list': [str(uid or '').strip() for uid in (capsule_document.get('receiver_uid_list', []) if isinstance(capsule_document.get('receiver_uid_list', []), list) else []) if str(uid or '').strip()],
                'receiver_count': int(capsule_document.get('receiver_count', 0) or 0),
                'unlock_date': str(capsule_document.get('unlock_date', '')).strip(),
                'unlock_at': format_time_capsule_datetime_text(actual_unlock_at),
                'is_unlocked': is_unlocked,
                'can_view_content': False,
                'status': 'active',
                'read_status': str(receiver_document.get('read_status', 'unread')).strip() or 'unread',
                'is_read': str(receiver_document.get('read_status', 'unread')).strip() == 'read',
                'read_at': format_time_capsule_datetime_text(receiver_document.get('read_at')),
                'create_time': format_time_capsule_datetime_text(capsule_document.get('created_at') or receiver_document.get('created_at')),
                'updated_at': format_time_capsule_datetime_text(capsule_document.get('updated_at')),
                'receiver_unlock_at': format_time_capsule_datetime_text(receiver_unlock_at)
            })
        receiver_list.sort(key=lambda item: (0 if not item.get('is_read') else 1, -parse_time_text_to_ts_safe(item.get('unlock_at'))))
        return build_api_response(200, '获取收到的时光胶囊成功', {'list': receiver_list})
    except Exception:
        logger.exception('获取收到的时光胶囊列表接口执行失败')
        return build_api_response(500, '内部错误')


def parse_time_text_to_ts_safe(time_text):
    """安全解析时间为时间戳，失败返回 0（用于列表排序）"""
    from shared.time_utils import parse_time_text_to_ts
    try:
        return parse_time_text_to_ts(time_text)
    except Exception:
        return 0


@router.post('/detail')
async def get_time_capsule_detail(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """胶囊详情：source=send 走发送人视角，source=receive 走接收人视角；未解锁时隐藏正文和媒体"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        capsule_id = str(request_data.get('capsule_id', '')).strip()
        source = str(request_data.get('source', 'send')).strip().lower() or 'send'
        if not capsule_id:
            return build_api_response(400, '缺少 capsule_id')
        if source not in {'send', 'receive'}:
            source = 'send'
        receiver_relation = {}
        if source == 'receive':
            receiver_result = db_operator.find_one('time_capsule_receivers', {'capsule_id': capsule_id, 'receiver_uid': current_uid})
            if not receiver_result['success']:
                return build_api_response(500, '查询接收关系失败')
            receiver_relation = receiver_result['data'] or {}
            if not receiver_relation:
                return build_api_response(404, '未找到对应的时光胶囊')
        capsule_query = {'capsule_id': capsule_id, 'status': 'active'}
        if source == 'send':
            capsule_query['sender_uid'] = current_uid
        capsule_result = db_operator.find_one('time_capsules', capsule_query)
        if not capsule_result['success']:
            return build_api_response(500, '查询时光胶囊详情失败')
        capsule_document = capsule_result['data'] or {}
        if not capsule_document:
            return build_api_response(404, '未找到时光胶囊详情')
        capsule_data = build_time_capsule_response(capsule_document)
        can_view_content = capsule_data.get('is_unlocked', False)
        if not can_view_content:
            capsule_data['text_content'] = ''
            capsule_data['media_list'] = []
        capsule_data['source'] = source
        capsule_data['can_view_content'] = can_view_content
        if source == 'receive':
            capsule_data['read_status'] = str(receiver_relation.get('read_status', 'unread')).strip() or 'unread'
            capsule_data['is_read'] = capsule_data['read_status'] == 'read'
            capsule_data['read_at'] = format_time_capsule_datetime_text(receiver_relation.get('read_at'))
        else:
            capsule_data['read_status'] = ''
            capsule_data['is_read'] = False
            capsule_data['read_at'] = ''
        return build_api_response(200, '获取时光胶囊详情成功', capsule_data)
    except Exception:
        logger.exception('获取时光胶囊详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/mark_read')
async def mark_time_capsule_read(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """接收人标记已读：必须胶囊已解锁，重复标记返回当前状态"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        capsule_id = str(request_data.get('capsule_id', '')).strip()
        if not capsule_id:
            return build_api_response(400, '缺少 capsule_id')
        receiver_result = db_operator.find_one('time_capsule_receivers', {'capsule_id': capsule_id, 'receiver_uid': current_uid})
        if not receiver_result['success']:
            return build_api_response(500, '查询接收关系失败')
        receiver_document = receiver_result['data'] or {}
        if not receiver_document:
            return build_api_response(404, '未找到对应的时光胶囊')
        capsule_result = db_operator.find_one('time_capsules', {'capsule_id': capsule_id, 'status': 'active'}, projection={'capsule_id': 1, 'unlock_at': 1})
        if not capsule_result['success']:
            return build_api_response(500, '查询时光胶囊解锁时间失败')
        capsule_document = capsule_result['data'] or {}
        if not capsule_document:
            return build_api_response(404, '未找到时光胶囊详情')
        if not is_time_capsule_unlockable(capsule_document.get('unlock_at')):
            return build_api_response(400, '胶囊尚未解锁')
        if str(receiver_document.get('read_status', 'unread')).strip() == 'read':
            return build_api_response(200, '已是已读状态', {'capsule_id': capsule_id, 'read_status': 'read', 'read_at': format_time_capsule_datetime_text(receiver_document.get('read_at'))})
        read_at = format_time_text()
        update_result = db_operator.update_one('time_capsule_receivers', {'capsule_id': capsule_id, 'receiver_uid': current_uid}, {'$set': {'read_status': 'read', 'read_at': read_at, 'updated_at': read_at}}, upsert=False, use_set=False)
        if not update_result['success']:
            return build_api_response(500, '更新已读状态失败')
        return build_api_response(200, '标记已读成功', {'capsule_id': capsule_id, 'read_status': 'read', 'read_at': read_at})
    except Exception:
        logger.exception('标记时光胶囊已读接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete')
async def delete_time_capsule(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """删除胶囊：仅发送人可删，先清理 OSS 媒体+释放配额，再事务删除主表与接收关系"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        capsule_validate_result = get_deletable_time_capsule(current_uid, request_data.get('capsule_id', ''))
        if not capsule_validate_result['success']:
            return build_api_response(400, capsule_validate_result['message'])
        capsule_document = capsule_validate_result['data'].get('capsule', {}) or {}
        upload_file_map = capsule_validate_result['data'].get('upload_file_map', {}) or {}
        capsule_id = str(capsule_document.get('capsule_id', '')).strip()
        media_cleanup_result = cleanup_upload_files_and_release_quota(list(upload_file_map.values()), '时光胶囊')
        if not media_cleanup_result['success']:
            return build_api_response(500, media_cleanup_result['message'], media_cleanup_result.get('data', {}))
        transaction_result = db_operator.transaction_operation([
            {'collection': 'time_capsules', 'operation': 'delete_one', 'query': {'capsule_id': capsule_id, 'sender_uid': current_uid, 'status': 'active'}},
            {'collection': 'time_capsule_receivers', 'operation': 'delete_many', 'query': {'capsule_id': capsule_id}}
        ])
        if not transaction_result['success']:
            return build_api_response(500, '删除胶囊后更新数据库失败')
        upload_file_id_list = list(upload_file_map.keys())
        logger.info('时光胶囊删除成功 | uid: %s | capsule_id: %s | media_count: %s | released_bytes: %s', current_uid, capsule_id, len(upload_file_id_list), int(media_cleanup_result['data'].get('released_bytes', 0) or 0))
        return build_api_response(200, '删除胶囊成功', {'capsule_id': capsule_id, 'deleted_media_count': len(upload_file_id_list), 'released_bytes': int(media_cleanup_result['data'].get('released_bytes', 0) or 0)})
    except Exception:
        logger.exception('删除时光胶囊接口执行失败')
        return build_api_response(500, '内部错误')
