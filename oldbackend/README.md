# 青史永存 后端数据结构设计文档

> 本文档以后端实际代码为准（`init_mongodb_collections.py` 及各模块 `service.py`），结合 `newREADME.md` / `newREADME2.md` 原始设计整理而成。

---

## 一、命名约定

| 约定 | 说明 |
|------|------|
| 正式用户 UID | 以 `1` 开头，如 `117781239956827340` |
| 临时用户 UID | 以 `2` 开头，如 `217782546218132440` |
| 时间格式 | `time.strftime("%Y-%m-%d %H:%M:%S")`，如 `2026-05-09 20:35:22` |
| ID 生成 | `{前缀}_{ymdhms}_{随机hex}`，如 `event_20260509125427_3f340c` |

---

## 二、集合总览

| # | 集合名 | 所属模块 | 用途 |
|---|--------|----------|------|
| 1 | `refresh_tokens` | 通用/认证 | JWT refresh token 存储 |
| 2 | `user_auth` | 个人中心 | 用户认证信息（登录源、openid） |
| 3 | `user_profile` | 个人中心 | 正式用户基本资料 |
| 4 | `tmp_user_profile` | 个人中心 | 临时用户基本资料（UID 以 2 开头） |
| 5 | `user_storage_quota` | 个人中心 | 用户存储配额跟踪 |
| 6 | `storage_quota_packages` | 个人中心 | 存储充值套餐定义 |
| 7 | `storage_quota_pay_orders` | 个人中心 | 存储充值订单 |
| 8 | `storage_quota_pay_logs` | 个人中心 | 存储充值操作日志 |
| 9 | `upload_files` | 通用/上传 | 用户上传文件记录 |
| 10 | `career_timeline` | 生涯 | 用户生涯时间轴索引 |
| 11 | `career_events` | 生涯 | 生涯事件详情 |
| 12 | `family_uid_collation_layer` | 族谱 | 用户族谱层级索引 |
| 13 | `family_layer` | 族谱 | 家庭层级（父+母+子女） |
| 14 | `time_capsules` | 时光胶囊 | 时光胶囊主数据 |
| 15 | `time_capsule_receivers` | 时光胶囊 | 时光胶囊接收人记录 |
| 16 | `engrave` | 雕刻 | 雕刻图片数据 |
| 17 | `messages` | 消息中心 | 消息/审批数据 |
| 18 | `org_profile` | 组织（预留） | 组织基本资料 |

---

## 三、各集合详细结构

### 3.1 refresh_tokens

存储 JWT 长效 refresh_token，用于 access_token 过期后的续期。

```json
{
  "created_at": "2026-05-09 20:35:22",
  "expires_at": "2026-05-16 20:35:22",
  "refresh_token": "A12XBfxIrzz8rWfxsq7ByA1m8rMzFzABhyxpSjzQIE8",
  "refresh_token_hash": "af4f2afc97148dd29af565b754febcef8674e75de3c767b618c2097dda9d2ebd",
  "uid": "117781239956827340"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `created_at` | string | 创建时间 |
| `expires_at` | string | 过期时间（默认 7 天后） |
| `refresh_token` | string | 原始 token（仅创建时返回前端，后续通过 hash 查找） |
| `refresh_token_hash` | string | token 的 SHA256 哈希（唯一索引） |
| `uid` | string | 所属用户 UID |

**索引**: `uid`（普通）、`refresh_token_hash`（唯一）

**逻辑**:
- 登录时 `create_refresh_token(uid)` 用 `uid` 做 upsert，同一用户只有一条记录
- 刷新时通过 `refresh_token_hash` 查找，校验过期时间，续期 7 天

---

### 3.2 user_auth

用户认证信息，用于登录校验。

```json
{
  "created_at": "2026-05-09 20:35:22",
  "dy_openid": "_000ScSqk1EvQq8LqgYxUFLkQCcHQR__dkrd",
  "last_login_at": "2026-05-09 20:35:22",
  "phone": "",
  "password_hash": "",
  "register_source": "dy_mini",
  "uid": "117781239956827340",
  "wx_openid": ""
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 用户 UID（唯一索引） |
| `register_source` | string | 注册来源: `wx_mini` / `dy_mini` / `phone` |
| `wx_openid` | string | 微信 openid |
| `dy_openid` | string | 抖音 openid |
| `phone` | string | 手机号（预留） |
| `password_hash` | string | 密码哈希（预留） |
| `created_at` | string | 创建时间 |
| `last_login_at` | string | 最近登录时间 |

**索引**: `uid`（唯一）、`wx_openid`、`dy_openid`

---

### 3.3 user_profile

正式用户基本资料（UID 以 `1` 开头）。

```json
{
  "avatar": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/xxx/avatar/xxx.jpg",
  "bio": "",
  "birthday": "1994-08-11",
  "deathday": "",
  "gender": 1,
  "manage_uids": ["117781239956827340"],
  "nickname": "张三",
  "phone": "",
  "region": "",
  "uid": "117781239956827340"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 用户 UID（唯一索引） |
| `nickname` | string | 昵称 |
| `avatar` | string | 头像 OSS URL |
| `gender` | int | 性别: 1=男, 2=女, 0=未设置 |
| `birthday` | string | 出生日期 `YYYY-MM-DD` |
| `deathday` | string | 死亡日期（空=在世） |
| `bio` | string | 个人简介 |
| `phone` | string | 对外显示手机号 |
| `region` | string | 所在地（预留） |
| `manage_uids` | array | 可管理此用户的 UID 列表（含本人） |

**索引**: `uid`（唯一）、`manage_uids`

---

### 3.4 tmp_user_profile

临时用户资料（UID 以 `2` 开头），由正式用户在族谱中创建，可被邀请替换为正式用户。

```json
{
  "avatar": "/static/images/tmp-avatar-male-1.svg",
  "bio": "",
  "birthday": "1960-05-15",
  "gender": 1,
  "manage_uids": ["117781239956827340"],
  "nickname": "张父",
  "phone": "",
  "region": "",
  "uid": "217782546218132440",
  "of_uid": "117781239956827340",
  "invite_info": {
    "invite_scret": "a1b2c3"
  },
  "replace_invite_qrcode": "data:image/png;base64,...",
  "replace_invite_scene": "u=217782546218132440&s=a1b2c3"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 临时用户 UID，`2` 开头（唯一索引） |
| `of_uid` | string | 创建者 UID |
| `nickname` | string | 名字 |
| `avatar` | string | 头像 URL |
| `gender` | int | 性别: 1=男, 2=女 |
| `birthday` | string | 出生日期 |
| `manage_uids` | array | 可管理的 UID 列表 |
| `invite_info.invite_scret` | string | 邀请替换密钥 |
| `replace_invite_qrcode` | string | 替换邀请小程序码 base64 |
| `replace_invite_scene` | string | 替换邀请场景参数 |

**索引**: `uid`（唯一）、`manage_uids`、`of_uid`

---

### 3.5 user_storage_quota

用户存储配额跟踪。

```json
{
  "uid": "117781239956827340",
  "storage_limit_bytes": 20971520,
  "used_bytes": 115941,
  "reserved_bytes": 0,
  "total_paid_quota_bytes": 0,
  "last_pay_order_no": ""
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 用户 UID（唯一索引） |
| `storage_limit_bytes` | int | 存储总额度（默认 20MB = 20971520） |
| `used_bytes` | int | 已使用额度 |
| `reserved_bytes` | int | 预占额度（上传中暂扣，确认后转为 used） |
| `total_paid_quota_bytes` | int | 累计付费购买额度 |
| `last_pay_order_no` | string | 最近支付订单号 |

**上传配额流转**:
```
申请签名 → reserved_bytes += file_size
确认上传 → reserved_bytes -= file_size, used_bytes += file_size
删除文件 → used_bytes -= file_size
```

---

### 3.6 storage_quota_packages

存储充值套餐定义（当前通过代码硬编码，MongoDB 中 upsert 同步）。

```json
{
  "package_id": "quota_100m",
  "package_name": "100M 配额包",
  "display_size": "100M",
  "display_price": "20元",
  "quota_bytes": 104857600,
  "price_fen": 2000,
  "description": "建议轻度使用用户购买",
  "sort_order": 1,
  "status": "enabled",
  "created_at": "2026-05-01 00:00:00",
  "updated_at": "2026-05-01 00:00:00"
}
```

---

### 3.7 storage_quota_pay_orders

存储充值支付订单。

```json
{
  "order_no": "SQ202606021234561234",
  "uid": "117781239956827340",
  "package_id": "quota_100m",
  "package_name": "100M 配额包",
  "quota_bytes": 104857600,
  "amount_fen": 2000,
  "currency": "CNY",
  "status": "pending",
  "pay_channel": "wx_jsapi",
  "pay_action": "requestPayment",
  "payer_platform": "wx_mini",
  "payer_id": "oXXXX",
  "client_platform": "mp-weixin",
  "wx_prepay_id": "",
  "third_party_trade_no": "",
  "pay_success_at": "",
  "pay_error_message": "",
  "closed_at": "",
  "created_at": "2026-06-02 12:00:00",
  "updated_at": "2026-06-02 12:00:00"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `order_no` | string | 订单号（唯一索引） |
| `status` | string | `pending` / `paid` / `closed` / `error` |
| `pay_channel` | string | `wx_jsapi` / `manual_contact` |
| `pay_action` | string | `requestPayment` / `contact` |

---

### 3.8 storage_quota_pay_logs

支付操作日志。

```json
{
  "log_id": "quota_pay_log_20260602123456_a1b2c3",
  "order_no": "SQ202606021234561234",
  "action": "pay_success",
  "content": { "quota_bytes": 104857600 },
  "operator_type": "system",
  "created_at": "2026-06-02 12:00:00"
}
```

---

### 3.9 upload_files

用户上传文件记录，是所有媒体资源的核心追踪表。

```json
{
  "upload_file_id": "file_20260509125427_3f340c",
  "uid": "117772984327043623",
  "of_uid": "117772984327043623",
  "biz_type": "career_media",
  "object_key": "117772984327043623/117772984327043623/career_media/20260509125427_3f340c.jpg",
  "url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/117772984327043623/career_media/...",
  "file_name": "photo.jpg",
  "file_ext": "jpg",
  "content_type": "image/jpeg",
  "file_size": 424793,
  "status": "active",
  "usage_status": "active",
  "audit_status": "active",
  "target_type": "user_profile",
  "created_at": "2026-05-09 20:35:22",
  "updated_at": "2026-05-09 20:35:22"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `upload_file_id` | string | 文件记录 ID（唯一索引） |
| `uid` | string | 上传者 UID |
| `of_uid` | string | 文件归属者 UID |
| `biz_type` | string | 业务类型: `avatar` / `tmp_avatar` / `career_media` / `family_image` / `time_capsule` / `engraving` / `attachment` |
| `object_key` | string | OSS 对象 key |
| `url` | string | 文件公开访问 URL |
| `file_name` | string | 原始文件名 |
| `file_ext` | string | 文件扩展名 |
| `content_type` | string | MIME 类型 |
| `file_size` | int | 文件大小（字节） |
| `status` | string | 旧版状态: `pending` / `active` / `invalid` |
| `usage_status` | string | 新版使用状态: `pending` / `active` / `invalid` |
| `audit_status` | string | 审核状态: `pending` / `active` / `invalid` |
| `target_type` | string | 目标文档类型，默认 `user_profile` |

**业务类型枚举 (biz_type)**:
| 值 | 说明 | OSS 路径 |
|----|------|----------|
| `avatar` | 正式用户头像 | `{uid}/{of_uid}/avatar/` |
| `tmp_avatar` | 临时用户头像 | `{uid}/{of_uid}/tmp_avatar/` |
| `career_media` | 生涯事件媒体 | `{uid}/{of_uid}/career_media/` |
| `family_image` | 族谱图片 | `{uid}/{of_uid}/family_image/` |
| `time_capsule` | 时光胶囊媒体 | `{uid}/{of_uid}/time_capsule/` |
| `engraving` | 雕刻图片 | `{uid}/{of_uid}/engraving/` |
| `attachment` | 通用附件 | `{uid}/{of_uid}/attachment/` |

**状态转换**:
```
申请签名 → status=pending, usage_status=pending, audit_status=pending
确认上传 → status=active, usage_status=pending|active, audit_status=pending
审核通过 → audit_status=active
审核拒绝 → status=invalid, usage_status=invalid, audit_status=invalid
```

---

### 3.10 career_timeline

用户生涯时间轴索引（一个用户一条文档）。

```json
{
  "uid": "117781239956827340",
  "event_list": [
    {
      "event_id": "event_20260505012833_513ed3",
      "privacy_setting": "all",
      "designated_uid": [],
      "sort_order": 1714290000,
      "is_pinned": false,
      "source_type": "self",
      "owner_id": "117781239956827340",
      "join_role": "owner",
      "joined_at": "2026-05-05T01:28:33.000Z",
      "participant_ids": ["117781239956827340"]
    }
  ]
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 用户 UID（唯一索引） |
| `event_list[].event_id` | string | 事件 ID，对应 `career_events.event_id` |
| `event_list[].privacy_setting` | string | `all`（所有人）/ `self`（仅自己和管理员）/ `designated_person`（指定人） |
| `event_list[].designated_uid` | array | 指定可见 UID 列表（privacy_setting=designated_person 时有效） |
| `event_list[].sort_order` | int | 排序权重 |
| `event_list[].is_pinned` | bool | 是否置顶 |
| `event_list[].source_type` | string | 来源: `self`（自己创建）/ `shared`（共享来的） |
| `event_list[].owner_id` | string | 事件归属者 |
| `event_list[].join_role` | string | 参与角色: `owner` / `participant` |
| `event_list[].joined_at` | string | 加入时间 |
| `event_list[].participant_ids` | array | 共同经历人 UID 列表 |

---

### 3.11 career_events

生涯事件详情。

```json
{
  "event_id": "event_20260505012833_513ed3",
  "title": "第一次去杭州上学",
  "content": "那年九月第一次离开家，开始独立生活。",
  "summary": "人生第一次离家求学",
  "start_date": "2016-09-01",
  "end_date": "2020-06-30",
  "is_phase_event": true,
  "time_precision": "day",
  "label": "record",
  "event_type": "life_event",
  "event_status": "active",
  "event_tag": "学习",
  "media_list": [
    {
      "url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/xxx.jpg",
      "content_type": "image/jpeg",
      "upload_file_id": "file_20260509125427_3f340c",
      "media_type": "image"
    }
  ],
  "share_uids": ["117773003132856779"],
  "invite_uids": [],
  "of_uid": "117781239956827340",
  "first_of_id": "117781239956827340",
  "of_type": "user",
  "uid": "117781239956827340",
  "created_by": { "uid": "117781239956827340", "type": "user" },
  "participants": [
    { "target_id": "117781239956827340", "target_type": "user", "joined_at": "" }
  ],
  "pending_participants": [],
  "created_at": "2026-05-05 01:28:33",
  "updated_at": "2026-05-05 01:28:33"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `event_id` | string | 事件 ID（唯一索引） |
| `title` | string | 事件标题 |
| `content` | string | 事件详细内容 |
| `summary` | string | 摘要 |
| `start_date` | string | 开始日期 `YYYY-MM-DD` |
| `end_date` | string | 结束日期 |
| `is_phase_event` | bool | 是否阶段事件（时间轴显示为色块） |
| `time_precision` | string | 时间精度: `day` / `month` / `year` |
| `label` | string | 标签: `record` / `education` / `work` / `travel` / `achievement` / `family` / `other` |
| `media_list` | array | 媒体列表（url、content_type、upload_file_id） |
| `share_uids` | array | 已接受的共同经历人 UID |
| `invite_uids` | array | 邀请中待确认的 UID |
| `of_uid` | string | 事件归属主体 UID |
| `of_type` | string | 归属类型: `user` / `tmp_user` |
| `participants` | array | 正式共同经历人 |
| `pending_participants` | array | 待确认共同经历人（含邀请状态） |

**索引**: `event_id`（唯一）、`of_uid`、`uid`、`participants.target_id`、`pending_participants.target_id`

---

### 3.12 family_uid_collation_layer

族谱用户层级索引，每个用户一条文档，记录所属父家庭和子家庭的 layer_id。

```json
{
  "uid": "117781239956827340",
  "parent_layer_ids": ["blood_family_20260508233625_c3ca0b"],
  "child_layer_ids": [
    "blood_family_20260509212238_a1b2c3",
    "blood_family_20260509220000_d4e5f6"
  ],
  "privacy_setting": {
    "show_career": true,
    "visible_level": 99
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `uid` | string | 用户 UID（唯一索引） |
| `parent_layer_ids` | array | 父家庭 layer_id 列表（作为子女所在的家庭） |
| `child_layer_ids` | array | 子家庭 layer_id 列表（作为父母所在的家庭，可多个） |
| `privacy_setting.show_career` | bool | 是否对外展示生涯 |
| `privacy_setting.visible_level` | int | 族谱可见距离: 0 仅自己, 1 亲兄弟, 2 叔婶, 3 堂表, 4 子侄, 99 所有人 |

**注意**: 一个用户可以有多个 `child_layer_ids`（多段婚姻/多个子家庭）。

---

### 3.13 family_layer

家庭层级文档，每个家庭一条，记录父亲、母亲、子女的 UID。

```json
{
  "layer_id": "blood_family_20260508233625_c3ca0b",
  "parent_uids_list": ["217782545850412917", "217781633122381004"],
  "child_uids_list": ["217782546218132440"],
  "child_index": {
    "217782546218132440": "1994-08-11"
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `layer_id` | string | 家庭层 ID（唯一索引），格式 `blood_family_{ymdhms}_{hex}` |
| `parent_uids_list` | array | 父母 UID 列表，`[0]` 为父，`[1]` 为母，允许空字符串 |
| `child_uids_list` | array | 子女 UID 列表 |
| `child_index` | object | 子女 UID → 生日映射，用于年龄排序 |

**历史兼容字段**（逐步废弃）: `man_uid`、`woman_uid`、`child_uids`

---

### 3.14 time_capsules

时光胶囊主文档。

```json
{
  "capsule_id": "capsule_20260501120914_7cc17c",
  "sender_uid": "117772984327043623",
  "title": "给未来的自己",
  "content_type": "image_text",
  "text_content": "希望十年后的你...",
  "media_list": [
    {
      "url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/xxx.jpg",
      "content_type": "image/jpeg",
      "media_type": "image",
      "upload_file_id": "file_xxx"
    }
  ],
  "cover_url": "https://...",
  "receiver_uid_list": ["117772984327043623"],
  "receiver_count": 1,
  "unlock_date": "2026-05-02",
  "unlock_at": "2026-05-02 00:00:00",
  "status": "active",
  "created_at": "2025-12-19 15:30:10",
  "updated_at": "2025-12-19 15:30:10",
  "deleted_at": ""
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `capsule_id` | string | 胶囊 ID（唯一索引） |
| `sender_uid` | string | 发送者 UID |
| `title` | string | 胶囊标题 |
| `content_type` | string | 内容类型: `text_only` / `image_only` / `image_text` / `video_capsule` |
| `text_content` | string | 文字内容 |
| `media_list` | array | 媒体列表 |
| `cover_url` | string | 封面图 URL |
| `receiver_uid_list` | array | 接收人 UID 列表 |
| `receiver_count` | int | 接收人数 |
| `unlock_date` | string | 解锁日期 `YYYY-MM-DD` |
| `unlock_at` | string | 解锁时间 `YYYY-MM-DD HH:MM:SS` |
| `status` | string | `active` / `deleted` |

**解锁判断**: `unlock_at` 时间到达后胶囊内容对接收人可见。

---

### 3.15 time_capsule_receivers

时光胶囊接收人记录（每位接收人一条）。

```json
{
  "receiver_record_id": "capsule_receiver_20260501120914_a1b2c3",
  "capsule_id": "capsule_20260501120914_7cc17c",
  "sender_uid": "117772984327043623",
  "receiver_uid": "117773003132856779",
  "unlock_at": "2026-05-02 00:00:00",
  "read_status": "unread",
  "read_at": "",
  "created_at": "2025-12-19 15:30:10",
  "updated_at": "2025-12-19 15:30:10"
}
```

---

### 3.16 engrave

雕刻图片坐标数据。

```json
{
  "image_id": "engraving_20260508210040_375324",
  "image_url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/xxx/engraving/xxx.jpg",
  "upload_file_id": "file_xxx",
  "uid": "17969384053085",
  "x": 3871,
  "y": 7190,
  "width": 160,
  "height": 213,
  "style": "circle",
  "is_background": false,
  "related_type": "career",
  "related_person_career": "17969384053085",
  "related_person_event": "event_xxx",
  "created_at": "2026-05-08 21:00:40",
  "updated_at": "2026-05-08 21:00:40"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `image_id` | string | 图片 ID |
| `image_url` | string | 图片 OSS URL |
| `uid` | string | 上传者 UID |
| `x` / `y` | int | 画布坐标（索引） |
| `width` / `height` | int | 显示尺寸（px） |
| `style` | string | 显示样式: `circle` / `rounded` / `none` |
| `related_type` | string | 关联类型: `career` / `event` |
| `related_person_career` | string | 关联的人物生涯 UID |
| `related_person_event` | string | 关联的事件 ID |

---

### 3.17 messages

消息/审批系统统一文档。

```json
{
  "message_id": "message_20260509123000_a1b2c3",
  "sender_uid": "117772984327043623",
  "carete_at": "2026-05-09 12:30:00",
  "recv_uids": ["117773003132856779"],
  "read_uids": [],
  "message_type": "add_family_member",
  "message_status": "approval",
  "executed_status": false,
  "executed_at": "",
  "biz_key": "add_family_member:blood_family_xxx,117772984327043623,...",
  "approval_groups": [
    {
      "approval_mode": "any_one",
      "approver_uids": ["117772984327043623"],
      "group_name": "家庭父角色管理员",
      "approver_status": "pending",
      "approver_decisions": []
    }
  ],
  "payload": { ... }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `message_id` | string | 消息 ID（唯一索引） |
| `sender_uid` | string | 发起人 UID |
| `recv_uids` | array | 接收人 UID 列表 |
| `read_uids` | array | 已读人 UID 列表 |
| `message_type` | string | 消息类型（见下方枚举） |
| `message_status` | string | `approval`（审批中）/ `approved`（通过）/ `refused`（拒绝） |
| `executed_status` | bool | 是否已执行 |
| `biz_key` | string | 去重键 |
| `approval_groups` | array | 审批组列表 |
| `payload` | object | 消息内容（各类型不同） |

**消息类型**:

| message_type | 用途 |
|--------------|------|
| `event_participant_invite` | 邀请共享生涯事件 |
| `add_family_member` | 添加家庭成员 |
| `del_family_member` | 删除家庭成员 |
| `system_content_audit_reject` | 内容审核拒绝通知 |

**审批组状态**: `pending`（待审批）→ `approved`（同意）/ `refused`（拒绝）

**审批模式**: `any_one`（任一人审批即可通过）

---

### 3.18 org_profile

组织基本资料（预留，当前未完全实现）。

```json
{
  "org_id": "org_17779115304092028",
  "org_name": "家族理事会",
  "org_mode": "like_family",
  "avatar": "/static/base/profile.png",
  "created_uid": "117772984327043623",
  "manage_uids": ["117772984327043623"],
  "establishday": "2026-01-01",
  "tag_options": ["理事", "成员"],
  "created_at": "2026-01-01 00:00:00"
}
```

**org_mode**: `like_family`（家族型，关系类似族谱）/ `like_org`（组织型，类似单位）

---

## 四、ID 生成规范

| 前缀 | 格式 | 示例 | 用途 |
|------|------|------|------|
| `1{n}` | `1` + 毫秒时间戳 + 4位随机 | `117803810478593506` | 正式用户 UID |
| `2{n}` | `2` + 毫秒时间戳 + 4位随机 | `217803810478593506` | 临时用户 UID |
| `file_` | `file_{ymdhms}_{hex6}` | `file_20260509125427_3f340c` | 上传文件 |
| `event_` | `event_{ymdhms}_{hex6}` | `event_20260505012833_513ed3` | 生涯事件 |
| `blood_family_` | `blood_family_{ymdhms}_{hex6}` | `blood_family_20260508233625_c3ca0b` | 家庭层级 |
| `message_` | `message_{ymdhms}_{hex6}` | `message_20260509123000_a1b2c3` | 消息 |
| `capsule_` | `capsule_{ymdhms}_{hex6}` | `capsule_20260501120914_7cc17c` | 时光胶囊 |
| `engraving_` | `engraving_{ymdhms}_{hex6}` | `engraving_20260508210040_375324` | 雕刻图片 |
| `SQ{n}` | `SQ{ymdhms}{4位随机}` | `SQ202606021234561234` | 支付订单 |
| `org_` | `org_{数字}` | `org_17779115304092028` | 组织 |

---

## 五、索引汇总

| 集合 | 索引 |
|------|------|
| `refresh_tokens` | `uid`, `refresh_token_hash` (unique) |
| `user_auth` | `uid` (unique), `wx_openid`, `dy_openid` |
| `user_profile` | `uid` (unique), `manage_uids` |
| `tmp_user_profile` | `uid` (unique), `manage_uids`, `of_uid` |
| `user_storage_quota` | `uid` (unique) |
| `upload_files` | `upload_file_id` (unique), `uid`, `of_uid`, `url` |
| `career_timeline` | `uid` (unique) |
| `career_events` | `event_id` (unique), `of_uid`, `uid` |
| `family_uid_collation_layer` | `uid` (unique) |
| `family_layer` | `layer_id` (unique) |
| `time_capsules` | `capsule_id` (unique), `(sender_uid, created_at)`, `(status, created_at)`, `unlock_at` |
| `time_capsule_receivers` | `receiver_record_id` (unique), `(capsule_id, receiver_uid)` (unique), `(receiver_uid, unlock_at, created_at)`, `(receiver_uid, read_status, unlock_at)` |
| `engrave` | `uid`, `x`, `y` |
| `messages` | `message_id` (unique), `sender_uid`, `recv_uids`, `biz_key`, `message_type` |

---

## 六、新旧设计差异说明

与 `newREADME.md` 原始设计对比，实际代码中的主要变化：

| 变化点 | 原始设计 | 实际实现 |
|--------|----------|----------|
| upload_files 状态 | 仅 `status` 字段 | 增加 `usage_status` + `audit_status` 双字段 |
| upload_files 字段 | 无 `object_key` | 增加 `object_key` 用于 OSS 操作 |
| upload_files 字段 | 无 `target_type` | 增加 `target_type` 标记目标文档 |
| career_events | 无 `of_type`、`participants`、`pending_participants` | 增加完整共同经历人结构 |
| career_timeline.event_list | 仅 `event_id` + `privacy_setting` | 增加 `sort_order`、`is_pinned`、`participant_ids` 等 |
| refresh_tokens | 无 `refresh_token_hash` | 增加 hash 字段用于安全查询 |
| time_capsules | 无 `content_type`、`unlock_at`、`receiver_count` | 增加辅助字段 |
| 支付体系 | 无 | 增加 `storage_quota_packages`、`storage_quota_pay_orders`、`storage_quota_pay_logs` 三张表 |
| 时光胶囊接收人 | 记录在 `time_capsules.read_uid_list` | 拆出独立 `time_capsule_receivers` 集合 |
