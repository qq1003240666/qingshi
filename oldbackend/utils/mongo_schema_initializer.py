from typing import Any, Dict, List, Optional

from utils.logging_utils import get_logger
from utils.mongo_schema_config import COLLECTION_SCHEMAS


logger = get_logger('MONGO_SCHEMA')


# 入参：无；此变量作用：集中记录时光胶囊相关集合的字段职责、查询来源与索引意图，便于初始化文件同时承担结构文档说明。
TIME_CAPSULE_SCHEMA_DOCS = {
	'time_capsules': {
		'description': '时光胶囊主表，负责保存胶囊正文、媒体、封面、接收人列表和真实解锁时间。',
		'fields': {
			'capsule_id': '胶囊业务主键，前端详情与列表跳转统一使用。',
			'sender_uid': '发送人 uid，用于我发送的胶囊查询。',
			'title': '胶囊标题。',
			'content_type': '自动生成的内容类型，当前可能是 text_only、image_only、image_text、video_capsule。',
			'text_content': '胶囊正文。',
			'media_list': '胶囊媒体列表，保存 upload_file_id、url、media_type、content_type、file_size。',
			'cover_url': '胶囊封面，只取第一张图片；没有图片时为空字符串。',
			'receiver_uid_list': '接收人 uid 列表，便于发送视角快速预览。',
			'receiver_count': '接收人数。',
			'unlock_date': '前端日期选择器使用的 YYYY-MM-DD 字符串。',
			'unlock_at': '真实解锁时间，统一按北京时间当天 00:00:00 写入。',
			'status': '主文档状态，当前列表与详情接口只查询 active。',
			'created_at': '创建时间，统一按北京时间写入。',
			'updated_at': '更新时间，统一按北京时间写入。',
		},
		'queries': [
			'POST /time_capsule/my_list：按 sender_uid + status 查询发送列表。',
			'POST /time_capsule/detail：按 capsule_id + status 查询详情主文档。',
			'POST /time_capsule/received_list：按 capsule_id 批量补齐标题、封面、解锁时间等内容字段。',
		],
		'indexes': [
			'capsule_id 唯一索引：支撑详情查询与接收关系回查。',
			'sender_uid + created_at：支撑我发送的胶囊列表倒序查询。',
			'status + created_at：支撑按状态批量清理或统计。',
			'unlock_at：支撑按真实解锁时间做筛选、迁移与运维排查。',
		],
	},
	'time_capsule_receivers': {
		'description': '时光胶囊接收关系表，只负责“谁收到了这枚胶囊”和“这个接收人的阅读状态”。',
		'fields': {
			'receiver_record_id': '接收关系业务主键。',
			'capsule_id': '关联 time_capsules.capsule_id。',
			'sender_uid': '发送人 uid，便于接收列表快速定位发送者。',
			'receiver_uid': '接收人 uid，是收到列表的主查询条件。',
			'unlock_at': '接收关系排序快照；真实解锁判断统一以 time_capsules.unlock_at 为准。',
			'read_status': '阅读状态，当前值为 unread 或 read。',
			'read_at': '首次已读时间。',
			'created_at': '接收关系创建时间。',
			'updated_at': '接收关系更新时间。',
		},
		'queries': [
			'POST /time_capsule/received_list：按 receiver_uid 查询接收关系，再按 capsule_id 批量回主表取内容。',
			'POST /time_capsule/detail：接收视角按 capsule_id + receiver_uid 校验是否有权查看。',
			'POST /time_capsule/mark_read：按 capsule_id + receiver_uid 更新 read_status 与 read_at。',
		],
		'indexes': [
			'receiver_record_id 唯一索引：支撑关系唯一定位。',
			'capsule_id + receiver_uid 唯一索引：支撑接收视角详情和已读更新。',
			'receiver_uid + unlock_at + created_at：支撑我收到的胶囊列表排序。',
			'receiver_uid + read_status + unlock_at：支撑未读筛选与排序。',
			'sender_uid + receiver_uid：支撑后续自发自收、排查或统计查询。',
		],
	},
}


# 入参：collection_name、index_config；此方法作用：根据配置安全创建单个索引，支持重复执行而不会报错中断。
def ensure_single_index(db, collection_name: str, index_config: Dict[str, Any]) -> Dict[str, Any]:
	keys = index_config.get('keys') or []
	options = dict(index_config.get('options') or {})
	index_name = options.get('name', '')
	if not keys:
		return {'success': False, 'message': f'集合 {collection_name} 索引 keys 为空'}

	try:
		created_name = db[collection_name].create_index(keys, **options)
		logger.info('集合索引已确保存在 | collection: %s | index: %s', collection_name, created_name or index_name)
		return {'success': True, 'message': '索引处理成功', 'data': {'index_name': created_name or index_name}}
	except Exception:
		logger.exception('创建索引失败 | collection: %s | index: %s', collection_name, index_name)
		return {'success': False, 'message': f'创建索引失败: {collection_name}.{index_name}'}


# 入参：db、schemas；此方法作用：按配置预创建 MongoDB 集合及索引，可重复执行，供启动钩子和独立脚本复用。
def ensure_mongodb_collections_and_indexes(db, schemas: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
	if db is None:
		return {'success': False, 'message': 'MongoDB 数据库实例为空', 'data': {'collections': [], 'indexes': []}}

	active_schemas = schemas if isinstance(schemas, list) and schemas else COLLECTION_SCHEMAS
	collection_results = []
	index_results = []

	try:
		existing_collections = set(db.list_collection_names())
		for schema_item in active_schemas:
			collection_name = str(schema_item.get('collection', '')).strip()
			if not collection_name:
				continue

			if collection_name not in existing_collections:
				db.create_collection(collection_name)
				logger.info('已创建集合 | collection: %s', collection_name)
				collection_results.append({'collection': collection_name, 'created': True})
			else:
				logger.info('集合已存在，跳过创建 | collection: %s', collection_name)
				collection_results.append({'collection': collection_name, 'created': False})

			for index_config in schema_item.get('indexes') or []:
				index_result = ensure_single_index(db, collection_name, index_config)
				index_results.append({
					'collection': collection_name,
					'index_name': (index_config.get('options') or {}).get('name', ''),
					'success': index_result['success']
				})
				if not index_result['success']:
					return {
						'success': False,
						'message': index_result['message'],
						'data': {
							'collections': collection_results,
							'indexes': index_results,
						}
					}

		return {
			'success': True,
			'message': 'MongoDB 集合与索引初始化完成',
			'data': {
				'collections': collection_results,
				'indexes': index_results,
			}
		}
	except Exception:
		logger.exception('初始化 MongoDB 集合与索引失败')
		return {
			'success': False,
			'message': '初始化 MongoDB 集合与索引失败',
			'data': {
				'collections': collection_results,
				'indexes': index_results,
			}
		}
