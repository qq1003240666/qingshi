# 新成员 30 分钟上手手册

> 给第一次加入项目的同学：从 clone 到跑起来到提交第一个 issue。

---

## 0. 必读文件（前 5 分钟）

| 文件 | 位置 | 为什么先读 |
|---|---|---|
| 项目约束.md | 根目录 | **单一权威源**，所有规则都在这，违反会踩坑 |
| README.md | 根目录 | 项目一句话定位 + 快速开始 3 步 |
| 项目模块说明.md | 根目录 | 前后端模块 + 数据库集合清单 |
| docs/README.md | docs/ | 所有文档索引，想了解什么从这切入 |

---

## 1. 拉代码 + 目录结构（10 分钟）

### 拉取
```bash
# 整个项目在一个仓库里，同时包含前端和后端
git clone <repo_url>
cd 青史/核心代码
```

### 目录速览
```
核心代码/
├── pages/              前端页面（6 个一级目录：ai / career / discover / familytree / message / profile；8 个分包）
├── components/         可复用组件
├── composables/        Vue 3 组合式函数
├── utils/              前端工具层（request/upload/userCache/logger/...）
├── config/app.js       全局配置（apiBaseUrl、storageKeys、体验用户）
├── pages.json          路由 + 分包 + TabBar（**改页面必改这个**）
├── manifest.json       平台配置（mp-weixin appid）
├── App.vue / main.js   前端入口
├── backend/            后端（Python FastAPI）
│   ├── modules/        11 个业务模块（router/service 严格分层）
│   ├── shared/         14 份跨模块公共方法（auth_deps / response / file_lifecycle / ...）
│   ├── utils/          5 份通用工具（jwt / mongodb / logger / middleware）
│   ├── db/             MongoDB 初始化 + collections.json（权威源）
│   ├── worker.py       定时任务（3 条规则）
│   └── app.py          FastAPI 入口（模块路由自动加载）
└── docs/               本手册 + 架构 + API + 运维（见 docs/README.md）
```

---

## 2. 后端启动（10 分钟）

### 2.1 环境准备
```bash
cd backend
pip install -r requirements.txt

# 复制环境变量
cp .env.example .env
# 然后填完所有必填变量（详见 docs/ops/部署架构.md）
```

### 2.2 首次启动必须先建索引
```bash
python -c "from db.init_mongodb import main; main()"
# 从 collections.json 读所有集合 + 索引 → 同步到 MongoDB
```

### 2.3 启动服务
```bash
python app.py
# 访问 http://localhost:8000/docs 看 Swagger
# 访问 http://localhost:8000/health 看健康检查
```

### 2.4 启动定时任务（可选，调试 homepage 解压时需要）
```bash
# 另开一个终端
python worker.py
```

---

## 3. 前端启动（10 分钟）

### 3.1 环境准备
```bash
npm install
```

### 3.2 HBuilderX 打开（推荐，或 CLI）
```bash
# 用 HBuilderX 打开 核心代码/ 目录
# 运行 → 运行到小程序模拟器 → 微信开发者工具
# 或运行 → 运行到浏览器 → Chrome（H5 调试）
```

### 3.3 本地开发后端代理
改 `config/app.js`：
```js
apiBaseUrl: 'http://localhost:8000',  // 开发时
// apiBaseUrl: 'https://api.iyouwc.cn',  // 生产环境
```

**注意**：体验用户默认 token 在 `config/app.js → experienceUser.accessToken`，H5 启动时 App.vue 会自动 preload，无需手动登录即可浏览。

### 3.4 真机调试（小程序）
微信开发者工具 → 预览 → 扫码，注意 `appid` 要与 `manifest.json` 一致。

---

## 4. 第一次改代码的正确姿势

假设你要改"生涯模块的 add_event 接口，加一个 location 字段"：

```
① 先看 docs/modules/career/模块功能说明.md
        ↓ 30 秒索引：涉及哪些集合、依赖哪些公共方法、有哪些已知坑
        ↓ 要看「用户能做什么 / 权限 / 限额」→ docs/modules/career/产品文档.md
        ↓ 要看「接口 / 字段 / 调用链」→ docs/modules/career/技术设计.md
② 看 backend/db/schema/collections.json
        ↓ career_events 集合有没有 location 字段（权威源）
        ↓ 没有 → 先在 collections.json 加字段定义
        ↓ init_mongodb.py 启动时自动同步 MongoDB
③ 看 backend/modules/career/service.py
        ↓ 找 add_career_event 函数
        ↓ 确认参数校验 + 写入 career_events
        ↓ 加 location 参数
④ 看 backend/modules/career/router.py
        ↓ add_event 接口的 request body 校验
        ↓ 加 location 字段校验
⑤ 看 pages/career/sub/eventEdit.vue
        ↓ 前端表单加 location 输入
        ↓ 调 httpRequest('/career/add_event', data)
⑥ 测试
        ↓ 后端 curl 或 Swagger 试
        ↓ 前端真机 / H5 试
⑦ 同步文档
        ↓ 改了用户可见行为/权限/限额 → docs/modules/career/产品文档.md
        ↓ 改了接口/字段/调用链 → docs/modules/career/技术设计.md
        ↓ 改了职责边界/坑/影响面 → docs/modules/career/模块功能说明.md
        ↓ 如果改了 router → docs/api/总表.md 可能需要微调
        ↓ 如果该功能有场景文档（docs/career/*）→ 一并核对
```

---

## 5. 常见快速定位

| 你想知道 | 去哪找 |
|---|---|
| 某接口 path → 对应哪个文件 | docs/api/总表.md → 模块列 → router 文件 |
| 某集合字段 | `backend/db/schema/collections.json`（权威源） |
| 前端某页面在哪 | `pages.json` → 路径 → `pages/<路径>.vue` |
| 后端某业务函数 | `backend/modules/<模块>/service.py → 函数名` |
| 前端怎么调后端 | `utils/request.js → httpRequest('/path', data)` |
| OSS 上传凭证怎么拿 | `utils/upload.js → uploadFilesWithOss` |
| 定时任务有哪些 | `docs/ops/worker定时任务.md` |
| 部署 / 环境变量 / 备份 | `docs/ops/部署架构.md`、`docs/ops/备份恢复.md` |
| 体验用户默认 token | `config/app.js → experienceUser` |
| 当前哪些是管理员 | `backend/config.py → HOMEPAGE_ADMIN_UIDS` |

---

## 6. 提交前 Checklist

- [ ] 改了 router 接口 → 同步了 `docs/api/总表.md`
- [ ] 改了 collections.json → 同步了 `backend/db/README.md`
- [ ] 改了 pages.json → 确认分包正确
- [ ] 前端走了 `httpRequest` / `uploadFilesWithOss`（没直接用 uni.request）
- [ ] 后端走了 `build_api_response`（没手动 return dict）
- [ ] 新增页面 → 放到了分包（除非是 TabBar / 启动链路 / 二维码落地页）
- [ ] 敏感信息（密钥、凭证）没有硬编码

---

_最后更新：2026-11-13_
