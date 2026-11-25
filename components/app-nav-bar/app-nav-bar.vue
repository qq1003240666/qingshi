<template>
	<view class="app-nav">
		<view
			class="app-nav__bar"
			:class="['app-nav--' + variant, { 'app-nav--floating': floating }]"
			:style="barStyle"
		>
			<view v-if="!floating" class="app-nav__side app-nav__side--left">
				<view v-if="showBack" class="app-nav__back" @click="onBack">
					<text class="app-nav__back-icon">‹</text>
					<text v-if="backText" class="app-nav__back-text">{{ backText }}</text>
				</view>
				<slot name="left"></slot>
			</view>
			<view v-else class="app-nav__back" @click="onBack">
				<text class="app-nav__back-icon">‹</text>
			</view>
			<text class="app-nav__title">{{ title }}</text>
			<view v-if="!floating" class="app-nav__side app-nav__side--right">
				<slot name="right"></slot>
			</view>
		</view>
		<view v-if="!floating" class="app-nav__placeholder" :style="placeholderStyle"></view>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	// 标题，留空则不显示
	title: { type: String, default: '' },
	// 是否显示返回按钮
	showBack: { type: Boolean, default: true },
	// 返回按钮文字（默认只有箭头）
	backText: { type: String, default: '' },
	// glass：毛玻璃米色（默认）；dark：深色（星空/沉浸场景）；transparent：透明
	variant: { type: String, default: 'glass' },
	// 浮动胶囊模式：画布类页面用，不占位、只显示「返回 + 标题」，避免遮挡画布
	floating: { type: Boolean, default: false },
	// 是否由组件内部处理返回逻辑，为 false 时页面监听 @back 自行处理
	autoBack: { type: Boolean, default: true }
})

const emit = defineEmits(['back'])

// 小程序端：胶囊按钮独占状态栏下方一条带（约 44px），普通导航条的内容整体下移到胶囊下方，
// 避免标题/右侧按钮被胶囊遮挡；H5 端状态栏按 0 计算，只占 44px 单行。
let statusBarHeight = 0
let navTop = 0
let navHeight = 44
// #ifdef MP
try {
	const sys = uni.getSystemInfoSync()
	statusBarHeight = Number(sys.statusBarHeight) || 0
	let menuBandHeight = 44
	try {
		const menu = uni.getMenuButtonBoundingClientRect()
		if (menu && menu.height) {
			menuBandHeight = (menu.top - statusBarHeight) * 2 + menu.height
		}
	} catch (e) {}
	navTop = statusBarHeight + menuBandHeight
	navHeight = navTop + 44
} catch (e) {}
// #endif

const barStyle = computed(() => {
	if (props.floating) {
		return `top:${statusBarHeight + 12}px;`
	}
	return navTop ? `padding-top:${navTop}px;height:${navHeight}px;` : ''
})

const placeholderStyle = computed(() => `height:${navHeight}px;`)

function goHome() {
	uni.switchTab({
		url: '/pages/career/career',
		fail: () => uni.reLaunch({ url: '/pages/career/career' })
	})
}

function onBack() {
	emit('back')
	if (!props.autoBack) {
		return
	}
	if (getCurrentPages().length > 1) {
		uni.navigateBack({ delta: 1, fail: goHome })
		return
	}
	goHome()
}
</script>

<style scoped>
.app-nav__bar {
	position: fixed;
	left: 0;
	right: 0;
	top: 0;
	z-index: 998;
	display: flex;
	align-items: center;
	justify-content: space-between;
	box-sizing: border-box;
	height: 44px;
	padding: 0 24rpx;
	background: rgba(251, 246, 234, 0.92);
	border-bottom: 1px solid rgba(138, 75, 42, 0.08);
}

.app-nav__side {
	display: flex;
	align-items: center;
	gap: 12rpx;
	min-width: 100rpx;
	position: relative;
	z-index: 2;
}

.app-nav__side--right {
	justify-content: flex-end;
}

.app-nav__back {
	display: flex;
	align-items: center;
	gap: 4rpx;
	padding: 6rpx 8rpx 6rpx 0;
}

.app-nav__back-icon {
	font-size: 46rpx;
	line-height: 1;
	margin-top: -4rpx;
	color: var(--vus-text-title, #3e2317);
}

.app-nav__back-text {
	font-size: 28rpx;
	color: var(--vus-text-title, #3e2317);
}

/* 绝对居中：左右操作区宽度不一致时标题也不偏移 */
.app-nav__title {
	position: absolute;
	left: 50%;
	transform: translateX(-50%);
	max-width: 56%;
	font-size: 30rpx;
	font-weight: 600;
	letter-spacing: 0.04em;
	color: var(--vus-text-title, #3e2317);
	overflow: hidden;
	white-space: nowrap;
	text-overflow: ellipsis;
}

/* 浮动胶囊：只放「返回 + 标题」，画布类页面用，不切断画布 */
.app-nav--floating {
	right: auto;
	left: 24rpx;
	top: 12px;
	width: auto;
	max-width: 60%;
	height: 64rpx;
	padding: 0 24rpx 0 12rpx;
	border-radius: 999rpx;
	background: rgba(251, 246, 234, 0.94);
	border-bottom: none;
	box-shadow: 0 8rpx 24rpx rgba(62, 35, 23, 0.12);
}

.app-nav--floating .app-nav__title {
	position: static;
	transform: none;
	max-width: none;
	margin-left: 6rpx;
	font-size: 28rpx;
}

/* 深色：星空/沉浸场景 */
.app-nav--dark {
	background: rgba(5, 8, 16, 0.86);
	border-bottom-color: rgba(255, 255, 255, 0.08);
}

.app-nav--dark .app-nav__title,
.app-nav--dark .app-nav__back-text,
.app-nav--dark .app-nav__back-icon {
	color: rgba(255, 255, 255, 0.94);
}

/* 透明：叠在画布/大图上 */
.app-nav--transparent {
	background: transparent;
	border-bottom-color: transparent;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.app-nav__bar:not(.app-nav--floating) {
		left: 50%;
		right: auto;
		transform: translateX(-50%);
		width: 100%;
		max-width: 960px;
		background: rgba(251, 246, 234, 0.82);
		backdrop-filter: saturate(180%) blur(14px);
		-webkit-backdrop-filter: saturate(180%) blur(14px);
		border-radius: 0 0 20px 20px;
		box-shadow: 0 2px 14px rgba(62, 35, 23, 0.05);
	}

	.app-nav__bar.app-nav--dark:not(.app-nav--floating) {
		background: rgba(5, 8, 16, 0.86);
	}
}
/* #endif */
</style>
