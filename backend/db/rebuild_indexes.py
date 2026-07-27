import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, IndexModel, MongoClient


base_dir = Path(__file__).resolve().parent.parent
load_dotenv(base_dir / '.env')

sys.path.insert(0, str(base_dir))

from db.init_mongodb import COLLECTION_DEFINITIONS, TTL_INDEX_DEFINITIONS
from utils.logging_utils import get_logger


logger = get_logger('DB_REBUILD')


def get_database():
    mongo_uri = str(os.getenv('MONGODB_URI', '') or '').strip()
    db_name = str(os.getenv('MONGODB_DB_NAME', 'jiashi') or 'jiashi').strip() or 'jiashi'
    if not mongo_uri:
        logger.error('MONGODB_URI 未配置')
        return None
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    return client[db_name]


def rebuild_all_indexes() -> dict:
    database = get_database()
    if database is None:
        return {'success': False, 'message': '数据库连接失败'}

    existing_collections = set(database.list_collection_names())
    dropped_count = 0
    created_count = 0
    skipped_collections = []
    failed_collections = []

    for definition in COLLECTION_DEFINITIONS:
        collection_name = str(definition.get('name', '')).strip()
        if not collection_name:
            continue

        try:
            if collection_name not in existing_collections:
                skipped_collections.append(collection_name)
                logger.info('集合不存在，跳过 | collection=%s', collection_name)
                continue

            collection = database[collection_name]
            index_info = collection.index_information()

            for index_name in list(index_info.keys()):
                if index_name == '_id_':
                    continue
                collection.drop_index(index_name)
                dropped_count += 1
                logger.info('已删除索引 | collection=%s | index=%s', collection_name, index_name)

            indexes = definition.get('indexes') or []
            if indexes:
                collection.create_indexes(indexes)
                created_count += len(indexes)
                for idx in indexes:
                    logger.info('已创建索引 | collection=%s | index=%s', collection_name, idx.document.get('name', ''))

            ttl_definitions = TTL_INDEX_DEFINITIONS.get(collection_name, []) or []
            for ttl_def in ttl_definitions:
                field_name = str(ttl_def.get('field', '')).strip()
                index_name = str(ttl_def.get('name', '')).strip()
                expire_after_seconds = int(ttl_def.get('expire_after_seconds', 0) or 0)
                if field_name and index_name:
                    ttl_index = IndexModel(
                        [(field_name, ASCENDING)],
                        name=index_name,
                        expireAfterSeconds=expire_after_seconds,
                    )
                    collection.create_indexes([ttl_index])
                    created_count += 1
                    logger.info('已创建TTL索引 | collection=%s | index=%s | expire=%ss', collection_name, index_name, expire_after_seconds)

            logger.info('集合索引重建完成 | collection=%s', collection_name)
        except Exception as error:
            logger.exception('集合索引重建失败 | collection=%s | error=%s', collection_name, error)
            failed_collections.append({'collection': collection_name, 'error': str(error)})

    logger.info(
        '全部索引重建完成 | dropped=%s | created=%s | skipped=%s | failed=%s',
        dropped_count, created_count, len(skipped_collections), len(failed_collections),
    )

    return {
        'success': not failed_collections,
        'message': '索引重建完成',
        'data': {
            'dropped_count': dropped_count,
            'created_count': created_count,
            'skipped_collections': skipped_collections,
            'failed_collections': failed_collections,
        }
    }


if __name__ == '__main__':
    print('开始重建所有 MongoDB 索引...')
    print('注意：此操作仅删除和重建索引，不会影响任何文档数据。')
    print()
    result = rebuild_all_indexes()
    print()
    if result['success']:
        print('索引重建成功！')
    else:
        print('索引重建部分失败，请查看日志。')
    print(f"删除旧索引: {result['data']['dropped_count']} 个")
    print(f"创建新索引: {result['data']['created_count']} 个")
    if result['data']['skipped_collections']:
        print(f"跳过的集合: {', '.join(result['data']['skipped_collections'])}")
    if result['data']['failed_collections']:
        print(f"失败的集合:")
        for f in result['data']['failed_collections']:
            print(f"  - {f['collection']}: {f['error']}")
