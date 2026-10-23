import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from './request'
import { cacheAvatarUrl, getAvatarDisplayUrlSync } from './avatarCache'

const EXPIRE_MS = 24 * 60 * 60 * 1000
const ORG_CACHE_STORAGE_KEY = APP_CONFIG.storageKeys?.allOrginfo || 'allOrginfo'

export const orgCache = ref({})

function normalizeOrgId(org_id) {
	const safeOrgId = String(org_id || '').trim()
	return safeOrgId.startsWith('org_') ? safeOrgId : ''
}

function saveCache() {
	uni.setStorageSync(ORG_CACHE_STORAGE_KEY, orgCache.value)
}

function isExpired(item) {
	return !item || !item.expireAt || Date.now() >= Number(item.expireAt)
}

function normalizeOrgProfile(data = {}, fallbackOrgId = '') {
	const safeOrgId = normalizeOrgId(data.org_id || fallbackOrgId)
	if (!safeOrgId) {
		return {}
	}
	const avatarSource = String(data.avatar || data.avatar_url || '').trim()
	return {
		...data,
		org_id: safeOrgId,
		org_name: String(data.org_name || '').trim() || '未命名组织',
		avatar: avatarSource,
		avatar_display_url: avatarSource ? getAvatarDisplayUrlSync(avatarSource) : '',
		introduction: String(data.introduction || '').trim(),
		label: Array.isArray(data.label) ? data.label.map(item => String(item || '').trim()).filter(Boolean) : [],
		establishday: String(data.establishday || '').trim(),
		manage_uids: Array.isArray(data.manage_uids) ? data.manage_uids.map(item => String(item || '').trim()).filter(Boolean) : [],
		tag_options: Array.isArray(data.tag_options) ? data.tag_options.map(item => String(item || '').trim()).filter(Boolean) : [],
	}
}

function setCache(org_id, data) {
	const inputOrgId = normalizeOrgId(org_id)
	const normalizedData = normalizeOrgProfile(data, inputOrgId)
	const safeOrgId = normalizeOrgId(inputOrgId || normalizedData.org_id)
	if (!safeOrgId || !normalizedData.org_id) {
		return {}
	}
	orgCache.value = {
		...orgCache.value,
		[safeOrgId]: {
			data: normalizedData,
			expireAt: Date.now() + EXPIRE_MS,
		},
	}
	saveCache()
	if (normalizedData.avatar) {
		warmCachedOrgAvatar(safeOrgId, normalizedData.avatar)
	}
	return normalizedData
}

async function warmCachedOrgAvatar(org_id, avatarSource) {
	const safeOrgId = normalizeOrgId(org_id)
	const safeAvatarSource = String(avatarSource || '').trim()
	if (!safeOrgId || !safeAvatarSource) {
		return
	}
	const avatarDisplayUrl = await cacheAvatarUrl(safeAvatarSource)
	const currentCacheItem = orgCache.value[safeOrgId]
	if (!currentCacheItem?.data || !avatarDisplayUrl || currentCacheItem.data.avatar_display_url === avatarDisplayUrl) {
		return
	}
	orgCache.value = {
		...orgCache.value,
		[safeOrgId]: {
			...currentCacheItem,
			data: {
				...currentCacheItem.data,
				avatar_display_url: avatarDisplayUrl,
			},
		},
	}
	saveCache()
}

export function cacheOrgInfo(org_id, data) {
	return setCache(org_id, data)
}

export function loadOrgCache() {
	const localData = uni.getStorageSync(ORG_CACHE_STORAGE_KEY)
	if (!localData || typeof localData !== 'object') {
		orgCache.value = {}
		return
	}
	const nextCache = {}
	Object.keys(localData).forEach(org_id => {
		const cacheItem = localData[org_id]
		if (isExpired(cacheItem)) {
			return
		}
		const normalizedData = normalizeOrgProfile(cacheItem?.data || {})
		if (!normalizedData.org_id) {
			return
		}
		nextCache[normalizedData.org_id] = {
			...cacheItem,
			data: normalizedData,
		}
		if (normalizedData.avatar) {
			warmCachedOrgAvatar(normalizedData.org_id, normalizedData.avatar)
		}
	})
	orgCache.value = nextCache
	saveCache()
}

export function clearOrgCache() {
	orgCache.value = {}
	uni.removeStorageSync(ORG_CACHE_STORAGE_KEY)
}

export function getCachedOrgInfo(org_id) {
	const safeOrgId = normalizeOrgId(org_id)
	if (!safeOrgId) {
		return {}
	}
	const cacheItem = orgCache.value[safeOrgId]
	if (isExpired(cacheItem)) {
		return {}
	}
	return cacheItem.data || {}
}

export function getCachedOrgList() {
	return Object.keys(orgCache.value).map(org_id => orgCache.value[org_id]?.data || {}).filter(item => item.org_id)
}

export async function getOrgInfo(org_id, forceRefresh = false) {
	const safeOrgId = normalizeOrgId(org_id)
	if (!safeOrgId) {
		return {}
	}
	if (!forceRefresh) {
		const cachedOrgInfo = getCachedOrgInfo(safeOrgId)
		if (cachedOrgInfo.org_id) {
			return cachedOrgInfo
		}
	}
	const response = await httpRequest('/organization/get_org_detail', { org_id: safeOrgId }, { showErrorToast: false })
	if (response?.code !== 200) {
		return {}
	}
	const orgProfile = response.data?.org_profile || response.org_profile || response.data || {}
	return setCache(safeOrgId, orgProfile)
}

loadOrgCache()
