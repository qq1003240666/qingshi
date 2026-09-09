# 个人主页访问路径与整体流程

> 本文档说明个人主页空间从用户上传到访客访问的完整链路、各域名角色与数据流。

---

## 一、域名角色

| 域名 | 角色 | 部署内容 | 说明 |
|---|---|---|---|
| `pages.iyouwc.cn` | Viewer 沙箱预览器（父页面） | qingshi-pages 打包产物（React SPA） | 访客访问入口，负责拉数据 + iframe 加载用户代码 + postMessage 注入 |
| `oss.iyouwc.cn` | OSS 自定义域名（用户代码 CDN） | 阿里云 OSS 直连 | iframe 加载用户 HTML/CSS/JS，与 pages 不同子域确保沙箱隔离 |
| `api.iyouwc.cn` | 后端 API | FastAPI | 提供主页数据、审核、配额、支付等接口 |

---

## 二、完整生命周期

```
创作者侧（上传 → 发布）
    小程序                          后端 API                    OSS / Worker

      1. 确认协议 + 充值空间配额
    ──────────────────────────>
                                 2. 上传 ZIP（OSS 直传）
    ──────────────────────────────────────────────────>
                                 3. /homepage/upload 创建草稿
    ──────────────────────────>
                                 4. /homepage/submit_audit
    ──────────────────────────>  入队 homepage_audit_tasks
     <─ 立即返回 pending_audit

                                 worker.py (5s 轮询)
                                 <─── 拉取任务
                                      下载 ZIP
                                      解压 + 校验
                                      静态扫描
                                      AI 审核
                                      通过 → 重打包上传 OSS → status=active
                                      拒绝 → status=rejected
     <──── 系统消息通知（通过/拒绝）


访客侧（访问 → 渲染）
  访客浏览器 / 小程序              pages.iyouwc.cn           oss.iyouwc.cn / API

    访问 pages.iyouwc.cn/{id}
    ──────────────────────────>

                          Viewer.jsx 加载
                                  fetch /homepage/get_published
                                  ────────────────────────> api
                                  <─ entry_url(oss.iyouwc.cn) + owner

                                  fetch /get_shared_career
                                  ────────────────────────> api
                                  <─ events 列表

                          iframe.src = entry_url
                                  ────────────────────────> oss.iyouwc.cn (直连)
                                  <─ 用户 HTML/CSS/JS

                          postMessage('qingshi:init', data)
                                  ───> iframe 内用户代码

     <─ 渲染完成的个人主页
```

---

## 三、访问入口

### 方式 1：浏览器直接访问
```
https://pages.iyouwc.cn/{homepage_id}
  → nginx (pages.iyouwc.cn.conf) try_files → index.html
  → Viewer.jsx 解析 homepage_id
  → 拉数据 → iframe 加载 → 渲染
```

### 方式 2：小程序码扫码
```
创作者点「分享」→ 后端生成小程序码
  scene = homepage_id, page = mySpaceWebview
  ↓
微信扫码 → mySpaceWebview?scene={id}
  → webviewUrl = pages.iyouwc.cn/{homepage_id}
  → <web-view> 加载 Viewer
```

### 方式 3：网页链接分享
```
Viewer 分享弹窗 → 链接 = pages.iyouwc.cn/{homepage_id}
  → 任意浏览器打开 → 同方式 1
```

---

## 四、Viewer 内部数据流

```
Viewer.jsx 挂载
  ├─ 1. 解析 homepage_id（/ + /h/ + query + hash）
  ├─ 2. fetch /homepage/get_published
  │     entry_url = https://oss.iyouwc.cn/{uid}/{of_uid}/homepage/{id}/index.html
  ├─ 3. fetch /get_shared_career → events[]
  ├─ 4. careerData = { owner, events, share_id, homepage }
  ├─ 5. iframe.src = entry_url（oss 域，与 pages 不同子域）
  │     sandbox="allow-scripts allow-forms allow-same-origin allow-popups"
  ├─ 6. onload → 多次重试 postMessage('qingshi:init', careerData)
  ├─ 7. ping 探测（4.5s 无响应 → 判定加载失败）
  └─ 8. 用户代码收到 init → 渲染主页
```

---

## 五、用户代码加载链路

```
iframe.src = oss.iyouwc.cn/{uid}/{of_uid}/homepage/{id}/index.html
  ↓
OSS 直连返回 index.html（无 CSP 运行时加固，依赖前端多层防线）
  ↓
浏览器解析 HTML，加载相对路径资源：
  <script src="assets/app.js">   → oss.iyouwc.cn/.../assets/app.js
  <link href="assets/style.css">  → oss.iyouwc.cn/.../assets/style.css
  <img src="img/photo.jpg">      → oss.iyouwc.cn/.../img/photo.jpg
  ↓
用户代码执行 → 监听 message → 收到 qingshi:init → 渲染
```
> 路径改写：后端审核时 `_rewrite_entry_html_to_relative_base` 将绝对路径改相对路径，确保从 OSS 子目录正确加载。

---

## 六、安全隔离模型

```
┌──────────────────────────────────────────────┐
│  pages.iyouwc.cn  (Viewer 父页面)             │
│  源 = https://pages.iyouwc.cn                │
│  ├── 拉数据、管理 UI、分享/举报                │
│  └── iframe (sandbox)                        │
│       ┌──────────────────────────────────┐   │
│       │  oss.iyouwc.cn  (用户代码)        │   │
│       │  源 = https://oss.iyouwc.cn      │   │
│       │  sandbox = allow-scripts         │   │
│       │            allow-forms           │   │
│       │            allow-same-origin  ← localStorage │
│       │            allow-popups          │   │
│       │  安全：                           │   │
│       │  ✅ localStorage(oss 域) 可用     │   │
│       │  ❌ 访问父页面(cross-origin)       │   │
│       │  ❌ 跳转父窗口(无 top-nav)        │   │
│       │  ❌ 危险API/外链(静态扫描拦截)     │   │
│       └──────────────────────────────────┘   │
└──────────────────────────────────────────────┘
```

---

## 七、安全防线（从外到内）

| 层 | 措施 | 实现 |
|---|---|---|
| 上传前 | 协议确认 + 配额付费 | `service.py` |
| 解压审核 | index.html + 路径穿越 + 扩展名白名单 + 体积限制 | `_unpack_and_validate_zip` |
| 静态扫描 | 危险 API 黑名单 + 外链域名检测 | `_static_scan_files` |
| AI 审核 | DeepSeek 语义审核 | `_call_llm_for_homepage_audit` |
| 路径改写 | 绝对路径 → 相对路径 + 注入 no-referrer + ack | `_rewrite_entry_html_to_relative_base` |
| 渲染时 | iframe sandbox + 跨子域隔离 | `Viewer.jsx` |
| 前台 | 举报 3 次自动下线 | `report_homepage` |

---

## 八、关键文件索引

| 职责 | 文件 |
|---|---|
| Viewer 预览器 | `qingshi-pages/src/Viewer.jsx` |
| Viewer 样式 | `qingshi-pages/src/style.css` |
| nginx 托管 Viewer | `docs/nginx/pages.iyouwc.cn.conf` |
| 后端主页服务 | `backend/modules/homepage/service.py` |
| 后端路由 | `backend/modules/homepage/router.py` |
| 审核 Worker | `backend/worker.py.py` |
| 小程序入口 | `pages/discover/mySpace/mySpaceWebview.vue` |
| 创建页面（提示词） | `pages/discover/mySpace/mySpaceCreate.vue` |
| 小程序配置 | `config/app.js` |
| 架构总文档 | `docs/homepage-pages-architecture.md` |
