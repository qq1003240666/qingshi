<template>
	<view class="menu-buttons-group privacy-group">
		<!-- 顶部说明卡片 -->
		<view class="privacy-hero-card">
			<!-- <text class="privacy-hero-eyebrow">族谱隐私设置</text> -->
			<text class="privacy-hero-title">族谱隐私设置</text>
			<text class="privacy-hero-desc">隐私设置会影响其他亲属是否可以通过族谱页找到此人和通过族谱页查看此人的生涯内容</text>
		</view>

		<!-- 血缘关系可见范围 -->
		<view class="privacy-panel">
			<view class="privacy-panel-head">
				<text class="privacy-panel-title">血缘关系可见范围</text>
				<uni-icons type="help" size="18" color="var(--vus-primary)" @click="openHelp('visible')" />
			</view>
			<picker mode="selector" :range="canViewLevelLabels" :value="selectedCanViewLevel" :disabled="privacySettingLoading" @change="$emit('submit-visible-level', Number($event.detail.value || 0))">
				<view class="setting-switch-item setting-select-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
					<view class="setting-switch-label-wrap">
						<text class="setting-switch-label">血缘关系可见级别</text>
					</view>
					<view class="setting-select-value-wrap">
						<text class="setting-select-value">{{ visibleLevelDisplay }}</text>
					</view>
				</view>
			</picker>
		</view>

		<!-- 生涯权限 -->
		<view class="privacy-panel">
			<view class="privacy-panel-head">
				<text class="privacy-panel-title">生涯权限</text>
				<uni-icons type="help" size="18" color="var(--vus-primary)" @click="openHelp('career')" />
				<text v-if="privacySettingLoading" class="privacy-loading-text">加载中...</text>
			</view>
			<view class="setting-switch-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
				<view class="setting-switch-label-wrap">
					<text class="setting-switch-label">亲属可查看生涯</text>
				</view>
				<view class="switch-wrap">
					<switch class="small-switch" :checked="selectedCareerVisible" :disabled="privacySettingLoading" @change="$emit('submit-career-visible', !!$event.detail.value)"></switch>
				</view>
			</view>

			<!-- 生涯分享模式选择（仅当开启生涯可见时显示） -->
			<template v-if="selectedCareerVisible">
				<view class="share-mode-toggle">
					<view
						class="share-mode-btn"
						:class="{ active: careerShareMode === 'all' }"
						@click="handleSelectMode('all')"
					>
						<text class="share-mode-btn-text">所有生涯</text>
					</view>
					<view
						class="share-mode-btn"
						:class="{ active: careerShareMode === 'selected' }"
						@click="handleSelectMode('selected')"
					>
						<text class="share-mode-btn-text">指定分享</text>
					</view>
				</view>

				<!-- 已选分享信息（仅当指定分享模式时显示） -->
				<view v-if="careerShareMode === 'selected' && selectedCareerShareTitle" class="selected-share-row">
					<view class="selected-share-info">
						<text class="selected-share-label">已选分享</text>
						<text class="selected-share-title">{{ selectedCareerShareTitle }}</text>
					</view>
					<view class="selected-share-change" @click="$emit('open-career-share-picker')">更换</view>
				</view>
			</template>
		</view>

		<!-- 说明弹窗 -->
		<uni-popup ref="helpPopup" type="center" :mask-click="true">
			<view class="help-modal">
				<text class="help-modal-title">{{ helpTitle }}</text>
				<view class="help-modal-body">
					<text v-for="(line, idx) in helpLines" :key="idx" class="help-modal-line">{{ line }}</text>
				</view>
				<view class="help-modal-close" @click="closeHelp">知道了</view>
			</view>
		</uni-popup>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
	privacySettingLoading: { type: Boolean, default: false },
	selectedCareerVisible: { type: Boolean, default: true },
	selectedCanViewLevel: { type: Number, default: 5 },
	canViewLevelLabels: { type: Array, default: () => [] },
	careerShareMode: { type: String, default: 'all' },
	selectedCareerShareTitle: { type: String, default: '' },
	userinfo: { type: Object, default: () => ({}) },
	cardInfo: { type: Object, default: () => ({}) },
})

const emit = defineEmits([
	'submit-career-visible',
	'submit-visible-level',
	'submit-career-share-mode',
	'open-career-share-picker',
])

const helpPopup = ref(null)
const helpTitle = ref('')
const helpLines = ref([])

const helpContents = {
	visible: {
		title: '血缘关系可见范围',
		lines: [
			'0 只有直系可见：仅父母、子女、兄弟姐妹（含配偶）可查看该成员的族谱信息。',
			'1 亲兄弟可见：在上述基础上，亲兄弟姐妹也可查看。',
			'2 叔婶可见：在上述基础上，叔伯、姑、姨、舅也可查看。',
			'3 堂表兄弟可见：在上述基础上，堂兄弟姐妹、表兄弟姐妹也可查看。',
			'4 子侄可见：在上述基础上，侄子、侄女、外甥、外甥女也可查看。',
			'99 所有人可见：族谱中符合权限的所有亲属都可以查看。',
		],
	},
	career: {
		title: '生涯权限',
		lines: [
			'关闭后，族谱中的其他亲属将无法查看该成员的生涯记录。',
			'开启后，可选择"所有生涯"让亲属查看全部生涯事件，或选择"指定分享"仅允许查看你选择的生涯分享内容。',
		],
	},
}

function openHelp(type) {
	const content = helpContents[type]
	if (!content) return
	helpTitle.value = content.title
	helpLines.value = content.lines
	helpPopup.value?.open()
}

function closeHelp() {
	helpPopup.value?.close()
}

function handleSelectMode(mode) {
	if (props.privacySettingLoading) return
	emit('submit-career-share-mode', mode)
}

const canViewLevelValueMap = computed(() => {
	const map = {}
	const labelList = Array.isArray(props.canViewLevelLabels) ? props.canViewLevelLabels : []
	labelList.forEach((label, index) => {
		const text = String(label || '').trim()
		const matched = text.match(/^(-?\d+)/)
		map[index] = matched ? String(matched[1]) : text
	})
	return map
})

const visibleLevelDisplay = computed(() => {
	const selectedIndex = Number(props.selectedCanViewLevel)
	if (Number.isInteger(selectedIndex) && Object.prototype.hasOwnProperty.call(canViewLevelValueMap.value, selectedIndex)) {
		return String(canViewLevelValueMap.value[selectedIndex])
	}
	const userPrivacySetting = props.userinfo?.privacy_setting && typeof props.userinfo.privacy_setting === 'object'
		? props.userinfo.privacy_setting
		: null
	if (userPrivacySetting && userPrivacySetting.visible_level !== undefined && userPrivacySetting.visible_level !== null && userPrivacySetting.visible_level !== '') {
		return String(userPrivacySetting.visible_level)
	}
	const cardPrivacySetting = props.cardInfo?.privacy_setting && typeof props.cardInfo.privacy_setting === 'object'
		? props.cardInfo.privacy_setting
		: null
	if (cardPrivacySetting && cardPrivacySetting.visible_level !== undefined && cardPrivacySetting.visible_level !== null && cardPrivacySetting.visible_level !== '') {
		return String(cardPrivacySetting.visible_level)
	}
	return '99'
})
</script>

<style scoped>
.menu-buttons-group {
	margin-top: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.privacy-group {
	gap: 16rpx;
}

.privacy-hero-card {
	padding: 22rpx 20rpx;
	border-radius: 24rpx;
	background: linear-gradient(135deg, rgba(125, 79, 48, 0.95) 0%, rgba(92, 53, 29, 0.98) 100%);
	box-shadow: 0 18rpx 36rpx rgba(74, 43, 24, 0.18);
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.privacy-hero-eyebrow {
	font-size: 20rpx;
	letter-spacing: 2rpx;
	color: rgba(255, 241, 221, 0.72);
}

.privacy-hero-title {
	font-size: 30rpx;
	font-weight: 700;
	line-height: 1.45;
	color: #fff7ed;
}

.privacy-hero-desc {
	font-size: 21rpx;
	line-height: 1.7;
	color: rgba(255, 241, 221, 0.86);
}

.privacy-panel {
	padding: 18rpx;
	border-radius: 22rpx;
	background: rgba(255, 252, 246, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.5);
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.privacy-panel-head {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.privacy-panel-title {
	font-size: 24rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.privacy-loading-text {
	font-size: 20rpx;
	color: var(--vus-primary);
	margin-left: auto;
}

.setting-switch-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 18rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.05);
	border: 2rpx solid rgba(138, 109, 59, 0.06);
}

.setting-switch-label {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
}

.setting-switch-label-wrap {
	flex: 1;
	min-width: 0;
	padding-right: 12rpx;
}

.privacy-setting-item {
	background: linear-gradient(180deg, rgba(255, 249, 241, 0.96) 0%, rgba(248, 239, 228, 0.92) 100%);
	border-color: rgba(138, 109, 59, 0.1);
}

.setting-item-disabled {
	opacity: 0.6;
}

.setting-select-item {
	align-items: center;
}

.setting-select-value-wrap {
	display: flex;
	align-items: center;
	flex-shrink: 0;
	padding-left: 8rpx;
}

.setting-select-value {
	display: inline-flex;
	align-items: center;
	font-size: 22rpx;
	font-weight: 600;
	color: var(--vus-accent);
	text-align: right;
	line-height: 1;
}

/* 分享模式切换按钮 */
.share-mode-toggle {
	display: flex;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
	padding: 6rpx;
}

.share-mode-btn {
	flex: 1;
	text-align: center;
	padding: 14rpx 12rpx;
	border-radius: 12rpx;
}

.share-mode-btn.active {
	background: rgba(138, 75, 42, 0.85);
}

.share-mode-btn-text {
	font-size: 22rpx;
	font-weight: 600;
	color: #8b6b4e;
}

.share-mode-btn.active .share-mode-btn-text {
	color: var(--qs-panel);
}

/* 已选分享 */
.selected-share-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
	padding: 14rpx 18rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
}

.selected-share-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.selected-share-label {
	font-size: 18rpx;
	color: var(--vus-primary);
}

.selected-share-title {
	font-size: 22rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
	word-break: break-all;
}

.selected-share-change {
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.12);
	font-size: 20rpx;
	color: var(--vus-accent);
	flex-shrink: 0;
}

/* 说明弹窗 */
.help-modal {
	width: 560rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: var(--vus-text-inverse);
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.help-modal-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5b3a21;
}

.help-modal-body {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.help-modal-line {
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.help-modal-close {
	align-self: center;
	padding: 14rpx 48rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.1);
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-accent);
}

.small-switch {
	transform: scale(0.5);
}

.switch-wrap {
	width: 64rpx;
	height: 42rpx;
	flex-shrink: 0;
	display: flex;
	align-items: center;
	justify-content: center;
}

.help-modal { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.help-modal { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
