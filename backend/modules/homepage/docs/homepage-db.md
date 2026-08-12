# 个人主页空间（homepage）数据库结构

本模块新增 5 个集合，全部在 `init_mongodb.py` 的 `COLLECTION_DEFINITIONS` 末尾追加，不影响现有集合。

## 1. user_homepages — 主页记录

| 字段 | 类型 | 说明 |
|---|---|---|
| homepage_id | string | 主键，`home_YYYYMMDDHHMMSS_xxxxxx` |
| uid | string | 上传发起人（来自 token） |
| of_uid | string | 主页归属对象（正式或 tmp uid） |
| target_type | string | `user_profile` / `tmp_user_profile` |
| title | string | 主页标题 |
| description | string | 主页描述 |
| version | int | 版本号，重新上传自增 |
| status | string | `draft` / `pending_audit` / `active` / `rejected` / `deleted` |
| upload_file_id | string | 关联 upload_files 集合 |
| oss_object_key | string | 原始 ZIP 在 OSS 的 object_key |
| oss_url | string | 原始 ZIP 公网访问 URL |
| entry_object_key | string | 审核通过后的入口 index.html 的 object_key |
| file_manifest | array | 审核通过后的文件清单 |
| file_size | int | ZIP 文件大小 |
| bind_share_id | string | 绑定的生涯分享 share_id |
| audit_task_id | string | 审核任务 id |
| audit_source | string | 审核来源 |
| audit_result_suggest | string | `pass` / `risky` |
| reject_reason | string | 拒绝原因 |
| pay_order_no | string | 关联的支付订单号 |
| agreement_version | string | 确认的协议版本 |
| agreement_confirmed_at | string | 确认时间 |
| published_at | string | 发布时间 |
| view_count | int | 浏览数 |
| report_count | int | 举报数 |
| created_at | string | 创建时间 |
| updated_at | string | 更新时间 |

索引：
- `homepage_id` 唯一
- `uid` + `created_at` 降序
- `of_uid` + `status`
- `pay_order_no`（sparse）
- `status` + `created_at` 降序

## 2. homepage_audit_logs — 审核流水

| 字段 | 类型 | 说明 |
|---|---|---|
| audit_log_id | string | 主键 |
| homepage_id | string | 关联主页 |
| uid | string | 发起审核人 |
| audit_source | string | 审核来源（homepage_static） |
| audit_task_id | string | 审核任务 id |
| result | string | `pass` / `reject` |
| details | object | 审核详情（命中规则等） |
| file_count | int | 解压后文件数 |
| total_size | int | 解压后总大小 |
| created_at | string | 审核时间 |

索引：`homepage_id` + `created_at` 降序。

## 3. homepage_reports — 举报记录

| 字段 | 类型 | 说明 |
|---|---|---|
| report_id | string | 主键 |
| homepage_id | string | 被举报主页 |
| reporter_uid | string | 举报人 |
| report_type | string | 举报类型 |
| report_content | string | 举报内容描述 |
| created_at | string | 举报时间 |

索引：`homepage_id` + `created_at` 降序。

## 4. homepage_agreements — 协议确认记录

| 字段 | 类型 | 说明 |
|---|---|---|
| agreement_id | string | 主键 |
| uid | string | 确认人 |
| agreement_version | string | 确认的协议版本 |
| confirmed_at | string | 确认时间 |

索引：`uid` + `agreement_version`（唯一，防止重复确认）。

## 5. homepage_pay_orders — 支付订单

| 字段 | 类型 | 说明 |
|---|---|---|
| order_no | string | 主键，`HP<时间戳><4位>` |
| uid | string | 下单人 |
| amount | int | 金额（分） |
| status | string | `pending` / `paid` / `consumed` / `refunded` |
| homepage_id | string | 消费后回填 |
| prepay_id | string | 微信预支付 id |
| transaction_id | string | 微信支付单号 |
| paid_at | string | 支付时间 |
| created_at | string | 创建时间 |

索引：
- `order_no` 唯一
- `uid` + `created_at` 降序
- `uid` + `status`
- `transaction_id`（sparse）
