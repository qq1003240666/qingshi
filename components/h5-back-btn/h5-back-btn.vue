<template>
	<!-- #ifdef H5 -->
	<view v-if="visible" class="h5-back-btn" :style="btnStyle" @click="handleBack">
		<text class="h5-back-btn-icon">‹</text>
	</view>
	<!-- #endif -->
</template>

<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'

const props = defineProps({
	// 覆盖默认 top（页面自带顶部栏时可下移，如 top="100rpx"）
	top: { type: String, default: '' }
})

// 插件窗口（Electron/Chrome --app）有自绘标题栏（z-index=2147483647），
// 返回按钮在标题栏里，页面内的悬浮按钮会被彻底盖住，直接隐藏避免冗余。
// 普通浏览器打开 H5 时这些 DOM 不存在，悬浮按钮正常显示。
const visible = ref(true)
let bodyObserver = null

function checkShellBar() {
	const hasShellBar = typeof document !== 'undefined' && (
		document.getElementById('qingshi-shell-bar') ||
		document.getElementById('qingshi-frame-bar')
	)
	visible.value = !hasShellBar
}

onMounted(() => {
	checkShellBar()
	if (typeof MutationObserver !== 'undefined' && document.body) {
		bodyObserver = new MutationObserver(checkShellBar)
		bodyObserver.observe(document.body, { childList: true })
	}
})

onUnmounted(() => {
	if (bodyObserver) bodyObserver.disconnect()
})

const btnStyle = computed(() => (props.top ? { top: props.top } : {}))

function goHome() {
	uni.switchTab({
		url: '/pages/career/career',
		fail: () => uni.reLaunch({ url: '/pages/career/career' })
	})
}

function handleBack() {
	// 页面栈大于 1 时正常返回；否则（直接打开/被 reLaunch 进来）回生涯首页兜底
	if (getCurrentPages().length > 1) {
		uni.navigateBack({ delta: 1, fail: goHome })
	} else {
		goHome()
	}
}
</script>

<style scoped>
/* H5 悬浮返回按钮：右上角灰色半透明圆钮，仅在 H5 编译进来 */
.h5-back-btn {
	position: fixed;
	top: 8px;
	right: 24rpx;
	/* 高于 uni-page-head(998)，低于 AI 悬浮球(9998) */
	z-index: 999;
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.28);
	display: flex;
	align-items: center;
	justify-content: center;
}

.h5-back-btn:active {
	background: rgba(0, 0, 0, 0.45);
}

.h5-back-btn-icon {
	font-size: 44rpx;
	color: rgba(255, 255, 255, 0.92);
	line-height: 1;
	margin-top: -4rpx;
}
</style>
