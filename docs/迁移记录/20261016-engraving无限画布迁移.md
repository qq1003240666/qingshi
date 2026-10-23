# 20261016 无限画布（engraving）迁移记录

## 一、迁移目标
把老项目 `青史/` 的「无限画布 / 雕刻（engraving）」功能按新项目规范迁移回根目录 `青史2/`，涵盖前端页面、后端模块、数据库集合、路由与入口接线。

- 老前端：`青史/pages/discover/engraving/`
- 老后端：`青史/backend/modules/engraving/`
- 迁移方案：`.trae/documents/engraving无限画布迁移方案.md`

## 二、迁移清单

### 前端
| 文件 | 状态 | 说明 |
|------|------|------|
| `pages/discover/engraving/engraving.vue` | 新建（由老页面裁改） | 保留画布几何、视口、连线、背景切图等内联算法；按新规范调整接口前缀/日志/跨模块/homepage裁剪 |
| `pages/discover/engraving/constants.js` | 新建 | `ENGRAVING_STORAGE_KEYS`（引用 `config/app.js` 的 storageKeys） |
| `pages.json` | 修改 | 新增路由 `pages/discover/engraving/engraving`（原生导航栏，标题「无限画布」） |
| `pages/discover/discover.vue` | 修改 | 新增「无限画布」入口卡（石青主题 + 点阵坐标网格装饰）与 `goToEngraving` |
| `config/app.js` | 修改 | `APP_CONFIG.storageKeys` 增补 `engravingViewport` / `engravingCanvasStyle` / `engravingHideAuthor` |

> 未迁移的老前端孤儿文件：`useEngravingViewport.js`、`components/EngravingCanvasBoard.vue`、`components/EngravingControlPanel.vue`（全仓库无引用）。

### 后端
| 文件 | 状态 | 说明 |
|------|------|------|
| `backend/modules/engraving/__init__.py` | 新建 | 包初始化 |
| `backend/modules/engraving/service.py` | 新建（由老 service 移植） | 15 个业务函数；字段读写由扁平改为四平级字典嵌套读写 |
| `backend/modules/engraving/router.py` | 新建 | `APIRouter(prefix='/engraving', tags=['Engraving'])`，15 接口仅做鉴权/校验/响应封装 |
| `backend/app.py` | 修改 | `MODULE_ROUTER_NAMES` 取消注释 `'engraving'` |
| `backend/modules/profile/service.py` | 修改 | 虚拟用户删除校验查询由 `{'related_person': uid}` 改为 `{'related.person': uid}` |
| `backend/modules/ai/service.py` | 修改 | SYSTEM_PROMPT 可导航白名单加回 `/pages/discover/engraving/engraving` |

### 数据库
新增 3 集合（`backend/db/schema/collections.json` / `backend/db/README.md` / `项目模块说明.md` / `docs/数据库说明.md` 已同步）：

| 集合 | 用途 | 关键结构 |
|------|------|----------|
| `engrave` | 画布图片主表 | 顶层坐标字段 + 四个平级字典 `display` / `background` / `line` / `related`（按需写入，无内容为 `{}`） |
| ~~`engraving_reports`~~ | ~~举报记录~~ | 已取消：举报并入 `engrave` 主表（`report` 数组 + 顶层 `is_report` 布尔，部分索引 `{is_report:true}`），同日二次调整 |
| `engraving_home_coords` | 用户专属家坐标 | `uid` 唯一索引（保证 upsert 语义） |

> 本次新增使 `common/service.py`（删除 OSS 文件联动清理画布图）与 `profile/service.py`（虚拟用户删除校验）两处既有 `engrave` 查询**合规化**（此前属未登记集合的越权查询）。

## 三、接口路径映射（端到端）

### 画布模块（加 `/engraving` 前缀）
| 老裸路径 | 新路径 |
|----------|--------|
| `/get_engraving_list` | `/engraving/get_engraving_list` |
| `/get_all_of_my_image` | `/engraving/get_all_of_my_image` |
| `/get_nearby_my_engraving_images` | `/engraving/get_nearby_my_engraving_images` |
| `/engraving_image` | `/engraving/engraving_image` |
| `/update_engraving_image` | `/engraving/update_engraving_image` |
| `/check_engraving_background_position` | `/engraving/check_engraving_background_position` |
| `/save_engraving_background_batch` | `/engraving/save_engraving_background_batch` |
| `/update_engraving_background_group` | `/engraving/update_engraving_background_group` |
| `/delete_engraving_background_group` | `/engraving/delete_engraving_background_group` |
| `/delete_of_my_image` | `/engraving/delete_of_my_image` |
| `/report_image` | `/engraving/report_image` |
| `/save_engraving_line` | `/engraving/save_engraving_line` |
| `/delete_engraving_line` | `/engraving/delete_engraving_line` |
| `/get_engraving_qrcode` | `/engraving/get_engraving_qrcode` |
| `/get_engraving_home_coord` | `/engraving/get_engraving_home_coord` |

### 跨模块调用
| 调用 | 变化 | 说明 |
|------|------|------|
| `/get_my_org_list` | → `/organization/get_my_org_list` | 组织模块加前缀 |
| `/get_share_list` | 不变 | career 模块无前缀，路径不变 |
| `/get_career_list` | 不变 | 同上 |
| `/get_event` | 删除调用 | 新项目无批量 `/get_events`，事件改由 `/get_career_list` 的 `event_list` 返回 |

## 四、需要适配的点
1. **import 路径**：`@/pages/relationshipTree/constants` → `@/pages/familytree/constants`（新项目已 re-export `CANVAS_STYLE_PRESETS`）。
2. **存储 key**：页面内联的视口/样式/作者显隐 key 收敛到 `constants.js`，并在 `config/app.js` 登记（沿用旧 key 字符串，保住老用户本地缓存）。
3. **日志**：删除全部 `console.*`，改走 `utils/logger.js`（`logInfo` / `logRequestError`）。
4. **homepage 能力裁剪（D2）**：新项目无 `homepage` 模块与 `pages/discover/mySpace/*`，移除主页选择器、关联主页卡片、「查看/复制关联主页」入口、`jumpToHomepageViewer` 等 UI 与逻辑（含 H5 `window` 跳转）。服务端 `related.link_homepage_id` / `related.link_homepage_title` **保留登记但不写入**。
5. **事件列表降级**：老 `/get_events` 批量接口在新项目不存在 → `loadRelationEvents` 改用 `/get_career_list` 返回体的 `event_list`（字段 `event_id` / `title` / `start_date||date`），删除逐条 `/get_event` 兜底循环。
6. **四字典读写**：`service.py` 构建文档时按需填充四字典（无内容写 `{}`）；读取用 `(doc.get('xxx') or {})` 兜底；更新用点号路径 `$set`；查询用 `background.is_background` / `background.group_id` / `line.list.target_image_id` / `related.person`。接口响应仍保持**扁平字段契约**，前端无需感知嵌套结构。

## 五、验证结果
- `python -m py_compile backend/modules/engraving/{__init__,service,router}.py backend/app.py backend/modules/profile/service.py backend/modules/ai/service.py`：通过。
- `python -c "import modules.engraving.router"`：成功，`router.prefix == '/engraving'`，路由数 15。
- 前端 `engraving.vue`：抽取 `<script setup>` 经 `node --check` 通过；模板标签配平校验 0 处不匹配。
- grep 核对：`relationshipTree` / `homepage` / `mySpace` / `link_homepage` / `console.` / `window.` 均 0 命中；裸路径仅剩 `/get_share_list`、`/get_career_list`、`/organization/get_my_org_list`。

## 六、待用户实测（微信开发者工具）
1. discover 入口卡进入 → `/pages/discover/engraving/engraving` 直达。
2. 单指拖拽 / 双指缩放上下限 / 落定后按阈值重取列表；杀进程重进恢复视口与画布样式。
3. 上传落点 → 连线 / 删线 → 关联个人生涯/事件、组织生涯/事件 → 举报 → 生成分享二维码（scene 与坐标一致）→ 家坐标 upsert。
4. 删除图片核对 `upload_files` 状态与配额回退、背景图分组级联清理。
