# 族谱关系树数据模型

## 双集合设计

族谱模块使用**两个 MongoDB 集合**共同表达家族关系：

1. `family_uid_collation_layer` - 用户族谱索引（每个用户一条）
2. `family_layer` - 家庭层（每个家庭一条）

### 设计理念

- **家庭层**：一个家庭 = 一对父母 + 他们的子女
- **用户索引**：记录每个用户参与了哪些家庭层（作为子女的父家庭 + 作为父母的子家庭）
- 一个用户可以有 **1 个父家庭** 和 **多个子家庭**（再婚/多段关系场景）

---

## 1. family_uid_collation_layer（用户族谱索引）

每个用户（含临时用户）一条文档，记录该用户参与了哪些家庭层。

### 示例文档

```json
{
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
    "passwd": "",
    "default_career": true
  }
}
```

### 字段说明

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `uid` | string | 用户 uid，唯一索引 |
| `parent_layer_ids` | string[] | 该用户作为子女的家庭层 id 列表（父家庭，通常最多 1 个） |
| `child_layer_ids` | string[] | 该用户作为父母的家庭层 id 列表（子家庭，可多个） |
| `privacy_setting` | object | 族谱隐私设置 |

### privacy_setting 字段说明

| 字段 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `show_career` | boolean | `true` | 是否在族谱中显示生涯 |
| `visible_level` | number | `99` | 血缘关系可见级别（0=只直系, 1=亲兄弟, 2=叔婶, 3=堂表兄弟, 4=子侄, 99=所有人） |
| `share_id` | string | `""` | 指定可见的生涯分享 id（`default_career=false` 时生效） |
| `passwd` | string | `""` | 分享密码 |
| `default_career` | boolean | `true` | 是否使用默认全部生涯（`true` 时忽略 `share_id`） |

### 索引

- `uid` 唯一索引

### 初始化

用户首次被加入族谱时（创建用户或添加临时成员），后端调用 `init_family_uid_collation_layer(uid)` 自动创建空文档：

```python
{
  "parent_layer_ids": [],
  "child_layer_ids": [],
  "privacy_setting": {"show_career": True, "visible_level": 99, "share_id": "", "passwd": "", "default_career": True},
  "uid": safe_uid
}
```

---

## 2. family_layer（家庭层）

每个家庭一条文档，记录这个家庭的父母和子女。

### 示例文档

```json
{
  "layer_id": "layer_20260719140000_abc123",
  "parent_uids_list": ["117843846167236190", "117844434528034871"],
  "child_uids_list": ["117845000000000001", "117845000000000002"]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `layer_id` | string | 家庭层 id，唯一索引，格式 `layer_` + 时间戳 + 随机 hex |
| `parent_uids_list` | string[2] | 父母 uid 数组，固定 2 槽位：`[0]`=父亲/丈夫，`[1]`=母亲/妻子，空位为 `""` |
| `child_uids_list` | string[] | 子女 uid 数组 |

### 索引

- `layer_id` 唯一索引

### 旧字段兼容

后端 `normalize_family_layer_members()` 兼容旧版字段名：
- `man_uid` / `woman_uid` -> `parent_uids_list`
- `child_uids` / `child` -> `child_uids_list`

写入时通过 `$unset` 清理旧字段。

---

## 家庭关系模型

### 父家庭（parent family）

用户作为子女所在的家庭，包含：
- 父亲（`parent_uids_list[0]`）
- 母亲（`parent_uids_list[1]`）
- 兄弟姐妹（`child_uids_list` 中的其他成员）

展开父家庭时，画布在**上方**添加父母卡片，在**同层**添加兄弟姐妹卡片。

### 子家庭（child family）

用户作为父母（夫或妻）所在的家庭，包含：
- 配偶（`parent_uids_list` 中的另一方）
- 子女（`child_uids_list`）

展开子家庭时，画布在**下方**添加子女卡片，在**同层**添加配偶卡片。

### 多个子家庭

一个用户可以有多个子家庭（再婚/多段关系场景）：
- `child_layer_ids` 数组包含多个 `layer_id`
- 画布上通过"切换子家庭"按钮在多个子家庭间切换
- `showChildFamilyIndex` 记录当前展示的子家庭索引

### 新子家庭

用户可以通过"新子家庭"功能与他人重组新的家庭：
- 前端传 `family_id: 'new_child_family'`
- 后端 `apply_add_family_member_action` 检测到 `is_new_family` 时生成新的 `layer_id`
- 同时更新发起人和新成员的 `family_uid_collation_layer`

---

## 成员增删流程

### 添加家庭成员

1. 前端调用 `/send_add_family_member` 创建审批消息
2. 消息接收人：父亲管理员、母亲管理员、被添加人管理员（正式用户）
3. 当前用户有 manage 权限时，前端自动调用 `/message_action` 同意审批
4. 后端 `apply_add_family_member_action`：
   - 临时用户：先调用 `create_tmp_family_user` 创建临时用户
   - 新家庭：生成 `layer_id`，初始化 `parent_uids_list` 和 `child_uids_list`
   - 已有家庭：调用 `add_user_to_family_layer` 添加成员
   - 更新 `family_layer` 和双方的 `family_uid_collation_layer`
5. 返回 `frontend_action: {type: 'refresh_family_card', uid, direction}`
6. 前端通过 `emitFamilyTreeRefresh` 广播，画布重新展开对应方向

### 删除家庭成员

1. 前端调用 `/send_delete_family_member` 创建审批消息
2. 消息接收人：父亲管理员、母亲管理员、被删除人管理员
3. 自动同意审批后，后端 `apply_delete_family_member_action`：
   - 调用 `remove_user_from_family_layer` 从家庭层移除
   - 更新双方的 `family_uid_collation_layer`
   - 如果家庭层只剩发起人一人，删除整个家庭层

---

## 权限与可见性

### manage 权限

- 用户 A 的 `manage_uids` 包含用户 B 的 uid -> A 可以管理 B
- manage 权限可执行的操作：修改关系、隐私设置、添加/删除成员、查看生涯
- 临时用户的 `manage_uids` 默认包含创建者 uid

### visible_level（血缘关系可见级别）

控制其他亲属最远可以看到当前成员的哪一层血缘关系：

| 值 | 说明 |
| --- | --- |
| 0 | 只有直系可见 |
| 1 | 亲兄弟可见 |
| 2 | 叔婶可见 |
| 3 | 堂表兄弟可见 |
| 4 | 子侄可见 |
| 99 | 所有人可见 |

后端 `can_family_member_be_visible(target_uid, current_distance)` 判断：`current_distance <= visible_level` 时可见。

### show_career（生涯可见性）

控制族谱中的其他亲属能否查看该成员的生涯记录：
- `true` + `default_career=true` -> 可查看全部生涯
- `true` + `default_career=false` + `share_id` -> 只可查看指定分享
- `false` -> 不可查看

---

## 关系称谓计算

后端通过 `relation_chain`（关系链数组）计算成员间的称谓：

| 关系链 | 称谓 |
| --- | --- |
| `['father']` | 父亲 |
| `['mother']` | 母亲 |
| `['spouse']` | 伴侣 |
| `['son']` | 儿子 |
| `['daughter']` | 女儿 |
| `['bigbrother']` | 哥哥 |
| `['smallbrother']` | 弟弟 |
| `['bigsister']` | 姐姐 |
| `['smallsister']` | 妹妹 |

复杂关系链（如 `['father', 'father']` = 爷爷）通过 `calculate_kinship()` 函数计算，该函数从 `backend/utils/calculate_appellation.py` 动态加载。

关系链构建规则（`build_next_relation_chain`）：
- 展开父家庭：man->father, woman->mother, child->兄弟姐妹（按生日和性别判断大小）
- 展开子家庭：man/woman->spouse, child->son/daughter（按性别判断）
