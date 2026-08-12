<template>
	<view class="qs-page myspace-list-page">
		<view class="status-tabs">
			<view v-for="tab in statusTabs" :key="tab.value" class="tab-btn"
				:class="{ active: currentStatus === tab.value }" @click="switchStatus(tab.value)">
				<text class="tab-btn-text">{{ tab.label }}</text>
			</view>
		</view>

		<scroll-view scroll-y class="list-scroll" @scrolltolower="loadMore">
			<view v-if="loading && homepageList.length === 0" class="status-box">
				<text class="status-text">正在加载...</text>
			</view>
			<view v-else-if="homepageList.length === 0" class="status-box">
				<text class="status-text">暂无主页记录</text>
				<text class="status-sub" @click="goCreate">去创建空间</text>
			</view>
			<view v-else class="list-inner">
				<view v-for="item in homepageList" :key="item.homepage_id" class="qs-panel list-card"
					@click="goDetail(item.homepage_id)">
					<view class="card-top">
						<text class="card-title">{{ item.title || '未命名主页' }}</text>
						<text class="card-status" :class="'status-' + item.status">{{ statusLabel(item.status) }}</text>
					</view>
					<view class="card-meta">
						<text class="card-meta-text">版本 v{{ item.version }}</text>
						<text class="card-meta-text">{{ formatFileSize(item.file_size) }}</text>
						<text class="card-meta-text">{{ formatDate(item.created_at) }}</text>
					</view>
					<view v-if="item.status === 'rejected' && item.reject_reason" class="card-reject">
						<text class="card-reject-text">{{ item.reject_reason }}</text>
					</view>
					<view v-if="item.status === 'active'" class="card-stats">
						<text class="card-stat">浏览 {{ item.view_count }}</text>
						<text class="card-stat">举报 {{ item.report_count }}</text>
					</view>
				</view>
				<view v-if="loading" class="load-more-text">加载中...</view>
				<view v-else-if="noMore && homepageList.length > 0" class="load-more-text">没有更多了</view>
			</view>
		</scroll-view>

		<view class="create-fab" @click="goCreate">+</view>
	</view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { httpRequest } from '@/utils/request'

const statusTabs = [
	{ label: '全部', value: '' },
	{ label: '审核中', value: 'pending_audit' },
	{ label: '已发布', value: 'active' },
	{ label: '被拒绝', value: 'rejected' },
]

const currentStatus = ref('')
const homepageList = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = 20
const noMore = ref(false)

onMounted(() => {
	loadList(true)
})

function switchStatus(status) {
	if (currentStatus.value === status) return
	currentStatus.value = status
	loadList(true)
}

async function loadList(reset = false) {
	if (loading.value) return
	if (reset) {
		page.value = 1
		noMore.value = false
		homepageList.value = []
	}
	if (noMore.value) return
	loading.value = true
	try {
		const response = await httpRequest('/homepage/get_my_list', {
			status: currentStatus.value,
			page: page.value,
			page_size: pageSize
		}, { showErrorToast: false })
		if (response?.code === 200) {
			const list = response.data?.homepage_list || []
			homepageList.value = reset ? list : [...homepageList.value, ...list]
			if (list.length < pageSize) {
				noMore.value = true
			} else {
				page.value++
			}
		}
	} catch (err) {
		// 静默
	} finally {
		loading.value = false
	}
}

function loadMore() {
	if (!loading.value && !noMore.value) {
		loadList(false)
	}
}

function statusLabel(status) {
	const map = {
		draft: '草稿',
		pending_audit: '审核中',
		active: '已发布',
		rejected: '已拒绝',
		deleted: '已删除'
	}
	return map[status] || status
}

function formatFileSize(size) {
	if (!size) return '0B'
	const kb = size / 1024
	if (kb < 1024) return kb.toFixed(1) + 'KB'
	return (kb / 1024).toFixed(2) + 'MB'
}

function formatDate(dateStr) {
	if (!dateStr) return ''
	return String(dateStr).slice(0, 10)
}

function goDetail(homepageId) {
	uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceDetail?homepage_id=' + homepageId })
}

function goCreate() {
	uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceCreate' })
}
</script>

<style lang="scss" scoped>
.myspace-list-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
}

.status-tabs {
	display: flex;
	padding: 16rpx 32rpx;
	gap: 16rpx;
	background: #F5F0E8;
}

.tab-btn {
	padding: 12rpx 32rpx;
	border-radius: 32rpx;
	background: #FFFCF7;
}

.tab-btn.active {
	background: #A67C52;
}

.tab-btn-text {
	font-size: 26rpx;
	color: #6B5A48;
}

.tab-btn.active .tab-btn-text {
	color: #FFFFFF;
	font-weight: 600;
}

.list-scroll {
	flex: 1;
	overflow: hidden;
}

.list-inner {
	padding: 16rpx 32rpx 120rpx;
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.status-box {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	padding: 120rpx 32rpx;
}

.status-text {
	font-size: 28rpx;
	color: #9C8B78;
}

.status-sub {
	margin-top: 16rpx;
	font-size: 28rpx;
	color: #A67C52;
	font-weight: 600;
}

.list-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border-left: 8rpx solid #A67C52;
}

.card-top {
	display: flex;
	justify-content: space-between;
	align-items: flex-start;
}

.card-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
	flex: 1;
}

.card-status {
	font-size: 24rpx;
	padding: 4rpx 16rpx;
	border-radius: 12rpx;
}

.status-pending_audit {
	color: #E8A93C;
	background: #FFF7E6;
}

.status-active {
	color: #4CAF50;
	background: #E8F5E9;
}

.status-rejected {
	color: #E57373;
	background: #FFEBEE;
}

.status-draft {
	color: #9C8B78;
	background: #F5F0E8;
}

.card-meta {
	display: flex;
	gap: 24rpx;
	margin-top: 16rpx;
}

.card-meta-text {
	font-size: 24rpx;
	color: #9C8B78;
}

.card-reject {
	margin-top: 16rpx;
	padding: 16rpx;
	background: #FFEBEE;
	border-radius: 12rpx;
}

.card-reject-text {
	font-size: 24rpx;
	color: #E57373;
	line-height: 1.5;
}

.card-stats {
	display: flex;
	gap: 24rpx;
	margin-top: 16rpx;
}

.card-stat {
	font-size: 24rpx;
	color: #6B5A48;
}

.load-more-text {
	text-align: center;
	padding: 24rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.create-fab {
	position: fixed;
	right: 48rpx;
	bottom: 120rpx;
	width: 96rpx;
	height: 96rpx;
	border-radius: 50%;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 56rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 8rpx 24rpx rgba(166, 124, 82, 0.4);
}
</style>
