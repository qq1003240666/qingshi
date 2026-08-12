"""
官网数据统计服务
"""
from typing import Dict, Any

from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('WEB')


def get_platform_stats() -> Dict[str, Any]:
    """查询平台统计数据"""
    stats_config = [
        ('user_profile', 'user_count'),
        ('career_events', 'career_event_count'),
        ('family_layer', 'family_count'),
        ('upload_files', 'memory_count'),
    ]
    result = {}
    for collection_name, field_name in stats_config:
        try:
            collection = db_operator.get_collection(collection_name)
            if collection is None:
                logger.warning('统计查询集合不可用: %s', collection_name)
                result[field_name] = 0
                continue
            count = collection.count_documents({})
            result[field_name] = int(count)
        except Exception:
            logger.exception('统计查询异常 | collection: %s', collection_name)
            result[field_name] = 0
    return result
