<template>
	<view class="vus-page complete-page">
		<h5-back-btn />
		<view class="page-bg-deco">
			<view class="deco-blob deco-blob-a"></view>
			<view class="deco-blob deco-blob-b"></view>
		</view>
		<view class="hero-card">
			<view class="hero-glow"></view>
			<view class="hero-inner">
				<view class="hero-icon">
					<text class="hero-icon-text">📋</text>
				</view>
				<text class="hero-title">完善资料</text>
				<text class="hero-desc">首次登录已为你创建账号，请按步骤完善以下信息</text>
			</view>
		</view>

		<view class="progress-bar">
			<view v-for="(step, index) in stepList" :key="step.key" class="progress-node" :class="{ active: currentStepIndex === index, done: currentStepIndex > index }">
				<view v-if="index > 0" class="progress-line" :class="{ fill: currentStepIndex >= index }"></view>
				<view class="progress-circle">
					<text v-if="currentStepIndex > index" class="circle-check">✓</text>
					<text v-else class="circle-num">{{ index + 1 }}</text>
				</view>
				<text class="vus-text-xs progress-label">{{ step.title }}</text>
			</view>
		</view>

		<view class="vus-card step-card">
			<view class="step-badge vus-text-xs">{{ currentStepIndex + 1 }}/{{ stepList.length }}</view>

			<template v-if="currentStep.key === 'avatar'">
				<text class="vus-text-xl vus-font-bold vus-color--brown step-title">设置你的头像</text>
				<text class="vus-text-sm vus-color--gray step-desc">一张清晰的头像能让你的资料更加出彩</text>
				<!-- #ifdef MP-WEIXIN -->
				<button class="avatar-pick-btn" open-type="chooseAvatar" @chooseavatar="handleChooseWechatAvatar">
					<view class="avatar-wrapper">
						<image class="avatar-preview" :src="avatarPreviewUrl" mode="aspectFill"></image>
						<view class="avatar-overlay vus-gradient-primary">
							<text class="avatar-camera-icon">📷</text>
						</view>
					</view>
				</button>
				<!-- #endif -->
				<!-- #ifndef MP-WEIXIN -->
				<view class="avatar-wrapper" @click="chooseLocalAvatar">
					<image class="avatar-preview" :src="avatarPreviewUrl" mode="aspectFill"></image>
					<view class="avatar-overlay vus-gradient-primary">
						<text class="avatar-camera-icon">📷</text>
					</view>
				</view>
				<!-- #endif -->
			</template>

			<template v-else-if="currentStep.key === 'nickname'">
				<text class="vus-text-xl vus-font-bold vus-color--brown step-title">你叫什么名字？</text>
				<text class="vus-text-sm vus-color--gray step-desc">一个好记的名字让朋友更容易找到你</text>
				<view class="vus-box justify-center items-center input-wrapper">
					<text class="input-icon">✏️</text>
					<input v-model="formState.nickname" class="text-input" maxlength="16" placeholder="请输入你的名字" placeholder-style="color:var(--vus-text-placeholder)" type="nickname" />
				</view>
				<text class="vus-text-xs vus-text-placeholder">最多16个字符</text>
			</template>

			<template v-else-if="currentStep.key === 'gender'">
				<text class="vus-text-xl vus-font-bold vus-color--brown step-title">选择性别</text>
				<text class="vus-text-sm vus-color--gray step-desc">这将用于展示你的基本资料</text>
				<view class="gender-grid two-column">
					<view v-for="item in genderOptions" :key="item.value" class="gender-item" :class="{ active: formState.gender === item.value }" @click="formState.gender = item.value">
						<view class="gender-icon-wrap" :class="{ active: formState.gender === item.value }">
							<text class="gender-symbol">{{ item.symbol }}</text>
						</view>
						<text class="vus-text-base vus-font-semibold gender-name">{{ item.label }}</text>
						<view v-if="formState.gender === item.value" class="gender-check vus-gradient-primary">✓</view>
					</view>
				</view>
			</template>

			<template v-else>
				<text class="vus-text-xl vus-font-bold vus-color--brown step-title">你的生日是哪天？</text>
				<text class="vus-text-sm vus-color--gray step-desc">生日将用于年龄计算和时间轴展示</text>
				<HistoryDatePicker
					v-model="formState.birthday"
					:max="todayDate"
					:clearable="false"
					title="选择生日"
					@change="handleChangeBirthday"
				>
					<view class="picker-display" :class="{ filled: formState.birthday }">
						<text class="picker-icon">🎂</text>
						<text class="picker-text">{{ formState.birthday ? formatHistoryDate(formState.birthday) : '点击输入生日日期' }}</text>
					</view>
				</HistoryDatePicker>
			</template>
		</view>

		<view class="footer-bar vus-box vus-gap-base vus-safe-bottom">
			<button v-if="currentStepIndex > 0" class="vus-btn vus-btn-light vus-flex-1" @click="goPrevStep">上一步</button>
			<button class="vus-btn vus-btn-primary vus-flex-1" :loading="submitting" @click="handleNextStep">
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
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import { formatHistoryDate, getTodayHistoryDate } from '@/utils/historyDate'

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
const todayDate = getTodayHistoryDate()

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

function handleChangeBirthday(value) {
	formState.birthday = String(value || '').trim()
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
				maxFileSizeMessage: '头像不能超过5M',
				showResultToast: false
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
/* ===== completeProfile 页面样式 ===== */

.complete-page {
	position: relative;
	min-height: 100vh;
	padding: 40rpx 30rpx 40rpx;
	box-sizing: border-box;
	overflow: hidden;
}

/* 页面背景装饰 */
.page-bg-deco {
	position: fixed;
	inset: 0;
	z-index: 0;
	pointer-events: none;
}

.deco-blob {
	position: absolute;
	border-radius: 50%;
	filter: blur(60rpx);
	opacity: 0.35;
}

.deco-blob-a {
	width: 380rpx;
	height: 380rpx;
	top: -120rpx;
	right: -100rpx;
	background: radial-gradient(circle, rgba(215, 154, 66, 0.45) 0%, rgba(215, 154, 66, 0) 70%);
}

.deco-blob-b {
	width: 320rpx;
	height: 320rpx;
	bottom: 200rpx;
	left: -90rpx;
	background: radial-gradient(circle, rgba(138, 75, 42, 0.18) 0%, rgba(138, 75, 42, 0) 70%);
}

/* ===== Hero 卡片 ===== */
.hero-card {
	position: relative;
	z-index: 1;
	padding: 56rpx 40rpx 44rpx;
	margin-bottom: 40rpx;
	border-radius: 40rpx;
	background:
		linear-gradient(145deg, rgba(255, 250, 244, 0.98) 0%, rgba(253, 242, 226, 0.95) 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	box-shadow: 0 24rpx 56rpx rgba(103, 65, 35, 0.1);
	overflow: hidden;
}

.hero-glow {
	position: absolute;
	top: -60rpx;
	left: 50%;
	transform: translateX(-50%);
	width: 320rpx;
	height: 200rpx;
	background: radial-gradient(ellipse at center, rgba(215, 154, 66, 0.35) 0%, rgba(215, 154, 66, 0) 70%);
	filter: blur(20rpx);
	pointer-events: none;
}

.hero-inner {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: center;
	text-align: center;
}

.hero-icon {
	width: 104rpx;
	height: 104rpx;
	margin-bottom: 22rpx;
	border-radius: 28rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(145deg, rgba(138, 109, 59, 0.14) 0%, rgba(111, 86, 71, 0.08) 100%);
	box-shadow:
		inset 0 2rpx 8rpx rgba(255, 255, 255, 0.6),
		0 12rpx 28rpx rgba(111, 86, 71, 0.12);
}

.hero-icon-text {
	font-size: 48rpx;
	line-height: 1;
}

.hero-title {
	display: block;
	font-size: 44rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	letter-spacing: 4rpx;
	margin-bottom: 12rpx;
}

.hero-desc {
	display: block;
	font-size: 25rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
	max-width: 460rpx;
}

/* ===== 进度条 ===== */
.progress-bar {
	position: relative;
	z-index: 1;
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	padding: 8rpx 8rpx 48rpx;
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
	top: 24rpx;
	right: 50%;
	width: calc(100% - 52rpx);
	height: 4rpx;
	background: var(--vus-border-base);
	border-radius: 2rpx;
	z-index: 0;
}

.progress-line.fill {
	background: linear-gradient(90deg, var(--vus-primary-light), var(--vus-accent));
}

.progress-circle {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: #fff;
	border: 2rpx solid var(--vus-border-base);
	position: relative;
	z-index: 1;
	margin-bottom: 12rpx;
	transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
	box-shadow: 0 4rpx 12rpx rgba(103, 65, 35, 0.06);
}

.progress-node.active .progress-circle {
	background: var(--vus-gradient-primary);
	border-color: transparent;
	box-shadow: 0 10rpx 26rpx rgba(111, 86, 71, 0.35);
	transform: scale(1.15);
}

.progress-node.done .progress-circle {
	background: var(--vus-gradient-light);
	border-color: transparent;
}

.circle-check {
	font-size: 24rpx;
	font-weight: 700;
	color: var(--vus-text-inverse);
}

.circle-num {
	font-size: 24rpx;
	font-weight: 700;
	color: var(--vus-primary);
}

.progress-node.active .circle-num {
	color: var(--vus-text-inverse);
}

.progress-label {
	font-size: 22rpx;
	color: var(--vus-text-light);
	transition: color 0.3s ease;
}

.progress-node.active .progress-label {
	color: var(--vus-text-title);
	font-weight: 700;
}

.progress-node.done .progress-label {
	color: var(--vus-primary);
}

/* ===== 步骤卡片 ===== */
.step-card {
	position: relative;
	z-index: 1;
	padding: 48rpx 36rpx 44rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	text-align: center;
	margin-bottom: 32rpx;
	border-radius: 36rpx;
	background: linear-gradient(160deg, rgba(255, 253, 248, 0.98) 0%, rgba(252, 245, 232, 0.96) 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-shadow: 0 18rpx 48rpx rgba(103, 65, 35, 0.08);
}

.step-badge {
	position: absolute;
	top: 24rpx;
	right: 28rpx;
	font-size: 22rpx;
	color: var(--vus-accent);
	background: rgba(138, 75, 42, 0.08);
	padding: 8rpx 22rpx;
	border-radius: var(--vus-radius-round);
	font-weight: 600;
	letter-spacing: 1rpx;
}

.step-title {
	display: block;
	font-size: 40rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	margin: 16rpx 0 14rpx;
	letter-spacing: 1rpx;
}

.step-desc {
	display: block;
	font-size: 25rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
	margin-bottom: 40rpx;
	max-width: 480rpx;
}

/* ===== 头像选择 ===== */
.avatar-pick-btn {
	background: transparent;
	border: none;
	padding: 0;
	margin: 0;
	line-height: 1;
}

.avatar-pick-btn::after {
	border: none;
}

.avatar-wrapper {
	position: relative;
	margin-bottom: 16rpx;
}

.avatar-preview {
	width: 220rpx;
	height: 220rpx;
	border-radius: 50%;
	border: 8rpx solid #fff;
	box-shadow:
		0 0 0 4rpx var(--vus-border-active),
		0 16rpx 40rpx rgba(103, 65, 35, 0.18);
}

.avatar-overlay {
	position: absolute;
	bottom: 8rpx;
	right: 8rpx;
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 8rpx 20rpx rgba(111, 86, 71, 0.35);
	border: 4rpx solid #fff;
}

.avatar-camera-icon {
	font-size: 28rpx;
	line-height: 1;
}

/* ===== 输入框 ===== */
.input-wrapper {
	width: 100%;
	height: 104rpx;
	background: rgba(255, 255, 255, 0.7);
	border-radius: 24rpx;
	border: 2rpx solid var(--vus-border-base);
	padding: 0 28rpx;
	margin-bottom: 14rpx;
	display: flex;
	align-items: center;
	gap: 16rpx;
	box-sizing: border-box;
	transition: all 0.25s ease;
}

.input-icon {
	font-size: 34rpx;
	flex-shrink: 0;
}

.text-input {
	flex: 1;
	height: 104rpx;
	font-size: 32rpx;
	color: var(--vus-text-body);
	text-align: center;
	letter-spacing: 1rpx;
}

/* ===== 日期选择器 ===== */
.picker-display {
	width: 100%;
	height: 104rpx;
	padding: 0 28rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.7);
	border: 2rpx solid var(--vus-border-base);
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 16rpx;
	box-sizing: border-box;
	transition: all 0.25s ease;
}

.picker-display.filled {
	border-color: var(--vus-primary);
	background: rgba(138, 109, 59, 0.06);
	box-shadow: 0 0 0 6rpx rgba(138, 109, 59, 0.06);
}

.picker-icon {
	font-size: 34rpx;
}

.picker-text {
	font-size: 30rpx;
	color: var(--vus-text-placeholder);
	letter-spacing: 1rpx;
}

.picker-display.filled .picker-text {
	color: var(--vus-text-body);
	font-weight: 600;
}

/* ===== 性别选择 ===== */
.gender-grid {
	width: 100%;
	display: grid;
	gap: 24rpx;
	margin-bottom: 8rpx;
}

.gender-grid.two-column {
	grid-template-columns: repeat(2, minmax(0, 1fr));
}

.gender-item {
	padding: 40rpx 16rpx;
	border-radius: 28rpx;
	background: rgba(255, 255, 255, 0.6);
	border: 2rpx solid var(--vus-border-light);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 18rpx;
	position: relative;
	transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.gender-item.active {
	background: linear-gradient(145deg, rgba(138, 109, 59, 0.1) 0%, rgba(111, 86, 71, 0.06) 100%);
	border-color: var(--vus-primary);
	box-shadow: 0 12rpx 32rpx rgba(111, 86, 71, 0.18);
	transform: translateY(-4rpx);
}

.gender-icon-wrap {
	width: 88rpx;
	height: 88rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.06);
	display: flex;
	align-items: center;
	justify-content: center;
	transition: all 0.3s ease;
}

.gender-icon-wrap.active {
	background: linear-gradient(145deg, rgba(215, 154, 66, 0.22) 0%, rgba(138, 109, 59, 0.14) 100%);
	box-shadow: 0 8rpx 20rpx rgba(215, 154, 66, 0.2);
}

.gender-symbol {
	font-size: 44rpx;
	font-weight: 700;
	color: var(--vus-text-muted);
	transition: color 0.3s ease;
}

.gender-icon-wrap.active .gender-symbol {
	color: var(--vus-primary-dark);
}

.gender-name {
	font-size: 28rpx;
	color: var(--vus-text-secondary);
	transition: color 0.3s ease;
	font-weight: 500;
}

.gender-item.active .gender-name {
	color: var(--vus-text-title);
	font-weight: 700;
}

.gender-check {
	position: absolute;
	top: 18rpx;
	right: 22rpx;
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: var(--vus-gradient-primary);
	color: var(--vus-text-inverse);
	font-size: 22rpx;
	font-weight: 700;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 6rpx 14rpx rgba(111, 86, 71, 0.3);
}

/* ===== 底部按钮栏 ===== */
.footer-bar {
	position: relative;
	z-index: 1;
	padding-bottom: calc(env(safe-area-inset-bottom) + 16rpx);
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.complete-page {
		max-width: 720px;
		margin: 0 auto;
		padding: 32px;
		box-sizing: border-box;
	}

	.hero-card {
		padding: 32px 32px 28px;
		margin-bottom: 24px;
		border-radius: 20px;
	}

	.hero-icon {
		width: 64px;
		height: 64px;
		border-radius: 16px;
	}

	.hero-icon-text {
		font-size: 28px;
	}

	.hero-title {
		font-size: 26px;
	}

	.hero-desc,
	.step-desc {
		font-size: 14px;
		max-width: 100%;
	}

	.progress-bar {
		padding: 8px 0 32px;
	}

	.progress-circle {
		width: 32px;
		height: 32px;
	}

	.progress-line {
		top: 15px;
		width: calc(100% - 32px);
		height: 2px;
	}

	.step-card {
		padding: 32px 24px 28px;
		border-radius: 18px;
	}

	.step-title {
		font-size: 20px;
	}

	.input-wrapper,
	.picker-display {
		height: 48px;
		padding: 0 16px;
	}

	.text-input {
		height: 48px;
		font-size: 15px;
	}

	.picker-text {
		font-size: 15px;
	}

	.avatar-preview {
		width: 140px;
		height: 140px;
		border-width: 6px;
	}

	.gender-grid {
		gap: 16px;
	}

	.gender-grid.two-column {
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
	}

	.gender-item {
		padding: 24px 16px;
		border-radius: 16px;
	}

	.gender-icon-wrap {
		width: 56px;
		height: 56px;
	}

	.gender-symbol {
		font-size: 28px;
	}

	.footer-bar {
		max-width: 720px;
		margin: 0 auto;
		left: 0;
		right: 0;
		padding-bottom: 16px;
	}
}
/* #endif */
</style>
