import { ref } from 'vue'
import { httpRequest } from '@/utils/request'
import { createTencentRealtimeAsrSession } from '@/utils/tencentRealtimeAsr'

// 录音器配置常量
const RECORDER_CONFIG = {
	duration: 60000,
	sampleRate: 16000,
	numberOfChannels: 1,
	audioSource: 'auto',
	format: 'pcm',
	frameSize: 6,
}

export function useAsrVoice({ onSend, onAppend, isSending, debugTag = 'ASR' }) {
	const isRecording = ref(false)
	const recognizedText = ref('')
	const recordingState = ref('normal')
	const startY = ref(0)
	const startX = ref(0)
	const recordingStatusText = ref('')
	const isConnecting = ref(false)
	const isRecognizing = ref(false)

	let asrSession = null
	let recorderManager = null
	let resultText = ''
	let lastMoveTs = 0
	let finalAction = 'send'
	let asrPressStartTs = 0
	// 标记用户是否已经松手（用于快速点击场景：session还没建立用户就松手了）
	let userReleased = false

	function finalizeRecognizedText() {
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
			if (typeof onAppend === 'function') onAppend(recognizedText.value)
			recognizedText.value = ''
			resultText = ''
			uni.showToast({ title: '已追加', icon: 'none' })
			return
		}
		const text = recognizedText.value
		recognizedText.value = ''
		resultText = ''
		onSend(text)
	}

	function setupRecorderAndSession() {
		recorderManager = wx.getRecorderManager()

		// 录音器事件回调 → 转发给 ASR Session
		recorderManager.onFrameRecorded((res) => {
			if (!res || !res.frameBuffer) return
			if (asrSession) {
				asrSession.sendFrame(res.frameBuffer, res.isLastFrame)
			}
		})

		recorderManager.onStop(() => {
			if (asrSession) {
				asrSession.notifyStop()
			}
		})

		recorderManager.onError((error) => {
			if (asrSession) {
				asrSession.notifyError(error)
			} else {
				// Session 还没建立就出错了
				handleAsrError(createError('录音失败', { detail: error }))
			}
		})
	}

	function handleAsrError(error) {
		console.error(`[${debugTag}] 语音识别错误`, error)
		const pressDuration = asrPressStartTs ? (Date.now() - asrPressStartTs) : 0
		isRecording.value = false
		isConnecting.value = false
		isRecognizing.value = false
		asrSession = null
		if (pressDuration > 0 && pressDuration < 1000) {
			uni.showToast({ title: '说话时间太短', icon: 'none' })
			return
		}
		uni.showToast({ title: String(error?.message || '语音识别失败').slice(0, 30), icon: 'none' })
	}

	function createError(message, extra = {}) {
		const error = new Error(message)
		Object.assign(error, extra)
		return error
	}

	async function connectAsrWebSocket() {
		resultText = ''
		let authParams = null
		try {
			const response = await httpRequest('/ai/asr_auth', {}, { showErrorToast: false })
			if (response.code !== 200) {
				uni.showToast({ title: response.message || '语音识别鉴权失败', icon: 'none' })
				return false
			}
			authParams = response.data || null
		} catch (error) {
			uni.showToast({ title: '语音识别鉴权失败', icon: 'none' })
			return false
		}

		if (!authParams || !isRecording.value) return false
		if (!String(authParams.signature || '').trim()) {
			uni.showToast({ title: '语音识别签名缺失', icon: 'none' })
			return false
		}

		const params = { ...authParams }
		delete params.auth_expire_seconds

		try {
			asrSession = createTencentRealtimeAsrSession({
				authParams: params,
				debugTag,
				onRecognitionStart: () => {
					isConnecting.value = false
					isRecognizing.value = true
					recordingStatusText.value = '正在听你说...'
					// 如果用户已经松手（快速点击场景），连接建立后立即停止录音发送
					if (userReleased) {
						recorderManager.stop()
					}
				},
				onRecognitionResultChange: ({ resultText: currentText }) => {
					recognizedText.value = currentText
				},
				onSentenceEnd: ({ resultText: stableText }) => {
					resultText = stableText
					recognizedText.value = stableText
				},
				onRecognitionComplete: () => {
					isConnecting.value = false
					isRecognizing.value = false
					finalizeRecognizedText()
					asrSession = null
				},
				onError: handleAsrError,
			})
			asrSession.start()
		} catch (error) {
			console.error(`[${debugTag}] 创建语音识别会话失败`, error)
			uni.showToast({ title: error?.message || '语音识别启动失败', icon: 'none' })
			return false
		}

		return true
	}

	function startRecordingAndAsr() {
		isRecording.value = true
		userReleased = false
		asrPressStartTs = Date.now()
		recognizedText.value = ''
		resultText = ''
		recordingState.value = 'normal'
		finalAction = 'send'
		isConnecting.value = true
		isRecognizing.value = false
		recordingStatusText.value = '正在连接...'

		// 振动反馈（按下即振动，无需等待连接）
		wx.vibrateShort({ type: 'light' })

		// 创建录音器并注册回调（每次录音重新创建，避免监听累积）
		setupRecorderAndSession()

		// 同步启动录音器（必须在用户手势中调用）
		recorderManager.start(RECORDER_CONFIG)

		// 异步鉴权 + 连接 WebSocket
		connectAsrWebSocket().then(started => {
			if (!started) {
				isRecording.value = false
				isConnecting.value = false
				isRecognizing.value = false
				try { recorderManager.stop() } catch (e) {}
			}
		})
	}

	// 触摸事件
	function handleTouchStart(e) {
		e.preventDefault()
		if (isRecording.value || (typeof isSending === 'function' && isSending())) return

		const touch = e.touches ? e.touches[0] : e
		startY.value = touch.clientY
		startX.value = touch.clientX
		startRecordingAndAsr()
	}

	function handleTouchMove(e) {
		e.preventDefault()
		if (!isRecording.value) return
		const now = Date.now()
		if (now - lastMoveTs < 20) return
		lastMoveTs = now
		const touch = e.touches ? e.touches[0] : e
		const deltaY = startY.value - touch.clientY
		if (deltaY > 30) {
			if (touch.clientX < startX.value - 50) {
				if (recordingState.value !== 'cancel') { recordingState.value = 'cancel'; wx.vibrateShort({ type: 'light' }) }
			} else if (touch.clientX > startX.value + 50) {
				if (recordingState.value !== 'send') { recordingState.value = 'send'; wx.vibrateShort({ type: 'light' }) }
			} else {
				if (recordingState.value !== 'normal') recordingState.value = 'normal'
			}
		} else {
			if (recordingState.value !== 'normal') recordingState.value = 'normal'
		}
	}

	function handleTouchEnd(e) {
		e.preventDefault()
		if (!isRecording.value) return

		if (recordingState.value === 'cancel') {
			finalAction = 'cancel'
			recognizedText.value = ''
			resultText = ''
		} else if (recordingState.value === 'send') {
			finalAction = 'append'
		} else {
			finalAction = 'send'
		}
		recordingState.value = 'normal'
		isRecording.value = false
		isConnecting.value = false
		isRecognizing.value = false
		userReleased = true

		if (asrSession) {
			// Session 已就绪，停止录音（触发 onStop → sendEndFrame）
			recorderManager.stop()
		}
		// 如果 asrSession 还没建立（快速点击），等 onRecognitionStart 中检测 userReleased 再 stop

		if (finalAction === 'cancel') {
			uni.showToast({ title: '已取消', icon: 'none' })
		}
	}

	function destroyAsr() {
		if (asrSession) {
			try { finalAction = 'cancel'; asrSession.destroy() } catch (e) {}
			asrSession = null
		}
		if (recorderManager) {
			try { recorderManager.stop() } catch (e) {}
			recorderManager = null
		}
		isRecording.value = false
		isConnecting.value = false
		isRecognizing.value = false
	}

	return {
		isRecording, recognizedText, recordingState, recordingStatusText,
		isConnecting, isRecognizing,
		handleTouchStart, handleTouchMove, handleTouchEnd, destroyAsr,
	}
}