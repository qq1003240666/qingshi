<template>
	<view>
		<view class="detail-content">{{ content }}</view>
		<view class="payload-box">
			<view class="meta-row">
				<text class="meta-label">数据库记录</text>
				<text class="meta-value">{{ uploadFilesTotal }} 条</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">OSS 文件</text>
				<text class="meta-value">{{ ossFilesTotal }} 个</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">清理无效记录</text>
				<text class="meta-value">{{ dbOrphanDeleted }} 条</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">清理 OSS 孤儿</text>
				<text class="meta-value">{{ ossOrphanDeleted }} 个</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">回收配额</text>
				<text class="meta-value">{{ releasedBytesText }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">重新审核</text>
				<text class="meta-value">{{ reauditSubmitted }} 个</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">实际使用</text>
				<text class="meta-value">{{ actualUsedBytesText }}</text>
			</view>
			<view class="action-hint-row">
				<text class="action-hint-text">{{ actionText }}</text>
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
const content = computed(() => String(payload.value.content || '存储空间校验完成。').trim())
const uploadFilesTotal = computed(() => Number(payload.value.upload_files_total || 0))
const ossFilesTotal = computed(() => Number(payload.value.oss_files_total || 0))
const dbOrphanDeleted = computed(() => Number(payload.value.db_orphan_deleted || 0))
const ossOrphanDeleted = computed(() => Number(payload.value.oss_orphan_deleted || 0))
const releasedBytesText = computed(() => String(payload.value.released_bytes_text || '0 B').trim())
const reauditSubmitted = computed(() => Number(payload.value.reaudit_submitted || 0))
const actualUsedBytesText = computed(() => String(payload.value.actual_used_bytes_text || '0 B').trim())
const actionText = computed(() => String(payload.value.action_text || '前往查看').trim())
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
