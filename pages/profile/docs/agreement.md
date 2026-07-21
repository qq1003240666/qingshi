# agreement 页面逻辑

页面文件：`pages/profile/login/agreement/agreement.vue`

## 页面定位

协议展示页负责展示用户协议或隐私政策。登录页通过 query 参数 `type=user` 或 `type=privacy` 跳转到本页面。

## 主要 UI 区块

- 标题区：根据 `agreementType` 显示“用户协议”或“隐私政策”。
- 内容区：使用 `scroll-view` 展示协议文本，文本保留换行。

## 核心状态

- `agreementType`：协议类型，默认 `user`，只有传入 `privacy` 时才展示隐私政策。
- `content`：协议正文，初始为“协议内容加载中...”。
- `pageTitle`：根据 `agreementType` 计算页面标题。

## 接口依赖

- 预期接口：`/agreement_content`。
- 当前代码：优先使用 `APP_CONFIG.agreementEndpoint`，缺失时兜底到 `/agreement_content`。
- 旧后端位置：`oldbackend/modules/common/router.py` 的 `get_agreement_content()`。

## 主要流程

1. `onLoad()` 读取 `options.type`。
2. 如果 `type === 'privacy'`，设置为隐私政策；其他值都按用户协议处理。
3. 调用协议接口，不携带 token。
4. 接口成功时使用 `response.data.content` 作为正文。
5. 接口失败时显示“后端协议接口暂未返回内容。”。

## 注意事项

- `config/app.js` 已配置 `agreementEndpoint: '/agreement_content'`，页面内也保留同一路径作为默认值兜底。
- 协议接口属于通用内容能力，后端建议归入 `backend/modules/common/`。
