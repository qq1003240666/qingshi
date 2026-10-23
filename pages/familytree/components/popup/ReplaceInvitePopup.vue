<template>
	<uni-popup ref="popupRef" type="center" :mask-click="true" @change="handlePopupChange">
		<view class="replace-invite-modal">
			<text class="replace-invite-title">替换邀请</text>
			<text class="replace-invite-desc">请让新用户微信扫码完成替换绑定。</text>
			<view class="replace-invite-scene-hint">
				<text class="replace-invite-scene-text">将族谱中的虚拟占位用户替换为真实注册用户。该成员此前未注册青史，现通过微信扫码注册后，将自动继承虚拟用户在族谱中的位置、关系以及生涯内容。</text>
			</view>
			<image v-if="data.qr_code_base64" class="replace-invite-qrcode" :src="data.qr_code_base64" mode="aspectFit"></image>
			<view class="replace-invite-code-row">
				<text class="replace-invite-code-label">邀请码</text>
				<text class="replace-invite-code-value">{{ data.invite_code || '--' }}</text>
				<text class="replace-invite-code-copy" @click="$emit('copy')">复制</text>
			</view>
		</view>
	</uni-popup>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
	visible: { type: Boolean, default: false },
	data: { type: Object, default: () => ({}) },
})

const emit = defineEmits(['update:visible', 'copy'])

const popupRef = ref(null)

watch(
	() => props.visible,
	(next) => {
		if (next) {
			popupRef.value?.open()
		} else {
			popupRef.value?.close()
		}
	}
)

function handlePopupChange(event) {
	if (!event?.show) {
		emit('update:visible', false)
	}
}
</script>

<style scoped>
.replace-invite-modal {
	width: 620rpx;
	padding: 28rpx;
	border-radius: 28rpx;
	background: #fffaf3;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
}

.replace-invite-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #5b3a21;
}

.replace-invite-desc {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8c725d;
	text-align: center;
}

.replace-invite-scene-hint {
	width: 100%;
	padding: 18rpx 22rpx;
	border-radius: 14rpx;
	background: rgba(255, 241, 224, 0.7);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.replace-invite-scene-text {
	font-size: 22rpx;
	line-height: 1.65;
	color: #6b4a30;
}

.replace-invite-qrcode {
	width: 360rpx;
	height: 360rpx;
	border-radius: 20rpx;
	background: #fff;
	box-shadow: 0 12rpx 30rpx rgba(98, 71, 49, 0.12);
}

.replace-invite-code-row {
	width: 100%;
	padding: 18rpx 20rpx;
	border-radius: 18rpx;
	background: rgba(145, 104, 70, 0.08);
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.replace-invite-code-label {
	font-size: 22rpx;
	color: #8c725d;
	flex-shrink: 0;
}

.replace-invite-code-value {
	flex: 1;
	min-width: 0;
	font-size: 24rpx;
	font-weight: 700;
	color: #5b3a21;
	word-break: break-all;
}

.replace-invite-code-copy {
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.1);
	font-size: 22rpx;
	color: #8a4b2a;
	flex-shrink: 0;
}
</style>
