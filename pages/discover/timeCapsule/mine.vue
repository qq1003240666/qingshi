<template>
	<scroll-view
		scroll-y
		class="time-capsule-page hidden-scroll-view"
		show-scrollbar="false"
		enhanced
		refresher-enabled
		:refresher-triggered="refreshing"
		@refresherrefresh="handleRefresherRefresh"
	>
		<view class="capsule-hero">
			<view class="capsule-eyebrow">MY CAPSULES</view>
			<view class="capsule-title">我的胶囊</view>
			<view class="capsule-desc">在这里查看我发出的胶囊，也查看别人留给我的未来回应。</view>
		</view>

		<view class="capsule-card">
			<view class="capsule-mode-switch" style="margin-bottom: 20rpx;">
				<view class="capsule-filter" :class="{ active: currentMode === 'send' }" @click="switchMode('send')">我发送的</view>
				<view class="capsule-filter" :class="{ active: currentMode === 'receive' }" @click="switchMode('receive')">我收到的</view>
			</view>

			<view v-if="currentMode === 'send'" class="capsule-stat-grid">
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'all' }" @click="setSendFilter('all')">
					<view class="capsule-stat-value">{{ sendStats.total }}</view>
					<view class="capsule-small-desc">已发送</view>
				</view>
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'unlocked' }" @click="setSendFilter('unlocked')">
					<view class="capsule-stat-value green">{{ sendStats.unlocked }}</view>
					<view class="capsule-small-desc">已解锁</view>
				</view>
				<view class="capsule-stat-item" :class="{ active: sendFilter === 'pending' }" @click="setSendFilter('pending')">
					<view class="capsule-stat-value warm">{{ sendStats.pending }}</view>
					<view class="capsule-small-desc">待解锁</view>
				</view>
			</view>

			<view v-else class="capsule-stat-grid">
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'all' }" @click="setReceiveFilter('all')">
					<view class="capsule-stat-value">{{ receiveStats.total }}</view>
					<view class="capsule-small-desc">已接收</view>
				</view>
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'unread' }" @click="setReceiveFilter('unread')">
					<view class="capsule-stat-value warm">{{ receiveStats.unread }}</view>
					<view class="capsule-small-desc">未读</view>
				</view>
				<view class="capsule-stat-item" :class="{ active: receiveFilter === 'unlocked' }" @click="setReceiveFilter('unlocked')">
					<view class="capsule-stat-value green">{{ receiveStats.unlocked }}</view>
					<view class="capsule-small-desc">已解锁</view>
				</view>
			</view>
		</view>

		<view v-if="loading" class="capsule-status-block">正在加载胶囊列表...</view>
		<view v-else-if="!activeList.length" class="capsule-empty">
			<view class="capsule-empty-title">当前还没有胶囊</view>
			<view class="capsule-empty-desc">{{ currentMode === 'send' ? '去新增一枚胶囊，把此刻的想法封存起来。' : '等家人为你送来时光胶囊后，会在这里出现。' }}</view>
			<button v-if="currentMode === 'send'" class="capsule-secondary-btn" @click="goTo('/pages/discover/timeCapsule/create')">去新增</button>
		</view>

		<view v-else>
			<view v-for="item in activeList" :key="item.capsule_id" class="capsule-card capsule-list-card" @click="openDetail(item)">
				<view class="capsule-card-head">
					<view class="capsule-row" style="flex: 1; min-width: 0; justify-content: flex-start;">
						<view class="capsule-badge">{{ getCapsuleTypeText(item) }}</view>
						<view class="capsule-status" :class="item.is_unlocked ? 'delivered' : 'pending'">{{ item.is_unlocked ? '已解锁' : '待解锁' }}</view>
						<view v-if="currentMode === 'receive' && !item.is_read" class="capsule-tag">未读</view>
					</view>
					<view class="capsule-meta">{{ formatUnlockText(item.unlock_date) }}</view>
				</view>

				<view class="capsule-user-row" style="align-items: flex-start; margin-top: 18rpx;">
					<image v-if="item.is_unlocked && hasCapsuleCover(item)" class="capsule-cover-image" :src="item.cover_url" mode="aspectFill"></image>
					<view v-else-if="item.is_unlocked" class="capsule-cover-fallback unlocked-fallback">
						<image class="capsule-fallback-image" src="/static/base/unlock.png" mode="aspectFit"></image>
						<text class="capsule-fallback-text">已解锁</text>
					</view>
					<view v-else class="capsule-cover-fallback locked-fallback">
						<uni-icons type="locked-filled" size="26" color="#8a6952"></uni-icons>
						<text class="capsule-fallback-text">待解锁</text>
					</view>
					<view class="capsule-user-info">
						<view class="capsule-user-name capsule-user-name-row">
							<template v-if="currentMode === 'receive'">
								<image class="capsule-inline-avatar" :src="getUserDisplay(item.sender_uid).avatar" mode="aspectFill"></image>
								<text>{{ `来自 ${getUserDisplay(item.sender_uid).name}` }}</text>
							</template>
							<template v-else>
								<text>{{ item.title }}</text>
							</template>
						</view>
						<view v-if="currentMode === 'send'" class="capsule-meta" style="margin-top: 6rpx;">
							<view class="capsule-inline-user" v-if="firstReceiverDisplay(item)">
								<text>发送给</text>
								<image class="capsule-inline-avatar" :src="firstReceiverDisplay(item).avatar" mode="aspectFill"></image>
								<text>{{ firstReceiverDisplay(item).name }}</text>
								<text v-if="extraReceiverCount(item) > 0">等 {{ extraReceiverCount(item) + 1 }} 人</text>
							</view>
							<text v-else>{{ `发送给 ${buildReceiverText(item)}` }}</text>
						</view>
						<view class="capsule-meta">创建于 {{ formatDateTime(item.create_time) }}</view>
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
	import {
		fetchMyCapsules,
		fetchReceivedCapsules,
		formatDateTime,
		formatUnlockText,
		getCapsuleTypeText,
		getUserDisplay,
		isUnlockable
	} from './shared'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const loading = ref(false)
	const refreshing = ref(false)
	const currentMode = ref('send')
	const sendFilter = ref('all')
	const receiveFilter = ref('all')
	const sendList = ref([])
	const receiveList = ref([])

	const activeList = computed(() => {
		if (currentMode.value === 'send') {
			if (sendFilter.value === 'unlocked') {
				return sendList.value.filter(item => !!item.is_unlocked)
			}
			if (sendFilter.value === 'pending') {
				return sendList.value.filter(item => !item.is_unlocked)
			}
			return sendList.value
		}

		if (receiveFilter.value === 'unread') {
			return receiveList.value.filter(item => !item.is_read)
		}
		if (receiveFilter.value === 'unlocked') {
			return receiveList.value.filter(item => !!item.is_unlocked)
		}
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

	function goTo(url) {
		uni.navigateTo({ url })
	}

	function switchMode(mode) {
		currentMode.value = mode === 'receive' ? 'receive' : 'send'
	}

	function setSendFilter(filterKey) {
		sendFilter.value = filterKey || 'all'
	}

	function setReceiveFilter(filterKey) {
		receiveFilter.value = filterKey || 'all'
	}

	function buildReceiverText(item) {
		const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list : []
		if (!receiverUidList.length) {
			return '未指定对象'
		}
		const firstReceiverName = getUserDisplay(receiverUidList[0]).name
		if (receiverUidList.length === 1) {
			return firstReceiverName
		}
		return `${firstReceiverName} 等 ${receiverUidList.length} 人`
	}

	function firstReceiverDisplay(item) {
		const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list : []
		if (!receiverUidList.length) {
			return null
		}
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
		uni.navigateTo({
			url: `/pages/discover/timeCapsule/detail?capsule_id=${item.capsule_id}&source=${source}`
		})
	}

	async function loadData() {
		loading.value = true
		try {
			const [sendCapsules, receiveCapsules] = await Promise.all([
				fetchMyCapsules(),
				fetchReceivedCapsules()
			])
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

	onShow(() => {
		loadData()
	})

	onPullDownRefresh(async () => {
		await loadData()
		uni.stopPullDownRefresh()
	})
</script>

<style>
	.time-capsule-page {
		min-height: 100vh;
		padding: 24rpx;
		box-sizing: border-box;
		background:
			radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
			radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
			linear-gradient(180deg, #f8efe4 0%, #f5f4f8 36%, #f7f8fb 100%);
		overflow-x: hidden;
	}

	.hidden-scroll-view {
		scrollbar-width: none;
		-ms-overflow-style: none;
	}

	.hidden-scroll-view::-webkit-scrollbar,
	.hidden-scroll-view ::-webkit-scrollbar {
		display: none;
		width: 0;
		height: 0;
		background: transparent;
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
		padding: 36rpx 30rpx;
		background: linear-gradient(135deg, #fff9f0 0%, #f4e4d6 56%, #ead5c2 100%);
		margin-bottom: 22rpx;
	}

	.capsule-hero::after {
		content: '';
		position: absolute;
		right: -36rpx;
		top: -24rpx;
		width: 180rpx;
		height: 180rpx;
		border-radius: 50%;
		background: rgba(255, 255, 255, 0.18);
		pointer-events: none;
	}

	.capsule-eyebrow {
		position: relative;
		z-index: 1;
		font-size: 22rpx;
		letter-spacing: 4rpx;
		color: #9d7250;
		margin-bottom: 12rpx;
	}

	.capsule-title {
		position: relative;
		z-index: 1;
		font-size: 42rpx;
		line-height: 1.3;
		font-weight: 700;
		color: #4f3528;
	}

	.capsule-desc,
	.capsule-meta,
	.capsule-small-desc,
	.capsule-empty-desc {
		font-size: 24rpx;
		line-height: 1.7;
		color: #8a7a70;
	}

	.capsule-desc {
		position: relative;
		z-index: 1;
		margin-top: 14rpx;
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
	}

	.capsule-empty-title {
		font-size: 30rpx;
		font-weight: 700;
		color: #403028;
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
		height: 92rpx;
		line-height: 92rpx;
		border-radius: 999rpx;
		font-size: 30rpx;
		font-weight: 700;
		background: #fff7f0;
		color: #7a5032;
		border: 2rpx solid #e5cfbe;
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
		font-size: 22rpx;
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
	}

	.capsule-badge,
	.capsule-tag {
		background: #f2e3d7;
		color: #8a5c3a;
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
		padding: 0 18rpx;
		background: transparent;
		color: #8a786e;
		font-size: 28rpx;
		font-weight: 600;
		transition: all 0.2s ease;
	}

	.capsule-filter.active {
		background: linear-gradient(135deg, #7e5234 0%, #a96b3e 100%);
		color: #fff8f2;
		box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.2);
	}

	.capsule-user-info {
		flex: 1;
		min-width: 0;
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

	.capsule-user-name {
		font-size: 28rpx;
		font-weight: 600;
		color: #443128;
	}

	.capsule-user-name-row {
		display: flex;
		align-items: center;
		gap: 10rpx;
		flex-wrap: wrap;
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
		transition: all 0.2s ease;
	}

	.capsule-stat-item.active {
		background: linear-gradient(135deg, #fff3e6 0%, #f0dfcb 100%);
		border: 2rpx solid rgba(138, 93, 58, 0.38);
		box-shadow:
			inset 0 0 0 2rpx rgba(138, 93, 58, 0.12),
			0 10rpx 22rpx rgba(138, 93, 58, 0.08);
	}

	.capsule-stat-value {
		font-size: 40rpx;
		font-weight: 700;
		color: #5a4030;
		margin-bottom: 6rpx;
	}

	.capsule-stat-value.warm {
		color: #aa6c38;
	}

	.capsule-stat-value.green {
		color: #5c7d4b;
	}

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
		font-size: 24rpx;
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
		font-size: 22rpx;
		line-height: 1;
		color: #8a6952;
	}

	@media (max-width: 375px) {
		.capsule-stat-grid {
			grid-template-columns: 3fr;
		}
	}
</style>
