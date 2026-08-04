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

	let processed = safeUrl
	if (processOptions.length && !safeUrl.includes('x-oss-process=')) {
		const joiner = safeUrl.includes('?') ? '&' : '?'
		processed = `${safeUrl}${joiner}x-oss-process=image/${processOptions.join('/')}`
	}

	return processed
}

export function getOptimizedAvatarUrl(url) {
	return getOptimizedImageUrl(url, {
		width: 160,
		quality: 80,
		format: 'webp'
	})
}
