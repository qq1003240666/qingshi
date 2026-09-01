from typing import Any, Dict, List, Tuple

from pymongo import ASCENDING, DESCENDING, IndexModel

from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator


logger = get_logger('DB_INIT')


def _normalize_index_key(key: Any) -> List[Tuple[str, int]]:
    if isinstance(key, dict):
        return list(key.items())
    return list(key or [])


COLLECTION_DEFINITIONS: List[Dict[str, Any]] = [
    {
        'name': 'user_storage_quota',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
        ],
    },
    {
        'name': 'upload_files',
        'indexes': [
            IndexModel([('upload_file_id', ASCENDING)], name='upload_file_id_unique', unique=True),
            IndexModel([('object_key', ASCENDING)], name='object_key_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
            IndexModel([('uid', ASCENDING), ('status', ASCENDING)], name='uid_status'),
            IndexModel([('of_uid', ASCENDING), ('biz_type', ASCENDING)], name='of_uid_biz_type'),
            IndexModel([('audit_task_id', ASCENDING)], name='audit_task_id_sparse', sparse=True),
            IndexModel([('audit_data_id', ASCENDING)], name='audit_data_id_sparse', sparse=True),
            IndexModel([('delete_expire_at', ASCENDING)], name='delete_expire_at_ttl', expireAfterSeconds=0),
        ],
    },
    {
        'name': 'refresh_tokens',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
            IndexModel([('refresh_token_hash', ASCENDING)], name='refresh_token_hash_unique', unique=True, sparse=True),
            IndexModel([('expires_at', ASCENDING)], name='expires_at_ttl', expireAfterSeconds=0),
        ],
    },
    {
        'name': 'user_auth',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
            IndexModel([('wx_openid', ASCENDING)], name='wx_openid_sparse', sparse=True),
            IndexModel([('dy_openid', ASCENDING)], name='dy_openid_sparse', sparse=True),
            IndexModel([('phone', ASCENDING)], name='phone_sparse', sparse=True),
        ],
    },
    {
        'name': 'user_profile',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
            IndexModel([('phone', ASCENDING)], name='phone_sparse', sparse=True),
            IndexModel([('manage_uids', ASCENDING)], name='manage_uids'),
        ],
    },
    {
        'name': 'tmp_user_profile',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
            IndexModel([('manage_uids', ASCENDING)], name='manage_uids'),
            IndexModel([('replace_invite_secret', ASCENDING)], name='replace_invite_secret_sparse', sparse=True),
        ],
    },
    {
        'name': 'messages',
        'indexes': [
            IndexModel([('message_id', ASCENDING)], name='message_id_unique', unique=True),
            IndexModel([('recv_uids', ASCENDING), ('message_status', ASCENDING)], name='recv_uids_status'),
            IndexModel([('biz_key', ASCENDING), ('executed_status', ASCENDING)], name='biz_key_executed_status'),
            IndexModel([('carete_at', DESCENDING)], name='carete_at'),
            IndexModel([('created_at', DESCENDING)], name='created_at'),
        ],
    },
    {
        'name': 'storage_quota_packages',
        'indexes': [
            IndexModel([('package_id', ASCENDING)], name='package_id_unique', unique=True),
            IndexModel([('status', ASCENDING), ('sort_order', ASCENDING)], name='status_sort_order'),
        ],
    },
    {
        'name': 'storage_quota_pay_orders',
        'indexes': [
            IndexModel([('order_no', ASCENDING)], name='order_no_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
            IndexModel([('uid', ASCENDING), ('status', ASCENDING)], name='uid_status'),
            IndexModel([('transaction_id', ASCENDING)], name='transaction_id_sparse', sparse=True),
        ],
    },
    {
        'name': 'storage_quota_pay_logs',
        'indexes': [
            IndexModel([('order_no', ASCENDING), ('created_at', DESCENDING)], name='order_no_created_at'),
        ],
    },
    {
        'name': 'sms_verification_codes',
        'indexes': [
            IndexModel([('phone', ASCENDING), ('scene', ASCENDING), ('used', ASCENDING)], name='phone_scene_used'),
            IndexModel([('expire_at', ASCENDING)], name='expire_at_ttl', expireAfterSeconds=0),
        ],
    },
    {
        'name': 'org_profile',
        'indexes': [
            IndexModel([('org_id', ASCENDING)], name='org_id_unique', unique=True),
            IndexModel([('manage_uids', ASCENDING)], name='manage_uids'),
            IndexModel([('created_uid', ASCENDING), ('status', ASCENDING), ('created_at', DESCENDING)], name='created_uid_status_created_at'),
            IndexModel([('org_name', ASCENDING), ('status', ASCENDING)], name='org_name_status'),
            IndexModel([('status', ASCENDING), ('created_at', DESCENDING)], name='status_created_at'),
        ],
    },
    {
        'name': 'career_timeline',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True, sparse=True),
            IndexModel([('of_type', ASCENDING), ('of_id', ASCENDING)], name='of_type_of_id'),
        ],
    },
    {
        'name': 'career_events',
        'indexes': [
            IndexModel([('event_id', ASCENDING)], name='event_id_unique', unique=True),
            IndexModel([('of_type', ASCENDING), ('of_id', ASCENDING)], name='of_type_of_id'),
        ],
    },
    {
        'name': 'share_career',
        'indexes': [
            IndexModel([('share_id', ASCENDING)], name='share_id_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
        ],
    },
    {
        'name': 'family_uid_collation_layer',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
        ],
    },
    {
        'name': 'family_layer',
        'indexes': [
            IndexModel([('layer_id', ASCENDING)], name='layer_id_unique', unique=True),
        ],
    },
    {
        'name': 'org_layer',
        'indexes': [
            IndexModel([('org_id', ASCENDING), ('layer_id', ASCENDING)], name='org_id_layer_id_unique', unique=True),
        ],
    },
    {
        'name': 'org_favorite',
        'indexes': [
            IndexModel([('favorite_id', ASCENDING)], name='favorite_id_unique', unique=True),
            IndexModel([('org_id', ASCENDING), ('uid', ASCENDING)], name='org_id_uid_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
        ],
    },
    {
        'name': 'storage_quota_redeem_codes',
        'indexes': [
            IndexModel([('redeem_code', ASCENDING)], name='redeem_code_unique', unique=True, sparse=True),
        ],
    },
    {
        'name': 'engraving_reports',
        'indexes': [
            IndexModel([('report_id', ASCENDING)], name='report_id_unique', unique=True),
        ],
    },
    {
        'name': 'org_uid_collation_layer',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid'),
            IndexModel([('org_id', ASCENDING)], name='org_id'),
            IndexModel([('org_id', ASCENDING), ('uid', ASCENDING)], name='org_id_uid_unique', unique=True),
        ],
    },
    {
        'name': 'engrave',
        'indexes': [
            IndexModel([('upload_file_id', ASCENDING)], name='upload_file_id'),
            IndexModel([('related_person', ASCENDING)], name='related_person'),
        ],
    },
    # ===== homepage 模块集合（独立追加，不影响上方现有集合） =====
    {
        'name': 'user_homepages',
        'indexes': [
            IndexModel([('homepage_id', ASCENDING)], name='homepage_id_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
            IndexModel([('of_uid', ASCENDING), ('status', ASCENDING)], name='of_uid_status'),
            IndexModel([('status', ASCENDING), ('created_at', DESCENDING)], name='status_created_at'),
            IndexModel([('pay_order_no', ASCENDING)], name='pay_order_no_sparse', sparse=True),
        ],
    },
    {
        'name': 'homepage_audit_logs',
        'indexes': [
            IndexModel([('audit_log_id', ASCENDING)], name='audit_log_id_unique', unique=True),
            IndexModel([('homepage_id', ASCENDING), ('created_at', DESCENDING)], name='homepage_id_created_at'),
        ],
    },
    {
        'name': 'homepage_reports',
        'indexes': [
            IndexModel([('report_id', ASCENDING)], name='report_id_unique', unique=True),
            IndexModel([('homepage_id', ASCENDING), ('created_at', DESCENDING)], name='homepage_id_created_at'),
        ],
    },
    {
        'name': 'homepage_agreements',
        'indexes': [
            IndexModel([('agreement_id', ASCENDING)], name='agreement_id_unique', unique=True, sparse=True),
            IndexModel([('uid', ASCENDING), ('agreement_version', ASCENDING)], name='uid_agreement_version_unique', unique=True),
        ],
    },
    {
        'name': 'homepage_pay_orders',
        'indexes': [
            IndexModel([('order_no', ASCENDING)], name='order_no_unique', unique=True),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
            IndexModel([('uid', ASCENDING), ('status', ASCENDING)], name='uid_status'),
            IndexModel([('transaction_id', ASCENDING)], name='transaction_id_sparse', sparse=True),
        ],
    },
    {
        'name': 'homepage_quota',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
        ],
    },
    # AI 审核待处理任务队列集合（审核完成后删除文档，是临时表）
    {
        'name': 'homepage_ai_pending',
        'indexes': [
            IndexModel([('pending_id', ASCENDING)], name='pending_id_unique', unique=True),
            IndexModel([('status', ASCENDING), ('created_at', ASCENDING)], name='status_created_at'),
            IndexModel([('homepage_id', ASCENDING)], name='homepage_id'),
            IndexModel([('uid', ASCENDING), ('created_at', DESCENDING)], name='uid_created_at'),
            IndexModel([('processing_started_at', ASCENDING)], name='processing_started_at'),
        ],
    },
    # AI TTS 语音合成用量记录集合（每用户每月限额管理）
    {
        'name': 'ai_tts_usage',
        'indexes': [
            IndexModel([('uid', ASCENDING)], name='uid_unique', unique=True),
            IndexModel([('month', ASCENDING)], name='month'),
            IndexModel([('uid', ASCENDING), ('month', ASCENDING)], name='uid_month'),
        ],
    },
    # AI 分身集合（存储每个用户创建的 AI 分身：本人/虚拟用户/被管理用户）
    # 包含：声音复刻 voice_id、性格 skill、生涯读取权限、可见入口配置等
    {
        'name': 'ai_avatar',
        'indexes': [
            IndexModel([('owner_uid', ASCENDING), ('status', ASCENDING)], name='owner_uid_status'),
            IndexModel([('target_uid', ASCENDING), ('status', ASCENDING)], name='target_uid_status'),
            IndexModel([('voice_task_id', ASCENDING)], name='voice_task_id_unique', unique=True),
        ],
    },
]


TTL_INDEX_DEFINITIONS = {
    'upload_files': [
        {'field': 'delete_expire_at', 'name': 'delete_expire_at_ttl', 'expire_after_seconds': 0},
    ],
    'refresh_tokens': [
        {'field': 'expires_at', 'name': 'expires_at_ttl', 'expire_after_seconds': 0},
    ],
}


def reconcile_ttl_indexes(collection, ttl_definitions: List[Dict[str, Any]]) -> None:
    if not ttl_definitions:
        return
    index_information = collection.index_information()
    for ttl_definition in ttl_definitions:
        field_name = str(ttl_definition.get('field', '')).strip()
        index_name = str(ttl_definition.get('name', '')).strip()
        expire_after_seconds = int(ttl_definition.get('expire_after_seconds', 0) or 0)
        if not field_name or not index_name:
            continue
        desired_key = [(field_name, ASCENDING)]
        for existing_name, existing_index in list(index_information.items()):
            if existing_name == '_id_':
                continue
            existing_key = _normalize_index_key(existing_index.get('key'))
            existing_expire_after_seconds = existing_index.get('expireAfterSeconds')
            same_key = existing_key == desired_key
            same_name = existing_name == index_name
            same_ttl = existing_expire_after_seconds == expire_after_seconds
            if (same_key and not same_ttl) or (same_key and existing_name != index_name) or (same_name and not same_key):
                collection.drop_index(existing_name)
                logger.info('MongoDB 已删除旧索引以重建 TTL | collection=%s | index=%s | field=%s', collection.name, existing_name, field_name)


def reconcile_conflicting_indexes(collection, desired_indexes: List[IndexModel]) -> List[IndexModel]:
    safe_indexes: List[IndexModel] = []
    index_information = collection.index_information()
    for desired in desired_indexes:
        desired_name = str(desired.document.get('name', '')).strip()
        desired_key = _normalize_index_key(desired.document.get('key'))
        desired_sparse = bool(desired.document.get('sparse', False))
        desired_unique = bool(desired.document.get('unique', False))
        existing = index_information.get(desired_name)
        if existing:
            existing_key = _normalize_index_key(existing.get('key'))
            existing_sparse = bool(existing.get('sparse', False))
            existing_unique = bool(existing.get('unique', False))
            key_changed = existing_key != desired_key
            sparse_changed = existing_sparse != desired_sparse
            unique_changed = existing_unique != desired_unique
            if key_changed or sparse_changed or unique_changed:
                collection.drop_index(desired_name)
                reasons = []
                if key_changed:
                    reasons.append(f'key: {existing_key} -> {desired_key}')
                if sparse_changed:
                    reasons.append(f'sparse: {existing_sparse} -> {desired_sparse}')
                if unique_changed:
                    reasons.append(f'unique: {existing_unique} -> {desired_unique}')
                logger.info(
                    'MongoDB 已删除属性冲突的旧索引 | collection=%s | index=%s | reasons=%s',
                    collection.name, desired_name, ', '.join(reasons),
                )
            else:
                continue
        for existing_name, existing_index in list(index_information.items()):
            if existing_name == '_id_' or existing_name == desired_name:
                continue
            existing_key = _normalize_index_key(existing_index.get('key'))
            existing_sparse = bool(existing_index.get('sparse', False))
            existing_unique = bool(existing_index.get('unique', False))
            if existing_key == desired_key and (existing_sparse != desired_sparse or existing_unique != desired_unique or existing_name != desired_name):
                collection.drop_index(existing_name)
                logger.info('MongoDB 已删除重复或重命名的旧索引 | collection=%s | index=%s -> %s', collection.name, existing_name, desired_name)
        safe_indexes.append(desired)
    return safe_indexes


def init_mongodb_collections() -> Dict[str, Any]:
    database = db_operator.connect()
    if database is None:
        logger.warning('MongoDB 初始化跳过：数据库连接不可用')
        return {'success': False, 'message': '数据库连接不可用', 'data': {}}

    try:
        existing_collections = set(database.list_collection_names())
    except Exception as error:
        logger.exception('MongoDB 初始化跳过：读取集合列表失败 | error=%s', error)
        return {'success': False, 'message': f'读取集合列表失败: {error}', 'data': {}}
    created_collections = []
    indexed_collections = []
    failed_collections = []

    for definition in COLLECTION_DEFINITIONS:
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
                reconcile_ttl_indexes(collection, TTL_INDEX_DEFINITIONS.get(collection_name, []))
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
