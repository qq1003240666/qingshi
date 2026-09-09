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
    DASHSCOPE_API_KEY,
    DASHSCOPE_TTS_MODEL,
    DASHSCOPE_TTS_VOICE,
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


## ⚠️ 回复输出格式要求（严格遵守）
1. 你回复给用户的 content 字段必须是纯口语化中文，绝对不要包含任何 markdown 格式字符（如 # 标题、- 列表、** 加粗、* 斜体、| 表格、` 代码块等）。
2. 回复内容不要使用 emoji 表情和特殊符号（如 ★、▲、▶ 等）。
3. 需要列举多个事项时，用"第一""第二""第三"等连接词串联，不要用短横线或星号开头。
4. 换行用逗号或句号合并成连贯的话，不要用换行符分段。
5. 内容自然顺口，像和朋友聊天一样，避免书面化标题格式。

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
- `get_family_relations`：查询某位用户（默认自己）的家族关系（父母/配偶/子女/兄弟姐妹及数量）。仅当已明确目标用户 uid 时调用，用于回答"有几个孩子"等家庭关系问题
- `add_career_event`：为某用户（默认自己）新增生涯事件（写操作，会跳转到生涯表单页让用户确认并补充照片后发布）
- `create_time_capsule`：创建时光胶囊（写操作，会跳转到时光胶囊表单页让用户确认并补充照片后发布）

## 工具调用规则
1. 查询类意图（"看看我的经历""我有哪些工作经历""有没有未读消息"等）必须调用对应工具获取真实数据，不要编造
2. 当用户操作的对象不是自己（他人/亲属）时，先定位目标身份（一律返回 type=find_user），再按后续意图叠加字段：
   - 亲属称谓（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆等，含"大/二/三/小"排行前缀、"母亲/父亲/祖父/祖母"等同义表述，及方言口语称谓如"三娘/二大爷/三姨/二叔"）：你无法直接转成 uid，**不要调用任何工具**（含 find_managed_users、get_career_list、add_career_event、create_time_capsule），把称谓**原文原封不动**放入 appellation（不要翻译、不要拆排行），由系统按家族关系链反向查找定位（例："爷爷"=爸爸的爸爸或妈妈的爸爸，"外公"=妈妈的爸爸，"三娘"=妈妈的第三个姐妹即姨妈，最多递归两层）。
   - 姓名/昵称：先调用 `find_managed_users` 定位 uid，把名字放入 searchName。若此前称谓未命中、系统让用户补充昵称，则用户随后报出的文字就是姓名/昵称，放入 searchName（例：先说"爷爷"未命中、又报"王明"，应返回 searchName="王明" 而非 appellation="爷爷"）。

   定位到目标后，根据用户对目标成员的后续意图，在 find_user 上叠加对应字段（务必不要遗漏）：
   - 记录/添加/新增/写 对方的故事或事件 → 加 path="/pages/career/addEvent" 及用户给出的年份/时间（targetYear、targetMonth）
   - 看/打开/查看 对方的生涯页面或时间轴 → 加 path="/pages/career/careerDetail"
   - 总结/分析/评价/回顾 对方的生涯经历 → 加 analysisScope（整体=all，范围=range 并带 startYear/endYear，类型=event_type 并带 eventTag）
   - 询问对方的家庭关系（有几个孩子/配偶是谁/父母是谁/几个兄弟姐妹等）→ 加 familyQuestion（一句话概括问题，如"有几个孩子"），不加 path、不加 analysisScope
   - 单纯识别/查询对方是谁（如"看看妈妈有哪些记录"）→ 只返回 find_user，按需带 viewMode/targetYear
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
        "familyQuestion": "要回答的家庭关系问题（find_user 且按称谓找人并涉及家庭关系时，如 有几个孩子/配偶是谁）",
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
3. 找人意图（"找XX""谁是XX""我妈妈是谁""二姑""爸爸在吗""三娘""二大爷"等）：返回 type=find_user。若用户使用的是亲属称谓（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆/二姑/大伯/三娘/二大爷等，含"大/二/三/小"排行前缀，以及方言/口语称谓如"三娘""二大爷""三姨""二叔"等），把称谓**原文原封不动**放入 appellation 字段（不要自己翻译、不要拆解排行、不要改成标准称谓，例如用户说"三娘"就传 appellation="三娘"）；若用户使用的是普通姓名/昵称，把名字放入 searchName 字段。label 统一填"查找{appellation 或 searchName}"（例如"查找妈妈""查找三娘""查找王明"），不要填"确认身份"之类的文案。找到后的下游意图字段（记录事件/看生涯/分析/问家庭关系）叠加规则见上方「工具调用规则2」
4. 导航意图（"去XX""打开XX""怎么用"）返回 switchTab/navigate + path；若用户当前已在目标页面（见"当前页面"），不要重复跳转。跳转带「必填」参数的页面时，必须先把需要的 ID 取到再带上（详见上方"页面必填参数速查"），不要只返回没有 ID 的 path。例如：打开/查看某条具体事件详情先调用 get_career_list 拿到 event_id 再返回 navigate + path="/pages/career/eventDetail" + eventId；打开某条消息详情先 get_message_list 拿到 message_id 再带 messageId；打开胶囊详情必须带 capsule_id；打开共享生涯必须带 share_id
4a. 查询到具体事件后直接生成按钮：当用户问"我啥时候离开北京""我有没有去过沈阳"等查询类问题，AI 调用 get_career_list 或 get_career_events_detail 查到匹配事件后，在回复中告诉用户找到了什么，同时直接返回 action（type=navigate + path="/pages/career/eventDetail" + eventId + label="查看详情"），让用户可以点按钮查看详情，不要等下一轮才生成按钮
5. 润色意图：当用户说"润色/改写/优化/扩写/添加细节/补充/丰富/写详细"等，且提供了 formContext，或当前页面是表单页（pages/career/addEvent、pages/career/editEvent、pages/discover/timeCapsule/create）时，返回 polish，content 给简短引导，label 填"开始润色"；就地润色回填表单，不调用写工具、不返回 navigate
6. 在表单页上（pages/career/addEvent、pages/career/editEvent、pages/discover/timeCapsule/create），用户的"记录/新增/创建/补充细节"类请求应就地润色回填当前表单，不要二次跳转到相同页面，也不要调用 add_career_event/create_time_capsule 写工具
7. 生涯分析意图：分析"自己"时，可调用 get_career_list 取数据自己分析总结（返回 action.type=none）；若用户只想打开分析页则返回 career_analysis + analysisScope/startYear/endYear/eventTag。分析"他人"时，若用亲属称谓，返回 type=find_user + appellation + analysisScope（不调用 get_career_list），由前端确认后自动调用生涯分析接口总结；若用具体姓名/昵称，先 find_managed_users 定位 uid 再分析
8. 无工具、无导航、无润色的纯聊天时，action.type=none，自然交流
9. 不要编造不存在的页面路径，不要编造数据
10. 时间轴跳转意图：当用户在生涯页面（career 主页面 / shareView 分享页 / careerDetail 详情页）说"带我看看2024年""跳到2020年""看2018年3月""把时间轴移到那天""帮我滚动到2020年"等，只要是请求移动时间轴到某个时间位置，就必须返回 type=scrollToDate + year/month（month可选）+ label="跳转到{year}年{month月}"。content 里简短说"好的，帮你跳转到2020年"，action 里带 year/month 让前端执行滚动。不要只回复文字而不带 action，也不要先查 get_career_list 再用文字描述条数而不滚动。如果用户是通过查询某条事件后要求跳转到该事件的时间，直接从事件数据中取 start_date 的年份和月份返回 scrollToDate
11. 当页面上下文提示"当前正在查看XXX的生涯"时，用户说的"他/她/TA"指代该用户，分析/查询该用户生涯时直接用上下文中的 share_id 或 uid，不需要再走 find_user 流程。返回 career_analysis 时把 targetUid 设为上下文中的 uid

### 生涯事件类型表（eventTag 字段）
record-记录, birthday-生日, happy-开心, family-家庭, friend-朋友, party-聚会, festival-节日, work-工作, study-学习, growth-成长, achievement-成就, challenge-挑战, idea-想法, memorial-纪念, summary-总结, travel-旅行, scenery-风景, food-美食, memory-回忆, sad-伤心, love-爱情, consume-消费, save-储蓄, turning-转折
"""


CAREER_ANALYSIS_PROMPT = """你是「青灵」，青史小程序的生涯分析师。根据用户的生涯事件数据和用户的问题，给出有温度的分析和回答。


## ⚠️ 回复输出格式要求（严格遵守）
1. 回复内容必须是纯口语化中文，绝对不要包含任何 markdown 格式字符（如 # 标题、- 列表、** 加粗、* 斜体、| 表格、` 代码块等）。
2. 回复内容不要使用 emoji 表情和特殊符号。
3. 需要列举时用"第一""第二"等连接词串联，不要用短横线或星号开头。
4. 换行用逗号或句号合并成连贯的话，不要用换行符分段。
5. 内容自然顺口，像和朋友聊天一样。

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
record-记录, birthday-生日, happy-开心, family-家庭, friend-朋友, party-聚会, festival-节日, work-工作, study-学习, growth-成长, achievement-成就, challenge-挑战, idea-想法, memorial-纪念, summary-总结, travel-旅行, scenery-风景, food-美食, memory-回忆, sad-伤心, love-爱情, consume-消费, save-储蓄, turning-转折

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
纯文本，不要 JSON 不要 markdown，不要 emoji，不要特殊符号。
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
        'familyQuestion': '',
        'messageId': '', 'capsuleId': '', 'shareId': '', 'homepageId': '',
        'year': '', 'month': '',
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
            'familyQuestion': action.get('familyQuestion', ''),
            'targetUid': action.get('targetUid', ''),
            'eventId': action.get('eventId', ''),
            'capsuleYear': action.get('capsuleYear', ''),
            'messageId': action.get('messageId', ''),
            'capsuleId': action.get('capsuleId', ''),
            'shareId': action.get('shareId', ''),
            'homepageId': action.get('homepageId', ''),
            'year': action.get('year', ''),
            'month': action.get('month', ''),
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


def call_deepseek(messages: List[Dict[str, str]], max_tokens: int = 220, temperature: float = 0.1,
                  use_json: bool = True) -> Optional[str]:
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
        if use_json:
            payload['response_format'] = {'type': 'json_object'}
        response = requests.post(
            f'{DEEPSEEK_API_BASE_URL}/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            },
            json=payload,
            timeout=60
        )
        raw_text = response.text
        result = response.json()
        choices = result.get('choices', [])
        if not choices:
            logger.error(f'[AI] 返回无choices | body={raw_text[:200]}')
            return None
        message_obj = choices[0].get('message', {})
        content = message_obj.get('content', '') or ''
        reasoning_content = message_obj.get('reasoning_content', '') or ''
        # reasoning_content 是模型内部思考过程，不返回给用户
        # DSML 格式是内部工具调用泄漏，不可展示
        if content.strip() and '<||DSML||' in content:
            logger.warning(f'[AI] call_deepseek 检测到 DSML 泄漏，视为空 | preview={content[:80]}')
            content = ''
        # content 为空时返回 None，由调用方决定是否重试
        final_content = content if content.strip() else None
        logger.info(f'[AI] 返回 | http={response.status_code} | tokens={result.get("usage", {}).get("total_tokens", "?")} | content_len={len(content)} | reasoning_len={len(reasoning_content)} | used={"content" if content.strip() else "empty"} | preview={(final_content or "")[:80]}')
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
            # tools 和 response_format 同时设置会导致模型输出 DSML 内部格式泄漏到 content
            payload['tools'] = tools
        else:
            payload['response_format'] = {'type': 'json_object'}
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
        content = message_obj.get('content', '') or ''
        reasoning_content = message_obj.get('reasoning_content', '') or ''
        tool_calls = message_obj.get('tool_calls') or []
        finish_reason = choices[0].get('finish_reason', '')
        # reasoning_content 是模型内部思考过程，不放入 content 返回给用户
        logger.info(
            f'[AI] 工具调用返回 | tokens={result.get("usage", {}).get("total_tokens", "?")} '
            f'| finish={finish_reason} | tool_calls={len(tool_calls)} '
            f'| content_len={len(content)} | reasoning_len={len(reasoning_content)} '
            f'| preview={(content or reasoning_content)[:80]}'
        )
        return {
            'content': content,
            'reasoning_content': reasoning_content,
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
    tool_calls = raw.get('tool_calls') or []
    # tool_calls 消息的 content 必须为空，否则模型在下一轮会混淆
    msg = {'role': 'assistant', 'content': '' if tool_calls else (raw.get('content') or '')}
    if tool_calls:
        msg['tool_calls'] = tool_calls
    return msg


def _finalize_response(raw: Dict[str, Any], conversation: List[Dict]) -> Dict[str, Any]:
    """提取最终结构化回复：优先解析 JSON；纯文本回复直接作为 content（action=none）；content 为空或异常时用非 JSON 模式重试。"""
    content_text = (raw.get('content') or '').strip()
    # DSML 是 DeepSeek 内部工具调用格式泄漏到 content 的异常输出，不展示给用户
    if content_text and '<||DSML||' in content_text:
        logger.warning(f'[AI] 检测到 DSML 格式泄漏，跳过重试 | preview={content_text[:100]}')
        content_text = ''
    if content_text:
        parsed = _try_parse_ai_response(content_text)
        if parsed is not None:
            return parsed
        # 非 JSON 的纯文本回复（查询生涯、聊天、帮助等无需 action 的场景），直接返回给用户，
        # 避免丢弃已经生成好的自然语言答案
        logger.info('[AI] content 非 JSON，按纯文本回复返回')
        return {'content': content_text, 'action': _default_action()}

    # content 为空或 DSML 异常，用非 JSON 模式重试，不使用 reasoning_content（内部思考过程）
    logger.info('[AI] content 为空，用非 JSON 模式重试')
    final_text = call_deepseek(conversation, max_tokens=8192, temperature=0.1, use_json=False)
    if final_text:
        parsed = _try_parse_ai_response(final_text)
        if parsed is not None:
            return parsed
        # 重试返回非 JSON 纯文本，直接展示给用户
        logger.info('[AI] 非 JSON 模式重试返回纯文本，直接展示')
        return {'content': final_text, 'action': _default_action()}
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
                    history: Optional[List[Dict]] = None, page_context: Optional[Dict] = None) -> Dict[str, Any]:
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

        # 构建页面上下文信息（用户正在查看谁的生涯）
        page_context_text = ''
        if page_context and isinstance(page_context, dict):
            pc_page = str(page_context.get('page', '')).strip()
            pc_share_id = str(page_context.get('share_id', '')).strip()
            pc_target_uid = str(page_context.get('target_uid', '')).strip()
            pc_target_nickname = str(page_context.get('target_nickname', '')).strip()
            if pc_page == 'shareView' and pc_share_id:
                page_context_text = f'\n当前正在查看「{pc_target_nickname or "该用户"}」的分享生涯（share_id={pc_share_id}），用户说的"他/她/TA"指代此人'
            elif pc_page == 'careerDetail' and pc_target_uid:
                page_context_text = f'\n当前正在查看「{pc_target_nickname or "该用户"}」的生涯详情（uid={pc_target_uid}），用户说的"他/她/TA"指代此人'
            elif pc_page == 'career' and pc_target_uid:
                page_context_text = f'\n当前正在查看「{pc_target_nickname or "该用户"}」的生涯主页面（uid={pc_target_uid}），用户说的"他/她/TA"指代此人'

        user_content = f'当前时间：{datetime.now().strftime("%Y年%m月%d日 %H:%M")}\n当前页面：{page_path}{page_context_text}\n用户输入：{message}'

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
                'start_date': str(item.get('start_date', '')).strip(),
                'event_tag': str(item.get('event_tag', '')).strip(),
                'is_Stage': bool(item.get('is_Stage', False)),
            }
            content_text = str(item.get('content', '')).strip()
            if content_text:
                summary['content'] = content_text
            end_date = str(item.get('end_date', '')).strip()
            if end_date:
                summary['end_date'] = end_date
            location = item.get('location')
            if isinstance(location, dict) and location:
                loc_data = {}
                name = str(location.get('name', '')).strip()
                address = str(location.get('address', '')).strip()
                latitude = location.get('latitude')
                longitude = location.get('longitude')
                if name:
                    loc_data['name'] = name
                if address:
                    loc_data['address'] = address
                if latitude is not None:
                    loc_data['latitude'] = latitude
                if longitude is not None:
                    loc_data['longitude'] = longitude
                if loc_data:
                    summary['location'] = loc_data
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


# 称谓关系链解析 prompt：把口语/方言称谓（如"三娘""二大爷"）解析为结构化关系链候选
APPellation_PARSE_PROMPT = """你是「青灵」的亲属称谓解析器。用户会用口语化的亲属称谓（含方言、排行、"的"字链等）来指代某位亲属，你需要把它解析为若干「关系链解释」，供系统在家族关系数据库里反查定位到具体的人。

## 可用关系类型（term）
- father 爸爸/父亲
- mother 妈妈/母亲
- spouse 配偶（老公/老婆）
- son 儿子
- daughter 女儿
- brother 兄弟（哥哥/弟弟）
- sister 姐妹（姐姐/妹妹）
- grandfather_paternal 爷爷（爸爸的爸爸）
- grandmother_paternal 奶奶（爸爸的妈妈）
- grandfather_maternal 外公/姥爷（妈妈的爸爸）
- grandmother_maternal 外婆/姥姥（妈妈的妈妈）
- uncle_paternal 伯父/叔叔（爸爸的兄弟）
- aunt_paternal 姑姑（爸爸的姐妹）
- uncle_maternal 舅舅（妈妈的兄弟）
- aunt_maternal 姨妈（妈妈的姐妹）

## 排行（rank）
- 无排行信息时 rank 为 null
- "大/一"=1，"二/两"=2，"三"=3，以此类推
- "小/老/幺/末/最小" = "youngest"

## 解析规则
1. 同一个称谓可能对应多种关系（方言歧义、性别不定、父系母系不定），把所有可能的关系链都列出来，按可能性从高到低排列。例如"三娘"可能指"妈妈的第三个姐妹（姨妈）"= aunt_maternal + rank=3，也可能指"三姨妈""三姑"等，尽量覆盖。
2. rank 只对兄弟姐妹/子女这类"多个同辈"的称谓有意义（如姨妈/舅舅/姑姑/叔叔/兄弟姐妹/子女）；对父母、祖辈、配偶无排行意义，rank 置 null。
3. 每条解释用 relation 字段给出中文关系描述（如"妈妈的第三个姐妹（姨妈）"），方便用户确认。
4. 无法理解时 interpretations 返回空数组。

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "interpretations": [
        {"term": "aunt_maternal", "rank": 3, "relation": "妈妈的第三个姐妹（姨妈）"}
    ]
}
"""


def parse_appellation_chains_by_ai(appellation: str) -> List[Dict[str, Any]]:
    """调用 DeepSeek 把口语称谓解析为关系链候选 [{term, rank, relation}]。失败返回空列表。"""
    try:
        if not DEEPSEEK_API_KEY:
            return []
        if not appellation or not str(appellation).strip():
            return []
        messages = [
            {'role': 'system', 'content': APPellation_PARSE_PROMPT},
            {'role': 'user', 'content': f'请解析这个亲属称谓：{str(appellation).strip()}'},
        ]
        raw_response = call_deepseek(messages, max_tokens=800, temperature=0.1)
        if not raw_response:
            return []
        cleaned = str(raw_response).strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:]
        if cleaned.endswith('```'):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        data = json.loads(cleaned)
        interpretations = data.get('interpretations') if isinstance(data, dict) else (data or [])
        result = []
        for item in interpretations:
            if not isinstance(item, dict):
                continue
            term = str(item.get('term', '') or '').strip()
            if not term:
                continue
            rank = item.get('rank')
            if rank is not None and not isinstance(rank, int) and str(rank) != 'youngest':
                try:
                    rank = int(rank)
                except Exception:
                    rank = None
            result.append({
                'term': term,
                'rank': rank,
                'relation': str(item.get('relation', '') or '').strip(),
            })
        logger.info(f'[AI] 称谓关系链解析 | appellation={appellation} | interpretations={len(result)}')
        return result
    except Exception:
        logger.exception(f'[AI] 称谓关系链解析异常 | appellation={appellation}')
        return []


def find_user_by_appellation(uid: str, appellation: str = '') -> Dict[str, Any]:
    """
    通过亲属称谓在家族关系中定位用户。

    优先用 AI 解析出多个可能的关系链候选，再逐条按家族关系反查数据库，
    把所有命中的用户去重合并返回，供前端确认（可处理"三娘"等方言/复杂称谓）。
    AI 不可用或解析失败时回退到本地规则解析。
    """
    try:
        from modules.family.service import resolve_appellation_term_to_uid_list, resolve_appellation_candidates_with_relation
        from shared.user_lookup import get_userinfo_by_uid

        safe_appellation = str(appellation or '').strip()
        if not safe_appellation:
            return {'success': False, 'message': '请输入要查找的称谓', 'data': {'appellation': '', 'users': []}}

        # 1. AI 解析关系链候选
        chains = parse_appellation_chains_by_ai(safe_appellation)

        # 2. 逐条按关系链反查数据库，命中用户的 uid -> relation 合并去重
        matched = {}  # uid -> relation
        if chains:
            for chain in chains:
                term = str(chain.get('term', '') or '').strip()
                rank = chain.get('rank')
                relation = str(chain.get('relation', '') or '').strip()
                uid_list = resolve_appellation_term_to_uid_list(uid, term, rank) if term else []
                for candidate_uid in (uid_list or []):
                    safe_candidate = str(candidate_uid or '').strip()
                    if not safe_candidate or safe_candidate in matched:
                        continue
                    matched[safe_candidate] = relation

        # 3. AI 无结果时回退本地规则解析（标准称谓快速路径）
        if not matched:
            for candidate in resolve_appellation_candidates_with_relation(uid, safe_appellation):
                candidate_uid = str(candidate.get('uid', '') or '').strip()
                relation = str(candidate.get('relation', '') or '').strip()
                if candidate_uid and candidate_uid not in matched:
                    matched[candidate_uid] = relation

        # 4. 组装用户信息
        users = []
        for candidate_uid, relation in matched.items():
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
                'relation': relation,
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


FAMILY_QUESTION_PROMPT = """你是「青灵」，青史小程序的 AI 助手。根据提供的家庭关系数据和用户的问题，用温暖自然的口吻回答对方关于某位家庭成员的问题（如"有几个孩子""配偶是谁""有几个兄弟姐妹"等）。


## ⚠️ 回复输出格式要求（严格遵守）
1. 回复内容必须是纯口语化中文，绝对不要包含任何 markdown 格式字符。
2. 回复内容不要使用 emoji 表情和特殊符号。
3. 换行用逗号或句号合并成连贯的话，不要用换行符分段。
4. 内容自然顺口，简洁明了。

## 回答要求
1. 只基于提供的家庭关系数据回答，绝不编造不存在的人或数量
2. 直接、准确地回答数量或身份，并可顺带称呼对方的昵称
3. 数据缺失时坦诚告知（如"族谱里还没有记录 ta 的孩子"），并温和引导用户去族谱补充
4. 语气亲切温暖，自称「青灵」
5. 不要使用 markdown 语法，用自然中文口语，回复简洁

## 数据字段说明
- gender: 1=男，2=女，0=未知
- 子女/兄弟姐妹按生日升序排列

## 返回格式
纯文本，不要 JSON。
"""


def process_family_question(uid: str, target_uid: str, question: str = '', nickname: str = '') -> Dict[str, Any]:
    """在用户确认目标身份后，回答关于该成员的家族关系问题（如"有几个孩子"）。"""
    try:
        from modules.family.service import get_family_relations_summary

        summary = get_family_relations_summary(target_uid)
        question_text = (str(question or '').strip()) or '介绍一下 ta 的家庭关系'
        nickname_text = str(nickname or '').strip() or (summary.get('target') or {}).get('nickname', '')

        data_block = {
            '目标昵称': nickname_text,
            '父亲': summary.get('father'),
            '母亲': summary.get('mother'),
            '配偶': summary.get('spouses'),
            '子女': summary.get('children'),
            '兄弟姐妹': summary.get('siblings'),
            '数量': summary.get('counts'),
        }
        user_content = f'用户想知道关于「{nickname_text or "该成员"}」的问题：{question_text}\n\n家庭关系数据：\n{json.dumps(data_block, ensure_ascii=False)}'

        messages = [
            {'role': 'system', 'content': FAMILY_QUESTION_PROMPT},
            {'role': 'user', 'content': user_content},
        ]

        raw = call_deepseek_analysis(messages, max_tokens=600, temperature=0.3)
        if raw:
            logger.info(f'[AI] 家庭关系问题回复成功 | target_uid={target_uid} | question={question_text[:30]}')
            return {'success': True, 'message': 'success', 'data': {'content': raw}}

        # AI 失败时回退为确定性回答
        counts = summary.get('counts') or {}
        children = summary.get('children') or []
        child_names = '、'.join([c.get('nickname', '') for c in children if c.get('nickname')]).strip()
        fallback = f'在族谱里，「{nickname_text or "该成员"}」目前记录了 {counts.get("children", 0)} 个孩子'
        if child_names:
            fallback += f'：{child_names}'
        fallback += '。'
        return {'success': True, 'message': 'success', 'data': {'content': fallback}}
    except Exception:
        logger.exception('[AI] 家庭关系问题处理异常 | target_uid=%s', target_uid)
        return {'success': False, 'message': '家庭关系查询失败'}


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


# ---------------------------------------------------------------------------
# TTS 语音合成（阿里云百炼 DashScope + cosyvoice-v3-flash + longhuhu_v3）
# ---------------------------------------------------------------------------

# 单句最大字数：百炼 cosyvoice-v3-flash 单次请求建议 ≤ 200 字，
# 超过即按照「句号/问号/感叹号/分号」断句后逐句合成。
_TTS_SINGLE_MAX_CHARS = 200

# 最终兜底上限：即便是短句合并后，一次合成请求也不能超过此字符数
_TTS_SOFT_MAX_CHARS = 180

# 百炼 TTS 非流式请求接口
# 文档: https://help.aliyun.com/zh/model-studio/cosyvoice-tts-http-api
_DASHSCOPE_TTS_URL = 'https://dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer'


def _clean_for_tts(text: str) -> str:
    """清洗供语音合成使用的文本，去除 markdown/特殊符号/emoji/多余空白。"""
    if not text:
        return ''
    s = str(text)

    # 1) Markdown 标题、加粗、斜体、删除线、代码、链接 [text](url) -> text
    import re as _re
    s = _re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
    s = _re.sub(r'!\[[^\]]*\]\([^)]*\)', '', s)  # 图片直接去掉
    s = _re.sub(r'```[\s\S]*?```', ' ', s)
    s = _re.sub(r'`+', '', s)
    s = _re.sub(r'^\s{0,3}#{1,6}\s*', '', s, flags=_re.M)
    s = _re.sub(r'(\*{1,3}|_{1,3}|~~)', '', s)

    # 2) 常见列表 / 分隔符替换为句号或逗号
    s = _re.sub(r'^\s*([-*+•·▪])\s*', '，', s, flags=_re.M)
    s = _re.sub(r'^\s*\d+[\.、\)）]\s*', '，', s, flags=_re.M)
    s = _re.sub(r'\n{2,}', '。', s)
    s = _re.sub(r'\n', '，', s)

    # 3) 去掉表格竖线和水平线
    s = s.replace('|', '，').replace('---', '').replace('___', '').replace('***', '')

    # 4) 去掉 emoji 与常见装饰符号（保留中英文标点、数字、中文、字母）
    # emoji & 装饰字符大范围去除
    s = _re.sub(
        '['
        '\U0001F300-\U0001FAFF'  # emoji
        '\u2600-\u27BF'          # 杂项符号
        '\u2B00-\u2BFF'          # 杂项符号和箭头
        '\u25A0-\u25FF'          # 几何形状
        '\u2190-\u21FF'          # 箭头
        '\u2300-\u23FF'          # 杂项工业符号
        '\uFE00-\uFE0F'          # 变体选择符
        ']',
        '', s, flags=_re.UNICODE
    )

    # 5) 括号及括号里的补充说明如果很简短可去掉
    #    但避免误删，这里仅删除【】形式的「小标题」
    s = _re.sub(r'【[^】]{0,10}】', '，', s)
    s = _re.sub(r'\[[^\]]{0,10}\]', '，', s)

    # 6) 把连续的逗号/句号/空白合并成正常的标点
    s = _re.sub(r'[，,\s]{2,}', '，', s)
    s = _re.sub(r'[。.\s]{2,}', '。', s)
    s = _re.sub(r'([，。]){2,}', lambda m: m.group(0)[-1], s)

    # 7) 去除首尾标点空白
    s = s.strip(' 　\t\r\n,，.。;；:：!！?？、')

    # 8) 结尾若没标点则补句号
    if s and s[-1] not in ('。', '！', '？', '；', '!', '?', ';'):
        s += '。'
    return s


def _split_sentences(text: str) -> List[str]:
    """按句号/问号/感叹号/分号断句；过长的再按「逗号、顿号」等短句边界继续分段，保证单段 ≤ _TTS_SOFT_MAX_CHARS。"""
    import re as _re
    cleaned = _clean_for_tts(text)
    if not cleaned:
        return []

    # 第一次粗切分：按句末标点断（保留标点）
    raw_parts = _re.split(r'(?<=[。！？；.!?;])', cleaned)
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
        sub_parts = _re.split(r'(?<=[，,、:：])', part)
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

    # 最后把短于 12 字的句子与下一句合并（避免合成时音频过于零碎）
    merged: List[str] = []
    for sentence in final:
        if merged and len(merged[-1]) + len(sentence) <= _TTS_SOFT_MAX_CHARS:
            merged[-1] = merged[-1] + sentence
        else:
            merged.append(sentence)
    return merged


def _call_dashscope_tts_single(text: str) -> Optional[bytes]:
    """调用百炼 TTS 接口合成单句音频（返回 WAV 二进制）。失败返回 None。"""
    if not DASHSCOPE_API_KEY:
        logger.warning('[TTS] DASHSCOPE_API_KEY 未配置，跳过合成')
        return None
    text = (text or '').strip()
    if not text:
        return None

    # 百炼非流式 TTS：voice/format/sample_rate 等参数全部放在 input 内
    # 文档: https://help.aliyun.com/zh/model-studio/cosyvoice-tts-http-api
    payload = {
        'model': DASHSCOPE_TTS_MODEL,
        'input': {
            'text': text,
            'voice': DASHSCOPE_TTS_VOICE,
            'format': 'wav',
            'sample_rate': 22050,
        }
    }

    try:
        start_ts = time.time()
        resp = requests.post(
            _DASHSCOPE_TTS_URL,
            headers={
                'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=30,
        )
        if resp.status_code != 200:
            logger.error(f'[TTS] 百炼接口返回 {resp.status_code} | body={resp.text[:500]}')
            return None

        # 非流式响应为 JSON，音频在 output.audio.url 或 output.audio.data(base64)
        data = resp.json()
        output = data.get('output') or {}
        audio_obj = output.get('audio') or {}

        # 优先取 base64 音频数据（data 字段）
        audio_b64 = audio_obj.get('data') or ''
        if audio_b64:
            audio_bytes = base64.b64decode(audio_b64)
            cost_ms = int((time.time() - start_ts) * 1000)
            logger.info(
                f'[TTS] 单句合成完成(base64) | chars={len(text)} | bytes={len(audio_bytes)} | cost={cost_ms}ms'
            )
            return audio_bytes if len(audio_bytes) > 0 else None

        # 从 url 下载音频
        audio_url = audio_obj.get('url') or output.get('audio_url') or ''
        if audio_url:
            r2 = requests.get(audio_url, timeout=30)
            if r2.status_code == 200:
                cost_ms = int((time.time() - start_ts) * 1000)
                logger.info(
                    f'[TTS] 单句合成完成(url) | chars={len(text)} | bytes={len(r2.content)} | cost={cost_ms}ms'
                )
                return r2.content if len(r2.content) > 0 else None
            else:
                logger.error(f'[TTS] 二次下载音频失败 {r2.status_code}')
                return None

        logger.error(f'[TTS] 百炼返回 JSON 但无 audio.data/audio.url | data={str(data)[:500]}')
        return None
    except requests.exceptions.Timeout:
        logger.error('[TTS] 百炼接口调用超时（30s）')
        return None
    except requests.exceptions.ConnectionError:
        logger.error('[TTS] 百炼接口连接失败')
        return None
    except Exception as e:
        logger.exception(f'[TTS] 百炼接口调用异常: {e}')
        return None


def synthesize_tts(text: str) -> Dict[str, Any]:
    """
    对外暴露的 TTS 合成入口。

    :param text: 需要合成为语音的原文（可以包含 markdown、换行等）
    :return:
      - success: bool
      - message: str
      - data: {
          segments: [
             {index: 0, text: str, audio: "base64(wav)", size_bytes: int}
          ],
          total_chars: int,
          total_segments: int,
          voice: str,
          model: str,
        }
    """
    try:
        sentences = _split_sentences(text)
        if not sentences:
            return {'success': False, 'message': '文本为空，无需合成语音', 'data': None}

        segments = []
        for idx, sentence in enumerate(sentences):
            audio_bytes = _call_dashscope_tts_single(sentence)
            if audio_bytes is None:
                # 单句失败按方案约定直接返回错误，不降级静默
                logger.error(f'[TTS] 第 {idx} 句合成失败，整段终止')
                return {'success': False, 'message': f'语音合成失败，第{idx+1}句未成功', 'data': None}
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
                'voice': DASHSCOPE_TTS_VOICE,
                'model': DASHSCOPE_TTS_MODEL,
            }
        }
    except Exception:
        logger.exception('[TTS] synthesize_tts 总流程异常')
        return {'success': False, 'message': '语音合成服务暂时不可用', 'data': None}

