import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'

export function useCareerPageLoader(options = {}) {
	const {
		experienceUid = '',
		experienceAccessToken = '',
		getCurrentDateStr,
		defaultAvatar = '/static/navigationbar/profile.png',
		formatCareerExperience,
		afterLoad
	} = options

	const loading = ref(false)
	const loadError = ref('')
	const rawCharacter = ref({})
	const lifeExperiences = ref([])
	const targetUid = ref('')
	const targetType = ref('user')
	const targetOrgId = ref('')
	const currentMyUid = ref('')
	const isExperienceMode = ref(false)
	const pageReady = ref(false)
	const refreshingByEventChange = ref(false)
	const manageUids = ref([])

	function ensureExperienceAuth() {
		if (!experienceUid || !experienceAccessToken) return
		uni.setStorageSync(APP_CONFIG.storageKeys.myUid, experienceUid)
		uni.setStorageSync(APP_CONFIG.storageKeys.accessToken, experienceAccessToken)
		currentMyUid.value = experienceUid
	}

	function getSafeUidFromStorage() {
		return String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	}

	async function resolveTargetInfo(optionsValue = {}) {
		currentMyUid.value = getSafeUidFromStorage()
		const passedType = String(optionsValue.type || optionsValue.of_type || '').trim().toLowerCase()
		const passedOrgId = String(optionsValue.org_id || '').trim()
		const passedUid = String(optionsValue.uid || '').trim()
		const passedId = String(optionsValue.id || '').trim()

		function extractOrgIdFromScene() {
			let rawScene = decodeURIComponent(String(optionsValue.scene || optionsValue.q || '').trim()).replace(/^g=/, '')
			if (rawScene && rawScene.startsWith('org_')) return rawScene
			try {
				const launchQuery = uni.getLaunchOptionsSync()?.query || {}
				rawScene = decodeURIComponent(String(launchQuery.scene || launchQuery.q || '').trim()).replace(/^g=/, '')
				if (rawScene && rawScene.startsWith('org_')) return rawScene
			} catch (e) { /* ignore */ }
			try {
				const enterQuery = uni.getEnterOptionsSync()?.query || {}
				rawScene = decodeURIComponent(String(enterQuery.scene || enterQuery.q || '').trim()).replace(/^g=/, '')
				if (rawScene && rawScene.startsWith('org_')) return rawScene
			} catch (e) { /* ignore */ }
			return ''
		}

		const passedScene = extractOrgIdFromScene()
		if (passedScene) {
			targetType.value = 'organization'
			targetOrgId.value = passedScene
			targetUid.value = ''
			return
		}

		if (passedType === 'organization' || passedOrgId.startsWith('org_')) {
			targetType.value = 'organization'
			targetOrgId.value = passedOrgId
			targetUid.value = ''
			return
		}

		if (passedUid) {
			targetType.value = 'user'
			targetOrgId.value = ''
			targetUid.value = passedUid
			return
		}
		if (passedId) {
			const cachedUserinfo = await getUserinfo(passedId)
			if (cachedUserinfo?.uid) {
				targetType.value = 'user'
				targetOrgId.value = ''
				targetUid.value = passedId
				return
			}
		}
		if (currentMyUid.value) {
			isExperienceMode.value = currentMyUid.value === experienceUid
			targetType.value = 'user'
			targetOrgId.value = ''
			targetUid.value = currentMyUid.value
			return
		}
		isExperienceMode.value = true
		ensureExperienceAuth()
		targetUid.value = experienceUid
		uni.showToast({ title: '当前为体验用户', icon: 'none' })
	}

	async function loadRawCharacter() {
		if (targetType.value === 'organization') {
			const orgProfile = await getOrgInfo(targetOrgId.value)
			if (!orgProfile?.org_id) {
				return { success: false, message: '获取组织信息失败' }
			}
			rawCharacter.value = {
				entity_type: 'organization',
				username: orgProfile.org_name || '未命名组织',
				avatar_url: orgProfile.avatar_display_url || orgProfile.avatar || defaultAvatar,
				introduction: orgProfile.introduction || '',
				labels: Array.isArray(orgProfile.label) ? orgProfile.label.map(item => String(item || '').trim()).filter(Boolean) : [],
				birthday: orgProfile.establishday || '',
				deathday: '',
				org_id: orgProfile.org_id || '',
			}
			manageUids.value = Array.isArray(orgProfile.manage_uids)
				? orgProfile.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
				: []
			return { success: true }
		}
		const userinfo = await getUserinfo(targetUid.value)
		if (!userinfo?.uid) {
			if (isExperienceMode.value && targetUid.value === experienceUid) {
				rawCharacter.value = {
					username: '体验用户',
					avatar_url: defaultAvatar,
					introduction: '当前为体验用户，登录后可管理自己的生涯事件。',
					labels: [],
					birthday: getCurrentDateStr(),
					deathday: ''
				}
				return { success: true }
			}
			return { success: false, message: '获取用户信息失败' }
		}
		rawCharacter.value = {
			username: userinfo.nickname || userinfo.username || '未命名人物',
			avatar_url: userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || defaultAvatar,
			introduction: userinfo.bio || userinfo.introduction || '',
			labels: Array.isArray(userinfo.label) ? userinfo.label.map(item => String(item || '').trim()).filter(Boolean) : [],
			birthday: userinfo.birthday || '',
			deathday: userinfo.deathday || ''
		}
		manageUids.value = Array.isArray(userinfo.manage_uids)
			? userinfo.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
			: []
		return { success: true }
	}

	async function loadCareerList() {
		const payload = targetType.value === 'organization'
			? { of_type: 'organization', type: 'organization', org_id: targetOrgId.value }
			: { get_uid: targetUid.value, id: targetUid.value, uid: targetUid.value, of_type: 'user' }
		const careerResponse = await httpRequest('/get_career_list', payload, { showErrorToast: false })
		if (careerResponse.code !== 200) {
			return { success: false, message: careerResponse.message || '获取生涯失败', events: [] }
		}
		const eventList = careerResponse.event_list || []
		if (Array.isArray(eventList) && eventList.length) {
			lifeExperiences.value = eventList.map(eventData => {
				const eventLabel = String(eventData.event_tag || eventData.label || 'record').trim() || 'record'
				return {
					id: eventData.event_id,
					date: eventData.start_date || eventData.date || '',
					start_date: eventData.start_date || '',
					end_date: eventData.end_date || '',
					is_phase_event: !!(eventData.is_phase_event || eventData.is_Stage),
					label: eventLabel,
					title: eventData.title || '无标题',
					content: eventData.content || '',
					visibility: eventData.visibility || eventData.privacy_setting || 'all',
					fullEventData: eventData
				}
			}).filter(Boolean)
		} else {
			lifeExperiences.value = []
		}
		return { success: true, events: eventList }
	}

	async function loadCareerPage() {
		loading.value = true
		loadError.value = ''
		lifeExperiences.value = []

		const characterResult = await loadRawCharacter()
		if (!characterResult.success) {
			loadError.value = characterResult.message
			loading.value = false
			return
		}

		const careerResult = await loadCareerList()
		if (!careerResult.success) {
			loadError.value = careerResult.message
			loading.value = false
			return
		}

		if (typeof afterLoad === 'function') {
			await afterLoad()
		}
		loading.value = false
	}

	async function refreshCareerPageByEventChange(payload = {}) {
		if (targetType.value === 'organization') {
			const safeOrgId = String(payload?.org_id || '').trim()
			if (safeOrgId) {
				if (safeOrgId !== targetOrgId.value) return
			} else if (String(payload?.of_type || '').trim().toLowerCase() === 'organization') {
				return
			}
			if (refreshingByEventChange.value) {
				return
			}
			refreshingByEventChange.value = true
			try {
				await loadCareerPage()
			} finally {
				refreshingByEventChange.value = false
			}
			return
		}
		const safeTargetUid = String(payload?.target_uid || '').trim()
		if (safeTargetUid && safeTargetUid !== targetUid.value) return
		if (!safeTargetUid) {
			const safeUid = String(payload?.uid || '').trim()
			if (safeUid && safeUid !== targetUid.value) return
		}
		if (refreshingByEventChange.value) {
			return
		}
		refreshingByEventChange.value = true
		try {
			await loadCareerPage()
		} finally {
			refreshingByEventChange.value = false
		}
	}

	function registerCareerEventListeners() {
		uni.$off('career-event-added', refreshCareerPageByEventChange)
		uni.$off('career-event-deleted', refreshCareerPageByEventChange)
		uni.$off('career-event-updated', refreshCareerPageByEventChange)
		uni.$on('career-event-added', refreshCareerPageByEventChange)
		uni.$on('career-event-deleted', refreshCareerPageByEventChange)
		uni.$on('career-event-updated', refreshCareerPageByEventChange)
	}

	function unregisterCareerEventListeners() {
		uni.$off('career-event-added', refreshCareerPageByEventChange)
		uni.$off('career-event-deleted', refreshCareerPageByEventChange)
		uni.$off('career-event-updated', refreshCareerPageByEventChange)
	}

	return {
		loading,
		loadError,
		rawCharacter,
		lifeExperiences,
		targetUid,
		targetType,
		targetOrgId,
		currentMyUid,
		isExperienceMode,
		pageReady,
		manageUids,
		resolveTargetInfo,
		loadCareerPage,
		refreshCareerPageByEventChange,
		registerCareerEventListeners,
		unregisterCareerEventListeners
	}
}
