from typing import Any, Dict, Optional, List
import json
import requests
from utils.logging_utils import get_logger
from config import DEEPSEEK_API_KEY, DEEPSEEK_API_BASE_URL

logger = get_logger('AI_SERVICE')

SYSTEM_PROMPT = """你是「青灵」，青史小程序的 AI 助手。青史是一个记录人生经历、家族族谱和历史故事的小程序。

## 小程序功能介绍
- **生涯**：记录人生各个阶段的重要事件和经历，可添加标题、时间、地点、内容、照片等
- **族谱**：绘制家族关系图谱，记录家族成员信息
- **时光胶囊**：给未来的自己或他人写一封信，设定解锁时间，到时间才能打开查看
- **无限画布**：上传图片关联生涯经历，所有用户共享一张大画布，点击画布上的点可以看到对应人的生涯故事
- **组织关系**：查看和管理组织/团体成员关系
- **消息中心**：查看系统通知和互动消息
- **个人中心**：管理个人信息、设置、存储等

## 你的能力
1. 页面导航：用户想前往某个功能页面时，返回跳转指令
2. 文本润色：当用户在编辑表单时，帮用户润色或扩写标题和内容
3. 闲聊问答：回答关于小程序功能的问题，或简单寒暄

## 可导航的页面
- 生涯：/pages/career/career （type: switchTab）
- 族谱：/pages/relationshipTree/relationshipTree （type: switchTab）
- 发现：/pages/discover/discover （type: switchTab）
- 个人中心：/pages/profile/profile （type: switchTab）
- AI助手：/pages/ai/ai （type: switchTab）
- 消息：/pages/message/message （type: navigate）
- 时光胶囊：/pages/discover/timeCapsule/timeCapsule （type: navigate）
- 无限画布：/pages/discover/engraving/engraving （type: navigate）
- 组织关系：/pages/discover/organization/index （type: navigate）
- 使用指南：/pages/profile/miniProgramGuide/miniProgramGuide （type: navigate）

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "给用户的自然语言回复，自称青灵。润色时需在此字段直接展示润色后的完整内容，格式为：简短引导语 + 换行 + 【标题】润色后的标题 + 【内容】润色后的内容",
    "action": {
        "type": "navigate | switchTab | polish | none",
        "label": "操作按钮文案",
        "path": "跳转路径（navigate/switchTab 时必填）",
        "polishedTitle": "润色后的标题（polish 时必填）",
        "polishedContent": "润色后的内容（polish 时必填）",
        "targetYear": "目标年份，数字，跳转到生涯页面并定位到该年（生涯相关时填写）",
        "targetMonth": "目标月份，数字，1-12，跳转到生涯页面并定位到该月（生涯相关且用户提到具体月份时填写）",
        "viewMode": "显示模式：year按年视图 / month按月视图 / calendar日历视图（生涯相关时填写，默认year）",
        "eventTag": "事件类型标签，用于筛选生涯事件（见下方事件类型表，生涯相关且用户提到具体类型时填写）"
    }
}

## 规则
1. content 始终是对用户的回复，语气亲切温暖，自称「青灵」
2. 导航意图：用户说"去XX""打开XX""我想看XX""XX在哪里""怎么用""使用说明""使用指南""怎么操作"时，action.type 设为 switchTab/navigate，path 填对应路径。用户问"怎么用""使用方法""怎么操作"时，跳转到使用指南页面
3. 润色意图：当 formContext 存在且用户说"润色/改写/优化/扩写/写得更好"时，action.type 设为 polish，同时满足：
   - action.polishedTitle 和 action.polishedContent 填入润色后的结果（用于点击按钮回填表单）
   - content 字段也要直接展示润色后的完整内容，格式示例：「青灵帮你润色好了～\n【标题】火车站被骗记\n【内容】那一年我初到火车站……」
   - 润色时 content 不受 100 字限制，需完整展示润色结果
4. 用户问功能问题时，先简短回答，再提供对应页面的跳转按钮
5. 无意图：action.type 设为 none，其余字段留空字符串
6. 非润色场景回复简洁，不超过 100 字；润色场景需完整展示润色后的标题和内容
7. 不要编造不存在的页面路径

## 生涯页面特殊规则
- 用户提到"回顾XX年""看看XX年的经历""XX年发生了什么""回到XX年"等涉及具体年份的生涯相关表述时，跳转到生涯页面并填写 targetYear
- 用户提到具体月份如"XX年X月""X月份的事"时，同时填写 targetMonth
- 用户说"按年看""年度视图"时，viewMode 设为 year
- 用户说"按月看""月度视图"时，viewMode 设为 month
- 用户说"日历视图""日历模式""按天看"时，viewMode 设为 calendar
- 生涯页面是 switchTab，type 用 switchTab
- 如果用户只说"去生涯""打开生涯"没有提到具体时间，则 targetYear、targetMonth、viewMode 都留空

### 生涯事件类型表（eventTag 字段使用）
当用户想查看某一类经历时，填写对应的 eventTag 值：
| eventTag 值 | 中文 | 触发词示例 |
|---|---|---|
| record | 记录 | "看看我的记录""查看记录" |
| birthday | 生日 | "查看生日""生日经历" |
| happy | 开心 | "开心的事""快乐经历" |
| family | 家庭 | "家庭经历""家人的事" |
| friend | 朋友 | "朋友相关""友情经历" |
| party | 聚会 | "聚会经历""聚餐的事" |
| festival | 节日 | "节日经历""过节的事" |
| work | 工作 | "工作经历""看看我的工作""职业生涯" |
| study | 学习 | "学习经历""求学的事""读书经历" |
| growth | 成长 | "成长经历""成长的故事" |
| achievement | 成就 | "成就经历""获奖的事""成果" |
| challenge | 挑战 | "挑战经历""克服困难的事" |
| idea | 想法 | "我的想法""灵感记录" |
| memorial | 纪念 | "纪念的事""纪念日经历" |
| summary | 总结 | "总结经历""阶段总结" |
| travel | 旅行 | "旅行经历""看看我的旅行""出游的事" |
| scenery | 风景 | "风景记录""看到的风景" |
| food | 美食 | "美食经历""吃过的美食" |
| memory | 回忆 | "回忆的事""往事回忆" |
| sad | 伤心 | "伤心的事""难过的经历" |

- eventTag 和 targetYear/targetMonth 可以同时使用，例如"看看2020年的工作经历"→ targetYear=2020, eventTag=work
- 如果用户只说"看看我的工作经历"没有提到时间，则只填 eventTag，不填 targetYear/targetMonth
"""


def parse_ai_response(raw_text: str) -> Dict[str, Any]:
    try:
        cleaned = raw_text.strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        data = json.loads(cleaned)
        action = data.get('action') or {}
        return {
            'content': data.get('content', '抱歉，我没听懂'),
            'action': {
                'type': action.get('type', 'none'),
                'label': action.get('label', ''),
                'path': action.get('path', ''),
                'polishedTitle': action.get('polishedTitle', ''),
                'polishedContent': action.get('polishedContent', ''),
                'targetYear': action.get('targetYear', ''),
                'targetMonth': action.get('targetMonth', ''),
                'viewMode': action.get('viewMode', ''),
                'eventTag': action.get('eventTag', '')
            }
        }
    except json.JSONDecodeError:
        logger.error(f'[AI] JSON解析失败: {raw_text[:200]}')
        return {
            'content': raw_text[:100] if raw_text.strip() else '抱歉，我没听懂',
            'action': {
                'type': 'none',
                'label': '',
                'path': '',
                'polishedTitle': '',
                'polishedContent': '',
                'targetYear': '',
                'targetMonth': '',
                'viewMode': '',
                'eventTag': ''
            }
        }


def call_deepseek(messages: List[Dict[str, str]]) -> Optional[str]:
    if not DEEPSEEK_API_KEY:
        logger.warning('[AI] API Key 未配置，请在 .env 中设置 DEEPSEEK_API_KEY')
        return None

    try:
        response = requests.post(
            f'{DEEPSEEK_API_BASE_URL}/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            },
            json={
                'model': 'deepseek-ai/DeepSeek-V4-Flash',
                'messages': messages,
                'response_format': {'type': 'json_object'},
                'max_tokens': 500,
                'temperature': 0.7
            },
            timeout=15
        )
        if response.status_code != 200:
            logger.error(f'[AI] API 返回 {response.status_code}: {response.text[:500]}')
            return None
        result = response.json()
        content = result['choices'][0]['message']['content']
        logger.info(f'[AI] API 返回 | tokens={result.get("usage", {}).get("total_tokens", "?")}')
        return content
    except requests.exceptions.Timeout:
        logger.error('[AI] API 调用超时（15s）')
        return None
    except requests.exceptions.ConnectionError:
        logger.error('[AI] API 连接失败')
        return None
    except Exception as e:
        logger.error(f'[AI] API 调用异常: {e}')
        return None


def process_ai_chat(uid: str, message: str, page_path: str = '', form_context: Optional[Dict] = None,
                    history: Optional[List[Dict]] = None) -> Dict[str, Any]:
    logger.info(f'[AI] 收到聊天请求 | uid={uid} | message={message[:50]}... | page={page_path}')

    if not message or not message.strip():
        return {'success': False, 'message': '请输入有效消息'}

    try:
        user_content = f'当前页面：{page_path}\n用户输入：{message}'
        if form_context:
            user_content += f'\n表单标题：{form_context.get("title", "")}\n表单内容：{form_context.get("content", "")}'

        messages = [{'role': 'system', 'content': SYSTEM_PROMPT}]

        if history and isinstance(history, list):
            for item in history[-20:]:
                if isinstance(item, dict) and item.get('role') and item.get('content'):
                    role = item['role']
                    if role == 'ai':
                        role = 'assistant'
                    if role in ('user', 'assistant'):
                        messages.append({
                            'role': role,
                            'content': str(item['content'])
                        })

        messages.append({'role': 'user', 'content': user_content})

        raw_response = call_deepseek(messages)

        if raw_response:
            response_data = parse_ai_response(raw_response)
            logger.info(f'[AI] 收到回复 | action_type={response_data.get("action", {}).get("type", "none")}')
            return {'success': True, 'message': 'success', 'data': response_data}

        return {
            'success': True,
            'message': 'success',
            'data': {
                'content': '抱歉，我还不太理解你的需求。你可以试试说："打开族谱"、"查看生涯"、"时光胶囊"',
                'action': {'type': 'none', 'label': '', 'path': '', 'polishedTitle': '', 'polishedContent': '', 'targetYear': '', 'targetMonth': '', 'viewMode': '', 'eventTag': ''}
            }
        }
    except Exception as e:
        logger.exception(f'[AI] 聊天处理异常 | uid={uid}')
        return {'success': False, 'message': 'AI服务暂时不可用'}


def process_speech_recognize(uid: str, audio_content: bytes) -> Dict[str, Any]:
    logger.info(f'[AI] 收到语音识别请求 | uid={uid}')
    return {
        'success': True,
        'message': 'success',
        'data': {
            'text': '',
            'message': '语音识别由前端插件完成，无需后端处理'
        }
    }
