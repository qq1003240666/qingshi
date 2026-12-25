import { ref } from 'vue'
import { httpRequest } from '@/utils/request'
import { createTencentRealtimeAsrSession } from '@/utils/tencentRealtimeAsr'
import { logInfo } from '@/utils/logger'

// 常驻监听：一次录音持续采集，按音量做断句（静音 500ms 视为一句话结束）
const RECORDER_CONFIG = {
	duration: 600000,
	sampleRate: 16000,
	numberOfChannels: 1,
	audioSource: 'auto',
	format: 'pcm',
	frameSize: 6,
}

const SPEECH_ON_VOLUME = 12 // 判定开始说话
const SPEECH_OFF_VOLUME = 6 // 判定静音
const SILENCE_MS = 2000 // 静音多久断句
const MAX_UTTERANCE_MS = 55000 // 单句最长时长，避免超出 ASR 会话
const AUTH_CACHE_MS = 120000 // 鉴权参数复用时长
const PRE_BUFFER_LIMIT = 24 // 建连期间缓存的音频帧数（约 4.6s）
const RESUME_QUIET_MS = 250 // 恢复监听后忽略的静音时长（避免播报尾音）

export function useContinuousAsr({ onSend, onUtterance, debugTag = 'CONTINUOUS_ASR' } = {}) {
	const isListening = ref(false)
	const volume = ref(0)
	const partialText = ref('')
	const isConnecting = ref(false)

	let recorder = null
	let session = null
	let connecting = false
	let paused = false
	let speechStarted = false
	let lastLoudTs = 0
	let utteranceStartTs = 0
	let preBuffer = []
	let resultText = ''
	let authCache = null
	let authFetchedAt = 0
	let authPromise = null
	let pausedUntilTs = 0
	let destroyed = false

	function safeToast(title) {
		try { uni.showToast({ title: String(title || '').slice(0, 30), icon: 'none' }) } catch (_) {}
	}

	function calcVolume(frameBuffer) {
		try {
			const samples = new Int16Array(frameBuffer)
			if (!samples.length) return 0
			let sum = 0
			for (let i = 0; i < samples.length; i += 1) {
				const value = samples[i] / 32768
				sum += value * value
			}
			const rms = Math.sqrt(sum / samples.length)
			return Math.min(100, Math.round(rms * 320))
		} catch (error) {
			return 0
		}
	}

	function resetUtterance() {
		speechStarted = false
		lastLoudTs = 0
		utteranceStartTs = 0
		preBuffer = []
		resultText = ''
		partialText.value = ''
	}

	function destroySession() {
		if (!session) return
		try { session.destroy() } catch (_) {}
		session = null
	}

	function ensureAuth() {
		if (authCache && Date.now() - authFetchedAt < AUTH_CACHE_MS) {
			return Promise.resolve(authCache)
		}
		if (authPromise) return authPromise
		authPromise = httpRequest('/ai/asr_auth', {}, { showErrorToast: false })
			.then((response) => {
				if (response.code === 200 && response.data && response.data.signature) {
					authCache = response.data
					authFetchedAt = Date.now()
					return authCache
				}
				return null
			})
			.catch((error) => {
				logInfo(debugTag, 'asr auth failed', error)
				return null
			})
			.finally(() => {
				authPromise = null
			})
		return authPromise
	}

	function prefetchAuth() {
		ensureAuth().catch(() => {})
	}

	function flushPreBuffer() {
		if (!session || !preBuffer.length) return
		const frames = preBuffer
		preBuffer = []
		frames.forEach((frame) => {
			try { session.sendFrame(frame, false) } catch (_) {}
		})
	}

	function startSession() {
		if (connecting || session || paused) return
		connecting = true
		isConnecting.value = true
		ensureAuth().then((authParams) => {
			if (destroyed || !isListening.value || paused) {
				connecting = false
				isConnecting.value = false
				return
			}
			if (!authParams) {
				connecting = false
				isConnecting.value = false
				safeToast('语音识别暂不可用')
				return
			}
			// 每句话用一份新的鉴权参数，避免长会话复用过期签名
			authCache = null
			authFetchedAt = 0
			const params = { ...authParams }
			delete params.auth_expire_seconds
			try {
				session = createTencentRealtimeAsrSession({
					authParams: params,
					debugTag,
					onRecognitionStart: () => {
						connecting = false
						isConnecting.value = false
						flushPreBuffer()
					},
					onRecognitionResultChange: ({ resultText: current }) => {
						partialText.value = current
					},
					onSentenceEnd: ({ resultText: stable }) => {
						resultText = stable
						partialText.value = stable
					},
					onRecognitionComplete: ({ resultText: finalText }) => {
						const candidates = [resultText, finalText, partialText.value]
							.map(item => String(item || '').trim())
						const text = candidates.reduce((longest, item) => (item.length > longest.length ? item : longest), '')
						// 断句时长要在 resetUtterance 之前取，供上层判断“是不是只说了半句”
						const durationMs = utteranceStartTs ? Math.max(Date.now() - utteranceStartTs, 0) : 0
						session = null
						connecting = false
						isConnecting.value = false
						resetUtterance()
						prefetchAuth()
						if (!text || destroyed || !isListening.value || paused) return
						// onUtterance 按“段”回调，由上层决定是否提交；onSend 保持旧行为直接提交
						if (typeof onUtterance === 'function') {
							try {
								onUtterance({ text, durationMs })
							} catch (error) {
								logInfo(debugTag, 'onUtterance failed', error)
							}
							return
						}
						if (typeof onSend === 'function') onSend(text)
					},
					onError: (error) => {
						logInfo(debugTag, 'asr session error', error)
						session = null
						connecting = false
						isConnecting.value = false
						resetUtterance()
					},
				})
				session.start()
			} catch (error) {
				logInfo(debugTag, 'create asr session failed', error)
				session = null
				connecting = false
				isConnecting.value = false
			}
		})
	}

	function finishUtterance() {
		const currentSession = session
		if (!currentSession) {
			resetUtterance()
			return
		}
		speechStarted = false
		lastLoudTs = 0
		utteranceStartTs = 0
		preBuffer = []
		partialText.value = ''
		try { currentSession.stop() } catch (_) {}
	}

	function handleFrame(frameBuffer) {
		const now = Date.now()
		if (!isListening.value || paused || now < pausedUntilTs || destroyed) {
			volume.value = 0
			return
		}
		const nextVolume = calcVolume(frameBuffer)
		volume.value = Math.round(volume.value * 0.45 + nextVolume * 0.55)

		if (session) {
			session.sendFrame(frameBuffer, false)
		} else if (connecting) {
			preBuffer.push(frameBuffer)
			if (preBuffer.length > PRE_BUFFER_LIMIT) preBuffer.shift()
		}

		if (!speechStarted && volume.value >= SPEECH_ON_VOLUME) {
			speechStarted = true
			utteranceStartTs = now
			lastLoudTs = now
			startSession()
			return
		}

		if (!speechStarted) return

		if (volume.value >= SPEECH_OFF_VOLUME) {
			lastLoudTs = now
		} else if (now - lastLoudTs >= SILENCE_MS) {
			finishUtterance()
			return
		}

		if (now - utteranceStartTs >= MAX_UTTERANCE_MS) {
			finishUtterance()
		}
	}

	function setupRecorder() {
		if (recorder) return
		recorder = wx.getRecorderManager()
		recorder.onFrameRecorded((res) => {
			if (!res || !res.frameBuffer) return
			handleFrame(res.frameBuffer)
		})
		recorder.onStop(() => {
			// 到达单次录音时长上限时自动续录
			if (isListening.value && !destroyed) {
				setTimeout(() => {
					if (!isListening.value || destroyed) return
					try { recorder.start(RECORDER_CONFIG) } catch (error) {
						logInfo(debugTag, 'recorder restart failed', error)
					}
				}, 120)
			}
		})
		recorder.onError((error) => {
			logInfo(debugTag, 'recorder error', { errMsg: error?.errMsg, error })
			isListening.value = false
			destroySession()
			const message = String(error?.errMsg || '')
			if (message.includes('auth') || message.includes('permission') || message.includes('deny')) {
				uni.showModal({
					title: '需要麦克风权限',
					content: '开启麦克风权限后，青灵才能听见你说话',
					confirmText: '去设置',
					success(res) {
						if (res.confirm) uni.openSetting({})
					}
				})
				return
			}
			if (message.includes('not support') || message.includes('no such device')) {
				uni.showModal({
					title: '当前环境不支持录音',
					content: '请用真机预览或在电脑上插入麦克风后重试',
					showCancel: false
				})
				return
			}
			if (message.includes('no recorder auth') || message.includes('auth deny')) {
				uni.showModal({
					title: '需要麦克风权限',
					content: '请在小程序设置里开启麦克风权限',
					confirmText: '去设置',
					success(res) {
						if (res.confirm) uni.openSetting({})
					}
				})
				return
			}
			safeToast('麦克风启动失败')
		})
	}

	function startListening() {
		if (isListening.value || destroyed) return
		if (typeof wx === 'undefined' || typeof wx.authorize !== 'function') {
			safeToast('请在微信里打开录音')
			return
		}
		try {
			wx.authorize({
				scope: 'scope.record',
				success: () => { _doStartListening() },
				fail: () => {
					uni.showModal({
						title: '需要麦克风权限',
						content: '开启麦克风权限后，青灵才能听见你说话',
						confirmText: '去设置',
						success(res) { if (res.confirm) uni.openSetting({}) }
					})
				}
			})
		} catch (error) {
			logInfo(debugTag, 'authorize error', error)
			_doStartListening()
		}
	}

	function _doStartListening() {
		isListening.value = true
		paused = false
		pausedUntilTs = 0
		resetUtterance()
		setupRecorder()
		try {
			recorder.start(RECORDER_CONFIG)
		} catch (error) {
			logInfo(debugTag, 'recorder start failed', error)
			isListening.value = false
			safeToast('麦克风启动失败')
			return
		}
		prefetchAuth()
	}

	function stopListening() {
		if (!isListening.value) return
		isListening.value = false
		paused = false
		destroySession()
		resetUtterance()
		volume.value = 0
		try { recorder && recorder.stop() } catch (_) {}
	}

	// AI 回复/播报期间暂停识别，避免把扬声器声音录进去
	function pauseListening() {
		paused = true
		destroySession()
		resetUtterance()
		volume.value = 0
	}

	function resumeListening() {
		if (!isListening.value || destroyed) return
		paused = false
		pausedUntilTs = Date.now() + RESUME_QUIET_MS
		resetUtterance()
		prefetchAuth()
	}

	function destroy() {
		destroyed = true
		stopListening()
		if (recorder) {
			try { recorder.offFrameRecorded && recorder.offFrameRecorded() } catch (_) {}
			try { recorder.offStop && recorder.offStop() } catch (_) {}
			try { recorder.offError && recorder.offError() } catch (_) {}
		}
		recorder = null
	}

	return {
		isListening,
		volume,
		partialText,
		isConnecting,
		startListening,
		stopListening,
		pauseListening,
		resumeListening,
		destroy,
	}
}

export default useContinuousAsr
