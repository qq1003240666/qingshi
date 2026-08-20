<template>
	<view class="qs-page login-page">
		<view class="login-stage">
			<view class="halo halo-left"></view>
			<view class="halo halo-right"></view>

			<view class="qs-panel login-panel">
				<view class="brand-block">
					<view class="brand-icon-wrap">
						<image class="brand-icon" src="/static/base/史.png" mode="aspectFill"></image>
					</view>
					<text class="brand-kicker">QING SHI</text>
					<text class="brand-title">青史永存</text>
				</view>

				<template v-if="isWebPlatform">
					<view class="web-form">
						<view class="input-wrapper">
							<input
								v-model="loginPhone"
								class="qs-input"
								type="number"
								placeholder="请输入手机号"
								maxlength="11"
							/>
						</view>
						<view class="input-wrapper input-wrapper-code">
							<input
								v-model="loginCode"
								class="qs-input qs-input-code"
								type="number"
								placeholder="请输入验证码"
								maxlength="6"
							/>
							<view
								class="code-btn"
								:class="{ 'code-btn-disabled': loginCountdown > 0 || isSendingCode }"
								@click="onSendLoginCode"
							>
								<text class="code-btn-text">
									{{ loginCountdown > 0 ? `${loginCountdown}s` : (isSendingCode ? '发送中' : '获取验证码') }}
								</text>
							</view>
						</view>
						<button
							class="qs-button login-button"
							:disabled="isLoading"
							@click="onSmsLogin"
						>
							{{ isLoading ? '登录中...' : '登录' }}
						</button>
						<view class="web-actions">
							<text class="web-action-link" @click="goRegister">没有账号？去注册</text>
						</view>
					</view>
				</template>

				<template v-else>
					<button
						v-if="canShowWechatLogin"
						class="qs-button login-button"
						:disabled="isLoading"
						@click="onWxLogin"
					>
						{{ isLoading && loadingMode === 'wx' ? '微信登录中...' : '微信小程序一键登录' }}
					</button>

					<button
						v-if="canShowToutiaoLogin"
						class="qs-button login-button"
						:disabled="isLoading"
						@click="onToutiaoLogin"
					>
						{{ isLoading && loadingMode === 'dy' ? '抖音登录中...' : '抖音小程序一键登录' }}
					</button>

					<view v-if="!canShowWechatLogin && !canShowToutiaoLogin" class="platform-panel">
						<text class="platform-panel-text">请在微信小程序或抖音小程序中打开，以使用正式登录。</text>
					</view>
				</template>

				<view class="agreement-row" @click="toggleAgreement">
					<view class="agreement-check" :class="{ 'agreement-check-active': isAgreed }">
						<text v-if="isAgreed" class="agreement-check-icon">✓</text>
					</view>
					<text class="agreement-text">
						登录即表示同意
						<text class="agreement-link" @click.stop="openAgreement('user')">《用户协议》</text>
						和
						<text class="agreement-link" @click.stop="openAgreement('privacy')">《隐私政策》</text>
					</text>
				</view>

				<button v-if="isRealLogin" class="qs-button qs-button-light" @click="goCareerPage">进入生涯首页</button>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { clearAuthStorage, httpRequest, setAuthStorage } from '@/utils/request'
import { clearUserCache, getUserinfo } from '@/utils/userCache'

const platform = ref('web')
const isAgreed = ref(false)
const isLoading = ref(false)
const loadingMode = ref('')
const isRealLogin = ref(false)

const canShowWechatLogin = computed(() => platform.value === 'mp-weixin')
const canShowToutiaoLogin = computed(() => platform.value === 'mp-toutiao')
const isWebPlatform = computed(() => platform.value === 'web')

const loginPhone = ref('')
const loginCode = ref('')
const loginCountdown = ref(0)
const isSendingCode = ref(false)
let loginTimer = null

function startCountdown() {
	loginCountdown.value = 60
	loginTimer = setInterval(() => {
		loginCountdown.value--
		if (loginCountdown.value <= 0) {
			clearInterval(loginTimer)
			loginTimer = null
		}
	}, 1000)
}

onUnmounted(() => {
	if (loginTimer) {
		clearInterval(loginTimer)
	}
})

function syncLoginState() {
	isRealLogin.value = !!String(uni.getStorageSync('myUid') || '').trim()
}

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

function goRegister() {
	uni.navigateTo({ url: '/pages/profile/register/register' })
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

async function warmLoginUserCache(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	const userinfo = await getUserinfo(safeUid, true)
	await cacheProfileQuotaInfo()
	return userinfo || {}
}

function redirectToCareerThenOpenProfile(uid, profileUrl) {
	const safeUid = String(uid || '').trim()
	const safeProfileUrl = String(profileUrl || '').trim()
	if (!safeUid || !safeProfileUrl) {
		goCareerPage()
		return
	}
	uni.switchTab({
		url: `/pages/career/career`,
		success: () => {
			setTimeout(() => {
				uni.navigateTo({ url: safeProfileUrl })
			}, 30)
		},
		fail: () => {
			uni.navigateTo({ url: safeProfileUrl })
		}
	})
}

async function handleLoginSuccess(authData) {
	uni.removeStorageSync('pending_invite_code')
	setAuthStorage(authData || {})
	const loginUserinfo = await warmLoginUserCache(authData?.uid)
	syncLoginState()
	if (authData?.auto_registered) {
		const redirectUrl = String(authData?.auto_register_redirect_url || `/pages/profile/completeProfile/completeProfile?uid=${encodeURIComponent(String(authData?.uid || '').trim())}&auto_registered=1`).trim()
		uni.showToast({ title: String(authData?.auto_register_message || '请先完善基础资料').trim(), icon: 'none' })
		setTimeout(() => {
			uni.redirectTo({ url: redirectUrl })
		}, 300)
		return
	}
	if (!String(loginUserinfo?.birthday || '').trim()) {
		const redirectUrl = `/pages/profile/completeProfile/completeProfile?uid=${encodeURIComponent(String(authData?.uid || '').trim())}`
		uni.showToast({ title: '请先完善生日等基础资料', icon: 'none' })
		setTimeout(() => {
			uni.redirectTo({ url: redirectUrl })
		}, 300)
		return
	}
	if (authData?.need_profile_completion) {
		const completionMessage = String(authData?.profile_completion_message || '需要填写出生年月和昵称，才可以完整体验本应用完整内容').trim()
		const redirectUrl = String(authData?.profile_completion_redirect_url || `/pages/profile/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(String(authData?.uid || '').trim())}`).trim()
		uni.showModal({
			title: '完善资料',
			content: completionMessage,
			confirmText: '立即设置',
			cancelText: '稍后再说',
			success: result => {
				if (result.confirm && redirectUrl) {
					redirectToCareerThenOpenProfile(authData?.uid, redirectUrl)
					return
				}
				goCareerPage()
			},
			fail: () => {
				goCareerPage()
			}
		})
		return
	}
	uni.showToast({ title: '登录成功', icon: 'success' })
	setTimeout(() => {
		goCareerPage()
	}, 500)
}

async function callMiniProgramLogin(provider, api, loginOptions = {}) {
	if (!ensureAgreed()) {
		return
	}
	isLoading.value = true
	loadingMode.value = provider === 'weixin' ? 'wx' : 'dy'
	try {
		const loginResult = await new Promise((resolve, reject) => {
			uni.login({
				provider,
				...loginOptions,
				success: resolve,
				fail: err => reject(new Error(err?.errMsg || '登录授权失败'))
			})
		})
		const inviteCode = String(uni.getStorageSync('pending_invite_code') || '').trim()
		const response = await httpRequest(api, { code: loginResult.code, invite_code: inviteCode }, { needToken: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '登录失败', icon: 'none' })
			return
		}
		await handleLoginSuccess(response.data || {})
	} catch (error) {
		uni.showToast({ title: error?.message || '登录失败', icon: 'none' })
	} finally {
		isLoading.value = false
		loadingMode.value = ''
	}
}

async function onWxLogin() {
	await callMiniProgramLogin('weixin', '/login/wxlogin')
}

async function onToutiaoLogin() {
	await callMiniProgramLogin('toutiao', '/login/dylogin', { force: true })
}

async function onSendLoginCode() {
	if (!ensureAgreed()) {
		return
	}
	const phone = loginPhone.value.trim()
	if (!phone || !/^1[3-9]\d{9}$/.test(phone)) {
		uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
		return
	}
	if (loginCountdown.value > 0 || isSendingCode.value) {
		return
	}
	isSendingCode.value = true
	try {
		const response = await httpRequest('/login/sms_send', { phone, scene: 'login' }, { needToken: false, showErrorToast: false })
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

async function onSmsLogin() {
	if (!ensureAgreed()) {
		return
	}
	const phone = loginPhone.value.trim()
	const code = loginCode.value.trim()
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
		const response = await httpRequest('/login/sms_login', { phone, code }, { needToken: false, showErrorToast: false })
		if (response && response.code === 200) {
			await handleLoginSuccess(response.data || {})
		} else {
			uni.showToast({ title: response?.message || '登录失败', icon: 'none' })
		}
	} catch (error) {
		uni.showToast({ title: '登录失败', icon: 'none' })
	} finally {
		isLoading.value = false
	}
}

function goCareerPage() {
	uni.switchTab({ url: '/pages/career/career' })
}

function resetLoginState() {
	clearUserCache()
	clearAuthStorage()
	syncLoginState()
	uni.showToast({ title: '已清理当前登录态', icon: 'none' })
}

onLoad(options => {
	if (options?.message) {
		uni.showToast({ title: decodeURIComponent(options.message), icon: 'none' })
	}
	const inviteCode = String(options?.invite_code || '').trim()
	if (inviteCode) {
		uni.setStorageSync('pending_invite_code', inviteCode)
	}
	try {
		const systemInfo = uni.getSystemInfoSync()
		platform.value = systemInfo.uniPlatform || 'web'
	} catch (error) {
		platform.value = 'web'
	}
	syncLoginState()
	if (options?.reset === '1') {
		resetLoginState()
	}
})
</script>

<style scoped>
.login-page {
	align-items: center;
	justify-content: center;
	min-height: 100vh;
	padding: 0;
}

.login-stage {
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

.login-panel {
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
	width: 70vw;
	height: 70vw;
	max-width: 520rpx;
	max-height: 520rpx;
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

.web-form {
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

.login-button {
	margin-top: 4rpx;
	width: 100%;
}

.web-actions {
	display: flex;
	justify-content: center;
	padding-top: 4rpx;
}

.web-action-link {
	font-size: 26rpx;
	color: #8a4b2a;
}

.platform-panel {
	width: 100%;
	padding: 24rpx;
	border-radius: 22rpx;
	background: rgba(138, 75, 42, 0.05);
}

.platform-panel-text {
	font-size: 26rpx;
	line-height: 1.8;
	color: #6f6255;
	text-align: center;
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
