import { APP_CONFIG } from '@/config/app'
import { getOptimizedAvatarUrl } from './image'

const EXPIRE_MS = 7 * 24 * 60 * 60 * 1000
const MAX_CACHE_COUNT = 80

let avatarCacheMap = null
const pendingTaskMap = {}

function normalizeUrl(url = '') {
	return String(url || '').trim()
}

function getStorageKey() {
	return APP_CONFIG.storageKeys?.avatarImageCache || 'avatarImageCache'
}

function isRemoteAvatar(url = '') {
	const safeUrl = normalizeUrl(url)
	return /^https?:\/\//i.test(safeUrl)
}

function normalizeTimestamp(value, fallbackValue = Date.now()) {
	const timestamp = Number(value || 0)
	return Number.isFinite(timestamp) && timestamp > 0 ? timestamp : fallbackValue
}

function normalizeCacheItem(url = '', cacheItem = {}) {
	const safeUrl = normalizeUrl(url)
	if (!isRemoteAvatar(safeUrl) || !cacheItem || typeof cacheItem !== 'object') {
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
	if (avatarCacheMap && typeof avatarCacheMap === 'object') {
		return avatarCacheMap
	}
	const localData = uni.getStorageSync(getStorageKey())
	avatarCacheMap = normalizeCacheMap(localData)
	if (localData && typeof localData === 'object' && Object.keys(localData).length !== Object.keys(avatarCacheMap).length) {
		saveCacheMap()
	}
	return avatarCacheMap
}

function saveCacheMap() {
	uni.setStorageSync(getStorageKey(), ensureCacheMap())
}

function isExpired(cacheItem) {
	return !cacheItem || !cacheItem.expireAt || Date.now() >= Number(cacheItem.expireAt)
}

function touchCachedItem(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) {
		return null
	}
	const cacheItem = ensureCacheMap()[safeUrl]
	if (!cacheItem || isExpired(cacheItem)) {
		return null
	}
	cacheItem.updatedAt = Date.now()
	saveCacheMap()
	return cacheItem
}

function getCachedItem(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) {
		return null
	}
	const cacheItem = ensureCacheMap()[safeUrl]
	if (isExpired(cacheItem)) {
		if (cacheItem) {
			delete ensureCacheMap()[safeUrl]
			saveCacheMap()
		}
		return null
	}
	return touchCachedItem(safeUrl)
}

function setCachedItem(url = '', localPath = '') {
	const safeUrl = normalizeUrl(url)
	const safeLocalPath = normalizeUrl(localPath)
	if (!safeUrl || !safeLocalPath) {
		return safeLocalPath
	}
	ensureCacheMap()[safeUrl] = {
		localPath: safeLocalPath,
		updatedAt: Date.now(),
		expireAt: Date.now() + EXPIRE_MS
	}
	saveCacheMap()
	return safeLocalPath
}

function pruneAvatarCache() {
	const entries = Object.entries(ensureCacheMap())
	if (!entries.length) {
		return
	}
	const expiredEntries = entries.filter(([, item]) => isExpired(item))
	for (const [url] of expiredEntries) {
		delete avatarCacheMap[url]
	}
	const activeEntries = Object.entries(ensureCacheMap()).sort((left, right) => Number(right[1]?.updatedAt || 0) - Number(left[1]?.updatedAt || 0))
	const overflowEntries = activeEntries.slice(MAX_CACHE_COUNT)
	for (const [url] of overflowEntries) {
		delete avatarCacheMap[url]
	}
	if (expiredEntries.length || overflowEntries.length) {
		saveCacheMap()
	}
	// #ifndef H5
	for (const [, item] of [...expiredEntries, ...overflowEntries]) {
		const localPath = normalizeUrl(item?.localPath)
		if (!localPath) {
			continue
		}
		try {
			const fs = uni.getFileSystemManager ? uni.getFileSystemManager() : null
			if (fs && typeof fs.removeSavedFile === 'function') {
				fs.removeSavedFile({ filePath: localPath, fail: () => {} })
			}
		} catch (_) {
			// 忽略
		}
	}
	// #endif
}

function saveFilePromise(tempFilePath = '') {
	return new Promise((resolve, reject) => {
		// uni.saveFile / wx.saveFile 已废弃，改用 FileSystemManager.saveFile
		const fs = uni.getFileSystemManager ? uni.getFileSystemManager() : null
		if (fs && typeof fs.saveFile === 'function') {
			fs.saveFile({ tempFilePath, success: resolve, fail: reject })
			return
		}
		uni.saveFile({ tempFilePath, success: resolve, fail: reject })
	})
}

function downloadFilePromise(url = '') {
	return new Promise((resolve, reject) => {
		uni.downloadFile({
			url,
			success: resolve,
			fail: reject
		})
	})
}

export function getAvatarDisplayUrlSync(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) {
		return ''
	}
	const cachedItem = getCachedItem(safeUrl)
	if (cachedItem?.localPath) {
		return cachedItem.localPath
	}
	return getOptimizedAvatarUrl(safeUrl)
}

/**
 * 头像加载失败时的回退入口（典型场景：清除缓存后 __store__ 本地文件被删除，但缓存映射仍在）
 * - 删除失效的本地缓存映射，避免之后继续返回死路径
 * - 后台重新下载并写入缓存，成功后 getAvatarDisplayUrlSync 会返回新的本地路径
 * - 同步返回 OSS 优化地址，供组件立即回退显示
 */
export function fallbackAvatarToRemote(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl || !isRemoteAvatar(safeUrl)) {
		return ''
	}
	const cacheMap = ensureCacheMap()
	if (cacheMap[safeUrl]) {
		delete cacheMap[safeUrl]
		saveCacheMap()
	}
	cacheAvatarUrl(safeUrl).catch(() => {})
	return getOptimizedAvatarUrl(safeUrl)
}

export async function cacheAvatarUrl(url = '') {
	const safeUrl = normalizeUrl(url)
	if (!safeUrl) {
		return ''
	}
	if (!isRemoteAvatar(safeUrl)) {
		return safeUrl
	}
	const cachedItem = getCachedItem(safeUrl)
	if (cachedItem?.localPath) {
		return cachedItem.localPath
	}
	const optimizedAvatarUrl = getOptimizedAvatarUrl(safeUrl)
	// #ifdef H5
	return optimizedAvatarUrl
	// #endif
	// #ifndef H5
	if (pendingTaskMap[safeUrl]) {
		return pendingTaskMap[safeUrl]
	}
	pendingTaskMap[safeUrl] = (async () => {
		try {
			const downloadResult = await downloadFilePromise(optimizedAvatarUrl)
			if (Number(downloadResult?.statusCode) !== 200 || !downloadResult?.tempFilePath) {
				return optimizedAvatarUrl
			}
			const saveResult = await saveFilePromise(downloadResult.tempFilePath)
			const savedFilePath = normalizeUrl(saveResult?.savedFilePath || downloadResult.tempFilePath)
			setCachedItem(safeUrl, savedFilePath)
			pruneAvatarCache()
			return savedFilePath || optimizedAvatarUrl
		} catch (error) {
			return optimizedAvatarUrl
		} finally {
			delete pendingTaskMap[safeUrl]
		}
	})()
	return pendingTaskMap[safeUrl]
	// #endif
}
