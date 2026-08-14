from fastapi import APIRouter, Request, Depends
from fastapi.concurrency import run_in_threadpool
from shared.response import build_api_response
from shared.auth_deps import require_valid_token
from modules.ai.service import build_realtime_asr_auth, process_ai_chat, process_career_analysis, find_managed_users, process_polish, match_user_by_ai

router = APIRouter(prefix='/ai', tags=['AI'])


@router.post('/chat')
async def api_ai_chat(request: Request, token: dict = Depends(require_valid_token)):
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
    
    result = await run_in_threadpool(process_ai_chat, uid, message, page_path, form_context, history)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '请求失败'))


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


@router.post('/find_users')
async def api_find_users(request: Request, token: dict = Depends(require_valid_token)):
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
