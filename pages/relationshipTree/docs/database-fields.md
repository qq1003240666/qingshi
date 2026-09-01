# 族谱关系树 数据库字段文档

## 集合总览

族谱模块使用**两个 MongoDB 集合**：

| 集合 | 用途 | 文档数量 |
| --- | --- | --- |
| `family_uid_collation_layer` | 用户族谱索引 | 每个用户/临时用户一条 |
| `family_layer` | 家庭层 | 每个家庭一条 |

另有跨模块集合：
| 集合 | 用途 |
| --- | --- |
| `tmp_user_profile` | 临时用户资料（创建临时成员时写入） |
| `messages` | 审批消息（添加/删除家庭成员申请） |

---

## 1. family_uid_collation_layer

用户族谱索引集合，记录每个用户参与了哪些家庭层。

### 示例文档

```json
{
  "_id": "ObjectId(...)",
  "uid": "117843846167236190",
  "parent_layer_ids": ["layer_20260719140000_abc123"],
  "child_layer_ids": [
    "layer_20260719150000_def456",
    "layer_20260719160000_ghi789"
  ],
  "privacy_setting": {
    "show_career": true,
    "visible_level": 99,
    "share_id": "",
    "share_title": "",
    "default_career": true
  }
}
```

### 字段详解

| 字段 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `uid` | string | - | 用户 uid，唯一索引。正式用户 1 开头，临时用户 2 开头 |
| `parent_layer_ids` | string[] | `[]` | 该用户作为子女的家庭层 id 列表（父家庭，通常最多 1 个） |
| `child_layer_ids` | string[] | `[]` | 该用户作为父母的家庭层 id 列表（子家庭，可多个，支持再婚/多段关系） |
| `privacy_setting` | object | 见下方 | 族谱隐私设置 |

### privacy_setting 字段

| 字段 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `show_career` | bool | `true` | 是否在族谱中显示生涯 |
| `visible_level` | int | `99` | 血缘关系可见级别（0=只直系, 1=亲兄弟, 2=叔婶, 3=堂表兄弟, 4=子侄, 99=所有人） |
| `share_id` | string | `""` | 指定可见的生涯分享 id（`default_career=false` 时生效） |
| `share_title` | string | `""` | 从 `share_career` 集合获取的分享标题，由后端 `normalize_family_privacy_setting` 自动填充 |
| `default_career` | bool | `true` | 是否使用默认全部生涯（`true` 时忽略 `share_id`） |

**注意**：`share_title` 不是前端传入的，而是后端在 `normalize_family_privacy_setting` 中从 `share_career` 集合查询后自动填充。前端读取此字段直接显示。

### 索引

- `uid` 唯一索引

### 初始化规则

用户首次被加入族谱时（创建用户或添加临时成员），后端调用 `init_family_uid_collation_layer(uid)` 自动创建空文档：

```python
{
    "parent_layer_ids": [],
    "child_layer_ids": [],
    "privacy_setting": {
        "show_career": True,
        "visible_level": 99,
        "share_id": "",
        "share_title": "",
        "default_career": True
    },
    "uid": safe_uid
}
```

### 更新规则

`update_family_uid_layer_membership(target_uid, layer_id, family_role_type, action)`：

| 参数 | 值 | 说明 |
| --- | --- | --- |
| `family_role_type` | `'child'` | 操作 `parent_layer_ids`（用户作为子女加入父家庭） |
| `family_role_type` | `'parent'` | 操作 `child_layer_ids`（用户作为父母加入子家庭） |
| `action` | `'add'` | 追加 layer_id |
| `action` | `'remove'` | 移除 layer_id |

**关键**：`family_role_type` 的命名是**反直觉**的：
- `'child'` 意味着用户是家庭的**子女**，所以操作的是 `parent_layer_ids`（父家庭）
- `'parent'` 意味着用户是家庭的**父母**，所以操作的是 `child_layer_ids`（子家庭）

---

## 2. family_layer

家庭层集合，每个家庭一条文档。

### 示例文档

```json
{
  "_id": "ObjectId(...)",
  "layer_id": "layer_20260719140000_abc123",
  "parent_uids_list": ["117843846167236190", "117844434528034871"],
  "child_uids_list": ["117845000000000001", "117845000000000002"]
}
```

### 字段详解

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `layer_id` | string | 家庭层 id，唯一索引。格式：`layer_` + 时间戳 + 随机 hex |
| `parent_uids_list` | string[2] | 父母 uid 数组，**固定 2 槽位**：`[0]`=父亲/丈夫，`[1]`=母亲/妻子。空位为 `""` |
| `child_uids_list` | string[] | 子女 uid 数组 |

### parent_uids_list 槽位规则

| 槽位 | 父家庭（family_type=parent） | 子家庭（family_type=child） |
| --- | --- | --- |
| `[0]` | 父亲 | 丈夫 |
| `[1]` | 母亲 | 妻子 |

### 索引

- `layer_id` 唯一索引

### 旧字段兼容

后端 `normalize_family_layer_members()` 兼容旧版字段名：

| 旧字段 | 新字段 | 说明 |
| --- | --- | --- |
| `man_uid` | `parent_uids_list[0]` | 父亲/丈夫 |
| `woman_uid` | `parent_uids_list[1]` | 母亲/妻子 |
| `child_uids` | `child_uids_list` | 子女列表 |
| `child` | `child_uids_list` | 子女列表（另一个旧名） |

写入时通过 `$unset` 清理旧字段。

### 家庭层生命周期

| 操作 | 函数 | 说明 |
| --- | --- | --- |
| 创建 | `generate_family_layer_id()` + `save_family_layer_document()` | 生成 layer_id，初始化 parent_uids_list 和 child_uids_list |
| 添加成员 | `add_user_to_family_layer()` | `man` -> `[0]`，`woman` -> `[1]`，`child` -> `child_uids_list.append` |
| 删除成员 | `remove_user_from_family_layer()` | `man` -> `[0]=''`，`woman` -> `[1]=''`，`child` -> `child_uids_list.remove` |
| 删除家庭 | `db_operator.delete_one('family_layer', ...)` | 当家庭层只剩发起人一人时自动删除 |

### save_family_layer_document

```python
def save_family_layer_document(layer_document):
    normalized_layer = normalize_family_layer_members(layer_document)
    update_document = {
        '$set': {
            'layer_id': normalized_layer['layer_id'],
            'parent_uids_list': normalized_layer['parent_uids_list'],
            'child_uids_list': normalized_layer['child_uids_list'],
        },
        '$unset': {  # 清理旧字段
            'man_uid': '',
            'woman_uid': '',
            'child_uids': '',
            'child_index': '',
        }
    }
    return db_operator.update_one('family_layer', {'layer_id': ...}, update_document, upsert=True, use_set=False)
```

---

## 3. tmp_user_profile

临时用户资料集合（跨模块，由 family 模块创建）。

### 示例文档

```json
{
  "_id": "ObjectId(...)",
  "uid": "2001171234567890123",
  "of_uid": "1001171234567890123",
  "avatar": "/static/navigationbar/profile.png",
  "nickname": "张三",
  "birthday": "1990-01-01",
  "gender": 1,
  "bio": "",
  "manage_uids": ["1001171234567890123"],
  "phone": "",
  "region": "",
  "created_at": "2026-07-19 17:00:00",
  "updated_at": "2026-07-19 17:00:00"
}
```

### 字段详解

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `uid` | string | 临时用户 uid，2 开头，唯一索引 |
| `of_uid` | string | 管理者 uid（创建该临时用户的正式用户） |
| `avatar` | string | 头像路径。默认 `/static/navigationbar/profile.png`（来自 `DEFAULT_AVATAR`） |
| `nickname` | string | 昵称。取自 `tmp_user_data.nickname || tmp_user_data.username || f'临时成员{uid[-4:]}'` |
| `birthday` | string | 生日（YYYY-MM-DD） |
| `gender` | int | 性别（1=男, 2=女, 0=未知） |
| `bio` | string | 简介（初始为空） |
| `manage_uids` | string[] | 管理者 uid 列表（初始只有创建者） |
| `phone` | string | 手机号（初始为空） |
| `region` | string | 地区（初始为空） |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 更新时间 |

### 索引

- `uid` 唯一索引
- `manage_uids` 普通索引
- `replace_invite_secret` 稀疏索引（替换邀请密钥）

### 创建流程

1. 前端提交添加临时用户申请（`add_user_status: 'tmp'`）
2. 后端创建审批消息（`/send_add_family_member`）
3. 前端自动同意审批（`/message_action`）
4. 后端 `apply_add_family_member_action` 检测 `add_user_status == 'tmp'`
5. 调用 `create_tmp_family_user(manager_uid, tmp_user_data)`
6. 生成 uid（`generate_uid('2')` -> 2 开头）
7. 写入 `tmp_user_profile`
8. 初始化 `family_uid_collation_layer`（空文档）

### DEFAULT_AVATAR

```python
# config.py
DEFAULT_AVATAR = str(os.getenv('DEFAULT_USER_AVATAR', '/static/navigationbar/profile.png') or '/static/navigationbar/profile.png').strip()
```

优先级：环境变量 `DEFAULT_USER_AVATAR` > 默认值 `/static/navigationbar/profile.png`。

---

## 4. messages（审批消息，跨模块）

消息集合，存储添加/删除家庭成员的审批消息。

### 示例文档（添加临时用户）

```json
{
  "message_id": "message_20260719145545_eaeb2d",
  "sender_uid": "117843846167236190",
  "carete_at": "2026-07-19 14:55:45",
  "recv_uids": ["117843846167236190"],
  "read_uids": [],
  "approval_groups": [
    {
      "group_name": "家庭父角色管理员",
      "approval_mode": "any_one",
      "approver_uids": ["117843846167236190"],
      "approver_status": "pending",
      "approver_decisions": []
    }
  ],
  "biz_key": "add_family_member:layer_xxx:117843846167236190:",
  "message_type": "add_family_member",
  "message_status": "approval",
  "executed_status": false,
  "executed_at": "",
  "payload": {
    "send_uid": "117843846167236190",
    "from_uid": "117843846167236190",
    "target_uid": "tmp:1700000000000",
    "family_id": "layer_xxx",
    "is_new_family": false,
    "source_family_data": {
      "parent_uids_list": ["117843846167236190", ""],
      "child_uids_list": []
    },
    "add_user_status": "tmp",
    "add_user_uid": "",
    "family_type": "child",
    "from_family_type": "child",
    "form_role": "man",
    "add_role": "woman",
    "appellation": "妻子",
    "relationship": "woman",
    "tmp_user_data": {
      "username": "李四",
      "nickname": "李四",
      "birthday": "1995-05-15",
      "gender": 2,
      "gender_index": 2,
      "avatar": "",
      "avatar_url": ""
    }
  }
}
```

### payload 字段说明（add_family_member 类型）

| 字段 | 说明 |
| --- | --- |
| `send_uid` | 发送者 uid |
| `from_uid` | 发起者 uid（家庭归属者） |
| `target_uid` | 目标用户 uid（临时用户为 `tmp:xxx`，审批后由后端生成真实 uid） |
| `family_id` | 家庭层 id（新家庭为 `'new_child_family'`） |
| `is_new_family` | 是否是新家庭 |
| `source_family_data` | 发起时的家庭快照（`parent_uids_list` + `child_uids_list`） |
| `add_user_status` | `'tmp'`（临时用户）或 `'created'`（正式用户） |
| `add_user_uid` | 被添加用户 uid（临时用户为空，审批后由后端填充） |
| `family_type` | 家庭类型（`'parent'` 或 `'child'`） |
| `from_family_type` | 发起者的家庭类型 |
| `relationship` | 关系角色（`'man'`/`'woman'`/`'child'`） |
| `tmp_user_data` | 临时用户数据（normalized 后的数据） |
| `appellation` | 称谓（如"妻子"、"父亲"） |

### payload 字段说明（del_family_member 类型）

| 字段 | 说明 |
| --- | --- |
| `from_uid` | 发起者 uid |
| `family_id` | 家庭层 id |
| `source_family_data` | 发起时的家庭快照 |
| `del_user_uid` | 被删除用户 uid |
| `del_user_data` | 被删除用户的基础资料（从 `get_userinfo_by_uid` 获取） |
| `delete_uid` | 被删除用户 uid（同 `del_user_uid`） |
| `target_uid` | 被删除用户 uid（同上） |
| `family_type` | 家庭类型 |
| `relationship` | 关系角色 |

### biz_key 格式

| 消息类型 | biz_key 格式 |
| --- | --- |
| `add_family_member` | `add_family_member:{family_id}:{from_uid}:{target_key}` |
| `del_family_member` | `del_family_member:{family_id}:{from_uid}:{delete_uid}` |

`target_key` 对于正式用户是 `add_user_uid`，对于临时用户是 `{username}_{birthday}_{gender}`（因为临时用户在审批前没有 uid）。

**作用**：防止重复创建相同的待处理申请。发送前会检查 `biz_key + executed_status=false` 是否已存在。

---

## 5. 家庭关系模型

### 5.1 父家庭（parent family）

用户作为子女所在的家庭：
- `parent_uids_list[0]` = 父亲
- `parent_uids_list[1]` = 母亲
- `child_uids_list` = 兄弟姐妹（含自己）

展开父家庭时，画布在**上方**添加父母卡片，在**同层**添加兄弟姐妹卡片。

### 5.2 子家庭（child family）

用户作为父母（夫或妻）所在的家庭：
- `parent_uids_list[0]` = 丈夫
- `parent_uids_list[1]` = 妻子
- `child_uids_list` = 子女

展开子家庭时，画布在**下方**添加子女卡片，在**同层**添加配偶卡片。

### 5.3 多个子家庭

一个用户可以有多个子家庭（再婚/多段关系场景）：
- `child_layer_ids` 数组包含多个 `layer_id`
- 画布上通过"切换子家庭"按钮在多个子家庭间切换
- `showChildFamilyIndex` 记录当前展示的子家庭索引

### 5.4 新子家庭

用户可以通过"新子家庭"功能与他人重组新的家庭：
- 前端传 `family_id: 'new_child_family'`
- 后端 `apply_add_family_member_action` 检测到 `is_new_family` 时生成新的 `layer_id`
- 同时更新发起人和新成员的 `family_uid_collation_layer`

---

## 6. 权限与可见性

### 6.1 manage 权限

- 用户 A 的 `manage_uids` 包含用户 B 的 uid -> A 可以管理 B
- manage 权限可执行的操作：修改关系、隐私设置、添加/删除成员、查看生涯
- 临时用户的 `manage_uids` 默认包含创建者 uid

### 6.2 visible_level（血缘关系可见级别）

控制其他亲属最远可以看到当前成员的哪一层血缘关系：

| 值 | 说明 |
| --- | --- |
| 0 | 只有直系可见（父母、子女） |
| 1 | 亲兄弟可见 |
| 2 | 叔婶可见 |
| 3 | 堂表兄弟可见 |
| 4 | 子侄可见 |
| 99 | 所有人可见 |

后端 `can_family_member_be_visible(target_uid, current_distance)` 判断：`current_distance <= visible_level` 时可见。

### 6.3 show_career（生涯可见性）

| show_career | default_career | share_id | 效果 |
| --- | --- | --- | --- |
| false | - | - | 亲属不可查看生涯 |
| true | true | - | 亲属可查看全部生涯 |
| true | false | 有值 | 亲属只可查看指定分享 |
| true | false | 空 | 不可查看（未设置分享） |

---

## 7. 关系称谓计算

### 7.1 relation_chain（关系链）

关系链是一个字符串数组，描述从根用户到目标用户的关系路径：

| 关系链 | 称谓 |
| --- | --- |
| `[]` | 我 |
| `['father']` | 父亲 |
| `['mother']` | 母亲 |
| `['spouse']` | 伴侣 |
| `['son']` | 儿子 |
| `['daughter']` | 女儿 |
| `['bigbrother']` | 哥哥 |
| `['smallbrother']` | 弟弟 |
| `['bigsister']` | 姐姐 |
| `['smallsister']` | 妹妹 |
| `['father', 'father']` | 祖父（由 calculate_kinship 计算） |
| `['father', 'brother']` | 伯父（由 calculate_kinship 计算） |

### 7.2 calculate_kinship

复杂关系链（长度 > 1）通过 `backend/utils/calculate_appellation.py` 的 `calculate_kinship` 函数计算。

该函数从 `oldbackend/utils/calculate_appellation.py` 复制而来，动态加载：

```python
calculate_kinship = None
for _candidate_path in [
    Path(__file__).resolve().parent.parent.parent / 'utils' / 'calculate_appellation.py',
    Path(__file__).resolve().parent.parent.parent.parent / 'oldbackend' / 'utils' / 'calculate_appellation.py',
]:
    if not _candidate_path.exists():
        continue
    # 动态加载模块...
    calculate_kinship = getattr(module, 'calculate_kinship', None)
    if calculate_kinship:
        break
```

如果加载失败，`get_appellation_by_relation_chain` 会回退到简单映射（只支持长度为 1 的关系链），复杂关系返回"亲属"。

### 7.3 关系链构建规则

`build_next_relation_chain(select_family_type, select_uid, member_uid, member_role, current_relation_chain)`：

| select_family_type | member_role | 追加到关系链 |
| --- | --- | --- |
| parent | man | `+['father']` |
| parent | woman | `+['mother']` |
| parent | child | `+[get_sibling_relation_key()]` |
| child | man/woman | `+['spouse']` |
| child | child | `+['son'或'daughter']`（按性别） |

`get_sibling_relation_key(select_uid, sibling_uid)` 根据生日和性别判断：
- 生日早于 select_uid -> `bigbrother`/`bigsister`
- 生日晚于 select_uid -> `smallbrother`/`smallsister`
