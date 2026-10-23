# avatarCache 使用说明

## 文档目的

`utils/avatarCache.js` 是项目统一的头像图片缓存层。

它的职责不是缓存用户资料或组织资料本身，而是专门缓存“头像图片文件”。

这层缓存主要用于解决一个问题：

- 用户资料、组织资料里通常保存的是远程头像 URL
- 如果页面每次都直接请求远程头像，会重复走网络
- 所以需要把头像下载并缓存到本地，后续优先使用本地路径显示

项目中的 `userCache.js` 和 `orgCache.js` 都会依赖它来处理头像显示地址。

## 文件定位

这个文件在整个数据读取链路中的位置大致是：

```text
userCache / orgCache -> avatarCache -> 本地头像缓存 / 远程头像 URL
```

也就是说：

- `userCache` 和 `orgCache` 负责缓存资料数据
- `avatarCache` 负责缓存头像文件本身

最终页面层通常不直接使用原始 `avatar`，而是优先使用：

```js
avatar_display_url
```

## 与 userCache / orgCache 的职责边界

`avatarCache.js` 和 `userCache.js`、`orgCache.js` 的职责是分开的。

三者关系可以理解为：

1. `userCache.js` 负责缓存用户资料
2. `orgCache.js` 负责缓存组织资料
3. `avatarCache.js` 负责缓存头像图片文件

因此：

- `avatarCache.js` 不负责请求用户资料或组织资料
- `avatarCache.js` 不负责决定当前用户或组织缓存是否过期
- `avatarCache.js` 只负责把头像 URL 转换为更适合页面展示的地址

通常调用顺序是：

1. `userCache.js` / `orgCache.js` 拿到资料数据
2. 先同步调用 `getAvatarDisplayUrlSync()` 生成初始展示地址
3. 再异步调用 `cacheAvatarUrl()` 下载头像并更新展示地址

所以页面层一般不需要直接操心头像下载逻辑，而是优先消费缓存层已经整理好的：

```js
avatar_display_url
```

## 核心目标

`avatarCache.js` 当前主要完成这些事情：

1. 把头像远程 URL 映射为本地可显示路径
2. 把头像缓存信息持久化到 storage
3. 维护头像缓存的过期时间
4. 限制头像缓存总数量
5. 清理过期和超量头像缓存
6. 避免同一头像被并发重复下载

## 依赖关系

当前文件依赖：

- `@/config/app`：读取头像缓存 storage key
- `./image`：通过 `getOptimizedAvatarUrl()` 生成优化后的头像地址

## 核心常量

当前头像缓存策略由两个常量控制：

```js
const EXPIRE_MS = 7 * 24 * 60 * 60 * 1000
const MAX_CACHE_COUNT = 80
```

含义：

- 单条头像缓存默认有效期是 7 天
- 本地最多保留 80 条头像缓存记录

## 缓存结构

内存中的 `avatarCacheMap` 结构大致如下：

```js
{
	"https://xxx/avatar.png": {
		localPath: "wxfile://...",
		updatedAt: 1760000000000,
		expireAt: 1760600000000
	}
}
```

字段说明：

- key：原始远程头像 URL
- `localPath`：本地可显示文件路径
- `updatedAt`：最近一次写入或命中缓存的时间
- `expireAt`：缓存过期时间

## 本地存储 key

头像缓存写入的 storage key 来自：

```js
APP_CONFIG.storageKeys.avatarImageCache
```

如果配置中没有定义，则默认使用：

```js
avatarImageCache
```

## 核心方法说明

## 1. `getAvatarDisplayUrlSync(url)`

这是头像显示的同步入口。

调用场景：

- `userCache.js` 写用户缓存时
- `orgCache.js` 写组织缓存时
- 页面希望立即拿到一个可显示头像地址时

执行逻辑：

1. 标准化 URL
2. 如果 URL 为空，返回空字符串
3. 查本地头像缓存
4. 如果本地已有缓存文件，直接返回本地路径
5. 如果没有本地缓存，返回优化后的远程 URL

也就是说，这个方法的特点是：

- 立刻可用
- 不会触发下载等待
- 优先本地，兜底远程

## 2. `cacheAvatarUrl(url)`

这是头像缓存的异步入口。

它的作用是把远程头像真正下载并缓存到本地。

执行逻辑：

1. 如果 URL 为空，返回空字符串
2. 如果不是远程 URL，直接返回原值
3. 如果本地缓存已存在，直接返回本地路径
4. 如果是 H5 平台，直接返回优化后的远程 URL
5. 如果是非 H5 平台，则执行下载、保存、本地缓存写入

## 远程地址判断规则

当前通过：

```js
/^https?:\/\//i
```

判断一个头像地址是不是远程 URL。

因此：

- `http://...`
- `https://...`

会被视为远程头像地址。

其他本地路径、临时路径、文件路径则不会再次下载。

## 非 H5 平台的缓存流程

在非 H5 平台，`cacheAvatarUrl()` 会按下面流程执行：

1. 先检查当前 URL 是否已有下载任务
2. 如果有，则直接复用该 Promise
3. 如果没有，则开始下载头像
4. 下载成功后调用 `uni.saveFile()` 保存到本地
5. 保存成功后，把 URL 和本地路径写入缓存
6. 执行 `pruneAvatarCache()` 清理过期和超量缓存
7. 最终返回本地保存路径

这就是“后续页面不再反复请求远程头像 URL”的关键所在。

## 并发去重机制

当前文件使用：

```js
const pendingTaskMap = {}
```

来避免同一头像 URL 被重复下载。

逻辑是：

- 如果某个 URL 已经在下载中
- 后续相同 URL 的请求不会再次发起下载
- 而是直接复用同一个 Promise

这样可以避免：

- 成员列表里同一个头像同时多次渲染
- 导致瞬间发起多次相同下载请求

## 缓存过期与淘汰规则

头像缓存有两种失效机制：

### 1. 时间过期

只要：

```js
Date.now() >= expireAt
```

就会被视为已过期。

### 2. 数量淘汰

如果有效缓存数量超过 `MAX_CACHE_COUNT`，会按 `updatedAt` 倒序排序，只保留最近使用的 80 条。

## updatedAt 规则

当前已经做过一次优化：

- 以前只有写入缓存时才更新 `updatedAt`
- 现在只要命中缓存，也会刷新 `updatedAt`

这样淘汰策略会更接近“最近使用优先保留”，而不是单纯按最早写入淘汰。

也就是说：

- 经常被页面使用的头像更不容易被清掉
- 长时间没人用的头像更容易被淘汰

## pruneAvatarCache() 的行为

这个方法会做两类清理：

1. 删除过期缓存
2. 删除超出最大数量限制的旧缓存

如果是在非 H5 平台，除了删除缓存映射，还会额外调用：

```js
uni.removeSavedFile({ filePath: localPath })
```

把本地保存的头像文件也一并清理掉。

## 和 userCache / orgCache 的协作关系

### 第一步：同步生成头像显示地址

`userCache.js` 和 `orgCache.js` 在写资料缓存时，会先调用：

```js
getAvatarDisplayUrlSync(avatarSource)
```

把结果写进：

```js
avatar_display_url
```

这样页面可以立即显示头像。

### 第二步：异步下载头像到本地

之后两个缓存层还会调用：

```js
await cacheAvatarUrl(avatarSource)
```

如果下载成功并拿到本地文件路径，就会再次更新：

```js
avatar_display_url
```

所以整体效果是：

1. 先快速显示
2. 再异步优化为本地缓存头像
3. 后续页面优先走本地文件路径

## H5 和非 H5 的差异

### H5

- 不走 `uni.saveFile()`
- 不做真正的本地文件缓存
- 主要返回优化后的远程 URL

### 非 H5

- 会下载头像
- 会保存头像到本地文件系统
- 会把本地路径持久化到 storage

## 推荐使用方式

### 立即拿头像显示地址

```js
import { getAvatarDisplayUrlSync } from '@/utils/avatarCache'

const avatar_display_url = getAvatarDisplayUrlSync(avatar)
```

### 异步缓存头像

```js
import { cacheAvatarUrl } from '@/utils/avatarCache'

const local_avatar_path = await cacheAvatarUrl(avatar)
```

## 使用规范

后续开发时建议遵守：

1. 页面层优先使用 `avatar_display_url` 显示头像
2. 不要在页面里自己重复写头像下载逻辑
3. 用户资料和组织资料统一通过 `userCache`、`orgCache` 间接使用头像缓存
4. 不要把头像缓存逻辑散落在各个组件中重复实现

## 结论

`utils/avatarCache.js` 是项目统一的头像文件缓存层。

它和 `userCache.js`、`orgCache.js` 配合后，可以把远程头像 URL 转换为更稳定的本地显示路径，减少重复网络请求，提高头像加载效率，并控制本地缓存的生命周期和容量。
