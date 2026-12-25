<template>
	<view>
		<view class="detail-content detail-rich-content">
			<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ senderName }}</text>
			<text>{{ isInvite ? '邀请' : '申请加入' }}</text>
			<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ payloadTargetName }}</text>
			<text>{{ isInvite ? '加入组织' : '进入组织' }}</text>
			<text class="inline-user-name">{{ orgDisplayName }}</text>
		</view>
		<view class="payload-box">
			<view class="org-summary-row">
				<image class="org-summary-avatar" :src="orgDisplayAvatar" mode="aspectFill"></image>
				<view class="org-summary-copy">
					<text class="org-summary-name">{{ orgDisplayName }}</text>
					<text class="org-summary-meta">{{ payloadOrgId || '未提供组织编号' }}</text>
				</view>
			</view>
			<view class="meta-row">
				<text class="meta-label">消息场景</text>
				<text class="meta-value">{{ isInvite ? '组织邀请成员加入' : '用户申请加入组织' }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">加入角色</text>
				<text class="meta-value">{{ payloadTargetRoleTitle || '成员' }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">组织根节点</text>
				<text class="meta-value">{{ payloadNodeId || '未提供' }}</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import { getCachedUser } from '@/utils/userCache'
import { getCachedOrgInfo } from '@/utils/orgCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const messageType = computed(() => String(props.messageData.message_type || '').trim())
const isInvite = computed(() => messageType.value === 'add_org_member_invite')

const senderUser = computed(() => getCachedUser(props.messageData.sender_uid) || {})
const senderAvatar = computed(() => String(props.messageData.sender_uid || '') === 'system' ? SYSTEM_AVATAR : (senderUser.value.avatar || DEFAULT_AVATAR))
const senderName = computed(() => String(props.messageData.sender_uid || '') === 'system' ? '管理员' : (senderUser.value.nickname || String(props.messageData.sender_uid || '未知用户')))

const payload = computed(() => props.messageData.payload || {})
const payloadOrgId = computed(() => String(payload.value.org_id || '').trim())
const payloadNodeId = computed(() => String(payload.value.node_id || '').trim())
const payloadTargetRoleTitle = computed(() => String(payload.value.target_role_title || '').trim())

const targetUid = computed(() => String(payload.value.target_uid || '').trim())
const targetUser = computed(() => getCachedUser(targetUid.value) || {})
const payloadTargetName = computed(() => targetUser.value.nickname || targetUser.value.username || targetUid.value || '未提供')
const targetUserAvatar = computed(() => targetUser.value.avatar || targetUser.value.avatar_url || DEFAULT_AVATAR)

const cachedOrgProfile = computed(() => getCachedOrgInfo(payloadOrgId.value) || {})
const orgDisplayName = computed(() => String(payload.value.org_name || cachedOrgProfile.value.org_name || payloadOrgId.value || '组织').trim() || '组织')
const orgDisplayAvatar = computed(() => cachedOrgProfile.value.avatar_display_url || cachedOrgProfile.value.avatar || DEFAULT_AVATAR)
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
.org-summary-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding-bottom: 18rpx;
	margin-bottom: 18rpx;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}
.org-summary-avatar {
	width: 84rpx;
	height: 84rpx;
	border-radius: 20rpx;
	background: #eadcc9;
	flex-shrink: 0;
}
.org-summary-copy {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}
.org-summary-name {
	font-size: 28rpx;
	font-weight: 700;
	line-height: 1.4;
	color: var(--vus-text-title);
	word-break: break-all;
}
.org-summary-meta {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
	word-break: break-all;
}
.meta-row {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 20rpx;
	padding: 14rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}
.meta-row:last-child {
	border-bottom: none;
	padding-bottom: 0;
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
</style>
