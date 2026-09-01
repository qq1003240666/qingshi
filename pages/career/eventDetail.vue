<template>
	<view class="detail-page">
		<view class="top-nav" :style="{ paddingTop: statusBarHeight + 'px' }">
			<view class="nav-left" @click="goBack">
				<uni-icons type="left" size="22" color="#333"></uni-icons>
			</view>
			<view class="nav-center">
				<image class="nav-avatar" :src="ownerAvatar" mode="aspectFill"></image>
				<text class="nav-name">{{ ownerName }}</text>
			</view>
			<view class="nav-right" @click="goToEditEvent">
				<text v-if="canManageEvent" class="nav-edit-btn">修改</text>
			</view>
		</view>

		<scroll-view class="page-body" scroll-y="true" show-scrollbar="false" :style="{ paddingTop: navBarHeight + 'px' }">
			<view class="media-area" v-if="mediaList.length">
				<swiper class="media-swiper" :indicator-dots="mediaList.length > 1" indicator-color="rgba(255,255,255,0.4)" indicator-active-color="#fff" :circular="true" :current="swiperCurrent" @change="onSwiperChange">
					<swiper-item v-for="(item, idx) in mediaList" :key="idx">
						<view class="media-slide" @click="onMediaTap(idx)">
							<image v-if="item.media_type === 'image'" class="media-image" :src="item.url" mode="aspectFit"></image>
							<template v-else>
								<video
									:id="`video-${idx}`"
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
									<view v-if="pausedVideoIndex !== idx" class="center-pause-btn" @click.stop="onMediaTap(idx)">
										<image class="center-pause-icon" src="/static/base/暂停.png" mode="aspectFit"></image>
									</view>
									<view v-if="pausedVideoIndex === idx" class="center-pause-btn" @click.stop="resumeVideo(idx)">
										<image class="center-pause-icon" src="/static/base/播放.png" mode="aspectFit"></image>
									</view>
									<view class="video-controls-bottom">
										<view class="bottom-control-btn" @click.stop="openVideoPlayer(idx)">
											<image class="control-icon" src="/static/base/全屏.png" mode="aspectFit"></image>
											<text class="fullscreen-label">全屏播放</text>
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
						<text class="fullscreen-back-text">返回</text>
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
					<view class="tag-badge" :style="{ backgroundColor: tagColor + '22', borderColor: tagColor + '44' }">
						<image class="tag-icon" :src="tagIcon" mode="aspectFit"></image>
						<text class="tag-text">{{ tagLabel }}</text>
					</view>
				</view>

				<text class="event-title">{{ eventData.title || '未命名事件' }}</text>

				<view class="event-meta">
					<uni-icons type="calendar" size="16" color="#999"></uni-icons>
					<text class="meta-text">{{ displayDateText }}</text>
				</view>

				<view v-if="eventData.content" class="event-body">
					<text class="body-text" user-select>{{ eventData.content }}</text>
				</view>

				<view v-if="hasLocation" class="location-row" @click="openLocation">
					<uni-icons type="location" size="16" color="#8a6d3b"></uni-icons>
					<text class="location-text">{{ locationText }}</text>
				</view>

				<view v-if="shareUserCardList.length" class="share-section">
					<text class="section-title">共同经历人</text>
					<view class="share-list">
						<view v-for="userItem in shareUserCardList" :key="userItem.uid" class="share-user">
							<image class="share-avatar" :src="userItem.avatar" mode="aspectFill"></image>
							<text class="share-name">{{ userItem.nickname }}</text>
						</view>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="canManageEvent" class="bottom-bar">
			<view class="bottom-btn edit-btn" @click="goToEditEvent">
				<uni-icons type="compose" size="18" color="#8a6d3b"></uni-icons>
				<text>修改</text>
			</view>
			<view class="bottom-btn delete-btn" @click="handleDelete">
				<uni-icons type="trash" size="18" color="#c0392b"></uni-icons>
				<text>删除</text>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { formatCareerDateRange, getCareerTagColor, getCareerTagIcon, getCareerTagLabel, normalizeCareerMediaList } from './useCareerDisplay'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const statusBarHeight = ref(uni.getSystemInfoSync().statusBarHeight || 44)

const navBarHeight = computed(() => statusBarHeight.value + 56)

const eventId = ref('')
const targetUid = ref('')
const eventData = ref({})
const ownerUid = ref('')
const ownerName = ref('')
const ownerAvatar = ref('/static/navigationbar/profile.png')
const ownerManageUidList = ref([])
const defaultAvatar = '/static/navigationbar/profile.png'
const swiperCurrent = ref(0)
const lastTapTime = ref(0)
const fullscreenVideo = ref(null)
const pausedVideoIndex = ref(-1)
let previousVideoIndex = -1

const currentUid = computed(() => String(uni.getStorageSync('myUid') || '').trim())

const canManageEvent = computed(() => {
	const myUid = currentUid.value
	if (!myUid) return false
	return ownerManageUidList.value.includes(myUid)
})

const mediaList = computed(() => normalizeCareerMediaList(eventData.value.media_list || []))
const displayDateText = computed(() => formatCareerDateRange(eventData.value.start_date, eventData.value.end_date, !!eventData.value.is_Stage))
const tagLabel = computed(() => getCareerTagLabel(eventData.value.event_tag || eventData.value.label || 'record'))
const tagIcon = computed(() => getCareerTagIcon(eventData.value.event_tag || eventData.value.label || 'record'))
const tagColor = computed(() => getCareerTagColor(eventData.value.event_tag || eventData.value.label || 'record'))
const hasLocation = computed(() => {
	const loc = eventData.value.location
	if (!loc || typeof loc !== 'object') return false
	return (loc.name || loc.address) && loc.latitude && loc.longitude
})
const locationText = computed(() => {
	const loc = eventData.value.location || {}
	return loc.name || loc.address || ''
})
const shareUserCardList = computed(() => (eventData.value.share_uids || []).map(uid => {
	const userinfo = getCachedUser(uid) || {}
	return {
		uid,
		nickname: userinfo.nickname || `用户${String(uid).slice(-6)}`,
		avatar: userinfo.avatar_display_url || userinfo.avatar || defaultAvatar
	}
}))

async function loadOwnerInfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) return
	const userinfo = await getUserinfo(safeUid)
	if (userinfo?.uid) {
		ownerUid.value = safeUid
		ownerName.value = userinfo.nickname || '未命名'
		ownerAvatar.value = userinfo.avatar_display_url || userinfo.avatar || defaultAvatar
		ownerManageUidList.value = Array.isArray(userinfo.manage_uids)
			? userinfo.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
			: []
	}
}

async function loadEventDetail() {
	const response = await httpRequest('/get_event', { event_id: eventId.value }, { showErrorToast: false })
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '加载事件失败', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 800)
		return
	}
	eventData.value = response.event_data || response.data || {}
	await loadOwnerInfo(eventData.value.of_uid)
	for (const uid of (eventData.value.share_uids || [])) {
		await getUserinfo(uid)
	}
	uni.setStorageSync('careerCurrentEventData', eventData.value)
}

function onMediaTap(index) {
	const item = mediaList.value[index]
	if (item && item.media_type === 'video') {
		toggleVideoPause(index)
		return
	}
	if (item && item.media_type === 'image') {
		const now = Date.now()
		const tapGap = now - lastTapTime.value
		lastTapTime.value = now
		if (tapGap < 300 && tapGap > 0) {
			openImagePreview(index)
		}
	}
}

function toggleVideoPause(index) {
	if (pausedVideoIndex.value === index) {
		resumeVideo(index)
		return
	}
	if (pausedVideoIndex.value >= 0) {
		resumeVideo(pausedVideoIndex.value)
	}
	const ctx = uni.createVideoContext(`video-${index}`)
	ctx.pause()
	pausedVideoIndex.value = index
}

function resumeVideo(index) {
	const ctx = uni.createVideoContext(`video-${index}`)
	ctx.play()
	pausedVideoIndex.value = -1
}

async function openImagePreview(index) {
	const urls = mediaList.value.filter(item => item.media_type === 'image').map(item => item.url)
	await previewCachedImageUrls({ current: urls[index] || urls[0], urls })
}

function openVideoPlayer(index) {
	pauseCurrentVideo()
	fullscreenVideo.value = mediaList.value[index]
}

function closeVideoPlayer() {
	fullscreenVideo.value = null
	setTimeout(() => playCurrentVideo(swiperCurrent.value), 200)
}

function pauseCurrentVideo() {
	if (previousVideoIndex >= 0) {
		const ctx = uni.createVideoContext(`video-${previousVideoIndex}`)
		ctx.pause()
	}
}

function onSwiperChange(e) {
	const current = e.detail.current
	swiperCurrent.value = current
	playCurrentVideo(current)
}

function playCurrentVideo(index) {
	if (previousVideoIndex >= 0) {
		const prevCtx = uni.createVideoContext(`video-${previousVideoIndex}`)
		prevCtx.pause()
	}
	const item = mediaList.value[index]
	if (item && item.media_type === 'video') {
		const ctx = uni.createVideoContext(`video-${index}`)
		ctx.play()
		previousVideoIndex = index
	} else {
		previousVideoIndex = -1
	}
}

function openLocation() {
	const loc = eventData.value.location || {}
	uni.openLocation({
		latitude: Number(loc.latitude || 0),
		longitude: Number(loc.longitude || 0),
		name: loc.name || '',
		address: loc.address || '',
		scale: 16
	})
}

function goToEditEvent() {
	if (!canManageEvent.value) return
	uni.navigateTo({ url: `/pages/career/editEvent?event_id=${eventId.value}&uid=${ownerUid.value}` })
}

function handleDelete() {
	if (!canManageEvent.value) return
	uni.showModal({
		title: '确认删除',
		content: '删除后，这条事件将从生涯时间轴中移除。',
		confirmColor: '#c0392b',
		async success(res) {
			if (!res.confirm) return
			const response = await httpRequest('/delete_event', { event_id: eventId.value })
			if (response.code !== 200) {
				uni.showToast({ title: response.message || '删除失败', icon: 'none' })
				return
			}
			uni.removeStorageSync('careerCurrentEventData')
			uni.$emit('career-event-deleted', { target_uid: targetUid.value, uid: targetUid.value, event_id: eventId.value })
			uni.showToast({ title: '已删除', icon: 'success' })
			setTimeout(() => uni.navigateBack(), 700)
		}
	})
}

function goBack() {
	uni.navigateBack()
}

onLoad(async options => {
	eventId.value = String(options?.event_id || '').trim()
	targetUid.value = String(options?.uid || uni.getStorageSync('myUid') || '').trim()
	if (!eventId.value) {
		uni.showToast({ title: '缺少 event_id', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 600)
		return
	}
	await loadEventDetail()
})
</script>

<style scoped>
.detail-page {
	width: 100vw;
	min-height: 100vh;
	background: linear-gradient(180deg, #f8f3ea 0%, #efe4d1 100%);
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
	font-size: 28rpx;
	font-weight: 600;
	color: #5d4037;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.nav-right {
	min-width: 80rpx;
	display: flex;
	justify-content: flex-end;
}

.nav-edit-btn {
	font-size: 26rpx;
	font-weight: 600;
	color: #8a6d3b;
	padding: 8rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
}

.page-body {
	height: 100vh;
	padding-bottom: calc(140rpx + env(safe-area-inset-bottom));
}

.media-area {
	width: 100vw;
	height: 50vh;
	background: #f5f5f5;
}

.media-swiper {
	width: 100%;
	height: 100%;
}

.media-image {
	width: 100%;
	height: 100%;
}

.media-video {
	width: 100%;
	height: 100%;
}

.media-slide {
	width: 100%;
	height: 100%;
	background: #000;
	display: flex;
	align-items: center;
	justify-content: center;
}

.media-image {
	width: 100%;
	height: 100%;
}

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

.fullscreen-label {
	font-size: 24rpx;
	color: #fff;
	font-weight: 500;
}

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

.fullscreen-back-text {
	font-size: 26rpx;
	color: #fff;
	font-weight: 600;
}

.fullscreen-video {
	width: 100%;
	height: 100%;
}

.content-area {
	padding: 28rpx 28rpx 0;
}

.tag-row {
	margin-bottom: 16rpx;
}

.tag-badge {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	border: 1rpx solid;
}

.tag-icon {
	width: 28rpx;
	height: 28rpx;
}

.tag-text {
	font-size: 22rpx;
	font-weight: 600;
	color: #5f3e28;
}

.event-title {
	display: block;
	font-size: 36rpx;
	font-weight: 700;
	color: #5d4037;
	line-height: 1.4;
	margin-bottom: 14rpx;
}

.event-meta {
	display: flex;
	align-items: center;
	gap: 8rpx;
	margin-bottom: 20rpx;
}

.meta-text {
	font-size: 24rpx;
	color: #9c8879;
}

.event-body {
	padding: 24rpx;
	margin-bottom: 20rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 16rpx;
	overflow: hidden;
	word-break: break-all;
	overflow-wrap: break-word;
}

.body-text {
	display: block;
	font-size: 28rpx;
	line-height: 1.8;
	color: #7a6358;
	word-break: break-all;
	overflow-wrap: break-word;
}

.location-row {
	display: flex;
	align-items: center;
	gap: 8rpx;
	margin-bottom: 20rpx;
	padding: 16rpx 20rpx;
	background: rgba(138, 109, 59, 0.04);
	border-radius: 12rpx;
}

.location-text {
	font-size: 24rpx;
	color: #8a6d3b;
	flex: 1;
}

.share-section {
	margin-bottom: 20rpx;
}

.section-title {
	display: block;
	font-size: 26rpx;
	font-weight: 600;
	color: #5d4037;
	margin-bottom: 14rpx;
}

.share-list {
	display: flex;
	flex-wrap: wrap;
	gap: 16rpx;
}

.share-user {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx 16rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
	border-radius: 999rpx;
}

.share-avatar {
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
}

.share-name {
	font-size: 24rpx;
	color: #5f3e28;
}

.bottom-bar {
	position: fixed;
	bottom: 0;
	left: 0;
	right: 0;
	z-index: 40;
	display: flex;
	gap: 20rpx;
	padding: 20rpx 28rpx calc(20rpx + env(safe-area-inset-bottom));
}

.bottom-btn {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 22rpx 0;
	border-radius: 16rpx;
	font-size: 28rpx;
	font-weight: 600;
}

.edit-btn {
	background: rgba(138, 109, 59, 0.06);
	color: #8a6d3b;
	border: 1rpx solid rgba(138, 109, 59, 0.15);
}

.delete-btn {
	background: rgba(192, 57, 43, 0.04);
	color: #c0392b;
	border: 1rpx solid rgba(192, 57, 43, 0.12);
}
</style>
