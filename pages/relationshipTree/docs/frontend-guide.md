# 族谱关系树 前端代码逐步详解

本文档对每个文件的每一行关键代码进行逐步解释，确保 AI 能直接理解代码意图。

## 1. constants.js - 常量定义

### 1.1 画布尺寸

```javascript
export const TREE_CANVAS_SIZE = {
  width: 4400,    // 虚拟画布宽度（px），远大于屏幕，提供拖拽空间
  height: 5200,   // 虚拟画布高度（px）
}
```

**设计原因**：画布是一个虚拟的大平面，通过 `offsetX/offsetY/scale` 投射到屏幕视口。4400×5200 足够容纳 5-6 代家族关系树。

### 1.2 卡片尺寸

```javascript
export const TREE_CARD_SIZE = {
  width: 90,           // 卡片宽度（px），竖排文字所以较窄
  height: 160,         // 卡片高度（px）
  horizontalGap: 32,   // 同行卡片间距（px），兄弟姐妹/配偶之间
  levelGap: 180,       // 层级间距（px），父母行与子女行之间的垂直距离
}
```

**使用位置**：
- `familyTreeNormalizer.js` - 计算新卡片的位置
- `useFamilyCanvas.js` - 碰撞检测的卡片边界
- `FamilyCanvasBoard.vue` - 卡片渲染尺寸（通过 `cardWidth`/`cardHeight` props）
- `FamilyCanvasBoard.vue` - 连线计算（通过 `props.cardWidth`/`props.cardHeight`）

### 1.3 样式预设

```javascript
export const CANVAS_STYLE_PRESETS = [
  {
    id: 'classic',          // 唯一标识
    name: '经典暖棕',       // 显示名称
    canvas: {               // 画布背景样式
      backgroundColor: '#efe4d1',
      backgroundImage: '...',  // 多层渐变 + 纹理
      backgroundSize: '...',
      backgroundPosition: '...',
    },
    lineColor: '#a5845d',   // 连线颜色
  },
  // ink / jade / rose ...
]

export const CARD_STYLE_PRESETS = [
  {
    id: 'classic',
    name: '经典蓝粉',
    card: {
      male: { background, border, boxShadow, color, titleColor, avatarBorder },
      female: { ... },
      unknown: { ... },
    },
  },
  // ink / jade / rose ...
]
```

**设计要点**：画布样式和卡片样式**独立**，用户可自由组合（如"水墨青"画布 + "玫瑰金"卡片）。

### 1.4 可见级别

```javascript
export const CAN_VIEW_LEVEL_LABELS = [
  '0 只有直系可见',     // picker 索引 0 -> visible_level=0
  '1 亲兄弟可见',       // picker 索引 1 -> visible_level=1
  '2 叔婶可见',         // picker 索引 2 -> visible_level=2
  '3 堂表兄弟可见',     // picker 索引 3 -> visible_level=3
  '4 子侄可见',         // picker 索引 4 -> visible_level=4
  '99 所有人可见',      // picker 索引 5 -> visible_level=99
]
export const CAN_VIEW_LEVEL_VALUES = [0, 1, 2, 3, 4, 99]
```

picker 的索引（0-5）需要映射到后端的 `visible_level` 值（0,1,2,3,4,99）。注意 99 不是 5，是特殊的"所有人"值。

---

## 2. adapters/familyTreeApi.js - 接口封装

每个函数封装一个后端接口，统一通过 `httpRequest` 发起：

```javascript
export function requestGetFamilyData(payload = {}) {
  return httpRequest('/get_family_data', payload)
}
```

**8 个接口**：

| 函数 | 接口路径 | 用途 |
| --- | --- | --- |
| `requestGetFamilyData` | `/get_family_data` | 获取指定用户的父家庭或子家庭数据 |
| `requestGetAllFamilyData` | `/get_all_family_data` | 获取全部家庭关系（管理权限） |
| `requestGetUserFamilyPrivacySetting` | `/get_user_family_privacy_setting` | 获取隐私设置 |
| `requestEditUserFamilyPrivacySetting` | `/edit_user_family_privacy_setting` | 修改隐私设置 |
| `requestSendAddFamilyMember` | `/send_add_family_member` | 发送添加家庭成员申请 |
| `requestSendDeleteFamilyMember` | `/send_delete_family_member` | 发送删除家庭成员申请 |
| `requestGetTmpUserReplaceInviteInfo` | `/get_tmp_user_replace_invite_info` | 获取临时用户替换邀请信息 |
| `requestMessageAction` | `/message_action` | 消息审批操作（自动同意） |

---

## 3. adapters/familyTreeNormalizer.js - 卡片/连线构建

### 3.1 buildBaseCard(member, overrides)

构建卡片基础结构。每个字段的作用：

```javascript
function buildBaseCard(member = {}, overrides = {}) {
  return {
    uid: String(member.uid || '').trim(),         // 用户 uid，唯一标识
    x: 0,                                          // 画布 x 坐标（px）
    y: 0,                                          // 画布 y 坐标（px）
    isZoomed: false,                               // 是否正在被拖拽（视觉放大）
    allChildCardExpandUidList: [],                 // 所有已展开的后代 uid（递归）
    parentCardExpandUidList: [],                   // 展开父家庭时新增的 uid 列表
    childCardExpandUidList: [],                    // 展开子家庭时新增的 uid 列表
    current_distance: Number(member.current_distance || 0),  // 与根节点的血缘距离
    lastExpandDirection: String(member.of_direction || 'root').trim() || 'root',  // 最后展开方向
    parentExpandState: false,                      // 父家庭是否已展开
    childExpandState: false,                       // 子家庭是否已展开
    ChildFamilyCount: Number(overrides.ChildFamilyCount || 1),  // 子家庭数量
    showChildFamilyIndex: Number(overrides.showChildFamilyIndex || 0),  // 当前展示的子家庭索引
    relationChain: Array.isArray(member.relation_chain) ? member.relation_chain : [],  // 关系链
    appellation: String(member.appellation || '').trim(),  // 称谓（如"父亲"、"舅舅"）
    isPlaceholder: Boolean(member.isPlaceholder),           // 是否是占位符（未填入的父母）
    placeholderRole: String(member.placeholderRole || '').trim(),  // 占位符角色（man/woman）
    ...overrides,  // 覆盖字段（如 x, y, root 等）
  }
}
```

### 3.2 buildRootCard(rootUid, canvasSize)

根节点卡片，居中放置：

```javascript
export function buildRootCard(rootUid, canvasSize) {
  return buildBaseCard(
    { uid: rootUid, appellation: '我', current_distance: 0, relation_chain: [], of_direction: 'root' },
    {
      x: Math.round(canvasSize.width / 2 - TREE_CARD_SIZE.width / 2),   // 水平居中
      y: Math.round(canvasSize.height / 2 - TREE_CARD_SIZE.height / 2), // 垂直居中
      root: true,                // 标记为根节点（不可拖拽）
      lastExpandDirection: 'root',
    }
  )
}
```

### 3.3 buildParentFamilyCards(selectedCard, familyData, childFamilyCount)

展开父家庭时构建新卡片。布局逻辑：

```
        父亲        母亲        <- parentY（上方 levelGap 处）
        
   兄弟1   本人   兄弟2        <- selectedCard.y（同层）
```

```javascript
export function buildParentFamilyCards(selectedCard, familyData = {}, childFamilyCount = 0) {
  const nextCards = []
  const parentY = Number(selectedCard.y || 0) - TREE_CARD_SIZE.levelGap  // 父母行 y 坐标
  const baseCenterX = Number(selectedCard.x || 0) + TREE_CARD_SIZE.width / 2  // 选中卡片中心 x
  
  // 父亲：放在中心左侧
  if (familyData.man?.uid) {
    nextCards.push(buildBaseCard(familyData.man, {
      x: Math.round(baseCenterX - TREE_CARD_SIZE.width - TREE_HORIZONTAL_GAP / 2),
      y: parentY,
      lastExpandDirection: 'child',  // 这个卡片是通过展开子家庭方向发现的
    }))
  }
  
  // 母亲：放在中心右侧
  if (familyData.woman?.uid) {
    nextCards.push(buildBaseCard(familyData.woman, {
      x: Math.round(baseCenterX + TREE_HORIZONTAL_GAP / 2),
      y: parentY,
      lastExpandDirection: 'child',
    }))
  }
  
  // 兄弟姐妹：放在选中卡片的同一行，居中排列
  const childUidList = Array.isArray(familyData.childs) ? familyData.childs : []
  const totalWidth = childUidList.length * TREE_CARD_SIZE.width + Math.max(childUidList.length - 1, 0) * TREE_HORIZONTAL_GAP
  const startX = Math.round(baseCenterX - totalWidth / 2)
  
  childUidList.forEach((childItem, index) => {
    const childUid = String(childItem?.uid || '').trim()
    if (!childUid || childUid === String(selectedCard.uid || '').trim()) {
      return  // 跳过自己（选中卡片已在画布上）
    }
    nextCards.push(buildBaseCard(childItem, {
      x: startX + index * (TREE_CARD_SIZE.width + TREE_HORIZONTAL_GAP),
      y: Number(selectedCard.y || 0),  // 与选中卡片同一行
      lastExpandDirection: 'parent',
    }))
  })
  
  return nextCards
}
```

### 3.4 buildChildFamilyCards(selectedCard, familyData, childFamilyCount)

展开子家庭时构建新卡片。布局逻辑：

```
   本人        配偶              <- selectedCard.y（同层）
   
      子女1   子女2              <- childY（下方 levelGap 处）
```

与父家庭类似，区别：
- 配偶放在同一行（不是上方）
- 子女放在下方（不是同一行）
- 跳过自己（如果是配偶 uid 等于选中卡片 uid）

### 3.5 buildParentFamilyLine / buildChildFamilyLine

构建连线描述对象：

```javascript
{
  from_uid: '选中卡片 uid',           // 谁展开的这条连线
  family_direction: 'parent' | 'child',  // 方向
  parent_left_uid: '父亲/丈夫 uid',   // 左侧父母 uid
  parent_right_uid: '母亲/妻子 uid',  // 右侧父母 uid
  child_uid: ['子女1 uid', '子女2 uid'],  // 子女 uid 列表
}
```

`FamilyCanvasBoard.vue` 的 `lineSegments` 计算属性会根据这个描述对象计算实际线段。

### 3.6 mergeCardList(currentCardList, nextCards)

合并新旧卡片列表，按 uid 去重，新数据覆盖旧数据：

```javascript
export function mergeCardList(currentCardList = [], nextCards = []) {
  // 用 Map 按 uid 去重
  const cardMap = new Map(currentCardList.map(item => [item.uid, item]))
  nextCards.forEach(cardItem => {
    const safeUid = String(cardItem?.uid || '').trim()
    if (safeUid) {
      // 合并：旧数据 + 新数据（新数据覆盖同名字段）
      cardMap.set(safeUid, { ...(cardMap.get(safeUid) || {}), ...cardItem })
    }
  })
  return Array.from(cardMap.values())
}
```

### 3.7 mergeLineList(currentLineList, nextLineItem)

合并连线列表。同一 `from_uid` + `family_direction` 的连线会被替换：

```javascript
export function mergeLineList(currentLineList = [], nextLineItem) {
  const lineList = [...currentLineList]
  if (!nextLineItem?.from_uid) return lineList
  
  const fromUid = nextLineItem.from_uid
  const familyDirection = nextLineItem.family_direction || 'root'
  
  // 移除同一 from_uid + 同一方向的旧连线
  const filteredLineList = lineList.filter(item => 
    item.from_uid !== fromUid || item.family_direction !== familyDirection
  )
  // 添加新连线
  filteredLineList.push(nextLineItem)
  return filteredLineList
}
```

---

## 4. composables/useFamilyTreeStore.js - 状态管理

### 4.1 模块级单例

```javascript
// 这些 ref 声明在模块作用域，全局唯一
const rootUid = ref('')
const cardList = ref([])
// ...

export function useFamilyTreeStore() {
  return { rootUid, cardList, /* ... */ }
}
```

**关键**：`ref` 在 `export function` 外部声明，多次调用 `useFamilyTreeStore()` 返回同一组 ref。

### 4.2 持久化方法

```javascript
function savePageState() {
  uni.setStorageSync(stateStorageKey.value, {
    offsetX: offsetX.value,
    offsetY: offsetY.value,
    scale: scale.value,
    displaySiblings: displaySiblings.value,
    canvasStyleId: canvasStyleId.value,  // 画布样式 id
    cardStyleId: cardStyleId.value,      // 卡片样式 id
  })
}

function restorePageState() {
  const state = uni.getStorageSync(stateStorageKey.value)
  if (!state || typeof state !== 'object') return false
  
  offsetX.value = Number(state.offsetX ?? offsetX.value)
  offsetY.value = Number(state.offsetY ?? offsetY.value)
  scale.value = Number(state.scale || 1)
  displaySiblings.value = Boolean(state.displaySiblings ?? true)
  
  // 恢复样式预设 id（校验有效性）
  const nextCanvasId = String(state.canvasStyleId || '').trim()
  if (nextCanvasId && CANVAS_STYLE_PRESETS.some(item => item.id === nextCanvasId)) {
    canvasStyleId.value = nextCanvasId
  }
  const nextCardId = String(state.cardStyleId || '').trim()
  if (nextCardId && CARD_STYLE_PRESETS.some(item => item.id === nextCardId)) {
    cardStyleId.value = nextCardId
  }
  return true
}
```

### 4.3 样式切换

```javascript
function setCanvasStyle(presetId) {
  const safeId = String(presetId || '').trim()
  if (!safeId || !CANVAS_STYLE_PRESETS.some(item => item.id === safeId)) return
  canvasStyleId.value = safeId
  savePageState()  // 立即持久化
}

function setCardStyle(presetId) {
  const safeId = String(presetId || '').trim()
  if (!safeId || !CARD_STYLE_PRESETS.some(item => item.id === safeId)) return
  cardStyleId.value = safeId
  savePageState()
}
```

### 4.4 菜单操作

```javascript
function openCardMenu(cardInfo = {}) {
  currentSelectCard.value = cardInfo  // 记录选中卡片
  currentMenuType.value = 'menu'      // 默认显示主菜单
  popupVisible.value = true           // 显示菜单
}

function closeCardMenu() {
  popupVisible.value = false
  currentMenuType.value = 'menu'
  addFamilyContext.value = {}  // 清空添加成员上下文
}

function menuBack() {
  if (currentMenuType.value === 'menu') {
    closeCardMenu()  // 主菜单时关闭整个菜单
    return
  }
  currentMenuType.value = 'menu'  // 其他菜单时返回主菜单
}
```

---

## 5. composables/useFamilyCanvas.js - 画布展开/收缩

### 5.1 initRootCard()

```javascript
function initRootCard() {
  if (!rootUid.value) return
  cardList.value = [buildRootCard(rootUid.value, { width: canvasWidth.value, height: canvasHeight.value })]
  lineList.value = []
  saveCanvasData()
}
```

初始化时画布上只有一张根节点卡片，居中放置。

### 5.2 expandParentFamily(cardInfo)

展开父家庭的完整流程：

```javascript
async function expandParentFamily(cardInfo = {}) {
  const safeUid = String(cardInfo?.uid || '').trim()
  if (!safeUid) return
  
  // 1. 调用后端获取家庭数据
  const response = await requestGetFamilyData({
    select_uid: safeUid,
    select_family_type: 'parent',
    current_distance: Number(cardInfo.current_distance || 0),
    relation_chain: Array.isArray(cardInfo.relationChain) ? cardInfo.relationChain : [],
    uid_cache: (cardList.value || []).map(item => String(item?.uid || '').trim()).filter(Boolean),
    // ^ uid_cache：已在画布上的 uid 列表，后端会过滤掉这些用户，避免重复显示
    display_siblings: displaySiblings.value,
    select_child_family_index: Number(cardInfo.showChildFamilyIndex || 0),
  })
  if (response.code !== 200) return
  
  // 2. 规范化家庭数据（补全缺失的父母为占位符）
  const familyData = normalizeParentFamilyData(response.data?.family_data || {})
  const childFamilyCount = Number(response.data?.child_family_count || 0)
  
  // 3. 构建新卡片
  const nextCards = resolveExpandedCardLayout(buildParentFamilyCards(cardInfo, familyData, childFamilyCount))
  // ^ resolveExpandedCardLayout：碰撞避让，调整新卡片的 x 坐标
  
  const expandedUidList = nextCards.map(item => item.uid)
  
  // 4. 合并到画布
  cardList.value = mergeCardList(cardList.value, nextCards)
  lineList.value = mergeLineList(lineList.value, buildParentFamilyLine(cardInfo, familyData))
  
  // 5. 更新选中卡片的状态
  updateCard(safeUid, {
    parentExpandState: true,                                          // 标记父家庭已展开
    parentCardExpandUidList: expandedUidList,                         // 记录新增的 uid
    allChildCardExpandUidList: Array.from(new Set([                   // 累加到所有后代列表
      ...(cardInfo.allChildCardExpandUidList || []),
      ...expandedUidList,
    ])),
    ChildFamilyCount: childFamilyCount || Number(cardInfo.ChildFamilyCount || 1),
  })
  
  // 6. 持久化
  saveCanvasData()
}
```

### 5.3 normalizeParentFamilyData(familyData)

补全缺失的父母为占位符卡片：

```javascript
function normalizeParentFamilyData(familyData = {}) {
  const nextFamilyData = {
    ...familyData,
    childs: Array.isArray(familyData?.childs) ? familyData.childs : [],
  }
  if (!nextFamilyData.man?.uid) {
    nextFamilyData.man = buildMissingParentPlaceholder('man')   // 生成"未填入"的父亲占位符
  }
  if (!nextFamilyData.woman?.uid) {
    nextFamilyData.woman = buildMissingParentPlaceholder('woman')  // 生成"未填入"的母亲占位符
  }
  return nextFamilyData
}
```

### 5.4 buildMissingParentPlaceholder(role)

```javascript
function buildMissingParentPlaceholder(role) {
  const isMan = role === 'man'
  return {
    uid: createPlaceholderUid(),      // 5 开头的临时 uid（如 5170xxx）
    appellation: '',                  // 不显示称谓
    username: '未填入',
    nickname: '未填入',
    gender_index: isMan ? 1 : 2,
    isPlaceholder: true,
    placeholderRole: role,
  }
}
```

### 5.5 resolveExpandedCardLayout(nextCards) - 碰撞避让

```javascript
function resolveExpandedCardLayout(nextCards = []) {
  const safeNextCards = nextCards.filter(item => item && item.uid)
  if (!safeNextCards.length) return []
  
  const rowGap = Math.max(Math.min(TREE_CARD_SIZE.horizontalGap, 12), 6)  // 碰撞检测间距
  const collisionPaddingX = rowGap / 2
  const canvasPadding = 8
  const shiftStep = rowGap
  
  // 已有卡片（排除新卡片）
  const nextUidSet = new Set(safeNextCards.map(item => item.uid))
  const fixedCardList = cardList.value.filter(item => !nextUidSet.has(item.uid))
  const fixedCardBoxList = fixedCardList.map(item => buildCardBox(item, collisionPaddingX, 0))
  
  // 生成候选偏移量：0, +step, -step, +2*step, -2*step, ...
  const candidateShiftList = [0]
  for (let i = 1; i <= 80; i++) {
    candidateShiftList.push(i * shiftStep)
    candidateShiftList.push(-i * shiftStep)
  }
  
  // 遍历候选偏移量，找第一个无碰撞的
  for (const rawShift of candidateShiftList) {
    const shiftX = Math.max(minShift, Math.min(maxShift, rawShift))
    const shiftedCards = buildShiftedCards(shiftX)
    if (!hasCollision(shiftedCards)) {
      return shiftedCards  // 找到无碰撞位置，返回
    }
  }
  
  // 所有候选都有碰撞 -> 选碰撞最少的
  let fallbackShift = 0
  let bestCollisionCount = Infinity
  candidateShiftList.forEach(rawShift => {
    const shiftX = Math.max(minShift, Math.min(maxShift, rawShift))
    const shiftedCards = buildShiftedCards(shiftX)
    const collisionCount = countCollisions(shiftedCards, fixedCardBoxList)
    if (collisionCount < bestCollisionCount) {
      bestCollisionCount = collisionCount
      fallbackShift = shiftX
    }
  })
  return buildShiftedCards(fallbackShift)
}
```

### 5.6 closeParentFamily(cardInfo) / closeChildFamily(cardInfo)

收缩逻辑：
1. `collectRemoveUidSet(seedUidList)` - 递归收集所有要移除的后代 uid
2. 从 `cardList` 中过滤掉这些 uid
3. 从 `lineList` 中过滤掉相关的连线
4. 更新选中卡片的状态（`parentExpandState: false` 等）

### 5.7 switchChildFamily(cardInfo)

```javascript
async function switchChildFamily(cardInfo = {}) {
  const safeCount = Number(cardInfo.ChildFamilyCount || 0)
  if (safeCount <= 1) return  // 只有一个子家庭，无需切换
  
  const nextIndex = (Number(cardInfo.showChildFamilyIndex || 0) + 1) % safeCount
  closeChildFamily(cardInfo)  // 先收缩当前子家庭
  updateCard(cardInfo.uid, {
    showChildFamilyIndex: nextIndex,
    childExpandState: false,
    childCardExpandUidList: [],
  })
  const nextCard = { ...getCardByUid(cardInfo.uid), showChildFamilyIndex: nextIndex }
  await expandChildFamily(nextCard)  // 重新展开下一个子家庭
}
```

---

## 6. composables/useFamilyViewport.js - 视口控制

### 6.1 单指拖拽

```javascript
function onPointerMove(event) {
  // 节流：16ms 内只处理一次（约 60fps）
  const now = Date.now()
  if (now - lastMoveTime.value < 16) return
  lastMoveTime.value = now
  
  const point = getFirstPoint(event)
  
  if (单指 || 鼠标) {
    const deltaX = point.x - lastTouch.value.x
    const deltaY = point.y - lastTouch.value.y
    // 边界约束
    const constrained = checkBoundaries(offsetX.value + deltaX, offsetY.value + deltaY)
    offsetX.value = constrained.offsetX
    offsetY.value = constrained.offsetY
    lastTouch.value = { x: point.x, y: point.y }
  }
  
  if (双指) {
    // 计算两指距离变化
    const nextDistance = Math.sqrt(dx * dx + dy * dy)
    const rawScale = scale.value * (nextDistance / lastTouch.value.distance)
    const nextScale = Math.min(Math.max(rawScale, minScale), maxScale)  // 限制 0.3 ~ 1.35
    // 以双指中心为缩放原点
    const scaleRatio = nextScale / scale.value
    const deltaOffsetX = (centerX - offsetX.value) * (1 - scaleRatio)
    const deltaOffsetY = (centerY - offsetY.value) * (1 - scaleRatio)
    scale.value = nextScale
    const constrained = checkBoundaries(offsetX.value + deltaOffsetX, offsetY.value + deltaOffsetY)
    offsetX.value = constrained.offsetX
    offsetY.value = constrained.offsetY
  }
}
```

### 6.2 checkBoundaries(newOffsetX, newOffsetY)

```javascript
function checkBoundaries(newOffsetX, newOffsetY) {
  const scaledWidth = canvasWidth.value * scale.value
  const scaledHeight = canvasHeight.value * scale.value
  
  // 画布小于视口时居中
  if (scaledWidth <= viewportWidth - 2 * padding) {
    constrainedX = (viewportWidth - scaledWidth) / 2
  } else {
    // 画布大于视口时限制不能拖出边界
    const minX = viewportWidth - scaledWidth - padding
    const maxX = padding
    constrainedX = Math.max(minX, Math.min(constrainedX, maxX))
  }
  // Y 同理
  return { offsetX: constrainedX, offsetY: constrainedY }
}
```

---

## 7. composables/useFamilyInteraction.js - 卡片交互

### 7.1 单击 vs 长按判定

```javascript
function handleCardPressStart(cardInfo = {}, event) {
  if (cardInfo?.root) return  // 根节点不可拖拽
  
  clearClickTimer()
  isDragging.value = false
  
  // 启动 500ms 定时器
  clickTimer.value = setTimeout(() => {
    isDragging.value = true              // 进入拖拽模式
    cardInfo.isZoomed = true             // 视觉放大
    draggingStartX.value = point.clientX
    
    // 收集所有已展开的后代（一起拖动）
    const moveUidSet = new Set()
    collectAllDescendants(cardInfo.uid, moveUidSet, 'root', true)
    draggingCards.value = cardList.value.filter(card => moveUidSet.has(card.uid))
    draggingStartXList.value = draggingCards.value.map(card => card.x)
  }, 500)  // longPressDuration = 500ms
}
```

### 7.2 拖拽移动

```javascript
function handleCardPressMove(event) {
  if (!isDragging.value || !draggingCards.value.length) return
  
  const point = getClickCoordFromEvent(event)
  // 按 scale 反向换算位移（画布缩放后，手指移动 100px 实际偏移 100/scale）
  const dx = (point.clientX - draggingStartX.value) / scale.value
  
  // 所有卡片同步偏移
  draggingCards.value.forEach((card, index) => {
    card.x = draggingStartXList.value[index] + dx
  })
}
```

### 7.3 松开手指

```javascript
function handleCardPressEnd(cardInfo = {}) {
  clearClickTimer()
  
  if (!isDragging.value) {
    openCardMenu(cardInfo)  // 单击 -> 打开菜单
  } else {
    saveCanvasData()        // 拖拽结束 -> 持久化新位置
  }
  
  cardInfo.isZoomed = false
  resetDraggingState()
}
```

---

## 8. composables/useFamilyMember.js - 成员增删

### 8.1 handlePerformSearch() - 搜索用户

```javascript
async function handlePerformSearch() {
  searchResults.value = []
  const keyword = String(searchId.value || '').trim()
  if (!keyword) {
    uni.showToast({ title: '请输入 UID 或手机号', icon: 'none' })
    return
  }
  
  // 1. 先在本地 userCache 中搜索（快）
  const cachedList = searchCachedUsers(keyword, { includeMode: 'all', excludeUids: [currentSelectCard.value?.uid] })
  if (cachedList.length) {
    searchResults.value = cachedList.slice(0, 8)
    return
  }
  
  // 2. 缓存未命中 -> 调用后端查询
  const isPhone = /^1[0-9]{10}$/.test(keyword)
  const selectType = isPhone ? 'phone' : 'uid'
  const userinfo = await getUserinfoBySelect(selectType, keyword, true)  // forceRefresh=true
  
  if (!userinfo?.uid || userinfo.uid === currentSelectCard.value?.uid) {
    uni.showToast({ title: '没有找到可添加的成员', icon: 'none' })
    return
  }
  searchResults.value = [userinfo]
}
```

### 8.2 submitAddFamilyMemberAndAutoApprove(payload) - 核心方法

```javascript
async function submitAddFamilyMemberAndAutoApprove(payload = {}) {
  // 步骤 1：发送添加家庭成员申请（创建审批消息）
  const response = await requestSendAddFamilyMember(payload, { showErrorToast: false })
  if (response.code !== 200) {
    // 特殊处理 400 错误（如年龄差不符）
    if (Number(response.code) === 400 && response.message) {
      uni.showModal({ title: '添加成员失败', content: response.message, showCancel: false })
      return
    }
    uni.showToast({ title: response.message || '发送添加申请失败', icon: 'none' })
    return
  }
  
  const messageId = response.data?.message_id
  if (!messageId) {
    uni.showToast({ title: '添加申请已发送，但缺少消息编号', icon: 'none' })
    return
  }
  
  // 步骤 2：自动同意审批
  const actionResponse = await requestMessageAction({
    message_id: messageId,
    action: 'approved',
    comment: '',
  })
  if (actionResponse.code !== 200) {
    uni.showToast({ title: actionResponse.message || '自动同意添加申请失败', icon: 'none' })
    return
  }
  
  // 步骤 3：刷新相关用户缓存
  const fromUid = payload.from_uid
  const targetUid = payload.add_user_uid || payload.target_uid
  if (fromUid) await getUserinfo(fromUid, true)  // forceRefresh=true
  if (targetUid && !targetUid.startsWith('tmp:')) await getUserinfo(targetUid, true)
  // ^ 临时用户（tmp: 开头）的 uid 在审批后才由后端生成，此处不需要刷新
  
  // 步骤 4：广播刷新事件，通知画布重新展开
  emitFamilyTreeRefresh(actionResponse.data?.frontend_action || {})
  
  // 步骤 5：通知消息列表更新
  uni.$emit('sendMessageAddList')
  
  uni.showToast({ title: '已自动同意申请', icon: 'success' })
  closeCardMenu()
}
```

### 8.3 handleConfirmTmpUserAdd() - 确认添加临时用户

```javascript
function handleConfirmTmpUserAdd() {
  // 校验表单
  if (!addTmpUserData.value.username || !addTmpUserData.value.birthday) {
    uni.showToast({ title: '请完善临时成员信息', icon: 'none' })
    return
  }
  
  const fromUid = String(currentSelectCard.value?.uid || '').trim()
  const relationship = String(addFamilyContext.value?.relationship || '').trim()
  
  submitAddFamilyMemberAndAutoApprove({
    send_uid: fromUid,
    from_uid: fromUid,
    target_uid: `tmp:${Date.now()}`,   // 临时 uid，后端审批后会生成真实 uid
    add_user_status: 'tmp',             // 标记为临时用户
    family_type: addFamilyContext.value?.familyType,
    from_family_type: addFamilyContext.value?.familyType,
    add_role: relationship,
    relationship: relationship,
    family_id: addFamilyContext.value?.familyId,
    tmp_user_data: {
      username: addTmpUserData.value.username,
      gender_index: relationship === 'man' ? 1 : relationship === 'woman' ? 2 : addTmpUserData.value.gender_index,
      // ^ 如果添加的是父/母角色，性别自动锁定
      birthday: addTmpUserData.value.birthday,
    },
  })
}
```

---

## 9. composables/useFamilyPrivacy.js - 隐私设置

### 9.1 loadPrivacySetting()

```javascript
async function loadPrivacySetting() {
  const safeUid = String(currentSelectCard.value?.uid || '').trim()
  if (!safeUid) return false
  
  privacySettingLoading.value = true
  const response = await requestGetUserFamilyPrivacySetting({ uid: safeUid })
  privacySettingLoading.value = false
  
  if (response.code !== 200) {
    uni.showToast({ title: response.message || '加载隐私设置失败', icon: 'none' })
    return false
  }
  
  const nextSetting = response.data?.privacy_setting || {}
  privacySettingState.value = {
    show_career: Boolean(nextSetting.show_career ?? true),
    visible_level: Number(nextSetting.visible_level ?? 99),
    share_id: String(nextSetting.share_id || '').trim(),
    default_career: Boolean(nextSetting.default_career ?? (nextSetting.share_id ? false : true)),
    share_title: String(nextSetting.share_title || '').trim(),
  }
  return true
}
```

### 9.2 handleViewCareer() - 查看此人生涯

根据隐私设置跳转到不同页面：

```javascript
function handleViewCareer() {
  const safeUid = String(currentSelectCard.value?.uid || '').trim()
  if (!safeUid) return
  
  // 1. 管理员 -> 直接跳转生涯详情
  if (currentCardUserinfo.value?.manage) {
    uni.navigateTo({ url: `/pages/career/careerDetail?uid=${safeUid}&type=user` })
    return
  }
  
  const privacySetting = currentCareerPrivacySetting.value
  
  // 2. 未开放生涯 -> 提示无权限
  if (!privacySetting.show_career) {
    uni.showToast({ title: '该成员未开放生涯查看权限', icon: 'none' })
    return
  }
  
  // 3. 默认全部生涯 -> 跳转生涯详情
  if (privacySetting.default_career ?? true) {
    uni.navigateTo({ url: `/pages/career/careerDetail?uid=${safeUid}&type=user` })
    return
  }
  
  // 4. 指定分享 -> 跳转分享查看页
  const shareId = privacySetting.share_id
  if (!shareId) {
    uni.showToast({ title: '该成员未设置可查看的生涯分享', icon: 'none' })
    return
  }
  uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
}
```

---

## 10. composables/useFamilyRefreshBridge.js - 跨页面通信

```javascript
// 广播刷新事件
export function emitFamilyTreeRefresh(frontendAction = {}) {
  const normalizedAction = normalizeFamilyTreeRefreshAction(frontendAction)
  if (!normalizedAction) return false
  uni.$emit(FAMILY_TREE_REFRESH_EVENT, normalizedAction)
  return true
}

// 规范化：只接受 { uid, direction: 'parent'|'child' } 格式
export function normalizeFamilyTreeRefreshAction(frontendAction = {}) {
  const uid = String(frontendAction.uid || '').trim()
  const direction = String(frontendAction.direction || '').trim()
  if (!uid || !['parent', 'child'].includes(direction)) return null
  return { uid, direction }
}

// 绑定/解绑
export function bindFamilyTreeRefresh(handler) {
  uni.$off(FAMILY_TREE_REFRESH_EVENT, handler)  // 先解绑避免重复
  uni.$on(FAMILY_TREE_REFRESH_EVENT, handler)
}
export function unbindFamilyTreeRefresh(handler) {
  uni.$off(FAMILY_TREE_REFRESH_EVENT, handler)
}
```

**使用场景**：添加/删除家庭成员审批通过后，后端返回 `frontend_action: { type: 'refresh_family_card', uid, direction }`，前端通过 `emitFamilyTreeRefresh` 广播，族谱页面收到后重新展开对应方向的卡片。

---

## 11. relationshipTree.vue - 主页面

### 11.1 组件编排

主页面只做三件事：
1. 组合 store 和各 composable
2. 绑定生命周期
3. 组件编排（props/事件绑定）

```html
<template>
  <view class="tree-page">
    <FamilyCanvasBoard ... />           <!-- 画布 -->
    <FamilyCanvasControls ... />        <!-- 缩放按钮 -->
    <view class="style-switch-btn" />   <!-- 样式切换按钮 -->
    <FamilyRightMenu ... />             <!-- 右侧菜单 -->
    <CareerSharePopup ... />            <!-- 生涯分享弹窗 -->
    <ReplaceInvitePopup ... />          <!-- 替换邀请弹窗 -->
    <StyleSwitcher ... />               <!-- 样式切换弹窗 -->
    <experience-login-banner />         <!-- 体验用户横幅 -->
  </view>
</template>
```

### 11.2 生命周期

```javascript
onLoad(async options => {
  bindFamilyTreeRefresh(handleFamilyTreeRefreshEvent)  // 绑定刷新事件
  await initializeRelationshipTreePage(options || {})
})

onShow(async () => {
  // 检测 uid 是否变化（从登录页回来后可能变化）
  const previousMyUid = currentMyUid.value
  syncCurrentMyUid()
  if (currentMyUid.value !== previousMyUid) {
    await initializeRelationshipTreePage(loadOptions.value)  // 重新初始化
    return
  }
  if (!rootUid.value) applyRouteParams({})
  await getUserinfo(rootUid.value)  // 刷新用户资料
})

onUnload(() => {
  unbindFamilyTreeRefresh(handleFamilyTreeRefreshEvent)  // 解绑刷新事件
})
```

### 11.3 initPageData()

```javascript
async function initPageData() {
  if (!rootUid.value) return
  syncWindowSize()                        // 获取屏幕尺寸
  await getUserinfo(rootUid.value)        // 预加载根用户资料
  const hasPageState = restorePageState() // 恢复视口状态
  if (!restoreCanvasData()) {             // 恢复画布数据
    initRootCard()                        // 没有缓存 -> 初始化根节点
  }
  if (!hasPageState) {
    restoreCenter()                       // 没有视口状态 -> 居中
  }
  savePageState()
}
```

### 11.4 handleFamilyTreeRefreshEvent(eventData)

```javascript
async function handleFamilyTreeRefreshEvent(eventData = {}) {
  const normalizedAction = normalizeFamilyTreeRefreshAction(eventData)
  if (!normalizedAction) return
  await refreshCurrentRelationshipView(normalizedAction.uid, normalizedAction.direction)
}

async function refreshCurrentRelationshipView(selectUid, direction) {
  // 1. 获取最新卡片状态
  const latestCard = getCardByUid(selectUid)
  
  // 2. 如果对应方向已展开，先收缩
  if (direction === 'parent' && latestCard?.parentExpandState) {
    closeParentFamily(latestCard)
  }
  if (direction === 'child' && latestCard?.childExpandState) {
    closeChildFamily(latestCard)
  }
  
  // 3. 重新展开
  const refreshedCard = getCardByUid(selectUid)
  if (direction === 'parent') await expandParentFamily(refreshedCard)
  if (direction === 'child') await expandChildFamily(refreshedCard)
  
  // 4. 更新选中卡片
  const finalCard = getCardByUid(selectUid)
  if (finalCard?.uid) currentSelectCard.value = { ...finalCard }
  
  // 5. 如果当前在"修改关系"菜单，刷新家庭快照
  if (currentMenuType.value === 'showFamily') {
    await loadFamilySnapshot()
  }
}
```

### 11.5 ensureUserinfoLoaded(uid)

画布上卡片的用户资料获取逻辑：

```javascript
function ensureUserinfoLoaded(uid) {
  const safeUid = String(uid || '').trim()
  if (!safeUid) return {}
  
  // 1. 占位符 uid（5 开头）-> 返回占位符用户信息
  if (isGeneratedPlaceholderUid(safeUid)) {
    const placeholderCard = cardList.value.find(item => item.uid === safeUid)
    const isMan = placeholderCard?.placeholderRole === 'man'
    return {
      uid: safeUid,
      username: placeholderCard?.username || (isMan ? '未填入' : '未填入'),
      nickname: placeholderCard?.nickname || (isMan ? '未填入' : '未填入'),
      gender_index: isMan ? 1 : 2,
      avatar_url: '/static/navigationbar/profile.png',
      manage: false,
    }
  }
  
  // 2. 已缓存 -> 返回缓存数据
  const cachedUser = getCachedUser(safeUid) || {}
  if (cachedUser.uid || userinfoLoadingUidSet.has(safeUid)) {
    return cachedUser
  }
  
  // 3. 未缓存 -> 异步加载（不阻塞渲染）
  userinfoLoadingUidSet.add(safeUid)
  getUserinfo(safeUid).finally(() => {
    userinfoLoadingUidSet.delete(safeUid)
  })
  return cachedUser  // 返回空对象，加载完成后响应式更新
}
```

---

## 12. FamilyCanvasBoard.vue - 画布渲染

### 12.1 卡片渲染

```html
<view
  v-for="cardInfo in cardList"
  :key="cardInfo.uid"
  class="card board-card"
  :class="[
    `card-gender-${resolveGenderIndex(cardInfo.uid)}`,  // 按性别着色
    draggingCards.includes(cardInfo) || cardInfo.isZoomed ? 'zoomed' : '',  // 拖拽放大
    cardInfo.uid === activeUid ? 'active' : '',  // 选中高亮
  ]"
  :style="{
    left: `${cardInfo.x}px`,       // 画布坐标 x
    top: `${cardInfo.y}px`,        // 画布坐标 y
    width: `${cardWidth}px`,       // 卡片宽度
    height: `${cardHeight}px`,     // 卡片高度
    ...getCardBoxStyle(cardInfo),  // 性别对应的背景/边框/阴影
  }"
>
  <view class="card-body" @touchstart="onCardPressStart(cardInfo, $event)" ...>
    <view class="card-avatar">
      <image :src="resolveAvatarUrl(cardInfo.uid)" mode="aspectFill" />
    </view>
    <view class="card-username">{{ resolveUsername(cardInfo.uid) }}</view>
    <view class="card-relationship">{{ cardInfo.appellation || cardInfo.relationship || '' }}</view>
    <view class="card-title"><text v-if="resolveManage(cardInfo.uid)">可管理</text></view>
  </view>
</view>
```

### 12.2 连线渲染（lineSegments 计算属性）

```javascript
const lineSegments = computed(() => {
  const segments = []
  lineList.forEach((lineItem, connectionIndex) => {
    // 1. 找到父母卡片（按 x 坐标排序，左小右大）
    const parentCards = [lineItem.parent_left_uid, lineItem.parent_right_uid]
      .filter(Boolean)
      .map(uid => cardList.find(item => item.uid === uid))
      .filter(Boolean)
      .sort((a, b) => a.x - b.x)
    
    // 2. 配偶横线（左父母右边缘 -> 右父母左边缘）
    if (parentCards.length >= 2) {
      segments.push(buildSegment(
        leftParent.x + cardWidth, leftParent.y + cardHeight / 2,
        rightParent.x, rightParent.y + cardHeight / 2,
        `partner-${connectionIndex}`
      ))
    }
    
    // 3. 找到子女卡片
    const childCoords = lineItem.child_uid.map(uid => {
      const childBox = cardList.find(item => item.uid === uid)
      return childBox ? { centerX: childBox.x + cardWidth / 2, topY: childBox.y } : null
    }).filter(Boolean)
    
    if (!childCoords.length) return
    
    // 4. 中点（配偶横线的中点，或唯一子女的中心）
    const midPointX = parentCards.length >= 2
      ? (parentCards[0].x + cardWidth + parentCards[last].x) / 2
      : childCoords[0].centerX
    const midPointY = parentCards.length
      ? parentCards[0].y + cardHeight / 2
      : childCoords[0].topY - 80
    
    // 5. 弯折点（子女行上方 10px）
    const transitionPointY = Math.min(...childCoords.map(c => c.topY)) - 10
    
    // 6. 主干竖线（中点 -> 弯折点）
    segments.push(buildSegment(midPointX, midPointY, midPointX, transitionPointY, `trunk-${i}`))
    
    // 7. 每个子女的分支（横线 + 竖线）
    childCoords.forEach((child, childIndex) => {
      segments.push(buildSegment(midPointX, transitionPointY, child.centerX, transitionPointY, `branch-${i}-${ci}`))  // 横线
      segments.push(buildSegment(child.centerX, transitionPointY, child.centerX, child.topY, `child-${i}-${ci}`))    // 竖线
    })
  })
  return segments
})
```

### 12.3 buildSegment(x1, y1, x2, y2, id)

用 view 旋转模拟线段：

```javascript
function buildSegment(x1, y1, x2, y2, id) {
  const dx = x2 - x1
  const dy = y2 - y1
  const length = Math.sqrt(dx * dx + dy * dy)
  if (!length) return null
  const angle = Math.atan2(dy, dx) * 180 / Math.PI  // 旋转角度
  return {
    id,
    style: {
      position: 'absolute',
      left: `${x1}px`,
      top: `${y1 - lineThickness / 2}px`,
      width: `${length}px`,           // 线段长度
      height: `${lineThickness}px`,   // 线段粗细（3px）
      backgroundColor: lineColor,
      transformOrigin: '0 50%',       // 旋转原点在左端
      transform: `rotate(${angle}deg)`,
      borderRadius: `${lineThickness}px`,
    },
  }
}
```

---

## 13. FamilyRightMenu.vue - 菜单容器

```html
<template>
  <view v-if="visible" class="tree-right-menu-mask" @click="$emit('close')">
    <view class="tree-right-menu-popup" @click.stop>
      <MenuHeader :uid="cardInfo.uid" :userinfo="userinfo" :show-back="menuType !== 'menu'" @back="$emit('back')" />
      
      <MainMenu v-if="menuType === 'menu'" ... />
      <FamilyViewMenu v-else-if="menuType === 'showFamily'" ... />
      <PrivacyMenu v-else-if="menuType === 'privacy'" ... />
      <AddMemberMenu v-else-if="menuType === 'add'" ... />
    </view>
  </view>
</template>
```

**设计要点**：容器只做调度（根据 menuType 切换子组件），所有业务逻辑在主页面处理，通过 emit 透传事件。

---

## 14. StyleSwitcher.vue - 样式切换弹窗

```html
<template>
  <view v-if="visible" class="style-switcher-overlay" @click="close">
    <view class="style-switcher-dialog" @click.stop>
      <!-- 顶部 tab 切换 -->
      <view class="style-switcher-tabs">
        <view :class="{ active: tab === 'canvas' }" @click="tab = 'canvas'">画布</view>
        <view :class="{ active: tab === 'card' }" @click="tab = 'card'">卡片</view>
      </view>
      
      <!-- 画布预设列表 -->
      <view v-if="tab === 'canvas'">
        <view v-for="preset in canvasPresets" :class="{ active: preset.id === canvasId }" @click="$emit('select-canvas', preset.id)">
          <view class="preset-canvas-preview" :style="buildCanvasStyle(preset.canvas)">
            <view class="preset-line" :style="{ background: preset.lineColor }" />
          </view>
          <text>{{ preset.name }}</text>
          <view v-if="preset.id === canvasId" class="preset-active-tag">已选</view>
        </view>
      </view>
      
      <!-- 卡片预设列表 -->
      <view v-if="tab === 'card'">
        <view v-for="preset in cardPresets" :class="{ active: preset.id === cardId }" @click="$emit('select-card', preset.id)">
          <view class="preset-card-preview-row">
            <view :style="buildCardStyle(preset.card.male)" />
            <view :style="buildCardStyle(preset.card.female)" />
            <view :style="buildCardStyle(preset.card.unknown)" />
          </view>
          <text>{{ preset.name }}</text>
          <view v-if="preset.id === cardId" class="preset-active-tag">已选</view>
        </view>
      </view>
    </view>
  </view>
</template>
```

**动画**：overlay 用 `@keyframes fadeIn`，dialog 用 `@keyframes slideUpIn`（从底部滑入）。
