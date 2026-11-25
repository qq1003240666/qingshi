<template>
	<view>
		<view class="detail-content">{{ fixedContent }}</view>
		<view class="payload-box">
			<view class="meta-row">
				<text class="meta-label">审核场景</text>
				<text class="meta-value">{{ auditSceneName }}</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import { getAuditBizTypeLabel } from '../composables/useMessageTypes'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const fixedContent = '您上传的图片未通过内容审核，系统已自动删除该文件并释放对应配额，请在相关页面手动清理记录。'

const auditSceneName = computed(() => {
	const payload = props.messageData.payload || {}
	return getAuditBizTypeLabel(payload.biz_type || payload.scene_name || '')
})
</script>

<style scoped>
.detail-content {
	font-size: 24rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}
.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}
.meta-row {
	display: flex;
	align-items: center;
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
	font-size: 22rpx;
	color: var(--vus-primary);
	flex-shrink: 0;
}
.meta-value {
	font-size: 24rpx;
	line-height: 1.6;
	color: var(--vus-text-title);
	text-align: right;
}
</style>
