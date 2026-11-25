# worker 定时任务

> `backend/worker.py` 进程。3 条定时规则 + 1 秒 tick 驱动 + docker-compose 独立容器。

---

## 一、架构

```
worker.py（独立进程，单独 docker-compose 服务）
    │
    ├─ Rule1（每周一 00:00）→ MongoDB 全量备份
    ├─ Rule2（每小时整点）  → MongoDB 增量备份
    ├─ Rule3（每 10 秒）    → homepage_unpack_tasks 轮询解压
    │
    └─ tick_interval = 1 秒
```

不走 APScheduler，纯标准库 `datetime` + `time.sleep(1)` 驱动。

---

## 二、Rule1：MongoDB 全量备份

| 项 | 值 |
|---|---|
| 触发 | 每周一 00:00 |
| 命令 | `mongodump --oplog --uri <MONGODB_URI> --archive=/tmp/qingshi_full_<date>.tar.gz` |
| 产物 | `/tmp/qingshi_full_<date>.tar.gz` |
| 后续 | 自动上传到 OSS `mongodb/<date>/full/` 目录，然后本地清理 |
| 逻辑文件 | `backend/shared/backup_utils.py → run_full_backup()` |

**注意**：必须用 `--oplog` 参数（增量备份依赖 oplog.rs 集合），且必须开启 MongoDB replication。

---

## 三、Rule2：MongoDB 增量备份

| 项 | 值 |
|---|---|
| 触发 | 每小时整点 |
| 命令 | `mongodump --uri <MONGODB_URI> --collection oplog.rs --archive=/tmp/qingshi_incr_<date>.tar.gz` |
| 产物 | `/tmp/qingshi_incr_<date>.tar.gz` |
| 后续 | 自动上传到 OSS `mongodb/<date>/incr/` 目录，本地保留 24 小时 |
| 逻辑文件 | `backend/shared/backup_utils.py → run_incr_backup()` |

---

## 四、Rule3：homepage_unpack_tasks 轮询

| 项 | 值 |
|---|---|
| 触发 | 每 10 秒 |
| 查询 | `homepage_unpack_tasks.find({ status: 'pending' }).sort({ create_ts: 1 })` |
| 解压 | 从 OSS_HOMEPAGE_BUCKET 下载 ZIP → 解压到临时目录 → 改写 OSS |
| 扫描 | 静态安全检查（外联域名白名单、iframe 白名单、script src 白名单） |
| 状态机 | pending → unpacking → (unpacked + 静态扫描通过) → pending_review |
| 逻辑文件 | `backend/modules/homepage/service.py → process_next_unpack_task()` |

**失败怎么办**：解压失败 / 扫描不通过 → `homepage_unpack_tasks.status = failed` + 写入 `homepage_unpack_tasks.error` 字段。管理员在审核列表中可见。

---

## 五、手动触发

```bash
# 全量备份（手动）
docker exec qingshi_work python -c "from backend.shared.backup_utils import run_full_backup; run_full_backup()"

# 增量备份（手动）
docker exec qingshi_work python -c "from backend.shared.backup_utils import run_incr_backup; run_incr_backup()"

# 立即触发 homepage 解压轮询（调试用）
docker exec qingshi_work python -c "
from backend.db.mongodb_utils import get_mongodb_client
from backend.modules.homepage.service import process_next_unpack_task
client = get_mongodb_client()
process_next_unpack_task(client, limit=5)
"
```

---

## 六、Docker 部署

| 服务名 | 用途 | 入口 |
|---|---|---|
| `qingshi_work` | 定时任务 | `python worker.py` |

worker 容器**必须**能访问：
- MongoDB（同集群）
- OSS（AK/SK 环境变量）
- filesystem 临时目录（`/tmp` 有写入权限）

---

## 七、未来可能加的定时任务（TODO）

| 任务 | 触发 | 用途 |
|---|---|---|
| TTS 用量每月重置 | 每月 1 日 00:00 | `ai_tts_usage.monthly_used` 清零 |
| 体验用户配额月更 | 每月 1 日 | 体验用户存储配额重置 |
| OSS 孤儿文件清理 | 每周日 | OSS 上存在但 `upload_files` 记录不存在的文件清理 |
| 老 token 清理 | 每天凌晨 3 点 | `refresh_tokens` 中超期 7 天以上的记录 |

**新增规则必须**：
1. 在 worker.py 的 `Rule` 列表里注册
2. 逻辑实现放到对应的 module/service 或 shared/
3. 同步更新本文件

---

_最后更新：2026-11-13_
