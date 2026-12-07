import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from './request'

const EXPIRE_MS = 10 * 60 * 1000

export const DEFAULT_FOLLOW_GROUP_ID = 'default'
export const DEFAULT_FOLLOW_GROUP_NAME = '默认分组'

// 全局关注状态：{ groups: [{group_id, name, is_default, sort}], items: [{target_uid, group_id, remark}], updatedAt }
export const followState = ref({ groups: [], items: [], updatedAt: 0 })

let cacheHydrated = false
let inflightRequest = null

function normalizeUid(uid) {
	return String(uid || '').trim()
}

function normalizeGroup(group = {}) {
	return {
		group_id: String(group.group_id || '').trim(),
		name: String(group.name || '').trim(),
		is_default: Boolean(group.is_default),
		sort: Number(group.sort || 0)
	}
}

function normalizeItem(item = {}) {
	return {
		target_uid: normalizeUid(item.target_uid),
		group_id: String(item.group_id || '').trim() || DEFAULT_FOLLOW_GROUP_ID,
		remark: String(item.remark || '').trim(),
		created_at: String(item.created_at || '').trim(),
		updated_at: String(item.updated_at || '').trim()
	}
}

function saveCache() {
	uni.setStorageSync(APP_CONFIG.storageKeys.userFollow, {
		groups: followState.value.groups,
		items: followState.value.items,
		updatedAt: followState.value.updatedAt
	})
}

function hydrateCache() {
	if (cacheHydrated) {
		return
	}
	cacheHydrated = true
	const localData = uni.getStorageSync(APP_CONFIG.storageKeys.userFollow)
	if (!localData || typeof localData !== 'object') {
		return
	}
	followState.value = {
		groups: Array.isArray(localData.groups) ? localData.groups.map(normalizeGroup).filter(group => group.group_id) : [],
		items: Array.isArray(localData.items) ? localData.items.map(normalizeItem).filter(item => item.target_uid) : [],
		updatedAt: Number(localData.updatedAt || 0)
	}
}

function isCacheFresh() {
	const updatedAt = Number(followState.value.updatedAt || 0)
	return updatedAt > 0 && Date.now() - updatedAt < EXPIRE_MS
}

async function fetchFollowList() {
	if (inflightRequest) {
		return inflightRequest
	}
	inflightRequest = (async () => {
		const response = await httpRequest('/follow/list', {}, { showErrorToast: false }).catch(() => null)
		if (response?.code !== 200) {
			return followState.value
		}
		const data = response.data || {}
		followState.value = {
			groups: Array.isArray(data.groups) ? data.groups.map(normalizeGroup).filter(group => group.group_id) : [],
			items: Array.isArray(data.items) ? data.items.map(normalizeItem).filter(item => item.target_uid) : [],
			updatedAt: Date.now()
		}
		saveCache()
		return followState.value
	})()
	try {
		return await inflightRequest
	} finally {
		inflightRequest = null
	}
}

/**
 * 载入关注列表（默认 10 分钟内直接用本地缓存，force=true 强制拉后端）
 * @returns {Promise<{groups: Array, items: Array, updatedAt: number}>}
 */
export function loadFollowCache(force = false) {
	hydrateCache()
	if (!force && isCacheFresh()) {
		return Promise.resolve(followState.value)
	}
	return fetchFollowList()
}

export function clearFollowCache() {
	cacheHydrated = true
	followState.value = { groups: [], items: [], updatedAt: 0 }
	uni.removeStorageSync(APP_CONFIG.storageKeys.userFollow)
}

export function getFollowedUidSet() {
	hydrateCache()
	return new Set(followState.value.items.map(item => normalizeUid(item.target_uid)).filter(Boolean))
}

export function getFollowItem(uid) {
	hydrateCache()
	const safeUid = normalizeUid(uid)
	if (!safeUid) {
		return null
	}
	return followState.value.items.find(item => item.target_uid === safeUid) || null
}

export function isFollowing(uid) {
	return Boolean(getFollowItem(uid))
}

export function getFollowGroups() {
	hydrateCache()
	return followState.value.groups
}

export function getFollowGroupName(groupId) {
	const safeGroupId = String(groupId || '').trim()
	const group = followState.value.groups.find(item => item.group_id === safeGroupId)
	return group?.name || DEFAULT_FOLLOW_GROUP_NAME
}

async function runMutation(api, payload, successMessage) {
	const response = await httpRequest(api, payload || {}, { showErrorToast: false }).catch(() => null)
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
		return { success: false, response }
	}
	await loadFollowCache(true)
	if (successMessage) {
		uni.showToast({ title: successMessage, icon: 'success' })
	}
	return { success: true, response }
}

export function addFollow(targetUid, groupId = DEFAULT_FOLLOW_GROUP_ID, remark = '') {
	return runMutation('/follow/add', {
		target_uid: normalizeUid(targetUid),
		group_id: groupId || DEFAULT_FOLLOW_GROUP_ID,
		remark: String(remark || '').trim()
	}, '收藏成功')
}

export function updateFollow(targetUid, groupId, remark) {
	const payload = { target_uid: normalizeUid(targetUid) }
	if (groupId) {
		payload.group_id = groupId
	}
	if (remark !== undefined) {
		payload.remark = String(remark || '').trim()
	}
	return runMutation('/follow/update', payload, '已更新收藏')
}

export function removeFollow(targetUid) {
	return runMutation('/follow/remove', { target_uid: normalizeUid(targetUid) }, '已取消关注')
}

export function createFollowGroup(name) {
	return runMutation('/follow/group/create', { name: String(name || '').trim() }, '分组已创建')
}

export function renameFollowGroup(groupId, name) {
	return runMutation('/follow/group/rename', {
		group_id: String(groupId || '').trim(),
		name: String(name || '').trim()
	}, '分组已重命名')
}

export function removeFollowGroup(groupId) {
	return runMutation('/follow/group/remove', { group_id: String(groupId || '').trim() }, '分组已删除')
}

hydrateCache()
