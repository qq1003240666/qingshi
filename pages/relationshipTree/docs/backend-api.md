# 族谱关系树 后端接口文档

后端代码位置：`backend/modules/family/`
- 路由：`router.py`
- 业务逻辑：`service.py`

所有接口都需要 `Authorization: Bearer <accessToken>` 请求头（通过 `oauth2_scheme` 依赖注入）。

---

## 接口 1：/get_family_data

### 用途
获取指定用户的父家庭或子家庭数据，用于画布展开。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| select_uid | string | 是 | 要查询的目标用户 uid |
| select_family_type | string | 是 | `'parent'`（父家庭）或 `'child'`（子家庭） |
| current_distance | int | 否 | 当前血缘距离（默认 0），用于权限校验 |
| relation_chain | array | 否 | 关系链（如 `['father', 'mother']`），用于计算称谓 |
| uid_cache | array | 否 | 已在画布上的 uid 列表，后端会过滤掉这些用户避免重复 |
| display_siblings | bool | 否 | 是否显示兄弟姐妹（默认 true） |
| select_child_family_index | int | 否 | 子家庭索引（多个子家庭时切换，默认 0） |

### 处理流程

```
1. require_valid_token(token) -> 校验 token，提取 payload
2. ensure_existing_user_uid(select_uid) -> 校验 uid 有效
3. ensure_family_uid_collation_document(select_uid) -> 获取族谱索引（不存在则创建）
4. get_selected_family_layer_id(document, select_family_type, select_child_family_index)
   ├─ parent -> parent_layer_ids[0]
   └─ child  -> child_layer_ids[index]
5. get_family_layer_document(layer_id) -> 获取家庭层文档
6. normalize_family_layer_members(layer_document)
   ├─ parent_uids_list = [man_uid, woman_uid]（兼容旧字段）
   └─ child_uids_list = [...]
7. 遍历家庭成员，构建输出：
   ├─ man = build_family_member_output('parent', select_uid, man_uid, 'man', current_distance, relation_chain)
   ├─ woman = build_family_member_output('parent', select_uid, woman_uid, 'woman', ...)
   └─ childs = [build_family_member_output(..., child_uid, 'child', ...) for each child]
   
   每个成员通过 should_keep_member 过滤：
   ├─ uid 不在 uid_cache 中（避免重复）
   └─ can_family_member_be_visible(uid, distance) -> 血缘距离 <= visible_level
   
   对于 parent 类型且 !display_siblings，跳过非 select_uid 的兄弟姐妹
8. 返回 { family_data: { man, woman, childs }, child_family_count }
```

### build_family_member_output

构建成员输出，核心是计算 `appellation`（称谓）：

```python
def build_family_member_output(select_family_type, select_uid, member_uid, member_role, current_distance, relation_chain):
    next_relation_chain = build_next_relation_chain(...)  # 构建关系链
    next_distance = get_next_family_distance(...)         # 计算血缘距离
    return {
        'uid': member_uid,
        'appellation': get_appellation_by_relation_chain(next_relation_chain, select_uid, member_uid),
        'current_distance': next_distance,
        'relation_chain': next_relation_chain,
        'of_direction': get_member_of_direction(...)  # 'root'/'parent'/'child'
    }
```

### build_next_relation_chain

根据展开方向和角色，追加关系链：

| select_family_type | member_role | 追加 |
| --- | --- | --- |
| parent | man | `+['father']` |
| parent | woman | `+['mother']` |
| parent | child | `+[get_sibling_relation_key()]`（按生日和性别判断哥哥/弟弟/姐姐/妹妹） |
| child | man/woman | `+['spouse']` |
| child | child | `+['son'或'daughter']`（按性别） |

### get_appellation_by_relation_chain

```python
def get_appellation_by_relation_chain(relation_chain, select_uid, member_uid):
    if not relation_chain:
        return '我'
    
    # 优先使用 calculate_kinship（从 calculate_appellation.py 动态加载）
    if calculate_kinship and select_uid and member_uid:
        select_userinfo = get_userinfo_by_uid(select_uid)
        member_userinfo = get_userinfo_by_uid(member_uid)
        return calculate_kinship(relation_chain, select_userinfo, member_userinfo)
    
    # fallback：简单映射
    if relation_chain == ['father']: return '父亲'
    if relation_chain == ['mother']: return '母亲'
    if relation_chain == ['spouse']: return '伴侣'
    # ... 其他
    return '亲属'
```

### 出参

```json
{
  "code": 200,
  "message": "获取家庭数据成功",
  "data": {
    "family_data": {
      "man": { "uid": "...", "appellation": "父亲", "current_distance": 0, "relation_chain": ["father"], "of_direction": "child" },
      "woman": { "uid": "...", "appellation": "母亲", ... },
      "childs": [
        { "uid": "...", "appellation": "哥哥", "current_distance": 1, ... }
      ]
    },
    "child_family_count": 2
  }
}
```

---

## 接口 2：/get_all_family_data

### 用途
获取指定用户的全部家庭关系（父家庭 + 所有子家庭），用于"修改关系"菜单展示。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| select_uid | string | 是 | 目标用户 uid |

### 处理流程

```
1. 校验 token
2. can_manage_target_user(current_uid, select_uid) -> 权限校验（必须是管理员）
3. ensure_family_uid_collation_document(select_uid) -> 获取族谱索引
4. parent_layer_ids = document.parent_layer_ids
5. child_layer_ids = document.child_layer_ids
6. parent_family_data = get_family_layer_document(parent_layer_ids[0]) if parent_layer_ids else {}
7. child_family_data = [get_family_layer_document(id) for id in child_layer_ids]
8. 返回 { parent_family_data, child_family_data }
```

### 出参

```json
{
  "code": 200,
  "data": {
    "parent_family_data": {
      "layer_id": "...",
      "parent_uids_list": ["父亲uid", "母亲uid"],
      "child_uids_list": ["子女1uid", "子女2uid"]
    },
    "child_family_data": [
      { "layer_id": "...", "parent_uids_list": ["丈夫uid", "妻子uid"], "child_uids_list": [...] }
    ]
  }
}
```

---

## 接口 3：/get_user_family_privacy_setting

### 用途
获取指定用户的族谱隐私设置。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| uid | string | 是 | 目标用户 uid |

### 处理流程

```
1. 校验 token
2. can_manage_target_user(current_uid, uid) -> 权限校验
3. ensure_family_uid_collation_document(uid) -> 获取族谱索引
4. normalize_family_privacy_setting(document.privacy_setting) -> 规范化
5. 返回 { uid, privacy_setting }
```

### normalize_family_privacy_setting

```python
def normalize_family_privacy_setting(privacy_setting):
    show_career = bool(privacy_setting.get('show_career', True))
    share_id = str(privacy_setting.get('share_id', '') or '').strip()
    default_career = bool(privacy_setting.get('default_career', True))
    visible_level = max(0, min(int(privacy_setting.get('visible_level', 99)), 99))
    
    share_title = ''
    if show_career and not default_career and share_id:
        # 从 share_career 集合查询分享标题
        share_doc = db_operator.find_one('share_career', {'share_id': share_id})
        if share_doc['success'] and share_doc['data']:
            share_title = str(share_doc['data'].get('title', '')).strip() or share_id
    else:
        share_id = ''  # 不符合条件的清空 share_id
    
    return {
        'show_career': show_career,
        'visible_level': visible_level,
        'share_id': share_id,
        'share_title': share_title,
        'default_career': bool(show_career and default_career)
    }
```

---

## 接口 4：/edit_user_family_privacy_setting

### 用途
修改指定用户的族谱隐私设置。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| uid | string | 是 | 目标用户 uid |
| privacy_setting | object | 是 | 隐私设置对象 |
| privacy_setting.show_career | bool | 否 | 是否在族谱中显示生涯 |
| privacy_setting.visible_level | int | 否 | 血缘关系可见级别（0-99） |
| privacy_setting.share_id | string | 否 | 指定可见的生涯分享 id |
| privacy_setting.default_career | bool | 否 | 是否使用默认全部生涯 |

### 处理流程

```
1. 校验 token
2. ensure_experience_user_action_allowed(payload) -> 体验用户禁止操作
3. can_manage_target_user(current_uid, uid) -> 权限校验
4. ensure_family_uid_collation_document(uid) -> 确保族谱索引存在
5. normalize_family_privacy_setting(privacy_setting) -> 规范化（含查询 share_title）
6. db_operator.update_one('family_uid_collation_layer', {'uid': uid}, {'privacy_setting': ...})
7. 返回 { uid, privacy_setting }
```

---

## 接口 5：/send_add_family_member

### 用途
发送添加家庭成员申请（创建审批消息）。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| from_uid | string | 是 | 发起者 uid |
| target_uid | string | 是 | 目标用户 uid（临时用户为 `tmp:xxx`） |
| family_type | string | 是 | `'parent'` 或 `'child'` |
| relationship | string | 是 | `'man'`、`'woman'` 或 `'child'` |
| family_id | string | 否 | 家庭层 id（新家庭传 `'new_child_family'`） |
| add_user_status | string | 否 | `'tmp'`（临时用户）或 `'created'`（正式用户） |
| add_user_uid | string | 否 | 被添加用户 uid（临时用户为空） |
| tmp_user_data | object | 否 | 临时用户数据（username, gender_index, birthday） |

### 处理流程

```
1. 校验 token + 体验用户禁止操作
2. can_manage_target_user(current_uid, from_uid) -> 权限校验
3. validate_add_family_member_request(...)
   ├─ normalize_tmp_family_user_data(tmp_user_data) -> 规范化临时用户数据
   ├─ 校验临时用户名长度 ≤ 8
   ├─ 校验性别与角色匹配（man->1, woman->2）
   ├─ 校验生日有效
   ├─ 校验年龄差（伴侣 ≤50 岁，父母比子女 ≥10 岁）
   └─ build_family_source_snapshot(from_uid, family_id, family_type) -> 家庭快照
4. audit_text_fields_before_save -> 文字内容审核
5. build_add_family_member_message(current_uid, payload_data)
   ├─ build_family_approval_groups_for_add(payload_data) -> 审批组
   │   ├─ 父角色管理员审批组（any_one 模式）
   │   ├─ 母角色管理员审批组（any_one 模式）
   │   └─ 被邀请人管理员审批组（仅正式用户）
   ├─ 生成 message_id
   ├─ biz_key = f"add_family_member:{family_id}:{from_uid}:{target_key}"
   └─ 消息文档 = { message_id, sender_uid, recv_uids, approval_groups, payload, ... }
6. 检查是否已存在待处理的相同申请（按 biz_key 查询）
7. db_operator.insert_one('messages', message_document)
8. 返回 { message_id }
```

---

## 接口 6：/send_delete_family_member

### 用途
发送删除家庭成员申请（创建审批消息）。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| from_uid | string | 是 | 发起者 uid |
| delete_uid | string | 是 | 被删除用户 uid |
| family_type | string | 是 | `'parent'` 或 `'child'` |
| relationship | string | 是 | `'man'`、`'woman'` 或 `'child'` |
| family_id | string | 是 | 家庭层 id |

### 处理流程

```
1. 校验 token + 体验用户禁止操作
2. can_manage_target_user(current_uid, from_uid) -> 权限校验
3. build_family_source_snapshot(from_uid, family_id, family_type) -> 家庭快照
4. get_userinfo_by_uid(delete_uid) -> 获取被删除用户信息
5. build_delete_family_member_message(current_uid, payload_data)
   ├─ build_family_approval_groups_for_delete(payload_data)
   │   ├─ 父角色管理员审批组
   │   ├─ 母角色管理员审批组
   │   └─ 被删除成员管理员审批组
   ├─ biz_key = f"del_family_member:{family_id}:{from_uid}:{delete_uid}"
   └─ 消息文档
6. 检查重复申请
7. 写入 messages 集合
8. 返回 { message_id }
```

---

## 接口 7：/message_action（跨模块，来自 message 模块）

### 用途
审批操作（同意/拒绝）。族谱页面调用此接口自动同意添加/删除申请。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| message_id | string | 是 | 消息 id |
| action | string | 是 | `'approved'` 或 `'refuse'` |
| comment | string | 否 | 审批备注 |

### 处理流程（族谱相关部分）

```
1. 校验 token + 体验用户禁止操作
2. 查询消息文档
3. 权限校验：current_uid 必须在 recv_uids 中
4. 已处理校验：executed_status 不能为 true
5. 审批组决策更新：apply_message_group_decision()
   ├─ 记录当前用户的决策（action, action_at, comment）
   └─ 更新审批组状态
6. 如果 action == 'refuse'：
   ├─ 更新消息状态为 refuse
   └─ 返回成功
7. 如果 action == 'approved'：
   ├─ 检查所有审批组是否都已通过
   ├─ 未全部通过 -> 更新消息状态为 approval，返回"等待其他审批组"
   └─ 全部通过 -> 执行消息动作：
       ├─ add_family_member -> apply_add_family_member_action()
       ├─ del_family_member -> apply_delete_family_member_action()
       └─ 其他类型...
8. 更新消息状态为 approved
9. 返回 { message_id, action, frontend_action }
```

### apply_add_family_member_action（核心执行逻辑）

```python
def apply_add_family_member_action(message_document, approved=True):
    if not approved:
        return {'success': True, 'message': '添加家庭成员申请已拒绝'}
    
    payload = message_document['payload']
    
    # 1. 如果是临时用户，先创建临时用户
    if add_user_status == 'tmp' or (tmp_user_data and not add_user_uid):
        create_result = create_tmp_family_user(sender_uid or from_uid, tmp_user_data)
        add_user_uid = create_result['data']['uid']  # 获取新生成的 uid（2开头）
    
    # 2. 确定家庭层
    if is_new_family or not family_id:
        # 新家庭：生成 layer_id，初始化 parent_uids_list 和 child_uids_list
        family_id = generate_family_layer_id()
        if from_family_type == 'parent':
            child_uids_list = [from_uid]
        else:
            # 根据性别放入 parent_uids_list 对应位置
            parent_uids_list[0 or 1] = from_uid
    else:
        # 已有家庭：校验 family_id 属于 from_uid 的对应家庭层
        layer_document = get_family_layer_document(family_id)
    
    # 3. 添加成员到家庭层
    add_result = add_user_to_family_layer(layer_document, add_user_uid, relationship)
    # man -> parent_uids_list[0]
    # woman -> parent_uids_list[1]
    # child -> child_uids_list.append
    
    # 4. 持久化家庭层
    save_family_layer_document(normalized_layer)
    
    # 5. 更新双方的族谱索引
    update_family_uid_layer_membership(add_user_uid, family_id, new_member_role_type, 'add')
    if is_new_family:
        update_family_uid_layer_membership(from_uid, family_id, from_user_role_type, 'add')
    
    # 6. 返回 frontend_action（通知前端刷新）
    return {
        'success': True,
        'data': {
            'family_id': family_id,
            'add_user_uid': add_user_uid,
            'frontend_action': build_family_message_frontend_action(from_uid, from_family_type)
            # frontend_action = { type: 'refresh_family_card', uid: from_uid, direction: from_family_type }
        }
    }
```

### create_tmp_family_user

```python
def create_tmp_family_user(manager_uid, tmp_user_data):
    uid = generate_uid('2')  # 生成 2 开头的临时用户 uid
    now_text = format_time_text()
    document = {
        'uid': uid,
        'of_uid': manager_uid,                    # 管理者 uid
        'avatar': tmp_user_data.get('avatar', '') or DEFAULT_AVATAR,  # 默认头像
        'nickname': tmp_user_data.get('nickname', '') or tmp_user_data.get('username', '') or f'临时成员{uid[-4:]}',
        'birthday': tmp_user_data.get('birthday', ''),
        'gender': int(tmp_user_data.get('gender', 0) or 0),
        'bio': '',
        'manage_uids': [manager_uid],             # 管理者列表
        'phone': '',
        'region': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    db_operator.insert_one('tmp_user_profile', document)
    init_family_uid_collation_layer(uid)  # 初始化族谱索引
    return {'success': True, 'data': document}
```

### apply_delete_family_member_action

```python
def apply_delete_family_member_action(message_document, approved=True):
    if not approved:
        return {'success': True, 'message': '删除家庭成员申请已拒绝'}
    
    payload = message_document['payload']
    layer_document = get_family_layer_document(family_id)
    
    # 1. 从家庭层移除成员
    remove_result = remove_user_from_family_layer(layer_document, delete_uid)
    # parent_uids_list[0或1] = ''，或 child_uids_list.remove(delete_uid)
    
    # 2. 更新被删除成员的族谱索引
    update_family_uid_layer_membership(delete_uid, family_id, 'parent', 'remove')
    update_family_uid_layer_membership(delete_uid, family_id, 'child', 'remove')
    
    # 3. 如果家庭层只剩发起人一人，删除整个家庭层
    remaining_uid_list = [uid for uid in normalized_layer['parent_uids_list'] + normalized_layer['child_uids_list'] if uid]
    if remaining_uid_list == [from_uid]:
        db_operator.delete_one('family_layer', {'layer_id': family_id})
        update_family_uid_layer_membership(from_uid, family_id, 'parent', 'remove')
        update_family_uid_layer_membership(from_uid, family_id, 'child', 'remove')
    else:
        save_family_layer_document(normalized_layer)
    
    # 4. 返回 frontend_action
    return {
        'success': True,
        'data': {
            'family_id': family_id,
            'deleted_layer': remaining_uid_list == [from_uid],
            'frontend_action': build_family_message_frontend_action(from_uid, family_type)
        }
    }
```

---

## 接口 8：/get_tmp_user_replace_invite_info

### 用途
获取临时用户的替换邀请信息（邀请码 + 二维码）。

### 入参

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| target_uid | string | 是 | 临时用户 uid（2 开头） |

### 出参

```json
{
  "code": 200,
  "data": {
    "invite_code": "ABC123",
    "qr_code_base64": "data:image/png;base64,...",
    "target_uid": "2001..."
  }
}
```

---

## 辅助函数说明

### build_family_source_snapshot

```python
def build_family_source_snapshot(from_uid, family_id, family_type):
    if family_id and family_id != 'new_child_family':
        # 已有家庭：从 family_layer 获取快照
        layer_document = get_family_layer_document(family_id)
        return {
            'child_uids_list': normalized_layer['child_uids_list'],
            'parent_uids_list': normalized_layer['parent_uids_list'],
        }
    
    # 新家庭：根据 family_type 构建初始快照
    if family_type == 'parent':
        return { 'child_uids_list': [from_uid], 'parent_uids_list': ['', ''] }
    else:
        parent_uids_list = ['', '']
        if get_family_member_gender(from_uid) == 2:
            parent_uids_list[1] = from_uid
        else:
            parent_uids_list[0] = from_uid
        return { 'child_uids_list': [], 'parent_uids_list': parent_uids_list }
```

### build_family_approval_groups_for_add

```python
def build_family_approval_groups_for_add(payload_data):
    family_snapshot = payload_data['source_family_data']
    parent_uids_list = family_snapshot['parent_uids_list']
    father_uid = parent_uids_list[0]
    mother_uid = parent_uids_list[1]
    
    approval_groups = []
    
    # 父角色管理员审批组
    if father_uid:
        approval_groups.append({
            'approval_mode': 'any_one',  # 任一人审批即可
            'approver_uids': build_family_message_receivers(father_uid),  # 父亲的管理者列表
            'group_name': '家庭父角色管理员',
            'approver_decisions': [],
            'approver_status': 'pending',
        })
    
    # 母角色管理员审批组
    if mother_uid:
        approval_groups.append({ ... })
    
    # 被邀请人管理员审批组（仅正式用户）
    if add_user_status == 'created' and add_user_uid:
        approval_groups.append({
            'approver_uids': build_family_message_receivers(add_user_uid),
            'group_name': '被邀请人管理员',
            ...
        })
    
    # 如果没有审批组（如父母都不存在），使用发起人作为审批人
    if not approval_groups:
        approval_groups.append({
            'approver_uids': build_family_message_receivers(from_uid),
            'group_name': '添加家庭成员审批',
            ...
        })
    
    return approval_groups
```

### build_family_message_frontend_action

```python
def build_family_message_frontend_action(target_uid, direction):
    if not target_uid or direction not in {'parent', 'child'}:
        return {}
    return {
        'type': 'refresh_family_card',
        'uid': target_uid,       # 要刷新的卡片 uid
        'direction': direction,  # 刷新方向（parent/child）
    }
```

前端收到后通过 `emitFamilyTreeRefresh` 广播，触发 `refreshCurrentRelationshipView(uid, direction)` 重新展开对应方向。
