# viewUserinfo 页面逻辑

页面文件：`pages/profile/viewUserinfo/viewUserinfo.vue`

## 页面定位

用户资料查看与编辑页。页面既能查看当前登录用户资料，也能在具备管理权限时编辑其他用户或临时用户资料；同时支持设置逝世状态和管理员列表。

## 主要 UI 区块

- 基本信息区：头像、昵称、性别、生日、个人简介。
- 特殊设置区：是否已去世、去世时间。
- 管理员设置区：展示管理员头像，打开 `user-picker-popup` 选择正式用户作为管理员。
- 退出登录按钮：仅当查看自己的资料时展示。

## 核心状态

- `uid`：当前资料页目标用户 uid，来自页面参数；为空时回退为当前登录 uid。
- `myUid`：当前登录用户 uid。
- `lifeStatusShow`：特殊设置区展开状态。
- `managerSettingShow`：管理员设置区展开状态。
- `managerPickerVisible`：管理员选择弹窗展示状态。
- `uploading`：头像上传中状态。
- `currentUserinfo`：从 `userCache` 读取的当前目标用户资料。
- `canManageCurrentUser`：当前用户是否可编辑目标资料，条件是本人或后端返回 `manage`。

## 接口依赖

- 用户资料缓存：通过 `utils/userCache.js` 的 `getUserinfo()` 加载目标用户和管理员资料；页面不直接调用 `/get_userinfo`。
- `/edit_userinfo`：保存昵称、性别、生日、简介、去世时间和管理员列表。
- `/get_oss_upload_signature`：头像上传时通过 `chooseAndUploadImagesWithOss()` 间接调用。
- `/confirm_oss_upload`：头像直传成功后确认并更新头像字段。

## 主要流程

1. `onLoad()` 读取 `options.uid`。
2. `loadCurrentUserinfo()` 同步当前登录 uid，目标 uid 为空时设置为本人。
3. 调用 `getUserinfo(uid, forceRefresh)` 加载目标用户资料。
4. 如果目标用户存在 `manage_uids`，继续加载管理员资料，用于头像展示。
5. 页面通过 `canManageCurrentUser` 控制编辑入口是否可用。
6. 修改普通字段时统一走 `updateUserinfoField(editDict, successTitle)`。
7. `updateUserinfoField()` 先校验权限，再调用 `/edit_userinfo`，成功后强制刷新资料缓存。
8. 点击头像时调用 `chooseAndUploadImagesWithOss()`，上传成功后刷新用户资料。
9. 管理员设置通过 `user-picker-popup` 返回 uid 列表，前端只保留以 `1` 开头的正式用户 uid，并确保当前登录用户在列表内。
10. 退出登录会清空用户缓存和本地存储，然后 `reLaunch` 到登录页。

## 字段编辑规则

- 昵称：弹窗输入，不能为空，最多 8 个字符。
- 简介：弹窗输入，允许为空。
- 性别：picker 选择，取值 `0`、`1`、`2`。
- 生日：picker 日期，范围 `1000-01-01` 到 `2030-12-31`。
- 去世状态：开关打开时默认使用今天日期，关闭时清空 `deathday`。
- 去世时间：picker 日期，范围 `1000-01-01` 到 `2030-12-31`。
- 管理员：只允许正式用户，当前登录用户必须保留。

## 组件依赖

- `components/user-picker-popup/user-picker-popup.vue`
- 该组件使用 `utils/userCache.js` 读取缓存列表，并通过 `getUserinfoBySelect()` 在必要时按 uid/手机号刷新用户资料；组件不直接手写 `/get_userinfo` 请求。

## 跳转关系

- 退出登录：`/pages/profile/login/login`

## 注意事项

- `displayAvatar` 当前优先使用 `currentUserinfo.avatar`，没有使用 `avatar_display_url`，如果后续头像缓存策略统一，可考虑同步调整。
- 管理员列表保存逻辑要求本人必须保留，和后端 `normalize_manage_uids_for_edit()` 的校验一致。
