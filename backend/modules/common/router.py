"""
Router for common module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Query, Request

from config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_MINUTES,
)
from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.time_utils import build_future_time_text, now_ts, parse_time_text_to_ts
from shared.user_lookup import format_userinfo_manage_data, get_user_auth_by_field, get_userinfo_by_phone, get_userinfo_by_uid
from utils.jwt_utils import generate_jwt_token
from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('COMMON')
content_audit_logger = get_logger('CONTENT_AUDIT')

router = APIRouter()

from modules.common.service import *
from modules.profile.service import get_refresh_token_record

@router.get('/health')
async def health_check():
    return build_api_response(200, '服务正常', {'service': 'backend'})

@router.post('/agreement_content')
async def get_agreement_content(request_data: dict = Body(...)):
    agreement_type = str(request_data.get('type', 'user')).strip().lower()
    file_name = 'privacy_agreement.md' if agreement_type == 'privacy' else 'user_agreement.md'
    content = read_agreement_text(file_name)
    if not content:
        return build_api_response(500, '协议文件不存在')
    return build_api_response(200, '获取协议内容成功', {'type': agreement_type, 'content': content})

@router.post('/get_token')
async def get_token(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        if not token:
            return build_api_response(403, '缺少 Authorization 头')
        logger.info('收到 refresh_token 刷新请求 | token_prefix: %s', str(token or '')[:12])
        refresh_token_result = get_refresh_token_record(token)
        if not refresh_token_result['success']:
            response_code = 500 if refresh_token_result['message'] == '查询 refresh_token 失败' else 403
            logger.warning('refresh_token 刷新失败 | token_prefix: %s | message: %s', str(token or '')[:12], refresh_token_result['message'])
            return build_api_response(response_code, refresh_token_result['message'])
        token_record = refresh_token_result['data']['token_record']
        refresh_token_hash = refresh_token_result['data']['refresh_token_hash']
        expires_at_ts = parse_time_text_to_ts(token_record.get('expires_at'))
        if expires_at_ts <= 0:
            return build_api_response(500, 'refresh_token 数据异常')
        if now_ts() > expires_at_ts:
            return build_api_response(403, '登录已过期，请重新登录')
        uid = str(token_record.get('uid', '')).strip()
        if not uid:
            return build_api_response(500, 'refresh_token 缺少 uid')
        if not get_user_auth_by_field('uid', uid):
            return build_api_response(403, '用户不存在或登录已失效')
        new_expires_at = build_future_time_text(minutes=REFRESH_TOKEN_EXPIRE_MINUTES)
        if not db_operator.update_one('refresh_tokens', {'refresh_token_hash': refresh_token_hash}, {'expires_at': new_expires_at}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新 refresh_token 失败')
        access_token_result = generate_jwt_token(uid, expire_minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        if access_token_result.get('code') != 200:
            return build_api_response(500, access_token_result.get('message', '刷新失败'))
        return build_api_response(200, '刷新成功', {'uid': uid, 'access_token': access_token_result['data']['token']})
    except Exception:
        logger.exception('刷新 token 接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_userinfo')
async def get_userinfo(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        select_type = str(request_data.get('select_type', '')).strip()
        select_value = str(request_data.get('select_value', '')).strip()
        current_uid = str(payload.get('uid', '')).strip()
        if not select_type or not select_value:
            return build_api_response(400, '缺少查询参数')
        if select_type == 'uid':
            userinfo = get_userinfo_by_uid(select_value)
        elif select_type == 'phone':
            userinfo = get_userinfo_by_phone(select_value)
        else:
            return build_api_response(400, '查询类型仅支持 uid 和 phone')
        if not userinfo:
            return build_api_response(500, '用户不存在')
        formatted_userinfo = format_userinfo_manage_data(userinfo, current_uid)
        return build_api_response(200, '获取用户信息成功', formatted_userinfo)
    except Exception:
        logger.exception('获取用户信息接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_launch_posters')
async def get_launch_posters():
    try:
        poster_list = build_launch_poster_list()
        version = get_launch_poster_version()
        return build_api_response(200, '获取启动海报成功', {
            'version': version,
            'count': len(poster_list),
            'poster_list': poster_list
        })
    except Exception:
        logger.exception('获取启动海报接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_oss_upload_signature')
async def get_oss_upload_signature(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        runtime_result = validate_oss_runtime_config()
        if not runtime_result['success']:
            return build_api_response(500, runtime_result['message'])
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        validate_result = validate_single_upload_request(request_data, current_uid)
        if not validate_result['success']:
            return build_api_response(400, validate_result['message'])
        validated_data = validate_result['data']
        quota_document = get_or_init_user_storage_quota(current_uid)
        if not quota_document:
            return build_api_response(500, '初始化用户存储配额失败')
        quota_check_result = check_user_storage_quota(quota_document, validated_data['file_size'])
        if not quota_check_result['success']:
            return build_api_response(500, quota_check_result['message'])
        expire_ts = now_ts() + OSS_UPLOAD_EXPIRE_SECONDS
        upload_file_id = generate_upload_file_id()
        object_key = validated_data.get('custom_object_key') or build_oss_object_key(current_uid, validated_data['biz_type'], validated_data['of_uid'], validated_data['file_ext'])
        form_data = build_oss_post_signature(object_key, expire_ts, validated_data['file_size'])
        now_text = format_time_text()
        upload_file_document = {
            'upload_file_id': upload_file_id,
            'uid': current_uid,
            'biz_type': validated_data['biz_type'],
            'object_key': object_key,
            'file_name': validated_data['file_name'],
            'file_ext': validated_data['file_ext'],
            'content_type': validated_data['content_type'],
            'file_size': validated_data['file_size'],
            'usage_status': 'pending',
            'audit_status': 'pending',
            'status': 'pending',
            'target_type': validated_data['target_type'],
            'of_uid': validated_data['of_uid'],
            'url': '',
            'created_at': now_text
        }
        if not db_operator.insert_one('upload_files', upload_file_document)['success']:
            return build_api_response(500, '创建上传记录失败')
        if not db_operator.update_one('user_storage_quota', {'uid': current_uid}, {'$inc': {'reserved_bytes': validated_data['file_size']}}, upsert=False, use_set=False)['success']:
            return build_api_response(500, '预占用户配额失败')
        return build_api_response(200, '获取上传签名成功', {
            'provider': 'oss',
            'bucket': OSS_BUCKET,
            'host': get_oss_upload_host(),
            'expire_at': expire_ts,
            'upload_file_id': upload_file_id,
            'object_key': object_key,
            'public_url': build_oss_public_url(object_key),
            'form_data': form_data
        })
    except Exception:
        logger.exception('获取 OSS 上传签名接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/confirm_oss_upload')
async def confirm_oss_upload(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        upload_file_id = str(request_data.get('upload_file_id', '')).strip()
        object_key = str(request_data.get('object_key', '')).strip()
        if not upload_file_id or not object_key:
            return build_api_response(400, '缺少 upload_file_id 或 object_key')
        upload_file = get_upload_file_by_id(upload_file_id)
        if not upload_file:
            return build_api_response(500, '上传记录不存在')
        if str(upload_file.get('uid', '')).strip() != current_uid:
            return build_api_response(500, '没有针对此上传记录的确认权限')
        if str(upload_file.get('object_key', '')).strip() != object_key:
            return build_api_response(400, 'object_key 与上传记录不匹配')
        if str(upload_file.get('status', '')).strip().lower() != 'pending':
            return build_api_response(400, '当前上传记录不可重复确认')
        if is_pending_upload_file_expired(upload_file):
            return build_api_response(400, '上传记录已过期，请重新申请上传签名')
        target_type = str(upload_file.get('target_type', '')).strip()
        target_document = get_upload_target_document(target_type, str(upload_file.get('of_uid', '')).strip())
        if not target_document:
            return build_api_response(500, '上传目标不存在')
        if not can_operate_upload_target(current_uid, target_document, target_type):
            return build_api_response(500, '没有针对此目标的上传权限')
        uploaded_at_text = format_time_text()
        file_info = build_uploaded_file_info(upload_file, uploaded_at_text)
        use_immediately = str(upload_file.get('biz_type', '')).strip().lower() in {'avatar', 'tmp_avatar'}
        active_upload_file_document = build_upload_file_document(upload_file, uploaded_at_text, usage_status='active' if use_immediately else 'pending', audit_status='pending')
        if not db_operator.update_one('upload_files', {'upload_file_id': upload_file_id, 'status': 'pending'}, active_upload_file_document, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新上传记录失败')
        if not db_operator.update_one('user_storage_quota', {'uid': current_uid}, {'$inc': {'reserved_bytes': -int(upload_file.get('file_size', 0) or 0), 'used_bytes': int(upload_file.get('file_size', 0) or 0)}}, upsert=False, use_set=False)['success']:
            return build_api_response(500, '更新用户配额失败')
        target_query = {'org_id': str(upload_file.get('of_uid', '')).strip()} if target_type == 'org_profile' else {'uid': str(upload_file.get('of_uid', '')).strip()}
        target_update_data = resolve_target_update_data(str(upload_file.get('biz_type', '')).strip(), file_info['url'], remove=False)
        if not target_update_data:
            return build_api_response(500, '未找到对应的业务字段映射')
        if not target_update_data.get('__skip__'):
            if not db_operator.update_one(str(upload_file.get('target_type', '')).strip(), target_query, target_update_data, upsert=False, use_set=True)['success']:
                return build_api_response(500, '更新目标文档失败')
        if use_immediately:
            avatar_cleanup_result = cleanup_avatar_directory_history(active_upload_file_document)
            if not avatar_cleanup_result['success']:
                logger.warning('头像历史文件清理失败 | upload_file_id: %s | message: %s', upload_file_id, avatar_cleanup_result.get('message', ''))
        if should_start_media_audit_for_upload_file(active_upload_file_document):
            start_media_audit_jobs([upload_file_id], get_upload_file_audit_scene_name(active_upload_file_document))
        else:
            content_audit_logger.info(
                '⏭️ 跳过审核 | upload_file_id=%s | reason=审核开关未开启或文件类型不在审核范围',
                upload_file_id,
            )
        return build_api_response(200, '确认上传成功', {
            'upload_file_id': upload_file_id,
            'object_key': object_key,
            'url': file_info['url'],
            'usage_status': str(active_upload_file_document.get('usage_status', '')).strip(),
            'audit_status': str(active_upload_file_document.get('audit_status', '')).strip(),
            'status': str(active_upload_file_document.get('status', '')).strip(),
            'file_info': file_info
        })
    except Exception:
        logger.exception('确认 OSS 上传接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/delete_oss_file')
async def delete_oss_file(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        upload_file = get_upload_file_for_delete(current_uid, request_data)
        if not upload_file:
            return build_api_response(400, '可删除文件不存在')
        delete_result = delete_oss_object(str(upload_file.get('object_key', '')).strip())
        if not delete_result['success']:
            return build_api_response(500, delete_result['message'])
        upload_file_id = str(upload_file.get('upload_file_id', '')).strip()
        file_url = str(upload_file.get('url', '')).strip()
        target_type = str(upload_file.get('target_type', '')).strip()
        of_uid = str(upload_file.get('of_uid', '')).strip()
        delete_query = {'upload_file_id': upload_file_id}
        delete_file_result = db_operator.delete_one('upload_files', delete_query)
        if not delete_file_result['success'] or int(delete_file_result['data'].get('deleted_count', 0)) <= 0:
            return build_api_response(500, '删除上传记录失败')
        if not db_operator.update_one('user_storage_quota', {'uid': str(upload_file.get('uid', '')).strip()}, {'$inc': {'used_bytes': -int(upload_file.get('file_size', 0) or 0)}}, upsert=False, use_set=False)['success']:
            return build_api_response(500, '回收用户配额失败')
        target_update_data = resolve_target_update_data(str(upload_file.get('biz_type', '')).strip(), file_url, remove=True)
        if not target_update_data:
            return build_api_response(500, '未找到对应的业务字段映射')
        if not target_update_data.get('__skip__'):
            delete_target_query = {'org_id': of_uid} if target_type == 'org_profile' else {'uid': of_uid}
            if not db_operator.update_one(target_type, delete_target_query, target_update_data, upsert=False, use_set=True)['success']:
                return build_api_response(500, '更新目标文档失败')
        return build_api_response(200, '删除文件成功', {'upload_file_id': upload_file_id, 'object_key': str(upload_file.get('object_key', '')).strip(), 'url': file_url})
    except Exception:
        logger.exception('删除 OSS 文件接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/wechat_media_audit_notify')
async def wechat_media_audit_notify(request: Request):
    try:
        body_bytes = await request.body()
        body_text = body_bytes.decode('utf-8') if isinstance(body_bytes, (bytes, bytearray)) else str(body_bytes or '')
        request_data = parse_wechat_message_push_payload(body_text)
        handle_result = handle_wechat_media_audit_callback_payload(request_data)
        if not handle_result.get('success'):
            logger.error('微信媒体审核回调处理失败 | message=%s', handle_result.get('message', ''))
            return {'code': 0, 'message': handle_result.get('message', '处理失败')}
        return {'code': 0, 'message': 'success'}
    except Exception:
        logger.exception('微信媒体审核回调接口执行失败')
        return {'code': 0, 'message': '内部错误'}

@router.post('/aliyun_media_audit_notify')
async def aliyun_media_audit_notify(request: Request):
    try:
        request_data = await request.json()
        handle_result = handle_aliyun_media_audit_callback_payload(request_data if isinstance(request_data, dict) else {})
        return {'code': 0, 'message': 'success' if handle_result.get('success') else handle_result.get('message', '处理失败')}
    except Exception:
        logger.exception('阿里云媒体审核回调接口执行失败')
        return {'code': 0, 'message': '内部错误'}
