"""
Router for career module.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends

from shared.response import build_api_response
from shared.auth_deps import oauth2_scheme, require_valid_token, ensure_experience_user_action_allowed
from shared.time_utils import format_time_text
from utils.logging_utils import get_logger

logger = get_logger('CAREER')

router = APIRouter()

from modules.career.service import *
from modules.career.share_router import router as share_router
router.include_router(share_router)


@router.post('/get_career_list')
async def get_career_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """获取生涯事件列表（含权限过滤、内容预览截断）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        target_info = resolve_career_target(request_data, current_uid)
        target_type = str(target_info.get('of_type', 'user')).strip() or 'user'
        target_id = str(target_info.get('of_id', '')).strip()
        if not target_id:
            return build_api_response(400, '缺少生涯目标')
        user_access = None
        if target_type == 'organization':
            org_access = resolve_org_career_visibility_access(current_uid, target_id)
            if not org_access['allowed']:
                return build_api_response(400, org_access['message'] or '无权查看该组织生涯')
        else:
            if not ensure_existing_user_uid(target_id):
                return build_api_response(404, '生涯目标用户不存在')
            entry = str(request_data.get('entry', '') or '').strip().lower()
            org_id = str(request_data.get('org_id', '') or '').strip()
            user_access = resolve_user_career_access(current_uid, target_id, entry=entry, org_id=org_id)
            if user_access['mode'] == 'denied':
                return build_api_response(400, user_access.get('message') or '无权查看对方生涯')
        timeline_document = ensure_career_timeline_document(target_id, target_type, target_id)
        career_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        apply_privacy_filter = True
        if user_access and user_access['mode'] == 'shared':
            allowed_ids = set(get_shared_career_event_ids(user_access['share_id']))
            career_list = [item for item in career_list if isinstance(item, dict) and str(item.get('event_id', '')).strip() in allowed_ids]
            apply_privacy_filter = False
        else:
            career_list = filter_career_event_link_list_by_permission(career_list, current_uid, target_id, target_type, target_id)
        event_id_list = [str(item.get('event_id', '')).strip() for item in career_list if str(item.get('event_id', '')).strip()]
        content_preview_limit = parse_request_int_field(request_data.get('content_preview_limit'), default=CAREER_EVENT_CONTENT_PREVIEW_LIMIT)
        # 可选：按年份分段返回 event_list（link item 仍全量返回）
        # 注意：公元前年份的字符串字典序与数值序相反，日期过滤统一在 service 层用数值键比较
        year_start_raw = str(request_data.get('year_start', '') or '').strip()
        year_end_raw = str(request_data.get('year_end', '') or '').strip()
        date_filter = None
        if year_start_raw or year_end_raw:
            date_filter = {'year_start': year_start_raw, 'year_end': year_end_raw}
        event_list = build_career_event_list_from_link_items(
            career_list, current_uid, target_id, target_type, target_id,
            content_preview_limit=content_preview_limit, apply_privacy_filter=apply_privacy_filter,
            date_filter=date_filter,
        )
        result = {'code': 200, 'message': '获取生涯列表成功', 'career_list': career_list, 'event_id_list': event_id_list, 'event_list': event_list}
        if user_access is not None:
            result['career_access'] = user_access['mode']
        return result
    except Exception:
        logger.exception('获取生涯列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_event')
async def get_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """获取单个事件详情"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        event_document = normalize_career_event_interaction_counts(access_result['event_data'])
        if event_document.get('invite_uids') and can_manage_target_user(current_uid, event_document.get('of_uid')):
            event_document['invite_uids'] = pending_event_invite_uids(event_document)
        career_link_item = access_result['career_link_item']
        if career_link_item:
            event_document['privacy_setting'] = str(career_link_item.get('privacy_setting', 'all')).strip() or 'all'
            event_document['designated_uid'] = [str(item).strip() for item in (career_link_item.get('designated_uid') or []) if str(item).strip()]
        event_document['media_list'] = sanitize_career_media_list_for_output(event_document.get('media_list', []), str(event_document.get('of_uid', '')).strip())
        return {'code': 200, 'message': '获取事件成功', 'event_data': event_document, 'data': {'event_data': event_document}}
    except Exception:
        logger.exception('获取事件详情接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/add_event_comment')
async def add_event_comment(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """发表顶层评论或回复评论（回复统一归入所属顶层评论）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        content = str(request_data.get('content', '') or '').strip()
        parent_comment_id = str(request_data.get('parent_comment_id', '') or '').strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        if not content or len(content) > 500:
            return build_api_response(400, '评论内容需为 1～500 字')
        root_comment_id = ''
        linked_parent_comment_id = ''
        reply_to_uid = ''
        if parent_comment_id:
            parent_result = db_operator.find_one('career_event_comments', {'comment_id': parent_comment_id})
            if not parent_result['success']:
                return build_api_response(500, '查询父评论失败')
            parent_document = parent_result['data'] or {}
            if not parent_document:
                return build_api_response(404, '父评论不存在')
            if str(parent_document.get('event_id', '')).strip() != event_id:
                return build_api_response(400, '父评论不属于当前事件')
            parent_root_id = str(parent_document.get('root_comment_id', '')).strip()
            if str(parent_document.get('parent_comment_id', '')).strip():
                # 回复的是回复：仍挂到同一个顶层评论下，并记录被回复人
                linked_parent_comment_id = parent_root_id or parent_comment_id
                reply_to_uid = str(parent_document.get('uid', '')).strip()
            else:
                # 回复顶层评论
                linked_parent_comment_id = parent_comment_id
            root_comment_id = linked_parent_comment_id or parent_comment_id
        text_audit_result = audit_text_fields_before_save(current_uid, 'add_event_comment', {'content': content})
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        limit_result = reserve_daily_interaction_limit(current_uid, 'comment_count')
        if not limit_result['success']:
            return build_api_response(limit_result['code'], limit_result['message'])
        comment_id = generate_career_event_comment_id()
        comment_document = {
            'comment_id': comment_id,
            'event_id': event_id,
            'parent_comment_id': linked_parent_comment_id,
            'root_comment_id': root_comment_id or comment_id,
            'reply_to_uid': reply_to_uid,
            'uid': current_uid,
            'content': content,
            'like_count': 0,
            'created_at': format_time_text(),
        }
        comment_inserted = False
        try:
            insert_result = db_operator.insert_one('career_event_comments', comment_document)
            if not insert_result['success']:
                raise ValueError('写入评论失败')
            comment_inserted = True
            count_result = increment_career_interaction_count('career_events', {'event_id': event_id}, 'comment_count', 1)
            if not count_result['success']:
                raise ValueError('更新事件评论数失败')
        except Exception:
            logger.exception('发表评论失败，开始补偿 | event_id=%s | comment_id=%s', event_id, comment_id)
            if comment_inserted:
                cleanup_result = db_operator.delete_one('career_event_comments', {'comment_id': comment_id})
                if not cleanup_result['success'] or cleanup_result['data'].get('deleted_count', 0) <= 0:
                    logger.error('评论补偿删除失败 | event_id=%s | comment_id=%s', event_id, comment_id)
            if not release_daily_interaction_limit(limit_result.get('context', {})):
                logger.error('评论额度补偿失败 | uid=%s | comment_id=%s', current_uid, comment_id)
            return build_api_response(500, '发表评论失败')
        comment_data = build_career_comment_output(comment_document, get_userinfos_by_uids([current_uid, reply_to_uid]))
        return build_api_response(200, '发表评论成功', {
            'comment_data': comment_data,
            'event_comment_count': int(count_result['document'].get('comment_count', 0) or 0),
        })
    except Exception:
        logger.exception('发表评论接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_event_comment_list')
async def get_event_comment_list(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """按顶层评论分页，返回每条顶层评论的回复数（回复按需另行请求）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        page = parse_request_int_field(request_data.get('page'), default=1)
        page_size = parse_request_int_field(request_data.get('page_size'), default=20)
        if page is None or page < 1:
            return build_api_response(400, 'page 必须为不小于 1 的整数')
        if page_size is None or page_size < 1 or page_size > 50:
            return build_api_response(400, 'page_size 必须为 1～50 的整数')
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        list_result = get_career_event_comment_page(access_result['event_data'], page, page_size)
        if not list_result['success']:
            return build_api_response(500, list_result['message'])
        return build_api_response(200, list_result['message'], list_result['data'])
    except Exception:
        logger.exception('获取评论列表接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/get_event_comment_replies')
async def get_event_comment_replies(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """按顶层评论拉取其全部回复（用户点击展开时才请求）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        root_comment_id = str(request_data.get('root_comment_id', '') or '').strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        if not root_comment_id:
            return build_api_response(400, '缺少 root_comment_id')
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        replies_result = get_career_event_comment_replies(access_result['event_data'], root_comment_id)
        if not replies_result['success']:
            return build_api_response(replies_result.get('code', 500), replies_result['message'])
        return build_api_response(200, replies_result['message'], replies_result['data'])
    except Exception:
        logger.exception('获取评论回复接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete_event_comment')
async def delete_event_comment(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """评论本人或事件归属管理员物理删除评论（顶层评论级联删除其回复）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        comment_id = str(request_data.get('comment_id', '')).strip()
        if not comment_id:
            return build_api_response(400, '缺少 comment_id')
        comment_result = db_operator.find_one('career_event_comments', {'comment_id': comment_id})
        if not comment_result['success']:
            return build_api_response(500, '查询评论失败')
        comment_document = comment_result['data'] or {}
        if not comment_document:
            return build_api_response(404, '评论不存在')
        event_id = str(comment_document.get('event_id', '')).strip()
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        event_document = access_result['event_data']
        if str(comment_document.get('uid', '')).strip() != current_uid and not can_manage_career_event(current_uid, event_document):
            return build_api_response(400, '没有删除该评论的权限')
        is_root_comment = not str(comment_document.get('parent_comment_id', '')).strip()
        if is_root_comment:
            delete_result = db_operator.delete_many(
                'career_event_comments',
                {'event_id': event_id, '$or': [{'comment_id': comment_id}, {'root_comment_id': comment_id}]},
            )
        else:
            delete_result = db_operator.delete_one('career_event_comments', {'comment_id': comment_id})
        if not delete_result['success']:
            return build_api_response(500, '删除评论失败')
        deleted_count = int(delete_result['data'].get('deleted_count', 0) or 0)
        latest_event_result = db_operator.find_one('career_events', {'event_id': event_id})
        latest_event_document = latest_event_result['data'] if latest_event_result['success'] and latest_event_result['data'] else event_document
        current_comment_count = int(normalize_career_event_interaction_counts(latest_event_document)['comment_count'])
        decrement = min(deleted_count, current_comment_count)
        if decrement > 0:
            count_result = increment_career_interaction_count(
                'career_events', {'event_id': event_id, 'comment_count': {'$gte': decrement}}, 'comment_count', -decrement,
            )
            if count_result['success']:
                latest_event_document = count_result['document']
            else:
                logger.error('删除评论后更新事件评论数失败 | event_id=%s | comment_id=%s', event_id, comment_id)
        normalized_event = normalize_career_event_interaction_counts(latest_event_document)
        return build_api_response(200, '删除评论成功', {
            'comment_id': comment_id,
            'deleted': deleted_count > 0,
            'deleted_count': deleted_count,
            'event_comment_count': normalized_event['comment_count'],
        })
    except Exception:
        logger.exception('删除评论接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/add_career_like')
async def add_career_like(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """对生涯事件或评论的 like_count 累加 1"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_type = str(request_data.get('target_type', '')).strip().lower()
        target_id = str(request_data.get('target_id', '')).strip()
        if target_type not in {'event', 'comment'}:
            return build_api_response(400, 'target_type 仅支持 event / comment')
        if not target_id:
            return build_api_response(400, '缺少 target_id')
        if target_type == 'event':
            event_id = target_id
            target_collection = 'career_events'
            target_query = {'event_id': target_id}
        else:
            comment_result = db_operator.find_one('career_event_comments', {'comment_id': target_id})
            if not comment_result['success']:
                return build_api_response(500, '查询评论失败')
            comment_document = comment_result['data'] or {}
            if not comment_document:
                return build_api_response(404, '评论不存在')
            event_id = str(comment_document.get('event_id', '')).strip()
            target_collection = 'career_event_comments'
            target_query = {'comment_id': target_id}
        access_result = resolve_career_event_read_access(current_uid, event_id, request_data)
        if access_result['code'] != 200:
            return build_api_response(access_result['code'], access_result['message'])
        limit_result = reserve_daily_interaction_limit(current_uid, 'like_count')
        if not limit_result['success']:
            return build_api_response(limit_result['code'], limit_result['message'])
        try:
            count_result = increment_career_interaction_count(target_collection, target_query, 'like_count', 1)
            if not count_result['success']:
                raise ValueError('更新点赞数失败')
        except Exception:
            logger.exception('点赞失败，开始补偿 | target_type=%s | target_id=%s', target_type, target_id)
            if not release_daily_interaction_limit(limit_result.get('context', {})):
                logger.error('点赞额度补偿失败 | uid=%s | target_id=%s', current_uid, target_id)
            return build_api_response(500, '点赞失败')
        return build_api_response(200, '点赞成功', {
            'target_type': target_type,
            'target_id': target_id,
            'like_count': max(int(count_result['document'].get('like_count', 0) or 0), 0),
        })
    except Exception:
        logger.exception('生涯点赞接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/add_event')
async def add_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """新增生涯事件"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        target_info = resolve_career_target(request_data, current_uid)
        target_type = str(target_info.get('of_type', 'user')).strip() or 'user'
        target_id = str(target_info.get('of_id', '')).strip()
        if target_type == 'organization':
            if not is_org_manager(current_uid, target_id):
                return build_api_response(400, '没有针对该组织新增事件的权限')
            target_uid = target_id
        else:
            target_uid = target_id
            if not target_uid:
                return build_api_response(400, '缺少事件归属 uid')
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有针对此目标新增事件的权限')
        normalized_result = normalize_career_event_payload(request_data)
        if not normalized_result['success']:
            return build_api_response(400, normalized_result['message'])
        normalized_data = normalized_result['data']
        normalized_data['of_type'] = target_type
        normalized_data['of_id'] = target_id
        text_audit_result = audit_text_fields_before_save(target_uid, 'add_event', {'title': normalized_data.get('title', ''), 'content': normalized_data.get('content', '')})
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        media_validate_result = validate_career_media_assets(target_uid, normalized_data.get('media_list', []))
        if not media_validate_result['success']:
            return build_api_response(400, media_validate_result['message'])
        normalized_data['media_list'] = media_validate_result['data'].get('media_list', [])
        created_at_text = format_time_text()
        event_id = generate_career_event_id()
        # share_uids 必须包含事件归属方（个人=用户 uid，组织=组织 id），并保留前端提交的共同经历人
        share_uid_list = [str(item).strip() for item in (normalized_data.get('share_uids') or []) if str(item).strip()]
        if target_uid and target_uid not in share_uid_list:
            share_uid_list.insert(0, target_uid)
        normalized_data['share_uids'] = list(dict.fromkeys(share_uid_list))
        normalized_data['invite_uids'] = []
        media_upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in (normalized_data.get('media_list') or []) if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()]
        event_document = build_career_event_document(event_id, current_uid, target_uid, normalized_data, created_at_text)
        if not db_operator.insert_one('career_events', event_document)['success']:
            return build_api_response(500, '写入事件失败')
        event_document.pop('_id', None)
        timeline_document = ensure_career_timeline_document(target_uid, target_type, target_id)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        next_event_list = list(event_list) + [build_career_link_item(event_document)]
        timeline_query = {'of_type': 'organization', 'of_id': target_id} if target_type == 'organization' else {'uid': target_uid}
        if not db_operator.update_one('career_timeline', timeline_query, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '写入生涯时间轴失败')
        if media_upload_file_id_list:
            usage_result = batch_set_upload_files_usage_status(media_upload_file_id_list, 'active')
            if not usage_result['success']:
                return build_api_response(500, usage_result['message'])
        return {'code': 200, 'message': '新增事件成功', 'event_id': event_id, 'data': {'event_id': event_id, 'event_data': event_document}}
    except Exception:
        logger.exception('新增生涯事件接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/edit_event')
async def edit_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """修改生涯事件"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        target_uid = str(event_document.get('of_uid', '')).strip()
        if event_of_type == 'organization':
            if not is_org_manager(current_uid, event_of_id):
                return build_api_response(400, '没有修改该组织事件的权限')
        elif not can_manage_target_user(current_uid, target_uid):
            return build_api_response(500, '没有修改该事件的权限')
        normalized_result = normalize_career_event_payload(request_data)
        if not normalized_result['success']:
            return build_api_response(400, normalized_result['message'])
        normalized_data = normalized_result['data']
        normalized_data['of_type'] = event_of_type
        normalized_data['of_id'] = event_of_id
        text_audit_result = audit_text_fields_before_save(target_uid, 'edit_event', {'title': normalized_data.get('title', ''), 'content': normalized_data.get('content', '')})
        if not text_audit_result['success']:
            return build_api_response(400, text_audit_result['message'], text_audit_result.get('data', {}))
        media_validate_result = validate_career_media_assets(target_uid, normalized_data.get('media_list', []))
        if not media_validate_result['success']:
            return build_api_response(400, media_validate_result['message'])
        normalized_data['media_list'] = media_validate_result['data'].get('media_list', [])
        original_media_list = event_document.get('media_list', []) if isinstance(event_document.get('media_list'), list) else []
        next_media_list = normalized_data.get('media_list', [])
        media_upload_file_id_list = [str(item.get('upload_file_id', '')).strip() for item in next_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()]
        next_upload_file_ids = {str(item.get('upload_file_id', '')).strip() for item in next_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip()}
        removed_media_list = [item for item in original_media_list if isinstance(item, dict) and str(item.get('upload_file_id', '')).strip() and str(item.get('upload_file_id', '')).strip() not in next_upload_file_ids]
        update_data = {
            'title': normalized_data.get('title', ''),
            'content': normalized_data.get('content', ''),
            'location': normalized_data.get('location', {}),
            'start_date': normalized_data.get('start_date', ''),
            'end_date': normalized_data.get('end_date', ''),
            'is_Stage': bool(normalized_data.get('is_Stage', False)),
            'event_tag': normalized_data.get('event_tag', 'record'),
            'media_list': next_media_list
        }
        # 仅当请求显式携带 share_uids 时才同步，避免未传时把已有共同经历人清空；
        # 同时确保事件归属方（个人=用户 uid，组织=组织 id）始终保留在列表中
        if 'share_uids' in request_data:
            share_uid_list = [str(item).strip() for item in (normalized_data.get('share_uids') or []) if str(item).strip()]
            if target_uid and target_uid not in share_uid_list:
                share_uid_list.insert(0, target_uid)
            update_data['share_uids'] = list(dict.fromkeys(share_uid_list))
        if not db_operator.update_one('career_events', {'event_id': event_id}, update_data, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新事件失败')
        if media_upload_file_id_list:
            usage_result = batch_set_upload_files_usage_status(media_upload_file_id_list, 'active')
            if not usage_result['success']:
                return build_api_response(500, usage_result['message'])
        if removed_media_list:
            cleanup_career_event_media(removed_media_list, target_uid)
        latest_event_result = db_operator.find_one('career_events', {'event_id': event_id})
        latest_event = latest_event_result['data'] if latest_event_result['success'] else update_data
        return {'code': 200, 'message': '修改事件成功', 'event_data': latest_event, 'data': {'event_data': latest_event}}
    except Exception:
        logger.exception('修改生涯事件接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/delete_event')
async def delete_event(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """删除生涯事件"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        owner_uid = str(event_document.get('of_uid', '')).strip()
        share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
        career_uid = str(request_data.get('career_uid', '')).strip() or owner_uid
        if event_of_type == 'organization':
            if not is_org_manager(current_uid, event_of_id):
                return build_api_response(400, '没有删除该组织事件的权限')
            cleanup_career_event_media(event_document.get('media_list', []), owner_uid)
            timeline_document = ensure_career_timeline_document(owner_uid, 'organization', event_of_id)
            event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
            next_event_list = remove_career_event_link(event_list, event_id)
            if not db_operator.update_one('career_timeline', {'of_type': 'organization', 'of_id': event_of_id}, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
                return build_api_response(500, '更新生涯时间轴失败')
            delete_result = db_operator.delete_one('career_events', {'event_id': event_id})
            if not delete_result['success'] or int(delete_result['data'].get('deleted_count', 0)) <= 0:
                return build_api_response(500, '删除事件失败')
            comments_delete_result = db_operator.delete_many('career_event_comments', {'event_id': event_id})
            if not comments_delete_result['success']:
                logger.error('删除事件后清理评论失败 | event_id=%s', event_id)
            return build_api_response(200, '删除事件成功', {'event_id': event_id, 'action': 'delete_event'})
        # ===== B. 被共享人退出共同经历：只移除自己的链接与 share_uids =====
        if career_uid != owner_uid:
            if career_uid not in share_uids:
                return build_api_response(400, '该用户不在共同经历人中')
            if not can_manage_target_user(current_uid, career_uid):
                return build_api_response(500, '没有删除该事件的权限')
            share_update_result = db_operator.transaction_operation([
                {'collection': 'career_events', 'operation': 'update_one', 'require_match': True,
                 'query': {'event_id': event_id, 'share_uids': career_uid},
                 'update_data': {'$pull': {'share_uids': career_uid}}},
                {'collection': 'career_timeline', 'operation': 'update_one',
                 'query': {'$or': [{'uid': career_uid}, {'of_type': 'user', 'of_id': career_uid}]},
                 'update_data': {'$pull': {'event_list': {'event_id': event_id}}}},
            ])
            if not share_update_result['success']:
                return build_api_response(500, '退出共同经历失败')
            return build_api_response(200, '已退出共同经历', {'event_id': event_id, 'action': 'quit_share'})
        # ===== A. 归属人全局删除：清理所有参与人链接后删除事件本体 =====
        if not can_manage_target_user(current_uid, owner_uid):
            return build_api_response(500, '没有删除该事件的权限')
        participant_uids = list(dict.fromkeys([owner_uid] + share_uids))
        for participant_uid in participant_uids:
            if not remove_career_event_link_from_user_timeline(participant_uid, event_id):
                return build_api_response(500, '清理共同经历人时间轴失败')
        cleanup_career_event_media(event_document.get('media_list', []), owner_uid)
        delete_result = db_operator.delete_one('career_events', {'event_id': event_id})
        if not delete_result['success'] or int(delete_result['data'].get('deleted_count', 0)) <= 0:
            return build_api_response(500, '删除事件失败')
        comments_delete_result = db_operator.delete_many('career_event_comments', {'event_id': event_id})
        if not comments_delete_result['success']:
            logger.error('删除事件后清理评论失败 | event_id=%s', event_id)
        return build_api_response(200, '删除事件成功', {'event_id': event_id, 'action': 'delete_event'})
    except Exception:
        logger.exception('删除生涯事件接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/edit_career_event_privacy_setting')
async def edit_career_event_privacy_setting(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """修改生涯事件的可见范围（all/private/selected）"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        privacy_setting = str(request_data.get('privacy_setting', '')).strip() or 'all'
        designated_uid = [str(item).strip() for item in (request_data.get('designated_uid') or []) if str(item).strip()]
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        if privacy_setting not in {'all', 'private', 'selected'}:
            return build_api_response(400, 'privacy_setting 仅支持 all / private / selected')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        event_of_type = str(event_document.get('of_type', 'user')).strip() or 'user'
        event_of_id = str(event_document.get('of_id', event_document.get('of_uid', ''))).strip() or str(event_document.get('of_uid', '')).strip()
        target_uid = str(event_document.get('of_uid', '')).strip()
        if event_of_type == 'organization':
            if not can_access_career_target(current_uid, 'organization', event_of_id, require_manage=True):
                return build_api_response(400, '没有修改该组织事件隐私设置的权限')
        else:
            if not can_manage_target_user(current_uid, target_uid):
                return build_api_response(500, '没有修改该事件隐私设置的权限')
        timeline_document = ensure_career_timeline_document(target_uid, event_of_type, event_of_id)
        event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
        current_link_item = get_career_event_link_item(target_uid, event_id, event_of_type, event_of_id)
        if not current_link_item:
            return build_api_response(404, '生涯时间轴中不存在该事件')
        next_link_item = {'event_id': event_id, 'privacy_setting': privacy_setting, 'designated_uid': designated_uid if privacy_setting == 'selected' else []}
        timeline_query = {'of_type': 'organization', 'of_id': event_of_id} if event_of_type == 'organization' else {'uid': target_uid}
        next_event_list = replace_career_event_link_item(event_list, event_id, next_link_item)
        if not db_operator.update_one('career_timeline', timeline_query, {'event_list': next_event_list}, upsert=False, use_set=True)['success']:
            return build_api_response(500, '更新生涯隐私设置失败')
        # 隐私设置同步到所有共同经历人的时间轴链接项（组织事件不涉及）
        if event_of_type != 'organization':
            participant_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
            for participant_uid in participant_uids:
                if participant_uid == target_uid:
                    continue
                if not update_career_event_link_item_for_user(participant_uid, event_id, next_link_item):
                    logger.error('同步共同经历人隐私设置失败 | event_id=%s | uid=%s', event_id, participant_uid)
        return build_api_response(200, '修改隐私设置成功', next_link_item)
    except Exception:
        logger.exception('修改生涯事件隐私设置接口执行失败')
        return build_api_response(500, '内部错误')


@router.post('/add_event_share')
async def add_event_share(request_data: dict = Body(...), token: Optional[str] = Depends(oauth2_scheme)):
    """新增共同经历邀请：将事件邀请给其他用户，并发送 event_participant_invite 消息"""
    try:
        payload = require_valid_token(token or '')
        if payload.get('code') != 200:
            return payload
        blocked_response = ensure_experience_user_action_allowed(payload)
        if blocked_response:
            return blocked_response
        current_uid = str(payload.get('uid', '')).strip()
        event_id = str(request_data.get('event_id', '')).strip()
        target_uid_list = [str(item).strip() for item in (request_data.get('target_uids') or []) if str(item).strip()]
        if not event_id:
            return build_api_response(400, '缺少 event_id')
        if not target_uid_list:
            return build_api_response(400, '缺少 target_uids')
        event_result = db_operator.find_one('career_events', {'event_id': event_id})
        if not event_result['success']:
            return build_api_response(500, '查询事件失败')
        event_document = event_result['data'] or {}
        if not event_document:
            return build_api_response(404, '事件不存在')
        target_owner_uid = str(event_document.get('of_uid', '')).strip()
        if not can_manage_target_user(current_uid, target_owner_uid):
            return build_api_response(500, '没有修改该事件共同经历人的权限')
        existing_share_uids = [str(item).strip() for item in (event_document.get('share_uids') or []) if str(item).strip()]
        existing_invite_uids = pending_event_invite_uids(event_document)
        filtered_target_uids = [uid for uid in dict.fromkeys(target_uid_list)
                                if uid != target_owner_uid and uid not in existing_share_uids and uid not in existing_invite_uids]
        invitee_date_check = validate_event_invitee_date_range(event_document, filtered_target_uids)
        if not invitee_date_check['success']:
            return build_api_response(400, invitee_date_check['message'])
        if not filtered_target_uids:
            return build_api_response(400, '没有可新增的邀请对象')
        result = create_event_invite_messages(event_document, current_uid, filtered_target_uids)
        if not result['success']:
            return build_api_response(500, result['message'])
        return build_api_response(200, '共同经历邀请已发出', {'event_id': event_id, 'invite_uids': existing_invite_uids + filtered_target_uids})
    except Exception:
        logger.exception('新增共同经历邀请接口执行失败')
        return build_api_response(500, '内部错误')
