"""生涯分享路由"""
from typing import Optional

from fastapi import Body, Depends
from fastapi.routing import APIRouter

from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.audit_trigger import audit_text_fields_before_save
from shared.response import build_api_response
from modules.organization.service import is_org_manager
from modules.career.service import can_manage_career_target
from utils.logging_utils import get_logger
from modules.career.share_service import (
    create_share,
    get_share_list,
    delete_share,
    update_share,
    get_shared_career,
    generate_share_qrcode,
    get_user_default_share,
    set_default_share,
)

router = APIRouter()

logger = get_logger('SHARE')


@router.post('/create_share')
async def api_create_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    uid = payload['uid']
    blocked = ensure_experience_user_action_allowed(payload, 'write')
    if blocked:
        return blocked

    title = str(request_data.get('title', '') or '').strip()
    event_ids = request_data.get('event_ids', [])
    if not isinstance(event_ids, list):
        return {'code': 400, 'message': 'event_ids 必须是数组', 'data': {}}

    # 文字内容审核
    if title:
        audit_result = audit_text_fields_before_save(uid, 'share', {'title': title})
        if not audit_result.get('success'):
            return {'code': 400, 'message': audit_result.get('message', '内容审核未通过'), 'data': {}}

    # 验证归属权限：按目标 ID 前缀区分档案集合（org_ → org_profile / 2 → tmp_user_profile / 1 → user_profile）
    target_uid = str(request_data.get('target_uid', uid) or uid).strip()
    target_of_type = str(request_data.get('of_type') or request_data.get('type') or '').strip().lower()
    is_org_target = target_of_type == 'organization' or target_uid.startswith('org_')
    if is_org_target:
        if not is_org_manager(uid, target_uid):
            logger.warning('创建组织生涯分享被拒绝', {'uid': uid, 'target_uid': target_uid, 'of_type': target_of_type})
            return {'code': 403, 'message': '仅组织管理员可创建组织生涯分享', 'data': {}}
    elif not can_manage_career_target(uid, target_uid):
        logger.warning('创建生涯分享被拒绝', {'uid': uid, 'target_uid': target_uid, 'of_type': target_of_type})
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
    # 仅本人或可管理目标生涯的用户可查看分享列表（share_id 本身即访问凭证，避免泄漏）
    if not can_manage_career_target(uid, target_uid):
        return build_api_response(403, '无权查看该用户的分享列表')
    return get_share_list(target_uid)


@router.post('/delete_share')
async def api_delete_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    blocked = ensure_experience_user_action_allowed(payload, 'write')
    if blocked:
        return blocked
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
    blocked = ensure_experience_user_action_allowed(payload, 'write')
    if blocked:
        return blocked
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


@router.post('/set_default_share')
async def api_set_default_share(
    request_data: dict = Body(...),
    token: Optional[str] = Depends(oauth2_scheme),
):
    """设置/取消默认分享：陌生人或好友搜索该用户时展示的生涯"""
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload
    blocked = ensure_experience_user_action_allowed(payload, 'write')
    if blocked:
        return blocked
    uid = payload['uid']

    share_id = str(request_data.get('share_id', '') or '').strip()
    if not share_id:
        return {'code': 400, 'message': 'share_id 不能为空', 'data': {}}
    is_default = bool(request_data.get('is_default', True))
    return set_default_share(uid, share_id, is_default)


@router.post('/get_user_default_share')
async def api_get_user_default_share(request_data: dict = Body(...)):
    """公开接口：查询某用户是否设置了默认分享（供搜索用户时判断能否查看生涯）"""
    target_uid = str(request_data.get('target_uid', '') or '').strip()
    if not target_uid:
        return build_api_response(400, 'target_uid 不能为空')
    share = get_user_default_share(target_uid)
    return build_api_response(200, '查询成功', {
        'has_default': bool(share),
        'share_id': str(share.get('share_id', '')).strip(),
        'title': str(share.get('title', '')).strip(),
    })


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

    event_id = str(request_data.get('event_id') or '').strip()
    return get_shared_career(share_id, event_id)
