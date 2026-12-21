import json
import logging
import re
from logging import Logger
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOG_DIR = Path(__file__).resolve().parent.parent / 'logs'
LOG_FILE = LOG_DIR / 'app.log'
LOG_FORMAT = '%(asctime)s | %(name)s | %(levelname)s | %(message)s'

_initialized = False
_file_logger_cache = {}

# 敏感字段脱敏正则：凭证 + 个人隐私字段
# 业务代码手动打印日志时应调用 mask_sensitive 对内容脱敏
_SENSITIVE_PATTERNS = [
    (re.compile(r'"(accessToken|access_token|refreshToken|refresh_token|token|secret|password)"\s*:\s*"[^"]*"'), r'"\1":"***"'),
    (re.compile(r'Bearer\s+[\w\-\.]+'), 'Bearer ***'),
    # 个人隐私字段：手机号、生日、证件、真实姓名、邮箱、住址
    (re.compile(r'"(phone|mobile|telephone|tel|contact_phone)"\s*:\s*"[^"]*"'), r'"\1":"***"'),
    (re.compile(r'"(birthday|birth_date|birthdate|id_card|idcard|id_number|real_name|email|address)"\s*:\s*"[^"]*"'), r'"\1":"***"'),
    # 未加引号的 key=value 形式
    (re.compile(r'\b(phone|mobile|id_card|password)=([^\s&,;]+)'), r'\1=***'),
]


def mask_sensitive(text):
    """对文本中的敏感字段进行脱敏，返回脱敏后的字符串。

    适用于业务代码手动打印请求体、响应体等可能含密钥的场景。
    """
    if not text:
        return text
    safe_text = str(text)
    for pattern, replacement in _SENSITIVE_PATTERNS:
        safe_text = pattern.sub(replacement, safe_text)
    return safe_text


def setup_logging() -> None:
    """初始化全局日志配置（控制台 + 文件滚动）。应用启动时调用一次。"""
    global _initialized
    if _initialized:
        return

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(LOG_FORMAT, '%Y-%m-%d %H:%M:%S')

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding='utf-8')
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    _initialized = True


def get_logger(module_name: str) -> Logger:
    """获取带模块名的 logger。底层 logger 可直接使用，如需自动脱敏请用 log_info / log_warning / log_error。"""
    setup_logging()
    return logging.getLogger(module_name)


def get_rotating_file_logger(logger_name: str, file_name: str) -> Logger:
    """获取一个写独立文件的 logger（如备份日志、审核日志等）。"""
    setup_logging()
    safe_logger_name = str(logger_name or '').strip() or 'FILE_LOGGER'
    safe_file_name = str(file_name or '').strip() or 'custom.log'
    cache_key = f'{safe_logger_name}:{safe_file_name}'
    if cache_key in _file_logger_cache:
        return _file_logger_cache[cache_key]

    logger_instance = logging.getLogger(safe_logger_name)
    logger_instance.setLevel(logging.INFO)
    logger_instance.propagate = False

    formatter = logging.Formatter(LOG_FORMAT, '%Y-%m-%d %H:%M:%S')

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger_instance.addHandler(console_handler)

    target_log_file = LOG_DIR / safe_file_name
    has_same_file_handler = False
    for handler in logger_instance.handlers:
        if isinstance(handler, RotatingFileHandler) and Path(getattr(handler, 'baseFilename', '')).name == target_log_file.name:
            has_same_file_handler = True
            break
    if not has_same_file_handler:
        file_handler = RotatingFileHandler(target_log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger_instance.addHandler(file_handler)

    _file_logger_cache[cache_key] = logger_instance
    return logger_instance


# ===== 统一日志输出方法（业务代码优先使用以下方法，自动脱敏附加数据） =====

def _serialize_data(data):
    """把附加数据安全序列化为字符串；序列化失败时回退到 str()。"""
    if data is None:
        return ''
    try:
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception:
        return str(data)


def log_info(message, data=None, logger_name='APP'):
    """统一 info 日志：自动对附加数据脱敏。"""
    logger = get_logger(logger_name)
    text = mask_sensitive(_serialize_data(data))
    if text:
        logger.info('%s | data=%s', message, text)
    else:
        logger.info('%s', message)


def log_warning(message, data=None, logger_name='APP'):
    """统一 warning 日志：自动对附加数据脱敏。"""
    logger = get_logger(logger_name)
    text = mask_sensitive(_serialize_data(data))
    if text:
        logger.warning('%s | data=%s', message, text)
    else:
        logger.warning('%s', message)


def log_error(message, data=None, exc_info=False, logger_name='APP'):
    """统一 error 日志：自动对附加数据脱敏，exc_info=True 时附带异常堆栈。"""
    logger = get_logger(logger_name)
    text = mask_sensitive(_serialize_data(data))
    if text:
        logger.error('%s | data=%s', message, text, exc_info=exc_info)
    else:
        logger.error('%s', message, exc_info=exc_info)


def log_debug(message, data=None, logger_name='APP'):
    """统一 debug 日志：自动对附加数据脱敏。默认级别 INFO，需开启 DEBUG 才会输出。"""
    logger = get_logger(logger_name)
    text = mask_sensitive(_serialize_data(data))
    if text:
        logger.debug('%s | data=%s', message, text)
    else:
        logger.debug('%s', message)
