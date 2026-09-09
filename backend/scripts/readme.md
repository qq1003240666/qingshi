# scripts

后端运维脚本目录。

## generate\_redeem\_codes.py

存储配额兑换码管理脚本（交互式），支持生成和查询兑换码。

### 用法

```bash
cd backend

# 交互式主菜单（推荐）
python scripts/generate_redeem_codes.py

# 直接进入生成模式
python scripts/generate_redeem_codes.py --mode gen

# 直接进入查询模式
python scripts/generate_redeem_codes.py --mode query
```

### 主菜单

```
1. 生成兑换码
2. 查询兑换码
0. 退出
```

### 生成模式交互项

| 项目 | 说明 | 默认值 |
| --- | --- | --- |
| 配额大小(MB) | 兑换码对应的配额 | 必填 |
| 过期天数 | 兑换码过期时间 | 7 |
| 备注 | 为什么生成此兑换码 | 空 |
| 兑换提示语 | 用户兑换成功后前端显示的文案 | 您的配额已增加 |
| 创建人 | 谁生成的此兑换码 | system |
| 生成数量 | 批量生成数量 | 1 |

### 查询模式交互项

| 项目 | 说明 | 默认值 |
| --- | --- | --- |
| 查询条数 | 查询最近 N 条记录 | 10 |
| 筛选状态 | 全部 / 未领取 / 已领取 / 已过期 | 全部 |

### 查询返回字段

| 字段 | 说明 |
| --- | --- |
| 兑换码 | code |
| 配额 | quota\_bytes |
| 生成时间 | created\_at |
| 创建人 | created\_by |
| 是否领取 | 状态（未领取/已领取/已过期） |
| 领取时间 | redeemed\_at |
| 领取人UID | redeemed\_uid |
| 过期时间 | stop\_redeem\_at\_text |
| 备注 | note |

## get\_paid\_orders.py

查询已支付成功的订单，支持 **存储配额充值**（`storage_quota_pay_orders`）和 **主页充值**（`homepage_pay_orders`）两个集合。

### 用法

```bash
cd backend

# 查询所有已支付订单
python scripts/get_paid_orders.py

# 按用户 uid 过滤
python scripts/get_paid_orders.py --uid <uid>

# 查询最近 N 天的订单
python scripts/get_paid_orders.py --days 7

# 只查存储配额订单
python scripts/get_paid_orders.py --collection storage

# 只查主页充值订单
python scripts/get_paid_orders.py --collection homepage

# 导出 CSV 文件
python scripts/get_paid_orders.py --export-csv
```

### 参数

| 参数             | 说明                                  | 默认值     |
| -------------- | ----------------------------------- | ------- |
| `--uid`        | 按用户 uid 过滤                          | 无（查全部）  |
| `--days`       | 查询最近 N 天的订单                         | 无（不限时间） |
| `--min-amount` | 最低金额过滤（单位：分）                        | 0       |
| `--collection` | 查询集合：`all` / `storage` / `homepage` | `all`   |
| `--limit`      | 每集合最多返回条数                           | 100     |
| `--export-csv` | 导出为 `paid_orders_export.csv`        | 不导出     |

## restore\_from\_oss.py

从 OSS 恢复 MongoDB 备份（全量+增量），统一安全模式。

- 先恢复到临时库（默认 `qingshi_bak`），对比差异后再替换生产库
- 支持全量+增量回放，恢复粒度为小时级

日志输出到 `backend/logs/restore.log`。

### 用法

```bash
cd backend

# 交互模式（推荐）：选时间点 → 下载 → 恢复 → 比对 → 确认 → 替换
python scripts/restore_from_oss.py

# 恢复指定文件（跳过周目录选择）
python scripts/restore_from_oss.py --restore mongo-full-20260907-0000.tar.gz

# 保留旧库（重命名为 qingshi_old_<时间戳>）
python scripts/restore_from_oss.py --keep-old

# 跳过恢复前快照
python scripts/restore_from_oss.py --no-snapshot

# 跳过交互确认
python scripts/restore_from_oss.py --yes

# 指定临时库名
python scripts/restore_from_oss.py --target-db my_bak
```

### 参数

| 参数              | 说明                              | 默认值         |
| --------------- | ------------------------------- | ----------- |
| `--restore`     | 指定全量备份文件名（跳过周目录选择）         | 无           |
| `--target-db`   | 临时库名                           | `qingshi_bak` |
| `--keep-old`    | 保留旧库（重命名为 `<库名>_old_<时间戳>`）  | 关闭          |
| `--no-snapshot` | 跳过恢复前快照                        | 创建快照        |
| `--yes` / `-y`  | 跳过全部交互确认                       | 需确认         |

### 恢复流程

1. **选择时间点**：列出 OSS 所有周目录（周一日期）→ 用户选择
2. **创建快照**：恢复前对当前库做 mongodump 作为回滚点
3. **下载文件**：从 OSS 下载该周的全量 + 所有增量备份
4. **全量恢复**：mongorestore 到临时库（`--nsFrom/--nsTo` 做命名空间映射）
5. **增量回放**：改写 oplog 命名空间后逐个 `mongorestore --oplogReplay` 回放
6. **数据比对**：对比生产库 vs 临时库的文档数 + 索引定义
7. **用户确认**：展示差异，等待确认
8. **保留旧库**（`--keep-old`）：生产库集合 rename 到 `<库名>_old_<ts>`
9. **库名替换**：`renameCollection` 逐个集合从临时库搬到生产库

---

## 手动备份（worker.py.py）

worker.py 位于 `backend/` 下，提供手动触发备份的命令：

```bash
cd backend

# 手动执行一次全量备份（mongodump --oplog → tar.gz → 上传 OSS）
python worker.py.py --backup-now

# 手动执行一次增量备份（导出最近 60 分钟 oplog）
python worker.py.py --backup-now-incr
```

日志输出到 `backend/logs/worker.py.log` 和 `backend/logs/backup.log`。

