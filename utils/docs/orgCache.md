# orgCache 使用说明

## 文档目的

`utils/orgCache.js` 是项目统一的组织信息缓存层。

它的职责和 `userCache.js` 类似，都是把“优先读缓存、缓存失效再请求后端、请求成功后回填缓存”这一套逻辑收敛到同一个入口里，避免页面层重复散写。

当前它主要负责：

1. 组织信息本地缓存
2. 缓存过期控制
3. 从本地缓存读取组织资料
4. 从后端获取组织详情
5. 成功后自动写回缓存
6. 组织头像显示地址的同步处理和异步预热

## 文件定位

`orgCache.js` 可以理解为“组织信息读取中间层”。

页面层如果要读取组织资料，推荐走这条链路：

```text
页面/组件 -> orgCache -> request.js -> 后端接口
```

这样页面不用自己关心：

- 本地有没有缓存
- 缓存是否过期
- 头像显示地址怎么处理
- 请求成功后怎么回填缓存

## 与其他缓存文件的关系

`orgCache.js` 也属于当前项目前端缓存体系的一部分，它和下面两个文件配合工作：

- `utils/request.js`：负责统一请求后端组织详情接口
- `utils/image.js`：负责把头像 / 图片 URL 拼接成 OSS 优化后的展示地址

职责边界如下：

1. `orgCache.js` 负责缓存“组织资料数据”
2. `request.js` 负责请求 `/organization/get_org_detail`
3. `image.js` 提供 `getOptimizedAvatarUrl()`，`orgCache.js` 用它生成 `avatar_display_url`

也就是说：

- `orgCache.js` 不重复处理请求鉴权、401 刷新、403 跳登录
- `orgCache.js` 不做头像本地文件缓存，只生成可直接展示的 OSS 优化地址
- 它的核心职责是统一缓存组织资料，并把头像显示地址整合进组织资料对象

页面层在读取组织资料时，推荐优先使用：

```js
avatar_display_url
```

而不是直接每次使用原始远程头像 URL。

## 依赖关系

当前文件依赖：

- `vue`：使用 `ref` 保存响应式缓存
- `@/config/app`：读取本地缓存 key
- `./request`：统一请求后端接口
- `./image`：通过 `getOptimizedAvatarUrl()` 生成头像展示地址

## 核心数据结构

当前内存缓存定义为：

```js
export const orgCache = ref({})
```

缓存中的每条组织信息结构大致如下：

```js
{
	"org_xxx": {
		data: {
			org_id: "org_xxx",
			org_name: "某某组织",
			avatar: "https://...",
			avatar_display_url: "https://...",
			introduction: "...",
			manage_uids: []
		},
		expireAt: 1760000000000
	}
}
```

说明：

- 最外层 key 是 `org_id`
- `data` 是组织真实资料
- `expireAt` 是缓存过期时间戳

## 缓存有效期

当前缓存有效期为：

```js
const EXPIRE_MS = 24 * 60 * 60 * 1000
```

也就是组织缓存默认有效 24 小时。

## 当前缓存 key 规则

组织缓存只允许使用合法的 `org_id` 作为缓存 key。

当前合法规则是：

- 必须是字符串
- 去除空白后必须以 `org_` 开头

如果不是合法 `org_id`，则不会写入缓存，也不会作为有效缓存命中。

## 核心方法说明

## 1. `cacheOrgInfo(org_id, data)`

用于手动写入组织缓存。

适用场景：

- 页面已经拿到组织详情，想手动回填缓存
- 组织资料编辑成功后，需要立即更新本地缓存
- 某些页面预拉取组织信息后统一缓存

当前写入规则：

1. 优先使用传入的 `org_id`
2. 如果返回数据中已有 `org_id`，则会一并标准化
3. 只要最终没有合法 `org_id`，就不会写入缓存

这里已经补了一层兜底：

- 即使后端返回数据里暂时漏了 `org_id`
- 只要调用方传入了合法 `org_id`
- 仍然可以完成缓存写入

这样可以避免“请求时明明知道组织 id，但因为返回结构缺字段导致缓存失败”的问题。

## 2. `loadOrgCache()`

用于从本地 storage 恢复组织缓存。

执行流程：

1. 从 `APP_CONFIG.storageKeys.allOrginfo` 读取本地缓存
2. 如果本地数据无效，则清空内存缓存
3. 遍历每条本地缓存
4. 过滤掉已过期的数据
5. 对未过期数据重新做组织资料标准化
6. 用 `getOptimizedAvatarUrl()` 重新生成 `avatar_display_url`
7. 把清洗后的结果重新写回内存和本地 storage

这个方法会在模块加载时自动执行一次。

## 3. `clearOrgCache()`

清空全部组织缓存。

执行内容：

- 清空 `orgCache.value`
- 删除本地组织缓存 storage

适用场景：

- 用户退出登录
- 切换组织上下文
- 需要强制刷新组织数据

## 4. `getCachedOrgInfo(org_id)`

按 `org_id` 读取缓存中的组织信息。

规则：

1. `org_id` 不合法，返回 `{}`
2. 缓存不存在，返回 `{}`
3. 缓存已过期，返回 `{}`
4. 命中有效缓存，返回 `cacheItem.data`

这个方法只读缓存，不会请求后端。

## 5. `getCachedOrgList()`

返回当前缓存中的全部组织资料列表。

常用于：

- 组织列表展示
- 组织选择器
- 调试查看缓存内容

## 6. `getOrgInfo(org_id, forceRefresh = false)`

这是最核心的按 `org_id` 获取组织信息方法。

执行流程：

1. 标准化 `org_id`
2. 如果 `org_id` 非法，直接返回 `{}`
3. 如果 `forceRefresh = false`，优先读取本地缓存
4. 缓存命中则直接返回
5. 缓存未命中时，请求后端 `/organization/get_org_detail`
6. 请求成功后，将组织资料写回缓存
7. 返回缓存后的组织信息

当前请求方式：

```js
httpRequest('/organization/get_org_detail', { org_id: safeOrgId }, { showErrorToast: false })
```

这里关闭默认错误 toast 的原因和 `userCache.js` 一样：

- 缓存层只负责拿数据
- 页面提示交给具体调用方决定

## 组织资料标准化逻辑

`normalizeOrgProfile()` 会对组织资料做统一清洗，主要包括：

- 标准化 `org_id`
- 补默认 `org_name`
- 统一头像字段
- 生成 `avatar_display_url`
- 标准化 `introduction`
- 保证 `label` 一定是字符串数组
- 保证 `manage_uids` 一定是字符串数组
- 保证 `tag_options` 一定是字符串数组

这样页面层拿到的组织数据结构会更稳定，不用每个页面再各自兜底。

## 头像处理逻辑

和用户缓存一样，组织头像也做了两层处理。

写缓存时通过：

```js
avatar_display_url = avatarSource ? getOptimizedAvatarUrl(avatarSource) : ''
```

直接生成 `avatar_display_url`，页面展示头像时统一使用该字段。

`getOptimizedAvatarUrl()` 会拼接 OSS 处理参数：

```text
x-oss-process=image/resize,w_160/quality,q_80/format,webp
```

不再下载头像到本地文件系统，也不再维护本地头像缓存映射。

## 当前设计原则

`orgCache.js` 当前遵循的原则是：

1. 缓存优先
2. 接口兜底
3. 接口成功立即回填缓存
4. 统一标准化返回结构

这适合的场景包括：

- 组织主页展示
- 组织选择器
- 上传、管理、资料编辑等需要频繁读取组织资料的页面

## 推荐使用方式

### 获取组织详情

```js
import { getOrgInfo } from '@/utils/orgCache'

const orgInfo = await getOrgInfo(org_id)
if (!orgInfo.org_id) {
	return
}
```

### 强制刷新组织详情

```js
const latestOrgInfo = await getOrgInfo(org_id, true)
```

### 手动回填组织缓存

```js
import { cacheOrgInfo } from '@/utils/orgCache'

cacheOrgInfo(org_id, orgProfile)
```

## 页面层使用规范

后续页面开发时，建议统一遵守：

1. 获取组织资料优先使用 `getOrgInfo()`
2. 不要在多个页面里重复直接请求 `/organization/get_org_detail`
3. 编辑组织资料成功后，记得调用 `cacheOrgInfo()` 回填缓存
4. 切换组织上下文或退出登录时，按需要调用 `clearOrgCache()`
5. 页面层不要重复做组织数据清洗，优先使用缓存层标准化后的结果

## 结论

`utils/orgCache.js` 是项目统一的组织信息前端缓存层。

它把组织资料的“本地缓存、过期控制、接口兜底、数据标准化、头像处理”统一封装起来，后续所有组织相关页面都应该优先通过它来读取组织信息。
