"""
消息模块 - 基础路由
所有消息接口统一以 /message 为前缀。
基础功能：消息列表、消息详情、标记已读、未读数量。
审批操作（同意/拒绝）见 action_router.py。
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger
from modules.message.service import (
    build_message_list_query,
    build_message_list_item,
    build_message_detail_data,
    get_unread_message_count_for_user,
)
from utils.mongodb_utils import db_operator
from shared.time_utils import parse_request_int_field

logger = get_logger('MESSAGE')

router = APIRouter(prefix='/message')


@router.post('/get_message_list')
async def get_message_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        tab = str(request_data.get('tab', 'all')).strip().lower() or 'all'
        page = parse_request_int_field(request_data.get('page', 1), default=1)
        page_size = parse_request_int_field(request_data.get('page_size', 20), default=20)
        if page is None:
            return build_api_response(400, 'page 格式无效')
        if page_size is None:
            return build_api_response(400, 'page_size 格式无效')
        page = max(page, 1)
        page_size = max(min(page_size, 50), 1)
        query = build_message_list_query(tab, current_uid)
        collection = db_operator.get_collection('messages')
        if collection is None:
            return build_api_response(500, 'messages 集合不可用')
        skip_count = (page - 1) * page_size
        aggregate_pipeline = [
            {'$match': query},
            {
                '$addFields': {
                    '_safe_recv_uids': {'$ifNull': ['$recv_uids', []]},
                    '_safe_read_uids': {'$ifNull': ['$read_uids', []]},
                }
            },
            {
                '$addFields': {
                    '_is_unread': {
                        '$and': [
                            {'$in': [current_uid, '$_safe_recv_uids']},
                            {'$not': {'$in': [current_uid, '$_safe_read_uids']}},
                        ]
                    }
                }
            },
            {'$sort': {'_is_unread': -1, 'carete_at': -1, 'message_id': -1}},
            {'$skip': skip_count},
            {'$limit': page_size + 1},
            {'$project': {'_safe_recv_uids': 0, '_safe_read_uids': 0, '_is_unread': 0}},
        ]
        document_list = list(collection.aggregate(aggregate_pipeline))
        has_more = len(document_list) > page_size
        if has_more:
            document_list = document_list[:page_size]
        message_list = []
        for item in document_list:
            if isinstance(item, dict):
                item.pop('_id', None)
                message_list.append(build_message_list_item(item))
        return {'code': 200, 'message': '获取消息列表成功', 'message_list': message_list, 'data': {'list': message_list, 'has_more': has_more, 'page': page, 'page_size': page_size}}
    except Exception:
        logger.exception('获取消息列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_message_detail')
async def get_message_detail(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        message_id = str(request_data.get('message_id', '')).strip()
        if not message_id:
            return build_api_response(400, '缺少 message_id')
        message_result = db_operator.find_one('messages', {'message_id': message_id})
        if not message_result['success']:
            return build_api_response(500, '查询消息失败')
        message_document = message_result['data'] or {}
        if not message_document:
            return build_api_response(404, '消息不存在')
        recv_uids = [str(item).strip() for item in (message_document.get('recv_uids') or []) if str(item).strip()]
        if current_uid != str(message_document.get('sender_uid', '')).strip() and current_uid not in recv_uids:
            return build_api_response(500, '没有查看该消息的权限')
        message_data = build_message_detail_data(message_document)
        return {'code': 200, 'message': '获取消息详情成功', 'message_data': message_data, 'data': {'message_data': message_data}}
    except Exception:
        logger.exception('获取消息详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_unread_message_count')
async def get_unread_message_count(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = get_unread_message_count_for_user(current_uid)
        if not result.get('success'):
            return build_api_response(500, result.get('message', '获取未读消息数量失败'))
        return build_api_response(200, '获取未读消息数量成功', result.get('data', {}))
    except Exception:
        logger.exception('获取未读消息数量接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/read_message')
async def read_message(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        message_id = str(request_data.get('message_id', '')).strip()
        if not message_id:
            return build_api_response(400, '缺少 message_id')
        message_result = db_operator.find_one('messages', {'message_id': message_id})
        if not message_result['success']:
            return build_api_response(500, '查询消息失败')
        message_document = message_result['data'] or {}
        if not message_document:
            return build_api_response(404, '消息不存在')
        recv_uids = [str(item).strip() for item in (message_document.get('recv_uids') or []) if str(item).strip()]
        if current_uid != str(message_document.get('sender_uid', '')).strip() and current_uid not in recv_uids:
            return build_api_response(500, '没有标记该消息已读的权限')
        read_uids = [str(item).strip() for item in (message_document.get('read_uids') or []) if str(item).strip()]
        if current_uid not in read_uids:
            read_uids.append(current_uid)
            update_result = db_operator.update_one('messages', {'message_id': message_id}, {'read_uids': read_uids}, upsert=False, use_set=True)
            if not update_result['success']:
                return build_api_response(500, '更新消息已读状态失败')
        latest_result = db_operator.find_one('messages', {'message_id': message_id})
        latest_message_document = latest_result['data'] if latest_result['success'] else message_document
        message_data = build_message_detail_data(latest_message_document)
        return {'code': 200, 'message': '消息已读', 'message_data': message_data, 'data': {'message_data': message_data}}
    except Exception:
        logger.exception('标记消息已读接口执行失败')
        return build_api_response(500, '内部错误')


# 引入审批操作路由（消息同意/拒绝）
from modules.message.action_router import router as action_router
router.include_router(action_router)
