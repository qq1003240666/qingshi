"""follow FastAPI 路由注册。

路由前缀：/follow
接口（全部 POST + token）：
- POST /follow/add            关注用户（可带分组/备注，重复关注幂等）
- POST /follow/remove         取消关注
- POST /follow/update         更新分组或备注
- POST /follow/list           关注列表（可按分组筛选，含分组列表）
- POST /follow/group/create   新建分组
- POST /follow/group/rename   重命名分组
- POST /follow/group/remove   删除分组（成员移入默认分组）
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.auth_deps import oauth2_scheme, require_valid_token
from shared.response import build_api_response
from utils.logging_utils import get_logger

from modules.follow.service import (
    add_follow,
    create_group,
    list_follows,
    remove_follow,
    remove_group,
    rename_group,
    update_follow,
)

logger = get_logger('FOLLOW')

router = APIRouter(prefix='/follow', tags=['Follow'])


def _read_token_payload(token: Optional[str]):
    """校验 token；返回 (payload, current_uid)，失败时 current_uid 为空字符串"""
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return payload, ''
    return payload, str(payload.get('uid', '')).strip()


@router.post('/add')
async def add_follow_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = add_follow(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('关注用户接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/remove')
async def remove_follow_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = remove_follow(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('取消关注接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/update')
async def update_follow_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = update_follow(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('更新关注接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/list')
async def list_follows_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = list_follows(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('获取关注列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/group/create')
async def create_group_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = create_group(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('创建关注分组接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/group/rename')
async def rename_group_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = rename_group(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('重命名关注分组接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/group/remove')
async def remove_group_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload, current_uid = _read_token_payload(token)
        if not current_uid:
            return payload
        result = remove_group(current_uid, request_data or {})
        return build_api_response(200 if result['success'] else 400, result['message'], result['data'])
    except Exception:
        logger.exception('删除关注分组接口执行失败')
        return build_api_response(500, '内部错误')
