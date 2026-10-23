<template>
	<view class="detail-page">
		<view class="top-nav" :style="{ paddingTop: statusBarHeight + 'px' }">
			<view class="nav-left" @click="goBack">
				<uni-icons type="left" size="22" color="#5d4037"></uni-icons>
			</view>
			<view class="nav-center">
				<image class="nav-avatar" :src="ownerAvatar" mode="aspectFill"></image>
				<text class="nav-name">{{ ownerName }}</text>
			</view>
			<view class="nav-right">
				<text v-if="canManageEvent" class="nav-edit-btn" @click="goToEditEvent">修改</text>
			</view>
		</view>

		<scroll-view class="page-body" scroll-y="true" show-scrollbar="false" :style="{ paddingTop: navBarHeight + 'px' }">
			<view class="media-area" v-if="mediaList.length">
				<swiper
					class="media-swiper"
					:indicator-dots="mediaList.length > 1"
					indicator-color="rgba(255,255,255,0.4)"
					indicator-active-color="#fff"
					:circular="true"
					:current="swiperCurrent"
					@change="onSwiperChange"
				>
					<swiper-item v-for="(item, idx) in mediaList" :key="idx">
						<view class="media-slide">
							<!-- 图片 -->
							<block v-if="item.media_type === 'image'">
								<image class="media-image" :src="item.url" mode="aspectFit" @click="onImageTap(idx)"></image>
								<view class="image-fullscreen-btn" @click="openImagePreview(idx)">
									<image class="image-fullscreen-icon" src="/static/base/全屏.png" mode="aspectFit"></image>
								</view>
							</block>
							<!-- 视频 -->
							<template v-else>
								<video
									:id="`video-${idx}`"
									class="media-video"
									:src="item.url"
									:controls="false"
									:autoplay="false"
									:loop="true"
									:show-progress="false"
									:enable-progress-gesture="false"
									object-fit="contain"
									@click="toggleVideoPlay(idx)"
								></video>
								<!-- 全屏按钮（右上角） -->
								<view class="video-fullscreen-btn" @click.stop="openVideoPlayer(idx)">
									<image class="video-fullscreen-icon" src="/static/base/全屏.png" mode="aspectFit"></image>
								</view>
								<!-- 播放/暂停遮罩（居中） -->
								<view class="video-overlay" @click="toggleVideoPlay(idx)">
									<view v-if="playingVideoIndex !== idx" class="video-play-icon">
										<image class="video-play-img" src="/static/base/播放.png" mode="aspectFit"></image>
									</view>
								</view>
							</template>
						</view>
					</swiper-item>
				</swiper>
				<!-- 媒体计数 -->
				<view v-if="mediaList.length > 1" class="media-counter">
					<text>{{ swiperCurrent + 1 }}/{{ mediaList.length }}</text>
				</view>
			</view>

			<!-- 全屏视频播放 -->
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
					<view class="tag-badge" :style="{ backgroundColor: tagColor + '1a', borderColor: tagColor + '33', color: tagColor }">
						<image class="tag-icon" :src="tagIcon" mode="aspectFit"></image>
						<text class="tag-text">{{ tagLabel }}</text>
					</view>
				</view>

				<text class="event-title">{{ eventData.title || '未命名事件' }}</text>

				<view class="event-meta">
					<uni-icons type="calendar" size="16" color="#b8a698"></uni-icons>
					<text class="meta-text">{{ displayDateText }}</text>
				</view>

				<view v-if="eventData.content" class="event-body">
					<text class="body-text" user-select>{{ eventData.content }}</text>
				</view>

				<view v-if="hasLocation" class="location-row" @click="openLocation">
					<view class="location-icon-wrap">
						<uni-icons type="location" size="16" color="#8a6d3b"></uni-icons>
					</view>
					<text class="location-text">{{ locationText }}</text>
					<uni-icons type="right" size="14" color="#c4b8a8"></uni-icons>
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
				<uni-icons type="trash" size="18" color="#fff"></uni-icons>
				<text>删除</text>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import { formatCareerDateRange, getCareerTagColor, getCareerTagIcon, getCareerTagLabel, normalizeCareerMediaList } from '../useCareerDisplay'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import { APP_CONFIG } from '@/config/app'

const statusBarHeight = ref(uni.getSystemInfoSync().statusBarHeight || 44)
const navBarHeight = computed(() => statusBarHeight.value + 56)

const eventId = ref('')
const targetUid = ref('')
const isOrganizationMode = ref(false)
const orgId = ref('')
const eventData = ref({})
const ownerUid = ref('')
const ownerName = ref('')
const ownerAvatar = ref('/static/navigationbar/profile.png')
const ownerManageUidList = ref([])
const defaultAvatar = '/static/navigationbar/profile.png'
const swiperCurrent = ref(0)
const fullscreenVideo = ref(null)
const playingVideoIndex = ref(-1)
let previousVideoIndex = -1

const currentUid = computed(() => String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim())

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
	if (safeUid.startsWith('org_')) {
		const orgProfile = await getOrgInfo(safeUid).catch(() => null)
		if (orgProfile?.org_id) {
			isOrganizationMode.value = true
			orgId.value = safeUid
			ownerUid.value = safeUid
			ownerName.value = orgProfile.org_name || '未命名组织'
			ownerAvatar.value = orgProfile.avatar_display_url || orgProfile.avatar || defaultAvatar
			ownerManageUidList.value = Array.isArray(orgProfile.manage_uids)
				? orgProfile.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
				: []
		}
		return
	}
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

// 图片点击：单击全屏预览
function onImageTap(index) {
	openImagePreview(index)
}

// 视频播放/暂停切换
function toggleVideoPlay(index) {
	if (playingVideoIndex.value === index) {
		// 正在播放 → 暂停
		const ctx = uni.createVideoContext(`video-${index}`)
		ctx.pause()
		playingVideoIndex.value = -1
	} else {
		// 暂停中 → 播放（先暂停其他视频）
		if (playingVideoIndex.value >= 0) {
			const prevCtx = uni.createVideoContext(`video-${playingVideoIndex.value}`)
			prevCtx.pause()
		}
		const ctx = uni.createVideoContext(`video-${index}`)
		ctx.play()
		playingVideoIndex.value = index
	}
}

// 暂停当前播放的视频
function pauseCurrentVideo() {
	if (playingVideoIndex.value >= 0) {
		const ctx = uni.createVideoContext(`video-${playingVideoIndex.value}`)
		ctx.pause()
		playingVideoIndex.value = -1
	}
	if (previousVideoIndex >= 0 && previousVideoIndex !== playingVideoIndex.value) {
		const ctx = uni.createVideoContext(`video-${previousVideoIndex}`)
		ctx.pause()
	}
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
}

// swiper 切换：只暂停上一个视频，不自动播放新视频
function onSwiperChange(e) {
	const current = e.detail.current
	swiperCurrent.value = current
	pauseCurrentVideo()
	previousVideoIndex = current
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
	const orgQuery = isOrganizationMode.value ? `&type=organization&org_id=${encodeURIComponent(orgId.value)}` : ''
	uni.navigateTo({ url: `/pages/career/sub/eventEdit?event_id=${eventId.value}&uid=${ownerUid.value}${orgQuery}` })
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
			uni.$emit('career-event-deleted', buildEventChangePayload())
			uni.showToast({ title: '已删除', icon: 'success' })
			setTimeout(() => uni.navigateBack(), 700)
		}
	})
}

// 事件变更广播负载：组织维度附带 org_id 与 of_type，供生涯页按组织刷新
function buildEventChangePayload() {
	if (isOrganizationMode.value) {
		return { target_uid: orgId.value, uid: orgId.value, org_id: orgId.value, of_type: 'organization', event_id: eventId.value }
	}
	return { target_uid: targetUid.value, uid: targetUid.value, event_id: eventId.value }
}

function goBack() {
	pauseCurrentVideo()
	uni.navigateBack()
}

onLoad(async options => {
	eventId.value = String(options?.event_id || '').trim()
	targetUid.value = String(options?.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!eventId.value) {
		uni.showToast({ title: '缺少 event_id', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 600)
		return
	}
	await loadEventDetail()
})

// 编辑页保存后返回本页时，重新拉取最新事件数据，避免展示编辑前的旧内容
function handleCareerEventUpdated(payload) {
	const changedEventId = String(payload?.event_id || '').trim()
	if (!changedEventId || changedEventId === eventId.value) {
		loadEventDetail()
	}
}

onMounted(() => {
	uni.$on('career-event-updated', handleCareerEventUpdated)
})

onUnmounted(() => {
	uni.$off('career-event-updated', handleCareerEventUpdated)
})
</script>

<style scoped>
.detail-page {
	width: 100vw;
	min-height: 100vh;
	background: linear-gradient(180deg, #f8f3ea 0%, #efe4d1 100%);
	position: relative;
}

/* ===== 顶部导航栏 ===== */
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
	border: 2rpx solid rgba(138, 109, 59, 0.2);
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
	padding: 10rpx 24rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.1);
}

/* ===== 页面主体 ===== */
.page-body {
	height: 100vh;
	padding-bottom: calc(140rpx + env(safe-area-inset-bottom));
}

/* ===== 媒体区域 ===== */
.media-area {
	width: 100vw;
	height: 420rpx;
	background: #faf6ef;
	position: relative;
}

.media-swiper {
	width: 100%;
	height: 100%;
}

.media-slide {
	width: 100%;
	height: 100%;
	background: #faf6ef;
	display: flex;
	align-items: center;
	justify-content: center;
	position: relative;
}

.media-image {
	width: 100%;
	height: 100%;
}

.media-video {
	width: 100%;
	height: 100%;
}

/* 图片全屏按钮 */
.image-fullscreen-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	width: 64rpx;
	height: 64rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.4);
	backdrop-filter: blur(6px);
	z-index: 5;
}

.image-fullscreen-icon {
	width: 32rpx;
	height: 32rpx;
}

/* 视频全屏按钮 */
.video-fullscreen-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	width: 60rpx;
	height: 60rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.4);
	backdrop-filter: blur(6px);
	z-index: 6;
}

.video-fullscreen-icon {
	width: 30rpx;
	height: 30rpx;
}

/* 视频播放遮罩 */
.video-overlay {
	position: absolute;
	inset: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 4;
}

.video-play-icon {
	width: 120rpx;
	height: 120rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(128, 128, 128, 0.5);
	backdrop-filter: blur(6px);
}

.video-play-img {
	width: 120rpx;
	height: 120rpx;
}

/* 媒体计数器 */
.media-counter {
	position: absolute;
	bottom: 20rpx;
	right: 24rpx;
	padding: 6rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(0, 0, 0, 0.5);
	backdrop-filter: blur(6px);
}

.media-counter text {
	font-size: 22rpx;
	color: #fff;
	font-weight: 500;
}

/* ===== 全屏视频 ===== */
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

/* ===== 内容区域 ===== */
.content-area {
	padding: 32rpx 28rpx 0;
}

.tag-row {
	margin-bottom: 18rpx;
}

.tag-badge {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 18rpx;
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
}

.event-title {
	display: block;
	font-size: 38rpx;
	font-weight: 700;
	color: #3d2817;
	line-height: 1.4;
	margin-bottom: 16rpx;
}

.event-meta {
	display: flex;
	align-items: center;
	gap: 8rpx;
	margin-bottom: 24rpx;
}

.meta-text {
	font-size: 24rpx;
	color: #9c8879;
}

.event-body {
	padding: 28rpx;
	margin-bottom: 24rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 20rpx;
	overflow: hidden;
	word-break: break-all;
	overflow-wrap: break-word;
	box-shadow: 0 4rpx 16rpx rgba(93, 64, 55, 0.04);
}

.body-text {
	display: block;
	font-size: 28rpx;
	line-height: 1.85;
	color: #6b5848;
	word-break: break-all;
	overflow-wrap: break-word;
}

/* ===== 位置 ===== */
.location-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin-bottom: 24rpx;
	padding: 18rpx 22rpx;
	background: rgba(138, 109, 59, 0.05);
	border-radius: 16rpx;
}

.location-icon-wrap {
	width: 44rpx;
	height: 44rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.location-text {
	font-size: 25rpx;
	color: #6b5848;
	flex: 1;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

/* ===== 共同经历人 ===== */
.share-section {
	margin-bottom: 24rpx;
}

.section-title {
	display: block;
	font-size: 26rpx;
	font-weight: 600;
	color: #5d4037;
	margin-bottom: 16rpx;
}

.share-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}

.share-user {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx 18rpx 10rpx 10rpx;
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

/* ===== 底部操作栏 ===== */
.bottom-bar {
	position: fixed;
	bottom: 0;
	left: 0;
	right: 0;
	z-index: 40;
	display: flex;
	gap: 20rpx;
	padding: 18rpx 28rpx calc(18rpx + env(safe-area-inset-bottom));
	background: linear-gradient(180deg, rgba(245, 236, 222, 0) 0%, rgba(245, 236, 222, 0.95) 30%);
	backdrop-filter: blur(10px);
}

.bottom-btn {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 24rpx 0;
	border-radius: 20rpx;
	font-size: 28rpx;
	font-weight: 600;
	transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.bottom-btn:active {
	transform: scale(0.97);
}

.edit-btn {
	background: #fff;
	color: #8a6d3b;
	border: 1rpx solid rgba(138, 109, 59, 0.2);
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.08);
}

.delete-btn {
	background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
	color: #fff;
	border: none;
	box-shadow: 0 6rpx 16rpx rgba(192, 57, 43, 0.25);
}
</style>
