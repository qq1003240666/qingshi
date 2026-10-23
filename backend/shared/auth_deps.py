from typing import Dict, Any, Optional

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from utils.jwt_utils import verify_jwt_token
from config import EXPERIENCE_USER_UID

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='get_token', auto_error=False)


def require_valid_token(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    payload = verify_jwt_token(token)
    return payload if payload.get('code') == 200 else payload


def build_experience_user_forbidden_response(action_type: str = 'write') -> Dict[str, Any]:
    safe_action = str(action_type or '').strip().lower()
    if safe_action == 'upload':
        return {'code': 403, 'message': '体验用户暂不支持上传媒体资源，请先登录后再操作', 'data': {}}
    if safe_action == 'invite':
        return {'code': 403, 'message': '体验用户无法接受邀请，请先登录后再操作', 'data': {}}
    return {'code': 403, 'message': '体验用户暂不支持修改数据，请先登录后再操作', 'data': {}}


def ensure_experience_user_action_allowed(payload: Dict[str, Any], action_type: str = 'write') -> Optional[Dict[str, Any]]:
    current_uid = str((payload or {}).get('uid', '')).strip()
    if current_uid == EXPERIENCE_USER_UID:
        return build_experience_user_forbidden_response(action_type)
    return None
