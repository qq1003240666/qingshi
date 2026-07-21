# profile 模块已实现接口

本文档记录当前 `backend/modules/profile/` 中已经实现的 profile 相关接口。接口代码主要位于 `backend/modules/profile/router.py`，业务方法位于 `backend/modules/profile/service.py`，来源参考 `oldbackend/modules/profile/`。

## 模块边界

- `backend/modules/profile/router.py`：承载登录、临时用户邀请注册、资料编辑、存储配额、存储订单等 profile 强相关接口。
- `backend/modules/profile/service.py`：承载用户注册、token 记录查询、资料规范化、临时用户替换、配额套餐、兑换码、支付订单等业务函数。
- `backend/modules/common/router.py`：承载 token 刷新、用户资料缓存接口、协议内容和 OSS 上传生命周期接口，profile 页面会通过工具层间接使用这些接口。

## 当前已补齐的页面依赖接口

| 接口 | 当前实现 | 主要前端入口 | 说明 |
| --- | --- | --- | --- |
| `/login/wxlogin` | `profile/router.py` | `pages/profile/login/login.vue` | 微信小程序登录，首次登录自动注册正式用户。 |
| `/login/dylogin` | `profile/router.py` | `pages/profile/login/login.vue` | 抖音小程序登录，首次登录自动注册正式用户。 |
| `/login/invite_register` | `profile/router.py` | `pages/profile/inviteRegistry/inviteRegistry.vue` | 使用临时用户替换邀请注册正式账号。 |
| `/edit_userinfo` | `profile/router.py` | `completeProfile.vue`、`viewUserinfo.vue` | 编辑用户基础资料、逝世状态、管理员列表。 |
| `/validate_tmp_user_replace_invite` | `profile/router.py` | `inviteRegistry.vue` | 校验临时用户替换邀请并返回家族预览。 |
| `/get_my_upload_files` | `profile/router.py` | `storageGallery.vue` | 获取当前登录用户上传文件列表。 |
| `/get_user_storage_quota` | `profile/router.py` | `login.vue`、`profile.vue`、`storageGallery.vue` | 获取当前用户存储配额。 |
| `/get_storage_quota_package_list` | `profile/router.py` | `storage-quota-upgrade-popup` | 获取可购买配额套餐。 |
| `/redeem_storage_quota_code` | `profile/router.py` | `profile.vue` | 兑换配额码并增加赠送配额。 |
| `/create_storage_quota_pay_order` | `profile/router.py` | `storage-quota-upgrade-popup` | 创建配额购买订单。 |
| `/get_storage_quota_pay_order_status` | `profile/router.py` | 支付轮询预留 | 查询配额订单状态，支付完成后返回最新配额。 |
| `/refresh_user_storage_quota_orders` | `profile/router.py` | `storageGallery.vue` | 补发已支付但未到账的配额订单。 |
| `/storage_quota_pay_notify` | `profile/router.py` | 微信支付回调 | 处理微信支付通知并入账配额。 |

## 本次补齐的 profile 接口

### `/get_my_upload_files`

- 来源参考：`oldbackend/modules/profile/router.py` 的 `get_my_upload_files()`。
- 依赖方法：`resolve_upload_file_usage_status()`、`resolve_upload_file_audit_status()`、`build_profile_upload_file_status()`、`normalize_profile_media_type()`。
- 处理步骤：校验 accessToken；按当前 uid 查询 `upload_files`；过滤非时光胶囊且无 URL 的记录；规范化状态、媒体类型、脱敏标记和文件基础字段。
- 返回数据：`data.list` 文件列表。
- 兼容说明：这里显式使用 `modules.common.service.normalize_media_type()`，返回值为 `image`、`video` 或 `file`，以匹配前端 `storageGallery.vue` 模板判断。

### `/get_user_storage_quota`

- 来源参考：`oldbackend/modules/profile/router.py` 的 `get_user_storage_quota()`。
- 依赖方法：`get_or_init_user_storage_quota()`、`build_storage_quota_quota_response()`。
- 处理步骤：校验 accessToken；读取当前 uid；初始化或获取用户配额文档；计算总额、已用、预占、剩余和百分比。
- 返回数据：`storage_limit_bytes`、`used_bytes`、`reserved_bytes`、`remaining_bytes`、`usage_percent`、`remaining_percent`。

## common 模块接口说明

以下接口由 profile 页面或其公共工具触发，但实现归 `backend/modules/common/`，不属于 profile 路由接口：

| 接口 | 当前实现 | 触发方式 | 说明 |
| --- | --- | --- | --- |
| `/get_token` | `backend/modules/common/router.py` | `utils/request.js` | 使用 refreshToken 刷新 accessToken。 |
| `/get_userinfo` | `backend/modules/common/router.py` | `utils/userCache.js` | 用户资料缓存刷新接口，页面不直接请求。 |
| `/agreement_content` | `backend/modules/common/router.py` | `pages/profile/login/agreement/agreement.vue` | 获取用户协议或隐私政策。 |
| `/get_oss_upload_signature` | `backend/modules/common/router.py` | `utils/upload.js` | 创建上传记录、预占配额并返回 OSS 直传签名。 |
| `/confirm_oss_upload` | `backend/modules/common/router.py` | `utils/upload.js` | 确认 OSS 直传完成并更新业务字段。 |
| `/delete_oss_file` | `backend/modules/common/router.py` | `utils/upload.js` 预留 | 删除 OSS 文件并释放配额。 |

## 注意事项

- `pages/profile` 页面获取用户资料时必须继续走 `utils/userCache.js`，不要在页面里直接写 `/get_userinfo` 请求；该接口当前实现位于 `backend/modules/common/router.py`。
- `get_my_upload_files` 的 `media_type` 必须保持 `image`、`video`、`file`，否则 `storageGallery.vue` 的图片/视频/文件分支会失效。
- `get_user_storage_quota` 与上传确认、兑换码、支付订单共用 `user_storage_quota`，后续修改配额字段时要同步更新数据库文档和前端缓存字段。
- `config/app.js` 已配置 `agreementEndpoint: '/agreement_content'`，协议页会请求 common 模块协议接口。
