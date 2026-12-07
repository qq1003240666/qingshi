"""follow 模块业务逻辑：单向关注、分组、备注。

依赖：
- shared.time_utils：时间格式化
- shared.uid_utils：分组 ID 生成
- shared.user_lookup：被关注用户存在性校验
- utils.mongodb_utils：数据库操作
"""
from typing import Any, Dict, List

from shared.time_utils import format_time_text
from shared.uid_utils import generate_follow_group_id
from shared.user_lookup import get_userinfo_by_uid
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('FOLLOW')

DEFAULT_GROUP_ID = 'default'
DEFAULT_GROUP_NAME = '默认分组'
MAX_FOLLOW_COUNT = 500
MAX_GROUP_COUNT = 20
MAX_REMARK_LENGTH = 20
MAX_GROUP_NAME_LENGTH = 12

FOLLOW_COLLECTION = 'user_follow'
GROUP_COLLECTION = 'user_follow_group'


def _biz_result(success: bool, message: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
    return {'success': success, 'message': message, 'data': data or {}}


def _normalize_uid(value: Any) -> str:
    return str(value or '').strip()


def _normalize_remark(value: Any) -> Dict[str, Any]:
    """备注可为空，最长 20 字"""
    remark = str(value or '').strip()
    if len(remark) > MAX_REMARK_LENGTH:
        return {'success': False, 'message': f'备注最多 {MAX_REMARK_LENGTH} 个字'}
    return {'success': True, 'remark': remark}


def _normalize_group_name(value: Any) -> Dict[str, Any]:
    name = str(value or '').strip()
    if not name:
        return {'success': False, 'message': '分组名称不能为空'}
    if len(name) > MAX_GROUP_NAME_LENGTH:
        return {'success': False, 'message': f'分组名称最多 {MAX_GROUP_NAME_LENGTH} 个字'}
    return {'success': True, 'name': name}


def _normalize_group_document(document: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'group_id': str(document.get('group_id', '')).strip(),
        'name': str(document.get('name', '')).strip(),
        'sort': int(document.get('sort') or 0),
        'is_default': bool(document.get('is_default')),
        'created_at': str(document.get('created_at', '')).strip(),
        'updated_at': str(document.get('updated_at', '')).strip(),
    }


def _normalize_follow_document(document: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'target_uid': str(document.get('target_uid', '')).strip(),
        'group_id': str(document.get('group_id', '')).strip() or DEFAULT_GROUP_ID,
        'remark': str(document.get('remark', '')).strip(),
        'created_at': str(document.get('created_at', '')).strip(),
        'updated_at': str(document.get('updated_at', '')).strip(),
    }


def ensure_default_group(uid: str) -> Dict[str, Any]:
    """确保用户存在默认分组，返回该分组文档"""
    safe_uid = _normalize_uid(uid)
    existing_result = db_operator.find_one(GROUP_COLLECTION, {'uid': safe_uid, 'group_id': DEFAULT_GROUP_ID})
    existing = existing_result.get('data') or {}
    if existing:
        return _normalize_group_document(existing)
    now_text = format_time_text()
    default_group = {
        'uid': safe_uid,
        'group_id': DEFAULT_GROUP_ID,
        'name': DEFAULT_GROUP_NAME,
        'sort': 0,
        'is_default': True,
        'created_at': now_text,
        'updated_at': now_text,
    }
    try:
        db_operator.insert_one(GROUP_COLLECTION, default_group)
    except Exception:
        # 并发下唯一索引可能已插入，忽略后按现有记录返回
        logger.warning('默认分组创建冲突，按已有记录处理 | uid=%s', safe_uid)
    return _normalize_group_document(default_group)


def get_user_groups(uid: str) -> List[Dict[str, Any]]:
    """获取用户全部分组（默认分组置顶，其余按 sort 升序）"""
    safe_uid = _normalize_uid(uid)
    ensure_default_group(safe_uid)
    result = db_operator.find_many(
        GROUP_COLLECTION,
        {'uid': safe_uid},
        sort=[('is_default', -1), ('sort', 1), ('created_at', 1)],
        limit=MAX_GROUP_COUNT + 5,
    )
    return [_normalize_group_document(item) for item in (result.get('data') or []) if isinstance(item, dict)]


def _get_group(uid: str, group_id: str) -> Dict[str, Any]:
    result = db_operator.find_one(GROUP_COLLECTION, {'uid': _normalize_uid(uid), 'group_id': _normalize_uid(group_id)})
    return result.get('data') or {}


def _resolve_group_id(uid: str, raw_group_id: Any) -> str:
    """分组 ID 兜底：未传或不属于当前用户时归入默认分组"""
    safe_group_id = _normalize_uid(raw_group_id)
    if not safe_group_id:
        return DEFAULT_GROUP_ID
    if _get_group(uid, safe_group_id):
        return safe_group_id
    return DEFAULT_GROUP_ID


def add_follow(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """关注用户：已关注则仅更新分组/备注（幂等）"""
    current_uid = _normalize_uid(uid)
    target_uid = _normalize_uid((request_data or {}).get('target_uid'))
    if not target_uid:
        return _biz_result(False, '缺少目标用户')
    if target_uid == current_uid:
        return _biz_result(False, '不能关注自己')
    if not get_userinfo_by_uid(target_uid):
        return _biz_result(False, '用户不存在')
    remark_result = _normalize_remark((request_data or {}).get('remark'))
    if not remark_result['success']:
        return remark_result
    safe_group_id = _resolve_group_id(current_uid, (request_data or {}).get('group_id'))
    now_text = format_time_text()

    existing_result = db_operator.find_one(FOLLOW_COLLECTION, {'uid': current_uid, 'target_uid': target_uid})
    if existing_result.get('data'):
        update_result = db_operator.update_one(
            FOLLOW_COLLECTION,
            {'uid': current_uid, 'target_uid': target_uid},
            {'group_id': safe_group_id, 'remark': remark_result['remark'], 'updated_at': now_text},
        )
        if not update_result['success']:
            return _biz_result(False, '更新关注信息失败')
        return _biz_result(True, '已更新关注', {'target_uid': target_uid, 'group_id': safe_group_id})

    follow_collection = db_operator.get_collection(FOLLOW_COLLECTION)
    follow_count = follow_collection.count_documents({'uid': current_uid}) if follow_collection is not None else 0
    if follow_count >= MAX_FOLLOW_COUNT:
        return _biz_result(False, f'关注人数已达上限（{MAX_FOLLOW_COUNT}）')

    insert_result = db_operator.insert_one(FOLLOW_COLLECTION, {
        'uid': current_uid,
        'target_uid': target_uid,
        'group_id': safe_group_id,
        'remark': remark_result['remark'],
        'created_at': now_text,
        'updated_at': now_text,
    })
    if not insert_result['success']:
        return _biz_result(False, '关注失败，请稍后重试')
    return _biz_result(True, '关注成功', {'target_uid': target_uid, 'group_id': safe_group_id})


def update_follow(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """更新关注：换分组 / 改备注"""
    current_uid = _normalize_uid(uid)
    target_uid = _normalize_uid((request_data or {}).get('target_uid'))
    if not target_uid:
        return _biz_result(False, '缺少目标用户')
    existing_result = db_operator.find_one(FOLLOW_COLLECTION, {'uid': current_uid, 'target_uid': target_uid})
    if not existing_result.get('data'):
        return _biz_result(False, '尚未关注该用户')

    update_data: Dict[str, Any] = {'updated_at': format_time_text()}
    if 'group_id' in (request_data or {}):
        update_data['group_id'] = _resolve_group_id(current_uid, request_data.get('group_id'))
    if 'remark' in (request_data or {}):
        remark_result = _normalize_remark(request_data.get('remark'))
        if not remark_result['success']:
            return remark_result
        update_data['remark'] = remark_result['remark']

    update_result = db_operator.update_one(
        FOLLOW_COLLECTION,
        {'uid': current_uid, 'target_uid': target_uid},
        update_data,
    )
    if not update_result['success']:
        return _biz_result(False, '更新关注信息失败')
    return _biz_result(True, '更新成功', {'target_uid': target_uid})


def remove_follow(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    current_uid = _normalize_uid(uid)
    target_uid = _normalize_uid((request_data or {}).get('target_uid'))
    if not target_uid:
        return _biz_result(False, '缺少目标用户')
    delete_result = db_operator.delete_one(FOLLOW_COLLECTION, {'uid': current_uid, 'target_uid': target_uid})
    if not delete_result['success']:
        return _biz_result(False, '取消关注失败，请稍后重试')
    return _biz_result(True, '已取消关注', {'target_uid': target_uid})


def list_follows(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """关注列表：可按分组筛选，同时返回完整分组列表供前端渲染"""
    current_uid = _normalize_uid(uid)
    group_id = _normalize_uid((request_data or {}).get('group_id'))
    query: Dict[str, Any] = {'uid': current_uid}
    if group_id and group_id != 'all':
        query['group_id'] = group_id
    result = db_operator.find_many(
        FOLLOW_COLLECTION,
        query,
        sort=[('created_at', -1)],
        limit=MAX_FOLLOW_COUNT,
    )
    items = [_normalize_follow_document(item) for item in (result.get('data') or []) if isinstance(item, dict)]
    items = [item for item in items if item['target_uid']]
    return _biz_result(True, '获取关注列表成功', {
        'items': items,
        'total': len(items),
        'limit': MAX_FOLLOW_COUNT,
        'groups': get_user_groups(current_uid),
    })


def create_group(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    current_uid = _normalize_uid(uid)
    name_result = _normalize_group_name((request_data or {}).get('name'))
    if not name_result['success']:
        return name_result
    groups = get_user_groups(current_uid)
    if len(groups) >= MAX_GROUP_COUNT:
        return _biz_result(False, f'分组数量已达上限（{MAX_GROUP_COUNT}）')
    group_name = name_result['name']
    if any(item.get('name') == group_name for item in groups):
        return _biz_result(False, '分组名称已存在')
    now_text = format_time_text()
    max_sort = max([int(item.get('sort') or 0) for item in groups] or [0])
    group_document = {
        'uid': current_uid,
        'group_id': generate_follow_group_id(),
        'name': group_name,
        'sort': max_sort + 1,
        'is_default': False,
        'created_at': now_text,
        'updated_at': now_text,
    }
    try:
        insert_result = db_operator.insert_one(GROUP_COLLECTION, group_document)
    except Exception:
        logger.exception('创建好友分组失败')
        return _biz_result(False, '分组名称已存在')
    if not insert_result['success']:
        return _biz_result(False, '创建分组失败，请稍后重试')
    return _biz_result(True, '创建分组成功', {'group': _normalize_group_document(group_document)})


def rename_group(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    current_uid = _normalize_uid(uid)
    group_id = _normalize_uid((request_data or {}).get('group_id'))
    if not group_id:
        return _biz_result(False, '缺少分组 ID')
    group_document = _get_group(current_uid, group_id)
    if not group_document:
        return _biz_result(False, '分组不存在')
    name_result = _normalize_group_name((request_data or {}).get('name'))
    if not name_result['success']:
        return name_result
    group_name = name_result['name']
    duplicated_result = db_operator.find_one(GROUP_COLLECTION, {'uid': current_uid, 'name': group_name})
    duplicated = duplicated_result.get('data') or {}
    if duplicated and str(duplicated.get('group_id', '')).strip() != group_id:
        return _biz_result(False, '分组名称已存在')
    try:
        update_result = db_operator.update_one(
            GROUP_COLLECTION,
            {'uid': current_uid, 'group_id': group_id},
            {'name': group_name, 'updated_at': format_time_text()},
        )
    except Exception:
        logger.exception('重命名好友分组失败')
        return _biz_result(False, '分组名称已存在')
    if not update_result['success']:
        return _biz_result(False, '重命名分组失败，请稍后重试')
    return _biz_result(True, '重命名成功', {'group_id': group_id, 'name': group_name})


def remove_group(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """删除分组：非默认分组才可删除，组内关注自动移入默认分组"""
    current_uid = _normalize_uid(uid)
    group_id = _normalize_uid((request_data or {}).get('group_id'))
    if not group_id:
        return _biz_result(False, '缺少分组 ID')
    if group_id == DEFAULT_GROUP_ID:
        return _biz_result(False, '默认分组不可删除')
    group_document = _get_group(current_uid, group_id)
    if not group_document:
        return _biz_result(False, '分组不存在')
    if group_document.get('is_default'):
        return _biz_result(False, '默认分组不可删除')

    follow_collection = db_operator.get_collection(FOLLOW_COLLECTION)
    moved_count = 0
    if follow_collection is not None:
        move_result = follow_collection.update_many(
            {'uid': current_uid, 'group_id': group_id},
            {'$set': {'group_id': DEFAULT_GROUP_ID, 'updated_at': format_time_text()}},
        )
        moved_count = int(getattr(move_result, 'modified_count', 0) or 0)
    delete_result = db_operator.delete_one(GROUP_COLLECTION, {'uid': current_uid, 'group_id': group_id})
    if not delete_result['success']:
        return _biz_result(False, '删除分组失败，请稍后重试')
    return _biz_result(True, '删除分组成功', {'group_id': group_id, 'moved_count': moved_count})
