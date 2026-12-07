# userCache 使用说明

## 文档目的

`utils/userCache.js` 是项目统一的用户信息缓存层。

它的目标不是替代后端接口，而是在前端统一处理下面这些逻辑：

1. 用户信息本地缓存
2. 缓存过期控制
3. 从本地缓存读取用户信息
4. 从后端 `/get_userinfo` 获取用户信息
5. 获取成功后自动回填缓存
6. 用户头像显示地址的同步处理和异步预热

项目中所有“获取用户信息”的前端逻辑，原则上都应该优先通过这个文件暴露的方法完成，而不是每个页面自己直接请求 `/get_userinfo`。

## 文件定位

这个文件可以理解为“用户信息读取中间层”。

它位于：

```text
缓存读取 -> userCache -> request.js -> 后端接口
```

也就是说，页面层如果要拿用户资料，应该先问 `userCache`，由它决定：

- 直接返回缓存
- 还是去请求后端

## 与其他缓存文件的关系

`userCache.js` 在当前项目中不是独立存在的，它和下面两个文件配合使用：

- `utils/request.js`：负责统一发请求、处理 token、处理接口返回
- `utils/image.js`：负责把头像 / 图片 URL 拼接成 OSS 优化后的展示地址

职责边界如下：

1. `userCache.js` 负责缓存“用户资料数据”
2. `request.js` 负责请求后端 `/get_userinfo`
3. `image.js` 提供 `getOptimizedAvatarUrl()`，`userCache.js` 用它生成 `avatar_display_url`

也就是说：

- `userCache.js` 不自己直接处理 token 和通用请求逻辑
- `userCache.js` 不做头像本地文件缓存，只生成可直接展示的 OSS 优化地址
- 它只负责把用户资料缓存、头像显示地址和接口读取流程串起来

页面层在使用时，应该优先读取：

- 用户原始头像字段：`avatar`
- 页面展示头像字段：`avatar_display_url`

其中真正用于页面展示的推荐字段是：

```js
avatar_display_url
```

## 依赖关系

`utils/userCache.js` 当前依赖：

- `vue`：使用 `ref` 保存响应式缓存
- `@/config/app`：读取缓存 key 配置
- `./request`：通过 `httpRequest()` 请求后端
- `./image`：通过 `getOptimizedAvatarUrl()` 生成头像展示地址

## 核心数据结构

当前内存缓存定义为：

```js
export const userCache = ref({})
```

每个用户在缓存中的结构大致如下：

```js
{
	"100000000000000001": {
		data: {
			uid: "100000000000000001",
			nickname: "张三",
			avatar: "https://...",
			avatar_display_url: "https://..."
		},
		expireAt: 1760000000000
	}
}
```

说明：

- 最外层 key 是用户 `uid`
- `data` 是用户真实信息
- `expireAt` 是缓存过期时间戳

## 缓存有效期

当前缓存有效期定义在：

```js
const EXPIRE_MS = 24 * 60 * 60 * 1000
```

也就是：

- 单条用户缓存默认有效期为 24 小时

只要超过这个时间，这条缓存就会被视为过期数据。

## 核心方法说明

## 1. `cacheUserinfo(uid, data)`

这个方法是对 `setCache()` 的公开包装，用于手动把用户信息写入缓存。

适用场景：

- 页面已经拿到了某个用户信息，想顺手缓存
- 编辑用户资料成功后，需要把最新用户资料写回缓存
- 某些页面预拉取用户资料后统一缓存

当前写缓存规则：

1. 缓存 key 只允许使用 `uid`
2. 优先使用传入的 `uid`
3. 如果没传，则使用 `data.uid`
4. 如果最终没有有效 `uid`，则不写缓存

这里已经特别收紧过：

- 不再允许拿 `org_id` 之类的其他字段作为用户缓存 key
- 避免把组织数据或异常数据误写进用户缓存

## 2. `loadUserCache()`

这个方法用于从本地 `storage` 中恢复用户缓存。

执行流程：

1. 从 `APP_CONFIG.storageKeys.allUserinfo` 读取本地缓存
2. 如果本地没有有效对象，则清空内存缓存
3. 遍历本地缓存中的每一条数据
4. 过滤掉已过期数据
5. 为未过期数据用 `getOptimizedAvatarUrl()` 重新计算 `avatar_display_url`
6. 把清洗后的数据重新放回内存缓存
7. 再次写回本地 storage

这个方法会在文件加载时自动执行一次。

## 3. `clearUserCache()`

用于清空全部用户缓存。

执行内容：

- 清空内存中的 `userCache.value`
- 删除本地 `allUserinfo` 缓存

适用场景：

- 用户退出登录
- 登录身份切换
- 需要强制清理缓存

## 4. `getCachedUser(uid)`

按 `uid` 获取缓存中的单个用户。

规则：

1. `uid` 为空，返回 `{}`
2. 缓存不存在，返回 `{}`
3. 缓存已过期，返回 `{}`
4. 命中有效缓存，返回 `cacheItem.data`

这个方法只负责读取，不会主动请求后端。

## 5. `getCachedUserList()`

返回当前缓存中所有有效用户数据列表。

常用于：

- 本地成员列表展示
- 本地搜索候选数据
- 调试查看缓存内容

## 6. `searchCachedUsers(keyword, options)`

用于在本地缓存中做模糊搜索。

当前支持：

- 按 `uid` 搜索
- 按 `phone` 搜索
- 按 `nickname` 搜索
- 支持排除指定 uid
- 支持按用户类型过滤

### `includeMode`

支持三种模式：

- `all`：全部用户
- `formal`：仅正式用户
- `tmp`：仅临时用户

当前判断方式是根据 uid 前缀：

- `1` 开头视为正式用户
- `2` 开头视为临时用户

注意：

- `searchCachedUsers()` 是模糊搜索工具
- 它适合搜索场景
- 不适合做严格字段查询

## 7. `getUserinfo(uid, forceRefresh = false)`

这是最核心的按 `uid` 获取用户信息方法。

执行流程：

1. 先规范化 `uid`
2. 如果 `uid` 为空，直接返回 `{}`
3. 如果 `forceRefresh = false`，先读取本地缓存
4. 如果缓存命中，直接返回缓存数据
5. 如果缓存未命中，调用后端 `/get_userinfo`
6. 后端成功返回后，把用户信息写入缓存
7. 返回缓存后的用户信息

调用的后端接口参数为：

```js
{
	select_type: 'uid',
	select_value: safeUid
}
```

当前这里统一通过 `httpRequest()` 发起请求，并关闭了默认错误 toast：

```js
showErrorToast: false
```

原因是：

- 用户缓存层本身不负责页面级提示
- 失败时返回空对象，由页面层或调用方决定如何提示

## 8. `getUserinfoBySelect(selectType, selectValue, forceRefresh = false)`

这是按指定字段获取用户信息的方法。

当前支持流程：

1. 如果 `selectType === 'uid'`，直接复用 `getUserinfo()`
2. 如果不是强制刷新，先尝试从本地缓存做严格字段匹配
3. 缓存命中则直接返回
4. 缓存未命中则请求后端 `/get_userinfo`
5. 成功后写入缓存并返回

这里已经做过一次优化：

- 以前本地命中时，会用 `searchCachedUsers()` 做模糊搜索
- 这样可能出现“按手机号查，却因为昵称包含关键词而误命中”的问题
- 现在改成了严格字段匹配

也就是说：

- 按 `phone` 查，只会精确比对缓存中的 `phone`
- 按 `nickname` 查，只会精确比对缓存中的 `nickname`
- 按其他字段查，也会按该字段做精确匹配

## 头像处理逻辑

用户缓存里只做一步头像处理：写入缓存时同步生成展示地址。

```js
avatar_display_url = avatarSource ? getOptimizedAvatarUrl(avatarSource) : ''
```

其中 `getOptimizedAvatarUrl()` 会拼接 OSS 处理参数：

```text
x-oss-process=image/resize,w_160/quality,q_80/format,webp
```

特点：

- 页面读取缓存时可以直接拿到 `avatar_display_url`
- 不再下载头像到本地文件系统，也不再维护本地头像缓存映射
- H5 与小程序都直接使用 OSS 优化地址，行为一致

## 当前设计原则

`userCache.js` 当前遵循的是“缓存优先，接口兜底”的原则。

也就是：

1. 能从缓存拿到，就不请求后端
2. 缓存没有或者调用方要求强刷，再请求后端
3. 接口成功后立即回填缓存

这套设计适合：

- 用户关系图谱场景
- 族谱成员信息读取
- 成员选择器
- 个人资料展示
- 频繁读取同一个用户资料的页面

## 推荐使用方式

### 按 uid 获取用户

```js
import { getUserinfo } from '@/utils/userCache'

const userInfo = await getUserinfo(uid)
if (!userInfo.uid) {
	return
}
```

### 强制刷新用户信息

```js
const latestUserInfo = await getUserinfo(uid, true)
```

### 按手机号获取用户

```js
import { getUserinfoBySelect } from '@/utils/userCache'

const userInfo = await getUserinfoBySelect('phone', phone)
```

### 搜索缓存中的用户

```js
import { searchCachedUsers } from '@/utils/userCache'

const list = searchCachedUsers(keyword, {
	includeMode: 'formal',
	excludeUids: [currentUid]
})
```

## 页面层使用规范

后续页面开发时，建议统一遵守下面规则：

1. 获取用户资料优先用 `getUserinfo()` 或 `getUserinfoBySelect()`
2. 不要在多个页面里重复直接请求 `/get_userinfo`
3. 修改用户资料成功后，及时调用 `cacheUserinfo()` 回填缓存
4. 退出登录或切换身份时，记得调用 `clearUserCache()`
5. 搜索场景用 `searchCachedUsers()`，严格字段查询不要用模糊搜索代替

## 结论

`utils/userCache.js` 是项目统一的用户信息前端缓存层。

它把“读缓存、查缓存、请求接口、回填缓存、头像处理、过期控制”整合成了一套统一机制。后续所有用户信息相关页面，都应该优先基于这套缓存层开发，而不是重复散写接口请求逻辑。
