import { ref } from 'vue'
import { httpRequest } from '@/utils/request'
import { createTencentRealtimeAsrSession } from '@/utils/tencentRealtimeAsr'

/**
 * ASR 实时语音识别 composable
 * 抽取自 AiFloatingAssistant.vue 和 ai.vue 的公共逻辑
 * @param {Object} options
 * @param {Function} options.onSend - 识别完成后发送文字的回调
 * @param {Function} options.onAppend - 识别完成后追加到输入框的回调
 * @param {Function} options.isSending - 返回当前是否正在发送AI消息的函数
 * @param {String} options.debugTag - 日志标识
 */
export function useAsrVoice({ onSend, onAppend, isSending, debugTag = 'ASR' }) {
	const isRecording = ref(false)
	const recognizedText = ref('')
	const canRecord = ref(false)
	const recordingState = ref('normal')
	const startY = ref(0)
	const startX = ref(0)
	const recordingStatusText = ref('')
	const isConnecting = ref(false)
	const isRecognizing = ref(false)

	let asrSession = null
	let resultText = ''
	let lastMoveTs = 0
	let finalAction = 'send'
	let asrPressStartTs = 0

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
			if (typeof onAppend === 'function') {
				onAppend(recognizedText.value)
			}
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

	async function fetchAsrAuthParams() {
		const response = await httpRequest('/ai/asr_auth', {}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '语音识别鉴权失败', icon: 'none' })
			return null
		}
		return response.data || null
	}

	async function startAsr() {
		resultText = ''
		let authParams = null
		try {
			authParams = await fetchAsrAuthParams()
		} catch (error) {
			uni.showToast({ title: '语音识别鉴权失败', icon: 'none' })
			return false
		}

		if (!authParams || !isRecording.value) {
			return false
		}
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
				onError: (error) => {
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
				},
			})
			asrSession.start()
		} catch (error) {
			console.error(`[${debugTag}] 创建语音识别会话失败`, error)
			uni.showToast({ title: error?.message || '语音识别启动失败', icon: 'none' })
			return false
		}

		wx.vibrateShort()
		return true
	}

	// 触摸事件
	function handleTouchStart(e) {
		e.preventDefault()
		if (isRecording.value || (typeof isSending === 'function' && isSending())) return

		const touch = e.touches ? e.touches[0] : e
		startY.value = touch.clientY
		startX.value = touch.clientX

		requestRecordPermission().then(async granted => {
			if (!granted) {
				uni.showToast({ title: '请先授权录音权限', icon: 'none' })
				return
			}

			isRecording.value = true
			asrPressStartTs = Date.now()
			recognizedText.value = ''
			resultText = ''
			recordingState.value = 'normal'
			finalAction = 'send'
			isConnecting.value = true
			isRecognizing.value = false
			recordingStatusText.value = '正在连接...'

			const started = await startAsr()
			if (!started) {
				isRecording.value = false
				isConnecting.value = false
				isRecognizing.value = false
			}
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

		if (recordingState.value === 'cancel') {
			finalAction = 'cancel'
			recognizedText.value = ''
			resultText = ''
			recordingState.value = 'normal'
		} else if (recordingState.value === 'send') {
			finalAction = 'append'
			recordingState.value = 'normal'
		} else {
			finalAction = 'send'
			recordingState.value = 'normal'
		}

		isRecording.value = false
		isConnecting.value = false
		isRecognizing.value = false

		if (asrSession) {
			asrSession.stop()
		}

		if (finalAction === 'cancel') {
			uni.showToast({ title: '已取消', icon: 'none' })
			return
		}
	}

	function destroyAsr() {
		if (asrSession) {
			try {
				finalAction = 'cancel'
				asrSession.destroy()
			} catch (e) {}
			asrSession = null
		}
	}

	return {
		isRecording,
		recognizedText,
		canRecord,
		recordingState,
		recordingStatusText,
		isConnecting,
		isRecognizing,
		requestRecordPermission,
		handleTouchStart,
		handleTouchMove,
		handleTouchEnd,
		destroyAsr,
	}
}
