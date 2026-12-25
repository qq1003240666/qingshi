<template>
	<view v-if="visible" class="style-switcher-overlay" :class="{ 'family-styles': family || organization }" @click="$emit('update:visible', false)">
		<view class="style-switcher-dialog" @click.stop>
			<view class="style-switcher-header">
				<text class="style-switcher-title">{{ family ? '族谱样式' : organization ? '组织树样式' : '画布样式' }}</text>
				<view class="style-switcher-close" @click="$emit('update:visible', false)">
					<uni-icons type="closeempty" size="20" color="var(--vus-primary-dark)" />
				</view>
			</view>

			<view class="style-switcher-tabs">
				<view class="style-switcher-tab" :class="{ active: tab === 'canvas' }" @click="tab = 'canvas'">
					<text class="style-switcher-tab-text">{{ family ? '背景' : '画布' }}</text>
				</view>
				<view class="style-switcher-tab" :class="{ active: tab === 'card' }" @click="tab = 'card'">
					<text class="style-switcher-tab-text">卡片</text>
				</view>
			</view>

			<view v-if="tab === 'canvas'" class="style-preset-list">
				<view v-for="preset in canvasPresets" :key="preset.id" class="style-preset-card" :class="{ active: preset.id === canvasId }" @click="$emit('select-canvas', preset.id)">
					<view class="preset-canvas-preview" :style="buildCanvasStyle(preset.canvas)">
						<FamilyScenery v-if="(family || organization) && preset.id !== STARRY_STYLE_ID" :theme="preset.id" />
						<view v-else-if="(family || organization) && preset.id === STARRY_STYLE_ID" class="night-preview"></view>
						<view v-if="family || organization" class="line-preview" :style="{ color: preset.lineColor }">
							<view class="line-end"></view>
							<view class="line-end"></view>
						</view>
						<view v-else class="preset-line" :style="{ background: preset.lineColor }" />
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
					<!-- 卡片预览统一复用族谱牌面组件，与画布上的真实渲染保持一致 -->
					<view class="preset-card-preview-row">
						<view v-for="gender in [1, 2]" :key="gender" class="plate-preview">
							<FamilyPlaque preview :theme="preset.id" :gender="gender" avatar="/static/navigationbar/profile.png"
								:name="gender === 1 ? '知远' : '清禾'" :relation="gender === 1 ? '父亲' : '母亲'" />
						</view>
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
import FamilyPlaque from './FamilyPlaque.vue'
import FamilyScenery from './FamilyScenery.vue'
import { STARRY_STYLE_ID } from './stylePresets'

defineProps({
	family: Boolean,
	organization: Boolean,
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

/* 双列展示，分别使用族谱与组织树的预览。 */
.family-styles {
	justify-content: center;
	background: rgba(47, 32, 22, 0.42);
}
.family-styles .style-switcher-dialog {
	box-sizing: border-box;
	max-width: 540px;
	max-height: 82vh;
	padding: 24rpx 28rpx calc(30rpx + env(safe-area-inset-bottom));
	background: linear-gradient(160deg, #f5e8d3, var(--vus-bg-card) 32%);
}
.family-styles .style-switcher-title {
	font: 700 34rpx/1.4 "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	color: var(--vus-text-title);
}
.family-styles .style-switcher-close {
	width: 60rpx;
	height: 60rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.09);
}
.family-styles .style-switcher-tab-text {
	font-size: 27rpx;
}
.family-styles .style-preset-list {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	flex: 0 1 auto;
	min-height: 0;
}
.family-styles .style-preset-card {
	flex-direction: column;
	align-items: stretch;
	padding: 10rpx;
	gap: 10rpx;
	background: #fffdf8;
	border-color: var(--vus-hairline);
}
.family-styles .style-preset-card.active {
	background: #fbf1df;
	border-color: var(--vus-primary);
}
.family-styles .preset-canvas-preview,
.family-styles .preset-card-preview-row {
	width: 100%;
	height: 116rpx;
	border-radius: 12rpx;
}
.family-styles .preset-card-preview-row {
	justify-content: center;
	align-items: center;
	background: #f6eee0;
	gap: 24rpx;
}
.plate-preview {
	position: relative;
	width: 38px;
	height: 66px;
}
.family-styles .preset-card-mini {
	width: 36px;
	height: 64px;
}
.family-styles .preset-card-preview-row {
	height: 74px;
}
.family-styles .preset-name-row {
	justify-content: space-between;
	padding: 0 6rpx 4rpx;
	min-height: 40rpx;
}
.family-styles .preset-active-tag {
	font-size: 21rpx;
	background: #94442f;
	border-radius: 8rpx;
}
.night-preview {
	height: 100%;
	background: radial-gradient(circle at 18% 24%, #fff 1rpx, transparent 3rpx) 0 0/56rpx 42rpx,
		radial-gradient(ellipse at 52% 108%, #38496e, #0d1325 75%);
}
.line-preview {
	position: absolute;
	top: 46%;
	left: 36%;
	width: 28%;
	height: 22%;
	border: 3rpx solid currentColor;
	border-bottom: none;
}
.line-preview::before, .line-end {
	position: absolute;
	width: 11rpx;
	height: 11rpx;
	background: currentColor;
	border-radius: 50%;
}
.line-preview::before {
	content: '';
	left: 50%;
	top: -12rpx;
	transform: translateX(-50%);
}
.line-end {
	bottom: -4rpx;
	left: -7rpx;
}
.line-end:last-child {
	left: auto;
	right: -7rpx;
}
/* #ifdef H5 */
.family-styles {
	bottom: var(--window-bottom, 0px);
}
.family-styles .style-preset-card,
.family-styles .style-switcher-tab,
.family-styles .style-switcher-close {
	cursor: pointer;
}
/* #endif */

.style-switcher-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.style-switcher-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
@media (orientation: landscape) and (max-height: 540px) {
	.style-switcher-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.style-switcher-title { font-size: 17px; }
}
</style>
