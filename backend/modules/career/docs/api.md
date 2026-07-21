# 生涯模块后端 API 完整文档

## 模块架构

```
backend/modules/career/
├── router.py              # 生涯事件接口（9 个端点）
├── share_router.py        # 分享接口（6 个端点，由 router.py 挂载）
├── service.py             # 生涯事件业务逻辑（29 个函数）
├── share_service.py       # 分享业务逻辑（6 个函数）
└── docs/
    └── api.md             # 本文件
```

路由挂载：`app.py` 加载 `career` 模块 → 自动导入 `router.py` → `router.py` 通过 `include_router` 挂载 `share_router.py`，所有接口共享同一路径前缀。

---

## 一、生涯事件接口

### 1. POST /get_career_list — 获取生涯列表

**使用场景**：进入生涯首页、分享创建页时获取目标用户/组织的全部事件。

**请求体**：
```json
{
  "get_uid": "117788298679078280",
  "of_type": "user"
}
```

**后端处理流程**：
1. 验证 Token，解析当前用户
2. `resolve_career_target` 确定目标类型（user / organization）
3. 组织目标：检查当前用户是否为组织成员；用户目标：确认用户存在
4. `ensure_career_timeline_document` 获取/创建时间轴文档
5. `filter_career_event_link_list_by_permission` 按隐私设置过滤：
   - `all` → 所有人可见
   - `private` → 仅目标用户的管理员可见
   - `selected` → 仅指定用户或管理员可见
6. `build_career_event_list_from_link_items` 批量查询事件详情，注入 `privacy_setting` 和 `designated_uid`，处理内容截断和媒体清理

**响应**：
```json
{
  "code": 200,
  "career_list": [
    { "event_id": "event_xxx", "privacy_setting": "all", "designated_uid": [] }
  ],
  "event_id_list": ["event_xxx"],
  "event_list": [
    { "event_id": "event_xxx", "title": "...", "content": "...", "privacy_setting": "all", ... }
  ]
}
```

**前端调用**：`useCareerPageLoader.js` > `career.vue` / `careerDetail.vue` / `shareCreate.vue`

---

### 2. POST /get_event — 获取单个事件详情

**使用场景**：事件详情页、编辑事件页加载事件完整数据。

**请求体**：
```json
{
  "event_id": "event_20260522153745_3d80f7"
}
```

**后端处理流程**：
1. 验证 Token → 查询 `career_events` 按 `event_id`
2. 获取时间轴 link item → `can_view_career_event_link_item` 权限校验
3. 注入 `privacy_setting`、`designated_uid`
4. 处理媒体列表（去重、清理）

**响应**：
```json
{
  "code": 200,
  "event_data": {
    "event_id": "event_xxx",
    "title": "...",
    "content": "...",
    "privacy_setting": "all",
    ...
  }
}
```

**前端调用**：`eventDetail.vue` > `editEvent.vue`

---

### 3. POST /get_events — 批量获取事件

**使用场景**：批量查询事件详情（当前前端已优化，不再单独调用，`/get_career_list` 已包含完整事件数据）。

**请求体**：
```json
{
  "event_ids": ["event_xxx", "event_yyy"]
}
```

**后端处理流程**：
1. 验证 Token → `collection.find({'event_id': {'$in': event_ids}})`
2. 对每个事件做权限过滤（`can_view_career_event_link_item`）
3. 内容截断、媒体清理

**前端调用**：当前无直接调用（已优化到 `/get_career_list` 中）

---

### 4. POST /add_event — 新增生涯事件

**使用场景**：用户在生涯页面点击"添加"按钮，填写事件表单后提交。

**请求体**：
```json
{
  "of_type": "user",
  "of_uid": "117788298679078280",
  "title": "大学毕业",
  "content": "四年时光匆匆而过...",
  "start_date": "2024-06-15",
  "end_date": "",
  "is_Stage": false,
  "event_tag": "achievement",
  "share_uids": [],
  "invite_uids": [],
  "location": { "name": "", "address": "", "latitude": 0, "longitude": 0 },
  "media_list": [{"upload_file_id": "...", "url": "...", "content_type": "image/jpeg"}]
}
```

**后端处理流程**：
1. 验证 Token + 体验用户写操作拦截
2. `resolve_career_target` 确定目标 → 权限校验（管理者才能添加）
3. `normalize_career_event_payload` 规范化标题、日期、内容、地点
4. `audit_text_fields_before_save` 审核标题和内容文字
5. `validate_career_media_assets` 校验上传的文件是否合法
6. 处理参与者：用户类型默认 `share_uids` 包含目标用户；邀请者写入 `invite_uids`
7. 生成 event_id → 写入 `career_events`
8. 更新时间轴：`ensure_career_timeline_document` → append link → 更新 `career_timeline`
9. 发送邀请消息、标记媒体文件为已使用

**前端调用**：`addEvent.vue`

---

### 5. POST /edit_event — 编辑生涯事件

**使用场景**：事件详情页点击"修改"进入编辑页，修改后提交。

**后端处理流程**：
1. 同 `add_event` 的验证、权限、规范化、审核流程
2. 查询已有事件，保留 `share_uids`，合并新 `invite_uids`（去重）
3. 对比新旧媒体列表，计算需要新增/移除的文件
4. 更新 `career_events`
5. 发送新邀请消息、处理媒体生命周期

**前端调用**：`editEvent.vue`

---

### 6. POST /delete_event — 删除生涯事件

**使用场景**：事件详情页点击"删除"按钮。

**后端处理流程**：
1. 验证身份和管理权限
2. 清理事件关联的媒体文件（OSS + upload_files）
3. 从时间轴移除该事件链接
4. 删除 `career_events` 中的事件文档

**前端调用**：`eventDetail.vue`

---

### 7. POST /edit_career_event_privacy_setting — 修改事件隐私

**使用场景**：事件列表中点击隐私标签，选择可见范围。

**请求体**：
```json
{
  "event_id": "event_xxx",
  "privacy_setting": "selected",
  "designated_uid": ["uid1", "uid2"]
}
```

**后端处理流程**：
1. 验证管理员权限
2. 校验 `privacy_setting` 值（all / private / selected）
3. 从时间轴获取当前 link item → 替换为新隐私设置
4. 更新 `career_timeline.event_list`

**注意**：此接口只更新 `career_timeline`，不修改 `career_events`。事件本身的可见性由时间轴的 `privacy_setting` 控制。

**前端调用**：`career.vue` / `careerDetail.vue` 的 `changePrivacySetting()`

---

### 8. POST /quit_shared_event — 取消共同经历

**使用场景**：非事件创建者的共同经历人取消参与该事件。

**后端处理流程**：
1. 确认当前用户在 `share_uids` 中且非事件归属人
2. 从事件的 `share_uids` 中移除当前用户
3. 从当前用户的 `career_timeline` 中移除该事件链接

**前端调用**：旧版 `eventDetail.vue`

---

### 9. POST /add_event_share — 邀请参与人

**使用场景**：事件编辑/详情中邀请其他用户成为共同经历人。

**后端处理流程**：
1. 验证管理员权限
2. 过滤已存在的 share/invite uid
3. 验证受邀者的生日日期范围与事件日期兼容
4. 将新用户添加到 `invite_uids`
5. 发送审批消息给受邀者

**前端调用**：`EventForm.vue` 邀请功能

---

## 二、分享接口

### 1. POST /create_share — 创建分享

**使用场景**：分享创建页选择事件后点击"确认创建"。

**请求体**：
```json
{
  "target_uid": "117788298679078280",
  "title": "我的大学生涯",
  "event_ids": ["event_xxx", "event_yyy"],
  "hide_age": false,
  "time_range": {
    "start_time": "2020-09-01",
    "end_time": "2024-06-30"
  }
}
```

**后端处理流程**：
1. 验证 Token + 体验用户写操作拦截
2. 校验 event_ids 非空 → 审核标题文字
3. 非本人操作时检查 `can_manage_target_user`
4. 生成 `share_id` → 写入 `share_career` 集合

**响应**：
```json
{
  "code": 200,
  "message": "分享创建成功",
  "data": { "share_id": "share_xxx" }
}
```

**前端调用**：`shareCreate.vue`

---

### 2. POST /get_share_list — 获取分享列表

**使用场景**：生涯首页分享弹层、"已有分享"标签页。

**后端处理流程**：查询 `share_career` 中 `uid` 匹配的所有记录，按 `created_at` 降序排列。

**前端调用**：`career.vue` / `careerDetail.vue`

---

### 3. POST /delete_share — 删除分享

**使用场景**：分享列表中点击"删除"按钮。

**后端处理流程**：硬删除 `share_career` 中匹配 `{share_id, uid}` 的记录。

**前端调用**：`career.vue` / `careerDetail.vue`

---

### 4. POST /update_share — 修改分享

**使用场景**：分享列表中点击"修改"进入编辑页。

**后端处理流程**：更新 `share_career` 中匹配记录的可选字段（title、event_ids、hide_age、time_range）。

**前端调用**：`shareCreate.vue`（编辑模式）

---

### 5. POST /get_share_qrcode — 生成分享小程序码

**使用场景**：分享列表点击"查看"时显示二维码。

**后端处理流程**：调用微信 `getUnlimitedQRCode` API，`scene=share_id`，`page=pages/career/shareView`，返回 base64 编码图片。

**前端调用**：`career.vue` / `careerDetail.vue` 分享详情弹窗

---

### 6. POST /get_shared_career — 获取分享内容（公开，无需登录）

**使用场景**：通过二维码或链接查看分享内容。

**后端处理流程**：
1. 查询 `share_career` 按 `share_id`
2. 根据 `event_ids` 批量查询 `career_events`
3. 返回分享信息和事件列表

**响应**：
```json
{
  "code": 200,
  "data": {
    "share_info": {
      "share_id": "share_xxx",
      "uid": "xxx",
      "title": "我的分享",
      "hide_age": false,
      "time_range": { "start_time": "", "end_time": "" },
      "created_at": 1781520320
    },
    "events": [
      { "event_id": "event_xxx", "title": "...", "content": "...", ... }
    ]
  }
}
```

**前端调用**：`shareView.vue`

---

## 三、隐私权限体系

### 事件可见性控制

career_timeline 中每个事件链接的 `privacy_setting` 决定谁能看到：

| 设置 | 可见范围 |
|------|----------|
| `all` | 所有人 |
| `private` | 仅目标用户的管理员（`manage_uids` 中的用户） |
| `selected` | 指定的用户列表（`designated_uid`）+ 管理员 |

权限判断函数：`can_view_career_event_link_item(service.py:387)`

### 管理权限

`can_manage_target_user` 检查当前用户是否在目标用户的 `manage_uids` 中。

### 前端隐私交互

- 事件列表中的 `event-visibility` 标签：管理员可见时呈棕色可点击，弹出 action sheet 选择可见范围
- 选择"指定人可见"时打开 `user-picker-popup` 选择正式用户
- 调用 `/edit_career_event_privacy_setting` 更新
- 分享创建中：非公开事件标记红色标签，勾选时弹隐私警告

---

## 四、数据集合

| 集合 | 用途 | 关键索引 |
|------|------|----------|
| `career_timeline` | 用户/组织的生涯时间轴 | `uid` 稀疏唯一, `of_type+of_id` |
| `career_events` | 生涯事件详情 | `event_id` 唯一 |
| `share_career` | 生涯分享 | `share_id` 唯一, `uid+created_at` |
