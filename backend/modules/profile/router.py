"""
Router for profile module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('PROFILE')

router = APIRouter()

from modules.profile.service import *
from modules.profile.h5_qr_login import create_h5_login_ticket, confirm_h5_login_ticket, query_h5_login_ticket
from modules.common.service import build_upload_file_status as build_profile_upload_file_status
from modules.common.service import normalize_media_type as normalize_profile_media_type
from shared.user_lookup import can_manage_target_user, format_userinfo_manage_data, get_user_auth_by_uid, get_userinfos_by_uids


def resolve_client_platform_from_request(request: Request, request_data: Optional[dict] = None) -> str:
    """解析客户端平台，用于按平台隔离 refresh_token（多端同时登录）。

    优先级：请求头 X-Client-Platform > 请求体 client_platform/platform > unknown。
    """
    header_platform = str(request.headers.get('x-client-platform', '') or '').strip()
    body_data = request_data or {}
    body_platform = str(body_data.get('client_platform', '') or body_data.get('platform', '')).strip()
    return normalize_client_platform(header_platform or body_platform)


@router.post('/login/wxlogin')
async def wx_login(request: Request, request_data: dict = Body(...)):
    try:
        session_result = get_wechat_session(request_data.get('code', ''))
        if not session_result['success']:
            return build_api_response(500, session_result['message'])
        invite_code = str(request_data.get('invite_code', '')).strip()
        parent_layer_ids = request_data.get('parent_layer_ids') or []
        child_layer_ids = request_data.get('child_layer_ids') or []
        replace_uid = str(request_data.get('replace_uid', '')).strip()
        replace_secret = str(request_data.get('replace_secret', '')).strip()
        family_invite = str(request_data.get('family_invite', '')).strip()
        client_platform = resolve_client_platform_from_request(request, request_data)
        return handle_third_party_login('wx_mini', 'wx_openid', session_result['data']['openid'], invite_code, parent_layer_ids, child_layer_ids, replace_uid, replace_secret, family_invite, client_platform)
    except Exception:
        logger.exception('微信登录接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/login/h5_qr_create')
async def h5_qr_create(request: Request, request_data: dict = Body(...)):
    """H5 扫码登录：生成一次性 ticket 与小程序码（免登录）"""
    try:
        client_platform = resolve_client_platform_from_request(request, request_data) or 'h5'
        return create_h5_login_ticket(client_platform)
    except Exception:
        logger.exception('生成扫码登录凭证失败')
        return build_api_response(500, '内部错误')


@router.post('/login/h5_qr_query')
async def h5_qr_query(request_data: dict = Body(...)):
    """H5 扫码登录：轮询确认状态，确认后一次性下发登录态（免登录）"""
    try:
        return query_h5_login_ticket(request_data.get('ticket_id', ''))
    except Exception:
        logger.exception('查询扫码登录状态失败')
        return build_api_response(500, '内部错误')


@router.post('/login/h5_qr_confirm')
async def h5_qr_confirm(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """小程序内确认 H5 登录（需已登录小程序）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        return confirm_h5_login_ticket(current_uid, request_data.get('ticket_id', ''))
    except Exception:
        logger.exception('确认扫码登录失败')
        return build_api_response(500, '内部错误')

@router.post('/login/dylogin')
async def dy_login(request: Request, request_data: dict = Body(...)):
    try:
        session_result = get_toutiao_session(request_data.get('code', ''), request_data.get('anonymous_code', ''))
        if not session_result['success']:
            return build_api_response(500, session_result['message'])
        invite_code = str(request_data.get('invite_code', '')).strip()
        parent_layer_ids = request_data.get('parent_layer_ids') or []
        child_layer_ids = request_data.get('child_layer_ids') or []
        replace_uid = str(request_data.get('replace_uid', '')).strip()
        replace_secret = str(request_data.get('replace_secret', '')).strip()
        family_invite = str(request_data.get('family_invite', '')).strip()
        client_platform = resolve_client_platform_from_request(request, request_data)
        return handle_third_party_login('dy_mini', 'dy_openid', session_result['data']['openid'], invite_code, parent_layer_ids, child_layer_ids, replace_uid, replace_secret, family_invite, client_platform)
    except Exception:
        logger.exception('抖音登录接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/login/sms_send')
async def sms_send(request_data: dict = Body(...)):
    try:
        phone = str(request_data.get('phone', '')).strip()
        scene = str(request_data.get('scene', '')).strip()
        if scene not in (SMS_SCENE_LOGIN, SMS_SCENE_REGISTER, SMS_SCENE_BIND, SMS_SCENE_UNBIND):
            return build_api_response(400, '无效的验证码场景')
        result = send_sms_verification_code(phone, scene)
        if result.get('success'):
            return build_api_response(200, result.get('message', '验证码已发送'))
        return build_api_response(400, result.get('message', '验证码发送失败'))
    except Exception:
        logger.exception('短信验证码发送接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/login/sms_login')
async def sms_login(request: Request, request_data: dict = Body(...)):
    try:
        phone = str(request_data.get('phone', '')).strip()
        code = str(request_data.get('code', '')).strip()
        verify_result = verify_sms_code(phone, code, SMS_SCENE_LOGIN)
        if not verify_result.get('success'):
            return build_api_response(400, verify_result.get('message', '验证码校验失败'))
        return handle_phone_login(phone, client_platform=resolve_client_platform_from_request(request, request_data))
    except Exception:
        logger.exception('短信登录接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/login/sms_register')
async def sms_register(request: Request, request_data: dict = Body(...)):
    try:
        phone = str(request_data.get('phone', '')).strip()
        code = str(request_data.get('code', '')).strip()
        verify_result = verify_sms_code(phone, code, SMS_SCENE_REGISTER)
        if not verify_result.get('success'):
            return build_api_response(400, verify_result.get('message', '验证码校验失败'))
        invite_code = str(request_data.get('invite_code', '')).strip()
        family_invite = str(request_data.get('family_invite', '')).strip()
        return handle_phone_register(phone, invite_code, family_invite, client_platform=resolve_client_platform_from_request(request, request_data))
    except Exception:
        logger.exception('短信注册接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/login/sms_bind')
async def sms_bind(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        operator_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        phone = str(request_data.get('phone', '')).strip()
        code = str(request_data.get('code', '')).strip()
        if not target_uid or not phone or not code:
            return build_api_response(400, '参数不完整')
        if not target_uid.startswith('1'):
            return build_api_response(400, '仅正式用户可绑定手机号')
        if target_uid != operator_uid and not can_manage_target_user(operator_uid, target_uid):
            return build_api_response(400, '无权操作该账号')
        verify_result = verify_sms_code(phone, code, SMS_SCENE_BIND)
        if not verify_result.get('success'):
            return build_api_response(400, verify_result.get('message', '验证码校验失败'))
        return handle_phone_bind(target_uid, phone)
    except Exception:
        logger.exception('手机号绑定接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/login/sms_unbind')
async def sms_unbind(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        operator_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        phone = str(request_data.get('phone', '')).strip()
        code = str(request_data.get('code', '')).strip()
        if not target_uid or not phone or not code:
            return build_api_response(400, '参数不完整')
        if not target_uid.startswith('1'):
            return build_api_response(400, '仅正式用户可解绑手机号')
        if target_uid != operator_uid and not can_manage_target_user(operator_uid, target_uid):
            return build_api_response(400, '无权操作该账号')
        target_auth_data = get_user_auth_by_uid(target_uid) or {}
        if str(target_auth_data.get('phone', '')).strip() != phone:
            return build_api_response(400, '手机号与当前绑定不一致')
        verify_result = verify_sms_code(phone, code, SMS_SCENE_UNBIND)
        if not verify_result.get('success'):
            return build_api_response(400, verify_result.get('message', '验证码校验失败'))
        return handle_phone_unbind(target_uid)
    except Exception:
        logger.exception('手机号解绑接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_tmp_user_replace_invite_info')
async def get_tmp_user_replace_invite_info(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_uid = str(request_data.get('target_uid', '')).strip()
        if not target_uid:
            return build_api_response(400, '缺少 target_uid')
        invite_result = get_or_create_tmp_user_replace_invite(current_uid, target_uid)
        if not invite_result.get('success'):
            return build_api_response(500, invite_result.get('message', '获取替换邀请失败'))
        return build_api_response(200, invite_result.get('message', '获取替换邀请成功'), invite_result.get('data', {}))
    except Exception:
        logger.exception('获取临时成员替换邀请接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/validate_tmp_user_replace_invite')
async def validate_tmp_user_replace_invite_api(request_data: dict = Body(...)):
    try:
        target_uid = str(request_data.get('uid', '') or request_data.get('target_uid', '')).strip()
        invite_secret = str(request_data.get('secret', '') or request_data.get('invite_secret', '')).strip()
        validate_result = validate_tmp_user_replace_invite(target_uid, invite_secret)
        if not validate_result.get('success'):
            return build_api_response(400, validate_result.get('message', '邀请校验失败'))
        return build_api_response(200, validate_result.get('message', '邀请校验成功'), validate_result.get('data', {}))
    except Exception:
        logger.exception('校验临时成员替换邀请接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/edit_userinfo')
async def edit_userinfo(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        raw_edit_dict = request_data.get('edit_dict', {}) if isinstance(request_data.get('edit_dict'), dict) else {}
        edit_user_uid = str(request_data.get('edit_user_uid', '')).strip()
        safe_edit_dict = normalize_edit_userinfo_data(raw_edit_dict)
        if not edit_user_uid:
            return build_api_response(400, '缺少 edit_user_uid')
        if not safe_edit_dict and 'manage_uids' not in raw_edit_dict:
            return build_api_response(400, '缺少有效的 edit_dict')
        if not can_manage_target_user(current_uid, edit_user_uid):
            return build_api_response(500, '没有针对此用户的修改权限')

        target_collection = 'tmp_user_profile' if is_tmp_user_uid(edit_user_uid) else 'user_profile'
        target_userinfo = get_userinfo_by_uid(edit_user_uid)
        if not target_userinfo:
            return build_api_response(404, '用户不存在')
        if 'manage_uids' in raw_edit_dict:
            manage_uid_result = normalize_manage_uids_for_edit(raw_edit_dict.get('manage_uids'), edit_user_uid, current_uid)
            if not manage_uid_result['success']:
                return build_api_response(400, manage_uid_result['message'], manage_uid_result.get('data', {}))
            safe_edit_dict['manage_uids'] = manage_uid_result['data']['manage_uids']
        if 'birthday' in safe_edit_dict or 'deathday' in safe_edit_dict:
            next_userinfo = {
                **target_userinfo,
                'birthday': safe_edit_dict.get('birthday', target_userinfo.get('birthday', '')),
                'deathday': safe_edit_dict.get('deathday', target_userinfo.get('deathday', ''))
            }
            timeline_date_check = validate_user_career_timeline_date_range(edit_user_uid, next_userinfo)
            if not timeline_date_check['success']:
                return build_api_response(400, timeline_date_check['message'], {'invalid_events': timeline_date_check.get('invalid_events', [])})
        # 家庭关系回环校验：改性别/生日时，校验已有家庭关系是否仍满足约束
        # （如已是某家庭丈夫则禁止改性别；改生日后父母-子女年龄差≥14、伴侣/兄弟姐妹年龄差≤30）
        if 'gender' in safe_edit_dict or 'birthday' in safe_edit_dict:
            family_next_userinfo = {**target_userinfo}
            if 'gender' in safe_edit_dict:
                family_next_userinfo['gender'] = safe_edit_dict['gender']
            if 'birthday' in safe_edit_dict:
                family_next_userinfo['birthday'] = safe_edit_dict['birthday']
            from modules.familytree.service import validate_userinfo_change_against_family
            family_check = validate_userinfo_change_against_family(edit_user_uid, family_next_userinfo)
            if not family_check['success']:
                return build_api_response(400, family_check['message'], family_check.get('data', {}))
        text_audit_result = audit_text_fields_before_save(edit_user_uid, 'edit_userinfo', {
            'nickname': safe_edit_dict.get('nickname', ''),
            'bio': safe_edit_dict.get('bio', ''),
            'label': ' '.join(safe_edit_dict.get('label', [])) if isinstance(safe_edit_dict.get('label'), list) else ''
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))

        update_result = db_operator.update_one(target_collection, {'uid': edit_user_uid}, safe_edit_dict, upsert=False, use_set=True)
        if not update_result['success']:
            return build_api_response(500, '修改用户信息失败')
        latest_userinfo = get_userinfo_by_uid(edit_user_uid)
        return build_api_response(200, '修改用户信息成功', latest_userinfo)
    except Exception:
        logger.exception('修改用户信息接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_my_upload_files')
async def get_my_upload_files(request_data: Optional[dict] = Body(default=None), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        safe_request_data = request_data if isinstance(request_data, dict) else {}
        try:
            page = int(safe_request_data.get('page') or 1)
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = int(safe_request_data.get('page_size') or 20)
        except (TypeError, ValueError):
            page_size = 20
        page = max(page, 1)
        page_size = min(max(page_size, 1), 50)
        skip = (page - 1) * page_size
        # 过滤掉 biz_type=homepage（个人主页 ZIP 包和重打包静态文件只在个人主页模块管理，不在存储相册展示/图片列表中显示）
        # time_capsule 不返回 url；其他类型必须有 url 才展示。过滤条件下推到数据库，保证分页 offset 与返回条数一致
        upload_file_query = {
            'uid': current_uid,
            'biz_type': {'$ne': 'homepage'},
            '$or': [
                {'biz_type': 'time_capsule'},
                {'url': {'$type': 'string', '$ne': ''}},
            ],
        }
        result = db_operator.find_many(
            'upload_files',
            query=upload_file_query,
            sort=[('created_at', -1)],
            limit=page_size + 1,
            skip=skip,
        )
        if not result['success']:
            return build_api_response(500, '查询用户文件失败')
        raw_items = result.get('data') or []
        upload_file_list = []
        # DB 查询条件已经排除了 homepage 和 url 为空的非 time_capsule 记录，
        # 这里再保留一次兜底过滤防止脏数据漏进来；但 has_more 必须基于最终返回条数判断，
        # 不能用 DB 原始返回——否则 continue 掉几条之后 offset 对不上，前端会翻错页。
        has_more = False
        for idx, item in enumerate(raw_items):
            # 已经收集够 page_size 条合格记录 → 剩下的直接用来判断 has_more，不再 append
            if len(upload_file_list) >= page_size:
                has_more = True
                break
            biz_type = str(item.get('biz_type', '')).strip()
            file_url = str(item.get('url', '')).strip()
            if biz_type != 'time_capsule' and not file_url:
                continue
            content_type = str(item.get('content_type', '')).strip().lower()
            file_ext = str(item.get('file_ext', '')).strip().lower()
            usage_status = resolve_upload_file_usage_status(item)
            audit_status = resolve_upload_file_audit_status(item)
            upload_file_list.append({
                'upload_file_id': str(item.get('upload_file_id', '')).strip(),
                'of_uid': str(item.get('of_uid', '')).strip(),
                'usage_status': usage_status,
                'audit_status': audit_status,
                'status': build_profile_upload_file_status(usage_status, audit_status),
                'url': '' if biz_type == 'time_capsule' else file_url,
                'file_name': str(item.get('file_name', '')).strip(),
                'file_ext': file_ext,
                'content_type': content_type,
                'file_size': int(item.get('file_size', 0) or 0),
                'biz_type': biz_type,
                'media_type': normalize_profile_media_type(content_type, file_ext),
                'is_masked': biz_type == 'time_capsule',
                'created_at': item.get('created_at')
            })
        # DB 返回的 page_size+1 条全被 continue 掉也走不到 break → 重新算 has_more
        if len(upload_file_list) < page_size and not has_more:
            has_more = len(raw_items) > len(upload_file_list)
        return build_api_response(200, '获取用户文件成功', {
            'list': upload_file_list,
            'page': page,
            'page_size': page_size,
            'has_more': has_more,
        })
    except Exception:
        logger.exception('获取用户文件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_userinfos')
async def get_userinfos_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """批量查用户资料，一次请求返回多份资料。

    前端场景：列表页拿到一批 uid 后不应该再 N 次并发调 /get_userinfo（容易撞限流），
    统一走这里一次拿齐，再逐个塞进 userCache。
    """
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        raw_uids = request_data.get('uids') or request_data.get('uid_list') or []
        if not isinstance(raw_uids, list):
            return build_api_response(400, 'uids 必须是数组')
        safe_uids = [str(uid or '').strip() for uid in raw_uids if str(uid or '').strip()]
        if not safe_uids:
            return build_api_response(400, 'uids 不能为空')
        # 单次上限，避免一次性查几千条拖垮数据库
        MAX_BATCH = 100
        if len(safe_uids) > MAX_BATCH:
            return build_api_response(400, f'单次最多查询 {MAX_BATCH} 个用户')
        result_map = get_userinfos_by_uids(safe_uids)
        # 按请求顺序返回，缺失的 uid 用占位对象，方便前端按索引对齐
        items = []
        for uid in safe_uids:
            doc = result_map.get(uid) or {}
            if not doc:
                items.append({'uid': uid, '_missing': True})
                continue
            # 与 /get_userinfo 保持同一脱敏口径：非本人/非代管剔除 manage_uids 与 phone，并给出 manage 标记
            formatted_doc = format_userinfo_manage_data(doc, current_uid)
            items.append({
                'uid': str(formatted_doc.get('uid', '')).strip(),
                'nickname': str(formatted_doc.get('nickname') or formatted_doc.get('username') or '').strip(),
                'username': str(formatted_doc.get('username', '')).strip(),
                'avatar': str(formatted_doc.get('avatar') or formatted_doc.get('avatar_url') or '').strip(),
                'avatar_url': str(formatted_doc.get('avatar_url') or formatted_doc.get('avatar') or '').strip(),
                'birthday': str(formatted_doc.get('birthday') or '').strip(),
                'deathday': str(formatted_doc.get('deathday') or '').strip(),
                'gender': int(formatted_doc.get('gender') or 0),
                'manage': bool(formatted_doc.get('manage')),
                'manage_uids': [str(item_uid or '').strip() for item_uid in (formatted_doc.get('manage_uids') or []) if str(item_uid or '').strip()],
                'of_uid': str(formatted_doc.get('of_uid') or formatted_doc.get('uid') or '').strip(),
            })
        return build_api_response(200, '批量查询用户资料成功', {'items': items})
    except Exception:
        logger.exception('批量查询用户资料接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_manageable_tmp_user_list')
async def get_manageable_tmp_user_list_api(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = get_manageable_tmp_user_list(current_uid)
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('获取可管理虚拟用户列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/create_manageable_tmp_user')
async def create_manageable_tmp_user_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        result = create_manageable_tmp_user(current_uid, request_data.get('tmp_user_data', {}))
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('创建可管理虚拟用户接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_manageable_tmp_user_detail')
async def get_manageable_tmp_user_detail_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = get_manageable_tmp_user_detail(current_uid, request_data.get('target_uid', ''))
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('获取可管理虚拟用户详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete_manageable_tmp_user')
async def delete_manageable_tmp_user_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        result = delete_manageable_tmp_user(current_uid, request_data.get('target_uid', ''))
        return build_api_response(200 if result.get('success') else 400, result.get('message', ''), result.get('data', {}))
    except Exception:
        logger.exception('删除可管理虚拟用户接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_user_storage_quota')
async def get_user_storage_quota(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        quota_document = get_storage_quota(current_uid)
        if not quota_document:
            return build_api_response(500, '获取用户存储配额失败')
        return build_api_response(200, '获取用户存储配额成功', build_storage_quota_quota_response(quota_document, current_uid))
    except Exception:
        logger.exception('获取用户存储配额接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_my_invite_code')
async def get_my_invite_code(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        return get_my_invite_code_info(current_uid)
    except Exception:
        logger.exception('获取我的邀请码接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_storage_quota_package_list')
async def get_storage_quota_package_list():
    try:
        sync_storage_quota_package_collection()
        package_list = sorted(build_storage_quota_package_list(), key=lambda item: int(item.get('sort_order', 0) or 0))
        return build_api_response(200, '获取配额套餐成功', {'list': package_list})
    except Exception:
        logger.exception('获取配额套餐接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/redeem_storage_quota_code')
async def redeem_storage_quota_code_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        redeem_result = redeem_storage_quota_code(current_uid, request_data.get('redeem_code', request_data.get('code', '')))
        if not redeem_result.get('success'):
            return build_api_response(400, redeem_result.get('message', '兑换失败'))
        return build_api_response(200, redeem_result.get('message', '兑换成功'), redeem_result.get('data', {}))
    except Exception:
        logger.exception('兑换存储配额码接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/create_storage_quota_pay_order')
async def create_storage_quota_pay_order(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        package_id = str(request_data.get('package_id', '')).strip()
        client_platform = normalize_client_platform(request_data.get('client_platform', ''))
        package_document = get_storage_quota_package(package_id)
        if not package_document:
            return build_api_response(404, '套餐不存在或已下架')
        auth_document = get_user_auth_by_uid(current_uid)
        if not auth_document:
            return build_api_response(400, '用户认证信息不存在')
        pay_plan = resolve_storage_quota_pay_plan(client_platform, auth_document)
        if not pay_plan.get('success'):
            return build_api_response(400, pay_plan.get('message', '支付通道不可用'))
        order_document = build_storage_quota_order_document(current_uid, package_document, client_platform, pay_plan)
        insert_result = db_operator.insert_one('storage_quota_pay_orders', order_document)
        if not insert_result['success']:
            return build_api_response(500, '创建配额订单失败')
        db_operator.insert_one('storage_quota_pay_logs', build_storage_quota_order_log_document(order_document['order_no'], 'create_order', {
            'package_id': package_id,
            'client_platform': client_platform,
            'pay_channel': pay_plan.get('pay_channel', ''),
            'pay_action': pay_plan.get('pay_action', '')
        }, 'system'))
        if str(pay_plan.get('pay_action', '')).strip() == 'contact':
            return build_api_response(200, '已创建订单，请联系作者开通配额', build_storage_quota_pay_response(order_document, pay_plan))
        if str(pay_plan.get('pay_action', '')).strip() == 'requestPayment':
            pay_channel = str(pay_plan.get('pay_channel', '')).strip()
            if pay_channel == 'dy_jsapi':
                from shared.douyin_pay import create_douyin_pay_order, build_douyin_pay_client_params
                dy_result = create_douyin_pay_order(
                    order_document['order_no'],
                    int(order_document.get('amount_fen', 0) or 0),
                    str(order_document.get('package_name', '青史存储配额')),
                )
                if not dy_result.get('success'):
                    db_operator.update_one('storage_quota_pay_orders', {'order_no': order_document['order_no']}, {
                        'pay_error_message': dy_result.get('message', '抖音支付下单失败'),
                        'updated_at': format_time_text()
                    }, upsert=False, use_set=True)
                    return build_api_response(500, dy_result.get('message', '抖音支付下单失败'))
                dy_data = dy_result.get('data', {})
                client_params = build_douyin_pay_client_params(
                    dy_data.get('order_id', ''),
                    dy_data.get('order_token', ''),
                )
                return build_api_response(200, '下单成功', build_storage_quota_pay_response(order_document, pay_plan, {'client_params': client_params}))
            wx_pay_result = create_wechat_storage_quota_jsapi_order(order_document, pay_plan)
            if not wx_pay_result.get('success'):
                db_operator.update_one('storage_quota_pay_orders', {'order_no': order_document['order_no']}, {
                    'pay_error_message': wx_pay_result.get('message', '微信支付下单失败'),
                    'updated_at': format_time_text()
                }, upsert=False, use_set=True)
                return build_api_response(500, wx_pay_result.get('message', '微信支付下单失败'))
            return build_api_response(200, '下单成功', build_storage_quota_pay_response(order_document, pay_plan, wx_pay_result.get('data', {})))
        return build_api_response(200, '已创建订单', build_storage_quota_pay_response(order_document, pay_plan))
    except Exception:
        logger.exception('创建配额支付订单接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_storage_quota_pay_order_status')
async def get_storage_quota_pay_order_status(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        order_no = str(request_data.get('order_no', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        if not order_no:
            return build_api_response(400, '缺少订单号')
        order_result = db_operator.find_one('storage_quota_pay_orders', {'order_no': order_no, 'uid': current_uid})
        if not order_result['success']:
            return build_api_response(500, '查询订单失败')
        order_document = order_result.get('data') or {}
        if not order_document:
            return build_api_response(404, '订单不存在')
        if str(order_document.get('status', '')).strip() != 'paid' or not bool(order_document.get('quota_granted')):
            refresh_result = refresh_storage_quota_order_status(order_document)
            if refresh_result.get('success') and isinstance(refresh_result.get('data', {}).get('order_document'), dict):
                order_document = refresh_result['data']['order_document']
        response_data = {
            'order_no': order_no,
            'package_id': str(order_document.get('package_id', '')).strip(),
            'package_name': str(order_document.get('package_name', '')).strip(),
            'amount_fen': int(order_document.get('amount_fen', 0) or 0),
            'quota_bytes': int(order_document.get('quota_bytes', 0) or 0),
            'client_platform': str(order_document.get('client_platform', '')).strip(),
            'pay_channel': str(order_document.get('pay_channel', '')).strip(),
            'pay_action': str(order_document.get('pay_action', '')).strip(),
            'status': str(order_document.get('status', 'pending')).strip(),
            'created_at': str(order_document.get('created_at', '')).strip(),
            'paid_at': str(order_document.get('pay_success_at', '')).strip(),
            'pay_error_message': str(order_document.get('pay_error_message', '')).strip()
        }
        if response_data['status'] == 'paid' and bool(order_document.get('quota_granted')):
            quota_document = get_storage_quota(current_uid)
            response_data['quota_info'] = build_storage_quota_quota_response(quota_document, current_uid) if quota_document else {}
        return build_api_response(200, '获取订单状态成功', response_data)
    except Exception:
        logger.exception('获取配额支付订单状态接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/refresh_user_storage_quota_orders')
async def refresh_user_storage_quota_orders(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        refresh_result = repair_user_storage_quota_paid_orders(current_uid)
        if not refresh_result.get('success'):
            return build_api_response(500, refresh_result.get('message', '刷新配额失败'))
        message = '未发现待补发配额订单'
        if int(refresh_result.get('data', {}).get('repaired_count', 0) or 0) > 0:
            message = '已补发已支付订单对应配额'
        return build_api_response(200, message, refresh_result.get('data', {}))
    except Exception:
        logger.exception('刷新用户待发放配额订单接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/storage_quota_pay_notify')
async def storage_quota_pay_notify(request: Request):
    logger.info('=== 收到微信支付回调 === | method=POST | path=/storage_quota_pay_notify')
    try:
        body_bytes = await request.body()
        body_text = body_bytes.decode('utf-8') if isinstance(body_bytes, (bytes, bytearray)) else str(body_bytes or '')
        timestamp = str(request.headers.get('Wechatpay-Timestamp', '') or '').strip()
        nonce = str(request.headers.get('Wechatpay-Nonce', '') or '').strip()
        signature = str(request.headers.get('Wechatpay-Signature', '') or '').strip()
        serial = str(request.headers.get('Wechatpay-Serial', '') or '').strip()
        logger.info('微信支付回调 headers | timestamp=%s | nonce=%s | serial=%s | sig_len=%d',
                    timestamp, nonce, serial, len(signature))
        logger.info('微信支付回调 body | length=%s', len(body_text or ''))
        if not timestamp or not nonce or not signature:
            logger.warning('微信支付回调缺少签名头 | timestamp=%s | nonce=%s | sig=%s', bool(timestamp), bool(nonce), bool(signature))
            return {'code': 'FAIL', 'message': '缺少微信支付回调签名头'}
        if WX_PAY_PUBLIC_KEY_ID and serial and WX_PAY_PUBLIC_KEY_ID != serial:
            logger.warning('微信支付回调证书序列号不匹配', extra={'serial': serial})
            return {'code': 'FAIL', 'message': '回调证书序列号不匹配'}
        logger.info('微信支付回调开始验签 | timestamp=%s | nonce=%s', timestamp, nonce)
        if not verify_wechat_pay_callback_signature(timestamp, nonce, body_text, signature):
            logger.warning('微信支付回调验签失败')
            return {'code': 'FAIL', 'message': '回调签名校验失败'}
        logger.info('微信支付回调验签通过')
        request_data = json.loads(body_text or '{}') if body_text else {}
        resource = request_data.get('resource') if isinstance(request_data.get('resource'), dict) else {}
        if not resource:
            return {'code': 'FAIL', 'message': '回调资源为空'}
        decrypt_data = decrypt_wechat_pay_resource(str(resource.get('associated_data', '')).strip(), str(resource.get('nonce', '')).strip(), str(resource.get('ciphertext', '')).strip())
        order_no = str(decrypt_data.get('out_trade_no', '')).strip()
        trade_state = str(decrypt_data.get('trade_state', '')).strip().upper()
        transaction_id = str(decrypt_data.get('transaction_id', '')).strip()
        amount_data = decrypt_data.get('amount') if isinstance(decrypt_data.get('amount'), dict) else {}
        total_amount = int(amount_data.get('total', 0) or 0)
        logger.info('微信支付回调解密后 | order_no=%s | trade_state=%s | total_amount_fen=%d | transaction_id=%s',
                    order_no, trade_state, total_amount, transaction_id)
        if not order_no:
            logger.warning('微信支付回调解密后无 order_no | decrypt_data_keys=%s', list(decrypt_data.keys()))
            return {'code': 'FAIL', 'message': '缺少订单号'}
        order_result = db_operator.find_one('storage_quota_pay_orders', {'order_no': order_no})
        if not order_result['success']:
            logger.error('微信支付回调查询订单失败 | order_no=%s', order_no)
            return {'code': 'FAIL', 'message': '查询订单失败'}
        order_document = order_result.get('data') or {}
        if not order_document:
            logger.warning('微信支付回调订单不存在 | order_no=%s', order_no)
            return {'code': 'FAIL', 'message': '订单不存在'}
        if int(order_document.get('amount_fen', 0) or 0) != total_amount:
            logger.error('微信支付回调金额不匹配', extra={'order_no': order_no, 'expected_amount': order_document.get('amount_fen', 0), 'actual_amount': total_amount})
            return {'code': 'FAIL', 'message': '订单金额不匹配'}
        if str(order_document.get('status', '')).strip() == 'paid' and bool(order_document.get('quota_granted')):
            return {'code': 'SUCCESS', 'message': '成功'}
        if trade_state != 'SUCCESS':
            logger.info('微信支付回调发现未支付/已关闭 | order_no=%s | trade_state=%s', order_no, trade_state or 'PENDING')
            db_operator.update_one('storage_quota_pay_orders', {'order_no': order_no}, {
                'status': 'failed',
                'pay_error_message': str(decrypt_data.get('trade_state_desc', '')).strip() or trade_state,
                'updated_at': format_time_text()
            }, upsert=False, use_set=True)
            db_operator.insert_one('storage_quota_pay_logs', build_storage_quota_order_log_document(order_no, 'pay_failed_notify', decrypt_data, 'wechat_notify'))
            return {'code': 'SUCCESS', 'message': '成功'}
        pay_result = mark_storage_quota_order_paid(order_document, transaction_id, format_time_text())
        if not pay_result.get('success'):
            logger.error('微信支付回调处理失败', extra={'order_no': order_no, 'message': pay_result.get('message', '')})
            return {'code': 'FAIL', 'message': pay_result.get('message', '处理支付结果失败')}
        logger.info('微信支付回调成功入账 | order_no=%s | uid=%s', order_no, str(order_document.get('uid', '')).strip())
        db_operator.update_one('storage_quota_pay_orders', {'order_no': order_no}, {
            'notify_raw': request_data,
            'updated_at': format_time_text()
        }, upsert=False, use_set=True)
        return {'code': 'SUCCESS', 'message': '成功'}
    except Exception:
        logger.exception('微信支付回调接口执行失败')
        return {'code': 'FAIL', 'message': '内部错误'}


@router.post('/douyin_pay_notify')
async def douyin_pay_notify(request: Request):
    """抖音支付回调（无鉴权，抖音服务器调用）"""
    logger.info('=== 收到抖音支付回调 === | method=POST | path=/douyin_pay_notify')
    try:
        body_bytes = await request.body()
        body_text = body_bytes.decode('utf-8') if isinstance(body_bytes, (bytes, bytearray)) else str(body_bytes or '')
        logger.info('抖音支付回调 body | length=%s', len(body_text or ''))
        from shared.douyin_pay import verify_douyin_pay_callback
        logger.info('抖音支付回调开始验签')
        verify_result = verify_douyin_pay_callback(body_text)
        if not verify_result.get('success'):
            logger.warning('抖音支付回调验签失败 | message=%s', verify_result.get('message', ''))
            return {'err_no': 1, 'err_tips': verify_result.get('message', '验签失败')}
        order_data = verify_result.get('data', {})
        out_order_no = str(order_data.get('cp_orderno', '') or order_data.get('out_order_no', '')).strip()
        total_amount = int(order_data.get('total_amount', 0) or 0)
        trade_state = str(order_data.get('trade_state', '') or order_data.get('status', '')).strip().upper()
        if not out_order_no:
            return {'err_no': 1, 'err_tips': '缺少订单号'}
        order_result = db_operator.find_one('storage_quota_pay_orders', {'order_no': out_order_no})
        if not order_result['success']:
            return {'err_no': 1, 'err_tips': '查询订单失败'}
        order_document = order_result.get('data') or {}
        if not order_document:
            from modules.homepage import service as homepage_service
            homepage_result = db_operator.find_one('homepage_pay_orders', {'order_no': out_order_no})
            if not homepage_result.get('success'):
                return {'err_no': 1, 'err_tips': '查询个人主页订单失败'}
            homepage_order = homepage_result.get('data') or {}
            if not homepage_order:
                return {'err_no': 1, 'err_tips': '订单不存在'}
            if total_amount > 0 and int(homepage_order.get('amount_fen', 0) or 0) != total_amount:
                logger.error('抖音个人主页支付回调金额不匹配 | order_no=%s | expected=%s | actual=%s', out_order_no, homepage_order.get('amount_fen', 0), total_amount)
                return {'err_no': 1, 'err_tips': '订单金额不匹配'}
            if trade_state != 'SUCCESS':
                logger.info('抖音个人主页支付回调非成功状态 | order_no=%s | trade_state=%s', out_order_no, trade_state)
                return {'err_no': 0, 'err_tips': 'success'}
            transaction_id = str(order_data.get('payment_order_no', '') or order_data.get('trade_no', '') or order_data.get('transaction_id', '')).strip() or out_order_no
            pay_result = homepage_service.mark_homepage_order_paid(homepage_order, transaction_id, format_time_text())
            if not pay_result.get('success'):
                return {'err_no': 1, 'err_tips': pay_result.get('message', '处理个人主页支付结果失败')}
            db_operator.update_one('homepage_pay_orders', {'order_no': out_order_no}, {
                'notify_raw': order_data,
                'pay_channel': 'dy_jsapi',
                'updated_at': format_time_text()
            }, upsert=False, use_set=True)
            return {'err_no': 0, 'err_tips': 'success'}
        if str(order_document.get('status', '')).strip() == 'paid' and bool(order_document.get('quota_granted')):
            return {'err_no': 0, 'err_tips': 'success'}
        if trade_state != 'SUCCESS':
            logger.info('抖音支付回调非成功状态 | order_no=%s | trade_state=%s', out_order_no, trade_state)
            db_operator.update_one('storage_quota_pay_orders', {'order_no': out_order_no}, {
                'status': 'failed',
                'pay_error_message': f'回调状态: {trade_state}',
                'updated_at': format_time_text()
            }, upsert=False, use_set=True)
            return {'err_no': 0, 'err_tips': 'success'}
        pay_channel = str(order_data.get('pay_channel', '') or order_document.get('pay_channel', 'dy_jsapi')).strip()
        transaction_id = str(order_data.get('payment_order_no', '') or order_data.get('trade_no', '') or order_data.get('transaction_id', '')).strip() or out_order_no
        if pay_channel == 'dy_jsapi' and total_amount > 0 and int(order_document.get('amount_fen', 0) or 0) != total_amount:
            logger.error('抖音支付回调金额不匹配 | order_no=%s | expected=%s | actual=%s', out_order_no, order_document.get('amount_fen', 0), total_amount)
            return {'err_no': 1, 'err_tips': '订单金额不匹配'}
        pay_result = mark_storage_quota_order_paid(order_document, transaction_id, format_time_text())
        if not pay_result.get('success'):
            logger.error('抖音支付回调处理失败 | order_no=%s | message=%s', out_order_no, pay_result.get('message', ''))
            return {'err_no': 1, 'err_tips': pay_result.get('message', '处理支付结果失败')}
        logger.info('抖音支付回调成功入账 | order_no=%s | uid=%s', out_order_no, str(order_document.get('uid', '')).strip())
        db_operator.update_one('storage_quota_pay_orders', {'order_no': out_order_no}, {
            'notify_raw': order_data,
            'transaction_id': transaction_id,
            'pay_channel': pay_channel,
            'updated_at': format_time_text()
        }, upsert=False, use_set=True)
        return {'err_no': 0, 'err_tips': 'success'}
    except Exception:
        logger.exception('抖音支付回调接口执行失败')
        return {'err_no': 1, 'err_tips': '内部错误'}


@router.post('/sync_storage_with_oss')
async def sync_storage_with_oss(token: Optional[str] = Depends(oauth2_scheme)):
    """校验并同步用户存储空间：先修复未核实的支付订单，再对比 upload_files 与 OSS 实际文件，修复不一致，重新审核待审文件，更新配额。"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        # 先修复未核实的支付订单（主动向微信查单）
        try:
            repair_result = repair_user_storage_quota_paid_orders(current_uid)
            if repair_result.get('success') and repair_result.get('data', {}).get('repaired_count', 0) > 0:
                logger.info('校验存储前修复支付订单 | uid=%s | repaired=%d', current_uid, repair_result['data']['repaired_count'])
        except Exception:
            logger.exception('校验存储前修复支付订单失败 | uid=%s', current_uid)
        sync_result = sync_user_storage_with_oss(current_uid)
        if not sync_result.get('success'):
            return build_api_response(500, sync_result.get('message', '校验存储空间失败'))
        return build_api_response(200, sync_result.get('message', '校验完成'), sync_result.get('data', {}))
    except Exception:
        logger.exception('校验存储空间接口执行失败')
        return build_api_response(500, '内部错误')
