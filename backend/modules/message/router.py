"""
Router for message module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.audit_trigger import audit_text_fields_before_save
from utils.logging_utils import get_logger

logger = get_logger('MESSAGE')

router = APIRouter()

from modules.message.service import *

# Lazy imports to avoid circular dependencies
from modules.family.service import apply_add_family_member_action, apply_delete_family_member_action
from modules.career.service import apply_event_participant_invite_action
from modules.organization.service import apply_org_member_message_action, apply_add_org_relation_member_action, apply_delete_org_relation_member_action

@router.post('/message_action')
async def message_action(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        message_id = str(request_data.get('message_id', '')).strip()
        action = str(request_data.get('action', '')).strip().lower()
        comment = str(request_data.get('comment', '')).strip()
        if not message_id or action not in {'approved', 'refuse'}:
            return build_api_response(400, '缺少 message_id 或 action 非法')

        # 文字内容审核（审批备注）
        if comment:
            audit_result = audit_text_fields_before_save(current_uid, 'comment', {'comment': comment})
            if not audit_result.get('success'):
                return build_api_response(400, audit_result.get('message', '内容审核未通过'))

        message_result = db_operator.find_one('messages', {'message_id': message_id})
        if not message_result['success']:
            return build_api_response(500, '查询消息失败')
        message_document = message_result['data'] or {}
        if not message_document:
            return build_api_response(404, '消息不存在')
        recv_uids = [str(item).strip() for item in (message_document.get('recv_uids') or []) if str(item).strip()]
        if current_uid not in recv_uids:
            return build_api_response(500, '没有处理该消息的权限')
        if bool(message_document.get('executed_status', False)):
            return build_api_response(400, '该消息已处理')
        message_type = str(message_document.get('message_type', '')).strip()
        now_text = format_time_text()
        group_update_result = apply_message_group_decision(message_document, current_uid, action, comment, now_text)
        if not group_update_result['success']:
            return build_api_response(400, group_update_result['message'])
        next_approval_groups = group_update_result['data']['approval_groups']
        if action == 'refuse':
            db_operator.update_one('messages', {'message_id': message_id}, {
                'message_status': 'refuse',
                'executed_status': True,
                'executed_at': now_text,
                'biz_key': '',
                'approval_groups': next_approval_groups,
            }, upsert=False, use_set=True)
            return build_api_response(200, '处理消息成功', {'message_id': message_id, 'action': action})
        all_group_approved = all(str(item.get('approver_status', 'pending')).strip() == 'approved' for item in next_approval_groups)
        if not all_group_approved:
            db_operator.update_one('messages', {'message_id': message_id}, {
                'approval_groups': next_approval_groups,
                'message_status': 'approval',
            }, upsert=False, use_set=True)
            return build_api_response(200, '审批已记录，等待其他审批组处理', {'message_id': message_id, 'action': action})
        db_operator.update_one('messages', {'message_id': message_id}, {
            'approval_groups': next_approval_groups,
            'message_status': 'approval',
        }, upsert=False, use_set=True)
        if message_type == 'event_participant_invite':
            handle_result = apply_event_participant_invite_action(message_document, approved=True)
        elif message_type == 'add_family_member':
            handle_result = apply_add_family_member_action(message_document, approved=True)
        elif message_type == 'del_family_member':
            handle_result = apply_delete_family_member_action(message_document, approved=True)
        elif message_type in {'add_org_member_invite', 'add_org_member_apply'}:
            handle_result = apply_org_member_message_action(message_document, approved=True)
        elif message_type == 'add_org_member':
            handle_result = apply_add_org_relation_member_action(message_document, approved=True)
        elif message_type == 'del_org_member':
            handle_result = apply_delete_org_relation_member_action(message_document, approved=True)
        else:
            handle_result = {'success': False, 'message': '当前消息类型暂不支持处理'}
        if not handle_result['success']:
            error_update_data = {
                'message_status': 'error',
                'executed_status': True,
                'executed_at': now_text,
                'biz_key': '',
                'approval_groups': next_approval_groups,
                'execute_message': str(handle_result.get('message', '')).strip(),
            }
            db_operator.update_one('messages', {'message_id': message_id}, error_update_data, upsert=False, use_set=True)
            return build_api_response(200, f"审批已完成，但消息执行失败：{handle_result['message']}", {
                'message_id': message_id,
                'action': action,
                'execute_success': False,
                'execute_message': handle_result['message']
            })
        update_data = {
            'message_status': 'approved',
            'executed_status': True,
            'executed_at': now_text,
            'biz_key': '',
            'approval_groups': next_approval_groups
        }
        db_operator.update_one('messages', {'message_id': message_id}, update_data, upsert=False, use_set=True)
        response_data = {'message_id': message_id, 'action': action}
        handle_data = handle_result.get('data', {}) if isinstance(handle_result.get('data'), dict) else {}
        frontend_action = handle_data.get('frontend_action', {}) if isinstance(handle_data.get('frontend_action'), dict) else {}
        if frontend_action:
            response_data['frontend_action'] = frontend_action
        return build_api_response(200, '处理消息成功', response_data)
    except Exception:
        logger.exception('处理消息接口执行失败')
        return build_api_response(500, '内部错误')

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
