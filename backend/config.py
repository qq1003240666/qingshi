import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / '.env')

WX_APPID = str(os.getenv('WX_APPID', '') or '').strip()
WX_APPSECRET = str(os.getenv('WX_APPSECRET', '') or '').strip()
DY_APPID = str(os.getenv('DY_APPID', '') or '').strip()
DY_APPSECRET = str(os.getenv('DY_APPSECRET', '') or '').strip()
H5_WEB_BASE_URL = str(os.getenv('H5_WEB_BASE_URL', 'https://qingshi.iyouwc.cn') or 'https://qingshi.iyouwc.cn').strip().rstrip('/')
# 后端内部 HTTP 回调地址（commit 内部调 add_event / uploadMedia 用）
# 默认外部 API 域名，这样无论部署在 docker/nginx/独立服务器都能调通
# 如果后端和前端在同一台服务器，可设 BACKEND_INTERNAL_URL=http://127.0.0.1:8000 省一次公网往返
BACKEND_INTERNAL_URL = str(os.getenv('BACKEND_INTERNAL_URL', 'https://api.iyouwc.cn') or 'https://api.iyouwc.cn').strip().rstrip('/')
REFRESH_TOKEN_EXPIRE_MINUTES = int(os.getenv('REFRESH_TOKEN_EXPIRE_MINUTES', str(24 * 60 * 7)))
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES', '120'))
# JWT 签名密钥：必须由 .env 或环境变量提供，缺失时 jwt_utils 会拒绝启动
JWT_SECRET_KEY = str(os.getenv('JWT_SECRET_KEY', '') or '').strip()
DEFAULT_USER_STORAGE_LIMIT_BYTES = int(os.getenv('DEFAULT_USER_STORAGE_LIMIT_BYTES', str(50 * 1024 * 1024)))
INVITE_QUOTA_REWARD_BYTES = int(os.getenv('INVITE_QUOTA_REWARD_BYTES', str(20 * 1024 * 1024)))
SUPPORT_CONTACT_WECHAT = str(os.getenv('SUPPORT_CONTACT_WECHAT', 'qq1003240666') or 'qq1003240666').strip() or 'qq1003240666'
WX_STORAGE_PAY_ENABLED = str(os.getenv('WX_STORAGE_PAY_ENABLED', '0') or '0').strip() == '1'
WX_PAY_MCHID = str(os.getenv('WX_PAY_MCHID', '') or '').strip()
WX_PAY_CERT_SERIAL_NO = str(os.getenv('WX_PAY_CERT_SERIAL_NO', '') or '').strip()
WX_PAY_PRIVATE_KEY_PATH = str(os.getenv('WX_PAY_PRIVATE_KEY_PATH', '') or '').strip()
WX_PAY_PRIVATE_KEY = str(os.getenv('WX_PAY_PRIVATE_KEY', '') or '').strip()
WX_PAY_API_V3_KEY = str(os.getenv('WX_PAY_API_V3_KEY', '') or '').strip()
WX_PAY_NOTIFY_URL = str(os.getenv('WX_PAY_NOTIFY_URL', '') or '').strip()
WX_PAY_PUBLIC_KEY_ID = str(os.getenv('WX_PAY_PUBLIC_KEY_ID', '') or '').strip()
WX_PAY_PUBLIC_KEY_PATH = str(os.getenv('WX_PAY_PUBLIC_KEY_PATH', '') or '').strip()
WX_PAY_PLATFORM_CERT_PATH = str(os.getenv('WX_PAY_PLATFORM_CERT_PATH', '') or '').strip()
DY_PAY_MCHID = str(os.getenv('DY_PAY_MCHID', '') or '').strip()
DY_PAY_TOKEN = str(os.getenv('DY_PAY_TOKEN', '') or '').strip()
DY_PAY_SALT = str(os.getenv('DY_PAY_SALT', '') or '').strip()
DY_PAY_NOTIFY_URL = str(os.getenv('DY_PAY_NOTIFY_URL', '') or '').strip()
ADD_FAMILY_SPOUSE_MAX_AGE_GAP = int(os.getenv('ADD_FAMILY_SPOUSE_MAX_AGE_GAP', '30'))
ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP = int(os.getenv('ADD_FAMILY_PARENT_CHILD_MIN_AGE_GAP', '14'))
DEFAULT_AVATAR = str(os.getenv('DEFAULT_USER_AVATAR', '/static/navigationbar/profile.png') or '/static/navigationbar/profile.png').strip()
WECHAT_TOKEN_CACHE = {'access_token': '', 'expire_at': 0}
DOUYIN_TOKEN_CACHE = {'access_token': '', 'expire_at': 0}
EXPERIENCE_USER_UID = '100000000000000000'
OSS_ACCESS_KEY_ID = str(os.getenv('OSS_ACCESS_KEY_ID', '') or '').strip()
OSS_ACCESS_KEY_SECRET = str(os.getenv('OSS_ACCESS_KEY_SECRET', '') or '').strip()
OSS_BUCKET = str(os.getenv('OSS_BUCKET', '') or '').strip()
OSS_ENDPOINT = str(os.getenv('OSS_ENDPOINT', '') or '').strip()
OSS_PUBLIC_BASE_URL = str(os.getenv('OSS_PUBLIC_BASE_URL', '') or '').strip()
# 个人主页专用独立 bucket（ZIP 与解压产物），与通用 bucket 隔离
OSS_HOMEPAGE_BUCKET = str(os.getenv('OSS_HOMEPAGE_BUCKET', '') or '').strip()
OSS_HOMEPAGE_PUBLIC_BASE_URL = str(os.getenv('OSS_HOMEPAGE_PUBLIC_BASE_URL', '') or '').strip()
# 手机扫码上传的临时暂存桶：与正式桶隔离，不计配额，靠 24h 生命周期兜底清理
OSS_STAGING_BUCKET = str(os.getenv('OSS_STAGING_BUCKET', 'qingshi-staging') or '').strip()
# V4 签名必须显式提供 region；留空则从 OSS_ENDPOINT 推导（oss-cn-beijing → cn-beijing）
OSS_REGION = str(os.getenv('OSS_REGION', '') or '').strip()
PHONE_UPLOAD_SESSION_TTL_SECONDS = int(os.getenv('PHONE_UPLOAD_SESSION_TTL_SECONDS', '21600'))  # 6 小时，留足 AI 分类 + 用户确认 + 写入时间
# V3.1：手机上传不再逐张落库，单次张数按 OSS 前缀实际文件数为准；这里只作为 H5 提示值
PHONE_UPLOAD_MAX_FILES = int(os.getenv('PHONE_UPLOAD_MAX_FILES', '1000'))
PHONE_UPLOAD_MAX_TOTAL_BYTES = int(os.getenv('PHONE_UPLOAD_MAX_TOTAL_BYTES', str(1024 * 1024 * 1024)))
PHONE_UPLOAD_MAX_FILE_SIZE = int(os.getenv('PHONE_UPLOAD_MAX_FILE_SIZE', str(50 * 1024 * 1024)))
# 手机扫码打开的 H5 页面（uni-app hash 路由）
PHONE_UPLOAD_PAGE_URL = str(os.getenv('PHONE_UPLOAD_PAGE_URL', '') or '').strip()
OSS_UPLOAD_EXPIRE_SECONDS = int(os.getenv('OSS_UPLOAD_EXPIRE_SECONDS', '300'))
OSS_MAX_SINGLE_FILE_SIZE = int(os.getenv('OSS_MAX_SINGLE_FILE_SIZE', str(1024 * 1024 * 1024)))
OSS_ALLOWED_IMAGE_EXTENSIONS = {item.strip().lower() for item in str(os.getenv('OSS_ALLOWED_IMAGE_EXTENSIONS', 'jpg,jpeg,png,webp,gif')).split(',') if item.strip()}
OSS_ALLOWED_VIDEO_EXTENSIONS = {item.strip().lower() for item in str(os.getenv('OSS_ALLOWED_VIDEO_EXTENSIONS', 'mp4,mov,m4v,webm')).split(',') if item.strip()}
OSS_ALLOWED_FILE_EXTENSIONS = {item.strip().lower() for item in str(os.getenv('OSS_ALLOWED_FILE_EXTENSIONS', 'pdf,doc,docx,xls,xlsx,txt,zip,rar,7z,gz,tar')).split(',') if item.strip()}
OSS_ALLOWED_AUDIO_EXTENSIONS = {item.strip().lower() for item in str(os.getenv('OSS_ALLOWED_AUDIO_EXTENSIONS', 'mp3,wav,m4a,aac,amr,ogg')).split(',') if item.strip()}
# 注意：homepage 是个人主页 ZIP 包上传所需的业务类型，即便环境变量未声明也必须保留
_BUILT_IN_REQUIRED_BIZ_TYPES = {'homepage'}
OSS_ALLOWED_BIZ_TYPES = _BUILT_IN_REQUIRED_BIZ_TYPES | {item.strip().lower() for item in str(os.getenv('OSS_ALLOWED_BIZ_TYPES', 'avatar,tmp_avatar,career_media,family_image,attachment,time_capsule,engraving,homepage,ai_avatar_voice,ai_avatar_icon')).split(',') if item.strip()}
# 内容审核开关：分别控制文本审核与图片/视频审核（1=开启，0=关闭）
TEXT_AUDIT_ENABLE = str(os.getenv('TEXT_AUDIT_ENABLE', '1') or '1').strip() == '1'
MEDIA_AUDIT_ENABLE = str(os.getenv('MEDIA_AUDIT_ENABLE', '1') or '1').strip() == '1'
WX_CONTENT_AUDIT_ENABLE = str(os.getenv('WX_CONTENT_AUDIT_ENABLE', '1') or '1').strip() == '1'
WX_MEDIA_AUDIT_MAX_FILE_SIZE = int(os.getenv('WX_MEDIA_AUDIT_MAX_FILE_SIZE', str(10 * 1024 * 1024)))
DY_CONTENT_AUDIT_ENABLE = str(os.getenv('DY_CONTENT_AUDIT_ENABLE', '0') or '0').strip() == '1'
DY_MEDIA_AUDIT_MAX_FILE_SIZE = int(os.getenv('DY_MEDIA_AUDIT_MAX_FILE_SIZE', str(10 * 1024 * 1024)))
ALIYUN_CONTENT_AUDIT_ENABLE = str(os.getenv('ALIYUN_CONTENT_AUDIT_ENABLE', '0') or '0').strip() == '1'
ALIBABA_CLOUD_ACCESS_KEY_ID = str(os.getenv('ALIBABA_CLOUD_ACCESS_KEY_ID', '') or '').strip()
ALIBABA_CLOUD_ACCESS_KEY_SECRET = str(os.getenv('ALIBABA_CLOUD_ACCESS_KEY_SECRET', '') or '').strip()
ALIBABA_CLOUD_SECURITY_TOKEN = str(os.getenv('ALIBABA_CLOUD_SECURITY_TOKEN', '') or '').strip()
ALIBABA_CLOUD_REGION_ID = str(os.getenv('ALIBABA_CLOUD_REGION_ID', 'cn-shanghai') or 'cn-shanghai').strip() or 'cn-shanghai'
ALIBABA_CLOUD_ENDPOINT = str(os.getenv('ALIBABA_CLOUD_ENDPOINT', 'https://green.cn-shanghai.aliyuncs.com') or 'https://green.cn-shanghai.aliyuncs.com').strip() or 'https://green.cn-shanghai.aliyuncs.com'
GREEN_BIZ_TYPE = str(os.getenv('GREEN_BIZ_TYPE', 'default') or 'default').strip() or 'default'
GREEN_CALLBACK_URL = str(os.getenv('GREEN_CALLBACK_URL', '') or '').strip()
GREEN_CALLBACK_SEED = str(os.getenv('GREEN_CALLBACK_SEED', '') or '').strip()
GREEN_CALLBACK_CRYPT_TYPE = str(os.getenv('GREEN_CALLBACK_CRYPT_TYPE', 'SHA256') or 'SHA256').strip() or 'SHA256'
ALIBABA_CLOUD_ACCOUNT_UID = str(os.getenv('ALIBABA_CLOUD_ACCOUNT_UID', '') or '').strip()
GREEN_IMAGE_SERVICE = str(os.getenv('GREEN_IMAGE_SERVICE', 'baselineCheck') or 'baselineCheck').strip() or 'baselineCheck'
GREEN_VIDEO_SERVICE = str(os.getenv('GREEN_VIDEO_SERVICE', 'videoDetection') or 'videoDetection').strip() or 'videoDetection'
WX_MESSAGE_PUSH_TOKEN = str(os.getenv('WX_MESSAGE_PUSH_TOKEN', '') or '').strip()
WX_MESSAGE_PUSH_CALLBACK_URL = str(os.getenv('WX_MESSAGE_PUSH_CALLBACK_URL', '') or '').strip()

# 腾讯云语音识别 (ASR) 配置
# 需要在腾讯云控制台开通语音识别服务后获取
# https://cloud.tencent.com/document/product/1093/76151
TENCENT_SECRET_ID = str(os.getenv('TENCENT_SECRET_ID', '') or '').strip()
TENCENT_SECRET_KEY = str(os.getenv('TENCENT_SECRET_KEY', '') or '').strip()
TENCENT_ASR_APPID = str(os.getenv('TENCENT_ASR_APPID', '') or '').strip()
TENCENT_ASR_REGION = str(os.getenv('TENCENT_ASR_REGION', 'ap-guangzhou') or 'ap-guangzhou').strip() or 'ap-guangzhou'
TENCENT_ASR_ENGINE_MODEL_TYPE = str(os.getenv('TENCENT_ASR_ENGINE_MODEL_TYPE', '16k_zh') or '16k_zh').strip() or '16k_zh'

ALIYUN_SMS_SIGN_NAME = str(os.getenv('ALIYUN_SMS_SIGN_NAME', '') or '').strip()
ALIYUN_SMS_LOGIN_TEMPLATE_CODE = str(os.getenv('ALIYUN_SMS_LOGIN_TEMPLATE_CODE', '') or '').strip()
ALIYUN_SMS_REGISTER_TEMPLATE_CODE = str(os.getenv('ALIYUN_SMS_REGISTER_TEMPLATE_CODE', '') or '').strip()
ALIYUN_SMS_CODE_EXPIRE_SECONDS = int(os.getenv('ALIYUN_SMS_CODE_EXPIRE_SECONDS', '300'))
ALIYUN_SMS_RESEND_INTERVAL_SECONDS = int(os.getenv('ALIYUN_SMS_RESEND_INTERVAL_SECONDS', '60'))

DEEPSEEK_API_KEY = str(os.getenv('DEEPSEEK_API_KEY', '') or '').strip()
DEEPSEEK_API_BASE_URL = str(os.getenv('DEEPSEEK_API_BASE_URL', 'https://api.siliconflow.cn/v1') or 'https://api.siliconflow.cn/v1').strip()
DEEPSEEK_MODEL = str(os.getenv('DEEPSEEK_MODEL', 'deepseek-flash') or 'deepseek-flash').strip()

# 阿里云百炼 TTS / 声音复刻 (DashScope) 配置
# 文档: https://help.aliyun.com/zh/model-studio/multimodal-timbre-list
# cosyvoice-v3-flash 为最快的非流式合成模型，龙呼呼(longhuhu_v3)为天真烂漫女童音色
DASHSCOPE_API_KEY = str(os.getenv('DASHSCOPE_API_KEY', '') or '').strip()

# 百炼业务空间 WorkspaceId（声音复刻必须使用专属域名，包含 WorkspaceId）
# 文档: https://help.aliyun.com/zh/model-studio/obtain-the-app-id-and-workspace-id
DASHSCOPE_WORKSPACE_ID = str(os.getenv('DASHSCOPE_WORKSPACE_ID', '') or '').strip()
DASHSCOPE_WORKSPACE_REGION = str(os.getenv('DASHSCOPE_WORKSPACE_REGION', 'cn-beijing') or 'cn-beijing').strip() or 'cn-beijing'
# 声音复刻 HTTP 接口（仅华北2可用，需带 WorkspaceId）
DASHSCOPE_VOICE_ENROLLMENT_URL = (
    f'https://{DASHSCOPE_WORKSPACE_ID}.{DASHSCOPE_WORKSPACE_REGION}.maas.aliyuncs.com/api/v1/services/audio/tts/customization'
    if DASHSCOPE_WORKSPACE_ID
    else ''
)
DASHSCOPE_VOICE_CLONE_MODEL = 'voice-enrollment'
# 音色前缀（限 10 字符内英数字），实际会拼 uuid 后缀避免重复
DASHSCOPE_AVATAR_VOICE_PREFIX = 'qsvatar'
DASHSCOPE_AVATAR_VOICE_LANG = ['zh']
DASHSCOPE_AVATAR_VOICE_MAX_LEN = 10.0  # 秒

# 青灵助手 TTS（旧域名仍可用）
DASHSCOPE_TTS_MODEL = str(os.getenv('DASHSCOPE_TTS_MODEL', 'cosyvoice-v3-flash') or 'cosyvoice-v3-flash').strip() or 'cosyvoice-v3-flash'
DASHSCOPE_TTS_VOICE = str(os.getenv('DASHSCOPE_TTS_VOICE', 'longhuhu_v3') or 'longhuhu_v3').strip() or 'longhuhu_v3'

# AI 分身 TTS 模型（声音复刻 target_model 必须与 TTS 模型一致，否则合成失败）
# 声音复刻 target_model = TTS 时的 model，必须统一
DASHSCOPE_AVATAR_TTS_MODEL = str(os.getenv('DASHSCOPE_AVATAR_TTS_MODEL', 'cosyvoice-v3.5-flash') or 'cosyvoice-v3.5-flash').strip() or 'cosyvoice-v3.5-flash'
# 分身 TTS 走 Workspace 专属域名，提升稳定性和性能
DASHSCOPE_AVATAR_TTS_URL = (
    f'https://{DASHSCOPE_WORKSPACE_ID}.{DASHSCOPE_WORKSPACE_REGION}.maas.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer'
    if DASHSCOPE_WORKSPACE_ID
    else 'https://dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer'
)

# TTS 语音合成用量限制（每月每用户限额）
# 重置机制：无定时任务，接口内懒重置——调用时发现 record_month != 当前月，则 chars_used 归 0
# 青灵助手和 AI 分身共享同一 TTS 用量集合与限额（按 uid 计费）
TTS_MONTHLY_CHAR_LIMIT = int(os.getenv('TTS_MONTHLY_CHAR_LIMIT', '5000') or '5000')
# TTS 用量记录的 MongoDB 集合名
TTS_USAGE_COLLECTION = 'ai_tts_usage'

CAREER_EVENT_CONTENT_PREVIEW_LIMIT = 50

IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'svg'}
VIDEO_EXTENSIONS = {'mp4', 'mov', 'm4v', 'webm'}
APP_ROOT = Path(__file__).resolve().parent
AGREEMENT_DIR = APP_ROOT / 'documents'
POSTER_DIR = APP_ROOT / 'poster'

# MongoDB 连接配置（备份模块需要读取）
MONGODB_URI = str(os.getenv('MONGODB_URI', '') or '').strip()
MONGODB_DB_NAME = str(os.getenv('MONGODB_DB_NAME', 'qingshi') or 'qingshi').strip() or 'qingshi'

# ============ MongoDB 定时备份配置 ============
BACKUP_ENABLED = str(os.getenv('BACKUP_ENABLED', '1') or '1').strip() == '1'
# 全量备份：每周一 00:00
BACKUP_FULL_WEEKLY_DAY = int(os.getenv('BACKUP_FULL_WEEKLY_DAY', '0') or '0')  # 0=周一...6=周日
BACKUP_FULL_HOUR = int(os.getenv('BACKUP_FULL_HOUR', '0') or '0')
BACKUP_FULL_MINUTE = int(os.getenv('BACKUP_FULL_MINUTE', '0') or '0')
# 增量备份：是否启用
BACKUP_INCR_ENABLED = str(os.getenv('BACKUP_INCR_ENABLED', '1') or '1').strip() == '1'
# 增量备份间隔（分钟），默认 60 分钟（每整点一次）
BACKUP_INCR_INTERVAL_MINUTES = int(os.getenv('BACKUP_INCR_INTERVAL_MINUTES', '60') or '60')
# 本地备份保留天数（超过则删除本地 tar.gz）
BACKUP_LOCAL_RETAIN_DAYS = int(os.getenv('BACKUP_LOCAL_RETAIN_DAYS', '1') or '1')
# OSS 全量目录保留数（保留最近 N 个周期目录，默认 4 个 = 约 4 周）
BACKUP_OSS_RETAIN_WEEKS = int(os.getenv('BACKUP_OSS_RETAIN_WEEKS', '4') or '4')
BACKUP_OSS_BUCKET = str(os.getenv('BACKUP_OSS_BUCKET', '') or '').strip()
# 备份专用 OSS 凭证，未配置则回退到业务 OSS 凭证
BACKUP_OSS_ENDPOINT = str(os.getenv('BACKUP_OSS_ENDPOINT', '') or OSS_ENDPOINT or '').strip()
BACKUP_OSS_ACCESS_KEY_ID = str(os.getenv('BACKUP_OSS_ACCESS_KEY_ID', '') or OSS_ACCESS_KEY_ID or '').strip()
BACKUP_OSS_ACCESS_KEY_SECRET = str(os.getenv('BACKUP_OSS_ACCESS_KEY_SECRET', '') or OSS_ACCESS_KEY_SECRET or '').strip()

# ============ 个人主页（homepage）模块配置 ============
# 管理员 uid 列表（逗号分隔），拥有主页审核/下架权限
HOMEPAGE_ADMIN_UIDS = {item.strip() for item in str(os.getenv('HOMEPAGE_ADMIN_UIDS', '') or '').split(',') if item.strip()}

# ============ 日志与跨域安全配置 ============
# 请求日志是否记录请求体/响应体：默认 0（不记录），避免手机号、生日、正文等隐私落盘
# 仅在本地或短期受控诊断时开启，开启后仍会经过 mask_sensitive 脱敏
REQUEST_LOG_BODY = str(os.getenv('REQUEST_LOG_BODY', '0') or '0').strip() == '1'
REQUEST_LOG_RESPONSE = str(os.getenv('REQUEST_LOG_RESPONSE', '0') or '0').strip() == '1'
# 生产 CORS 来源白名单（逗号分隔，需带协议，如 https://qingshi.iyouwc.cn）
# 未显式配置时只允许已知 H5 域名与本地开发来源，不会退化为通配符
CORS_ALLOW_ORIGINS = [item.strip().rstrip('/') for item in str(os.getenv('CORS_ALLOW_ORIGINS', '') or '').split(',') if item.strip()]
if not CORS_ALLOW_ORIGINS:
    CORS_ALLOW_ORIGINS = list(dict.fromkeys([
        H5_WEB_BASE_URL,
        'http://localhost:5173',
        'http://localhost:8080',
        'http://127.0.0.1:5173',
        'http://127.0.0.1:8080',
    ]))

