/**
 * 族谱隐私设置与生涯分享业务逻辑
 *
 * 职责：
 * 1. 加载族谱隐私设置（四维开关 + visible_level + share_id/share_title + default_career）
 * 2. 修改个人信息/生涯可见性开关（访客/族谱成员两个维度）
 * 3. 修改血缘关系可见级别
 * 4. 切换生涯分享模式（全部生涯 / 指定分享）
 * 5. 加载生涯分享列表
 * 6. 选择指定生涯分享
 * 7. 查看此人生涯（manage 直进，否则走 get_family_career_access 判定）
 *
 * 隐私设置字段说明：
 * - show_career: 派生字段（=member_show_career），兼容旧数据
 * - member_show_career: 族谱成员是否可查看生涯（族谱无访客概念）
 * - member_show_userinfo: 族谱成员是否可查看个人信息
 * - visible_level: 血缘关系可见级别（0=只直系, 1=亲兄弟, 2=叔婶, 3=堂表兄弟, 4=子侄, 99=所有人）
 * - share_id: 指定可见的生涯分享 id（default_career=false 时生效）
 * - share_title: 从 share_career 获取的分享标题
 * - default_career: 是否使用默认全部生涯（true 时忽略 share_id）
 */
import { httpRequest } from '@/utils/request'
import { requestEditUserFamilyPrivacySetting, requestGetUserFamilyPrivacySetting } from '../adapters/familyTreeApi'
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

	// 响应 → state 统一映射（9 字段）
	function mapResponseToState(nextSetting = {}, fallback = {}) {
		return {
			show_career: Boolean(nextSetting.show_career ?? fallback.show_career ?? true),
			member_show_career: Boolean(nextSetting.member_show_career ?? fallback.member_show_career ?? true),
			member_show_userinfo: Boolean(nextSetting.member_show_userinfo ?? fallback.member_show_userinfo ?? true),
			visible_level: Number(nextSetting.visible_level ?? fallback.visible_level ?? 99),
			share_id: String(nextSetting.share_id ?? fallback.share_id ?? '').trim(),
			default_career: Boolean(nextSetting.default_career ?? fallback.default_career ?? true),
			share_title: String(nextSetting.share_title ?? fallback.share_title ?? '').trim(),
		}
	}

	// 提交负载：以当前 state 为基础叠加 overrides（必须带全量字段，避免后端 normalize 把拆分维度重置）
	function buildSubmitSetting(overrides = {}) {
		const current = privacySettingState.value || {}
		return {
			show_career: Boolean(current.show_career ?? true),
			member_show_career: Boolean(current.member_show_career ?? true),
			member_show_userinfo: Boolean(current.member_show_userinfo ?? true),
			visible_level: Number(current.visible_level ?? 99),
			share_id: String(current.share_id || '').trim(),
			default_career: Boolean(current.default_career ?? true),
			...overrides,
		}
	}

	// 统一提交入口：提交后以服务端归一化结果刷新 state
	async function submitPrivacySetting(overrides = {}, successTitle = '隐私设置已更新') {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return false
		privacySettingLoading.value = true
		const response = await requestEditUserFamilyPrivacySetting({
			uid: safeUid,
			privacy_setting: buildSubmitSetting(overrides),
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response.code !== 200) return false
		privacySettingState.value = mapResponseToState(response.data?.privacy_setting || {}, privacySettingState.value || {})
		if (successTitle) {
			uni.showToast({ title: successTitle, icon: 'success' })
		}
		return true
	}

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
		privacySettingState.value = mapResponseToState(response.data?.privacy_setting || {})
		return true
	}

	/**
	 * 提交生涯可见性开关（右侧抽屉旧开关，族谱无访客维度，仅修改 member_show_career）
	 */
	async function handleSubmitCareerVisible(nextValue) {
		const visible = Boolean(nextValue)
		await submitPrivacySetting({
			member_show_career: visible,
			share_id: visible ? String(privacySettingState.value?.share_id || '').trim() : '',
			default_career: visible ? Boolean(privacySettingState.value?.default_career ?? true) : true,
		})
	}

	/**
	 * 提交单项隐私开关（隐私弹窗：族谱成员 × 个人信息/生涯 两个维度）
	 * @param {{ scope: string, value: boolean }} payload
	 */
	async function handleSubmitPrivacyScope({ scope, value } = {}) {
		const safeScope = String(scope || '').trim()
		const validScopes = ['member_show_userinfo', 'member_show_career']
		if (!validScopes.includes(safeScope)) return
		await submitPrivacySetting({ [safeScope]: Boolean(value) })
	}

	/**
	 * 提交血缘关系可见级别
	 * @param {number} indexValue - picker 索引（0-5）
	 */
	async function handleSubmitVisibleLevel(indexValue) {
		const levelValue = CAN_VIEW_LEVEL_VALUES[Number(indexValue || 0)] ?? 99
		await submitPrivacySetting({ visible_level: levelValue })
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
		await submitPrivacySetting({ share_id: '', default_career: true }, '已切换为默认所有生涯')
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
		const shareId = String(shareItem?.share_id || '').trim()
		const shareTitle = String(shareItem?.title || '').trim() || shareId
		if (!shareId) return
		const ok = await submitPrivacySetting({ share_id: shareId, default_career: false }, '')
		if (!ok) return
		privacySettingState.value = { ...privacySettingState.value, share_title: shareTitle }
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
		uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${safeUid}&share_id=${shareId}` })
	}

	function goToCareerShareCreate() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		closeCareerSharePopup()
		if (!safeUid) return
		uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${safeUid}` })
	}

	/**
	 * 查看此人生涯
	 * 点击时先判断 manage：
	 * - manage=true（本人/管理者）→ 直接进入完整生涯页，不验证
	 * - manage=false → 请求 get_family_career_access 按隐私设置判定：
	 *   full → 完整生涯页；shared → 指定分享页；denied → 提示不允许查看
	 */
	async function handleViewCareer() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		// 管理者直接查看完整生涯，无需验证
		if (Boolean(currentCardUserinfo.value?.manage)) {
			uni.navigateTo({ url: `/pages/career/sub/careerDetail?uid=${safeUid}&type=user` })
			return
		}
		// 非管理者：查询隐私访问方式
		uni.showLoading({ title: '正在验证访问权限', mask: true })
		const response = await httpRequest(
			'/family_tree/get_family_career_access',
			{ target_uid: safeUid },
			{ method: 'POST', needToken: true, showErrorToast: false },
		).finally(() => {
			uni.hideLoading()
		})
		const mode = response?.code === 200 ? String(response?.data?.mode || 'denied') : 'denied'
		if (mode === 'manage' || mode === 'full') {
			uni.navigateTo({ url: `/pages/career/sub/careerDetail?uid=${safeUid}&type=user&entry=family` })
			return
		}
		if (mode === 'shared') {
			const shareId = String(response?.data?.share_id || '').trim()
			if (shareId) {
				uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
				return
			}
		}
		uni.showToast({ title: String(response?.data?.message || '').trim() || '该用户隐私设置不允许查看相关内容', icon: 'none' })
	}

	return {
		loadPrivacySetting,
		handleSubmitCareerVisible,
		handleSubmitPrivacyScope,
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
