"""抖音小程序担保支付：下单、客户端参数和回调验签。"""
import hashlib
import json
from typing import Any, Dict

import requests

from config import DY_APPID, DY_PAY_NOTIFY_URL, DY_PAY_SALT, DY_PAY_TOKEN
from utils.logging_utils import get_logger

logger = get_logger('DOUYIN_PAY')

CREATE_ORDER_URL = 'https://developer.toutiao.com/api/apps/ecpay/v1/create_order'
SIGN_EXCLUDED_FIELDS = {'app_id', 'sign', 'thirdparty_id', 'prod_id'}


def _normalize_sign_value(value: Any) -> str:
    if value is None:
        return ''
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':')).strip()
    return str(value).strip()


def build_douyin_pay_sign(params: Dict[str, Any]) -> str:
    """按抖音担保支付规则生成请求签名。"""
    values = []
    for key, value in params.items():
        if key in SIGN_EXCLUDED_FIELDS:
            continue
        normalized = _normalize_sign_value(value)
        if not normalized or normalized.lower() == 'null':
            continue
        values.append(normalized)
    values.append(DY_PAY_SALT)
    sign_text = '&'.join(sorted(values))
    sign = hashlib.md5(sign_text.encode('utf-8')).hexdigest()
    logger.info(
        '抖音支付请求签名 | fields=%s | sign=%s',
        sorted(key for key in params if key not in SIGN_EXCLUDED_FIELDS),
        sign,
    )
    return sign


def create_douyin_pay_order(
    out_order_no: str,
    total_amount_fen: int,
    description: str,
    valid_time: int = 3600,
) -> Dict[str, Any]:
    """创建抖音担保支付订单，返回 order_id 和 order_token。"""
    if not DY_APPID or not DY_PAY_SALT or not DY_PAY_NOTIFY_URL:
        return {'success': False, 'message': '抖音支付环境变量未完整配置'}

    body_data = {
        'app_id': DY_APPID,
        'out_order_no': str(out_order_no or '').strip(),
        'total_amount': int(total_amount_fen or 0),
        'subject': str(description or '').strip(),
        'body': str(description or '').strip(),
        'valid_time': int(valid_time or 3600),
        'notify_url': DY_PAY_NOTIFY_URL,
    }
    body_data['sign'] = build_douyin_pay_sign(body_data)

    try:
        response = requests.post(
            CREATE_ORDER_URL,
            json=body_data,
            headers={'Content-Type': 'application/json'},
            timeout=10,
        )
        response_text = response.text or ''
        response_data = response.json() if response_text.strip() else {}
    except Exception as error:
        logger.exception('抖音支付下单请求异常 | out_order_no=%s', out_order_no)
        return {'success': False, 'message': f'抖音支付下单请求异常: {error}'}

    logger.info(
        '抖音支付下单返回 | status=%s | out_order_no=%s | response=%s',
        response.status_code,
        out_order_no,
        json.dumps(response_data, ensure_ascii=False, default=str),
    )
    err_no = int(response_data.get('err_no', 0) or 0)
    if response.status_code != 200 or err_no != 0:
        err_tips = str(response_data.get('err_tips', '') or response_data.get('message', '')).strip()
        return {
            'success': False,
            'message': err_tips or f'抖音支付下单失败: HTTP {response.status_code}',
            'data': {'response': response_data},
        }

    data = response_data.get('data') if isinstance(response_data.get('data'), dict) else {}
    order_id = str(data.get('order_id', '') or '').strip()
    order_token = str(data.get('order_token', '') or '').strip()
    if not order_id or not order_token:
        return {'success': False, 'message': '抖音支付未返回完整的支付参数', 'data': {'response': response_data}}
    return {
        'success': True,
        'message': '下单成功',
        'data': {
            'order_id': order_id,
            'order_token': order_token,
            'out_order_no': out_order_no,
        },
    }


def build_douyin_pay_client_params(order_id: str, order_token: str) -> Dict[str, Any]:
    return {
        'order_id': str(order_id or '').strip(),
        'order_token': str(order_token or '').strip(),
        'service': 5,
    }


def verify_douyin_pay_callback(body_text: str) -> Dict[str, Any]:
    """校验抖音支付回调，并解析 msg 中的订单数据。"""
    try:
        callback_data = json.loads(body_text or '{}')
    except Exception:
        return {'success': False, 'message': '回调数据 JSON 解析失败'}

    signature = str(callback_data.get('msg_signature', '') or callback_data.get('signature', '')).strip()
    timestamp = str(callback_data.get('timestamp', '') or '').strip()
    nonce = str(callback_data.get('nonce', '') or '').strip()
    msg = str(callback_data.get('msg', '') or '').strip()
    if not signature or not timestamp or not nonce or not msg:
        return {'success': False, 'message': '抖音支付回调参数不完整'}

    sign_text = ''.join(sorted([DY_PAY_TOKEN, timestamp, nonce, msg]))
    expected_signature = hashlib.sha1(sign_text.encode('utf-8')).hexdigest()
    if signature.lower() != expected_signature.lower():
        logger.warning(
            '抖音支付回调签名校验失败 | expected=%s | received=%s',
            expected_signature,
            signature,
        )
        return {'success': False, 'message': '抖音支付回调签名校验失败'}

    try:
        order_data = json.loads(msg)
    except Exception:
        return {'success': False, 'message': '抖音支付回调 msg 解析失败'}
    if not isinstance(order_data, dict):
        return {'success': False, 'message': '抖音支付回调订单数据格式错误'}
    return {'success': True, 'data': order_data, 'callback': callback_data}
