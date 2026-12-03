"""手机扫码上传 —— 业务层。

流程：
  桌面 start 建会话（临时桶 uid/创建时间/ 目录）
  → 手机扫码，/sign 拿临时桶签名直传，/complete 登记文件与拍摄时间
  → 手机或电脑标记 completed
  → 桌面下载到本地，走标准上传写正式桶（配额与校验都在那一步）
  → /imported 标记 done 并删除整个临时目录

临时桶与正式桶隔离：这里只做暂存，不写 upload_files、不占用户配额；
会话过期由 Mongo TTL + 桶生命周期（建议 24h）兜底。
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from config import (
    H5_WEB_BASE_URL,
    OSS_ACCESS_KEY_ID,
    OSS_ACCESS_KEY_SECRET,
    OSS_ENDPOINT,
    OSS_REGION,
    OSS_STAGING_BUCKET,
    PHONE_UPLOAD_MAX_FILE_SIZE,
    PHONE_UPLOAD_MAX_FILES,
    PHONE_UPLOAD_MAX_TOTAL_BYTES,
    PHONE_UPLOAD_PAGE_URL,
    PHONE_UPLOAD_SESSION_TTL_SECONDS,
)
from shared.response import build_api_response
from shared.time_utils import format_time_text
from shared.user_lookup import get_userinfo_by_uid
from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator

logger = get_logger('PHONE_UPLOAD')

# V2：改名
SESSIONS = 'import_sessions'
FILES = 'import_files'
# V2 状态机：waiting → prepared → confirmed → committing → done
ACTIVE_STATUSES = ('waiting', 'prepared', 'uploading')
# V3.1：HEIC/HEIF 全链路拒绝（苹果原图格式，后端和插件都不转换）。
# 手机端会提示用户先导出/设置成 JPG，再上传。
STAGING_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp', 'gif'}


def _now_text() -> str:
    return format_time_text()


def _endpoint_host() -> str:
    return OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')


def staging_host() -> str:
    return f'https://{OSS_STAGING_BUCKET}.{_endpoint_host()}'


def staging_ready() -> bool:
    return bool(OSS_STAGING_BUCKET and OSS_ACCESS_KEY_ID and OSS_ACCESS_KEY_SECRET and OSS_ENDPOINT)


def _hmac_sha1_b64(text: str) -> str:
    digest = hmac.new(OSS_ACCESS_KEY_SECRET.encode(), text.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def oss_region() -> str:
    """V4 签名需要的 region；未显式配置时从 endpoint 推导。"""
    if OSS_REGION:
        return OSS_REGION
    head = _endpoint_host().split('.')[0]
    region = head[4:] if head.startswith('oss-') else head
    if region.endswith('-internal'):
        region = region[:-len('-internal')]
    return region


_STAGING_BUCKET_CACHE: Dict[str, Any] = {}


def _staging_bucket():
    """临时桶客户端。新桶默认只允许 V4 签名，所以显式使用 AuthV4。"""
    bucket = _STAGING_BUCKET_CACHE.get('bucket')
    if bucket is not None:
        return bucket
    import oss2
    endpoint = OSS_ENDPOINT if OSS_ENDPOINT.startswith(('http://', 'https://')) else f'https://{OSS_ENDPOINT}'
    auth = oss2.AuthV4(OSS_ACCESS_KEY_ID, OSS_ACCESS_KEY_SECRET)
    bucket = oss2.Bucket(auth, endpoint, OSS_STAGING_BUCKET, region=oss_region())
    _STAGING_BUCKET_CACHE['bucket'] = bucket
    return bucket


def build_upload_signature(object_key: str, expire_ts: int,
                           max_size: int = PHONE_UPLOAD_MAX_FILE_SIZE) -> Dict[str, Any]:
    """手机直传临时桶用的 POST policy（key 必须落在会话目录内）。"""
    prefix = object_key.rsplit('/', 1)[0] + '/'
    expiration = datetime.utcfromtimestamp(expire_ts).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    policy = {
        'expiration': expiration,
        'conditions': [
            ['content-length-range', 0, int(max_size)],
            {'bucket': OSS_STAGING_BUCKET},
            ['starts-with', '$key', prefix],
            {'success_action_status': '200'},
        ],
    }
    policy_text = json.dumps(policy, separators=(',', ':'))
    policy_b64 = base64.b64encode(policy_text.encode()).decode()
    signature = _hmac_sha1_b64(policy_b64)
    return {
        'host': staging_host(),
        'bucket': OSS_STAGING_BUCKET,
        'access_key_id': OSS_ACCESS_KEY_ID,
        'policy': policy_b64,
        'signature': signature,
        'key': object_key,
        'success_action_status': '200',
        'expire_at': int(expire_ts),
    }


def build_signed_get_url(object_key: str, expire_seconds: int = 600) -> str:
    try:
        return _staging_bucket().sign_url('GET', object_key, int(expire_seconds))
    except Exception:
        logger.exception('生成签名预览地址失败 | key=%s', object_key)
        return ''


def list_staging_objects(prefix: str) -> List[Dict[str, Any]]:
    """列出临时目录下全部对象（分页，避免超过 1000 张时漏文件）。"""
    bucket = None
    try:
        bucket = _staging_bucket()
    except Exception:
        logger.exception('连接临时目录失败 | prefix=%s', prefix)
        return []

    objects: List[Dict[str, Any]] = []
    marker = ''
    while True:
        try:
            result = bucket.list_objects(prefix=prefix, max_keys=1000, marker=marker)
        except Exception:
            logger.exception('列临时目录失败 | prefix=%s', prefix)
            break
        for item in result.object_list:
            objects.append({
                'key': item.key,
                'size': int(item.size or 0),
                'last_modified': item.last_modified or '',
                'etag': item.etag or '',
            })
        if not getattr(result, 'is_truncated', False):
            break
        marker = getattr(result, 'next_marker', '') or (objects[-1]['key'] if objects else '')
        if not marker:
            break
    return objects


def delete_staging_object(object_key: str) -> bool:
    try:
        _staging_bucket().delete_object(object_key)
        return True
    except Exception:
        logger.exception('删除临时文件异常 | key=%s', object_key)
        return False


def purge_staging_prefix(prefix: str) -> int:
    """删除整个临时目录，返回成功删除的数量。"""
    removed = 0
    for item in list_staging_objects(prefix):
        if delete_staging_object(item['key']):
            removed += 1
    return removed


def _hash_token(token: str) -> str:
    return hashlib.sha256(str(token).encode()).hexdigest()


def create_or_reuse_session(uid: str, target_uid: str = '', source: str = 'phone'):
    """创建或复用会话。

    V2 改动：session.uid 语义从"当前登录操作人"改为"归属人"（target_uid）。
    prefix 里加 'import' 前缀，区分 phone_upload（旧）和 import（新）两条链路。
    V3：补 source / target_name / plan_version / stats / result，统一电脑与手机两种来源。
    """
    # V2：target_uid 没传时 fallback 到 uid（兼容旧调用）
    owner_uid = str(target_uid or uid).strip() or str(uid).strip()
    now_text = _now_text()

    now_ts = int(time.time())
    # V2 也匹配 prepared 状态的活跃会话
    existing_result = db_operator.find_one(SESSIONS, {
        'uid': owner_uid,
        'status': {'$in': list(ACTIVE_STATUSES)},
        'expires_at_ts': {'$gt': now_ts},
    })
    existing = (existing_result.get('data') or {}) if existing_result.get('success') else {}
    # V3.1：已有上传内容的活跃会话不复用，避免新一批照片和旧数据混在同一个 prefix 里。
    # 只有“刚生成二维码、还没传任何文件”的会话才复用（刷新二维码）。
    if existing and source == 'phone':
        prefix = str(existing.get('prefix') or '')
        if prefix and list_staging_objects(prefix):
            existing = {}
    token = secrets.token_urlsafe(32)
    expire_ts = now_ts + PHONE_UPLOAD_SESSION_TTL_SECONDS
    expire_at = datetime.utcnow() + timedelta(seconds=PHONE_UPLOAD_SESSION_TTL_SECONDS)

    if existing:
        session_id = existing['session_id']
        db_operator.update_one(SESSIONS, {'session_id': session_id}, {
            'token_hash': _hash_token(token),
            'expires_at_ts': expire_ts,
            'expire_at': expire_at,
            'source': source,
            'updated_at': now_text,
        })
        existing.update({
            'token_hash': _hash_token(token),
            'expires_at_ts': expire_ts,
            'expire_at': expire_at,
            'source': source,
            'updated_at': now_text,
        })
        return existing, token, True

    session_id = 'import_' + secrets.token_hex(8)
    # V2：prefix 加 'import/' 前缀
    prefix = f'{owner_uid}/import/{session_id}/'
    target_info = get_userinfo_by_uid(owner_uid) or {}
    document = {
        'session_id': session_id,
        'source': source,
        'status': 'waiting',
        'uid': owner_uid,  # V2：这里是归属人！
        'operator_uid': str(uid).strip(),  # V2 新增：记录谁发起的操作（方便权限校验）
        'target_name': str(target_info.get('nickname') or target_info.get('name') or '')[:60],
        'token_hash': _hash_token(token),
        'bucket': OSS_STAGING_BUCKET,
        'prefix': prefix,
        'file_count': 0,
        'total_bytes': 0,
        'planned_events': [],
        'plan_version': 0,
        'stats': {'items_total': 0, 'items_uploaded': 0, 'events_written': 0, 'events_failed': 0},
        'result': {'event_ids': [], 'failures': []},
        'last_error': '',
        'last_file_at': '',
        'completed_at': '',
        'completed_by': '',
        'confirmed_at': '',
        'imported_at': '',
        'imported_event_ids': [],
        'deleted_at': '',
        'created_at': now_text,
        'updated_at': now_text,
        'finished_at': '',
        'expires_at_ts': expire_ts,
        'expire_at': expire_at,
    }
    db_operator.insert_one(SESSIONS, document)
    return document, token, False


def create_import_session(operator_uid: str, target_uid: str = '', source: str = 'desktop',
                          ttl_seconds: int = 86400) -> Dict[str, Any]:
    """V3 电脑目录导入：只建任务记录（分类计划保存在插件本地，不落库）。"""
    operator = str(operator_uid or '').strip()
    owner = str(target_uid or operator).strip()
    now_ts = int(time.time())
    safe_ttl = int(ttl_seconds or 86400)
    target_info = get_userinfo_by_uid(owner) or {}
    document = {
        'session_id': 'import_' + secrets.token_hex(8),
        'source': source,
        'status': 'draft',
        'uid': owner,
        'operator_uid': operator,
        'target_name': str(target_info.get('nickname') or target_info.get('name') or '')[:60],
        'token_hash': '',
        'bucket': '',
        'prefix': '',
        'file_count': 0,
        'total_bytes': 0,
        'plan_version': 0,
        'stats': {'items_total': 0, 'items_uploaded': 0, 'events_written': 0, 'events_failed': 0},
        'result': {'event_ids': [], 'failures': []},
        'last_error': '',
        'created_at': _now_text(),
        'updated_at': _now_text(),
        'finished_at': '',
        'expires_at_ts': now_ts + safe_ttl,
        'expire_at': datetime.utcnow() + timedelta(seconds=safe_ttl),
    }
    db_operator.insert_one(SESSIONS, document)
    return document


def finish_session(session_id: str, event_ids: Optional[List[str]] = None,
                   failures: Optional[List[Dict[str, Any]]] = None,
                   stats: Optional[Dict[str, Any]] = None,
                   last_error: str = '') -> Dict[str, Any]:
    """V3 写入完成后回填结果（唯一写入路径由插件完成，这里只记结果）。"""
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '导入会话不存在'}
    now_text = _now_text()
    safe_event_ids = [str(item).strip() for item in (event_ids or []) if str(item).strip()]
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'done',
        'updated_at': now_text,
        'finished_at': now_text,
        'result': {
            'event_ids': safe_event_ids,
            'failures': failures or [],
        },
        'stats': stats or session.get('stats') or {},
        'last_error': str(last_error or '')[:500],
    })
    return {'success': True, 'message': '已记录导入结果', 'data': {'event_ids': safe_event_ids}}


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    if not session_id:
        return None
    result = db_operator.find_one(SESSIONS, {'session_id': str(session_id)})
    if not result.get('success'):
        return None
    return result.get('data') or None


def validate_phone_token(session: Optional[Dict[str, Any]], token: str) -> bool:
    if not session or not token:
        return False
    if int(session.get('expires_at_ts') or 0) <= int(time.time()):
        return False
    if session.get('status') in ('expired', 'canceled', 'done'):
        return False
    return hmac.compare_digest(str(session.get('token_hash') or ''), _hash_token(token))


def build_file_item(document: Dict[str, Any], include_object_key: bool = False) -> Dict[str, Any]:
    item = {
        'item_id': document.get('item_id') or '',
        'file_name': document.get('file_name') or '',
        'file_size': int(document.get('file_size') or 0),
        'content_type': document.get('content_type') or '',
        'taken_at': document.get('taken_at') or '',
        'gps': document.get('gps') or None,
        'status': document.get('status') or 'staged',
        'created_at': document.get('created_at') or '',
    }
    if include_object_key:
        item['object_key'] = document.get('object_key') or ''
        item['imported_upload_file_id'] = document.get('imported_upload_file_id') or ''
    if document.get('object_key'):
        item['url'] = build_signed_get_url(document['object_key'])
    return item


def list_session_files(session_id: str, include_object_key: bool = False) -> List[Dict[str, Any]]:
    """兼容旧数据：V3.1 起手机上传不再逐张写 import_files。"""
    result = db_operator.find_many(FILES, {'session_id': session_id}, limit=PHONE_UPLOAD_MAX_FILES + 20)
    documents = (result.get('data') or []) if result.get('success') else []
    return [build_file_item(doc, include_object_key) for doc in documents]


def staging_files_payload(session: Dict[str, Any], include_object_key: bool = False) -> List[Dict[str, Any]]:
    """V3.1：手机上传的文件清单直接按 OSS prefix 实时列举。

    数据库只保存会话（上传 id + 临时目录前缀），不再记录每张图片。
    电脑端下载时以这里的清单为准。
    """
    prefix = str(session.get('prefix') or '')
    if not prefix:
        return []
    objects = list_staging_objects(prefix)
    files: List[Dict[str, Any]] = []
    for item in objects:
        key = str(item.get('key') or '')
        if not key:
            continue
        entry = {
            'file_name': key.rsplit('/', 1)[-1],
            'file_size': int(item.get('size') or 0),
            'content_type': '',
            'taken_at': '',
            'gps': None,
            'status': 'staged',
            'created_at': str(item.get('last_modified') or ''),
            'url': build_signed_get_url(key),
        }
        if include_object_key:
            entry['object_key'] = key
        files.append(entry)
    files.sort(key=lambda row: row['file_name'])
    return files


def build_upload_url(session_id: str, token: str) -> str:
    """兼容旧调用：V2 预览页已删除，统一指向 V3 手机上传页。"""
    page = PHONE_UPLOAD_PAGE_URL or f'{str(H5_WEB_BASE_URL).rstrip("/")}/#/pages/import/phoneUpload'
    separator = '&' if '?' in page else '?'
    return f'{page}{separator}sid={quote(session_id)}&t={quote(token)}'


def build_phone_upload_url(session_id: str, token: str) -> str:
    """构造手机上传页 URL（V3：只做上传，不展示分类预览）。"""
    page = (
        os.environ.get('PHONE_UPLOAD_V2_PAGE_URL', '').strip()
        or f'{str(H5_WEB_BASE_URL).rstrip("/")}/#/pages/import/phoneUpload'
    )
    separator = '&' if '?' in page else '?'
    return f'{page}{separator}sid={quote(session_id)}&t={quote(token)}'


def build_qr_image(url: str) -> str:
    try:
        import qrcode
        image = qrcode.make(url, box_size=8, border=2)
        from io import BytesIO
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        return f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode('utf-8')}"
    except Exception:
        logger.warning('二维码生成失败（缺少 qrcode 依赖？）')
        return ''


def build_session_payload(session: Dict[str, Any], token: str = '',
                          include_object_key: bool = False) -> Dict[str, Any]:
    if session.get('source') == 'phone':
        # 手机来源：以 OSS 临时目录为准（数据库不记逐张图片）
        files = staging_files_payload(session, include_object_key)
    else:
        files = list_session_files(session.get('session_id'), include_object_key)
    expires_at_ts = int(session.get('expires_at_ts') or 0)
    payload = {
        'session_id': session.get('session_id') or '',
        'status': session.get('status') or '',
        'bucket': session.get('bucket') or '',
        'prefix': session.get('prefix') or '',
        'file_count': len(files),
        'total_bytes': sum(item['file_size'] for item in files),
        'created_at': session.get('created_at') or '',
        'expires_at_ts': expires_at_ts,
        'expires_in': max(0, expires_at_ts - int(time.time())),
        'max_files': PHONE_UPLOAD_MAX_FILES,
        'max_total_bytes': PHONE_UPLOAD_MAX_TOTAL_BYTES,
        'files': files,
    }
    if token:
        payload['upload_url'] = build_upload_url(session['session_id'], token)
        payload['qr_image'] = build_qr_image(payload['upload_url'])
    return payload


def register_file(session: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
    """手机 complete：只校验，不落库。

    V3.1：数据库只保存上传任务（session_id + OSS 目录前缀），
    不记录手机具体传了哪些图片；电脑端下载时按 prefix 实时列举 OSS。
    """
    object_key = str(data.get('object_key') or '').strip()
    prefix = str(session.get('prefix') or '')
    if not object_key or not prefix or not object_key.startswith(prefix):
        return {'success': False, 'message': '文件位置不合法'}

    extension = object_key.rsplit('.', 1)[-1].lower() if '.' in object_key else ''
    if extension in ('heic', 'heif'):
        return {'success': False, 'message': '不支持 HEIC/HEIF，请把手机照片导出为 JPG 再上传'}
    if extension not in STAGING_IMAGE_EXTENSIONS:
        return {'success': False, 'message': f'暂不支持的格式：{extension or "未知"}'}

    file_size = int(data.get('file_size') or 0)
    if file_size <= 0:
        return {'success': False, 'message': '文件大小异常'}
    if file_size > PHONE_UPLOAD_MAX_FILE_SIZE:
        return {'success': False, 'message': f'单张不能超过 {PHONE_UPLOAD_MAX_FILE_SIZE // (1024 * 1024)}MB'}

    return {
        'success': True,
        'message': '已登记',
        'data': {
            'object_key': object_key,
            'file_name': str(data.get('file_name') or object_key.rsplit('/', 1)[-1])[:200],
            'file_size': file_size,
        },
    }


def mark_completed(session_id: str, by: str) -> Dict[str, Any]:
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '上传会话不存在'}
    if session.get('status') in ('done', 'canceled', 'expired'):
        return {'success': False, 'message': '会话已结束'}
    # V3.1：不再依赖 import_files 的 file_count，直接看 OSS 临时目录里有什么
    files = staging_files_payload(session, include_object_key=False)
    if not files:
        return {'success': False, 'message': '还没有收到任何照片'}
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'completed',
        'completed_at': _now_text(),
        'completed_by': by,
        'file_count': len(files),
        'total_bytes': sum(item['file_size'] for item in files),
    })
    _refresh_session_ttl(session_id)  # 手机传完 → 续期，给 AI 分类留时间
    return {'success': True, 'message': '已标记完成'}


def mark_importing(session_id: str) -> None:
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {'status': 'importing'})


def mark_imported(session_id: str, event_ids: List[str],
                  upload_file_ids: Dict[str, str]) -> Dict[str, Any]:
    """写入完成：登记正式 upload_file_id、删临时目录、置 done。"""
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '上传会话不存在'}

    if isinstance(upload_file_ids, dict):
        for object_key, upload_file_id in upload_file_ids.items():
            if not upload_file_id:
                continue
            db_operator.update_one(FILES, {'object_key': str(object_key)}, {
                'status': 'imported',
                'imported_upload_file_id': str(upload_file_id),
            })
    db_operator.update_one(FILES, {'session_id': session_id, 'status': 'staged'}, {'status': 'imported'})

    removed = purge_staging_prefix(str(session.get('prefix') or ''))
    now_text = _now_text()
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'done',
        'imported_at': now_text,
        'imported_event_ids': list(event_ids or []),
        'deleted_at': now_text if removed else '',
    })
    logger.info('手机上传导入完成 | session=%s | events=%s | removed=%s',
                session_id, len(event_ids or []), removed)
    return {'success': True, 'message': '已导入并清理临时目录', 'data': {'removed': removed}}


def cancel_session(session_id: str) -> Dict[str, Any]:
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '上传会话不存在'}
    if session.get('status') == 'done':
        return {'success': False, 'message': '已导入的会话不能取消'}
    removed = purge_staging_prefix(str(session.get('prefix') or ''))
    # 🔴 必须也清 import_files 表！不然下次对同一 session 调 prepare 时残留旧记录
    try:
        db_operator.delete_many(FILES, {'session_id': session_id})
    except Exception:
        pass
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'canceled',
        'deleted_at': _now_text() if removed else '',
        'files': [],   # 清 session.files，让下次 prepare 重新登记
        'file_count': 0,
        'total_bytes': 0,
        'planned_events': [],  # 清 planned_events，让下次 classify 重新推
    })
    return {'success': True, 'message': '已取消并清理临时目录', 'data': {'removed': removed}}


def _refresh_session_ttl(session_id: str) -> None:
    """给活跃会话续期——关键节点调一下，防止 AI 分类 + 用户确认期间过期。"""
    now_ts = int(time.time())
    expire_ts = now_ts + PHONE_UPLOAD_SESSION_TTL_SECONDS
    expire_at = datetime.utcnow() + timedelta(seconds=PHONE_UPLOAD_SESSION_TTL_SECONDS)
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'expires_at_ts': expire_ts,
        'expire_at': expire_at,
    })


def set_planned_events(session_id: str, planned_events: list) -> Dict[str, Any]:
    """桌面 AI 分类后把待录入事件存到 session，供 H5 预览页面读取。"""
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '上传会话不存在'}
    if not isinstance(planned_events, list):
        return {'success': False, 'message': 'planned_events 必须是数组'}
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'planned_events': planned_events,
        'planned_at': _now_text(),
    })
    _refresh_session_ttl(session_id)  # AI 分类完成 → 续期，给用户留预览+调整时间
    session['planned_events'] = planned_events
    return {'success': True, 'message': '预览已更新', 'data': {'count': len(planned_events)}}


def build_preview_payload(session: Dict[str, Any]) -> Dict[str, Any]:
    """把 session 里的 planned_events 和文件列表拼成 H5 预览页需要的 payload。

    planned_events 每个元素的完整 schema:
    {
      "title": "...",
      "content": "...",
      "eventTag": "...",
      "startDate": "YYYY-MM-DD",
      "location": {"name": "", "address": ""},
      "classification_basis": "按时间段：都是 2025-08-15 下午拍的 / 按地点：都在故宫",
      "merge_to_event_id": null,          # 非 null 表示要合并到已有事件
      "discard": false,                    # true = 这一组是废弃桶
      "file_keys": ["oss_key1", ...],
      "photos": [                          # 每张图的完整分析
        {
          "file_key": "oss_key1",
          "ai_analysis": "办公室桌面，有电脑显示器和水杯",  # AI 读图结果
          "keep": true,                     # 用户可在 H5 里取消勾选
          "note": ""                        # 用户可加备注
        }
      ]
    }
    """
    planned = session.get('planned_events') or []
    if not planned:
        return {'planned_events': [], 'has_preview': False}
    files = session.get('files') or []
    file_map = {f.get('object_key', ''): f for f in files}
    # 🔴 session.files 可能被 start 重置 → 从 import_files 表里恢复
    if not file_map:
        try:
            upload_result = db_operator.find_many(FILES, {'session_id': session.get('session_id')})
            uploaded = upload_result.get('data') or []
            file_map = {str(u.get('object_key', '')): u for u in uploaded if u.get('object_key')}
            # 同时回填 session['files']，下次就不用再查库
            if file_map:
                db_operator.update_one(SESSIONS, {'session_id': session.get('session_id')}, {
                    'files': list(file_map.values()),
                    'file_count': len(file_map),
                })
            session['files'] = list(file_map.values())
        except Exception as e:
            logger.warning(f'从 phone_upload_files 恢复失败: {e}')
    enriched = []
    discard_group = None
    # V2 新增：basename → object_key 映射，让 AI 即使只给文件名也能匹配上
    basename_map = {}
    for obj_key, f in file_map.items():
        base = os.path.basename(str(obj_key or ''))
        if base:
            basename_map.setdefault(base, obj_key)
        fname = str(f.get('file_name') or '')
        if fname and fname == base:
            basename_map.setdefault(fname, obj_key)

    for ev in planned:
        ev_copy = dict(ev)
        ev_copy['images'] = []
        for key in (ev.get('file_keys') or []):
            # ① 精确匹配完整 object_key
            f = file_map.get(key)
            if not f:
                # ② V2 fallback：basename 匹配（AI 常只给文件名）
                obj_key_by_base = basename_map.get(str(key).replace('\\', '/').split('/')[-1])
                if obj_key_by_base:
                    f = file_map.get(obj_key_by_base)
                    key = obj_key_by_base  # 用完整路径替换，让 H5 也能拿到
            if f:
                ev_copy['images'].append({
                    'object_key': key,
                    'signed_url': build_signed_get_url(key, 1800) or f.get('signed_url', ''),
                    'taken_at': f.get('taken_at', ''),
                    'file_name': f.get('file_name', ''),
                    'size': f.get('size', 0),
                    'width': f.get('width', 0),
                    'height': f.get('height', 0),
                    'format': f.get('format', ''),
                    'gps_lat': f.get('gps_lat'),
                    'gps_lon': f.get('gps_lon'),
                    'time_source': f.get('time_source', ''),
                })
        # 按 discard 分组
        if ev.get('discard'):
            discard_group = ev_copy
        else:
            enriched.append(ev_copy)
    result = {
        'planned_events': enriched,
        'discard_group': discard_group,
        'has_preview': True,
        'planned_at': session.get('planned_at', ''),
        'session_status': session.get('status', ''),
        # V2：person_uid 和 target_uid 都是归属人（session.uid 语义）
        'target_uid': session.get('target_uid') or session.get('uid') or '',
        'person_uid': session.get('person_uid') or session.get('uid') or '',
        'target_name': session.get('target_name') or '',
    }
    return result


def build_runtime_error() -> Optional[Dict[str, Any]]:
    if staging_ready():
        return None
    return build_api_response(500, '服务端未配置临时上传桶（OSS_STAGING_BUCKET）')


# ============================================================================
# V2 新增：prepare / confirm / commit（硬锁）
# ============================================================================

def mark_session_prepared(session_id: str) -> Dict[str, Any]:
    """图片全部登记完成 → session.status = prepared（H5 可预览可编辑）。"""
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '导入会话不存在'}
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'prepared',
        'completed_at': _now_text(),
    })
    _refresh_session_ttl(session_id)
    return {'success': True, 'message': '已准备就绪，可以在浏览器预览'}


def prepare_items_session(uid: str, target_uid: str, items: list) -> Dict[str, Any]:
    """纯文字场景：没有图片，AI 已经想好了 title/date/content/eventTag。
    直接创建 session 并把 items 作为 planned_events 写入，status 直接 prepared。
    """
    owner_uid = str(target_uid or uid).strip() or str(uid).strip()
    document, phone_token, reused = create_or_reuse_session(uid, owner_uid)
    session_id = document['session_id']

    # items 已经是 planned_events 格式，直接存
    if items:
        db_operator.update_one(SESSIONS, {'session_id': session_id}, {
            'planned_events': list(items),
            'planned_at': _now_text(),
            'status': 'prepared',
            'completed_at': _now_text(),
        })

    open_url = build_upload_url(session_id, phone_token)
    return {
        'success': True,
        'message': '导入会话已创建',
        'data': {
            'session_id': session_id,
            'prefix': document.get('prefix'),
            'bucket': document.get('bucket'),
            'open_url': open_url,
            'phone_token': phone_token,
            'expires_at_ts': document.get('expires_at_ts'),
        },
    }


def confirm_session(session_id: str) -> Dict[str, Any]:
    """H5 用户点「确认并录入」按钮 → session.status = confirmed（**锁的入口**）。"""
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '导入会话不存在'}
    if session.get('status') in ('done', 'canceled', 'expired'):
        return {'success': False, 'message': f'会话已结束（{session.get("status")}）'}
    if session.get('status') == 'committing':
        return {'success': False, 'message': '正在录入中，请稍候'}

    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'confirmed',
        'confirmed_at': _now_text(),
    })
    _refresh_session_ttl(session_id)
    return {'success': True, 'message': '已确认，可以开始录入'}


def commit_import_session(session_id: str) -> Dict[str, Any]:
    """V2 核心：**硬锁在这里**。必须 status == confirmed 才放行。

    流程：
    1. 🔴 硬校验 status 必须 confirmed
    2. session.status = committing
    3. 对每个非废弃组：HTTP 内部回调 get_oss_upload_signature → confirm → add_event
    4. 删 staging 临时目录
    5. session.status = done

    正式桶文件迁移走标准 uploadMedia 链路（get_oss_upload_signature + confirm_oss_upload），
    复用 common 模块的配额预占 + upload_files 表 + 审核流程。
    """
    session = get_session(session_id)
    if not session:
        return {'success': False, 'message': '导入会话不存在'}

    # V3.1：正式写入已统一由插件完成（qingshi_import_commit）。
    # 旧 commit 在 V3 数据结构下拿不到逐张文件清单，会出现「返回成功但写入 0 条，
    # 同时把 staging 清空」的静默丢数据，这里直接停用。
    return {
        'success': False,
        'message': '旧导入提交已停用，请使用插件 qingshi_import_commit 写入',
    }

    # 🔴 硬锁：只有 confirmed 才能 commit
    if session.get('status') != 'confirmed':
        return {
            'success': False,
            'message': 'Session 未经过用户确认，禁止录入',
            'data': {'current_status': session.get('status')},
        }
    if session.get('status') == 'committing':
        return {'success': False, 'message': '正在录入中，请勿重复调用'}

    # 标记 committing
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'committing',
        'importing_at': _now_text(),
    })

    committed_event_ids = []
    staging_prefix = str(session.get('prefix') or '')
    owner_uid = str(session.get('uid') or '')
    operator_uid = str(session.get('operator_uid') or '') or owner_uid

    # staging 文件列表（需要搬到正式桶）
    all_files = list_session_files(session_id, include_object_key=True)
    object_key_to_file = {str(f.get('object_key') or ''): f for f in all_files if f.get('object_key')}

    # 内部调 uploadMedia：签名 → OSS copy staging→正式 → confirm
    # 每个 object_key → 一个 upload_file_id
    key_to_upload_file_id: Dict[str, str] = {}
    for obj_key in object_key_to_file:
        file_info = object_key_to_file[obj_key]
        result = _internal_upload_staging_to_formal(
            obj_key=obj_key,
            file_name=str(file_info.get('file_name') or obj_key.split('/')[-1]),
            file_size=int(file_info.get('file_size') or 0),
            owner_uid=owner_uid,
            operator_uid=operator_uid,
        )
        if result.get('success'):
            key_to_upload_file_id[obj_key] = str(result.get('upload_file_id') or '')

    # 处理 planned_events
    planned = session.get('planned_events') or []
    for idx, ev in enumerate(planned):
        if ev.get('discard'):
            continue

        # file_keys → upload_file_ids → media_list
        file_keys = ev.get('file_keys') or []
        media_list = []
        for fk in file_keys:
            upf_id = key_to_upload_file_id.get(str(fk))
            if upf_id:
                media_list.append({
                    'upload_file_id': upf_id,
                    'object_key': str(fk),
                    'file_name': str(object_key_to_file.get(str(fk), {}).get('file_name') or fk.split('/')[-1]),
                })

        try:
            # 🔴 关键：career/add_event 的 normalize_career_event_payload 读 snake_case！
            # commit 之前用的是 camelCase（startDate / eventTag / isStage）→ normalize 全部读不到 → 校验失败
            event_doc = {
                'title': str(ev.get('title') or '').strip() or '未命名经历',
                'content': str(ev.get('content') or '').strip(),
                'event_tag': str(ev.get('eventTag') or ev.get('event_tag') or 'record').strip(),
                'start_date': str(ev.get('startDate') or ev.get('start_date') or '').strip(),
                'end_date': str(ev.get('endDate') or ev.get('end_date') or '').strip(),
                'is_Stage': bool(ev.get('isStage') or ev.get('is_Stage') or False),
                'location': ev.get('location') or {},
                'of_type': 'user',
                'of_id': owner_uid,
                'media_list': media_list,
                'share_uids': [owner_uid],
            }
            result = _internal_call_add_event(event_doc, operator_uid)
            if result.get('code') == 200:
                committed_event_ids.append(
                    result.get('event_id') or result.get('data', {}).get('event_id', '')
                )
            else:
                logger.error('commit_import_session: add_event 失败 idx=%s msg=%s', idx, result.get('message'))
        except Exception:
            logger.exception('commit_import_session: add_event 异常 idx=%s', idx)

    # 废弃桶里的文件也需要搬？不搬 —— 它们是用户明确说不要的
    # 但 staging 临时目录会全部删除（废弃桶文件也在里面）

    # 删 staging 临时目录
    removed = purge_staging_prefix(staging_prefix)

    # session → done
    now_text = _now_text()
    db_operator.update_one(SESSIONS, {'session_id': session_id}, {
        'status': 'done',
        'imported_at': now_text,
        'imported_event_ids': committed_event_ids,
        'deleted_at': now_text if removed else '',
    })

    logger.info('import 完成 | session=%s | events=%s | staging_removed=%s | owner=%s',
                session_id, len(committed_event_ids), removed, owner_uid)

    return {
        'success': True,
        'message': f'已录入 {len(committed_event_ids)} 条生涯',
        'data': {
            'session_id': session_id,
            'event_ids': committed_event_ids,
            'staging_removed': removed,
        },
    }


def _internal_upload_staging_to_formal(obj_key: str, file_name: str, file_size: int,
                                        owner_uid: str, operator_uid: str) -> Dict[str, Any]:
    """把 staging 里的 object_key 文件搬到正式桶，走完整 uploadMedia 链路：
    get_oss_upload_signature → OSS copy_object staging→正式 → confirm_oss_upload
    """
    try:
        from utils.jwt_utils import generate_jwt_token
        import requests as _requests

        token_result = generate_jwt_token(operator_uid, expire_minutes=30)
        token = str((token_result.get('data') or {}).get('token') or token_result.get('token') or '')
        if not token:
            return {'success': False, 'message': 'token 生成失败'}

        base = str(os.environ.get('BACKEND_INTERNAL_URL', '') or config.BACKEND_INTERNAL_URL or 'http://127.0.0.1:8000').rstrip('/')
        headers = {'Authorization': f'Bearer {token}'}

        # 1. 拿上传签名（正式桶）
        sig_resp = _requests.post(f'{base}/get_oss_upload_signature', json={
            'biz_type': 'career_media',
            'of_uid': owner_uid,
            'target_type': 'user',
            'file_name': file_name,
            'file_size': file_size,
        }, headers=headers, timeout=30)
        if sig_resp.status_code != 200 or sig_resp.json().get('code') != 200:
            return {'success': False, 'message': f'签名失败: {sig_resp.status_code}'}

        sig_data = sig_resp.json().get('data', {})
        upload_file_id = str(sig_data.get('upload_file_id') or '')
        formal_key = str(sig_data.get('object_key') or '')
        if not upload_file_id or not formal_key:
            return {'success': False, 'message': '签名缺少 upload_file_id/object_key'}

        # 2. OSS copy_object：staging → 正式桶
        try:
            # 需要知道正式桶名字才能 copy，从 sig_data 的 host 里推断
            import oss2
            host = str(sig_data.get('host') or '')
            bucket_name = host.replace('https://', '').split('.')[0] if host else ''
            if bucket_name and oss_region():
                auth = oss2.AuthV4(OSS_ACCESS_KEY_ID, OSS_ACCESS_KEY_SECRET)
                formal_bucket = oss2.Bucket(auth, OSS_ENDPOINT, bucket_name, region=oss_region())
                # staging 里的文件 → 正式桶的 formal_key
                staging_copy_src = f"{OSS_STAGING_BUCKET}/{obj_key}"
                formal_bucket.copy_object(staging_copy_src, formal_key)
        except Exception:
            logger.exception('OSS copy staging→formal 失败，正式桶路径可能需手动搬运')
            # copy 失败不立即终止，让 confirm_oss_upload 决定

        # 3. confirm_oss_upload
        confirm_resp = _requests.post(f'{base}/confirm_oss_upload', json={
            'upload_file_id': upload_file_id,
            'object_key': formal_key,
        }, headers=headers, timeout=30)
        if confirm_resp.status_code == 200 and confirm_resp.json().get('code') == 200:
            return {'success': True, 'upload_file_id': upload_file_id, 'object_key': formal_key}
        return {'success': False, 'message': f'confirm 失败: {confirm_resp.status_code}'}
    except Exception as exc:
        logger.exception('_internal_upload_staging_to_formal 异常')
        return {'success': False, 'message': str(exc)}


def _internal_call_add_event(event_doc: dict, current_uid: str) -> Dict[str, Any]:
    """内部 HTTP 调 career/add_event — 复用完整的鉴权 + 审核 + 时间轴逻辑。
    用 generate_jwt_token 给 operator_uid 生成临时 token。"""
    try:
        from utils.jwt_utils import generate_jwt_token
        import requests as _requests

        token_result = generate_jwt_token(current_uid, expire_minutes=30)
        token = str((token_result.get('data') or {}).get('token') or token_result.get('token') or '')
        if not token:
            return {'code': 500, 'message': '内部 token 生成失败'}

        base = str(os.environ.get('BACKEND_INTERNAL_URL', '') or config.BACKEND_INTERNAL_URL or 'http://127.0.0.1:8000').rstrip('/')
        resp = _requests.post(
            f'{base}/add_event',
            json=event_doc,
            headers={'Authorization': f'Bearer {token}'},
            timeout=30,
        )
        if resp.status_code != 200:
            return {'code': resp.status_code, 'message': f'HTTP {resp.status_code}', 'data': {}}
        body = resp.json()
        return body if isinstance(body, dict) else {'code': 200, 'message': 'ok', 'event_id': '', 'data': {}}
    except Exception as exc:
        logger.exception('内部调 add_event 异常')
        return {'code': 500, 'message': f'内部调用异常: {exc}'}
