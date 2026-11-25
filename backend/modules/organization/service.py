"""组织管理主体服务：组织资料 CRUD、成员管理、收藏、加入审批消息。

集合说明（与 familytree 对齐）：
- org_uid_collation_layer：成员-层对照（对齐 family_uid_collation_layer，多 org_id 与 role）
- org_layer：关系层（关系树专用，见 orgtree_service.py）
"""
import re
from typing import Any, Dict, List

from shared.audit_trigger import audit_text_fields_before_save
from shared.response import build_api_response
from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id, generate_org_id, generate_org_layer_id
from shared.user_lookup import can_manage_target_user, ensure_existing_user_uid, get_userinfo_by_uid, get_userinfos_by_uids
from shared.file_lifecycle import cleanup_upload_files_and_release_quota
from utils.logging_utils import get_logger, log_info, log_warning, log_error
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


# ===================== 通用辅助函数 =====================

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


def normalize_uid_list(value: Any) -> List[str]:
	return [str(item or '').strip() for item in (value or []) if str(item or '').strip()]


def append_unique_uid(uid_list: List[str], uid: Any) -> List[str]:
	safe_list = normalize_uid_list(uid_list)
	safe_uid = str(uid or '').strip()
	if safe_uid and safe_uid not in safe_list:
		safe_list.append(safe_uid)
	return safe_list


def re_escape_keyword(keyword: str) -> str:
	return re.escape(str(keyword or '').strip())


def get_org_profile(org_id: Any) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return {}
	result = db_operator.find_one('org_profile', {'org_id': safe_org_id, 'status': 'active'})
	return result['data'] if result.get('success') else {}


def get_org_profile_map(org_id_list: List[str]) -> Dict[str, Dict[str, Any]]:
	safe_org_id_list = [normalize_org_id(item) for item in (org_id_list or []) if normalize_org_id(item)]
	if not safe_org_id_list:
		return {}
	result = db_operator.find_many('org_profile', {'org_id': {'$in': safe_org_id_list}, 'status': 'active'}, limit=len(safe_org_id_list))
	if not result.get('success'):
		return {}
	return {str(item.get('org_id', '')).strip(): item for item in (result.get('data') or []) if str(item.get('org_id', '')).strip()}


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


def is_org_member(uid: Any, org_id: Any) -> bool:
	return bool(get_org_user_relation_document(org_id, uid))


def is_org_manager(uid: Any, org_id: Any) -> bool:
	org_profile = get_org_profile(org_id)
	manage_uids = [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
	return str(uid or '').strip() in manage_uids


def resolve_org_career_access(current_uid: str, target_uid: str, org_id: str) -> Dict[str, Any]:
	"""
	判断 current_uid 对 target_uid 在指定组织内的生涯访问方式。

	返回 {'mode': 'manage'|'full'|'shared'|'denied', 'share_id': str, 'message': str}
	- manage：本人 / 替身管理员 / 组织管理员，可直接查看全部
	- full  ：非管理者，满足可见标志（成员看 member_show_career / 访客看 guest_show_career）且 default_career=true
	- shared：非管理者，满足可见标志但 default_career=false，依据 share_id 查看指定分享
	- denied：无访问权限（成员也不行）
	"""
	safe_current = str(current_uid or '').strip()
	safe_target = str(target_uid or '').strip()
	safe_org_id = normalize_org_id(org_id)
	if not safe_target or not safe_org_id:
		return {'mode': 'denied', 'share_id': '', 'message': '缺少目标用户或组织'}
	if safe_current == safe_target or can_manage_target_user(safe_current, safe_target) or is_org_manager(safe_current, safe_org_id):
		return {'mode': 'manage', 'share_id': '', 'message': ''}
	relation = get_org_user_relation_document(safe_org_id, safe_target)
	privacy = normalize_org_member_privacy_setting(relation.get('privacy_setting', {}) if relation else {})
	is_member = bool(get_org_user_relation_document(safe_org_id, safe_current))
	visible_flag = privacy['member_show_career'] if is_member else privacy['guest_show_career']
	if not visible_flag:
		return {'mode': 'denied', 'share_id': '', 'message': '该用户隐私设置不允许查看相关内容'}
	if privacy['default_career']:
		return {'mode': 'full', 'share_id': '', 'message': ''}
	share_id = str(privacy.get('share_id', '') or '').strip()
	if share_id:
		return {'mode': 'shared', 'share_id': share_id, 'message': ''}
	return {'mode': 'denied', 'share_id': '', 'message': '对方未配置可查看的生涯'}


def resolve_org_userinfo_access(current_uid: str, target_uid: str, org_id: str) -> Dict[str, Any]:
	"""
	判断 current_uid 是否可在组织树中查看 target_uid 的个人信息。

	返回 {'allowed': bool, 'message': str}
	- 本人 / 替身管理员 / 组织管理员：始终允许
	- 组织成员：member_show_userinfo
	- 非组织成员（访客）：guest_show_userinfo
	"""
	safe_current = str(current_uid or '').strip()
	safe_target = str(target_uid or '').strip()
	safe_org_id = normalize_org_id(org_id)
	if not safe_target:
		return {'allowed': False, 'message': '缺少目标用户'}
	if not safe_org_id:
		return {'allowed': False, 'message': '缺少组织编号'}
	if safe_current == safe_target or can_manage_target_user(safe_current, safe_target) or is_org_manager(safe_current, safe_org_id):
		return {'allowed': True, 'message': ''}
	relation = get_org_user_relation_document(safe_org_id, safe_target)
	privacy = normalize_org_member_privacy_setting(relation.get('privacy_setting', {}) if relation else {})
	is_member = bool(get_org_user_relation_document(safe_org_id, safe_current))
	allowed = bool(privacy['member_show_userinfo'] if is_member else privacy['guest_show_userinfo'])
	return {'allowed': allowed, 'message': '' if allowed else '该用户隐私设置不允许查看相关内容'}


def get_org_manager_uids(org_id: Any) -> List[str]:
	org_profile = get_org_profile(org_id)
	return list(dict.fromkeys([str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]))


def create_org_user_relation_document(org_id: str, uid: str) -> Dict[str, Any]:
	now_text = format_time_text()
	return {
		'org_id': str(org_id or '').strip(),
		'uid': str(uid or '').strip(),
		'parent_layer_ids': [],
		'child_layer_ids': [],
		'role': '',
		'privacy_setting': normalize_org_member_privacy_setting(DEFAULT_ORG_PRIVACY_SETTING),
		'created_at': now_text,
		'updated_at': now_text,
	}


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


# ===================== 组织资料辅助函数 =====================

def build_org_profile_response(org_profile: Dict[str, Any], current_uid: Any = '') -> Dict[str, Any]:
	if not isinstance(org_profile, dict) or not org_profile:
		return {}
	safe_current_uid = str(current_uid or '').strip()
	manage_uids = [str(item or '').strip() for item in (org_profile.get('manage_uids') or []) if str(item or '').strip()]
	is_member = (is_org_member(safe_current_uid, org_profile.get('org_id')) or safe_current_uid in manage_uids) if safe_current_uid else False
	is_manager = safe_current_uid in manage_uids or is_org_manager(safe_current_uid, org_profile.get('org_id')) if safe_current_uid else False
	root_node_id = str(org_profile.get('root_node_id', '')).strip()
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
		'status': str(org_profile.get('status', 'active')).strip() or 'active',
		'establishday': str(org_profile.get('establishday', '')).strip(),
		'is_dissolved': bool(org_profile.get('is_dissolved', False)),
		'dissolved_at': str(org_profile.get('dissolved_at', '')).strip(),
		'tag_options': [str(item or '').strip() for item in (org_profile.get('tag_options') or []) if str(item or '').strip()],
		'member_count': int(org_profile.get('member_count', 0) or 0),
		'favorite_count': int(org_profile.get('favorite_count', 0) or 0),
		'career_visibility': str(org_profile.get('career_visibility') or 'public').strip() or 'public',
		'searchable': bool(org_profile.get('searchable', True)),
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
	manage_uid_list = []
	for item in (request_data.get('manage_uids') or []):
		safe_uid = str(item or '').strip()
		# 组织管理员只能是正式用户（uid 以 1 开头），剔除虚拟历史人物等非 1 开头 uid
		if safe_uid and safe_uid.startswith('1') and safe_uid not in manage_uid_list and len(safe_uid) >= 4:
			manage_uid_list.append(safe_uid)
	is_dissolved = bool(request_data.get('is_dissolved', False)) if 'is_dissolved' in request_data else False
	dissolved_at = str(request_data.get('dissolved_at', '')).strip() if 'dissolved_at' in request_data else ''
	career_visibility = str(request_data.get('career_visibility', '')).strip().lower()
	if career_visibility and career_visibility not in {'public', 'members_only', 'manage_only'}:
		return {'success': False, 'message': '组织生涯可见范围值无效', 'data': {}}
	searchable = True
	if 'searchable' in request_data:
		raw_searchable = request_data.get('searchable')
		searchable = raw_searchable if isinstance(raw_searchable, bool) else str(raw_searchable).strip().lower() not in {'false', '0', 'no', 'off', ''}
	if not org_name and not avatar and 'introduction' not in request_data and 'label' not in request_data and 'establishday' not in request_data and 'tag_options' not in request_data and 'is_dissolved' not in request_data and 'dissolved_at' not in request_data and 'manage_uids' not in request_data and 'career_visibility' not in request_data and 'searchable' not in request_data:
		return {'success': False, 'message': '缺少要修改的组织信息', 'data': {}}
	if 'is_dissolved' in request_data and is_dissolved and not dissolved_at:
		return {'success': False, 'message': '已解散组织必须填写解散时间', 'data': {}}
	if 'manage_uids' in request_data and not manage_uid_list:
		return {'success': False, 'message': '组织至少需要一名管理员', 'data': {}}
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
			+ ([('manage_uids', manage_uid_list)] if 'manage_uids' in request_data else [])
			+ ([('career_visibility', career_visibility)] if 'career_visibility' in request_data else [])
			+ ([('searchable', searchable)] if 'searchable' in request_data else [])
		),
	}


def resolve_org_initial_user(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	from modules.familytree.service import create_tmp_family_user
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


# ===================== 主体业务函数 =====================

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
		# 新建组织默认：可被搜索、生涯对所有人开放
		'searchable': True,
		'career_visibility': 'public',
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
		log_error('创建组织失败', data={'uid': safe_current_uid, 'org_name': org_profile['org_name']}, logger_name='ORGANIZATION')
		return {'success': False, 'message': transaction_result.get('message', '创建组织失败'), 'data': {}}
	log_info('创建组织成功', data={'uid': safe_current_uid, 'org_id': org_id}, logger_name='ORGANIZATION')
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
	# 隐私设置：searchable=false 的组织仅对组织成员可见，陌生人搜索不到
	member_result = db_operator.find_many('org_uid_collation_layer', {'uid': str(current_uid or '').strip()}, limit=1000)
	member_org_id_set = set()
	if member_result.get('success'):
		member_org_id_set = {str(item.get('org_id', '')).strip() for item in (member_result.get('data') or []) if str(item.get('org_id', '')).strip()}
	visible_org_list = [
		item for item in (result.get('data') or [])
		if bool(item.get('searchable', True)) or str(item.get('org_id', '')).strip() in member_org_id_set
	]
	list_data = [{
		**build_org_profile_response(item, current_uid),
		'is_favorite': str(item.get('org_id', '')).strip() in favorite_org_id_set,
	} for item in visible_org_list]
	return {'success': True, 'message': '获取组织搜索结果成功', 'data': {'list': list_data}}


def get_org_detail(current_uid: str, org_id: Any) -> Dict[str, Any]:
	org_profile = get_org_profile(org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	safe_org_id = str(org_profile.get('org_id', '') or '').strip()
	safe_current_uid = str(current_uid or '').strip()
	# 陌生人访问校验：组织关闭「所有人可搜索」时，仅组织成员可查看（扫码分享进入同样受此约束）
	if org_profile.get('searchable', True) is False and not is_org_member(safe_current_uid, safe_org_id):
		return {'success': False, 'message': '该组织未开放陌生人访问', 'data': {}}
	profile_data = build_org_profile_response(org_profile, current_uid)
	profile_data['is_favorite'] = bool(db_operator.find_one('org_favorite', {'org_id': profile_data['org_id'], 'uid': str(current_uid or '').strip()}).get('data'))
	timeline_document = db_operator.find_one('career_timeline', {'of_type': 'organization', 'of_id': profile_data['org_id']}).get('data') or {}
	event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
	return {'success': True, 'message': '获取组织详情成功', 'data': {'org_profile': profile_data, 'event_count': len(event_list)}}


def get_org_share_qrcode(current_uid: str, org_id: Any, client_platform: str = 'mp-weixin') -> Dict[str, Any]:
	"""生成组织分享小程序码。

	权限规则：
	- 仅组织管理员可生成分享码；
	- 组织必须开启「所有人可搜索」（searchable），否则陌生人扫码无法进入组织页面，直接拒绝生成。
	扫码落地页为组织树页面，scene 携带 org_id。
	"""
	safe_org_id = normalize_org_id(org_id)
	if not safe_org_id:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '仅组织管理员可生成分享二维码', 'data': {}}
	if org_profile.get('searchable', True) is False:
		return {'success': False, 'message': '该组织未开启「所有人可搜索」，陌生人无法扫码进入，请先在组织隐私设置中开启', 'data': {}}
	from shared.wechat_openapi import generate_platform_qrcode
	result = generate_platform_qrcode(
		client_platform=str(client_platform or 'mp-weixin').strip(),
		scene=safe_org_id,
		page='pages/discover/organization/orgtree/orgtree',
		width=430,
		is_hyaline=True,
		check_path=False,
		timeout=15,
	)
	if not result.get('success'):
		return {'success': False, 'message': '二维码生成失败', 'data': {}}
	return {
		'success': True,
		'message': 'success',
		'data': {
			'org_id': safe_org_id,
			'qrcode_base64': result.get('data', {}).get('qr_code_base64', ''),
			'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
			'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
		},
	}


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
	if 'manage_uids' in normalized_result['data']:
		update_data['manage_uids'] = normalized_result['data']['manage_uids']
	if 'career_visibility' in normalized_result['data']:
		update_data['career_visibility'] = normalized_result['data']['career_visibility']
	if 'searchable' in normalized_result['data']:
		update_data['searchable'] = bool(normalized_result['data']['searchable'])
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
		log_error('删除组织失败', data={'uid': safe_current_uid, 'org_id': safe_org_id}, logger_name='ORGANIZATION')
		return {'success': False, 'message': transaction_result.get('message', '删除组织失败'), 'data': {}}
	log_info('删除组织成功', data={'uid': safe_current_uid, 'org_id': safe_org_id}, logger_name='ORGANIZATION')
	return {'success': True, 'message': '删除组织成功', 'data': {'org_id': safe_org_id}}


def edit_org_member_tag(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('uid')) or str(request_data.get('uid', '')).strip()
	next_tag = str(request_data.get('tag', '') or request_data.get('role', '') or '').strip()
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
		'role': next_tag,
		'updated_at': format_time_text(),
	}, upsert=False, use_set=True)
	if not update_result.get('success'):
		return {'success': False, 'message': '设置成员标签失败', 'data': {}}
	return {'success': True, 'message': '设置成员标签成功', 'data': {'org_id': safe_org_id, 'uid': target_uid, 'role': next_tag, 'tag': next_tag}}


def get_all_org_members(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	"""获取组织全部成员扁平列表（含角色标签与用户资料），只有组织管理员可调用"""
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	if not safe_org_id:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	if not is_org_manager(current_uid, safe_org_id):
		return {'success': False, 'message': '只有组织管理员可以查看全部成员', 'data': {}}
	org_profile = get_org_profile(safe_org_id)
	if not org_profile:
		return {'success': False, 'message': '组织不存在', 'data': {}}
	relation_result = db_operator.find_many('org_uid_collation_layer', {'org_id': safe_org_id}, limit=2000)
	if not relation_result.get('success'):
		return {'success': False, 'message': '查询组织成员失败', 'data': {}}
	relation_documents = relation_result.get('data') or []
	uid_list = [str(doc.get('uid', '')).strip() for doc in relation_documents if str(doc.get('uid', '')).strip()]
	userinfo_map = get_userinfos_by_uids(uid_list) if uid_list else {}
	tag_options = [str(item or '').strip() for item in (org_profile.get('tag_options') or []) if str(item or '').strip()]
	manage_uids = set(str(item or '').strip() for item in (org_profile.get('manage_uids') or []))
	member_list = []
	for doc in relation_documents:
		safe_uid = str(doc.get('uid', '')).strip()
		if not safe_uid:
			continue
		userinfo = (userinfo_map or {}).get(safe_uid, {})
		nickname = str(userinfo.get('nickname') or userinfo.get('username') or '').strip()
		avatar = str(userinfo.get('avatar') or userinfo.get('avatar_url') or userinfo.get('avatar_display_url') or '').strip()
		role = str(doc.get('role') or '').strip()
		member_list.append({
			'uid': safe_uid,
			'nickname': nickname,
			'avatar': avatar,
			'role': role,
			'is_manager': safe_uid in manage_uids,
		})
	return {
		'success': True,
		'message': '获取组织成员列表成功',
		'data': {
			'org_id': safe_org_id,
			'tag_options': tag_options,
			'members': member_list,
			'total': len(member_list),
		},
	}


def get_org_member_privacy_setting(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	target_uid = ensure_existing_user_uid(request_data.get('uid')) or str(request_data.get('uid', '')).strip()
	if not safe_org_id or not target_uid:
		return {'success': False, 'message': '缺少组织或成员编号', 'data': {}}
	# 读取不做权限拦截：登录用户均可查看成员的隐私设置，用于判断能否查看其资料/生涯
	# 仅本人与该成员的替身管理员可见 passwd，其他用户脱敏为空
	can_view_secret = target_uid == current_uid or can_manage_target_user(current_uid, target_uid)
	relation_document = get_org_user_relation_document(safe_org_id, target_uid)
	if not relation_document:
		return {'success': False, 'message': '组织成员不存在', 'data': {}}
	privacy_setting = normalize_org_member_privacy_setting(relation_document.get('privacy_setting', {}))
	if not can_view_secret:
		privacy_setting['passwd'] = ''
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
			'node_id': str(node_id or '').strip() or str(org_profile.get('root_node_id', '')).strip(),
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
