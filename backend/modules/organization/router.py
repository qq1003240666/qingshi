"""组织管理主体路由。

路由前缀：/organization
接口：
- POST /organization/create_org             创建组织
- POST /organization/get_my_org_list        我的组织列表
- POST /organization/get_my_favorite_org_list 收藏组织列表
- POST /organization/search_org_list        搜索组织
- POST /organization/get_org_detail         组织详情
- POST /organization/get_org_share_qrcode   生成组织分享小程序码（仅管理员，需开启所有人可搜索）
- POST /organization/edit_org_info          编辑组织信息
- POST /organization/toggle_org_favorite    切换收藏
- POST /organization/delete_org             删除组织
- POST /organization/edit_org_member_tag    修改成员标签
- POST /organization/get_org_member_privacy_setting  获取成员隐私设置
- POST /organization/edit_org_member_privacy_setting  修改成员隐私设置
- POST /organization/get_org_userinfo_access  校验成员个人信息访问权限
- POST /organization/send_org_invite        邀请加入组织
- POST /organization/send_org_join_apply    申请加入组织
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('ORGANIZATION')

router = APIRouter(prefix='/organization', tags=['Organization'])

from modules.organization.service import *


@router.post('/create_org')
async def create_org_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = create_org(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('创建组织接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_my_org_list')
async def get_my_org_list_api(token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_my_org_list(current_uid)
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取我的组织接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_my_favorite_org_list')
async def get_my_favorite_org_list_api(token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_my_favorite_org_list(current_uid)
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取我的收藏组织接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/search_org_list')
async def search_org_list_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = search_org_list(current_uid, request_data.get('keyword', ''))
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('搜索组织接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_detail')
async def get_org_detail_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_org_detail(current_uid, request_data.get('org_id', ''))
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织详情接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_share_qrcode')
async def get_org_share_qrcode_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	"""生成组织分享小程序码（仅组织管理员，且组织需开启「所有人可搜索」）。"""
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
		result = get_org_share_qrcode(current_uid, request_data.get('org_id', ''), client_platform)
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('生成组织分享小程序码接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/edit_org_info')
async def edit_org_info_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = edit_org_info(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('修改组织信息接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/toggle_org_favorite')
async def toggle_org_favorite_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = toggle_org_favorite(current_uid, request_data.get('org_id', ''))
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('切换组织收藏接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/delete_org')
async def delete_org_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = delete_org(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('删除组织接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/edit_org_member_tag')
async def edit_org_member_tag_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = edit_org_member_tag(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('修改组织成员标签接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_all_org_members')
async def get_all_org_members_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_all_org_members(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织成员列表接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_member_privacy_setting')
async def get_org_member_privacy_setting_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_org_member_privacy_setting(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织成员隐私设置接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/edit_org_member_privacy_setting')
async def edit_org_member_privacy_setting_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = edit_org_member_privacy_setting(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('修改组织成员隐私设置接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_userinfo_access')
async def get_org_userinfo_access_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		target_uid = str(request_data.get('target_uid') or request_data.get('uid') or '').strip()
		org_id = str(request_data.get('org_id') or '').strip()
		access = resolve_org_userinfo_access(current_uid, target_uid, org_id)
		return build_api_response(200, 'success', {
			'allowed': bool(access.get('allowed')),
			'message': str(access.get('message', '') or ''),
		})
	except Exception:
		logger.exception('获取组织成员个人信息访问权限接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/send_org_invite')
async def send_org_invite_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = send_org_invite(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('发送组织邀请接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/send_org_join_apply')
async def send_org_join_apply_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = send_org_join_apply(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('发送组织加入申请接口执行失败')
		return build_api_response(500, '内部错误')


# 注册关系树子路由
from modules.organization.orgtree_router import orgtree_router
router.include_router(orgtree_router)
