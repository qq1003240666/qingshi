"""
Router for career module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.wechat_openapi import generate_platform_qrcode
from utils.logging_utils import get_logger

logger = get_logger('CAREER')

router = APIRouter()

from modules.career.service import *
from modules.career.share_router import router as share_router
router.include_router(share_router)

@router.post('/get_career_list')
async def get_career_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        target_info = resolve_career_target(request_data, current_uid)
        target_type = str(target_info.get('of_type', 'user')).strip() or 'user'
        target_id = str(target_info.get('of_id', '')).strip()
        if not target_id:
            return build_api_response(400, '缺少生涯目标')
        user_access = None
        if target_type == 'organization':
            if not can_access_career_target(current_uid, 'organization', target_id, require_manage=False):
                return build_api_response(403, '非本组织成员不可访问组织生涯')
        else:
            if not ensure_existing_user_uid(target_id):
                return build_api_response(404, '生涯目标用户不存在')
            user_access = resolve_user_career_access(current_uid, target_id)
            if user_access['mode'] == 'denied':
                return {
                    'code': 200,
                    'message': user_access.get('message') or '无权查看对方生涯',
                    'career_access': 'denied',
                    'career_list': [],
                    'event_id_list': [],
                    'event_list': [],
                }
        timeline_document = ensure_career_timeline_document(target_id, target_type, target_id)
        career_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        apply_privacy_filter = True
        if user_access and user_access['mode'] == 'shared':
            allowed_ids = set(get_shared_career_event_ids(user_access['share_id']))
            career_list = [item for item in career_list if isinstance(item, dict) and str(item.get('event_id', '')).strip() in allowed_ids]
            apply_privacy_filter = False
        else:
            career_list = filter_career_event_link_list_by_permission(career_list, current_uid, target_id, target_type, target_id)
        event_id_list = [str(item.get('event_id', '')).strip() for item in career_list if str(item.get('event_id', '')).strip()]
        content_preview_limit = parse_request_int_field(request_data.get('content_preview_limit'), default=CAREER_EVENT_CONTENT_PREVIEW_LIMIT)
        event_list = build_career_event_list_from_link_items(
            career_list,
            current_uid,
            target_id,
            target_type,
            target_id,
            content_preview_limit=content_preview_limit,
            apply_privacy_filter=apply_privacy_filter,
        )
        result = {
            'code': 200,
            'message': '获取生涯列表成功',
            'career_list': career_list,
            'event_id_list': event_id_list,
            'event_list': event_list,
        }
        if user_access is not None:
            result['career_access'] = user_access['mode']
        return result
    except Exception:
        logger.exception('获取生涯列表接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_event')
async def get_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        result = db_operator.find_one('career_events', {'event_id': event_id})
        if not result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        career_link_item = get_career_event_link_item(str(event_document.get('of_uid', '')).strip(), event_id, event_of_type, event_of_id)
        owner_uid = str(event_document.get('of_uid', '')).strip()
        view_allowed = True
        if event_of_type == 'user':
            user_access = resolve_user_career_access(current_uid, owner_uid)
            if user_access['mode'] == 'denied':
                return build_api_response(403, user_access.get('message') or '没有查看该事件的权限')
            if user_access['mode'] == 'shared':
                view_allowed = event_id in set(get_shared_career_event_ids(user_access['share_id']))
            else:
                view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
        else:
            view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
        if not view_allowed:
            return build_api_response(403, '没有查看该事件的权限')
        if career_link_item:
            event_document['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
            event_document['designated_uid'] = [str(item).strip() for item in (career_link_item.get('designated_uid') or []) if str(item).strip()]
        event_document['media_list'] = sanitize_career_media_list_for_output(event_document.get('media_list', []), str(event_document.get('of_uid', '')).strip())
        return {'code': 200, 'message': '获取事件成功', 'event_data': event_document, 'data': {'event_data': event_document}}
    except Exception:
        logger.exception('获取事件详情接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_events')
async def get_events(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        event_ids = [str(item).strip() for item in (request_data.get('event_ids') or []) if str(item).strip()]
        if not event_ids:
            return {'code': 200, 'message': '获取事件成功', 'event_list': [], 'data': {'event_list': []}}
        collection = db_operator.get_collection('career_events')
        if collection is None:
            return build_api_response(500, 'career_events 集合不可用')
        document_list = list(collection.find({'event_id': {'$in': event_ids}}))
        event_list = []
        for item in document_list:
            if not isinstance(item, dict):
                continue
            item.pop('_id', None)
            event_of_type = str(item.get('of_type', 'user')).strip() or 'user'
            event_of_id = str(item.get('of_id', item.get('of_uid', ''))).strip() or str(item.get('of_uid', '')).strip()
            owner_uid = str(item.get('of_uid', '')).strip()
            event_id_val = str(item.get('event_id', '')).strip()
            career_link_item = get_career_event_link_item(owner_uid, event_id_val, event_of_type, event_of_id)
            view_allowed = True
            if event_of_type == 'user':
                user_access = resolve_user_career_access(current_uid, owner_uid)
                if user_access['mode'] == 'denied':
                    continue
                if user_access['mode'] == 'shared':
                    view_allowed = event_id_val in set(get_shared_career_event_ids(user_access['share_id']))
                else:
                    view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
            else:
                view_allowed = (not career_link_item) or can_view_career_event_link_item(current_uid, owner_uid, career_link_item, event_of_type, event_of_id)
            if not view_allowed:
                continue
            if career_link_item:
                item['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
                item['designated_uid'] = [str(uid).strip() for uid in (career_link_item.get('designated_uid') or []) if str(uid).strip()]
            item = build_career_event_summary_for_list(item)
            item['media_list'] = sanitize_career_media_list_for_output(item.get('media_list', []), owner_uid)
            event_list.append(item)
        event_list.sort(key=lambda item: event_ids.index(str(item.get('event_id', '')).strip()) if str(item.get('event_id', '')).strip() in event_ids else 999999)
        return {'code': 200, 'message': '获取事件成功', 'event_list': event_list, 'data': {'event_list': event_list}}
    except Exception:
        logger.exception('批量获取事件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/add_event')
async def add_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_info = resolve_career_target(request_data, current_uid)
        target_type = str(target_info.get('of_type', 'user')).strip() or 'user'
        target_id = str(target_info.get('of_id', '')).strip()
        if target_type == 'organization':
            if not target_id:
                return build_api_response(400, '缺少组织 ID')
            if not can_access_career_target(current_uid, 'organization', target_id, require_manage=True):
                return build_api_response(403, '没有新增该组织事件的权限')
            target_uid = current_uid
        else:
            target_uid = target_id
            if not target_uid:
                return build_api_response(400, '缺少事件归属 uid')
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有针对此目标新增事件的权限')
        normalized_result = normalize_career_event_payload(request_data)
        if not normalized_result['success']:
            return build_api_response(400, normalized_result['message'])
        normalized_data = normalized_result['data']
        normalized_data['of_type'] = target_type
        normalized_data['of_id'] = target_id
        text_audit_result = audit_text_fields_before_save(target_uid, 'add_event', {
            'title': normalized_data.get('title', ''),
            'content': normalized_data.get('content', '')
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        media_validate_result = validate_career_media_assets(target_uid, normalized_data.get('media_list', []))
        if not media_validate_result['success']:
            return build_api_response(400, media_validate_result['message'])
        normalized_data['media_list'] = media_validate_result['data'].get('media_list', [])
        created_at_text = format_time_text()
        event_id = generate_career_event_id()
        requested_participant_uids = []
        if target_type == 'organization':
            normalized_data['share_uids'] = []
            normalized_data['invite_uids'] = []
        else:
            requested_participant_uids = [uid for uid in normalized_data.get('share_uids', []) if uid and uid != target_uid]
            invitee_date_check = validate_event_invitee_date_range({
                'start_date': normalized_data.get('start_date', ''),
                'end_date': normalized_data.get('end_date', '')
            }, requested_participant_uids)
            if not invitee_date_check['success']:
                return build_api_response(400, invitee_date_check['message'])
            normalized_data['share_uids'] = [target_uid]
            normalized_data['invite_uids'] = requested_participant_uids
        media_upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in (normalized_data.get('media_list') or []) if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()]
        event_document = build_career_event_document(event_id, current_uid, target_uid, normalized_data, created_at_text)
        if not db_operator.insert_one('career_events', event_document)['success']:
            return build_api_response(500, '写入事件失败')
        event_document.pop('_id', None)
        create_event_invite_messages(event_document, current_uid, requested_participant_uids)
        timeline_document = ensure_career_timeline_document(target_uid, target_type, target_id)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        next_event_list = list(event_list) + [build_career_link_item(event_document)]
        timeline_query = {'of_type': 'organization', 'of_id': target_id} if target_type == 'organization' else {'uid': target_uid}
        if not db_operator.update_one('career_timeline', timeline_query, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '写入生涯时间轴失败')
        if media_upload_file_id_list:
            usage_result = batch_set_upload_files_usage_status(media_upload_file_id_list, 'active')
            if not usage_result['success']:
                return build_api_response(500, usage_result['message'])
        return {'code': 200, 'message': '新增事件成功', 'event_id': event_id, 'data': {'event_id': event_id, 'event_data': event_document}}
    except Exception:
        logger.exception('新增生涯事件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/edit_event')
async def edit_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        target_uid = str(event_document.get('of_uid', '')).strip()
        if event_of_type == 'organization':
            if not can_access_career_target(current_uid, 'organization', event_of_id, require_manage=True):
                return build_api_response(403, '没有修改该组织事件的权限')
        else:
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有修改该事件的权限')
        normalized_result = normalize_career_event_payload(request_data)
        if not normalized_result['success']:
            return build_api_response(400, normalized_result['message'])
        normalized_data = normalized_result['data']
        normalized_data['of_type'] = event_of_type
        normalized_data['of_id'] = event_of_id
        text_audit_result = audit_text_fields_before_save(target_uid, 'edit_event', {
            'title': normalized_data.get('title', ''),
            'content': normalized_data.get('content', '')
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        media_validate_result = validate_career_media_assets(target_uid, normalized_data.get('media_list', []))
        if not media_validate_result['success']:
            return build_api_response(400, media_validate_result['message'])
        normalized_data['media_list'] = media_validate_result['data'].get('media_list', [])
        existing_share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
        existing_invite_uids = [str(item).strip() for item in (event_document.get('invite_uids') or []) if str(item).strip()]
        confirmed_share_uids = []
        new_invite_uids = []
        next_invite_uids = []
        if event_of_type == 'organization':
            confirmed_share_uids = []
            next_invite_uids = []
        else:
            requested_participant_uids = [uid for uid in normalized_data.get('share_uids', []) if uid and uid != target_uid]
            confirmed_share_uids = [uid for uid in existing_share_uids if uid]
            if target_uid not in confirmed_share_uids:
                confirmed_share_uids.insert(0, target_uid)
            new_invite_uids = [uid for uid in requested_participant_uids if uid not in confirmed_share_uids and uid not in existing_invite_uids]
            invitee_date_check = validate_event_invitee_date_range({
                'start_date': normalized_data.get('start_date', ''),
                'end_date': normalized_data.get('end_date', '')
            }, new_invite_uids)
            if not invitee_date_check['success']:
                return build_api_response(400, invitee_date_check['message'])
            next_invite_uids = list(dict.fromkeys(existing_invite_uids + new_invite_uids))
        original_media_list = event_document.get('media_list', []) if isinstance(event_document.get('media_list'), list) else []
        next_media_list = normalized_data.get('media_list', [])
        media_upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in next_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()]
        next_upload_file_ids = {str(item.get('upload_file_id', '')).strip() for item in next_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()}
        removed_media_list = [item for item in original_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip() and str(item.get('upload_file_id', '')).strip() not in next_upload_file_ids]
        update_data = {
            'title': normalized_data.get('title', ''),
            'content': normalized_data.get('content', ''),
            'location': normalized_data.get('location', {}),
            'start_date': normalized_data.get('start_date', ''),
            'end_date': normalized_data.get('end_date', ''),
            'is_Stage': bool(normalized_data.get('is_Stage', False)),
            'event_tag': normalized_data.get('event_tag', 'record'),
            'share_uids': confirmed_share_uids,
            'invite_uids': next_invite_uids,
            'media_list': next_media_list
        }
        if not db_operator.update_one('career_events', {'event_id': event_id}, update_data, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新事件失败')
        create_event_invite_messages({**event_document, **update_data}, current_uid, new_invite_uids)
        if media_upload_file_id_list:
            usage_result = batch_set_upload_files_usage_status(media_upload_file_id_list, 'active')
            if not usage_result['success']:
                return build_api_response(500, usage_result['message'])
        if removed_media_list:
            cleanup_career_event_media(removed_media_list, target_uid)
        latest_event_result = db_operator.find_one('career_events', {'event_id': event_id})
        latest_event = latest_event_result['data'] if latest_event_result['success'] else update_data
        return {'code': 200, 'message': '修改事件成功', 'event_data': latest_event, 'data': {'event_data': latest_event}}
    except Exception:
        logger.exception('修改生涯事件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/delete_event')
async def delete_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        target_uid = str(event_document.get('of_uid', '')).strip()
        if event_of_type == 'organization':
            if not can_access_career_target(current_uid, 'organization', event_of_id, require_manage=True):
                return build_api_response(403, '没有删除该组织事件的权限')
        else:
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有删除该事件的权限')
        cleanup_career_event_media(event_document.get('media_list', []), target_uid)
        timeline_document = ensure_career_timeline_document(target_uid, event_of_type, event_of_id)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        next_event_list = remove_career_event_link(event_list, event_id)
        timeline_query = {'of_type': 'organization', 'of_id': event_of_id} if event_of_type == 'organization' else {'uid': target_uid}
        if not db_operator.update_one('career_timeline', timeline_query, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新生涯时间轴失败')
        delete_result = db_operator.delete_one('career_events', {'event_id': event_id})
        if not delete_result['success'] or int(delete_result['data'].get('deleted_count', 0)) <= 0:
            return build_api_response(500, '删除事件失败')
        return build_api_response(200, '删除事件成功', {'event_id': event_id})
    except Exception:
        logger.exception('删除生涯事件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/edit_career_event_privacy_setting')
async def edit_career_event_privacy_setting(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        privacy_setting = str(request_data.get('privacy_setting', '')).strip() or 'all'
        designated_uid = [str(item).strip() for item in (request_data.get('designated_uid') or []) if str(item).strip()]
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        if privacy_setting not in {'all', 'private', 'selected'}:
            return build_api_response(400, 'privacy_setting 仅支持 all / private / selected')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        target_uid = str(event_document.get('of_uid', '')).strip()
        if event_of_type == 'organization':
            if not can_access_career_target(current_uid, 'organization', event_of_id, require_manage=True):
                return build_api_response(403, '没有修改该组织事件隐私设置的权限')
        else:
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有修改该事件隐私设置的权限')
        timeline_document = ensure_career_timeline_document(target_uid, event_of_type, event_of_id)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        current_link_item = get_career_event_link_item(target_uid, event_id, event_of_type, event_of_id)
        if not current_link_item:
            return build_api_response(404, '生涯时间轴中不存在该事件')
        next_link_item = {
            'event_id': event_id,
            'privacy_setting': privacy_setting,
            'designated_uid': designated_uid if privacy_setting == 'selected' else []
        }
        timeline_query = {'of_type': 'organization', 'of_id': event_of_id} if event_of_type == 'organization' else {'uid': target_uid}
        next_event_list = replace_career_event_link_item(event_list, event_id, next_link_item)
        if not db_operator.update_one('career_timeline', timeline_query, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新生涯隐私设置失败')
        return build_api_response(200, '修改隐私设置成功', next_link_item)
    except Exception:
        logger.exception('修改生涯事件隐私设置接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_org_career_qrcode')
async def get_org_career_qrcode(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """生成组织生涯分享小程序码"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        org_id = str(request_data.get('org_id', '')).strip()
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        if not org_id:
            return build_api_response(400, '缺少 org_id')
        if not can_access_career_target(current_uid, 'organization', org_id, require_manage=False):
            return build_api_response(403, '非本组织成员不可生成分享码')
        result = generate_platform_qrcode(
            client_platform=client_platform,
            scene=org_id,
            page='pages/career/careerDetail',
            width=430,
            is_hyaline=False,
            check_path=False,
        )
        if not result.get('success'):
            return build_api_response(400, result.get('message') or '小程序码生成失败', {})
        qr_code_base64 = str(result.get('data', {}).get('qr_code_base64', '') or '').strip()
        return build_api_response(200, '小程序码生成成功', {'qrcode_base64': qr_code_base64, 'org_id': org_id})
    except Exception:
        logger.exception('生成组织生涯分享码接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/quit_shared_event')
async def quit_shared_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        target_owner_uid = str(event_document.get('of_uid', '')).strip()
        if not current_uid:
            return build_api_response(400, '缺少当前用户信息')
        if current_uid == target_owner_uid or can_manage_target_user(current_uid, target_owner_uid):
            return build_api_response(400, '当前用户不能取消自己管理的事件共同经历')
        share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
        if current_uid not in share_uids:
            return build_api_response(400, '当前用户不在该事件的共同经历人中')
        next_share_uids = [uid for uid in share_uids if uid != current_uid]
        if not db_operator.update_one('career_events', {'event_id': event_id}, {'share_uids': next_share_uids}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新共同经历人失败')
        timeline_document = ensure_career_timeline_document(current_uid)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        next_event_list = remove_career_event_link(event_list, event_id)
        if not db_operator.update_one('career_timeline', {'uid': current_uid}, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新个人生涯时间轴失败')
        return build_api_response(200, '取消共同经历成功', {'event_id': event_id, 'uid': current_uid})
    except Exception:
        logger.exception('取消共同经历接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/add_event_share')
async def add_event_share(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        target_uid_list = [str(item).strip() for item in (request_data.get('target_uids') or []) if str(item).strip()]
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        if not target_uid_list:
            return build_api_response(400, '缺少 target_uids')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        target_owner_uid = str(event_document.get('of_uid', '')).strip()
        if not can_manage_target_user(current_uid, target_owner_uid):
            return build_api_response(500, '没有修改该事件共同经历人的权限')
        existing_share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
        existing_invite_uids = [str(item).strip() for item in (event_document.get('invite_uids') or []) if str(item).strip()]
        filtered_target_uids = [uid for uid in target_uid_list if uid != target_owner_uid and uid not in existing_share_uids and uid not in existing_invite_uids]
        invitee_date_check = validate_event_invitee_date_range(event_document, filtered_target_uids)
        if not invitee_date_check['success']:
            return build_api_response(400, invitee_date_check['message'])
        if not filtered_target_uids:
            return build_api_response(400, '没有可新增的邀请对象')
        update_result = add_invite_uids_to_event(event_id, filtered_target_uids)
        if not update_result['success']:
            return build_api_response(500, update_result['message'])
        create_event_invite_messages(event_document, current_uid, filtered_target_uids)
        return build_api_response(200, '共同经历邀请已发出', {'event_id': event_id, 'invite_uids': update_result['data']['invite_uids']})
    except Exception:
        logger.exception('新增共同经历邀请接口执行失败')
        return build_api_response(500, '内部错误')
