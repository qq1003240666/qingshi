<template>
	<view class="controls-panel" :class="{ custom: customNav }">
		<view class="control-btn" aria-label="放大" @tap.stop="emit('zoom-in')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_IN" mode="aspectFit" />
			<text class="control-label">放大</text>
		</view>
		<view v-if="!homeBelow" class="control-btn" aria-label="居中" @tap.stop="emit('center')">
			<image class="control-btn-icon" :src="CANVAS_ICON_CENTER" mode="aspectFit" />
			<text class="control-label">居中</text>
		</view>
		<view class="control-btn" aria-label="缩小" @tap.stop="emit('zoom-out')">
			<image class="control-btn-icon" :src="CANVAS_ICON_ZOOM_OUT" mode="aspectFit" />
			<text class="control-label">缩小</text>
		</view>
		<view v-if="homeBelow" class="control-btn" aria-label="回归" @tap.stop="emit('center')">
			<image class="control-btn-icon" :src="CANVAS_ICON_HOME" mode="aspectFit" />
			<text class="control-label">回归</text>
		</view>
		<view class="control-btn style-switch-btn" @tap.stop="emit('change-style')">
			<image class="control-btn-icon" src="/static/icons/brush.png" mode="aspectFit" />
			<text class="control-label">样式</text>
		</view>
		<view v-if="showShare" class="control-btn" @tap.stop="emit('share')">
			<uni-icons class="control-symbol" type="redo" size="19" color="#744326" />
			<text class="control-label">分享</text>
		</view>
		<view v-if="showAuthor" class="control-btn" :class="{ muted: authorHidden }" @tap.stop="emit('toggle-author')">
			<uni-icons class="control-symbol" type="eye" size="19" color="#744326" />
			<text class="control-label">{{ authorHidden ? '显作者' : '隐作者' }}</text>
		</view>
	</view>
</template>

<script setup>
import { CANVAS_ICON_ZOOM_IN, CANVAS_ICON_CENTER, CANVAS_ICON_ZOOM_OUT, CANVAS_ICON_HOME } from '@/common/canvasControlIcons'

defineProps({
	customNav: Boolean,
	showShare: Boolean,
	showAuthor: Boolean,
	authorHidden: Boolean,
	// 回归（归位）按钮是否排在缩小之后：无限画布使用，族谱仍保持“放大 / 居中 / 缩小”
	homeBelow: Boolean
})

const emit = defineEmits(['zoom-out', 'center', 'zoom-in', 'change-style', 'share', 'toggle-author'])
</script>

<style scoped>
.controls-panel {
	position: fixed;
	right: 24rpx;
	top: 20rpx;
	display: flex;
	flex-direction: column;
	padding: 6rpx;
	border-radius: 26rpx;
	background: rgba(255,252,246,.96);
	border: 1px solid var(--vus-hairline);
	box-shadow: var(--vus-shadow-base);
	z-index: 20;
}
.custom { top: calc(var(--status-bar-height, 44px) + 56px); }
/* #ifdef H5 */
.controls-panel { top: calc(var(--window-top, 0px) + 20rpx); }
.controls-panel.custom { top: calc(12px + 80rpx); }
/* #endif */
.control-btn {
	width: 86rpx;
	height: 88rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-direction: column;
	gap: 4rpx;
	border-radius: 16rpx;
	font-size: 21rpx;
	line-height: 1.2;
	color: var(--vus-primary-dark);
	cursor: pointer;
	transition: transform .15s ease;
}
@media (orientation: landscape) {
	.controls-panel { right: calc(12px + env(safe-area-inset-right)); padding: 3px; border-radius: 14px; max-height: calc(100vh - 80px - env(safe-area-inset-bottom)); overflow-y: auto; }
	.controls-panel .control-btn { width: 44px; height: 44px; flex-shrink: 0; font-size: 11px; gap: 1px; }
	.controls-panel .control-btn-icon { width: 18px; height: 18px; }
	.controls-panel.custom { top: 58px; }
}
.control-btn + .control-btn { border-top: 1px solid var(--vus-hairline); }
.control-btn-icon { width: 38rpx; height: 38rpx; }
/* 微信模拟器按下和抬起时统一由按钮命中，避免图标、文字切换触摸目标。 */
/* #ifdef MP-WEIXIN */
.control-btn-icon, .control-label, .control-symbol { pointer-events: none; }
/* #endif */
.control-btn:active, .muted { background: var(--vus-bg-deep); }
/* #ifdef H5 */
.control-btn:active { transform: scale(.94); }
/* #endif */
</style>
