<template>
	<view class="detail-page">
		<view class="top-nav" :style="{ paddingTop: statusBarHeight + 'px' }">
			<view class="nav-left" @click="goBack">
				<uni-icons type="left" size="22" color="#333"></uni-icons>
			</view>
			<view class="nav-center">
				<image class="nav-avatar" :src="navAvatar" mode="aspectFill"></image>
				<text class="nav-name vus-fs-13 vus-fw-600">{{ navTitle }}</text>
			</view>
			<view class="nav-right"></view>
		</view>

		<scroll-view class="page-body" scroll-y="true" show-scrollbar="false" :style="{ paddingTop: navBarHeight + 'px' }">
			<view v-if="capsuleData">
				<view class="media-area" v-if="allMediaList.length">
					<swiper class="media-swiper" :indicator-dots="allMediaList.length > 1" indicator-color="rgba(255,255,255,0.4)" indicator-active-color="#fff" :circular="true" :current="swiperCurrent" @change="onSwiperChange">
						<swiper-item v-for="(item, idx) in allMediaList" :key="idx">
							<view class="media-slide" @click="onMediaTap(idx)">
								<image v-if="item.media_type === 'image'" class="media-image" :src="item.url" mode="aspectFit"></image>
								<template v-else>
									<video
										:id="`capsule-video-${idx}`"
										class="media-video"
										:src="item.url"
										:controls="false"
										:autoplay="true"
										:loop="true"
										:show-progress="false"
										:enable-progress-gesture="false"
										object-fit="contain"
									></video>
									<view class="video-touch-layer" @click.stop="onMediaTap(idx)">
										<view v-if="pausedVideoIndex !== idx" class="center-pause-btn" @click.stop="toggleVideoPause(idx)">
											<image class="center-pause-icon" src="/static/base/暂停.png" mode="aspectFit"></image>
										</view>
										<view v-if="pausedVideoIndex === idx" class="center-pause-btn" @click.stop="resumeVideo(idx)">
											<image class="center-pause-icon" src="/static/base/播放.png" mode="aspectFit"></image>
										</view>
										<view class="video-controls-bottom">
											<view class="bottom-control-btn" @click.stop="openVideoPlayer(idx)">
												<image class="control-icon" src="/static/base/全屏.png" mode="aspectFit"></image>
												<text class="fullscreen-label vus-fs-10">全屏播放</text>
											</view>
										</view>
									</view>
								</template>
							</view>
						</swiper-item>
					</swiper>
				</view>

				<view v-if="fullscreenVideo" class="video-fullscreen">
					<view class="video-fullscreen-header">
						<view class="fullscreen-back-btn" @click="closeVideoPlayer">
							<uni-icons type="back" size="22" color="#fff"></uni-icons>
							<text class="fullscreen-back-text vus-fs-13 vus-fw-600">返回</text>
						</view>
					</view>
					<video
						class="fullscreen-video"
						:src="fullscreenVideo.url"
						:controls="true"
						:autoplay="true"
						:direction="0"
						object-fit="contain"
					></video>
				</view>

				<view class="content-area">
					<view class="tag-row">
						<view class="tag-badge"><text class="vus-fs-10 vus-fw-600">{{ getCapsuleTypeText(capsuleData) }}</text></view>
						<view class="status-badge" :class="capsuleData.is_unlocked ? 'delivered' : 'pending'">
							<text class="vus-fs-10 vus-fw-600">{{ capsuleData.is_unlocked ? '已解锁' : '待解锁' }}</text>
						</view>
					</view>

					<text class="event-title vus-fw-700">{{ capsuleData.title || '时光胶囊' }}</text>

					<view v-if="capsuleData.can_view_content && capsuleData.text_content" class="event-body">
						<text class="body-text vus-fs-13" user-select>{{ capsuleData.text_content }}</text>
					</view>

					<view v-if="!capsuleData.can_view_content" class="event-body sealed-body">
						<text class="sealed-title vus-fs-13 vus-fw-700">胶囊尚未解锁</text>
						<text class="sealed-desc vus-fs-12">到 {{ capsuleData.unlock_date }} 后可以查看完整内容。</text>
					</view>

					<view class="info-card">
						<text class="section-title vus-fs-12 vus-fw-600">胶囊信息</text>
						<view class="info-list">
							<view v-if="source === 'send'" class="info-row">
								<text class="info-label vus-fs-10">标题</text>
								<text class="info-text vus-fs-10">{{ capsuleData.title || '--' }}</text>
							</view>
							<view class="info-row">
								<text class="info-label vus-fs-10">发送人</text>
								<text class="info-text vus-fs-10">{{ getUserDisplay(capsuleData.sender_uid).name }}</text>
							</view>
							<view class="info-row">
								<text class="info-label vus-fs-10">接收人</text>
								<text class="info-text vus-fs-10">{{ receiverNamesText }}</text>
							</view>
							<view class="info-row">
								<text class="info-label vus-fs-10">解锁时间</text>
								<text class="info-text vus-fs-10">{{ formatDateTime(capsuleData.unlock_at || capsuleData.unlock_date) }}</text>
							</view>
							<view class="info-row">
								<text class="info-label vus-fs-10">创建时间</text>
								<text class="info-text vus-fs-10">{{ formatDateTime(capsuleData.create_time) }}</text>
							</view>
						</view>
					</view>
				</view>

				<view v-if="source === 'send'" class="bottom-bar">
					<view class="bottom-btn delete-btn" @click="handleDeleteCapsule">
						<uni-icons type="trash" size="18" color="#c0392b"></uni-icons>
						<text class="vus-fs-13 vus-fw-600">删除</text>
					</view>
				</view>
			</view>

			<view v-else class="loading-block">
				<text class="vus-fs-13">{{ loadingText }}</text>
			</view>
		</scroll-view>

		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import { getOptimizedImageUrl } from '@/utils/image'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import {
	deleteTimeCapsule,
	formatDateTime,
	getCapsuleTypeText,
	getTimeCapsuleDetail,
	getUserDisplay,
	markTimeCapsuleRead
} from './shared'

const statusBarHeight = ref(uni.getSystemInfoSync().statusBarHeight || 44)
const navBarHeight = computed(() => statusBarHeight.value + 56)

const source = ref('send')
const loadingText = ref('正在加载胶囊详情...')
const capsuleData = ref(null)
const deleting = ref(false)
const swiperCurrent = ref(0)
const pausedVideoIndex = ref(-1)
const fullscreenVideo = ref(null)
let previousVideoIndex = -1

const senderDisplay = computed(() => getUserDisplay(capsuleData.value?.sender_uid || ''))
const navTitle = computed(() => source.value === 'receive' ? `来自 ${senderDisplay.value.name}` : '我的胶囊')
const navAvatar = computed(() => source.value === 'receive' ? senderDisplay.value.avatar : (getUserDisplay(capsuleData.value?.sender_uid || '').avatar || '/static/navigationbar/profile.png'))

const allMediaList = computed(() => {
	if (!capsuleData.value?.media_list) return []
	return capsuleData.value.media_list.map(item => ({
		...item,
		url: String(item?.media_type || '').trim() === 'image' ? getContentImageUrl(item.url) : item.url
	}))
})

const imageMediaList = computed(() => allMediaList.value.filter(item => String(item?.media_type || '').trim() !== 'video'))

const receiverNamesText = computed(() => {
	const receiverUidList = Array.isArray(capsuleData.value?.receiver_uid_list) ? capsuleData.value.receiver_uid_list : []
	if (!receiverUidList.length) return '--'
	return receiverUidList.map(uid => getUserDisplay(uid).name).join('、')
})

function getContentImageUrl(url = '') {
	return getOptimizedImageUrl(url, { width: 400, quality: 70, format: 'webp' })
}

function goBack() { uni.navigateBack({ fail: () => uni.switchTab({ url: '/pages/discover/discover' }) }) }

function onSwiperChange(e) {
	const current = e.detail.current
	swiperCurrent.value = current
	playCurrentVideo(current)
}

function onMediaTap(index) {
	const item = allMediaList.value[index]
	if (item && item.media_type === 'video') {
		toggleVideoPause(index)
		return
	}
	if (item && item.media_type === 'image') previewImage(index)
}

function toggleVideoPause(index) {
	if (pausedVideoIndex.value === index) {
		resumeVideo(index)
		return
	}
	if (pausedVideoIndex.value >= 0) resumeVideo(pausedVideoIndex.value)
	const ctx = uni.createVideoContext(`capsule-video-${index}`)
	ctx.pause()
	pausedVideoIndex.value = index
}

function resumeVideo(index) {
	const ctx = uni.createVideoContext(`capsule-video-${index}`)
	ctx.play()
	pausedVideoIndex.value = -1
}

function openVideoPlayer(index) {
	pauseCurrentVideo()
	fullscreenVideo.value = allMediaList.value[index]
}

function closeVideoPlayer() {
	fullscreenVideo.value = null
	setTimeout(() => playCurrentVideo(swiperCurrent.value), 200)
}

function pauseCurrentVideo() {
	if (previousVideoIndex >= 0) {
		const ctx = uni.createVideoContext(`capsule-video-${previousVideoIndex}`)
		ctx.pause()
	}
}

function playCurrentVideo(index) {
	if (previousVideoIndex >= 0 && previousVideoIndex !== index) {
		const prevCtx = uni.createVideoContext(`capsule-video-${previousVideoIndex}`)
		prevCtx.pause()
	}
	const item = allMediaList.value[index]
	if (item && item.media_type === 'video') {
		const ctx = uni.createVideoContext(`capsule-video-${index}`)
		ctx.play()
		previousVideoIndex = index
	} else {
		previousVideoIndex = -1
	}
}

async function previewImage(index) {
	const urls = imageMediaList.value.map(item => item.url).filter(Boolean)
	if (!urls.length) return
	await previewCachedImageUrls({ current: urls[index] || urls[0], urls })
}

async function handleDeleteCapsule() {
	if (!capsuleData.value?.capsule_id || deleting.value) return
	const confirmed = await new Promise(resolve => {
		uni.showModal({
			title: '删除胶囊',
			content: '删除后将同步移除关联媒体和接收关系，当前版本不支持恢复，确定删除吗？',
			confirmText: '删除',
			cancelText: '取消',
			success: res => resolve(!!res.confirm),
			fail: () => resolve(false)
		})
	})
	if (!confirmed) return
	deleting.value = true
	try {
		const response = await deleteTimeCapsule(capsuleData.value.capsule_id)
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '删除失败', icon: 'none' })
			return
		}
		uni.showToast({ title: '胶囊已删除', icon: 'success' })
		setTimeout(() => {
			// 上一页就是胶囊列表时直接返回：redirectTo 会在栈里再压一个列表页，
			// 导致返回时又回到列表（看起来像没返回）。列表页 onShow 会重新拉数据。
			const pages = getCurrentPages()
			const prevRoute = pages.length > 1 ? String(pages[pages.length - 2].route || '') : ''
			if (prevRoute === 'pages/discover/timeCapsule/list') {
				uni.navigateBack({ delta: 1 })
			} else {
				uni.redirectTo({ url: '/pages/discover/timeCapsule/list' })
			}
		}, 320)
	} finally {
		deleting.value = false
	}
}

onLoad(async options => {
	source.value = options?.source === 'receive' ? 'receive' : 'send'
	try {
		const detailData = await getTimeCapsuleDetail(String(options?.capsule_id || ''), source.value)
		if (!detailData) {
			loadingText.value = '未找到胶囊详情'
			uni.showToast({ title: '未找到胶囊详情', icon: 'none' })
			setTimeout(() => uni.navigateBack(), 380)
			return
		}
		capsuleData.value = detailData
		if (source.value === 'receive' && detailData.can_view_content && !detailData.is_read) {
			const markResult = await markTimeCapsuleRead(detailData.capsule_id)
			if (markResult?.code === 200) {
				capsuleData.value.is_read = true
				capsuleData.value.read_status = 'read'
				capsuleData.value.read_at = markResult?.data?.read_at || markResult?.read_at || ''
			}
		}
	} catch (error) {
		loadingText.value = '胶囊详情加载失败'
		uni.showToast({ title: '胶囊详情加载失败', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 380)
	}
})
</script>

<style scoped>
.detail-page {
	width: 100vw;
	min-height: 100vh;
	background: linear-gradient(180deg, var(--vus-bg-panel) 0%, var(--vus-bg-deep) 100%);
	position: relative;
}

.top-nav {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	z-index: 50;
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 12rpx 24rpx;
	background: rgba(245, 236, 222, 0.96);
	backdrop-filter: blur(12px);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.08);
}

.nav-left {
	width: 64rpx;
	height: 64rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
}

.nav-center {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex: 1;
	min-width: 0;
	padding: 0 16rpx;
}

.nav-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	flex-shrink: 0;
}

.nav-name {
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.nav-right {
	min-width: 80rpx;
	display: flex;
	justify-content: flex-end;
}

.page-body { height: 100vh; }

.media-area {
	width: 100vw;
	height: 50vh;
	background: #f5f5f5;
}

.media-swiper { width: 100%; height: 100%; }

.media-slide {
	width: 100%;
	height: 100%;
	background: #000;
	display: flex;
	align-items: center;
	justify-content: center;
}

.media-image { width: 100%; height: 100%; }
.media-video { width: 100%; height: 100%; }

.video-touch-layer {
	position: absolute;
	inset: 0;
	display: flex;
	align-items: center;
	justify-content: center;
}

.center-pause-btn {
	display: flex;
	align-items: center;
	justify-content: center;
}

.center-pause-icon {
	width: 100rpx;
	height: 100rpx;
	opacity: 0.5;
}

.video-controls-bottom {
	position: absolute;
	bottom: 60rpx;
	left: 50%;
	transform: translateX(-50%);
	display: flex;
	align-items: center;
}

.bottom-control-btn {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 14rpx 28rpx;
	border-radius: 999rpx;
	background: rgba(0, 0, 0, 0.5);
	backdrop-filter: blur(8px);
}

.control-icon {
	width: 36rpx;
	height: 36rpx;
}

.fullscreen-label { color: #fff; }

.video-fullscreen {
	position: fixed;
	inset: 0;
	z-index: 100;
	background: #000;
}

.video-fullscreen-header {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	z-index: 10;
	display: flex;
	align-items: center;
	justify-content: flex-start;
	padding: calc(var(--status-bar-height, 44px) + 12rpx) 24rpx 12rpx;
	background: linear-gradient(180deg, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0) 100%);
}

.fullscreen-back-btn {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.18);
}

.fullscreen-back-text { color: #fff; }
.fullscreen-video { width: 100%; height: 100%; }

.content-area { padding: 28rpx 28rpx 40rpx; }

.tag-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin-bottom: 16rpx;
}

.tag-badge {
	display: inline-flex;
	align-items: center;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	color: #5f3e28;
	background: rgba(138, 109, 59, 0.08);
}

.status-badge {
	display: inline-flex;
	align-items: center;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
}

.status-badge.pending { background: #f5ecdf; color: #8a653b; }
.status-badge.delivered { background: #e2f2ea; color: #2f7c58; }

.event-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	display: block;
	font-size: 36rpx;
	color: var(--vus-primary-dark);
	line-height: 1.4;
	margin-bottom: 20rpx;
}

.event-body {
	padding: 24rpx;
	margin-bottom: 20rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 16rpx;
}

.body-text {
	line-height: 1.8;
	color: var(--vus-text-muted);
}

.sealed-body {
	border-top: 5rpx double #cbb28f;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
	padding: 40rpx 24rpx;
	text-align: center;
}

.sealed-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere; color: var(--vus-primary-dark); }
.sealed-desc { line-height: 1.7; color: var(--vus-text-secondary); }

.info-card {
	padding: 24rpx;
	margin-bottom: 20rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
	border-radius: 16rpx;
}

.section-title {
	display: block;
	color: var(--vus-primary-dark);
	margin-bottom: 18rpx;
}

.info-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.info-row {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
}

.info-label {
	width: 140rpx;
	flex-shrink: 0;
	color: #9c8879;
}

.info-text {
	flex: 1;
	min-width: 0;
	line-height: 1.6;
	color: var(--vus-primary-dark);
	word-break: break-all;
}

.loading-block {
	padding: 80rpx 28rpx;
	text-align: center;
	color: #8a7868;
}

.bottom-bar {
	display: flex;
	gap: 20rpx;
	padding: 20rpx 0 28rpx;
}

.bottom-btn {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 22rpx 0;
	border-radius: 16rpx;
}

.delete-btn {
	background: rgba(192, 57, 43, 0.04);
	color: #c0392b;
	border: 1rpx solid rgba(192, 57, 43, 0.12);
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.detail-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.top-nav {
		left: 0;
		right: 0;
		max-width: 960px;
		margin: 0 auto;
		padding-left: 32px;
		padding-right: 32px;
		box-sizing: border-box;
	}

	.media-area {
		width: 100%;
		height: 420px;
		max-width: 960px;
		margin: 0 auto;
	}

	.content-area {
		width: 100%;
		max-width: 760px;
		margin: 0 auto;
		padding: 24px 32px 40px;
		box-sizing: border-box;
	}
}
/* #endif */

.info-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.info-card { border-radius: 14px; padding: 14px; }
}
.info-card {border:var(--qs-stroke);background:#fffaf3}
.sealed-body {padding:28px 18px;background:linear-gradient(#fffaf3,#f2e3cc);border-radius:16px}
.event-title,.sealed-title {font-family:var(--vus-font-serif)}
</style>
