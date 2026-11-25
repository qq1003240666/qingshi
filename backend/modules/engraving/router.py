"""无限画布（雕刻）路由。

路由前缀：/engraving
接口：
- POST /engraving/get_engraving_list                视口范围查询画布内容
- POST /engraving/get_all_of_my_image               获取我的全部画布图片
- POST /engraving/get_nearby_my_engraving_images     获取附近我自己放的图片
- POST /engraving/engraving_image                    保存单张画布图片
- POST /engraving/update_engraving_image             更新画布图片（坐标/尺寸/样式/关联）
- POST /engraving/check_engraving_background_position 检测背景图落位
- POST /engraving/save_engraving_background_batch    批量保存背景图分片
- POST /engraving/update_engraving_background_group  调整背景图分组
- POST /engraving/delete_engraving_background_group  删除背景图分组
- POST /engraving/delete_of_my_image                 删除我的画布图片
- POST /engraving/report_image                       举报画布图片
- POST /engraving/save_engraving_line                保存连线
- POST /engraving/delete_engraving_line              删除连线
- POST /engraving/get_engraving_qrcode               生成画布分享二维码
- POST /engraving/get_engraving_home_coord           获取或生成我的专属坐标
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.time_utils import parse_request_number_field
from utils.logging_utils import get_logger

logger = get_logger('ENGRAVING')

router = APIRouter(prefix='/engraving', tags=['Engraving'])

from modules.engraving.service import (
    get_engraving_list,
    get_all_of_my_engraving_images,
    get_nearby_my_engraving_images,
    save_engraving_image,
    update_engraving_image,
    check_engraving_background_position,
    save_engraving_background_batch,
    update_engraving_background_group,
    delete_engraving_background_group,
    delete_engraving_image,
    report_engraving_image,
    save_engraving_line,
    delete_engraving_line,
    generate_engraving_qrcode,
    get_or_create_engraving_home_coord,
)


@router.post('/get_engraving_list')
async def get_engraving_list_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		return get_engraving_list(request_data or {})
	except Exception:
		logger.exception('获取雕刻内容接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/get_all_of_my_image')
async def get_all_of_my_image_api(token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		current_uid = str(payload.get('uid', '')).strip()
		return get_all_of_my_engraving_images(current_uid)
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
async def save_engraving_image_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		return save_engraving_image(current_uid, request_data or {})
	except ValueError as e:
		return build_api_response(400, str(e))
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
		return delete_engraving_background_group(current_uid, request_data or {})
	except Exception:
		logger.exception('删除背景图接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/delete_of_my_image')
async def delete_of_my_image_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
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
		return delete_engraving_image(current_uid, image_id)
	except Exception:
		logger.exception('删除雕刻内容接口执行失败')
		return build_api_response(500, '内部错误')


@router.post('/report_image')
async def report_image_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
	try:
		payload = require_valid_token(token or '')
		if payload.get('code') != 200:
			return payload
		blocked_response = ensure_experience_user_action_allowed(payload)
		if blocked_response:
			return blocked_response
		current_uid = str(payload.get('uid', '')).strip()
		return report_engraving_image(current_uid, request_data or {})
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
async def get_engraving_qrcode_api(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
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
