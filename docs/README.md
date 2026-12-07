# 青史项目文档索引

> 本文件是所有项目文档的**顶层索引**。按「从高层到细节」的阅读顺序组织，不同角色从不同层级切入。
> 权威源优先级：用户最新指示 > `项目约束.md` > `规范文件.md` > `项目模块说明.md` > 老代码

---

## 一、功能模块快速映射表（AI / 开发快速定位用）

> **这张表解决**：用户说"改下上传"、"处理下退款"、"首页显示改大"这种模糊描述时，AI 能精准对应到哪个模块、哪些文件、哪些 API。
> **使用方式**：用户给一个关键词 → AI 在下表找匹配行 → 直接定位前后端代码 + 关联文档。
> **匹配规则**：用户说的词可能是口语化描述（"主页"、"上传"、"登录"），AI 应该在"功能模块名"和"常见说法"两列里同时搜索。

### 1.1 通用层（地基，改业务之前必须先确认通用层没变）

| 功能模块名 | 常见说法 | 前端目录 / 文件 | 后端目录 / 文件 | 核心 API | 关联文档 |
|---|---|---|---|---|---|
| **请求层（HTTP）** | 请求、接口调用、401 刷新、登录失效跳转 | `utils/request.js` | `backend/shared/auth_deps.py` + `backend/utils/jwt_utils.py` | 所有接口的 **Authorization** 头 + 401/403 自动处理 | `docs/architecture/统一请求规范.md`、`docs/architecture/鉴权机制.md` |
| **上传层（OSS 直传）** | 上传、文件、图片、视频、OSS、配额、存储 | `utils/upload.js` | `backend/modules/common/router.py → get_oss_upload_signature / confirm_oss_upload / delete_oss_file` + `backend/shared/file_lifecycle.py` | `/get_oss_upload_signature` → `/confirm_oss_upload` → `/delete_oss_file`（3 步） | `docs/architecture/文件生命周期.md`、`docs/modules/common/技术设计.md` §2.2 |
| **缓存层（前端 4 层）** | 缓存、头像显示、组织信息不刷新、图片秒开、TTS 播放 | `utils/userCache.js` + `orgCache.js` + `previewImageCache.js` + `ttsFileCache.js`（头像展示地址由 `utils/image.js` 生成） | （无后端） | （纯前端本地存储缓存） | `docs/architecture/前端缓存层.md`、`docs/modules/common/技术设计.md` §2.5 |
| **后端统一响应** | 接口返回格式、code 不对、message 字段 | — | `backend/shared/response.py`（**5 行但所有接口必须用**） | `build_api_response(code, message, data)` | `docs/architecture/统一请求规范.md` §2 |
| **后端 ID 生成** | 实体 ID、主键、homepage_id、org_id、upload_file_id | — | `backend/shared/uid_utils.py`（23 个 generate_* 函数） | （所有新实体必须调对应函数） | `docs/modules/common/技术设计.md` §3.2 |
| **后端统一 DB 操作** | MongoDB 操作、集合读写、_id 剔除 | — | `backend/utils/mongodb_utils.py → DBOperator` | `db_operator.find_one / find_many / insert_one / update_one / delete_one` | `docs/modules/common/技术设计.md` §4.1 |
| **条件编译 / 跨端适配** | H5、小程序、字节、条件编译、H5 桌面端 | 所有 `.vue` 文件里的 `#ifdef H5` / `#ifdef MP-WEIXIN` | — | `detectClientPlatform()` 注入 `X-Client-Platform` header | `docs/architecture/分包架构.md`、`docs/modules/common/技术设计.md` §6.1 |
| **worker 定时任务** | 备份、解压、homepage 轮询、定时、cron | — | `backend/worker.py` + `backend/shared/backup_utils.py` | Rule1 全量备份 / Rule2 增量备份 / Rule3 homepage 解压 | `docs/ops/worker定时任务.md` |
| **静态图片优化** | 头像模糊、图片太大、webp | `utils/image.js` | — | `getOptimizedAvatarUrl()` 加 `x-oss-process=image/resize,w_160/quality,q_80/format,webp` | `docs/modules/common/技术设计.md` §2.6 |

### 1.2 业务模块（10 个，按 TabBar 主入口顺序排列）

| 功能模块名 | 常见说法 | 前端目录 | 后端目录 | 核心 API | 关联文档 |
|---|---|---|---|---|---|
| **生涯（career）** | 生涯、事件、时间轴、分享、共同经历人、修改事件 | `pages/career/` + `pages/career/sub/` + `pages/career/shareView.vue`（主包，二维码落地页） | `backend/modules/career/router.py` + `share_router.py` + `service.py` | `/get_career_list` / `/add_event` / `/edit_event` / `/delete_event` / `/create_share` / `/get_shared_career` | `docs/modules/career/` |
| **族谱（familytree）** | 族谱、家族树、家庭关系、邀请码、亲属称谓、隐私 | `pages/familytree/` | `backend/modules/familytree/router.py` + `service.py` | `/family_tree/get_family_data` / `/family_tree/generate_invite_qrcode` / `/family_tree/accept_invite` | `docs/modules/familytree/` |
| **AI 助手（ai）** | AI、青灵、对话、TTS、语音合成、ASR、找用户、亲属问答 | `pages/ai/` + `composables/useTtsPlayer.js` + `composables/useAsrVoice.js` | `backend/modules/ai/router.py` + `service.py` + `backend/shared/tts_synthesis.py` | `/ai/chat` / `/ai/tts` / `/ai/find_users` / `/ai/family_question` | `docs/modules/ai/` |
| **发现（discover）** | 发现页、个人主页、无限画布、组织关系、AI 分身、时光胶囊 | `pages/discover/discover.vue`（主包，导航中枢） + 各 subPackage | — | — | — |
| ↳ 个人主页（homepage） | 主页、个人主页、空间、ZIP、审核、上线、webview | `pages/discover/mySpace/`（subPackage discover/mySpace：index / create / detail / webview / admin / adminDetail） | `backend/modules/homepage/router.py` + `service.py` | `/homepage/get_zip_upload_signature` / `/homepage/submit_audit` / `/homepage/resubmit_audit` / `/homepage/get_published` / `/homepage/proxy_entry` | `docs/modules/homepage/` |
| ↳ 无限画布（engraving） | 画布、图片墙、坐标、连线、举报 | `pages/discover/engraving/`（subPackage） | `backend/modules/engraving/router.py` + `service.py` | `/engraving/get_engraving_list` / `/engraving/engraving_image` / `/engraving/save_engraving_line` | `docs/modules/engraving/` |
| ↳ 组织关系（organization） | 组织、组织树、团队、成员、标签、收藏 | `pages/discover/organization/`（subPackage） + 组件层 OrgTreeCanvas | `backend/modules/organization/router.py` + `orgtree_router.py` + `org_tree_router.py` + `service.py` | `/organization/*` + `/organization/orgtree/*` + `/org_tree/*`（三层前缀） | `docs/modules/organization/` |
| ↳ AI 分身（ai_avatar） | AI 分身、声音复刻、skill、角色扮演、多用户对话 | `pages/discover/aiAvatar/`（subPackage：create / list / detail） | `backend/modules/ai_avatar/router.py` + `service.py` | `/ai_avatar/create` / `/ai_avatar/clone_voice` / `/ai_avatar/chat` / `/ai_avatar/tts` | `docs/modules/ai_avatar/` |
| ↳ 时光胶囊（time_capsule） | 胶囊、时光、写信、发送、解锁、已读 | `pages/discover/timeCapsule/`（subPackage：index / list / create / detail） | `backend/modules/time_capsule/router.py` + `service.py` | `/time_capsule/create` / `/time_capsule/my_list` / `/time_capsule/received_list` / `/time_capsule/mark_read` | `docs/modules/time_capsule/` |
| **个人中心（profile）** | 登录、注册、资料、存储配额、充值、支付、兑换码、邀请、虚拟用户、替身、权限、管理员 | `pages/profile/profile.vue`（TabBar 主包） + `pages/profile/sub/`（subPackage） + `pages/profile/userLogin.vue`（主包，启动链路） | `backend/modules/profile/router.py` + `service.py` + `backend/shared/douyin_pay.py` | `/login/wxlogin` / `/login/sms_*` / `/edit_userinfo` / `/get_storage_quota` / `/create_storage_quota_pay_order` / `/storage_quota_pay_notify` | `docs/modules/profile/` |
| **消息中心（message）** | 消息、通知、审批、未读数、角标、同意、拒绝、撤回 | `pages/message/message.vue`（**主包** TabBar 第 5 入口） + `pages/message/messageDetail.vue` | `backend/modules/message/router.py` + `action_router.py` + `service.py` | `/message/get_message_list` / `/message/get_unread_message_count` / `/message_action` | `docs/modules/message/` |
| **关注好友（follow）** | 收藏、关注、好友管理、分组、备注、默认分享、看生涯 | `pages/discover/discover.vue` + `components/follow-group-picker/` + `components/user-picker-popup/` + `pages/career/shareView.vue` | `backend/modules/follow/` + `backend/modules/career/share_router.py` | `/follow/*` / `/set_default_share` / `/get_user_default_share` | `docs/交接文档/20261204-关注收藏与默认分享.md` |

### 1.3 pages.iyouwc.cn（外部 SPA，暂不迁移）

| 功能 | 说明 |
|---|---|
| **主页渲染** | `pages.iyouwc.cn/h/{homepage_id}` — 独立部署的老 SPA，不在本次重构范围，内部 fetch 调用 api.iyouwc.cn 的 homepage 模块接口（get_published / proxy_entry / get_homepage_share_data） |

### 1.4 模糊描述 → 精准定位快速示例

| 用户说（口语） | 对应模块 | 具体去哪看 |
|---|---|---|
| "主页上传太慢" | homepage + 通用上传层 | `backend/modules/homepage/service.py` 的 get_zip_upload_signature + `utils/upload.js` 的 uploadFileWithSignature |
| "上传图片被拒绝了" | 通用上传层 + 配额 | `backend/shared/file_lifecycle.py` 的 get_storage_quota + uploadFilesWithOss 的 maxFileSizeBytes 检查 |
| "登录 token 刷新失败" | 请求层 + 鉴权 | `utils/request.js` 的 refreshToken + `backend/utils/jwt_utils.py` 的 verify_jwt_token |
| "头像显示模糊" | 缓存层 + image 优化 | `utils/userCache.js` / `orgCache.js` 的 `avatar_display_url` + `utils/image.js` 的 getOptimizedAvatarUrl（width/quality/format） |
| "新建事件按钮没反应" | career | `pages/career/sub/eventEdit.vue` + `backend/modules/career/router.py` 的 add_event |
| "支付订单状态不对" | profile + 支付 | `backend/modules/profile/service.py` + `backend/shared/douyin_pay.py` + `/storage_quota_pay_notify` 回调 |
| "族谱关系树节点不显示" | familytree | `pages/familytree/familytree.vue` + `backend/modules/familytree/service.py` 的 get_family_layer_data |
| "审核列表空了" | homepage 管理员 | `pages/discover/mySpace/admin.vue` 的 loadList + `backend/modules/homepage/router.py` 的 admin_get_review_list |
| "H5 桌面端太挤" | 条件编译 + 各页面 | 各 .vue 文件里的 `#ifdef H5` + `@media min-width: 768px` 媒体查询 |
| "AI 对话 TTS 没声音" | ai + tts + cache | `backend/shared/tts_synthesis.py` + `utils/ttsFileCache.js` + `composables/useTtsPlayer.js` |

### 1.5 重要路径说明

| 路径模式 | 含义 | 例子 |
|---|---|---|
| `pages/xxx/` | 主包页面（TabBar / 启动链路 / 二维码落地页） | `pages/career/career.vue`（TabBar 主入口）、`pages/career/shareView.vue`（后端二维码落地页） |
| `pages/discover/xxx/` | discover 子页面（**subPackage 分包**） | `pages/discover/mySpace/index.vue` |
| `pages/profile/sub/` | profile 二级页面（**subPackage**） | `pages/profile/sub/storageGallery.vue` |
| `pages/career/sub/` | career 二级页面（**subPackage**） | `pages/career/sub/eventEdit.vue` |
| `pages/message/` | 消息中心（**主包** TabBar 入口） | `pages/message/message.vue` |

---

## 二、快速定位：我该看什么

| 你是谁 | 你想做什么 | 从哪开始 |
|---|---|---|
| **新同事** | 30 分钟跑起来 | [onboarding.md](./onboarding.md) |
| **产品 / 架构师** | 了解系统整体长什么样 | [architecture/系统总览.md](./architecture/系统总览.md) |
| **后端开发者** | 改某个模块 | 先看 `模块功能说明.md` → 再看 API 总表 → 再看 router/service 代码 |
| **前端开发者** | 改某个页面 | 先看 `模块功能说明.md` → 再看场景级文档 → 再看 pages/ 代码 |
| **运维 / 部署** | 看定时任务、备份、发布 | [ops/](./ops/) 目录 |
| **想知道某接口在哪** | 快速查 path → 模块 → 文件 | [api/总表.md](./api/总表.md) |
| **想知道某集合字段** | 查数据库集合定义 | `backend/db/schema/collections.json`（**权威源**）→ `backend/db/README.md`（人类可读） |
| **想知道某文件怎么上传** | 上传流程 / 配额 / OSS | [architecture/文件生命周期.md](./architecture/文件生命周期.md) |
| **AI 协作** | 改代码前必须先看 | `项目约束.md`（根目录，单一权威源） |

---

## 三、文档分层结构

```
docs/
│
├── README.md                              ← ★ 你在这里（顶层索引）
├── onboarding.md                         ← 新同学 30 分钟上手
│
├── architecture/                         ← 第 1 层：系统架构（给想快速建立全局认知的人）
│   ├── 系统总览.md                          三层架构 + 域名角色 + 部署拓扑
│   ├── 鉴权机制.md                          JWT 签发→刷新→401/403 处理 + 体验用户 + 管理员权限
│   ├── 统一请求规范.md                      httpRequest 前端行为 + build_api_response 后端响应
│   ├── 文件生命周期.md                      上传→配额→OSS→审核→删除 完整链路
│   ├── 前端缓存层.md                        4 个缓存层：userCache / orgCache / previewImageCache / ttsFileCache（头像走 OSS 优化地址）
│   └── 分包架构.md                          7 个 subPackages + 预下载策略 + 新增页面怎么放
│
├── api/                                  ← 第 2 层：API 总览（按模块分组的接口清单）
│   ├── 总表.md                              173 个接口：path + method + 鉴权 + 后端 router 文件
│   └── 错误码.md                            200/401/403/500 + 各模块业务错误码
│
├── modules/                              ← 第 3 层：模块文档（每个模块 3 份）
│   └── <module>/                         ← 11 个：common / profile / career / message / ai /
│       ├── 模块功能说明.md                  ai_avatar / homepage / familytree / organization /
│       ├── 产品文档.md                      engraving / time_capsule
│       └── 技术设计.md
│                                         · 模块功能说明 = 30 秒索引（职责 / 代码位置 / 集合 / 坑 / 影响面）
│                                         · 产品文档 = 用户能做什么、权限、边界、限额、验收标准（不写实现）
│                                         · 技术设计 = 实现级（前端逻辑 + 数据流转 + 全量 API + 已知坑）
│
├── <module>/                             ← 第 4 层：场景文档（已有历史沉淀，按业务场景拆分）
│   ├── ai/  career/  homepage/  message/
│   └── organization/  profile/  time_capsule/
│                                         · 结构：<场景>/业务流程梳理.md + <场景>/接口实现.md
│                                         · 每份场景文档头部统一声明「模块三件套指针 + 口径优先级」
│
├── common/                               ← 已有：通用场景文档
│   ├── JWT认证与缓存.md
│   └── OSS上传与删除.md
│
├── 迁移记录/                              ← 已有：YYYYMMDD-主题.md 格式
├── 交接文档/                              ← 已有：按日期记录阶段性改动与上下文
│   └── 20261204-关注收藏与默认分享.md
│
├── 数据库说明.md                          ← 已有：数据库总览
└── 通用模块/                              ← 已有：通用组件总览
```

---

## 四、权威源文件清单（必须同步维护的文件链）

### 3.1 项目规则权威源
| 文件 | 角色 | 谁改它 |
|---|---|---|
| `项目约束.md` | **单一权威源**，所有规则和边界 | 任何人 + AI，改完同步下游 |
| `README.md` | 精简版快速介绍 + 文档索引链接 | 发布重大阶段时更新 |
| `项目模块说明.md` | 前后端模块 + 数据库集合字段清单 | 跟随 `项目约束.md` 更新 |

### 3.2 数据库权威源链
```
collections.json（最终裁决源）
    ↓ init_mongodb.py 启动时自动同步索引到 MongoDB
    ↓ 人工派生
backend/db/README.md（人类可读字段表 + 索引表 + 示例文档）
    ↓ 人工派生
docs/数据库说明.md（总览） + 项目模块说明.md 数据库章节
```
> 四份不一致时以 `collections.json` 为准，必须同步修正另外三份。
> **例外**：若 `collections.json` 与真实代码不一致，先读代码核实，再修 `collections.json`（2026-11-13 已修正 `career_events` / `share_career` 的过期字段）。

### 3.3 文档内容与代码同步
| 当你改了 | 必须同步更新 |
|---|---|
| `backend/modules/*/router.py` 新增/删除接口 | `docs/api/总表.md` + 对应 `docs/modules/<模块>/模块功能说明.md` |
| `backend/shared/*.py` 新增公共方法 | 对应 `docs/architecture/` 或 `docs/modules/` 中的依赖公共方法清单 |
| `backend/utils/*.py` 新增通用工具 | `docs/architecture/统一请求规范.md` 或 `docs/前端缓存层.md` |
| `pages.json` 新增页面 / 调整分包 | `docs/architecture/分包架构.md` |
| `config/app.js` 新增配置项 | 对应提到它的文档 |
| `collections.json` 新增/修改字段 | **字段定义权威源链**上的所有文件 |
| 用户可见行为 / 权限 / 限额变化 | 对应 `docs/modules/<模块>/产品文档.md` + `技术设计.md` |

---

## 五、文档命名规范

| 类型 | 命名格式 | 示例 |
|---|---|---|
| 架构文档 | `架构主题.md` | `系统总览.md` / `鉴权机制.md` |
| API 总览 | `总表.md` / `错误码.md` | `api/总表.md` |
| 模块功能说明 | `模块功能说明.md`（固定名） | `modules/homepage/模块功能说明.md` |
| 模块产品文档 | `产品文档.md`（固定名，**只写用户可见行为**） | `modules/homepage/产品文档.md` |
| 模块技术设计 | `技术设计.md`（固定名，**写接口/字段/调用链**） | `modules/homepage/技术设计.md` |
| 业务场景文档 | `业务流程梳理.md` / `接口实现.md` | `docs/modules/career/添加事件/业务流程梳理.md` |
| 迁移记录 | `YYYYMMDD-主题.md` | `迁移记录/20261113-文档架子搭建.md` |

---

## 六、文档编辑约定

1. **语言**：统一中文；代码示例带语言标签（```js / ```python）
2. **敏感信息**：密钥、token、手机号、OSS 凭证一律用占位符
3. **章节顺序**：从高层到细节，先"做什么"再"怎么做"再"有什么坑"
4. **影响面清单**：模块功能说明和场景文档末尾必须包含——改这个功能时需要同步检查哪些前端页面、后端 service、数据库字段
5. **AI 协作**：AI 生成的文档草稿必须由人审核后才能提交，权威源文件禁止 AI 擅自修改
6. **场景文档不另立口径**：`docs/<module>/**` 下的场景文档只写「操作步骤级执行细节」，头部必须链到该模块三件套；与三件套冲突时以三件套（最终以代码）为准，并回改场景文档

---

_本索引最后更新：2026-12-04_
