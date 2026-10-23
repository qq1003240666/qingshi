# AI分身模块迁移重构方案

## Context
老项目 `青史/pages/aiAvatar/` 和 `青史/backend/modules/aiAvatar/` 包含完整的AI分身功能（创建、声音复刻、性格生成、权限管理、对话聊天）。新项目 `backend/modules/ai_avatar/` 仅迁移了 `get_visible_avatars` 查询接口，缺少创建/聊天/TTS等核心接口。需要完成前后端完整迁移，并重新设计前端UI。

## 后端迁移

### 1. backend/modules/ai_avatar/ 模块文件
从老项目 `青史/backend/modules/aiAvatar/` 迁移以下文件：

| 源文件 | 目标文件 | 说明 |
|---|---|---|
| `青史/backend/modules/aiAvatar/router.py` | `backend/modules/ai_avatar/router.py` | 16个接口，已有prefix=/ai_avatar，合并已有的/visible接口 |
| `青史/backend/modules/aiAvatar/service.py` | `backend/modules/ai_avatar/service.py` | 核心业务逻辑，合并已有的get_visible_avatars |
| `青史/backend/modules/aiAvatar/skill_builder.py` | `backend/modules/ai_avatar/skill_builder.py` | 性格prompt生成（DeepSeek调用） |
| `青史/backend/modules/aiAvatar/voice_clone.py` | `backend/modules/ai_avatar/voice_clone.py` | 声音复刻（百炼voice-enrollment） |
| `青史/backend/modules/aiAvatar/avatar_tts.py` | `backend/shared/tts_synthesis.py` | TTS合成（百炼cosyvoice），AI助手和AI分身共用 |

迁移要点：
- 统一使用 `from utils.mongodb_utils import *` 等新项目导入路径
- 日志使用 `logging_utils.py` 的 `log_info/log_warning/log_error`
- `backend/shared/tts_synthesis.py` 提供通用 TTS 合成方法，合并现有 AI助手模块 `service.py:1327-1570` 的 TTS 逻辑和老项目 `avatar_tts.py` 的逻辑：
  - 函数签名：`synthesize_tts(text, voice_id=None, model=None)`
  - voice_id 为 None 时使用默认音色（DASHSCOPE_TTS_VOICE/龙呼呼）
  - model 为 None 时使用默认模型（DASHSCOPE_TTS_MODEL）
  - 文本清洗 `_clean_for_tts`、断句逻辑、单句合成 `_call_dashscope_tts_single` 统一在此文件
  - AI助手模块 `service.py` 中的 `synthesize_tts` 改为调用 `shared/tts_synthesis.py`
  - AI分身模块 TTS 调用同一方法，传入分身的 voice_id 和 DASHSCOPE_AVATAR_TTS_MODEL
- router.py 已有 prefix='/ai_avatar'，保留已有接口，补充缺失接口

### 2. 16个API接口清单
| 方法 | 路径 | 功能 | 状态 |
|---|---|---|---|
| GET | /ai_avatar/target_candidates | 获取候选用户 | 待迁移 |
| POST | /ai_avatar/create | 创建分身草稿 | 待迁移 |
| POST | /ai_avatar/clone_voice | 声音复刻 | 待迁移 |
| GET | /ai_avatar/voice_status | 查询复刻状态 | 待迁移 |
| POST | /ai_avatar/save_skill | 保存问卷+生成性格 | 待迁移 |
| PUT | /ai_avatar/update_skill | 更新skill | 待迁移 |
| POST | /ai_avatar/set_permission | 设置权限 | 待迁移 |
| GET | /ai_avatar/list | 分身列表 | 待迁移 |
| GET | /ai_avatar/detail | 分身详情 | 待迁移 |
| POST | /ai_avatar/reset_voice | 重置声音 | 待迁移 |
| PUT | /ai_avatar/update_permission | 更新权限 | 待迁移 |
| DELETE | /ai_avatar/delete | 删除分身 | 待迁移 |
| GET | /ai_avatar/visible | 可见分身列表 | ✅已有 |
| POST | /ai_avatar/chat | 对话 | 待迁移 |
| POST | /ai_avatar/tts | 语音合成 | 待迁移 |
| GET | /ai_avatar/tts_usage | TTS用量查询 | 待迁移 |

### 3. 数据库 collections.json
补充 `ai_avatar` 集合完整字段定义（当前只有 target_uid/status/updated_at 3个字段）。从老项目 service.py 中提取字段：
- avatar_id (string, 唯一索引)
- target_uid (string, 索引)
- owner_uid (string, 索引)
- avatar_name (string)
- status (string: draft/active/inactive)
- voice_id (string)
- voice_status (string: pending/ready/failed)
- voice_clone_request_id (string)
- skill_text (string)
- skill_raw_answers (object)
- greeting (string)
- permissions (object: career_read_range/initial_prompt/visibility/designated_uids/entry_visible)
- tts_char_count (number)
- created_at / updated_at (string)

同步顺序：collections.json → README.md → 项目模块说明.md → docs/数据库说明.md

### 4. .env 配置
新项目已包含 DASHSCOPE_API_KEY/DASHSCOPE_WORKSPACE_ID/DASHSCOPE_TTS_MODEL/DASHSCOPE_TTS_VOICE/DASHSCOPE_AVATAR_TTS_MODEL/TTS_MONTHLY_CHAR_LIMIT，**不需要迁移**。

### 5. backend/app.py
检查 ai_avatar 模块路由是否已注册（MODULE_ROUTER_NAMES），如未注册则取消注释。

## 前端迁移

### 1. 管理页面 → pages/discover/aiAvatar/
| 源文件 | 目标文件 | 功能 | UI重构 |
|---|---|---|---|
| `青史/pages/aiAvatar/create.vue` | `pages/discover/aiAvatar/create.vue` | 创建分身 | 重新设计 |
| `青史/pages/aiAvatar/list.vue` | `pages/discover/aiAvatar/list.vue` | 分身列表管理 | 重新设计 |
| `青史/pages/aiAvatar/detail.vue` | `pages/discover/aiAvatar/detail.vue` | 详情配置(3Tab) | 重新设计 |
| `青史/pages/aiAvatar/components/TargetPicker.vue` | `pages/discover/aiAvatar/components/TargetPicker.vue` | 目标用户选择器 | 重新设计 |

UI重构原则：
- 使用 Vusui-CSS (vus-* 类) + uni-ui 组件
- 单位 rpx，配色与项目主题一致（暖棕色系 #8a6d3b/#A67C52/#FAF6F0）
- 排版整齐，卡片式布局
- 保留全部功能逻辑（声音复刻流程、心理测试流程、权限配置流程）

### 2. 聊天弹窗 → components/ai-avatar-chat-popup/
| 源文件 | 目标文件 | 说明 |
|---|---|---|
| `青史/pages/aiAvatar/chat.vue` | `components/ai-avatar-chat-popup/ai-avatar-chat-popup.vue` | 弹窗形式，85vh底部抽屉 |
| `青史/useAvatarChat.js` | `composables/useAvatarChat.js` | 对话逻辑 |
| `青史/pages/aiAvatar/composables/useAvatarEntryCheck.js` | `composables/useAvatarEntryCheck.js` | 入口检查 |

弹窗设计：
- 复用 ai-chat-popup 的弹窗框架（遮罩+85vh抽屉+watch visible）
- 头部显示分身头像+名称+语音开关+清空
- 消息列表、底部输入区逻辑与 ai-chat-popup 一致
- 调用 /ai_avatar/chat 和 /ai_avatar/tts 接口（携带 avatar_id）
- TTS 使用 useTtsPlayer composable

### 3. 入口配置
- **pages/discover/discover.vue**：discover-grid 添加"AI分身"卡片，跳转到 pages/discover/aiAvatar/list
- **pages/career/career.vue**：右上角更多按钮菜单添加"AI分身"选项，点击后打开 ai-avatar-chat-popup 弹窗（需挂载弹窗组件+监听事件）

### 4. pages.json
注册新页面：
- pages/discover/aiAvatar/create
- pages/discover/aiAvatar/list
- pages/discover/aiAvatar/detail

### 5. docs/ 文档
- docs/ai_avatar/模块功能说明.md
- docs/ai_avatar/创建AI分身/业务流程梳理.md + 接口实现.md
- docs/ai_avatar/分身对话/业务流程梳理.md + 接口实现.md
- docs/ai_avatar/声音复刻/业务流程梳理.md + 接口实现.md
- docs/ai_avatar/权限管理/业务流程梳理.md + 接口实现.md

## 实施顺序

1. **后端迁移**：router.py → service.py → skill_builder.py → voice_clone.py → shared/avatar_tts.py → collections.json → app.py
2. **前端管理页面**：create.vue → list.vue → detail.vue → TargetPicker.vue（UI重新设计）
3. **前端弹窗组件**：ai-avatar-chat-popup.vue → useAvatarChat.js → useAvatarEntryCheck.js
4. **入口配置**：discover.vue卡片 → career.vue更多按钮 → pages.json
5. **文档**：模块功能说明 + 各场景流程文档
6. **验证**：后端Python语法校验 → 前端编译 → 功能测试

## 验证方式
- `python -c "import backend.modules.ai_avatar.router"` 语法校验
- 前端编译无报错
- 接口功能测试：创建分身 → 声音复刻 → 性格生成 → 权限设置 → 对话聊天
