<template>
	<view v-if="visible" class="privacy-popup-overlay" @click="$emit('close')">
		<view class="privacy-popup-dialog" @click.stop>
			<view class="privacy-popup-header">
				<text class="privacy-popup-title">族谱隐私设置</text>
				<view class="privacy-popup-close" @click="$emit('close')">
					<uni-icons type="close" size="20" color="var(--vus-primary)"></uni-icons>
				</view>
			</view>
			<scroll-view class="privacy-popup-body" scroll-y="true">
				<!-- 族谱关系可见范围 -->
				<view class="privacy-panel">
					<view class="privacy-panel-head">
						<text class="privacy-panel-title">族谱关系可见范围</text>
						<view class="privacy-help-btn" @click.stop="showLevelHelp = true">
							<uni-icons type="help-filled" size="18" color="#b0916a"></uni-icons>
						</view>
						<text v-if="privacySettingLoading" class="privacy-loading-text">加载中...</text>
					</view>
					<view class="privacy-level-row">
						<view class="privacy-level-main">
							<text class="privacy-item-title">血缘关系可见范围</text>
							<text class="privacy-item-desc">在族谱关系树中，其他成员最多能看到你多少层血缘关系</text>
						</view>
						<picker
							class="privacy-level-picker"
							:range="canViewLevelLabels"
							:value="selectedCanViewLevel"
							:disabled="privacySettingLoading"
							@change="(e) => $emit('submit-visible-level', Number(e.detail.value || 0))"
						>
							<view class="privacy-level-picker-value">
								<text>{{ canViewLevelLabels[selectedCanViewLevel] || '所有人' }}</text>
							</view>
						</picker>
					</view>
				</view>

				<!-- 个人信息权限 -->
				<view class="privacy-panel">
					<view class="privacy-panel-head">
						<text class="privacy-panel-title">个人信息权限</text>
						<view class="privacy-help-btn" @click.stop="showUserinfoHelp = true">
							<uni-icons type="help-filled" size="18" color="#b0916a"></uni-icons>
						</view>
					</view>
					<view class="privacy-item">
						<view class="privacy-item-main">
							<text class="privacy-item-title">族谱成员可查看个人信息</text>
							<text class="privacy-item-desc">其他族谱成员在族谱中可查看你的个人信息</text>
						</view>
						<switch
							class="privacy-switch"
							:checked="privacySetting.member_show_userinfo"
							:disabled="privacySettingLoading"
							@change="(e) => $emit('submit-scope', { scope: 'member_show_userinfo', value: !!e.detail.value })"
						></switch>
					</view>
				</view>

				<!-- 生涯权限 -->
				<view class="privacy-panel">
					<view class="privacy-panel-head">
						<text class="privacy-panel-title">生涯权限</text>
						<view class="privacy-help-btn" @click.stop="showCareerHelp = true">
							<uni-icons type="help-filled" size="18" color="#b0916a"></uni-icons>
						</view>
					</view>
					<view class="privacy-item">
						<view class="privacy-item-main">
							<text class="privacy-item-title">族谱成员可查看生涯</text>
							<text class="privacy-item-desc">其他族谱成员在族谱中可查看你的生涯</text>
						</view>
						<switch
							class="privacy-switch"
							:checked="privacySetting.member_show_career"
							:disabled="privacySettingLoading"
							@change="(e) => $emit('submit-scope', { scope: 'member_show_career', value: !!e.detail.value })"
						></switch>
					</view>

					<!-- 生涯跳转方式：任一生涯可见开启时可选 -->
					<template v-if="careerVisible">
						<view class="share-mode-toggle">
							<view
								class="share-mode-btn"
								:class="{ active: privacySetting.default_career }"
								@click="handleSelectMode('all')"
							>
								<text class="share-mode-btn-text">全部生涯</text>
							</view>
							<view
								class="share-mode-btn"
								:class="{ active: !privacySetting.default_career }"
								@click="handleSelectMode('selected')"
							>
								<text class="share-mode-btn-text">指定分享</text>
							</view>
						</view>

						<!-- 已选分享信息（仅指定分享模式时显示） -->
						<view v-if="!privacySetting.default_career" class="selected-share-row">
							<view class="selected-share-info">
								<text class="selected-share-label">已选分享</text>
								<text class="selected-share-title">{{ selectedCareerShareTitle || privacySetting.share_id || '未选择' }}</text>
							</view>
							<view class="selected-share-change" @click="$emit('open-career-share-picker')">更换</view>
						</view>
					</template>
				</view>

				<view class="privacy-tip">
					<text>你的管理员不受以上限制，始终可查看你的信息与生涯</text>
				</view>
			</scroll-view>
		</view>

		<!-- 帮助说明弹窗 -->
		<view v-if="showLevelHelp || showUserinfoHelp || showCareerHelp" class="privacy-help-mask" @click="closeHelp">
			<view class="privacy-help-dialog" @click.stop>
				<view class="privacy-help-header">
					<text class="privacy-help-title">{{ helpTitle }}</text>
					<view class="privacy-help-close" @click="closeHelp">
						<uni-icons type="close" size="18" color="var(--vus-primary)"></uni-icons>
					</view>
				</view>
				<scroll-view class="privacy-help-body" scroll-y="true">
					<template v-if="showLevelHelp">
						<view v-for="(item, index) in visibleLevelHelpList" :key="index" class="privacy-help-row">
							<text class="privacy-help-level">{{ item.level }}</text>
							<text class="privacy-help-text">{{ item.text }}</text>
						</view>
					</template>
					<template v-else-if="showUserinfoHelp">
						<view v-for="(item, index) in userinfoHelpList" :key="index" class="privacy-help-row">
							<text class="privacy-help-text">{{ item }}</text>
						</view>
					</template>
					<template v-else>
						<view v-for="(item, index) in careerHelpList" :key="index" class="privacy-help-row">
							<text class="privacy-help-text">{{ item }}</text>
						</view>
					</template>
				</scroll-view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
	visible: { type: Boolean, default: false },
	privacySettingLoading: { type: Boolean, default: false },
	// family_uid_collation_layer.privacy_setting 全量字段
	privacySetting: {
		type: Object,
		default: () => ({
			member_show_userinfo: true,
			member_show_career: true,
			default_career: true,
			share_id: '',
			visible_level: 99,
		}),
	},
	selectedCanViewLevel: { type: Number, default: 5 },
	canViewLevelLabels: { type: Array, default: () => [] },
	selectedCareerShareTitle: { type: String, default: '' },
})

const emit = defineEmits(['close', 'submit-scope', 'submit-visible-level', 'submit-career-share-mode', 'open-career-share-picker'])

// 生涯可见开关打开时，才展示生涯跳转方式选择（族谱无访客维度）
const careerVisible = computed(() => Boolean(props.privacySetting?.member_show_career))

function handleSelectMode(mode) {
	if (props.privacySettingLoading) return
	emit('submit-career-share-mode', mode)
}

// ── 帮助说明 ──────────────────────────────────────────────────────────
const showLevelHelp = ref(false)
const showUserinfoHelp = ref(false)
const showCareerHelp = ref(false)

const helpTitle = computed(() => {
	if (showLevelHelp.value) return '血缘关系可见范围说明'
	if (showUserinfoHelp.value) return '个人信息权限说明'
	return '生涯权限说明'
})

const visibleLevelHelpList = [
	{ level: '只直系', text: '其他成员只能看到你的直系亲属（父母、配偶、子女）' },
	{ level: '亲兄弟', text: '可以看到直系亲属 + 亲兄弟姐妹' },
	{ level: '叔婶', text: '可以看到以上 + 叔伯姑舅姨及其配偶' },
	{ level: '堂表兄弟', text: '可以看到以上 + 堂表兄弟姐妹' },
	{ level: '子侄', text: '可以看到以上 + 子侄晚辈' },
	{ level: '所有人', text: '不限制可见范围' },
]

const userinfoHelpList = [
	'族谱成员：与你在族谱关系树中连通（有血缘/婚姻关系）的人。',
	'关闭后，其他族谱成员在族谱中点击「查看此人信息」将被拒绝。',
]

const careerHelpList = [
	'族谱成员：与你在族谱关系树中连通（有血缘/婚姻关系）的人。',
	'开关开启时，可选择生涯跳转方式：全部生涯或指定分享页。',
	'关闭后，其他族谱成员在族谱中点击「查看此人生涯」将被拒绝。',
]

function closeHelp() {
	showLevelHelp.value = false
	showUserinfoHelp.value = false
	showCareerHelp.value = false
}
</script>

<style scoped>
.privacy-popup-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 60;
	padding: 32rpx;
	box-sizing: border-box;
}

.privacy-popup-dialog {
	width: 100%;
	max-width: 640rpx;
	max-height: 85vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-text-inverse) 0%, #f7efe2 100%);
	box-shadow: 0 24rpx 60rpx rgba(39, 25, 17, 0.28);
	display: flex;
	flex-direction: column;
	overflow: hidden;
	animation: privacyPopupIn 0.24s ease;
}

@keyframes privacyPopupIn {
	from {
		opacity: 0;
		transform: translateY(24rpx) scale(0.96);
	}
	to {
		opacity: 1;
		transform: translateY(0) scale(1);
	}
}

.privacy-popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 24rpx 28rpx 18rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
}

.privacy-popup-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.privacy-popup-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.08);
	flex-shrink: 0;
}

.privacy-popup-body {
	flex: 1;
	padding: 18rpx 24rpx 28rpx;
	overflow: hidden;
}

.privacy-panel {
	padding: 18rpx;
	border-radius: 22rpx;
	background: rgba(255, 252, 246, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	margin-bottom: 18rpx;
}

.privacy-panel-head {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding-bottom: 6rpx;
}

.privacy-panel-title {
	font-size: 24rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.privacy-help-btn {
	width: 40rpx;
	height: 40rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.privacy-loading-text {
	font-size: 20rpx;
	color: var(--vus-primary);
	margin-left: auto;
}

.privacy-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
	padding: 16rpx 0;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.08);
}

.privacy-item:last-of-type {
	border-bottom: none;
}

.privacy-item-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.privacy-item-title {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
}

.privacy-item-desc {
	font-size: 20rpx;
	color: var(--vus-primary);
}

.privacy-switch {
	transform: scale(0.8);
	flex-shrink: 0;
}

/* 血缘可见范围 picker */
.privacy-level-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
	padding: 12rpx 0 4rpx;
}

.privacy-level-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.privacy-level-picker {
	flex-shrink: 0;
}

.privacy-level-picker-value {
	padding: 10rpx 24rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.1);
	font-size: 24rpx;
	color: var(--vus-primary-dark);
	font-weight: 600;
}

/* 分享模式切换按钮（与组织隐私弹窗一致） */
.share-mode-toggle {
	display: flex;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
	padding: 6rpx;
	margin-top: 10rpx;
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
	margin-top: 10rpx;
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

.privacy-tip {
	margin-top: 4rpx;
	font-size: 20rpx;
	color: #b0a89c;
}

/* 帮助弹窗 */
.privacy-help-mask {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.5);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 70;
	padding: 32rpx;
	box-sizing: border-box;
}

.privacy-help-dialog {
	width: 100%;
	max-width: 620rpx;
	max-height: 70vh;
	border-radius: 28rpx;
	background: var(--vus-text-inverse);
	box-shadow: 0 24rpx 60rpx rgba(39, 25, 17, 0.32);
	padding: 28rpx;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.privacy-help-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.privacy-help-title {
	font-size: 26rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.privacy-help-close {
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.08);
	flex-shrink: 0;
}

.privacy-help-body {
	max-height: 52vh;
}

.privacy-help-row {
	display: flex;
	gap: 12rpx;
	align-items: flex-start;
	margin-bottom: 16rpx;
}

.privacy-help-row:last-child {
	margin-bottom: 0;
}

.privacy-help-level {
	min-width: 120rpx;
	font-size: 22rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	flex-shrink: 0;
}

.privacy-help-text {
	font-size: 22rpx;
	color: #8b6b4e;
	line-height: 1.6;
	flex: 1;
}

.privacy-popup-dialog, .privacy-help-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.privacy-popup-title, .privacy-help-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.privacy-popup-body { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.privacy-popup-dialog, .privacy-help-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.privacy-popup-title, .privacy-help-title { font-size: 17px; }
	.privacy-popup-body { padding: 12px 16px; }
}
</style>
