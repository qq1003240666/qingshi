<template>
	<view>
		<view class="detail-content detail-rich-content">
			<image class="inline-user-avatar" :src="actorAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ actorName }}</text>
			<text>{{ actorActionText }}</text>
			<image class="inline-user-avatar" :src="otherAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ otherName }}</text>
			<text>的家庭</text>
		</view>
		<view class="payload-box">
			<view class="member-row">
				<image class="member-avatar" :src="newUserAvatar" mode="aspectFill"></image>
				<view class="member-info">
					<text class="member-name">{{ newUserName }}</text>
					<text class="member-label">新成员</text>
				</view>
			</view>
			<view class="member-row">
				<image class="member-avatar" :src="inviterAvatar" mode="aspectFill"></image>
				<view class="member-info">
					<text class="member-name">{{ inviterName }}</text>
					<text class="member-label">邀请人</text>
				</view>
			</view>
			<view class="meta-row">
				<text class="meta-label">家庭关系</text>
				<text class="meta-value">{{ roleLabel }}</text>
			</view>
			<view class="action-hint-row">
				<text class="action-hint-text">{{ hintText }}</text>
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
const notifyType = computed(() => String(payload.value.notify_type || '').trim())
const isInviterNotify = computed(() => notifyType.value === 'qrcode_added_inviter')

const roleLabel = computed(() => String(payload.value.role_label || '家庭成员').trim())

const inviterUid = computed(() => String(payload.value.inviter_uid || '').trim())
const newUserUid = computed(() => String(payload.value.new_user_uid || '').trim())

const inviterUser = computed(() => getCachedUser(inviterUid.value) || {})
const inviterAvatar = computed(() => inviterUser.value.avatar || inviterUser.value.avatar_url || DEFAULT_AVATAR)
const inviterName = computed(() => inviterUser.value.nickname || inviterUser.value.username || inviterUid.value || '未知用户')

const newUser = computed(() => getCachedUser(newUserUid.value) || {})
const newUserAvatar = computed(() => newUser.value.avatar || newUser.value.avatar_url || DEFAULT_AVATAR)
const newUserName = computed(() => newUser.value.nickname || newUser.value.username || newUserUid.value || '新用户')

// 行为人（当前视角的用户）：给邀请人的消息中行为人是新用户；给新用户的消息中行为人是邀请人
const actorUid = computed(() => isInviterNotify.value ? newUserUid.value : inviterUid.value)
const actorUser = computed(() => getCachedUser(actorUid.value) || {})
const actorAvatar = computed(() => actorUser.value.avatar || actorUser.value.avatar_url || DEFAULT_AVATAR)
const actorName = computed(() => actorUser.value.nickname || actorUser.value.username || actorUid.value || '未知用户')

// 被提及的另一方
const otherUid = computed(() => isInviterNotify.value ? inviterUid.value : newUserUid.value)
const otherUser = computed(() => getCachedUser(otherUid.value) || {})
const otherAvatar = computed(() => otherUser.value.avatar || otherUser.value.avatar_url || DEFAULT_AVATAR)
const otherName = computed(() => otherUser.value.nickname || otherUser.value.username || otherUid.value || '未知用户')

const actorActionText = computed(() => isInviterNotify.value ? '已通过扫码加入' : '邀请你加入')
const hintText = computed(() => isInviterNotify.value
	? '新成员已成功加入你的家庭，可在族谱页查看'
	: '你已成功加入家庭，可在族谱页查看'
)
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
.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: #faf2e6;
	border: 1rpx solid var(--vus-hairline);
}
.member-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 14rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}
.member-avatar {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(255, 255, 255, 0.5);
}
.member-info {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.member-name {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}
.member-label {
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
.action-hint-row {
	margin-top: 18rpx;
}
.action-hint-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}
</style>
