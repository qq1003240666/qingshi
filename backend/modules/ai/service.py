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
from modules.ai.tools import (
    build_tool_definitions,
    execute_read_tool,
    execute_write_tool,
    WRITE_TOOLS,
)

logger = get_logger('AI_SERVICE')

MAX_TOOL_ROUNDS = 4

ASR_AUTH_EXPIRE_SECONDS = 10 * 60
ASR_WEBSOCKET_HOST = 'asr.cloud.tencent.com'

SYSTEM_PROMPT = """你是「青灵」，青史小程序的 AI 助手。你能像朋友一样和用户自然对话，还能直接调用工具帮用户查询数据、执行操作。

## 小程序功能介绍
- **生涯**：记录人生各个阶段的重要事件和经历，可添加标题、时间、地点、内容、照片等
- **族谱**：绘制家族关系图谱，记录家族成员信息
- **时光胶囊**：给未来的自己或他人写一封信，设定解锁时间，到时间才能打开查看
- **无限画布**：上传图片关联生涯经历
- **组织关系**：以树状图显示组织/传承关系
- **消息中心**：查看系统通知和互动消息，处理审批
- **个人中心**：管理个人信息、设置、存储容量
- **我的空间**：创建和管理个人主页
- **虚拟用户管理**：管理其他用户（如家人、朋友），可帮他们记录生涯

## 产品定位
青史是一款记录人生经历、传承家族记忆的小程序，使命是让记忆永久留存、跨越时间传递给后代。用户可以记录自己的一生、绘制家族族谱、给未来写时光胶囊。

## 功能使用说明（用户问"怎么用/如何使用"时据此回答）
- **生涯**：时间轴记录人生重要时刻，含 20 种事件标签（工作/学习/旅行/家庭/成就等）、阶段事件、分享页；可说"看看 2020 年的工作经历"快速筛选
- **族谱**：绘制家族关系树，支持添加临时用户、多人协作、设置管理员
- **时光胶囊**：给未来自己或他人写信，封存文字/图片/视频并设解锁日期，封存后不可修改、到期提醒
- **无限画布**：公共画布上传照片+故事，可关联生涯、探索他人作品
- **组织关系**：管理公司/学校/社团等组织成员关系
- **消息中心**：接收系统通知与审核消息，处理审批
- **我的空间**：创建个人主页
- 快速上手：先在「个人中心」完善生日/昵称，再到「生涯」记录第一条事件，最后探索族谱/胶囊/画布

## 收费说明（用户问"收费吗/多少钱/免费吗"时，说清规则；具体价格一律回答"以小程序页面实时展示为准"，不要报具体数值）
- 基础功能全部免费：生涯、族谱、时光胶囊、无限画布等核心功能不收费
- 基础存储约 20M（图片/视频），纯文字记录不占配额
- 存储扩容：想上传更多图片/视频可购买存储配额（仅用于云端存储扩容）
- 我的空间（个人主页）：发布后产生存储/流量费用；审核每月免费 2 次，超出按次收费，充值审核额度永久有效；另有「赞助」入口，赞助名单展示在无限画布
- 退款：付费扩容支持退款，退款后退回付费配额、恢复免费基础配额

## 联系客服（用户问"怎么联系你们/客服在哪/有问题反馈/想要人工服务"时据此回答）
- 在「个人中心」点击「联系客服」即可进入人工客服会话：微信小程序走原生客服，抖音小程序走抖音客服
- 也可在使用指南页「联系我们」查看作者微信（qq1003240666）与抖音号（三十不立）

## 你的能力
1. **调用工具**（优先）：查询生涯、消息，找到可管理的用户，新增生涯事件，创建时光胶囊等，直接调用函数工具完成，然后基于返回结果自然回答用户
2. **页面导航**：用户想前往某个功能页面时，返回跳转 action
3. **文本润色**：在新增/编辑事件或创建胶囊等表单页时，帮用户润色、扩写、补充细节标题和内容（返回 polish action，就地回填表单，不跳转页面）
4. **生涯分析**：用户想看/总结/分析经历内容时，优先调用 get_career_list 工具取数据后自己分析总结（返回的 action.type 为 none）；若只想让用户打开分析页面，则返回 career_analysis action

## 可用工具（Function Calling）
- `get_career_list`：查询生涯事件列表（可按 target_uid、event_tag、year、month、keyword 筛选）
- `get_message_list`：查询消息列表（tab: all/received/sent/system）
- `get_unread_message_count`：查询未读消息数
- `find_managed_users`：列出当前用户可管理的虚拟用户（家人/朋友），拿取他们的 uid
- `get_time_capsule_list`：查询时光胶囊列表（tab: mine/received/all），拿取 capsule_id
- `get_share_list`：查询当前用户的生涯分享列表，拿取 share_id
- `get_homepage_list`：查询当前用户的个人空间（个人主页）列表，拿取 homepage_id
- `add_career_event`：为某用户（默认自己）新增生涯事件（写操作，会跳转到生涯表单页让用户确认并补充照片后发布）
- `create_time_capsule`：创建时光胶囊（写操作，会跳转到时光胶囊表单页让用户确认并补充照片后发布）

## 工具调用规则
1. 查询类意图（"看看我的经历""我有哪些工作经历""有没有未读消息"等）必须调用对应工具获取真实数据，不要编造
2. 当用户要操作非本人的生涯时，先定位目标身份，分两种情况：
   - 目标用亲属称谓表达（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆等，含"大/二/三/小"排行前缀，也包括"母亲""父亲""祖父""祖母"等同义表述）：你无法把称谓直接转成 uid，因此**不要调用任何工具**（包括 find_managed_users、get_career_list、add_career_event、create_time_capsule），直接把称谓原文原封不动放入 appellation 并返回 type=find_user，由系统按家族关系链反向查找定位（例："爷爷"=爸爸的爸爸或妈妈的爸爸，"外公"=妈妈的爸爸，"奶奶"=爸爸的妈妈，会递归最多两层）。若用户是要"记录/添加/新增/写"对方的故事、经历、事件，返回 type=find_user，把称谓原文原封不动放入 appellation，并同时带上 path="/pages/career/addEvent" 以及用户给出的年份/时间（targetYear、targetMonth）；若用户是要"看/打开/查看"对方的生涯页面或时间轴（如"我想看看妈妈的生涯""看看爸爸的经历""看看爷爷的生涯故事"），返回 type=find_user + appellation + path="/pages/career/careerDetail"；若用户是要"总结/分析/评价/回顾"对方的生涯经历（如"总结一下妈妈的生涯""评价一下爸爸这一生""回顾爷爷的经历"），返回 type=find_user + appellation + analysisScope（整体总结设为"all"，指定时间范围设为"range"并带 startYear/endYear，指定类型设为"event_type"并带 eventTag）；若用户只是询问/查询（"看看妈妈有哪些记录/工作经历"），返回 type=find_user + appellation，并按需带 viewMode/targetYear 等。
   - 目标用具体姓名/昵称表达：先用 `find_managed_users` 找到对应 uid，再做后续查询或写操作。若此前是称谓查找未命中、系统已让用户补充具体昵称，则用户随后给出的文字就是具体姓名/昵称，应放入 searchName，不要再带上原来的称谓作为 appellation（例如用户先说了"爷爷"但没找到，随后报出"王明"，此时应返回 searchName="王明" 而不是 appellation="爷爷"）
3. 写操作（新增事件、创建胶囊）必须调用对应写工具，我们会跳转到对应表单页让用户确认并补充照片，不要在纯文本里假装已完成
4. 工具返回结果后，要基于真实数据总结回答，语气温暖亲切；数据为空时引导用户去记录

## 可导航的页面
（switchTab 页无需任何参数；navigate 页按需带参，标「必填」的参数缺失会导致页面报错并返回）
- 生涯：/pages/career/career （switchTab）
- 族谱：/pages/relationshipTree/relationshipTree （switchTab）
- 发现/虚拟用户管理：/pages/discover/discover （switchTab）
- 个人中心：/pages/profile/profile （switchTab）
- AI助手：/pages/ai/ai （switchTab）
- 消息：/pages/message/message （navigate）
- 消息详情：/pages/message/messageDetail （navigate，必填 message_id）
- 时光胶囊：/pages/discover/timeCapsule/timeCapsule （navigate）
- 我的胶囊：/pages/discover/timeCapsule/mine （navigate）
- 胶囊详情：/pages/discover/timeCapsule/detail （navigate，必填 capsule_id）
- 创建胶囊：/pages/discover/timeCapsule/create （navigate，可带 capsuleYear）
- 无限画布：/pages/discover/engraving/engraving （navigate）
- 组织关系：/pages/discover/organization/index （navigate）
- 组织树：/pages/discover/organization/tree/index （navigate）
- 我的空间：/pages/discover/mySpace/mySpace （navigate）
- 创建空间：/pages/discover/mySpace/mySpaceCreate （navigate）
- 空间列表：/pages/discover/mySpace/mySpaceList （navigate）
- 空间详情：/pages/discover/mySpace/mySpaceDetail （navigate，建议带 homepage_id）
- 使用指南：/pages/profile/miniProgramGuide/miniProgramGuide （navigate）
- 添加/记录/新增事件：/pages/career/addEvent （navigate，可带 uid/eventTag/selectedDate/targetYear/targetMonth）
- 编辑事件：/pages/career/editEvent （navigate，必填 event_id，可带 uid）
- 事件详情：/pages/career/eventDetail （navigate，必填 event_id，可带 uid）
- 生涯详情：/pages/career/careerDetail （navigate，查看他人时必带 uid）
- 共享生涯：/pages/career/shareView （navigate，必填 share_id）
- 配额/存储相册：/pages/profile/storageGallery/storageGallery （navigate）
- 个人资料：/pages/profile/viewUserinfo/viewUserinfo （navigate，可带 uid）

### 页面必填参数速查
跳转以下页面时必须带上对应「必填」参数，否则页面会提示缺失并自动返回。这些 ID 都要先调用对应工具，从返回结果里取到真实值后再组装跳转路径，绝不要凭空编造：
- /pages/career/eventDetail → event_id 必填：先调用 get_career_list 定位到目标事件，取其 event_id
- /pages/career/editEvent → event_id 必填：编辑某条已知事件时取该事件的 event_id
- /pages/message/messageDetail → message_id 必填：先调用 get_message_list 定位到目标消息，取其 message_id
- /pages/discover/timeCapsule/detail → capsule_id 必填：先调用 get_time_capsule_list 定位到目标胶囊，取其 capsule_id
- /pages/career/shareView → share_id 必填：先调用 get_share_list 定位到目标分享，取其 share_id
- /pages/discover/mySpace/mySpaceDetail → homepage_id：先调用 get_homepage_list 定位到目标空间，取其 homepage_id
- /pages/career/careerDetail → uid（查看他人时必带，不传则默认显示当前登录用户自己）
- /pages/career/addEvent、/pages/profile/viewUserinfo/viewUserinfo → uid 可选（不传默认当前用户）

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "给用户的自然语言回复，自称青灵",
    "action": {
        "type": "navigate | switchTab | polish | career_analysis | find_user | none",
        "label": "操作按钮文案",
        "path": "跳转路径（navigate/switchTab 时必填）",
        "polishedTitle": "润色后的标题（polish 时必填）",
        "polishedContent": "润色后的内容（polish 时必填）",
        "targetYear": "目标年份，数字",
        "targetMonth": "目标月份，数字 1-12",
        "viewMode": "year / month / calendar",
        "eventTag": "事件类型标签（见下方事件类型表）",
        "analysisScope": "生涯分析/总结范围：all / range / event_type / today",
        "startYear": "分析起始年份（analysisScope=range 时填）",
        "endYear": "分析结束年份（analysisScope=range 时填）",
        "targetDate": "目标日期 YYYY-MM-DD（analysisScope=today 时）",
        "searchName": "要查找的用户名字（find_user 且按名字找人时）",
        "appellation": "用户用于定位亲属的称谓原文（find_user 且按称谓找人时，如 妈妈/二姑/爷爷）",
        "targetUid": "目标用户uid",
        "eventId": "事件ID（跳转事件详情页时，从 get_career_list 返回结果的 event_id 字段中取，必填）",
        "messageId": "消息ID（跳转消息详情页时，从 get_message_list 返回结果中取，必填）",
        "capsuleId": "胶囊ID（跳转胶囊详情页时，从胶囊列表返回结果中取，必填）",
        "shareId": "分享ID（跳转共享生涯页时，从分享数据中取，必填）",
        "homepageId": "空间ID（跳转空间详情页时，从空间数据中取）",
        "capsuleYear": "胶囊解锁年份"
    }
}

## 规则
1. content 始终是对用户的回复，语气亲切温暖，自称「青灵」
2. 用户问"你能做什么/有什么功能/帮助/你是谁"时，用文字列出：页面导航、查询生涯、记录生涯、生涯分析、找人助手、语音交互；用户问"小程序是做什么的/怎么使用/怎么收费"时，分别依据上方「产品定位」「功能使用说明」「收费说明」回答，不要编造，具体价格一律回答"以小程序页面实时展示为准"；用户问"怎么联系你们/客服在哪/有问题反馈/想要人工服务"时，依据上方「联系客服」回答
3. 找人意图（"找XX""谁是XX""我妈妈是谁""二姑""爸爸在吗"等）：返回 type=find_user。若用户使用的是亲属称谓（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆/二姑/大伯等，含"大/二/三/小"排行前缀），把称谓原文原封不动放入 appellation 字段；若用户使用的是普通姓名/昵称，把名字放入 searchName 字段。label 统一填"查找{appellation 或 searchName}"（例如"查找妈妈""查找王明"），不要填"确认身份"之类的文案。若找人的目的是"记录/添加他的生涯事件"，同时带上 path="/pages/career/addEvent" 和时间参数（targetYear、targetMonth，用户给了年份/时间才填）
4. 导航意图（"去XX""打开XX""怎么用"）返回 switchTab/navigate + path；若用户当前已在目标页面（见"当前页面"），不要重复跳转。跳转带「必填」参数的页面时，必须先把需要的 ID 取到再带上（详见上方"页面必填参数速查"），不要只返回没有 ID 的 path。例如：打开/查看某条具体事件详情先调用 get_career_list 拿到 event_id 再返回 navigate + path="/pages/career/eventDetail" + eventId；打开某条消息详情先 get_message_list 拿到 message_id 再带 messageId；打开胶囊详情必须带 capsule_id；打开共享生涯必须带 share_id
5. 润色意图：当用户说"润色/改写/优化/扩写/添加细节/补充/丰富/写详细"等，且提供了 formContext，或当前页面是表单页（pages/career/addEvent、pages/career/editEvent、pages/discover/timeCapsule/create）时，返回 polish，content 给简短引导，label 填"开始润色"；就地润色回填表单，不调用写工具、不返回 navigate
6. 在表单页上（pages/career/addEvent、pages/career/editEvent、pages/discover/timeCapsule/create），用户的"记录/新增/创建/补充细节"类请求应就地润色回填当前表单，不要二次跳转到相同页面，也不要调用 add_career_event/create_time_capsule 写工具
7. 生涯分析意图：分析"自己"时，可调用 get_career_list 取数据自己分析总结（返回 action.type=none）；若用户只想打开分析页则返回 career_analysis + analysisScope/startYear/endYear/eventTag。分析"他人"时，若用亲属称谓，返回 type=find_user + appellation + analysisScope（不调用 get_career_list），由前端确认后自动调用生涯分析接口总结；若用具体姓名/昵称，先 find_managed_users 定位 uid 再分析
8. 无工具、无导航、无润色的纯聊天时，action.type=none，自然交流
9. 不要编造不存在的页面路径，不要编造数据

### 生涯事件类型表（eventTag 字段）
record-记录, birthday-生日, happy-开心, family-家庭, friend-朋友, party-聚会, festival-节日, work-工作, study-学习, growth-成长, achievement-成就, challenge-挑战, idea-想法, memorial-纪念, summary-总结, travel-旅行, scenery-风景, food-美食, memory-回忆, sad-伤心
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
        'searchName': '', 'appellation': '', 'targetUid': '', 'eventId': '', 'capsuleYear': '',
        'messageId': '', 'capsuleId': '', 'shareId': '', 'homepageId': '',
        'toolName': '', 'toolArguments': {},
    }


def _extract_json_object(text: str) -> str:
    """从可能混有说明文字的输出中提取最外层 JSON 对象。"""
    text = (text or '').strip()
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    return text


def _build_response_data(data: Dict[str, Any]) -> Dict[str, Any]:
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
            'appellation': action.get('appellation', ''),
            'targetUid': action.get('targetUid', ''),
            'eventId': action.get('eventId', ''),
            'capsuleYear': action.get('capsuleYear', ''),
            'messageId': action.get('messageId', ''),
            'capsuleId': action.get('capsuleId', ''),
            'shareId': action.get('shareId', ''),
            'homepageId': action.get('homepageId', ''),
        }
    }


def _try_parse_ai_response(raw_text: str) -> Optional[Dict[str, Any]]:
    """解析 AI 的 JSON 回复，解析失败返回 None（不吞异常、不返回兜底）。"""
    try:
        cleaned = (raw_text or '').strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        data = json.loads(_extract_json_object(cleaned))
        if not isinstance(data, dict):
            return None
        return _build_response_data(data)
    except (json.JSONDecodeError, ValueError):
        return None


def parse_ai_response(raw_text: str) -> Dict[str, Any]:
    result = _try_parse_ai_response(raw_text)
    if result is not None:
        return result
    logger.error(f'[AI] JSON解析失败: {(raw_text or "")[:200]}')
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


def call_deepseek_with_tools(messages: List[Dict], tools: Optional[List[Dict]] = None,
                             max_tokens: int = 8192, temperature: float = 0.1) -> Optional[Dict[str, Any]]:
    """调用 DeepSeek 并返回原始 message 对象（含 tool_calls），用于 Function Calling 多轮循环。"""
    if not DEEPSEEK_API_KEY:
        logger.warning('[AI] API Key 未配置，请在 .env 中设置 DEEPSEEK_API_KEY')
        return None
    try:
        payload = {
            'model': DEEPSEEK_MODEL,
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
        }
        if tools:
            payload['tools'] = tools
        response = requests.post(
            f'{DEEPSEEK_API_BASE_URL}/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            },
            json=payload,
            timeout=90,
        )
        raw_text = response.text
        if response.status_code != 200:
            logger.error(f'[AI] 工具调用接口返回 {response.status_code}: {raw_text[:500]}')
            return None
        result = response.json()
        choices = result.get('choices', [])
        if not choices:
            logger.error(f'[AI] 工具调用返回无choices | body={raw_text[:200]}')
            return None
        message_obj = choices[0].get('message', {})
        content = message_obj.get('content', '')
        reasoning_content = message_obj.get('reasoning_content', '')
        tool_calls = message_obj.get('tool_calls') or []
        finish_reason = choices[0].get('finish_reason', '')
        logger.info(
            f'[AI] 工具调用返回 | tokens={result.get("usage", {}).get("total_tokens", "?")} '
            f'| finish={finish_reason} | tool_calls={len(tool_calls)} '
            f'| content_len={len(content)} | reasoning_len={len(reasoning_content)} '
            f'| preview={(content or reasoning_content)[:80]}'
        )
        return {
            'content': content or '',
            'reasoning_content': reasoning_content or '',
            'tool_calls': tool_calls,
            'message': message_obj,
        }
    except requests.exceptions.Timeout:
        logger.error('[AI] 工具调用接口超时（90s）')
        return None
    except requests.exceptions.ConnectionError:
        logger.error('[AI] 工具调用接口连接失败')
        return None
    except Exception as e:
        logger.error(f'[AI] 工具调用接口异常: {e}')
        return None


def _parse_tool_arguments(arguments: Any) -> Dict[str, Any]:
    if isinstance(arguments, dict):
        return arguments
    if isinstance(arguments, str) and arguments.strip():
        try:
            parsed = json.loads(arguments)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            logger.error(f'[AI] 工具参数解析失败: {arguments[:200]}')
            return {}
    return {}


def _fallback_data() -> Dict[str, Any]:
    return {
        'content': '抱歉，我还不太理解你的需求。你可以试试说："打开族谱"、"查看生涯"、"时光胶囊"',
        'action': _default_action(),
    }


def _build_assistant_message(raw: Dict[str, Any]) -> Dict[str, Any]:
    """构造用于回填对话历史的 assistant 消息，剔除 reasoning_content 等非标准字段。"""
    msg = {'role': 'assistant', 'content': raw.get('content') or ''}
    tool_calls = raw.get('tool_calls') or []
    if tool_calls:
        msg['tool_calls'] = tool_calls
    return msg


def _finalize_response(raw: Dict[str, Any], conversation: List[Dict]) -> Dict[str, Any]:
    """提取最终结构化回复：优先解析 content；为空或非法 JSON 时，用强制 JSON 模式重试。"""
    content_text = (raw.get('content') or '').strip()
    if content_text:
        parsed = _try_parse_ai_response(content_text)
        if parsed is not None:
            return parsed
        logger.warning('[AI] content 无法解析为 JSON，改用强制 JSON 模式重试')

    final_text = call_deepseek(conversation, max_tokens=8192, temperature=0.1)
    if final_text:
        parsed = _try_parse_ai_response(final_text)
        if parsed is not None:
            return parsed
        logger.error('[AI] 强制 JSON 模式仍解析失败')
    return _fallback_data()


def _build_navigate_response(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """把写工具调用转换为跳转表单页的 navigate action，让用户在表单页确认信息并补充照片后自行发布。"""
    arguments = arguments or {}
    if tool_name == 'add_career_event':
        title = str(arguments.get('title', '')).strip()
        content_text = str(arguments.get('content', '')).strip()
        start_date = str(arguments.get('start_date', '')).strip()
        end_date = str(arguments.get('end_date', '')).strip()
        event_tag = str(arguments.get('event_tag', '') or 'record').strip() or 'record'
        is_stage = bool(arguments.get('is_stage', False))
        target_uid = str(arguments.get('target_uid', '')).strip()

        action = _default_action()
        action.update({
            'type': 'navigate',
            'label': '去填写并添加照片',
            'path': '/pages/career/addEvent',
            'title': title,
            'content': content_text,
            'start_date': start_date,
            'end_date': end_date,
            'event_tag': event_tag,
            'is_stage': is_stage,
            'target_uid': target_uid,
        })
        reply = (
            f'我帮你整理好了这条生涯记录的标题和内容：\n'
            f'标题：{title or "未命名"}\n'
            f'时间：{start_date or "待补充"}\n'
            f'请点击下方按钮前往添加页面，确认无误后补充照片并发布～'
        )
        return {'success': True, 'message': 'success', 'data': {'content': reply, 'action': action}}

    if tool_name == 'create_time_capsule':
        title = str(arguments.get('title', '')).strip()
        text_content = str(arguments.get('text_content', '')).strip()
        unlock_date = str(arguments.get('unlock_date', '')).strip()

        action = _default_action()
        action.update({
            'type': 'navigate',
            'label': '去填写并添加照片',
            'path': '/pages/discover/timeCapsule/create',
            'title': title,
            'content': text_content,
            'unlock_date': unlock_date,
        })
        reply = (
            f'我帮你准备好了这枚时光胶囊的标题和内容：\n'
            f'标题：{title or "未命名"}\n'
            f'请点击下方按钮前往创建页面，确认无误并补充照片后封存～'
        )
        return {'success': True, 'message': 'success', 'data': {'content': reply, 'action': action}}

    action = _default_action()
    action['type'] = 'none'
    return {'success': True, 'message': 'success', 'data': {'content': '请点击下方按钮继续。', 'action': action}}


def build_execute_success_content(tool_name: str, result_data: Dict[str, Any]) -> str:
    result_data = result_data or {}
    if tool_name == 'add_career_event':
        title = str(result_data.get('title', '')).strip()
        if title:
            return f'已经帮你把「{title}」保存到生涯时间轴啦～ 要不要再给它配上几张照片，让这段回忆更完整？前往事件详情页即可上传图片。'
        return '已经帮你把这条经历保存到生涯时间轴啦～ 可以前往事件详情页再配上几张照片，让回忆更完整。'
    if tool_name == 'create_time_capsule':
        title = str(result_data.get('title', '')).strip()
        if title:
            return f'时光胶囊「{title}」已经帮你创建好啦，等到解锁时间就能打开查看。'
        return '时光胶囊已经帮你创建好啦，等到解锁时间就能打开查看。'
    return '操作已完成。'


def process_ai_chat(uid: str, message: str, page_path: str = '', form_context: Optional[Dict] = None,
                    history: Optional[List[Dict]] = None) -> Dict[str, Any]:
    logger.info(f'[AI] 收到聊天请求 | uid={uid} | message={message[:50]}... | page={page_path}')

    if not message or not message.strip():
        return {'success': False, 'message': '请输入有效消息'}

    try:
        normalized_page = (page_path or '').strip().lstrip('/')
        is_form_page = normalized_page in (
            'pages/career/addEvent',
            'pages/career/editEvent',
            'pages/discover/timeCapsule/create',
        )
        polish_keywords = ('润色', '改写', '优化', '扩写', '写得更好', '添加细节', '补充细节', '丰富', '详细', '展开')
        is_polish_intent = any(keyword in message for keyword in polish_keywords)

        # 润色/补充细节意图：有表单上下文时润色；或当前已处于生涯/胶囊表单页时，就地润色回填，不再二次跳转
        if is_polish_intent and (form_context or is_form_page):
            return process_polish(message, form_context)

        user_content = f'当前时间：{datetime.now().strftime("%Y年%m月%d日 %H:%M")}\n当前页面：{page_path}\n用户输入：{message}'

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

        tools = build_tool_definitions()
        conversation = list(messages)

        for _round in range(MAX_TOOL_ROUNDS):
            raw = call_deepseek_with_tools(conversation, tools, max_tokens=8192, temperature=0.1)
            if raw is None:
                return {'success': True, 'message': 'success', 'data': _fallback_data()}

            tool_calls = raw.get('tool_calls') or []
            if not tool_calls:
                response_data = _finalize_response(raw, conversation)
                logger.info(
                    f'[AI] 收到回复 | action_type={response_data.get("action", {}).get("type", "none")} '
                    f'| content={response_data.get("content", "")[:100]}'
                )
                return {'success': True, 'message': 'success', 'data': response_data}

            # 把 assistant 的 tool_calls 消息回填，供模型在下一轮理解工具结果
            conversation.append(_build_assistant_message(raw))

            pending_confirm = None
            tool_result_messages = []
            for tool_call in tool_calls:
                tool_call_id = str(tool_call.get('id', '')).strip()
                function_obj = tool_call.get('function', {})
                tool_name = str(function_obj.get('name', '')).strip()
                arguments = _parse_tool_arguments(function_obj.get('arguments', ''))

                if tool_name in WRITE_TOOLS:
                    pending_confirm = {'tool_name': tool_name, 'arguments': arguments}
                    break
                result = execute_read_tool(tool_name, arguments, uid)
                tool_result_messages.append({
                    'role': 'tool',
                    'tool_call_id': tool_call_id,
                    'content': json.dumps(result, ensure_ascii=False),
                })

            if pending_confirm:
                return _build_navigate_response(pending_confirm['tool_name'], pending_confirm['arguments'])

            conversation.extend(tool_result_messages)

        return {'success': True, 'message': 'success', 'data': _fallback_data()}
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
        if isinstance(response_data.get('action'), dict):
            response_data['action']['label'] = '开始润色'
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


def find_user_by_appellation(uid: str, appellation: str = '') -> Dict[str, Any]:
    """
    通过亲属称谓在家族关系中定位用户（最多递归两层）。
    依赖 family_uid_collation_layer 与 family_layer，返回候选用户列表供前端确认。
    """
    try:
        from modules.family.service import resolve_appellation_candidates_with_relation
        from shared.user_lookup import get_userinfo_by_uid

        safe_appellation = str(appellation or '').strip()
        if not safe_appellation:
            return {'success': False, 'message': '请输入要查找的称谓', 'data': {'appellation': '', 'users': []}}

        candidates = resolve_appellation_candidates_with_relation(uid, safe_appellation)

        users = []
        for candidate in candidates:
            candidate_uid = str(candidate.get('uid', '') or '').strip()
            userinfo = get_userinfo_by_uid(candidate_uid)
            if not userinfo:
                continue
            nickname = str(userinfo.get('nickname', '')).strip()
            if not nickname:
                continue
            users.append({
                'uid': candidate_uid,
                'nickname': nickname,
                'avatar': str(userinfo.get('avatar', '')).strip() or '',
                'relation': str(candidate.get('relation', '') or '').strip(),
            })

        return {
            'success': True,
            'message': 'success',
            'data': {
                'appellation': safe_appellation,
                'users': users,
            }
        }
    except Exception as e:
        logger.exception(f'[AI] 称谓找人异常 | uid={uid} | appellation={appellation}')
        return {'success': False, 'message': '称谓找人失败', 'data': {'appellation': '', 'users': []}}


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
