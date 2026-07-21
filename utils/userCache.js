import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from './request'
import { cacheAvatarUrl, getAvatarDisplayUrlSync } from './avatarCache'

const EXPIRE_MS = 24 * 60 * 60 * 1000

export const userCache = ref({})

function normalizeUid(uid) {
	return String(uid || '').trim()
}

function saveCache() {
	uni.setStorageSync(APP_CONFIG.storageKeys.allUserinfo, userCache.value)
}

function isExpired(item) {
	return !item || !item.expireAt || Date.now() >= Number(item.expireAt)
}

function findCachedUserBySelect(selectType, selectValue) {
	const safeSelectType = String(selectType || '').trim()
	const safeSelectValue = String(selectValue || '').trim().toLowerCase()
	if (!safeSelectType || !safeSelectValue) {
		return {}
	}

	const matchedUser = getCachedUserList().find(userItem => {
		if (!userItem?.uid) {
			return false
		}
		if (safeSelectType === 'phone') {
			return String(userItem.phone || '').trim().toLowerCase() === safeSelectValue
		}
		if (safeSelectType === 'nickname') {
			return String(userItem.nickname || '').trim().toLowerCase() === safeSelectValue
		}
		return String(userItem[safeSelectType] || '').trim().toLowerCase() === safeSelectValue
	})

	return matchedUser || {}
}

function setCache(uid, data) {
	const safeUid = normalizeUid(uid || data?.uid)
	if (!safeUid || !data) {
		return {}
	}
	const avatarSource = String(data.avatar || data.avatar_url || '').trim()

	userCache.value = {
		...userCache.value,
		[safeUid]: {
			data: {
				...data,
				avatar_display_url: avatarSource ? getAvatarDisplayUrlSync(avatarSource) : '',
				uid: safeUid
			},
			expireAt: Date.now() + EXPIRE_MS
		}
	}
	saveCache()
	if (avatarSource) {
		warmCachedUserAvatar(safeUid, avatarSource)
	}
	return userCache.value[safeUid].data
}

async function warmCachedUserAvatar(uid, avatarSource) {
	const safeUid = normalizeUid(uid)
	const safeAvatarSource = String(avatarSource || '').trim()
	if (!safeUid || !safeAvatarSource) {
		return
	}
	const avatarDisplayUrl = await cacheAvatarUrl(safeAvatarSource)
	const currentCacheItem = userCache.value[safeUid]
	if (!currentCacheItem?.data || !avatarDisplayUrl || currentCacheItem.data.avatar_display_url === avatarDisplayUrl) {
		return
	}
	userCache.value = {
		...userCache.value,
		[safeUid]: {
			...currentCacheItem,
			data: {
				...currentCacheItem.data,
				avatar_display_url: avatarDisplayUrl
			}
		}
	}
	saveCache()
}

export function cacheUserinfo(uid, data) {
	return setCache(uid, data)
}

export function loadUserCache() {
	const localData = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo)
	if (!localData || typeof localData !== 'object') {
		userCache.value = {}
		return
	}

	const nextCache = {}
	Object.keys(localData).forEach(uid => {
		const cacheItem = localData[uid]
		if (!isExpired(cacheItem)) {
			const cachedData = cacheItem?.data || {}
			const avatarSource = String(cachedData.avatar || cachedData.avatar_url || '').trim()
			nextCache[uid] = {
				...cacheItem,
				data: {
					...cachedData,
					avatar_display_url: avatarSource ? getAvatarDisplayUrlSync(avatarSource) : ''
				}
			}
			if (avatarSource) {
				warmCachedUserAvatar(uid, avatarSource)
			}
		}
	})
	userCache.value = nextCache
	saveCache()
}

export function clearUserCache() {
	userCache.value = {}
	uni.removeStorageSync(APP_CONFIG.storageKeys.allUserinfo)
}

export function getCachedUser(uid) {
	const safeUid = normalizeUid(uid)
	if (!safeUid) {
		return {}
	}

	const cacheItem = userCache.value[safeUid]
	if (isExpired(cacheItem)) {
		return {}
	}
	return cacheItem.data || {}
}

export function getCachedUserList() {
	return Object.keys(userCache.value).map(uid => userCache.value[uid]?.data || {}).filter(item => item.uid)
}

export function searchCachedUsers(keyword = '', options = {}) {
	const safeKeyword = String(keyword || '').trim().toLowerCase()
	const {
		includeMode = 'all',
		excludeUids = []
	} = options
	const excludeUidSet = new Set((Array.isArray(excludeUids) ? excludeUids : []).map(uid => normalizeUid(uid)).filter(Boolean))
	return getCachedUserList().filter(userItem => {
		const targetUid = normalizeUid(userItem.uid)
		if (!targetUid || excludeUidSet.has(targetUid)) {
			return false
		}
		if (includeMode === 'formal' && !targetUid.startsWith('1')) {
			return false
		}
		if (includeMode === 'tmp' && !targetUid.startsWith('2')) {
			return false
		}
		if (!safeKeyword) {
			return true
		}
		const nickname = String(userItem.nickname || '').toLowerCase()
		const phone = String(userItem.phone || '').toLowerCase()
		return targetUid.includes(safeKeyword) || phone.includes(safeKeyword) || nickname.includes(safeKeyword)
	})
}

export async function getUserinfo(uid, forceRefresh = false) {
	const safeUid = normalizeUid(uid)
	if (!safeUid) {
		return {}
	}

	if (!forceRefresh) {
		const cachedUser = getCachedUser(safeUid)
		if (cachedUser.uid) {
			return cachedUser
		}
	}

	const response = await httpRequest('/get_userinfo', {
		select_type: 'uid',
		select_value: safeUid
	}, {
		showErrorToast: false
	})

	if (response.code !== 200) {
		return {}
	}

	const userinfo = response.userinfo || response.data?.userinfo || response.data || {}
	return setCache(safeUid, userinfo)
}

export async function getUserinfoBySelect(selectType, selectValue, forceRefresh = false) {
	const safeSelectType = String(selectType || '').trim()
	const safeSelectValue = String(selectValue || '').trim()
	if (!safeSelectType || !safeSelectValue) {
		return {}
	}
	if (safeSelectType === 'uid') {
		return getUserinfo(safeSelectValue, forceRefresh)
	}
	if (!forceRefresh) {
		const matchedCachedUser = findCachedUserBySelect(safeSelectType, safeSelectValue)
		if (matchedCachedUser?.uid) {
			return matchedCachedUser
		}
	}
	const response = await httpRequest('/get_userinfo', {
		select_type: safeSelectType,
		select_value: safeSelectValue
	}, {
		showErrorToast: false
	})
	if (response.code !== 200) {
		return {}
	}
	const userinfo = response.userinfo || response.data?.userinfo || response.data || {}
	return setCache(userinfo.uid || safeSelectValue, userinfo)
}

loadUserCache()
