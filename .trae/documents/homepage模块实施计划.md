# 个人主页（homepage）模块实施计划

## Context

新项目「青史2」（uni-app Vue3 + FastAPI + MongoDB 微信小程序）实现个人主页模块。方案已经两轮确认定稿：

- 前端通用上传接口传 ZIP（biz_type=homepage）→ 后端 `submit_audit` 一次完成：建 homepages(draft) + homepage_unpack_tasks(pending) + user_homepage_quota.space_used +1
- worker.py 定时轮询任务表异步解压 + 静态安全扫描（粗版：危险模式命中或未知外链域名即 failed），通过置 pending_review
- 管理员人工审核通过 → active；沙箱 pages.iyouwc.cn 经 proxy_entry 代理查看并统计 view_count / 举报
- 无 AI 审核、无充值付费；默认 3 个免费空间配额；解压成功后删除原 ZIP（删 OSS 对象 + upload_files 记录 + 退回字节配额）；upload_files 对解压产物只登记一条目录汇总记录
- 协议文案后端接口下发不落库；of_uid 保留 + can_manage_target_user 校验（允许代管虚拟用户）；report 为数组并入 homepages；举报只记录 + is_report=true，不做自动下线
- 数据库契约四件套已同步完成（homepages / user_homepage_quota / homepage_unpack_tasks 三集合，31 集合）

本次目标：完成 m4 后端（16 接口 + 安全扫描 + worker 解压任务）→ m5 前端（6 页面）→ m6 沙箱迁移 → m7 编译验证 + 文档。

## 已核实的公共能力（直接复用，禁止重复发明）

| 能力 | 位置 / 签名 |
|---|---|
| 鉴权 | `shared/auth_deps.py`：`require_valid_token(token=Depends(oauth2_scheme))`、`ensure_experience_user_action_allowed(payload,'write')` |
| 响应 | `shared/response.py`：`build_api_response(code, message, data)` |
| 管理权限 | `shared/user_lookup.py`：`can_manage_target_user(current_uid, target_uid) -> bool`、`get_userinfo_by_uid(uid)` |
| OSS | `modules/common/service.py`：`build_oss_public_url`、`list_oss_objects(prefix)`、`delete_oss_object(key)`、`validate_single_upload_request`、`build_upload_file_document`、`cleanup_upload_files_and_release_quota(list, scene_name)`、`read_agreement_text(file_name)` |
| 二维码 | `shared/wechat_openapi.py`：`generate_platform_qrcode(client_platform, scene, page, width=430, is_hyaline=True, check_path=False)` |
| 消息 | `modules/message/builders/homepage.py`：`build_homepage_audit_pass_message / _reject_message / _failed_message`，`db_operator.insert_one('messages', doc)` 落库 |
| 文件生命周期 | `shared/file_lifecycle.py`：`get_upload_file_by_id` |
| 上传校验 | `config.py`：`OSS_ALLOWED_BIZ_TYPES` 已内置 `'homepage'`；`AGREEMENT_DIR = backend/documents` |
| 路由风格 | 参考 `modules/time_capsule/router.py`：Body + oauth2_scheme + try/except + logInfo 风格日志 |

## 实施步骤

### 步骤 1：config.py 追加管理员配置
- 尾部加 `HOMEPAGE_ADMIN_UIDS = {item.strip() for item in str(os.getenv('HOMEPAGE_ADMIN_UIDS', '') or '').split(',') if item.strip()}`

### 步骤 2：uid_utils.py 追加 3 个 ID 生成器
- `generate_homepage_id()` → `homepage_{ymdhms}_{token_hex(3)}`
- `generate_homepage_unpack_task_id()` → `hputask_{ymdhms}_{token_hex(3)}`
- `generate_homepage_report_id()` → `homepage_report_{ymdhms}_{token_hex(3)}`
- 格式严格仿现有 `generate_time_capsule_id`

### 步骤 3：新建 backend/documents/homepage_agreement.md
- 基于老项目 service.py L190-219 改造：删除充值 / AI审核 / 月度配额表述，改为「默认 3 个免费空间、人工审核、举报处理、禁止违法内容」

### 步骤 4：新建 backend/modules/homepage/{__init__.py, service.py, router.py}
前缀 `/homepage`，16 个接口：

**公开无鉴权（4）**
- `POST /homepage/get_agreement`：`read_agreement_text('homepage_agreement.md')`，返回 `{content, version:'1.0', max_zip_size:3MB, max_unpacked_size:5MB, default_space_quota:3}`
- `POST+GET /homepage/get_published`：仅 status=active 放行；`$inc view_count+1` + 更新 last_view_at；返回 entry_url（`build_oss_public_url(oss_prefix+entry_path)`）/ bind_share_id / owner{uid,nickname,avatar_url,introduction} / title / description / published_at
- `POST+GET /homepage/proxy_entry`：参考老 service.py L2413，拉入口 HTML 文本返回 `{entry_url, entry_base_url, entry_html}`，上限 2MB
- `POST /homepage/report`（鉴权）：仅 active 可举报；`$push` report 数组新元素（report_id/reporter_uid/report_type/report_content/report_created_at）+ `is_report=true`

**用户鉴权（9，写操作均 ensure_experience_user_action_allowed(payload,'write')）**
- `POST /homepage/get_quota`：get_or_init quota（space_total=3），返回 `{space_total, space_used, is_admin}`
- `POST /homepage/submit_audit`：入参 `upload_file_id/of_uid/title/description`；校验 upload_files 记录归属 + biz_type=homepage + file_size≤3MB；of_uid==uid 或 can_manage_target_user；quota 未满；插 homepages(status=draft, audit_logs=[{action:submit}]) + 插 homepage_unpack_tasks(status=pending) + `$inc space_used+1`；返回 `{homepage_id, status:'draft'}`
- `POST /homepage/get_my_list`：uid=当前，可选 of_uid/status 过滤，created_at 倒序分页，返回摘要字段
- `POST /homepage/get_detail`：uid 本人或对 of_uid 有管理权限可查，返回全字段含 audit_logs
- `POST /homepage/update_info`：title≤50 字、description≤200 字，仅 uid 本人
- `POST /homepage/bind_share`：校验 share_career 存在且 uid/target_uid 与 homepage.of_uid 匹配或 can_manage（参考老 L2097）
- `POST /homepage/get_share_qrcode`：仅 active；`generate_platform_qrcode(scene='h='+homepage_id（总长≤32）, page='pages/discover/mySpace/webview', client_platform 取 payload 或默认 wechat)`
- `POST /homepage/delete`：仅 uid 本人；list_oss_objects(oss_prefix) 逐个 delete_oss_object；删汇总 upload_files（按入口 object_key + biz_type=homepage 查）并 `$inc used_bytes` 减 total_size；源 ZIP 若仍在走 cleanup_upload_files_and_release_quota；delete_many homepage_unpack_tasks；`$inc space_used-1`；delete_one homepages

**管理员鉴权（4，uid ∈ config.HOMEPAGE_ADMIN_UIDS 否则 403）**
- `POST /homepage/admin_get_review_list`：status / is_report 过滤 + 分页
- `POST /homepage/admin_review_pass`：pending_review→active，写 published_at/reviewed_at/reviewer_uid，audit_logs push review_pass，发 build_homepage_audit_pass_message
- `POST /homepage/admin_review_reject`：→rejected + reject_reason，audit_logs push review_reject，发 reject 消息
- `POST /homepage/admin_review_offline`：active→offline + reject_reason，audit_logs push offline

service.py 内私有实现（照搬老 service.py 对应段落并适配新契约）：
- OSS 自包含工具 `_build_oss_auth_header`（支持 x-oss-object-acl 签名）/ `_download_oss_object` / `_upload_oss_object(acl=public-read)`（老 L260-381，common 的签名函数不支持 x-oss 头，必须私有）
- `_unpack_and_validate_zip`（老 L1428-1486：扩展名白名单、路径穿越防护、最浅层 index.html 入口、total_size≤5MB）
- `_strip_js_css_comments` / `_collect_external_link_domains` / `_rewrite_entry_html_to_relative_base` / `_inject_viewer_ack_script` / `_rewrite_asset_paths_in_js_css`（老 L1489-1753）
- `_static_scan_files` 改为粗版：危险模式（老 L170-187 HOMEPAGE_FORBIDDEN_PATTERNS）命中或外链域名不在白名单/豁免集（老 L96-167）即 failed
- `_repack_and_upload` 改为只登记一条汇总 upload_files（object_key=入口key、file_size=total_size、usage_status=active、audit_status=active）+ `$inc used_bytes`

### 步骤 5：worker.py 加 Rule3 解压轮询
- 每 10 tick（≈10s）查 homepage_unpack_tasks（status∈{pending,failed} 且 retry_count<3，created_at 升序 limit 1），CAS 置 processing
- 处理流：下载源 ZIP → 解压校验 → 静态扫描（失败：retry_count+1 置 failed；超限删任务 + homepages 置 failed + reject_reason + 发 failed 消息）→ 改写入口 HTML / JS CSS 路径 → 逐文件上传 `homepage_unpacked/{uid}/{homepage_id}/`（public-read，失败清理已传）→ 登记汇总 upload_files + `$inc used_bytes` → 删源 ZIP（cleanup_upload_files_and_release_quota 单文件）→ homepages 置 pending_review + entry_path/oss_prefix/file_count/total_size + audit_logs push {action:submit, remark:'解压扫描完成'} → 删任务
- 全程 homepages 状态先置 unpacking；异常 log exception，任务 retry_count+1 + error
- worker.py 头部注释移除「homepage ZIP 处理轮询待迁移时补回」说明，补充 Rule3 描述

### 步骤 6：app.py 启用路由
- `MODULE_ROUTER_NAMES` 中将 `# 'homepage',` 取消注释为 `'homepage',`

### 步骤 7：后端编译验证
- `python -m compileall backend/modules/homepage backend/worker.py backend/app.py backend/config.py backend/shared/uid_utils.py`

### 步骤 8：m5 前端（pages/discover/mySpace 分包，6 页）
- `index.vue` 我的主页列表 + 配额展示 + 协议弹窗（调 get_agreement）
- `create.vue` 上传 ZIP（通用上传流程 biz_type=homepage）+ 提交 submit_audit + 轮询 get_detail
- `detail.vue` 详情（状态 / 拒绝原因 / 重新提交 / 绑定分享 / 分享二维码 / 删除）
- `webview.vue` 落地页（scene 参数 `h=` 解析 homepage_id，web-view src = pagesBaseUrl + `/h/{homepage_id}`）
- `admin/list.vue` + `admin/detail.vue` 审核管理
- `pages/discover/discover.vue` 加入口；`config/app.js` 加 `pagesBaseUrl: 'https://pages.iyouwc.cn'`；pages.json 注册分包 + preloadRule
- 全部走 `httpRequest` + `logInfo`；弹窗「遮罩点击关闭 + 主体 @click.stop」；中式风格 F5F0E8/A67C52

### 步骤 9：m6 沙箱迁移
- 复制 `青史\qingshi-pages` 到新项目根 `qingshi-pages`，API_BASE 抽为配置默认 `https://api-dev.iyouwc.cn`，确认契约对齐 get_published + proxy_entry(GET)

### 步骤 10：m7 文档 + 交付
- `docs/homepage/模块功能说明.md` + 场景子目录（上传发布 / 人工审核 / 分享查看，各含 `业务流程梳理.md` + `接口实现.md` 三段式）
- 交付说明：`.env` 需加 `HOMEPAGE_ADMIN_UIDS`、重启 worker、微信公众平台业务域名配置 pages.iyouwc.cn

## 验证方式

1. `python -m compileall` 全部通过
2. 启动 app.py 确认「已加载模块路由： homepage」日志
3. 手动 `python worker.py` 观察 Rule3 日志输出（无任务时空轮询不报错）
4. 前端联调（后续阶段）：上传 ZIP → submit_audit → worker 解压 → pending_review → admin_review_pass → active → get_published / proxy_entry / 分享二维码全链路
