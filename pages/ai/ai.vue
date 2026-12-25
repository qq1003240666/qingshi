<template>
	<view class="ai-page">
		<!-- 顶部区域 -->
		<view class="hero-shell">
			<image class="ai-avatar" src="/static/base/qingling.png" mode="aspectFit" />
			<view class="hero-title-box">
				<text class="hero-title vus-fw-700">青灵助手</text>
				<text class="hero-subtitle">AI 生成，仅供参考</text>
			</view>
			<!-- 语音回复开关 -->
			<view
				class="voice-switch"
				@click="toggleVoiceEnabled"
			>
				<view class="voice-switch-track" :class="{ 'voice-switch-on': voiceEnabled }">
					<view class="voice-switch-thumb">
						<image class="voice-switch-icon" :src="voiceEnabled ? '/static/icons/sound.png' : '/static/icons/muted.png'" mode="aspectFit" :aria-label="voiceEnabled ? '语音已开启' : '语音已关闭'" />
					</view>
				</view>
				<text class="voice-switch-label vus-fs-10 vus-fw-600">朗读</text>
			</view>
			<view class="hero-clear-btn" @click="clearChatHistory">
				<text class="hero-clear-btn-text vus-fs-10" style="letter-spacing:2rpx">清空</text>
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
					:class="[`chat-item-${item.role}`, { introduction: atStart }]"
				>
					<view v-if="!atStart" class="chat-avatar">
						<image v-if="item.role === 'user'" :src="currentUserAvatar" mode="aspectFill" />
						<image v-else src="/static/base/qingling.png" mode="aspectFit" />
					</view>
					<view class="chat-bubble">
						<template v-if="atStart">
							<view class="story-cover">
								<image v-if="cover" class="story-art" :src="cover" mode="scaleToFill" lazy-load @error="cover = ''" />
								<template v-else>
									<ArchiveLandscape />
									<image class="story-guide" src="/static/base/qingling.png" mode="aspectFit" />
								</template>
								<view class="spirit"><view class="orbit"></view><view class="orb"><view class="eyes"></view></view></view>
								<view class="story-greeting">
									<text class="vus-show">你好，我是青灵</text>
									<text class="story-question">想从哪段故事开始？</text>
								</view>
							</view>
							<view class="story-options">
								<view v-for="idea in ideas" :key="idea.text" class="story-prompt vus-box nowrap items-center" @click="draftIdea(idea.text)">
									<image class="story-symbol" :src="idea.icon" mode="aspectFit" />
									<text class="vus-flex-1">{{ idea.text }}</text>
									<uni-icons type="arrow-right" size="15" color="var(--vus-primary)" />
								</view>
							</view>
							<text class="story-foot">也可以问我怎么用青史，或发一段文字让我润色。</text>
						</template>
						<text v-else class="chat-text vus-fs-14" user-select>{{ item.content }}</text>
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
							<text v-if="getTtsState(item.audioId) === 'synthesizing'" class="tts-icon tts-icon-spinner vus-fs-12">◌</text>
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
								<text class="chat-msg-btn-text vus-fs-12 vus-fw-500">{{ btn.text }}</text>
							</view>
						</view>
						<view
							v-if="item.action && item.action.type !== 'none' && item.action.type !== 'confirm'"
							class="chat-action-btn"
							@click="handleAction(item.action, item)"
						>
							<text class="vus-fs-12 vus-fw-600">{{ item.action.label }}</text>
						</view>
						<!-- 写操作确认按钮（确认记录 / 确认创建） -->
						<view v-if="item.action && item.action.type === 'confirm'" class="chat-confirm-actions">
							<view
								class="chat-action-btn"
								@click="handleAction(item.action, item)"
							>
								<text class="vus-fs-12 vus-fw-600">{{ item.action.label }}</text>
							</view>
							<view class="chat-action-btn chat-action-btn-cancel" @click="cancelConfirm(item)">
								<text class="vus-fs-12 vus-fw-600">取消</text>
							</view>
						</view>
					</view>
				</view>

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
					<text class="listening-text vus-fs-12">{{ loadingText }}</text>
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
				<text class="status-text vus-fs-12 vus-fw-600">{{ recordingStatusText }}</text>
			</view>

			<!-- 识别结果 -->
			<view v-if="recognizedText && isRecording" class="recognized-text-box recording-active">
				<text class="recognized-text vus-fs-12">{{ recognizedText }}</text>
			</view>

			<!-- 选项按钮 -->
			<view v-if="isRecording" class="voice-options-bar">
				<view 
					class="voice-option-bar option-cancel"
					:class="{ 'option-bar-active': recordingState === 'cancel' }"
				>
					<text class="option-bar-icon vus-fs-16 vus-fw-700">✕</text>
						<text class="option-bar-text vus-fs-13 vus-fw-600">取消</text>
				</view>
				<view 
					class="voice-option-bar option-send"
					:class="{ 'option-bar-active': recordingState === 'send' }"
				>
					<text class="option-bar-icon vus-fs-16 vus-fw-700">✓</text>
						<text class="option-bar-text vus-fs-13 vus-fw-600">发送</text>
					</view>
			</view>

			<!-- 已识别未发送 -->
			<view v-if="!isRecording && recognizedText" class="recognized-text-box">
				<text class="recognized-text vus-fs-12">{{ recognizedText }}</text>
				<text class="recognized-text-clear vus-fs-14" @click="clearRecognizedText">×</text>
			</view>

			<!-- 文字输入 -->
			<view v-if="!isRecording" class="input-area">
				<view class="input-wrapper">
					<textarea
						v-model="inputText"
						class="text-input"
						:placeholder="assistantPlaceholder"
						placeholder-style="color:var(--vus-text-placeholder)"
						confirm-type="send"
						:auto-height="true"
						maxlength="200"
						:disabled="isSending"
						@confirm="sendText"
						:cursor-spacing="20"
						:show-confirm-bar="false"
						:adjust-position="false"
					/>
					<text class="char-count vus-fs-10" :class="{ 'char-count-warning': inputText.length >= 180 }">
						{{ inputText.length }}/200
					</text>
				</view>
				<button 
					class="send-btn" 
					@click="sendText"
					:disabled="isSending || !inputText.trim()"
				>
					<text class="vus-fs-13 vus-fw-600">{{ isSending ? '发送中...' : '发送' }}</text>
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
						<image class="voice-icon" :src="isRecording ? '/static/icons/recording.png' : '/static/icons/microphone.png'" mode="aspectFit" aria-hidden="true" />
							<text class="voice-text vus-fs-10 vus-fw-600">{{ isRecording ? '滑动选择操作' : '按住说话' }}</text>
					</view>
				</view>
			</view>
		</view>

		<!-- 访谈模式复用助手弹窗，隐藏侧边悬浮按钮，避免与页面内入口重复 -->
		<AiFloatingAssistant hide-trigger ref="aiFabRef" />
	</view>
</template>

<script setup>
import { assistantWelcome, assistantPlaceholder } from '@/common/assistantText'
import { ref, nextTick, onUnmounted, computed, inject } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import ArchiveLandscape from '@/components/ArchiveLandscape.vue'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import { APP_CONFIG } from '@/config/app'
import { useAsrVoice } from '@/composables/useAsrVoice'
import { useTtsPlayer } from '@/composables/useTtsPlayer'
import ttsFileCache from '@/utils/ttsFileCache.js'

const aiFabRef = ref(null)

const aiFormContext = inject('aiFormContext', ref(null))

const defaultAvatar = '/static/navigationbar/profile.png'

const currentUserAvatar = computed(() => {
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!myUid) return defaultAvatar
	const allUserinfo = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo) || {}
	const userInfo = allUserinfo[myUid]?.data || {}
	return userInfo.avatar_display_url || userInfo.avatar || userInfo.avatar_url || defaultAvatar
})

// ---------------------------
// 语音回复（TTS）相关
// ---------------------------
const { TTS_STATE, states: ttsStates, synthesize, play, stopCurrent, togglePlay, destroy: destroyTts } = useTtsPlayer()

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
function handleSpeakerClick(item) {
	if (!item || !item.audioId) return
	togglePlay(item.audioId, item.content || '').catch((e) => {
		console.warn('[TTS] togglePlay 失败', e)
		uni.showToast({ title: '语音合成失败', icon: 'none' })
	})
}
function generateAudioId() {
	const ts = Date.now()
	const rand = Math.floor(Math.random() * 1e9).toString(36)
	return `aid_${ts}_${rand}`
}
function assignAudioIdForMessage(role, msg) {
	if (role !== 'ai') return ''
	const content = String(msg || '').trim()
	if (!content) return ''
	return generateAudioId()
}
function backfillAudioIdsForHistory(list) {
	if (!Array.isArray(list)) return
	list.forEach((item) => {
		if (item && item.role === 'ai' && !item.audioId) {
			item.audioId = generateAudioId()
		}
	})
}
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

// 聊天状态
const chatList = ref([])
const isListening = ref(false)
const inputText = ref('')
const atStart = computed(() => chatList.value.length === 1 && chatList.value[0].role === 'ai' && chatList.value[0].content === assistantWelcome)
const cover = ref(APP_CONFIG.qinglingStoryUrl)
const ideas = [
	{ text: '爷爷年轻时做过什么？', icon: '/static/icons/userManage.png' },
	{ text: '帮我总结去年的经历。', icon: '/static/icons/timeline.png' },
	{ text: '帮我记录今天的家庭聚会。', icon: '/static/icons/journal.png' },
]
function draftIdea(text) {
	if (isSending.value || isRecording.value || isCareerAnalyzing.value) return
	if (inputText.value.trim()) {
		uni.showToast({ title: '请先发送或清空已输入的内容', icon: 'none' })
		return
	}
	inputText.value = text
}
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
	debugTag: 'AI-PAGE',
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

// 滚动到底部
function scrollToBottom() {
	const scroll = () => {
		uni.createSelectorQuery()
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
		_pendingAction: extra._pendingAction || null,
		_searchName: extra._searchName || ''
	}
	chatList.value.push(msg)
	scrollToBottom()
	saveHistory()

	if (voiceEnabled.value && role === 'ai' && audioId && String(content || '').trim()) {
		play(audioId, content).catch((e) => {
			console.warn('[TTS] 自动播放失败', e)
		})
	}
	return msg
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
		const toSave = chatList.value.slice(-maxItems)
		performCacheHousekeeping()
		const serializable = toSave.map((m) => ({
			id: m.id,
			role: m.role,
			content: m.content,
			action: m.action || null,
			buttons: m.buttons || null,
			audioId: m.audioId || '',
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
			try {
				(chatList.value || []).forEach((m) => {
					if (m && m.audioId) ttsFileCache.removeAudio(m.audioId)
				})
			} catch (_) {}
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

function clearRecognizedText() {
	recognizedText.value = ''
}

function openInterviewMode() {
	try { stopCurrent() } catch (_) {}
	// 访谈已并入青灵助手：整页聊天里点模型给出的按钮，打开助手弹窗并以访谈态进入
	aiFabRef.value?.openInterviewMode()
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

	const pages = getCurrentPages()
	const currentPath = pages.length ? pages[pages.length - 1].route : ''
	const params = { message: text, pagePath: currentPath }
	if (chatList.value.length > 2) {
		const maxChars = APP_CONFIG.aiContextMaxChars
		const validItems = chatList.value
			.filter(item => !item.isLoading && item.role && item.content)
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
			content_preview_limit: 800,
			entry: 'family'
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
				showAllUsersAsButtons(action, searchName, users)
			}
		} else {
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
		// 用户说"不对"，清除候选按钮并进入"等待输入昵称按姓名查找"状态，下一条文本将直接按姓名查找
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
	const targetUid = user.uid
	const targetNickname = user.nickname

	// 用户询问的是对方家庭关系问题（如"有几个孩子"），确认后查询并回答，而不是跳转生涯页
	if (action && action.familyQuestion) {
		queryFamilyQuestion(targetUid, targetNickname, action.familyQuestion)
		return
	}

	if (action && action.path) {
		// 查看他人经历 → careerDetail 页面
		const isCareerDetail = action.path === '/pages/career/sub/careerDetail'
		if (isCareerDetail) {
			openTargetCareerDetail(targetUid, targetNickname)
			return
		}

		// 给他人添加/编辑事件 → eventEdit 页面（无 event_id 为新增，有 event_id 为编辑）
		const isAddEvent = action.path === '/pages/career/sub/eventEdit' && !action.eventId
		const isEditEvent = action.path === '/pages/career/sub/eventEdit' && !!action.eventId
		if (isAddEvent || isEditEvent) {
			// 给他人新增事件：把 AI 整理好的标题/正文/日期写入 storage，由 eventEdit onLoad 回填
			if (isAddEvent && (action.title || action.content || action.start_date)) {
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
			if (action.eventId) queryParts.push(`event_id=${encodeURIComponent(action.eventId)}`)
			const eventPath = `${action.path}?${queryParts.join('&')}`
			setTimeout(() => {
				uni.navigateTo({ url: eventPath })
			}, 200)
			addMessage('ai', `好的，已为「${targetNickname}」打开${isAddEvent ? '添加事件' : '编辑事件'}页面`)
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
			setTimeout(() => {
				uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
			}, 200)
			addMessage('ai', `好的，正在打开「${targetNickname}」分享的生涯`)
			return
		}

		// mode === 'manage' 或 'full'：跳转生涯详情页，正常加载生涯事件
		setTimeout(() => {
			uni.navigateTo({ url: `/pages/career/sub/careerDetail?uid=${targetUid}&type=user` })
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
			addMessage('ai', response.data.content)
			const polishAction = response.data.action || {}
			if (polishAction.polishedTitle || polishAction.polishedContent) {
				uni.$emit('ai-polish-content', {
					title: polishAction.polishedTitle || '',
					content: polishAction.polishedContent || ''
				})
				uni.showToast({ title: '已应用润色', icon: 'success' })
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

// 处理导航动作
function handleAction(action, item) {
	if (!action) return

	if (action.type === 'confirm') {
		handleConfirm(action, item)
		return
	}

	if (action.type === 'polish') {
		handlePolish(action)
		return
	}

	// 润色完成：直接应用润色结果到当前表单页（与 handlePolish 的风格保持一致）
	if (action.type === 'apply_polish') {
		if (action.polishedTitle || action.polishedContent) {
			uni.$emit('ai-polish-content', {
				title: (action.polishedTitle || '').slice(0, 30),
				content: (action.polishedContent || '').slice(0, 300)
			})
			uni.showToast({ title: '已应用润色', icon: 'success' })
		}
		return
	}

	if (action.type === 'career_analysis') {
		handleCareerAnalysis(action)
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

	// 访谈入口：模型识别到"进入访谈模式"后给出按钮，整页里点击打开助手弹窗
	if (action.type === 'enter_interview') {
		openInterviewMode()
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
			unlock_date: action.unlock_date || ''
		})
		setTimeout(() => {
			uni.navigateTo({ url: action.path })
		}, 200)
		return
	}

	if (isCapsuleCreate && action.capsuleYear) {
		const capsulePath = `${action.path}?capsuleYear=${action.capsuleYear}`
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
		const eventPath = queryParts.length ? `${action.path}?${queryParts.join('&')}` : action.path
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
		setTimeout(() => {
			uni.navigateTo({ url: eventPath })
		}, 200)
		return
	}

	// 编辑事件：必须携带 event_id（目标页需要才能加载）
	if (isEventEdit && action.eventId) {
		const queryParts = [`event_id=${encodeURIComponent(action.eventId)}`]
		if (action.targetUid) queryParts.push(`uid=${encodeURIComponent(action.targetUid)}`)
		setTimeout(() => {
			uni.navigateTo({ url: `${action.path}?${queryParts.join('&')}` })
		}, 200)
		return
	}

	// 消息详情：必须携带 message_id
	if (action.path === '/pages/message/messageDetail' && action.messageId) {
		uni.navigateTo({ url: `${action.path}?message_id=${encodeURIComponent(action.messageId)}` })
		return
	}

	// 胶囊详情：必须携带 capsule_id
	if (action.path === '/pages/discover/timeCapsule/detail' && action.capsuleId) {
		uni.navigateTo({ url: `${action.path}?capsule_id=${encodeURIComponent(action.capsuleId)}` })
		return
	}

	// 共享生涯：必须携带 share_id
	if (action.path === '/pages/career/shareView' && action.shareId) {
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
		setTimeout(() => {
			uni.navigateTo({ url: `${action.path}?${queryParts.join('&')}` })
		}, 200)
		return
	}

	// 组织关系树：必须携带 org_id
	if (action.path === '/pages/discover/organization/orgtree/orgtree' && action.orgId) {
		uni.navigateTo({ url: `${action.path}?org_id=${encodeURIComponent(action.orgId)}` })
		return
	}

	// 个人资料：可选携带 uid（查看他人资料时）
	if (action.path === '/pages/profile/sub/viewUserinfo/viewUserinfo' && action.targetUid) {
		uni.navigateTo({ url: `${action.path}?uid=${encodeURIComponent(action.targetUid)}` })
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

onLoad(() => {
	loadVoiceEnabledPref()
	performCacheHousekeeping()
	uni.$on('tts:quota-exhausted', handleTtsQuotaExhausted)
})

onShow(() => {
	loadHistory()
	nextTick(() => {
		setTimeout(scrollToBottom, 300)
	})
})

onUnmounted(() => {
	destroyAsr()
	try { destroyTts() } catch (_) {}
	try { stopCurrent() } catch (_) {}
	uni.$off('tts:quota-exhausted', handleTtsQuotaExhausted)
})
</script>

<style scoped>
.ai-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	background: linear-gradient(180deg, #f7efdf, #f4ebdd 55%, #efe1cc);
	overflow: hidden;
}

/* Hero区域 */
.hero-shell {
	padding: 20rpx 24rpx;
	display: flex;
	align-items: center;
	gap: 16rpx;
	background: var(--vus-bg-card);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.ai-avatar {
	flex-shrink: 0;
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
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.hero-title {
	font-family: "Songti SC", SimSun, serif;
	font-size: 30rpx;
	color: var(--vus-text-title);
}

.hero-subtitle {
	font-size: 21rpx;
	color: var(--vus-text-secondary);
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
	color: var(--vus-accent);
}

/* 聊天记录 */
.chat-scroll {
	flex: 1;
	min-height: 0;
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
	background: linear-gradient(135deg, #406f64, #2c554e);
	color: #fff;
	border-radius: 20rpx 20rpx 4rpx 20rpx;
}

.chat-item-user .chat-text {
	color: #fff;
}

.chat-item-user .chat-action-btn {
	background: rgba(255, 255, 255, 0.2);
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
	animation: bubbleIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;
	border: 1rpx solid var(--vus-hairline);
}

.chat-item-user .chat-bubble {
	animation-name: bubbleInRight;
}

@keyframes bubbleIn {
	from {
		opacity: 0;
		transform: translateY(12rpx) scale(0.95);
	}
	to {
		opacity: 1;
		transform: translateY(0) scale(1);
	}
}

@keyframes bubbleInRight {
	from {
		opacity: 0;
		transform: translateY(12rpx) scale(0.95) translateX(16rpx);
	}
	to {
		opacity: 1;
		transform: translateY(0) scale(1) translateX(0);
	}
}

.chat-text {
	line-height: 1.5;
	color: var(--vus-text-title);
}

.chat-action-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	margin-top: 12rpx;
	height: 56rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	border-radius: 28rpx;
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.2);
}

.chat-action-btn text {
	color: #fff;
}

.chat-action-btn:active {
	transform: scale(0.98);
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

.chat-action-btn-cancel text {
	color: var(--vus-primary);
}

.chat-action-btn-disabled {
	opacity: 0.5;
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
	background: var(--vus-primary);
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
	color: var(--vus-text-secondary);
}

/* 底部输入区 */
.bottom-area {
	padding: 20rpx;
	padding-bottom: calc(env(safe-area-inset-bottom) );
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
	color: var(--qs-brand);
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
	background: var(--qs-action);
	border-color: var(--qs-brand);
	box-shadow: 0 4rpx 16rpx rgba(138, 75, 42, 0.3);
}

.option-bar-active.option-send .option-bar-icon,
.option-bar-active.option-send .option-bar-text {
	color: #fff;
}

.option-bar-icon {
}

.option-bar-text {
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
	color: #386b60;
	line-height: 1.5;
}

.recognized-text-clear {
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
	color: var(--vus-text-title);
	box-sizing: border-box;
	box-shadow: inset 0 2rpx 6rpx rgba(97, 62, 35, 0.05);
}

.char-count {
	position: absolute;
	right: 16rpx;
	bottom: 16rpx;
	color: #aaa;
}

.char-count-warning {
	color: var(--vus-primary);
	font-weight: 600;
}

.send-btn {
	height: 72rpx;
	line-height: 72rpx;
	padding: 0 28rpx;
	border-radius: 36rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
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
	color: #5a3e3e;
}

/* ---------------- 语音回复开关 (放在 hero-shell) ---------------- */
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
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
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
	color: var(--vus-accent);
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
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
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
	line-height: 1;
	color: var(--vus-accent);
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

/* H5 的原生标题和底栏都在页面内容区以外。 */
.ai-page {
	height: calc(100vh - var(--window-top) - var(--window-bottom));
	height: calc(100dvh - var(--window-top) - var(--window-bottom));
}

.bottom-area {
	padding-bottom: 20rpx;
}

@media screen and (min-width: 768px) {
	.ai-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
	}

	.hero-shell {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding-left: 32px;
		padding-right: 32px;
		box-sizing: border-box;
	}

	.chat-list {
		max-width: 960px;
		margin: 0 auto;
		padding: 20px 32px;
		box-sizing: border-box;
	}

	.chat-bubble {
		max-width: 640px;
	}

	.bottom-area {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding-left: 32px;
		padding-right: 32px;
		padding-bottom: 20rpx;
		box-sizing: border-box;
	}

	/* 气泡层次 + 输入区胶囊化 */
	.chat-item-ai .chat-bubble {
		background: #fffdf9;
		border: 1px solid rgba(138, 75, 42, 0.07);
		box-shadow: 0 4px 14px rgba(62, 35, 23, 0.07);
	}

	.chat-bubble {
		border-radius: 18px;
		transition: box-shadow 0.2s ease;
	}

	.input-area {
		background: rgba(255, 255, 255, 0.9);
		border: 1px solid rgba(138, 75, 42, 0.10);
		border-radius: 26px;
		padding: 10px 14px;
		box-shadow: 0 8px 24px rgba(62, 35, 23, 0.08);
	}
}
/* #endif */

.introduction .chat-bubble {
	width: 100%;
	max-width: 100%;
	padding: 0;
	background: none;
	box-shadow: none;
	border: 0;
}
.story-cover {
	position: relative;
	border-radius: 26rpx;
	overflow: hidden;
	background: #faf1dd;
	padding-top: 33.33%;
}
.story-art, .story-guide {
	position: absolute;
	top: 0;
	right: 0;
	width: 100%;
	height: 100%;
}
.story-cover::after {
	content: '';
	position: absolute;
	inset: 0;
	background: linear-gradient(90deg, #fff7e8de, #fff7e8a8 37%, transparent 67%);
}
.story-guide { width: 34%; }
.story-greeting {
	z-index: 1;
	position: absolute;
	top: 50%;
	left: 6%;
	transform: translateY(-50%);
	font: 700 40rpx/1.55 "Songti SC", SimSun, serif;
	color: var(--vus-text-title);
	text-shadow: 0 0 8rpx #fff7e7;
}
.story-question { font: 26rpx/1.6 sans-serif; color: var(--vus-primary-dark); }
.story-options {
	margin: 24rpx 0;
	padding: 0 24rpx;
	border-radius: 22rpx;
	background: var(--vus-bg-card);
	box-shadow: var(--vus-shadow-sm);
}
.story-prompt {
	min-height: 100rpx;
	gap: 18rpx;
	font-size: 28rpx;
	color: var(--vus-text-title);
	cursor: pointer;
}
.story-prompt + .story-prompt { border-top: 1rpx solid var(--vus-hairline); }
.story-prompt:active { background: var(--vus-bg-deep); }
.story-symbol { width: 44rpx; height: 44rpx; }
.story-foot { color: var(--vus-text-secondary); font-size: 23rpx; line-height: 1.6; }
.introduction .tts-replay-btn { vertical-align: middle; margin: 0 0 0 8rpx; }
.chat-text { overflow-wrap: anywhere; line-height: 1.75; }
.spirit { position:absolute; left:51%; top:24%; width:48px;height:48px;animation:floatSpirit 4s ease-in-out infinite; pointer-events:none; }
.orb { position:absolute; inset:8px; background:radial-gradient(circle at 33% 20%,#dbffff,#439b97 46%,#173e46); border:1px solid #fff; border-radius:50%; box-shadow:0 0 12px #5ec6bf; }
.eyes { margin:10px auto;width:8px;height:7px;border-left:3px solid white;border-right:3px solid white;animation:blinkSpirit 5s infinite; }
.orbit { position:absolute;inset:0;border:1px solid #449a98;border-radius:50%;animation:spinSpirit 7s linear infinite; }
.orbit:before {content:'';position:absolute;top:3px;left:6px;width:6px;height:6px;background:#bd783c;border-radius:50%;}
@keyframes spinSpirit {to{transform:rotate(360deg)}}
@keyframes blinkSpirit {0%,90%,96%,100%{transform:scaleY(1)}93%{transform:scaleY(.12)}}
@keyframes floatSpirit {50%{transform:translateY(-6px)}}
@media(min-width:768px){.story-cover .story-greeting{font-size:29px}.story-cover .story-question,.story-prompt{font-size:17px}.spirit{top:40%;left:48%;transform:scale(1.4)}}
@media(prefers-reduced-motion:reduce){.orbit,.eyes,.spirit{animation:none}}
</style>
