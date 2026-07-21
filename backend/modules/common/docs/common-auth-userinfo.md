# common 通用认证与用户资料接口

本文档记录从 profile 模块边界中拆出的通用接口：`/get_token` 和 `/get_userinfo`。这两个接口当前实现位于 `backend/modules/common/router.py`，前端调用路径保持不变。

上传生命周期接口见 `common-upload-lifecycle.md`。

## 接口归属

| 接口 | 当前实现 | 前端入口 | 归属原因 |
| --- | --- | --- | --- |
| `/get_token` | `backend/modules/common/router.py` | `utils/request.js` | 请求层通用 token 刷新能力，所有模块接口都可能触发。 |
| `/get_userinfo` | `backend/modules/common/router.py` | `utils/userCache.js` | 用户资料缓存能力，不属于单一 profile 页面。 |

## `/get_token`

- 触发方式：`utils/request.js` 在接口返回 `401` 时自动调用。
- 请求参数：无 body，使用 `Authorization: Bearer <refresh_token>`。
- 主要步骤：校验 refreshToken；查询 `refresh_tokens`；检查过期时间；确认用户认证仍存在；延长 refreshToken 有效期；生成新的 accessToken。
- 返回重点：`uid`、`access_token`。
- 复用来源：核心查询函数 `get_refresh_token_record()` 当前仍在 `backend/modules/profile/service.py`，因为登录注册和 refreshToken 创建逻辑仍在 profile service 中。

## `/get_userinfo`

- 触发方式：页面不直接调用，统一通过 `utils/userCache.js` 的 `getUserinfo()` 或 `getUserinfoBySelect()` 间接触发。
- 请求参数：`select_type` 为 `uid` 或 `phone`，`select_value` 为对应值。
- 主要步骤：校验 accessToken；校验查询参数；按 uid 或手机号读取用户资料；根据当前登录用户补充管理权限字段。
- 返回重点：格式化后的用户资料对象，包含 `uid`、`nickname`、`avatar`、`birthday`、`deathday`、`manage_uids`、`manage` 等字段。
- 前端约束：业务页面禁止直接手写 `/get_userinfo` 请求，必须通过 `utils/userCache.js`，以保证缓存一致性。

## 相关模块

- `backend/modules/profile/router.py`：仍负责登录、资料编辑、邀请注册、配额和订单等 profile 强相关接口。
- `backend/modules/profile/service.py`：仍提供 refreshToken 查询、用户登录注册等服务函数。
- `utils/request.js`：统一请求、token 自动刷新和登录失效跳转。
- `utils/userCache.js`：用户资料缓存、按 uid/手机号刷新、缓存列表检索。
