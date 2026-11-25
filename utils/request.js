import { APP_CONFIG } from '@/config/app'
import { logRequestStart, logRequestEnd, logRequestError } from '@/utils/logger'
import { detectClientPlatform } from '@/utils/platform'

const DEFAULT_HEADERS = {
	'Content-Type': 'application/json',
	'X-Client-Platform': detectClientPlatform()
}

function getAccessToken() {
	return String(uni.getStorageSync(APP_CONFIG.storageKeys.accessToken) || '').trim()
}

export function getRefreshToken() {
	return String(uni.getStorageSync(APP_CONFIG.storageKeys.refreshToken) || '').trim()
}

export function clearAuthStorage() {
	uni.removeStorageSync(APP_CONFIG.storageKeys.accessToken)
	uni.removeStorageSync(APP_CONFIG.storageKeys.refreshToken)
	uni.removeStorageSync(APP_CONFIG.storageKeys.myUid)
}

export function setAuthStorage(authData = {}) {
	if (authData.access_token) {
		uni.setStorageSync(APP_CONFIG.storageKeys.accessToken, authData.access_token)
	}
	if (authData.refresh_token) {
		uni.setStorageSync(APP_CONFIG.storageKeys.refreshToken, authData.refresh_token)
	}
	if (authData.uid) {
		uni.setStorageSync(APP_CONFIG.storageKeys.myUid, authData.uid)
	}
}

function buildRequestUrl(api) {
	return `${APP_CONFIG.apiBaseUrl}${api}`
}

function buildResult(code, message, data = null) {
	return { code, message, data }
}

function normalizeRequestOptions(options = {}) {
	return {
		method: options.method || 'POST',
		needAccessToken: options.needAccessToken ?? options.needToken ?? true,
		autoRefreshAccessToken: options.autoRefreshAccessToken ?? options.autoRefresh ?? true,
		showErrorToast: options.showErrorToast ?? true,
		showServerErrorMessage: options.showServerErrorMessage ?? true,
		header: options.header || {},
		timeout: Number(options.timeout) > 0 ? Number(options.timeout) : APP_CONFIG.requestTimeout
	}
}

function getServerMessage(responseData = {}, fallbackMessage = '请求失败') {
	return String(responseData?.message || fallbackMessage).trim() || fallbackMessage
}

function redirectToLogin(message = '请先登录') {
	clearAuthStorage()
	uni.reLaunch({
		url: `${APP_CONFIG.loginPagePath}?message=${encodeURIComponent(message)}`
	})
}

function requestPromise(options) {
	return new Promise((resolve, reject) => {
		uni.request({
			...options,
			timeout: Number(options.timeout) > 0 ? Number(options.timeout) : APP_CONFIG.requestTimeout,
			success: resolve,
			fail: reject
		})
	})
}

export async function refreshToken() {
	const refreshTokenValue = getRefreshToken()
	if (!refreshTokenValue) {
		return buildResult(403, '缺少 refresh_token', null)
	}

	logRequestStart({
		path: '/get_token',
		method: 'POST',
		body: {}
	})

	const response = await requestPromise({
		url: buildRequestUrl('/get_token'),
		method: 'POST',
		header: {
			...DEFAULT_HEADERS,
			Authorization: `Bearer ${refreshTokenValue}`
		},
		data: {}
	}).catch(() => null)

	logRequestEnd({
		path: '/get_token',
		method: 'POST',
		result: response?.data || response || null
	})

	if (!response) {
		return buildResult(500, '刷新 token 失败，请检查网络', null)
	}

	if (response.statusCode !== 200) {
		return buildResult(response.statusCode, '刷新 token 请求失败', null)
	}

	const responseData = response.data || {}
	if (responseData.code === 200) {
		setAuthStorage(responseData.data || {})
		return buildResult(200, '刷新成功', responseData.data || {})
	}

	if (responseData.code === 403) {
		return buildResult(403, getServerMessage(responseData, '登录已失效，请重新登录'), null)
	}

	return buildResult(responseData.code || 500, getServerMessage(responseData), responseData.data || null)
}

// 统一请求入口：
// 1. api: 接口 path
// 2. data: 请求 body 参数
// 3. options: 请求设定
//    - needAccessToken: 是否自动携带 accessToken
//    - autoRefreshAccessToken: 接口返回 401 时是否自动刷新 accessToken 后重试
//    - showServerErrorMessage: 接口返回 500 时是否提示后端 message
//    - timeout: 单次请求超时时间（毫秒），不传则使用 APP_CONFIG.requestTimeout
export async function httpRequest(api, data = {}, options = {}) {
	const {
		method,
		needAccessToken,
		autoRefreshAccessToken,
		showErrorToast,
		showServerErrorMessage,
		timeout,
		header: customHeader
	} = normalizeRequestOptions(options)

	const requestTimeout = Number(timeout) > 0 ? Number(timeout) : APP_CONFIG.requestTimeout

	const header = {
		...DEFAULT_HEADERS,
		...customHeader
	}
	if (needAccessToken) {
		const accessToken = getAccessToken()
		if (!accessToken) {
			redirectToLogin('请先登录')
			return buildResult(401, '未登录', null)
		}
		header.Authorization = `Bearer ${accessToken}`
	}

	logRequestStart({
		path: api,
		method,
		body: data
	})

	try {
		const response = await requestPromise({
			url: buildRequestUrl(api),
			method,
			header,
			data,
			timeout: requestTimeout
		})

		logRequestEnd({
			path: api,
			method,
			result: response?.data || response || null
		})

		if (response.statusCode !== 200) {
			if (showErrorToast) {
				uni.showToast({ title: '网络异常', icon: 'none' })
			}
			return buildResult(response.statusCode, '网络异常', null)
		}

		const responseData = response.data || {}
		if (responseData.code === 401 && autoRefreshAccessToken) {
			const refreshResult = await refreshToken()
			if (refreshResult.code === 200) {
				return httpRequest(api, data, { ...options, autoRefreshAccessToken: false, autoRefresh: false, timeout: requestTimeout })
			}

			if (refreshResult.code === 403) {
				redirectToLogin(refreshResult.message || '登录已失效，请重新登录')
				return refreshResult
			}

			if (showErrorToast) {
				uni.showToast({ title: refreshResult.message || '刷新登录状态失败', icon: 'none' })
			}
			return refreshResult
		}

		if (responseData.code === 403) {
			redirectToLogin(getServerMessage(responseData, '登录已失效，请重新登录'))
			return responseData
		}

		if (responseData.code === 500 && showErrorToast && showServerErrorMessage) {
			uni.showToast({ title: getServerMessage(responseData, '服务器开小差了'), icon: 'none' })
			return responseData
		}

		if (responseData.code !== 200 && responseData.code !== 500 && showErrorToast) {
			uni.showToast({ title: getServerMessage(responseData), icon: 'none' })
		}

		return responseData
	} catch (error) {
		logRequestError({
			path: api,
			method,
			error
		})
		if (showErrorToast) {
			uni.showToast({ title: '请求失败，请检查网络', icon: 'none' })
		}
		return buildResult(500, error?.message || '请求失败', null)
	}
}

/** 将服务端 UTF-8 字节解码为字符串；小程序没有 TextDecoder 时使用轻量兜底。 */
function decodeUtf8(buffer) {
	const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer)
	if (typeof TextDecoder !== 'undefined') {
		return new TextDecoder('utf-8').decode(bytes)
	}
	let result = ''
	let i = 0
	while (i < bytes.length) {
		const first = bytes[i++]
		let code = first
		if ((first & 0xE0) === 0xC0) {
			code = ((first & 0x1F) << 6) | (bytes[i++] & 0x3F)
		} else if ((first & 0xF0) === 0xE0) {
			code = ((first & 0x0F) << 12) | ((bytes[i++] & 0x3F) << 6) | (bytes[i++] & 0x3F)
		} else if ((first & 0xF8) === 0xF0) {
			code = ((first & 0x07) << 18) | ((bytes[i++] & 0x3F) << 12) | ((bytes[i++] & 0x3F) << 6) | (bytes[i++] & 0x3F)
		}
		if (code <= 0xFFFF) {
			result += String.fromCharCode(code)
		} else {
			code -= 0x10000
			result += String.fromCharCode(0xD800 + (code >> 10), 0xDC00 + (code & 0x3FF))
		}
	}
	return result
}

/** NDJSON 按字节切行，避免中文恰好在两个网络包之间时被截断。 */
function createNdjsonParser(onEvent) {
	let pending = new Uint8Array(0)
	let chain = Promise.resolve()
	const enqueue = (rawLine) => {
		const line = String(rawLine || '').trim()
		if (!line) return
		chain = chain.then(() => onEvent(JSON.parse(line)))
	}
	const push = (chunk) => {
		const bytes = chunk instanceof Uint8Array ? chunk : new Uint8Array(chunk)
		const merged = new Uint8Array(pending.length + bytes.length)
		merged.set(pending)
		merged.set(bytes, pending.length)
		let start = 0
		for (let i = 0; i < merged.length; i++) {
			if (merged[i] === 10) {
				enqueue(decodeUtf8(merged.slice(start, i)))
				start = i + 1
			}
		}
		pending = merged.slice(start)
		return chain
	}
	const pushText = (text) => {
		String(text || '').split(/\r?\n/).forEach(enqueue)
		return chain
	}
	const flush = async () => {
		await chain
		if (pending.length > 0) {
			const last = decodeUtf8(pending)
			pending = new Uint8Array(0)
			enqueue(last)
			await chain
		}
	}
	return { push, pushText, flush }
}

/**
 * 流式 JSON Lines 请求。H5 使用 fetch ReadableStream，其他端使用
 * uni.request enableChunked/onChunkReceived；不支持分块时会在结束后整包解析。
 */
export async function httpStreamRequest(api, data = {}, options = {}) {
	const {
		method,
		needAccessToken,
		autoRefreshAccessToken,
		showErrorToast,
		showServerErrorMessage,
		timeout,
		header: customHeader
	} = normalizeRequestOptions(options)
	const onEvent = typeof options.onEvent === 'function' ? options.onEvent : () => {}
	const header = {
		...DEFAULT_HEADERS,
		Accept: 'application/x-ndjson',
		...customHeader
	}
	if (needAccessToken) {
		const accessToken = getAccessToken()
		if (!accessToken) {
			redirectToLogin('请先登录')
			return buildResult(401, '未登录', null)
		}
		header.Authorization = `Bearer ${accessToken}`
	}

	const handleJsonResponse = async (responseData = {}) => {
		if (responseData.code === 401 && autoRefreshAccessToken) {
			const refreshResult = await refreshToken()
			if (refreshResult.code === 200) {
				return httpStreamRequest(api, data, { ...options, autoRefreshAccessToken: false, autoRefresh: false })
			}
			if (refreshResult.code === 403) redirectToLogin(refreshResult.message || '登录已失效，请重新登录')
			return refreshResult
		}
		if (responseData.code === 403) {
			redirectToLogin(getServerMessage(responseData, '登录已失效，请重新登录'))
			return responseData
		}
		if (responseData.code === 500 && showErrorToast && showServerErrorMessage) {
			uni.showToast({ title: getServerMessage(responseData, '服务器开小差了'), icon: 'none' })
		} else if (responseData.code !== 200 && responseData.code !== 500 && showErrorToast) {
			uni.showToast({ title: getServerMessage(responseData), icon: 'none' })
		}
		return responseData
	}
	const handleJsonOrBatch = async (responseData = {}) => {
		const segments = responseData.data && Array.isArray(responseData.data.segments)
			? responseData.data.segments
			: null
		if (responseData.code === 200 && segments) {
			// 旧后端或非流式降级：整包到达后复用同一套分段缓存与播放逻辑。
			await onEvent({ type: 'start', total_segments: Number(responseData.data.total_segments) || segments.length })
			for (const segment of segments) {
				await onEvent({ type: 'segment', ...segment })
			}
			await onEvent({
				type: 'done',
				success: true,
				total_segments: Number(responseData.data.total_segments) || segments.length,
				failed_segments: [],
				usage: responseData.data.usage,
			})
			return buildResult(200, 'success', { stream: false })
		}
		return handleJsonResponse(responseData)
	}
	const requestTimeout = Number(timeout) > 0 ? Number(timeout) : 600000
	logRequestStart({ path: api, method, body: { ...data, stream: true } })

	// #ifdef H5
	try {
		const response = await fetch(buildRequestUrl(api), {
			method,
			headers: header,
			body: JSON.stringify(data)
		})
		if (!response.ok) return buildResult(response.status, '网络异常', null)
		const contentType = String(response.headers.get('content-type') || '')
		if (!contentType.includes('ndjson')) {
			const responseData = await response.json()
			return handleJsonOrBatch(responseData)
		}
		const parser = createNdjsonParser(onEvent)
		if (response.body && typeof response.body.getReader === 'function') {
			const reader = response.body.getReader()
			while (true) {
				const { done, value } = await reader.read()
				if (done) break
				if (value) await parser.push(value)
			}
		} else {
			parser.pushText(await response.text())
		}
		await parser.flush()
		logRequestEnd({ path: api, method, result: { stream: true } })
		return buildResult(200, 'success', { stream: true })
	} catch (error) {
		logRequestError({ path: api, method, error })
		if (showErrorToast) uni.showToast({ title: '请求失败，请检查网络', icon: 'none' })
		return buildResult(500, error?.message || '流式请求中断', { partial: true })
	}
	// #endif

	// #ifndef H5
	return new Promise((resolve) => {
		const parser = createNdjsonParser(onEvent)
		let receivedChunks = false
		let settled = false
		const finish = (result) => {
			if (settled) return
			settled = true
			resolve(result)
		}
		const task = uni.request({
			url: buildRequestUrl(api),
			method,
			header,
			data,
			timeout: requestTimeout,
			enableChunked: true,
			success: async (response) => {
				try {
					if (response.statusCode !== 200) {
						finish(buildResult(response.statusCode, '网络异常', null))
						return
					}
					const isArrayBuffer = response.data instanceof ArrayBuffer
					if (response.data && typeof response.data === 'object' && !isArrayBuffer) {
						finish(await handleJsonOrBatch(response.data))
						return
					}
					if (!receivedChunks) {
						if (typeof response.data === 'string') parser.pushText(response.data)
						else if (isArrayBuffer) parser.push(response.data)
					}
					await parser.flush()
					logRequestEnd({ path: api, method, result: { stream: true } })
					finish(buildResult(200, 'success', { stream: true }))
				} catch (error) {
					logRequestError({ path: api, method, error })
					finish(buildResult(500, error?.message || '流式请求中断', { partial: true }))
				}
			},
			fail: (error) => {
				logRequestError({ path: api, method, error })
				finish(buildResult(500, error?.errMsg || '流式请求失败', { partial: true }))
			}
		})
		if (task && typeof task.onChunkReceived === 'function') {
			task.onChunkReceived((chunk) => {
				if (!chunk || !chunk.data) return
				receivedChunks = true
				parser.push(chunk.data).catch(() => {})
			})
		}
	})
	// #endif
}

export function getCurrentUid() {
	return String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}
