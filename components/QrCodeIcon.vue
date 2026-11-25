<template>
	<view class="qr-code-icon" :style="{ width: `${size}rpx`, height: `${size}rpx`, color }">
		<view class="qr-code-corner qr-code-corner-tl"><view class="qr-code-corner-inner" /></view>
		<view class="qr-code-corner qr-code-corner-tr"><view class="qr-code-corner-inner" /></view>
		<view class="qr-code-corner qr-code-corner-bl"><view class="qr-code-corner-inner" /></view>
		<view class="qr-code-dot qr-code-dot-center" />
		<view class="qr-code-dot qr-code-dot-right" />
		<view class="qr-code-dot qr-code-dot-bottom" />
		<view class="qr-code-dot qr-code-dot-corner" />
	</view>
</template>

<script setup>
defineProps({
	size: {
		type: Number,
		default: 28,
	},
	color: {
		type: String,
		default: '#7b5636',
	},
})
</script>

<style scoped>
.qr-code-icon {
	position: relative;
	display: block;
	flex-shrink: 0;
}

.qr-code-corner {
	position: absolute;
	width: 34%;
	height: 34%;
	display: flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
	border: 2rpx solid currentColor;
	border-radius: 2rpx;
}

.qr-code-corner-inner {
	width: 42%;
	height: 42%;
	background: currentColor;
	border-radius: 1rpx;
}

.qr-code-corner-tl {
	top: 0;
	left: 0;
}

.qr-code-corner-tr {
	top: 0;
	right: 0;
}

.qr-code-corner-bl {
	bottom: 0;
	left: 0;
}

.qr-code-dot {
	position: absolute;
	width: 17%;
	height: 17%;
	background: currentColor;
	border-radius: 1rpx;
}

.qr-code-dot-center {
	right: 25%;
	bottom: 25%;
}

.qr-code-dot-right {
	right: 0;
	bottom: 25%;
}

.qr-code-dot-bottom {
	right: 25%;
	bottom: 0;
}

.qr-code-dot-corner {
	right: 0;
	bottom: 0;
}
</style>
