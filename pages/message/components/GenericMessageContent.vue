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
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}
.payload-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--qs-subtle);
	white-space: pre-wrap;
	word-break: break-all;
}
</style>
