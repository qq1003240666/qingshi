/**
 * 组织信息编辑服务：负责组织头像上传到 OSS + 调用编辑接口保存组织资料
 * 上传统一走 utils/upload.js，日志走 utils/logger.js
 */
import { logInfo } from '@/utils/logger'
import { uploadFilesWithOss, deleteUploadedOssFile } from '@/utils/upload'
import { requestCreateOrg, requestEditOrgInfo } from './organizationApi'

/**
 * 上传组织头像到 OSS（组织自己的目录，不占用创建者的用户目录）
 * OSS 路径：{上传者uid}/{org_id}/avatar/{timestamp}_{random}.{ext}
 * 后端 confirm_upload 会把 URL 写入 org_profile.{org_id} 的 avatar 字段
 * @param {Object} options
 * @param {string} options.localPath - 本地临时文件路径
 * @param {string} options.orgId - 组织 ID（必填，作为上传归属和 OSS 路径中段）
 * @param {(progress:number)=>void} [options.onProgress] - 上传进度回调
 * @returns {Promise<{url:string, upload_file_id:string}|null>}
 */
export async function uploadOrgAvatar({ localPath, orgId, onProgress } = {}) {
	const safePath = String(localPath || '').trim()
	const safeOrgId = String(orgId || '').trim()
	if (!safePath || !safeOrgId) return null
	const uploadResult = await uploadFilesWithOss({
		files: [{ path: safePath, name: 'org_avatar.png' }],
		biz_type: 'avatar',
		of_uid: safeOrgId,
		target_type: 'org_profile',
		onProgress
	})
	const successItem = Array.isArray(uploadResult?.data)
		? uploadResult.data.find(item => item?.code === 200 && item?.url)
		: null
	if (!successItem) return null
	return { url: successItem.url, upload_file_id: successItem.upload_file_id || '' }
}

/**
 * 提交创建组织（先创建空壳拿 org_id，再上传组织专属头像，最后编辑补齐头像）
 * —— 因为创建前没有 org_id，组织头像必须等 org_id 出来后才能正确上传
 * @param {Object} options
 * @param {Object} options.form - 表单数据
 * @param {string} [options.avatarLocalPath] - 头像本地路径（未上传时传入）
 * @param {string} options.ofUid - 创建者 uid
 * @param {(progress:number)=>void} [options.onAvatarProgress]
 * @param {boolean} [options.cleanupOnFailure] - 失败时是否清理已上传头像
 */
export async function submitCreateOrg({ form, avatarLocalPath, ofUid, onAvatarProgress, cleanupOnFailure = true } = {}) {
	const payload = {
		org_name: String(form?.org_name || '').trim(),
		introduction: String(form?.introduction || '').trim(),
		label: Array.isArray(form?.label) ? form.label : [],
		establishday: String(form?.establishday || '').trim(),
		tag_options: Array.isArray(form?.tag_options) ? form.tag_options : [],
		initial_user_mode: String(form?.initial_user_mode || 'self'),
		initial_user_uid: String(form?.initial_user_uid || ''),
		tmp_user_data: form?.tmp_user_data || {}
	}
	const createResponse = await requestCreateOrg(payload)
	if (createResponse?.code !== 200) {
		return createResponse
	}
	const orgId = String(createResponse?.data?.org_id || '').trim()
	if (!orgId) {
		logInfo('OrgProfileEditor', 'createOrg missing org_id in response', { data: createResponse?.data })
		return createResponse
	}
	// 有新头像 → 上传到组织专属目录 + 编辑补齐
	if (avatarLocalPath) {
		const uploadResult = await uploadOrgAvatar({
			localPath: avatarLocalPath,
			orgId,
			onProgress: onAvatarProgress
		})
		if (!uploadResult) {
			logInfo('OrgProfileEditor', 'createOrg avatar upload failed after create', { org_id: orgId })
			return createResponse
		}
		const editResponse = await submitEditOrgInfo({
			orgId,
			form: { avatar: uploadResult.url },
			oldAvatarUrl: '',
			ofUid
		})
		if (editResponse?.code !== 200 && cleanupOnFailure) {
			await deleteUploadedOssFile({ upload_file_id: uploadResult.upload_file_id, file_url: uploadResult.url })
			logInfo('OrgProfileEditor', 'createOrg edit avatar failed, cleaned up', { org_id: orgId })
		}
		// 创建接口返回创建后的完整数据（可能已经更新了头像），这里不再二次返回 edit 结果
		// 让调用方拿到原始 createResponse 的 data（含 org_id 等）
	}
	return createResponse
}

/**
 * 提交编辑组织信息（含头像更换上传）
 * @param {Object} options
 * @param {string} options.orgId - 组织 ID（必填，头像上传走 org_profile 归属）
 * @param {Object} options.form - 表单数据
 * @param {string} [options.avatarLocalPath] - 新头像本地路径（如需更换）
 * @param {string} [options.oldAvatarUrl] - 旧头像 URL（用于清理）
 * @param {string} options.ofUid - 当前操作者 uid（用于权限校验，不再作为头像归属）
 * @param {(progress:number)=>void} [options.onAvatarProgress]
 */
export async function submitEditOrgInfo({ orgId, form, avatarLocalPath, oldAvatarUrl, ofUid, onAvatarProgress } = {}) {
	let avatarUrl = String(form?.avatar || '').trim()
	let newUploadedFileId = ''
	if (avatarLocalPath) {
		const uploadResult = await uploadOrgAvatar({ localPath: avatarLocalPath, orgId, onProgress: onAvatarProgress })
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
		tag_options: Array.isArray(form?.tag_options) ? form.tag_options : [],
		manage_uids: Array.isArray(form?.manage_uids) ? form.manage_uids : [],
		career_visibility: String(form?.career_visibility || 'public'),
		searchable: form?.searchable !== false,
	}
	const response = await requestEditOrgInfo(payload)
	// 头像更换成功后清理旧头像
	if (response?.code === 200 && newUploadedFileId && oldAvatarUrl && oldAvatarUrl !== avatarUrl) {
		await deleteUploadedOssFile({ file_url: oldAvatarUrl })
		logInfo('OrgProfileEditor', 'editOrgInfo replaced avatar, cleaned old', { old_url: oldAvatarUrl })
	}
	return response
}
