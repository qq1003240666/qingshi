# miniProgramGuide 页面逻辑

页面文件：`pages/profile/miniProgramGuide/miniProgramGuide.vue`

## 页面定位

小程序使用说明页。页面不依赖后端接口，主要以折叠卡片形式说明应用能力、使用建议、费用说明和联系方式。

## 主要 UI 区块

- 顶部说明卡：展示小程序说明和产品愿景。
- 功能说明：介绍族谱、生涯、时光胶囊、消息管理和无限画布。
- 使用建议：说明资料完善、上传空间、时光胶囊、管理员和内容审核注意事项。
- 费用说明：说明基础功能免费、存储空间限制和升级配额。
- 联系我们：展示功能建议和合作联系方式。

## 核心状态

- `sectionState.features`：功能说明折叠状态。
- `sectionState.tips`：使用建议折叠状态。
- `sectionState.faq`：常见提示折叠状态，当前模板中 FAQ 区块被注释。
- `sectionState.pricing`：费用说明折叠状态。
- `sectionState.contact`：联系我们折叠状态。
- `currentUid`：当前登录 uid，仅用于调试入口，当前相关模板和方法被注释。

## 接口依赖

- 无后端接口调用。

## 主要流程

1. 页面渲染静态说明内容。
2. 点击各折叠区标题时调用 `toggleSection(sectionKey)`。
3. `toggleSection()` 切换对应 `sectionState` 布尔值。
4. `onShow()` 调用 `syncCurrentUid()`，从本地读取 `myUid`。

## 跳转关系

- 当前无实际跳转。
- 代码中保留了调试入口注释，可跳转 `completeProfile` 或 `inviteRegistry`，但当前不会渲染。

## 注意事项

- 文案中有少量错别字和空格不统一，例如“励志”“正是用户”等，后续可统一校对。
- 当前页面是纯静态说明页，适合后续抽成配置化文案或 Markdown 渲染。
