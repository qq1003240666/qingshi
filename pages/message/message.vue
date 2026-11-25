<template>
	<view class="qs-page message-page">
		<h5-back-btn />
		<view class="qs-panel hero-panel">
			<text class="hero-kicker">MESSAGE CENTER</text>
			<text class="qs-title">消息中心</text>
			<text class="qs-subtitle">在这里查看审批、邀请和系统通知。</text>
		</view>

		<scroll-view class="tab-scroll" scroll-x show-scrollbar="false">
			<view class="tab-list">
				<view
					v-for="tabItem in tabList"
					:key="tabItem.value"
					class="tab-chip"
					:class="{ 'tab-chip-active': activeTab === tabItem.value }"
					@click="switchTab(tabItem.value)"
				>
					<text class="tab-chip-text">{{ tabItem.label }}</text>
					<view v-if="getTabUnreadCount(tabItem.value) > 0" class="tab-badge">
						<text class="tab-badge-text">{{ getTabUnreadCount(tabItem.value) }}</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<scroll-view
			class="message-scroll"
			scroll-y
			show-scrollbar="false"
			:scroll-top="currentScrollTop"
			@scroll="handleMessageScroll"
			@scrolltolower="handleScrollToLower"
			lower-threshold="120"
		>
			<view v-if="loading && !messageList.length" class="qs-panel status-card">
				<text class="status-text">正在加载消息...</text>
			</view>

			<view v-else-if="loadError && !messageList.length" class="qs-panel status-card">
				<text class="status-text">{{ loadError }}</text>
			</view>

			<view v-else-if="!messageList.length" class="qs-panel status-card">
				<text class="status-text">当前分类暂无消息</text>
			</view>

			<view v-else class="message-list">
				<view
					v-for="messageItem in messageList"
					:key="messageItem.message_id"
					class="qs-panel message-card"
					@click="openMessageDetail(messageItem)"
				>
					<view class="message-avatar-box">
						<image class="message-avatar" :src="getSenderAvatar(messageItem)" mode="aspectFill"></image>
						<view v-if="shouldShowUnreadDot(messageItem)" class="unread-dot"></view>
					</view>

					<view class="message-main">
						<view class="message-top-row">
							<text class="message-title">{{ getMessageTitle(messageItem) }}</text>
							<text class="message-time">{{ formatMessageTime(messageItem.carete_at) }}</text>
						</view>
						<text class="message-summary">{{ getMessageSummary(messageItem) }}</text>
						<view class="message-bottom-row">
							<text class="message-sender">{{ getSenderName(messageItem) }}</text>
							<view class="status-chip" :class="`status-chip-${getMessageStatusType(messageItem)}`">
								<text class="status-chip-text">{{ getMessageStatusText(messageItem) }}</text>
							</view>
						</view>
					</view>
				</view>

				<view class="load-more-box">
					<uni-load-more :status="loadMoreStatus" :content-text="loadMoreText"></uni-load-more>
				</view>
			</view>
		</scroll-view>

		<experience-login-banner :visible="showExperienceLoginBanner" />
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onPullDownRefresh, onShow, onUnload } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import {
	getMessageTitle,
	getMessageSummary,
	getMessageStatusText,
	getMessageStatusType,
	getSenderName,
	getSenderAvatar,
	formatMessageTime
} from './composables/useMessageTypes'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const PAGE_SIZE = 20
const experienceUid = APP_CONFIG.experienceUser?.uid || '100000000000'
const tabList = [
	{ label: '全部消息', value: 'all' },
	{ label: '接收消息', value: 'received' },
	{ label: '发送消息', value: 'sent' },
	{ label: '系统消息', value: 'system' }
]
const loadMoreText = {
	contentdown: '上拉加载更多',
	contentrefresh: '正在加载...',
	contentnomore: '没有更多了'
}

const activeTab = ref('all')
const currentUid = ref('')
const loading = ref(false)
const loadError = ref('')
const scrollTopMap = ref({ all: 0, received: 0, sent: 0, system: 0 })
const messageMap = ref({
	all: { list: [], page: 1, hasMore: true, initialized: false },
	received: { list: [], page: 1, hasMore: true, initialized: false },
	sent: { list: [], page: 1, hasMore: true, initialized: false },
	system: { list: [], page: 1, hasMore: true, initialized: false }
})

const messageList = computed(() => messageMap.value[activeTab.value]?.list || [])
const currentTabState = computed(() => messageMap.value[activeTab.value] || { list: [], page: 1, hasMore: true, initialized: false })
const currentScrollTop = computed(() => Number(scrollTopMap.value[activeTab.value] || 0))
const showExperienceLoginBanner = computed(() => String(currentUid.value || '').trim() === String(experienceUid || '').trim())
const loadMoreStatus = computed(() => {
	if (loading.value && currentTabState.value.initialized) return 'loading'
	return currentTabState.value.hasMore ? 'more' : 'noMore'
})

function createEmptyTabState() {
	return { list: [], page: 1, hasMore: true, initialized: false }
}

function resetTabState(tabValue) {
	messageMap.value = { ...messageMap.value, [tabValue]: createEmptyTabState() }
}

function resetScrollTop(tabValue) {
	scrollTopMap.value = { ...scrollTopMap.value, [tabValue]: 0 }
}

function isMessageRead(messageItem) {
	const readUids = Array.isArray(messageItem?.read_uids) ? messageItem.read_uids.map(item => String(item || '').trim()) : []
	return !!currentUid.value && readUids.includes(currentUid.value)
}

function shouldShowUnreadDot(messageItem) {
	const receiverUids = Array.isArray(messageItem?.recv_uids) ? messageItem.recv_uids.map(item => String(item || '')) : []
	if (!currentUid.value) return false
	if (!receiverUids.includes(currentUid.value)) return false
	return !isMessageRead(messageItem)
}

function getTabUnreadCount(tabValue) {
	const list = messageMap.value[tabValue]?.list || []
	return list.filter(item => shouldShowUnreadDot(item)).length
}

async function warmMessageUsers(list = []) {
	const uidSet = new Set()
	for (const item of list) {
		const senderUid = String(item?.sender_uid || '').trim()
		if (senderUid && senderUid !== 'system') uidSet.add(senderUid)
	}
	await Promise.all([...uidSet].map(uid => getUserinfo(uid)))
}

async function fetchMessageList(tabValue, options = {}) {
	const { reset = false } = options
	const currentState = messageMap.value[tabValue] || createEmptyTabState()
	if (loading.value) return
	if (!reset && !currentState.hasMore) return
	loading.value = true
	loadError.value = ''
	try {
		const nextPage = reset ? 1 : currentState.page
		const response = await httpRequest('/message/get_message_list', { tab: tabValue, page: nextPage, page_size: PAGE_SIZE }, { showErrorToast: false })
		if (response.code !== 200) {
			loadError.value = response.message || '获取消息列表失败'
			return
		}
		const incomingList = Array.isArray(response.message_list) ? response.message_list : (response.data?.list || [])
		await warmMessageUsers(incomingList)
		const mergedList = reset ? incomingList : [...currentState.list, ...incomingList]
		const uniqueList = mergedList.filter((item, index, array) => array.findIndex(target => target.message_id === item.message_id) === index)
		messageMap.value = {
			...messageMap.value,
			[tabValue]: {
				list: uniqueList,
				page: nextPage + 1,
				hasMore: response.data?.has_more ?? incomingList.length >= PAGE_SIZE,
				initialized: true
			}
		}
	} catch (error) {
		console.error('[message] 获取消息列表失败', error)
		loadError.value = '获取消息列表失败'
	} finally {
		loading.value = false
	}
}

async function switchTab(tabValue) {
	if (activeTab.value === tabValue) return
	activeTab.value = tabValue
	const targetState = messageMap.value[tabValue]
	if (!targetState?.initialized) {
		await fetchMessageList(tabValue, { reset: true })
	}
}

async function refreshCurrentTab() {
	resetTabState(activeTab.value)
	resetScrollTop(activeTab.value)
	await fetchMessageList(activeTab.value, { reset: true })
}

function handleMessageScroll(event) {
	const scrollTopValue = Number(event?.detail?.scrollTop || 0)
	scrollTopMap.value = { ...scrollTopMap.value, [activeTab.value]: scrollTopValue }
}

function openMessageDetail(messageItem) {
	uni.setStorageSync('currentMessageItem', messageItem)
	uni.navigateTo({
		url: `/pages/message/messageDetail?message_id=${messageItem.message_id}&message_type=${messageItem.message_type}`
	})
}

async function handleScrollToLower() {
	await fetchMessageList(activeTab.value)
}

function handleUpdateOneMessageStatus(payload = {}) {
	const messageIdValue = String(payload?.message_id || '').trim()
	if (!messageIdValue) return
	const nextMessageMap = { ...messageMap.value }
	Object.keys(nextMessageMap).forEach(tabKey => {
		const tabState = nextMessageMap[tabKey]
		if (!tabState?.list?.length) return
		nextMessageMap[tabKey] = {
			...tabState,
			list: tabState.list.map(item => String(item?.message_id || '').trim() === messageIdValue ? {
				...item,
				message_status: payload.message_status || item.message_status,
				executed_status: typeof payload.executed_status === 'boolean' ? payload.executed_status : item.executed_status,
				executed_at: payload.executed_at || item.executed_at,
				approval_groups: Array.isArray(payload.approval_groups) ? payload.approval_groups : item.approval_groups,
				read_uids: Array.isArray(payload.read_uids) ? payload.read_uids : item.read_uids
			} : item)
		}
	})
	messageMap.value = nextMessageMap
}

onLoad(async () => {
	currentUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '')
	uni.$on('updateOneMessageStatus', handleUpdateOneMessageStatus)
	await fetchMessageList(activeTab.value, { reset: true })
})

onShow(() => {
	currentUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
})

onPullDownRefresh(async () => {
	await refreshCurrentTab()
	uni.stopPullDownRefresh()
})

onUnload(() => {
	uni.$off('updateOneMessageStatus', handleUpdateOneMessageStatus)
})
</script>

<style scoped>
.message-page {
	padding-bottom: 20rpx;
}

.hero-panel,
.status-card,
.message-card {
	margin-bottom: 22rpx;
	padding: 30rpx;
}

.hero-panel {
	display: flex;
	flex-direction: column;
	align-items: flex-start;
	gap: 8rpx;
}

.hero-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: var(--vus-primary);
	margin-bottom: 0;
}

.qs-title,
.qs-subtitle {
	display: block;
}

.tab-scroll {
	margin-bottom: 18rpx;
	white-space: nowrap;
}

.tab-list {
	display: inline-flex;
	gap: 12rpx;
	padding: 0 4rpx 4rpx;
}

.tab-chip {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	padding: 12rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.tab-badge {
	min-width: 34rpx;
	height: 34rpx;
	padding: 0 8rpx;
	border-radius: 999rpx;
	background: #c44d34;
	display: inline-flex;
	align-items: center;
	justify-content: center;
}

.tab-badge-text {
	font-size: 20rpx;
	color: #fff8f4;
	line-height: 1;
}

.tab-chip-active {
	background: linear-gradient(135deg, rgba(255, 246, 229, 0.98) 0%, rgba(244, 225, 196, 0.95) 100%);
	border-color: rgba(138, 75, 42, 0.16);
}

.tab-chip-text {
	font-size: 24rpx;
	color: var(--qs-brand-deep);
}

.message-scroll {
	height: calc(100vh - 280rpx);
}

.message-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.message-card {
	display: flex;
	gap: 18rpx;
}

.message-avatar-box {
	position: relative;
	width: 82rpx;
	height: 82rpx;
	flex-shrink: 0;
}

.message-avatar {
	width: 82rpx;
	height: 82rpx;
	border-radius: 50%;
}

.unread-dot {
	position: absolute;
	right: 0;
	top: 4rpx;
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
	background: #d94b40;
}

.message-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.message-top-row,
.message-bottom-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.message-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.message-time,
.message-summary,
.message-sender,
.status-text,
.qs-subtitle {
	font-size: 24rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.message-summary {
	display: block;
}

.status-chip {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
}

.status-chip-pending {
	background: rgba(217, 164, 65, 0.14);
	color: var(--vus-primary);
}

.status-chip-approved {
	background: rgba(106, 153, 78, 0.14);
	color: #5c7e43;
}

.status-chip-rejected {
	background: rgba(196, 77, 52, 0.14);
	color: #a63e32;
}

.status-chip-text {
	font-size: 20rpx;
}

.load-more-box {
	padding-bottom: 20rpx;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.message-page {
		width: 100%;
		max-width: 760px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.hero-panel,
	.status-card,
	.message-card {
		margin-bottom: 14px;
		padding: 20px 24px;
		border-radius: 16px;
	}

	.message-scroll {
		height: calc(100vh - 340px);
		min-height: 320px;
	}

	.message-list {
		gap: 14px;
	}

	.message-card {
		gap: 14px;
	}

	.message-avatar-box,
	.message-avatar {
		width: 44px;
		height: 44px;
	}

	.message-title {
		font-size: 18px;
	}

	.tab-chip {
		padding: 8px 16px;
	}
}
/* #endif */
</style>
