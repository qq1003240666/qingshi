import { requestEditOrganizationInfo } from '../adapters/organizationApi'
import { uploadFilesWithOss } from '@/utils/upload'

function normalizeText(value) {
	return String(value || '').trim()
}

export function normalizeOrganizationTagOptions(tagOptions = []) {
	const nextList = []
	for (const item of Array.isArray(tagOptions) ? tagOptions : []) {
		const safeText = normalizeText(item)
		if (safeText && !nextList.includes(safeText)) {
			nextList.push(safeText)
		}
	}
	return nextList
}

export function buildOrganizationInfoEditPayload(orgId, draft = {}) {
	const safeOrgId = normalizeText(orgId)
	const payload = { org_id: safeOrgId }
	if (Object.prototype.hasOwnProperty.call(draft, 'org_name')) {
		payload.org_name = normalizeText(draft.org_name)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'introduction')) {
		payload.introduction = normalizeText(draft.introduction)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'label')) {
		payload.label = normalizeOrganizationTagOptions(draft.label)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'establishday')) {
		payload.establishday = normalizeText(draft.establishday)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'tag_options')) {
		payload.tag_options = normalizeOrganizationTagOptions(draft.tag_options)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'is_dissolved')) {
		payload.is_dissolved = !!draft.is_dissolved
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'dissolved_at')) {
		payload.dissolved_at = normalizeText(draft.dissolved_at)
	}
	if (Object.prototype.hasOwnProperty.call(draft, 'avatar')) {
		payload.avatar = normalizeText(draft.avatar)
	}
	return payload
}

function buildOrganizationAvatarObjectKey(currentUid, orgId, fileName = '') {
	const safeCurrentUid = normalizeText(currentUid)
	const safeOrgId = normalizeText(orgId)
	const rawFileName = normalizeText(fileName) || 'avatar.png'
	const extension = rawFileName.includes('.') ? rawFileName.split('.').pop() : 'png'
	const now = new Date()
	const fileTimeText = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}${String(now.getSeconds()).padStart(2, '0')}`
	return `${safeCurrentUid}/${safeOrgId}/avatar/${fileTimeText}.${extension}`
}

export async function uploadOrganizationAvatarAndSave({ orgId = '', currentUid = '', avatarLocalPath = '', avatarFileName = '' } = {}) {
	const safeOrgId = normalizeText(orgId)
	const safeCurrentUid = normalizeText(currentUid)
	const safeAvatarLocalPath = normalizeText(avatarLocalPath)
	if (!safeOrgId || !safeCurrentUid || !safeAvatarLocalPath) {
		return { success: true, message: '无需上传头像', avatarUrl: '' }
	}
	const rawFileName = normalizeText(avatarFileName) || 'avatar.png'
	const customObjectKey = buildOrganizationAvatarObjectKey(safeCurrentUid, safeOrgId, rawFileName)
	const uploadResult = await uploadFilesWithOss({
		files: [{ path: safeAvatarLocalPath, name: rawFileName }],
		biz_type: 'avatar',
		of_uid: safeOrgId,
		target_type: 'org_profile',
		custom_object_key: customObjectKey,
		maxFileSizeBytes: 5 * 1024 * 1024,
		maxFileSizeMessage: '头像不能超过5M',
	})
	if (!uploadResult.success || !Array.isArray(uploadResult.data) || !uploadResult.data.length) {
		return { success: false, message: uploadResult.message || '头像上传失败', avatarUrl: '' }
	}
	const avatarUrl = normalizeText(uploadResult.data[0]?.url)
	if (!avatarUrl) {
		return { success: false, message: '头像上传后未返回地址', avatarUrl: '' }
	}
	const editResponse = await requestEditOrganizationInfo(buildOrganizationInfoEditPayload(safeOrgId, { avatar: avatarUrl }))
	if (editResponse?.code !== 200) {
		return { success: false, message: editResponse?.message || '保存组织头像失败', avatarUrl: '' }
	}
	return { success: true, message: '组织头像上传成功', avatarUrl, orgProfile: editResponse.data?.org_profile || {} }
}

export async function saveOrganizationInfo({ orgId = '', draft = {}, currentUid = '' } = {}) {
	const safeOrgId = normalizeText(orgId)
	if (!safeOrgId) {
		return { success: false, message: '缺少组织编号', orgProfile: {} }
	}
	const payload = buildOrganizationInfoEditPayload(safeOrgId, draft)
	const hasEditableField = Object.keys(payload).some(key => key !== 'org_id')
	let orgProfile = {}
	if (hasEditableField) {
		const editResponse = await requestEditOrganizationInfo(payload)
		if (editResponse?.code !== 200) {
			return { success: false, message: editResponse?.message || '保存组织信息失败', orgProfile: {} }
		}
		orgProfile = editResponse.data?.org_profile || {}
	}
	const avatarResult = await uploadOrganizationAvatarAndSave({
		orgId: safeOrgId,
		currentUid,
		avatarLocalPath: draft.avatarLocalPath,
		avatarFileName: draft.avatarFileName,
	})
	if (!avatarResult.success) {
		return { success: false, message: avatarResult.message || '组织头像上传失败', orgProfile }
	}
	if (avatarResult.orgProfile && Object.keys(avatarResult.orgProfile).length) {
		orgProfile = avatarResult.orgProfile
	}
	return { success: true, message: '保存组织信息成功', orgProfile }
}
