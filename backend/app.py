from importlib import import_module
from typing import Iterable
import os

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import CORS_ALLOW_ORIGINS
from utils.logging_utils import get_logger, setup_logging
from utils.middleware_utils import create_request_log_middleware


# 已迁移的业务模块列表（模块名需与 backend/modules/<模块名>/ 目录严格一致）
# 未迁移的模块不得在此注册，否则 import_module 会抛 ModuleNotFoundError
# 当前所有业务模块均未迁移，列表留空；迁移一个添加一个
MODULE_ROUTER_NAMES: tuple = (
    'common',
    'profile',
    'career',
    'ai_avatar',
    'message',
    'familytree',
    'ai',
    'time_capsule',
    'ai_plugin',
    'organization',
    'engraving',
    # 'web',
    'homepage',
    'follow',
)


def load_module_routers(fastapi_app: FastAPI, module_names: Iterable[str] = MODULE_ROUTER_NAMES) -> None:
    for module_name in module_names:
        try:
            router_module = import_module(f'modules.{module_name}.router')
        except ModuleNotFoundError:
            logger.warning('模块路由未找到，已跳过: %s', module_name)
            continue
        router = getattr(router_module, 'router', None)
        if not isinstance(router, APIRouter):
            logger.warning('模块路由未定义或类型无效，已跳过: %s', module_name)
            continue
        fastapi_app.include_router(router)
        logger.info('已加载模块路由: %s', module_name)


setup_logging()
logger = get_logger('APP')


# 数据库集合与索引初始化
from db.init_mongodb import init_mongodb_collections
init_mongodb_collections()

# TODO: 迁移 backend/config/ 后取消注释
# from config import POSTER_DIR

# 审核触发器：将 common.service 的文本审核实现注入到 shared.audit_trigger
from shared.audit_trigger import set_audit_fn
from modules.common.service import audit_text_fields_before_save
set_audit_fn(audit_text_fields_before_save)


app = FastAPI(title='青史永存后端', version='2.0.0')
# 跨域来源白名单：由 CORS_ALLOW_ORIGINS 配置，未配置时只允许已知 H5 域名与本地开发来源
# 认证使用 Authorization 请求头而非 Cookie，因此不开启 allow_credentials
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
    allow_headers=['Authorization', 'Content-Type', 'X-Client-Platform'],
    allow_credentials=False,
)
if not str(os.getenv('CORS_ALLOW_ORIGINS', '') or '').strip():
    logger.warning('未显式配置 CORS_ALLOW_ORIGINS，已回退到 H5_WEB_BASE_URL 与本地开发来源；生产环境请显式配置')
app.middleware('http')(create_request_log_middleware())
# 限流中间件：注册在日志中间件之后（Starlette 后注册的更靠外层），优先拦截超限请求
from utils.middleware_utils import create_rate_limit_middleware
app.middleware('http')(create_rate_limit_middleware())


@app.get('/health')
async def health_check():
    """健康检查端点，用于验证服务是否正常运行。"""
    return {
        'code': 200,
        'message': 'ok',
        'data': {
            'service': '青史永存后端',
            'version': '2.0.0',
            'status': 'running',
        }
    }


load_module_routers(app)

# V2 统一录入路由（/import）——独立于 /phone_upload
from modules.ai_plugin.import_router import router as import_router
app.include_router(import_router)
logger.info('已加载模块路由: ai_plugin.import (V2 统一录入)')

# 组织关系树独立路由（与 /family_tree 对齐，前缀 /org_tree，不挂在 /organization 下）
from modules.organization.org_tree_router import org_tree_router
app.include_router(org_tree_router)
logger.info('已加载模块路由: organization.org_tree')

# 挂载海报静态文件目录
# TODO: 迁移 backend/config/ 中 POSTER_DIR 定义后恢复
# if POSTER_DIR.exists():
#     app.mount('/posters', StaticFiles(directory=str(POSTER_DIR)), name='posters')
#     logger.info('已挂载海报静态目录: %s', POSTER_DIR)
# else:
#     logger.warning('海报目录不存在，跳过静态挂载: %s', POSTER_DIR)


if __name__ == '__main__':
    import uvicorn
    logger.info('[APP] 启动 uvicorn 服务 | host=0.0.0.0 | port=8000')
    uvicorn.run('app:app', host='0.0.0.0', port=8000, reload=True, access_log=False)
