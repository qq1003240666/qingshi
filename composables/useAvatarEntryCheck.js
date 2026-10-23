import { ref } from 'vue'
import { httpRequest } from '@/utils/request'
import { logInfo } from '@/utils/logger'

// 模块级缓存：key = entry|target_uid|org_id，value = { hasAvatar, fetchedAt }
const _cache = new Map()
const CACHE_TTL_MS = 60 * 1000 // 1 分钟

function buildCacheKey(entry, targetUid, orgId = '') {
	return [String(entry || '').trim(), String(targetUid || '').trim(), String(orgId || '').trim()].join('|')
}

/**
 * 检查指定入口下是否存在可用 AI 分身。
 * 用于右键菜单/顶部按钮的"没有则隐藏"逻辑。
 *
 * @param {string} entry   'career' | 'family_tree' | 'org_tree'
 * @param {string} targetUid 目标用户 uid
 * @param {object} [opts]   { orgId: 组织场景必传 }
 * @returns {Promise<boolean>}
 */
export async function checkAvatarEntryAvailable(entry, targetUid, opts = {}) {
	const orgId = String(opts.orgId || '').trim()
	const key = buildCacheKey(entry, targetUid, orgId)
	const cached = _cache.get(key)
	const now = Date.now()
	if (cached && (now - cached.fetchedAt) < CACHE_TTL_MS) {
		return cached.hasAvatar
	}
	if (!entry || !targetUid) return false
	try {
		const params = { entry, target_uid: targetUid }
		if (orgId) params.org_id = orgId
		const resp = await httpRequest('/ai_avatar/visible', params, { method: 'GET', showErrorToast: false })
		const list = (resp && resp.code === 200 && resp.data && Array.isArray(resp.data.avatars)) ? resp.data.avatars : []
		const hasAvatar = list.length > 0
		_cache.set(key, { hasAvatar, fetchedAt: now })
		return hasAvatar
	} catch (e) {
		logInfo('AvatarEntryCheck', 'check available error', e)
		return false
	}
}

/**
 * 响应式版本：用于在组件中用 ref 跟踪是否可见。
 * 调用 check() 触发查询，结果写入 hasAvatar。
 */
export function useAvatarEntryCheck() {
	const hasAvatar = ref(false)
	const loading = ref(false)

	async function check(entry, targetUid, opts = {}) {
		loading.value = true
		try {
			hasAvatar.value = await checkAvatarEntryAvailable(entry, targetUid, opts)
		} finally {
			loading.value = false
		}
	}

	return { hasAvatar, loading, check }
}
