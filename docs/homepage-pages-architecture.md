# 个人主页空间（类 GitHub Pages）架构方案

> 版本：v3 简化版
> 范围：覆盖小程序端、后端 API、审核 Worker、OSS、沙箱渲染层

---

## 一、功能定位

用户在小程序上传自研前端代码（ZIP），经审核后部署到 OSS，通过外层沙箱网页（iframe + sandbox）加载并隔离执行用户代码，对外提供可分享的访问地址。

与 GitHub Pages 的核心差异：
- GitHub Pages 直接托管静态文件，无沙箱；
- 本方案在用户代码外层套了一个 iframe 沙箱 Viewer，用 postMessage 注入业务数据（生涯事件）。

---

## 二、域名与架构

| 域名 | 角色 | 部署内容 | 说明 |
|---|---|---|---|
| `pages.iyouwc.cn` | Viewer 沙箱预览器（父页面） | qingshi-pages（React SPA） | 访客入口，拉数据 + iframe 加载 + postMessage 注入 |
| `oss.iyouwc.cn` | OSS 自定义域名 | 阿里云 OSS 直连 | iframe 加载用户代码，与 pages 不同子域确保 sandbox 隔离 |
| `api.iyouwc.cn` | 后端 API | FastAPI | 主页数据、审核、配额、支付 |

**简化后架构**：iframe 直连 OSS，不经过中间 nginx 代理层。路径改写 + 静态扫描 + AI 审核 + iframe sandbox 共同构成安全防线。

---

## 三、核心流程

### 3.1 上传 → 审核 → 发布

```
1. 用户确认协议 -> 充值空间配额
2. 前端 OSS 直传 ZIP
3. /homepage/upload 创建草稿（校验协议+配额+文件归属）
4. /homepage/submit_audit -> CAS 抢占 pending_audit -> 入队 homepage_audit_tasks
5. worker.py (5s 轮询):
   下载ZIP -> 解压+校验 -> 静态扫描 -> AI审核
   -> AI 通过: 重打包上传 OSS -> status=active + 消息通知
   -> 不通过: status=rejected + reject_reason + 消息通知 (不消耗 OSS 存储)
6. 审核配额在结果产生时消耗（优先免费额度，再充值额度）
```

### 3.2 访问 → 渲染

```
访客访问 pages.iyouwc.cn/{homepage_id}
  -> Viewer.jsx:
     fetch /homepage/get_published  -> entry_url (oss.iyouwc.cn) + owner
     fetch /get_shared_career        -> events[]
  -> iframe.src = entry_url (oss.iyouwc.cn，与 pages 不同子域)
     sandbox="allow-scripts allow-forms allow-same-origin allow-popups"
  -> iframe onload -> postMessage('qingshi:init', careerData) 注入数据
  -> 健康探测 (ping/alive/ready)，4.5s 无响应判定加载失败
```

### 3.3 状态机

```
draft -> pending_audit -> active (发布)
                       -> rejected (审核失败) -> 可修改后重新 submit_audit
active -> rejected (举报达 3 次自动下线)
任意 -> deleted (硬删除，清理 OSS + 退回配额)
```

---

## 四、安全方案

| 层 | 措施 | 实现 |
|---|---|---|
| 上传前 | 协议确认 + 配额付费 | `service.py` |
| 解压审核 | index.html + 路径穿越检测 + 扩展名白名单 + 体积 ≤5M | `_unpack_and_validate_zip` |
| 静态扫描 | 危险 API 黑名单（eval/Function/cookie/parent 等）+ 外链域名检测 | `_static_scan_files` |
| AI 审核 | DeepSeek 语义审核（违规内容/联系方式/未知外链） | `_call_llm_for_homepage_audit` |
| 路径改写 | 绝对路径 → 相对路径 + 注入 no-referrer + ack 脚本 | `_rewrite_entry_html_to_relative_base` |
| 渲染时 | iframe sandbox（不同子域 + allow-same-origin 仅赋能 localStorage） | `Viewer.jsx` |
| 前台 | 举报 3 次自动下线 + 人工复审 | `report_homepage` |

---

## 五、数据库结构

| 集合 | 用途 |
|---|---|
| `user_homepages` | 主页记录（状态、entry_url、file_manifest、配额关联等） |
| `homepage_audit_tasks` | ZIP 异步处理任务队列 |
| `homepage_audit_logs` | 审核流水 |
| `homepage_reports` | 举报记录 |
| `homepage_agreements` | 协议确认 |
| `homepage_pay_orders` | 充值订单 |
| `homepage_quota` | 用户配额（空间 + 每月免费审核 + 充值审核） |

---

## 六、关键文件索引

| 层 | 文件 | 说明 |
|---|---|---|
| 小程序 | `pages/discover/mySpace/mySpace.vue` | 主页列表 + 配额 + 协议 |
| 小程序 | `mySpaceCreate.vue` | 创建流程（选数据 → 提示词 → 上传） |
| 小程序 | `mySpaceWebview.vue` | web-view 加载 Viewer |
| 配置 | `config/app.js` | `pagesBaseUrl` 等 |
| 后端 | `backend/modules/homepage/router.py` | API 路由 |
| 后端 | `backend/modules/homepage/service.py` | 全部业务逻辑 |
| 后端 | `backend/worker.py.py` | 定时调度（ZIP 处理 + AI 审核 + 月初重置） |
| Viewer | `qingshi-pages/src/Viewer.jsx` | 沙箱预览器 |
| Viewer | `qingshi-pages/src/style.css` | 样式 |
| nginx | `docs/nginx/pages.iyouwc.cn.conf` | Viewer 静态托管 |
| 文档 | `docs/homepage-access-flow.md` | 访问流程详解 |
| 文档 | `docs/homepage-pages-architecture.md` | 本文档 |
