# pages/message/message.vue 页面文档

## 页面定位

消息中心列表页，以 tab 分类展示用户的消息，支持分页加载、未读红点提醒、下拉刷新，并可通过点击跳转到消息详情页。

## 页面状态（state）

### 核心状态变量

| 变量 | 类型 | 说明 |
| --- | --- | --- |
| `activeTab` | `'all' \| 'received' \| 'sent' \| 'system'` | 当前激活的 tab，默认 `'all'` |
| `currentUid` | `string` | 当前登录用户 uid，从 Storage `myUid` 读取 |
| `loading` | `boolean` | 是否正在加载中，防止重复请求 |
| `loadError` | `string` | 加载失败时的错误信息展示 |
| `scrollTopMap` | `Record<string, number>` | 每个 tab 的滚动位置记录，tab 切换时恢复对应滚动位置 |
| `messageMap` | `Record<string, TabState>` | 每个 tab 的消息数据和分页状态的核心存储 |

### TabState 数据结构

```
{
  list: Array,        // 消息列表数据
  page: 1,            // 下一页页码（初始为 1，加载后 +1）
  hasMore: true,      // 是否还有更多数据
  initialized: false  // 是否已完成首次加载
}
```

### 计算属性

| 计算属性 | 说明 |
| --- | --- |
| `messageList` | 当前激活 tab 的消息列表 |
| `currentTabState` | 当前激活 tab 的完整状态对象 |
| `currentScrollTop` | 当前 tab 记录的滚动位置 |
| `showExperienceLoginBanner` | 当前用户是否为体验用户，控制底部登录横幅 |
| `loadMoreStatus` | `'loading'` / `'more'` / `'noMore'`，控制 `uni-load-more` 组件状态 |

---

## 显示逻辑

### 1. 页面结构

```
┌─ 顶部 Hero Panel（消息中心标题和副标题）
├─ 横向 Tab Bar（全部消息 / 接收消息 / 发送消息 / 系统消息）
├─ 消息列表区域（scroll-view）
│   ├─ 加载中状态（首次加载时）
│   ├─ 加载错误状态
│   ├─ 空数据占位
│   └─ 消息卡片列表
│       ├─ 左侧：发送者头像 + 未读红点
│       ├─ 中部：消息标题 + 摘要 + 发送者名称
│       └─ 右侧：发送时间 + 状态标签
│   └─ 底部加载更多（uni-load-more）
└─ 体验用户登录横幅（固定底部）
```

### 2. 状态驱动的显示逻辑

进入页面时 `messageMap[tab].initialized` 均为 `false`，按以下优先级展示 UI：

| 条件 | 展示内容 |
| --- | --- |
| `loading === true && messageList.length === 0` | "正在加载消息..." |
| `loadError !== '' && messageList.length === 0` | 错误信息文本 |
| `!loading && messageList.length === 0` | "当前分类暂无消息" |
| `messageList.length > 0` | 消息卡片列表 + 底部加载更多 |

### 3. 消息卡片展示规则

每条消息卡片展示以下信息：

| 卡片元素 | 数据来源 | 特殊处理 |
| --- | --- | --- |
| 发送者头像 | `getSenderAvatar()` | `sender_uid === 'system'` 时用系统图标；其他通过 `userCache` 获取，优先 `avatar_display_url` |
| 未读红点 | `shouldShowUnreadDot()` | 仅在当前用户是接收者且未在 `read_uids` 中时显示 |
| 消息标题 | `getMessageTitle()` | 按 `message_type` 映射中文标题，未知类型显示"消息通知" |
| 消息摘要 | `getMessageSummary()` | 按 `message_type` 生成不同摘要文本（见下方） |
| 发送者名称 | `getSenderName()` | `system` 显示"系统通知"，其他通过 `userCache` 查昵称 |
| 发送时间 | `messageItem.carete_at` | `formatDateTime()` 截取前 16 位（YYYY-MM-DD HH:mm） |
| 状态标签 | `getMessageStatusText() + getMessageStatusType()` | 按 `message_status` 展示不同文本和颜色 |

### 4. 消息类型对应的摘要文案

| message_type | 摘要模板 |
| --- | --- |
| `event_participant_invite` | `{发送者} 邀请你加入一段共同经历，确认后这段事件会同步进入对应人物生涯。` |
| `add_family_member` | `{发送者} 发起了一条添加家庭成员申请。` |
| `del_family_member` | `{发送者} 发起了一条删除家庭成员申请。` |
| `system_content_audit_reject` | 直接拼接 `payload.content` 字段文本 |
| 其他类型 | "点击查看消息详情" |

### 5. 状态标签样式映射

| message_status | 样式类名 | 颜色风格 | 显示文本 |
| --- | --- | --- | --- |
| `approval` | `status-chip-pending` | 黄色 | 审批中 |
| `approved` / `success` / `done` | `status-chip-approved` | 绿色 | 已完成 / 已审批 |
| `refuse` / `rejected` / `error` | `status-chip-rejected` | 红色 | 已拒绝 / 异常 |

### 6. 未读红点判断逻辑

```
shouldShowUnreadDot(messageItem):
  1. currentUid 不存在 → false
  2. sender_uid === currentUid（自己是发送者）→ false
  3. currentUid 不在 recv_uids 中（自己不是接收者）→ false
  4. currentUid 在 read_uids 中（已读）→ false
  5. 以上都不满足 → true（显示红点）
```

### 7. Tab 未读数量徽标

每个 tab 上显示该 tab 下未读消息的总数（红底白字）。计算方式：遍历该 tab 的 `list`，按 `shouldShowUnreadDot()` 过滤后取 `length`。

---

## 分页逻辑

### 分页参数

- 每页固定 `PAGE_SIZE = 20` 条
- 向 `/get_message_list` 传递 `{ tab, page, page_size: 20 }`
- 后端返回 `data.list` 为当前页数据，`data.has_more` 标记是否还有下一页

### 分页流程

```
fetchMessageList(tabValue, { reset })
  ↓
reset === true → 清空 list，page 重置为 1
reset !== true → 在现有 list 尾部追加新数据
  ↓
请求前校验：
  - loading === true → 直接 return（防止并发）
  - hasMore === false → 直接 return（无更多数据）
  ↓
请求成功：
  - 新数据去重合并（按 message_id 去重）
  - page 递增加 1
  - hasMore 更新，初始化标记为 true
```

### 触底加载

`scroll-view` 上绑定 `@scrolltolower="handleScrollToLower"`，`lower-threshold="120"` 表示距底部 120rpx 时触发加载下一页。

---

## 刷新逻辑

### 下拉刷新（Pull Down Refresh）

在 `pages.json` 中未对该页面开启 `enablePullDownRefresh`，但页面内通过 `onPullDownRefresh` 生命周期监听：

```
onPullDownRefresh:
  1. 清空当前 tab 的 list、重置 page 和 hasMore
  2. 重置滚动位置
  3. 重新请求第一页数据
  4. uni.stopPullDownRefresh() 停止下拉动画
```

### Tab 切换时的刷新

```
switchTab(tabValue):
  1. 更新 activeTab
  2. 若目标 tab 尚未初始化（initialized === false）
     → 请求第一页数据（reset = true）
  3. 若已初始化 → 直接切换，不重复请求
```

### 消息状态实时更新（跨页面通信）

- **发送方**：`messageDetail.vue` 在完成已读/审批操作后通过 `uni.$emit('updateOneMessageStatus', payload)` 广播
- **接收方**：`message.vue` 的 `onLoad` 中注册 `uni.$on` 监听
- **更新方式**：遍历所有 tab 的 list，按 `message_id` 匹配后合并新状态字段（`message_status`、`executed_status`、`executed_at`、`approval_groups`、`read_uids`）
- **注销**：`onUnload` 中调用 `uni.$off` 取消监听

---

## 区分消息逻辑

### 按 Tab 分类

后端 `/get_message_list` 接收 `tab` 参数，服务端层根据 `tab` 值构造不同的 MongoDB 查询条件（见 `backend/modules/message/service.py` 的 `build_message_list_query`）：

| tab 值 | 查询条件 |
| --- | --- |
| `all` | `sender_uid === currentUid` 或 `recv_uids` 包含 `currentUid` |
| `received` | `recv_uids` 包含 `currentUid` |
| `sent` | `sender_uid === currentUid` |
| `system` | `(sender_uid === 'system' 或 message_type 以 'system_' 开头)` 且 `recv_uids` 包含 `currentUid` |

### 按消息类型区分展示

前端按 `message_type` 字段做展示差异化，见上文"消息类型对应的摘要文案"和"状态标签样式映射"。新的消息类型需要同时更新 `getMessageTitle()` 和 `getMessageSummary()`。

---

## 加载逻辑

### 生命周期

```
onLoad:
  1. 读取 Storage 中的 myUid 作为 currentUid
  2. 注册 updateOneMessageStatus 全局事件监听
  3. 首次加载当前 tab 的消息数据（reset = true）

onShow:
  1. 重新读取 currentUid（处理从登录页回来后的 uid 变更）

onUnload:
  1. 取消 updateOneMessageStatus 监听
```

### 用户资料预热（warmMessageUsers）

每次获取消息列表后，自动收集列表中所有消息的 `sender_uid`（排除 `system`），批量调用 `getUserinfo()` 将发送者资料写入 `userCache`，确保头像和昵称即时展示，避免卡片渲染时逐个懒加载的闪烁。

### 加载更多状态机

`uni-load-more` 的 `status` 由 `loadMoreStatus` 计算：

| 条件 | status |
| --- | --- |
| `loading === true 且 tab 已初始化` | `'loading'` |
| `hasMore === true` | `'more'` |
| `hasMore === false` | `'noMore'` |
