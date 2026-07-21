# 存储配额充值流程链路

## 文档目的

本文档梳理当前项目中“存储配额充值”相关代码链路，包括前端入口、后端接口、服务函数、微信支付回调、配额入账、订单修复和关联数据集合。

当前充值能力主要服务 `user_storage_quota.storage_limit_bytes`，用于提升用户可上传资源的总存储额度。

## 代码范围

| 层级 | 文件 | 职责 |
| --- | --- | --- |
| 前端入口 | `pages/profile/profile.vue` | 个人中心“在线充值”“兑换码”入口，展示配额概要。 |
| 前端入口 | `pages/profile/storageGallery/storageGallery.vue` | 存储相册页“提升配额”“刷新配额”入口。 |
| 前端组件 | `components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue` | 加载套餐、创建订单、拉起微信支付或展示联系作者提示。 |
| 后端路由 | `backend/modules/profile/router.py` | 配额查询、套餐列表、创建订单、查单、刷新补发、微信回调、兑换码接口。 |
| 后端服务 | `backend/modules/profile/service.py` | 套餐定义、支付计划、微信支付签名/查单/回调解密、订单入账、兑换码入账。 |
| 配额工具 | `backend/shared/file_lifecycle.py` | 初始化用户配额文档。 |
| 上传消费 | `backend/modules/common/router.py` | 上传前检查配额、预占配额、确认上传后转为已用配额。 |
| 集合初始化 | `backend/db/init_mongodb.py` | 初始化配额、套餐、订单、日志相关集合和索引。 |

## 核心数据集合

| 集合 | 主要作用 | 关键字段 |
| --- | --- | --- |
| `user_storage_quota` | 用户当前存储额度和使用情况 | `uid`、`storage_limit_bytes`、`used_bytes`、`reserved_bytes`、`total_paid_quota_bytes`、`total_gift_quota_bytes`、`last_pay_order_no` |
| `storage_quota_packages` | 配额套餐镜像集合 | `package_id`、`package_name`、`quota_bytes`、`price_fen`、`status`、`sort_order` |
| `storage_quota_pay_orders` | 在线充值订单 | `order_no`、`uid`、`package_id`、`quota_bytes`、`amount_fen`、`pay_channel`、`pay_action`、`status`、`quota_granted`、`third_party_trade_no`、`wx_prepay_id` |
| `storage_quota_pay_logs` | 订单操作日志 | `log_id`、`order_no`、`action`、`content`、`operator_type`、`created_at` |
| `storage_quota_redeem_codes` | 存储配额兑换码 | `code`、`quota_bytes`、`status`、`redeemed_uid`、`stop_redeem_at` |
| `messages` | 充值成功系统消息 | `message_type=system_storage_quota_recharge_success`、`biz_key`、`payload` |

## 套餐定义

套餐在 `backend/modules/profile/service.py` 的 `build_storage_quota_package_list()` 中硬编码：

| package_id | 名称 | 配额 | 价格 |
| --- | --- | --- | --- |
| `quota_100m` | `100M 配额包` | `100 * 1024 * 1024` | `2000` 分 |
| `quota_500m` | `500M 配额包` | `500 * 1024 * 1024` | `9500` 分 |
| `quota_1g` | `1G 配额包` | `1024 * 1024 * 1024` | `18000` 分 |

调用 `/get_storage_quota_package_list` 时会先执行 `sync_storage_quota_package_collection()`，把硬编码套餐同步到 `storage_quota_packages` 集合。

## 前端入口链路

### 个人中心入口

1. `pages/profile/profile.vue` 渲染“在线充值”菜单项。
2. 点击后进入 `handleProfileMenuClick('recharge')`。
3. `navigateToRecharge()` 校验已登录后设置 `upgradePopupVisible = true`。
4. 页面挂载 `<storage-quota-upgrade-popup v-model:visible="upgradePopupVisible" @success="handleUpgradeSuccess" />`。
5. `handleUpgradeSuccess()` 当前只执行 `syncQuotaFromLocalCache()`，不会主动请求服务端刷新配额。

### 存储相册入口

1. `pages/profile/storageGallery/storageGallery.vue` 渲染“提升配额”按钮。
2. 点击后执行 `openUpgradePopup()`，打开同一个 `storage-quota-upgrade-popup` 组件。
3. 组件充值成功后触发 `handleUpgradeSuccess(event)`。
4. 当前弹窗组件只会通过事件带出 `orderNo`；如果未来事件里补充 `quotaInfo`，这里会先更新本地配额缓存。
5. 随后执行 `reloadFiles({ showSuccessToast: false })`，重新请求 `/get_user_storage_quota` 和 `/get_my_upload_files`。

### 充值弹窗组件

文件：`components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue`

1. `visible` 变为 `true` 后，`watch()` 触发 `loadPackageList()`。
2. `loadPackageList()` 请求 `/get_storage_quota_package_list`，拿到 `data.list` 后默认选中第一个套餐。
3. 用户点击“立即开通”后执行 `submitOrder()`。
4. `submitOrder()` 调用 `/create_storage_quota_pay_order`，提交：

```json
{
  "package_id": "quota_100m",
  "client_platform": "mp-weixin"
}
```

5. 如果后端返回 `pay_action=requestPayment`，组件调用 `uni.requestPayment()` 拉起微信支付。
6. 如果后端返回 `pay_action=contact`，组件展示 `contact_message`，提示联系作者手动开通。
7. 组件支付成功后只触发 `success` 事件并关闭弹窗，真正入账依赖微信支付回调或后续刷新接口。

## 后端接口链路

### 查询当前配额

接口：`POST /get_user_storage_quota`

路由：`backend/modules/profile/router.py#get_user_storage_quota`

流程：

1. 校验 `accessToken`。
2. 读取当前 `uid`。
3. 调用 `get_or_init_user_storage_quota(uid)` 获取或初始化 `user_storage_quota`。
4. 调用 `build_storage_quota_quota_response()` 计算返回字段。

返回核心字段：

```json
{
  "uid": "用户 UID",
  "storage_limit_bytes": 20971520,
  "total_gift_quota_bytes": 0,
  "total_paid_quota_bytes": 0,
  "used_bytes": 0,
  "reserved_bytes": 0,
  "remaining_bytes": 20971520,
  "usage_percent": 0,
  "remaining_percent": 100
}
```

### 获取充值套餐

接口：`POST /get_storage_quota_package_list`

路由：`backend/modules/profile/router.py#get_storage_quota_package_list`

流程：

1. 调用 `sync_storage_quota_package_collection()` 同步套餐集合。
2. 调用 `build_storage_quota_package_list()` 获取套餐列表。
3. 按 `sort_order` 排序后返回。

### 创建充值订单

接口：`POST /create_storage_quota_pay_order`

路由：`backend/modules/profile/router.py#create_storage_quota_pay_order`

流程：

1. 校验 `accessToken`。
2. 调用 `ensure_experience_user_action_allowed()`，禁止体验用户操作。
3. 读取 `package_id` 和 `client_platform`。
4. 调用 `get_storage_quota_package(package_id)` 校验套餐存在且启用。
5. 调用 `get_user_auth_by_uid(current_uid)` 读取认证信息。
6. 调用 `resolve_storage_quota_pay_plan(client_platform, auth_document)` 决定支付方式。
7. 调用 `build_storage_quota_order_document()` 构造 `storage_quota_pay_orders` 订单，初始状态为 `pending`，`quota_granted=false`。
8. 插入 `storage_quota_pay_orders`。
9. 插入 `storage_quota_pay_logs`，`action=create_order`。
10. 根据 `pay_action` 返回不同结果。

支付计划规则：

| client_platform | 条件 | pay_channel | pay_action | 说明 |
| --- | --- | --- | --- | --- |
| `mp-weixin` | `WX_STORAGE_PAY_ENABLED=1` 且微信支付配置完整 | `wx_jsapi` | `requestPayment` | 创建微信 JSAPI 预支付单并返回前端支付参数。 |
| `mp-weixin` | `WX_STORAGE_PAY_ENABLED` 未启用 | `manual_contact` | `contact` | 创建订单后提示联系作者手动开通。 |
| `h5` | 当前实现 | `manual_contact` | `contact` | 不走在线支付。 |
| `app-plus` | 当前实现 | `manual_contact` | `contact` | 不走在线支付。 |
| `mp-toutiao` | 当前实现 | `manual_contact` | `contact` | 不走在线支付。 |
| 其他平台 | 当前实现 | `manual_contact` | `contact` | 不走在线支付。 |

### 微信 JSAPI 下单

函数：`create_wechat_storage_quota_jsapi_order(order_document, pay_plan)`

流程：

1. 调用 `validate_wechat_pay_runtime_config()` 校验微信支付运行配置。
2. 使用 `WX_APPID`、`WX_PAY_MCHID`、`WX_PAY_NOTIFY_URL`、订单金额、用户 `wx_openid` 构造 `/v3/pay/transactions/jsapi` 请求体。
3. 调用 `build_wechat_pay_authorization()` 生成微信支付 V3 签名请求头。
4. 请求 `https://api.mch.weixin.qq.com/v3/pay/transactions/jsapi`。
5. 成功后拿到 `prepay_id`。
6. 调用 `build_wechat_pay_client_params()` 生成前端 `uni.requestPayment()` 所需参数。
7. 更新订单 `wx_prepay_id`，清空 `pay_error_message`。
8. 插入日志 `action=create_wechat_jsapi`。
9. 返回 `timeStamp`、`nonceStr`、`package`、`signType`、`paySign` 给前端。

微信支付相关环境变量位于 `backend/config.py`：

| 配置 | 用途 |
| --- | --- |
| `WX_APPID` | 微信小程序 appid，也是微信支付 JSAPI 下单参数。 |
| `WX_STORAGE_PAY_ENABLED` | 是否启用微信在线支付。 |
| `WX_PAY_MCHID` | 微信支付商户号。 |
| `WX_PAY_CERT_SERIAL_NO` | 商户 API 证书序列号。 |
| `WX_PAY_PRIVATE_KEY_PATH` / `WX_PAY_PRIVATE_KEY` | 商户私钥来源。 |
| `WX_PAY_API_V3_KEY` | 回调资源解密密钥，要求 32 位。 |
| `WX_PAY_NOTIFY_URL` | 微信支付回调地址。 |
| `WX_PAY_PUBLIC_KEY_ID` | 可选，用于校验回调头部 serial。 |
| `WX_PAY_PUBLIC_KEY_PATH` / `WX_PAY_PLATFORM_CERT_PATH` | 微信支付回调验签公钥或平台证书。 |

### 前端拉起支付

函数：`storage-quota-upgrade-popup.vue#requestWechatPayment`

流程：

1. 后端返回 `pay_action=requestPayment`。
2. 前端调用 `uni.requestPayment({ provider: 'wxpay', timeStamp, nonceStr, package, signType, paySign })`。
3. 用户完成支付后，前端展示“支付完成”。
4. 前端触发 `success` 事件并关闭弹窗。
5. 订单最终是否入账以后端微信支付回调或查单修复结果为准。

## 微信支付回调入账链路

接口：`POST /storage_quota_pay_notify`

路由：`backend/modules/profile/router.py#storage_quota_pay_notify`

流程：

1. 读取微信支付回调原始 body。
2. 读取请求头：
   - `Wechatpay-Timestamp`
   - `Wechatpay-Nonce`
   - `Wechatpay-Signature`
   - `Wechatpay-Serial`
3. 如果配置了 `WX_PAY_PUBLIC_KEY_ID`，校验回调 `serial` 是否一致。
4. 调用 `verify_wechat_pay_callback_signature()` 验签。
5. 解析 `resource`。
6. 调用 `decrypt_wechat_pay_resource()` 解密资源，得到微信支付交易数据。
7. 读取：
   - `out_trade_no` -> 本地 `order_no`
   - `trade_state`
   - `transaction_id`
   - `amount.total`
8. 查询 `storage_quota_pay_orders`。
9. 校验回调金额是否等于订单 `amount_fen`。
10. 如果订单已经 `status=paid` 且 `quota_granted=true`，直接返回成功，保证幂等。
11. 如果 `trade_state != SUCCESS`：
    - 更新订单 `status=failed`
    - 写入 `pay_error_message`
    - 插入日志 `action=pay_failed_notify`
    - 返回微信 `SUCCESS`
12. 如果 `trade_state=SUCCESS`，调用 `mark_storage_quota_order_paid()` 入账。
13. 入账成功后，把回调原文写入订单 `notify_raw`。
14. 返回微信 `{'code': 'SUCCESS', 'message': '成功'}`。

## 配额入账核心逻辑

函数：`mark_storage_quota_order_paid(order_document, third_party_trade_no, paid_at)`

该函数是在线充值最终增加额度的核心函数。

事务内操作：

1. 使用条件 `{'order_no': order_no, 'quota_granted': {'$ne': True}}` 更新订单，避免重复发放。
2. 把订单设置为：
   - `status=paid`
   - `pay_success_at=paid_time_text`
   - `third_party_trade_no=微信 transaction_id`
   - `quota_granted=true`
   - `quota_granted_at=paid_time_text`
   - `pay_error_message=''`
3. 对 `user_storage_quota` 执行 `$inc`：
   - `storage_limit_bytes += quota_bytes`
   - `total_paid_quota_bytes += quota_bytes`
4. 对 `user_storage_quota` 执行 `$set`：
   - `last_pay_order_no=order_no`
5. 插入 `storage_quota_pay_logs`，`action=pay_success`。

事务外操作：

1. 调用 `build_storage_quota_recharge_success_message()` 构造充值成功系统消息。
2. 插入 `messages` 集合。
3. 即使系统消息插入失败，也不会回滚已完成的订单和配额入账。

幂等规则：

- 如果订单已经是 `status=paid` 且 `quota_granted=true`，函数直接返回成功。
- 事务更新订单时带 `quota_granted != true` 条件，避免同一订单重复增加 `storage_limit_bytes`。

## 查单与补发链路

### 单订单查单

接口：`POST /get_storage_quota_pay_order_status`

用途：查询某个订单状态；如果订单未完成或未发放配额，会尝试主动查微信订单。

流程：

1. 校验 `accessToken`。
2. 用当前用户 `uid` 和 `order_no` 查询订单，防止查询别人的订单。
3. 如果订单不是 `paid + quota_granted=true`，调用 `refresh_storage_quota_order_status(order_document)`。
4. 对微信 JSAPI 订单调用 `query_wechat_storage_quota_order()` 查单。
5. 如果微信返回 `SUCCESS` 且金额匹配，调用 `mark_storage_quota_order_paid()` 补发配额。
6. 如果订单已支付且已发放，返回最新 `quota_info`。

当前前端代码中没有看到正式轮询调用该接口，属于“支付轮询预留”。

### 用户维度刷新补发

接口：`POST /refresh_user_storage_quota_orders`

前端入口：`pages/profile/storageGallery/storageGallery.vue#refreshQuotaGrantStatus`

用途：修复“微信已支付，但回调未成功处理或配额未到账”的订单。

流程：

1. 校验 `accessToken`。
2. 禁止体验用户操作。
3. 调用 `repair_user_storage_quota_paid_orders(current_uid)`。
4. 查询当前用户最近 10 条待修复订单：
   - `pay_channel=wx_jsapi`
   - `status=pending`，或 `status=paid` 但 `quota_granted != true`
5. 逐个调用微信查单。
6. 如果微信返回 `SUCCESS` 且金额匹配，调用 `mark_storage_quota_order_paid()` 补发配额。
7. 返回 `repaired_count`、`repaired_order_list` 和最新 `quota_info`。

## 兑换码入账链路

兑换码不是在线支付，但也会增加用户存储额度，和充值共用 `user_storage_quota`。

前端入口：`pages/profile/profile.vue` 的“兑换码”菜单。

接口：`POST /redeem_storage_quota_code`

服务函数：`redeem_storage_quota_code(uid, redeem_code)`

流程：

1. 前端输入兑换码，转大写后提交 `redeem_code`。
2. 后端校验登录和体验用户限制。
3. 调用 `normalize_storage_quota_redeem_code()` 规范化兑换码。
4. 初始化或读取 `user_storage_quota`。
5. 在事务中从 `storage_quota_redeem_codes` 查找：
   - `code=safe_code`
   - `status=active`
   - `redeemed_uid=''`
   - `stop_redeem_at > now`
6. 找到后标记为 `status=redeemed`，写入 `redeemed_uid` 和 `redeemed_at`。
7. 对 `user_storage_quota` 执行 `$inc`：
   - `storage_limit_bytes += quota_bytes`
   - `total_gift_quota_bytes += quota_bytes`
8. 返回最新 `quota_info`。

## 配额如何被消费

充值只增加 `storage_limit_bytes`，真正占用发生在上传链路。

### 上传前预占

接口：`POST /get_oss_upload_signature`

位置：`backend/modules/common/router.py#get_oss_upload_signature`

流程：

1. 调用 `get_or_init_user_storage_quota(current_uid)`。
2. 调用 `check_user_storage_quota(quota_document, file_size)` 检查剩余空间。
3. 创建 `upload_files` 记录，状态为 `pending`。
4. 对 `user_storage_quota` 执行：

```text
$inc.reserved_bytes += file_size
```

### 上传确认后转已用

接口：`POST /confirm_oss_upload`

位置：`backend/modules/common/router.py#confirm_oss_upload`

流程：

1. 校验上传记录归属和状态。
2. 更新 `upload_files` 为已上传记录。
3. 对 `user_storage_quota` 执行：

```text
$inc.reserved_bytes -= file_size
$inc.used_bytes += file_size
```

## 订单状态流转

```text
创建订单
  -> status=pending, quota_granted=false

微信 JSAPI 下单成功
  -> wx_prepay_id=prepay_id
  -> status 仍为 pending

微信回调 SUCCESS 或查单 SUCCESS
  -> mark_storage_quota_order_paid()
  -> status=paid
  -> quota_granted=true
  -> user_storage_quota.storage_limit_bytes 增加
  -> user_storage_quota.total_paid_quota_bytes 增加

微信回调非 SUCCESS 或查单终态失败
  -> status=failed
  -> pay_error_message=失败原因
```

## 当前现状与注意事项

- 当前真正自动入账的在线支付通道只有 `mp-weixin + WX_STORAGE_PAY_ENABLED=1 + 微信支付配置完整`。
- `manual_contact` 路径只创建订单并提示联系作者，代码里没有独立的后台“手动确认收款并发放配额”接口。
- `storage-quota-upgrade-popup` 在 `uni.requestPayment()` 成功后不会立即查单，只触发 `success` 事件；最终到账依赖微信回调或用户在存储相册页点击“刷新配额”。
- `pages/profile/profile.vue#handleUpgradeSuccess()` 当前只读本地缓存，不会主动请求 `/get_user_storage_quota`，所以从个人中心弹窗支付后，页面上的配额展示可能不会立刻刷新。
- `pages/profile/storageGallery/storageGallery.vue#handleUpgradeSuccess()` 会调用 `reloadFiles()`，因此从存储相册页充值后会重新拉取服务端配额。
- `messages` 成功消息字段里存在 `carete_at` 拼写，和当前消息集合索引保持一致，暂不建议单独改名。
- `storage_quota_pay_orders` 的索引里定义了 `transaction_id`，但当前订单字段实际写入的是 `third_party_trade_no`；如后续依赖交易号查询，应统一字段或补充索引。

## 建议后续优化

- 支付成功后前端增加 `/get_storage_quota_pay_order_status` 轮询，拿到 `paid + quota_info` 后再提示到账。
- `profile.vue#handleUpgradeSuccess()` 改为主动调用 `/get_user_storage_quota`，避免个人中心配额展示滞后。
- 为 `manual_contact` 增加后台管理接口或脚本，统一执行“标记订单已支付 + 增加配额 + 写日志”。
- 给 `storage_quota_redeem_codes` 补充集合初始化和索引，至少包括 `code` 唯一索引、`status` 索引、`stop_redeem_at` 索引。
- 统一 `transaction_id` / `third_party_trade_no` 字段命名，减少后续查账歧义。
