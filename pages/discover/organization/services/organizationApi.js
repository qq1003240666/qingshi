/**
 * 组织管理主体接口封装（路由前缀 /organization）
 * 所有接口统一通过 utils/request.js 的 httpRequest 发起
 */
import { httpRequest } from '@/utils/request'

/**
 * 创建组织
 * @param {Object} payload
 * @param {string} payload.org_name - 组织名称
 * @param {string} payload.avatar - 组织头像 URL（已上传到 OSS）
 * @param {string} payload.introduction - 组织简介
 * @param {Array<string>} payload.label - 组织标签列表
 * @param {string} payload.establishday - 成立日期
 * @param {Array<string>} payload.tag_options - 成员角色选项
 * @param {'self'|'existing'|'tmp'} payload.initial_user_mode - 关系树起点类型
 * @param {string} payload.initial_user_uid - 起点用户 uid（existing 类型必填）
 * @param {Object} payload.tmp_user_data - 临时节点虚拟用户资料（tmp 类型必填）
 */
export function requestCreateOrg(payload = {}) {
	return httpRequest('/organization/create_org', payload)
}

/**
 * 获取我的组织列表（我创建的 + 我加入的）
 */
export function requestGetMyOrgList() {
	return httpRequest('/organization/get_my_org_list', {})
}

/**
 * 获取我收藏的组织列表
 */
export function requestGetMyFavoriteOrgList() {
	return httpRequest('/organization/get_my_favorite_org_list', {})
}

/**
 * 搜索组织
 * @param {Object} payload
 * @param {string} payload.keyword - 搜索关键词
 */
export function requestSearchOrgList(payload = {}) {
	return httpRequest('/organization/search_org_list', payload)
}

/**
 * 获取组织详情
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 */
export function requestGetOrgDetail(payload = {}) {
	return httpRequest('/organization/get_org_detail', payload)
}

/**
 * 编辑组织信息
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} [payload.org_name] - 组织名称
 * @param {string} [payload.avatar] - 组织头像 URL
 * @param {string} [payload.introduction] - 组织简介
 * @param {Array<string>} [payload.label] - 组织标签
 * @param {string} [payload.establishday] - 成立日期
 * @param {Array<string>} [payload.tag_options] - 成员角色选项
 */
export function requestEditOrgInfo(payload = {}) {
	return httpRequest('/organization/edit_org_info', payload)
}

/**
 * 切换组织收藏状态
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 */
export function requestToggleOrgFavorite(payload = {}) {
	return httpRequest('/organization/toggle_org_favorite', payload)
}

/**
 * 删除组织
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 */
export function requestDeleteOrg(payload = {}) {
	return httpRequest('/organization/delete_org', payload)
}

/**
 * 修改组织成员标签
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.uid - 成员 uid
 * @param {string} payload.role - 成员角色标签
 */
export function requestEditOrgMemberTag(payload = {}) {
	return httpRequest('/organization/edit_org_member_tag', payload)
}

/**
 * 获取组织全部成员扁平列表（含角色标签与用户资料，仅组织管理员可调用）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 */
export function requestGetAllOrgMembers(payload = {}) {
	return httpRequest('/organization/get_all_org_members', payload)
}

/**
 * 获取组织成员隐私设置
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.uid - 成员 uid
 */
export function requestGetOrgMemberPrivacySetting(payload = {}) {
	return httpRequest('/organization/get_org_member_privacy_setting', payload)
}

/**
 * 修改组织成员隐私设置
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.uid - 成员 uid
 * @param {Object} payload.privacy_setting - 隐私设置对象
 */
export function requestEditOrgMemberPrivacySetting(payload = {}) {
	return httpRequest('/organization/edit_org_member_privacy_setting', payload)
}

/**
 * 邀请加入组织（发送审批消息）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.target_uid - 被邀请人 uid
 * @param {string} [payload.message] - 邀请留言
 */
export function requestSendOrgInvite(payload = {}) {
	return httpRequest('/organization/send_org_invite', payload)
}

/**
 * 申请加入组织
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} [payload.message] - 申请留言
 */
export function requestSendOrgJoinApply(payload = {}) {
	return httpRequest('/organization/send_org_join_apply', payload)
}
