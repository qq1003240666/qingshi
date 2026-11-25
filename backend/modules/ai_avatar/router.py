"""AI 分身 FastAPI 路由注册。

路由前缀：/ai_avatar
"""
import json
import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
from fastapi import Body

import config
from shared.response import build_api_response
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed
from utils.mongodb_utils import db_operator

from .service import (
    list_avatar_target_candidates,
    create_avatar_draft,
    trigger_voice_clone,
    run_voice_clone_background_v2,
    get_voice_status,
    save_skill,
    update_skill,
    set_permission_and_activate,
    update_permission,
    delete_avatar,
    reclone_voice,
    reset_voice_data,
    list_my_avatars,
    get_avatar_detail,
    get_visible_avatars,
    chat_with_avatar,
    synthesize_avatar_tts_with_quota,
    stream_avatar_tts_with_quota,
    get_tts_usage,
    get_avatar_share_qrcode,
)

router = APIRouter(prefix='/ai_avatar', tags=['AI Avatar'])


def _require_write_token(token: dict):
    """写入类接口（创建/修改/删除）统一拦体验用户。"""
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    blocked = ensure_experience_user_action_allowed(token, 'write')
    if blocked:
        return blocked
    return None


@router.get('/target_candidates')
async def api_target_candidates(token: dict = Depends(require_valid_token)):
    """返回当前用户可创建分身的目标用户列表（本人+虚拟用户+被管理用户）。"""
    uid = str(token.get('uid', '')).strip()
    candidates = await run_in_threadpool(list_avatar_target_candidates, uid)
    return build_api_response(200, 'success', {'candidates': candidates, 'count': len(candidates)})


@router.post('/create')
async def api_create_draft(request: Request, token: dict = Depends(require_valid_token)):
    """初始化 AI 分身草稿，返回 avatar_id。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    target_uid = str(body.get('target_uid', '')).strip()
    avatar_name = str(body.get('avatar_name', '')).strip()
    if not target_uid:
        return build_api_response(400, '请指定目标用户')
    result = await run_in_threadpool(create_avatar_draft, uid, target_uid, avatar_name)
    if result.get('success'):
        return build_api_response(200, result.get('message', 'success'), result.get('data'))
    return build_api_response(400, result.get('message', '创建失败'))


@router.post('/clone_voice')
async def api_clone_voice(
    request: Request,
    background_tasks: BackgroundTasks,
    token: dict = Depends(require_valid_token),
):
    """触发声音复刻：立即返回 pending，后台任务真正执行。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    oss_url = str(body.get('oss_url', '')).strip()
    if not avatar_id or not oss_url:
        return build_api_response(400, '参数不完整')
    if not config.DASHSCOPE_WORKSPACE_ID:
        return build_api_response(500, '百炼 WorkspaceId 未配置，声音复刻暂不可用')

    result = await run_in_threadpool(trigger_voice_clone, uid, avatar_id, oss_url)
    if not result.get('success'):
        return build_api_response(400, result.get('message', '提交失败'))

    # 提交后台任务执行真正的声音复刻
    background_tasks.add_task(run_voice_clone_background_v2, avatar_id, oss_url)
    return build_api_response(200, result.get('message', '声音复刻已提交后台'), result.get('data'))


@router.get('/voice_status')
async def api_voice_status(avatar_id: str = '', token: dict = Depends(require_valid_token)):
    """查询声音复刻状态（前端点击"刷新"时调用）。"""
    uid = str(token.get('uid', '')).strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    result = await run_in_threadpool(get_voice_status, avatar_id, uid)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '查询失败'))


@router.post('/save_skill')
async def api_save_skill(request: Request, token: dict = Depends(require_valid_token)):
    """保存问卷答案并调用 DeepSeek 生成 skill 文本。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    answers = body.get('answers') or {}
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    if not isinstance(answers, dict) or not answers:
        return build_api_response(400, '请填写问卷答案')
    result = await run_in_threadpool(save_skill, uid, avatar_id, answers)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', 'skill 生成失败'))


@router.put('/update_skill')
async def api_update_skill(request: Request, token: dict = Depends(require_valid_token)):
    """手动修改 skill 文本。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    skill_text = str(body.get('skill_text', '')).strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    result = await run_in_threadpool(update_skill, uid, avatar_id, skill_text)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '保存失败'))


@router.post('/set_permission')
async def api_set_permission(request: Request, token: dict = Depends(require_valid_token)):
    """设置权限、命名并激活 AI 分身（创建完成）。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    avatar_name = str(body.get('avatar_name', '')).strip()
    avatar_icon = str(body.get('avatar_icon', '') or '').strip()
    visible_entries = body.get('visible_entries') or []
    stranger_access = bool(body.get('stranger_access', False))
    career_scope = str(body.get('career_scope', 'full') or 'full').strip()
    shared_id = str(body.get('shared_id', '') or '').strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    result = await run_in_threadpool(
        set_permission_and_activate,
        uid, avatar_id, avatar_name, avatar_icon,
        visible_entries, stranger_access, career_scope, shared_id,
    )
    if result.get('success'):
        return build_api_response(200, result.get('message', 'success'), result.get('data'))
    return build_api_response(400, result.get('message', '激活失败'))


@router.post('/get_share_qrcode')
async def api_get_avatar_share_qrcode(request_data: dict = Body(...), token: dict = Depends(require_valid_token)):
    """同时生成 AI 分身小程序码和 H5 二维码；仅所有人可见且已激活的分身可分享。"""
    if token.get('code') != 200:
        return build_api_response(token.get('code', 401), token.get('message', '登录已失效，请重新登录'))
    uid = str(token.get('uid', '')).strip()
    result = await run_in_threadpool(
        get_avatar_share_qrcode,
        uid,
        str(request_data.get('avatar_id', '')).strip(),
        str(request_data.get('client_platform', '') or 'mp-weixin').strip(),
        str(request_data.get('env_version', '') or 'release').strip(),
    )
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '二维码生成失败'))


@router.get('/list')
async def api_list_my_avatars(token: dict = Depends(require_valid_token)):
    """当前用户创建的所有分身（按 target_type 分组）。"""
    # token 无效/过期时直接返回 401/403，让前端触发自动刷新 token，而不是被 service 当成"参数不完整"
    if token.get('code') != 200:
        return build_api_response(token.get('code', 401), token.get('message', '登录已失效，请重新登录'))
    uid = str(token.get('uid', '')).strip()
    result = await run_in_threadpool(list_my_avatars, uid)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '查询失败'))


@router.get('/detail')
async def api_avatar_detail(avatar_id: str = '', token: dict = Depends(require_valid_token)):
    """分身详情（管理页用，含 skill_text、permission、voice 等）。"""
    uid = str(token.get('uid', '')).strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    result = await run_in_threadpool(get_avatar_detail, avatar_id, uid)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '查询失败'))


@router.post('/reset_voice')
async def api_reset_voice(request: Request, token: dict = Depends(require_valid_token)):
    """清理旧声音数据（百炼音色 + OSS 文件），为重新录制做准备。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    if not avatar_id:
        return build_api_response(400, '参数不完整')
    result = await run_in_threadpool(reset_voice_data, uid, avatar_id)
    if result.get('success'):
        return build_api_response(200, result.get('message', 'success'), result.get('data'))
    return build_api_response(400, result.get('message', '重置失败'))


@router.post('/reclone_voice')
async def api_reclone_voice(
    request: Request,
    background_tasks: BackgroundTasks,
    token: dict = Depends(require_valid_token),
):
    """重新上传音频触发复刻。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    oss_url = str(body.get('oss_url', '')).strip()
    if not avatar_id or not oss_url:
        return build_api_response(400, '参数不完整')
    if not config.DASHSCOPE_WORKSPACE_ID:
        return build_api_response(500, '百炼 WorkspaceId 未配置')
    result = await run_in_threadpool(reclone_voice, uid, avatar_id, oss_url)
    if not result.get('success'):
        return build_api_response(400, result.get('message', '提交失败'))
    # 若走的是"删旧创建新"分支，需要把克隆任务放后台
    status = (result.get('data') or {}).get('voice_status', '')
    if status != 'success':
        background_tasks.add_task(run_voice_clone_background_v2, avatar_id, oss_url)
    return build_api_response(200, result.get('message', 'success'), result.get('data'))


@router.put('/update_permission')
async def api_update_permission(request: Request, token: dict = Depends(require_valid_token)):
    """更新分身可见入口/陌生人开关/生涯范围/名字/图标等。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    patch = {
        k: body[k] for k in (
            'visible_entries', 'stranger_access', 'career_scope',
            'shared_id', 'avatar_name', 'avatar_icon',
            'permission', 'status', 'greeting',
            'designated_uids',
            'entries_career', 'entries_family', 'entries_org',
            'entries_org_scope', 'entries_org_ids',
        ) if k in body
    }
    if not patch:
        return build_api_response(400, '未提供可更新字段')
    result = await run_in_threadpool(update_permission, uid, avatar_id, patch)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '更新失败'))


@router.delete('/delete')
async def api_delete(request: Request, token: dict = Depends(require_valid_token)):
    """删除 AI 分身（同时清理百炼复刻音色）。"""
    blocked = _require_write_token(token)
    if blocked:
        return blocked
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    if not avatar_id:
        return build_api_response(400, '缺少 avatar_id')
    result = await run_in_threadpool(delete_avatar, uid, avatar_id)
    if result.get('success'):
        return build_api_response(200, result.get('message', 'success'))
    return build_api_response(400, result.get('message', '删除失败'))


# ------------------------------------------------------------------
# 入口可见分身查询 & 对话 & TTS
# ------------------------------------------------------------------
@router.get('/visible')
async def api_visible(target_uid: str = '', entry: str = '', org_id: str = '', token: dict = Depends(require_valid_token)):
    """查询某 target_uid 下可见的已激活分身列表。"""
    uid = str(token.get('uid', '')).strip()
    if not target_uid:
        return build_api_response(400, '缺少 target_uid')
    result = await run_in_threadpool(get_visible_avatars, target_uid, uid, entry, org_id)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '查询失败'))


@router.post('/chat')
async def api_chat(request: Request, token: dict = Depends(require_valid_token)):
    """与 AI 分身对话。"""
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    message = str(body.get('message', '')).strip()
    history = body.get('history')
    if not avatar_id or not message:
        return build_api_response(400, '参数不完整')
    result = await run_in_threadpool(chat_with_avatar, uid, avatar_id, message, history)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '对话失败'))


@router.post('/tts')
async def api_tts(request: Request, token: dict = Depends(require_valid_token)):
    """使用 AI 分身高仿音色合成语音（校验用量）。"""
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    avatar_id = str(body.get('avatar_id', '')).strip()
    text = str(body.get('text', '')).strip()
    if not avatar_id or not text:
        return build_api_response(400, '参数不完整')
    if body.get('stream'):
        segment_indexes = body.get('segment_indexes')
        if segment_indexes is not None and not isinstance(segment_indexes, list):
            return build_api_response(400, 'segment_indexes 必须是数组')

        def generate_ndjson():
            for event in stream_avatar_tts_with_quota(uid, avatar_id, text, segment_indexes):
                yield json.dumps(event, ensure_ascii=False) + '\n'

        return StreamingResponse(
            generate_ndjson(),
            media_type='application/x-ndjson',
            headers={'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no'},
        )

    result = await run_in_threadpool(synthesize_avatar_tts_with_quota, uid, avatar_id, text)
    code = int(result.get('code', 200) or 200)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(code if code != 200 else 400, result.get('message', '语音合成失败'), result.get('data'))


@router.get('/tts_usage')
async def api_tts_usage(token: dict = Depends(require_valid_token)):
    """TTS 用量查询（青灵助手与分身共用）。"""
    uid = str(token.get('uid', '')).strip()
    usage = await run_in_threadpool(get_tts_usage, uid)
    return build_api_response(200, 'success', usage)
