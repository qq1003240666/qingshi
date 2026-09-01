# profile 页面逻辑梳理

本文档用于记录 `pages/old_profile/profile.vue` 的旧页面逻辑和迁移结果。当前 `profile.vue` 已迁移到 `pages/profile/profile.vue`，后续继续迁移和优化个人中心子页面时应同步更新本文档。

## 页面定位

`profile.vue` 是个人中心首页，承担用户身份展示、资料入口、存储空间概览、存储配额充值、兑换码兑换、使用说明和客服入口等能力。

页面当前是 tabBar 的“我的”入口，对应 `pages.json` 中的 `pages/profile/profile`。

## 迁移状态

- 已从 `pages/old_profile/profile.vue` 迁移到 `pages/profile/profile.vue`。
- 已补齐 `pages/profile/` 下的旧个人中心子页面。
- 已在 `pages.json` 注册 profile 相关页面路径。
- 已补齐 `components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue`。
- 已补齐 `utils/image.js`，用于存储相册图片 OSS 处理参数。
- 已在 `App.vue` 补齐旧页面依赖的 `.qs-*` 公共样式。
- 已修复新目录中的无效跳转路径：`/pages/career/career2` 改为 `/pages/career/career`，`/pages/familyTree/familyTree` 改为 `/pages/index/index`。

## 主要 UI 区块

### 用户档案区

- 展示头像、昵称、UID。
- 未登录或体验用户时展示默认头像和 `未注册/登录`。
- 正式登录用户展示缓存中的用户资料。
- 点击用户区域时，未登录跳转登录页，已登录跳转资料详情/设置页。
- 正式登录且非体验用户时显示 `复制`，用于复制 UID。

### 云端存储空间区

- 仅真实登录用户展示。
- 展示已使用百分比、进度条、已用容量、剩余容量、总容量。
- 点击整个配额卡片跳转存储相册页。
- 数据来自 `/get_user_storage_quota`，并缓存到 `APP_CONFIG.storageKeys.profileQuotaInfo`。

### 个人中心菜单区

- `资料设置`：跳转资料详情/编辑页。
- `存储相册`：跳转存储相册页。
- `在线充值`：打开存储配额升级弹窗。
- `兑换码`：打开兑换码输入弹窗。
- `使用说明`：跳转小程序使用说明页。
- `联系客服`：微信小程序内使用原生 `open-type="contact"`，其他平台提示到微信小程序使用。
- 旧代码中存在 `关于我们` 菜单配置，但当前被注释。

### 存储配额升级弹窗

- 旧页面引用 `@/components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue`。
- 使用 `v-model:visible="upgradePopupVisible"` 控制展示。
- 监听 `success` 事件后调用 `handleUpgradeSuccess()`，从本地缓存重新同步配额。
- 当前项目已补齐该组件文件，后续可继续按支付体验优化 UI 和订单状态轮询。

### 兑换码弹窗

- 通过 `redeemPopupVisible` 控制显示。
- 输入框绑定 `redeemCodeInput`。
- 提交时将兑换码 `trim()` 后转大写。
- 调用 `/redeem_storage_quota_code`。
- 成功后用返回的 `quota_info` 更新页面配额状态和本地缓存。
- 提交期间通过 `redeemSubmitting` 防止重复提交和关闭弹窗。

## 页面状态

### 基础状态

- `myUid`：当前登录用户 uid，来自本地缓存 `myUid`。
- `defaultAvatar`：默认头像路径，旧值为 `/static/navigationbar/profile.png`。
- `experienceUid`：体验用户 uid，来自 `APP_CONFIG.experienceUser.uid`。
- `supportContactWechat`：旧代码定义了客服微信号 `qq1003240666`，当前页面逻辑中未实际使用。
- `clientPlatform`：当前运行平台，默认 `web`。

### 弹窗状态

- `upgradePopupVisible`：控制在线充值弹窗。
- `redeemPopupVisible`：控制兑换码弹窗。
- `redeemCodeInput`：兑换码输入内容。
- `redeemSubmitting`：兑换码提交中状态。

### 配额状态

- `storageLimitBytes`：总存储配额。
- `usedBytes`：已使用配额。
- `reservedBytes`：已预占配额。
- `remainingBytes`：剩余配额。
- `remainingPercent`：剩余比例。

## 计算属性

- `isRealLogin`：`myUid` 存在即视为已登录。
- `isExperienceUser`：当前 uid 等于体验用户 uid。
- `shouldShowRegisteredProfile`：真实登录且不是体验用户。
- `isWechatMiniProgram`：当前平台为 `mp-weixin`。
- `currentUserinfo`：从 `userCache.value[myUid].data` 获取当前用户资料。
- `displayUsername`：优先使用当前用户昵称，否则显示 `未注册/登录`。
- `displayAvatar`：优先使用 `avatar_display_url`，其次 `avatar`、`avatar_url`，最后默认头像。
- `displayUid`：仅正式登录且非体验用户时返回当前 uid。
- `usedQuotaText`：格式化后的已用容量。
- `totalQuotaText`：格式化后的总容量。
- `reservedQuotaText`：格式化后的预占容量，旧模板未直接展示。
- `quotaSummaryText`：格式化后的剩余容量。
- `remainingPercent`：归一化后的剩余比例。
- `usedPercent`：根据 `usedBytes / storageLimitBytes` 计算已使用百分比。
- `usedQuotaPercentText`：保留两位小数的已使用百分比文本。
- `profileMenuList`：菜单列表配置。

## 核心方法

### 登录与平台

- `syncLoginUid()`：从本地缓存读取 `myUid`。
- `detectClientPlatform()`：通过条件编译和 `uni.getSystemInfoSync()` 识别运行平台。
- `goToLogin()`：跳转 `/pages/profile/login/login`。

### 配额处理

- `resetQuotaState()`：清空配额状态。
- `formatBytes(bytes)`：将字节数格式化为 `B`、`KB`、`MB`、`GB`、`TB`。
- `syncQuotaFromLocalCache()`：从 `APP_CONFIG.storageKeys.profileQuotaInfo` 读取本地配额缓存。
- `syncUserStorageQuota()`：调用 `/get_user_storage_quota` 拉取最新配额，并写入本地缓存。
- `handleUpgradeSuccess()`：充值成功后从本地缓存同步配额。

### 用户资料

- `syncCurrentUserinfo()`：同步 uid，未登录则清空配额，已登录则强制刷新用户资料并同步配额。
- 用户资料刷新通过 `getUserinfo(myUid, true)` 完成，底层依赖 `utils/userCache.js`。
- 页面展示直接读取 `userCache` 中的用户资料。

### 页面跳转

- `handleUserAreaClick()`：未登录跳登录页，已登录跳资料设置。
- `navigateToSetting()`：跳转 `/pages/profile/viewUserinfo/viewUserinfo?uid=<uid>`。
- `navigateToStorageGallery()`：跳转 `/pages/profile/storageGallery/storageGallery`。
- `navigateToRecharge()`：打开在线充值弹窗。
- `showQuotaHelp()`：跳转 `/pages/profile/miniProgramGuide/miniProgramGuide`。
- `navigateToAboutUs()`：旧逻辑同样跳转 `/pages/profile/miniProgramGuide/miniProgramGuide`。

### 兑换码

- `openRedeemPopup()`：已登录时打开兑换码弹窗。
- `closeRedeemPopup()`：非提交状态下关闭兑换码弹窗。
- `submitRedeemCode()`：校验兑换码，调用 `/redeem_storage_quota_code`，成功后刷新配额状态和缓存。

### 其他交互

- `copyUid()`：复制当前正式用户 UID。
- `contactCustomerService()`：非微信小程序平台提示用户到微信小程序使用客服功能。
- `handleWechatContact()`：微信原生客服回调占位。
- `handleProfileMenuClick(menuKey)`：根据菜单 key 分发到对应方法。

## 生命周期

### onLoad

- 识别当前客户端平台。
- 调用 `syncCurrentUserinfo()`。
- 已登录时会强制刷新当前用户资料，并请求最新存储配额。

### onShow

- 重新同步 `myUid`。
- 未登录时清空配额状态。
- 已登录时优先从本地缓存恢复配额，避免页面切回时闪烁或重复请求。

### onPullDownRefresh

- 重新同步 `myUid`。
- 未登录时清空配额。
- 已登录时调用 `/get_user_storage_quota` 刷新配额。
- 刷新成功后提示 `刷新成功`。
- 最终调用 `uni.stopPullDownRefresh()`。

## 接口依赖

### `/get_user_storage_quota`

- 所属后端模块：`backend/modules/common/router.py`。
- 调用方式：`httpRequest('/get_user_storage_quota', {}, { showErrorToast: false })`。
- 用途：获取当前用户存储配额。
- 关键返回字段：`storage_limit_bytes`、`used_bytes`、`reserved_bytes`、`remaining_bytes`、`remaining_percent`。

### `/redeem_storage_quota_code`

- 所属后端模块：`backend/modules/profile/router.py`。
- 调用方式：`httpRequest('/redeem_storage_quota_code', { redeem_code }, { showErrorToast: false })`。
- 用途：兑换存储配额码。
- 成功后读取 `response.data.quota_info` 更新配额。

### 用户资料缓存

- 页面不直接调用 `/get_userinfo`。
- 当前页面通过 `utils/userCache.js` 中的 `getUserinfo()` 获取并缓存当前用户资料。
- `userCache.js` 负责在缓存缺失或强制刷新时封装调用 `/get_userinfo`，并把结果写入用户资料缓存。

## 缓存依赖

- `myUid`：当前登录用户 uid，旧代码直接使用字符串 key，后续建议统一改为 `APP_CONFIG.storageKeys.myUid`。
- `APP_CONFIG.storageKeys.profileQuotaInfo`：个人中心配额缓存。
- `userCache`：用户资料缓存，展示昵称和头像。

## 路由依赖

- `/pages/profile/login/login`：登录页，当前新目录已迁移，逻辑见 `login.md`。
- `/pages/profile/viewUserinfo/viewUserinfo`：用户资料详情/编辑页，当前新目录已迁移，逻辑见 `viewUserinfo.md`。
- `/pages/profile/storageGallery/storageGallery`：存储相册页，当前新目录已迁移，逻辑见 `storageGallery.md`。
- `/pages/profile/miniProgramGuide/miniProgramGuide`：使用说明页，当前新目录已迁移，逻辑见 `miniProgramGuide.md`。
- `/pages/profile/completeProfile/completeProfile`：首次登录资料完善页，当前新目录已迁移，逻辑见 `completeProfile.md`。
- `/pages/profile/inviteRegistry/inviteRegistry`：临时用户替换邀请注册页，当前新目录已迁移，逻辑见 `inviteRegistry.md`。
- `/pages/profile/login/agreement/agreement`：协议展示页，当前新目录已迁移，逻辑见 `agreement.md`。

旧代码仍保留在 `pages/old_profile/`，用于迁移对照，不作为新功能主要维护入口。

## 组件依赖

- `uni-icons`：菜单图标。
- `storage-quota-upgrade-popup`：在线充值/配额升级弹窗。

当前项目已补齐 `components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue`，并在 `pages/profile/profile.vue` 与 `pages/profile/storageGallery/storageGallery.vue` 中使用。组件会请求 `/get_storage_quota_package_list` 和 `/create_storage_quota_pay_order`，接口处理步骤见 `backend/modules/profile/docs/profile-api-mapping.md`。

## 后端数据关联

- `user_profile`：正式用户资料，头像、昵称、标签、生日等。
- `tmp_user_profile`：临时用户资料，旧个人中心相关子页面可能涉及虚拟用户管理。
- `user_storage_quota`：用户配额统计。
- `storage_quota_packages`：存储配额套餐。
- `storage_quota_pay_orders`：配额支付订单。
- `storage_quota_pay_logs`：配额支付日志。
- `storage_quota_redeem_codes`：兑换码集合，当前已被后端 `redeem_storage_quota_code()` 使用，但需要确认数据库文档是否已补齐。

## 迁移风险点

- `pages/profile/` 已迁移页面，但仍需要逐页验证业务接口和交互细节。
- `storage-quota-upgrade-popup` 已补齐最小可用版本，后续仍建议完善订单状态轮询和支付结果确认。
- 旧代码中 `syncLoginUid()` 直接读取 `myUid`，已改为读取 `APP_CONFIG.storageKeys.myUid`。
- 旧页面把体验用户视作已登录但不展示正式资料，后续需要确认体验用户是否应该看到存储配额卡片。
- 旧模板中 `input.redeem-popup-input` 设置了 `box-sizing: border-box`，已在迁移后移除输入框上的该样式。
- `displayUid` 计算属性旧代码有缩进异常，不影响逻辑但迁移时应整理。
- `remainingPercent` 和 `reservedQuotaText` 在旧页面中计算了但模板基本未使用，迁移时可按实际 UI 精简。
- `supportContactWechat` 定义后未使用，迁移时应删除或接入非微信平台提示文案。

## 建议迁移步骤

1. 继续逐页验证 `profile`、`login`、`viewUserinfo`、`storageGallery`、`completeProfile`、`inviteRegistry`、`agreement`、`miniProgramGuide` 的真实接口联调结果。
2. 继续复核页面配置项是否和新后端接口保持一致。
3. 根据 `backend/modules/profile/docs/profile-api-mapping.md` 继续核对新后端接口是否已覆盖页面实际依赖。
4. 完善 `storage-quota-upgrade-popup` 的订单状态轮询和支付结果确认。
5. 后续修改任意子页面时，同步更新 `pages/profile/docs/` 中对应页面文档。

## 新版实现建议

- 页面逻辑继续使用 `<script setup>` 和 Vue 3 组合式 API。
- 请求仍统一走 `utils/request.js`。
- 用户资料仍统一走 `utils/userCache.js`。
- 配额缓存 key 统一通过 `APP_CONFIG.storageKeys.profileQuotaInfo` 读取。
- 未登录行为统一跳转 `APP_CONFIG.loginPagePath`，避免页面中写死登录路径。
- 可复用的字节格式化逻辑后续可抽到公共工具，但第一阶段迁移可以先保留在页面内，避免扩大改动范围。
