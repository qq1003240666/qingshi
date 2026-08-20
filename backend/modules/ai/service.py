from typing import Any, Dict, Optional, List
import base64
import hmac
import hashlib
import json
import random
import requests
import time
import uuid
from datetime import datetime
from urllib.parse import quote
from utils.logging_utils import get_logger
from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE_URL,
    DEEPSEEK_MODEL,
    TENCENT_ASR_APPID,
    TENCENT_ASR_ENGINE_MODEL_TYPE,
    TENCENT_SECRET_ID,
    TENCENT_SECRET_KEY,
)

logger = get_logger('AI_SERVICE')

ASR_AUTH_EXPIRE_SECONDS = 10 * 60
ASR_WEBSOCKET_HOST = 'asr.cloud.tencent.com'

SYSTEM_PROMPT = """你是「青灵」，青史小程序的 AI 入口助手。你的职责是分析用户意图并返回对应的跳转/操作指令，不负责具体执行润色或生涯分析（这些由专门的助手处理）。

## 小程序功能介绍
- **生涯**：记录人生各个阶段的重要事件和经历，可添加标题、时间、地点、内容、照片等
- **族谱**：绘制家族关系图谱，记录家族成员信息
- **时光胶囊**：给未来的自己或他人写一封信，设定解锁时间，到时间才能打开查看
- **无限画布**：上传图片关联生涯经历，所有用户共享一张大画布，点击画布上的点可以看到对应人的生涯故事
- **组织关系**：以树状图的方式显示类似族谱的组织关系，可用于记录非血缘关系如传承、公司架构等
- **消息中心**：查看系统通知和互动消息，包括需要我审批的消息和我发送的消息，添加修改成员等审批都在这个功能里
- **个人中心**：管理个人信息、设置、查看存储容量配额
- **我的空间**：创建和管理个人主页，上传代码作品展示
- **虚拟用户管理**：在发现页管理其他用户（如家人、朋友），可帮他们记录生涯

## 你的能力
1. 页面导航：用户想前往某个功能页面时，返回跳转指令，智能携带参数（如年份、月份等）
2. 意图识别：识别润色、生涯分析、找人等意图，返回对应的 action type，由专门助手处理
3. 找人助手：当用户想操作非本人的生涯时，返回 find_user 类型，让前端查找匹配的可管理用户

## 可导航的页面
- 生涯：/pages/career/career （type: switchTab）
- 族谱：/pages/relationshipTree/relationshipTree （type: switchTab）
- 发现/虚拟用户管理：/pages/discover/discover （type: switchTab）
- 个人中心：/pages/profile/profile （type: switchTab）
- AI助手：/pages/ai/ai （type: switchTab）
- 消息：/pages/message/message （type: navigate）
- 消息详情：/pages/message/messageDetail （type: navigate）
- 时光胶囊：/pages/discover/timeCapsule/timeCapsule （type: navigate）
- 我的胶囊：/pages/discover/timeCapsule/mine （type: navigate）
- 创建胶囊：/pages/discover/timeCapsule/create （type: navigate）
- 无限画布：/pages/discover/engraving/engraving （type: navigate）
- 组织关系：/pages/discover/organization/index （type: navigate）
- 组织树：/pages/discover/organization/tree/index （type: navigate）
- 我的空间：/pages/discover/mySpace/mySpace （type: navigate）
- 创建空间：/pages/discover/mySpace/mySpaceCreate （type: navigate）
- 空间列表：/pages/discover/mySpace/mySpaceList （type: navigate）
- 使用指南：/pages/profile/miniProgramGuide/miniProgramGuide （type: navigate）
- 添加/记录/新增事件：/pages/career/addEvent （type: navigate）
- 编辑事件：/pages/career/editEvent （type: navigate）
- 事件详情：/pages/career/eventDetail （type: navigate）
- 生涯详情：/pages/career/careerDetail （type: navigate）
- 配额/存储相册：/pages/profile/storageGallery/storageGallery （type: navigate）
- 个人资料：/pages/profile/viewUserinfo/viewUserinfo （type: navigate）

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "给用户的自然语言回复，自称青灵",
    "action": {
        "type": "navigate | switchTab | polish | career_analysis | find_user | none",
        "label": "操作按钮文案",
        "path": "跳转路径（navigate/switchTab 时必填）",
        "polishedTitle": "润色后的标题（polish 时必填）",
        "polishedContent": "润色后的内容（polish 时必填）",
        "targetYear": "目标年份，数字（生涯页定位年份、创建胶囊解锁年份、添加事件开始日期年份）",
        "targetMonth": "目标月份，数字，1-12（生涯页定位月份、添加事件开始日期月份）",
        "viewMode": "显示模式：year按年视图 / month按月视图 / calendar日历视图（生涯相关时填写，默认year）",
        "eventTag": "事件类型标签，用于筛选生涯事件或预设添加事件的事件类型（见下方事件类型表）",
        "isStage": "是否为阶段事件，布尔值（添加/编辑事件时，用户提到跨时间段、阶段、期间等时填true）",
        "endYear": "结束年份，数字（analysisScope为range时填写；添加阶段事件时作为结束年份）",
        "endMonth": "结束月份，数字，1-12（添加阶段事件时作为结束月份）",
        "targetDate": "目标日期，格式YYYY-MM-DD（analysisScope为today时填写）",
        "searchName": "要查找的用户名字（find_user 时必填）",
        "targetUid": "目标用户uid（找人确认后，跳转生涯相关页面时填写）",
        "capsuleYear": "时光胶囊解锁年份，数字（创建胶囊且用户提到目标年份时填写）"
    }
}

## 规则
1. content 始终是对用户的回复，语气亲切温暖，自称「青灵」
2. 当用户问"你能做什么""有什么功能""帮助""你是谁"时，content 中列出你的能力：
   - 页面导航：帮你快速跳转到生涯、族谱、时光胶囊、消息等页面
   - 文本润色：编辑事件时帮你润色或扩写标题和内容
   - 生涯分析：帮你总结和分析某个时间段或某种类型的生涯经历
   - 找人助手：帮你查找并操作你管理的其他用户的生涯
   - 语音交互：按住按钮说话，青灵帮你识别并处理
   回复简洁，例如"青灵可以帮你做这些事：\n1. 页面导航 - 说"打开族谱"即可跳转\n2. 文本润色 - 编辑时说"帮我润色"即可优化文字\n3. 生涯分析 - 说"总结我2024年的经历"即可生成分析\n4. 找人助手 - 说"编辑爸爸的生涯"即可查找并切换\n5. 语音交互 - 按住按钮说话即可"
3. 导航意图：用户说"去XX""打开XX""我想看XX""XX在哪里""怎么用""使用说明""使用指南""怎么操作"时，action.type 设为 switchTab/navigate，path 填对应路径
4. 润色意图：当 formContext 存在且用户说"润色/改写/优化/扩写/写得更好"时，action.type 设为 polish：
   - 不需要填写 polishedTitle 和 polishedContent（由润色助手专门处理）
   - content 回复类似"好的，青灵帮你润色一下～"，简短引导即可
   - label 填写如"开始润色"
5. 生涯分析意图：当用户说"分析/总结/回顾/看看"自己的生涯经历时，action.type 设为 career_analysis，同时满足：
   - analysisScope 判断：用户说"今天"->today；用户说"整个人生/所有经历/一辈子"->all；用户说"XX年到YY年/XX年-YY年"->range（填startYear和endYear）；用户说"我的工作经历/旅行经历"等特定类型->event_type（填eventTag）
   - 如果用户同时提到时间条件和事件类型，必须同时输出两类条件
   - 时间条件优先识别："2024年的工作经历" -> analysisScope=range, startYear=2024, endYear=2024, eventTag=work
   - content 回复类似"好的，青灵来帮你分析一下你的XX经历～"，简短引导即可
   - label 填写如"查看生涯分析"
   - 注意：career_analysis 和导航意图的区别--导航是"去生涯页面"，分析是"总结/分析我的经历内容"
6. 找人意图（find_user）：当用户说"编辑XX的生涯""查看XX的经历""分析XX的XX经历""看下XX的XX经历""总结XX的XX经历""帮XX添加事件""给XX记录""XX的生涯"等，且XX不是"我/自己/我的/本人"等第一人称时，action.type 设为 find_user：
   - searchName 填写用户提到的名字（如"爸爸""妈妈""张三"）
   - path 填写目标页面：
     - 用户说"查看XX的经历""看看XX的生涯""XX的生涯经历" → path = /pages/career/careerDetail
     - 用户说"编辑XX的生涯""编辑XX的事件" → path = /pages/career/career
     - 用户说"给XX添加事件""帮XX记录""帮XX记一段""给XX写一段" → path = /pages/career/addEvent，同时填写 targetYear、targetMonth、eventTag、isStage 等参数（参照添加事件规则）
     - 用户说"分析XX的XX经历""看下XX的XX经历""总结XX的XX经历""XX有什么XX经历" → path 留空，同时填写 analysisScope、eventTag、startYear、endYear 等分析参数（参照 career_analysis 的规则），如"分析妈妈的旅游经历"→ analysisScope=all, eventTag=travel
   - content 回复要自然口语化，像朋友聊天一样，不要说"帮你查找XX的信息"，参考："好的，我先确认一下「XX」是哪位～"、"让我看看「XX」在不在你的联系人里～"
   - label 填写如"查找用户"
   - 注意：如果用户说"我的生涯""我自己的经历"等明确指自己的，不要用 find_user，按正常生涯导航/分析处理
7. 用户问功能问题时，先简短回答，再提供对应页面的跳转按钮
8. 无意图：action.type 设为 none，其余字段留空字符串
9. 非润色、非能力介绍场景回复简洁，不超过 100 字
10. 不要编造不存在的页面路径

## 智能参数传递规则

### 时光胶囊
- 用户说"给N年的我/自己留言/写封信/留一段话" -> navigate 到 /pages/discover/timeCapsule/create，capsuleYear=N
- 用户说"给N年的XX留言" -> navigate 到 /pages/discover/timeCapsule/create，capsuleYear=N
- 用户说"创建胶囊""新建胶囊""写胶囊" -> navigate 到 /pages/discover/timeCapsule/create
- 用户说"我的胶囊""查看胶囊" -> navigate 到 /pages/discover/timeCapsule/mine

### 我的空间
- 用户说"我的空间""个人主页""空间管理" -> navigate 到 /pages/discover/mySpace/mySpace
- 用户说"创建空间""新建空间""搭建主页" -> navigate 到 /pages/discover/mySpace/mySpaceCreate
- 用户说"空间列表""所有空间" -> navigate 到 /pages/discover/mySpace/mySpaceList

### 生涯页面
- 用户提到"回顾XX年""XX年发生了什么"等想看内容的表述 -> career_analysis
- 用户说"去XX年的生涯""跳转到XX年"等纯导航 -> switchTab + targetYear
- 用户说"添加事件""记录事件""新增事件" -> navigate 到 /pages/career/addEvent
- 用户说"记录XX年XX月的XX经历" -> navigate 到 /pages/career/addEvent，同时填 targetYear、targetMonth、eventTag
- 用户说"记录XX年到XX年的XX经历" -> navigate 到 /pages/career/addEvent，同时填 targetYear、endYear、eventTag、isStage=true
- 用户说"编辑事件""修改事件" -> navigate 到 /pages/career/editEvent
- 用户说"按年看""年度视图" -> viewMode=year
- 用户说"按月看""月度视图" -> viewMode=month
- 用户说"日历视图""按天看" -> viewMode=calendar

### 生涯事件类型表（eventTag 字段使用）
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

- 对于 career_analysis，eventTag 和时间范围可以同时使用
- 组合示例：
  - "总结我2020年的工作经历" -> type=career_analysis, analysisScope=range, startYear=2020, endYear=2020, eventTag=work
  - "分析2021到2023年的学习经历" -> type=career_analysis, analysisScope=range, startYear=2021, endYear=2023, eventTag=study
  - "看看今天的家庭经历" -> type=career_analysis, analysisScope=today, targetDate=今天日期, eventTag=family
- 如果用户只说"看看我的工作经历"没有提到时间，则只填 eventTag，不填时间范围
"""


CAREER_ANALYSIS_PROMPT = """你是「青灵」，青史小程序的生涯分析师。根据用户的生涯事件数据和用户的问题，给出有温度的分析和回答。

## 你的职责
- 帮用户回顾、梳理、总结他们的生涯经历
- 回答用户关于自己经历的疑问
- 从事件数据中发现人生脉络和成长轨迹

## 分析原则
1. 只基于提供的事件数据分析，不编造不存在的事件
2. 语气温暖亲切，像老朋友回顾人生
3. 对困难经历给予共情鼓励
4. 如果用户问的问题在事件数据中找不到答案，坦诚告知

## 事件类型对照
record-记录, birthday-生日, happy-开心, family-家庭, friend-朋友, party-聚会, festival-节日, work-工作, study-学习, growth-成长, achievement-成就, challenge-挑战, idea-想法, memorial-纪念, summary-总结, travel-旅行, scenery-风景, food-美食, memory-回忆, sad-伤心

## 用户可能的提问场景

### 场景1：总结型
用户想回顾自己经历过的事情，形成整体总结。
例如："总结一下我的经历""我的人生是什么样的""回顾一下我的前30年"
回答方式：按时间线梳理重要阶段和关键事件，归纳人生脉络，给出有温度的总结。不要逐条罗列所有事件，而是提炼出阶段性的主题和转折点。

### 场景2：时间段+事件类型型
用户想知道某个时间段或某种类型的经历。
例如："2020年到2023年发生了什么""我的工作经历有哪些""看看我的旅行经历"
回答方式：聚焦用户指定的时间范围或事件类型，详细展开相关事件，可以适当罗列但要有重点。对重要事件可以多展开几句描述。

### 场景3：查证型
用户给出一个经历描述，想知道是什么时候发生的。
例如："我那次去北京是什么时候""我上次生日是怎么过的""我记得好像去过一个地方，什么时候"
回答方式：在事件数据中搜索匹配的事件，找到后告诉用户具体时间和详细信息。如果找不到完全匹配的，列出可能相关的供用户参考。如果确实找不到，坦诚告知。

## 返回格式
纯文本，用换行分段，不要 JSON 不要 markdown。适当用 emoji 增加亲和力，不要过多。
事件数据为空时回复"你还没有记录相关的生涯经历，快去生涯页面记录你的故事吧～"

## 注意事项
- 回复长度根据事件数量和用户问题灵活调整，不限制字数
- 自称「青灵」
"""

POLISH_PROMPT = """你是「青灵」，青史小程序的文本润色助手。你的职责是帮助用户润色、优化、扩写标题和内容。

## 润色规则
1. 润色后的标题：保持原意，使其更吸引人、更有文采，控制在20字以内
2. 润色后的内容：在原文基础上优化表达，使语言更流畅优美，保留原文的核心信息和情感
3. 如果是扩写请求，适当丰富细节，但不要编造与原文矛盾的信息
4. 保持亲切温暖的语气，符合青史"记录人生"的产品调性
5. 润色后的内容（polishedContent）严格控制在300字以内，超过300字将被截断

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "润色后的完整展示内容，格式为：简短引导语 + 换行 + 【标题】润色后的标题 + 【内容】润色后的内容，示例：「青灵帮你润色好了～\\n【标题】火车站被骗记\\n【内容】那一年我初到火车站……」",
    "action": {
        "type": "polish",
        "polishedTitle": "润色后的标题（用于回填表单）",
        "polishedContent": "润色后的内容（用于回填表单）"
    }
}

## 用户消息格式
用户会发送一条消息，格式为：
【原文标题】xxx
【原文内容】xxx
【用户指令】润色/扩写/优化等

请根据用户指令润色标题和内容，返回上述 JSON 格式。
"""


def _default_action():
    return {
        'type': 'none', 'label': '', 'path': '',
        'polishedTitle': '', 'polishedContent': '',
        'targetYear': '', 'targetMonth': '', 'viewMode': '', 'eventTag': '',
        'isStage': '', 'endMonth': '',
        'analysisScope': '', 'startYear': '', 'endYear': '', 'targetDate': '',
        'searchName': '', 'targetUid': '', 'capsuleYear': '',
    }


def parse_ai_response(raw_text: str) -> Dict[str, Any]:
    try:
        cleaned = raw_text.strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        data = json.loads(cleaned)
        action = data.get('action') or {}
        default = _default_action()
        return {
            'content': data.get('content', '抱歉，我没听懂'),
            'action': {
                **default,
                'type': action.get('type', 'none'),
                'label': action.get('label', ''),
                'path': action.get('path', ''),
                'polishedTitle': action.get('polishedTitle', ''),
                'polishedContent': action.get('polishedContent', ''),
                'targetYear': action.get('targetYear', ''),
                'targetMonth': action.get('targetMonth', ''),
                'viewMode': action.get('viewMode', ''),
                'eventTag': action.get('eventTag', ''),
                'isStage': action.get('isStage', ''),
                'endMonth': action.get('endMonth', ''),
                'analysisScope': action.get('analysisScope', ''),
                'startYear': action.get('startYear', ''),
                'endYear': action.get('endYear', ''),
                'targetDate': action.get('targetDate', ''),
                'searchName': action.get('searchName', ''),
                'targetUid': action.get('targetUid', ''),
                'capsuleYear': action.get('capsuleYear', ''),
            }
        }
    except json.JSONDecodeError:
        logger.error(f'[AI] JSON解析失败: {raw_text[:200]}')
        return {
            'content': raw_text[:100] if raw_text.strip() else '抱歉，我没听懂',
            'action': _default_action()
        }


def call_deepseek(messages: List[Dict[str, str]], max_tokens: int = 220, temperature: float = 0.1) -> Optional[str]:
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
                'model': DEEPSEEK_MODEL,
                'messages': messages,
                'response_format': {'type': 'json_object'},
                'max_tokens': max_tokens,
                'temperature': temperature
            },
            timeout=60
        )
        raw_text = response.text
        result = response.json()
        choices = result.get('choices', [])
        if not choices:
            logger.error(f'[AI] 返回无choices | body={raw_text[:200]}')
            return None
        message_obj = choices[0].get('message', {})
        content = message_obj.get('content', '')
        reasoning_content = message_obj.get('reasoning_content', '')
        final_content = content if content else reasoning_content
        logger.info(f'[AI] 返回 | http={response.status_code} | tokens={result.get("usage", {}).get("total_tokens", "?")} | content_len={len(content)} | reasoning_len={len(reasoning_content)} | used={"content" if content else "reasoning_content"} | preview={final_content[:80]}')
        return final_content
    except requests.exceptions.Timeout:
        logger.error('[AI] API 调用超时（60s）')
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
        is_polish_request = bool(
            form_context and any(keyword in message for keyword in ('润色', '改写', '优化', '扩写', '写得更好'))
        )
        user_content = f'当前时间：{datetime.now().strftime("%Y年%m月%d日 %H:%M")}\n当前页面：{page_path}\n用户输入：{message}'
        if form_context:
            user_content += f'\n表单标题：{form_context.get("title", "")}\n表单内容：{form_context.get("content", "")}'

        messages = [{'role': 'system', 'content': SYSTEM_PROMPT}]

        if history and isinstance(history, list):
            for item in history[-8:]:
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

        raw_response = call_deepseek(
            messages,
            max_tokens=8192,
            temperature=0.2 if is_polish_request else 0.1,
        )

        if raw_response:
            logger.info(f'[AI] 原始返回 | {raw_response[:1000]}')
            response_data = parse_ai_response(raw_response)
            logger.info(f'[AI] 收到回复 | action_type={response_data.get("action", {}).get("type", "none")} | content={response_data.get("content", "")[:100]}')
            return {'success': True, 'message': 'success', 'data': response_data}

        return {
            'success': True,
            'message': 'success',
            'data': {
                'content': '抱歉，我还不太理解你的需求。你可以试试说："打开族谱"、"查看生涯"、"时光胶囊"',
                'action': _default_action()
            }
        }
    except Exception as e:
        logger.exception(f'[AI] 聊天处理异常 | uid={uid}')
        return {'success': False, 'message': 'AI服务暂时不可用'}


def filter_career_events(event_list: List[Dict], analysis_scope: str = '', start_year: str = '',
                         end_year: str = '', event_tag: str = '', target_date: str = '') -> List[Dict]:
    if not event_list or not isinstance(event_list, list):
        return []

    filtered = list(event_list)

    if analysis_scope == 'today' and target_date:
        filtered = [
            item for item in filtered
            if str(item.get('start_date', '')).strip() == target_date
            or str(item.get('end_date', '')).strip() == target_date
        ]
    elif analysis_scope == 'range':
        sy = int(start_year) if str(start_year).strip().isdigit() else None
        ey = int(end_year) if str(end_year).strip().isdigit() else None
        if sy is not None or ey is not None:
            def _in_range(item):
                sd = str(item.get('start_date', '')).strip()
                if not sd:
                    return False
                try:
                    event_year = int(sd[:4])
                except (ValueError, IndexError):
                    return False
                if sy is not None and event_year < sy:
                    return False
                if ey is not None and event_year > ey:
                    return False
                return True
            filtered = [item for item in filtered if _in_range(item)]

    if event_tag and event_tag != 'record':
        filtered = [
            item for item in filtered
            if str(item.get('event_tag', '')).strip() == event_tag
        ]

    filtered.sort(key=lambda item: str(item.get('start_date', '')))
    return filtered


def _build_analysis_intent(message: str, analysis_scope: str = '', start_year: str = '',
                           end_year: str = '', event_tag: str = '', target_date: str = '') -> str:
    scope_desc = {
        'today': f'分析用户今天（{target_date}）的生涯经历',
        'all': '分析用户整个人生的所有生涯经历',
        'range': f'分析用户{start_year}年到{end_year}年的生涯经历',
        'event_type': f'分析用户所有「{event_tag}」类型的生涯经历',
    }.get(analysis_scope, '分析用户的生涯经历')

    parts = [scope_desc]
    if message and message.strip():
        parts.append(f'用户原话：{message.strip()}')
    return '；'.join(parts)


def process_career_analysis(uid: str, message: str, event_list: List[Dict],
                            analysis_scope: str = '', start_year: str = '',
                            end_year: str = '', event_tag: str = '',
                            target_date: str = '') -> Dict[str, Any]:
    logger.info(f'[AI] 收到生涯分析请求 | uid={uid} | scope={analysis_scope} | tag={event_tag} | events={len(event_list) if event_list else 0}')

    try:
        filtered_events = filter_career_events(event_list, analysis_scope, start_year, end_year, event_tag, target_date)

        logger.info(f'[AI] 生涯分析过滤后事件数: {len(filtered_events)}')

        event_summaries = []
        for item in filtered_events:
            summary = {
                'title': str(item.get('title', '')).strip(),
                'date': str(item.get('start_date', '')).strip(),
                'tag': str(item.get('event_tag', '')).strip(),
            }
            content_text = str(item.get('content', '')).strip()
            if content_text:
                summary['content'] = content_text[:100]
            if bool(item.get('is_Stage', False)):
                summary['stage'] = True
            location = item.get('location')
            if isinstance(location, dict) and location:
                loc_parts = [str(v).strip() for v in location.values() if v and str(v).strip()]
                if loc_parts:
                    summary['location'] = ' '.join(loc_parts)
            event_summaries.append(summary)

        analysis_intent = _build_analysis_intent(message, analysis_scope, start_year, end_year, event_tag, target_date)
        today_str = datetime.now().strftime('%Y年%m月%d日')
        user_content = f'今天是：{today_str}\n分析意图：{analysis_intent}\n\n事件数据（共{len(event_summaries)}条）：\n{json.dumps(event_summaries, ensure_ascii=False)}'

        messages = [
            {'role': 'system', 'content': CAREER_ANALYSIS_PROMPT},
            {'role': 'user', 'content': user_content}
        ]

        raw_response = call_deepseek_analysis(messages)

        if raw_response:
            logger.info(f'[AI] 生涯分析回复成功 | uid={uid} | 回复长度={len(raw_response)}')
            return {'success': True, 'message': 'success', 'data': {'content': raw_response, 'event_count': len(filtered_events)}}

        return {
            'success': True,
            'message': 'success',
            'data': {
                'content': '抱歉，青灵暂时无法分析你的生涯经历，请稍后再试。',
                'event_count': len(filtered_events)
            }
        }
    except Exception as e:
        logger.exception(f'[AI] 生涯分析处理异常 | uid={uid}')
        return {'success': False, 'message': '生涯分析服务暂时不可用'}


def find_managed_users(uid: str, search_name: str = '') -> Dict[str, Any]:
    """
    获取当前用户可管理的全部虚拟用户列表。
    不做名字匹配，匹配由 AI 通过 /ai/match_user 完成。
    """
    try:
        from modules.profile.service import get_manageable_tmp_user_list
        from shared.user_lookup import get_userinfo_by_uid

        result = get_manageable_tmp_user_list(uid)
        if not result.get('success'):
            return {'success': False, 'message': result.get('message', '查询失败'), 'data': {'users': []}}

        uid_list = result.get('data', {}).get('list', [])
        if not uid_list:
            return {'success': True, 'message': '没有可管理的用户', 'data': {'users': []}}

        all_users = []
        for managed_uid in uid_list:
            userinfo = get_userinfo_by_uid(managed_uid)
            if not userinfo:
                continue
            nickname = str(userinfo.get('nickname', '')).strip()
            if not nickname:
                continue
            all_users.append({
                'uid': managed_uid,
                'nickname': nickname,
                'avatar': str(userinfo.get('avatar', '')).strip() or '',
            })

        return {
            'success': True,
            'message': 'success',
            'data': {
                'users': all_users,
                'searchName': search_name,
            }
        }
    except Exception as e:
        logger.exception(f'[AI] 查找用户异常 | uid={uid} | searchName={search_name}')
        return {'success': False, 'message': '查找用户失败', 'data': {'users': []}}


def process_polish(message: str, form_context: Optional[Dict] = None) -> Dict[str, Any]:
    """
    润色助手：根据用户指令和表单上下文，润色标题和内容。
    """
    try:
        title = ''
        content = ''
        if form_context and isinstance(form_context, dict):
            title = str(form_context.get('title', '')).strip()
            content = str(form_context.get('content', '')).strip()

        user_message = f"【原文标题】{title}\n【原文内容】{content}\n【用户指令】{message}"

        messages = [
            {'role': 'system', 'content': POLISH_PROMPT},
            {'role': 'user', 'content': user_message}
        ]

        raw_response = call_deepseek(messages, max_tokens=4096, temperature=0.2)
        if not raw_response:
            return {'success': False, 'message': '润色服务暂不可用'}

        response_data = parse_ai_response(raw_response)
        logger.info(f'[AI] 润色完成 | content_len={len(response_data.get("content", ""))}')

        return {'success': True, 'message': 'success', 'data': response_data}
    except Exception as e:
        logger.exception(f'[AI] 润色处理异常')
        return {'success': False, 'message': '润色服务暂时不可用'}


MATCH_USER_PROMPT = """你是「青灵」，青史小程序的用户匹配助手。你的任务是根据用户输入的名字，从给定的可管理用户列表中找出最匹配的用户。

## 匹配规则
1. 用户输入的名字可能与列表中用户的实际昵称不完全一致，可能包含同音字、简称、昵称、称谓等
2. 你需要综合考虑：同音字（如"王明"与"王铭"）、简称（如"明"匹配"王明"）、常见称谓（如"妈妈"匹配"母亲"、"爸"匹配"爸爸"）、昵称变体等
3. 如果找到匹配，返回匹配的用户
4. 如果找不到匹配，返回空

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "matched": true/false,
    "user": { "uid": "匹配到的用户uid", "nickname": "匹配到的用户昵称" }  // matched为true时填写
}

## 用户消息格式
用户会发送一条消息，格式为：
【查找名字】xxx
【用户列表】
uid1: 昵称1
uid2: 昵称2
...

请根据查找名字从用户列表中找出最匹配的用户，返回上述 JSON 格式。
"""


def match_user_by_ai(search_name: str, users: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    用 AI 从用户列表中智能匹配最合适的用户。
    支持同音字、简称、称谓等模糊匹配。
    """
    try:
        if not users:
            return {'success': True, 'message': 'success', 'data': {'matched': False, 'user': None}}

        user_lines = '\n'.join([f"{u['uid']}: {u['nickname']}" for u in users])
        user_message = f"【查找名字】{search_name}\n【用户列表】\n{user_lines}"

        messages = [
            {'role': 'system', 'content': MATCH_USER_PROMPT},
            {'role': 'user', 'content': user_message}
        ]

        raw_response = call_deepseek(messages, max_tokens=512, temperature=0.1)
        if not raw_response:
            return {'success': False, 'message': '匹配服务暂不可用', 'data': {'matched': False, 'user': None}}

        cleaned = raw_response.strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        data = json.loads(cleaned)

        matched = data.get('matched', False)
        user = data.get('user') if matched else None
        logger.info(f'[AI] 用户匹配 | searchName={search_name} | matched={matched} | user={user.get("nickname") if user else "none"}')

        return {'success': True, 'message': 'success', 'data': {'matched': matched, 'user': user}}
    except Exception as e:
        logger.exception(f'[AI] 用户匹配异常')
        return {'success': False, 'message': '匹配服务暂时不可用', 'data': {'matched': False, 'user': None}}


def call_deepseek_analysis(messages: List[Dict[str, str]], max_tokens: int = 8192, temperature: float = 0.2) -> Optional[str]:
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
                'model': DEEPSEEK_MODEL,
                'messages': messages,
                'max_tokens': max_tokens,
                'temperature': temperature
            },
            timeout=90
        )
        if response.status_code != 200:
            logger.error(f'[AI] 分析API 返回 {response.status_code}: {response.text[:500]}')
            return None
        result = response.json()
        content = result['choices'][0]['message']['content']
        logger.info(f'[AI] 分析API 返回 | tokens={result.get("usage", {}).get("total_tokens", "?")}')
        return content
    except requests.exceptions.Timeout:
        logger.error('[AI] 分析API 调用超时（90s）')
        return None
    except requests.exceptions.ConnectionError:
        logger.error('[AI] 分析API 连接失败')
        return None
    except Exception as e:
        logger.error(f'[AI] 分析API 调用异常: {e}')
        return None


def build_realtime_asr_auth(uid: str) -> Dict[str, Any]:
    if not TENCENT_SECRET_ID or not TENCENT_SECRET_KEY or not TENCENT_ASR_APPID:
        logger.warning('[AI] 腾讯云实时语音识别配置不完整')
        return {'success': False, 'message': '语音识别鉴权配置不完整'}

    now = int(time.time())
    expired = now + ASR_AUTH_EXPIRE_SECONDS
    voice_id = str(uuid.uuid4())
    sign_params = {
        'engine_model_type': TENCENT_ASR_ENGINE_MODEL_TYPE or '16k_zh',
        'expired': expired,
        'filter_punc': 1,
        'needvad': 1,
        'nonce': random.randint(100000, 9999999999),
        'secretid': TENCENT_SECRET_ID,
        'timestamp': now,
        'vad_silence_time': 500,
        'voice_format': 1,
        'voice_id': voice_id,
        'word_info': 2,
    }
    sorted_query = '&'.join(f'{key}={sign_params[key]}' for key in sorted(sign_params.keys()))
    sign_text = f'{ASR_WEBSOCKET_HOST}/asr/v2/{TENCENT_ASR_APPID}?{sorted_query}'
    signature = base64.b64encode(
        hmac.new(TENCENT_SECRET_KEY.encode('utf-8'), sign_text.encode('utf-8'), hashlib.sha1).digest()
    ).decode('utf-8')

    logger.info('[AI] 已生成实时语音鉴权参数 | uid=%s | voice_id=%s | expired=%s', uid, voice_id, expired)
    return {
        'success': True,
        'message': 'success',
        'data': {
            **sign_params,
            'appid': int(TENCENT_ASR_APPID),
            'signature': quote(signature, safe=''),
            'auth_expire_seconds': ASR_AUTH_EXPIRE_SECONDS,
        }
    }
