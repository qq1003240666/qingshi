import datetime
import os
from typing import Any, Dict, Optional

import jwt


APP_TIMEZONE = datetime.timezone(datetime.timedelta(hours=8), name='Asia/Shanghai')
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'replace_me_with_a_real_secret_key_32+')
ALGORITHM = 'HS256'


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
		print(token)
		print(JWT_SECRET_KEY)
		print(ALGORITHM)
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
