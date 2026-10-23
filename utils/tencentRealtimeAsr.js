const ASR_BASE_URL = 'wss://asr.cloud.tencent.com/asr/v2/'

function toQueryString(params) {
	return Object.keys(params)
		.filter(key => params[key] !== undefined && params[key] !== null && params[key] !== '')
		.sort()
		.map(key => `${key}=${params[key]}`)
		.join('&')
}

function createError(message, extra = {}) {
	const error = new Error(message)
	Object.assign(error, extra)
	return error
}

export function createTencentRealtimeAsrSession(options = {}) {
	const {
		authParams,
		onRecognitionStart,
		onRecognitionResultChange,
		onSentenceEnd,
		onRecognitionComplete,
		onError,
		onRecorderStop,
		debugTag = 'ASR'
	} = options

	if (!authParams || !authParams.appid || !authParams.signature) {
		throw createError('语音识别鉴权参数不完整')
	}

	const wxRef = typeof wx !== 'undefined' ? wx : null
	if (!wxRef || typeof wxRef.connectSocket !== 'function') {
		throw createError('当前环境不支持微信实时语音识别')
	}

	let socketTask = null
	let isStarted = false
	let hasHandshake = false
	let isStopping = false
	let hasCompleted = false
	let hasSentEnd = false
	let finalPayload = null
	let resultText = ''

	function safeCall(handler, payload) {
		if (typeof handler !== 'function') return
		try { handler(payload) } catch (err) {
			console.error(`[${debugTag}] 回调执行失败`, err)
		}
	}

	function cleanupSocket() {
		if (!socketTask) return
		try { socketTask.close({ code: 1000, reason: 'client_close' }) } catch (err) {}
		socketTask = null
	}

	function finalizeIfNeeded() {
		if (hasCompleted) return
		hasCompleted = true
		cleanupSocket()
		safeCall(onRecognitionComplete, { resultText, payload: finalPayload })
	}

	function sendEndFrame() {
		if (!socketTask || hasCompleted || hasSentEnd) return
		hasSentEnd = true
		try { socketTask.send({ data: JSON.stringify({ type: 'end' }) }) } catch (err) {
			fail(createError('发送结束帧失败', { cause: err }))
		}
	}

	function fail(error) {
		if (hasCompleted) return
		hasCompleted = true
		cleanupSocket()
		safeCall(onError, error)
	}

	return {
		start() {
			if (isStarted) return
			isStarted = true

			const socketParams = {
				engine_model_type: authParams.engine_model_type,
				expired: authParams.expired,
				filter_punc: authParams.filter_punc,
				needvad: authParams.needvad,
				nonce: authParams.nonce,
				secretid: authParams.secretid,
				timestamp: authParams.timestamp,
				vad_silence_time: authParams.vad_silence_time,
				voice_format: authParams.voice_format,
				voice_id: authParams.voice_id,
				word_info: authParams.word_info,
				signature: authParams.signature,
			}

			const url = `${ASR_BASE_URL}${authParams.appid}?${toQueryString(socketParams)}`
			socketTask = wxRef.connectSocket({
				url, method: 'GET',
				header: { 'content-type': 'application/json' },
			})

			socketTask.onOpen(() => {
				if (isStopping || hasCompleted) { cleanupSocket(); return }
				hasHandshake = true
				safeCall(onRecognitionStart)
			})

			socketTask.onMessage((res) => {
				let payload = null
				try { payload = JSON.parse(res.data) } catch (err) {
					fail(createError('解析识别结果失败', { raw: res.data }))
					return
				}
				if (payload.code && payload.code !== 0) {
					fail(createError(payload.message || '语音识别失败', { detail: payload }))
					return
				}
				if (payload.result) {
					const currentText = payload.result.voice_text_str || ''
					if (payload.result.slice_type === 2) {
						resultText += currentText
						safeCall(onSentenceEnd, { resultText, payload })
					} else {
						safeCall(onRecognitionResultChange, { resultText: `${resultText}${currentText}`, payload })
					}
				}
				if (payload.final === 1) {
					finalPayload = payload
					finalizeIfNeeded()
				}
			})

			socketTask.onError((err) => {
				fail(createError(err?.errMsg || err?.message || '连接腾讯语音服务失败', { detail: err, socketUrl: url }))
			})

			socketTask.onClose((res) => {
				if (hasCompleted) return
				if (finalPayload || (res && res.code === 1000)) { finalizeIfNeeded(); return }
				fail(createError('语音连接已断开', { detail: res }))
			})
		},

		// 由外部录音器调用：发送音频帧
		sendFrame(frameBuffer, isLastFrame) {
			if (!socketTask || !hasHandshake || isStopping || hasCompleted) return
			try {
				socketTask.send({ data: frameBuffer })
				if (isLastFrame) sendEndFrame()
			} catch (err) {
				fail(createError('发送音频分片失败', { cause: err }))
			}
		},

		// 由外部录音器调用：录音已停止
		notifyStop() {
			safeCall(onRecorderStop)
			sendEndFrame()
		},

		// 由外部录音器调用：录音出错
		notifyError(error) {
			fail(createError('录音失败', { detail: error }))
		},

		stop() {
			if (isStopping || hasCompleted) return
			isStopping = true
			if (!hasHandshake) cleanupSocket()
			sendEndFrame()
		},

		destroy() {
			isStopping = true
			hasCompleted = true
			cleanupSocket()
		}
	}
}