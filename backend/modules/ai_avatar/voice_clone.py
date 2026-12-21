"""百炼声音复刻（voice-enrollment）调用封装。

参考文档：
- https://help.aliyun.com/zh/model-studio/voice-clone-python-sdk
- https://help.aliyun.com/zh/model-studio/voice-clone-design-http-api

说明：百炼 voice-enrollment HTTP 接口同步返回 voice_id，没有回调。
后端通过 FastAPI BackgroundTasks 将复刻任务放到后台执行，前端手动刷新查状态。
"""
from typing import Any, Dict, Optional, Tuple
import uuid
import requests

from utils.logging_utils import get_logger
from config import (
    DASHSCOPE_API_KEY,
    DASHSCOPE_VOICE_ENROLLMENT_URL,
    DASHSCOPE_VOICE_CLONE_MODEL,
    DASHSCOPE_AVATAR_VOICE_PREFIX,
    DASHSCOPE_AVATAR_VOICE_LANG,
    DASHSCOPE_AVATAR_VOICE_MAX_LEN,
    DASHSCOPE_WORKSPACE_ID,
)

logger = get_logger('AI_AVATAR_VOICE_CLONE')


def _safe_prefix() -> str:
    """生成安全的 voice 前缀（限 10 字符内英数字）。"""
    base = DASHSCOPE_AVATAR_VOICE_PREFIX or 'qsvatar'
    suffix = uuid.uuid4().hex[:3]  # 3 字符 hex 足以防冲突
    return f'{base}{suffix}'[:10]


def clone_voice(oss_url: str) -> Tuple[Optional[str], str]:
    """调用百炼 voice-enrollment 创建复刻音色。

    :param oss_url: 样本音频 OSS 公网可访问 URL（HTTP/HTTPS）
    :return: (voice_id, request_id)，失败返回 (None, '')，错误信息抛异常
    """
    if not DASHSCOPE_VOICE_ENROLLMENT_URL or not DASHSCOPE_WORKSPACE_ID:
        raise RuntimeError(
            '百炼声音复刻未配置 DASHSCOPE_WORKSPACE_ID，无法创建复刻音色。'
            '请在 backend/.env 中配置 DASHSCOPE_WORKSPACE_ID 后重试。'
        )
    if not DASHSCOPE_API_KEY:
        raise RuntimeError('百炼 API Key 未配置，无法创建复刻音色。')
    if not oss_url:
        raise ValueError('音频 URL 为空')

    prefix = _safe_prefix()
    payload = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'create_voice',
            'target_model': 'cosyvoice-v3.5-flash',
            'prefix': prefix,
            'url': oss_url,
            'language_hints': list(DASHSCOPE_AVATAR_VOICE_LANG or ['zh']),
            'max_prompt_audio_length': float(DASHSCOPE_AVATAR_VOICE_MAX_LEN or 10.0),
        }
    }

    start_ts = __import__('time').time()
    logger.info(
        '[VoiceClone] 开始创建复刻音色 | prefix=%s | url_len=%s | target_model=cosyvoice-v3.5-flash',
        prefix, len(oss_url),
    )

    try:
        resp = requests.post(
            DASHSCOPE_VOICE_ENROLLMENT_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
                'X-DashScope-WorkSpace': DASHSCOPE_WORKSPACE_ID,
            },
            json=payload,
            timeout=90,
        )
    except requests.exceptions.Timeout:
        raise RuntimeError('百炼声音复刻接口调用超时（90s）')
    except requests.exceptions.ConnectionError:
        raise RuntimeError('百炼声音复刻接口连接失败')

    cost_ms = int((__import__('time').time() - start_ts) * 1000)

    if resp.status_code != 200:
        msg = f'百炼返回 {resp.status_code}: {resp.text[:500]}'
        logger.error('[VoiceClone] 创建失败 | %s | cost=%sms', msg, cost_ms)
        raise RuntimeError(msg)

    try:
        data = resp.json()
    except Exception:
        logger.error('[VoiceClone] 响应解析失败 | body_len=%s', len(resp.text or ''))
        raise RuntimeError('百炼返回无法解析为 JSON')

    output = data.get('output') or {}
    voice_id = output.get('voice_id') or data.get('voice_id')
    request_id = str(data.get('request_id', '') or '').strip()

    if not voice_id:
        logger.error('[VoiceClone] 响应缺少 voice_id | data=%s', str(data)[:800])
        raise RuntimeError('百炼返回数据中无 voice_id 字段')

    logger.info(
        '[VoiceClone] 创建成功 | voice_id=%s | req_id=%s | cost=%sms',
        voice_id, request_id, cost_ms,
    )
    return voice_id, request_id


def update_voice(voice_id: str, oss_url: str) -> str:
    """更新复刻音色（重新上传样本）。返回 request_id。"""
    if not DASHSCOPE_VOICE_ENROLLMENT_URL or not DASHSCOPE_WORKSPACE_ID:
        raise RuntimeError('百炼 WorkspaceId 未配置')
    if not DASHSCOPE_API_KEY:
        raise RuntimeError('百炼 API Key 未配置')
    if not voice_id or not oss_url:
        raise ValueError('参数不完整')

    payload = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'update_voice',
            'voice_id': voice_id,
            'url': oss_url,
            'language_hints': list(DASHSCOPE_AVATAR_VOICE_LANG or ['zh']),
            'max_prompt_audio_length': float(DASHSCOPE_AVATAR_VOICE_MAX_LEN or 10.0),
        }
    }

    logger.info('[VoiceClone] 开始更新音色 | voice_id=%s | url_len=%s', voice_id, len(oss_url))
    try:
        resp = requests.post(
            DASHSCOPE_VOICE_ENROLLMENT_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
                'X-DashScope-WorkSpace': DASHSCOPE_WORKSPACE_ID,
            },
            json=payload,
            timeout=90,
        )
    except requests.exceptions.Timeout:
        raise RuntimeError('百炼声音复刻接口调用超时（90s）')
    except requests.exceptions.ConnectionError:
        raise RuntimeError('百炼声音复刻接口连接失败')

    if resp.status_code != 200:
        raise RuntimeError(f'更新音色失败: {resp.status_code} {resp.text[:500]}')
    data = resp.json()
    request_id = str(data.get('request_id', '') or '').strip()
    logger.info('[VoiceClone] 更新成功 | voice_id=%s | req_id=%s', voice_id, request_id)
    return request_id


def delete_voice(voice_id: str) -> None:
    """删除复刻音色。删除失败仅记录日志，不抛异常。"""
    if not DASHSCOPE_VOICE_ENROLLMENT_URL or not DASHSCOPE_WORKSPACE_ID:
        return
    if not DASHSCOPE_API_KEY:
        return
    if not voice_id:
        return

    payload = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'delete_voice',
            'voice_id': voice_id,
        }
    }

    logger.info('[VoiceClone] 删除音色 | voice_id=%s', voice_id)
    try:
        resp = requests.post(
            DASHSCOPE_VOICE_ENROLLMENT_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
                'X-DashScope-WorkSpace': DASHSCOPE_WORKSPACE_ID,
            },
            json=payload,
            timeout=30,
        )
        if resp.status_code != 200:
            logger.error(
                '[VoiceClone] 删除音色失败 | voice_id=%s | status=%s | body=%s',
                voice_id, resp.status_code, resp.text[:300]
            )
        else:
            logger.info('[VoiceClone] 删除音色成功 | voice_id=%s', voice_id)
    except Exception as e:
        logger.exception('[VoiceClone] 删除音色异常 | voice_id=%s | err=%s', voice_id, e)


def query_voice(voice_id: str) -> Optional[dict]:
    """查询音色详情（返回百炼原始 dict，失败返回 None）。"""
    if not DASHSCOPE_VOICE_ENROLLMENT_URL or not DASHSCOPE_WORKSPACE_ID:
        return None
    if not DASHSCOPE_API_KEY:
        return None
    if not voice_id:
        return None

    payload = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'query_voice',
            'voice_id': voice_id,
        }
    }
    try:
        resp = requests.post(
            DASHSCOPE_VOICE_ENROLLMENT_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
                'X-DashScope-WorkSpace': DASHSCOPE_WORKSPACE_ID,
            },
            json=payload,
            timeout=30,
        )
        if resp.status_code == 200:
            return resp.json()
        logger.error(
            '[VoiceClone] 查询音色失败 | voice_id=%s | status=%s | body=%s',
            voice_id, resp.status_code, resp.text[:300]
        )
        return None
    except Exception as e:
        logger.exception('[VoiceClone] 查询音色异常 | voice_id=%s | err=%s', voice_id, e)


def list_voices(prefix: str = '') -> Optional[list]:
    """查询音色列表（返回百炼原始 dict 中的 voice_list，失败返回 None）。"""
    if not DASHSCOPE_VOICE_ENROLLMENT_URL or not DASHSCOPE_WORKSPACE_ID:
        return None
    if not DASHSCOPE_API_KEY:
        return None

    payload: Dict[str, Any] = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'list_voice',
            'page_size': 50,
            'page_index': 0,
        }
    }
    prefix = str(prefix or '').strip()
    if prefix:
        payload['input']['prefix'] = prefix

    try:
        resp = requests.post(
            DASHSCOPE_VOICE_ENROLLMENT_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
                'X-DashScope-WorkSpace': DASHSCOPE_WORKSPACE_ID,
            },
            json=payload,
            timeout=30,
        )
        if resp.status_code == 200:
            data = resp.json()
            voice_list = (data.get('output') or {}).get('voice_list') or []
            logger.info(
                '[VoiceClone] 列举音色成功 | prefix=%s | count=%s',
                prefix or '(all)', len(voice_list),
            )
            return voice_list
        logger.error(
            '[VoiceClone] 列举音色失败 | status=%s | body=%s',
            resp.status_code, resp.text[:300]
        )
        return None
    except Exception as e:
        logger.exception('[VoiceClone] 列举音色异常 | err=%s', e)
        return None
