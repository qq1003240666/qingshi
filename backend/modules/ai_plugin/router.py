"""手机扫码上传 —— 路由层。

路由前缀：/phone_upload
接口：
- POST /phone_upload/start     桌面发起（有活跃会话则复用）
- POST /phone_upload/info      手机查询会话与已传文件
- POST /phone_upload/sign      手机申请临时桶上传签名
- POST /phone_upload/complete  手机登记单张文件（拍摄时间/GPS）
- POST /phone_upload/finish    手机或电脑标记「传完了」
- POST /phone_upload/status    桌面轮询会话与文件（含缩略图）
- POST /phone_upload/imported  桌面导入完成后收尾（删临时目录）
- POST /phone_upload/cancel    桌面取消并清理
- POST /phone_upload/preview   桌面推 AI 分类结果到 session（planned_events）
- GET  /phone_upload/preview   手机/电脑 H5 读分类预览数据
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Query

from shared.auth_deps import oauth2_scheme, require_valid_token
from shared.response import build_api_response
from shared.time_utils import format_time_text
from utils.logging_utils import get_logger

from config import PHONE_UPLOAD_MAX_FILE_SIZE

from modules.ai_plugin.service import (
    SESSIONS,
    _now_text,
    build_preview_payload,
    build_runtime_error,
    build_session_payload,
    build_upload_signature,
    cancel_session,
    create_or_reuse_session,
    db_operator,
    get_session,
    mark_completed,
    mark_imported,
    mark_importing,
    register_file,
    set_planned_events,
    validate_phone_token,
)

logger = get_logger('PHONE_UPLOAD')
router = APIRouter(prefix='/phone_upload', tags=['Phone Upload'])

MAX_SIGN_TTL_SECONDS = 600


def _desktop_uid(token: Optional[str]):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return None, payload
    uid = str(payload.get('uid', '') or '').strip()
    if not uid:
        return None, build_api_response(401, '登录状态无效')
    return uid, None


def _require_staging():
    return build_runtime_error()


@router.post('/start')
async def start_phone_upload(request_data: dict = Body(default={}),
                             token: Optional[str] = Depends(oauth2_scheme)):
    """桌面发起：复用未过期的会话，返回二维码与上传地址。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        runtime_error = _require_staging()
        if runtime_error:
            return runtime_error

        session, phone_token, reused = create_or_reuse_session(uid)
        document = get_session(session['session_id']) or session
        data = build_session_payload(document, phone_token, include_object_key=True)
        data['reused'] = reused
        return build_api_response(200, '复用已有上传会话' if reused else '上传会话已创建', data)
    except Exception as exc:
        logger.exception('创建手机上传会话失败')
        return build_api_response(500, f'创建上传会话失败：{exc}')


@router.post('/local_import')
async def local_import_session(request_data: dict = Body(default={}),
                               token: Optional[str] = Depends(oauth2_scheme)):
    """本地目录图片导入：创建 session + 返回 prefix/bucket，让插件侧上传本地文件到临时桶。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        # 也要求临时桶配置（要存文件）
        staging_error = _require_staging()
        if staging_error:
            return staging_error
        session, phone_token, reused = create_or_reuse_session(uid)
        # 本地导入先标记 waiting，文件传完再 mark_completed
        db_operator.update_one(SESSIONS, {'session_id': session['session_id']}, {
            'import_type': 'local',
            'status': 'waiting',
        })
        session['status'] = 'waiting'
        session['import_type'] = 'local'
        data = {
            'session_id': session['session_id'],
            'prefix': session.get('prefix') or '',
            'bucket': session.get('bucket') or '',
            'phone_token': phone_token,  # 插件侧注册文件用
            'expires_at_ts': session.get('expires_at_ts') or 0,
        }
        return build_api_response(200, '本地导入会话已创建', data)
    except Exception as exc:
        logger.exception('创建本地导入会话失败')
        return build_api_response(500, f'创建本地导入会话失败：{exc}')


@router.post('/info')
async def phone_upload_info(request_data: dict = Body(...)):
    """手机扫码后拉取会话信息（token 校验，无需登录）。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效，请在电脑上重新发起上传')
        data = build_session_payload(session)
        data['server_time'] = format_time_text()
        return build_api_response(200, 'ok', data)
    except Exception as exc:
        logger.exception('读取手机上传会话失败')
        return build_api_response(500, f'读取会话失败：{exc}')


@router.post('/sign')
async def phone_upload_sign(request_data: dict = Body(...)):
    """申请临时桶直传签名：支持手机 POST policy 和本地导入 PUT 直传。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效，请在电脑上重新发起上传')
        if session.get('status') == 'completed':
            return build_api_response(400, '本次上传已标记完成')

        prefix = str(session.get('prefix') or '')
        # 允許前端指定 object_key（本地導入場景），否則後端按規則生成
        requested_key = str((request_data or {}).get('object_key') or '').strip()
        if requested_key and requested_key.startswith(prefix):
            object_key = requested_key
        else:
            file_name = str((request_data or {}).get('file_name') or '').strip()
            extension = file_name.rsplit('.', 1)[-1].lower() if '.' in file_name else 'jpg'
            if extension not in ('jpg', 'jpeg', 'png', 'webp', 'gif', 'heic', 'heif'):
                return build_api_response(400, f'暂不支持的格式：{extension or "未知"}')
            object_key = f"{prefix}{datetime_stamp()}_{secrets_suffix()}.{extension}"

        requested_size = int((request_data or {}).get('file_size') or 0)
        max_size = requested_size if requested_size > 0 else PHONE_UPLOAD_MAX_FILE_SIZE
        signature = build_upload_signature(
            object_key,
            int(__import__('time').time()) + MAX_SIGN_TTL_SECONDS,
            max_size=max_size,
        )
        # 本地導入場景：額外返回 PUT 直傳的簽名 URL
        signature['object_key'] = object_key
        return build_api_response(200, 'ok', signature)
    except Exception as exc:
        logger.exception('生成上传签名失败')
        return build_api_response(500, f'生成上传签名失败：{exc}')


@router.post('/complete')
async def phone_upload_complete(request_data: dict = Body(...)):
    """手机登记单张：校验归属与上限，记录拍摄时间和 GPS。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效，请在电脑上重新发起上传')
        result = register_file(session, request_data or {})
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'], result.get('data'))
    except Exception as exc:
        logger.exception('登记手机上传文件失败')
        return build_api_response(500, f'登记文件失败：{exc}')


@router.post('/finish')
async def phone_upload_finish(request_data: dict = Body(default={}),
                              token: Optional[str] = Depends(oauth2_scheme)):
    """手机点「完成」或电脑点「我已传完」，效果一致。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()

        uid, error = _desktop_uid(token)
        if uid:
            session = get_session(session_id)
            if not session or session.get('uid') != uid:
                return build_api_response(404, '上传会话不存在')
            result = mark_completed(session_id, 'desktop')
        else:
            session = get_session(session_id)
            if not validate_phone_token(session, phone_token):
                return error or build_api_response(401, '二维码已失效')
            result = mark_completed(session_id, 'phone')

        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'])
    except Exception as exc:
        logger.exception('标记上传完成失败')
        return build_api_response(500, f'标记完成失败：{exc}')


@router.post('/status')
async def phone_upload_status(request_data: dict = Body(default={}),
                              token: Optional[str] = Depends(oauth2_scheme)):
    """桌面轮询：会话状态 + 文件列表（含 10 分钟签名缩略图）。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id) if session_id else None
        if session and session.get('uid') != uid:
            return build_api_response(404, '上传会话不存在')
        if not session:
            return build_api_response(200, '当前没有上传会话', None)
        if session.get('status') == 'completed':
            mark_importing(session_id)
            session = get_session(session_id) or session
        return build_api_response(200, 'ok', build_session_payload(session, include_object_key=True))
    except Exception as exc:
        logger.exception('读取上传状态失败')
        return build_api_response(500, f'读取状态失败：{exc}')


@router.post('/imported')
async def phone_upload_imported(request_data: dict = Body(...),
                                token: Optional[str] = Depends(oauth2_scheme)):
    """桌面写入生涯完成后收尾：登记 upload_file_id、删除整个临时目录。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session or session.get('uid') != uid:
            return build_api_response(404, '上传会话不存在')

        event_ids = request_data.get('event_ids') or []
        upload_file_ids = request_data.get('upload_file_ids') or {}
        if not isinstance(event_ids, list):
            event_ids = []
        if not isinstance(upload_file_ids, dict):
            upload_file_ids = {}
        result = mark_imported(session_id, event_ids, upload_file_ids)
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'], result.get('data'))
    except Exception as exc:
        logger.exception('手机上传导入收尾失败')
        return build_api_response(500, f'导入收尾失败：{exc}')


@router.post('/cancel')
async def phone_upload_cancel(request_data: dict = Body(...),
                              token: Optional[str] = Depends(oauth2_scheme)):
    """桌面取消：删临时目录并结束会话。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session or session.get('uid') != uid:
            return build_api_response(404, '上传会话不存在')
        result = cancel_session(session_id)
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'], result.get('data'))
    except Exception as exc:
        logger.exception('取消手机上传失败')
        return build_api_response(500, f'取消失败：{exc}')


@router.post('/preview')
async def phone_upload_preview_post(request_data: dict = Body(...),
                                    token: Optional[str] = Depends(oauth2_scheme)):
    """桌面 AI 分类后把 planned_events 存到 session（H5 预览页读取）。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session or session.get('uid') != uid:
            return build_api_response(404, '上传会话不存在')
        planned_events = request_data.get('planned_events') or []
        result = set_planned_events(session_id, planned_events)
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'], result.get('data'))
    except Exception as exc:
        logger.exception('存预览事件失败')
        return build_api_response(500, f'存预览失败：{exc}')


@router.post('/preview_read')
async def phone_upload_preview_read(request_data: dict = Body(...)):
    """手机/电脑 H5 读分类预览数据（planned_events + 带签名的图片 URL）。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '上传会话不存在')
        phone_token = str((request_data or {}).get('token') or '').strip()
        if phone_token and validate_phone_token(session, phone_token):
            pass
        elif phone_token:
            uid, err = _desktop_uid(phone_token)
            if not err and uid and session.get('uid') == uid:
                pass
            else:
                return build_api_response(401, '校验失败')
        preview = build_preview_payload(session)
        return build_api_response(200, 'ok', preview)
    except Exception as exc:
        logger.exception('读预览失败')
        return build_api_response(500, f'读预览失败：{exc}')


@router.post('/preview_update')
async def phone_upload_preview_update(request_data: dict = Body(...)):
    """H5 端改完 planned_events（用户调了标题/删了图/移动到废弃桶）后推回 session。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '上传会话不存在')
        planned_events = request_data.get('planned_events') or []
        discard_group = request_data.get('discard_group')
        # 合并 discard_group 到 planned_events（discard=true）
        full_list = list(planned_events)
        if discard_group and discard_group.get('file_keys'):
            discard_group['discard'] = True
            full_list.append(discard_group)
        result = set_planned_events(session_id, full_list)
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, '已同步', {'count': len(full_list)})
    except Exception as exc:
        logger.exception('同步预览失败')
        return build_api_response(500, f'同步失败：{exc}')


@router.post('/confirm')
async def phone_upload_confirm(request_data: dict = Body(...),
                               token: Optional[str] = Depends(oauth2_scheme)):
    """确认完成：标记 session 为 confirmed 状态。真正的写入由 AI 插件侧完成（它有签名能力）。"""
    try:
        uid, error = _desktop_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session or session.get('uid') != uid:
            return build_api_response(404, '上传会话不存在')
        db_operator.update_one(SESSIONS, {'session_id': session_id}, {
            'status': 'confirmed',
            'confirmed_at': _now_text(),
        })
        return build_api_response(200, '已确认，AI 侧会自动开始写入')
    except Exception as exc:
        logger.exception('确认失败')
        return build_api_response(500, f'确认失败：{exc}')


def datetime_stamp() -> str:
    import datetime as _datetime
    return _datetime.datetime.now().strftime('%Y%m%d%H%M%S')


def secrets_suffix() -> str:
    import secrets as _secrets
    return _secrets.token_hex(4)
