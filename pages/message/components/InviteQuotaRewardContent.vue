<template>
	<view>
		<view class="detail-content">{{ content }}</view>
		<view class="payload-box">
			<view class="user-row">
				<image class="user-avatar" :src="newUserAvatar" mode="aspectFill"></image>
				<view class="user-info">
					<text class="user-name">{{ newUserName }}</text>
					<text class="user-label">被邀请用户</text>
				</view>
			</view>
			<view class="meta-row">
				<text class="meta-label">邀请码</text>
				<text class="meta-value">{{ inviteCode || '未提供' }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">到账配额</text>
				<text class="meta-value quota-value">{{ quotaDisplay }}</text>
			</view>
			<view class="action-hint-row">
				<text class="action-hint-text">邀请奖励已自动计入你的存储配额</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import { getCachedUser } from '@/utils/userCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const payload = computed(() => props.messageData.payload || {})
const content = computed(() => String(payload.value.content || '有新用户通过你的邀请码注册，你获得了存储空间奖励。').trim())
const inviteCode = computed(() => String(payload.value.invite_code || '').trim())
const quotaDisplay = computed(() => {
	const display = String(payload.value.quota_display || '').trim()
	if (display) return display
	const bytes = Number(payload.value.quota_bytes || 0)
	if (!bytes) return '0 MB'
	return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
})

const newUid = computed(() => String(payload.value.new_uid || '').trim())
const newUser = computed(() => getCachedUser(newUid.value) || {})
const newUserAvatar = computed(() => newUser.value.avatar || newUser.value.avatar_url || DEFAULT_AVATAR)
const newUserName = computed(() => newUser.value.nickname || newUser.value.username || newUid.value || '新用户')
</script>

<style scoped>
.detail-content {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 28rpx;
	line-height: 1.7;
	color: var(--vus-text-body);
}
.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: #faf2e6;
	border: 1rpx solid var(--vus-hairline);
}
.user-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding-bottom: 18rpx;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
	margin-bottom: 6rpx;
}
.user-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(255, 255, 255, 0.5);
}
.user-info {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.user-name {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}
.user-label {
	font-size: 20rpx;
	color: var(--vus-primary);
}
.meta-row {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 20rpx;
	padding: 14rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}
.meta-row:last-of-type {
	border-bottom: none;
}
.meta-label {
	font-size: 24rpx;
	color: var(--vus-primary);
	flex-shrink: 0;
}
.meta-value {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 26rpx;
	line-height: 1.6;
	color: var(--vus-text-title);
	text-align: right;
}
.quota-value {
	font-weight: 600;
	color: var(--vus-primary);
}
.action-hint-row {
	margin-top: 18rpx;
}
.action-hint-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}
</style>
