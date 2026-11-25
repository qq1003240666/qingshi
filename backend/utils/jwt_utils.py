import datetime
from typing import Any, Dict, Optional

import jwt

# 从 config 导入可确保 .env 已在取值前加载，避免导入顺序不同导致读到空值
from config import JWT_SECRET_KEY


APP_TIMEZONE = datetime.timezone(datetime.timedelta(hours=8), name='Asia/Shanghai')
ALGORITHM = 'HS256'

# 占位符/弱密钥直接拒绝启动：默认密钥是公开的，等于任何人都能伪造 token
_PLACEHOLDER_SECRETS = {
    'replace_me_with_a_real_secret_key_32+',
    'change_me',
    'secret',
    'test',
    'jwt_secret',
}
if not JWT_SECRET_KEY or len(JWT_SECRET_KEY) < 32 or JWT_SECRET_KEY.lower() in _PLACEHOLDER_SECRETS:
    raise RuntimeError(
        'JWT_SECRET_KEY 未配置或强度不足：请在 backend/.env 中设置至少 32 位的随机字符串'
    )


def build_result(code: int, message: str, data: Any = None) -> Dict[str, Any]:
	return {
		'code': code,
		'message': message,
		'data': data or {}
	}


def generate_jwt_token(uid: str, expire_minutes: Optional[int] = 60) -> Dict[str, Any]:
	if not isinstance(uid, str) or not uid.strip():
		return build_result(400, 'uid 无效')

	now = datetime.datetime.now(APP_TIMEZONE)
	expire_at = now + datetime.timedelta(minutes=int(expire_minutes or 60))
	payload = {
		'uid': uid.strip(),
		'iat': now,
		'exp': expire_at
	}
	token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=ALGORITHM)
	return build_result(200, '生成成功', {
		'token': token,
		'expire_at': int(expire_at.timestamp())
	})


def verify_jwt_token(token: Optional[str]) -> Dict[str, Any]:
	if not token or not isinstance(token, str):
		return {'code': 400, 'message': '缺少 Token'}

	try:
		payload = jwt.decode(token.strip(), JWT_SECRET_KEY, algorithms=[ALGORITHM])
		uid = str(payload.get('uid', '')).strip()
		if not uid:
			return {'code': 403, 'message': 'Token 中缺少 uid'}
		return {
			'code': 200,
			'message': 'Token 校验成功',
			'uid': uid,
			'exp': int(payload.get('exp', 0) or 0)
		}
	except jwt.ExpiredSignatureError:
		return {'code': 401, 'message': 'Token 已过期'}
	except jwt.PyJWTError:
		return {'code': 403, 'message': 'Token 无效'}
	except Exception:
		return {'code': 500, 'message': 'Token 校验异常'}
