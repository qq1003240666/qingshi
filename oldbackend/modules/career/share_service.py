"""生涯分享服务：CRUD + 密码 + 公开查询 + 二维码"""
import random
import string

from shared.response import build_api_response
from shared.time_utils import now_ts
from shared.uid_utils import generate_uid
from shared.user_lookup import get_userinfo_by_uid
from shared.wechat_openapi import generate_wechat_unlimited_qrcode
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('SHARE')


def generate_share_qrcode(share_id: str, password: str) -> dict:
    """生成微信小程序码，scene 编码 share_id 和 password"""
    scene = f's={share_id}_{password}'
    result = generate_wechat_unlimited_qrcode(
        scene=scene,
        page='pages/career/shareView',
        width=430,
        is_hyaline=True,
        check_path=False,
        timeout=15,
    )
    if not result.get('success'):
        return build_api_response(500, result.get('message') or '二维码生成失败', result.get('data', {}))
    return build_api_response(200, '二维码生成成功', {
        'qrcode_base64': result.get('data', {}).get('qr_code_base64', '')
    })


def generate_share_password(length=6):
    """生成6位随机数字密码"""
    return ''.join(random.choices(string.digits, k=length))


def create_share(uid: str, title: str, event_ids: list) -> dict:
    """创建分享"""
    if not event_ids or len(event_ids) == 0:
        return build_api_response(400, '请至少选择一个事件')

    share_id = generate_uid('share_')
    password = generate_share_password()
    now = now_ts()

    doc = {
        'share_id': share_id,
        'uid': uid,
        'title': title or '未命名分享',
        'password': password,
        'event_ids': event_ids,
        'status': 'active',
        'view_count': 0,
        'qrcode_base64': '',
        'created_at': now,
        'updated_at': now,
    }
    result = db_operator.insert_one('share_career', doc)
    if not result or not result.get('success'):
        return build_api_response(500, '分享创建失败，请稍后重试')
    return build_api_response(200, '分享创建成功', {
        'share_id': share_id,
        'password': password,
    })


def get_share_list(uid: str) -> dict:
    """获取用户的分享列表"""
    result = db_operator.find_many(
        'share_career',
        {'uid': uid},
        sort=[('created_at', -1)]
    )
    shares = result.get('data', []) if result.get('success') else []
    return build_api_response(200, '查询成功', {'share_list': shares})


def delete_share(uid: str, share_id: str) -> dict:
    """删除分享（硬删除）"""
    result = db_operator.delete_one(
        'share_career',
        {'share_id': share_id, 'uid': uid}
    )
    if not result.get('success'):
        return build_api_response(404, '分享不存在或无权操作')
    return build_api_response(200, '分享已删除')


def update_share(uid: str, share_id: str, title: str = None, event_ids: list = None) -> dict:
    """修改分享"""
    update = {'updated_at': now_ts()}
    if title is not None:
        update['title'] = title
    if event_ids is not None:
        update['event_ids'] = event_ids

    result = db_operator.update_one(
        'share_career',
        {'share_id': share_id, 'uid': uid},
        update,
        use_set=True
    )
    if not result.get('success') or result.get('data', {}).get('matched_count', 0) == 0:
        return build_api_response(404, '分享不存在或无权操作')
    return build_api_response(200, '分享已更新')


def get_shared_career(share_id: str, password: str = '') -> dict:
    """公开接口：根据 share_id 获取分享内容（无需登录）"""
    share_result = db_operator.find_one(
        'share_career',
        {'share_id': share_id}
    )
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return build_api_response(404, '分享不存在或已删除')

    # 验证密码
    if share.get('password') and share['password'] != password:
        return build_api_response(403, '密码错误')

    # 增加浏览次数
    db_operator.update_one(
        'share_career',
        {'share_id': share_id},
        {'view_count': (share.get('view_count', 0) + 1)},
        use_set=True
    )

    # 获取用户信息（脱敏）
    userinfo = get_userinfo_by_uid(share['uid']) or {}
    user_summary = {
        'nickname': userinfo.get('nickname', ''),
        'avatar': userinfo.get('avatar', ''),
        'birthday': userinfo.get('birthday', ''),
        'deathday': userinfo.get('deathday', ''),
        'gender': userinfo.get('gender', 0),
        'bio': userinfo.get('bio', ''),
        'label': [str(item or '').strip() for item in (userinfo.get('label') or []) if str(item or '').strip()],
    }

    # 获取事件列表
    events_result = db_operator.find_many(
        'career_events',
        {'event_id': {'$in': share.get('event_ids', [])}}
    )
    events = events_result.get('data', []) if events_result.get('success') else []

    return build_api_response(200, '查询成功', {
        'share_info': {
            'share_id': share.get('share_id', ''),
            'title': share.get('title', ''),
            'view_count': share.get('view_count', 0) + 1,
            'created_at': share.get('created_at', ''),
        },
        'user_info': user_summary,
        'events': events,
    })
