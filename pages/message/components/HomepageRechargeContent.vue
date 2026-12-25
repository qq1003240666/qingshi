<template>
	<view>
		<view class="detail-content">{{ content }}</view>
		<view class="payload-box">
			<view class="meta-row">
				<text class="meta-label">充值类型</text>
				<text class="meta-value">{{ quotaLabel }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">充值数量</text>
				<text class="meta-value">{{ quotaCount }} 个</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">订单号</text>
				<text class="meta-value">{{ orderNo || '未提供' }}</text>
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
const content = computed(() => String(payload.value.content || '').trim())
const quotaLabel = computed(() => {
	return String(payload.value.quota_type || 'space').trim() === 'audit' ? '审核次数' : '空间配额'
})
const quotaCount = computed(() => Number(payload.value.quota_count || 0))
const orderNo = computed(() => String(payload.value.order_no || '').trim())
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
</style>
