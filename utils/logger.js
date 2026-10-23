// 项目统一前端日志模块
// 本项目所有前端日志统一通过本模块打印，保持时间戳格式与字段结构一致
// 当前提供请求开始/结束/错误三个节点的日志方法，供 request.js 及其他模块使用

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

function getCurrentPagePath() {
	try {
		const pages = getCurrentPages()
		const current = pages?.[pages.length - 1]
		return current?.route || current?.__route__ || 'unknown'
	} catch (error) {
		return 'unknown'
	}
}

// 普通日志打印
// message: 日志内容（字符串）
// data: 可选附加数据，会经过安全序列化后输出
export function logInfo(message, data) {
	const page = getCurrentPagePath()
	const time = getLogTimeText()
	const tag = `[log][info] ${time} ${page}`
	if (data !== undefined) {
		console.log(tag, message, safeLogData(data))
	} else {
		console.log(tag, message)
	}
}

export function logRequestStart({ path, method, body }) {
	console.log(`[request][start] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		body: safeLogData(body)
	})
}

export function logRequestEnd({ path, method, result }) {
	console.log(`[request][end] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		result: safeLogData(result)
	})
}

export function logRequestError({ path, method, error }) {
	console.error(`[request][error] ${getLogTimeText()} ${method} ${path}`, {
		path,
		method,
		error: error?.message || error || 'unknown error'
	})
}
