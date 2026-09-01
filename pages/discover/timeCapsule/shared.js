import { httpRequest } from '@/utils/request'
import { deleteUploadedOssFile, uploadFilesWithOss } from '@/utils/upload'
import { getCachedUser, getUserinfo } from '@/utils/userCache'

export const defaultAvatar = '/static/navigationbar/profile.png'
export const defaultCapsuleCover = '/static/base/capsule.png'
export const maxImageCount = 9


// 入参：dateValue；此方法作用：统一格式化日期展示，兼容字符串与后端时间对象序列化结果。
export function formatDateText(dateValue) {
	if (!dateValue) {
		return '--'
	}
	const rawText = String(dateValue || '').trim()
	if (/^\d{4}-\d{2}-\d{2}(?:\s+\d{2}:\d{2}(?::\d{2})?)?$/.test(rawText)) {
		return rawText.split(' ')[0]
	}

	const date = new Date(dateValue)
	if (Number.isNaN(date.getTime())) {
		return String(dateValue || '--').split('T')[0].split(' ')[0] || '--'
	}

	const year = date.getFullYear()
	const month = String(date.getMonth() + 1).padStart(2, '0')
	const day = String(date.getDate()).padStart(2, '0')
	return `${year}-${month}-${day}`
}


// 入参：dateValue；此方法作用：统一格式化日期时间文案，供列表和详情页复用。
export function formatDateTime(dateValue) {
	if (!dateValue) {
		return '--'
	}
	const rawText = String(dateValue || '').trim()
	if (/^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?$/.test(rawText)) {
		return rawText.slice(0, 16)
	}

	const date = new Date(dateValue)
	if (Number.isNaN(date.getTime())) {
		return String(dateValue || '--').replace('T', ' ')
	}

	const year = date.getFullYear()
	const month = String(date.getMonth() + 1).padStart(2, '0')
	const day = String(date.getDate()).padStart(2, '0')
	const hour = String(date.getHours()).padStart(2, '0')
	const minute = String(date.getMinutes()).padStart(2, '0')
	return `${year}-${month}-${day} ${hour}:${minute}`
}


// 入参：无；此方法作用：返回今天日期字符串，供表单默认值和日期校验使用。
export function getTodayDate() {
	return formatDateText(new Date())
}


// 入参：days；此方法作用：返回今天之后指定天数的日期字符串，供默认解锁日期使用。
export function getDateAfterDays(days = 0) {
	const date = new Date()
	date.setDate(date.getDate() + Number(days || 0))
	return formatDateText(date)
}


// 入参：无；此方法作用：返回明天日期字符串，供新建胶囊默认解锁日期使用。
export function getTomorrowDate() {
	return getDateAfterDays(1)
}


// 入参：unlockDate；此方法作用：计算距离胶囊解锁还剩多少天，按所选日期当天 00:00 作为解锁时点。
export function getUnlockCountdown(unlockDate = '') {
	const normalizedDate = String(unlockDate || '').trim()
	if (!normalizedDate) {
		return 0
	}

	const unlockDateTime = new Date(`${normalizedDate}T00:00:00`)
	if (Number.isNaN(unlockDateTime.getTime())) {
		return 0
	}

	const diff = unlockDateTime.getTime() - Date.now()
	return diff <= 0 ? 0 : Math.ceil(diff / (24 * 60 * 60 * 1000))
}


// 入参：unlockDate；此方法作用：输出当前胶囊的解锁状态文字，让页面层无需重复判断。
export function formatUnlockText(unlockDate = '') {
	const countdown = getUnlockCountdown(unlockDate)
	if (countdown <= 0) {
		return '已解锁'
	}
	if (countdown === 1) {
		return '明天解锁'
	}
	return `${countdown} 天后解锁`
}


// 入参：capsuleItem；此方法作用：统一判断胶囊是否已经解锁，兼容列表与详情返回结构。
export function isUnlockable(capsuleItem = {}) {
	if (capsuleItem?.is_unlocked !== undefined) {
		return !!capsuleItem.is_unlocked
	}
	return getUnlockCountdown(capsuleItem?.unlock_date || '') <= 0
}


// 入参：uid；此方法作用：从统一用户缓存中读取展示名和头像，供时光胶囊各页面展示发送人和接收人。
export function getUserDisplay(uid) {
	const userinfo = getCachedUser(uid)
	return {
		uid: String(uid || ''),
		name: userinfo?.nickname || userinfo?.username || '未命名成员',
		avatar: userinfo?.avatar_display_url || userinfo?.avatar || userinfo?.avatar_url || defaultAvatar
	}
}


// 入参：uidList；此方法作用：批量预热用户缓存，保证发送人和接收人名称头像可及时展示。
export async function preloadCapsuleUsers(uidList = []) {
	const normalizedUidList = Array.from(new Set((uidList || []).map(uid => String(uid || '').trim()).filter(Boolean)))
	await Promise.all(normalizedUidList.map(uid => getUserinfo(uid).catch(() => ({}))))
}


// 入参：item；此方法作用：统一清洗后端返回的胶囊数据结构，保证页面层字段读取稳定。
export function normalizeTimeCapsuleItem(item = {}) {
	const mediaList = Array.isArray(item?.media_list) ? item.media_list.filter(mediaItem => mediaItem?.url) : []
	const receiverUidList = Array.isArray(item?.receiver_uid_list) ? item.receiver_uid_list.filter(Boolean).map(uid => String(uid)) : []
	const hasVideo = mediaList.some(mediaItem => String(mediaItem?.media_type || '').trim() === 'video')
	return {
		capsule_id: String(item?.capsule_id || ''),
		sender_uid: String(item?.sender_uid || ''),
		title: String(item?.title || '').trim() || '未命名胶囊',
		text_content: String(item?.text_content || '').trim(),
		content_type: String(item?.content_type || 'image_text').trim() || 'image_text',
		media_list: mediaList,
		cover_url: String(item?.cover_url || '').trim(),
		receiver_uid_list: receiverUidList,
		receiver_count: Number(item?.receiver_count || receiverUidList.length || 0),
		unlock_date: String(item?.unlock_date || '').trim(),
		unlock_at: item?.unlock_at || '',
		is_unlocked: item?.is_unlocked !== undefined ? !!item.is_unlocked : getUnlockCountdown(item?.unlock_date || '') <= 0,
		can_view_content: item?.can_view_content !== undefined ? !!item.can_view_content : false,
		status: String(item?.status || 'active').trim() || 'active',
		read_status: String(item?.read_status || '').trim(),
		is_read: !!item?.is_read,
		read_at: item?.read_at || '',
		create_time: item?.create_time || item?.created_at || '',
		source: String(item?.source || '').trim(),
		media_count: Number(item?.media_count || mediaList.length || 0),
		has_video: hasVideo,
		preview_text: String(item?.text_content || '').trim().slice(0, 56)
	}
}


// 入参：capsuleItem；此方法作用：根据胶囊媒体内容返回更贴切的展示类型文字，供首页、列表和详情页统一显示。
export function getCapsuleTypeText(capsuleItem = {}) {
	const contentType = String(capsuleItem?.content_type || '').trim().toLowerCase()
	if (contentType === 'video_capsule') {
		return '影像胶囊'
	}
	if (contentType === 'image_only') {
		return '图片胶囊'
	}
	if (contentType === 'text_only') {
		return '文字胶囊'
	}
	if (Array.isArray(capsuleItem?.media_list) && capsuleItem.media_list.some(item => String(item?.media_type || '').trim() === 'video')) {
		return '影像胶囊'
	}
	return '图文胶囊'
}


// 入参：无；此方法作用：查询当前登录用户发送的时光胶囊，并预热接收人缓存。
export async function fetchMyCapsules() {
	const response = await httpRequest('/time_capsule/my_list', {})
	const rawList = Array.isArray(response?.data?.list) ? response.data.list : []
	const capsuleList = rawList.map(normalizeTimeCapsuleItem)
	const preloadUidList = []
	capsuleList.forEach(item => {
		;(item.receiver_uid_list || []).forEach(uid => preloadUidList.push(uid))
	})
	await preloadCapsuleUsers(preloadUidList)
	return capsuleList
}


// 入参：无；此方法作用：查询当前登录用户收到的时光胶囊，并预热发送人缓存。
export async function fetchReceivedCapsules() {
	const response = await httpRequest('/time_capsule/received_list', {})
	const rawList = Array.isArray(response?.data?.list) ? response.data.list : []
	const capsuleList = rawList.map(normalizeTimeCapsuleItem)
	await preloadCapsuleUsers(capsuleList.map(item => item.sender_uid))
	return capsuleList
}


// 入参：capsuleId、source；此方法作用：查询单枚时光胶囊详情，并预热详情展示需要的用户缓存。
export async function getTimeCapsuleDetail(capsuleId = '', source = 'send') {
	if (!capsuleId) {
		return null
	}

	const response = await httpRequest('/time_capsule/detail', {
		capsule_id: capsuleId,
		source
	})
	if (response?.code !== 200 || !response?.data) {
		return null
	}

	const capsuleItem = normalizeTimeCapsuleItem(response.data)
	await preloadCapsuleUsers([capsuleItem.sender_uid, ...(capsuleItem.receiver_uid_list || [])])
	return capsuleItem
}


// 入参：payload；此方法作用：提交创建时光胶囊请求，页面层无需直接拼接口路径。
export async function submitTimeCapsule(payload) {
	return await httpRequest('/time_capsule/create', payload)
}


// 入参：capsuleId；此方法作用：将收到的胶囊标记为已读，供详情页首次阅读时调用。
export async function markTimeCapsuleRead(capsuleId = '') {
	return await httpRequest('/time_capsule/mark_read', { capsule_id: capsuleId })
}


// 入参：capsuleId；此方法作用：删除当前登录用户发送的时光胶囊，并同步清理后端关联数据。
export async function deleteTimeCapsule(capsuleId = '') {
	return await httpRequest('/time_capsule/delete', { capsule_id: capsuleId })
}


// 入参：uploadResult；此方法作用：把 OSS 上传返回值转成时光胶囊创建接口需要的 media_list 结构。
export function buildCapsuleMediaListFromUploadResult(uploadResult) {
	return Array.isArray(uploadResult?.data)
		? uploadResult.data
			.filter(item => item?.code === 200 && item?.url && item?.upload_file_id)
			.map(item => ({
				upload_file_id: item.upload_file_id,
				url: item.url,
				media_type: String(item?.file_info?.content_type || '').trim().toLowerCase().startsWith('video/') ? 'video' : 'image',
				content_type: String(item?.file_info?.content_type || '').trim().toLowerCase(),
				file_size: Number(item?.file_info?.size || 0)
			}))
		: []
}


// 入参：files、tempFilePaths、ofUid、onProgress；此方法作用：把时光胶囊本地媒体批量上传到 OSS，并生成统一上传结果。
export async function uploadTimeCapsuleFiles({ files = [], tempFilePaths = [], ofUid = '', onProgress } = {}) {
	return await uploadFilesWithOss({
		files,
		tempFilePaths,
		biz_type: 'time_capsule',
		of_uid: ofUid,
		target_field: '__time_capsule_assets__',
		target_field_mode: 'list',
		onProgress
	})
}


// 入参：uploadResult；此方法作用：在创建胶囊失败或取消时清理已经上传成功的 OSS 图片，避免残留无用资源。
export async function cleanupUploadedCapsuleImages(uploadResult) {
	const uploadedItemList = Array.isArray(uploadResult?.data)
		? uploadResult.data.filter(item => item?.code === 200 && (item?.upload_file_id || item?.url))
		: []
	if (!uploadedItemList.length) {
		return
	}

	await Promise.all(
		uploadedItemList.map(item => deleteUploadedOssFile({
			upload_file_id: item.upload_file_id || '',
			file_url: item.url || ''
		}))
	)
}
