# pages/message 前端页面文档索引

本目录记录 `pages/message/` 下各页面的定位、核心状态、接口依赖和主要交互流程。修改页面逻辑、接口参数、跳转路径或缓存规则时，需要同步更新对应文档。

## 页面清单

| 页面 | 文档 | 说明 |
| --- | --- | --- |
| `pages/message/message.vue` | [message.md](./message.md) | 消息列表页，含**显示逻辑、分页逻辑、刷新逻辑、区分消息逻辑、加载逻辑**的完整说明 |
| `pages/message/messageDetail.vue` | [messageDetail.md](./messageDetail.md) | 消息详情页文档 & **消息数据字段规范**，含通用固定字段、payload 按类型变化的结构、审批流程和数据流 |

## 接口依赖

| 接口路径 | 用途 | 所属模块 |
| --- | --- | --- |
| `/get_message_list` | 获取消息列表（支持 tab 分页和滚动加载） | `message` |
| `/get_message_detail` | 获取消息详情和关联事件数据 | `message` |
| `/read_message` | 标记消息已读 | `message` |
| `/message_action` | 审批操作（同意/拒绝） | `message` |
| `/get_userinfo` | 获取发送者、审批人等用户资料（通过 `userCache` 封装） | `common` |

## 接口来源

- 页面直接调用统一通过 `utils/request.js` 的 `httpRequest()` 发起。
- 后端接口实现见 `backend/modules/message/router.py` 和 `backend/modules/message/service.py`。
- 数据库集合字段见 `backend/db/README.md` 中 `messages` 集合说明。
