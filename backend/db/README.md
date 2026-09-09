# MongoDB 数据库字段设计说明

## 文档目的

`backend/db/` 用于维护后端 MongoDB 集合设计、字段说明和初始化脚本。

当前目录包含：

- `README.md`：数据库集合和字段说明
- `init_mongodb.py`：应用启动时创建集合和索引的初始化脚本

## 初始化规则

应用启动时会执行 `init_mongodb_collections()`。

初始化脚本会做两件事：

1. 如果集合不存在，则创建集合
2. 为集合创建常用查询索引和唯一索引

当前不强制 MongoDB schema validation，原因是项目仍处于快速迭代阶段，字段可能继续调整。字段规范以本文档为准，后续稳定后再考虑增加 MongoDB validator。

## 集合总览

当前后端代码中已经使用或预期使用的集合包括：

- `user_auth`
- `user_profile`
- `tmp_user_profile`
- `refresh_tokens`
- `user_storage_quota`
- `upload_files`
- `messages`
- `storage_quota_packages`
- `storage_quota_pay_orders`
- `storage_quota_pay_logs`
- `org_profile`
- `career_timeline`
- `career_events`
- `share_career`
- `family_uid_collation_layer`
- `family_layer`
- `org_uid_collation_layer`
- `family_layer`
- `org_layer`
- `org_favorite`
- `storage_quota_redeem_codes`
- `engraving_reports`
- `engrave`

## 1. user_auth

用户认证集合，保存第三方登录、手机号等认证身份信息。

核心字段：

- `uid`：用户 uid，唯一索引
- `wx_openid`：微信小程序 openid
- `dy_openid`：抖音小程序 openid
- `phone`：手机号
- `created_at`：创建时间
- `updated_at`：更新时间
- `last_login_at`：最近登录时间

索引：

- `uid` 唯一索引
- `wx_openid` 稀疏索引
- `dy_openid` 稀疏索引
- `phone` 稀疏索引

## 2. user_profile

正式用户资料集合。

核心字段：

- `uid`：用户 uid，唯一索引
- `nickname`：昵称
- `phone`：手机号
- `avatar`：头像 OSS URL
- `bio`：简介
- `label`：标签数组
- `birthday`：生日
- `deathday`：逝世日期
- `manage_uids`：可管理该用户资料的 uid 列表
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `uid` 唯一索引
- `phone` 稀疏索引
- `manage_uids` 普通索引

## 3. tmp_user_profile

临时用户资料集合，用于虚拟成员、待替换成员等场景。

核心字段：

- `uid`：临时用户 uid，唯一索引
- `nickname`：昵称
- `avatar`：头像 OSS URL
- `bio`：简介
- `label`：标签数组
- `birthday`：生日
- `deathday`：逝世日期
- `manage_uids`：管理者 uid 列表
- `replace_invite_secret`：替换邀请密钥
- `replace_invite_expire_at`：替换邀请过期时间
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `uid` 唯一索引
- `manage_uids` 普通索引
- `replace_invite_secret` 稀疏索引

## 4. refresh_tokens

刷新 token 集合，用于 accessToken 过期后的刷新登录态。

核心字段：

- `uid`：用户 uid，唯一索引
- `refresh_token`：原始 refresh_token，兼容旧数据
- `refresh_token_hash`：refresh_token hash，唯一稀疏索引
- `created_at`：创建时间
- `expires_at`：refresh token 过期时间，必须写入 MongoDB BSON Date 类型，Python 侧使用 `datetime.datetime`

索引：

- `uid` 唯一索引
- `refresh_token_hash` 唯一稀疏索引
- `expires_at` TTL 索引，`expireAfterSeconds=0`，到期后由 MongoDB 自动物理删除

## 5. user_storage_quota

用户存储配额集合。

示例：

```json
{
  "reserved_bytes": 0,
  "storage_limit_bytes": 545259520,
  "total_gift_quota_bytes": 524288000,
  "total_paid_quota_bytes": 0,
  "uid": "117841642454481374",
  "used_bytes": 1427635
}
```

字段说明：

- `uid`：用户 uid，唯一索引
- `storage_limit_bytes`：总可用存储上限
- `used_bytes`：已正式使用空间
- `reserved_bytes`：已申请上传签名但未确认完成的预占空间
- `total_gift_quota_bytes`：赠送配额
- `total_paid_quota_bytes`：购买配额
- `updated_at`：更新时间

配额校验规则：

```text
used_bytes + reserved_bytes + 本次上传文件大小 <= storage_limit_bytes
```

索引：

- `uid` 唯一索引

## 6. upload_files

上传文件生命周期集合，记录所有 OSS 上传文件状态。

示例：

```json
{
  "upload_file_id": "file_20260716094844_dc8fc5",
  "uid": "117841642454481374",
  "of_uid": "117841642454481374",
  "target_type": "user_profile",
  "biz_type": "career_event_media",
  "file_name": "tmp_2b2dd753d0bcef5f24e0a8b6e9a9296e.jpg",
  "file_ext": "jpg",
  "content_type": "image/jpeg",
  "file_size": 424574,
  "object_key": "117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg",
  "url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg",
  "status": "active",
  "usage_status": "active",
  "audit_status": "active",
  "audit_source": "wechat",
  "audit_task_id": "6a58387e-370fb9f3-7ef8cc35",
  "audit_result_suggest": "pass",
  "created_at": "2026-07-16 09:48:44",
  "updated_at": "2026-07-16 09:49:10"
}
```

字段说明：

- `upload_file_id`：上传记录 id，唯一索引
- `uid`：发起上传的用户 uid
- `of_uid`：文件归属对象 id，可以是用户 uid、临时 uid 或组织 id
- `target_type`：归属对象类型，例如 `user_profile`、`tmp_user_profile`、`org_profile`
- `biz_type`：业务类型，例如 `avatar`、`career_media`、`time_capsule`、`engraving`
- `file_name`：前端临时文件名
- `file_ext`：文件扩展名
- `content_type`：文件 MIME 类型
- `file_size`：文件大小
- `object_key`：OSS 对象 key，唯一索引
- `url`：OSS 访问地址
- `status`：主状态，常见值 `pending`、`active`、`invalid`、`deleted`
- `usage_status`：使用状态，常见值 `pending`、`active`、`invalid`、`deleted`
- `audit_status`：审核状态，常见值 `pending`、`active`、`invalid`
- `audit_source`：审核来源，例如 `wechat`、`aliyun`
- `audit_task_id`：审核任务 id
- `audit_data_id`：阿里云审核 data id
- `audit_request_id`：审核平台请求 id
- `audit_result_suggest`：审核建议，例如 `pass`、`risky`
- `audit_result_risk_level`：审核风险等级
- `audit_result_audio`：视频音频审核结果
- `audit_result_frame`：视频画面审核结果
- `audit_result_ext`：审核扩展结果
- `audit_submit_failed`：审核提交是否失败
- `audit_submit_failed_reason`：审核提交失败原因
- `created_at`：创建时间
- `updated_at`：更新时间
- `invalid_at`：审核不通过或系统失效时间
- `deleted_at`：用户主动删除时间
- `object_deleted_at`：OSS 对象删除时间
- `delete_expire_at`：到期物理删除整条记录的时间，必须写入 MongoDB BSON Date 类型，Python 侧使用 `datetime.datetime`

索引：

- `upload_file_id` 唯一索引
- `object_key` 唯一索引
- `uid + created_at` 组合索引
- `uid + status` 组合索引
- `of_uid + biz_type` 组合索引
- `audit_task_id` 稀疏索引
- `audit_data_id` 稀疏索引
- `delete_expire_at` TTL 索引，`expireAfterSeconds=0`，到期后由 MongoDB 自动物理删除整条上传记录

TTL 注意事项：

- TTL 字段必须是 BSON Date 类型，字符串时间和普通数字时间戳不会触发 TTL 自动删除
- TTL 删除由 MongoDB 后台线程执行，不保证到期瞬间立即删除，通常会有分钟级延迟
- 初始化脚本会把旧的 `delete_expire_at`、`expires_at` 普通索引替换为 TTL 索引

## 7. messages

消息集合，用于系统消息、审核不通过通知、审批消息等。

核心字段：

- `message_id`：消息 id，唯一索引
- `sender_uid`：发送者 uid，系统消息为 `system`
- `recv_uids`：接收者 uid 数组
- `read_uids`：已读用户 uid 数组
- `approval_groups`：审批组
- `biz_key`：业务唯一 key
- `message_type`：消息类型
- `message_status`：消息状态
- `executed_status`：是否已执行
- `executed_at`：执行时间
- `carete_at`：创建时间，兼容当前代码字段
- `created_at`：创建时间，后续推荐字段

索引：

- `message_id` 唯一索引
- `recv_uids + message_status` 组合索引
- `biz_key + executed_status` 组合索引（组织邀请、加入申请、添加关系、删除关系等审批幂等检查）
- `carete_at` 普通索引
- `created_at` 普通索引

## 8. storage_quota_packages

存储配额套餐集合。

核心字段：

- `package_id`：套餐 id，唯一索引
- `package_name`：套餐名称
- `display_size`：展示大小
- `quota_bytes`：配额字节数
- `price_fen`：价格，单位分
- `status`：套餐状态
- `sort_order`：排序值
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `package_id` 唯一索引
- `status + sort_order` 组合索引

## 9. storage_quota_pay_orders

存储配额支付订单集合。

核心字段：

- `order_no`：订单号，唯一索引
- `uid`：下单用户 uid
- `package_id`：套餐 id
- `package_name`：套餐名称
- `amount_fen`：订单金额，单位分
- `quota_bytes`：购买配额字节数
- `client_platform`：客户端平台
- `pay_channel`：支付渠道
- `pay_action`：支付动作
- `status`：订单状态
- `transaction_id`：第三方交易 id
- `quota_granted`：配额是否已发放
- `pay_error_message`：支付错误信息
- `notify_raw`：支付回调原始数据
- `created_at`：创建时间
- `updated_at`：更新时间
- `pay_success_at`：支付成功时间

索引：

- `order_no` 唯一索引
- `uid + created_at` 组合索引
- `uid + status` 组合索引
- `transaction_id` 稀疏索引

## 10. storage_quota_pay_logs

存储配额支付日志集合。

核心字段：

- `order_no`：订单号
- `action`：日志动作
- `operator`：操作者
- `data`：日志数据
- `created_at`：创建时间

索引：

- `order_no + created_at` 组合索引

## 10.1 storage_quota_redeem_codes

存储配额兑换码集合。

核心字段：

- `redeem_code_id`：兑换码记录 ID
- `code`：兑换码（大写字母+数字，唯一索引）
- `quota_bytes`：兑换码对应的配额字节数
- `status`：状态（`active` / `redeemed` / `expired`）
- `reward_prompt`：兑换成功后前端显示的提示语
- `created_by`：创建人（谁生成的此兑换码）
- `note`：备注（为什么生成此兑换码）
- `stop_redeem_at`：过期时间（datetime）
- `stop_redeem_at_text`：过期时间文本
- `redeemed_at`：兑换时间
- `redeemed_uid`：兑换用户 uid
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `code` 唯一索引
- `status` 索引
- `stop_redeem_at` 索引

## 11. org_profile

组织资料集合。

核心字段：

- `org_id`：组织 id，唯一索引
- `org_name`：组织名称
- `avatar`：组织头像 OSS URL
- `introduction`：组织介绍
- `label`：组织标签
- `establishday`：成立日期
- `manage_uids`：组织管理员 uid 数组
- `tag_options`：组织标签选项
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `org_id` 唯一索引
- `manage_uids` 普通索引
- `created_uid + status + created_at` 复合索引（我的组织列表，按创建时间倒序）
- `org_name + status` 复合索引（创建组织时检查活跃组织重名）
- `status + created_at` 复合索引（组织搜索结果、组织广场按创建时间倒序）

## 12. career_timeline

用户生涯时间线集合。

核心字段：

- `uid`：用户 uid，唯一索引
- `events`：时间线事件数组
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `uid` 唯一索引

## 13. family_uid_collation_layer

用户族谱索引集合，每个用户（含临时用户）一条文档，记录该用户参与了哪些家庭层。

核心字段：

- `uid`：用户 uid，唯一索引
- `parent_layer_ids`：该用户作为子女的家庭层 id 数组（父家庭，通常最多 1 个）
- `child_layer_ids`：该用户作为父母的家庭层 id 数组（子家庭，可多个，支持再婚/多段关系）
- `privacy_setting`：族谱隐私设置对象
  - `show_career`：是否在族谱中显示生涯（默认 `true`）
  - `visible_level`：血缘关系可见级别（`0` 只直系 / `1` 亲兄弟 / `2` 叔婶 / `3` 堂表兄弟 / `4` 子侄 / `99` 所有人，默认 `99`）
  - `share_id`：指定可见的生涯分享 id（`default_career=false` 时生效）
  - `share_title`：从 `share_career` 获取的分享标题，由后端自动填充
  - `default_career`：是否使用默认全部生涯（`true` 时忽略 `share_id`，默认 `true`）

索引：

- `uid` 唯一索引

初始化规则：

- 用户首次被加入族谱时（创建用户或添加临时成员），后端调用 `init_family_uid_collation_layer(uid)` 自动创建空文档
- `parent_layer_ids` 和 `child_layer_ids` 初始为空数组
- `privacy_setting` 初始为 `{show_career: true, visible_level: 99, share_id: "", share_title: "", default_career: true}`

## 13.1 family_layer

家庭层集合，每个家庭一条文档，记录这个家庭的父母和子女。

示例：

```json
{
  "layer_id": "layer_20260719140000_abc123",
  "parent_uids_list": ["117843846167236190", "117844434528034871"],
  "child_uids_list": ["117845000000000001", "117845000000000002"]
}
```

字段说明：

- `layer_id`：家庭层 id，唯一索引，格式 `layer_` + 时间戳 + 随机 hex
- `parent_uids_list`：父母 uid 数组，固定 2 槽位
  - `[0]`：父亲/丈夫 uid，空位为 `""`
  - `[1]`：母亲/妻子 uid，空位为 `""`
- `child_uids_list`：子女 uid 数组

索引：

- `layer_id` 唯一索引

旧字段兼容：

- `man_uid` / `woman_uid` 已迁移到 `parent_uids_list`
- `child_uids` / `child` 已迁移到 `child_uids_list`
- 后端 `normalize_family_layer_members()` 兼容读取旧字段，写入时通过 `$unset` 清理

家庭层生命周期：

- 添加成员：`add_user_to_family_layer()` 按 relationship 写入对应槽位
- 删除成员：`remove_user_from_family_layer()` 清空对应槽位或从数组移除
- 家庭层只剩一人时：自动删除整个家庭层并清理双方索引

## 14. org_uid_collation_layer

组织与用户关系辅助集合。

核心字段：

- `uid`：用户 uid
- `org_id`：组织 id
- `parent_layer_ids`：该成员作为下级所在的父级层 id 数组
- `child_layer_ids`：该成员作为上级所在的子级层 id 数组
- `tag`：组织成员标签
- `privacy_setting`：组织成员隐私设置
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `uid` 普通索引
- `org_id` 普通索引
- `org_id + uid` 复合唯一索引（组织成员关系唯一键，成员详情/更新/删除/权限判断高频命中）

主要查询场景：

- `get_my_org_list`：按 `uid` 查当前用户加入了哪些组织
- `get_org_user_relation_document` / `edit_org_member_tag` / `edit_org_member_privacy_setting`：按 `org_id + uid` 精确查询或更新组织成员关系文档
- `get_org_tree_branch` / `refresh_org_member_count` / `delete_org`：按 `org_id` 扫描当前组织全部成员关系

## 14.1 org_layer

组织层集合，每个组织层一条文档，记录一组上级与下级关系。

核心字段：

- `layer_id`：组织层 id
- `org_id`：组织 id
- `parent_uids_list`：上级 uid 数组
- `child_uids_list`：下级 uid 数组
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `org_id + layer_id` 复合唯一索引（组织层详情、编辑、删除、批量加载高频命中）

主要查询场景：

- `get_org_relation_layer_map`：按 `org_id` 或 `org_id + layer_id in []` 批量加载组织层
- `edit_org_relation_layer` / `delete_org_relation_layer` / `send_delete_org_relation_member`：按 `org_id + layer_id` 精确读取组织层
- `delete_org`：按 `org_id` 删除整个组织的所有层

## 14.2 org_favorite

组织收藏集合，记录用户收藏了哪些组织。

核心字段：

- `favorite_id`：收藏记录 id
- `org_id`：组织 id
- `uid`：收藏用户 uid
- `created_at`：收藏时间

索引：

- `favorite_id` 唯一索引
- `org_id + uid` 复合唯一索引（收藏状态判断、取消收藏、防重复收藏）
- `uid + created_at` 复合索引（收藏组织列表按时间倒序）

主要查询场景：

- `get_my_favorite_org_list`：按 `uid` 查询并按 `created_at` 倒序返回
- `get_org_detail` / `toggle_org_favorite`：按 `org_id + uid` 判断当前用户是否已收藏
- `refresh_org_favorite_count` / `delete_org`：按 `org_id` 统计或删除组织收藏

## 15. engrave

无限画布业务集合。

核心字段：

- `upload_file_id`：关联上传文件 id
- `related_person`：关联人物 uid
- `content`：刻碑内容
- `status`：状态
- `created_at`：创建时间
- `updated_at`：更新时间

索引：

- `upload_file_id` 普通索引
- `related_person` 普通索引

## 生涯模块集合

### career_timeline

生涯时间轴集合，记录每个用户或组织的生涯事件列表和隐私配置。

示例：

```json
{
  "uid": "117788298679078280",
  "of_type": "user",
  "of_id": "117788298679078280",
  "event_list": [
    {
      "event_id": "event_20260522153745_3d80f7",
      "date": "2024-06-15",
      "privacy_setting": "all",
    }
  ]
}
```

字段说明：

- `uid`：用户 uid，用户时间轴以 uid 为 key，稀疏唯一索引
- `of_type`：归属类型，`user` 或 `organization`
- `of_id`：归属对象 id（用户为 uid，组织为 org_id）
- `event_list`：事件关联列表数组
  - `event_id`：关联的生涯事件 id
  - `date`：事件日期（用于排序和筛选）
  - `privacy_setting`：隐私设置（`all` / `private` / `selected`）
  - `designated_uid`：指定可见用户 uid 列表（`privacy_setting=selected` 时使用）

索引：

- `uid` 稀疏唯一索引（用户时间轴）
- `of_type` + `of_id` 复合索引（组织时间轴查询）

### career_events

生涯事件集合，记录每个事件的完整信息。

示例：

```json
{
  "event_id": "event_20260522153745_3d80f7",
  "uid": "117788298679078280",
  "of_uid": "117788298679078280",
  "of_type": "user",
  "of_id": "117788298679078280",
  "title": "大学毕业",
  "content": "四年时光匆匆而过，感谢一路相伴的老师和同学。",
  "start_date": "2024-06-15",
  "end_date": "",
  "is_Stage": false,
  "is_phase_event": false,
  "event_tag": "achievement",
  "share_uids": ["117788298679078280"],
  "invite_uids": [],
  "media_list": [
    {
      "upload_file_id": "file_xxx",
      "url": "https://xxx.oss-cn-beijing.aliyuncs.com/xxx.jpg",
      "content_type": "image/jpeg"
    }
  ],
  "location": {
    "name": "清华大学",
    "address": "北京市海淀区",
    "latitude": 40.0015,
    "longitude": 116.3268
  },
  "privacy_setting": "all",
  "designated_uid": [],
  "created_at": "2026-05-22T15:37:45"
}
```

字段说明：

- `event_id`：事件 id，唯一索引
- `uid`：创建者 uid
- `of_uid`：事件归属用户 uid
- `of_type`：归属类型（`user` / `organization`）
- `of_id`：归属对象 id
- `title`：事件标题（必填，≤30字）
- `content`：事件正文（≤300字）
- `start_date`：事件开始日期（必填，YYYY-MM-DD）
- `end_date`：事件结束日期（阶段事件时必填）
- `is_Stage`：是否为阶段事件
- `is_phase_event`：是否为阶段事件（兼容字段）
- `event_tag`：事件类型标签（见 `event-tag-mapping.md`）
- `share_uids`：共同经历人 uid 列表
- `invite_uids`：已邀请参与人 uid 列表
- `media_list`：媒体列表
  - `upload_file_id`：上传文件 id
  - `url`：OSS 公网访问地址
  - `content_type`：MIME 类型
- `location`：事件地点
  - `name`：地点名称
  - `address`：详细地址
  - `latitude`：纬度
  - `longitude`：经度
- `privacy_setting`：隐私设置（`all` / `private` / `selected`）
- `designated_uid`：指定可见用户 uid 列表（`privacy_setting=selected` 时使用）
- `created_at`：创建时间

索引：

- `event_id` 唯一索引
- `of_type + of_id` 复合索引（删除组织时批量查询/删除组织事件）

### share_career

生涯分享集合，记录用户创建的分享。

示例：

```json
{
  "share_id": "share_17815203208669539",
  "uid": "117788298679078280",
  "title": "我的大学生涯",
  "event_ids": [
    "event_20260522153745_3d80f7",
    "event_20260522153917_c20c1d"
  ],
  "hide_age": false,
  "time_range": {
    "start_time": "2020-09-01",
    "end_time": "2024-06-30"
  },
  "created_at": 1781520320,
  "updated_at": 1781520320
}
```

字段说明：

- `share_id`：分享 id，唯一索引
- `uid`：分享创建者 uid
- `title`：分享标题
- `event_ids`：分享包含的事件 id 列表
- `hide_age`：是否隐藏年龄（默认 false）
- `time_range`：限定时间轴范围
  - `start_time`：起始日期（YYYY-MM-DD）
  - `end_time`：结束日期（YYYY-MM-DD）
- `created_at`：创建时间（Unix 时间戳）
- `updated_at`：更新时间（Unix 时间戳）

索引：

- `share_id` 唯一索引
- `uid` + `created_at` 复合降序索引（用户分享列表查询）

## organization 模块补充说明

`pages/discover/organization/` 和 `pages/discover/organization/tree/` 当前主要调用这些组织相关接口：

- `/create_org`
- `/get_my_org_list`
- `/get_my_favorite_org_list`
- `/search_org_list`
- `/get_org_detail`
- `/edit_org_info`
- `/toggle_org_favorite`
- `/delete_org`
- `/get_org_tree`
- `/get_org_tree_branch`
- `/create_org_relation_layer`
- `/get_org_relation_layers`
- `/edit_org_relation_layer`
- `/delete_org_relation_layer`
- `/add_org_relation_member`
- `/send_delete_org_relation_member`
- `/edit_org_member_tag`
- `/get_org_member_privacy_setting`
- `/edit_org_member_privacy_setting`

这些接口高频命中的集合主要有：

- `org_profile`
- `org_uid_collation_layer`
- `org_layer`
- `org_favorite`
- `messages`
- `career_timeline`
- `career_events`

其中为了支撑组织审批类接口的幂等检查，`messages` 需要额外依赖：

- `biz_key + executed_status` 复合索引（检查是否已有未执行的邀请、加入申请、添加关系、删除关系审批消息）

## 维护规则

后续新增集合或字段时，必须同步维护：

1. `backend/db/README.md` 字段说明
2. `backend/db/init_mongodb.py` 集合初始化和索引配置
3. 对应模块下的接口文档

## 注意事项

- 唯一索引要求线上已有数据不能重复，否则索引创建会失败
- 稀疏索引用于允许字段不存在的历史数据
- `messages` 当前存在 `carete_at` 拼写，初始化脚本同时保留 `carete_at` 和 `created_at` 索引，后续建议统一迁移到 `created_at`
- `upload_files.delete_expire_at` 用于审核不通过或软删除后的到期物理清理
