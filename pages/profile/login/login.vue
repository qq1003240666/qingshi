<template>
	<view class="qs-page login-page">
		<view class="login-stage">
			<view class="halo halo-left"></view>
			<view class="halo halo-right"></view>

			<view class="qs-panel login-panel">
				<view class="brand-block vus-box column">
					<view class="brand-icon-wrap">
						<image class="brand-icon" src="/static/base/史.png" mode="aspectFill"></image>
					</view>
					<text class="brand-kicker vus-color--gray">QING SHI</text>
					<text class="brand-title vus-color--brown vus-font-bold">青史永存</text>
				</view>

				<template v-if="isWebPlatform">
					<view class="web-login-tabs">
						<view
							class="web-login-tab"
							:class="{ 'web-login-tab-active': webLoginMode === 'sms' }"
							@click="switchWebLoginMode('sms')"
						>
							<text class="web-login-tab-text">手机号登录</text>
							<view class="web-login-tab-line"></view>
						</view>
						<view
							class="web-login-tab"
							:class="{ 'web-login-tab-active': webLoginMode === 'qr' }"
							@click="switchWebLoginMode('qr')"
						>
							<text class="web-login-tab-text">扫码登录</text>
							<view class="web-login-tab-line"></view>
						</view>
					</view>
					<view v-show="webLoginMode === 'qr'" class="web-qr-card">
						<template v-if="qrCodeImage">
							<view class="qr-code-frame" :class="{ 'qr-code-frame-expired': qrExpired }">
								<image class="qr-code-image" :src="qrCodeImage" mode="aspectFit"></image>
								<view v-if="qrExpired" class="qr-code-mask" @click="onStartQrLogin">
									<view class="qr-code-refresh-btn">
										<text class="qr-code-refresh-text">刷新二维码</text>
									</view>
								</view>
							</view>
							<text class="qr-code-title vus-color--brown">微信扫码登录</text>
						</template>
						<button
							v-else
							class="qs-button login-button"
							:disabled="qrLoading"
							@click="onStartQrLogin"
						>
							{{ qrLoading ? '生成二维码中...' : '获取登录二维码' }}
						</button>
					</view>
					<view v-show="webLoginMode === 'sms'" class="web-form vus-box column">
						<view class="input-wrapper vus-radius-8 vus-px-24">
							<input
								v-model="loginPhone"
								class="qs-input vus-color--brown"
								type="number"
								placeholder="请输入手机号"
								placeholder-style="color:var(--vus-text-placeholder)"
								maxlength="11"
							/>
						</view>
						<view class="input-wrapper input-wrapper-code vus-radius-8 vus-px-24">
							<input
								v-model="loginCode"
								class="qs-input qs-input-code vus-color--brown"
								type="number"
								placeholder="请输入验证码"
								placeholder-style="color:var(--vus-text-placeholder)"
								maxlength="6"
							/>
							<view
								class="code-btn"
								:class="{ 'code-btn-disabled': loginCountdown > 0 || isSendingCode }"
								@click="onSendLoginCode"
							>
								<text class="code-btn-text vus-color--brown">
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
						<!-- #ifndef H5 -->
						<!-- H5 端不开放注册：注册统一走微信小程序一键注册并绑定手机号 -->
						<view class="web-actions">
							<text class="web-action-link vus-color--brown" @click="goRegister">没有账号？去注册</text>
						</view>
						<!-- #endif -->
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

					<view v-if="!canShowWechatLogin && !canShowToutiaoLogin" class="platform-panel vus-radius-12 vus-pa-24">
						<text class="platform-panel-text vus-color--gray vus-text-center">请在微信小程序或抖音小程序中打开，以使用正式登录。</text>
					</view>
				</template>

				<view class="agreement-row" @click="toggleAgreement">
					<view class="agreement-check" :class="{ 'agreement-check-active': isAgreed }">
						<text v-if="isAgreed" class="agreement-check-icon vus-color--white">✓</text>
					</view>
					<text class="agreement-text vus-color--gray vus-text-center">
						登录即表示同意
						<text class="agreement-link vus-color--brown" @click.stop="openAgreement('user')">《用户协议》</text>
						和
						<text class="agreement-link vus-color--brown" @click.stop="openAgreement('privacy')">《隐私政策》</text>
					</text>
				</view>

				<!-- 扫码邀请：查看即将加入的家庭关系（所有平台可见） -->
				<view v-if="hasFamilyInvite" class="invite-preview-block">
					<text v-if="inviteType === 'tmp_replace'" class="invite-preview-tip vus-color--gray">
						已通过替换邀请进入，注册后将替换虚拟用户并继承其家庭关系
					</text>
					<text v-else class="invite-preview-tip vus-color--gray">
						已通过家庭邀请进入<text v-if="familyRole" class="invite-preview-role vus-color--brown">，注册后你将以{{ familyRole }}的身份加入下面家庭</text>
					</text>
					<button class="qs-button qs-button-light login-action-btn" @click="openInvitePreview">查看家庭关系</button>
				</view>
				<view class="login-action-row">
					<button class="qs-button qs-button-light login-action-btn" @click="goCareerPage">进入生涯首页</button>
				</view>
			</view>
		</view>
		<FamilyInvitePreviewPopup
			:visible="invitePreviewVisible"
			:inviter-uid="inviterUid"
			:anchor-uid="anchorUid"
			:family-id="familyId"
			:family-type="familyType"
			:role="role"
			:family-role="familyRole"
			:family-layer-data="familyLayerData"
			:invite-type="inviteType"
			:tmp-user-info="tmpUserInfo"
			:tmp-user-family-preview="tmpUserFamilyPreview"
			@update:visible="(v) => (invitePreviewVisible = v)"
			@confirm-join="handleInviteConfirm"
		/>
	</view>
</template>

<script setup>
import { computed, ref, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { clearAuthStorage, httpRequest, setAuthStorage } from '@/utils/request'
import { clearUserCache, getUserinfo } from '@/utils/userCache'
import FamilyInvitePreviewPopup from '@/pages/familytree/components/popup/FamilyInvitePreviewPopup.vue'
import { requestGetInviteInfo } from '@/pages/familytree/adapters/familyTreeApi'

const platform = ref('web')
const isAgreed = ref(false)
const isLoading = ref(false)
const loadingMode = ref('')
const isRealLogin = ref(false)
// 扫码邀请加入家庭：原始 scene 字符串，原样传给后端由 resolve_family_invite 统一解析
// 短格式：fir={record_id}；旧完整格式：family_invite={inviter};family_id=...;family_role=...;invite_code=...
const familyInvite = ref('')
// 解析出的邀请人 uid / 家庭 id / 家庭类型 / 英文角色 / 中文角色 / 邀请记录 record_id
const familyInviteUid = ref('')
const familyId = ref('')
const familyType = ref('')
const role = ref('')
const familyRole = ref('')
const inviteRecordId = ref('')
// 锚点成员（被修改关系的成员）：代管场景下与邀请人不同，关系图预览按它高亮与合成占位层
const anchorUid = ref('')
// 真实 family_id 时由 get_invite_info 返回的 family_layer 文档（new_xxx 时为 null）
const familyLayerData = ref(null)
// 场景 5：虚拟用户替换邀请相关字段
const inviteType = ref('')        // 'register_join'（默认） / 'tmp_replace'
const tmpUserInfo = ref(null)      // 虚拟用户公开资料
const tmpUserFamilyPreview = ref([]) // 虚拟用户家庭关系预览
// 是否已确认关系图（确认后才允许执行登录）
const inviteConfirmed = ref(false)
// 暂存一键登录 provider 与 api（等待用户在关系图弹窗里点确认）
const pendingLoginConfig = ref(null)
const invitePreviewVisible = ref(false)
// 从 scene 解析出的邀请人 uid（保留兼容 inviterUid 命名）
const inviterUid = computed(() => familyInviteUid.value)
// 是否携带扫码邀请信息
// - register_join: 邀请人 uid + 家庭 id + 中文角色 三者齐备
// - tmp_replace: 只要拿到了虚拟用户资料即可（不依赖 family_id）
const hasFamilyInvite = computed(() => {
	if (inviteType.value === 'tmp_replace') {
		return !!tmpUserInfo.value
	}
	return !!(familyInviteUid.value && familyId.value && familyRole.value)
})

const canShowWechatLogin = computed(() => platform.value === 'mp-weixin')
const canShowToutiaoLogin = computed(() => platform.value === 'mp-toutiao')
const isWebPlatform = computed(() => platform.value === 'web')

const loginPhone = ref('')
const loginCode = ref('')
const loginCountdown = ref(0)
const isSendingCode = ref(false)
let loginTimer = null

// H5 微信扫码登录：ticket + 小程序码 + 轮询
const webLoginMode = ref('sms')
const qrTicketId = ref('')
const qrCodeImage = ref('')
const qrLoading = ref(false)
// 二维码绝对过期时间（毫秒时间戳），剩余秒数每次按当前时间重算，切 Tab 不会漂移
const qrExpireAt = ref(0)
const qrRemaining = ref(0)
const qrExpired = computed(() => !!qrCodeImage.value && qrRemaining.value <= 0)
let qrPollTimer = null
let qrTickTimer = null

function syncQrRemaining() {
	if (!qrExpireAt.value) {
		qrRemaining.value = 0
		return 0
	}
	qrRemaining.value = Math.max(0, Math.ceil((qrExpireAt.value - Date.now()) / 1000))
	return qrRemaining.value
}

function stopQrPolling() {
	if (qrPollTimer) {
		clearInterval(qrPollTimer)
		qrPollTimer = null
	}
	if (qrTickTimer) {
		clearInterval(qrTickTimer)
		qrTickTimer = null
	}
}

function switchWebLoginMode(mode) {
	const nextMode = mode === 'qr' ? 'qr' : 'sms'
	if (webLoginMode.value === nextMode) {
		return
	}
	webLoginMode.value = nextMode
	if (nextMode !== 'qr') {
		stopQrPolling()
		return
	}
	// 扫码登录视为已阅读并同意协议，进入后直接出码
	isAgreed.value = true
	if (!qrCodeImage.value) {
		onStartQrLogin()
		return
	}
	// 已有二维码：按绝对过期时间重算剩余秒数，未过期就恢复计时与轮询
	if (syncQrRemaining() > 0) {
		startQrPolling()
	}
}

async function onStartQrLogin() {
	if (!ensureAgreed() || qrLoading.value) {
		return
	}
	qrLoading.value = true
	// 刷新时保留旧二维码（显示为过期态），新码返回后替换，避免闪烁
	stopQrPolling()
	qrTicketId.value = ''
	qrExpireAt.value = 0
	qrRemaining.value = 0
	try {
		const response = await httpRequest('/login/h5_qr_create', { client_platform: 'h5' }, { needToken: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '二维码生成失败', icon: 'none' })
			return
		}
		const data = response.data || {}
		const expireSeconds = Math.max(Number(data.expire_seconds || 60), 1)
		qrTicketId.value = String(data.ticket_id || '').trim()
		qrCodeImage.value = String(data.qrcode_base64 || '').trim()
		qrExpireAt.value = Date.now() + expireSeconds * 1000
		qrRemaining.value = expireSeconds
		startQrPolling()
	} catch (error) {
		uni.showToast({ title: error?.message || '二维码生成失败', icon: 'none' })
	} finally {
		qrLoading.value = false
	}
}

function startQrPolling() {
	stopQrPolling()
	if (syncQrRemaining() <= 0) {
		return
	}
	qrTickTimer = setInterval(() => {
		if (syncQrRemaining() <= 0) {
			stopQrPolling()
		}
	}, 1000)
	qrPollTimer = setInterval(pollQrStatus, 2000)
}

async function pollQrStatus() {
	if (!qrTicketId.value || syncQrRemaining() <= 0) {
		return
	}
	try {
		const response = await httpRequest('/login/h5_qr_query', { ticket_id: qrTicketId.value }, { needToken: false })
		if (!response) {
			return
		}
		if (response.code === 200 && response.data?.status === 'confirmed') {
			stopQrPolling()
			await handleLoginSuccess(response.data || {})
			return
		}
		if (response.code === 200) {
			return
		}
		// 400/404：二维码被使用或已失效，停止轮询并置为过期态
		stopQrPolling()
		qrExpireAt.value = 0
		qrRemaining.value = 0
	} catch (error) {
		// 轮询失败静默重试，避免网络抖动打断扫码
	}
}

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
	stopQrPolling()
})

function syncLoginState() {
	isRealLogin.value = !!String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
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
	uni.navigateTo({ url: `/pages/profile/sub/agreement/agreement?type=${type}` })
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
	syncLoginState()
	if (authData?.auto_registered) {
		const redirectUrl = String(authData?.auto_register_redirect_url || `/pages/profile/completeProfile/completeProfile?uid=${encodeURIComponent(String(authData?.uid || '').trim())}&auto_registered=1`).trim()
		uni.showToast({ title: String(authData?.auto_register_message || '请先完善基础资料').trim(), icon: 'none' })
		setTimeout(() => {
			uni.redirectTo({ url: redirectUrl })
		}, 300)
		return
	}
	const loginUserinfo = await warmLoginUserCache(authData?.uid)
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
		const redirectUrl = String(authData?.profile_completion_redirect_url || `/pages/profile/sub/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(String(authData?.uid || '').trim())}`).trim()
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
		const response = await httpRequest(api, {
			code: loginResult.code,
			invite_code: inviteCode,
			family_invite: familyInvite.value
		}, { needToken: false })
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
	await startMiniProgramLogin('weixin', '/login/wxlogin')
}

async function onToutiaoLogin() {
	await startMiniProgramLogin('toutiao', '/login/dylogin', { force: true })
}

// 一键登录入口：携带扫码邀请时必须先弹出关系图让用户确认，确认后再执行 callMiniProgramLogin
async function startMiniProgramLogin(provider, api, loginOptions = {}) {
	if (!ensureAgreed()) {
		return
	}
	// 携带扫码邀请信息且未确认 → 弹出关系图，暂存登录配置
	if (hasFamilyInvite.value && !inviteConfirmed.value) {
		pendingLoginConfig.value = { provider, api, loginOptions }
		invitePreviewVisible.value = true
		uni.showToast({ title: '请先查看家庭关系并确认', icon: 'none' })
		return
	}
	await callMiniProgramLogin(provider, api, loginOptions)
}

// 关系图弹窗"确认加入并登录"按钮回调
async function handleInviteConfirm() {
	inviteConfirmed.value = true
	invitePreviewVisible.value = false
	const cfg = pendingLoginConfig.value
	pendingLoginConfig.value = null
	if (!cfg) {
		return
	}
	// 短延迟让弹窗关闭动画完成
	setTimeout(() => {
		callMiniProgramLogin(cfg.provider, cfg.api, cfg.loginOptions || {}).finally(() => {
			inviteConfirmed.value = false
		})
	}, 200)
}

// 手动打开关系图预览（按钮触发）
function openInvitePreview() {
	if (!hasFamilyInvite.value) {
		uni.showToast({ title: '邀请信息未加载完成', icon: 'none' })
		return
	}
	invitePreviewVisible.value = true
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
	// 解析微信小程序码的 scene 参数（扫码邀请加入家庭）
	// 短格式：fir={record_id} → 调 /family_tree/get_invite_info 反查完整信息
	// 兼容旧格式：family_invite={inviter};family_id=...;family_role=...;invite_code=...
	const scene = String(options?.scene || '').trim()
	if (scene) {
		let decodedScene = scene
		try {
			decodedScene = decodeURIComponent(scene)
		} catch (e) {
			decodedScene = scene
		}
		// 邀请注册配额：invite_{invite_code}（小程序码与 H5 二维码共用 scene）
		if (decodedScene.startsWith('invite_')) {
			const sceneInviteCode = decodedScene.slice(7).trim()
			if (sceneInviteCode) {
				uni.setStorageSync('pending_invite_code', sceneInviteCode)
			}
		}
		// 短格式 A：fir={record_id}（实际微信扫码进入）
		else if (decodedScene.startsWith('fir=')) {
			familyInvite.value = decodedScene
			const recordId = decodedScene.slice(4).trim()
			if (recordId) {
				loadInviteInfoFromBackend(recordId)
			}
		}
		// 短格式 B：直接是 record_id（以 fir_ 开头，测试入口或 URL 直传）
		else if (decodedScene.startsWith('fir_') && decodedScene.length >= 10) {
			familyInvite.value = `fir=${decodedScene}`
			loadInviteInfoFromBackend(decodedScene)
		}
		// 兼容旧完整格式
		else if (decodedScene.startsWith('family_invite=')) {
			familyInvite.value = decodedScene
			const fields = {}
			decodedScene.split(';').forEach(kv => {
				if (!kv || !kv.includes('=')) return
				const eqIdx = kv.indexOf('=')
				const k = kv.slice(0, eqIdx).trim()
				const v = kv.slice(eqIdx + 1).trim()
				if (k) fields[k] = v
			})
			familyInviteUid.value = fields.family_invite || ''
			familyId.value = fields.family_id || ''
			familyRole.value = fields.family_role || ''
			const sceneInviteCode = String(fields.invite_code || '').trim()
			if (sceneInviteCode) {
				uni.setStorageSync('pending_invite_code', sceneInviteCode)
			}
		}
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

// 调后端反查 family_invite_records 拿到完整信息（inviter_uid / family_id / family_type / role / family_role / invite_code / family_layer_data）
// 同时按 invite_type 分流：register_join 走原有字段；tmp_replace 走 tmp_user_info + tmp_user_family_preview
async function loadInviteInfoFromBackend(recordId) {
	try {
		const res = await requestGetInviteInfo({ record_id: recordId })
		if (res && (res.code === 200 || res.success)) {
			const info = res.data || {}
			familyInviteUid.value = String(info.inviter_uid || '').trim()
			anchorUid.value = String(info.anchor_uid || '').trim()
			familyId.value = String(info.family_id || '').trim()
			familyType.value = String(info.family_type || '').trim()
			role.value = String(info.role || '').trim()
			familyRole.value = String(info.family_role || '').trim()
			inviteRecordId.value = String(info.record_id || '').trim() || recordId
			familyLayerData.value = info.family_layer_data || null
			// 场景 5：虚拟用户替换邀请字段
			inviteType.value = String(info.invite_type || '').trim() || 'register_join'
			tmpUserInfo.value = info.tmp_user_info || null
			tmpUserFamilyPreview.value = Array.isArray(info.tmp_user_family_preview) ? info.tmp_user_family_preview : []
			const sceneInviteCode = String(info.invite_code || '').trim()
			if (sceneInviteCode) {
				uni.setStorageSync('pending_invite_code', sceneInviteCode)
			}
		}
	} catch (error) {
		// 静默失败，不影响登录流程
	}
}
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
}

.brand-title {
	font-size: 42rpx;
}

.web-form {
	width: 100%;
	gap: 20rpx;
}

.web-login-tabs {
	width: 100%;
	display: flex;
	align-items: flex-end;
	margin-bottom: 32rpx;
	border-bottom: 1rpx solid rgba(138, 75, 42, 0.12);
}

.web-login-tab {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	padding-top: 8rpx;
}

.web-login-tab-text {
	font-size: 30rpx;
	color: var(--vus-text-placeholder, #9b9b9b);
	transition: color 0.2s ease;
}

.web-login-tab-line {
	width: 48rpx;
	height: 4rpx;
	margin-top: 14rpx;
	border-radius: 4rpx;
	background: transparent;
	transition: background 0.2s ease;
}

.web-login-tab-active .web-login-tab-text {
	color: #8a4b2a;
	font-weight: 600;
}

.web-login-tab-active .web-login-tab-line {
	background: #8a4b2a;
}

.web-qr-card {
	width: 100%;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
	margin-bottom: 8rpx;
}

.qr-code-frame {
	position: relative;
	padding: 20rpx;
	border-radius: 24rpx;
	background: #ffffff;
	box-shadow: 0 12rpx 36rpx rgba(95, 46, 24, 0.1);
	overflow: hidden;
}

.qr-code-image {
	width: 340rpx;
	height: 340rpx;
	display: block;
}

.qr-code-title {
	font-size: 30rpx;
	font-weight: 600;
}

/* 过期后二维码模糊成马赛克，中间覆盖刷新按钮 */
.qr-code-frame-expired .qr-code-image {
	filter: blur(14rpx) grayscale(60%);
	opacity: 0.55;
}

.qr-code-mask {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.35);
}

.qr-code-refresh-btn {
	padding: 14rpx 32rpx;
	border-radius: 999rpx;
	background: #8a4b2a;
	box-shadow: 0 8rpx 20rpx rgba(95, 46, 24, 0.24);
}

.qr-code-refresh-text {
	font-size: 26rpx;
	color: #ffffff;
}

.input-wrapper {
	width: 100%;
	display: flex;
	align-items: center;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid var(--vus-border-base);
}

.qs-input {
	flex: 1;
	height: 88rpx;
	font-size: 28rpx;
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
}

.platform-panel {
	width: 100%;
	background: rgba(138, 75, 42, 0.05);
}

.platform-panel-text {
	font-size: 26rpx;
	line-height: 1.8;
}

.invite-preview-block {
	display: flex;
	flex-direction: column;
	align-items: center;
	width: 100%;
	gap: 16rpx;
	padding-top: 24rpx;
}

.invite-preview-tip {
	font-size: 24rpx;
	text-align: center;
	line-height: 1.6;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
}

.invite-preview-role {
	font-size: 28rpx;
	font-weight: 700;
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
	background: var(--vus-accent);
	border-color: var(--vus-accent);
}

.agreement-check-icon {
	font-size: 20rpx;
}

.agreement-text {
	font-size: 24rpx;
	line-height: 1.8;
}

.login-action-btn {
	width: 80%;
	align-items: center;
	justify-content: center;
}

.login-action-row {
	display: flex;
	flex-direction: column;
	align-items: center;
	width: 100%;
	gap: 16rpx;
	padding-top: 24rpx;
}

.login-action-btn--primary {
	background: rgba(138, 75, 42, 0.08);
	border-color: rgba(138, 75, 42, 0.3);
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.login-panel {
		max-width: 420px;
		margin: 0 auto;
		padding: 24px 32px;
		border-radius: 20px;
		box-sizing: border-box;
	}

	.brand-icon-wrap {
		width: 160px;
		height: 160px;
		max-width: 160px;
		max-height: 160px;
	}

	.brand-kicker {
		font-size: 12px;
		letter-spacing: 4px;
	}

	.brand-title {
		font-size: 24px;
	}

	.input-wrapper {
		height: 48px;
		border-width: 1px;
	}

	.qs-input {
		height: 48px;
		font-size: 15px;
	}

	.code-btn-text {
		font-size: 13px;
	}

	.web-login-tab-text {
		font-size: 15px;
	}

	.web-login-tab-line {
		width: 26px;
		height: 2px;
		margin-top: 8px;
	}

	.qr-code-frame {
		padding: 12px;
		border-radius: 14px;
	}

	.qr-code-image {
		width: 200px;
		height: 200px;
	}

	.qr-code-title {
		font-size: 16px;
	}

	.qr-code-refresh-btn {
		padding: 8px 18px;
	}

	.qr-code-refresh-text {
		font-size: 14px;
	}

	.agreement-text {
		font-size: 13px;
	}

	.invite-preview-tip {
		font-size: 13px;
	}

	.platform-panel-text,
	.web-action-link,
	.invite-preview-role {
		font-size: 14px;
	}

	.login-action-btn {
		width: 100%;
		max-width: 320px;
	}

	.login-action-row,
	.invite-preview-block {
		padding-top: 16px;
	}
}
/* #endif */

.qs-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.qs-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
@media (orientation: landscape) and (max-height: 540px) {
	.qs-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.qs-input { height: 44px; padding: 0 12px; }
}
</style>
