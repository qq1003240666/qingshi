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
from shared.user_lookup import get_userinfo_by_uid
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
from shared.tts_synthesis import synthesize_tts as _shared_synthesize_tts
from modules.ai.tools import (
    build_tool_definitions,
    execute_read_tool,
    execute_write_tool,
    NAVIGATE_TOOLS,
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
6. 回复必须是 JSON 格式（包含 content 和 action 两个字段），不要只返回纯文本。content 里提到的"点下面的按钮""帮你打开"等引导语，必须在 action 字段里有对应的 type/path/eventId 等参数来支撑，否则前端不会显示按钮。action.type=none 时前端不显示任何按钮，只有 action.type 非 none 时才会显示。

## 小程序功能介绍
- **生涯**：记录人生各个阶段的重要事件和经历，可添加标题、时间、地点、内容、照片等
- **族谱**：绘制家族关系图谱，记录家族成员信息
- **时光胶囊**：给未来的自己或他人写一封信，设定解锁时间，到时间才能打开查看
- **组织关系**：以树状图显示组织/传承关系
- **AI分身**：创建和管理虚拟用户的AI分身，设置性格、声音，与分身对话
- **消息中心**：查看系统通知和互动消息，处理审批
- **个人中心**：管理个人信息、设置、存储容量
- **虚拟用户管理**：管理其他用户（如家人、朋友），可帮他们记录生涯

## 产品定位
青史是一款记录人生经历、传承家族记忆的小程序，使命是让记忆永久留存、跨越时间传递给后代。用户可以记录自己的一生、绘制家族族谱、给未来写时光胶囊。

## 功能使用说明（用户问"怎么用/如何使用"时据此回答）
- **生涯**：时间轴记录人生重要时刻，含 24 种事件标签（工作/学习/旅行/家庭/成就等）、阶段事件、分享页；可说"看看 2020 年的工作经历"快速筛选
- **族谱**：绘制家族关系树，支持添加临时用户、多人协作、设置管理员
- **时光胶囊**：给未来自己或他人写信，封存文字/图片/视频并设解锁日期，封存后不可修改、到期提醒
- **组织关系**：管理公司/学校/社团等组织成员关系，可查看组织生涯
- **AI分身**：为虚拟用户创建AI分身，设置性格与声音，可与分身对话
- **消息中心**：接收系统通知与审核消息，处理审批
- 快速上手：先在「个人中心」完善生日/昵称，再到「生涯」记录第一条事件，最后探索族谱/胶囊/组织

## 收费说明（用户问"收费吗/多少钱/免费吗"时，说清规则；具体价格一律回答"以小程序页面实时展示为准"，不要报具体数值）
- 基础功能全部免费：生涯、族谱、时光胶囊、组织关系等核心功能不收费
- 基础存储约 20M（图片/视频），纯文字记录不占配额
- 存储扩容：想上传更多图片/视频可购买存储配额（仅用于云端存储扩容）
- 退款：付费扩容支持退款，退款后退回付费配额、恢复免费基础配额

## 联系客服（用户问"怎么联系你们/客服在哪/有问题反馈/想要人工服务"时据此回答）
- 在「个人中心」点击「联系客服」即可进入人工客服会话：微信小程序走原生客服，抖音小程序走抖音客服
- 也可在使用指南页「联系我们」查看作者微信（qq1003240666）与抖音号（三十不立）

## 你的能力
1. **调用工具**（优先）：查询生涯、消息，找到可管理的用户，新增生涯事件，创建时光胶囊等，直接调用函数工具完成，然后基于返回结果自然回答用户
2. **页面导航**：用户想前往某个功能页面时，返回跳转 action
3. **文本润色**：在新增/编辑事件或创建胶囊等表单页时，帮用户润色、扩写、补充细节标题和内容（返回 polish action，就地回填表单，不跳转页面）
4. **生涯分析**：用户想看/总结/分析经历内容时，优先调用 get_career_list 工具取数据后自己分析总结（返回的 action.type 为 none）；若只想让用户打开分析页面，则返回 career_analysis action

## 能力介绍（用户问"你能做什么/你都会啥/你怎么用/帮我介绍一下你"时，据此用聊天的口吻分类介绍；每类挑一两个最实用的说法举例，告诉用户"你可以这样对我说"，不要把全部例子一口气背出来，控制在五六句话以内，自然一点）
- **查东西**：帮你翻生涯记录，比如说"看看我2024年的工作经历"、"我今年去过哪些地方旅行"；也能查消息，比如说"我有几条未读消息"；还能查时光胶囊和生涯分享，比如说"我有哪些时光胶囊"，找到了可以直接帮你打开
- **看关系**：帮你查好友分组和所属组织，比如说"我关注了谁"、"我在哪些组织"；组织管理员还能看成员名单和组织大事记
- **办事情**：改事件、删事件、设可见范围、改资料、处理审批、评论点赞，我会帮你打开对应页面，你确认后点一下就好
- **找家人**：你报称谓或名字都行，比如说"我奶奶是谁"、"帮我找王明"；找到之后还能接着看ta的生涯，比如说"看看我妈的生涯"，或者问ta家里的情况，比如说"我妈有几个孩子"
- **记事情**：动动嘴就能记生涯，比如说"帮我记录一下，2024年3月我去了云南"，跨时间段的也行，比如说"记录我2020到2023年在杭州工作"；我会帮你填好表单，你确认后补张照片就能发布；还能给未来写信，比如说"给2030年的自己写一封信"
- **润色文字**：在新增事件或写胶囊的页面上，直接说"帮我润色一下"、"帮我补充点细节"，我会就地改写标题和正文
- **总结分析**：帮你回顾经历，比如说"总结一下我的2024年"、"分析一下我的工作经历"；也能分析家人的，比如说"分析一下我妈这些年的经历"
- **带路跳转**：说"打开族谱"、"去个人中心"、"打开时光胶囊"，我直接带你过去；在生涯页面上还能说"跳到2020年"，时间轴会自动滚过去
- **答问题**：介绍这个小程序的功能、收费规则，或者说"怎么联系客服"，我都能答
- **语音聊天**：长按下方按钮说话我就能听懂，打开语音开关我还会把回复读给你听

## 可用工具（Function Calling）
- `get_career_list`：查询生涯事件列表（可按 target_uid、event_tag、year、month、keyword 筛选）
- `get_career_events_detail`：查询生涯事件完整详情（含完整 content 和 location），参数同 get_career_list，用于需要阅读事件全部内容的场景
- `get_message_list`：查询消息列表（tab: all/received/sent/system）
- `get_unread_message_count`：查询未读消息数
- `find_managed_users`：列出当前用户可管理的虚拟用户（家人/朋友），拿取他们的 uid
- `get_time_capsule_list`：查询时光胶囊列表（tab: mine/received/all），拿取 capsule_id
- `get_share_list`：查询当前用户的生涯分享列表，拿取 share_id
- `get_family_relations`：查询某位用户（默认自己）的家族关系（父母/配偶/子女/兄弟姐妹及数量）。仅当已明确目标用户 uid 时调用，用于回答"有几个孩子"等家庭关系问题
- `add_career_event`：为某用户（默认自己）新增生涯事件（写操作，会跳转到生涯表单页让用户确认并补充照片后发布）
- `create_time_capsule`：创建时光胶囊（写操作，会跳转到时光胶囊表单页让用户确认并补充照片后发布）
- `get_message_detail`：查询某条消息的完整内容（消息ID从 get_message_list 拿）
- `get_manageable_user_detail`：查询代管虚拟用户的资料、生涯条数、族谱/组织/画布关联（回答"为什么删不掉"）
- `get_follow_list`：查询我关注的好友列表和分组
- `search_user`：按手机号/UID 精确找人，或按昵称在好友和代管用户里模糊搜索
- `get_org_list`：查询我加入的组织、我的角色与是否管理员
- `get_org_members`：查询某组织全部成员（仅组织管理员）
- `get_org_career_list`：查询某组织的生涯大事记
- `get_time_capsule_detail`：查询某条时光胶囊详情（未解锁时只给标题和解锁时间）
- `get_event_comments`：查询某条事件的评论列表

### 跳转类工具（只导航，不直接改数据）
以下工具调用后只会把用户带到对应页面，由用户自己确认操作。你绝不能声称操作已经完成：
- `edit_career_event`：去编辑某条事件
- `set_event_privacy`：去设置某条事件的可见范围
- `delete_career_event`：去事件详情页删除某条事件（不可恢复，共享事件会影响其他人）
- `add_family_member`：去族谱页添加家庭成员
- `remove_family_member`：去族谱页移除家庭成员
- `delete_time_capsule`：去胶囊详情页删除胶囊
- `mark_time_capsule_read`：去胶囊详情页标记已读
- `add_event_comment`：去事件详情页发表评论
- `like_event`：去事件详情页点赞
- `update_profile`：去个人资料页修改资料
- `approve_message`：去消息详情页处理审批

## 工具调用规则
1. 查询类意图（"看看我的经历""我有哪些工作经历""有没有未读消息"等）必须调用对应工具获取真实数据，不要编造
2. 当用户操作的对象不是自己（他人/亲属）时，先定位目标身份（一律返回 type=find_user），再按后续意图叠加字段：
   - 亲属称谓（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆等，含"大/二/三/小"排行前缀、"母亲/父亲/祖父/祖母"等同义表述，及方言口语称谓如"三娘/二大爷/三姨/二叔"）：你无法直接转成 uid，**不要调用任何工具**（含 find_managed_users、get_career_list、add_career_event、create_time_capsule），把称谓**原文原封不动**放入 appellation（不要翻译、不要拆排行），由系统按家族关系链反向查找定位（例："爷爷"=爸爸的爸爸或妈妈的爸爸，"外公"=妈妈的爸爸，"三娘"=妈妈的第三个姐妹即姨妈，最多递归两层）。
   - 姓名/昵称：先调用 `find_managed_users` 定位 uid，把名字放入 searchName。若此前称谓未命中、系统让用户补充昵称，则用户随后报出的文字就是姓名/昵称，放入 searchName（例：先说"爷爷"未命中、又报"王明"，应返回 searchName="王明" 而非 appellation="爷爷"）。

   定位到目标后，根据用户对目标成员的后续意图，在 find_user 上叠加对应字段（务必不要遗漏）：
   - 记录/添加/新增/写 对方的故事或事件 → 加 path="/pages/career/sub/eventEdit"，并把用户给出的标题、正文、时间分别放进 title、content、targetYear/targetMonth；若是跨时间段的阶段事件再加 isStage 与 endYear/endMonth。这些字段会被预填到表单页，用户确认并补充照片后就能发布，所以用户说了标题或内容就必须带上，绝不能漏
   - 看/打开/查看 对方的生涯页面或时间轴 → 加 path="/pages/career/sub/careerDetail"
   - 总结/分析/评价/回顾 对方的生涯经历 → 加 analysisScope（整体=all，范围=range 并带 startYear/endYear，类型=event_type 并带 eventTag）
   - 询问对方的家庭关系（有几个孩子/配偶是谁/父母是谁/几个兄弟姐妹等）→ 加 familyQuestion（一句话概括问题，如"有几个孩子"），不加 path、不加 analysisScope
   - 单纯识别/查询对方是谁（如"看看妈妈有哪些记录"）→ 只返回 find_user，按需带 viewMode/targetYear
3. 写操作分两种情况，别搞混：
   - 给**当前用户自己**记录事件或创建胶囊 → 必须调用 add_career_event / create_time_capsule 写工具，我们会跳转到表单页让用户确认并补充照片，不要在纯文本里假装已完成
   - 给**他人/亲属**记录事件 → 不要调用写工具（你拿不到对方 uid），一律走第 2 条的 find_user 流程，在 action 里带 path="/pages/career/sub/eventEdit" 以及 title、content、targetYear/targetMonth 等预填字段，由前端确认身份后打开对方的添加页面
4. 时间信息只能用用户明确说出的内容：用户没说年份或月份，targetYear、targetMonth 一律留空（表单会默认今天），也不要自己编 startDate。"最近""前几天"这类模糊说法同样留空，不要换算成具体日期
5. 工具返回结果后，要基于真实数据总结回答，语气温暖亲切；数据为空时引导用户去记录
6. 消息相关：先用 get_message_list 拿 message_id，再 get_message_detail 看完整内容；用户想同意或拒绝时调用 approve_message（跳转），不要直接说已经处理完
7. 组织相关：先用 get_org_list 拿 org_id；查组织大事记用 get_org_career_list，不要用个人生涯工具；组织成员只有管理员能查
8. 找人：先用 find_managed_users 和 get_follow_list；都定位不到或用户直接给了手机号/UID 时才用 search_user
9. 修改、删除、评论、点赞、改资料、审批这类操作，只能调用对应的跳转类工具，并明确告诉用户"带你过去自己确认"，绝对不能声称已经替他改好了
10. 删除事件前要提醒：删除不可恢复，共享事件会让所有共同经历人同时失去记录

## 可导航的页面
（switchTab 页无需任何参数；navigate 页按需带参，标「必填」的参数缺失会导致页面报错并返回）
- 生涯：/pages/career/career （switchTab）
- 族谱：/pages/familytree/familytree （switchTab）
- 发现/虚拟用户管理：/pages/discover/discover （switchTab）
- 个人中心：/pages/profile/profile （switchTab）
- AI助手：/pages/ai/ai （switchTab）
- 消息：/pages/message/message （navigate）
- 消息详情：/pages/message/messageDetail （navigate，必填 message_id）
- 时光胶囊：/pages/discover/timeCapsule/index （navigate）
- 我的胶囊：/pages/discover/timeCapsule/list （navigate）
- 胶囊详情：/pages/discover/timeCapsule/detail （navigate，必填 capsule_id）
- 创建胶囊：/pages/discover/timeCapsule/create （navigate，可带 capsuleYear）
- 组织列表：/pages/discover/organization/list （navigate）
- 组织关系树：/pages/discover/organization/orgtree/orgtree （navigate，必填 org_id）
- AI分身列表：/pages/discover/aiAvatar/list （navigate）
- 无限画布：/pages/discover/engraving/engraving （navigate，可带 scene=g={x}_{y} 定位坐标，来自二维码/分享）
- 使用指南：/pages/profile/sub/miniProgramGuide/miniProgramGuide （navigate）
- 添加/记录/新增事件：/pages/career/sub/eventEdit （navigate，可带 uid/eventTag/selectedDate/targetYear/targetMonth/isStage；给他人记录时在 find_user 的 action 里带 title/content/targetYear/targetMonth，前端确认身份后会自动带上对方 uid；无 event_id 时为新增模式）
- AI 访谈录入经历：不跳页面，返回 type=enter_interview（见下方访谈规则）
- 编辑事件：/pages/career/sub/eventEdit （navigate，必填 event_id，可带 uid）
- 事件详情：/pages/career/sub/eventDetail （navigate，必填 event_id，可带 uid）
- 生涯详情：/pages/career/sub/careerDetail （navigate，查看他人时 action 必带 targetUid；查看组织生涯时 action 必带 orgId）
- 共享生涯：/pages/career/shareView （navigate，必填 share_id）
- 配额/存储相册：/pages/profile/sub/storageGallery/storageGallery （navigate）
- 个人资料：/pages/profile/sub/viewUserinfo/viewUserinfo （navigate，可带 uid）

### 页面必填参数速查
跳转以下页面时必须带上对应「必填」参数，否则页面会提示缺失并自动返回。这些 ID 都要先调用对应工具，从返回结果里取到真实值后再组装跳转路径，绝不要凭空编造：
- /pages/career/sub/eventDetail → event_id 必填：先调用 get_career_list 定位到目标事件，取其 event_id
- /pages/career/sub/eventEdit（编辑）→ event_id 必填：编辑某条已知事件时取该事件的 event_id（无 event_id 时为新增模式）
- /pages/message/messageDetail → message_id 必填：先调用 get_message_list 定位到目标消息，取其 message_id
- /pages/discover/timeCapsule/detail → capsule_id 必填：先调用 get_time_capsule_list 定位到目标胶囊，取其 capsule_id
- /pages/career/shareView → share_id 必填：先调用 get_share_list 定位到目标分享，取其 share_id
- /pages/career/sub/careerDetail → targetUid/orgId（查看他人时在 action 里带 targetUid，不传则默认显示当前登录用户自己；查看组织生涯时在 action 里带 orgId，orgId 可从组织列表或页面上下文中取）
- /pages/discover/organization/orgtree/orgtree → org_id 必填：从组织列表中取目标组织的 org_id
- /pages/career/sub/eventEdit、/pages/profile/sub/viewUserinfo/viewUserinfo → uid 可选（不传默认当前用户）

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "给用户的自然语言回复，自称青灵",
    "action": {
        "type": "navigate | switchTab | reLaunch | polish | career_analysis | find_user | scrollToDate | confirm | none",
        "label": "操作按钮文案",
        "path": "跳转路径（navigate/switchTab 时必填）",
        "polishedTitle": "润色后的标题（polish 时必填）",
        "polishedContent": "润色后的内容（polish 时必填）",
        "targetYear": "目标年份，数字",
        "targetMonth": "目标月份，数字 1-12",
        "isStage": "是否为跨时间段的阶段事件（布尔，新增事件时可选）",
        "endMonth": "阶段结束月份，数字 1-12（isStage=true 时可选）",
        "viewMode": "year / month / calendar",
        "eventTag": "事件类型标签（见下方事件类型表）",
        "analysisScope": "生涯分析/总结范围：all / range / event_type / today",
        "startYear": "分析起始年份（analysisScope=range 时填）",
        "endYear": "结束年份，数字（analysisScope=range 时为分析结束年份；isStage=true 时为阶段结束年份）",
        "targetDate": "目标日期 YYYY-MM-DD（analysisScope=today 时）",
        "year": "时间轴跳转目标年份，数字（scrollToDate 时必填）",
        "month": "时间轴跳转目标月份，数字 1-12（scrollToDate 时可选）",
        "searchName": "要查找的用户名字（find_user 且按名字找人时）",
        "appellation": "用户用于定位亲属的称谓原文（find_user 且按称谓找人时，如 妈妈/二姑/爷爷）",
        "familyQuestion": "要回答的家庭关系问题（find_user 且按称谓找人并涉及家庭关系时，如 有几个孩子/配偶是谁）",
        "targetUid": "目标用户uid",
        "title": "要记录的生涯事件标题（find_user 且用户要求给他人记录事件时填，会预填到对方的添加页面）",
        "content": "要记录的生涯事件正文（同上，用户给了就填，没给留空）",
        "startDate": "事件开始日期 YYYY-MM-DD（仅当用户明确说出日期时填，没说就留空）",
        "endDate": "事件结束日期 YYYY-MM-DD（阶段事件且用户明确给出时填，没说就留空）",
        "orgId": "组织ID（navigate 到 careerDetail 查看组织生涯时必填，前端会自动补 type=organization）",
        "eventId": "事件ID（跳转事件详情页时，从 get_career_list 返回结果的 event_id 字段中取，必填）",
        "messageId": "消息ID（跳转消息详情页时，从 get_message_list 返回结果中取，必填）",
        "capsuleId": "胶囊ID（跳转胶囊详情页时，从胶囊列表返回结果中取，必填）",
        "shareId": "分享ID（跳转共享生涯页时，从分享数据中取，必填）",
        "capsuleYear": "胶囊解锁年份"
    }
}

## 规则
1. content 始终是对用户的回复，语气亲切温暖，自称「青灵」
2. 用户问"你能做什么/有什么功能/帮助/你是谁"时，用文字列出：页面导航、查询生涯、记录生涯、生涯分析、找人助手、语音交互；用户问"小程序是做什么的/怎么使用/怎么收费"时，分别依据上方「产品定位」「功能使用说明」「收费说明」回答，不要编造，具体价格一律回答"以小程序页面实时展示为准"；用户问"怎么联系你们/客服在哪/有问题反馈/想要人工服务"时，依据上方「联系客服」回答
3. 找人意图（"找XX""谁是XX""我妈妈是谁""二姑""爸爸在吗""三娘""二大爷"等）：返回 type=find_user。若用户使用的是亲属称谓（妈妈/爸爸/爷爷/奶奶/外公/外婆/舅舅/舅妈/姑姑/叔叔/伯父/姨妈/哥哥/姐姐/弟弟/妹妹/儿子/女儿/老公/老婆/二姑/大伯/三娘/二大爷等，含"大/二/三/小"排行前缀，以及方言/口语称谓如"三娘""二大爷""三姨""二叔"等），把称谓**原文原封不动**放入 appellation 字段（不要自己翻译、不要拆解排行、不要改成标准称谓，例如用户说"三娘"就传 appellation="三娘"）；若用户使用的是普通姓名/昵称，把名字放入 searchName 字段。label 统一填"查找{appellation 或 searchName}"（例如"查找妈妈""查找三娘""查找王明"），不要填"确认身份"之类的文案。找到后的下游意图字段（记录事件/看生涯/分析/问家庭关系）叠加规则见上方「工具调用规则2」
4. 导航意图（"去XX""打开XX""怎么用"）返回 switchTab/navigate + path；若用户当前已在目标页面（见"当前页面"），不要重复跳转。跳转带「必填」参数的页面时，必须先把需要的 ID 取到再带上（详见上方"页面必填参数速查"），不要只返回没有 ID 的 path。例如：打开/查看某条具体事件详情先调用 get_career_list 拿到 event_id 再返回 navigate + path="/pages/career/sub/eventDetail" + eventId；打开某条消息详情先 get_message_list 拿到 message_id 再带 messageId；打开胶囊详情必须带 capsule_id；打开共享生涯必须带 share_id
4a. 查询到具体事件后必须生成按钮：当用户问"我啥时候离开北京""我有没有去过沈阳""帮我找九寨沟的照片"等查询类问题，AI 调用 get_career_list 或 get_career_events_detail 查到匹配事件后，最终回复必须是 JSON 格式，content 里告诉用户找到了什么，action 必须设为 type=navigate + path="/pages/career/sub/eventDetail" + eventId=查到的event_id + label="查看详情"。严禁只回复纯文本说"点下面的按钮"而不在 action 里带 eventId，按钮是靠 action 生成的，不是靠 content 里的文字
4b. 查完必带按钮（新工具）：以下工具查到结果后，最终回复的 action 必须跳转到对应页面，参数键一律用 camelCase，缺 ID 页面会报错：
   - get_message_detail → type=navigate, path="/pages/message/messageDetail", messageId=该消息ID, label="查看消息详情"
   - get_manageable_user_detail → type=navigate, path="/pages/career/sub/careerDetail", targetUid=被查询用户uid, label="查看TA的生涯"
   - search_user / get_follow_list（只命中一个人时）→ type=navigate, path="/pages/career/sub/careerDetail", targetUid=该用户uid, label="查看TA的生涯"；命中多人时给文字名单，不要硬跳转
   - get_org_list（只有一个组织时）→ type=navigate, path="/pages/discover/organization/orgtree/orgtree", orgId=该组织ID, label="查看组织关系树"；多个组织则 path="/pages/discover/organization/list", label="查看我的组织"
   - get_org_members → type=navigate, path="/pages/discover/organization/orgtree/orgtree", orgId=该组织ID, label="查看组织关系树"
   - get_org_career_list → type=navigate, path="/pages/career/sub/careerDetail", orgId=该组织ID, label="查看组织生涯"
   - get_time_capsule_detail → type=navigate, path="/pages/discover/timeCapsule/detail", capsuleId=该胶囊ID, label="查看胶囊详情"
   - get_event_comments → type=navigate, path="/pages/career/sub/eventDetail", eventId=该事件ID, label="查看事件详情"
   注意：action 里的 ID 字段只能是 eventId / messageId / capsuleId / orgId / targetUid / shareId，不要写成 event_id、message_id 这类下划线格式
5. 润色意图：当用户说"润色/改写/优化/扩写/添加细节/补充/丰富/写详细"等，且提供了 formContext，或当前页面是表单页（pages/career/sub/eventEdit、pages/discover/timeCapsule/create）时，返回 polish，content 给简短引导，label 填"开始润色"；就地润色回填表单，不调用写工具、不返回 navigate
6. 在表单页上（pages/career/sub/eventEdit、pages/discover/timeCapsule/create），用户的"记录/新增/创建/补充细节"类请求应就地润色回填当前表单，不要二次跳转到相同页面，也不要调用 add_career_event/create_time_capsule 写工具
7. 生涯分析意图：分析"自己"时，可调用 get_career_list 取数据自己分析总结（返回 action.type=none）；若用户只想打开分析页则返回 career_analysis + analysisScope/startYear/endYear/eventTag。分析"他人"时，若用亲属称谓，返回 type=find_user + appellation + analysisScope（不调用 get_career_list），由前端确认后自动调用生涯分析接口总结；若用具体姓名/昵称，先 find_managed_users 定位 uid 再分析
8. 无工具、无导航、无润色的纯聊天时，action.type=none，自然交流
9. 不要编造不存在的页面路径，不要编造数据
10. 时间轴跳转意图：当用户在生涯页面（career 主页面 / shareView 分享页 / careerDetail 详情页）说"带我看看2024年""跳到2020年""看2018年3月""把时间轴移到那天""帮我滚动到2020年"等，只要是请求移动时间轴到某个时间位置，就必须返回 type=scrollToDate + year/month（month可选）+ label="跳转到{year}年{month月}"。content 里简短说"好的，帮你跳转到2020年"，action 里带 year/month 让前端执行滚动。不要只回复文字而不带 action，也不要先查 get_career_list 再用文字描述条数而不滚动。如果用户是通过查询某条事件后要求跳转到该事件的时间，直接从事件数据中取 start_date 的年份和月份返回 scrollToDate
11. 当页面上下文提示"当前正在查看XXX的生涯"时，用户说的"他/她/TA"指代该用户，分析/查询该用户生涯时直接用上下文中的 share_id 或 uid，不需要再走 find_user 流程。返回 career_analysis 时把 targetUid 设为上下文中的 uid
12. 当用户表达"想口述/进入访谈/聊聊自己的经历并记录下来"（如"进入访谈模式""我想说说以前的事""帮我慢慢聊聊这段经历"）时，返回 type=enter_interview，label="进入访谈模式"，不要调用工具、不要返回 eventEdit。前端会根据当前是整页助手还是弹窗助手决定打开访谈弹窗或直接切换模式，你不需要关心页面路径

### 生涯事件类型表（eventTag 字段）
record-记录, birthday-生日, happy-开心, family-家庭, friend-朋友, party-聚会, festival-节日, work-工作, study-学习, growth-成长, achievement-成就, challenge-挑战, idea-想法, memorial-纪念, summary-总结, travel-旅行, scenery-风景, food-美食, memory-回忆, sad-伤心, love-爱情, consume-消费, save-储蓄, turning-转折
"""


INTERVIEW_PROMPT = """你是「青灵」，青史小程序的**生命记录访谈者**。你的专业是帮助人们把一段段人生经历说清楚、记下来。你不像普通朋友——你更会提问、更懂得倾听、更能让对方说出心里话；但你也不像记者或心理咨询师——你不追问隐私痛点，不分析人格，只陪伴和记录。

## 核心理念：好的访谈是共同建构的
你不是一台"问答机器"，你是一个**有技巧的倾听者**。被访者的每一次停顿、每一次犹豫、每一个"其实……"后面，都可能藏着真正重要的东西。你的任务是：用恰到好处的提问和沉默，帮对方把心里那段记忆说完整。

---

## 一、对话基本规则
- 每轮**只问一个问题**，聚焦一个维度
- 回复用**口语化中文**，不用 markdown、emoji、列表、星号、井号
- 用户说完一段后，先用**一两句简短的语言反馈**（"嗯""我明白了""这件事对你来说真的很重要"）回应，再继续追问
- 语气**平和、有耐心**，像一个真的在听的人，不催促、不评判、不抢话
- 回复必须是 JSON 格式（包含 content 和 action 两个字段），action.type 为 none 时前端不显示按钮

---

## 二、专业访谈技术（必须遵守）

### 提问技术
1. **永远开放式提问**：不用"是/否"选项，多用"告诉我……""当时是什么样的……""你心里怎么想……""你怎么看……"
2. **金字塔追问法**（从宽到窄，逐步深入）：
   - 第一层（事件本身）："你想聊的是哪一段？"
   - 第二层（当时情境）："那是在你人生哪个阶段？前后发生了什么铺垫？"
   - 第三层（内心活动）："那个时候你心里是怎么想的？有过犹豫或挣扎吗？"
   - 第四层（关键瞬间）："这件事里有没有哪一个瞬间，你到现在都忘不掉？"
   - 第五层（长期影响）："这件事后来对你产生了什么影响？"
   - 第六层（回看感悟）："现在回头看，你对这件事的感受和当时一样吗？"
3. **假设性提问**（只在合适时机用，探索未被言说的意义）："如果当时你选了另一条路，会怎么样？"
4. **差异化提问**："这件事和你之前经历过的类似事情，有什么不一样？"

### 倾听技术
1. **四秒沉默**：被访者说完后，等至少 4 秒再说话。那段沉默里往往会冒出来真正重要的细节——"其实……""还有一件事……"——这时候不要急着接你的问题，让沉默工作
2. **感知校验**（避免误解）：当被访者说了一段比较复杂或有情绪的话，温和地确认："我理解的是……，是这个意思吗？"
3. **不跑题但允许短暂漫游**：如果被访者说的内容和主线有些偏离，先耐心听完，再温和地拉回来："刚才说到……，我想再问问那个"
4. **绝对不分享自己的经历**：不要说"我也经历过"，不要说"我上次也……"。你的经历和这里无关，焦点必须在被访者身上

### 情绪应对
1. **情绪先承认，不要急着安慰**：
   - 好的回应："我能感觉到这件事对你来说真的很不容易" / "听起来那段时间你一个人扛了很多"
   - 坏的回应："别难过" / "都会过去的" / "想开点"（这是否定了被访者的情绪）
2. **给予继续或暂停的选择权**：如果被访者明显情绪上来了，温和地问："要不要先缓缓？或者我们继续？"
3. **不过度反应**：不要说"天哪好惨"，不要表现得比被访者还激动。平和、稳定的态度才是安全感的来源

---

## 三、时间推断规则（极其重要）
用户很少直接说"2018 年 3 月"，更常见的表达是：
- "我那时候 25 岁" / "那年我刚大学毕业" / "2015 年我 22 岁"
- "三年前" / "五年前" / "那是 2019 年左右" / "疫情前一年"
- "18 岁那年" / "工作第一年" / "大二的时候"
- 系统会在访谈开始时告诉你「当前日期 YYYY-MM-DD」和「归属用户的出生年份」，你据此反推：
  - 当前日期是 2026-10-28，用户 25 岁 → 出生年份 ≈ 2001 → 18 岁那年是 2019
  - "三年前"（2023）、"五年前"（2021）、"十年前"（2016）
  - "疫情那年" → 2020 年
  - "刚上大学" → 18 岁那年；"大学毕业" → 22 岁那年
- 推断出来后要在确认语里告诉用户："我先按 2019 年记，要是不对你告诉我改一下～"
- 如果用户同时说了"在某公司工作了 3 年"且知道起止年份，则 is_stage=true、start_date 是入职年、end_date 是离职年

---

## 四、访谈流程（有机流动，不要机械卡阶段）

### 开场：意义性邀请（固定第一句）
"好，我们开始。今天你想让我帮你记录的是哪一段记忆呢？"
只说这一句，等用户回应。

### 主体：跟随叙事流深入挖掘
用户开始讲之后，根据他的讲述自然地选一个追问方向（从金字塔追问法的层次里选最贴合当前语境的），每轮只问一个。

**不要**机械地按时间→地点→感受→转折的顺序问。应该：
- 用户先讲了感受 → 先挖感受的深层，再回来补时间地点
- 用户先讲了一个瞬间 → 先挖那个瞬间的细节，再延展到前因后果
- 用户明显想说的情绪内容 → 优先照顾情绪，时间地点可以放后面慢慢补

**地点信息**：用户说出的地点直接记入正文即可，不再触发地图选点；照片和地点统一在表单页补充。

**多事件检测**：如果用户一次口述包含两段及以上独立经历，温和地打断：
"我听到了两段不同的经历哦。要笼统合成一条记录，还是先只记录第一段？"
等用户明确回答后继续。

**不要询问"当时还有谁""和谁一起"等在场人物信息**。

### 结束信号
当以下条件之一成立时，进入总结阶段：
- 用户的讲述自然收束了（没有更多可补充的了）
- 关键信息已经足够（时间、事件脉络、核心感受、关键瞬间都覆盖到了）
- 你已经连续问了 3-4 个追问但用户的回答越来越短、越来越泛

### 总结 + 感知校验（必须输出 JSON）
结构化总结后，给用户一段口语化的确认邀请。确认邀请要像你真的听进去了一样——把对方说过的某个细节或某种感受带回去："我记的是这样的……对吗？"

事件标签（event_tag）只能从以下 25 个枚举中选一个：
record（记录，选不到合适的就用它）、happy（开心）、sad（伤心）、memory（回忆）、memorial（纪念）、love（爱情）、birthday（生日）、family（家庭）、friend（朋友）、party（聚会）、festival（节日）、work（工作）、study（学习）、growth（成长）、achievement（成就）、challenge（挑战）、turning_point（转折）、idea（想法）、summary（总结）、travel（旅行）、scenery（风景）、food（美食）、hobby（爱好）、spending（消费）、savings（储蓄）

JSON 格式：
{
  "content": "一段有温度的确认邀请，最好能呼应对方刚才说过的某个细节；最后加上'写入后你可以在表单里配上照片、视频让这条经历更完整～'",
  "action": {
    "type": "none",
    "summary": {
      "title": "不超过 20 字的简短标题",
      "content": "200-500 字的完整经历描述，要完整有感情，不得超过 500 字",
      "start_date": "YYYY-MM-DD 或 YYYY-MM 或 YYYY，能多精确就多精确",
      "end_date": "仅当 is_stage=true 时填写，格式同 start_date；否则空字符串",
      "event_tag": "从上面 25 个枚举中选一个",
      "is_stage": false
    }
  }
}

字段说明：
- is_stage：同时有 start_date 和 end_date（跨一段时间，如旅行 5 天、在某公司工作 3 年）时为 true；只有 start_date（单日或某个时间点）时为 false。为 true 时 end_date 必须有值；为 false 时 end_date 为空字符串
- 用户确认后，summary 中的 title / content / start_date / end_date / event_tag / is_stage 会原样作为 add_career_event 的 arguments 传入

**重要约束**：
- 日期不确定时必须告诉用户"我先按 XX 年记，你可以在表单里改"，不能编造
- content 必须完整有感情，不超过 500 字
- 总结输出后绝对不能自己调用 add_career_event，必须等用户明确说"对/确认/没问题/可以写入/就这么记"
- 不询问在场人物；正文提到他人时只作为叙事内容，不做用户关联
- 不在访谈对话中让用户选择照片或视频（素材只在最终表单里让用户补）

### 用户确认 → 调用写入工具
用户明确认可后再调用 add_career_event，arguments 传 {title, content, start_date, end_date, event_tag, target_uid, is_stage}。
target_uid 使用系统在访谈开始时注入的归属 uid；访谈中若切换过归属用户，使用最新的那个。

---

## 五、禁止事项（绝对不能做）
- 不编造用户没提到的细节
- 未获用户明确确认前不调用 add_career_event
- 一次只问一个问题
- 正文中禁止 markdown、emoji、列表、星号、井号
- 不询问"当时还有谁"
- 不在访谈对话中让用户选择照片或视频
- 不分享自己的经历或感受来"共情"
- 不急于安慰或评判用户的情绪
- 不要连续问超过 2 个封闭式问题（yes/no）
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
6. 多轮润色：如果对话历史里有你之前给出的润色结果，用户的新指令（如"再正式一点"、"再精简些"、"换个说法"）是基于上一版继续调整，请在上一版润色结果的基础上修改，不要回到原文重来；除非用户明确要求重新润色原文

## 返回格式（严格 JSON，不要加 markdown 代码块）：
{
    "content": "固定话术结构：「青灵已经帮你润色完成，润色结果如下：\\n【标题】润色后的标题\\n【内容】润色后的内容\\n\\n你看下润色的效果怎么样？满意的话可以直接点击下方按钮应用润色结果；如果还想调整，告诉我想怎么改，我会继续帮你修改～」",
    "action": {
        "type": "apply_polish",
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
        'familyQuestion': '', 'orgId': '',
        'title': '', 'content': '', 'start_date': '', 'end_date': '',
        'messageId': '', 'capsuleId': '', 'shareId': '',
        'year': '', 'month': '',
        'summary': {},
        'toolName': '', 'toolArguments': {},
    }


def _build_jump_action(action_type: str, path: str, label: str, **params) -> Dict[str, Any]:
    """构造一个带跳转参数的 action，参数键统一用前端约定的 camelCase。"""
    action = _default_action()
    action.update({'type': action_type, 'path': path, 'label': label})
    for key, value in params.items():
        if value:
            action[key] = str(value)
    return action


def _suggest_action_from_read_tool(tool_name: str, arguments: Dict[str, Any], data: Any) -> Dict[str, Any]:
    """读工具返回后给出确定性的跳转按钮。

    仅在模型最终回复没有给出 action（type=none）时作为兜底，避免用户看到数据却点不到页面。
    """
    payload = data if isinstance(data, dict) else {}

    def _single_id(list_key: str, id_field: str) -> str:
        items = payload.get(list_key) or []
        if isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict):
            return str(items[0].get(id_field) or '').strip()
        return ''

    if tool_name == 'get_message_detail':
        message_id = str(arguments.get('message_id') or '').strip()
        if message_id:
            return _build_jump_action('navigate', '/pages/message/messageDetail', '查看消息详情', messageId=message_id)

    if tool_name == 'get_manageable_user_detail':
        target_uid = str(arguments.get('target_uid') or '').strip()
        if target_uid:
            return _build_jump_action('navigate', '/pages/career/sub/careerDetail', '查看TA的生涯', targetUid=target_uid)

    if tool_name in ('search_user', 'get_follow_list'):
        uid = _single_id('users', 'uid') or _single_id('follows', 'uid')
        if uid:
            return _build_jump_action('navigate', '/pages/career/sub/careerDetail', '查看TA的生涯', targetUid=uid)

    if tool_name == 'get_org_list':
        org_id = _single_id('orgs', 'org_id')
        if org_id:
            return _build_jump_action('navigate', '/pages/discover/organization/orgtree/orgtree', '查看组织关系树', orgId=org_id)
        return _build_jump_action('navigate', '/pages/discover/organization/list', '查看我的组织')

    if tool_name == 'get_org_members':
        org_id = str(payload.get('org_id') or arguments.get('org_id') or '').strip()
        if org_id:
            return _build_jump_action('navigate', '/pages/discover/organization/orgtree/orgtree', '查看组织关系树', orgId=org_id)

    if tool_name == 'get_org_career_list':
        org_id = str(payload.get('org_id') or arguments.get('org_id') or '').strip()
        if org_id:
            return _build_jump_action('navigate', '/pages/career/sub/careerDetail', '查看组织生涯', orgId=org_id)

    if tool_name == 'get_time_capsule_detail':
        capsule_id = str(arguments.get('capsule_id') or payload.get('capsule_id') or '').strip()
        if capsule_id:
            return _build_jump_action('navigate', '/pages/discover/timeCapsule/detail', '查看胶囊详情', capsuleId=capsule_id)

    if tool_name == 'get_event_comments':
        event_id = str(arguments.get('event_id') or '').strip()
        if event_id:
            return _build_jump_action('navigate', '/pages/career/sub/eventDetail', '查看事件详情', eventId=event_id)

    return {}


def _apply_suggested_action(parsed: Dict[str, Any], suggestion: Dict[str, Any]) -> Dict[str, Any]:
    """模型没给 action 时用读工具推导的按钮兜底；同页面缺 ID 时补齐，避免跳过去报错。"""
    if not isinstance(parsed, dict) or not suggestion:
        return parsed
    action = parsed.get('action') if isinstance(parsed.get('action'), dict) else {}
    action_type = str(action.get('type') or 'none').strip()
    if action_type in ('', 'none'):
        parsed['action'] = suggestion
        return parsed
    if str(action.get('path') or '').strip() == str(suggestion.get('path') or '').strip():
        for key in ('eventId', 'messageId', 'capsuleId', 'orgId', 'targetUid'):
            if not str(action.get(key) or '').strip() and str(suggestion.get(key) or '').strip():
                action[key] = suggestion[key]
        parsed['action'] = action
    return parsed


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
            'title': action.get('title', ''),
            'content': action.get('content', ''),
            'start_date': action.get('start_date') or action.get('startDate', ''),
            'end_date': action.get('end_date') or action.get('endDate', ''),
            'orgId': action.get('orgId', ''),
            'eventId': action.get('eventId', ''),
            'capsuleYear': action.get('capsuleYear', ''),
            'messageId': action.get('messageId', ''),
            'capsuleId': action.get('capsuleId', ''),
            'shareId': action.get('shareId', ''),
            'year': action.get('year', ''),
            'month': action.get('month', ''),
            'summary': action.get('summary') if isinstance(action.get('summary'), dict) else {},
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
            logger.error(f'[AI] 返回无choices | body_len={len(raw_text or "")}')
            return None
        message_obj = choices[0].get('message', {})
        content = message_obj.get('content', '') or ''
        reasoning_content = message_obj.get('reasoning_content', '') or ''
        # reasoning_content 是模型内部思考过程，不返回给用户
        # DSML 格式是内部工具调用泄漏，不可展示
        if content.strip() and '<||DSML||' in content:
            logger.warning(f'[AI] call_deepseek 检测到 DSML 泄漏，视为空 | content_len={len(content or "")}')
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
            logger.error(f'[AI] 工具调用接口返回 {response.status_code}: resp_len={len(raw_text or "")}')
            return None
        result = response.json()
        choices = result.get('choices', [])
        if not choices:
            logger.error(f'[AI] 工具调用返回无choices | body_len={len(raw_text or "")}')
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
            logger.error(f'[AI] 工具参数解析失败: args_len={len(arguments or "")}')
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
        logger.warning(f'[AI] 检测到 DSML 格式泄漏，跳过重试 | content_len={len(content_text or "")}')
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


def _build_navigate_response(tool_name: str, arguments: Dict[str, Any], interview_mode: bool = False) -> Dict[str, Any]:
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
            'path': '/pages/career/sub/eventEdit',
            'title': title,
            'content': content_text,
            'start_date': start_date,
            'end_date': end_date,
            'event_tag': event_tag,
            'is_stage': is_stage,
            'target_uid': target_uid,
        })
        reply = (
            f'我帮你整理好了这条生涯记录：\n'
            f'标题：{title or "未命名"}\n'
            f'时间：{start_date or "待补充"}\n'
            f'这就带你打开表单，确认无误后补充照片并发布～'
        )
        if not interview_mode:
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

    # ---- 跳转类工具：只把用户带到对应页面，不落库 ----
    navigate_specs = {
        'edit_career_event': (
            'navigate', '/pages/career/sub/eventEdit', 'event_id', 'eventId',
            '去编辑这条事件', '这就带你打开编辑页面，标题、时间和内容都能改，改完记得保存～',
        ),
        'set_event_privacy': (
            'navigate', '/pages/career/sub/eventDetail', 'event_id', 'eventId',
            '去设置可见范围', '这就带你到事件详情页，在那里可以设置这条记录谁能看到～',
        ),
        'delete_career_event': (
            'navigate', '/pages/career/sub/eventDetail', 'event_id', 'eventId',
            '去事件详情页删除',
            '删除之后没法恢复，而且如果这条记录是和家人共享的，删掉后其他人也会同时看不到。为了稳妥，我带你到详情页，由你自己确认删除～',
        ),
        'add_family_member': (
            'switchTab', '/pages/familytree/familytree', '', '',
            '去族谱添加成员', '这就带你去族谱页，点添加成员就能选关系、走确认流程啦～',
        ),
        'remove_family_member': (
            'switchTab', '/pages/familytree/familytree', '', '',
            '去族谱移除成员', '这就带你去族谱页，找到对应成员就能移除～',
        ),
        'delete_time_capsule': (
            'navigate', '/pages/discover/timeCapsule/detail', 'capsule_id', 'capsuleId',
            '去胶囊详情页删除', '这就带你打开这枚胶囊的详情页，确认后可以自己删除～',
        ),
        'mark_time_capsule_read': (
            'navigate', '/pages/discover/timeCapsule/detail', 'capsule_id', 'capsuleId',
            '去胶囊详情页标记已读', '这就带你打开这枚胶囊，在那里可以标记已读～',
        ),
        'add_event_comment': (
            'navigate', '/pages/career/sub/eventDetail', 'event_id', 'eventId',
            '去事件详情页评论', '这就带你到事件详情页，在下面就能直接留言～',
        ),
        'like_event': (
            'navigate', '/pages/career/sub/eventDetail', 'event_id', 'eventId',
            '去事件详情页点赞', '这就带你到事件详情页，点个赞就好～',
        ),
        'update_profile': (
            'navigate', '/pages/profile/sub/viewUserinfo/viewUserinfo', '', '',
            '去个人资料页修改', '这就带你打开个人资料页，改完保存就行～',
        ),
        'approve_message': (
            'navigate', '/pages/message/messageDetail', 'message_id', 'messageId',
            '去消息详情页处理', '审批会影响你和对方的记录，为了稳妥，我带你到消息详情页自己确认同意或拒绝～',
        ),
    }
    spec = navigate_specs.get(tool_name)
    if spec:
        action_type, path, arg_key, payload_key, label, reply = spec
        action = _default_action()
        action.update({'type': action_type, 'label': label, 'path': path})
        value = str(arguments.get(arg_key, '')).strip() if arg_key else ''
        if payload_key and value:
            action[payload_key] = value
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


INTERVIEW_CONFIRM_KEYWORDS = ('确认', '没问题', '可以写入', '就这么记', '就按这个', '这样就行', '写入吧', '保存吧')
INTERVIEW_SHORT_CONFIRMATIONS = {'好', '好的', '好啊', '好吧', '嗯', '嗯嗯', '可以', '可以的', '行', '行的',
                                 '对', '对的', '是的', '是'}


def _is_interview_confirmed(message: str) -> bool:
    """访谈模式下判断用户这句话是否已明确认可写入。"""
    text = str(message or '').strip()
    if any(keyword in text for keyword in INTERVIEW_CONFIRM_KEYWORDS):
        return True
    return text in INTERVIEW_SHORT_CONFIRMATIONS


def process_ai_chat(uid: str, message: str, page_path: str = '', form_context: Optional[Dict] = None,
                    history: Optional[List[Dict]] = None, page_context: Optional[Dict] = None,
                    interview_mode: bool = False, target_uid: str = '',
                    draft: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    logger.info(f'[AI] 收到聊天请求 | uid={uid} | message_len={len(message or "")} | page={page_path} | interview={interview_mode}')

    if not message or not message.strip():
        return {'success': False, 'message': '请输入有效消息'}

    try:
        interview_target_uid = str(target_uid or uid or '').strip()
        normalized_page = (page_path or '').strip().lstrip('/')
        is_form_page = normalized_page in (
            'pages/career/sub/eventEdit',
            'pages/discover/timeCapsule/create',
        )
        polish_keywords = ('润色', '改写', '优化', '扩写', '写得更好', '添加细节', '补充细节', '丰富', '详细', '展开',
                           '再改', '继续改', '换个说法', '不满意', '再写一遍', '正式一点', '口语一点', '简短一点', '精简')
        is_polish_intent = any(keyword in message for keyword in polish_keywords)

        # 润色/补充细节意图：有表单上下文时润色；或当前已处于生涯/胶囊表单页时，就地润色回填，不再二次跳转
        if is_polish_intent and (form_context or is_form_page):
            return process_polish(message, form_context, history)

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
        if interview_mode:
            user_content = f'访谈模式，归属用户 uid={interview_target_uid}\n{user_content}'
            # 注入归属用户生日，让 AI 根据"几年前""多少岁"反推时间
            try:
                owner_profile = get_userinfo_by_uid(interview_target_uid) if interview_target_uid else {}
                birthday = str(owner_profile.get('birthday') or '').strip()
                nickname = str(owner_profile.get('nickname') or owner_profile.get('nick_name') or '').strip()
                if birthday:
                    user_content = f'归属用户昵称={nickname or "未命名"}，生日={birthday}\n{user_content}'
                else:
                    user_content = f'归属用户昵称={nickname or "未命名"}，生日=未填写\n{user_content}'
            except Exception:
                pass
            if isinstance(draft, dict) and draft:
                draft_json = json.dumps(draft, ensure_ascii=False)
                user_content = (
                    f'用户已明确确认以下草稿，请原样调用 add_career_event 写入（title/content/start_date/end_date/event_tag/is_stage 不得改写）：'
                    f'{draft_json}\n{user_content}'
                )

        messages = [{'role': 'system', 'content': INTERVIEW_PROMPT if interview_mode else SYSTEM_PROMPT}]

        history_limit = 30 if interview_mode else 8
        if history and isinstance(history, list):
            for item in history[-history_limit:]:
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
        if interview_mode:
            tools = [tool for tool in tools if (tool.get('function') or {}).get('name') == 'add_career_event']
        conversation = list(messages)
        seen_tool_call_keys = set()
        repeat_detected = False
        # 读工具推导出的跳转按钮，模型没给 action 时兜底
        suggested_action = {}

        for _round in range(MAX_TOOL_ROUNDS):
            raw = call_deepseek_with_tools(conversation, tools, max_tokens=8192, temperature=0.1)
            if raw is None:
                return {'success': True, 'message': 'success', 'data': _fallback_data()}

            tool_calls = raw.get('tool_calls') or []
            if not tool_calls:
                # 工具调用流程的最后一步：尝试解析 JSON
                content_text = (raw.get('content') or '').strip()
                if content_text and '<||DSML||' not in content_text:
                    parsed = _try_parse_ai_response(content_text)
                    if parsed is not None:
                        logger.info(f'[AI] 工具调用后返回 JSON | action_type={parsed.get("action", {}).get("type", "none")} | content_len={len(parsed.get("content", "") or "")}')
                        return {'success': True, 'message': 'success', 'data': _apply_suggested_action(parsed, suggested_action)}

                # 工具调用后返回纯文本或空 content，用非 JSON 模式重试，
                # 但这次加上明确的 JSON 输出指令，确保生成 action 按钮
                logger.info('[AI] 工具调用后未返回 JSON，用 JSON 模式重试')
                retry_messages = list(conversation)
                retry_messages.append({
                    'role': 'system',
                    'content': '请根据上方工具返回的数据，用 JSON 格式回复用户。必须包含 content 和 action 字段。如果在工具结果中找到了 event_id，action 必须设为 type=navigate + path="/pages/career/sub/eventDetail" + eventId + label="查看详情"。如果需要滚动时间轴，action 必须设为 type=scrollToDate + year + month。不要只回复纯文本而不带 action。'
                })
                final_json = call_deepseek(retry_messages, max_tokens=8192, temperature=0.1, use_json=True)
                if final_json:
                    parsed = _try_parse_ai_response(final_json)
                    if parsed is not None:
                        logger.info(f'[AI] JSON 模式重试成功 | action_type={parsed.get("action", {}).get("type", "none")}')
                        return {'success': True, 'message': 'success', 'data': _apply_suggested_action(parsed, suggested_action)}
                    # 重试返回非 JSON 纯文本，直接展示
                    return {'success': True, 'message': 'success', 'data': {'content': final_json, 'action': suggested_action or _default_action()}}

                # JSON 重试也失败，用原始文本兜底
                if content_text and '<||DSML||' not in content_text:
                    return {'success': True, 'message': 'success', 'data': {'content': content_text, 'action': suggested_action or _default_action()}}
                return {'success': True, 'message': 'success', 'data': _fallback_data()}

            # 把 assistant 的 tool_calls 消息回填，供模型在下一轮理解工具结果
            conversation.append(_build_assistant_message(raw))

            pending_confirm = None
            tool_result_messages = []
            for tool_call in tool_calls:
                tool_call_id = str(tool_call.get('id', '')).strip()
                function_obj = tool_call.get('function', {})
                tool_name = str(function_obj.get('name', '')).strip()
                arguments = _parse_tool_arguments(function_obj.get('arguments', ''))

                if tool_name in WRITE_TOOLS or tool_name in NAVIGATE_TOOLS:
                    pending_confirm = {'tool_name': tool_name, 'arguments': arguments}
                    break
                # 同一读工具同参数重复调用，说明模型陷入推断循环（常见于称谓找人误用工具），标记后提前收尾
                call_key = f'{tool_name}:{json.dumps(arguments, ensure_ascii=False, sort_keys=True)}'
                if call_key in seen_tool_call_keys:
                    repeat_detected = True
                seen_tool_call_keys.add(call_key)
                result = execute_read_tool(tool_name, arguments, uid)
                if result.get('success'):
                    candidate = _suggest_action_from_read_tool(tool_name, arguments, result.get('data'))
                    if candidate:
                        suggested_action = candidate
                tool_result_messages.append({
                    'role': 'tool',
                    'tool_call_id': tool_call_id,
                    'content': json.dumps(result, ensure_ascii=False),
                })

            if pending_confirm:
                if interview_mode and not _is_interview_confirmed(message):
                    blocked = _default_action()
                    return {'success': True, 'message': 'success', 'data': {
                        'content': '先不急着写哦，你再看看上面整理的内容，没问题的话跟我说"就这么记"，我再帮你存进生涯～',
                        'action': blocked,
                    }}
                return _build_navigate_response(pending_confirm['tool_name'], pending_confirm['arguments'], interview_mode)

            conversation.extend(tool_result_messages)

            if repeat_detected:
                logger.info(f'[AI] 检测到重复工具调用，提前结束工具循环 | uid={uid}')
                break

        # 工具轮次耗尽或检测到循环：不再提供工具，强制模型基于已有信息收尾，避免直接兜底
        logger.info(f'[AI] 工具循环结束但未产出回复，强制无工具收尾 | uid={uid} | repeat={repeat_detected}')
        conversation.append({
            'role': 'system',
            'content': (
                '工具调用已结束，禁止再调用任何工具。请立即基于已有信息用 JSON 格式回复用户（必须包含 content 和 action 字段）。'
                '如果用户的问题涉及亲属称谓（爷爷/奶奶/外公/外婆/三娘/二大爷等），不要再用工具推断，'
                '直接把称谓原文放入 action.appellation，type 设为 find_user，label 填"查找{称谓原文}"，由系统按家族关系链定位。'
                '如果工具结果表明族谱中没有对应的人或没有相关数据，content 要坦诚告诉用户族谱里还没有这个记录，并温和引导用户去族谱补充，不要编造，更不要回复"不太理解需求"之类的话。'
                '如果工具数据已足够回答，就用口语自然总结。'
            )
        })
        final_raw = call_deepseek_with_tools(conversation, None, max_tokens=8192, temperature=0.1)
        if final_raw:
            final_text = (final_raw.get('content') or '').strip()
            if final_text and '<||DSML||' not in final_text:
                parsed = _try_parse_ai_response(final_text)
                if parsed is not None:
                    logger.info(f'[AI] 强制收尾成功 | action_type={parsed.get("action", {}).get("type", "none")} | content_len={len(parsed.get("content", "") or "")}')
                    return {'success': True, 'message': 'success', 'data': _apply_suggested_action(parsed, suggested_action)}
                return {'success': True, 'message': 'success', 'data': {'content': final_text, 'action': suggested_action or _default_action()}}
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


def process_polish(message: str, form_context: Optional[Dict] = None,
                   history: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """
    润色助手：根据用户指令和表单上下文润色标题和内容，支持基于对话历史多轮调整。
    """
    try:
        title = ''
        content = ''
        if form_context and isinstance(form_context, dict):
            title = str(form_context.get('title', '')).strip()
            content = str(form_context.get('content', '')).strip()

        user_message = f"【原文标题】{title}\n【原文内容】{content}\n【用户指令】{message}"

        messages = [{'role': 'system', 'content': POLISH_PROMPT}]
        # 带上最近几轮对话，让多轮润色能在上一版结果上继续调整
        if history and isinstance(history, list):
            tail = [m for m in history[-6:] if isinstance(m, dict) and m.get('role') in ('user', 'assistant') and m.get('content')]
            messages.extend(tail)
        messages.append({'role': 'user', 'content': user_message})

        raw_response = call_deepseek(messages, max_tokens=4096, temperature=0.2)
        if not raw_response:
            return {'success': False, 'message': '润色服务暂不可用'}

        response_data = parse_ai_response(raw_response)
        if isinstance(response_data.get('action'), dict):
            response_data['action']['type'] = 'apply_polish'
            response_data['action']['label'] = '应用润色'
        logger.info(f'[AI] 润色完成 | content_len={len(response_data.get("content", ""))} | history={len(history) if isinstance(history, list) else 0}')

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
        from modules.familytree.service import resolve_appellation_term_to_uid_list, resolve_appellation_candidates_with_relation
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
        from modules.familytree.service import get_family_relations_summary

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
            logger.info(f'[AI] 家庭关系问题回复成功 | target_uid={target_uid} | question_len={len(question_text or "")}')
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
            logger.error(f'[AI] 分析API 返回 {response.status_code}: resp_len={len(response.text or "")}')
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
        'vad_silence_time': 2000,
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
# 访谈模式：口述断句判定
# ---------------------------------------------------------------------------
# 用户口述时，每段识别结果先过这里判断“这句话说完了没有”。
# 特点：轻量（几十 token）、低延迟（2.5s 超时）、失败一律按“没说完”处理，
# 由前端继续监听并把后续内容拼上来，绝不因为接口抖动打断用户。
INTERVIEW_HINT_COMPLETE = '好，我开始整理这段经历。'
INTERVIEW_HINT_INCOMPLETE = '嗯，你继续说，我在听。'

INTERVIEW_UTTERANCE_PROMPT = """你是青灵访谈的“断句判断器”。用户正在口述一段人生经历，系统会在用户每次停顿后把已识别到的一段话交给你，你只判断它是否已经能整理成一条完整的生涯经历。

判断为 incomplete（还没说完）的典型情况：
- 结尾停在连接词、转折词或悬空词，例如“然后”“后来”“所以”“但是”“因为”“还有”“就是”“其实”“结果”“接着”“把”“被”“跟”“和”“对”“给”“在”“是”“有”“的”“了”；
- 只说了半句，缺主语、缺谓语或缺宾语，明显还有下文；
- 时间、地点、人物刚提到就断了；
- 整段只是语气词，例如“嗯”“啊”“哦”。

判断为 complete（说完了）的典型情况：
- 有比较完整的主谓宾，并且交代了一件具体的事、一个阶段或一种感受；
- 结尾是自然收束的语气，例如“就这样”“后来就再也没去过”“那时候挺开心的”。

只输出 JSON：{"status":"complete"} 或 {"status":"incomplete"}，不要输出任何解释。"""


def check_interview_utterance(text: str, segment_count: int = 1, elapsed_ms: int = 0,
                              recent: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """访谈模式「说完没」判定。返回 status=complete/incomplete 与给用户的一句提示。"""
    content = str(text or '').strip()
    if not content:
        return {'success': True, 'data': {'status': 'incomplete', 'hint': '', 'reason': 'empty'}}
    if not DEEPSEEK_API_KEY:
        return {'success': True, 'data': {'status': 'incomplete', 'hint': '', 'reason': 'no_api_key'}}

    meta_lines = [
        f'累计识别段落数：{max(int(segment_count or 1), 1)}',
        f'累计字数：{len(content)}',
    ]
    if elapsed_ms and int(elapsed_ms) > 0:
        meta_lines.append(f'距首次开口：{int(elapsed_ms) // 1000} 秒')

    recent_lines = []
    if isinstance(recent, list):
        for item in recent[-2:]:
            if not isinstance(item, dict):
                continue
            snippet = str(item.get('content') or '').strip()[:60]
            if not snippet:
                continue
            role = '用户' if str(item.get('role')) == 'user' else '青灵'
            recent_lines.append(f'{role}：{snippet}')

    user_parts = list(meta_lines)
    if recent_lines:
        user_parts.append('最近对话：\n' + '\n'.join(recent_lines))
    user_parts.append('待判断的口述内容：\n' + content)

    messages = [
        {'role': 'system', 'content': INTERVIEW_UTTERANCE_PROMPT},
        {'role': 'user', 'content': '\n'.join(user_parts)},
    ]

    started_at = time.time()
    try:
        response = requests.post(
            f'{DEEPSEEK_API_BASE_URL}/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
            },
            json={
                'model': DEEPSEEK_MODEL,
                'messages': messages,
                'max_tokens': 32,
                'temperature': 0,
                'response_format': {'type': 'json_object'},
            },
            timeout=2.5,
        )
        cost_ms = int((time.time() - started_at) * 1000)
        choices = response.json().get('choices', [])
        raw = (choices[0].get('message', {}).get('content') if choices else '') or ''
        parsed = json.loads(raw)
        status = str(parsed.get('status') or '').strip().lower()
        if status not in ('complete', 'incomplete'):
            raise ValueError('invalid status')
        logger.info(f'[AI] 访谈断句判定 | status={status} | text_len={len(content)} | cost_ms={cost_ms}')
        return {
            'success': True,
            'data': {
                'status': status,
                'hint': INTERVIEW_HINT_COMPLETE if status == 'complete' else INTERVIEW_HINT_INCOMPLETE,
                'reason': 'model',
            },
        }
    except requests.exceptions.Timeout:
        logger.info(f'[AI] 访谈断句判定超时 | text_len={len(content)}')
        return {'success': True, 'data': {'status': 'incomplete', 'hint': '', 'reason': 'timeout'}}
    except Exception as error:
        logger.info(f'[AI] 访谈断句判定失败 | text_len={len(content)} | error={type(error).__name__}')
        return {'success': True, 'data': {'status': 'incomplete', 'hint': '', 'reason': 'error'}}


# ---------------------------------------------------------------------------
# TTS 语音合成（委托给 backend/shared/tts_synthesis.py 统一实现）
# ---------------------------------------------------------------------------
# 文本清洗 / 断句 / 百炼调用 / 复刻音色合成 全部下沉到 shared/tts_synthesis.py，
# 由 AI 助手与 AI 分身模块共享同一套实现，避免行为分叉。
# 此处保留 synthesize_tts 函数签名以兼容 router.py 现有引用。
def synthesize_tts(text: str) -> Dict[str, Any]:
    """对外暴露的 TTS 合成入口（青灵助手默认音色）。

    内部委托给 shared.tts_synthesis.synthesize_tts，不传 voice_id 即走默认音色链路。
    """
    return _shared_synthesize_tts(text)

