"""homepage FastAPI 路由注册。

路由前缀：/homepage
公开接口：
- POST /homepage/get_agreement         获取用户协议
- POST+GET /homepage/get_published     获取已发布主页（沙箱渲染层调用，统计访问量）
- POST+GET /homepage/proxy_entry       拉取入口 HTML（中转避免 OSS 跨域限制）
- POST /homepage/get_homepage_share_data  按 homepage_id/share_id 返回注入沙箱的生涯数据（所有者信息+分享事件）
- POST /homepage/report                举报主页（公开接口，无需登录；按浏览器指纹限制审核中举报数）
用户接口：
- POST /homepage/get_quota             查询空间配额
- POST /homepage/get_zip_upload_signature  获取主页 ZIP 专用 bucket 直传凭证（不经配额预占/确认）
- POST /homepage/submit_audit          提交审核（建主页+解压任务+占用配额）
- POST /homepage/resubmit_audit        重新发布（已发布主页提交新版本 ZIP，线上版本保持可用）
- POST /homepage/get_my_list           我的主页列表
- POST /homepage/get_career_homepage_list  生涯页「访问主页」入口：按目标用户列出已发布主页
- POST /homepage/get_detail            主页详情
- POST /homepage/update_info           修改标题/描述
- POST /homepage/bind_share            绑定生涯分享页
- POST /homepage/get_share_qrcode      生成分享小程序码
- POST /homepage/delete                删除主页
管理员接口（uid ∈ HOMEPAGE_ADMIN_UIDS）：
- POST /homepage/admin_get_review_list 审核列表
- POST /homepage/admin_preview_token   预览令牌（live/pending）
- POST /homepage/admin_review_pass     审核通过
- POST /homepage/admin_review_reject   审核拒绝
- POST /homepage/admin_review_offline  主页下架
- POST /homepage/admin_ack_report      标记举报记录为已知晓（释放该指纹审核中额度）
- POST /homepage/admin_delete_report   删除举报记录（释放该指纹审核中额度）
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Query

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from utils.logging_utils import get_logger

from modules.homepage import service as homepage_service

logger = get_logger('HOMEPAGE')

router = APIRouter(prefix='/homepage', tags=['Homepage'])


def _require_uid(token: Optional[str]) -> tuple:
    """鉴权并提取 uid，失败返回 (None, 错误响应)"""
    payload = require_valid_token(token or '')
    if payload.get('code') != 200:
        return None, payload
    return str(payload.get('uid', '') or '').strip(), None


# ============================================================
# 公开接口
# ============================================================

@router.post('/get_agreement')
async def get_agreement():
    """获取个人主页用户协议（不落库，后端文件下发便于随时修改）"""
    try:
        result = homepage_service.get_agreement()
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取协议失败'))
        return build_api_response(200, result.get('message', '获取协议成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页协议接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_published')
async def get_published_post(request_data: dict = Body(...)):
    """获取已发布主页信息（POST；管理员可携带 preview_token 预览未发布主页）"""
    body = request_data or {}
    return await _get_published(
        str(body.get('homepage_id', '') or '').strip(),
        str(body.get('preview_token', '') or '').strip(),
    )


@router.get('/get_published')
async def get_published_get(homepage_id: str = Query(''), preview_token: str = Query('')):
    """获取已发布主页信息（GET；支持管理员 preview_token 预览）"""
    return await _get_published(str(homepage_id or '').strip(), str(preview_token or '').strip())


async def _get_published(homepage_id: str, preview_token: str = ''):
    try:
        result = homepage_service.get_published(homepage_id, preview_token)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取主页失败'))
        return build_api_response(200, result.get('message', '获取主页成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取已发布主页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/proxy_entry')
async def proxy_entry_post(request_data: dict = Body(...)):
    """拉取入口 HTML（POST）"""
    return await _proxy_entry(str((request_data or {}).get('homepage_id', '') or '').strip())


@router.get('/proxy_entry')
async def proxy_entry_get(homepage_id: str = Query('')):
    """拉取入口 HTML（GET）"""
    return await _proxy_entry(str(homepage_id or '').strip())


async def _proxy_entry(homepage_id: str):
    try:
        result = homepage_service.proxy_entry(homepage_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '拉取入口失败'))
        return build_api_response(200, result.get('message', 'OK'), result.get('data', {}))
    except Exception:
        logger.exception('代理入口 HTML 接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_homepage_share_data')
async def get_homepage_share_data_post(request_data: dict = Body(...)):
    """获取主页注入沙箱的生涯数据（所有者信息 + 分享事件）。
    body 可传 homepage_id（按主页解析绑定分享）或 share_id（直接取指定分享）；
    主页未发布时可传 preview_token 预览。
    """
    payload = request_data or {}
    homepage_id = str(payload.get('homepage_id', '') or '').strip()
    share_id = str(payload.get('share_id', '') or '').strip()
    preview_token = str(payload.get('preview_token', '') or '').strip()
    try:
        result = homepage_service.get_homepage_share_data(homepage_id, share_id, preview_token)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取生涯数据失败'))
        return build_api_response(200, result.get('message', '获取成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页生涯数据接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 用户接口
# ============================================================

@router.post('/report')
async def report_homepage(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """举报主页（公开接口，不强制登录；按浏览器指纹限制审核中举报数）"""
    try:
        uid = ''
        if token:
            payload = require_valid_token(token)
            if payload.get('code') == 200:
                uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.report_homepage(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '举报失败'))
        return build_api_response(200, result.get('message', '举报成功'), result.get('data', {}))
    except Exception:
        logger.exception('举报主页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_quota')
async def get_quota(token: Optional[str] = Depends(oauth2_scheme)):
    """查询我的主页空间配额"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.get_quota(uid)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取配额失败'))
        return build_api_response(200, result.get('message', '获取配额成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页配额接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_zip_upload_signature')
async def get_zip_upload_signature(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """获取主页 ZIP 专用 bucket（OSS_HOMEPAGE_BUCKET）直传凭证。

    仅校验 token 身份与操作权限，不经通用上传配额预占/确认；
    目录固定为 {uid}/{homepage_id}/v{n}/source.zip（create 预生成 homepage_id+v1，republish 取当前版本+1）。
    """
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'upload')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.get_zip_upload_signature(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取上传凭证失败'))
        return build_api_response(200, result.get('message', '获取上传凭证成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页ZIP上传凭证接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/submit_audit')
async def submit_audit(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """提交审核：建主页(draft) + 建解压任务(pending) + 空间配额+1"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'write')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.submit_audit(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '提交审核失败'))
        return build_api_response(200, result.get('message', '提交成功'), result.get('data', {}))
    except Exception:
        logger.exception('提交主页审核接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/resubmit_audit')
async def resubmit_audit(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """重新发布：已发布主页提交新版本 ZIP，旧版本保持线上可用，新版本独立目录解压+审核"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'write')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.resubmit_audit(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '重新发布失败'))
        return build_api_response(200, result.get('message', '提交成功'), result.get('data', {}))
    except Exception:
        logger.exception('主页重新发布接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_my_list')
async def get_my_list(request_data: dict = Body(default={}), token: Optional[str] = Depends(oauth2_scheme)):
    """我的主页列表"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.get_my_list(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '查询失败'))
        return build_api_response(200, result.get('message', '获取列表成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取我的主页列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_career_homepage_list')
async def get_career_homepage_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """列出指定用户的已发布主页（生涯页右上角「访问主页」入口）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.get_career_homepage_list(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '查询失败'))
        return build_api_response(200, result.get('message', '获取主页列表成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取生涯页主页列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_detail')
async def get_detail(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """主页详情（上传者本人 / 归属用户管理者 / 管理员可查）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        homepage_id = str((request_data or {}).get('homepage_id', '') or '').strip()
        result = homepage_service.get_detail(uid, homepage_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '获取详情失败'))
        return build_api_response(200, result.get('message', '获取详情成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/update_info')
async def update_info(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """修改主页标题和描述（不影响代码包和审核状态）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'write')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.update_info(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '修改失败'))
        return build_api_response(200, result.get('message', '修改成功'), result.get('data', {}))
    except Exception:
        logger.exception('修改主页信息接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/bind_share')
async def bind_share(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """绑定生涯分享页"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'write')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        result = homepage_service.bind_share(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '绑定失败'))
        return build_api_response(200, result.get('message', '绑定分享页成功'), result.get('data', {}))
    except Exception:
        logger.exception('绑定分享页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_share_qrcode')
async def get_share_qrcode(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """生成主页分享小程序码（仅已发布）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.get_share_qrcode(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(400, result.get('message', '小程序码生成失败'))
        return build_api_response(200, result.get('message', '小程序码生成成功'), result.get('data', {}))
    except Exception:
        logger.exception('生成主页分享小程序码接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete')
async def delete_homepage(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """删除主页：清 OSS 解压产物 + 汇总记录退字节配额 + 源 ZIP 清理 + 退空间配额 + 硬删文档"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload, 'write')
        if blocked_response:
            return blocked_response
        uid = str(payload.get('uid', '') or '').strip()
        homepage_id = str((request_data or {}).get('homepage_id', '') or '').strip()
        result = homepage_service.delete_homepage(uid, homepage_id)
        if not result.get('success'):
            return build_api_response(400, result.get('message', '删除失败'))
        return build_api_response(200, result.get('message', '删除成功'), result.get('data', {}))
    except Exception:
        logger.exception('删除主页接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 管理员接口
# ============================================================

@router.post('/admin_preview_token')
async def admin_preview_token(request_data: dict = Body(default={}), token: Optional[str] = Depends(oauth2_scheme)):
    """获取未发布主页预览令牌（管理员）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_preview_token(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(403, result.get('message', '无管理员权限'))
        return build_api_response(200, result.get('message', '获取预览令牌成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页预览令牌接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_get_review_list')
async def admin_get_review_list(request_data: dict = Body(default={}), token: Optional[str] = Depends(oauth2_scheme)):
    """审核列表（管理员）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_get_review_list(uid, request_data or {})
        if not result.get('success'):
            return build_api_response(403, result.get('message', '无管理员权限'))
        return build_api_response(200, result.get('message', '获取审核列表成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页审核列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_review_pass')
async def admin_review_pass(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """审核通过（管理员）：pending_review → active"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_review_pass(uid, request_data or {})
        if not result.get('success'):
            message = result.get('message', '操作失败')
            return build_api_response(403 if '权限' in message else 400, message)
        return build_api_response(200, result.get('message', '审核通过'), result.get('data', {}))
    except Exception:
        logger.exception('主页审核通过接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_review_reject')
async def admin_review_reject(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """审核拒绝（管理员）：pending_review → rejected"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_review_reject(uid, request_data or {})
        if not result.get('success'):
            message = result.get('message', '操作失败')
            return build_api_response(403 if '权限' in message else 400, message)
        return build_api_response(200, result.get('message', '已拒绝'), result.get('data', {}))
    except Exception:
        logger.exception('主页审核拒绝接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_review_offline')
async def admin_review_offline(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """主页下架（管理员）：active → offline"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_review_offline(uid, request_data or {})
        if not result.get('success'):
            message = result.get('message', '操作失败')
            return build_api_response(403 if '权限' in message else 400, message)
        return build_api_response(200, result.get('message', '主页已下架'), result.get('data', {}))
    except Exception:
        logger.exception('主页下架接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_ack_report')
async def admin_ack_report(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """标记举报记录为已知晓（管理员）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_ack_report(uid, request_data or {})
        if not result.get('success'):
            message = result.get('message', '操作失败')
            return build_api_response(403 if '权限' in message else 400, message)
        return build_api_response(200, result.get('message', '已标记为已知晓'), result.get('data', {}))
    except Exception:
        logger.exception('标记举报已知晓接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/admin_delete_report')
async def admin_delete_report(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """删除举报记录（管理员）"""
    try:
        uid, error_response = _require_uid(token)
        if error_response:
            return error_response
        result = homepage_service.admin_delete_report(uid, request_data or {})
        if not result.get('success'):
            message = result.get('message', '操作失败')
            return build_api_response(403 if '权限' in message else 400, message)
        return build_api_response(200, result.get('message', '举报记录已删除'), result.get('data', {}))
    except Exception:
        logger.exception('删除举报记录接口执行失败')
        return build_api_response(500, '内部错误')
