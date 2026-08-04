import { APP_CONFIG } from '@/config/app'

const DEFAULT_HEADERS = {
	'Content-Type': 'application/json'
}

function getLogTimeText() {
	const now = new Date()
	const year = now.getFullYear()
	const month = String(now.getMonth() + 1).padStart(2, '0')
	const day = String(now.getDate()).padStart(2, '0')
	const hour = String(now.getHours()).padStart(2, '0')
	const minute = String(now.getMinutes()).padStart(2, '0')
	const second = String(now.getSeconds()).padStart(2, '0')
	const millisecond = String(now.getMilliseconds()).padStart(3, '0')
	return `${year}-${month}-${day} ${hour}:${minute}:${second}.${millisecond}`
}

function safeLogData(data) {
	try {
		return JSON.parse(JSON.stringify(data ?? null))
	} catch (error) {
		return data
	}
}

function logRequestStart({ path, method, body }) {
	console.log(`[request][start] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		body: safeLogData(body)
	})
}

function logRequestEnd({ path, method, result }) {
	console.log(`[request][end] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		result: safeLogData(result)
	})
}

function logRequestError({ path, method, error }) {
	console.error(`[request][error] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		error: error?.message || error || 'unknown error'
	})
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

export function getCurrentUid() {
	return String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}
