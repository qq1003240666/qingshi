<template>
	<h5-back-btn />
	<scroll-view scroll-y class="admin-page" show-scrollbar="false" enhanced>
		<view class="admin-hero">
			<view class="admin-hero-orb admin-hero-orb-a"></view>
			<view class="admin-hero-orb admin-hero-orb-b"></view>
			<view class="admin-hero-main">
				<text class="admin-eyebrow vus-fs-10">REVIEW</text>
				<text class="admin-title vus-fw-700">主页审核</text>
				<text class="admin-desc vus-fs-10">审核用户提交的个人主页，处理举报与下架请求。</text>
			</view>
			<view class="admin-hero-seal">
				<text class="admin-hero-seal-text">审</text>
			</view>
		</view>

		<scroll-view scroll-x class="admin-tabs" show-scrollbar="false" enhanced>
			<view class="admin-tabs-inner">
				<view
					v-for="tabItem in tabList"
					:key="tabItem.key"
					class="admin-tab"
					:class="{ active: currentTab === tabItem.key }"
					@click="switchTab(tabItem.key)"
				>
					<text class="vus-fs-12 vus-fw-600">{{ tabItem.label }}</text>
				</view>
			</view>
		</scroll-view>

		<view v-if="loading" class="admin-status-block">
			<text class="vus-fs-13">正在加载审核列表...</text>
		</view>
		<view v-else-if="!homepageList.length" class="admin-status-block">
			<text class="vus-fs-13">当前筛选条件下暂无主页</text>
		</view>

		<view v-else>
			<view v-for="item in homepageList" :key="item.homepage_id" class="admin-card" @click="goToDetail(item)">
				<view class="admin-card-cover">
					<text class="admin-card-cover-text">{{ getTitleInitial(item.title) }}</text>
				</view>
				<view class="admin-card-body">
					<view class="admin-card-head">
						<text class="admin-card-title vus-fs-13 vus-fw-700">{{ item.title || '未命名主页' }}</text>
						<view v-if="getReleaseInfo(item)" class="admin-status-tag" :style="{ color: getReleaseInfo(item).color, background: getReleaseInfo(item).bg }">
							<text class="vus-fs-10">{{ getReleaseInfo(item).text }}</text>
						</view>
						<view class="admin-status-tag" :style="{ color: getHomepageStatus(item.status).color, background: getHomepageStatus(item.status).bg }">
							<text class="vus-fs-10">{{ getHomepageStatus(item.status).text }}</text>
						</view>
					</view>
					<view class="admin-card-owner">
						<image
							v-if="getOwnerInfo(item.of_uid).avatar_url"
							class="admin-owner-avatar"
							:src="getOwnerInfo(item.of_uid).avatar_url"
							mode="aspectFill"
							@error="handleOwnerAvatarError(item.of_uid)"
						></image>
						<view v-else class="admin-owner-avatar admin-owner-avatar-placeholder">
							<text class="admin-owner-initial vus-fs-10">{{ getOwnerInitial(item.of_uid) }}</text>
						</view>
						<text class="admin-card-uid vus-fs-10">归属 {{ getOwnerInfo(item.of_uid).nickname || item.of_uid || '--' }} · 上传者 {{ item.uid || '--' }}</text>
					</view>
					<view class="admin-card-meta">
						<text v-if="Number(item.report_count || 0) > 0" class="admin-report-tag vus-fs-10">举报 {{ item.report_count }}</text>
						<text class="vus-fs-10">v{{ item.version || 1 }} · 创建于 {{ formatDateTime(item.created_at) }}</text>
					</view>
				</view>
			</view>
		</view>
	</scroll-view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { logInfo } from '@/utils/logger'
import { formatDateTime, getHomepageReleaseStatus, getHomepageStatus } from './shared'

const tabList = [
	{ key: 'all', label: '全部' },
	{ key: 'pending_review', label: '待审核' },
	{ key: 'active', label: '已发布' },
	{ key: 'rejected', label: '已拒绝' },
	{ key: 'offline', label: '已下架' },
	{ key: 'is_report', label: '有举报' }
]

const currentTab = ref('all')
const loading = ref(false)
const homepageList = ref([])
const ownerMap = ref({})

function getOwnerInfo(uid) {
	return ownerMap.value[String(uid || '').trim()] || {}
}

function getOwnerInitial(uid) {
	const info = getOwnerInfo(uid)
	return String(info.nickname || '用').slice(0, 1)
}

function getTitleInitial(title) {
	return String(title || '主').trim().slice(0, 1) || '主'
}

// 已发布主页存在待审新版本时展示额外标签
function getReleaseInfo(item) {
	const releaseStatus = String(item?.release_status || '').trim()
	if (!releaseStatus) {
		return null
	}
	return getHomepageReleaseStatus(releaseStatus)
}

function handleOwnerAvatarError(uid) {
	// 头像加载失败时回退到昵称首字占位
	const safeUid = String(uid || '').trim()
	if (!safeUid || !ownerMap.value[safeUid]) {
		return
	}
	ownerMap.value = {
		...ownerMap.value,
		[safeUid]: { ...ownerMap.value[safeUid], avatar_url: '' }
	}
}

async function loadOwnerInfos(list) {
	const uidList = []
	list.forEach((item) => {
		const uid = String(item?.of_uid || '').trim()
		if (uid && !uidList.includes(uid)) {
			uidList.push(uid)
		}
	})
	if (!uidList.length) {
		return
	}
	const infos = await Promise.all(uidList.map(async (uid) => {
		const info = await getUserinfo(uid).catch(() => ({}))
		return {
			uid,
			nickname: String(info?.nickname || ''),
			avatar_url: String(info?.avatar_display_url || info?.avatar || info?.avatar_url || '')
		}
	}))
	const nextMap = {}
	infos.forEach((info) => {
		nextMap[info.uid] = { nickname: info.nickname, avatar_url: info.avatar_url }
	})
	ownerMap.value = nextMap
}

async function checkAdminPermission() {
	const response = await httpRequest('/homepage/get_quota')
	if (response?.code !== 200) {
		return false
	}
	return Boolean(response?.data?.is_admin)
}

async function loadList() {
	loading.value = true
	try {
		const payload = { page: 1, page_size: 50 }
		if (currentTab.value === 'is_report') {
			payload.is_report = true
		} else if (currentTab.value !== 'all') {
			payload.status = currentTab.value
		}
		const response = await httpRequest('/homepage/admin_get_review_list', payload)
		if (response?.code !== 200) {
			homepageList.value = []
			return
		}
		homepageList.value = Array.isArray(response?.data?.homepage_list) ? response.data.homepage_list : []
		await loadOwnerInfos(homepageList.value)
		logInfo('加载主页审核列表成功', { tab: currentTab.value, count: homepageList.value.length })
	} finally {
		loading.value = false
	}
}

function switchTab(tabKey) {
	if (currentTab.value === tabKey) {
		return
	}
	currentTab.value = tabKey
	loadList()
}

function goToDetail(item) {
	const homepageId = String(item?.homepage_id || '').trim()
	if (!homepageId) {
		uni.showToast({ title: '主页信息异常', icon: 'none' })
		return
	}
	uni.navigateTo({ url: `/pages/discover/mySpace/adminDetail?homepage_id=${encodeURIComponent(homepageId)}` })
}

onShow(async () => {
	const isAdmin = await checkAdminPermission()
	if (!isAdmin) {
		uni.showToast({ title: '仅管理员可访问', icon: 'none' })
		setTimeout(() => {
			uni.navigateBack({ delta: 1 })
		}, 800)
		return
	}
	loadList()
})
</script>

<style scoped>
.admin-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f5f4f8 36%, #f7f8fb 100%);
}

.admin-hero,
.admin-card,
.admin-status-block {
	box-sizing: border-box;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.admin-hero {
	position: relative;
	overflow: hidden;
	padding: 40rpx 34rpx;
	background: linear-gradient(135deg, var(--vus-text-inverse) 0%, #f5e6d7 56%, #ecd7c2 100%);
	margin-bottom: 22rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
}

.admin-hero-main {
	position: relative;
	z-index: 1;
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.admin-hero-orb {
	position: absolute;
	border-radius: 50%;
	pointer-events: none;
}

.admin-hero-orb-a {
	width: 220rpx;
	height: 220rpx;
	right: -70rpx;
	top: -96rpx;
	background: radial-gradient(circle, rgba(214, 170, 122, 0.5) 0%, rgba(214, 170, 122, 0) 70%);
}

.admin-hero-orb-b {
	width: 140rpx;
	height: 140rpx;
	right: 100rpx;
	bottom: -80rpx;
	background: radial-gradient(circle, rgba(126, 82, 52, 0.2) 0%, rgba(126, 82, 52, 0) 70%);
}

.admin-hero-seal {
	position: relative;
	z-index: 1;
	width: 100rpx;
	height: 100rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, var(--vus-accent) 0%, #b4764a 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: inset 0 0 0 4rpx rgba(255, 246, 235, 0.32), 0 14rpx 28rpx rgba(126, 82, 52, 0.24);
	flex-shrink: 0;
}

.admin-hero-seal-text {
	font-size: 38rpx;
	font-weight: 700;
	line-height: 1;
	color: #fff7ee;
}

.admin-eyebrow {
	letter-spacing: 4rpx;
	color: var(--vus-primary);
}

.admin-title {
	font-size: 44rpx;
	line-height: 1.25;
	letter-spacing: 2rpx;
	color: var(--vus-primary-dark);
}

.admin-desc,
.admin-card-uid,
.admin-card-meta {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.admin-card-owner {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.admin-owner-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.24);
}

.admin-owner-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.admin-owner-initial {
	color: var(--vus-accent);
	line-height: 1;
}

.admin-tabs {
	margin-bottom: 22rpx;
	white-space: nowrap;
}

.admin-tabs-inner {
	display: flex;
	align-items: center;
	gap: 14rpx;
}

.admin-tab {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 16rpx 28rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.94);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	color: #8a786e;
	line-height: 1;
	flex-shrink: 0;
}

.admin-tab.active {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	border-color: transparent;
	box-shadow: 0 10rpx 20rpx rgba(126, 82, 52, 0.2);
}

.admin-status-block {
	padding: 80rpx 28rpx;
	text-align: center;
	color: var(--vus-text-secondary);
}

.admin-card {
	padding: 24rpx;
	margin-bottom: 20rpx;
	display: flex;
	align-items: stretch;
	gap: 20rpx;
	transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.admin-card:active {
	transform: scale(0.99);
	box-shadow: 0 8rpx 22rpx rgba(63, 47, 31, 0.08);
}

.admin-card-cover {
	width: 96rpx;
	height: 96rpx;
	border-radius: 22rpx;
	background: linear-gradient(135deg, #f6e7d7 0%, #d9b48c 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	box-shadow: inset 0 0 0 2rpx rgba(255, 250, 243, 0.55);
}

.admin-card-cover-text {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-accent);
	line-height: 1;
}

.admin-card-body {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	justify-content: center;
}

.admin-card-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.admin-card-title {
	flex: 1;
	min-width: 0;
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.admin-status-tag {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
	flex-shrink: 0;
}

.admin-card-meta {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.admin-report-tag {
	color: #b0413e;
	font-weight: 600;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.admin-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.admin-hero {
		padding: 28px 32px;
		border-radius: 16px;
	}

	.admin-page :deep(.uni-scroll-view-content > *:has(.admin-card)) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.admin-status-block {
		border-radius: 16px;
	}

	.admin-card {
		height: 100%;
		margin-bottom: 0;
		padding: 16px;
		gap: 12px;
		border-radius: 16px;
		align-items: flex-start;
	}

	.admin-card-cover {
		width: 56px;
		height: 56px;
		border-radius: 12px;
	}

	.admin-card-cover-text {
		font-size: 20px;
	}

	.admin-card-head {
		justify-content: flex-start;
		flex-wrap: wrap;
	}

	.admin-card-meta {
		flex-direction: column;
		align-items: flex-start;
		gap: 4px;
	}

	.admin-tab {
		padding: 10px 18px;
	}
}
/* #endif */
</style>
