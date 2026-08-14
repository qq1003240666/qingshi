<template>
	<view class="qs-page recharge-page">
		<scroll-view scroll-y class="recharge-scroll">
			<!-- 当前配额 -->
			<view class="qs-panel quota-card">
				<text class="quota-card-title">当前配额</text>
				<view class="quota-card-grid">
					<view class="quota-card-item">
						<text class="quota-card-num">{{ quota.spaceUsed }}/{{ quota.spaceTotal }}</text>
						<text class="quota-card-label">空间配额</text>
					</view>
					<view class="quota-card-item">
						<text class="quota-card-num">{{ quota.auditRemaining }}</text>
						<text class="quota-card-label">本月审核剩余</text>
					</view>
				</view>
				<view class="quota-card-detail">
					<text class="quota-detail-line">本月免费审核：剩 {{ quota.auditFreeRemaining }} / {{ quota.auditFreeTotal }} 次</text>
					<text class="quota-detail-line">充值审核：剩 {{ quota.auditPaidRemaining }} 次（永久有效）</text>
				</view>
			</view>

			<!-- 收费说明 -->
			<view class="qs-panel reason-card">
				<text class="reason-title">为什么需要收费？</text>
				<view class="reason-item">
					<view class="reason-icon">1</view>
					<view class="reason-content">
						<text class="reason-name">个人主页有流量费用</text>
						<text class="reason-desc">每个个人主页发布后会持续对外提供访问，产生 OSS 存储费用和 CDN 流量费用，需要按空间数量分摊成本。</text>
					</view>
				</view>
				<view class="reason-item">
					<view class="reason-icon">2</view>
					<view class="reason-content">
						<text class="reason-name">个人主页需要审核</text>
						<text class="reason-desc">每次提交审核都会经过静态安全扫描和内容审核，确保不含恶意代码与违规内容。每月赠送 2 次免费审核额度，超出部分 ¥1/次，充值的审核额度永久有效。</text>
					</view>
				</view>
			</view>

			<!-- 充值类型选择 -->
			<view class="qs-panel package-card">
				<text class="package-title">选择充值类型</text>
				<view class="type-list">
					<view class="type-item" :class="{ active: rechargeType === 'space' }" @click="selectType('space')">
						<view class="type-info">
							<text class="type-name">空间配额</text>
							<text class="type-desc">用于创建个人主页</text>
						</view>
						<view class="type-price-box">
							<text class="type-price">¥10</text>
							<text class="type-unit">/个</text>
						</view>
					</view>
					<view class="type-item" :class="{ active: rechargeType === 'audit' }" @click="selectType('audit')">
						<view class="type-info">
							<text class="type-name">审核配额</text>
							<text class="type-desc">每月免费 2 次，超出后充值</text>
						</view>
						<view class="type-price-box">
							<text class="type-price">¥1</text>
							<text class="type-unit">/次</text>
						</view>
					</view>
				</view>

				<!-- 数量选择 -->
				<text class="count-title">充值数量</text>
				<view class="count-list">
					<view v-for="n in countOptions" :key="n" class="count-item"
						:class="{ active: rechargeCount === n }" @click="selectCount(n)">
						<text class="count-num">{{ n }}</text>
					</view>
				</view>
				<text class="package-tip">如需更多数量，可多次充值累计配额。</text>
			</view>

			<!-- 须知 -->
			<view class="qs-panel notice-card">
				<text class="notice-title">充值须知</text>
				<text class="notice-line">1. 充值成功后配额立即到账，可在「我的空间」创建主页或提交审核。</text>
				<text class="notice-line">2. 配额仅可用于个人主页功能，不支持退款、不支持转赠。</text>
				<text class="notice-line">3. 创建的主页若因违规被删除，已消耗的空间配额不予返还。</text>
				<text class="notice-line">4. 每月 2 次免费审核额度，月初自动重置；充值审核额度永久有效，不重置。</text>
				<text class="notice-line">5. 审核配额在审核结果产生（通过或拒绝）时消耗，技术异常不消耗；优先扣免费额度。</text>
				<text class="notice-line">6. 如遇支付问题，请在「个人中心」联系客服。</text>
			</view>
		</scroll-view>

		<!-- 底部支付按钮 -->
		<view class="recharge-footer">
			<view class="footer-top-row">
				<view class="footer-price">
					<text class="footer-price-label">需支付</text>
					<text class="footer-price-value">¥{{ totalPrice }}</text>
				</view>
				<view class="footer-btn" :class="{ disabled: paying }" @click="handleRecharge">
					{{ paying ? '支付中...' : '立即充值' }}
				</view>
			</view>
			<view class="footer-bottom-row">
				<view class="repair-btn" :class="{ disabled: refreshing }" @click="handleManualRepair">
					<text class="repair-btn-text">{{ refreshing ? '正在校验订单...' : '充值成功但配额未增加？点此手动校验' }}</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'

function getClientPlatform() {
	// #ifdef MP-WEIXIN
	return 'mp-weixin'
	// #endif
	// #ifdef MP-TOUTIAO
	return 'mp-toutiao'
	// #endif
	return 'mp-weixin'
}

const quota = ref({
	spaceUsed: 0, spaceTotal: 0,
	auditRemaining: 0, auditFreeRemaining: 0, auditFreeTotal: 0, auditPaidRemaining: 0
})
const rechargeType = ref('space')
const rechargeCount = ref(1)
const countOptions = [1, 2, 3, 5]
const paying = ref(false)
const refreshing = ref(false)
let lastManualRepairAt = 0

const unitPrice = computed(() => rechargeType.value === 'space' ? 10 : 1)
const totalPrice = computed(() => unitPrice.value * rechargeCount.value)

onMounted(() => {
	// 首次加载交给 onShow 统一处理，避免重复请求
})

onShow(async () => {
	// 每次显示刷新配额（不自动调 repair，repair 只在用户点手动校验时触发）
	await loadQuota()
})

function applyQuotaInfo(quotaInfo = {}) {
	if (!quotaInfo || typeof quotaInfo !== 'object') return
	quota.value = {
		spaceUsed: Number(quotaInfo.space_used || 0),
		spaceTotal: Number(quotaInfo.space_total || 0),
		auditRemaining: Number(quotaInfo.audit_remaining || 0),
		auditFreeRemaining: Number(quotaInfo.audit_free_remaining || 0),
		auditFreeTotal: Number(quotaInfo.audit_free_total || 0),
		auditPaidRemaining: Number(quotaInfo.audit_paid_remaining || 0),
	}
}

async function loadQuota() {
	const response = await httpRequest('/homepage/get_quota', {}, { showErrorToast: false })
	if (response?.code === 200 && response.data) {
		applyQuotaInfo(response.data)
	}
}

async function tryRepairThenLoadQuota(options = {}) {
	// 1) 先批量修复最近 10 条 pending 或已支付但配额没到账的订单
	//    这一步会主动去微信查单，所以即使回调 URL 不通也能补到账
	const showToast = options.showToast !== false
	const repairResponse = await httpRequest('/homepage/repair_recharge_orders', {}, { showErrorToast: false })
	if (repairResponse?.code === 200 && repairResponse.data) {
		const repairedCount = Number(repairResponse.data.repaired_count || 0)
		const quotaInfo = repairResponse.data.quota_info || {}
		if (quotaInfo && Object.keys(quotaInfo).length) {
			applyQuotaInfo(quotaInfo)
		} else {
			// repair 成功但没带配额数据，fallback 走 get_quota
			await loadQuota()
		}
		if (showToast && repairedCount > 0) {
			uni.showToast({
				title: `已为你补发 ${repairedCount} 笔充值`,
				icon: 'success',
				duration: 2000,
			})
		}
		return { success: true, repairedCount }
	}
	// 2) repair 失败时再兜底走普通 get_quota 刷新
	await loadQuota()
	return { success: false, repairedCount: 0 }
}

async function handleManualRepair() {
	if (refreshing.value || paying.value) return
	// 手动按钮加 3s 节流，避免用户疯狂点
	const nowTs = Date.now()
	if (nowTs - lastManualRepairAt < 3000) {
		uni.showToast({ title: '校验太频繁，请稍后再试', icon: 'none' })
		return
	}
	lastManualRepairAt = nowTs
	refreshing.value = true
	uni.showLoading({ title: '正在校验订单...', mask: true })
	try {
		const result = await tryRepairThenLoadQuota({ showToast: false })
		if (result.success) {
			const repairedCount = Number(result.repairedCount || 0)
			if (repairedCount > 0) {
				uni.showToast({
					title: `校验完成，已为你补发 ${repairedCount} 笔充值`,
					icon: 'success',
					duration: 2500,
				})
			} else {
				uni.showToast({
					title: '校验完成，暂无待补发的订单',
					icon: 'none',
					duration: 2000,
				})
			}
		} else {
			uni.showToast({ title: '校验失败，请稍后重试', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '校验失败，请稍后重试', icon: 'none' })
	} finally {
		uni.hideLoading()
		refreshing.value = false
	}
}

function selectType(type) {
	rechargeType.value = type
}

function selectCount(n) {
	rechargeCount.value = n
}

async function handleRecharge() {
	if (paying.value) return
	paying.value = true
	try {
		const response = await httpRequest('/homepage/create_recharge_order', {
			quota_type: rechargeType.value,
			quota_count: rechargeCount.value,
			client_platform: getClientPlatform(),
		}, { showErrorToast: false })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '创建订单失败', icon: 'none' })
			return
		}
		const clientParams = response.data?.client_params || {}
		const payResult = await new Promise((resolve) => {
			const platform = getClientPlatform()
			if (platform === 'mp-toutiao') {
				tt.pay({
					service: 5,
					orderInfo: {
						order_id: String(clientParams.order_id || ''),
						order_token: String(clientParams.order_token || ''),
					},
					success: result => resolve(Number(result?.code) === 0),
					fail: () => resolve(false)
				})
			} else {
				uni.requestPayment({
					provider: 'wxpay',
					timeStamp: String(clientParams.timeStamp || clientParams.timestamp || ''),
					nonceStr: String(clientParams.nonceStr || clientParams.nonce_str || ''),
					package: String(clientParams.package || ''),
					signType: String(clientParams.signType || clientParams.sign_type || 'RSA'),
					paySign: String(clientParams.paySign || clientParams.pay_sign || ''),
					success: () => resolve(true),
					fail: () => resolve(false)
				})
			}
		})
		if (!payResult) {
			uni.showToast({ title: '支付未完成', icon: 'none' })
			return
		}
		// 支付成功后刷新配额（依赖微信回调到账，如果没到账用户可点底部「手动校验」按钮）
		await loadQuota()
		uni.showToast({ title: '支付完成', icon: 'success', duration: 2000 })
	} catch (err) {
		uni.showToast({ title: '支付异常', icon: 'none' })
	} finally {
		paying.value = false
	}
}
</script>

<style lang="scss" scoped>
.recharge-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
}

.recharge-scroll {
	flex: 1;
	overflow: hidden;
	padding: 24rpx 32rpx 200rpx;
}

.quota-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border-left: 8rpx solid #A67C52;
	margin-bottom: 24rpx;
}

.quota-card-title {
	font-size: 26rpx;
	color: #9C8B78;
}

.quota-card-grid {
	display: flex;
	margin-top: 16rpx;
}

.quota-card-item {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
}

.quota-card-num {
	font-size: 48rpx;
	font-weight: 700;
	color: #A67C52;
	line-height: 1.2;
}

.quota-card-label {
	margin-top: 8rpx;
	font-size: 24rpx;
	color: #6B5A48;
}

.quota-card-detail {
	margin-top: 20rpx;
	padding-top: 20rpx;
	border-top: 1rpx dashed #E8DFD3;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.quota-detail-line {
	font-size: 22rpx;
	color: #9C8B78;
}

.reason-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	margin-bottom: 24rpx;
}

.reason-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-bottom: 24rpx;
	display: block;
}

.reason-item {
	display: flex;
	align-items: flex-start;
	margin-bottom: 24rpx;
}

.reason-item:last-child {
	margin-bottom: 0;
}

.reason-icon {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 24rpx;
	font-weight: 700;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-right: 16rpx;
	flex-shrink: 0;
}

.reason-content {
	flex: 1;
	display: flex;
	flex-direction: column;
}

.reason-name {
	font-size: 28rpx;
	font-weight: 600;
	color: #3A2A1A;
}

.reason-desc {
	margin-top: 8rpx;
	font-size: 24rpx;
	color: #6B5A48;
	line-height: 1.6;
}

.package-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	margin-bottom: 24rpx;
}

.package-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-bottom: 24rpx;
	display: block;
}

.type-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.type-item {
	display: flex;
	align-items: center;
	padding: 24rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
	border: 2rpx solid transparent;
}

.type-item.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.type-info {
	flex: 1;
	display: flex;
	flex-direction: column;
}

.type-name {
	font-size: 30rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.type-desc {
	margin-top: 4rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.type-price-box {
	display: flex;
	align-items: baseline;
}

.type-price {
	font-size: 36rpx;
	font-weight: 700;
	color: #A67C52;
}

.type-unit {
	margin-left: 4rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.count-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #3A2A1A;
	margin-top: 32rpx;
	margin-bottom: 16rpx;
	display: block;
}

.count-list {
	display: flex;
	gap: 16rpx;
}

.count-item {
	flex: 1;
	height: 80rpx;
	border-radius: 16rpx;
	background: #F5F0E8;
	display: flex;
	align-items: center;
	justify-content: center;
	border: 2rpx solid transparent;
}

.count-item.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.count-num {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.count-item.active .count-num {
	color: #A67C52;
}

.package-tip {
	margin-top: 16rpx;
	font-size: 24rpx;
	color: #9C8B78;
	display: block;
}

.notice-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
}

.notice-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #3A2A1A;
	margin-bottom: 16rpx;
	display: block;
}

.notice-line {
	font-size: 24rpx;
	color: #6B5A48;
	line-height: 2;
	display: block;
}

.recharge-footer {
	position: fixed;
	left: 0;
	right: 0;
	bottom: 0;
	display: flex;
	flex-direction: column;
	padding: 16rpx 32rpx 8rpx;
	padding-bottom: calc(8rpx + env(safe-area-inset-bottom));
	background: #FFFCF7;
	border-top: 1rpx solid #E8DFD3;
}

.footer-top-row {
	display: flex;
	align-items: center;
}

.footer-price {
	flex: 1;
	display: flex;
	align-items: baseline;
}

.footer-price-label {
	font-size: 26rpx;
	color: #9C8B78;
	margin-right: 12rpx;
}

.footer-price-value {
	font-size: 44rpx;
	font-weight: 700;
	color: #A67C52;
}

.footer-btn {
	padding: 0 64rpx;
	height: 80rpx;
	border-radius: 40rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	display: flex;
	align-items: center;
	justify-content: center;
}

.footer-btn.disabled {
	background: #E8DFD3;
	color: #9C8B78;
}

.footer-bottom-row {
	display: flex;
	justify-content: center;
	padding: 4rpx 0 8rpx;
}

.repair-btn {
	padding: 10rpx 24rpx;
	border-radius: 32rpx;
	display: flex;
	align-items: center;
}

.repair-btn.disabled {
	opacity: 0.6;
}

.repair-btn-text {
	font-size: 24rpx;
	color: #A67C52;
	line-height: 1.4;
}
</style>
