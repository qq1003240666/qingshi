# 族谱关系树 场景数据流转链路

本文档通过 6 个核心场景，端到端展示从前端用户操作到后端数据处理再到数据库写入的完整链路。每个场景都标注了涉及的文件、函数、接口、集合。

---

## 场景 1：首次打开族谱页面

### 用户操作
用户点击 tabBar"族谱"进入页面。

### 数据流转

```
[前端] pages/relationshipTree/relationshipTree.vue
  ├─ onLoad(options)
  │   ├─ bindFamilyTreeRefresh(handleFamilyTreeRefreshEvent)
  │   │   └─ 注册全局事件监听：family-tree-refresh
  │   └─ initializeRelationshipTreePage(options)
  │       ├─ syncCurrentMyUid()
  │       │   └─ currentMyUid = uni.getStorageSync('myUid')
  │       ├─ applyRouteParams(options)
  │       │   └─ rootUid = options.uid || uni.getStorageSync('myUid')
  │       ├─ syncWindowSize()
  │       │   └─ windowWidth/Height = uni.getSystemInfoSync().windowWidth/Height
  │       └─ initPageData()
  │           ├─ syncWindowSize()
  │           ├─ getUserinfo(rootUid)                    [异步] 预加载根用户资料
  │           │   └─ utils/userCache.js
  │           │       ├─ 先查本地缓存 userCache
  │           │       ├─ 缓存未命中 -> httpRequest('/get_userinfo', { select_type:'uid', select_value:rootUid })
  │           │       └─ 写入 userCache + Storage
  │           ├─ restorePageState()
  │           │   └─ 读取 Storage: family-tree-state:{rootUid}
  │           │       -> offsetX, offsetY, scale, displaySiblings, canvasStyleId, cardStyleId
  │           ├─ restoreCanvasData()                     [条件] 如果有缓存
  │           │   └─ 读取 Storage: family-tree-card-list:{rootUid} + family-tree-line-list:{rootUid}
  │           │       -> cardList, lineList
  │           ├─ [无缓存时] initRootCard()
  │           │   └─ cardList = [buildRootCard(rootUid, canvasSize)]
  │           │       -> 根节点居中：x = canvasWidth/2 - cardWidth/2, y = canvasHeight/2 - cardHeight/2
  │           ├─ [无视口状态时] restoreCenter()
  │           │   └─ offsetX = -(canvasWidth/2) + (windowWidth/2)
  │           │      offsetY = -(canvasHeight/2) + (windowHeight/2)
  │           │      scale = 1
  │           └─ savePageState()
  │
  ├─ FamilyCanvasBoard 渲染
  │   ├─ canvasContainerStyle -> 画布背景（从 currentCanvasPreset 计算）
  │   ├─ lineColor -> 连线颜色（从 currentCanvasPreset 计算）
  │   ├─ cardStyleConfig -> 卡片配色（从 currentCardPreset 计算）
  │   ├─ cardList -> 遍历渲染卡片
  │   └─ lineList -> lineSegments 计算属性 -> 渲染连线
  │
  └─ FamilyCanvasControls 渲染（缩放按钮）
```

### 涉及文件

| 层 | 文件 | 函数 |
| --- | --- | --- |
| 前端 | `relationshipTree.vue` | `onLoad`, `initializeRelationshipTreePage`, `initPageData` |
| 前端 | `useFamilyTreeStore.js` | `restorePageState`, `restoreCanvasData`, `restoreCenter` |
| 前端 | `useFamilyCanvas.js` | `initRootCard` |
| 前端 | `adapters/familyTreeNormalizer.js` | `buildRootCard` |
| 前端 | `utils/userCache.js` | `getUserinfo` |
| 后端 | `/get_userinfo` | 获取用户资料（跨模块 common） |
| 数据库 | `user_profile` / `tmp_user_profile` | 读取用户资料 |
| 数据库 | Storage | 读取 `family-tree-*:{uid}` |

---

## 场景 2：展开父家庭

### 用户操作
用户点击一张卡片 -> 右侧菜单弹出 -> 点击"展开父家庭"。

### 数据流转

```
[前端] 用户点击卡片
  └─ FamilyCanvasBoard.vue
      └─ handleCardPressEnd(cardInfo)                    [useFamilyInteraction.js]
          ├─ 500ms 内松手 -> 单击
          └─ openCardMenu(cardInfo)                       [useFamilyTreeStore.js]
              ├─ currentSelectCard = cardInfo
              ├─ currentMenuType = 'menu'
              └─ popupVisible = true
                  └─ FamilyRightMenu 渲染（从右滑入动画）
                      └─ MainMenu 渲染
                          └─ 显示"展开父家庭"按钮（showExpandParent 计算属性）

[前端] 用户点击"展开父家庭"
  └─ handleToggleParentFamily()                          [useFamilyMenu.js]
      ├─ currentCard.parentExpandState == false -> 展开
      └─ expandParentFamily(currentCard)                 [useFamilyCanvas.js]
          │
          ├─ 步骤 1：调用后端获取家庭数据
          │   requestGetFamilyData({
          │       select_uid: cardInfo.uid,
          │       select_family_type: 'parent',
          │       current_distance: cardInfo.current_distance,
          │       relation_chain: cardInfo.relationChain,
          │       uid_cache: [已在画布上的uid列表],  // 避免重复返回
          │       display_siblings: displaySiblings.value,
          │       select_child_family_index: cardInfo.showChildFamilyIndex,
          │   })
          │   └─ httpRequest('/get_family_data', payload)
          │       │
          │       ▼
          │   [后端] /get_family_data                    [router.py]
          │       ├─ require_valid_token(token) -> 校验登录
          │       ├─ ensure_family_uid_collation_document(select_uid)
          │       │   └─ 查询 family_uid_collation_layer
          │       │       └─ 不存在 -> init_family_uid_collation_layer(uid) 创建空文档
          │       ├─ get_selected_family_layer_id(document, 'parent', 0)
          │       │   └─ return document.parent_layer_ids[0]
          │       ├─ get_family_layer_document(layer_id)
          │       │   └─ 查询 family_layer 集合
          │       ├─ normalize_family_layer_members(layer_document)
          │       │   ├─ parent_uids_list = [man_uid, woman_uid]（兼容旧字段）
          │       │   └─ child_uids_list = [...]
          │       ├─ 遍历家庭成员构建输出：
          │       │   ├─ build_family_member_output('parent', select_uid, man_uid, 'man', ...)
          │       │   │   ├─ build_next_relation_chain -> ['father']
          │       │   │   ├─ get_appellation_by_relation_chain(['father']) -> '父亲'
          │       │   │   │   └─ calculate_kinship(['father'], select_userinfo, member_userinfo) -> '父亲'
          │       │   │   └─ return { uid, appellation:'父亲', current_distance:0, relation_chain:['father'], of_direction:'child' }
          │       │   ├─ woman -> { appellation:'母亲', relation_chain:['mother'], ... }
          │       │   └─ childs -> [兄弟姐妹列表]
          │       │       └─ 每个成员通过 should_keep_member 过滤：
          │       │           ├─ uid 不在 uid_cache 中
          │       │           ├─ can_family_member_be_visible(uid, distance) -> 血缘距离 <= visible_level
          │       │           └─ parent 类型且 !display_siblings -> 跳过非 select_uid 的兄弟姐妹
          │       └─ 返回 { family_data: { man, woman, childs }, child_family_count }
          │
          ├─ 步骤 2：规范化家庭数据（补全缺失的父母为占位符）
          │   normalizeParentFamilyData(familyData)
          │   ├─ 没有 man -> buildMissingParentPlaceholder('man')
          │   │   -> { uid:'5xxx', username:'未填入', gender_index:1, isPlaceholder:true }
          │   └─ 没有 woman -> buildMissingParentPlaceholder('woman')
          │
          ├─ 步骤 3：构建新卡片
          │   buildParentFamilyCards(cardInfo, familyData, childFamilyCount)
          │   ├─ 父亲卡片：x = 中心 - cardWidth - gap/2, y = cardInfo.y - levelGap
          │   ├─ 母亲卡片：x = 中心 + gap/2, y = cardInfo.y - levelGap
          │   └─ 兄弟姐妹卡片：排列在 cardInfo.y 同一行
          │
          ├─ 步骤 4：碰撞避让
          │   resolveExpandedCardLayout(nextCards)
          │   ├─ 检查新卡片与已有卡片是否重叠
          │   ├─ 遍历候选偏移量 [0, +step, -step, +2*step, ...]
          │   └─ 找到第一个无碰撞的位置（或碰撞最少的位置）
          │
          ├─ 步骤 5：合并到画布
          │   cardList = mergeCardList(cardList, nextCards)  // 按 uid 去重合并
          │   lineList = mergeLineList(lineList, buildParentFamilyLine(cardInfo, familyData))
          │
          ├─ 步骤 6：更新选中卡片状态
          │   updateCard(cardInfo.uid, {
          │       parentExpandState: true,
          │       parentCardExpandUidList: expandedUidList,
          │       allChildCardExpandUidList: [...之前, ...新增],
          │   })
          │
          └─ 步骤 7：持久化
              saveCanvasData()
              └─ Storage: family-tree-card-list:{rootUid} + family-tree-line-list:{rootUid}

[前端] 响应式更新
  └─ FamilyCanvasBoard 重新渲染
      ├─ 新卡片出现（按性别配色）
      ├─ 连线出现（配偶横线 -> 主干竖线 -> 分支横线 -> 子女竖线）
      └─ currentSelectCard 更新 -> MainMenu 显示"收缩父家庭"按钮
```

### 涉及文件

| 层 | 文件 | 函数 |
| --- | --- | --- |
| 前端 | `useFamilyInteraction.js` | `handleCardPressEnd` |
| 前端 | `useFamilyTreeStore.js` | `openCardMenu` |
| 前端 | `useFamilyMenu.js` | `handleToggleParentFamily` |
| 前端 | `useFamilyCanvas.js` | `expandParentFamily`, `normalizeParentFamilyData`, `resolveExpandedCardLayout` |
| 前端 | `adapters/familyTreeNormalizer.js` | `buildParentFamilyCards`, `buildParentFamilyLine`, `mergeCardList`, `mergeLineList` |
| 前端 | `adapters/familyTreeApi.js` | `requestGetFamilyData` |
| 后端 | `router.py` | `get_family_data` |
| 后端 | `service.py` | `ensure_family_uid_collation_document`, `get_selected_family_layer_id`, `get_family_layer_document`, `normalize_family_layer_members`, `build_family_member_output`, `build_next_relation_chain`, `get_appellation_by_relation_chain` |
| 后端 | `utils/calculate_appellation.py` | `calculate_kinship` |
| 数据库 | `family_uid_collation_layer` | 读取 `parent_layer_ids` |
| 数据库 | `family_layer` | 读取 `parent_uids_list` + `child_uids_list` |

---

## 场景 3：拖拽卡片

### 用户操作
用户长按一张卡片 500ms 后开始拖拽，移动到新位置后松手。

### 数据流转

```
[前端] 用户触摸卡片
  └─ FamilyCanvasBoard.vue
      └─ handleCardPressStart(cardInfo, event)           [useFamilyInteraction.js]
          ├─ cardInfo.root == true -> return（根节点不可拖拽）
          ├─ clearClickTimer()
          └─ clickTimer = setTimeout(() => {
              isDragging = true
              cardInfo.isZoomed = true                    // 视觉放大
              draggingStartX = point.clientX
              ├─ collectAllDescendants(cardInfo.uid, moveUidSet, 'root', true)
              │   └─ 递归收集所有已展开的后代 uid
              │       ├─ parentCardExpandUidList（父家庭展开的）
              │       ├─ childCardExpandUidList（子家庭展开的）
              │       └─ allChildCardExpandUidList（所有后代）
              ├─ draggingCards = cardList.filter(card => moveUidSet.has(card.uid))
              └─ draggingStartXList = draggingCards.map(card => card.x)
          }, 500)

[前端] 用户移动手指
  └─ handleCardPressMove(event)                          [useFamilyInteraction.js]
      ├─ isDragging == false -> return（还没进入拖拽模式）
      └─ dx = (point.clientX - draggingStartX) / scale   // 按缩放反向换算
          draggingCards.forEach((card, index) => {
              card.x = draggingStartXList[index] + dx     // 所有卡片同步偏移
          })

[前端] 用户松手
  └─ handleCardPressEnd(cardInfo)                        [useFamilyInteraction.js]
      ├─ clearClickTimer()
      ├─ isDragging == true（拖拽模式）
      │   └─ saveCanvasData()                             // 持久化新位置
      │       └─ Storage: family-tree-card-list:{rootUid}
      ├─ cardInfo.isZoomed = false
      └─ resetDraggingState()
```

### 关键点

1. **长按 500ms 判定**：500ms 内松手 = 单击（打开菜单），500ms 后仍在触摸 = 长按（拖拽）
2. **连带拖拽**：拖拽一张卡片时，其所有已展开的后代会一起移动
3. **缩放换算**：画布缩放后，手指移动 100px 实际偏移 = 100 / scale

---

## 场景 4：添加临时用户为家庭成员

### 用户操作
用户在族谱页面点击卡片 -> 右侧菜单 -> "修改关系" -> 点击"+" -> 选择"临时用户" -> 填写用户名/性别/生日 -> 确认添加。

### 数据流转

```
[前端] 用户点击"修改关系"
  └─ handleOpenFamilyView()                              [useFamilyMenu.js]
      ├─ resetAddFamilyDraft()                           // 清空添加成员草稿
      ├─ loadFamilySnapshot()                            [useFamilyMember.js]
      │   └─ requestGetAllFamilyData({ select_uid: currentSelectCard.uid })
      │       └─ httpRequest('/get_all_family_data')
      │           │
      │           ▼
      │       [后端] /get_all_family_data                [router.py]
      │           ├─ can_manage_target_user(current_uid, select_uid)  // 权限校验
      │           ├─ ensure_family_uid_collation_document(select_uid)
      │           ├─ parent_family_data = get_family_layer_document(parent_layer_ids[0])
      │           ├─ child_family_data = [get_family_layer_document(id) for id in child_layer_ids]
      │           └─ 返回 { parent_family_data, child_family_data }
      │   ├─ parentFamilyData = response.data.parent_family_data
      │   ├─ childFamilyData = response.data.child_family_data
      │   └─ warmFamilyUsers(...)                        // 预热所有成员的用户资料
      └─ switchMenuType('showFamily')
          └─ FamilyViewMenu 渲染（展示父家庭+子家庭+新子家庭）

[前端] 用户点击"+"
  └─ handleOpenAddMenu({ familyType, relationship, familyId })  [useFamilyMenu.js]
      ├─ setAddFamilyContext({ familyType, relationship, familyId })
      └─ switchMenuType('add')
          └─ AddMemberMenu 渲染
              ├─ 切换按钮："已注册用户" | "临时用户"
              └─ 选择"临时用户" -> handleSwitchAddUserType('tmp')
                  └─ addUserUseTmp = true
                  └─ 如果 relationship == 'man' -> addTmpUserData.gender_index = 1（自动锁定性别）

[前端] 用户填写信息并确认
  └─ handleConfirmTmpUserAdd()                           [useFamilyMember.js]
      ├─ 校验：username 和 birthday 不能为空
      └─ submitAddFamilyMemberAndAutoApprove({
            send_uid: fromUid,
            from_uid: fromUid,
            target_uid: `tmp:${Date.now()}`,              // 临时 uid
            add_user_status: 'tmp',
            family_type: addFamilyContext.familyType,
            from_family_type: addFamilyContext.familyType,
            add_role: relationship,
            relationship: relationship,
            family_id: addFamilyContext.familyId,
            tmp_user_data: {
                username: addTmpUserData.username,
                gender_index: relationship=='man' ? 1 : relationship=='woman' ? 2 : addTmpUserData.gender_index,
                birthday: addTmpUserData.birthday,
            },
        })

[前端] 步骤 1：发送添加申请
  └─ requestSendAddFamilyMember(payload)                 [adapters/familyTreeApi.js]
      └─ httpRequest('/send_add_family_member', payload)
          │
          ▼
      [后端] /send_add_family_member                     [router.py]
          ├─ 校验 token + 体验用户禁止操作
          ├─ can_manage_target_user(current_uid, from_uid)
          ├─ validate_add_family_member_request(from_uid, family_type, ...)
          │   ├─ normalize_tmp_family_user_data(tmp_user_data)
          │   │   -> { username, nickname, birthday, gender, gender_index, avatar:'', avatar_url:'' }
          │   ├─ 校验临时用户名长度 ≤ 8
          │   ├─ 校验性别与角色匹配
          │   ├─ 校验生日有效
          │   ├─ 校验年龄差（伴侣 ≤50 岁，父母比子女 ≥10 岁）
          │   └─ build_family_source_snapshot(from_uid, family_id, family_type)
          │       -> { parent_uids_list, child_uids_list }（当前家庭快照）
          ├─ audit_text_fields_before_save -> 文字审核
          ├─ build_add_family_member_message(current_uid, payload_data)
          │   ├─ build_family_approval_groups_for_add(payload_data)
          │   │   ├─ 父角色管理员审批组（any_one 模式）
          │   │   ├─ 母角色管理员审批组
          │   │   └─ [正式用户] 被邀请人管理员审批组
          │   ├─ biz_key = "add_family_member:{family_id}:{from_uid}:{target_key}"
          │   │   target_key = username_birthday_gender（临时用户）或 add_user_uid（正式用户）
          │   └─ message_document = { message_id, sender_uid, recv_uids, approval_groups, payload, ... }
          ├─ 检查重复：find_one('messages', { biz_key, executed_status: False })
          │   └─ 已存在 -> 返回 400 "已存在待处理的添加家庭成员申请"
          └─ insert_one('messages', message_document)
              └─ 返回 { message_id }

[前端] 步骤 2：自动同意审批
  └─ requestMessageAction({ message_id, action:'approved', comment:'' })
      └─ httpRequest('/message_action', payload)
          │
          ▼
      [后端] /message_action                             [message/router.py]
          ├─ 校验 token + 体验用户禁止操作
          ├─ 查询消息文档
          ├─ 权限校验：current_uid 在 recv_uids 中
          ├─ apply_message_group_decision -> 更新审批组决策
          ├─ 检查所有审批组是否通过
          └─ 全部通过 -> 执行消息动作：
              │
              ▼
          apply_add_family_member_action(message_document, approved=True)  [family/service.py]
              ├─ 1. 检测 add_user_status == 'tmp'
              │   └─ create_tmp_family_user(sender_uid or from_uid, tmp_user_data)
              │       ├─ uid = generate_uid('2')           -> "2001..."（2 开头）
              │       ├─ avatar = tmp_user_data.avatar || DEFAULT_AVATAR
              │       │   -> '/static/navigationbar/profile.png'
              │       ├─ nickname = tmp_user_data.nickname || tmp_user_data.username
              │       ├─ gender = tmp_user_data.gender || tmp_user_data.gender_index
              │       ├─ manage_uids = [manager_uid]
              │       ├─ insert_one('tmp_user_profile', document)  ★ 写入临时用户
              │       └─ init_family_uid_collation_layer(uid)     ★ 初始化族谱索引
              │           -> { parent_layer_ids:[], child_layer_ids:[], privacy_setting:{...} }
              │
              ├─ 2. 确定家庭层
              │   ├─ is_new_family -> 生成新 layer_id，初始化 parent_uids_list 和 child_uids_list
              │   └─ 已有家庭 -> 校验 family_id 属于 from_uid 的对应家庭层
              │
              ├─ 3. 添加成员到家庭层
              │   add_user_to_family_layer(layer_document, add_user_uid, relationship)
              │   ├─ man   -> parent_uids_list[0] = add_user_uid
              │   ├─ woman -> parent_uids_list[1] = add_user_uid
              │   └─ child -> child_uids_list.append(add_user_uid)
              │
              ├─ 4. 持久化家庭层
              │   save_family_layer_document(normalized_layer)  ★ 写入 family_layer
              │
              ├─ 5. 更新双方族谱索引
              │   update_family_uid_layer_membership(add_user_uid, family_id, new_member_role_type, 'add')
              │   └─ new_member_role_type: man/woman -> 'parent'（操作 child_layer_ids）
              │                            child -> 'child'（操作 parent_layer_ids）
              │   ★ 写入 family_uid_collation_layer
              │
              ├─ 6. 如果是新家庭，也更新发起人的族谱索引
              │   update_family_uid_layer_membership(from_uid, family_id, from_user_role_type, 'add')
              │
              └─ 7. 返回 { family_id, add_user_uid, frontend_action }
                  └─ frontend_action = { type:'refresh_family_card', uid:from_uid, direction:from_family_type }

          ├─ 更新消息状态为 approved，executed_status = true
          └─ 返回 { message_id, action, frontend_action }

[前端] 步骤 3：处理审批结果
  ├─ getUserinfo(fromUid, true)                          // 刷新发起人缓存
  ├─ [临时用户不需要刷新，因为 uid 是后端新生成的]
  ├─ emitFamilyTreeRefresh(frontend_action)              // 广播刷新事件
  │   └─ uni.$emit('family-tree-refresh', { uid:fromUid, direction:from_family_type })
  ├─ uni.$emit('sendMessageAddList')                     // 通知消息列表更新
  ├─ uni.showToast({ title: '已自动同意申请' })
  └─ closeCardMenu()

[前端] 步骤 4：画布刷新
  └─ handleFamilyTreeRefreshEvent({ uid, direction })    [relationshipTree.vue]
      └─ refreshCurrentRelationshipView(uid, direction)
          ├─ latestCard = getCardByUid(uid)
          ├─ 如果 direction == 'parent' 且 parentExpandState == true:
          │   closeParentFamily(latestCard)               // 先收缩旧的展开
          ├─ 如果 direction == 'child' 且 childExpandState == true:
          │   closeChildFamily(latestCard)
          ├─ refreshedCard = getCardByUid(uid)
          ├─ 如果 direction == 'parent':
          │   expandParentFamily(refreshedCard)           // 重新展开（从后端获取最新数据）
          │   └─ 新的临时用户会出现在画布上
          └─ 如果 direction == 'child':
              expandChildFamily(refreshedCard)
```

### 数据库写入汇总

| 集合 | 操作 | 内容 |
| --- | --- | --- |
| `messages` | insert | 审批消息（包含 payload.tmp_user_data） |
| `tmp_user_profile` | insert | 临时用户资料（uid, nickname, avatar, birthday, gender, manage_uids） |
| `family_uid_collation_layer` | insert/update | 临时用户的族谱索引（初始化） |
| `family_uid_collation_layer` | update | 发起人的族谱索引（追加 layer_id） |
| `family_layer` | update | 家庭层（添加新成员到 parent_uids_list 或 child_uids_list） |

---

## 场景 5：删除家庭成员

### 用户操作
用户在"修改关系"菜单中点击成员旁的"×" -> 确认删除。

### 数据流转

```
[前端] 用户点击"×"
  └─ handleDeleteFamilyMemberRequest({ familyType, relationship, uid, familyId })  [useFamilyMember.js]
      └─ uni.showModal({ title:'删除家庭成员', content:'是否发送删除该家庭成员的申请？' })
          └─ 确认 -> requestSendDeleteFamilyMember({
                send_uid: fromUid,
                from_uid: fromUid,
                del_user_uid: deleteUid,
                delete_uid: deleteUid,
                family_type: familyType,
                relationship: relationship,
                family_id: familyId,
            })

[后端] /send_delete_family_member                       [router.py]
  ├─ 校验 token + 权限
  ├─ build_family_source_snapshot(from_uid, family_id, family_type) -> 家庭快照
  ├─ get_userinfo_by_uid(delete_uid) -> 被删除用户资料
  ├─ build_delete_family_member_message(current_uid, payload_data)
  │   ├─ build_family_approval_groups_for_delete(payload_data)
  │   │   ├─ 父角色管理员审批组
  │   │   ├─ 母角色管理员审批组
  │   │   └─ 被删除成员管理员审批组
  │   └─ biz_key = "del_family_member:{family_id}:{from_uid}:{delete_uid}"
  ├─ 检查重复
  └─ insert_one('messages', message_document)

[前端] 自动同意审批
  └─ requestMessageAction({ message_id, action:'approved' })
      │
      ▼
  [后端] apply_delete_family_member_action(message_document, approved=True)
      ├─ get_family_layer_document(family_id) -> 获取家庭层
      ├─ remove_user_from_family_layer(layer_document, delete_uid)
      │   ├─ parent_uids_list[0] == delete_uid -> [0] = ''
      │   ├─ parent_uids_list[1] == delete_uid -> [1] = ''
      │   └─ child_uids_list.remove(delete_uid)
      ├─ update_family_uid_layer_membership(delete_uid, family_id, 'parent', 'remove')
      ├─ update_family_uid_layer_membership(delete_uid, family_id, 'child', 'remove')
      ├─ 检查家庭层剩余成员：
      │   remaining = [uid for uid in parent_uids_list + child_uids_list if uid]
      │   ├─ remaining == [from_uid]（只剩发起人）:
      │   │   ├─ delete_one('family_layer', { layer_id: family_id })  ★ 删除家庭层
      │   │   ├─ update_family_uid_layer_membership(from_uid, family_id, 'parent', 'remove')
      │   │   └─ update_family_uid_layer_membership(from_uid, family_id, 'child', 'remove')
      │   └─ 其他:
      │       └─ save_family_layer_document(normalized_layer)  ★ 更新家庭层
      └─ 返回 { family_id, deleted_layer, frontend_action }

[前端] 同场景 4 步骤 3-4（刷新缓存 + 广播刷新事件 + 重新展开）
```

### 数据库写入汇总

| 集合 | 操作 | 内容 |
| --- | --- | --- |
| `messages` | insert | 审批消息（包含 payload.del_user_data） |
| `family_layer` | update 或 delete | 移除成员（或家庭层只剩一人时删除整个家庭层） |
| `family_uid_collation_layer` | update | 被删除成员的族谱索引（移除 layer_id） |
| `family_uid_collation_layer` | update | 发起人的族谱索引（家庭层删除时移除 layer_id） |

---

## 场景 6：修改族谱隐私设置

### 用户操作
用户点击卡片 -> 右侧菜单 -> "族谱隐私设置" -> 修改血缘关系可见级别 / 生涯可见性 / 生涯分享模式。

### 数据流转

```
[前端] 用户点击"族谱隐私设置"
  └─ handleOpenPrivacyMenu()                             [useFamilyMenu.js]
      ├─ loadPrivacySetting()                            [useFamilyPrivacy.js]
      │   └─ requestGetUserFamilyPrivacySetting({ uid: currentSelectCard.uid })
      │       └─ httpRequest('/get_user_family_privacy_setting')
      │           │
      │           ▼
      │       [后端] /get_user_family_privacy_setting    [router.py]
      │           ├─ can_manage_target_user(current_uid, uid)
      │           ├─ ensure_family_uid_collation_document(uid)
      │           ├─ normalize_family_privacy_setting(document.privacy_setting)
      │           │   ├─ show_career = bool(...)
      │           │   ├─ visible_level = max(0, min(int(...), 99))
      │           │   ├─ share_id = str(...)
      │           │   ├─ default_career = bool(...)
      │           │   └─ share_title = ''
      │           │       if show_career and not default_career and share_id:
      │           │           share_doc = find_one('share_career', { share_id })
      │           │           share_title = share_doc.title  ★ 从 share_career 查询
      │           └─ 返回 { uid, privacy_setting }
      │   └─ privacySettingState = { show_career, visible_level, share_id, default_career, share_title }
      └─ switchMenuType('privacy')
          └─ PrivacyMenu 渲染
              ├─ 血缘关系可见范围（picker）
              ├─ 亲属可查看生涯（switch）
              └─ [show_career=true 时] 生涯分享模式（segment control：所有生涯 | 指定分享）

[前端] 用户修改血缘关系可见级别
  └─ handleSubmitVisibleLevel(index)                     [useFamilyPrivacy.js]
      ├─ levelValue = CAN_VIEW_LEVEL_VALUES[index]       // 索引 0-5 -> 值 0,1,2,3,4,99
      └─ requestEditUserFamilyPrivacySetting({
            uid: currentSelectCard.uid,
            privacy_setting: {
                show_career: privacySettingState.show_career,
                visible_level: levelValue,
                share_id: privacySettingState.share_id,
                default_career: privacySettingState.default_career,
            },
        })
          │
          ▼
      [后端] /edit_user_family_privacy_setting            [router.py]
          ├─ 校验 token + 体验用户禁止操作
          ├─ can_manage_target_user(current_uid, uid)
          ├─ normalize_family_privacy_setting(privacy_setting)
          │   └─ 自动查询 share_title（同上）
          └─ update_one('family_uid_collation_layer', { uid }, { privacy_setting: ... })
              ★ 写入 family_uid_collation_layer.privacy_setting

[前端] 用户切换生涯分享模式为"指定分享"
  └─ handleSubmitCareerShareMode('selected')             [useFamilyPrivacy.js]
      └─ openCareerSharePopup()
          ├─ careerSharePopupVisible = true
          └─ loadCareerShareList()
              └─ httpRequest('/get_share_list', { target_uid: currentSelectCard.uid })
                  └─ 返回该用户的所有生涯分享列表
                      └─ CareerSharePopup 渲染（分享列表）

[前端] 用户选择一个分享
  └─ selectCareerShare(shareItem)                        [useFamilyPrivacy.js]
      └─ requestEditUserFamilyPrivacySetting({
            uid: currentSelectCard.uid,
            privacy_setting: {
                show_career: true,
                visible_level: ...,
                share_id: shareItem.share_id,
                default_career: false,                    // 指定分享模式
            },
        })
          └─ [后端同上] normalize + update_one
      └─ privacySettingState.share_title = shareItem.title  // 前端也记录标题
      └─ closeCareerSharePopup()
      └─ PrivacyMenu 显示已选分享标题 + "更换"按钮
```

### 数据库写入汇总

| 集合 | 操作 | 内容 |
| --- | --- | --- |
| `family_uid_collation_layer` | update | `privacy_setting` 字段（show_career, visible_level, share_id, default_career） |
| `share_career` | 读取 | 查询 share_title（normalize 时自动填充） |

**注意**：`share_title` 不由前端传入，而是后端 `normalize_family_privacy_setting` 从 `share_career` 集合查询后自动填充到返回值中。数据库中存储的 `privacy_setting` 不包含 `share_title`（它是运行时计算的）。
