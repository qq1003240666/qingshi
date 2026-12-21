# 第三方依赖与许可声明

> 本文件汇总仓库中直接使用的第三方组件及其许可情况，便于合规审查与升级时复核。
> 许可证以各组件仓库/安装包内的 LICENSE 为准；本文件不替代原始许可证文本。

最后核对日期：2026-12-21

---

## 一、前端 npm 依赖

| 组件 | 版本 | 许可证 | 版权 | 用途 |
|---|---|---|---|---|
| `@vusui/css` | 7.3.0 | MIT | Copyright (c) 2017-present Vusui | 基础样式与主题 |
| `@vusui/icon` | 5.0.1 | MIT | Copyright (c) 2017-present Vusui | 图标库 |

说明：以上版本取自 `node_modules` 内 `package.json` 的 `license` 字段，并已核对 LICENSE 原文为 MIT。

---

## 二、uni_modules 组件

仓库内 `uni_modules/` 下的 18 个组件均来自 DCloud 官方 `uni-ui` 组件库：

`uni-badge`、`uni-calendar`、`uni-collapse`、`uni-countdown`、`uni-datetime-picker`、`uni-drawer`、`uni-fab`、`uni-file-picker`、`uni-icons`、`uni-link`、`uni-load-more`、`uni-nav-bar`、`uni-popup`、`uni-scss`、`uni-segmented-control`、`uni-steps`、`uni-swiper-dot`、`uni-transition`

**现状**：这些组件的本地 `package.json` 未声明 `license` 字段，属于来源可追溯但许可未在本仓库显式声明的部分。

**处理建议**：
- 保留组件原始目录与来源说明，不修改其版权头；
- 升级时以 DCloud `uni-ui` 官方仓库的许可声明为准，并回填本表；
- 如后续需要对外分发，建议在发布页同时附上 uni-ui 的许可证文本。

---

## 三、后端 Python 依赖

直接依赖见 `backend/requirements.txt`（FastAPI、PyMongo、Uvicorn 等），均通过 pip 安装，许可证随包分发。

**建议**：后端依赖未在本仓库逐一登记，发布前可执行一次许可证扫描并归档结果，例如：

```bash
cd backend
pip install pip-licenses
pip-licenses --format=markdown --with-urls
```

---

## 四、维护约定

1. 新增直接依赖时，同步更新本文件；
2. 升级依赖主版本时，复核许可证是否变化；
3. 本项目自身以 MIT 许可证发布，见根目录 [LICENSE](LICENSE)。
