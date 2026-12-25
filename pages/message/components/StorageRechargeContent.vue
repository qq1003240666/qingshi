<template>
	<view>
		<view class="detail-content">{{ content }}</view>
		<view class="payload-box">
			<view class="meta-row">
				<text class="meta-label">套餐名称</text>
				<text class="meta-value">{{ packageName }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">到账配额</text>
				<text class="meta-value">{{ quotaDisplay }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">支付金额</text>
				<text class="meta-value">{{ amountYuan }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">订单号</text>
				<text class="meta-value">{{ orderNo || '未提供' }}</text>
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
const content = computed(() => String(payload.value.content || '您的存储配额充值已到账。').trim())
const packageName = computed(() => String(payload.value.package_name || '存储配额包').trim())
const quotaDisplay = computed(() => String(payload.value.quota_display || '').trim() || String(payload.value.quota_bytes || 0))
const amountYuan = computed(() => {
	const yuan = String(payload.value.amount_yuan || '').trim()
	if (yuan) return `${yuan} 元`
	const fen = Number(payload.value.amount_fen || 0)
	return `${(fen / 100).toFixed(2)} 元`
})
const orderNo = computed(() => String(payload.value.order_no || '').trim())
const actionText = computed(() => String(payload.value.action_text || '查看存储相册').trim())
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
