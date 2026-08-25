/**
 * 族谱关系树后端接口封装
 * 所有接口统一通过 utils/request.js 的 httpRequest 发起
 */
import { httpRequest } from '@/utils/request'

/**
 * 获取指定用户的家庭数据（父家庭或子家庭）
 * @param {Object} payload
 * @param {string} payload.select_uid - 要查询的目标用户 uid
 * @param {'parent'|'child'} payload.select_family_type - 查询父家庭或子家庭
 * @param {number} payload.current_distance - 当前距离（用于权限校验）
 * @param {Array} payload.relation_chain - 关系链
 * @param {Array} payload.uid_cache - 已在画布上的 uid 列表（避免重复返回）
 * @param {boolean} payload.display_siblings - 是否显示兄弟姐妹
 * @param {number} payload.select_child_family_index - 子家庭索引（多个子家庭时切换）
 */
export function requestGetFamilyData(payload = {}) {
	return httpRequest('/get_family_data', payload)
}

/**
 * 获取指定用户的全部家庭关系（父家庭+所有子家庭）
 * 仅 manage 权限可调用，用于"修改关系"菜单展示
 * @param {Object} payload
 * @param {string} payload.select_uid - 目标用户 uid
 */
export function requestGetAllFamilyData(payload = {}) {
	return httpRequest('/get_all_family_data', payload)
}

/**
 * 修改族谱隐私设置
 * @param {Object} payload
 * @param {string} payload.uid - 目标用户 uid
 * @param {Object} payload.privacy_setting - 隐私设置对象
 */
export function requestEditUserFamilyPrivacySetting(payload = {}) {
	return httpRequest('/edit_user_family_privacy_setting', payload)
}

/**
 * 获取族谱隐私设置
 * @param {Object} payload
 * @param {string} payload.uid - 目标用户 uid
 */
export function requestGetUserFamilyPrivacySetting(payload = {}) {
	return httpRequest('/get_user_family_privacy_setting', payload)
}

/**
 * 获取族谱成员生涯访问方式（用于「查看此人生涯」跳转判断）
 * 后端依据 family_uid_collation_layer 的 privacy_setting 返回 mode + share_id
 * @param {Object} payload
 * @param {string} payload.target_uid - 目标用户 uid
 * @param {Object} options - 请求选项（透传给 httpRequest）
 */
export function requestGetFamilyCareerAccess(payload = {}, options = {}) {
	return httpRequest('/get_family_career_access', payload, options)
}

/**
 * 发送添加家庭成员申请
 * @param {Object} payload - 添加成员参数
 * @param {Object} options - 请求选项
 */
export function requestSendAddFamilyMember(payload = {}, options = {}) {
	return httpRequest('/send_add_family_member', payload, options)
}

/**
 * 发送删除家庭成员申请
 * @param {Object} payload - 删除成员参数
 */
export function requestSendDeleteFamilyMember(payload = {}) {
	return httpRequest('/send_delete_family_member', payload)
}

/**
 * 获取临时用户替换邀请信息（邀请码和二维码）
 * @param {Object} payload
 * @param {string} payload.target_uid - 临时用户 uid
 */
export function requestGetTmpUserReplaceInviteInfo(payload = {}) {
	return httpRequest('/get_tmp_user_replace_invite_info', payload)
}

/**
 * 消息审批操作（用于自动同意添加/删除家庭成员申请）
 * @param {Object} payload
 * @param {string} payload.message_id - 消息 id
 * @param {'approved'|'refuse'} payload.action - 审批动作
 * @param {string} payload.comment - 审批备注
 */
export function requestMessageAction(payload = {}) {
	return httpRequest('/message_action', payload)
}
