/**
 * 族谱隐私设置与生涯分享业务逻辑
 *
 * 职责：
 * 1. 加载族谱隐私设置（show_career, visible_level, share_id, share_title, default_career）
 * 2. 修改生涯可见性开关
 * 3. 修改血缘关系可见级别
 * 4. 切换生涯分享模式（全部生涯 / 指定分享）
 * 5. 加载生涯分享列表
 * 6. 选择指定生涯分享
 * 7. 查看此人生涯（根据隐私设置跳转不同页面）
 *
 * 隐私设置字段说明：
 * - show_career: 是否在族谱中显示生涯
 * - visible_level: 血缘关系可见级别（0=只直系, 1=亲兄弟, 2=叔婶, 3=堂表兄弟, 4=子侄, 99=所有人）
 * - share_id: 指定可见的生涯分享 id（default_career=false 时生效）
 * - share_title: 从 share_career 获取的分享标题
 * - default_career: 是否使用默认全部生涯（true 时忽略 share_id）
 */
import { httpRequest } from '@/utils/request'
import { requestEditUserFamilyPrivacySetting, requestGetUserFamilyPrivacySetting, requestGetFamilyCareerAccess } from '../adapters/familyTreeApi'
import { CAN_VIEW_LEVEL_VALUES } from '../constants'

export function useFamilyPrivacy(store) {
	const {
		currentSelectCard,
		currentCardUserinfo,
		privacySettingLoading,
		privacySettingState,
		careerShareList,
		careerShareListLoading,
		careerSharePopupVisible,
		careerSharePopupTab,
	} = store

	/**
	 * 加载隐私设置
	 * @returns {Promise<boolean>} 是否加载成功
	 */
	async function loadPrivacySetting() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return false
		privacySettingLoading.value = true
		const response = await requestGetUserFamilyPrivacySetting({ uid: safeUid }).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '加载隐私设置失败', icon: 'none' })
			return false
		}
		const nextSetting = response.data?.privacy_setting || {}
		privacySettingState.value = {
			show_career: Boolean(nextSetting.show_career ?? true),
			visible_level: Number(nextSetting.visible_level ?? 99),
			share_id: String(nextSetting.share_id || '').trim(),
			default_career: Boolean(nextSetting.default_career ?? (String(nextSetting.share_id || '').trim() ? false : true)),
			share_title: String(nextSetting.share_title || '').trim(),
		}
		return true
	}

	/**
	 * 提交生涯可见性开关
	 */
	async function handleSubmitCareerVisible(nextValue) {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return
		privacySettingLoading.value = true
		const response = await requestEditUserFamilyPrivacySetting({
			uid: safeUid,
			privacy_setting: {
				show_career: Boolean(nextValue),
				visible_level: Number(privacySettingState.value?.visible_level ?? 99),
				share_id: nextValue ? String(privacySettingState.value?.share_id || '').trim() : '',
				default_career: nextValue ? Boolean(privacySettingState.value?.default_career ?? true) : true,
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) return
		privacySettingState.value = {
			show_career: Boolean(response.data?.privacy_setting?.show_career ?? nextValue),
			visible_level: Number(response.data?.privacy_setting?.visible_level ?? privacySettingState.value?.visible_level ?? 99),
			share_id: String(response.data?.privacy_setting?.share_id ?? (nextValue ? privacySettingState.value?.share_id : '') ?? '').trim(),
			default_career: Boolean(response.data?.privacy_setting?.default_career ?? (nextValue ? privacySettingState.value?.default_career : true) ?? true),
			share_title: String(response.data?.privacy_setting?.share_title ?? nextValue ? privacySettingState.value?.share_title : '' ?? '').trim(),
		}
		uni.showToast({ title: '隐私设置已更新', icon: 'success' })
	}

	/**
	 * 提交血缘关系可见级别
	 * @param {number} indexValue - picker 索引（0-5）
	 */
	async function handleSubmitVisibleLevel(indexValue) {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return
		const levelValue = CAN_VIEW_LEVEL_VALUES[Number(indexValue || 0)] ?? 99
		privacySettingLoading.value = true
		const response = await requestEditUserFamilyPrivacySetting({
			uid: safeUid,
			privacy_setting: {
				show_career: Boolean(privacySettingState.value?.show_career ?? true),
				visible_level: levelValue,
				share_id: String(privacySettingState.value?.share_id || '').trim(),
				default_career: Boolean(privacySettingState.value?.default_career ?? true),
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) return
		privacySettingState.value = {
			show_career: Boolean(response.data?.privacy_setting?.show_career ?? privacySettingState.value?.show_career ?? true),
			visible_level: Number(response.data?.privacy_setting?.visible_level ?? levelValue),
			share_id: String(response.data?.privacy_setting?.share_id ?? privacySettingState.value?.share_id ?? '').trim(),
			default_career: Boolean(response.data?.privacy_setting?.default_career ?? privacySettingState.value?.default_career ?? true),
			share_title: String(response.data?.privacy_setting?.share_title ?? privacySettingState.value?.share_title ?? '').trim(),
		}
		uni.showToast({ title: '隐私设置已更新', icon: 'success' })
	}

	/**
	 * 提交生涯分享模式
	 * mode='all' -> 使用默认全部生涯
	 * mode='selected' -> 打开分享选择弹窗
	 */
	async function handleSubmitCareerShareMode(mode) {
		if (String(mode || '') === 'selected') {
			await openCareerSharePopup()
			return
		}
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return
		privacySettingLoading.value = true
		const response = await requestEditUserFamilyPrivacySetting({
			uid: safeUid,
			privacy_setting: {
				show_career: Boolean(privacySettingState.value?.show_career ?? true),
				visible_level: Number(privacySettingState.value?.visible_level ?? 99),
				share_id: '',
				default_career: true,
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) return
		privacySettingState.value = {
			show_career: Boolean(response.data?.privacy_setting?.show_career ?? privacySettingState.value?.show_career ?? true),
			visible_level: Number(response.data?.privacy_setting?.visible_level ?? privacySettingState.value?.visible_level ?? 99),
			share_id: String(response.data?.privacy_setting?.share_id || '').trim(),
			default_career: Boolean(response.data?.privacy_setting?.default_career ?? true),
			share_title: String(response.data?.privacy_setting?.share_title || '').trim(),
		}
		uni.showToast({ title: '已切换为默认所有生涯', icon: 'success' })
	}

	async function openCareerSharePopup() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return
		careerSharePopupVisible.value = true
		careerSharePopupTab.value = 0
		await loadCareerShareList()
	}

	function closeCareerSharePopup() {
		careerSharePopupVisible.value = false
		careerSharePopupTab.value = 0
	}

	/**
	 * 加载生涯分享列表
	 */
	async function loadCareerShareList() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) {
			careerShareList.value = []
			return
		}
		careerShareListLoading.value = true
		try {
			const response = await httpRequest('/get_share_list', { target_uid: safeUid }, { method: 'POST', needToken: true, showErrorToast: false })
			careerShareList.value = response?.code === 200 ? (response?.data?.share_list || []) : []
		} catch (error) {
			careerShareList.value = []
		} finally {
			careerShareListLoading.value = false
		}
	}

	/**
	 * 选择指定生涯分享
	 */
	async function selectCareerShare(shareItem = {}) {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		const shareId = String(shareItem?.share_id || '').trim()
		const shareTitle = String(shareItem?.title || '').trim() || shareId
		if (!safeUid || !shareId) return
		privacySettingLoading.value = true
		const response = await requestEditUserFamilyPrivacySetting({
			uid: safeUid,
			privacy_setting: {
				show_career: Boolean(privacySettingState.value?.show_career ?? true),
				visible_level: Number(privacySettingState.value?.visible_level ?? 99),
				share_id: shareId,
				default_career: false,
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) return
		privacySettingState.value = {
			show_career: Boolean(response.data?.privacy_setting?.show_career ?? privacySettingState.value?.show_career ?? true),
			visible_level: Number(response.data?.privacy_setting?.visible_level ?? privacySettingState.value?.visible_level ?? 99),
			share_id: String(response.data?.privacy_setting?.share_id ?? shareId).trim(),
			default_career: Boolean(response.data?.privacy_setting?.default_career ?? false),
			share_title: shareTitle,
		}
		closeCareerSharePopup()
		uni.showToast({ title: '指定分享已更新', icon: 'success' })
	}

	function previewCareerShare(shareItem = {}) {
		const shareId = String(shareItem?.share_id || '').trim()
		if (!shareId) return
		const password = String(shareItem?.password || '').trim()
		uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}&pwd=${password}` })
	}

	function editCareerShare(shareId) {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		closeCareerSharePopup()
		if (!safeUid) return
		uni.navigateTo({ url: `/pages/career/shareCreate?target_uid=${safeUid}&share_id=${shareId}` })
	}

	function goToCareerShareCreate() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		closeCareerSharePopup()
		if (!safeUid) return
		uni.navigateTo({ url: `/pages/career/shareCreate?target_uid=${safeUid}` })
	}

	/**
	 * 查看此人生涯
	 * 具备管理权限直接进入生涯详情；否则请求后端读取该用户在
	 * family_uid_collation_layer 中的 privacy_setting 决定跳转：
	 * - show_career=false → 提示未开放
	 * - default_career=true → 生涯详情（uid）
	 * - default_career=false → 依据 share_id 跳分享查看页
	 */
	async function handleViewCareer() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		if (Boolean(currentCardUserinfo.value?.manage)) {
			uni.navigateTo({ url: `/pages/career/careerDetail?uid=${safeUid}&type=user` })
			return
		}
		let response
		try {
			response = await requestGetFamilyCareerAccess({ target_uid: safeUid }, { showErrorToast: false })
		} catch (error) {
			uni.showToast({ title: '获取生涯权限失败，请稍后重试', icon: 'none' })
			return
		}
		if (response.code !== 200 || !response.data) {
			uni.showToast({ title: '获取生涯权限失败，请稍后重试', icon: 'none' })
			return
		}
		const mode = String(response.data.mode || 'denied').trim()
		const shareId = String(response.data.share_id || '').trim()
		if (mode === 'denied') {
			uni.showToast({ title: '该成员未开放生涯权限', icon: 'none' })
			return
		}
		if (mode === 'shared' && shareId) {
			uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
			return
		}
		// mode === 'manage' 或 'full'
		uni.navigateTo({ url: `/pages/career/careerDetail?uid=${safeUid}&type=user` })
	}

	return {
		loadPrivacySetting,
		handleSubmitCareerVisible,
		handleSubmitVisibleLevel,
		handleSubmitCareerShareMode,
		openCareerSharePopup,
		closeCareerSharePopup,
		loadCareerShareList,
		selectCareerShare,
		previewCareerShare,
		editCareerShare,
		goToCareerShareCreate,
		handleViewCareer,
	}
}
