/**
 * 组织关系树接口封装（路由前缀 /organization/orgtree）
 * 所有接口统一通过 utils/request.js 的 httpRequest 发起
 */
import { httpRequest } from '@/utils/request'

/**
 * 获取成员隐私设置
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.uid - 目标成员 uid
 * @returns {Promise<Object>} { privacy_setting: {...} }
 */
export function requestGetOrgMemberPrivacySetting(payload = {}) {
	return httpRequest('/organization/get_org_member_privacy_setting', payload, { method: 'POST', showErrorToast: false })
}

/**
 * 修改成员隐私设置
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.uid - 目标成员 uid
 * @param {Object} payload.privacy_setting - 完整隐私设置对象（后端整体覆盖）
 * @returns {Promise<Object>} { privacy_setting: {...} }
 */
export function requestEditOrgMemberPrivacySetting(payload = {}) {
	return httpRequest('/organization/edit_org_member_privacy_setting', payload)
}

/**
 * 获取成员全部组织关系层（仿 /family_tree/get_all_family_data）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.select_uid - 目标成员 uid
 * @returns {Promise<Object>} { parent_layer_data: 层文档, child_layer_data: [层文档] }
 */
export function requestGetAllOrgLayerData(payload = {}) {
	return httpRequest('/org_tree/get_all_org_layer_data', payload)
}

/**
 * 获取组织层数据（仿 /family_tree/get_family_data）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.select_uid - 锚点成员 uid
 * @param {'parent'|'child'} payload.select_tree_type - 查询父层级或子层级
 * @returns {Promise<Object>} { layer_id, org_id, parent: {uid,nickname,avatar,role}, childs: [{uid,nickname,avatar,role}] }
 */
export function requestGetOrgLayerData(payload = {}) {
	return httpRequest('/org_tree/get_org_layer_data', payload)
}

/**
 * 添加组织关系成员（发送审批消息）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.layer_id - 关系层 ID
 * @param {string} payload.target_uid - 被添加成员 uid
 * @param {'parent'|'child'} payload.member_role_type - 成员在层中的角色
 */
export function requestAddOrgRelationMember(payload = {}) {
	return httpRequest('/organization/orgtree/add_org_relation_member', payload)
}

/**
 * 删除组织关系成员（发送审批消息）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.layer_id - 关系层 ID
 * @param {string} payload.target_uid - 被删除成员 uid
 * @param {'parent'|'child'} payload.member_role_type - 成员在层中的角色
 */
export function requestSendDeleteOrgRelationMember(payload = {}) {
	return httpRequest('/organization/orgtree/send_delete_org_relation_member', payload)
}

/**
 * 发送添加组织成员申请（仿 /family_tree/send_add_family_member）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.anchor_uid - 锚点成员 uid（对应 family 的 from_uid）
 * @param {'parent'|'child'} payload.direction - 关系方向（对应 family 的 family_type）
 * @param {'parent'|'child'} [payload.relation_zone] - 添加区域（默认随 direction）
 * @param {'parent'|'child'} [payload.relation_slot] - 成员槽位（默认 'parent'）
 * @param {'created'|'tmp'} [payload.add_user_status] - 被添加成员类型
 * @param {string} [payload.add_user_uid] - 被添加正式用户 uid
 * @param {Object} [payload.tmp_user_data] - 虚拟用户资料 { username, gender_index, birthday }
 */
export function requestSendAddOrgMember(payload = {}) {
	return httpRequest('/org_tree/send_add_org_member', payload, { method: 'POST', showErrorToast: false })
}

/**
 * 消息审批操作（同意/拒绝），用于发送申请后自动同意
 * @param {Object} payload
 * @param {string} payload.message_id - 消息 ID
 * @param {'approved'|'refuse'} payload.action - 审批动作
 * @param {string} [payload.comment] - 审批备注
 */
export function requestMessageAction(payload = {}) {
	return httpRequest('/message/message_action', payload, { showErrorToast: false })
}

/**
 * 生成组织邀请二维码（scene=oir={record_id}，落地页 pages/profile/inviteAccept/inviteAccept）
 * @param {Object} payload
 * @param {string} payload.org_id - 组织 ID
 * @param {string} payload.anchor_uid - 锚点成员 uid（被邀请人同意后挂到该成员的上级/同级/下级位）
 * @param {'parent'|'sibling'|'child'} payload.direction - 添加方向
 * @param {string} [payload.client_platform] - 客户端平台（默认 miniapp）
 */
export function requestGenerateOrgInviteQrcode(payload = {}) {
	return httpRequest('/organization/orgtree/generate_invite_qrcode', payload)
}

/**
 * 查询组织邀请信息（无需登录态，供扫码落地页展示）
 * @param {Object} payload
 * @param {string} payload.record_id - 从小程序码 scene 解析出的 record_id（oir_xxx）
 */
export function requestGetOrgInviteInfo(payload = {}) {
	return httpRequest('/organization/orgtree/get_org_invite_info', payload, { needToken: false })
}

/**
 * 已注册用户扫码接受组织邀请（需登录态）：校验通过直接构建组织关系，无需审批
 * @param {Object} payload
 * @param {string} payload.record_id - 邀请记录 ID（oir_xxx）
 */
export function requestAcceptOrgInvite(payload = {}) {
	return httpRequest('/organization/orgtree/accept_org_invite', payload)
}
