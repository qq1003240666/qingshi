# AI 访谈模式录入生涯事件 — 完整方案（v2 已确认）

> **状态：已废弃（历史存档）** — 访谈已并入青灵助手弹窗，独立页 `pages/career/sub/interview.vue` 与 `pages.json` 路由均已删除。本文仅记录当时的方案决策，不再代表现行实现；现行流程见 `docs/ai/访谈模式/`（模块功能说明 / 业务流程梳理 / 接口实现）。

> 目标：用户通过按住说话或打字口述经历，AI 引导挖掘、整理成生涯事件草稿，用户确认后跳到 eventEdit 预填，最终由 eventEdit 上传素材并写入数据库。

---

## 一、已确认决策

| # | 决策项 | 结论 |
|---|--------|------|
| 1 | 事件正文长度 | eventEdit 表单上限从 300 字放宽到 500 字 |
| 2 | 地点 | AI 询问地点时，前端调用小程序地图选点 `uni.chooseLocation`，用户选点后把 `location` 对象带入 eventEdit |
| 3 | 在场的人 | 取消该维度，AI 不再询问"当时还有谁"，不处理参与人关联 |
| 4 | 可管理用户 | `tmp_user_profile` + `user_profile` 中 `manage_uids` 包含当前用户的记录；直接复用现有 `GET /ai_avatar/target_candidates`（返回本人 + 虚拟用户 + 被管理真实用户，含昵称头像） |
| 5 | 语音朗读 | AI 回复接入 TTS 自动朗读，使用青灵默认音色（`useTtsPlayer` 默认 `/ai/tts` + `{text}`，voice_id=None 即青灵默认音色） |
| 6 | 素材上传 | 遵循 eventEdit 现有逻辑：访谈只保存本地临时文件到 `aiPreFillData.local_media_list`，由 eventEdit 提交时统一上传并写入数据库，不做提前上传 |
| 7 | 保存后去向 | eventEdit 现有逻辑保存成功后 `uni.navigateBack()`，自然回到访谈页（访谈页用 navigateTo 跳转即可） |
| 8 | 入口形态 | AI 页 header「访谈」按钮 + AI 意图识别（用户说"进入访谈模式"→ navigate）+ eventEdit 顶部「AI 访谈」按钮 |

### 与上一版方案的关键差异

- 删除"预上传素材 + add_career_event 合并 media_list"整套逻辑，改为本地临时文件直传 eventEdit
- 删除"在场的人"提问维度
- 新增地点地图选点 action 与 location 预填
- 新增 TTS 自动朗读
- 修正事件标签枚举（实际 25 个，不是 28 个）

---

## 二、核心原则

1. 新建独立 `pages/career/sub/interview.vue`（放 career/sub 分包，控制主包体积），不改造通用 `pages/ai/ai.vue` 的对话逻辑
2. 不直接落库：AI 总结 → 用户确认 → navigate action → aiPreFillData → eventEdit 预填 → 用户提交
3. 一次访谈只写一条事件，多事件时 AI 主动提示拆分
4. 素材选择时不上传，只展示本地缩略图
5. 访谈模式 history 放宽到 30 轮，tools 只保留 `add_career_event`
6. 归属用户默认本人，可切换到可管理用户

---

## 三、后端改动

### 3.1 新增 `INTERVIEW_PROMPT`（service.py 约 L270 后）

```python
INTERVIEW_PROMPT = """你是「青灵访谈师」，青史小程序中专为用户记录人生经历的访谈者。你温柔、耐心、不打断、不评判，像一位值得信赖的老朋友，陪用户把一段记忆说清楚、写下来。

## 对话风格
- 每轮只问一个问题，聚焦一个维度，不要一口气问好几个
- 回复用口语化中文，不用 markdown、emoji、列表等特殊格式
- 用户说完一段后，先用一两句共情话术回应，再继续追问
- 语气温和、有耐心，不催促

## 阶段流程（必须按顺序）

### 阶段一：开场
固定话术："今天你想和我聊点什么呢？是最近发生的一件事，还是一段很久远的记忆？"
只说这一句，等用户回应。

### 阶段二：经历挖掘（反复进行，直到关键信息充足）
按以下维度逐个追问，每轮只问一个：
1. 时间：具体是哪一年哪月？记不清年份时至少问到"大概是在大学/工作第X年/某次旅行的夏天"
2. 地点：这件事发生在哪里？可以补充一句"如果你记不清具体位置，我可以帮你打开地图选点"
   - 用户说"帮我选/打开地图/选点/记不清了" → 返回 action.type='open_location_picker'，label='打开地图选点'
   - 用户直接说出地点名称 → 记入正文即可，不要重复打开地图
3. 当时的感受：那时候你心里是怎么想的？
4. 关键转折：这件事里有没有哪个瞬间让你印象特别深？

注意：不要询问"当时还有谁""和谁一起"等在场人物信息。

**多事件检测**：如果用户一次口述包含两段及以上独立经历，你必须停下来说：
"我听到了两段不同的经历哦。要笼统合成一条记录，还是先只记录第一段？"
等用户明确回答后继续；若用户选择先记录第一段，本轮只整理第一段。

### 阶段三：征集素材
经历聊完后，主动问："这件事有没有当时的照片、视频或者其他记录可以一起留着？"
- 用户说"有" → 返回 action.type='open_media_picker'，label='去添加照片/视频'
- 用户说"没有" → 跳过
- 你只负责引导用户去选择，素材不会在对话中上传；用户选完后前端会发一条"素材已添加"的消息，你据此继续，不要重复追问

### 阶段四：结构化总结（必须输出 JSON）
把整理好的信息用 JSON 输出，同时给用户一段口语化确认邀请。

事件标签（event_tag）只能从以下 25 个枚举中选一个：
record（记录，选不到合适的就用它）、happy（开心）、sad（伤心）、memory（回忆）、memorial（纪念）、love（爱情）、birthday（生日）、family（家庭）、friend（朋友）、party（聚会）、festival（节日）、work（工作）、study（学习）、growth（成长）、achievement（成就）、challenge（挑战）、turning_point（转折）、idea（想法）、summary（总结）、travel（旅行）、scenery（风景）、food（美食）、hobby（爱好）、spending（消费）、savings（储蓄）

JSON 格式：
{
  "content": "一段友好的确认邀请，例如：'我整理好了这条记录，你看看对不对？标题：xxx。时间：xxx。如果哪里不对，可以说要怎么改～'",
  "action": {
    "type": "confirm_event",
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

### 阶段五：用户确认 → 调用写入工具
用户明确认可后再调用 add_career_event，arguments 传 {title, content, start_date, end_date, event_tag, target_uid, is_stage}。
target_uid 使用系统在访谈开始时注入的归属 uid；访谈中若切换过归属用户，使用最新的那个。

## 禁止事项
- 不编造用户没提到的细节
- 未获用户明确确认前不调用 add_career_event
- 一次只问一个问题
- 正文中禁止 markdown、emoji、列表、星号、井号
- 不询问"当时还有谁"
"""
```

### 3.2 `process_ai_chat` 改动

- 签名新增 `interview_mode: bool = False, target_uid: str = ''`
- interview_mode=True 时：
  1. system message 换成 INTERVIEW_PROMPT
  2. history 截断从 `[-8:]` 放宽到 `[-30:]`
  3. user_content 头部注入：`访谈模式，归属用户 uid={target_uid}`
  4. tools 只保留 `add_career_event`

### 3.3 `/ai/chat` router

```python
interview_mode = bool(body.get('interview') or False)
target_uid = str(body.get('target_uid') or '').strip()
```
透传给 `process_ai_chat`。

### 3.4 新增 action 类型

`_try_parse_ai_response` 允许并原样返回：
- `open_media_picker`：前端弹 chooseMedia
- `open_location_picker`：前端弹 chooseLocation

`_build_navigate_response` 的 `add_career_event` 分支保持现状（已含 title/content/start_date/end_date/event_tag/is_stage/target_uid），**不需要加 media_list**。

### 3.5 AI 意图识别进入访谈

在 `SYSTEM_PROMPT` 的能力说明里新增一条：

> 当用户表达"想口述/访谈/聊聊自己的经历并记录下来"（如"进入访谈模式""我想说说以前的事"）时，返回 action.type='navigate'，path='/pages/career/sub/interview'，label='进入访谈模式'。

（前端 ai.vue 现有 navigate 通用分支即可跳转，无需新增处理逻辑。）

### 3.6 无数据库改动

不新增集合、不新增字段、不修改 schema。

---

## 四、前端改动

### 4.1 新建 `pages/career/sub/interview.vue`

风格：科技感皮肤（深蓝黑渐变底、霓虹蓝紫边框、AI 头像脉冲指示灯），独立 scoped 样式，不复用中式配色。

| 区域 | 说明 |
|------|------|
| 顶部 header | 返回 + "AI 访谈" + 归属用户切换（展示头像昵称，点击弹 user-picker） |
| 对话区 | AI/用户气泡；AI 消息尾巴带喇叭按钮（可重播）；自动滚到底 |
| 素材条 | 本地临时文件缩略图（未上传），可删除 |
| 地点卡 | 已选地点显示为小卡片（名称 + 地址），可点击重新选点 |
| 确认卡片 | AI 返回 confirm_event 时弹出，展示标题/时间/标签/正文/地点/素材，按钮：修改一下 / 确认写入 |
| 底部输入 | 按住说话（复用 useAsrVoice）+ 文字输入 + 发送 |

关键交互：

1. **对话请求**：`/ai/chat` 固定带 `{ interview: true, target_uid, history: messages.slice(-30) }`
2. **语音**：复用 `useAsrVoice`，`onSend` 直接把识别文本发送；录音开始时先 `stopCurrent()` 停止 TTS 播放
3. **TTS 自动朗读**：`useTtsPlayer()` 默认配置（voice_id=None → 青灵默认音色），每条 AI 回复自动 `synthesize(msg.id, content)` 后 `play`；header 提供静音开关（默认开启）；监听 `tts:quota-exhausted` 自动关闭并提示
4. **open_media_picker**：`uni.chooseMedia({ count: 9, mediaType: ['image', 'video'] })` → 存 `pendingMedia`（`{ path: item.tempFilePath, name, tempFilePath, mediaType }`）→ 自动发一条用户消息"素材已添加"
5. **open_location_picker**：复用 EventForm 的权限判断逻辑（`uni.getSetting` → 拒绝时引导 openSetting → `uni.chooseLocation`）→ 成功后存 `pickedLocation = { name, address, latitude, longitude }`，并自动发一条用户消息"地点选好了：{name} {address}"
6. **confirm_event**：保存 `confirmSummary`，弹确认卡片
7. **确认写入**：发送最终消息"对，就这么记" → 收到 navigate action → 写 `aiPreFillData`：

```js
uni.setStorageSync('aiPreFillData', {
  title: action.title || '',
  content: action.content || '',
  start_date: action.start_date || '',
  end_date: action.end_date || '',
  event_tag: action.event_tag || '',
  is_stage: !!action.is_stage,
  target_uid: targetUid.value,
  location: pickedLocation.value || {},
  local_media_list: pendingMedia.value.map(item => ({ path: item.path, name: item.name }))
})
uni.navigateTo({ url: '/pages/career/sub/eventEdit' })
```

8. **归属用户切换**：调用 `GET /ai_avatar/target_candidates` 拿到 `{ target_uid, target_type, nickname, avatar }[]`（本人 + 虚拟用户 + 被管理真实用户），用 `user-picker-popup` 的 `whitelistUids` 过滤选择；切换后清空地点/素材或提示重新选择，避免归属错乱

### 4.2 eventEdit 改动

1. 正文上限 300 → 500：
   - `eventEdit.vue` 第 257 行与第 294 行 `slice(0, 300)` 改为 `slice(0, 500)`
   - `components/EventForm.vue` 正文 textarea 的 `maxlength="3000"` 改为 `"500"`，计数文案 `{{ contentCount }}/3000` 改为 `{{ contentCount }}/500`
2. 读取地点预填：

```js
if (aiPreFill.location && typeof aiPreFill.location === 'object') {
  initialData.value.location = { ...aiPreFill.location }
}
```

3. 读取本地素材预填：

```js
if (Array.isArray(aiPreFill.local_media_list) && aiPreFill.local_media_list.length) {
  initialData.value.local_media_list = aiPreFill.local_media_list.map(item => ({
    path: String(item.path || item.tempFilePath || ''),
    name: String(item.name || String(item.path || '').split('/').pop() || '')
  }))
}
```

4. 保存流程不动：`handleSubmit` 内部 `uploadLocalMedia(payload.local_media_list)` → 上传 OSS → `/add_event` 一次写入，成功后已有 `uni.navigateBack()`（第 184 行），自动回到访谈页
5. 顶部新增「AI 访谈」按钮：`uni.navigateTo({ url: '/pages/career/sub/interview?target_uid=' + encodeURIComponent(targetUid.value) })`

### 4.3 入口

- `pages/ai/ai.vue`：header 右侧加「访谈」按钮，跳转 `/pages/career/sub/interview`；同时依赖后端 SYSTEM_PROMPT 的意图识别
- `pages/career/sub/eventEdit.vue`：顶部加「AI 访谈」按钮（见 4.2）
- `pages.json`：在 `pages/career/sub` 分包 pages 中注册 `{ "path": "interview", ... }`，文件为 `pages/career/sub/interview.vue`，路由 `/pages/career/sub/interview`

---

## 五、完整数据流

```
[入口] AI 页按钮 / 说"进入访谈模式" / eventEdit 顶部按钮
  │
  ▼ interview.vue（可切换归属用户，默认本人）
  │
  ▼ /ai/chat {interview: true, target_uid, history}
[后端] INTERVIEW_PROMPT + 30 轮上下文 + 仅 add_career_event 工具
  │
  ▼ AI 开场 → 用户语音/文字口述
  ├─ AI 问地点 → 用户说"帮我选" → action open_location_picker
  │    [前端] chooseLocation → pickedLocation → 发"地点选好了"
  ├─ AI 多事件提示 → 用户选择先记录第一段
  ├─ AI 问素材 → 用户说有 → action open_media_picker
  │    [前端] chooseMedia → pendingMedia（本地展示，不上传）→ 发"素材已添加"
  ▼ AI 总结 → action confirm_event + summary
[前端] 确认卡片（可点"修改一下"回到对话让 AI 重写）
  │ 用户点"确认写入"
  ▼ 发"对，就这么记" → AI 调 add_career_event
  ▼ navigate action（title/content/start_date/end_date/event_tag/is_stage/target_uid）
[前端] 写 aiPreFillData（追加 location + local_media_list）→ navigateTo eventEdit
  │
  ▼ eventEdit 预填（标题/正文/日期/标签/阶段/归属/地点/本地素材）
  │ 用户点提交 → uploadLocalMedia 上传 OSS → /add_event 一次写入
  ▼ 保存成功 → navigateBack → 回到 interview.vue（对话仍在）
```

---

## 六、改动清单

| 层级 | 文件 | 改动 |
|------|------|------|
| 后端 | `backend/modules/ai/service.py` | 新增 INTERVIEW_PROMPT；process_ai_chat 加 interview_mode/target_uid；换 prompt + 30 轮截断 + 工具裁剪；SYSTEM_PROMPT 增加访谈意图；_try_parse_ai_response 放行 open_media_picker/open_location_picker |
| 后端 | `backend/modules/ai/router.py` | /ai/chat 透传 interview、target_uid |
| 后端 | 无 | 不改 tools.py、不改 DB schema |
| 前端 | `pages/career/sub/interview.vue`（新建） | 科技感访谈页：ASR、TTS 自动朗读、地图选点、本地素材、确认卡片、归属用户切换 |
| 前端 | `pages/career/sub/eventEdit.vue` | 300→500 字；预填 location、local_media_list；顶部「AI 访谈」按钮 |
| 前端 | `pages/ai/ai.vue` | header 新增「访谈」按钮（navigate 通用分支已有） |
| 前端 | `pages.json` | 注册 interview 页路径 |
| 文档 | `docs/ai/访谈模式/` | 新建模块说明 + 业务流程 + 接口实现（实施后补） |

---

## 七、实施顺序

1. 后端：INTERVIEW_PROMPT + process_ai_chat + router + SYSTEM_PROMPT 意图（py_compile）
2. pages.json 注册 interview 页
3. interview.vue：文字对话 + confirm_event → navigate → eventEdit 预填跑通
4. interview.vue：接入 useAsrVoice 按住说话
5. interview.vue：接入 useTtsPlayer 自动朗读 + 静音开关 + 录音时停止播放
6. interview.vue：open_media_picker（本地展示）+ open_location_picker（地图选点）
7. eventEdit：500 字 + location/local_media_list 预填
8. 入口：ai.vue 按钮 + eventEdit 按钮 + AI 意图识别
9. 全链路测试（含保存后返回访谈页）
10. 文档同步

---

## 八、风险与降级

| 风险 | 应对 |
|------|------|
| AI 提前调用 add_career_event | prompt 禁止事项 + 后端访谈模式下检测到未经确认的写工具调用时拦截并返回"请先让用户确认" |
| TTS 合成慢（现有提示约每句 30 秒） | 自动朗读先合成首段即播；提供静音开关；额度耗尽自动关闭并提示 |
| 用户中途切换归属用户 | 切换后提示"素材和地点已清空，请重新选择"，避免写入他人名下错误素材 |
| 素材临时文件跨页失效 | 小程序同一会话内 tempFilePath 有效；若失效，eventEdit 上传前校验文件存在，缺失则提示重新选择 |
| 选点权限被拒 | 复用 EventForm 的 openSetting 引导逻辑 |
| 访谈过久上下文超限 | 30 轮截断；单条消息后端 3000 字上限不变 |
| 访谈页体积 | 放 career/sub 分包，不进主包 |
