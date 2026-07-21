# storageGallery 页面逻辑

页面文件：`pages/profile/storageGallery/storageGallery.vue`

## 页面定位

存储相册页集中展示当前登录用户上传过的图片、视频和资料文件，同时展示存储配额、支持刷新配额订单补发状态和打开配额升级弹窗。

## 主要 UI 区块

- 配额面板：展示已用百分比、进度条、已使用、剩余可用和总额度。
- 操作按钮：刷新配额、提升配额。
- 状态面板：加载中或无上传内容。
- 资源网格：展示上传文件封面、审核状态、业务类型、大小、时间和归属用户。
- 存储升级弹窗：使用 `storage-quota-upgrade-popup` 公共组件。

## 核心状态

- `loading`：文件列表加载状态。
- `fileList`：规范化后的上传文件列表。
- `upgradePopupVisible`：配额升级弹窗展示状态。
- `repairingQuota`：刷新配额订单状态中。
- `quotaInfo`：当前配额数据，包括总额、已用、预占、剩余和百分比。
- `imageUrlList`：所有图片 URL，用于预览。
- `usedPercent`、`usedPercentText`：根据 `quotaInfo` 计算展示百分比。

## 接口依赖

- `/get_user_storage_quota`：刷新或初始化配额信息。
- `/get_my_upload_files`：获取当前用户上传文件列表。
- 用户资料缓存：通过 `utils/userCache.js` 的 `getUserinfo(ownerUid)` 补齐文件归属用户资料；页面不直接调用 `/get_userinfo`。
- `/refresh_user_storage_quota_orders`：手动补发已支付但未到账配额。
- `/get_storage_quota_package_list`：升级弹窗打开时加载套餐。
- `/create_storage_quota_pay_order`：升级弹窗提交订单。

## 主要流程

1. `onLoad()` 先从 `profileQuotaInfo` 本地缓存恢复配额。
2. 调用 `reloadFiles({ showSuccessToast: false })`。
3. `reloadFiles()` 并发执行 `syncUserStorageQuota()` 和 `loadUploadFiles()`。
4. `syncUserStorageQuota()` 调用 `/get_user_storage_quota`，成功后写入页面状态和本地缓存。
5. `loadUploadFiles()` 调用 `/get_my_upload_files` 获取原始列表。
6. `warmOwnerUserinfo()` 按 `of_uid` 去重后加载归属用户资料。
7. `normalizeFileItem()` 把状态、业务类型、媒体类型、大小、日期、归属头像和名称转换为展示字段。
8. 下拉刷新时重新执行 `reloadFiles()` 并停止刷新动画。
9. 点击“刷新配额”调用 `/refresh_user_storage_quota_orders`，成功后更新配额并重载文件列表。
10. 点击“提升配额”打开升级弹窗，弹窗成功后调用 `handleUpgradeSuccess()` 重新加载配额和文件列表。

## 文件展示规则

- `media_type === 'image'`：展示优化后的图片封面，点击可预览。
- `media_type === 'video'`：展示视频组件。
- 其他类型：展示文件扩展名。
- `is_masked`：展示“受限资源”，当前时光胶囊资源会脱敏。
- `status === 'invalid'`：展示“审核未通过”。
- 审核状态和使用状态会转换为“审核中”“待审核”“待使用”“可用”等文案。

## 缓存规则

- 配额缓存 key：`APP_CONFIG.storageKeys.profileQuotaInfo`。
- 用户资料缓存来自 `utils/userCache.js`。
- 如果配额接口失败，页面会回退使用本地配额缓存。

## 注意事项

- 当前页面只展示文件，不提供删除入口。
- 资源归属用户头像依赖用户缓存，第一次进入时会先请求对应用户资料。
