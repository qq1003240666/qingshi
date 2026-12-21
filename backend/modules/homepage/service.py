"""个人主页（homepage）业务实现。

流程：前端调用 /homepage/get_zip_upload_signature 获取专用 bucket（OSS_HOMEPAGE_BUCKET）
POST 凭证直传 ZIP 到 {uid}/{homepage_id}/v{n}/source.zip（不经配额预占/确认）→ submit_audit /
resubmit_audit HEAD 校验后建 homepages(draft) + homepage_unpack_tasks(pending) +
user_homepage_quota.space_used+1 → worker.py 轮询任务异步解压 + 静态安全扫描 → 产物回传
{uid}/{homepage_id}/v{n}/ → pending_review → 管理员人工审核 → active 发布。
旧数据 homepage_unpacked/ 前缀仍落在通用 bucket，按 object_key 前缀自动分流。
"""
import base64
import hashlib
import hmac
import io
import json
import re
import time
import zipfile
from typing import Any, Dict, List, Optional, Tuple

import requests
import jwt

import config
from utils.jwt_utils import ALGORITHM, JWT_SECRET_KEY
from utils.mongodb_utils import db_operator
from utils.logging_utils import get_logger
from shared.time_utils import format_time_text, now_ts
from shared.uid_utils import (
    generate_homepage_id,
    generate_homepage_unpack_task_id,
    generate_homepage_report_id,
)
from shared.user_lookup import can_manage_target_user, get_userinfo_by_uid
from modules.common.service import (
    extract_file_extension,
    read_agreement_text,
    cleanup_upload_files_and_release_quota,
)
from modules.message.builders.homepage import (
    build_homepage_audit_pass_message,
    build_homepage_audit_reject_message,
    build_homepage_audit_failed_message,
    build_homepage_release_pass_message,
    build_homepage_release_reject_message,
    build_homepage_release_failed_message,
)

logger = get_logger('HOMEPAGE')

# ============================================================
# 常量
# ============================================================
HOMEPAGE_MAX_ZIP_SIZE = 3 * 1024 * 1024          # ZIP 上传上限 3MB
HOMEPAGE_MAX_UNPACKED_SIZE = 5 * 1024 * 1024     # 解压后总体积上限 5MB
HOMEPAGE_MAX_ENTRY_HTML_BYTES = 2 * 1024 * 1024  # proxy_entry 拉取入口 HTML 上限 2MB
HOMEPAGE_DEFAULT_SPACE_QUOTA = 3                 # 默认免费空间配额
HOMEPAGE_UNPACK_TASK_MAX_RETRY = 3               # 解压任务最大重试次数
HOMEPAGE_PREVIEW_TOKEN_EXPIRE_SECONDS = 30 * 60  # 管理员预览令牌有效期（秒）
HOMEPAGE_AGREEMENT_FILE = 'homepage_agreement.md'
HOMEPAGE_AGREEMENT_VERSION = '1.0'

# 外链白名单：OSS 自身域名（通用 bucket + 主页专用 bucket）+ 公开可信 CDN/字体/图标库
_HOMEPAGE_OSS_HOST = ''
if config.OSS_PUBLIC_BASE_URL:
    _HOMEPAGE_OSS_HOST = config.OSS_PUBLIC_BASE_URL.split('://', 1)[-1].split('/', 1)[0]
elif config.OSS_ENDPOINT and config.OSS_BUCKET:
    _endpoint = config.OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')
    _HOMEPAGE_OSS_HOST = f'{config.OSS_BUCKET}.{_endpoint}'

_HOMEPAGE_DEDICATED_OSS_HOST = ''
if config.OSS_HOMEPAGE_PUBLIC_BASE_URL:
    _HOMEPAGE_DEDICATED_OSS_HOST = config.OSS_HOMEPAGE_PUBLIC_BASE_URL.split('://', 1)[-1].split('/', 1)[0]
elif config.OSS_ENDPOINT and config.OSS_HOMEPAGE_BUCKET:
    _endpoint = config.OSS_ENDPOINT.replace('https://', '').replace('http://', '').strip('/')
    _HOMEPAGE_DEDICATED_OSS_HOST = f'{config.OSS_HOMEPAGE_BUCKET}.{_endpoint}'

HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS = [host for host in {_HOMEPAGE_OSS_HOST, _HOMEPAGE_DEDICATED_OSS_HOST} if host]
_HOMEPAGE_TRUSTED_CDN_DOMAINS = [
    'fonts.googleapis.com',
    'fonts.gstatic.com',
    'use.fontawesome.com',
    'kit.fontawesome.com',
    'cdn.fontawesome.com',
    'pro.fontawesome.com',
    'cdn.jsdelivr.net',
    'unpkg.com',
    'cdnjs.cloudflare.com',
    'cdn.bootcss.com',
    'cdn.bootcdn.net',
    'lib.baomitu.com',
    'staticfile.org',
    'cdn.staticfile.org',
    'upcdn.b0.upaiyun.com',
    'cdn.tailwindcss.com',
    'at.alicdn.com',
    'img.alicdn.com',
    'iconfont.cn',
    'lf1-cdn-tos.bytegoofy.com',
    'lf3-cdn-tos.bytegoofy.com',
    'lf6-cdn-tos.bytegoofy.com',
    'lf9-cdn-tos.bytegoofy.com',
]
HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS = HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS + _HOMEPAGE_TRUSTED_CDN_DOMAINS

# 外联扫描豁免域名：仅命名空间/DTD/协议声明、JS 库注释/license header 中出现的域名（非资源请求）
_HOMEPAGE_EXEMPT_DECLARATION_DOMAINS = {
    'www.w3.org',
    'w3.org',
    'schemas.openxmlformats.org',
    'purl.org',
    'xmlns.com',
    'ns.adobe.com',
    'www.idpf.org',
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
    'registry.npmjs.org',
    'opensource.org',
    'www.apache.org',
    'mit-license.org',
    'spdx.org',
}

# 危险 API 模式（静态扫描命中即 failed）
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
    r'fetch\s*\(\s*["\']https?:',
    r'new\s+WebSocket\s*\(',
    r'navigator\s*\.\s*sendBeacon',
]

# JS/CSS 里常见的静态资源绝对路径前缀（重打包时改相对路径）
_JS_CSS_STATIC_PREFIXES = ('/assets/', '/images/', '/icons/', '/fonts/', '/static/', '/media/')


# ============================================================
# OSS 自包含工具（common 的签名函数不支持 x-oss-* 头，此处私有实现；
# 主页 ZIP 与解压产物统一存放在专用 bucket OSS_HOMEPAGE_BUCKET，
# 旧数据 homepage_unpacked/ 前缀仍落在通用 bucket，按 key 前缀自动分流）
# ============================================================

_HOMEPAGE_LEGACY_PREFIX = 'homepage_unpacked/'  # 旧版数据目录前缀（通用 bucket）


def _get_homepage_bucket() -> str:
    """主页专用 bucket 名，未配置时回退通用 bucket（保证旧环境可启动）"""
    return config.OSS_HOMEPAGE_BUCKET or config.OSS_BUCKET


def _get_bucket_host(bucket: str, public_base_url: str = '') -> str:
    if public_base_url:
        return public_base_url.rstrip('/')
    endpoint = str(config.OSS_ENDPOINT or '').strip()
    if endpoint.startswith('http://') or endpoint.startswith('https://'):
        if '.aliyuncs.com' not in endpoint:
            return f"{endpoint.rstrip('/')}/{bucket}"
        return f"https://{bucket}.{endpoint.split('://', 1)[1].rstrip('/')}"
    return f'https://{bucket}.{endpoint}'


def _resolve_oss_target(object_key: str) -> Tuple[str, str]:
    """按 object_key 前缀分流 bucket：旧数据 homepage_unpacked/ → 通用 bucket，其余 → 主页专用 bucket。

    返回 (bucket, host)。
    """
    safe_key = str(object_key or '').strip().lstrip('/')
    if safe_key.startswith(_HOMEPAGE_LEGACY_PREFIX):
        return config.OSS_BUCKET, _get_bucket_host(config.OSS_BUCKET, config.OSS_PUBLIC_BASE_URL)
    bucket = _get_homepage_bucket()
    return bucket, _get_bucket_host(bucket, config.OSS_HOMEPAGE_PUBLIC_BASE_URL)


def build_homepage_public_url(object_key: str) -> str:
    """构造主页相关 OSS 对象的公网访问 URL（前缀感知新旧 bucket）"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return ''
    _, host = _resolve_oss_target(safe_key)
    return f'{host}/{safe_key}'


def _build_oss_auth_header(method: str, object_key: str, date_text: str, bucket: str,
                           content_md5: str = '', content_type: str = '',
                           oss_headers: Optional[Dict[str, str]] = None) -> str:
    """构建 OSS V1 签名 Authorization 头（支持 x-oss-* 规范头，用于 ACL 等）"""
    canonical_resource = f"/{bucket}/{str(object_key or '').lstrip('/')}"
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
        hmac.new(config.OSS_ACCESS_KEY_SECRET.encode('utf-8'),
                 canonical_string.encode('utf-8'),
                 hashlib.sha1).digest()
    ).decode('utf-8')
    return f'OSS {config.OSS_ACCESS_KEY_ID}:{signature}'


def _build_oss_http_date() -> str:
    return time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())


def _validate_homepage_oss_config() -> bool:
    return bool(config.OSS_ACCESS_KEY_ID and config.OSS_ACCESS_KEY_SECRET and config.OSS_ENDPOINT and _get_homepage_bucket())


def download_oss_object(object_key: str) -> Dict[str, Any]:
    """从 OSS 下载文件内容（前缀感知新旧 bucket）"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    bucket, host = _resolve_oss_target(safe_key)
    date_text = _build_oss_http_date()
    auth_header = _build_oss_auth_header('GET', safe_key, date_text, bucket)
    request_url = f"{host}/{safe_key}"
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
    """上传文件到主页专用 bucket（默认显式 ACL=public-read，签名包含 x-oss-object-acl）"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    bucket, host = _resolve_oss_target(safe_key)
    content_md5 = base64.b64encode(hashlib.md5(content).digest()).decode('utf-8')
    date_text = _build_oss_http_date()
    oss_headers: Dict[str, str] = {
        'x-oss-object-acl': (acl or 'public-read').strip(),
        'x-oss-cache-control': 'max-age=31536000, immutable',
    }
    auth_header = _build_oss_auth_header('PUT', safe_key, date_text, bucket, content_md5, content_type, oss_headers)
    request_url = f"{host}/{safe_key}"
    request_headers: Dict[str, str] = {
        'Date': date_text,
        'Authorization': auth_header,
        'Content-Type': content_type,
        'Content-MD5': content_md5,
        'Cache-Control': 'max-age=31536000, immutable',
    }
    request_headers.update(oss_headers)
    try:
        response = requests.put(request_url, data=content, headers=request_headers, timeout=30)
        if response.status_code not in (200, 204):
            return {'success': False, 'message': f'OSS 上传失败 status={response.status_code}'}
        return {'success': True, 'message': 'OSS 上传成功', 'data': {'object_key': safe_key}}
    except Exception as error:
        logger.exception('OSS 上传异常 | object_key=%s', safe_key)
        return {'success': False, 'message': f'OSS 上传异常: {error}'}


def _head_oss_object(object_key: str) -> Dict[str, Any]:
    """HEAD 校验 OSS 对象存在性并返回大小（前缀感知新旧 bucket）"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    bucket, host = _resolve_oss_target(safe_key)
    date_text = _build_oss_http_date()
    auth_header = _build_oss_auth_header('HEAD', safe_key, date_text, bucket)
    request_url = f"{host}/{safe_key}"
    try:
        response = requests.head(request_url, headers={'Date': date_text, 'Authorization': auth_header}, timeout=10)
        if response.status_code != 200:
            return {'success': False, 'message': f'OSS 对象不存在或不可达 status={response.status_code}'}
        return {'success': True, 'message': 'OK', 'data': {'size': int(response.headers.get('Content-Length', 0) or 0)}}
    except Exception as error:
        logger.exception('OSS HEAD 异常 | object_key=%s', safe_key)
        return {'success': False, 'message': f'OSS HEAD 异常: {error}'}


def _list_oss_objects(prefix: str, max_keys: int = 1000) -> Dict[str, Any]:
    """列举 OSS 对象（前缀感知新旧 bucket）"""
    safe_prefix = str(prefix or '').strip().lstrip('/')
    if not safe_prefix:
        return {'success': False, 'message': 'prefix 不能为空', 'data': {'object_key_list': []}}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置', 'data': {'object_key_list': []}}
    bucket, host = _resolve_oss_target(safe_prefix)
    safe_max_keys = max(1, min(int(max_keys or 1000), 1000))
    date_text = _build_oss_http_date()
    auth_header = _build_oss_auth_header('GET', '', date_text, bucket)
    try:
        response = requests.get(
            f"{host}/",
            params={'prefix': safe_prefix, 'max-keys': str(safe_max_keys)},
            headers={'Date': date_text, 'Authorization': auth_header},
            timeout=10,
        )
        if response.status_code != 200:
            logger.warning('OSS 列举文件失败 | prefix: %s | status_code: %s | body: %s', safe_prefix, response.status_code, (response.text or '')[:500])
            return {'success': False, 'message': 'OSS 列举文件失败', 'data': {'object_key_list': []}}
        import xml.etree.ElementTree as ET
        root = ET.fromstring(response.text or '')
        object_key_list = []
        for contents_node in root.findall('.//{*}Contents'):
            key_text = contents_node.findtext('{*}Key', default='')
            safe_key = str(key_text or '').strip().lstrip('/')
            if safe_key:
                object_key_list.append(safe_key)
        return {'success': True, 'message': 'OSS 列举文件成功', 'data': {'object_key_list': object_key_list}}
    except Exception:
        logger.exception('OSS 列举对象异常 | prefix: %s', safe_prefix)
        return {'success': False, 'message': 'OSS 列举文件异常', 'data': {'object_key_list': []}}


def _delete_oss_object(object_key: str) -> Dict[str, Any]:
    """删除 OSS 对象（前缀感知新旧 bucket）"""
    safe_key = str(object_key or '').strip().lstrip('/')
    if not safe_key:
        return {'success': False, 'message': 'object_key 不能为空'}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    bucket, host = _resolve_oss_target(safe_key)
    date_text = _build_oss_http_date()
    auth_header = _build_oss_auth_header('DELETE', safe_key, date_text, bucket)
    try:
        response = requests.delete(f"{host}/{safe_key}", headers={'Date': date_text, 'Authorization': auth_header}, timeout=10)
        if response.status_code not in {200, 204, 404}:
            return {'success': False, 'message': 'OSS 删除文件失败'}
        return {'success': True, 'message': 'OSS 删除成功'}
    except Exception:
        logger.exception('OSS 删除对象异常 | object_key: %s', safe_key)
        return {'success': False, 'message': 'OSS 删除文件异常'}


def _build_homepage_post_signature(object_key: str, expire_ts: int, max_file_size: int) -> Dict[str, Any]:
    """主页 ZIP 直传 POST policy 签名（锁定主页专用 bucket + 精确 key + 大小上限）"""
    expire_time = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(int(expire_ts)))
    policy_dict = {
        'expiration': expire_time,
        'conditions': [
            {'bucket': _get_homepage_bucket()},
            {'key': str(object_key or '').strip().lstrip('/')},
            {'success_action_status': '200'},
            ['content-length-range', 0, int(max_file_size)],
        ]
    }
    policy_text = json.dumps(policy_dict, separators=(',', ':'))
    policy_base64 = base64.b64encode(policy_text.encode('utf-8')).decode('utf-8')
    signature = base64.b64encode(hmac.new(config.OSS_ACCESS_KEY_SECRET.encode('utf-8'), policy_base64.encode('utf-8'), hashlib.sha1).digest()).decode('utf-8')
    return {
        'policy': policy_base64,
        'signature': signature,
        'OSSAccessKeyId': config.OSS_ACCESS_KEY_ID,
        'success_action_status': '200',
        'key': str(object_key or '').strip().lstrip('/'),
    }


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
# 配额（user_homepage_quota：空间数量）
# ============================================================

def get_or_init_homepage_quota(uid: str) -> Dict[str, Any]:
    """获取用户主页配额记录，不存在则初始化（space_total=3, space_used=0）"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {}
    find_result = db_operator.find_one('user_homepage_quota', {'uid': safe_uid})
    if find_result.get('success') and find_result.get('data'):
        return find_result['data']
    now_text = format_time_text()
    quota_doc = {
        'uid': safe_uid,
        'space_total': HOMEPAGE_DEFAULT_SPACE_QUOTA,
        'space_used': 0,
        'created_at': now_text,
        'updated_at': now_text,
    }
    db_operator.update_one('user_homepage_quota', {'uid': safe_uid}, quota_doc, upsert=True, use_set=True)
    return quota_doc


def increment_space_used(uid: str, increment: int) -> None:
    """空间配额加减（保证不为负）"""
    safe_uid = str(uid or '').strip()
    if not safe_uid or not increment:
        return
    quota = get_or_init_homepage_quota(safe_uid)
    current_used = int(quota.get('space_used', 0) or 0)
    if increment < 0 and current_used <= 0:
        return
    db_operator.update_one(
        'user_homepage_quota',
        {'uid': safe_uid},
        {'$inc': {'space_used': int(increment)}, '$set': {'updated_at': format_time_text()}},
        upsert=False,
        use_set=False,
    )


# ============================================================
# 解压校验 / 静态扫描 / 改写
# ============================================================

def _unpack_and_validate_zip(zip_content: bytes) -> Dict[str, Any]:
    """解压 ZIP 并校验：必须含 index.html（允许子目录，取深度最浅者）、无路径穿越、扩展名白名单、总大小不超限"""
    try:
        zip_file = zipfile.ZipFile(io.BytesIO(zip_content))
    except Exception as error:
        return {'success': False, 'message': f'ZIP 文件解析失败: {error}'}

    names = zip_file.namelist()
    file_list: List[Dict[str, Any]] = []
    total_size = 0
    index_candidates: List[Tuple[int, str]] = []
    allowed_extensions = {
        'html', 'htm', 'css', 'js', 'mjs', 'json', 'png', 'jpg', 'jpeg', 'gif',
        'svg', 'webp', 'ico', 'woff', 'woff2', 'ttf', 'eot', 'otf', 'mp4',
        'webm', 'mp3', 'wav', 'txt', 'map',
    }

    for name in names:
        if name.endswith('/'):
            continue
        normalized = name.replace('\\', '/')
        if '..' in normalized.split('/') or normalized.startswith('/'):
            return {'success': False, 'message': f'检测到非法路径: {name}'}
        ext = normalized.rsplit('.', 1)[-1].lower() if '.' in normalized else ''
        if ext not in allowed_extensions:
            return {'success': False, 'message': f'不允许的文件类型: {name}'}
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
    """剥离 JS/CSS 注释，避免注释里的 URL 被误判为违规"""
    if ext in ('js', 'mjs', 'css'):
        text = re.sub(r'/\*[\s\S]*?\*/', '', text)
        if ext != 'css':
            text = re.sub(r'//[^\n]*', '', text)
    return text


def _collect_external_link_domains(file_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """扫描所有外联 URL，归并 allowed（白名单内）/ unknown（未知外链）"""
    url_pattern = re.compile(r'https?://([a-zA-Z0-9\-_.]+)(?:[:/?#]|$)', re.IGNORECASE)
    allowed_domains = {d.lower() for d in (HOMEPAGE_ALLOWED_EXTERNAL_DOMAINS or [])}
    exempt_domains = {d.lower() for d in _HOMEPAGE_EXEMPT_DECLARATION_DOMAINS}
    allowed_collected: set = set()
    unknown_collected: set = set()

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
        for match in url_pattern.finditer(scan_content):
            domain = match.group(1).lower()
            if domain in exempt_domains:
                continue
            if domain in allowed_domains:
                allowed_collected.add(domain)
                continue
            unknown_collected.add(domain)

    return {
        'allowed_domains': sorted(allowed_collected),
        'unknown_domains': sorted(unknown_collected),
    }


def _static_scan_files(file_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """静态安全扫描（粗版）：危险模式命中 或 存在未知外链域名 即判定不通过"""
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

    link_scan = _collect_external_link_domains(file_list)

    violations = list(pattern_violations)
    unknown_domains = link_scan.get('unknown_domains') or []
    if unknown_domains:
        violations.append(f'发现 {len(unknown_domains)} 个未知外链域名: ' + ', '.join(unknown_domains[:10]))

    passed = len(pattern_violations) == 0 and len(unknown_domains) == 0
    return {
        'passed': passed,
        'violations': violations,
        'pattern_violations': pattern_violations,
        'external_links': link_scan,
    }


def _rewrite_entry_html_to_relative_base(content_bytes: bytes) -> bytes:
    """入口 HTML 相对化改写：删 <base> 标签 + 根绝对路径转相对路径 + 注入 no-referrer meta + ack 脚本"""
    if content_bytes is None:
        return content_bytes
    try:
        html = content_bytes.decode('utf-8')
    except (UnicodeDecodeError, AttributeError):
        try:
            html = content_bytes.decode('utf-8', errors='replace')
        except Exception:
            return content_bytes
    modified = False

    # 1) 删除 <base ...> 标签
    base_pattern = re.compile(r'<\s*base\b[^>]*?/?\s*>', re.IGNORECASE)
    html_new = base_pattern.sub('', html)
    if html_new != html:
        modified = True
        html = html_new

    # 2) href/src 等带引号的根绝对路径 "/xxx" 改相对 "xxx"
    def _sub_quoted(match: 're.Match[str]') -> str:
        nonlocal modified
        attr, space_before_eq, quote, value = match.group('attr'), match.group('sp'), match.group('quote'), match.group('value')
        if (value.startswith('//') or value.startswith('http://') or value.startswith('https://')
                or value.startswith('data:') or value.startswith('blob:') or value.startswith('mailto:')
                or value.startswith('#') or value.startswith('javascript:') or value.startswith('tel:')):
            return match.group(0)
        if not value.startswith('/'):
            return match.group(0)
        modified = True
        return f'{attr}{space_before_eq}={quote}{value[1:]}{quote}'

    quoted_attr_pattern = re.compile(
        r'(?P<attr>\b(?:href|src|srcset|poster|data))(?P<sp>\s*)=\s*'
        r'(?P<quote>["\'])(?P<value>[^"\']*)(?P=quote)',
        re.IGNORECASE,
    )
    html = quoted_attr_pattern.sub(_sub_quoted, html)

    # 3) 裸属性 src=/xxx（无引号，兼容）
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

    # 4) 注入 no-referrer meta（避免 OSS 防盗链 Referer 白名单导致子资源 403）
    meta_ref = '<meta name="referrer" content="no-referrer">'
    if 'name="referrer"' not in html and "name='referrer'" not in html:
        m = re.search(r'<\s*head\b[^>]*>', html, re.IGNORECASE)
        if m:
            html = html[:m.end()] + meta_ref + html[m.end():]
        else:
            idx = re.search(r'<\s*meta\b[^>]*>', html, re.IGNORECASE)
            if idx:
                html = html[:idx.start()] + meta_ref + html[idx.start():]
            else:
                html = meta_ref + html
    modified = True

    if not modified:
        return _inject_viewer_ack_script(content_bytes)
    try:
        return _inject_viewer_ack_script(html.encode('utf-8'))
    except Exception:
        return content_bytes


def _inject_viewer_ack_script(html_bytes: bytes) -> bytes:
    """注入 viewer-ack 脚本：响应 qingshi:ping / 主动上报 qingshi:ready，供沙箱判断非白屏"""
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
        m = re.search(r'<\s*head\b[^>]*>', html, re.IGNORECASE)
        if m:
            html = html[:m.end()] + meta_ref + html[m.end():]
        else:
            html = meta_ref + html

    script = '''\n<script>\n(function () {\n  'use strict';\n  function _qSend(typ) {\n    try {\n      if (window.parent && window.parent !== window) {\n        window.parent.postMessage({ type: typ }, '*');\n      }\n    } catch (e) { /* ignore */ }\n  }\n  window.addEventListener('message', function (ev) {\n    try {\n      var d = ev.data;\n      if (d && typeof d === 'object' && d.type === 'qingshi:ping') {\n        _qSend('qingshi:alive');\n      }\n    } catch (e) { /* ignore */ }\n  });\n  if (document.readyState === 'complete' || document.readyState === 'interactive') {\n    setTimeout(function () { _qSend('qingshi:ready'); }, 0);\n  } else {\n    document.addEventListener('DOMContentLoaded', function () { _qSend('qingshi:ready'); });\n  }\n  window.addEventListener('load', function () { _qSend('qingshi:ready'); });\n})();\n</script>\n'''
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


def _rewrite_asset_paths_in_js_css(content_bytes: bytes, file_ext: str) -> bytes:
    """把 JS/CSS 里的静态资源根绝对路径（/assets/ 等）改为相对路径，避免 OSS 子目录下 404"""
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
        for quote_char in ('"', "'", '`'):
            old = f'{quote_char}{prefix}'
            new = f'{quote_char}{prefix[1:]}'
            if old in text:
                text = text.replace(old, new)
                modified = True

        if file_ext == 'css':
            css_old = f'url({prefix}'
            css_new = f'url(../{prefix[1:]}'
            if css_old in text:
                text = text.replace(css_old, css_new)
                modified = True
            for q in ('"', "'"):
                css_old2 = f'url({q}{prefix}'
                css_new2 = f'url({q}../{prefix[1:]}'
                if css_old2 in text:
                    text = text.replace(css_old2, css_new2)
                    modified = True

    if not modified:
        return content_bytes
    try:
        return text.encode('utf-8')
    except Exception:
        return content_bytes


def repack_and_upload(homepage: Dict[str, Any], file_list: List[Dict[str, Any]],
                      entry_path: str = '', target_version: Optional[int] = None) -> Dict[str, Any]:
    """解压产物改写后逐文件上传到主页专用 bucket 的 {uid}/{homepage_id}/v{n}/（v1 也带后缀）"""
    safe_uid = str(homepage.get('uid', '') or '').strip()
    safe_homepage_id = str(homepage.get('homepage_id', '') or '').strip()
    safe_version = max(1, int(target_version or 1))
    base_prefix = f'{safe_uid}/{safe_homepage_id}/v{safe_version}'

    entry_object_key = ''
    uploaded_keys: List[str] = []
    total_repacked_bytes = 0
    safe_entry_path = str(entry_path or '').strip()

    for file_info in file_list:
        path = file_info['path']
        content = file_info['content']
        object_key = f'{base_prefix}/{path}'
        content_type = _guess_content_type(path)
        file_ext = extract_file_extension(path) or (path.rsplit('.', 1)[-1].lower() if '.' in path else '')

        is_entry = False
        if safe_entry_path and path == safe_entry_path:
            is_entry = True
        elif path in ('index.html', 'index.htm'):
            is_entry = True
        elif path.endswith('/index.html') or path.endswith('/index.htm'):
            # 兜底改写，避免最终未选作入口的 index.html 残留绝对路径
            is_entry = True

        if is_entry and isinstance(content, (bytes, bytearray)) and file_ext in ('html', 'htm'):
            content = _rewrite_entry_html_to_relative_base(bytes(content))

        if isinstance(content, (bytes, bytearray)) and file_ext in ('js', 'mjs', 'css'):
            content = _rewrite_asset_paths_in_js_css(bytes(content), file_ext)

        upload_result = upload_oss_object(object_key, content, content_type)
        if not upload_result.get('success'):
            for already_key in uploaded_keys:
                try:
                    _delete_oss_object(already_key)
                except Exception:
                    pass
            return {'success': False, 'message': f'上传文件失败: {path}'}
        uploaded_keys.append(object_key)
        if is_entry and not entry_object_key:
            entry_object_key = object_key
        total_repacked_bytes += len(content)

    # 兜底：未匹配到入口时找深度最浅的 .../index.html
    if not entry_object_key:
        best: Optional[Tuple[int, str]] = None
        for file_info in file_list:
            p = str(file_info.get('path', '') or '')
            if p.endswith('/index.html') or p.endswith('/index.htm') or p in ('index.html', 'index.htm'):
                depth = p.count('/')
                if best is None or depth < best[0]:
                    best = (depth, f'{base_prefix}/{p}')
        if best is not None:
            entry_object_key = best[1]

    return {
        'success': True,
        'message': '重打包上传成功',
        'data': {
            'entry_object_key': entry_object_key,
            'oss_prefix': f'{base_prefix}/',
            'file_count': len(file_list),
            'total_size': total_repacked_bytes,
            'upload_file_id': '',
        },
    }


# ============================================================
# 版本资源清理（线上版本切换 / 待发布版本拒绝 / 删除主页共用）
# ============================================================

def _cleanup_version_assets(uid: str, oss_prefix: str, entry_path: str = '', total_size: int = 0,
                            summary_upload_file_id: str = '', exclude_prefix: str = '') -> List[str]:
    """清理指定版本目录的 OSS 对象（前缀感知新旧 bucket）。

    旧数据（homepage_unpacked/ 前缀）额外清理汇总 upload_files 记录并退还字节配额；
    新数据（{uid}/{homepage_id}/v{n}/）不再登记 upload_files、不涉及字节配额。
    exclude_prefix：目录嵌套场景下需跳过的前缀（仅旧版数据 v1 根目录嵌套 v{n}/ 时使用）。
    """
    errors: List[str] = []
    safe_uid = str(uid or '').strip()
    safe_prefix = str(oss_prefix or '').strip()
    safe_exclude = str(exclude_prefix or '').strip()

    if safe_prefix:
        try:
            list_result = _list_oss_objects(safe_prefix, max_keys=1000)
            object_key_list = (list_result.get('data') or {}).get('object_key_list', []) if list_result.get('success') else []
            for object_key in object_key_list:
                if safe_exclude and str(object_key).startswith(safe_exclude):
                    continue
                try:
                    _delete_oss_object(object_key)
                except Exception:
                    pass
            if not list_result.get('success'):
                errors.append(f'版本目录列举失败: {list_result.get("message", "")}')
            logger.info('[HOMEPAGE] 版本目录清理完成 | uid=%s | prefix=%s | count=%s', safe_uid, safe_prefix, len(object_key_list))
        except Exception:
            logger.exception('[HOMEPAGE] 版本目录清理异常 | prefix=%s', safe_prefix)
            errors.append('版本目录清理异常')

    # 仅旧数据需要清理汇总 upload_files 记录并退还字节配额
    if not safe_prefix.startswith(_HOMEPAGE_LEGACY_PREFIX):
        return errors

    safe_summary_id = str(summary_upload_file_id or '').strip()
    if not safe_summary_id and safe_prefix and entry_path:
        try:
            summary_result = db_operator.find_one(
                'upload_files', {'object_key': f'{safe_prefix}{entry_path}', 'biz_type': 'homepage'})
            if summary_result.get('success') and summary_result.get('data'):
                safe_summary_id = str(summary_result['data'].get('upload_file_id', '') or '').strip()
        except Exception:
            logger.exception('[HOMEPAGE] 汇总记录查询异常 | prefix=%s', safe_prefix)

    if safe_summary_id:
        try:
            db_operator.delete_one('upload_files', {'upload_file_id': safe_summary_id})
            safe_size = max(0, int(total_size or 0))
            if safe_uid and safe_size > 0:
                db_operator.update_one(
                    'user_storage_quota',
                    {'uid': safe_uid},
                    {'$inc': {'used_bytes': -safe_size}},
                    upsert=False,
                    use_set=False,
                )
        except Exception:
            logger.exception('[HOMEPAGE] 汇总记录清理异常 | upload_file_id=%s', safe_summary_id)
            errors.append('汇总记录清理异常')

    return errors


def _cleanup_source_zip(task: Dict[str, Any], scene_name: str = '个人主页原始ZIP') -> None:
    """清理源 ZIP：旧链路任务（带 source_upload_file_id）走 upload_files 记录清理（旧 bucket + 退配额）；
    新链路任务直接按 source_object_key 删除（前缀感知新旧 bucket）。"""
    safe_task = task if isinstance(task, dict) else {}
    source_upload_file_id = str(safe_task.get('source_upload_file_id', '') or '').strip()
    if source_upload_file_id:
        try:
            source_file_result = db_operator.find_one('upload_files', {'upload_file_id': source_upload_file_id})
            if source_file_result.get('success') and source_file_result.get('data'):
                cleanup_upload_files_and_release_quota([source_file_result['data']], scene_name=scene_name)
        except Exception:
            logger.exception('[HOMEPAGE] 源 ZIP 旧链路清理异常 | upload_file_id=%s', source_upload_file_id)
        return
    source_object_key = str(safe_task.get('source_object_key', '') or '').strip()
    if source_object_key:
        try:
            _delete_oss_object(source_object_key)
        except Exception:
            logger.exception('[HOMEPAGE] 源 ZIP 删除异常 | object_key=%s', source_object_key)

def _send_homepage_message(message_doc: Dict[str, Any]) -> None:
    try:
        db_operator.insert_one('messages', message_doc)
    except Exception:
        logger.exception('主页系统消息发送失败 | biz_key=%s', message_doc.get('biz_key'))


# ============================================================
# worker 解压任务处理
# ============================================================

def _fail_unpack_task(task: Dict[str, Any], homepage: Dict[str, Any], reason: str) -> None:
    """任务失败处理：重试计数+1；超限则删任务。

    create 任务：主页置 failed + 发系统消息；
    republish 任务：线上版本保持 active 不变，仅清空待发布状态并记录 pending_reject_reason。
    """
    safe_task_id = str(task.get('task_id', '') or '').strip()
    safe_homepage_id = str(task.get('homepage_id', '') or '').strip()
    safe_uid = str(task.get('uid', '') or '').strip()
    task_type = str(task.get('task_type', '') or 'create').strip() or 'create'
    target_version = max(1, int(task.get('target_version', 1) or 1))
    retry_count = int(task.get('retry_count', 0) or 0) + 1
    now_text = format_time_text()
    if retry_count >= HOMEPAGE_UNPACK_TASK_MAX_RETRY:
        db_operator.delete_one('homepage_unpack_tasks', {'task_id': safe_task_id})
        if task_type == 'republish':
            # 清理可能残留的源 ZIP 与已上传产物（源 ZIP 清理由助手兼容新旧链路）
            _cleanup_source_zip(task, scene_name='个人主页重新发布原始ZIP')
            pending_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
            if pending_prefix:
                _cleanup_version_assets(
                    safe_uid, pending_prefix,
                    str(homepage.get('pending_entry_path', '') or '').strip(),
                    int(homepage.get('pending_total_size', 0) or 0),
                    str(homepage.get('pending_upload_file_id', '') or '').strip(),
                )
            db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
                'release_status': '',
                'pending_version': 0,
                'pending_source_upload_file_id': '',
                'pending_oss_prefix': '',
                'pending_entry_path': '',
                'pending_file_count': 0,
                'pending_total_size': 0,
                'pending_upload_file_id': '',
                'pending_submit_at': '',
                'pending_reject_reason': reason,
                'updated_at': now_text,
            }, upsert=False, use_set=True)
            logger.warning('[HOMEPAGE] 新版本解压任务超限失败，线上版本保持 | homepage_id=%s | version=%s | reason=%s',
                           safe_homepage_id, target_version, reason)
            _send_homepage_message(build_homepage_release_failed_message(safe_uid, safe_homepage_id, target_version, reason))
        else:
            db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
                'status': 'failed',
                'reject_reason': reason,
                'updated_at': now_text,
            }, upsert=False, use_set=True)
            logger.warning('[HOMEPAGE] 解压任务超限置失败 | homepage_id=%s | reason=%s', safe_homepage_id, reason)
            _send_homepage_message(build_homepage_audit_failed_message(safe_uid, safe_homepage_id, reason))
    else:
        db_operator.update_one('homepage_unpack_tasks', {'task_id': safe_task_id}, {
            'status': 'failed',
            'retry_count': retry_count,
            'error': reason,
            'updated_at': now_text,
        }, upsert=False, use_set=True)
        logger.warning('[HOMEPAGE] 解压任务失败待重试 | task_id=%s | retry_count=%s | reason=%s', safe_task_id, retry_count, reason)


def process_one_unpack_task(task: Dict[str, Any]) -> None:
    """处理单个解压任务：下载 ZIP → 解压校验 → 静态扫描 → 改写上传 → 清理源 ZIP → 进入人工审核。

    task_type=create 时主页 status 流转到 pending_review；
    task_type=republish 时主页 status 保持 active，仅推进 release_status 并在 pending_* 字段落地产物。
    """
    safe_task_id = str(task.get('task_id', '') or '').strip()
    safe_homepage_id = str(task.get('homepage_id', '') or '').strip()
    safe_uid = str(task.get('uid', '') or '').strip()
    task_type = str(task.get('task_type', '') or 'create').strip() or 'create'
    target_version = max(1, int(task.get('target_version', 1) or 1))
    is_republish = task_type == 'republish'
    now_text = format_time_text()

    homepage_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    homepage = homepage_result.get('data') if homepage_result.get('success') else {}
    if not homepage:
        logger.warning('[HOMEPAGE] 解压任务对应主页不存在，删除任务 | task_id=%s | homepage_id=%s', safe_task_id, safe_homepage_id)
        db_operator.delete_one('homepage_unpack_tasks', {'task_id': safe_task_id})
        return

    if is_republish:
        release_status = str(homepage.get('release_status', '') or '').strip()
        if release_status not in ('draft', 'unpacking'):
            logger.warning('[HOMEPAGE] 待发布状态已失效，放弃任务 | homepage_id=%s | release_status=%s',
                           safe_homepage_id, release_status)
            db_operator.delete_one('homepage_unpack_tasks', {'task_id': safe_task_id})
            _cleanup_source_zip(task, scene_name='个人主页重新发布原始ZIP')
            return
        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id},
                               {'release_status': 'unpacking', 'updated_at': now_text}, upsert=False, use_set=True)
    else:
        # 主页状态置 unpacking
        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id},
                               {'status': 'unpacking', 'updated_at': now_text}, upsert=False, use_set=True)

    # 1. 下载源 ZIP
    source_object_key = str(task.get('source_object_key', '') or '').strip()
    download_result = download_oss_object(source_object_key)
    if not download_result.get('success'):
        _fail_unpack_task(task, homepage, f'源 ZIP 下载失败: {download_result.get("message", "")}')
        return

    # 2. 解压校验
    unpack_result = _unpack_and_validate_zip(download_result['data']['content'])
    if not unpack_result.get('success'):
        _fail_unpack_task(task, homepage, f'解压校验失败: {unpack_result.get("message", "")}')
        return
    unpack_data = unpack_result['data']

    # 3. 静态安全扫描（粗版：危险模式或未知外链即失败）
    scan_result = _static_scan_files(unpack_data['file_list'])
    if not scan_result.get('passed'):
        reason = '静态安全扫描未通过: ' + '；'.join((scan_result.get('violations') or [])[:5])
        _fail_unpack_task(task, homepage, reason)
        return

    # 4. 改写 + 逐文件上传 OSS（create/republish 均写入 {uid}/{homepage_id}/v{n}/ 独立版本目录）
    repack_result = repack_and_upload(
        homepage, unpack_data['file_list'], unpack_data.get('entry_path', ''),
        target_version=target_version,
    )
    if not repack_result.get('success'):
        _fail_unpack_task(task, homepage, f'重打包上传失败: {repack_result.get("message", "")}')
        return
    repack_data = repack_result['data']

    # 5. 清理源 ZIP（助手兼容：旧链路走 upload_files 记录清理+退配额，新链路按键删除）
    _cleanup_source_zip(task, scene_name='个人主页重新发布原始ZIP' if is_republish else '个人主页原始ZIP')

    # 6. 写入解压产物信息与审核留痕
    done_text = format_time_text()
    if is_republish:
        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
            '$set': {
                'release_status': 'pending_review',
                'pending_version': target_version,
                'pending_entry_path': unpack_data.get('entry_path', ''),
                'pending_oss_prefix': repack_data.get('oss_prefix', ''),
                'pending_file_count': int(repack_data.get('file_count', 0) or 0),
                'pending_total_size': int(repack_data.get('total_size', 0) or 0),
                'pending_upload_file_id': repack_data.get('upload_file_id', ''),
                'pending_submit_at': done_text,
                'pending_reject_reason': '',
                'updated_at': done_text,
            },
            '$push': {
                'audit_logs': {
                    'action': 'resubmit',
                    'operator_uid': safe_uid,
                    'remark': f'新版本 v{target_version} 解压扫描完成，进入人工审核',
                    'created_at': done_text,
                    'version': target_version,
                }
            },
        }, upsert=False, use_set=False)
    else:
        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
            '$set': {
                'status': 'pending_review',
                'entry_path': unpack_data.get('entry_path', ''),
                'oss_prefix': repack_data.get('oss_prefix', ''),
                'file_count': int(repack_data.get('file_count', 0) or 0),
                'total_size': int(repack_data.get('total_size', 0) or 0),
                'updated_at': done_text,
            },
            '$push': {
                'audit_logs': {
                    'action': 'submit',
                    'operator_uid': safe_uid,
                    'remark': '解压扫描完成，进入人工审核',
                    'created_at': done_text,
                }
            },
        }, upsert=False, use_set=False)

    # 7. 删除任务记录
    db_operator.delete_one('homepage_unpack_tasks', {'task_id': safe_task_id})
    logger.info('[HOMEPAGE] 解压任务完成 | homepage_id=%s | task_type=%s | version=%s | file_count=%s | total_size=%s',
                safe_homepage_id, task_type, target_version, repack_data.get('file_count'), repack_data.get('total_size'))


def process_pending_unpack_tasks(max_count: int = 1) -> int:
    """拉取待执行解压任务并处理（供 worker.py 定时轮询调用），返回处理任务数"""
    find_result = db_operator.find_many(
        'homepage_unpack_tasks',
        query={'status': {'$in': ['pending', 'failed']}, 'retry_count': {'$lt': HOMEPAGE_UNPACK_TASK_MAX_RETRY}},
        sort=[('created_at', 1)],
        limit=max(1, int(max_count or 1)),
    )
    if not find_result.get('success'):
        return 0
    task_list = find_result.get('data') or []
    processed = 0
    for task in task_list:
        safe_task_id = str(task.get('task_id', '') or '').strip()
        if not safe_task_id:
            continue
        # CAS 抢占：仅当任务仍处于 pending/failed 时置 processing，避免并发重复执行
        claim_result = db_operator.update_one(
            'homepage_unpack_tasks',
            {'task_id': safe_task_id, 'status': {'$in': ['pending', 'failed']}},
            {'status': 'processing', 'updated_at': format_time_text()},
            upsert=False,
            use_set=True,
        )
        if int((claim_result.get('data') or {}).get('matched_count', 0) or 0) != 1:
            continue
        try:
            process_one_unpack_task(task)
            processed += 1
        except Exception as error:
            logger.exception('[HOMEPAGE] 解压任务未捕获异常 | task_id=%s | error=%s', safe_task_id, error)
            try:
                homepage_result = db_operator.find_one('homepages', {'homepage_id': str(task.get('homepage_id', '') or '').strip()})
                homepage = homepage_result.get('data') if homepage_result.get('success') else {}
                _fail_unpack_task(task, homepage, f'任务执行异常: {error}')
            except Exception:
                logger.exception('[HOMEPAGE] 解压任务失败标记异常 | task_id=%s', safe_task_id)
    return processed


# ============================================================
# 协议
# ============================================================

def get_agreement() -> Dict[str, Any]:
    content = read_agreement_text(HOMEPAGE_AGREEMENT_FILE)
    if not content:
        return {'success': False, 'message': '协议内容不存在'}
    return {
        'success': True,
        'message': '获取协议成功',
        'data': {
            'content': content,
            'version': HOMEPAGE_AGREEMENT_VERSION,
            'max_zip_size': HOMEPAGE_MAX_ZIP_SIZE,
            'max_unpacked_size': HOMEPAGE_MAX_UNPACKED_SIZE,
            'default_space_quota': HOMEPAGE_DEFAULT_SPACE_QUOTA,
        },
    }


# ============================================================
# 配额查询
# ============================================================

def get_quota(uid: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    quota = get_or_init_homepage_quota(safe_uid)
    return {
        'success': True,
        'message': '获取配额成功',
        'data': {
            'space_total': int(quota.get('space_total', HOMEPAGE_DEFAULT_SPACE_QUOTA) or HOMEPAGE_DEFAULT_SPACE_QUOTA),
            'space_used': int(quota.get('space_used', 0) or 0),
            'is_admin': safe_uid in (config.HOMEPAGE_ADMIN_UIDS or set()),
        },
    }


# ============================================================
# 主页 ZIP 专用上传凭证（不经配额预占/上传记录，校验身份后直接签发）
# ============================================================

HOMEPAGE_REPUBLISH_CLAIM_EXPIRE_SECONDS = 30 * 60  # 重新发布签名占位有效期（超时可被重新抢占）


def build_homepage_source_zip_key(uid: str, homepage_id: str, version: int) -> str:
    """源 ZIP 在主页专用 bucket 中的对象 key：{uid}/{homepage_id}/v{n}/source.zip"""
    return f'{str(uid or "").strip()}/{str(homepage_id or "").strip()}/v{max(1, int(version or 1))}/source.zip'


def get_zip_upload_signature(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """主页 ZIP 专用上传凭证：仅校验 token 身份与操作权限，直接签发主页专用 bucket POST 凭证。

    mode=create：服务端预生成 homepage_id（不落库），目录版本固定 v1；
    mode=republish：校验创建者+已发布，CAS 占位 release_status='draft'（30 分钟过期可抢占），版本为 version+1。
    """
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    if not _validate_homepage_oss_config():
        return {'success': False, 'message': 'OSS 环境变量未配置'}
    mode = str(request_data.get('mode', '') or '').strip().lower()
    if mode not in ('create', 'republish'):
        return {'success': False, 'message': 'mode 仅支持 create 或 republish'}
    file_name = str(request_data.get('file_name', '') or '').strip()
    file_ext = extract_file_extension(file_name)
    if file_ext != 'zip':
        return {'success': False, 'message': '仅支持 ZIP 格式'}
    try:
        file_size = int(request_data.get('file_size', 0) or 0)
    except (TypeError, ValueError):
        file_size = 0
    if file_size <= 0:
        return {'success': False, 'message': '文件大小必须大于 0'}
    if file_size > HOMEPAGE_MAX_ZIP_SIZE:
        return {'success': False, 'message': f'ZIP 包大小超过 {HOMEPAGE_MAX_ZIP_SIZE // 1024 // 1024}M 限制'}

    now_text = format_time_text()
    if mode == 'create':
        safe_of_uid = str(request_data.get('of_uid', '') or '').strip() or safe_uid
        if safe_of_uid != safe_uid and not can_manage_target_user(safe_uid, safe_of_uid):
            return {'success': False, 'message': '无权为该用户创建主页'}
        safe_homepage_id = generate_homepage_id()
        target_version = 1
    else:
        safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
        if not safe_homepage_id:
            return {'success': False, 'message': '缺少 homepage_id'}
        find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
        if not find_result.get('success') or not find_result.get('data'):
            return {'success': False, 'message': '主页不存在'}
        homepage = find_result['data']
        if str(homepage.get('uid', '') or '').strip() != safe_uid:
            return {'success': False, 'message': '仅创建者可以重新发布'}
        if str(homepage.get('status', '') or '').strip() != 'active':
            return {'success': False, 'message': '仅已发布的主页可以重新发布'}
        current_version = max(1, int(homepage.get('version', 1) or 1))
        target_version = current_version + 1
        # CAS 占位：仅当无在途新版本，或上一次 draft 占位已过期时才允许抢占
        expired_before_text = format_time_text(now_ts() - HOMEPAGE_REPUBLISH_CLAIM_EXPIRE_SECONDS)
        claim_result = db_operator.update_one(
            'homepages',
            {
                'homepage_id': safe_homepage_id,
                '$or': [
                    {'release_status': {'$in': ['', None]}},
                    {'release_status': 'draft', 'pending_submit_at': {'$lt': expired_before_text}},
                ],
            },
            {
                '$set': {
                    'release_status': 'draft',
                    'pending_version': target_version,
                    'pending_source_upload_file_id': '',
                    'pending_oss_prefix': '',
                    'pending_entry_path': '',
                    'pending_file_count': 0,
                    'pending_total_size': 0,
                    'pending_upload_file_id': '',
                    'pending_submit_at': now_text,
                    'pending_reject_reason': '',
                    'updated_at': now_text,
                },
            },
            upsert=False,
            use_set=False,
        )
        matched_count = int((claim_result.get('data') or {}).get('matched_count', 0) or 0)
        if not claim_result.get('success') or matched_count != 1:
            return {'success': False, 'message': '已有新版本在处理或审核中，请等待处理完成'}

    object_key = build_homepage_source_zip_key(safe_uid, safe_homepage_id, target_version)
    expire_ts = now_ts() + int(config.OSS_UPLOAD_EXPIRE_SECONDS or 300)
    form_data = _build_homepage_post_signature(object_key, expire_ts, HOMEPAGE_MAX_ZIP_SIZE)
    _, host = _resolve_oss_target(object_key)
    logger.info('[HOMEPAGE] 签发 ZIP 上传凭证 | uid=%s | mode=%s | homepage_id=%s | version=%s',
                safe_uid, mode, safe_homepage_id, target_version)
    return {
        'success': True,
        'message': '获取上传凭证成功',
        'data': {
            'provider': 'oss',
            'homepage_id': safe_homepage_id,
            'version': target_version,
            'bucket': _get_homepage_bucket(),
            'host': host,
            'expire_at': expire_ts,
            'object_key': object_key,
            'form_data': form_data,
        },
    }


# ============================================================
# 提交审核（建主页 + 建解压任务 + 占用配额）
# ============================================================

def submit_audit(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """提交审核：HEAD 校验专用 bucket 中的源 ZIP → 建主页(draft) + 建解压任务(pending) + 空间配额+1"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_of_uid = str(request_data.get('of_uid', '') or '').strip() or safe_uid
    safe_title = str(request_data.get('title', '') or '').strip()
    safe_description = str(request_data.get('description', '') or '').strip()
    safe_bind_share_id = str(request_data.get('bind_share_id', '') or '').strip()

    if not safe_homepage_id:
        return {'success': False, 'message': '缺少 homepage_id，请先获取上传凭证'}
    if not safe_title:
        return {'success': False, 'message': '标题不能为空'}
    if len(safe_title) > 50:
        return {'success': False, 'message': '标题不能超过50个字'}
    if len(safe_description) > 200:
        return {'success': False, 'message': '描述不能超过200个字'}

    # homepage_id 唯一性校验（凭证签发时预生成，落库前需确认未被占用）
    exist_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if exist_result.get('success') and exist_result.get('data'):
        return {'success': False, 'message': '主页标识已被占用，请重新获取上传凭证'}

    # HEAD 校验源 ZIP 已上传到专用 bucket 且大小合法
    source_object_key = build_homepage_source_zip_key(safe_uid, safe_homepage_id, 1)
    head_result = _head_oss_object(source_object_key)
    if not head_result.get('success'):
        return {'success': False, 'message': 'ZIP 尚未上传成功，请重新上传'}
    source_size = int((head_result.get('data') or {}).get('size', 0) or 0)
    if source_size <= 0:
        return {'success': False, 'message': 'ZIP 文件内容为空'}
    if source_size > HOMEPAGE_MAX_ZIP_SIZE:
        return {'success': False, 'message': f'ZIP 包大小超过 {HOMEPAGE_MAX_ZIP_SIZE // 1024 // 1024}M 限制'}

    # 归属校验：本人 或 对归属用户有管理权限（允许代管虚拟用户）
    if safe_of_uid != safe_uid and not can_manage_target_user(safe_uid, safe_of_uid):
        return {'success': False, 'message': '无权为该用户创建主页'}

    # 绑定的生涯分享校验：必须存在且属于该归属用户
    if safe_bind_share_id:
        share_result = db_operator.find_one('share_career', {'share_id': safe_bind_share_id})
        share_doc = share_result.get('data') if share_result.get('success') else None
        if not share_doc:
            return {'success': False, 'message': '绑定的生涯分享不存在'}
        if str(share_doc.get('uid', '') or '').strip() != safe_of_uid:
            return {'success': False, 'message': '绑定的生涯分享不属于该归属用户'}

    # 空间配额校验
    quota = get_or_init_homepage_quota(safe_uid)
    space_total = int(quota.get('space_total', HOMEPAGE_DEFAULT_SPACE_QUOTA) or HOMEPAGE_DEFAULT_SPACE_QUOTA)
    space_used = int(quota.get('space_used', 0) or 0)
    if space_used >= space_total:
        return {'success': False, 'message': f'空间配额已用完（{space_used}/{space_total}），请删除闲置主页后再上传'}

    now_text = format_time_text()
    homepage_doc = {
        'homepage_id': safe_homepage_id,
        'uid': safe_uid,
        'of_uid': safe_of_uid,
        'title': safe_title,
        'description': safe_description,
        'status': 'draft',
        'version': 1,
        'release_status': '',
        'pending_version': 0,
        'reject_reason': '',
        'source_upload_file_id': '',
        'entry_path': '',
        'oss_prefix': '',
        'file_count': 0,
        'total_size': 0,
        'cover_url': '',
        'bind_share_id': safe_bind_share_id,
        'view_count': 0,
        'last_view_at': '',
        'report': [],
        'audit_logs': [{
            'action': 'submit',
            'operator_uid': safe_uid,
            'remark': '提交审核',
            'created_at': now_text,
        }],
        'published_at': '',
        'reviewed_at': '',
        'reviewer_uid': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_homepage_result = db_operator.insert_one('homepages', homepage_doc)
    if not insert_homepage_result.get('success'):
        return {'success': False, 'message': '创建主页失败'}

    task_doc = {
        'task_id': generate_homepage_unpack_task_id(),
        'homepage_id': safe_homepage_id,
        'uid': safe_uid,
        'source_upload_file_id': '',
        'source_object_key': source_object_key,
        'status': 'pending',
        'task_type': 'create',
        'target_version': 1,
        'retry_count': 0,
        'error': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_task_result = db_operator.insert_one('homepage_unpack_tasks', task_doc)
    if not insert_task_result.get('success'):
        db_operator.delete_one('homepages', {'homepage_id': safe_homepage_id})
        return {'success': False, 'message': '创建解压任务失败'}

    increment_space_used(safe_uid, increment=1)
    logger.info('[HOMEPAGE] 提交审核成功 | uid=%s | homepage_id=%s | of_uid=%s', safe_uid, safe_homepage_id, safe_of_uid)
    return {'success': True, 'message': '提交成功，正在解压处理', 'data': {'homepage_id': safe_homepage_id, 'status': 'draft'}}


# ============================================================
# 重新发布（线上/待审双版本）
# ============================================================

def resubmit_audit(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """重新发布：为已发布主页提交新版本 ZIP，旧版本保持线上可用，新版本走独立目录解压+审核。"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '缺少 homepage_id'}

    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '') or '').strip() != safe_uid:
        return {'success': False, 'message': '仅创建者可以重新发布'}
    if str(homepage.get('status', '') or '').strip() != 'active':
        return {'success': False, 'message': '仅已发布的主页可以重新发布'}

    # 签名接口已完成 CAS 占位，此处要求占位状态与版本一致
    current_version = max(1, int(homepage.get('version', 1) or 1))
    target_version = current_version + 1
    release_status = str(homepage.get('release_status', '') or '').strip()
    pending_version = int(homepage.get('pending_version', 0) or 0)
    if release_status != 'draft' or pending_version != target_version:
        return {'success': False, 'message': '请先获取新版本上传凭证'}

    # HEAD 校验新版本源 ZIP 已上传到专用 bucket 且大小合法
    source_object_key = build_homepage_source_zip_key(safe_uid, safe_homepage_id, target_version)
    head_result = _head_oss_object(source_object_key)
    if not head_result.get('success'):
        return {'success': False, 'message': 'ZIP 尚未上传成功，请重新上传'}
    source_size = int((head_result.get('data') or {}).get('size', 0) or 0)
    if source_size <= 0:
        return {'success': False, 'message': 'ZIP 文件内容为空'}
    if source_size > HOMEPAGE_MAX_ZIP_SIZE:
        return {'success': False, 'message': f'ZIP 包大小超过 {HOMEPAGE_MAX_ZIP_SIZE // 1024 // 1024}M 限制'}

    now_text = format_time_text()
    task_doc = {
        'task_id': generate_homepage_unpack_task_id(),
        'homepage_id': safe_homepage_id,
        'uid': safe_uid,
        'source_upload_file_id': '',
        'source_object_key': source_object_key,
        'status': 'pending',
        'task_type': 'republish',
        'target_version': target_version,
        'retry_count': 0,
        'error': '',
        'created_at': now_text,
        'updated_at': now_text,
    }
    insert_task_result = db_operator.insert_one('homepage_unpack_tasks', task_doc)
    if not insert_task_result.get('success'):
        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
            'release_status': '',
            'pending_version': 0,
            'pending_source_upload_file_id': '',
            'pending_submit_at': '',
            'updated_at': now_text,
        }, upsert=False, use_set=True)
        return {'success': False, 'message': '创建解压任务失败'}

    db_operator.update_one(
        'homepages',
        {'homepage_id': safe_homepage_id},
        {
            '$set': {'pending_submit_at': now_text, 'updated_at': now_text},
            '$push': {
                'audit_logs': {
                    'action': 'resubmit',
                    'operator_uid': safe_uid,
                    'remark': f'提交新版本 v{target_version}，等待解压与审核',
                    'created_at': now_text,
                    'version': target_version,
                }
            },
        },
        upsert=False,
        use_set=False,
    )

    logger.info('[HOMEPAGE] 重新发布提交成功 | uid=%s | homepage_id=%s | version=%s', safe_uid, safe_homepage_id, target_version)
    return {
        'success': True,
        'message': '提交成功，新版本正在解压处理，线上版本继续可用',
        'data': {'homepage_id': safe_homepage_id, 'pending_version': target_version, 'release_status': 'draft'},
    }


# ============================================================
# 列表 / 详情 / 修改 / 绑定分享 / 二维码 / 删除
# ============================================================

def _build_homepage_summary(homepage: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'homepage_id': str(homepage.get('homepage_id', '') or '').strip(),
        'of_uid': str(homepage.get('of_uid', '') or '').strip(),
        'title': str(homepage.get('title', '') or '').strip(),
        'description': str(homepage.get('description', '') or '').strip(),
        'status': str(homepage.get('status', '') or '').strip(),
        'reject_reason': str(homepage.get('reject_reason', '') or '').strip(),
        'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
        'cover_url': str(homepage.get('cover_url', '') or '').strip(),
        'view_count': int(homepage.get('view_count', 0) or 0),
        'file_count': int(homepage.get('file_count', 0) or 0),
        'total_size': int(homepage.get('total_size', 0) or 0),
        'published_at': str(homepage.get('published_at', '') or '').strip(),
        'created_at': str(homepage.get('created_at', '') or '').strip(),
        'version': max(1, int(homepage.get('version', 1) or 1)),
        'release_status': str(homepage.get('release_status', '') or '').strip(),
        'pending_version': int(homepage.get('pending_version', 0) or 0),
        'pending_submit_at': str(homepage.get('pending_submit_at', '') or '').strip(),
        'pending_reject_reason': str(homepage.get('pending_reject_reason', '') or '').strip(),
        'pending_file_count': int(homepage.get('pending_file_count', 0) or 0),
        'pending_total_size': int(homepage.get('pending_total_size', 0) or 0),
    }


def get_my_list(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    query: Dict[str, Any] = {'uid': safe_uid}
    safe_of_uid = str(request_data.get('of_uid', '') or '').strip()
    if safe_of_uid:
        query['of_uid'] = safe_of_uid
    safe_status = str(request_data.get('status', '') or '').strip()
    if safe_status:
        query['status'] = safe_status
    safe_page = max(1, int(request_data.get('page', 1) or 1))
    safe_page_size = max(1, min(int(request_data.get('page_size', 20) or 20), 100))
    find_result = db_operator.find_many(
        'homepages', query=query,
        sort=[('created_at', -1)],
        skip=(safe_page - 1) * safe_page_size,
        limit=safe_page_size,
    )
    if not find_result.get('success'):
        return {'success': False, 'message': '查询失败'}
    homepage_list = []
    for item in (find_result.get('data') or []):
        if not isinstance(item, dict) or not str(item.get('status', '') or '').strip():
            continue
        homepage_list.append(_build_homepage_summary(item))
    return {
        'success': True,
        'message': '获取列表成功',
        'data': {'homepage_list': homepage_list, 'page': safe_page, 'page_size': safe_page_size},
    }


def get_career_homepage_list(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """生涯页「访问主页」入口：列出指定用户的已发布主页。"""
    safe_uid = str(uid or '').strip()
    if not safe_uid:
        return {'success': False, 'message': '缺少用户标识'}
    safe_target_uid = str(request_data.get('target_uid', '') or '').strip()
    if not safe_target_uid:
        return {'success': False, 'message': '缺少目标用户标识'}
    can_manage = safe_target_uid == safe_uid or can_manage_target_user(safe_uid, safe_target_uid)
    find_result = db_operator.find_many(
        'homepages',
        query={'of_uid': safe_target_uid, 'status': 'active'},
        sort=[('published_at', -1)],
        limit=50,
    )
    if not find_result.get('success'):
        return {'success': False, 'message': '查询失败'}
    homepage_list = [
        _build_homepage_summary(item)
        for item in (find_result.get('data') or [])
        if isinstance(item, dict)
    ]
    return {
        'success': True,
        'message': '获取主页列表成功',
        'data': {
            'homepage_list': homepage_list,
            'can_manage': can_manage,
            'target_uid': safe_target_uid,
        },
    }


def get_detail(uid: str, homepage_id: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    # 上传者本人 或 对归属用户有管理权限 或 管理员 可查看
    is_admin = safe_uid in (config.HOMEPAGE_ADMIN_UIDS or set())
    if str(homepage.get('uid', '') or '').strip() != safe_uid and not is_admin:
        safe_of_uid = str(homepage.get('of_uid', '') or '').strip()
        if not can_manage_target_user(safe_uid, safe_of_uid):
            return {'success': False, 'message': '无权查看'}
    oss_prefix = str(homepage.get('oss_prefix', '') or '').strip()
    entry_path = str(homepage.get('entry_path', '') or '').strip()
    entry_object_key = f'{oss_prefix}{entry_path}' if oss_prefix and entry_path else ''
    return {
        'success': True,
        'message': '获取详情成功',
        'data': {
            'homepage_id': str(homepage.get('homepage_id', '') or '').strip(),
            'uid': str(homepage.get('uid', '') or '').strip(),
            'of_uid': str(homepage.get('of_uid', '') or '').strip(),
            'title': str(homepage.get('title', '') or '').strip(),
            'description': str(homepage.get('description', '') or '').strip(),
            'status': str(homepage.get('status', '') or '').strip(),
            'reject_reason': str(homepage.get('reject_reason', '') or '').strip(),
            'source_upload_file_id': str(homepage.get('source_upload_file_id', '') or '').strip(),
            'entry_path': entry_path,
            'oss_prefix': oss_prefix,
            'entry_url': build_homepage_public_url(entry_object_key) if entry_object_key else '',
            'file_count': int(homepage.get('file_count', 0) or 0),
            'total_size': int(homepage.get('total_size', 0) or 0),
            'version': max(1, int(homepage.get('version', 1) or 1)),
            'release_status': str(homepage.get('release_status', '') or '').strip(),
            'pending_version': int(homepage.get('pending_version', 0) or 0),
            'pending_upload_file_id': str(homepage.get('pending_upload_file_id', '') or '').strip(),
            'pending_entry_path': str(homepage.get('pending_entry_path', '') or '').strip(),
            'pending_oss_prefix': str(homepage.get('pending_oss_prefix', '') or '').strip(),
            'pending_file_count': int(homepage.get('pending_file_count', 0) or 0),
            'pending_total_size': int(homepage.get('pending_total_size', 0) or 0),
            'pending_submit_at': str(homepage.get('pending_submit_at', '') or '').strip(),
            'pending_reject_reason': str(homepage.get('pending_reject_reason', '') or '').strip(),
            'cover_url': str(homepage.get('cover_url', '') or '').strip(),
            'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
            'view_count': int(homepage.get('view_count', 0) or 0),
            'last_view_at': str(homepage.get('last_view_at', '') or '').strip(),
            'report': homepage.get('report') or [],
            'audit_logs': homepage.get('audit_logs') or [],
            'published_at': str(homepage.get('published_at', '') or '').strip(),
            'reviewed_at': str(homepage.get('reviewed_at', '') or '').strip(),
            'reviewer_uid': str(homepage.get('reviewer_uid', '') or '').strip(),
            'created_at': str(homepage.get('created_at', '') or '').strip(),
            'updated_at': str(homepage.get('updated_at', '') or '').strip(),
        },
    }


def update_info(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '') or '').strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}

    safe_title = str(request_data.get('title', '') or '').strip()
    safe_description = str(request_data.get('description', '') or '').strip()
    if not safe_title:
        return {'success': False, 'message': '标题不能为空'}
    if len(safe_title) > 50:
        return {'success': False, 'message': '标题不能超过50个字'}
    if len(safe_description) > 200:
        return {'success': False, 'message': '描述不能超过200个字'}

    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        'title': safe_title,
        'description': safe_description,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    logger.info('[HOMEPAGE] 修改主页信息 | homepage_id=%s | uid=%s | title_len=%s', safe_homepage_id, safe_uid, len(safe_title or ''))
    return {'success': True, 'message': '修改成功', 'data': {'homepage_id': safe_homepage_id, 'title': safe_title, 'description': safe_description}}


def bind_share(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_share_id = str(request_data.get('share_id', '') or '').strip()
    if not safe_uid or not safe_homepage_id or not safe_share_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '') or '').strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}
    # 校验分享页归属：share_career 中 uid 须为当前用户或其管理的用户，target_uid 需与主页归属一致
    share_result = db_operator.find_one('share_career', {'share_id': safe_share_id})
    if not share_result.get('success') or not share_result.get('data'):
        return {'success': False, 'message': '分享页不存在'}
    share_document = share_result['data']
    share_owner_uid = str(share_document.get('uid', '') or '').strip()
    share_target_uid = str(share_document.get('target_uid', '') or share_owner_uid).strip()
    homepage_of_uid = str(homepage.get('of_uid', '') or '').strip()
    if share_owner_uid != safe_uid and share_target_uid != homepage_of_uid:
        if not can_manage_target_user(safe_uid, share_owner_uid):
            return {'success': False, 'message': '无权绑定该分享页'}
    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        'bind_share_id': safe_share_id,
        'updated_at': format_time_text(),
    }, upsert=False, use_set=True)
    logger.info('[HOMEPAGE] 绑定分享页 | homepage_id=%s | share_id=%s', safe_homepage_id, safe_share_id)
    return {'success': True, 'message': '绑定分享页成功', 'data': {'bind_share_id': safe_share_id}}


def get_share_qrcode(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """生成主页分享小程序码（scene=h+homepage_id，总长≤32）"""
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '') or '').strip() != safe_uid:
        return {'success': False, 'message': '无权操作'}
    if str(homepage.get('status', '') or '').strip() != 'active':
        return {'success': False, 'message': '主页未发布，暂不能分享'}
    scene = f'h={safe_homepage_id}'[:32]
    client_platform = str(request_data.get('client_platform', '') or '').strip() or 'wechat'
    from shared.wechat_openapi import generate_platform_qrcode
    qrcode_result = generate_platform_qrcode(
        client_platform=client_platform,
        scene=scene,
        page='pages/discover/mySpace/webview',
        width=430,
        is_hyaline=True,
        check_path=False,
    )
    if not qrcode_result.get('success'):
        return {'success': False, 'message': str(qrcode_result.get('message', '') or '小程序码生成失败')}
    return {
        'success': True,
        'message': '小程序码生成成功',
        'data': {
            'homepage_id': safe_homepage_id,
            'scene': scene,
            'qr_code_base64': str((qrcode_result.get('data') or {}).get('qr_code_base64', '') or ''),
            'h5_qrcode_base64': str((qrcode_result.get('data') or {}).get('h5_qrcode_base64', '') or ''),
            'h5_share_url': str((qrcode_result.get('data') or {}).get('h5_share_url', '') or ''),
        },
    }


def delete_homepage(uid: str, homepage_id: str) -> Dict[str, Any]:
    safe_uid = str(uid or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_uid or not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('uid', '') or '').strip() != safe_uid:
        return {'success': False, 'message': '无权删除'}

    errors: List[str] = []
    oss_prefix = str(homepage.get('oss_prefix', '') or '').strip()
    entry_path = str(homepage.get('entry_path', '') or '').strip()
    total_size = int(homepage.get('total_size', 0) or 0)
    summary_upload_file_id = ''

    # 1. 清理线上版本解压产物 + 汇总记录（退回字节配额）
    if oss_prefix:
        errors.extend(_cleanup_version_assets(
            uid=safe_uid,
            oss_prefix=oss_prefix,
            entry_path=entry_path,
            total_size=total_size,
            summary_upload_file_id=summary_upload_file_id,
        ))

    # 2. 清理待审版本解压产物 + 汇总记录（退回字节配额）
    pending_oss_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
    pending_entry_path = str(homepage.get('pending_entry_path', '') or '').strip()
    pending_total_size = int(homepage.get('pending_total_size', 0) or 0)
    pending_upload_file_id = str(homepage.get('pending_upload_file_id', '') or '').strip()
    if pending_oss_prefix:
        errors.extend(_cleanup_version_assets(
            uid=safe_uid,
            oss_prefix=pending_oss_prefix,
            entry_path=pending_entry_path,
            total_size=pending_total_size,
            summary_upload_file_id=pending_upload_file_id,
        ))

    # 3. 新链路独立 bucket 整目录清理（{uid}/{homepage_id}/ 下所有版本的源 ZIP 与解压产物）
    try:
        whole_prefix = f'{safe_uid}/{safe_homepage_id}/'
        list_result = _list_oss_objects(whole_prefix)
        if list_result.get('success'):
            for object_key in list_result.get('data') or []:
                delete_result = _delete_oss_object(object_key)
                if not delete_result.get('success'):
                    errors.append(f'主页目录文件删除失败: {object_key}')
        else:
            errors.append(f'主页目录列举失败: {list_result.get("message", "")}')
    except Exception:
        logger.exception('[HOMEPAGE] 主页目录清理异常 | homepage_id=%s', safe_homepage_id)
        errors.append('主页目录清理异常')

    # 4. 源 ZIP 若仍存在（旧链路：解压失败 / 待审新版本），走标准清理流程退回配额
    source_upload_file_id_list = [
        str(homepage.get('source_upload_file_id', '') or '').strip(),
        str(homepage.get('pending_source_upload_file_id', '') or '').strip(),
    ]
    for source_upload_file_id in [item for item in source_upload_file_id_list if item]:
        try:
            source_file_result = db_operator.find_one('upload_files', {'upload_file_id': source_upload_file_id})
            if source_file_result.get('success') and source_file_result.get('data'):
                cleanup_result = cleanup_upload_files_and_release_quota([source_file_result['data']], scene_name='个人主页原始ZIP')
                if not cleanup_result.get('success'):
                    errors.append(f'源ZIP清理失败: {cleanup_result.get("message", "")}')
        except Exception:
            logger.exception('[HOMEPAGE] 源ZIP清理异常 | homepage_id=%s', safe_homepage_id)
            errors.append('源ZIP清理异常')

    # 5. 清理关联解压任务
    try:
        db_operator.delete_many('homepage_unpack_tasks', {'homepage_id': safe_homepage_id})
    except Exception:
        logger.exception('[HOMEPAGE] 解压任务清理异常 | homepage_id=%s', safe_homepage_id)

    # 6. 退回空间配额
    try:
        increment_space_used(safe_uid, increment=-1)
    except Exception:
        logger.exception('[HOMEPAGE] 空间配额退回异常 | uid=%s | homepage_id=%s', safe_uid, safe_homepage_id)
        errors.append('空间配额退回异常')

    # 7. 硬删除主页文档
    delete_result = db_operator.delete_one('homepages', {'homepage_id': safe_homepage_id})
    if not delete_result.get('success'):
        errors.append('主页文档删除失败')

    if errors:
        logger.warning('[HOMEPAGE] 删除完成但有部分错误 | homepage_id=%s | errors=%s', safe_homepage_id, errors)
        return {'success': True, 'message': '删除完成（部分资源清理可能失败）', 'data': {'warnings': errors}}
    logger.info('[HOMEPAGE] 删除主页成功 | homepage_id=%s | uid=%s', safe_homepage_id, safe_uid)
    return {'success': True, 'message': '删除成功'}


# ============================================================
# 公开访问（无鉴权，沙箱渲染层调用）
# ============================================================

def _build_homepage_preview_token(homepage_id: str, operator_uid: str, preview_scope: str = 'live') -> str:
    """生成管理员预览令牌（无状态 JWT，避免为预览单独建表）

    preview_scope：live=预览当前线上版本，pending=预览待审核的新版本
    """
    payload = {
        'purpose': 'homepage_preview',
        'homepage_id': str(homepage_id or '').strip(),
        'operator_uid': str(operator_uid or '').strip(),
        'preview_scope': 'pending' if str(preview_scope or '').strip() == 'pending' else 'live',
        'exp': int(time.time()) + HOMEPAGE_PREVIEW_TOKEN_EXPIRE_SECONDS,
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=ALGORITHM)


def _get_homepage_preview_scope(homepage_id: str, preview_token: str) -> str:
    """校验预览令牌并返回 preview_scope（无效时返回空字符串）"""
    safe_token = str(preview_token or '').strip()
    if not safe_token:
        return ''
    try:
        payload = jwt.decode(safe_token, JWT_SECRET_KEY, algorithms=[ALGORITHM])
    except Exception:
        return ''
    if str(payload.get('purpose', '') or '').strip() != 'homepage_preview':
        return ''
    if str(payload.get('homepage_id', '') or '').strip() != str(homepage_id or '').strip():
        return ''
    return 'pending' if str(payload.get('preview_scope', '') or '').strip() == 'pending' else 'live'


def get_published(homepage_id: str, preview_token: str = '') -> Dict[str, Any]:
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '缺少主页标识'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    safe_status = str(homepage.get('status', '') or '').strip()
    safe_release_status = str(homepage.get('release_status', '') or '').strip()
    preview_scope = _get_homepage_preview_scope(safe_homepage_id, preview_token)

    # 是否渲染待审版本：线上主页 + 待审状态 + pending 预览令牌
    use_pending = (
        safe_status == 'active'
        and safe_release_status == 'pending_review'
        and preview_scope == 'pending'
    )
    is_preview = bool(preview_scope)
    if not use_pending and safe_status != 'active':
        # 未发布主页仅允许持有管理员预览令牌的请求查看
        if not preview_scope:
            return {'success': False, 'message': '主页未发布'}

    # 访问统计（容错；预览不计数）
    if not is_preview:
        try:
            db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
                '$inc': {'view_count': 1},
                '$set': {'last_view_at': format_time_text()},
            }, upsert=False, use_set=False)
        except Exception:
            pass

    of_uid = str(homepage.get('of_uid', '') or '').strip()
    owner_info = get_userinfo_by_uid(of_uid) or {}
    if use_pending:
        oss_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
        entry_path = str(homepage.get('pending_entry_path', '') or '').strip()
        render_version = int(homepage.get('pending_version', 0) or 0)
    else:
        oss_prefix = str(homepage.get('oss_prefix', '') or '').strip()
        entry_path = str(homepage.get('entry_path', '') or '').strip()
        render_version = max(1, int(homepage.get('version', 1) or 1))
    entry_object_key = f'{oss_prefix}{entry_path}' if oss_prefix and entry_path else ''

    return {
        'success': True,
        'message': '获取主页成功',
        'data': {
            'homepage_id': safe_homepage_id,
            'title': str(homepage.get('title', '') or '').strip(),
            'description': str(homepage.get('description', '') or '').strip(),
            'entry_url': build_homepage_public_url(entry_object_key) if entry_object_key else '',
            'entry_object_key': entry_object_key,
            'bind_share_id': str(homepage.get('bind_share_id', '') or '').strip(),
            'version': render_version,
            'preview_scope': 'pending' if use_pending else ('live' if is_preview else 'public'),
            'owner': _build_homepage_owner(owner_info, of_uid),
            'published_at': str(homepage.get('published_at', '') or '').strip(),
        },
    }


def _build_homepage_owner(owner_info: Dict[str, Any], uid: str = '') -> Dict[str, Any]:
    """构造主页注入用的所有者信息（头像优先取 OSS 的 avatar 字段，避免 avatar_url 本地缓存路径）"""
    safe_uid = str(uid or (owner_info.get('uid') if isinstance(owner_info, dict) else '') or '').strip()
    info = owner_info if isinstance(owner_info, dict) else {}
    try:
        gender = int(info.get('gender', info.get('gender_index', 0)) or 0)
    except (TypeError, ValueError):
        gender = 0
    label_raw = info.get('label') if info.get('label') is not None else info.get('tags')
    return {
        'uid': safe_uid,
        'nickname': str(info.get('nickname', info.get('name', '')) or '').strip(),
        'avatar_url': str(info.get('avatar', '') or info.get('avatar_url', '') or '').strip(),
        'introduction': str(info.get('introduction', info.get('bio', '')) or '').strip(),
        'label': label_raw if isinstance(label_raw, list) else [],
        'birthday': str(info.get('birthday', '') or '').strip(),
        'deathday': str(info.get('deathday', '') or '').strip(),
        'gender': gender,
    }


def get_homepage_share_data(homepage_id: str = '', share_id: str = '', preview_token: str = '') -> Dict[str, Any]:
    """公开接口：按 homepage_id 或 share_id 返回主页注入沙箱的生涯数据（所有者信息 + 分享事件）

    优先使用 share_id；未传时按 homepage_id 解析 bind_share_id。
    返回数据结构与 Viewer.jsx 注入到 iframe 的 careerData 对齐，owner.avatar_url 统一取 OSS 地址。
    """
    safe_share_id = str(share_id or '').strip()
    safe_homepage_id = str(homepage_id or '').strip()
    homepage: Dict[str, Any] = {}
    of_uid = ''

    if not safe_share_id:
        if not safe_homepage_id:
            return {'success': False, 'message': '缺少主页标识或分享标识'}
        find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
        if not find_result.get('success') or not find_result.get('data'):
            return {'success': False, 'message': '主页不存在'}
        homepage = find_result['data']
        safe_status = str(homepage.get('status', '') or '').strip()
        safe_release_status = str(homepage.get('release_status', '') or '').strip()
        preview_scope = _get_homepage_preview_scope(safe_homepage_id, preview_token)
        use_pending = (
            safe_status == 'active'
            and safe_release_status == 'pending_review'
            and preview_scope == 'pending'
        )
        if not use_pending and safe_status != 'active':
            if not preview_scope:
                return {'success': False, 'message': '主页未发布'}
        of_uid = str(homepage.get('of_uid', '') or '').strip()
        safe_share_id = str(homepage.get('bind_share_id', '') or '').strip()

    share_info: Dict[str, Any] = {}
    events: List[Any] = []
    if safe_share_id:
        share_result = db_operator.find_one('share_career', {'share_id': safe_share_id})
        share = share_result.get('data', {}) if share_result.get('success') else {}
        if share:
            share_of_uid = str(share.get('uid', '') or '').strip()
            if not of_uid:
                of_uid = share_of_uid
            share_info = {
                'share_id': str(share.get('share_id', '') or '').strip(),
                'uid': share_of_uid,
                'title': str(share.get('title', '') or '').strip(),
                'hide_age': bool(share.get('hide_age', False)),
                'time_range': share.get('time_range', {}),
                'created_at': str(share.get('created_at', '') or '').strip(),
            }
            events_result = db_operator.find_many('career_events', {'event_id': {'$in': share.get('event_ids', [])}})
            events = events_result.get('data', []) if events_result.get('success') else []

    owner_info = get_userinfo_by_uid(of_uid) or {}
    owner = _build_homepage_owner(owner_info, of_uid)

    return {
        'success': True,
        'message': '获取成功',
        'data': {
            'homepage_id': safe_homepage_id,
            'title': str(homepage.get('title', '') or '').strip() if homepage else '',
            'description': str(homepage.get('description', '') or '').strip() if homepage else '',
            'bind_share_id': safe_share_id,
            'owner': owner,
            'share_info': share_info,
            'events': events,
            'version': int(homepage.get('version', 1) or 1) if homepage else 1,
        },
    }


def proxy_entry(homepage_id: str) -> Dict[str, Any]:
    """沙箱渲染层拉入口 HTML（无鉴权只读，中转避免 OSS 跨域限制）"""
    safe_homepage_id = str(homepage_id or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '缺少主页标识'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '') or '').strip() != 'active':
        return {'success': False, 'message': '主页未发布'}
    oss_prefix = str(homepage.get('oss_prefix', '') or '').strip()
    entry_path = str(homepage.get('entry_path', '') or '').strip()
    entry_object_key = f'{oss_prefix}{entry_path}' if oss_prefix and entry_path else ''
    if not entry_object_key:
        return {'success': False, 'message': '入口文件未就绪'}
    entry_url = build_homepage_public_url(entry_object_key)
    if not entry_url:
        return {'success': False, 'message': '入口 URL 构造失败'}

    last_slash = entry_url.rfind('/')
    entry_base_url = entry_url[: last_slash + 1] if last_slash > 0 else entry_url

    try:
        resp = requests.get(entry_url, timeout=5, stream=True)
        if resp.status_code != 200:
            return {'success': False, 'message': f'入口文件不可达 HTTP {resp.status_code}'}
        chunks = []
        read_bytes = 0
        for chunk in resp.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            read_bytes += len(chunk)
            if read_bytes > HOMEPAGE_MAX_ENTRY_HTML_BYTES:
                return {'success': False, 'message': '入口文件体积过大'}
            chunks.append(chunk)
        entry_html = b''.join(chunks).decode('utf-8', errors='replace')
    except Exception as exc:
        logger.exception('[HOMEPAGE] 拉取入口 HTML 异常 | homepage_id=%s', safe_homepage_id)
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

# 单个浏览器指纹允许同时处于「审核中」的举报上限
MAX_PENDING_REPORTS_PER_FINGERPRINT = 10
REPORTER_FINGERPRINT_PATTERN = re.compile(r'^[0-9a-zA-Z_-]{8,128}$')


def report_homepage(reporter_uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    safe_reporter_uid = str(reporter_uid or '').strip()
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_report_type = str(request_data.get('report_type', '') or '').strip()
    safe_report_content = str(request_data.get('report_content', '') or '').strip()
    safe_reporter_fingerprint = str(request_data.get('reporter_fingerprint', '') or '').strip()
    if not safe_homepage_id or not safe_report_type:
        return {'success': False, 'message': '参数缺失'}
    if not safe_reporter_fingerprint:
        return {'success': False, 'message': '缺少设备标识，无法提交举报'}
    if not REPORTER_FINGERPRINT_PATTERN.match(safe_reporter_fingerprint):
        return {'success': False, 'message': '设备标识格式不正确'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '') or '').strip() != 'active':
        return {'success': False, 'message': '主页未发布，无需举报'}

    # 同一浏览器指纹名下的「审核中」（report_reviewed_at 为空）举报数上限
    pending_result = db_operator.find_many('homepages', {
        'report': {'$elemMatch': {
            'reporter_fingerprint': safe_reporter_fingerprint,
            'report_reviewed_at': '',
        }},
    }, projection={'report': 1})
    if not pending_result.get('success'):
        return {'success': False, 'message': '举报状态校验失败，请稍后再试'}
    pending_count = 0
    for doc in pending_result.get('data') or []:
        for item in doc.get('report') or []:
            if (str(item.get('reporter_fingerprint', '') or '') == safe_reporter_fingerprint
                    and not str(item.get('report_reviewed_at', '') or '').strip()):
                pending_count += 1
    if pending_count >= MAX_PENDING_REPORTS_PER_FINGERPRINT:
        return {
            'success': False,
            'message': f'当前设备已有 {pending_count} 条举报正在审核中，请等待处理完成后再提交',
        }

    now_text = format_time_text()
    report_item = {
        'report_id': generate_homepage_report_id(),
        'reporter_uid': safe_reporter_uid,
        'reporter_fingerprint': safe_reporter_fingerprint,
        'report_type': safe_report_type,
        'report_content': safe_report_content,
        'report_created_at': now_text,
        'report_reviewed_at': '',
        'review_result': '',
    }
    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$push': {'report': report_item},
        '$set': {'is_report': True, 'updated_at': now_text},
    }, upsert=False, use_set=False)
    logger.info('[HOMEPAGE] 收到主页举报 | homepage_id=%s | reporter_uid=%s | fingerprint=%s | type=%s | pending=%s',
                safe_homepage_id, safe_reporter_uid or '-', safe_reporter_fingerprint, safe_report_type, pending_count)
    return {'success': True, 'message': '举报成功，我们将在人工复核后处理'}


# ============================================================
# 管理员审核
# ============================================================

def is_homepage_admin(uid: str) -> bool:
    return str(uid or '').strip() in (config.HOMEPAGE_ADMIN_UIDS or set())


def admin_ack_report(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """管理员标记举报记录为「已知晓」，释放该设备指纹的审核中额度"""
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_report_id = str(request_data.get('report_id', '') or '').strip()
    if not safe_homepage_id or not safe_report_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    report_list = [item for item in (homepage.get('report') or []) if isinstance(item, dict)]
    target = next((item for item in report_list
                   if str(item.get('report_id', '') or '') == safe_report_id), None)
    if not target:
        return {'success': False, 'message': '举报记录不存在'}
    now_text = format_time_text()
    if not str(target.get('report_reviewed_at', '') or '').strip():
        target['report_reviewed_at'] = now_text
        target['review_result'] = 'known'
    pending_count = sum(1 for item in report_list
                        if not str(item.get('report_reviewed_at', '') or '').strip())
    update_result = db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$set': {
            'report': report_list,
            'is_report': pending_count > 0,
            'updated_at': now_text,
        },
    }, upsert=False, use_set=False)
    if not update_result.get('success'):
        return {'success': False, 'message': '标记举报记录失败'}
    logger.info('[HOMEPAGE] 管理员标记举报已知晓 | homepage_id=%s | report_id=%s | operator=%s | pending=%s',
                safe_homepage_id, safe_report_id, str(uid or '').strip(), pending_count)
    return {
        'success': True,
        'message': '已标记为已知晓',
        'data': {
            'report_count': len(report_list),
            'pending_report_count': pending_count,
            'is_report': pending_count > 0,
        },
    }


def admin_delete_report(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """管理员删除举报记录（物理删除，同步释放该设备指纹的审核中额度）"""
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_report_id = str(request_data.get('report_id', '') or '').strip()
    if not safe_homepage_id or not safe_report_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    report_list = [item for item in (homepage.get('report') or []) if isinstance(item, dict)]
    if not any(str(item.get('report_id', '') or '') == safe_report_id for item in report_list):
        return {'success': False, 'message': '举报记录不存在'}
    remaining_list = [item for item in report_list
                      if str(item.get('report_id', '') or '') != safe_report_id]
    pending_count = sum(1 for item in remaining_list
                        if not str(item.get('report_reviewed_at', '') or '').strip())
    now_text = format_time_text()
    update_result = db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$pull': {'report': {'report_id': safe_report_id}},
        '$set': {'is_report': pending_count > 0, 'updated_at': now_text},
    }, upsert=False, use_set=False)
    if not update_result.get('success'):
        return {'success': False, 'message': '删除举报记录失败'}
    logger.info('[HOMEPAGE] 管理员删除举报记录 | homepage_id=%s | report_id=%s | operator=%s | pending=%s',
                safe_homepage_id, safe_report_id, str(uid or '').strip(), pending_count)
    return {
        'success': True,
        'message': '举报记录已删除',
        'data': {
            'report_count': len(remaining_list),
            'pending_report_count': pending_count,
            'is_report': pending_count > 0,
        },
    }


def admin_preview_token(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    """管理员获取未发布主页 / 待审新版本的预览令牌（供沙箱 get_published 校验）"""
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    version_type = 'pending' if str(request_data.get('version_type', '') or '').strip() == 'pending' else 'live'
    if version_type == 'pending':
        if str(homepage.get('release_status', '') or '').strip() != 'pending_review':
            return {'success': False, 'message': '当前没有待审核的新版本'}
        if not str(homepage.get('pending_oss_prefix', '') or '').strip():
            return {'success': False, 'message': '待审核版本文件未就绪'}
    preview_token = _build_homepage_preview_token(safe_homepage_id, uid, version_type)
    logger.info('[HOMEPAGE] 生成预览令牌 | homepage_id=%s | operator_uid=%s | version_type=%s',
                safe_homepage_id, uid, version_type)
    return {
        'success': True,
        'message': '获取预览令牌成功',
        'data': {
            'preview_token': preview_token,
            'expires_in': HOMEPAGE_PREVIEW_TOKEN_EXPIRE_SECONDS,
            'version_type': version_type,
            'version': int(homepage.get('pending_version', 0) or 0) if version_type == 'pending' else max(1, int(homepage.get('version', 1) or 1)),
        },
    }


def admin_get_review_list(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    query: Dict[str, Any] = {}
    safe_status = str(request_data.get('status', '') or '').strip()
    if safe_status == 'pending_review':
        # 待审核 = 首次发布待审核 或 重新发布的新版本待审核（后者主页仍为 active）
        query['$or'] = [{'status': 'pending_review'}, {'release_status': 'pending_review'}]
    elif safe_status:
        query['status'] = safe_status
    is_report_filter = request_data.get('is_report', None)
    if isinstance(is_report_filter, bool):
        query['is_report'] = is_report_filter
    safe_page = max(1, int(request_data.get('page', 1) or 1))
    safe_page_size = max(1, min(int(request_data.get('page_size', 20) or 20), 100))
    find_result = db_operator.find_many(
        'homepages', query=query,
        sort=[('created_at', -1)],
        skip=(safe_page - 1) * safe_page_size,
        limit=safe_page_size,
    )
    if not find_result.get('success'):
        return {'success': False, 'message': '查询失败'}
    homepage_list = []
    for item in (find_result.get('data') or []):
        if not isinstance(item, dict):
            continue
        summary = _build_homepage_summary(item)
        summary['uid'] = str(item.get('uid', '') or '').strip()
        summary['report_count'] = len(item.get('report') or [])
        summary['is_report'] = bool(item.get('is_report', False))
        homepage_list.append(summary)
    return {
        'success': True,
        'message': '获取审核列表成功',
        'data': {'homepage_list': homepage_list, 'page': safe_page, 'page_size': safe_page_size},
    }


def admin_review_pass(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    safe_status = str(homepage.get('status', '') or '').strip()
    safe_release_status = str(homepage.get('release_status', '') or '').strip()
    safe_uid = str(uid or '').strip()
    now_text = format_time_text()
    owner_uid = str(homepage.get('uid', '') or '').strip()

    # 分支一：重新发布的新版本审核通过（线上版本仍在 active，切换版本并清理旧版）
    if safe_release_status == 'pending_review':
        pending_version = int(homepage.get('pending_version', 0) or 0)
        pending_oss_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
        if not pending_version or not pending_oss_prefix:
            return {'success': False, 'message': '待审核版本信息不完整'}
        old_oss_prefix = str(homepage.get('oss_prefix', '') or '').strip()
        old_entry_path = str(homepage.get('entry_path', '') or '').strip()
        old_total_size = int(homepage.get('total_size', 0) or 0)

        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id, 'release_status': 'pending_review'}, {
            '$set': {
                'version': pending_version,
                'oss_prefix': pending_oss_prefix,
                'entry_path': str(homepage.get('pending_entry_path', '') or '').strip(),
                'file_count': int(homepage.get('pending_file_count', 0) or 0),
                'total_size': int(homepage.get('pending_total_size', 0) or 0),
                'release_status': '',
                'reject_reason': '',
                'pending_version': 0,
                'pending_source_upload_file_id': '',
                'pending_oss_prefix': '',
                'pending_entry_path': '',
                'pending_file_count': 0,
                'pending_total_size': 0,
                'pending_upload_file_id': '',
                'pending_submit_at': '',
                'pending_reject_reason': '',
                'published_at': now_text,
                'reviewed_at': now_text,
                'reviewer_uid': safe_uid,
                'updated_at': now_text,
            },
            '$push': {
                'audit_logs': {
                    'action': 'review_pass',
                    'operator_uid': safe_uid,
                    'remark': str(request_data.get('remark', '') or '').strip() or f'新版本 v{pending_version} 审核通过',
                    'created_at': now_text,
                    'version': pending_version,
                }
            },
        }, upsert=False, use_set=False)

        # 清理旧版本产物（旧版可能是根目录，需跳过待审版本目录，此时已切换为线上目录）
        if old_oss_prefix:
            cleanup_errors = _cleanup_version_assets(
                uid=owner_uid,
                oss_prefix=old_oss_prefix,
                entry_path=old_entry_path,
                total_size=old_total_size,
                summary_upload_file_id='',
                exclude_prefix=pending_oss_prefix,
            )
            if cleanup_errors:
                logger.warning('[HOMEPAGE] 旧版本清理部分失败 | homepage_id=%s | errors=%s', safe_homepage_id, cleanup_errors)

        _send_homepage_message(build_homepage_release_pass_message(owner_uid, safe_homepage_id, pending_version))
        logger.info('[HOMEPAGE] 新版本审核通过并上线 | homepage_id=%s | version=%s | reviewer=%s',
                    safe_homepage_id, pending_version, safe_uid)
        return {'success': True, 'message': f'新版本 v{pending_version} 审核通过，已替换线上版本', 'data': {'version': pending_version}}

    # 分支二：首次发布审核通过
    if safe_status != 'pending_review':
        return {'success': False, 'message': '主页当前不在待审核状态'}
    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$set': {
            'status': 'active',
            'version': max(1, int(homepage.get('version', 1) or 1)),
            'reject_reason': '',
            'published_at': now_text,
            'reviewed_at': now_text,
            'reviewer_uid': safe_uid,
            'updated_at': now_text,
        },
        '$push': {
            'audit_logs': {
                'action': 'review_pass',
                'operator_uid': safe_uid,
                'remark': str(request_data.get('remark', '') or '').strip() or '审核通过',
                'created_at': now_text,
            }
        },
    }, upsert=False, use_set=False)
    _send_homepage_message(build_homepage_audit_pass_message(owner_uid, safe_homepage_id))
    logger.info('[HOMEPAGE] 审核通过 | homepage_id=%s | reviewer=%s', safe_homepage_id, safe_uid)
    return {'success': True, 'message': '审核通过，主页已发布'}


def admin_review_reject(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_reason = str(request_data.get('reason', '') or '').strip()
    if not safe_homepage_id or not safe_reason:
        return {'success': False, 'message': '参数缺失（拒绝原因必填）'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    safe_status = str(homepage.get('status', '') or '').strip()
    safe_release_status = str(homepage.get('release_status', '') or '').strip()
    safe_uid = str(uid or '').strip()
    now_text = format_time_text()
    owner_uid = str(homepage.get('uid', '') or '').strip()

    # 分支一：重新发布的新版本审核拒绝（线上版本保持不变）
    if safe_release_status == 'pending_review':
        pending_version = int(homepage.get('pending_version', 0) or 0)
        pending_oss_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
        if pending_oss_prefix:
            cleanup_errors = _cleanup_version_assets(
                uid=owner_uid,
                oss_prefix=pending_oss_prefix,
                entry_path=str(homepage.get('pending_entry_path', '') or '').strip(),
                total_size=int(homepage.get('pending_total_size', 0) or 0),
                summary_upload_file_id=str(homepage.get('pending_upload_file_id', '') or '').strip(),
            )
            if cleanup_errors:
                logger.warning('[HOMEPAGE] 待审版本清理部分失败 | homepage_id=%s | errors=%s', safe_homepage_id, cleanup_errors)

        db_operator.update_one('homepages', {'homepage_id': safe_homepage_id, 'release_status': 'pending_review'}, {
            '$set': {
                'release_status': '',
                'pending_version': 0,
                'pending_source_upload_file_id': '',
                'pending_oss_prefix': '',
                'pending_entry_path': '',
                'pending_file_count': 0,
                'pending_total_size': 0,
                'pending_upload_file_id': '',
                'pending_submit_at': '',
                'pending_reject_reason': safe_reason,
                'reviewed_at': now_text,
                'reviewer_uid': safe_uid,
                'updated_at': now_text,
            },
            '$push': {
                'audit_logs': {
                    'action': 'review_reject',
                    'operator_uid': safe_uid,
                    'remark': safe_reason,
                    'created_at': now_text,
                    'version': pending_version,
                }
            },
        }, upsert=False, use_set=False)
        _send_homepage_message(build_homepage_release_reject_message(owner_uid, safe_homepage_id, pending_version, safe_reason))
        logger.info('[HOMEPAGE] 新版本审核拒绝 | homepage_id=%s | version=%s | reviewer=%s | reason=%s',
                    safe_homepage_id, pending_version, safe_uid, safe_reason)
        return {'success': True, 'message': '已拒绝新版本，线上版本不受影响'}

    # 分支二：首次发布审核拒绝
    if safe_status != 'pending_review':
        return {'success': False, 'message': '主页当前不在待审核状态'}
    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$set': {
            'status': 'rejected',
            'reject_reason': safe_reason,
            'reviewed_at': now_text,
            'reviewer_uid': safe_uid,
            'updated_at': now_text,
        },
        '$push': {
            'audit_logs': {
                'action': 'review_reject',
                'operator_uid': safe_uid,
                'remark': safe_reason,
                'created_at': now_text,
            }
        },
    }, upsert=False, use_set=False)
    _send_homepage_message(build_homepage_audit_reject_message(owner_uid, safe_homepage_id, safe_reason))
    logger.info('[HOMEPAGE] 审核拒绝 | homepage_id=%s | reviewer=%s | reason=%s', safe_homepage_id, safe_uid, safe_reason)
    return {'success': True, 'message': '已拒绝'}


def admin_review_offline(uid: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
    if not is_homepage_admin(uid):
        return {'success': False, 'message': '无管理员权限'}
    safe_homepage_id = str(request_data.get('homepage_id', '') or '').strip()
    safe_reason = str(request_data.get('reason', '') or '').strip()
    if not safe_homepage_id:
        return {'success': False, 'message': '参数缺失'}
    find_result = db_operator.find_one('homepages', {'homepage_id': safe_homepage_id})
    if not find_result.get('success') or not find_result.get('data'):
        return {'success': False, 'message': '主页不存在'}
    homepage = find_result['data']
    if str(homepage.get('status', '') or '').strip() != 'active':
        return {'success': False, 'message': '仅已发布的主页可下架'}

    # 下架时同步清理待审新版本，避免残留占用配额
    pending_oss_prefix = str(homepage.get('pending_oss_prefix', '') or '').strip()
    if pending_oss_prefix:
        _cleanup_version_assets(
            uid=str(homepage.get('uid', '') or '').strip(),
            oss_prefix=pending_oss_prefix,
            entry_path=str(homepage.get('pending_entry_path', '') or '').strip(),
            total_size=int(homepage.get('pending_total_size', 0) or 0),
            summary_upload_file_id=str(homepage.get('pending_upload_file_id', '') or '').strip(),
        )

    now_text = format_time_text()
    safe_uid = str(uid or '').strip()
    db_operator.update_one('homepages', {'homepage_id': safe_homepage_id}, {
        '$set': {
            'status': 'offline',
            'reject_reason': safe_reason,
            'is_report': False,
            'release_status': '',
            'pending_version': 0,
            'pending_source_upload_file_id': '',
            'pending_oss_prefix': '',
            'pending_entry_path': '',
            'pending_file_count': 0,
            'pending_total_size': 0,
            'pending_upload_file_id': '',
            'pending_submit_at': '',
            'reviewed_at': now_text,
            'reviewer_uid': safe_uid,
            'updated_at': now_text,
        },
        '$push': {
            'audit_logs': {
                'action': 'offline',
                'operator_uid': safe_uid,
                'remark': safe_reason or '管理员下架',
                'created_at': now_text,
            }
        },
    }, upsert=False, use_set=False)
    logger.info('[HOMEPAGE] 主页下架 | homepage_id=%s | reviewer=%s | reason=%s', safe_homepage_id, safe_uid, safe_reason)
    return {'success': True, 'message': '主页已下架'}
