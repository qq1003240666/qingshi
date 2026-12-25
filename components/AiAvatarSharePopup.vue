<template>
	<view v-if="visible" class="ai-share-overlay" @click="closePopup">
		<view class="ai-share-dialog" @click.stop>
			<view class="ai-share-header">
				<text class="ai-share-title vus-fs-13 vus-fw-600">分享 AI 分身</text>
				<view class="ai-share-close" @click="closePopup">×</view>
			</view>
			<text class="ai-share-subtitle vus-fs-10">扫码后进入发现页，即可与该分身对话</text>
			<view class="ai-share-body">
				<text v-if="loading" class="ai-share-status vus-fs-12">二维码生成中...</text>
				<view v-else-if="miniQrcode && h5Qrcode" class="ai-share-codes">
					<view class="ai-share-code-item">
						<text class="ai-share-code-title vus-fs-12">小程序码</text>
						<image class="ai-share-qrcode" :src="miniQrcode" mode="aspectFit" />
						<text class="ai-share-code-desc vus-fs-10">扫码进入小程序聊天</text>
					</view>
					<view class="ai-share-code-item">
						<text class="ai-share-code-title vus-fs-12">H5 网页二维码</text>
						<image class="ai-share-qrcode" :src="h5Qrcode" mode="aspectFit" />
						<text class="ai-share-code-desc vus-fs-10">扫码进入网页聊天</text>
					</view>
				</view>
				<text v-else class="ai-share-status error vus-fs-12">{{ errorMessage || '二维码生成失败，请重试' }}</text>
			</view>
			<text class="ai-share-tip vus-fs-10">仅已激活且所有人可见的分身支持分享</text>
			<view v-if="!loading && (!miniQrcode || !h5Qrcode)" class="ai-share-retry" @click="generateQrcode">
				<text class="vus-fs-12">重新生成</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { httpRequest } from '@/utils/request'

const props = defineProps({
	visible: { type: Boolean, default: false },
	avatar: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['update:visible', 'close'])

const loading = ref(false)
const miniQrcode = ref('')
const h5Qrcode = ref('')
const errorMessage = ref('')

function closePopup() {
	emit('update:visible', false)
	emit('close')
}

function getClientPlatform() {
	let platform = 'mp-weixin'
	// #ifdef MP-TOUTIAO
	platform = 'mp-toutiao'
	// #endif
	return platform
}

function getEnvVersion() {
	let envVersion = 'release'
	// #ifdef MP-WEIXIN
	try {
		envVersion = uni.getAccountInfoSync()?.miniProgram?.envVersion || 'release'
	} catch (e) {}
	// #endif
	return ['release', 'trial', 'develop'].includes(envVersion) ? envVersion : 'release'
}

async function generateQrcode() {
	if (loading.value) return
	const avatarId = String(props.avatar?.avatar_id || '').trim()
	if (!avatarId) {
		errorMessage.value = '缺少分身 ID'
		return
	}
	if (props.avatar?.status !== 'active') {
		uni.showToast({ title: '请先保存并激活 AI 形象', icon: 'none' })
		closePopup()
		return
	}
	if (props.avatar?.permission?.visibility !== 'all') {
		uni.showToast({ title: '请先将可见范围设为所有人可见', icon: 'none' })
		closePopup()
		return
	}

	loading.value = true
	miniQrcode.value = ''
	h5Qrcode.value = ''
	errorMessage.value = ''
	try {
		const resp = await httpRequest('/ai_avatar/get_share_qrcode', {
			avatar_id: avatarId,
			client_platform: getClientPlatform(),
			env_version: getEnvVersion(),
		}, { method: 'POST', showErrorToast: false })
		const nextMiniQrcode = String(resp?.data?.qrcode_base64 || '').trim()
		const nextH5Qrcode = String(resp?.data?.h5_qrcode_base64 || '').trim()
		if (resp?.code === 200 && nextMiniQrcode && nextH5Qrcode) {
			miniQrcode.value = nextMiniQrcode
			h5Qrcode.value = nextH5Qrcode
		} else {
			errorMessage.value = resp?.code === 200
				? '二维码数据不完整，请重试'
				: (resp?.message || '二维码生成失败，请重试')
		}
	} catch (e) {
		errorMessage.value = '网络错误，请稍后重试'
	} finally {
		loading.value = false
	}
}

watch(() => props.visible, (visible) => {
	if (visible) generateQrcode()
}, { immediate: true })
</script>

<style scoped>
.ai-share-overlay {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	z-index: 9998;
	padding: 40rpx;
	box-sizing: border-box;
	background: rgba(0, 0, 0, 0.45);
	display: flex;
	align-items: center;
	justify-content: center;
}
.ai-share-dialog {
	width: 680rpx;
	max-width: 100%;
	max-height: 90vh;
	overflow-y: auto;
	box-sizing: border-box;
	padding: 28rpx;
	border-radius: 28rpx;
	background: var(--vus-bg-card);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
}
.ai-share-header {
	width: 100%;
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.ai-share-title {
	color: var(--qs-brand-deep);
}
.ai-share-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	color: var(--vus-text-muted);
	font-size: 36rpx;
}
.ai-share-subtitle,
.ai-share-tip {
	color: var(--vus-text-muted);
	text-align: center;
}
.ai-share-body {
	width: 100%;
	min-height: 300rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.ai-share-codes {
	width: 100%;
	display: flex;
	align-items: stretch;
	justify-content: center;
	gap: 16rpx;
}
.ai-share-code-item {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 10rpx;
	padding: 16rpx 8rpx;
	border-radius: 20rpx;
	background: rgba(138, 109, 59, 0.05);
}
.ai-share-code-title {
	color: var(--vus-text-title);
	font-weight: 600;
}
.ai-share-code-desc {
	color: var(--vus-text-muted);
	text-align: center;
}
.ai-share-qrcode {
	width: 260rpx;
	height: 260rpx;
	flex-shrink: 0;
}
.ai-share-status {
	color: var(--vus-text-secondary);
	text-align: center;
}
.ai-share-status.error {
	color: #b34a3c;
}
.ai-share-retry {
	padding: 14rpx 36rpx;
	border-radius: 999rpx;
	background: var(--vus-primary);
}
.ai-share-retry text {
	color: #fff;
}

.ai-share-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.ai-share-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
