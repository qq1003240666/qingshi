/**
 * 通用格式化工具函数（从多个页面重复实现中抽取）
 */

/**
 * 将字节数格式化为 KB/MB 字符串
 * @param {number} size 字节数
 * @returns {string}
 */
export function formatFileSize(size) {
	if (!size) return '0B'
	const kb = size / 1024
	if (kb < 1024) return kb.toFixed(1) + 'KB'
	return (kb / 1024).toFixed(2) + 'MB'
}

/**
 * 截取日期字符串的 YYYY-MM-DD 部分（长度 10）
 * @param {string} dateStr
 * @returns {string}
 */
export function formatDate(dateStr) {
	if (!dateStr) return ''
	return String(dateStr).slice(0, 10)
}

/**
 * 截取日期时间字符串的 YYYY-MM-DD HH:MM 部分（长度 16）
 * @param {string} dateValue
 * @returns {string}
 */
export function formatDateTime(dateValue) {
	if (!dateValue) return ''
	return String(dateValue).slice(0, 16)
}
