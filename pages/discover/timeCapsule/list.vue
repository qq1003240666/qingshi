<template>
	<scroll-view
		scroll-y
		class="time-capsule-page"
		show-scrollbar="false"
		enhanced
		refresher-enabled
		:refresher-triggered="refreshing"
		@refresherrefresh="handleRefresherRefresh"
	>
		<view class="capsule-hero">
			<view class="letter" aria-hidden="true"><view class="letter-seal"></view></view>
			<text class="capsule-eyebrow">时光胶囊</text>
			<text class="capsule-title vus-fw-700">我的胶囊</text>
			<text class="capsule-desc">在这里查看寄出和收到的胶囊。</text>
		</view>

		<view class="capsule-card">
			<view class="capsule-mode-switch">
				<view class="capsule-filter" :class="{ active: currentMode === 'send' }" @click="switchMode('send')">
					<text class="vus-fs-12 vus-fw-600">我发送的</text>
				</view>
				<view class="capsule-filter" :class="{ active: currentMode === 'receive' }" @click="switchMode('receive')">
					<text class="vus-fs-12 vus-fw-600">我收到的</text>
				</view>
			</view>

			<view v-if="currentMode === 'send'" class="capsule-stat-grid">
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'all' }" @click="setSendFilter('all')">
					<text class="capsule-stat-value vus-fs-16 vus-fw-700">{{ sendStats.total }}</text>
					<text class="capsule-small-desc vus-fs-10">已发送</text>
				</view>
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'unlocked' }" @click="setSendFilter('unlocked')">
					<text class="capsule-stat-value green vus-fs-16 vus-fw-700">{{ sendStats.unlocked }}</text>
					<text class="capsule-small-desc vus-fs-10">已解锁</text>
				</view>
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'pending' }" @click="setSendFilter('pending')">
					<text class="capsule-stat-value warm vus-fs-16 vus-fw-700">{{ sendStats.pending }}</text>
					<text class="capsule-small-desc vus-fs-10">待解锁</text>
				</view>
			</view>

			<view v-else class="capsule-stat-grid">
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'all' }" @click="setReceiveFilter('all')">
					<text class="capsule-stat-value vus-fs-16 vus-fw-700">{{ receiveStats.total }}</text>
					<text class="capsule-small-desc vus-fs-10">已接收</text>
				</view>
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'unread' }" @click="setReceiveFilter('unread')">
					<text class="capsule-stat-value warm vus-fs-16 vus-fw-700">{{ receiveStats.unread }}</text>
					<text class="capsule-small-desc vus-fs-10">未读</text>
				</view>
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'unlocked' }" @click="setReceiveFilter('unlocked')">
					<text class="capsule-stat-value green vus-fs-16 vus-fw-700">{{ receiveStats.unlocked }}</text>
					<text class="capsule-small-desc vus-fs-10">已解锁</text>
				</view>
			</view>
		</view>

		<view v-if="loading" class="capsule-status-block">
			<text class="vus-fs-13">正在加载胶囊列表...</text>
		</view>
		<view v-else-if="!activeList.length" class="capsule-empty">
			<text class="capsule-empty-title vus-fs-14 vus-fw-700">当前还没有胶囊</text>
			<text class="capsule-empty-desc vus-fs-10">{{ currentMode === 'send' ? '去新增一枚胶囊，把此刻的想法封存起来。' : '等家人为你送来时光胶囊后，会在这里出现。' }}</text>
			<button v-if="currentMode === 'send'" class="capsule-secondary-btn vus-fs-12 vus-fw-700" @click="goTo('/pages/discover/timeCapsule/create')">去新增</button>
		</view>

		<view v-else>
			<view v-for="item in activeList" :key="item.capsule_id" class="capsule-card capsule-list-card" @click="openDetail(item)">
				<view class="capsule-card-head">
					<view class="capsule-row">
						<view class="capsule-badge"><text class="vus-fs-10">{{ getCapsuleTypeText(item) }}</text></view>
						<view class="capsule-status" :class="item.is_unlocked ? 'delivered' : 'pending'">
							<text class="vus-fs-10">{{ item.is_unlocked ? '已解锁' : '待解锁' }}</text>
						</view>
						<view v-if="currentMode === 'receive' && !item.is_read" class="capsule-tag">
							<text class="vus-fs-10">未读</text>
						</view>
					</view>
					<text class="capsule-meta vus-fs-10">{{ formatUnlockText(item.unlock_date) }}</text>
				</view>

				<view class="capsule-user-row">
					<image v-if="item.is_unlocked && hasCapsuleCover(item)" class="capsule-cover-image" :src="item.cover_url" mode="aspectFill"></image>
					<view v-else-if="item.is_unlocked" class="capsule-cover-fallback unlocked-fallback">
						<image class="capsule-fallback-image" src="/static/base/unlock.png" mode="aspectFit"></image>
						<text class="capsule-fallback-text vus-fs-10">已解锁</text>
					</view>
					<view v-else class="capsule-cover-fallback locked-fallback">
						<uni-icons type="locked-filled" size="26" color="#8a6952"></uni-icons>
						<text class="capsule-fallback-text vus-fs-10">待解锁</text>
					</view>
					<view class="capsule-user-info">
						<view class="capsule-user-name-row">
							<template v-if="currentMode === 'receive'">
								<image class="capsule-inline-avatar" :src="getUserDisplay(item.sender_uid).avatar" mode="aspectFill"></image>
								<text class="capsule-user-name vus-fs-13 vus-fw-600">{{ `来自 ${getUserDisplay(item.sender_uid).name}` }}</text>
							</template>
							<template v-else>
								<text class="capsule-user-name vus-fs-13 vus-fw-600">{{ item.title }}</text>
							</template>
						</view>
						<view v-if="currentMode === 'send'" class="capsule-meta-row">
							<view v-if="firstReceiverDisplay(item)" class="capsule-inline-user">
								<text class="vus-fs-10">发送给</text>
								<image class="capsule-inline-avatar" :src="firstReceiverDisplay(item).avatar" mode="aspectFill"></image>
								<text class="vus-fs-10">{{ firstReceiverDisplay(item).name }}</text>
								<text v-if="extraReceiverCount(item) > 0" class="vus-fs-10">等 {{ extraReceiverCount(item) + 1 }} 人</text>
							</view>
							<text v-else class="vus-fs-10">{{ `发送给 ${buildReceiverText(item)}` }}</text>
						</view>
						<text class="capsule-meta vus-fs-10">创建于 {{ formatDateTime(item.create_time) }}</text>
					</view>
				</view>
			</view>
		</view>

		<AiFloatingAssistant />
	</scroll-view>
</template>

<script setup>
	import { computed, ref } from 'vue'
	import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import {
		fetchMyCapsules,
		fetchReceivedCapsules,
		formatDateTime,
		formatUnlockText,
		getCapsuleTypeText,
		getUserDisplay,
		isUnlockable
	} from './shared'

	const loading = ref(false)
	const refreshing = ref(false)
	const currentMode = ref('send')
	const sendFilter = ref('all')
	const receiveFilter = ref('all')
	const sendList = ref([])
	const receiveList = ref([])

	const activeList = computed(() => {
		if (currentMode.value === 'send') {
			if (sendFilter.value === 'unlocked') return sendList.value.filter(item => !!item.is_unlocked)
			if (sendFilter.value === 'pending') return sendList.value.filter(item => !item.is_unlocked)
			return sendList.value
		}
		if (receiveFilter.value === 'unread') return receiveList.value.filter(item => !item.is_read)
		if (receiveFilter.value === 'unlocked') return receiveList.value.filter(item => !!item.is_unlocked)
		return receiveList.value
	})
	const sendStats = computed(() => ({
		total: sendList.value.length,
		unlocked: sendList.value.filter(item => isUnlockable(item)).length,
		pending: sendList.value.filter(item => !isUnlockable(item)).length
	}))
	const receiveStats = computed(() => ({
		total: receiveList.value.length,
		unread: receiveList.value.filter(item => !item.is_read).length,
		unlocked: receiveList.value.filter(item => isUnlockable(item)).length
	}))

	function goTo(url) { uni.navigateTo({ url }) }
	function switchMode(mode) { currentMode.value = mode === 'receive' ? 'receive' : 'send' }
	function setSendFilter(filterKey) { sendFilter.value = filterKey || 'all' }
	function setReceiveFilter(filterKey) { receiveFilter.value = filterKey || 'all' }

	function buildReceiverText(item) {
		const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list : []
		if (!receiverUidList.length) return '未指定对象'
		const firstReceiverName = getUserDisplay(receiverUidList[0]).name
		if (receiverUidList.length === 1) return firstReceiverName
		return `${firstReceiverName} 等 ${receiverUidList.length} 人`
	}

	function firstReceiverDisplay(item) {
		const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list : []
		if (!receiverUidList.length) return null
		return getUserDisplay(receiverUidList[0])
	}

	function extraReceiverCount(item) {
		const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list : []
		return Math.max(receiverUidList.length - 1, 0)
	}

	function hasCapsuleCover(item) {
		return !!String(item?.cover_url || '').trim()
	}

	function openDetail(item) {
		const source = currentMode.value === 'receive' ? 'receive' : 'send'
		uni.navigateTo({ url: `/pages/discover/timeCapsule/detail?capsule_id=${item.capsule_id}&source=${source}` })
	}

	async function loadData() {
		loading.value = true
		try {
			const [sendCapsules, receiveCapsules] = await Promise.all([fetchMyCapsules(), fetchReceivedCapsules()])
			sendList.value = sendCapsules
			receiveList.value = receiveCapsules
		} finally {
			loading.value = false
		}
	}

	async function handleRefresherRefresh() {
		refreshing.value = true
		await loadData()
		refreshing.value = false
	}

	onShow(() => { loadData() })

	onPullDownRefresh(async () => {
		await loadData()
		uni.stopPullDownRefresh()
	})
</script>

<style scoped>
.time-capsule-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.capsule-hero,
.capsule-card,
.capsule-empty,
.capsule-status-block {
	box-sizing: border-box;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.capsule-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f5e1cb);
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.letter {
	position: absolute;
	right: 36rpx;
	top: 36rpx;
	width: 122rpx;
	height: 79rpx;
	border: 2rpx solid #c6a376;
	border-radius: 8rpx;
	transform: rotate(9deg);
	background: linear-gradient(32deg, transparent 49%, #d8b78c 50%, transparent 51%),
		linear-gradient(-32deg, transparent 49%, #d8b78c 50%, transparent 51%), #fff6df;
	box-shadow: 0 10rpx 18rpx #7e512422;
}
.letter-seal {
	position: absolute;
	left: 50%;
	top: 50%;
	width: 26%;
	padding-top: 26%;
	border-radius: 50%;
	transform: translate(-50%, -50%);
	background: #a34e36;
	box-shadow: inset 0 0 0 4rpx #9a452e, inset 0 0 0 6rpx #d29264;
}

.capsule-eyebrow {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 23rpx;
	letter-spacing: 2rpx;
	color: var(--vus-accent);
}

.capsule-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	position: relative;
	z-index: 1;
	font-size: 42rpx;
	line-height: 1.3;
	color: var(--vus-primary-dark);
}

.capsule-desc,
.capsule-meta,
.capsule-small-desc,
.capsule-empty-desc {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.capsule-desc {
	font-size: 25rpx;
	position: relative;
	z-index: 1;
	margin-top: 6rpx;
}

.capsule-card,
.capsule-empty,
.capsule-status-block {
	padding: 28rpx;
	margin-bottom: 20rpx;
}

.capsule-status-block,
.capsule-empty {
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.capsule-row,
.capsule-card-head,
.capsule-user-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.capsule-secondary-btn {
	width: 200rpx;
	height: 92rpx;
	line-height: 92rpx;
	border-radius: 999rpx;
	background: #fff7f0;
	color: #7a5032;
	border: 2rpx solid var(--vus-border-base);
	margin-top: 12rpx;
}

.capsule-secondary-btn::after {
	border: none;
}

.capsule-badge,
.capsule-status,
.capsule-tag,
.capsule-filter {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 10rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
}

.capsule-mode-switch {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx;
	border-radius: 999rpx;
	background: linear-gradient(180deg, #f6ede4 0%, #efe2d5 100%);
	box-shadow: inset 0 0 0 2rpx rgba(138, 93, 58, 0.08);
	margin-bottom: 20rpx;
}

.capsule-badge,
.capsule-tag {
	background: #f2e3d7;
	color: var(--vus-accent);
}

.capsule-status.pending {
	background: #f5ecdf;
	color: #8a653b;
}

.capsule-status.delivered {
	background: #e2f2ea;
	color: #2f7c58;
}

.capsule-filter {
	flex: 1;
	height: 82rpx;
	background: transparent;
	color: #8a786e;
	transition: all 0.2s ease;
}

.capsule-filter.active {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.2);
}

.capsule-user-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.capsule-inline-user {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	flex-wrap: wrap;
}

.capsule-inline-avatar {
	width: 32rpx;
	height: 32rpx;
	border-radius: 50%;
	background: #eadfd5;
	flex-shrink: 0;
}

.capsule-user-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	flex-wrap: wrap;
}

.capsule-meta-row {
	display: flex;
	align-items: center;
	gap: 6rpx;
}

.capsule-stat-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 14rpx;
}

.capsule-stat-item {
	padding: 18rpx 14rpx;
	border-radius: 20rpx;
	background: #fbf7f2;
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
	transition: all 0.2s ease;
}

.capsule-stat-item.active {
	background: linear-gradient(135deg, #fff3e6 0%, #f0dfcb 100%);
	border: 2rpx solid rgba(138, 93, 58, 0.38);
	box-shadow: inset 0 0 0 2rpx rgba(138, 93, 58, 0.12), 0 10rpx 22rpx rgba(138, 93, 58, 0.08);
}

.capsule-stat-value.warm { color: #aa6c38; }
.capsule-stat-value.green { color: #5c7d4b; }
.capsule-stat-value { color: var(--vus-primary-dark); }

.capsule-list-card {
	padding: 24rpx;
}

.capsule-cover-image {
	width: 132rpx;
	height: 132rpx;
	border-radius: 22rpx;
	background: #efe4d9;
	flex-shrink: 0;
}

.capsule-cover-fallback {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 132rpx;
	height: 132rpx;
	border-radius: 22rpx;
	background: linear-gradient(135deg, #f2dfcf 0%, #f8f2ea 100%);
	font-weight: 600;
	color: #8a6952;
	flex-shrink: 0;
}

.locked-fallback,
.unlocked-fallback {
	flex-direction: column;
	gap: 10rpx;
}

.capsule-fallback-image {
	width: 42rpx;
	height: 42rpx;
	flex-shrink: 0;
}

.capsule-fallback-text {
	line-height: 1;
	color: #8a6952;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.time-capsule-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 80px;
		box-sizing: border-box;
	}

	.time-capsule-page :deep(.uni-scroll-view-content) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	/* 头部、筛选卡等非列表项占满整行，只有胶囊卡片参与多列 */
	.time-capsule-page :deep(.uni-scroll-view-content > *:not(.capsule-list-card)) {
		grid-column: 1 / -1;
	}

	.capsule-list-card {
		margin-bottom: 0;
	}

	.capsule-cover-image,
	.capsule-cover-fallback {
		width: 96px;
		height: auto;
		aspect-ratio: 4 / 3;
	}

	.capsule-cover-image {
		object-fit: cover;
	}
}
/* #endif */

.capsule-list-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.capsule-list-card { border-radius: 14px; padding: 14px; }
}
.capsule-stat-item {box-shadow:none;border:0}
.capsule-list-card {border-left:4px solid #ad7850;box-shadow:none}
.capsule-filter.active {background:var(--qs-action);color:white}
.capsule-empty {padding:36px 16px;background:#fffaf3;border:var(--qs-stroke)}
</style>
