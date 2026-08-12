# 个人主页空间（homepage）模块文档

## 概述

homepage 模块为用户提供「个人主页空间」能力：用户上传打包好的前端站点 ZIP，经审核后在 qingshi-web 沙箱中渲染，作为用户的个人主页展示。

本模块完全独立，不依赖其他业务模块，仅复用 shared 层公共能力（鉴权、响应、文件生命周期、UID 生成等）。

## 核心流程

```
1. 用户阅读协议并确认（/homepage/get_agreement + /homepage/confirm_agreement）
2. 用户付费 10 元（/homepage/create_pay_order → 微信支付 → /homepage/pay_notify）
3. 用户上传 ZIP（复用通用 OSS 上传链路，biz_type=homepage）
4. 前端调 /homepage/upload 创建草稿记录（校验已付费 + 协议已确认）
5. 前端调 /homepage/submit_audit 触发审核
   后端：下载 ZIP → 解压校验 → 静态扫描 → 外联检测 → 重打包存 OSS
6. 审核通过：status=active + published_at + message 系统通知
   审核不通过：status=rejected + reject_reason + message 通知原因
7. 用户绑定分享页（/homepage/bind_share，复用 /get_shared_career 数据源）
8. 预览/分享/举报
```

## 代码格式

用户上传打包好的前端站点 ZIP 包，要求：
- 必须包含 `index.html` 入口
- ZIP 文件大小 ≤ 2M
- 解压后总体积 ≤ 5M
- 不允许路径穿越（`../`）
- 不允许可执行文件

OSS 路径规范：
```
{发起uid}/{of_uid}/homepage/{home_id}/index.html
{发起uid}/{of_uid}/homepage/{home_id}/assets/xxx.js
```

## 数据注入

个人主页通过绑定 `share_id` 获取数据。qingshi-web 渲染层：
1. 调 `/homepage/get_published?home_id=xxx` 拿到 `share_id` + `entry_object_key` + `file_manifest`
2. 调 `/get_shared_career?share_id=xxx`（无鉴权，复用现有接口）拿到 owner + events
3. 通过 `postMessage` 注入给 iframe 内的用户代码

用户代码监听 `message` 事件获取数据：
```js
window.addEventListener('message', (e) => {
  if (e.data?.type === 'qingshi:init') {
    const { owner, events, share_id, homepage_id } = e.data.data
  }
})
```

## 安全方案

| 层 | 措施 |
|---|---|
| 上传前 | 协议确认（含 CSP 条款）+ 登录 + 付费 |
| 上传时 | ZIP ≤2M + 类型白名单 .zip + 配额校验 |
| 解压审核 | 必须含 index.html + 无路径穿越 + 无可执行 + 解压后 ≤5M |
| 静态审核 | 扫描所有 .js/.html 危险 API + 外联域名白名单比对 |
| 渲染时 | iframe sandbox（禁同源）+ Service Worker 全请求拦截 + 严格 CSP |
| 运行时 | 全站强制 CSP 安全头，禁止跳转外部 |
| 前台 | 固定分享+举报按钮，举报 3 次自动下线人工复审 |

## 用户协议要点

- 不允许外链媒体，只允许使用本小程序域名资源
- 不允许涉黄涉政涉暴涉毒
- 不允许携带恶意代码
- 全站强制 CSP 安全头运行层拦截，禁止跳转外部
- 不得访问父页面、top 窗口、opener
- 不得使用 localStorage / sessionStorage / cookie

## 模块文件结构

```
backend/modules/homepage/
├── __init__.py
├── router.py          # FastAPI 路由
├── service.py         # 业务逻辑
└── docs/
    ├── homepage.md     # 本文件
    └── homepage-db.md  # 数据库结构
```
