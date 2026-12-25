import datetime as _dt
import json

from fastapi import APIRouter, Request, Depends
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool

import config
from shared.response import build_api_response
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed
from shared.tts_synthesis import iter_tts_events, resolve_tts_segments, _TTS_STREAM_FIRST_MAX_CHARS
from utils.mongodb_utils import db_operator
from modules.ai.service import build_realtime_asr_auth, process_ai_chat, process_career_analysis, find_managed_users, process_polish, match_user_by_ai, find_user_by_appellation, build_execute_success_content, process_family_question, synthesize_tts, check_interview_utterance
from modules.ai.tools import execute_write_tool, WRITE_TOOLS

router = APIRouter(prefix='/ai', tags=['AI'])


@router.post('/chat')
async def api_ai_chat(request: Request, token: dict = Depends(require_valid_token)):
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    
    message = str(body.get('message', '')).strip()
    if not message:
        return build_api_response(400, '请输入消息内容')
    
    page_path = str(body.get('pagePath', '')).strip()
    form_context = body.get('formContext')
    history = body.get('history')
    page_context = body.get('pageContext')
    interview_mode = bool(body.get('interview') or False)
    target_uid = str(body.get('target_uid') or '').strip()
    draft = body.get('draft') if isinstance(body.get('draft'), dict) else None
    
    result = await run_in_threadpool(process_ai_chat, uid, message, page_path, form_context, history, page_context, interview_mode, target_uid, draft)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '请求失败'))


@router.post('/execute')
async def api_ai_execute(request: Request, token: dict = Depends(require_valid_token)):
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    blocked_response = ensure_experience_user_action_allowed(token)
    if blocked_response:
        return blocked_response
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')

    tool_name = str(body.get('toolName', '')).strip()
    arguments = body.get('toolArguments') or body.get('arguments') or {}
    if not tool_name or tool_name not in WRITE_TOOLS:
        return build_api_response(400, '不支持的操作')

    result = await run_in_threadpool(execute_write_tool, tool_name, arguments, uid)
    if not result.get('success'):
        return build_api_response(400, result.get('message', '操作失败'))

    content = build_execute_success_content(tool_name, result.get('data', {}))
    return build_api_response(200, 'success', {
        'content': content,
        'action': None,
        'tool_result': {'tool_name': tool_name, 'data': result.get('data', {})},
    })


@router.post('/career_analysis')
async def api_career_analysis(request: Request, token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')

    message = str(body.get('message', '')).strip()
    event_list = body.get('eventList') or body.get('event_list') or []
    if not isinstance(event_list, list):
        event_list = []

    analysis_scope = str(body.get('analysisScope', '')).strip()
    start_year = str(body.get('startYear', '')).strip()
    end_year = str(body.get('endYear', '')).strip()
    event_tag = str(body.get('eventTag', '')).strip()
    target_date = str(body.get('targetDate', '')).strip()

    if not event_list:
        return build_api_response(400, '没有可分析的生涯数据')

    result = await run_in_threadpool(
        process_career_analysis,
        uid,
        message,
        event_list,
        analysis_scope,
        start_year,
        end_year,
        event_tag,
        target_date,
    )
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '请求失败'))


@router.post('/asr_auth')
async def api_asr_auth(token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    result = await run_in_threadpool(build_realtime_asr_auth, uid)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(500, result.get('message', '语音识别鉴权失败'))


@router.post('/interview/utterance_check')
async def api_interview_utterance_check(request: Request, token: dict = Depends(require_valid_token)):
    """访谈模式：判断用户这一段口述是否已经说完。

    前端每段识别结果都会调用一次，因此这里必须快且稳：
    超时、异常、未配置 Key 时统一返回 incomplete，由前端继续监听并拼接后续内容。
    """
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')

    text = str(body.get('text', '')).strip()
    if not text:
        return build_api_response(400, '缺少口述内容')

    segment_count = body.get('segment_count') or 1
    elapsed_ms = body.get('elapsed_ms') or 0
    recent = body.get('recent') if isinstance(body.get('recent'), list) else None

    try:
        segment_count = max(int(segment_count), 1)
    except (TypeError, ValueError):
        segment_count = 1
    try:
        elapsed_ms = max(int(elapsed_ms), 0)
    except (TypeError, ValueError):
        elapsed_ms = 0

    result = await run_in_threadpool(check_interview_utterance, text, segment_count, elapsed_ms, recent)
    return build_api_response(200, 'success', result.get('data') or {})


@router.post('/find_users')
async def api_find_users(request: Request, token: dict = Depends(require_valid_token)):
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    search_name = str(body.get('searchName', '')).strip()
    result = await run_in_threadpool(find_managed_users, uid, search_name)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '查找用户失败'))


@router.post('/polish')
async def api_polish(request: Request, token: dict = Depends(require_valid_token)):
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    message = str(body.get('message', '')).strip()
    if not message:
        return build_api_response(400, '请输入润色指令')
    form_context = body.get('formContext')
    result = await run_in_threadpool(process_polish, message, form_context)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '润色失败'))


@router.post('/match_user')
async def api_match_user(request: Request, token: dict = Depends(require_valid_token)):
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    search_name = str(body.get('searchName', '')).strip()
    if not search_name:
        return build_api_response(400, '请输入要查找的用户名字')
    users = body.get('users', [])
    if not users or not isinstance(users, list):
        return build_api_response(400, '用户列表为空')
    result = await run_in_threadpool(match_user_by_ai, search_name, users)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '匹配失败'))


@router.post('/find_user_by_appellation')
async def api_find_user_by_appellation(request: Request, token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    appellation = str(body.get('appellation', '')).strip()
    if not appellation:
        return build_api_response(400, '请输入要查找的称谓')
    result = await run_in_threadpool(find_user_by_appellation, uid, appellation)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '称谓找人失败'))


@router.post('/get_user_career_access')
async def api_get_user_career_access(request: Request, token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    target_uid = str(body.get('target_uid', '')).strip()
    if not target_uid:
        return build_api_response(400, '缺少目标用户')
    from modules.career.service import resolve_user_career_access
    access = await run_in_threadpool(resolve_user_career_access, uid, target_uid)
    return build_api_response(200, 'success', {
        'mode': str(access.get('mode', 'denied') or 'denied'),
        'share_id': str(access.get('share_id', '') or ''),
        'message': str(access.get('message', '') or ''),
    })


@router.post('/family_question')
async def api_family_question(request: Request, token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    target_uid = str(body.get('target_uid', '')).strip()
    if not target_uid:
        return build_api_response(400, '缺少目标用户')
    question = str(body.get('question', '')).strip()
    nickname = str(body.get('nickname', '')).strip()
    result = await run_in_threadpool(process_family_question, uid, target_uid, question, nickname)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '家庭关系查询失败'))


@router.post('/tts')
async def api_ai_tts(request: Request, token: dict = Depends(require_valid_token)):
    """
    把一段文本转换为语音（基于阿里云百炼 cosyvoice-v3-flash + 龙呼呼音色）。
    返回分段 WAV 音频的 base64，前端按顺序拼接播放。

    请求体: { "text": "待合成文本" }
    响应体: {
      "code": 200,
      "message": "success",
      "data": {
         "segments": [ { "index": 0, "text": str, "audio": "base64 wav", "size_bytes": int } ],
         "total_chars": int,
         "total_segments": int,
         "voice": str,
         "model": str,
         "usage": { "chars_used": int, "limit": int, "remaining": int, "month": str }
      }
    }

    限额：每用户每月 TTS_MONTHLY_CHAR_LIMIT 字（默认 5000）；
    重置机制：接口内「月份不一致则懒重置」，无 worker 定时重置任务。
    体验用户（未登录）使用固定 EXPERIENCE_USER_UID，因此所有游客共享同一额度，无需特殊适配。
    超限返回 500，error_code='tts_quota_exhausted'，data 中附带本月用量与剩余字数。
    """
    if token.get('code') != 200:
        return build_api_response(401, token.get('message', '登录已失效，请重新登录'))
    uid = str(token.get('uid', '') or '').strip()
    try:
        body = await request.json()
    except Exception:
        return build_api_response(400, '请求格式错误')
    text = str(body.get('text', '') or '').strip()
    if not text:
        return build_api_response(400, '请输入要合成的文本')

    # 总长度保护，避免滥用（超过 3000 字截断，前面会被分句处理）
    if len(text) > 3000:
        text = text[:3000]

    stream = bool(body.get('stream'))
    segment_indexes = body.get('segment_indexes')
    if segment_indexes is not None and not isinstance(segment_indexes, list):
        return build_api_response(400, 'segment_indexes 必须是数组')
    first_max = _TTS_STREAM_FIRST_MAX_CHARS if stream else None
    sentences, selected_indexes = resolve_tts_segments(text, segment_indexes, first_max_chars=first_max) if stream else ([], [])
    if stream and not selected_indexes:
        return build_api_response(400, '没有可合成的分段')

    # ---- 限额检查：流式重试只计算本次缺失分段，避免重复扣完整文本 ----
    current_month = _dt.datetime.now().strftime('%Y-%m')
    usage_doc = db_operator.find_one(config.TTS_USAGE_COLLECTION, {'uid': uid}) or {}
    usage_data = usage_doc.get('data') or {}
    chars_used = int(usage_data.get('chars_used', 0) or 0)
    record_month = str(usage_data.get('month', '') or '')

    # 月份不一致：执行懒重置（这是 TTS 用量唯一的重置机制，worker 无月初重置任务）
    if record_month and record_month != current_month:
        chars_used = 0

    request_chars = sum(len(sentences[i]) for i in selected_indexes) if stream else len(text)
    limit = config.TTS_MONTHLY_CHAR_LIMIT
    if chars_used + request_chars > limit:
        remaining = max(0, limit - chars_used)
        return build_api_response(
            500,
            '语音合成额度用尽',
            {
                'error_code': 'tts_quota_exhausted',
                'chars_used': chars_used,
                'limit': limit,
                'remaining': remaining,
                'month': current_month,
            },
        )

    if stream:
        def generate_ndjson():
            completed_chars = 0
            for event in iter_tts_events(text, segment_indexes=segment_indexes, first_max_chars=_TTS_STREAM_FIRST_MAX_CHARS):
                if event.get('type') == 'segment':
                    # 每段成功后立即记账；后续段失败或客户端断开不会误扣失败文本。
                    completed_chars += len(str(event.get('text', '') or ''))
                    try:
                        db_operator.update_one(
                            config.TTS_USAGE_COLLECTION,
                            {'uid': uid},
                            {
                                'uid': uid,
                                'month': current_month,
                                'chars_used': chars_used + completed_chars,
                                'updated_at': _dt.datetime.now(),
                            },
                            upsert=True,
                        )
                    except Exception:
                        pass
                elif event.get('type') == 'done':
                    new_usage = chars_used + completed_chars
                    event['usage'] = {
                        'chars_used': new_usage,
                        'limit': limit,
                        'remaining': max(0, limit - new_usage),
                        'month': current_month,
                    }
                yield json.dumps(event, ensure_ascii=False) + '\n'

        return StreamingResponse(
            generate_ndjson(),
            media_type='application/x-ndjson',
            headers={'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no'},
        )

    # ---- 非流式合成（保留给旧客户端）----
    result = await run_in_threadpool(synthesize_tts, text)
    if not result.get('success'):
        return build_api_response(500, result.get('message', '语音合成失败'))

    # ---- 记录用量（按实际合成字数累加）----
    data = result.get('data') or {}
    actual_chars = int(data.get('total_chars', 0) or 0)
    new_chars_used = chars_used + actual_chars
    try:
        db_operator.update_one(
            config.TTS_USAGE_COLLECTION,
            {'uid': uid},
            {
                'uid': uid,
                'month': current_month,
                'chars_used': new_chars_used,
                'updated_at': _dt.datetime.now(),
            },
            upsert=True,
        )
    except Exception:
        # 用量记录写库失败不影响语音合成结果返回
        pass

    data['usage'] = {
        'chars_used': new_chars_used,
        'limit': limit,
        'remaining': max(0, limit - new_chars_used),
        'month': current_month,
    }
    return build_api_response(200, 'success', data)
