from fastapi import APIRouter, Request, Depends, File, UploadFile
from shared.response import build_api_response
from shared.auth_deps import require_valid_token
from modules.ai.service import process_ai_chat, process_speech_recognize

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
    
    result = process_ai_chat(uid, message, page_path, form_context, history)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '请求失败'))


@router.post('/speech_recognize')
async def api_speech_recognize(audio: UploadFile = File(...), token: dict = Depends(require_valid_token)):
    uid = str(token.get('uid', '')).strip()
    
    if not audio or not audio.filename:
        return build_api_response(400, '请上传音频文件')
    
    audio_content = await audio.read()
    
    if len(audio_content) == 0:
        return build_api_response(400, '音频文件为空')
    
    result = process_speech_recognize(uid, audio_content)
    if result.get('success'):
        return build_api_response(200, 'success', result.get('data'))
    return build_api_response(400, result.get('message', '语音识别失败'))