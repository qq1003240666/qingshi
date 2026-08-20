"""
Router for engraving module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

logger = get_logger('ENGRAVING')

router = APIRouter()

from modules.engraving.service import *
from modules.common.service import cleanup_upload_files_and_release_quota  # 2-arg version with OSS deletion

@router.post('/get_engraving_list')
async def get_engraving_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        show_min_x = parse_request_number_field(request_data.get('showMinX', 0), default=0)
        show_max_x = parse_request_number_field(request_data.get('showMaxX', 0), default=0)
        show_min_y = parse_request_number_field(request_data.get('showMinY', 0), default=0)
        show_max_y = parse_request_number_field(request_data.get('showMaxY', 0), default=0)
        if None in {show_min_x, show_max_x, show_min_y, show_max_y}:
            return build_api_response(400, '雕刻范围坐标格式无效')
        show_min_x = int(show_min_x)
        show_max_x = int(show_max_x)
        show_min_y = int(show_min_y)
        show_max_y = int(show_max_y)
        if show_min_x > show_max_x:
            show_min_x, show_max_x = show_max_x, show_min_x
        if show_min_y > show_max_y:
            show_min_y, show_max_y = show_max_y, show_min_y
        query = {
            'x': {'$gte': show_min_x, '$lte': show_max_x},
            'y': {'$gte': show_min_y, '$lte': show_max_y}
        }
        result = db_operator.find_many('engrave', query=query, sort=[('y', 1), ('x', 1)], limit=300)
        if not result['success']:
            return build_api_response(500, '查询雕刻内容失败')
        engraving_list = [
            build_engraving_item_response(safe_item)
            for item in (result.get('data') or [])
            for safe_item in [sanitize_engraving_document_for_output(item)]
            if isinstance(safe_item, dict) and safe_item and str(safe_item.get('image_url', '')).strip()
        ]
        return build_api_response(200, '获取雕刻内容成功', {
            'list': engraving_list,
            'count': len(engraving_list),
            'viewport': {
                'showMinX': show_min_x,
                'showMaxX': show_max_x,
                'showMinY': show_min_y,
                'showMaxY': show_max_y,
            }
        })
    except Exception:
        logger.exception('获取雕刻内容接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_all_of_my_image')
async def get_all_of_my_engraving_images(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        result = db_operator.find_many('engrave', query={'uid': current_uid}, sort=[('created_at', -1)], limit=300)
        if not result['success']:
            return build_api_response(500, '查询我的雕刻图片失败')
        image_list = [
            build_engraving_item_response(safe_item)
            for item in (result.get('data') or [])
            for safe_item in [sanitize_engraving_document_for_output(item)]
            if isinstance(safe_item, dict) and safe_item
        ]
        return build_api_response(200, '获取我的雕刻图片成功', {'list': image_list})
    except Exception:
        logger.exception('获取我的雕刻图片接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_nearby_my_engraving_images')
async def get_nearby_my_engraving_images_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        range_x = int(parse_request_number_field(request_data.get('range_x', 1000), default=1000) or 1000)
        range_y = int(parse_request_number_field(request_data.get('range_y', 2000), default=2000) or 2000)
        return get_nearby_my_engraving_images(current_uid, image_id, range_x=range_x, range_y=range_y)
    except Exception:
        logger.exception('获取附近雕刻图片接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/engraving_image')
async def save_engraving_image(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        upload_file_id = str(request_data.get('upload_file_id', '')).strip()
        image_url = str(request_data.get('image_url', '')).strip()
        upload_file_document = get_available_engraving_upload_file(current_uid, upload_file_id, image_url)
        if not upload_file_document:
            return build_api_response(400, '未找到可用的雕刻上传图片')
        final_image_url = str(upload_file_document.get('url', '')).strip()
        if not final_image_url:
            return build_api_response(400, '上传图片地址无效')
        geometry_values = [
            parse_request_number_field(request_data.get('x', 0), default=0),
            parse_request_number_field(request_data.get('y', 0), default=0),
            parse_request_number_field(request_data.get('width', 180), default=180),
            parse_request_number_field(request_data.get('height', request_data.get('width', 180)), default=parse_request_number_field(request_data.get('width', 180), default=180)),
        ]
        if any(item is None for item in geometry_values):
            return build_api_response(400, '雕刻坐标或尺寸格式无效')
        engraving_document = build_engraving_document(current_uid, request_data or {}, upload_file_document)
        engraving_rect = normalize_engraving_rect(
            engraving_document.get('x', 0),
            engraving_document.get('y', 0),
            engraving_document.get('width', 72),
            engraving_document.get('height', 72),
        )
        with ENGRAVING_POSITION_LOCK:
            position_result = ensure_engraving_position_available(engraving_rect)
            if position_result.get('code') != 200:
                return position_result
            insert_result = db_operator.insert_one('engrave', engraving_document)
            if not insert_result['success']:
                return build_api_response(500, '保存雕刻内容失败')
        usage_result = update_upload_file_lifecycle(str(upload_file_document.get('upload_file_id', '')).strip(), usage_status='active')
        if not usage_result['success']:
            return build_api_response(500, usage_result['message'])
        return build_api_response(200, '保存雕刻内容成功', {
            'image_id': engraving_document['image_id'],
            'item': build_engraving_item_response(engraving_document)
        })
    except Exception:
        logger.exception('保存雕刻内容接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/update_engraving_image')
async def update_engraving_image_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        if not image_id:
            return build_api_response(400, '缺少 image_id')
        return update_engraving_image(current_uid, image_id, request_data or {})
    except Exception:
        logger.exception('更新雕刻内容接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/check_engraving_background_position')
async def check_engraving_background_position_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        return check_engraving_background_position(request_data or {})
    except Exception:
        logger.exception('检测背景图位置接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/save_engraving_background_batch')
async def save_engraving_background_batch_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        return save_engraving_background_batch(current_uid, request_data or {})
    except Exception:
        logger.exception('保存背景图接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/update_engraving_background_group')
async def update_engraving_background_group_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        return update_engraving_background_group(current_uid, request_data or {})
    except Exception:
        logger.exception('调整背景图接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete_engraving_background_group')
async def delete_engraving_background_group_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        background_group_id = str(request_data.get('background_group_id', '')).strip()
        if not background_group_id:
            return build_api_response(400, '缺少背景图组标识')
        image_result = db_operator.find_many('engrave', {
            'uid': current_uid,
            'is_background': True,
            'background_group_id': background_group_id,
        })
        if not image_result['success']:
            return build_api_response(500, '查询背景图失败')
        background_items = [item for item in (image_result.get('data') or []) if isinstance(item, dict)]
        if not background_items:
            return build_api_response(404, '未找到可删除的背景图')
        upload_file_ids = [
            str(item.get('upload_file_id', '')).strip()
            for item in background_items
            if str(item.get('upload_file_id', '')).strip()
        ]
        cleanup_result = {'success': True, 'data': {'released_bytes': 0}}
        if upload_file_ids:
            upload_file_result = db_operator.find_many('upload_files', {
                'uid': current_uid,
                'upload_file_id': {'$in': upload_file_ids},
            })
            upload_file_documents = upload_file_result['data'] if upload_file_result['success'] else []
            if upload_file_documents:
                cleanup_result = cleanup_upload_files_and_release_quota(upload_file_documents, '背景图')
                if not cleanup_result['success']:
                    return build_api_response(500, cleanup_result['message'])
        delete_result = db_operator.delete_many('engrave', {
            'uid': current_uid,
            'is_background': True,
            'background_group_id': background_group_id,
        })
        if not delete_result['success']:
            return build_api_response(500, '删除背景图失败')
        for item in background_items:
            image_id = str(item.get('image_id', '')).strip()
            if image_id:
                cleanup_deleted_engraving_line_references(current_uid, image_id)
        return build_api_response(200, '删除背景图成功', {
            'background_group_id': background_group_id,
            'deleted_count': int(delete_result.get('data', {}).get('deleted_count', 0) or 0),
            'released_bytes': int(cleanup_result.get('data', {}).get('released_bytes', 0) or 0),
        })
    except Exception:
        logger.exception('删除背景图接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/delete_of_my_image')
async def delete_of_my_engraving_image(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        if not image_id:
            return build_api_response(400, '缺少 image_id')
        image_result = db_operator.find_one('engrave', {'image_id': image_id, 'uid': current_uid})
        if not image_result['success']:
            return build_api_response(500, '查询雕刻内容失败')
        image_document = image_result['data'] or {}
        if not image_document:
            return build_api_response(404, '未找到可删除的图片')
        upload_file_id = str(image_document.get('upload_file_id', '')).strip()
        cleanup_result = {'success': True, 'data': {'released_bytes': 0}}
        if upload_file_id:
            upload_file_query = {'upload_file_id': upload_file_id, 'uid': current_uid}
            upload_file_result = db_operator.find_one('upload_files', upload_file_query)
            upload_file_document = upload_file_result['data'] if upload_file_result['success'] else {}
            if upload_file_document:
                cleanup_result = cleanup_upload_files_and_release_quota([upload_file_document], '雕刻图片')
                if not cleanup_result['success']:
                    return build_api_response(500, cleanup_result['message'])
        delete_result = db_operator.delete_one('engrave', {'image_id': image_id, 'uid': current_uid})
        if not delete_result['success']:
            return build_api_response(500, '删除雕刻内容失败')
        cleanup_deleted_engraving_line_references(current_uid, image_id)
        return build_api_response(200, '删除雕刻内容成功', {
            'image_id': image_id,
            'released_bytes': int(cleanup_result.get('data', {}).get('released_bytes', 0) or 0)
        })
    except Exception:
        logger.exception('删除雕刻内容接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/report_image')
async def report_engraving_image(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        report_type = str(request_data.get('report_type', '')).strip() or 'other'
        report_content = str(request_data.get('report_content', '')).strip() or '无'
        text_audit_result = audit_text_fields_before_save(current_uid, 'report_image', {
            'report_content': report_content
        })
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        if not image_id:
            return build_api_response(400, '缺少 image_id')
        image_result = db_operator.find_one('engrave', {'image_id': image_id})
        if not image_result['success']:
            return build_api_response(500, '查询雕刻内容失败')
        image_document = image_result['data'] or {}
        if not image_document:
            return build_api_response(404, '未找到要举报的图片')
        now_text = format_time_text()
        report_document = {
            'report_id': generate_engraving_report_id(),
            'image_id': image_id,
            'reported_uid': str(image_document.get('uid', '')).strip(),
            'reporter_uid': current_uid,
            'report_type': report_type,
            'report_content': report_content,
            'image_url': str(image_document.get('image_url', '')).strip(),
            'created_at': now_text,
        }
        insert_result = db_operator.insert_one('engraving_reports', report_document)
        if not insert_result['success']:
            return build_api_response(500, '提交举报失败')
        return build_api_response(200, '举报成功', {'report_id': report_document['report_id']})
    except Exception:
        logger.exception('举报雕刻图片接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/save_engraving_line')
async def save_engraving_line_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        target_image_id = str(request_data.get('target_image_id', '')).strip()
        line_type = request_data.get('line_type', '')
        return save_engraving_line(current_uid, image_id, target_image_id, line_type)
    except Exception:
        logger.exception('保存雕刻连线接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete_engraving_line')
async def delete_engraving_line_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        image_id = str(request_data.get('image_id', '')).strip()
        target_image_id = str(request_data.get('target_image_id', '')).strip()
        return delete_engraving_line(current_uid, image_id, target_image_id)
    except Exception:
        logger.exception('删除雕刻连线接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_engraving_qrcode')
async def get_engraving_qrcode(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        center_x = request_data.get('center_x', request_data.get('x', 0))
        center_y = request_data.get('center_y', request_data.get('y', 0))
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        return generate_engraving_qrcode(center_x, center_y, client_platform)
    except Exception:
        logger.exception('获取雕刻分享二维码接口执行失败')
        return build_api_response(500, '内部错误')

@router.post('/get_engraving_home_coord')
async def get_engraving_home_coord_api(token: Optional[str] = Depends(oauth2_scheme)):
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        return get_or_create_engraving_home_coord(current_uid)
    except Exception:
        logger.exception('获取雕刻专属坐标接口执行失败')
        return build_api_response(500, '内部错误')
