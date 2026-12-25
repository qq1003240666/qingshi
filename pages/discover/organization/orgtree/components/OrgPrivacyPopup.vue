<template>
	<view v-if="visible" class="org-privacy-overlay" @click="$emit('close')">
		<view class="org-privacy-dialog" @click.stop>
			<view class="org-privacy-header">
				<text class="org-privacy-title">组织隐私设置</text>
				<view class="org-privacy-close" @click="$emit('close')">
					<uni-icons type="close" size="20" color="var(--vus-primary)"></uni-icons>
				</view>
			</view>
			<scroll-view class="org-privacy-body" scroll-y="true">
				<!-- 个人信息权限 -->
				<view class="org-privacy-panel">
					<view class="org-privacy-panel-head">
						<text class="org-privacy-panel-title">个人信息权限</text>
					</view>
					<view class="org-privacy-item">
						<view class="org-privacy-item-main">
							<text class="org-privacy-item-title">访客可查看个人信息</text>
							<text class="org-privacy-item-desc">非组织成员在组织树中可查看该成员个人信息</text>
						</view>
						<switch
							class="org-privacy-switch"
							:checked="privacySetting.guest_show_userinfo"
							:disabled="loading"
							@change="(e) => $emit('submit-scope', { scope: 'guest_show_userinfo', value: !!e.detail.value })"
						></switch>
					</view>
					<view class="org-privacy-item">
						<view class="org-privacy-item-main">
							<text class="org-privacy-item-title">组织成员可查看个人信息</text>
							<text class="org-privacy-item-desc">组织内其他成员在组织树中可查看该成员个人信息</text>
						</view>
						<switch
							class="org-privacy-switch"
							:checked="privacySetting.member_show_userinfo"
							:disabled="loading"
							@change="(e) => $emit('submit-scope', { scope: 'member_show_userinfo', value: !!e.detail.value })"
						></switch>
					</view>
				</view>

				<!-- 生涯权限 -->
				<view class="org-privacy-panel">
					<view class="org-privacy-panel-head">
						<text class="org-privacy-panel-title">生涯权限</text>
						<text v-if="loading" class="org-privacy-loading-text">加载中...</text>
					</view>
					<view class="org-privacy-item">
						<view class="org-privacy-item-main">
							<text class="org-privacy-item-title">访客可查看生涯</text>
							<text class="org-privacy-item-desc">非组织成员在组织树中可查看该成员生涯</text>
						</view>
						<switch
							class="org-privacy-switch"
							:checked="privacySetting.guest_show_career"
							:disabled="loading"
							@change="(e) => $emit('submit-scope', { scope: 'guest_show_career', value: !!e.detail.value })"
						></switch>
					</view>
					<view class="org-privacy-item">
						<view class="org-privacy-item-main">
							<text class="org-privacy-item-title">组织成员可查看生涯</text>
							<text class="org-privacy-item-desc">组织内其他成员在组织树中可查看该成员生涯</text>
						</view>
						<switch
							class="org-privacy-switch"
							:checked="privacySetting.member_show_career"
							:disabled="loading"
							@change="(e) => $emit('submit-scope', { scope: 'member_show_career', value: !!e.detail.value })"
						></switch>
					</view>

					<!-- 生涯跳转方式：任一生涯可见开启时可选（对齐族谱 全部生涯 / 指定分享） -->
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
								<text class="selected-share-title">{{ shareTitle || privacySetting.share_id || '未选择' }}</text>
							</view>
							<view class="selected-share-change" @click="$emit('open-share-picker')">更换</view>
						</view>
					</template>
				</view>

				<view class="org-privacy-tip">
					<text>该成员的管理员不受以上限制，始终可查看其信息与生涯</text>
				</view>
			</scroll-view>
		</view>
	</view>
</template>

<script setup>
	import { computed } from 'vue'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		loading: { type: Boolean, default: false },
		// org_uid_collation_layer.privacy_setting 全量字段
		privacySetting: {
			type: Object,
			default: () => ({
				guest_show_userinfo: true,
				member_show_userinfo: true,
				guest_show_career: true,
				member_show_career: true,
				default_career: true,
				passwd: '',
				share_id: '',
			}),
		},
		// 已选指定分享标题（由父组件根据 share_id 从分享列表解析）
		shareTitle: { type: String, default: '' },
	})

	const emit = defineEmits(['close', 'submit-scope', 'submit-share-mode', 'open-share-picker'])

	// 任一生涯可见开关打开时，才展示生涯跳转方式选择
	const careerVisible = computed(() => Boolean(props.privacySetting?.guest_show_career) || Boolean(props.privacySetting?.member_show_career))

	function handleSelectMode(mode) {
		if (props.loading) return
		emit('submit-share-mode', mode)
	}
</script>

<style scoped>
.org-privacy-overlay {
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

.org-privacy-dialog {
	width: 100%;
	max-width: 640rpx;
	max-height: 85vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-text-inverse) 0%, #f7efe2 100%);
	box-shadow: 0 24rpx 60rpx rgba(39, 25, 17, 0.28);
	display: flex;
	flex-direction: column;
	overflow: hidden;
	animation: orgPrivacyIn 0.24s ease;
}

@keyframes orgPrivacyIn {
	from {
		opacity: 0;
		transform: translateY(24rpx) scale(0.96);
	}
	to {
		opacity: 1;
		transform: translateY(0) scale(1);
	}
}

.org-privacy-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 24rpx 28rpx 18rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.org-privacy-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.org-privacy-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.08);
	flex-shrink: 0;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.org-privacy-body {
	flex: 1;
	padding: 18rpx 24rpx 28rpx;
	overflow: hidden;
}

.org-privacy-panel {
	padding: 18rpx;
	border-radius: 22rpx;
	background: rgba(255, 252, 246, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	margin-bottom: 18rpx;
}

.org-privacy-panel-head {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding-bottom: 6rpx;
}

.org-privacy-panel-title {
	font-size: 24rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.org-privacy-loading-text {
	font-size: 20rpx;
	color: var(--vus-primary);
	margin-left: auto;
}

.org-privacy-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
	padding: 16rpx 0;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.08);
}

.org-privacy-item:last-of-type {
	border-bottom: none;
}

.org-privacy-item-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.org-privacy-item-title {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
}

.org-privacy-item-desc {
	font-size: 20rpx;
	color: var(--vus-primary);
}

.org-privacy-switch {
	transform: scale(0.8);
	flex-shrink: 0;
}

/* 分享模式切换按钮（对齐族谱 PrivacyMenu） */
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

.org-privacy-tip {
	margin-top: 4rpx;
	font-size: 20rpx;
	color: #b0a89c;
}

.org-privacy-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.org-privacy-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.org-privacy-body { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.org-privacy-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.org-privacy-title { font-size: 17px; }
	.org-privacy-body { padding: 12px 16px; }
}
</style>
