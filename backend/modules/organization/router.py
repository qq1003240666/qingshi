from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.auth_deps import ensure_experience_user_action_allowed, oauth2_scheme, require_valid_token
from shared.response import build_api_response
from utils.logging_utils import get_logger

logger = get_logger('ORGANIZATION')

router = APIRouter()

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


@router.post('/get_org_tree')
async def get_org_tree_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_org_tree(current_uid, request_data.get('org_id', ''))
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织结构接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_tree_branch')
async def get_org_tree_branch_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_org_tree_branch(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织树分支接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/create_org_relation_layer')
async def create_org_relation_layer_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = create_org_relation_layer(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('创建组织层接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_org_relation_layers')
async def get_org_relation_layers_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = get_org_relation_layers(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('获取组织层列表接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/edit_org_relation_layer')
async def edit_org_relation_layer_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = edit_org_relation_layer(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('编辑组织层接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/delete_org_relation_layer')
async def delete_org_relation_layer_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = delete_org_relation_layer(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('删除组织层接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/add_org_relation_member')
async def add_org_relation_member_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = add_org_relation_member(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('添加组织关系成员接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/send_delete_org_relation_member')
async def send_delete_org_relation_member_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = send_delete_org_relation_member(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('发送删除组织关系成员申请接口执行失败')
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
