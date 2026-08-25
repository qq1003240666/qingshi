"""
Router for family module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('FAMILY')

router = APIRouter()

from modules.family.service import *

@router.post('/get_family_data')
async def get_family_data(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        select_uid = str(request_data.get('select_uid', '')).strip()
        select_family_type = str(request_data.get('select_family_type', '')).strip()
        current_distance = parse_request_int_field(request_data.get('current_distance', 0), default=0)
        relation_chain = request_data.get('relation_chain') or []
        uid_cache = [str(item).strip() for item in (request_data.get('uid_cache') or []) if str(item).strip()]
        display_siblings = bool(request_data.get('display_siblings', True))
        select_child_family_index = parse_request_int_field(request_data.get('select_child_family_index', 0), default=0)
        if not select_uid:
            return build_api_response(400, '缺少 select_uid')
        if select_family_type not in {'parent', 'child'}:
            return build_api_response(400, 'select_family_type 仅支持 parent / child')
        if current_distance is None:
            return build_api_response(400, 'current_distance 格式无效')
        if select_child_family_index is None:
            return build_api_response(400, 'select_child_family_index 格式无效')
        family_uid_document = ensure_family_uid_collation_document(select_uid)
        if not family_uid_document:
            return build_api_response(404, '当前成员族谱索引不存在')
        layer_id = get_selected_family_layer_id(family_uid_document, select_family_type, select_child_family_index)
        if not layer_id:
            return build_api_response(404, '未找到对应家庭层')
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            return build_api_response(404, '家庭层不存在')
        normalized_layer = normalize_family_layer_members(layer_document)
        parent_uids_list = normalized_layer.get('parent_uids_list', [])
        man_uid = str(parent_uids_list[0] if len(parent_uids_list) >= 1 else '').strip()
        woman_uid = str(parent_uids_list[1] if len(parent_uids_list) >= 2 else '').strip()
        child_uids = normalized_layer.get('child_uids_list', []) if isinstance(normalized_layer.get('child_uids_list'), list) else []
        family_data = {
            'man': None,
            'woman': None,
            'childs': [],
        }

        def should_keep_member(member_output: Dict[str, Any]) -> bool:
            if not member_output or not member_output.get('uid'):
                return False
            if member_output['uid'] != select_uid and member_output['uid'] in uid_cache:
                return False
            return can_family_member_be_visible(member_output['uid'], member_output.get('current_distance', 0))

        if man_uid:
            man_output = build_family_member_output(select_family_type, select_uid, man_uid, 'man', current_distance, relation_chain)
            if should_keep_member(man_output):
                family_data['man'] = man_output

        if woman_uid:
            woman_output = build_family_member_output(select_family_type, select_uid, woman_uid, 'woman', current_distance, relation_chain)
            if should_keep_member(woman_output):
                family_data['woman'] = woman_output

        for child_uid in child_uids:
            if select_family_type == 'parent' and not display_siblings and child_uid != select_uid:
                continue
            child_output = build_family_member_output(select_family_type, select_uid, child_uid, 'child', current_distance, relation_chain)
            if should_keep_member(child_output):
                family_data['childs'].append(child_output)
        child_family_count = len(normalize_family_uid_list(family_uid_document.get('child_layer_ids', [])))
        return build_api_response(200, '获取家庭数据成功', {
            'family_data': family_data,
            'child_family_count': child_family_count
        })
    except Exception:
        logger.exception('获取家庭数据接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_all_family_data')
async def get_all_family_data(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        select_uid = str(request_data.get('select_uid', '')).strip()
        if not select_uid:
            return build_api_response(400, '缺少 select_uid')
        if not can_manage_target_user(current_uid, select_uid):
            return build_api_response(500, '没有查看该成员全部家庭关系的权限')
        family_uid_document = ensure_family_uid_collation_document(select_uid)
        if not family_uid_document:
            return build_api_response(404, '当前成员族谱索引不存在')
        parent_layer_ids = normalize_family_uid_list(family_uid_document.get('parent_layer_ids', []))
        child_layer_ids = normalize_family_uid_list(family_uid_document.get('child_layer_ids', []))
        parent_family_data = get_family_layer_document(parent_layer_ids[0]) if parent_layer_ids else {}
        child_family_data = [layer_document for layer_document in [get_family_layer_document(layer_id) for layer_id in child_layer_ids] if layer_document]
        return build_api_response(200, '获取全部家庭关系成功', {
            'parent_family_data': parent_family_data,
            'child_family_data': child_family_data
        })
    except Exception:
        logger.exception('获取全部家庭关系接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/edit_user_family_privacy_setting')
async def edit_user_family_privacy_setting(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('uid', '')).strip()
        privacy_setting = normalize_family_privacy_setting(request_data.get('privacy_setting', {}))
        if not target_uid:
            return build_api_response(400, '缺少 uid')
        if not can_manage_target_user(current_uid, target_uid):
            return build_api_response(500, '没有修改该成员族谱隐私设置的权限')
        ensure_family_uid_collation_document(target_uid)
        update_result = db_operator.update_one(
            'family_uid_collation_layer',
            {'uid': target_uid},
            {'privacy_setting': privacy_setting},
            upsert=False,
            use_set=True
        )
        if not update_result['success']:
            return build_api_response(500, '修改族谱隐私设置失败')
        return build_api_response(200, '修改族谱隐私设置成功', {
            'uid': target_uid,
            'privacy_setting': privacy_setting
        })
    except Exception:
        logger.exception('修改族谱隐私设置接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_user_family_privacy_setting')
async def get_user_family_privacy_setting_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('uid', '')).strip()
        if not target_uid:
            return build_api_response(400, '缺少 uid')
        if not can_manage_target_user(current_uid, target_uid):
            return build_api_response(500, '没有查询该成员族谱隐私设置的权限')
        family_uid_document = ensure_family_uid_collation_document(target_uid)
        privacy_setting = normalize_family_privacy_setting(family_uid_document.get('privacy_setting', {}))
        return build_api_response(200, '获取族谱隐私设置成功', {
            'uid': target_uid,
            'privacy_setting': privacy_setting
        })
    except Exception:
        logger.exception('获取族谱隐私设置接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_family_career_access')
async def get_family_career_access(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        if not target_uid:
            return build_api_response(400, '缺少目标用户')
        access = resolve_family_career_access(current_uid, target_uid)
        return build_api_response(200, 'success', {
            'mode': str(access.get('mode', 'denied') or 'denied'),
            'share_id': str(access.get('share_id', '') or ''),
            'message': str(access.get('message', '') or ''),
        })
    except Exception:
        logger.exception('获取族谱成员生涯访问方式接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/send_add_family_member')
async def send_add_family_member(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        from_uid = str(request_data.get('from_uid', '') or current_uid).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        family_type = str(request_data.get('family_type', '')).strip()
        relationship = str(request_data.get('relationship', '')).strip()
        family_id = str(request_data.get('family_id', '')).strip()
        add_user_status = str(request_data.get('add_user_status', '')).strip()
        add_user_uid = str(request_data.get('add_user_uid', '')).strip()
        tmp_user_data = request_data.get('tmp_user_data', {}) if isinstance(request_data.get('tmp_user_data'), dict) else {}
        if not from_uid or not target_uid or family_type not in {'parent', 'child'} or relationship not in {'man', 'woman', 'child'}:
            return build_api_response(400, '添加家庭成员参数不完整')
        if not can_manage_target_user(current_uid, from_uid):
            return build_api_response(500, '没有发送家庭成员添加申请的权限')
        if from_uid == target_uid:
            return build_api_response(400, '不能将自己添加为家庭成员')
        validate_result = validate_add_family_member_request(
            from_uid,
            family_type,
            str(request_data.get('from_family_type', '') or family_type).strip(),
            relationship,
            family_id,
            add_user_status or ('tmp' if tmp_user_data else 'Created'),
            add_user_uid,
            tmp_user_data
        )
        if not validate_result['success']:
            return build_api_response(400, validate_result['message'])
        source_family_data = validate_result.get('data', {}).get('source_family_data', {}) if isinstance(validate_result.get('data', {}), dict) else {}
        normalized_tmp_user_data = validate_result.get('data', {}).get('tmp_user_data', {}) if isinstance(validate_result.get('data', {}), dict) else {}
        text_audit_result = audit_text_fields_before_save(from_uid, 'send_add_family_member', {
            'username': normalized_tmp_user_data.get('username', ''),
            'nickname': normalized_tmp_user_data.get('nickname', '')
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        payload_data = {
            'send_uid': str(request_data.get('send_uid', '') or current_uid).strip(),
            'from_uid': from_uid,
            'target_uid': target_uid,
            'family_id': family_id,
            'is_new_family': family_id == 'new_child_family' or not family_id,
            'source_family_data': source_family_data,
            'add_user_status': add_user_status or ('tmp' if normalized_tmp_user_data else 'Created'),
            'add_user_uid': add_user_uid,
            'family_type': family_type,
            'from_family_type': str(request_data.get('from_family_type', '') or family_type).strip(),
            'form_role': str(request_data.get('form_role', '')).strip() or resolve_from_family_role(from_uid, source_family_data, family_type),
            'add_role': str(request_data.get('add_role', '') or relationship).strip(),
            'appellation': str(request_data.get('appellation', '')).strip() or build_add_family_appellation(family_type, relationship),
            'relationship': relationship,
            'tmp_user_data': normalized_tmp_user_data,
        }
        message_document = build_add_family_member_message(current_uid, payload_data)
        existing_message = db_operator.find_one('messages', {'biz_key': message_document['biz_key'], 'executed_status': False})
        if existing_message['success'] and existing_message['data']:
            return build_api_response(400, '已存在待处理的添加家庭成员申请')
        if not db_operator.insert_one('messages', message_document)['success']:
            return build_api_response(500, '发送添加家庭成员申请失败')
        return build_api_response(200, '已发送添加家庭成员申请', {'message_id': message_document['message_id']})
    except Exception:
        logger.exception('发送添加家庭成员申请接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/send_delete_family_member')
async def send_delete_family_member(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        from_uid = str(request_data.get('from_uid', '') or current_uid).strip()
        delete_uid = str(request_data.get('delete_uid', '')).strip()
        family_type = str(request_data.get('family_type', '')).strip()
        relationship = str(request_data.get('relationship', '')).strip()
        family_id = str(request_data.get('family_id', '')).strip()
        if not from_uid or not delete_uid or family_type not in {'parent', 'child'} or relationship not in {'man', 'woman', 'child'}:
            return build_api_response(400, '删除家庭成员参数不完整')
        if not can_manage_target_user(current_uid, from_uid):
            return build_api_response(500, '没有发送删除家庭成员申请的权限')
        source_family_data = build_family_source_snapshot(from_uid, family_id, family_type)
        delete_userinfo = get_userinfo_by_uid(delete_uid)
        payload_data = {
            'send_uid': str(request_data.get('send_uid', '') or current_uid).strip(),
            'from_uid': from_uid,
            'family_id': family_id,
            'source_family_data': source_family_data,
            'del_user_uid': delete_uid,
            'del_user_data': delete_userinfo if isinstance(delete_userinfo, dict) else {},
            'delete_uid': delete_uid,
            'target_uid': delete_uid,
            'family_type': family_type,
            'from_family_type': str(request_data.get('from_family_type', '') or family_type).strip(),
            'form_role': str(request_data.get('form_role', '')).strip() or resolve_from_family_role(from_uid, source_family_data, family_type),
            'add_role': str(request_data.get('add_role', '') or relationship).strip(),
            'appellation': str(request_data.get('appellation', '')).strip() or build_add_family_appellation(family_type, relationship),
            'relationship': relationship,
        }
        message_document = build_delete_family_member_message(current_uid, payload_data)
        existing_message = db_operator.find_one('messages', {'biz_key': message_document['biz_key'], 'executed_status': False})
        if existing_message['success'] and existing_message['data']:
            return build_api_response(400, '已存在待处理的删除家庭成员申请')
        if not db_operator.insert_one('messages', message_document)['success']:
            return build_api_response(500, '发送删除家庭成员申请失败')
        return build_api_response(200, '已发送删除家庭成员申请', {'message_id': message_document['message_id']})
    except Exception:
        logger.exception('发送删除家庭成员申请接口执行失败')
        return build_api_response(500, '内部错误')
