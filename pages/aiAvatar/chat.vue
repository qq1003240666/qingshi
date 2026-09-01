<template>
	<view class="avatar-chat-page">
		<!-- 顶部区域 -->
		<view class="hero-shell">
			<image class="ai-avatar" :src="avatarDisplayIcon" mode="aspectFit" />
			<view class="hero-title-box">
				<text class="hero-title">{{ avatarDisplayName }}</text>
				<text class="hero-subtitle">长按按钮说话 或输入文字</text>
				<view class="hero-ai-label">
					<text class="hero-ai-label-text">AI模拟 非本人言论 仅供参考</text>
				</view>
			</view>
			<!-- 语音回复开关 -->
			<view class="voice-switch" @click="toggleVoiceEnabled">
				<view class="voice-switch-track" :class="{ 'voice-switch-on': voiceEnabled }">
					<view class="voice-switch-thumb">
						<text class="voice-switch-icon">{{ voiceEnabled ? '🔊' : '🔇' }}</text>
					</view>
				</view>
				<text class="voice-switch-label">语音</text>
			</view>
			<view class="hero-clear-btn" @click="clearChatHistory">
				<text class="hero-clear-btn-text">清空</text>
			</view>
		</view>

		<!-- 聊天记录 -->
		<scroll-view
			class="chat-scroll"
			scroll-y
			show-scrollbar="false"
			:scroll-top="scrollTop"
			scroll-with-animation
		>
			<view class="chat-list">
				<view
					v-for="item in chatList"
					:key="item.id"
					class="chat-item"
					:class="`chat-item-${item.role}`"
				>
					<view class="chat-avatar">
						<image v-if="item.role === 'user'" :src="currentUserAvatar" mode="aspectFill" />
						<image v-else :src="avatarDisplayIcon" mode="aspectFit" />
					</view>
					<view class="chat-bubble">
						<text class="chat-text">{{ item.content }}</text>
						<!-- 每条 AI 消息独立的重听按钮（4 态） -->
						<view
							v-if="item.role === 'ai' && item.audioId"
							class="tts-replay-btn"
							:class="{
								'tts-replay-playing': getTtsState(item.audioId) === 'playing',
								'tts-replay-paused': getTtsState(item.audioId) === 'paused',
								'tts-replay-synthesizing': getTtsState(item.audioId) === 'synthesizing',
								'tts-replay-error': getTtsState(item.audioId) === 'error',
							}"
							@click.stop="handleSpeakerClick(item)"
						>
							<text v-if="getTtsState(item.audioId) === 'synthesizing'" class="tts-icon tts-icon-spinner">◌</text>
							<text v-else-if="getTtsState(item.audioId) === 'playing'" class="tts-icon">⏸</text>
							<text v-else class="tts-icon">🔊</text>
						</view>
					</view>
				</view>

				<view v-if="isListening" class="chat-item chat-item-ai">
					<view class="chat-avatar">
						<image :src="avatarDisplayIcon" mode="aspectFit" />
					</view>
					<view class="chat-bubble chat-bubble-loading">
						<view class="loading-dots">
							<view class="loading-dot"></view>
							<view class="loading-dot"></view>
							<view class="loading-dot"></view>
						</view>
						<text class="listening-text">{{ loadingText }}</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<!-- 底部输入区 -->
		<view class="bottom-area">
			<!-- 录音状态显示 -->
			<view v-if="isRecording" class="recording-status-bar">
				<view class="status-left">
					<view v-if="isConnecting" class="status-dots">
						<view class="dot"></view>
						<view class="dot"></view>
						<view class="dot"></view>
					</view>
					<view v-else-if="isRecognizing" class="status-waves">
						<view class="wave-bar"></view>
						<view class="wave-bar"></view>
						<view class="wave-bar"></view>
						<view class="wave-bar"></view>
						<view class="wave-bar"></view>
					</view>
				</view>
				<text class="status-text">{{ recordingStatusText }}</text>
			</view>

			<!-- 识别结果 -->
			<view v-if="recognizedText && isRecording" class="recognized-text-box recording-active">
				<text class="recognized-text">{{ recognizedText }}</text>
			</view>

			<!-- 选项按钮 -->
			<view v-if="isRecording" class="voice-options-bar">
				<view
					class="voice-option-bar option-cancel"
					:class="{ 'option-bar-active': recordingState === 'cancel' }"
				>
					<text class="option-bar-icon">✕</text>
					<text class="option-bar-text">取消</text>
				</view>
				<view
					class="voice-option-bar option-send"
					:class="{ 'option-bar-active': recordingState === 'send' }"
				>
					<text class="option-bar-icon">✓</text>
					<text class="option-bar-text">发送</text>
				</view>
			</view>

			<!-- 已识别未发送 -->
			<view v-if="!isRecording && recognizedText" class="recognized-text-box">
				<text class="recognized-text">{{ recognizedText }}</text>
				<text class="recognized-text-clear" @click="clearRecognizedText">×</text>
			</view>

			<!-- 文字输入 -->
			<view v-if="!isRecording" class="input-area">
				<view class="input-wrapper">
					<textarea
						v-model="inputText"
						class="text-input"
						placeholder="输入文字或按住说话"
						confirm-type="send"
						:auto-height="true"
						maxlength="200"
						:disabled="isSending"
						@confirm="sendText"
						:cursor-spacing="20"
						:show-confirm-bar="false"
						:adjust-position="false"
					/>
					<text class="char-count" :class="{ 'char-count-warning': inputText.length >= 180 }">
						{{ inputText.length }}/200
					</text>
				</view>
				<button
					class="send-btn"
					@click="sendText"
					:disabled="isSending || !inputText.trim()"
				>
					<text>{{ isSending ? '发送中...' : '发送' }}</text>
				</button>
			</view>

			<!-- 语音按钮 -->
			<view class="voice-area">
				<view
					class="voice-btn"
					:class="{ 'voice-btn-active': isRecording, 'voice-btn-disabled': isSending }"
					@touchstart="handleTouchStart"
					@touchend="handleTouchEnd"
					@touchcancel="handleTouchEnd"
					@touchmove="handleTouchMove"
				>
					<view class="voice-btn-inner">
						<text class="voice-icon">{{ isRecording ? '🎙️' : '🎤' }}</text>
						<text class="voice-text">{{ isRecording ? '滑动选择操作' : '按住说话' }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { onUnmounted } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useAvatarChat } from './useAvatarChat.js'

const {
	avatarInfo,
	avatarDisplayIcon,
	avatarDisplayName,
	currentUserAvatar,
	chatList,
	isListening,
	inputText,
	scrollTop,
	isSending,
	loadingText,
	voiceEnabled,
	getTtsState,
	handleSpeakerClick,
	toggleVoiceEnabled,
	isRecording,
	recognizedText,
	recordingState,
	recordingStatusText,
	isConnecting,
	isRecognizing,
	handleTouchStart,
	handleTouchMove,
	handleTouchEnd,
	sendText,
	clearChatHistory,
	clearRecognizedText,
	loadAvatarDetail,
	init,
	onShowHook,
	destroy,
} = useAvatarChat()

let avatarId = ''

onLoad((options) => {
	avatarId = String(options?.avatar_id || '').trim()
	if (!avatarId) {
		uni.showToast({ title: '缺少分身ID', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 800)
		return
	}
	init(avatarId)
	loadAvatarDetail(avatarId)
})

onShow(() => {
	onShowHook()
})

onUnmounted(() => {
	destroy()
})
</script>

<style scoped>
.avatar-chat-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	background: #F5F0E8;
	overflow: hidden;
}

/* Hero区域 */
.hero-shell {
	padding: 24rpx 28rpx;
	padding-top: calc(var(--status-bar-height, 0px) + 10rpx);
	display: flex;
	align-items: center;
	gap: 16rpx;
	background: rgba(255, 255, 255, 0.9);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.ai-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: none;
}

.hero-title-box {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.hero-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #402417;
}

.hero-subtitle {
	font-size: 20rpx;
	color: #a07f57;
}

.hero-ai-label {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 6rpx 16rpx;
	border-radius: 20rpx;
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.15), rgba(138, 75, 42, 0.08));
	margin-top: 8rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.15);
}

.hero-ai-label-text {
	font-size: 18rpx;
	color: #8a4b2a;
	font-weight: 500;
	letter-spacing: 2rpx;
}

.hero-clear-btn {
	margin-left: auto;
	padding: 10rpx 20rpx;
	border-radius: 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.25);
	background: rgba(138, 75, 42, 0.06);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.hero-clear-btn-text {
	font-size: 22rpx;
	color: #8a4b2a;
	letter-spacing: 2rpx;
}

/* 聊天记录 */
.chat-scroll {
	flex: 1;
	overflow: hidden;
}

.chat-list {
	padding: 20rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.chat-item {
	display: flex;
	gap: 12rpx;
}

.chat-item-user {
	flex-direction: row-reverse;
}

.chat-item-user .chat-bubble {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	color: #fff;
	border-radius: 20rpx 20rpx 4rpx 20rpx;
}

.chat-item-user .chat-text {
	color: #fff;
}

.chat-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	font-size: 24rpx;
	overflow: hidden;
}

.chat-avatar image {
	width: 100%;
	height: 100%;
	border-radius: 50%;
}

.chat-bubble {
	max-width: 75%;
	padding: 16rpx 20rpx;
	background: rgba(255, 255, 255, 0.9);
	border-radius: 20rpx 20rpx 20rpx 4rpx;
	box-shadow: 0 2rpx 8rpx rgba(103, 65, 35, 0.06);
}

.chat-text {
	font-size: 26rpx;
	line-height: 1.5;
	color: #4a2818;
}

.chat-bubble-loading {
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.loading-dots {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.loading-dot {
	width: 12rpx;
	height: 12rpx;
	border-radius: 50%;
	background: #8a6d3b;
	opacity: 0.4;
	animation: dot-pulse 1.4s ease-in-out infinite;
}

.loading-dot:nth-child(2) {
	animation-delay: 0.2s;
}

.loading-dot:nth-child(3) {
	animation-delay: 0.4s;
}

@keyframes dot-pulse {
	0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
	40% { opacity: 1; transform: scale(1.1); }
}

.listening-text {
	font-size: 24rpx;
	color: #7d6a58;
}

/* 底部输入区 */
.bottom-area {
	padding: 20rpx;
	padding-bottom: calc(env(safe-area-inset-bottom));
	background: rgba(255, 250, 240, 0.95);
	border-top: 1rpx solid rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
}

.recording-status-bar {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
	padding: 12rpx 16rpx;
	margin-bottom: 12rpx;
	background: rgba(102, 126, 234, 0.08);
	border-radius: 12rpx;
}

.status-left {
	display: flex;
	align-items: center;
}

.status-text {
	font-size: 24rpx;
	font-weight: 600;
	color: #667eea;
}

.status-dots {
	display: flex;
	gap: 8rpx;
}

.status-dots .dot {
	width: 8rpx;
	height: 8rpx;
	border-radius: 50%;
	background: #667eea;
	animation: dotBounce 1.4s ease-in-out infinite;
}

.status-dots .dot:nth-child(2) {
	animation-delay: 0.2s;
}

.status-dots .dot:nth-child(3) {
	animation-delay: 0.4s;
}

@keyframes dotBounce {
	0%, 80%, 100% { transform: scale(0); opacity: 0.5; }
	40% { transform: scale(1); opacity: 1; }
}

.status-waves {
	display: flex;
	align-items: center;
	gap: 4rpx;
	height: 28rpx;
}

.status-waves .wave-bar {
	width: 6rpx;
	height: 14rpx;
	background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
	border-radius: 3rpx;
	animation: waveBar 0.8s ease-in-out infinite;
}

.status-waves .wave-bar:nth-child(1) { animation-delay: 0s; height: 14rpx; }
.status-waves .wave-bar:nth-child(2) { animation-delay: 0.1s; height: 22rpx; }
.status-waves .wave-bar:nth-child(3) { animation-delay: 0.2s; height: 28rpx; }
.status-waves .wave-bar:nth-child(4) { animation-delay: 0.3s; height: 22rpx; }
.status-waves .wave-bar:nth-child(5) { animation-delay: 0.4s; height: 14rpx; }

@keyframes waveBar {
	0%, 100% { transform: scaleY(1); }
	50% { transform: scaleY(1.3); }
}

.voice-options-bar {
	display: flex;
	gap: 20rpx;
	margin-bottom: 12rpx;
}

.voice-option-bar {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	padding: 20rpx 16rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(0, 0, 0, 0.08);
	transition: all 0.2s ease;
}

.option-cancel {
	border-color: rgba(255, 107, 107, 0.2);
}

.option-cancel .option-bar-icon {
	color: #ff6b6b;
}

.option-send {
	border-color: rgba(82, 196, 26, 0.2);
}

.option-send .option-bar-icon {
	color: #52c41a;
}

.option-bar-active.option-cancel {
	background: linear-gradient(135deg, #ff6b6b 0%, #ff4757 100%);
	border-color: #ff6b6b;
	box-shadow: 0 4rpx 16rpx rgba(255, 107, 107, 0.3);
}

.option-bar-active.option-cancel .option-bar-icon,
.option-bar-active.option-cancel .option-bar-text {
	color: #fff;
}

.option-bar-active.option-send {
	background: linear-gradient(135deg, #52c41a 0%, #3cb371 100%);
	border-color: #52c41a;
	box-shadow: 0 4rpx 16rpx rgba(82, 196, 26, 0.3);
}

.option-bar-active.option-send .option-bar-icon,
.option-bar-active.option-send .option-bar-text {
	color: #fff;
}

.option-bar-icon {
	font-size: 32rpx;
	font-weight: 700;
}

.option-bar-text {
	font-size: 26rpx;
	font-weight: 600;
	color: #666;
}

.recognized-text-box {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 16rpx;
	margin-bottom: 12rpx;
	background: rgba(102, 126, 234, 0.1);
	border-radius: 12rpx;
	border: 1rpx solid rgba(102, 126, 234, 0.2);
}

.recognized-text-box.recording-active {
	background: rgba(102, 126, 234, 0.15);
	border-color: rgba(102, 126, 234, 0.3);
}

.recognized-text {
	flex: 1;
	font-size: 24rpx;
	color: #667eea;
	line-height: 1.5;
}

.recognized-text-clear {
	font-size: 28rpx;
	color: #999;
	line-height: 1;
}

.input-area {
	display: flex;
	align-items: flex-end;
	gap: 12rpx;
	margin-bottom: 16rpx;
}

.input-wrapper {
	flex: 1;
	position: relative;
}

.text-input {
	width: 100%;
	min-height: 72rpx;
	max-height: 200rpx;
	padding: 16rpx 80rpx 16rpx 20rpx;
	border-radius: 36rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	font-size: 26rpx;
	line-height: 40rpx;
	color: #4a2818;
	box-sizing: border-box;
}

.char-count {
	position: absolute;
	right: 16rpx;
	bottom: 16rpx;
	font-size: 20rpx;
	color: #aaa;
}

.char-count-warning {
	color: #8a6d3b;
	font-weight: 600;
}

.send-btn {
	height: 72rpx;
	padding: 0 28rpx;
	border-radius: 36rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	font-size: 26rpx;
	font-weight: 600;
	color: #fff;
	border: none;
}

.send-btn:disabled {
	background: #ccc;
}

.voice-area {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
}

.voice-btn {
	width: 140rpx;
	height: 140rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 12rpx 32rpx rgba(102, 126, 234, 0.35);
	transition: all 0.2s ease;
}

.voice-btn:active,
.voice-btn-active {
	transform: scale(0.95);
	box-shadow: 0 6rpx 16rpx rgba(102, 126, 234, 0.4);
}

.voice-btn-disabled {
	opacity: 0.5;
	background: #ccc;
	box-shadow: none;
}

.voice-btn-inner {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
}

.voice-icon {
	font-size: 36rpx;
}

.voice-text {
	font-size: 20rpx;
	font-weight: 600;
	color: #fff;
}

/* 语音回复开关 */
.voice-switch {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 8rpx 12rpx 8rpx 8rpx;
	border-radius: 28rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 2rpx solid rgba(138, 75, 42, 0.15);
	margin-left: 4rpx;
	flex-shrink: 0;
}

.voice-switch-track {
	position: relative;
	width: 64rpx;
	height: 36rpx;
	border-radius: 20rpx;
	background: #d4c9b8;
	transition: background 0.2s ease;
	display: flex;
	align-items: center;
	padding: 0 4rpx;
	box-sizing: border-box;
}

.voice-switch-track.voice-switch-on {
	background: linear-gradient(135deg, #8a6d3b, #6f5647);
	justify-content: flex-end;
}

.voice-switch-thumb {
	width: 28rpx;
	height: 28rpx;
	border-radius: 50%;
	background: #fff;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 2rpx 6rpx rgba(0, 0, 0, 0.12);
}

.voice-switch-icon {
	font-size: 18rpx;
	line-height: 1;
}

.voice-switch-label {
	font-size: 20rpx;
	color: #8a4b2a;
	font-weight: 600;
	letter-spacing: 1rpx;
}

/* 每条 AI 消息喇叭按钮 */
.tts-replay-btn {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.12);
	border: 2rpx solid rgba(138, 75, 42, 0.2);
	margin-top: 10rpx;
	flex-shrink: 0;
}

.tts-replay-btn:active {
	transform: scale(0.92);
}

.tts-replay-btn.tts-replay-playing {
	background: linear-gradient(135deg, #8a6d3b, #6f5647);
	border-color: transparent;
}

.tts-replay-btn.tts-replay-playing .tts-icon {
	color: #fff;
}

.tts-replay-btn.tts-replay-paused {
	background: rgba(82, 196, 26, 0.12);
	border-color: rgba(82, 196, 26, 0.3);
}

.tts-replay-btn.tts-replay-paused .tts-icon {
	color: #52c41a;
}

.tts-replay-btn.tts-replay-synthesizing {
	background: rgba(102, 126, 234, 0.1);
	border-color: rgba(102, 126, 234, 0.3);
}

.tts-replay-btn.tts-replay-synthesizing .tts-icon {
	color: #667eea;
}

.tts-replay-btn.tts-replay-error {
	opacity: 0.5;
}

.tts-icon {
	font-size: 24rpx;
	line-height: 1;
	color: #8a4b2a;
}

.tts-icon-spinner {
	animation: ttsSpinner 1s linear infinite;
}

@keyframes ttsSpinner {
	from { transform: rotate(0deg); }
	to { transform: rotate(360deg); }
}
</style>
