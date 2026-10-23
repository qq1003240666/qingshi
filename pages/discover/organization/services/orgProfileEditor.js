/**
 * 组织信息编辑服务：负责组织头像上传到 OSS + 调用编辑接口保存组织资料
 * 上传统一走 utils/upload.js，日志走 utils/logger.js
 */
import { logInfo } from '@/utils/logger'
import { uploadFilesWithOss, deleteUploadedOssFile } from '@/utils/upload'
import { requestCreateOrg, requestEditOrgInfo } from '@/utils/organization/organizationApi'

/**
 * 上传组织头像到 OSS
 * @param {Object} options
 * @param {string} options.localPath - 本地临时文件路径
 * @param {string} options.ofUid - 归属用户 uid
 * @param {(progress:number)=>void} [options.onProgress] - 上传进度回调
 * @returns {Promise<{url:string, upload_file_id:string}|null>}
 */
export async function uploadOrgAvatar({ localPath, ofUid, onProgress } = {}) {
	const safePath = String(localPath || '').trim()
	if (!safePath) return null
	const uploadResult = await uploadFilesWithOss({
		files: [{ path: safePath, name: 'org_avatar.png' }],
		biz_type: 'avatar',
		of_uid: ofUid,
		target_field: 'avatar',
		target_field_mode: 'single',
		onProgress
	})
	const successItem = Array.isArray(uploadResult?.data)
		? uploadResult.data.find(item => item?.code === 200 && item?.url)
		: null
	if (!successItem) return null
	return { url: successItem.url, upload_file_id: successItem.upload_file_id || '' }
}

/**
 * 提交创建组织（含头像上传）
 * @param {Object} options
 * @param {Object} options.form - 表单数据
 * @param {string} [options.avatarLocalPath] - 头像本地路径（未上传时传入）
 * @param {string} options.ofUid - 归属用户 uid
 * @param {(progress:number)=>void} [options.onAvatarProgress]
 * @param {boolean} [options.cleanupOnFailure] - 失败时是否清理已上传头像
 */
export async function submitCreateOrg({ form, avatarLocalPath, ofUid, onAvatarProgress, cleanupOnFailure = true } = {}) {
	let avatarUrl = String(form?.avatar || '').trim()
	let uploadedFileId = ''
	if (avatarLocalPath && !avatarUrl) {
		const uploadResult = await uploadOrgAvatar({ localPath: avatarLocalPath, ofUid, onProgress: onAvatarProgress })
		if (!uploadResult) {
			return { code: 500, message: '组织头像上传失败', data: null }
		}
		avatarUrl = uploadResult.url
		uploadedFileId = uploadResult.upload_file_id
	}
	const payload = {
		org_name: String(form?.org_name || '').trim(),
		avatar: avatarUrl,
		introduction: String(form?.introduction || '').trim(),
		label: Array.isArray(form?.label) ? form.label : [],
		establishday: String(form?.establishday || '').trim(),
		tag_options: Array.isArray(form?.tag_options) ? form.tag_options : [],
		initial_user_mode: String(form?.initial_user_mode || 'self'),
		initial_user_uid: String(form?.initial_user_uid || ''),
		tmp_user_data: form?.tmp_user_data || {}
	}
	const response = await requestCreateOrg(payload)
	if (response?.code !== 200 && cleanupOnFailure && uploadedFileId) {
		await deleteUploadedOssFile({ upload_file_id: uploadedFileId, file_url: avatarUrl })
		logInfo('OrgProfileEditor', 'createOrg failed, cleaned up avatar', { upload_file_id: uploadedFileId })
	}
	return response
}

/**
 * 提交编辑组织信息（含头像更换上传）
 * @param {Object} options
 * @param {string} options.orgId - 组织 ID
 * @param {Object} options.form - 表单数据
 * @param {string} [options.avatarLocalPath] - 新头像本地路径（如需更换）
 * @param {string} [options.oldAvatarUrl] - 旧头像 URL（用于清理）
 * @param {string} options.ofUid - 归属用户 uid
 * @param {(progress:number)=>void} [options.onAvatarProgress]
 */
export async function submitEditOrgInfo({ orgId, form, avatarLocalPath, oldAvatarUrl, ofUid, onAvatarProgress } = {}) {
	let avatarUrl = String(form?.avatar || '').trim()
	let newUploadedFileId = ''
	if (avatarLocalPath) {
		const uploadResult = await uploadOrgAvatar({ localPath: avatarLocalPath, ofUid, onProgress: onAvatarProgress })
		if (!uploadResult) {
			return { code: 500, message: '组织头像上传失败', data: null }
		}
		avatarUrl = uploadResult.url
		newUploadedFileId = uploadResult.upload_file_id
	}
	const payload = {
		org_id: orgId,
		org_name: String(form?.org_name || '').trim(),
		avatar: avatarUrl,
		introduction: String(form?.introduction || '').trim(),
		label: Array.isArray(form?.label) ? form.label : [],
		establishday: String(form?.establishday || '').trim(),
		tag_options: Array.isArray(form?.tag_options) ? form.tag_options : []
	}
	const response = await requestEditOrgInfo(payload)
	// 头像更换成功后清理旧头像
	if (response?.code === 200 && newUploadedFileId && oldAvatarUrl && oldAvatarUrl !== avatarUrl) {
		await deleteUploadedOssFile({ file_url: oldAvatarUrl })
		logInfo('OrgProfileEditor', 'editOrgInfo replaced avatar, cleaned old', { old_url: oldAvatarUrl })
	}
	return response
}
