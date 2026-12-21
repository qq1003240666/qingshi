<template>
	<view class="qs-page qr-confirm-page">
		<view class="qs-panel qr-confirm-panel">
			<text class="qr-confirm-title vus-color--brown vus-font-bold">网页登录确认</text>
			<text v-if="ticketId" class="qr-confirm-desc vus-color--gray vus-text-center">
				确认后，网页端将以当前小程序账号登录青史
			</text>
			<text v-else class="qr-confirm-desc vus-color--gray vus-text-center">
				二维码已失效，请在网页刷新后重新扫码
			</text>

			<view v-if="confirmed" class="qr-confirm-result">
				<text class="qr-confirm-result-text vus-color--brown vus-text-center">已确认，请回到网页继续操作</text>
			</view>

			<view v-else-if="ticketId" class="qr-confirm-body">
				<text v-if="isAutoLoggingIn" class="qr-confirm-tip vus-color--gray vus-text-center">正在登录小程序并确认，请稍候…</text>
				<button
					v-else-if="hasLogin"
					class="qs-button qr-confirm-button"
					:disabled="isSubmitting"
					@click="onConfirm"
				>
					{{ isSubmitting ? '确认中...' : '确认在网页登录' }}
				</button>
				<template v-else>
					<text class="qr-confirm-tip vus-color--gray vus-text-center">小程序尚未登录，登录后会自动完成网页登录</text>
					<button class="qs-button qr-confirm-button" :disabled="isAutoLoggingIn" @click="onRetryLogin">
						登录并确认
					</button>
				</template>
			</view>

			<button class="qs-button qs-button-light qr-confirm-button" @click="goCareerPage">进入生涯首页</button>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest, setAuthStorage } from '@/utils/request'

const ticketId = ref('')
const hasLogin = ref(false)
const isAutoLoggingIn = ref(false)
const isSubmitting = ref(false)
const confirmed = ref(false)

// 体验用户的固定 uid：存在本地登录态但不算真实登录
const EXPERIENCE_UID = String(APP_CONFIG.experienceUser?.uid || '').trim()

onLoad(async options => {
	// 小程序码路径参数：scene=lt_xxx；调试时也支持直接传 ticket_id
	const rawScene = String(options?.scene || options?.q || '').trim()
	let scene = rawScene
	try {
		scene = decodeURIComponent(rawScene)
	} catch (e) {
		scene = rawScene
	}
	ticketId.value = scene || String(options?.ticket_id || '').trim()
	if (!ticketId.value) {
		return
	}
	if (readLoginState().valid) {
		hasLogin.value = true
		return
	}
	// 未登录或仍是体验用户：先自动登录，再自动确认网页登录
	if (await autoMiniProgramLogin()) {
		hasLogin.value = true
		await onConfirm()
	}
})

function readLoginState() {
	const uid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	const token = String(uni.getStorageSync(APP_CONFIG.storageKeys.accessToken) || '').trim()
	const isExperience = !uid || (!!EXPERIENCE_UID && uid === EXPERIENCE_UID)
	return { uid, token, valid: !!uid && !!token && !isExperience }
}

async function autoMiniProgramLogin() {
	if (isAutoLoggingIn.value) {
		return false
	}
	isAutoLoggingIn.value = true
	try {
		const loginResult = await new Promise((resolve, reject) => {
			uni.login({
				provider: 'weixin',
				success: resolve,
				fail: error => reject(new Error(error?.errMsg || '登录授权失败'))
			})
		})
		const response = await httpRequest('/login/wxlogin', {
			code: loginResult.code,
			invite_code: String(uni.getStorageSync('pending_invite_code') || '').trim(),
			family_invite: ''
		}, { needToken: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '自动登录失败', icon: 'none' })
			return false
		}
		setAuthStorage(response.data || {})
		return readLoginState().valid
	} catch (error) {
		uni.showToast({ title: error?.message || '自动登录失败', icon: 'none' })
		return false
	} finally {
		isAutoLoggingIn.value = false
	}
}

async function onRetryLogin() {
	if (await autoMiniProgramLogin()) {
		hasLogin.value = true
		await onConfirm()
	}
}

async function onConfirm() {
	if (!ticketId.value || isSubmitting.value) {
		return
	}
	isSubmitting.value = true
	try {
		const response = await httpRequest('/login/h5_qr_confirm', { ticket_id: ticketId.value })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '确认失败', icon: 'none' })
			return
		}
		confirmed.value = true
		uni.showToast({ title: '已确认', icon: 'success' })
	} catch (error) {
		uni.showToast({ title: error?.message || '确认失败', icon: 'none' })
	} finally {
		isSubmitting.value = false
	}
}

function goCareerPage() {
	uni.switchTab({ url: '/pages/career/career' })
}
</script>

<style scoped>
.qr-confirm-page {
	align-items: center;
	justify-content: center;
	min-height: 100vh;
	padding: 24px;
	box-sizing: border-box;
	background: var(--vus-bg-page, #fbf6ea);
}

.qr-confirm-panel {
	width: 100%;
	max-width: 420px;
	padding: 32px 24px;
	border-radius: 20px;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16px;
	box-sizing: border-box;
}

.qr-confirm-title {
	font-size: 20px;
}

.qr-confirm-desc {
	font-size: 14px;
	line-height: 1.6;
}

.qr-confirm-body {
	width: 100%;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14px;
}

.qr-confirm-tip {
	font-size: 13px;
	line-height: 1.6;
}

.qr-confirm-result-text {
	font-size: 15px;
	line-height: 1.6;
}

.qr-confirm-button {
	width: 100%;
	max-width: 320px;
}
</style>
