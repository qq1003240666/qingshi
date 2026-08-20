# scripts

后端运维脚本目录。

## get_paid_orders.py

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

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--uid` | 按用户 uid 过滤 | 无（查全部） |
| `--days` | 查询最近 N 天的订单 | 无（不限时间） |
| `--min-amount` | 最低金额过滤（单位：分） | 0 |
| `--collection` | 查询集合：`all` / `storage` / `homepage` | `all` |
| `--limit` | 每集合最多返回条数 | 100 |
| `--export-csv` | 导出为 `paid_orders_export.csv` | 不导出 |