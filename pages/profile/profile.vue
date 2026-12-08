<template>
	<view class="qs-page profile-page">
		<view class="hero-shell">
			<view class="hero-glow hero-glow-left"></view>
			<view class="hero-glow hero-glow-right"></view>
			<view class="qs-panel hero-panel" @click="handleUserAreaClick">
				<view class="hero-top">
					<image class="avatar" :src="displayAvatar" mode="aspectFill"></image>
					<view class="hero-copy">
					<text class="hero-kicker">PERSONAL ARCHIVE</text>
					<text class="hero-name">{{ displayUsername }}</text>
					<view class="uid-row">
						<text class="uid-text">UID {{ displayUid || '未登录' }}</text>
						<text v-if="shouldShowRegisteredProfile" class="copy-text" @click.stop="copyUid">复制</text>
					</view>
				</view>
				</view>
			</view>
		</view>

		<view v-if="isRealLogin" class="qs-panel quota-panel" @click="navigateToStorageGallery">
			<view class="quota-head">
				<view>
					<text class="quota-title">云端存储空间</text>
					<!-- <text class="quota-subtitle">集中查看上传资源与可用容量</text> -->
				</view>
				<view class="quota-badge">
					<text class="quota-kicker">已使用空间配额  </text>
					<text class="quota-percent">{{ usedQuotaPercentText }}</text>
				</view>
			</view>
			<view class="progress-track">
				<view class="progress-fill" :style="{ width: `${usedPercent}%` }"></view>
			</view>
			<view class="quota-meta-grid">
				<view class="quota-meta-card">
					<text class="quota-meta-line">已用 {{ usedQuotaText }}</text>
				</view>
				<view class="quota-meta-card">
					<text class="quota-meta-line">剩余 {{ quotaSummaryText }}</text>
				</view>
				<view class="quota-meta-card">
					<text class="quota-meta-line">总额 {{ totalQuotaText }}</text>
				</view>
			</view>
		</view>

		<view class="section-block">
			<view class="section-head">
				<text class="section-title">个人中心</text>
			</view>
			<view class="icon-menu-grid">
				<view v-for="item in profileMenuList" :key="item.key" class="icon-menu-item-wrap">
					<button v-if="item.key === 'contact' && isWechatMiniProgram" class="contact-menu-button" open-type="contact" @contact="handleWechatContact">
						<view class="icon-menu-item">
							<view class="icon-menu-badge" :style="{ background: item.bg }">
								<uni-icons :type="item.icon" :size="28" :color="item.color"></uni-icons>
							</view>
							<text class="icon-menu-title">{{ item.title }}</text>
						</view>
					</button>
					<button v-else-if="item.key === 'contact' && isToutiaoMiniProgram" class="contact-menu-button" @click="openToutiaoCustomerService">
						<view class="icon-menu-item">
							<view class="icon-menu-badge" :style="{ background: item.bg }">
								<uni-icons :type="item.icon" :size="28" :color="item.color"></uni-icons>
							</view>
							<text class="icon-menu-title">{{ item.title }}</text>
						</view>
					</button>
					<view v-else class="icon-menu-item" @click="handleProfileMenuClick(item.key)">
						<view class="icon-menu-badge" :style="{ background: item.bg }">
							<uni-icons :type="item.icon" :size="28" :color="item.color"></uni-icons>
						</view>
						<text class="icon-menu-title">{{ item.title }}</text>
					</view>
				</view>
			</view>
		</view>

		<storage-quota-upgrade-popup v-model:visible="upgradePopupVisible" @success="handleUpgradeSuccess" @invite="openInvitePopup" />

		<invite-quota-popup ref="invitePopupRef" v-model:visible="invitePopupVisible" />

		<view v-if="redeemPopupVisible" class="redeem-popup-overlay" @click="closeRedeemPopup">
			<view class="redeem-popup-panel" @click.stop>
				<view class="redeem-popup-head">
					<view>
						<text class="redeem-popup-kicker">REDEEM STORAGE</text>
						<text class="redeem-popup-title">输入兑换码</text>
					</view>
					<text class="redeem-popup-close" @click="closeRedeemPopup">×</text>
				</view>
				<input v-model="redeemCodeInput" class="redeem-popup-input" type="text" maxlength="32" placeholder="请输入兑换码" confirm-type="done" />
				<text class="redeem-popup-tip">兑换成功后，赠送配额会自动计入当前存储总额。</text>
				<button class="redeem-popup-submit" :loading="redeemSubmitting" @click="submitRedeemCode">立即兑换</button>
			</view>
		</view>

		<!-- 接收邀请：输入邀请码（fir_/oir_）进入邀请落地页，与微信扫码效果一致 -->
		<view v-if="receiveInvitePopupVisible" class="redeem-popup-overlay" @click="receiveInvitePopupVisible = false">
			<view class="redeem-popup-panel" @click.stop>
				<view class="redeem-popup-head">
					<view>
						<text class="redeem-popup-kicker">RECEIVE INVITE</text>
						<text class="redeem-popup-title">接收邀请</text>
					</view>
					<text class="redeem-popup-close" @click="receiveInvitePopupVisible = false">×</text>
				</view>
				<input v-model="receiveInviteInput" class="redeem-popup-input" type="text" placeholder="输入邀请码（fir_xxx 或 oir_xxx）" confirm-type="done" />
				<text class="redeem-popup-tip">输入家人或组织分享给你的邀请码，进入邀请页面确认关系后即可加入。</text>
				<button class="redeem-popup-submit" @click="submitReceiveInvite">接收邀请</button>
			</view>
		</view>
		<AiFloatingAssistant ref="aiFabRef" />
	</view>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { onLoad, onPullDownRefresh, onShow, onShareAppMessage } from '@dcloudio/uni-app'
import StorageQuotaUpgradePopup from '@/components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue'
import InviteQuotaPopup from '@/components/invite-quota-popup/invite-quota-popup.vue'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { getUserinfo, userCache } from '@/utils/userCache'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const myUid = ref('')
const aiFabRef = ref(null)
const invitePopupRef = ref(null)
const defaultAvatar = '/static/navigationbar/profile.png'
const experienceUid = String(APP_CONFIG.experienceUser?.uid || '').trim()
const supportContactWechat = 'qq1003240666'
const clientPlatform = ref('web')
const upgradePopupVisible = ref(false)
const invitePopupVisible = ref(false)
const redeemPopupVisible = ref(false)
const redeemCodeInput = ref('')
const redeemSubmitting = ref(false)
const receiveInvitePopupVisible = ref(false)
const receiveInviteInput = ref('')
const quotaState = reactive({
	storageLimitBytes: 0,
	usedBytes: 0,
	reservedBytes: 0,
	remainingBytes: 0,
	remainingPercent: 0
})

onShow(() => {
	aiFabRef.value?.resetToInitial()
})

function resetQuotaState() {
	quotaState.storageLimitBytes = 0
	quotaState.usedBytes = 0
	quotaState.reservedBytes = 0
	quotaState.remainingBytes = 0
	quotaState.remainingPercent = 0
}

function formatBytes(bytes) {
	const normalizedBytes = Number(bytes || 0)
	if (normalizedBytes <= 0) {
		return '0 B'
	}
	const unitList = ['B', 'KB', 'MB', 'GB', 'TB']
	let value = normalizedBytes
	let unitIndex = 0
	while (value >= 1024 && unitIndex < unitList.length - 1) {
		value /= 1024
		unitIndex += 1
	}
	const displayValue = value >= 100 || unitIndex === 0 ? value.toFixed(0) : value.toFixed(1)
	return `${displayValue} ${unitList[unitIndex]}`
}

function syncLoginUid() {
	myUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}

function detectClientPlatform() {
	// #ifdef MP-WEIXIN
	return 'mp-weixin'
	// #endif
	// #ifdef MP-TOUTIAO
	return 'mp-toutiao'
	// #endif
	// #ifdef APP-PLUS
	return 'app-plus'
	// #endif
	// #ifdef H5
	return 'h5'
	// #endif
	try {
		const systemInfo = uni.getSystemInfoSync()
		return systemInfo.uniPlatform || 'web'
	} catch (error) {
		return 'web'
	}
}

function syncQuotaFromLocalCache() {
	const cachedQuota = uni.getStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo)
	if (!cachedQuota || typeof cachedQuota !== 'object') {
		resetQuotaState()
		return
	}
	quotaState.storageLimitBytes = Math.max(Number(cachedQuota.storage_limit_bytes || 0), 0)
	quotaState.usedBytes = Math.max(Number(cachedQuota.used_bytes || 0), 0)
	quotaState.reservedBytes = Math.max(Number(cachedQuota.reserved_bytes || 0), 0)
	quotaState.remainingBytes = Math.max(Number(cachedQuota.remaining_bytes || 0), 0)
	quotaState.remainingPercent = Math.max(Number(cachedQuota.remaining_percent || 0), 0)
}

const isRealLogin = computed(() => !!myUid.value)
const isExperienceUser = computed(() => !!experienceUid && myUid.value === experienceUid)
const shouldShowRegisteredProfile = computed(() => isRealLogin.value && !isExperienceUser.value)
const isWechatMiniProgram = computed(() => clientPlatform.value === 'mp-weixin')
const isToutiaoMiniProgram = computed(() => clientPlatform.value === 'mp-toutiao')

const currentUserinfo = computed(() => {
	if (!shouldShowRegisteredProfile.value) {
		return {}
	}
	return userCache.value[myUid.value]?.data || {}
})

const displayUsername = computed(() => currentUserinfo.value.nickname || '未注册/登录')
const displayAvatar = computed(() => currentUserinfo.value.avatar_display_url || currentUserinfo.value.avatar || currentUserinfo.value.avatar_url || defaultAvatar)
	const displayUid = computed(() => shouldShowRegisteredProfile.value ? myUid.value : '')
const usedQuotaText = computed(() => formatBytes(quotaState.usedBytes))
const totalQuotaText = computed(() => formatBytes(quotaState.storageLimitBytes))
const reservedQuotaText = computed(() => formatBytes(quotaState.reservedBytes))
const quotaSummaryText = computed(() => formatBytes(quotaState.remainingBytes))
const remainingPercent = computed(() => {
	const percent = Number(quotaState.remainingPercent || 0)
	if (percent <= 0) {
		return 0
	}
	return Math.min(percent, 100)
})
const usedPercent = computed(() => {
	if (quotaState.storageLimitBytes <= 0) {
		return 0
	}
	const percent = (quotaState.usedBytes / quotaState.storageLimitBytes) * 100
	return Math.min(Math.max(Number(percent.toFixed(2)), 0), 100)
})
const usedQuotaPercentText = computed(() => `${usedPercent.value.toFixed(2)}%`)
const profileMenuList = computed(() => [
	{
		key: 'message',
		title: '消息中心',
		icon: 'chat-filled',
		color: '#667eea',
		bg: 'linear-gradient(135deg, rgba(237, 240, 255, 0.95) 0%, rgba(248, 249, 255, 1) 100%)'
	},
	{
		key: 'setting',
		title: '资料设置',
		icon: 'person-filled',
		color: '#9a4f2f',
		bg: 'linear-gradient(135deg, rgba(244, 219, 196, 0.95) 0%, rgba(255, 244, 233, 1) 100%)'
	},
	{
		key: 'storage',
		title: '存储相册',
		icon: 'image-filled',
		color: '#7f5a21',
		bg: 'linear-gradient(135deg, rgba(249, 231, 191, 0.95) 0%, rgba(255, 248, 230, 1) 100%)'
	},
	{
		key: 'recharge',
		title: '在线充值',
		icon: 'wallet-filled',
		color: '#8b4b2f',
		bg: 'linear-gradient(135deg, rgba(245, 223, 202, 0.96) 0%, rgba(255, 244, 237, 1) 100%)'
	},
	{
		key: 'invite',
		title: '邀请好友',
		icon: 'personadd',
		color: '#7f4f1d',
		bg: 'linear-gradient(135deg, rgba(248, 230, 191, 0.96) 0%, rgba(255, 248, 232, 1) 100%)'
	},
	{
		key: 'redeem',
		title: '兑换码',
		icon: 'gift-filled',
		color: '#7f4f1d',
		bg: 'linear-gradient(135deg, rgba(248, 230, 191, 0.96) 0%, rgba(255, 248, 232, 1) 100%)'
	},
	{
		key: 'guide',
		title: '使用说明',
		icon: 'help-filled',
		color: '#7b4531',
		bg: 'linear-gradient(135deg, rgba(241, 225, 217, 0.96) 0%, rgba(255, 244, 240, 1) 100%)'
	},
	{
		key: 'receiveInvite',
		title: '接收邀请',
		icon: 'paperplane-filled',
		color: '#4f6b2f',
		bg: 'linear-gradient(135deg, rgba(225, 243, 209, 0.96) 0%, rgba(255, 255, 240, 1) 100%)'
	},
	{
		key: 'contact',
		title: '联系客服',
		icon: 'weixin',
		color: '#7d5637',
		bg: 'linear-gradient(135deg, rgba(235, 231, 213, 0.96) 0%, rgba(252, 249, 238, 1) 100%)'
	},
	{
		key: 'addToDesktop',
		title: '添加到桌面',
		icon: 'home-filled',
		color: '#6b4423',
		bg: 'linear-gradient(135deg, rgba(243, 225, 200, 0.96) 0%, rgba(255, 246, 233, 1) 100%)'
	},
	{
		key: 'about',
		title: '关于我们',
		icon: 'info-filled',
		color: '#8d4f45',
		bg: 'linear-gradient(135deg, rgba(243, 225, 225, 0.96) 0%, rgba(255, 244, 244, 1) 100%)'
	}
])

async function syncUserStorageQuota() {
	if (!isRealLogin.value) {
		resetQuotaState()
		return
	}
	const response = await httpRequest('/get_user_storage_quota', {}, { showErrorToast: false })
	if (!response || response.code !== 200) {
		resetQuotaState()
		return
	}
	const quotaData = response.data || {}
	quotaState.storageLimitBytes = Math.max(Number(quotaData.storage_limit_bytes || 0), 0)
	quotaState.usedBytes = Math.max(Number(quotaData.used_bytes || 0), 0)
	quotaState.reservedBytes = Math.max(Number(quotaData.reserved_bytes || 0), 0)
	quotaState.remainingBytes = Math.max(Number(quotaData.remaining_bytes || 0), 0)
	quotaState.remainingPercent = Math.max(Number(quotaData.remaining_percent || 0), 0)
	uni.setStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo, {
		storage_limit_bytes: quotaState.storageLimitBytes,
		used_bytes: quotaState.usedBytes,
		reserved_bytes: quotaState.reservedBytes,
		remaining_bytes: quotaState.remainingBytes,
		usage_percent: Number((100 - quotaState.remainingPercent).toFixed(2)),
		remaining_percent: quotaState.remainingPercent
	})
}

async function syncCurrentUserinfo() {
	syncLoginUid()
	if (!isRealLogin.value) {
		resetQuotaState()
		return
	}
	await getUserinfo(myUid.value, true)
	await syncUserStorageQuota()
}

function copyUid() {
	if (!shouldShowRegisteredProfile.value) {
		uni.showToast({ title: 'UID 不存在', icon: 'none' })
		return
	}
	uni.setClipboardData({
		data: displayUid.value,
		success: () => uni.showToast({ title: '复制成功', icon: 'success' }),
		fail: () => uni.showToast({ title: '复制失败', icon: 'none' })
	})
}

function handleUserAreaClick() {
	if (!shouldShowRegisteredProfile.value) {
		goToLogin()
		return
	}
	navigateToSetting()
}

function navigateToSetting() {
	if (!isRealLogin.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	uni.navigateTo({ url: '/pages/profile/sub/viewUserinfo/viewUserinfo' })
}

function navigateToStorageGallery() {
	if (!isRealLogin.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	uni.navigateTo({ url: '/pages/profile/sub/storageGallery/storageGallery' })
}

function navigateToRecharge() {
	if (!isRealLogin.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	upgradePopupVisible.value = true
}

function openRedeemPopup() {
	if (!isRealLogin.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	redeemCodeInput.value = ''
	redeemPopupVisible.value = true
}

function openInvitePopup() {
	if (!isRealLogin.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	invitePopupVisible.value = true
}

function closeRedeemPopup() {
	if (redeemSubmitting.value) {
		return
	}
	redeemPopupVisible.value = false
}

function handleUpgradeSuccess() {
	syncQuotaFromLocalCache()
}

async function submitRedeemCode() {
	if (redeemSubmitting.value) {
		return
	}
	const redeemCode = String(redeemCodeInput.value || '').trim().toUpperCase()
	if (!redeemCode) {
		uni.showToast({ title: '请输入兑换码', icon: 'none' })
		return
	}
	redeemSubmitting.value = true
	try {
		const response = await httpRequest('/redeem_storage_quota_code', {
			redeem_code: redeemCode
		}, {
			showErrorToast: false
		})
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '兑换失败', icon: 'none' })
			return
		}
		const quotaData = response.data?.quota_info || {}
		if (quotaData && typeof quotaData === 'object') {
			quotaState.storageLimitBytes = Math.max(Number(quotaData.storage_limit_bytes || 0), 0)
			quotaState.usedBytes = Math.max(Number(quotaData.used_bytes || 0), 0)
			quotaState.reservedBytes = Math.max(Number(quotaData.reserved_bytes || 0), 0)
			quotaState.remainingBytes = Math.max(Number(quotaData.remaining_bytes || 0), 0)
			quotaState.remainingPercent = Math.max(Number(quotaData.remaining_percent || 0), 0)
			uni.setStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo, {
				storage_limit_bytes: quotaState.storageLimitBytes,
				used_bytes: quotaState.usedBytes,
				reserved_bytes: quotaState.reservedBytes,
				remaining_bytes: quotaState.remainingBytes,
				usage_percent: Number((100 - quotaState.remainingPercent).toFixed(2)),
				remaining_percent: quotaState.remainingPercent,
				total_paid_quota_bytes: Number(quotaData.total_paid_quota_bytes || 0),
				total_gift_quota_bytes: Number(quotaData.total_gift_quota_bytes || 0)
			})
		}
		redeemPopupVisible.value = false
		redeemCodeInput.value = ''
		uni.showToast({ title: response.message || '兑换成功', icon: 'success' })
	} finally {
		redeemSubmitting.value = false
	}
}

const GUIDE_PAGE_URL = 'https://www.iyouwc.cn/guide.html'
const ABOUT_PAGE_URL = 'https://www.iyouwc.cn/index.html'

function openExternalPage(pageUrl, pageTitle) {
	// #ifdef H5
	const openedWindow = window.open(pageUrl, '_blank')
	if (!openedWindow) {
		window.location.href = pageUrl
	}
	return
	// #endif
	// #ifndef H5
	uni.navigateTo({ url: `/pages/discover/mySpace/webview?url=${encodeURIComponent(pageUrl)}&title=${encodeURIComponent(pageTitle)}` })
	// #endif
}

function openGuidePage() {
	openExternalPage(GUIDE_PAGE_URL, '使用说明')
}

function contactCustomerService() {
	if (isToutiaoMiniProgram.value) {
		openToutiaoCustomerService()
		return
	}
	uni.showToast({ title: '请在微信或抖音小程序上使用此功能', icon: 'none' })
}

function openToutiaoCustomerService() {
	tt.openCustomerServiceConversation({
		sessionFrom: 'profile',
		success: () => {},
		fail: (err) => {
			uni.showToast({ title: err?.errMsg || '打开客服失败', icon: 'none' })
		}
	})
}

function handleWechatContact() {
	// 原生客服会话由 open-type="contact" 直接拉起，这里仅保留回调占位。
}

function showAddToDesktopGuide() {
	// #ifdef MP-WEIXIN
	uni.showModal({
		title: '添加到桌面',
		content: '点击右上角「···」菜单，选择「添加到桌面」，即可将青史放到手机桌面，随时快速访问。',
		showCancel: false,
		confirmText: '我知道了'
	})
	// #endif
	// #ifndef MP-WEIXIN
	uni.showToast({ title: '请在微信小程序中使用此功能', icon: 'none' })
	// #endif
}

function navigateToAboutUs() {
	openExternalPage(ABOUT_PAGE_URL, '关于我们')
}

function handleProfileMenuClick(menuKey) {
	if (menuKey === 'message') {
		uni.navigateTo({ url: '/pages/message/message' })
		return
	}
	if (menuKey === 'setting') {
		navigateToSetting()
		return
	}
	if (menuKey === 'storage') {
		navigateToStorageGallery()
		return
	}
	if (menuKey === 'recharge') {
		navigateToRecharge()
		return
	}
	if (menuKey === 'redeem') {
		openRedeemPopup()
		return
	}
	if (menuKey === 'invite') {
		openInvitePopup()
		return
	}
	if (menuKey === 'guide') {
		openGuidePage()
		return
	}
	if (menuKey === 'receiveInvite') {
		receiveInviteInput.value = ''
		receiveInvitePopupVisible.value = true
		return
	}
	if (menuKey === 'contact') {
		contactCustomerService()
		return
	}
	if (menuKey === 'addToDesktop') {
		showAddToDesktopGuide()
		return
	}
	if (menuKey === 'about') {
		navigateToAboutUs()
	}
}

// 接收邀请：支持直接粘贴邀请码（fir_xxx / oir_xxx）或完整 scene（fir=xxx / oir=xxx）
function submitReceiveInvite() {
	const raw = String(receiveInviteInput.value || '').trim()
	if (!raw) {
		uni.showToast({ title: '请输入邀请码', icon: 'none' })
		return
	}
	let recordId = raw
	if (raw.startsWith('fir=') || raw.startsWith('oir=')) {
		recordId = raw.slice(4).trim()
	}
	if (!recordId.startsWith('fir_') && !recordId.startsWith('oir_')) {
		uni.showToast({ title: '邀请码格式不正确', icon: 'none' })
		return
	}
	receiveInvitePopupVisible.value = false
	uni.navigateTo({ url: `/pages/profile/inviteAccept/inviteAccept?record_id=${recordId}` })
}

function goToLogin() {
	uni.navigateTo({ url: '/pages/profile/login/login' })
}

onLoad(async () => {
	clientPlatform.value = detectClientPlatform()
	await syncCurrentUserinfo()
})

onShow(() => {
	syncLoginUid()
	if (!isRealLogin.value) {
		resetQuotaState()
		return
	}
	syncQuotaFromLocalCache()
})

onPullDownRefresh(async () => {
	try {
		syncLoginUid()
		if (!isRealLogin.value) {
			resetQuotaState()
			return
		}
		await syncUserStorageQuota()
		uni.showToast({ title: '刷新成功', icon: 'success' })
	} finally {
		uni.stopPullDownRefresh()
	}
})

onShareAppMessage(() => {
	const popup = invitePopupRef.value
	if (popup && popup.shareInfo) {
		return popup.shareInfo
	}
	return {
		title: '青史 - 记录你的精彩人生',
		path: '/pages/profile/login/login'
	}
})
</script>

<style scoped>
.profile-page {
	padding-bottom: 36rpx;
	background:
		radial-gradient(circle at top left, rgba(240, 212, 185, 0.35) 0, rgba(240, 212, 185, 0) 34%),
		linear-gradient(180deg, var(--vus-bg-card) 0%, var(--vus-bg-hover) 100%);
}

.hero-shell {
	position: relative;
	margin-bottom: 26rpx;
}

.hero-glow {
	position: absolute;
	z-index: 0;
	width: 220rpx;
	height: 220rpx;
	border-radius: 50%;
	filter: blur(28rpx);
	opacity: 0.35;
}

.hero-glow-left {
	top: 20rpx;
	left: 10rpx;
	background: rgba(205, 143, 74, 0.35);
}

.hero-glow-right {
	right: 20rpx;
	top: 70rpx;
	background: rgba(138, 75, 42, 0.22);
}

.hero-panel,
.quota-panel {
	position: relative;
	z-index: 1;
	padding: 30rpx;
	margin-bottom: 22rpx;
}

.hero-panel {
	background: linear-gradient(135deg, rgba(255, 248, 235, 0.96) 0%, rgba(255, 252, 247, 0.92) 100%);
	border-radius: 34rpx;
	box-shadow: 0 18rpx 42rpx rgba(103, 65, 35, 0.08);
}

.hero-top {
	display: flex;
	align-items: center;
	gap: 24rpx;
}

.avatar {
	width: 148rpx;
	height: 148rpx;
	border-radius: 50%;
	border: 8rpx solid rgba(138, 75, 42, 0.1);
	box-shadow: 0 18rpx 36rpx rgba(95, 46, 24, 0.12);
}

.hero-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.hero-kicker {
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: var(--vus-text-muted);
}

.hero-name {
	font-size: 42rpx;
	font-weight: 700;
	line-height: 1.2;
	color: var(--vus-text-title);
}

.uid-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
}

.uid-text,
.hero-desc,
.copy-text,
.section-subtitle,
.quota-kicker,
.quota-meta-label,
.action-card-desc,
.action-card-link {
	color: var(--vus-text-secondary);
}

.uid-text,
.copy-text,
.section-subtitle,
.quota-kicker,
.quota-meta-label,
.action-card-desc,
.action-card-link {
	font-size: 24rpx;
}

.copy-text {
	color: var(--vus-accent);
}

.hero-desc {
	font-size: 25rpx;
	line-height: 1.5;
}

.quota-panel {
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.95) 0%, rgba(247, 238, 226, 0.96) 100%);
}

.quota-head {
	display: flex;
	justify-content: space-between;
	align-items: center;
	gap: 18rpx;
	margin-bottom: 16rpx;
}

.quota-title {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.quota-subtitle {
	display: block;
	margin-top: 8rpx;
	font-size: 22rpx;
	color: var(--vus-text-muted);
}

.quota-badge {
	padding: 14rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
}

.quota-percent {
	font-size: 36rpx;
	font-weight: 700;
	color: var(--vus-accent);
}

.progress-track {
	height: 14rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	overflow: hidden;
	margin-bottom: 14rpx;
}

.progress-fill {
	height: 100%;
	border-radius: 999rpx;
	background: var(--vus-gradient-gold);
}

.quota-meta-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 10rpx 14rpx;
}

.quota-meta-card {
	padding: 14rpx 18rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.48);
}


.quota-meta-line {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-text-body);
}

.section-block {
	margin-top: 10rpx;
	padding: 24rpx 20rpx 18rpx;
	border-radius: 30rpx;
	background: rgba(255, 253, 249, 0.72);
	border: 1rpx solid rgba(161, 122, 83, 0.12);
	box-shadow: 0 14rpx 34rpx rgba(103, 65, 35, 0.05);
	backdrop-filter: blur(10rpx);
}

.section-head {
	display: flex;
	justify-content: flex-start;
	align-items: center;
	margin: 0 4rpx 24rpx;
}

.section-title {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.icon-menu-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 22rpx 10rpx;
}

.icon-menu-item-wrap {
	min-width: 0;
}

.icon-menu-item {
	min-height: 150rpx;
	padding: 8rpx 4rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	text-align: center;
}

.contact-menu-button {
	padding: 0;
	margin: 0;
	background: transparent;
	border: none;
	border-radius: 0;
	line-height: normal;
	text-align: inherit;
}

.contact-menu-button::after {
	border: none;
}

.icon-menu-badge {
	width: 92rpx;
	height: 92rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-bottom: 14rpx;
	box-shadow: 0 10rpx 24rpx rgba(118, 83, 50, 0.08);
}

.icon-menu-title {
	font-size: 24rpx;
	font-weight: 600;
	line-height: 1.35;
	color: var(--vus-text-body);
}

.redeem-popup-overlay {
	position: fixed;
	inset: 0;
	z-index: 50;
	padding: 32rpx;
	background: rgba(38, 28, 20, 0.45);
	display: flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
}

.redeem-popup-panel {
	width: 100%;
	max-width: 640rpx;
	padding: 30rpx;
	border-radius: 30rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.98) 0%, rgba(247, 238, 226, 0.98) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.14);
	box-sizing: border-box;
}

.redeem-popup-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 24rpx;
}

.redeem-popup-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 5rpx;
	color: var(--vus-text-muted);
	margin-bottom: 10rpx;
}

.redeem-popup-title {
	display: block;
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.redeem-popup-close {
	width: 52rpx;
	height: 52rpx;
	line-height: 52rpx;
	text-align: center;
	font-size: 42rpx;
	color: var(--vus-primary);
}

.redeem-popup-input {
	display: block;
	width: calc(100% - 56rpx);
	height: 96rpx;
	padding: 0 24rpx;
	margin-bottom: 18rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.82);
	border: 2rpx solid var(--vus-border-base);
	font-size: 28rpx;
	color: var(--vus-text-body);
}

.redeem-popup-tip {
	display: block;
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--vus-text-muted);
	margin-bottom: 24rpx;
}

.redeem-popup-submit {
	width: 100%;
	height: 92rpx;
	line-height: 92rpx;
	border: none;
	border-radius: 999rpx;
	background: var(--vus-gradient-primary);
	font-size: 28rpx;
	font-weight: 600;
	color: var(--vus-text-inverse);
	box-shadow: var(--vus-shadow-btn);
}


</style>
