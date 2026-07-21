<template>
	<view>
		<view v-if="pendingUpload.visible" class="pending-config-panel qs-panel">
			<view class="pending-config-section">
				<view class="slider-title-row">
					<text class="pending-config-title">显示大小</text>
					<text class="slider-value">{{ pendingUpload.width }}px</text>
				</view>
				<slider class="width-slider" :value="pendingUpload.width" :min="minUploadImageWidth" :max="maxUploadImageWidth" :step="10" @changing="onPendingWidthChange" @change="onPendingWidthChange" @touchstart.stop @mousedown.stop />
			</view>

			<view class="pending-config-section">
				<text class="pending-config-title">关联设置</text>
				<view class="relation-option-list">
					<view class="relation-option-item" :class="{ active: pendingUpload.linkCareer && pendingUpload.relatedOwnerType !== 'organization' }" @click="onOpenCareerPicker">
						<text class="relation-option-text">关联人物生涯</text>
						<uni-icons v-if="pendingUpload.linkCareer && pendingUpload.relatedOwnerType !== 'organization'" type="checkmarkempty" size="18" color="#16a34a"></uni-icons>
					</view>
					<view class="relation-option-item" :class="{ active: pendingUpload.linkExperience && pendingUpload.relatedOwnerType !== 'organization' }" @click="onOpenExperiencePicker">
						<text class="relation-option-text">关联人物事迹</text>
						<uni-icons v-if="pendingUpload.linkExperience && pendingUpload.relatedOwnerType !== 'organization'" type="checkmarkempty" size="18" color="#2563eb"></uni-icons>
					</view>
					<view class="relation-option-item" :class="{ active: pendingUpload.linkCareer && pendingUpload.relatedOwnerType === 'organization' }" @click="onOpenOrganizationCareerPicker">
						<text class="relation-option-text">关联组织生涯</text>
						<uni-icons v-if="pendingUpload.linkCareer && pendingUpload.relatedOwnerType === 'organization'" type="checkmarkempty" size="18" color="#16a34a"></uni-icons>
					</view>
					<view class="relation-option-item" :class="{ active: pendingUpload.linkExperience && pendingUpload.relatedOwnerType === 'organization' }" @click="onOpenOrganizationExperiencePicker">
						<text class="relation-option-text">关联组织事迹</text>
						<uni-icons v-if="pendingUpload.linkExperience && pendingUpload.relatedOwnerType === 'organization'" type="checkmarkempty" size="18" color="#2563eb"></uni-icons>
					</view>
				</view>
				<view v-if="pendingUpload.relatedUserName" class="linked-user-card">
					<image class="linked-user-avatar" :src="pendingUpload.relatedUserAvatar || defaultAvatar" mode="aspectFill"></image>
					<view class="linked-user-copy">
						<text class="linked-user-label">{{ pendingUpload.linkExperience ? (pendingUpload.relatedOwnerType === 'organization' ? '已关联组织事迹' : '已关联事迹') : (pendingUpload.relatedOwnerType === 'organization' ? '已关联组织生涯' : '已关联生涯') }}</text>
						<text class="linked-user-name">{{ pendingUpload.relatedUserName }}</text>
						<text v-if="pendingUpload.linkCareer && pendingUpload.relatedCareerShareTitle" class="linked-user-extra">{{ pendingUpload.relatedCareerShareTitle }}</text>
						<text v-if="pendingUpload.linkExperience && pendingUpload.relatedEventTitle" class="linked-user-extra">{{ pendingUpload.relatedEventTitle }}</text>
					</view>
					<view class="linked-user-clear" @click="onClearRelationSelection">清除</view>
				</view>
			</view>

			<view class="pending-config-section">
				<text class="pending-config-title">图片样式</text>
				<view class="frame-style-list bottom-frame-style-list">
					<view v-for="item in frameStyleOptions" :key="item.value" class="frame-style-item" :class="{ active: pendingUpload.style === item.value }" @click="onSelectPendingStyle(item.value)">
						<view class="frame-style-preview" :class="[`preview-${item.value}`]">
							<view class="frame-style-preview-inner"></view>
						</view>
						<text class="frame-style-text">{{ item.label }}</text>
					</view>
				</view>
			</view>

			<view class="pending-config-actions">
				<button class="pending-config-btn confirm" :disabled="saving" @click="onConfirmPendingUpload">{{ saving ? '保存中' : '确认摆放' }}</button>
				<button class="pending-config-btn ghost" @click="onCancelPendingUpload">取消摆放</button>
			</view>
		</view>

		<view class="bottom-toolbar">
			<view class="floating-info-card bottom-info-card qs-panel">
				<text class="floating-info-label">当前坐标</text>
				<view class="coordinate-input-row">
					<view class="coordinate-input-item">
						<text class="coordinate-prefix">X</text>
						<input :value="inputShowX" class="coordinate-input" type="text" @input="updateInputX" @blur="onCoordinateBlur" />
					</view>
					<view class="coordinate-input-item">
						<text class="coordinate-prefix">Y</text>
						<input :value="inputShowY" class="coordinate-input" type="text" @input="updateInputY" @blur="onCoordinateBlur" />
					</view>
				</view>
				<text class="floating-info-meta">缩放 {{ scalePercent }}% · {{ loading ? '加载中...' : `已加载 ${visibleCount} 条` }}</text>
			</view>

			<view class="floating-control-group bottom-control-group">
				<button class="control-btn accent" :disabled="uploading" @click="onUploadImage">{{ uploading ? '上传中' : '上传图片' }}</button>
				<button class="control-btn jump" @click="onOpenQuickLocatePopup">快速跳转</button>
			</view>
		</view>
	</view>
</template>

<script setup>
const props = defineProps({
	pendingUpload: { type: Object, required: true },
	minUploadImageWidth: { type: Number, required: true },
	maxUploadImageWidth: { type: Number, required: true },
	saving: { type: Boolean, default: false },
	defaultAvatar: { type: String, required: true },
	frameStyleOptions: { type: Array, default: () => [] },
	inputShowX: { type: String, default: '' },
	inputShowY: { type: String, default: '' },
	scalePercent: { type: Number, default: 100 },
	loading: { type: Boolean, default: false },
	visibleCount: { type: Number, default: 0 },
	uploading: { type: Boolean, default: false },
	onPendingWidthChange: { type: Function, required: true },
	onOpenCareerPicker: { type: Function, required: true },
	onOpenExperiencePicker: { type: Function, required: true },
	onOpenOrganizationCareerPicker: { type: Function, required: true },
	onOpenOrganizationExperiencePicker: { type: Function, required: true },
	onClearRelationSelection: { type: Function, required: true },
	onSelectPendingStyle: { type: Function, required: true },
	onConfirmPendingUpload: { type: Function, required: true },
	onCancelPendingUpload: { type: Function, required: true },
	onUpdateInputShowX: { type: Function, required: true },
	onUpdateInputShowY: { type: Function, required: true },
	onCoordinateBlur: { type: Function, required: true },
	onUploadImage: { type: Function, required: true },
	onOpenQuickLocatePopup: { type: Function, required: true },
})

function updateInputX(event) {
	props.onUpdateInputShowX?.(event?.detail?.value ?? '')
}

function updateInputY(event) {
	props.onUpdateInputShowY?.(event?.detail?.value ?? '')
}
</script>

<style scoped>
.pending-config-panel {
	position: fixed;
	left: 0;
	right: 0;
	bottom: 0;
	padding: 24rpx 28rpx calc(24rpx + env(safe-area-inset-bottom));
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	z-index: 30;
	background: #fef9f0;
	border-radius: 30rpx 30rpx 0 0;
	box-shadow: 0 -8rpx 30rpx rgba(95, 46, 24, 0.12);
	backdrop-filter: none;
}

.pending-config-section {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.pending-config-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.slider-title-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.slider-value {
	font-size: 22rpx;
	font-weight: 600;
	color: #8a4b2a;
}

.width-slider {
	margin: 0;
}

.relation-option-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.relation-option-item {
	padding: 14rpx 18rpx;
	border-radius: 18rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.relation-option-item.active {
	background: rgba(255, 244, 228, 0.96);
	border-color: rgba(138, 109, 59, 0.22);
}

.relation-option-text {
	font-size: 22rpx;
	color: #6f4b32;
}

.linked-user-card {
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(255, 249, 241, 0.96);
	display: flex;
	align-items: center;
	gap: 14rpx;
}

.linked-user-avatar {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: #eadfce;
	flex-shrink: 0;
}

.linked-user-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.linked-user-label {
	font-size: 20rpx;
	color: #9a7d63;
}

.linked-user-name {
	font-size: 22rpx;
	font-weight: 700;
	color: #5d3d29;
}

.linked-user-extra {
	font-size: 20rpx;
	color: #7b6656;
	line-height: 1.6;
}

.linked-user-clear {
	font-size: 20rpx;
	color: #a75f25;
	flex-shrink: 0;
}

.frame-style-list {
	display: flex;
	gap: 12rpx;
}

.bottom-frame-style-list {
	justify-content: space-between;
}

.frame-style-item {
	flex: 1;
	padding: 3rpx 3rpx;
	border-radius: 10rpx;
	background: rgba(255, 249, 241, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
}

.frame-style-item.active {
	border-color: rgba(167, 95, 37, 0.28);
	box-shadow: 0 10rpx 20rpx rgba(167, 95, 37, 0.08);
}

.frame-style-preview {
	width: 36rpx;
	height: 36rpx;
	border-radius: 10rpx;
	background: linear-gradient(180deg, #e8d8c3 0%, #c59d73 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 4rpx;
	box-sizing: border-box;
}

.frame-style-preview-inner {
	width: 100%;
	height: 100%;
	background: #fff9f2;
	border-radius: 7rpx;
	border: 2rpx solid rgba(111, 75, 50, 0.18);
	box-sizing: border-box;
}

.preview-circle {
	border-radius: 9999px;
}

.preview-circle .frame-style-preview-inner {
	border-radius: 9999px;
}

.preview-rounded .frame-style-preview-inner {
	border-radius: 10rpx;
}

.preview-none .frame-style-preview-inner {
	border-radius: 2rpx;
	border: none;
	background: transparent;
}

.frame-style-text {
	font-size: 16rpx;
	color: #6f4b32;
}

.bottom-toolbar {
	position: fixed;
	left: 24rpx;
	right: 24rpx;
	bottom: 24rpx;
	display: flex;
	align-items: stretch;
	gap: 18rpx;
	z-index: 20;
}

.floating-info-card {
	padding: 20rpx 22rpx;
	border-radius: 22rpx;
	background: rgba(255, 250, 242, 0.94);
	box-shadow: 0 12rpx 28rpx rgba(88, 62, 40, 0.12);
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.bottom-info-card {
	flex: 1;
	min-width: 0;
}

.floating-info-label {
	font-size: 20rpx;
	letter-spacing: 2rpx;
	color: #9a7d63;
}

.floating-info-meta {
	font-size: 22rpx;
	color: #7d6552;
}

.coordinate-input-row {
	display: flex;
	gap: 12rpx;
	margin-top: 6rpx;
}

.coordinate-input-item {
	flex: 1;
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 14rpx 16rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-sizing: border-box;
}

.coordinate-prefix {
	font-size: 22rpx;
	font-weight: 700;
	color: #6f4b32;
	flex-shrink: 0;
}

.coordinate-input {
	flex: 1;
	min-width: 0;
	font-size: 24rpx;
	font-weight: 600;
	color: #5d3d29;
	background: transparent;
}

.floating-control-group {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.bottom-control-group {
	flex-shrink: 0;
	justify-content: flex-end;
}

.control-btn {
	min-width: 90rpx;
	height: 78rpx;
	padding: 0 20rpx;
	border-radius: 22rpx;
	border: none;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 28rpx;
	font-weight: 700;
	box-shadow: 0 12rpx 28rpx rgba(88, 62, 40, 0.12);
}

.control-btn::after,
.pending-config-btn::after {
	border: none;
}

.control-btn.accent {
	background: linear-gradient(135deg, #c98649 0%, #a75f25 100%);
	color: #fff7ef;
}

.control-btn.jump {
	background: linear-gradient(135deg, #5f7c8a 0%, #3d5b69 100%);
	color: #eef8ff;
}

.pending-config-actions {
	display: flex;
	gap: 12rpx;
}

.pending-config-btn {
	flex: 1;
	height: 80rpx;
	line-height: 80rpx;
	border: none;
	border-radius: 18rpx;
	font-size: 24rpx;
	font-weight: 700;
}

.pending-config-btn.confirm {
	background: linear-gradient(135deg, #6f8e57 0%, #4f6b39 100%);
	color: #f8fff1;
}

.pending-config-btn.ghost {
	background: rgba(88, 62, 40, 0.14);
	color: #65452f;
}
</style>
