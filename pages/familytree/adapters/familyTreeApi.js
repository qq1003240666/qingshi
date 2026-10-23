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
 * @param {boolean} payload.display_siblings - 是否显示兄弟姐妹
 * @param {number} payload.select_child_family_index - 子家庭索引（多个子家庭时切换）
 */
export function requestGetFamilyData(payload = {}) {
	return httpRequest('/family_tree/get_family_data', payload)
}

/**
 * 获取指定用户的全部家庭关系（父家庭+所有子家庭）
 * 仅 manage 权限可调用，用于"修改关系"菜单展示
 * @param {Object} payload
 * @param {string} payload.select_uid - 目标用户 uid
 */
export function requestGetAllFamilyData(payload = {}) {
	return httpRequest('/family_tree/get_all_family_data', payload)
}

/**
 * 设为主要子家庭（把指定 family_id 在 child_layer_ids 中置首）
 * 用于重组/离婚家庭场景，切换子家庭面板默认显示该家庭
 * @param {Object} payload
 * @param {string} payload.uid - 目标用户 uid
 * @param {string} payload.family_id - 要设为主的子家庭层 id
 */
export function requestSetPrimaryChildFamily(payload = {}) {
	return httpRequest('/family_tree/set_primary_child_family', payload)
}

/**
 * 修改族谱隐私设置
 * @param {Object} payload
 * @param {string} payload.uid - 目标用户 uid
 * @param {Object} payload.privacy_setting - 隐私设置对象
 */
export function requestEditUserFamilyPrivacySetting(payload = {}) {
	return httpRequest('/family_tree/edit_user_family_privacy_setting', payload)
}

/**
 * 获取族谱隐私设置
 * @param {Object} payload
 * @param {string} payload.uid - 目标用户 uid
 */
export function requestGetUserFamilyPrivacySetting(payload = {}) {
	return httpRequest('/family_tree/get_user_family_privacy_setting', payload)
}

/**
 * 获取族谱成员生涯访问方式（用于「查看此人生涯」跳转判断）
 * 后端依据 family_uid_collation_layer 的 privacy_setting 返回 mode + share_id
 * @param {Object} payload
 * @param {string} payload.target_uid - 目标用户 uid
 * @param {Object} options - 请求选项（透传给 httpRequest）
 */
export function requestGetFamilyCareerAccess(payload = {}, options = {}) {
	return httpRequest('/family_tree/get_family_career_access', payload, options)
}

/**
 * 发送添加家庭成员申请
 * @param {Object} payload - 添加成员参数
 * @param {Object} options - 请求选项
 */
export function requestSendAddFamilyMember(payload = {}, options = {}) {
	return httpRequest('/family_tree/send_add_family_member', payload, options)
}

/**
 * 发送删除家庭成员申请
 * @param {Object} payload - 删除成员参数
 */
export function requestSendDeleteFamilyMember(payload = {}) {
	return httpRequest('/family_tree/send_delete_family_member', payload)
}

/**
 * 生成家庭邀请二维码
 * @param {Object} payload
 * @param {string} payload.family_id
 * @param {string} payload.family_type - parent / child
 * @param {string} payload.relationship - man / woman / child
 * @param {string} [payload.client_platform]
 */
export function requestGenerateFamilyInviteQrcode(payload = {}) {
	return httpRequest('/family_tree/generate_invite_qrcode', payload)
}

/**
 * 扫码进入 login/register 页后，用 record_id 反查完整邀请信息（无需登录态）
 * @param {Object} payload
 * @param {string} payload.record_id - 从小程序码 scene 解析出的 record_id（fir_xxx）
 */
export function requestGetInviteInfo(payload = {}) {
	return httpRequest('/family_tree/get_invite_info', payload, { needToken: false })
}

/**
 * 已注册用户扫码接受家庭邀请（需登录态）：校验通过直接构建家庭关系，无需审批
 * @param {Object} payload
 * @param {string} payload.record_id - 从小程序码 scene 解析出的 record_id（fir_xxx）
 */
export function requestAcceptFamilyInvite(payload = {}) {
	return httpRequest('/family_tree/accept_invite', payload)
}

/**
 * 获取临时用户替换邀请信息（邀请码和二维码）
 * @param {Object} payload
 * @param {string} payload.target_uid - 临时用户 uid
 */
export function requestGetTmpUserReplaceInviteInfo(payload = {}) {
	return httpRequest('/family_tree/generate_replace_invite_qrcode', payload)
}

/**
 * 消息审批操作（用于自动同意添加/删除家庭成员申请）
 * @param {Object} payload
 * @param {string} payload.message_id - 消息 id
 * @param {'approved'|'refuse'} payload.action - 审批动作
 * @param {string} payload.comment - 审批备注
 * @param {Object} options - 请求选项（透传给 httpRequest，如 { showErrorToast: false }）
 */
export function requestMessageAction(payload = {}, options = {}) {
	return httpRequest('/message/message_action', payload, options)
}
