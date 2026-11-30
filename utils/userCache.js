import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from './request'
import { cacheAvatarUrl, getAvatarDisplayUrlSync } from './avatarCache'

const EXPIRE_MS = 24 * 60 * 60 * 1000
// 同一 uid 的 /get_userinfo 进行中请求共享，避免多个页面/列表同时命中同一用户时重复请求
const inflightUserinfoRequests = new Map()
// allUserinfo 是否已从 storage 载入内存
let cacheHydrated = false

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
	// 先确保已载入已有缓存，否则会把 allUserinfo 其他用户覆盖掉
	ensureUserCacheLoaded()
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

export function loadUserCache(options = {}) {
	const { warmAvatars = true } = options
	cacheHydrated = true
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
			if (warmAvatars && avatarSource) {
				warmCachedUserAvatar(uid, avatarSource)
			}
		}
	})
	userCache.value = nextCache
	saveCache()
}

// 惰性加载一次 allUserinfo 到内存：未加载就直接读写内存缓存会查不到数据，
// 并会在 setCache 时用空对象覆盖整个 storage
function ensureUserCacheLoaded() {
	if (cacheHydrated) {
		return
	}
	loadUserCache({ warmAvatars: false })
}

export function clearUserCache() {
	cacheHydrated = true
	userCache.value = {}
	uni.removeStorageSync(APP_CONFIG.storageKeys.allUserinfo)
}

export function getCachedUser(uid) {
	const safeUid = normalizeUid(uid)
	if (!safeUid) {
		return {}
	}
	ensureUserCacheLoaded()

	const cacheItem = userCache.value[safeUid]
	if (isExpired(cacheItem)) {
		return {}
	}
	return cacheItem.data || {}
}

export function getCachedUserList() {
	ensureUserCacheLoaded()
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
	ensureUserCacheLoaded()

	if (!forceRefresh) {
		const cachedUser = getCachedUser(safeUid)
		if (cachedUser.uid) {
			return cachedUser
		}
	}

	if (!forceRefresh) {
		const inflight = inflightUserinfoRequests.get(safeUid)
		if (inflight) {
			return inflight
		}
	}

	const requestTask = (async () => {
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
	})()

	if (!forceRefresh) {
		inflightUserinfoRequests.set(safeUid, requestTask)
	}

	try {
		return await requestTask
	} finally {
		inflightUserinfoRequests.delete(safeUid)
	}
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

// 单次批量上限，和后端 /get_userinfos 保持一致
const USERINFO_BATCH_SIZE = 100

/**
 * 批量查用户资料，自动走缓存，缺失的一次性打后端。
 *
 * 设计目的：列表页拿到 uid 数组后不应该 N 次并发 /get_userinfo（容易撞 429），
 * 统一走 /get_userinfos 一次拿齐，再逐个塞进 userCache。
 *
 * @param {string[]} uids - 要查的 uid 列表
 * @returns {Promise<Record<string, object>>} { [uid]: userinfo }，查不到的 uid 值为空对象 {}
 */
export async function getUserinfos(uids = []) {
	const safeUids = [...new Set((Array.isArray(uids) ? uids : []).map(uid => normalizeUid(uid)).filter(Boolean))]
	if (!safeUids.length) {
		return {}
	}
	ensureUserCacheLoaded()

	// 先从缓存里拿，已命中的不再请求
	const resultMap = {}
	const missingUids = []
	for (const uid of safeUids) {
		const cached = getCachedUser(uid)
		if (cached?.uid) {
			resultMap[uid] = cached
		} else {
			missingUids.push(uid)
		}
	}
	if (!missingUids.length) {
		return resultMap
	}

	// 已在请求中的 uid（来自其他并发的 getUserinfo / getUserinfos）共享，不重复打
	const uniqueMissing = []
	for (const uid of missingUids) {
		if (inflightUserinfoRequests.has(uid)) continue
		uniqueMissing.push(uid)
	}
	if (!uniqueMissing.length) {
		// 全在请求中，挂在最早的那批上
		const earliest = inflightUserinfoRequests.get(missingUids[0])
		if (earliest) await earliest
		for (const uid of missingUids) {
			resultMap[uid] = getCachedUser(uid)
		}
		return resultMap
	}

	// 分批请求，每批最多 USERINFO_BATCH_SIZE
	const chunks = []
	for (let i = 0; i < uniqueMissing.length; i += USERINFO_BATCH_SIZE) {
		chunks.push(uniqueMissing.slice(i, i + USERINFO_BATCH_SIZE))
	}
	for (const chunk of chunks) {
		const batchTask = (async () => {
			const response = await httpRequest('/get_userinfos', {
				uids: chunk,
			}, {
				showErrorToast: false,
			})
			const items = response?.code === 200 && Array.isArray(response?.data?.items)
				? response.data.items
				: []
			for (const item of items) {
				if (!item || item._missing) continue
				const safeUid = normalizeUid(item.uid)
				if (!safeUid) continue
				setCache(safeUid, item)
				resultMap[safeUid] = getCachedUser(safeUid)
			}
			// 本次请求失败或用户不存在的 uid，也给一个占位让调用方拿到结果（空对象）
			for (const uid of chunk) {
				if (!resultMap[uid]) {
					resultMap[uid] = {}
				}
			}
		})()

		chunk.forEach(uid => inflightUserinfoRequests.set(uid, batchTask))
		try {
			await batchTask
		} finally {
			chunk.forEach(uid => inflightUserinfoRequests.delete(uid))
		}
	}
	return resultMap
}

loadUserCache()
