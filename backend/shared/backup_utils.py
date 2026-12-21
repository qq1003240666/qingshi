"""MongoDB 定时备份工具模块。

备份策略（全量 + 增量）：
- 全量备份：每周一 00:00 执行（mongodump --oplog，导出全量数据 + oplog）
- 增量备份：每小时整点执行（避开全量时段），直接读取 oplog.rs 导出近 1 小时变更

OSS 目录结构（按周一日期分组）：
    mongodb/20260907/full/mongo-full-20260907-0000.tar.gz
    mongodb/20260907/incr/mongo-incr-20260907-0100.tar.gz
    mongodb/20260907/incr/mongo-incr-20260907-0200.tar.gz
    ...

保留策略：
- 本地：保留最近 BACKUP_LOCAL_RETAIN_DAYS 天
- OSS：保留最近 BACKUP_OSS_RETAIN_WEEKS 个周一目录（~4 周），超出的整个目录删除

恢复流程：
    1. mongorestore 最近一个全量备份的基准数据
    2. mongorestore --oplogReplay 回放全量自带的 oplog.bson
    3. 逐个回放每个增量的 oplog.bson（按时间升序）

使用方式（由 worker.py.py 调用）：
    from shared.backup_utils import run_full_backup, run_incremental_backup
"""

import os
import re
import sys
import time
import shutil
import tarfile
import datetime as _dt
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, List

from utils.logging_utils import get_rotating_file_logger

# 备份日志单独写入 logs/backup.log
logger = get_rotating_file_logger('BACKUP', 'backup.log')

# 备份根目录（容器内由 docker-compose 挂载到 /backup）
BACKUP_DIR = Path(os.getenv('BACKUP_DIR', '/backup')).resolve()

# 文件名正则
_FULL_PATTERN = re.compile(r'mongo-full-(\d{8})-(\d{4})\.tar\.gz')
_INCR_PATTERN = re.compile(r'mongo-incr-(\d{8})-(\d{4})\.tar\.gz')
_ARCHIVE_PATTERN = re.compile(r'mongo-(full|incr)-(\d{8})-(\d{4})\.tar\.gz')


def _timestamp() -> str:
    return _dt.datetime.now().strftime('%Y%m%d-%H%M')


def _get_week_key(dt: Optional[_dt.datetime] = None) -> str:
    """返回当前时间所属的周一日期字符串，如 '20260907'。

    这是 OSS 目录名和本地子目录名的基准。
    """
    today = dt or _dt.datetime.now()
    monday = today - _dt.timedelta(days=today.weekday())
    return monday.strftime('%Y%m%d')


def _get_config() -> Dict[str, Any]:
    import config
    return {
        'mongodb_uri': config.MONGODB_URI,
        'db_name': config.MONGODB_DB_NAME,
        'bucket': config.BACKUP_OSS_BUCKET,
        'endpoint': config.BACKUP_OSS_ENDPOINT,
        'access_key_id': config.BACKUP_OSS_ACCESS_KEY_ID,
        'access_key_secret': config.BACKUP_OSS_ACCESS_KEY_SECRET,
        'local_retain_days': config.BACKUP_LOCAL_RETAIN_DAYS,
        'oss_retain_weeks': config.BACKUP_OSS_RETAIN_WEEKS,
        'incr_interval_minutes': config.BACKUP_INCR_INTERVAL_MINUTES,
    }


# ============================================================
# MongoDB dump
# ============================================================

def run_mongodump(cfg: Dict[str, Any], with_oplog: bool = True) -> Dict[str, Any]:
    """执行 mongodump，导出业务库。

    Args:
        cfg: 配置
        with_oplog: 是否附带 --oplog（全量备份为 True）

    Returns:
        {'success': bool, 'dump_dir': Path|None, 'message': str}
    """
    if not cfg['mongodb_uri']:
        return {'success': False, 'dump_dir': None, 'message': 'MONGODB_URI 未配置，无法执行备份'}

    ts = _timestamp()
    dump_dir = BACKUP_DIR / f'mongo-full-{ts}'
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if dump_dir.exists():
        shutil.rmtree(dump_dir, ignore_errors=True)

    cmd = [
        'mongodump',
        f'--uri={cfg["mongodb_uri"]}',
        f'--out={dump_dir}',
        '--gzip',
    ]
    if with_oplog:
        cmd.append('--oplog')
        # --oplog 只能用于全实例 dump，不能同时使用 --db
    else:
        cmd.append(f'--db={cfg["db_name"]}')

    logger.info('[BACKUP] 开始执行 mongodump | db=%s | oplog=%s | out=%s',
                cfg['db_name'] if not with_oplog else '(全实例)', with_oplog, dump_dir)
    start_ts = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        return {'success': False, 'dump_dir': None,
                'message': 'mongodump 命令不存在，请确认容器已安装 mongodb-database-tools'}
    except subprocess.TimeoutExpired:
        return {'success': False, 'dump_dir': None, 'message': 'mongodump 执行超时（>1h）'}

    elapsed = time.time() - start_ts
    if proc.returncode != 0:
        shutil.rmtree(dump_dir, ignore_errors=True)
        return {
            'success': False,
            'dump_dir': None,
            'message': f'mongodump 退出码 {proc.returncode}：{proc.stderr.strip()[:1000]}',
        }

    total_size = sum(f.stat().st_size for f in dump_dir.rglob('*') if f.is_file())
    logger.info('[BACKUP] mongodump 完成 | 耗时=%.1fs | 大小=%.2f MB | dir=%s',
                elapsed, total_size / 1024 / 1024, dump_dir)
    return {'success': True, 'dump_dir': dump_dir, 'message': 'mongodump 成功'}


# ============================================================
# 打包
# ============================================================

def archive_dump(dump_dir: Path, archive_name: str) -> Dict[str, Any]:
    """将 dump 目录打包为 tar.gz 并删除原目录。

    Args:
        dump_dir: dump 目录路径
        archive_name: tar.gz 文件名（不含路径）

    Returns:
        {'success': bool, 'archive_path': Path|None, 'message': str}
    """
    archive_path = BACKUP_DIR / archive_name
    logger.info('[BACKUP] 开始打包 | src=%s | dst=%s', dump_dir, archive_path)
    start_ts = time.time()

    try:
        with tarfile.open(archive_path, 'w:gz') as tar:
            tar.add(dump_dir, arcname=dump_dir.name)
    except Exception as err:
        if archive_path.exists():
            archive_path.unlink()
        return {'success': False, 'archive_path': None, 'message': f'打包失败: {err}'}

    elapsed = time.time() - start_ts
    raw_size = sum(f.stat().st_size for f in dump_dir.rglob('*') if f.is_file())
    gz_size = archive_path.stat().st_size
    ratio = (gz_size / raw_size * 100) if raw_size > 0 else 0
    logger.info('[BACKUP] 打包完成 | 耗时=%.1fs | 原始=%.2f MB | 压缩后=%.2f MB | 压缩率=%.1f%%',
                elapsed, raw_size / 1024 / 1024, gz_size / 1024 / 1024, ratio)

    shutil.rmtree(dump_dir, ignore_errors=True)
    logger.info('[BACKUP] 已清理未压缩 dump 目录 | %s', dump_dir)

    return {'success': True, 'archive_path': archive_path, 'message': '打包成功'}


# ============================================================
# OSS 上传
# ============================================================

def upload_to_oss(archive_path: Path, cfg: Dict[str, Any], backup_type: str) -> Dict[str, Any]:
    """将备份 tar.gz 上传到 OSS。

    OSS key 格式：
        全量: mongodb/{week_date}/full/{filename}
        增量: mongodb/{week_date}/incr/{filename}

    Args:
        backup_type: 'full' 或 'incr'
    """
    if not cfg['bucket'] or not cfg['access_key_id'] or not cfg['access_key_secret'] or not cfg['endpoint']:
        return {'success': False, 'oss_key': None, 'message': 'OSS 配置不完整'}

    try:
        import oss2
    except ImportError:
        return {'success': False, 'oss_key': None, 'message': 'oss2 SDK 未安装'}

    week_key = _get_week_key()
    filename = archive_path.name
    oss_key = f'mongodb/{week_key}/{backup_type}/{filename}'

    logger.info('[BACKUP] 开始上传 OSS | bucket=%s | key=%s | file=%s',
                cfg['bucket'], oss_key, archive_path)
    start_ts = time.time()

    try:
        auth = oss2.Auth(cfg['access_key_id'], cfg['access_key_secret'])
        bucket = oss2.Bucket(auth, cfg['endpoint'], cfg['bucket'])

        file_size = archive_path.stat().st_size
        if file_size > 100 * 1024 * 1024:
            oss2.resumable_upload(bucket, oss_key, str(archive_path), num_threads=3)
        else:
            bucket.put_object_from_file(oss_key, str(archive_path))

        # 校验 OSS 文件大小
        oss_meta = bucket.head_object(oss_key)
        if oss_meta.content_length != file_size:
            return {'success': False, 'oss_key': oss_key,
                    'message': f'上传校验失败：本地={file_size} OSS={oss_meta.content_length}'}

    except Exception as err:
        return {'success': False, 'oss_key': oss_key, 'message': f'OSS 上传失败: {err}'}

    elapsed = time.time() - start_ts
    logger.info('[BACKUP] OSS 上传完成 | 耗时=%.1fs | key=%s | 大小=%.2f MB',
                elapsed, oss_key, file_size / 1024 / 1024)
    return {'success': True, 'oss_key': oss_key, 'message': 'OSS 上传成功'}


# ============================================================
# 全量备份（每周一）
# ============================================================

def run_full_backup() -> Dict[str, Any]:
    """执行全量备份：mongodump --oplog → 打包 → 上传 OSS → 清理。

    OSS 路径: mongodb/{monday_date}/full/mongo-full-{ts}.tar.gz
    """
    cfg = _get_config()
    result: Dict[str, Any] = {'success': False, 'message': '', 'archive': None, 'oss_key': None}

    logger.info('[BACKUP] ================ 开始 MongoDB 全量备份 ================')
    overall_start = time.time()

    # 1. mongodump（含 --oplog）
    dump_result = run_mongodump(cfg, with_oplog=True)
    if not dump_result['success']:
        result['message'] = f'mongodump 失败: {dump_result["message"]}'
        logger.error('[BACKUP] %s', result['message'])
        return result

    dump_dir: Path = dump_result['dump_dir']

    # 2. 打包（归档名用 dump 目录名，解压后目录与 tar.gz 文件名前缀一致）
    archive_name = f'{dump_dir.name}.tar.gz'
    archive_result = archive_dump(dump_dir, archive_name)
    if not archive_result['success']:
        result['message'] = f'打包失败: {archive_result["message"]}'
        logger.error('[BACKUP] %s', result['message'])
        return result

    archive_path: Path = archive_result['archive_path']
    result['archive'] = str(archive_path)

    # 3. 上传 OSS
    upload_result = upload_to_oss(archive_path, cfg, backup_type='full')
    if not upload_result['success']:
        result['message'] = f'OSS 上传失败（本地备份已保留）: {upload_result["message"]}'
        logger.error('[BACKUP] 全量备份 OSS 上传失败 | %s', result['message'])
    else:
        result['oss_key'] = upload_result['oss_key']
        result['success'] = True
        result['message'] = '全量备份完成'

    # 4. 清理
    try:
        cleanup_local_backups(cfg)
    except Exception as err:
        logger.warning('[BACKUP] 本地清理异常: %s', err)

    if cfg['bucket'] and cfg['access_key_id']:
        try:
            cleanup_oss_backups(cfg)
        except Exception as err:
            logger.warning('[BACKUP] OSS 清理异常: %s', err)

    total_elapsed = time.time() - overall_start
    logger.info('[BACKUP] ================ 全量备份结束 | 总耗时=%.1fs | 成功=%s ================',
                total_elapsed, result['success'])
    if not result['success']:
        logger.error('[BACKUP] 全量备份失败 | message=%s', result.get('message', ''))
    return result


# ============================================================
# 增量备份（每小时）
# ============================================================

def run_incremental_backup() -> Dict[str, Any]:
    """执行增量备份：读取最近 N 分钟的 oplog.rs 变更 → 打包 → 上传 OSS。

    不执行全量 mongodump，只导出 oplog 变更记录。

    OSS 路径: mongodb/{monday_date}/incr/mongo-incr-{ts}.tar.gz
    """
    from pymongo import MongoClient

    cfg = _get_config()
    result: Dict[str, Any] = {'success': False, 'message': '', 'archive': None, 'oss_key': None}

    if not cfg['mongodb_uri']:
        result['message'] = 'MONGODB_URI 未配置'
        return result

    interval = cfg['incr_interval_minutes']
    logger.info('[BACKUP] ================ 开始 MongoDB 增量备份（近 %d 分钟 oplog） ================', interval)
    overall_start = time.time()

    ts = _timestamp()
    incr_dir = BACKUP_DIR / f'mongo-incr-dump-{ts}'
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if incr_dir.exists():
        shutil.rmtree(incr_dir, ignore_errors=True)

    # 创建 oplog 子目录（与 mongodump --oplog 输出结构一致，方便 mongorestore 识别）
    oplog_dir = incr_dir / 'oplog'
    oplog_dir.mkdir(parents=True)
    oplog_path = oplog_dir / 'oplog.bson'

    doc_count = 0
    client = None
    try:
        client = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
        local_db = client['local']
        oplog = local_db['oplog.rs']

        # 计算时间范围
        now = _dt.datetime.now()
        since = now - _dt.timedelta(minutes=interval)

        # MongoDB oplog ts 是 bson.timestamp.Timestamp (time, inc)
        from bson import Timestamp as BsonTimestamp
        since_ts = BsonTimestamp(int(since.timestamp()), 0)

        logger.info('[BACKUP] 查询 oplog | since=%s | ts=%s',
                    since.strftime('%Y-%m-%d %H:%M:%S'), since_ts)

        cursor = oplog.find({'ts': {'$gte': since_ts}}).sort('ts', 1)

        total_bytes = 0
        from bson import encode as bson_encode
        with open(oplog_path, 'wb') as f:
            for doc in cursor:
                raw = bson_encode(doc)
                f.write(raw)
                doc_count += 1
                total_bytes += len(raw)

        elapsed = time.time() - overall_start
        if doc_count == 0:
            logger.info('[BACKUP] oplog 无变更记录 | 耗时=%.1fs | 跳过打包', elapsed)
            shutil.rmtree(incr_dir, ignore_errors=True)
            result['success'] = True
            result['message'] = '无变更，跳过增量备份'
            return result

        logger.info('[BACKUP] oplog 导出完成 | 耗时=%.1fs | 文档数=%d | 大小=%.2f MB',
                    elapsed, doc_count, total_bytes / 1024 / 1024)

    except Exception as err:
        shutil.rmtree(incr_dir, ignore_errors=True)
        result['message'] = f'oplog 导出失败: {err}'
        logger.error('[BACKUP] %s', result['message'])
        return result
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass

    # 2. 打包
    archive_name = f'mongo-incr-{ts}.tar.gz'
    archive_result = archive_dump(incr_dir, archive_name)
    if not archive_result['success']:
        result['message'] = f'打包失败: {archive_result["message"]}'
        logger.error('[BACKUP] %s', result['message'])
        return result

    archive_path: Path = archive_result['archive_path']
    result['archive'] = str(archive_path)

    # 3. 上传 OSS
    upload_result = upload_to_oss(archive_path, cfg, backup_type='incr')
    if not upload_result['success']:
        result['message'] = f'OSS 上传失败（本地备份已保留）: {upload_result["message"]}'
        logger.error('[BACKUP] 增量备份 OSS 上传失败 | %s', result['message'])
    else:
        result['oss_key'] = upload_result['oss_key']
        result['success'] = True
        result['message'] = '增量备份完成'

    # 4. 清理
    try:
        cleanup_local_backups(cfg)
    except Exception as err:
        logger.warning('[BACKUP] 本地清理异常: %s', err)

    if cfg['bucket'] and cfg['access_key_id']:
        try:
            cleanup_oss_backups(cfg)
        except Exception as err:
            logger.warning('[BACKUP] OSS 清理异常: %s', err)

    total_elapsed = time.time() - overall_start
    logger.info('[BACKUP] ================ 增量备份结束 | 总耗时=%.1fs | 成功=%s | oplog文档数=%d ================',
                total_elapsed, result['success'], doc_count)
    if not result['success']:
        logger.error('[BACKUP] 增量备份失败 | message=%s', result.get('message', ''))
    return result


# ============================================================
# 清理
# ============================================================

def cleanup_local_backups(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """清理本地旧备份 tar.gz（保留最近 N 天）。"""
    retain_days = cfg['local_retain_days']
    if retain_days <= 0:
        return {'success': True, 'deleted': 0, 'message': '本地保留天数<=0，不清理'}

    cutoff = _dt.datetime.now() - _dt.timedelta(days=retain_days)
    deleted = 0

    if not BACKUP_DIR.exists():
        return {'success': True, 'deleted': 0, 'message': '备份目录不存在'}

    for item in BACKUP_DIR.iterdir():
        if not item.is_file() or not (item.name.endswith('.tar.gz') or item.name.endswith('.tgz')):
            continue
        # 匹配全量或增量文件名
        match = _ARCHIVE_PATTERN.match(item.name)
        if not match:
            continue
        date_str = match.group(2)
        try:
            backup_date = _dt.datetime.strptime(date_str, '%Y%m%d')
        except ValueError:
            continue
        if backup_date < cutoff:
            try:
                size_mb = item.stat().st_size / 1024 / 1024
                item.unlink()
                deleted += 1
                logger.info('[BACKUP] 清理本地旧备份 | %s (%.2f MB)', item.name, size_mb)
            except Exception as err:
                logger.warning('[BACKUP] 删除本地备份失败 | %s | %s', item.name, err)

    logger.info('[BACKUP] 本地清理完成 | 删除=%d 个 | 保留天数=%d', deleted, retain_days)
    return {'success': True, 'deleted': deleted, 'message': f'清理本地备份 {deleted} 个'}


def cleanup_oss_backups(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """清理 OSS 上旧的备份目录。

    策略：保留最近 BACKUP_OSS_RETAIN_WEEKS 个"周一"目录，超出的一整个目录删除。
    目录结构: mongodb/YYYYMMDD/full/... 和 mongodb/YYYYMMDD/incr/...

    清理算法：
        1. 列举 mongodb/ 下所有子目录（YYYYMMDD 格式）
        2. 按日期排序，保留最近 N 个
        3. 第 N+1 及更早的：整个目录 delete（含 full/ 和 incr/）
    """
    if not cfg['bucket'] or not cfg['access_key_id'] or not cfg['access_key_secret'] or not cfg['endpoint']:
        return {'success': False, 'deleted': 0, 'message': 'OSS 配置不完整，跳过清理'}

    try:
        import oss2
    except ImportError:
        return {'success': False, 'deleted': 0, 'message': 'oss2 SDK 未安装'}

    retain_weeks = cfg['oss_retain_weeks']
    if retain_weeks <= 0:
        return {'success': True, 'deleted': 0, 'message': 'OSS 保留周数<=0，不清理'}

    now = _dt.datetime.now()
    # 计算最早的"保留周一"日期
    current_monday = now - _dt.timedelta(days=now.weekday())
    cutoff_monday = current_monday - _dt.timedelta(weeks=retain_weeks - 1)

    try:
        auth = oss2.Auth(cfg['access_key_id'], cfg['access_key_secret'])
        bucket = oss2.Bucket(auth, cfg['endpoint'], cfg['bucket'])

        # 收集 mongodb/ 下所有 YYYYMMDD 目录
        week_dirs: List[str] = []
        for obj in oss2.ObjectIterator(bucket, prefix='mongodb/', delimiter='/'):
            # 使用 delimiter='/' 可以获取 common prefixes，
            # 但 oss2.ObjectIterator 可能不直接支持。
            # 用笨办法：遍历所有对象，从 key 提取目录名
            key = obj.key
            # key 格式 mongodb/YYYYMMDD/full/... 或 mongodb/YYYYMMDD/incr/...
            parts = key.split('/')
            if len(parts) >= 3:
                dir_name = parts[1]  # YYYYMMDD
                if dir_name.isdigit() and len(dir_name) == 8 and dir_name not in week_dirs:
                    week_dirs.append(dir_name)

        week_dirs.sort()

        # 计算需要删除的目录
        to_delete = []
        for d in week_dirs:
            try:
                dir_date = _dt.datetime.strptime(d, '%Y%m%d')
            except ValueError:
                continue
            if dir_date < cutoff_monday:
                to_delete.append(d)

        if not to_delete:
            logger.info('[BACKUP] OSS 无需清理 | 保留周数=%d | 现有目录=%s | 截断日期=%s',
                        retain_weeks, week_dirs, cutoff_monday.strftime('%Y%m%d'))
            return {'success': True, 'deleted': 0, 'message': 'OSS 无需清理'}

        deleted_count = 0
        for d in to_delete:
            prefix = f'mongodb/{d}/'
            # 删除该目录下所有对象
            deleted_objects = 0
            for obj in oss2.ObjectIterator(bucket, prefix=prefix):
                try:
                    bucket.delete_object(obj.key)
                    deleted_objects += 1
                except Exception as err:
                    logger.warning('[BACKUP] 删除 OSS 对象失败 | key=%s | %s', obj.key, err)

            logger.info('[BACKUP] 清理 OSS 旧周期目录 | %s | 删除对象数=%d', d, deleted_objects)
            deleted_count += 1

        logger.info('[BACKUP] OSS 清理完成 | 删除=%d 个周期目录 | 保留周数=%d | 保留目录=%s',
                    deleted_count, retain_weeks,
                    [d for d in week_dirs if d not in to_delete])
        return {'success': True, 'deleted': deleted_count,
                'message': f'清理 OSS 周期目录 {deleted_count} 个'}

    except Exception as err:
        return {'success': False, 'deleted': 0, 'message': f'OSS 清理异常: {err}'}