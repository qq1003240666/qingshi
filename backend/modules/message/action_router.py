"""
消息审批 - 路由
接口: POST /message/message_action
负责消息的同意/拒绝审批操作。
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger
from modules.message.action_service import handle_message_action

logger = get_logger('MESSAGE')

router = APIRouter()


@router.post('/message_action')
async def message_action(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """
    消息审批操作
    参数: message_id, action(approved/refuse), comment(可选)
    """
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
        comment = str(request_data.get('comment', '') or '').strip()
        return handle_message_action(current_uid, message_id, action, comment)
    except Exception:
        logger.exception('消息审批接口执行失败')
        return build_api_response(500, '内部错误')
