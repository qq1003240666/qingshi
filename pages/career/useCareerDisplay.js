import { formatHistoryDate } from '@/utils/historyDate'

const RECORD_ICON = '/static/icons/journal.png'

export const CAREER_EVENT_TAG_OPTIONS = [
	// 记录类
	{ value: 'record', label: '记录', icon: RECORD_ICON },
	// 情感类
	{ value: 'happy', label: '开心', icon: '/static/event/开心.png' },
	{ value: 'sad', label: '伤心', icon: '/static/event/伤心.png' },
	{ value: 'memory', label: '回忆', icon: '/static/event/回忆.png' },
	{ value: 'memorial', label: '纪念', icon: '/static/event/纪念.png' },
	{ value: 'love', label: '爱情', icon: '/static/event/爱情.png' },
	// 人际类
	{ value: 'birthday', label: '生日', icon: '/static/event/生日.png' },
	{ value: 'family', label: '家庭', icon: '/static/event/日常.png' },
	{ value: 'friend', label: '朋友', icon: '/static/event/朋友.png' },
	{ value: 'party', label: '聚会', icon: '/static/event/聚会.png' },
	{ value: 'festival', label: '节日', icon: '/static/event/节日.png' },
	// 工作/学习/成长/转折类
	{ value: 'work', label: '工作', icon: '/static/event/工作.png' },
	{ value: 'study', label: '学习', icon: '/static/event/学习.png' },
	{ value: 'growth', label: '成长', icon: '/static/event/成长.png' },
	{ value: 'achievement', label: '成就', icon: '/static/event/成就.png' },
	{ value: 'challenge', label: '挑战', icon: '/static/event/挑战.png' },
	{ value: 'turning_point', label: '转折', icon: '/static/event/转折.png' },
	// 思考/总结类
	{ value: 'idea', label: '想法', icon: '/static/event/想法.png' },
	{ value: 'summary', label: '总结', icon: '/static/event/总结.png' },
	// 生活体验类
	{ value: 'travel', label: '旅行', icon: '/static/event/旅游.png' },
	{ value: 'scenery', label: '风景', icon: '/static/event/风景.png' },
	{ value: 'food', label: '美食', icon: '/static/event/美食.png' },
	{ value: 'hobby', label: '爱好', icon: '/static/event/爱好.png' },
	// 财务类
	{ value: 'spending', label: '消费', icon: '/static/event/消费.png' },
	{ value: 'savings', label: '储蓄', icon: '/static/event/储蓄.png' }
]

export const CAREER_EVENT_TYPE_OPTIONS = CAREER_EVENT_TAG_OPTIONS

const TAG_THEME_MAP = {
	record: { primary: '#6f8f52', softBg: 'rgba(111, 143, 82, 0.14)', border: 'rgba(111, 143, 82, 0.26)', text: '#567038', glow: 'rgba(111, 143, 82, 0.24)' },
	birthday: { primary: '#d97a5f', softBg: 'rgba(217, 122, 95, 0.14)', border: 'rgba(217, 122, 95, 0.24)', text: '#b55f46', glow: 'rgba(217, 122, 95, 0.24)' },
	happy: { primary: '#d26a87', softBg: 'rgba(210, 106, 135, 0.14)', border: 'rgba(210, 106, 135, 0.24)', text: '#ad4e69', glow: 'rgba(210, 106, 135, 0.24)' },
	friend: { primary: '#b97a54', softBg: 'rgba(185, 122, 84, 0.14)', border: 'rgba(185, 122, 84, 0.24)', text: '#925b39', glow: 'rgba(185, 122, 84, 0.24)' },
	party: { primary: '#c86a5b', softBg: 'rgba(200, 106, 91, 0.14)', border: 'rgba(200, 106, 91, 0.24)', text: '#a24c3f', glow: 'rgba(200, 106, 91, 0.24)' },
	festival: { primary: '#cf7e45', softBg: 'rgba(207, 126, 69, 0.14)', border: 'rgba(207, 126, 69, 0.24)', text: '#a55f2e', glow: 'rgba(207, 126, 69, 0.24)' },
	work: { primary: '#5476b9', softBg: 'rgba(84, 118, 185, 0.14)', border: 'rgba(84, 118, 185, 0.24)', text: '#3f5f9b', glow: 'rgba(84, 118, 185, 0.24)' },
	study: { primary: '#4b9a78', softBg: 'rgba(75, 154, 120, 0.14)', border: 'rgba(75, 154, 120, 0.24)', text: '#34785a', glow: 'rgba(75, 154, 120, 0.24)' },
	summary: { primary: '#8f6bb0', softBg: 'rgba(143, 107, 176, 0.14)', border: 'rgba(143, 107, 176, 0.24)', text: '#6f5190', glow: 'rgba(143, 107, 176, 0.24)' },
	idea: { primary: '#4f7fd2', softBg: 'rgba(79, 127, 210, 0.14)', border: 'rgba(79, 127, 210, 0.24)', text: '#355ea7', glow: 'rgba(79, 127, 210, 0.24)' },
	growth: { primary: '#c3922f', softBg: 'rgba(195, 146, 47, 0.14)', border: 'rgba(195, 146, 47, 0.24)', text: '#9a6f18', glow: 'rgba(195, 146, 47, 0.24)' },
	family: { primary: '#8a6d3b', softBg: 'rgba(138, 109, 59, 0.14)', border: 'rgba(138, 109, 59, 0.24)', text: '#6e5428', glow: 'rgba(138, 109, 59, 0.24)' },
	food: { primary: '#cf8640', softBg: 'rgba(207, 134, 64, 0.14)', border: 'rgba(207, 134, 64, 0.24)', text: '#a36427', glow: 'rgba(207, 134, 64, 0.24)' },
	travel: { primary: '#4a8ca5', softBg: 'rgba(74, 140, 165, 0.14)', border: 'rgba(74, 140, 165, 0.24)', text: '#2f6f87', glow: 'rgba(74, 140, 165, 0.24)' },
	scenery: { primary: '#5e9d8d', softBg: 'rgba(94, 157, 141, 0.14)', border: 'rgba(94, 157, 141, 0.24)', text: '#407668', glow: 'rgba(94, 157, 141, 0.24)' },
	achievement: { primary: '#7b5a94', softBg: 'rgba(123, 90, 148, 0.14)', border: 'rgba(123, 90, 148, 0.24)', text: '#5f4575', glow: 'rgba(123, 90, 148, 0.24)' },
	challenge: { primary: '#b85c4d', softBg: 'rgba(184, 92, 77, 0.14)', border: 'rgba(184, 92, 77, 0.24)', text: '#954437', glow: 'rgba(184, 92, 77, 0.24)' },
	memorial: { primary: '#977457', softBg: 'rgba(151, 116, 87, 0.14)', border: 'rgba(151, 116, 87, 0.24)', text: '#765740', glow: 'rgba(151, 116, 87, 0.24)' },
	photo: { primary: '#75869b', softBg: 'rgba(117, 134, 155, 0.14)', border: 'rgba(117, 134, 155, 0.24)', text: '#58687c', glow: 'rgba(117, 134, 155, 0.24)' },
	memory: { primary: '#8f6f52', softBg: 'rgba(143, 111, 82, 0.14)', border: 'rgba(143, 111, 82, 0.24)', text: '#6f543c', glow: 'rgba(143, 111, 82, 0.24)' },
	sad: { primary: '#667a9f', softBg: 'rgba(102, 122, 159, 0.14)', border: 'rgba(102, 122, 159, 0.24)', text: '#4d607f', glow: 'rgba(102, 122, 159, 0.24)' },
	love: { primary: '#d4556e', softBg: 'rgba(212, 85, 110, 0.14)', border: 'rgba(212, 85, 110, 0.24)', text: '#b33e55', glow: 'rgba(212, 85, 110, 0.24)' },
	turning_point: { primary: '#6b5daa', softBg: 'rgba(107, 93, 170, 0.14)', border: 'rgba(107, 93, 170, 0.24)', text: '#4f4288', glow: 'rgba(107, 93, 170, 0.24)' },
	spending: { primary: '#d4983a', softBg: 'rgba(212, 152, 58, 0.14)', border: 'rgba(212, 152, 58, 0.24)', text: '#aa7327', glow: 'rgba(212, 152, 58, 0.24)' },
	savings: { primary: '#3a9d7c', softBg: 'rgba(58, 157, 124, 0.14)', border: 'rgba(58, 157, 124, 0.24)', text: '#267a5c', glow: 'rgba(58, 157, 124, 0.24)' },
	hobby: { primary: '#c47a8a', softBg: 'rgba(196, 122, 138, 0.14)', border: 'rgba(196, 122, 138, 0.24)', text: '#9e5a6a', glow: 'rgba(196, 122, 138, 0.24)' }
}

export function getCareerTagLabel(tag) {
	return CAREER_EVENT_TAG_OPTIONS.find(item => item.value === tag)?.label || '记录'
}

export function getCareerLabelText(tag) {
	return getCareerTagLabel(tag)
}

export function getCareerTagIcon(tag) {
	return CAREER_EVENT_TAG_OPTIONS.find(item => item.value === tag)?.icon || RECORD_ICON
}

export function getCareerLabelIcon(tag) {
	return getCareerTagIcon(tag)
}

export function getCareerTagColor(tag) {
	return (TAG_THEME_MAP[tag] || TAG_THEME_MAP.record).primary
}

export function getCareerLabelTheme(tag) {
	return TAG_THEME_MAP[tag] || TAG_THEME_MAP.record
}

// 将半透明的标签底色与时间轴卡片底色混合，得到不透明的等效色（用于时间轴节点图标底）
function blendOpaqueColor(colorText, baseColor = [255, 251, 244]) {
	const match = String(colorText || '').match(/rgba?\(([^)]+)\)/i)
	if (!match) {
		return colorText
	}
	const parts = match[1].split(',').map((item) => Number(item.trim()))
	if (parts.length < 3) {
		return colorText
	}
	const alpha = parts.length >= 4 ? Math.min(Math.max(parts[3], 0), 1) : 1
	const red = Math.round(parts[0] * alpha + baseColor[0] * (1 - alpha))
	const green = Math.round(parts[1] * alpha + baseColor[1] * (1 - alpha))
	const blue = Math.round(parts[2] * alpha + baseColor[2] * (1 - alpha))
	return `rgb(${red}, ${green}, ${blue})`
}

export function getCareerLabelOpaqueBg(tag) {
	return blendOpaqueColor(getCareerLabelTheme(tag).softBg)
}

export function getCareerPhaseColor(phaseItem = {}) {
	const tag = String(phaseItem?.label || phaseItem?.event_tag || 'record').trim() || 'record'
	return getCareerLabelTheme(tag).primary
}

export function getCareerVisibilityText(visibility) {
	if (visibility === 'selected') {
		return '指定人可见'
	}
	if (visibility === 'private') {
		return '仅自己可见'
	}
	return '所有人可见'
}

// 年份展示：负数（公元前）统一显示为“公元前551”，正数显示“551”
export function formatCareerYear(year) {
	const numericYear = Number(year)
	if (!Number.isFinite(numericYear) || numericYear === 0) {
		return '未设置'
	}
	return numericYear < 0 ? `公元前${-numericYear}` : `${numericYear}`
}

export function formatCareerDate(dateText = '') {
	return formatHistoryDate(dateText)
}

export function formatCareerDateRange(startDate = '', endDate = '', isStage = false) {
	const startText = formatCareerDate(startDate)
	if (!isStage || !endDate) return startText
	return `${startText} - ${formatCareerDate(endDate)}`
}

export function normalizeCareerMediaList(mediaList = []) {
	return Array.isArray(mediaList)
		? mediaList.map(item => {
			if (!item || typeof item !== 'object') return null
			const url = String(item.url || '').trim()
			if (!url) return null
			const contentType = String(item.content_type || '').trim().toLowerCase()
			return {
				upload_file_id: String(item.upload_file_id || '').trim(),
				url,
				content_type: contentType,
				media_type: contentType.startsWith('video/') ? 'video' : 'image'
			}
		}).filter(Boolean)
		: []
}
