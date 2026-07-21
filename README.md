# 青史永存

`青史永存` 是一个用于记录个人生平、家族关系、组织资料和纪念内容的 uni-app 小程序项目。当前项目处于重构和迁移阶段，前端以 uni-app + Vue 3 为主，后端以 Python + FastAPI + MongoDB 为主。

## 项目定位

- 生涯：帮助用户记录自己的生平往事，以时间轴方式展示回忆、节点和媒体资料。
- 族谱：记录用户家族关系，以树状图或关系图谱展示人物关系。
- 个人中心：登录、资料编辑、存储空间、虚拟用户管理、小程序设置等功能。
- AI：语音助手，识别用户语音后判断跳转页面或执行小程序操作。
- 消息：管理系统消息、审批消息、审核通知等。
- 发现：承载时光胶囊、刻碑、组织、虚拟用户管理等扩展功能。

## 技术架构

- 前端：`uni-app` + `Vue 3`
- UI 组件：优先使用 `uni-ui` 和项目公共组件
- 后端：`Python` + `FastAPI`
- 数据库：`MongoDB`
- 文件存储：`OSS`
- 主要运行端：微信小程序，兼顾其他 uni-app 支持平台

## 目录结构

```text
.
├── App.vue                         # uni-app 应用入口
├── main.js                         # Vue 应用初始化
├── pages.json                      # 页面、tabBar、全局样式配置
├── manifest.json                   # 小程序/App 平台配置
├── config/                         # 前端全局配置，如接口地址、缓存 key
├── utils/                          # 请求、上传、缓存等前端公共方法
├── components/                     # 可复用业务组件
├── pages/                          # 前端页面
│   ├── index/                      # 族谱首页
│   ├── discover/                   # 发现页
│   ├── career/                     # 生涯页
│   ├── message/                    # 消息页
│   ├── profile/                    # 个人中心新目录，当前待迁移/待实现
│   └── old_profile/                # 个人中心旧代码，迁移时可参考
├── static/                         # 静态资源
├── uni_modules/                    # uni-ui 等插件模块
└── backend/                        # FastAPI 后端
    ├── app.py                      # 后端应用入口
    ├── config.py                   # 后端配置读取
    ├── db/                         # MongoDB 初始化与集合说明
    ├── modules/                    # 按业务模块拆分接口与服务
    ├── shared/                     # 后端共享能力
    └── utils/                      # 后端工具方法
```

## 当前迁移状态

- `pages.json` 当前主 tab 包含：`index`、`discover`、`career`、`message`、`profile`。
- `pages/profile/` 目录目前为空，`pages/old_profile/` 中保留了旧版个人中心相关页面。
- `config/app.js` 的登录页配置为 `/pages/profile/login/login`，但对应新页面还未迁移完成。
- 后端当前已拆出 `backend/modules/common/` 和 `backend/modules/profile/`。
- 后续建议继续按 `career`、`discover`、`index`、`message`、`profile`、`common` 拆分后端模块。

## 前端运行

本项目是 HBuilderX 风格的 uni-app 项目，根目录目前没有独立的 `package.json`，推荐直接使用 HBuilderX 运行。

1. 使用 HBuilderX 打开项目根目录。
2. 确认 `manifest.json` 中目标平台配置正确。
3. 按目标端运行：
   - 微信小程序：运行到微信开发者工具。
   - H5：运行到浏览器。
   - App：按 HBuilderX App 调试流程运行。
4. 如需调整接口地址，修改 `config/app.js` 中的 `APP_CONFIG.apiBaseUrl`。

注意：当前 `pages/profile/` 仍待迁移，运行前需要先补齐或调整 `pages.json`、`config/app.js` 中的个人中心和登录页路径。

## 后端运行

后端入口为 `backend/app.py`，运行前需要准备 Python 环境、MongoDB、OSS 相关配置和 `.env` 文件。

```bash
cd backend
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

当前仓库中暂未看到 `requirements.txt` 或 `pyproject.toml`，后续应补充后端依赖清单，至少明确 FastAPI、Uvicorn、MongoDB 驱动、JWT、OSS SDK 等依赖版本。

后端启动时会执行 MongoDB 初始化逻辑：

- 入口：`backend/app.py`
- 初始化脚本：`backend/db/init_mongodb.py`
- 集合说明：`backend/db/README.md`

## 接口规范

- 前端所有用户发起的 API 请求统一通过 `utils/request.js` 发起。
- 默认请求会读取本地 `accessToken` 并写入 `Authorization: Bearer <token>`。
- 当接口返回 `401` 时，请求层会尝试通过 `/get_token` 刷新 `accessToken`。
- 所有接口返回值统一根据 `code` 判断是否成功。
- 页面中不要重复手写 token、错误提示、超时处理和登录失效逻辑。

常用公共接口：

- `/get_token`：刷新 accessToken。
- `/get_userinfo`：获取用户基础资料。
- `/get_org_detail`：获取组织基础资料。
- `/get_my_upload_files`：获取当前用户文件列表。
- `/get_user_storage_quota`：获取当前用户存储配额。
- `/get_oss_upload_signature`：获取 OSS 上传签名。
- `/confirm_oss_upload`：确认 OSS 上传完成。
- `/delete_oss_file`：删除 OSS 文件并释放配额。

## 缓存规范

- 用户基础信息统一通过 `utils/userCache.js` 获取。
- 组织基础信息统一通过 `utils/orgCache.js` 获取。
- 页面不要直接重复请求用户或组织详情接口。
- 缓存层应先读本地缓存，缓存不存在或过期时再请求后端。
- 用户图片展示应使用 OSS URL，头像等可通过项目缓存层转换为本地可展示地址。

## 上传与文件删除规范

所有用户发起的上传文件行为统一使用 `utils/upload.js`。

上传流程：

1. 前端收集文件数量、大小、名称、类型等信息。
2. 请求 `/get_oss_upload_signature` 获取 OSS 签名。
3. 后端检查用户配额，预写入 `upload_files`，并预占 `user_storage_quota.reserved_bytes`。
4. 前端直传 OSS，并展示上传进度。
5. 上传成功后请求 `/confirm_oss_upload`。
6. 后端确认上传，更新 `upload_files` 状态，并把预占配额转为已使用配额。

删除流程：

- 用户发起删除文件时统一调用 `/delete_oss_file`。
- 删除逻辑必须同时处理业务引用、`upload_files` 文件状态、OSS 对象和用户配额释放。
- 页面不要直接删除 OSS 文件，也不要只改业务字段而跳过文件生命周期记录。

## 后端模块规范

后端接口按业务模块拆分，参考 `backend/modules/README.md`。

推荐结构：

```text
backend/modules/<module_name>/
├── router.py                       # 路由定义、参数解析、调用 service
├── service.py                      # 业务逻辑、数据库操作、第三方服务调用
└── docs/                           # 模块接口、字段、业务规则说明
```

模块边界：

- `common`：token 刷新、用户/组织基础资料、上传、文件管理、协议、公共配置等通用能力。
- `profile`：登录、个人资料、临时成员、虚拟用户、个人中心强相关能力。
- `career`：生涯时间线、人生节点、事件增删改查。
- `message`：审批消息、通知消息、已读未读。
- `discover`：时光胶囊、刻碑、组织广场等发现页扩展能力。
- `index`：族谱首页或首页独立聚合接口。

判断接口归属时，优先按下面顺序：

1. 多页面复用的基础能力放 `common`。
2. 某个页面或业务独占的逻辑放对应业务模块。
3. 当前暂放在业务模块但实际是基础资料或资源能力的，后续迁移到 `common`。

## 数据库规范

- MongoDB 集合字段以 `backend/db/README.md` 为准。
- 应用启动时会执行 `init_mongodb_collections()` 创建集合和索引。
- 当前阶段不强制 MongoDB schema validation，字段仍以文档和服务层校验为准。
- TTL 字段必须使用 MongoDB BSON Date 类型，字符串时间不会触发 TTL 自动删除。
- 新增集合、字段或索引时，需要同步更新 `backend/db/README.md`。

## 页面与文档规范

- 每个主要页面都应在对应目录下维护 `docs/`，说明页面作用、核心交互、接口依赖、数据库字段和迁移状态。
- 修改页面功能时，需要同步更新对应页面文档。
- 修改接口、集合字段、上传流程、缓存规则时，需要同步更新后端或工具层文档。
- 迁移旧代码时，可以参考并复用 `pages/old_profile/` 中的实现，但应按新目录和新规范整理。

建议逐步补齐：

```text
pages/index/docs/
pages/discover/docs/
pages/career/docs/
pages/message/docs/
pages/profile/docs/
```

## UI 与交互规范

- 页面结构、生命周期、平台兼容处理都应遵循 uni-app 约定。
- 页面代码、组件代码、接口请求、公共方法、静态资源按职责拆分。
- 可复用 UI 和业务逻辑应抽离成公共组件，避免多页面复制。
- 全局配置、接口地址、上传地址、静态资源前缀统一管理，不要在页面中写死。
- 图标优先使用 `uni-icons` 和 uni-ui 组件。
- 动画、弹层、提示、确认框等交互应保持统一体验。
- 页面要考虑通过参数触发核心功能，为后续 AI 语音助手跳转和执行操作预留能力。
- 注意统一配色和用户交互逻辑，写代码前应先考虑用户实际使用体验。

## uni-app 兼容注意事项

- 代码统一使用 UTF-8 编码，任何情况下不要修改文件编码格式。
- 不要在 `input`、`textarea` 上设置 `box-sizing: border-box`，尤其是 H5 平台，否则可能导致输入框无法聚焦或无法输入。
- 跨端能力优先使用 uni-app 官方 API，不要直接依赖单端私有能力。
- 涉及平台差异时，使用 uni-app 条件编译并在代码中保持清晰边界。

## 安全注意事项

- `backend/.env` 可能包含数据库、OSS、JWT、第三方平台密钥等敏感信息，不应提交到公开仓库。
- 前端不要硬编码生产密钥、OSS 密钥或后端管理凭证。
- 上传、删除、资料修改等接口必须校验当前用户权限。
- 体验用户或演示用户应限制上传、删除、修改等高风险操作。

## 当前优先事项

1. 迁移或重建 `pages/profile/`，确保 `pages.json` 和 `config/app.js` 中的个人中心、登录页路径可用。
2. 补充后端依赖清单，如 `backend/requirements.txt`。
3. 为 5 个主 tab 页面补齐 `docs/` 文档。
4. 继续拆分后端 `career`、`message`、`discover` 等业务模块。
5. 保持 README、页面文档、数据库文档和接口实现同步更新。
