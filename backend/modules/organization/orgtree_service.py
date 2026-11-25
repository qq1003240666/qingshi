"""组织关系树服务：组织树查询、关系层 CRUD、成员关系添加/删除审批。

集合说明（与 familytree 对齐）：
- org_uid_collation_layer：成员-层对照（对齐 family_uid_collation_layer，多 org_id 与 role）
- org_layer：关系层（对齐 family_layer，多 org_id；parent_uids_list 最多一个上级）
"""
import secrets
import time
from typing import Any, Dict, List

from pymongo.errors import DuplicateKeyError

from shared.audit_trigger import audit_text_fields_before_save
from shared.wechat_openapi import generate_platform_qrcode
from shared.time_utils import format_time_text
from shared.uid_utils import generate_message_id, generate_org_layer_id
from shared.user_lookup import can_manage_target_user, ensure_existing_user_uid, get_userinfo_by_uid
from modules.familytree.service import create_tmp_family_user
from utils.logging_utils import get_logger, log_info, log_error
from utils.mongodb_utils import db_operator

from modules.organization.service import (
	normalize_org_id,
	normalize_uid_list,
	append_unique_uid,
	get_org_profile,
	get_org_user_relation_document,
	get_org_user_relation_map,
	is_org_member,
	is_org_manager,
	get_org_manager_uids,
	normalize_org_member_privacy_setting,
	DEFAULT_ORG_PRIVACY_SETTING,
	create_org_user_relation_document,
	ensure_org_user_relation_document,
	refresh_org_member_count,
	build_org_profile_response,
)

logger = get_logger('ORGANIZATION_TREE')


# ===================== 关系层辅助函数 =====================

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
	parent_uids = normalize_uid_list(layer_document.get('parent_uids_list'))
	child_uids = normalize_uid_list(layer_document.get('child_uids_list'))
	return {
		'layer_id': str(layer_document.get('layer_id', '')).strip(),
		'org_id': str(layer_document.get('org_id', '')).strip(),
		'parent_uids_list': parent_uids,
		'child_uids_list': child_uids,
		'parent_members': build_org_layer_member_summary(parent_uids),
		'child_members': build_org_layer_member_summary(child_uids),
		'created_at': str(layer_document.get('created_at', '')).strip(),
		'updated_at': str(layer_document.get('updated_at', '')).strip(),
	}


def save_org_layer_document(layer_document: Dict[str, Any]) -> Dict[str, Any]:
	safe_layer_id = str(layer_document.get('layer_id', '')).strip() or generate_org_layer_id()
	safe_org_id = normalize_org_id(layer_document.get('org_id'))
	if not safe_org_id:
		return {'success': False, 'message': '缺少组织编号', 'data': {}}
	parent_uids = normalize_uid_list(layer_document.get('parent_uids_list'))[:1]
	child_uids = normalize_uid_list(layer_document.get('child_uids_list'))
	now_text = format_time_text()
	document = {
		'layer_id': safe_layer_id,
		'org_id': safe_org_id,
		'parent_uids_list': parent_uids,
		'child_uids_list': child_uids,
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


def build_org_relation_layer_update_operations(org_id: str, old_layer_document: Dict[str, Any], next_parent_uids: List[str], next_child_uids: List[str], now_text: str) -> List[Dict[str, Any]]:
	transaction_list = []
	old_parent_uid_set = set(normalize_uid_list(old_layer_document.get('parent_uids_list')))
	old_child_uid_set = set(normalize_uid_list(old_layer_document.get('child_uids_list')))
	next_parent_uid_set = set(normalize_uid_list(next_parent_uids))
	next_child_uid_set = set(normalize_uid_list(next_child_uids))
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


# ===================== 树节点构建函数 =====================

def build_org_user_node_response(org_id: str, uid: str, relation_map: Dict[str, Dict[str, Any]], layer_map: Dict[str, Dict[str, Any]], parent_uid: str = '', current_uid: str = '') -> Dict[str, Any]:
	safe_uid = str(uid or '').strip()
	relation_document = relation_map.get(safe_uid, {})
	parent_uid_list = collect_org_parent_uids(relation_document, layer_map)
	child_uid_list = collect_org_child_uids(relation_document, layer_map)
	safe_current_uid = str(current_uid or '').strip()
	can_manage_member = bool(safe_current_uid and (safe_current_uid == safe_uid or can_manage_target_user(safe_current_uid, safe_uid)))
	safe_role = str(relation_document.get('role', '') or relation_document.get('tag', '')).strip()
	privacy_setting = normalize_org_member_privacy_setting(relation_document.get('privacy_setting', {}))
	userinfo = get_userinfo_by_uid(safe_uid)
	return {
		'node_id': safe_uid,
		'org_id': str(org_id or '').strip(),
		'parent_node_id': str(parent_uid or '').strip() or (parent_uid_list[0] if parent_uid_list else ''),
		'node_name': '组织成员',
		'node_type': 'organization_member',
		'member_uid': safe_uid,
		'nickname': str(userinfo.get('nickname') or userinfo.get('username') or '').strip(),
		'avatar': str(userinfo.get('avatar') or userinfo.get('avatar_url') or '').strip(),
		'role': safe_role,
		'tag': safe_role,
		'appellation': safe_role or '成员',
		'member_role_title': safe_role or '成员',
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


# ===================== 关系树业务函数 =====================

def build_org_layer_member_output(org_id: str, uid: str, relation_map: Dict[str, Dict[str, Any]] = None) -> Dict[str, Any]:
    """构建组织层成员输出（仅基础信息，不含关系称呼与隐私限制）。

    与 family 的 build_family_member_output 对齐，但去掉 appellation / current_distance / relation_chain / of_direction。
    """
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {}
    relation_document = (relation_map or {}).get(safe_uid, {}) if relation_map else get_org_user_relation_document(org_id, safe_uid)
    safe_role = str(relation_document.get('role', '') or relation_document.get('tag', '')).strip()
    userinfo = get_userinfo_by_uid(safe_uid)
    return {
        'uid': safe_uid,
        'nickname': str(userinfo.get('nickname') or userinfo.get('username') or '').strip(),
        'avatar': str(userinfo.get('avatar') or userinfo.get('avatar_url') or '').strip(),
        'role': safe_role,
        'tag': safe_role,
    }


def get_all_org_layer_data(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """获取成员全部组织关系层数据（仿 /family_tree/get_all_family_data）。

    入参：
    - org_id: 组织 ID
    - select_uid: 目标成员 uid

    返回原始层文档，结构与 family 对齐：
    - parent_layer_data: 上级层文档（org_layer，单文档；无则 {}）
    - child_layer_data: 下级层文档列表

    与 family 的区别：
    1. 集合为 org_uid_collation_layer（多 org_id、role）与 org_layer（多 org_id，parent_uids_list 仅一个上级）
    2. 权限校验用组织管理员（is_org_manager）替代 family 的 can_manage_target_user
    """
    safe_org_id = normalize_org_id(request_data.get('org_id'))
    select_uid = str(request_data.get('select_uid', '')).strip()
    if not safe_org_id:
        return {'success': False, 'message': '缺少 org_id', 'data': {}}
    if not select_uid:
        return {'success': False, 'message': '缺少 select_uid', 'data': {}}
    if not is_org_manager(current_uid, safe_org_id):
        return {'success': False, 'message': '没有查看该成员全部组织关系的权限', 'data': {}}
    relation_document = get_org_user_relation_document(safe_org_id, select_uid)
    if not relation_document:
        return {'success': False, 'message': '当前成员组织索引不存在', 'data': {}}
    parent_layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids'))
    child_layer_ids = normalize_uid_list(relation_document.get('child_layer_ids'))
    layer_map = get_org_relation_layer_map(safe_org_id, parent_layer_ids + child_layer_ids)
    parent_layer_data = layer_map.get(parent_layer_ids[0], {}) if parent_layer_ids else {}
    child_layer_data = [layer_map[layer_id] for layer_id in child_layer_ids if layer_id in layer_map]
    return {
        'success': True,
        'message': '获取全部组织关系成功',
        'data': {
            'parent_layer_data': parent_layer_data,
            'child_layer_data': child_layer_data,
        },
    }


def get_org_layer_data(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """获取组织层数据（仿 /family_tree/get_family_data，简化版）。

    入参：
    - org_id: 组织 ID
    - select_uid: 锚点成员 uid
    - select_tree_type: parent / child

    与 family 接口的区别：
    1. 不需要 relation_chain / display_siblings / current_distance
    2. 后端不计算关系称呼与隐私限制
    3. 集合用 org_uid_collation_layer（比 family 多 org_id、role）
       和 org_layer（比 family 多 org_id，parent_uids_list 仅一个上级）
    """
    safe_org_id = normalize_org_id(request_data.get('org_id'))
    select_uid = str(request_data.get('select_uid', '')).strip()
    select_tree_type = str(request_data.get('select_tree_type', '')).strip().lower()
    if not safe_org_id:
        return {'success': False, 'message': '缺少 org_id', 'data': {}}
    if not select_uid:
        return {'success': False, 'message': '缺少 select_uid', 'data': {}}
    if select_tree_type not in {'parent', 'child'}:
        return {'success': False, 'message': 'select_tree_type 仅支持 parent / child', 'data': {}}
    # 通过 org_id + select_uid 查 org_uid_collation_layer，取对应方向的层级 id（取第一个）
    relation_document = get_org_user_relation_document(safe_org_id, select_uid)
    if not relation_document:
        return {'success': False, 'message': '当前成员组织索引不存在', 'data': {}}
    layer_id_list = normalize_uid_list(relation_document.get('parent_layer_ids' if select_tree_type == 'parent' else 'child_layer_ids'))
    if not layer_id_list:
        return {'success': False, 'message': '未找到对应组织层', 'data': {}}
    layer_id = layer_id_list[0]
    # 通过 org_id + 层级 id 查 org_layer
    layer_document = get_org_relation_layer_map(safe_org_id, [layer_id]).get(layer_id, {})
    if not layer_document:
        return {'success': False, 'message': '组织层不存在', 'data': {}}
    parent_uids = normalize_uid_list(layer_document.get('parent_uids_list'))
    child_uids = normalize_uid_list(layer_document.get('child_uids_list'))
    # 预加载本层所有成员的关系文档，避免逐个查库
    all_uid_list = list(dict.fromkeys(parent_uids + child_uids))
    relation_map = get_org_user_relation_map(safe_org_id, all_uid_list)
    # 构造输出：parent 仅一个上级，childs 为子级列表
    parent_output = build_org_layer_member_output(safe_org_id, parent_uids[0], relation_map) if parent_uids else None
    child_output_list = [build_org_layer_member_output(safe_org_id, uid, relation_map) for uid in child_uids]
    child_output_list = [item for item in child_output_list if item.get('uid')]
    return {
        'success': True,
        'message': '获取组织层数据成功',
        'data': {
            'layer_id': layer_id,
            'org_id': safe_org_id,
            'parent': parent_output,
            'childs': child_output_list,
        },
    }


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
		target_node_id = str(org_profile.get('root_node_id', '')).strip() or str(current_uid or '').strip()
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
	"""构建添加组织成员消息的审批组（固定两组：被添加人管理员确认、组织管理员审批）。

	规则（对齐 familytree build_family_approval_groups_for_add 的被邀请人管理员组）：
	- 被添加人组：被添加人的 manage_uids 管理人审批（get_user_manager_uids）；
	  虚拟用户无真实 uid 或被添加人无管理人 → 该组自动通过
	- 组织管理员组：组织 manage_uids 审批
	- 任一组审批人为空时，该组 approver_status 置为 'approved'，视为通过；两组全部通过后方执行添加动作
	"""
	from modules.message.service import get_user_manager_uids

	safe_org_id = normalize_org_id(payload_data.get('org_id'))
	manager_uids = get_org_manager_uids(safe_org_id)
	add_user_uid = ensure_existing_user_uid(payload_data.get('add_user_uid') or payload_data.get('target_uid'))

	def _build_group(group_name: str, approver_uids: List[str]) -> Dict[str, Any]:
		safe_uids = normalize_uid_list(approver_uids)
		return {
			'approval_mode': 'any_one',
			'approver_uids': safe_uids,
			'group_name': group_name,
			'approver_decisions': [],
			'approver_status': 'approved' if not safe_uids else 'pending',
		}

	return [
		_build_group('被添加人管理员确认', get_user_manager_uids(add_user_uid) if add_user_uid else []),
		_build_group('组织管理员审批', manager_uids),
	]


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


def build_org_source_snapshot(safe_org_id: str, anchor_uid: str, relation_zone: str) -> Dict[str, Any]:
	"""构建添加组织成员消息的层快照（仿 familytree build_family_source_snapshot）。

	取锚点当前 relation_zone 对应的第一层：zone=parent 取 parent_layer_ids[0]，
	zone=child 取 child_layer_ids[0]；层不存在时返回虚拟空层（含锚点自身占位），
	供消息详情页 RelationGraph 预览添加后的两层关系。
	"""
	safe_anchor_uid = str(anchor_uid or '').strip()
	relation_document = get_org_user_relation_document(safe_org_id, safe_anchor_uid)
	layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids' if relation_zone == 'parent' else 'child_layer_ids'))
	existing_layer = get_org_relation_layer_map(safe_org_id, layer_ids).get(layer_ids[0], {}) if layer_ids else {}
	if existing_layer:
		return {
			'layer_id': str(existing_layer.get('layer_id', '')).strip(),
			'parent_uids_list': normalize_uid_list(existing_layer.get('parent_uids_list')),
			'child_uids_list': normalize_uid_list(existing_layer.get('child_uids_list')),
		}
	if relation_zone == 'parent':
		return {'layer_id': '', 'parent_uids_list': [], 'child_uids_list': [safe_anchor_uid] if safe_anchor_uid else []}
	return {'layer_id': '', 'parent_uids_list': [safe_anchor_uid] if safe_anchor_uid else [], 'child_uids_list': []}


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
		# 锚点当前层的成员快照，供消息详情页 RelationGraph 预览两层关系
		'source_org_data': build_org_source_snapshot(safe_org_id, anchor_uid, relation_zone),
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
	# 实时清洗：过滤掉指向已被删除的 org_layer 文档的脏 layer_id，并写回 DB，防止残留脏数据持续阻挡删除
	raw_parent_layer_ids = normalize_uid_list(relation_document.get('parent_layer_ids'))
	raw_child_layer_ids = normalize_uid_list(relation_document.get('child_layer_ids'))
	all_candidate_layer_ids = list(dict.fromkeys(raw_parent_layer_ids + raw_child_layer_ids))
	layer_map = get_org_relation_layer_map(safe_org_id, all_candidate_layer_ids) if all_candidate_layer_ids else {}
	parent_layer_ids = [lid for lid in raw_parent_layer_ids if layer_map.get(lid)]
	child_layer_ids = [lid for lid in raw_child_layer_ids if layer_map.get(lid)]
	now_text = format_time_text()
	if len(parent_layer_ids) != len(raw_parent_layer_ids) or len(child_layer_ids) != len(raw_child_layer_ids):
		db_operator.update_one(
			'org_uid_collation_layer',
			{'org_id': safe_org_id, 'uid': safe_target_uid},
			{'parent_layer_ids': parent_layer_ids, 'child_layer_ids': child_layer_ids, 'updated_at': now_text},
			use_set=True,
		)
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
	next_parent_uids = normalize_uid_list(layer_document.get('parent_uids_list'))
	next_child_uids = normalize_uid_list(layer_document.get('child_uids_list'))
	if role == 'parent':
		next_parent_uids = [item for item in next_parent_uids if item != delete_uid]
	else:
		next_child_uids = [item for item in next_child_uids if item != delete_uid]
	now_text = format_time_text()
	layer_id = str(layer_document.get('layer_id', '')).strip()
	remaining_uid_list = list(dict.fromkeys(next_parent_uids + next_child_uids))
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
			'update_data': {'parent_uids_list': next_parent_uids, 'child_uids_list': next_child_uids, 'updated_at': now_text},
			'upsert': False,
			'use_set': True,
		})
	relation_update_operations = build_org_relation_layer_update_operations(
		safe_org_id,
		layer_document,
		should_delete_layer and [] or next_parent_uids,
		should_delete_layer and [] or next_child_uids,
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


# ===================== 组织邀请二维码（扫码直接加入，替代消息中心审批） =====================

ORG_INVITE_EXPIRE_SECONDS = 7 * 24 * 3600

# (layer_type, role) → 中文展示标签：top=(parent,parent) 上级；same=(parent,child) 同级；down=(child,child) 下级
_ORG_INVITE_ROLE_LABEL_MAP = {('parent', 'parent'): '上级', ('parent', 'child'): '同级', ('child', 'child'): '下级'}


def _normalize_org_invite_direction(direction: str) -> Dict[str, str]:
	"""将添加方向推导为关系层类型与成员槽位（与 execute_add_org_relation_member 的 relation_zone/relation_slot 一致）。

	- parent（上级）：anchor 的 parent 层，新成员占据 parent 槽位 → (parent, parent)
	- sibling（同级）：anchor 的 parent 层，新成员占据 child 槽位 → (parent, child)
	- child（下级）：anchor 的 child 层，新成员占据 child 槽位 → (child, child)
	"""
	safe_direction = str(direction or '').strip().lower()
	if safe_direction == 'parent':
		return {'direction': 'parent', 'layer_type': 'parent', 'role': 'parent'}
	if safe_direction == 'sibling':
		return {'direction': 'sibling', 'layer_type': 'parent', 'role': 'child'}
	return {'direction': 'child', 'layer_type': 'child', 'role': 'child'}


def get_org_invite_record(record_id: str) -> Dict[str, Any]:
	"""按 record_id 查询组织邀请记录（自动剔除已过期记录）"""
	safe_id = str(record_id or '').strip()
	if not safe_id:
		return {}
	result = db_operator.find_one('org_invite_records', {'record_id': safe_id})
	if not result.get('success') or not result.get('data'):
		return {}
	record = result['data']
	expires_at_ts = record.get('expires_at_ts')
	if isinstance(expires_at_ts, int) and expires_at_ts > 0 and expires_at_ts < int(time.time()):
		return {}
	return record


def build_org_invite_used_message() -> str:
	"""组织邀请已被消费时的统一提示文案。"""
	return '该邀请码已被使用，请邀请人重新生成'


def claim_org_invite(record_id: str, consumed_uid: str) -> Dict[str, Any]:
	"""原子抢占组织邀请（保证一个邀请只能被一个人使用）。

	仅当记录尚未被消费时才写入 consumed_uid；并发扫码时只有第一个 update 能匹配到
	记录，其余请求 matched_count=0 从而拿不到邀请。消费同时清空 unique_key，
	允许邀请人重新生成同一关系的二维码。
	"""
	safe_id = str(record_id or '').strip()
	safe_uid = str(consumed_uid or '').strip()
	if not safe_id or not safe_uid:
		return {'success': False, 'message': '参数不完整'}
	result = db_operator.update_one('org_invite_records', {'record_id': safe_id, 'consumed_uid': {'$in': ['', None]}}, {
		'consumed_at': format_time_text(),
		'consumed_uid': safe_uid,
		'unique_key': '',
	}, upsert=False, use_set=True)
	if not result.get('success'):
		return {'success': False, 'message': '邀请消费失败'}
	if int(result.get('data', {}).get('matched_count', 0)) != 1:
		return {'success': False, 'message': build_org_invite_used_message()}
	return {'success': True, 'message': ''}


def release_org_invite(record_id: str, consumed_uid: str) -> None:
	"""加入组织失败时释放抢占，让邀请码恢复为未消费、可再次使用。"""
	safe_id = str(record_id or '').strip()
	safe_uid = str(consumed_uid or '').strip()
	if not safe_id or not safe_uid:
		return
	db_operator.update_one('org_invite_records', {'record_id': safe_id, 'consumed_uid': safe_uid}, {
		'consumed_at': '',
		'consumed_uid': '',
	}, upsert=False, use_set=True)


def _resolve_anchor_org_layer_id(org_id: str, anchor_uid: str, layer_type: str) -> str:
	"""取锚点成员在指定方向（parent/child）已存在的关系层 id。

	锚点在该方向尚无关系层时，返回占位值（对齐 family_invite_records 的 family_id 语义）：
	- layer_type=parent → 'new_parent'：同意时新建 parent 型层，锚点放入 child 槽位
	- layer_type=child  → 'new_child'：同意时新建 child 型层，锚点放入 parent 槽位
	实际的层与锚点位置在扫码同意时由 execute_add_org_relation_member 按锚点索引重新推导并创建。
	"""
	safe_layer_type = str(layer_type or '').strip().lower()
	relation_document = get_org_user_relation_document(org_id, anchor_uid) or {}
	key = 'parent_layer_ids' if safe_layer_type == 'parent' else 'child_layer_ids'
	layer_ids = normalize_uid_list(relation_document.get(key))
	if layer_ids:
		return layer_ids[0]
	return 'new_parent' if safe_layer_type == 'parent' else 'new_child'


def _release_stale_org_invite_key(unique_key: str, now_unix: int) -> None:
	"""清理占用 unique_key 的失效组织邀请记录，避免再次生成二维码时唯一键冲突。

	已过期且未被扫码使用 → 直接删除记录；历史遗留已消费但 unique_key 未释放 → 仅置空 unique_key。
	"""
	safe_key = str(unique_key or '').strip()
	if not safe_key:
		return
	try:
		existing = db_operator.find_one('org_invite_records', {'unique_key': safe_key})
		rec = (existing.get('data') or {}) if existing.get('success') else {}
		record_id = str(rec.get('record_id', '') or '').strip()
		if not record_id:
			return
		is_consumed = bool(str(rec.get('consumed_uid', '') or '').strip() or str(rec.get('consumed_at', '') or '').strip())
		is_expired = int(rec.get('expires_at_ts') or 0) <= now_unix
		if is_expired and not is_consumed:
			deleted = db_operator.delete_one('org_invite_records', {
				'record_id': record_id,
				'unique_key': safe_key,
				'consumed_at': {'$in': ['', None]},
				'consumed_uid': {'$in': ['', None]},
			})
			log_info('删除过期未使用的组织邀请记录', {
				'record_id': record_id,
				'unique_key': safe_key,
				'expires_at_ts': rec.get('expires_at_ts', 0),
				'deleted_count': deleted.get('data', {}).get('deleted_count', 0),
			}, logger_name='ORGANIZATION_TREE')
		elif is_consumed:
			db_operator.update_one('org_invite_records', {
				'record_id': record_id,
				'unique_key': safe_key,
			}, {
				'unique_key': '',
			}, upsert=False, use_set=True)
			log_info('释放已消费组织邀请记录的 unique_key', {
				'record_id': record_id,
				'unique_key': safe_key,
			}, logger_name='ORGANIZATION_TREE')
	except Exception:
		logger.exception('清理失效组织邀请记录失败 | unique_key=%s', safe_key)


def _insert_org_invite_record(invite_record: Dict[str, Any], unique_key: str, now_unix: int) -> Dict[str, Any]:
	"""写入组织邀请记录；并发场景撞唯一键时清理失效占用后重试一次。"""
	try:
		return db_operator.insert_one('org_invite_records', invite_record)
	except DuplicateKeyError:
		log_info('组织邀请记录 unique_key 冲突，清理失效占用后重试', {'unique_key': unique_key}, logger_name='ORGANIZATION_TREE')
		_release_stale_org_invite_key(unique_key, now_unix)
		try:
			return db_operator.insert_one('org_invite_records', invite_record)
		except DuplicateKeyError:
			log_error('组织邀请记录写入唯一键冲突', {'unique_key': unique_key}, exc_info=True, logger_name='ORGANIZATION_TREE')
			return {'success': False, 'data': {}, 'message': '邀请记录写入失败'}


def generate_org_invite_qrcode(current_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
	"""生成组织邀请二维码（scene=oir={record_id}，落地页 pages/profile/inviteAccept/inviteAccept）。

	入参：org_id / anchor_uid / direction(parent|sibling|child) / client_platform
	权限：仅组织管理员可生成。
	字段对齐 family_invite_records：由 direction 推导 layer_type/role，并记录锚点已有 layer_id。
	"""
	safe_inviter = ensure_existing_user_uid(current_uid)
	safe_org_id = normalize_org_id(request_data.get('org_id'))
	anchor_uid = ensure_existing_user_uid(request_data.get('anchor_uid'))
	client_platform = str(request_data.get('client_platform', 'miniapp') or 'miniapp').strip()
	if not safe_inviter or not safe_org_id or not anchor_uid:
		return {'success': False, 'data': {}, 'message': '缺少组织或锚点成员'}
	if not is_org_manager(safe_inviter, safe_org_id):
		return {'success': False, 'data': {}, 'message': '只有组织管理员可以生成组织邀请二维码'}
	if not is_org_member(anchor_uid, safe_org_id):
		return {'success': False, 'data': {}, 'message': '当前锚点成员尚未加入组织'}
	direction_info = _normalize_org_invite_direction(request_data.get('direction'))
	layer_type = direction_info['layer_type']
	role = direction_info['role']
	layer_id = _resolve_anchor_org_layer_id(safe_org_id, anchor_uid, layer_type)

	# 唯一 key：锚点/层级/角色不同则视为不同邀请，避免复用错记录
	unique_key = f"{safe_inviter}:{anchor_uid}:{safe_org_id}:{layer_id}:{layer_type}:{role}"
	now_unix = int(time.time())

	# 复用未消费且未过期的旧记录
	try:
		existing = db_operator.find_one('org_invite_records', {'unique_key': unique_key})
		if existing.get('success') and existing.get('data'):
			rec = existing['data'] or {}
			is_consumed = bool(str(rec.get('consumed_uid', '')).strip())
			is_expired = int(rec.get('expires_at_ts') or 0) <= now_unix
			if not is_consumed and not is_expired:
				scene = f"oir={rec.get('record_id', '')}"
				result = generate_platform_qrcode(
					client_platform=client_platform,
					scene=scene,
					page='pages/profile/inviteAccept/inviteAccept',
					width=500,
					is_hyaline=True,
					check_path=False,
					timeout=10,
				)
				if not result.get('success'):
					return {'success': False, 'data': {}, 'message': result.get('message') or '邀请二维码生成失败'}
				return {
					'success': True,
					'data': {
						'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
						'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
						'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
						'scene': scene,
						'record_id': rec.get('record_id', ''),
						'reused': True,
					},
					'message': '邀请已生成，请扫码加入',
				}
			# 旧记录已过期或已被使用：先清理其 unique_key 占用，避免插入新记录时触发唯一键冲突
			_release_stale_org_invite_key(unique_key, now_unix)
	except Exception:
		logger.exception('查询复用组织邀请记录失败 | unique_key=%s', unique_key)

	record_id = f"oir_{secrets.token_hex(5)}"
	invite_record = {
		'record_id': record_id,
		'unique_key': unique_key,
		'invite_type': 'register_join',
		'inviter_uid': safe_inviter,
		'anchor_uid': anchor_uid,
		'org_id': safe_org_id,
		'layer_id': layer_id,
		'layer_type': layer_type,
		'role': role,
		'created_at': format_time_text(),
		'expires_at_ts': now_unix + ORG_INVITE_EXPIRE_SECONDS,
		'consumed_at': '',
		'consumed_uid': '',
	}
	insert_result = _insert_org_invite_record(invite_record, unique_key, now_unix)
	if not insert_result.get('success'):
		return {'success': False, 'data': {}, 'message': '邀请记录写入失败'}

	scene = f"oir={record_id}"
	result = generate_platform_qrcode(
		client_platform=client_platform,
		scene=scene,
		page='pages/profile/inviteAccept/inviteAccept',
		width=500,
		is_hyaline=True,
		check_path=False,
		timeout=10,
	)
	if not result.get('success'):
		return {'success': False, 'data': {}, 'message': result.get('message') or '邀请二维码生成失败'}
	return {
		'success': True,
		'data': {
			'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
			'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
			'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
			'scene': scene,
			'record_id': record_id,
		},
		'message': '组织邀请二维码生成成功',
	}


def build_org_invite_info_response(record: Dict[str, Any]) -> Dict[str, Any]:
	"""组装组织邀请信息响应（供扫码落地页展示，无需登录态）"""
	safe_org_id = normalize_org_id(record.get('org_id'))
	org_profile = get_org_profile(safe_org_id)
	layer_type = str(record.get('layer_type', 'child')).strip().lower() or 'child'
	role = str(record.get('role', 'child')).strip().lower() or 'child'
	layer_id = str(record.get('layer_id', '')).strip()
	# 锚点当前所在层快照（供落地页渲染「邀请后的关系图」）；占位值（new_parent/new_child）表示将新建层，无需快照
	source_org_data = None
	if layer_id and layer_id not in ('new_parent', 'new_child'):
		layer_document = get_org_relation_layer_map(safe_org_id, [layer_id]).get(layer_id, {})
		if layer_document:
			source_org_data = {
				'layer_id': layer_id,
				'parent_uids_list': normalize_uid_list(layer_document.get('parent_uids_list')),
				'child_uids_list': normalize_uid_list(layer_document.get('child_uids_list')),
			}
	# 邀请相关成员的公开摘要（供落地页关系图在前端无缓存、未登录时展示头像与姓名）
	member_uid_list = []
	for candidate in [str(record.get('inviter_uid', '')).strip(), str(record.get('anchor_uid', '')).strip()]:
		if candidate:
			member_uid_list.append(candidate)
	if source_org_data:
		for uid in list(source_org_data.get('parent_uids_list') or []) + list(source_org_data.get('child_uids_list') or []):
			safe_member_uid = str(uid or '').strip()
			if safe_member_uid:
				member_uid_list.append(safe_member_uid)
	members = []
	try:
		from modules.profile.service import build_public_user_summary
		members = [build_public_user_summary(uid) for uid in dict.fromkeys(member_uid_list)]
	except Exception:
		logger.exception('构造组织邀请成员摘要失败')

	return {
		'invite_type': str(record.get('invite_type', 'register_join')).strip() or 'register_join',
		'inviter_uid': str(record.get('inviter_uid', '')).strip(),
		'org_id': safe_org_id,
		'org_name': str(org_profile.get('org_name', '')).strip(),
		'org_avatar': str(org_profile.get('avatar', '')).strip(),
		'anchor_uid': str(record.get('anchor_uid', '')).strip(),
		'layer_id': layer_id,
		'layer_type': layer_type,
		'role': role,
		'is_new_layer': layer_id in {'new_parent', 'new_child'},
		'source_org_data': source_org_data,
		'direction_label': _ORG_INVITE_ROLE_LABEL_MAP.get((layer_type, role), '下级'),
		'members': members,
	}


def accept_org_invite(current_uid: str, record_id: str) -> Dict[str, Any]:
	"""已注册用户扫码接受组织邀请：校验通过后直接构建组织关系（二维码即邀请人授权，替代消息中心审批）。"""
	safe_uid = ensure_existing_user_uid(current_uid)
	safe_record_id = str(record_id or '').strip()
	if not safe_uid or not safe_record_id:
		return {'success': False, 'message': '参数不完整', 'data': {}}
	record = get_org_invite_record(safe_record_id)
	if not record:
		return {'success': False, 'message': '邀请已失效或已过期', 'data': {}}
	if str(record.get('consumed_uid', '')).strip():
		return {'success': False, 'message': build_org_invite_used_message(), 'data': {}}
	if str(record.get('invite_type', '') or 'register_join').strip() != 'register_join':
		return {'success': False, 'message': '邀请类型不支持', 'data': {}}
	inviter_uid = str(record.get('inviter_uid', '')).strip()
	safe_org_id = normalize_org_id(record.get('org_id'))
	anchor_uid = str(record.get('anchor_uid', '') or inviter_uid).strip()
	layer_type = str(record.get('layer_type', 'child')).strip().lower() or 'child'
	role = str(record.get('role', 'child')).strip().lower() or 'child'
	if not inviter_uid or not safe_org_id or not anchor_uid:
		return {'success': False, 'message': '邀请数据异常', 'data': {}}
	if inviter_uid == safe_uid or anchor_uid == safe_uid:
		return {'success': False, 'message': '不能加入自己发起的邀请', 'data': {}}

	# 原子抢占：一个邀请码只能被一个人使用，并发扫码时只有第一个请求能抢占成功
	claim_result = claim_org_invite(safe_record_id, safe_uid)
	if not claim_result.get('success'):
		return {'success': False, 'message': claim_result.get('message') or build_org_invite_used_message(), 'data': {}}

	# 以邀请人身份复用添加组织成员的执行逻辑（execute 内部会校验邀请人仍为组织管理员）
	execute_result = execute_add_org_relation_member(inviter_uid, {
		'org_id': safe_org_id,
		'anchor_uid': anchor_uid,
		'direction': layer_type,
		'relation_zone': layer_type,
		'relation_slot': role,
		'add_user_status': 'created',
		'add_user_uid': safe_uid,
	})
	if not execute_result.get('success'):
		# 加入组织失败则释放抢占，邀请码恢复为可用
		release_org_invite(safe_record_id, safe_uid)
		return execute_result

	logger.info('已注册用户扫码接受组织邀请 | inviter=%s | target=%s | org_id=%s | anchor=%s', inviter_uid, safe_uid, safe_org_id, anchor_uid)
	return {'success': True, 'message': '已加入组织', 'data': {'org_id': safe_org_id}}
