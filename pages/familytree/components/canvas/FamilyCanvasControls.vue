<template>
	<view class="controls-panel" :class="{ labelled: showLabels }" :style="{ top: topOffset }">
		<view class="control-btn" aria-label="放大" @click="$emit('zoom-in')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_IN" mode="aspectFit" />
			<text v-if="showLabels">放大</text>
		</view>
		<view class="control-btn" aria-label="居中" @click="$emit('center')">
			<image class="control-btn-icon" :src="CANVAS_ICON_CENTER" mode="aspectFit" />
			<text v-if="showLabels">居中</text>
		</view>
		<view class="control-btn" aria-label="缩小" @click="$emit('zoom-out')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_OUT" mode="aspectFit" />
			<text v-if="showLabels">缩小</text>
		</view>
		<slot />
	</view>
</template>

<script setup>
import { CANVAS_ICON_ZOOM_IN, CANVAS_ICON_CENTER, CANVAS_ICON_ZOOM_OUT } from '@/common/canvasControlIcons'

defineProps({
	showLabels: Boolean,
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
	gap: 0;
	padding: 4px;
	border-radius: 14px;
	background: rgba(255, 252, 246, 0.94);
	border: 1px solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 12px 28px rgba(62, 35, 23, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.9);
	z-index: 20;
}

/* 三个缩放控件收进一个整体胶囊，避免三个白块各自漂浮 */
.control-btn {
	width: 40px;
	height: 40px;
	border-radius: 10px;
	display: flex;
	align-items: center;
	justify-content: center;
	transition: background 0.15s ease, transform 0.15s ease;
}

.control-btn:active {
	background: rgba(138, 109, 59, 0.1);
	transform: scale(0.94);
}

.control-btn + .control-btn {
	border-top: 1px solid rgba(138, 109, 59, 0.1);
}

.control-btn-icon {
	width: 20px;
	height: 20px;
}

.controls-panel.labelled {
	padding: 6rpx;
	border-radius: 26rpx;
	box-shadow: var(--vus-shadow-base);
}

.labelled .control-btn {
	width: 86rpx;
	height: 88rpx;
	flex-direction: column;
	gap: 4rpx;
	font-size: 21rpx;
	line-height: 1.2;
	color: var(--vus-primary-dark);
	cursor: pointer;
}

.labelled .control-btn-icon {
	width: 38rpx;
	height: 38rpx;
}

/* #ifdef H5 */
/* H5 下有原生导航栏（约 44px = 88rpx），缩放控件需要下移避免遮挡 */
.controls-panel {
	top: 184rpx;
}
/* #endif */
</style>
