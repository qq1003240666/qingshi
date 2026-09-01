<template>
	<view class="container">
		<view class="login-container">
			<view class="title-section">
				<swiper class="hero-swiper" :autoplay="true" :interval="3200" :duration="800" :circular="true" indicator-dots indicator-color="rgba(45, 55, 72, 0.2)" indicator-active-color="#2b9939">
					<swiper-item v-for="(familyData, index) in allFamilyData" :key="index">
						<view class="family-slide">
							<!-- <view class="section-title">父母</view> -->
							<view class="parent-wrap">
								<view class="parent-container">
									<view class="parent-item" id="manItem"
										:class="[{'gender-male': familyData.man_data?.gender_index == 0, 'gender-female': familyData.man_data?.gender_index == 1},{'current-registry-user': familyData.man_data?.uid == registryUserData.uid}]">
										<!-- <text class="role-tag">父</text> -->
										<image class="avatar" :src="familyData.man_data?.avatar_url ? familyData.man_data.avatar_url : '/static/navigationbar/profile.png'" mode="aspectFill"></image>
										<text class="name">{{ familyData.man_data?.username ? familyData.man_data.username : "未知" }}</text>
									</view>
									<view class="parent-item" id="womanItem"
										:class="[{'gender-male': familyData.woman_data?.gender_index == 0, 'gender-female': familyData.woman_data?.gender_index == 1},{'current-registry-user': familyData.woman_data?.uid == registryUserData.uid}]">
										<!-- <text class="role-tag">母</text> -->
										<image class="avatar" :src="familyData.woman_data?.avatar_url ? familyData.woman_data.avatar_url : '/static/navigationbar/profile.png'" mode="aspectFill"></image>
										<text class="name">{{ familyData.woman_data?.username ? familyData.woman_data.username : "未知" }}</text>
									</view>
								</view>
							</view>

							<view class="family-divider"></view>

							<!-- <view class="section-title">子女</view> -->
							<view class="child-wrap">
								<view class="child-container">
									<view class="child-item" v-for="(child, index) in familyData.child_data" :key="index"
										:class="[{'gender-male': child.gender_index == 0, 'gender-female': child.gender_index == 1},{'current-registry-user': child.uid == registryUserData.uid}]">
										<!-- <text class="role-tag">子</text> -->
										<image class="avatar" :src="child?.avatar_url ? child.avatar_url : '/static/navigationbar/profile.png'" mode="aspectFill"></image>
										<text class="name">{{ child?.username ? child.username : "未知" }}</text>
									</view>
								</view>
							</view>
						</view>
					</swiper-item>
				</swiper>
				<text class="log-title">欢迎登录家史</text>
			</view>

			<view v-if="platform === 'mp-weixin'" class="wx-login-container">
				<button class="btn-wx" @click="onWxLogin" :disabled="isLoading || !isAgreed">
					<view v-if="isLoading" class="loading-spinner wx-spinner"></view>
					<text v-else>微信一键登录</text>
				</button>
			</view>

			<view class="agreement-container">
				<radio :checked="isAgreed" @click.stop="toggleAgreement" class="agreement-radio"></radio>
				<text class="agreement-text">
					登录即表示同意
					<text class="agreement-link" @click.stop="navigateToAgreement('user')">《用户协议》</text>和
					<text class="agreement-link" @click.stop="navigateToAgreement('privacy')">《隐私政策》</text>
				</text>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
	import { ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { httpRequest, setAuthStorage } from '@/utils/request.js'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const platform = ref('web')
	const isLoading = ref(false)
	const timer = ref(null)
	const isAgreed = ref(false)

	const uid = ref('')
	const inviteScret = ref('')

	const registryUserData = ref({})
	const allFamilyData = ref([])

	function normalizePreviewUser(user = {}) {
		return {
			uid: String(user.uid || '').trim(),
			username: String(user.nickname || user.username || '').trim() || '未知',
			avatar_url: String(user.avatar || user.avatar_url || '').trim() || '/static/navigationbar/profile.png',
			gender_index: Number(user.gender || user.gender_index || 0)
		}
	}

	function normalizeFamilyPreview(item = {}) {
		const parents = Array.isArray(item.parents) ? item.parents : []
		const children = Array.isArray(item.children) ? item.children : []
		return {
			man_data: normalizePreviewUser(parents[0]?.user || {}),
			woman_data: normalizePreviewUser(parents[1]?.user || {}),
			child_data: children.map(child => normalizePreviewUser(child?.user || {}))
		}
	}

	const toggleAgreement = () => {
		isAgreed.value = !isAgreed.value
	}

	const navigateToAgreement = (type) => {
		uni.navigateTo({
			url: `/pages/profile/login/agreement/agreement?type=${type}`
		})
	}

	onLoad(async (options) => {
		const inviteCode = String(options?.invite_code || '').trim()
		if (inviteCode) {
			uni.setStorageSync('pending_invite_code', inviteCode)
		}
		try {
			const system_info = uni.getSystemInfoSync()
			platform.value = system_info.uniPlatform
		} catch (error) {
			console.error('[login] 获取系统信息失败:', error)
			platform.value = 'web'
		}

		// 兼容旧参数 uid/invite_scret 和新二维码参数 u/s。
		const optionUid = String(options?.uid || options?.u || options?.target_uid || '').trim()
		const optionSecret = String(options?.secret || options?.s || options?.invite_secret || options?.invite_scret || '').trim()
		if (optionUid) {
			uid.value = optionUid
		} else {
			uni.showToast({ title: "邀请用户信息缺失", icon: 'none' })
			uni.reLaunch({
				url: "/pages/profile/login/login?showToastTitle=邀请用户信息缺失跳转登录页"
			})
			return
		}

		if (optionSecret) {
			inviteScret.value = optionSecret
		} else {
			uni.showToast({ title: "邀请密钥缺失", icon: 'none' })
			uni.reLaunch({
				url: "/pages/profile/login/login?showToastTitle=邀请用户信息缺失跳转登录页"
			})
			return
		}

		const data = { uid: uid.value, secret: inviteScret.value }
		const response = await httpRequest("/validate_tmp_user_replace_invite", data, { needToken: false })

		if (response.code == 200) {
			const responseData = response.data || {}
			registryUserData.value = normalizePreviewUser(responseData.tmp_user || {})
			allFamilyData.value = Array.isArray(responseData.family_list) ? responseData.family_list.map(normalizeFamilyPreview) : []
		} else {
			uni.showToast({ title: response.message || '邀请信息无效', icon: 'none' })
		}
	})
	
	
	const onWxLogin = async () => {
		if (!isAgreed.value) {
			uni.showToast({ title: '请先同意用户协议与隐私政策', icon: 'none', duration: 1500 })
			return
		}
		try {
			isLoading.value = true
			const wx_res = await new Promise((resolve, reject) => {
				uni.login({
					provider: 'weixin',
					success: resolve,
					fail: (err) => {
						reject(new Error(`微信登录授权失败: ${err.errMsg}`))
					}
				})
			})
			const data = {
				code: wx_res.code,
				secret: inviteScret.value,
				uid: uid.value,
				provider: 'weixin',
				client_platform: 'mp-weixin',
				invite_code: String(uni.getStorageSync('pending_invite_code') || '').trim(),
			}
			const response = await httpRequest('/login/invite_register', data, { needToken: false })
			if (response.code === 200) {
				uni.removeStorageSync('pending_invite_code')
				const authData = response.data || {}
				setAuthStorage(authData)
				console.log(new Date().toLocaleString(), '[wx-inviteRegistry] 登录成功')
				if (authData.auto_registered || authData.need_profile_completion) {
					uni.showToast({ title: '注册成功，需完善个人信息', icon: 'none', duration: 1500 })
					timer.value = setTimeout(() => {
						const targetUrl = authData.auto_register_redirect_url || authData.profile_completion_redirect_url || `/pages/profile/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(String(authData.uid || '').trim())}`
						uni.reLaunch({ url: targetUrl })
					}, 1500)
				} else {
					uni.showToast({ title: '登录成功', icon: 'success', duration: 1500 })
					timer.value = setTimeout(() => {
						uni.switchTab({ url: '/pages/index/index' })
					}, 1500)
				}
			} else {
				uni.showToast({ title: response.message || '微信登录失败', icon: 'none', duration: 1500 })
			}
		} catch (error) {
			console.error(new Date().toLocaleString(), '[wx-login] 登录异常:', error)
			uni.showToast({ title: error.message || '网络异常，请重试', icon: 'none', duration: 1500 })
		} finally {
			isLoading.value = false
		}
	}
	
</script>

<style scoped>
	.container {
		height: 100vh;
		display: flex;
		justify-content: center;
		align-items: flex-start;
		background: linear-gradient(135deg, #f5f7fa 0%, #e4eaf5 100%);
		padding: 40rpx 20rpx;
		box-sizing: border-box;
	}

	.login-container {
		width: 100%;
		max-width: 600rpx;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 50rpx;
		margin: auto;
	}

	.title-section {
		text-align: center;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 25rpx;
		width: 100%;
	}

	.hero-swiper {
		width: 100%;
		height: 640rpx;
		border-radius: 36rpx;
		overflow: hidden;
		box-shadow: 0 12rpx 30rpx rgba(0, 0, 0, 0.12);
		background: #fff;
	}

	.family-slide {
		width: 100%;
		height: 100%;
		box-sizing: border-box;
		padding: 30rpx 28rpx;
		background:
			radial-gradient(circle at top right, rgba(54, 201, 83, 0.14), transparent 34%),
			radial-gradient(circle at left bottom, rgba(78, 125, 232, 0.1), transparent 32%),
			linear-gradient(155deg, #ffffff 0%, #f4f8ff 52%, #e8f1ff 100%);
		display: flex;
		flex-direction: column;
		justify-content: space-between;
	}

	.section-title {
		font-size: 24rpx;
		font-weight: 700;
		letter-spacing: 4rpx;
		color: #5f6b7a;
		text-align: left;
		padding-left: 6rpx;
	}

	.family-divider {
		width: 88%;
		height: 6rpx;
		align-self: center;
		border-radius: 999rpx;
		background-color: #6f88b8;
		background-image: linear-gradient(90deg, rgba(83, 105, 146, 0.15) 0%, rgba(83, 105, 146, 0.95) 18%, rgba(146, 170, 214, 1) 50%, rgba(83, 105, 146, 0.95) 82%, rgba(83, 105, 146, 0.15) 100%);
		box-shadow: 0 0 0 1rpx rgba(111, 136, 184, 0.18), 0 4rpx 10rpx rgba(83, 105, 146, 0.22);
		margin: 14rpx 0;
	}

	.log-title {
		font-size: 50rpx;
		font-weight: 700;
		color: #2d3748;
		letter-spacing: 2rpx;
	}

	.sub-title {
		font-size: 26rpx;
		line-height: 1.7;
		color: #718096;
		padding: 0 20rpx;
	}

	.wx-login-container {
		width: 100%;
		max-width: 550rpx;
		display: flex;
		justify-content: center;
		margin-top: 10rpx;
	}

	.btn-wx {
		width: 100%;
		height: 104rpx;
		background: linear-gradient(90deg, #2b9939 0%, #36c953 100%);
		color: #fff;
		font-size: 36rpx;
		font-weight: 600;
		border-radius: 20rpx;
		border: none;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 16rpx;
		box-shadow: 0 8rpx 20rpx rgba(43, 153, 57, 0.25);
		transition: all 0.3s ease;
	}

	.btn-wx:disabled {
		opacity: 0.7;
		transform: none;
		box-shadow: none;
	}

	.btn-wx:active {
		transform: translateY(3rpx);
		box-shadow: 0 6rpx 16rpx rgba(43, 153, 57, 0.2);
	}

	.agreement-container {
		display: flex;
		align-items: center;
		gap: 12rpx;
		font-size: 24rpx;
		color: #718096;
		margin-top: 10rpx;
	}

	.agreement-radio {
		transform: scale(1);
	}

	.agreement-text {
		line-height: 1.6;
	}

	.agreement-link {
		color: #4299e1;
		font-weight: 500;
	}

	.agreement-link:active {
		color: #3182ce;
	}

	.loading-spinner {
		width: 34rpx;
		height: 34rpx;
		border: 4rpx solid rgba(255, 255, 255, 0.5);
		border-top-color: #fff;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	.wx-spinner {
		border-top-color: #fff;
		border-color: rgba(255, 255, 255, 0.5);
	}

	.parent-wrap {
		width: 100%;
		box-sizing: border-box;
		padding: 24rpx 18rpx 0;
	}

	.parent-container {
		display: flex;
		justify-content: center;
		align-items: stretch;
		gap: 28rpx;
		width: 100%;
		box-sizing: border-box;
	}

	.child-wrap {
		width: 100%;
		box-sizing: border-box;
		padding: 8rpx 18rpx 18rpx;
	}

	.child-container {
		display: flex;
		justify-content: center;
		align-items: stretch;
		gap: 24rpx;
		flex-wrap: wrap;
		width: 100%;
		box-sizing: border-box;
	}

	.parent-item,
	.child-item {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: space-between;
		border-radius: 26rpx;
		width: 124rpx;
		height: 262rpx;
		padding: 14rpx 12rpx 20rpx;
		box-sizing: border-box;
		box-shadow: 0 12rpx 28rpx rgba(58, 72, 102, 0.16);
		border: 2rpx solid rgba(255, 255, 255, 0.75);
		position: relative;
		z-index: 2;
		background-color: #999999;
		transition: all 0.2s ease;
		overflow: hidden;
	}

	.gender-male {
		background: linear-gradient(180deg, #8fb8ff 0%, #4e7de8 100%);
	}

	.gender-female {
		background: linear-gradient(180deg, #ffb5cf 0%, #e86a9e 100%);
	}

	.current-registry-user {
		border: 3rpx solid #ffffff !important;
		box-shadow: 0 0 0 8rpx rgba(43, 153, 57, 0.24), 0 18rpx 38rpx rgba(43, 153, 57, 0.28), 0 16rpx 34rpx rgba(58, 72, 102, 0.22) !important;
		position: relative;
		z-index: 3;
		transform: translateY(-6rpx) scale(1.03);
	}

	.parent-item:active,
	.child-item:active {
		transform: scale(0.98);
		box-shadow: 0 8rpx 18rpx rgba(58, 72, 102, 0.12);
	}

	.role-tag {
		position: absolute;
		top: 12rpx;
		left: 12rpx;
		min-width: 34rpx;
		height: 34rpx;
		padding: 0 8rpx;
		border-radius: 999rpx;
		background: rgba(255, 255, 255, 0.22);
		color: #ffffff;
		font-size: 20rpx;
		line-height: 34rpx;
		text-align: center;
		font-weight: 700;
		backdrop-filter: blur(6rpx);
	}

	.avatar {
		width: 74rpx;
		height: 74rpx;
		border-radius: 18rpx;
		margin-top: 8rpx;
		box-shadow: 0 6rpx 14rpx rgba(0, 0, 0, 0.14);
		border: 2rpx solid rgba(255, 255, 255, 0.9);
		object-fit: cover;
	}

	.name {
		color: #ffffff;
		font-size: 22rpx;
		text-align: center;
		font-weight: 600;
		line-height: 1.2;
		writing-mode: vertical-rl;
		text-orientation: upright;
		letter-spacing: 3rpx;
		height: 132rpx;
		max-height: 132rpx;
		max-width: 44rpx;
		overflow: hidden;
		word-break: break-all;
		text-shadow: 0 1rpx 2rpx rgba(0, 0, 0, 0.12);
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	@media (max-width: 375px) {
		.hero-swiper {
			height: 580rpx;
		}

		.log-title {
			font-size: 44rpx;
		}

		.parent-item,
		.child-item {
			width: 112rpx;
			height: 236rpx;
		}

		.name {
			height: 118rpx;
			max-height: 118rpx;
		}
	}
</style>
