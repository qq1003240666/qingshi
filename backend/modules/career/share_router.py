"""生涯分享路由"""
from typing import Optional

from fastapi import Body, Depends
from fastapi.routing import APIRouter

from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.user_lookup import can_manage_target_user
from shared.audit_trigger import audit_text_fields_before_save
from modules.career.share_service import (
    create_share,
    get_share_list,
    delete_share,
    update_share,
    get_shared_career,
    generate_share_qrcode,
)

router = APIRouter()


@router.post('/create_share')
async def api_create_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    uid = payload['uid']
    ensure_experience_user_action_allowed(payload, 'write')

    title = str(request_data.get('title', '') or '').strip()
    event_ids = request_data.get('event_ids', [])
    if not isinstance(event_ids, list):
        return {'code': 400, 'message': 'event_ids 必须是数组', 'data': {}}

    # 文字内容审核
    if title:
        audit_result = audit_text_fields_before_save(uid, 'share', {'title': title})
        if not audit_result.get('success'):
            return {'code': 400, 'message': audit_result.get('message', '内容审核未通过'), 'data': {}}

    # 验证事件属于当前用户或其管理的人
    target_uid = str(request_data.get('target_uid', uid) or uid).strip()
    if target_uid != uid and not can_manage_target_user(uid, target_uid):
        return {'code': 403, 'message': '无权操作此用户的生涯', 'data': {}}

    hide_age = bool(request_data.get('hide_age', False))
    time_range = request_data.get('time_range', {})
    if not isinstance(time_range, dict):
        time_range = {}

    return create_share(target_uid, title, event_ids, hide_age, time_range)


@router.post('/get_share_list')
async def api_get_share_list(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    uid = payload['uid']

    target_uid = str(request_data.get('target_uid', uid) or uid).strip()
    return get_share_list(target_uid)


@router.post('/delete_share')
async def api_delete_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    uid = payload['uid']

    share_id = str(request_data.get('share_id', '') or '').strip()
    if not share_id:
        return {'code': 400, 'message': 'share_id 不能为空', 'data': {}}

    return delete_share(uid, share_id)


@router.post('/update_share')
async def api_update_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    uid = payload['uid']

    share_id = str(request_data.get('share_id', '') or '').strip()
    if not share_id:
        return {'code': 400, 'message': 'share_id 不能为空', 'data': {}}

    title = request_data.get('title')
    event_ids = request_data.get('event_ids')
    hide_age = request_data.get('hide_age')
    time_range = request_data.get('time_range')

    # 文字内容审核
    if title is not None:
        safe_title = str(title or '').strip()
        if safe_title:
            audit_result = audit_text_fields_before_save(uid, 'share', {'title': safe_title})
            if not audit_result.get('success'):
                return {'code': 400, 'message': audit_result.get('message', '内容审核未通过'), 'data': {}}

    return update_share(uid, share_id, title, event_ids, hide_age, time_range)


@router.post('/get_share_qrcode')
async def api_get_share_qrcode(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload

    share_id = str(request_data.get('share_id', '') or '').strip()
    if not share_id:
        return {'code': 400, 'message': 'share_id 不能为空', 'data': {}}

    client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
    return generate_share_qrcode(share_id, client_platform)


@router.post('/get_shared_career')
async def api_get_shared_career(
    request_data: dict = Body(...),
):
    """公开接口：无需登录，根据 share_id 获取分享内容"""
    share_id = str(request_data.get('share_id', '') or '').strip()
    if not share_id:
        return {'code': 400, 'message': 'share_id 不能为空', 'data': {}}

    return get_shared_career(share_id)
