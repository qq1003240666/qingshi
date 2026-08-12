# pages/message/messageDetail.vue 页面文档 & 消息数据字段规范

## 页面定位

消息详情页，展示单条消息的完整信息（发送者、时间、状态、消息内容），根据消息类型渲染不同的内容区域，支持审批操作。

---

## 一、消息数据字段（通用固定字段）

每条消息在 MongoDB `messages` 集合中的文档结构，除 `payload` 外，以下字段对所有消息类型**固定存在**，各自承担固定的业务角色：

```json
{
    "_id": "MongoDB 自动生成的文档 ID",
    "message_id": "消息唯一 id，格式 message_YYYYMMDDHHmmss_随机6位",
    "sender_uid": "发送者 uid，系统消息为 'system'",
    "recv_uids": ["接收者 uid 数组，可包含多个接收人"],
    "read_uids": ["已读用户 uid 数组，标记哪些接收者已查看"],
    "approval_groups": [ "审批组数组，无审批时为空数组 []" ],
    "biz_key": "业务唯一键，格式 {message_type}:{业务id},{关联uid}",
    "message_type": "消息类型标识（见下文枚举）",
    "message_status": "消息状态标识（见下文枚举）",
    "executed_status": "是否已执行完毕（布尔值）",
    "executed_at": "执行完成时间，未执行时为空字符串",
    "execute_message": "执行异常时的错误信息，正常为空",
    "carete_at": "消息创建时间（兼容旧拼写，格式 YYYY-MM-DD HH:mm:ss）",
    "created_at": "消息创建时间（推荐字段，同 carete_at）",
    "payload": { "消息业务负载数据，随 message_type 不同而不同" }
}
```

### 字段详细说明

#### `message_id`
- **作用**：消息唯一标识
- **格式**：`message_` + `YYYYMMDDHHmmss`（14 位时间戳） + `_` + 随机 6 位 hex
- **示例**：`message_20260719145545_eaeb2d`
- **用途**：列表渲染 key、详情查询、审批操作、去重依据

#### `sender_uid`
- **作用**：标识消息的发起者
- **特殊值**：`'system'` 表示系统自动生成的消息（如内容审核通知）
- **前端判断逻辑**：
  - `sender_uid === 'system'` → 头像显示系统图标（`/static/images/史.png`），名称显示"系统通知"
  - `sender_uid === currentUid` → 当前用户是发送者，不显示未读红点
  - 其他 → 通过 `userCache` 获取发送者头像和昵称

#### `recv_uids`
- **作用**：消息接收者 uid 数组
- **前端判断逻辑**：
  - `currentUid 在 recv_uids 中` → 当前用户是接收者之一
  - 仅在当前用户是接收者时，才可能显示**未读红点**和**审批操作按钮**

#### `read_uids`
- **作用**：已读接收者 uid 数组
- **前端判断逻辑**：
  - `currentUid 在 read_uids 中` → 消息已读，不显示红点
  - 不在其中 → 显示红点（前提是当前用户是接收者）
- **更新机制**：进入详情页时自动调用 `/read_message` 标记已读

#### `approval_groups`
- **作用**：审批组配置，定义消息需要经过哪些审批流程
- **结构**：
  ```json
  [
    {
      "group_name": "审批组名称（如"共同经历邀请审批"）",
      "approval_mode": "any_one | all（任一人审批 / 全员审批）",
      "approver_uids": ["审批人 uid 数组"],
      "approver_status": "该组整体审批状态（pending / approval / approved / refuse）",
      "approver_decisions": [
        {
          "uid": "审批人 uid",
          "action": "approved | refuse（该审批人的决策）",
          "action_at": "决策时间",
          "comment": "审批备注"
        }
      ]
    }
  ]
  ```
- **特殊值**：系统通知等无需审批的消息，该字段为**空数组 `[]`**
- **前端判断逻辑**：`canAction` 计算属性判断当前用户是否有待审批的组

#### `biz_key`
- **作用**：业务幂等性键，防止重复创建相同消息
- **格式**：`{message_type}:{业务对象id},{关联uid}`
- **示例**：`event_participant_invite:event_20260719033106_dd5ead,117844434528034871`

#### `message_type`
- **作用**：消息分类标识，驱动前端消息标题、摘要、详情内容区域的差异化渲染
- **当前支持的类型**：

| 值 | 中文名称 | 说明 |
| --- | --- | --- |
| `event_participant_invite` | 事件参与邀请 | 邀请用户参与一段共同经历事件 |
| `add_family_member` | 添加家庭成员 | 申请向族谱中添加新成员 |
| `del_family_member` | 删除家庭成员 | 申请从族谱中删除成员 |
| `system_content_audit_reject` | 内容审核通知 | 上传的文件审核未通过的系统通知 |
| `add_org_member_invite` | 加入组织邀请 | 组织邀请用户加入 |
| `add_org_member_apply` | 加入组织申请 | 用户申请加入组织 |
| `add_org_member` | 添加组织关系 | 添加组织与成员的关系 |
| `del_org_member` | 删除组织关系 | 删除组织与成员的关系 |
| `system_storage_quota_recharge_success` | 存储配额充值成功 | 存储空间充值到账通知 |
| `homepage_recharge_success` | 主页空间充值成功 | 个人主页配额充值到账 |
| `homepage_audit_pass` | 主页审核通过 | 个人主页代码审核通过已发布 |
| `homepage_audit_reject` | 主页审核不通过 | 个人主页代码审核被拒绝 |
| `homepage_audit_failed` | 主页审核异常 | 下载/解压等技术异常 |

#### `message_status`
- **作用**：消息处理状态
- **可能的值**：

| 值 | 含义 | 列表页样式 | 详情页显示 |
| --- | --- | --- | --- |
| `approval` | 审批中（默认） | 黄色 pending | 审批中 |
| `approved` / `success` / `done` | 已完成/审批通过 | 绿色 approved | 已完成 / 已审批 |
| `refuse` / `rejected` / `error` | 已拒绝/异常 | 红色 rejected | 已拒绝 / 异常 |

#### `executed_status`
- **作用**：布尔值，标记消息关联的业务操作是否已执行完毕
- **前端判断**：`executed_status === true` 时详情页不显示审批按钮

#### `executed_at`
- **作用**：执行完毕的时间（未执行时为空字符串）

#### `execute_message`
- **作用**：执行异常时的错误描述文本，正常执行为空

#### `carete_at` / `created_at`
- **作用**：消息创建时间
- **说明**：`carete_at` 是旧版拼写遗留下来的字段名，当前仍在代码中使用；`created_at` 是推荐字段名。读取时优先使用 `created_at`，回退到 `carete_at`。后续应统一迁移到 `created_at`。

---

## 二、payload 字段（按消息类型变化）

`payload` 是消息业务负载数据，**不同 `message_type` 有不同的字段结构**。详情页的"消息内容"区域按 `message_type` 渲染不同的 payload 内容。

### 1. event_participant_invite（事件参与邀请）

```json
{
    "event_id": "event_20260719033106_dd5ead",
    "from_uid": "117843846167236190",
    "of_uid": "117843846167236190",
    "target_uid": "117844434528034871"
}
```

| 字段 | 说明 | 前端用途 |
| --- | --- | --- |
| `event_id` | 关联的生涯事件 id | 详情页根据此 id 查询事件完整信息（标题、内容、时间、媒体等） |
| `from_uid` | 发起邀请的源用户（即事件的归属用户） | 展示"谁发出了邀请" |
| `of_uid` | 事件归属者 uid | 同 from_uid |
| `target_uid` | 被邀请的目标用户 | 展示"谁被邀请加入" |

**详情页渲染逻辑**：通过 `event_id` 查询事件详情，展示：
- 富文本邀请语（头像串联：`发送者 → 邀请 → 目标用户 → 加入 → from用户 → 的经历`）
- 事件卡片（标题、日期区间、内容正文、媒体图片列表）

---

### 2. add_family_member（添加家庭成员）

```json
{
    "from_uid": "发起者 uid",
    "add_user_uid": "待添加用户 uid（优先）",
    "target_uid": "待添加用户 uid（备选）",
    "add_role": "man | woman | child",
    "family_type": "parent | child",
    "source_family_data": {
        "parent_uids_list": ["父亲uid", "母亲uid"],
        "child_uids_list": ["子女uid1", "子女uid2"]
    },
    "add_tmp_user_data": {
        "nickname": "临时用户昵称",
        "avatar": "临时用户头像"
    }
}
```

| 字段 | 说明 |
| --- | --- |
| `from_uid` | 发起添加申请的源用户 uid |
| `add_user_uid` | 待添加的目标用户 uid（优先使用此字段） |
| `target_uid` | 待添加目标 uid 的备选字段 |
| `add_role` | 添加的角色：`man`（丈夫/父亲）、`woman`（妻子/母亲）、`child`（子女/兄弟姐妹） |
| `family_type` | 家庭类型：`parent`（父家庭，即以父母为核心的上一代家庭）、`child`（子家庭，即以夫妻为核心的下一代家庭） |
| `source_family_data` | 当前族谱关系快照，用于生成关系预览图 |
| `add_tmp_user_data` | 如果是添加临时用户，包含临时用户的基本资料 |

**详情页渲染逻辑**：展示家庭成员关系预览图谱，包含：
- 关系类型文案（x 身份加入 x 的 x 家庭）
- 关系预览卡片：
  - 父家庭模式：上方父亲+母亲，下方兄弟姐妹列表
  - 子家庭模式：上方丈夫+妻子，下方子女列表
  - 待添加成员高亮标记（"待添加成员"/"发起人" 徽标）
  - 按性别渲染不同背景色（男：蓝色，女：粉色，未知：灰色）

---

### 3. del_family_member（删除家庭成员）

```json
{
    "from_uid": "发起者 uid",
    "target_uid": "待删除用户 uid（优先）",
    "delete_uid": "待删除用户 uid（备选）",
    "del_user_data": {
        "nickname": "待删除用户昵称",
        "avatar": "待删除用户头像"
    },
    "add_role": "man | woman | child",
    "family_type": "parent | child",
    "source_family_data": {
        "parent_uids_list": ["父亲uid", "母亲uid"],
        "child_uids_list": ["子女uid1", "子女uid2"]
    }
}
```

| 字段 | 说明 |
| --- | --- |
| `target_uid` | 待删除的目标用户 uid |
| `delete_uid` | 待删除 uid 的备选字段 |
| `del_user_data` | 如果目标用户是临时用户或未被缓存，包含其基本资料 |
| 其他字段含义 | 同 `add_family_member`，区别在于关系预览中该成员会被移除（不显示） |

**详情页渲染逻辑**：与添加家庭成员类似，展示移除前后的关系对比预览。

---

### 4. system_content_audit_reject（内容审核通知）

```json
{
    "title": "内容审核未通过",
    "content": "您上传的图片未通过内容审核...",
    "audit_kind": "media",
    "scene_name": "生涯事件图片",
    "biz_type": "career_event_media",
    "upload_file_id": "file_xxx",
    "file_name": "example.jpg",
    "file_url": "https://oss.xxx.com/xxx.jpg",
    "content_type": "image/jpeg",
    "action_text": "前往处理",
    "action_type": "cleanup_invalid_media"
}
```

| 字段 | 说明 |
| --- | --- |
| `title` | 通知标题 |
| `content` | 通知正文，也作为列表页的摘要显示 |
| `audit_kind` | 审核类型（`media` 表示媒体审核） |
| `scene_name` | 审核场景名称 |
| `biz_type` | 业务类型（对应 upload_files 的 biz_type） |
| `upload_file_id` | 被审核的文件 id |
| `file_name` | 原始文件名 |
| `file_url` | OSS 文件地址 |
| `content_type` | 文件 MIME 类型 |
| `action_text` | 操作按钮文案（"前往处理"） |
| `action_type` | 操作类型标识（`cleanup_invalid_media`） |

**详情页渲染逻辑**：已做专门展示，包含：
- 审核通知正文
- 审核场景、业务类型、文件名、文件 MIME 类型
- 图片类型时显示关联文件预览

---

### 5. add_org_member_invite（加入组织邀请）

```json
{
    "org_id": "org_xxx",
    "org_name": "组织名称",
    "node_id": "组织根节点 uid",
    "target_uid": "被邀请用户 uid",
    "target_role_title": "成员角色",
    "join_source": "invite",
    "operator_uid": "发起邀请的 uid"
}
```

**触发场景**：组织管理员邀请某个用户加入组织。

**详情页渲染逻辑**：已做专门展示，包含：
- 邀请人与被邀请人的关系文案
- 组织卡片（名称、编号、头像）
- 加入角色
- 组织根节点编号

### 6. add_org_member_apply（加入组织申请）

```json
{
    "org_id": "org_xxx",
    "org_name": "组织名称",
    "node_id": "组织根节点 uid",
    "target_uid": "申请用户 uid",
    "target_role_title": "成员角色",
    "join_source": "apply",
    "operator_uid": "申请人 uid"
}
```

**触发场景**：普通用户主动申请加入某个组织。

**详情页渲染逻辑**：已做专门展示，包含：
- 申请人与组织的关系文案
- 组织卡片（名称、编号、头像）
- 申请角色
- 组织根节点编号

### 7. add_org_member（添加组织关系）

```json
{
    "org_id": "org_xxx",
    "anchor_uid": "锚点成员 uid",
    "from_uid": "锚点成员 uid",
    "direction": "parent | child",
    "relation_zone": "parent | child",
    "relation_slot": "parent | child",
    "add_user_status": "created | tmp",
    "add_user_uid": "被添加成员 uid",
    "tmp_user_data": {}
}
```

**触发场景**：组织管理员在组织关系树中为某个成员添加上级、同级或下级成员。

**详情页渲染逻辑**：已做专门展示，包含：
- 添加关系说明文案
- 组织卡片（名称、编号、头像）
- 关系方向、添加区域、成员位置
- 锚点成员与目标成员关系预览卡片

### 8. del_org_member（删除组织关系）

```json
{
    "org_id": "org_xxx",
    "anchor_uid": "锚点成员 uid",
    "from_uid": "锚点成员 uid",
    "layer_id": "关系层 id",
    "delete_uid": "待删除成员 uid",
    "target_uid": "待删除成员 uid",
    "direction": "parent | child",
    "role": "parent | child",
    "operator_uid": "操作人 uid"
}
```

**触发场景**：组织管理员在组织关系树中删除某个上级或下级关系成员。

**详情页渲染逻辑**：已做专门展示，包含：
- 删除关系说明文案
- 组织卡片（名称、编号、头像）
- 关系方向、删除角色、关系层编号
- 锚点成员与目标成员关系预览卡片

### 9. system_storage_quota_recharge_success（存储配额充值成功）

```json
{
    "title": "存储配额充值成功",
    "content": "您已成功充值...",
    "order_no": "订单号",
    "package_id": "套餐 id",
    "package_name": "套餐名称",
    "quota_bytes": 104857600,
    "quota_display": "100M",
    "amount_fen": 2000,
    "amount_yuan": "20.00",
    "action_text": "查看存储相册",
    "action_type": "view_storage_gallery",
    "action_url": "/pages/profile/storageGallery/storageGallery"
}
```

**触发场景**：用户完成存储配额购买并到账后，系统发送成功通知。

**详情页渲染逻辑**：已做专门展示，包含：
- 充值成功正文
- 套餐名称、到账配额、支付金额、订单号
- 后续操作提示文案

### 10. homepage_recharge_success（主页空间充值成功）

```json
{
    "title": "充值成功",
    "content": "您已成功充值 1 个空间配额。",
    "order_no": "HP20260810124853_1234",
    "quota_type": "space | audit",
    "quota_count": 1
}
```

| 字段 | 说明 |
| --- | --- |
| `title` | 通知标题 |
| `content` | 通知正文，充值额度描述 |
| `order_no` | 微信支付订单号 |
| `quota_type` | 配额类型：`space`（空间配额）或 `audit`（审核配额） |
| `quota_count` | 充值数量 |

**触发场景**：用户完成主页空间/审核配额充值支付后到账。

**详情页渲染逻辑**：展示充值类型（空间配额/审核次数）、充值数量、订单号。

---

### 11. homepage_audit_pass（主页审核通过）

```json
{
    "homepage_id": "home_20260810124853_abc123"
}
```

| 字段 | 说明 |
| --- | --- |
| `homepage_id` | 审核通过的主页 id |

**触发场景**：用户上传的 ZIP 代码通过静态扫描 + AI 审核，主页已发布上线。

**详情页渲染逻辑**：展示主页编号、提示可分享查看。

---

### 12. homepage_audit_reject / homepage_audit_failed（主页审核不通过/异常）

```json
{
    "title": "个人主页审核未通过",
    "content": "您的个人主页审核未通过，原因：xxx。可修改后重新上传。",
    "homepage_id": "home_20260810124853_abc123"
}
```

| 字段 | 说明 |
| --- | --- |
| `title` | 通知标题 |
| `content` | 审核不通过原因正文 |
| `homepage_id` | 被拒绝的主页 id |

**触发场景**：
- `homepage_audit_reject`：代码未通过静态扫描或 AI 审核
- `homepage_audit_failed`：下载/解压/上传过程技术异常

**详情页渲染逻辑**：展示审核不通过原因、主页编号、提示可修改后重新上传。

---

## 三、详情页页面逻辑

### 生命周期

```
onLoad(options):
  1. 从 options 读取 message_id
  2. 检查 Storage 中是否有缓存的 currentMessageItem（列表页跳转时写入）
     → 若匹配，先用缓存数据渲染首屏，减少白屏
  3. 调用 loadMessageDetail() 获取最新数据
```

### loadMessageDetail 流程

```
1. 请求 /get_message_detail（入参 message_id）
2. 响应数据合并到 messageData（含 event_data 子字段）
3. 判断消息是否已读：
   → 未读：调用 /read_message 标记已读，合并返回的最新状态
4. 预热所有关联用户资料（warmDetailUsers）
   → sender_uid、target_uid、add_user_uid、from_uid、所有审批人
   → 组织消息额外预热 org_id 对应的组织缓存
5. 触发事件通知列表页：
   → uni.$emit('updateOneMessageStatus', {...})
```

### 审批操作逻辑

```
canAction 判断（同时满足以下条件）：
  ✓ currentUid 存在
  ✓ executed_status !== true（消息未执行完毕）
  ✓ 当前用户在某个审批组的 approver_uids 中
  ✓ 该用户在该组中尚未做出决策（decision.action 为空或 pending）

handleAction(action):
  1. 调用 /message_action（入参 message_id + action + comment）
  2. 成功后 toast 提示，清空备注输入框
  3. 重新加载消息详情
  4. 再次通过事件通知列表页同步状态
```

---

## 四、数据流与通信

```
消息列表页 (message.vue)              消息详情页 (messageDetail.vue)
     │                                        │
     ├─ uni.setStorageSync                   │
     │   ('currentMessageItem', data) ────────→ onLoad 读取缓存 (首屏渲染)
     │                                        │
     │                                        ├─ /get_message_detail (拉取最新)
     │                                        ├─ /read_message (标记已读)
     │                                        ├─ /message_action (审批操作)
     │                                        │
     │←─ uni.$emit('updateOneMessageStatus')──┤  状态广播
     │   uni.$on 监听更新                      │
     │                                        │
     ▼                                        ▼
  messageMap 更新                         messageData 合并
```

---

## 五、数据示例（完整消息）

```json
{
    "_id": "6a5c74f18ca6d68d9d991450",
    "message_id": "message_20260719145545_eaeb2d",
    "sender_uid": "117843846167236190",
    "recv_uids": ["117844434528034871"],
    "read_uids": [],
    "approval_groups": [
        {
            "group_name": "共同经历邀请审批",
            "approval_mode": "any_one",
            "approver_uids": ["117844434528034871"],
            "approver_status": "pending",
            "approver_decisions": []
        }
    ],
    "biz_key": "event_participant_invite:event_20260719033106_dd5ead,117844434528034871",
    "message_type": "event_participant_invite",
    "message_status": "approval",
    "executed_status": false,
    "executed_at": "",
    "carete_at": "2026-07-19 14:55:45",
    "payload": {
        "event_id": "event_20260719033106_dd5ead",
        "from_uid": "117843846167236190",
        "of_uid": "117843846167236190",
        "target_uid": "117844434528034871"
    }
}
```
