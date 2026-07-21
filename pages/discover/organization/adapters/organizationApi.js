import { httpRequest } from '@/utils/request'

export function requestCreateOrganization(payload = {}) {
	return httpRequest('/create_org', payload, { showErrorToast: false })
}

export function requestGetMyOrganizationList() {
	return httpRequest('/get_my_org_list', {}, { showErrorToast: false })
}

export function requestGetMyFavoriteOrganizationList() {
	return httpRequest('/get_my_favorite_org_list', {}, { showErrorToast: false })
}

export function requestGetManageableTmpUserList() {
	return httpRequest('/get_manageable_tmp_user_list', {}, { showErrorToast: false })
}

export function requestCreateManageableTmpUser(payload = {}) {
	return httpRequest('/create_manageable_tmp_user', payload, { showErrorToast: false })
}

export function requestGetManageableTmpUserDetail(targetUid = '') {
	return httpRequest('/get_manageable_tmp_user_detail', { target_uid: targetUid }, { showErrorToast: false })
}

export function requestDeleteManageableTmpUser(targetUid = '') {
	return httpRequest('/delete_manageable_tmp_user', { target_uid: targetUid }, { showErrorToast: false })
}

export function requestSearchOrganizationList(keyword = '') {
	return httpRequest('/search_org_list', { keyword }, { showErrorToast: false })
}

export function requestGetOrganizationDetail(orgId = '') {
	return httpRequest('/get_org_detail', { org_id: orgId }, { showErrorToast: false })
}

export function requestEditOrganizationInfo(payload = {}) {
	return httpRequest('/edit_org_info', payload, { showErrorToast: false })
}

export function requestEditOrganizationMemberTag(payload = {}) {
	return httpRequest('/edit_org_member_tag', payload, { showErrorToast: false })
}

export function requestGetOrganizationMemberPrivacySetting(payload = {}) {
	return httpRequest('/get_org_member_privacy_setting', payload, { showErrorToast: false })
}

export function requestEditOrganizationMemberPrivacySetting(payload = {}) {
	return httpRequest('/edit_org_member_privacy_setting', payload, { showErrorToast: false })
}

export function requestToggleOrganizationFavorite(orgId = '') {
	return httpRequest('/toggle_org_favorite', { org_id: orgId }, { showErrorToast: false })
}

export function requestDeleteOrganization(orgId = '') {
	return httpRequest('/delete_org', { org_id: orgId }, { showErrorToast: false })
}

export function requestGetOrganizationTree(orgId = '') {
	return httpRequest('/get_org_tree', { org_id: orgId }, { showErrorToast: false })
}

export function requestGetOrganizationTreeBranch(payload = {}) {
	return httpRequest('/get_org_tree_branch', payload, { showErrorToast: false })
}

export function requestCreateOrganizationRelationLayer(payload = {}) {
	return httpRequest('/create_org_relation_layer', payload, { showErrorToast: false })
}

export function requestGetOrganizationRelationLayers(payload = {}) {
	return httpRequest('/get_org_relation_layers', payload, { showErrorToast: false })
}

export function requestEditOrganizationRelationLayer(payload = {}) {
	return httpRequest('/edit_org_relation_layer', payload, { showErrorToast: false })
}

export function requestDeleteOrganizationRelationLayer(payload = {}) {
	return httpRequest('/delete_org_relation_layer', payload, { showErrorToast: false })
}

export function requestAddOrganizationRelationMember(payload = {}) {
	return httpRequest('/add_org_relation_member', payload, { showErrorToast: false })
}

export function requestSendDeleteOrganizationRelationMember(payload = {}) {
	return httpRequest('/send_delete_org_relation_member', payload, { showErrorToast: false })
}

export function requestSendOrganizationJoinApply(orgId = '', payload = {}) {
	return httpRequest('/send_org_join_apply', { org_id: orgId, ...payload }, { showErrorToast: false })
}

export function requestSendOrganizationInvite(payload = {}) {
	return httpRequest('/send_org_invite', payload, { showErrorToast: false })
}
