# 迁移方案：老代码「无限画布 / 雕刻（engraving）」→ 新项目

## Context（背景与目标）

老项目（`青史/`）里有「无限画布 / 雕刻」功能：用户在一张无限坐标画布上摆放图片（可设为背景图、分片拼图）、给图片之间连曲线、把图片关联到某人/某组织的生涯或事迹、并按坐标生成分享二维码定位跳转。该功能在新项目重构时**整个被移除**（`pages.json` 无路由、`backend/modules/engraving` 未注册、AI 可导航白名单也把该路由删掉了）。

本次任务：把该功能按新项目规范迁移回来，包含前端页面、后端模块、数据库集合、路由与入口接线。用户要求：**先理解老代码与新规范 → 列出计划（可直接复用 / 需重构 / 需适配）→ 再改代码**。

### 关键探查结论（已验证）

1. 老前端目录 4 个文件里，**真正有用的是 `engraving.vue`（约 5163 行，自包含）**；`useEngravingViewport.js`、`components/EngravingCanvasBoard.vue`、`components/EngravingControlPanel.vue` 是**上一轮重构遗留的孤儿文件**（全仓库无任何 import），**不迁移**。
2. `engraving.vue` 已经使用新项目同款的 utils/组件（`utils/upload.js` 的 `chooseLocalImagesForPreview/uploadFilesWithOss/deleteUploadedOssFile`、`utils/userCache`、`utils/previewImageCache`、`components/AiFloatingAssistant`、`components/user-picker-popup`、`components/tree-style-switcher`），**唯一路径差异**是它 import 了老的 `@/pages/relationshipTree/constants`，新项目对应 `@/pages/familytree/constants`（该文件已 re-export `CANVAS_STYLE_PRESETS` 等，`components/tree-style-switcher/stylePresets.js` 也已存在）。
3. `engraving.vue` 未使用 `<component :is>`、未使用 `getCurrentInstance()`，无这两类微信端限制问题。
4. 后端老模块 `青史/backend/modules/engraving/` 的 `service.py`（822 行 / 30 个函数）是纯业务逻辑，可直接移植；`router.py` 19 个接口。老接口**无模块前缀**。
5. 新项目后端已经具备 engraving 所需的**全部共享依赖**：`shared/time_utils.py`（`parse_time_text_to_ts/format_time_text/format_ymdhms_for_id/parse_request_number_field/parse_request_int_field`）、`shared/uid_utils.py`（已有 `generate_engraving_image_id` / `generate_engraving_report_id`）、`shared/user_lookup.py`、`shared/auth_deps.py`、`shared/file_lifecycle.py`、`shared/wechat_openapi.py`（`generate_platform_qrcode`）、`shared/audit_trigger.py`、`shared/response.py`、`utils/mongodb_utils.py`（`db_operator`）、`utils/logging_utils.py`；`backend/config.py` 有 `DEFAULT_AVATAR`，且 `OSS_ALLOWED_BIZ_TYPES` **已包含 `engraving`**；`modules/time_capsule/service.py` 有 `format_time_capsule_datetime_text`。
6. **新项目已有两处在用未登记的 `engrave` 集合**：`backend/modules/common/service.py`（删除 OSS 文件时联动清理画布图）、`backend/modules/profile/service.py`（虚拟用户删除校验 `engrave_relation`）；前端 `discover.vue` 也已有「关联无限画布」文案。本次迁移正好把集合**合规登记**。
7. 新项目目前**没有** engraving 集合、没有路由、没有 discover 入口卡；`pages/familytree` 与 `pages/discover/organization/orgtree` 是画布类页面的工程范式（constants 集中定义 storage key + 单例 store + adapters 薄封装），但**坐标系不同**（familytree 是有界画布 + 边界钳制；engraving 是无界世界坐标），**视口 composable 不能复用**。

### 待实现前确认的 3 个决策（本方案采用的是推荐值）
- **D1 数据库**：新增 3 个集合 → 必须先向用户报告字段（见下文「数据库变更」）再落库。
- **D2 homepage 关联能力**：新项目 `homepage` 模块与 `pages/discover/mySpace/*` 均未迁移 → 本方案**裁剪**「关联主页 / 打开主页」相关 UI 与上传分支（服务端 `link_homepage_id/link_homepage_title` 字段**保留登记但不写入**）。
- **D3 discover 入口**：本方案**恢复**「无限画布」入口卡（老 discover.vue 有此卡），并同步把路由加回 AI 可导航白名单。

---

## 一、复用 / 重构 / 适配 分类清单

### A. 可直接复用（低风险）
- 后端 `service.py` 全部业务逻辑：视口范围查询（`x/y` 双区间 + limit 300）、背景分片行列校验与切块、`check_engraving_background_position` 碰撞判定、`line_list` 追加/删除与 legacy 单目标字段兼容、`report_image` 记录、`get_or_create_engraving_home_coord`、二维码生成。
- 二维码：老调用签名与 `shared/wechat_openapi.generate_platform_qrcode` 兼容，`page='pages/discover/engraving/engraving'` 保持字符串不变。
- 前端上传全链路：`utils/upload.js#uploadFilesWithOss`（`biz_type:'engraving'`, `of_uid`）与老代码调用一致，**无需改动**（不使用 `uni.uploadFile` 直传）。
- 前端画布几何算法（老 `engraving.vue` 内联）：world↔render 换算、视口持久化、落定阈值重取列表、连线曲线采样与端点计算、背景切图（`canvas-id` 旧 API + `canvasToTempFilePath`）。
- Vusui 风格类名（`qs-page/qs-panel/qs-*`）：新项目 App.vue 与多页面仍在用，**无需改名**。

### B. 必须重构
- 后端：`router.py` 加 `APIRouter(prefix='/engraving')`（19 个接口变 `/engraving/xxx`）；老 router 里直接写 `db_operator` 的 `delete_engraving_background_group` 逻辑**下沉到 service**；`from config import *` 改为显式导入（`from config import DEFAULT_AVATAR` 等）。
- 前端接口层：页面内 19 处 `httpRequest('/get_engraving_list', …)` 等裸路径，全部改为 **`/engraving/...` 前缀**；统一走新建的 `adapters/engravingApi.js` 薄封装（对齐 `pages/familytree/adapters/familyTreeApi.js` 写法），页面内不再散落裸路径。
- 前端日志：老页面大量裸 `console.*` → 改为 `utils/logger.js` 的 `logInfo/logRequestError`（并删除纯调试日志段）。
- storage key：页面内硬编码的视口/风格 key 收敛到新建的 `pages/discover/engraving/constants.js`（**沿用旧 key 字符串**保住老用户缓存），并在 `config/app.js` 的 `APP_CONFIG.storageKeys` 登记。

### C. 需要适配
- 老 import `@/pages/relationshipTree/constants` → `@/pages/familytree/constants`。
- 跨模块路径：`/get_my_org_list` → `/organization/get_my_org_list`；`/get_share_list`、`/get_career_list`、`/get_event` 路径不变但改走 adapter。
- 缺失接口降级：老 `/get_events`（批量）在新项目不存在 → 改用 `/get_career_list` 返回体里的 `event_list`，删除逐条 `/get_event` 兜底循环（实现时需比对字段结构做一次归一化）。
- homepage 能力裁剪（D2）：主页 picker / 关联主页 / 打开主页（老代码依赖不存在的 `pages/discover/mySpace/mySpaceWebview`）→ 隐藏或仅复制链接；`related_type='homepage'` 上传分支下线。
- 微信端限制：老 `jumpToHomepageViewer` 里的 `window.*` 必须放在 `#ifdef H5` 条件编译内；小程序端不得引用 `window`。
- AI 接线：`backend/modules/ai/service.py` 的 SYSTEM_PROMPT「可导航的页面」白名单**加回** `/pages/discover/engraving/engraving`（前端 `AiFloatingAssistant` 无硬白名单，无需改）。

---

## 二、数据库变更（先报用户 → 再落库）

按规范流程：**报用户 → `backend/db/schema/collections.json` → `backend/db/README.md` → `项目模块说明.md` → `docs/数据库说明.md`**（`backend/db/init_mongodb.py` 自动读 JSON 建集合/索引，无需改它）。字段格式遵循 `collections.json` 现有结构 `{name, desc, fields:[{name,type,required,desc}], indexes:[{name,keys,unique,sparse,partialFilterExpression,expireAfterSeconds,desc}]}`。

### 新增集合 1：`engrave`（雕刻图片主表）
用户已确认结构：**四个平级字典**，无内容时写空对象 `{}`（按需写入，创建时不预填内容）。

- 顶层始终写入：`image_id`、`image_url`、`uid`、`x`、`y`、`width`、`height`、`upload_file_id`、`created_at`(string)、`updated_at`(string)
- 四个平级字典（`type: object`，无内容时 `{}`）：
  - `display`（显示样式）：{`style`: circle/rounded/none}
  - `background`（背景图）：{`is_background`, `group_id`, `row`, `col`, `rows`, `cols`, `source_width`, `source_height`, `width`, `height`}
  - `line`（连线）：{`list`: array<{target_image_id, line_type, target_x, target_y, target_width, target_height}>, legacy 单目标 `target_image_id`/`target_type`/`target_x`/`target_y`/`target_width`/`target_height`}
  - `related`（关联内容）：{`type`, `person`, `event`, `person_career`, `person_event`, `share_id`, `share_password`, `share_title`, `link_homepage_id`, `link_homepage_title`（保留登记、迁移后不写入）, `org_career`, `org_event`, `org_event_id`, `org_event_title`, `org_name`, `org_career_share_id`, `org_career_share_title`}
- 必填：`image_id, image_url, uid, x, y, created_at, updated_at`
- 索引（改点号路径）：`image_id` unique sparse；`uid` 普通；`upload_file_id` 普通（**已有代码依赖**：`common/service.py`，顶层不受影响）；`related.person` 普通（**替换原 `related_person`**）；`background.group_id` 稀疏普通

### 新增集合 2：`engraving_reports`（举报记录）
- 字段：`report_id`、`image_id`、`reported_uid`、`reporter_uid`、`report_type`、`report_content`、`image_url`、`created_at`(string)
- 必填：`report_id, image_id, reporter_uid, created_at`
- 索引：`report_id` unique；`image_id` 普通；`reporter_uid + image_id` 复合；`created_at` 普通

### 新增集合 3：`engraving_home_coords`（用户专属坐标）
- 字段：`uid`、`home_x`(int)、`home_y`(int)、`created_at`(string)、`updated_at`(string)
- 必填：`uid, home_x, home_y`
- 索引：`uid` unique（老项目无索引，本方案补齐以保证 upsert 语义）

> 另需说明：本次新增使 `common/service.py` 与 `profile/service.py` 两处既有 `engrave` 查询**合规化**（此前属未登记集合的越权查询）。

---

## 三、文件级改造清单

### 后端
| 动作 | 文件 |
|---|---|
| 新建 | `backend/modules/engraving/__init__.py` |
| 新建 | `backend/modules/engraving/router.py` — `APIRouter(prefix='/engraving', tags=['Engraving'])`，19 接口只做参数校验/鉴权/响应封装；DB 直连逻辑下沉 service |
| 新建 | `backend/modules/engraving/service.py` — 移植老 service 30 个函数；改 import；**字段读写由扁平改为四个平级字典（`display`/`background`/`line`/`related`）的嵌套读写**（build 时按需填充、无内容写 `{}`；读时用 `(doc.get('xxx') or {})` 兜底；更新用 dot-notation `$set`） |
| 修改 | `backend/db/schema/collections.json` — 追加 3 集合 |
| 修改 | `backend/app.py` — `MODULE_ROUTER_NAMES` 取消注释 `'engraving'` |
| 修改 | `backend/modules/profile/service.py` — `engrave` 查询 `{'related_person': uid}` 改为 `{'related.person': uid}`（分组后点号路径，否则虚拟用户删除校验静默失效） |
| 修改 | `backend/modules/ai/service.py` — SYSTEM_PROMPT 可导航白名单加回画布路由（+ 说明 `scene=g={x}_{y}` 定位参数） |
| 修改 | `backend/db/README.md`、`项目模块说明.md`、`docs/数据库说明.md` — 同步集合（+ 可选 `docs/迁移记录/` 记老路径→`/engraving/...` 映射） |

### 前端
| 动作 | 文件 |
|---|---|
| 新建 | `pages/discover/engraving/engraving.vue` — 由老页面裁改（保留骨架与内联算法，按 B/C 调整接口/日志/跨模块/homepage） |
| 新建 | `pages/discover/engraving/constants.js` — `ENGRAVING_STORAGE_KEYS`（沿用旧值）、画布缩放上下限、`boardSizeMultiplier`、`STARRY_STYLE_ID` 引用 |
| 新建 | `pages/discover/engraving/adapters/engravingApi.js` — `/engraving/*` 19 个 + 跨模块（`/get_share_list`、`/organization/get_my_org_list`、`/get_career_list`、`/get_event`）薄封装 |
| 修改 | `pages.json` — 新增 `/pages/discover/engraving/engraving`（全屏页，自绘导航；风格对齐现有画布页） |
| 修改 | `pages/discover/discover.vue` — 新增「无限画布」入口卡 + `goToEngraving` |
| 修改 | `config/app.js` — `APP_CONFIG.storageKeys` 增补 engraving key |

> 说明：老页面自包含且无动态组件，**不强行拆组件**（避免过度设计）；仅抽出 constants 与 adapter 以对齐新项目工程范式。

---

## 四、实现顺序

1. 向用户报告数据库变更（本文档「二、」）→ 获确认。
2. 后端：写 `service.py` → `router.py` → 注册 `collections.json` → `app.py` 取消注释 → `py_compile` + 启动看 `/docs` 19 条路由。
3. 前端：`constants.js` → `adapters/engravingApi.js` → 移植 `engraving.vue` 并逐项适配 → `pages.json` 路由。
4. 接线：`discover.vue` 入口卡、`backend/modules/ai/service.py` 白名单。
5. 文档四件套同步 + 语法校验。

---

## 五、验证方式

**后端**
- `python -m py_compile backend/modules/engraving/__init__.py backend/modules/engraving/router.py backend/modules/engraving/service.py backend/app.py`
- 校验 `collections.json` 可被 `json.load`；启动 `uvicorn app:app`，日志出现 `已加载模块路由: engraving`；`/docs` 核对 19 条 `/engraving/*` 路由齐全。
- 冒烟（带 token）：上传图 → 落点 → `get_engraving_list`（视口含新点）→ `save_engraving_line` → `update_engraving_image` → `get_engraving_qrcode`（scene 与坐标一致）→ `get_engraving_home_coord`（upsert）→ `delete_of_my_image`（核对 `upload_files` 与配额回退）。

**前端**
- 微信开发者工具编译无 SFC 报错（重点：`#ifdef H5` 块内不得出现小程序不支持的 `window`）。
- `/pages/discover/engraving/engraving` 可直达；discover 入口卡可进入。
- 手测：单指拖拽/双指缩放上下限/落定后按阈值重取列表；杀进程重进恢复视口与看板风格；上传图 OSS 直传无签名/CORS 报错；背景切图→批次保存→组编辑/删除；五种 line_type 曲线与端点贴合、删线回滚；关联 picker（分享列表/我的组织/某人生涯 event_list）数据正确；主页相关入口已隐藏或复制链接；举报去重；二维码扫码进入同页并定位 `g={x}_{y}`（必须回归）；AI 问「打开无限画布」能跳转。

**文档**：`collections.json` / `README.md` / `项目模块说明.md` / `docs/数据库说明.md` 四处集合信息一致。
