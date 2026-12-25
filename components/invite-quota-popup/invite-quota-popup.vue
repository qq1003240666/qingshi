<template>
	<view v-if="visible" class="invite-popup-mask" @click="closePopup">
		<view class="invite-popup-panel" @click.stop>
			<view class="invite-popup-glow"></view>
			<view class="invite-popup-head">
				<view class="invite-popup-head-text">
					<text class="invite-popup-kicker">INVITE FRIENDS</text>
					<text class="invite-popup-title">邀请好友</text>
				</view>
				<text class="invite-popup-close" @click="closePopup">&#xD7;</text>
			</view>

			<view v-if="loading" class="invite-popup-state">
				<text class="invite-popup-state-text">加载中...</text>
			</view>

			<view v-else class="invite-popup-body">
				<!-- 二维码卡片 -->
				<view class="invite-qrcode-card">
					<view class="invite-qrcode-list">
						<view class="invite-qrcode-item">
							<text class="invite-qrcode-title">微信小程序码</text>
							<view class="invite-qrcode-section">
								<image
									v-if="qrCodeBase64"
									class="invite-qrcode-image"
									:src="qrCodeBase64"
									mode="aspectFit"
								/>
								<view v-else class="invite-qrcode-placeholder">
									<text class="invite-qrcode-placeholder-text">小程序码暂不可用</text>
								</view>
							</view>
							<text class="invite-qrcode-hint">微信扫码注册加入青史</text>
						</view>
						<view class="invite-qrcode-item">
							<text class="invite-qrcode-title">H5 网页二维码</text>
							<view class="invite-qrcode-section">
								<image
									v-if="h5QrCodeBase64"
									class="invite-qrcode-image"
									:src="h5QrCodeBase64"
									mode="aspectFit"
								/>
								<view v-else class="invite-qrcode-placeholder">
									<text class="invite-qrcode-placeholder-text">H5 二维码暂不可用</text>
								</view>
							</view>
							<text class="invite-qrcode-hint">扫码打开 H5 注册邀请页</text>
						</view>
					</view>
				</view>

				<!-- 邀请码 -->
				<view class="invite-code-row">
					<text class="invite-code-label">我的邀请码</text>
					<text class="invite-code-value">{{ inviteCode }}</text>
					<view class="invite-code-copy" @click="copyInviteCode">
						<text class="invite-code-copy-text">复制</text>
					</view>
				</view>

				<!-- 统计数据 -->
				<view class="invite-stats">
					<view class="invite-stat-card">
						<text class="invite-stat-value">{{ formatSize(totalQuotaGranted) }}</text>
						<text class="invite-stat-label">已获配额</text>
					</view>
					<view class="invite-stat-card">
						<text class="invite-stat-value">{{ inviteCount }}</text>
						<text class="invite-stat-label">已邀请人数</text>
					</view>
				</view>

				<!-- 分享按钮 -->
				<button class="invite-share-button" open-type="share">
					<text class="invite-share-icon">&#10148;</text>
					<text>分享给好友</text>
				</button>
			</view>

			<view class="invite-footer-tip">
				<text class="invite-footer-icon">&#183;</text>
				<text class="invite-footer-text">好友通过你的邀请码注册后，你将获得 20MB 存储空间</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { httpRequest } from '@/utils/request'

const props = defineProps({
	visible: {
		type: Boolean,
		default: false
	}
})
const emit = defineEmits(['update:visible', 'success'])

const loading = ref(false)
const inviteCode = ref('')
const inviteCount = ref(0)
const totalQuotaGranted = ref(0)
const qrCodeBase64 = ref('')
const h5QrCodeBase64 = ref('')
const h5ShareUrl = ref('')

const visible = computed(() => props.visible)

const shareInfo = computed(() => {
	if (!inviteCode.value) return null
	return {
		title: '邀请你加入青史',
		path: `/pages/profile/login/login?invite_code=${inviteCode.value}`,
		imageUrl: ''
	}
})

defineExpose({ shareInfo })

function closePopup() {
	emit('update:visible', false)
}

function formatSize(bytes) {
	if (!bytes || bytes <= 0) return '0MB'
	const mb = bytes / (1024 * 1024)
	if (mb >= 1024) return (mb / 1024).toFixed(1) + 'GB'
	return Math.round(mb) + 'MB'
}

function copyInviteCode() {
	uni.setClipboardData({
		data: inviteCode.value,
		success: () => {
			uni.showToast({ title: '已复制', icon: 'success' })
		}
	})
}

async function loadInviteInfo() {
	if (loading.value) return
	loading.value = true
	try {
		const response = await httpRequest('/get_my_invite_code', {}, { showErrorToast: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '获取邀请码失败', icon: 'none' })
			return
		}
		const data = response.data || {}
		inviteCode.value = data.invite_code || ''
		inviteCount.value = Number(data.invite_count || 0)
		totalQuotaGranted.value = Number(data.total_quota_granted || 0)
		qrCodeBase64.value = data.qr_code_base64 || ''
		h5QrCodeBase64.value = data.h5_qrcode_base64 || ''
		h5ShareUrl.value = data.h5_share_url || ''
	} finally {
		loading.value = false
	}
}

watch(() => props.visible, nextVisible => {
	if (nextVisible) {
		loadInviteInfo()
	}
})
</script>

<style scoped>
/* ===== 遮罩 ===== */
.invite-popup-mask {
	position: fixed;
	inset: 0;
	z-index: 60;
	padding: 32rpx;
	background: rgba(38, 28, 20, 0.5);
	display: flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
}

/* ===== 面板 ===== */
.invite-popup-panel {
	position: relative;
	width: 100%;
	max-width: 680rpx;
	padding: 36rpx 32rpx 30rpx;
	border-radius: 36rpx;
	background: linear-gradient(160deg, rgba(255, 252, 246, 0.98) 0%, rgba(248, 239, 226, 0.98) 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	box-shadow: 0 24rpx 64rpx rgba(95, 46, 24, 0.18);
	box-sizing: border-box;
	overflow: hidden;
}

.invite-popup-glow {
	position: absolute;
	top: -80rpx;
	left: 50%;
	transform: translateX(-50%);
	width: 360rpx;
	height: 180rpx;
	background: radial-gradient(ellipse at center, rgba(215, 154, 66, 0.28) 0%, rgba(215, 154, 66, 0) 70%);
	filter: blur(16rpx);
	pointer-events: none;
}

/* ===== 头部 ===== */
.invite-popup-head {
	position: relative;
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 28rpx;
}

.invite-popup-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: var(--vus-text-muted);
	margin-bottom: 8rpx;
}

.invite-popup-title {
	display: block;
	font-size: 38rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	letter-spacing: 2rpx;
}

.invite-popup-close {
	width: 56rpx;
	height: 56rpx;
	line-height: 56rpx;
	text-align: center;
	font-size: 44rpx;
	color: var(--vus-primary);
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.06);
	flex-shrink: 0;
}

/* ===== 加载态 ===== */
.invite-popup-state {
	padding: 60rpx 20rpx;
	text-align: center;
}

.invite-popup-state-text {
	font-size: 26rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

/* ===== 主体 ===== */
.invite-popup-body {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: stretch;
	gap: 26rpx;
}

/* ===== 二维码卡片 ===== */
.invite-qrcode-card {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
	padding: 30rpx 20rpx 24rpx;
	border-radius: 28rpx;
	background: linear-gradient(145deg, rgba(255, 255, 255, 0.9) 0%, rgba(253, 247, 237, 0.9) 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-shadow: 0 12rpx 32rpx rgba(103, 65, 35, 0.06);
}

.invite-qrcode-list {
	width: 100%;
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 20rpx;
}

.invite-qrcode-item {
	min-width: 0;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
}

.invite-qrcode-title {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}

.invite-qrcode-section {
	width: 240rpx;
	height: 240rpx;
	border-radius: 20rpx;
	overflow: hidden;
	background: #fff;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 10rpx;
	box-sizing: border-box;
}

.invite-qrcode-image {
	width: 100%;
	height: 100%;
	border-radius: 12rpx;
}

.invite-qrcode-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-qrcode-placeholder-text {
	font-size: 22rpx;
	color: var(--vus-text-muted);
}

.invite-qrcode-hint {
	font-size: 22rpx;
	line-height: 1.5;
	text-align: center;
	color: var(--vus-text-secondary);
	letter-spacing: 1rpx;
}

/* ===== 邀请码行 ===== */
.invite-code-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 18rpx 24rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.7);
	border: 2rpx solid var(--vus-border-base);
}

.invite-code-label {
	font-size: 24rpx;
	color: var(--vus-text-secondary);
	flex-shrink: 0;
}

.invite-code-value {
	flex: 1;
	text-align: center;
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	letter-spacing: 8rpx;
}

.invite-code-copy {
	flex-shrink: 0;
	padding: 8rpx 22rpx;
	border-radius: 999rpx;
	background: var(--vus-gradient-primary);
	box-shadow: 0 6rpx 16rpx rgba(111, 86, 71, 0.22);
}

.invite-code-copy-text {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-text-inverse);
}

/* ===== 统计卡片 ===== */
.invite-stats {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 18rpx;
}

.invite-stat-card {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	padding: 24rpx 12rpx;
	border-radius: 22rpx;
	background: linear-gradient(145deg, rgba(138, 109, 59, 0.06) 0%, rgba(138, 75, 42, 0.04) 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.invite-stat-value {
	font-size: 38rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	line-height: 1.2;
}

.invite-stat-label {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
}

/* ===== 分享按钮 ===== */
.invite-share-button {
	width: 100%;
	height: 92rpx;
	line-height: 92rpx;
	border: none;
	border-radius: 999rpx;
	background: var(--vus-gradient-primary);
	font-size: 28rpx;
	font-weight: 600;
	color: var(--vus-text-inverse);
	box-shadow: 0 14rpx 32rpx rgba(111, 86, 71, 0.24);
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
}

.invite-share-button::after {
	border: none;
}

.invite-share-icon {
	font-size: 26rpx;
}

/* ===== 底部提示 ===== */
.invite-footer-tip {
	display: flex;
	align-items: flex-start;
	gap: 10rpx;
	margin-top: 26rpx;
	padding: 18rpx 22rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.05);
}

.invite-footer-icon {
	flex-shrink: 0;
	font-size: 28rpx;
	color: var(--vus-accent);
	line-height: 1.6;
}

.invite-footer-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.invite-popup-panel { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.invite-popup-panel { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
