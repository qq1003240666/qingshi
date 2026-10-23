/**
 * 族谱菜单状态机
 *
 * 职责：
 * 1. 处理菜单内的各种操作（展开/收缩家庭、切换子家庭、查看用户/生涯等）
 * 2. 协调菜单类型切换（menu/privacy）
 * 3. 触发家庭快照加载（弹窗）、隐私设置加载
 *
 * 菜单类型：
 * - menu: 主菜单（展开/收缩/查看/管理入口）
 * - privacy: 隐私设置（生涯可见性、血缘可见级别）
 *
 * 注：修改关系和添加成员已迁移到 FamilyEditPopup 弹窗
 */
import { httpRequest } from '@/utils/request'
import { getCachedUser } from '@/utils/userCache'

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
		familyEditPopupVisible,
		familyAddPopupVisible,
		privacyPopupVisible,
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
		try {
			await loadFamilySnapshot?.()
		} catch (error) {
			console.warn('[familytree] loadFamilySnapshot failed:', error)
		}
		closeCardMenu()
		if (familyEditPopupVisible) {
			familyEditPopupVisible.value = true
		}
	}

	async function handleOpenPrivacyMenu() {
		const loaded = await loadPrivacySetting?.()
		if (loaded === false) {
			return
		}
		switchMenuType('privacy')
	}

	async function handleOpenPrivacyPopup() {
		const loaded = await loadPrivacySetting?.()
		if (loaded === false) {
			return
		}
		// 关闭右侧菜单，以独立弹窗形式展示隐私设置
		closeCardMenu()
		if (privacyPopupVisible) {
			privacyPopupVisible.value = true
		}
	}

	function handleOpenAddMenu(context = {}) {
		setAddFamilyContext?.(context || {})
		if (familyAddPopupVisible) {
			familyAddPopupVisible.value = true
		}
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

	/**
	 * 查看此人信息
	 * 点击时先判断 manage（取用户缓存，/get_userinfo 按本人或 manage_uids 计算）：
	 * - manage=true → 直接进入个人信息页，不验证
	 * - manage=false → 请求 get_family_userinfo_access 按隐私设置判定允许或提示
	 */
	async function handleViewUserinfo() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		const cachedUser = getCachedUser(safeUid) || {}
		if (Boolean(cachedUser?.manage)) {
			uni.navigateTo({ url: `/pages/profile/sub/viewUserinfo/viewUserinfo?uid=${safeUid}` })
			return
		}
		uni.showLoading({ title: '正在验证访问权限', mask: true })
		const response = await httpRequest(
			'/family_tree/get_family_userinfo_access',
			{ target_uid: safeUid },
			{ method: 'POST', needToken: true, showErrorToast: false },
		).finally(() => {
			uni.hideLoading()
		})
		if (response?.code === 200 && response?.data?.allowed) {
			uni.navigateTo({ url: `/pages/profile/sub/viewUserinfo/viewUserinfo?uid=${safeUid}` })
			return
		}
		uni.showToast({ title: String(response?.data?.message || '').trim() || '该用户隐私设置不允许查看相关内容', icon: 'none' })
	}

	return {
		handleToggleParentFamily,
		handleToggleChildFamily,
		handleSwitchChildFamily,
		handleToggleDisplaySiblings,
		handleOpenFamilyView,
		handleOpenPrivacyMenu,
		handleOpenPrivacyPopup,
		handleOpenAddMenu,
		handleViewUserinfo,
	}
}
