import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from './request'

const UNREAD_MESSAGE_COUNT_KEY = APP_CONFIG.storageKeys?.unreadMessageCount || 'unreadMessageCount'
const AI_CHAT_HISTORY_KEY = 'aiChatHistory'
const AI_TABBAR_INDEX = 2
const TABBAR_ROUTE_SET = new Set([
	'pages/career/career',
	'pages/relationshipTree/relationshipTree',
	'pages/ai/ai',
	'pages/discover/discover',
	'pages/profile/profile',
])

export const unreadMessageCount = ref(0)

export function syncUnreadMessageCountToTabBarBadge(count = unreadMessageCount.value) {
	const safeCount = Number.isFinite(Number(count)) ? Math.max(0, Number(count)) : 0
	const pageList = typeof getCurrentPages === 'function' ? getCurrentPages() : []
	const currentPage = Array.isArray(pageList) && pageList.length ? pageList[pageList.length - 1] : null
	const currentRoute = String(currentPage?.route || '').trim()
	if (!TABBAR_ROUTE_SET.has(currentRoute)) {
		return
	}
	try {
		if (safeCount > 0) {
			uni.setTabBarBadge({
				index: AI_TABBAR_INDEX,
				text: safeCount > 99 ? '99+' : String(safeCount),
			})
			return
		}
		uni.removeTabBarBadge({ index: AI_TABBAR_INDEX })
	} catch (e) {}
}

function buildUnreadReminderMessage(count = 0) {
	return {
		id: 'unread-reminder-message',
		role: 'ai',
		content: `您有 ${count} 条未读消息，需要查收哦。`,
		action: {
			type: 'navigate',
			path: '/pages/message/message',
			label: '前往消息中心',
		},
		isUnreadReminder: true,
	}
}

function syncUnreadReminderToAiHistory(count = 0) {
	let historyList = []
	try {
		const saved = uni.getStorageSync(AI_CHAT_HISTORY_KEY)
		const parsed = saved ? JSON.parse(saved) : []
		historyList = Array.isArray(parsed) ? [...parsed] : []
	} catch (e) {
		historyList = []
	}
	const lastItem = historyList.length ? historyList[historyList.length - 1] : null
	const lastIsUnreadReminder = !!lastItem?.isUnreadReminder
	if (Number(count || 0) > 0) {
		const nextReminderMessage = buildUnreadReminderMessage(Number(count || 0))
		if (lastIsUnreadReminder) {
			historyList[historyList.length - 1] = {
				...lastItem,
				...nextReminderMessage,
			}
		} else {
			historyList = historyList.filter(item => !item?.isUnreadReminder)
			historyList.push(nextReminderMessage)
		}
	} else if (lastIsUnreadReminder) {
		historyList.pop()
	} else {
		historyList = historyList.filter(item => !item?.isUnreadReminder)
	}
	try {
		uni.setStorageSync(AI_CHAT_HISTORY_KEY, JSON.stringify(historyList.slice(-10)))
	} catch (e) {}
}

export function loadUnreadMessageCount() {
	const cachedCount = Number(uni.getStorageSync(UNREAD_MESSAGE_COUNT_KEY) || 0)
	unreadMessageCount.value = Number.isFinite(cachedCount) ? Math.max(0, cachedCount) : 0
	return unreadMessageCount.value
}

export function setUnreadMessageCount(count = 0) {
	const safeCount = Number.isFinite(Number(count)) ? Math.max(0, Number(count)) : 0
	unreadMessageCount.value = safeCount
	uni.setStorageSync(UNREAD_MESSAGE_COUNT_KEY, safeCount)
	syncUnreadReminderToAiHistory(safeCount)
	return safeCount
}

export function clearUnreadMessageCount() {
	unreadMessageCount.value = 0
	uni.removeStorageSync(UNREAD_MESSAGE_COUNT_KEY)
	syncUnreadReminderToAiHistory(0)
}

export async function refreshUnreadMessageCount() {
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!myUid) {
		clearUnreadMessageCount()
		return 0
	}
	const response = await httpRequest('/get_unread_message_count', {}, { showErrorToast: false })
	if (response?.code !== 200) {
		return unreadMessageCount.value
	}
	return setUnreadMessageCount(response.data?.unread_count || 0)
}

loadUnreadMessageCount()
