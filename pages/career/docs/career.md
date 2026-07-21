# 生涯系统前端文档

## 概述

生涯系统是青史小程序的核心 tab 之一，用户可以在时间轴上记录和管理自己的人生事件。

当前所有生涯页面均位于 `pages/career/` 目录，旧版参考代码位于 `pages/career/oldcareer/`。

## 页面结构

```
pages/career/
├── career.vue              # tab 生涯首页（当前用户）
├── careerDetail.vue        # 他人/组织生涯详情页
├── eventDetail.vue         # 事件详情页（小红书风格）
├── addEvent.vue            # 新增事件页
├── editEvent.vue           # 编辑事件页
├── shareCreate.vue         # 新建/编辑分享页
├── shareView.vue           # 分享查看页（无需登录）
├── components/
│   └── EventForm.vue       # 事件表单公共组件
├── useCareerDateTools.js   # 日期计算工具
├── useCareerDisplay.js     # 标签、颜色、日期格式化、媒体标准化
├── useCareerPageLoader.js  # 页面数据加载器
├── useCareerTimelineScroll2.js # 时间轴滚动工具
└── docs/
    ├── career.md            # 本文件
    ├── career2-migration.md # 旧版迁移分析
    └── event-tag-mapping.md # event_tag 统一映射表
```

## 页面功能

### 1. career.vue（tab 首页）
- 只显示当前用户自己的生涯
- 人物头部：头像、姓名、身份标识、标签展示
- 时间轴视图（按月/按年切换）
- 日历视图
- 事件标签筛选
- 年月选择器 + 左右切换
- 当前时间事件列表
- 阶段事件分组展示
- 右上角分享按钮 → 分享弹层（已有分享 + 新建分享）
- 底部添加事件按钮
- 体验用户登录引导
- 事件隐私可见范围编辑（管理员）

### 2. careerDetail.vue（他人/组织生涯详情）
- 支持查看其他用户生涯
- 支持查看组织生涯
- 管理员可添加事件、查看分享
- 人物标签头部展示
- 其余 UI 同 career.vue

### 3. eventDetail.vue（事件详情）
- 自定义导航栏：返回、事件归属人头像+名字、修改按钮（管理员）
- 媒体轮播区（图片+视频），视频自动播放无控件
- 点击暂停/播放，底部全屏播放按钮
- 双击图片进入预览，视频进入全屏播放器（自定义返回按钮）
- 事件标签、标题、时间、正文
- 地点信息（可打开地图）
- 共同经历人展示
- 底部修改/删除按钮（管理员）

### 4. addEvent.vue / editEvent.vue（新增/编辑事件）
- 基于 EventForm 组件
- 标题、时间（支持阶段事件）、内容、标签
- 标签选择器支持折叠/展开
- 共同经历人 + 邀请参与人
- 媒体选择（图片/视频）、上传进度

### 5. shareCreate.vue（分享创建/编辑）
- 基于时间轴选择事件
- 隐私设置：不显示年龄、限定时间轴范围
- 非公开事件标记（红色标签）和勾选隐私警告
- 分享名称弹窗 → 创建/更新分享

### 6. shareView.vue（分享查看）
- 无需登录访问
- 展示分享者信息（通过缓存加载）
- 时间轴 + 日历 + 事件列表
- 尊重 hide_age 和 time_range 隐私设置

## 工具模块

### useCareerPageLoader.js
- 统一管理生涯页面数据加载
- 处理用户/组织目标识别
- 处理体验用户模式
- 注册/注销事件变更监听（career-event-added/updated/deleted）
- 直接从 `/get_career_list` 的 `event_list` 获取事件数据，不再额外请求 `/get_events`

### useCareerDisplay.js
- `CAREER_EVENT_TAG_OPTIONS`：event_tag 统一映射表
- `TAG_THEME_MAP`：标签颜色主题
- 标签文案/图标/颜色函数
- 日期格式化函数
- 媒体列表标准化函数
- 可见范围文案

### useCareerDateTools.js
- parseDate、getTotalMonthsBetweenDates、addMonthsToDate
- calculateAge、addYearsToDate、getCurrentDateStr

### useCareerTimelineScroll2.js
- 时间轴横向滚动管理
- 年份跳转、日期选择联动
- 场景滚动位置计算

## 依赖的公共能力

所有生涯页面复用项目级公共能力：

| 公共能力 | 来源 |
|---|---|
| 统一请求 | `utils/request.js` → `httpRequest()` |
| 用户缓存 | `utils/userCache.js` → `getUserinfo()`, `getCachedUser()` |
| 组织缓存 | `utils/orgCache.js` → `getOrgInfo()` |
| 文件上传 | `utils/upload.js` → `uploadFilesWithOss()` |
| 配置 | `config/app.js` → `APP_CONFIG` |
| 用户选择器 | `components/user-picker-popup/` |
| 体验登录提示 | `components/experience-login-banner/` |
