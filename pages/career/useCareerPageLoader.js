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
		afterLoad,
		afterRefresh
	} = options

	const loading = ref(false)
	const loadError = ref('')
	const rawCharacter = ref({})
	const lifeExperiences = ref([])
	const targetUid = ref('')
	const targetType = ref('user')
	const targetOrgId = ref('')
	// 记录上一次首屏加载使用的年份区间，事件变更刷新时复用（不受懒加载分段影响）
	let lastLoadYearStart = ''
	let lastLoadYearEnd = ''
	const currentMyUid = ref('')
	const isExperienceMode = ref(false)
	const pageReady = ref(false)
	const refreshingByEventChange = ref(false)
	const manageUids = ref([])
	const careerEntry = ref('')
	const careerEntryOrgId = ref('')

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
		careerEntry.value = String(optionsValue.entry || '').trim().toLowerCase()
		careerEntryOrgId.value = String(optionsValue.org_id || '').trim()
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

		if (passedType === 'organization' || (passedType !== 'user' && !passedUid && !passedId && passedOrgId.startsWith('org_'))) {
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

	async function loadCareerList({ yearStart = '', yearEnd = '', merge = false } = {}) {
		const payload = targetType.value === 'organization'
			? { of_type: 'organization', type: 'organization', org_id: targetOrgId.value }
			: { get_uid: targetUid.value, id: targetUid.value, uid: targetUid.value, of_type: 'user' }
		if (targetType.value === 'user') {
			if (careerEntry.value) payload.entry = careerEntry.value
			if (careerEntryOrgId.value) payload.org_id = careerEntryOrgId.value
		}
		if (yearStart || yearEnd) {
			payload.year_start = String(yearStart || '').trim()
			payload.year_end = String(yearEnd || '').trim()
		}
		const careerResponse = await httpRequest('/get_career_list', payload, { showErrorToast: false })
		if (careerResponse.code !== 200) {
			return { success: false, message: careerResponse.message || '获取生涯失败', events: [] }
		}
		const eventList = careerResponse.event_list || []
		const formatted = (Array.isArray(eventList) && eventList.length) ? eventList.map(eventData => {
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
		}).filter(Boolean) : []
		if (merge) {
			const existingIds = new Set(lifeExperiences.value.map(e => e.id))
			const merged = [...lifeExperiences.value, ...formatted.filter(e => !existingIds.has(e.id))]
			merged.sort((a, b) => {
				const an = _dateToSortKey(a.start_date || a.date || '')
				const bn = _dateToSortKey(b.start_date || b.date || '')
				return an - bn
			})
			lifeExperiences.value = merged
		} else {
			lifeExperiences.value = formatted
		}
		return { success: true, events: formatted }
	}

	function _dateToSortKey(dateStr) {
		if (!dateStr) return 0
		const s = String(dateStr).trim()
		if (!s) return 0
		const m = s.match(/^(-?\d+)-(\d+)-(\d+)/)
		if (!m) return 0
		const year = Number(m[1])
		const month = Number(m[2]) || 1
		const day = Number(m[3]) || 1
		return year * 10000 + month * 100 + day
	}

	async function loadCareerPage({ yearStart = '', yearEnd = '', autoSegment = false, segmentSize = 100, segmentThreshold = 1000 } = {}) {
		loading.value = true
		loadError.value = ''
		lifeExperiences.value = []

		const characterResult = await loadRawCharacter()
		if (!characterResult.success) {
			loadError.value = characterResult.message
			loading.value = false
			return
		}

		// 跨度过大时自动只请求首屏时段（初始视口定位在起始年，其余由滚动懒加载补）
		let effectiveStart = yearStart
		let effectiveEnd = yearEnd
		let segmented = false
		let anchorYear = 0
		if (autoSegment && !yearStart && !yearEnd) {
			const birthYear = _extractYearNumber(rawCharacter.value.birthday)
			const endYear = _extractYearNumber(rawCharacter.value.endYear)
				|| _extractYearNumber(rawCharacter.value.deathday)
				|| new Date().getFullYear()
			const span = Math.abs(Number(endYear || 0) - Number(birthYear || 0))
			const isOrganization = String(rawCharacter.value.entity_type || '') === 'organization'
			const spanYears = span > 0 ? span : (isOrganization ? 3000 : 120)
			if (spanYears > segmentThreshold) {
				// 以出生/成立年份为首屏锚点，让用户先看到最早的历史记录
				anchorYear = birthYear || endYear || 0
				const segStart = Math.floor(anchorYear / segmentSize) * segmentSize
				effectiveStart = String(segStart)
				effectiveEnd = String(segStart + segmentSize - 1)
				segmented = true
			}
		}

		const careerResult = await loadCareerList({ yearStart: effectiveStart, yearEnd: effectiveEnd })
		if (!careerResult.success) {
			loadError.value = careerResult.message
			loading.value = false
			return
		}
		lastLoadYearStart = effectiveStart
		lastLoadYearEnd = effectiveEnd

		if (typeof afterLoad === 'function') {
			await afterLoad()
		}
		loading.value = false
		return { segmented, yearStart: effectiveStart, yearEnd: effectiveEnd, anchorYear }
	}

	function _extractYearNumber(dateStr) {
		const text = String(dateStr || '').trim()
		const matched = text.match(/^(-?\d+)/)
		if (!matched) return 0
		const year = Number(matched[1])
		return Number.isFinite(year) ? year : 0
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
				await loadCareerPage({ yearStart: lastLoadYearStart, yearEnd: lastLoadYearEnd })
				if (typeof afterRefresh === 'function') {
					await afterRefresh({ yearStart: lastLoadYearStart, yearEnd: lastLoadYearEnd })
				}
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
			await loadCareerPage({ yearStart: lastLoadYearStart, yearEnd: lastLoadYearEnd })
			if (typeof afterRefresh === 'function') {
				await afterRefresh({ yearStart: lastLoadYearStart, yearEnd: lastLoadYearEnd })
			}
		} finally {
			refreshingByEventChange.value = false
		}
	}

	function registerCareerEventListeners() {
		uni.$off('career-event-added', refreshCareerPageByEventChange)
		uni.$off('career-event-deleted', refreshCareerPageByEventChange)
		uni.$off('career-event-updated', refreshCareerPageByEventChange)
		uni.$off('career-event-interaction-changed', refreshCareerPageByEventChange)
		uni.$on('career-event-added', refreshCareerPageByEventChange)
		uni.$on('career-event-deleted', refreshCareerPageByEventChange)
		uni.$on('career-event-updated', refreshCareerPageByEventChange)
		uni.$on('career-event-interaction-changed', refreshCareerPageByEventChange)
	}

	function unregisterCareerEventListeners() {
		uni.$off('career-event-added', refreshCareerPageByEventChange)
		uni.$off('career-event-deleted', refreshCareerPageByEventChange)
		uni.$off('career-event-updated', refreshCareerPageByEventChange)
		uni.$off('career-event-interaction-changed', refreshCareerPageByEventChange)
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
		loadRawCharacter,
		loadCareerPage,
		loadCareerList,
		refreshCareerPageByEventChange,
		registerCareerEventListeners,
		unregisterCareerEventListeners
	}
}
