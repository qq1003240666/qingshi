"""
Service module - business logic functions.
Auto-extracted from app.py. Review and verify imports.
"""
import base64
import datetime
import hashlib
import hmac
import json
import mimetypes
import os
import random
import re
import secrets
import threading
import time
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from pymongo import ReturnDocument

from config import *
from shared.response import build_api_response
from shared.time_utils import now_ts, now_ms, format_time_text, format_ymdhms_for_id, parse_time_text_to_ts, parse_request_int_field, parse_request_number_field, parse_flexible_date_tuple, build_future_time_text, build_future_datetime
from shared.uid_utils import generate_uid, generate_tmp_user_uid, generate_upload_file_id, generate_career_event_id, generate_family_layer_id, generate_message_id, generate_time_capsule_id, generate_time_capsule_receiver_record_id, generate_storage_quota_pay_order_no, generate_storage_quota_pay_log_id, generate_storage_quota_redeem_code_id, generate_invite_code_id, generate_invite_code, generate_tmp_user_replace_secret, generate_engraving_image_id, generate_engraving_report_id, is_tmp_user_uid, is_normal_user_uid, is_valid_user_uid, ensure_existing_user_uid
from shared.user_lookup import get_user_profile, get_tmp_user_profile, get_userinfo_by_uid, get_userinfo_by_phone, get_user_auth_by_field, get_user_auth_by_uid, update_user_login_time, format_userinfo_manage_data, can_manage_target_user, ensure_existing_user_uid
from shared.auth_deps import require_valid_token, ensure_experience_user_action_allowed, build_experience_user_forbidden_response
from shared.file_lifecycle import get_storage_quota, get_or_init_user_storage_quota, update_upload_file_lifecycle, update_upload_file_audit_fields, batch_set_upload_files_usage_status, cleanup_upload_files_and_release_quota, resolve_upload_file_usage_status, resolve_upload_file_audit_status, build_upload_file_status, build_upload_file_status_query, get_upload_file_by_id
from shared.media_utils import normalize_media_type
from shared.audit_trigger import audit_text_fields_before_save
from modules.common.service import cleanup_upload_file_business_references, list_oss_objects, start_media_audit_jobs, delete_oss_object, is_pending_upload_file_expired
from modules.message.builders import build_storage_quota_recharge_success_message, build_storage_sync_message
from utils.mongodb_utils import db_operator
from utils.jwt_utils import generate_jwt_token, verify_jwt_token
from utils.logging_utils import get_logger, get_rotating_file_logger

# Lazy cross-module imports — imported inside functions that need them:
#   from modules.familytree.service import (
#       init_family_uid_collation_layer, get_family_layer_document,
#       normalize_family_layer_members, normalize_family_uid_list,
#       normalize_parent_uid_slots, replace_uid_in_unique_list,
#       replace_uid_in_family_layer_document,
#   )
#   from modules.career.service import init_career_timeline

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except Exception:
    x509 = None
    hashes = None
    serialization = None
    padding = None
    AESGCM = None

logger = get_logger(__name__.split('.')[-1].upper())
content_audit_logger = get_rotating_file_logger('CONTENT_AUDIT', 'content_audit.log')


def normalize_manage_uids_for_edit(manage_uids: Any, target_uid: str, current_uid: str) -> Dict[str, Any]:
    if not isinstance(manage_uids, list):
        return {'success': False, 'message': 'manage_uids 必须是数组', 'data': {}}
    safe_target_uid = ensure_existing_user_uid(target_uid)
    safe_current_uid = str(current_uid or '').strip()
    if not safe_target_uid:
        return {'success': False, 'message': '目标用户不存在', 'data': {}}
    if safe_current_uid != safe_target_uid:
        return {'success': False, 'message': '仅成员本人可修改管理人', 'data': {}}
    normalized_manage_uids = []
    invalid_uid_list = []
    for item in manage_uids:
        safe_uid = ensure_existing_user_uid(item)
        if not safe_uid:
            invalid_uid_list.append(str(item or '').strip())
            continue
        if safe_uid not in normalized_manage_uids:
            normalized_manage_uids.append(safe_uid)
    if invalid_uid_list:
        return {'success': False, 'message': 'manage_uids 包含无效 uid', 'data': {'invalid_uids': invalid_uid_list}}
    if safe_target_uid not in normalized_manage_uids:
        normalized_manage_uids.insert(0, safe_target_uid)
    return {'success': True, 'message': '管理人校验通过', 'data': {'manage_uids': normalized_manage_uids}}


def normalize_edit_userinfo_data(edit_dict: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(edit_dict, dict):
        return {}
    safe_edit_dict = {}
    allowed_fields = {'avatar', 'nickname', 'gender', 'birthday', 'bio', 'deathday', 'manage_uids', 'phone', 'region', 'label'}
    for field_name, field_value in edit_dict.items():
        normalized_field_name = str(field_name).strip() if isinstance(field_name, str) else ''
        if not normalized_field_name or normalized_field_name not in allowed_fields:
            continue
        if normalized_field_name == 'manage_uids':
            continue
        if normalized_field_name == 'label':
            if not isinstance(field_value, list):
                continue
            normalized_label_list = []
            for item in field_value:
                safe_text = str(item or '').strip()
                if not safe_text or safe_text in normalized_label_list:
                    continue
                normalized_label_list.append(safe_text)
            safe_edit_dict[normalized_field_name] = normalized_label_list
            continue
        if normalized_field_name == 'gender':
            try:
                safe_edit_dict[normalized_field_name] = int(field_value or 0)
            except Exception:
                continue
            continue
        safe_edit_dict[normalized_field_name] = str(field_value or '').strip()
    return safe_edit_dict


def build_refresh_token(uid: str, client_platform: str = 'unknown') -> Dict[str, Any]:
    created_at = format_time_text()
    expires_at = build_future_datetime(minutes=REFRESH_TOKEN_EXPIRE_MINUTES)
    refresh_token = secrets.token_urlsafe(32)
    refresh_token_hash = hashlib.sha256(refresh_token.encode('utf-8')).hexdigest()
    return {
        'created_at': created_at,
        'expires_at': expires_at,
        'refresh_token': refresh_token,
        'refresh_token_hash': refresh_token_hash,
        'uid': str(uid or '').strip(),
        'client_platform': normalize_client_platform(client_platform)
    }


def create_refresh_token(uid: str, client_platform: str = 'unknown') -> Dict[str, Any]:
    token_document = build_refresh_token(uid, client_platform)
    try:
        result = db_operator.update_one(
            'refresh_tokens',
            {'uid': token_document['uid'], 'client_platform': token_document['client_platform']},
            token_document,
            upsert=True,
            use_set=True
        )
    except Exception:
        result = {'success': False, 'data': {}, 'message': '写入 refresh_token 失败'}
    # 兼容旧库：若数据库仍是 uid 单字段唯一索引，插入新平台记录会触发唯一键冲突，回退为按 uid 覆盖
    if not result['success']:
        try:
            result = db_operator.update_one(
                'refresh_tokens',
                {'uid': token_document['uid']},
                token_document,
                upsert=True,
                use_set=True
            )
        except Exception:
            result = {'success': False, 'data': {}, 'message': '写入 refresh_token 失败'}
    if not result['success']:
        return {'success': False, 'message': 'refresh_token 创建失败', 'data': {}}
    return {'success': True, 'message': 'refresh_token 创建成功', 'data': token_document}


def is_sha256_hex(token_text: str) -> bool:
    return bool(isinstance(token_text, str) and re.fullmatch(r'[0-9a-fA-F]{64}', token_text.strip()))


def get_refresh_token_record(refresh_token_value: str) -> Dict[str, Any]:
    safe_refresh_token_value = str(refresh_token_value or '').strip()
    if not safe_refresh_token_value:
        return {'success': False, 'data': {}, 'message': '缺少 refresh_token'}
    refresh_token_hash = safe_refresh_token_value.lower() if is_sha256_hex(safe_refresh_token_value) else hashlib.sha256(safe_refresh_token_value.encode('utf-8')).hexdigest()
    result = db_operator.find_one('refresh_tokens', {'refresh_token_hash': refresh_token_hash})
    if not result['success']:
        return {'success': False, 'data': {}, 'message': '查询 refresh_token 失败'}
    token_record = result['data'] or {}
    if not token_record:
        fallback_result = db_operator.find_one('refresh_tokens', {'refresh_token': safe_refresh_token_value})
        if not fallback_result['success']:
            return {'success': False, 'data': {}, 'message': '查询 refresh_token 失败'}
        token_record = fallback_result['data'] or {}
    if not token_record:
        content_audit_logger.warning('refresh_token 未命中 | input_len=%s | hash=%s', len(safe_refresh_token_value or ''), refresh_token_hash)
    if not token_record:
        return {'success': False, 'data': {}, 'message': '登录已失效，请重新登录'}
    return {'success': True, 'data': {'token_record': token_record, 'refresh_token_hash': refresh_token_hash}, 'message': 'refresh_token 校验通过'}


def build_storage_quota_package_list() -> List[Dict[str, Any]]:
    return [
        {
            'package_id': 'quota_100m',
            'package_name': '100M 配额包',
            'display_size': '100M',
            'display_price': '20元',
            'quota_bytes': 100 * 1024 * 1024,
            'price_fen': 2000,
            'description': '建议轻度使用用户购买',
            'sort_order': 1,
            'status': 'enabled'
        },
        {
            'package_id': 'quota_500m',
            'package_name': '500M 配额包',
            'display_size': '500M',
            'display_price': '95元',
            'quota_bytes': 500 * 1024 * 1024,
            'price_fen': 9500,
            'description': '建议中度使用，将本应用作为日记记录生活',
            'sort_order': 2,
            'status': 'enabled'
        },
        {
            'package_id': 'quota_1g',
            'package_name': '1G 配额包',
            'display_size': '1G',
            'display_price': '180元',
            'quota_bytes': 1024 * 1024 * 1024,
            'price_fen': 18000,
            'description': '重度使用，既可以丰富自己的故事，也可以帮助其他人丰富他人的经历',
            'sort_order': 3,
            'status': 'enabled'
        }
    ]


def get_storage_quota_package(package_id: str) -> Dict[str, Any]:
    safe_package_id = str(package_id or '').strip()
    if not safe_package_id:
        return {}
    for package_item in build_storage_quota_package_list():
        if str(package_item.get('package_id', '')).strip() == safe_package_id and str(package_item.get('status', 'enabled')).strip() == 'enabled':
            return dict(package_item)
    return {}


def sync_storage_quota_package_collection() -> None:
    now_text = format_time_text()
    for package_item in build_storage_quota_package_list():
        db_operator.update_one('storage_quota_packages', {'package_id': package_item['package_id']}, {
            **package_item,
            'created_at': now_text,
            'updated_at': now_text
        }, upsert=True, use_set=True)


def normalize_client_platform(client_platform: Any) -> str:
    safe_platform = str(client_platform or '').strip().lower()
    if not safe_platform:
        return 'unknown'
    if safe_platform in ('web', 'web-pc', 'web-mobile'):
        return 'h5'
    return safe_platform


def build_storage_quota_contact_message(client_platform: str) -> str:
    platform_label_map = {
        'mp-weixin': '微信小程序',
        'mp-toutiao': '抖音小程序',
        'h5': 'H5',
        'app-plus': 'App'
    }
    platform_label = platform_label_map.get(client_platform, '当前平台')
    return f'{platform_label}暂不支持在线支付，请联系作者微信 {SUPPORT_CONTACT_WECHAT} 开通配额。'


def resolve_storage_quota_pay_plan(client_platform: str, auth_document: Dict[str, Any]) -> Dict[str, Any]:
    safe_platform = normalize_client_platform(client_platform)
    if safe_platform == 'mp-weixin':
        wx_openid = str(auth_document.get('wx_openid', '')).strip()
        if not wx_openid:
            return {
                'success': False,
                'message': '当前账号未绑定微信 openid'
            }
        if not WX_STORAGE_PAY_ENABLED:
            return {
                'success': True,
                'pay_channel': 'manual_contact',
                'pay_action': 'contact',
                'payer_platform': 'wx_mini',
                'payer_id': wx_openid,
                'contact_message': '微信小程序支付能力尚未完成商户配置，请先联系作者手动开通配额。'
            }
        return {
            'success': True,
            'pay_channel': 'wx_jsapi',
            'pay_action': 'requestPayment',
            'payer_platform': 'wx_mini',
            'payer_id': wx_openid,
            'contact_message': ''
        }
    if safe_platform == 'h5':
        return {
            'success': True,
            'pay_channel': 'manual_contact',
            'pay_action': 'contact',
            'payer_platform': 'h5',
            'payer_id': '',
            'contact_message': build_storage_quota_contact_message(safe_platform)
        }
    if safe_platform == 'app-plus':
        return {
            'success': True,
            'pay_channel': 'manual_contact',
            'pay_action': 'contact',
            'payer_platform': 'app',
            'payer_id': '',
            'contact_message': build_storage_quota_contact_message(safe_platform)
        }
    if safe_platform == 'mp-toutiao':
        dy_openid = str(auth_document.get('dy_openid', '')).strip()
        if not dy_openid:
            return {
                'success': False,
                'message': '当前账号未绑定抖音 openid'
            }
        if not WX_STORAGE_PAY_ENABLED:
            return {
                'success': True,
                'pay_channel': 'manual_contact',
                'pay_action': 'contact',
                'payer_platform': 'dy_mini',
                'payer_id': dy_openid,
                'contact_message': f'抖音小程序在线支付暂未启用，请联系作者微信 {SUPPORT_CONTACT_WECHAT} 开通配额。'
            }
        return {
            'success': True,
            'pay_channel': 'dy_jsapi',
            'pay_action': 'requestPayment',
            'payer_platform': 'dy_mini',
            'payer_id': dy_openid,
            'contact_message': ''
        }
    return {
        'success': True,
        'pay_channel': 'manual_contact',
        'pay_action': 'contact',
        'payer_platform': safe_platform,
        'payer_id': '',
        'contact_message': build_storage_quota_contact_message(safe_platform)
    }


def build_storage_quota_order_log_document(order_no: str, action: str, content: Any, operator_type: str = 'system') -> Dict[str, Any]:
    return {
        'log_id': generate_storage_quota_pay_log_id(),
        'order_no': str(order_no or '').strip(),
        'action': str(action or '').strip(),
        'content': content if isinstance(content, (dict, list)) else {'text': str(content or '')},
        'operator_type': str(operator_type or 'system').strip() or 'system',
        'created_at': format_time_text()
    }


def format_storage_quota_size(size_bytes: Any) -> str:
    try:
        safe_size = max(int(size_bytes or 0), 0)
    except Exception:
        safe_size = 0
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    size_value = float(safe_size)
    unit_index = 0
    while size_value >= 1024 and unit_index < len(units) - 1:
        size_value /= 1024
        unit_index += 1
    if unit_index == 0:
        return f'{int(size_value)} {units[unit_index]}'
    return f'{size_value:.2f} {units[unit_index]}'


def normalize_storage_quota_redeem_code(code_value: Any) -> str:
    safe_code = str(code_value or '').strip().upper()
    safe_code = re.sub(r'[^A-Z0-9]', '', safe_code)
    return safe_code


def build_storage_quota_redeem_code_document(code: str, quota_bytes: int, created_by: str = 'system', note: str = '', reward_prompt: str = '') -> Dict[str, Any]:
    now_text = format_time_text()
    stop_redeem_at_datetime = datetime.datetime.utcnow() + datetime.timedelta(days=7)
    return {
        'redeem_code_id': generate_storage_quota_redeem_code_id(),
        'code': normalize_storage_quota_redeem_code(code),
        'quota_bytes': max(int(quota_bytes or 0), 0),
        'status': 'active',
        'reward_prompt': str(reward_prompt or '').strip() or '您的配额已增加',
        'created_at': now_text,
        'updated_at': now_text,
        'stop_redeem_at': stop_redeem_at_datetime,
        'stop_redeem_at_text': stop_redeem_at_datetime.strftime('%Y-%m-%d %H:%M:%S'),
        'redeemed_at': '',
        'redeemed_uid': '',
        'created_by': str(created_by or 'system').strip() or 'system',
        'note': str(note or '').strip(),
    }


def build_redeemed_storage_quota_stop_time() -> datetime.datetime:
    return datetime.datetime.utcnow() + datetime.timedelta(days=180)


# 存储配额充值成功消息构建已迁移至 modules.message.builders.storage
# build_storage_quota_recharge_success_message 通过顶部 import 引入



def build_storage_quota_pay_response(order_document: Dict[str, Any], pay_plan: Dict[str, Any], pay_payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    payload = pay_payload if isinstance(pay_payload, dict) else {}
    response_data = {
        'order_no': str(order_document.get('order_no', '')).strip(),
        'package_id': str(order_document.get('package_id', '')).strip(),
        'package_name': str(order_document.get('package_name', '')).strip(),
        'quota_bytes': int(order_document.get('quota_bytes', 0) or 0),
        'amount_fen': int(order_document.get('amount_fen', 0) or 0),
        'pay_channel': str(pay_plan.get('pay_channel', '')).strip(),
        'pay_action': str(pay_plan.get('pay_action', '')).strip(),
    }
    response_data.update(payload)
    if pay_plan.get('contact_message') and 'contact_message' not in response_data:
        response_data['contact_message'] = str(pay_plan.get('contact_message', '')).strip()
    return response_data


def load_wechat_pay_private_key_text() -> str:
    if WX_PAY_PRIVATE_KEY:
        return WX_PAY_PRIVATE_KEY
    if not WX_PAY_PRIVATE_KEY_PATH:
        return ''
    private_key_path = Path(WX_PAY_PRIVATE_KEY_PATH)
    if not private_key_path.is_absolute():
        private_key_path = APP_ROOT / WX_PAY_PRIVATE_KEY_PATH
    if not private_key_path.exists():
        return ''
    try:
        return private_key_path.read_text(encoding='utf-8').strip()
    except Exception:
        logger.exception('读取微信支付私钥失败')
        return ''


def load_wechat_pay_platform_cert_text() -> str:
    if not WX_PAY_PLATFORM_CERT_PATH:
        return ''
    platform_cert_path = Path(WX_PAY_PLATFORM_CERT_PATH)
    if not platform_cert_path.is_absolute():
        platform_cert_path = APP_ROOT / WX_PAY_PLATFORM_CERT_PATH
    if not platform_cert_path.exists():
        return ''
    try:
        return platform_cert_path.read_text(encoding='utf-8').strip()
    except Exception:
        logger.exception('读取微信支付平台证书失败')
        return ''


def load_wechat_pay_public_key_text() -> str:
    if not WX_PAY_PUBLIC_KEY_PATH:
        return ''
    public_key_path = Path(WX_PAY_PUBLIC_KEY_PATH)
    if not public_key_path.is_absolute():
        public_key_path = APP_ROOT / WX_PAY_PUBLIC_KEY_PATH
    if not public_key_path.exists():
        return ''
    try:
        return public_key_path.read_text(encoding='utf-8').strip()
    except Exception:
        logger.exception('读取微信支付公钥失败')
        return ''


def validate_wechat_pay_runtime_config() -> Dict[str, Any]:
    if not WX_STORAGE_PAY_ENABLED:
        return {'success': False, 'message': '微信支付功能未启用'}
    if not WX_APPID:
        return {'success': False, 'message': '缺少 WX_APPID 配置'}
    if not WX_PAY_MCHID:
        return {'success': False, 'message': '缺少 WX_PAY_MCHID 配置'}
    if not WX_PAY_CERT_SERIAL_NO:
        return {'success': False, 'message': '缺少 WX_PAY_CERT_SERIAL_NO 配置'}
    if not WX_PAY_API_V3_KEY or len(WX_PAY_API_V3_KEY) != 32:
        return {'success': False, 'message': '缺少有效的 WX_PAY_API_V3_KEY 配置'}
    if not WX_PAY_NOTIFY_URL:
        return {'success': False, 'message': '缺少 WX_PAY_NOTIFY_URL 配置'}
    private_key_text = load_wechat_pay_private_key_text()
    if not private_key_text:
        return {'success': False, 'message': '缺少微信支付商户私钥配置'}
    if serialization is None or hashes is None or padding is None or AESGCM is None or x509 is None:
        return {'success': False, 'message': '缺少微信支付所需 cryptography 依赖'}
    if not load_wechat_pay_public_key_text() and not load_wechat_pay_platform_cert_text():
        return {'success': False, 'message': '缺少微信支付公钥或平台证书配置'}
    return {'success': True, 'message': '微信支付运行配置有效', 'data': {'private_key_text': private_key_text}}


def sign_wechat_pay_message(message_text: str, private_key_text: str) -> str:
    private_key = serialization.load_pem_private_key(private_key_text.encode('utf-8'), password=None)
    signature = private_key.sign(message_text.encode('utf-8'), padding.PKCS1v15(), hashes.SHA256())
    return base64.b64encode(signature).decode('utf-8')


def build_wechat_pay_authorization(method: str, request_path: str, body_text: str, private_key_text: str) -> Dict[str, str]:
    timestamp = str(now_ts())
    nonce_str = secrets.token_hex(16)
    message_text = '\n'.join([
        str(method or 'POST').upper(),
        request_path,
        timestamp,
        nonce_str,
        body_text,
        ''
    ])
    signature = sign_wechat_pay_message(message_text, private_key_text)
    authorization = f'WECHATPAY2-SHA256-RSA2048 mchid="{WX_PAY_MCHID}",nonce_str="{nonce_str}",signature="{signature}",timestamp="{timestamp}",serial_no="{WX_PAY_CERT_SERIAL_NO}"'
    return {
        'Authorization': authorization,
        'Wechatpay-Serial': WX_PAY_CERT_SERIAL_NO,
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    }


def extract_prepay_id(package_value: str) -> str:
    safe_package_value = str(package_value or '').strip()
    if safe_package_value.startswith('prepay_id='):
        return safe_package_value.split('=', 1)[1].strip()
    return safe_package_value


def build_wechat_pay_client_params(prepay_id: str, private_key_text: str) -> Dict[str, Any]:
    time_stamp = str(now_ts())
    nonce_str = secrets.token_hex(16)
    package_value = f'prepay_id={prepay_id}'
    sign_type = 'RSA'
    message_text = '\n'.join([WX_APPID, time_stamp, nonce_str, package_value, ''])
    pay_sign = sign_wechat_pay_message(message_text, private_key_text)
    return {
        'timeStamp': time_stamp,
        'nonceStr': nonce_str,
        'package': package_value,
        'signType': sign_type,
        'paySign': pay_sign
    }


def decrypt_wechat_pay_resource(associated_data: str, nonce: str, ciphertext: str) -> Dict[str, Any]:
    aesgcm = AESGCM(WX_PAY_API_V3_KEY.encode('utf-8'))
    plain_text = aesgcm.decrypt(str(nonce or '').encode('utf-8'), base64.b64decode(str(ciphertext or '').encode('utf-8')), str(associated_data or '').encode('utf-8'))
    return json.loads(plain_text.decode('utf-8')) if plain_text else {}


def verify_wechat_pay_callback_signature(timestamp: str, nonce: str, body_text: str, signature: str) -> bool:
    public_key_text = load_wechat_pay_public_key_text()
    if public_key_text:
        public_key = serialization.load_pem_public_key(public_key_text.encode('utf-8'))
        message_text = '\n'.join([str(timestamp or ''), str(nonce or ''), str(body_text or ''), ''])
        try:
            public_key.verify(base64.b64decode(str(signature or '').encode('utf-8')), message_text.encode('utf-8'), padding.PKCS1v15(), hashes.SHA256())
            return True
        except Exception:
            logger.exception('微信支付回调公钥签名校验失败')
            return False
    platform_cert_text = load_wechat_pay_platform_cert_text()
    if not platform_cert_text:
        logger.warning('未配置微信支付公钥或平台证书，无法校验回调签名')
        return False
    certificate = x509.load_pem_x509_certificate(platform_cert_text.encode('utf-8'))
    public_key = certificate.public_key()
    message_text = '\n'.join([str(timestamp or ''), str(nonce or ''), str(body_text or ''), ''])
    try:
        public_key.verify(base64.b64decode(str(signature or '').encode('utf-8')), message_text.encode('utf-8'), padding.PKCS1v15(), hashes.SHA256())
        return True
    except Exception:
        logger.exception('微信支付回调签名校验失败')
        return False


def create_wechat_storage_quota_jsapi_order(order_document: Dict[str, Any], pay_plan: Dict[str, Any]) -> Dict[str, Any]:
    runtime_result = validate_wechat_pay_runtime_config()
    if not runtime_result.get('success'):
        return runtime_result
    private_key_text = runtime_result['data']['private_key_text']
    payer_id = str(pay_plan.get('payer_id', '')).strip()
    if not payer_id:
        return {'success': False, 'message': '当前账号缺少微信支付身份标识'}
    request_path = '/v3/pay/transactions/jsapi'
    body_data = {
        'appid': WX_APPID,
        'mchid': WX_PAY_MCHID,
        'description': f"家史小程序-{str(order_document.get('package_name', '')).strip() or '存储配额'}",
        'out_trade_no': str(order_document.get('order_no', '')).strip(),
        'notify_url': WX_PAY_NOTIFY_URL,
        'amount': {
            'total': int(order_document.get('amount_fen', 0) or 0),
            'currency': 'CNY'
        },
        'payer': {
            'openid': payer_id
        }
    }
    body_text = json.dumps(body_data, ensure_ascii=False, separators=(',', ':'))
    headers = build_wechat_pay_authorization('POST', request_path, body_text, private_key_text)
    try:
        response = requests.post(f'https://api.mch.weixin.qq.com{request_path}', data=body_text.encode('utf-8'), headers=headers, timeout=10)
        response_data = response.json() if response.content else {}
    except Exception:
        logger.exception('微信支付下单请求失败')
        return {'success': False, 'message': '微信支付下单请求失败'}
    if response.status_code not in (200, 201):
        logger.error('微信支付下单失败', extra={'response_data': response_data})
        return {'success': False, 'message': str(response_data.get('message') or response_data.get('code') or '微信支付下单失败')}
    prepay_id = str(response_data.get('prepay_id', '')).strip()
    if not prepay_id:
        return {'success': False, 'message': '微信支付未返回 prepay_id'}
    client_params = build_wechat_pay_client_params(prepay_id, private_key_text)
    update_result = db_operator.update_one('storage_quota_pay_orders', {'order_no': str(order_document.get('order_no', '')).strip()}, {
        'wx_prepay_id': prepay_id,
        'updated_at': format_time_text(),
        'pay_error_message': ''
    }, upsert=False, use_set=True)
    if not update_result['success']:
        return {'success': False, 'message': '更新预支付订单失败'}
    db_operator.insert_one('storage_quota_pay_logs', build_storage_quota_order_log_document(order_document['order_no'], 'create_wechat_jsapi', {
        'prepay_id': prepay_id,
        'pay_channel': 'wx_jsapi'
    }, 'system'))
    return {'success': True, 'message': '微信支付下单成功', 'data': client_params}


def query_wechat_storage_quota_order(order_document: Dict[str, Any]) -> Dict[str, Any]:
    runtime_result = validate_wechat_pay_runtime_config()
    if not runtime_result.get('success'):
        return runtime_result
    private_key_text = runtime_result['data']['private_key_text']
    order_no = str(order_document.get('order_no', '')).strip()
    if not order_no:
        return {'success': False, 'message': '缺少订单号'}
    request_path = f'/v3/pay/transactions/out-trade-no/{order_no}?mchid={WX_PAY_MCHID}'
    headers = build_wechat_pay_authorization('GET', request_path, '', private_key_text)
    try:
        response = requests.get(f'https://api.mch.weixin.qq.com{request_path}', headers=headers, timeout=10)
        response_data = response.json() if response.content else {}
    except Exception:
        logger.exception('微信支付查单请求失败')
        return {'success': False, 'message': '微信支付查单请求失败'}
    if response.status_code != 200:
        logger.error('微信支付查单失败', extra={'order_no': order_no, 'response_data': response_data})
        return {'success': False, 'message': str(response_data.get('message') or response_data.get('code') or '微信支付查单失败')}
    return {'success': True, 'message': '微信支付查单成功', 'data': response_data}


def sync_storage_quota_order_terminal_status(order_document: Dict[str, Any], wechat_data: Dict[str, Any]) -> None:
    safe_order_document = order_document if isinstance(order_document, dict) else {}
    safe_wechat_data = wechat_data if isinstance(wechat_data, dict) else {}
    order_no = str(safe_order_document.get('order_no', '')).strip()
    if not order_no:
        return
    trade_state = str(safe_wechat_data.get('trade_state', '')).strip().upper()
    trade_desc = str(safe_wechat_data.get('trade_state_desc', '')).strip()
    if trade_state in {'NOTPAY', 'USERPAYING', ''}:
        next_status = 'pending'
    elif trade_state in {'CLOSED', 'REVOKED', 'PAYERROR'}:
        next_status = 'failed'
    else:
        return
    db_operator.update_one('storage_quota_pay_orders', {'order_no': order_no}, {
        'status': next_status,
        'pay_error_message': trade_desc or trade_state,
        'manual_refresh_raw': safe_wechat_data,
        'updated_at': format_time_text()
    }, upsert=False, use_set=True)


def repair_user_storage_quota_paid_orders(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    query = {
        'uid': safe_uid,
        'pay_channel': 'wx_jsapi',
        '$or': [
            {'status': 'pending'},
            {'status': 'paid', 'quota_granted': {'$ne': True}}
        ]
    }
    order_result = db_operator.find_many('storage_quota_pay_orders', query=query, sort=[('created_at', -1)], limit=10)
    if not order_result['success']:
        return {'success': False, 'message': '查询待修复订单失败'}
    repaired_order_list = []
    for order_document in order_result.get('data') or []:
        if not isinstance(order_document, dict) or not order_document:
            continue
        if str(order_document.get('status', '')).strip() == 'paid' and bool(order_document.get('quota_granted')):
            continue
        wechat_result = query_wechat_storage_quota_order(order_document)
        if not wechat_result.get('success'):
            continue
        wechat_data = wechat_result.get('data') or {}
        trade_state = str(wechat_data.get('trade_state', '')).strip().upper()
        if trade_state != 'SUCCESS':
            logger.info('轮询查单发现未支付/已关闭 | order_no=%s | trade_state=%s', str(order_document.get('order_no', '')).strip(), trade_state or 'PENDING')
            sync_storage_quota_order_terminal_status(order_document, wechat_data)
            continue
        total_amount = int(((wechat_data.get('amount') or {}).get('total', 0)) or 0)
        expected_amount = int(order_document.get('amount_fen', 0) or 0)
        if total_amount != expected_amount:
            logger.error('轮询查单金额不匹配 | order_no=%s | expected_amount=%s | actual_amount=%s', str(order_document.get('order_no', '')).strip(), expected_amount, total_amount)
            continue
        pay_result = mark_storage_quota_order_paid(order_document, str(wechat_data.get('transaction_id', '')).strip(), format_time_text())
        if not pay_result.get('success'):
            continue
        db_operator.update_one('storage_quota_pay_orders', {'order_no': str(order_document.get('order_no', '')).strip()}, {
            'manual_refresh_raw': wechat_data,
            'updated_at': format_time_text()
        }, upsert=False, use_set=True)
        logger.info('轮询查单补发成功 | order_no=%s | uid=%s', str(order_document.get('order_no', '')).strip(), str(order_document.get('uid', '')).strip())
        repaired_order_list.append(str(order_document.get('order_no', '')).strip())
    quota_document = get_storage_quota(safe_uid)
    return {
        'success': True,
        'message': '检查待发放配额订单成功',
        'data': {
            'repaired_count': len(repaired_order_list),
            'repaired_order_list': repaired_order_list,
            'quota_info': build_storage_quota_quota_response(quota_document, safe_uid) if quota_document else {}
        }
    }


def refresh_storage_quota_order_status(order_document: Dict[str, Any]) -> Dict[str, Any]:
    safe_order_document = order_document if isinstance(order_document, dict) else {}
    if not safe_order_document:
        return {'success': False, 'message': '订单不存在', 'data': {}}
    if str(safe_order_document.get('status', '')).strip() == 'paid' and bool(safe_order_document.get('quota_granted')):
        return {'success': True, 'message': '订单已处理', 'data': {'order_document': safe_order_document}}
    if str(safe_order_document.get('pay_channel', '')).strip() != 'wx_jsapi':
        return {'success': True, 'message': '当前订单无需微信查单', 'data': {'order_document': safe_order_document}}
    wechat_result = query_wechat_storage_quota_order(safe_order_document)
    if not wechat_result.get('success'):
        return {'success': False, 'message': wechat_result.get('message', '微信支付查单失败'), 'data': {'order_document': safe_order_document}}
    wechat_data = wechat_result.get('data') or {}
    trade_state = str(wechat_data.get('trade_state', '')).strip().upper()
    if trade_state != 'SUCCESS':
        logger.info('轮询查单发现未支付/已关闭 | order_no=%s | trade_state=%s', str(safe_order_document.get('order_no', '')).strip(), trade_state or 'PENDING')
        sync_storage_quota_order_terminal_status(safe_order_document, wechat_data)
        return {'success': True, 'message': f'订单当前状态为 {trade_state or "PENDING"}', 'data': {'order_document': safe_order_document, 'wechat_data': wechat_data}}
    total_amount = int(((wechat_data.get('amount') or {}).get('total', 0)) or 0)
    expected_amount = int(safe_order_document.get('amount_fen', 0) or 0)
    if total_amount != expected_amount:
        logger.error('轮询查单金额不匹配 | order_no=%s | expected_amount=%s | actual_amount=%s', str(safe_order_document.get('order_no', '')).strip(), expected_amount, total_amount)
        return {'success': False, 'message': '订单金额不匹配', 'data': {'order_document': safe_order_document, 'wechat_data': wechat_data}}
    pay_result = mark_storage_quota_order_paid(safe_order_document, str(wechat_data.get('transaction_id', '')).strip(), format_time_text())
    if not pay_result.get('success'):
        return {'success': False, 'message': pay_result.get('message', '补发配额失败'), 'data': {'order_document': safe_order_document, 'wechat_data': wechat_data}}
    order_no = str(safe_order_document.get('order_no', '')).strip()
    if order_no:
        db_operator.update_one('storage_quota_pay_orders', {'order_no': order_no}, {
            'manual_refresh_raw': wechat_data,
            'updated_at': format_time_text()
        }, upsert=False, use_set=True)
    latest_order_result = db_operator.find_one('storage_quota_pay_orders', {'order_no': order_no}) if order_no else {'success': True, 'data': safe_order_document}
    latest_order_document = latest_order_result.get('data') or safe_order_document
    logger.info('轮询查单补发成功 | order_no=%s | uid=%s', order_no, str(safe_order_document.get('uid', '')).strip())
    return {'success': True, 'message': '订单支付成功并已补发配额', 'data': {'order_document': latest_order_document, 'wechat_data': wechat_data}}


def build_storage_quota_order_document(uid: str, package_document: Dict[str, Any], client_platform: str, pay_plan: Dict[str, Any]) -> Dict[str, Any]:
    now_text = format_time_text()
    return {
        'order_no': generate_storage_quota_pay_order_no(),
        'uid': str(uid or '').strip(),
        'package_id': str(package_document.get('package_id', '')).strip(),
        'package_name': str(package_document.get('package_name', '')).strip(),
        'quota_bytes': int(package_document.get('quota_bytes', 0) or 0),
        'amount_fen': int(package_document.get('price_fen', 0) or 0),
        'currency': 'CNY',
        'client_platform': normalize_client_platform(client_platform),
        'pay_channel': str(pay_plan.get('pay_channel', '')).strip(),
        'pay_action': str(pay_plan.get('pay_action', '')).strip(),
        'payer_platform': str(pay_plan.get('payer_platform', '')).strip(),
        'payer_id': str(pay_plan.get('payer_id', '')).strip(),
        'status': 'pending',
        'pay_error_message': '',
        'third_party_trade_no': '',
        'wx_prepay_id': '',
        'quota_granted': False,
        'quota_granted_at': '',
        'pay_success_at': '',
        'closed_at': '',
        'created_at': now_text,
        'updated_at': now_text
    }


def build_storage_quota_quota_response(quota_document: Dict[str, Any], uid: str) -> Dict[str, Any]:
    storage_limit_bytes = max(int(quota_document.get('storage_limit_bytes', 0) or 0), 0)
    total_gift_quota_bytes = max(int(quota_document.get('total_gift_quota_bytes', 0) or 0), 0)
    total_paid_quota_bytes = max(int(quota_document.get('total_paid_quota_bytes', 0) or 0), 0)
    total_invited_quota_bytes = max(int(quota_document.get('total_invited_quota_bytes', 0) or 0), 0)
    used_bytes = max(int(quota_document.get('used_bytes', 0) or 0), 0)
    reserved_bytes = max(int(quota_document.get('reserved_bytes', 0) or 0), 0)
    remaining_bytes = max(storage_limit_bytes - used_bytes, 0)
    usage_percent = min(round((used_bytes / storage_limit_bytes) * 100, 2), 100) if storage_limit_bytes > 0 else 0
    remaining_percent = max(round((remaining_bytes / storage_limit_bytes) * 100, 2), 0) if storage_limit_bytes > 0 else 0
    return {
        'uid': str(uid or '').strip(),
        'storage_limit_bytes': storage_limit_bytes,
        'total_gift_quota_bytes': total_gift_quota_bytes,
        'total_paid_quota_bytes': total_paid_quota_bytes,
        'total_invited_quota_bytes': total_invited_quota_bytes,
        'used_bytes': used_bytes,
        'reserved_bytes': reserved_bytes,
        'remaining_bytes': remaining_bytes,
        'usage_percent': usage_percent,
        'remaining_percent': remaining_percent
    }


def get_or_create_user_invite_code(uid: str) -> Dict[str, Any]:
    """获取或为用户生成邀请码（数据已合并入 user_storage_quota）。"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'data': {}, 'message': '缺少用户标识'}

    quota_doc = get_storage_quota(safe_uid)
    if quota_doc:
        invite_code = str(quota_doc.get('invite_code', '') or '').strip()
        if invite_code:
            return {
                'success': True,
                'data': {
                    'uid': safe_uid,
                    'invite_code': invite_code,
                    'invite_count': int(quota_doc.get('invite_count', 0) or 0),
                    'total_quota_granted': int(quota_doc.get('total_invited_quota_bytes', 0) or 0),
                    'created_at': str(quota_doc.get('invite_code_created_at', '') or ''),
                },
                'message': '获取邀请码成功',
            }

    max_attempts = 10
    code = ''
    for _ in range(max_attempts):
        candidate = generate_invite_code()
        check = db_operator.find_one('user_storage_quota', {'invite_code': candidate})
        if not check['success'] or not check['data']:
            code = candidate
            break
    if not code:
        return {'success': False, 'data': {}, 'message': '生成邀请码失败，请重试'}

    now_text = format_time_text()
    update_data = {
        'invite_code': code,
        'invite_count': 0,
        'invite_records': [],
        'invite_code_created_at': now_text,
    }
    result = db_operator.update_one(
        'user_storage_quota',
        {'uid': safe_uid},
        update_data,
        upsert=True,
        use_set=True,
    )
    if not result['success']:
        return {'success': False, 'data': {}, 'message': '创建邀请码失败'}
    return {
        'success': True,
        'data': {
            'uid': safe_uid,
            'invite_code': code,
            'invite_count': 0,
            'total_quota_granted': 0,
            'created_at': now_text,
        },
        'message': '邀请码生成成功',
    }


def generate_invite_qrcode_data(invite_code: str) -> Dict[str, Any]:
    from shared.wechat_openapi import generate_wechat_unlimited_qrcode

    safe_code = str(invite_code or '').strip()
    if not safe_code:
        return {'success': False, 'data': {}, 'message': '邀请码不能为空'}

    scene = f'invite_{safe_code}'
    result = generate_wechat_unlimited_qrcode(
        scene=scene,
        page='pages/profile/login/login',
        width=500,
        is_hyaline=True,
        check_path=True,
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
        },
        'message': '邀请二维码生成成功',
    }


def grant_invite_quota(invite_code: str, new_uid: str) -> Dict[str, Any]:
    """根据邀请码为邀请人发放配额（数据已合并入 user_storage_quota）。"""
    safe_code = str(invite_code or '').strip().upper()
    safe_new_uid = str(new_uid or '').strip()
    if not safe_code or not safe_new_uid:
        return {'success': False, 'message': '参数不完整'}

    invite_doc = db_operator.find_one('user_storage_quota', {'invite_code': safe_code})
    if not invite_doc['success'] or not invite_doc['data']:
        return {'success': False, 'message': '邀请码无效'}
    inviter_uid = str(invite_doc['data'].get('uid', '')).strip()

    if inviter_uid == safe_new_uid:
        return {'success': False, 'message': '不能使用自己的邀请码'}

    # 通过新用户自身配额文档的 invited_by_uid 字段防止重复邀请
    new_user_quota = get_storage_quota(safe_new_uid)
    if new_user_quota and str(new_user_quota.get('invited_by_uid', '') or '').strip():
        return {'success': False, 'message': '该用户已被邀请过'}

    from config import INVITE_QUOTA_REWARD_BYTES
    reward_bytes = INVITE_QUOTA_REWARD_BYTES

    now_text = format_time_text()
    invite_record = {
        'new_uid': safe_new_uid,
        'invite_code': safe_code,
        'quota_reward_bytes': reward_bytes,
        'created_at': now_text,
    }

    session = db_operator.get_client().start_session()
    try:
        with session.start_transaction():
            collection = db_operator.get_collection('user_storage_quota')
            # 1. 邀请人：增加配额、邀请计数，并追加邀请记录
            collection.update_one(
                {'uid': inviter_uid},
                {
                    '$inc': {
                        'storage_limit_bytes': reward_bytes,
                        'total_invited_quota_bytes': reward_bytes,
                        'invite_count': 1,
                    },
                    '$push': {'invite_records': invite_record},
                },
                session=session,
            )
            # 2. 新用户：标记邀请来源（防止重复发放）
            collection.update_one(
                {'uid': safe_new_uid},
                {
                    '$set': {
                        'invited_by_uid': inviter_uid,
                        'invited_by_code': safe_code,
                        'invited_at': now_text,
                    }
                },
                upsert=True,
                session=session,
            )

            session.commit_transaction()

            try:
                from shared.uid_utils import generate_message_id
                message_document = {
                    'message_id': generate_message_id(),
                    'sender_uid': 'system',
                    'carete_at': now_text,
                    'recv_uids': [inviter_uid],
                    'read_uids': [],
                    'approval_groups': [],
                    'biz_key': f'system_invite_quota_reward:{safe_new_uid}',
                    'message_type': 'system_invite_quota_reward',
                    'message_status': 'done',
                    'executed_status': True,
                    'executed_at': now_text,
                    'payload': {
                        'title': '邀请配额到账',
                        'content': f'恭喜！有新用户通过你的邀请码注册，你获得了 {reward_bytes // (1024 * 1024)}MB 存储空间。',
                        'invite_code': safe_code,
                        'new_uid': safe_new_uid,
                        'quota_bytes': reward_bytes,
                        'quota_display': format_storage_quota_size(reward_bytes),
                    }
                }
                db_operator.insert_one('messages', message_document)
            except Exception:
                logger.exception('邀请配额系统消息发送失败 | inviter=%s', inviter_uid)

            logger.info('邀请配额发放成功 | inviter=%s | new_uid=%s | reward=%d bytes', inviter_uid, safe_new_uid, reward_bytes)
            return {'success': True, 'message': '邀请配额发放成功'}
    except Exception as exc:
        logger.exception('邀请配额发放失败: %s', exc)
        try:
            session.abort_transaction()
        except Exception:
            pass
        return {'success': False, 'message': f'邀请配额发放失败: {exc}'}
    finally:
        try:
            session.end_session()
        except Exception:
            pass


def get_my_invite_code_info(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return build_api_response(400, '缺少用户标识')

    result = get_or_create_user_invite_code(safe_uid)
    if not result['success']:
        return build_api_response(500, result['message'])

    invite_doc = result['data']
    invite_code = str(invite_doc.get('invite_code', '')).strip()
    invite_count = int(invite_doc.get('invite_count', 0) or 0)
    total_quota_granted = int(invite_doc.get('total_quota_granted', 0) or 0)

    qr_result = generate_invite_qrcode_data(invite_code)
    qr_code_base64 = ''
    h5_qrcode_base64 = ''
    h5_share_url = ''
    if qr_result['success']:
        qr_code_base64 = str(qr_result['data'].get('qr_code_base64', '') or '').strip()
        h5_qrcode_base64 = str(qr_result['data'].get('h5_qrcode_base64', '') or '').strip()
        h5_share_url = str(qr_result['data'].get('h5_share_url', '') or '').strip()

    return build_api_response(200, '获取邀请码成功', {
        'invite_code': invite_code,
        'invite_count': invite_count,
        'total_quota_granted': total_quota_granted,
        'qr_code_base64': qr_code_base64,
        'h5_qrcode_base64': h5_qrcode_base64,
        'h5_share_url': h5_share_url,
    })


def redeem_storage_quota_code(uid: str, redeem_code: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_code = normalize_storage_quota_redeem_code(redeem_code)
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识', 'data': {}}
    if not safe_code:
        return {'success': False, 'message': '兑换码不能为空', 'data': {}}
    get_or_init_user_storage_quota(safe_uid)
    redeem_collection = db_operator.get_collection('storage_quota_redeem_codes')
    quota_collection = db_operator.get_collection('user_storage_quota')
    logs_collection = db_operator.get_collection('storage_quota_pay_logs')
    if redeem_collection is None or quota_collection is None or logs_collection is None or db_operator.client is None:
        return {'success': False, 'message': '数据库连接不可用', 'data': {}}
    now_text = format_time_text()
    now_datetime = datetime.datetime.utcnow()
    redeemed_stop_time = build_redeemed_storage_quota_stop_time()
    try:
        with db_operator.client.start_session() as session:
            with session.start_transaction():
                redeemed_document = redeem_collection.find_one_and_update(
                    {
                        'code': safe_code,
                        'status': 'active',
                        'redeemed_uid': '',
                        'stop_redeem_at': {'$gt': now_datetime}
                    },
                    {
                        '$set': {
                            'status': 'redeemed',
                            'redeemed_uid': safe_uid,
                            'redeemed_at': now_text,
                            'stop_redeem_at': redeemed_stop_time,
                            'stop_redeem_at_text': redeemed_stop_time.strftime('%Y-%m-%d %H:%M:%S'),
                            'updated_at': now_text
                        }
                    },
                    return_document=ReturnDocument.AFTER,
                    session=session
                )
                if not redeemed_document:
                    existing_document = redeem_collection.find_one({'code': safe_code}, session=session) or {}
                    if not existing_document:
                        return {'success': False, 'message': '兑换码不存在或已过期', 'data': {}}
                    existing_status = str(existing_document.get('status', '')).strip().lower()
                    if existing_status == 'redeemed':
                        if str(existing_document.get('redeemed_uid', '')).strip() == safe_uid:
                            return {'success': False, 'message': '该兑换码已被你使用', 'data': {}}
                        return {'success': False, 'message': '该兑换码已被使用', 'data': {}}
                    stop_redeem_at_value = existing_document.get('stop_redeem_at')
                    if isinstance(stop_redeem_at_value, datetime.datetime) and stop_redeem_at_value <= now_datetime:
                        redeem_collection.update_one({'code': safe_code}, {'$set': {'status': 'expired', 'updated_at': now_text}}, session=session)
                        return {'success': False, 'message': '兑换码已过期', 'data': {}}
                    return {'success': False, 'message': '兑换码当前不可用', 'data': {}}
                quota_bytes = max(int(redeemed_document.get('quota_bytes', 0) or 0), 0)
                if quota_bytes <= 0:
                    raise ValueError('兑换码额度无效')
                quota_collection.update_one(
                    {'uid': safe_uid},
                    {
                        '$inc': {
                            'storage_limit_bytes': quota_bytes,
                            'total_gift_quota_bytes': quota_bytes
                        }
                    },
                    upsert=False,
                    session=session
                )
                logs_collection.insert_one(build_storage_quota_order_log_document(
                    str(redeemed_document.get('redeem_code_id', '') or safe_code),
                    'redeem_code',
                    {
                        'redeem_code': safe_code,
                        'quota_bytes': quota_bytes,
                        'uid': safe_uid,
                        'redeemed_at': now_text
                    },
                    'system'
                ), session=session)
        quota_document = get_storage_quota(safe_uid)
        reward_prompt = str((redeemed_document or {}).get('reward_prompt', '') or '').strip()
        return {
            'success': True,
            'message': reward_prompt or '兑换成功，赠送配额已到账',
            'data': {
                'quota_info': build_storage_quota_quota_response(quota_document, safe_uid) if quota_document else {},
                'redeem_code': safe_code,
                'quota_bytes': max(int((redeemed_document or {}).get('quota_bytes', 0) or 0), 0),
                'reward_prompt': reward_prompt,
            }
        }
    except Exception as error:
        logger.exception('兑换存储配额码失败 | uid=%s | code=%s', safe_uid, safe_code)
        return {'success': False, 'message': f'兑换失败: {error}', 'data': {}}


def mark_storage_quota_order_paid(order_document: Dict[str, Any], third_party_trade_no: str = '', paid_at: str = '') -> Dict[str, Any]:
    if not isinstance(order_document, dict) or not order_document:
        return {'success': False, 'message': '订单不存在'}
    order_no = str(order_document.get('order_no', '')).strip()
    uid = str(order_document.get('uid', '')).strip()
    if not order_no or not uid:
        return {'success': False, 'message': '订单数据无效'}
    if str(order_document.get('status', '')).strip() == 'paid' and bool(order_document.get('quota_granted')):
        return {'success': True, 'message': '订单已处理'}
    quota_bytes = max(int(order_document.get('quota_bytes', 0) or 0), 0)
    if quota_bytes <= 0:
        return {'success': False, 'message': '订单配额无效'}
    paid_time_text = str(paid_at or '').strip() or format_time_text()
    get_storage_quota(uid)
    orders_collection = db_operator.get_collection('storage_quota_pay_orders')
    quota_collection = db_operator.get_collection('user_storage_quota')
    logs_collection = db_operator.get_collection('storage_quota_pay_logs')
    messages_collection = db_operator.get_collection('messages')
    if orders_collection is None or quota_collection is None or logs_collection is None or db_operator.client is None:
        return {'success': False, 'message': '数据库连接不可用'}
    message_document = build_storage_quota_recharge_success_message(order_document, paid_time_text)
    try:
        with db_operator.client.start_session() as session:
            with session.start_transaction():
                updated_order = orders_collection.find_one_and_update(
                    {'order_no': order_no, 'quota_granted': {'$ne': True}},
                    {
                        '$set': {
                            'status': 'paid',
                            'pay_success_at': paid_time_text,
                            'third_party_trade_no': str(third_party_trade_no or '').strip(),
                            'updated_at': paid_time_text,
                            'pay_error_message': '',
                            'quota_granted': True,
                            'quota_granted_at': paid_time_text
                        }
                    },
                    return_document=ReturnDocument.AFTER,
                    session=session
                )
                if not updated_order:
                    existing_order = orders_collection.find_one({'order_no': order_no}, session=session) or {}
                    if existing_order and bool(existing_order.get('quota_granted')):
                        return {'success': True, 'message': '订单已处理'}
                    return {'success': False, 'message': '订单更新失败'}
                quota_collection.update_one(
                    {'uid': uid},
                    {
                        '$inc': {
                            'storage_limit_bytes': quota_bytes,
                            'total_paid_quota_bytes': quota_bytes
                        },
                        '$set': {
                            'last_pay_order_no': order_no
                        }
                    },
                    upsert=False,
                    session=session
                )
                logs_collection.insert_one(build_storage_quota_order_log_document(order_no, 'pay_success', {
                    'quota_bytes': quota_bytes,
                    'third_party_trade_no': str(third_party_trade_no or '').strip(),
                    'paid_at': paid_time_text
                }, 'system'), session=session)
    except Exception as error:
        return {'success': False, 'message': f'事务执行失败: {error}'}
    if messages_collection is not None:
        try:
            messages_collection.insert_one(message_document)
        except Exception:
            logger.exception('充值成功系统消息写入失败 | order_no=%s | uid=%s', order_no, uid)
    return {'success': True, 'message': '订单支付成功并已增加配额'}


def generate_random_nickname() -> str:
    """生成随机用户昵称，格式为「形容词 + 名词」"""
    adjectives = [
        '清风', '明月', '星河', '山川', '云海', '晨曦', '暮雪', '秋水',
        '春风', '夜雨', '朝露', '晚霞', '松风', '竹影', '梅香', '兰馨',
        '墨韵', '书声', '琴心', '剑胆', '茶香', '诗魂', '画意', '曲悠',
        '静谧', '温润', '淡雅', '清幽', '素心', '雅致', '从容', '安然',
    ]
    nouns = [
        '旅人', '过客', '行者', '归人', '观者', '听者', '读者', '学者',
        '匠人', '隐士', '墨客', '舟子', '樵夫', '渔者', '农夫', '牧人',
        '记录者', '收藏家', '守望者', '讲述者', '传承人', '执笔人',
        '寻光者', '拾忆人', '筑梦者', '刻字人', '留言人', '时光客',
        '漫步者', '追风人', '望星人', '听雨人',
    ]
    return f'{random.choice(adjectives)}{random.choice(nouns)}'


def init_career_timeline(uid: str) -> Dict[str, Any]:
    """初始化生涯时间线（原 career 模块逻辑内联）。"""
    safe_uid = ensure_existing_user_uid(uid)
    if not safe_uid:
        return {'success': False, 'message': 'uid 不存在或格式无效', 'data': {}}
    return db_operator.update_one('career_timeline', {'uid': safe_uid}, {'uid': safe_uid, 'event_list': []}, upsert=True, use_set=True)


def validate_user_career_timeline_date_range(uid: str, userinfo: Dict[str, Any]) -> Dict[str, Any]:
    """校验生日/逝世日期是否与生涯事件冲突（原 career 模块逻辑内联，仅处理用户场景）。"""
    safe_uid = ensure_existing_user_uid(uid)
    if not safe_uid:
        return {'success': False, 'message': '缺少 uid', 'data': {}, 'invalid_events': []}
    if not isinstance(userinfo, dict) or not userinfo:
        return {'success': False, 'message': '用户信息不存在', 'data': {}, 'invalid_events': []}
    birthday = parse_flexible_date_tuple(str(userinfo.get('birthday', '')).strip(), use_period_end=False)
    if not birthday:
        return {'success': False, 'message': '生日不能为空', 'data': {}, 'invalid_events': []}
    now_date = parse_flexible_date_tuple(format_time_text()[:10], use_period_end=True)
    deathday = parse_flexible_date_tuple(str(userinfo.get('deathday', '')).strip(), use_period_end=True) or now_date
    if deathday and birthday > deathday:
        return {'success': False, 'message': '生日不能晚于死亡时间', 'data': {}, 'invalid_events': []}
    timeline_result = db_operator.find_one('career_timeline', {'uid': safe_uid})
    timeline_document = timeline_result['data'] if timeline_result['success'] and timeline_result['data'] else {}
    if not timeline_document:
        timeline_document = {'uid': safe_uid, 'event_list': []}
        db_operator.update_one('career_timeline', {'uid': safe_uid}, timeline_document, upsert=True, use_set=True)
    event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
    event_id_list = [str(item.get('event_id', '')).strip() for item in event_list if isinstance(item, dict) and str(item.get('event_id', '')).strip()]
    if not event_id_list:
        return {'success': True, 'message': '校验通过', 'invalid_events': []}
    event_result = db_operator.find_many('career_events', {'event_id': {'$in': event_id_list}}, limit=max(len(event_id_list), 1))
    if not event_result['success']:
        return {'success': False, 'message': '查询生涯事件失败', 'data': {}, 'invalid_events': []}
    event_map = {str(item.get('event_id', '')).strip(): item for item in (event_result.get('data') or []) if isinstance(item, dict) and str(item.get('event_id', '')).strip()}
    invalid_events = []
    for event_id in event_id_list:
        event_document = event_map.get(event_id)
        if not event_document:
            continue
        event_start = parse_flexible_date_tuple(str(event_document.get('start_date', '')).strip(), use_period_end=False)
        event_end = parse_flexible_date_tuple(str(event_document.get('end_date', '')).strip(), use_period_end=True) or event_start
        if not event_start:
            continue
        if event_start < birthday or (deathday and event_start > deathday) or (event_end and deathday and event_end > deathday):
            invalid_events.append({
                'event_id': event_id,
                'title': str(event_document.get('title', '')).strip() or '未命名事件',
                'start_date': str(event_document.get('start_date', '')).strip(),
                'end_date': str(event_document.get('end_date', '')).strip()
            })
    if invalid_events:
        invalid_titles = '、'.join([item['title'] for item in invalid_events if item.get('title')])
        return {'success': False, 'message': f'修改后会导致时间轴事件超出人物存在时间：{invalid_titles}', 'data': {}, 'invalid_events': invalid_events}
    return {'success': True, 'message': '校验通过', 'invalid_events': []}


def init_family_uid_collation_layer(uid: str, parent_layer_ids: List[str] = None, child_layer_ids: List[str] = None) -> Dict[str, Any]:
    """初始化用户-家庭对照表（原 family 模块逻辑内联）。

    可选传入 parent_layer_ids / child_layer_ids，注册时直接加入指定家庭。
    """
    safe_uid = ensure_existing_user_uid(uid)
    if not safe_uid:
        return {'success': False, 'message': 'uid 不存在或格式无效', 'data': {}}
    document = {
        'parent_layer_ids': parent_layer_ids or [],
        'child_layer_ids': child_layer_ids or [],
        'privacy_setting': {'show_career': True, 'visible_level': 99, 'share_id': '', 'share_title': '', 'default_career': True},
        'uid': safe_uid
    }
    return db_operator.update_one('family_uid_collation_layer', {'uid': document['uid']}, document, upsert=True, use_set=True)


def create_tmp_family_user(manager_uid: str, tmp_user_data: Dict[str, Any]) -> Dict[str, Any]:
    """创建临时用户（原 family 模块逻辑内联）。"""
    uid = generate_uid('2')
    now_text = format_time_text()
    document = {
        'uid': uid,
        'of_uid': str(manager_uid or '').strip(),
        'avatar': str(tmp_user_data.get('avatar', '') or tmp_user_data.get('avatar_url', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
        'nickname': str(tmp_user_data.get('nickname', '') or tmp_user_data.get('username', '') or f'临时成员{uid[-4:]}').strip(),
        'birthday': str(tmp_user_data.get('birthday', '')).strip(),
        'gender': int(tmp_user_data.get('gender', tmp_user_data.get('gender_index', 0)) or 0),
        'bio': '',
        'manage_uids': [str(manager_uid or '').strip()],
        'phone': '',
        'region': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    if not db_operator.insert_one('tmp_user_profile', document)['success']:
        return {'success': False, 'message': '创建临时成员失败', 'data': {}}
    init_family_uid_collation_layer(uid)
    return {'success': True, 'message': '创建临时成员成功', 'data': document}


def validate_family_layer_ids(layer_ids: List[str]) -> Dict[str, Any]:
    """校验 family_layer 是否存在（relationshipTree 模块迁移后由该模块提供）。

    目前仅检查集合中是否存在对应 layer_id 文档。
    """
    safe_ids = [str(item or '').strip() for item in (layer_ids or []) if str(item or '').strip()]
    if not safe_ids:
        return {'success': True, 'data': {'valid_ids': [], 'invalid_ids': []}}
    valid_ids = []
    invalid_ids = []
    for layer_id in safe_ids:
        result = db_operator.find_one('family_layer', {'layer_id': layer_id})
        if result.get('success') and result.get('data'):
            valid_ids.append(layer_id)
        else:
            invalid_ids.append(layer_id)
    return {'success': True, 'data': {'valid_ids': valid_ids, 'invalid_ids': invalid_ids}}


def registry_user(auth_type: str, openid: str, invite_code: str = '', parent_layer_ids: List[str] = None, child_layer_ids: List[str] = None, replace_uid: str = '', replace_secret: str = '') -> Dict[str, Any]:
    """统一注册入口。有 replace_uid 时走替换临时用户逻辑，否则走全新注册。"""
    safe_replace_uid = str(replace_uid or '').strip()
    safe_replace_secret = str(replace_secret or '').strip()
    if safe_replace_uid and safe_replace_secret:
        return _registry_replace_tmp_user(auth_type, openid, invite_code, safe_replace_uid, safe_replace_secret)
    return _registry_new_user(auth_type, openid, invite_code, parent_layer_ids, child_layer_ids)


def _registry_new_user(auth_type: str, openid: str, invite_code: str, parent_layer_ids: List[str] = None, child_layer_ids: List[str] = None) -> Dict[str, Any]:
    """全新用户注册。"""
    uid = generate_uid('1')
    now_text = format_time_text()
    default_nickname = generate_random_nickname()
    auth_document = {
        'created_at': now_text,
        'dy_openid': openid if auth_type == 'dy_mini' else '',
        'last_login_at': now_text,
        'phone': '',
        'password_hash': '',
        'register_source': auth_type,
        'uid': uid,
        'wx_openid': openid if auth_type == 'wx_mini' else ''
    }
    profile_document = {
        'avatar': DEFAULT_AVATAR,
        'birthday': '',
        'gender': 1,
        'label': [],
        'manage_uids': [uid],
        'nickname': default_nickname,
        'uid': uid
    }
    if not db_operator.insert_one('user_auth', auth_document)['success']:
        return {'success': False, 'data': {}, 'message': '认证信息自动注册失败'}
    if not db_operator.insert_one('user_profile', profile_document)['success']:
        return {'success': False, 'data': {}, 'message': '用户资料自动注册失败'}
    if not db_operator.update_one('user_storage_quota', {'uid': uid}, {'base_storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES, 'reserved_bytes': 0, 'storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES,
        'total_gift_quota_bytes': 0,
        'total_paid_quota_bytes': 0,
        'total_invited_quota_bytes': 0,
        'uid': uid, 'used_bytes': 0,
        'invite_code': '', 'invite_count': 0, 'invite_records': [], 'invite_code_created_at': '',
        'invited_by_uid': '', 'invited_by_code': '', 'invited_at': ''}, upsert=True, use_set=True)['success']:
        return {'success': False, 'data': {}, 'message': '用户配额自动初始化失败'}
    if not init_career_timeline(uid)['success']:
        return {'success': False, 'data': {}, 'message': '生涯数据自动初始化失败'}

    # 校验并加入家庭
    safe_parent_ids = [str(item or '').strip() for item in (parent_layer_ids or []) if str(item or '').strip()]
    safe_child_ids = [str(item or '').strip() for item in (child_layer_ids or []) if str(item or '').strip()]
    if safe_parent_ids or safe_child_ids:
        validation = validate_family_layer_ids(safe_parent_ids + safe_child_ids)
        if validation['data']['invalid_ids']:
            logger.warning('注册时部分家庭 layer_id 无效 | invalid=%s', validation['data']['invalid_ids'])
            safe_parent_ids = [lid for lid in safe_parent_ids if lid in validation['data']['valid_ids']]
            safe_child_ids = [lid for lid in safe_child_ids if lid in validation['data']['valid_ids']]
    if not init_family_uid_collation_layer(uid, safe_parent_ids, safe_child_ids)['success']:
        return {'success': False, 'data': {}, 'message': '族谱数据自动初始化失败'}

    safe_invite_code = str(invite_code or '').strip()
    if safe_invite_code:
        grant_result = grant_invite_quota(safe_invite_code, uid)
        if not grant_result['success']:
            logger.warning('邀请配额发放失败(不影响注册) | new_uid=%s | invite_code=%s | reason=%s', uid, safe_invite_code, grant_result.get('message', ''))

    return {'success': True, 'data': {'uid': uid, 'auth': auth_document, 'profile': profile_document}, 'message': '自动注册成功'}


def _registry_replace_tmp_user(auth_type: str, openid: str, invite_code: str, target_uid: str, invite_secret: str) -> Dict[str, Any]:
    """替换临时用户注册：继承临时用户资料、家庭关系、生涯事件。"""
    validate_result = validate_tmp_user_replace_invite(target_uid, invite_secret)
    if not validate_result.get('success'):
        return {'success': False, 'code': 400, 'data': {}, 'message': validate_result.get('message', '邀请信息无效')}

    tmp_userinfo = get_tmp_user_profile(target_uid)
    if not tmp_userinfo:
        return {'success': False, 'code': 404, 'data': {}, 'message': '临时用户不存在'}

    # 生成不冲突的新 uid
    new_uid = ''
    for _ in range(10):
        candidate_uid = generate_uid('1')
        if get_user_auth_by_uid(candidate_uid) or get_user_profile(candidate_uid):
            continue
        new_uid = candidate_uid
        break
    if not new_uid:
        return {'success': False, 'code': 500, 'data': {}, 'message': '生成正式用户 UID 失败'}

    profile_document = build_user_profile_from_tmp_user(tmp_userinfo, new_uid, target_uid)
    auth_document = build_invite_registered_auth_document(auth_type, openid, new_uid)
    quota_document = build_invite_registered_storage_quota(new_uid)

    # 查询旧的家庭对照表和生涯时间线
    old_family_uid_document = db_operator.find_one('family_uid_collation_layer', {'uid': target_uid})
    if not old_family_uid_document.get('data'):
        old_family_uid_document = {'data': {'uid': target_uid, 'parent_layer_ids': [], 'child_layer_ids': [], 'privacy_setting': {'show_career': True, 'visible_level': 99}}}
    old_family_uid_data = old_family_uid_document['data']

    old_timeline_result = db_operator.find_one('career_timeline', {'uid': target_uid})
    old_timeline_data = old_timeline_result.get('data', {}) if old_timeline_result.get('success') else {}
    timeline_event_list = old_timeline_data.get('event_list', []) if isinstance(old_timeline_data.get('event_list'), list) else []

    parent_layer_ids = [str(item or '').strip() for item in (old_family_uid_data.get('parent_layer_ids') or []) if str(item or '').strip()]
    child_layer_ids = [str(item or '').strip() for item in (old_family_uid_data.get('child_layer_ids') or []) if str(item or '').strip()]
    family_layer_ids = list(dict.fromkeys(parent_layer_ids + child_layer_ids))

    # 查询 family_layer 文档
    family_layer_document_map = {}
    for layer_id in family_layer_ids:
        layer_result = db_operator.find_one('family_layer', {'layer_id': layer_id})
        if layer_result.get('success') and layer_result.get('data'):
            family_layer_document_map[layer_id] = layer_result['data']

    # 查询 career_events 文档
    event_id_list = []
    for item in timeline_event_list:
        if isinstance(item, dict):
            event_id = str(item.get('event_id', '')).strip()
            if event_id and event_id not in event_id_list:
                event_id_list.append(event_id)

    career_events_collection = db_operator.get_collection('career_events')
    career_event_document_map = {}
    if career_events_collection is not None and event_id_list:
        for item in career_events_collection.find({'event_id': {'$in': event_id_list}}):
            if isinstance(item, dict):
                career_event_document_map[str(item.get('event_id', '')).strip()] = db_operator._sanitize_document(item)

    # 准备事务
    user_auth_collection = db_operator.get_collection('user_auth')
    user_profile_collection = db_operator.get_collection('user_profile')
    tmp_user_profile_collection = db_operator.get_collection('tmp_user_profile')
    user_storage_quota_collection = db_operator.get_collection('user_storage_quota')
    family_uid_collation_collection = db_operator.get_collection('family_uid_collation_layer')
    family_layer_collection = db_operator.get_collection('family_layer')
    career_timeline_collection = db_operator.get_collection('career_timeline')
    upload_files_collection = db_operator.get_collection('upload_files')

    if any(c is None for c in [user_auth_collection, user_profile_collection, tmp_user_profile_collection, user_storage_quota_collection, family_uid_collation_collection, family_layer_collection, career_timeline_collection, upload_files_collection, career_events_collection]) or db_operator.client is None:
        return {'success': False, 'code': 500, 'data': {}, 'message': '数据库连接不可用'}

    now_text = format_time_text()
    privacy_setting = old_family_uid_data.get('privacy_setting', {})
    if not isinstance(privacy_setting, dict):
        privacy_setting = {'show_career': True, 'visible_level': 99}
    new_family_uid_document = {
        'uid': new_uid,
        'parent_layer_ids': parent_layer_ids,
        'child_layer_ids': child_layer_ids,
        'privacy_setting': privacy_setting
    }
    new_timeline_document = {'uid': new_uid, 'event_list': timeline_event_list}

    # 内联 replace_uid_in_unique_list 逻辑
    def _replace_uid_in_list(uid_list, old_uid, new_uid):
        result = []
        for item in (uid_list or []):
            safe_item = str(item or '').strip()
            if safe_item == old_uid:
                if new_uid and new_uid not in result:
                    result.append(new_uid)
            elif safe_item:
                if safe_item not in result:
                    result.append(safe_item)
        return result

    # 内联 replace_uid_in_family_layer_document 逻辑
    def _replace_uid_in_family_layer(layer_document, old_uid, new_uid):
        parent_uids_list = _replace_uid_in_list(layer_document.get('parent_uids_list', []), old_uid, new_uid)
        child_uids_list = _replace_uid_in_list(layer_document.get('child_uids_list', []), old_uid, new_uid)
        return {'parent_uids_list': parent_uids_list, 'child_uids_list': child_uids_list}

    try:
        with db_operator.client.start_session() as session:
            with session.start_transaction():
                user_auth_collection.insert_one(dict(auth_document), session=session)
                user_profile_collection.insert_one(dict(profile_document), session=session)
                user_storage_quota_collection.update_one({'uid': new_uid}, {'$set': quota_document}, upsert=True, session=session)
                family_uid_collation_collection.update_one({'uid': new_uid}, {'$set': new_family_uid_document}, upsert=True, session=session)

                for layer_id, layer_document in family_layer_document_map.items():
                    if not layer_document:
                        continue
                    next_layer = _replace_uid_in_family_layer(layer_document, target_uid, new_uid)
                    family_layer_collection.update_one({'layer_id': layer_id}, {
                        '$set': {
                            'parent_uids_list': next_layer['parent_uids_list'],
                            'child_uids_list': next_layer['child_uids_list']
                        },
                        '$unset': {'man_uid': '', 'woman_uid': '', 'child_uids': '', 'child_index': ''}
                    }, upsert=False, session=session)

                career_timeline_collection.update_one({'uid': new_uid}, {'$set': new_timeline_document}, upsert=True, session=session)

                for event_id, event_document in career_event_document_map.items():
                    next_share_uids = _replace_uid_in_list(event_document.get('share_uids', []), target_uid, new_uid)
                    next_invite_uids = _replace_uid_in_list(event_document.get('invite_uids', []), target_uid, new_uid)
                    next_update_data = {'share_uids': next_share_uids, 'invite_uids': next_invite_uids}
                    if str(event_document.get('of_uid', '')).strip() == target_uid:
                        next_update_data['of_uid'] = new_uid
                    if str(event_document.get('uid', '')).strip() == target_uid:
                        next_update_data['uid'] = new_uid
                    career_events_collection.update_one({'event_id': event_id}, {'$set': next_update_data}, upsert=False, session=session)

                upload_files_collection.update_many({'of_uid': target_uid}, {'$set': {'of_uid': new_uid, 'target_type': 'user_profile', 'updated_at': now_text}}, session=session)

                tmp_user_profile_collection.delete_one({'uid': target_uid}, session=session)
                family_uid_collation_collection.delete_one({'uid': target_uid}, session=session)
                career_timeline_collection.delete_one({'uid': target_uid}, session=session)
    except Exception as error:
        logger.exception('替换临时用户注册失败')
        return {'success': False, 'code': 500, 'data': {}, 'message': f'注册失败: {error}'}

    safe_invite_code = str(invite_code or '').strip()
    if safe_invite_code:
        grant_result = grant_invite_quota(safe_invite_code, new_uid)
        if not grant_result['success']:
            logger.warning('邀请配额发放失败(不影响注册) | new_uid=%s | invite_code=%s | reason=%s', new_uid, safe_invite_code, grant_result.get('message', ''))

    return {'success': True, 'data': {'uid': new_uid, 'auth': auth_document, 'profile': profile_document}, 'message': '替换注册成功'}


def _bind_existing_user_to_tmp_replacement(existing_uid: str, tmp_uid: str, invite_secret: str) -> Dict[str, Any]:
    """已注册用户扫码绑定替换虚拟用户（replace_mode=existing_user）

    与 _registry_replace_tmp_user 的区别：
    - 不创建新账号（用户已注册，复用 existing_uid）
    - 不创建 user_auth / user_storage_quota（已存在）
    - 仅做数据迁移 + uid 替换：family_uid_collation_layer / family_layer / career_timeline / career_events / upload_files
    - 删除 tmp_user_profile / 旧 collation / 旧 timeline
    """
    from shared.uid_utils import is_tmp_user_uid
    safe_existing_uid = str(existing_uid or '').strip()
    safe_tmp_uid = str(tmp_uid or '').strip()
    safe_invite_secret = str(invite_secret or '').strip()
    if not safe_existing_uid or not safe_tmp_uid or not safe_invite_secret:
        return {'success': False, 'code': 400, 'message': '缺少必要参数'}
    if not is_tmp_user_uid(safe_tmp_uid):
        return {'success': False, 'code': 400, 'message': '仅支持替换虚拟临时用户'}
    if safe_existing_uid == safe_tmp_uid:
        return {'success': False, 'code': 400, 'message': '不能替换为自己'}

    # 校验邀请
    validate_result = validate_tmp_user_replace_invite(safe_tmp_uid, safe_invite_secret)
    if not validate_result.get('success'):
        return {'success': False, 'code': 400, 'message': validate_result.get('message', '邀请信息无效')}

    # 查 tmp_user_profile（用于合并资料到 user_profile，可选）
    tmp_userinfo = get_tmp_user_profile(safe_tmp_uid) or {}

    # 查旧家庭对照表 + 生涯时间线
    old_family_uid_document = db_operator.find_one('family_uid_collation_layer', {'uid': safe_tmp_uid})
    if not old_family_uid_document.get('data'):
        old_family_uid_data = {'uid': safe_tmp_uid, 'parent_layer_ids': [], 'child_layer_ids': [], 'privacy_setting': {'show_career': True, 'visible_level': 99}}
    else:
        old_family_uid_data = old_family_uid_document['data']

    old_timeline_result = db_operator.find_one('career_timeline', {'uid': safe_tmp_uid})
    old_timeline_data = old_timeline_result.get('data', {}) if old_timeline_result.get('success') else {}
    timeline_event_list = old_timeline_data.get('event_list', []) if isinstance(old_timeline_data.get('event_list'), list) else []

    parent_layer_ids = [str(item or '').strip() for item in (old_family_uid_data.get('parent_layer_ids') or []) if str(item or '').strip()]
    child_layer_ids = [str(item or '').strip() for item in (old_family_uid_data.get('child_layer_ids') or []) if str(item or '').strip()]
    family_layer_ids = list(dict.fromkeys(parent_layer_ids + child_layer_ids))

    # 查 family_layer 文档
    family_layer_document_map = {}
    for layer_id in family_layer_ids:
        layer_result = db_operator.find_one('family_layer', {'layer_id': layer_id})
        if layer_result.get('success') and layer_result.get('data'):
            family_layer_document_map[layer_id] = layer_result['data']

    # 查 career_events
    event_id_list = []
    for item in timeline_event_list:
        if isinstance(item, dict):
            event_id = str(item.get('event_id', '') or '').strip()
            if event_id and event_id not in event_id_list:
                event_id_list.append(event_id)

    career_events_collection = db_operator.get_collection('career_events')
    career_event_document_map = {}
    if career_events_collection is not None and event_id_list:
        for item in career_events_collection.find({'event_id': {'$in': event_id_list}}):
            if isinstance(item, dict):
                career_event_document_map[str(item.get('event_id', '') or '').strip()] = db_operator._sanitize_document(item)

    # 准备事务
    user_profile_collection = db_operator.get_collection('user_profile')
    tmp_user_profile_collection = db_operator.get_collection('tmp_user_profile')
    family_uid_collation_collection = db_operator.get_collection('family_uid_collation_layer')
    family_layer_collection = db_operator.get_collection('family_layer')
    career_timeline_collection = db_operator.get_collection('career_timeline')
    upload_files_collection = db_operator.get_collection('upload_files')

    if any(c is None for c in [user_profile_collection, tmp_user_profile_collection, family_uid_collation_collection, family_layer_collection, career_timeline_collection, upload_files_collection, career_events_collection]) or db_operator.client is None:
        return {'success': False, 'code': 500, 'message': '数据库连接不可用'}

    # 查已注册用户的现有 collation（合并 tmp 的 layer_ids）
    existing_collation_result = db_operator.find_one('family_uid_collation_layer', {'uid': safe_existing_uid})
    existing_collation = existing_collation_result.get('data') if existing_collation_result.get('success') else None
    if existing_collation:
        merged_parent_layer_ids = [str(item or '').strip() for item in (existing_collation.get('parent_layer_ids') or []) if str(item or '').strip()]
        merged_child_layer_ids = [str(item or '').strip() for item in (existing_collation.get('child_layer_ids') or []) if str(item or '').strip()]
        # 合并 tmp 的 layer_ids（去重）
        for layer_id in parent_layer_ids:
            if layer_id and layer_id not in merged_parent_layer_ids:
                merged_parent_layer_ids.append(layer_id)
        for layer_id in child_layer_ids:
            if layer_id and layer_id not in merged_child_layer_ids:
                merged_child_layer_ids.append(layer_id)
        existing_privacy = existing_collation.get('privacy_setting', {}) or {}
    else:
        merged_parent_layer_ids = parent_layer_ids
        merged_child_layer_ids = child_layer_ids
        existing_privacy = old_family_uid_data.get('privacy_setting', {}) or {}
    if not isinstance(existing_privacy, dict):
        existing_privacy = {'show_career': True, 'visible_level': 99}

    # 合并 timeline event_list（去重 by event_id）
    existing_timeline_result = db_operator.find_one('career_timeline', {'uid': safe_existing_uid})
    existing_timeline_data = existing_timeline_result.get('data', {}) if existing_timeline_result.get('success') else {}
    existing_event_list = existing_timeline_data.get('event_list', []) if isinstance(existing_timeline_data.get('event_list'), list) else []
    merged_event_list = list(existing_event_list)
    existing_event_ids = {str(item.get('event_id', '') or '').strip() for item in existing_event_list if isinstance(item, dict)}
    for item in timeline_event_list:
        if isinstance(item, dict):
            event_id = str(item.get('event_id', '') or '').strip()
            if event_id and event_id not in existing_event_ids:
                merged_event_list.append(item)
                existing_event_ids.add(event_id)

    # 内联替换 uid 工具
    def _replace_uid_in_list(uid_list, old_uid, new_uid):
        result = []
        for item in (uid_list or []):
            safe_item = str(item or '').strip()
            if safe_item == old_uid:
                if new_uid and new_uid not in result:
                    result.append(new_uid)
            elif safe_item:
                if safe_item not in result:
                    result.append(safe_item)
        return result

    def _replace_uid_in_family_layer(layer_document, old_uid, new_uid):
        parent_uids_list = _replace_uid_in_list(layer_document.get('parent_uids_list', []), old_uid, new_uid)
        child_uids_list = _replace_uid_in_list(layer_document.get('child_uids_list', []), old_uid, new_uid)
        return {'parent_uids_list': parent_uids_list, 'child_uids_list': child_uids_list}

    now_text = format_time_text()
    new_family_uid_document = {
        'uid': safe_existing_uid,
        'parent_layer_ids': merged_parent_layer_ids,
        'child_layer_ids': merged_child_layer_ids,
        'privacy_setting': existing_privacy,
    }
    new_timeline_document = {'uid': safe_existing_uid, 'event_list': merged_event_list}

    try:
        with db_operator.client.start_session() as session:
            with session.start_transaction():
                # 更新已注册用户的 collation（合并后的 layer_ids）
                family_uid_collation_collection.update_one({'uid': safe_existing_uid}, {'$set': new_family_uid_document}, upsert=True, session=session)

                # 更新 family_layer：把 tmp_uid 替换为 existing_uid
                for layer_id, layer_document in family_layer_document_map.items():
                    if not layer_document:
                        continue
                    next_layer = _replace_uid_in_family_layer(layer_document, safe_tmp_uid, safe_existing_uid)
                    family_layer_collection.update_one({'layer_id': layer_id}, {
                        '$set': {
                            'parent_uids_list': next_layer['parent_uids_list'],
                            'child_uids_list': next_layer['child_uids_list'],
                        },
                        '$unset': {'man_uid': '', 'woman_uid': '', 'child_uids': '', 'child_index': ''}
                    }, upsert=False, session=session)

                # 更新已注册用户的 career_timeline（合并 event_list）
                career_timeline_collection.update_one({'uid': safe_existing_uid}, {'$set': new_timeline_document}, upsert=True, session=session)

                # 更新 career_events：替换 share_uids / invite_uids / of_uid / uid
                for event_id, event_document in career_event_document_map.items():
                    next_share_uids = _replace_uid_in_list(event_document.get('share_uids', []), safe_tmp_uid, safe_existing_uid)
                    next_invite_uids = _replace_uid_in_list(event_document.get('invite_uids', []), safe_tmp_uid, safe_existing_uid)
                    next_update_data = {'share_uids': next_share_uids, 'invite_uids': next_invite_uids}
                    if str(event_document.get('of_uid', '') or '').strip() == safe_tmp_uid:
                        next_update_data['of_uid'] = safe_existing_uid
                    if str(event_document.get('uid', '') or '').strip() == safe_tmp_uid:
                        next_update_data['uid'] = safe_existing_uid
                    career_events_collection.update_one({'event_id': event_id}, {'$set': next_update_data}, upsert=False, session=session)

                # 更新 upload_files：of_uid 替换
                upload_files_collection.update_many({'of_uid': safe_tmp_uid}, {'$set': {'of_uid': safe_existing_uid, 'target_type': 'user_profile', 'updated_at': now_text}}, session=session)

                # 删除 tmp_user_profile / 旧 collation / 旧 timeline
                tmp_user_profile_collection.delete_one({'uid': safe_tmp_uid}, session=session)
                family_uid_collation_collection.delete_one({'uid': safe_tmp_uid}, session=session)
                career_timeline_collection.delete_one({'uid': safe_tmp_uid}, session=session)
    except Exception as error:
        logger.exception('已注册用户绑定替换虚拟用户失败 | existing=%s | tmp=%s', safe_existing_uid, safe_tmp_uid)
        return {'success': False, 'code': 500, 'message': f'绑定替换失败: {error}'}

    logger.info('已注册用户绑定替换虚拟用户成功 | existing=%s | tmp=%s', safe_existing_uid, safe_tmp_uid)
    return {'success': True, 'data': {'uid': safe_existing_uid, 'tmp_uid': safe_tmp_uid}, 'message': '绑定替换成功'}


def _send_qrcode_family_added_notify(inviter_uid: str, new_uid: str, family_id: str, family_type: str, relationship: str) -> None:
    """tab1 扫码注册加入家庭成功后，给邀请人(显示二维码的用户)和新用户各发一条系统通知。

    消息特征：
    - sender_uid = 'system'（系统消息）
    - message_type = 'qrcode_family_member_added_notify'
    - message_status = 'info'（仅通知，无审批）
    - 消息标题（前端单独组件渲染）：扫码添加家庭成员成功
    """
    from shared.uid_utils import generate_message_id
    now_text = format_time_text()
    inviter_safe = str(inviter_uid or '').strip()
    new_safe = str(new_uid or '').strip()
    family_id_safe = str(family_id or '').strip()
    family_type_safe = str(family_type or '').strip()
    relationship_safe = str(relationship or '').strip()
    if not inviter_safe or not new_safe:
        return
    # 角色标签：用于前端展示
    role_label_map = {
        ('parent', 'man'): '父亲',
        ('parent', 'woman'): '母亲',
        ('parent', 'child'): '兄弟姐妹',
        ('child', 'man'): '丈夫',
        ('child', 'woman'): '妻子',
        ('child', 'child'): '子女',
    }
    role_label = role_label_map.get((family_type_safe, relationship_safe), '家庭成员')
    # 给邀请人(显示二维码的用户)的通知
    notify_inviter_doc = {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [inviter_safe],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f"qrcode_family_added_inviter:{family_id_safe}:{inviter_safe}:{new_safe}",
        'message_type': 'qrcode_family_member_added_notify',
        'message_status': 'info',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'notify_type': 'qrcode_added_inviter',
            'title': '扫码添加家庭成员成功',
            'inviter_uid': inviter_safe,
            'new_user_uid': new_safe,
            'family_id': family_id_safe,
            'family_type': family_type_safe,
            'relationship': relationship_safe,
            'role_label': role_label,
        },
    }
    db_operator.insert_one('messages', notify_inviter_doc)
    # 给新用户(扫码注册的用户)的通知
    notify_new_user_doc = {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [new_safe],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f"qrcode_family_added_new_user:{family_id_safe}:{inviter_safe}:{new_safe}",
        'message_type': 'qrcode_family_member_added_notify',
        'message_status': 'info',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'notify_type': 'qrcode_added_new_user',
            'title': '扫码添加家庭成员成功',
            'inviter_uid': inviter_safe,
            'new_user_uid': new_safe,
            'family_id': family_id_safe,
            'family_type': family_type_safe,
            'relationship': relationship_safe,
            'role_label': role_label,
        },
    }
    db_operator.insert_one('messages', notify_new_user_doc)


def _send_tmp_replace_notify(inviter_uid: str, new_uid: str, tmp_uid: str) -> None:
    """场景 5 虚拟用户替换注册成功后，给管理员 A 和新用户 B 各发一条系统通知消息。"""
    from shared.uid_utils import generate_message_id
    now_text = format_time_text()
    inviter_safe = str(inviter_uid or '').strip()
    new_safe = str(new_uid or '').strip()
    tmp_safe = str(tmp_uid or '').strip()
    if not inviter_safe or not new_safe:
        return
    # 给管理员 A 的通知
    notify_a_doc = {
        'message_id': generate_message_id(),
        'sender_uid': inviter_safe,
        'carete_at': now_text,
        'recv_uids': [inviter_safe],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f"tmp_replace_notify_a:{tmp_safe}:{new_safe}",
        'message_type': 'tmp_user_replaced_notify',
        'message_status': 'info',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'notify_type': 'tmp_replaced',
            'tmp_uid': tmp_safe,
            'new_uid': new_safe,
        },
    }
    db_operator.insert_one('messages', notify_a_doc)
    # 给新用户 B 的通知
    notify_b_doc = {
        'message_id': generate_message_id(),
        'sender_uid': inviter_safe,
        'carete_at': now_text,
        'recv_uids': [new_safe],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': f"tmp_replace_notify_b:{tmp_safe}:{new_safe}",
        'message_type': 'tmp_user_replaced_notify',
        'message_status': 'info',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {
            'notify_type': 'tmp_replace_new_user',
            'tmp_uid': tmp_safe,
            'new_uid': new_safe,
            'inviter_uid': inviter_safe,
        },
    }
    db_operator.insert_one('messages', notify_b_doc)


def build_login_profile_completion_data(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {
            'need_profile_completion': False,
            'profile_completion_fields': [],
            'profile_completion_message': '',
            'profile_completion_redirect_url': ''
        }
    user_profile = get_userinfo_by_uid(safe_uid)
    if not isinstance(user_profile, dict) or not user_profile:
        return {
            'need_profile_completion': False,
            'profile_completion_fields': [],
            'profile_completion_message': '',
            'profile_completion_redirect_url': ''
        }
    birthday = str(user_profile.get('birthday', '')).strip()
    nickname = str(user_profile.get('nickname', '')).strip()
    is_default_new_user_name = bool(nickname) and nickname.startswith('新用户')
    need_profile_completion = (not birthday) and (is_default_new_user_name or not nickname)
    if not need_profile_completion:
        return {
            'need_profile_completion': False,
            'profile_completion_fields': [],
            'profile_completion_message': '',
            'profile_completion_redirect_url': ''
        }
    return {
        'need_profile_completion': True,
        'profile_completion_fields': ['birthday', 'nickname'],
        'profile_completion_message': '需要填写出生年月和昵称，才可以完整体验本应用完整内容',
        'profile_completion_redirect_url': f'/pages/profile/sub/viewUserinfo/viewUserinfo?uid={safe_uid}'
    }


def build_login_response(uid: str, auto_registered: bool = False, force_profile_completion: bool = False, client_platform: str = 'unknown') -> Dict[str, Any]:
    access_token_result = generate_jwt_token(str(uid or '').strip(), expire_minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    if access_token_result.get('code') != 200:
        return build_api_response(500, access_token_result.get('message', '生成 access_token 失败'))
    refresh_token_result = create_refresh_token(uid, client_platform)
    if not refresh_token_result['success']:
        return build_api_response(500, refresh_token_result['message'])
    response_data = {
        'uid': str(uid or '').strip(),
        'client_platform': normalize_client_platform(client_platform),
        'access_token': access_token_result['data']['token'],
        'refresh_token': refresh_token_result['data']['refresh_token'],
        'auto_registered': bool(auto_registered),
        'auto_register_message': '首次登录已自动创建账号，请先完善基础资料' if auto_registered else '',
        'auto_register_redirect_url': f'/pages/profile/completeProfile/completeProfile?uid={str(uid or "").strip()}&auto_registered=1' if auto_registered else ''
    }
    response_data.update(build_login_profile_completion_data(uid))
    if force_profile_completion:
        # 强制跳转完善资料页（如已注册用户扫码替换 tmp 后需确认资料）
        response_data['need_profile_completion'] = True
        response_data['profile_completion_message'] = '已绑定替换虚拟用户，请确认你的资料'
        response_data['profile_completion_redirect_url'] = f'/pages/profile/completeProfile/completeProfile?uid={str(uid or "").strip()}&replace_bind=1'
    return build_api_response(200, '登录成功', response_data)


def handle_third_party_login(auth_type: str, openid_field: str, openid: str, invite_code: str = '', parent_layer_ids: List[str] = None, child_layer_ids: List[str] = None, replace_uid: str = '', replace_secret: str = '', family_invite: str = '', client_platform: str = 'unknown') -> Dict[str, Any]:
    auth_data = get_user_auth_by_field(openid_field, openid)
    # 先解析 family_invite 决定注册/绑定路径（新用户注册和已注册用户替换都可能用到）
    safe_family_invite = str(family_invite or '').strip()
    invite_info = None
    invite_type = ''
    if safe_family_invite:
        try:
            from modules.familytree.service import resolve_family_invite, mark_family_invite_consumed, join_family_by_invite, claim_family_invite, release_family_invite
            invite_info = resolve_family_invite(safe_family_invite) or {}
            invite_type = str(invite_info.get('invite_type', '') or 'register_join').strip()
        except Exception:
            logger.exception('解析 family_invite 失败 | invite=%s', safe_family_invite)

    if not auth_data:
        if invite_type == 'tmp_replace':
            # 虚拟用户替换：直接调 _registry_replace_tmp_user，跳过常规 registry_user
            tmp_uid = str(invite_info.get('tmp_uid', '')).strip()
            invite_secret = str(invite_info.get('invite_secret', '')).strip()
            if not tmp_uid or not invite_secret:
                return build_api_response(400, '虚拟用户替换参数缺失')
            inviter_uid = str(invite_info.get('inviter_uid', '')).strip()
            replace_result = _registry_replace_tmp_user(auth_type, openid, invite_info.get('invite_code', ''), tmp_uid, invite_secret)
            if not replace_result.get('success'):
                return build_api_response(replace_result.get('code', 500), replace_result.get('message', '虚拟用户替换失败'))
            new_uid = str(replace_result.get('data', {}).get('uid') or '').strip()
            record_id = str(invite_info.get('record_id') or '').strip()
            if record_id and new_uid:
                try:
                    mark_family_invite_consumed(record_id, new_uid)
                except Exception:
                    logger.exception('标记虚拟用户替换邀请已消费失败 | record_id=%s | new_uid=%s', record_id, new_uid)
            # 给管理员 A 和新用户 B 发送替换成功通知
            try:
                _send_tmp_replace_notify(inviter_uid, new_uid, tmp_uid)
            except Exception:
                logger.exception('发送虚拟用户替换通知失败 | inviter=%s | new=%s | tmp=%s', inviter_uid, new_uid, tmp_uid)
            # 替换用户后强制跳转完善资料页，让用户确认从 tmp 继承的资料
            return build_login_response(new_uid, auto_registered=True, force_profile_completion=True, client_platform=client_platform)

        # 常规注册路径
        registry_result = registry_user(auth_type, openid, invite_code, parent_layer_ids, child_layer_ids, replace_uid, replace_secret)
        if not registry_result['success']:
            return build_api_response(registry_result.get('code', 500), registry_result['message'])
        new_uid = registry_result['data']['uid']

        # 邀请注册加入家庭（仅 register_join）
        if safe_family_invite and invite_type == 'register_join':
            try:
                record_id = str(invite_info.get('record_id') or '').strip()
                if invite_info.get('inviter_uid') and invite_info.get('family_id') and invite_info.get('family_type') and invite_info.get('relationship'):
                    # 原子抢占邀请：一个邀请码只能被一个人使用，已被抢走则跳过加入
                    claim_result = claim_family_invite(record_id, new_uid) if record_id else {'success': True, 'message': ''}
                    if not claim_result.get('success'):
                        logger.warning('扫码注册邀请已被使用，跳过加入家庭 | record_id=%s | uid=%s', record_id, new_uid)
                    else:
                        join_result = join_family_by_invite(
                            inviter_uid=invite_info['inviter_uid'],
                            anchor_uid=str(invite_info.get('anchor_uid') or invite_info['inviter_uid']),
                            target_uid=new_uid,
                            family_id=invite_info['family_id'],
                            family_type=invite_info['family_type'],
                            relationship=invite_info['relationship'],
                        )
                        # 仅在 join 成功时给双方发"扫码添加家庭成员成功"系统通知（tab1 流程）
                        if join_result.get('success'):
                            try:
                                _send_qrcode_family_added_notify(
                                    inviter_uid=invite_info['inviter_uid'],
                                    new_uid=new_uid,
                                    family_id=str(join_result.get('data', {}).get('family_id') or invite_info.get('family_id') or ''),
                                    family_type=invite_info['family_type'],
                                    relationship=invite_info['relationship'],
                                )
                            except Exception:
                                logger.exception('发送扫码加入家庭通知失败 | inviter=%s | new=%s', invite_info['inviter_uid'], new_uid)
                        elif record_id:
                            # 加入失败则释放抢占，邀请码恢复为可用
                            release_family_invite(record_id, new_uid)
            except Exception:
                logger.exception('扫码一键登录加入家庭失败 | uid=%s | invite=%s', new_uid, safe_family_invite)

        return build_login_response(new_uid, auto_registered=True, client_platform=client_platform)
    uid = str(auth_data.get('uid', '')).strip()
    if not uid:
        return build_api_response(500, '用户认证数据缺少 uid')
    # 已注册用户扫码替换虚拟用户（replace_mode=existing_user）
    if safe_family_invite and invite_type == 'tmp_replace':
        tmp_uid = str(invite_info.get('tmp_uid', '') or '').strip()
        invite_secret = str(invite_info.get('invite_secret', '') or '').strip()
        replace_mode = str(invite_info.get('replace_mode', '') or 'new_user').strip()
        inviter_uid = str(invite_info.get('inviter_uid', '') or '').strip()
        if tmp_uid and invite_secret and replace_mode == 'existing_user' and uid != tmp_uid:
            bind_result = _bind_existing_user_to_tmp_replacement(uid, tmp_uid, invite_secret)
            if not bind_result.get('success'):
                return build_api_response(bind_result.get('code', 500), bind_result.get('message', '已注册用户绑定替换失败'))
            record_id = str(invite_info.get('record_id') or '').strip()
            if record_id:
                try:
                    mark_family_invite_consumed(record_id, uid)
                except Exception:
                    logger.exception('标记已注册用户替换邀请已消费失败 | record_id=%s | uid=%s', record_id, uid)
            try:
                _send_tmp_replace_notify(inviter_uid, uid, tmp_uid)
            except Exception:
                logger.exception('发送已注册用户替换通知失败 | inviter=%s | uid=%s | tmp=%s', inviter_uid, uid, tmp_uid)
            # 跳转到完善资料页让用户确认资料
            return build_login_response(uid, auto_registered=False, force_profile_completion=True, client_platform=client_platform)
    if not update_user_login_time(uid)['success']:
        return build_api_response(500, '更新用户登录时间失败')
    return build_login_response(uid, client_platform=client_platform)


def get_wechat_session(code: str) -> Dict[str, Any]:
    if not WX_APPID or not WX_APPSECRET:
        return {'success': False, 'data': {}, 'message': '微信登录环境变量未配置'}
    safe_code = str(code or '').strip()
    if not safe_code:
        return {'success': False, 'data': {}, 'message': '缺少微信登录 code'}
    request_url = f'https://api.weixin.qq.com/sns/jscode2session?appid={WX_APPID}&secret={WX_APPSECRET}&js_code={safe_code}&grant_type=authorization_code'
    try:
        response_data = requests.get(request_url, timeout=5).json()
    except Exception:
        logger.exception('微信登录请求失败')
        return {'success': False, 'data': {}, 'message': '微信登录请求失败'}
    if response_data.get('errcode'):
        return {'success': False, 'data': {}, 'message': '微信获取用户标识失败'}
    openid = str(response_data.get('openid', '')).strip()
    if not openid:
        return {'success': False, 'data': {}, 'message': '微信返回 openid 失败'}
    return {'success': True, 'data': {'openid': openid, 'session_key': response_data.get('session_key', '')}, 'message': '微信用户标识获取成功'}


def get_wechat_access_token() -> Dict[str, Any]:
    global WECHAT_TOKEN_CACHE
    if not WX_APPID or not WX_APPSECRET:
        return {'success': False, 'data': {}, 'message': '微信小程序环境变量未配置'}
    current_time = time.time()
    if WECHAT_TOKEN_CACHE['access_token'] and current_time < float(WECHAT_TOKEN_CACHE['expire_at'] or 0):
        return {'success': True, 'data': {'access_token': str(WECHAT_TOKEN_CACHE['access_token']).strip()}, 'message': '微信 access_token 获取成功'}

    def _fetch_token_from_url(url, method='post', json_body=None):
        try:
            if method == 'post':
                resp = requests.post(url, json=json_body, timeout=10)
            else:
                resp = requests.get(url, timeout=10)
            logger.info(f'微信access_token请求: {method.upper()} {url} | status={resp.status_code} | resp_len={len(resp.text or "")}')
            if resp.status_code != 200 or not resp.text.strip():
                return None, f'HTTP {resp.status_code}, 响应体为空'
            return resp.json(), ''
        except Exception as e:
            logger.exception(f'微信access_token请求异常: {url}')
            return None, str(e)

    # 优先使用稳定版 access_token 接口（POST JSON）
    token_data, token_err = _fetch_token_from_url(
        'https://api.weixin.qq.com/cgi-bin/stable_token',
        method='post',
        json_body={'grant_type': 'client_credential', 'appid': WX_APPID, 'secret': WX_APPSECRET}
    )

    # stable 接口失败时降级到老接口
    if token_data is None:
        logger.warning(f'stable_token 失败({token_err})，降级到 /cgi-bin/token')
        token_data, token_err = _fetch_token_from_url(
            f'https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={WX_APPID}&secret={WX_APPSECRET}',
            method='get'
        )

    if token_data is None:
        return {'success': False, 'data': {}, 'message': f'微信 access_token 获取失败: {token_err}'}

    access_token = str(token_data.get('access_token', '')).strip()
    expires_in = int(token_data.get('expires_in', 0) or 0)
    if not access_token or expires_in <= 0 or token_data.get('errcode'):
        errmsg = str(token_data.get('errmsg') or '未知错误')
        logger.error(f'微信access_token解析失败: errcode={token_data.get("errcode")} errmsg={errmsg}')
        return {'success': False, 'data': {}, 'message': f'微信 access_token 获取失败: {errmsg}'}
    WECHAT_TOKEN_CACHE['access_token'] = access_token
    WECHAT_TOKEN_CACHE['expire_at'] = current_time + expires_in - 200
    logger.info(f'微信access_token获取成功, expires_in={expires_in}')
    return {'success': True, 'data': {'access_token': access_token}, 'message': '微信 access_token 获取成功'}


def get_douyin_access_token() -> Dict[str, Any]:
    global DOUYIN_TOKEN_CACHE
    if not DY_APPID or not DY_APPSECRET:
        return {'success': False, 'data': {}, 'message': '抖音小程序环境变量未配置'}
    current_time = time.time()
    if DOUYIN_TOKEN_CACHE['access_token'] and current_time < float(DOUYIN_TOKEN_CACHE['expire_at'] or 0):
        return {'success': True, 'data': {'access_token': str(DOUYIN_TOKEN_CACHE['access_token']).strip()}, 'message': '抖音 access_token 获取成功'}
    try:
        resp = requests.post(
            'https://developer.toutiao.com/api/apps/v2/token',
            json={'appid': DY_APPID, 'secret': DY_APPSECRET, 'grant_type': 'client_credential'},
            timeout=10,
        )
        logger.info(f'抖音access_token请求: POST /api/apps/v2/token | status={resp.status_code} | resp_len={len(resp.text or "")}')
        if resp.status_code != 200:
            return {'success': False, 'data': {}, 'message': f'抖音 access_token 请求失败: HTTP {resp.status_code}'}
        token_data = resp.json()
    except Exception as e:
        logger.exception('抖音access_token请求异常')
        return {'success': False, 'data': {}, 'message': f'抖音 access_token 请求异常: {e}'}
    err_no = int(token_data.get('err_no', 0) or 0)
    if err_no != 0:
        err_tips = str(token_data.get('err_tips', '') or token_data.get('message', '')).strip()
        logger.error(f'抖音access_token获取失败: err_no={err_no} err_tips={err_tips}')
        return {'success': False, 'data': {}, 'message': f'抖音 access_token 获取失败: {err_tips}'}
    access_token = str(token_data.get('data', {}).get('access_token', '')).strip()
    expires_in = int(token_data.get('data', {}).get('expires_in', 0) or 0)
    if not access_token or expires_in <= 0:
        return {'success': False, 'data': {}, 'message': '抖音 access_token 解析失败'}
    DOUYIN_TOKEN_CACHE['access_token'] = access_token
    DOUYIN_TOKEN_CACHE['expire_at'] = current_time + expires_in - 200
    logger.info(f'抖音access_token获取成功, expires_in={expires_in}')
    return {'success': True, 'data': {'access_token': access_token}, 'message': '抖音 access_token 获取成功'}


def generate_replace_invite_qrcode_data(scene_text: str) -> Dict[str, Any]:
    from shared.wechat_openapi import generate_wechat_unlimited_qrcode

    result = generate_wechat_unlimited_qrcode(
        scene=str(scene_text or '').strip(),
        page='pages/profile/inviteRegistry/inviteRegistry',
        width=500,
        is_hyaline=True,
        check_path=False,
        timeout=10,
    )
    if not result.get('success'):
        return {'success': False, 'data': result.get('data', {}), 'message': result.get('message') or '微信邀请二维码生成失败'}
    return {
        'success': True,
        'data': {
            'qr_code_base64': result.get('data', {}).get('qr_code_base64', ''),
            'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
            'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
        },
        'message': '微信邀请二维码生成成功',
    }


def get_or_create_tmp_user_replace_invite(current_uid: str, target_uid: str) -> Dict[str, Any]:
    """已废弃：替换二维码逻辑迁移至 modules.familytree.service.generate_family_replace_invite_qrcode
    老逻辑向 tmp_user_profile 写入 replace_invite_qrcode/replace_invite_scene/invite_info 字段已废弃。
    保留此函数仅为兼容老接口调用，内部直接转发到新逻辑。
    """
    from modules.familytree.service import generate_family_replace_invite_qrcode
    return generate_family_replace_invite_qrcode(current_uid, target_uid)


def build_public_user_summary(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'uid': '', 'nickname': '', 'username': '', 'avatar': DEFAULT_AVATAR, 'gender': 0}
    user = get_userinfo_by_uid(safe_uid) or {}
    return {
        'uid': safe_uid,
        'nickname': str(user.get('nickname', '')).strip(),
        'username': str(user.get('username', '')).strip(),
        'avatar': str(user.get('avatar', '') or user.get('avatar_url', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
        'gender': int(user.get('gender', user.get('gender_index', 0)) or 0),
        'is_tmp_user': is_tmp_user_uid(safe_uid)
    }


def build_tmp_user_invite_family_preview(tmp_uid: str) -> List[Dict[str, Any]]:
    try:
        from modules.familytree.service import (
            ensure_family_uid_collation_document,
            get_family_layer_document, normalize_family_layer_members,
            normalize_family_uid_list, normalize_parent_uid_slots,
        )
    except ImportError:
        return []
    safe_tmp_uid = str(tmp_uid or '').strip()
    if not safe_tmp_uid:
        return []
    collation_document = ensure_family_uid_collation_document(safe_tmp_uid)
    if not collation_document:
        return []
    family_meta_list = []
    parent_layer_ids = normalize_family_uid_list(collation_document.get('parent_layer_ids', []))
    child_layer_ids = normalize_family_uid_list(collation_document.get('child_layer_ids', []))
    for layer_id in parent_layer_ids:
        family_meta_list.append({'layer_id': layer_id, 'family_type': 'parent'})
    for layer_id in child_layer_ids:
        family_meta_list.append({'layer_id': layer_id, 'family_type': 'child'})
    preview_list = []
    for index, meta in enumerate(family_meta_list):
        layer_document = get_family_layer_document(meta['layer_id'])
        if not layer_document:
            continue
        normalized_layer = normalize_family_layer_members(layer_document)
        parent_uid_list = normalize_parent_uid_slots(normalized_layer.get('parent_uids_list', []))
        child_uid_list = normalize_family_uid_list(normalized_layer.get('child_uids_list', []))
        preview_list.append({
            'layer_id': str(normalized_layer.get('layer_id', '')).strip(),
            'family_type': meta['family_type'],
            'title': f"{'父家庭' if meta['family_type'] == 'parent' else '子家庭'} {index + 1}",
            'parents': [
                {'role': '父亲' if meta['family_type'] == 'parent' else '丈夫', 'user': build_public_user_summary(parent_uid_list[0]) if parent_uid_list and parent_uid_list[0] else build_public_user_summary('')},
                {'role': '母亲' if meta['family_type'] == 'parent' else '妻子', 'user': build_public_user_summary(parent_uid_list[1]) if len(parent_uid_list) > 1 and parent_uid_list[1] else build_public_user_summary('')}
            ],
            'children': [
                {
                    'role': '本人' if str(child_uid).strip() == safe_tmp_uid else ('兄弟姐妹' if meta['family_type'] == 'parent' else '子女'),
                    'user': build_public_user_summary(child_uid),
                    'is_focus': str(child_uid).strip() == safe_tmp_uid
                }
                for child_uid in child_uid_list
            ]
        })
    return preview_list


def build_user_profile_from_tmp_user(tmp_userinfo: Dict[str, Any], new_uid: str, old_uid: str) -> Dict[str, Any]:
    # replace_uid_in_unique_list 逻辑内联（原 family 模块）
    safe_old_uid = str(old_uid or '').strip()
    safe_new_uid = str(new_uid or '').strip()
    manage_uids = []
    for item in (tmp_userinfo.get('manage_uids') or []):
        safe_item = str(item or '').strip()
        if safe_item == safe_old_uid:
            if safe_new_uid and safe_new_uid not in manage_uids:
                manage_uids.append(safe_new_uid)
        elif safe_item:
            if safe_item not in manage_uids:
                manage_uids.append(safe_item)
    if safe_new_uid and safe_new_uid not in manage_uids:
        manage_uids.append(safe_new_uid)
    return {
        'uid': new_uid,
        'avatar': str(tmp_userinfo.get('avatar', '') or tmp_userinfo.get('avatar_url', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
        'birthday': str(tmp_userinfo.get('birthday', '')).strip(),
        'deathday': str(tmp_userinfo.get('deathday', '')).strip(),
        'gender': int(tmp_userinfo.get('gender', tmp_userinfo.get('gender_index', 0)) or 0),
        'label': [str(item or '').strip() for item in (tmp_userinfo.get('label') or []) if str(item or '').strip()],
        'manage_uids': manage_uids,
        'nickname': str(tmp_userinfo.get('nickname', '') or tmp_userinfo.get('username', '') or f'用户{new_uid[-4:]}').strip(),
    }


def build_invite_registered_auth_document(auth_type: str, openid: str, uid: str) -> Dict[str, Any]:
    now_text = format_time_text()
    return {
        'created_at': now_text,
        'dy_openid': openid if auth_type == 'dy_mini' else '',
        'last_login_at': now_text,
        'phone': '',
        'password_hash': '',
        'register_source': f'{auth_type}_invite',
        'uid': uid,
        'wx_openid': openid if auth_type == 'wx_mini' else ''
    }


def build_invite_registered_storage_quota(uid: str) -> Dict[str, Any]:
    return {
        'base_storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES,
        'last_pay_order_no': '',
        'reserved_bytes': 0,
        'storage_limit_bytes': DEFAULT_USER_STORAGE_LIMIT_BYTES,
        'total_gift_quota_bytes': 0,
        'total_invited_quota_bytes': 0,
        'total_paid_quota_bytes': 0,
        'uid': str(uid or '').strip(),
        'used_bytes': 0,
        'invite_code': '',
        'invite_count': 0,
        'invite_records': [],
        'invite_code_created_at': '',
        'invited_by_uid': '',
        'invited_by_code': '',
        'invited_at': '',
    }


def get_manageable_tmp_user_list(current_uid: str) -> Dict[str, Any]:
    safe_current_uid = str(current_uid or '').strip()
    if not safe_current_uid:
        return {'success': False, 'message': '当前用户不存在', 'data': {}}
    # 查询可管理的虚拟用户
    tmp_result = db_operator.find_many('tmp_user_profile', {'manage_uids': safe_current_uid}, limit=1000)
    if not tmp_result.get('success'):
        return {'success': False, 'message': '查询虚拟用户失败', 'data': {}}
    # 查询可管理的正式用户（排除自己）
    formal_result = db_operator.find_many('user_profile', {'manage_uids': safe_current_uid}, limit=1000)
    uid_list = []
    for item in (tmp_result.get('data') or []):
        safe_uid = str(item.get('uid', '')).strip()
        if safe_uid and safe_uid not in uid_list:
            uid_list.append(safe_uid)
    if formal_result.get('success'):
        for item in (formal_result.get('data') or []):
            safe_uid = str(item.get('uid', '')).strip()
            if safe_uid and safe_uid != safe_current_uid and safe_uid not in uid_list:
                uid_list.append(safe_uid)
    return {'success': True, 'message': '获取可管理用户列表成功', 'data': {'list': uid_list}}


def create_manageable_tmp_user(current_uid: str, tmp_user_data: Any) -> Dict[str, Any]:
    safe_current_uid = str(current_uid or '').strip()
    if not safe_current_uid:
        return {'success': False, 'message': '当前用户不存在', 'data': {}}
    if not isinstance(tmp_user_data, dict):
        return {'success': False, 'message': '虚拟用户信息格式错误', 'data': {}}
    username = str(tmp_user_data.get('username', '') or tmp_user_data.get('nickname', '')).strip()
    if not username:
        return {'success': False, 'message': '请输入虚拟用户名字', 'data': {}}
    if len(username) > 20:
        return {'success': False, 'message': '虚拟用户名字过长', 'data': {}}
    normalized_data = {
        'username': username,
        'nickname': username,
        'birthday': str(tmp_user_data.get('birthday', '')).strip(),
        'gender_index': int(tmp_user_data.get('gender_index', tmp_user_data.get('gender', 0)) or 0),
        'avatar': str(tmp_user_data.get('avatar', '') or tmp_user_data.get('avatar_url', '')).strip(),
    }
    from modules.profile.service import create_tmp_family_user
    create_result = create_tmp_family_user(safe_current_uid, normalized_data)
    if not create_result.get('success'):
        return {'success': False, 'message': create_result.get('message', '创建虚拟用户失败'), 'data': {}}
    created_user = create_result.get('data', {}) if isinstance(create_result.get('data'), dict) else {}
    safe_uid = str(created_user.get('uid', '')).strip()
    return {
        'success': True,
        'message': '创建虚拟用户成功',
        'data': {
            'user': {
                'uid': safe_uid,
                'nickname': str(created_user.get('nickname', '') or username).strip(),
                'username': username,
                'avatar': str(created_user.get('avatar', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
                'birthday': str(created_user.get('birthday', '')).strip(),
                'deathday': str(created_user.get('deathday', '')).strip(),
                'created_at': str(created_user.get('created_at', '')).strip(),
                'updated_at': str(created_user.get('updated_at', '')).strip(),
                'gender': int(created_user.get('gender', 0) or 0),
                'label': [str(item or '').strip() for item in (created_user.get('label') or []) if str(item or '').strip()],
                'is_created_by_me': True,
            }
        }
    }


def get_manageable_tmp_user_detail(current_uid: str, target_uid: str) -> Dict[str, Any]:
    safe_current_uid = str(current_uid or '').strip()
    safe_target_uid = str(target_uid or '').strip()
    if not safe_current_uid:
        return {'success': False, 'message': '当前用户不存在', 'data': {}}
    if not safe_target_uid:
        return {'success': False, 'message': '缺少用户 uid', 'data': {}}
    # 先查虚拟用户，再查正式用户
    tmp_userinfo = get_tmp_user_profile(safe_target_uid)
    formal_userinfo = get_user_profile(safe_target_uid) if not tmp_userinfo else {}
    target_userinfo = tmp_userinfo or formal_userinfo
    if not target_userinfo:
        return {'success': False, 'message': '用户不存在', 'data': {}}
    is_tmp_user = bool(tmp_userinfo)
    manage_uids = [str(uid).strip() for uid in (target_userinfo.get('manage_uids') or []) if str(uid).strip()]
    if safe_current_uid not in manage_uids and str(target_userinfo.get('of_uid', '')).strip() != safe_current_uid:
        return {'success': False, 'message': '暂无权限查看该用户详情', 'data': {}}
    family_relation_result = db_operator.find_one('family_uid_collation_layer', {'uid': safe_target_uid})
    org_relation_result = db_operator.find_many('org_uid_collation_layer', {'uid': safe_target_uid}, limit=1000)
    engrave_relation_result = db_operator.find_many('engrave', {'related.person': safe_target_uid}, limit=1000)
    career_timeline_result = db_operator.find_one('career_timeline', {'uid': safe_target_uid})
    if not family_relation_result.get('success') or not org_relation_result.get('success') or not engrave_relation_result.get('success') or not career_timeline_result.get('success'):
        return {'success': False, 'message': '查询虚拟用户关联信息失败', 'data': {}}
    family_relation = family_relation_result.get('data') or {}
    family_parent_layer_ids = [str(item or '').strip() for item in (family_relation.get('parent_layer_ids') or []) if str(item or '').strip()]
    family_child_layer_ids = [str(item or '').strip() for item in (family_relation.get('child_layer_ids') or []) if str(item or '').strip()]
    org_relation_list = org_relation_result.get('data') or []
    engrave_relation_list = engrave_relation_result.get('data') or []
    career_timeline = career_timeline_result.get('data') or {}
    career_event_list = career_timeline.get('event_list') if isinstance(career_timeline.get('event_list'), list) else []
    org_id_list = []
    for item in org_relation_list:
        org_id = str(item.get('org_id', '')).strip()
        if org_id and org_id not in org_id_list:
            org_id_list.append(org_id)
    engraving_image_id_list = []
    for item in engrave_relation_list:
        image_id = str(item.get('image_id', '')).strip()
        if image_id and image_id not in engraving_image_id_list:
            engraving_image_id_list.append(image_id)
    return {
        'success': True,
        'message': '获取用户详情成功',
        'data': {
            'user': {
                'uid': safe_target_uid,
                'user_type': 'tmp' if is_tmp_user else 'formal',
                'avatar': str(target_userinfo.get('avatar', '') or target_userinfo.get('avatar_url', '') or DEFAULT_AVATAR).strip() or DEFAULT_AVATAR,
                'nickname': str(target_userinfo.get('nickname', '') or target_userinfo.get('username', '')).strip(),
                'username': str(target_userinfo.get('username', '')).strip(),
                'birthday': str(target_userinfo.get('birthday', '')).strip(),
                'deathday': str(target_userinfo.get('deathday', '')).strip(),
                'label': [str(item or '').strip() for item in (target_userinfo.get('label') or []) if str(item or '').strip()],
                'is_created_by_me': str(target_userinfo.get('of_uid', '')).strip() == safe_current_uid,
            },
            'family_relation': {
                'exists': bool(family_parent_layer_ids or family_child_layer_ids),
                'parent_layer_ids': family_parent_layer_ids,
                'child_layer_ids': family_child_layer_ids,
            },
            'organization_relation': {
                'exists': bool(org_id_list),
                'org_id_list': org_id_list,
            },
            'engrave_relation': {
                'exists': bool(engraving_image_id_list),
                'count': len(engraving_image_id_list),
                'image_id_list': engraving_image_id_list,
            },
            'career_relation': {
                'event_count': len(career_event_list),
            }
        }
    }


def delete_manageable_tmp_user(current_uid: str, target_uid: str) -> Dict[str, Any]:
    safe_current_uid = str(current_uid or '').strip()
    safe_target_uid = str(target_uid or '').strip()
    if not safe_current_uid:
        return {'success': False, 'message': '当前用户不存在', 'data': {}}
    if not safe_target_uid:
        return {'success': False, 'message': '缺少虚拟用户 uid', 'data': {}}
    tmp_userinfo = get_tmp_user_profile(safe_target_uid)
    if not tmp_userinfo:
        return {'success': False, 'message': '虚拟用户不存在', 'data': {}}
    if str(tmp_userinfo.get('of_uid', '')).strip() != safe_current_uid:
        return {'success': False, 'message': '只能删除自己创建的虚拟用户', 'data': {}}
    detail_result = get_manageable_tmp_user_detail(safe_current_uid, safe_target_uid)
    if not detail_result.get('success'):
        return detail_result
    detail_data = detail_result.get('data', {}) if isinstance(detail_result.get('data'), dict) else {}
    career_relation = detail_data.get('career_relation', {}) if isinstance(detail_data.get('career_relation'), dict) else {}
    family_relation = detail_data.get('family_relation', {}) if isinstance(detail_data.get('family_relation'), dict) else {}
    organization_relation = detail_data.get('organization_relation', {}) if isinstance(detail_data.get('organization_relation'), dict) else {}
    engrave_relation = detail_data.get('engrave_relation', {}) if isinstance(detail_data.get('engrave_relation'), dict) else {}
    if int(career_relation.get('event_count', 0) or 0) > 0:
        return {'success': False, 'message': '该虚拟用户仍有生涯事件，无法删除', 'data': {}}
    if bool(family_relation.get('exists')):
        return {'success': False, 'message': '该虚拟用户仍在家族关系中，无法删除', 'data': {}}
    if bool(organization_relation.get('exists')):
        return {'success': False, 'message': '该虚拟用户仍在组织关系中，无法删除', 'data': {}}
    if bool(engrave_relation.get('exists')):
        return {'success': False, 'message': '该虚拟用户仍有关联无限画布图片，无法删除', 'data': {}}
    upload_file_result = db_operator.find_many('upload_files', {
        'object_key': {'$regex': f'^{re.escape(safe_current_uid)}/{re.escape(safe_target_uid)}/'}
    }, limit=5000)
    if not upload_file_result.get('success'):
        return {'success': False, 'message': '查询虚拟用户上传文件失败', 'data': {}}
    upload_file_list = upload_file_result.get('data') or []
    for upload_file in upload_file_list:
        cleanup_result = cleanup_upload_file_business_references(upload_file)
        if not cleanup_result.get('success'):
            return {'success': False, 'message': cleanup_result.get('message', '清理虚拟用户文件业务引用失败'), 'data': {}}
    if upload_file_list:
        cleanup_result = cleanup_upload_files_and_release_quota(upload_file_list, scene_name='虚拟用户关联文件')
        if not cleanup_result.get('success'):
            return {'success': False, 'message': cleanup_result.get('message', '删除虚拟用户文件失败'), 'data': {}}
    transaction_result = db_operator.transaction_operation([
        {'collection': 'tmp_user_profile', 'operation': 'delete_one', 'query': {'uid': safe_target_uid}},
        {'collection': 'career_timeline', 'operation': 'delete_one', 'query': {'uid': safe_target_uid}},
        {'collection': 'family_uid_collation_layer', 'operation': 'delete_one', 'query': {'uid': safe_target_uid}},
    ])
    if not transaction_result.get('success'):
        return {'success': False, 'message': '删除虚拟用户数据失败', 'data': {}}
    return {'success': True, 'message': '删除虚拟用户成功', 'data': {'uid': safe_target_uid, 'deleted_upload_file_count': len(upload_file_list)}}


def resolve_invite_register_auth(request_data: Dict[str, Any]) -> Dict[str, Any]:
    client_platform = normalize_client_platform(request_data.get('client_platform', request_data.get('platform', '')))
    provider = str(request_data.get('provider', '')).strip().lower()
    if client_platform == 'mp-weixin' or provider == 'weixin':
        session_result = get_wechat_session(request_data.get('code', ''))
        if not session_result.get('success'):
            return {'success': False, 'message': session_result.get('message', '微信登录失败')}
        return {'success': True, 'message': '微信用户标识获取成功', 'data': {'auth_type': 'wx_mini', 'openid_field': 'wx_openid', 'openid': str(session_result['data'].get('openid', '')).strip()}}
    if client_platform == 'mp-toutiao' or provider == 'toutiao':
        session_result = get_toutiao_session(request_data.get('code', ''), request_data.get('anonymous_code', ''))
        if not session_result.get('success'):
            return {'success': False, 'message': session_result.get('message', '抖音登录失败')}
        return {'success': True, 'message': '抖音用户标识获取成功', 'data': {'auth_type': 'dy_mini', 'openid_field': 'dy_openid', 'openid': str(session_result['data'].get('openid', '')).strip()}}
    return {'success': False, 'message': '当前平台不支持邀请注册'}


def validate_tmp_user_replace_invite(target_uid: str, invite_secret: str) -> Dict[str, Any]:
    """校验临时用户替换邀请是否有效

    新逻辑：优先查 family_invite_records（invite_type=tmp_replace, tmp_uid, invite_secret）
    老逻辑（兜底）：从 tmp_user_profile.invite_info.invite_scret 读
    """
    safe_target_uid = str(target_uid or '').strip()
    safe_invite_secret = str(invite_secret or '').strip()
    if not safe_target_uid or not safe_invite_secret:
        return {'success': False, 'message': '缺少必要参数', 'data': {}}
    if not is_tmp_user_uid(safe_target_uid):
        return {'success': False, 'message': '仅支持为临时成员生成替换邀请', 'data': {}}

    tmp_userinfo = get_tmp_user_profile(safe_target_uid, include_invite_fields=True)
    if not tmp_userinfo:
        return {'success': False, 'message': '临时用户不存在', 'data': {}}

    # 优先查 family_invite_records 新集合
    valid_via_records = False
    try:
        record_result = db_operator.find_one('family_invite_records', {
            'invite_type': 'tmp_replace',
            'tmp_uid': safe_target_uid,
            'invite_secret': safe_invite_secret,
        })
        if record_result.get('success') and record_result.get('data'):
            rec = record_result['data'] or {}
            is_consumed = bool(rec.get('consumed_uid'))
            try:
                is_expired = int(rec.get('expires_at_ts') or 0) <= now_ts()
            except Exception:
                is_expired = False
            if not is_consumed and not is_expired:
                valid_via_records = True
    except Exception:
        logger.exception('查询 family_invite_records 校验虚拟用户替换邀请失败 | tmp_uid=%s', safe_target_uid)

    if not valid_via_records:
        # 兜底老逻辑：从 tmp_user_profile.invite_info.invite_scret 读
        invite_info = tmp_userinfo.get('invite_info', {}) if isinstance(tmp_userinfo.get('invite_info'), dict) else {}
        stored_secret = str(invite_info.get('invite_scret', '')).strip()
        if not stored_secret:
            return {'success': False, 'message': '该虚拟用户未生成替换邀请', 'data': {}}
        if stored_secret != safe_invite_secret:
            return {'success': False, 'message': '邀请码无效', 'data': {}}

    tmp_userinfo_sanitized = {
        'uid': tmp_userinfo.get('uid', ''),
        'nickname': tmp_userinfo.get('nickname', ''),
        'avatar': tmp_userinfo.get('avatar', ''),
        'gender': tmp_userinfo.get('gender', 0),
    }
    family_list = build_tmp_user_invite_family_preview(safe_target_uid)
    return {
        'success': True,
        'message': '邀请校验通过',
        'data': {
            'target_uid': safe_target_uid,
            'tmp_user': tmp_userinfo_sanitized,
            'family_list': family_list,
        }
    }


def invite_register_replace_tmp_user(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """邀请注册：使用微信/抖音 code 替换临时用户为正式用户"""
    from modules.profile.service import (
        init_family_uid_collation_layer,
        init_career_timeline,
    )
    # family/career 模块的深度函数，待 relationshipTree 模块迁移后替换
    try:
        from modules.familytree.service import (
            get_family_layer_document,
            get_family_uid_collation_document,
            normalize_family_layer_members, normalize_family_uid_list,
            normalize_family_privacy_setting,
            normalize_parent_uid_slots, replace_uid_in_unique_list,
            replace_uid_in_family_layer_document,
        )
        from modules.career.service import get_career_timeline_document
        _has_family_module = True
    except ImportError:
        _has_family_module = False
    target_uid = str(request_data.get('uid', '') or request_data.get('target_uid', '')).strip()
    invite_secret = str(request_data.get('secret', '') or request_data.get('invite_secret', '')).strip()
    if not target_uid or not invite_secret:
        return build_api_response(400, '缺少 uid 或 secret')
    validate_result = validate_tmp_user_replace_invite(target_uid, invite_secret)
    if not validate_result.get('success'):
        return build_api_response(400, validate_result.get('message', '邀请信息无效'))
    auth_resolve_result = resolve_invite_register_auth(request_data)
    if not auth_resolve_result.get('success'):
        return build_api_response(500, auth_resolve_result.get('message', '获取用户标识失败'))
    auth_data = auth_resolve_result.get('data', {})
    auth_type = str(auth_data.get('auth_type', '')).strip()
    openid_field = str(auth_data.get('openid_field', '')).strip()
    openid = str(auth_data.get('openid', '')).strip()
    if not auth_type or not openid_field or not openid:
        return build_api_response(500, '用户标识解析失败')
    existing_auth = get_user_auth_by_field(openid_field, openid)
    if existing_auth:
        return build_api_response(400, '您已经注册本应用，无法接受该邀请')
    tmp_userinfo = get_tmp_user_profile(target_uid)
    if not tmp_userinfo:
        return build_api_response(404, '临时用户不存在')
    new_uid = ''
    for _ in range(10):
        candidate_uid = generate_uid('1')
        if get_user_auth_by_uid(candidate_uid):
            continue
        if get_user_profile(candidate_uid):
            continue
        new_uid = candidate_uid
        break
    if not new_uid:
        return build_api_response(500, '生成正式用户 UID 失败')
    profile_document = build_user_profile_from_tmp_user(tmp_userinfo, new_uid, target_uid)
    auth_document = build_invite_registered_auth_document(auth_type, openid, new_uid)
    quota_document = build_invite_registered_storage_quota(new_uid)
    old_family_uid_document = get_family_uid_collation_document(target_uid)
    old_timeline_document = get_career_timeline_document(target_uid)
    if not old_family_uid_document:
        old_family_uid_document = {
            'uid': target_uid,
            'parent_layer_ids': [],
            'child_layer_ids': [],
            'privacy_setting': {'show_career': True, 'visible_level': 99}
        }
    parent_layer_ids = normalize_family_uid_list(old_family_uid_document.get('parent_layer_ids', []))
    child_layer_ids = normalize_family_uid_list(old_family_uid_document.get('child_layer_ids', []))
    family_layer_ids = list(dict.fromkeys(parent_layer_ids + child_layer_ids))
    family_layer_document_map = {layer_id: get_family_layer_document(layer_id) for layer_id in family_layer_ids}
    timeline_event_list = old_timeline_document.get('event_list', []) if isinstance(old_timeline_document.get('event_list'), list) else []
    event_id_list = []
    for item in timeline_event_list:
        if isinstance(item, dict):
            event_id = str(item.get('event_id', '')).strip()
            if event_id and event_id not in event_id_list:
                event_id_list.append(event_id)
    career_events_collection = db_operator.get_collection('career_events')
    career_event_document_map = {}
    if career_events_collection is not None and event_id_list:
        for item in career_events_collection.find({'event_id': {'$in': event_id_list}}):
            if isinstance(item, dict):
                career_event_document_map[str(item.get('event_id', '')).strip()] = db_operator._sanitize_document(item)
    user_auth_collection = db_operator.get_collection('user_auth')
    user_profile_collection = db_operator.get_collection('user_profile')
    tmp_user_profile_collection = db_operator.get_collection('tmp_user_profile')
    user_storage_quota_collection = db_operator.get_collection('user_storage_quota')
    family_uid_collation_collection = db_operator.get_collection('family_uid_collation_layer')
    family_layer_collection = db_operator.get_collection('family_layer')
    career_timeline_collection = db_operator.get_collection('career_timeline')
    upload_files_collection = db_operator.get_collection('upload_files')
    if user_auth_collection is None or user_profile_collection is None or tmp_user_profile_collection is None or user_storage_quota_collection is None or family_uid_collation_collection is None or family_layer_collection is None or career_timeline_collection is None or upload_files_collection is None or career_events_collection is None or db_operator.client is None:
        return build_api_response(500, '数据库连接不可用')
    now_text = format_time_text()
    new_family_uid_document = {
        'uid': new_uid,
        'parent_layer_ids': parent_layer_ids,
        'child_layer_ids': child_layer_ids,
        'privacy_setting': normalize_family_privacy_setting(old_family_uid_document.get('privacy_setting', {}))
    }
    new_timeline_document = {'uid': new_uid, 'event_list': timeline_event_list}
    try:
        with db_operator.client.start_session() as session:
            with session.start_transaction():
                user_auth_collection.insert_one(dict(auth_document), session=session)
                user_profile_collection.insert_one(dict(profile_document), session=session)
                user_storage_quota_collection.update_one({'uid': new_uid}, {'$set': quota_document}, upsert=True, session=session)
                family_uid_collation_collection.update_one({'uid': new_uid}, {'$set': new_family_uid_document}, upsert=True, session=session)
                for layer_id, layer_document in family_layer_document_map.items():
                    if not layer_document:
                        continue
                    next_layer = replace_uid_in_family_layer_document(layer_document, target_uid, new_uid)
                    family_layer_collection.update_one({'layer_id': layer_id}, {
                        '$set': {
                            'parent_uids_list': next_layer['parent_uids_list'],
                            'child_uids_list': next_layer['child_uids_list']
                        },
                        '$unset': {'man_uid': '', 'woman_uid': '', 'child_uids': '', 'child_index': ''}
                    }, upsert=False, session=session)
                career_timeline_collection.update_one({'uid': new_uid}, {'$set': new_timeline_document}, upsert=True, session=session)
                for event_id, event_document in career_event_document_map.items():
                    next_share_uids = replace_uid_in_unique_list(event_document.get('share_uids', []), target_uid, new_uid)
                    next_invite_uids = replace_uid_in_unique_list(event_document.get('invite_uids', []), target_uid, new_uid)
                    next_update_data = {'share_uids': next_share_uids, 'invite_uids': next_invite_uids}
                    if str(event_document.get('of_uid', '')).strip() == target_uid:
                        next_update_data['of_uid'] = new_uid
                    if str(event_document.get('uid', '')).strip() == target_uid:
                        next_update_data['uid'] = new_uid
                    career_events_collection.update_one({'event_id': event_id}, {'$set': next_update_data}, upsert=False, session=session)
                upload_files_collection.update_many({'of_uid': target_uid}, {'$set': {'of_uid': new_uid, 'target_type': 'user_profile', 'updated_at': now_text}}, session=session)
                tmp_user_profile_collection.delete_one({'uid': target_uid}, session=session)
                family_uid_collation_collection.delete_one({'uid': target_uid}, session=session)
                career_timeline_collection.delete_one({'uid': target_uid}, session=session)
    except Exception as error:
        logger.exception('邀请注册替换临时用户失败')
        return build_api_response(500, f'邀请注册失败: {error}')

    safe_invite_code = str(request_data.get('invite_code', '')).strip()
    if safe_invite_code:
        grant_result = grant_invite_quota(safe_invite_code, new_uid)
        if not grant_result['success']:
            logger.warning('邀请注册-邀请配额发放失败(不影响注册) | new_uid=%s | invite_code=%s | reason=%s', new_uid, safe_invite_code, grant_result.get('message', ''))

    return build_login_response(new_uid, client_platform=normalize_client_platform(request_data.get('client_platform', request_data.get('platform', ''))))


def get_toutiao_session(code: str, anonymous_code: str = '') -> Dict[str, Any]:
    if not DY_APPID or not DY_APPSECRET:
        return {'success': False, 'data': {}, 'message': '抖音登录环境变量未配置'}
    login_code = str(code or '').strip()
    login_anonymous_code = str(anonymous_code or '').strip()
    if not login_code and not login_anonymous_code:
        return {'success': False, 'data': {}, 'message': '缺少抖音登录凭证'}
    request_body = {'appid': DY_APPID, 'secret': DY_APPSECRET}
    if login_code:
        request_body['code'] = login_code
    if login_anonymous_code:
        request_body['anonymous_code'] = login_anonymous_code
    try:
        response_data = requests.post('https://developer.toutiao.com/api/apps/v2/jscode2session', json=request_body, timeout=5).json()
    except Exception:
        logger.exception('抖音登录请求失败')
        return {'success': False, 'data': {}, 'message': '抖音登录请求失败'}
    data = response_data.get('data', response_data)
    error_code = response_data.get('err_no') or response_data.get('error') or data.get('error')
    if error_code:
        return {'success': False, 'data': {}, 'message': '抖音获取用户标识失败'}
    openid = str(data.get('openid') or data.get('open_id') or '').strip()
    if not openid:
        return {'success': False, 'data': {}, 'message': '抖音返回 openid 失败'}
    return {'success': True, 'data': {'openid': openid, 'session_key': data.get('session_key', '')}, 'message': '抖音用户标识获取成功'}


# ======================== 短信验证码登录/注册 ========================

SMS_SCENE_LOGIN = 'login'
SMS_SCENE_REGISTER = 'register'
SMS_SCENE_BIND = 'bind'
SMS_SCENE_UNBIND = 'unbind'
SMS_TEMPLATE_MAP = {
    SMS_SCENE_LOGIN: ALIYUN_SMS_LOGIN_TEMPLATE_CODE,
    SMS_SCENE_REGISTER: ALIYUN_SMS_REGISTER_TEMPLATE_CODE,
    SMS_SCENE_BIND: ALIYUN_SMS_LOGIN_TEMPLATE_CODE,
    SMS_SCENE_UNBIND: ALIYUN_SMS_LOGIN_TEMPLATE_CODE,
}


def _percent_encode(value: str) -> str:
    import urllib.parse
    return urllib.parse.quote(str(value), safe='-_.~')


def _sign_aliyun_rpc(params: Dict[str, str], secret: str) -> str:
    sorted_keys = sorted(params.keys())
    canonicalized = '&'.join(f'{k}={_percent_encode(params[k])}' for k in sorted_keys)
    string_to_sign = f'GET&%2F&{_percent_encode(canonicalized)}'
    hmac_obj = hmac.new(f'{secret}&'.encode('utf-8'), string_to_sign.encode('utf-8'), hashlib.sha1)
    return base64.b64encode(hmac_obj.digest()).decode('utf-8')


def send_aliyun_sms(phone: str, template_code: str, template_param: dict) -> Dict[str, Any]:
    if not ALIBABA_CLOUD_ACCESS_KEY_ID or not ALIBABA_CLOUD_ACCESS_KEY_SECRET:
        return {'success': False, 'message': '阿里云 AccessKey 未配置'}
    if not ALIYUN_SMS_SIGN_NAME or not template_code:
        return {'success': False, 'message': '短信签名或模板未配置'}

    import urllib.parse
    nonce = str(uuid.uuid4())
    timestamp = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    params = {
        'Action': 'SendSms',
        'Format': 'JSON',
        'Version': '2017-05-25',
        'AccessKeyId': ALIBABA_CLOUD_ACCESS_KEY_ID,
        'SignatureMethod': 'HMAC-SHA1',
        'SignatureVersion': '1.0',
        'SignatureNonce': nonce,
        'Timestamp': timestamp,
        'RegionId': ALIBABA_CLOUD_REGION_ID,
        'PhoneNumbers': phone,
        'SignName': ALIYUN_SMS_SIGN_NAME,
        'TemplateCode': template_code,
        'TemplateParam': json.dumps(template_param, ensure_ascii=False),
    }
    params['Signature'] = _sign_aliyun_rpc(params, ALIBABA_CLOUD_ACCESS_KEY_SECRET)
    query_string = '&'.join(f'{k}={urllib.parse.quote(str(params[k]), safe="")}' for k in sorted(params.keys()))
    url = f'https://dysmsapi.aliyuncs.com/?{query_string}'

    try:
        resp = requests.get(url, timeout=10)
        result = resp.json()
    except Exception:
        logger.exception('阿里云短信请求失败 | phone=***%s', str(phone or '')[-4:])
        return {'success': False, 'message': '短信服务请求失败'}

    if result.get('Code') != 'OK':
        logger.error('阿里云短信发送失败 | phone=***%s | code=%s | message=%s', str(phone or '')[-4:], result.get('Code'), result.get('Message'))
        return {'success': False, 'message': result.get('Message', '短信发送失败')}
    logger.info('阿里云短信发送成功 | phone=***%s | biz_id=%s', str(phone or '')[-4:], result.get('BizId', ''))
    return {'success': True, 'message': '短信发送成功'}


def send_sms_verification_code(phone: str, scene: str) -> Dict[str, Any]:
    safe_phone = str(phone or '').strip()
    if not safe_phone or not re.match(r'^1[3-9]\d{9}$', safe_phone):
        return {'success': False, 'message': '手机号格式不正确'}

    template_code = SMS_TEMPLATE_MAP.get(scene)
    if not template_code:
        return {'success': False, 'message': '无效的验证码场景'}

    if scene == SMS_SCENE_REGISTER:
        existing = get_user_auth_by_field('phone', safe_phone)
        if existing:
            return {'success': False, 'message': '该手机号已注册，请直接登录'}

    if scene == SMS_SCENE_BIND:
        existing = get_user_auth_by_field('phone', safe_phone)
        if existing:
            return {'success': False, 'message': '该手机号已被绑定'}

    now = now_ts()
    existing_result = db_operator.find_one('sms_verification_codes', {'phone': safe_phone, 'scene': scene, 'used': False})
    existing = existing_result.get('data') if existing_result and existing_result.get('success') else None
    if existing and existing.get('expire_at', 0) > now:
        sent_at = existing.get('sent_at', 0)
        if now - sent_at < ALIYUN_SMS_RESEND_INTERVAL_SECONDS:
            return {'success': False, 'message': f'发送过于频繁，请 {ALIYUN_SMS_RESEND_INTERVAL_SECONDS - int(now - sent_at)} 秒后重试'}

    code = str(secrets.randbelow(900000) + 100000)
    expire_at = now + ALIYUN_SMS_CODE_EXPIRE_SECONDS
    send_result = send_aliyun_sms(safe_phone, template_code, {'code': code})
    if not send_result.get('success'):
        return send_result

    code_document = {
        'phone': safe_phone,
        'scene': scene,
        'code': code,
        'used': False,
        'sent_at': now,
        'expire_at': expire_at,
        'created_at': format_time_text(),
    }
    db_operator.delete_many('sms_verification_codes', {'phone': safe_phone, 'scene': scene})
    if not db_operator.insert_one('sms_verification_codes', code_document)['success']:
        return {'success': False, 'message': '验证码存储失败'}
    return {'success': True, 'message': '验证码已发送'}


MAX_SMS_VERIFY_FAIL_ATTEMPTS = 5  # 单个验证码最多允许输错次数，超限即作废


def verify_sms_code(phone: str, code: str, scene: str) -> Dict[str, Any]:
    safe_phone = str(phone or '').strip()
    safe_code = str(code or '').strip()
    if not safe_phone or not safe_code:
        return {'success': False, 'message': '手机号或验证码不能为空'}

    # 取该手机号+场景下最新一条未使用的验证码
    record_result = db_operator.find_many(
        'sms_verification_codes',
        {'phone': safe_phone, 'scene': scene, 'used': False},
        sort=[('created_at', -1)],
        limit=1,
    )
    record_list = record_result.get('data') if record_result and record_result.get('success') else []
    record = record_list[0] if record_list else None
    if not record:
        return {'success': False, 'message': '验证码不存在或已使用'}
    if record.get('expire_at', 0) < now_ts():
        return {'success': False, 'message': '验证码已过期'}

    record_id = record.get('_id')
    if str(record.get('code', '')).strip() != safe_code:
        # 输错：累计失败次数，达到上限则作废该验证码，防止 6 位码被无限枚举
        fail_count = int(record.get('fail_count', 0) or 0) + 1
        update_data = {'fail_count': fail_count}
        if fail_count >= MAX_SMS_VERIFY_FAIL_ATTEMPTS:
            update_data['used'] = True
        if record_id is not None:
            db_operator.update_one('sms_verification_codes', {'_id': record_id}, update_data, use_set=True)
        if fail_count >= MAX_SMS_VERIFY_FAIL_ATTEMPTS:
            return {'success': False, 'message': '验证码错误次数过多，已失效，请重新获取'}
        return {'success': False, 'message': '验证码不正确'}

    db_operator.update_one('sms_verification_codes', {'_id': record_id}, {'used': True}, use_set=True)
    return {'success': True, 'message': '验证码校验通过'}


def handle_phone_login(phone: str, client_platform: str = 'unknown') -> Dict[str, Any]:
    safe_phone = str(phone or '').strip()
    auth_data = get_user_auth_by_field('phone', safe_phone)
    if not auth_data:
        return build_api_response(400, '该手机号尚未注册，请先注册')
    uid = str(auth_data.get('uid', '')).strip()
    if not uid:
        return build_api_response(500, '用户认证数据缺少 uid')
    if not update_user_login_time(uid)['success']:
        return build_api_response(500, '更新用户登录时间失败')
    return build_login_response(uid, client_platform=client_platform)


def handle_phone_register(phone: str, invite_code: str = '', family_invite: str = '', client_platform: str = 'unknown') -> Dict[str, Any]:
    safe_phone = str(phone or '').strip()
    existing = get_user_auth_by_field('phone', safe_phone)
    if existing:
        return build_api_response(400, '该手机号已注册，请直接登录')

    registry_result = registry_user('phone', safe_phone, invite_code)
    if not registry_result['success']:
        return build_api_response(500, registry_result['message'])

    uid = registry_result['data']['uid']
    db_operator.update_one('user_auth', {'uid': uid}, {'phone': safe_phone}, use_set=True)
    db_operator.update_one('user_profile', {'uid': uid}, {'phone': safe_phone}, use_set=True)

    # 扫码邀请加入家庭（family_invite 为 scene 字符串，由 resolve_family_invite 统一解析+查库）
    safe_family_invite = str(family_invite or '').strip()
    if safe_family_invite:
        try:
            from modules.familytree.service import join_family_by_invite, resolve_family_invite, claim_family_invite, release_family_invite
            invite_info = resolve_family_invite(safe_family_invite) or {}
            invite_type = str(invite_info.get('invite_type', '') or 'register_join').strip()
            # 手机注册仅支持 register_join（tmp_replace 走小程序扫码 wxlogin）
            if invite_type == 'register_join' and invite_info.get('inviter_uid') and invite_info.get('family_id') and invite_info.get('family_type') and invite_info.get('relationship'):
                record_id = str(invite_info.get('record_id') or '').strip()
                # 原子抢占邀请：一个邀请码只能被一个人使用，已被抢走则跳过加入
                claim_result = claim_family_invite(record_id, uid) if record_id else {'success': True, 'message': ''}
                if not claim_result.get('success'):
                    logger.warning('扫码注册邀请已被使用，跳过加入家庭 | record_id=%s | uid=%s', record_id, uid)
                else:
                    join_result = join_family_by_invite(
                        inviter_uid=invite_info['inviter_uid'],
                        anchor_uid=str(invite_info.get('anchor_uid') or invite_info['inviter_uid']),
                        target_uid=uid,
                        family_id=invite_info['family_id'],
                        family_type=invite_info['family_type'],
                        relationship=invite_info['relationship'],
                    )
                    if not join_result.get('success') and record_id:
                        # 加入失败则释放抢占，邀请码恢复为可用
                        release_family_invite(record_id, uid)
            elif invite_type == 'tmp_replace':
                logger.warning('手机注册不支持虚拟用户替换 | uid=%s | invite=%s', uid, safe_family_invite)
        except Exception:
            logger.exception('扫码注册加入家庭失败 | uid=%s | invite=%s', uid, safe_family_invite)

    return build_login_response(uid, auto_registered=True, client_platform=client_platform)


def handle_phone_bind(uid: str, phone: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_phone = str(phone or '').strip()
    if not safe_uid or not safe_phone:
        return build_api_response(400, '参数不完整')

    existing = get_user_auth_by_field('phone', safe_phone)
    if existing and str(existing.get('uid', '')).strip() != safe_uid:
        return build_api_response(400, '该手机号已被其他用户绑定')

    db_operator.update_one('user_auth', {'uid': safe_uid}, {'phone': safe_phone}, use_set=True)
    db_operator.update_one('user_profile', {'uid': safe_uid}, {'phone': safe_phone}, use_set=True)
    logger.info('用户手机号绑定成功 | uid=%s | phone=***%s', safe_uid, str(safe_phone or '')[-4:])
    return build_api_response(200, '手机号绑定成功')


def handle_phone_unbind(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return build_api_response(400, '参数不完整')

    auth_data = get_user_auth_by_uid(safe_uid)
    current_phone = str(auth_data.get('phone', '')).strip() if auth_data else ''
    if not current_phone:
        return build_api_response(400, '该用户未绑定手机号')

    db_operator.update_one('user_auth', {'uid': safe_uid}, {'phone': ''}, use_set=True)
    db_operator.update_one('user_profile', {'uid': safe_uid}, {'phone': ''}, use_set=True)
    logger.info('用户手机号解绑成功 | uid=%s | phone=***%s', safe_uid, str(current_phone or '')[-4:])
    return build_api_response(200, '手机号解绑成功')


def sync_user_storage_with_oss(uid: str) -> Dict[str, Any]:
    """校验并同步用户存储空间：对比 upload_files 与 OSS 实际文件，修复不一致，重新审核待审文件，更新配额。"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识', 'data': {}}

    # 1. 拉取用户所有 upload_files 记录
    upload_files_result = db_operator.find_many('upload_files', query={'uid': safe_uid}, limit=0)
    if not upload_files_result.get('success'):
        return {'success': False, 'message': '查询上传记录失败', 'data': {}}

    upload_file_list = upload_files_result.get('data') or []
    upload_files_map = {}
    for item in upload_file_list:
        object_key = str(item.get('object_key', '')).strip()
        if object_key:
            upload_files_map[object_key] = item

    # 2. 列出 OSS 上该用户目录下的所有文件
    oss_prefix = f'{safe_uid}/'
    oss_result = list_oss_objects(oss_prefix, max_keys=1000)
    if not oss_result.get('success'):
        return {'success': False, 'message': f'列举 OSS 文件失败: {oss_result.get("message", "")}', 'data': {}}

    oss_object_keys = set(oss_result.get('data', {}).get('object_key_list', []))

    # 3. 对比两者
    updated_count = 0
    reaudit_ids = []
    orphan_files = []
    total_calculated_bytes = 0

    for object_key, upload_file in upload_files_map.items():
        if object_key in oss_object_keys:
            audit_status = resolve_upload_file_audit_status(upload_file)
            usage_status = resolve_upload_file_usage_status(upload_file)

            # P0：OSS 存在、但 pending 超期的上传都视为孤儿。
            #   - audit_status=pending + 7 分钟（签名过期）→ 用户拿了签名但 confirm 没调成功
            #   - usage_status=pending + 3 天 → confirm 调了、审核也过了，但业务引用没建上
            #     （典型场景：生涯事件编辑页放弃保存、雕刻中途退出等，文件永远卡在"待使用"）
            #   两种都走 cleanup_upload_files_and_release_quota，OSS 删 → DB 删 → 配额回收。
            created_at = parse_time_text_to_ts(upload_file.get('created_at', ''))
            file_age_seconds = (now_ts() - created_at) if created_at > 0 else 0
            AUDIT_PENDING_MAX_AGE = OSS_UPLOAD_EXPIRE_SECONDS + 120   # 7 分钟（签名过期缓冲）
            USAGE_PENDING_MAX_AGE = 3 * 24 * 3600                     # 3 天（给用户足够时间绑定业务）
            is_audit_expired = MEDIA_AUDIT_ENABLE and audit_status == 'pending' and 0 < file_age_seconds > AUDIT_PENDING_MAX_AGE
            # usage 超期：审核已过（非 pending）且 usage 还 pending，给 3 天缓冲
            is_usage_expired = (
                usage_status == 'pending'
                and audit_status != 'pending'
                and 0 < file_age_seconds > USAGE_PENDING_MAX_AGE
            )
            if is_audit_expired or is_usage_expired:
                orphan_files.append(upload_file)
                continue

            # OSS 存在、且不属于 pending 超期 → 累加 file_size、检查重审
            db_file_size = int(upload_file.get('file_size', 0) or 0)
            total_calculated_bytes += db_file_size

            file_url = str(upload_file.get('url', '')).strip()
            if MEDIA_AUDIT_ENABLE and audit_status == 'pending' and usage_status == 'active' and file_url:
                reaudit_ids.append(str(upload_file.get('upload_file_id', '')).strip())
        else:
            # OSS 中不存在，标记为孤儿文件
            orphan_files.append(upload_file)

    # 4. 删除 OSS 侧孤儿文件（OSS 上有但 upload_files 中没有的记录）
    oss_orphan_keys = [key for key in oss_object_keys if key not in upload_files_map]
    oss_orphan_deleted = 0
    for orphan_key in oss_orphan_keys:
        delete_result = delete_oss_object(orphan_key)
        if delete_result.get('success'):
            oss_orphan_deleted += 1
            logger.info('存储空间校验删除 OSS 孤儿文件 | uid=%s | object_key=%s', safe_uid, orphan_key)
        else:
            logger.warning('存储空间校验删除 OSS 孤儿文件失败 | uid=%s | object_key=%s | message=%s', safe_uid, orphan_key, delete_result.get('message', ''))

    # 5. 删除 upload_files 中 OSS 不存在的记录（回收配额）
    deleted_count = 0
    released_bytes = 0
    if orphan_files:
        cleanup_result = cleanup_upload_files_and_release_quota(orphan_files, '存储空间校验清理')
        if cleanup_result.get('success'):
            deleted_count = cleanup_result.get('data', {}).get('deleted_count', 0)
            released_bytes = cleanup_result.get('data', {}).get('released_bytes', 0)
            logger.info(
                '存储空间校验清理完成 | uid=%s | deleted=%s | released_bytes=%s',
                safe_uid, deleted_count, released_bytes,
            )
        else:
            logger.warning(
                '存储空间校验清理部分失败 | uid=%s | message=%s',
                safe_uid, cleanup_result.get('message', ''),
            )

    # 5. 重新提交审核任务
    reaudit_count = len(reaudit_ids)
    if reaudit_count > 0:
        start_media_audit_jobs(reaudit_ids, '存储空间校验重审')
        logger.info('存储空间校验重审已提交 | uid=%s | count=%s', safe_uid, reaudit_count)

    # 6. 重新计算有效文件总大小并更新配额
    # orphan_files（OSS 不存在 + pending 超期）已在 cleanup_upload_files_and_release_quota 里
    # 走了 OSS 删 → DB 删 → 配额回收的完整事务，这里只需把 used_bytes 设置为剩余有效文件大小。
    # P1：排除 pending 状态——pending 只代表"签名拿到了但还没 confirm/审核完"，
    # 不是已被业务实际占用的空间；真正消耗配额的是 usage_status=active 且已确认的文件。
    collection = db_operator.get_collection('upload_files')
    if collection is not None:
        pipeline = [
            {
                '$match': {
                    'uid': safe_uid,
                    'status': {'$nin': ['invalid', 'pending']},
                    'audit_status': {'$nin': ['invalid', 'pending']},
                    'usage_status': {'$nin': ['invalid', 'orphan', 'pending']},
                }
            },
            {'$group': {'_id': None, 'total_size': {'$sum': {'$ifNull': ['$file_size', 0]}}}},
        ]
        agg_result = list(collection.aggregate(pipeline))
        actual_used_bytes = int(agg_result[0]['total_size']) if agg_result else 0
    else:
        actual_used_bytes = total_calculated_bytes

    quota_update_result = db_operator.update_one(
        'user_storage_quota',
        {'uid': safe_uid},
        {'used_bytes': actual_used_bytes},
        upsert=False,
        use_set=True,
    )
    if not quota_update_result.get('success'):
        logger.warning('存储空间校验更新配额失败 | uid=%s', safe_uid)

    # 7. 获取更新后的配额信息
    quota_document = get_storage_quota(safe_uid)
    quota_response = build_storage_quota_quota_response(quota_document, safe_uid)

    # 8. 发送系统消息给用户
    try:
        message_document = build_storage_sync_message(
            uid=safe_uid,
            upload_files_total=len(upload_file_list),
            oss_files_total=len(oss_object_keys),
            db_orphan_deleted=deleted_count,
            oss_orphan_deleted=oss_orphan_deleted,
            released_bytes=released_bytes,
            reaudit_submitted=reaudit_count,
            actual_used_bytes=actual_used_bytes,
            quota_info=quota_response,
        )
        db_operator.insert_one('messages', message_document)
        logger.info('存储空间校验系统消息已发送 | uid=%s', safe_uid)
    except Exception:
        logger.exception('存储空间校验系统消息发送失败 | uid=%s', safe_uid)

    return {
        'success': True,
        'message': '存储空间校验完成',
        'data': {
            'upload_files_total': len(upload_file_list),
            'oss_files_total': len(oss_object_keys),
            'db_orphan_deleted': deleted_count,
            'oss_orphan_deleted': oss_orphan_deleted,
            'released_bytes': released_bytes,
            'reaudit_submitted': reaudit_count,
            'actual_used_bytes': actual_used_bytes,
            'quota_info': quota_response,
        },
    }


# 存储空间校验消息构建已迁移至 modules.message.builders.storage
# build_storage_sync_message 通过顶部 import 引入



