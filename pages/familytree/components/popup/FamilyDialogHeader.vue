<template>
	<view class="family-header vus-box nowrap items-center">
		<text class="family-title">{{ title }}</text>
		<slot />
		<view class="family-close vus-box items-center" aria-label="关闭" @click.stop="$emit('close')">
			<uni-icons type="closeempty" size="20" color="var(--vus-primary-dark)" />
		</view>
	</view>
</template>

<script setup>
defineProps({ title: String })
defineEmits(['close'])
</script>

<style scoped>
.family-header {
	width: 100%;
	box-sizing: border-box;
	padding: 22rpx 26rpx;
	gap: 18rpx;
	background: linear-gradient(110deg, #f5e7d0, var(--vus-bg-card));
	border-bottom: 1rpx solid var(--vus-hairline);
}
.family-title {
	font: 700 34rpx/1.35 "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	color: var(--vus-text-title);
}
.family-close {
	margin-left: auto;
	width: 60rpx;
	height: 60rpx;
	justify-content: center;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.09);
	flex-shrink: 0;
	cursor: pointer;
}
</style>
