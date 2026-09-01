<template>
	<view class="complete-page">
		<view class="hero-card">
			<view class="hero-icon">
				<text class="hero-icon-text">📋</text>
			</view>
			<text class="hero-title">完善资料</text>
			<text class="hero-desc">首次登录已为你创建账号，请按步骤完善以下信息</text>
		</view>

		<view class="progress-bar">
			<view v-for="(step, index) in stepList" :key="step.key" class="progress-node" :class="{ active: currentStepIndex === index, done: currentStepIndex > index }">
				<view class="progress-line" v-if="index > 0" :class="{ fill: currentStepIndex >= index }"></view>
				<view class="progress-circle">
					<text v-if="currentStepIndex > index" class="circle-check">✓</text>
					<text v-else class="circle-num">{{ index + 1 }}</text>
				</view>
				<text class="progress-label">{{ step.title }}</text>
			</view>
		</view>

		<view class="step-card">
			<view class="step-badge">{{ currentStepIndex + 1 }}/{{ stepList.length }}</view>

			<template v-if="currentStep.key === 'avatar'">
				<text class="step-title">设置你的头像</text>
				<text class="step-desc">一张清晰的头像能让你的资料更加出彩</text>
				<!-- #ifdef MP-WEIXIN -->
				<button class="avatar-pick-btn" open-type="chooseAvatar" @chooseavatar="handleChooseWechatAvatar">
					<view class="avatar-wrapper">
						<image class="avatar-preview" :src="avatarPreviewUrl" mode="aspectFill"></image>
						<view class="avatar-overlay">
							<text class="avatar-camera-icon">📷</text>
						</view>
					</view>
				</button>
				<!-- #endif -->
				<!-- #ifndef MP-WEIXIN -->
				<view class="avatar-wrapper" @click="chooseLocalAvatar">
					<image class="avatar-preview" :src="avatarPreviewUrl" mode="aspectFill"></image>
					<view class="avatar-overlay">
						<text class="avatar-camera-icon">📷</text>
					</view>
				</view>
				<!-- #endif -->
			</template>

			<template v-else-if="currentStep.key === 'nickname'">
				<text class="step-title">你叫什么名字？</text>
				<text class="step-desc">一个好记的名字让朋友更容易找到你</text>
				<view class="input-wrapper">
					<text class="input-icon">✏️</text>
					<input v-model="formState.nickname" class="text-input" maxlength="16" placeholder="请输入你的名字" placeholder-style="color:#c4b5a5" type="nickname" />
				</view>
				<text class="input-hint">最多16个字符</text>
			</template>

			<template v-else-if="currentStep.key === 'gender'">
				<text class="step-title">选择性别</text>
				<text class="step-desc">这将用于展示你的基本资料</text>
				<view class="gender-grid two-column">
					<view v-for="item in genderOptions" :key="item.value" class="gender-item" :class="{ active: formState.gender === item.value }" @click="formState.gender = item.value">
						<view class="gender-icon-wrap" :class="{ active: formState.gender === item.value }">
							<text class="gender-symbol">{{ item.symbol }}</text>
						</view>
						<text class="gender-name">{{ item.label }}</text>
						<view v-if="formState.gender === item.value" class="gender-check">✓</view>
					</view>
				</view>
			</template>

			<template v-else>
				<text class="step-title">你的生日是哪天？</text>
				<text class="step-desc">生日将用于年龄计算和时间轴展示</text>
				<picker mode="date" :value="birthdayPickerValue" start="1900-01-01" end="2030-12-31" fields="day" @change="handleChangeBirthday">
					<view class="picker-display" :class="{ filled: formState.birthday }">
						<text class="picker-icon">🎂</text>
						<text class="picker-text">{{ formState.birthday || '点击选择生日日期' }}</text>
					</view>
				</picker>
			</template>
		</view>

		<view class="footer-bar">
			<button v-if="currentStepIndex > 0" class="action-btn light" @click="goPrevStep">上一步</button>
			<button class="action-btn primary" :loading="submitting" @click="handleNextStep">
				<text>{{ isLastStep ? '完成' : '下一步' }}</text>
			</button>
		</view>
		<AiFloatingAssistant />

	</view>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { chooseLocalImagesForPreview, uploadFilesWithOss } from '@/utils/upload'
import { getUserinfo } from '@/utils/userCache'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const uid = ref('')
const currentStepIndex = ref(0)
const submitting = ref(false)
const defaultAvatar = '/static/navigationbar/profile.png'
const avatarMaxFileSizeBytes = 5 * 1024 * 1024
const stepList = [
	{ key: 'avatar', title: '头像' },
	{ key: 'nickname', title: '名字' },
	{ key: 'gender', title: '性别' },
	{ key: 'birthday', title: '生日' }
]
const genderOptions = [
	{ value: 1, label: '男', symbol: '♂' },
	{ value: 2, label: '女', symbol: '♀' }
]
const formState = reactive({
	avatarUrl: '',
	avatarLocalPath: '',
	nickname: '',
	gender: 0,
	birthday: ''
})

const currentStep = computed(() => stepList[currentStepIndex.value] || stepList[0])
const isLastStep = computed(() => currentStepIndex.value >= stepList.length - 1)
const avatarPreviewUrl = computed(() => formState.avatarLocalPath || formState.avatarUrl || defaultAvatar)
const birthdayPickerValue = computed(() => String(formState.birthday || '').trim())

function normalizeNickname(value) {
	return String(value || '').trim()
}

function syncFormFromUserinfo(userinfo = {}) {
	formState.avatarUrl = String(userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || defaultAvatar).trim() || defaultAvatar
	formState.avatarLocalPath = ''
	formState.nickname = normalizeNickname(userinfo.nickname || '')
	formState.gender = Number.isInteger(Number(userinfo.gender)) ? Number(userinfo.gender) : 0
	formState.birthday = String(userinfo.birthday || '').trim()
}

async function loadCurrentUserinfo() {
	if (!uid.value) {
		return
	}
	const userinfo = await getUserinfo(uid.value, true)
	syncFormFromUserinfo(userinfo || {})
}

async function chooseLocalAvatar() {
	const chooseResult = await chooseLocalImagesForPreview({
		count: 1,
		maxFileSizeBytes: avatarMaxFileSizeBytes,
		maxFileSizeMessage: '头像不能超过5M'
	})
	if (!chooseResult.success || !chooseResult.data.length) {
		return
	}
	formState.avatarLocalPath = String(chooseResult.data[0].filePath || '').trim()
}

function handleChooseWechatAvatar(event) {
	const nextAvatarPath = String(event?.detail?.avatarUrl || '').trim()
	if (!nextAvatarPath) {
		return
	}
	formState.avatarLocalPath = nextAvatarPath
}

function handleChangeBirthday(event) {
	formState.birthday = String(event?.detail?.value || '').trim()
}

function validateCurrentStep() {
	if (currentStep.value.key === 'nickname') {
		const safeNickname = normalizeNickname(formState.nickname)
		if (!safeNickname) {
			uni.showToast({ title: '请输入名字', icon: 'none' })
			return false
		}
		if (safeNickname.length > 16) {
			uni.showToast({ title: '名字最多16个字符', icon: 'none' })
			return false
		}
		formState.nickname = safeNickname
	}
	if (currentStep.value.key === 'birthday' && !String(formState.birthday || '').trim()) {
		uni.showToast({ title: '请选择生日', icon: 'none' })
		return false
	}
	return true
}

function goPrevStep() {
	if (currentStepIndex.value > 0) {
		currentStepIndex.value -= 1
	}
}

async function submitProfileSetup() {
	if (submitting.value || !uid.value) {
		return
	}
	submitting.value = true
	try {
		if (formState.avatarLocalPath) {
			const uploadResult = await uploadFilesWithOss({
				files: [{ path: formState.avatarLocalPath }],
				biz_type: 'avatar',
				of_uid: uid.value,
				maxFileSizeBytes: avatarMaxFileSizeBytes,
				maxFileSizeMessage: '头像不能超过5M'
			})
			if (!uploadResult.success || !uploadResult.successList.length) {
				uni.showToast({ title: uploadResult.message || '头像上传失败', icon: 'none' })
				return
			}
		}
		const response = await httpRequest('/edit_userinfo', {
			edit_user_uid: uid.value,
			edit_dict: {
				nickname: normalizeNickname(formState.nickname),
				gender: Number(formState.gender || 0),
				birthday: String(formState.birthday || '').trim()
			}
		})
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '保存失败', icon: 'none' })
			return
		}
		await loadCurrentUserinfo()
		uni.showToast({ title: '资料完善成功', icon: 'success' })
		setTimeout(() => {
			uni.switchTab({ url: '/pages/career/career' })
		}, 350)
	} finally {
		submitting.value = false
	}
}

async function handleNextStep() {
	if (!validateCurrentStep()) {
		return
	}
	if (!isLastStep.value) {
		currentStepIndex.value += 1
		return
	}
	await submitProfileSetup()
}

onLoad(async (options) => {
	uid.value = String(options?.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	await loadCurrentUserinfo()
})
</script>

<style scoped>
.complete-page {
	min-height: 100vh;
	padding: 32rpx 28rpx;
	background: linear-gradient(180deg, #fdf8f0 0%, #f8f0e5 40%, #f2e8d9 100%);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
}

.hero-card {
	text-align: center;
	padding: 36rpx 28rpx 32rpx;
	margin-bottom: 36rpx;
	background: rgba(255, 255, 255, 0.72);
	border-radius: 32rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.06);
	box-shadow: 0 8rpx 32rpx rgba(103, 65, 35, 0.04);
}

.hero-icon {
	width: 80rpx;
	height: 80rpx;
	margin: 0 auto 16rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, rgba(138, 109, 59, 0.12) 0%, rgba(111, 86, 71, 0.08) 100%);
	display: flex;
	align-items: center;
	justify-content: center;
}

.hero-icon-text {
	font-size: 36rpx;
	line-height: 1;
}

.hero-title {
	display: block;
	font-size: 36rpx;
	font-weight: 700;
	color: #3e2317;
	margin-bottom: 10rpx;
}

.hero-desc {
	display: block;
	font-size: 24rpx;
	line-height: 1.6;
	color: #a08870;
}

.progress-bar {
	display: flex;
	align-items: flex-start;
	justify-content: center;
	padding: 0 20rpx 36rpx;
}

.progress-node {
	display: flex;
	flex-direction: column;
	align-items: center;
	flex: 1;
	position: relative;
}

.progress-line {
	position: absolute;
	top: 22rpx;
	right: 50%;
	width: calc(100% - 48rpx);
	height: 4rpx;
	background: rgba(138, 109, 59, 0.1);
	border-radius: 2rpx;
	z-index: 0;
}

.progress-line.fill {
	background: linear-gradient(90deg, #8a6d3b, #b8965a);
}

.progress-circle {
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.06);
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	position: relative;
	z-index: 1;
	margin-bottom: 10rpx;
	transition: all 0.3s ease;
}

.progress-node.active .progress-circle {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	border-color: transparent;
	box-shadow: 0 6rpx 16rpx rgba(111, 86, 71, 0.28);
	transform: scale(1.1);
}

.progress-node.done .progress-circle {
	background: linear-gradient(135deg, #b8965a 0%, #8a6d3b 100%);
	border-color: transparent;
}

.circle-check {
	font-size: 22rpx;
	font-weight: 700;
	color: #fffaf3;
}

.circle-num {
	font-size: 22rpx;
	font-weight: 600;
	color: #8a6d3b;
}

.progress-node.active .circle-num {
	color: #fffaf3;
}

.progress-label {
	font-size: 22rpx;
	color: #b8a48e;
	transition: color 0.3s ease;
}

.progress-node.active .progress-label {
	color: #5d4037;
	font-weight: 600;
}

.progress-node.done .progress-label {
	color: #8a6d3b;
}

.step-card {
	flex: 1;
	background: rgba(255, 255, 255, 0.84);
	border-radius: 32rpx;
	padding: 40rpx 32rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.08);
	box-shadow: 0 12rpx 40rpx rgba(103, 65, 35, 0.06);
	display: flex;
	flex-direction: column;
	align-items: center;
	text-align: center;
	margin-bottom: 28rpx;
	position: relative;
}

.step-badge {
	position: absolute;
	top: 22rpx;
	right: 24rpx;
	font-size: 22rpx;
	color: #b8a48e;
	background: rgba(138, 109, 59, 0.05);
	padding: 6rpx 18rpx;
	border-radius: 999rpx;
}

.step-title {
	font-size: 36rpx;
	font-weight: 700;
	color: #3e2317;
	margin-bottom: 12rpx;
	margin-top: 12rpx;
}

.step-desc {
	font-size: 25rpx;
	line-height: 1.6;
	color: #a08870;
	margin-bottom: 36rpx;
	max-width: 480rpx;
}

.avatar-pick-btn {
	background: transparent;
	border: none;
	padding: 0;
	margin: 0 0 32rpx;
	line-height: 1;
}

.avatar-pick-btn::after {
	border: none;
}

.avatar-wrapper {
	position: relative;
	margin-bottom: 32rpx;
}

.avatar-preview {
	width: 200rpx;
	height: 200rpx;
	border-radius: 50%;
	border: 6rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 16rpx 40rpx rgba(95, 46, 24, 0.1);
}

.avatar-overlay {
	position: absolute;
	bottom: 4rpx;
	right: 4rpx;
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 6rpx 14rpx rgba(111, 86, 71, 0.3);
}

.avatar-camera-icon {
	font-size: 26rpx;
	line-height: 1;
}

.input-wrapper {
	width: 100%;
	display: flex;
	align-items: center;
	background: rgba(253, 248, 240, 0.9);
	border-radius: 20rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	padding: 0 24rpx;
	margin-bottom: 10rpx;
}

.input-icon {
	font-size: 32rpx;
	margin-right: 16rpx;
	flex-shrink: 0;
}

.text-input {
	flex: 1;
	height: 100rpx;
	font-size: 30rpx;
	color: #4b2f1d;
	text-align: center;
}

.input-hint {
	font-size: 22rpx;
	color: #c4b5a5;
	margin-bottom: 12rpx;
}

.picker-display {
	width: 100%;
	height: 100rpx;
	padding: 0 24rpx;
	border-radius: 20rpx;
	background: rgba(253, 248, 240, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 14rpx;
	box-sizing: border-box;
}

.picker-display.filled {
	border-color: rgba(138, 109, 59, 0.28);
	background: rgba(138, 109, 59, 0.04);
}

.picker-icon {
	font-size: 32rpx;
}

.picker-text {
	font-size: 30rpx;
	color: #c4b5a5;
}

.picker-display.filled .picker-text {
	color: #4b2f1d;
	font-weight: 500;
}

.gender-grid {
	width: 100%;
	display: grid;
	gap: 20rpx;
	margin-bottom: 16rpx;
}

.gender-grid.two-column {
	grid-template-columns: repeat(2, minmax(0, 1fr));
}

.gender-item {
	padding: 32rpx 16rpx;
	border-radius: 24rpx;
	background: rgba(253, 248, 240, 0.8);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 16rpx;
	position: relative;
	transition: all 0.25s ease;
}

.gender-item.active {
	background: rgba(138, 109, 59, 0.06);
	border-color: rgba(138, 109, 59, 0.28);
	box-shadow: 0 8rpx 24rpx rgba(138, 109, 59, 0.1);
}

.gender-icon-wrap {
	width: 80rpx;
	height: 80rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.06);
	display: flex;
	align-items: center;
	justify-content: center;
	transition: all 0.25s ease;
}

.gender-icon-wrap.active {
	background: linear-gradient(135deg, rgba(138, 109, 59, 0.18) 0%, rgba(111, 86, 71, 0.1) 100%);
}

.gender-symbol {
	font-size: 38rpx;
	font-weight: 700;
	color: #a08870;
	transition: color 0.25s ease;
}

.gender-icon-wrap.active .gender-symbol {
	color: #6f5647;
}

.gender-name {
	font-size: 28rpx;
	font-weight: 600;
	color: #8c7a6a;
	transition: color 0.25s ease;
}

.gender-item.active .gender-name {
	color: #4b2f1d;
}

.gender-check {
	position: absolute;
	top: 14rpx;
	right: 18rpx;
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	color: #fffaf3;
	font-size: 20rpx;
	font-weight: 700;
	display: flex;
	align-items: center;
	justify-content: center;
}

.footer-bar {
	display: flex;
	gap: 18rpx;
	padding-bottom: env(safe-area-inset-bottom);
}

.action-btn {
	flex: 1;
	height: 96rpx;
	line-height: 96rpx;
	border-radius: 999rpx;
	font-size: 30rpx;
	font-weight: 600;
	border: none;
	padding: 0;
}

.action-btn.primary {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	color: #fff9f0;
	box-shadow: 0 12rpx 28rpx rgba(111, 86, 71, 0.2);
	transition: opacity 0.2s ease;
}

.action-btn.primary:active {
	opacity: 0.85;
}

.action-btn.light {
	background: rgba(255, 255, 255, 0.88);
	color: #6f5647;
	border: 2rpx solid rgba(138, 109, 59, 0.14);
}
</style>
