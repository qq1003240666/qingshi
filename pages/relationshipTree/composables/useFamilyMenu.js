/**
 * 族谱菜单状态机
 *
 * 职责：
 * 1. 处理菜单内的各种操作（展开/收缩家庭、切换子家庭、查看用户/生涯等）
 * 2. 协调菜单类型切换（menu/showFamily/add/privacy）
 * 3. 触发家庭快照加载、隐私设置加载
 *
 * 菜单类型：
 * - menu: 主菜单（展开/收缩/查看/管理入口）
 * - showFamily: 修改关系（展示父家庭+子家庭+添加成员）
 * - add: 添加成员（正式用户搜索/临时用户表单）
 * - privacy: 隐私设置（生涯可见性、血缘可见级别）
 */
export function useFamilyMenu(options = {}) {
	const {
		currentSelectCard,
		displaySiblings,
		closeCardMenu,
		switchMenuType,
		setAddFamilyContext,
		resetAddFamilyDraft,
		loadFamilySnapshot,
		loadPrivacySetting,
		expandParentFamily,
		closeParentFamily,
		expandChildFamily,
		closeChildFamily,
		switchChildFamily,
	} = options

	async function handleToggleParentFamily() {
		const currentCard = currentSelectCard.value || {}
		if (currentCard.parentExpandState) {
			closeParentFamily(currentCard)
			closeCardMenu()
			return
		}
		await expandParentFamily(currentCard)
		closeCardMenu()
	}

	function handleToggleDisplaySiblings(nextValue) {
		displaySiblings.value = Boolean(nextValue)
	}

	async function handleOpenFamilyView() {
		resetAddFamilyDraft?.()
		await loadFamilySnapshot?.()
		switchMenuType('showFamily')
	}

	async function handleOpenPrivacyMenu() {
		const loaded = await loadPrivacySetting?.()
		if (loaded === false) {
			return
		}
		switchMenuType('privacy')
	}

	function handleOpenAddMenu(context = {}) {
		setAddFamilyContext?.(context || {})
		switchMenuType('add')
	}

	async function handleToggleChildFamily() {
		const currentCard = currentSelectCard.value || {}
		if (currentCard.childExpandState) {
			closeChildFamily(currentCard)
			closeCardMenu()
			return
		}
		await expandChildFamily(currentCard)
		closeCardMenu()
	}

	async function handleSwitchChildFamily() {
		await switchChildFamily(currentSelectCard.value || {})
		closeCardMenu()
	}

	function handleViewUserinfo() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		uni.navigateTo({ url: `/pages/profile/viewUserinfo/viewUserinfo?uid=${safeUid}` })
	}

	return {
		handleToggleParentFamily,
		handleToggleChildFamily,
		handleSwitchChildFamily,
		handleToggleDisplaySiblings,
		handleOpenFamilyView,
		handleOpenPrivacyMenu,
		handleOpenAddMenu,
		handleViewUserinfo,
	}
}
