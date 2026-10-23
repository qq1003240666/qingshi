"""MongoDB 集合与索引初始化脚本。

启动时由 app.py 调用 init_mongodb_collections()，负责：
1. 创建不存在的集合；
2. 为每个集合创建 / 重建索引（含唯一索引、稀疏索引、TTL 索引、部分索引）；
3. 对属性冲突的旧索引先删后建，保证索引定义与本文件一致。

【权威源说明】
集合字段说明与索引定义的最终裁决源是 backend/db/schema/collections.json。
本文件只负责读取 JSON 并把索引同步到 MongoDB，不再内联任何集合/索引定义。
新增集合 / 字段 / 索引一律改 collections.json，重启服务后自动同步。
backend/db/README.md 是人类可读的派生文档，与 collections.json 必须保持一致。

未迁移模块的集合暂不登记在 collections.json，待对应模块迁移时按以下步骤同步追加：
  1. 在 collections.json 的 collections 数组末尾追加集合定义；
  2. 在 backend/db/README.md 中追加该集合的字典条目（字段表 + 索引表 + 示例文档）；
  3. 如涉及全新集合，同步在 项目模块说明.md 数据库章节登记字段结构。
"""

import json
import os
from typing import Any, Dict, List, Tuple

from pymongo import ASCENDING, DESCENDING, IndexModel

from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator


logger = get_logger('DB_INIT')


# JSON schema 文件路径（本文件同目录 schema/collections.json）
SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema', 'collections.json')

# direction 字符串 → pymongo 常量
_DIRECTION_MAP = {
    'ASC': ASCENDING,
    'DESC': DESCENDING,
}


def _normalize_index_key(key: Any) -> List[Tuple[str, int]]:
    """把 index_information() 返回的 key 统一转为 [(field, direction), ...]。"""
    if isinstance(key, dict):
        return list(key.items())
    return list(key or [])


def _normalize_partial_filter(expr: Any) -> Tuple:
    """把 partialFilterExpression 转成可哈希、可比较的形式。

    None / 空 dict 都归一化为空 tuple（视为无 partial filter）。
    嵌套操作符（$exists/$ne/$gt 等）的 dict 递归处理，键顺序无关。
    例：{a: {'$exists': True, '$ne': ''}, b: 1}
      → (('a', (('$exists', True), ('$ne', ''))), ('b', 1))
    """
    if not expr:
        return ()
    if isinstance(expr, dict):
        items = []
        for k, v in expr.items():
            if isinstance(v, dict):
                items.append((k, _normalize_partial_filter(v)))
            else:
                items.append((k, v))
        return tuple(sorted(items, key=lambda x: str(x[0])))
    return (expr,)


def _load_schema() -> List[Dict[str, Any]]:
    """读取 collections.json 并返回集合定义列表。

    JSON 结构（顶层）：
      { "version": "1.0", "collections": [ {name, desc, fields, indexes}, ... ] }

    每个 index 字段：
      {name, keys: [[field, "ASC"|"DESC"]], unique, sparse,
       partialFilterExpression, expireAfterSeconds, desc}

    返回的列表结构与原 COLLECTION_DEFINITIONS 一致：
      [{name, desc, fields, indexes: [IndexModel, ...]}, ...]
    """
    if not os.path.exists(SCHEMA_FILE):
        logger.error('MongoDB schema 文件不存在 | path=%s', SCHEMA_FILE)
        return []
    try:
        with open(SCHEMA_FILE, 'r', encoding='utf-8') as f:
            schema = json.load(f)
    except (OSError, json.JSONDecodeError) as error:
        logger.exception('MongoDB schema 文件读取失败 | path=%s | error=%s', SCHEMA_FILE, error)
        return []

    collections: List[Dict[str, Any]] = []
    for collection_def in schema.get('collections', []):
        collection_name = str(collection_def.get('name', '')).strip()
        if not collection_name:
            continue
        index_models = [_build_index_model(idx) for idx in collection_def.get('indexes', [])]
        index_models = [m for m in index_models if m is not None]
        collections.append({
            'name': collection_name,
            'desc': collection_def.get('desc', ''),
            'fields': collection_def.get('fields', []),
            'indexes': index_models,
        })
    logger.info('MongoDB schema 加载完成 | collections=%d', len(collections))
    return collections


def _build_index_model(idx: Dict[str, Any]) -> IndexModel:
    """把 JSON 索引定义 dict 构造为 pymongo IndexModel。

    支持属性：name / keys / unique / sparse / partialFilterExpression / expireAfterSeconds
    keys 是 [[field, "ASC"|"DESC"], ...]；direction 字符串映射到 pymongo 常量。
    partialFilterExpression / expireAfterSeconds 为 null 时不下传。
    """
    name = str(idx.get('name', '')).strip()
    raw_keys = idx.get('keys') or []
    keys: List[Tuple[str, int]] = []
    for entry in raw_keys:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            field = str(entry[0])
            direction = _DIRECTION_MAP.get(str(entry[1]).upper(), ASCENDING)
            keys.append((field, direction))
    if not name or not keys:
        logger.warning('MongoDB schema 索引定义缺少 name/keys，跳过 | index=%s', name)
        return None

    kwargs: Dict[str, Any] = {'name': name}
    if idx.get('unique'):
        kwargs['unique'] = True
    if idx.get('sparse'):
        kwargs['sparse'] = True
    partial = idx.get('partialFilterExpression')
    if partial:
        kwargs['partialFilterExpression'] = partial
    expire = idx.get('expireAfterSeconds')
    if expire is not None:
        kwargs['expireAfterSeconds'] = int(expire)
    return IndexModel(keys, **kwargs)


def reconcile_ttl_indexes(collection, desired_indexes: List[IndexModel]) -> None:
    """检查并删除属性不符的旧 TTL 索引，随后由 create_indexes 重建。

    TTL 索引识别依据：IndexModel.document 中 expireAfterSeconds 非 None。
    这里的逻辑覆盖三种需要 drop 的场景：
      - 同字段旧 TTL 但 expireAfterSeconds 不同
      - 同字段但索引名不同（重命名）
      - 同名但字段不同
    """
    ttl_desired = [
        idx for idx in desired_indexes
        if idx.document.get('expireAfterSeconds') is not None
    ]
    if not ttl_desired:
        return
    index_information = collection.index_information()
    for desired in ttl_desired:
        desired_name = str(desired.document.get('name', '')).strip()
        desired_key = _normalize_index_key(desired.document.get('key'))
        desired_expire = desired.document.get('expireAfterSeconds')
        for existing_name, existing_index in list(index_information.items()):
            if existing_name == '_id_':
                continue
            existing_key = _normalize_index_key(existing_index.get('key'))
            existing_expire = existing_index.get('expireAfterSeconds')
            same_key = existing_key == desired_key
            same_name = existing_name == desired_name
            same_ttl = existing_expire == desired_expire
            # 仅处理 TTL 索引（旧索引也必须是 TTL 才进入冲突检测）
            if existing_expire is None and not same_key:
                continue
            if (same_key and not same_ttl) or (same_key and not same_name) or (same_name and not same_key):
                collection.drop_index(existing_name)
                logger.info(
                    'MongoDB 已删除旧 TTL 索引以重建 | collection=%s | index=%s | desired=%s',
                    collection.name, existing_name, desired_name,
                )


def reconcile_conflicting_indexes(collection, desired_indexes: List[IndexModel]) -> List[IndexModel]:
    """对比现有索引与目标索引，删除属性不一致或重名的旧索引。

    对比的属性覆盖所有影响索引行为的关键字段：
    - key（字段+方向）
    - unique（唯一性）
    - sparse（稀疏索引）
    - partialFilterExpression（部分索引过滤条件）
    - expireAfterSeconds（TTL 过期秒数，作为防御性兜底）

    返回可安全调用 create_indexes 的 IndexModel 列表（已存在且完全一致的索引会被剔除）。
    冲突时一律以新索引为准：先 drop 旧索引，再把 desired 加入返回列表等 create_indexes 重建。
    """
    # 需要参与冲突检测的属性名 → 从 IndexModel.document / index_information() 取值的取值函数
    # partialFilterExpression 和 expireAfterSeconds 都用 normalize 函数转成可比较形式
    def _extract_attrs(index_dict: Dict[str, Any]) -> Dict[str, Any]:
        return {
            'key': _normalize_index_key(index_dict.get('key')),
            'unique': bool(index_dict.get('unique', False)),
            'sparse': bool(index_dict.get('sparse', False)),
            'partial': _normalize_partial_filter(index_dict.get('partialFilterExpression')),
            'expiry': index_dict.get('expireAfterSeconds'),  # None / int
        }

    safe_indexes: List[IndexModel] = []
    index_information = collection.index_information()
    for desired in desired_indexes:
        desired_name = str(desired.document.get('name', '')).strip()
        desired_attrs = _extract_attrs(desired.document)
        existing = index_information.get(desired_name)
        if existing:
            existing_attrs = _extract_attrs(existing)
            changed_attrs = [k for k, v in desired_attrs.items() if existing_attrs.get(k) != v]
            if changed_attrs:
                collection.drop_index(desired_name)
                reasons = [
                    f'{k}: {existing_attrs.get(k)!r} -> {desired_attrs.get(k)!r}'
                    for k in changed_attrs
                ]
                logger.info(
                    'MongoDB 已删除属性冲突的旧索引 | collection=%s | index=%s | reasons=%s',
                    collection.name, desired_name, ', '.join(reasons),
                )
            else:
                # 完全一致，跳过 create
                continue
        # 检测重名 / 字段相同的旧索引（如老索引叫错名字但 key 一样）
        # 只要 key 相同且名字不同，就 drop 旧索引（覆盖纯重命名 / 属性+名字都变两种场景）
        for existing_name, existing_index in list(index_information.items()):
            if existing_name == '_id_' or existing_name == desired_name:
                continue
            existing_attrs = _extract_attrs(existing_index)
            if existing_attrs['key'] == desired_attrs['key']:
                collection.drop_index(existing_name)
                logger.info(
                    'MongoDB 已删除重复或重命名的旧索引 | collection=%s | index=%s -> %s',
                    collection.name, existing_name, desired_name,
                )
        safe_indexes.append(desired)
    return safe_indexes


def init_mongodb_collections() -> Dict[str, Any]:
    """初始化 MongoDB 集合与索引。

    由 app.py 在启动时调用。连接失败时返回 success=False，不抛异常。
    返回值结构：
      {
        'success': bool,
        'message': str,
        'data': {
          'created_collections': list[str],
          'indexed_collections': list[str],
          'failed_collections': list[dict],
        }
      }
    """
    database = db_operator.connect()
    if database is None:
        logger.warning('MongoDB 初始化跳过：数据库连接不可用')
        return {'success': False, 'message': '数据库连接不可用', 'data': {}}

    try:
        existing_collections = set(database.list_collection_names())
    except Exception as error:
        logger.exception('MongoDB 初始化跳过：读取集合列表失败 | error=%s', error)
        return {'success': False, 'message': f'读取集合列表失败: {error}', 'data': {}}

    collection_definitions = _load_schema()
    if not collection_definitions:
        logger.warning('MongoDB 初始化跳过：schema 为空或加载失败')
        return {'success': False, 'message': 'schema 文件加载失败或为空', 'data': {}}

    created_collections: List[str] = []
    indexed_collections: List[str] = []
    failed_collections: List[Dict[str, Any]] = []

    for definition in collection_definitions:
        collection_name = str(definition.get('name', '')).strip()
        if not collection_name:
            continue
        try:
            if collection_name not in existing_collections:
                database.create_collection(collection_name)
                existing_collections.add(collection_name)
                created_collections.append(collection_name)
            indexes = definition.get('indexes') or []
            if indexes:
                collection = database[collection_name]
                reconcile_ttl_indexes(collection, indexes)
                indexes = reconcile_conflicting_indexes(collection, indexes)
                if indexes:
                    collection.create_indexes(indexes)
            indexed_collections.append(collection_name)
        except Exception as error:
            logger.exception('MongoDB 集合初始化失败 | collection=%s | error=%s', collection_name, error)
            failed_collections.append({'collection': collection_name, 'error': str(error)})

    logger.info(
        'MongoDB 集合初始化完成 | created=%s | indexed=%s | failed=%s',
        len(created_collections),
        len(indexed_collections),
        len(failed_collections),
    )
    return {
        'success': not failed_collections,
        'message': 'MongoDB 集合初始化完成',
        'data': {
            'created_collections': created_collections,
            'indexed_collections': indexed_collections,
            'failed_collections': failed_collections,
        },
    }
