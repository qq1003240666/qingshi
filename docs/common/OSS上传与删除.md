# 通用模块 · OSS 上传与删除 — 业务流程梳理

> **文档定位**：场景级执行说明 —— 按「页面操作 → 接口调用 → 字段变化」串联单个功能，保留操作步骤级细节，不复述产品规则。
> **模块文档**：[模块功能说明](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/模块功能说明.md)（30 秒索引）｜[产品文档](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/产品文档.md)（用户可见行为 / 权限 / 限额）｜[技术设计](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/技术设计.md)（接口 / 字段 / 调用链）
> **口径优先级**：代码 > `collections.json` > 模块三件套 > 本文件。若本文与代码不一致，以代码为准，并回改本文与三件套。

> 本文件描述文件上传到阿里云 OSS 和从 OSS 删除文件的端到端业务流程，包括前端直传、上传记录生命周期、配额预占与回收。
> 关联代码：[common/router.py](file:///E:/Desktop/项目2/青史/核心代码/backend/modules/common/router.py#L144)、[common/service.py](file:///E:/Desktop/项目2/青史/核心代码/backend/modules/common/service.py#L334)、[file_lifecycle.py](file:///E:/Desktop/项目2/青史/核心代码/backend/shared/file_lifecycle.py)。

---

## 一、流程总览

OSS 上传采用 **前端直传 + 后端签名** 模式：后端生成上传策略签名，前端直接 POST 文件到 OSS，上传成功后调用后端确认接口完成入库。

```
┌──────────────────────────────────────────────────────────┐
│                     上传流程                              │
│                                                          │
│  前端                       后端                       OSS  │
│   │                          │                          │  │
│   │  1. POST /get_oss_upload_signature                  │  │
│   │  { biz_type, of_uid, file_name, file_size,           │  │
│   │    file_ext, content_type }                          │  │
│   ├─────────────────────────▶│                          │  │
│   │                          │  校验 token + 配额        │  │
│   │                          │  生成 upload_file_id      │  │
│   │                          │  生成 object_key          │  │
│   │                          │  build_oss_post_signature │  │
│   │                          │  写 upload_files(pending) │  │
│   │                          │  预占配额 reserved_bytes  │  │
│   │◀─────────────────────────┤                          │  │
│   │  { host, object_key, form_data:{policy,signature,   │  │
│   │    OSSAccessKeyId, key, success_action_status} }    │  │
│   │                          │                          │  │
│   │  2. POST {host}  (FormData 直传)                     │  │
│   ├─────────────────────────────────────────────────────▶│  │
│   │                          │                          │  │
│   │  3. POST /confirm_oss_upload                        │  │
│   │  { upload_file_id, object_key }                      │  │
│   ├─────────────────────────▶│                          │  │
│   │                          │  校验记录归属+过期         │  │
│   │                          │  upload_files status→active│ │
│   │                          │  配额: reserved-=size,    │  │
│   │                          │        used+=size         │  │
│   │                          │  更新目标业务文档字段      │  │
│   │                          │  触发媒体审核             │  │
│   │◀─────────────────────────┤                          │  │
│   │  { url, usage_status, audit_status, status }        │  │
└──────────────────────────────────────────────────────────┘
```

```
┌──────────────────────────────────────────────────────────┐
│                     删除流程                              │
│                                                          │
│  前端                       后端                       OSS  │
│   │                          │                          │  │
│   │  POST /delete_oss_file                               │  │
│   │  { upload_file_id } (或其他定位字段)                  │  │
│   ├─────────────────────────▶│                          │  │
│   │                          │  get_upload_file_for_delete│ │
│   │                          │  → 查可删除的 upload_file  │  │
│   │                          │  delete_oss_object(key)   │  │
│   │◀─────────────────────────────────────────────────────┤  │
│   │                          │  删除 upload_files 记录   │  │
│   │                          │  配额: used-=size         │  │
│   │                          │  清空目标业务文档字段      │  │
│   │◀─────────────────────────┤                          │  │
│   │  { upload_file_id, object_key, url }                 │  │
└──────────────────────────────────────────────────────────┘
```

---

## 二、上传流程详细步骤

### 步骤 1：获取上传签名（`/get_oss_upload_signature`）

| 步骤 | 动作 | 说明 |
|------|------|------|
| 1 | 校验 OSS 运行时配置 | `validate_oss_runtime_config()` 检查 AK/SK/Bucket/Endpoint |
| 2 | JWT 鉴权 | `require_valid_token`，体验用户被拦截（`ensure_experience_user_action_allowed('upload')`） |
| 3 | 校验上传请求 | `validate_single_upload_request` 校验 `biz_type`、`file_size`、扩展名等 |
| 4 | 配额检查 | `check_user_storage_quota` 确保剩余配额足够 |
| 5 | 生成上传 ID | `generate_upload_file_id()` |
| 6 | 生成 OSS 对象键 | `build_oss_object_key(uid, biz_type, of_uid, file_ext)` |
| 7 | 生成 POST 签名 | `build_oss_post_signature(object_key, expire_ts, file_size)` |
| 8 | 写上传记录 | `upload_files` 插入文档，`status='pending'`、`usage_status='pending'`、`audit_status='pending'` |
| 9 | 预占配额 | `user_storage_quota.reserved_bytes += file_size` |
| 10 | 返回签名 | `{ provider, bucket, host, expire_at, upload_file_id, object_key, public_url, form_data }` |

### 步骤 2：前端直传 OSS

前端用步骤 1 返回的 `form_data` 构造 FormData，直接 POST 到 `host`：

**最小可用调用卡片**：

- **URL**：`POST {host}`（host 由后端返回，通常为 `https://{bucket}.{endpoint}`）
- **Content-Type**：`multipart/form-data`
- **FormData 字段**：

| 字段 | 来源 | 说明 |
|------|------|------|
| `OSSAccessKeyId` | form_data.OSSAccessKeyId | 阿里云 AccessKey ID |
| `policy` | form_data.policy | Base64 编码的上传策略 |
| `Signature` | form_data.signature | HMAC-SHA1 签名 |
| `key` | form_data.key | OSS 对象键（object_key） |
| `success_action_status` | form_data.success_action_status | 固定 `'200'` |
| `file` | 前端文件对象 | 要上传的文件 |

**签名策略内容**（policy 解码后）：

```json
{
  "expiration": "2026-10-02T12:35:00.000Z",
  "conditions": [
    {"bucket": "your-bucket"},
    {"key": "uid/of_uid/biz_type/20261002123000_ab12cd.jpg"},
    {"success_action_status": "200"},
    ["content-length-range", 0, 1048576]
  ]
}
```

签名有效期由 `OSS_UPLOAD_EXPIRE_SECONDS` 控制（默认 300 秒）。

### 步骤 3：确认上传（`/confirm_oss_upload`）

| 步骤 | 动作 | 说明 |
|------|------|------|
| 1 | JWT 鉴权 + 体验用户拦截 | — |
| 2 | 校验上传记录 | `upload_file_id`、`object_key` 匹配，归属当前用户 |
| 3 | 状态校验 | `status` 必须为 `pending`，否则不可重复确认 |
| 4 | 过期校验 | `is_pending_upload_file_expired` 检查记录是否过期 |
| 5 | 目标校验 | `get_upload_target_document` + `can_operate_upload_target` 确认目标存在且有权限 |
| 6 | 构建文件信息 | `build_uploaded_file_info` 生成 `url`（OSS 公开 URL） |
| 7 | 更新上传记录 | `status='active'`（头像类 `usage_status='active'`，其他 `usage_status='pending'`） |
| 8 | 配额结算 | `reserved_bytes -= file_size`，`used_bytes += file_size` |
| 9 | 更新目标文档 | `resolve_target_update_data(biz_type, url, remove=False)` 写入对应业务字段 |
| 10 | 头像历史清理 | 头像类上传触发 `cleanup_avatar_directory_history` 删除旧头像 |
| 11 | 媒体审核 | `should_start_media_audit_for_upload_file` 决定是否触发审核 |

---

## 三、删除流程详细步骤（`/delete_oss_file`）

| 步骤 | 动作 | 说明 |
|------|------|------|
| 1 | JWT 鉴权 + 体验用户拦截 | — |
| 2 | 查找可删除记录 | `get_upload_file_for_delete(uid, request_data)` 按 `upload_file_id` 或其他定位字段查询 |
| 3 | 删除 OSS 对象 | `delete_oss_object(object_key)` 发 HTTP DELETE 到 OSS |
| 4 | 删除上传记录 | `upload_files` 集合 `delete_one` |
| 5 | 回收配额 | `user_storage_quota.used_bytes -= file_size` |
| 6 | 清空目标字段 | `resolve_target_update_data(biz_type, url, remove=True)` 清空业务文档中的文件引用 |

---

## 四、upload_files 生命周期

### 状态字段

| 字段 | 取值 | 说明 |
|------|------|------|
| `status` | `pending` / `active` | 上传记录状态：pending=未确认，active=已确认 |
| `usage_status` | `pending` / `active` / `disabled` | 使用状态：pending=未启用，active=已启用，disabled=已禁用 |
| `audit_status` | `pending` / `approved` / `rejected` / `none` | 审核状态 |

### 状态流转

```
get_oss_upload_signature: status=pending, usage_status=pending, audit_status=pending
        │
        ▼
confirm_oss_upload: status=active
        │
        ├─ 头像类(biz_type=avatar/tmp_avatar): usage_status=active
        └─ 其他类: usage_status=pending（由业务调用 batch_set_upload_files_usage_status 启用）
        │
        ▼
媒体审核回调: audit_status=approved/rejected
        │
        ▼
delete_oss_file: 删除记录
```

### Object Key 规则

`build_oss_object_key(uid, biz_type, of_uid, file_ext)`：

```
{uid}/{of_uid}/{biz_type}/{yyyyMMddHHmmss}_{random_hex}.{ext}
```

示例：`u_abc123/u_abc123/avatar/20261002123000_ab12cd.jpg`

---

## 五、配额管理

| 时机 | 操作 | 字段 |
|------|------|------|
| 获取上传签名 | 预占 | `reserved_bytes += file_size` |
| 确认上传 | 结算 | `reserved_bytes -= file_size`，`used_bytes += file_size` |
| 删除文件 | 回收 | `used_bytes -= file_size` |

> 配额计算口径：`剩余配额 = storage_limit_bytes - used_bytes - reserved_bytes`。预占机制防止用户并发上传超额。

---

## 六、涉及的数据库集合

| 集合 | 读/写 | 说明 |
|------|-------|------|
| `upload_files` | 写 | 上传记录（创建、更新、删除） |
| `user_storage_quota` | 写 | 配额预占/结算/回收 |
| `user_profile` / `tmp_user_profile` / `org_profile` | 写 | 目标业务文档的文件字段更新 |

---

## 七、异常分支与兜底

| 异常场景 | 处理方式 |
|----------|----------|
| OSS 配置缺失 | `validate_oss_runtime_config` 返回 500 |
| 配额不足 | `check_user_storage_quota` 返回 500 |
| 上传记录过期未确认 | `is_pending_upload_file_expired` 返回 400，需重新申请签名 |
| 确认时记录不匹配 | 返回 400/500，不修改库 |
| OSS 删除失败 | 返回 500，不删除 upload_files 记录（保留记录供重试） |
| 头像历史清理失败 | 仅记 warning 日志，不影响主流程 |
| 媒体审核失败 | 不影响文件上传，仅 audit_status 不变 |
