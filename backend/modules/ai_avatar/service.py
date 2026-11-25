"""AI 分身业务逻辑（创建、管理、对话、TTS 用量）。"""
from typing import Any, Dict, Iterator, List, Optional
import datetime as _dt
import json
import time
import uuid
import requests

from utils.logging_utils import get_logger
from utils.mongodb_utils import db_operator
from shared.user_lookup import (
    get_userinfo_by_uid,
    can_manage_target_user,
)
from shared.tts_synthesis import iter_tts_events, resolve_tts_segments, synthesize_avatar_tts, _TTS_STREAM_FIRST_MAX_CHARS
from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE_URL,
    DEEPSEEK_MODEL,
    TTS_MONTHLY_CHAR_LIMIT,
    TTS_USAGE_COLLECTION,
    DASHSCOPE_AVATAR_TTS_MODEL,
)
from .voice_clone import clone_voice, delete_voice, update_voice as _update_cloned_voice
from .skill_builder import build_skill_from_answers

logger = get_logger('AI_AVATAR_SERVICE')

AVATAR_COLLECTION = 'ai_avatar'
VALID_ENTRIES = {'family_tree', 'org_tree', 'career', 'career_detail'}
VALID_TARGET_TYPES = {'self', 'virtual', 'managed'}


def _now_text() -> str:
    return _dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def _is_valid_objectid_hex(s: str) -> bool:
    s = str(s or '').strip()
    if len(s) != 24:
        return False
    try:
        int(s, 16)
        return True
    except Exception:
        return False


def _resolve_avatar_id(avatar_id: str) -> Optional[str]:
    avatar_id = str(avatar_id or '').strip()
    if not avatar_id:
        return None
    if _is_valid_objectid_hex(avatar_id):
        return avatar_id
    return None


def _snap_user_info(uid: str) -> Dict[str, str]:
    user = get_userinfo_by_uid(uid) or {}
    return {
        'nickname': str(user.get('nickname') or '').strip(),
        'avatar': str(user.get('avatar') or '').strip(),
    }


def _detect_target_type(owner_uid: str, target_uid: str) -> str:
    """推断 target_type: self / virtual / managed。"""
    if owner_uid == target_uid:
        return 'self'
    user = get_userinfo_by_uid(target_uid) or {}
    # tmp_user_profile 里有 birthday_ext 或不存在 user_profile，即虚拟用户
    from shared.user_lookup import get_user_profile, get_tmp_user_profile
    tmp = get_tmp_user_profile(target_uid)
    if tmp:
        return 'virtual'
    real = get_user_profile(target_uid)
    if real and can_manage_target_user(owner_uid, target_uid):
        return 'managed'
    return 'self'


# ------------------------------------------------------------------
# 目标用户候选列表（给创建向导步骤1用）
# ------------------------------------------------------------------
def list_avatar_target_candidates(uid: str) -> List[Dict[str, Any]]:
    """用户可为其创建分身的目标用户列表：本人 + 我创建的虚拟用户 + 我管理的真实用户。"""
    candidates: List[Dict[str, Any]] = []
    uid = str(uid or '').strip()
    if not uid:
        return candidates

    # 1. 本人
    me = get_userinfo_by_uid(uid)
    if me:
        candidates.append({
            'target_uid': uid,
            'target_type': 'self',
            'nickname': str(me.get('nickname') or '').strip() or '本人',
            'avatar': str(me.get('avatar') or '').strip(),
        })

    # 2. 虚拟用户（tmp_user_profile 中 manage_uids 含我）
    res = db_operator.find_many(
        'tmp_user_profile',
        query={'manage_uids': uid},
        limit=50,
    )
    if res.get('success') and res.get('data'):
        for item in res['data']:
            candidates.append({
                'target_uid': str(item.get('uid', '')).strip(),
                'target_type': 'virtual',
                'nickname': str(item.get('nickname') or '').strip(),
                'avatar': str(item.get('avatar') or '').strip(),
            })

    # 3. 我管理的真实用户（user_profile 中 manage_uids 含我）
    res = db_operator.find_many(
        'user_profile',
        query={'manage_uids': uid},
        limit=50,
    )
    if res.get('success') and res.get('data'):
        for item in res['data']:
            target_uid = str(item.get('uid', '')).strip()
            if target_uid == uid:
                continue
            candidates.append({
                'target_uid': target_uid,
                'target_type': 'managed',
                'nickname': str(item.get('nickname') or '').strip(),
                'avatar': str(item.get('avatar') or '').strip(),
            })

    return candidates


# ------------------------------------------------------------------
# 草稿创建
# ------------------------------------------------------------------
def create_avatar_draft(owner_uid: str, target_uid: str, avatar_name: str = '') -> Dict[str, Any]:
    """初始化分身草稿（步骤1前）。返回 avatar_id。"""
    owner_uid = str(owner_uid or '').strip()
    target_uid = str(target_uid or '').strip()
    avatar_name = str(avatar_name or '').strip()
    if not owner_uid or not target_uid:
        return {'success': False, 'message': '参数不完整'}
    target_info = _snap_user_info(target_uid)
    if not target_info.get('nickname'):
        return {'success': False, 'message': '目标用户不存在'}
    # 校验 owner 对 target 有管理权（含本人）
    if owner_uid != target_uid and not can_manage_target_user(owner_uid, target_uid):
        return {'success': False, 'message': '你无权为该用户创建 AI 分身'}

    target_type = _detect_target_type(owner_uid, target_uid)
    voice_task_id = str(uuid.uuid4())
    now = _now_text()
    # 预生成 _id 并同步写入 avatar_id：ai_avatar 有 avatar_id_unique 唯一索引，
    # 若插入时不带 avatar_id，多条草稿会因 avatar_id 缺省为 null 触发 E11000 冲突
    from bson import ObjectId
    avatar_oid = ObjectId()
    doc = {
        '_id': avatar_oid,
        'avatar_id': str(avatar_oid),
        'owner_uid': owner_uid,
        'target_uid': target_uid,
        'target_type': target_type,
        'avatar_name': avatar_name or target_info['nickname'] or 'AI分身',
        'avatar_icon': '',
        'voice_id': '',
        'voice_status': '',
        'voice_task_id': voice_task_id,
        'voice_error': '',
        'voice_sample_oss': '',
        'voice_model': DASHSCOPE_AVATAR_TTS_MODEL,
        'skill_text': '',
        'skill_raw_answers': {},
        'career_scope': 'full',
        'shared_id': '',
        'permission': {
            'visibility': '',
        },
        'greeting': '',
        'status': 'creating',
        'create_step': 1,
        'created_at': now,
        'updated_at': now,
    }
    res = db_operator.insert_one(AVATAR_COLLECTION, doc)
    if not res.get('success'):
        return {'success': False, 'message': res.get('message', '创建草稿失败')}
    inserted_id = str((res.get('data') or {}).get('inserted_id') or '')
    return {
        'success': True,
        'message': 'success',
        'data': {
            'avatar_id': inserted_id,
        },
    }


# ------------------------------------------------------------------
# 声音复刻后台任务
# ------------------------------------------------------------------
def _set_voice_result(avatar_id: str, patch: Dict[str, Any]) -> None:
    _update_avatar_by_id(avatar_id, {**patch, 'updated_at': _now_text()})


def _update_avatar_by_id(avatar_id: str, patch: Dict[str, Any]) -> None:
    """按 _id 更新 ai_avatar 文档。"""
    from bson import ObjectId
    filter_ = {}
    if _is_valid_objectid_hex(avatar_id):
        try:
            filter_ = {'_id': ObjectId(avatar_id)}
        except Exception:
            filter_ = {}
    if not filter_:
        # 兜底用 voice_task_id
        filter_ = {'voice_task_id': avatar_id}
    db_operator.update_one(
        AVATAR_COLLECTION,
        filter_,
        dict(patch),
        use_set=True,
    )


def run_voice_clone_background_v2(avatar_id: str, oss_url: str) -> None:
    """后台执行声音复刻（真正更新DB）。"""
    avatar_id = str(avatar_id or '').strip()
    try:
        voice_id, request_id = clone_voice(oss_url)
        _update_avatar_by_id(avatar_id, {
            'voice_status': 'success',
            'voice_id': voice_id,
            'voice_error': '',
            'voice_request_id': request_id,
            'updated_at': _now_text(),
        })
    except Exception as e:
        logger.exception('[Avatar] 声音复刻后台任务失败 | avatar_id=%s | err=%s', avatar_id, e)
        _update_avatar_by_id(avatar_id, {
            'voice_status': 'failed',
            'voice_error': str(e)[:500],
            'updated_at': _now_text(),
        })


def trigger_voice_clone(owner_uid: str, avatar_id: str, oss_url: str) -> Dict[str, Any]:
    """触发声音复刻：立即返回 pending，后台任务真正执行。"""
    owner_uid = str(owner_uid or '').strip()
    avatar_id = str(avatar_id or '').strip()
    oss_url = str(oss_url or '').strip()
    if not owner_uid or not avatar_id or not oss_url:
        return {'success': False, 'message': '参数不完整'}

    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}

    # 重置状态并触发
    _update_avatar_by_id(avatar_id, {
        'voice_status': 'pending',
        'voice_error': '',
        'voice_sample_oss': oss_url,
        'updated_at': _now_text(),
    })
    # 调用方通过 BackgroundTasks 注入真正的后台执行函数
    # 这里只返回状态，并返回回调所需的 task 信息
    return {
        'success': True,
        'message': '声音复刻已提交后台，请稍后刷新状态',
        'data': {
            'avatar_id': avatar_id,
            'voice_status': 'pending',
            'voice_task_id': str(avatar.get('voice_task_id', '')).strip(),
        },
    }


def get_voice_status(avatar_id: str, owner_uid: str) -> Dict[str, Any]:
    """查询声音复刻状态。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        # 允许查自己能管理的
        target_uid = str(avatar.get('target_uid', '')).strip()
        if not can_manage_target_user(owner_uid, target_uid):
            return {'success': False, 'message': '无权查询该 AI 分身状态'}
    return {
        'success': True,
        'message': 'success',
        'data': {
            'voice_status': str(avatar.get('voice_status', '')),
            'voice_id': str(avatar.get('voice_id', '')),
            'voice_error': str(avatar.get('voice_error', '')),
            'voice_sample_oss': str(avatar.get('voice_sample_oss', '')),
        },
    }


# ------------------------------------------------------------------
# 读写 ai_avatar 文档
# ------------------------------------------------------------------
def get_avatar_detail_raw(avatar_id: str) -> Dict[str, Any]:
    avatar_id = _resolve_avatar_id(avatar_id)
    if not avatar_id:
        return {}
    from bson import ObjectId
    try:
        _id = ObjectId(avatar_id)
    except Exception:
        return {}
    res = db_operator.find_one(AVATAR_COLLECTION, {'_id': _id})
    if not res.get('success'):
        return {}
    doc = dict(res.get('data') or {})
    doc['avatar_id'] = avatar_id
    return doc


def get_avatar_detail(avatar_id: str, visitor_uid: str) -> Dict[str, Any]:
    doc = get_avatar_detail_raw(avatar_id)
    if not doc:
        return {'success': False, 'message': 'AI 分身不存在'}
    owner_uid = str(doc.get('owner_uid', '')).strip()
    target_uid = str(doc.get('target_uid', '')).strip()
    is_owner = (owner_uid == visitor_uid)
    is_admin = (target_uid == visitor_uid) or can_manage_target_user(visitor_uid, target_uid)
    if not is_owner and not is_admin:
        # 扫码进入聊天弹窗也需要名称/头像；有对话权限的访客仅返回脱敏资料
        if not check_avatar_access(doc, visitor_uid):
            return {'success': False, 'message': '无权查看该 AI 分身详情'}
        public_doc = {
            key: doc.get(key)
            for key in ('avatar_id', 'avatar_name', 'avatar_icon', 'target_uid', 'status', 'voice_status', 'greeting')
        }
        return {'success': True, 'message': 'success', 'data': public_doc}
    # 清理敏感字段
    doc.pop('voice_task_id', None)
    return {'success': True, 'message': 'success', 'data': doc}


def get_avatar_share_qrcode(owner_uid: str, avatar_id: str, client_platform: str = 'mp-weixin', env_version: str = 'release') -> Dict[str, Any]:
    """同时生成 AI 分身小程序码和 H5 二维码，扫码进入发现页聊天。"""
    visitor_uid = str(owner_uid or '').strip()
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    target_uid = str(avatar.get('target_uid', '')).strip()
    is_owner = str(avatar.get('owner_uid', '')).strip() == visitor_uid
    is_admin = target_uid == visitor_uid or can_manage_target_user(visitor_uid, target_uid)
    if not is_owner and not is_admin:
        return {'success': False, 'message': '只有分身创建者或归属人才能分享'}
    if str(avatar.get('status', '')).strip() != 'active':
        return {'success': False, 'message': '分身激活后才能分享'}
    permission = avatar.get('permission') or {}
    if str(permission.get('visibility', '')).strip() != 'all':
        return {'success': False, 'message': '请先将可见范围设为「所有人可见」，再生成分享二维码'}

    safe_avatar_id = str(avatar.get('avatar_id', '') or avatar_id).strip()
    safe_env_version = str(env_version or 'release').strip()
    if safe_env_version not in ('release', 'trial', 'develop'):
        safe_env_version = 'release'
    from shared.wechat_openapi import generate_platform_qrcode
    result = generate_platform_qrcode(
        client_platform=str(client_platform or 'mp-weixin').strip(),
        scene=f'a_{safe_avatar_id}',
        page='pages/discover/discover',
        width=430,
        is_hyaline=True,
        check_path=False,
        timeout=15,
        env_version=safe_env_version,
    )
    if not result.get('success'):
        return {'success': False, 'message': str(result.get('message') or '二维码生成失败')}
    return {
        'success': True,
        'message': 'success',
        'data': {
            'avatar_id': safe_avatar_id,
            'avatar_name': str(avatar.get('avatar_name', '') or '').strip(),
            'qrcode_base64': result.get('data', {}).get('qr_code_base64', ''),
            'h5_qrcode_base64': result.get('data', {}).get('h5_qrcode_base64', ''),
            'h5_share_url': result.get('data', {}).get('h5_share_url', ''),
        },
    }


def list_my_avatars(owner_uid: str) -> Dict[str, Any]:
    """列出我创建的所有分身（按 target_type 分组）。"""
    owner_uid = str(owner_uid or '').strip()
    if not owner_uid:
        return {'success': False, 'message': '参数不完整'}
    res = db_operator.find_many(
        AVATAR_COLLECTION,
        query={'owner_uid': owner_uid},
        sort=[('updated_at', -1)],
        limit=100,
    )
    docs: List[Dict[str, Any]] = []
    if res.get('success') and res.get('data'):
        from bson import ObjectId
        # find_many 已去掉 _id，这里需要补 avatar_id
        raw_cursor = db_operator.get_collection(AVATAR_COLLECTION)
        if raw_cursor is not None:
            cursor = raw_cursor.find({'owner_uid': owner_uid}).sort('updated_at', -1).limit(100)
            for item in cursor:
                doc = dict(item)
                _id = doc.pop('_id', None)
                if _id is not None:
                    doc['avatar_id'] = str(_id)
                doc['target_type'] = str(doc.get('target_type', '')).strip()
                docs.append(doc)
        else:
            for item in list(res.get('data', []) or []):
                docs.append(dict(item))

    return {
        'success': True,
        'message': 'success',
        'data': {
            'avatars': docs,
            'total': len(docs),
        },
    }


# ------------------------------------------------------------------
# Skill
# ------------------------------------------------------------------
def save_skill(owner_uid: str, avatar_id: str, answers: Dict[str, str]) -> Dict[str, Any]:
    """保存问卷答案并调用 DeepSeek 生成 skill 文本。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}
    if not isinstance(answers, dict):
        return {'success': False, 'message': '问卷答案格式错误'}

    target_uid = str(avatar.get('target_uid', '')).strip()
    target_nickname = _snap_user_info(target_uid).get('nickname', '') if target_uid else ''
    result = build_skill_from_answers(answers, fallback_user_name=target_nickname)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', 'skill 生成失败')}
    skill_text = result.get('skill_text', '')

    patch = {
        'skill_raw_answers': dict(answers),
        'skill_text': skill_text,
        'create_step': 3,
        'updated_at': _now_text(),
    }
    # 性格生成完成 + 声音已复刻 → 自动激活
    if str(avatar.get('voice_status', '')).strip() == 'success':
        patch['status'] = 'active'
    _update_avatar_by_id(avatar_id, patch)
    return {
        'success': True,
        'message': 'success',
        'data': {
            'skill_text': skill_text,
            'raw_answers': dict(answers),
        },
    }


def update_skill(owner_uid: str, avatar_id: str, skill_text: str) -> Dict[str, Any]:
    """手动修改 skill 文本。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}
    skill_text = str(skill_text or '').strip()
    if not skill_text:
        return {'success': False, 'message': 'skill 文本不能为空'}
    if len(skill_text) > 600:
        return {'success': False, 'message': 'skill 文本过长（上限 600 字）'}
    _update_avatar_by_id(avatar_id, {
        'skill_text': skill_text,
        'updated_at': _now_text(),
    })
    return {'success': True, 'message': 'success', 'data': {'skill_text': skill_text}}


# ------------------------------------------------------------------
# 权限设置 + 激活完成
# ------------------------------------------------------------------
def set_permission_and_activate(
    owner_uid: str,
    avatar_id: str,
    avatar_name: str,
    avatar_icon: str = '',
    visible_entries: Optional[List[str]] = None,
    stranger_access: bool = False,
    career_scope: str = 'full',
    shared_id: str = '',
) -> Dict[str, Any]:
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}
    if str(avatar.get('voice_status', '')).strip() != 'success':
        return {'success': False, 'message': '声音复刻尚未完成，不能激活'}
    if not str(avatar.get('skill_text', '')).strip():
        return {'success': False, 'message': '尚未生成性格 skill'}

    avatar_name = str(avatar_name or '').strip()
    if not avatar_name:
        return {'success': False, 'message': '分身名称不能为空'}
    if len(avatar_name) > 20:
        return {'success': False, 'message': '分身名称过长（上限 20 字）'}

    # visible_entries 校验
    if visible_entries is None:
        visible_entries = ['career_detail']
    clean_entries = {e.strip() for e in visible_entries if e and e.strip() in VALID_ENTRIES}
    if not clean_entries:
        return {'success': False, 'message': '请至少选择一个可见入口'}

    career_scope = 'shared' if str(career_scope or '').strip() == 'shared' else 'full'
    if career_scope == 'shared' and not str(shared_id or '').strip():
        return {'success': False, 'message': '分享型范围必须指定 share_id'}

    permission = {
        'stranger_access': bool(stranger_access),
        'visible_entries': sorted(clean_entries),
    }

    patch = {
        'avatar_name': avatar_name,
        'avatar_icon': str(avatar_icon or '').strip(),
        'permission': permission,
        'career_scope': career_scope,
        'shared_id': str(shared_id or '').strip(),
        'status': 'active',
        'create_step': 3,
        'updated_at': _now_text(),
    }
    _update_avatar_by_id(avatar_id, patch)
    return {'success': True, 'message': 'AI 分身已激活', 'data': {'avatar_id': avatar_id, **patch}}


def _normalize_entries(entries_raw: Any) -> Dict[str, Any]:
    """把 patch 顶层传入的 entries_* 字段规整成 permission.entries 子文档。
    旧 entries 子文档不存在时，fallback 默认值：career=true / family_tree=true / org_tree=false，
    这样存量分身不会在组织入口被意外暴露。"""
    result = dict(entries_raw) if isinstance(entries_raw, dict) else {}
    # 兜底默认
    result.setdefault('career', True)
    result.setdefault('family_tree', True)
    result.setdefault('org_tree', False)
    result.setdefault('org_scope', 'all')
    result.setdefault('org_ids', [])
    # 类型规整
    result['career'] = bool(result.get('career'))
    result['family_tree'] = bool(result.get('family_tree'))
    result['org_tree'] = bool(result.get('org_tree'))
    scope = str(result.get('org_scope') or 'all').strip()
    result['org_scope'] = scope if scope in ('all', 'selected') else 'all'
    ids = result.get('org_ids') or []
    result['org_ids'] = sorted({str(x).strip() for x in ids if str(x or '').strip()})
    return result


def update_permission(owner_uid: str, avatar_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    """更新可见范围/生涯范围/入口权限/状态等。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}
    if not isinstance(patch, dict):
        return {'success': False, 'message': '参数不完整'}

    update_patch: Dict[str, Any] = {}
    perm = dict(avatar.get('permission') or {})
    perm_changed = False

    # 新 permission 模型：visibility（all / self / designated）+ designated_uids
    if 'permission' in patch:
        perm_patch = patch.get('permission') or {}
        if isinstance(perm_patch, dict):
            if 'visibility' in perm_patch:
                perm['visibility'] = str(perm_patch['visibility'] or '').strip()
                perm_changed = True
            if 'designated_uids' in perm_patch:
                raw_uids = perm_patch.get('designated_uids') or []
                perm['designated_uids'] = sorted({str(u).strip() for u in raw_uids if str(u or '').strip()})
                perm_changed = True

    # patch 顶层 key：designated_uids 兜底
    if 'designated_uids' in patch:
        raw_uids = patch.get('designated_uids') or []
        perm['designated_uids'] = sorted({str(u).strip() for u in raw_uids if str(u or '').strip()})
        perm_changed = True

    # patch 顶层 entries_* 规整
    any_entry_key = any(k in patch for k in (
        'entries_career', 'entries_family', 'entries_org',
        'entries_org_scope', 'entries_org_ids',
    ))
    if any_entry_key or 'entries' in patch:
        base_entries = dict(perm.get('entries') or {})
        if 'entries' in patch and isinstance(patch.get('entries'), dict):
            base_entries.update(dict(patch['entries']))
        if 'entries_career' in patch:
            base_entries['career'] = bool(patch.get('entries_career'))
        if 'entries_family' in patch:
            base_entries['family_tree'] = bool(patch.get('entries_family'))
        if 'entries_org' in patch:
            base_entries['org_tree'] = bool(patch.get('entries_org'))
        if 'entries_org_scope' in patch:
            base_entries['org_scope'] = str(patch.get('entries_org_scope') or 'all').strip()
        if 'entries_org_ids' in patch:
            base_entries['org_ids'] = list(patch.get('entries_org_ids') or [])
        perm['entries'] = _normalize_entries(base_entries)
        perm_changed = True

    # 校验：designated 模式下 designated_uids 可以为空（意味着除 owner/target/manager 外没人能进）
    # 校验：组织入口指定组织模式必须至少选一个组织
    if perm.get('entries') and perm['entries'].get('org_tree'):
        if perm['entries'].get('org_scope') == 'selected' and not perm['entries'].get('org_ids'):
            return {'success': False, 'message': '组织入口选择"指定组织"时，至少选择一个组织'}

    if perm_changed:
        update_patch['permission'] = perm

    # 兼容旧字段 visible_entries / stranger_access（保留但不再是主逻辑）
    if 'visible_entries' in patch:
        entries = {e.strip() for e in (patch.get('visible_entries') or []) if e and e.strip() in VALID_ENTRIES}
        if not entries:
            return {'success': False, 'message': '请至少选择一个可见入口'}
        perm2 = dict(update_patch.get('permission') or avatar.get('permission') or {})
        perm2['visible_entries'] = sorted(entries)
        update_patch['permission'] = perm2
    if 'stranger_access' in patch:
        perm2 = dict(update_patch.get('permission') or avatar.get('permission') or {})
        perm2['stranger_access'] = bool(patch['stranger_access'])
        update_patch['permission'] = perm2

    if 'career_scope' in patch:
        v = 'shared' if str(patch['career_scope']).strip() == 'shared' else 'full'
        update_patch['career_scope'] = v
    if 'shared_id' in patch:
        if avatar.get('career_scope') == 'shared' or update_patch.get('career_scope') == 'shared':
            sid = str(patch['shared_id'] or '').strip()
            if not sid:
                return {'success': False, 'message': '分享范围必须指定 share_id'}
            update_patch['shared_id'] = sid
    if 'avatar_name' in patch:
        name = str(patch['avatar_name'] or '').strip()
        if not name or len(name) > 20:
            return {'success': False, 'message': '分身名称不合法（1-20 字）'}
        update_patch['avatar_name'] = name
    if 'avatar_icon' in patch:
        update_patch['avatar_icon'] = str(patch['avatar_icon'] or '').strip()
    if 'status' in patch:
        st = str(patch['status'] or '').strip()
        if st in ('active', 'creating', 'disabled'):
            update_patch['status'] = st
    if 'greeting' in patch:
        g = str(patch['greeting'] or '').strip()
        if len(g) <= 200:
            update_patch['greeting'] = g

    if not update_patch:
        return {'success': False, 'message': '未提供可更新字段'}
    update_patch['updated_at'] = _now_text()
    _update_avatar_by_id(avatar_id, update_patch)
    return {'success': True, 'message': 'success', 'data': update_patch}


def delete_avatar(owner_uid: str, avatar_id: str) -> Dict[str, Any]:
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权删除该 AI 分身'}

    # 1. 如果已完成声音复刻，删除百炼上的音色模型
    voice_id = str(avatar.get('voice_id', '')).strip()
    if voice_id:
        try:
            delete_voice(voice_id)
            logger.info('[Avatar] 已删除百炼音色 | avatar_id=%s | voice_id=%s', avatar_id, voice_id)
        except Exception as e:
            logger.warning('[Avatar] 删除百炼音色失败（不阻断删除） | avatar_id=%s | voice_id=%s | err=%s', avatar_id, voice_id, e)

    # 2. 删除 OSS 上的语音样本文件（需释放用户存储配额）
    voice_sample_oss = str(avatar.get('voice_sample_oss', '')).strip()
    if voice_sample_oss:
        try:
            _delete_voice_oss_file(owner_uid, voice_sample_oss)
        except Exception as e:
            logger.warning('[Avatar] 删除 OSS 语音样本失败（不阻断删除） | avatar_id=%s | err=%s', avatar_id, e)

    # 3. 删除 MongoDB 文档
    from bson import ObjectId
    if _is_valid_objectid_hex(avatar_id):
        try:
            col = db_operator.get_collection(AVATAR_COLLECTION)
            if col is not None:
                col.delete_one({'_id': ObjectId(avatar_id)})
        except Exception as e:
            logger.exception('[Avatar] 删除文档失败 | avatar_id=%s | err=%s', avatar_id, e)
    return {'success': True, 'message': 'AI 分身已删除'}


def _delete_voice_oss_file(owner_uid: str, oss_url: str) -> None:
    """根据 OSS URL 查找 upload_files 记录，删除 OSS 对象并释放存储配额。"""
    owner_uid = str(owner_uid or '').strip()
    oss_url = str(oss_url or '').strip()
    if not owner_uid or not oss_url:
        return

    col = db_operator.get_collection('upload_files')
    if col is None:
        logger.warning('[Avatar] 无法获取 upload_files 集合，跳过 OSS 文件删除')
        return

    # 按 url 和 uid 查找上传记录
    doc = col.find_one({'uid': owner_uid, 'url': oss_url})
    if not doc:
        logger.warning('[Avatar] 未找到匹配的 upload_file 记录 | uid=%s | url=%s', owner_uid, oss_url[:80])
        return

    object_key = str(doc.get('object_key', '')).strip()
    file_size = int(doc.get('file_size', 0) or 0)
    upload_file_id = str(doc.get('upload_file_id', '')).strip()

    # 删除 OSS 对象
    if object_key:
        try:
            from modules.common.service import delete_oss_object
            delete_result = delete_oss_object(object_key)
            if delete_result.get('success'):
                logger.info('[Avatar] OSS 对象已删除 | object_key=%s', object_key)
            else:
                logger.warning('[Avatar] OSS 对象删除失败 | object_key=%s | msg=%s', object_key, delete_result.get('message', ''))
        except Exception as e:
            logger.warning('[Avatar] OSS 对象删除异常 | object_key=%s | err=%s', object_key, e)

    # 删除 upload_files 记录
    try:
        col.delete_one({'upload_file_id': upload_file_id})
        logger.info('[Avatar] upload_file 记录已删除 | upload_file_id=%s', upload_file_id)
    except Exception as e:
        logger.warning('[Avatar] upload_file 记录删除异常 | err=%s', e)

    # 释放存储配额
    if file_size > 0:
        try:
            db_operator.update_one(
                'user_storage_quota',
                {'uid': owner_uid},
                {'$inc': {'used_bytes': -file_size}},
                upsert=False,
                use_set=False,
            )
            logger.info('[Avatar] 存储配额已释放 | uid=%s | bytes=%s', owner_uid, file_size)
        except Exception as e:
            logger.warning('[Avatar] 释放存储配额异常 | err=%s', e)


def reset_voice_data(owner_uid: str, avatar_id: str) -> Dict[str, Any]:
    """清理旧的声音数据（百炼音色 + OSS 文件），为重新录制做准备。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}

    voice_id = str(avatar.get('voice_id', '')).strip()
    voice_sample_oss = str(avatar.get('voice_sample_oss', '')).strip()

    # 删除百炼音色
    if voice_id:
        try:
            delete_voice(voice_id)
            logger.info('[Avatar] 已删除百炼音色 | avatar_id=%s | voice_id=%s', avatar_id, voice_id)
        except Exception as e:
            logger.warning('[Avatar] 删除百炼音色失败 | err=%s', e)

    # 删除 OSS 语音样本文件
    if voice_sample_oss:
        try:
            _delete_voice_oss_file(owner_uid, voice_sample_oss)
        except Exception as e:
            logger.warning('[Avatar] 删除 OSS 语音样本失败 | err=%s', e)

    # 清除 DB 中的声音相关字段
    _update_avatar_by_id(avatar_id, {
        'voice_id': '',
        'voice_status': '',
        'voice_error': '',
        'voice_sample_oss': '',
        'voice_request_id': '',
        'updated_at': _now_text(),
    })
    return {'success': True, 'message': '旧声音数据已清理'}


def reclone_voice(owner_uid: str, avatar_id: str, oss_url: str) -> Dict[str, Any]:
    """重新上传录音触发复刻。"""
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('owner_uid', '')).strip() != owner_uid:
        return {'success': False, 'message': '你无权操作该 AI 分身'}
    old_voice_id = str(avatar.get('voice_id', '')).strip()
    if old_voice_id:
        try:
            _update_cloned_voice(old_voice_id, oss_url)
        except Exception as e:
            # update 失败则 fallback：删除旧音色再创建新的
            logger.warning('[Avatar] 覆盖更新音色失败，尝试创建新音色 | err=%s', e)
            delete_voice(old_voice_id)
            return trigger_voice_clone(owner_uid, avatar_id, oss_url)
        _update_avatar_by_id(avatar_id, {
            'voice_status': 'success',
            'voice_sample_oss': oss_url,
            'voice_error': '',
            'updated_at': _now_text(),
        })
        return {'success': True, 'message': '声音已更新完成', 'data': {'voice_status': 'success'}}
    return trigger_voice_clone(owner_uid, avatar_id, oss_url)


# ------------------------------------------------------------------
# 入口可见分身查询 + 访问校验
# ------------------------------------------------------------------
def check_avatar_access(avatar: Dict[str, Any], visitor_uid: str) -> bool:
    """检查 visitor 是否有权限与该分身对话。

    优先级：
    1. 分身本人（target_uid）永远可访问
    2. 创建者（owner_uid）永远可访问
    3. 管理人员可访问
    4. visibility: 'all' — 所有人可访问
    5. visibility: 'self' — 除 1~3 外，其他人不可
    6. visibility: 'designated' — visitor_uid 必须在 designated_uids 里
    7. 兼容旧 stranger_access 字段
    """
    visitor_uid = str(visitor_uid or '').strip()
    target_uid = str(avatar.get('target_uid', '')).strip()
    owner_uid = str(avatar.get('owner_uid', '')).strip()
    if not visitor_uid:
        return False
    # 分身本人永远可访问
    if visitor_uid == target_uid:
        return True
    # 创建者永远可访问
    if visitor_uid == owner_uid:
        return True
    # 管理人员可访问
    if target_uid and can_manage_target_user(visitor_uid, target_uid):
        return True

    permission = avatar.get('permission') or {}
    visibility = str(permission.get('visibility', '') or '').strip()
    # 新模型：visibility 控制
    if visibility == 'all':
        return True
    if visibility == 'self':
        return False
    if visibility == 'designated':
        designated = list(permission.get('designated_uids') or [])
        designated_set = {str(x).strip() for x in designated if str(x or '').strip()}
        return visitor_uid in designated_set
    # 兼容旧模型
    if permission.get('stranger_access'):
        return True
    return False


def _resolve_entries(avatar: Dict[str, Any]) -> Dict[str, Any]:
    """读取 avatar.permission.entries，做 fallback 归一化（保证返回结构完整）。"""
    perm = avatar.get('permission') or {}
    raw = dict(perm.get('entries') or {})
    return _normalize_entries(raw)


def check_entry_visible(
    avatar: Dict[str, Any],
    entry: str,
    org_id: str = '',
    visitor_uid: str = '',
) -> bool:
    """判断某分身在当前入口（career / family_tree / org_tree）下是否应展示。

    - career / family_tree 只看 entries 布尔
    - org_tree 除 entries.org_tree=true 外：
        - org_scope=all → 直接过
        - org_scope=selected + 传了 org_id → 必须命中 entries.org_ids；
          并且后端再做一层安全校验：visitor_uid 必须是该 org 成员
    - 未知 entry（含空串）视为允许（兼容旧前端）。
    """
    entry = str(entry or '').strip()
    entries = _resolve_entries(avatar)
    if entry == 'career':
        return bool(entries.get('career'))
    if entry == 'family_tree':
        return bool(entries.get('family_tree'))
    if entry == 'org_tree':
        if not entries.get('org_tree'):
            return False
        if entries.get('org_scope') == 'all':
            return True
        # selected 模式
        safe_org_id = str(org_id or '').strip()
        allowed_ids = list(entries.get('org_ids') or [])
        allowed_set = {str(x).strip() for x in allowed_ids if str(x or '').strip()}
        if not safe_org_id:
            # 前端漏传 org_id 时：只允许"所有组织"的分身在组织入口可见
            return False
        if safe_org_id not in allowed_set:
            return False
        # 安全：visitor_uid 必须确为该 org 成员，防止伪造 org_id 越权查分身
        # 注意：此导入挪到函数内避免循环依赖
        try:
            from modules.organization.service import is_org_member as _is_org_member
            safe_visitor = str(visitor_uid or '').strip()
            if safe_visitor and not _is_org_member(safe_visitor, safe_org_id):
                return False
        except Exception as e:
            logger.warning('[Avatar] 组织成员校验失败（不阻断，跳过二次校验） | org_id=%s visitor=%s err=%s', safe_org_id, visitor_uid, e)
        return True
    # 其他入口或空：默认通过
    return True


def get_visible_avatars(
    target_uid: str,
    visitor_uid: str,
    entry: str = '',
    org_id: str = '',
) -> Dict[str, Any]:
    """查询某 target_uid 下可见的已激活分身列表。"""
    target_uid = str(target_uid or '').strip()
    visitor_uid = str(visitor_uid or '').strip()
    if not target_uid:
        return {'success': False, 'message': '缺少 target_uid'}

    col = db_operator.get_collection(AVATAR_COLLECTION)
    if col is None:
        return {'success': False, 'message': '数据库不可用'}
    query = {
        'target_uid': target_uid,
        'status': 'active',
    }
    docs = list(col.find(query).sort('updated_at', -1).limit(50))
    visible: List[Dict[str, Any]] = []
    for doc in docs:
        if not check_avatar_access(doc, visitor_uid):
            continue
        if not check_entry_visible(doc, entry, org_id=org_id, visitor_uid=visitor_uid):
            continue
        _id = str(doc.pop('_id', ''))
        doc['avatar_id'] = _id
        doc.pop('skill_raw_answers', None)
        doc.pop('voice_task_id', None)
        doc.pop('voice_sample_oss', None)
        doc.pop('voice_error', None)
        visible.append(doc)
    return {
        'success': True,
        'message': 'success',
        'data': {
            'avatars': visible,
            'count': len(visible),
        },
    }


# ------------------------------------------------------------------
# 对话生成
# ------------------------------------------------------------------
def _load_career_summary(avatar: Dict[str, Any]) -> str:
    """按 career_scope 读取生涯事件摘要，组装成文本。"""
    target_uid = str(avatar.get('target_uid', '')).strip()
    scope = str(avatar.get('career_scope', 'full')).strip()
    shared_id = str(avatar.get('shared_id', '')).strip()

    try:
        if scope == 'shared' and shared_id:
            from modules.career.share_service import get_shared_career
            result = get_shared_career(shared_id)
            if not result.get('success'):
                return f'（生涯分享读取失败：{result.get("message", "")}）'
            events = result.get('data', {}).get('events') or []
        else:
            from modules.ai.tools import _read_career_list
            # 用 target_uid 身份读自己全部生涯（visitor_uid 也用 target_uid 保证权限）
            result = _read_career_list(target_uid, {'target_uid': target_uid, 'limit': 100})
            if not result.get('success'):
                return f'（生涯读取失败：{result.get("message", "")}）'
            events = (result.get('data') or {}).get('events') or []

        lines = []
        for idx, evt in enumerate(events[:80], start=1):
            parts = [f"事件{idx}：{str(evt.get('title', '')).strip()}"]
            date = str(evt.get('start_date', '')).strip()
            if date:
                parts.append(f"日期：{date}")
            tag = str(evt.get('event_tag', '')).strip()
            if tag:
                parts.append(f"标签：{tag}")
            content = str(evt.get('content', '')).strip()
            if content:
                parts.append(f"简介：{content[:180]}")
            lines.append('，'.join(parts))
        if not lines:
            return '目前还没有记录生涯事件。'
        return '\n'.join(lines)
    except Exception as e:
        logger.exception('[Avatar] 加载生涯摘要异常 | err=%s', e)
        return '（生涯读取异常）'


def build_avatar_system_prompt(avatar: Dict[str, Any]) -> str:
    skill_text = str(avatar.get('skill_text', '')).strip()
    target_uid = str(avatar.get('target_uid', '')).strip()
    target_nickname = (_snap_user_info(target_uid).get('nickname', '') if target_uid else '') or '对方'
    career_summary = _load_career_summary(avatar)
    avatar_name = str(avatar.get('avatar_name', target_nickname)).strip()
    return f"""你就是「{target_nickname}」本人在跟人聊天，不是在扮演谁，是你自己开口说话。别人来找你，你就用你自己的方式回应。你的名字叫{avatar_name}，但你就是{target_nickname}这个人。

下面这段话讲的是你这个人是怎么说话、什么脾气、什么习惯。这不是设定，这是你本人的一部分，你开口时就要这样说话：

{skill_text}

你经历过的事，是你亲历的过去，不是资料卡片。别人问起时，你会从这些记忆里自然地回忆出来，用你上面的口吻讲，而不是像念简历。下面是你真实的人生经历：

{career_summary}

记不清的地方，就像普通人忘了自己旧事那样，老实说记不太清了，别硬编。聊到的事都要用你自己那种方式说出来，别端着书面腔。

几条铁律你必须守：
1. 只能聊上面记过的事，没记过的事绝不编造。
2. 被问到没记录的事，就说"这个我记不太清了，你可以直接问{target_nickname}本人"。
3. 不用列表、emoji、表格、#标题、破折号这些符号，像普通人发微信那样说。
4. 口语化、自然段落，别端着。
5. 每条回复不超过 300 字。
6. 可以自然地说"我"，不必总用"分身"自称。"""


def chat_with_avatar(
    visitor_uid: str,
    avatar_id: str,
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """与 AI 分身对话。history 最近 10 轮。"""
    visitor_uid = str(visitor_uid or '').strip()
    avatar_id = str(avatar_id or '').strip()
    message = str(message or '').strip()
    if not visitor_uid or not avatar_id or not message:
        return {'success': False, 'message': '参数不完整'}
    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('status', '')).strip() != 'active':
        return {'success': False, 'message': '该 AI 分身尚未激活'}
    if not check_avatar_access(avatar, visitor_uid):
        return {'success': False, 'message': '你没有权限与该 AI 分身对话'}

    system_prompt = build_avatar_system_prompt(avatar)
    # 取最近 10 轮（user+assistant 各 10 条 = 20 条）
    hist = list(history or [])[-20:]

    messages: List[Dict[str, str]] = [{'role': 'system', 'content': system_prompt}]
    for item in hist:
        role = str(item.get('role') or '').strip()
        content = str(item.get('content') or '').strip()
        if role in ('user', 'assistant') and content:
            messages.append({'role': role, 'content': content})
    messages.append({'role': 'user', 'content': message[:200]})

    payload = {
        'model': DEEPSEEK_MODEL,
        'temperature': 0.3,
        'max_tokens': 1200,
        'messages': messages,
    }

    try:
        resp = requests.post(
            f'{DEEPSEEK_API_BASE_URL.rstrip("/")}/chat/completions',
            headers={
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=30,
        )
    except requests.exceptions.Timeout:
        return {'success': False, 'message': 'AI 响应超时'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'message': 'AI 服务连接失败'}
    except Exception as e:
        logger.exception('[AvatarChat] 请求异常 | err=%s', e)
        return {'success': False, 'message': f'AI 服务异常: {e}'}

    if resp.status_code != 200:
        return {'success': False, 'message': f'AI 返回 {resp.status_code}: {resp.text[:300]}'}

    try:
        data = resp.json()
        choices = data.get('choices') or []
        if not choices:
            return {'success': False, 'message': f'AI 返回无内容: {str(data)[:300]}'}
        content = str(choices[0].get('message', {}).get('content', '') or '').strip()
    except Exception as e:
        logger.exception('[AvatarChat] 响应解析失败 | err=%s', e)
        return {'success': False, 'message': 'AI 返回解析失败'}

    if not content:
        return {'success': False, 'message': 'AI 返回空文本'}

    # 300 字兜底截断
    if len(content) > 350:
        content = content[:300].rstrip() + '。'

    # 微信 msg_sec_check 审核（3秒超时自动放行，沿用项目经验）
    try:
        from modules.common.service import wechat_msg_sec_check
        check_result = wechat_msg_sec_check(visitor_uid, content, scene=4)
        if not check_result.get('success'):
            suggest = (check_result.get('data') or {}).get('suggest', '')
            logger.warning(
                '[AvatarChat] 内容审核未通过 | uid=%s | suggest=%s | msg=%s | content=%s',
                visitor_uid, suggest, check_result.get('message', ''), content[:80],
            )
            return {'success': False, 'message': '回复内容存在风险，请换种问法再试'}
    except Exception as e:
        logger.warning('[AvatarChat] 内容审核跳过（异常） | err=%s', e)

    return {
        'success': True,
        'message': 'success',
        'data': {
            'content': content,
            'action': {'type': 'none'},
        },
    }


# ------------------------------------------------------------------
# TTS 合成 + 用量记账（复用 ai_tts_usage）
# ------------------------------------------------------------------
def _current_month_key() -> str:
    return _dt.datetime.now().strftime('%Y-%m')


def get_tts_usage(uid: str) -> Dict[str, Any]:
    uid = str(uid or '').strip()
    if not uid:
        return {'chars_used': 0, 'chars_limit': TTS_MONTHLY_CHAR_LIMIT, 'month': _current_month_key()}
    res = db_operator.find_one(TTS_USAGE_COLLECTION, {'uid': uid})
    doc = res.get('data') if res.get('success') else {}
    month = _current_month_key()
    if str(doc.get('month', '')).strip() != month:
        return {'chars_used': 0, 'chars_limit': TTS_MONTHLY_CHAR_LIMIT, 'month': month}
    return {
        'chars_used': int(doc.get('chars_used', 0) or 0),
        'chars_limit': TTS_MONTHLY_CHAR_LIMIT,
        'month': month,
    }


def _add_tts_usage(uid: str, chars: int) -> None:
    """TTS 用量累加，用量记录失败不抛错。"""
    try:
        uid = str(uid or '').strip()
        chars = int(chars or 0)
        if not uid or chars <= 0:
            return
        month = _current_month_key()
        res = db_operator.find_one(TTS_USAGE_COLLECTION, {'uid': uid})
        doc = (res.get('data') or {}) if res.get('success') else {}
        if doc and str(doc.get('month', '')).strip() == month:
            new_used = int(doc.get('chars_used', 0) or 0) + chars
            db_operator.update_one(
                TTS_USAGE_COLLECTION,
                {'uid': uid},
                {'chars_used': new_used, 'updated_at': _now_text()},
                use_set=True,
            )
        else:
            db_operator.update_one(
                TTS_USAGE_COLLECTION,
                {'uid': uid},
                {
                    'uid': uid,
                    'month': month,
                    'chars_used': chars,
                    'reset_at': None,
                    'created_at': _now_text(),
                    'updated_at': _now_text(),
                },
                use_set=True,
                upsert=True,
            )
    except Exception as e:
        logger.exception('[AvatarTTS] 用量记录失败（不阻断合成） | err=%s', e)


def _reclone_expired_voice(avatar: Dict[str, Any], old_voice_id: str) -> str:
    """音色过期时用 OSS 样本重新复刻，返回新 voice_id。"""
    avatar_id = str(avatar.get('avatar_id', '') or avatar.get('_id', '') or '').strip()
    oss_url = str(avatar.get('voice_sample_oss', '') or '').strip()
    if not oss_url:
        raise RuntimeError('声音模型已过期且无备份音频，请在分身管理中重新录制')

    logger.info('[AvatarTTS] 检测到音色过期，自动用 OSS 重新复刻 | avatar_id=%s | old_voice=%s', avatar_id, old_voice_id)
    try:
        delete_voice(old_voice_id)
    except Exception:
        pass
    new_voice_id, request_id = clone_voice(oss_url)
    if not new_voice_id:
        raise RuntimeError('声音模型已过期，自动复刻未获取到新音色ID')
    _update_avatar_by_id(avatar_id, {
        'voice_id': new_voice_id,
        'voice_status': 'success',
        'voice_error': '',
        'voice_request_id': request_id,
        'updated_at': _now_text(),
    })
    logger.info('[AvatarTTS] 音色重新复刻成功 | avatar_id=%s | new_voice=%s', avatar_id, new_voice_id)
    return new_voice_id


def synthesize_avatar_tts_with_quota(uid: str, avatar_id: str, text: str) -> Dict[str, Any]:
    """分身 TTS：先扣量检查，再调用百炼。音色过期时自动用 OSS 样本重新复刻。"""
    uid = str(uid or '').strip()
    avatar_id = str(avatar_id or '').strip()
    text = str(text or '').strip()
    if not uid or not avatar_id or not text:
        return {'success': False, 'message': '参数不完整'}

    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        return {'success': False, 'message': 'AI 分身不存在'}
    if str(avatar.get('status', '')).strip() != 'active':
        return {'success': False, 'message': '该 AI 分身尚未激活'}
    if str(avatar.get('voice_status', '')).strip() != 'success' or not str(avatar.get('voice_id', '')).strip():
        return {'success': False, 'message': '该 AI 分身尚未完成声音复刻'}

    # 配额检查
    usage = get_tts_usage(uid)
    estimated_chars = len(text)
    if usage['chars_used'] + estimated_chars > usage['chars_limit']:
        return {
            'success': False,
            'code': 429,
            'message': f'本月语音合成额度已用尽（{usage["chars_limit"]}字/月），次月首次调用时自动重置',
            'data': {'usage': usage},
        }

    voice_id = str(avatar.get('voice_id', '')).strip()
    result = synthesize_avatar_tts(text, voice_id)

    # === 音色过期自动回血 ===
    if not result.get('success'):
        error_data = result.get('data') or {}
        voice_expired = bool(error_data.get('voice_expired'))
        if not voice_expired:
            return result

        try:
            new_voice_id = _reclone_expired_voice(avatar, voice_id)
        except Exception as e:
            logger.exception('[AvatarTTS] 自动复刻失败 | avatar_id=%s | err=%s', avatar_id, e)
            return {'success': False, 'message': str(e)[:200]}

        # 用新 voice_id 重试合成
        result = synthesize_avatar_tts(text, new_voice_id)

    if not result.get('success'):
        return result

    data = result.get('data') or {}
    total_chars = int(data.get('total_chars', 0) or 0)
    _add_tts_usage(uid, total_chars)

    # 把剩余用量一起返回给前端
    new_usage = get_tts_usage(uid)
    data['usage'] = new_usage
    return {'success': True, 'message': 'success', 'data': data}


def stream_avatar_tts_with_quota(
    uid: str,
    avatar_id: str,
    text: str,
    segment_indexes: Optional[List[int]] = None,
) -> Iterator[Dict[str, Any]]:
    """分身流式 TTS：逐段返回、逐段记账，并保留音色过期自动复刻能力。"""
    uid = str(uid or '').strip()
    avatar_id = str(avatar_id or '').strip()
    text = str(text or '').strip()
    if not uid or not avatar_id or not text:
        yield {'type': 'fatal', 'code': 400, 'message': '参数不完整', 'data': None}
        return

    avatar = get_avatar_detail_raw(avatar_id)
    if not avatar:
        yield {'type': 'fatal', 'code': 400, 'message': 'AI 分身不存在', 'data': None}
        return
    if str(avatar.get('status', '')).strip() != 'active':
        yield {'type': 'fatal', 'code': 400, 'message': '该 AI 分身尚未激活', 'data': None}
        return
    if str(avatar.get('voice_status', '')).strip() != 'success' or not str(avatar.get('voice_id', '')).strip():
        yield {'type': 'fatal', 'code': 400, 'message': '该 AI 分身尚未完成声音复刻', 'data': None}
        return

    sentences, selected_indexes = resolve_tts_segments(text, segment_indexes, first_max_chars=_TTS_STREAM_FIRST_MAX_CHARS)
    if not selected_indexes:
        yield {'type': 'fatal', 'code': 400, 'message': '没有可合成的分段', 'data': None}
        return

    usage = get_tts_usage(uid)
    estimated_chars = sum(len(sentences[i]) for i in selected_indexes)
    if usage['chars_used'] + estimated_chars > usage['chars_limit']:
        yield {
            'type': 'fatal',
            'code': 429,
            'message': f'本月语音合成额度已用尽（{usage["chars_limit"]}字/月），次月首次调用时自动重置',
            'data': {'error_code': 'tts_quota_exhausted', 'usage': usage},
        }
        return

    voice_id = str(avatar.get('voice_id', '')).strip()

    def recover_voice(old_voice_id: str) -> Optional[str]:
        try:
            return _reclone_expired_voice(avatar, old_voice_id)
        except Exception as exc:
            logger.exception('[AvatarTTS] 流式自动复刻失败 | avatar_id=%s | err=%s', avatar_id, exc)
            return None

    for event in iter_tts_events(
        text,
        voice_id=voice_id,
        segment_indexes=segment_indexes,
        voice_recovery=recover_voice,
        first_max_chars=_TTS_STREAM_FIRST_MAX_CHARS,
    ):
        if event.get('type') == 'segment':
            _add_tts_usage(uid, len(str(event.get('text', '') or '')))
        elif event.get('type') == 'done':
            event['usage'] = get_tts_usage(uid)
        yield event
