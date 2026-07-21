# pages/profile 接口映射与旧后端实现

本文档记录 `pages/profile/` 目录下页面及其引用组件、工具方法会触发的接口，并对应到 `oldbackend` 中的旧实现位置。当前 profile 强相关接口位于 `backend/modules/profile/router.py`；token 刷新、用户资料缓存接口、协议和 OSS 上传生命周期接口归 `backend/modules/common/`。

## 接口总览

| 接口 | 前端触发位置 | 旧后端实现 | 建议新模块归属 | 作用 |
| --- | --- | --- | --- | --- |
| `/login/wxlogin` | `pages/profile/login/login.vue` | `oldbackend/modules/profile/router.py` | `profile` | 微信小程序登录，必要时自动注册正式用户。 |
| `/login/dylogin` | `pages/profile/login/login.vue` | `oldbackend/modules/profile/router.py` | `profile` | 抖音小程序登录，必要时自动注册正式用户。 |
| `/login/invite_register` | `pages/profile/inviteRegistry/inviteRegistry.vue` | `oldbackend/modules/profile/router.py` | `profile` | 使用邀请信息把临时用户替换为正式用户并登录。 |
| `/get_token` | `utils/request.js` 自动刷新 | `oldbackend/modules/profile/router.py` | `common` | accessToken 过期后通过 refreshToken 刷新登录态。 |
| `/get_userinfo` | 仅由 `utils/userCache.js` 封装调用，页面不直接请求 | `oldbackend/modules/profile/router.py` | `common` | 按 uid/手机号获取用户资料并写入前端用户缓存。 |
| `/edit_userinfo` | `completeProfile.vue`、`viewUserinfo.vue` | `oldbackend/modules/profile/router.py` | `profile` | 编辑用户资料、生命周期状态和管理员列表。 |
| `/validate_tmp_user_replace_invite` | `inviteRegistry.vue` | `oldbackend/modules/profile/router.py` | `profile` | 校验临时用户替换邀请并返回家族预览。 |
| `/get_user_storage_quota` | `login.vue`、`profile.vue`、`storageGallery.vue` | `oldbackend/modules/profile/router.py` | `profile` 或 `common/storage` | 获取当前用户存储配额。 |
| `/get_my_upload_files` | `storageGallery.vue` | `oldbackend/modules/profile/router.py` | `profile` 或 `common` | 获取当前用户上传文件清单。 |
| `/refresh_user_storage_quota_orders` | `storageGallery.vue` | `oldbackend/modules/profile/router.py` | `profile` | 修复已支付但未发放配额的订单。 |
| `/redeem_storage_quota_code` | `profile.vue` | `oldbackend/modules/profile/router.py` | `profile` | 兑换存储配额码并增加赠送配额。 |
| `/get_storage_quota_package_list` | `storage-quota-upgrade-popup.vue` | `oldbackend/modules/profile/router.py` | `profile` | 获取可购买的存储配额套餐。 |
| `/create_storage_quota_pay_order` | `storage-quota-upgrade-popup.vue` | `oldbackend/modules/profile/router.py` | `profile` | 创建存储配额支付订单或联系开通订单。 |
| `/agreement_content` | `login/agreement/agreement.vue` 预期接口 | `oldbackend/modules/common/router.py` | `common` | 获取用户协议或隐私政策内容。 |
| `/get_oss_upload_signature` | `utils/upload.js`，由资料页头像上传触发 | `oldbackend/modules/common/router.py` | `common` | 创建上传记录、预占配额并返回 OSS 直传签名。 |
| `/confirm_oss_upload` | `utils/upload.js`，由资料页头像上传触发 | `oldbackend/modules/common/router.py` | `common` | 确认 OSS 上传成功，更新业务字段和配额。 |

## 资料与登录接口

### `/login/wxlogin`

- 前端调用：`pages/profile/login/login.vue` 中 `onWxLogin()` 通过 `callMiniProgramLogin('weixin', '/login/wxlogin')` 调用。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `wx_login()`；主要服务函数在 `oldbackend/modules/profile/service.py` 的 `get_wechat_session()`、`handle_third_party_login()`、`registry_user()`、`build_login_response()`。
- 请求参数：`code`，来自 `uni.login({ provider: 'weixin' })`。
- 功能：用微信登录 code 换取 openid，查找或创建用户认证与用户资料，并返回 accessToken、refreshToken、uid 和资料完善提示。
- 处理步骤：校验 code；请求微信 `jscode2session`；按 `wx_openid` 查询 `user_auth`；不存在则创建 `user_auth`、`user_profile`、`user_storage_quota`、生涯时间线和族谱初始化数据；生成 accessToken 和 refreshToken；返回是否自动注册及跳转信息。
- 返回重点：`uid`、`access_token`、`refresh_token`、`auto_registered`、`auto_register_redirect_url`、`need_profile_completion`、`profile_completion_redirect_url`。

### `/login/dylogin`

- 前端调用：`pages/profile/login/login.vue` 中 `onToutiaoLogin()` 通过 `callMiniProgramLogin('toutiao', '/login/dylogin')` 调用。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `dy_login()`；主要服务函数为 `get_toutiao_session()`、`handle_third_party_login()`。
- 请求参数：`code`，旧后端还支持 `anonymous_code`。
- 功能：用抖音小程序登录凭证换取 openid，完成登录或自动注册。
- 处理步骤：调用抖音 `jscode2session`；按 `dy_openid` 查询认证信息；不存在则自动注册；存在则更新登录时间；生成并返回登录态。
- 返回重点：同 `/login/wxlogin`。

### `/get_token`

- 前端调用：`utils/request.js` 在任意需要 token 的接口返回 `401` 时自动调用，不由页面直接调用。
- 当前新代码位置：`backend/modules/common/router.py` 的 `get_token()`。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `get_token()`；服务函数为 `get_refresh_token_record()`、`generate_jwt_token()`。
- 请求参数：无 body，`Authorization: Bearer <refresh_token>`。
- 功能：使用 refreshToken 续期 accessToken。
- 处理步骤：校验 Authorization；查询 `refresh_tokens`；校验过期时间；确认用户认证仍存在；延长 refreshToken 记录有效期；生成新的 accessToken。
- 返回重点：`uid`、`access_token`。

### `/get_userinfo`

- 前端调用边界：项目页面不直接调用 `/get_userinfo`，统一通过 `utils/userCache.js` 的 `getUserinfo()`、`getUserinfoBySelect()`、`getCachedUser()`、`getCachedUserList()` 等方法读取或刷新用户资料。
- 间接触发位置：`login.vue`、`profile.vue`、`completeProfile.vue`、`storageGallery.vue`、`viewUserinfo.vue` 和 `user-picker-popup` 会调用 userCache 方法，从而在缓存缺失或强制刷新时触发 `/get_userinfo`。
- 当前新代码位置：`backend/modules/common/router.py` 的 `get_userinfo()`。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `get_userinfo()`；查询函数来自 `oldbackend/shared/user_lookup.py`。
- 请求参数：`select_type` 为 `uid` 或 `phone`，`select_value` 为对应值。
- 功能：读取正式用户或临时用户资料，并根据当前登录用户补充 `manage` 等权限字段。
- 处理步骤：校验 accessToken；校验查询参数；按 uid 或手机号查询用户；不存在时返回错误；调用 `format_userinfo_manage_data()` 格式化返回值。
- 返回重点：用户资料对象，包含 `uid`、`nickname`、`avatar`、`birthday`、`deathday`、`manage_uids`、`manage` 等字段。

### `/edit_userinfo`

- 前端调用：`pages/profile/completeProfile/completeProfile.vue` 保存首次资料；`pages/profile/viewUserinfo/viewUserinfo.vue` 修改头像以外的资料字段、逝世状态和管理员列表。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `edit_userinfo()`；服务函数包括 `normalize_edit_userinfo_data()`、`normalize_manage_uids_for_edit()`、`audit_text_fields_before_save()`。
- 请求参数：`edit_user_uid`；`edit_dict` 支持 `avatar`、`nickname`、`gender`、`birthday`、`bio`、`deathday`、`manage_uids`、`phone`、`region`、`label`。
- 功能：按权限编辑目标用户资料，支持正式用户和临时用户。
- 处理步骤：校验 accessToken；拦截体验用户高风险操作；归一化可编辑字段；校验当前用户是否可管理目标用户；生日/去世日期变更时校验生涯时间线日期范围；文本字段进入内容审核；更新 `user_profile` 或 `tmp_user_profile`；返回最新资料。
- 返回重点：最新用户资料。

## 邀请注册接口

### `/validate_tmp_user_replace_invite`

- 前端调用：`pages/profile/inviteRegistry/inviteRegistry.vue` 在 `onLoad()` 中用二维码参数 `u/s` 或旧参数 `uid/secret` 调用。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `validate_tmp_user_replace_invite_api()`；服务函数为 `validate_tmp_user_replace_invite()`、`build_tmp_user_invite_family_preview()`。
- 请求参数：`uid` 或 `target_uid`；`secret` 或 `invite_secret`。
- 功能：校验临时用户替换邀请是否有效，并返回被邀请临时用户和家族关系预览。
- 处理步骤：确认目标 uid 是临时用户；读取 `tmp_user_profile`；比对 `invite_info.invite_scret`；构建临时用户摘要；读取父母/子女关系并返回预览列表。
- 返回重点：`target_uid`、`tmp_user`、`family_list`。

### `/login/invite_register`

- 前端调用：`pages/profile/inviteRegistry/inviteRegistry.vue` 的 `onWxLogin()`。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `invite_register()`；服务函数为 `invite_register_replace_tmp_user()`、`resolve_invite_register_auth()`。
- 请求参数：`code`、`uid`、`secret`、`provider`、`client_platform`。
- 功能：用户接受邀请后，用微信或抖音身份注册正式账号，并把原临时用户相关数据迁移到新正式 uid。
- 处理步骤：校验邀请；用平台 code 获取 openid；阻止已注册 openid 重复接受邀请；生成正式 uid；从临时用户资料构造正式用户资料；创建认证与存储配额；迁移族谱关系、生涯时间线、事件共享人、上传文件归属；删除临时用户相关旧文档；返回登录态。
- 返回重点：登录态字段同 `/login/wxlogin`。

## 存储配额与上传接口

### `/get_user_storage_quota`

- 前端调用：`login.vue` 登录后预热配额缓存；`profile.vue` 展示个人中心配额；`storageGallery.vue` 展示存储相册配额。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `get_user_storage_quota()`；服务函数为 `get_or_init_user_storage_quota()`、`build_storage_quota_quota_response()`。
- 请求参数：无 body，需要 accessToken。
- 功能：获取当前登录用户的总配额、已用、预占、剩余和百分比。
- 处理步骤：校验 accessToken；取当前 uid；不存在配额文档时初始化；按配额文档计算 `remaining_bytes`、`usage_percent`、`remaining_percent`。
- 返回重点：`storage_limit_bytes`、`used_bytes`、`reserved_bytes`、`remaining_bytes`、`usage_percent`、`remaining_percent`。

### `/get_my_upload_files`

- 前端调用：`pages/profile/storageGallery/storageGallery.vue` 的 `loadUploadFiles()`。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `get_my_upload_files()`。
- 请求参数：无 body，需要 accessToken。
- 功能：返回当前用户上传过的资源列表，用于“存储相册”展示。
- 处理步骤：校验 accessToken；按当前 uid 查询 `upload_files`，按 `created_at` 倒序最多返回 500 条；过滤非时光胶囊且无 URL 的记录；计算 `usage_status`、`audit_status`、综合 `status`、媒体类型和脱敏标记。
- 返回重点：`data.list`，每项包含 `upload_file_id`、`of_uid`、`usage_status`、`audit_status`、`status`、`url`、`file_name`、`file_size`、`biz_type`、`media_type`、`is_masked`、`created_at`。

### `/refresh_user_storage_quota_orders`

- 前端调用：`pages/profile/storageGallery/storageGallery.vue` 的“刷新配额”按钮。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `refresh_user_storage_quota_orders()`；服务函数为 `repair_user_storage_quota_paid_orders()`。
- 请求参数：无 body，需要 accessToken。
- 功能：补发已支付但未正确加配额的订单。
- 处理步骤：校验 accessToken；拦截体验用户；查询当前 uid 下需要修复的已支付订单；给用户配额补发额度；返回修复数量和最新配额信息。
- 返回重点：`repaired_count`，可能包含 `quota_info`。

### `/redeem_storage_quota_code`

- 前端调用：`pages/profile/profile.vue` 的兑换码弹窗。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `redeem_storage_quota_code_api()`；服务函数为 `redeem_storage_quota_code()`。
- 请求参数：`redeem_code` 或 `code`，需要 accessToken。
- 功能：兑换配额码，增加用户赠送配额。
- 处理步骤：校验 accessToken；拦截体验用户；规范化兑换码；事务中占用 `storage_quota_redeem_codes` 未使用记录；增加 `user_storage_quota.storage_limit_bytes` 和 `total_gift_quota_bytes`；返回最新配额。
- 返回重点：`quota_info`、`redeem_code`、`quota_bytes`。

### `/get_storage_quota_package_list`

- 前端调用：`components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue` 打开时加载。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `get_storage_quota_package_list()`；服务函数为 `build_storage_quota_package_list()`、`sync_storage_quota_package_collection()`。
- 请求参数：无 body，不需要登录。
- 功能：获取在线充值可选套餐。
- 处理步骤：同步默认套餐到 `storage_quota_packages`；构造启用套餐列表；按 `sort_order` 排序返回。
- 返回重点：`data.list`，每项包含 `package_id`、`package_name`、`display_size`、`display_price`、`quota_bytes`、`price_fen`、`description`。

### `/create_storage_quota_pay_order`

- 前端调用：`components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue` 点击“立即开通”。
- 旧代码位置：`oldbackend/modules/profile/router.py` 的 `create_storage_quota_pay_order()`；服务函数为 `resolve_storage_quota_pay_plan()`、`build_storage_quota_order_document()`、`create_wechat_storage_quota_jsapi_order()`。
- 请求参数：`package_id`、`client_platform`，需要 accessToken。
- 功能：创建存储配额购买订单。微信小程序可走 `requestPayment`，未启用支付时返回联系作者开通方案。
- 处理步骤：校验 accessToken；拦截体验用户；读取套餐；读取用户认证信息；根据平台和 openid 选择支付方案；写入 `storage_quota_pay_orders` 和 `storage_quota_pay_logs`；需要微信支付时调用微信 JSAPI 下单；返回支付参数或联系说明。
- 返回重点：`order_no`、`pay_action`、`contact_message`，微信支付场景还包含 `timeStamp`、`nonceStr`、`package`、`signType`、`paySign`。

### `/get_oss_upload_signature`

- 前端调用：`utils/upload.js` 的 `requestOssUploadSignature()`；由 `completeProfile.vue` 和 `viewUserinfo.vue` 上传头像间接触发。
- 当前新代码位置：`backend/modules/common/router.py` 的 `get_oss_upload_signature()`；服务函数在 `backend/modules/common/service.py`。
- 旧代码位置：`oldbackend/modules/common/router.py` 的 `get_oss_upload_signature()`；服务函数在 `oldbackend/modules/common/service.py`。
- 请求参数：`biz_type`、`of_uid`、`target_type`、`file_name`、`file_size`、`content_type`、可选 `custom_object_key`，需要 accessToken。
- 功能：申请 OSS 直传签名，创建上传生命周期记录并预占用户配额。
- 处理步骤：校验 OSS 配置；校验 accessToken；拦截体验用户上传；校验上传目标、业务类型、文件大小和扩展名；初始化配额；校验剩余配额；生成 `upload_file_id` 和 object key；写入 `upload_files` pending 记录；增加 `reserved_bytes`；返回 OSS 表单直传参数。
- 返回重点：`host`、`upload_file_id`、`object_key`、`public_url`、`form_data`。

### `/confirm_oss_upload`

- 前端调用：`utils/upload.js` 的 `confirmOssUpload()`；OSS 直传成功后自动调用。
- 当前新代码位置：`backend/modules/common/router.py` 的 `confirm_oss_upload()`；服务函数在 `backend/modules/common/service.py`。
- 旧代码位置：`oldbackend/modules/common/router.py` 的 `confirm_oss_upload()`。
- 请求参数：`upload_file_id`、`object_key`，需要 accessToken。
- 功能：确认文件已上传到 OSS，更新上传记录、配额和目标业务字段。
- 处理步骤：校验 accessToken；校验上传记录归属和 object key；检查 pending 记录是否过期或重复确认；校验目标文档和操作权限；生成文件 URL；把上传记录改为 active 或 pending；把预占配额转为已用配额；根据 `biz_type` 更新目标资料字段，头像类上传会立即生效；必要时触发媒体审核。
- 返回重点：`upload_file_id`、`object_key`、`url`、`usage_status`、`audit_status`、`status`、`file_info`。

## 协议接口

### `/agreement_content`

- 前端调用：`pages/profile/login/agreement/agreement.vue` 使用 `APP_CONFIG.agreementEndpoint` 调用。
- 旧代码位置：`oldbackend/modules/common/router.py` 的 `get_agreement_content()`；服务函数为 `read_agreement_text()`。
- 请求参数：`type` 为 `user` 或 `privacy`。
- 功能：返回用户协议或隐私政策 Markdown 文本。
- 处理步骤：根据 `type` 选择 `user_agreement.md` 或 `privacy_agreement.md`；从协议目录读取文本；不存在则返回错误。
- 返回重点：`type`、`content`。
- 当前状态：`config/app.js` 已定义 `agreementEndpoint: '/agreement_content'`，页面内也保留 `/agreement_content` 默认值兜底。

## 前端触发链路补充

- 用户资料统一走 `utils/userCache.js`：页面层只调用 `getUserinfo()`、`getUserinfoBySelect()`、`getCachedUser()`、`getCachedUserList()` 等方法，不能直接手写 `/get_userinfo` 请求；userCache 会写入 `APP_CONFIG.storageKeys.allUserinfo` 缓存，避免页面重复请求用户详情。
- `httpRequest()` 对需要 token 的接口会自动携带 accessToken；接口返回 `401` 时会自动调用 `/get_token` 刷新后重试。
- `chooseAndUploadImagesWithOss()` 和 `uploadFilesWithOss()` 的完整链路是：选择本地图片、调用 `/get_oss_upload_signature`、直传 OSS、调用 `/confirm_oss_upload`、返回可展示 URL。
- `storage-quota-upgrade-popup` 不在 `pages/profile` 目录内，但由 `profile.vue` 和 `storageGallery.vue` 使用，所以其 `/get_storage_quota_package_list` 与 `/create_storage_quota_pay_order` 已纳入本页接口范围。
