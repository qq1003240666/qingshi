# common 上传生命周期接口

本文档记录通用上传生命周期接口。`/get_oss_upload_signature` 和 `/confirm_oss_upload` 当前实现位于 `backend/modules/common/router.py`，业务方法位于 `backend/modules/common/service.py`。这两个接口属于跨页面、跨业务模块复用的资源能力，不归 `profile` 模块。

## 接口归属

| 接口 | 当前实现 | 前端入口 | 归属原因 |
| --- | --- | --- | --- |
| `/get_oss_upload_signature` | `backend/modules/common/router.py` | `utils/upload.js` | 所有上传业务共用的 OSS 签名申请、配额预占和上传记录创建能力。 |
| `/confirm_oss_upload` | `backend/modules/common/router.py` | `utils/upload.js` | 所有上传业务共用的 OSS 上传确认、业务字段更新和配额结算能力。 |
| `/delete_oss_file` | `backend/modules/common/router.py` | `utils/upload.js` 预留 | 所有上传资源共用的删除、业务引用清理和配额释放能力。 |

## `/get_oss_upload_signature`

- 触发方式：`utils/upload.js` 的 `requestOssUploadSignature()`，由 `uploadFilesWithOss()` 间接调用。
- profile 相关触发：`completeProfile.vue` 和 `viewUserinfo.vue` 上传头像时会通过 `utils/upload.js` 间接调用。
- 请求参数：`biz_type`、`of_uid`、`target_type`、`file_name`、`file_size`、`content_type`、可选 `custom_object_key`。
- 鉴权要求：需要 accessToken；体验用户上传会被拦截。
- 主要步骤：校验 OSS 配置；校验上传参数和目标文档；初始化用户配额；检查剩余配额；生成 `upload_file_id` 和 object key；写入 `upload_files` pending 记录；增加 `user_storage_quota.reserved_bytes`；返回 OSS 表单直传参数。
- 返回重点：`host`、`upload_file_id`、`object_key`、`public_url`、`form_data`。

## `/confirm_oss_upload`

- 触发方式：`utils/upload.js` 在 OSS 直传成功后调用 `confirmOssUpload()`。
- 请求参数：`upload_file_id`、`object_key`。
- 鉴权要求：需要 accessToken；只能确认当前用户自己的上传记录。
- 主要步骤：校验上传记录归属和 object key；检查 pending 状态和过期时间；校验业务目标和操作权限；生成文件 URL；更新 `upload_files` 生命周期；把预占配额转为已用配额；根据 `biz_type` 更新目标业务字段；头像类上传会清理历史头像；必要时触发媒体审核。
- 返回重点：`upload_file_id`、`object_key`、`url`、`usage_status`、`audit_status`、`status`、`file_info`。

## 前端约束

- 页面不要直接请求 `/get_oss_upload_signature` 和 `/confirm_oss_upload`。
- 上传入口统一使用 `utils/upload.js` 的 `chooseAndUploadImagesWithOss()`、`uploadFilesWithOss()` 或后续封装方法。
- 页面只关心上传结果中的 URL 和文件信息，不应自行维护 `upload_files` 状态或用户配额。

## 与 profile 的关系

- profile 页面会触发头像上传，但只通过 `utils/upload.js` 间接使用 common 上传接口。
- `backend/modules/profile/router.py` 不实现 `/get_oss_upload_signature` 和 `/confirm_oss_upload`。
- profile 模块只负责资料编辑、配额展示、订单、兑换码等业务接口。
