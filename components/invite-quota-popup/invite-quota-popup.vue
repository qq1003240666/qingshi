<template>
	<view v-if="visible" class="invite-popup-mask" @click="closePopup">
		<view class="invite-popup-panel" @click.stop>
			<view class="invite-popup-head">
				<view>
					<text class="invite-popup-kicker">INVITE FRIENDS</text>
					<text class="invite-popup-title">邀请好友</text>
				</view>
				<text class="invite-popup-close" @click="closePopup">&#xD7;</text>
			</view>

			<view v-if="loading" class="invite-popup-state">
				<text class="invite-popup-state-text">加载中...</text>
			</view>

			<view v-else class="invite-popup-body">
				<!-- 二维码区域 -->
				<view class="invite-qrcode-section">
					<image
						v-if="qrCodeBase64"
						class="invite-qrcode-image"
						:src="qrCodeBase64"
						mode="widthFix"
					/>
					<view v-else class="invite-qrcode-placeholder">
						<text class="invite-qrcode-placeholder-text">二维码生成中...</text>
					</view>
				</view>

				<!-- 邀请码 -->
				<view class="invite-code-row">
					<text class="invite-code-label">邀请码</text>
					<text class="invite-code-value">{{ inviteCode }}</text>
					<text class="invite-code-copy" @click="copyInviteCode">复制</text>
				</view>

				<!-- 统计数据 -->
				<view class="invite-stats">
					<view class="invite-stat-item">
						<text class="invite-stat-value">{{ formatSize(totalQuotaGranted) }}</text>
						<text class="invite-stat-label">已获配额</text>
					</view>
					<view class="invite-stat-divider" />
					<view class="invite-stat-item">
						<text class="invite-stat-value">{{ inviteCount }}</text>
						<text class="invite-stat-label">已邀请人数</text>
					</view>
				</view>

				<!-- 分享按钮 -->
				<button class="invite-share-button" open-type="share">分享给好友</button>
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
.invite-popup-mask {
	position: fixed;
	inset: 0;
	z-index: 60;
	padding: 32rpx;
	background: rgba(38, 28, 20, 0.45);
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-popup-panel {
	width: 100%;
	max-width: 680rpx;
	padding: 30rpx;
	border-radius: 32rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.98) 0%, rgba(247, 238, 226, 0.98) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.16);
}

.invite-popup-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 24rpx;
}

.invite-popup-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 5rpx;
	color: #a07f57;
	margin-bottom: 10rpx;
}

.invite-popup-title {
	display: block;
	font-size: 34rpx;
	font-weight: 700;
	color: #402417;
}

.invite-popup-close {
	width: 52rpx;
	height: 52rpx;
	line-height: 52rpx;
	text-align: center;
	font-size: 42rpx;
	color: #8a6d3b;
}

.invite-popup-state {
	padding: 44rpx 20rpx;
	text-align: center;
}

.invite-popup-state-text {
	font-size: 24rpx;
	line-height: 1.6;
	color: #7d6a58;
}

.invite-popup-body {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 24rpx;
}

.invite-qrcode-section {
	width: 280rpx;
	height: 280rpx;
	border-radius: 24rpx;
	overflow: hidden;
	background: #fff;
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-qrcode-image {
	width: 100%;
	height: 100%;
}

.invite-qrcode-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-qrcode-placeholder-text {
	font-size: 22rpx;
	color: #a07f57;
}

.invite-code-row {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 16rpx 28rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.58);
	border: 2rpx solid rgba(138, 75, 42, 0.1);
}

.invite-code-label {
	font-size: 24rpx;
	color: #7d6a58;
}

.invite-code-value {
	font-size: 32rpx;
	font-weight: 700;
	color: #402417;
	letter-spacing: 6rpx;
}

.invite-code-copy {
	font-size: 24rpx;
	color: #8a4b2a;
	padding: 4rpx 16rpx;
	border-radius: 999rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.25);
}

.invite-stats {
	display: flex;
	align-items: center;
	gap: 40rpx;
	padding: 20rpx 40rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
}

.invite-stat-item {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
}

.invite-stat-value {
	font-size: 36rpx;
	font-weight: 700;
	color: #402417;
}

.invite-stat-label {
	font-size: 22rpx;
	color: #8a6d3b;
}

.invite-stat-divider {
	width: 2rpx;
	height: 48rpx;
	background: rgba(138, 75, 42, 0.12);
}

.invite-share-button {
	width: 100%;
	height: 88rpx;
	line-height: 88rpx;
	border: none;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	font-size: 28rpx;
	font-weight: 600;
	color: #fff9f0;
	box-shadow: 0 14rpx 28rpx rgba(111, 86, 71, 0.16);
}

.invite-footer-tip {
	display: flex;
	align-items: flex-start;
	gap: 10rpx;
	margin-top: 24rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
}

.invite-footer-icon {
	flex-shrink: 0;
	font-size: 28rpx;
	color: #a07f57;
	line-height: 1.6;
}

.invite-footer-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: #8a6d3b;
}
</style>