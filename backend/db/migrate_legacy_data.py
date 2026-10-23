# -*- coding: utf-8 -*-
"""
老库 -> 新库 数据迁移脚本（通用、可重复执行）

设计原则：
1. 默认 dry-run 预演，只统计不写库；加 --execute 才真正写入
2. 迁移前先用 probe 命令探测老库真实字段（防止「以为字段是 A，实际是 B」）
3. 每个集合一份迁移规则：字段改名、值转换、必填校验、未知字段处理
4. 按业务唯一键 upsert（如 uid），可重复执行不产生重复数据
5. 所有丢弃字段、转换失败、冲突数据全部输出报告，不静默处理

用法（在 backend 目录下，能连通两个 Mongo 的环境执行）：

  # 1) 探测老库 user_auth 真实字段分布
  python -m db.migrate_legacy_data probe user_auth \
      --source-uri "mongodb://user:pwd@host:27017/?authSource=admin" \
      --source-db 老库名

  # 2) 预演迁移（不写库，输出完整报告）
  python -m db.migrate_legacy_data migrate user_auth \
      --source-uri "mongodb://..." --source-db 老库名

  # 3) 正式迁移
  python -m db.migrate_legacy_data migrate user_auth \
      --source-uri "mongodb://..." --source-db 老库名 --execute

  # 目标库默认取 backend/.env 的 MONGODB_URI / MONGODB_DB_NAME，也可用参数覆盖：
  #   --target-uri "..." --target-db qingshi_dev

注意：.env 里的 mongo_rs1/mongo_rs2/mongo_rs3 是 Docker 内部域名，
在宿主机直接跑脚本需要换成映射到宿主机的地址（如 localhost:27017 或线上直连地址）。
"""
import argparse
import json
import os
import sys
from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Tuple

from pymongo import MongoClient
from pymongo.collection import Collection


# ---------------------------------------------------------------------------
# .env 读取（目标库默认连接）
# ---------------------------------------------------------------------------
def load_env_file() -> None:
    """手动解析 backend/.env，不依赖 python-dotenv。"""
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if not os.path.isfile(env_path):
        return
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


# ---------------------------------------------------------------------------
# 迁移规则定义
# ---------------------------------------------------------------------------
def map_register_source(value: Any) -> Tuple[str, str]:
    """register_source 值归一化。返回 (新值, 备注)。"""
    text = str(value or '').strip().lower()
    mapping = {
        'wx_mini': 'wx',
        'wx_mini_invite': 'wx',
        'wx': 'wx',
        'wechat': 'wx',
        'dy_mini': 'dy',
        'dy': 'dy',
        'douyin': 'dy',
        'phone': 'sms',
        'sms': 'sms',
        '': '',
    }
    if text in mapping:
        note = '直接转换' if text == mapping[text] else f'{text or "空"} -> {mapping[text] or "空"}'
        return mapping[text], note
    # 未在映射表内的值：原样保留并标记，人工确认
    return text, f'未知来源值原样保留: {text}'


def normalize_tmp_user_gender(value: Any) -> Tuple[Any, str]:
    """gender 老库绝大多数是 int，探测发现 1 条 float（如 1.0），统一转 int；其余原样保留。"""
    if isinstance(value, bool):
        return int(value), 'bool -> int'
    if isinstance(value, float) and value.is_integer():
        return int(value), 'float -> int'
    if isinstance(value, int):
        return value, '直接转换'
    return value, '非数值原样保留'


def normalize_career_media_list(value: Any) -> Tuple[Any, str]:
    """media_list 原样保留，仅清理 url 首尾可能混入的反引号/空白（老样例中出现）。无改动则不动。"""
    if not isinstance(value, list):
        return value, '非列表原样保留'
    changed = False
    result: List[Any] = []
    for item in value:
        if isinstance(item, dict):
            new_item = dict(item)
            url = new_item.get('url')
            if isinstance(url, str):
                cleaned = url.strip().strip('`').strip()
                if cleaned != url:
                    new_item['url'] = cleaned
                    changed = True
            result.append(new_item)
        else:
            result.append(item)
    return result, 'media url 去除反引号' if changed else '直接转换'


# ---------------------------------------------------------------------------
# engrave 结构重组：老库全平铺 -> 新库 display/background/line/related 四个平级字典
# （新代码 get_engraving_group 只读嵌套字典，平铺文档迁过去样式/背景/连线/关联会全部读空）
# ---------------------------------------------------------------------------
ENGRAVE_RELATED_FIELD_MAP = (
    # (老平铺字段, 新 related 字典内字段)
    ('related_type', 'type'),
    ('related_person', 'person'),
    ('related_event', 'event'),
    ('related_person_career', 'person_career'),
    ('related_person_event', 'person_event'),
    ('related_share_id', 'share_id'),
    ('related_share_password', 'share_password'),
    ('related_share_title', 'share_title'),
    ('related_org_career', 'org_career'),
    ('related_org_event', 'org_event'),
    ('related_org_event_id', 'org_event_id'),
    ('related_org_event_title', 'org_event_title'),
    ('related_org_name', 'org_name'),
    ('related_org_career_share_id', 'org_career_share_id'),
    ('related_org_career_share_title', 'org_career_share_title'),
)

ENGRAVE_BACKGROUND_FIELDS = (
    # (老平铺字段, 新 background 字典内字段)
    ('background_group_id', 'group_id'),
    ('background_row', 'row'),
    ('background_col', 'col'),
    ('background_rows', 'rows'),
    ('background_cols', 'cols'),
    ('background_source_width', 'source_width'),
    ('background_source_height', 'source_height'),
    ('background_width', 'width'),
    ('background_height', 'height'),
)

# 更老版本单目标连线的平铺字段（老 normalize_engraving_line_list 有兼容读取）
ENGRAVE_LEGACY_LINE_MAP = (
    ('line_target_image_id', 'target_image_id'),
    ('line_target_type', 'line_type'),
    ('line_target_x', 'target_x'),
    ('line_target_y', 'target_y'),
    ('line_target_width', 'target_width'),
    ('line_target_height', 'target_height'),
)


def _engraving_safe_int(value: Any) -> int:
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def _normalize_engraving_line_item(item: Any) -> Dict[str, Any]:
    """与老代码 normalize_engraving_line_item 同口径：target_image_id + line_type 缺一不可。"""
    if not isinstance(item, dict) or not item:
        return {}
    target_image_id = str(item.get('target_image_id') or item.get('line_target_image_id') or '').strip()
    line_type = str(item.get('line_type') or item.get('line_target_type') or '').strip()
    if not target_image_id or not line_type:
        return {}
    return {
        'target_image_id': target_image_id,
        'line_type': line_type,
        'target_x': _engraving_safe_int(item.get('target_x', item.get('line_target_x', 0))),
        'target_y': _engraving_safe_int(item.get('target_y', item.get('line_target_y', 0))),
        'target_width': max(_engraving_safe_int(item.get('target_width', item.get('line_target_width', 0))), 0),
        'target_height': max(_engraving_safe_int(item.get('target_height', item.get('line_target_height', 0))), 0),
    }


def transform_engrave_document(new_doc: Dict[str, Any], raw_doc: Dict[str, Any], report: Dict[str, Any]) -> Dict[str, Any]:
    """把老 engrave 平铺文档重组为新四库嵌套结构（基础 10 字段已由白名单直取）。"""
    # 1. display：老 style 为 none/空时新库落 {}（与 build_engraving_display_group 一致）
    style = str(raw_doc.get('style', '') or '').strip()
    new_doc['display'] = {'style': style} if style and style != 'none' else {}

    # 2. background：仅背景分片落内容，普通图片落 {}（与 build_engraving_background_group 一致）
    background_group: Dict[str, Any] = {}
    if bool(raw_doc.get('is_background', False)):
        background_group = {'is_background': True}
        for old_key, group_key in ENGRAVE_BACKGROUND_FIELDS:
            if group_key == 'group_id':
                background_group[group_key] = str(raw_doc.get(old_key, '') or '').strip()
            else:
                background_group[group_key] = _engraving_safe_int(raw_doc.get(old_key, 0))
    new_doc['background'] = background_group

    # 3. line：优先 line_list，空则回退老版本单目标平铺字段
    line_list: List[Dict[str, Any]] = []
    raw_line_list = raw_doc.get('line_list')
    if isinstance(raw_line_list, list):
        for item in raw_line_list:
            normalized = _normalize_engraving_line_item(item)
            if normalized:
                line_list.append(normalized)
    if not line_list:
        legacy_item = _normalize_engraving_line_item({
            old_key: raw_doc.get(old_key) for old_key, _ in ENGRAVE_LEGACY_LINE_MAP
        })
        if legacy_item:
            line_list.append(legacy_item)
    new_doc['line'] = {'list': line_list} if line_list else {}

    # 4. related：15 组字段非空才写入；link_homepage_* 新版已废弃（不读不写），不进字典
    related_group: Dict[str, Any] = {}
    for old_key, group_key in ENGRAVE_RELATED_FIELD_MAP:
        value = str(raw_doc.get(old_key, '') or '').strip()
        if value:
            related_group[group_key] = value
    new_doc['related'] = related_group

    report.setdefault('structure_notes', Counter())['平铺 style/background_*/line_list/related_* 重组为四嵌套字典'] += 1
    return new_doc



# 每个集合的迁移规则。新增集合时照此格式追加一份即可。
COLLECTION_RULES: Dict[str, Dict[str, Any]] = {
    'user_auth': {
        # 目标库集合名（老库新库同名时直接写 'user_auth'）
        'target_collection': 'user_auth',
        # upsert 业务唯一键（可重复执行的关键）
        'upsert_key': 'uid',
        # 老字段名 -> 新字段名；同名字段不用写，会在 target_fields 里自动直取
        'rename': {
            'created_at': 'register_time',
            'last_login_at': 'last_login_time',
        },
        # 新库允许写入的字段白名单（与 collections.json 完全一致）
        'target_fields': [
            'uid', 'wx_openid', 'dy_openid', 'phone',
            'register_source', 'register_time', 'last_login_time',
        ],
        # 必填字段，缺失则该条跳过并计入 invalid
        'required_fields': ['uid'],
        # 老字段值转换函数（按老字段名注册）
        'value_converters': {
            'register_source': map_register_source,
        },
        # 不写入新库、但需要重点检查是否有真实数据的老字段
        'watch_dropped_fields': ['password_hash'],
        # 唯一性预检字段：防止老库脏数据违反新库唯一/稀疏索引
        'unique_check_fields': ['wx_openid', 'dy_openid', 'phone'],
    },
    'tmp_user_profile': {
        'target_collection': 'tmp_user_profile',
        'upsert_key': 'uid',
        # 新代码读侧仍使用 of_uid/nickname/gender(int) 等老字段名，数据按代码现状原样迁移，
        # 不做改名/类型转换（collections.json 的 name/owner_uid/gender-string 与代码的对齐另行处理）
        'rename': {},
        'target_fields': [
            'uid', 'of_uid', 'nickname', 'avatar', 'birthday', 'deathday',
            'gender', 'bio', 'manage_uids', 'tags', 'label',
            'phone', 'region', 'created_at', 'updated_at',
            'invite_info', 'replace_invite_secret',
        ],
        'required_fields': ['uid'],
        'value_converters': {
            'gender': normalize_tmp_user_gender,
        },
        # 4 个已废弃的替换邀请展示字段（新流程不写不读，qrcode 为大体积 base64，顺带瘦身）
        'watch_dropped_fields': ['replace_invite_qrcode', 'replace_invite_scene', 'replace_invite_page', 'replace_invite_updated_at'],
        # phone/replace_invite_secret 在新库有唯一/稀疏索引，预检防冲突
        'unique_check_fields': ['phone', 'replace_invite_secret'],
    },
    'career_events': {
        'target_collection': 'career_events',
        'upsert_key': 'event_id',
        # 新代码 build_career_event_document 仍使用老字段名，原样迁移、不做改名
        'rename': {},
        'target_fields': [
            'event_id', 'uid', 'of_type', 'of_id', 'of_uid',
            'title', 'content', 'location', 'media_list',
            'is_Stage', 'start_date', 'end_date',
            'share_uids', 'invite_uids', 'event_tag', 'created_at',
        ],
        'required_fields': ['event_id'],
        'value_converters': {
            'media_list': normalize_career_media_list,
        },
        # 白名单外字段（若探测发现有值的新字段，先报回确认再决定是否补进白名单）
        'watch_dropped_fields': ['updated_at'],
        # event_id 唯一索引预检
        'unique_check_fields': ['event_id'],
    },
    'family_layer': {
        'target_collection': 'family_layer',
        'upsert_key': 'layer_id',
        # 新代码读 parent_uids_list/child_uids_list（双槽位，空串=父/母位置无人，必须保留），原样迁移
        'rename': {},
        'target_fields': ['layer_id', 'parent_uids_list', 'child_uids_list'],
        'required_fields': ['layer_id'],
        'value_converters': {},
        # 新代码 save 时会 $unset 的历史字段，探测到即按预期丢弃（非空值报告会列出）
        'watch_dropped_fields': ['man_uid', 'woman_uid', 'child_uids', 'child_index'],
        'unique_check_fields': ['layer_id'],
    },
    'user_storage_quota': {
        'target_collection': 'user_storage_quota',
        'upsert_key': 'uid',
        # schema 与新代码读写字段一致（配额 + 邀请体系合并表），原样迁移
        'rename': {},
        'target_fields': [
            'uid',
            'base_storage_limit_bytes', 'storage_limit_bytes', 'reserved_bytes', 'used_bytes',
            'total_gift_quota_bytes', 'total_paid_quota_bytes', 'total_invited_quota_bytes',
            'last_pay_order_no',
            'invite_code', 'invite_count', 'invite_records', 'invite_code_created_at',
            'invited_by_uid', 'invited_by_code', 'invited_at',
        ],
        'required_fields': ['uid'],
        'value_converters': {},
        'watch_dropped_fields': [],
        # uid 唯一索引；invite_code 稀疏唯一索引（空串自动剔除不写入）
        'unique_check_fields': ['uid', 'invite_code'],
    },
    'user_profile': {
        'target_collection': 'user_profile',
        'upsert_key': 'uid',
        # 新代码注册/编辑仍用老字段名（nickname/label/int gender），与 tmp_user_profile 同形，
        # 但正式用户无 of_uid 与替换邀请相关字段
        'rename': {},
        'target_fields': [
            'uid', 'nickname', 'avatar', 'birthday', 'deathday',
            'gender', 'bio', 'manage_uids', 'tags', 'label',
            'phone', 'region', 'created_at', 'updated_at',
        ],
        'required_fields': ['uid'],
        'value_converters': {
            'gender': normalize_tmp_user_gender,
        },
        'watch_dropped_fields': ['of_uid', 'invite_info', 'replace_invite_secret',
                                 'replace_invite_qrcode', 'replace_invite_scene',
                                 'replace_invite_page', 'replace_invite_updated_at'],
        'unique_check_fields': ['uid', 'phone'],
    },
    'career_timeline': {
        'target_collection': 'career_timeline',
        # 个人文档：{'uid'} 查询（老文档可能只有 uid+event_list，没有 of_type/of_id，新代码兼容）
        # 组织文档：{'of_type':'organization','of_id'} 查询，且 uid=org_id
        'upsert_key': 'uid',
        # 注意：schema 登记的 event_ids/privacy 未落地，代码实际 event_list（元素是字典不是字符串）
        'rename': {},
        'target_fields': ['uid', 'of_type', 'of_id', 'event_list'],
        'required_fields': [],
        'value_converters': {},
        'watch_dropped_fields': [],
        # uid 稀疏唯一索引（组织文档 uid=org_id，前缀 org_ 不与用户冲突）；空串剔除
        'unique_check_fields': ['uid'],
    },
    'share_career': {
        'target_collection': 'share_career',
        'upsert_key': 'share_id',
        # 老/新 share_service 字段完全一致
        'rename': {},
        'target_fields': ['share_id', 'uid', 'title', 'event_ids',
                          'hide_age', 'time_range', 'created_at', 'updated_at'],
        'required_fields': ['share_id'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['share_id'],
    },
    'family_uid_collation_layer': {
        'target_collection': 'family_uid_collation_layer',
        'upsert_key': 'uid',
        # 老隐私结构 show_career/visible_level/share_id/share_title/default_career 原样保留：
        # 新代码 normalize 显式兼容老结构（member_show_career 回退取 show_career，member_show_userinfo 默认 True）
        'rename': {},
        'target_fields': ['uid', 'parent_layer_ids', 'child_layer_ids', 'privacy_setting'],
        'required_fields': ['uid'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['uid'],
    },
    'storage_quota_pay_orders': {
        'target_collection': 'storage_quota_pay_orders',
        'upsert_key': 'order_no',
        # 老/新 build_storage_quota_order_document 字段逐字一致；schema 登记的
        # channel/transaction_id/paid_at 是未落地理想名，代码实际用 pay_channel/third_party_trade_no/pay_success_at
        'rename': {},
        'target_fields': [
            'order_no', 'uid', 'package_id', 'package_name',
            'quota_bytes', 'amount_fen', 'currency', 'client_platform',
            'pay_channel', 'pay_action', 'payer_platform', 'payer_id',
            'status', 'pay_error_message', 'third_party_trade_no', 'wx_prepay_id',
            'quota_granted', 'quota_granted_at', 'pay_success_at', 'closed_at',
            'created_at', 'updated_at',
            # schema 未登记但新代码回调/查单仍在写入的原始报文
            'notify_raw', 'manual_refresh_raw',
        ],
        'required_fields': ['order_no'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['order_no'],
    },
    'storage_quota_pay_logs': {
        'target_collection': 'storage_quota_pay_logs',
        'upsert_key': 'log_id',
        # 老/新 build_storage_quota_order_log_document 完全一致
        'rename': {},
        'target_fields': ['log_id', 'order_no', 'action', 'content', 'operator_type', 'created_at'],
        'required_fields': ['log_id'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['log_id'],
    },
    'storage_quota_redeem_codes': {
        'target_collection': 'storage_quota_redeem_codes',
        'upsert_key': 'code',
        # 老/新 builder 一致；注意 stop_redeem_at 是 BSON datetime（UTC），原样保留类型
        'rename': {},
        'target_fields': [
            'redeem_code_id', 'code', 'quota_bytes', 'status', 'reward_prompt',
            'created_by', 'redeemed_uid', 'redeemed_at',
            'stop_redeem_at', 'stop_redeem_at_text', 'note',
            'created_at', 'updated_at',
        ],
        'required_fields': ['code'],
        'value_converters': {},
        'watch_dropped_fields': [],
        # code 稀疏唯一索引，空串剔除
        'unique_check_fields': ['code'],
    },
    'storage_quota_packages': {
        # 套餐配置表：sync_storage_quota_package_collection 每次打开套餐页按硬编码列表 upsert 重建，
        # 属于可自动再生的配置数据（可跳过不迁；放规则仅为需要时一键搬迁）
        'target_collection': 'storage_quota_packages',
        'upsert_key': 'package_id',
        'rename': {},
        'target_fields': [
            'package_id', 'package_name', 'display_size', 'display_price',
            'quota_bytes', 'price_fen', 'description', 'sort_order', 'status',
            'created_at', 'updated_at',
        ],
        'required_fields': ['package_id'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['package_id'],
    },
    'upload_files': {
        'target_collection': 'upload_files',
        'upsert_key': 'upload_file_id',
        # 老/新上传链路字段同名原样；白名单 = collections.json 27 字段
        # + 新代码审核流程仍在 $set 但 schema 未登记的 5 个运行时字段（按代码现状保留）
        'rename': {},
        'target_fields': [
            'upload_file_id', 'uid', 'of_uid', 'biz_type', 'target_type',
            'object_key', 'url', 'file_name', 'file_ext', 'content_type',
            'file_size', 'upload_page', 'created_at', 'updated_at',
            'usage_status', 'audit_status', 'status',
            'audit_source', 'audit_task_id', 'audit_data_id', 'audit_task_type',
            'audit_result_suggest', 'audit_result_risk_level',
            'audit_result_audio', 'audit_result_frame', 'audit_result_ext',
            'delete_expire_at',
            # schema 未登记但新代码仍在写入的审核运行时字段
            'audit_request_id', 'audit_callback_url',
            'audit_submit_failed', 'audit_submit_failed_reason', 'audit_submit_failed_at',
        ],
        'required_fields': ['upload_file_id'],
        'value_converters': {},
        'watch_dropped_fields': [],
        # upload_file_id + object_key 两个唯一索引
        'unique_check_fields': ['upload_file_id', 'object_key'],
    },
    'messages': {
        'target_collection': 'messages',
        'upsert_key': 'message_id',
        # 老/新消息模板完全同构；注意 carete_at 是历史拼写错误，新代码 builder/排序仍用它，必须原样保留
        'rename': {},
        'target_fields': [
            'message_id', 'sender_uid', 'recv_uids', 'read_uids',
            'approval_groups', 'biz_key', 'message_type', 'message_status',
            'executed_status', 'executed_at', 'payload',
            'carete_at', 'created_at',
        ],
        'required_fields': ['message_id'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['message_id'],
    },
    'engrave': {
        'target_collection': 'engrave',
        'upsert_key': 'image_id',
        # 基础 10 字段同名直取；style/background_*/line_list/related_* 等老平铺字段
        # 由 post_transform 重组进 display/background/line/related 四个嵌套字典
        'rename': {},
        'target_fields': [
            'image_id', 'image_url', 'uid', 'x', 'y',
            'width', 'height', 'upload_file_id', 'created_at', 'updated_at',
        ],
        'required_fields': ['image_id'],
        'value_converters': {},
        # 这些老字段不是丢失而是被重组进嵌套字典，单独计数不进 dropped
        'rebuild_fields': [
            'style',
            'is_background',
            'background_group_id', 'background_row', 'background_col',
            'background_rows', 'background_cols',
            'background_source_width', 'background_source_height',
            'background_width', 'background_height',
            'line_list',
            'line_target_image_id', 'line_target_type', 'line_target_x',
            'line_target_y', 'line_target_width', 'line_target_height',
            'related_type', 'related_person', 'related_event',
            'related_person_career', 'related_person_event',
            'related_share_id', 'related_share_password', 'related_share_title',
            'related_org_career', 'related_org_event', 'related_org_event_id',
            'related_org_event_title', 'related_org_name',
            'related_org_career_share_id', 'related_org_career_share_title',
        ],
        # link_homepage_* 新版已废弃（build_engraving_related_group 不写、item_response 返回空串），
        # 老库若有非空值单独报告但不迁移
        'watch_dropped_fields': ['link_homepage_id', 'link_homepage_title'],
        'post_transform': transform_engrave_document,
        'unique_check_fields': ['image_id'],
    },
    'engraving_reports': {
        # 老库独立举报集合 -> 新库取消独立集合，举报 $push 进 engrave 主表 report 数组并置 is_report=true
        # 走 merge_into 回填分支（不是普通 upsert）
        'target_collection': 'engrave',
        'upsert_key': 'report_id',
        'rename': {},
        'target_fields': [
            'report_id', 'image_id', 'reported_uid',
            'reporter_uid', 'report_type', 'report_content', 'image_url', 'created_at',
        ],
        'required_fields': [],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': [],
        'merge_into': {
            'target_collection': 'engrave',
            'local_key': 'image_id',        # 举报文档上的外键
            'foreign_key': 'image_id',      # 主表上的关联键
            'array_field': 'report',
            'item_key': 'report_id',        # 元素幂等去重键（重跑不重复 $push）
            'item_fields': ['report_id', 'reporter_uid', 'report_type', 'report_content'],
            # 老元素字段 -> 新 report 元素字段
            'item_rename': {'created_at': 'report_created_at'},
            # 老举报无审核状态字段，全部视为待处理
            'set_flags': {'is_report': True},
        },
    },
    'engraving_home_coords': {
        'target_collection': 'engraving_home_coords',
        'upsert_key': 'uid',
        # 老/新完全同构：用户画布专属家坐标
        'rename': {},
        'target_fields': ['uid', 'home_x', 'home_y', 'created_at', 'updated_at'],
        'required_fields': ['uid'],
        'value_converters': {},
        'watch_dropped_fields': [],
        'unique_check_fields': ['uid'],
    },
}


# ---------------------------------------------------------------------------
# 连接
# ---------------------------------------------------------------------------
def make_client(uri: str, db_name: str):
    client = MongoClient(uri, serverSelectionTimeoutMS=8000)
    # 主动触发一次网络调用，连接错误尽早暴露
    client.admin.command('ping')
    return client, client[db_name]


# ---------------------------------------------------------------------------
# 单条文档转换
# ---------------------------------------------------------------------------
def convert_document(
    doc: Dict[str, Any],
    rule: Dict[str, Any],
    report: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """按规则把老文档转成新文档。返回 None 表示该条应跳过。"""
    doc.pop('_id', None)  # 不搬 MongoDB 内部主键，目标库重新生成

    rename = rule.get('rename', {})
    target_fields = rule.get('target_fields', [])
    converters = rule.get('value_converters', {})
    watch_fields = rule.get('watch_dropped_fields', [])
    rebuild_fields = rule.get('rebuild_fields', [])

    new_doc: Dict[str, Any] = {}
    for old_key, old_value in doc.items():
        new_key = rename.get(old_key, old_key)

        # 白名单之外的字段：默认丢弃
        if new_key not in target_fields:
            if old_key in watch_fields:
                # 重点字段：非空值单独统计，防止真实数据丢失
                if old_value not in ('', None, [], {}):
                    report['watch_non_empty'].setdefault(old_key, []).append(str(old_value)[:50])
            elif old_key in rebuild_fields:
                # 结构重组字段：交给 post_transform 并入嵌套字典，不算丢弃
                report.setdefault('structure_notes', Counter())[old_key] += 1
            else:
                report['dropped_fields'][old_key] = report['dropped_fields'].get(old_key, 0) + 1
            continue

        # 值转换
        if old_key in converters:
            new_value, note = converters[old_key](old_value)
            if note and note != '直接转换':
                report['conversion_notes'].setdefault(old_key, Counter())[note] += 1
        else:
            new_value = old_value
        new_doc[new_key] = new_value

    # 文档级结构重组（如 engrave 平铺 -> 四嵌套字典）
    post_transform = rule.get('post_transform')
    if post_transform:
        new_doc = post_transform(new_doc, doc, report)

    # 必填校验
    for field in rule.get('required_fields', []):
        if not str(new_doc.get(field, '') or '').strip():
            report['invalid_docs'].append({
                'reason': f'缺少必填字段 {field}',
                'doc': {k: doc.get(k, '') for k in ('uid', 'wx_openid', 'dy_openid', 'phone')},
            })
            return None

    # 空字符串的 openid/phone 不写入（配合稀疏索引，避免空值占索引位）
    for sparse_field in rule.get('unique_check_fields', []):
        if new_doc.get(sparse_field) == '':
            new_doc.pop(sparse_field, None)

    return new_doc


# ---------------------------------------------------------------------------
# 唯一性预检
# ---------------------------------------------------------------------------
def check_source_duplicates(docs: List[Dict[str, Any]], fields: List[str]) -> Dict[str, List[str]]:
    """检查老库内部是否存在同字段多文档（会撞新库索引）。"""
    conflicts: Dict[str, List[str]] = {}
    for field in fields:
        seen: Dict[str, str] = {}
        for doc in docs:
            value = str(doc.get(field, '') or '').strip()
            if not value:
                continue
            if value in seen:
                conflicts.setdefault(field, []).append(f'{value} (uid={seen[value]} / uid={doc.get("uid")})')
            else:
                seen[value] = str(doc.get('uid', ''))
    return conflicts


# ---------------------------------------------------------------------------
# probe：探测老库真实字段
# ---------------------------------------------------------------------------
def cmd_probe(source_col: Collection, sample_size: int) -> None:
    total = source_col.count_documents({})
    print(f'\n===== 探测结果：{source_col.name} | 总文档数 {total} =====')
    field_counter: Counter = Counter()
    type_counter: Dict[str, Counter] = {}
    value_samples: Dict[str, Counter] = {}
    scanned = 0
    for doc in source_col.find({}).limit(sample_size):
        scanned += 1
        for key, value in doc.items():
            field_counter[key] += 1
            type_counter.setdefault(key, Counter())[type(value).__name__] += 1
            # 枚举型小字段收集值分布（如 register_source）
            if key in ('register_source', 'phone') and isinstance(value, (str, int)):
                text = str(value)
                sample = text if key == 'register_source' else ('空' if not text else f'{text[:3]}***')
                value_samples.setdefault(key, Counter())[sample or '空'] += 1

    print(f'采样 {scanned} 条\n')
    print(f'{"字段":<24}{"出现次数":>8}  {"类型分布":<28}值分布(枚举字段)')
    print('-' * 100)
    for field, count in field_counter.most_common():
        types = dict(type_counter.get(field, {}))
        field_values = value_samples.get(field)
        values = dict(field_values.most_common(8)) if field_values else {}
        print(f'{field:<24}{count:>8}  {str(types):<28}{values}')
    print('\n请对照 collections.json 确认：哪些字段要改名、哪些要丢弃、哪些值要转换，')
    print('然后在本脚本 COLLECTION_RULES 里补好规则再执行 migrate。')


# ---------------------------------------------------------------------------
# migrate：预演 / 正式迁移
# ---------------------------------------------------------------------------
def cmd_migrate(
    source_col: Collection,
    target_col: Collection,
    rule: Dict[str, Any],
    execute: bool,
    batch_size: int,
) -> None:
    source_docs = list(source_col.find({}))

    # merge_into 模式：本集合不落独立目标集合，而是把文档元素回填进另一集合的数组字段
    # （老 engraving_reports -> 新 engrave.report）
    if rule.get('merge_into'):
        cmd_merge(source_docs, target_col, rule, execute, batch_size)
        return

    print(f'\n===== 迁移：{source_col.name} -> {target_col.name} | 老库 {len(source_docs)} 条 | 模式: {"正式写入" if execute else "预演(不写库)"} =====')

    report: Dict[str, Any] = {
        'dropped_fields': Counter(),
        'conversion_notes': {},
        'watch_non_empty': {},
        'invalid_docs': [],
        'structure_notes': Counter(),
    }

    converted: List[Dict[str, Any]] = []
    for doc in source_docs:
        new_doc = convert_document(doc, rule, report)
        if new_doc is not None:
            converted.append(new_doc)

    # 老库内部唯一性冲突预检
    conflicts = check_source_duplicates(converted, rule.get('unique_check_fields', []))

    # 目标库已存在数据检查（upsert 会覆盖，先告知影响面）
    upsert_key = rule['upsert_key']
    keys = [str(d.get(upsert_key, '')).strip() for d in converted if str(d.get(upsert_key, '')).strip()]
    existing_count = target_col.count_documents({upsert_key: {'$in': keys}}) if keys else 0

    print(f'通过转换: {len(converted)} 条 | 校验失败跳过: {len(report["invalid_docs"])} 条')
    print(f'目标库已存在同 {upsert_key} 文档 {existing_count} 条（迁移时会被更新覆盖）')

    if conflicts:
        print('\n[警告] 老库存在唯一性冲突，直接迁移会触发新库索引报错，请先处理：')
        for field, items in conflicts.items():
            print(f'  字段 {field} 冲突 {len(items)} 处，示例：{items[:3]}')

    if report['dropped_fields']:
        print('\n丢弃字段统计（不在新库白名单内）：')
        for field, count in report['dropped_fields'].most_common():
            print(f'  {field}: {count} 条')

    if report.get('structure_notes'):
        print('\n结构重组统计（老字段已并入新嵌套结构，非丢弃）：')
        for note, count in report['structure_notes'].most_common():
            print(f'  {note}: {count}')

    if report['watch_non_empty']:
        print('\n[需人工确认] 重点丢弃字段中存在非空值，默认不迁移：')
        for field, values in report['watch_non_empty'].items():
            print(f'  {field}: {len(values)} 条非空，示例：{values[:5]}')

    if report['conversion_notes']:
        print('\n值转换统计：')
        for field, notes in report['conversion_notes'].items():
            print(f'  {field}: {dict(notes)}')

    if report['invalid_docs']:
        print('\n校验失败明细（前 10 条）：')
        for item in report['invalid_docs'][:10]:
            print(f'  {item["reason"]} | {item["doc"]}')

    if not execute:
        print('\n[预演结束] 确认无误后加 --execute 正式迁移。')
        return

    if conflicts:
        print('\n存在唯一性冲突，已阻止正式写入。请先清理老库冲突数据后重试。')
        sys.exit(1)

    # 正式批量 upsert
    from pymongo import UpdateOne
    operations = [
        UpdateOne({upsert_key: doc[upsert_key]}, {'$set': doc}, upsert=True)
        for doc in converted
    ]
    inserted = updated = 0
    for i in range(0, len(operations), batch_size):
        result = target_col.bulk_write(operations[i:i + batch_size], ordered=False)
        inserted += len(result.upserted_ids or {})
        updated += result.modified_count
    print(f'\n[迁移完成] 新增 {inserted} 条，更新 {updated} 条，跳过 {len(report["invalid_docs"])} 条。')
    print('建议：迁移后在新库执行 count、随机抽样比对，并验证登录链路（微信/抖音/手机号）正常。')


# ---------------------------------------------------------------------------
# merge_into：把源集合文档作为元素回填进目标集合某文档的数组字段
# 用途：老 engraving_reports（独立集合） -> 新 engrave.report（数组合入主表）
# 幂等：过滤条件带 array.item_key $ne，重跑不会重复 push
# ---------------------------------------------------------------------------
def cmd_merge(
    source_docs: List[Dict[str, Any]],
    target_col: Collection,
    rule: Dict[str, Any],
    execute: bool,
    batch_size: int,
) -> None:
    cfg = rule['merge_into']
    local_key = cfg['local_key']
    foreign_key = cfg['foreign_key']
    array_field = cfg['array_field']
    item_key = cfg['item_key']
    item_fields = cfg.get('item_fields', [])
    item_rename = cfg.get('item_rename', {})
    set_flags = cfg.get('set_flags', {})

    print(f'\n===== 回填：engraving_reports -> {target_col.name}.{array_field} | 老库 {len(source_docs)} 条 | 模式: {"正式写入" if execute else "预演(不写库)"} =====')

    groups: Dict[str, List[Dict[str, Any]]] = {}
    skipped_no_fk = 0
    skipped_no_item_key = 0
    for doc in source_docs:
        fk_value = str(doc.get(local_key, '') or '').strip()
        if not fk_value:
            skipped_no_fk += 1
            continue
        item: Dict[str, Any] = {}
        for field in item_fields:
            value = doc.get(field)
            if value not in ('', None, [], {}):
                item[field] = value
        for old_field, new_field in item_rename.items():
            value = doc.get(old_field)
            if value not in ('', None, [], {}):
                item[new_field] = value
        if not str(item.get(item_key, '') or '').strip():
            skipped_no_item_key += 1
            continue
        groups.setdefault(fk_value, []).append(item)

    total_items = sum(len(items) for items in groups.values())
    foreign_keys = list(groups.keys())

    # 目标主表中存在的关联键
    existing_keys: set = set()
    if foreign_keys:
        for doc in target_col.find({foreign_key: {'$in': foreign_keys}}, {foreign_key: 1}):
            existing_keys.add(str(doc.get(foreign_key, '') or '').strip())
    missing_keys = [key for key in foreign_keys if key not in existing_keys]
    missing_items = sum(len(groups[key]) for key in missing_keys)

    print(f'有效举报元素: {total_items} 条，归属主表图片 {len(foreign_keys)} 张')
    print(f'主表存在可回填: {len(foreign_keys) - len(missing_keys)} 张图片 / {total_items - missing_items} 条举报')
    if skipped_no_fk or skipped_no_item_key:
        print(f'跳过: 缺 {local_key} {skipped_no_fk} 条，缺 {item_key} {skipped_no_item_key} 条')
    if missing_keys:
        print(f'\n[警告] {len(missing_keys)} 张图片在新库 {target_col.name} 中不存在（图片可能已删），')
        print(f'       涉及 {missing_items} 条举报无法回填，示例 image_id：{missing_keys[:5]}')

    if not execute:
        print('\n[预演结束] 确认无误后加 --execute 正式回填（可重复执行，已存在的 report_id 不会重复写入）。')
        return

    from pymongo import UpdateOne
    operations = []
    for fk_value, items in groups.items():
        if fk_value not in existing_keys:
            continue
        for item in items:
            operations.append(UpdateOne(
                {
                    foreign_key: fk_value,
                    f'{array_field}.{item_key}': {'$ne': item[item_key]},
                },
                {
                    '$push': {array_field: item},
                    '$set': dict(set_flags),
                },
                upsert=False,
            ))

    matched = 0
    for i in range(0, len(operations), batch_size):
        result = target_col.bulk_write(operations[i:i + batch_size], ordered=False)
        matched += result.matched_count
    print(f'\n[回填完成] 实际新写入举报 {matched} 条（已存在的 report_id 自动跳过），主表图片置 {set_flags}。')


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
def main() -> None:
    load_env_file()
    parser = argparse.ArgumentParser(description='老库 -> 新库数据迁移工具')
    parser.add_argument('command', choices=['probe', 'migrate'], help='probe=探测老库字段；migrate=迁移')
    parser.add_argument('collection', choices=sorted(COLLECTION_RULES.keys()), help='要处理的集合')
    parser.add_argument('--source-uri', default=os.getenv('SOURCE_MONGODB_URI', ''), help='老库 Mongo URI')
    parser.add_argument('--source-db', default=os.getenv('SOURCE_MONGODB_DB_NAME', ''), help='老库名')
    parser.add_argument('--target-uri', default=os.getenv('MONGODB_URI', ''), help='新库 Mongo URI（默认取 .env）')
    parser.add_argument('--target-db', default=os.getenv('MONGODB_DB_NAME', 'qingshi_dev'), help='新库名（默认 qingshi_dev）')
    parser.add_argument('--execute', action='store_true', help='正式写入（不加则只预演）')
    parser.add_argument('--sample-size', type=int, default=2000, help='probe 采样条数')
    parser.add_argument('--batch-size', type=int, default=200, help='bulk_write 批大小')
    args = parser.parse_args()

    if not args.source_uri or not args.source_db:
        print('错误：必须提供老库连接，用 --source-uri / --source-db 或环境变量 SOURCE_MONGODB_URI / SOURCE_MONGODB_DB_NAME')
        sys.exit(2)
    if args.command == 'migrate' and (not args.target_uri):
        print('错误：未找到新库连接（.env 的 MONGODB_URI 或 --target-uri）')
        sys.exit(2)

    print(f'连接老库：{args.source_db}')
    src_client, src_db = make_client(args.source_uri, args.source_db)
    try:
        source_col = src_db[args.collection]
        if args.command == 'probe':
            cmd_probe(source_col, args.sample_size)
            return

        print(f'连接新库：{args.target_db}')
        tgt_client, tgt_db = make_client(args.target_uri, args.target_db)
        try:
            rule = COLLECTION_RULES[args.collection]
            target_col = tgt_db[rule['target_collection']]
            cmd_migrate(source_col, target_col, rule, args.execute, args.batch_size)
        finally:
            tgt_client.close()
    finally:
        src_client.close()


if __name__ == '__main__':
    main()
