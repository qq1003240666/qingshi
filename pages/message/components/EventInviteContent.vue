<template>
	<view>
		<view class="detail-content detail-rich-content">
			<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ senderName }}</text>
			<text>邀请</text>
			<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ payloadTargetName }}</text>
			<text>加入</text>
			<image class="inline-user-avatar" :src="ofUserAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ ofUserName }}</text>
			<text>的下面这段经历，同意后这段经历会显示在</text>
			<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ payloadTargetName }}</text>
			<text>的生涯中。</text>
		</view>
		<view v-if="eventData.event_id" class="event-box">
			<text class="event-content-title">事件内容</text>
			<text class="event-box-title">{{ eventData.title || '未命名事件' }}</text>
			<text class="event-box-time">{{ eventDateText }}</text>
			<text class="event-box-content">{{ eventData.content || '暂无事件描述' }}</text>
			<view v-if="eventImageList.length" class="event-media-list">
				<image v-for="mediaItem in eventImageList" :key="mediaItem.url" class="event-media-image" :src="mediaItem.url" mode="aspectFill"></image>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import { getCachedUser } from '@/utils/userCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const senderUser = computed(() => getCachedUser(props.messageData.sender_uid) || {})
const senderAvatar = computed(() => String(props.messageData.sender_uid || '') === 'system' ? SYSTEM_AVATAR : (senderUser.value.avatar || DEFAULT_AVATAR))
const senderName = computed(() => String(props.messageData.sender_uid || '') === 'system' ? '管理员' : (senderUser.value.nickname || String(props.messageData.sender_uid || '未知用户')))

const payload = computed(() => props.messageData.payload || {})

// of_uid：经历所属人（事件 of_uid），模板"加入 X 的下面这段经历"里的 X
const ofUid = computed(() => String(payload.value.of_uid || '').trim())
const ofUser = computed(() => getCachedUser(ofUid.value) || {})
const ofUserName = computed(() => ofUser.value.nickname || ofUser.value.username || ofUid.value || '未知用户')
const ofUserAvatar = computed(() => ofUser.value.avatar || ofUser.value.avatar_url || DEFAULT_AVATAR)

const targetUid = computed(() => String(payload.value.target_uid || '').trim())
const targetUser = computed(() => getCachedUser(targetUid.value) || {})
const payloadTargetName = computed(() => targetUser.value.nickname || targetUser.value.username || targetUid.value || '未提供')
const targetUserAvatar = computed(() => targetUser.value.avatar || targetUser.value.avatar_url || DEFAULT_AVATAR)

const eventData = computed(() => props.messageData.event_data || {})
const eventDateText = computed(() => {
	const startDate = String(eventData.value.start_date || '').trim()
	const endDate = String(eventData.value.end_date || '').trim()
	if (!startDate && !endDate) return '未设置时间'
	if (startDate && endDate && startDate !== endDate) return `${startDate} ~ ${endDate}`
	return startDate || endDate
})
const eventImageList = computed(() => {
	const mediaList = Array.isArray(eventData.value.media_list) ? eventData.value.media_list : []
	return mediaList.filter(item => String(item?.media_type || '').trim() === 'image' && String(item?.url || '').trim()).map(item => ({ url: String(item.url).trim() }))
})
</script>

<style scoped>
.detail-rich-content {
	min-width: 0;
	overflow-wrap: anywhere;
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 10rpx;
	font-size: 28rpx;
	line-height: 1.7;
	color: var(--vus-text-body);
}
.inline-user-avatar {
	width: 42rpx;
	height: 42rpx;
	border-radius: 50%;
	flex-shrink: 0;
}
.inline-user-name {
	font-weight: 600;
	color: var(--vus-text-title);
}
.event-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: #faf2e6;
	border: 1rpx solid var(--vus-hairline);
}
.event-content-title {
	display: block;
	margin-bottom: 14rpx;
	font-size: 22rpx;
	font-weight: 700;
	letter-spacing: 2rpx;
	color: var(--vus-primary);
}
.event-box-title {
	display: block;
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}
.event-box-time {
	display: block;
	margin-top: 8rpx;
	margin-bottom: 10rpx;
	font-size: 24rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}
.event-box-content {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 28rpx;
	line-height: 1.7;
	color: var(--vus-text-body);
}
.event-media-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
	margin-top: 16rpx;
}
.event-media-image {
	width: 180rpx;
	height: 180rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.5);
}
</style>
