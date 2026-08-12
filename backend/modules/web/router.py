"""
官网数据统计路由
"""
from fastapi import APIRouter

from shared.response import build_api_response
from utils.logging_utils import get_logger
from modules.web.service import get_platform_stats

logger = get_logger('WEB')

router = APIRouter(prefix='/web', tags=['web'])


@router.get('/stats')
async def get_stats():
    """获取平台统计数据（官网展示用，无需鉴权）"""
    try:
        stats = get_platform_stats()
        return build_api_response(200, '获取统计数据成功', stats)
    except Exception:
        logger.exception('获取统计数据失败')
        return build_api_response(500, '获取统计数据失败')
