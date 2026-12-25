<template>
	<view class="qs-page">
		<view class="qs-panel quota-panel">
			<view class="quota-head">
				<view class="quota-copy">
					<text class="quota-kicker">PERSONAL STORAGE</text>
					<text class="qs-title">我的存储相册</text>
					<text class="qs-subtitle">这里集中展示你已经上传的图片、视频与资料存档。</text>
				</view>
				<view class="quota-badge">
					<text class="quota-badge-text">{{ usedPercentText }}</text>
				</view>
			</view>

			<view class="quota-progress-track">
				<view class="quota-progress-fill" :style="{ width: `${usedPercent}%` }"></view>
			</view>

			<view class="quota-grid">
				<view class="quota-card">
					<text class="quota-label">已使用</text>
					<text class="quota-value">{{ formatBytes(quotaInfo.used_bytes) }}</text>
				</view>
				<view class="quota-card">
					<text class="quota-label">剩余可用</text>
					<text class="quota-value">{{ formatBytes(quotaInfo.remaining_bytes) }}</text>
				</view>
				<view class="quota-card">
					<text class="quota-label">总额度</text>
					<text class="quota-value">{{ formatBytes(quotaInfo.storage_limit_bytes) }}</text>
				</view>
			</view>
			<text class="progress-text">已使用空间配额 {{ usedPercentText }}</text>
			<view class="quota-action-row">
			<button class="qs-button quota-action-button secondary-action-button" :loading="syncingStorage" @click="syncStorageWithOss">校验存储</button>
			<button class="qs-button quota-action-button" @click="openUpgradePopup">提升配额</button>
		</view>
		<view class="invite-guide-row" @click="openInvitePopup">
			<text class="invite-guide-icon">&#183;</text>
			<text class="invite-guide-text">邀请好友也能增加配额</text>
			<text class="invite-guide-arrow">&#8250;</text>
		</view>
		</view>

		<view v-if="loading" class="qs-panel state-panel">
			<text class="state-text">正在加载你的上传记录...</text>
		</view>

		<view v-else-if="!fileList.length" class="qs-panel state-panel">
			<text class="state-text">还没有上传内容</text>
		</view>

		<view v-else class="gallery-grid">
			<view v-for="item in fileList" :key="item.upload_file_id" class="qs-panel gallery-item">
				<view class="gallery-status-tag" :class="`gallery-status-tag-${item.statusType}`">{{ item.statusText }}</view>
				<view v-if="item.is_masked" class="gallery-cover locked-cover">
					<text class="locked-text">受限资源</text>
				</view>
				<view v-else-if="item.status === 'invalid'" class="gallery-cover invalid-cover">
					<text class="locked-text">审核未通过</text>
				</view>
				<image v-else-if="item.media_type === 'image'" class="gallery-cover" lazy-load :src="getGalleryImageUrl(item.url)" mode="aspectFill" @click="previewImage(item)"></image>
				<video v-else-if="item.media_type === 'video'" class="gallery-cover" :src="item.url" object-fit="cover" :controls="true"></video>
				<view v-else class="gallery-cover file-cover">
					<text class="file-ext">{{ item.fileExtText }}</text>
				</view>

				<view class="gallery-info">
					<text class="item-meta">{{ item.bizTypeText }} · {{ item.mediaTypeText }}</text>
					<text class="item-meta">{{ item.sizeText }} · {{ item.createdAtText }}</text>
					<view class="owner-row">
					<image class="owner-avatar" lazy-load :src="item.ownerAvatar" mode="aspectFill"></image>
					<view class="owner-copy">
						<view class="owner-name-row">
							<text class="owner-name">{{ item.ownerName }}</text>
							<text class="owner-tag" :class="`owner-tag-${item.ownerTagType}`">{{ item.ownerTagText }}</text>
						</view>
					</view>
				</view>
				</view>
			</view>
		</view>

		<!-- 底部哨兵：进入视口即触发加载更多，比 onReachBottom 更可靠 -->
		<view v-if="fileList.length && hasMore" id="gallery-sentinel" class="gallery-sentinel"></view>

		<view v-if="fileList.length" class="gallery-more" @click="loadMoreFiles">
			<text class="gallery-more-text">{{ loadingMore ? '加载中…' : (hasMore ? '继续上滑或点击加载更多' : '已经到底啦') }}</text>
		</view>

		<storage-quota-upgrade-popup v-model:visible="upgradePopupVisible" @success="handleUpgradeSuccess" @invite="openInvitePopup" />

		<invite-quota-popup ref="invitePopupRef" v-model:visible="invitePopupVisible" />
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref, watch, onUnmounted } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom, onShareAppMessage } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import StorageQuotaUpgradePopup from '@/components/storage-quota-upgrade-popup/storage-quota-upgrade-popup.vue'
import InviteQuotaPopup from '@/components/invite-quota-popup/invite-quota-popup.vue'
import { getOptimizedImageUrl } from '@/utils/image'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getUserinfos } from '@/utils/userCache'
import { getCachedOrgInfo, getOrgInfo } from '@/utils/orgCache'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

function isOrgId(uid) {
	return String(uid || '').trim().startsWith('org_')
}

function getOwnerInfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	if (isOrgId(safeUid)) {
		return getCachedOrgInfo(safeUid)
	}
	return getCachedUser(safeUid) || {}
}

function getOwnerDisplayName(ownerInfo, uid) {
	if (isOrgId(uid)) {
		return ownerInfo.org_name || `组织${String(uid || '').slice(-6) || '未知'}`
	}
	return ownerInfo.nickname || `用户${String(uid || '').slice(-6) || '未知'}`
}

function getOwnerAvatar(ownerInfo) {
	return ownerInfo.avatar_display_url || ownerInfo.avatar || ownerInfo.avatar_url || defaultAvatar
}

const loading = ref(true)
const fileList = ref([])
// 后端分页：每页条数固定，滚动到底再请求下一页
const PAGE_SIZE = 20
const page = ref(1)
const hasMore = ref(false)
const loadingMore = ref(false)
// 头像/昵称补拉的最大并发（后端 /get_userinfo 限流为 60 次/分钟，这里刻意压低）
const OWNER_WARM_CONCURRENCY = 2
// 每次补拉之间的间隔，避免滚动浏览时瞬时打满限流
const OWNER_WARM_INTERVAL_MS = 250
const defaultAvatar = '/static/navigationbar/profile.png'
const upgradePopupVisible = ref(false)
const invitePopupVisible = ref(false)
const invitePopupRef = ref(null)
const syncingStorage = ref(false)
const quotaInfo = ref({
	storage_limit_bytes: 0,
	used_bytes: 0,
	reserved_bytes: 0,
	remaining_bytes: 0,
	usage_percent: 0,
	remaining_percent: 0
})

const imageUrlList = computed(() => fileList.value.filter(item => item.media_type === 'image' && item.url).map(item => item.url))
const usedPercent = computed(() => {
	if (Number(quotaInfo.value.storage_limit_bytes || 0) <= 0) {
		return 0
	}
	const percent = (Number(quotaInfo.value.used_bytes || 0) / Number(quotaInfo.value.storage_limit_bytes || 0)) * 100
	return Math.min(Math.max(Number(percent.toFixed(2)), 0), 100)
})
const usedPercentText = computed(() => `${usedPercent.value.toFixed(2)}%`)

function formatBytes(bytes) {
	const normalizedBytes = Number(bytes || 0)
	if (normalizedBytes <= 0) {
		return '0 B'
	}
	const unitList = ['B', 'KB', 'MB', 'GB', 'TB']
	let value = normalizedBytes
	let unitIndex = 0
	while (value >= 1024 && unitIndex < unitList.length - 1) {
		value /= 1024
		unitIndex += 1
	}
	const displayValue = value >= 100 || unitIndex === 0 ? value.toFixed(0) : value.toFixed(1)
	return `${displayValue} ${unitList[unitIndex]}`
}

function formatDate(dateValue) {
	const safeText = String(dateValue || '').trim()
	if (!safeText) {
		return '未知时间'
	}
	return safeText.length >= 10 ? safeText.slice(0, 10) : safeText
}

function getMediaTypeText(mediaType) {
	if (mediaType === 'image') {
		return '图片'
	}
	if (mediaType === 'video') {
		return '视频'
	}
	return '文件'
}

function getBizTypeText(bizType) {
	if (bizType === 'avatar') {
		return '头像'
	}
	if (bizType === 'career_media') {
		return '生涯资料'
	}
	if (bizType === 'time_capsule') {
		return '时光胶囊'
	}
	if (bizType === 'homepage') {
		return '个人主页'
	}
	return bizType || '其他资料'
}

function loadQuotaFromProfileCache() {
	const cachedQuota = uni.getStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo)
	if (!cachedQuota || typeof cachedQuota !== 'object') {
		return false
	}
	quotaInfo.value = {
		storage_limit_bytes: Number(cachedQuota.storage_limit_bytes || 0),
		used_bytes: Number(cachedQuota.used_bytes || 0),
		reserved_bytes: Number(cachedQuota.reserved_bytes || 0),
		remaining_bytes: Number(cachedQuota.remaining_bytes || 0),
		usage_percent: Number(cachedQuota.usage_percent || 0),
		remaining_percent: Number(cachedQuota.remaining_percent || 0)
	}
	return true
}

function applyQuotaInfo(quotaData = {}) {
	const normalizedQuota = {
		storage_limit_bytes: Number(quotaData.storage_limit_bytes || 0),
		used_bytes: Number(quotaData.used_bytes || 0),
		reserved_bytes: Number(quotaData.reserved_bytes || 0),
		remaining_bytes: Number(quotaData.remaining_bytes || 0),
		usage_percent: Number(quotaData.usage_percent || 0),
		remaining_percent: Number(quotaData.remaining_percent || 0)
	}
	quotaInfo.value = normalizedQuota
	uni.setStorageSync(APP_CONFIG.storageKeys.profileQuotaInfo, normalizedQuota)
}

async function syncUserStorageQuota() {
	const response = await httpRequest('/get_user_storage_quota', {}, { showErrorToast: false })
	if (!response || response.code !== 200 || !response.data || typeof response.data !== 'object') {
		return false
	}
	applyQuotaInfo(response.data)
	return true
}

function getOwnerTag(uid) {
	const safeUid = String(uid || '').trim()
	if (safeUid.startsWith('org_')) {
		return { text: '组织', type: 'org' }
	}
	if (safeUid.startsWith('1')) {
		return { text: '用户', type: 'user' }
	}
	if (safeUid.startsWith('2')) {
		return { text: '临时用户', type: 'tmp' }
	}
	return { text: '未知', type: 'unknown' }
}

function normalizeFileItem(item) {
	const mediaType = String(item?.media_type || 'file').trim() || 'file'
	const fileExt = String(item?.file_ext || '').trim().toUpperCase()
	const bizType = String(item?.biz_type || '').trim()
	const isMasked = !!item?.is_masked
	const ownerUid = String(item?.of_uid || '').trim()
	const ownerInfo = getOwnerInfo(ownerUid)
	const ownerTag = getOwnerTag(ownerUid)
	return {
		...item,
		media_type: mediaType,
		biz_type: bizType,
		is_masked: isMasked,
		usage_status: String(item?.usage_status || '').trim() || 'pending',
		audit_status: String(item?.audit_status || '').trim() || 'pending',
		status: String(item?.status || '').trim() || 'pending',
		statusText: getUploadStatusText(item?.usage_status, item?.audit_status, item?.status),
		statusType: getUploadStatusType(item?.usage_status, item?.audit_status, item?.status),
		fileExtText: fileExt || 'FILE',
		mediaTypeText: getMediaTypeText(mediaType),
		bizTypeText: getBizTypeText(bizType),
		sizeText: formatBytes(item?.file_size || 0),
		createdAtText: formatDate(item?.created_at),
		ownerAvatar: getOwnerAvatar(ownerInfo),
		ownerName: getOwnerDisplayName(ownerInfo, ownerUid),
		ownerTagText: ownerTag.text,
		ownerTagType: ownerTag.type
	}
}

function getUploadStatusText(usageStatus, auditStatus, status) {
	const safeUsageStatus = String(usageStatus || '').trim().toLowerCase()
	const safeAuditStatus = String(auditStatus || '').trim().toLowerCase()
	const safeStatus = String(status || '').trim().toLowerCase()
	if (safeAuditStatus === 'invalid' || safeStatus === 'invalid') return '审核未通过'
	if (safeAuditStatus === 'pending' && safeUsageStatus === 'active') return '审核中'
	if (safeAuditStatus === 'pending') return '待审核'
	if (safeUsageStatus === 'pending') return '待使用'
	return '可用'
}

function getUploadStatusType(usageStatus, auditStatus, status) {
	const safeUsageStatus = String(usageStatus || '').trim().toLowerCase()
	const safeAuditStatus = String(auditStatus || '').trim().toLowerCase()
	const safeStatus = String(status || '').trim().toLowerCase()
	if (safeAuditStatus === 'invalid' || safeStatus === 'invalid') return 'invalid'
	if (safeAuditStatus === 'pending' || safeUsageStatus === 'pending') return 'checking'
	return 'active'
}

function getGalleryImageUrl(url) {
	return getOptimizedImageUrl(url, { width: 400, quality: 70, format: 'webp' })
}

function applyOwnerInfoToFiles(ownerUid) {
	const ownerInfo = getOwnerInfo(ownerUid)
	if (!ownerInfo || (!ownerInfo.uid && !ownerInfo.org_id)) {
		return
	}
	const ownerName = getOwnerDisplayName(ownerInfo, ownerUid)
	const ownerAvatar = getOwnerAvatar(ownerInfo)
	fileList.value.forEach(item => {
		if (String(item.of_uid || '').trim() !== ownerUid) {
			return
		}
		item.ownerName = ownerName
		item.ownerAvatar = ownerAvatar
	})
}

// 已成功补齐过资料的 owner，避免刷新/滚动时重复请求同一个 uid
const warmedOwnerUids = new Set()
// 正在请求中的 owner，避免同一 uid 被重复排进补拉队列
const warmingOwnerUids = new Set()
// 每个 owner 的请求次数，超过上限就不再重试，防止对不存在的用户反复请求
const ownerWarmAttempts = new Map()
const OWNER_WARM_MAX_ATTEMPTS = 2

async function warmVisibleOwnerInfo() {
	// 只补当前已渲染出来的 owner，未滚动到的图片不触发任何用户资料请求
	const pendingOwnerUids = [...new Set(fileList.value.map(item => String(item.of_uid || '').trim()))]
		.filter(Boolean)
		.filter(ownerUid => {
			const cachedOwner = getOwnerInfo(ownerUid)
			if (cachedOwner && (cachedOwner.uid || cachedOwner.org_id)) {
				if (!warmedOwnerUids.has(ownerUid)) {
					warmedOwnerUids.add(ownerUid)
					applyOwnerInfoToFiles(ownerUid)
				}
				return false
			}
			if (warmedOwnerUids.has(ownerUid) || warmingOwnerUids.has(ownerUid)) {
				return false
			}
			return true
		})
	if (!pendingOwnerUids.length) {
		return
	}
	// 分两类：用户 uid 走批量 getUserinfos（一次请求，自动命中 storage 缓存），
	// org_id 继续 getOrgInfo（组织资料接口不同，暂不处理）
	const pendingOrgUids = []
	const pendingUserUids = []
	for (const uid of pendingOwnerUids) {
		warmingOwnerUids.add(uid)
		if (isOrgId(uid)) {
			pendingOrgUids.push(uid)
		} else {
			pendingUserUids.push(uid)
		}
	}

	// 用户 uid 批量拉：userCache 自动做 in-flight 共享、缓存、storage 写入
	if (pendingUserUids.length) {
		try {
			const infoMap = await getUserinfos(pendingUserUids)
			for (const uid of pendingUserUids) {
				const resolvedOwner = getOwnerInfo(uid)
				if (resolvedOwner && (resolvedOwner.uid || resolvedOwner.org_id)) {
					warmedOwnerUids.add(uid)
					applyOwnerInfoToFiles(uid)
				} else {
					const attempts = (ownerWarmAttempts.get(uid) || 0) + 1
					ownerWarmAttempts.set(uid, attempts)
					if (attempts >= OWNER_WARM_MAX_ATTEMPTS) {
						warmedOwnerUids.add(uid)
					}
				}
			}
		} catch (_) {
			for (const uid of pendingUserUids) {
				const attempts = (ownerWarmAttempts.get(uid) || 0) + 1
				ownerWarmAttempts.set(uid, attempts)
				if (attempts >= OWNER_WARM_MAX_ATTEMPTS) {
					warmedOwnerUids.add(uid)
				}
			}
		} finally {
			pendingUserUids.forEach(uid => warmingOwnerUids.delete(uid))
		}
	}

	// org_id 保持逐个拉（组织接口不同）
	if (pendingOrgUids.length) {
		for (const ownerUid of pendingOrgUids) {
			try {
				await getOrgInfo(ownerUid)
				const resolvedOwner = getOwnerInfo(ownerUid)
				if (resolvedOwner && (resolvedOwner.uid || resolvedOwner.org_id)) {
					warmedOwnerUids.add(ownerUid)
					applyOwnerInfoToFiles(ownerUid)
				} else {
					const attempts = (ownerWarmAttempts.get(ownerUid) || 0) + 1
					ownerWarmAttempts.set(ownerUid, attempts)
					if (attempts >= OWNER_WARM_MAX_ATTEMPTS) {
						warmedOwnerUids.add(ownerUid)
					}
				}
			} catch (error) {
				const attempts = (ownerWarmAttempts.get(ownerUid) || 0) + 1
				ownerWarmAttempts.set(ownerUid, attempts)
				if (attempts >= OWNER_WARM_MAX_ATTEMPTS) {
					warmedOwnerUids.add(ownerUid)
				}
			} finally {
				warmingOwnerUids.delete(ownerUid)
			}
		}
	}
}

// 首屏先渲染，稍后再补头像昵称，避免和首屏图片抢请求
function scheduleWarmVisibleOwnerInfo() {
	setTimeout(() => {
		warmVisibleOwnerInfo()
	}, 300)
}

async function fetchUploadFilePage(targetPage) {
	const response = await httpRequest('/get_my_upload_files', {
		page: targetPage,
		page_size: PAGE_SIZE
	}, {
		showErrorToast: false
	})
	if (!response || response.code !== 200) {
		return null
	}
	const data = response.data || {}
	return {
		list: (Array.isArray(data.list) ? data.list : []).map(normalizeFileItem),
		hasMore: !!data.has_more
	}
}

async function loadUploadFiles() {
	const pageData = await fetchUploadFilePage(1)
	if (!pageData) {
		fileList.value = []
		page.value = 1
		hasMore.value = false
		disconnectSentinelObserver()
		return false
	}
	fileList.value = pageData.list
	page.value = 1
	hasMore.value = pageData.hasMore
	// 首次载入后立即 setup observer（watch 只在 hasMore 变化时触发，
	// 但初始值 false → true 是变化，保险起见显式调一次）
	if (pageData.hasMore) setupSentinelObserver()
	// 头像、昵称等首屏渲染后再后台限流补齐
	scheduleWarmVisibleOwnerInfo()
	return true
}

async function loadMoreFiles() {
	if (loadingMore.value || !hasMore.value) {
		return
	}
	loadingMore.value = true
	try {
		const nextPage = page.value + 1
		const pageData = await fetchUploadFilePage(nextPage)
		if (!pageData) {
			return
		}
		const existingIds = new Set(fileList.value.map(item => item.upload_file_id))
		fileList.value = fileList.value.concat(pageData.list.filter(item => !existingIds.has(item.upload_file_id)))
		page.value = nextPage
		hasMore.value = pageData.hasMore
		scheduleWarmVisibleOwnerInfo()
	} finally {
		loadingMore.value = false
	}
}

async function reloadFiles(options = {}) {
	const { showSuccessToast = true } = options
	loading.value = true
	loadQuotaFromProfileCache()
	const [quotaOk, filesOk] = await Promise.all([syncUserStorageQuota(), loadUploadFiles()])
	loading.value = false
	if (!filesOk) {
		uni.showToast({ title: '刷新失败', icon: 'none' })
		return
	}
	if (!quotaOk) {
		loadQuotaFromProfileCache()
	}
	if (showSuccessToast) {
		uni.showToast({ title: '刷新成功', icon: 'success' })
	}
}

function openUpgradePopup() {
	upgradePopupVisible.value = true
}

function openInvitePopup() {
	invitePopupVisible.value = true
}

async function syncStorageWithOss() {
	if (syncingStorage.value) {
		return
	}
	syncingStorage.value = true
	try {
		const response = await httpRequest('/sync_storage_with_oss', {}, { showErrorToast: false })
		if (!response || response.code !== 200) {
			uni.showToast({ title: response?.message || '校验存储空间失败', icon: 'none' })
			return
		}
		const data = response.data || {}
		const dbOrphanDeleted = Number(data.db_orphan_deleted || 0)
		const ossOrphanDeleted = Number(data.oss_orphan_deleted || 0)
		const reauditCount = Number(data.reaudit_submitted || 0)
		const releasedBytes = Number(data.released_bytes || 0)
		let toastMessage = '校验完成'
		if (dbOrphanDeleted > 0 && ossOrphanDeleted > 0) {
			toastMessage = `已清理 ${dbOrphanDeleted} 个无效记录，${ossOrphanDeleted} 个 OSS 孤儿文件`
		} else if (dbOrphanDeleted > 0) {
			toastMessage = `已清理 ${dbOrphanDeleted} 个无效记录`
		} else if (ossOrphanDeleted > 0) {
			toastMessage = `已清理 ${ossOrphanDeleted} 个 OSS 孤儿文件`
		} else if (reauditCount > 0) {
			toastMessage = `已提交 ${reauditCount} 个文件重审`
		}
		if (data.quota_info && typeof data.quota_info === 'object') {
			applyQuotaInfo(data.quota_info)
		}
		await loadUploadFiles()
		uni.showToast({ title: toastMessage, icon: 'success' })
	} catch (error) {
		uni.showToast({ title: '校验存储空间失败', icon: 'none' })
	} finally {
		syncingStorage.value = false
	}
}

async function handleUpgradeSuccess(event = {}) {
	if (event.quotaInfo && typeof event.quotaInfo === 'object') {
		applyQuotaInfo(event.quotaInfo)
	}
	await reloadFiles({ showSuccessToast: false })
}

async function previewImage(item) {
	if (!item?.url) {
		return
	}
	await previewCachedImageUrls({ current: item.url, urls: imageUrlList.value })
}

onLoad(async () => {
	loadQuotaFromProfileCache()
	await reloadFiles({ showSuccessToast: false })
})

// IntersectionObserver 监听底部哨兵元素：进入视口即自动触发 loadMoreFiles
// 比页面级 onReachBottom 更可靠（子包页面 / CSS 布局干扰下 onReachBottom 可能不触发）
let sentinelObserver = null

function setupSentinelObserver() {
	disconnectSentinelObserver()
	// #ifdef MP-WEIXIN || MP-ALIPAY || MP-TOUTIAO
	if (typeof uni.createIntersectionObserver !== 'function') return
	// 等 DOM 渲染完（哨兵元素 v-if="hasMore"）
	setTimeout(() => {
		try {
			const observer = uni.createIntersectionObserver(null, { thresholds: [0, 0.1] })
			observer.relativeToViewport({ bottom: 200 }).observe('#gallery-sentinel', (res) => {
				if (res.intersectionRatio > 0 && hasMore.value && !loadingMore.value) {
					loadMoreFiles()
				}
			})
			sentinelObserver = observer
		} catch (err) {
			console.warn('[storageGallery] 创建哨兵 observer 失败', err?.message || err)
		}
	}, 150)
	// #endif
	// #ifdef H5
	// H5 端直接用原生 IntersectionObserver
	setTimeout(() => {
		try {
			const el = document.getElementById('gallery-sentinel')
			if (!el) return
			const observer = new IntersectionObserver((entries) => {
				for (const entry of entries) {
					if (entry.isIntersecting && hasMore.value && !loadingMore.value) {
						loadMoreFiles()
					}
				}
			}, { rootMargin: '0px 0px 200px 0px' })
			observer.observe(el)
			sentinelObserver = observer
		} catch (err) {
			console.warn('[storageGallery] H5 哨兵 observer 失败', err?.message || err)
		}
	}, 150)
	// #endif
}

function disconnectSentinelObserver() {
	if (!sentinelObserver) return
	try {
		if (typeof sentinelObserver.disconnect === 'function') {
			sentinelObserver.disconnect()
		} else if (typeof sentinelObserver.unobserve === 'function') {
			// 原生 IntersectionObserver 用 unobserve 所有元素
			const el = document?.getElementById?.('gallery-sentinel')
			if (el) sentinelObserver.unobserve(el)
		}
	} catch (_) { /* ignore */ }
	sentinelObserver = null
}

// hasMore 变化 → 哨兵元素 v-if 会增删，observer 需要跟着重建
watch(hasMore, (newVal) => {
	if (newVal && fileList.value.length) {
		setupSentinelObserver()
	} else {
		disconnectSentinelObserver()
	}
})

onUnmounted(() => {
	disconnectSentinelObserver()
})

onPullDownRefresh(async () => {
	await reloadFiles()
	uni.stopPullDownRefresh()
})

onReachBottom(() => {
	console.log('[storageGallery] onReachBottom 触发')
	loadMoreFiles()
})

onShareAppMessage(() => {
	const popup = invitePopupRef.value
	if (popup && popup.shareInfo) {
		return popup.shareInfo
	}
	return {
		title: '青史 - 记录你的精彩人生',
		path: '/pages/profile/login/login'
	}
})
</script>

<style scoped>
.quota-panel,
.state-panel {
	padding: 34rpx;
	margin-bottom: 22rpx;
}

.quota-panel {
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.96) 0%, rgba(247, 238, 226, 0.97) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.08);
}

.quota-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 20rpx;
	margin-bottom: 18rpx;
}

.quota-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.quota-kicker {
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: var(--vus-primary);
}

.quota-badge {
	padding: 14rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.quota-badge-text {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-accent);
}

.quota-progress-track {
	height: 16rpx;
	margin-bottom: 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	overflow: hidden;
}

.quota-progress-fill {
	height: 100%;
	border-radius: 999rpx;
	background: linear-gradient(90deg, var(--qs-accent) 0%, var(--vus-accent) 45%, var(--vus-accent) 100%);
}

.quota-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 16rpx;
	margin: 18rpx 0 12rpx;
}

.quota-card {
	padding: 22rpx;
	border-radius: 22rpx;
	background: rgba(255, 255, 255, 0.52);
	border: 2rpx solid rgba(138, 75, 42, 0.06);
}

.quota-label {
	display: block;
	font-size: 23rpx;
	color: #8a765f;
	margin-bottom: 10rpx;
}

.quota-value {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--qs-brand-deep);
}

.progress-text,
.state-text {
	font-size: 25rpx;
	line-height: 1.7;
	color: var(--qs-subtle);
}

.quota-action-button {
	margin-top: 12rpx;
}

.quota-action-row {
	display: flex;
	gap: 18rpx;
	margin-top: 12rpx;
}

.quota-action-row .quota-action-button {
	flex: 1;
	margin-top: 0;
}

.secondary-action-button {
	background: rgba(255, 255, 255, 0.72);
	color: var(--vus-accent);
	border: 2rpx solid rgba(138, 75, 42, 0.14);
}

.gallery-grid {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 18rpx;
}

.gallery-sentinel {
	height: 1rpx;
	width: 100%;
	pointer-events: none;
}

.gallery-more {
	margin-top: 22rpx;
	padding: 22rpx;
	text-align: center;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.gallery-more-text {
	font-size: 23rpx;
	color: var(--qs-subtle);
}

.gallery-item {
	overflow: hidden;
	padding: 0;
	position: relative;
}

.gallery-status-tag {
	position: absolute;
	top: 16rpx;
	right: 16rpx;
	z-index: 2;
	padding: 6rpx 16rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
	font-weight: 600;
	color: #fff;
	background: rgba(95, 46, 24, 0.72);
}

.gallery-status-tag-active {
	background: rgba(80, 128, 88, 0.84);
}

.gallery-status-tag-checking {
	background: rgba(201, 135, 40, 0.88);
}

.gallery-status-tag-invalid {
	background: rgba(164, 76, 72, 0.88);
}

.gallery-cover {
	width: 100%;
	height: 280rpx;
	display: block;
	background: var(--vus-bg-deep);
}

/* #ifdef H5 */
/* H5 桌面宽屏：限制内容宽度并改为自适应多列 + 固定封面比例，避免图片被撑得过宽 */
@media screen and (min-width: 768px) {
	.qs-page {
		max-width: 1000px;
		margin: 0 auto;
	}

	.gallery-grid {
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: 16px;
	}

	.gallery-cover {
		height: auto;
		aspect-ratio: 4 / 3;
	}
}
/* #endif */

.locked-cover,
.invalid-cover,
.file-cover {
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, #efe0cb 0%, #d7b490 100%);
}

.invalid-cover {
	background: linear-gradient(135deg, #ead2cf 0%, #c9958f 100%);
}

.locked-text,
.file-ext {
	font-size: 28rpx;
	font-weight: 700;
	color: #6f3116;
}

.gallery-info {
	padding: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.item-meta {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8a765f;
}

.owner-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin-top: 4rpx;
	padding-top: 12rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.08);
}

.owner-avatar {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.owner-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	min-width: 0;
}

.owner-name-row {
	display: flex;
	align-items: center;
	gap: 8rpx;
	min-width: 0;
}

.owner-name {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--qs-brand-deep);
	line-height: 1.4;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
	flex: 1;
	min-width: 0;
}

.owner-tag {
	flex-shrink: 0;
	font-size: 18rpx;
	line-height: 1;
	padding: 4rpx 10rpx;
	border-radius: 999rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.owner-tag-user {
	color: var(--vus-accent);
	background: rgba(138, 75, 42, 0.06);
}

.owner-tag-tmp {
	color: var(--vus-primary);
	background: rgba(160, 127, 87, 0.08);
}

.owner-tag-org {
	color: #4f7a52;
	background: rgba(79, 122, 82, 0.08);
}

.owner-tag-unknown {
	color: #8a765f;
	background: rgba(138, 118, 95, 0.06);
}

.invite-guide-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	margin-top: 18rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.invite-guide-icon {
	flex-shrink: 0;
	font-size: 28rpx;
	color: var(--vus-primary);
	line-height: 1.6;
}

.invite-guide-text {
	flex: 1;
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--vus-primary);
}

.invite-guide-arrow {
	flex-shrink: 0;
	font-size: 28rpx;
	color: var(--vus-primary);
}

.quota-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.quota-card { border-radius: 14px; padding: 14px; }
}
</style>

