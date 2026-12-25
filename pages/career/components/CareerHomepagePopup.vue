<template>
	<view v-if="visible" class="homepage-popup-overlay" @click="closePopup">
		<view class="homepage-popup-dialog" @click.stop>
			<view class="homepage-popup-header">
				<text class="homepage-popup-title vus-fw-700">个人主页</text>
				<view class="homepage-popup-close" @click="closePopup">×</view>
			</view>
			<view class="homepage-popup-tabs">
				<view class="homepage-popup-tab vus-text-center" :class="{ active: activeTab === 0 }" @click="activeTab = 0">已有主页</view>
				<view class="homepage-popup-tab vus-text-center" :class="{ active: activeTab === 1 }" @click="activeTab = 1">新建主页</view>
			</view>
			<view v-if="activeTab === 0" class="homepage-list-wrap">
				<view v-if="listLoading" class="homepage-list-status vus-text-center">加载中...</view>
				<view v-else-if="!homepageList.length" class="homepage-list-status vus-text-center">{{ emptyText }}</view>
				<scroll-view v-else scroll-y class="homepage-list-scroll" show-scrollbar="false">
					<view class="homepage-list">
						<view
							v-for="item in homepageList"
							:key="item.homepage_id"
							class="homepage-card vus-radius-16"
							@click="visitHomepage(item)"
						>
							<image v-if="item.cover_url" class="homepage-card-cover" :src="item.cover_url" mode="aspectFill"></image>
							<view v-else class="homepage-card-cover homepage-card-cover-placeholder">
								<text class="homepage-card-cover-text vus-fs-12">{{ getTitleInitial(item.title) }}</text>
							</view>
							<view class="homepage-card-info">
								<text class="homepage-card-title vus-fw-600">{{ item.title || '未命名主页' }}</text>
								<text v-if="item.description" class="homepage-card-desc">{{ item.description }}</text>
								<text class="homepage-card-meta">v{{ item.version || 1 }} · 访问 {{ item.view_count || 0 }} 次</text>
							</view>
							<view class="homepage-card-btn">访问</view>
						</view>
					</view>
				</scroll-view>
			</view>
			<view v-else class="homepage-create-entry">
				<text class="homepage-create-desc vus-text-center">制作一个静态主页压缩包，审核通过后即可在生涯页直接访问。</text>
				<text v-if="!canManage" class="homepage-create-tip vus-text-center">暂无该用户的主页管理权限</text>
				<view class="homepage-create-btn vus-fw-600" :class="{ disabled: !canManage }" @click="handleCreate">
					<text class="vus-fs-13 vus-fw-700">新建个人主页</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { httpRequest } from '@/utils/request'
import { logInfo } from '@/utils/logger'

const props = defineProps({
	visible: { type: Boolean, default: false },
	targetUid: { type: String, default: '' }
})

const emit = defineEmits(['update:visible', 'create'])

const activeTab = ref(0)
const listLoading = ref(false)
const homepageList = ref([])
const canManage = ref(false)
const emptyText = ref('TA 还没有已发布的主页')

let requestSeq = 0

function closePopup() {
	emit('update:visible', false)
}

function getTitleInitial(title) {
	return String(title || '主').trim().slice(0, 1) || '主'
}

async function loadHomepageList() {
	const targetUid = String(props.targetUid || '').trim()
	if (!targetUid) {
		homepageList.value = []
		canManage.value = false
		emptyText.value = '暂无可访问的主页'
		return
	}
	const requestId = ++requestSeq
	listLoading.value = true
	try {
		const response = await httpRequest('/homepage/get_career_homepage_list', { target_uid: targetUid }, { method: 'POST', needToken: true, showErrorToast: false })
		if (requestId !== requestSeq) {
			return
		}
		if (response?.code === 200) {
			homepageList.value = Array.isArray(response?.data?.homepage_list) ? response.data.homepage_list : []
			canManage.value = Boolean(response?.data?.can_manage)
		} else {
			homepageList.value = []
			canManage.value = false
		}
	} catch (error) {
		if (requestId === requestSeq) {
			homepageList.value = []
			canManage.value = false
		}
		logInfo('加载生涯页主页列表失败', { error: String(error?.message || error) })
	} finally {
		if (requestId === requestSeq) {
			listLoading.value = false
		}
	}
}

watch(() => props.visible, (visible) => {
	if (visible) {
		activeTab.value = 0
		loadHomepageList()
	}
})

watch(() => props.targetUid, () => {
	if (props.visible) {
		loadHomepageList()
	}
})

function visitHomepage(item) {
	const homepageId = String(item?.homepage_id || '').trim()
	if (!homepageId) {
		uni.showToast({ title: '主页信息异常', icon: 'none' })
		return
	}
	closePopup()
	uni.navigateTo({ url: `/pages/discover/mySpace/webview?homepage_id=${encodeURIComponent(homepageId)}` })
}

function handleCreate() {
	if (!canManage.value) {
		uni.showToast({ title: '暂无该用户的主页管理权限', icon: 'none' })
		return
	}
	emit('create')
}
</script>

<style scoped>
.homepage-popup-overlay {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 50;
}

.homepage-popup-dialog {
	width: 100%;
	height: 68vh;
	background: var(--vus-bg-card);
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx 24rpx calc(28rpx + env(safe-area-inset-bottom));
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
}

.homepage-popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 20rpx;
}

.homepage-popup-title {
	font-size: 32rpx;
	color: var(--vus-primary-dark);
}

.homepage-popup-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 40rpx;
	color: var(--vus-text-secondary);
}

.homepage-popup-tabs {
	display: flex;
	margin-bottom: 20rpx;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
	padding: 6rpx;
}

.homepage-popup-tab {
	flex: 1;
	padding: 14rpx;
	font-size: 24rpx;
	color: var(--vus-text-muted);
	border-radius: 999rpx;
}

.homepage-popup-tab.active {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
}

.homepage-list-wrap {
	height: 520rpx;
	overflow: hidden;
}

.homepage-list-scroll {
	height: 520rpx;
}

.homepage-list-status {
	padding: 60rpx 0;
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}

.homepage-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
	padding-bottom: 8rpx;
}

.homepage-card {
	display: flex;
	align-items: center;
	gap: 18rpx;
	padding: 20rpx;
	background: var(--vus-bg-page);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
}

.homepage-card-cover {
	width: 88rpx;
	height: 88rpx;
	border-radius: 14rpx;
	background: var(--vus-bg-deep);
	flex-shrink: 0;
}

.homepage-card-cover-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.homepage-card-cover-text {
	color: var(--vus-primary);
	font-weight: 700;
}

.homepage-card-info {
	flex: 1;
	min-width: 0;
}

.homepage-card-title {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	display: block;
}

.homepage-card-desc {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	margin-top: 4rpx;
	display: block;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.homepage-card-meta {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	margin-top: 6rpx;
	display: block;
}

.homepage-card-btn {
	flex-shrink: 0;
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.2);
	background: rgba(255, 253, 249, 0.9);
	color: var(--vus-primary);
}

.homepage-create-entry {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 24rpx;
	padding: 40rpx 0;
}

.homepage-create-desc {
	font-size: 26rpx;
	color: var(--vus-text-secondary);
	line-height: 1.6;
}

.homepage-create-tip {
	font-size: 22rpx;
	color: #c0392b;
}

.homepage-create-btn {
	padding: 20rpx 48rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
	box-shadow: 0 8rpx 20rpx rgba(138, 109, 59, 0.2);
}

.homepage-create-btn.disabled {
	background: #d8ccbd;
	box-shadow: none;
}

.homepage-popup-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.homepage-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.homepage-popup-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.homepage-card { border-radius: 14px; padding: 14px; }
}
</style>
