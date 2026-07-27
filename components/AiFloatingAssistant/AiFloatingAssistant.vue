<template>
	<!-- 小图标（收起状态） -->
	<view 
		v-if="!isExpanded && !isChatOpen"
		class="ai-fab-small"
		:style="fabPositionStyle"
		@touchstart.stop="handleFabTouchStart"
		@touchmove.stop.prevent="handleFabTouchMove"
		@touchend="handleFabTouchEnd"
	>
		<view class="ai-fab-small-inner" :class="{ 'fab-left': fabSide === 'left', 'fab-right': fabSide === 'right' }">
			<text class="ai-fab-small-icon">A</text>
			<text class="ai-fab-small-icon">I</text>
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
		>
			<view class="ai-fab-large-inner">
				<image class="ai-fab-large-icon" src="/static/base/qingling.png" mode="aspectFit" />
				<text class="ai-fab-large-text">AI 助手</text>
			</view>
		</view>
	</view>

	<!-- 聊天弹窗 -->
	<view v-if="isChatOpen" class="ai-chat-mask" @click="closeChat">
		<view class="ai-chat-popup" @click.stop>
			<!-- 弹窗头部 -->
			<view class="chat-header">
				<view class="chat-header-left">
					<view class="chat-header-avatar">
						<image src="/static/base/qingling.png" mode="aspectFit" />
					</view>
					<view class="chat-header-info">
					<text class="chat-header-name">青灵助手</text>
					<text class="chat-header-desc">语音或文字导航</text>
					<view class="chat-header-ai-label">
						<text class="chat-header-ai-label-text">内容由AI生成 仅供参考</text>
					</view>
				</view>
				</view>
				<view class="chat-header-close" @click="closeChat">
					<text>✕</text>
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
							<image v-else src="/static/base/qingling.png" mode="aspectFit" />
						</view>
						<view class="chat-bubble">
							<text class="chat-text">{{ item.content }}</text>
							<view 
								v-if="item.action && item.action.type !== 'none'" 
								class="chat-action-btn" 
								@click="handleAction(item.action)"
							>
								<text>{{ item.action.label }}</text>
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
							<text class="listening-text">青灵正在思考...</text>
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
						<input 
							v-model="inputText" 
							class="text-input" 
							type="text" 
							placeholder="输入文字或按住说话" 
							confirm-type="send"
							maxlength="200"
							:disabled="isSending"
							@confirm="sendText"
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
						:class="{ 'voice-btn-active': isRecording, 'voice-btn-disabled': !canRecord || isSending }"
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
	</view>
</template>

<script setup>
import { ref, nextTick, onUnmounted, getCurrentInstance, computed, onMounted, inject } from 'vue'
import { httpRequest } from '@/utils/request'
import { APP_CONFIG } from '@/config/app'

const instance = getCurrentInstance()
const aiFormContext = inject('aiFormContext', ref(null))

const defaultAvatar = '/static/base/profile.png'

const currentUserAvatar = computed(() => {
	const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!myUid) return defaultAvatar
	const allUserinfo = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo) || {}
	const userInfo = allUserinfo[myUid]?.data || {}
	return userInfo.avatar_display_url || userInfo.avatar || userInfo.avatar_url || defaultAvatar
})

// 组件状态
const isExpanded = ref(false)
const isChatOpen = ref(false)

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
const SMALL_BTN_WIDTH = 18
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
		left: `${fabLeft.value}px`,
		top: `${fabTop.value}px`,
		right: 'auto',
		bottom: 'auto'
	}
})

// 初始化位置
function initPosition() {
	const sysInfo = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
	screenWidth = sysInfo.windowWidth || sysInfo.screenWidth || 375
	screenHeight = sysInfo.windowHeight || sysInfo.screenHeight || 667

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
	// 停止录音
	if (isRecording.value && speechRecognizerManager) {
		try {
			speechRecognizerManager.stop()
		} catch (e) {}
	}
	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false
	
	// 关闭弹窗和展开状态
	isChatOpen.value = false
	isExpanded.value = false
}

// 聊天状态
const chatList = ref([
	{
		id: 1,
		role: 'ai',
		content: '你好！我是青灵助手。按住下方按钮说话，或输入文字，我来帮你导航。',
		action: null
	}
])
const isRecording = ref(false)
const isListening = ref(false)
const recognizedText = ref('')
const inputText = ref('')
const scrollTop = ref(0)
const canRecord = ref(false)
const recordingState = ref('normal')
const startY = ref(0)
const startX = ref(0)
const recordingStatusText = ref('')
const isConnecting = ref(false)
const isRecognizing = ref(false)
const isSending = ref(false)

let speechRecognizerManager = null
let resultText = ''
let lastMoveTs = 0
let finalAction = 'send'
let hasInitedAsr = false

// 打开聊天弹窗
function openChat() {
	isChatOpen.value = true
	if (!hasInitedAsr) {
		initSpeechRecognizer()
		hasInitedAsr = true
	}
	loadHistory()
	requestRecordPermission()
	nextTick(() => {
		setTimeout(scrollToBottom, 300)
	})
}

function loadHistory() {
	try {
		const saved = uni.getStorageSync('aiChatHistory')
		if (saved) {
			const parsed = JSON.parse(saved)
			if (Array.isArray(parsed) && parsed.length > 0) {
				chatList.value = parsed.slice(-10)
				return
			}
		}
	} catch (e) {}
	chatList.value = [{
		id: 1,
		role: 'ai',
		content: '你好！我是青灵助手。按住下方按钮说话，或输入文字，我来帮你导航。',
		action: null
	}]
}

function saveHistory() {
	try {
		const toSave = chatList.value.slice(-10)
		uni.setStorageSync('aiChatHistory', JSON.stringify(toSave))
	} catch (e) {}
}

// 关闭聊天弹窗
function closeChat() {
	if (isRecording.value && speechRecognizerManager) {
		try {
			speechRecognizerManager.stop()
		} catch (e) {}
	}
	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false
	isChatOpen.value = false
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

function addMessage(role, content, action = null) {
	chatList.value.push({
		id: Date.now() + Math.random(),
		role,
		content,
		action
	})
	scrollToBottom()
	saveHistory()
}

function clearRecognizedText() {
	recognizedText.value = ''
}

// 发送文字
async function sendText() {
	const text = inputText.value.trim()
	if (!text || isSending.value) return

	if (text.length > 200) {
		uni.showToast({ title: '输入内容不能超过200字', icon: 'none' })
		return
	}

	isSending.value = true
	inputText.value = ''
	addMessage('user', text)
	isListening.value = true

	const pages = getCurrentPages()
	const currentPath = pages.length ? pages[pages.length - 1].route : ''
	const params = { message: text, pagePath: currentPath }
	const fc = aiFormContext.value
	if (fc && (fc.title || fc.content)) {
		params.formContext = { title: fc.title, content: fc.content }
	}
	if (chatList.value.length > 2) {
		const history = chatList.value
			.filter(item => !item.isLoading)
			.slice(-20)
			.map(item => ({
				role: item.role,
				content: item.content
			}))
		if (history.length > 0) {
			params.history = history
		}
	}

	try {
		const response = await httpRequest('/ai/chat', params, { showErrorToast: false })

		isListening.value = false
		isSending.value = false

		if (response.code === 200) {
			const aiResponse = response.data || {}
			addMessage('ai', aiResponse.content || '抱歉，我没听懂', aiResponse.action || null)
		} else {
			addMessage('ai', response.message || '服务暂时不可用，请稍后再试')
		}
	} catch (error) {
		isListening.value = false
		isSending.value = false
		addMessage('ai', '网络连接失败，请检查网络')
	}
}

// 处理导航动作
function handleAction(action) {
	if (!action) return

	if (action.type === 'polish') {
		if (action.polishedTitle || action.polishedContent) {
			uni.$emit('ai-polish-content', {
				title: action.polishedTitle || '',
				content: action.polishedContent || ''
			})
			uni.showToast({ title: '已应用润色', icon: 'success' })
		}
		return
	}

	if (!action.path) return

	const isCareerPage = action.path === '/pages/career/career'
	const hasCareerParams = action.targetYear || action.targetMonth || action.viewMode || action.eventTag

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

// 录音权限
function requestRecordPermission() {
	return new Promise((resolve) => {
		// #ifdef MP-WEIXIN
		wx.getSetting({
			success(res) {
				if (!res.authSetting['scope.record']) {
					wx.authorize({
						scope: 'scope.record',
						success() {
							canRecord.value = true
							resolve(true)
						},
						fail() {
							canRecord.value = false
							resolve(false)
						}
					})
				} else {
					canRecord.value = true
					resolve(true)
				}
			},
			fail() {
				resolve(false)
			}
		})
		// #endif
		// #ifndef MP-WEIXIN
		resolve(true)
		// #endif
	})
}

// 初始化语音识别
function initSpeechRecognizer() {
	// #ifdef MP-WEIXIN
	try {
		const plugin = requirePlugin('QCloudAIVoice')
		speechRecognizerManager = plugin.speechRecognizerManager()

		speechRecognizerManager.OnRecognitionStart = () => {
			isConnecting.value = false
			isRecognizing.value = true
			recordingStatusText.value = '正在听你说...'
		}

		speechRecognizerManager.OnSentenceBegin = () => {}

		speechRecognizerManager.OnRecognitionResultChange = (res) => {
			const currentText = res.result?.voice_text_str || ''
			recognizedText.value = `${resultText}${currentText}`
		}

		speechRecognizerManager.OnSentenceEnd = (res) => {
			resultText += res.result?.voice_text_str || ''
			recognizedText.value = resultText
		}

		speechRecognizerManager.OnRecognitionComplete = () => {
			if (finalAction === 'cancel') {
				recognizedText.value = ''
				resultText = ''
				return
			}

			if (!recognizedText.value.trim()) {
				uni.showToast({ title: '未识别到语音内容', icon: 'none' })
				return
			}

			if (recognizedText.value.length > 200) {
				uni.showToast({ title: '语音内容超过200字，请精简后重试', icon: 'none' })
				recognizedText.value = ''
				resultText = ''
				return
			}

			if (finalAction === 'append') {
				const combined = (inputText.value + ' ' + recognizedText.value).trim()
				if (combined.length > 200) {
					uni.showToast({ title: '追加后内容超过200字', icon: 'none' })
					return
				}
				inputText.value = combined
				recognizedText.value = ''
				resultText = ''
				uni.showToast({ title: '已追加', icon: 'none' })
			} else {
				const text = recognizedText.value
				recognizedText.value = ''
				resultText = ''
				inputText.value = text
				sendText()
			}
		}

		speechRecognizerManager.OnError = () => {
			isRecording.value = false
			isConnecting.value = false
			isRecognizing.value = false
			uni.showToast({ title: '语音识别失败', icon: 'none' })
		}

		speechRecognizerManager.OnRecorderStop = () => {}

	} catch (error) {
		console.error('[AI-FAB] 初始化语音识别插件失败', error)
	}
	// #endif
}

function startAsr() {
	if (!speechRecognizerManager) {
		uni.showToast({ title: '语音识别未初始化', icon: 'none' })
		return
	}

	resultText = ''

	const params = {
		secretkey: APP_CONFIG.tencentSecretKey || '',
		secretid: APP_CONFIG.tencentSecretId || '',
		appid: APP_CONFIG.tencentAsrAppId || 0,
		engine_model_type: '16k_zh',
		needvad: 1,
		filter_punc: 1,
		word_info: 2,
		vad_silence_time: 200
	}

	speechRecognizerManager.start(params)
	wx.vibrateShort()
}

// 触摸事件
function handleTouchStart(e) {
	e.preventDefault()
	if (isRecording.value) return

	const touch = e.touches ? e.touches[0] : e
	startY.value = touch.clientY
	startX.value = touch.clientX

	requestRecordPermission().then(granted => {
		if (!granted) {
			uni.showToast({ title: '请先授权录音权限', icon: 'none' })
			return
		}

		isRecording.value = true
		recognizedText.value = ''
		resultText = ''
		recordingState.value = 'normal'
		finalAction = 'send'
		isConnecting.value = true
		isRecognizing.value = false
		recordingStatusText.value = '正在连接...'

		startAsr()
	})
}

function handleTouchMove(e) {
	e.preventDefault()
	if (!isRecording.value) return

	const now = Date.now()
	if (now - lastMoveTs < 20) return
	lastMoveTs = now

	const touch = e.touches ? e.touches[0] : e
	const deltaY = startY.value - touch.clientY
	const deltaX = Math.abs(startX.value - touch.clientX)

	if (deltaY > 30) {
		if (touch.clientX < startX.value - 50) {
			if (recordingState.value !== 'cancel') {
				recordingState.value = 'cancel'
				wx.vibrateShort()
			}
		} else if (touch.clientX > startX.value + 50) {
			if (recordingState.value !== 'send') {
				recordingState.value = 'send'
				wx.vibrateShort()
			}
		} else {
			if (recordingState.value !== 'normal') {
				recordingState.value = 'normal'
			}
		}
	} else {
		if (recordingState.value !== 'normal') {
			recordingState.value = 'normal'
		}
	}
}

function handleTouchEnd(e) {
	e.preventDefault()
	if (!isRecording.value) return

	isRecording.value = false
	isConnecting.value = false
	isRecognizing.value = false

	if (speechRecognizerManager) {
		speechRecognizerManager.stop()
	}

	if (recordingState.value === 'cancel') {
		finalAction = 'cancel'
		recognizedText.value = ''
		resultText = ''
		inputText.value = ''
		recordingState.value = 'normal'
		uni.showToast({ title: '已取消', icon: 'none' })
		return
	}

	if (recordingState.value === 'send') {
		finalAction = 'append'
	} else {
		finalAction = 'send'
	}

	recordingState.value = 'normal'
}

onMounted(() => {
	initPosition()
})

onUnmounted(() => {
	if (speechRecognizerManager) {
		try {
			speechRecognizerManager.stop()
		} catch (e) {}
	}
})

defineExpose({ resetToInitial })
</script>

<style scoped>
/* ======================================================================
   【临时隐藏 AI 功能 — 微信小程序审核期间使用】
   隐藏了两处 AI 入口：
   1. 本组件（AiFloatingAssistant）— 所有页面侧边的 AI 悬浮按钮
   2. pages.json 中的 tabBar — AI tab 已替换为"消息"tab

   ========== 完整恢复方法 ==========
   第一步：删除下方 .ai-fab-small / .ai-fab-expanded / .ai-chat-mask
           的 width/height/opacity/pointer-events/overflow 隐藏样式
   第二步：修改 pages.json 的 tabBar.list，改回原始 5 个 tab：
           顺序：生涯、族谱、AI、发现、个人中心
           AI tab 配置：
           {
               "pagePath": "pages/ai/ai",
               "text": " ",
               "iconPath": "static/navigationbar/ai.png",
               "selectedIconPath": "static/navigationbar/ai-active.png"
           }
           同时把 "消息" tab 移除（消息改回普通页面）
   ====================================================================== */
.ai-fab-small {
	width: 0 !important;
	height: 0 !important;
	opacity: 0 !important;
	pointer-events: none !important;
	overflow: hidden !important;
}
.ai-fab-expanded {
	width: 0 !important;
	height: 0 !important;
	opacity: 0 !important;
	pointer-events: none !important;
	overflow: hidden !important;
}
.ai-chat-mask {
	width: 0 !important;
	height: 0 !important;
	opacity: 0 !important;
	pointer-events: none !important;
	overflow: hidden !important;
}
/* ======================== 临时隐藏 END ========================== */

/* 小图标 */
.ai-fab-small {
	position: fixed;
	z-index: 9998;
}

.ai-fab-small-inner {
	width: 36rpx;
	height: 96rpx;
	border-radius: 16rpx;
	background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 4rpx;
	box-shadow: 0 8rpx 24rpx rgba(102, 126, 234, 0.4);
	transition: all 0.3s ease;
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

.ai-fab-small-icon {
	font-size: 24rpx;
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
	width: 160rpx;
	height: 160rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	box-shadow: 0 16rpx 40rpx rgba(102, 126, 234, 0.4);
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
	background: linear-gradient(180deg, #f5f0e8 0%, #fffaf4 100%);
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
	background: rgba(255, 255, 255, 0.9);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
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

.chat-header-avatar image {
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

.chat-header-close {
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

.chat-action-btn text {
	font-size: 24rpx;
	font-weight: 600;
	color: #fff;
}

.chat-action-btn:active {
	transform: scale(0.98);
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
	gap: 12rpx;
	margin-bottom: 16rpx;
}

.input-wrapper {
	flex: 1;
	position: relative;
}

.text-input {
	width: 100%;
	height: 72rpx;
	padding: 0 80rpx 0 20rpx;
	border-radius: 36rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	font-size: 26rpx;
	color: #4a2818;
	box-sizing: border-box;
}

.char-count {
	position: absolute;
	right: 16rpx;
	top: 50%;
	transform: translateY(-50%);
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
</style>