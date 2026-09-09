import logging
from logging import Logger
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOG_DIR = Path(__file__).resolve().parent.parent / 'logs'
LOG_FILE = LOG_DIR / 'app.log'
LOG_FORMAT = '%(asctime)s | %(name)s | %(levelname)s | %(message)s'

_initialized = False
_file_logger_cache = {}


def setup_logging() -> None:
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
    setup_logging()
    return logging.getLogger(module_name)


def get_rotating_file_logger(logger_name: str, file_name: str) -> Logger:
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

    # 控制台输出
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger_instance.addHandler(console_handler)

    # 文件输出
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
