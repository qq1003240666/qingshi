"""
青史永存 - FastAPI Backend (modularized v0.5.0)
"""
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / '.env')

from utils.logging_utils import setup_logging, get_logger
from utils.middleware_utils import create_request_log_middleware

# Wire up audit trigger (lazy - will be set when common module is loaded)
from shared.audit_trigger import set_audit_fn

setup_logging()
logger = get_logger('APP')

# Import all routers
from modules.common.router import router as common_router
from modules.family.router import router as family_router
from modules.career.router import router as career_router
from modules.career.share_router import router as career_share_router
from modules.profile.router import router as profile_router
from modules.message.router import router as message_router
from modules.time_capsule.router import router as time_capsule_router
from modules.engraving.router import router as engraving_router
from modules.organization.router import router as organization_router

# Try to set up audit trigger if common service is available
try:
    from modules.common.service import audit_text_fields_before_save as _audit_impl
    set_audit_fn(_audit_impl)
    logger.info('Audit trigger wired successfully')
except Exception as e:
    logger.warning('Audit trigger not available: %s', e)

app = FastAPI(title='青史永存重构版后端', version='0.5.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*']
)
app.middleware('http')(create_request_log_middleware())

# Mount all routers
app.include_router(common_router)
app.include_router(family_router)
app.include_router(career_router)
app.include_router(career_share_router)
app.include_router(profile_router)
app.include_router(message_router)
app.include_router(time_capsule_router)
app.include_router(engraving_router)
app.include_router(organization_router)

logger.info('青史永存后端启动完成 (modularized v0.5.0)')

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('app:app', host='0.0.0.0', port=8000, reload=True)
