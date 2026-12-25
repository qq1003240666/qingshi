<template>
	<!-- 小图标（收起状态） -->
	<view 
		v-if="!hideTrigger && !isExpanded && !isChatOpen"
		class="ai-fab-small"
		:style="fabPositionStyle"
		@touchstart.stop="handleFabTouchStart"
		@touchmove.stop.prevent="handleFabTouchMove"
		@touchend="handleFabTouchEnd"
		@click="handleFabClick"
	>
		<view class="ai-fab-small-inner" :class="{ 'fab-left': fabSide === 'left', 'fab-right': fabSide === 'right' }">
			<image class="ai-fab-symbol" src="/static/icons/assistant.png" mode="aspectFit" aria-hidden="true" />
			<text class="ai-fab-small-icon">AI</text>
		</view>
	</view>

	<!-- 展开状态（大按钮 + 遮罩） -->
	<view v-if="isExpanded && !isChatOpen" class="ai-fab-expanded">
		<!-- 全屏遮罩 -->
		<view class="ai-fab-mask" @click="collapse"></view>
		
		<!-- 大按钮 -->
		<view 
			class="ai-fab-large"
			:style="fabPositionStyle"
			@touchstart.stop="handleFabTouchStart"
			@touchmove.stop.prevent="handleFabTouchMove"
			@touchend="handleFabTouchEnd"
			@click="handleFabClick"
		>
			<view class="ai-fab-large-inner">
				<image class="ai-fab-large-icon" src="/static/base/qingling.png" mode="aspectFit" />
				<text class="ai-fab-large-text">青灵助手</text>
			</view>
		</view>
	</view>

	<!-- 聊天弹窗 -->
	<view v-if="isChatOpen" class="ai-chat-mask" @click="closeChat">
		<view class="ai-chat-popup" :class="{ 'interview-skin': assistantMode === 'interview' }" :style="chatPopupStyle" @click.stop>
			<!-- 弹窗头部 -->
			<view class="chat-header">
				<view class="chat-header-close" @click="closeChat">
					<text>✕</text>
				</view>
				<view class="chat-header-left">
					<view class="chat-header-avatar">
						<image class="chat-header-avatar-img" src="/static/base/qingling.png" mode="aspectFit" />
					</view>
					<view class="chat-header-info">
						<text class="chat-header-name">青灵助手</text>
						<text class="chat-header-desc">查生涯、记故事</text>
						<view class="chat-header-ai-label">
							<text class="chat-header-ai-label-text">内容由AI生成 仅供参考</text>
						</view>
					</view>
				</view>
				<view class="chat-header-right">
					<view class="chat-header-right-row">
						<view class="voice-switch" @click.stop="toggleVoiceEnabled">
							<view class="voice-switch-track" :class="{ 'voice-switch-on': voiceEnabled }">
								<view class="voice-switch-thumb">
									<image class="voice-switch-icon" :src="voiceEnabled ? '/static/icons/sound.png' : '/static/icons/muted.png'" mode="aspectFit" :aria-label="voiceEnabled ? '语音已开启' : '语音已关闭'" />
								</view>
							</view>
							<text class="voice-switch-label">{{ voiceEnabled ? '语音开' : '语音关' }}</text>
						</view>
					</view>
					<view class="chat-header-right-row">
						<view class="chat-header-clear" @click="clearChatHistory">
							<text class="chat-header-clear-text">清空</text>
						</view>
					</view>
				</view>
			</view>

			<!-- 模式切换：助手 / 访谈 -->
			<view class="mode-switch-bar">
				<view class="mode-switch">
					<view class="mode-switch-item" :class="{ 'mode-switch-active': assistantMode === 'normal' }" @click="setAssistantMode('normal')">助手</view>
					<view class="mode-switch-item" :class="{ 'mode-switch-active': assistantMode === 'interview' }" @click="setAssistantMode('interview')">访谈</view>
				</view>
				<text v-if="assistantMode === 'interview'" class="mode-switch-tip">口述记录</text>
			</view>

			<!-- 访谈归属：正在为谁做访谈 -->
			<view v-if="assistantMode === 'interview'" class="interview-owner-bar" @click="openInterviewOwnerPicker">
				<image class="interview-owner-avatar" :src="interviewOwner.avatar || currentUserAvatar" mode="aspectFill" />
				<view class="interview-owner-copy">
					<text class="interview-owner-title">正在为「{{ interviewOwner.nickname || '我' }}」做访谈</text>
					<text class="interview-owner-sub">青灵会陪你慢慢说，整理好再确认写入</text>
				</view>
				<text class="interview-owner-switch">切换</text>
			</view>

			<!-- 访谈归属选择弹窗：头像 + 昵称列表 -->
			<view v-if="interviewOwnerVisible" class="interview-owner-mask" @click="interviewOwnerVisible = false">
				<view class="interview-owner-sheet" @click.stop>
					<view class="interview-owner-sheet-head">
						<text class="interview-owner-sheet-title">为谁记录这段访谈</text>
						<text class="interview-owner-sheet-close" @click="interviewOwnerVisible = false">×</text>
					</view>
					<scroll-view scroll-y class="interview-owner-sheet-list" :show-scrollbar="false">
						<view v-if="interviewOwnerLoading" class="interview-owner-sheet-empty">正在加载…</view>
						<view v-else-if="!interviewOwnerOptions.length" class="interview-owner-sheet-empty">暂无可选记录对象</view>
						<view
							v-for="item in interviewOwnerOptions"
							:key="item.target_uid"
							class="interview-owner-sheet-item"
							:class="{ 'interview-owner-sheet-item-active': item.target_uid === interviewOwner.target_uid }"
							@click="selectInterviewOwner(item)"
						>
							<image class="interview-owner-sheet-avatar" :src="item.avatar || defaultAvatar" mode="aspectFill" />
							<view class="interview-owner-sheet-copy">
								<text class="interview-owner-sheet-name">{{ item.nickname || '未命名' }}</text>
								<text class="interview-owner-sheet-type">{{ interviewOwnerTypeText(item.target_type) }}</text>
							</view>
							<text v-if="item.target_uid === interviewOwner.target_uid" class="interview-owner-sheet-check">✓</text>
						</view>
					</scroll-view>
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
					<template v-for="item in chatList" :key="item.id">
						<view v-if="item.role === 'divider'" class="chat-mode-divider">
							<text class="chat-mode-divider-text">{{ item.content }}</text>
						</view>
						<view v-else class="chat-item" :class="`chat-item-${item.role}`">
						<view class="chat-avatar">
							<image v-if="item.role === 'user'" class="chat-avatar-img" :src="currentUserAvatar" mode="aspectFill" />
							<image v-else class="chat-avatar-img" src="/static/base/qingling.png" mode="aspectFit" />
						</view>
						<view class="chat-bubble">
							<text class="chat-text">{{ item.content }}</text>
							<!-- 每条 AI 消息独立的重听按钮（4 态：未播放/合成中/播放中/暂停） -->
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
								<image v-else-if="getTtsState(item.audioId) === 'playing'" class="tts-symbol" src="/static/icons/pause.png" mode="aspectFit" aria-label="暂停朗读" />
								<image v-else class="tts-symbol" src="/static/icons/sound.png" mode="aspectFit" aria-label="朗读" />
							</view>
							<text v-if="getTtsError(item.audioId)" class="tts-error-text">{{ getTtsError(item.audioId) }}</text>
							<!-- 消息内联按钮（找人确认等） -->
							<view v-if="item.buttons && item.buttons.length" class="chat-msg-buttons">
								<view 
									v-for="(btn, idx) in item.buttons" 
									:key="idx"
									class="chat-msg-btn"
									:class="btn.type === 'confirm' ? 'chat-msg-btn-confirm' : 'chat-msg-btn-secondary'"
									@click="handleButtonClick(btn, item)"
								>
									<image v-if="btn.avatar" class="chat-msg-btn-avatar" :src="btn.avatar" mode="aspectFill" />
									<text class="chat-msg-btn-text">{{ btn.text }}</text>
								</view>
							</view>
							<view
								v-if="item.action && item.action.type !== 'none' && item.action.type !== 'confirm'"
								class="chat-action-btn"
								@click="handleAction(item.action, item)"
							>
								<text class="chat-action-btn-text">{{ item.action.label }}</text>
							</view>
							<!-- 写操作确认按钮（确认记录 / 确认创建） -->
							<view v-if="item.action && item.action.type === 'confirm'" class="chat-confirm-actions">
								<view class="chat-action-btn" @click="handleAction(item.action, item)">
									<text class="chat-action-btn-text">{{ item.action.label }}</text>
								</view>
								<view class="chat-action-btn chat-action-btn-cancel" @click="cancelConfirm(item)">
									<text class="chat-action-btn-text">取消</text>
								</view>
							</view>
						</view>
					</view>
					</template>

					<view v-if="isListening" class="chat-item chat-item-ai">
						<view class="chat-avatar">
							<image src="/static/base/qingling.png" mode="aspectFit" />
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
						:placeholder="assistantMode === 'interview' ? '也可以打字补充，我会一起整理' : assistantPlaceholder"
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

				<!-- 访谈模式：草稿 + 监听开关 -->
				<view v-if="assistantMode === 'interview'" class="interview-dock">
					<view v-if="interviewSession.hasDraft.value" class="interview-draft">
						<text class="interview-draft-label">正在记录</text>
						<text class="interview-draft-text">{{ interviewSession.draftText.value }}</text>
					</view>
					<view v-if="interviewSession.hasDraft.value" class="interview-manual-btn" @click="handleInterviewSubmitNow">
						<text class="interview-manual-text">我说完了，开始分析</text>
					</view>
					<view
						class="interview-listen-btn"
						:class="{ 'interview-listen-active': interviewSession.isListening.value, 'interview-listen-busy': interviewSession.isJudging.value }"
						@click="toggleInterviewListening"
					>
						<view class="interview-wave">
							<view v-for="n in 5" :key="n" class="interview-wave-bar" :style="{ animationDelay: `${(n - 1) * 90}ms` }"></view>
						</view>
						<text class="interview-listen-text">{{ interviewListenText }}</text>
					</view>
					<text class="interview-dock-hint">{{ interviewDockHint }}</text>
				</view>

				<!-- 语音按钮 -->
				<view v-if="assistantMode !== 'interview'" class="voice-area">
					<view 
						class="voice-btn" 
						:class="{ 'voice-btn-active': isRecording, 'voice-btn-disabled': isSending }"
						@touchstart="handleTouchStart"
						@touchend="handleTouchEnd"
						@touchcancel="handleTouchEnd"
						@touchmove="handleTouchMove"
					>
						<view class="voice-btn-inner">
							<image class="voice-icon" :src="isRecording ? '/static/icons/recording.png' : '/static/icons/microphone.png'" mode="aspectFit" aria-hidden="true" />
							<text class="voice-text">{{ isRecording ? '滑动选择操作' : '按住说话' }}</text>
						</view>
					</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { assistantWelcome, assistantPlaceholder } from '@/common/assistantText'
import { ref, nextTick, onUnmounted, getCurrentInstance, computed, onMounted, inject, watch } from 'vue'
import { httpRequest } from '@/utils/request'
import { APP_CONFIG } from '@/config/app'
import { refreshUnreadMessageCount, syncUnreadMessageCountToTabBarBadge, unreadMessageCount } from '@/utils/messageUnread'
import { useAsrVoice } from '@/composables/useAsrVoice'
import { useInterviewSession } from '@/composables/useInterviewSession'
import { useTtsPlayer } from '@/composables/useTtsPlayer'
import ttsFileCache from '@/utils/ttsFileCache.js'

const instance = getCurrentInstance()
const aiFormContext = inject('aiFormContext', ref(null))
const aiPageContext = inject('aiPageContext', ref(null))

const defaultAvatar = '/static/navigationbar/profile.png'

const currentUserAvatar = computed(() => {
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!myUid) return defaultAvatar
	const allUserinfo = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo) || {}
	const userInfo = allUserinfo[myUid]?.data || {}
	return userInfo.avatar_display_url || userInfo.avatar || userInfo.avatar_url || defaultAvatar
})
const hasUnreadMessages = computed(() => Number(unreadMessageCount.value || 0) > 0)
const pendingPolishData = ref(null)

// ---------------------------
// 语音回复（TTS）相关
// ---------------------------
const { TTS_STATE, states: ttsStates, synthesize, play, stopCurrent, togglePlay, destroy: destroyTts } = useTtsPlayer()

// 语音回复开关：默认开启，记忆用户上次设置
const VOICE_ENABLED_KEY = 'aiTtsVoiceEnabled'
const voiceEnabled = ref(false)

function loadVoiceEnabledPref() {
  try {
    const v = uni.getStorageSync(VOICE_ENABLED_KEY)
    if (v === '' || v === null || v === undefined) {
      voiceEnabled.value = false
    } else {
      voiceEnabled.value = !!v
    }
  } catch (_) {
    voiceEnabled.value = false
  }
}
function saveVoiceEnabledPref() {
  try { uni.setStorageSync(VOICE_ENABLED_KEY, voiceEnabled.value ? 1 : 0) } catch (_) {}
}
function toggleVoiceEnabled() {
  if (!voiceEnabled.value) {
    // 开启时弹出提示
    uni.showModal({
      title: '开启语音回复',
      content: '开启后，每次AI回复将以语音形式念出来。目前语音合成延迟较长，平均每句约需等待30秒，请耐心等待。你也可以在AI回复后，手动点击消息末尾的喇叭按钮获取语音。',
      confirmText: '开启',
      cancelText: '暂不',
      success: (res) => {
        if (res.confirm) {
          voiceEnabled.value = true
          saveVoiceEnabledPref()
          uni.showToast({ title: '语音回复已开启', icon: 'none', duration: 1200 })
        }
      },
    })
  } else {
    voiceEnabled.value = false
    saveVoiceEnabledPref()
    try { stopCurrent() } catch (_) {}
    uni.showToast({ title: '语音回复已关闭', icon: 'none', duration: 1200 })
  }
}

// 监听 TTS 额度用尽事件：自动关闭语音开关（useTtsPlayer 已写入 storage）
function handleTtsQuotaExhausted() {
  voiceEnabled.value = false
  try { stopCurrent() } catch (_) {}
  uni.showToast({ title: '语音合成额度用尽，已关闭语音回复', icon: 'none', duration: 2500 })
}

/** 给 UI 模板使用：取一条 audioId 当前的合成/播放状态 */
function getTtsState(audioId) {
  if (!audioId) return TTS_STATE.IDLE
  const s = ttsStates[audioId]
  return s ? s.state : TTS_STATE.IDLE
}

function getTtsError(audioId) {
  const s = audioId ? ttsStates[audioId] : null
  return s && s.state === TTS_STATE.ERROR
    ? (s.errorMsg || '语音合成失败，点击喇叭可重试')
    : ''
}

/** 点击单条 AI 消息上的喇叭按钮 */
function handleSpeakerClick(item) {
  if (!item || !item.audioId) return
  togglePlay(item.audioId, item.content || '').catch((e) => {
    console.warn('[TTS] togglePlay 失败', e)
    uni.showToast({ title: '语音合成失败', icon: 'none' })
  })
}

/**
 * 生成唯一的 audioId（每条 AI 消息一条），用于缓存与播放。
 */
function generateAudioId() {
  const ts = Date.now()
  const rand = Math.floor(Math.random() * 1e9).toString(36)
  return `aid_${ts}_${rand}`
}

/**
 * 把 audioId 分配给消息：
 *   - role === 'ai' 且 内容非空：生成 audioId
 *   - 否则：不生成（用户消息不播放语音）
 */
function assignAudioIdForMessage(role, msg) {
  if (role !== 'ai') return ''
  const content = String(msg || '').trim()
  if (!content) return ''
  return generateAudioId()
}

/** 对聊天历史中还没有 audioId 的 AI 消息补齐，方便喇叭按钮显示 */
function backfillAudioIdsForHistory(list) {
  if (!Array.isArray(list)) return
  list.forEach((item) => {
    if (item && item.role === 'ai' && !item.audioId) {
      // 仅当缓存里已经存在或希望 UI 能渲染按钮时才补
      item.audioId = generateAudioId()
    }
  })
}

/** 触发历史淘汰 + 容量淘汰：只保留当前 chatList 还在引用的 audioId */
function performCacheHousekeeping() {
  try {
    const activeIds = chatList.value
      .filter((m) => m && m.audioId)
      .map((m) => String(m.audioId))
    ttsFileCache.purgeOrphanAudios(activeIds)
    ttsFileCache.evictCapacity(ttsFileCache.CAPACITY_LIMIT_BYTES)
  } catch (e) {
    console.warn('[TTS] cache housekeeping 失败', e)
  }
}

// 有独立入口的页面只使用聊天弹窗，避免侧边按钮盖住操作区。
const props = defineProps({ hideTrigger: Boolean })

// 组件状态
const isExpanded = ref(false)
const isChatOpen = ref(false)

// 聊天弹窗高度：统一按整屏高度换算成固定 px。
// 直接用 85vh 会随页面类型变化（tabBar 页的 vh 不含 tabBar，带原生导航栏的页面还会扣掉导航栏），
// 于是「添加生涯」「生涯页」「侧边栏」打开时弹窗高度不一致。
const chatPopupHeight = ref('')
const chatPopupStyle = computed(() => (chatPopupHeight.value ? { height: chatPopupHeight.value } : {}))

function calcChatPopupHeight() {
	// #ifndef H5
	const sysInfo = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
	const fullHeight = Number(sysInfo.screenHeight || 0) || Number(sysInfo.windowHeight || 0) || 667
	chatPopupHeight.value = Math.round(fullHeight * 0.75) + 'px'
	// #endif
}

// 拖动相关状态
const fabLeft = ref(0)
const fabTop = ref(0)
const fabSide = ref('right')
const isDragging = ref(false)
const dragStartX = ref(0)
const dragStartY = ref(0)
const dragStartLeft = ref(0)
const dragStartTop = ref(0)
const hasMoved = ref(false)

// 按钮尺寸（px）
const SMALL_BTN_WIDTH = 24
const SMALL_BTN_HEIGHT = 48
const LARGE_BTN_WIDTH = 80
const LARGE_BTN_HEIGHT = 80

// 屏幕尺寸
let screenWidth = 0
let screenHeight = 0

// 当前按钮宽度
const currentBtnWidth = computed(() => isExpanded.value ? LARGE_BTN_WIDTH : SMALL_BTN_WIDTH)
const currentBtnHeight = computed(() => isExpanded.value ? LARGE_BTN_HEIGHT : SMALL_BTN_HEIGHT)

// 按钮位置样式
const fabPositionStyle = computed(() => {
	return {
		left: isDragging.value ? `${fabLeft.value}px` : (fabSide.value === 'left' ? '0' : 'auto'),
		width: `${currentBtnWidth.value}px`,
		height: `${currentBtnHeight.value}px`,
		top: `${fabTop.value}px`,
		right: !isDragging.value && fabSide.value === 'right' ? '0' : 'auto',
		bottom: 'auto'
	}
})

// 防抖标记：touch 事件处理完后短时间内屏蔽随后合成的 click，避免移动端双触发
let touchHandledAt = 0
function markTouchHandled() {
	touchHandledAt = Date.now()
}
function shouldSkipClick() {
	return Date.now() - touchHandledAt < 450
}

/** H5/PC 鼠标点击兜底：浏览器桌面端不会派发 touch 事件，用 click 补齐 */
function handleFabClick() {
	if (shouldSkipClick()) return
	if (!isExpanded.value) {
		expand()
	} else {
		openChat()
	}
}

// 初始化位置
function initPosition() {
	const sysInfo = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
	screenWidth = sysInfo.windowWidth || sysInfo.screenWidth || 375
	screenHeight = sysInfo.windowHeight || sysInfo.screenHeight || 667
	calcChatPopupHeight()

	const savedY = uni.getStorageSync('aiButtonY')
	const savedSide = uni.getStorageSync('aiButtonSide')

	const defaultTop = screenHeight * 0.4
	const top = (savedY !== '' && savedY !== undefined && savedY !== null) ? savedY : defaultTop

	fabTop.value = Math.max(60, Math.min(top, screenHeight - 100))

	if (savedSide === 'left') {
		fabLeft.value = 0
		fabSide.value = 'left'
	} else {
		fabLeft.value = screenWidth - currentBtnWidth.value
		fabSide.value = 'right'
	}
}

// 拖动开始
function handleFabTouchStart(e) {
	if (e && e.stopPropagation) {
		e.stopPropagation()
	}
	isDragging.value = true
	hasMoved.value = false
	const touch = e.touches[0]
	dragStartX.value = touch.clientX
	dragStartY.value = touch.clientY
	dragStartLeft.value = fabLeft.value
	dragStartTop.value = fabTop.value
}

// 拖动中
function handleFabTouchMove(e) {
	if (!isDragging.value) return

	if (e && e.preventDefault) {
		e.preventDefault()
	}
	if (e && e.stopPropagation) {
		e.stopPropagation()
	}

	const touch = e.touches[0]
	const deltaX = touch.clientX - dragStartX.value
	const deltaY = touch.clientY - dragStartY.value

	if (Math.abs(deltaX) > 5 || Math.abs(deltaY) > 5) {
		hasMoved.value = true
	}

	let newLeft = dragStartLeft.value + deltaX
	let newTop = dragStartTop.value + deltaY

	newLeft = Math.max(0, Math.min(newLeft, screenWidth - currentBtnWidth.value))
	newTop = Math.max(60, Math.min(newTop, screenHeight - currentBtnHeight.value - 50))

	fabLeft.value = newLeft
	fabTop.value = newTop
}

// 拖动结束
function handleFabTouchEnd() {
	isDragging.value = false
	// 标记 touch 已处理，屏蔽紧随其后浏览器合成的 click 事件，避免移动端双触发
	markTouchHandled()

	if (!hasMoved.value) {
		if (!isExpanded.value) {
			expand()
		} else {
			openChat()
		}
		return
	}

	const btnCenterX = fabLeft.value + currentBtnWidth.value / 2
	const screenCenterX = screenWidth / 2

	if (btnCenterX < screenCenterX) {
		fabLeft.value = 0
		fabSide.value = 'left'
		uni.setStorageSync('aiButtonSide', 'left')
	} else {
		fabLeft.value = screenWidth - currentBtnWidth.value
		fabSide.value = 'right'
		uni.setStorageSync('aiButtonSide', 'right')
	}

	uni.setStorageSync('aiButtonY', fabTop.value)
}

// 展开/收起
function expand() {
	isExpanded.value = true
	nextTick(() => {
		if (fabSide.value === 'right') {
			fabLeft.value = screenWidth - LARGE_BTN_WIDTH
		} else {
			fabLeft.value = 0
		}
	})
}

function collapse() {
	isExpanded.value = false
	nextTick(() => {
		if (fabSide.value === 'right') {
			fabLeft.value = screenWidth - SMALL_BTN_WIDTH
		} else {
			fabLeft.value = 0
		}
	})
}

// 重置到初始状态
function resetToInitial() {
	destroyAsr()
	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false
	interviewSession.stopListening(true)
	syncUnreadMessageCountToTabBarBadge()

	// 关闭弹窗和展开状态
	isChatOpen.value = false
	isExpanded.value = false
}

// 聊天状态
const chatList = ref([
	{
		id: 1,
		role: 'ai',
		content: assistantWelcome,
		action: null
	}
])
const isListening = ref(false)
const inputText = ref('')
const scrollTop = ref(0)
const isSending = ref(false)
const isCareerAnalyzing = ref(false)
const lastUserMessage = ref('')
const defaultLoadingText = '青灵正在思考...'
const loadingText = ref(defaultLoadingText)
// 处于"等待输入昵称按姓名查找"状态时，保存待执行的 find_user 动作，下一条文本直接按姓名查找
const pendingNameSearch = ref(null)

// ASR 语音识别
const {
	isRecording,
	recognizedText,
	recordingState,
	recordingStatusText,
	isConnecting,
	isRecognizing,
	handleTouchStart,
	handleTouchMove,
	handleTouchEnd,
	destroyAsr,
} = useAsrVoice({
	debugTag: 'AI-FAB',
	isSending: () => isSending.value || isCareerAnalyzing.value,
	onSend: (text) => {
		inputText.value = text
		sendText()
	},
	onAppend: (text) => {
		const combined = (inputText.value + ' ' + text).trim()
		if (combined.length > 200) {
			uni.showToast({ title: '追加后内容超过200字', icon: 'none' })
			return
		}
		inputText.value = combined
	},
})

// ---- 访谈模式 ----
// 助手与访谈共用同一个弹窗，靠 assistantMode 切换；访谈态使用连续监听 + 后端断句判定。
const assistantMode = ref('normal')
const interviewOwner = ref({ target_uid: '', nickname: '', avatar: '' })
const interviewOwnerOptions = ref([])
const interviewOwnerVisible = ref(false)
const interviewOwnerLoading = ref(false)
// 进入访谈前用户自己的朗读偏好，退出访谈时还原，避免把"访谈必须朗读"写进普通模式
let voiceEnabledBeforeInterview = null

const interviewSession = useInterviewSession({
	debugTag: 'AI-FAB-INTERVIEW',
	getRecentHistory: (limit) => chatList.value
		.filter(item => item && item.mode === 'interview' && (item.role === 'user' || item.role === 'ai') && String(item.content || '').trim())
		.slice(-limit)
		.map(item => ({ role: item.role, content: item.content })),
	onComplete: (text) => handleInterviewComplete(text),
	onSpeakHint: (hint) => speakInterviewHint(hint)
})

const interviewListenText = computed(() => {
	if (interviewSession.isJudging.value) return '正在判断…'
	if (interviewSession.isListening.value) return '正在听你说 · 点按暂停'
	return '点按开始访谈'
})

const interviewDockHint = computed(() => {
	if (isSending.value) return '青灵正在整理，稍等一下…'
	if (interviewSession.isJudging.value) return '正在判断这句话说完没有…'
	if (interviewSession.phase.value === 'merging') return '继续说，我在记…'
	if (!interviewSession.isListening.value) return '点一下开始，说完停顿一下就好'
	return '想到哪说到哪，我会把话接起来'
})

function getMyInterviewOwner() {
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	const allUserinfo = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo) || {}
	const info = allUserinfo[myUid]?.data || {}
	return {
		target_uid: myUid,
		nickname: info.nickname || info.username || '我',
		avatar: info.avatar_display_url || info.avatar || info.avatar_url || ''
	}
}

function ensureInterviewOwner() {
	if (String(interviewOwner.value?.target_uid || '').trim()) return
	interviewOwner.value = getMyInterviewOwner()
}

function interviewOwnerTypeText(type) {
	const map = { self: '本人', virtual: '虚拟用户', managed: '被管理用户' }
	return map[type] || '用户'
}

async function openInterviewOwnerPicker() {
	interviewOwnerVisible.value = true
	if (interviewOwnerOptions.value.length || interviewOwnerLoading.value) return
	interviewOwnerLoading.value = true
	try {
		const response = await httpRequest('/ai_avatar/target_candidates', {}, { method: 'GET', showErrorToast: false })
		if (response.code === 200 && response.data) {
			interviewOwnerOptions.value = Array.isArray(response.data.candidates) ? response.data.candidates : []
		}
	} catch (error) {
		console.warn('[INTERVIEW] 加载可记录对象失败', error)
	} finally {
		interviewOwnerLoading.value = false
	}
}

function selectInterviewOwner(item) {
	interviewOwnerVisible.value = false
	applyInterviewOwner(item)
}

function applyInterviewOwner(item) {
	const nextUid = String(item?.target_uid || '').trim()
	if (!nextUid || nextUid === interviewOwner.value.target_uid) return
	// 换人必须清空草稿，否则会把这个人没说完的话记到另一个人名下
	interviewSession.stopListening()
	interviewOwner.value = {
		target_uid: nextUid,
		nickname: item.nickname || '未命名',
		avatar: item.avatar || ''
	}
	const tip = addMessage('ai', `好，我们改为记录「${interviewOwner.value.nickname}」的经历。之前没说完的内容已经清空，你接着说吧。`, null, null, { mode: 'interview' })
	startInterviewListeningWhenReady(tip)
}

// 等欢迎语/提示语播完再开麦；如果 TTS 还在忙就隔一会儿重试，避免把自己的播报录进去
function startInterviewListeningWhenReady(message = null, attempt = 0) {
	waitForTtsIdle(message?.audioId).then(() => {
		if (!canInterviewListen()) return
		if (isTtsBusy()) {
			if (attempt < 8) {
				setTimeout(() => startInterviewListeningWhenReady(null, attempt + 1), 800)
			}
			return
		}
		interviewSession.startListening()
	})
}

function addModeDivider(content) {
	chatList.value.push({
		id: `divider_${Date.now()}`,
		role: 'divider',
		content,
		mode: assistantMode.value
	})
	scrollToBottom()
}

function setAssistantMode(next) {
	const target = next === 'interview' ? 'interview' : 'normal'
	if (assistantMode.value === target) return
	// 两套录音不能同时跑：切换前先把按住说话的录音彻底停掉
	destroyAsr()
	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false
	interviewSession.stopListening(true)
	assistantMode.value = target
	if (target === 'interview') {
		ensureInterviewOwner()
		// 访谈必须能听到青灵的回应：进入时临时开启朗读，退出时还原用户原本的偏好
		if (voiceEnabledBeforeInterview === null) voiceEnabledBeforeInterview = voiceEnabled.value
		voiceEnabled.value = true
		nextTick(() => {
			const welcomeMsg = addInterviewWelcome()
			startInterviewListeningWhenReady(welcomeMsg)
		})
	} else {
		if (voiceEnabledBeforeInterview !== null) {
			voiceEnabled.value = voiceEnabledBeforeInterview
			voiceEnabledBeforeInterview = null
		}
		addModeDivider('已回到普通助手')
	}
}

// 进入访谈的欢迎语：同一次会话只发一次，重复切换不重复打扰；发完自动朗读
function addInterviewWelcome() {
	// 从 eventEdit 发布成功返回：先接着邀请用户聊下一段（原访谈页行为）
	if (uni.getStorageSync('interviewPublishSuccess')) {
		uni.removeStorageSync('interviewPublishSuccess')
		uni.removeStorageSync('aiPreFillData')
		return addMessage('ai', '已经成功添加了这段经历，你还想和我聊些什么故事呢？', null, null, { mode: 'interview' })
	}
	if (chatList.value.some(item => item && item.interviewWelcome)) return null
	return addMessage(
		'ai',
		'访谈模式已开启。你想到哪说到哪，我会一段一段接住你的话，等你说完再整理成经历。',
		null,
		null,
		{ mode: 'interview', interviewWelcome: true }
	)
}

function canInterviewListen() {
	return isChatOpen.value && assistantMode.value === 'interview' && !isSending.value && !isCareerAnalyzing.value
}

function isTtsBusy() {
	return Object.keys(ttsStates).some((id) => {
		const state = ttsStates[id]?.state
		return state === TTS_STATE.PLAYING || state === TTS_STATE.SYNTHESIZING
	})
}

function waitForTtsIdle(audioId, timeout = 120000, initialDelay = 400) {
	if (!audioId) return Promise.resolve()
	return new Promise((resolve) => {
		const startedAt = Date.now()
		const tick = () => {
			const state = getTtsState(audioId)
			const busy = state === TTS_STATE.PLAYING || state === TTS_STATE.SYNTHESIZING
			if (!busy || Date.now() - startedAt > timeout) {
				resolve()
				return
			}
			setTimeout(tick, 250)
		}
		// 先等一下，给合成状态一点时间进入 SYNTHESIZING，否则会误判为“已经播完”
		setTimeout(tick, initialDelay)
	})
}

async function speakInterviewHint(hint) {
	const text = String(hint || '').trim()
	if (!text || !voiceEnabled.value) return
	if (!interviewSession.isListening.value) return
	// 播报前先停录音，避免把提示音录进去；播完再恢复
	interviewSession.pause()
	const audioId = generateAudioId()
	try {
		await play(audioId, text)
		await waitForTtsIdle(audioId)
	} catch (error) {
		console.warn('[INTERVIEW] 提示播报失败', error)
	} finally {
		if (canInterviewListen()) interviewSession.resume()
	}
}

function buildInterviewHistory() {
	const list = chatList.value.filter(item => item && item.mode === 'interview'
		&& (item.role === 'user' || item.role === 'ai')
		&& String(item.content || '').trim() && !item.action)
	const maxChars = APP_CONFIG.aiContextMaxChars || 12000
	const history = []
	let totalChars = 0
	for (let i = list.length - 1; i >= 0; i -= 1) {
		const length = String(list[i].content).length
		if (totalChars + length > maxChars) break
		history.unshift({ role: list[i].role, content: list[i].content })
		totalChars += length
	}
	return history.slice(-30)
}

function toggleInterviewListening() {
	if (isSending.value || interviewSession.isJudging.value) {
		uni.showToast({ title: '青灵正在整理，稍等一下', icon: 'none' })
		return
	}
	if (interviewSession.isListening.value) {
		// 暂停时保留草稿，方便下次接着记
		interviewSession.stopListening(true)
		return
	}
	if (!canInterviewListen()) return
	interviewSession.startListening()
}

function handleInterviewSubmitNow() {
	if (isSending.value) return
	interviewSession.submitNow()
}

async function handleInterviewComplete(text) {
	if (isSending.value) return
	isSending.value = true
	lastUserMessage.value = text
	isListening.value = true
	loadingText.value = '青灵正在整理这段经历…'
	addMessage('user', text)

	const pages = getCurrentPages()
	const currentPath = pages.length ? pages[pages.length - 1].route : ''
	const params = {
		message: text,
		pagePath: currentPath || 'pages/career/career',
		interview: true,
		target_uid: String(interviewOwner.value?.target_uid || '').trim()
	}
	const history = buildInterviewHistory()
	if (history.length) params.history = history

	let replyMessage = null
	try {
		const response = await httpRequest('/ai/chat', params, { showErrorToast: false, timeout: 60000 })
		if (response.code === 200) {
			const aiResponse = response.data || {}
			replyMessage = addMessage('ai', aiResponse.content || '抱歉，我没听懂', aiResponse.action || null)
		} else {
			replyMessage = addMessage('ai', response.message || '服务暂时不可用，请稍后再试')
		}
	} catch (error) {
		replyMessage = addMessage('ai', '网络连接失败，请检查网络后重试')
	} finally {
		isListening.value = false
		loadingText.value = defaultLoadingText
		isSending.value = false
	}

	// 等朗读播完再恢复监听，否则会把自己的播报当成用户说话
	await waitForTtsIdle(replyMessage?.audioId)
	if (canInterviewListen() && !isTtsBusy()) interviewSession.resume()
}

// 打开聊天弹窗
function openChat(hintMessage = '') {
	isChatOpen.value = true
	refreshUnreadMessageCount().catch(() => {})
	loadHistory()
	loadVoiceEnabledPref()
	if (hintMessage) {
		addMessage('ai', hintMessage)
	}
	nextTick(() => {
		setTimeout(scrollToBottom, 300)
		// 从其它入口带着访谈态打开时，自动进入监听（欢迎语播完再开麦）
		if (assistantMode.value === 'interview') {
			ensureInterviewOwner()
			setTimeout(() => {
				const welcomeMsg = addInterviewWelcome()
				startInterviewListeningWhenReady(welcomeMsg)
			}, 400)
		}
	})
}

function goToMessagePage() {
	closeChat()
	setTimeout(() => {
		uni.navigateTo({ url: '/pages/message/message' })
	}, 200)
}

function loadHistory() {
	try {
		const saved = uni.getStorageSync('aiChatHistory')
		if (saved) {
			const parsed = JSON.parse(saved)
			if (Array.isArray(parsed) && parsed.length > 0) {
				const list = parsed.slice(-APP_CONFIG.aiHistoryMaxRounds * 2)
				backfillAudioIdsForHistory(list)
				chatList.value = list
				return
			}
		}
	} catch (e) {}
	const welcome = [{
		id: 1,
		role: 'ai',
		content: assistantWelcome,
		action: null,
		audioId: generateAudioId(),
	}]
	chatList.value = welcome
	performCacheHousekeeping()
}

function saveHistory() {
	try {
		const maxItems = APP_CONFIG.aiHistoryMaxRounds * 2
		// 模式分隔提示只是展示用，不写入本地历史
		const toSave = chatList.value.filter(item => item && item.role !== 'divider').slice(-maxItems)
		// 保存前顺便跑一次缓存淘汰，保证只保留当前活跃 audioId
		performCacheHousekeeping()
		// 历史里不需要存 UI 派生字段（按钮/action 等可保存），但 audioId 必须保留
		const serializable = toSave.map((m) => ({
			id: m.id,
			role: m.role,
			content: m.content,
			action: m.action || null,
			buttons: m.buttons || null,
			audioId: m.audioId || '',
			mode: m.mode || 'normal',
			interviewWelcome: !!m.interviewWelcome,
			_pendingAction: m._pendingAction || null,
			_searchName: m._searchName || '',
		}))
		uni.setStorageSync('aiChatHistory', JSON.stringify(serializable))
	} catch (e) {}
}

// 清空聊天历史：重置为默认欢迎消息并清除本地缓存
function clearChatHistory() {
	uni.showModal({
		title: '清空聊天记录',
		content: '确定要清空当前所有聊天记录吗？（对应语音缓存也会一并清理）',
		confirmText: '清空',
		cancelText: '取消',
		success: (res) => {
			if (!res.confirm) return
			// 先把当前全部 audioId 从缓存里移除
			try {
				(chatList.value || []).forEach((m) => {
					if (m && m.audioId) ttsFileCache.removeAudio(m.audioId)
				})
			} catch (_) {}
			// 停止任何正在播放的语音
			try { stopCurrent() } catch (_) {}
			uni.removeStorageSync('aiChatHistory')
			loadHistory()
			pendingNameSearch.value = null
			lastUserMessage.value = ''
			inputText.value = ''
			scrollToBottom()
		}
	})
}

// 关闭聊天弹窗
function closeChat() {
	destroyAsr()
	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false
	isChatOpen.value = false
	// 访谈监听一并停掉，草稿保留，下次打开还能接着记
	interviewSession.stopListening(true)
	// 关闭弹窗时停止播放（不删除缓存），避免后台继续朗读
	try { stopCurrent() } catch (_) {}
}

// 滚动到底部
function scrollToBottom() {
	const scroll = () => {
		uni.createSelectorQuery()
			.in(instance?.proxy || null)
			.select('.chat-list')
			.boundingClientRect((rect) => {
				if (rect && rect.height) {
					scrollTop.value = rect.height
				} else {
					scrollTop.value = 99999
				}
			})
			.exec()
	}
	nextTick(() => {
		scroll()
		setTimeout(scroll, 100)
		setTimeout(scroll, 300)
	})
}

function addMessage(role, content, action = null, buttons = null, extra = {}) {
	const audioId = assignAudioIdForMessage(role, content)
	const msg = {
		id: Date.now() + Math.random(),
		role,
		content,
		action,
		buttons,
		audioId,
		mode: extra.mode || assistantMode.value,
		interviewWelcome: !!extra.interviewWelcome,
		_pendingAction: extra._pendingAction || null,
		_searchName: extra._searchName || ''
	}
	chatList.value.push(msg)
	scrollToBottom()
	saveHistory()

	// AI 消息加入后：若开启语音回复开关则自动朗读
	if (voiceEnabled.value && role === 'ai' && audioId && String(content || '').trim()) {
		// 不阻塞 UI；失败仅记录日志，不回吐错误
		play(audioId, content).catch((e) => {
			console.warn('[TTS] 自动播放失败', e)
		})
	}
	return msg
}

function clearRecognizedText() {
	recognizedText.value = ''
}

function filterCareerEventsForAnalysis(eventList, action = {}) {
	if (!Array.isArray(eventList) || !eventList.length) {
		return []
	}

	let filtered = [...eventList]
	const analysisScope = String(action.analysisScope || '').trim()
	const eventTag = String(action.eventTag || '').trim()
	const targetDate = String(action.targetDate || '').trim()
	const startYear = Number(action.startYear)
	const endYear = Number(action.endYear)

	if (analysisScope === 'today' && targetDate) {
		filtered = filtered.filter(item => {
			const startDate = String(item?.start_date || '').trim()
			const endDate = String(item?.end_date || '').trim()
			return startDate === targetDate || endDate === targetDate
		})
	} else if (analysisScope === 'range' && (Number.isFinite(startYear) || Number.isFinite(endYear))) {
		filtered = filtered.filter(item => {
			const startDate = String(item?.start_date || '').trim()
			if (!startDate || startDate.length < 4) {
				return false
			}
			const eventYear = Number(startDate.slice(0, 4))
			if (!Number.isFinite(eventYear)) {
				return false
			}
			if (Number.isFinite(startYear) && eventYear < startYear) {
				return false
			}
			if (Number.isFinite(endYear) && eventYear > endYear) {
				return false
			}
			return true
		})
	}

	if (eventTag) {
		filtered = filtered.filter(item => String(item?.event_tag || '').trim() === eventTag)
	}

	return filtered
}

function estimateAnalysisWaitMinutes(eventList) {
	if (!Array.isArray(eventList) || !eventList.length) {
		return 1
	}
	const totalChars = eventList.reduce((sum, item) => {
		const title = String(item?.title || '')
		const content = String(item?.content || '')
		return sum + title.length + content.length
	}, 0)
	return Math.max(1, Math.min(5, Math.ceil(totalChars / 5000)))
}

function isCareerAnalysisActionDisabled(action) {
	return !!(action && action.type === 'career_analysis' && isCareerAnalyzing.value)
}

// 发送文字
async function sendText() {
	const text = inputText.value.trim()
	if (!text || isSending.value || isCareerAnalyzing.value) return

	if (text.length > 200) {
		uni.showToast({ title: '输入内容不能超过200字', icon: 'none' })
		return
	}

	// 若处于"等待输入昵称按姓名查找"状态，直接把本次输入当作昵称做按名查找，不再走 AI 对话识别
	if (pendingNameSearch.value) {
		const pending = pendingNameSearch.value
		pendingNameSearch.value = null
		isSending.value = true
		inputText.value = ''
		lastUserMessage.value = text
		addMessage('user', text)
		isListening.value = true
		try {
			await handleFindUser({ ...pending, appellation: '', searchName: text })
		} finally {
			isSending.value = false
			isListening.value = false
			loadingText.value = defaultLoadingText
		}
		return
	}

	isSending.value = true
	inputText.value = ''
	lastUserMessage.value = text
	addMessage('user', text)
	isListening.value = true
	// 访谈态打字补充时，先停录音，避免把朗读声录进去
	const isInterviewTurn = assistantMode.value === 'interview'
	if (isInterviewTurn) interviewSession.pause()

	const pages = getCurrentPages()
	const currentPath = pages.length ? pages[pages.length - 1].route : ''
	const params = { message: text, pagePath: currentPath }
	if (isInterviewTurn) {
		params.interview = true
		params.target_uid = String(interviewOwner.value?.target_uid || '').trim()
		const interviewHistory = buildInterviewHistory()
		if (interviewHistory.length) params.history = interviewHistory
	}
	const fc = aiFormContext.value
	if (fc && (fc.title || fc.content)) {
		params.formContext = { title: fc.title, content: fc.content }
	}
	const pc = aiPageContext.value
	if (pc && (pc.share_id || pc.target_uid)) {
		params.pageContext = { page: pc.page, share_id: pc.share_id || '', target_uid: pc.target_uid || '', target_nickname: pc.target_nickname || '' }
	}
	if (!isInterviewTurn && chatList.value.length > 2) {
		const maxChars = APP_CONFIG.aiContextMaxChars
		const validItems = chatList.value
			.filter(item => !item.isLoading && !item.isUnreadReminder && item.role
				&& item.role !== 'divider' && item.mode !== 'interview' && item.content)
		const history = []
		let totalChars = 0
		for (let i = validItems.length - 1; i >= 0; i--) {
			const item = validItems[i]
			const contentLen = String(item.content || '').length
			if (totalChars + contentLen > maxChars) break
			history.unshift({
				role: item.role,
				content: item.content
			})
			totalChars += contentLen
		}
		if (history.length > 0) {
			params.history = history
		}
	}

	try {
		loadingText.value = defaultLoadingText
		const response = await httpRequest('/ai/chat', params, { showErrorToast: false, timeout: 60000 })

		isListening.value = false
		loadingText.value = defaultLoadingText
		isSending.value = false

		if (response.code === 200) {
			const aiResponse = response.data || {}
			const action = aiResponse.action || null
			if (action && action.type === 'career_analysis') {
				action.userMessage = text
			}
			if (action && action.type === 'find_user') {
			const findLabel = String(action.appellation || action.searchName || '').trim()
			action.label = findLabel ? `查找${findLabel}` : '查找'
		}
		// 润色完成：暂存润色结果，点击「应用润色」按钮时就地回填表单
		if (action && action.type === 'apply_polish' && (action.polishedTitle || action.polishedContent)) {
			pendingPolishData.value = {
				title: (action.polishedTitle || '').slice(0, 30),
				content: (action.polishedContent || '').slice(0, 300)
			}
		}
		addMessage('ai', aiResponse.content || '抱歉，我没听懂', action)
		} else {
			addMessage('ai', response.message || '服务暂时不可用，请稍后再试')
		}
	} catch (error) {
		isListening.value = false
		loadingText.value = defaultLoadingText
		isSending.value = false
		addMessage('ai', '网络连接失败，请检查网络')
	}

	// 访谈态：等这条回复的朗读播完再恢复监听
	if (isInterviewTurn) {
		const lastAiMessage = [...chatList.value].reverse().find(item => item.role === 'ai')
		await waitForTtsIdle(lastAiMessage?.audioId)
		if (canInterviewListen() && !isTtsBusy()) interviewSession.resume()
	}
}

// 生涯分析
async function handleCareerAnalysis(action, targetUidParam = '') {
	if (isCareerAnalyzing.value) {
		uni.showToast({ title: '正在分析，请稍候', icon: 'none' })
		return
	}
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	const analyzeUid = targetUidParam || myUid
	if (!analyzeUid) {
		addMessage('ai', '请先登录后再使用生涯分析功能')
		return
	}

	isCareerAnalyzing.value = true
	isListening.value = true

	try {
		const careerResponse = await httpRequest('/get_career_list', {
			get_uid: analyzeUid,
			id: analyzeUid,
			uid: analyzeUid,
			of_type: 'user',
			content_preview_limit: 800
		}, { showErrorToast: false, timeout: 60000 })

		if (careerResponse.code !== 200) {
			isListening.value = false
			addMessage('ai', careerResponse.message || '获取生涯数据失败，请稍后再试')
			return
		}

		const rawEventList = careerResponse.event_list || []

		if (careerResponse.career_access === 'denied') {
			isListening.value = false
			loadingText.value = defaultLoadingText
			addMessage('ai', careerResponse.message || '你没有权限查看该成员的生涯')
			return
		}

		if (!rawEventList.length) {
			isListening.value = false
			loadingText.value = defaultLoadingText
			addMessage('ai', '你还没有记录任何生涯经历，快去生涯页面记录你的故事吧～')
			return
		}

		const filteredRawEventList = filterCareerEventsForAnalysis(rawEventList, action)
		if (!filteredRawEventList.length) {
			isListening.value = false
			loadingText.value = defaultLoadingText
			addMessage('ai', '青灵暂时没有找到符合这次分析条件的生涯经历。')
			return
		}

		const estimatedMinutes = estimateAnalysisWaitMinutes(filteredRawEventList)
		loadingText.value = `青灵正在翻阅你的生涯记录生成总结，大约需要${estimatedMinutes}分钟分析完成，请等待`

		const eventList = filteredRawEventList.map(item => {
			const { media_list, share_uids, invite_uids, designated_uid, ...rest } = item
			return rest
		})

		const analysisResponse = await httpRequest('/ai/career_analysis', {
			message: action.userMessage || lastUserMessage.value || '',
			eventList,
			analysisScope: action.analysisScope || '',
			startYear: action.startYear || '',
			endYear: action.endYear || '',
			eventTag: action.eventTag || '',
			targetDate: action.targetDate || ''
		}, { showErrorToast: false, timeout: 120000 })

		isListening.value = false
		loadingText.value = defaultLoadingText

		if (analysisResponse.code === 200 && analysisResponse.data) {
			addMessage('ai', analysisResponse.data.content || '分析完成，但未能生成内容')
		} else {
			addMessage('ai', analysisResponse.message || '生涯分析失败，请稍后再试')
		}
	} catch (error) {
		isListening.value = false
		loadingText.value = defaultLoadingText
		addMessage('ai', '网络连接失败，请检查网络')
	} finally {
		isCareerAnalyzing.value = false
	}
}

function handleScrollToDate(action) {
	// year/month 为空时兜底取 targetYear/targetMonth（模型可能混用两套字段）
	const year = Number(action.year) || Number(action.targetYear) || 0
	const month = Number(action.month) || Number(action.targetMonth) || 0
	if (!year) {
		addMessage('ai', '请告诉青灵想查看哪一年的事件～')
		return
	}
	closeChat()
	// 当前在生涯相关页面时直接广播滚动；否则写入跳转参数并切换到生涯页，由生涯页 onShow 读取滚动
	const pages = getCurrentPages()
	const currentRoute = pages.length ? String(pages[pages.length - 1].route || '') : ''
	if (currentRoute.startsWith('pages/career/')) {
		uni.$emit('ai-scroll-to-date', { year, month })
		uni.showToast({ title: `已跳转到${year}年${month ? month + '月' : ''}`, icon: 'none' })
		return
	}
	uni.setStorageSync('aiCareerNavigateParams', { targetYear: year, targetMonth: month || '' })
	uni.switchTab({ url: '/pages/career/career' })
	uni.showToast({ title: `已跳转到${year}年${month ? month + '月' : ''}`, icon: 'none' })
}

async function handleFindUser(action) {
	// 称谓找人（妈妈/爸爸/二姑/爷爷等），走家族关系定位
	const appellation = action.appellation || ''
	if (appellation) {
		await handleFindUserByAppellation(action, appellation)
		return
	}

	const searchName = action.searchName || ''
	if (!searchName) {
		addMessage('ai', '没有找到要查找的用户名字')
		return
	}

	try {
		// 1. 获取全部可管理用户
		const userRes = await httpRequest('/ai/find_users', {
			searchName: ''
		}, { showErrorToast: false })

		if (userRes.code !== 200 || !userRes.data) {
			addMessage('ai', '查找用户失败，请稍后再试')
			return
		}

		const users = userRes.data.users || []
		if (users.length === 0) {
			addMessage('ai', '你还没有任何可管理的用户，请先在发现页添加。')
			return
		}

		// 2. 用 AI 智能匹配
		const matchRes = await httpRequest('/ai/match_user', {
			searchName,
			users
		}, { showErrorToast: false })

		if (matchRes.code === 200 && matchRes.data) {
			if (matchRes.data.matched && matchRes.data.user) {
				// AI 匹配到了，让用户确认
				const matchedUser = matchRes.data.user
				const buttons = [{
					text: `是 ta，${matchedUser.nickname}`,
					nickname: matchedUser.nickname,
					uid: matchedUser.uid,
					avatar: '',
					type: 'confirm'
				}, {
					text: '不是，看看其他人',
					type: 'show_all'
				}]
				addMessage('ai', `找到啦，你说的「${searchName}」是「${matchedUser.nickname}」对吗？`, null, buttons, { _pendingAction: action, _searchName: searchName })
			} else {
				// AI 没匹配到，展示全部用户
				showAllUsersAsButtons(action, searchName, users)
			}
		} else {
			// 匹配服务失败，展示全部用户
			showAllUsersAsButtons(action, searchName, users)
		}
	} catch (error) {
		addMessage('ai', '网络连接失败，请检查网络')
	}
}

async function handleFindUserByAppellation(action, appellation) {
	try {
		const res = await httpRequest('/ai/find_user_by_appellation', {
			appellation
		}, { showErrorToast: false })

		if (res.code !== 200 || !res.data) {
			addMessage('ai', '称谓找人失败，请稍后再试')
			return
		}

		const users = res.data.users || []
		if (users.length === 0) {
			addMessage('ai', `青灵没能在族谱里找到「${appellation}」，你可以告诉我 ta 的姓名，我帮你再找找～`)
			return
		}

		if (users.length === 1) {
			const u = users[0]
			const buttons = [{
				text: `是 ta，${u.nickname}`,
				nickname: u.nickname,
				uid: u.uid,
				avatar: u.avatar || '',
				type: 'confirm'
			}, {
				text: '不是，看看其他人',
				type: 'show_all'
			}]
			addMessage('ai', `找到啦，你说的「${appellation}」是「${u.nickname}」对吗？`, null, buttons, { _pendingAction: action, _searchName: appellation })
		} else {
			const buttons = users.map(u => ({
				text: u.relation ? `${u.relation}（${u.nickname}）` : u.nickname,
				nickname: u.nickname,
				uid: u.uid,
				avatar: u.avatar,
				type: 'confirm'
			}))
			buttons.push({ text: '都不是，看看其他人', type: 'show_all' })
			addMessage('ai', `「${appellation}」可能指的是这几位，你找的是哪一位？`, null, buttons, { _pendingAction: action, _searchName: appellation })
		}
	} catch (error) {
		addMessage('ai', '网络连接失败，请检查网络')
	}
}

function showAllUsersAsButtons(action, searchName, users) {
	const buttons = users.map(u => ({
		text: u.nickname,
		uid: u.uid,
		avatar: u.avatar,
		type: 'confirm'
	}))
	addMessage('ai', `没有找到「${searchName}」，下面是你的联系人列表，看看 ta 是哪一个？`, null, buttons, { _pendingAction: action, _searchName: searchName })
}

function handleButtonClick(btn, message) {
	if (btn.type === 'confirm') {
		// 用户已做出选择，清空候选按钮并清除残留的"查找xx"动作按钮，避免重复查找
		message.buttons = null
		clearFindUserActions()
		const user = { uid: btn.uid, nickname: btn.nickname || btn.text, avatar: btn.avatar || '' }
		confirmUserSelect(user, message._pendingAction)
	} else if (btn.type === 'show_all') {
		// 用户说"不对"，清除候选按钮并进入"等待输入昵称按姓名查找"状态，下一条文本直接按姓名查找
		message.buttons = null
		const searchName = message._searchName || ''
		pendingNameSearch.value = message._pendingAction || null
		addMessage('ai', `抱歉，请告诉我「${searchName}」在小程序中的准确昵称，青灵帮你再找一次～`)
	}
}

// 清除所有残留的"查找xx"（find_user）动作按钮，避免称谓查找流程结束后按钮仍残留并重复触发查找
function clearFindUserActions() {
	chatList.value.forEach(msg => {
		if (msg.action && msg.action.type === 'find_user') {
			msg.action = null
		}
	})
}
function confirmUserSelect(user, action) {
	// 查找用户后，根据用户意图跳转到对应页面
	const targetUid = user.uid
	const targetNickname = user.nickname

	// 用户询问的是对方家庭关系问题（如"有几个孩子"），确认后查询并回答，而不是跳转生涯页
	if (action && action.familyQuestion) {
		queryFamilyQuestion(targetUid, targetNickname, action.familyQuestion)
		return
	}

	// 如果 action 中有 path，则跳转到对应页面并带上 targetUid
	if (action && action.path) {
		// 查看他人经历 → careerView 页面
		const isCareerDetail = action.path === '/pages/career/sub/careerView'
		if (isCareerDetail) {
			openTargetCareerDetail(targetUid, targetNickname)
			return
		}

		// 给他人添加/编辑事件 → eventEdit 页面（无 event_id 为新增，有 event_id 为编辑）
		const isEventEdit = action.path === '/pages/career/sub/eventEdit'
		if (isEventEdit) {
			// 给他人新增事件：把 AI 整理好的标题/正文/日期写入 storage，由 eventEdit onLoad 回填
			if (!action.eventId && (action.title || action.content || action.start_date)) {
				uni.setStorageSync('aiPreFillData', {
					title: action.title || '',
					content: action.content || '',
					start_date: action.start_date || '',
					end_date: action.end_date || '',
					event_tag: action.eventTag || '',
					is_stage: !!action.isStage,
					target_uid: targetUid
				})
			}
			const queryParts = [`uid=${targetUid}`]
			if (action.eventId) queryParts.push(`event_id=${action.eventId}`)
			if (action.eventTag) queryParts.push(`eventTag=${action.eventTag}`)
			if (action.targetYear) {
				const month = action.targetMonth ? String(action.targetMonth).padStart(2, '0') : '01'
				queryParts.push(`selectedDate=${action.targetYear}-${month}-01`)
			}
			if (action.isStage) {
				queryParts.push('isStage=true')
				if (action.endYear) {
					const endMonth = action.endMonth ? String(action.endMonth).padStart(2, '0') : '12'
					queryParts.push(`endDate=${action.endYear}-${endMonth}-01`)
				}
			}
			const eventPath = `/pages/career/sub/eventEdit?${queryParts.join('&')}`
			closeChat()
			setTimeout(() => {
				uni.navigateTo({ url: eventPath })
			}, 200)
			addMessage('ai', `好的，已为「${targetNickname}」打开${action.eventId ? '编辑事件' : '添加事件'}页面`)
			return
		}

		// 其他「查看/切换某人生涯」意图统一跳转到生涯详情页
		openTargetCareerDetail(targetUid, targetNickname)
		return
	}

	// 没有 path 但有分析参数 → 分析他人经历
	if (action && (action.analysisScope || action.eventTag)) {
		addMessage('ai', `好的，青灵正在分析「${targetNickname}」的生涯经历`)
		handleCareerAnalysis(action, targetUid)
		return
	}

	// 找人（无具体动作）→ 打开对方生涯详情页
	openTargetCareerDetail(targetUid, targetNickname)
}

async function openTargetCareerDetail(targetUid, targetNickname) {
	try {
		const response = await httpRequest('/ai/get_user_career_access', {
			target_uid: targetUid
		}, { showErrorToast: false })

		if (response.code !== 200 || !response.data) {
			uni.showToast({ title: '获取生涯权限失败，请稍后重试', icon: 'none' })
			return
		}

		const mode = String(response.data.mode || 'denied').trim()
		const shareId = String(response.data.share_id || '').trim()

		if (mode === 'denied') {
			const msg = String(response.data.message || '').trim() || '暂无权限查看该成员的生涯'
			addMessage('ai', msg)
			return
		}

		if (mode === 'shared' && shareId) {
			closeChat()
			setTimeout(() => {
				uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
			}, 200)
			addMessage('ai', `好的，正在打开「${targetNickname}」分享的生涯`)
			return
		}

		// mode === 'manage' 或 'full'：跳转生涯详情页，正常加载生涯事件
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: `/pages/career/sub/careerView?uid=${targetUid}&type=user` })
		}, 200)
		addMessage('ai', `好的，正在打开「${targetNickname}」的生涯`)
	} catch (error) {
		uni.showToast({ title: '网络连接失败，请检查网络', icon: 'none' })
	}
}

// 查询并回答对方家庭成员的家庭关系问题（如"有几个孩子"）
async function queryFamilyQuestion(targetUid, nickname, question) {
	addMessage('ai', `好的，青灵这就帮「${nickname}」查一下～`)
	try {
		const response = await httpRequest('/ai/family_question', {
			target_uid: targetUid,
			nickname: nickname,
			question: question
		}, { showErrorToast: false })

		if (response.code === 200 && response.data) {
			addMessage('ai', response.data.content || '已为你查询完成')
		} else {
			addMessage('ai', response.message || '家庭关系查询失败，请稍后再试')
		}
	} catch (error) {
		addMessage('ai', '网络连接失败，请检查网络')
	}
}

async function handlePolish(action) {
	try {
		isSending.value = true
		const response = await httpRequest('/ai/polish', {
			message: lastUserMessage.value,
			formContext: aiFormContext.value
		}, { showErrorToast: false })

		if (response.code === 200 && response.data) {
			const polishAction = response.data.action || {}
			if (polishAction.polishedTitle || polishAction.polishedContent) {
				pendingPolishData.value = {
					title: (polishAction.polishedTitle || '').slice(0, 30),
					content: (polishAction.polishedContent || '').slice(0, 300)
				}
				addMessage('ai', response.data.content, {
					type: 'apply_polish',
					label: '应用润色'
				})
			} else {
				addMessage('ai', response.data.content)
			}
		} else {
			addMessage('ai', response.message || '润色失败，请稍后再试')
		}
	} catch (error) {
		addMessage('ai', '网络连接失败，请检查网络')
	} finally {
		isSending.value = false
	}
}

// 执行已确认的写操作（新增生涯/创建胶囊）
async function handleConfirm(action, item) {
	if (isSending.value) return
	const toolName = action.toolName
	const toolArguments = action.toolArguments || {}
	if (!toolName) {
		addMessage('ai', '无法识别要执行的操作，请重试')
		return
	}

	isSending.value = true
	try {
		const response = await httpRequest('/ai/execute', {
			toolName,
			toolArguments
		}, { showErrorToast: false, timeout: 60000 })

		if (response.code === 200 && response.data) {
			if (item) {
				item.action = null
			}
			addMessage('ai', response.data.content || '操作已完成')
		} else {
			addMessage('ai', response.message || '操作失败，请稍后再试')
		}
	} catch (error) {
		addMessage('ai', '网络连接失败，请检查网络')
	} finally {
		isSending.value = false
	}
}

function cancelConfirm(item) {
	if (item) {
		item.action = null
		item.content = (item.content || '') + '\n已取消该操作。'
	}
}

function handleAction(action, item) {
	if (!action) return

	// 模型识别到"进入访谈模式"：当前就是弹窗，直接切到访谈态
	if (action.type === 'enter_interview') {
		item.action = null
		setAssistantMode('interview')
		return
	}

	if (action.type === 'confirm') {
		handleConfirm(action, item)
		return
	}

	if (action.type === 'polish') {
		handlePolish(action)
		return
	}

	if (action.type === 'apply_polish') {
		if (pendingPolishData.value) {
			uni.$emit('ai-polish-content', pendingPolishData.value)
			uni.showToast({ title: '已应用润色', icon: 'success' })
			pendingPolishData.value = null
		}
		return
	}

	if (action.type === 'career_analysis') {
		handleCareerAnalysis(action, action.targetUid || (aiPageContext.value?.target_uid || ''))
		return
	}

	if (action.type === 'find_user') {
		item.action = null
		handleFindUser(action)
		return
	}

	if (action.type === 'scrollToDate') {
		handleScrollToDate(action)
		return
	}

	if (!action.path) return

	const isCapsuleCreate = action.path === '/pages/discover/timeCapsule/create'
	const isCareerPage = action.path === '/pages/career/career'
	const isEventEdit = action.path === '/pages/career/sub/eventEdit'
	const isEventDetail = action.path === '/pages/career/sub/eventDetail'
	const hasCareerParams = action.targetYear || action.targetMonth || action.viewMode || action.eventTag

	// 写操作跳转表单页：把标题/内容等预填信息写入 storage，由目标页 onLoad 读取回填
	if ((isEventEdit && (action.title !== undefined || action.content !== undefined || action.start_date)) ||
		(isCapsuleCreate && (action.title !== undefined || action.content !== undefined || action.unlock_date))) {
		uni.setStorageSync('aiPreFillData', {
			title: action.title || '',
			content: action.content || '',
			start_date: action.start_date || '',
			end_date: action.end_date || '',
			event_tag: action.event_tag || '',
			is_stage: !!action.is_stage,
			target_uid: action.target_uid || '',
			unlock_date: action.unlock_date || '',
			// 访谈态整理出的经历：eventEdit 据此隐藏 AI 入口并在发布成功后回写标记
			from_interview: assistantMode.value === 'interview'
		})
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: isEventEdit ? '/pages/career/sub/eventEdit' : action.path })
		}, 200)
		return
	}

	if (isCapsuleCreate && action.capsuleYear) {
		const capsulePath = `${action.path}?capsuleYear=${action.capsuleYear}`
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: capsulePath })
		}, 200)
		return
	}

	// 添加/编辑事件：传递日期、事件标签等参数
	if (isEventEdit && (action.targetYear || action.eventTag || action.isStage)) {
		const queryParts = []
		if (action.eventTag) queryParts.push(`eventTag=${action.eventTag}`)
		if (action.targetYear) {
			const month = action.targetMonth ? String(action.targetMonth).padStart(2, '0') : '01'
			queryParts.push(`selectedDate=${action.targetYear}-${month}-01`)
		}
		if (action.isStage) {
			queryParts.push(`isStage=true`)
			if (action.endYear) {
				const endMonth = action.endMonth ? String(action.endMonth).padStart(2, '0') : '12'
				queryParts.push(`endDate=${action.endYear}-${endMonth}-01`)
			}
		}
		const eventPath = queryParts.length ? `/pages/career/sub/eventEdit?${queryParts.join('&')}` : '/pages/career/sub/eventEdit'
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: eventPath })
		}, 200)
		return
	}

	// 事件详情：必须携带 event_id，可选 uid
	if (isEventDetail && action.eventId) {
		const queryParts = [`event_id=${encodeURIComponent(action.eventId)}`]
		if (action.targetUid) queryParts.push(`uid=${encodeURIComponent(action.targetUid)}`)
		const eventPath = `${action.path}?${queryParts.join('&')}`
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: eventPath })
		}, 200)
		return
	}

	// 编辑事件：必须携带 event_id（目标页需要才能加载）
	if (isEventEdit && action.eventId) {
		const queryParts = [`event_id=${encodeURIComponent(action.eventId)}`]
		if (action.targetUid) queryParts.push(`uid=${encodeURIComponent(action.targetUid)}`)
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: `${action.path}?${queryParts.join('&')}` })
		}, 200)
		return
	}

	// 消息详情：必须携带 message_id
	if (action.path === '/pages/message/messageDetail' && action.messageId) {
		closeChat()
		uni.navigateTo({ url: `${action.path}?message_id=${encodeURIComponent(action.messageId)}` })
		return
	}

	// 胶囊详情：必须携带 capsule_id
	if (action.path === '/pages/discover/timeCapsule/detail' && action.capsuleId) {
		closeChat()
		uni.navigateTo({ url: `${action.path}?capsule_id=${encodeURIComponent(action.capsuleId)}` })
		return
	}

	// 共享生涯：必须携带 share_id
	if (action.path === '/pages/career/shareView' && action.shareId) {
		closeChat()
		uni.navigateTo({ url: `${action.path}?share_id=${encodeURIComponent(action.shareId)}` })
		return
	}

	// 生涯详情：查看他人带 uid，查看组织生涯带 org_id + type=organization
	if (action.path === '/pages/career/sub/careerDetail' && (action.targetUid || action.orgId)) {
		const queryParts = []
		if (action.orgId) {
			queryParts.push(`org_id=${encodeURIComponent(action.orgId)}`)
			queryParts.push('type=organization')
		} else {
			queryParts.push(`uid=${encodeURIComponent(action.targetUid)}`)
		}
		closeChat()
		setTimeout(() => {
			uni.navigateTo({ url: `${action.path}?${queryParts.join('&')}` })
		}, 200)
		return
	}

	if (isCareerPage && hasCareerParams) {
		const careerParams = {}
		if (action.targetYear) careerParams.targetYear = action.targetYear
		if (action.targetMonth) careerParams.targetMonth = action.targetMonth
		if (action.viewMode) careerParams.viewMode = action.viewMode
		if (action.eventTag) careerParams.eventTag = action.eventTag
		uni.setStorageSync('aiCareerNavigateParams', careerParams)
	}

	closeChat()

	setTimeout(() => {
		if (action.type === 'navigate') {
			uni.navigateTo({ url: action.path })
		} else if (action.type === 'switchTab') {
			uni.switchTab({ url: action.path })
		} else if (action.type === 'reLaunch') {
			uni.reLaunch({ url: action.path })
		}
	}, 200)
}

onMounted(() => {
	calcChatPopupHeight()
	if (!props.hideTrigger) {
		initPosition()
		uni.onWindowResize?.(initPosition)
	}
	syncUnreadMessageCountToTabBarBadge()
	loadVoiceEnabledPref()
	performCacheHousekeeping()
	uni.$on('tts:quota-exhausted', handleTtsQuotaExhausted)
})

onUnmounted(() => {
	if (!props.hideTrigger) uni.offWindowResize?.(initPosition)
	destroyAsr()
	interviewSession.destroy()
	try { destroyTts() } catch (_) {}
	try { stopCurrent() } catch (_) {}
	uni.$off('tts:quota-exhausted', handleTtsQuotaExhausted)
})

// 其它入口（AI 整页、事件表单）唤起访谈态：直接调用该实例方法
function openInterviewMode(payload = {}) {
	const targetUid = String(payload?.target_uid || '').trim()
	if (targetUid) {
		interviewOwner.value = {
			target_uid: targetUid,
			nickname: payload.nickname || '未命名',
			avatar: payload.avatar || ''
		}
	}
	openChat()
	setAssistantMode('interview')
}

defineExpose({ resetToInitial, openChat, openInterviewMode, setAssistantMode })
</script>

<style scoped>
/* 小图标 */
.ai-fab-small {
	position: fixed;
	z-index: 9998;
}

.ai-fab-small-inner {
	width: 100%;
	height: 100%;
	border-radius: 16rpx;
	background: linear-gradient(135deg, #386b60 0%, #295448 100%);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 4rpx;
	box-shadow: 0 4rpx 12rpx rgba(52, 104, 95, 0.2);
	transition: all 0.3s ease;
	position: relative;
}

.ai-fab-small-inner.fab-left {
	border-radius: 0 16rpx 16rpx 0;
}

.ai-fab-small-inner.fab-right {
	border-radius: 16rpx 0 0 16rpx;
}

.ai-fab-small-inner:active {
	transform: scale(0.9);
}

.ai-fab-symbol {
	width: 70%;
	height: 36%;
}

.ai-fab-small-icon {
	font-size: min(22rpx, 0.75rem);
	font-weight: 700;
	color: #fff;
	line-height: 1.2;
}

/* 展开状态容器 */
.ai-fab-expanded {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	z-index: 9997;
}

/* 全屏遮罩 */
.ai-fab-mask {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: rgba(0, 0, 0, 0.01);
}

/* 大按钮 */
.ai-fab-large {
	position: absolute;
	z-index: 9998;
	animation: fabExpand 0.3s ease;
}

@keyframes fabExpand {
	from {
		transform: scale(0.5);
		opacity: 0;
	}
	to {
		transform: scale(1);
		opacity: 1;
	}
}

.ai-fab-large-inner {
	width: 100%;
	height: 100%;
	border-radius: 50%;
	background: linear-gradient(135deg, #386b60 0%, #295448 100%);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	box-shadow: 0 16rpx 40rpx rgba(52, 104, 95, 0.4);
	position: relative;
}


.ai-fab-large-inner:active {
	transform: scale(0.95);
}

.ai-fab-large-icon {
	width: 60rpx;
	height: 60rpx;
}

.ai-fab-large-text {
	font-size: 22rpx;
	font-weight: 600;
	color: #fff;
}

/* 聊天弹窗 */
.ai-chat-mask {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: rgba(0, 0, 0, 0.5);
	z-index: 9999;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 60rpx 40rpx;
}

.ai-chat-popup {
	width: 100%;
	height: 85vh;
	/* 兜底：可用高度不足时（横屏、小屏、带 tabBar 的页面）不溢出 */
	max-height: calc(100vh - 120rpx);
	background: linear-gradient(180deg, #fbf6ea 0%, #fffaf4 100%);
	border-radius: 32rpx;
	display: flex;
	flex-direction: column;
	animation: popupScaleIn 0.3s ease;
	overflow: hidden;
}

@keyframes popupScaleIn {
	from {
		transform: scale(0.9);
		opacity: 0;
	}
	to {
		transform: scale(1);
		opacity: 1;
	}
}

/* 弹窗头部 */
.chat-header {
	padding: 24rpx 28rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	background: rgba(255, 255, 255, 0.95);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
	position: relative;
}

.chat-header-close {
	position: absolute;
	top: 16rpx;
	right: 20rpx;
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.05);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 28rpx;
	color: #999;
}

.chat-header-left {
	display: flex;
	align-items: center;
	gap: 16rpx;
}

.chat-header-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
}

.chat-header-avatar-img {
	width: 100%;
	height: 100%;
}

.chat-header-info {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.chat-header-name {
	font-size: 30rpx;
	font-weight: 700;
	color: #402417;
}

.chat-header-desc {
	font-size: 20rpx;
	color: #a07f57;
}

.chat-header-ai-label {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 6rpx 16rpx;
	border-radius: 20rpx;
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.15), rgba(138, 75, 42, 0.08));
	margin-top: 8rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.15);
	width: fit-content;
}

.chat-header-ai-label-text {
	font-size: 18rpx;
	color: #8a4b2a;
	font-weight: 500;
	letter-spacing: 2rpx;
}

.chat-header-right {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
	align-items: flex-end;
	margin-right: 60rpx;
}

.chat-header-right-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
}

.chat-header-clear {
	padding: 10rpx 20rpx;
	border-radius: 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.25);
	background: rgba(138, 75, 42, 0.06);
	display: flex;
	align-items: center;
	justify-content: center;
}

.chat-header-clear-text {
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

.chat-item-user .chat-action {
	color: rgba(255, 255, 255, 0.8);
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

.chat-avatar-img {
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

.chat-item-reminder .chat-bubble-reminder {
	max-width: 88%;
	background: linear-gradient(180deg, rgba(255, 248, 240, 0.98) 0%, rgba(255, 242, 230, 0.98) 100%);
	border: 2rpx solid rgba(220, 38, 38, 0.12);
	box-shadow: 0 10rpx 24rpx rgba(220, 38, 38, 0.08);
}

.chat-text {
	font-size: 26rpx;
	line-height: 1.5;
	color: #4a2818;
}

.chat-action-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	margin-top: 12rpx;
	height: 56rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	border-radius: 28rpx;
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.2);
}

.chat-action-btn-text {
	font-size: 24rpx;
	font-weight: 600;
	color: #fff;
}

.chat-action-btn:active {
	transform: scale(0.98);
}

.chat-action-btn-disabled {
	opacity: 0.5;
}

.chat-confirm-actions {
	margin-top: 12rpx;
	display: flex;
	gap: 16rpx;
}

.chat-confirm-actions .chat-action-btn {
	margin-top: 0;
	flex: 1;
}

.chat-action-btn-cancel {
	background: rgba(255, 255, 255, 0.9) !important;
	box-shadow: none !important;
	border: 2rpx solid rgba(138, 109, 59, 0.25);
}

.chat-action-btn-cancel .chat-action-btn-text {
	color: #8a6d3b;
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
	background: rgba(52, 104, 95, 0.08);
	border-radius: 12rpx;
}

.status-left {
	display: flex;
	align-items: center;
}

.status-text {
	font-size: 24rpx;
	font-weight: 600;
	color: #386b60;
}

.status-dots {
	display: flex;
	gap: 8rpx;
}

.status-dots .dot {
	width: 8rpx;
	height: 8rpx;
	border-radius: 50%;
	background: #386b60;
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
	background: linear-gradient(180deg, #386b60 0%, #295448 100%);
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
	border-color: rgba(138, 75, 42, 0.2);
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
	box-shadow: 0 4rpx 16rpx rgba(138, 75, 42, 0.3);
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
	background: rgba(52, 104, 95, 0.1);
	border-radius: 12rpx;
	border: 1rpx solid rgba(52, 104, 95, 0.2);
}

.recognized-text-box.recording-active {
	background: rgba(52, 104, 95, 0.15);
	border-color: rgba(52, 104, 95, 0.3);
}

.recognized-text {
	flex: 1;
	font-size: 24rpx;
	color: #386b60;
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
	line-height: 72rpx;
	padding: 0 28rpx;
	border-radius: 36rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	font-size: 26rpx;
	font-weight: 600;
	color: #fff;
	border: none;
}

.send-btn[disabled] {
	background: #ebe2d6;
	color: #786352;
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
	background: linear-gradient(135deg, #386b60 0%, #295448 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 12rpx 32rpx rgba(52, 104, 95, 0.35);
	transition: all 0.2s ease;
}

.voice-btn:active,
.voice-btn-active {
	transform: scale(0.95);
	box-shadow: 0 6rpx 16rpx rgba(52, 104, 95, 0.4);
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
	width: 42rpx;
	height: 42rpx;
}

.voice-text {
	font-size: 20rpx;
	font-weight: 600;
	color: #fff;
}

/* 消息内联按钮 */
.chat-msg-buttons {
	margin-top: 16rpx;
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.chat-msg-btn {
	display: flex;
	align-items: center;
	padding: 12rpx 20rpx;
	border-radius: 40rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.2);
	background: rgba(255, 255, 255, 0.6);
}

.chat-msg-btn-confirm {
	background: linear-gradient(135deg, rgba(217, 189, 148, 0.35), rgba(217, 189, 148, 0.15));
	border-color: rgba(138, 109, 59, 0.3);
}

.chat-msg-btn-secondary {
	background: rgba(255, 255, 255, 0.4);
	border-color: rgba(138, 109, 59, 0.12);
}

.chat-msg-btn-avatar {
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	margin-right: 10rpx;
	flex-shrink: 0;
	background: rgba(217, 189, 148, 0.2);
}

.chat-msg-btn-text {
	font-size: 24rpx;
	color: #5a3e3e;
	font-weight: 500;
}

/* ---------------- 语音回复开关 ---------------- */
.voice-switch {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 8rpx 12rpx 8rpx 8rpx;
	border-radius: 28rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 2rpx solid rgba(138, 75, 42, 0.15);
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
	width: 22rpx;
	height: 22rpx;
}
.voice-switch-label {
	font-size: 20rpx;
	color: #8a4b2a;
	font-weight: 600;
	letter-spacing: 1rpx;
}

/* ---------------- 每条 AI 消息喇叭按钮 (4 态) ---------------- */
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
.tts-symbol {
	width: 28rpx;
	height: 28rpx;
}
.tts-replay-btn.tts-replay-paused {
	background: rgba(138, 75, 42, 0.12);
	border-color: rgba(138, 75, 42, 0.3);
}
.tts-replay-btn.tts-replay-synthesizing {
	background: rgba(52, 104, 95, 0.1);
	border-color: rgba(52, 104, 95, 0.3);
}
.tts-replay-btn.tts-replay-synthesizing .tts-icon {
	color: #386b60;
}
.tts-replay-btn.tts-replay-error {
	opacity: 0.5;
}
.tts-error-text {
	display: block;
	margin-top: 8rpx;
	font-size: 20rpx;
	line-height: 1.5;
	color: #c45745;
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

/* #ifdef H5 */
/* H5 下隐藏按住说话按钮，仅保留文字输入 + 发送 */
.voice-area {
	display: none;
}

.input-area {
	margin-bottom: 0;
}

/* 弹窗底部抬高，避免被浏览器底部工具栏或 tabbar 占位遮挡 */
.ai-chat-popup {
	height: min(85vh, calc(100vh - 120rpx - max(50px, var(--tab-bar-height, 50px))));
	margin-bottom: max(50px, var(--tab-bar-height, 50px));
}

.bottom-area {
	padding-bottom: calc(20rpx + env(safe-area-inset-bottom, 0px));
}
/* #endif */

/* ---- 模式切换 ---- */
.mode-switch-bar {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
	padding: 12rpx 24rpx;
	background: rgba(255, 255, 255, 0.92);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
}

.mode-switch {
	display: flex;
	padding: 4rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
}

.mode-switch-item {
	padding: 8rpx 28rpx;
	border-radius: 999rpx;
	font-size: 24rpx;
	color: #8a6d3b;
}

.mode-switch-active {
	background: #fffdf8;
	color: #5d4037;
	font-weight: 600;
	box-shadow: 0 2rpx 8rpx rgba(93, 64, 55, 0.12);
}

.mode-switch-tip {
	font-size: 22rpx;
	color: #8a6d3b;
}

/* ---- 访谈态：黛蓝皮肤，与普通助手的暖米色区分 ---- */
.ai-chat-popup.interview-skin {
	background: linear-gradient(180deg, #eef3f8 0%, #e5edf5 100%);
}

.interview-skin .chat-header {
	background: #dbe6f2;
	border-bottom: 1rpx solid rgba(52, 84, 120, 0.16);
}

.interview-skin .mode-switch-bar {
	background: #dbe6f2;
	border-bottom: 1rpx solid rgba(52, 84, 120, 0.16);
}

.interview-skin .mode-switch {
	background: rgba(52, 84, 120, 0.12);
}

.interview-skin .mode-switch-item {
	color: #3f5a78;
}

.interview-skin .mode-switch-active {
	background: #ffffff;
	color: #22303f;
}

.interview-skin .mode-switch-tip {
	color: #3f5a78;
}

.interview-skin .chat-text {
	color: #22303f;
}

.interview-skin .chat-item-user .chat-bubble {
	background: #cfe0f2;
	color: #22303f;
}

.interview-skin .chat-item-user .chat-text {
	color: #22303f;
}

.interview-skin .bottom-area {
	background: #e8eff6;
	border-top: 1rpx solid rgba(52, 84, 120, 0.14);
}

/* ---- 访谈归属条 ---- */
.interview-owner-bar {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 16rpx 24rpx;
	background: #e3ecf5;
	border-bottom: 1rpx solid rgba(52, 84, 120, 0.14);
	flex-shrink: 0;
}

.interview-owner-avatar {
	width: 60rpx;
	height: 60rpx;
	border-radius: 50%;
	background: #cfdcea;
	flex-shrink: 0;
}

.interview-owner-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
	min-width: 0;
}

.interview-owner-title {
	font-size: 26rpx;
	font-weight: 600;
	color: #22303f;
}

.interview-owner-sub {
	font-size: 20rpx;
	color: #5b6b7d;
}

.interview-owner-switch {
	font-size: 22rpx;
	color: #2f5a86;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(47, 90, 134, 0.1);
}

/* ---- 模式切换分隔提示 ---- */
.chat-mode-divider {
	display: flex;
	justify-content: center;
	padding: 8rpx 0;
}

.chat-mode-divider-text {
	font-size: 22rpx;
	color: #8a7c6a;
	background: rgba(255, 255, 255, 0.7);
	padding: 6rpx 18rpx;
	border-radius: 999rpx;
}

/* ---- 访谈底部：草稿 + 监听开关 ---- */
.interview-dock {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	padding-bottom: 8rpx;
}

.interview-draft {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
	padding: 14rpx 18rpx;
	border-radius: 14rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 1rpx dashed rgba(52, 84, 120, 0.34);
}

.interview-draft-label {
	font-size: 20rpx;
	color: #5b6b7d;
}

.interview-draft-text {
	font-size: 24rpx;
	line-height: 1.5;
	color: #22303f;
	max-height: 120rpx;
	overflow: hidden;
}

.interview-manual-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 68rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(47, 90, 134, 0.4);
	background: rgba(255, 255, 255, 0.9);
}

.interview-manual-text {
	font-size: 24rpx;
	color: #2f5a86;
}

.interview-listen-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 14rpx;
	height: 96rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #4a7aa8 0%, #35597f 100%);
}

.interview-listen-active {
	background: linear-gradient(135deg, #3f7a6a 0%, #2f5d52 100%);
}

.interview-listen-busy {
	opacity: 0.7;
}

.interview-listen-text {
	font-size: 26rpx;
	color: #fff;
}

.interview-wave {
	display: flex;
	align-items: center;
	gap: 4rpx;
	height: 36rpx;
}

.interview-wave-bar {
	width: 4rpx;
	height: 8rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.9);
}

.interview-listen-active .interview-wave-bar {
	animation: interviewWave 0.9s ease-in-out infinite;
}

@keyframes interviewWave {
	0%, 100% { height: 8rpx; }
	50% { height: 30rpx; }
}

.interview-dock-hint {
	font-size: 20rpx;
	color: #5b6b7d;
	text-align: center;
}

/* ---- 访谈归属选择弹窗 ---- */
.interview-owner-mask {
	position: fixed;
	inset: 0;
	z-index: 10000;
	background: rgba(20, 33, 48, 0.45);
	display: flex;
	align-items: flex-end;
}

.interview-owner-sheet {
	width: 100%;
	max-height: 70vh;
	background: #f6f9fc;
	border-radius: 28rpx 28rpx 0 0;
	padding: 24rpx 24rpx calc(24rpx + env(safe-area-inset-bottom, 0px));
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.interview-owner-sheet-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.interview-owner-sheet-title {
	font-size: 30rpx;
	font-weight: 600;
	color: #22303f;
}

.interview-owner-sheet-close {
	font-size: 34rpx;
	color: #5b6b7d;
	padding: 0 8rpx;
}

.interview-owner-sheet-list {
	max-height: 56vh;
}

.interview-owner-sheet-empty {
	padding: 40rpx 0;
	text-align: center;
	font-size: 24rpx;
	color: #5b6b7d;
}

.interview-owner-sheet-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 18rpx 16rpx;
	border-radius: 18rpx;
	background: #ffffff;
	margin-bottom: 12rpx;
}

.interview-owner-sheet-item-active {
	border: 1rpx solid rgba(47, 90, 134, 0.5);
}

.interview-owner-sheet-avatar {
	width: 76rpx;
	height: 76rpx;
	border-radius: 50%;
	background: #cfdcea;
	flex-shrink: 0;
}

.interview-owner-sheet-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
	min-width: 0;
}

.interview-owner-sheet-name {
	font-size: 28rpx;
	color: #22303f;
}

.interview-owner-sheet-type {
	font-size: 22rpx;
	color: #5b6b7d;
}

.interview-owner-sheet-check {
	font-size: 30rpx;
	color: #2f5a86;
}
</style>
