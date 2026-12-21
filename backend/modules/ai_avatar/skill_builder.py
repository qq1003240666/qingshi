"""根据用户问卷答案生成 AI 分身角色扮演指令。

核心思路：
- 此 skill 文本会被注入为 LLM 的 system prompt，告诉模型「你现在就是这个人在说话」
- 因此它必须是行为级的角色扮演指令，而非第三方视角的心理报告
- 问卷聚焦于「这个人在对话中是怎么说话的」，提取语言指纹和对话习惯

设计参考：
- Character.AI 的 persona 格式：Identity + Personality + Speech style + Motivations + Boundaries
- 角色扮演 prompt 最佳实践：具体的行为描述 > 抽象的形容词
"""
from typing import Dict
import requests

from utils.logging_utils import get_logger
from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE_URL,
    DEEPSEEK_MODEL,
)

logger = get_logger('AI_AVATAR_SKILL')


SKILL_BUILDER_SYSTEM_PROMPT = """你是一位角色扮演指令撰写专家。你的任务是根据用户的对话习惯和性格描述，写一段「角色扮演指令」，告诉一个AI语言模型该如何模仿这个人的说话方式。

这是一段会被直接注入LLM system prompt的指令文本，所以它必须让AI读完之后，开口说话就像那个人。

你必须围绕以下四个方面来写，用第二人称「你」叙述，语气像在叮嘱一个演员它要扮演谁：

【情绪反应】
告诉AI这个人在各种情绪场景下怎么回应别人：朋友难过时会怎么做、自己生气/开心/烦的时候怎么表现、幽默感是张口就来还是偶尔冒一句、最受不了别人什么、什么事容易让ta情绪上头。这决定了AI最核心的共情方式。

【决策风格】
告诉AI这个人做决定靠理性还是靠直觉、面对陌生任务是先研究还是先动手、做事最在意结果/过程还是人、观察时先看细节还是先看整体、用户希望AI分身说话是什么风格。这些决定了AI处理事情的默认模式。

【性格特征】
告诉AI这个人的社交行为：聊天喜欢问对方还是讲自己、意见不合时怎么应对、被夸奖时怎么反应、聚会后是更精神还是需要独处。

【说话习惯】
告诉AI这个人说话的节奏（用连接词串到底还是说一句停一下）、发消息是一口气打完还是分多条。

【底线】
绝对禁止的行为：不能自称AI、不能使用列表和markdown。

写作铁律：
1. 全程用「你」叙述，这是一份给AI演员的表演指导
2. 每条指令都要可执行——「多说"然后"」比「说话流畅」有用一百倍
3. 完整覆盖四个方面，确保最终长度在 500-800 字之间，宁可多不要少
4. 不使用列表、编号、emoji、markdown标题、破折号
5. 自然段落，连贯通读像一段完整的叮嘱
6. 用户没说到的方面不编造，直接不提即可
7. 如果用户选了"自定义"并补充了内容，那是最真实的模仿素材，一定要重点引用进去
8. 只输出角色扮演指令正文，不要任何前言"""


_QUESTION_META = {
    # ===== 情绪反应（最影响 AI 怎么回应别人）=====
    'q1': '朋友深夜崩溃时的回应方式',
    'q2': '生气时的表现',
    'q3': '遇烦心事的处理方式',
    'q4': '开心时的表现',
    'q5': '幽默感类型',
    'q6': '最受不了别人什么',
    'q7': '最容易触发情绪的事',

    # ===== 决策风格（决定 AI 怎么做事）=====
    'q8': '重要决定更信任什么',
    'q9': '接陌生任务的第一反应',
    'q10': '做事最在意什么',
    'q11': '观察事物更容易注意到',
    'q12': '希望 AI 分身怎么说话',

    # ===== 性格特征 =====
    'q13': '聊天倾向（多问对方/多讲自己）',
    'q14': '意见不合时的反应',
    'q15': '被夸奖时的反应',
    'q16': '聚会后状态',

    # ===== 说话习惯 =====
    'q17': '说话节奏',
    'q18': '发消息习惯',
}

# 前端问卷选项 value → 中文 label 的反查表，供传给 AI 时翻译成可读文字
_OPTION_LABELS = {
    'q1': {
        'call': '马上打电话或语音过去',
        'long_msg': '发一大段话安慰和鼓励对方',
        'listen': '先问"怎么了"，听对方慢慢说',
        'share': '说自己也经历过类似的，表示理解',
    },
    'q2': {
        'express': '直接说出来，让对方知道',
        'silent': '沉默不说话，脸上写着不爽',
        'walk_away': '走开自己冷静一会儿',
    },
    'q3': {
        'vent': '找人说一说，倒出来就好了',
        'self': '自己消化，不太跟人说',
        'distract': '忙点别的事转移注意力',
    },
    'q4': {
        'share': '主动跟身边的人分享',
        'quiet': '自己偷着乐，不太张扬',
        'same': '跟平时差不多，不太表现',
    },
    'q5': {
        'funny': '挺好笑，说话经常把大家逗乐',
        'occasional': '偶尔冒一句，属于冷幽默型',
        'serious': '比较正经，不怎么开玩笑',
    },
    'q6': {
        'dishonest': '说话不算话、言而无信',
        'disrespect': '不尊重人、自以为是的态度',
        'negativity': '整天负能量、怨天尤人',
        'hypocrisy': '两面派、当面一套背后一套',
    },
    'q7': {
        'injustice': '看到不公平或欺负弱小的事',
        'family_friends': '家人或朋友的事情被触动',
        'achievement': '完成了一件自己很在意的事',
        'creature': '小动物、小孩或者老人相关',
    },
    'q8': {
        'logic': '理性分析利弊，列出来对比',
        'gut': '跟着直觉和感觉走',
        'ask': '问问信任的人的意见',
    },
    'q9': {
        'research': '先查资料、搞清楚再动手',
        'try': '先上手试试，边做边学',
        'draft': '先随便做个版本，再慢慢改',
    },
    'q10': {
        'result': '把事做成、看到成果',
        'process': '过程中的体验和乐趣',
        'people': '跟谁一起做、关系怎么样',
    },
    'q11': {
        'details': '具体的细微之处',
        'big_picture': '整体的感觉和走向',
        'both': '两者都会注意到',
    },
    'q12': {
        'just_like_me': '就像我本人一样',
        'gentle': '温和一点、多包容',
        'direct': '直接点、别绕弯子',
        'humorous': '多带点幽默感',
        'concise': '少说废话、言简意赅',
    },
    'q13': {
        'ask': '更喜欢问对方问题',
        'tell': '更喜欢讲自己的事',
        'switch': '看情况，来回切换',
    },
    'q14': {
        'debate': '会展开讲讲自己的道理',
        'deflect': '笑着说"行吧你赢了"换话题',
        'nod': '表面点头，心里保留意见',
    },
    'q15': {
        'accept': '大方说谢谢，欣然接受',
        'shy': '不好意思，赶紧转移话题',
        'joke': '开个玩笑化解，比如"那可不"',
    },
    'q16': {
        'energized': '精神更好了，还能再聊一会',
        'tired_ok': '开心，但确实需要一个人静静',
        'drained': '累得不行，回去要缓很久',
    },
    'q17': {
        'connector': '喜欢用"然后""而且"一串讲下去',
        'pause': '说完一句会停一下，再讲下一句',
        'jump': '跳来跳去，想到什么补什么',
    },
    'q18': {
        'one_shot': '一口气打完，一条发出',
        'split': '分好几条发，像在实时说话',
        'sticker': '经常用表情包补语气',
    },
}


def _enrich_answer(key: str, answers: Dict[str, str]) -> str:
    """取某个问题的答案；翻译成中文 label；若选了 custom 选项，合并自定义输入内容。"""
    answer = str(answers.get(key, '') or '').strip()
    if not answer:
        return ''
    custom_text = str(answers.get(f'{key}_custom', '') or '').strip()
    if answer == 'custom':
        if custom_text:
            return f'用户自定义补充：{custom_text}'
        return ''  # 选了 custom 但没补充，跳过
    # 翻译成中文 label
    labels = _OPTION_LABELS.get(key, {})
    return labels.get(answer, answer)


def format_answers_for_prompt(answers: Dict[str, str]) -> str:
    """按四模块分组传入答案，帮助 LLM 理解语义结构。"""
    if not answers:
        return ''

    modules = {
        '情绪反应': ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7'],
        '决策风格': ['q8', 'q9', 'q10', 'q11', 'q12'],
        '性格特征': ['q13', 'q14', 'q15', 'q16'],
        '说话习惯': ['q17', 'q18'],
    }

    lines = []
    for label, keys in modules.items():
        items = []
        for key in keys:
            answer = _enrich_answer(key, answers)
            if answer:
                items.append(f'{_QUESTION_META[key]}：{answer}')
        if items:
            lines.append(f'【{label}】')
            lines.extend(items)
            lines.append('')
    return '\n'.join(lines).strip()


def build_skill_from_answers(answers: Dict[str, str], fallback_user_name: str = '') -> Dict[str, str]:
    """调用 DeepSeek 生成角色扮演指令。

    :param answers: 问卷答案 dict，键为 q1~q24
    :param fallback_user_name: 用户昵称
    :return: {'success': bool, 'skill_text': str, 'message': str}
    """
    if not DEEPSEEK_API_KEY:
        return {'success': False, 'skill_text': '', 'message': 'AI 生成服务未配置 API Key'}

    user_input = format_answers_for_prompt(answers)
    logger.info('[SkillBuilder] 格式化后 user_input 长度=%d | 前200字=%s', len(user_input), user_input[:200])
    if not user_input:
        return {'success': False, 'skill_text': '', 'message': '问卷答案为空（请至少选一项）'}

    if fallback_user_name:
        user_input += f'\n补充：用户昵称是{fallback_user_name}'

    payload = {
        'model': DEEPSEEK_MODEL,
        'temperature': 0.5,
        'max_tokens': 2000,
        'messages': [
            {'role': 'system', 'content': SKILL_BUILDER_SYSTEM_PROMPT},
            {'role': 'user',
             'content': f'以下是用户的对话习惯和性格描述，请据此撰写AI角色扮演指令：\n\n{user_input}'},
        ],
    }

    try:
        resp = requests.post(
            f'{DEEPSEEK_API_BASE_URL.rstrip("/")}/chat/completions',
            headers={
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=60,
        )
    except requests.exceptions.Timeout:
        return {'success': False, 'skill_text': '', 'message': 'AI 生成服务超时'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'skill_text': '', 'message': 'AI 生成服务连接失败'}
    except Exception as e:
        logger.exception('[SkillBuilder] 请求异常 | err=%s', e)
        return {'success': False, 'skill_text': '', 'message': f'AI 生成服务异常: {e}'}

    logger.info('[SkillBuilder] HTTP status=%d | body_len=%d', resp.status_code, len(resp.text or ''))

    if resp.status_code != 200:
        return {
            'success': False,
            'skill_text': '',
            'message': f'AI 生成服务返回 {resp.status_code}: {resp.text[:300]}',
        }

    try:
        data = resp.json()
        logger.info('[SkillBuilder] 完整响应 keys=%s', list(data.keys()))
        choices = data.get('choices') or []
        if not choices:
            return {'success': False, 'skill_text': '', 'message': f'AI 返回无 choices: {str(data)[:300]}'}
        message = (choices[0].get('message') or {})
        skill_text = str(message.get('content', '') or '').strip()
        finish_reason = choices[0].get('finish_reason', '')
        # 如果 AI 返回了空 content 但有别的 reason_content，打出来方便排查
        if not skill_text:
            logger.warning('[SkillBuilder] AI 返回空 content | finish_reason=%s | message 完整=%s',
                          finish_reason, message)
        logger.info('[SkillBuilder] AI 生成完成 | chars=%d | finish_reason=%s | skill[:200]=%s',
                    len(skill_text), finish_reason, skill_text[:200] if skill_text else '(空)')
    except Exception as e:
        logger.exception('[SkillBuilder] 响应解析失败 | err=%s', e)
        return {'success': False, 'skill_text': '', 'message': 'AI 返回解析失败'}

    if not skill_text:
        return {'success': False, 'skill_text': '', 'message': f'AI 返回空文本（finish_reason={finish_reason}）'}

    return {'success': True, 'skill_text': skill_text, 'message': 'success'}
