import { getCachedUser, getUserinfo } from './userCache'
import { getCachedOrgInfo, getOrgInfo } from './orgCache'

// 组织 uid 统一以 org_ 前缀标识，其余按用户 uid 处理
export function isProfileOrgUid(uid) {
	return String(uid || '').trim().startsWith('org_')
}

function buildProfileCard(uid, source = {}, isOrg = false) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	return {
		uid: safeUid,
		nickname: isOrg
			? (String(source.org_name || '').trim() || '未命名组织')
			: String(source.nickname || '').trim(),
		avatar: String(source.avatar_display_url || source.avatar || '').trim(),
		is_org: isOrg
	}
}

// 读缓存：按 uid 前缀分别读用户 / 组织缓存，统一返回 { uid, nickname, avatar, is_org }
export function getCachedProfileCard(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	if (isProfileOrgUid(safeUid)) {
		const orgInfo = getCachedOrgInfo(safeUid) || {}
		return orgInfo.org_id ? buildProfileCard(safeUid, orgInfo, true) : {}
	}
	const userinfo = getCachedUser(safeUid) || {}
	return userinfo.uid ? buildProfileCard(safeUid, userinfo, false) : {}
}

// 拉取：按 uid 前缀走对应接口（org_ → 组织详情，其余 → 用户信息）
export async function getProfileCard(uid, forceRefresh = false) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	if (isProfileOrgUid(safeUid)) {
		const orgInfo = await getOrgInfo(safeUid, forceRefresh).catch(() => null)
		return orgInfo?.org_id ? buildProfileCard(safeUid, orgInfo, true) : {}
	}
	const userinfo = await getUserinfo(safeUid, forceRefresh).catch(() => null)
	return userinfo?.uid ? buildProfileCard(safeUid, userinfo, false) : {}
}

// 批量补齐：只拉本地缓存里缺失的 uid，避免重复请求
export async function preloadProfileCards(uidList = []) {
	const missingUids = [...new Set((Array.isArray(uidList) ? uidList : []).map(uid => String(uid || '').trim()).filter(Boolean))]
		.filter(uid => !getCachedProfileCard(uid).uid)
	await Promise.all(missingUids.map(uid => getProfileCard(uid)))
}
