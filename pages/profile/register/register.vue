<template>
	<view class="qs-page register-page">
		<view class="register-stage">
			<view class="halo halo-left"></view>
			<view class="halo halo-right"></view>

			<view class="qs-panel register-panel">
				<view class="brand-block">
					<view class="brand-icon-wrap">
						<image class="brand-icon" src="/static/base/史.png" mode="aspectFill"></image>
					</view>
					<text class="brand-kicker">QING SHI</text>
					<text class="brand-title">注册账号</text>
				</view>

				<view class="register-form">
					<view class="input-wrapper">
						<input
							v-model="registerPhone"
							class="qs-input"
							type="number"
							placeholder="请输入手机号"
							maxlength="11"
						/>
					</view>
					<view class="input-wrapper input-wrapper-code">
						<input
							v-model="registerCode"
							class="qs-input qs-input-code"
							type="number"
							placeholder="请输入验证码"
							maxlength="6"
						/>
						<view
							class="code-btn"
							:class="{ 'code-btn-disabled': registerCountdown > 0 || isSendingCode }"
							@click="onSendRegisterCode"
						>
							<text class="code-btn-text">
								{{ registerCountdown > 0 ? `${registerCountdown}s` : (isSendingCode ? '发送中' : '获取验证码') }}
							</text>
						</view>
					</view>
					<button
						class="qs-button register-button"
						:disabled="isLoading"
						@click="onRegister"
					>
						{{ isLoading ? '注册中...' : '注册' }}
					</button>
					<view class="register-actions">
						<text class="register-action-link" @click="goLogin">已有账号？去登录</text>
					</view>
				</view>

				<view class="agreement-row" @click="toggleAgreement">
					<view class="agreement-check" :class="{ 'agreement-check-active': isAgreed }">
						<text v-if="isAgreed" class="agreement-check-icon">✓</text>
					</view>
					<text class="agreement-text">
						注册即表示同意
						<text class="agreement-link" @click.stop="openAgreement('user')">《用户协议》</text>
						和
						<text class="agreement-link" @click.stop="openAgreement('privacy')">《隐私政策》</text>
					</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { setAuthStorage } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { httpRequest } from '@/utils/request'

const registerPhone = ref('')
const registerCode = ref('')
const registerCountdown = ref(0)
const isSendingCode = ref(false)
const isLoading = ref(false)
const isAgreed = ref(false)
let registerTimer = null

function startCountdown() {
	registerCountdown.value = 60
	registerTimer = setInterval(() => {
		registerCountdown.value--
		if (registerCountdown.value <= 0) {
			clearInterval(registerTimer)
			registerTimer = null
		}
	}, 1000)
}

onUnmounted(() => {
	if (registerTimer) {
		clearInterval(registerTimer)
	}
})

function toggleAgreement() {
	isAgreed.value = !isAgreed.value
}

function ensureAgreed() {
	if (isAgreed.value) {
		return true
	}
	uni.showToast({ title: '请先同意用户协议与隐私政策', icon: 'none' })
	return false
}

function openAgreement(type) {
	uni.navigateTo({ url: `/pages/profile/login/agreement/agreement?type=${type}` })
}

function goLogin() {
	uni.navigateBack({ fail: () => {
		uni.redirectTo({ url: '/pages/profile/login/login' })
	}})
}

async function cacheProfileQuotaInfo() {
	const quotaResponse = await httpRequest('/get_user_storage_quota', {}, { showErrorToast: false })
	if (!quotaResponse || quotaResponse.code !== 200) {
		return
	}
	const quotaData = quotaResponse.data || {}
	uni.setStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo, {
		storage_limit_bytes: Number(quotaData.storage_limit_bytes || 0),
		used_bytes: Number(quotaData.used_bytes || 0),
		reserved_bytes: Number(quotaData.reserved_bytes || 0),
		remaining_bytes: Number(quotaData.remaining_bytes || 0),
		usage_percent: Number(quotaData.usage_percent || 0),
		remaining_percent: Number(quotaData.remaining_percent || 0)
	})
}

async function onSendRegisterCode() {
	if (!ensureAgreed()) {
		return
	}
	const phone = registerPhone.value.trim()
	if (!phone || !/^1[3-9]\d{9}$/.test(phone)) {
		uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
		return
	}
	if (registerCountdown.value > 0 || isSendingCode.value) {
		return
	}
	isSendingCode.value = true
	try {
		const response = await httpRequest('/login/sms_send', { phone, scene: 'register' }, { needToken: false, showErrorToast: false })
		if (response && response.code === 200) {
			uni.showToast({ title: '验证码已发送', icon: 'none' })
			startCountdown()
		} else {
			uni.showToast({ title: response?.message || '验证码发送失败', icon: 'none' })
		}
	} catch (error) {
		uni.showToast({ title: '验证码发送失败', icon: 'none' })
	} finally {
		isSendingCode.value = false
	}
}

async function onRegister() {
	if (!ensureAgreed()) {
		return
	}
	const phone = registerPhone.value.trim()
	const code = registerCode.value.trim()
	if (!phone || !/^1[3-9]\d{9}$/.test(phone)) {
		uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
		return
	}
	if (!code) {
		uni.showToast({ title: '请输入验证码', icon: 'none' })
		return
	}
	isLoading.value = true
	try {
		const inviteCode = String(uni.getStorageSync('pending_invite_code') || '').trim()
		const response = await httpRequest('/login/sms_register', { phone, code, invite_code: inviteCode }, { needToken: false, showErrorToast: false })
		if (response && response.code === 200) {
			uni.removeStorageSync('pending_invite_code')
			const authData = response.data || {}
			setAuthStorage(authData)
			const safeUid = String(authData.uid || '').trim()
			if (safeUid) {
				await getUserinfo(safeUid, true)
				await cacheProfileQuotaInfo()
			}
			uni.showToast({ title: '注册成功', icon: 'success' })
			const redirectUrl = String(authData.auto_register_redirect_url || `/pages/profile/completeProfile/completeProfile?uid=${encodeURIComponent(safeUid)}&auto_registered=1`).trim()
			setTimeout(() => {
				uni.redirectTo({ url: redirectUrl })
			}, 500)
		} else {
			uni.showToast({ title: response?.message || '注册失败', icon: 'none' })
		}
	} catch (error) {
		uni.showToast({ title: '注册失败', icon: 'none' })
	} finally {
		isLoading.value = false
	}
}

onLoad((options) => {
	const inviteCode = String(options?.invite_code || '').trim()
	if (inviteCode) {
		uni.setStorageSync('pending_invite_code', inviteCode)
	}
})
</script>

<style scoped>
.register-page {
	align-items: center;
	justify-content: center;
	min-height: 100vh;
	padding: 0;
}

.register-stage {
	position: relative;
	width: 100%;
	min-height: 100vh;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 0;
}

.halo {
	position: absolute;
	width: 220rpx;
	height: 220rpx;
	border-radius: 50%;
	filter: blur(30rpx);
	opacity: 0.4;
	pointer-events: none;
}

.halo-left {
	left: 20rpx;
	top: 60rpx;
	background: rgba(212, 159, 82, 0.3);
}

.halo-right {
	right: 20rpx;
	top: 220rpx;
	background: rgba(138, 75, 42, 0.2);
}

.register-panel {
	position: relative;
	z-index: 1;
	width: 100%;
	max-width: 720rpx;
	padding: 24rpx 40rpx 24rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 22rpx;
	background: transparent;
	box-shadow: none;
	border: none;
}

.brand-block {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
	width: 100%;
	margin-bottom: 6rpx;
}

.brand-icon-wrap {
	width: 50vw;
	height: 50vw;
	max-width: 380rpx;
	max-height: 380rpx;
	border-radius: 50%;
	background: rgba(255, 250, 242, 0.88);
	border: 4rpx solid rgba(138, 75, 42, 0.16);
	box-shadow: 0 24rpx 54rpx rgba(95, 46, 24, 0.12);
}

.brand-icon {
	width: 100%;
	height: 100%;
	border-radius: 50%;
}

.brand-kicker {
	font-size: 20rpx;
	letter-spacing: 8rpx;
	color: #a07f57;
}

.brand-title {
	font-size: 42rpx;
	font-weight: 700;
	color: #442517;
}

.register-form {
	width: 100%;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.input-wrapper {
	width: 100%;
	display: flex;
	align-items: center;
	background: rgba(255, 255, 255, 0.9);
	border-radius: 16rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	padding: 0 24rpx;
}

.qs-input {
	flex: 1;
	height: 88rpx;
	font-size: 28rpx;
	color: #442517;
}

.qs-input-code {
	flex: 1;
}

.input-wrapper-code {
	gap: 16rpx;
}

.code-btn {
	flex-shrink: 0;
	padding: 12rpx 24rpx;
	border-radius: 12rpx;
	background: rgba(138, 75, 42, 0.08);
}

.code-btn-disabled {
	opacity: 0.5;
}

.code-btn-text {
	font-size: 24rpx;
	color: #8a4b2a;
	white-space: nowrap;
}

.register-button {
	margin-top: 4rpx;
	width: 100%;
}

.register-actions {
	display: flex;
	justify-content: center;
	padding-top: 4rpx;
}

.register-action-link {
	font-size: 26rpx;
	color: #8a4b2a;
}

.agreement-row {
	display: flex;
	align-items: flex-start;
	justify-content: center;
	gap: 14rpx;
	padding-top: 8rpx;
	width: 100%;
}

.agreement-check {
	width: 34rpx;
	height: 34rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.4);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	margin-top: 4rpx;
}

.agreement-check-active {
	background: #8a4b2a;
	border-color: #8a4b2a;
}

.agreement-check-icon {
	font-size: 20rpx;
	color: #fff;
}

.agreement-text {
	font-size: 24rpx;
	line-height: 1.8;
	color: #6f6255;
	text-align: center;
}

.agreement-link {
	color: #8a4b2a;
}
</style>
