<template>
	<view>
		<view class="detail-content">{{ content }}</view>
		<view class="payload-box">
			<view class="meta-row">
				<text class="meta-label">主页编号</text>
				<text class="meta-value">{{ homepageId }}</text>
			</view>
			<view v-if="versionText" class="meta-row">
				<text class="meta-label">版本</text>
				<text class="meta-value">{{ versionText }}</text>
			</view>
			<view class="action-hint-row">
				<text class="action-hint-text">{{ hintText }}</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const payload = computed(() => props.messageData.payload || {})
const messageType = computed(() => String(props.messageData.message_type || '').trim())
const content = computed(() => String(payload.value.content || '').trim())
const homepageId = computed(() => String(payload.value.homepage_id || '').trim())
const versionText = computed(() => {
	const version = Number(payload.value.version || 0)
	return version > 0 ? `v${version}` : ''
})
const hintText = computed(() => {
	if (messageType.value === 'homepage_audit_pass') return '可以分享给他人查看，或在小程序中预览'
	if (messageType.value === 'homepage_audit_reject') return '可修改代码后重新上传提交审核'
	if (messageType.value === 'homepage_release_pass') return '新版本已替换线上版本，旧版本文件已清理'
	if (messageType.value === 'homepage_release_reject') return '线上版本不受影响，可修改后重新发布'
	if (messageType.value === 'homepage_release_failed') return '线上版本不受影响，可重新发布'
	return '个人主页审核异常，可重新上传提交'
})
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
.action-hint-row {
	margin-top: 18rpx;
}
.action-hint-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
	word-break: break-all;
}
</style>
