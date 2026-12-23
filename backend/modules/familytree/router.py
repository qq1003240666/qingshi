"""
Router for familytree module.
统一使用 /family_tree 前缀。
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('FAMILYTREE')

router = APIRouter(prefix='/family_tree')

from modules.familytree.service import *

@router.post('/get_family_data')
async def get_family_data(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        select_uid = str(request_data.get('select_uid', '')).strip()
        root_uid = str(request_data.get('root_uid', '')).strip()
        root_birthday = str(request_data.get('root_birthday', '')).strip()
        select_family_type = str(request_data.get('select_family_type', '')).strip()
        current_distance = parse_request_int_field(request_data.get('current_distance', 0), default=0)
        relation_chain = request_data.get('relation_chain') or []
        relation_ranks = request_data.get('relation_ranks') or []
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
            if select_family_type == 'parent':
                return build_api_response(404, '暂未添加父母关系')
            return build_api_response(404, '暂未添加配偶或子女关系')
        layer_document = get_family_layer_document(layer_id)
        if not layer_document:
            return build_api_response(404, '家庭层不存在')
        normalized_layer = normalize_family_layer_members(layer_document)
        parent_uids_list = normalized_layer.get('parent_uids_list', [])
        man_uid = str(parent_uids_list[0] if len(parent_uids_list) >= 1 else '').strip()
        woman_uid = str(parent_uids_list[1] if len(parent_uids_list) >= 2 else '').strip()
        child_uids = normalized_layer.get('child_uids_list', []) if isinstance(normalized_layer.get('child_uids_list'), list) else []
        # 一次性批量取本家庭层所有成员信息，避免逐个成员重复查库；同时生成同层排行供称谓计算使用
        member_userinfo_map = get_userinfos_by_uids([root_uid, select_uid, man_uid, woman_uid] + child_uids)
        root_userinfo = dict(member_userinfo_map.get(root_uid) or {})
        # 前端已缓存根节点生日时以传入值为准，保证同辈“哥/弟/姐/妹”始终以“我”为基准
        if root_birthday:
            root_userinfo['birthday'] = root_birthday
        sibling_rank_map = build_sibling_rank_map(child_uids, member_userinfo_map)
        family_data = {
            'man': None,
            'woman': None,
            'childs': [],
        }

        def should_keep_member(member_output: Dict[str, Any]) -> bool:
            if not member_output or not member_output.get('uid'):
                return False
            return can_family_member_be_visible(member_output['uid'], member_output.get('current_distance', 0))

        if man_uid:
            man_output = build_family_member_output(select_family_type, select_uid, man_uid, 'man', current_distance, relation_chain,
                                                    relation_ranks=relation_ranks, root_userinfo=root_userinfo,
                                                    member_userinfo=member_userinfo_map.get(man_uid),
                                                    sibling_rank_map=sibling_rank_map, userinfo_map=member_userinfo_map)
            if should_keep_member(man_output):
                family_data['man'] = man_output

        if woman_uid:
            woman_output = build_family_member_output(select_family_type, select_uid, woman_uid, 'woman', current_distance, relation_chain,
                                                      relation_ranks=relation_ranks, root_userinfo=root_userinfo,
                                                      member_userinfo=member_userinfo_map.get(woman_uid),
                                                      sibling_rank_map=sibling_rank_map, userinfo_map=member_userinfo_map)
            if should_keep_member(woman_output):
                family_data['woman'] = woman_output

        for child_uid in child_uids:
            if select_family_type == 'parent' and not display_siblings and child_uid != select_uid:
                continue
            child_output = build_family_member_output(select_family_type, select_uid, child_uid, 'child', current_distance, relation_chain,
                                                      relation_ranks=relation_ranks, root_userinfo=root_userinfo,
                                                      member_userinfo=member_userinfo_map.get(child_uid),
                                                      sibling_rank_map=sibling_rank_map, userinfo_map=member_userinfo_map)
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

@router.post('/set_primary_child_family')
async def set_primary_child_family_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('uid', '')).strip()
        family_id = str(request_data.get('family_id', '')).strip()
        if not target_uid or not family_id:
            return build_api_response(400, '缺少 uid 或 family_id')
        # 允许本人或具有管理权限的用户调整
        if not can_manage_target_user(current_uid, target_uid):
            return build_api_response(500, '没有调整该成员子家庭顺序的权限')
        result = set_primary_child_family(target_uid, family_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '调整失败'))
        return build_api_response(200, result.get('message', '设为主要子家庭成功'), result.get('data', {}))
    except Exception:
        logger.exception('设为主要子家庭接口执行失败')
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

@router.post('/get_family_userinfo_access')
async def get_family_userinfo_access(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        if not target_uid:
            return build_api_response(400, '缺少目标用户')
        access = resolve_family_userinfo_access(current_uid, target_uid)
        return build_api_response(200, 'success', {
            'allowed': bool(access.get('allowed')),
            'message': str(access.get('message', '') or ''),
        })
    except Exception:
        logger.exception('获取族谱成员个人信息访问方式接口执行失败')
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
            # 所有 new_ 占位符（new_parent / new_child / new_child_family）都视为新建家庭层，
            # 让 apply_add_family_member_action 走新建分支而不是查发起人 collation
            'is_new_family': family_id in {'new_child_family', 'new_parent', 'new_child'} or not family_id,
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
        # 仅当存在"审批中（message_status=approval）"的同 biz_key 消息才算冲突；
        # error/approved/refuse 等终态消息不阻拦重发（executed_status=False 但 message_status=error 的失败消息也能重发）
        existing_message = db_operator.find_one('messages', {'biz_key': message_document['biz_key'], 'message_status': 'approval'})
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
        # 消息文档只保留展示需要的字段，避免完整用户文档（含敏感信息）持久化到 messages
        slim_delete_userinfo = {
            'uid': delete_uid,
            'nickname': str(delete_userinfo.get('nickname', '')).strip() if isinstance(delete_userinfo, dict) else '',
            'avatar': str(delete_userinfo.get('avatar', '') or delete_userinfo.get('avatar_url', '')).strip() if isinstance(delete_userinfo, dict) else '',
            'gender': int(delete_userinfo.get('gender', delete_userinfo.get('gender_index', 0)) or 0) if isinstance(delete_userinfo, dict) else 0,
            'birthday': str(delete_userinfo.get('birthday', '')).strip() if isinstance(delete_userinfo, dict) else '',
        }
        payload_data = {
            'send_uid': str(request_data.get('send_uid', '') or current_uid).strip(),
            'from_uid': from_uid,
            'family_id': family_id,
            'source_family_data': source_family_data,
            'del_user_uid': delete_uid,
            'del_user_data': slim_delete_userinfo,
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
        # 仅当存在"审批中（message_status=approval）"的同 biz_key 消息才算冲突；终态消息不阻拦重发
        existing_message = db_operator.find_one('messages', {'biz_key': message_document['biz_key'], 'message_status': 'approval'})
        if existing_message['success'] and existing_message['data']:
            return build_api_response(400, '已存在待处理的删除家庭成员申请')
        if not db_operator.insert_one('messages', message_document)['success']:
            return build_api_response(500, '发送删除家庭成员申请失败')
        return build_api_response(200, '已发送删除家庭成员申请', {'message_id': message_document['message_id']})
    except Exception:
        logger.exception('发送删除家庭成员申请接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/generate_invite_qrcode')
async def generate_invite_qrcode(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        anchor_uid = str(request_data.get('anchor_uid', '') or '').strip()
        family_id = str(request_data.get('family_id', '')).strip()
        family_type = str(request_data.get('family_type', '')).strip()
        relationship = str(request_data.get('relationship', '')).strip()
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        if not family_id or family_type not in {'parent', 'child'} or relationship not in {'man', 'woman', 'child'}:
            return build_api_response(400, '邀请参数不完整')
        result = generate_family_invite_qrcode(current_uid, anchor_uid, family_id, family_type, relationship, client_platform)
        if not result.get('success'):
            # 管理权限不足 → 400（业务层拦截，前端 toast 展示文案；403 在 request.js 里会被当成登录失效清鉴权）
            status_code = int(result.get('code') or 400)
            return build_api_response(status_code, result.get('message') or '邀请二维码生成失败', result.get('data', {}))
        return build_api_response(200, result.get('message') or '邀请二维码生成成功', result.get('data', {}))
    except Exception:
        logger.exception('生成家庭邀请二维码接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_invite_info')
async def get_invite_info(request_data: dict = Body(...)):
    """扫码进入 login/register 页后，前端用 record_id 反查完整邀请信息（无需登录态）

    返回字段：
    - invite_type: register_join（邀请注册加入家庭） / tmp_replace（虚拟用户替换）
    - 基础邀请信息：record_id, inviter_uid, family_id, family_type, role, family_role, invite_code, created_at
    - family_layer_data：register_join 且 family_id 非 new_xxx 占位时，附带返回 family_layer 文档
    - tmp_user_info / tmp_user_family_preview：tmp_replace 时附带返回虚拟用户资料 + 家庭关系预览
    """
    try:
        record_id = str(request_data.get('record_id', '')).strip()
        if not record_id:
            return build_api_response(400, '缺少 record_id')
        record = get_family_invite_record(record_id)
        if not record:
            return build_api_response(404, '邀请记录不存在或已过期')
        if str(record.get('consumed_uid', '')).strip():
            # 一个邀请只能被一个人使用：扫码时即拦截已消费的邀请码
            return build_api_response(400, build_invite_used_message())
        invite_type = str(record.get('invite_type', '') or 'register_join').strip()
        family_id = str(record.get('family_id', '')).strip()

        # 公共字段
        response_data = {
            'record_id': str(record.get('record_id', '')).strip(),
            'invite_type': invite_type,
            'inviter_uid': str(record.get('inviter_uid', '')).strip(),
            # 锚点成员（被修改关系的成员）：代管场景下与邀请人不同，落地页关系图预览的占位层合成与高亮依赖该字段
            'anchor_uid': str(record.get('anchor_uid', '') or record.get('inviter_uid', '')).strip(),
            'family_id': family_id,
            'family_type': str(record.get('family_type', '')).strip(),
            'role': str(record.get('role', '')).strip(),
            'family_role': str(record.get('family_role', '')).strip(),
            'tmp_uid': str(record.get('tmp_uid', '')).strip(),
            'invite_code': str(record.get('invite_code', '')).strip(),
            'created_at': str(record.get('created_at', '')).strip(),
            'family_layer_data': None,
            'members': [],
            'tmp_user_info': None,
            'tmp_user_family_preview': None,
        }

        # register_join: 真实 family_id 时附带 family_layer
        if invite_type == 'register_join' and family_id and family_id not in ('new_parent', 'new_child'):
            layer_doc = get_family_layer_document(family_id)
            if layer_doc:
                response_data['family_layer_data'] = {
                    'layer_id': str(layer_doc.get('layer_id', '')).strip(),
                    'parent_uids_list': layer_doc.get('parent_uids_list', []),
                    'child_uids_list': layer_doc.get('child_uids_list', []),
                }

        # 邀请相关成员的公开摘要（供落地页关系图在前端无缓存、未登录时展示头像与姓名）
        try:
            from modules.profile.service import build_public_user_summary
            member_uid_list = []
            for candidate in [response_data['inviter_uid'], str(record.get('anchor_uid', '')).strip()]:
                if candidate:
                    member_uid_list.append(candidate)
            layer_info = response_data.get('family_layer_data') or {}
            for uid in list(layer_info.get('parent_uids_list') or []) + list(layer_info.get('child_uids_list') or []):
                safe_uid = str(uid or '').strip()
                if safe_uid:
                    member_uid_list.append(safe_uid)
            response_data['members'] = [build_public_user_summary(uid) for uid in dict.fromkeys(member_uid_list)]
        except Exception:
            logger.exception('构造家庭邀请成员摘要失败')

        # tmp_replace: 附带虚拟用户资料 + 家庭关系预览
        if invite_type == 'tmp_replace':
            tmp_uid = str(record.get('tmp_uid', '')).strip()
            if tmp_uid:
                try:
                    from modules.profile.service import build_public_user_summary, build_tmp_user_invite_family_preview
                    response_data['tmp_user_info'] = build_public_user_summary(tmp_uid)
                    response_data['tmp_user_family_preview'] = build_tmp_user_invite_family_preview(tmp_uid)
                except Exception:
                    logger.exception('构造虚拟用户预览失败 | tmp_uid=%s', tmp_uid)

        return build_api_response(200, '邀请信息获取成功', response_data)
    except Exception:
        logger.exception('查询家庭邀请信息接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/accept_invite')
async def accept_invite(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """已注册用户扫码接受家庭邀请（需登录态）：校验通过直接构建家庭关系，无需审批。"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'invite')
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        result = accept_family_invite(current_uid, str(request_data.get('record_id', '')).strip())
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('接受家庭邀请接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/generate_replace_invite_qrcode')
async def generate_replace_invite_qrcode(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """为虚拟临时用户生成替换二维码（场景 5）

    入参：tmp_uid（虚拟用户 uid）, client_platform, replace_mode（new_user/existing_user，默认 new_user）
    出参：qr_code_base64, scene, record_id, tmp_uid, replace_mode, family_id, family_type, role, family_role
    """
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        tmp_uid = str(request_data.get('tmp_uid', '')).strip()
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        replace_mode = str(request_data.get('replace_mode', '') or 'new_user').strip()
        if not tmp_uid:
            return build_api_response(400, '缺少 tmp_uid')
        result = generate_family_replace_invite_qrcode(current_uid, tmp_uid, client_platform, replace_mode)
        if not result.get('success'):
            return build_api_response(500, result.get('message') or '替换二维码生成失败', result.get('data', {}))
        return build_api_response(200, result.get('message') or '替换二维码生成成功', result.get('data', {}))
    except Exception:
        logger.exception('生成虚拟用户替换二维码接口执行失败')
        return build_api_response(500, '内部错误')
