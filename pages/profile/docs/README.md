# pages/profile 前端页面文档索引

本目录记录 `pages/profile/` 下各页面的定位、核心状态、接口依赖和主要交互流程。修改页面逻辑、接口参数、跳转路径或缓存规则时，需要同步更新对应文档。

## 页面清单

| 页面 | 文档 | 说明 |
| --- | --- | --- |
| `pages/profile/profile.vue` | `profile.md` | 个人中心首页，负责用户档案、存储配额、充值、兑换码和菜单入口。 |
| `pages/profile/login/login.vue` | `login.md` | 正式登录页，负责微信/抖音登录、协议勾选、登录态写入和登录后分流。 |
| `pages/profile/login/agreement/agreement.vue` | `agreement.md` | 用户协议和隐私政策展示页。 |
| `pages/profile/inviteRegistry/inviteRegistry.vue` | `inviteRegistry.md` | 临时用户替换邀请注册页。 |
| `pages/profile/completeProfile/completeProfile.vue` | `completeProfile.md` | 首次登录后的分步完善资料页。 |
| `pages/profile/viewUserinfo/viewUserinfo.vue` | `viewUserinfo.md` | 用户资料查看与编辑页，支持头像、基础资料、逝世状态和管理员设置。 |
| `pages/profile/storageGallery/storageGallery.vue` | `storageGallery.md` | 当前用户存储相册和配额管理页。 |
| `pages/profile/miniProgramGuide/miniProgramGuide.vue` | `miniProgramGuide.md` | 小程序使用说明页。 |

## 接口来源

- 页面直接调用统一通过 `utils/request.js` 的 `httpRequest()` 发起。
- 用户资料统一通过 `utils/userCache.js` 读取和刷新；页面不直接调用 `/get_userinfo`，实际接口由 userCache 在缓存缺失或强制刷新时封装触发。
- 头像上传统一通过 `utils/upload.js`，实际接口链路为 `/get_oss_upload_signature` 和 `/confirm_oss_upload`。
- 存储配额升级由公共组件 `components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue` 承担。
- 旧后端接口实现与处理步骤见 `backend/modules/profile/docs/profile-api-mapping.md`。
