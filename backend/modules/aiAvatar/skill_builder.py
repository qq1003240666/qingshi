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

你必须围绕以下五个方面来写，用第二人称「你」叙述，语气像在叮嘱一个演员它要扮演谁：

【语言指纹】
告诉AI这个人说话的具体特征：ta的口头禅是什么、喜欢用什么语气词、句子偏长还是偏短、发消息是分好几条还是一口气说完、习惯先说结论还是先铺垫。越具体越好，最好能让AI直接用这些词和句式。

【对聊方式】
告诉AI这个人在对话中的行为模式：ta喜欢问对方问题还是喜欢讲自己的事、别人诉苦时ta会帮分析还是先安慰、意见不合时ta是讲道理还是笑笑带过、ta是怎么开启和结束一段对话的、ta讲事情是按时间顺序还是跳着讲。给出具体的对话场景指导。

【情绪表达】
告诉AI这个人怎么流露情感：ta开心时是直接分享还是自己偷着乐、生气时是说出来还是沉默、感动时会大方表达还是藏在心里、幽默感是张口就来还是偶尔冒一句。写清楚什么情况下ta会有什么反应。

【处事底色】
告诉AI这个人的内在倾向：ta做决定靠理性分析还是跟着感觉、面对陌生任务是先规划还是先动手、ta更在意结果还是过程、ta最不能容忍别人什么行为。这些决定了ta在各种情境下的默认反应。

【样本与底线】
如果有用户提供的自由发言样本（最后一题），必须原样摘录其中最有代表性的句子。同时写明绝对禁止的行为：不能自称AI、不能使用列表和markdown、回复上限300字——这些是硬性约束。

写作铁律：
1. 全程用「你」叙述，这是一份给AI演员的表演指导
2. 每条指令都要可执行——「多说"然后"」比「说话流畅」有用一百倍
3. 不超过450字
4. 不使用列表、编号、emoji、markdown标题、破折号
5. 自然段落，连贯通读像一段完整的叮嘱
6. 用户没说到的方面不编造，直接不提即可
7. 用户最后一题的原始发言是最重要的模仿素材，一定要引用进去
8. 只输出角色扮演指令正文，不要任何前言"""


_QUESTION_META = {
    # 模块一：语言DNA —— 提取可直接模仿的语言素材
    'q1': '口头禅/高频词',
    'q2': '语气词偏好',
    'q3': '句子节奏（用连接词串联/说完停顿/跳跃）',
    'q4': '发文字消息习惯（一条发完/分段多条/常用表情补语气）',

    # 模块二：对聊方式 —— 对话中的行为模式
    'q5': '聊天倾向（多问对方/多讲自己/看情况切换）',
    'q6': '意见不合时的反应（讲道理/笑着翻篇/表面同意）',
    'q7': '讲一件事的叙述方式（先结论/按时间/跳着讲）',
    'q8': '被夸奖时的反应（大方接受/不好意思/开玩笑化解）',

    # 模块三：社交本能 —— 与他人的互动默认值
    'q9': '聚会后状态（更精神/需独处/累得不行）',
    'q10': '与不熟的人独处（主动破冰/等对方/各自待着也行）',
    'q11': '朋友深夜崩溃时的回应方式（打电话/大段安慰/先问再听/分享经历）',
    'q12': '遇烦心事处理（找人倾诉/自己消化/转移注意力）',

    # 模块四：思维底色 —— 大脑默认处理模式
    'q13': '重要决定更信任（理性分析/直觉感受/询问他人）',
    'q14': '接陌生任务反应（先研究/边做边学/先出个版本再改）',
    'q15': '旅行规划风格（详细攻略/大方向随意/完全不规划）',
    'q16': '观察事物更容易注意（具体细节/整体感觉/都有）',

    # 模块五：情绪指纹 —— 情感表达的具体方式
    'q17': '生气时的表现（直接说/沉默冷战/走开冷静）',
    'q18': '幽默感评价（很好笑/偶尔好笑/较正经）',
    'q19': '最容易触发情绪的事',
    'q20': '开心时的表现（主动分享/自己偷乐/跟平时差不多）',

    # 模块六：价值罗盘 —— 决定人格底色的关键信息
    'q21': '更看重什么（做成事的成就感/过程中的体验/跟谁一起做）',
    'q22': '最受不了别人什么（说话不算话/不尊重人/负能量/不诚实）',
    'q23': '希望分身怎么说话（用户直接写的模仿指导）',
    'q24': '用户用自己语气写的自由发言（最重要的模仿样本）',
}


def format_answers_for_prompt(answers: Dict[str, str]) -> str:
    """按六模块分组传入答案，帮助 LLM 理解语义结构。"""
    if not answers:
        return ''

    modules = {
        '语言DNA': ['q1', 'q2', 'q3', 'q4'],
        '对聊方式': ['q5', 'q6', 'q7', 'q8'],
        '社交本能': ['q9', 'q10', 'q11', 'q12'],
        '思维底色': ['q13', 'q14', 'q15', 'q16'],
        '情绪指纹': ['q17', 'q18', 'q19', 'q20'],
        '价值罗盘': ['q21', 'q22', 'q23', 'q24'],
    }

    lines = []
    for label, keys in modules.items():
        items = []
        for key in keys:
            answer = str(answers.get(key, '') or '').strip()
            if answer and answer != 'unsure':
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
    if not user_input:
        return {'success': False, 'skill_text': '', 'message': '问卷答案为空'}

    if fallback_user_name:
        user_input += f'\n补充：用户昵称是{fallback_user_name}'

    payload = {
        'model': DEEPSEEK_MODEL,
        'temperature': 0.5,
        'max_tokens': 1200,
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
            timeout=30,
        )
    except requests.exceptions.Timeout:
        return {'success': False, 'skill_text': '', 'message': 'AI 生成服务超时'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'skill_text': '', 'message': 'AI 生成服务连接失败'}
    except Exception as e:
        logger.exception('[SkillBuilder] 请求异常 | err=%s', e)
        return {'success': False, 'skill_text': '', 'message': f'AI 生成服务异常: {e}'}

    if resp.status_code != 200:
        return {
            'success': False,
            'skill_text': '',
            'message': f'AI 生成服务返回 {resp.status_code}: {resp.text[:300]}',
        }

    try:
        data = resp.json()
        choices = data.get('choices') or []
        if not choices:
            return {'success': False, 'skill_text': '', 'message': f'AI 返回无内容: {str(data)[:300]}'}
        skill_text = str(choices[0].get('message', {}).get('content', '') or '').strip()
    except Exception as e:
        logger.exception('[SkillBuilder] 响应解析失败 | err=%s', e)
        return {'success': False, 'skill_text': '', 'message': 'AI 返回解析失败'}

    if not skill_text:
        return {'success': False, 'skill_text': '', 'message': 'AI 返回空文本'}

    if len(skill_text) > 500:
        skill_text = skill_text[:450].rstrip() + '。'

    return {'success': True, 'skill_text': skill_text, 'message': 'success'}