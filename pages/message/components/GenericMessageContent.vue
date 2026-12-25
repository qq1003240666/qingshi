<template>
	<view class="payload-box">
		<text class="payload-text">{{ formattedPayload }}</text>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const formattedPayload = computed(() => {
	try {
		return JSON.stringify(props.messageData.payload || {}, null, 2)
	} catch (error) {
		return '{}'
	}
})
</script>

<style scoped>
.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: #faf2e6;
	border: 1rpx solid var(--vus-hairline);
}
.payload-text {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 28rpx;
	line-height: 1.7;
	color: var(--vus-text-body);
	white-space: pre-wrap;
	word-break: break-all;
}
</style>
