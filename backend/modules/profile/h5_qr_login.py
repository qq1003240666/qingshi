"""H5 扫码登录：H5 生成一次性 ticket 与小程序码，小程序内确认后 H5 轮询换取登录态。

账号体系复用小程序：确认方就是小程序当前登录用户，因此不需要 unionid，也不会产生重复账号。
"""
import datetime
import secrets
from typing import Any, Dict

from pymongo import ReturnDocument

from config import EXPERIENCE_USER_UID
from shared.response import build_api_response
from shared.time_utils import build_future_datetime, format_time_text
from shared.wechat_openapi import generate_platform_qrcode
from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('PROFILE')

# 扫码登录凭证有效期（分钟）
H5_LOGIN_TICKET_EXPIRE_MINUTES = 1
# 小程序码落地页（需与 pages.json 注册路径一致）
H5_LOGIN_TICKET_PAGE = 'pages/profile/login/qrConfirm'


def _find_ticket(ticket_id: str) -> Dict[str, Any]:
    safe_ticket_id = str(ticket_id or '').strip()
    if not safe_ticket_id:
        return {}
    result = db_operator.find_one('login_tickets', {'ticket_id': safe_ticket_id})
    if not result.get('success') or not result.get('data'):
        return {}
    return result['data'] or {}


def _is_ticket_expired(ticket_document: Dict[str, Any]) -> bool:
    """TTL 索引清理有延迟，这里按 expire_at 再判一次。"""
    expire_at = ticket_document.get('expire_at')
    if not isinstance(expire_at, datetime.datetime):
        return False
    return expire_at <= datetime.datetime.utcnow()


def create_h5_login_ticket(client_platform: str = 'h5') -> Dict[str, Any]:
    """生成一次性扫码登录凭证与小程序码。"""
    # 微信小程序码 scene 上限 32 字符，ticket_id 控制在 27 字符内
    ticket_id = f"lt_{secrets.token_hex(12)}"
    now_text = format_time_text()
    ticket_document = {
        'ticket_id': ticket_id,
        'status': 'pending',
        'uid': '',
        'client_platform': str(client_platform or 'h5').strip() or 'h5',
        'consumed': False,
        'created_at': now_text,
        'confirmed_at': '',
        'consumed_at': '',
        'expire_at': build_future_datetime(H5_LOGIN_TICKET_EXPIRE_MINUTES),
    }
    insert_result = db_operator.insert_one('login_tickets', ticket_document)
    if not insert_result.get('success'):
        return build_api_response(500, '生成扫码登录凭证失败')

    qrcode_result = generate_platform_qrcode(
        client_platform='mp-weixin',
        scene=ticket_id,
        page=H5_LOGIN_TICKET_PAGE,
        width=430,
        is_hyaline=True,
        check_path=False,
        timeout=15,
    )
    if not qrcode_result.get('success'):
        # 生成失败随手清掉 ticket，避免留下无效凭证
        db_operator.delete_one('login_tickets', {'ticket_id': ticket_id})
        return build_api_response(500, qrcode_result.get('message') or '小程序码生成失败')
    return build_api_response(200, '生成扫码登录凭证成功', {
        'ticket_id': ticket_id,
        'qrcode_base64': qrcode_result.get('data', {}).get('qr_code_base64', ''),
        'expire_seconds': H5_LOGIN_TICKET_EXPIRE_MINUTES * 60,
    })


def confirm_h5_login_ticket(uid: str, ticket_id: str) -> Dict[str, Any]:
    """小程序内确认登录：把当前登录用户绑定到 ticket。"""
    safe_uid = str(uid or '').strip()
    safe_ticket_id = str(ticket_id or '').strip()
    if not safe_uid:
        return build_api_response(401, '请先登录小程序')
    if safe_uid == EXPERIENCE_USER_UID:
        # 体验用户不是真实账号，不能用于网页登录
        return build_api_response(403, '请先在小程序完成登录后再确认')
    if not safe_ticket_id:
        return build_api_response(400, '缺少 ticket_id')
    ticket_document = _find_ticket(safe_ticket_id)
    if not ticket_document or _is_ticket_expired(ticket_document):
        return build_api_response(404, '二维码已失效，请在网页刷新后重试')
    if ticket_document.get('status') == 'confirmed':
        if str(ticket_document.get('uid', '')).strip() == safe_uid:
            return build_api_response(200, '已确认登录', {'ticket_id': safe_ticket_id})
        return build_api_response(400, '该二维码已被其他账号确认')
    update_result = db_operator.update_one(
        'login_tickets',
        {'ticket_id': safe_ticket_id, 'status': 'pending'},
        {'status': 'confirmed', 'uid': safe_uid, 'confirmed_at': format_time_text()},
        upsert=False,
        use_set=True,
    )
    if not update_result.get('success') or int((update_result.get('data') or {}).get('matched_count', 0) or 0) <= 0:
        return build_api_response(400, '二维码已失效，请在网页刷新后重试')
    return build_api_response(200, '已确认登录', {'ticket_id': safe_ticket_id})


def query_h5_login_ticket(ticket_id: str) -> Dict[str, Any]:
    """H5 轮询：待确认返回 pending；已确认则一次性下发登录态。"""
    safe_ticket_id = str(ticket_id or '').strip()
    if not safe_ticket_id:
        return build_api_response(400, '缺少 ticket_id')
    ticket_document = _find_ticket(safe_ticket_id)
    if not ticket_document or _is_ticket_expired(ticket_document):
        return build_api_response(404, '二维码已失效，请刷新重试')
    if str(ticket_document.get('status', '')).strip() != 'confirmed':
        return build_api_response(200, '等待确认', {'status': 'pending'})

    # 原子标记已消费，避免同一 ticket 重复下发登录态
    collection = db_operator.get_collection('login_tickets')
    if collection is None:
        return build_api_response(500, '数据库连接不可用')
    consumed_document = collection.find_one_and_update(
        {'ticket_id': safe_ticket_id, 'status': 'confirmed', 'consumed': {'$ne': True}},
        {'$set': {'consumed': True, 'consumed_at': format_time_text()}},
        return_document=ReturnDocument.AFTER,
    )
    if not consumed_document:
        return build_api_response(400, '该二维码已使用，请刷新后重新扫码')

    confirmed_uid = str(consumed_document.get('uid', '')).strip()
    if not confirmed_uid:
        return build_api_response(500, '登录凭证数据异常，请刷新重试')
    if confirmed_uid == EXPERIENCE_USER_UID:
        return build_api_response(403, '扫码账号未登录，请在小程序登录后重新扫码')

    from modules.profile.service import build_login_response
    login_response = build_login_response(confirmed_uid, client_platform='h5')
    if login_response.get('code') != 200:
        # 登录态下发失败时回滚消费标记，允许 H5 继续轮询重试
        db_operator.update_one('login_tickets', {'ticket_id': safe_ticket_id}, {'consumed': False, 'consumed_at': ''}, upsert=False, use_set=True)
        return login_response
    login_response['data']['status'] = 'confirmed'
    return login_response
