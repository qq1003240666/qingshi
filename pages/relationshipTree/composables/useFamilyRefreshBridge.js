/**
 * 族谱树跨页面通信桥
 *
 * 职责：
 * 1. 提供统一的事件名 FAMILY_TREE_REFRESH_EVENT
 * 2. 规范化前端动作（uid + direction）
 * 3. 绑定/解绑事件监听
 *
 * 使用场景：
 * - 添加/删除家庭成员审批通过后，后端返回 frontend_action
 * - 通过 emitFamilyTreeRefresh 广播事件
 * - 族谱页面通过 bindFamilyTreeRefresh 监听，刷新对应卡片的展开状态
 */
import { FAMILY_TREE_REFRESH_EVENT } from '../constants'

/**
 * 规范化前端动作
 * @param {Object} frontendAction - 后端返回的 {type, uid, direction}
 * @returns {{uid: string, direction: 'parent'|'child'} | null}
 */
export function normalizeFamilyTreeRefreshAction(frontendAction = {}) {
	if (!frontendAction || typeof frontendAction !== 'object') {
		return null
	}
	const uid = String(frontendAction.uid || '').trim()
	const direction = String(frontendAction.direction || '').trim()
	if (!uid || !['parent', 'child'].includes(direction)) {
		return null
	}
	return { uid, direction }
}

/**
 * 广播族谱刷新事件
 * @param {Object} frontendAction - 后端返回的前端动作
 * @returns {boolean} 是否成功广播
 */
export function emitFamilyTreeRefresh(frontendAction = {}) {
	const normalizedAction = normalizeFamilyTreeRefreshAction(frontendAction)
	if (!normalizedAction) {
		return false
	}
	uni.$emit(FAMILY_TREE_REFRESH_EVENT, normalizedAction)
	return true
}

/**
 * 绑定族谱刷新事件
 * @param {Function} handler - 处理函数，接收 {uid, direction}
 */
export function bindFamilyTreeRefresh(handler) {
	if (typeof handler !== 'function') {
		return
	}
	uni.$off(FAMILY_TREE_REFRESH_EVENT, handler)
	uni.$on(FAMILY_TREE_REFRESH_EVENT, handler)
}

/**
 * 解绑族谱刷新事件
 * @param {Function} handler - 之前绑定的处理函数
 */
export function unbindFamilyTreeRefresh(handler) {
	if (typeof handler !== 'function') {
		return
	}
	uni.$off(FAMILY_TREE_REFRESH_EVENT, handler)
}
