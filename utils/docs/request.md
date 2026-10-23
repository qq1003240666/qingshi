# 统一请求组件文档

## 文档目的

`utils/request.js` 是项目唯一允许对后端发起请求的公共入口。

本文件用于说明 4 件事：

1. `httpRequest(api, data, options)` 的标准入参
2. 前端如何统一处理 `accessToken`、`refreshToken`
3. 后端接口该如何配合这套请求规范
4. 页面层应该如何正确调用接口

项目中所有页面、组件、工具模块，只要要和后端通信，都必须统一走 `utils/request.js`，不要再直接写 `uni.request`。

## 文件职责

`utils/request.js` 当前承担的职责有：

1. 自动拼接完整请求地址
2. 统一设置默认请求头
3. 按配置决定是否自动携带 `accessToken`
4. 在接口返回 `401` 时自动尝试刷新 `accessToken`
5. 在接口返回 `403` 时清空登录态并跳转登录页
6. 在接口返回 `500` 时按配置决定是否提示后端 `message`
7. 统一输出请求日志和错误日志
8. 统一返回标准结果结构

## 依赖配置

`utils/request.js` 依赖 `config/app.js` 中的以下配置：

- `APP_CONFIG.apiBaseUrl`：接口基础地址
- `APP_CONFIG.requestTimeout`：请求超时时间
- `APP_CONFIG.loginPagePath`：登录页地址
- `APP_CONFIG.storageKeys.accessToken`：本地 `accessToken` 键名
- `APP_CONFIG.storageKeys.refreshToken`：本地 `refreshToken` 键名
- `APP_CONFIG.storageKeys.myUid`：本地 uid 键名

也就是说，请求组件不写死域名、登录页路径和缓存字段，而是统一依赖配置中心。

## 对外暴露的方法

`utils/request.js` 当前对外提供这些方法：

- `httpRequest(api, data, options)`：统一请求入口
- `refreshToken()`：使用 `refreshToken` 刷新 `accessToken`
- `setAuthStorage(authData)`：写入登录态缓存
- `clearAuthStorage()`：清空登录态缓存
- `getRefreshToken()`：读取本地 `refreshToken`
- `getCurrentUid()`：读取本地 uid

## 标准调用方式

统一调用格式：

```js
httpRequest(api, data, options)
```

### `api`

接口路径，只传 path，不传域名。

示例：

```js
'/get_userinfo'
'/edit_userinfo'
'/get_token'
```

最终会由请求组件自动拼接为：

```js
APP_CONFIG.apiBaseUrl + api
```

### `data`

请求体参数，也就是接口 body。

默认值：

```js
{}
```

示例：

```js
{
	select_type: 'uid',
	select_value: '100000000000000001'
}
```

### `options`

请求行为配置。

当前实现里支持的字段如下：

- `method`：请求方法，默认 `POST`
- `needAccessToken`：是否自动携带 `accessToken`，默认 `true`
- `autoRefreshAccessToken`：接口返回 `401` 时是否自动刷新并重试，默认 `true`
- `showServerErrorMessage`：接口返回 `500` 时是否提示后端 `message`，默认 `true`
- `showErrorToast`：是否显示错误提示，默认 `true`
- `header`：自定义请求头，默认 `{}`
- `timeout`：单次请求超时时间（毫秒），不传则使用 `APP_CONFIG.requestTimeout`

当前代码为了兼容旧写法，还兼容：

- `needToken`，等价于 `needAccessToken`
- `autoRefresh`，等价于 `autoRefreshAccessToken`

## 推荐调用示例

### 需要登录态的接口

```js
import { httpRequest } from '@/utils/request'

const result = await httpRequest('/get_userinfo', {
	select_type: 'uid',
	select_value: uid
}, {
	needAccessToken: true,
	autoRefreshAccessToken: true,
	showServerErrorMessage: true
})

if (result.code !== 200) {
	return
}

const userInfo = result.data || {}
```

### 不需要登录态的接口

```js
const result = await httpRequest('/login/wxlogin', {
	code
}, {
	needAccessToken: false,
	autoRefreshAccessToken: false,
	showServerErrorMessage: true
})
```

## 请求执行流程

### 1. 标准化 `options`

请求组件内部会先把 `options` 规范化，补上默认值。

默认行为如下：

- 默认 `POST`
- 默认需要 `accessToken`
- 默认开启 `401` 自动刷新
- 默认开启错误提示
- 默认开启后端 `500 message` 提示

### 2. 组装请求头

默认请求头：

```js
{
	'Content-Type': 'application/json'
}
```

如果 `needAccessToken = true`：

1. 从本地缓存读取 `accessToken`
2. 如果为空，直接清空登录态并跳转登录页
3. 如果存在，自动注入：

```js
Authorization: Bearer accessToken
```

### 3. 输出请求开始日志

请求发起前会记录：

- path
- method
- body
- 时间

### 4. 发起请求

底层统一通过 `uni.request` 请求，并自动附带：

```js
timeout: APP_CONFIG.requestTimeout
```

### 5. 处理 HTTP 层状态码

如果 `response.statusCode !== 200`，表示不是正常业务响应，而是网络层或网关层异常。

此时前端会：

1. 根据 `showErrorToast` 提示 `网络异常`
2. 返回：

```js
{
	code: response.statusCode,
	message: '网络异常',
	data: null
}
```

### 6. 处理业务层状态码

如果 HTTP 状态码是 `200`，则继续读取后端返回体中的 `code`。

#### `code === 200`

请求成功，直接把后端返回结果原样返回给调用方。

#### `code === 401`

表示当前 `accessToken` 失效。

当前前端规则：

1. 如果 `autoRefreshAccessToken = true`，调用 `refreshToken()`
2. 刷新成功后，自动重发原请求一次
3. 重试时会关闭自动刷新，避免死循环

#### `code === 403`

表示 `refreshToken` 也失效，或者当前登录态已经无法继续使用。

当前前端规则：

1. 清空本地登录态
2. 跳转登录页
3. 返回后端响应结果

#### `code === 500`

表示后端业务处理异常。

当前前端规则：

1. 如果 `showErrorToast = true`
2. 并且 `showServerErrorMessage = true`
3. 则弹出后端返回的 `message`
4. 最终把 `responseData` 原样返回给调用方

#### 其他非 `200` 业务码

如果不是 `200 / 401 / 403 / 500`，按普通业务失败处理：

1. 根据 `showErrorToast` 决定是否提示
2. 提示内容优先使用后端 `message`
3. 最终把后端结果返回给调用方

### 7. 处理请求异常

如果请求过程中抛出异常，例如断网、超时、底层请求失败，请求组件会：

1. 输出错误日志
2. 根据 `showErrorToast` 提示 `请求失败，请检查网络`
3. 返回：

```js
{
	code: 500,
	message: '请求失败',
	data: null
}
```

## refreshToken 刷新规则

`refreshToken()` 是 `httpRequest()` 内部使用的刷新方法，刷新路径固定为 `/get_token`。

执行流程如下：

1. 从本地读取 `refreshToken`
2. 如果为空，直接返回 `403`
3. 将 `refreshToken` 放到请求头中：`Authorization: Bearer refreshToken`
4. 请求后端 `/get_token`
5. 如果业务码为 `200`，用返回结果更新本地 `accessToken`
6. 如果业务码为 `403`，说明必须重新登录
7. 如果网络失败或接口异常，返回错误结果

注意：

- 后端刷新成功通常只返回新的 `access_token` 和 `uid`，不下发新的 `refresh_token`
- 前端刷新成功时调用 `setAuthStorage`：服务端返回什么就更新什么，未返回的项保留本地原值

## 前后端统一状态码约定

这是当前项目请求体系的核心规则。

| 业务 code | 含义 | 前端行为 |
| --- | --- | --- |
| `200` | 请求成功 | 直接返回数据 |
| `401` | `accessToken` 已过期 | 自动使用 `refreshToken` 刷新并重试 |
| `403` | `refreshToken` 已过期或登录态彻底失效 | 清空登录态并重新登录 |
| `500` | 后端业务报错 | 可按 `message` 对用户提示 |

额外说明：

- HTTP `statusCode` 和业务 `code` 不是同一个概念
- 页面层不能只判断 HTTP 是否为 `200`
- 页面层必须优先判断后端返回体中的 `code`

## 后端接口鉴权分类

每个后端接口都必须先明确自己属于下面两类中的哪一类。

### 第 1 类：不需要 `accessToken`

这类接口不依赖当前登录用户身份。

规则如下：

1. 前端调用传 `needAccessToken: false`
2. 后端接口开头不校验 JWT
3. 不执行 `verify_jwt_token`
4. 不从 token 解析当前请求用户 uid

适用场景：

- 登录接口
- 注册接口
- 开放校验接口
- 与当前登录用户无关的公共接口

### 第 2 类：需要校验当前是谁发起请求

这类接口依赖当前登录用户身份。

规则如下：

1. 前端统一自动携带 `Authorization: Bearer accessToken`
2. 后端必须校验 JWT
3. 必须执行 `verify_jwt_token`
4. 必须从 header 中取出 `accessToken`
5. 必须把 `accessToken` 解析成当前请求用户 uid
6. 后续权限判断统一以这个 uid 为准

关键约束：

- 业务要操作的目标 uid 可以来自 body
- 当前请求发起人的 uid 不能信任 body
- 当前请求发起人的 uid 必须来自 token 解析结果

适用场景：

- 获取当前用户信息
- 修改用户资料
- 获取我的文件
- 上传文件
- 删除文件
- 任何需要权限判断的私有接口

## 前后端协作规范

### 前端必须遵守

1. 所有接口统一走 `httpRequest()`
2. 不在页面里直接写 `uni.request`
3. 不在页面里手动拼接 `Authorization`
4. 不在页面里单独处理 `401` 刷新和 `403` 登录失效
5. 页面层统一通过 `result.code` 判断成功失败

### 后端必须遵守

1. 每个接口先确定是否需要当前登录用户身份
2. 不需要身份的接口，不调用 `verify_jwt_token`
3. 需要身份的接口，统一先校验 token 再执行业务逻辑
4. 当前请求用户 uid 必须来自 token 解析结果
5. 业务需要操作的目标 uid 可以来自 body，但权限判断必须基于 token 中的 uid

## 对照当前实现的后端说明

当前项目里，和刷新逻辑直接相关的代码可以对照：

- `utils/request.js`
- `backend/modules/profile/router.py`
- `backend/utils/jwt_utils.py`

其中：

- `/get_token` 刷新路由在 `backend/modules/profile/router.py`
- `Token 已过期 -> 401` 的逻辑在 `backend/utils/jwt_utils.py`
- `Token 无效 -> 403` 的逻辑也在 `backend/utils/jwt_utils.py`

这和前端请求组件里的 `401 -> 刷新 accessToken`、`403 -> 重新登录` 是一致的。

## 结论

`utils/request.js` 不是简单的网络请求封装，而是整个项目前端接口通信、登录态管理、token 刷新、错误提示和统一返回结构的公共网关。

后续所有页面和模块都必须严格按这份文档接入和使用。
