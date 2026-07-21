export function getOptimizedImageUrl(url, options = {}) {
	const safeUrl = String(url || '').trim()
	if (!safeUrl) {
		return ''
	}

	const { width = 0, quality = 0, format = '' } = options
	const processOptions = []
	if (Number(width || 0) > 0) {
		processOptions.push(`resize,w_${Number(width)}`)
	}
	if (Number(quality || 0) > 0) {
		processOptions.push(`quality,q_${Number(quality)}`)
	}
	if (format) {
		processOptions.push(`format,${String(format).trim()}`)
	}

	if (!processOptions.length || safeUrl.includes('x-oss-process=')) {
		return safeUrl
	}

	const joiner = safeUrl.includes('?') ? '&' : '?'
	return `${safeUrl}${joiner}x-oss-process=image/${processOptions.join('/')}`
}

export function getOptimizedAvatarUrl(url) {
	return getOptimizedImageUrl(url, {
		width: 160,
		quality: 80,
		format: 'webp'
	})
}
