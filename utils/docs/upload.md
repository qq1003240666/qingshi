# OSS 上传文件全流程说明

## 文档目的

本文档用于说明项目中“用户上传文件到阿里云 OSS”的完整业务流程。

该流程涉及前端、后端、MongoDB、OSS、内容审核、消息通知和用户存储配额，属于项目级通用能力。后续所有涉及用户上传图片、视频、文件的功能，都应优先复用这套流程，不应在页面或业务模块里重复实现上传逻辑。

## 涉及文件

当前上传链路主要涉及：

- `utils/upload.js`：前端统一上传方法
- `utils/request.js`：前端统一请求方法
- `backend/modules/common/router.py`：后端上传相关路由
- `backend/modules/common/service.py`：后端 OSS、配额、审核、删除相关业务逻辑
- `backend/utils/mongodb_utils.py`：后端 MongoDB 统一操作方法

## 核心目标

这套上传流程要解决的问题包括：

1. 用户文件统一上传到 OSS
2. 上传前校验用户剩余存储配额
3. 上传前预写入上传记录
4. 上传过程中预占用户配额
5. OSS 上传完成后确认文件状态
6. 确认后把预占配额转成已使用配额
7. 根据文件大小和类型执行内容审核
8. 审核不通过时自动删除文件、释放配额、发送消息
9. 用户主动删除文件时同步删除 OSS 文件并释放配额

## 数据集合设计

## 1. `user_storage_quota`

`user_storage_quota` 用于记录每个用户的存储配额。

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

- `uid`：用户 uid，主键语义
- `storage_limit_bytes`：用户总存储上限
- `used_bytes`：已经正式占用的存储空间
- `reserved_bytes`：已经申请上传签名但还未确认完成的预占空间
- `total_gift_quota_bytes`：系统赠送配额
- `total_paid_quota_bytes`：用户购买配额

配额判断规则：

```text
used_bytes + reserved_bytes + 本次上传文件大小 <= storage_limit_bytes
```

只要超过上限，就不允许继续申请 OSS 上传签名。

## 2. `upload_files`

`upload_files` 用于记录每一次上传文件的生命周期。

示例：

```json
{
  "audit_result_suggest": "pass",
  "audit_source": "wechat",
  "audit_status": "active",
  "audit_task_id": "6a58387e-370fb9f3-7ef8cc35",
  "biz_type": "career_event_media",
  "content_type": "image/jpeg",
  "created_at": "2026-07-16 09:48:44",
  "file_ext": "jpg",
  "file_name": "tmp_2b2dd753d0bcef5f24e0a8b6e9a9296e.jpg",
  "file_size": 424574,
  "object_key": "117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg",
  "of_uid": "117841642454481374",
  "status": "active",
  "target_type": "user_profile",
  "uid": "117841642454481374",
  "upload_file_id": "file_20260716094844_dc8fc5",
  "url": "https://qingshichangcun.oss-cn-beijing.aliyuncs.com/117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg",
  "usage_status": "active"
}
```

字段说明：

- `upload_file_id`：上传文件记录 id
- `uid`：发起上传的用户 uid
- `of_uid`：文件归属对象 id，可以是用户 uid，也可以在组织场景中承载组织 id
- `target_type`：归属对象类型，例如 `user_profile`、`tmp_user_profile`、`org_profile`
- `biz_type`：业务类型，表示文件属于哪个功能
- `file_name`：前端临时文件名
- `file_size`：文件大小
- `file_ext`：文件后缀
- `content_type`：文件 MIME 类型
- `object_key`：OSS 对象 key
- `url`：OSS 公网访问地址
- `status`：上传主状态
- `usage_status`：使用状态
- `audit_status`：审核状态
- `audit_source`：审核来源，例如 `wechat`、`aliyun`
- `audit_task_id`：审核任务 id
- `audit_result_suggest`：审核建议，例如 `pass`、`risky`

## OSS 对象路径规范

OSS 对象路径统一使用：

```text
/{发起上传的 uid}/{文件归属 id}/{biz_type}/{上传时间}_{随机字符}.{文件后缀}
```

示例：

```text
117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg
```

字段说明：

- 第一层：发起上传请求的用户 uid
- 第二层：文件归属对象 id，即 `of_uid`
- 第三层：业务类型 `biz_type`
- 文件名：上传时间 + 随机字符 + 文件后缀

这样设计的好处是：

1. 能区分谁发起上传
2. 能区分文件属于谁
3. 能按业务类型归档
4. 后续清理某个用户、组织、业务目录更方便

## 业务类型 `biz_type`

`biz_type` 用于说明文件属于哪个业务功能。

示例：

- `avatar`：用户头像或组织头像
- `tmp_avatar`：临时用户头像
- `career_media`：生涯事件媒体
- `time_capsule`：时光胶囊
- `engraving`：无限画布相关文件
- `attachment`：普通附件

后端会根据配置判断某个 `biz_type` 是否允许上传。

## 上传完整流程

## 第 1 步：前端选择本地文件

用户在前端选择图片、视频或文件后，前端会先得到临时文件信息。

临时文件信息包括：

- `filePath`：本地临时路径
- `fileName`：文件名
- `fileSize`：文件大小
- `contentType`：文件类型

在当前前端实现中，主要由 `utils/upload.js` 中的 `normalizeLocalFiles()` 负责整理这些信息。

## 第 2 步：前端请求 OSS 上传签名

前端把文件基础信息发送给后端，请求 OSS 上传签名。

当前请求接口：

```text
POST /get_oss_upload_signature
```

请求体核心字段：

```json
{
  "biz_type": "career_media",
  "of_uid": "117841642454481374",
  "target_type": "user_profile",
  "file_name": "tmp_xxx.jpg",
  "file_size": 424574,
  "content_type": "image/jpeg"
}
```

字段说明：

- `biz_type`：业务类型
- `of_uid`：文件归属对象 id
- `target_type`：归属对象类型
- `file_name`：前端临时文件名
- `file_size`：文件大小
- `content_type`：文件类型

## 第 3 步：后端校验用户身份

后端从请求 header 中读取 `Authorization: Bearer accessToken`。

然后通过 token 解析当前发起请求的用户 uid。

注意：

- 发起上传的用户 uid 必须来自 token
- 不允许信任前端 body 中传入的当前用户 uid
- body 中的 `of_uid` 只是文件归属对象，不代表当前请求发起人

## 第 4 步：后端校验上传参数

后端需要校验：

1. `biz_type` 是否允许上传
2. `of_uid` 是否存在
3. `target_type` 是否支持
4. 文件名和后缀是否合法
5. 文件大小是否大于 0
6. 文件大小是否超过单文件限制
7. 当前用户是否有权限上传到目标对象

如果任意校验失败，直接返回错误，不写入数据库，也不占用配额。

## 第 5 步：后端校验用户存储配额

后端查询或初始化当前用户的 `user_storage_quota`。

然后按下面公式判断是否允许上传：

```text
used_bytes + reserved_bytes + file_size <= storage_limit_bytes
```

如果配额不足，返回错误：

```text
上传后将超过当前用户存储上限
```

## 第 6 步：后端预写 upload_files

配额校验通过后，后端先生成：

- `upload_file_id`
- `object_key`
- `public_url`
- OSS 表单签名

然后在 `upload_files` 中插入一条待上传记录。

此时推荐状态为：

```json
{
  "upload_file_id": "file_xxx",
  "object_key": "117841642454481374/117841642454481374/career_media/20260716094844_03012c.jpg",
  "status": "pending",
  "usage_status": "pending",
  "audit_status": "pending",
  "url": ""
}
```

这表示：

- 后端已经允许该文件准备上传
- OSS 文件还没有确认上传完成
- 文件还不能算正式可用
- `object_key` 已经生成并写入数据库，后续确认上传、更新状态、删除 OSS 文件都通过它定位同一个 OSS 对象

注意：

- `object_key` 是上传流程中非常重要的唯一对象标识
- 签名阶段必须生成并保存 `object_key`
- 前端确认上传时必须把 `object_key` 原样传回后端
- 后端确认上传时必须校验前端传回的 `object_key` 和 `upload_files` 中保存的一致

## 第 7 步：后端预占 reserved_bytes

写入 `upload_files` 后，后端需要把文件大小加入当前用户的 `reserved_bytes`。

操作语义：

```text
reserved_bytes += file_size
```

这样可以避免多个上传请求并发时同时绕过配额限制。

## 第 8 步：后端返回 OSS 签名

后端返回给前端的数据应包括：

```json
{
  "provider": "oss",
  "bucket": "bucket-name",
  "host": "https://bucket.oss-cn-beijing.aliyuncs.com",
  "expire_at": 1760000000,
  "upload_file_id": "file_xxx",
  "object_key": "xxx/xxx/biz_type/xxx.jpg",
  "public_url": "https://xxx/xxx.jpg",
  "form_data": {}
}
```

前端后续上传和确认都必须使用这里返回的 `upload_file_id` 和 `object_key`。

## 第 9 步：前端直传 OSS

前端拿到签名后，使用 `uni.uploadFile()` 直接上传到 OSS。

上传过程中，前端应通过 `onProgressUpdate` 显示进度条。

当前前端实现中，这部分由 `uploadSingleFileToOss()` 负责。

## 第 10 步：前端确认 OSS 上传完成

每个文件上传到 OSS 成功后，前端都需要请求后端确认。

当前接口：

```text
POST /confirm_oss_upload
```

请求体：

```json
{
  "upload_file_id": "file_xxx",
  "object_key": "xxx/xxx/biz_type/xxx.jpg"
}
```

确认接口的目的：

1. 确认该上传记录存在
2. 确认上传发起人和当前 token 用户一致
3. 确认 `object_key` 和预写记录一致
4. 确认记录仍处于待上传状态
5. 把文件状态改为已上传
6. 把预占配额转成已使用配额
7. 根据业务类型更新目标文档
8. 触发内容审核

## 第 11 步：后端确认上传状态

确认成功后，`upload_files` 应更新为正式状态。

示例：

```json
{
  "status": "active",
  "usage_status": "active",
  "audit_status": "pending",
  "url": "https://xxx/xxx.jpg",
  "updated_at": "2026-07-18 10:00:00"
}
```

说明：

- `status = active` 表示 OSS 上传已经确认完成
- `usage_status` 表示业务使用状态
- `audit_status = pending` 表示内容审核还在等待结果

## 第 12 步：后端转移配额

确认上传后，后端需要把这部分空间从预占转为已使用。

操作语义：

```text
reserved_bytes -= file_size
used_bytes += file_size
```

这一步必须和上传状态更新保持一致，避免出现：

- 文件已上传但配额没扣
- 配额已扣但文件状态没更新
- reserved_bytes 长期残留

## 第 13 步：后端触发内容审核

确认上传后，如果文件是图片或视频，应触发内容审核。

当前审核策略：

```text
文件大小 <= 10MB：优先使用微信内容审核
文件大小 > 10MB：使用阿里云内容审核
微信审核不可用或提交失败：回退阿里云审核
```

实际阈值以后端配置 `WX_MEDIA_AUDIT_MAX_FILE_SIZE` 为准。

## 第 14 步：审核通过

审核通过后，后端更新 `upload_files` 审核字段。

推荐状态：

```json
{
  "audit_status": "active",
  "audit_result_suggest": "pass",
  "audit_source": "wechat"
}
```

说明：

- `audit_status = active` 表示审核通过
- `audit_result_suggest = pass` 表示审核建议通过
- `audit_source` 记录审核来源

## 第 15 步：审核不通过

审核不通过时，后端需要执行失效和清理逻辑。

推荐流程：

1. 删除 OSS 中的文件
2. 更新 `upload_files` 状态为失效
3. 给 `upload_files` 增加 `delete_expire_at`，用于到期物理删除整条上传记录
4. 释放用户已使用配额
5. 向 `messages` 集合写入一条审核不通过消息

注意：

- 审核不通过时，不清理业务引用
- 只处理 OSS 文件删除、上传记录失效、配额释放和消息通知
- `upload_files` 记录暂时保留，等 `delete_expire_at` 到期后由 MongoDB TTL 索引自动物理删除整条记录
- `delete_expire_at` 必须是 MongoDB BSON Date 类型，Python 侧写入 `datetime.datetime`，不能写字符串时间

配额释放语义：

```text
used_bytes -= file_size
```

推荐 `upload_files` 状态：

```json
{
  "status": "invalid",
  "usage_status": "invalid",
  "audit_status": "invalid",
  "audit_result_suggest": "risky",
  "invalid_at": "2026-07-18 10:00:00",
  "object_deleted_at": "2026-07-18 10:00:00",
  "delete_expire_at": "BSON Date / Python datetime，例如 2026-08-18T10:00:00Z"
}
```

## 用户主动删除文件流程

用户主动删除文件时，前端调用统一删除接口。

当前接口：

```text
POST /delete_oss_file
```

请求体可包含：

```json
{
  "upload_file_id": "file_xxx",
  "url": "https://xxx/xxx.jpg"
}
```

后端删除流程：

1. 校验当前用户身份
2. 查询对应上传记录
3. 校验当前用户是否有权限删除
4. 删除 OSS 文件
5. 软删除 `upload_files` 记录，保留 `deleted_at` 和 `delete_expire_at`
6. 清理业务引用
7. 释放用户已使用配额

配额释放语义：

```text
used_bytes -= file_size
```

## 删除策略说明

项目当前用户主动删除已经使用“软删除”策略，而不是直接删除 `upload_files` 记录。

推荐软删除字段：

```json
{
  "status": "deleted",
  "usage_status": "deleted",
  "deleted_at": "2026-07-18 10:00:00",
  "object_deleted_at": "2026-07-18 10:00:00",
  "delete_expire_at": "BSON Date / Python datetime，例如 2026-08-18T10:00:00Z"
}
```

这样做的好处：

1. 保留上传历史
2. 方便排查用户操作记录
3. 方便处理审核、消息、业务引用追踪
4. 后续可以定时物理清理过期删除记录

如果采用硬删除，必须确保：

- OSS 文件已经删除
- 业务引用已经清理
- 用户配额已经释放
- 不再需要该上传记录做审计或问题追踪

注意：用户主动删除接口不应硬删 `upload_files`，物理清理交给 MongoDB TTL 索引按 `delete_expire_at` 自动执行。

## 状态流转总览

## 1. 签名申请成功，等待上传

```json
{
  "status": "pending",
  "usage_status": "pending",
  "audit_status": "pending",
  "url": ""
}
```

配额变化：

```text
reserved_bytes += file_size
```

## 2. OSS 上传完成并确认

```json
{
  "status": "active",
  "usage_status": "active",
  "audit_status": "pending",
  "url": "OSS URL"
}
```

配额变化：

```text
reserved_bytes -= file_size
used_bytes += file_size
```

## 3. 审核通过

```json
{
  "status": "active",
  "usage_status": "active",
  "audit_status": "active",
  "audit_result_suggest": "pass"
}
```

配额不变。

## 4. 审核不通过

```json
{
  "status": "invalid",
  "usage_status": "invalid",
  "audit_status": "invalid",
  "audit_result_suggest": "risky",
  "invalid_at": "失效时间",
  "object_deleted_at": "OSS 删除时间",
  "delete_expire_at": "BSON Date / Python datetime 到期物理删除时间"
}
```

配额变化：

```text
used_bytes -= file_size
```

处理规则：

- 删除 OSS 文件
- 不清理业务引用
- 保留 `upload_files` 记录
- 到 `delete_expire_at` 后由 MongoDB TTL 索引自动物理删除整条 `upload_files` 数据

## 5. 用户主动删除

推荐状态：

```json
{
  "status": "deleted",
  "usage_status": "deleted",
  "deleted_at": "删除时间",
  "object_deleted_at": "OSS 删除时间",
  "delete_expire_at": "BSON Date / Python datetime 到期物理删除时间"
}
```

配额变化：

```text
used_bytes -= file_size
```

## 异常情况处理

## 1. 已申请签名，但前端上传 OSS 失败

风险：

- `reserved_bytes` 已增加
- `upload_files` 已有 pending 记录
- 但 OSS 文件没有上传成功

推荐处理方式：

1. 前端上传失败时调用取消上传接口
2. 后端释放 `reserved_bytes`
3. 后端将 `upload_files` 记录标记为 `cancelled` 或删除

后续建议新增接口：

```text
POST /cancel_oss_upload
```

## 2. 已上传 OSS，但确认接口失败

风险：

- OSS 文件已经存在
- `upload_files` 仍是 pending
- `reserved_bytes` 仍被占用

推荐处理方式：

1. 前端应重试确认接口
2. 如果多次失败，进入待修复任务
3. 后端定时任务扫描超时 pending 记录
4. 根据 OSS 文件是否存在决定确认或删除释放

## 3. pending 记录长期未确认

推荐后端增加定时清理任务：

1. 扫描超时 pending 上传记录
2. 删除可能存在的 OSS 对象
3. 释放 `reserved_bytes`
4. 标记记录为 `expired` 或删除记录

## 前端统一方法规范

前端上传统一走：

```js
uploadFilesWithOss(options)
```

或：

```js
chooseAndUploadImagesWithOss(options)
```

页面不应该直接：

- 自己请求 OSS 签名
- 自己拼接 OSS 路径
- 自己直接操作配额
- 自己直接调用 `uni.uploadFile` 绕过统一上传方法

## 后端统一接口规范

后端上传相关接口属于通用能力，应该放在：

```text
backend/modules/common/router.py
```

当前核心接口包括：

- `/get_oss_upload_signature`
- `/confirm_oss_upload`
- `/delete_oss_file`
- `/wechat_media_audit_notify`
- `/aliyun_media_audit_notify`

## 后续优化方向

根据当前设计，后续建议继续完善：

1. 支持批量申请 OSS 签名，一次性校验整批文件总大小
2. 新增取消上传接口，释放签名成功但上传失败的 `reserved_bytes`
3. 增加 pending 上传记录定时清理任务
4. 监控 MongoDB TTL 删除效果，必要时补充异常数据巡检脚本
5. 上传接口返回更明确的配额变化信息，方便前端刷新配额展示

## 结论

OSS 上传流程不是单纯的文件上传，而是一条完整的资源生命周期链路。

它包含：

```text
选择文件 -> 请求签名 -> 配额校验 -> 预写记录 -> 预占配额 -> 直传 OSS -> 确认上传 -> 转正式配额 -> 内容审核 -> 审核结果处理 -> 删除与配额释放
```

后续所有上传类业务都应基于这套流程实现，保证文件、配额、审核、消息和业务引用状态一致。
