"""TTS 语音合成共享模块（阿里云百炼 DashScope cosyvoice）。

合并青灵助手默认音色合成与 AI 分身复刻音色合成两条链路：
- 青灵助手：voice_id 为 None，走公开域名 dashscope.aliyuncs.com，用 DASHSCOPE_TTS_MODEL + DASHSCOPE_TTS_VOICE
- AI 分身：voice_id 为百炼复刻音色 ID，走 Workspace 专属域名，用 DASHSCOPE_AVATAR_TTS_MODEL + DASHSCOPE_AVATAR_TTS_URL

参考文档：
- https://help.aliyun.com/zh/model-studio/cosyvoice-tts-python-sdk
- https://help.aliyun.com/zh/model-studio/cosyvoice-tts-http-api

说明：
- 复刻时 target_model=cosyvoice-v3.5-flash 必须与 TTS 时 model=cosyvoice-v3.5-flash 一致，否则合成失败。
- 文本清洗与断句逻辑统一在此文件，所有调用方共享。
"""
from typing import Any, Dict, List, Optional, Tuple
import base64
import re
import time

import requests

from utils.logging_utils import get_logger
from config import (
    DASHSCOPE_API_KEY,
    DASHSCOPE_TTS_MODEL,
    DASHSCOPE_TTS_VOICE,
    DASHSCOPE_AVATAR_TTS_MODEL,
    DASHSCOPE_AVATAR_TTS_URL,
)

logger = get_logger('TTS_SYNTHESIS')

# 单句最大字数：百炼 cosyvoice-v3-flash 单次请求建议 ≤ 200 字，
# 超过即按照「句号/问号/感叹号/分号」断句后逐句合成。
_TTS_SINGLE_MAX_CHARS = 200

# 最终兜底上限：即便是短句合并后，一次合成请求也不能超过此字符数
_TTS_SOFT_MAX_CHARS = 180

# 百炼 TTS 非流式请求接口（青灵助手默认音色走公开域名，AI 分身复刻音色走 Workspace 专属域名）
_DASHSCOPE_TTS_URL = 'https://dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer'


# ------------------------------------------------------------------
# 文本清洗与断句
# ------------------------------------------------------------------
def _clean_for_tts(text: str) -> str:
    """清洗供语音合成使用的文本，去除 markdown/特殊符号/emoji/多余空白。"""
    if not text:
        return ''
    s = str(text)

    # 1) Markdown 标题、加粗、斜体、删除线、代码、链接 [text](url) -> text
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', s)  # 图片直接去掉
    s = re.sub(r'```[\s\S]*?```', ' ', s)
    s = re.sub(r'`+', '', s)
    s = re.sub(r'^\s{0,3}#{1,6}\s*', '', s, flags=re.M)
    s = re.sub(r'(\*{1,3}|_{1,3}|~~)', '', s)

    # 2) 常见列表 / 分隔符替换为句号或逗号
    s = re.sub(r'^\s*([-*+•·▪])\s*', '，', s, flags=re.M)
    s = re.sub(r'^\s*\d+[\.、\)）]\s*', '，', s, flags=re.M)
    s = re.sub(r'\n{2,}', '。', s)
    s = re.sub(r'\n', '，', s)

    # 3) 去掉表格竖线和水平线
    s = s.replace('|', '，').replace('---', '').replace('___', '').replace('***', '')

    # 4) 去掉 emoji 与常见装饰符号（保留中英文标点、数字、中文、字母）
    s = re.sub(
        '['
        '\U0001F300-\U0001FAFF'  # emoji
        '\u2600-\u27BF'          # 杂项符号
        '\u2B00-\u2BFF'          # 杂项符号和箭头
        '\u25A0-\u25FF'          # 几何形状
        '\u2190-\u21FF'          # 箭头
        '\u2300-\u23FF'          # 杂项工业符号
        '\uFE00-\uFE0F'          # 变体选择符
        ']',
        '', s, flags=re.UNICODE
    )

    # 5) 括号及括号里的补充说明如果很简短可去掉
    #    但避免误删，这里仅删除【】形式的「小标题」
    s = re.sub(r'【[^】]{0,10}】', '，', s)
    s = re.sub(r'\[[^\]]{0,10}\]', '，', s)

    # 6) 把连续的逗号/句号/空白合并成正常的标点
    s = re.sub(r'[，,\s]{2,}', '，', s)
    s = re.sub(r'[。.\s]{2,}', '。', s)
    s = re.sub(r'([，。]){2,}', lambda m: m.group(0)[-1], s)

    # 7) 去除首尾标点空白
    s = s.strip(' 　\t\r\n,，.。;；:：!！?？、')

    # 8) 结尾若没标点则补句号
    if s and s[-1] not in ('。', '！', '？', '；', '!', '?', ';'):
        s += '。'
    return s


def split_sentences(text: str) -> List[str]:
    """按句末标点断句；过长的再按「逗号、顿号」等短句边界继续分段，保证单段 ≤ _TTS_SOFT_MAX_CHARS。"""
    cleaned = _clean_for_tts(text)
    if not cleaned:
        return []

    # 第一次粗切分：按句末标点断（保留标点）
    raw_parts = re.split(r'(?<=[。！？；.!?;])', cleaned)
    parts: List[str] = []
    for part in raw_parts:
        p = part.strip()
        if not p:
            continue
        parts.append(p)

    # 超长句二次拆分：按「逗号、顿号、冒号」继续切，再合并回 180 字左右的 chunk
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

    # 最后把短句与下一句合并（避免合成时音频过于零碎）
    merged: List[str] = []
    for sentence in final:
        if merged and len(merged[-1]) + len(sentence) <= _TTS_SOFT_MAX_CHARS:
            merged[-1] = merged[-1] + sentence
        else:
            merged.append(sentence)
    return merged


# ------------------------------------------------------------------
# 音色过期判断
# ------------------------------------------------------------------
def _is_voice_expired_error(error_text: str) -> bool:
    """判断 TTS 错误是否由音色过期/失效引起（仅复刻音色调用时需要）。"""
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


# ------------------------------------------------------------------
# 单句合成
# ------------------------------------------------------------------
def _call_dashscope_tts_single(text: str, voice_id: Optional[str] = None, model: Optional[str] = None) -> Tuple[Optional[bytes], Optional[Dict[str, Any]]]:
    """调用百炼 TTS 接口合成单句音频（返回 WAV 二进制）。

    - voice_id 为 None：使用青灵助手默认音色 DASHSCOPE_TTS_VOICE，走公开域名 _DASHSCOPE_TTS_URL，model=DASHSCOPE_TTS_MODEL
    - voice_id 提供：使用复刻音色，走 Workspace 专属域名 DASHSCOPE_AVATAR_TTS_URL，model=DASHSCOPE_AVATAR_TTS_MODEL
    - model 参数覆盖默认模型（一般不传）

    Returns:
        (audio_bytes, error_info)
        - 成功: (bytes, None)
        - 失败: (None, error_dict) 其中 error_dict 包含 code/message/expired 字段
    """
    if not DASHSCOPE_API_KEY:
        logger.warning('[TTS] DASHSCOPE_API_KEY 未配置，跳过合成')
        return None, {'code': 'no_api_key', 'message': 'DASHSCOPE_API_KEY 未配置', 'expired': False}

    text = (text or '').strip()
    if not text:
        return None, {'code': 'empty_params', 'message': '文本为空', 'expired': False}

    # 路由：是否走复刻音色分支
    use_avatar_voice = bool(voice_id)
    if use_avatar_voice and not voice_id:
        return None, {'code': 'empty_params', 'message': 'voice_id 为空', 'expired': False}

    final_model = str(model or '').strip()
    if final_model:
        effective_model = final_model
    elif use_avatar_voice:
        effective_model = DASHSCOPE_AVATAR_TTS_MODEL
    else:
        effective_model = DASHSCOPE_TTS_MODEL

    effective_voice = voice_id if use_avatar_voice else DASHSCOPE_TTS_VOICE
    effective_url = DASHSCOPE_AVATAR_TTS_URL if use_avatar_voice else _DASHSCOPE_TTS_URL

    # 百炼非流式 TTS：voice/format/sample_rate 等参数全部放在 input 内
    payload = {
        'model': effective_model,
        'input': {
            'text': text,
            'voice': effective_voice,
            'format': 'wav',
            'sample_rate': 22050,
        }
    }

    start_ts = time.time()
    try:
        resp = requests.post(
            effective_url,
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
                '[TTS] 百炼接口返回 %s | voice=%s | url=%s | body=%s',
                resp.status_code, effective_voice, effective_url, resp_text,
            )
            expired = _is_voice_expired_error(resp_text) if use_avatar_voice else False
            return None, {
                'code': str(resp.status_code),
                'message': f'百炼返回 {resp.status_code}: {resp_text[:200]}',
                'expired': expired,
            }

        data = resp.json()
        output = data.get('output') or {}
        audio_obj = output.get('audio') or {}

        # 复刻音色分支需要检查响应中的 error 字段（如 voice_id 过期/无效）
        if use_avatar_voice:
            error = output.get('error') or data.get('error') or {}
            if error:
                err_msg = str(error.get('message', '') or error.get('code', '未知错误'))
                expired = _is_voice_expired_error(err_msg)
                logger.error('[TTS] 百炼返回错误 | voice=%s | error=%s', effective_voice, err_msg[:300])
                return None, {'code': 'api_error', 'message': err_msg, 'expired': expired}

        # 优先取 base64 音频数据
        audio_b64 = audio_obj.get('data') or ''
        if audio_b64:
            audio_bytes = base64.b64decode(audio_b64)
            cost_ms = int((time.time() - start_ts) * 1000)
            logger.info(
                '[TTS] 单句合成完成(base64) | voice=%s | chars=%s | bytes=%s | cost=%sms',
                effective_voice, len(text), len(audio_bytes), cost_ms,
            )
            return (audio_bytes, None) if len(audio_bytes) > 0 else (None, {'code': 'empty_audio', 'message': '音频数据为空', 'expired': False})

        # 从 url 下载音频
        audio_url = audio_obj.get('url') or output.get('audio_url') or ''
        if audio_url:
            r2 = requests.get(audio_url, timeout=30)
            if r2.status_code == 200:
                cost_ms = int((time.time() - start_ts) * 1000)
                logger.info(
                    '[TTS] 单句合成完成(url) | voice=%s | chars=%s | bytes=%s | cost=%sms',
                    effective_voice, len(text), len(r2.content), cost_ms,
                )
                return (r2.content, None) if len(r2.content) > 0 else (None, {'code': 'empty_audio', 'message': '音频数据为空', 'expired': False})
            logger.error('[TTS] 二次下载音频失败 %s', r2.status_code)
            return None, {'code': str(r2.status_code), 'message': f'音频下载失败 HTTP {r2.status_code}', 'expired': False}

        logger.error('[TTS] 百炼返回 JSON 但无 audio.data/audio.url | data=%s', str(data)[:500])
        return None, {'code': 'no_audio', 'message': '百炼返回无音频数据', 'expired': False}
    except requests.exceptions.Timeout:
        logger.error('[TTS] 百炼接口调用超时（30s）| voice=%s', effective_voice)
        return None, {'code': 'timeout', 'message': '百炼接口超时', 'expired': False}
    except requests.exceptions.ConnectionError:
        logger.error('[TTS] 百炼接口连接失败 | voice=%s', effective_voice)
        return None, {'code': 'connection_error', 'message': '百炼接口连接失败', 'expired': False}
    except Exception as e:
        logger.exception('[TTS] 百炼接口调用异常 | voice=%s | err=%s', effective_voice, e)
        return None, {'code': 'exception', 'message': str(e)[:200], 'expired': False}


# ------------------------------------------------------------------
# 对外合成入口
# ------------------------------------------------------------------
def synthesize_tts(text: str, voice_id: Optional[str] = None, model: Optional[str] = None) -> Dict[str, Any]:
    """通用 TTS 合成入口。

    :param text: 需要合成为语音的原文（可以包含 markdown、换行等）
    :param voice_id: 百炼音色 ID。为 None 时使用青灵助手默认音色 DASHSCOPE_TTS_VOICE，
                    传入复刻音色 ID 时走 AI 分身 Workspace 专属域名。
    :param model: 指定模型覆盖默认值，一般不需要传。
    :return:
      - success: bool
      - message: str
      - data: {
          segments: [{index, text, audio(base64 wav), size_bytes}],
          total_chars, total_segments, voice_id, model
        }
      当 voice_id 提供且合成失败时，data 中会附带 voice_expired 字段供上层判断是否需要重新复刻。
    """
    use_avatar_voice = bool(voice_id)
    effective_model = model or (DASHSCOPE_AVATAR_TTS_MODEL if use_avatar_voice else DASHSCOPE_TTS_MODEL)
    effective_voice = voice_id if use_avatar_voice else DASHSCOPE_TTS_VOICE

    try:
        sentences = split_sentences(text)
        if not sentences:
            return {'success': False, 'message': '文本为空，无需合成语音', 'data': None}
        if use_avatar_voice and not effective_voice:
            return {'success': False, 'message': '该 AI 分身尚未完成声音复刻', 'data': None}

        segments = []
        for idx, sentence in enumerate(sentences):
            audio_bytes, error_info = _call_dashscope_tts_single(sentence, voice_id=voice_id, model=model)
            if audio_bytes is None:
                logger.error('[TTS] 第 %s 句合成失败，整段终止 | voice=%s | error=%s', idx, effective_voice, error_info)
                data: Dict[str, Any] = {
                    'error_info': error_info,
                    'voice_expired': bool(error_info and error_info.get('expired')),
                }
                return {
                    'success': False,
                    'message': f'语音合成失败，第{idx+1}句未成功',
                    'data': data,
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
                'voice': effective_voice,
                'voice_id': effective_voice,
                'model': effective_model,
            },
        }
    except Exception as e:
        logger.exception('[TTS] synthesize_tts 总流程异常 | err=%s', e)
        return {'success': False, 'message': f'语音合成服务暂时不可用: {e}', 'data': None}


def synthesize_avatar_tts(text: str, voice_id: str) -> Dict[str, Any]:
    """AI 分身 TTS 合成入口（使用复刻音色 voice_id）。

    与 synthesize_tts(text, voice_id=voice_id) 等价，保留此函数名是为了与老项目 service.py 的调用兼容。
    失败时 data 中包含 voice_expired 字段供上层判断是否需要重新复刻。
    """
    return synthesize_tts(text, voice_id=voice_id)
