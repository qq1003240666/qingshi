# 个人主页空间用户协议

【硬性条件 - 违反即拒绝审核】
1. 不允许外链媒体：禁止任何第三方图片/字体/CDN/JS/CSS，包括但不限于 Unsplash、Picsum、Google Fonts、Font Awesome CDN、unpkg、jsdelivr、cdnjs
2. 仅允许两类图片来源：(a) ZIP 包内本地资源，用相对路径引用；(b) 注入数据中 owner.avatar_url 或 events[].media_list[].url 提供的本小程序域名图片
3. SVG 的 xmlns="http://www.w3.org/2000/svg" 等命名空间声明可以保留（非资源请求），但 SVG 内 <image href>、<use href>、<feImage> 等节点仍然不得引用外部域名
4. 不允许涉黄、涉政、涉暴、涉毒等内容
5. 不允许携带恶意代码（eval/Function/document.cookie/localStorage/sessionStorage/parent/top/opener/referrer 等）
6. 全站强制 CSP 安全头运行层拦截，禁止跳转外部，禁止 fetch/XHR 外部 URL，禁止 WebSocket/sendBeacon
7. 不得使用 localStorage / sessionStorage / cookie
8. 文件大小：单次上传 ZIP ≤3M，解压后总体积 ≤5M
9. 入口文件必须为 index.html

【数据获取方式】
- 监听 window 'message' 事件，type === 'qingshi:init' 时获取数据
- 数据来源为你绑定的生涯分享页（share_id）
- 数据包含 owner 信息和 events 事件列表
- 不要自行请求外部 API，只使用注入的数据

【配额说明】
- 每位用户默认拥有 3 个免费空间配额，每个配额可上传一个主页 ZIP 包
- 删除主页后配额自动释放，可重新使用
- 当前暂不支持付费扩容

【审核说明】
- 上传后系统先进行静态安全扫描，扫描通过后进入人工审核
- 人工审核通过后主页发布上线，可对外分享访问
- 审核不通过将通知具体原因，可修改后重新上传提交

【违规处理】
- 上线后内容被举报的，将由管理员人工复核，确认违规将作下线处理
- 严重违规将删除主页，且不退还已消耗的空间配额
