# backend/modules 目录说明

## 文档目的

`backend/modules/` 是后端按业务模块拆分接口、服务和数据处理逻辑的核心目录。

这份文档用于统一说明：

1. 后端 `modules` 应该按什么原则拆分
2. 如何和前端 `pages` 目录对应
3. 什么接口应该放到 `common`
4. 什么接口应该保留在具体业务模块中

## 总体原则

后端 `modules` 的划分，优先根据前端页面业务归属来拆分。

也就是说，前端每个主要业务页面目录，后端原则上都应该有一个对应的业务模块，避免所有接口都堆在一个模块里。

当前前端页面目录有：

- `pages/career`
- `pages/discover`
- `pages/index`
- `pages/message`
- `pages/profile`

因此后端后续推荐逐步形成这样的业务模块结构：

- `backend/modules/career/`
- `backend/modules/discover/`
- `backend/modules/index/`
- `backend/modules/message/`
- `backend/modules/profile/`
- `backend/modules/common/`

## 模块职责划分

## 1. `common`

`common` 用来放“通用能力接口”和“多个页面都会复用的公共接口”，而不是某个单独页面私有的业务逻辑。

适合放在 `common` 的接口类型包括：

### 通用请求能力

- 获取上传签名
- 确认上传
- 删除文件
- 媒体审核回调
- 健康检查接口

### 通用资源能力

- 协议内容
- 启动海报
- 公共配置类接口
- 公共文件资源类接口

### 通用身份能力

- 刷新 `access_token`

### 通用资料查询能力

- 获取用户基础资料
- 获取组织基础资料
- 获取当前用户文件列表
- 获取当前用户存储配额

这些接口的共同特点是：

1. 不只服务某一个页面
2. 很多页面、组件、缓存层都会复用
3. 更偏“基础能力”而不是某个业务页面独占逻辑

## 2. `profile`

`profile` 应该放“个人中心相关”的业务接口。

也就是和个人身份、个人资料、个人操作强绑定的页面逻辑。

适合保留在 `profile` 的接口类型包括：

- 微信登录
- 抖音登录
- 邀请注册
- 修改用户信息
- 临时成员替换邀请
- 临时成员管理
- 个人资料页直接相关的业务接口

这些接口的特点是：

1. 主要由 `pages/profile` 及其相关子页面发起
2. 业务语义明显属于个人中心或身份体系
3. 不适合抽成所有模块共用的公共能力

## 3. 其他业务模块

后续如果前端 `pages` 中的业务越来越完整，后端应该按页面业务逐步拆成独立模块。

例如：

### `career`

适合放：

- 生平时间线
- 生涯事件
- 时间轴增删改查
- 人生节点相关业务

### `message`

适合放：

- 审批消息
- 通知消息
- 消息列表
- 消息已读未读

### `discover`

适合放：

- 时光胶囊
- 刻碑
- 组织广场
- 虚拟用户发现页相关扩展功能

### `index`

如果首页只是聚合入口，可以少放业务；如果首页后续有独立接口，也可以单独建 `index` 模块。

## 判断一个接口该放哪里

后续新增接口时，建议按下面顺序判断。

### 第一问：这个接口是不是多个页面都会复用的基础能力？

如果是，优先放 `common`。

例如：

- 刷新 token
- 获取用户基础信息
- 获取组织基础信息
- 上传文件相关接口
- 删除文件相关接口

### 第二问：这个接口是不是某个页面或某个业务模块独占逻辑？

如果是，就放对应业务模块。

例如：

- 修改个人资料，放 `profile`
- 生涯事件管理，放 `career`
- 消息中心列表，放 `message`

### 第三问：这个接口是不是“资料层/资源层/基础能力层”，只是当前暂时写在业务模块里？

如果是，后续应考虑迁移到 `common`。

## 当前项目的推荐边界

结合你现在的前端缓存层和请求层，下面这些接口更适合作为 `common`：

- `/get_token`
- `/get_userinfo`
- `/get_org_detail`
- `/get_my_upload_files`
- `/get_user_storage_quota`
- `/get_oss_upload_signature`
- `/confirm_oss_upload`
- `/delete_oss_file`

原因是这些接口现在已经明显被当成“公共基础能力”使用：

- `request.js` 依赖 `/get_token`
- `userCache.js` 依赖 `/get_userinfo`
- `orgCache.js` 依赖 `/get_org_detail`
- 上传与资源管理属于公共能力，不是某个单独页面专属

而下面这些更适合继续留在 `profile`：

- `/login/wxlogin`
- `/login/dylogin`
- `/login/invite_register`
- `/edit_userinfo`
- `/get_tmp_user_replace_invite_info`
- `/validate_tmp_user_replace_invite`
- 虚拟用户管理类接口

## 目录结构建议

后端每个模块，建议保持统一结构：

```text
backend/modules/<module_name>/
  router.py
  service.py
  docs/
```

职责建议：

- `router.py`：路由定义、入参解析、调用 service
- `service.py`：业务逻辑、数据库操作、第三方服务调用
- `docs/`：该模块接口说明、字段说明、业务规则说明

## 当前阶段的建议

当前项目后端还在逐步整理阶段，建议优先做下面两件事：

1. 把明显的通用类接口逐步迁移到 `common/router.py`
2. 后续新增业务接口时，按前端页面业务归属直接放到对应模块，不再继续堆在 `profile` 中

这样可以避免后面出现：

- `profile` 变成“什么都放”的大杂烩模块
- 公共能力接口分散在多个业务目录里
- 后续排查接口归属越来越困难

## 结论

`backend/modules/` 的核心拆分原则应该是：

1. 优先按前端页面业务归属拆模块
2. 通用基础能力统一放 `common`
3. 页面独占业务逻辑放对应业务模块

在当前项目里，`common` 应该逐步承担“公共资料查询、上传资源、文件管理、token 刷新、公共内容接口”等职责，而 `profile` 应回归个人中心相关业务本身。
