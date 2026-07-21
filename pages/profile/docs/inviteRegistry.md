# inviteRegistry 页面逻辑

页面文件：`pages/profile/inviteRegistry/inviteRegistry.vue`

## 页面定位

邀请注册页用于“临时用户替换为正式用户”的场景。管理员为临时成员生成邀请二维码后，被邀请人扫码进入本页，页面校验邀请信息并展示相关家族关系预览；用户同意协议并微信登录后，后端把临时用户数据迁移到新正式账号。

## 主要 UI 区块

- 家族预览轮播：展示被替换临时用户所在家庭中的父母和子女关系。
- 登录按钮：当前只在微信小程序环境显示微信一键登录。
- 协议勾选区：登录前必须同意用户协议和隐私政策。

## 核心状态

- `platform`：当前运行平台。
- `isLoading`：邀请登录请求进行中状态。
- `timer`：登录成功后的延迟跳转定时器。
- `isAgreed`：协议同意状态。
- `uid`：被替换的临时用户 uid。
- `inviteScret`：邀请密钥，变量名沿用旧拼写。
- `registryUserData`：被邀请替换的临时用户摘要。
- `allFamilyData`：家族关系预览列表。

## 接口依赖

- `/validate_tmp_user_replace_invite`：页面加载时校验邀请，并返回临时用户和家族预览。
- `/login/invite_register`：微信登录成功后执行临时用户替换注册。

## 参数兼容

- 新二维码参数：`u` 表示目标 uid，`s` 表示邀请密钥。
- 旧参数：`uid`、`target_uid`、`secret`、`invite_secret`、`invite_scret`。
- 缺少 uid 或密钥时，页面提示并跳回登录页。

## 主要流程

1. `onLoad()` 读取运行平台。
2. 从页面参数中解析目标临时用户 uid 和邀请密钥。
3. 调用 `/validate_tmp_user_replace_invite`，不携带 token。
4. 校验成功后，规范化 `tmp_user` 和 `family_list`，用于轮播展示。
5. 用户勾选协议并点击微信登录。
6. 调用 `uni.login({ provider: 'weixin' })` 获取 code。
7. 调用 `/login/invite_register`，传入 `code`、`secret`、`uid`、`provider=weixin`、`client_platform=mp-weixin`。
8. 注册成功后调用 `setAuthStorage()` 写入登录态。
9. 如果需要完善资料，跳转后端返回的完善资料地址；否则跳转族谱首页。

## 跳转关系

- 参数缺失：`/pages/profile/login/login?showToastTitle=邀请用户信息缺失跳转登录页`
- 用户协议：`/pages/profile/login/agreement/agreement?type=user`
- 隐私政策：`/pages/profile/login/agreement/agreement?type=privacy`
- 注册后完善资料：后端返回的 `auto_register_redirect_url` 或 `profile_completion_redirect_url`
- 注册完成首页：`/pages/index/index`

## 注意事项

- 当前页面只实现微信小程序登录按钮，抖音邀请注册虽然后端支持，但前端没有展示抖音按钮。
- `inviteScret` 为旧拼写，文档保留原名以便和代码对应。
- 页面没有在销毁时清理 `timer`，如果后续频繁进入退出可考虑补充清理逻辑。
