import { APP_CONFIG } from '@/config/app'

const EXPIRE_MS = 7 * 24 * 60 * 60 * 1000
const MAX_CACHE_COUNT = 80

let previewImageCacheMap = null
const pendingTaskMap = {}

function normalizeUrl(url = '') {
	// 剥离首尾反引号：历史数据/配置污染会出现 `https://...` 形态，会被误判为非远程地址
	return String(url || '').trim().replace(/^`+|`+$/g, '').trim()
}

function getStorageKey() {
	return APP_CONFIG.storageKeys?.previewImageCache || 'previewImageCache'
}

function isRemoteImage(url = '') {
	return /^https?:\/\//i.test(normalizeUrl(url))
}

function normalizeTimestamp(value, fallbackValue = Date.now()) {
	const timestamp = Number(value || 0)
	return Number.isFinite(timestamp) && timestamp > 0 ? timestamp : fallbackValue
}

function isExpired(cacheItem) {
	return !cacheItem || !cacheItem.expireAt || Date.now() >= Number(cacheItem.expireAt)
}

function normalizeCacheItem(url = '', cacheItem = {}) {
	const safeUrl = normalizeUrl(url)
	if (!isRemoteImage(safeUrl) || !cacheItem || typeof cacheItem !== 'object') {
		return null
	}
	const localPath = normalizeUrl(cacheItem.localPath)
	if (!localPath) {
		return null
	}
	return {
		localPath,
		updatedAt: normalizeTimestamp(cacheItem.updatedAt),
		expireAt: normalizeTimestamp(cacheItem.expireAt, Date.now() + EXPIRE_MS)
	}
}

function normalizeCacheMap(localData) {
	if (!localData || typeof localData !== 'object' || Array.isArray(localData)) {
		return {}
	}
	const nextCacheMap = {}
	Object.keys(localData).forEach(url => {
		const normalizedItem = normalizeCacheItem(url, localData[url])
		if (normalizedItem && !isExpired(normalizedItem)) {
			nextCacheMap[normalizeUrl(url)] = normalizedItem
		}
	})
	return nextCacheMap
}

function ensureCacheMap() {
	if (previewImageCacheMap && typeof previewImageCacheMap === 'object') {
		return previewImageCacheMap
	}
	const localData = uni.getStorageSync(getStorageKey())
	previewImageCacheMap = normalizeCacheMap(localData)
	if (localData && typeof localData === 'object' && Object.keys(localData).length !== Object.keys(previewImageCacheMap).length) {
		saveCacheMap()
	}
	return previewImageCacheMap
}

function saveCacheMap() {
	uni.setStorageSync(getStorageKey(), ensureCacheMap())
}

function touchCachedItem(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) return null
	const cacheItem = ensureCacheMap()[safeUrl]
	if (!cacheItem || isExpired(cacheItem)) return null
	cacheItem.updatedAt = Date.now()
	saveCacheMap()
	return cacheItem
}

function getCachedItem(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) return null
	const cacheItem = ensureCacheMap()[safeUrl]
	if (isExpired(cacheItem)) {
		if (cacheItem) {
			delete ensureCacheMap()[safeUrl]
			saveCacheMap()
			removeSavedPreviewFile(cacheItem.localPath)
		}
		return null
	}
	return touchCachedItem(safeUrl)
}

function setCachedItem(url = '', localPath = '') {
	const safeUrl = normalizeUrl(url)
	const safeLocalPath = normalizeUrl(localPath)
	if (!safeUrl || !safeLocalPath) return safeLocalPath
	ensureCacheMap()[safeUrl] = {
		localPath: safeLocalPath,
		updatedAt: Date.now(),
		expireAt: Date.now() + EXPIRE_MS
	}
	saveCacheMap()
	return safeLocalPath
}

function removeSavedPreviewFile(filePath = '') {
	const safePath = normalizeUrl(filePath)
	if (!safePath) return
	// #ifndef H5
	uni.getFileSystemManager().removeSavedFile({ filePath: safePath, fail: () => {} })
	// #endif
}

function prunePreviewImageCache() {
	const entries = Object.entries(ensureCacheMap())
	if (!entries.length) return
	const expiredEntries = entries.filter(([, item]) => isExpired(item))
	for (const [url] of expiredEntries) {
		delete previewImageCacheMap[url]
	}
	const activeEntries = Object.entries(ensureCacheMap()).sort((left, right) => Number(right[1]?.updatedAt || 0) - Number(left[1]?.updatedAt || 0))
	const overflowEntries = activeEntries.slice(MAX_CACHE_COUNT)
	for (const [url] of overflowEntries) {
		delete previewImageCacheMap[url]
	}
	if (expiredEntries.length || overflowEntries.length) {
		saveCacheMap()
	}
	for (const [, item] of [...expiredEntries, ...overflowEntries]) {
		removeSavedPreviewFile(item?.localPath)
	}
}

function encodeRemoteUrl(url = '') {
	const safeUrl = normalizeUrl(url)
	return isRemoteImage(safeUrl) ? encodeURI(safeUrl) : safeUrl
}

function downloadFilePromise(url = '') {
	return new Promise((resolve, reject) => {
		uni.downloadFile({ url, success: resolve, fail: reject })
	})
}

function saveFilePromise(tempFilePath = '') {
	return new Promise((resolve, reject) => {
		// uni.saveFile / wx.saveFile 已废弃，改用 FileSystemManager.save
		uni.getFileSystemManager().save({ tempFilePath, success: resolve, fail: reject })
	})
}

function getImageInfoPromise(src = '') {
	return new Promise((resolve, reject) => {
		uni.getImageInfo({ src, success: resolve, fail: reject })
	})
}

export function getPreviewImageCachePathSync(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl || !isRemoteImage(safeUrl)) return safeUrl
	return getCachedItem(safeUrl)?.localPath || ''
}

export function clearPreviewImageCache(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) return
	const cacheItem = ensureCacheMap()[safeUrl]
	if (cacheItem) {
		delete ensureCacheMap()[safeUrl]
		saveCacheMap()
		removeSavedPreviewFile(cacheItem.localPath)
	}
}

export async function cachePreviewImageUrl(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) return ''
	if (!isRemoteImage(safeUrl)) return safeUrl
	const cachedItem = getCachedItem(safeUrl)
	if (cachedItem?.localPath) return cachedItem.localPath
	const encodedUrl = encodeRemoteUrl(safeUrl)
	// #ifdef H5
	try {
		const imageInfo = await getImageInfoPromise(encodedUrl)
		return normalizeUrl(imageInfo?.path || encodedUrl) || encodedUrl
	} catch (error) {
		return ''
	}
	// #endif
	// #ifndef H5
	if (pendingTaskMap[safeUrl]) return pendingTaskMap[safeUrl]
	pendingTaskMap[safeUrl] = (async () => {
		try {
			const downloadResult = await downloadFilePromise(encodedUrl)
			if (Number(downloadResult?.statusCode) !== 200 || !downloadResult?.tempFilePath) {
				const imageInfo = await getImageInfoPromise(encodedUrl)
				return normalizeUrl(imageInfo?.path || '')
			}
			const saveResult = await saveFilePromise(downloadResult.tempFilePath)
			const savedFilePath = normalizeUrl(saveResult?.savedFilePath || downloadResult.tempFilePath)
			if (savedFilePath) {
				setCachedItem(safeUrl, savedFilePath)
				prunePreviewImageCache()
			}
			return savedFilePath
		} catch (error) {
			try {
				const imageInfo = await getImageInfoPromise(encodedUrl)
				return normalizeUrl(imageInfo?.path || '')
			} catch (fallbackError) {
				return ''
			}
		} finally {
			delete pendingTaskMap[safeUrl]
		}
	})()
	return pendingTaskMap[safeUrl]
	// #endif
}

export async function previewCachedImageUrls({ urls = [], current = '', loadingTitle = '加载图片...' } = {}) {
	void loadingTitle
	const normalizedUrls = (Array.isArray(urls) ? urls : [urls])
		.map(url => normalizeUrl(url))
		.filter(Boolean)
	if (!normalizedUrls.length) {
		uni.showToast({ title: '图片地址为空', icon: 'none' })
		return false
	}
	const currentUrl = normalizeUrl(current) || normalizedUrls[0]
	// 缓存命中用本地路径秒开；未命中的直接用远程地址预览，不再等待整批下载
	// （原实现会把列表全部图片 download+save 完才弹预览，图库几十张时表现为一直"加载图片"）
	const previewItems = normalizedUrls.map(url => ({
		url,
		path: getPreviewImageCachePathSync(url) || encodeRemoteUrl(url)
	}))
	const previewUrls = previewItems.map(item => item.path).filter(Boolean)
	if (!previewUrls.length) {
		uni.showToast({ title: '图片地址为空', icon: 'none' })
		return false
	}
	const currentItem = previewItems.find(item => item.url === currentUrl)
	const currentPath = normalizeUrl(currentItem?.path) || previewUrls[0]
	uni.previewImage({
		urls: previewUrls,
		current: currentPath,
		fail: () => {
			clearPreviewImageCache(currentUrl)
			uni.showToast({ title: '预览图片失败', icon: 'none' })
		}
	})
	// 后台异步预热缓存供下次秒开：只预热当前图前后各 2 张，且串行执行，
	// 避免图库几十张时一次性向后端发起大量下载请求
	const currentIndex = Math.max(previewItems.findIndex(item => item.url === currentUrl), 0)
	const warmItems = previewItems.slice(Math.max(0, currentIndex - 2), currentIndex + 3)
	const warmPreviewCache = async () => {
		for (const item of warmItems) {
			if (getPreviewImageCachePathSync(item.url)) {
				continue
			}
			try {
				await cachePreviewImageUrl(item.url)
			} catch (error) {
				// 单张预热失败忽略，不影响预览
			}
		}
	}
	warmPreviewCache()
	return true
}
