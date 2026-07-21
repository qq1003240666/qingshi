# login 页面逻辑

页面文件：`pages/profile/login/login.vue`

## 页面定位

登录页负责正式账号登录入口。当前根据运行平台展示微信小程序登录或抖音小程序登录，登录前要求用户同意用户协议和隐私政策，登录成功后写入本地登录态并根据资料完整度决定后续跳转。

## 主要 UI 区块

- 品牌展示区：展示应用图标、英文标识和应用名称。
- 平台登录按钮：微信小程序展示“微信小程序一键登录”，抖音小程序展示“抖音小程序一键登录”。
- 平台提示区：非微信/抖音小程序环境下提示需要在对应小程序中打开。
- 协议勾选区：点击整行切换同意状态，可分别跳转用户协议和隐私政策页面。
- 已登录入口：已有登录态时显示“进入生涯首页”。

## 核心状态

- `platform`：当前运行平台，来自 `uni.getSystemInfoSync().uniPlatform`。
- `isAgreed`：是否同意协议，未同意时禁止继续登录。
- `isLoading`：登录请求进行中状态。
- `loadingMode`：区分当前是微信登录还是抖音登录。
- `isRealLogin`：本地是否存在 `myUid`。

## 接口依赖

- `/login/wxlogin`：微信小程序登录，使用 `uni.login()` 返回的 `code`。
- `/login/dylogin`：抖音小程序登录，使用 `uni.login()` 返回的 `code`。
- 用户资料缓存：通过 `utils/userCache.js` 的 `getUserinfo(uid, true)` 预热当前用户缓存；页面不直接调用 `/get_userinfo`。
- `/get_user_storage_quota`：登录后调用 `cacheProfileQuotaInfo()` 预热个人中心配额缓存。
- `/get_token`：由 `httpRequest()` 在 token 过期时自动触发。

## 主要流程

1. `onLoad()` 读取页面参数，处理登录失效提示或 `reset=1` 清理登录态。
2. 读取当前运行平台，决定展示微信、抖音或平台提示。
3. 用户点击登录按钮后，先检查 `isAgreed`。
4. 调用 `uni.login()` 获取平台 code。
5. 调用 `/login/wxlogin` 或 `/login/dylogin`。
6. 登录成功后调用 `setAuthStorage()` 写入 `accessToken`、`refreshToken` 和 `myUid`。
7. 调用 `getUserinfo()` 预热用户资料缓存，并调用 `/get_user_storage_quota` 预热配额缓存。
8. 如果后端返回 `auto_registered`，跳转 `completeProfile` 分步完善资料页。
9. 如果用户资料缺少生日，也跳转 `completeProfile`。
10. 如果返回 `need_profile_completion`，弹窗提示并引导到资料页。
11. 其余情况提示登录成功并进入 `pages/career/career`。

## 跳转关系

- 用户协议：`/pages/profile/login/agreement/agreement?type=user`
- 隐私政策：`/pages/profile/login/agreement/agreement?type=privacy`
- 完善资料：`/pages/profile/completeProfile/completeProfile?uid=<uid>&auto_registered=1`
- 生涯首页：`/pages/career/career`
- 资料页弹窗分流：先 `switchTab` 到生涯页，再 `navigateTo` 到后端返回的资料完善 URL。

## 注意事项

- 登录接口不需要旧 token，调用时传入 `{ needToken: false }`。
- 登录成功后必须先写入登录态，再调用需要 token 的用户资料和配额接口。
- `resetLoginState()` 会清理用户缓存和登录态，仅通过 `reset=1` 参数触发。
