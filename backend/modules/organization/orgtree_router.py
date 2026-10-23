"""组织关系树路由。

路由前缀：/organization/orgtree
接口：
- POST /organization/orgtree/get_org_tree              获取整棵组织树
- POST /organization/orgtree/get_org_tree_branch        获取树分支（root/children/parent_preview）
- POST /organization/orgtree/add_org_relation_member    添加关系成员（审批）
- POST /organization/orgtree/send_delete_org_relation_member  发送删除关系成员申请（审批）
- POST /organization/orgtree/generate_invite_qrcode     生成组织邀请二维码（scene=oir={record_id}）
- POST /organization/orgtree/get_org_invite_info        查询组织邀请信息（无需登录态）
- POST /organization/orgtree/accept_org_invite          已注册用户扫码接受邀请（直接建组织关系）
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('ORGANIZATION_TREE')

# 子路由前缀只写 /orgtree：外层 router 已带 /organization，挂载后完整路径为 /organization/orgtree/*
orgtree_router = APIRouter(prefix='/orgtree', tags=['Organization Tree'])

from modules.organization.orgtree_service import *


@orgtree_router.post('/get_org_tree')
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


@orgtree_router.post('/get_org_tree_branch')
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


@orgtree_router.post('/add_org_relation_member')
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


@orgtree_router.post('/send_delete_org_relation_member')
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


@orgtree_router.post('/generate_invite_qrcode')
async def generate_org_invite_qrcode_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		result = generate_org_invite_qrcode(current_uid, request_data or {})
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('生成组织邀请二维码接口执行失败')
		return build_api_response(500, '内部错误')


@orgtree_router.post('/get_org_invite_info')
async def get_org_invite_info_api(request_data: dict = Body(...)):
	"""查询组织邀请信息（无需登录态，供扫码落地页展示）"""
	try:
		record = get_org_invite_record(str((request_data or {}).get('record_id', '')).strip())
		if not record:
			return build_api_response(400, '邀请不存在或已过期')
		if str(record.get('consumed_uid', '')).strip():
			# 一个邀请只能被一个人使用：扫码时即拦截已消费的邀请码
			return build_api_response(400, build_org_invite_used_message())
		return build_api_response(200, '邀请信息获取成功', build_org_invite_info_response(record))
	except Exception:
		logger.exception('查询组织邀请信息接口执行失败')
		return build_api_response(500, '内部错误')


@orgtree_router.post('/accept_org_invite')
async def accept_org_invite_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	"""已注册用户扫码接受组织邀请（需登录态）：校验通过直接构建组织关系，无需审批。"""
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload, 'invite')
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		result = accept_org_invite(current_uid, str((request_data or {}).get('record_id', '')).strip())
		return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
	except Exception:
		logger.exception('接受组织邀请接口执行失败')
		return build_api_response(500, '内部错误')
