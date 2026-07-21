# 族谱关系树 架构总览

## 1. 设计理念

族谱关系树是一个**可拖拽缩放的画布**，以当前用户为根节点，向上展开父家庭（父母+兄弟姐妹），向下展开子家庭（配偶+子女），逐层探索整个家族。

**核心设计决策**：

1. **不使用 Canvas/SVG**：卡片用 view 元素绝对定位，连线用 view 旋转模拟线段。原因是 uni-app 跨端兼容性好，性能足够。
2. **状态管理不用 Pinia**：项目无 package.json，采用**模块级单例**的 composable（`useFamilyTreeStore`）实现全局状态共享。
3. **按需加载**：画布初始只有根节点，用户点击"展开父家庭"才请求后端获取数据，避免一次性加载整个族谱。
4. **状态持久化**：卡片位置、视口偏移、缩放比例、样式预设按 uid 分作用域存到 Storage，下次打开恢复。

## 2. 目录结构

```text
pages/relationshipTree/
├── relationshipTree.vue                # 主页面（约 460 行）
├── constants.js                        # 常量（画布尺寸、卡片尺寸、样式预设、可见级别）
├── adapters/
│   ├── familyTreeApi.js                # 8 个后端接口封装
│   └── familyTreeNormalizer.js         # 卡片/连线构建器（位置计算）
├── composables/
│   ├── useFamilyTreeStore.js           # 统一状态管理（模块级单例）
│   ├── useFamilyCanvas.js              # 画布展开/收缩/碰撞避让
│   ├── useFamilyInteraction.js         # 卡片单击/长按拖拽
│   ├── useFamilyViewport.js            # 视口拖拽/缩放/边界
│   ├── useFamilyMenu.js                # 菜单状态机
│   ├── useFamilyMember.js              # 成员增删+审批自动同意
│   ├── useFamilyPrivacy.js             # 隐私设置+生涯分享
│   └── useFamilyRefreshBridge.js       # 跨页面通信
├── components/
│   ├── FamilyCanvasBoard.vue           # 画布（卡片+连线渲染）
│   ├── FamilyCanvasControls.vue        # 缩放/居中控制按钮
│   ├── FamilyRightMenu.vue             # 右侧菜单容器（调度子菜单）
│   ├── StyleSwitcher.vue               # 画布/卡片样式切换弹窗
│   ├── CareerSharePopup.vue            # 生涯分享选择弹窗
│   ├── ReplaceInvitePopup.vue          # 替换邀请弹窗
│   └── menus/
│       ├── MenuHeader.vue              # 顶部用户信息+返回（共用）
│       ├── MainMenu.vue                # 主菜单（展开/收缩/查看）
│       ├── FamilyViewMenu.vue          # 修改关系（父家庭+子家庭编辑）
│       ├── AddMemberMenu.vue           # 添加成员（正式/临时）
│       └── PrivacyMenu.vue             # 隐私设置
└── docs/                               # 本目录
```

## 3. 状态管理设计

### 3.1 模块级单例

```javascript
// composables/useFamilyTreeStore.js
const rootUid = ref('')        // 模块级变量，全局唯一
const cardList = ref([])
// ...其他状态

export function useFamilyTreeStore() {
  return { rootUid, cardList, /* ... */ }
}
```

**关键点**：`ref` 声明在 `export function` 外部（模块作用域），多次调用 `useFamilyTreeStore()` 返回同一组 ref。这是 Vue 3 composition API 的单例模式。

### 3.2 状态分组

| 分组 | 状态 | 说明 |
| --- | --- | --- |
| 用户态 | `rootUid`, `currentMyUid`, `experienceUid` | 根用户、当前登录用户、体验用户 |
| 画布态 | `cardList`, `lineList`, `canvasWidth/Height`, `offsetX/Y`, `scale` | 画布数据、尺寸、视口偏移和缩放 |
| 视口态 | `windowWidth`, `windowHeight` | 屏幕窗口尺寸 |
| 菜单态 | `currentSelectCard`, `popupVisible`, `currentMenuType`, `displaySiblings` | 选中卡片、菜单可见性、菜单类型、是否显示兄弟姐妹 |
| 添加家庭 | `addFamilyContext`, `addUserUseTmp`, `searchId`, `searchResults`, `addTmpUserData` | 添加成员上下文、用户类型、搜索状态、临时用户表单 |
| 家庭快照 | `familySnapshotLoading`, `parentFamilyData`, `childFamilyData` | 修改关系菜单的家庭数据 |
| 隐私设置 | `privacySettingLoading`, `privacySettingState`, `careerShareList`, `careerSharePopupVisible` | 隐私设置状态、生涯分享列表 |
| 替换邀请 | `replaceInviteData`, `replaceInvitePopupVisible` | 邀请码和二维码 |
| 样式预设 | `canvasStyleId`, `cardStyleId` | 画布样式、卡片样式（独立选择） |

### 3.3 计算属性

| 计算属性 | 说明 |
| --- | --- |
| `currentCanvasPreset` | 当前画布样式预设对象（从 `CANVAS_STYLE_PRESETS` 中按 id 查找） |
| `currentCardPreset` | 当前卡片样式预设对象（从 `CARD_STYLE_PRESETS` 中按 id 查找） |
| `canvasContainerStyle` | 画布容器样式（背景色、渐变、纹理） |
| `canvasLineColor` | 连线颜色 |
| `cardStyleConfig` | 三种性别（男/女/未知）的卡片样式配置 |
| `currentCardUserinfo` | 当前选中卡片对应的用户资料（从 `userCache` 获取） |
| `currentCareerPrivacySetting` | 当前选中卡片的隐私设置（优先用户资料，回退卡片数据） |
| `showViewCareerButton` | 是否显示"查看此人生涯"按钮 |
| `selectedCareerVisible` | 隐私设置中"亲属可查看生涯"开关值 |
| `careerShareMode` | 生涯分享模式（`'all'` 或 `'selected'`） |
| `selectedCanViewLevel` | 血缘关系可见级别的 picker 索引（0-5） |
| `selectedCareerShareTitle` | 已选生涯分享的标题 |
| `showExperienceLoginBanner` | 是否显示体验用户登录横幅 |

### 3.4 持久化

画布数据按 `rootUid` 分作用域存储到 Storage，不同用户互不干扰：

```
family-tree-state:{uid}     -> { offsetX, offsetY, scale, displaySiblings, canvasStyleId, cardStyleId }
family-tree-card-list:{uid} -> [卡片数组]
family-tree-line-list:{uid} -> [连线数组]
```

- `saveCanvasData()`：保存 cardList + lineList
- `restoreCanvasData()`：恢复 cardList + lineList，返回是否成功
- `savePageState()`：保存视口状态 + 显示兄弟姐妹 + 样式预设 id
- `restorePageState()`：恢复视口状态 + 样式预设 id，返回是否成功

## 4. 组件职责矩阵

### 4.1 FamilyCanvasBoard.vue
画布渲染组件，纯展示型，无业务逻辑：
- 渲染 4400×5200 的大画布（通过 transform translate + scale 投射到屏幕视口）
- 渲染所有卡片（按性别配色，竖排文字）
- 计算并渲染家庭关系连线（父母横线 -> 中点下垂 -> 横向分支 -> 垂直到子女）
- 绑定触摸/鼠标事件（拖拽、缩放、卡片交互）

### 4.2 FamilyCanvasControls.vue
缩放控制组件（3 个按钮）：
- `+` 放大（`handleMagnifierTap('big')`）
- `0` 居中（`handlerestoreCenter()`）
- `-` 缩小（`handleMagnifierTap('small')`）

### 4.3 FamilyRightMenu.vue
右侧菜单容器，仅做调度（约 140 行）：
- 渲染蒙层和弹窗容器
- 渲染 `MenuHeader`（用户信息+返回）
- 根据 `currentMenuType` 切换 4 个子菜单组件
- 透传所有事件到主页面

### 4.4 子菜单组件

| 组件 | menuType | 职责 |
| --- | --- | --- |
| `MainMenu.vue` | `menu` | 展开/收缩家庭、查看用户/生涯、管理入口 |
| `FamilyViewMenu.vue` | `showFamily` | 展示父家庭+子家庭+新子家庭，支持添加/删除成员 |
| `AddMemberMenu.vue` | `add` | 搜索正式用户或填写临时用户信息 |
| `PrivacyMenu.vue` | `privacy` | 血缘关系可见级别、生涯可见性+分享模式 |

### 4.5 弹窗组件

| 组件 | 触发条件 | 职责 |
| --- | --- | --- |
| `StyleSwitcher.vue` | 点击画布样式切换按钮 | 切换画布背景样式 + 卡片配色样式（独立选择） |
| `CareerSharePopup.vue` | 隐私设置中选择"指定分享" | 列出用户的生涯分享，选择后写入 privacy_setting |
| `ReplaceInvitePopup.vue` | 点击"邀请新用户替换本用户" | 展示邀请码和二维码 |

## 5. Composable 职责矩阵

### 5.1 useFamilyCanvas
画布展开/收缩逻辑，是整个模块最复杂的 composable：
- `initRootCard()` - 初始化根节点卡片（居中放置）
- `expandParentFamily(card)` - 展开父家庭（上方加父母，同层加兄弟姐妹）
- `closeParentFamily(card)` - 收缩父家庭（递归移除所有后代）
- `expandChildFamily(card)` - 展开子家庭（下方加子女，同层加配偶）
- `closeChildFamily(card)` - 收缩子家庭
- `switchChildFamily(card)` - 切换子家庭（多个子家庭时）
- `resolveExpandedCardLayout(cards)` - **卡片碰撞避让算法**（核心）

### 5.2 useFamilyViewport
视口控制：
- `onPointerStart/Move/End` - 单指拖拽平移、双指捏合缩放
- `handleMagnifierTap(type)` - 缩放按钮（放大/缩小）
- `handlerestoreCenter()` - 居中按钮
- `checkBoundaries(x, y)` - 边界约束（画布不能拖出视口）

### 5.3 useFamilyInteraction
卡片交互：
- 单击卡片 -> `openCardMenu(card)`（打开右侧菜单）
- 长按卡片（500ms）-> 进入拖拽模式
- 拖拽时按 `scale` 反向换算位移，连带所有已展开后代

### 5.4 useFamilyMember
成员增删业务（详见 [scenarios.md](./scenarios.md) 的场景 4-5）：
- `handlePerformSearch()` - 搜索用户（缓存优先）
- `handleConfirmFormalUserAdd(uid)` - 确认添加正式用户
- `handleConfirmTmpUserAdd()` - 确认添加临时用户
- `handleDeleteFamilyMemberRequest(ctx)` - 删除家庭成员（弹窗确认）
- `submitAddFamilyMemberAndAutoApprove(payload)` - 提交申请并自动同意审批
- `loadFamilySnapshot()` - 加载家庭快照（修改关系菜单用）
- `handleInviteReplaceUser()` - 邀请替换临时用户

### 5.5 useFamilyPrivacy
隐私设置业务（详见 [scenarios.md](./scenarios.md) 的场景 6）：
- `loadPrivacySetting()` - 加载隐私设置
- `handleSubmitCareerVisible(value)` - 修改生涯可见性
- `handleSubmitVisibleLevel(index)` - 修改血缘关系可见级别
- `handleSubmitCareerShareMode(mode)` - 切换生涯分享模式
- `selectCareerShare(item)` - 选择指定生涯分享
- `handleViewCareer()` - 查看此人生涯（根据隐私设置跳转不同页面）

### 5.6 useFamilyRefreshBridge
跨页面通信：
- `emitFamilyTreeRefresh(frontendAction)` - 广播刷新事件
- `bindFamilyTreeRefresh(handler)` - 绑定监听
- `unbindFamilyTreeRefresh(handler)` - 解绑监听

## 6. 数据流总览

### 6.1 画布展开流程

```
用户点击卡片 -> openCardMenu(card)
  ↓
用户点击"展开父家庭" -> handleToggleParentFamily()
  ↓
expandParentFamily(card)
  ├─ 调用 /get_family_data 获取家庭数据
  ├─ buildParentFamilyCards() 构建新卡片
  ├─ resolveExpandedCardLayout() 碰撞避让
  ├─ mergeCardList() 合并到 cardList
  ├─ mergeLineList() 合并到 lineList
  └─ updateCard() 更新当前卡片的展开状态
  ↓
saveCanvasData() 持久化到 Storage
  ↓
FamilyCanvasBoard 响应式更新渲染
```

### 6.2 成员添加流程

```
用户在 FamilyViewMenu 点击"+" -> handleOpenAddMenu(ctx)
  ↓
switchMenuType('add') -> 显示 AddMemberMenu
  ↓
用户搜索/填写信息 -> handleConfirmFormalUserAdd / handleConfirmTmpUserAdd
  ↓
submitAddFamilyMemberAndAutoApprove(payload)
  ├─ 调用 /send_add_family_member 创建消息
  ├─ 调用 /message_action 自动同意审批
  ├─ 后端 apply_add_family_member_action 写入 family_layer
  ├─ getUserinfo() 刷新用户缓存
  ├─ emitFamilyTreeRefresh() 广播刷新事件
  └─ uni.$emit('sendMessageAddList') 通知消息列表
  ↓
handleFamilyTreeRefreshEvent 接收事件
  ↓
refreshCurrentRelationshipView(uid, direction)
  ├─ closeParentFamily/closeChildFamily 收缩旧展开
  └─ expandParentFamily/expandChildFamily 重新展开
```

### 6.3 隐私设置流程

```
用户点击"族谱隐私设置" -> handleOpenPrivacyMenu()
  ↓
loadPrivacySetting() -> switchMenuType('privacy')
  ↓
用户修改设置 -> handleSubmitCareerVisible / handleSubmitVisibleLevel / handleSubmitCareerShareMode
  ↓
调用 /edit_user_family_privacy_setting
  ↓
更新 privacySettingState
  ↓
watch 监听 currentCardUserinfo.privacy_setting 变化
  ↓
同步到 privacySettingState（跨来源同步）
```

## 7. 交互手势

| 手势 | 作用 |
| --- | --- |
| 单指拖拽画布 | 平移视口（带边界约束） |
| 双指捏合 | 缩放画布（0.3x ~ 1.35x） |
| 单击卡片 | 打开右侧菜单 |
| 长按卡片（500ms） | 进入拖拽模式，可拖动卡片及其所有已展开后代 |
| 缩放按钮 +/0/- | 放大/居中/缩小 |
| 画布样式按钮 | 打开样式切换弹窗 |

## 8. 样式预设系统

### 8.1 数据结构

画布样式和卡片样式**独立**配置，用户可自由组合：

```javascript
// constants.js
export const CANVAS_STYLE_PRESETS = [
  { id, name, canvas: { backgroundColor, backgroundImage, ... }, lineColor }
]

export const CARD_STYLE_PRESETS = [
  { id, name, card: { male: {...}, female: {...}, unknown: {...} } }
]
```

### 8.2 持久化

两个样式 id 独立存储在 `family-tree-state:{uid}` 中：
- `canvasStyleId` - 画布样式 id
- `cardStyleId` - 卡片样式 id

### 8.3 动态应用

主页面通过 store 的计算属性获取当前样式，传给 `FamilyCanvasBoard`：
- `:canvas-container-style="canvasContainerStyle"` - 画布背景
- `:line-color="canvasLineColor"` - 连线颜色
- `:card-style-config="cardStyleConfig"` - 卡片配色

切换样式后立即生效（响应式更新），无需刷新页面。

## 9. 关键算法

### 9.1 卡片碰撞避让（resolveExpandedCardLayout）

当展开新卡片时，新卡片可能与已有卡片重叠。算法逻辑：

1. 计算新卡片组的整体宽度
2. 生成候选偏移量列表：`[0, +step, -step, +2*step, -2*step, ...]`（最多 80 步）
3. 遍历候选偏移量，检查是否与已有卡片碰撞
4. 找到第一个无碰撞的偏移量 -> 使用
5. 如果所有候选都有碰撞 -> 选择碰撞数量最少的偏移量（fallback）

### 9.2 连线渲染（lineSegments）

连线由多段线段组成，每段用 `<view>` 旋转模拟：

1. **配偶横线**：左父母右边缘 -> 右父母左边缘（水平线）
2. **主干竖线**：配偶中点 -> 子女行上方 10px 处（垂直线）
3. **分支横线**：主干底端 -> 每个子卡片中心（水平线）
4. **子女竖线**：分支末端 -> 子卡片顶部（垂直线）

每段线段通过 `Math.atan2(dy, dx)` 计算旋转角度，`Math.sqrt(dx*dx + dy*dy)` 计算长度。

### 9.3 卡片拖拽（useFamilyInteraction）

长按 500ms 后进入拖拽模式：
1. 收集当前卡片的所有已展开后代（递归 `allChildCardExpandUidList`）
2. 记录所有卡片的初始 x 坐标
3. 拖拽时 `dx = (clientX - startX) / scale`（按缩放比例反向换算）
4. 所有卡片同步偏移 `card.x = startX + dx`
5. 松开手指时 `saveCanvasData()` 持久化新位置
