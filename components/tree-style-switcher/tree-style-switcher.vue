<template>
	<view v-if="visible" class="style-switcher-overlay" @click="$emit('update:visible', false)">
		<view class="style-switcher-dialog" @click.stop>
			<view class="style-switcher-header">
				<text class="style-switcher-title">星空</text>
				<view class="style-switcher-close" @click="$emit('update:visible', false)">x</view>
			</view>

			<view class="style-switcher-tabs">
				<view class="style-switcher-tab" :class="{ active: tab === 'canvas' }" @click="tab = 'canvas'">
					<text class="style-switcher-tab-text">画布</text>
				</view>
				<view class="style-switcher-tab" :class="{ active: tab === 'card' }" @click="tab = 'card'">
					<text class="style-switcher-tab-text">卡片</text>
				</view>
			</view>

			<view v-if="tab === 'canvas'" class="style-preset-list">
				<view v-for="preset in canvasPresets" :key="preset.id" class="style-preset-card" :class="{ active: preset.id === canvasId }" @click="$emit('select-canvas', preset.id)">
					<view class="preset-canvas-preview" :style="buildCanvasStyle(preset.canvas)">
						<view class="preset-line" :style="{ background: preset.lineColor }" />
					</view>
					<view class="preset-info">
						<view class="preset-name-row">
							<text class="preset-name">{{ preset.name }}</text>
							<view v-if="preset.id === canvasId" class="preset-active-tag">已选</view>
						</view>
						<text v-if="preset.warning" class="preset-warning">⚠ {{ preset.warning }}</text>
					</view>
				</view>
			</view>

			<view v-if="tab === 'card'" class="style-preset-list">
				<view v-for="preset in cardPresets" :key="preset.id" class="style-preset-card" :class="{ active: preset.id === cardId }" @click="$emit('select-card', preset.id)">
					<view class="preset-card-preview-row">
						<view class="preset-card-mini" :style="buildCardStyle(preset.card.male, preset.card.plateBase ? preset.card.plateBase + '_m.png' : preset.card.texture)" />
						<view class="preset-card-mini" :style="buildCardStyle(preset.card.female, preset.card.plateBase ? preset.card.plateBase + '_f.png' : preset.card.texture)" />
					</view>
					<view class="preset-info">
						<view class="preset-name-row">
							<text class="preset-name">{{ preset.name }}</text>
							<view v-if="preset.id === cardId" class="preset-active-tag">已选</view>
						</view>
					</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
	visible: { type: Boolean, default: false },
	canvasPresets: { type: Array, default: () => [] },
	cardPresets: { type: Array, default: () => [] },
	canvasId: { type: String, default: '' },
	cardId: { type: String, default: '' },
})

defineEmits(['update:visible', 'select-canvas', 'select-card'])

const tab = ref('canvas')

function buildCanvasStyle(canvas) {
	return {
		backgroundColor: canvas.backgroundColor,
		backgroundImage: canvas.backgroundImage,
		backgroundSize: canvas.backgroundSize,
		backgroundPosition: canvas.backgroundPosition,
	}
}

function buildCardStyle(cardStyle, texture) {
	if (texture) {
		return {
			backgroundImage: `url(${texture})`,
			backgroundSize: 'cover',
			backgroundPosition: 'center',
			border: cardStyle.border,
		}
	}
	return {
		background: cardStyle.background,
		border: cardStyle.border,
	}
}
</script>

<style scoped>
.style-switcher-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 60;
	animation: fadeIn 0.24s ease;
}

@keyframes fadeIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

.style-switcher-dialog {
	width: 100%;
	max-height: 70vh;
	background: #fffaf2;
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	overflow: hidden;
	animation: slideUpIn 0.28s ease;
}

@keyframes slideUpIn {
	from { transform: translateY(100%); }
	to { transform: translateY(0); }
}

.style-switcher-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-shrink: 0;
}

.style-switcher-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #5d4037;
}

.style-switcher-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #9a7d63;
}

.style-switcher-tabs {
	display: flex;
	background: #efe4d1;
	border-radius: 999rpx;
	padding: 6rpx;
	flex-shrink: 0;
}

.style-switcher-tab {
	flex: 1;
	text-align: center;
	padding: 14rpx;
	border-radius: 999rpx;
}

.style-switcher-tab.active {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
}

.style-switcher-tab-text {
	font-size: 24rpx;
	color: #7a6358;
}

.style-switcher-tab.active .style-switcher-tab-text {
	color: #fff;
	font-weight: 600;
}

.style-preset-list {
	flex: 1;
	overflow-y: auto;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.style-preset-card {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.style-preset-card.active {
	background: rgba(138, 75, 42, 0.1);
	border-color: rgba(138, 75, 42, 0.3);
}

.preset-canvas-preview {
	width: 140rpx;
	height: 80rpx;
	border-radius: 12rpx;
	position: relative;
	overflow: hidden;
	flex-shrink: 0;
}

.preset-line {
	width: 60rpx;
	height: 2rpx;
	position: absolute;
	top: 50%;
	left: 50%;
	transform: translate(-50%, -50%);
	opacity: 0.6;
}

.preset-card-preview-row {
	display: flex;
	gap: 8rpx;
	flex-shrink: 0;
}

.preset-card-mini {
	width: 36rpx;
	height: 52rpx;
	border-radius: 6rpx;
}

.preset-info {
	flex: 1;
	min-width: 0;
}

.preset-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.preset-name {
	font-size: 26rpx;
	font-weight: 700;
	color: #5d4037;
}

.preset-active-tag {
	padding: 2rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.85);
	font-size: 18rpx;
	color: #fffaf2;
}

.preset-warning {
	display: block;
	margin-top: 6rpx;
	font-size: 20rpx;
	color: #c47a3a;
	line-height: 1.4;
}
</style>
