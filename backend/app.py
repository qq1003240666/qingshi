from importlib import import_module
from typing import Iterable

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from utils.logging_utils import get_logger, setup_logging
from utils.middleware_utils import create_request_log_middleware
from db.init_mongodb import init_mongodb_collections
from config import POSTER_DIR


MODULE_ROUTER_NAMES = (
    'common',
    'profile',
    'family',
    'career',
    'message',
    'organization',
    'time_capsule',
    'engraving',
    'ai',
    'aiAvatar',
    'web',
    'homepage',
)


def load_module_routers(fastapi_app: FastAPI, module_names: Iterable[str] = MODULE_ROUTER_NAMES) -> None:
    for module_name in module_names:
        router_module = import_module(f'modules.{module_name}.router')
        router = getattr(router_module, 'router', None)
        if not isinstance(router, APIRouter):
            logger.warning('模块路由未定义或类型无效，已跳过: %s', module_name)
            continue
        fastapi_app.include_router(router)
        logger.info('已加载模块路由: %s', module_name)


setup_logging()
logger = get_logger('APP')
init_mongodb_collections()

app = FastAPI(title='青史永存后端', version='2.0.0')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
    allow_credentials=True,
)
app.middleware('http')(create_request_log_middleware())
load_module_routers(app)

# 挂载海报静态文件目录
if POSTER_DIR.exists():
    app.mount('/posters', StaticFiles(directory=str(POSTER_DIR)), name='posters')
    logger.info('已挂载海报静态目录: %s', POSTER_DIR)
else:
    logger.warning('海报目录不存在，跳过静态挂载: %s', POSTER_DIR)

from shared.audit_trigger import set_audit_fn
from modules.common.service import audit_text_fields_before_save
set_audit_fn(audit_text_fields_before_save)

if __name__ == '__main__':
    import uvicorn
    logger.info('[APP] 启动 uvicorn 服务 | host=0.0.0.0 | port=8000')
    uvicorn.run('app:app', host='0.0.0.0', port=8000, reload=True, access_log=False)
