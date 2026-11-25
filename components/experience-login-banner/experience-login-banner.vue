<template>
	<view v-if="visible" class="experience-login-banner" @click="goToLogin">
		<text class="experience-login-banner-text">{{ text }}</text>
	</view>
</template>

<script setup>
import { APP_CONFIG } from '@/config/app'

defineProps({
	visible: { type: Boolean, default: false },
	text: { type: String, default: '当前为体验用户，完整体验本应用功能请登录' }
})

const loginPagePath = APP_CONFIG.loginPagePath || '/pages/profile/login/login'

function goToLogin() {
	uni.reLaunch({ url: loginPagePath })
}
</script>

<style scoped>
.experience-login-banner {
	position: fixed;
	left: 50%;
	bottom: calc(36rpx + env(safe-area-inset-bottom));
	width: min(420rpx, calc(100vw - 48rpx));
	max-width: 420rpx;
	min-height: 92rpx;
	padding: 18rpx 26rpx;
	border-radius: 999rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	transform: translateX(-50%);
	background: linear-gradient(135deg, rgba(95, 46, 24, 0.96) 0%, rgba(138, 75, 42, 0.96) 100%);
	box-shadow: 0 16rpx 32rpx rgba(95, 46, 24, 0.22);
	z-index: 60;
}
/* #ifdef H5 */
/* H5 端有底部 TabBar（约 50px），banner 需要往上再抬 */
.experience-login-banner {
	bottom: calc(120rpx + env(safe-area-inset-bottom));
}
/* #endif */

.experience-login-banner-text {
	display: block;
	font-size: 24rpx;
	line-height: 1.5;
	font-weight: 600;
	text-align: center;
	color: #fff7ec;
}
</style>
