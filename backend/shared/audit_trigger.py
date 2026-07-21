from typing import Any, Dict


_audit_fn = None


def set_audit_fn(fn):
    global _audit_fn
    _audit_fn = fn


def audit_text_fields_before_save(uid: str, scene_name: str, field_mapping: Dict[str, Any]) -> Dict[str, Any]:
    if _audit_fn is None:
        return {'success': True, 'message': '审核服务未初始化', 'data': {}}
    return _audit_fn(uid, scene_name, field_mapping)
