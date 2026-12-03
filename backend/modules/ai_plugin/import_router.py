"""V2 统一录入路由（/import）。

覆盖：AI 分类录入 + 图片目录整理 + 手机扫码上传。
核心约束：commit 前必须 H5 confirm（硬锁在 service.commit_import_session）。
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.auth_deps import oauth2_scheme, require_valid_token
from shared.response import build_api_response
from shared.time_utils import format_time_text
from shared.user_lookup import can_manage_target_user
from utils.logging_utils import get_logger

from modules.ai_plugin.service import (
    SESSIONS,
    FILES,
    create_or_reuse_session,
    create_import_session,
    finish_session,
    get_session,
    build_session_payload,
    build_preview_payload,
    build_upload_url,
    build_phone_upload_url,
    build_upload_signature,
    mark_session_prepared,
    prepare_items_session,
    set_planned_events,
    confirm_session,
    commit_import_session,
    cancel_session,
    register_file,
    mark_completed,
    validate_phone_token,
    purge_staging_prefix,
    db_operator,
    _now_text,
)

logger = get_logger('IMPORT')
router = APIRouter(prefix='/import', tags=['Import V2'])


# ---------------------------------------------------------------------------
# 鉴权辅助
# ---------------------------------------------------------------------------
def _operator_uid(token: Optional[str]):
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return None, payload
    uid = str(payload.get('uid', '') or '').strip()
    if not uid:
        return None, build_api_response(401, '登录状态无效')
    return uid, None


# ---------------------------------------------------------------------------
# V3 统一导入任务（电脑目录 / 手机上传共用）
# ---------------------------------------------------------------------------
@router.post('/session')
async def import_create_session(request_data: dict = Body(default={}),
                                token: Optional[str] = Depends(oauth2_scheme)):
    """创建导入任务记录（电脑目录导入用；分类计划保存在插件本地）。

    Body: { target_uid?: '归属人', ttl_seconds?: 86400 }
    """
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        target_uid = str((request_data or {}).get('target_uid') or '').strip() or uid
        if target_uid != uid:
            if not can_manage_target_user(uid, target_uid):
                return build_api_response(403, '没有权限为该用户导入照片')
        ttl_seconds = int((request_data or {}).get('ttl_seconds') or 86400)
        document = create_import_session(uid, target_uid, source='desktop', ttl_seconds=ttl_seconds)
        return build_api_response(200, '导入任务已创建', {
            'session_id': document['session_id'],
            'source': document.get('source'),
            'target_uid': document.get('uid'),
            'target_name': document.get('target_name'),
            'expires_at_ts': document.get('expires_at_ts'),
        })
    except Exception:
        logger.exception('创建导入任务失败')
        return build_api_response(500, '创建导入任务失败')


@router.post('/session_done')
async def import_session_done(request_data: dict = Body(default={}),
                              token: Optional[str] = Depends(oauth2_scheme)):
    """写入完成后回填结果（唯一写入路径由插件完成）。

    Body: { session_id, event_ids?: [], failures?: [], stats?: {} }
    """
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入任务不存在')
        if str(session.get('operator_uid') or session.get('uid') or '') != uid:
            return build_api_response(403, '无权操作此导入任务')
        result = finish_session(
            session_id,
            event_ids=(request_data or {}).get('event_ids') or [],
            failures=(request_data or {}).get('failures') or [],
            stats=(request_data or {}).get('stats') or {},
            last_error=str((request_data or {}).get('last_error') or ''),
        )
        if not result.get('success'):
            return build_api_response(400, result.get('message') or '回填失败')
        return build_api_response(200, result.get('message'), result.get('data'))
    except Exception:
        logger.exception('回填导入结果失败')
        return build_api_response(500, '回填导入结果失败')


# ---------------------------------------------------------------------------
# AI 工具侧
# ---------------------------------------------------------------------------
@router.post('/prepare')
async def import_prepare(request_data: dict = Body(default={}),
                         token: Optional[str] = Depends(oauth2_scheme)):
    """创建一次录入会话。支持三种场景：
    1. 有 paths[]：AI 准备把本地图片目录上传 → 返回 session + prefix + open_url
    2. 有 items[]：AI 已经想好了纯文字 planned_events → 直接 prepared
    3. 都有或都没有：创建空 session，AI 后续调 classify 推分类

    Body: {
        target_uid?: '归属人',
        paths?: ['E:\\...\\img.jpg', ...],
        items?: [{title, content, startDate, eventTag, ...}, ...]
    }
    """
    try:
        uid, error = _operator_uid(token)
        if error:
            return error

        target_uid = str((request_data or {}).get('target_uid') or '').strip() or uid
        paths = (request_data or {}).get('paths') or []
        items = (request_data or {}).get('items') or []

        # 有纯文字 items → 直接 prepared
        if items and not paths:
            return prepare_items_session(uid, target_uid, items)

        # 其他情况：创建 session，返回 open_url
        document, phone_token, reused = create_or_reuse_session(uid, target_uid)
        session_id = document['session_id']
        open_url = build_upload_url(session_id, phone_token)

        # 有 paths 时把文件登记到 import_files（插件侧负责 OSS PUT 直传）
        if paths:
            db_operator.update_one(SESSIONS, {'session_id': session_id}, {
                'import_type': 'local',
                'status': 'waiting',
                'total_bytes': 0,
                'file_count': 0,
            })

        return build_api_response(200, '导入会话已创建', {
            'session_id': session_id,
            'prefix': document.get('prefix'),
            'bucket': document.get('bucket'),
            'open_url': open_url,
            'phone_token': phone_token,
            'expires_at_ts': document.get('expires_at_ts'),
            'reused': reused,
        })
    except Exception:
        logger.exception('创建导入会话失败')
        return build_api_response(500, '创建会话失败')


@router.post('/classify')
async def import_classify(request_data: dict = Body(...),
                          token: Optional[str] = Depends(oauth2_scheme)):
    """AI 推分类结果 → planned_events，session → prepared。"""
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')
        # V2：校验 operator_uid（允许操作人或归属人都能 classify）
        if str(session.get('operator_uid') or session.get('uid') or '') != uid:
            return build_api_response(403, '无权操作此会话')

        planned_events = (request_data or {}).get('planned_events') or []
        result = set_planned_events(session_id, planned_events)
        if not result.get('success'):
            return build_api_response(400, result.get('message'))

        # AI classify 完成 → session prepared
        # 兼容所有「上传已完成」的状态：phone_complete 会把状态置 uploading，
        # phone_finish 会置 completed；H5 确认按钮只认 prepared/waiting，
        # 所以这里必须把它们统一推进到 prepared，否则用户无法点确认。
        if session.get('status') in ('waiting', 'uploading', 'completed'):
            mark_session_prepared(session_id)

        return build_api_response(200, result.get('message'), result.get('data'))
    except Exception:
        logger.exception('AI 分类失败')
        return build_api_response(500, '分类失败')


@router.post('/commit')
async def import_commit(request_data: dict = Body(...),
                        token: Optional[str] = Depends(oauth2_scheme)):
    """V2 核心硬锁：**必须 session.status == confirmed 才放行**。
    AI 调此工具：uploadMedia → add_event → cleanup → done。
    """
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')
        if str(session.get('operator_uid') or session.get('uid') or '') != uid:
            return build_api_response(403, '无权操作此会话')

        result = commit_import_session(session_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message'), result.get('data'))
        return build_api_response(200, result.get('message'), result.get('data'))
    except Exception:
        logger.exception('导入 commit 失败')
        return build_api_response(500, 'commit 失败')


@router.post('/cancel')
async def import_cancel(request_data: dict = Body(...),
                        token: Optional[str] = Depends(oauth2_scheme)):
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')
        if str(session.get('operator_uid') or session.get('uid') or '') != uid:
            return build_api_response(403, '无权操作此会话')

        result = cancel_session(session_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message'))
        return build_api_response(200, result.get('message'), result.get('data'))
    except Exception:
        logger.exception('取消失败')
        return build_api_response(500, '取消失败')


@router.post('/status')
async def import_status(request_data: dict = Body(default={}),
                        token: Optional[str] = Depends(oauth2_scheme)):
    """轮询会话状态 + 文件列表（AI / H5 都能用）。"""
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id) if session_id else None
        if not session:
            return build_api_response(200, 'ok', None)
        payload = build_session_payload(session, include_object_key=True)
        payload['target_uid'] = session.get('uid')
        return build_api_response(200, 'ok', payload)
    except Exception:
        logger.exception('读取状态失败')
        return build_api_response(500, '读取状态失败')


# ---------------------------------------------------------------------------
# H5 预览页（手机 + 电脑）
# ---------------------------------------------------------------------------
@router.post('/prepare_read')
async def import_prepare_read(request_data: dict = Body(...)):
    """H5 读取预览数据（planned_events + 签名图片 URL）。
    鉴权：phone_token 或 OAuth2 access_token 均可。
    """
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')

        # 两种 token 鉴权方式
        token = str((request_data or {}).get('token') or '').strip()
        if token:
            if not validate_phone_token(session, token):
                uid, err = _operator_uid(token)
                if err or not uid or str(session.get('operator_uid') or session.get('uid') or '') != uid:
                    return build_api_response(401, '校验失败')

        preview = build_preview_payload(session)
        # V2 补充归属人
        preview['target_uid'] = session.get('uid')
        preview['target_name'] = ''  # 可扩展
        return build_api_response(200, 'ok', preview)
    except Exception:
        logger.exception('读预览失败')
        return build_api_response(500, '读预览失败')


@router.post('/update')
async def import_update(request_data: dict = Body(...)):
    """H5 用户改完 planned_events 推回 session。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')

        planned_events = (request_data or {}).get('planned_events') or []
        discard_group = (request_data or {}).get('discard_group')
        full_list = list(planned_events)
        if discard_group and discard_group.get('file_keys'):
            discard_group['discard'] = True
            full_list.append(discard_group)
        result = set_planned_events(session_id, full_list)
        if not result.get('success'):
            return build_api_response(400, result.get('message'))
        return build_api_response(200, '已同步', {'count': len(full_list)})
    except Exception:
        logger.exception('同步预览失败')
        return build_api_response(500, '同步失败')


@router.post('/confirm')
async def import_confirm(request_data: dict = Body(...),
                         token: Optional[str] = Depends(oauth2_scheme)):
    """H5 用户点「确认并录入」→ session.status = confirmed（锁入口）。
    真正写入由 AI 侧调 /import/commit 完成。
    """
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        session_id = str((request_data or {}).get('session_id') or '').strip()
        session = get_session(session_id)
        if not session:
            return build_api_response(404, '导入会话不存在')
        if str(session.get('operator_uid') or session.get('uid') or '') != uid:
            return build_api_response(403, '无权操作此会话')

        result = confirm_session(session_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message'))
        return build_api_response(200, '已确认，AI 侧会自动开始录入')
    except Exception:
        logger.exception('确认失败')
        return build_api_response(500, '确认失败')


# ---------------------------------------------------------------------------
# 手机扫码上传（迁移到 V2）
# ---------------------------------------------------------------------------
@router.post('/phone_start')
async def import_phone_start(request_data: dict = Body(default={}),
                              token: Optional[str] = Depends(oauth2_scheme)):
    """桌面发起手机扫码上传（V3：二维码指向手机上传页，session.uid = 归属人）。"""
    try:
        uid, error = _operator_uid(token)
        if error:
            return error
        target_uid = str((request_data or {}).get('target_uid') or '').strip() or uid
        if target_uid != uid:
            if not can_manage_target_user(uid, target_uid):
                return build_api_response(403, '没有权限为该用户导入照片')

        document, phone_token, reused = create_or_reuse_session(uid, target_uid, source='phone')
        session_id = document['session_id']
        qr_url = build_phone_upload_url(session_id, phone_token)
        qr_image = None
        try:
            from modules.ai_plugin.service import build_qr_image
            qr_image = build_qr_image(qr_url)
        except Exception:
            pass

        data = {
            'session_id': session_id,
            'source': 'phone',
            'prefix': document.get('prefix'),
            'bucket': document.get('bucket'),
            'phone_token': phone_token,
            'upload_url': qr_url,
            'qr_image': qr_image,
            'target_uid': document.get('uid'),
            'target_name': document.get('target_name') or '',
            'operator_uid': document.get('operator_uid') or uid,
            'reused': reused,
            'expires_at_ts': document.get('expires_at_ts'),
        }
        return build_api_response(200, '手机上传会话已创建', data)
    except Exception:
        logger.exception('创建手机上传会话失败')
        return build_api_response(500, '创建会话失败')


@router.post('/phone_info')
async def import_phone_info(request_data: dict = Body(...)):
    """手机扫码后拉取会话信息。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效')
        data = build_session_payload(session)
        data['target_uid'] = session.get('uid')
        data['target_name'] = session.get('target_name') or ''
        data['source'] = session.get('source') or 'phone'
        data['server_time'] = format_time_text()
        return build_api_response(200, 'ok', data)
    except Exception:
        logger.exception('读取手机会话失败')
        return build_api_response(500, '读取失败')


@router.post('/phone_sign')
async def import_phone_sign(request_data: dict = Body(...)):
    """手机申请 OSS 临时桶直传签名。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效')

        prefix = str(session.get('prefix') or '')
        requested_key = str((request_data or {}).get('object_key') or '').strip()
        if requested_key and requested_key.startswith(prefix):
            object_key = requested_key
        else:
            import datetime as _dt
            import secrets as _secrets
            file_name = str((request_data or {}).get('file_name') or '').strip()
            ext = file_name.rsplit('.', 1)[-1].lower() if '.' in file_name else 'jpg'
            object_key = f"{prefix}{_dt.datetime.now().strftime('%Y%m%d%H%M%S')}_{_secrets.token_hex(4)}.{ext}"

        requested_size = int((request_data or {}).get('file_size') or 0)
        signature = build_upload_signature(
            object_key,
            int(__import__('time').time()) + 600,
            max_size=requested_size if requested_size > 0 else 10 * 1024 * 1024,
        )
        signature['object_key'] = object_key
        return build_api_response(200, 'ok', signature)
    except Exception:
        logger.exception('生成手机上传签名失败')
        return build_api_response(500, '签名失败')


@router.post('/phone_complete')
async def import_phone_complete(request_data: dict = Body(...)):
    """手机登记单张文件。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()
        session = get_session(session_id)
        if not validate_phone_token(session, phone_token):
            return build_api_response(401, '二维码已失效')
        result = register_file(session, request_data or {})
        if not result['success']:
            return build_api_response(400, result['message'])
        return build_api_response(200, result['message'], result.get('data'))
    except Exception:
        logger.exception('手机登记文件失败')
        return build_api_response(500, '登记失败')


@router.post('/phone_finish')
async def import_phone_finish(request_data: dict = Body(default={}),
                               token: Optional[str] = Depends(oauth2_scheme)):
    """标记手机上传完成。"""
    try:
        session_id = str((request_data or {}).get('session_id') or '').strip()
        phone_token = str((request_data or {}).get('token') or '').strip()

        uid, error = _operator_uid(token)
        if uid:
            session = get_session(session_id)
            if not session or str(session.get('operator_uid') or session.get('uid') or '') != uid:
                return build_api_response(404, '导入会话不存在')
            result = mark_completed(session_id, 'desktop')
        else:
            session = get_session(session_id)
            if not validate_phone_token(session, phone_token):
                return error or build_api_response(401, '二维码已失效')
            result = mark_completed(session_id, 'phone')

        if not result['success']:
            return build_api_response(400, result['message'])

        # 手机全部传完 → session prepared（H5 可预览）
        mark_session_prepared(session_id)
        return build_api_response(200, result['message'] + '，已进入预览阶段')
    except Exception:
        logger.exception('标记手机上传完成失败')
        return build_api_response(500, '标记完成失败')
