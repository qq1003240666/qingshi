<template>
	<view class="org-list-wrap">
		<h5-back-btn />
		<scroll-view
			scroll-y
			class="org-page"
			show-scrollbar="false"
			enhanced
			refresher-enabled
			:refresher-triggered="refreshing"
			@refresherrefresh="handleRefresherRefresh"
		>
		<view class="org-hero">
			<text class="org-eyebrow vus-fs-10">MY ORGANIZATIONS</text>
			<text class="org-title vus-fw-700">我的组织</text>
			<text class="org-desc vus-fs-10">在这里管理你创建或加入的组织，并查看组织的关系树。</text>
		</view>

		<view class="org-card">
			<view class="org-mode-switch">
				<view class="org-filter" :class="{ active: currentMode === 'my' }" @click="switchMode('my')">
					<text class="vus-fs-12 vus-fw-600">我的组织</text>
				</view>
				<view class="org-filter" :class="{ active: currentMode === 'favorite' }" @click="switchMode('favorite')">
					<text class="vus-fs-12 vus-fw-600">我的收藏</text>
				</view>
				<view class="org-filter" :class="{ active: currentMode === 'search' }" @click="switchMode('search')">
					<text class="vus-fs-12 vus-fw-600">搜索组织</text>
				</view>
			</view>

			<view v-if="currentMode === 'search'" class="org-search-row">
				<input
					class="org-search-input vus-fs-12"
					v-model="searchKeyword"
					placeholder="输入组织名称关键词"
					placeholder-class="org-search-placeholder"
					confirm-type="search"
					@confirm="handleSearchConfirm"
				/>
				<view class="org-search-btn" @click="handleSearchConfirm">
					<text class="vus-fs-12 vus-fw-700">搜索</text>
				</view>
			</view>

			<view class="org-stat-grid">
				<view class="org-stat-item" :class="{ active: statFilter === 'all' }" @click="setStatFilter('all')">
					<text class="org-stat-value vus-fs-16 vus-fw-700">{{ activeList.length }}</text>
					<text class="org-small-desc vus-fs-10">当前列表</text>
				</view>
				<view class="org-stat-item" :class="{ active: statFilter === 'manage' }" @click="setStatFilter('manage')">
					<text class="org-stat-value warm vus-fs-16 vus-fw-700">{{ manageCount }}</text>
					<text class="org-small-desc vus-fs-10">我管理</text>
				</view>
				<view class="org-stat-item" :class="{ active: statFilter === 'joined' }" @click="setStatFilter('joined')">
					<text class="org-stat-value green vus-fs-16 vus-fw-700">{{ joinedCount }}</text>
					<text class="org-small-desc vus-fs-10">我加入</text>
				</view>
			</view>
		</view>

		<view v-if="loading" class="org-status-block">
			<text class="vus-fs-13">正在加载组织列表...</text>
		</view>
		<view v-else-if="!activeList.length" class="org-empty">
			<text class="org-empty-title vus-fs-14 vus-fw-700">{{ emptyTitle }}</text>
			<text class="org-empty-desc vus-fs-10">{{ emptyDesc }}</text>
			<view v-if="currentMode !== 'search'" class="org-secondary-btn vus-fs-12 vus-fw-700" @click="openCreateDialog">
				去新建
			</view>
		</view>

		<view v-else>
			<view v-for="item in activeList" :key="item.org_id" class="org-card org-list-card" @click="openOrgTree(item)">
				<view class="org-card-head">
					<view class="org-row">
						<view class="org-badge"><text class="vus-fs-10">{{ item.is_manager ? '管理' : '成员' }}</text></view>
						<view class="org-stat-chip">
							<text class="vus-fs-10">成员 {{ item.member_count || 0 }}</text>
						</view>
						<view v-if="item.is_manager" class="org-status warm-tag">
							<text class="vus-fs-10">我创建</text>
						</view>
					</view>
					<text class="org-meta vus-fs-10">{{ `成立 ${formatDateText(item.establishday)}` }}</text>
				</view>

				<view class="org-user-row">
					<image class="org-cover-image" :src="resolveAvatar(item.avatar)" mode="aspectFill"></image>
					<view class="org-user-info">
						<view class="org-user-name-row">
							<text class="org-user-name vus-fs-13 vus-fw-600">{{ item.org_name || '未命名组织' }}</text>
							<view v-if="item.label && item.label.length" class="org-inline-labels">
								<text v-for="(label, idx) in item.label.slice(0, 2)" :key="idx" class="org-mini-label vus-fs-10">{{ label }}</text>
							</view>
						</view>
						<text class="org-intro vus-fs-10">{{ item.introduction || '暂无组织简介' }}</text>
					</view>
				</view>

				<view
					class="org-favorite-btn"
					:class="{ active: item.is_favorite }"
					@click.stop="toggleFavorite(item)"
				>
					<uni-icons :type="item.is_favorite ? 'star-filled' : 'star'" size="24" :color="item.is_favorite ? '#e0a52e' : '#bfae9b'"></uni-icons>
				</view>
			</view>
		</view>
		</scroll-view>

		<!-- 新建组织悬浮按钮（原 org-hero 内按钮迁移至此） -->
		<view class="org-create-fab" @click="openCreateDialog">
			<uni-icons type="plusempty" size="20" color="var(--vus-bg-card)"></uni-icons>
			<text class="vus-fs-12 vus-fw-700">新建组织</text>
		</view>

		<!-- 新建组织弹窗（原 create.vue 页面改为共用弹窗组件） -->
		<OrgFormDialog
			:visible="createFormVisible"
			mode="create"
			@update:visible="(v) => (createFormVisible = v)"
			@success="handleCreateSuccess"
		/>

		<AiFloatingAssistant />
	</view>
</template>

<script setup>
	import { computed, ref } from 'vue'
	import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import { logInfo } from '@/utils/logger'
	import { formatHistoryDate } from '@/utils/historyDate'
	import { getCachedUser } from '@/utils/userCache'
	import { APP_CONFIG } from '@/config/app'
	import { requestGetMyOrgList, requestGetMyFavoriteOrgList, requestSearchOrgList, requestToggleOrgFavorite } from '@/pages/discover/organization/services/organizationApi'
	import OrgFormDialog from './components/OrgFormDialog.vue'

	const defaultAvatar = '/static/navigationbar/profile.png'
	const myUid = ref('')
	const loading = ref(false)
	const refreshing = ref(false)
	const currentMode = ref('my')
	const statFilter = ref('all')
	const searchKeyword = ref('')
	const createFormVisible = ref(false)
	const myOrgList = ref([])
	const favoriteOrgList = ref([])
	const searchResultList = ref([])

	const activeList = computed(() => {
		let source = myOrgList.value
		if (currentMode.value === 'favorite') source = favoriteOrgList.value
		else if (currentMode.value === 'search') source = searchResultList.value
		if (statFilter.value === 'manage') return source.filter(item => !!item.is_manager)
		if (statFilter.value === 'joined') return source.filter(item => !!item.is_member && !item.is_manager)
		return source
	})

	const manageCount = computed(() => activeList.value.filter(item => !!item.is_manager).length)
	const joinedCount = computed(() => activeList.value.filter(item => !!item.is_member && !item.is_manager).length)

	const emptyTitle = computed(() => {
		if (currentMode.value === 'search') return '没有找到匹配的组织'
		if (currentMode.value === 'favorite') return '还没有收藏的组织'
		return '当前还没有组织'
	})
	const emptyDesc = computed(() => {
		if (currentMode.value === 'search') return '换个关键词再试试看。'
		if (currentMode.value === 'favorite') return '在搜索中发现感兴趣的组织，点收藏即可。'
		return '去新建一个组织，把相关成员组织起来。'
	})

	function openCreateDialog() {
		createFormVisible.value = true
	}

	// 创建成功：切回「我的组织」并刷新列表
	async function handleCreateSuccess() {
		currentMode.value = 'my'
		statFilter.value = 'all'
		await loadMyOrgList()
	}

	function switchMode(mode) {
		currentMode.value = mode
		if (mode !== 'search') {
			statFilter.value = 'all'
			if (mode === 'my' && myOrgList.value.length === 0) loadMyOrgList()
			else if (mode === 'favorite' && favoriteOrgList.value.length === 0) loadFavoriteOrgList()
		} else {
			searchResultList.value = []
		}
	}
	function setStatFilter(key) { statFilter.value = key || 'all' }

	function resolveAvatar(avatarUrl) {
		const safeUrl = String(avatarUrl || '').trim()
		return safeUrl ? safeUrl : defaultAvatar
	}

	function formatDateText(dateValue) {
		return formatHistoryDate(dateValue, '--')
	}

	async function loadMyOrgList() {
		loading.value = true
		try {
			const response = await requestGetMyOrgList()
			if (response?.code === 200) {
				myOrgList.value = Array.isArray(response?.data?.list) ? response.data.list : []
			} else {
				uni.showToast({ title: response?.message || '加载组织失败', icon: 'none' })
			}
		} finally {
			loading.value = false
		}
	}

	async function loadFavoriteOrgList() {
		loading.value = true
		try {
			const response = await requestGetMyFavoriteOrgList()
			if (response?.code === 200) {
				favoriteOrgList.value = Array.isArray(response?.data?.list) ? response.data.list : []
			} else {
				uni.showToast({ title: response?.message || '加载收藏失败', icon: 'none' })
			}
		} finally {
			loading.value = false
		}
	}

	async function handleSearchConfirm() {
		const keyword = String(searchKeyword.value || '').trim()
		if (!keyword) {
			uni.showToast({ title: '请输入关键词', icon: 'none' })
			return
		}
		loading.value = true
		try {
			const response = await requestSearchOrgList({ keyword })
			if (response?.code === 200) {
				searchResultList.value = Array.isArray(response?.data?.list) ? response.data.list : []
			} else {
				uni.showToast({ title: response?.message || '搜索失败', icon: 'none' })
			}
		} finally {
			loading.value = false
		}
	}

	async function toggleFavorite(item) {
		const orgId = String(item?.org_id || '').trim()
		if (!orgId) return
		const previousFavorite = !!item.is_favorite
		item.is_favorite = !previousFavorite
		try {
			const response = await requestToggleOrgFavorite({ org_id: orgId })
			if (response?.code !== 200) {
				item.is_favorite = previousFavorite
				uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
				return
			}
			item.favorite_count = Number(item.favorite_count || 0) + (previousFavorite ? -1 : 1)
			if (currentMode.value === 'favorite' && !item.is_favorite) {
				favoriteOrgList.value = favoriteOrgList.value.filter(org => String(org.org_id || '') !== orgId)
			}
			logInfo('OrganizationList', 'toggleFavorite done', { org_id: orgId, is_favorite: item.is_favorite })
		} catch (error) {
			item.is_favorite = previousFavorite
			uni.showToast({ title: '操作失败', icon: 'none' })
		}
	}

	function openOrgTree(item) {
		const orgId = String(item?.org_id || '').trim()
		if (!orgId) return
		uni.navigateTo({ url: `/pages/discover/organization/orgtree/orgtree?org_id=${encodeURIComponent(orgId)}` })
	}

	async function handleRefresherRefresh() {
		refreshing.value = true
		try {
			if (currentMode.value === 'my') await loadMyOrgList()
			else if (currentMode.value === 'favorite') await loadFavoriteOrgList()
			else if (currentMode.value === 'search' && searchKeyword.value) await handleSearchConfirm()
		} finally {
			refreshing.value = false
		}
	}

	onShow(() => {
		myUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
		loadMyOrgList()
	})

	onPullDownRefresh(async () => {
		await handleRefresherRefresh()
		uni.stopPullDownRefresh()
	})
</script>

<style scoped>
.org-list-wrap {
	min-height: 100vh;
}

.org-page {
	min-height: 100vh;
	padding: 24rpx 24rpx 180rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f5f4f8 36%, #f7f8fb 100%);
}

.org-hero,
.org-card,
.org-empty,
.org-status-block {
	box-sizing: border-box;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.org-hero {
	position: relative;
	overflow: hidden;
	padding: 40rpx 30rpx;
	background: linear-gradient(135deg, #f4f8f5 0%, #e8f0e9 48%, #dce7df 100%);
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	animation: hero-fade-in 0.5s ease-out;
}

@keyframes hero-fade-in {
	from { opacity: 0; transform: translateY(12rpx); }
	to   { opacity: 1; transform: translateY(0); }
}

/* 松绿层叠方块装饰（与 discover.vue 入口 card-org 造型呼应） */
.org-hero::after {
	content: '';
	position: absolute;
	right: 24rpx;
	top: -10rpx;
	width: 120rpx;
	height: 120rpx;
	border-radius: 40rpx;
	border: 2rpx solid rgba(79, 122, 99, 0.34);
	background: rgba(79, 122, 99, 0.08);
	box-shadow: 28rpx 28rpx 0 -2rpx rgba(79, 122, 99, 0.18);
	pointer-events: none;
}

.org-eyebrow {
	position: relative;
	z-index: 1;
	letter-spacing: 4rpx;
	color: #4f7a63;
}

.org-title {
	position: relative;
	z-index: 1;
	font-size: 42rpx;
	line-height: 1.3;
	color: #2d4a3b;
}

.org-desc,
.org-meta,
.org-small-desc,
.org-empty-desc {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.org-desc {
	position: relative;
	z-index: 1;
	margin-top: 6rpx;
}

.org-card,
.org-empty,
.org-status-block {
	padding: 28rpx;
	margin-bottom: 20rpx;
	border-radius: 30rpx;
	background: rgba(255, 255, 255, 0.94);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.org-status-block,
.org-empty {
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.org-row,
.org-card-head,
.org-user-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.org-secondary-btn {
	width: 200rpx;
	height: 92rpx;
	line-height: 92rpx;
	border-radius: 999rpx;
	background: rgba(79, 122, 99, 0.08);
	color: #4f7a63;
	border: 2rpx solid rgba(79, 122, 99, 0.22);
	margin-top: 12rpx;
	text-align: center;
}

.org-secondary-btn::after {
	border: none;
}

.org-badge,
.org-status,
.org-filter {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 10rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
}

.org-mode-switch {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx;
	border-radius: 999rpx;
	background: rgba(79, 122, 99, 0.08);
	box-shadow: inset 0 0 0 2rpx rgba(79, 122, 99, 0.1);
	margin-bottom: 20rpx;
}

.org-badge {
	background: rgba(79, 122, 99, 0.12);
	color: #4f7a63;
}

.org-status.warm-tag {
	background: rgba(79, 122, 99, 0.1);
	color: #4f7a63;
}

.org-filter {
	flex: 1;
	height: 82rpx;
	background: transparent;
	color: #6a8879;
	transition: all 0.2s ease;
}

.org-filter.active {
	background: linear-gradient(135deg, #4f7a63 0%, #6b9a80 100%);
	color: #fff;
	box-shadow: 0 12rpx 24rpx rgba(79, 122, 99, 0.22);
}

.org-search-row {
	display: flex;
	align-items: center;
	gap: 14rpx;
	margin-bottom: 22rpx;
}

.org-search-input {
	flex: 1;
	height: 82rpx;
	padding: 0 24rpx;
	border-radius: 999rpx;
	background: rgba(79, 122, 99, 0.06);
	border: 2rpx solid rgba(79, 122, 99, 0.16);
	color: #2d4a3b;
	box-sizing: border-box;
}

.org-search-placeholder {
	color: #9ab1a4;
}

.org-search-btn {
	padding: 14rpx 28rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #4f7a63 0%, #6b9a80 100%);
	color: #fff;
	box-shadow: 0 12rpx 24rpx rgba(79, 122, 99, 0.22);
}

.org-user-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	padding-right: 80rpx;
}

.org-user-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	flex-wrap: wrap;
}

.org-inline-labels {
	display: inline-flex;
	align-items: center;
	gap: 6rpx;
}

.org-mini-label {
	padding: 4rpx 10rpx;
	border-radius: 999rpx;
	background: rgba(79, 122, 99, 0.12);
	color: #4f7a63;
}

.org-intro {
	line-height: 1.7;
	color: var(--vus-text-secondary);
	overflow: hidden;
	text-overflow: ellipsis;
	display: -webkit-box;
	-webkit-line-clamp: 2;
	-webkit-box-orient: vertical;
}

.org-stat-chip {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	background: rgba(79, 122, 99, 0.1);
	color: #4f7a63;
}

.org-stat-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 14rpx;
}

.org-stat-item {
	padding: 18rpx 14rpx;
	border-radius: 22rpx;
	background: rgba(255, 255, 255, 0.94);
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
	transition: all 0.2s ease;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.org-stat-item.active {
	background: linear-gradient(135deg, #eaf2ed 0%, #d5e4da 100%);
	border: 2rpx solid rgba(79, 122, 99, 0.32);
	box-shadow: 0 16rpx 38rpx rgba(79, 122, 99, 0.14);
}

.org-stat-value.warm { color: #4f7a63; }
.org-stat-value.green { color: #5c7d4b; }
.org-stat-value { color: #2d4a3b; }

.org-list-card {
	position: relative;
	padding: 24rpx;
	border-radius: 30rpx;
	background: rgba(255, 255, 255, 0.94);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.org-favorite-btn {
	position: absolute;
	right: 24rpx;
	bottom: 24rpx;
	width: 68rpx;
	height: 68rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(79, 122, 99, 0.08);
	border: 2rpx solid rgba(79, 122, 99, 0.2);
	transition: all 0.2s ease;
}

.org-favorite-btn.active {
	background: rgba(79, 122, 99, 0.22);
	border-color: #4f7a63;
}

.org-create-fab {
	position: fixed;
	right: 36rpx;
	bottom: 60rpx;
	z-index: 20;
	display: inline-flex;
	align-items: center;
	gap: 10rpx;
	padding: 20rpx 34rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #4f7a63 0%, #6b9a80 100%);
	color: #fff;
	box-shadow: 0 16rpx 32rpx rgba(79, 122, 99, 0.3);
}

.org-cover-image {
	width: 132rpx;
	height: 132rpx;
	border-radius: 22rpx;
	background: #efe4d9;
	flex-shrink: 0;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.org-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 120px;
		box-sizing: border-box;
	}

	.org-page :deep(.uni-scroll-view-content) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	/* 头部、筛选卡等非列表项占满整行，只有组织卡片参与多列 */
	.org-page :deep(.uni-scroll-view-content > *:not(.org-list-card)) {
		grid-column: 1 / -1;
	}

	.org-list-card {
		margin-bottom: 0;
	}

	.org-cover-image {
		width: 96px;
		height: auto;
		aspect-ratio: 4 / 3;
		object-fit: cover;
	}

	.org-create-fab {
		right: calc((100vw - 960px) / 2 + 32px);
		bottom: 100px;
	}
}
/* #endif */
</style>
