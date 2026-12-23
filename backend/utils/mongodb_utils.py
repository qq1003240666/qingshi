import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database


load_dotenv(Path(__file__).resolve().parent.parent / '.env')


class DBOperator:
    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None

    def connect(self) -> Optional[Database]:
        if self.db is not None:
            return self.db

        mongo_uri = str(os.getenv('MONGODB_URI', '') or '').strip()
        db_name = str(os.getenv('MONGODB_DB_NAME', 'qingshi_pro') or 'qingshi_pro').strip() or 'qingshi_pro'
        if not mongo_uri:
            return None

        self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        return self.db

    def get_collection(self, collection_name: str) -> Optional[Collection]:
        database = self.connect()
        safe_collection_name = str(collection_name or '').strip()
        if database is None or not safe_collection_name:
            return None
        return database[safe_collection_name]

    def _sanitize_document(self, document: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not isinstance(document, dict):
            return {}
        safe_document = dict(document)
        safe_document.pop('_id', None)
        return safe_document

    def _sanitize_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [self._sanitize_document(document) for document in documents if isinstance(document, dict)]

    def find_one(self, collection_name: str, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None:
            return {'success': False, 'data': {}, 'message': '集合不可用'}
        document = collection.find_one(query or {}, projection) or {}
        return {'success': True, 'data': self._sanitize_document(document), 'message': '查询成功'}

    def find_many(self, collection_name: str, query: Optional[Dict[str, Any]] = None, limit: int = 0,
                  sort: Optional[Sequence[Tuple[str, int]]] = None,
                  projection: Optional[Dict[str, Any]] = None,
                  skip: int = 0) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None:
            return {'success': False, 'data': [], 'message': '集合不可用'}
        cursor = collection.find(query or {}, projection)
        if isinstance(skip, int) and skip > 0:
            cursor = cursor.skip(skip)
        if sort:
            cursor = cursor.sort(list(sort))
        if isinstance(limit, int) and limit > 0:
            cursor = cursor.limit(limit)
        return {'success': True, 'data': self._sanitize_documents(list(cursor)), 'message': '查询成功'}

    def insert_one(self, collection_name: str, document: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None or not isinstance(document, dict) or not document:
            return {'success': False, 'data': {}, 'message': '插入参数无效'}
        result = collection.insert_one(dict(document))
        return {
            'success': True,
            'data': {'inserted_id': str(result.inserted_id)},
            'message': '插入成功'
        }

    def insert_many(self, collection_name: str, documents: Optional[List[Dict[str, Any]]], ordered: bool = True) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        valid_documents = [dict(document) for document in (documents or []) if isinstance(document, dict) and document]
        if collection is None or not valid_documents:
            return {'success': False, 'data': {}, 'message': '批量插入参数无效'}
        result = collection.insert_many(valid_documents, ordered=ordered)
        return {
            'success': True,
            'data': {'inserted_ids': [str(item) for item in (result.inserted_ids or [])], 'inserted_count': len(result.inserted_ids or [])},
            'message': '批量插入成功'
        }

    def update_one(self, collection_name: str, query: Optional[Dict[str, Any]], update_data: Optional[Dict[str, Any]], upsert: bool = False, use_set: bool = True) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None or not isinstance(update_data, dict) or not update_data:
            return {'success': False, 'data': {}, 'message': '更新参数无效'}
        if not isinstance(query, dict) or not query:
            return {'success': False, 'data': {}, 'message': '更新条件不能为空'}

        final_update_data = update_data
        if use_set and not any(str(key).startswith('$') for key in update_data.keys()):
            final_update_data = {'$set': update_data}

        result = collection.update_one(query, final_update_data, upsert=upsert)
        return {
            'success': True,
            'data': {
                'matched_count': int(result.matched_count),
                'modified_count': int(result.modified_count),
                'upserted_id': str(result.upserted_id) if result.upserted_id else ''
            },
            'message': '更新成功'
        }

    def delete_one(self, collection_name: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None:
            return {'success': False, 'data': {}, 'message': '集合不可用'}
        result = collection.delete_one(query or {})
        return {
            'success': True,
            'data': {'deleted_count': int(result.deleted_count)},
            'message': '删除成功'
        }

    def delete_many(self, collection_name: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        collection = self.get_collection(collection_name)
        if collection is None:
            return {'success': False, 'data': {}, 'message': '集合不可用'}
        result = collection.delete_many(query or {})
        return {
            'success': True,
            'data': {'deleted_count': int(result.deleted_count)},
            'message': '批量删除成功'
        }

    def transaction_operation(self, operations: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
        operation_list = [item for item in (operations or []) if isinstance(item, dict)]
        if not operation_list:
            return {'success': False, 'data': {}, 'message': '事务操作为空'}
        database = self.connect()
        if database is None or self.client is None:
            return {'success': False, 'data': {}, 'message': '数据库连接不可用'}

        def execute_operation(collection: Collection, operation: Dict[str, Any], session=None) -> None:
            action = str(operation.get('operation', '')).strip()
            if action == 'insert_one':
                collection.insert_one(dict(operation.get('document') or {}), session=session)
                return
            if action == 'insert_many':
                documents = [dict(item) for item in (operation.get('documents') or []) if isinstance(item, dict) and item]
                if not documents:
                    raise ValueError('事务 insert_many 缺少 documents')
                collection.insert_many(documents, ordered=bool(operation.get('ordered', True)), session=session)
                return
            if action == 'update_one':
                update_data = operation.get('update_data') or {}
                if not isinstance(update_data, dict) or not update_data:
                    raise ValueError('事务 update_one 缺少 update_data')
                final_update_data = update_data
                if bool(operation.get('use_set', True)) and not any(str(key).startswith('$') for key in update_data.keys()):
                    final_update_data = {'$set': update_data}
                result = collection.update_one(operation.get('query') or {}, final_update_data, upsert=bool(operation.get('upsert', False)), session=session)
                if operation.get('require_match') and not result.matched_count:
                    raise ValueError('事务更新条件已改变')
                return
            if action == 'delete_one':
                collection.delete_one(operation.get('query') or {}, session=session)
                return
            if action == 'delete_many':
                collection.delete_many(operation.get('query') or {}, session=session)
                return
            raise ValueError(f'不支持的事务操作: {action}')
        try:
            with self.client.start_session() as session:
                with session.start_transaction():
                    for operation in operation_list:
                        collection_name = str(operation.get('collection', '')).strip()
                        collection = self.get_collection(collection_name)
                        if collection is None:
                            raise ValueError('事务操作参数无效')
                        execute_operation(collection, operation, session=session)
            return {'success': True, 'data': {'operation_count': len(operation_list)}, 'message': '事务执行成功'}
        except Exception as error:
            return {'success': False, 'data': {}, 'message': f'事务执行失败: {error}'}


db_operator = DBOperator()
