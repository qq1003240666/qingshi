# 族谱关系树 文档索引

本目录是族谱关系树模块的完整技术文档，覆盖前端、后端、数据库三个层面。

## 文档清单

| 文档 | 内容 | 适用场景 |
| --- | --- | --- |
| [architecture.md](./architecture.md) | 架构总览：目录结构、状态管理、组件职责、composable 职责、数据流总览 | 理解整体设计 |
| [frontend-guide.md](./frontend-guide.md) | 前端代码逐步详解：每个 composable / 组件 / adapter 的逐行逻辑 | 修改前端代码前必读 |
| [backend-api.md](./backend-api.md) | 后端接口文档：每个接口的入参、出参、内部处理步骤、调用链 | 调试接口、修改后端逻辑 |
| [database-fields.md](./database-fields.md) | 数据库字段文档：每个集合的字段含义、索引、生命周期 | 数据问题排查、新增字段 |
| [scenarios.md](./scenarios.md) | 场景数据流转链路：6 个核心场景的完整调用链路 | 理解业务全流程 |

## 页面入口

- 主页面：`pages/relationshipTree/relationshipTree.vue`
- pages.json 注册路径：`pages/relationshipTree/relationshipTree`
- tabBar 位置：第一个 tab（族谱）
- 路由参数：`?uid=xxx`（可选，指定根节点用户，默认从 Storage 取 myUid）

## 接口来源

- 前端统一通过 `utils/request.js` 的 `httpRequest()` 发起请求
- 后端实现位于 `backend/modules/family/`
- 数据库集合：`family_uid_collation_layer`、`family_layer`
- 跨模块调用：`message`（审批消息）、`profile`（用户资料）、`career`（生涯分享）
