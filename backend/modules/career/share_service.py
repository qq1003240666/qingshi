"""生涯分享服务：CRUD + 公开查询"""
from shared.response import build_api_response
from shared.time_utils import now_ts
from shared.uid_utils import generate_share_id
from shared.wechat_openapi import generate_platform_qrcode
from modules.career.service import can_manage_career_target, get_career_timeline_document
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

logger = get_logger('SHARE')


def generate_share_qrcode(share_id: str, client_platform: str = 'mp-weixin') -> dict:
    """生成分享小程序码（根据平台生成微信/抖音二维码）"""
    result = generate_platform_qrcode(
        client_platform=client_platform,
        scene=share_id,
        page='pages/career/shareView',
        width=430,
        is_hyaline=True,
        check_path=False,
        timeout=15,
    )
    if not result.get('success'):
        return build_api_response(500, '二维码生成失败', {})
    return build_api_response(200, '二维码生成成功', {
        'qrcode_base64': result.get('data', {}).get('qr_code_base64', ''),
        'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
        'h5_share_url': result.get('data', {}).get('h5_share_url', '')
    })


def create_share(uid: str, title: str, event_ids: list, hide_age: bool = False, time_range: dict = None) -> dict:
    """创建分享"""
    if not event_ids or len(event_ids) == 0:
        return build_api_response(400, '请至少选择一个事件')

    share_id = generate_share_id()
    now = now_ts()

    doc = {
        'share_id': share_id,
        'uid': uid,
        'title': title or '未命名分享',
        'event_ids': event_ids,
        'hide_age': hide_age,
        'time_range': time_range or {},
        # 默认分享：由用户在「已有分享」里手动设为默认，供陌生人/好友搜索时查看
        'is_default': False,
        'created_at': now,
        'updated_at': now,
    }
    result = db_operator.insert_one('share_career', doc)
    if not result or not result.get('success'):
        return build_api_response(500, '分享创建失败，请稍后重试')
    return build_api_response(200, '分享创建成功', {
        'share_id': share_id,
    })


def get_share_list(uid: str) -> dict:
    """获取用户的分享列表"""
    result = db_operator.find_many(
        'share_career',
        {'uid': uid},
        sort=[('is_default', -1), ('created_at', -1)]
    )
    shares = result.get('data', []) if result.get('success') else []
    return build_api_response(200, '查询成功', {'share_list': shares})


def get_user_default_share(owner_uid: str) -> dict:
    """取用户当前设置的默认分享（没有则返回空文档）"""
    safe_uid = str(owner_uid or '').strip()
    if not safe_uid:
        return {}
    result = db_operator.find_many(
        'share_career',
        {'uid': safe_uid, 'is_default': True},
        sort=[('updated_at', -1)],
        limit=1,
    )
    shares = result.get('data', []) if result.get('success') else []
    return shares[0] if shares else {}


def set_default_share(uid: str, share_id: str, is_default: bool = True) -> dict:
    """设置/取消默认分享：同一归属用户只允许一条默认分享"""
    share_result = db_operator.find_one('share_career', {'share_id': share_id})
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return build_api_response(404, '分享不存在或无权操作')
    owner_uid = str(share.get('uid', '')).strip()
    if not can_operate_share(uid, owner_uid):
        return build_api_response(400, '无权操作此分享')

    now = now_ts()
    next_is_default = bool(is_default)
    if next_is_default:
        # 先把该归属用户的其他默认分享取消，保证全局唯一
        collection = db_operator.get_collection('share_career')
        if collection is not None:
            collection.update_many(
                {'uid': owner_uid, 'is_default': True},
                {'$set': {'is_default': False, 'updated_at': now}},
            )
    result = db_operator.update_one(
        'share_career',
        {'share_id': share_id, 'uid': owner_uid},
        {'is_default': next_is_default, 'updated_at': now},
        use_set=True,
    )
    if not result.get('success') or result.get('data', {}).get('matched_count', 0) == 0:
        return build_api_response(404, '分享不存在或无权操作')
    return build_api_response(200, '已设为默认分享' if next_is_default else '已取消默认分享', {
        'share_id': share_id,
        'is_default': next_is_default,
    })


def can_operate_share(operator_uid: str, owner_uid: str) -> bool:
    """判断操作者是否有权管理归属 owner_uid 的分享（按 uid 前缀区分档案集合，与创建分享鉴权保持一致）"""
    return can_manage_career_target(operator_uid, owner_uid)


def delete_share(uid: str, share_id: str) -> dict:
    """删除分享（硬删除）：先按 share_id 取出归属 uid，校验权限后再按文档归属删除"""
    share_result = db_operator.find_one('share_career', {'share_id': share_id})
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return build_api_response(404, '分享不存在或无权操作')
    if not can_operate_share(uid, share.get('uid')):
        return build_api_response(400, '无权操作此分享')

    result = db_operator.delete_one(
        'share_career',
        {'share_id': share_id, 'uid': share.get('uid')}
    )
    if not result.get('success') or result.get('data', {}).get('deleted_count', 0) == 0:
        return build_api_response(404, '分享不存在或无权操作')
    return build_api_response(200, '分享已删除')


def update_share(uid: str, share_id: str, title: str = None, event_ids: list = None, hide_age: bool = None, time_range: dict = None) -> dict:
    """修改分享：先按 share_id 取出归属 uid，校验权限后再按文档归属更新"""
    share_result = db_operator.find_one('share_career', {'share_id': share_id})
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return build_api_response(404, '分享不存在或无权操作')
    if not can_operate_share(uid, share.get('uid')):
        return build_api_response(400, '无权操作此分享')

    update = {'updated_at': now_ts()}
    if title is not None:
        update['title'] = title
    if event_ids is not None:
        update['event_ids'] = event_ids
    if hide_age is not None:
        update['hide_age'] = bool(hide_age)
    if time_range is not None:
        update['time_range'] = time_range

    result = db_operator.update_one(
        'share_career',
        {'share_id': share_id, 'uid': share.get('uid')},
        update,
        use_set=True
    )
    if not result.get('success') or result.get('data', {}).get('matched_count', 0) == 0:
        return build_api_response(404, '分享不存在或无权操作')
    return build_api_response(200, '分享已更新')


def get_shared_career(share_id: str, event_id: str = '') -> dict:
    """公开接口：根据 share_id 获取分享内容（无需登录）"""
    share_result = db_operator.find_one(
        'share_career',
        {'share_id': share_id}
    )
    share = share_result.get('data', {}) if share_result.get('success') else {}
    if not share:
        return build_api_response(404, '分享不存在或已删除')

    # 分享只展示仍在归属时间轴上的事件，退出共同经历后旧分享也同步失效。
    owner = str(share.get('uid') or '').strip()
    if not owner:
        return build_api_response(404, '分享不存在或已删除')
    kind = 'organization' if owner.startswith('org_') else 'user'
    timeline = get_career_timeline_document(owner, kind, owner)
    linked = {item.get('event_id') for item in timeline.get('event_list', []) if isinstance(item, dict)}
    allowed = [key for key in (share.get('event_ids') or []) if isinstance(key, str) and key in linked]
    if event_id:
        if event_id not in allowed:
            return build_api_response(404, '事件不存在或已移出分享')
        allowed = [event_id]
    events_result = db_operator.find_many('career_events', {'event_id': {'$in': allowed}})
    if not events_result.get('success'):
        return build_api_response(500, '查询分享事件失败')
    events = events_result.get('data') or []
    if event_id and not events:
        return build_api_response(404, '事件不存在或已移出分享')

    return build_api_response(200, '查询成功', {
        'share_info': {
            'share_id': share.get('share_id', ''),
            'uid': share.get('uid', ''),
            'title': share.get('title', ''),
            'hide_age': share.get('hide_age', False),
            'time_range': share.get('time_range', {}),
            'created_at': share.get('created_at', ''),
        },
        'events': events,
    })
