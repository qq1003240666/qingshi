// 个人主页分包共享工具：状态映射、时间与大小格式化
export const HOMEPAGE_STATUS_MAP = {
	draft: { text: '待解压', color: '#8a7868', bg: 'rgba(138, 120, 104, 0.14)' },
	unpacking: { text: '解压中', color: '#aa6c38', bg: 'rgba(170, 108, 56, 0.14)' },
	pending_review: { text: '待审核', color: '#9a6b1f', bg: 'rgba(154, 107, 31, 0.14)' },
	active: { text: '已发布', color: '#2f7c58', bg: 'rgba(47, 124, 88, 0.14)' },
	rejected: { text: '已拒绝', color: '#b0413e', bg: 'rgba(176, 65, 62, 0.14)' },
	failed: { text: '处理失败', color: '#b0413e', bg: 'rgba(176, 65, 62, 0.14)' },
	offline: { text: '已下架', color: '#6b6055', bg: 'rgba(107, 96, 85, 0.14)' }
}

export function getHomepageStatus(status) {
	const safeStatus = String(status || '').trim()
	return HOMEPAGE_STATUS_MAP[safeStatus] || { text: safeStatus || '未知', color: '#8a7868', bg: 'rgba(138, 120, 104, 0.14)' }
}

// 重新发布时待审新版本的 release_status 映射（仅用于已发布主页上的版本提示）
export const HOMEPAGE_RELEASE_STATUS_MAP = {
	draft: { text: '新版本已提交', color: '#aa6c38', bg: 'rgba(170, 108, 56, 0.14)' },
	unpacking: { text: '新版本处理中', color: '#aa6c38', bg: 'rgba(170, 108, 56, 0.14)' },
	pending_review: { text: '新版本待审核', color: '#9a6b1f', bg: 'rgba(154, 107, 31, 0.14)' },
	failed: { text: '新版本处理失败', color: '#b0413e', bg: 'rgba(176, 65, 62, 0.14)' },
	rejected: { text: '新版本未通过', color: '#b0413e', bg: 'rgba(176, 65, 62, 0.14)' }
}

export function getHomepageReleaseStatus(releaseStatus) {
	const safeStatus = String(releaseStatus || '').trim()
	if (!safeStatus) return null
	return HOMEPAGE_RELEASE_STATUS_MAP[safeStatus] || { text: safeStatus, color: '#8a7868', bg: 'rgba(138, 120, 104, 0.14)' }
}

// 审核留痕动作中文映射（后端写入英文动作码，前端只展示中文）
export const HOMEPAGE_AUDIT_ACTION_MAP = {
	submit: '提交审核',
	resubmit: '提交新版本',
	review_pass: '审核通过',
	review_reject: '审核拒绝',
	offline: '下架'
}

export function getAuditActionText(action) {
	return HOMEPAGE_AUDIT_ACTION_MAP[String(action || '').trim()] || '状态变更'
}

export function formatDateTime(value) {
	const safeValue = String(value || '').trim()
	if (!safeValue) return '--'
	const normalizedText = safeValue.replace(/-/g, '/')
	const date = new Date(normalizedText)
	if (Number.isNaN(date.getTime())) return safeValue
	const year = date.getFullYear()
	const month = String(date.getMonth() + 1).padStart(2, '0')
	const day = String(date.getDate()).padStart(2, '0')
	const hour = String(date.getHours()).padStart(2, '0')
	const minute = String(date.getMinutes()).padStart(2, '0')
	return `${year}-${month}-${day} ${hour}:${minute}`
}

export function formatSizeText(size) {
	const safeSize = Number(size || 0)
	if (safeSize <= 0) return '0B'
	if (safeSize >= 1024 * 1024 * 1024) return `${(safeSize / (1024 * 1024 * 1024)).toFixed(1)}GB`
	if (safeSize >= 1024 * 1024) return `${(safeSize / (1024 * 1024)).toFixed(1)}MB`
	if (safeSize >= 1024) return `${Math.ceil(safeSize / 1024)}KB`
	return `${safeSize}B`
}
