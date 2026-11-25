<template>
	<view class="controls-panel" :style="{ top: topOffset }">
		<view class="control-btn" @click="$emit('zoom-in')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_IN" mode="aspectFit" />
		</view>
		<view class="control-btn" @click="$emit('center')">
			<image class="control-btn-icon" :src="CANVAS_ICON_CENTER" mode="aspectFit" />
		</view>
		<view class="control-btn" @click="$emit('zoom-out')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_OUT" mode="aspectFit" />
		</view>
	</view>
</template>

<script setup>
import { CANVAS_ICON_ZOOM_IN, CANVAS_ICON_CENTER, CANVAS_ICON_ZOOM_OUT } from '@/common/canvasControlIcons'

defineProps({
	// 面板顶部偏移，默认与 familytree 保持一致；其他页面可传入 px/rpx 值下移
	topOffset: {
		type: String,
		default: '96rpx',
	},
})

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

.control-btn-icon {
	width: 36rpx;
	height: 36rpx;
}

/* #ifdef H5 */
/* H5 下有原生导航栏（约 44px = 88rpx），缩放控件需要下移避免遮挡 */
.controls-panel {
	top: 184rpx;
}
/* #endif */
</style>
