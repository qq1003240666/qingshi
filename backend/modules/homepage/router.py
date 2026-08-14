"""homepage 模块路由层

前缀 /homepage，完全独立，不修改其他模块路由。
鉴权模式与现有模块一致：oauth2_scheme + require_valid_token + ensure_experience_user_action_allowed。
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Request, Query
from fastapi.security import OAuth2PasswordBearer

from shared.response import build_api_response
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed
from shared.user_lookup import get_user_auth_by_uid
from shared.wechat_openapi import generate_platform_qrcode
from utils.logging_utils import get_logger

from modules.homepage import service as homepage_service

logger = get_logger('HOMEPAGE_ROUTER')

router = APIRouter(prefix='/homepage', tags=['homepage'])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='token', auto_error=False)


# ============================================================
# 协议
# ============================================================

@router.post('/get_agreement')
async def get_agreement():
    """获取用户协议（无鉴权）"""
    try:
        result = homepage_service.get_agreement()
        return build_api_response(200, result.get('message', '获取协议成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取用户协议接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/confirm_agreement')
async def confirm_agreement(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """确认用户协议"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        result = homepage_service.confirm_agreement(current_uid)
        return build_api_response(result.get('success') and 200 or 400, result.get('message', '确认失败'), result.get('data', {}))
    except Exception:
        logger.exception('确认用户协议接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 配额 + 充值
# ============================================================

@router.post('/get_quota')
async def get_quota(token: Optional[str] = Depends(oauth2_scheme)):
    """获取用户配额（已用/总数）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        result = homepage_service.get_quota(current_uid)
        return build_api_response(200, result.get('message', '获取配额成功'), result.get('data', {}))
    except Exception:
        logger.exception('获取配额接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/create_recharge_order')
async def create_recharge_order(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """创建充值订单：space 空间配额 ¥10/个，audit 审核配额 ¥1/次"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        quota_type = str(request_data.get('quota_type', 'space') or 'space').strip().lower()
        quota_count = int(request_data.get('quota_count', 1) or 1)
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        auth_document = get_user_auth_by_uid(current_uid)
        if not auth_document:
            return build_api_response(403, '用户认证信息不存在')
        if client_platform == 'mp-toutiao':
            dy_openid = str(auth_document.get('dy_openid', '') or '').strip()
            if not dy_openid:
                return build_api_response(400, '当前账号缺少抖音支付身份标识，请使用抖音登录')
            result = homepage_service.create_douyin_recharge_order(current_uid, dy_openid, quota_type, quota_count)
        else:
            wx_openid = str(auth_document.get('wx_openid', '') or '').strip()
            if not wx_openid:
                return build_api_response(400, '当前账号缺少微信支付身份标识，请使用微信登录')
            result = homepage_service.create_recharge_order(current_uid, wx_openid, quota_type, quota_count)
        if result.get('success'):
            return build_api_response(200, result.get('message', '下单成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '下单失败'), result.get('data', {}))
    except Exception:
        logger.exception('创建充值订单接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/recharge_pay_notify')
async def recharge_pay_notify(request: Request):
    """充值支付回调（无鉴权，微信服务器调用）"""
    try:
        body_bytes = await request.body()
        timestamp = str(request.headers.get('Wechatpay-Timestamp', '') or '').strip()
        nonce = str(request.headers.get('Wechatpay-Nonce', '') or '').strip()
        signature = str(request.headers.get('Wechatpay-Signature', '') or '').strip()
        serial = str(request.headers.get('Wechatpay-Serial', '') or '').strip()
        if not timestamp or not nonce or not signature:
            return {'code': 'FAIL', 'message': '缺少微信支付回调签名头'}
        result = homepage_service.handle_recharge_pay_notify(body_bytes, timestamp, nonce, signature, serial)
        if result.get('success'):
            return {'code': 'SUCCESS', 'message': '成功'}
        return {'code': 'FAIL', 'message': result.get('message', '处理失败')}
    except Exception:
        logger.exception('充值支付回调接口执行失败')
        return {'code': 'FAIL', 'message': '内部错误'}


@router.post('/repair_recharge_orders')
async def repair_recharge_orders(token: Optional[str] = Depends(oauth2_scheme)):
    """批量修复当前用户最近 10 条「充值回调漏处理」的订单（微信支付成功但配额没到账）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        result = homepage_service.repair_user_homepage_recharge_orders(current_uid)
        return build_api_response(result.get('success') and 200 or 400,
                                   result.get('message', '检查订单失败'),
                                   result.get('data', {}))
    except Exception:
        logger.exception('修复充值订单接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_recharge_order_status')
async def get_recharge_order_status(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """按订单号查询充值订单状态（仅限本人），若微信已支付但本地未到账则自动补发"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        order_no = str(request_data.get('order_no', '') or '').strip()
        result = homepage_service.get_homepage_recharge_order_status(current_uid, order_no)
        return build_api_response(result.get('success') and 200 or 400,
                                   result.get('message', '查询订单失败'),
                                   result.get('data', {}))
    except Exception:
        logger.exception('查询充值订单状态接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 上传 / 审核
# ============================================================

@router.post('/upload')
async def upload_homepage(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """上传完成后的业务确认：创建草稿记录

    前端先用 utils/upload.js 的 uploadFilesWithOss(biz_type=homepage) 上传 ZIP 到 OSS，
    拿到 upload_file_id 后调本接口创建主页草稿。
    """
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        upload_file_id = str(request_data.get('upload_file_id', '') or '').strip()
        of_uid = str(request_data.get('of_uid', '') or current_uid).strip()
        title = str(request_data.get('title', '') or '').strip()
        description = str(request_data.get('description', '') or '').strip()
        reupload_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not upload_file_id:
            return build_api_response(400, '缺少 upload_file_id')
        if not of_uid:
            return build_api_response(400, '缺少 of_uid')
        result = homepage_service.create_homepage_draft(current_uid, of_uid, upload_file_id, title, description, reupload_homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '创建成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '创建失败'), result.get('data', {}))
    except Exception:
        logger.exception('上传主页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/submit_audit')
async def submit_audit(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """提交审核"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.submit_audit(current_uid, homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '审核完成'), result.get('data', {}))
        return build_api_response(400, result.get('message', '审核失败'), result.get('data', {}))
    except Exception:
        logger.exception('提交审核接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 列表 / 详情 / 删除
# ============================================================

@router.post('/get_my_list')
async def get_my_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """我的主页列表"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        of_uid = str(request_data.get('of_uid', '') or '').strip()
        status = str(request_data.get('status', '') or '').strip()
        page = int(request_data.get('page', 1) or 1)
        page_size = int(request_data.get('page_size', 20) or 20)
        result = homepage_service.get_my_list(current_uid, of_uid, status, page, page_size)
        if result.get('success'):
            return build_api_response(200, result.get('message', '获取列表成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '获取失败'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_detail')
async def get_detail(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """主页详情"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.get_detail(current_uid, homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '获取详情成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '获取失败'), result.get('data', {}))
    except Exception:
        logger.exception('获取主页详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete')
async def delete_homepage(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """删除主页"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.delete_homepage(current_uid, homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '删除成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '删除失败'), result.get('data', {}))
    except Exception:
        logger.exception('删除主页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/update_info')
async def update_info(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """修改主页标题和描述"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        title = str(request_data.get('title', '') or '').strip()
        description = str(request_data.get('description', '') or '').strip()
        result = homepage_service.update_info(current_uid, homepage_id, title, description)
        if result.get('success'):
            return build_api_response(200, result.get('message', '修改成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '修改失败'), result.get('data', {}))
    except Exception:
        logger.exception('修改主页信息接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 绑定分享
# ============================================================

@router.post('/bind_share')
async def bind_share(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """绑定生涯分享页"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        share_id = str(request_data.get('share_id', '') or '').strip()
        if not homepage_id or not share_id:
            return build_api_response(400, '缺少 homepage_id 或 share_id')
        result = homepage_service.bind_share(current_uid, homepage_id, share_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '绑定成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '绑定失败'), result.get('data', {}))
    except Exception:
        logger.exception('绑定分享接口执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 公开获取（无鉴权，web 渲染层调用）
# ============================================================

@router.post('/get_published')
async def get_published(request_data: dict = Body(...)):
    """获取已发布主页（无鉴权，供 qingshi-web 沙箱渲染层调用）"""
    try:
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.get_published(homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '获取成功'), result.get('data', {}))
        return build_api_response(404, result.get('message', '获取失败'), result.get('data', {}))
    except Exception:
        logger.exception('获取已发布主页接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_share_qrcode')
async def get_share_qrcode(request_data: dict = Body(...)):
    """生成个人主页分享小程序码（无鉴权）

    微信扫码 → 打开小程序 pages/discover/mySpace/mySpaceWebview?home_id=<homepage_id>
    → 小程序 web-view 打开 H5 Viewer 沙箱页。

    返回：
      qrcode_data_uri: data:image/png;base64,xxx（可直接放 <img src>）
      qrcode_base64: 纯 base64（不带前缀）
    """
    try:
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        client_platform = str(request_data.get('client_platform', '') or 'mp-weixin').strip()
        logger.info(f'[homepage/get_share_qrcode] 收到请求，入参 homepage_id = {homepage_id!r}, client_platform = {client_platform!r}')
        if not homepage_id:
            logger.warning('[homepage/get_share_qrcode] 缺少 homepage_id，返回 400')
            return build_api_response(400, '缺少 homepage_id')
        result = generate_platform_qrcode(
            client_platform=client_platform,
            scene=homepage_id,
            page='pages/discover/mySpace/mySpaceWebview',
            width=430,
            is_hyaline=False,
            check_path=False,
        )
        logger.info(f'[homepage/get_share_qrcode] generate_wechat_unlimited_qrcode 返回：success={result.get("success")}, message={result.get("message")!r}, data keys={list((result.get("data") or {}).keys())}')
        if not result.get('success'):
            logger.warning(f'[homepage/get_share_qrcode] 生成失败：{result.get("message")}，返回 400')
            return build_api_response(400, result.get('message') or '小程序码生成失败', {})
        b64_raw = str(result.get('data', {}).get('qr_code_base64', '') or '').strip()
        logger.info(f'[homepage/get_share_qrcode] 成功拿到 qr_code_base64，长度 = {len(b64_raw)} | 前缀 = {b64_raw[:40]!r}...')
        if b64_raw.startswith('data:image/png;base64,'):
            b64_raw = b64_raw[len('data:image/png;base64,'):]
        data_uri = f'data:image/png;base64,{b64_raw}' if b64_raw else ''
        resp_payload = {
            'qrcode_base64': b64_raw,
            'qrcode_data_uri': data_uri,
            'homepage_id': homepage_id,
            'page': 'pages/discover/mySpace/mySpaceWebview',
            'scene': homepage_id,
        }
        logger.info(
            f'[homepage/get_share_qrcode] 返回 200：data_uri 长度 = {len(data_uri)} | '
            f'base64 长度 = {len(b64)} | homepage_id = {homepage_id!r}'
        )
        return build_api_response(200, '小程序码生成成功', resp_payload)
    except Exception:
        logger.exception('生成主页分享小程序码接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/proxy_entry')
async def proxy_entry_post(request_data: dict = Body(...)):
    """沙箱渲染层拉入口 HTML（无鉴权，只读，不修改 OSS 上任何源文件）

    浏览器直接跨域 fetch OSS 的 index.html 受 CORS 限制，所以前端优先走同源本接口，
    拿到 entry_html / entry_base_url / entry_url 后再构造 iframe 的 srcdoc，
    注入 <base> 标签和路径补丁脚本，避免绝对根路径错配。
    """
    try:
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not homepage_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.proxy_entry_html(homepage_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '获取成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '获取失败'), {})
    except Exception:
        logger.exception('沙箱入口 HTML 代理接口执行失败')
        return build_api_response(500, '内部错误')


@router.get('/proxy_entry')
async def proxy_entry_get(homepage_id: str = Query(..., alias='homepage_id')):
    """GET 形式：?homepage_id=xxx（方便浏览器直接调试）"""
    try:
        safe_id = str(homepage_id or '').strip()
        if not safe_id:
            return build_api_response(400, '缺少 homepage_id')
        result = homepage_service.proxy_entry_html(safe_id)
        if result.get('success'):
            return build_api_response(200, result.get('message', '获取成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '获取失败'), {})
    except Exception:
        logger.exception('沙箱入口 HTML 代理接口(GET)执行失败')
        return build_api_response(500, '内部错误')


# ============================================================
# 举报
# ============================================================

@router.post('/report')
async def report_homepage(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """举报主页"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '') or '').strip()
        if not current_uid:
            return build_api_response(500, '当前登录状态无效')
        homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        report_type = str(request_data.get('report_type', '') or '').strip()
        report_content = str(request_data.get('report_content', '') or '').strip()
        if not homepage_id or not report_type:
            return build_api_response(400, '缺少 homepage_id 或 report_type')
        result = homepage_service.report_homepage(current_uid, homepage_id, report_type, report_content)
        if result.get('success'):
            return build_api_response(200, result.get('message', '举报成功'), result.get('data', {}))
        return build_api_response(400, result.get('message', '举报失败'), result.get('data', {}))
    except Exception:
        logger.exception('举报主页接口执行失败')
        return build_api_response(500, '内部错误')
