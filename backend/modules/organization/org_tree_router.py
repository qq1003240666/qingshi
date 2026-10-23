"""组织关系树独立路由。

路由前缀：/org_tree
与 /family_tree 对齐，提供组织层数据查询与成员关系添加接口。

接口：
- POST /org_tree/get_org_layer_data      获取组织层数据（仿 /family_tree/get_family_data）
- POST /org_tree/get_all_org_layer_data  获取成员全部组织关系层（仿 /family_tree/get_all_family_data）
- POST /org_tree/send_add_org_member     发送添加组织成员申请（仿 /family_tree/send_add_family_member）
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('ORG_TREE')

org_tree_router = APIRouter(prefix='/org_tree', tags=['Organization Tree'])

from modules.organization.orgtree_service import (
	get_org_layer_data,
	get_all_org_layer_data,
	add_org_relation_member,
)


@org_tree_router.post('/get_org_layer_data')
async def get_org_layer_data_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = get_org_layer_data(current_uid, request_data or {})
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('获取组织层数据接口执行失败')
        return build_api_response(500, '内部错误')


@org_tree_router.post('/get_all_org_layer_data')
async def get_all_org_layer_data_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = get_all_org_layer_data(current_uid, request_data or {})
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('获取全部组织关系接口执行失败')
        return build_api_response(500, '内部错误')


@org_tree_router.post('/send_add_org_member')
async def send_add_org_member_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """发送添加组织成员申请（仿 /family_tree/send_add_family_member）。

    入参（与 family 版差异：多 org_id，family_id→无、from_uid→anchor_uid、family_type/relationship→direction/relation_zone/relation_slot）：
    - org_id: 组织 ID
    - anchor_uid: 锚点成员 uid（对应 family 的 from_uid）
    - direction: 'parent' | 'child'（对应 family 的 family_type）
    - relation_zone: 'parent' | 'child'（添加区域，默认随 direction）
    - relation_slot: 'parent' | 'child'（成员槽位，默认 'parent'）
    - add_user_status: 'created' | 'tmp'
    - add_user_uid: 被添加成员 uid（正式用户）
    - tmp_user_data: 虚拟用户资料（add_user_status='tmp' 时必传：username/gender_index/birthday）
    """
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
        logger.exception('发送添加组织成员申请接口执行失败')
        return build_api_response(500, '内部错误')
