<template>
	<view v-if="visible" class="quota-popup-mask" @click="closePopup">
		<view class="quota-popup-panel" @click.stop>
			<view class="quota-popup-head">
				<view>
					<text class="quota-popup-kicker">STORAGE UPGRADE</text>
					<text class="quota-popup-title">提升云端存储空间</text>
				</view>
				<text class="quota-popup-close" @click="closePopup">×</text>
			</view>

			<view v-if="loading" class="quota-popup-state">
				<text class="quota-popup-state-text">正在加载配额套餐...</text>
			</view>

			<view v-else-if="!packageList.length" class="quota-popup-state">
				<text class="quota-popup-state-text">暂无可用套餐</text>
			</view>

			<view v-else class="quota-package-list">
				<view v-for="item in packageList" :key="item.package_id" class="quota-package-card" :class="{ active: selectedPackageId === item.package_id }" @click="selectedPackageId = item.package_id">
					<view class="quota-package-main">
						<text class="quota-package-name">{{ item.package_name }}</text>
						<text class="quota-package-desc">{{ item.description }}</text>
					</view>
					<view class="quota-package-side">
						<text class="quota-package-size">{{ item.display_size }}</text>
						<text class="quota-package-price">{{ item.display_price }}</text>
					</view>
				</view>
			</view>

			<button class="quota-submit-button" :loading="submitting" :disabled="loading || !packageList.length" @click="submitOrder">立即充值</button>
			<view class="quota-invite-tip" @click="openInvitePopup">
				<text class="quota-invite-icon">&#183;</text>
				<text class="quota-invite-text">邀请好友注册，也能获得 20MB 存储空间</text>
				<text class="quota-invite-arrow">&#8250;</text>
			</view>
			<view class="quota-promise-tip">
				<text class="quota-promise-icon">·</text>
				<text class="quota-promise-text">青史承诺：购买配额后不会进行二次收费，只要小程序持续运行，我们就会一直为您保存数据，让记忆跨越时光。</text>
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
const emit = defineEmits(['update:visible', 'success', 'invite'])

const loading = ref(false)
const submitting = ref(false)
const packageList = ref([])
const selectedPackageId = ref('')

const visible = computed(() => props.visible)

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
	return 'unknown'
}

function closePopup() {
	if (submitting.value) {
		return
	}
	emit('update:visible', false)
}

function openInvitePopup() {
	emit('invite')
	emit('update:visible', false)
}

async function loadPackageList() {
	if (loading.value) {
		return
	}
	loading.value = true
	try {
		const response = await httpRequest('/get_storage_quota_package_list', {}, { showErrorToast: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '获取套餐失败', icon: 'none' })
			packageList.value = []
			return
		}
		const nextList = Array.isArray(response.data?.list) ? response.data.list : []
		packageList.value = nextList
		if (!selectedPackageId.value && nextList.length) {
			selectedPackageId.value = String(nextList[0].package_id || '').trim()
		}
	} finally {
		loading.value = false
	}
}

function requestPayment(payData = {}) {
	const platform = detectClientPlatform()
	if (platform === 'mp-toutiao') {
		const cp = payData.client_params || payData
		return new Promise((resolve, reject) => {
			tt.pay({
				service: 5,
				orderInfo: {
					order_id: String(cp.order_id || ''),
					order_token: String(cp.order_token || ''),
				},
				success: result => {
					if (Number(result?.code) === 0) {
						resolve(result)
						return
					}
					reject(new Error(`支付未完成（状态码 ${result?.code ?? 'unknown'}）`))
				},
				fail: reject
			})
		})
	}
	return new Promise((resolve, reject) => {
		uni.requestPayment({
			provider: 'wxpay',
			timeStamp: String(payData.timeStamp || payData.timestamp || ''),
			nonceStr: String(payData.nonceStr || payData.nonce_str || ''),
			package: String(payData.package || ''),
			signType: String(payData.signType || payData.sign_type || 'RSA'),
			paySign: String(payData.paySign || payData.pay_sign || ''),
			success: resolve,
			fail: reject
		})
	})
}

async function checkOrderStatus(orderNo) {
	try {
		const retryMax = 3
		for (let i = 0; i < retryMax; i++) {
			const resp = await httpRequest('/get_storage_quota_pay_order_status', {
				order_no: orderNo
			}, { showErrorToast: false })
			if (resp && resp.code === 200 && resp.data) {
				const status = String(resp.data.status || '').trim()
				if (status === 'paid') {
					uni.showToast({ title: '支付成功，配额已到账', icon: 'success' })
					emit('success', { orderNo: orderNo, quotaInfo: resp.data.quota_info })
					emit('update:visible', false)
					return
				}
			}
			if (i < retryMax - 1) {
				await new Promise(resolve => setTimeout(resolve, 1500))
			}
		}
		uni.showModal({
			title: '支付核实中',
			content: '支付已完成，系统正在核实订单状态。如稍后仍未到账，请在存储管理页面点击「校验存储」。',
			showCancel: false,
			success: () => {
				emit('success', { orderNo: orderNo })
				emit('update:visible', false)
			}
		})
	} catch (error) {
		uni.showModal({
			title: '支付核实失败',
			content: '支付已完成，但系统暂时无法核实。请在存储管理页面点击「校验存储」以恢复配额。',
			showCancel: false,
			success: () => {
				emit('success', { orderNo: orderNo })
				emit('update:visible', false)
			}
		})
	}
}

async function submitOrder() {
	if (submitting.value) {
		return
	}
	const packageId = String(selectedPackageId.value || '').trim()
	if (!packageId) {
		uni.showToast({ title: '请选择配额套餐', icon: 'none' })
		return
	}
	submitting.value = true
	try {
		const response = await httpRequest('/create_storage_quota_pay_order', {
			package_id: packageId,
			client_platform: detectClientPlatform()
		}, { showErrorToast: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '创建订单失败', icon: 'none' })
			return
		}
		const orderData = response.data || {}
		if (orderData.pay_action === 'requestPayment') {
			await requestPayment(orderData)
			uni.showToast({ title: '支付完成，正在核实...', icon: 'loading' })
			await checkOrderStatus(orderData.order_no)
			return
		}
		uni.showModal({
			title: '订单已创建',
			content: orderData.contact_message || response.message || '请联系作者开通配额',
			showCancel: false
		})
		emit('success', { orderNo: orderData.order_no })
		emit('update:visible', false)
	} catch (error) {
		uni.showToast({ title: '开通失败', icon: 'none' })
	} finally {
		submitting.value = false
	}
}

watch(() => props.visible, nextVisible => {
	if (nextVisible) {
		loadPackageList()
	}
})
</script>

<style scoped>
.quota-popup-mask {
	position: fixed;
	inset: 0;
	z-index: 60;
	padding: 32rpx;
	background: rgba(38, 28, 20, 0.45);
	display: flex;
	align-items: center;
	justify-content: center;
}

.quota-popup-panel {
	width: 100%;
	max-width: 680rpx;
	padding: 30rpx;
	border-radius: 32rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.98) 0%, rgba(247, 238, 226, 0.98) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.16);
}

.quota-popup-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 24rpx;
}

.quota-popup-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 5rpx;
	color: #a07f57;
	margin-bottom: 10rpx;
}

.quota-popup-title {
	display: block;
	font-size: 34rpx;
	font-weight: 700;
	color: #402417;
}

.quota-popup-close {
	width: 52rpx;
	height: 52rpx;
	line-height: 52rpx;
	text-align: center;
	font-size: 42rpx;
	color: #8a6d3b;
}

.quota-popup-state {
	padding: 44rpx 20rpx;
	text-align: center;
}

.quota-popup-state-text,
.quota-popup-tip,
.quota-package-desc {
	font-size: 24rpx;
	line-height: 1.6;
	color: #7d6a58;
}

.quota-package-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.quota-package-card {
	display: flex;
	justify-content: space-between;
	gap: 18rpx;
	padding: 22rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.58);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.quota-package-card.active {
	border-color: rgba(138, 75, 42, 0.45);
	background: rgba(255, 248, 235, 0.92);
}

.quota-package-main,
.quota-package-side {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.quota-package-side {
	align-items: flex-end;
	flex-shrink: 0;
}

.quota-package-name,
.quota-package-size {
	font-size: 30rpx;
	font-weight: 700;
	color: #402417;
}

.quota-package-price {
	font-size: 28rpx;
	font-weight: 700;
	color: #8a4b2a;
}

.quota-submit-button {
	width: 100%;
	height: 92rpx;
	line-height: 92rpx;
	margin-top: 24rpx;
	border: none;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	font-size: 28rpx;
	font-weight: 600;
	color: #fff9f0;
	box-shadow: 0 14rpx 28rpx rgba(111, 86, 71, 0.16);
}

.quota-popup-tip {
	display: block;
	margin-top: 18rpx;
}

.quota-promise-tip {
	display: flex;
	align-items: flex-start;
	gap: 10rpx;
	margin-top: 18rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
}

.quota-promise-icon {
	flex-shrink: 0;
	font-size: 28rpx;
	color: #a07f57;
	line-height: 1.6;
}

.quota-promise-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: #8a6d3b;
}

.quota-invite-tip {
	display: flex;
	align-items: center;
	gap: 10rpx;
	margin-top: 18rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.quota-invite-icon {
	flex-shrink: 0;
	font-size: 28rpx;
	color: #a07f57;
	line-height: 1.6;
}

.quota-invite-text {
	flex: 1;
	font-size: 22rpx;
	line-height: 1.7;
	color: #8a6d3b;
}

.quota-invite-arrow {
	flex-shrink: 0;
	font-size: 28rpx;
	color: #a07f57;
}

.quota-popup-panel { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.quota-popup-panel { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
