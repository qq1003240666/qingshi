# 族谱"修改关系"弹窗化重构

## Context
当前"修改关系"和"添加成员"是右键菜单内的二级页面（FamilyViewMenu + AddMemberMenu），通过 menuType 切换实现。用户希望改为独立弹窗：点击"修改关系"弹出弹窗，弹窗内渲染简化版家庭关系图，空位用空白卡片表示，点击空白卡片直接在弹窗内展开添加表单。

## 改动文件

### 1. 新建 `components/popup/FamilyEditPopup.vue`
弹窗组件，用 `uni-popup` 容器，内部结构：
- **标题栏**："修改关系" + 关闭按钮
- **关系图区域**（复用 FamilyViewMenu 的布局逻辑，改为卡片式）：
  - 父家庭区：父亲/母亲卡片（空位=空白卡片）、兄弟姐妹列表
  - 当前用户卡片居中高亮
  - 子家庭区：配偶卡片、子女列表（每个子家庭一组）
  - 新子家庭区：空位空白卡片
- **添加表单区域**（复用 AddMemberMenu 的表单逻辑，内嵌弹窗底部）：
  - 点击空白卡片后展开，显示"已注册用户搜索 / 临时用户表单"切换
  - 提交后收起表单、刷新家庭快照

Props：`visible`、`currentUid`、`userinfo`、`familySnapshotLoading`、`parentFamilyData`、`childFamilyData`、`getUserinfo`、`addFamilyContext`、`addUserUseTmp`、`searchId`、`searchResults`、`addTmpUserData`
Emits：`update:visible`、`open-add-card`(点击空白卡片设置 context)、`delete-family-member`、`switch-add-user-type`、`perform-search`、`update-*`、`confirm-formal-user-add`、`confirm-tmp-user-add`

### 2. 修改 `composables/useFamilyMenu.js`
`handleOpenFamilyView` 改为：
- 调用 `loadFamilySnapshot()`（不变）
- 不再 `switchMenuType('showFamily')`
- 改为设置 `familyEditPopupVisible.value = true`（新增 ref）
- `closeCardMenu()` 关闭右键菜单

`handleOpenAddMenu` 改为在弹窗内使用：设置 `addFamilyContext` 但不切换 menuType。

### 3. 修改 `familytree.vue`
- 引入 `FamilyEditPopup` 组件
- 从 store 新增 `familyEditPopupVisible` ref
- 挂载弹窗，绑定数据/事件（复用已有的 handleOpenFamilyView、添加成员事件链）
- 右键菜单 FamilyRightMenu 不再传 showFamily/add 相关 props

### 4. 修改 `components/menu/FamilyRightMenu.vue`
- 移除 `showFamily` 和 `add` 两个 menuType 分支
- 只保留 `menu` 和 `privacy`
- 移除 FamilyViewMenu、AddMemberMenu 的导入和渲染

### 5. 删除 `components/menu/menus/FamilyViewMenu.vue` 和 `AddMemberMenu.vue`
逻辑迁移到 FamilyEditPopup 中。

### 6. 修改 `composables/useFamilyTreeStore.js`
新增 `familyEditPopupVisible` ref，在返回值中导出。

## 数据流
```
点击"修改关系" 
  → handleOpenFamilyView() 
  → loadFamilySnapshot() (调用 /family_tree/get_all_family_data)
  → familyEditPopupVisible = true
  → 弹窗打开，渲染家庭关系图 + 空白卡片
  → 点击空白卡片 → setAddFamilyContext() → 弹窗内表单展开
  → 填写/搜索 → confirm → handleConfirmTmpUserAdd/handleConfirmFormalUserAdd
  → 刷新快照 → 表单收起
```

## 验证
1. 进入族谱页面，点击自己的卡片 → 右键菜单 → "修改关系"
2. 弹窗打开，显示当前用户 + 家庭关系图
3. 空位（如无父亲）显示空白卡片
4. 点击空白卡片 → 表单展开
5. 填写临时用户信息 → 确认添加 → 弹窗内关系图刷新
6. 右键菜单不再出现"修改关系"二级页面
