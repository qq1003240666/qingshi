# 前端缓存架构总览

## 文档目的

当前项目已经形成了一套比较明确的前端请求与缓存分层。

这份文档用于统一说明下面几个文件之间的关系：

- `utils/request.js`
- `utils/userCache.js`
- `utils/orgCache.js`
- `utils/avatarCache.js`

核心目标是让后续开发时，大家清楚：

1. 每一层负责什么
2. 每一层不负责什么
3. 页面层应该优先调用哪一层
4. 用户资料、组织资料、头像图片是如何串起来的

## 总体分层

当前前端这一套结构，可以理解为四层：

```text
页面 / 组件
    ↓
业务缓存层：userCache.js / orgCache.js
    ↓
请求层：request.js
    ↓
后端接口
```

同时头像又额外走一条并行的资源缓存链路：

```text
userCache.js / orgCache.js
    ↓
avatarCache.js
    ↓
本地头像缓存 / 远程头像 URL
```

所以可以把它理解为：

- `request.js` 负责“怎么请求接口”
- `userCache.js` / `orgCache.js` 负责“怎么缓存资料数据”
- `avatarCache.js` 负责“怎么缓存头像文件”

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
- 缓存头像文件
- 维护页面状态

一句话理解：

`request.js` 解决的是“请求怎么发”的问题。

## 2. `utils/userCache.js`

这是用户资料缓存层。

它负责：

1. 缓存用户资料对象
2. 控制用户缓存过期时间
3. 优先从本地缓存读取用户资料
4. 缓存未命中时调用 `/get_userinfo`
5. 请求成功后回填用户缓存
6. 给用户资料补上 `avatar_display_url`

它不负责：

- 自己直接处理 token 刷新
- 自己重复封装 `uni.request`
- 自己下载头像文件到本地

一句话理解：

`userCache.js` 解决的是“用户资料怎么优先走缓存”的问题。

## 3. `utils/orgCache.js`

这是组织资料缓存层。

它负责：

1. 缓存组织资料对象
2. 控制组织缓存过期时间
3. 优先从本地缓存读取组织资料
4. 缓存未命中时调用 `/organization/get_org_detail`
5. 请求成功后回填组织缓存
6. 给组织资料补上 `avatar_display_url`

它不负责：

- 自己处理通用请求逻辑
- 自己处理登录态
- 自己下载头像图片文件

一句话理解：

`orgCache.js` 解决的是“组织资料怎么优先走缓存”的问题。

## 4. `utils/avatarCache.js`

这是头像文件缓存层。

它负责：

1. 把远程头像 URL 转成页面可展示地址
2. 下载头像到本地文件系统
3. 把头像本地路径缓存到 storage
4. 管理头像缓存过期时间
5. 管理头像缓存最大数量
6. 避免同一头像并发重复下载

它不负责：

- 请求用户资料接口
- 请求组织资料接口
- 判断用户资料或组织资料是否过期

一句话理解：

`avatarCache.js` 解决的是“头像图片怎么减少重复请求”的问题。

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
同步生成 avatar_display_url
  ↓
异步调用 avatarCache 缓存头像文件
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
同步生成 avatar_display_url
  ↓
异步调用 avatarCache 缓存头像文件
```

所以：

- 页面不应该重复散写 `/organization/get_org_detail`
- 页面应该优先通过 `orgCache.js` 获取组织资料

## 头像显示链路

不管是用户资料还是组织资料，头像处理流程都是一致的。

当缓存层拿到资料数据后，会分两步处理头像：

### 第一步：同步生成可显示地址

调用：

```js
getAvatarDisplayUrlSync(avatar)
```

作用：

- 让页面立刻有头像可显示
- 如果本地已缓存头像文件，就直接使用本地路径
- 如果还没缓存，就先用优化后的远程 URL

### 第二步：异步缓存头像文件

调用：

```js
await cacheAvatarUrl(avatar)
```

作用：

- 把远程头像下载并缓存到本地
- 拿到本地路径后更新 `avatar_display_url`

所以页面层真正推荐使用的是：

```js
avatar_display_url
```

而不是直接使用原始 `avatar`。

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

可以按下面这个规则判断。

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

只有在特殊场景下，才直接使用：

```js
getAvatarDisplayUrlSync()
cacheAvatarUrl()
```

## 这套分层的价值

采用这套结构后，前端会获得这些好处：

1. 请求逻辑统一，不会每个页面一套 token 处理方式
2. 用户资料和组织资料优先命中缓存，减少重复请求
3. 头像图片优先走本地缓存，减少重复加载
4. 页面层代码会更轻，不用重复写缓存和兜底逻辑
5. 后续扩展新业务时，能继续沿用同一套架构

## 推荐开发原则

后续页面和组件开发时，建议统一遵守：

1. 普通接口统一走 `request.js`
2. 用户资料统一走 `userCache.js`
3. 组织资料统一走 `orgCache.js`
4. 页面头像统一用 `avatar_display_url`
5. 不在页面里重复实现缓存、头像下载、token 刷新逻辑

## 结论

当前项目前端已经形成了一套比较清晰的“请求层 + 资料缓存层 + 头像文件缓存层”结构。

它们的分工是：

- `request.js` 负责请求
- `userCache.js` 负责用户资料缓存
- `orgCache.js` 负责组织资料缓存
- `avatarCache.js` 负责头像文件缓存

后续开发时，只要按这套分层去接页面和业务逻辑，代码会更统一，也更容易维护。
