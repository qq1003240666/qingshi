<template>
	<view class="controls-panel">
		<view class="control-btn" @click="$emit('zoom-in')">
			<text class="control-btn-text">+</text>
		</view>
		<view class="control-btn" @click="$emit('center')">
			<text class="control-btn-text">0</text>
		</view>
		<view class="control-btn" @click="$emit('zoom-out')">
			<text class="control-btn-text">-</text>
		</view>
	</view>
</template>

<script setup>
defineEmits(['zoom-out', 'center', 'zoom-in'])
</script>

<style scoped>
.controls-panel {
	position: fixed;
	right: 24rpx;
	top: 96rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	z-index: 20;
}

.control-btn {
	width: 78rpx;
	height: 78rpx;
	border-radius: 24rpx;
	background: rgba(255, 250, 243, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 12rpx 28rpx rgba(93, 64, 55, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
}

.control-btn-text {
	font-size: 30rpx;
	font-weight: 700;
	color: #7b5636;
}
</style>
