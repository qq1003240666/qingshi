# 个人主页 ZIP 迁移独立 bucket 改造方案

## Context

现状：个人主页 ZIP 走通用上传链路（`/get_oss_upload_signature` 预写 upload_files + 预占 `user_storage_quota.reserved_bytes` → 直传旧 bucket `qingshichangcun` → `/confirm_oss_upload` 转 used_bytes），解压产物上传到旧 bucket 的 `homepage_unpacked/{uid}/{homepage_id}/[v{n}/]`（v1 无后缀），并登记汇总 upload_files 记录 + 累加字节配额。

目标：
- ZIP 与解压产物统一迁移到独立 bucket `qingshichangcun-homepages`，目录 `{uid}/{homepage_id}/v{n}/`（zip 为 `source.zip`，解压产物同目录，**v1 也带后缀**）。
- ZIP 上传不再走配额预占/确认：只验 token + 用户权限，直接发 OSS POST 凭证直传。
- homepage 模块不再触碰 `user_storage_quota` 字节配额与 `upload_files` 记录；`user_homepage_quota` 空间个数配额保持不变。

## 关键现状（已核实，改动依据）

- 通用签名/确认：`backend/modules/common/router.py` L149 `/get_oss_upload_signature`（预占配额）、L212 `/confirm_oss_upload`（转配额）；`common/service.py` 的 OSS 函数全部硬编码全局 `OSS_BUCKET`。
- homepage 私有 OSS 工具：[service.py](file:///e:/Desktop/项目/青史重构版本2/青史2/backend/modules/homepage/service.py) L155-243（`_get_oss_host`/`_build_oss_auth_header`/`download_oss_object`/`upload_oss_object`，硬编码 `config.OSS_BUCKET`）；list/delete 复用 common 的 `list_oss_objects`/`delete_oss_object`。
- `_HOMEPAGE_OSS_HOST`（L65-69）唯一用途是静态扫描外链白名单 `HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS`（L389 附近）——必须追加新 bucket host。
- `submit_audit` L1087 / `resubmit_audit` L1210：均依赖 upload_files 记录校验来源 ZIP。
- `process_one_unpack_task` L868：下载源 zip → 解压扫描 → `repack_and_upload`（L616，含汇总 upload_files + used_bytes 累加）→ 成功后 `cleanup_upload_files_and_release_quota` 清源 zip；L895 失效放弃分支、`_fail_unpack_task` L820 超限分支也引用 upload_files 清源 zip。
- `_cleanup_version_assets` L731：list/delete（旧 bucket）+ 删汇总记录 + 退配额，`exclude_prefix` 防旧版根目录误删嵌套 v{n}/。
- entry_url 三处走 common `build_oss_public_url`（`OSS_PUBLIC_BASE_URL=https://oss.iyouwc.cn` 绑旧 bucket）：`get_published` L1713、`proxy_entry` L1832、**`get_detail` L1413（易漏）**。
- Viewer.jsx L391 用 iframe src=entry_url，静态资源相对路径直接从 OSS 公网域名加载 → 新 bucket 必须公共读。
- 前端仅两处用 biz_type=homepage：[create.vue](file:///e:/Desktop/项目/青史重构版本2/青史2/pages/discover/mySpace/create.vue) L687、`detail.vue` L683，均 `uploadFilesWithOss` → 拿 upload_file_id → 提交。

## 改动清单

### 1. 配置

- `backend/config.py`：新增 `OSS_HOMEPAGE_BUCKET`、`OSS_HOMEPAGE_PUBLIC_BASE_URL` 读取。
- `backend/.env`：新增 `OSS_HOMEPAGE_BUCKET=qingshichangcun-homepages`、`OSS_HOMEPAGE_PUBLIC_BASE_URL=https://homepages.iyouwc.cn`（用户已为该 bucket 绑定自定义域名 `homepages.iyouwc.cn`；配置为空时代码内回退 `https://{bucket}.{endpoint}`）。

### 2. backend/modules/homepage/service.py

- OSS 工具 bucket 化：新增 `_resolve_oss_target(object_key)` —— key 以 `homepage_unpacked/` 开头 → 旧 bucket/旧 host（`config.OSS_BUCKET` + `OSS_PUBLIC_BASE_URL` 推导），否则 → 新 bucket/新 host；`_get_oss_host`/`_build_oss_auth_header` 加 bucket 维度；`download_oss_object`/`upload_oss_object` 走 `_resolve_oss_target`；新增本地 `_head_oss_object`（HEAD 校验存在性与大小）、`_list_oss_objects`、`_delete_oss_object`（不再调 common 全局版本）；新增 `build_homepage_public_url(object_key)`（前缀感知）。
- 静态扫描白名单 `HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS` 追加新 bucket host（旧 host 保留，兼容旧数据）。
- 新增 `get_zip_upload_signature(uid, request_data)`：
  - 通用校验：`.zip`、`file_size ≤ HOMEPAGE_MAX_ZIP_SIZE`（3MB，复用现有常量）。
  - `mode=create`：`of_uid` 缺省为 uid，`can_manage_target_user` 归属校验；服务端生成 homepage_id（**不落库**）；version=1。
  - `mode=republish`：查 homepage，校验创建者 + `status=active`；CAS 占位：`release_status ∈ {'', null}` 或（`draft` 且 `pending_submit_at` 超 30 分钟视为过期可抢占）→ 置 `release_status='draft'`、`pending_version=version+1`；关闭并发重复签名窗口。
  - object_key = `{uid}/{homepage_id}/v{n}/source.zip`；本地实现 POST policy 签名（conditions 锁新 bucket + 精确 key + content-length-range 限 3MB），返回 `{homepage_id, version, host, form_data, object_key, expire_at}`。不写 upload_files、不动配额。
- `submit_audit`：body 改为 `{homepage_id, of_uid, title, description, bind_share_id}`；新增校验 homepage_id 未被占用 + HEAD `{uid}/{homepage_id}/v1/source.zip` 存在且大小合法；去掉 upload_files 依赖；其余（归属/分享绑定/空间个数配额/建 draft+task/space_used+1）保留；task 的 `source_upload_file_id` 写 `''`。
- `resubmit_audit`：body 改为 `{homepage_id}`；校验 `release_status=='draft'` 且 `pending_version==version+1`（签名时已占位）；HEAD 校验对应版本 source.zip；建 republish task，失败回滚 release_status。
- `process_one_unpack_task` / `_fail_unpack_task`：下载走 bucket 感知；repack 成功后源 zip 改 `_delete_oss_object(source_object_key)`（前缀感知，兼容旧 key）；L895 失效放弃分支与 L820 超限分支的 upload_files+退配额清理改为按键删 OSS。
- `repack_and_upload`：`base_prefix` 改为 `{uid}/{homepage_id}/v{target_version}`（create 传 1，v1 带后缀）；上传走新 bucket（acl public-read 不变）；**删除汇总 upload_files 登记与 used_bytes 累加**；返回 `oss_prefix={uid}/{homepage_id}/v{n}/`。
- `_cleanup_version_assets`：前缀以 `homepage_unpacked/` 开头 → 完全保留原逻辑（旧 bucket list/delete + 汇总记录 + 退配额 + exclude_prefix）；新前缀 → 新 bucket list/delete，跳过记录与配额。
- `delete_homepage`：新数据直接删 `{uid}/{homepage_id}/` 整前缀（含可能在途的 source.zip）；旧数据走原路径。
- 三处 entry_url（get_published/proxy_entry/get_detail）改 `build_homepage_public_url`。

### 3. backend/modules/homepage/router.py

- 新增 `POST /homepage/get_zip_upload_signature`（token + 体验用户 upload 限制），登记到文件头注释。
- `submit_audit`/`resubmit_audit` docstring 参数说明更新。

### 4. backend/modules/common/service.py

- `validate_single_upload_request` 封堵 `target_type=homepage_zip`：返回「主页 ZIP 请走专用上传接口」，防止新旧数据混合。

### 5. 前端

- `utils/upload.js`：新增 `uploadFileWithSignature({filePath, fileName, signature, onProgress})` —— 复用内部 `uploadFilePromise` 直传（`uni.uploadFile` 仍只出现在此文件，符合约束），不做 confirm。
- `create.vue` `handleSubmit`：改为 `httpRequest('/homepage/get_zip_upload_signature', {mode:'create', of_uid, file_name, file_size})` → `uploadFileWithSignature`（保留进度条）→ `httpRequest('/homepage/submit_audit', {homepage_id, of_uid, title, description, bind_share_id})`。
- `detail.vue` `handleResubmit`：改为签名（`mode:'republish', homepage_id`）→ 直传 → `/homepage/resubmit_audit {homepage_id}`。UI 不变。

### 6. DB schema 四文档同步（约束要求）

- `backend/db/schema/collections.json`：`homepages.source_upload_file_id`/`pending_source_upload_file_id`、`homepage_unpack_tasks.source_upload_file_id` 的 desc 标注「新链路置空，仅为兼容旧数据保留」，required 若为 true 改 false（实施时先读 JSON 确认）。
- 同步 `backend/db/README.md`、`项目模块说明.md`、`docs/数据库说明.md`。

### 7. 文档

- `docs/homepage/模块功能说明.md`：接口表加 `/homepage/get_zip_upload_signature`，更新 submit/resubmit 参数。
- `docs/homepage/上传发布/`、`docs/homepage/重新发布/` 的 `业务流程梳理.md` + `接口实现.md`（共 4 个）改写上传链路描述。
- `docs/homepage/人工审核/`、`docs/homepage/分享查看/` 核对配额与 entry_url 描述。
- `项目约束.md` 上传流程条款补 homepage ZIP 例外（专用签名接口 + 直传，不经配额预占/确认）。
- 部署清单补充：`OSS_HOMEPAGE_BUCKET`/`OSS_HOMEPAGE_PUBLIC_BASE_URL` 环境变量。

### 8. 运维前置（用户手动执行，代码不覆盖）

- ~~阿里云 OSS 控制台创建 bucket `qingshichangcun-homepages`（公共读）并绑定自定义域名 `homepages.iyouwc.cn`~~（用户已完成域名绑定）。
- 微信公众平台 uploadFile 合法域名添加 `https://homepages.iyouwc.cn`（前端直传走该域名）。

## 已评估并接受的风险

- **孤儿 zip**：create 模式 homepage_id 预生成不落库，用户拿凭证上传后不提交会残留 ≤3MB 对象（需重新签名才能再传，量可控；后续如需可在 worker 加定期 GC）。
- **新旧数据并存**：以 oss_prefix 前缀 `homepage_unpacked/` 为唯一判别依据分流新旧 bucket，旧主页访问/重新发布/删除均不受影响；旧主页重新发布时新版本写入新 bucket（v2 与旧 v1 分属两 bucket，清理逻辑各自分流）。

## 验证

1. `python -m py_compile` 校验 backend 改动文件。
2. 微信开发者工具：create.vue 新建主页（上传→提交→worker 解压→管理端通过→访问主页，确认 v1 目录在新 bucket）。
3. detail.vue 重新发布 → v2 目录生成、审核通过后版本切换、旧 v1 目录被清理。
4. 删除主页后 OSS 控制台确认 `{uid}/{homepage_id}/` 整目录清空。
5. 旧数据（`homepage_unpacked/` 前缀主页）访问、删除正常。
6. 通用上传接口传 `target_type=homepage_zip` 应被拒绝。
