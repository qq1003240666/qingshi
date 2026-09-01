"""AI 分身语音合成（使用 cosyvoice-v3.5-flash + 复刻音色 voice_id）。

参考文档：
- https://help.aliyun.com/zh/model-studio/cosyvoice-tts-python-sdk

说明：
- 复刻时 target_model=cosyvoice-v3.5-flash 必须与 TTS 时 model=cosyvoice-v3.5-flash 一致，否则合成失败。
- 文本清洗与断句复用 ai/service.py 的标准逻辑，保持行为一致。
- Workspace 专属域名用于提升稳定性和性能。
"""
from typing import Any, Dict, List, Optional
import base64
import re
import requests
import time

from utils.logging_utils import get_logger
from config import (
    DASHSCOPE_API_KEY,
    DASHSCOPE_AVATAR_TTS_MODEL,
    DASHSCOPE_AVATAR_TTS_URL,
)

logger = get_logger('AI_AVATAR_TTS')

# 单句最大字数与 ai/service.py 保持一致
_TTS_SINGLE_MAX_CHARS = 200
_TTS_SOFT_MAX_CHARS = 180


def _clean_for_tts(text: str) -> str:
    """清洗 TTS 文本（去除 markdown/emoji/特殊符号），与青灵助手保持一致。"""
    if not text:
        return ''
    s = str(text)
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', s)
    s = re.sub(r'```[\s\S]*?```', ' ', s)
    s = re.sub(r'`+', '', s)
    s = re.sub(r'^\s{0,3}#{1,6}\s*', '', s, flags=re.M)
    s = re.sub(r'(\*{1,3}|_{1,3}|~~)', '', s)
    s = re.sub(r'^\s*([-*+•·▪])\s*', '，', s, flags=re.M)
    s = re.sub(r'^\s*\d+[\.、\)）]\s*', '，', s, flags=re.M)
    s = re.sub(r'\n{2,}', '。', s)
    s = re.sub(r'\n', '，', s)
    s = s.replace('|', '，').replace('---', '').replace('___', '').replace('***', '')
    s = re.sub(
        '['
        '\U0001F300-\U0001FAFF'
        '\u2600-\u27BF'
        '\u2B00-\u2BFF'
        '\u25A0-\u25FF'
        '\u2190-\u21FF'
        '\u2300-\u23FF'
        '\uFE00-\uFE0F'
        ']',
        '', s, flags=re.UNICODE
    )
    s = re.sub(r'【[^】]{0,10}】', '，', s)
    s = re.sub(r'\[[^\]]{0,10}\]', '，', s)
    s = re.sub(r'[，,\s]{2,}', '，', s)
    s = re.sub(r'[。.\s]{2,}', '。', s)
    s = re.sub(r'([，。]){2,}', lambda m: m.group(0)[-1], s)
    s = s.strip(' 　\t\r\n,，.。;；:：!！?？、')
    if s and s[-1] not in ('。', '！', '？', '；', '!', '?', ';'):
        s += '。'
    return s


def split_sentences(text: str) -> List[str]:
    """将文本按句末标点切分为短句，保证每段不超过 180 字。"""
    cleaned = _clean_for_tts(text)
    if not cleaned:
        return []
    raw_parts = re.split(r'(?<=[。！？；.!?;])', cleaned)
    parts: List[str] = []
    for part in raw_parts:
        p = part.strip()
        if p:
            parts.append(p)
    final: List[str] = []
    for part in parts:
        if len(part) <= _TTS_SOFT_MAX_CHARS:
            final.append(part)
            continue
        sub_parts = re.split(r'(?<=[，,、:：])', part)
        buf = ''
        for sp in sub_parts:
            sp = sp.strip()
            if not sp:
                continue
            if len(buf) + len(sp) <= _TTS_SOFT_MAX_CHARS:
                buf += sp
            else:
                if buf:
                    final.append(buf)
                buf = sp
        if buf:
            final.append(buf)
    merged: List[str] = []
    for sentence in final:
        if merged and len(merged[-1]) + len(sentence) <= _TTS_SOFT_MAX_CHARS:
            merged[-1] = merged[-1] + sentence
        else:
            merged.append(sentence)
    return merged


def _call_dashscope_avatar_tts_single(text: str, voice_id: str) -> tuple:
    """用复刻音色合成单句音频。

    Returns:
        (audio_bytes, error_info)
        - 成功: (bytes, None)
        - 失败: (None, error_dict) 其中 error_dict 包含 code/message/expired 字段
    """
    if not DASHSCOPE_API_KEY:
        logger.warning('[AvatarTTS] DASHSCOPE_API_KEY 未配置，跳过合成')
        return None, {'code': 'no_api_key', 'message': 'DASHSCOPE_API_KEY 未配置', 'expired': False}
    text = (text or '').strip()
    if not text or not voice_id:
        return None, {'code': 'empty_params', 'message': '文本或 voice_id 为空', 'expired': False}

    payload = {
        'model': DASHSCOPE_AVATAR_TTS_MODEL,
        'input': {
            'text': text,
            'voice': voice_id,
            'format': 'wav',
            'sample_rate': 22050,
        }
    }

    start_ts = time.time()
    try:
        resp = requests.post(
            DASHSCOPE_AVATAR_TTS_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=30,
        )
        if resp.status_code != 200:
            resp_text = (resp.text or '')[:800]
            logger.error(
                '[AvatarTTS] 百炼接口返回 %s | voice_id=%s | body=%s',
                resp.status_code, voice_id, resp_text
            )
            expired = _is_voice_expired_error(resp_text)
            return None, {
                'code': str(resp.status_code),
                'message': f'百炼返回 {resp.status_code}: {resp_text[:200]}',
                'expired': expired,
            }

        data = resp.json()
        output = data.get('output') or {}
        audio_obj = output.get('audio') or {}

        # 检查响应中是否有错误（如 voice_id 过期/无效）
        error = output.get('error') or data.get('error') or {}
        if error:
            err_msg = str(error.get('message', '') or error.get('code', '未知错误'))
            expired = _is_voice_expired_error(err_msg)
            logger.error('[AvatarTTS] 百炼返回错误 | voice_id=%s | error=%s', voice_id, err_msg[:300])
            return None, {'code': 'api_error', 'message': err_msg, 'expired': expired}

        audio_b64 = audio_obj.get('data') or ''
        if audio_b64:
            audio_bytes = base64.b64decode(audio_b64)
            cost_ms = int((time.time() - start_ts) * 1000)
            logger.info(
                '[AvatarTTS] 单句合成完成(base64) | voice_id=%s | chars=%s | bytes=%s | cost=%sms',
                voice_id, len(text), len(audio_bytes), cost_ms,
            )
            return (audio_bytes, None) if len(audio_bytes) > 0 else (None, {'code': 'empty_audio', 'message': '音频数据为空', 'expired': False})

        audio_url = audio_obj.get('url') or output.get('audio_url') or ''
        if audio_url:
            r2 = requests.get(audio_url, timeout=30)
            if r2.status_code == 200:
                cost_ms = int((time.time() - start_ts) * 1000)
                logger.info(
                    '[AvatarTTS] 单句合成完成(url) | voice_id=%s | chars=%s | bytes=%s | cost=%sms',
                    voice_id, len(text), len(r2.content), cost_ms,
                )
                return (r2.content, None) if len(r2.content) > 0 else (None, {'code': 'empty_audio', 'message': '音频数据为空', 'expired': False})
            logger.error('[AvatarTTS] 二次下载音频失败 %s', r2.status_code)
            return None, {'code': str(r2.status_code), 'message': f'音频下载失败 HTTP {r2.status_code}', 'expired': False}

        logger.error('[AvatarTTS] 百炼返回 JSON 但无 audio.data/audio.url | data=%s', str(data)[:500])
        return None, {'code': 'no_audio', 'message': '百炼返回无音频数据', 'expired': False}
    except requests.exceptions.Timeout:
        logger.error('[AvatarTTS] 百炼接口调用超时（30s）| voice_id=%s', voice_id)
        return None, {'code': 'timeout', 'message': '百炼接口超时', 'expired': False}
    except requests.exceptions.ConnectionError:
        logger.error('[AvatarTTS] 百炼接口连接失败 | voice_id=%s', voice_id)
        return None, {'code': 'connection_error', 'message': '百炼接口连接失败', 'expired': False}
    except Exception as e:
        logger.exception('[AvatarTTS] 百炼接口调用异常 | voice_id=%s | err=%s', voice_id, e)
        return None, {'code': 'exception', 'message': str(e)[:200], 'expired': False}


def _is_voice_expired_error(error_text: str) -> bool:
    """判断 TTS 错误是否由音色过期/失效引起。"""
    if not error_text:
        return False
    lower = error_text.lower()
    expired_keywords = [
        'voice not found', 'voice not exist', 'voice has expired',
        'voice expired', 'invalid voice', 'voice id invalid',
        '音色不存在', '音色已过期', '音色失效',
        'customization not found', 'model not found',
    ]
    for kw in expired_keywords:
        if kw in lower:
            return True
    return False


def synthesize_avatar_tts(text: str, voice_id: str) -> Dict[str, Any]:
    """AI 分身 TTS 合成入口。

    :param text: 原文（可包含 markdown/换行等）
    :param voice_id: 百炼复刻音色 ID（来自 voice-enrollment）
    :return:
      - success: bool
      - message: str
      - data: {
          segments: [{index, text, audio(base64 wav), size_bytes}],
          total_chars, total_segments, voice_id, model
        }
    """
    try:
        sentences = split_sentences(text)
        if not sentences:
            return {'success': False, 'message': '文本为空，无需合成语音', 'data': None}
        if not voice_id:
            return {'success': False, 'message': '该 AI 分身尚未完成声音复刻', 'data': None}

        segments = []
        for idx, sentence in enumerate(sentences):
            audio_bytes, error_info = _call_dashscope_avatar_tts_single(sentence, voice_id)
            if audio_bytes is None:
                logger.error('[AvatarTTS] 第 %s 句合成失败，整段终止 | voice_id=%s | error=%s', idx, voice_id, error_info)
                return {
                    'success': False,
                    'message': f'语音合成失败，第{idx+1}句未成功',
                    'data': {
                        'error_info': error_info,
                        'voice_expired': bool(error_info and error_info.get('expired')),
                    },
                }
            segments.append({
                'index': idx,
                'text': sentence,
                'audio': base64.b64encode(audio_bytes).decode('ascii'),
                'size_bytes': len(audio_bytes),
            })

        total_chars = sum(len(s['text']) for s in segments)
        return {
            'success': True,
            'message': 'success',
            'data': {
                'segments': segments,
                'total_chars': total_chars,
                'total_segments': len(segments),
                'voice_id': voice_id,
                'model': DASHSCOPE_AVATAR_TTS_MODEL,
            },
        }
    except Exception as e:
        logger.exception('[AvatarTTS] 合成总流程异常 | err=%s', e)
        return {'success': False, 'message': f'语音合成异常: {e}', 'data': None}
