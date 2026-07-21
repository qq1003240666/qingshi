# career2 迁移分析

## 文档目的

本文件用于在迁移 `pages/career/oldcareer/career2.vue` 到 `pages/career/career.vue` 之前，先明确三件事：

1. 页面生命周期的执行顺序
2. 页面内部由哪些模块组成
3. 页面依赖哪些后端接口和前端公共能力

## 结论先看

`career2.vue` 不是一个单纯的展示页，而是一个“生涯主页聚合页”。

它同时承担了：

- 人物资料展示
- 生涯事件拉取
- 时间轴计算
- 日历视图
- 当前时间事件列表
- 分享列表与分享详情弹层
- 启动海报弹层
- 新增事件入口

因此迁移到 `career.vue` 时，不建议整页原样平移，建议先按模块拆开，再逐步接入。

## 一、onLoad 和 onShow 的加载顺序

## 1. 当前实际生命周期入口

`career2.vue` 的页面生命周期入口有 4 个：

- `onLoad`
- `onShow`
- `onPullDownRefresh`
- `onUnload`

其中真正影响首屏数据的，是 `onLoad` 和 `onShow`。

## 2. onLoad 执行顺序

`onLoad` 位于 `pages/career/oldcareer/career2.vue:1128`。

执行顺序如下：

1. `registerCareerEventListeners()`
2. `initializeCareerPage(options)`

而 `initializeCareerPage()` 的执行顺序是：

1. 保存 `loadOptions`
2. `resolveTargetInfo(loadOptions)`
3. `pageReady = true`
4. `loadCareerPage()`

再往下，`loadCareerPage()` 在 `pages/career/oldcareer/useCareerPageLoader.js:165`，执行顺序是：

1. 进入 `loading` 状态，清空错误和旧事件列表
2. `loadRawCharacter()` 拉取当前目标人物资料
3. `loadCareerList()` 请求生涯列表
4. `loadCareerEvents(careerList)` 批量请求事件详情
5. 执行 `afterLoad()` 回调

这里 `afterLoad()` 是在 `career2.vue` 里传进去的，内容是：

1. 清空 `processedPhaseExperiences`
2. 清空 `nearestExperiences`
3. `initTimeline()`

而 `initTimeline()` 又会继续执行：

1. `initCharacterInfo()`
2. `nextTick()`
3. `syncTimelineViewportWidth()`
4. `scrollToTargetYear(currentLeftYear, currentLeftMonth)`
5. `calculateNearestExperiences()`

也就是说，`onLoad` 的完整首屏链路其实是：

```text
onLoad
-> 注册事件监听
-> 解析查看对象
-> 拉人物资料
-> 拉生涯列表
-> 拉事件详情
-> 初始化人物时间范围
-> 初始化时间轴位置
-> 计算当前附近事件
```

## 3. onShow 执行顺序

`onShow` 位于 `pages/career/oldcareer/career2.vue:1133`。

它不是重新完整拉取页面，而是分两种情况处理。

### 情况 A：登录身份变化

执行顺序：

1. 读取旧的 `currentMyUid`
2. 读取 storage 中最新的 `myUid`
3. 如果两者不同，直接重新执行 `initializeCareerPage(loadOptions)`
4. 整个页面按首屏初始化流程重跑一次

这条路径本质上是“登录态切换后整页重载”。

### 情况 B：登录身份没变

执行顺序：

1. `syncRawCharacterFromUserCache()`
2. 如果缓存里没有对应用户资料，直接返回，不做额外刷新
3. 先保存当前时间轴位置：`currentLeftYear`、`currentLeftMonth`、`currentDate`、`nearest5YearScale`、`scrollLeftValue`
4. `initCharacterInfo()` 重新计算人物资料和时间范围
5. 再把刚才保存的时间轴位置恢复回去
6. `nextTick()`
7. `syncTimelineViewportWidth()`
8. 如果之前已有滚动位置，则 `scrollToTargetYear(...)`
9. `processPhaseExperiences()`
10. `calculateNearestExperiences()`

这条路径本质上是“回到页面后，根据本地用户缓存做轻量刷新，并尽量保留当前浏览位置”。

## 4. 首次进入时 onLoad / onShow 的关系

uni-app 首次进入页面时，通常会先触发 `onLoad`，随后触发 `onShow`。

但这个页面有一个迁移时必须注意的细节：

- `pageReady` 在 `initializeCareerPage()` 里，是在 `loadCareerPage()` 开始前就被设为 `true`
- 这意味着首屏首次 `onShow` 到来时，理论上可能发生“`onLoad` 的异步请求还没跑完，但 `onShow` 已经能进来”的情况

当前旧代码的处理方式是：

- 如果 `syncRawCharacterFromUserCache()` 没从缓存里拿到数据，就直接返回
- 所以多数情况下不会出大问题

但这也说明旧页生命周期存在隐式竞态，不是特别稳。迁移到新 `career.vue` 时，建议增加一个明确的首屏初始化锁，例如：

- `isInitializing`
- `hasInitialized`

避免 `onLoad` 和首次 `onShow` 交叉改状态。

## 5. onPullDownRefresh 和 onUnload

### `onPullDownRefresh`

逻辑很直接：

1. `initializeCareerPage(loadOptions)`
2. 完成后 `uni.stopPullDownRefresh()`

也就是“下拉刷新 = 整页重新初始化”。

### `onUnload`

只做一件事：

1. `unregisterCareerEventListeners()`

避免事件监听残留。

## 二、这个页面有几个模块

从模板结构和脚本职责来看，`career2.vue` 可以拆成 8 个主模块。

## 1. 人物头部模块

位置：`pages/career/oldcareer/career2.vue:5`

职责：

- 展示头像
- 展示姓名
- 展示身份标识
- 展示简介
- 展示生卒时间 / 年龄
- 体验用户登录提示

依赖数据：

- `character`
- `currentIdentityText`
- `lifeSpanText`
- `isExperienceMode`

## 2. 筛选和时间选择模块

位置：`pages/career/oldcareer/career2.vue:22`

职责：

- 按事件标签筛选
- 按年月跳转
- 左右切换年份
- 展示当前年龄

依赖数据：

- `availableEventTypeOptions`
- `activeFilterLabel`
- `currentDate`
- `currentLeftYear`
- `currentLeftMonth`
- `currentAgeLabel`

## 3. 时间轴模块

位置：`pages/career/oldcareer/career2.vue:51`

职责：

- 展示时间轴主视图
- 切换按月 / 按年粒度
- 切换日历模式
- 展示阶段事件条
- 展示年份刻度和月份刻度
- 展示事件节点
- 响应横向滚动和定位

依赖数据：

- `groupedExperiences`
- `processedPhaseExperiences`
- `rulerYears`
- `monthRulerList`
- `scrollLeftValue`
- `scrollIntoViewId`

## 4. 日历模块

位置：`pages/career/oldcareer/career2.vue:127`

职责：

- 按月展示事件
- 展示阶段事件覆盖区间
- 点击某一天的事件进入详情

依赖数据：

- `isCalendarMode`
- `calendarYear`
- `calendarMonth`
- `calendarDays`

## 5. 当前时间事件列表模块

位置：`pages/career/oldcareer/career2.vue:143`

职责：

- 根据当前时间轴位置或当前日历月份，展示附近事件列表
- 点击事件进入详情页

依赖数据：

- `nearestExperiences`
- `currentGranularity`
- `currentLeftYear`
- `currentLeftMonth`
- `nearest5YearScale`
- `calendarYear`
- `calendarMonth`

## 6. 悬浮操作模块

位置：`pages/career/oldcareer/career2.vue:172`

职责：

- 打开分享弹层
- 进入新增事件页

行为：

- 分享按钮 -> `openSharePopup()`
- 新增按钮 -> `handleAddEvent()`

## 7. 分享模块

位置：`pages/career/oldcareer/career2.vue:183` 和 `pages/career/oldcareer/career2.vue:217`

职责：

- 弹层展示已有分享
- 打开分享详情弹层
- 生成分享二维码
- 删除分享
- 进入新建分享页
- 进入编辑分享页
- 进入分享预览页

这个模块其实可以再拆成：

- `CareerSharePopup`
- `CareerShareDetailDialog`

## 8. 启动海报模块

位置：`pages/career/oldcareer/career2.vue:232`

职责：

- 拉取启动海报
- 弹层展示海报
- 预览海报图片

这个模块和“生涯”主业务耦合不深，迁移时可以单独决定是否保留在 `career.vue`。

## 三、需要调用哪些后端接口

`career2.vue` 自己直接调用的接口不多，但通过 `useCareerPageLoader.js` 间接调用了核心生涯接口。

综合后，页面依赖接口如下。

## 1. 首屏核心接口

### `/get_userinfo`

来源：`getUserinfo()` -> `utils/userCache.js`

用途：

- 获取当前查看人物资料
- 获取昵称、头像、简介、生日、死亡时间等

说明：

- 页面本身不直接请求，而是通过 `userCache` 间接获取

### `/get_career_list`

来源：`useCareerPageLoader.js:131`

用途：

- 获取某个用户当前拥有的生涯事件关联列表
- 先拿到事件 id 列表，再继续批量拉事件详情

### `/get_events`

来源：`useCareerPageLoader.js:153`

用途：

- 根据事件 id 列表批量拉取事件详情
- 得到标题、内容、时间、标签等实际事件数据

## 2. 分享相关接口

### `/get_share_list`

来源：`pages/career/oldcareer/career2.vue:849`

用途：

- 获取当前目标人物的生涯分享列表

### `/get_share_qrcode`

来源：`pages/career/oldcareer/career2.vue:857` 和 `pages/career/oldcareer/career2.vue:874`

用途：

- 根据分享 id 生成分享二维码
- 分享详情弹层和即时预览都会调用

### `/delete_share`

来源：`pages/career/oldcareer/career2.vue:879`

用途：

- 删除一个已创建的分享

## 3. 启动海报接口

### `/get_launch_posters`

来源：`pages/career/oldcareer/career2.vue:898`

用途：

- 拉取启动海报列表

说明：

- 这是通用展示能力，不属于生涯核心接口

## 4. 间接依赖的页面级接口

虽然 `career2.vue` 本页不直接调用，但它跳转出去的页面还会继续依赖这些接口：

- `/add_event`：新增事件页
- `/edit_event`：编辑事件页
- `/get_event`：事件详情页 / 编辑页

也就是说，如果本次迁移目标只是把“生涯首页”搬进 `career.vue`，首批必须接入的接口其实是：

1. `/get_userinfo`
2. `/get_career_list`
3. `/get_events`
4. `/get_share_list`
5. `/get_share_qrcode`
6. `/delete_share`

`/get_launch_posters` 可后置。

## 四、前端公共依赖

除了接口外，这个页面还依赖这些公共能力：

## 1. `utils/request.js`

所有后端请求统一走 `httpRequest()`。

## 2. `utils/userCache.js`

用于：

- 读取当前目标人物资料
- `onShow` 时从缓存同步人物资料

## 3. `config/app.js`

用于：

- 读取体验用户 uid
- 读取体验用户 token
- 读取登录页路径

## 4. `useCareerPageLoader.js`

负责首屏人物与事件数据加载。

## 5. `useCareerDisplay.js`

负责标签文案、图标、颜色、日期格式化、媒体标准化等展示逻辑。

## 6. `useCareerDateTools.js`

负责日期解析、月跨度、年龄计算等。

## 7. `useCareerTimelineScroll2.js`

负责时间轴滚动、年份跳转、日期联动。

## 五、迁移到新 `career.vue` 的建议拆法

如果现在开始迁移，不建议一步把 2000 多行原样塞进 `pages/career/career.vue`。

更合理的首轮迁移方式是：

## 第一阶段

先把首页核心能力迁进去：

1. 人物头部模块
2. 筛选和时间选择模块
3. 时间轴模块
4. 日历模块
5. 当前时间事件列表模块

这一阶段先保证：

- 能加载人物资料
- 能加载事件
- 能切换时间轴和日历
- 能进入事件详情

## 第二阶段

再迁移操作类能力：

1. 新增事件按钮
2. 分享弹层
3. 分享详情弹层

## 第三阶段

最后看是否保留：

1. 启动海报模块
2. 体验用户引导细节

## 六、迁移时最需要注意的点

## 1. 生命周期竞态

当前 `onLoad` 和首次 `onShow` 存在潜在交叉执行风险，迁移时最好明确增加初始化锁。

## 2. 页面过大

旧页把“加载 + 展示 + 弹层 + 分享 + 海报”全部揉在一起，迁移时要优先拆组件和 composable。

## 3. 先迁核心，不要一次迁完全部边缘能力

`/get_launch_posters` 这类非核心能力可以后置，否则会拖慢首页迁移。

## 4. 旧页真正核心不是模板，而是这三层逻辑

真正值得保留的是：

1. `useCareerPageLoader.js` 的数据装载思路
2. `useCareerTimelineScroll2.js` 的时间轴交互逻辑
3. `initCharacterInfo()` 这一套人物时间范围计算规则

## 当前迁移判断

如果按“先完成可用首页”来做，`career.vue` 首轮迁移应当只接入：

- 人物资料
- 生涯事件拉取
- 时间轴
- 日历
- 当前事件列表
- 事件详情跳转

分享弹层和启动海报可以作为第二步再补。
