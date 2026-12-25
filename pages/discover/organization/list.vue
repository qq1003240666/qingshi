<template>
	<view class="org-list-wrap">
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
			<view class="org-hero-top">
				<text class="org-eyebrow">人物与关系</text>
				<image class="org-stamp" src="/static/icons/org.png" mode="aspectFit" lazy-load aria-hidden="true" />
			</view>
			<text class="org-title vus-fw-700">我的组织</text>
			<text class="org-desc">选择组织，查看成员与关系树。</text>
		</view>

		<view class="org-toolbar">
			<view class="org-mode-switch">
				<view class="org-filter" :class="{ active: currentMode === 'my' }" @click="switchMode('my')">
					<text class="vus-fw-600">我的组织</text>
				</view>
				<view class="org-filter" :class="{ active: currentMode === 'favorite' }" @click="switchMode('favorite')">
					<text class="vus-fw-600">我的收藏</text>
				</view>
				<view class="org-filter" :class="{ active: currentMode === 'search' }" @click="switchMode('search')">
					<text class="vus-fw-600">搜索组织</text>
				</view>
			</view>

			<view v-if="currentMode === 'search'" class="org-search-row">
				<input
					class="org-search-input"
					v-model="searchKeyword"
					placeholder="输入组织名称关键词"
					placeholder-class="org-search-placeholder"
					confirm-type="search"
					@confirm="handleSearchConfirm"
				/>
				<view class="org-search-btn" @click="handleSearchConfirm">
					<text class="vus-fw-700">搜索</text>
				</view>
			</view>

			<view class="org-stat-grid">
				<view class="org-stat-item" :class="{ active: statFilter === 'all' }" @click="setStatFilter('all')">
					<text class="org-stat-value vus-fw-700">{{ activeList.length }}</text>
					<text class="org-stat-label">当前列表</text>
				</view>
				<view class="org-stat-item" :class="{ active: statFilter === 'manage' }" @click="setStatFilter('manage')">
					<text class="org-stat-value warm vus-fw-700">{{ manageCount }}</text>
					<text class="org-stat-label">我管理</text>
				</view>
				<view class="org-stat-item" :class="{ active: statFilter === 'joined' }" @click="setStatFilter('joined')">
					<text class="org-stat-value green vus-fw-700">{{ joinedCount }}</text>
					<text class="org-stat-label">我加入</text>
				</view>
			</view>
		</view>

		<view v-if="loading" class="org-status-block">
			<text>正在加载组织列表...</text>
		</view>
		<view v-else-if="!activeList.length" class="org-empty">
			<text class="org-empty-title vus-fw-700">{{ emptyTitle }}</text>
			<text class="org-empty-desc">{{ emptyDesc }}</text>
			<view v-if="currentMode !== 'search'" class="org-secondary-btn vus-fw-700" @click="openCreateDialog">
				去新建
			</view>
		</view>

		<view v-else class="org-list">
			<view
				v-for="item in activeList"
				:key="item.org_id"
				class="org-list-card"
				:class="{ expanded: openActionOrgId === item.org_id }"
				@click="toggleActionSheet(item)"
			>
				<view
					class="org-card-toggle"
					:class="{ open: openActionOrgId === item.org_id }"
					@click.stop="toggleActionSheet(item)"
				>
					<view class="org-card-chev">
						<uni-icons type="down" size="18" color="var(--qs-brand)"></uni-icons>
					</view>
				</view>

				<view class="org-card-main">
					<view v-if="!item.avatar" class="org-cover-image org-initial">{{ (item.org_name || '组').slice(0,1) }}</view>
					<image v-else class="org-cover-image" :src="resolveAvatar(item.avatar)" mode="aspectFill"></image>
					<view class="org-user-info">
						<view class="org-user-name-row">
							<text class="org-user-name vus-fw-700">{{ item.org_name || '未命名组织' }}</text>
							<text
								class="org-role-tag"
								:class="item.is_manager ? 'manager' : item.is_member ? 'member' : 'guest'"
							>{{ item.is_manager ? '我管理' : item.is_member ? '我加入' : '未加入' }}</text>
						</view>
						<view v-if="item.label && item.label.length" class="org-inline-labels">
							<text v-for="(label, idx) in item.label.slice(0, 2)" :key="idx" class="org-mini-label">{{ label }}</text>
						</view>
						<text class="org-intro">{{ item.introduction || '暂无组织简介' }}</text>
						<view class="org-meta-line">
							<text>{{ item.member_count || 0 }} 位成员</text>
							<text v-if="item.establishday && formatDateText(item.establishday) !== '--'" class="org-meta-dot">·</text>
							<text v-if="item.establishday && formatDateText(item.establishday) !== '--'">成立于 {{ formatDateText(item.establishday) }}</text>
						</view>
					</view>
				</view>

				<view v-if="openActionOrgId === item.org_id" class="org-action-sheet">
					<view class="org-action-tile" @click.stop="openOrgCareer(item)">
						<view class="org-action-icon primary">
							<uni-icons type="calendar" size="16" color="#fffaf0"></uni-icons>
						</view>
						<text class="org-action-label">进入生涯</text>
					</view>
					<view class="org-action-tile" @click.stop="openOrgTree(item)">
						<view class="org-action-icon">
							<uni-icons type="list" size="16" color="var(--qs-brand)"></uni-icons>
						</view>
						<text class="org-action-label">关系树</text>
					</view>
					<view class="org-action-tile" @click.stop="openOrgInfo(item)">
						<view class="org-action-icon">
							<uni-icons type="info" size="16" color="var(--qs-brand)"></uni-icons>
						</view>
						<text class="org-action-label">查看组织信息</text>
					</view>
					<view class="org-action-tile" @click.stop="toggleFavorite(item)">
						<view class="org-action-icon" :class="{ starred: item.is_favorite }">
							<uni-icons
								:type="item.is_favorite ? 'star-filled' : 'star'"
								size="16"
								:color="item.is_favorite ? '#d9a13c' : 'var(--qs-brand)'"
							></uni-icons>
						</view>
						<text class="org-action-label">{{ item.is_favorite ? '取消收藏' : '收藏' }}</text>
					</view>
				</view>
			</view>
		</view>
		</scroll-view>

		<!-- 新建组织悬浮按钮 -->
		<view class="org-create-fab" @click="openCreateDialog">
			<uni-icons type="plusempty" size="18" color="#fffaf0"></uni-icons>
			<text class="vus-fw-700">新建组织</text>
		</view>

		<!-- 组织详情弹窗 -->
		<OrgInfoDialog
			:visible="orgInfoVisible"
			:org-id="orgInfoOrgId"
			@update:visible="(v) => (orgInfoVisible = v)"
			@refresh="handleOrgInfoRefresh"
			@deleted="handleOrgInfoDeleted"
			@edit="handleOrgInfoEdit"
		/>

		<!-- 编辑组织信息弹窗 -->
		<OrgFormDialog
			:visible="orgEditVisible"
			mode="edit"
			:org-id="orgEditOrgId"
			@update:visible="(v) => (orgEditVisible = v)"
			@success="handleOrgEdited"
		/>

		<AiFloatingAssistant />
	</view>
</template>

<script setup>
	import { computed, ref } from 'vue'
	import { onPullDownRefresh, onShow } from '@dcloudio/uni-app'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import OrgInfoDialog from './orgtree/components/OrgInfoDialog.vue'
	import OrgFormDialog from './components/OrgFormDialog.vue'
	import { logInfo } from '@/utils/logger'
	import { formatHistoryDate } from '@/utils/historyDate'
	import { getCachedUser } from '@/utils/userCache'
	import { APP_CONFIG } from '@/config/app'
	import { requestGetMyOrgList, requestGetMyFavoriteOrgList, requestSearchOrgList, requestToggleOrgFavorite } from '@/pages/discover/organization/services/organizationApi'


	const defaultAvatar = '/static/navigationbar/profile.png'
	const myUid = ref('')
	const loading = ref(false)
	const refreshing = ref(false)
	const currentMode = ref('my')
	const statFilter = ref('all')
	const searchKeyword = ref('')
	const openActionOrgId = ref('')
	const orgInfoVisible = ref(false)
	const orgInfoOrgId = ref('')
	const orgEditVisible = ref(false)
	const orgEditOrgId = ref('')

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
		uni.navigateTo({
			url: '/pages/discover/organization/create',
			events: { created: () => {
				currentMode.value = 'my'
				statFilter.value = 'all'
			} }
		})
	}

	function switchMode(mode) {
		currentMode.value = mode
		openActionOrgId.value = ''
		if (mode !== 'search') {
			statFilter.value = 'all'
			if (mode === 'my' && myOrgList.value.length === 0) loadMyOrgList()
			else if (mode === 'favorite' && favoriteOrgList.value.length === 0) loadFavoriteOrgList()
		} else {
			searchResultList.value = []
		}
	}
	function setStatFilter(key) {
		statFilter.value = key || 'all'
		openActionOrgId.value = ''
	}

	// 每张卡片只在点「更多」时展开入口面板，同时只允许一张展开
	function toggleActionSheet(item) {
		const orgId = String(item?.org_id || '').trim()
		if (!orgId) return
		openActionOrgId.value = openActionOrgId.value === orgId ? '' : orgId
	}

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
				openActionOrgId.value = ''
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
		openActionOrgId.value = ''
		uni.navigateTo({ url: `/pages/discover/organization/orgtree/orgtree?org_id=${encodeURIComponent(orgId)}` })
	}

	function openOrgCareer(item) {
		const orgId = String(item?.org_id || '').trim()
		if (!orgId) return
		openActionOrgId.value = ''
		uni.navigateTo({ url: `/pages/career/sub/careerDetail?org_id=${encodeURIComponent(orgId)}&type=organization` })
	}

	// 组织详情弹窗（复用关系树里的 OrgInfoDialog，含收藏、编辑信息、查看组织生涯）
	function openOrgInfo(item) {
		const orgId = String(item?.org_id || '').trim()
		if (!orgId) return
		openActionOrgId.value = ''
		orgInfoOrgId.value = orgId
		orgInfoVisible.value = true
	}

	async function reloadCurrentList() {
		if (currentMode.value === 'my') await loadMyOrgList()
		else if (currentMode.value === 'favorite') await loadFavoriteOrgList()
	}

	function handleOrgInfoRefresh() {
		reloadCurrentList()
	}

	function handleOrgInfoDeleted() {
		orgInfoVisible.value = false
		reloadCurrentList()
	}

	function handleOrgInfoEdit() {
		orgInfoVisible.value = false
		orgEditOrgId.value = orgInfoOrgId.value
		orgEditVisible.value = true
	}

	function handleOrgEdited() {
		reloadCurrentList()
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
	padding: 24rpx 24rpx 200rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

/* ---------- 顶部档案封面 ---------- */
.org-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx 30rpx 32rpx;
	margin-bottom: 22rpx;
	border-radius: 28rpx;
	background: linear-gradient(118deg, #fffaf1 0%, #f5e7d3 68%, #eddfc7 100%);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	box-shadow: 0 12rpx 30rpx rgba(126, 94, 58, 0.08);
}

.org-hero::after {
	content: '';
	position: absolute;
	left: 0;
	right: 0;
	bottom: 0;
	height: 6rpx;
	background: linear-gradient(90deg, #9b4733 0%, #cbb28f 42%, rgba(203, 178, 143, 0) 100%);
}

.org-hero-top {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	margin-bottom: 12rpx;
}

.org-eyebrow {
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 22rpx;
	line-height: 1.2;
	letter-spacing: 3rpx;
	color: var(--vus-accent);
}

.org-stamp {
	width: 78rpx;
	height: 78rpx;
	opacity: 0.72;
	margin-top: -6rpx;
}

.org-title {
	display: block;
	font-family: var(--vus-font-serif);
	font-size: 46rpx;
	line-height: 1.25;
	letter-spacing: 2rpx;
	color: var(--qs-brand-deep);
}

.org-desc {
	display: block;
	margin-top: 10rpx;
	font-size: 24rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

/* ---------- 筛选工具卡 ---------- */
.org-toolbar {
	padding: 22rpx 26rpx 18rpx;
	margin-bottom: 20rpx;
	border-radius: 26rpx;
	background: rgba(255, 252, 246, 0.9);
	border: 2rpx solid rgba(208, 184, 156, 0.26);
	box-shadow: 0 8rpx 22rpx rgba(126, 94, 58, 0.05);
}

.org-mode-switch {
	display: flex;
	align-items: stretch;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.1);
}

.org-filter {
	position: relative;
	flex: 1;
	text-align: center;
	padding: 10rpx 0 18rpx;
	font-size: 25rpx;
	letter-spacing: 1rpx;
	color: var(--qs-subtle);
	transition: color 0.2s ease;
}

.org-filter.active {
	color: var(--qs-brand);
	font-weight: 700;
}

.org-filter.active::after {
	content: '';
	position: absolute;
	left: 24%;
	right: 24%;
	bottom: -2rpx;
	height: 4rpx;
	border-radius: 4rpx;
	background: var(--qs-action);
}

.org-search-row {
	display: flex;
	align-items: center;
	gap: 14rpx;
	margin-top: 18rpx;
}

.org-search-input {
	flex: 1;
	min-width: 0;
	height: 76rpx;
	padding: 0 24rpx;
	box-sizing: border-box;
	border-radius: 16rpx;
	font-size: 24rpx;
	color: var(--qs-brand-deep);
	background: rgba(138, 75, 42, 0.05);
	border: 2rpx solid rgba(138, 75, 42, 0.14);
}

.org-search-placeholder {
	color: #9ab1a4;
}

.org-search-btn {
	padding: 0 30rpx;
	height: 76rpx;
	line-height: 76rpx;
	border-radius: 16rpx;
	font-size: 24rpx;
	color: #fffaf0;
	background: var(--qs-action);
	box-shadow: 0 10rpx 20rpx rgba(138, 75, 42, 0.18);
}

.org-stat-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	margin-top: 16rpx;
}

.org-stat-item {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 2rpx;
	padding: 6rpx 0;
}

.org-stat-item + .org-stat-item::before {
	content: '';
	position: absolute;
	left: 0;
	top: 20%;
	bottom: 20%;
	width: 1px;
	background: rgba(138, 75, 42, 0.12);
}

.org-stat-value {
	font-family: var(--vus-font-serif);
	font-size: 40rpx;
	line-height: 1.15;
	color: var(--qs-brand-deep);
}

.org-stat-value.warm { color: var(--qs-brand); }
.org-stat-value.green { color: var(--qs-success); }

.org-stat-label {
	font-size: 21rpx;
	letter-spacing: 1rpx;
	color: var(--qs-subtle);
	transition: color 0.2s ease;
}

.org-stat-item.active .org-stat-label {
	color: var(--qs-brand);
	font-weight: 600;
}

.org-stat-item.active {
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
}

/* ---------- 状态 / 空态 ---------- */
.org-status-block,
.org-empty {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
	padding: 44rpx 28rpx;
	border-radius: 26rpx;
	text-align: center;
	color: var(--vus-text-secondary);
	background: rgba(255, 252, 246, 0.9);
	border: 2rpx solid rgba(208, 184, 156, 0.24);
}

.org-empty-title {
	font-family: var(--vus-font-serif);
	font-size: 30rpx;
	color: var(--qs-brand-deep);
}

.org-empty-desc {
	font-size: 23rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.org-secondary-btn {
	width: 200rpx;
	height: 80rpx;
	line-height: 80rpx;
	margin-top: 10rpx;
	border-radius: 18rpx;
	font-size: 24rpx;
	text-align: center;
	color: var(--qs-brand);
	background: rgba(138, 75, 42, 0.06);
	border: 2rpx solid rgba(138, 75, 42, 0.22);
}

/* ---------- 组织档案卡 ---------- */
.org-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.org-list-card {
	position: relative;
	padding: 24rpx 24rpx 18rpx;
	border-radius: 26rpx;
	overflow: hidden;
	background: var(--vus-surface-card);
	border: 2rpx solid rgba(208, 184, 156, 0.28);
	box-shadow: 0 10rpx 26rpx rgba(126, 94, 58, 0.06);
	transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.org-list-card.expanded {
	border-color: rgba(155, 71, 51, 0.35);
	box-shadow: 0 16rpx 34rpx rgba(126, 94, 58, 0.12);
}

.org-list-card:active {
	background: #fdf6ec;
}

/* 右上角：展开 / 收起 */
.org-card-toggle {
	position: absolute;
	top: 18rpx;
	right: 18rpx;
	z-index: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.06);
	border: 2rpx solid rgba(138, 75, 42, 0.16);
	transition: background 0.2s ease, border-color 0.2s ease;
}

.org-card-toggle.open {
	background: rgba(138, 75, 42, 0.14);
	border-color: rgba(138, 75, 42, 0.3);
}

.org-card-chev {
	display: flex;
	align-items: center;
	justify-content: center;
	transition: transform 0.24s ease;
}

.org-card-toggle.open .org-card-chev {
	transform: rotate(180deg);
}

.org-card-main {
	display: flex;
	align-items: flex-start;
	gap: 20rpx;
	padding-right: 66rpx;
}

.org-cover-image {
	width: 112rpx;
	height: 112rpx;
	flex-shrink: 0;
	border-radius: 18rpx;
	background: #efe4d9;
	object-fit: cover;
}

.org-initial {
	display: flex;
	align-items: center;
	justify-content: center;
	font: 700 40rpx/1 var(--vus-font-serif);
	color: var(--qs-brand);
	background: #efe2ce;
	box-shadow: inset 0 0 0 4rpx #f8efe0;
}

.org-user-info {
	flex: 1;
	min-width: 0;
}

.org-user-name-row {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10rpx;
}

.org-user-name {
	font-family: var(--vus-font-serif);
	font-size: 32rpx;
	line-height: 1.35;
	letter-spacing: 1rpx;
	color: var(--qs-brand-deep);
	overflow-wrap: anywhere;
}

/* 印章感方章标签 */
.org-role-tag {
	padding: 1rpx 10rpx;
	border-radius: 6rpx;
	font-size: 19rpx;
	line-height: 1.5;
	letter-spacing: 1rpx;
	color: #9b4733;
	border: 1rpx solid rgba(155, 71, 51, 0.45);
}

.org-role-tag.member {
	color: #5f7d63;
	border-color: rgba(119, 147, 122, 0.55);
}

.org-role-tag.guest {
	color: #8b8177;
	border-color: rgba(160, 150, 138, 0.45);
}

.org-inline-labels {
	display: flex;
	flex-wrap: wrap;
	gap: 6rpx;
	margin-top: 8rpx;
}

.org-mini-label {
	padding: 2rpx 12rpx;
	border-radius: 999rpx;
	font-size: 19rpx;
	line-height: 1.6;
	color: var(--qs-brand);
	background: rgba(138, 75, 42, 0.08);
}

.org-intro {
	display: -webkit-box;
	-webkit-line-clamp: 2;
	-webkit-box-orient: vertical;
	overflow: hidden;
	margin-top: 8rpx;
	font-size: 23rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

.org-meta-line {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 8rpx;
	margin-top: 10rpx;
	font-size: 21rpx;
	letter-spacing: 0.5rpx;
	color: var(--qs-subtle);
}

.org-meta-dot {
	color: rgba(138, 75, 42, 0.35);
}

/* ---------- 展开的入口面板 ---------- */
.org-action-sheet {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 12rpx;
	margin-top: 16rpx;
	padding-top: 16rpx;
	border-top: 1rpx dashed rgba(138, 75, 42, 0.18);
	animation: orgSheetIn 0.22s ease both;
}

@keyframes orgSheetIn {
	from { opacity: 0; transform: translateY(-10rpx); }
	to { opacity: 1; transform: translateY(0); }
}

.org-action-tile {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 16rpx 18rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.035);
	border: 1rpx solid rgba(208, 184, 156, 0.42);
	transition: all 0.18s ease;
}

.org-action-tile:active {
	background: rgba(138, 75, 42, 0.1);
	transform: scale(0.98);
}

.org-action-icon {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
}

.org-action-icon.primary {
	background: var(--qs-action);
	box-shadow: 0 8rpx 18rpx rgba(138, 75, 42, 0.24);
}

.org-action-icon.starred {
	background: rgba(217, 161, 60, 0.16);
}

.org-action-label {
	font-size: 22rpx;
	line-height: 1.3;
	letter-spacing: 1rpx;
	color: var(--qs-brand-deep);
}

/* ---------- 悬浮新建按钮 ---------- */
.org-create-fab {
	position: fixed;
	right: 32rpx;
	bottom: 64rpx;
	z-index: 20;
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 20rpx 32rpx;
	border-radius: 20rpx;
	font-size: 24rpx;
	color: #fffaf0;
	background: linear-gradient(135deg, var(--qs-action) 0%, #7c3a26 100%);
	box-shadow: 0 14rpx 30rpx rgba(124, 58, 38, 0.32);
}

.org-create-fab:active {
	opacity: 0.86;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.org-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 120px;
		box-sizing: border-box;
	}

	.org-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
		gap: 16px;
		align-items: start;
	}

	.org-cover-image {
		width: 74px;
		height: 74px;
		border-radius: 12px;
	}

	.org-list-card {
		padding: 16px 16px 12px;
		border-radius: 16px;
		cursor: pointer;
	}

	.org-card-main {
		padding-right: 34px;
	}

	.org-card-toggle {
		top: 12px;
		right: 12px;
		width: 30px;
		height: 30px;
	}

	.org-action-sheet {
		gap: 8px;
		margin-top: 12px;
		padding-top: 12px;
	}

	.org-action-tile {
		gap: 8px;
		padding: 10px 12px;
		border-radius: 12px;
	}

	.org-action-icon {
		width: 32px;
		height: 32px;
		flex-shrink: 0;
	}

	.org-action-label {
		font-size: 12px;
	}

	.org-create-fab {
		right: calc((100vw - 960px) / 2 + 32px);
		bottom: 100px;
	}

	.org-action-tile:hover,
	.org-list-card:hover {
		background: rgba(138, 75, 42, 0.05);
	}
}
/* #endif */
</style>
