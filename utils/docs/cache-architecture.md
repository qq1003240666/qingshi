# 前端缓存架构总览

## 文档目的

当前项目已经形成了一套比较明确的前端请求与缓存分层。

这份文档用于统一说明下面几个文件之间的关系：

- `utils/request.js`
- `utils/userCache.js`
- `utils/orgCache.js`
- `utils/image.js`

核心目标是让后续开发时，大家清楚：

1. 每一层负责什么
2. 每一层不负责什么
3. 页面层应该优先调用哪一层
4. 用户资料、组织资料、头像展示地址是如何串起来的

## 总体分层

当前前端这一套结构，可以理解为三层：

```text
页面 / 组件
    ↓
业务缓存层：userCache.js / orgCache.js
    ↓
请求层：request.js
    ↓
后端接口
```

头像不再单独走本地文件缓存链路，而是在写入 / 读取资料缓存时，由 `image.js` 生成一个可直接展示的 OSS 优化地址：

```text
userCache.js / orgCache.js
    ↓
image.js → getOptimizedAvatarUrl()
    ↓
avatar_display_url（OSS 优化后的远程地址）
```

所以可以把它理解为：

- `request.js` 负责“怎么请求接口”
- `userCache.js` / `orgCache.js` 负责“怎么缓存资料数据”
- `image.js` 负责“头像 / 图片 URL 怎么拼接 OSS 处理参数”

## 各层职责说明

## 1. `utils/request.js`

这是统一请求层。

它负责：

1. 拼接接口完整地址
2. 自动携带 `accessToken`
3. 处理 `401` 自动刷新 `accessToken`
4. 处理 `403` 登录失效
5. 处理 `500` 后端错误提示
6. 统一日志输出
7. 统一接口返回结构

它不负责：

- 缓存用户资料
- 缓存组织资料
- 生成头像展示地址
- 维护页面状态

一句话理解：

`request.js` 解决的是“请求怎么发”的问题。

## 2. `utils/userCache.js`

这是用户资料缓存层。

它负责：

1. 缓存用户资料对象
2. 控制用户缓存过期时间（24 小时）
3. 优先从本地缓存读取用户资料
4. 缓存未命中时调用 `/get_userinfo`
5. 请求成功后回填用户缓存
6. 给用户资料补上 `avatar_display_url`

它不负责：

- 自己直接处理 token 刷新
- 自己重复封装 `uni.request`
- 下载头像文件到本地

一句话理解：

`userCache.js` 解决的是“用户资料怎么优先走缓存”的问题。

## 3. `utils/orgCache.js`

这是组织资料缓存层。

它负责：

1. 缓存组织资料对象
2. 控制组织缓存过期时间（24 小时）
3. 优先从本地缓存读取组织资料
4. 缓存未命中时调用 `/organization/get_org_detail`
5. 请求成功后回填组织缓存
6. 给组织资料补上 `avatar_display_url`

它不负责：

- 自己处理通用请求逻辑
- 自己处理登录态
- 下载头像图片文件到本地

一句话理解：

`orgCache.js` 解决的是“组织资料怎么优先走缓存”的问题。

## 4. `utils/image.js`

这是图片 URL 处理层。

它负责：

1. 给 OSS 图片 URL 拼接处理参数（`x-oss-process`）
2. 提供头像固定优化方法 `getOptimizedAvatarUrl()`（160px、质量 80、webp）
3. 避免对已包含 `x-oss-process=` 的 URL 重复拼接

它不负责：

- 请求接口
- 缓存资料对象
- 管理页面状态

一句话理解：

`image.js` 解决的是“图片 / 头像 URL 怎么变成更合适的展示地址”的问题。

## 用户资料读取链路

页面层如果要拿用户资料，推荐调用：

```js
getUserinfo(uid)
```

完整链路如下：

```text
页面
  ↓
userCache.getUserinfo(uid)
  ↓
先查本地 userCache
  ↓
命中则直接返回
  ↓
未命中则调用 request.js -> /get_userinfo
  ↓
返回用户资料后写入 userCache
  ↓
用 getOptimizedAvatarUrl() 生成 avatar_display_url
  ↓
返回给页面
```

也就是说：

- 页面不应该直接优先请求 `/get_userinfo`
- 页面应该优先通过 `userCache.js` 获取用户资料

## 组织资料读取链路

页面层如果要拿组织资料，推荐调用：

```js
getOrgInfo(org_id)
```

完整链路如下：

```text
页面
  ↓
orgCache.getOrgInfo(org_id)
  ↓
先查本地 orgCache
  ↓
命中则直接返回
  ↓
未命中则调用 request.js -> /organization/get_org_detail
  ↓
返回组织资料后写入 orgCache
  ↓
用 getOptimizedAvatarUrl() 生成 avatar_display_url
  ↓
返回给页面
```

所以：

- 页面不应该重复散写 `/organization/get_org_detail`
- 页面应该优先通过 `orgCache.js` 获取组织资料

## 头像显示链路

不管是用户资料还是组织资料，头像处理流程都是一致的：

```text
原始头像 URL（avatar / avatar_url）
  ↓
getOptimizedAvatarUrl()
  ↓
avatar_display_url
  ↓
页面 image 组件直接使用
```

特点：

- 直接使用 OSS 远程优化地址，不再下载到本地文件系统
- H5 与小程序行为一致，不区分平台
- 页面统一使用 `avatar_display_url`，不要直接使用原始 `avatar`

## 页面层正确接入方式

## 用户资料场景

推荐这样写：

```js
import { getUserinfo } from '@/utils/userCache'

const userInfo = await getUserinfo(uid)
if (!userInfo.uid) {
	return
}
```

页面展示头像时：

```js
userInfo.avatar_display_url
```

## 组织资料场景

推荐这样写：

```js
import { getOrgInfo } from '@/utils/orgCache'

const orgInfo = await getOrgInfo(org_id)
if (!orgInfo.org_id) {
	return
}
```

页面展示头像时：

```js
orgInfo.avatar_display_url
```

## 页面层不推荐的写法

以下写法后续应尽量避免：

### 1. 页面里直接写 `uni.request`

不推荐：

```js
uni.request({ ... })
```

应该统一走：

```js
httpRequest(...)
```

### 2. 页面里直接重复请求用户资料

不推荐：

```js
httpRequest('/get_userinfo', ...)
```

如果是拿用户资料，优先走：

```js
getUserinfo(...)
```

### 3. 页面里直接重复请求组织资料

不推荐：

```js
httpRequest('/organization/get_org_detail', ...)
```

如果是拿组织资料，优先走：

```js
getOrgInfo(...)
```

### 4. 页面里直接使用原始头像 URL 作为展示地址

不推荐：

```js
image.src = userInfo.avatar
```

推荐：

```js
image.src = userInfo.avatar_display_url
```

## 什么时候该用哪一层

### 只是在发普通接口请求

用：

```js
httpRequest()
```

### 要获取用户资料

用：

```js
getUserinfo()
getUserinfoBySelect()
```

### 要获取组织资料

用：

```js
getOrgInfo()
```

### 只是在处理头像显示地址

通常不需要页面直接调，优先复用缓存层已经整理好的：

```js
avatar_display_url
```

只有在特殊场景（例如拿到一个不在缓存中的临时头像 URL）下，才直接使用：

```js
getOptimizedAvatarUrl()
```

## 这套分层的价值

采用这套结构后，前端会获得这些好处：

1. 请求逻辑统一，不会每个页面一套 token 处理方式
2. 用户资料和组织资料优先命中缓存，减少重复请求
3. 头像直接使用 OSS 优化地址，减少本地文件缓存与清理成本
4. 页面层代码会更轻，不用重复写缓存和兜底逻辑
5. 后续扩展新业务时，能继续沿用同一套架构

## 推荐开发原则

后续页面和组件开发时，建议统一遵守：

1. 普通接口统一走 `request.js`
2. 用户资料统一走 `userCache.js`
3. 组织资料统一走 `orgCache.js`
4. 页面头像统一用 `avatar_display_url`
5. 不在页面里重复实现缓存、头像地址拼接、token 刷新逻辑

## 结论

当前项目前端已经形成了一套比较清晰的“请求层 + 资料缓存层 + 图片 URL 处理”结构。

它们的分工是：

- `request.js` 负责请求
- `userCache.js` 负责用户资料缓存
- `orgCache.js` 负责组织资料缓存
- `image.js` 负责头像 / 图片的 OSS 展示地址生成

后续开发时，只要按这套分层去接页面和业务逻辑，代码会更统一，也更容易维护。

---

_最后更新：2026-12-04_
