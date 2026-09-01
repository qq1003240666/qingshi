# AI 分身（AI Avatar）实现规划

更新时间：2026-08-28

> 本文档为 AI 分身功能的完整实现规划，确认后按"实现步骤"小节顺序落地代码。

## 零、已确认事项（2026-08-28 用户确认）

### 0.1 百炼 WorkspaceId 说明

当前 `backend/config.py` 和 `backend/.env` 中**没有**配置 `DASHSCOPE_WORKSPACE_ID`。

WorkspaceId 的作用：
- 百炼声音复刻的接口地址必须使用专属域名 `https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/customization`，旧域名 `dashscope.aliyuncs.com` 已不推荐使用声音复刻，且未来会废弃。
- 现有青灵助手 TTS 走的是老域名 `dashscope.aliyuncs.com`，仍可正常工作，但声音复刻必须使用带 WorkspaceId 的新域名。

WorkspaceId 的获取位置：
- 登录阿里云百炼控制台 → 点击任意「业务空间」进入 → 地址栏 URL 或页面顶部可看到 Workspace ID（字母数字混合串）
- 也可在「业务空间列表」页每个空间卡片上找到 WorkspaceId 字段
- 参考：[官方文档 如何获取 WorkspaceId](https://help.aliyun.com/zh/model-studio/obtain-the-app-id-and-workspace-id)

WorkspaceId 已由用户提供（2026-08-28）：
- 地域：华北2（北京）
- 业务空间ID：`llm-qf33j64o6kdwaml5`
- API Host：`llm-qf33j64o6kdwaml5.cn-beijing.maas.aliyuncs.com`

写入 `backend/.env`：
```
DASHSCOPE_WORKSPACE_ID=llm-qf33j64o6kdwaml5
```
同时 `backend/config.py` 从环境变量读取并构造复刻 URL。

### 0.2 录音范本文本（约200字，约15秒）

```
岁月如梭，我走过了许多风景，也留下了很多故事。
我喜欢在清晨的阳光里读一本书，喜欢在黄昏的海边听浪声。
我相信真诚待人，也相信努力总会有回报。
每一段经历都让我成长，每一次相遇都让我感动。
家人的陪伴是我最温暖的港湾，朋友的鼓励是我前行的动力。
我希望把这些记忆都好好地珍藏，留给未来的自己慢慢回味。
```

若你想调整语气、内容或长短，可直接告诉我修改方向。

### 0.3 chat.vue 功能按钮确认

分身对话页需要两个功能按钮：
1. 清空历史按钮：清空当前会话的本地消息列表
2. 语音开关按钮：控制 AI 回复是否自动触发 TTS 播放（复用青灵助手 ttsEnabled 开关的交互逻辑，状态独立持久化，key 用 `avatar_ttsEnabled`）

### 0.4 体验用户处理

体验用户不能创建 AI 分身（沿用现有 write 限制机制即可，因体验用户无虚拟用户可管理，无被管理用户，创建按钮自然无可选目标，无需新逻辑），但可以找其他已开启陌生人访问的 AI 分身对话。

### 0.5 多分身入口交互

某用户在入口有多个分身时，显示弹出弹层列出所有可访问的分身（头像 + 名字 + 类型标签），用户点击选择后跳转 chat.vue。

## 一、功能概述

用户可创建一个或多个 AI 分身（含本人/虚拟用户/被管理用户），其他用户在族谱、组织关系树、生涯页等入口可见入口按钮，进入独立对话页与该分身对话。对话文本基于分身所属用户的生涯信息 + 个性化 skill 生成；点击喇叭按钮使用复刻的私人音色进行 TTS 合成。

核心能力：
- 用户填写 10 题问卷生成性格 skill
- 用户录制 10~20 秒音频送百炼 `voice-enrollment` 复刻音色，保存 voice_id
- 其他用户在指定入口可见入口按钮，权限受 `stranger_access` 控制
- 管理员（分身所属用户本人或 `manage_uids` 内用户）始终可直接对话
- 对话走 DeepSeek，TTS 走百炼 cosyvoice-v3.5-flash + 复刻 voice_id
- TTS 用量沿用 `ai_tts_usage` 集合，每月 5000 字限额，1 号自动重置

## 二、目录结构

### 后端

```
backend/modules/aiAvatar/
├── __init__.py
├── router.py          # FastAPI 路由
├── service.py         # 业务逻辑（创建/查询/管理/对话/TTS用量）
├── skill_builder.py   # 问卷答案 → skill 文本（调 DeepSeek）
├── voice_clone.py     # 百炼声音复刻 HTTP 调用 + 异步任务
├── avatar_tts.py      # 百炼 cosyvoice-v3.5-flash TTS 调用（用 voice_id）
└── docs/
    └── ai-avatar-api.md
```

注册到 `backend/app.py` 的 FastAPI 应用，路由前缀 `/ai_avatar`。

### 前端

```
pages/aiAvatar/
├── list.vue           # 我的分身列表（发现页入口）
├── create.vue        # 3 步创建向导（录音+问卷+权限命名）
├── chat.vue          # 对话页（基于 ai.vue 复刻）
├── detail.vue        # 分身管理详情（编辑skill/重录声音/改权限/删除）
└── useAvatarChat.js  # 对话逻辑 composable
```

`pages.json` 中新增上述 4 个页面注册。

入口按钮（在以下文件添加）：
- `pages/relationshipTree/relationshipTree.vue` 左侧菜单
- `pages/discover/organization/tree/index.vue` 左侧菜单
- `pages/career/career.vue` 顶部按钮
- `pages/career/careerDetail.vue` 顶部按钮

发现页入口（`pages/discover/discover.vue`）新增"AI 分身"卡片，跳转 `pages/aiAvatar/list.vue`。

## 三、数据模型

### MongoDB 集合 `ai_avatar`

在 `backend/db/init_mongodb.py` 加初始化与索引。

字段结构：

| 字段 | 类型 | 说明 |
|---|---|---|
| `_id` | ObjectId | 主键 |
| `owner_uid` | string | 创建者 uid（操作分身的人） |
| `target_uid` | string | 分身所属用户 uid |
| `target_type` | string | `'self'` / `'virtual'` / `'managed'` |
| `target_user_info` | object | `{nickname, avatar}` 快照 |
| `avatar_name` | string | 分身名称 |
| `avatar_icon` | string | 分身图标 URL |
| `voice_id` | string | 百炼复刻返回的音色ID |
| `voice_status` | string | `'pending'` / `'success'` / `'failed'` |
| `voice_task_id` | string | 后端任务追踪 ID（用 uuid） |
| `voice_error` | string | 复刻失败时的错误信息 |
| `voice_sample_oss` | string | 录音样本 OSS URL |
| `voice_model` | string | `'cosyvoice-v3.5-flash'`，TTS 时必须一致 |
| `skill_text` | string | LLM 生成的性格 skill 文本 |
| `skill_raw_answers` | object | 问卷原始答案 JSON（便于重新生成） |
| `career_scope` | string | `'full'` / `'shared'` |
| `shared_id` | string | 当 `career_scope='shared'` 时 |
| `permission` | object | `{stranger_access: bool, visible_entries: [entry_key]}` |
| `status` | string | `'creating'` / `'active'` / `'disabled'` |
| `create_step` | int | 1~3 创建进度 |
| `created_at` | datetime | |
| `updated_at` | datetime | |

索引：
- `{owner_uid: 1, status: 1}` 我创建的分身列表
- `{target_uid: 1, status: 1, 'permission.visible_entries': 1}` 按入口查可见分身
- `{voice_task_id: 1}` 任务追踪（唯一）

`entry_key` 取值：`'family_tree'` / `'org_tree'` / `'career'` / `'career_detail'`

### 不新增的集合

- TTS 用量复用 `ai_tts_usage`，按 `uid` 计费（发起对话的用户承担字数）。
- 生涯信息读取复用 `career_timeline` + `career_events` + `share_career`。

## 四、后端 API 设计

路由前缀 `/ai_avatar`，所有接口走 `auth_deps` 鉴权拿当前 `uid`。

### 创建管理

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/create` | 初始化分身记录，返回 `avatar_id`。请求体：`{target_uid, target_type}` |
| POST | `/upload_voice` | 上传录音样本（multipart），返回 oss_url |
| POST | `/clone_voice` | 触发复刻。请求体：`{avatar_id, oss_url}`。同步立即返回 pending，后台任务调百炼 |
| GET | `/voice_status` | 查询复刻状态。参数 `avatar_id`。返回 `{voice_status, voice_id?, voice_error?}` |
| POST | `/save_skill` | 保存问卷答案并生成 skill。请求体：`{avatar_id, answers}` |
| PUT | `/update_skill` | 手动修改 skill。请求体：`{avatar_id, skill_text}` |
| POST | `/set_permission` | 设置权限与命名完成创建。请求体：`{avatar_id, avatar_name, avatar_icon?, permission, career_scope, shared_id?}` |
| GET | `/list` | 当前用户创建的所有分身，按 `target_type` 分组 |
| GET | `/detail` | 分身详情。参数 `avatar_id` |
| POST | `/reclone_voice` | 重新上传录音触发复刻。请求体：`{avatar_id, oss_url}` |
| PUT | `/update_permission` | 更新权限 |
| DELETE | `/delete` | 删除分身（同时调百炼 delete_voice 清理音色） |

### 对话与 TTS

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/visible` | 查询某入口下某 target_uid 可见的分身。参数 `entry, target_uid` |
| POST | `/chat` | 与分身对话。请求体：`{avatar_id, message, history?}` |
| POST | `/tts` | 分身语音合成。请求体：`{avatar_id, text}` |

### 响应规范

所有接口返回 `shared/response.py` 的统一结构：`{success, message, data}`。

## 五、前端页面结构

### `pages/aiAvatar/list.vue` 我的分身列表

- 顶部"创建分身"按钮 → `pages/aiAvatar/create.vue`
- 列表按 `target_type` 分 3 组：本人 / 虚拟用户 / 被管理用户
- 每项显示头像、分身名、状态标签（active/creating/disabled）
- 点击进入 `pages/aiAvatar/detail.vue`

### `pages/aiAvatar/create.vue` 3 步创建向导

底部固定 3 个步骤指示器，每步可独立保存草稿，断点续传。

#### 步骤 1：选择身份 + 录制上传 + 触发复刻
- 下拉选择目标用户（默认本人）：调 `/ai_avatar/list_target_users` 候选
- 显示范本文本（前端硬编码 200 字左右的中文范本）
- 麦克风录音（复用 `useAsrVoice.js` 的 RecorderManager 配置，但输出文件而非实时帧）
- 录完上传 `/ai_avatar/upload_voice`，得到 oss_url
- 调 `/ai_avatar/create`（带 target_uid+target_type）创建分身，得到 avatar_id
- 调 `/ai_avatar/clone_voice`（avatar_id+oss_url）触发复刻
- 显示"等待声音复刻"卡片 + 刷新按钮
- 点刷新调 `/ai_avatar/voice_status?avatar_id=xxx` 查 DB：
  - `pending` → 提示"复刻进行中"，下一步置灰
  - `success` → 启用"下一步"按钮
  - `failed` → 显示错误，提供"重新录制"按钮

#### 步骤 2：问卷 + 生成 skill
进入此步前强制校验 voice_status=success
- 渲染 10 题问卷（题库见下方"题库"）
- 提交调 `/ai_avatar/save_skill`，后端调 DeepSeek 生成 skill_text
- 展示生成的 skill 文本，textarea 可手动编辑
- "上一步"/"下一步"按钮

#### 步骤 3：权限 + 命名 + 完成
- 复选可见入口（family_tree / org_tree / career / career_detail）
- 陌生人访问开关
- 生涯读取范围选择（全部生涯 / 指定分享ID）
- 选 shared 时下拉选已有 share_id（调现有生涯分享列表接口）
- 分身名称输入 + 头像选择（默认用 target 用户头像）
- 提交调 `/ai_avatar/set_permission` 激活
- 完成提示："AI 分身已创建，可在生涯页面查看入口"

### `pages/aiAvatar/chat.vue` 对话页

基于 `pages/ai/ai.vue` 复刻，保留：
- 消息气泡布局
- TTS 喇叭按钮（4 态：未播放/合成中/播放中/暂停）
- 语音输入按钮（复用 `useAsrVoice.js`）
- `useTtsPlayer.js` + `ttsFileCache.js` 缓存机制

替换内容：
- 顶部头像 + 名字 → 分身的 `target_user_info.avatar` + `avatar_name`
- 接口从 `/ai/chat` 改为 `/ai_avatar/chat`
- TTS 接口从 `/ai/tts` 改为 `/ai_avatar/tts`，传 `avatar_id`
- 进入参数：`avatar_id`（onLoad 接收）
- onLoad 调 `/ai_avatar/detail?avatar_id=xxx` 拉分身信息展示

### `pages/aiAvatar/detail.vue` 分身管理

- 展示分身信息（头像、名字、状态、voice_status）
- skill 文本：textarea 可编辑 → 保存调 `/ai_avatar/update_skill`
- 录音样本：可听 + 重新录制按钮 → 调 `/ai_avatar/reclone_voice`
- 权限设置：复选入口 + 陌生人开关 → 调 `/ai_avatar/update_permission`
- 删除按钮：确认后调 `/ai_avatar/delete`

## 六、关键流程

### 创建向导完整流程

```
[步骤1]
用户选目标用户 → 开麦录音 → 上传oss → /create(创建草稿) → /clone_voice(触发复刻)
       ↓
   显示"等待复刻"卡片，刷新按钮（不轮询）
       ↓
   用户点刷新 → /voice_status 查DB
       ↓                        ↓ pending → 继续等待
       ↓                        ↓ failed → 重新录制
       ↓ success
       ↓
[步骤2] 10题问卷 → /save_skill → 展示skill可编辑
       ↓
[步骤3] 选入口/陌生人开关/生涯范围/分身名 → /set_permission 激活
       ↓
   弹窗"AI分身已创建，可在生涯页面查看入口"
```

### 对话访问校验流程

```
用户B在某入口看到A的AI分身按钮
       ↓
前端调 /ai_avatar/visible?entry=family_tree&target_uid=A
       ↓
后端查 ai_avatar 集合：target_uid=A, status=active, visible_entries含entry
       ↓
对每个候选分身校验B的访问权：
  - B.uid == A → 直接放行
  - B.uid in A.manage_uids → 直接放行（调 can_manage_target_user）
  - 否则要求 permission.stranger_access=true 才放行
       ↓
返回可用分身列表（如多个分身可让用户选）
       ↓
用户B点击分身 → 跳 chat.vue?avatar_id=xxx
```

### 对话生成流程

```
用户B在 chat.vue 发送消息
       ↓
前端调 /ai_avatar/chat {avatar_id, message, history}
       ↓
后端：
1. 加载 avatar 文档，二次校验 B 访问权
2. 按 career_scope 读生涯：
   - full → 复用 _read_career_list(target_uid) 拿事件摘要
   - shared → 复用 get_shared_career(shared_id) 拿事件列表
3. 组装 system prompt：
   === avatar.skill_text ===
   + 生涯事件摘要（标题/日期/标签/内容片段）
   + 硬规则：
     - 只能基于以上生涯记录回答，不能编造
     - 被问到未记录的事：回复"这件事我还没记录，你可以问XX本人"
     - 不使用列表、emoji、表格、#标题及特殊字符，尽量口语化
     - 回复要体现skill中的口语风格和价值观
4. 调 DeepSeek /v1/chat/completions（model=deepseek-v4-flash, temperature=0.3, response_format=json_object）
5. msg_sec_check 审核回复
6. 返回 {content, action:{type:'none'}}
```

### TTS 流程

```
用户B在 chat.vue 点喇叭
       ↓
前端调 /ai_avatar/tts {avatar_id, text}
       ↓
后端：
1. 加载 avatar 文档，校验 voice_status=success
2. 校验 ai_tts_usage 月度用量（B的uid，5000字/月）
3. 文本清洗 + 按句号分段（复用 _clean_for_tts / _split_sentences）
4. 逐段调百炼 cosyvoice-v3.5-flash TTS（voice=avatar.voice_id）
5. 返回分段 base64 WAV + usage 信息
6. 记录 ai_tts_usage.chars_used += 实际合成字数
```

## 七、百炼声音复刻 + TTS 实现细节

### 配置项（config.py 新增）

```python
# AI 分身声音复刻配置
DASHSCOPE_WORKSPACE_ID = str(os.getenv('DASHSCOPE_WORKSPACE_ID', '') or '').strip()
DASHSCOPE_VOICE_ENROLLMENT_URL = f'https://{DASHSCOPE_WORKSPACE_ID}.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/customization'
DASHSCOPE_VOICE_CLONE_MODEL = 'voice-enrollment'
DASHSCOPE_AVATAR_TTS_MODEL = 'cosyvoice-v3.5-flash'  # 复刻与TTS必须一致
DASHSCOPE_AVATAR_VOICE_PREFIX = 'qsvatar'  # 不超过10字符英数字
DASHSCOPE_AVATAR_VOICE_LANG = ['zh']
DASHSCOPE_AVATAR_VOICE_MAX_LEN = 10.0  # 秒
```

### 声音复刻 HTTP 请求（不引入 dashscope SDK，保持现有 requests 风格）

参考 Python SDK 字段，HTTP 实现：

```python
import requests
import uuid

def clone_voice(oss_url: str) -> tuple[str, str]:
    """
    调百炼声音复刻创建音色。
    返回 (voice_id, request_id)，失败抛异常。
    SDK 同步返回 voice_id，无回调。
    """
    prefix = DASHSCOPE_AVATAR_VOICE_PREFIX + uuid.uuid4().hex[:3]  # 不超10字符
    payload = {
        'model': DASHSCOPE_VOICE_CLONE_MODEL,
        'input': {
            'action': 'create_voice',
            'target_model': DASHSCOPE_AVATAR_TTS_MODEL,
            'prefix': prefix,
            'url': oss_url,
            'language_hints': DASHSCOPE_AVATAR_VOICE_LANG,
            'max_prompt_audio_length': DASHSCOPE_AVATAR_VOICE_MAX_LEN,
        }
    }
    resp = requests.post(
        DASHSCOPE_VOICE_ENROLLMENT_URL,
        headers={
            'Authorization': f'Bearer {DASHSCOPE_API_KEY}',
            'Content-Type': 'application/json',
        },
        json=payload,
        timeout=60,
    )
    if resp.status_code != 200:
        raise RuntimeError(f'voice clone failed: {resp.status_code} {resp.text[:500]}')
    data = resp.json()
    voice_id = data.get('output', {}).get('voice_id') or data.get('voice_id')
    if not voice_id:
        raise RuntimeError(f'voice_id missing in response: {data}')
    request_id = data.get('request_id', '')
    return voice_id, request_id
```

### 删除音色

```python
def delete_cloned_voice(voice_id: str) -> None:
    """删除百炼复刻音色。"""
    # 调 list_voice / delete_voice HTTP 等价实现
    # ...
```

### TTS 合成（沿用现有 _call_dashscope_tts_single 模式，但 model/voice 不同）

复用现有 `service.py:_call_dashscope_tts_single`，新增重载：

```python
def _call_dashscope_avatar_tts_single(text: str, voice_id: str) -> Optional[bytes]:
    """使用复刻音色合成单句音频。"""
    payload = {
        'model': DASHSCOPE_AVATAR_TTS_MODEL,
        'input': {
            'text': text,
            'voice': voice_id,  # 复刻返回的音色ID
            'format': 'wav',
            'sample_rate': 22050,
        }
    }
    # 其余与 _call_dashscope_tts_single 一致
```

### 后端异步任务实现

`/clone_voice` 接口逻辑：
1. 立即写 `voice_status='pending'`, `voice_task_id=uuid4()` 到 DB
2. 用 `fastapi.BackgroundTasks` 注册后台任务 `_do_clone_voice(avatar_id, oss_url)`
3. 立即返回 `{voice_status: 'pending', voice_task_id}` 给前端

`_do_clone_voice` 后台任务：
```python
def _do_clone_voice(avatar_id: str, oss_url: str):
    try:
        voice_id, request_id = clone_voice(oss_url)
        update_avatar(avatar_id, {
            'voice_status': 'success',
            'voice_id': voice_id,
            'voice_request_id': request_id,
        })
    except Exception as e:
        update_avatar(avatar_id, {
            'voice_status': 'failed',
            'voice_error': str(e)[:500],
        })
```

## 八、题库

共 10 题，分两组。

### C 口语风格（5 题）

1. 最常用的口头禅是什么？（如其实、那个、嗯）
2. 常用语气词有哪些？（如啊、哦、嘛）
3. 自称习惯？（我、咱、本人、姓名自称）
4. 称呼对方习惯？（你、您、亲、家人称谓）
5. emoji 和感叹号使用频率？（从不 / 偶尔 / 经常）

### D 价值观与生活（5 题）

6. 面对困难时的态度？（如车到山前必有路）
7. 生活中最重要的是什么？（健康 / 家庭 / 事业 / 自由 / 快乐）
8. 兴趣爱好有哪些？
9. 最喜欢聊什么话题？
10. 不喜欢什么话题？（政治 / 八卦 / 负能量 / 隐私）

### Skill 生成 prompt 模板

```python
SKILL_BUILDER_SYSTEM_PROMPT = """你是 AI 分身性格人设生成器。
根据用户填写的问卷答案，生成一段描述该用户性格和说话风格的人设 prompt。
人设 prompt 需包含：
1. 口语风格（口头禅、语气词、自称、称呼、emoji习惯）
2. 价值观与生活（面对困难的态度、最在意的事、兴趣爱好、喜欢/不喜欢的话题）
3. 整体说话风格总结

要求：
- 用第二人称"你"描述
- 不超过 300 字
- 不使用列表、emoji、表格、#标题及特殊字符
- 自然段落形式输出
"""
```

### Skill 完整 system prompt 拼装

```python
def build_chat_system_prompt(avatar, career_summary):
    return f"""{avatar.skill_text}

【你的生涯记录】
{career_summary}

【硬规则】
- 你只能基于以上生涯记录回答问题，不能编造未记录的事件
- 被问到不记录的事：回复"这件事我还没记录，你可以问{avatar.target_user_info.nickname}本人"
- 不使用列表、emoji、表格、#标题及特殊字符
- 尽量口语化
- 回复要体现性格和口语风格但保持真诚尊重"""
```

## 九、权限校验逻辑

### 创建分身时的目标用户候选

```python
def list_avatar_target_candidates(uid: str):
    """用户可为其创建分身的目标用户列表。"""
    candidates = []
    # 1. 本人
    user = get_userinfo_by_uid(uid)
    candidates.append({'target_uid': uid, 'target_type': 'self', 'nickname': user.nickname, 'avatar': user.avatar})
    # 2. 我创建的虚拟用户（tmp_user_profile 中 manage_uids 含 uid）
    tmp_users = db.tmp_user_profile.find({'manage_uids': uid})
    for tu in tmp_users:
        candidates.append({'target_uid': tu.uid, 'target_type': 'virtual', 'nickname': tu.nickname, 'avatar': tu.avatar})
    # 3. 我管理的真实用户（user_profile 中 manage_uids 含 uid）
    managed = db.user_profile.find({'manage_uids': uid})
    for mu in managed:
        candidates.append({'target_uid': mu.uid, 'target_type': 'managed', 'nickname': mu.nickname, 'avatar': mu.avatar})
    return candidates
```

### 对话访问校验

```python
def check_avatar_access(avatar, visitor_uid: str) -> bool:
    """校验 visitor_uid 是否有权访问此分身。"""
    if avatar.target_uid == visitor_uid:
        return True  # 分身所属用户本人
    target_user = get_userinfo_by_uid(avatar.target_uid)
    if can_manage_target_user(target_user, visitor_uid):
        return True  # 是分身所属用户的管理员
    if avatar.permission.get('stranger_access'):
        return True  # 开启了陌生人访问
    return False
```

## 十、入口按钮接入

### `pages/relationshipTree/relationshipTree.vue`

左侧菜单（`MainMenu.vue` 或新增菜单项）增加"AI 分身"按钮：
- 点击调 `/ai_avatar/visible?entry=family_tree&target_uid={当前树焦点用户uid}`
- 返回分身列表，多个则弹层让用户选
- 选中后 `uni.navigateTo` 到 `/pages/aiAvatar/chat?avatar_id=xxx`

### `pages/discover/organization/tree/index.vue`

同上，但 `entry=org_tree`。

### `pages/career/career.vue` 和 `pages/career/careerDetail.vue`

顶部按钮"AI 分身"：
- career.vue 用 `target_uid` = 当前登录用户
- careerDetail.vue 用 `target_uid` = 页面参数 uid
- 点击调 `/ai_avatar/visible?entry=career_detail&target_uid=xxx`
- 返回空 → toast "对方未开启 AI 分身"
- 返回有 → 跳 chat.vue

按钮显隐：
- 后端 `/ai_avatar/visible` 返回 `{has_avatar: bool}`，前端只渲染按钮不渲染空态
- 按钮固定显示（即使对方无分身），点击时弹 toast 提示

## 十一、实现步骤

### 阶段 1：后端基础（先做）

1. **config.py** 增加百炼复刻/TTS 配置项（WorkspaceId 等）
2. **db/init_mongodb.py** 增加 `ai_avatar` 集合初始化与索引
3. **modules/aiAvatar/__init__.py** 创建空文件
4. **modules/aiAvatar/voice_clone.py** 实现 `clone_voice` / `delete_cloned_voice`
5. **modules/aiAvatar/avatar_tts.py** 实现 `_call_dashscope_avatar_tts_single`
6. **modules/aiAvatar/skill_builder.py** 实现 skill 生成（调 DeepSeek）
7. **modules/aiAvatar/service.py** 实现业务逻辑函数：
   - `list_avatar_target_candidates`
   - `create_avatar_draft`
   - `trigger_voice_clone`（含 BackgroundTasks）
   - `get_voice_status`
   - `save_skill`
   - `update_skill`
   - `set_permission_and_activate`
   - `list_my_avatars`
   - `get_avatar_detail`
   - `reclone_voice`
   - `update_permission`
   - `delete_avatar`
   - `get_visible_avatars`
   - `check_avatar_access`
   - `chat_with_avatar`
   - `synthesize_avatar_tts`
8. **modules/aiAvatar/router.py** 注册全部路由
9. **app.py** 挂载 ai_avatar 路由

### 阶段 2：前端创建向导（再做）

10. **pages.json** 注册 4 个 aiAvatar 页面
11. **pages/aiAvatar/list.vue** 实现（含发现页跳转）
12. **pages/discover/discover.vue** 增加"AI 分身"卡片入口
13. **pages/aiAvatar/create.vue** 3 步向导
    - 步骤 1：录音组件（参考 `useAsrVoice.js` RecorderManager 配置）
    - 步骤 1：上传组件（参考现有 OSS 上传逻辑）
    - 步骤 1：刷新按钮 + 状态卡片
    - 步骤 2：问卷表单
    - 步骤 3：权限/命名/激活
14. **pages/aiAvatar/detail.vue** 管理页

### 阶段 3：前端对话页（最后）

15. **pages/aiAvatar/useAvatarChat.js** 抽出对话逻辑（参考 ai.vue）
16. **pages/aiAvatar/chat.vue** 复刻 ai.vue，替换接口与头部
17. **入口按钮接入**：
    - relationshipTree 左侧菜单
    - organization/tree 左侧菜单
    - career.vue 顶部按钮
    - careerDetail.vue 顶部按钮
18. **联调测试**

## 十二、风险与约束

### 技术约束

- 百炼声音复刻是同步 API（无回调），用 BackgroundTasks + 前端刷新按钮模拟异步体验
- 复刻时 `target_model` 必须与 TTS 时 `model` 一致 → 统一用 `cosyvoice-v3.5-flash`
- 青灵助手保留 `cosyvoice-v3-flash + longhuhu_v3` 不变，两套 TTS 并行
- 音频 OSS 路径必须公网可访问（百炼需下载），OSS bucket 不能做 referer 限制
- prefix 限 10 字符内英数字，规则 `qsvatar` + uuid 后 3 位
- WeChat RecorderManager.start() 必须在用户手势同步上下文调用（沿用现有经验）
- AI 回复必须经 msg_sec_check 审核后返回

### 配额限制

- 声音复刻有百炼侧配额（默认 50 个音色/工作空间），需监控；超限时前端引导用户删除旧分身
- TTS 用量沿用 `ai_tts_usage`，5000 字/月/用户（不区分青灵/分身，按 uid 计费）
- 录音样本走现有 OSS 上传，扣减资源配额（与图片/视频一致）
- 一段录音建议 10~20 秒，前端限制最长 30 秒

### 内容安全

- AI 分身回复必须显著标识"AI 模拟，非本人言论"（前端 chat.vue 头部加固定提示条）
- 问卷答案与 skill 文本入库前经 msg_sec_check
- AI 生成内容沿用现有规则：不用列表/emoji/表格/#标题/特殊字符，尽量口语化
- 严格禁止编造未记录事件（system prompt 硬规则约束）

### 兼容性

- 分身对话页 chat.vue 完整复刻 ai.vue 的语音输入逻辑（含 ASR WebSocket）
- TTS 播放复用 useTtsPlayer.js + ttsFileCache.js（8MB / 50 轮淘汰）
- H5 自动播放策略限制沿用现有方案（首播需用户点击解锁）

## 十三、用户确认状态

以上 5 项已全部确认（2026-08-28），确认结果已写入「## 零、已确认事项」章节。

补充说明：
- 百炼 WorkspaceId 目前代码中**未配置**，需用户登录阿里云百炼控制台获取后手动写入 `backend/.env`。若落地代码时未配置 WorkspaceId，声音复刻会失败并返回明确错误提示，不影响其他功能。
- 范本文本若后续需要调整，直接修改前端 `pages/aiAvatar/create.vue` 步骤 1 的硬编码文本即可，不涉及后端。
