<template>
	<view class="qs-page message-page">
		<view class="qs-panel hero-panel">
			<text class="hero-kicker">MESSAGE CENTER</text>
			<text class="qs-title">消息中心</text>
			<text class="qs-subtitle">在这里查看审批、邀请和系统通知。</text>
		</view>

		<scroll-view class="tab-scroll" scroll-x show-scrollbar="false">
			<view class="tab-list">
				<view v-for="tabItem in tabList" :key="tabItem.value" class="tab-chip" :class="{ 'tab-chip-active': activeTab === tabItem.value }" @click="switchTab(tabItem.value)">
					<text class="tab-chip-text">{{ tabItem.label }}</text>
					<view v-if="getTabUnreadCount(tabItem.value) > 0" class="tab-badge">
						<text class="tab-badge-text">{{ getTabUnreadCount(tabItem.value) }}</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<scroll-view class="message-scroll" scroll-y show-scrollbar="false" :scroll-top="currentScrollTop" @scroll="handleMessageScroll" @scrolltolower="handleScrollToLower" lower-threshold="120">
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
				<view v-for="messageItem in messageList" :key="messageItem.message_id" class="qs-panel message-card" @click="openMessageDetail(messageItem)">
					<view class="message-avatar-box">
						<image class="message-avatar" :src="getSenderAvatar(messageItem)" mode="aspectFill"></image>
						<view v-if="shouldShowUnreadDot(messageItem)" class="unread-dot"></view>
					</view>

					<view class="message-main">
						<view class="message-top-row">
							<text class="message-title">{{ getMessageTitle(messageItem) }}</text>
							<text class="message-time">{{ formatDateTime(messageItem.carete_at) }}</text>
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
import { getUserinfo, userCache } from '@/utils/userCache'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const PAGE_SIZE = 20
const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'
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
const scrollTopMap = ref({
	all: 0,
	received: 0,
	sent: 0,
	system: 0
})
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
	messageMap.value = {
		...messageMap.value,
		[tabValue]: createEmptyTabState()
	}
}

function resetScrollTop(tabValue) {
	scrollTopMap.value = {
		...scrollTopMap.value,
		[tabValue]: 0
	}
}

function getTabRequestPayload(tabValue, page = 1) {
	return {
		tab: tabValue,
		page,
		page_size: PAGE_SIZE
	}
}

function isMessageRead(messageItem) {
	const readUids = Array.isArray(messageItem?.read_uids) ? messageItem.read_uids.map(item => String(item || '').trim()) : []
	return !!currentUid.value && readUids.includes(currentUid.value)
}

function shouldShowUnreadDot(messageItem) {
	const senderUid = String(messageItem?.sender_uid || '')
	const receiverUids = Array.isArray(messageItem?.recv_uids) ? messageItem.recv_uids.map(item => String(item || '')) : []
	if (!currentUid.value) return false
	if (!receiverUids.includes(currentUid.value)) return false
	return !isMessageRead(messageItem)
}

function getTabUnreadCount(tabValue) {
	const list = messageMap.value[tabValue]?.list || []
	return list.filter(item => shouldShowUnreadDot(item)).length
}

async function warmMessageUsers(messageListValue = []) {
	const uidSet = new Set()
	for (const messageItem of messageListValue) {
		const senderUid = String(messageItem?.sender_uid || '').trim()
		if (senderUid && senderUid !== 'system') uidSet.add(senderUid)
	}
	await Promise.all([...uidSet].map(uid => getUserinfo(uid)))
}

function getSenderUserinfo(messageItem) {
	const senderUid = String(messageItem?.sender_uid || '')
	return userCache.value[senderUid]?.data || {}
}

function getSenderAvatar(messageItem) {
	if (String(messageItem?.sender_uid || '') === 'system') {
		return SYSTEM_AVATAR
	}
	const userinfo = getSenderUserinfo(messageItem)
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || DEFAULT_AVATAR
}

function getSenderName(messageItem) {
	if (String(messageItem?.sender_uid || '') === 'system') return '管理员'
	const userinfo = getSenderUserinfo(messageItem)
	return userinfo.nickname || String(messageItem?.sender_uid || '未知用户')
}

function getAuditBizTypeLabel(bizTypeValue) {
	const bizTypeMap = {
		career_event_media: '生涯事件图片',
		career_media: '生涯事件图片',
		avatar: '头像图片',
		tmp_avatar: '临时成员头像',
		family_image: '族谱图片',
		time_capsule: '时光胶囊图片',
		engraving: '无限画布图片',
		attachment: '附件文件'
	}
	return bizTypeMap[String(bizTypeValue || '').trim()] || '媒体内容'
}

function getMessageTitle(messageItem) {
	const messageTypeMap = {
		event_participant_invite: '事件参与邀请',
		add_family_member: '添加家庭成员',
		del_family_member: '删除家庭成员',
		system_content_audit_reject: '内容审核通知',
		add_org_member_invite: '加入组织邀请',
		add_org_member_apply: '加入组织申请',
		add_org_member: '添加组织关系',
		del_org_member: '删除组织关系',
		system_storage_quota_recharge_success: '存储配额充值成功',
		system_storage_sync: '存储空间校验',
		homepage_recharge_success: '主页空间充值成功',
		homepage_audit_pass: '主页审核通过',
		homepage_audit_reject: '主页审核不通过',
		homepage_audit_failed: '主页审核异常'
	}
	return messageTypeMap[messageItem?.message_type] || '消息通知'
}

function getMessageSummary(messageItem) {
	const senderName = getSenderName(messageItem)
	if (messageItem?.message_type === 'event_participant_invite') {
		return `${senderName} 邀请你加入一段共同经历，确认后这段事件会同步进入对应人物生涯。`
	}
	if (messageItem?.message_type === 'add_family_member') {
		return `${senderName} 发起了一条添加家庭成员申请。`
	}
	if (messageItem?.message_type === 'del_family_member') {
		return `${senderName} 发起了一条删除家庭成员申请。`
	}
	if (messageItem?.message_type === 'system_content_audit_reject') {
		const sceneText = getAuditBizTypeLabel(messageItem?.payload?.biz_type)
		return `审核场景：${sceneText}`
	}
	if (messageItem?.message_type === 'add_org_member') {
		return `${senderName} 发起了一条添加组织关系申请。`
	}
	if (messageItem?.message_type === 'del_org_member') {
		return `${senderName} 发起了一条删除组织关系申请。`
	}
	if (messageItem?.message_type === 'system_storage_quota_recharge_success') {
		const packageName = String(messageItem?.payload?.package_name || '存储配额包').trim()
		const quotaDisplay = String(messageItem?.payload?.quota_display || '').trim()
		return `您充值的${packageName}${quotaDisplay ? `已到账，新增配额 ${quotaDisplay}。` : '已到账。'}`
	}
	if (messageItem?.message_type === 'system_storage_sync') {
		const payload = messageItem?.payload || {}
		const dbDeleted = Number(payload.db_orphan_deleted || 0)
		const ossDeleted = Number(payload.oss_orphan_deleted || 0)
		const reauditCount = Number(payload.reaudit_submitted || 0)
		if (dbDeleted > 0 || ossDeleted > 0 || reauditCount > 0) {
			const parts = []
			if (dbDeleted > 0) parts.push(`清理无效记录 ${dbDeleted} 条`)
			if (ossDeleted > 0) parts.push(`清理 OSS 孤儿文件 ${ossDeleted} 个`)
			if (reauditCount > 0) parts.push(`重新审核 ${reauditCount} 个`)
			return parts.join('，')
		}
		return '数据一致，无需修复'
	}
	if (messageItem?.message_type === 'homepage_recharge_success') {
		const quotaLabel = String(messageItem?.payload?.quota_type || 'space').trim() === 'audit' ? '审核次数' : '空间配额'
		return `您充值的${Number(messageItem?.payload?.quota_count || 0)}个${quotaLabel}已到账。`
	}
	if (messageItem?.message_type === 'homepage_audit_pass') {
		return '您的个人主页代码审核已通过，可以分享给他人查看。'
	}
	if (messageItem?.message_type === 'homepage_audit_reject') {
		return '您的个人主页代码审核未通过，可修改后重新提交。'
	}
	if (messageItem?.message_type === 'homepage_audit_failed') {
		return '个人主页审核过程发生异常，可重新上传提交。'
	}
	return '点击查看消息详情'
}

function getMessageStatusText(messageItem) {
	if (String(messageItem?.message_type || '') === 'system_content_audit_reject') {
		return '系统通知'
	}
	if (String(messageItem?.message_type || '') === 'system_storage_sync') {
		return '系统通知'
	}
	if (String(messageItem?.message_type || '').startsWith('homepage_')) {
		return '系统通知'
	}
	const status = String(messageItem?.message_status || 'approval')
	const statusTextMap = {
		success: '已完成',
		done: '已完成',
		error: '异常',
		approval: '审批中',
		approved: '已审批',
		refuse: '已拒绝',
		rejected: '已拒绝'
	}
	return statusTextMap[status] || '审批中'
}

function getMessageStatusType(messageItem) {
	const status = String(messageItem?.message_status || 'approval')
	if (status === 'success' || status === 'approved' || status === 'done') return 'approved'
	if (status === 'error' || status === 'refuse' || status === 'rejected') return 'rejected'
	return 'pending'
}

function formatDateTime(dateValue) {
	if (!dateValue) return ''
	return String(dateValue).slice(0, 16)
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
		const response = await httpRequest('/get_message_list', getTabRequestPayload(tabValue, nextPage), { showErrorToast: false })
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
	scrollTopMap.value = {
		...scrollTopMap.value,
		[activeTab.value]: scrollTopValue
	}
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

async function handleRefreshMessageList() {
	await refreshCurrentTab()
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
	currentUid.value = String(uni.getStorageSync('myUid') || '')
	uni.$on('updateOneMessageStatus', handleUpdateOneMessageStatus)
	await fetchMessageList(activeTab.value, { reset: true })
})

onShow(() => {
	currentUid.value = String(uni.getStorageSync('myUid') || '').trim()
})

onPullDownRefresh(async () => {
	await handleRefreshMessageList()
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
	color: #a07f57;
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
	color: #5f2e18;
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
	color: #4a2818;
}

.message-time,
.message-summary,
.message-sender,
.status-text,
.qs-subtitle {
	font-size: 24rpx;
	line-height: 1.7;
	color: #7d6a58;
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
	color: #8a6d3b;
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
</style>
