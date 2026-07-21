import re

from typing import Any, Dict, List

from shared.audit_trigger import audit_text_fields_before_save
from shared.response import build_api_response
from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id, generate_org_id, generate_org_layer_id
from shared.user_lookup import can_manage_target_user, ensure_existing_user_uid, get_userinfo_by_uid
from modules.family.service import create_tmp_family_user
from shared.file_lifecycle import cleanup_upload_files_and_release_quota
from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('ORGANIZATION')

DEFAULT_ORG_PRIVACY_SETTING = {
	'guest_show_userinfo': True,
	'member_show_userinfo': True,
	'guest_show_career': True,
	'member_show_career': True,
	'default_career': True,
	'passwd': '',
	'share_id': '',
}


def normalize_org_member_privacy_setting(privacy_setting: Any) -> Dict[str, Any]:
	safe_privacy_setting = privacy_setting if isinstance(privacy_setting, dict) else {}
	guest_show_userinfo = bool(safe_privacy_setting.get('guest_show_userinfo', safe_privacy_setting.get('number_show_userinfo', True)))
	member_show_userinfo = bool(safe_privacy_setting.get('member_show_userinfo', safe_privacy_setting.get('other_show_userinfo', True)))
	guest_show_career = bool(safe_privacy_setting.get('guest_show_career', safe_privacy_setting.get('number_show_career', True)))
	member_show_career = bool(safe_privacy_setting.get('member_show_career', safe_privacy_setting.get('other_show_career', True)))
	share_id = str(safe_privacy_setting.get('share_id', '') or '').strip()
	passwd = str(safe_privacy_setting.get('passwd', '') or '').strip()
	default_career = bool(safe_privacy_setting.get('default_career', True if not share_id else False))
	if not (guest_show_career or member_show_career):
		share_id = ''
		passwd = ''
		default_career = True
	if default_career:
		share_id = ''
		passwd = ''
	return {
		'guest_show_userinfo': guest_show_userinfo,
		'member_show_userinfo': member_show_userinfo,
		'guest_show_career': guest_show_career,
		'member_show_career': member_show_career,
		'default_career': default_career,
		'share_id': share_id,
		'passwd': passwd,
	}


def normalize_org_id(org_id: Any) -> str:
	safe_org_id = str(org_id or '').strip()
	return safe_org_id if safe_org_id.startswith('org_') else ''


def get_org_profile(org_id: Any) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return {}
	result = db_operator.find_one('org_profile', {'org_id': safe_org_id, 'status': 'active'})
	return result['data'] if result.get('success') else {}


def is_org_member(uid: Any, org_id: Any) -> bool:
	return bool(get_org_user_relation_document(org_id, uid))


def is_org_manager(uid: Any, org_id: Any) -> bool:
	org_profile = get_org_profile(org_id)
	manage_uids = [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
	return str(uid or '').strip() in manage_uids


def get_org_manager_uids(org_id: Any) -> List[str]:
	org_profile = get_org_profile(org_id)
	return list(dict.fromkeys([str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]))


def validate_delete_org(current_uid: str, org_id: Any) -> Dict[str, Any]:
	safe_current_uid = str(current_uid or '').strip()
	safe_org_id = normalize_org_id(org_id)
	if not safe_current_uid or not safe_org_id:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	manage_uids = [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
	if safe_current_uid not in manage_uids:
		return {'success': False, 'message': '只有当前组织管理员才可以删除组织', 'data': {}}
	timeline_document = db_operator.find_one('career_timeline', {'of_type': 'organization', 'of_id': safe_org_id}).get('data') or {}
	event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
	if event_list:
		return {'success': False, 'message': '该组织生涯中仍有事件数据，请先删除组织事件后再删除组织', 'data': {'event_count': len(event_list)}}
	relation_result = db_operator.find_many('org_uid_collation_layer', {'org_id': safe_org_id}, limit=10000)
	if not relation_result.get('success'):
		return {'success': False, 'message': '查询组织成员失败', 'data': {}}
	for item in (relation_result.get('data') or []):
		target_uid = str(item.get('uid', '')).strip()
		if not target_uid or target_uid == safe_current_uid:
			continue
		if not can_manage_target_user(safe_current_uid, target_uid):
			return {'success': False, 'message': '组织内仍存在不归当前用户管理的成员，无法删除组织', 'data': {'target_uid': target_uid}}
	return {'success': True, 'message': '允许删除组织', 'data': {'org_profile': org_profile}}


def can_delete_org(current_uid: str, org_id: Any) -> bool:
	return bool(validate_delete_org(current_uid, org_id).get('success'))


def build_org_profile_response(org_profile: Dict[str, Any], current_uid: Any = '') -> Dict[str, Any]:
	if not isinstance(org_profile, dict) or not org_profile:
		return {}
	safe_current_uid = str(current_uid or '').strip()
	manage_uids = [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
	is_member = (is_org_member(safe_current_uid, org_profile.get('org_id')) or safe_current_uid in manage_uids) if safe_current_uid else False
	is_manager = safe_current_uid in manage_uids or is_org_manager(safe_current_uid, org_profile.get('org_id')) if safe_current_uid else False
	root_node_id = str(org_profile.get('root_node_id', '') or org_profile.get('entry_uid', '')).strip()
	return {
		'org_id': str(org_profile.get('org_id', '')).strip(),
		'org_name': str(org_profile.get('org_name', '')).strip() or '未命名组织',
		'avatar': str(org_profile.get('avatar', '')).strip(),
		'introduction': str(org_profile.get('introduction', '')).strip(),
		'label': [str(item or '').strip() for item in (org_profile.get('label') or []) if str(item or '').strip()],
		'created_uid': str(org_profile.get('created_uid', '')).strip(),
		'manage_uids': manage_uids,
		'root_node_id': root_node_id,
		'org_mode': str(org_profile.get('org_mode', 'single_parent_multi_child')).strip() or 'single_parent_multi_child',
		'establishday': str(org_profile.get('establishday', '')).strip(),
		'is_dissolved': bool(org_profile.get('is_dissolved', False)),
		'dissolved_at': str(org_profile.get('dissolved_at', '')).strip(),
		'tag_options': [str(item or '').strip() for item in (org_profile.get('tag_options') or []) if str(item or '').strip()],
		'member_count': int(org_profile.get('member_count', 0) or 0),
		'favorite_count': int(org_profile.get('favorite_count', 0) or 0),
		'created_at': str(org_profile.get('created_at', '')).strip(),
		'updated_at': str(org_profile.get('updated_at', '')).strip(),
		'is_member': is_member,
		'is_manager': is_manager,
		'manage': is_manager,
		'can_delete': can_delete_org(safe_current_uid, org_profile.get('org_id')) if safe_current_uid else False,
	}


def normalize_org_profile_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
	org_name = re.sub(r'\s+', '', str(request_data.get('org_name', '') or '').strip())
	if not org_name:
		return {'success': False, 'message': '组织名称不能为空', 'data': {}}
	tag_options = []
	for item in (request_data.get('tag_options') or []):
		safe_text = str(item or '').strip()
		if safe_text and safe_text not in tag_options:
			tag_options.append(safe_text)
	label_list = []
	for item in (request_data.get('label') or []):
		safe_text = str(item or '').strip()
		if safe_text and safe_text not in label_list:
			label_list.append(safe_text)
	return {
		'success': True,
		'message': '组织信息校验通过',
		'data': {
			'org_name': org_name,
			'avatar': str(request_data.get('avatar', '')).strip(),
			'introduction': str(request_data.get('introduction', '')).strip(),
			'label': label_list,
			'establishday': str(request_data.get('establishday', '')).strip(),
			'is_dissolved': bool(request_data.get('is_dissolved', False)),
			'dissolved_at': str(request_data.get('dissolved_at', '')).strip(),
			'tag_options': tag_options,
		}
	}


def normalize_uid_list(value: Any) -> List[str]:
	return [str(item or '').strip() for item in (value or []) if str(item or '').strip()]


def append_unique_uid(uid_list: List[str], uid: Any) -> List[str]:
	safe_list = normalize_uid_list(uid_list)
	safe_uid = str(uid or '').strip()
	if safe_uid and safe_uid not in safe_list:
		safe_list.append(safe_uid)
	return safe_list


def resolve_org_initial_user(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	mode = str(request_data.get('initial_user_mode', 'self')).strip().lower() or 'self'
	if mode == 'self':
		return {'success': True, 'message': '首个组织用户已确定', 'data': {'uid': current_uid, 'created_tmp_user': {}}}
	if mode == 'existing':
		target_uid = ensure_existing_user_uid(request_data.get('initial_user_uid'))
		if not target_uid:
			return {'success': False, 'message': '请选择首个组织用户', 'data': {}}
		if target_uid != current_uid and not can_manage_target_user(current_uid, target_uid):
			return {'success': False, 'message': '只能选择当前可管理的用户作为创始人', 'data': {}}
		return {'success': True, 'message': '首个组织用户已确定', 'data': {'uid': target_uid, 'created_tmp_user': {}}}
	if mode == 'tmp':
		tmp_user_data = request_data.get('tmp_user_data', {}) if isinstance(request_data.get('tmp_user_data'), dict) else {}
		if not str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip():
			return {'success': False, 'message': '请输入临时用户名称', 'data': {}}
		create_result = create_tmp_family_user(current_uid, tmp_user_data)
		if not create_result.get('success'):
			return {'success': False, 'message': create_result.get('message', '创建临时用户失败'), 'data': {}}
		return {'success': True, 'message': '首个组织用户已确定', 'data': {'uid': str(create_result['data'].get('uid', '')).strip(), 'created_tmp_user': create_result.get('data', {})}}
	return {'success': False, 'message': '不支持的首个组织用户类型', 'data': {}}


def create_org_user_relation_document(org_id: str, uid: str) -> Dict[str, Any]:
	now_text = format_time_text()
	return {
		'org_id': str(org_id or '').strip(),
		'uid': str(uid or '').strip(),
		'parent_layer_ids': [],
		'child_layer_ids': [],
		'tag': '',
		'privacy_setting': normalize_org_member_privacy_setting(DEFAULT_ORG_PRIVACY_SETTING),
		'created_at': now_text,
		'updated_at': now_text,
	}


def build_org_user_relation_document(org_id: str, uid: str, parent_layer_ids: List[str] = None, child_layer_ids: List[str] = None) -> Dict[str, Any]:
	now_text = format_time_text()
	return {
		'org_id': str(org_id or '').strip(),
		'uid': str(uid or '').strip(),
		'parent_layer_ids': normalize_uid_list(parent_layer_ids or []),
		'child_layer_ids': normalize_uid_list(child_layer_ids or []),
		'tag': '',
		'privacy_setting': normalize_org_member_privacy_setting(DEFAULT_ORG_PRIVACY_SETTING),
		'created_at': now_text,
		'updated_at': now_text,
	}


def get_org_user_relation_document(org_id: Any, uid: Any) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	safe_uid = str(uid or '').strip()
	if not safe_org_id or not safe_uid:
		return {}
	result = db_operator.find_one('org_uid_collation_layer', {'org_id': safe_org_id, 'uid': safe_uid})
	return result.get('data') or {}


def get_org_user_relation_map(org_id: Any, uid_list: List[str] = None) -> Dict[str, Dict[str, Any]]:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return {}
	query = {'org_id': safe_org_id}
	safe_uid_list = normalize_uid_list(uid_list or [])
	if safe_uid_list:
		query['uid'] = {'$in': safe_uid_list}
	result = db_operator.find_many('org_uid_collation_layer', query, limit=5000)
	if not result.get('success'):
		return {}
	return {str(item.get('uid', '')).strip(): item for item in (result.get('data') or []) if str(item.get('uid', '')).strip()}


def get_org_relation_layer_map(org_id: Any, layer_id_list: List[str] = None) -> Dict[str, Dict[str, Any]]:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return {}
	query = {'org_id': safe_org_id}
	safe_layer_id_list = normalize_uid_list(layer_id_list or [])
	if safe_layer_id_list:
		query['layer_id'] = {'$in': safe_layer_id_list}
	result = db_operator.find_many('org_layer', query, limit=5000)
	if not result.get('success'):
		return {}
	return {str(item.get('layer_id', '')).strip(): item for item in (result.get('data') or []) if str(item.get('layer_id', '')).strip()}


def collect_org_related_layer_ids(relation_map: Dict[str, Dict[str, Any]]) -> List[str]:
	layer_id_list = []
	for item in (relation_map or {}).values():
		layer_id_list.extend(normalize_uid_list(item.get('parent_layer_ids')))
		layer_id_list.extend(normalize_uid_list(item.get('child_layer_ids')))
	return list(dict.fromkeys(layer_id_list))


def collect_org_child_uids(relation_document: Dict[str, Any], layer_map: Dict[str, Dict[str, Any]]) -> List[str]:
	child_uid_list = []
	for layer_id in normalize_uid_list(relation_document.get('child_layer_ids')):
		layer_document = layer_map.get(layer_id, {})
		child_uid_list.extend(normalize_uid_list(layer_document.get('child_uids_list')))
	return list(dict.fromkeys(child_uid_list))


def collect_org_parent_uids(relation_document: Dict[str, Any], layer_map: Dict[str, Dict[str, Any]]) -> List[str]:
	parent_uid_list = []
	for layer_id in normalize_uid_list(relation_document.get('parent_layer_ids')):
		layer_document = layer_map.get(layer_id, {})
		parent_uid_list.extend(normalize_uid_list(layer_document.get('parent_uids_list')))
	return list(dict.fromkeys(parent_uid_list))


def ensure_org_user_relation_document(org_id: str, uid: str) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	safe_uid = str(uid or '').strip()
	if not safe_org_id or not safe_uid:
		return {}
	existing_document = get_org_user_relation_document(safe_org_id, safe_uid)
	if existing_document:
		return existing_document
	document = create_org_user_relation_document(safe_org_id, safe_uid)
	insert_result = db_operator.insert_one('org_uid_collation_layer', document)
	if not insert_result.get('success'):
		return get_org_user_relation_document(safe_org_id, safe_uid)
	return document


def validate_org_layer_member_uids(org_id: str, uid_list: List[str]) -> Dict[str, Any]:
	safe_uid_list = normalize_uid_list(uid_list)
	if not safe_uid_list:
		return {'success': False, 'message': '层内至少需要一个有效成员', 'data': {}}
	invalid_uid_list = []
	for uid in safe_uid_list:
		if not is_org_member(uid, org_id):
			invalid_uid_list.append(uid)
	if invalid_uid_list:
		return {'success': False, 'message': '存在未加入组织的成员', 'data': {'invalid_uids': invalid_uid_list}}
	return {'success': True, 'message': '层成员校验通过', 'data': {'uid_list': safe_uid_list}}


def create_org_relation_layer(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	direction = str(request_data.get('direction', '')).strip().lower()
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid'))
	if not safe_org_id or not anchor_uid:
		return {'success': False, 'message': '缺少组织或锚点成员', 'data': {}}
	if direction not in {'parent', 'child'}:
		return {'success': False, 'message': '不支持的组织层方向', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以维护组织层', 'data': {}}
	if not is_org_member(anchor_uid, safe_org_id):
		return {'success': False, 'message': '锚点成员尚未加入该组织', 'data': {}}
	parent_uid_list = normalize_uid_list(request_data.get('parent_uids_list'))
	child_uid_list = normalize_uid_list(request_data.get('child_uids_list'))
	if direction == 'parent':
		child_uid_list = append_unique_uid(child_uid_list, anchor_uid)
	else:
		parent_uid_list = append_unique_uid(parent_uid_list, anchor_uid)
	parent_validate_result = validate_org_layer_member_uids(safe_org_id, parent_uid_list)
	if not parent_validate_result.get('success'):
		return parent_validate_result
	child_validate_result = validate_org_layer_member_uids(safe_org_id, child_uid_list)
	if not child_validate_result.get('success'):
		return child_validate_result
	parent_uid_list = parent_validate_result['data']['uid_list']
	child_uid_list = child_validate_result['data']['uid_list']
	all_uid_list = list(dict.fromkeys(parent_uid_list + child_uid_list))
	for uid in all_uid_list:
		ensure_org_user_relation_document(safe_org_id, uid)
	relation_map = get_org_user_relation_map(safe_org_id, all_uid_list)
	now_text = format_time_text()
	layer_id = generate_org_layer_id()
	layer_document = {
		'layer_id': layer_id,
		'org_id': safe_org_id,
		'parent_uids_list': parent_uid_list,
		'child_uids_list': child_uid_list,
		'created_at': now_text,
		'updated_at': now_text,
	}
	transaction_list = [
		{'collection': 'org_layer', 'operation': 'insert_one', 'document': layer_document},
	]
	for uid in parent_uid_list:
		relation_document = relation_map.get(uid, {})
		next_child_layer_ids = append_unique_uid(relation_document.get('child_layer_ids', []), layer_id)
		transaction_list.append({
			'collection': 'org_uid_collation_layer',
			'operation': 'update_one',
			'query': {'org_id': safe_org_id, 'uid': uid},
			'update_data': {'child_layer_ids': next_child_layer_ids, 'updated_at': now_text},
			'upsert': False,
			'use_set': True,
		})
	for uid in child_uid_list:
		relation_document = relation_map.get(uid, {})
		next_parent_layer_ids = append_unique_uid(relation_document.get('parent_layer_ids', []), layer_id)
		transaction_list.append({
			'collection': 'org_uid_collation_layer',
			'operation': 'update_one',
			'query': {'org_id': safe_org_id, 'uid': uid},
			'update_data': {'parent_layer_ids': next_parent_layer_ids, 'updated_at': now_text},
			'upsert': False,
			'use_set': True,
		})
	transaction_result = db_operator.transaction_operation(transaction_list)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '创建组织层失败'), 'data': {}}
	return {'success': True, 'message': '创建组织层成功', 'data': {'layer_id': layer_id, 'layer': layer_document}}


def build_org_layer_member_summary(uid_list: List[str]) -> List[Dict[str, Any]]:
	summary_list = []
	for uid in normalize_uid_list(uid_list):
		userinfo = get_userinfo_by_uid(uid)
		summary_list.append({
			'uid': uid,
			'nickname': str(userinfo.get('nickname') or userinfo.get('username') or uid).strip(),
			'avatar': str(userinfo.get('avatar') or userinfo.get('avatar_url') or '').strip(),
		})
	return summary_list


def build_org_relation_layer_response(layer_document: Dict[str, Any]) -> Dict[str, Any]:
	parent_uids_list = normalize_uid_list(layer_document.get('parent_uids_list'))
	child_uids_list = normalize_uid_list(layer_document.get('child_uids_list'))
	return {
		'layer_id': str(layer_document.get('layer_id', '')).strip(),
		'org_id': str(layer_document.get('org_id', '')).strip(),
		'parent_uids_list': parent_uids_list,
		'child_uids_list': child_uids_list,
		'parent_members': build_org_layer_member_summary(parent_uids_list),
		'child_members': build_org_layer_member_summary(child_uids_list),
		'created_at': str(layer_document.get('created_at', '')).strip(),
		'updated_at': str(layer_document.get('updated_at', '')).strip(),
	}


def update_org_user_layer_membership(org_id: str, target_uid: str, layer_id: str, member_role_type: str, action: str = 'add') -> Dict[str, Any]:
	document = ensure_org_user_relation_document(org_id, target_uid)
	if not document:
		return {'success': False, 'message': '组织成员索引不存在', 'data': {}}
	parent_layer_ids = normalize_uid_list(document.get('parent_layer_ids'))
	child_layer_ids = normalize_uid_list(document.get('child_layer_ids'))
	safe_layer_id = str(layer_id or '').strip()
	if not safe_layer_id:
		return {'success': False, 'message': '缺少组织层编号', 'data': {}}
	if member_role_type == 'child':
		parent_layer_ids = append_unique_uid(parent_layer_ids, safe_layer_id) if action == 'add' else [item for item in parent_layer_ids if item != safe_layer_id]
	else:
		child_layer_ids = append_unique_uid(child_layer_ids, safe_layer_id) if action == 'add' else [item for item in child_layer_ids if item != safe_layer_id]
	return db_operator.update_one('org_uid_collation_layer', {'org_id': org_id, 'uid': str(target_uid or '').strip()}, {
		'parent_layer_ids': parent_layer_ids,
		'child_layer_ids': child_layer_ids,
		'updated_at': format_time_text(),
	}, upsert=False, use_set=True)


def save_org_layer_document(layer_document: Dict[str, Any]) -> Dict[str, Any]:
	safe_layer_id = str(layer_document.get('layer_id', '')).strip() or generate_org_layer_id()
	safe_org_id = normalize_org_id(layer_document.get('org_id'))
	if not safe_org_id:
		return {'success': False, 'message': '缺少组织编号', 'data': {}}
	parent_uids_list = normalize_uid_list(layer_document.get('parent_uids_list'))[:1]
	child_uids_list = normalize_uid_list(layer_document.get('child_uids_list'))
	now_text = format_time_text()
	document = {
		'layer_id': safe_layer_id,
		'org_id': safe_org_id,
		'parent_uids_list': parent_uids_list,
		'child_uids_list': child_uids_list,
		'updated_at': now_text,
	}
	if not str(layer_document.get('created_at', '')).strip():
		document['created_at'] = now_text
	else:
		document['created_at'] = str(layer_document.get('created_at', '')).strip()
	update_result = db_operator.update_one('org_layer', {'org_id': safe_org_id, 'layer_id': safe_layer_id}, document, upsert=True, use_set=True)
	if not update_result.get('success'):
		return {'success': False, 'message': '保存组织层失败', 'data': {}}
	return {'success': True, 'message': '保存组织层成功', 'data': {'layer': document}}


def get_org_direction_layer(org_id: str, anchor_uid: str, direction: str) -> Dict[str, Any]:
	relation_document = ensure_org_user_relation_document(org_id, anchor_uid)
	if not relation_document:
		return {}
	layer_id_list = normalize_uid_list(relation_document.get('parent_layer_ids' if direction == 'parent' else 'child_layer_ids'))
	for layer_id in layer_id_list:
		layer_document = get_org_relation_layer_map(org_id, [layer_id]).get(layer_id, {})
		if layer_document:
			return layer_document
	return {}


def execute_add_org_relation_member(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = ensure_existing_user_uid(current_uid)
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid') or request_data.get('from_uid'))
	direction = str(request_data.get('direction', '')).strip().lower()
	relation_zone = str(request_data.get('relation_zone', direction or 'parent')).strip().lower() or 'parent'
	relation_slot = str(request_data.get('relation_slot', 'parent')).strip().lower() or 'parent'
	add_user_status = str(request_data.get('add_user_status', '')).strip().lower() or 'created'
	add_user_uid = str(request_data.get('add_user_uid', '')).strip()
	tmp_user_data = request_data.get('tmp_user_data', {}) if isinstance(request_data.get('tmp_user_data'), dict) else {}
	if not safe_current_uid or not safe_org_id or not anchor_uid:
		return {'success': False, 'message': '缺少组织或锚点成员', 'data': {}}
	if direction not in {'parent', 'child'}:
		return {'success': False, 'message': '关系方向仅支持 parent 或 child', 'data': {}}
	if relation_zone not in {'parent', 'child'} or relation_slot not in {'parent', 'child'}:
		return {'success': False, 'message': '组织关系添加位置无效', 'data': {}}
	if not ((relation_zone == 'parent' and relation_slot in {'parent', 'child'}) or (relation_zone == 'child' and relation_slot == 'child')):
		return {'success': False, 'message': '当前添加位置不受支持', 'data': {}}
	if not is_org_manager(safe_current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以添加组织关系成员', 'data': {}}
	if not is_org_member(anchor_uid, safe_org_id):
		return {'success': False, 'message': '当前锚点成员尚未加入组织', 'data': {}}
	if add_user_status == 'tmp':
		create_result = create_tmp_family_user(safe_current_uid, tmp_user_data)
		if not create_result.get('success'):
			return create_result
		add_user_uid = str(create_result['data'].get('uid', '')).strip()
	else:
		add_user_uid = ensure_existing_user_uid(add_user_uid)
		if not add_user_uid:
			return {'success': False, 'message': '被添加成员不存在', 'data': {}}
	if not add_user_uid:
		return {'success': False, 'message': '缺少被添加成员 uid', 'data': {}}
	if add_user_uid == anchor_uid:
		return {'success': False, 'message': '不能将当前用户添加为自己的上下级', 'data': {}}
	was_org_member = is_org_member(add_user_uid, safe_org_id)
	ensure_org_user_relation_document(safe_org_id, add_user_uid)
	anchor_relation_document = ensure_org_user_relation_document(safe_org_id, anchor_uid)
	if not anchor_relation_document:
		return {'success': False, 'message': '组织成员索引不存在', 'data': {}}
	if relation_zone == 'parent':
		parent_layer_ids = normalize_uid_list(anchor_relation_document.get('parent_layer_ids'))
		existing_layer = get_org_relation_layer_map(safe_org_id, parent_layer_ids).get(parent_layer_ids[0], {}) if parent_layer_ids else {}
		layer_document = existing_layer or {
			'layer_id': parent_layer_ids[0] if parent_layer_ids else '',
			'org_id': safe_org_id,
			'parent_uids_list': [],
			'child_uids_list': [anchor_uid],
			'created_at': '',
		}
		layer_document['child_uids_list'] = append_unique_uid(layer_document.get('child_uids_list', []), anchor_uid)
		if relation_slot == 'parent':
			parent_uid_list = normalize_uid_list(layer_document.get('parent_uids_list'))
			if parent_uid_list and add_user_uid not in parent_uid_list:
				return {'success': False, 'message': '当前父级层已存在上级成员，请先删除原上级后再添加', 'data': {}}
			layer_document['parent_uids_list'] = [add_user_uid]
			target_role_type = 'parent'
		else:
			layer_document['parent_uids_list'] = normalize_uid_list(layer_document.get('parent_uids_list'))
			layer_document['child_uids_list'] = append_unique_uid(layer_document.get('child_uids_list', []), add_user_uid)
			target_role_type = 'child'
		anchor_role_type = 'child'
	else:
		child_layer_ids = normalize_uid_list(anchor_relation_document.get('child_layer_ids'))
		existing_layer = get_org_relation_layer_map(safe_org_id, child_layer_ids).get(child_layer_ids[0], {}) if child_layer_ids else {}
		layer_document = existing_layer or {
			'layer_id': '',
			'org_id': safe_org_id,
			'parent_uids_list': [anchor_uid],
			'child_uids_list': [],
			'created_at': '',
		}
		layer_document['parent_uids_list'] = [anchor_uid]
		layer_document['child_uids_list'] = append_unique_uid(layer_document.get('child_uids_list', []), add_user_uid)
		target_role_type = 'child'
		anchor_role_type = 'parent'
	save_result = save_org_layer_document(layer_document)
	if not save_result.get('success'):
		return save_result
	saved_layer = save_result['data']['layer']
	layer_id = str(saved_layer.get('layer_id', '')).strip()
	if not update_org_user_layer_membership(safe_org_id, add_user_uid, layer_id, target_role_type, 'add').get('success'):
		return {'success': False, 'message': '更新被添加成员组织索引失败', 'data': {}}
	if not update_org_user_layer_membership(safe_org_id, anchor_uid, layer_id, anchor_role_type, 'add').get('success'):
		return {'success': False, 'message': '更新当前成员组织索引失败', 'data': {}}
	if not was_org_member:
		refresh_org_member_count(safe_org_id)
	return {
		'success': True,
		'message': '添加组织关系成员成功',
		'data': {
			'layer': build_org_relation_layer_response(saved_layer),
			'added_uid': add_user_uid,
			'frontend_action': {'type': 'refresh_organization_tree', 'org_id': safe_org_id, 'anchor_uid': anchor_uid, 'direction': direction},
		}
	}


def build_org_relation_member_approval_groups(payload_data: Dict[str, Any]) -> List[Dict[str, Any]]:
	safe_org_id = normalize_org_id(payload_data.get('org_id'))
	manager_uids = get_org_manager_uids(safe_org_id)
	approval_groups = []
	if manager_uids:
		approval_groups.append({
			'approval_mode': 'any_one',
			'approver_uids': manager_uids,
			'group_name': '组织管理员审批',
			'approver_decisions': [],
			'approver_status': 'pending',
		})
	add_user_status = str(payload_data.get('add_user_status', '')).strip().lower()
	add_user_uid = ensure_existing_user_uid(payload_data.get('add_user_uid') or payload_data.get('target_uid'))
	if add_user_status == 'created' and add_user_uid:
		target_userinfo = get_userinfo_by_uid(add_user_uid)
		target_manager_uids = [str(item or '').strip() for item in (target_userinfo.get('manage_uids') or []) if str(item or '').strip()] if isinstance(target_userinfo, dict) else []
		approval_groups.append({
			'approval_mode': 'any_one',
			'approver_uids': target_manager_uids,
			'group_name': '被添加成员管理员确认',
			'approver_decisions': [],
			'approver_status': 'pending',
		})
	if approval_groups:
		return approval_groups
	operator_uid = str(payload_data.get('operator_uid', '') or payload_data.get('from_uid', '')).strip()
	return [{
		'approval_mode': 'any_one',
		'approver_uids': [operator_uid] if operator_uid else [],
		'group_name': '组织关系审批',
		'approver_decisions': [],
		'approver_status': 'pending',
	}]


def build_add_org_relation_member_message(sender_uid: str, payload_data: Dict[str, Any]) -> Dict[str, Any]:
	now_text = format_time_text()
	approval_groups = build_org_relation_member_approval_groups(payload_data)
	receiver_uids: List[str] = []
	for group_item in approval_groups:
		receiver_uids.extend(normalize_uid_list(group_item.get('approver_uids', [])))
	receiver_uids = list(dict.fromkeys(receiver_uids))
	tmp_user_data = payload_data.get('tmp_user_data', {}) if isinstance(payload_data.get('tmp_user_data'), dict) else {}
	target_key = str(payload_data.get('add_user_uid', '')).strip() or f"{str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip()}_{str(tmp_user_data.get('birthday', '')).strip()}_{str(tmp_user_data.get('gender', tmp_user_data.get('gender_index', ''))).strip()}"
	biz_key = f"add_org_relation_member:{str(payload_data.get('org_id', '')).strip()}:{str(payload_data.get('anchor_uid', '')).strip()}:{str(payload_data.get('direction', '')).strip()}:{str(payload_data.get('relation_zone', '')).strip()}:{str(payload_data.get('relation_slot', '')).strip()}:{target_key}"
	return {
		'message_id': generate_message_id(),
		'sender_uid': str(sender_uid or '').strip(),
		'carete_at': now_text,
		'recv_uids': receiver_uids,
		'read_uids': [],
		'approval_groups': approval_groups,
		'biz_key': biz_key,
		'message_type': 'add_org_member',
		'message_status': 'approval',
		'executed_status': False,
		'executed_at': '',
		'payload': payload_data,
	}


def add_org_relation_member(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = ensure_existing_user_uid(current_uid)
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid') or request_data.get('from_uid'))
	direction = str(request_data.get('direction', '')).strip().lower()
	relation_zone = str(request_data.get('relation_zone', direction or 'parent')).strip().lower() or 'parent'
	relation_slot = str(request_data.get('relation_slot', 'parent')).strip().lower() or 'parent'
	add_user_status = str(request_data.get('add_user_status', '')).strip().lower() or 'created'
	add_user_uid = str(request_data.get('add_user_uid', '')).strip()
	tmp_user_data = request_data.get('tmp_user_data', {}) if isinstance(request_data.get('tmp_user_data'), dict) else {}
	if not safe_current_uid or not safe_org_id or not anchor_uid:
		return {'success': False, 'message': '缺少组织或锚点成员', 'data': {}}
	if direction not in {'parent', 'child'}:
		return {'success': False, 'message': '关系方向仅支持 parent 或 child', 'data': {}}
	if relation_zone not in {'parent', 'child'} or relation_slot not in {'parent', 'child'}:
		return {'success': False, 'message': '组织关系添加位置无效', 'data': {}}
	if not ((relation_zone == 'parent' and relation_slot in {'parent', 'child'}) or (relation_zone == 'child' and relation_slot == 'child')):
		return {'success': False, 'message': '当前添加位置不受支持', 'data': {}}
	if not is_org_manager(safe_current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以添加组织关系成员', 'data': {}}
	if not is_org_member(anchor_uid, safe_org_id):
		return {'success': False, 'message': '当前锚点成员尚未加入组织', 'data': {}}
	if add_user_status == 'tmp':
		try:
			tmp_gender = int(tmp_user_data.get('gender', tmp_user_data.get('gender_index', 0)) or 0)
		except Exception:
			tmp_gender = 0
		try:
			tmp_gender_index = int(tmp_user_data.get('gender_index', tmp_user_data.get('gender', 0)) or 0)
		except Exception:
			tmp_gender_index = 0
		normalized_tmp_user_data = {
			'username': str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip(),
			'nickname': str(tmp_user_data.get('nickname', '') or tmp_user_data.get('username', '')).strip(),
			'birthday': str(tmp_user_data.get('birthday', '')).strip(),
			'gender': tmp_gender,
			'gender_index': tmp_gender_index,
		}
		if not normalized_tmp_user_data.get('username'):
			return {'success': False, 'message': '请输入临时用户名称', 'data': {}}
		text_audit_result = audit_text_fields_before_save(safe_current_uid, 'add_org_relation_member', {
			'username': normalized_tmp_user_data.get('username', ''),
			'nickname': normalized_tmp_user_data.get('nickname', ''),
		})
		if not text_audit_result.get('success'):
			return {'success': False, 'message': text_audit_result.get('message', '内容审核未通过'), 'data': text_audit_result.get('data', {})}
		tmp_user_data = normalized_tmp_user_data
	else:
		add_user_uid = ensure_existing_user_uid(add_user_uid)
		if not add_user_uid:
			return {'success': False, 'message': '被添加成员不存在', 'data': {}}
		if add_user_uid == anchor_uid:
			return {'success': False, 'message': '不能将当前用户添加为自己的上下级', 'data': {}}
	payload_data = {
		'org_id': safe_org_id,
		'anchor_uid': anchor_uid,
		'from_uid': anchor_uid,
		'direction': direction,
		'relation_zone': relation_zone,
		'relation_slot': relation_slot,
		'add_user_status': add_user_status,
		'add_user_uid': add_user_uid,
		'tmp_user_data': tmp_user_data,
		'operator_uid': safe_current_uid,
	}
	existing_add_user_uid = str(payload_data.get('add_user_uid', '')).strip()
	existing_message = db_operator.find_one('messages', {
		'biz_key': build_add_org_relation_member_message(safe_current_uid, payload_data).get('biz_key', ''),
		'executed_status': False,
	}).get('data') or {}
	if existing_message:
		return {'success': False, 'message': '已存在待处理的组织关系添加申请', 'data': {}}
	message_document = build_add_org_relation_member_message(safe_current_uid, payload_data)
	insert_result = db_operator.insert_one('messages', message_document)
	if not insert_result.get('success'):
		return {'success': False, 'message': '发送组织关系添加申请失败', 'data': {}}
	return {'success': True, 'message': '已发送组织关系添加申请', 'data': {'message_id': message_document.get('message_id', ''), 'target_uid': existing_add_user_uid}}


def apply_add_org_relation_member_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
	if not approved:
		return {'success': True, 'message': '添加组织关系成员申请已拒绝', 'data': {}}
	payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
	operator_uid = str(payload.get('operator_uid', '') or message_document.get('sender_uid', '')).strip()
	return execute_add_org_relation_member(operator_uid, payload)


def build_delete_org_relation_member_approval_groups(payload_data: Dict[str, Any]) -> List[Dict[str, Any]]:
	safe_org_id = normalize_org_id(payload_data.get('org_id'))
	manager_uids = get_org_manager_uids(safe_org_id)
	approval_groups = []
	if manager_uids:
		approval_groups.append({
			'approval_mode': 'any_one',
			'approver_uids': manager_uids,
			'group_name': '组织管理员审批',
			'approver_decisions': [],
			'approver_status': 'pending',
		})
	target_uid = ensure_existing_user_uid(payload_data.get('delete_uid') or payload_data.get('target_uid'))
	if target_uid:
		target_userinfo = get_userinfo_by_uid(target_uid)
		target_manager_uids = [str(item or '').strip() for item in (target_userinfo.get('manage_uids') or []) if str(item or '').strip()] if isinstance(target_userinfo, dict) else []
		if target_manager_uids:
			approval_groups.append({
				'approval_mode': 'any_one',
				'approver_uids': target_manager_uids,
				'group_name': '被删除成员管理员确认',
				'approver_decisions': [],
				'approver_status': 'pending',
			})
	if approval_groups:
		return approval_groups
	operator_uid = str(payload_data.get('operator_uid', '') or payload_data.get('from_uid', '')).strip()
	return [{
		'approval_mode': 'any_one',
		'approver_uids': [operator_uid] if operator_uid else [],
		'group_name': '删除组织关系审批',
		'approver_decisions': [],
		'approver_status': 'pending',
	}]


def build_delete_org_relation_member_message(sender_uid: str, payload_data: Dict[str, Any]) -> Dict[str, Any]:
	now_text = format_time_text()
	approval_groups = build_delete_org_relation_member_approval_groups(payload_data)
	receiver_uids: List[str] = []
	for group_item in approval_groups:
		receiver_uids.extend(normalize_uid_list(group_item.get('approver_uids', [])))
	receiver_uids = list(dict.fromkeys(receiver_uids))
	biz_key = f"del_org_member:{str(payload_data.get('org_id', '')).strip()}:{str(payload_data.get('anchor_uid', '')).strip()}:{str(payload_data.get('direction', '')).strip()}:{str(payload_data.get('delete_uid', '')).strip()}:{str(payload_data.get('role', '')).strip()}"
	return {
		'message_id': generate_message_id(),
		'sender_uid': str(sender_uid or '').strip(),
		'carete_at': now_text,
		'recv_uids': receiver_uids,
		'read_uids': [],
		'approval_groups': approval_groups,
		'biz_key': biz_key,
		'message_type': 'del_org_member',
		'message_status': 'approval',
		'executed_status': False,
		'executed_at': '',
		'payload': payload_data,
	}


def validate_org_relation_member_can_delete(org_id: str, target_uid: str, layer_id: str = '') -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	safe_target_uid = ensure_existing_user_uid(target_uid)
	safe_layer_id = str(layer_id or '').strip()
	if not safe_org_id or not safe_target_uid:
		return {'success': False, 'message': '缺少组织或目标成员', 'data': {}}
	relation_document = get_org_user_relation_document(safe_org_id, safe_target_uid)
	if not relation_document:
		return {'success': False, 'message': '目标成员组织索引不存在', 'data': {}}
	parent_layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids'))
	child_layer_ids = normalize_uid_list(relation_document.get('child_layer_ids'))
	if safe_layer_id:
		if safe_layer_id not in parent_layer_ids and safe_layer_id not in child_layer_ids:
			return {'success': False, 'message': '目标成员不在当前关系层中', 'data': {}}
	if parent_layer_ids and child_layer_ids:
		return {'success': False, 'message': '该成员处于组织关系链中间节点，暂不支持删除，请先处理其上下级关系', 'data': {'parent_layer_ids': parent_layer_ids, 'child_layer_ids': child_layer_ids}}
	return {'success': True, 'message': '允许删除组织关系成员', 'data': {'parent_layer_ids': parent_layer_ids, 'child_layer_ids': child_layer_ids}}


def send_delete_org_relation_member(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = ensure_existing_user_uid(current_uid)
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid') or request_data.get('from_uid'))
	delete_uid = ensure_existing_user_uid(request_data.get('delete_uid') or request_data.get('target_uid'))
	layer_id = str(request_data.get('layer_id', '')).strip()
	direction = str(request_data.get('direction', '')).strip().lower()
	role = str(request_data.get('role', '')).strip().lower()
	if not safe_current_uid or not safe_org_id or not anchor_uid or not delete_uid:
		return {'success': False, 'message': '缺少组织、锚点成员或被删除成员', 'data': {}}
	if direction not in {'parent', 'child'}:
		return {'success': False, 'message': '关系方向仅支持 parent 或 child', 'data': {}}
	if role not in {'parent', 'child'}:
		return {'success': False, 'message': '成员角色仅支持 parent 或 child', 'data': {}}
	if not is_org_manager(safe_current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以删除组织关系成员', 'data': {}}
	if delete_uid == anchor_uid:
		return {'success': False, 'message': '不能删除当前锚点成员', 'data': {}}
	layer_document = (db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {}) if layer_id else get_org_direction_layer(safe_org_id, anchor_uid, direction)
	if not layer_document:
		return {'success': False, 'message': '未找到对应组织层', 'data': {}}
	validate_delete_result = validate_org_relation_member_can_delete(safe_org_id, delete_uid, str(layer_document.get('layer_id', '')).strip())
	if not validate_delete_result.get('success'):
		return validate_delete_result
	payload_data = {
		'org_id': safe_org_id,
		'anchor_uid': anchor_uid,
		'from_uid': anchor_uid,
		'layer_id': str(layer_document.get('layer_id', '')).strip(),
		'delete_uid': delete_uid,
		'target_uid': delete_uid,
		'direction': direction,
		'role': role,
		'operator_uid': safe_current_uid,
	}
	message_document = build_delete_org_relation_member_message(safe_current_uid, payload_data)
	existing_message = db_operator.find_one('messages', {'biz_key': message_document.get('biz_key', ''), 'executed_status': False}).get('data') or {}
	if existing_message:
		return {'success': False, 'message': '已存在待处理的删除组织关系申请', 'data': {}}
	insert_result = db_operator.insert_one('messages', message_document)
	if not insert_result.get('success'):
		return {'success': False, 'message': '发送删除组织关系申请失败', 'data': {}}
	return {'success': True, 'message': '已发送删除组织关系申请', 'data': {'message_id': message_document.get('message_id', ''), 'target_uid': delete_uid}}


def execute_delete_org_relation_member(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = ensure_existing_user_uid(current_uid)
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid') or request_data.get('from_uid'))
	delete_uid = ensure_existing_user_uid(request_data.get('delete_uid') or request_data.get('target_uid'))
	layer_id = str(request_data.get('layer_id', '')).strip()
	direction = str(request_data.get('direction', '')).strip().lower()
	role = str(request_data.get('role', '')).strip().lower()
	if not safe_current_uid or not safe_org_id or not anchor_uid or not delete_uid:
		return {'success': False, 'message': '缺少组织、锚点成员或被删除成员', 'data': {}}
	if direction not in {'parent', 'child'} or role not in {'parent', 'child'}:
		return {'success': False, 'message': '删除组织关系参数无效', 'data': {}}
	if not is_org_manager(safe_current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以删除组织关系成员', 'data': {}}
	layer_document = (db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {}) if layer_id else get_org_direction_layer(safe_org_id, anchor_uid, direction)
	if not layer_document:
		return {'success': False, 'message': '未找到对应组织层', 'data': {}}
	validate_delete_result = validate_org_relation_member_can_delete(safe_org_id, delete_uid, str(layer_document.get('layer_id', '')).strip())
	if not validate_delete_result.get('success'):
		return validate_delete_result
	next_parent_uids_list = normalize_uid_list(layer_document.get('parent_uids_list'))
	next_child_uids_list = normalize_uid_list(layer_document.get('child_uids_list'))
	if role == 'parent':
		next_parent_uids_list = [item for item in next_parent_uids_list if item != delete_uid]
	else:
		next_child_uids_list = [item for item in next_child_uids_list if item != delete_uid]
	now_text = format_time_text()
	layer_id = str(layer_document.get('layer_id', '')).strip()
	remaining_uid_list = list(dict.fromkeys(next_parent_uids_list + next_child_uids_list))
	should_delete_layer = len(remaining_uid_list) <= 1
	transaction_list = []
	if should_delete_layer:
		transaction_list.append({
			'collection': 'org_layer',
			'operation': 'delete_one',
			'query': {'org_id': safe_org_id, 'layer_id': layer_id},
		})
	else:
		transaction_list.append({
			'collection': 'org_layer',
			'operation': 'update_one',
			'query': {'org_id': safe_org_id, 'layer_id': layer_id},
			'update_data': {'parent_uids_list': next_parent_uids_list, 'child_uids_list': next_child_uids_list, 'updated_at': now_text},
			'upsert': False,
			'use_set': True,
		})
	relation_update_operations = build_org_relation_layer_update_operations(
		safe_org_id,
		layer_document,
		should_delete_layer and [] or next_parent_uids_list,
		should_delete_layer and [] or next_child_uids_list,
		now_text,
	)
	transaction_list.extend([
		item for item in relation_update_operations
		if not (
			str(item.get('collection', '')).strip() == 'org_uid_collation_layer'
			and str(item.get('operation', '')).strip() == 'update_one'
			and str((item.get('query') or {}).get('org_id', '')).strip() == safe_org_id
			and str((item.get('query') or {}).get('uid', '')).strip() == delete_uid
		)
	])
	transaction_list.append({
		'collection': 'org_uid_collation_layer',
		'operation': 'delete_one',
		'query': {'org_id': safe_org_id, 'uid': delete_uid},
	})
	transaction_result = db_operator.transaction_operation(transaction_list)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '删除组织关系成员失败'), 'data': {}}
	next_layer_document = {} if should_delete_layer else (db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {})
	return {
		'success': True,
		'message': '删除组织关系成员成功',
		'data': {
			'layer': build_org_relation_layer_response(next_layer_document),
			'deleted_layer': should_delete_layer,
			'delete_uid': delete_uid,
			'frontend_action': {'type': 'refresh_organization_tree', 'org_id': safe_org_id, 'anchor_uid': anchor_uid, 'direction': direction},
		}
	}


def apply_delete_org_relation_member_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
	if not approved:
		return {'success': True, 'message': '删除组织关系成员申请已拒绝', 'data': {}}
	payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
	operator_uid = str(payload.get('operator_uid', '') or message_document.get('sender_uid', '')).strip()
	return execute_delete_org_relation_member(operator_uid, payload)


def build_empty_org_relation_layer_response(org_id: str, anchor_uid: str, direction: str) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	safe_anchor_uid = str(anchor_uid or '').strip()
	safe_direction = str(direction or 'parent').strip().lower() or 'parent'
	parent_uids_list: List[str] = []
	child_uids_list: List[str] = []
	if safe_direction == 'parent':
		child_uids_list = append_unique_uid(child_uids_list, safe_anchor_uid)
	else:
		parent_uids_list = append_unique_uid(parent_uids_list, safe_anchor_uid)
	return build_org_relation_layer_response({
		'layer_id': '',
		'org_id': safe_org_id,
		'parent_uids_list': parent_uids_list,
		'child_uids_list': child_uids_list,
		'created_at': '',
		'updated_at': '',
	})


def get_org_relation_layers(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid'))
	direction = str(request_data.get('direction', 'parent')).strip().lower() or 'parent'
	if not safe_org_id or not anchor_uid:
		return {'success': False, 'message': '缺少组织或锚点成员', 'data': {}}
	if direction not in {'parent', 'child'}:
		return {'success': False, 'message': '不支持的组织层方向', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以管理组织层', 'data': {}}
	relation_document = get_org_user_relation_document(safe_org_id, anchor_uid)
	if not relation_document:
		return {'success': True, 'message': '获取组织层成功', 'data': {'list': [build_empty_org_relation_layer_response(safe_org_id, anchor_uid, direction)]}}
	layer_id_list = normalize_uid_list(relation_document.get('parent_layer_ids' if direction == 'parent' else 'child_layer_ids'))
	if not layer_id_list:
		return {'success': True, 'message': '获取组织层成功', 'data': {'list': [build_empty_org_relation_layer_response(safe_org_id, anchor_uid, direction)]}}
	layer_map = get_org_relation_layer_map(safe_org_id, layer_id_list)
	list_data = [build_org_relation_layer_response(layer_map[layer_id]) for layer_id in layer_id_list if layer_map.get(layer_id)]
	if not list_data:
		list_data = [build_empty_org_relation_layer_response(safe_org_id, anchor_uid, direction)]
	return {'success': True, 'message': '获取组织层成功', 'data': {'list': list_data}}


def build_org_relation_layer_update_operations(org_id: str, old_layer_document: Dict[str, Any], next_parent_uids_list: List[str], next_child_uids_list: List[str], now_text: str) -> List[Dict[str, Any]]:
	transaction_list = []
	old_parent_uid_set = set(normalize_uid_list(old_layer_document.get('parent_uids_list')))
	old_child_uid_set = set(normalize_uid_list(old_layer_document.get('child_uids_list')))
	next_parent_uid_set = set(normalize_uid_list(next_parent_uids_list))
	next_child_uid_set = set(normalize_uid_list(next_child_uids_list))
	affected_uid_list = list(dict.fromkeys(list(old_parent_uid_set) + list(old_child_uid_set) + list(next_parent_uid_set) + list(next_child_uid_set)))
	for uid in affected_uid_list:
		ensure_org_user_relation_document(org_id, uid)
	relation_map = get_org_user_relation_map(org_id, affected_uid_list)
	layer_id = str(old_layer_document.get('layer_id', '')).strip()
	for uid in affected_uid_list:
		relation_document = relation_map.get(uid, {})
		parent_layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids'))
		child_layer_ids = normalize_uid_list(relation_document.get('child_layer_ids'))
		if uid in next_parent_uid_set:
			child_layer_ids = append_unique_uid(child_layer_ids, layer_id)
		else:
			child_layer_ids = [item for item in child_layer_ids if item != layer_id]
		if uid in next_child_uid_set:
			parent_layer_ids = append_unique_uid(parent_layer_ids, layer_id)
		else:
			parent_layer_ids = [item for item in parent_layer_ids if item != layer_id]
		transaction_list.append({
			'collection': 'org_uid_collation_layer',
			'operation': 'update_one',
			'query': {'org_id': org_id, 'uid': uid},
			'update_data': {'parent_layer_ids': parent_layer_ids, 'child_layer_ids': child_layer_ids, 'updated_at': now_text},
			'upsert': False,
			'use_set': True,
		})
	return transaction_list


def edit_org_relation_layer(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	layer_id = str(request_data.get('layer_id', '')).strip()
	if not safe_org_id or not layer_id:
		return {'success': False, 'message': '缺少组织层编号', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以编辑组织层', 'data': {}}
	layer_document = db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {}
	if not layer_document:
		return {'success': False, 'message': '组织层不存在', 'data': {}}
	parent_validate_result = validate_org_layer_member_uids(safe_org_id, normalize_uid_list(request_data.get('parent_uids_list')))
	if not parent_validate_result.get('success'):
		return parent_validate_result
	child_validate_result = validate_org_layer_member_uids(safe_org_id, normalize_uid_list(request_data.get('child_uids_list')))
	if not child_validate_result.get('success'):
		return child_validate_result
	next_parent_uids_list = parent_validate_result['data']['uid_list']
	next_child_uids_list = child_validate_result['data']['uid_list']
	now_text = format_time_text()
	transaction_list = [{
		'collection': 'org_layer',
		'operation': 'update_one',
		'query': {'org_id': safe_org_id, 'layer_id': layer_id},
		'update_data': {'parent_uids_list': next_parent_uids_list, 'child_uids_list': next_child_uids_list, 'updated_at': now_text},
		'upsert': False,
		'use_set': True,
	}]
	transaction_list.extend(build_org_relation_layer_update_operations(safe_org_id, layer_document, next_parent_uids_list, next_child_uids_list, now_text))
	transaction_result = db_operator.transaction_operation(transaction_list)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '编辑组织层失败'), 'data': {}}
	next_layer_document = db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {}
	return {'success': True, 'message': '编辑组织层成功', 'data': {'layer': build_org_relation_layer_response(next_layer_document)}}


def delete_org_relation_layer(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	layer_id = str(request_data.get('layer_id', '')).strip()
	if not safe_org_id or not layer_id:
		return {'success': False, 'message': '缺少组织层编号', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以删除组织层', 'data': {}}
	layer_document = db_operator.find_one('org_layer', {'org_id': safe_org_id, 'layer_id': layer_id}).get('data') or {}
	if not layer_document:
		return {'success': False, 'message': '组织层不存在', 'data': {}}
	now_text = format_time_text()
	transaction_list = [{
		'collection': 'org_layer',
		'operation': 'delete_one',
		'query': {'org_id': safe_org_id, 'layer_id': layer_id},
	}]
	transaction_list.extend(build_org_relation_layer_update_operations(safe_org_id, layer_document, [], [], now_text))
	transaction_result = db_operator.transaction_operation(transaction_list)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '删除组织层失败'), 'data': {}}
	return {'success': True, 'message': '删除组织层成功', 'data': {'layer_id': layer_id}}


def build_org_user_node_response(org_id: str, uid: str, relation_map: Dict[str, Dict[str, Any]], layer_map: Dict[str, Dict[str, Any]], parent_uid: str = '', current_uid: str = '') -> Dict[str, Any]:
	safe_uid = str(uid or '').strip()
	relation_document = relation_map.get(safe_uid, {})
	parent_uid_list = collect_org_parent_uids(relation_document, layer_map)
	child_uid_list = collect_org_child_uids(relation_document, layer_map)
	safe_current_uid = str(current_uid or '').strip()
	can_manage_member = bool(safe_current_uid and (safe_current_uid == safe_uid or can_manage_target_user(safe_current_uid, safe_uid)))
	safe_tag = str(relation_document.get('tag', '')).strip()
	privacy_setting = normalize_org_member_privacy_setting(relation_document.get('privacy_setting', {}))
	return {
		'node_id': safe_uid,
		'org_id': str(org_id or '').strip(),
		'parent_node_id': str(parent_uid or '').strip() or (parent_uid_list[0] if parent_uid_list else ''),
		'node_name': '组织成员',
		'node_type': 'organization_member',
		'member_uid': safe_uid,
		'tag': safe_tag,
		'appellation': safe_tag or '成员',
		'member_role_title': safe_tag or '成员',
		'privacy_setting': privacy_setting,
		'can_manage_member': can_manage_member,
		'children_count': len(child_uid_list),
		'has_parent_branch': bool(parent_uid_list),
		'has_child_branch': bool(child_uid_list),
	}


def build_org_user_children_tree(org_id: str, uid: str, relation_map: Dict[str, Dict[str, Any]], layer_map: Dict[str, Dict[str, Any]], parent_uid: str = '', visited_uid_set: set = None, current_uid: str = '') -> Dict[str, Any]:
	visited_uid_set = visited_uid_set or set()
	safe_uid = str(uid or '').strip()
	if not safe_uid or safe_uid in visited_uid_set:
		return {}
	visited_uid_set.add(safe_uid)
	node_data = build_org_user_node_response(org_id, safe_uid, relation_map, layer_map, parent_uid, current_uid)
	child_uid_list = collect_org_child_uids(relation_map.get(safe_uid, {}), layer_map)
	child_list = []
	for child_uid in child_uid_list:
		child_tree = build_org_user_children_tree(org_id, child_uid, relation_map, layer_map, safe_uid, visited_uid_set, current_uid)
		if child_tree:
			child_list.append(child_tree)
	return {**node_data, 'children': child_list}


def normalize_org_profile_edit_payload(request_data: Dict[str, Any]) -> Dict[str, Any]:
	org_name = str(request_data.get('org_name', '')).strip()
	avatar = str(request_data.get('avatar', '')).strip()
	tag_options = []
	for item in (request_data.get('tag_options') or []):
		safe_text = str(item or '').strip()
		if safe_text and safe_text not in tag_options:
			tag_options.append(safe_text)
	label_list = []
	for item in (request_data.get('label') or []):
		safe_text = str(item or '').strip()
		if safe_text and safe_text not in label_list:
			label_list.append(safe_text)
	is_dissolved = bool(request_data.get('is_dissolved', False)) if 'is_dissolved' in request_data else False
	dissolved_at = str(request_data.get('dissolved_at', '')).strip() if 'dissolved_at' in request_data else ''
	if not org_name and not avatar and 'introduction' not in request_data and 'label' not in request_data and 'establishday' not in request_data and 'tag_options' not in request_data and 'is_dissolved' not in request_data and 'dissolved_at' not in request_data:
		return {'success': False, 'message': '缺少要修改的组织信息', 'data': {}}
	if 'is_dissolved' in request_data and is_dissolved and not dissolved_at:
		return {'success': False, 'message': '已解散组织必须填写解散时间', 'data': {}}
	return {
		'success': True,
		'message': '组织编辑信息校验通过',
		'data': dict(
			([('org_name', org_name)] if 'org_name' in request_data else [])
			+ ([('avatar', avatar)] if 'avatar' in request_data else [])
			+ ([('introduction', str(request_data.get('introduction', '')).strip())] if 'introduction' in request_data else [])
			+ ([('label', label_list)] if 'label' in request_data else [])
			+ ([('establishday', str(request_data.get('establishday', '')).strip())] if 'establishday' in request_data else [])
			+ ([('is_dissolved', is_dissolved)] if 'is_dissolved' in request_data else [])
			+ ([('dissolved_at', dissolved_at if is_dissolved else '')] if 'is_dissolved' in request_data or 'dissolved_at' in request_data else [])
			+ ([('tag_options', tag_options)] if 'tag_options' in request_data else [])
		),
	}


def edit_org_member_tag(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('uid')) or str(request_data.get('uid', '')).strip()
	next_tag = str(request_data.get('tag', '') or '').strip()
	if not safe_org_id or not target_uid:
		return {'success': False, 'message': '缺少组织或成员编号', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以设置成员标签', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	relation_document = get_org_user_relation_document(safe_org_id, target_uid)
	if not relation_document:
		return {'success': False, 'message': '组织成员不存在', 'data': {}}
	allowed_tag_list = [str(item or '').strip() for item in (org_profile.get('tag_options') or []) if str(item or '').strip()]
	if next_tag and next_tag not in allowed_tag_list:
		return {'success': False, 'message': '所选标签不在组织标签列表中', 'data': {}}
	update_result = db_operator.update_one('org_uid_collation_layer', {'org_id': safe_org_id, 'uid': target_uid}, {
		'tag': next_tag,
		'updated_at': format_time_text(),
	}, upsert=False, use_set=True)
	if not update_result.get('success'):
		return {'success': False, 'message': '设置成员标签失败', 'data': {}}
	return {'success': True, 'message': '设置成员标签成功', 'data': {'org_id': safe_org_id, 'uid': target_uid, 'tag': next_tag}}


def get_org_member_privacy_setting(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('uid')) or str(request_data.get('uid', '')).strip()
	if not safe_org_id or not target_uid:
		return {'success': False, 'message': '缺少组织或成员编号', 'data': {}}
	if target_uid != current_uid and not can_manage_target_user(current_uid, target_uid):
		return {'success': False, 'message': '没有修改该成员隐私设置的权限', 'data': {}}
	relation_document = get_org_user_relation_document(safe_org_id, target_uid)
	if not relation_document:
		return {'success': False, 'message': '组织成员不存在', 'data': {}}
	privacy_setting = normalize_org_member_privacy_setting(relation_document.get('privacy_setting', {}))
	return {'success': True, 'message': '获取成员隐私设置成功', 'data': {'org_id': safe_org_id, 'uid': target_uid, 'privacy_setting': privacy_setting}}


def edit_org_member_privacy_setting(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('uid')) or str(request_data.get('uid', '')).strip()
	if not safe_org_id or not target_uid:
		return {'success': False, 'message': '缺少组织或成员编号', 'data': {}}
	if target_uid != current_uid and not can_manage_target_user(current_uid, target_uid):
		return {'success': False, 'message': '没有修改该成员隐私设置的权限', 'data': {}}
	relation_document = get_org_user_relation_document(safe_org_id, target_uid)
	if not relation_document:
		return {'success': False, 'message': '组织成员不存在', 'data': {}}
	privacy_setting = normalize_org_member_privacy_setting(request_data.get('privacy_setting', {}))
	update_result = db_operator.update_one('org_uid_collation_layer', {'org_id': safe_org_id, 'uid': target_uid}, {
		'privacy_setting': privacy_setting,
		'updated_at': format_time_text(),
	}, upsert=False, use_set=True)
	if not update_result.get('success'):
		return {'success': False, 'message': '修改成员隐私设置失败', 'data': {}}
	return {'success': True, 'message': '修改成员隐私设置成功', 'data': {'org_id': safe_org_id, 'uid': target_uid, 'privacy_setting': privacy_setting}}


def refresh_org_member_count(org_id: Any) -> int:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return 0
	result = db_operator.find_many('org_uid_collation_layer', {'org_id': safe_org_id}, limit=10000)
	member_count = len(result.get('data') or []) if result.get('success') else 0
	db_operator.update_one('org_profile', {'org_id': safe_org_id}, {'member_count': member_count, 'updated_at': format_time_text()}, upsert=False, use_set=True)
	return member_count


def refresh_org_favorite_count(org_id: Any) -> int:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return 0
	result = db_operator.find_many('org_favorite', {'org_id': safe_org_id}, limit=10000)
	favorite_count = len(result.get('data') or []) if result.get('success') else 0
	db_operator.update_one('org_profile', {'org_id': safe_org_id}, {'favorite_count': favorite_count, 'updated_at': format_time_text()}, upsert=False, use_set=True)
	return favorite_count


def create_org(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = ensure_existing_user_uid(current_uid)
	if not safe_current_uid:
		return {'success': False, 'message': '当前用户不存在', 'data': {}}
	normalized_result = normalize_org_profile_payload(request_data)
	if not normalized_result['success']:
		return normalized_result
	existing_org = db_operator.find_one('org_profile', {
		'org_name': normalized_result['data'].get('org_name', ''),
		'status': 'active',
	}).get('data') or {}
	if existing_org:
		return {'success': False, 'message': '组织名称已存在，请更换后再试', 'data': {}}
	text_audit_result = audit_text_fields_before_save(safe_current_uid, 'create_org', {
		'org_name': normalized_result['data'].get('org_name', ''),
		'introduction': normalized_result['data'].get('introduction', ''),
		'label': ' '.join(normalized_result['data'].get('label', [])),
		'tag_options': ' '.join(normalized_result['data'].get('tag_options', [])),
	})
	if not text_audit_result.get('success'):
		return {'success': False, 'message': text_audit_result.get('message', '内容审核未通过'), 'data': text_audit_result.get('data', {})}
	initial_user_result = resolve_org_initial_user(safe_current_uid, request_data)
	if not initial_user_result.get('success'):
		return initial_user_result
	initial_uid = str(initial_user_result['data'].get('uid', '')).strip()
	now_text = format_time_text()
	org_id = generate_org_id()
	org_profile = {
		'org_id': org_id,
		'org_name': normalized_result['data']['org_name'],
		'avatar': normalized_result['data']['avatar'],
		'introduction': normalized_result['data']['introduction'],
		'label': normalized_result['data'].get('label', []),
		'created_uid': safe_current_uid,
		'manage_uids': [safe_current_uid],
		'root_node_id': initial_uid,
		'org_mode': 'single_parent_multi_child',
		'status': 'active',
		'establishday': normalized_result['data']['establishday'],
		'is_dissolved': bool(normalized_result['data'].get('is_dissolved', False)),
		'dissolved_at': str(normalized_result['data'].get('dissolved_at', '')).strip(),
		'tag_options': normalized_result['data']['tag_options'],
		'member_count': 1,
		'favorite_count': 0,
		'created_at': now_text,
		'updated_at': now_text,
	}
	transaction_list = [
		{'collection': 'org_profile', 'operation': 'insert_one', 'document': org_profile},
		{'collection': 'org_uid_collation_layer', 'operation': 'insert_one', 'document': create_org_user_relation_document(org_id, initial_uid)},
		{'collection': 'career_timeline', 'operation': 'insert_one', 'document': {'uid': org_id, 'of_id': org_id, 'of_type': 'organization', 'event_list': []}},
	]
	transaction_result = db_operator.transaction_operation(transaction_list)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '创建组织失败'), 'data': {}}
	return {'success': True, 'message': '创建组织成功', 'data': {'org_id': org_id, 'org_profile': build_org_profile_response(org_profile, safe_current_uid), 'root_node_id': initial_uid, 'created_tmp_user': initial_user_result['data'].get('created_tmp_user', {})}}


def get_my_org_list(current_uid: str) -> Dict[str, Any]:
	safe_current_uid = str(current_uid or '').strip()
	created_result = db_operator.find_many('org_profile', {'created_uid': safe_current_uid, 'status': 'active'}, sort=[('created_at', -1)], limit=500)
	relation_result = db_operator.find_many('org_uid_collation_layer', {'uid': safe_current_uid}, limit=500)
	if not created_result.get('success') or not relation_result.get('success'):
		return {'success': False, 'message': '查询我的组织失败', 'data': {}}
	org_id_list = []
	org_id_list.extend([str(item.get('org_id', '')).strip() for item in (created_result.get('data') or []) if str(item.get('org_id', '')).strip()])
	org_id_list.extend([str(item.get('org_id', '')).strip() for item in (relation_result.get('data') or []) if str(item.get('org_id', '')).strip()])
	org_id_list = list(dict.fromkeys(org_id_list))
	org_map = get_org_profile_map(org_id_list)
	list_data = []
	for org_id in org_id_list:
		org_profile = org_map.get(org_id, {})
		if not org_profile:
			continue
		is_creator = str(org_profile.get('created_uid', '')).strip() == safe_current_uid
		is_manager = safe_current_uid in [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
		list_data.append({
			**build_org_profile_response(org_profile, safe_current_uid),
			'role_title': '创建者' if is_creator else ('管理员' if is_manager else '成员'),
			'is_manager': is_manager,
			'joined_at': str(org_profile.get('created_at', '')).strip() if is_creator else '',
		})
	return {'success': True, 'message': '获取我的组织成功', 'data': {'list': list_data}}


def get_org_profile_map(org_id_list: List[str]) -> Dict[str, Dict[str, Any]]:
	safe_org_id_list = [normalize_org_id(item) for item in (org_id_list or []) if normalize_org_id(item)]
	if not safe_org_id_list:
		return {}
	result = db_operator.find_many('org_profile', {'org_id': {'$in': safe_org_id_list}, 'status': 'active'}, limit=len(safe_org_id_list))
	if not result.get('success'):
		return {}
	return {str(item.get('org_id', '')).strip(): item for item in (result.get('data') or []) if str(item.get('org_id', '')).strip()}


def get_my_favorite_org_list(current_uid: str) -> Dict[str, Any]:
	safe_current_uid = str(current_uid or '').strip()
	result = db_operator.find_many('org_favorite', {'uid': safe_current_uid}, sort=[('created_at', -1)], limit=500)
	if not result.get('success'):
		return {'success': False, 'message': '查询收藏组织失败', 'data': {}}
	org_id_list = [str(item.get('org_id', '')).strip() for item in (result.get('data') or []) if str(item.get('org_id', '')).strip()]
	org_map = get_org_profile_map(org_id_list)
	list_data = [{**build_org_profile_response(org_map[item], safe_current_uid), 'is_favorite': True} for item in org_id_list if org_map.get(item)]
	return {'success': True, 'message': '获取收藏组织成功', 'data': {'list': list_data}}


def search_org_list(current_uid: str, keyword: Any) -> Dict[str, Any]:
	safe_keyword = str(keyword or '').strip()
	if not safe_keyword:
		return {'success': True, 'message': '获取组织搜索结果成功', 'data': {'list': []}}
	query = {'status': 'active', '$or': [{'org_name': {'$regex': re_escape_keyword(safe_keyword), '$options': 'i'}}, {'org_id': {'$regex': re_escape_keyword(safe_keyword), '$options': 'i'}}]}
	result = db_operator.find_many('org_profile', query, sort=[('created_at', -1)], limit=50)
	if not result.get('success'):
		return {'success': False, 'message': '搜索组织失败', 'data': {}}
	favorite_result = db_operator.find_many('org_favorite', {'uid': str(current_uid or '').strip()}, limit=1000)
	favorite_org_id_set = set()
	if favorite_result.get('success'):
		favorite_org_id_set = {str(item.get('org_id', '')).strip() for item in (favorite_result.get('data') or []) if str(item.get('org_id', '')).strip()}
	list_data = [{
		**build_org_profile_response(item, current_uid),
		'is_favorite': str(item.get('org_id', '')).strip() in favorite_org_id_set,
	} for item in (result.get('data') or [])]
	return {'success': True, 'message': '获取组织搜索结果成功', 'data': {'list': list_data}}


def re_escape_keyword(keyword: str) -> str:
	import re
	return re.escape(str(keyword or '').strip())


def get_org_detail(current_uid: str, org_id: Any) -> Dict[str, Any]:
	org_profile = get_org_profile(org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	profile_data = build_org_profile_response(org_profile, current_uid)
	profile_data['is_favorite'] = bool(db_operator.find_one('org_favorite', {'org_id': profile_data['org_id'], 'uid': str(current_uid or '').strip()}).get('data'))
	timeline_document = db_operator.find_one('career_timeline', {'of_type': 'organization', 'of_id': profile_data['org_id']}).get('data') or {}
	event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
	return {'success': True, 'message': '获取组织详情成功', 'data': {'org_profile': profile_data, 'event_count': len(event_list)}}


def edit_org_info(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	if not safe_org_id:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以修改组织信息', 'data': {}}
	normalized_result = normalize_org_profile_edit_payload(request_data)
	if not normalized_result.get('success'):
		return normalized_result
	text_audit_result = audit_text_fields_before_save(current_uid, 'edit_org_info', {
		'org_name': normalized_result['data'].get('org_name', ''),
		'introduction': normalized_result['data'].get('introduction', ''),
		'label': ' '.join(normalized_result['data'].get('label', [])),
		'tag_options': ' '.join(normalized_result['data'].get('tag_options', [])),
	})
	if not text_audit_result.get('success'):
		return {'success': False, 'message': text_audit_result.get('message', '内容审核未通过'), 'data': text_audit_result.get('data', {})}
	update_data = {'updated_at': format_time_text()}
	if normalized_result['data'].get('org_name'):
		update_data['org_name'] = normalized_result['data']['org_name']
	if 'avatar' in normalized_result['data']:
		update_data['avatar'] = normalized_result['data']['avatar']
	if 'introduction' in normalized_result['data']:
		update_data['introduction'] = normalized_result['data']['introduction']
	if 'label' in normalized_result['data']:
		update_data['label'] = normalized_result['data']['label']
	if 'establishday' in normalized_result['data']:
		update_data['establishday'] = normalized_result['data']['establishday']
	if 'is_dissolved' in normalized_result['data']:
		update_data['is_dissolved'] = bool(normalized_result['data']['is_dissolved'])
	if 'dissolved_at' in normalized_result['data']:
		update_data['dissolved_at'] = str(normalized_result['data']['dissolved_at'] or '').strip()
	if 'tag_options' in normalized_result['data']:
		update_data['tag_options'] = normalized_result['data']['tag_options']
	update_result = db_operator.update_one('org_profile', {'org_id': safe_org_id, 'status': 'active'}, update_data, upsert=False, use_set=True)
	if not update_result.get('success'):
		return {'success': False, 'message': '修改组织信息失败', 'data': {}}
	next_org_profile = get_org_profile(safe_org_id)
	return {'success': True, 'message': '修改组织信息成功', 'data': {'org_profile': build_org_profile_response(next_org_profile, current_uid)}}


def toggle_org_favorite(current_uid: str, org_id: Any) -> Dict[str, Any]:
	safe_current_uid = str(current_uid or '').strip()
	safe_org_id = normalize_org_id(org_id)
	if not get_org_profile(safe_org_id):
		return {'success': False, 'message': '组织不存在', 'data': {}}
	existing_document = db_operator.find_one('org_favorite', {'org_id': safe_org_id, 'uid': safe_current_uid}).get('data') or {}
	if existing_document:
		delete_result = db_operator.delete_one('org_favorite', {'org_id': safe_org_id, 'uid': safe_current_uid})
		if not delete_result.get('success'):
			return {'success': False, 'message': '取消收藏失败', 'data': {}}
		favorite_count = refresh_org_favorite_count(safe_org_id)
		return {'success': True, 'message': '取消收藏成功', 'data': {'favorited': False, 'favorite_count': favorite_count}}
	insert_result = db_operator.insert_one('org_favorite', {'favorite_id': f'org_favorite_{generate_org_layer_id()}', 'org_id': safe_org_id, 'uid': safe_current_uid, 'created_at': format_time_text()})
	if not insert_result.get('success'):
		return {'success': False, 'message': '收藏组织失败', 'data': {}}
	favorite_count = refresh_org_favorite_count(safe_org_id)
	return {'success': True, 'message': '收藏组织成功', 'data': {'favorited': True, 'favorite_count': favorite_count}}


def delete_org(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_current_uid = str(current_uid or '').strip()
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	validate_result = validate_delete_org(safe_current_uid, safe_org_id)
	if not validate_result.get('success'):
		return validate_result
	event_result = db_operator.find_many('career_events', {'of_type': 'organization', 'of_id': safe_org_id}, limit=10000)
	if not event_result.get('success'):
		return {'success': False, 'message': '查询组织事件失败', 'data': {}}
	event_list = event_result.get('data') or []
	for event_document in event_list:
		cleanup_career_event_media(event_document.get('media_list', []), str(event_document.get('of_uid', '')).strip())
	avatar_upload_result = db_operator.find_many('upload_files', {'target_type': 'org_profile', 'of_uid': safe_org_id, 'biz_type': 'avatar'}, limit=100)
	avatar_upload_list = avatar_upload_result.get('data') or [] if avatar_upload_result.get('success') else []
	if avatar_upload_list:
		cleanup_upload_files_and_release_quota([str(item.get('upload_file_id', '')).strip() for item in avatar_upload_list if str(item.get('upload_file_id', '')).strip()])
	delete_operations = [
		{'collection': 'career_events', 'operation': 'delete_many', 'query': {'of_type': 'organization', 'of_id': safe_org_id}},
		{'collection': 'career_timeline', 'operation': 'delete_many', 'query': {'of_type': 'organization', 'of_id': safe_org_id}},
		{'collection': 'org_uid_collation_layer', 'operation': 'delete_many', 'query': {'org_id': safe_org_id}},
		{'collection': 'org_layer', 'operation': 'delete_many', 'query': {'org_id': safe_org_id}},
		{'collection': 'org_favorite', 'operation': 'delete_many', 'query': {'org_id': safe_org_id}},
		{'collection': 'org_profile', 'operation': 'delete_one', 'query': {'org_id': safe_org_id}},
	]
	transaction_result = db_operator.transaction_operation(delete_operations)
	if not transaction_result.get('success'):
		return {'success': False, 'message': transaction_result.get('message', '删除组织失败'), 'data': {}}
	return {'success': True, 'message': '删除组织成功', 'data': {'org_id': safe_org_id}}


def get_org_tree(current_uid: str, org_id: Any) -> Dict[str, Any]:
	return get_org_tree_branch(current_uid, {'org_id': org_id, 'mode': 'root'})


def get_org_tree_branch(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	mode = str(request_data.get('mode', 'root')).strip().lower() or 'root'
	target_node_id = ensure_existing_user_uid(request_data.get('node_id')) or str(request_data.get('node_id', '')).strip()
	target_member_uid = ensure_existing_user_uid(request_data.get('member_uid'))
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	all_relation_map = get_org_user_relation_map(safe_org_id)
	layer_map = get_org_relation_layer_map(safe_org_id, collect_org_related_layer_ids(all_relation_map))
	if not target_node_id and target_member_uid:
		target_node_id = target_member_uid
	if not target_node_id:
		target_node_id = str(org_profile.get('root_node_id', '') or org_profile.get('entry_uid', '')).strip() or str(current_uid or '').strip()
	if mode == 'root':
		focus_node = build_org_user_node_response(safe_org_id, target_node_id, all_relation_map, layer_map, '', current_uid)
		root_tree = [{**focus_node, 'children': []}] if focus_node.get('node_id') else []
		return {
			'success': True,
			'message': '获取组织结构成功',
			'data': {
				'org_profile': build_org_profile_response(org_profile, current_uid),
				'tree': root_tree,
				'focus_node': focus_node,
			}
		}
	if not target_node_id or not all_relation_map.get(target_node_id):
		return {'success': False, 'message': '目标用户不存在', 'data': {}}
	if mode == 'children':
		focus_tree = build_org_user_children_tree(safe_org_id, target_node_id, all_relation_map, layer_map, '', set(), current_uid)
		return {
			'success': True,
			'message': '获取节点下级成功',
			'data': {
				'org_profile': build_org_profile_response(org_profile, current_uid),
				'tree': [focus_tree] if focus_tree else [],
				'focus_node': build_org_user_node_response(safe_org_id, target_node_id, all_relation_map, layer_map, '', current_uid),
			}
		}
	if mode == 'parent_preview':
		relation_document = all_relation_map.get(target_node_id, {})
		parent_layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids'))
		if not parent_layer_ids:
			return {'success': False, 'message': '当前节点没有上级', 'data': {}}
		parent_tree_list = []
		parent_node = {}
		for layer_id in parent_layer_ids:
			layer_document = layer_map.get(layer_id, {})
			parent_uid_list = normalize_uid_list(layer_document.get('parent_uids_list'))
			child_uid_list = normalize_uid_list(layer_document.get('child_uids_list'))
			child_preview_list = [{**build_org_user_node_response(safe_org_id, child_uid, all_relation_map, layer_map, '', current_uid), 'children': []} for child_uid in child_uid_list if all_relation_map.get(child_uid)]
			if not parent_uid_list and child_preview_list:
				parent_tree_list.append({
					'node_id': f'placeholder_parent_{layer_id}',
					'member_uid': '',
					'isPlaceholder': True,
					'placeholderRole': 'parent',
					'children': child_preview_list,
				})
				continue
			for parent_uid in parent_uid_list:
				parent_node_data = build_org_user_node_response(safe_org_id, parent_uid, all_relation_map, layer_map, '', current_uid)
				if not parent_node and parent_uid:
					parent_node = parent_node_data
				if parent_node_data.get('node_id'):
					parent_tree_list.append({**parent_node_data, 'children': child_preview_list})
		return {
			'success': True,
			'message': '获取上级预览成功',
			'data': {
				'org_profile': build_org_profile_response(org_profile, current_uid),
				'tree': parent_tree_list,
				'focus_node': build_org_user_node_response(safe_org_id, target_node_id, all_relation_map, layer_map, '', current_uid),
				'parent_node': parent_node,
			}
		}
	return {'success': False, 'message': '不支持的组织树查询模式', 'data': {}}


def build_org_member_message(sender_uid: str, target_uid: str, org_profile: Dict[str, Any], node_id: str, role_title: str, join_source: str) -> Dict[str, Any]:
	now_text = format_time_text()
	manager_uids = get_org_manager_uids(org_profile.get('org_id'))
	if join_source == 'invite':
		recv_uids = [target_uid]
		approval_groups = [{
			'approval_mode': 'any_one',
			'approver_uids': [target_uid],
			'group_name': '组织加入邀请确认',
			'approver_decisions': [],
			'approver_status': 'pending',
		}]
		message_type = 'add_org_member_invite'
		biz_key = f'add_org_member_invite:{org_profile.get("org_id")}:{target_uid}'
	else:
		recv_uids = manager_uids
		approval_groups = [{
			'approval_mode': 'any_one',
			'approver_uids': manager_uids,
			'group_name': '组织加入审批',
			'approver_decisions': [],
			'approver_status': 'pending',
		}]
		message_type = 'add_org_member_apply'
		biz_key = f'add_org_member_apply:{org_profile.get("org_id")}:{target_uid}'
	return {
		'message_id': generate_message_id(),
		'sender_uid': str(sender_uid or '').strip(),
		'carete_at': now_text,
		'recv_uids': recv_uids,
		'read_uids': [],
		'approval_groups': approval_groups,
		'biz_key': biz_key,
		'message_type': message_type,
		'message_status': 'approval',
		'executed_status': False,
		'executed_at': '',
		'payload': {
			'org_id': str(org_profile.get('org_id', '')).strip(),
			'org_name': str(org_profile.get('org_name', '')).strip(),
			'node_id': str(node_id or '').strip() or str(org_profile.get('root_node_id', '') or org_profile.get('entry_uid', '')).strip(),
			'target_uid': str(target_uid or '').strip(),
			'target_role_title': str(role_title or '').strip(),
			'join_source': join_source,
			'operator_uid': str(sender_uid or '').strip(),
		}
	}


def send_org_invite(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('target_uid'))
	role_title = str(request_data.get('role_title', '')).strip() or '成员'
	node_id = str(request_data.get('node_id', '')).strip()
	if not safe_org_id or not target_uid:
		return {'success': False, 'message': '缺少组织或目标成员', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以邀请成员', 'data': {}}
	if is_org_member(target_uid, safe_org_id):
		return {'success': False, 'message': '该用户已是组织成员', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	existing_message = db_operator.find_one('messages', {'biz_key': f'add_org_member_invite:{safe_org_id}:{target_uid}', 'executed_status': False}).get('data') or {}
	if existing_message:
		return {'success': False, 'message': '已存在待处理邀请', 'data': {}}
	message_document = build_org_member_message(current_uid, target_uid, org_profile, node_id, role_title, 'invite')
	insert_result = db_operator.insert_one('messages', message_document)
	if not insert_result.get('success'):
		return {'success': False, 'message': '发送邀请失败', 'data': {}}
	return {'success': True, 'message': '发送邀请成功', 'data': {'message_id': message_document['message_id']}}


def send_org_join_apply(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	role_title = str(request_data.get('role_title', '')).strip() or '成员'
	node_id = str(request_data.get('node_id', '')).strip()
	if not safe_org_id:
		return {'success': False, 'message': '缺少组织编号', 'data': {}}
	if is_org_member(current_uid, safe_org_id):
		return {'success': False, 'message': '你已经是该组织成员', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	existing_message = db_operator.find_one('messages', {'biz_key': f'add_org_member_apply:{safe_org_id}:{current_uid}', 'executed_status': False}).get('data') or {}
	if existing_message:
		return {'success': False, 'message': '已提交加入申请，请等待审批', 'data': {}}
	message_document = build_org_member_message(current_uid, current_uid, org_profile, node_id, role_title, 'apply')
	insert_result = db_operator.insert_one('messages', message_document)
	if not insert_result.get('success'):
		return {'success': False, 'message': '提交申请失败', 'data': {}}
	return {'success': True, 'message': '提交申请成功', 'data': {'message_id': message_document['message_id']}}


def apply_org_member_message_action(message_document: Dict[str, Any], approved: bool) -> Dict[str, Any]:
	if not approved:
		return {'success': True, 'message': '组织加入申请已拒绝', 'data': {}}
	payload = message_document.get('payload', {}) if isinstance(message_document.get('payload'), dict) else {}
	org_id = normalize_org_id(payload.get('org_id'))
	target_uid = ensure_existing_user_uid(payload.get('target_uid'))
	if not org_id or not target_uid:
		return {'success': False, 'message': '组织消息 payload 缺少 org_id 或 target_uid', 'data': {}}
	org_profile = get_org_profile(org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	if is_org_member(target_uid, org_id):
		return {'success': True, 'message': '该用户已是组织成员', 'data': {}}
	node_id = str(payload.get('node_id', '')).strip() or str(org_profile.get('root_node_id', '') or org_profile.get('entry_uid', '')).strip()
	transaction_result = db_operator.transaction_operation([
		{'collection': 'org_uid_collation_layer', 'operation': 'insert_one', 'document': create_org_user_relation_document(org_id, target_uid)},
	])
	if not transaction_result.get('success'):
		return {'success': False, 'message': '写入组织成员失败', 'data': {}}
	refresh_org_member_count(org_id)
	return {'success': True, 'message': '组织成员加入成功', 'data': {'frontend_action': {'type': 'refresh_organization_tree', 'org_id': org_id}}}


def get_org_summary_for_career(org_id: Any, current_uid: Any = '') -> Dict[str, Any]:
	org_profile = get_org_profile(org_id)
	if not org_profile:
		return {}
	return build_org_profile_response(org_profile, current_uid)
