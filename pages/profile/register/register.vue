<template>
	<view class="qs-page register-page">
		<view class="register-stage">
			<view class="halo halo-left"></view>
			<view class="halo halo-right"></view>

			<view class="qs-panel register-panel">
				<view class="brand-block vus-box column">
					<view class="brand-icon-wrap">
						<image class="brand-icon" src="/static/base/史.png" mode="aspectFill"></image>
					</view>
					<text class="brand-kicker vus-color--gray">QING SHI</text>
					<text class="brand-title vus-color--brown vus-font-bold">注册账号</text>
				</view>

				<view class="register-form vus-box column">
					<view class="input-wrapper vus-radius-8 vus-px-24">
						<input
							v-model="registerPhone"
							class="qs-input vus-color--brown"
							type="number"
							placeholder="请输入手机号"
							placeholder-style="color:var(--vus-text-placeholder)"
							maxlength="11"
						/>
					</view>
					<view class="input-wrapper input-wrapper-code vus-radius-8 vus-px-24">
						<input
							v-model="registerCode"
							class="qs-input qs-input-code vus-color--brown"
							type="number"
							placeholder="请输入验证码"
							placeholder-style="color:var(--vus-text-placeholder)"
							maxlength="6"
						/>
						<view
							class="code-btn"
							:class="{ 'code-btn-disabled': registerCountdown > 0 || isSendingCode }"
							@click="onSendRegisterCode"
						>
							<text class="code-btn-text vus-color--brown">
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
						<text class="register-action-link vus-color--brown" @click="goLogin">已有账号？去登录</text>
					</view>
					<!-- 扫码邀请：查看即将加入的家庭关系 -->
						<view v-if="inviterUid" class="invite-preview-row">
							<text class="invite-preview-text vus-color--gray">
								已通过家庭邀请进入<text v-if="familyRole" class="invite-preview-role vus-color--brown">注册后你将成为：{{ familyRole }}</text>
							</text>
							<text class="invite-preview-btn vus-color--brown" @click="openInvitePreview">查看家庭关系</text>
						</view>
				</view>

				<view class="agreement-row" @click="toggleAgreement">
					<view class="agreement-check" :class="{ 'agreement-check-active': isAgreed }">
						<text v-if="isAgreed" class="agreement-check-icon vus-color--white">✓</text>
					</view>
					<text class="agreement-text vus-color--gray vus-text-center">
						注册即表示同意
						<text class="agreement-link vus-color--brown" @click.stop="openAgreement('user')">《用户协议》</text>
						和
						<text class="agreement-link vus-color--brown" @click.stop="openAgreement('privacy')">《隐私政策》</text>
					</text>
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
		@update:visible="(v) => (invitePreviewVisible = v)"
	/>
	</view>
</template>

<script setup>
import { ref, computed, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { setAuthStorage } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { httpRequest } from '@/utils/request'
import FamilyInvitePreviewPopup from '@/pages/familytree/components/popup/FamilyInvitePreviewPopup.vue'
import { requestGetInviteInfo } from '@/pages/familytree/adapters/familyTreeApi'

const registerPhone = ref('')
const registerCode = ref('')
const registerCountdown = ref(0)
const isSendingCode = ref(false)
const isLoading = ref(false)
const isAgreed = ref(false)
// 扫码邀请加入家庭：原始 scene 字符串，原样传给后端由 parse_family_invite_scene 统一解析
// 新格式：family_invite={inviter};family_id={family_id};family_role={family_role};invite_code={invite_code}
const familyInvite = ref('')
const invitePreviewVisible = ref(false)
// 解析出的邀请人 uid / 家庭 id / 家庭类型 / 英文角色 / 注册后角色（中文）
const familyInviteUid = ref('')
const familyId = ref('')
const familyType = ref('')
const role = ref('')
const familyRole = ref('')
// 真实 family_id 时由 get_invite_info 返回的 family_layer 文档（new_xxx 时为 null）
const familyLayerData = ref(null)
// 从 scene 解析出的邀请人 uid
const inviterUid = computed(() => familyInviteUid.value)
// 锚点成员（被修改关系的成员）：代管场景下与邀请人不同，关系图预览按它高亮与合成占位层
const anchorUid = ref('')
let registerTimer = null

function openInvitePreview() {
	if (!inviterUid.value) {
		uni.showToast({ title: '未识别到邀请人', icon: 'none' })
		return
	}
	invitePreviewVisible.value = true
}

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
	uni.navigateTo({ url: `/pages/profile/sub/agreement/agreement?type=${type}` })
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
		const response = await httpRequest('/login/sms_register', { phone, code, invite_code: inviteCode, family_invite: familyInvite.value }, { needToken: false, showErrorToast: false })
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
	// #ifdef H5
	// H5 端不开放直接注册：需先用微信小程序一键注册并绑定手机号，再回 H5 登录
	uni.showToast({ title: '请先用微信小程序注册并绑定手机号', icon: 'none', duration: 2000 })
	setTimeout(() => {
		uni.reLaunch({ url: '/pages/profile/login/login' })
	}, 300)
	return
	// #endif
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
		// 短格式 A：fir={record_id}（实际微信扫码进入）
		if (decodedScene.startsWith('fir=')) {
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
})

// 调后端反查 family_invite_records 拿到完整信息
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
			familyLayerData.value = info.family_layer_data || null
			const sceneInviteCode = String(info.invite_code || '').trim()
			if (sceneInviteCode) {
				uni.setStorageSync('pending_invite_code', sceneInviteCode)
			}
		}
	} catch (error) {
		// 静默失败，不影响注册流程
	}
}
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
}

.brand-title {
	font-size: 42rpx;
}

.register-form {
	width: 100%;
	gap: 20rpx;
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
}

.invite-preview-row {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 10rpx;
	padding-top: 16rpx;
}

.invite-preview-text {
	font-size: 22rpx;
	opacity: 0.8;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
}

.invite-preview-role {
	font-size: 24rpx;
	font-weight: 600;
	opacity: 1;
}

.invite-preview-btn {
	font-size: 26rpx;
	font-weight: 600;
	padding: 10rpx 32rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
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

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.register-panel {
		max-width: 420px;
		margin: 0 auto;
		padding: 24px 32px;
		border-radius: 20px;
		box-sizing: border-box;
	}

	.brand-icon-wrap {
		width: 140px;
		height: 140px;
		max-width: 140px;
		max-height: 140px;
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

	.register-action-link {
		font-size: 14px;
	}

	.invite-preview-text {
		font-size: 13px;
	}

	.agreement-text {
		font-size: 13px;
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
