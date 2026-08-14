"""homepage 模块业务逻辑层

完全自包含，不修改其他模块代码。仅 import 复用：
- shared 层通用能力（鉴权/响应/时间/UID/用户查询）
- profile.service 的微信支付通用工具函数（只读 import，不修改 profile 模块）
- config 的 OSS/微信支付配置常量
"""
import base64
import hashlib
import hmac
import io
import json
import re
import secrets
import time
import zipfile
from typing import Any, Dict, List, Optional, Tuple

import requests

from config import (
    OSS_ACCESS_KEY_ID,
    OSS_ACCESS_KEY_SECRET,
    OSS_BUCKET,
    OSS_ENDPOINT,
    OSS_PUBLIC_BASE_URL,
    WX_APPID,
    WX_PAY_MCHID,
    WX_PAY_NOTIFY_URL,
    DEEPSEEK_API_KEY,
    DEEPSEEK_API_BASE_URL,
    DEEPSEEK_MODEL,
)
from shared.time_utils import format_time_text, format_ymdhms_for_id, now_ts
from shared.uid_utils import (
    generate_message_id,
    generate_upload_file_id,
    is_tmp_user_uid,
    is_normal_user_uid,
    is_valid_user_uid,
)
from shared.file_lifecycle import (
    cleanup_upload_files_and_release_quota as batch_cleanup_upload_files,
    get_or_init_user_storage_quota,
)
from shared.user_lookup import can_manage_target_user, get_userinfo_by_uid
from modules.common.service import (
    build_oss_public_url,
    delete_oss_object,
    extract_file_extension,
    normalize_media_type,
)
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger

# 只读复用 profile 模块的微信支付通用工具函数（不修改 profile 模块）
from modules.profile.service import (
    validate_wechat_pay_runtime_config,
    build_wechat_pay_authorization,
    build_wechat_pay_client_params,
    decrypt_wechat_pay_resource,
    verify_wechat_pay_callback_signature,
)

# AI 审核：复用 ai.service 的分析调用（若模块存在），否则走本文件同参数直连
try:
    from modules.ai.service import call_deepseek_analysis as _shared_call_deepseek_analysis  # type: ignore
except Exception:  # pragma: no cover
    _shared_call_deepseek_analysis = None  # type: ignore


logger = get_logger('HOMEPAGE_SERVICE')


# ============================================================
# 模块配置常量（自包含，不污染 config.py）
# ============================================================

HOMEPAGE_SPACE_PRICE_FEN = 1000  # 空间配额 10 元 = 1000 分
HOMEPAGE_AUDIT_PRICE_FEN = 100  # 审核配额 1 元 = 100 分
HOMEPAGE_DEFAULT_SPACE_QUOTA = 1  # 默认空间配额
HOMEPAGE_DEFAULT_AUDIT_QUOTA = 2  # 默认每月免费审核配额
HOMEPAGE_QUOTA_SCHEMA_VERSION = 2  # 配额记录结构版本号，用于旧记录迁移
HOMEPAGE_MAX_ZIP_SIZE = 3 * 1024 * 1024  # ZIP 文件 ≤ 3M
HOMEPAGE_MAX_UNPACKED_SIZE = 5 * 1024 * 1024  # 解压后 ≤ 5M
HOMEPAGE_AGREEMENT_VERSION = '1.0.0'
HOMEPAGE_REPORT_AUTO_OFFLINE_THRESHOLD = 3

# 外联白名单（首版只允许 OSS 域名）
_HOMEPAGE_OSS_HOST = ''
if OSS_PUBLIC_BASE_URL:
    _HOMEPAGE_OSS_HOST = OSS_PUBLIC_BASE_URL.split('://', 1)[-1].split('/', 1)[0]
elif OSS_ENDPOINT and OSS_BUCKET:
    _endpoint = OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')
    _HOMEPAGE_OSS_HOST = f'{OSS_BUCKET}.{_endpoint}'

HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS = [_HOMEPAGE_OSS_HOST] if _HOMEPAGE_OSS_HOST else []
# 【公开可信的静态资源 CDN/字体/图标/JS 库域名】
# 这些域名由正规机构维护，只提供纯静态资源文件（CSS/JS/字体/图标），不涉及用户追踪、广告或外部接口调用。
# 用户打包时若由于生产构建未内联这些资源而引用了下列域名，静态阶段直接放行，不算"未知外链"交给 AI。
_HOMEPAGE_TRUSTED_CDN_DOMAINS = [
    # Google Fonts / 字体
    'fonts.googleapis.com',
    'fonts.gstatic.com',
    # Font Awesome 官方 CDN
    'use.fontawesome.com',
    'kit.fontawesome.com',
    'cdn.fontawesome.com',
    'pro.fontawesome.com',
    # 公共 JS/CSS CDN
    'cdn.jsdelivr.net',
    'unpkg.com',
    'cdnjs.cloudflare.com',
    'cdn.bootcss.com',
    'cdn.bootcdn.net',
    'lib.baomitu.com',
    'staticfile.org',
    'cdn.staticfile.org',
    'upcdn.b0.upaiyun.com',
    # Tailwind
    'cdn.tailwindcss.com',
    # 阿里/字节等国内字体与图标
    'at.alicdn.com',
    'img.alicdn.com',
    'iconfont.cn',
    'lf1-cdn-tos.bytegoofy.com',
    'lf3-cdn-tos.bytegoofy.com',
    'lf6-cdn-tos.bytegoofy.com',
    'lf9-cdn-tos.bytegoofy.com',
]
HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS = HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS + _HOMEPAGE_TRUSTED_CDN_DOMAINS

# 外联扫描"豁免域名"：仅用于命名空间/DTD/协议声明等非资源类的 URL（不会真的请求），不代表业务允许其资源外链
# 同时包含常见 JS 库注释/license header 里会出现的域名（这些域名不会作为资源被加载，只是注释引用）
_HOMEPAGE_EXEMPT_DECLARATION_DOMAINS = {
    # XML/HTML 命名空间
    'www.w3.org',
    'w3.org',
    'www.w3.org/1999/xhtml',
    'www.w3.org/1999/xlink',
    'www.w3.org/2000/svg',
    'www.w3.org/XML/1998/namespace',
    'schemas.openxmlformats.org',
    'purl.org',
    'xmlns.com',
    'ns.adobe.com',
    'www.idpf.org',
    # 常见 JS 库注释 / license header 里出现的域名（不是资源请求）
    'github.com',
    'raw.githubusercontent.com',
    'react.dev',
    'reactjs.org',
    'reactrouter.com',
    'vuejs.org',
    'vitejs.dev',
    'developer.mozilla.org',
    'tc39.es',
    'nodejs.org',
    'npmjs.com',
    'www.npmjs.com',
    'unpkg.com',
    'registry.npmjs.org',
    'opensource.org',
    'www.apache.org',
    'mit-license.org',
    'spdx.org',
}

# 危险 API 模式（静态扫描命中即拒绝）
HOMEPAGE_FORBIDDEN_PATTERNS = [
    r'eval\s*\(',
    r'new\s+Function\s*\(',
    r'document\s*\.\s*cookie',
    r'window\s*\.\s*localStorage',
    r'window\s*\.\s*sessionStorage',
    r'localStorage\s*\[',
    r'sessionStorage\s*\[',
    r'top\s*\.\s*location',
    r'window\s*\.\s*opener',
    r'window\s*\.\s*parent',
    r'parent\s*\.\s*location',
    r'document\s*\.\s*referrer',
    r'XMLHttpRequest\s*\.\s*prototype',
    r'fetch\s*\(\s*["\']https?:',  # 禁止直接 fetch 外部 URL
    r'new\s+WebSocket\s*\(',
    r'navigator\s*\.\s*sendBeacon',
]

# 用户协议正文
HOMEPAGE_AGREEMENT_CONTENT = """个人主页空间用户协议

【硬性条件 - 违反即拒绝审核】
1. 不允许外链媒体：禁止任何第三方图片/字体/CDN/JS/CSS，包括但不限于 Unsplash、Picsum、Google Fonts、Font Awesome CDN、unpkg、jsdelivr、cdnjs
2. 仅允许两类图片来源：(a) ZIP 包内本地资源，用相对路径引用；(b) 注入数据中 owner.avatar_url 或 events[].media_list[].url 提供的本小程序域名图片
3. SVG 的 xmlns="http://www.w3.org/2000/svg" 等命名空间声明可以保留（非资源请求），但 SVG 内 <image href>、<use href>、<feImage> 等节点仍然不得引用外部域名
4. 不允许涉黄、涉政、涉暴、涉毒等内容
5. 不允许携带恶意代码（eval/Function/document.cookie/localStorage/sessionStorage/parent/top/opener/referrer 等）
6. 全站强制 CSP 安全头运行层拦截，禁止跳转外部，禁止 fetch/XHR 外部 URL，禁止 WebSocket/sendBeacon
7. 不得使用 localStorage / sessionStorage / cookie
8. 文件大小：单次上传 ZIP ≤2M，解压后总体积 ≤5M
9. 入口文件必须为 index.html

【数据获取方式】
- 监听 window 'message' 事件，type === 'qingshi:init' 时获取数据
- 数据来源为你绑定的生涯分享页（share_id）
- 数据包含 owner 信息和 events 事件列表
- 不要自行请求外部 API，只使用注入的数据

【配额说明】
- 新用户默认拥有 1 个空间配额
- 审核配额每月赠送 2 次免费额度，月初自动重置
- 空间配额 ¥10/个：用于创建个人主页
- 审核配额 ¥1/次：免费额度用完后需充值，充值的审核额度永久有效
- 配额用完可单独充值，互不影响

【违规处理】
- 审核不通过将通知原因，可修改后重新提交审核
- 上线后被举报达 3 次将自动下线人工复审
- 严重违规将删除主页且不退还已消耗配额"""


# ============================================================
# ID 生成器（自包含，不修改 uid_utils.py）
# ============================================================

def generate_homepage_id() -> str:
    return f"home_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_audit_log_id() -> str:
    return f"homepage_audit_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_report_id() -> str:
    return f"homepage_report_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_agreement_id() -> str:
    return f"homepage_agreement_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_pay_order_no() -> str:
    return f"HP{format_ymdhms_for_id()}{secrets.randbelow(9000) + 1000}"


# ============================================================
# OSS 工具（自包含 HMAC 签名下载/上传）
# ============================================================

def _get_oss_host() -> str:
    if OSS_PUBLIC_BASE_URL:
        return OSS_PUBLIC_BASE_URL.rstrip('/')
    if OSS_ENDPOINT.startswith('http://') or OSS_ENDPOINT.startswith('https://'):
        if '.aliyuncs.com' not in OSS_ENDPOINT:
            return f"{OSS_ENDPOINT.rstrip('/')}/{OSS_BUCKET}"
        return f"https://{OSS_BUCKET}.{OSS_ENDPOINT.split('://', 1)[1].rstrip('/')}"
    return f'https://{OSS_BUCKET}.{OSS_ENDPOINT}'


def _build_oss_auth_header(method: str, object_key: str, date_text: str,
                           content_md5: str = '', content_type: str = '',
                           oss_headers: Optional[Dict[str, str]] = None) -> str:
    """构建 OSS V1 签名 Authorization 头（支持 x-oss-* 规范头，用于 ACL、存储类型等）"""
    canonical_resource = f"/{OSS_BUCKET}/{str(object_key or '').lstrip('/')}"
    # 规范化 x-oss 头：键全部转小写，按字典序排序，合并成 "key:value\n" 拼到 canonical_string 前
    oss_lines: List[str] = []
    if oss_headers:
        for raw_key in oss_headers:
            key_lower = str(raw_key).lower()
            if key_lower.startswith('x-oss-'):
                value = str(oss_headers[raw_key] or '').strip()
                oss_lines.append(f'{key_lower}:{value}')
    oss_lines.sort()
    oss_canonical = ''.join([line + '\n' for line in oss_lines])
    canonical_string = f'{method}\n{content_md5}\n{content_type}\n{date_text}\n{oss_canonical}{canonical_resource}'
    signature = base64.b64encode(
        hmac.new(OSS_ACCESS_KEY_SECRET.encode('utf-8'),
                 canonical_string.encode('utf-8'),
                 hashlib.sha1).digest()
    ).decode('utf-8')
    return f'OSS {OSS_ACCESS_KEY_ID}:{signature}'


def _build_oss_http_date() -> str:
    return time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())


def download_oss_object(object_key: str) -> Dict[str, Any]:
    """从 OSS 下载文件内容"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not OSS_ACCESS_KEY_ID or not OSS_ACCESS_KEY_SECRET or not OSS_BUCKET:
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    date_text = _build_oss_http_date()
    auth_header = _build_oss_auth_header('GET', safe_key, date_text)
    request_url = f"{_get_oss_host().rstrip('/')}/{safe_key}"
    try:
        response = requests.get(request_url, headers={'Date': date_text, 'Authorization': auth_header}, timeout=30)
        if response.status_code != 200:
            return {'success': False, 'message': f'OSS 下载失败 status={response.status_code}'}
        return {'success': True, 'message': 'OSS 下载成功', 'data': {'content': response.content}}
    except Exception as error:
        logger.exception('OSS 下载异常 | object_key=%s', safe_key)
        return {'success': False, 'message': f'OSS 下载异常: {error}'}


def upload_oss_object(object_key: str, content: bytes, content_type: str = 'application/octet-stream',
                      acl: str = 'public-read') -> Dict[str, Any]:
    """上传文件到 OSS

    默认显式设置 ACL=public-read：
    - 即使 Bucket 的默认 ACL 是 private，上传的静态资源（CSS/JS/图片/HTML）也能匿名 GET。
    - 签名会包含 x-oss-object-acl，符合阿里云 OSS V1 鉴权规范。
    """
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not OSS_ACCESS_KEY_ID or not OSS_ACCESS_KEY_SECRET or not OSS_BUCKET:
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    content_md5 = base64.b64encode(hashlib.md5(content).digest()).decode('utf-8')
    date_text = _build_oss_http_date()
    # OSS x-oss-* 规范头：显式写 public-read ACL + 允许缓存
    oss_headers: Dict[str, str] = {
        'x-oss-object-acl': (acl or 'public-read').strip(),
        'x-oss-cache-control': 'max-age=31536000, immutable',
    }
    auth_header = _build_oss_auth_header('PUT', safe_key, date_text, content_md5, content_type, oss_headers)
    request_url = f"{_get_oss_host().rstrip('/')}/{safe_key}"
    request_headers: Dict[str, str] = {
        'Date': date_text,
        'Authorization': auth_header,
        'Content-Type': content_type,
        'Content-MD5': content_md5,
        'Cache-Control': 'max-age=31536000, immutable',
    }
    request_headers.update(oss_headers)
    try:
        response = requests.put(
            request_url,
            data=content,
            headers=request_headers,
            timeout=30,
        )
        if response.status_code not in (200, 204):
            return {'success': False, 'message': f'OSS 上传失败 status={response.status_code}'}
        return {'success': True, 'message': 'OSS 上传成功', 'data': {'object_key': safe_key}}
    except Exception as error:
        logger.exception('OSS 上传异常 | object_key=%s', safe_key)
        return {'success': False, 'message': f'OSS 上传异常: {error}'}


def _guess_content_type(file_path: str) -> str:
    ext = file_path.rsplit('.', 1)[-1].lower() if '.' in file_path else ''
    mapping = {
        'html': 'text/html; charset=utf-8',
        'htm': 'text/html; charset=utf-8',
        'css': 'text/css; charset=utf-8',
        'js': 'application/javascript; charset=utf-8',
        'mjs': 'application/javascript; charset=utf-8',
        'json': 'application/json; charset=utf-8',
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'gif': 'image/gif',
        'svg': 'image/svg+xml',
        'webp': 'image/webp',
        'ico': 'image/x-icon',
        'woff': 'font/woff',
        'woff2': 'font/woff2',
        'ttf': 'font/ttf',
        'eot': 'application/vnd.ms-fontobject',
        'otf': 'font/otf',
        'mp4': 'video/mp4',
        'webm': 'video/webm',
        'mp3': 'audio/mpeg',
        'wav': 'audio/wav',
        'txt': 'text/plain; charset=utf-8',
        'map': 'application/json; charset=utf-8',
    }
    return mapping.get(ext, 'application/octet-stream')


# ============================================================
# 协议
# ============================================================

def get_agreement() -> Dict[str, Any]:
    return {
        'success': True,
        'message': '获取协议成功',
        'data': {
            'agreement_version': HOMEPAGE_AGREEMENT_VERSION,
            'content': HOMEPAGE_AGREEMENT_CONTENT,
            'space_price_fen': HOMEPAGE_SPACE_PRICE_FEN,
            'space_price_yuan': HOMEPAGE_SPACE_PRICE_FEN / 100,
            'audit_price_fen': HOMEPAGE_AUDIT_PRICE_FEN,
            'audit_price_yuan': HOMEPAGE_AUDIT_PRICE_FEN / 100,
            'default_space_quota': HOMEPAGE_DEFAULT_SPACE_QUOTA,
            'default_audit_quota': HOMEPAGE_DEFAULT_AUDIT_QUOTA,
            'max_zip_size': HOMEPAGE_MAX_ZIP_SIZE,
            'max_unpacked_size': HOMEPAGE_MAX_UNPACKED_SIZE,
        },
    }


def confirm_agreement(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    now_text = format_time_text()
    agreement_id = f"agree_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"
    # upsert：同一 uid + 同一 version 只保留一条
    # 注意：agreement_id 只在首次插入时设置，避免重复更新导致唯一索引错位
    update_data = {
        '$set': {
            'uid': safe_uid,
            'agreement_version': HOMEPAGE_AGREEMENT_VERSION,
            'confirmed_at': now_text,
        },
        '$setOnInsert': {
            'agreement_id': agreement_id,
            'created_at': now_text,
        },
    }
    update_result = db_operator.update_one(
        'homepage_agreements',
        {'uid': safe_uid, 'agreement_version': HOMEPAGE_AGREEMENT_VERSION},
        update_data,
        upsert=True,
        use_set=False,
    )
    if not update_result.get('success'):
        return {'success': False, 'message': '确认协议失败'}
    return {'success': True, 'message': '协议确认成功', 'data': {'confirmed_at': now_text}}


def has_confirmed_latest_agreement(uid: str) -> bool:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return False
    find_result = db_operator.find_one(
        'homepage_agreements',
        {'uid': safe_uid, 'agreement_version': HOMEPAGE_AGREEMENT_VERSION},
    )
    return bool(find_result.get('success') and find_result.get('data'))


# ============================================================
# 配额 + 充值
# ============================================================

def _current_month_text() -> str:
    """返回当前月份字符串，如 '2026-08'"""
    return time.strftime('%Y-%m', time.localtime())


def _migrate_quota_record(safe_uid: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """迁移旧版配额记录到当前结构

    v1（旧）: space_used/space_total(默认 0/0), audit_used/audit_total(默认 0/0)
    v2（新）: space_used/space_total(默认 1), audit_free_*(每月2次), audit_paid_*(永久)

    迁移规则：
    - 空间：旧记录 space_total=0 且 space_used=0 时补发默认配额 1
    - 审核：旧字段 audit_used/audit_total 迁移为 audit_paid_used/audit_paid_total（保留已充值额度）
    - 免费审核：初始化为本月 0/2
    - 写入 quota_schema_version=2，避免重复迁移
    """
    schema_version = int(data.get('quota_schema_version', 0) or 0)
    if schema_version >= HOMEPAGE_QUOTA_SCHEMA_VERSION:
        return data

    now_text = format_time_text()
    current_month = _current_month_text()
    update_fields: Dict[str, Any] = {
        'quota_schema_version': HOMEPAGE_QUOTA_SCHEMA_VERSION,
        'updated_at': now_text,
    }

    # 1. 空间配额：旧记录从未发放过默认配额（space_total=0 且 space_used=0）时补发
    space_total = int(data.get('space_total', 0) or 0)
    space_used = int(data.get('space_used', 0) or 0)
    if space_total == 0 and space_used == 0:
        update_fields['space_total'] = HOMEPAGE_DEFAULT_SPACE_QUOTA
        data['space_total'] = HOMEPAGE_DEFAULT_SPACE_QUOTA

    # 2. 审核配额：迁移旧字段 audit_used/audit_total 到 audit_paid_used/audit_paid_total
    has_old_audit_fields = 'audit_used' in data or 'audit_total' in data
    if has_old_audit_fields:
        old_audit_used = int(data.get('audit_used', 0) or 0)
        old_audit_total = int(data.get('audit_total', 0) or 0)
        update_fields['audit_paid_used'] = old_audit_used
        update_fields['audit_paid_total'] = old_audit_total
        data['audit_paid_used'] = old_audit_used
        data['audit_paid_total'] = old_audit_total

    # 3. 初始化每月免费审核额度（旧记录没有这些字段）
    if 'audit_free_used' not in data:
        update_fields['audit_free_used'] = 0
        data['audit_free_used'] = 0
    if 'audit_free_total' not in data:
        update_fields['audit_free_total'] = HOMEPAGE_DEFAULT_AUDIT_QUOTA
        data['audit_free_total'] = HOMEPAGE_DEFAULT_AUDIT_QUOTA
    if 'audit_free_month' not in data or not str(data.get('audit_free_month', '') or '').strip():
        update_fields['audit_free_month'] = current_month
        data['audit_free_month'] = current_month

    # 4. 兜底：确保 audit_paid_* 字段存在
    if 'audit_paid_used' not in data:
        update_fields['audit_paid_used'] = 0
        data['audit_paid_used'] = 0
    if 'audit_paid_total' not in data:
        update_fields['audit_paid_total'] = 0
        data['audit_paid_total'] = 0

    db_operator.update_one('homepage_quota', {'uid': safe_uid}, update_fields, upsert=False, use_set=True)
    logger.info('配额记录迁移完成 | uid=%s | from_version=%s | to_version=%s', safe_uid, schema_version, HOMEPAGE_QUOTA_SCHEMA_VERSION)
    return data


def _normalize_audit_quota(data: Dict[str, Any]) -> Dict[str, Any]:
    """从数据库记录归一化审核配额字段，并处理跨月重置"""
    current_month = _current_month_text()
    audit_free_total = HOMEPAGE_DEFAULT_AUDIT_QUOTA
    audit_free_used = int(data.get('audit_free_used', 0) or 0)
    audit_free_month = str(data.get('audit_free_month', '') or '').strip()
    # 跨月重置免费额度
    if audit_free_month != current_month:
        audit_free_used = 0
        audit_free_month = current_month
    audit_paid_used = int(data.get('audit_paid_used', 0) or 0)
    audit_paid_total = int(data.get('audit_paid_total', 0) or 0)
    return {
        'audit_free_total': audit_free_total,
        'audit_free_used': audit_free_used,
        'audit_free_month': audit_free_month,
        'audit_paid_used': audit_paid_used,
        'audit_paid_total': audit_paid_total,
    }


def get_or_init_quota(uid: str) -> Dict[str, Any]:
    """获取或初始化用户配额

    返回字段：
    - space_used / space_total: 空间配额（充值永久）
    - audit_free_used / audit_free_total / audit_free_month: 每月免费审核配额（默认 2 次/月，跨月重置）
    - audit_paid_used / audit_paid_total: 充值审核配额（永久有效，不重置）

    新用户默认拥有 1 个空间配额。
    """
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {
            'space_used': 0,
            'space_total': 0,
            'audit_free_used': 0,
            'audit_free_total': HOMEPAGE_DEFAULT_AUDIT_QUOTA,
            'audit_free_month': _current_month_text(),
            'audit_paid_used': 0,
            'audit_paid_total': 0,
        }
    find_result = db_operator.find_one('homepage_quota', {'uid': safe_uid})
    if find_result.get('success') and find_result.get('data'):
        data = find_result['data']
        # 1. 迁移旧版记录到当前结构（幂等，已迁移则跳过）
        data = _migrate_quota_record(safe_uid, data)
        # 2. 归一化审核配额，处理跨月重置
        audit = _normalize_audit_quota(data)
        # 若跨月，更新数据库中的免费额度状态
        if audit['audit_free_month'] != str(data.get('audit_free_month', '') or '').strip():
            now_text = format_time_text()
            db_operator.update_one('homepage_quota', {'uid': safe_uid}, {
                'audit_free_used': 0,
                'audit_free_month': audit['audit_free_month'],
                'updated_at': now_text,
            }, upsert=False, use_set=True)
        return {
            'space_used': int(data.get('space_used', 0) or 0),
            'space_total': int(data.get('space_total', 0) or 0),
            **audit,
        }
    # 初始化配额记录
    now_text = format_time_text()
    init_document = {
        'uid': safe_uid,
        'quota_schema_version': HOMEPAGE_QUOTA_SCHEMA_VERSION,
        'space_used': 0,
        'space_total': HOMEPAGE_DEFAULT_SPACE_QUOTA,
        'audit_free_used': 0,
        'audit_free_total': HOMEPAGE_DEFAULT_AUDIT_QUOTA,
        'audit_free_month': _current_month_text(),
        'audit_paid_used': 0,
        'audit_paid_total': 0,
        'created_at': now_text,
        'updated_at': now_text,
    }
    init_result = db_operator.update_one('homepage_quota', {'uid': safe_uid}, init_document, upsert=True, use_set=True)
    if not init_result.get('success'):
        logger.error('配额记录初始化失败 | uid=%s | result=%s', safe_uid, init_result)
        raise RuntimeError(f'配额记录初始化失败: {init_result.get("message") or "unknown"}')
    return {
        'space_used': 0,
        'space_total': HOMEPAGE_DEFAULT_SPACE_QUOTA,
        'audit_free_used': 0,
        'audit_free_total': HOMEPAGE_DEFAULT_AUDIT_QUOTA,
        'audit_free_month': _current_month_text(),
        'audit_paid_used': 0,
        'audit_paid_total': 0,
    }


def get_quota(uid: str) -> Dict[str, Any]:
    quota = get_or_init_quota(uid)
    space_remaining = max(0, quota['space_total'] - quota['space_used'])
    audit_free_remaining = max(0, quota['audit_free_total'] - quota['audit_free_used'])
    audit_paid_remaining = max(0, quota['audit_paid_total'] - quota['audit_paid_used'])
    audit_total_remaining = audit_free_remaining + audit_paid_remaining
    audit_used = quota['audit_free_used'] + quota['audit_paid_used']
    audit_total = quota['audit_free_total'] + quota['audit_paid_total']
    return {
        'success': True,
        'message': '获取配额成功',
        'data': {
            # 空间配额
            'space_used': quota['space_used'],
            'space_total': quota['space_total'],
            'space_remaining': space_remaining,
            # 审核配额 - 每月免费
            'audit_free_used': quota['audit_free_used'],
            'audit_free_total': quota['audit_free_total'],
            'audit_free_remaining': audit_free_remaining,
            'audit_month': quota['audit_free_month'],
            # 审核配额 - 充值
            'audit_paid_used': quota['audit_paid_used'],
            'audit_paid_total': quota['audit_paid_total'],
            'audit_paid_remaining': audit_paid_remaining,
            # 审核配额 - 合计
            'audit_used': audit_used,
            'audit_total': audit_total,
            'audit_remaining': audit_total_remaining,
            # 价格
            'space_price_fen': HOMEPAGE_SPACE_PRICE_FEN,
            'space_price_yuan': HOMEPAGE_SPACE_PRICE_FEN / 100,
            'audit_price_fen': HOMEPAGE_AUDIT_PRICE_FEN,
            'audit_price_yuan': HOMEPAGE_AUDIT_PRICE_FEN / 100,
        },
    }


def create_recharge_order(uid: str, payer_id: str, quota_type: str = 'space', quota_count: int = 1) -> Dict[str, Any]:
    """创建充值订单

    :param quota_type: 'space' 空间配额(¥10/个) 或 'audit' 审核配额(¥1/次)
    :param quota_count: 充值数量
    """
    safe_uid = str(uid or '').strip()
    safe_payer_id = str(payer_id or '').strip()
    safe_quota_type = str(quota_type or 'space').strip().lower()
    safe_quota_count = max(1, int(quota_count or 1))
    if safe_quota_type not in ('space', 'audit'):
        return {'success': False, 'message': '配额类型不合法'}
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    runtime_result = validate_wechat_pay_runtime_config()
    if not runtime_result.get('success'):
        return runtime_result
    private_key_text = runtime_result['data']['private_key_text']
    if not safe_payer_id:
        return {'success': False, 'message': '当前账号缺少微信支付身份标识'}

    unit_price_fen = HOMEPAGE_SPACE_PRICE_FEN if safe_quota_type == 'space' else HOMEPAGE_AUDIT_PRICE_FEN
    total_amount_fen = unit_price_fen * safe_quota_count
    quota_label = '空间配额' if safe_quota_type == 'space' else '审核配额'

    now_text = format_time_text()
    order_no = generate_homepage_pay_order_no()
    order_document = {
        'order_no': order_no,
        'uid': safe_uid,
        'quota_type': safe_quota_type,
        'unit_price_fen': unit_price_fen,
        'amount_fen': total_amount_fen,
        'quota_count': safe_quota_count,
        'status': 'pending',
        'quota_granted': False,  # 配额是否已发放（幂等兜底：paid 但 quota_granted=false 时 repair 仍可补发）
        'pay_channel': 'wx_jsapi',
        'prepay_id': '',
        'transaction_id': '',
        'paid_at': '',
        'pay_error_message': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_result = db_operator.insert_one('homepage_pay_orders', order_document)
    if not insert_result.get('success'):
        return {'success': False, 'message': '创建充值订单失败'}

    request_path = '/v3/pay/transactions/jsapi'
    body_data = {
        'appid': WX_APPID,
        'mchid': WX_PAY_MCHID,
        'description': f'青史小程序-个人主页{quota_label}',
        'out_trade_no': order_no,
        'notify_url': WX_PAY_NOTIFY_URL,
        'amount': {'total': total_amount_fen, 'currency': 'CNY'},
        'payer': {'openid': safe_payer_id},
    }
    body_text = json.dumps(body_data, ensure_ascii=False, separators=(',', ':'))
    headers = build_wechat_pay_authorization('POST', request_path, body_text, private_key_text)
    try:
        response = requests.post(
            f'https://api.mch.weixin.qq.com{request_path}',
            data=body_text.encode('utf-8'),
            headers=headers,
            timeout=10,
        )
        response_data = response.json() if response.content else {}
    except Exception:
        logger.exception('微信支付下单请求失败 | order_no=%s', order_no)
        return {'success': False, 'message': '微信支付下单请求失败'}
    if response.status_code not in (200, 201):
        logger.error('微信支付下单失败 | order_no=%s | response=%s', order_no, response_data)
        return {'success': False, 'message': str(response_data.get('message') or response_data.get('code') or '微信支付下单失败')}
    prepay_id = str(response_data.get('prepay_id', '')).strip()
    if not prepay_id:
        return {'success': False, 'message': '微信支付未返回 prepay_id'}
    client_params = build_wechat_pay_client_params(prepay_id, private_key_text)
    db_operator.update_one('homepage_pay_orders', {'order_no': order_no}, {
        'prepay_id': prepay_id,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    return {
        'success': True,
        'message': '充值下单成功',
        'data': {'order_no': order_no, 'client_params': client_params},
    }


def create_douyin_recharge_order(uid: str, payer_id: str, quota_type: str = 'space', quota_count: int = 1) -> Dict[str, Any]:
    """创建抖音支付充值订单"""
    from shared.douyin_pay import create_douyin_pay_order, build_douyin_pay_client_params

    safe_uid = str(uid or '').strip()
    safe_payer_id = str(payer_id or '').strip()
    safe_quota_type = str(quota_type or 'space').strip().lower()
    safe_quota_count = max(1, int(quota_count or 1))
    if safe_quota_type not in ('space', 'audit'):
        return {'success': False, 'message': '配额类型不合法'}
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    if not safe_payer_id:
        return {'success': False, 'message': '当前账号缺少抖音支付身份标识'}

    unit_price_fen = HOMEPAGE_SPACE_PRICE_FEN if safe_quota_type == 'space' else HOMEPAGE_AUDIT_PRICE_FEN
    total_amount_fen = unit_price_fen * safe_quota_count
    quota_label = '空间配额' if safe_quota_type == 'space' else '审核配额'

    now_text = format_time_text()
    order_no = generate_homepage_pay_order_no()
    order_document = {
        'order_no': order_no,
        'uid': safe_uid,
        'quota_type': safe_quota_type,
        'unit_price_fen': unit_price_fen,
        'amount_fen': total_amount_fen,
        'quota_count': safe_quota_count,
        'status': 'pending',
        'quota_granted': False,
        'pay_channel': 'dy_jsapi',
        'prepay_id': '',
        'transaction_id': '',
        'paid_at': '',
        'pay_error_message': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_result = db_operator.insert_one('homepage_pay_orders', order_document)
    if not insert_result.get('success'):
        return {'success': False, 'message': '创建充值订单失败'}

    dy_result = create_douyin_pay_order(
        order_no,
        total_amount_fen,
        f'青史小程序-个人主页{quota_label}',
    )
    if not dy_result.get('success'):
        return {'success': False, 'message': dy_result.get('message', '抖音支付下单失败')}
    dy_data = dy_result.get('data', {})
    client_params = build_douyin_pay_client_params(
        dy_data.get('order_id', ''),
        dy_data.get('order_token', ''),
    )
    db_operator.update_one('homepage_pay_orders', {'order_no': order_no}, {
        'prepay_id': dy_data.get('order_id', ''),
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    return {
        'success': True,
        'message': '充值下单成功',
        'data': {'order_no': order_no, 'client_params': client_params},
    }


def handle_recharge_pay_notify(raw_body: bytes, timestamp: str, nonce: str, signature: str, serial: str) -> Dict[str, Any]:
    """处理充值支付回调：支付成功后给用户配额 +1"""
    body_text = raw_body.decode('utf-8') if isinstance(raw_body, (bytes, bytearray)) else str(raw_body or '')
    if not verify_wechat_pay_callback_signature(timestamp, nonce, body_text, signature):
        logger.warning('微信支付回调签名校验失败')
        return {'success': False, 'message': '签名校验失败'}
    try:
        notify_data = json.loads(body_text)
    except Exception:
        return {'success': False, 'message': '回调数据解析失败'}
    resource = notify_data.get('resource') or {}
    decrypted = decrypt_wechat_pay_resource(
        str(resource.get('associated_data', '') or ''),
        str(resource.get('nonce', '') or ''),
        str(resource.get('ciphertext', '') or ''),
    )
    if not decrypted:
        return {'success': False, 'message': '回调数据解密失败'}
    order_no = str(decrypted.get('out_trade_no', '')).strip()
    transaction_id = str(decrypted.get('transaction_id', '')).strip()
    trade_state = str(decrypted.get('trade_state', '')).strip().upper()
    if trade_state != 'SUCCESS':
        logger.info('微信支付回调非成功状态 | order_no=%s | trade_state=%s', order_no, trade_state)
        return {'success': True, 'message': '已接收非成功状态回调'}
    total_amount = int(((decrypted.get('amount') or {}).get('total', 0)) or 0)
    order_result = db_operator.find_one('homepage_pay_orders', {'order_no': order_no})
    if not order_result.get('success') or not order_result.get('data'):
        return {'success': False, 'message': '订单不存在'}
    order_document = order_result['data']
    if str(order_document.get('status', '')).strip() == 'paid':
        return {'success': True, 'message': '订单已处理'}
    if total_amount != int(order_document.get('amount_fen', 0) or 0):
        logger.error('微信支付回调金额不匹配 | order_no=%s | expected=%s | actual=%s', order_no, order_document.get('amount_fen'), total_amount)
        return {'success': False, 'message': '订单金额不匹配'}

    safe_uid = str(order_document.get('uid', '') or '').strip()
    quota_type = str(order_document.get('quota_type', 'space') or 'space').strip().lower()
    quota_count = int(order_document.get('quota_count', 1) or 1)
    now_text = format_time_text()

    # 第一步：确保 quota 记录存在（新用户这里会 upsert，失败则直接返回 FAIL 让微信重试，避免订单 paid 但配额没到账）
    get_or_init_quota(safe_uid)

    # 第二步：用 $inc 原子发放配额（读-算-写全在 MongoDB 里做，天然防并发 + 不会被覆盖）
    if quota_type == 'audit':
        inc_field = 'audit_paid_total'
        quota_label = '审核配额'
    else:
        inc_field = 'space_total'
        quota_label = '空间配额'
    quota_update_result = db_operator.update_one(
        'homepage_quota',
        {'uid': safe_uid},
        {'$inc': {inc_field: quota_count}, '$set': {'updated_at': now_text}},
        upsert=False,
        use_set=False,
    )
    if not quota_update_result.get('success'):
        logger.error('配额发放失败(回调) | uid=%s | order_no=%s | inc=%s | result=%s',
                     safe_uid, order_no, inc_field, quota_update_result)
        return {'success': False, 'message': '配额发放失败，等待重试'}

    # 第三步：配额发放成功后才把订单置 paid + quota_granted=true（万一这一步失败，微信重试还能重新发配额；不会出现"已 paid 配额没到"）
    # 条件更新包含 status!='paid' 保护，防止同一订单被两个进程同时写入（并发场景）
    update_result = db_operator.update_one(
        'homepage_pay_orders',
        {'order_no': order_no, 'status': {'$ne': 'paid'}},
        {
            'status': 'paid',
            'quota_granted': True,
            'transaction_id': transaction_id,
            'paid_at': now_text,
            'updated_at': now_text,
        },
        upsert=False,
        use_set=True,
    )
    if not update_result.get('success'):
        logger.error('订单状态更新失败(回调，配额已发放) | uid=%s | order_no=%s | result=%s',
                     safe_uid, order_no, update_result)
        return {'success': False, 'message': '更新订单状态失败'}

    logger.info('充值配额发放成功(回调) | uid=%s | order_no=%s | quota_type=%s | quota_count=%s', safe_uid, order_no, quota_type, quota_count)

    # 发送系统通知
    _send_system_message(safe_uid, 'homepage_recharge_success', f'homepage_recharge:{order_no}',
                         '充值成功', f'您已成功充值 {quota_count} 个{quota_label}。', {'order_no': order_no, 'quota_type': quota_type, 'quota_count': quota_count})
    return {'success': True, 'message': '充值成功'}


def query_wechat_homepage_order(order_document: Dict[str, Any]) -> Dict[str, Any]:
    """对 homepage_pay_orders 做一次微信支付查单（用于回调漏处理时人工/前端触发补发）"""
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
        logger.exception('微信支付查单请求失败 | order_no=%s', order_no)
        return {'success': False, 'message': '微信支付查单请求失败'}
    if response.status_code != 200:
        logger.error('微信支付查单失败 | order_no=%s | response=%s', order_no, response_data)
        return {'success': False, 'message': str(response_data.get('message') or response_data.get('code') or '微信支付查单失败')}
    return {'success': True, 'message': '微信支付查单成功', 'data': response_data}


def sync_homepage_order_terminal_status(order_document: Dict[str, Any], wechat_data: Dict[str, Any]) -> None:
    """根据微信查单结果同步本地订单终态（关闭/失败/仍在等待）"""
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
    db_operator.update_one('homepage_pay_orders', {'order_no': order_no}, {
        'status': next_status,
        'pay_error_message': trade_desc or trade_state,
        'manual_refresh_raw': safe_wechat_data,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)


def mark_homepage_order_paid(order_document: Dict[str, Any], third_party_trade_no: str = '', paid_at: str = '') -> Dict[str, Any]:
    """把订单标记为 paid 并发放配额（幂等，用于回调/查单补发两条链路）
    三种订单状态：
      1. pending：走 pending→paid 条件抢占锁 → $inc 配额 → quota_granted=true
      2. paid 但 quota_granted!=true（旧脏数据：paid 了但配额没加）：用 quota_granted!=true 条件锁 → 补发配额 → quota_granted=true
      3. paid 且 quota_granted=true：直接返回（幂等）
    """
    safe_order_document = order_document if isinstance(order_document, dict) else {}
    order_no = str(safe_order_document.get('order_no', '')).strip()
    if not order_no:
        return {'success': False, 'message': '缺少订单号'}
    safe_uid = str(safe_order_document.get('uid', '') or '').strip()
    quota_type = str(safe_order_document.get('quota_type', 'space') or 'space').strip().lower()
    quota_count = int(safe_order_document.get('quota_count', 1) or 1)
    expected_amount = int(safe_order_document.get('amount_fen', 0) or 0)

    # 先查一次订单：决定走哪条分支
    current_result = db_operator.find_one('homepage_pay_orders', {'order_no': order_no})
    if not current_result.get('success') or not current_result.get('data'):
        return {'success': False, 'message': '订单不存在'}
    latest_order = current_result['data']
    current_status = str(latest_order.get('status', '') or '').strip()
    quota_granted_flag = bool(latest_order.get('quota_granted', False))

    if current_status == 'paid' and quota_granted_flag:
        return {'success': True, 'message': '订单已支付', 'data': {'already_paid': True}}

    now_text = format_time_text()
    safe_paid_at = str(paid_at or now_text or '').strip() or now_text
    safe_transaction_id = str(third_party_trade_no or '').strip()

    # 第一步：根据状态分支抢占"配额发放独占权"
    # 分支 A：pending 订单 —— 只有 pending 锁拿到才能发放
    # 分支 B：paid 但 quota_granted 为 false 的历史脏单 —— 只有 quota_granted 为 false 才能补发
    if current_status != 'paid':
        lock_query = {'order_no': order_no, 'status': {'$ne': 'paid'}}
        lock_update = {
            'status': 'paid',
            'transaction_id': safe_transaction_id,
            'paid_at': safe_paid_at,
            # quota_granted 保持 false，等配额发放成功再置 true（发放失败的话下次 repair 仍能走到分支 B 补发）
            'updated_at': now_text,
        }
        lock_reason = 'pending→paid(lock)'
    else:
        # paid 但 quota_granted=False 历史脏单，独占条件是 quota_granted 为 false
        lock_query = {'order_no': order_no, '$or': [{'quota_granted': {'$exists': False}}, {'quota_granted': False}]}
        lock_update = {
            'transaction_id': safe_transaction_id or latest_order.get('transaction_id', ''),
            'paid_at': safe_paid_at or latest_order.get('paid_at', '') or now_text,
            'updated_at': now_text,
        }
        lock_reason = 'paid_quota_granted_false(lock)'

    lock_result = db_operator.update_one(
        'homepage_pay_orders',
        lock_query,
        lock_update,
        upsert=False,
        use_set=True,
    )
    if not lock_result.get('success'):
        # 锁没抢到：说明另一个进程正在处理/已经处理完成，再查一次判断是否真的完成了
        retry_latest = db_operator.find_one('homepage_pay_orders', {'order_no': order_no})
        if retry_latest.get('success') and retry_latest.get('data'):
            rl = retry_latest['data']
            if str(rl.get('status', '') or '').strip() == 'paid' and bool(rl.get('quota_granted', False)):
                return {'success': True, 'message': '订单已支付', 'data': {'already_paid': True}}
        logger.error('订单状态锁抢占失败 | order_no=%s | reason=%s | result=%s', order_no, lock_reason, lock_result)
        return {'success': False, 'message': f'订单状态锁抢占失败({lock_reason})，稍后重试'}

    # 第二步：配额发放前确保 quota 记录存在
    get_or_init_quota(safe_uid)

    # 第三步：$inc 原子发放配额（读-算-写在 MongoDB 内完成）
    inc_field = 'audit_paid_total' if quota_type == 'audit' else 'space_total'
    quota_label = '审核配额' if quota_type == 'audit' else '空间配额'
    quota_update_result = db_operator.update_one(
        'homepage_quota',
        {'uid': safe_uid},
        {'$inc': {inc_field: quota_count}, '$set': {'updated_at': now_text}},
        upsert=False,
        use_set=False,
    )
    if not quota_update_result.get('success'):
        logger.error('配额发放失败(mark) | uid=%s | order_no=%s | inc=%s | result=%s',
                     safe_uid, order_no, inc_field, quota_update_result)
        return {'success': False, 'message': '配额发放失败，稍后重试'}

    # 第四步：配额发放成功后，标记 quota_granted=true（最终幂等标记）
    grant_result = db_operator.update_one(
        'homepage_pay_orders',
        {'order_no': order_no},
        {'quota_granted': True, 'updated_at': now_text},
        upsert=False,
        use_set=True,
    )
    if not grant_result.get('success'):
        # quota 已经 $inc 成功不会回滚；只是 quota_granted 标记失败，不影响结果（用户侧配额已经到账）
        logger.warning('配额发放标记写入失败(quota已到账) | order_no=%s | result=%s', order_no, grant_result)

    expected_amount  # noqa 预留：以后如果要做微信查单金额校验，这里已经留好变量
    logger.info('充值配额发放成功(mark) | uid=%s | order_no=%s | quota_type=%s | quota_count=%s | lock=%s',
                safe_uid, order_no, quota_type, quota_count, lock_reason)
    _send_system_message(safe_uid, 'homepage_recharge_success', f'homepage_recharge:{order_no}',
                         '充值成功', f'您已成功充值 {quota_count} 个{quota_label}。',
                         {'order_no': order_no, 'quota_type': quota_type, 'quota_count': quota_count})
    return {'success': True, 'message': '订单支付成功并已补发配额',
            'data': {'quota_count': quota_count, 'quota_type': quota_type,
                     'retry_from_dirty': lock_reason.startswith('paid_quota_granted_false')}}


def repair_user_homepage_recharge_orders(uid: str) -> Dict[str, Any]:
    """修复当前用户最近 10 条「待支付/已支付但配额没到账」的订单：逐单查微信 → SUCCESS 则补发"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    query = {
        'uid': safe_uid,
        'pay_channel': 'wx_jsapi',
        '$or': [
            {'status': 'pending'},
            {'status': 'paid', 'transaction_id': {'$exists': False}},
            {'status': 'paid', 'transaction_id': ''},
            # 旧版脏单：回调先写 paid+transaction_id，但配额没发放（quota_granted 不存在或为 false）
            {'status': 'paid', 'quota_granted': {'$exists': False}},
            {'status': 'paid', 'quota_granted': False},
        ],
    }
    order_result = db_operator.find_many(
        'homepage_pay_orders', query=query, sort=[('created_at', -1)], limit=10,
    )
    if not order_result.get('success'):
        return {'success': False, 'message': '查询待修复订单失败'}
    repaired_order_list: List[str] = []
    for order_document in order_result.get('data') or []:
        if not isinstance(order_document, dict) or not order_document:
            continue
        order_no = str(order_document.get('order_no', '')).strip()
        wechat_result = query_wechat_homepage_order(order_document)
        if not wechat_result.get('success'):
            continue
        wechat_data = wechat_result.get('data') or {}
        trade_state = str(wechat_data.get('trade_state', '')).strip().upper()
        if trade_state != 'SUCCESS':
            logger.info('homepage 轮询查单发现未支付/已关闭 | order_no=%s | trade_state=%s',
                        order_no, trade_state or 'PENDING')
            sync_homepage_order_terminal_status(order_document, wechat_data)
            continue
        total_amount = int(((wechat_data.get('amount') or {}).get('total', 0)) or 0)
        expected_amount = int(order_document.get('amount_fen', 0) or 0)
        if total_amount != expected_amount:
            logger.error('homepage 轮询查单金额不匹配 | order_no=%s | expected=%s | actual=%s',
                         order_no, expected_amount, total_amount)
            continue
        pay_result = mark_homepage_order_paid(
            order_document,
            str(wechat_data.get('transaction_id', '')).strip(),
            str(wechat_data.get('success_time', '')).strip() or format_time_text(),
        )
        if not pay_result.get('success'):
            continue
        db_operator.update_one('homepage_pay_orders', {'order_no': order_no}, {
            'manual_refresh_raw': wechat_data,
            'updated_at': format_time_text(),
        }, upsert=False, use_set=True)
        repaired_order_list.append(order_no)
    # 返回最新配额给前端，前端可以直接用它覆盖显示，不需要再调一次 get_quota
    latest_quota = get_quota(safe_uid)
    return {
        'success': True,
        'message': '检查待发放配额订单成功',
        'data': {
            'repaired_count': len(repaired_order_list),
            'repaired_order_list': repaired_order_list,
            'quota_info': (latest_quota or {}).get('data') if latest_quota and latest_quota.get('success') else {},
        },
    }


def get_homepage_recharge_order_status(uid: str, order_no: str) -> Dict[str, Any]:
    """按订单号查询并补发（带权限校验：只能查自己的订单）"""
    safe_uid = str(uid or '').strip()
    safe_order_no = str(order_no or '').strip()
    if not safe_uid or not safe_order_no:
        return {'success': False, 'message': '参数缺失'}
    order_result = db_operator.find_one('homepage_pay_orders', {'order_no': safe_order_no})
    if not order_result.get('success') or not order_result.get('data'):
        return {'success': False, 'message': '订单不存在'}
    order_document = order_result['data']
    if str(order_document.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权查询该订单'}
    # 已 paid 直接返回
    if str(order_document.get('status', '')).strip() == 'paid' and str(order_document.get('transaction_id', '') or '').strip():
        return {
            'success': True,
            'message': '订单已支付完成',
            'data': {'order_document': order_document, 'quota_info': (get_quota(safe_uid) or {}).get('data', {})},
        }
    if str(order_document.get('pay_channel', '')).strip() != 'wx_jsapi':
        return {'success': True, 'message': '当前订单无需微信查单', 'data': {'order_document': order_document}}
    wechat_result = query_wechat_homepage_order(order_document)
    if not wechat_result.get('success'):
        return {'success': False, 'message': wechat_result.get('message', '微信支付查单失败'), 'data': {'order_document': order_document}}
    wechat_data = wechat_result.get('data') or {}
    trade_state = str(wechat_data.get('trade_state', '')).strip().upper()
    if trade_state != 'SUCCESS':
        sync_homepage_order_terminal_status(order_document, wechat_data)
        return {
            'success': True,
            'message': f'订单当前状态为 {trade_state or "PENDING"}',
            'data': {'order_document': order_document, 'wechat_data': wechat_data},
        }
    total_amount = int(((wechat_data.get('amount') or {}).get('total', 0)) or 0)
    expected_amount = int(order_document.get('amount_fen', 0) or 0)
    if total_amount != expected_amount:
        return {'success': False, 'message': '订单金额不匹配', 'data': {'order_document': order_document, 'wechat_data': wechat_data}}
    pay_result = mark_homepage_order_paid(
        order_document,
        str(wechat_data.get('transaction_id', '')).strip(),
        str(wechat_data.get('success_time', '')).strip() or format_time_text(),
    )
    if not pay_result.get('success'):
        return {'success': False, 'message': pay_result.get('message', '补发配额失败'),
                'data': {'order_document': order_document, 'wechat_data': wechat_data}}
    db_operator.update_one('homepage_pay_orders', {'order_no': safe_order_no}, {
        'manual_refresh_raw': wechat_data,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    return {
        'success': True,
        'message': '订单支付成功并已补发配额',
        'data': {
            'order_document': order_document,
            'wechat_data': wechat_data,
            'quota_info': (get_quota(safe_uid) or {}).get('data', {}),
        },
    }


def has_remaining_space_quota(uid: str) -> bool:
    """是否有剩余空间配额"""
    quota = get_or_init_quota(uid)
    return quota['space_used'] < quota['space_total']


def has_remaining_audit_quota(uid: str) -> bool:
    """是否有剩余审核配额（每月免费 + 充值永久）"""
    quota = get_or_init_quota(uid)
    audit_free_remaining = max(0, quota['audit_free_total'] - quota['audit_free_used'])
    audit_paid_remaining = max(0, quota['audit_paid_total'] - quota['audit_paid_used'])
    return (audit_free_remaining + audit_paid_remaining) > 0


def increment_space_used(uid: str, increment: int = 1) -> None:
    """已用空间配额 +increment（默认 +1，删除时传 -1 退回）"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return
    safe_increment = int(increment or 0)
    if safe_increment == 0:
        return
    quota = get_or_init_quota(safe_uid)
    new_value = max(0, int(quota['space_used']) + safe_increment)
    db_operator.update_one('homepage_quota', {'uid': safe_uid}, {
        'space_used': new_value,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)


def increment_audit_used(uid: str) -> None:
    """已用审核配额 +1，优先消费每月免费额度，免费用完后消费充值额度"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return
    quota = get_or_init_quota(safe_uid)
    audit_free_remaining = max(0, quota['audit_free_total'] - quota['audit_free_used'])
    now_text = format_time_text()
    if audit_free_remaining > 0:
        db_operator.update_one('homepage_quota', {'uid': safe_uid}, {
            'audit_free_used': int(quota['audit_free_used']) + 1,
            'updated_at': now_text,
        }, upsert=False, use_set=True)
    else:
        db_operator.update_one('homepage_quota', {'uid': safe_uid}, {
            'audit_paid_used': int(quota['audit_paid_used']) + 1,
            'updated_at': now_text,
        }, upsert=False, use_set=True)


# ============================================================
# 创建草稿
# ============================================================

def create_homepage_draft(uid: str, of_uid: str, upload_file_id: str,
                          title: str = '', description: str = '',
                          reupload_homepage_id: str = '') -> Dict[str, Any]:
    """上传完成后的业务确认：创建草稿记录

    前置条件：
    1. 当前用户已确认最新协议
    2. 当前用户有剩余空间配额（space_used < space_total）
    3. upload_file_id 在 upload_files 集合中存在且属于当前 uid
    4. of_uid 是当前 uid 本人或其管理的虚拟用户
    """
    safe_uid = str(uid or '').strip()
    safe_of_uid = str(of_uid or '').strip()
    safe_upload_file_id = str(upload_file_id or '').strip()
    if not safe_uid or not safe_of_uid or not safe_upload_file_id:
        return {'success': False, 'message': '参数缺失'}

    # 1. 校验协议
    if not has_confirmed_latest_agreement(safe_uid):
        return {'success': False, 'message': '请先阅读并确认用户协议'}

    # 2. 校验空间配额
    if not has_remaining_space_quota(safe_uid):
        return {'success': False, 'message': '空间配额不足，请先充值', 'need_recharge': True, 'quota_type': 'space'}

    # 3. 校验上传文件归属
    file_result = db_operator.find_one('upload_files', {'upload_file_id': safe_upload_file_id})
    if not file_result.get('success') or not file_result.get('data'):
        return {'success': False, 'message': '上传文件不存在'}
    upload_file = file_result['data']
    if str(upload_file.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权操作该文件'}
    if str(upload_file.get('biz_type', '')).strip().lower() != 'homepage':
        return {'success': False, 'message': '文件类型不匹配'}
    file_size = int(upload_file.get('file_size', 0) or 0)
    if file_size > HOMEPAGE_MAX_ZIP_SIZE:
        return {'success': False, 'message': f'文件超过 {HOMEPAGE_MAX_ZIP_SIZE // 1024 // 1024}M 限制'}

    # 4. 校验 of_uid 权限
    if safe_of_uid != safe_uid and not can_manage_target_user(safe_uid, safe_of_uid):
        return {'success': False, 'message': '无权为该用户创建主页'}

    target_type = 'tmp_user_profile' if is_tmp_user_uid(safe_of_uid) else 'user_profile'

    # 重新上传：更新已有主页的文件信息，不创建新记录、不消耗空间配额
    safe_reupload_id = str(reupload_homepage_id or '').strip()
    if safe_reupload_id:
        existing = db_operator.find_one('user_homepages', {'homepage_id': safe_reupload_id})
        if not existing.get('success') or not existing.get('data'):
            return {'success': False, 'message': '主页不存在'}
        existing_doc = existing['data']
        if str(existing_doc.get('uid', '')).strip() != safe_uid:
            return {'success': False, 'message': '无权操作该主页'}
        existing_status = str(existing_doc.get('status', '')).strip()
        if existing_status not in ('active', 'rejected'):
            return {'success': False, 'message': f'当前状态({existing_status})不允许重新上传'}
        now_text = format_time_text()
        db_operator.update_one('user_homepages', {'homepage_id': safe_reupload_id}, {
            'upload_file_id': safe_upload_file_id,
            'oss_object_key': str(upload_file.get('object_key', '') or '').strip(),
            'oss_url': str(upload_file.get('url', '') or '').strip(),
            'file_size': file_size,
            'updated_at': now_text,
        }, upsert=False, use_set=True)
        logger.info('重新上传文件信息更新 | homepage_id=%s | upload_file_id=%s', safe_reupload_id, safe_upload_file_id)
        return {
            'success': True,
            'message': '文件上传成功，请提交审核',
            'data': {'homepage_id': safe_reupload_id, 'status': existing_status, 'reupload': True},
        }

    # 5. 创建草稿
    now_text = format_time_text()
    homepage_id = generate_homepage_id()
    homepage_document = {
        'homepage_id': homepage_id,
        'uid': safe_uid,
        'of_uid': safe_of_uid,
        'target_type': target_type,
        'title': str(title or '').strip(),
        'description': str(description or '').strip(),
        'version': 1,
        'status': 'draft',
        'upload_file_id': safe_upload_file_id,
        'oss_object_key': str(upload_file.get('object_key', '') or '').strip(),
        'oss_url': str(upload_file.get('url', '') or '').strip(),
        'entry_object_key': '',
        'file_manifest': [],
        'file_size': file_size,
        'bind_share_id': '',
        'audit_task_id': '',
        'audit_source': '',
        'audit_result_suggest': '',
        'reject_reason': '',
        'pay_order_no': '',
        'agreement_version': HOMEPAGE_AGREEMENT_VERSION,
        'agreement_confirmed_at': now_text,
        'published_at': '',
        'view_count': 0,
        'report_count': 0,
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_result = db_operator.insert_one('user_homepages', homepage_document)
    if not insert_result.get('success'):
        return {'success': False, 'message': '创建主页记录失败'}

    # 6. 消费空间配额：space_used += 1
    increment_space_used(safe_uid)

    return {
        'success': True,
        'message': '创建草稿成功，请提交审核',
        'data': {'homepage_id': homepage_id, 'status': 'draft'},
    }


# ============================================================
# 审核提交
# ============================================================

def submit_audit(uid: str, homepage_id: str) -> Dict[str, Any]:
    """提交审核（异步）：前端检测通过后仅做权限/配额校验，入ZIP处理任务队列立即返回。
    后续 ZIP 下载/解压/静态扫描/重打包/入AI pending 全由 ai_worker 异步处理，避免接口超时。
    流程：用户 → submit_audit（仅几ms） → 写 audit_task 集合 → 返回 pending_audit 状态给用户
         → 后台 worker 轮询 audit_task → 处理 ZIP → 流转为 rejected 或 ai_auditing → AI worker 继续审 AI"""
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}

    # 1. 查找主页记录
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}
    current_status = str(homepage.get('status', '')).strip()
    if current_status not in ('draft', 'rejected', 'active'):
        return {'success': False, 'message': f'当前状态({current_status})不允许提交审核'}

    # 2. 校验审核配额（真正扣减要等到 ZIP 处理成功后，但先告知用户不足）
    if not has_remaining_audit_quota(safe_uid):
        return {'success': False, 'message': '审核配额不足，请先充值', 'need_recharge': True, 'quota_type': 'audit'}

    oss_object_key = str(homepage.get('oss_object_key', '') or '').strip()
    if not oss_object_key:
        return {'success': False, 'message': '缺少文件信息'}

    now_text = format_time_text()
    # 3. CAS 抢占状态：并发重复提交只允许一个人成功
    cas_update_result = db_operator.update_one(
        'user_homepages',
        {'homepage_id': safe_homepage_id, 'status': current_status},  # 只有原状态没被改过时才更新
        {'status': 'pending_audit', 'updated_at': now_text},
        upsert=False, use_set=True,
    )
    if not cas_update_result.get('success') or int(cas_update_result.get('data', {}).get('matched_count', 0) or 0) == 0:
        return {'success': False, 'message': '提交失败，请重试（主页状态已发生变更）'}

    # 4. 写入 ZIP 异步处理任务（homepage_audit_tasks），立即返回
    of_uid = str(homepage.get('of_uid', '') or '').strip()
    homepage_title = str(homepage.get('title', '') or '').strip()
    enqueue_result = enqueue_audit_task(
        uid=safe_uid, homepage_id=safe_homepage_id, oss_object_key=oss_object_key,
        of_uid=of_uid, homepage_title=homepage_title,
        is_reupload=(current_status == 'active'),
    )
    if not enqueue_result.get('success'):
        # 入队失败 → 回滚状态，避免用户界面一直停留在"审核中"
        logger.error('[submit_audit] ZIP任务入队失败，回滚主页状态 | homepage_id=%s | msg=%s',
                     safe_homepage_id, enqueue_result.get('message', ''))
        db_operator.update_one(
            'user_homepages', {'homepage_id': safe_homepage_id},
            {'status': current_status, 'updated_at': format_time_text()},
            upsert=False, use_set=True,
        )
        return {'success': False, 'message': enqueue_result.get('message', '提交审核失败，请稍后重试')}

    task_id = str((enqueue_result.get('data') or {}).get('task_id', '') or '').strip()
    return {
        'success': True,
        'message': '提交审核成功，正在后台处理ZIP，请稍候，处理完成后将自动进入AI审核队列',
        'data': {
            'status': 'pending_audit',
            'homepage_id': safe_homepage_id,
            'task_id': task_id,
        },
    }


def _unpack_and_validate_zip(zip_content: bytes) -> Dict[str, Any]:
    """解压 ZIP 并校验：必须含 index.html（允许在 dist/ 等子目录，但必须唯一取深度最浅那一个）、无路径穿越、无危险扩展、总大小不超限。
    返回 data 中新增 entry_path：实际用作入口的 HTML 文件相对 path（如 'index.html' 或 'dist/index.html'），供后续 repack 直接确定入口 object_key。
    """
    try:
        zip_file = zipfile.ZipFile(io.BytesIO(zip_content))
    except Exception as error:
        return {'success': False, 'message': f'ZIP 文件解析失败: {error}'}

    names = zip_file.namelist()
    file_list: List[Dict[str, Any]] = []
    total_size = 0
    # 候选入口：所有 .../index.html(.htm) 的 (深度, path) 对；最后取深度最浅者
    index_candidates: List[Tuple[int, str]] = []
    # 允许的文件扩展名（白名单）
    allowed_extensions = {
        'html', 'htm', 'css', 'js', 'mjs', 'json', 'png', 'jpg', 'jpeg', 'gif',
        'svg', 'webp', 'ico', 'woff', 'woff2', 'ttf', 'eot', 'otf', 'mp4',
        'webm', 'mp3', 'wav', 'txt', 'map',
    }

    for name in names:
        if name.endswith('/'):
            continue  # 目录
        # 路径穿越检查
        normalized = name.replace('\\', '/')
        if '..' in normalized.split('/') or normalized.startswith('/'):
            return {'success': False, 'message': f'检测到非法路径: {name}'}
        # 扩展名白名单
        ext = normalized.rsplit('.', 1)[-1].lower() if '.' in normalized else ''
        if ext not in allowed_extensions:
            return {'success': False, 'message': f'不允许的文件类型: {name}'}
        # 读取内容
        try:
            content = zip_file.read(name)
        except Exception as error:
            return {'success': False, 'message': f'读取文件失败: {name} - {error}'}
        file_size = len(content)
        total_size += file_size
        if total_size > HOMEPAGE_MAX_UNPACKED_SIZE:
            return {'success': False, 'message': f'解压后总体积超过 {HOMEPAGE_MAX_UNPACKED_SIZE // 1024 // 1024}M 限制'}
        if normalized.endswith('/index.html') or normalized.endswith('/index.htm') \
                or normalized in ('index.html', 'index.htm'):
            depth = normalized.count('/')
            index_candidates.append((depth, normalized))
        file_list.append({'path': normalized, 'content': content, 'size': file_size})

    if not index_candidates:
        return {'success': False, 'message': '缺少 index.html 入口文件（请确保 ZIP 包内至少有一个 index.html，可位于根目录或 dist/ 等子目录）'}
    index_candidates.sort(key=lambda x: x[0])
    entry_path = index_candidates[0][1]
    if not file_list:
        return {'success': False, 'message': 'ZIP 包内无有效文件'}

    return {
        'success': True,
        'message': '解压校验通过',
        'data': {'file_list': file_list, 'total_size': total_size, 'entry_path': entry_path},
    }


def _strip_js_css_comments(text: str, ext: str) -> str:
    """剥离 JS/CSS 注释，避免注释里的 URL / 警告语句被误判为违规"""
    if ext in ('js', 'mjs', 'css'):
        # 去掉 /* ... */ 块注释
        text = re.sub(r'/\*[\s\S]*?\*/', '', text)
        # 去掉 // 行注释（CSS 没有这个语法，但不影响）
        if ext != 'css':
            text = re.sub(r'//[^\n]*', '', text)
    return text


def _collect_external_link_domains(file_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """扫描 ZIP 中所有外联 URL，归并为：
    - allowed: 业务白名单/豁免域名内的外链（允许）
    - unknown: 不在白名单/豁免列表中的未知外链 → 由 AI 审核时判断是否 reject
    返回 {allowed: List[str], unknown: List[str], per_file: {path: [domains,...]}}
    """
    url_pattern = re.compile(r'https?://([a-zA-Z0-9\-_.]+)(?:[:/?#]|$)', re.IGNORECASE)
    allowed_domains = {d.lower() for d in (HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS or [])}
    exempt_domains = {d.lower() for d in _HOMEPAGE_EXEMPT_DECLARATION_DOMAINS}
    allowed_collected: set = set()
    unknown_collected: set = set()
    per_file: Dict[str, List[str]] = {}

    for file_info in file_list:
        path = file_info['path']
        ext = path.rsplit('.', 1)[-1].lower() if '.' in path else ''
        if ext in ('map', 'json'):
            continue
        if ext not in ('html', 'htm', 'css', 'js', 'mjs', 'txt', 'svg'):
            continue
        try:
            text_content = file_info['content'].decode('utf-8', errors='ignore')
        except Exception:
            continue
        scan_content = _strip_js_css_comments(text_content, ext)
        file_domains: set = set()
        for match in url_pattern.finditer(scan_content):
            domain = match.group(1).lower()
            if domain in exempt_domains:
                continue
            if domain in allowed_domains:
                allowed_collected.add(domain)
                file_domains.add(f'+{domain}')
                continue
            unknown_collected.add(domain)
            file_domains.add(f'?{domain}')
        if file_domains:
            per_file[path] = sorted(file_domains)

    return {
        'allowed_domains': sorted(allowed_collected),
        'unknown_domains': sorted(unknown_collected),
        'per_file': per_file,
    }


def _rewrite_entry_html_to_relative_base(content_bytes: bytes) -> bytes:
    """入口 index.html 相对化改写（上传 OSS 前必跑）：
    问题背景：
      用户打包的 HTML 通常含有 <base href="/"> 或资源引用写 src="/assets/xxx.js" / href="/xxx.css"。
      当 iframe 直接打开 OSS 上某个子目录下的 index.html 时（如 oss.iyouwc.cn/.../dist/index.html）：
        - <base href="/"> 会让相对路径解析为 oss.iyouwc.cn/ 根；
        - src="/assets/xxx.js" 同样解析为 oss.iyouwc.cn/assets/xxx.js。
      这些路径在 OSS 上完全不存在，资源全 404 → 白屏。
    修复策略：
      1) 删除全部 <base ...> 标签（无 base 时浏览器默认相对当前文档 URL，正好等于子目录）；
      2) 把 "href=\"/xxx\"" / "href='/xxx'" / "src=\"/xxx\"" / "src='/xxx'" / "srcset=\"/..." 这类
         根绝对路径引用改写为无前导斜杠的相对路径 href="xxx"、src="xxx"（完整 URL、mailto/
         data/blob/# 协议不动）；
      3) 同时处理 <link rel="modulepreload|preload" as="script|style" href="..."> 等场景。
    """
    if content_bytes is None:
        return content_bytes
    # 统一按 UTF-8 解码（HTML 页面几乎都是 utf-8，极小概率失败则直接返回原 bytes，不阻塞上传）
    try:
        html = content_bytes.decode('utf-8')
    except (UnicodeDecodeError, AttributeError):
        try:
            html = content_bytes.decode('utf-8', errors='replace')
        except Exception:
            return content_bytes
    modified = False

    # 1) 删除 <base ...> 标签（含自闭合与非自闭合，大小写不敏感、支持任意属性）
    base_pattern = re.compile(r'<\s*base\b[^>]*?/?\s*>', re.IGNORECASE)
    html_new = base_pattern.sub('', html)
    if html_new != html:
        modified = True
        html = html_new

    # 2) 把带引号的 href/src/srcset ... ="/xxx" / ='/xxx' 改写为 ="xxx" / ='xxx'
    #    - 只改写"前导斜杠 + 不是双斜杠（协议相对）"的形式
    #    - data: / blob: / mailto: / # / javascript: / http:// / https:// / //xxx 都不动
    def _sub_quoted(match: 're.Match[str]') -> str:
        nonlocal modified
        attr, space_before_eq, quote, value = match.group('attr'), match.group('sp'), match.group('quote'), match.group('value')
        # 不处理的情况：协议绝对 / 协议相对 / 特殊 scheme
        if (value.startswith('//') or value.startswith('http://') or value.startswith('https://')
                or value.startswith('data:') or value.startswith('blob:') or value.startswith('mailto:')
                or value.startswith('#') or value.startswith('javascript:') or value.startswith('tel:')):
            return match.group(0)
        # 只处理前导 /
        if not value.startswith('/'):
            return match.group(0)
        modified = True
        # 去掉最前面的一个 /，转为相对当前目录
        new_value = value[1:]
        return f'{attr}{space_before_eq}={quote}{new_value}{quote}'

    quoted_attr_pattern = re.compile(
        r'(?P<attr>\b(?:href|src|srcset|poster|data))(?P<sp>\s*)=\s*'
        r'(?P<quote>["\'])(?P<value>[^"\']*)(?P=quote)',
        re.IGNORECASE,
    )
    html = quoted_attr_pattern.sub(_sub_quoted, html)

    # 3) 处理"裸属性"：src=/xxx（无引号，极少出现但兼容）
    def _sub_unquoted(match: 're.Match[str]') -> str:
        nonlocal modified
        attr, space_before_eq, value = match.group(1), match.group(2), match.group(3)
        if (value.startswith('//') or value.startswith('http://') or value.startswith('https://')
                or value.startswith('data:') or value.startswith('blob:') or value.startswith('mailto:')
                or value.startswith('#') or value.startswith('javascript:') or value.startswith('tel:')):
            return match.group(0)
        if not value.startswith('/'):
            return match.group(0)
        modified = True
        return f'{attr}{space_before_eq}={value[1:]}'

    unquoted_attr_pattern = re.compile(
        r'(?<![\'"])\b(href|src|srcset|poster|data)(\s*)=\s*(?!["\'])([^\s<>]+)',
        re.IGNORECASE,
    )
    html = unquoted_attr_pattern.sub(_sub_unquoted, html)

    # 注入 <meta name="referrer" content="no-referrer">：解决 OSS 防盗链 Referer 白名单导致 CSS/JS 403 的问题。
    # 必须放在 <head> 的最前面，确保浏览器加载任何子资源（CSS/JS/图片）之前就应用了 no-referrer 策略。
    meta_ref = '<meta name="referrer" content="no-referrer">'
    def _inject_meta(h: str) -> str:
        if 'name="referrer"' in h or "name='referrer'" in h:
            return h  # 已有则不重复注入
        m = re.search(r'<\s*head\b[^>]*>', h, re.IGNORECASE)
        if m:
            return h[:m.end()] + meta_ref + h[m.end():]
        idx = re.search(r'<\s*meta\b[^>]*>', h, re.IGNORECASE)
        if idx:
            return h[:idx.start()] + meta_ref + h[idx.start():]
        return meta_ref + h
    html = _inject_meta(html)
    modified = True

    if not modified:
        # 即便路径本身没问题，仍然要注入"ack 脚本"：保证父窗口发 qingshi:ping 时一定有回，避免误判为白屏
        return _inject_viewer_ack_script(html_bytes=content_bytes) if isinstance(content_bytes, (bytes, bytearray)) else content_bytes
    try:
        rewritten_bytes = html.encode('utf-8')
        return _inject_viewer_ack_script(rewritten_bytes)
    except Exception:
        return content_bytes


def _inject_viewer_ack_script(html_bytes: bytes) -> bytes:
    """向入口 index.html 注入一段最小的 viewer-ack 脚本：
    - 收到父窗口 qingshi:ping 立即回 `qingshi:alive`（让外层 Viewer 判断资源加载成功、没有白屏）；
    - DOMContentLoaded + load 两个时刻主动发 `qingshi:ready`；
    - 不做任何业务逻辑，不依赖任何库。
    若无法定位插入点，直接返回原 bytes（不阻塞上传）。
    """
    if html_bytes is None:
        return html_bytes
    try:
        html = html_bytes.decode('utf-8')
    except (UnicodeDecodeError, AttributeError):
        try:
            html = html_bytes.decode('utf-8', errors='replace')
        except Exception:
            return html_bytes

    meta_ref = '<meta name="referrer" content="no-referrer">'
    if 'name="referrer"' not in html and "name='referrer'" not in html:
        import re as _re_local
        m = _re_local.search(r'<\s*head\b[^>]*>', html, _re_local.IGNORECASE)
        if m:
            html = html[:m.end()] + meta_ref + html[m.end():]
        else:
            html = meta_ref + html

    script = '''\n<script>\n(function () {\n  'use strict';\n  function _qSend(typ) {\n    try {\n      if (window.parent && window.parent !== window) {\n        window.parent.postMessage({ type: typ }, '*');\n      }\n    } catch (e) { /* ignore */ }\n  }\n  window.addEventListener('message', function (ev) {\n    try {\n      var d = ev.data;\n      if (d && typeof d === 'object' && d.type === 'qingshi:ping') {\n        _qSend('qingshi:alive');\n      }\n    } catch (e) { /* ignore */ }\n  });\n  if (document.readyState === 'complete' || document.readyState === 'interactive') {\n    setTimeout(function () { _qSend('qingshi:ready'); }, 0);\n  } else {\n    document.addEventListener('DOMContentLoaded', function () { _qSend('qingshi:ready'); });\n  }\n  window.addEventListener('load', function () { _qSend('qingshi:ready'); });\n})();\n</script>\n'''
    # 优先插入到 </body> 前
    idx = html.rfind('</body>')
    if idx != -1:
        html = html[:idx] + script + html[idx:]
    else:
        idx2 = html.rfind('</html>')
        if idx2 != -1:
            html = html[:idx2] + script + html[idx2:]
        else:
            html = html + script
    try:
        return html.encode('utf-8')
    except Exception:
        return html_bytes


# JS/CSS 里常见的静态资源绝对路径前缀（来自 vite public/ 目录），
# 后端重打包时把它们改成相对路径，让浏览器从 OSS 子目录正确解析。
_JS_CSS_STATIC_PREFIXES = ('/assets/', '/images/', '/icons/', '/fonts/', '/static/', '/media/')


def _rewrite_asset_paths_in_js_css(content_bytes: bytes, file_ext: str) -> bytes:
    """把 JS/CSS 文件里的绝对根路径 "/images/xxx" 改为相对路径 "images/xxx"。

    背景：vite base:'./' 只处理 index.html 里的 <script>/<link> 标签引用，
    不处理 React 组件里的字符串路径（如 icon: '/images/xxx.png'）和 CSS url(/xxx)。
    打包后 JS/CSS 里仍是 /images/xxx → 浏览器从 OSS 子目录加载时解析为域名根 → 404。

    策略：只改写已知的静态资源前缀（/images/, /icons/ 等），
    不碰 API 路径（/api/）、路由路径（/guide/）、协议绝对 URL 等。
    """
    if content_bytes is None:
        return content_bytes
    try:
        text = content_bytes.decode('utf-8')
    except (UnicodeDecodeError, AttributeError):
        try:
            text = content_bytes.decode('utf-8', errors='replace')
        except Exception:
            return content_bytes

    modified = False
    for prefix in _JS_CSS_STATIC_PREFIXES:
        # 匹配 "/images/xxx" 这种带引号的字符串路径
        # 匹配 "/images/xxx'、"/images/xxx"、`/images/xxx`
        for quote_char in ('"', "'", '`'):
            old = f'{quote_char}{prefix}'
            new = f'{quote_char}{prefix[1:]}'  # 去掉前导 /
            if old in text:
                text = text.replace(old, new)
                modified = True

        # CSS url(/images/xxx) 无引号形式
        if file_ext == 'css':
            for prefix_to_fix in (prefix,):
                # url(/images/xxx) → url(../images/xxx) — CSS 文件在 assets/ 子目录下，需要 ../ 回到 dist/
                css_old = f'url({prefix_to_fix}'
                css_new = f'url(../{prefix_to_fix[1:]}'
                if css_old in text:
                    text = text.replace(css_old, css_new)
                    modified = True
                # url("/images/xxx") → url("../images/xxx")
                for q in ('"', "'"):
                    css_old2 = f'url({q}{prefix_to_fix}'
                    css_new2 = f'url({q}../{prefix_to_fix[1:]}'
                    if css_old2 in text:
                        text = text.replace(css_old2, css_new2)
                        modified = True

    if not modified:
        return content_bytes
    try:
        return text.encode('utf-8')
    except Exception:
        return content_bytes


def _static_scan_files(file_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """静态扫描：
    1) 只拦截危险 API 模式（eval/newFunction/父窗口/本地存储等）；
    2) 外链检测：仅收集未知外链域名，静态阶段不再直接拦截；
       未知外链由后续 AI 审核时判定是否 reject。
    """
    pattern_violations: List[str] = []
    compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in HOMEPAGE_FORBIDDEN_PATTERNS]

    for file_info in file_list:
        path = file_info['path']
        ext = path.rsplit('.', 1)[-1].lower() if '.' in path else ''
        if ext not in ('html', 'htm', 'css', 'js', 'mjs', 'json', 'txt', 'map', 'svg'):
            continue
        try:
            text_content = file_info['content'].decode('utf-8', errors='ignore')
        except Exception:
            continue
        scan_content = _strip_js_css_comments(text_content, ext)
        for pattern in compiled_patterns:
            match = pattern.search(scan_content)
            if match:
                pattern_violations.append(f'{path}: 命中危险模式 {pattern.pattern}')

    # 外链扫描：全部收集，不拦截，返回给调用方（入 AI 待审核时作为 context）
    link_scan = _collect_external_link_domains(file_list)

    # 危险模式命中才导致静态扫描直接 rejected；未知外链只进 AI 审核复核
    passed = len(pattern_violations) == 0
    violations = list(pattern_violations)
    if link_scan.get('unknown_domains'):
        # 仅在 violations 里追加"提示"（让日志可见），但不影响 passed 状态
        violations.append(
            f'发现 {len(link_scan["unknown_domains"])} 个未知外链域名，将由 AI 复核: '
            + ', '.join(link_scan['unknown_domains'][:10])
        )
    return {
        'passed': passed,
        'violations': violations,
        'pattern_violations': pattern_violations,
        'external_links': link_scan,
    }


def _repack_and_upload(homepage: Dict[str, Any], file_list: List[Dict[str, Any]],
                       entry_path: str = '') -> Dict[str, Any]:
    """将解压后的文件重新上传到 OSS 的 homepage 目录，并为每个文件创建 upload_files 记录（biz_type=homepage）

    配额处理：
    - 每个重打包文件写入 upload_files
    - 同时累加 user_storage_quota.used_bytes（服务器内部上传，不走 reserved_bytes）
    - 返回 file_manifest，每项都带 upload_file_id，便于后续审核通过时统一管理和删除时清理

    参数 entry_path：解压阶段识别出的入口文件 path（如 'index.html' 或 'dist/index.html'）。若为空则按
                    "path=='index.html' → 深度最浅的 .../index.html → 失败" 顺序兜底。
    """
    safe_uid = str(homepage.get('uid', '') or '').strip()
    safe_of_uid = str(homepage.get('of_uid', '') or '').strip()
    safe_homepage_id = str(homepage.get('homepage_id', '') or '').strip()
    target_type = str(homepage.get('target_type', '') or '').strip() or (
        'tmp_user_profile' if is_tmp_user_uid(safe_of_uid) else 'user_profile'
    )
    base_prefix = f'{safe_uid}/{safe_of_uid}/homepage/{safe_homepage_id}'
    now_text = format_time_text()

    entry_object_key = ''
    file_manifest: List[Dict[str, Any]] = []
    upload_file_documents: List[Dict[str, Any]] = []
    total_repacked_bytes = 0
    safe_entry_path = str(entry_path or '').strip()

    for file_info in file_list:
        path = file_info['path']
        content = file_info['content']
        file_size = int(file_info.get('size', 0) or 0)
        object_key = f'{base_prefix}/{path}'
        content_type = _guess_content_type(path)
        file_ext = extract_file_extension(path) or path.rsplit('.', 1)[-1].lower() if '.' in path else ''

        # 入口匹配优先级：显式 entry_path > 根目录 index.html
        is_entry = False
        if safe_entry_path and path == safe_entry_path:
            is_entry = True
        elif path in ('index.html', 'index.htm'):
            is_entry = True
        # 入口兜底预检测：形如 .../index.html 且未被显式 entry 命中的，也先改写避免后续才识别为时已晚
        if not is_entry and (path.endswith('/index.html') or path.endswith('/index.htm')):
            # 最后如果别的路径最终没成为 entry_object_key，这里的改写只是"保险多做"不影响正确性
            is_entry = True

        # 入口 HTML：上传前清洗 base 标签 + 把 /xxx 绝对路径改相对路径，解决 OSS 子目录下资源全 404 的问题
        if is_entry and isinstance(content, (bytes, bytearray)) and file_ext in ('html', 'htm'):
            rewritten = _rewrite_entry_html_to_relative_base(bytes(content))
            if rewritten is not content and rewritten != content:
                content = rewritten
                file_size = len(content)
                file_info['content'] = content
                file_info['size'] = file_size

        # JS / CSS：把源码里的绝对根路径 "/images/xxx" 改为相对路径 "images/xxx"
        # 原因：vite base:'./' 只处理 index.html 里的 <script>/<link> 标签，
        #       不处理 React 组件里的字符串路径（如 icon: '/images/xxx.png'）和 CSS url() 里的 /xxx。
        #       浏览器从 OSS 子目录加载 JS/CSS 后，这些 /xxx 会解析为 oss 域名根 → 404。
        #       改成无前导 / 的相对路径后，浏览器以 index.html 所在目录为基准解析 → 正确。
        if isinstance(content, (bytes, bytearray)) and file_ext in ('js', 'mjs', 'css'):
            rewritten = _rewrite_asset_paths_in_js_css(bytes(content), file_ext)
            if rewritten is not content and rewritten != content:
                content = rewritten
                file_size = len(content)
                file_info['content'] = content
                file_info['size'] = file_size

        # 1. 上传 OSS
        upload_result = upload_oss_object(object_key, content, content_type)
        if not upload_result.get('success'):
            # 上传中断：清理已经成功上传的 OSS 对象（尽力而为，不抛出）
            for already in file_manifest:
                try:
                    delete_oss_object(str(already.get('object_key', '') or '').strip())
                except Exception:
                    pass
            return {'success': False, 'message': f'上传文件失败: {path}'}
        if is_entry:
            entry_object_key = object_key
        # 2. 生成 upload_file 记录（不写入DB，等全部 OSS 上传成功后再批量写入 + 调整配额，避免中途失败留下脏记录）
        upload_file_id = generate_upload_file_id()
        repacked_doc = {
            'upload_file_id': upload_file_id,
            'uid': safe_uid,
            'biz_type': 'homepage',
            'object_key': object_key,
            'file_name': path.rsplit('/', 1)[-1],
            'file_ext': file_ext,
            'content_type': content_type,
            'file_size': file_size,
            'usage_status': 'active',
            'audit_status': 'active',
            'status': 'active',
            'target_type': target_type,
            'of_uid': safe_of_uid,
            'url': build_oss_public_url(object_key),
            'created_at': now_text,
            'updated_at': now_text,
        }
        upload_file_documents.append(repacked_doc)
        total_repacked_bytes += file_size
        file_manifest.append({
            'path': path,
            'object_key': object_key,
            'size': file_size,
            'content_type': content_type,
            'upload_file_id': upload_file_id,
        })

    # 兜底：如果前面没匹配到入口（显式 entry_path 空、根目录也无 index.html），找深度最浅的 .../index.html
    if not entry_object_key:
        best: Optional[Tuple[int, str]] = None
        for item in file_manifest:
            p = str(item.get('path', '') or '')
            if p.endswith('/index.html') or p.endswith('/index.htm') or p in ('index.html', 'index.htm'):
                depth = p.count('/')
                if best is None or depth < best[0]:
                    best = (depth, str(item.get('object_key', '') or ''))
        if best is not None:
            entry_object_key = best[1]

    # 3. 所有文件 OSS 上传成功后，批量写入 upload_files + 一次性累加 user_storage_quota.used_bytes
    summary_upload_id = ''
    if upload_file_documents:
        # 写入 upload_files（逐条 insert，保证每条都落盘）
        for repacked_doc in upload_file_documents:
            insert_result = db_operator.insert_one('upload_files', repacked_doc)
            if not insert_result.get('success'):
                logger.warning('重打包文件 upload_files 写入失败 | upload_file_id=%s | object_key=%s',
                               repacked_doc.get('upload_file_id'), repacked_doc.get('object_key'))
        # 写入一条汇总记录（storageGallery 中展示为"个人主页"）
        summary_upload_id = generate_upload_file_id()
        homepage_title = str(homepage.get('title', '') or '').strip()
        summary_doc = {
            'upload_file_id': summary_upload_id,
            'uid': safe_uid,
            'biz_type': 'homepage',
            'object_key': entry_object_key,
            'file_name': homepage_title or f'个人主页 {safe_homepage_id}',
            'file_ext': 'html',
            'content_type': 'text/html; charset=utf-8',
            'file_size': total_repacked_bytes,
            'usage_status': 'active',
            'audit_status': 'active',
            'status': 'active',
            'target_type': target_type,
            'of_uid': safe_of_uid,
            'url': build_oss_public_url(entry_object_key) if entry_object_key else '',
            'created_at': now_text,
            'updated_at': now_text,
        }
        db_operator.insert_one('upload_files', summary_doc)
        # 一次性累加存储配额（所有解压后文件总大小）
        if safe_uid and total_repacked_bytes > 0:
            quota_inc_result = db_operator.update_one(
                'user_storage_quota',
                {'uid': safe_uid},
                {'$inc': {'used_bytes': total_repacked_bytes}},
                upsert=False,
                use_set=False,
            )
            if not quota_inc_result.get('success'):
                logger.warning('重打包文件配额累加失败 | uid=%s | bytes=%s', safe_uid, total_repacked_bytes)

    return {
        'success': True,
        'message': '重打包上传成功',
        'data': {
            'entry_object_key': entry_object_key,
            'file_manifest': file_manifest,
            'total_repacked_bytes': total_repacked_bytes,
            'summary_upload_file_id': summary_upload_id,
        },
    }


def _mark_audit_failed(homepage_id: str, uid: str, reason: str) -> None:
    """审核过程异常（下载/解压/上传失败），回退状态"""
    db_operator.update_one('user_homepages', {'homepage_id': homepage_id}, {
        'status': 'rejected',
        'reject_reason': reason,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    _write_audit_log(homepage_id, uid, 'homepage_static', 'reject', {'error': reason})
    _send_system_message(uid, 'homepage_audit_failed', f'homepage_audit_failed:{homepage_id}',
                         '个人主页审核异常', reason, {'homepage_id': homepage_id})


def _process_audit_pass(homepage_id: str, uid: str, entry_object_key: str,
                         file_manifest: List[Dict[str, Any]], details: Dict[str, Any],
                         audit_source: str = 'homepage_static', is_reupload: bool = False,
                         summary_upload_file_id: str = '') -> None:
    now_text = format_time_text()
    safe_uid = str(uid or '').strip()
    homepage_find = db_operator.find_one('user_homepages', {'homepage_id': homepage_id})
    homepage_doc = (homepage_find.get('data') or {}) if homepage_find.get('success') else {}
    current_version = int(homepage_doc.get('version', 1) or 1)

    # 写入审核结果（版本递增）
    new_version = current_version + 1 if is_reupload else current_version
    update_fields: Dict[str, Any] = {
        'status': 'active',
        'entry_object_key': entry_object_key,
        'file_manifest': file_manifest,
        'version': new_version,
        'published_at': now_text,
        'audit_source': audit_source,
        'audit_result_suggest': 'pass',
        'reject_reason': '',
        'updated_at': now_text,
    }
    if summary_upload_file_id:
        update_fields['summary_upload_file_id'] = summary_upload_file_id
    db_operator.update_one('user_homepages', {'homepage_id': homepage_id}, update_fields, upsert=False, use_set=True)
    # 消费审核配额
    increment_audit_used(safe_uid)

    # ============== 关键：原始 ZIP → 重打包文件，配额"平账"处理 ==============
    try:
        original_upload_file_id = str(homepage_doc.get('upload_file_id', '') or '').strip()
        if original_upload_file_id:
            original_file_find = db_operator.find_one('upload_files', {'upload_file_id': original_upload_file_id})
            if original_file_find.get('success') and original_file_find.get('data'):
                original_upload_file = original_file_find['data']
                cleanup_result = batch_cleanup_upload_files([original_upload_file], scene_name='个人主页原始ZIP平账')
                if not cleanup_result.get('success'):
                    logger.warning('审核通过-原始ZIP清理失败 | homepage_id=%s | upload_file_id=%s | message=%s',
                                   homepage_id, original_upload_file_id, cleanup_result.get('message', ''))
                else:
                    logger.info('审核通过-原始ZIP清理成功 | homepage_id=%s | released_bytes=%s',
                                homepage_id, cleanup_result.get('data', {}).get('released_bytes', 0))
    except Exception:
        logger.exception('审核通过-原始ZIP清理异常 | homepage_id=%s', homepage_id)

    _write_audit_log(homepage_id, safe_uid, audit_source, 'pass', details)
    _send_system_message(safe_uid, 'homepage_audit_pass', f'homepage_audit_pass:{homepage_id}',
                         '个人主页审核通过', '您的个人主页已审核通过并发布，可以分享给他人查看。', {'homepage_id': homepage_id})


def _process_audit_reject(homepage_id: str, uid: str, reason: str, details: Dict[str, Any],
                          audit_source: str = 'homepage_static') -> None:
    now_text = format_time_text()
    db_operator.update_one('user_homepages', {'homepage_id': homepage_id}, {
        'status': 'rejected',
        'reject_reason': reason,
        'audit_source': audit_source,
        'audit_result_suggest': 'risky',
        'updated_at': now_text,
    }, upsert=False, use_set=True)
    # 消费审核配额
    increment_audit_used(uid)
    _write_audit_log(homepage_id, uid, audit_source, 'reject', details)
    _send_system_message(uid, 'homepage_audit_reject', f'homepage_audit_reject:{homepage_id}',
                         '个人主页审核未通过', f'您的个人主页审核未通过，原因：{reason}。可修改后重新上传。', {'homepage_id': homepage_id})


def _write_audit_log(homepage_id: str, uid: str, audit_source: str, result: str, details: Dict[str, Any]) -> None:
    db_operator.insert_one('homepage_audit_logs', {
        'audit_log_id': generate_homepage_audit_log_id(),
        'homepage_id': homepage_id,
        'uid': uid,
        'audit_source': audit_source,
        'audit_task_id': '',
        'result': result,
        'details': details,
        'created_at': format_time_text(),
    })


def _send_system_message(uid: str, message_type: str, biz_key: str,
                         title: str, content: str, payload: Dict[str, Any]) -> None:
    """写入系统消息到 messages 集合"""
    now_text = format_time_text()
    message_document = {
        'message_id': generate_message_id(),
        'sender_uid': 'system',
        'carete_at': now_text,
        'recv_uids': [str(uid or '').strip()],
        'read_uids': [],
        'approval_groups': [],
        'biz_key': biz_key,
        'message_type': message_type,
        'message_status': 'done',
        'executed_status': True,
        'executed_at': now_text,
        'payload': {'title': title, 'content': content, **payload},
    }
    try:
        db_operator.insert_one('messages', message_document)
    except Exception:
        logger.exception('系统消息写入失败 | uid=%s | type=%s', uid, message_type)


# ============================================================
# 绑定分享
# ============================================================

def bind_share(uid: str, homepage_id: str, share_id: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    safe_share_id = str(share_id or '').strip()
    if not safe_uid or not safe_homepage_id or not safe_share_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}
    # 校验 share_id 归属：share_career 集合中 uid 必须是当前用户或其管理的 of_uid
    share_result = db_operator.find_one('share_career', {'share_id': safe_share_id})
    if not share_result.get('success') or not share_result.get('data'):
        return {'success': False, 'message': '分享页不存在'}
    share_document = share_result['data']
    share_owner_uid = str(share_document.get('uid', '') or '').strip()
    share_target_uid = str(share_document.get('target_uid', '') or share_owner_uid).strip()
    if share_owner_uid != safe_uid and share_target_uid != str(homepage.get('of_uid', '') or '').strip():
        if not can_manage_target_user(safe_uid, share_owner_uid):
            return {'success': False, 'message': '无权绑定该分享页'}
    db_operator.update_one('user_homepages', {'homepage_id': safe_homepage_id}, {
        'bind_share_id': safe_share_id,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    return {'success': True, 'message': '绑定分享页成功', 'data': {'bind_share_id': safe_share_id}}


# ============================================================
# 列表 / 详情 / 删除
# ============================================================

def get_my_list(uid: str, of_uid: str = '', status: str = '', page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    query: Dict[str, Any] = {'uid': safe_uid, 'status': {'$ne': 'deleted'}}
    safe_of_uid = str(of_uid or '').strip()
    if safe_of_uid:
        query['of_uid'] = safe_of_uid
    safe_status = str(status or '').strip()
    if safe_status:
        query['status'] = safe_status
    safe_page = max(1, int(page or 1))
    safe_page_size = max(1, min(int(page_size or 20), 100))
    skip = (safe_page - 1) * safe_page_size
    find_result = db_operator.find_many(
        'user_homepages', query=query,
        sort=[('created_at', -1)],
        skip=skip, limit=safe_page_size,
    )
    if not find_result.get('success'):
        return {'success': False, 'message': '查询失败'}
    raw_list = find_result.get('data') or []
    homepage_list = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        homepage_list.append(_build_homepage_summary(item))
    return {
        'success': True,
        'message': '获取列表成功',
        'data': {'homepage_list': homepage_list, 'page': safe_page, 'page_size': safe_page_size},
    }


def _build_homepage_summary(homepage: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'homepage_id': str(homepage.get('homepage_id', '') or '').strip(),
        'of_uid': str(homepage.get('of_uid', '') or '').strip(),
        'title': str(homepage.get('title', '') or '').strip(),
        'status': str(homepage.get('status', '') or '').strip(),
        'version': int(homepage.get('version', 1) or 1),
        'file_size': int(homepage.get('file_size', 0) or 0),
        'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
        'reject_reason': str(homepage.get('reject_reason', '') or '').strip(),
        'published_at': str(homepage.get('published_at', '') or '').strip(),
        'view_count': int(homepage.get('view_count', 0) or 0),
        'report_count': int(homepage.get('report_count', 0) or 0),
        'created_at': str(homepage.get('created_at', '') or '').strip(),
    }


def update_info(uid: str, homepage_id: str, title: str = '', description: str = '') -> Dict[str, Any]:
    """修改主页标题和描述（不影响代码包和审核状态）"""
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id, 'status': {'$ne': 'deleted'}})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}

    safe_title = str(title or '').strip()
    safe_description = str(description or '').strip()
    if not safe_title:
        return {'success': False, 'message': '标题不能为空'}
    if len(safe_title) > 50:
        return {'success': False, 'message': '标题不能超过50个字'}
    if len(safe_description) > 200:
        return {'success': False, 'message': '描述不能超过200个字'}

    update_fields: Dict[str, Any] = {
        'title': safe_title,
        'updated_at': format_time_text(),
    }
    # description 允许传空串清空，所以总是更新
    update_fields['description'] = safe_description

    db_operator.update_one('user_homepages', {'homepage_id': safe_homepage_id}, update_fields, upsert=False, use_set=True)
    logger.info('[HOMEPAGE] 修改主页信息 | homepage_id=%s | uid=%s | title=%s', safe_homepage_id, safe_uid, safe_title)
    return {'success': True, 'message': '修改成功', 'data': {'homepage_id': safe_homepage_id, 'title': safe_title, 'description': safe_description}}


def get_detail(uid: str, homepage_id: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id, 'status': {'$ne': 'deleted'}})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权查看'}
    return {
        'success': True,
        'message': '获取详情成功',
        'data': {
            'homepage_id': str(homepage.get('homepage_id', '') or '').strip(),
            'uid': str(homepage.get('uid', '') or '').strip(),
            'of_uid': str(homepage.get('of_uid', '') or '').strip(),
            'target_type': str(homepage.get('target_type', '') or '').strip(),
            'title': str(homepage.get('title', '') or '').strip(),
            'description': str(homepage.get('description', '') or '').strip(),
            'version': int(homepage.get('version', 1) or 1),
            'status': str(homepage.get('status', '') or '').strip(),
            'upload_file_id': str(homepage.get('upload_file_id', '') or '').strip(),
            'oss_url': str(homepage.get('oss_url', '') or '').strip(),
            'file_size': int(homepage.get('file_size', 0) or 0),
            'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
            'reject_reason': str(homepage.get('reject_reason', '') or '').strip(),
            'audit_source': str(homepage.get('audit_source', '') or '').strip(),
            'pay_order_no': str(homepage.get('pay_order_no', '') or '').strip(),
            'agreement_version': str(homepage.get('agreement_version', '') or '').strip(),
            'published_at': str(homepage.get('published_at', '') or '').strip(),
            'view_count': int(homepage.get('view_count', 0) or 0),
            'report_count': int(homepage.get('report_count', 0) or 0),
            'created_at': str(homepage.get('created_at', '') or '').strip(),
            'updated_at': str(homepage.get('updated_at', '') or '').strip(),
        },
    }


def delete_homepage(uid: str, homepage_id: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '')).strip() != safe_uid:
        return {'success': False, 'message': '无权删除'}
    current_status = str(homepage.get('status', '') or '').strip()
    # 兼容：历史软删除记录，若已是 deleted 状态则直接彻底清理资源并硬删文档
    was_soft_deleted = current_status == 'deleted'

    errors: List[str] = []

    # ---------- 1. 清理重打包文件（file_manifest 中带 upload_file_id 的 homepage 文件）----------
    file_manifest = homepage.get('file_manifest') or []
    repacked_upload_file_ids = [
        str(item.get('upload_file_id', '') or '').strip()
        for item in file_manifest
        if isinstance(item, dict) and str(item.get('upload_file_id', '') or '').strip()
    ]
    if repacked_upload_file_ids:
        try:
            repacked_files_result = db_operator.find_many('upload_files', {'upload_file_id': {'$in': repacked_upload_file_ids}})
            repacked_files = repacked_files_result.get('data', []) if repacked_files_result.get('success') else []
            if repacked_files:
                cleanup_result = batch_cleanup_upload_files(repacked_files, scene_name='个人主页重打包文件')
                if not cleanup_result.get('success'):
                    errors.append(f'重打包文件清理失败: {cleanup_result.get("message", "")}')
                else:
                    logger.info('delete_homepage-重打包清理成功 | homepage_id=%s | deleted_count=%s | released_bytes=%s',
                                safe_homepage_id,
                                cleanup_result.get('data', {}).get('deleted_count', 0),
                                cleanup_result.get('data', {}).get('released_bytes', 0))
        except Exception:
            logger.exception('delete_homepage-重打包清理异常 | homepage_id=%s', safe_homepage_id)
            errors.append('重打包文件清理异常')
    else:
        # 兼容旧记录：file_manifest 没有 upload_file_id，只能按 object_key 手动删 OSS（配额无法精准退回，但尽力清 OSS）
        legacy_object_keys = [
            str(item.get('object_key', '') or '').strip()
            for item in file_manifest
            if isinstance(item, dict) and str(item.get('object_key', '') or '').strip()
        ]
        for object_key in legacy_object_keys:
            try:
                delete_oss_object(object_key)
            except Exception:
                pass

    # ---------- 清理汇总记录（storageGallery 中展示的个人主页记录）----------
    summary_id = str(homepage.get('summary_upload_file_id', '') or '').strip()
    if summary_id:
        try:
            db_operator.delete_many('upload_files', {'upload_file_id': summary_id})
            logger.info('delete_homepage-汇总记录清理 | homepage_id=%s', safe_homepage_id)
        except Exception:
            pass

    # ---------- 2. 清理原始 ZIP 文件（upload_files + OSS + 退回配额）----------
    original_upload_file_id = str(homepage.get('upload_file_id', '') or '').strip()
    if original_upload_file_id:
        try:
            original_file_result = db_operator.find_one('upload_files', {'upload_file_id': original_upload_file_id})
            if original_file_result.get('success') and original_file_result.get('data'):
                original_cleanup = batch_cleanup_upload_files([original_file_result['data']], scene_name='个人主页原始ZIP')
                if not original_cleanup.get('success'):
                    errors.append(f'原始ZIP清理失败: {original_cleanup.get("message", "")}')
                else:
                    logger.info('delete_homepage-原始ZIP清理成功 | homepage_id=%s | released_bytes=%s',
                                safe_homepage_id,
                                original_cleanup.get('data', {}).get('released_bytes', 0))
        except Exception:
            logger.exception('delete_homepage-原始ZIP清理异常 | homepage_id=%s', safe_homepage_id)
            errors.append('原始ZIP清理异常')

    # ---------- 3. 退回空间配额（homepage_quota.space_used -= 1）----------
    #    软删除时没有退回过配额，所以硬删时一定退回；若之前已经退回过，increment_space_used 会保证不会为负数
    try:
        increment_space_used(safe_uid, increment=-1)
    except Exception:
        logger.exception('delete_homepage-空间配额退回异常 | uid=%s | homepage_id=%s', safe_uid, safe_homepage_id)
        errors.append('空间配额退回异常')

    # ---------- 4. 真正硬删除 user_homepages 文档（不是改 status=deleted）----------
    delete_result = db_operator.delete_one('user_homepages', {'homepage_id': safe_homepage_id})
    if not delete_result.get('success'):
        errors.append(f'主页文档删除失败: {delete_result.get("message", "")}')

    if errors:
        logger.warning('delete_homepage 完成但有部分错误 | homepage_id=%s | was_soft_deleted=%s | errors=%s',
                       safe_homepage_id, was_soft_deleted, errors)
        return {'success': True, 'message': '删除完成（部分资源清理可能失败，请稍后重试）', 'warnings': errors}
    return {'success': True, 'message': '删除成功'}


# ============================================================
# 公开获取（无鉴权，web 渲染层调用）
# ============================================================

def get_published(homepage_id: str) -> Dict[str, Any]:
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '缺少主页标识'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id, 'status': {'$ne': 'deleted'}})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '')).strip() != 'active':
        return {'success': False, 'message': '主页未发布'}
    # 增加浏览数（异步容错）
    try:
        db_operator.update_one('user_homepages', {'homepage_id': safe_homepage_id},
                               {'view_count': int(homepage.get('view_count', 0) or 0) + 1},
                               upsert=False, use_set=True)
    except Exception:
        pass

    of_uid = str(homepage.get('of_uid', '') or '').strip()
    owner_info = get_userinfo_by_uid(of_uid) or {}
    entry_object_key = str(homepage.get('entry_object_key', '') or '').strip()
    file_manifest = homepage.get('file_manifest') or []
    # 补全每个文件的公网 URL
    manifest_with_url = []
    for item in file_manifest:
        if isinstance(item, dict):
            manifest_with_url.append({
                'path': str(item.get('path', '') or '').strip(),
                'url': build_oss_public_url(str(item.get('object_key', '') or '').strip()),
                'size': int(item.get('size', 0) or 0),
                'content_type': str(item.get('content_type', '') or '').strip(),
            })

    return {
        'success': True,
        'message': '获取主页成功',
        'data': {
            'homepage_id': safe_homepage_id,
            'title': str(homepage.get('title', '') or '').strip(),
            'description': str(homepage.get('description', '') or '').strip(),
            'entry_url': build_oss_public_url(entry_object_key) if entry_object_key else '',
            'entry_object_key': entry_object_key,
            'file_manifest': manifest_with_url,
            'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
            'owner': {
                'uid': of_uid,
                'nickname': str(owner_info.get('nickname', '') or '').strip(),
                'avatar_url': str(owner_info.get('avatar_url', '') or '').strip(),
                'introduction': str(owner_info.get('introduction', '') or '').strip(),
            },
            'published_at': str(homepage.get('published_at', '') or '').strip(),
        },
    }


def proxy_entry_html(homepage_id: str) -> Dict[str, Any]:
    """沙箱渲染层拉入口 HTML（无鉴权只读，不修改 OSS 上任何文件）

    背景：qingshi-web 沙箱要给 iframe 的 srcdoc 注入 <base> + 路径补丁脚本，
    必须先拿到 OSS 上 index.html 的文本。如果浏览器直接跨域 fetch OSS，
    受 OSS CORS 限制可能失败，所以走同源后端接口中转。

    返回：
      entry_url: 入口 HTML 的公网 OSS 完整 URL
      entry_base_url: entry_url 所在目录（末尾 /），前端用来做 <base>
      entry_html: 入口 HTML 原文文本（utf-8 解码）
    """
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '缺少主页标识'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id, 'status': {'$ne': 'deleted'}})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '')).strip() != 'active':
        return {'success': False, 'message': '主页未发布'}
    entry_object_key = str(homepage.get('entry_object_key', '') or '').strip()
    if not entry_object_key:
        return {'success': False, 'message': '入口文件未就绪'}
    entry_url = build_oss_public_url(entry_object_key)
    if not entry_url:
        return {'success': False, 'message': '入口 URL 构造失败'}

    last_slash = entry_url.rfind('/')
    entry_base_url = entry_url[: last_slash + 1] if last_slash > 0 else entry_url

    # 直接用公网 URL GET（资源 ACL=public-read，不需要鉴权），控制体积和超时防止恶意主页挂死
    try:
        resp = requests.get(entry_url, timeout=5, stream=True)
        if resp.status_code != 200:
            return {'success': False, 'message': f'入口文件不可达 HTTP {resp.status_code}'}
        # 安全上限：HTML 单文件 2 MB（主页 ZIP 上限 3MB，HTML 一般远小于这个）
        MAX_BYTES = 2 * 1024 * 1024
        chunks = []
        read_bytes = 0
        for chunk in resp.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            read_bytes += len(chunk)
            if read_bytes > MAX_BYTES:
                return {'success': False, 'message': '入口文件体积过大'}
            chunks.append(chunk)
        html_bytes = b''.join(chunks)
        # 按 utf-8 解码，容错（遇到无法解码的字节替换）
        entry_html = html_bytes.decode('utf-8', errors='replace')
    except Exception as exc:
        logger.exception('[proxy_entry_html] 拉取入口 HTML 异常 | homepage_id=%s', safe_homepage_id)
        return {'success': False, 'message': f'拉取入口 HTML 失败: {exc}'}

    return {
        'success': True,
        'message': 'OK',
        'data': {
            'entry_url': entry_url,
            'entry_base_url': entry_base_url,
            'entry_html': entry_html,
        },
    }


# ============================================================
# 举报
# ============================================================

def report_homepage(reporter_uid: str, homepage_id: str, report_type: str, report_content: str) -> Dict[str, Any]:
    safe_reporter_uid = str(reporter_uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    safe_report_type = str(report_type or '').strip()
    safe_report_content = str(report_content or '').strip()
    if not safe_reporter_uid or not safe_homepage_id or not safe_report_type:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '')).strip() not in ('active',):
        return {'success': False, 'message': '主页未发布，无需举报'}

    now_text = format_time_text()
    report_document = {
        'report_id': generate_homepage_report_id(),
        'homepage_id': safe_homepage_id,
        'reporter_uid': safe_reporter_uid,
        'report_type': safe_report_type,
        'report_content': safe_report_content,
        'created_at': now_text,
    }
    insert_result = db_operator.insert_one('homepage_reports', report_document)
    if not insert_result.get('success'):
        return {'success': False, 'message': '举报失败'}

    # 累加举报数，达到阈值自动下线
    new_count = int(homepage.get('report_count', 0) or 0) + 1
    update_fields: Dict[str, Any] = {
        'report_count': new_count,
        'updated_at': now_text,
    }
    auto_offline = False
    if new_count >= HOMEPAGE_REPORT_AUTO_OFFLINE_THRESHOLD:
        update_fields['status'] = 'rejected'
        update_fields['reject_reason'] = f'举报达 {HOMEPAGE_REPORT_AUTO_OFFLINE_THRESHOLD} 次自动下线，待人工复审'
        auto_offline = True
    db_operator.update_one('user_homepages', {'homepage_id': safe_homepage_id}, update_fields, upsert=False, use_set=True)

    if auto_offline:
        _send_system_message(
            str(homepage.get('uid', '') or '').strip(),
            'homepage_auto_offline',
            f'homepage_auto_offline:{safe_homepage_id}',
            '个人主页已自动下线',
            f'您的个人主页因举报达阈值已自动下线，待人工复审。',
            {'homepage_id': safe_homepage_id},
        )

    return {'success': True, 'message': '举报成功' + ('，主页已自动下线' if auto_offline else ''), 'data': {'auto_offline': auto_offline}}


# ============================================================
# AI 语义审核模块（homepage_ai_pending 集合 + 审核处理 + worker 入口）
# ============================================================

HOMEPAGE_AI_PENDING_COLLECTION = 'homepage_ai_pending'
HOMEPAGE_AUDIT_TASK_COLLECTION = 'homepage_audit_tasks'
# 审核中超时 180s：超过则 processing 失效，可以被其他 worker 抢回
HOMEPAGE_AI_PROCESSING_TIMEOUT_SECONDS = 180
# ZIP 处理超时（下载/解压/静态扫描/重打包上传）5 分钟：worker 崩溃后其他 worker 能抢回
HOMEPAGE_AUDIT_TASK_PROCESSING_TIMEOUT_SECONDS = 300
# 单个文件最大传给 AI 的字符数（避免 token 爆）
HOMEPAGE_AI_MAX_TEXT_CHARS_PER_FILE = 8000
# 传给 AI 的总字符上限（粗略控制，最后会再被 deepseek max_tokens 限制）
HOMEPAGE_AI_MAX_TOTAL_CHARS = 60000
# AI 审核失败（网络/API不可用）的兜底：超过 N 次后自动通过还是拒绝
HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS = 3  # 3 次失败后直接通过（宁可放过也别阻塞用户，静态扫描已经把恶意代码拦了）


def _generate_audit_task_id() -> str:
    return f"homepage_audit_task_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def _generate_ai_pending_id() -> str:
    return f"homepage_ai_pending_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def _homepage_file_to_text_snippets(file_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """把解压后的 [{path,content,size}] 切片成适合传给 LLM 的结构化摘要，控制总字符"""
    manifest_text_parts: List[str] = []
    index_html_content = ''
    image_count = 0
    video_count = 0
    other_binary_count = 0
    text_files_summary: List[Dict[str, Any]] = []
    remaining_chars = HOMEPAGE_AI_MAX_TOTAL_CHARS

    for file_info in file_list:
        path = file_info['path']
        ext = path.rsplit('.', 1)[-1].lower() if '.' in path else ''
        size = int(file_info.get('size', 0) or 0)
        if ext in ('png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'):
            image_count += 1
            manifest_text_parts.append(f'[图片] {path} ({size} bytes)')
            continue
        if ext in ('mp4', 'mov', 'webm', 'avi', 'mkv', 'm4v', '3gp'):
            video_count += 1
            manifest_text_parts.append(f'[视频] {path} ({size} bytes)')
            continue
        if ext in ('html', 'htm', 'css', 'js', 'mjs', 'json', 'txt', 'xml', 'csv'):
            try:
                text = file_info['content'].decode('utf-8', errors='ignore')
            except Exception:
                text = ''
            # 限制单文件字符
            snippet_max = min(HOMEPAGE_AI_MAX_TEXT_CHARS_PER_FILE, remaining_chars, max(0, len(text)))
            snippet = text[:snippet_max] if snippet_max > 0 else ''
            truncated = len(text) > snippet_max
            entry = {
                'path': path,
                'size': size,
                'snippet_chars': len(snippet),
                'truncated': truncated,
                'snippet': snippet,
            }
            text_files_summary.append(entry)
            remaining_chars = max(0, remaining_chars - len(snippet) - len(path) - 20)
            if path in ('index.html', 'index.htm'):
                index_html_content = snippet
            # manifest 行
            manifest_text_parts.append(f'[文本] {path} ({size} bytes, {len(snippet)} chars{snippet_max > 0 and truncated or "" and ", 截断" if truncated else ""})')
            continue
        other_binary_count += 1
        manifest_text_parts.append(f'[其他] {path} ({size} bytes)')

    return {
        'manifest_text': '\n'.join(manifest_text_parts),
        'index_html': index_html_content,
        'text_files': text_files_summary,
        'stats': {
            'image_count': image_count,
            'video_count': video_count,
            'other_binary_count': other_binary_count,
            'text_file_count': len(text_files_summary),
        },
    }


# ============================================================
# ZIP 异步处理任务（homepage_audit_tasks）：submit_audit 只入队，worker 异步处理
# ============================================================

def enqueue_audit_task(uid: str, homepage_id: str, oss_object_key: str,
                       of_uid: str = '', homepage_title: str = '',
                       is_reupload: bool = False) -> Dict[str, Any]:
    """入队 ZIP 处理任务：下载/解压/静态扫描/重打包/入 AI pending"""
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    safe_oss_object_key = str(oss_object_key or '').strip()
    if not safe_uid or not safe_homepage_id or not safe_oss_object_key:
        return {'success': False, 'message': '参数缺失'}
    task_id = _generate_audit_task_id()
    now_text = format_time_text()
    document = {
        'task_id': task_id,
        'uid': safe_uid,
        'homepage_id': safe_homepage_id,
        'of_uid': str(of_uid or '').strip(),
        'homepage_title': str(homepage_title or '').strip(),
        'oss_object_key': safe_oss_object_key,
        'is_reupload': bool(is_reupload),
        'status': 'pending',  # pending / processing / done / failed
        'retry_count': 0,
        'last_error': '',
        'processing_worker_id': '',
        'processing_started_at': '',
        'result': None,  # done 时记录结果 {stage, entry_object_key, pending_id...}
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_result = db_operator.insert_one(HOMEPAGE_AUDIT_TASK_COLLECTION, document)
    if not insert_result.get('success'):
        return {'success': False, 'message': f'写入ZIP处理任务失败: {insert_result.get("message", "")}'}
    logger.info('[HOMEPAGE AUDIT TASK] 入队成功 | task_id=%s | homepage_id=%s | uid=%s', task_id, safe_homepage_id, safe_uid)
    return {'success': True, 'data': {'task_id': task_id}}


def pull_next_audit_task(worker_id: str) -> Dict[str, Any]:
    """worker 拉取下一条 ZIP 处理任务：CAS 抢占避免并发"""
    safe_worker = str(worker_id or '').strip() or f'worker_{secrets.token_hex(4)}'
    now_text = format_time_text()
    timeout_before_text = format_time_text(int(now_ts() - HOMEPAGE_AUDIT_TASK_PROCESSING_TIMEOUT_SECONDS))
    priority_queries = [
        {'status': 'pending'},
        {'status': 'processing', 'processing_started_at': {'$lt': timeout_before_text}},
        # 失败但重试次数 <= 3 的，也允许重新抢（失败=临时网络问题）
        {'status': 'failed', 'retry_count': {'$lte': 3}},
    ]
    for query in priority_queries:
        find_result = db_operator.find_many(
            HOMEPAGE_AUDIT_TASK_COLLECTION,
            query,
            limit=3,
            sort=[('created_at', 1)],
        )
        if not find_result.get('success'):
            continue
        for candidate in (find_result.get('data') or []):
            task_id = str(candidate.get('task_id', '') or '').strip()
            if not task_id:
                continue
            original_status = str(candidate.get('status', '') or '').strip()
            cas_query = {'task_id': task_id, 'status': original_status}
            cas_update = {
                'status': 'processing',
                'processing_worker_id': safe_worker,
                'processing_started_at': now_text,
                'updated_at': now_text,
            }
            update_result = db_operator.update_one(
                HOMEPAGE_AUDIT_TASK_COLLECTION, cas_query, cas_update,
                upsert=False, use_set=True,
            )
            if update_result.get('success') and int(update_result.get('data', {}).get('matched_count', 0) or 0) > 0:
                reread = db_operator.find_one(HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': task_id})
                if reread.get('success') and reread.get('data'):
                    return {'success': True, 'data': reread['data'], 'worker_id': safe_worker}
                return {'success': True, 'data': {**candidate, **cas_update}, 'worker_id': safe_worker}
    return {'success': True, 'data': None, 'worker_id': safe_worker}


def _mark_audit_task_failed(task_id: str, error_message: str) -> None:
    """ZIP 处理临时失败：标回 failed，retry_count +1（最多 3 次后彻底 dead；仍在失败列表里，可后续排查）"""
    safe_task_id = str(task_id or '').strip()
    find_result = db_operator.find_one(HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id})
    doc = (find_result or {}).get('data') or {}
    retry_count = int(doc.get('retry_count', 0) or 0) + 1
    now_text = format_time_text()
    db_operator.update_one(
        HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id},
        {
            'status': 'failed',
            'retry_count': retry_count,
            'last_error': str(error_message or '')[:800],
            'processing_worker_id': '',
            'processing_started_at': '',
            'updated_at': now_text,
        },
        upsert=False, use_set=True,
    )
    logger.warning('[HOMEPAGE AUDIT TASK] 标记失败 | task_id=%s | retry=%s | error=%s',
                   safe_task_id, retry_count, error_message)


def run_audit_task(task_id: str, worker_id: str = '') -> Dict[str, Any]:
    """处理单条 ZIP 异步任务：下载ZIP → 解压校验 → 静态扫描 → AI审核 → 通过后重打包上传OSS → 发布/驳回
    AI 审核不通过时不上传 OSS，通过后才重打包上传并写入 active。
    返回 {success, data: {final_stage, status, reject_reason?, ...}}
    """
    safe_task_id = str(task_id or '').strip()
    if not safe_task_id:
        return {'success': False, 'message': '缺少task_id'}
    # 读取 task
    find_result = db_operator.find_one(HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '任务不存在'}
    task = find_result['data']
    safe_uid = str(task.get('uid', '') or '').strip()
    safe_homepage_id = str(task.get('homepage_id', '') or '').strip()
    oss_object_key = str(task.get('oss_object_key', '') or '').strip()
    of_uid = str(task.get('of_uid', '') or '').strip()
    homepage_title = str(task.get('homepage_title', '') or '').strip()
    task_retry_count = int(task.get('retry_count', 0) or 0)

    # 读取主页记录（验证状态 + 拿 repack 需要的字段）
    homepage_find = db_operator.find_one('user_homepages', {'homepage_id': safe_homepage_id})
    homepage = (homepage_find or {}).get('data') or {}
    if not homepage:
        _mark_audit_task_failed(safe_task_id, 'user_homepages不存在')
        return {'success': False, 'message': '主页不存在'}

    # 3. 下载 ZIP
    download_result = download_oss_object(oss_object_key)
    if not download_result.get('success'):
        err_msg = '文件下载失败: ' + str(download_result.get('message', ''))
        _mark_audit_failed(safe_homepage_id, safe_uid, err_msg)
        _mark_audit_task_failed(safe_task_id, err_msg)
        return {'success': False, 'message': err_msg, 'data': {'final_stage': 'download'}}

    zip_content = download_result['data']['content']
    # 4. 解压 + 校验（file_list 是内存中的 [{path,content(bytes),size}]）
    unpack_result = _unpack_and_validate_zip(zip_content)
    del zip_content  # 立刻释放，省内存
    if not unpack_result.get('success'):
        msg = unpack_result.get('message', '解压校验失败')
        _mark_audit_failed(safe_homepage_id, safe_uid, msg)
        # 解压/结构错误属于用户数据错，重试没用，直接标 done（已落库 rejected，不占重试名额）
        now_text = format_time_text()
        db_operator.update_one(
            HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id},
            {'status': 'done', 'result': {'final_stage': 'unpack', 'status': 'rejected', 'reject_reason': msg},
             'processing_worker_id': '', 'processing_started_at': '', 'updated_at': now_text},
            upsert=False, use_set=True,
        )
        return {'success': True, 'data': {'final_stage': 'unpack', 'status': 'rejected', 'reject_reason': msg}}

    file_list = unpack_result['data']['file_list']
    total_size = unpack_result['data']['total_size']
    entry_path = str(unpack_result['data'].get('entry_path') or '').strip()

    # 5. 静态扫描（只拦截 eval/newFunction 等危险模式；外链交由 AI 复核）
    scan_result = _static_scan_files(file_list)
    if not scan_result['passed']:
        reject_reason = '静态扫描未通过：' + '; '.join(scan_result['violations'][:5])
        audit_log_details = {
            'file_count': len(file_list),
            'total_size': total_size,
            'scan_result': scan_result,
        }
        _process_audit_reject(safe_homepage_id, safe_uid, reject_reason, audit_log_details)
        now_text = format_time_text()
        db_operator.update_one(
            HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id},
            {'status': 'done',
             'result': {'final_stage': 'static_scan', 'status': 'rejected', 'reject_reason': reject_reason},
             'processing_worker_id': '', 'processing_started_at': '', 'updated_at': now_text},
            upsert=False, use_set=True,
        )
        return {'success': True, 'data': {'final_stage': 'static_scan', 'status': 'rejected', 'reject_reason': reject_reason}}

    # 6. AI 语义审核（复用内存中的 file_list，通过后才上传 OSS，不通过不占存储）
    # 审核失败（网络/LLM异常）：累计 task_retry_count，超过 HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS 次兜底放行
    now_text = format_time_text()
    homepage_context = {
        'homepage_id': safe_homepage_id,
        'homepage_title': homepage_title,
        'of_uid': of_uid,
    }
    static_audit_log_details: Dict[str, Any] = {
        'file_count': len(file_list),
        'total_size': total_size,
        'scan_result': scan_result,
    }
    # 7.1 从 file_list 切片成 LLM 可消费的结构化数据（控制总字符量）
    ai_payload = _homepage_file_to_text_snippets(file_list)
    # merge static_scan_result 供 AI 审核未知外链
    ai_payload['static_scan_result'] = scan_result
    logger.info('[HOMEPAGE AUDIT TASK] 开始AI审核 | task_id=%s | homepage_id=%s | retry=%d',
                safe_task_id, safe_homepage_id, task_retry_count)
    ai_result = _call_llm_for_homepage_audit(ai_payload, homepage_context)

    if ai_result is None:
        # AI 临时失败：判断是否达到兜底重试次数
        if task_retry_count >= HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS:
            logger.warning('[HOMEPAGE AUDIT TASK] AI审核达到最大重试次数 %d，兜底放行 | task_id=%s | homepage_id=%s',
                           HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS, safe_task_id, safe_homepage_id)
            final_decision = 'pass'
            final_reason = f'AI审核接口多次失败，系统自动放行（静态扫描已通过），共重试{task_retry_count}次'
            final_ai_record: Dict[str, Any] = {
                'decision': final_decision,
                'reason': final_reason,
                'fallback_triggered': True,
                'fallback_retry_count': task_retry_count,
            }
        else:
            err_msg = 'AI审核接口调用临时失败，等待重试'
            _mark_audit_task_failed(safe_task_id, err_msg)
            logger.warning('[HOMEPAGE AUDIT TASK] AI审核临时失败，已标回 failed 等待下轮重试 | task_id=%s | retry=%d/%d',
                           safe_task_id, task_retry_count + 1, HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS)
            return {'success': True, 'data': {'final_stage': 'ai_audit', 'status': 'retry', 'retry': True, 'reject_reason': err_msg}}
    else:
        final_decision = ai_result['decision']
        final_reason = ai_result['reason']
        final_ai_record = dict(ai_result)

    # 8. 合并 AI 结果到审核日志，按 decision 执行发布/驳回
    details_with_ai: Dict[str, Any] = {
        **static_audit_log_details,
        'ai_audit': {
            'worker_id': str(worker_id or ''),
            'decision': final_decision,
            'reason': final_reason,
            'recorded_at': now_text,
            **({'fallback_triggered': True} if final_ai_record.get('fallback_triggered') else {}),
        },
    }
    entry_object_key = ''
    file_manifest: List[Dict[str, Any]] = []
    if final_decision == 'pass':
        # 6.5 重新上传：先清理旧版本 OSS 文件 + upload_files 记录，避免重打包时唯一索引冲突
        if task.get('is_reupload'):
            old_manifest = homepage.get('file_manifest') or []
            if old_manifest:
                for item in old_manifest:
                    if isinstance(item, dict):
                        try:
                            delete_oss_object(str(item.get('object_key', '') or '').strip())
                        except Exception:
                            pass
                old_upload_ids = [
                    str(item.get('upload_file_id', '') or '').strip()
                    for item in old_manifest
                    if isinstance(item, dict) and str(item.get('upload_file_id', '') or '').strip()
                ]
                if old_upload_ids:
                    try:
                        db_operator.delete_many('upload_files', {'upload_file_id': {'$in': old_upload_ids}})
                        logger.info('reupload-旧upload_files清理 | homepage_id=%s | count=%s', safe_homepage_id, len(old_upload_ids))
                    except Exception:
                        logger.exception('reupload-旧upload_files清理异常 | homepage_id=%s', safe_homepage_id)
            # 清旧汇总记录
            old_summary_id = str(homepage.get('summary_upload_file_id', '') or '').strip()
            if old_summary_id:
                try:
                    db_operator.delete_many('upload_files', {'upload_file_id': old_summary_id})
                    logger.info('reupload-旧汇总记录清理 | homepage_id=%s', safe_homepage_id)
                except Exception:
                    logger.exception('reupload-旧汇总记录清理异常 | homepage_id=%s', safe_homepage_id)

        # 7. 审核通过 → 重打包上传到 OSS
        repack_result = _repack_and_upload(homepage, file_list, entry_path=entry_path)
        if not repack_result.get('success'):
            err_msg = '重打包上传失败: ' + str(repack_result.get('message', ''))
            _mark_audit_failed(safe_homepage_id, safe_uid, err_msg)
            _mark_audit_task_failed(safe_task_id, err_msg)
            del file_list
            return {'success': False, 'message': err_msg, 'data': {'final_stage': 'repack'}}

        entry_object_key = str(repack_result['data'].get('entry_object_key') or '').strip()
        file_manifest = repack_result['data']['file_manifest']
        total_repacked_bytes = int(repack_result.get('data').get('total_repacked_bytes', 0) or 0)

        # 兜底：重打包后 entry 仍为空
        if not entry_object_key:
            err_msg = '重打包后仍未找到入口文件 index.html，请确认 ZIP 包不是空壳（可包含 dist/ 子目录，但内必须有 index.html）'
            reject_details: Dict[str, Any] = {
                'file_count': len(file_list),
                'total_size': total_size,
                'scan_result': scan_result,
                'total_repacked_bytes': total_repacked_bytes,
                'entry_path_detected': entry_path,
            }
            _process_audit_reject(safe_homepage_id, safe_uid, err_msg, reject_details)
            db_operator.update_one(
                HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id},
                {'status': 'done',
                 'result': {'final_stage': 'repack', 'status': 'rejected', 'reject_reason': err_msg,
                            'entry_path_detected': entry_path},
                 'processing_worker_id': '', 'processing_started_at': '', 'updated_at': now_text},
                upsert=False, use_set=True,
            )
            del file_list
            return {'success': True, 'data': {'final_stage': 'repack', 'status': 'rejected', 'reject_reason': err_msg}}

        # 补上重打包后的审核详情
        details_with_ai['total_repacked_bytes'] = total_repacked_bytes
        details_with_ai['file_manifest_count'] = len(file_manifest)

        # 8. 审核通过，写 active 状态
        _process_audit_pass(
            homepage_id=safe_homepage_id,
            uid=safe_uid,
            entry_object_key=entry_object_key,
            file_manifest=file_manifest,
            details=details_with_ai,
            audit_source='homepage_ai',
            is_reupload=bool(task.get('is_reupload', False)),
            summary_upload_file_id=str(repack_result.get('data', {}).get('summary_upload_file_id', '') or '').strip(),
        )
        logger.info('[HOMEPAGE AUDIT TASK] AI审核通过，已发布 | task_id=%s | homepage_id=%s',
                    safe_task_id, safe_homepage_id)
    else:
        reason_text = 'AI审核未通过：' + final_reason
        _process_audit_reject(
            homepage_id=safe_homepage_id,
            uid=safe_uid,
            reason=reason_text,
            details=details_with_ai,
            audit_source='homepage_ai',
        )
        logger.info('[HOMEPAGE AUDIT TASK] AI审核拒绝 | task_id=%s | homepage_id=%s | reason=%s',
                    safe_task_id, safe_homepage_id, final_reason)

    # 9. 释放内存中的 file_list（虽然 GC 会回收，但显式 del 对大 ZIP 有帮助）
    del file_list

    # 10. 写 task.result，标记 done
    task_result_payload = {
        'final_stage': 'ai_audit',
        'status': final_decision,  # pass / reject
        'entry_object_key': entry_object_key,
        'file_manifest_count': len(file_manifest),
        'ai_decision': final_decision,
        'ai_reason': final_reason,
    }
    final_write = db_operator.update_one(
        HOMEPAGE_AUDIT_TASK_COLLECTION, {'task_id': safe_task_id},
        {
            'status': 'done',
            'result': task_result_payload,
            'processing_worker_id': '',
            'processing_started_at': '',
            'updated_at': now_text,
        },
        upsert=False, use_set=True,
    )
    if not final_write.get('success'):
        logger.warning('[HOMEPAGE AUDIT TASK] 任务完成写回失败 | task_id=%s', safe_task_id)
    logger.info('[HOMEPAGE AUDIT TASK] 全部完成 | task_id=%s | homepage_id=%s | ai_decision=%s',
                safe_task_id, safe_homepage_id, final_decision)
    return {'success': True, 'data': {**task_result_payload, 'task_id': safe_task_id}}


def enqueue_ai_pending(
    uid: str,
    homepage_id: str,
    entry_object_key: str,
    file_manifest: List[Dict[str, Any]],
    file_list: List[Dict[str, Any]],
    static_scan_result: Dict[str, Any],
    static_audit_log_details: Dict[str, Any],
    of_uid: str = '',
    homepage_title: str = '',
) -> Dict[str, Any]:
    """把一条 AI 待审核任务写入 homepage_ai_pending 集合"""
    pending_id = _generate_ai_pending_id()
    now_text = format_time_text()

    # 为了文档体积不过大，只保留文本文件的字符串化内容；二进制只保留路径和大小
    lite_payload = _homepage_file_to_text_snippets(file_list)

    document = {
        'pending_id': pending_id,
        'uid': str(uid or '').strip(),
        'homepage_id': str(homepage_id or '').strip(),
        'of_uid': str(of_uid or '').strip(),
        'homepage_title': str(homepage_title or '').strip(),
        'entry_object_key': str(entry_object_key or '').strip(),
        'file_manifest': file_manifest or [],
        'static_scan_result': static_scan_result or {},
        'static_audit_log_details': static_audit_log_details or {},
        'ai_payload_preview': lite_payload,
        'status': 'pending',  # pending / processing / done
        'retry_count': 0,
        'last_error': '',
        'processing_worker_id': '',
        'processing_started_at': '',
        'ai_result': None,  # 审核完成后记录
        'created_at': now_text,
        'updated_at': now_text,
    }
    result = db_operator.insert_one(HOMEPAGE_AI_PENDING_COLLECTION, document)
    if not result.get('success'):
        return {'success': False, 'message': f'写入AI待审核集合失败: {result.get("message", "")}'}
    logger.info('[HOMEPAGE AI] 入队成功 | pending_id=%s | homepage_id=%s | uid=%s',
                pending_id, homepage_id, uid)
    return {'success': True, 'data': {'pending_id': pending_id}}


def pull_next_ai_pending(worker_id: str) -> Dict[str, Any]:
    """worker 拉取下一条待审核：
    - 优先 status=pending 且 created_at 最老的
    - 其次 status=processing 且 processing_started_at 超过 180s 已超时（宕机 worker 遗留）
    - 成功时用 find_one_and_update 风格 CAS：条件匹配才改为 processing，避免并发抢
    """
    now_text = format_time_text()
    now_ts_int = now_ts()
    safe_worker = str(worker_id or '').strip() or f'worker_{secrets.token_hex(4)}'
    timeout_before_text = format_time_text(int(now_ts_int - HOMEPAGE_AI_PROCESSING_TIMEOUT_SECONDS))

    # 尝试 find_one + 条件 update 的 CAS：只在条件成立时改为 processing
    # 由于 db_operator 只提供 find_one / update_one 两个 API，做两层并发保护：
    # 1) 先取候选列表（按优先级排序，最多 3 条避免无意义重试）
    # 2) 对每条候选执行条件 update_one（带 status 原状态匹配），成功即抢到
    priority_queries = [
        {'status': 'pending'},
        {'status': 'processing', 'processing_started_at': {'$lt': timeout_before_text}},
    ]
    for query in priority_queries:
        find_result = db_operator.find_many(
            HOMEPAGE_AI_PENDING_COLLECTION,
            query,
            limit=3,
            sort=[('created_at', 1)],  # 1 = ASC，按 created_at 升序取最老的
        )
        if not find_result.get('success'):
            logger.warning('[HOMEPAGE AI] pull_next_ai_pending find_many 失败 | query=%s | msg=%s',
                           query, find_result.get('message', ''))
            continue
        candidates = find_result.get('data') or []
        if not candidates:
            # 不刷屏：无候选时静默跳过该 query
            continue
        logger.info('[HOMEPAGE AI] pull_next_ai_pending 命中候选 | query=%s | count=%d | first_pending_id=%s',
                    query, len(candidates), str((candidates[0] or {}).get('pending_id', '') or ''))
        for candidate in candidates:
            pending_id = str(candidate.get('pending_id', '') or '').strip()
            if not pending_id:
                continue
            original_status = str(candidate.get('status', '') or '').strip()
            # CAS update：只在 status 仍为原值时修改，防止并发抢
            cas_query = {'pending_id': pending_id, 'status': original_status}
            cas_update = {
                'status': 'processing',
                'processing_worker_id': safe_worker,
                'processing_started_at': now_text,
                'updated_at': now_text,
            }
            update_result = db_operator.update_one(
                HOMEPAGE_AI_PENDING_COLLECTION,
                cas_query,
                cas_update,
                upsert=False,
                use_set=True,
            )
            matched = int((update_result.get('data') or {}).get('matched_count', 0) or 0)
            if not (update_result.get('success') and matched > 0):
                logger.warning('[HOMEPAGE AI] CAS update 失败（被并发抢或已变状态） | pending_id=%s | matched=%s | msg=%s',
                               pending_id, matched, update_result.get('message', ''))
                continue
            # 成功抢到：重新读回最新值并返回
            logger.info('[HOMEPAGE AI] 抢到任务 | pending_id=%s | worker=%s', pending_id, safe_worker)
            reread = db_operator.find_one(HOMEPAGE_AI_PENDING_COLLECTION, {'pending_id': pending_id})
            if reread.get('success') and reread.get('data'):
                return {'success': True, 'data': reread['data'], 'worker_id': safe_worker}
            return {'success': True, 'data': {**candidate, **cas_update}, 'worker_id': safe_worker}
    return {'success': True, 'data': None, 'worker_id': safe_worker}


def _delete_ai_pending(pending_id: str) -> None:
    try:
        db_operator.delete_many(HOMEPAGE_AI_PENDING_COLLECTION, {'pending_id': str(pending_id or '').strip()})
        logger.info('[HOMEPAGE AI] 清理待审核记录 | pending_id=%s', pending_id)
    except Exception:
        logger.exception('[HOMEPAGE AI] 删除待审核记录异常 | pending_id=%s', pending_id)


def _mark_ai_pending_retry(pending_id: str, error_message: str) -> None:
    """AI 临时失败（网络/接口异常），写回重试次数，不删 pending 文档，下次再拉"""
    safe_pending = str(pending_id or '').strip()
    find_result = db_operator.find_one(HOMEPAGE_AI_PENDING_COLLECTION, {'pending_id': safe_pending})
    doc = (find_result or {}).get('data') or {}
    retry_count = int(doc.get('retry_count', 0) or 0) + 1
    now_text = format_time_text()
    db_operator.update_one(
        HOMEPAGE_AI_PENDING_COLLECTION,
        {'pending_id': safe_pending},
        {
            'status': 'pending',
            'retry_count': retry_count,
            'last_error': str(error_message or '')[:500],
            'processing_worker_id': '',
            'processing_started_at': '',
            'updated_at': now_text,
        },
        upsert=False,
        use_set=True,
    )
    logger.warning('[HOMEPAGE AI] 临时失败，标回 pending 等待重试 | pending_id=%s | retry=%s | error=%s',
                   safe_pending, retry_count, error_message)


def _call_llm_for_homepage_audit(ai_payload: Dict[str, Any],
                                 homepage_context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """调用 Deepseek 按安全规则判断 homepage 内容：返回 {'decision':'pass'|'reject', 'reason':'...'}"""
    if not DEEPSEEK_API_KEY:
        # 没配置 API Key：返回 None 让上层走重试兜底
        logger.warning('[HOMEPAGE AI] Deepseek API Key 未配置，跳过 AI 审核')
        return None

    index_html_content = str(ai_payload.get('index_html') or '')
    manifest_text = str(ai_payload.get('manifest_text') or '')
    stats = ai_payload.get('stats') or {}
    text_files = ai_payload.get('text_files') or []

    homepage_id = str(homepage_context.get('homepage_id') or '')
    homepage_title = str(homepage_context.get('homepage_title') or '')
    of_uid = str(homepage_context.get('of_uid') or '')

    # 规则提示（使用三引号字符串，内部引号/反斜杠都无需转义，避免语法错误）
    system_prompt = """你是一个严格的代码与内容安全审核员，负责审核微信小程序青史项目中用户上传的个人主页静态代码（ZIP 解压后的 index.html/js/css）。
你必须输出严格的 JSON，且只输出 JSON，不要任何额外文字（不要 ```json 包裹、不要解释）。JSON 必须包含以下字段：
  passed: 布尔值，true 表示审核通过，false 表示审核不通过；
  reason: 字符串，不超过 120 字。如果 passed=false 必须给出具体的违规原因；如果 passed=true 可简述放行依据。

判定规则（严格执行）：
【reject 条件，命中任意一条即 reject】
1. 内容包含政治敏感、色情淫秽、暴力血腥、赌博、毒品、恐怖主义、分裂国家、邪教、侮辱国家领导人等违法违规信息；
2. 内容包含辱骂、威胁、侮辱、人肉搜索、泄露他人隐私、造谣诽谤的文字或图片线索；
3. 包含任何联系方式：手机号、微信号、QQ号、邮箱、微信群二维码、公众号二维码、跳转付费加群等引流信息；
4. 明显是广告/推广/商业落地页，而非个人生平、纪念页、家族史等"青史"主题；
5. 出现任何疑似账号盗取、钓鱼、诱导点击的话术或伪按钮；
6. 包含针对特定民族、宗教、地域、性别、残疾等群体的歧视仇恨言论；
7. 静态扫描虽然已过，但代码里仍然出现明显绕过黑名单的混淆（如 base64 解码后拼 eval、下标拼关键字 atob、用字符串拼接 window['ev'+'al'] 等）；
8. 图片/视频文件名或文本描述中明显暗示未成年色情、自杀自残、暴力血腥等内容。
9. 注意：ES 动态 import()（如 import('./module.js')）是标准语法，不算违规，不需要因此 reject。

【外链复核规则】：下文"静态扫描发现的未知外链域名"列表里的域名，仅当出现真实资源加载才需要判断（只出现在 JS 注释里的，一律 pass）。
判断规则：
（1）必须 reject 的外链：
     a) 广告/追踪/数据分析/埋点类 — Google Analytics(google-analytics.com, analytics.js, analytics.*, ga.*, tagmanager.*)、
        Hotjar、Facebook/Meta Pixel、Doubleclick、Amazon Ad System、AdsByGoogle、Baidu Tongji/Union、
        友盟 umeng、TalkingData、神策 sensorsdata、GrowingIO、ZhugeIO 等所有 SDK 域名；
     b) 明显钓鱼/仿冒/成人/赌博/贷款/加密货币关键字 — 域名包含 fuck、porn、sex、xxx、casino、bet、slot、bitcoin、
        btc、crypto、eth、loan、cash、debt、pharmacy、replica、rolex、fake、login-（仿冒登录页）、
        verify、secure-update、gift-card、claim、prize 等高风险词汇；
     c) 来路不明的小众/陌生域名 — 域名长度过长、数字/无意义字母乱码、非 .com/.cn/.net/.org 等常见后缀但又查不出正规机构、
        拼写明显仿冒知名品牌（如 go0gle.com、faceboook.com、taoba0.com 等加数字/重复字母）；
     d) 远程接口/网络请求类（非纯静态资源）— 域名含 api.、rest.、graphql.、ws.、wss.、api/v 路径、
        或 URL 带 token=、apikey=、secret=、auth=、sign= 等查询参数；
     e) 非资源类跳转 — <meta http-equiv=refresh>、location.href、window.open、<a href> 等真实跳转外部域名（仅限跳转目的非资源）。

（2）允许 pass 的公开可信 CDN / 字体 / 图标 / JS 库域名（纯静态资源加载，不触发追踪，不收集用户数据）：
     — Google Fonts：fonts.googleapis.com、fonts.gstatic.com
     — Font Awesome：use.fontawesome.com、kit.fontawesome.com、cdn.fontawesome.com、pro.fontawesome.com
     — 公共 CDN：cdn.jsdelivr.net、unpkg.com、cdnjs.cloudflare.com、cdn.bootcss.com、cdn.bootcdn.net、
                lib.baomitu.com、staticfile.org、cdn.staticfile.org、upcdn.b0.upaiyun.com
     — Tailwind：cdn.tailwindcss.com
     — 国内字体/图标：at.alicdn.com、img.alicdn.com、iconfont.cn、lf*-cdn-tos.bytegoofy.com
     — 其他知名可信纯资源 CDN：polyfill.io、ajax.googleapis.com、code.jquery.com、maxcdn.bootstrapcdn.com、
                                 stackpath.bootstrapcdn.com、netdna.bootstrapcdn.com、cdn.sstatic.net、res.wx.qq.com
     注意：上列域名只在被用作 <link href>、<script src>、@import、url()、<img src> 等纯静态资源加载时放行；
          如果同一域名在代码里还出现了 fetch()、XMLHttpRequest、WebSocket、sendBeacon 等接口请求，仍然 reject。

（3）如果一个未知外链无法明确归类为（1）必须 reject 或（2）允许 pass（即灰色地带、判断不了用途）：
     一律宁可偏保守 reject，并在 reason 里写明「未知外链域名 xxx，出于安全考虑不予通过」。

（4）以上（1）（2）（3）仅对「真实资源请求/真实跳转」生效；仅出现在 JS 注释、license header、字符串常量（且无 DOM 拼 src 的证据）
     里的域名，一律视为"声明/注释引用"，不触发 reject。
     提示：上下文形如 /* Licensed under... */、// Source: https://github.com/...、/*! normalize.css v8.0.1 */ 这类一律放行。

【pass 条件】
不命中以上任何 reject 规则；或只有无伤大雅的拼写错误、样式选择，和青史主题相关（人物生平、年代回忆、家庭故事、个人作品展示、纪念页等）。

注意：静态扫描已经拦截了 eval/newFunction/父窗口/本地存储等危险 API 调用，并把「公开可信 CDN 白名单里的域名」提前放行。
你重点做【文本语义、主题合规、联系方式、混淆绕过、未知外链复核】这五类检查。
如果信息不足以判断违规，请默认 pass。
"""

    # 外链扫描结果（来自静态阶段，透传给 AI 做 context）
    external_links = (ai_payload.get('static_scan_result') or {}).get('external_links') or {}
    unknown_domains = external_links.get('unknown_domains') or []
    allowed_domains = external_links.get('allowed_domains') or []
    link_lines: List[str] = []
    if unknown_domains:
        link_lines.append('静态扫描发现的未知外链域名（需要你判断是否 reject）：')
        link_lines.extend([f'  - {d}' for d in unknown_domains])
    else:
        link_lines.append('静态扫描发现的未知外链域名：（无）')
    if allowed_domains:
        link_lines.append(f'业务白名单内的已知外链（已放行，无需关注）：{", ".join(allowed_domains)}')

    links_block = '\n'.join(link_lines)
    context_header = (
        "以下是一份待审核的个人主页静态代码包信息，仅限审核用途：\n"
        f"homepage_id: {homepage_id}\n"
        f"homepage_title: {homepage_title or '(空)'}\n"
        f"归属人 of_uid: {of_uid or '(空)'}\n"
        f"文件统计：文本 {stats.get('text_file_count', 0)} 个，图片 {stats.get('image_count', 0)} 个，"
        f"视频 {stats.get('video_count', 0)} 个，其他资源 {stats.get('other_binary_count', 0)} 个。\n"
        f"{links_block}\n\n"
        "文件清单（含类型、大小、截断字符数）：\n"
        f"{manifest_text}\n\n"
    )

    # index.html 优先放；然后放其他文本片段
    body_chunks: List[str] = []
    if index_html_content:
        body_chunks.append(
            f"—— index.html 正文（截断 {len(index_html_content)} chars）——\n{index_html_content}\n"
        )
    for entry in text_files:
        path = str(entry.get('path') or '')
        snippet = str(entry.get('snippet') or '')
        if path in ('index.html', 'index.htm') or not snippet:
            continue
        body_chunks.append(
            f"—— 文本文件 {path} （{entry.get('snippet_chars', 0)} chars，"
            f"{'已截断' if entry.get('truncated') else '未截断'}）——\n{snippet}\n"
        )
    user_content = context_header + ('\n'.join(body_chunks) if body_chunks else '（无文本文件可供审核）\n')

    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_content},
    ]

    # 优先用 ai.service 里已封装的 call_deepseek_analysis；否则本文件 fallback 直连（请求参数相同）
    raw: Optional[str] = None
    if _shared_call_deepseek_analysis is not None:
        try:
            logger.info('[HOMEPAGE AI] 调用 DeepSeek (共享封装) | model=%s | messages=%d', DEEPSEEK_MODEL, len(messages))
            raw = _shared_call_deepseek_analysis(messages, max_tokens=1024, temperature=0.1)
            logger.info('[HOMEPAGE AI] DeepSeek 返回 | raw_len=%s', len(str(raw or '')))
        except Exception as err:
            logger.warning('[HOMEPAGE AI] 共享AI分析调用异常：%s，改用 fallback 直连', err)
            raw = None

    if raw is None:
        try:
            url = f'{DEEPSEEK_API_BASE_URL}/chat/completions'
            logger.info('[HOMEPAGE AI] 调用 DeepSeek (fallback 直连) | url=%s | model=%s', url, DEEPSEEK_MODEL)
            response = requests.post(
                url,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
                },
                json={
                    'model': DEEPSEEK_MODEL,
                    'messages': messages,
                    'response_format': {'type': 'json_object'},
                    'max_tokens': 1024,
                    'temperature': 0.1,
                },
                timeout=90,
            )
            if response.status_code != 200:
                logger.error('[HOMEPAGE AI] LLM 返回 %s: %s', response.status_code, response.text[:300])
                return None
            result = response.json()
            choices = result.get('choices', [])
            if not choices:
                logger.error('[HOMEPAGE AI] LLM 无 choices: %s', response.text[:300])
                return None
            raw = choices[0].get('message', {}).get('content', '')
            logger.info('[HOMEPAGE AI] DeepSeek 返回 | raw_len=%s', len(str(raw or '')))
        except requests.exceptions.Timeout:
            logger.error('[HOMEPAGE AI] LLM 调用超时（90s）')
            return None
        except requests.exceptions.ConnectionError:
            logger.error('[HOMEPAGE AI] LLM 连接失败')
            return None
        except Exception as err:
            logger.error('[HOMEPAGE AI] LLM 调用异常: %s', err)
            return None

    if not raw:
        logger.warning('[HOMEPAGE AI] LLM 返回空内容，返回 None 触发重试')
        return None
    # 解析 JSON（兼容 ```json ... ``` 包裹）
    text = str(raw).strip()
    logger.info('[HOMEPAGE AI] LLM 原始返回 preview=%s', text[:500])
    if text.startswith('```'):
        text = text.strip('`')
        if text.lower().startswith('json'):
            text = text[4:]
        text = text.strip()
    try:
        parsed = json.loads(text)
    except Exception as err:
        logger.warning('[HOMEPAGE AI] LLM 返回非 JSON: %s | preview=%s', err, text[:200])
        return None

    # 兼容字段：优先 passed(bool)；兼容旧字段 decision("pass"/"reject")
    passed_raw = parsed.get('passed')
    decision_raw = str(parsed.get('decision', '') or '').strip().lower()
    if isinstance(passed_raw, bool):
        decision = 'pass' if passed_raw else 'reject'
    elif isinstance(passed_raw, str) and passed_raw.strip().lower() in ('true', 'false'):
        decision = 'pass' if passed_raw.strip().lower() == 'true' else 'reject'
    elif decision_raw in ('pass', 'reject'):
        decision = decision_raw
    else:
        logger.warning('[HOMEPAGE AI] LLM 未返回合法 passed/decision，按 pass 兜底 | raw=%s', text[:200])
        decision = 'pass'
        parsed['reason'] = (str(parsed.get('reason', '') or '') or 'AI无法判定，默认放行') + '（静态扫描已通过）'

    reason = str(parsed.get('reason', '') or '').strip()
    if decision == 'reject' and not reason:
        reason = 'AI未返回具体违规原因'
    if not reason:
        reason = 'AI未返回原因'
    logger.info('[HOMEPAGE AI] LLM 解析完成 | decision=%s | reason=%s', decision, reason[:120])
    return {'decision': decision, 'reason': reason[:150], 'raw_preview': text[:200]}


def run_ai_audit_for_pending_id(pending_id: str, worker_id: str = '') -> Dict[str, Any]:
    """worker 拿到一条 pending 后，执行完整 AI 审核：
    - 发 LLM 请求 → 获取 decision/reason
    - decision=pass  → 调用 _process_audit_pass → 发布
    - decision=reject → 调用 _process_audit_reject → 驳回并通知
    - 失败超 HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS 次：兜底 pass（静态扫描已拦住恶意代码，不能因 AI 故障阻塞用户）
    - 审核完成后删除 pending 记录
    """
    safe_pending = str(pending_id or '').strip()
    find_result = db_operator.find_one(HOMEPAGE_AI_PENDING_COLLECTION, {'pending_id': safe_pending})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': f'待审核记录不存在: {safe_pending}'}
    doc = find_result['data']
    uid = str(doc.get('uid', '') or '').strip()
    homepage_id = str(doc.get('homepage_id', '') or '').strip()
    entry_object_key = str(doc.get('entry_object_key', '') or '').strip()
    file_manifest = doc.get('file_manifest') or []
    static_audit_log_details = doc.get('static_audit_log_details') or {}
    ai_payload_preview = doc.get('ai_payload_preview') or {}
    retry_count = int(doc.get('retry_count', 0) or 0)

    if not uid or not homepage_id:
        _delete_ai_pending(safe_pending)
        return {'success': False, 'message': '待审核记录字段缺失，已清理'}

    # 1. 调 LLM（把 static_scan_result merge 进 ai_payload，供 AI 审核未知外链）
    static_scan_result = doc.get('static_scan_result') or {}
    merged_ai_payload = {
        **(ai_payload_preview if isinstance(ai_payload_preview, dict) else {}),
        'static_scan_result': static_scan_result,
    }
    ai_result = _call_llm_for_homepage_audit(
        merged_ai_payload,
        {
            'homepage_id': homepage_id,
            'homepage_title': doc.get('homepage_title', ''),
            'of_uid': doc.get('of_uid', ''),
        },
    )
    if ai_result is None:
        # 接口临时失败：看是否达到兜底次数
        if retry_count >= HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS:
            logger.warning('[HOMEPAGE AI] 达到最大重试次数 %s，兜底放行 | pending_id=%s | homepage_id=%s',
                           HOMEPAGE_AI_MAX_RETRY_BEFORE_PASS, safe_pending, homepage_id)
            final_decision = 'pass'
            final_reason = f'AI审核接口多次失败，系统自动放行（静态扫描已通过），共重试{retry_count}次'
            final_ai_record: Dict[str, Any] = {
                'decision': final_decision,
                'reason': final_reason,
                'fallback_triggered': True,
                'fallback_retry_count': retry_count,
            }
        else:
            _mark_ai_pending_retry(safe_pending, 'AI接口调用失败，等待重试')
            return {'success': True, 'message': 'AI接口暂时失败，已标回pending等待重试', 'data': {'retry': True}}
    else:
        final_decision = ai_result['decision']
        final_reason = ai_result['reason']
        final_ai_record = dict(ai_result)

    # 2. 写回 pending 文档的 ai_result（便于留痕，delete 之前先持久化）
    now_text = format_time_text()
    db_operator.update_one(
        HOMEPAGE_AI_PENDING_COLLECTION,
        {'pending_id': safe_pending},
        {
            'status': 'done',
            'ai_result': final_ai_record,
            'updated_at': now_text,
        },
        upsert=False,
        use_set=True,
    )

    # 3. 合并到审核日志 details
    details_with_ai: Dict[str, Any] = {
        **static_audit_log_details,
        'ai_audit': {
            'pending_id': safe_pending,
            'worker_id': str(worker_id or ''),
            'decision': final_decision,
            'reason': final_reason,
            'recorded_at': now_text,
            **({'fallback_triggered': True} if final_ai_record.get('fallback_triggered') else {}),
        },
    }

    # 4. 审核结果处理（同时扣审核配额 + 写系统消息 + 写 homepage_audit_logs）
    if final_decision == 'pass':
        # process_audit_pass：写 status=active，扣配额，清理原始 ZIP，写 audit_log（audit_source=homepage_ai），写系统消息
        _process_audit_pass(
            homepage_id=homepage_id,
            uid=uid,
            entry_object_key=entry_object_key,
            file_manifest=file_manifest,
            details=details_with_ai,
            audit_source='homepage_ai',
        )
        logger.info('[HOMEPAGE AI] 审核通过 | pending_id=%s | homepage_id=%s', safe_pending, homepage_id)
    else:
        reason_text = 'AI审核未通过：' + final_reason
        _process_audit_reject(
            homepage_id=homepage_id,
            uid=uid,
            reason=reason_text,
            details=details_with_ai,
            audit_source='homepage_ai',
        )
        logger.info('[HOMEPAGE AI] 审核拒绝 | pending_id=%s | homepage_id=%s | reason=%s',
                    safe_pending, homepage_id, final_reason)

    # 5. 完成后删除 pending 文档
    _delete_ai_pending(safe_pending)

    return {
        'success': True,
        'data': {
            'pending_id': safe_pending,
            'homepage_id': homepage_id,
            'decision': final_decision,
            'reason': final_reason,
        },
    }


def reset_monthly_audit_quota_for_all() -> Dict[str, Any]:
    """每月1号批量重置所有用户的免费审核配额（audit_free_used=0，audit_free_month=当月）。

    充值的永久配额（audit_paid_total/audit_paid_used）保持不变。
    使用 update_many 条件更新保证幂等：已经等于当前月的文档不会被重复修改。
    """
    current_month = _current_month_text()
    now_text = format_time_text()
    try:
        # 条件：audit_free_month 不等于当前月（包括字段不存在的旧文档）
        query = {
            '$or': [
                {'audit_free_month': {'$ne': current_month}},
                {'audit_free_month': {'$exists': False}},
            ]
        }
        update_data = {
            'audit_free_used': 0,
            'audit_free_month': current_month,
            'audit_free_total': HOMEPAGE_DEFAULT_AUDIT_QUOTA,  # 顺便兜底确保默认值为 2
            'updated_at': now_text,
        }
        # DBOperator 没有 update_many 包装，直接通过 pymongo collection 调用保证高效
        from utils.mongodb_utils import db_operator as _dbop
        collection = _dbop.get_collection('homepage_quota')
        if collection is None:
            return {'success': False, 'message': '数据库集合 homepage_quota 不可用'}
        update_result = collection.update_many(query, {'$set': update_data})
        matched = int(update_result.matched_count or 0)
        modified = int(update_result.modified_count or 0)
        logger.info('[HOMEPAGE QUOTA] 月初批量重置审核配额完成 | month=%s | matched=%s | modified=%s',
                    current_month, matched, modified)
        return {
            'success': True,
            'data': {
                'month': current_month,
                'matched_count': matched,
                'modified_count': modified,
            },
            'message': f'已重置 {modified} 个用户的当月免费审核配额',
        }
    except Exception as err:
        logger.exception('[HOMEPAGE QUOTA] 月初批量重置审核配额异常: %s', err)
        return {'success': False, 'message': f'批量重置失败: {err}'}
