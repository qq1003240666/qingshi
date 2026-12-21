# 青史数据库字典

> 本文件是人类可读的派生文档，最终裁决源是 `backend/db/schema/collections.json`。
> 协同文件：
> 1. `backend/db/schema/collections.json`（最终裁决源：集合名、字段清单、索引清单）
> 2. `backend/db/init_mongodb.py`（执行器：读 JSON → 构造 IndexModel → 同步到 MongoDB）
> 3. 本文件 `backend/db/README.md`（数据库字典：集合名、字段、索引、示例文档）
> 4. `项目模块说明.md` 数据库章节（字段清单摘要）
>
> 四份不一致时以 `collections.json` 为准，并回写本文件与 `项目模块说明.md`。
>
> **当前状态**：共 35 个集合（common + profile + career + family + time_capsule + organization + ai_avatar + engraving + homepage + follow 模块已使用）。
> 后续迁移其他模块时，按「追加集合」流程同步更新。

---

## 追加集合流程

1. 在 `backend/db/schema/collections.json` 的 `collections` 数组末尾追加集合定义（name / desc / fields / indexes）；
2. 在本文件追加该集合的字典条目（字段表 + 索引表 + 示例文档），从 JSON 派生；
3. 如涉及全新集合，同步在 `项目模块说明.md` 数据库章节登记字段结构；
4. `init_mongodb.py` 启动时自动读取 JSON 同步索引到 MongoDB，无需改 Python 代码；
5. 如有字段改名，同步更新所有引用该字段的业务代码。

---

## 集合索引总览

| 集合名 | 索引数 | 唯一索引 | TTL 索引 | 说明 |
|--------|--------|----------|----------|------|
| `user_auth` | 4 | uid, (wx_openid, dy_openid, phone sparse) | - | 用户注册表 |
| `refresh_tokens` | 3 | uid, refresh_token_hash | expires_at | 刷新令牌 |
| `login_tickets` | 2 | ticket_id | expire_at | 扫码登录一次性凭证（H5 轮询换取登录态） |
| `sms_verification_codes` | 2 | - | expire_at | 短信验证码 |
| `user_profile` | 3 | uid | - | 用户资料 |
| `tmp_user_profile` | 3 | uid | - | 虚拟用户资料 |
| `user_storage_quota` | 3 | uid, invite_code(非空唯一) | invited_by_uid(sparse) | 用户存储配额（含邀请码与邀请记录） |
| `storage_quota_packages` | 2 | package_id | - | 存储配额套餐 |
| `storage_quota_pay_orders` | 4 | order_no | - | 配额购买订单 |
| `storage_quota_pay_logs` | 1 | - | - | 配额订单日志 |
| `storage_quota_redeem_codes` | 1 | code | - | 兑换码 |
| `upload_files` | 8 | upload_file_id, object_key | delete_expire_at | 上传文件 |
| `messages` | 5 | message_id | - | 消息 |
| `career_timeline` | 2 | uid(sparse) | - | 生涯时间线 |
| `career_events` | 5 | event_id | - | 生涯事件（含评论/点赞展示计数） |
| `career_event_comments` | 3 | comment_id | - | 生涯事件评论：顶层评论与单层回复 |
| `user_daily_limits` | 2 | (uid, date) | expire_at | 评论/点赞每日独立额度 |
| `family_layer` | 1 | layer_id | - | 家庭关系层 |
| `family_uid_collation_layer` | 1 | uid | - | 用户-家庭对照 |
| `time_capsules` | 7 | capsule_id | - | 时光胶囊 |
| `time_capsule_receivers` | 4 | receiver_record_id | - | 时光胶囊接收关系 |
| `org_profile` | 4 | org_id, (org_name, status) | - | 组织资料 |
| `org_uid_collation_layer` | 8 | (org_id, uid) | - | 组织成员-层对照（对齐 family_uid_collation_layer，多 org_id 与 role） |
| `org_layer` | 6 | layer_id | - | 组织关系层（对齐 family_layer，多 org_id，单上级） |
| `org_favorite` | 3 | favorite_id, (org_id, uid) | - | 组织收藏 |
| `family_invite_records` | 7 | record_id, unique_key | unique_key($gt "") | 家庭邀请二维码记录（register_join 含 anchor_uid 被修改关系用户；tmp_replace 含 invite_secret） |
| `org_invite_records` | 6 | record_id, unique_key | unique_key($gt "") | 组织邀请二维码记录（对齐 family_invite_records：anchor_uid/layer_id/layer_type/role；scene=oir={record_id}，落地页 pages/profile/inviteAccept/inviteAccept） |
| `share_career` | 4 | share_id, uid(部分唯一 is_default) | - | 分享生涯（含默认分享） |
| `ai_avatar` | 4 | avatar_id | - | AI 分身 |
| `engrave` | 6 | image_id(sparse) | is_report(部分索引 {is_report:true}) | 无限画布雕刻图片（四平级字典 display/background/line/related + 举报列表 report） |
| `engraving_home_coords` | 1 | uid | - | 无限画布用户家坐标 |
| `homepages` | 7 | homepage_id | is_report(部分索引 {is_report:true}) | 个人主页主表（人工审核状态机 + 举报 report + 审核留痕 audit_logs 并入主表；支持重新发布的线上/待审双版本） |
| `user_homepage_quota` | 1 | uid | - | 个人主页空间数量配额（默认 3 个；协议不落库，由后端接口下发前端强制确认） |
| `homepage_unpack_tasks` | 3 | task_id | - | 个人主页 ZIP 异步解压任务（worker 轮询执行，成功即删，失败重试超限后主页置 failed） |
| `user_follow` | 3 | (uid, target_uid) | - | 用户单向关注（好友） |
| `user_follow_group` | 2 | (uid, group_id), (uid, name) | - | 用户好友分组 |

---

## 1. user_auth — 用户注册表

**用途**：记录用户的注册登录凭证（微信/抖音 openid、手机号）与 uid 的映射。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户唯一 ID |
| `wx_openid` | string | 否 | 微信 openid |
| `dy_openid` | string | 否 | 抖音 openid |
| `phone` | string | 否 | 手机号 |
| `register_source` | string | 否 | 注册来源（wx/dy/sms） |
| `register_time` | string | 否 | 注册时间（ISO 文本） |
| `last_login_time` | string | 否 | 最后登录时间 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `uid_unique` | uid ASC | ✓ | - |
| `wx_openid_sparse` | wx_openid ASC | - | ✓ |
| `dy_openid_sparse` | dy_openid ASC | - | ✓ |
| `phone_sparse` | phone ASC | - | ✓ |

### 示例文档

```json
{
  "uid": "u_1234567890",
  "wx_openid": "oABC...",
  "dy_openid": null,
  "phone": "13800138000",
  "register_source": "wx",
  "register_time": "2026-09-30T10:00:00+08:00",
  "last_login_time": "2026-10-02T08:30:00+08:00"
}
```

---

## 2. refresh_tokens — 刷新令牌

**用途**：按「用户 + 客户端平台」存储 refresh_token（哈希），用于 token 续期，支持多端同时登录。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 ID |
| `client_platform` | string | 否 | 客户端平台（mp-weixin/mp-toutiao/h5/app-plus/unknown） |
| `refresh_token` | string | 否 | 明文 refresh_token（兼容旧数据） |
| `refresh_token_hash` | string | 否 | SHA-256 哈希后的 refresh_token |
| `created_at` | string | 否 | 创建时间 |
| `expires_at` | date | 否 | 过期时间（TTL 索引自动删除） |

### 索引

| 索引名 | 字段 | unique | sparse | TTL |
|--------|------|--------|--------|-----|
| `uid_unique` | uid ASC, client_platform ASC | ✓ | - | - |
| `refresh_token_hash_unique` | refresh_token_hash ASC | ✓ | ✓ | - |
| `expires_at_ttl` | expires_at ASC | - | - | expireAfterSeconds=0 |

> `uid_unique` 为复合唯一索引：同一用户同一平台重复登录会覆盖旧会话，不同平台各自独立、并行共存。<br>
> 索引名称沿用 `uid_unique` 以触发启动时自动重建（`reconcile_conflicting_indexes` 检测到同名索引的 key 变化会 drop 后重建）。

### 示例文档

```json
{
  "uid": "u_1234567890",
  "client_platform": "mp-weixin",
  "refresh_token_hash": "a1b2c3...",
  "created_at": "2026-10-02T08:30:00+08:00",
  "expires_at": { "$date": "2026-11-01T08:30:00Z" }
}
```

---

## 3. sms_verification_codes — 短信验证码

**用途**：存储短信验证码，用于注册/登录/绑定手机号等场景。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `phone` | string | 是 | 手机号 |
| `scene` | string | 是 | 场景（register/login/bind 等） |
| `code` | string | 是 | 验证码 |
| `used` | bool | 是 | 是否已使用 |
| `created_at` | string | 否 | 创建时间 |
| `expire_at` | date | 是 | 过期时间（TTL 自动删除） |

### 索引

| 索引名 | 字段 | TTL |
|--------|------|-----|
| `phone_scene_used` | phone ASC, scene ASC, used ASC | - |
| `expire_at_ttl` | expire_at ASC | expireAfterSeconds=0 |

### 示例文档

```json
{
  "phone": "13800138000",
  "scene": "login",
  "code": "123456",
  "used": false,
  "created_at": "2026-10-02T08:30:00+08:00",
  "expire_at": { "$date": "2026-10-02T08:35:00Z" }
}
```

---

## 4. user_profile — 用户资料表

**用途**：存储用户的基本资料信息。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 ID |
| `name` | string | 否 | 姓名 |
| `gender` | string | 否 | 性别 |
| `avatar` | string | 否 | 头像 URL |
| `birthday` | string | 否 | 出生日期 |
| `deathday` | string | 否 | 去世日期 |
| `manage_uids` | array<string> | 否 | 管理的虚拟用户 ID 列表 |
| `tags` | array | 否 | 标签 |
| `phone` | string | 否 | 手机号 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `uid_unique` | uid ASC | ✓ | - |
| `phone_sparse` | phone ASC | - | ✓ |
| `manage_uids` | manage_uids ASC | - | - |

---

## 5. tmp_user_profile — 临时用户表（虚拟用户）

**用途**：记录虚拟用户（被管理用户）的资料。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 虚拟用户 ID |
| `name` | string | 否 | 姓名 |
| `gender` | string | 否 | 性别 |
| `avatar` | string | 否 | 头像 URL |
| `birthday` | string | 否 | 出生日期 |
| `deathday` | string | 否 | 去世日期 |
| `manage_uids` | array<string> | 否 | 管理此虚拟用户的 uid 列表 |
| `tags` | array | 否 | 标签 |
| `owner_uid` | string | 否 | 创建该虚拟用户的归属用户 |
| `replace_invite_secret` | string | 否 | 替换邀请密钥 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `uid_unique` | uid ASC | ✓ | - |
| `manage_uids` | manage_uids ASC | - | - |
| `replace_invite_secret_sparse` | replace_invite_secret ASC | - | ✓ |

---

## 6. user_storage_quota — 用户存储配额表

**用途**：记录用户的存储配额与使用情况。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 ID |
| `base_storage_limit_bytes` | int | 否 | 基础配额（字节） |
| `storage_limit_bytes` | int | 否 | 总配额上限（字节） |
| `reserved_bytes` | int | 否 | 上传中预占配额（字节） |
| `used_bytes` | int | 否 | 已使用配额（字节） |
| `total_gift_quota_bytes` | int | 否 | 兑换码/赠送获得配额累计 |
| `total_paid_quota_bytes` | int | 否 | 支付购买配额累计 |
| `total_invited_quota_bytes` | int | 否 | 邀请获得配额累计 |
| `last_pay_order_no` | string | 否 | 最后一笔支付订单号 |
| `invite_code` | string | 否 | 该用户的唯一邀请码（仅非空值参与全局唯一约束） |
| `invite_count` | int | 否 | 已成功邀请的用户数 |
| `invite_records` | array | 否 | 邀请记录列表（元素见下方），原 invite_records 集合合并入此 |
| `invite_code_created_at` | string | 否 | 邀请码生成时间 |
| `invited_by_uid` | string | 否 | 邀请该用户的人 uid（用于防重复发放） |
| `invited_by_code` | string | 否 | 该用户注册时使用的邀请码 |
| `invited_at` | string | 否 | 该用户被邀请的时间 |

**`invite_records` 数组元素结构**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `new_uid` | string | 被邀请人 uid |
| `invite_code` | string | 使用的邀请码 |
| `quota_reward_bytes` | int | 本次奖励配额（字节） |
| `created_at` | string | 记录创建时间 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `uid_unique` | uid ASC | ✓ | - |
| `invite_code_unique` | invite_code ASC | ✓ | -（部分唯一索引：`invite_code` 非空时生效） |
| `invited_by_uid_sparse` | invited_by_uid ASC | - | ✓ |

---

## 7. storage_quota_packages — 存储配额套餐

**用途**：可购买的存储配额套餐配置。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `package_id` | string | 是 | 套餐 ID |
| `name` | string | 否 | 套餐名称 |
| `quota_bytes` | int | 否 | 配额（字节） |
| `amount_fen` | int | 否 | 价格（分） |
| `status` | string | 否 | 状态（active/inactive） |
| `sort_order` | int | 否 | 排序序号 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `package_id_unique` | package_id ASC | ✓ |
| `status_sort_order` | status ASC, sort_order ASC | - |

---

## 8. storage_quota_pay_orders — 配额购买订单

**用途**：存储配额购买的订单记录。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `order_no` | string | 是 | 订单编号 |
| `uid` | string | 是 | 用户 ID |
| `package_id` | string | 否 | 套餐 ID |
| `quota_bytes` | int | 否 | 购买配额 |
| `amount_fen` | int | 否 | 支付金额（分） |
| `channel` | string | 否 | 支付渠道（wechat/douyin） |
| `status` | string | 否 | 状态（pending/paid/failed/refunded） |
| `transaction_id` | string | 否 | 第三方交易编号 |
| `created_at` | string | 否 | 创建时间 |
| `paid_at` | string | 否 | 支付时间 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `order_no_unique` | order_no ASC | ✓ | - |
| `uid_created_at` | uid ASC, created_at DESC | - | - |
| `uid_status` | uid ASC, status ASC | - | - |
| `transaction_id_sparse` | transaction_id ASC | - | ✓ |

---

## 9. storage_quota_pay_logs — 配额订单日志

**用途**：记录配额订单的操作日志（创建、请求付款、支付成功等）。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `order_no` | string | 是 | 订单编号 |
| `action` | string | 否 | 动作（create/request_pay/pay_success） |
| `content` | object | 否 | 动作内容（渠道、商品、交易编号等） |
| `created_at` | string | 否 | 时间 |

### 索引

| 索引名 | 字段 |
|--------|------|
| `order_no_created_at` | order_no ASC, created_at DESC |

---

## 10. storage_quota_redeem_codes — 兑换码

**用途**：存储配额兑换码。由管理脚本 `scripts/generate_redeem_codes.py` 生成，用户通过 `/redeem_storage_quota_code` 接口兑换。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `code` | string | 是 | 兑换码（业务唯一键，大写字母+数字，去除易混淆字符 OI0L1） |
| `redeem_code_id` | string | 否 | 兑换码 ID，格式 `quota_redeem_{timestamp}_{token_hex}` |
| `quota_bytes` | int | 否 | 兑换增加配额（字节） |
| `status` | string | 否 | 状态：`active`（未兑换）/ `redeemed`（已兑换）/ `expired`（已过期） |
| `reward_prompt` | string | 否 | 兑换成功后前端展示的提示语 |
| `created_by` | string | 否 | 创建人（默认 system） |
| `redeemed_uid` | string | 否 | 兑换人 uid（未兑换时为空字符串） |
| `redeemed_at` | string | 否 | 兑换时间（未兑换时为空字符串） |
| `stop_redeem_at` | datetime | 否 | 截止兑换时间（UTC datetime 对象，用于 `$gt` 比较） |
| `stop_redeem_at_text` | string | 否 | 截止兑换时间文本（`YYYY-MM-DD HH:MM:SS`） |
| `note` | string | 否 | 备注 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `code_unique` | code ASC | ✓ | ✓ |

---

## 11. upload_files — 上传文件表

**用途**：记录所有用户上传文件的完整生命周期（上传中 → 已确认 → 审核中 → 审核通过/拒绝 → 软删除）。

### 字段

**核心字段**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `upload_file_id` | string | 是 | 资源 ID（唯一） |
| `uid` | string | 是 | 上传用户 ID |
| `of_uid` | string | 否 | 归属用户 ID |
| `biz_type` | string | 否 | 业务类型（avatar/career_media/family_image 等） |
| `target_type` | string | 否 | 目标集合（user_profile/tmp_user_profile/org_profile） |
| `object_key` | string | 是 | OSS 对象 key（唯一） |
| `url` | string | 否 | 文件公开 URL |
| `file_name` | string | 否 | 原始文件名 |
| `file_ext` | string | 否 | 文件扩展名 |
| `content_type` | string | 否 | MIME 类型 |
| `file_size` | int | 否 | 文件大小（字节） |
| `upload_page` | string | 否 | 上传页面标识 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

**状态字段**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `usage_status` | string | 否 | 使用状态（pending/active/invalid/deleted） |
| `audit_status` | string | 否 | 审核状态（pending/active/invalid/deleted） |
| `status` | string | 否 | 旧版合并状态（pending/active），保留兼容 |

**审核字段**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `audit_source` | string | 否 | 审核渠道（wechat/aliyun/douyin） |
| `audit_task_id` | string | 否 | 审核任务 ID |
| `audit_data_id` | string | 否 | 阿里云审核 data_id |
| `audit_task_type` | string | 否 | 审核任务类型（wechat 等） |
| `audit_result_suggest` | string | 否 | 审核建议（pass/risky） |
| `audit_result_risk_level` | string | 否 | 风险等级 |
| `audit_result_audio` | object | 否 | 音频审核结果 |
| `audit_result_frame` | object | 否 | 视频帧审核结果 |
| `audit_result_ext` | object | 否 | 审核扩展信息 |

**生命周期字段**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `delete_expire_at` | date | 否 | 软删除过期时间（TTL 自动清理） |

### 索引

| 索引名 | 字段 | unique | sparse | TTL |
|--------|------|--------|--------|-----|
| `upload_file_id_unique` | upload_file_id ASC | ✓ | - | - |
| `object_key_unique` | object_key ASC | ✓ | - | - |
| `uid_created_at` | uid ASC, created_at DESC | - | - | - |
| `uid_status` | uid ASC, status ASC | - | - | - |
| `of_uid_biz_type` | of_uid ASC, biz_type ASC | - | - | - |
| `audit_task_id_sparse` | audit_task_id ASC | - | ✓ | - |
| `audit_data_id_sparse` | audit_data_id ASC | - | ✓ | - |
| `delete_expire_at_ttl` | delete_expire_at ASC | - | - | expireAfterSeconds=0 |

---

## 12. messages — 消息表

**用途**：存储系统消息与审批消息。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `message_id` | string | 是 | 消息 ID |
| `sender_uid` | string | 否 | 发送人（系统消息为 'system'） |
| `recv_uids` | array<string> | 否 | 接收人列表 |
| `read_uids` | array<string> | 否 | 已读人列表 |
| `approval_groups` | array | 否 | 审批分组 |
| `biz_key` | string | 否 | 业务关联 key（如 system_content_audit_reject:{upload_file_id}） |
| `message_type` | string | 否 | 消息类型（如 system_content_audit_reject） |
| `message_status` | string | 否 | 消息状态（pending/done 等） |
| `executed_status` | bool | 否 | 是否已执行 |
| `executed_at` | string | 否 | 执行时间 |
| `payload` | object | 否 | 消息内容（title/content/action_type 等） |
| `carete_at` | string | 否 | 创建时间（老代码 typo，保留兼容） |
| `created_at` | string | 否 | 创建时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `message_id_unique` | message_id ASC | ✓ |
| `recv_uids_status` | recv_uids ASC, message_status ASC | - |
| `biz_key_executed_status` | biz_key ASC, executed_status ASC | - |
| `biz_key_message_status` | biz_key ASC, message_status ASC | - |
| `carete_at` | carete_at DESC | - |
| `created_at` | created_at DESC | - |

---

## 13. 邀请数据（已合并入 user_storage_quota）

原 `user_invite_codes` 与 `invite_records` 两个集合已废弃，邀请相关数据全部合并入 [`user_storage_quota`](#6-user_storage_quota--用户存储配额表) 文档：

- 用户自身邀请码 → `invite_code`（非空时唯一，部分唯一索引；未生成邀请码时为空字符串，不参与唯一约束）
- 邀请人数统计 → `invite_count`
- 邀请记录明细 → `invite_records` 数组
- 防重复邀请标记 → 被邀请人配额文档的 `invited_by_uid` / `invited_by_code` 字段

历史 `user_invite_codes` / `invite_records` 集合数据不再被读取，可手动清理。

---

## 14. career_timeline — 生涯时间线

**用途**：记录用户（或虚拟用户/组织）的生涯事件列表。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 否 | 用户 ID（稀疏唯一） |
| `of_type` | string | 否 | 归属类型（user/org） |
| `of_id` | string | 否 | 归属 ID |
| `event_list` | array | 否 | 事件链接项列表：`[{event_id, privacy_setting(all/private/selected), designated_uid[]}]` |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `uid_unique` | uid ASC | ✓ | ✓ |
| `of_type_of_id` | of_type ASC, of_id ASC | - | - |

---

## 16. career_events — 生涯事件

**用途**：记录单个生涯事件的详细信息。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `event_id` | string | 是 | 事件 ID |
| `uid` | string | 否 | 创建者 uid |
| `of_type` | string | 否 | 归属类型（user/organization） |
| `of_id` | string | 否 | 归属 ID（个人为 uid，组织为 org_id） |
| `of_uid` | string | 否 | 归属用户 uid（组织生涯时为组织 ID） |
| `title` | string | 否 | 标题 |
| `content` | string | 否 | 内容 |
| `location` | object | 否 | 地址信息 {text, coords?} |
| `media_list` | array | 否 | 媒体资源列表 |
| `is_Stage` | bool | 否 | 是否阶段性事件 |
| `start_date` | string | 否 | 开始日期（YYYY-MM-DD） |
| `end_date` | string | 否 | 结束日期（阶段性事件才填） |
| `event_tag` | string | 否 | 事件类型标签（共 25 个） |
| `share_uids` | array<string> | 否 | 共同参与者（已同意共同经历） |
| `invite_uids` | array<string> | 否 | 正在邀请的共同参与者（待响应） |
| `comment_count` | int | 否 | 未删除评论及回复总数，旧事件缺省为 0 |
| `like_count` | int | 否 | 事件累计点赞次数，旧事件缺省为 0 |
| `created_at` | string | 否 | 创建时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `event_id_unique` | event_id ASC | ✓ |
| `of_type_of_id` | of_type ASC, of_id ASC | - |
| `uid_idx` | uid ASC（sparse） | - |
| `share_uids_idx` | share_uids ASC | - |
| `invite_uids_idx` | invite_uids ASC | - |

---

## 17. family_layer — 家庭关系层

**用途**：表示家庭关系（父母-子女）。（后期改名 `family_relationship`）

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `layer_id` | string | 是 | 家庭 ID |
| `parent_uids` | array<string> | 否 | 父母 uid 列表 |
| `child_uids` | array<string> | 否 | 子女 uid 列表 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `layer_id_unique` | layer_id ASC | ✓ |

---

## 18. family_uid_collation_layer — 用户-家庭对照表

**用途**：表示用户属于哪个家庭。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 ID |
| `parent_layer_ids` | array<string> | 否 | 父级关系层 ID 列表 |
| `child_layer_ids` | array<string> | 否 | 子级关系层 ID 列表 |
| `privacy_setting` | object | 否 | 族谱隐私设置：`{show_career, member_show_career, member_show_userinfo, visible_level, default_career, share_id, share_title}`（族谱无访客概念） |

**privacy_setting 字段说明**：

| 子字段 | 类型 | 说明 |
|--------|------|------|
| `show_career` | bool | 派生字段（=member_show_career），兼容旧数据 |
| `member_show_career` | bool | 族谱成员是否可查看生涯 |
| `member_show_userinfo` | bool | 族谱成员是否可查看个人信息 |
| `visible_level` | int | 血缘关系可见范围（0-99，99 为不限制） |
| `default_career` | bool | 生涯跳转方式：true=全部生涯，false=指定分享 |
| `share_id` | string | 指定分享的分享 ID（default_career=false 时生效） |
| `share_title` | string | 指定分享标题（按 share_id 解析） |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `uid_unique` | uid ASC | ✓ |

---

## 19. time_capsules — 时光胶囊

**用途**：发送人封存的文字/图片/视频内容，到达解锁时间后接收人可查看完整内容。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `capsule_id` | string | 是 | 胶囊 ID（capsule_ 前缀） |
| `sender_uid` | string | 是 | 发送人 uid |
| `title` | string | 否 | 胶囊标题（最长 30 字） |
| `content_type` | string | 否 | 内容类型（text_only/image_only/image_text/video_capsule） |
| `text_content` | string | 否 | 文字内容（最长 500 字） |
| `media_list` | array | 否 | 媒体列表，元素：{upload_file_id, url, media_type, content_type, file_size} |
| `cover_url` | string | 否 | 封面图 URL（取 media_list 中第一张图片） |
| `receiver_uid_list` | array<string> | 否 | 接收人 uid 列表（仅正式用户） |
| `receiver_count` | int | 否 | 接收人数量 |
| `unlock_date` | string | 否 | 解锁日期（YYYY-MM-DD） |
| `unlock_at` | string | 否 | 解锁时间（YYYY-MM-DD HH:MM:SS） |
| `status` | string | 否 | 状态（active/deleted） |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |
| `deleted_at` | string | 否 | 删除时间（软删） |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `capsule_id_unique` | capsule_id ASC | ✓ |
| `media_list_upload_file_id` | media_list.upload_file_id ASC | - |
| `sender_uid_idx` | sender_uid ASC | - |
| `receiver_uid_list_idx` | receiver_uid_list ASC | - |
| `status_idx` | status ASC | - |
| `sender_uid_status_idx` | sender_uid ASC + status ASC | - |
| `unlock_at_idx` | unlock_at ASC | - |

---

## 20. time_capsule_receivers — 时光胶囊接收关系

**用途**：每条记录代表一个接收人与一枚胶囊的关联，含该接收人的解锁/已读状态。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `receiver_record_id` | string | 是 | 接收记录 ID（capsule_receiver_ 前缀） |
| `capsule_id` | string | 是 | 关联的胶囊 ID |
| `sender_uid` | string | 否 | 发送人 uid（冗余字段，便于反查） |
| `receiver_uid` | string | 是 | 接收人 uid |
| `unlock_at` | string | 否 | 解锁时间（冗余自 time_capsules.unlock_at） |
| `read_status` | string | 否 | 已读状态（unread/read） |
| `read_at` | string | 否 | 已读时间 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `receiver_record_id_unique` | receiver_record_id ASC | ✓ |
| `capsule_id_idx` | capsule_id ASC | - |
| `receiver_uid_idx` | receiver_uid ASC | - |
| `capsule_id_receiver_uid_idx` | capsule_id ASC + receiver_uid ASC | - |

---

## 21. org_profile — 组织资料表

**用途**：记录组织的基本信息、管理员、创始人节点和状态。原 organization 模块集合，本次迁移新增 `root_node_id`/`org_mode`/`establishday`/`is_dissolved`/`dissolved_at`/`tag_options`/`member_count`/`favorite_count` 字段。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `org_id` | string | 是 | 组织 ID（org_ 前缀） |
| `org_name` | string | 是 | 组织名称（与 status 复合唯一，防重名） |
| `avatar` | string | 否 | 组织头像 URL |
| `introduction` | string | 否 | 组织简介 |
| `label` | array&lt;string&gt; | 否 | 组织标签列表 |
| `created_uid` | string | 是 | 创建者 uid |
| `manage_uids` | array&lt;string&gt; | 否 | 管理员 uid 列表 |
| `root_node_id` | string | 是 | 组织关系树根节点 uid（创始人） |
| `org_mode` | string | 否 | 组织模式（single_parent_multi_child） |
| `status` | string | 是 | 状态（active/dissolved） |
| `establishday` | string | 否 | 成立日期 |
| `is_dissolved` | bool | 否 | 是否已解散 |
| `dissolved_at` | string | 否 | 解散时间 |
| `tag_options` | array&lt;string&gt; | 否 | 组织成员角色选项列表 |
| `member_count` | int | 否 | 成员数量 |
| `favorite_count` | int | 否 | 收藏数量 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `org_id_unique` | org_id ASC | ✓ |
| `org_name_status_unique` | org_name ASC, status ASC | ✓ |
| `created_uid_idx` | created_uid ASC | - |
| `status_idx` | status ASC | - |

### 示例文档

```json
{
  "org_id": "org_1701234567890abcdef",
  "org_name": "青史家族",
  "avatar": "https://oss.example.com/org/avatar.png",
  "introduction": "记录家族成员与关系",
  "label": ["家族", "文化"],
  "created_uid": "u_1234567890",
  "manage_uids": ["u_1234567890"],
  "root_node_id": "u_1234567890",
  "org_mode": "single_parent_multi_child",
  "status": "active",
  "establishday": "2026-01-01",
  "is_dissolved": false,
  "dissolved_at": "",
  "tag_options": ["族长", "长老", "成员"],
  "member_count": 5,
  "favorite_count": 2,
  "created_at": "2026-01-01T10:00:00+08:00",
  "updated_at": "2026-10-13T15:00:00+08:00"
}
```

---

## 22. org_uid_collation_layer — 组织成员-层对照表

**用途**：记录每个用户在组织中的归属层级与身份标签。对齐 `family_uid_collation_layer`，差异仅多 `org_id`（区分不同组织）与 `role`（身份标签，卡片右下角代替称谓显示）。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `org_id` | string | 是 | 组织 ID（区分不同组织，family_uid_collation_layer 无此字段） |
| `uid` | string | 是 | 成员 uid |
| `parent_layer_ids` | array&lt;string&gt; | 否 | 父级关系层 ID 列表 |
| `child_layer_ids` | array&lt;string&gt; | 否 | 子级关系层 ID 列表 |
| `role` | string | 否 | 成员身份标签（从组织 `tag_options` 中选择，卡片右下角代替称谓显示） |
| `privacy_setting` | object | 否 | 成员隐私设置 |
| `created_at` | string | 否 | 记录创建时间 |
| `updated_at` | string | 否 | 记录更新时间 |

**`privacy_setting` 对象结构**：

| 字段 | 类型 | 说明 |
|------|------|------|
| `guest_show_userinfo` | bool | 游客是否可见详细信息 |
| `member_show_userinfo` | bool | 组织其他成员是否可见详细信息 |
| `guest_show_career` | bool | 游客是否可见生涯 |
| `member_show_career` | bool | 组织其他成员是否可见生涯 |
| `default_career` | bool | 是否使用默认生涯展示（true 时忽略 share_id/passwd） |
| `share_id` | string | 分享型生涯 ID |
| `passwd` | string | 生涯访问密码 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `org_id_uid_unique` | org_id ASC, uid ASC | ✓ |
| `uid_idx` | uid ASC | - |
| `org_id_idx` | org_id ASC | - |

### 示例文档

```json
{
  "org_id": "org_1701234567890abcdef",
  "uid": "u_1234567890",
  "parent_layer_ids": [],
  "child_layer_ids": ["org_layer_001", "org_layer_002"],
  "role": "族长",
  "privacy_setting": {
    "guest_show_userinfo": true,
    "member_show_userinfo": true,
    "guest_show_career": true,
    "member_show_career": true,
    "default_career": true,
    "share_id": "",
    "passwd": ""
  },
  "created_at": "2026-01-01T10:00:00+08:00",
  "updated_at": "2026-10-13T15:00:00+08:00"
}
```

---

## 23. org_layer — 组织关系层表

**用途**：记录组织内每层关系的父子成员。对齐 `family_layer`，差异仅多 `org_id`（区分不同组织）；`parent_uids_list` 最多一个上级（无则为空数组），与 family 的双亲结构不同。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `layer_id` | string | 是 | 关系层 ID（org_layer_ 前缀） |
| `org_id` | string | 是 | 所属组织 ID（family_layer 无此字段） |
| `parent_uids_list` | array&lt;string&gt; | 否 | 父级成员 uid 列表（最多一个上级，无则为空数组） |
| `child_uids_list` | array&lt;string&gt; | 否 | 子级成员 uid 列表 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `layer_id_unique` | layer_id ASC | ✓ |
| `org_id_idx` | org_id ASC | - |
| `parent_uids_list_idx` | parent_uids_list ASC | - |
| `child_uids_list_idx` | child_uids_list ASC | - |

### 示例文档

```json
{
  "layer_id": "org_layer_001",
  "org_id": "org_1701234567890abcdef",
  "parent_uids_list": ["u_1234567890"],
  "child_uids_list": ["u_1111111111", "u_2222222222"],
  "created_at": "2026-01-01T10:00:00+08:00",
  "updated_at": "2026-10-13T15:00:00+08:00"
}
```

---

## 24. org_favorite — 组织收藏表

**用途**：记录用户收藏的组织。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `favorite_id` | string | 是 | 收藏记录 ID（org_favorite_ 前缀） |
| `org_id` | string | 是 | 组织 ID |
| `uid` | string | 是 | 收藏用户 uid |
| `created_at` | string | 否 | 收藏时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `favorite_id_unique` | favorite_id ASC | ✓ |
| `org_id_uid_unique` | org_id ASC, uid ASC | ✓ |
| `uid_idx` | uid ASC | - |

### 示例文档

```json
{
  "favorite_id": "org_favorite_1701234567890abcdef",
  "org_id": "org_1701234567890abcdef",
  "uid": "u_1234567890",
  "created_at": "2026-10-13T15:00:00+08:00"
}
```

---

## 25. share_career — 分享生涯

**用途**：记录用户分享生涯事件生成的链接与统计（career 模块）。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `share_id` | string | 是 | 分享 ID |
| `uid` | string | 否 | 分享归属 uid |
| `title` | string | 否 | 分享标题 |
| `event_ids` | array | 否 | 分享的事件 ID 列表 |
| `hide_age` | bool | 否 | 是否隐藏年龄 |
| `time_range` | object | 否 | 限定时间范围 {start_date?, end_date?} |
| `is_default` | bool | 否 | 是否默认分享：陌生人/好友搜索该用户时展示的生涯，每个归属用户最多一条 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `share_id_unique` | share_id ASC | ✓ |
| `uid_created_at` | uid ASC, created_at DESC | - |
| `uid_default_unique` | uid ASC（部分唯一索引 `{"is_default": true}`） | ✓ |

---

## 26. ai_avatar — AI 分身

**用途**：记录用户的 AI 数字分身创建任务、性格 skill、声音复刻、权限与 TTS 用量等（ai_avatar 模块）。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `avatar_id` | string | 是 | 分身 ID（_id 的字符串形式，唯一） |
| `target_uid` | string | 是 | 分身归属的目标用户 uid（被扮演者） |
| `owner_uid` | string | 是 | 创建者 uid |
| `target_type` | string | 否 | 目标用户类型：self / virtual / managed |
| `avatar_name` | string | 否 | 分身对外展示名称 |
| `avatar_icon` | string | 否 | 分身头像 URL |
| `status` | string | 否 | 分身状态：creating / active / disabled |
| `create_step` | int | 否 | 创建向导当前步骤（1~3） |
| `voice_id` | string | 否 | 百炼复刻音色 ID |
| `voice_status` | string | 否 | 声音复刻状态：pending / success / failed |
| `voice_task_id` | string | 否 | 声音复刻内部任务 ID |
| `voice_request_id` | string | 否 | 百炼复刻请求 ID |
| `voice_error` | string | 否 | 声音复刻错误信息 |
| `voice_sample_oss` | string | 否 | 复刻样本音频 OSS URL |
| `voice_model` | string | 否 | TTS 模型名 |
| `skill_text` | string | 否 | 角色扮演指令文本 |
| `skill_raw_answers` | object | 否 | 问卷原始答案（q1~q18） |
| `greeting` | string | 否 | 分身初始问候语 |
| `visible_entries` | array&lt;string&gt; | 否 | 兼容旧字段：可见入口列表 |
| `stranger_access` | boolean | 否 | 兼容旧字段：陌生人是否可访问 |
| `career_scope` | string | 否 | 生涯读取范围：full / shared |
| `shared_id` | string | 否 | 分享型生涯范围的 share_id |
| `permission` | object | 否 | 权限对象 |
| `tts_char_count` | number | 否 | 预留字段：当前代码未写入（配额按 uid 走 ai_tts_usage） |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `avatar_id_unique` | avatar_id ASC（partial：仅 `avatar_id` 为 string 时生效） | ✓ |
| `target_uid_status` | target_uid ASC, status ASC | - |
| `owner_uid_status` | owner_uid ASC, status ASC | - |
| `updated_at_desc` | updated_at DESC | - |

---

## 27. engrave — 无限画布雕刻图片主表

**用途**：一张图片即一条记录，含世界坐标与**四个平级字典**（显示样式 / 背景图 / 连线 / 关联内容）。四字典按需写入，无内容时写空对象 `{}`（创建时不预填内容）。

### 字段

**顶层字段（始终写入）**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image_id` | string | 是 | 画布图片唯一 ID（`engraving_` 前缀） |
| `image_url` | string | 是 | 图片 OSS 公开 URL |
| `uid` | string | 是 | 上传用户 uid |
| `x` | int | 是 | 世界坐标 X（图片左上角） |
| `y` | int | 是 | 世界坐标 Y（图片左上角） |
| `width` | int | 否 | 图片渲染宽度（世界坐标，最小 72） |
| `height` | int | 否 | 图片渲染高度（世界坐标，最小 72） |
| `upload_file_id` | string | 否 | 关联的上传文件 ID（引用清理与配额回退用） |
| `created_at` | string | 是 | 创建时间 |
| `updated_at` | string | 是 | 更新时间 |

**四个平级字典（`type: object`，无内容时 `{}`）**

| 字典 | 子字段 | 说明 |
|------|--------|------|
| `display` | `style` | 显示样式：circle / rounded / none |
| `background` | `is_background`, `group_id`, `row`, `col`, `rows`, `cols`, `source_width`, `source_height`, `width`, `height` | 背景图（分片拼图）信息 |
| `line` | `list`: array&lt;{`target_image_id`, `line_type`, `target_x`, `target_y`, `target_width`, `target_height`}&gt;；兼容单目标 legacy `target_image_id` / `target_type` / `target_x` / `target_y` / `target_width` / `target_height` | 连线信息 |
| `related` | `type`, `person`, `event`, `person_career`, `person_event`, `share_id`, `share_password`, `share_title`, `homepage_id`, `homepage_title`, `homepage_uid`, `org_career`, `org_event`, `org_event_id`, `org_event_title`, `org_name`, `org_career_share_id`, `org_career_share_title` | 关联内容（人/事迹/分享/个人主页/组织） |

**举报相关字段（并入主表，替代独立 engraving_reports 集合）**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `report` | array | 否 | 举报列表（无举报时 `[]`），元素：`{report_id, reporter_uid, report_type, report_content, report_created_at, report_reviewed_at(预留), review_result(预留)}` |
| `is_report` | bool | 否 | 是否有待处理举报：true=有举报待后台查看，后台处理后置为 false；默认不写入（等同 false） |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `image_id_unique` | image_id ASC | ✓ | ✓ |
| `uid_idx` | uid ASC | - | - |
| `upload_file_id_idx` | upload_file_id ASC | - | - |
| `related_person_idx` | related.person ASC | - | - |
| `background_group_id_idx` | background.group_id ASC | - | ✓ |
| `is_report_idx` | is_report ASC（部分索引 `{"is_report": true}`） | - | - |

> `is_report_idx` 为部分索引：索引中只含被举报文档，后台筛选待处理举报图片时扫描量最小。

### 示例文档

```json
{
  "image_id": "engraving_1701234567890abcd",
  "image_url": "https://oss.example.com/engraving/a.png",
  "uid": "u_1234567890",
  "x": 120,
  "y": -40,
  "width": 240,
  "height": 240,
  "upload_file_id": "upload_1701234567890abcd",
  "created_at": "2026-10-16T10:00:00+08:00",
  "updated_at": "2026-10-16T10:00:00+08:00",
  "display": { "style": "circle" },
  "background": {},
  "line": { "list": [{ "target_image_id": "engraving_1701234500000efgh", "line_type": "smooth_curve_up", "target_x": 400, "target_y": -40, "target_width": 240, "target_height": 240 }] },
  "related": { "type": "person", "person": "u_1234567890" },
  "report": [],
  "is_report": false
}
```

---

## 28. engraving_home_coords — 无限画布用户家坐标

**用途**：记录每位用户进入画布时的默认落点（home 坐标），老项目无索引，本次迁移补齐 uid 唯一索引以保证 upsert 语义。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 uid |
| `home_x` | int | 是 | 家坐标 X |
| `home_y` | int | 是 | 家坐标 Y |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `uid_unique` | uid ASC | ✓ |

---

## 29. homepages — 个人主页主表

**用途**：一条记录对应一个用户上传的静态站点。前端调 `/homepage/get_zip_upload_signature` 获取专用 bucket（`qingshichangcun-homepages`）直传凭证 → ZIP 直传 `{uid}/{homepage_id}/v{n}/source.zip`（不经字节配额预占/确认）→ `submit_audit`/`resubmit_audit` HEAD 校验后写入 `homepage_unpack_tasks` 任务 → worker 定时轮询异步解压+静态扫描/改写 → 人工审核通过后才允许发布与生成分享二维码。旧数据 `homepage_unpacked/` 前缀仍在通用 bucket，按 object_key 前缀自动分流。举报与审核留痕均并入主表（对齐 `engrave` 规范），替代老项目独立 `homepage_reports` / `homepage_audit_logs` 集合。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `homepage_id` | string | 是 | 主页唯一 ID（`homepage_` 前缀） |
| `uid` | string | 是 | 上传者 uid |
| `of_uid` | string | 是 | 归属用户 uid（本人或代管的虚拟用户，需过 can_manage_target_user 校验） |
| `title` | string | 否 | 主页标题 |
| `description` | string | 否 | 主页简介 |
| `status` | string | 否 | 状态机：draft 上传完毕待解压 / unpacking 解压中 / pending_review 待人工审核 / active 已发布 / rejected 审核拒绝 / failed 处理失败 / offline 已下架 |
| `version` | int | 否 | 当前线上版本号（存量缺失按 1 处理，重新发布通过后递增） |
| `release_status` | string | 否 | 待发布版本状态：空串=无待发布版本 / draft 新版本待解压 / unpacking 新版本解压中 / pending_review 新版本待审核；不影响 status，审核期间线上版本继续可访问 |
| `pending_version` | int | 否 | 待发布版本号（重新发布时为 version+1） |
| `pending_source_upload_file_id` | string | 否 | 待发布版本来源 ZIP 的 upload_file_id（旧链路字段，新链路恒空） |
| `pending_oss_prefix` | string | 否 | 待发布版本解压产物 OSS 目录前缀（新链路 `{uid}/{homepage_id}/v{n}/` 独立 bucket；旧数据 `homepage_unpacked/{uid}/{homepage_id}/v{n}/`） |
| `pending_entry_path` | string | 否 | 待发布版本入口 HTML 相对路径 |
| `pending_file_count` | int | 否 | 待发布版本解压后文件总数 |
| `pending_total_size` | int | 否 | 待发布版本解压后总大小（字节；旧链路用于审核拒绝时退还配额，新链路不再占用字节配额） |
| `pending_upload_file_id` | string | 否 | 待发布版本汇总 upload_files 记录 ID（旧链路字段，新链路恒空） |
| `pending_submit_at` | string | 否 | 待发布版本提交时间 |
| `pending_reject_reason` | string | 否 | 待发布版本最近一次解压失败/审核拒绝原因（通过后清空，线上版本不受影响） |
| `reject_reason` | string | 否 | 审核拒绝/处理失败原因 |
| `source_upload_file_id` | string | 否 | 来源 ZIP 的 upload_file_id（旧链路字段，新链路恒空；引用 upload_files，ZIP 延迟删除后该记录随之清理） |
| `entry_path` | string | 否 | 入口 HTML 相对路径（默认 index.html，取解压产物中最浅层 html） |
| `oss_prefix` | string | 否 | 解压产物 OSS 目录前缀（新链路 `{uid}/{homepage_id}/v{n}/` 独立 bucket，v1 也带后缀；旧数据 `homepage_unpacked/{uid}/{homepage_id}/` 通用 bucket） |
| `file_count` | int | 否 | 解压后文件总数 |
| `total_size` | int | 否 | 解压后总大小（字节；旧链路在 upload_files 登记一条目录汇总记录，新链路不再登记） |
| `cover_url` | string | 否 | 封面图 URL |
| `bind_share_id` | string | 否 | 绑定的生涯分享 ID（share_career.share_id，空=未绑定） |
| `view_count` | int | 否 | 累计访问次数（proxy_entry 统计） |
| `last_view_at` | string | 否 | 最近访问时间 |
| `report` | array | 否 | 举报列表（无举报时 `[]`），元素：`{report_id, reporter_uid(可选), reporter_fingerprint(浏览器指纹，必填), report_type, report_content, report_created_at, report_reviewed_at(空=审核中), review_result(known=已知晓)}`；同一指纹审核中上限 10 条 |
| `is_report` | bool | 否 | 是否有待处理举报：true=有举报待后台查看，处理后置 false；默认不写入（等同 false） |
| `audit_logs` | array | 否 | 审核留痕（并入主表），元素：`{action(submit/resubmit/review_pass/review_reject/offline), operator_uid, remark, created_at, version(可选)}` |
| `published_at` | string | 否 | 发布时间（审核通过时间） |
| `reviewed_at` | string | 否 | 最近一次人工审核时间 |
| `reviewer_uid` | string | 否 | 最近一次人工审核的管理员 uid |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique | sparse |
|--------|------|--------|--------|
| `homepage_id_unique` | homepage_id ASC | ✓ | - |
| `uid_status_idx` | uid ASC, status ASC | - | - |
| `of_uid_idx` | of_uid ASC | - | - |
| `status_idx` | status ASC | - | - |
| `bind_share_id_sparse` | bind_share_id ASC | - | ✓ |
| `is_report_idx` | is_report ASC（部分索引 `{"is_report": true}`） | - | - |
| `report_fingerprint_idx` | report.reporter_fingerprint ASC | - | ✓ |
| `release_status_idx` | release_status ASC | - | ✓ |

### 示例文档

```json
{
  "homepage_id": "homepage_1701234567890abcd",
  "uid": "u_1234567890",
  "of_uid": "u_1234567890",
  "title": "我的个人主页",
  "description": "记录我的一生",
  "status": "active",
  "version": 2,
  "release_status": "",
  "pending_version": 0,
  "pending_reject_reason": "",
  "reject_reason": "",
  "source_upload_file_id": "upload_1701234567890abcd",
  "entry_path": "index.html",
  "oss_prefix": "homepage_unpacked/u_1234567890/homepage_1701234567890abcd",
  "file_count": 12,
  "total_size": 345678,
  "cover_url": "",
  "bind_share_id": "share_1701234567890abcd",
  "view_count": 36,
  "last_view_at": "2026-10-24T10:00:00+08:00",
  "report": [],
  "is_report": false,
  "published_at": "2026-10-24T09:00:00+08:00",
  "reviewed_at": "2026-10-24T09:00:00+08:00",
  "reviewer_uid": "u_admin",
  "created_at": "2026-10-23T10:00:00+08:00",
  "updated_at": "2026-10-24T10:00:00+08:00"
}
```

---

## 30. user_homepage_quota — 个人主页配额表

**用途**：每用户一条，仅记录可上传的空间数量配额（默认 3 个，即最多同时持有 3 个主页，删除主页后释放）。本期无充值体系：审核免费不限次。协议文案由后端接口下发，前端上传前强制确认，不落库（替代老项目独立 `homepage_agreements` 集合）。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 uid |
| `space_total` | int | 否 | 空间配额总数（默认 3） |
| `space_used` | int | 否 | 已使用空间配额（已占用主页数，删除主页后释放） |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `uid_unique` | uid ASC | ✓ |

---

## 31. homepage_unpack_tasks — 个人主页 ZIP 异步解压任务表

**用途**：上传提交后写入任务，`worker.py` 定时轮询执行解压+静态扫描。任务成功后删除记录；失败保留记录并重试，超过重试上限后任务删除、主页置 `failed`。任务挂在 worker 进程执行，避免解压大文件阻塞 FastAPI 主程序。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `task_id` | string | 是 | 任务唯一 ID（`hputask_` 前缀） |
| `homepage_id` | string | 是 | 关联主页 ID（引用 homepages.homepage_id） |
| `uid` | string | 是 | 上传者 uid |
| `source_upload_file_id` | string | 否 | 来源 ZIP 的 upload_file_id（旧链路任务字段，新链路为空；引用 upload_files） |
| `source_object_key` | string | 是 | 来源 ZIP 的 OSS object key（worker 下载依据） |
| `status` | string | 否 | 任务状态：pending 待执行 / processing 执行中 / failed 执行失败待重试 |
| `task_type` | string | 否 | 任务类型：create 首次创建 / republish 重新发布（存量缺失按 create 处理） |
| `target_version` | int | 否 | 本次解压产物的目标版本号（首次创建为 1，重新发布为 version+1） |
| `retry_count` | int | 否 | 已重试次数（超过上限后任务删除，主页置 failed） |
| `error` | string | 否 | 最近一次执行失败原因 |
| `created_at` | string | 否 | 创建时间 |
| `updated_at` | string | 否 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `task_id_unique` | task_id ASC | ✓ |
| `status_created_idx` | status ASC, created_at ASC | - |
| `homepage_id_idx` | homepage_id ASC | - |

### 示例文档

```json
{
  "task_id": "hputask_1701234567890abcd",
  "homepage_id": "homepage_1701234567890abcd",
  "uid": "u_1234567890",
  "source_upload_file_id": "upload_1701234567890abcd",
  "source_object_key": "homepage/u_1234567890/1701234567890abcd.zip",
  "status": "pending",
  "task_type": "republish",
  "target_version": 2,
  "retry_count": 0,
  "error": "",
  "created_at": "2026-10-24T10:00:00+08:00",
  "updated_at": "2026-10-24T10:00:00+08:00"
}
```

---

## 32. career_event_comments — 生涯事件评论

**用途**：保存顶层评论、其下单层回复与点赞计数。评论只有两层，回复别人的回复仍归入同一顶层评论，通过 `reply_to_uid` 记录被回复人；删除为物理删除，不保留占位。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `comment_id` | string | 是 | 评论唯一 ID |
| `event_id` | string | 是 | 所属生涯事件 ID |
| `parent_comment_id` | string | 是 | 顶层评论为空字符串；回复为所属顶层评论 ID |
| `root_comment_id` | string | 是 | 所属顶层评论 ID；顶层评论等于自身 ID |
| `reply_to_uid` | string | 是 | 被回复用户 uid；顶层评论与直接回复顶层评论为空字符串 |
| `uid` | string | 是 | 评论作者 uid |
| `content` | string | 是 | trim 后评论正文 |
| `like_count` | int | 是 | 评论累计点赞次数 |
| `created_at` | string | 是 | 创建时间 |

### 索引

| 索引名 | 字段 | unique | TTL |
|--------|------|--------|-----|
| `comment_id_unique` | comment_id ASC | ✓ | - |
| `event_parent_created_idx` | event_id ASC, parent_comment_id ASC, created_at ASC | - | - |
| `event_root_created_idx` | event_id ASC, root_comment_id ASC, created_at ASC | - | - |

### 示例文档

```json
{
  "comment_id": "comment_20261118103000_a1b2c3",
  "event_id": "event_20261118100000_d4e5f6",
  "parent_comment_id": "",
  "root_comment_id": "comment_20261118103000_a1b2c3",
  "reply_to_uid": "",
  "uid": "u_1234567890",
  "content": "这段经历很有意义。",
  "like_count": 0,
  "created_at": "2026-11-18 10:30:00"
}
```

---

## 33. user_daily_limits — 用户每日互动额度

**用途**：每个用户每个上海自然日一条，分别记录评论和点赞已预留额度。评论上限 30 条、点赞上限 30 次，互不占额度；`expire_at` 为当日结束后 24 小时，由 TTL 自动清理。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 用户 uid |
| `date` | string | 是 | Asia/Shanghai 自然日，YYYY-MM-DD |
| `comment_count` | int | 是 | 当日已预留评论额度，上限 30 |
| `like_count` | int | 是 | 当日已预留点赞额度，上限 30 |
| `created_at` | string | 是 | 创建时间 |
| `updated_at` | string | 是 | 最近额度变化时间 |
| `expire_at` | date | 是 | 当日结束后 24 小时的 BSON UTC datetime，TTL 过期点 |

### 索引

| 索引名 | 字段 | unique | TTL |
|--------|------|--------|-----|
| `uid_date_unique` | uid ASC, date ASC | ✓ | - |
| `expire_at_ttl` | expire_at ASC | - | expireAfterSeconds=0 |

### 示例文档

```json
{
  "uid": "u_1234567890",
  "date": "2026-11-18",
  "comment_count": 3,
  "like_count": 8,
  "created_at": "2026-11-18 09:00:00",
  "updated_at": "2026-11-18 10:30:00",
  "expire_at": { "$date": "2026-11-19T16:00:00Z" }
}
```

---

## 34. user_follow — 用户单向关注表

**用途**：记录「我关注的人」。单向关注仅用于选人便捷，不产生通知、不涉及对方隐私；虚拟用户也可被关注。同一用户对同一目标仅一条记录，重复关注只更新分组与备注。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 关注发起人 uid |
| `target_uid` | string | 是 | 被关注用户 uid（可为虚拟用户） |
| `group_id` | string | 是 | 所属分组 ID，默认 `default` |
| `remark` | string | 否 | 备注（最长 20 字，可为空） |
| `created_at` | string | 是 | 关注时间 |
| `updated_at` | string | 是 | 最近更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `uid_target_unique` | uid ASC, target_uid ASC | ✓ |
| `uid_group_idx` | uid ASC, group_id ASC | - |
| `target_uid_idx` | target_uid ASC | - |

### 示例文档

```json
{
  "uid": "100000000000000000",
  "target_uid": "100000000000000001",
  "group_id": "default",
  "remark": "老同学",
  "created_at": "2026-12-04 10:00:00",
  "updated_at": "2026-12-04 10:00:00"
}
```

---

## 35. user_follow_group — 用户好友分组表

**用途**：每个用户维护自己的好友分组（上限 20 个）。默认分组 `group_id=default` 可改名但不可删除；删除普通分组时，组内成员自动移入默认分组。

### 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `uid` | string | 是 | 分组归属用户 uid |
| `group_id` | string | 是 | 分组唯一 ID（默认分组固定为 `default`） |
| `name` | string | 是 | 分组名称（1-12 字） |
| `sort` | int | 否 | 排序值，越小越靠前 |
| `is_default` | bool | 是 | 是否默认分组 |
| `created_at` | string | 是 | 创建时间 |
| `updated_at` | string | 是 | 更新时间 |

### 索引

| 索引名 | 字段 | unique |
|--------|------|--------|
| `uid_group_id_unique` | uid ASC, group_id ASC | ✓ |
| `uid_name_unique` | uid ASC, name ASC | ✓ |

### 示例文档

```json
{
  "uid": "100000000000000000",
  "group_id": "default",
  "name": "默认分组",
  "sort": 0,
  "is_default": true,
  "created_at": "2026-12-04 10:00:00",
  "updated_at": "2026-12-04 10:00:00"
}
```

---

## 待迁移集合（后续追加）

以下集合在 `项目模块说明.md` 中已登记，但对应业务模块尚未迁移，暂不在 `init_mongodb.py` 中创建：

| 集合名 | 所属模块 | 说明 |
|--------|---------|------|
| `ai_tts_usage` | ai | AI TTS 用量 |

> homepage 模块迁移时集合调整说明（2026-10-24 二版定稿）：
> - `homepage_reports` 不单独建集合，举报并入 `homepages.report` + `is_report`（对齐 engrave 规范）；
> - `homepage_audit_logs` 不单独建集合，审核留痕并入 `homepages.audit_logs`；
> - `homepage_unpack_tasks` 新建：ZIP 走通用上传，解压由 worker 定时轮询任务表异步执行（初版方案 OSS 函数计算自动解压因固定目录限制废弃），成功即删，失败重试超限后主页置 failed；
> - `homepage_agreements` 不建集合、协议确认字段不落库（协议文案由后端接口下发，前端上传前强制确认）；
> - `homepage_pay_orders` 本期不建（充值体系未做，空间默认 3 个免费、审核免费不限次）；
> - `homepage_ai_pending` 不建（AI 审核砍除，改为纯人工审核）。
