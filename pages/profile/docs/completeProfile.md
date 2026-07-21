# completeProfile 页面逻辑

页面文件：`pages/profile/completeProfile/completeProfile.vue`

## 页面定位

首次登录后的分步完善资料页。页面按头像、名字、性别、生日四步引导用户补齐基础资料，最后保存到后端并进入生涯首页。

## 主要 UI 区块

- 欢迎卡片：说明需要完善基础资料。
- 步骤进度卡：显示头像、名字、性别、生日四个步骤。
- 当前步骤卡：根据 `currentStep.key` 切换头像预览、昵称输入、性别选择或生日选择。
- 底部按钮：支持上一步、下一步和最终提交。

## 核心状态

- `uid`：当前需要完善资料的用户 uid，优先来自页面参数，否则从本地 `myUid` 读取。
- `currentStepIndex`：当前步骤索引。
- `submitting`：最终保存进行中状态。
- `formState.avatarUrl`：已有头像 URL。
- `formState.avatarLocalPath`：新选择的本地头像路径。
- `formState.nickname`：昵称。
- `formState.gender`：性别，当前选项为男 `1`、女 `2`。
- `formState.birthday`：生日。

## 接口依赖

- 用户资料缓存：通过 `utils/userCache.js` 的 `getUserinfo(uid, true)` 加载当前用户资料；页面不直接调用 `/get_userinfo`。
- `/get_oss_upload_signature`：通过 `uploadFilesWithOss()` 上传头像时申请 OSS 签名。
- `/confirm_oss_upload`：头像直传 OSS 成功后确认上传。
- `/edit_userinfo`：保存昵称、性别和生日。

## 主要流程

1. `onLoad()` 解析 `uid`，没有参数时使用本地 `myUid`。
2. 调用 `loadCurrentUserinfo()` 强制刷新当前用户资料。
3. `syncFormFromUserinfo()` 把头像、昵称、性别、生日同步到表单。
4. 头像步骤允许微信小程序用 `open-type="chooseAvatar"`，其他端使用本地图片选择。
5. 昵称步骤校验非空和最多 16 个字符。
6. 生日步骤校验必须选择日期。
7. 点击下一步时，如果不是最后一步，只移动 `currentStepIndex`。
8. 最后一步调用 `submitProfileSetup()`。
9. 如果选择了新头像，先调用 `uploadFilesWithOss()` 上传，业务类型为 `avatar`，归属 uid 为当前用户。
10. 调用 `/edit_userinfo` 保存昵称、性别和生日。
11. 保存成功后重新加载用户资料，提示成功并跳转生涯首页。

## 跳转关系

- 完成后：`/pages/career/career`

## 注意事项

- 头像上传和资料保存是两段式：头像通过上传确认接口自动更新资料字段，昵称/性别/生日通过 `/edit_userinfo` 保存。
- `avatarMaxFileSizeBytes` 为 5MB。
- 当前性别步骤只展示男/女，不展示“未知”，但后端和资料页支持 `0`。
