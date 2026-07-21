from typing import Any, Dict, Optional


def build_api_response(code: int, message: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {'code': code, 'message': message, 'data': data or {}}
