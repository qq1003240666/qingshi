#!/usr/bin/env python3
"""从 OSS 恢复 MongoDB 备份（全量+增量），统一安全模式。

流程：
    1. 列出 OSS 周目录（时间点）→ 用户选择
    2. 下载该周的全量 + 所有增量备份文件
    3. 全量恢复到临时库（默认 qingshi_bak）+ 逐个增量回放
    4. 数据比对：生产库 vs 临时库（文档数 + 索引定义）
    5. 用户确认
    6. 库名替换：临时库 renameCollection → 生产库
    7. 可选保留旧库（--keep-old）

使用方式（在 qingshi_work 容器内 /app 目录下执行）：
    # 交互模式（推荐）
    python scripts/restore_from_oss.py

    # 跳过确认
    python scripts/restore_from_oss.py --yes

    # 恢复后保留旧库
    python scripts/restore_from_oss.py --keep-old

    # 跳过恢复前快照
    python scripts/restore_from_oss.py --no-snapshot

    # 指定临时库名
    python scripts/restore_from_oss.py --target-db my_bak

    # 恢复指定文件（跳过周目录选择）
    python scripts/restore_from_oss.py --restore mongo-full-20260907-0000.tar.gz
"""
import os
import sys
import argparse
import shutil
import tarfile
import datetime as _dt
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional

# ---- 让脚本无论从哪个 cwd 启动都能正确 import 同目录的 config 和 utils ----
# 本脚本位于 backend/scripts/ 下，需要向上一级到 backend/
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
PROJECT_ROOT = BACKEND_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(BACKEND_ROOT)

from utils.logging_utils import setup_logging, get_rotating_file_logger  # noqa: E402

setup_logging()
# 恢复日志单独写入 logs/restore.log
logger = get_rotating_file_logger('RESTORE', 'restore.log')


def _load_config() -> Dict[str, Any]:
    import config
    return {
        'mongodb_uri': config.MONGODB_URI,
        'db_name': config.MONGODB_DB_NAME,
        'bucket': config.BACKUP_OSS_BUCKET,
        'endpoint': config.BACKUP_OSS_ENDPOINT,
        'access_key_id': config.BACKUP_OSS_ACCESS_KEY_ID,
        'access_key_secret': config.BACKUP_OSS_ACCESS_KEY_SECRET,
    }


# 备份文件存放目录（容器内由 docker-compose 挂载到 /backup）
BACKUP_DIR = Path(os.getenv('BACKUP_DIR', '/backup')).resolve()


def _get_bucket(cfg: Dict[str, Any]):
    import oss2
    auth = oss2.Auth(cfg['access_key_id'], cfg['access_key_secret'])
    return oss2.Bucket(auth, cfg['endpoint'], cfg['bucket'])


def list_oss_week_dirs(cfg: Dict[str, Any]) -> List[str]:
    """列出 OSS mongodb/ 下所有周目录（YYYYMMDD 格式），按日期倒序。"""
    import oss2
    bucket = _get_bucket(cfg)
    dirs: List[str] = []
    for obj in oss2.ObjectIterator(bucket, prefix='mongodb/'):
        key = obj.key
        parts = key.split('/')
        if len(parts) >= 3:
            dir_name = parts[1]
            if dir_name.isdigit() and len(dir_name) == 8 and dir_name not in dirs:
                dirs.append(dir_name)
    dirs.sort(reverse=True)
    return dirs


def list_oss_files_in_week(cfg: Dict[str, Any], week_dir: str) -> Dict[str, List[Dict[str, Any]]]:
    """列出 OSS 上指定周目录下的 full 和 incr 文件。

    Returns:
        {'full': [...], 'incr': [...]}，各列表元素含 key/filename/size_mb/last_modified
    """
    import oss2
    bucket = _get_bucket(cfg)
    result: Dict[str, List[Dict[str, Any]]] = {'full': [], 'incr': []}
    prefix = f'mongodb/{week_dir}/'
    for obj in oss2.ObjectIterator(bucket, prefix=prefix):
        key = obj.key
        filename = key.split('/')[-1]
        if not filename.endswith('.tar.gz'):
            continue
        info = {
            'key': key,
            'filename': filename,
            'size_mb': round(obj.size / 1024 / 1024, 2),
            'last_modified': obj.last_modified,
        }
        if '/full/' in key:
            result['full'].append(info)
        elif '/incr/' in key:
            result['incr'].append(info)
    # 文件名含时间戳，倒序即最新在前
    result['full'].sort(key=lambda x: x['filename'], reverse=True)
    result['incr'].sort(key=lambda x: x['filename'], reverse=True)
    return result


def list_oss_backups(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """列出 OSS 上所有 tar.gz 备份文件（兼容旧接口）。"""
    import oss2
    bucket = _get_bucket(cfg)
    backups: List[Dict[str, Any]] = []
    for obj in oss2.ObjectIterator(bucket, prefix='mongodb/'):
        key = obj.key
        filename = key.split('/')[-1]
        if not filename.endswith('.tar.gz'):
            continue
        backups.append({
            'key': key,
            'filename': filename,
            'size_mb': round(obj.size / 1024 / 1024, 2),
            'last_modified': obj.last_modified,
        })
    backups.sort(key=lambda x: x['filename'], reverse=True)
    return backups


def list_local_backups(backup_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """列出本地 BACKUP_DIR 下所有 tar.gz 备份文件，按文件名倒序排列。

    Args:
        backup_type: 'full' 只列全量, 'incr' 只列增量, None 全部
    """
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backups: List[Dict[str, Any]] = []
    for f in BACKUP_DIR.iterdir():
        if not f.is_file():
            continue
        if not f.name.endswith('.tar.gz') and not f.name.endswith('.tgz'):
            continue
        if f.name.startswith('snapshot-'):
            continue
        if backup_type == 'full' and not f.name.startswith('mongo-full-'):
            continue
        if backup_type == 'incr' and not f.name.startswith('mongo-incr-'):
            continue
        stat = f.stat()
        backups.append({
            'filename': f.name,
            'path': str(f),
            'size_mb': round(stat.st_size / 1024 / 1024, 2),
            'last_modified': int(stat.st_mtime),
        })
    backups.sort(key=lambda x: x['filename'], reverse=True)
    return backups


def download_from_oss_by_key(cfg: Dict[str, Any], oss_key: str, local_name: str) -> Optional[Path]:
    """按 OSS key 下载文件到 BACKUP_DIR。"""
    import oss2
    bucket = _get_bucket(cfg)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    local_path = BACKUP_DIR / local_name

    logger.info('[RESTORE] 开始下载 | oss_key=%s | local=%s', oss_key, local_path)
    try:
        bucket.get_object_to_file(oss_key, str(local_path))
    except Exception as err:
        logger.error('[RESTORE] 下载失败: %s', err)
        if local_path.exists():
            local_path.unlink()
        return None

    logger.info('[RESTORE] 下载完成 | %s (%.2f MB)', local_name, local_path.stat().st_size / 1024 / 1024)
    return local_path


def download_from_oss(cfg: Dict[str, Any], filename: str) -> Optional[Path]:
    """从 OSS 下载指定文件名（兼容旧接口，查找任何位置）。"""
    import oss2
    bucket = _get_bucket(cfg)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    local_path = BACKUP_DIR / filename

    oss_key = None
    for obj in oss2.ObjectIterator(bucket, prefix='mongodb/'):
        if obj.key.endswith(filename):
            oss_key = obj.key
            break

    if not oss_key:
        logger.error('[RESTORE] OSS 上未找到文件: %s', filename)
        return None

    return download_from_oss_by_key(cfg, oss_key, filename)


def replay_oplog(oplog_dir: Path, cfg: Dict[str, Any]) -> bool:
    """回放 oplog.bson 到数据库。

    兼容两代 mongorestore：
      - 旧版：--oplogReplay --dir <dir>
      - 新版（100.10+ 移除 --oplogReplay）：--dir <dir> --oplogFile=<oplog.bson>
    先试旧参数，遇到 unknown option / unrecognized 再自动改用新参数。
    """
    oplog_file = oplog_dir / 'oplog.bson'
    if not oplog_file.exists():
        logger.warning('[RESTORE] oplog.bson 不存在，跳过回放: %s', oplog_dir)
        return True   # 不是错误，可能增量备份时无可写数据

    base = ['mongorestore', f'--uri={cfg["mongodb_uri"]}']
    attempts = [
        ('legacy --oplogReplay', base + ['--oplogReplay', '--dir', str(oplog_dir)]),
        ('new --oplogFile', base + ['--dir', str(oplog_dir), f'--oplogFile={oplog_file}']),
    ]

    for idx, (label, cmd) in enumerate(attempts):
        logger.info('[RESTORE] 回放 oplog（%s）| dir=%s', label, oplog_dir)
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        except FileNotFoundError:
            logger.error('[RESTORE] mongorestore 命令不存在')
            return False
        except subprocess.TimeoutExpired:
            logger.error('[RESTORE] oplog 回放超时')
            return False

        if proc.returncode == 0:
            logger.info('[RESTORE] oplog 回放完成（%s）', label)
            return True

        stderr = (proc.stderr or '').strip()
        if idx == 0 and any(k in stderr for k in ('unknown option', 'unrecognized', 'unknown flag')):
            logger.warning('[RESTORE] 当前 mongorestore 不支持 --oplogReplay，改用 --oplogFile 重试')
            continue

        logger.error('[RESTORE] oplog 回放失败（%s）: %s', label, stderr[:1000])
        return False

    return False


def snapshot_current_db(cfg: Dict[str, Any]) -> Optional[Path]:
    """恢复前对当前库做快照（mongodump），作为回滚点。"""
    ts = _dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    snapshot_dir = BACKUP_DIR / f'snapshot-before-restore-{ts}'
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    cmd = [
        'mongodump',
        f'--uri={cfg["mongodb_uri"]}',
        f'--db={cfg["db_name"]}',
        f'--out={snapshot_dir}',
        '--gzip',
    ]
    logger.info('[RESTORE] 创建恢复前快照 | out=%s', snapshot_dir)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        logger.error('[RESTORE] mongodump 命令不存在，无法创建快照')
        return None
    except subprocess.TimeoutExpired:
        logger.error('[RESTORE] 快照创建超时')
        return None

    if proc.returncode != 0:
        logger.error('[RESTORE] 快照创建失败: %s', proc.stderr.strip()[:500])
        shutil.rmtree(snapshot_dir, ignore_errors=True)
        return None

    # 打包快照
    archive_path = snapshot_dir.with_suffix('.tar.gz')
    with tarfile.open(archive_path, 'w:gz') as tar:
        tar.add(snapshot_dir, arcname=snapshot_dir.name)
    shutil.rmtree(snapshot_dir, ignore_errors=True)

    logger.info('[RESTORE] 快照已保存 | %s (%.2f MB)', archive_path.name, archive_path.stat().st_size / 1024 / 1024)
    return archive_path


def restore_backup(archive_path: Path, cfg: Dict[str, Any], drop: bool = True,
                   target_db: Optional[str] = None) -> bool:
    """解压并恢复备份到数据库。

    Args:
        archive_path: 备份 tar.gz 路径
        cfg: 配置
        drop: 是否恢复前删现有集合
        target_db: 目标库名（默认 cfg['db_name']，safe 模式传入临时库名）
    """
    db_name = target_db or cfg['db_name']
    archive_stem = archive_path.name
    if archive_stem.endswith('.tar.gz'):
        extract_name = archive_stem[:-len('.tar.gz')]
    elif archive_stem.endswith('.tgz'):
        extract_name = archive_stem[:-len('.tgz')]
    else:
        extract_name = archive_path.stem
    extract_dir = BACKUP_DIR / extract_name
    if extract_dir.exists():
        shutil.rmtree(extract_dir)

    logger.info('[RESTORE] 解压备份 | %s -> %s', archive_path.name, extract_dir)
    try:
        with tarfile.open(archive_path, 'r:gz') as tar:
            tar.extractall(BACKUP_DIR)
    except Exception as err:
        logger.error('[RESTORE] 解压失败: %s', err)
        return False

    # 自动查找实际解压目录（处理备份打包 arcname 与文件名不一致的情况）
    if not extract_dir.exists():
        # 扫描 BACKUP_DIR 下包含 db_name 子目录的最近目录
        candidates = []
        for child in BACKUP_DIR.iterdir():
            if not child.is_dir():
                continue
            if (child / cfg['db_name']).is_dir():
                candidates.append((child.stat().st_mtime, child))
        if candidates:
            # 取最近修改的
            candidates.sort(reverse=True)
            extract_dir = candidates[0][1]
            logger.info('[RESTORE] 自动匹配解压目录: %s', extract_dir)
        else:
            logger.error('[RESTORE] 解压后未找到包含 %s 子目录的目录', cfg['db_name'])
            return False

    # 找到备份中的业务库目录
    src_db_dir = extract_dir / cfg['db_name']
    if not src_db_dir.exists():
        subdirs = [d for d in extract_dir.iterdir() if d.is_dir()]
        if len(subdirs) == 1:
            src_db_dir = subdirs[0]
        else:
            logger.error('[RESTORE] 无法在解压目录中找到数据库目录: %s', extract_dir)
            return False

    # 目标库名不同时，用 --nsFrom/--nsTo 做命名空间映射
    # 注意：--oplog 全量备份的 dump 目录包含多个 DB 子目录，
    # --nsFrom/--nsTo 需要传 extract_dir（父目录），--db 需要传 src_db_dir
    cmd = [
        'mongorestore',
        f'--uri={cfg["mongodb_uri"]}',
        '--gzip',
    ]
    if drop:
        cmd.append('--drop')
    if db_name != cfg['db_name']:
        cmd.append(f'--nsFrom={cfg["db_name"]}.*')
        cmd.append(f'--nsTo={db_name}.*')
        # 🔴 必须限定只恢复源库：全量备份是 mongodump --oplog（整实例），
        #    解压目录里可能同时存在其它库（如历史遗留的 qingshi_bak），
        #    不限定时会出现 destination conflict：
        #      qingshi_pro.x => qingshi_bak.x  与  qingshi_bak.x => qingshi_bak.x 撞车
        cmd.append(f'--nsInclude={cfg["db_name"]}.*')
        # nsFrom/nsTo 模式：传 extract_dir（父目录，可能含多个 DB 子目录）
        cmd.append(str(extract_dir))
    else:
        cmd.append(f'--db={db_name}')
        cmd.append(str(src_db_dir))

    logger.info('[RESTORE] 开始 mongorestore | src_db=%s | target_db=%s | drop=%s',
                cfg['db_name'], db_name, drop)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    except FileNotFoundError:
        logger.error('[RESTORE] mongorestore 命令不存在')
        return False
    except subprocess.TimeoutExpired:
        logger.error('[RESTORE] mongorestore 超时')
        return False

    if proc.returncode != 0:
        logger.error('[RESTORE] mongorestore 失败: %s', proc.stderr.strip()[:1000])
        return False

    logger.info('[RESTORE] mongorestore 完成 | target_db=%s', db_name)
    return True


def _rewrite_oplog_namespace(oplog_path: Path, from_ns: str, to_ns: str) -> Path:
    """改写 oplog.bson 中的命名空间，将 from_ns.* 替换为 to_ns.*。

    这样增量 oplog 才能回放到临时库而非生产库。

    Returns:
        改写后的 oplog 路径（覆盖原文件）
    """
    from bson import decode_all, encode as bson_encode
    raw = oplog_path.read_bytes()
    docs = decode_all(raw)
    count = 0
    for doc in docs:
        ns = doc.get('ns', '')
        if ns.startswith(from_ns + '.'):
            doc['ns'] = to_ns + ns[len(from_ns):]
            count += 1
        # 处理 ui 字段（oplog 中的 uuid 索引引用，来自 from_ns 的集合）
        ui = doc.get('ui')
        if ui is not None and ns.startswith(from_ns + '.'):
            # ui 是集合 UUID，跨库 rename 后需要保留以正确匹配
            pass
    rewritten = b''
    for doc in docs:
        rewritten += bson_encode(doc)
    oplog_path.write_bytes(rewritten)
    logger.info('[RESTORE] oplog 命名空间改写完成 | %s → %s | 改写=%d 条',
                from_ns, to_ns, count)
    return oplog_path


def swap_databases(cfg: Dict[str, Any], from_db: str, to_db: str) -> bool:
    """将 from_db 的所有集合通过 renameCollection 搬到 to_db（先删 to_db 同名集合）。

    这是元数据级操作，速度快（不涉及数据拷贝）。

    Args:
        cfg: 配置
        from_db: 源库名（如 qingshi_bak）
        to_db: 目标库名（如 qingshi）

    Returns:
        是否成功
    """
    from pymongo import MongoClient
    from pymongo.errors import CollectionInvalid
    client = None
    try:
        client = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
        from_db_conn = client[from_db]
        to_db_conn = client[to_db]
        admin_db = client['admin']

        collections = from_db_conn.list_collection_names()
        if not collections:
            logger.warning('[RESTORE] swap: 源库 %s 下没有集合', from_db)
            return False

        success_count = 0
        fail_count = 0
        for coll_name in collections:
            from_ns = f'{from_db}.{coll_name}'
            to_ns = f'{to_db}.{coll_name}'
            try:
                admin_db.command('renameCollection', from_ns, to=to_ns, dropTarget=True)
                success_count += 1
                logger.info('[RESTORE] swap: %s -> %s', from_ns, to_ns)
            except CollectionInvalid:
                # 目标集合不存在，先创建再重命名（renameCollection 要求目标存在才能 dropTarget）
                try:
                    to_db_conn.create_collection(coll_name)
                    admin_db.command('renameCollection', from_ns, to=to_ns, dropTarget=True)
                    success_count += 1
                    logger.info('[RESTORE] swap: %s -> %s (auto-created)', from_ns, to_ns)
                except Exception as err:
                    fail_count += 1
                    logger.error('[RESTORE] swap 失败: %s -> %s | %s', from_ns, to_ns, err)
            except Exception as err:
                fail_count += 1
                logger.error('[RESTORE] swap 失败: %s -> %s | %s', from_ns, to_ns, err)

        logger.info('[RESTORE] swap 完成 | %s -> %s | 成功=%d 失败=%d',
                    from_db, to_db, success_count, fail_count)
        return fail_count == 0
    except Exception as err:
        logger.error('[RESTORE] swap 异常: %s', err)
        return False
    finally:
        if client:
            try:
                client.close()
            except Exception:
                pass


def list_collections_with_counts(cfg: Dict[str, Any], stage: str = '',
                                  db_override: Optional[str] = None) -> Optional[Dict[str, int]]:
    """连接数据库并列出每个集合的文档数。

    Args:
        cfg: 配置
        stage: 阶段标签
        db_override: 指定库名（默认 cfg['db_name']）

    Returns:
        {集合名: 文档数} 字典；连接失败返回 None
    """
    from pymongo import MongoClient
    db_name = db_override or cfg['db_name']
    tag = f'[{stage}] ' if stage else ''
    try:
        client = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
        db = client[db_name]
        collections = db.list_collection_names()
        result: Dict[str, int] = {}
        header = f'====== {stage}集合文档数统计 ({db_name}) ======' if stage else f'====== 集合文档数统计 ({db_name}) ======'
        print(header)
        logger.info('[RESTORE] %s%s', tag, header)
        total_docs = 0
        for coll_name in sorted(collections):
            count = db[coll_name].count_documents({})
            result[coll_name] = count
            print(f'  {coll_name:<40} {count} 条')
            logger.info('[RESTORE]   %-40s %d 条', coll_name, count)
        print(f'====== 合计：{len(result)} 个集合，{total_docs} 条文档 ======')
        logger.info('[RESTORE] ====== 合计：%d 个集合，%d 条文档 ======', len(result), total_docs)
        return result
    except Exception as err:
        print(f'[错误] {tag}数据库访问失败 ({db_name}): {err}')
        logger.error('[RESTORE] %s数据库访问失败 (%s): %s', tag, db_name, err)
        return None
    finally:
        try:
            client.close()
        except Exception:
            pass


def list_indexes(cfg: Dict[str, Any], stage: str = '') -> Optional[Dict[str, List[Dict[str, Any]]]]:
    """读取当前库所有集合的索引定义。

    Args:
        cfg: 配置
        stage: 阶段标签（'恢复前' / '恢复后'），仅用于日志

    Returns:
        {集合名: [索引定义列表]} 字典；连接失败返回 None
    """
    from pymongo import MongoClient
    tag = f'[{stage}] ' if stage else ''
    try:
        client = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
        db = client[cfg['db_name']]
        collections = db.list_collection_names()
        result: Dict[str, List[Dict[str, Any]]] = {}
        total_indexes = 0
        for coll_name in sorted(collections):
            idx_list = list(db[coll_name].list_indexes())
            # 标准化：去掉 ns 字段（包含库名.集合名，恢复后会变化），方便前后对比
            normalized = []
            for idx in idx_list:
                idx_copy = {k: v for k, v in idx.items() if k not in ('ns', 'v')}
                normalized.append(idx_copy)
            result[coll_name] = normalized
            total_indexes += len(normalized)
        logger.info('[RESTORE] %s读取索引完成 | 集合数=%d | 索引总数=%d', tag, len(result), total_indexes)
        return result
    except Exception as err:
        print(f'[错误] {tag}读取索引失败: {err}')
        logger.error('[RESTORE] %s读取索引失败: %s', tag, err)
        return None
    finally:
        try:
            client.close()
        except Exception:
            pass


def dump_current_indexes(cfg: Dict[str, Any]) -> Optional[tuple]:
    """恢复前导出当前库的索引定义到 JSON 文件，作为对比基准。

    Returns:
        (索引 JSON 文件路径, 索引 dict)；失败返回 None
    """
    import json
    ts = _dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    indexes_path = BACKUP_DIR / f'indexes-before-restore-{ts}.json'

    indexes_data = list_indexes(cfg, stage='恢复前')
    if indexes_data is None:
        return None

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with open(indexes_path, 'w', encoding='utf-8') as f:
            json.dump(indexes_data, f, ensure_ascii=False, indent=2, default=str)
        print(f'已导出当前索引定义: {indexes_path}')
        logger.info('[RESTORE] 已导出当前索引定义: %s', indexes_path)
        return (indexes_path, indexes_data)
    except Exception as err:
        print(f'[错误] 导出索引定义失败: {err}')
        logger.error('[RESTORE] 导出索引定义失败: %s', err)
        return None


def _normalize_extended_json(obj):
    """递归把 MongoDB Extended JSON 特殊类型转成普通 Python 值。

    mongodump 的 metadata.json 用 Extended JSON 格式，例如：
        {"$numberInt": "1"}  -> 1
        {"$numberLong": "1"} -> 1
        {"$oid": "..."}      -> "..."

    转换后才能和 pymongo list_indexes() 读出来的原生 Python 值对比。
    """
    if isinstance(obj, dict):
        # 处理 Extended JSON 类型标记
        if len(obj) == 1:
            key = next(iter(obj))
            val = obj[key]
            if key in ('$numberInt', '$numberLong', '$numberDouble'):
                try:
                    return int(val) if '.' not in str(val) else float(val)
                except Exception:
                    return val
            if key == '$oid':
                return str(val)
            if key == '$date':
                return str(val)
            if key == '$timestamp':
                return str(val)
            if key in ('$true', '$false'):
                return val
            if key == '$regularExpression':
                return val.get('pattern', '') if isinstance(val, dict) else str(val)
        # 普通字典，递归处理
        return {k: _normalize_extended_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_extended_json(item) for item in obj]
    return obj


def read_backup_indexes(archive_path: Path, db_name: str) -> Optional[Dict[str, List[Dict[str, Any]]]]:
    """从备份 tar.gz 读取每个集合的索引定义（只读 metadata，不解压数据文件）。

    mongodump --gzip 输出结构：
        mongo-<ts>/qingshi/<collection>.bson.gz       （数据，已 gzip 压缩）
        mongo-<ts>/qingshi/<collection>.metadata.json （元信息，未压缩）

    注意：mongodump --gzip 只压缩 .bson，metadata.json 保持明文。
    但旧版 mongodump 或某些参数可能产生 .metadata.json.gz，这里两种都兼容。

    metadata.json 结构（Extended JSON 格式）：
        {"options": {}, "indexes": [{"v":2,"key":{"_id":{"$numberInt":"1"}},"name":"_id_"}, ...]}

    Returns:
        {集合名: [索引定义列表]} 字典；读取失败返回 None
    """
    import gzip
    import json
    result: Dict[str, List[Dict[str, Any]]] = {}
    try:
        with tarfile.open(archive_path, 'r:gz') as tar:
            for member in tar.getmembers():
                if not member.isfile():
                    continue
                # 兼容 .metadata.json 和 .metadata.json.gz 两种命名
                name = member.name
                if not (name.endswith('.metadata.json') or name.endswith('.metadata.json.gz')):
                    continue
                # 提取集合名
                basename = name.split('/')[-1]
                if basename.endswith('.metadata.json.gz'):
                    coll_name = basename[:-len('.metadata.json.gz')]
                    is_gzipped = True
                elif basename.endswith('.metadata.json'):
                    coll_name = basename[:-len('.metadata.json')]
                    is_gzipped = False
                else:
                    continue
                f = tar.extractfile(member)
                if f is None:
                    continue
                try:
                    raw = f.read()
                    if is_gzipped:
                        raw = gzip.decompress(raw)
                    content = raw.decode('utf-8')
                    meta = json.loads(content)
                except Exception as err:
                    logger.warning('[RESTORE] 解析 metadata 失败: %s | %s', name, err)
                    continue
                indexes = meta.get('indexes', []) or []
                # 标准化：去掉 v/ns 字段；转换 Extended JSON 类型为原生 Python 值
                normalized = []
                for idx in indexes:
                    idx_copy = {k: v for k, v in idx.items() if k not in ('v', 'ns')}
                    idx_copy = _normalize_extended_json(idx_copy)
                    normalized.append(idx_copy)
                result[coll_name] = normalized
        logger.info('[RESTORE] 读取备份索引完成 | 集合数=%d | 备份=%s', len(result), archive_path.name)
        return result
    except Exception as err:
        print(f'[错误] 读取备份索引失败: {err}')
        logger.error('[RESTORE] 读取备份索引失败: %s', err)
        return None


def pre_compare_indexes(current_indexes: Optional[Dict[str, List[Dict[str, Any]]]],
                        backup_indexes: Optional[Dict[str, List[Dict[str, Any]]]]) -> bool:
    """恢复前对比当前索引与备份里的索引，预览恢复后的索引变化。

    Returns:
        True 表示无差异或用户确认继续；False 表示用户取消或有致命错误
    """
    import json
    print('\n================ 恢复前索引预对比 ================')
    logger.info('[RESTORE] ================ 恢复前索引预对比 ================')

    if current_indexes is None and backup_indexes is None:
        print('当前索引和备份索引均无法读取，跳过预对比')
        logger.warning('[RESTORE] 当前索引和备份索引均无法读取')
        return True
    if current_indexes is None:
        print('当前索引无法读取，仅展示备份索引')
        logger.warning('[RESTORE] 当前索引无法读取，仅展示备份索引')
        return True
    if backup_indexes is None:
        print('备份索引无法读取，跳过预对比（继续恢复后仍有恢复后校验）')
        logger.warning('[RESTORE] 备份索引无法读取，跳过预对比')
        return True

    def _index_signature(idx_list: List[Dict[str, Any]]) -> set:
        return {json.dumps(idx, ensure_ascii=False, sort_keys=True, default=str) for idx in idx_list}

    # 恢复后（--drop）索引会变成备份里的索引定义
    # 当前有但备份没有的 = 恢复后会丢失
    # 当前没有但备份有的 = 恢复后会新增
    current_names = set(current_indexes.keys())
    backup_names = set(backup_indexes.keys())
    all_names = sorted(current_names | backup_names)

    will_lose: List[str] = []      # 恢复后会丢失的索引
    will_gain: List[str] = []      # 恢复后会新增的索引
    total_current = 0
    total_backup = 0
    has_diff = False

    for name in all_names:
        c_list = current_indexes.get(name, [])
        b_list = backup_indexes.get(name, [])
        total_current += len(c_list)
        total_backup += len(b_list)

        c_sigs = _index_signature(c_list)
        b_sigs = _index_signature(b_list)

        if c_sigs == b_sigs:
            print(f'  {name:<40} {len(b_list)} 个索引（恢复后不变）')
            logger.info('[RESTORE]   %-40s %d 个索引（恢复后不变）', name, len(b_list))
        else:
            has_diff = True
            only_current = c_sigs - b_sigs
            only_backup = b_sigs - c_sigs
            if only_current:
                will_lose.append(name)
                print(f'- {name:<39} 恢复后将丢失 | {len(only_current)} 个索引')
                for sig in sorted(only_current):
                    print(f'    将丢失: {sig}')
                    logger.info('[RESTORE]     将丢失: %s | %s', name, sig)
            if only_backup:
                will_gain.append(name)
                print(f'+ {name:<39} 恢复后将新增 | {len(only_backup)} 个索引')
                for sig in sorted(only_backup):
                    print(f'    将新增: {sig}')
                    logger.info('[RESTORE]     将新增: %s | %s', name, sig)

    print(f'------ 当前 {total_current} 个索引 / 备份 {total_backup} 个索引 ------')
    logger.info('[RESTORE] ------ 当前 %d 个索引 / 备份 %d 个索引 ------', total_current, total_backup)

    if not has_diff and total_current == total_backup:
        print('索引完全一致，恢复后索引无变化')
        logger.info('[RESTORE] 索引完全一致，恢复后索引无变化')
        return True

    if will_lose:
        print('\n⚠ 警告：以下集合的索引在恢复后【会丢失】（备份里没有这些索引）：')
        for name in will_lose:
            print(f'    {name}')
        print('说明：')
        print('  - 备份时间点之后新增的索引，恢复后会消失')
        print('  - 恢复前已导出当前索引定义到 /backup/indexes-before-restore-*.json')
        print('  - 如果这些索引是必需的，恢复后需要手动重建（db.<集合>.createIndex(...)）')
        print('  - 如果是新版本代码已移除的索引，可忽略')
        logger.warning('[RESTORE] 恢复后将丢失索引: %s', will_lose)

    if will_gain:
        print('\nℹ 提示：以下集合在恢复后会新增索引（备份里有但当前没有）：')
        for name in will_gain:
            print(f'    {name}')
        print('说明：这些索引来自备份，恢复后会自动创建，通常无需处理')
        logger.info('[RESTORE] 恢复后将新增索引: %s', will_gain)

    return True


def compare_indexes(before: Optional[Dict[str, List[Dict[str, Any]]]],
                     after: Optional[Dict[str, List[Dict[str, Any]]]]) -> None:
    """对比恢复前后的索引定义，打印差异。

    用于发现 mongorestore 后索引丢失或变化的情况。
    """
    import json
    print('\n================ 索引对比 ================')
    logger.info('[RESTORE] ================ 索引对比 ================')
    if before is None and after is None:
        print('恢复前后均无法读取索引，无法对比')
        logger.warning('[RESTORE] 恢复前后均无法读取索引，无法对比')
        return
    if before is None:
        print('恢复前无法读取索引，仅展示恢复后索引')
        logger.warning('[RESTORE] 恢复前无法读取索引，仅展示恢复后索引')
        return
    if after is None:
        print('恢复后无法读取索引，仅展示恢复前索引')
        logger.warning('[RESTORE] 恢复后无法读取索引，仅展示恢复前索引')
        return

    # 索引签名：把每个索引 dict 排序后转成 JSON 字符串，用于集合内对比
    def _index_signature(idx_list: List[Dict[str, Any]]) -> set:
        return {json.dumps(idx, ensure_ascii=False, sort_keys=True, default=str) for idx in idx_list}

    before_names = set(before.keys())
    after_names = set(after.keys())
    all_names = sorted(before_names | after_names)

    missing_indexes: List[str] = []  # 恢复前有但恢复后没有的索引
    new_indexes: List[str] = []     # 恢复后有但恢复前没有的索引
    total_before = 0
    total_after = 0
    has_diff = False

    for name in all_names:
        b_list = before.get(name, [])
        a_list = after.get(name, [])
        total_before += len(b_list)
        total_after += len(a_list)

        b_sigs = _index_signature(b_list)
        a_sigs = _index_signature(a_list)

        if b_sigs == a_sigs:
            print(f'  {name:<40} {len(a_list)} 个索引（无变化）')
            logger.info('[RESTORE]   %-40s %d 个索引（无变化）', name, len(a_list))
        else:
            has_diff = True
            only_before = b_sigs - a_sigs
            only_after = a_sigs - b_sigs
            if only_before:
                missing_indexes.append(name)
                print(f'- {name:<39} 丢失索引 | {len(only_before)} 个')
                for sig in sorted(only_before):
                    print(f'    丢失: {sig}')
                    logger.info('[RESTORE]     丢失: %s | %s', name, sig)
            if only_after:
                new_indexes.append(name)
                print(f'+ {name:<39} 新增索引 | {len(only_after)} 个')
                for sig in sorted(only_after):
                    print(f'    新增: {sig}')
                    logger.info('[RESTORE]     新增: %s | %s', name, sig)
            if not only_before and not only_after:
                print(f'  {name:<40} {len(a_list)} 个索引（无变化）')

    print(f'------ 总计：恢复前 {total_before} 个索引 / 恢复后 {total_after} 个索引 ------')
    logger.info('[RESTORE] ------ 总计：恢复前 %d 个索引 / 恢复后 %d 个索引 ------',
                total_before, total_after)

    if not has_diff and total_before == total_after:
        print('索引完全一致，无任何差异')
        logger.info('[RESTORE] 索引完全一致，无任何差异')
    elif missing_indexes:
        print('\n⚠ 警告：以下集合的索引在恢复后丢失，可能需要手动重建：')
        for name in missing_indexes:
            print(f'    {name}')
        print('建议：')
        print('  1. 检查是否需要手动重建索引（db.<集合>.createIndex(...)）')
        print('  2. 如果是新版本代码移除的索引，可忽略')
        print('  3. 恢复前导出的索引定义已保存在 /backup/indexes-before-restore-*.json')
        logger.warning('[RESTORE] 索引丢失告警: %s', missing_indexes)
    print('================================================')
    logger.info('[RESTORE] ================================================')


def compare_collections(before: Optional[Dict[str, int]], after: Optional[Dict[str, int]]) -> None:
    """对比恢复前后的集合与文档数，打印差异。"""
    print('\n================ 恢复前后对比 ================')
    logger.info('[RESTORE] ================ 恢复前后对比 ================')
    if before is None and after is None:
        print('恢复前后均无法访问数据库，无法对比')
        logger.warning('[RESTORE] 恢复前后均无法访问数据库，无法对比')
        return
    if before is None:
        print('恢复前无法访问数据库，仅展示恢复后结果')
        logger.warning('[RESTORE] 恢复前无法访问数据库，仅展示恢复后结果')
        return
    if after is None:
        print('恢复后无法访问数据库，仅展示恢复前结果')
        logger.warning('[RESTORE] 恢复后无法访问数据库，仅展示恢复前结果')
        return

    before_names = set(before.keys())
    after_names = set(after.keys())
    all_names = sorted(before_names | after_names)

    has_diff = False
    for name in all_names:
        b = before.get(name, 0)
        a = after.get(name, 0)
        if b == a and name in before_names and name in after_names:
            print(f'  {name:<40} {a} 条（无变化）')
            logger.info('[RESTORE]   %-40s %d 条（无变化）', name, a)
        elif name not in before_names:
            has_diff = True
            print(f'+ {name:<39} 新增 | {a} 条')
            logger.info('[RESTORE] + %-39s 新增 | %d 条', name, a)
        elif name not in after_names:
            has_diff = True
            print(f'- {name:<39} 消失 | 原有 {b} 条')
            logger.info('[RESTORE] - %-39s 消失 | 原有 %d 条', name, b)
        else:
            has_diff = True
            diff = a - b
            sign = '+' if diff > 0 else ''
            print(f'* {name:<39} 变化 | {b} -> {a} ({sign}{diff})')
            logger.info('[RESTORE] * %-39s 变化 | %d -> %d (%s%d)', name, b, a, sign, diff)

    before_total = sum(before.values())
    after_total = sum(after.values())
    diff_total = after_total - before_total
    sign = '+' if diff_total > 0 else ''
    print(f'------ 总计：恢复前 {before_total} 条 / 恢复后 {after_total} 条 / 差异 {sign}{diff_total} 条 ------')
    logger.info('[RESTORE] ------ 总计：恢复前 %d 条 / 恢复后 %d 条 / 差异 %s%d 条 ------',
                before_total, after_total, sign, diff_total)
    if not has_diff and before_total == after_total:
        print('恢复前后完全一致，无任何差异')
        logger.info('[RESTORE] 恢复前后完全一致，无任何差异')
    print('================================================')
    logger.info('[RESTORE] ================================================')


def main() -> int:
    parser = argparse.ArgumentParser(description='从 OSS 恢复 MongoDB 备份（统一安全模式，全量+增量）')
    parser.add_argument('--restore', type=str, metavar='FILENAME', help='指定全量备份文件名（跳过周目录选择）')
    parser.add_argument('--target-db', type=str, metavar='DB', default='qingshi_bak',
                        help='临时库名（默认 qingshi_bak）')
    parser.add_argument('--keep-old', action='store_true',
                        help='保留旧库（重命名为 <库名>_old_<时间戳>），而非直接覆盖')
    parser.add_argument('--no-snapshot', action='store_true', help='跳过恢复前快照')
    parser.add_argument('--yes', '-y', action='store_true', help='跳过全部交互确认')
    args = parser.parse_args()

    cfg = _load_config()
    if not cfg['mongodb_uri']:
        logger.error('[RESTORE] MONGODB_URI 未配置')
        return 1

    target_db = args.target_db
    prod_db = cfg['db_name']
    if target_db == prod_db:
        print(f'⚠ 临时库名不能与生产库相同（{prod_db}）')
        return 1

    # ============================================================
    # 步骤 1：选择恢复时间点
    # ============================================================
    selected_week: Optional[str] = None
    full_oss_key: Optional[str] = None
    incr_oss_keys: List[str] = []
    # --restore 指定文件名时，从 OSS 定位该文件所属的周目录
    if args.restore:
        filename = args.restore
        week_dirs = list_oss_week_dirs(cfg)
        found = False
        for wd in week_dirs:
            files = list_oss_files_in_week(cfg, wd)
            for f_info in files['full'] + files['incr']:
                if f_info['filename'] == filename:
                    selected_week = wd
                    full_oss_key = f_info['key']
                    found = True
                    break
            if found:
                break
        if not found:
            print(f'OSS 上未找到文件: {filename}')
            return 1
        # 重新读该目录下的所有文件（用于增量列表）
        files = list_oss_files_in_week(cfg, selected_week)
        incr_sorted_files = sorted(files['incr'], key=lambda x: x['filename'])
        incr_count = len(incr_sorted_files)
        print(f'\n选定周目录: {selected_week}')
        print(f'全量备份: {filename}')
        if incr_sorted_files:
            print(f'\n[增量备份] {incr_count} 个（按时间升序）')
            for idx_b, b in enumerate(incr_sorted_files, 1):
                time_label = b['filename'][11:16] if len(b['filename']) >= 16 else ''
                print(f'  {idx_b:<4} {time_label}  {b["filename"]:<35} {b["size_mb"]:<8} MB')
            if args.yes:
                incr_replay_count = incr_count
            else:
                print(f'\n选择恢复到哪个时间点：')
                print(f'  输入数字 N：恢复到第 N 个增量（含）')
                print(f'  输入 all 或回车：恢复到最新（全部 {incr_count} 个增量）')
                print(f'  输入 0 或 skip：跳过增量，仅恢复全量基准')
                while True:
                    incr_choice = input(f'\n请选择 (1~{incr_count}/all/skip): ').strip().lower()
                    if incr_choice in ('', 'all', 'a'):
                        incr_replay_count = incr_count
                        break
                    if incr_choice in ('0', 'skip', 's', 'none', 'n'):
                        incr_replay_count = 0
                        break
                    if incr_choice.isdigit():
                        n = int(incr_choice)
                        if 1 <= n <= incr_count:
                            incr_replay_count = n
                            break
                    print(f'无效输入，请输入 1~{incr_count}、all 或 skip')
            incr_oss_keys = [i['key'] for i in incr_sorted_files[:incr_replay_count]]
        else:
            incr_oss_keys = []
    else:
        # 交互式选择周目录
        week_dirs = list_oss_week_dirs(cfg)
        if not week_dirs:
            print('OSS 上暂无备份数据')
            return 1
        print('\n========== 可恢复的时间点（周目录） ==========')
        print(f'{"序号":<6} {"周目录(周一日期)":<16}')
        print('-' * 30)
        for idx, d in enumerate(week_dirs, 1):
            print(f'{idx:<6} {d}')
        print('-' * 30)

        while True:
            choice = input(f'\n请输入周目录序号（1~{len(week_dirs)}），输入 q 退出: ').strip()
            if choice.lower() in ('q', 'quit', 'exit'):
                print('已退出')
                return 0
            if not choice.isdigit():
                print('请输入数字序号')
                continue
            idx_w = int(choice)
            if idx_w < 1 or idx_w > len(week_dirs):
                print(f'序号超出范围，请输入 1~{len(week_dirs)}')
                continue
            selected_week = week_dirs[idx_w - 1]
            break

        # 列出该周目录内容
        files = list_oss_files_in_week(cfg, selected_week)
        if not files['full']:
            print(f'周目录 {selected_week} 下没有全量备份')
            return 1

        print(f'\n========== 周目录 {selected_week} 内容 ==========')
        print(f'[全量备份]')
        for b in files['full']:
            print(f'  {b["filename"]:<40} {b["size_mb"]:<8} MB')
        incr_sorted_files = sorted(files['incr'], key=lambda x: x['filename'])
        incr_count = len(incr_sorted_files)
        if incr_sorted_files:
            print(f'\n[增量备份] {incr_count} 个（按时间升序）')
            for idx_b, b in enumerate(incr_sorted_files, 1):
                # 从文件名提取时间：mongo-incr-YYYYMMDD-HHMM.tar.gz
                time_label = b['filename'][11:16] if len(b['filename']) >= 16 else ''
                print(f'  {idx_b:<4} {time_label}  {b["filename"]:<35} {b["size_mb"]:<8} MB')

            print(f'\n选择恢复到哪个时间点：')
            print(f'  输入数字 N：恢复到第 N 个增量（含），即恢复至该增量覆盖的时间点')
            print(f'  输入 all 或回车：恢复到最新（全部 {incr_count} 个增量）')
            print(f'  输入 0 或 skip：跳过增量，仅恢复全量基准')
            while True:
                incr_choice = input(f'\n请选择 (1~{incr_count}/all/skip): ').strip().lower()
                if incr_choice in ('', 'all', 'a'):
                    incr_replay_count = incr_count
                    break
                if incr_choice in ('0', 'skip', 's', 'none', 'n'):
                    incr_replay_count = 0
                    break
                if incr_choice.isdigit():
                    n = int(incr_choice)
                    if 1 <= n <= incr_count:
                        incr_replay_count = n
                        break
                print(f'无效输入，请输入 1~{incr_count}、all 或 skip')
        else:
            incr_replay_count = 0

        full_oss_key = files['full'][0]['key']
        incr_oss_keys = [i['key'] for i in incr_sorted_files[:incr_replay_count]]
        if incr_replay_count > 0:
            print(f'将回放 {incr_replay_count}/{incr_count} 个增量（恢复至 {incr_sorted_files[incr_replay_count-1]["filename"][11:16]}）')
        else:
            print('仅恢复全量基准，不进行增量回放')

    full_filename = full_oss_key.split('/')[-1]

    # ============================================================
    # 步骤 2：创建恢复前快照
    # ============================================================
    snapshot_path: Optional[Path] = None
    if not args.no_snapshot:
        print('\n创建恢复前快照...')
        snapshot_path = snapshot_current_db(cfg)
        if snapshot_path:
            print(f'✓ 快照已保存: {snapshot_path.name}')
            logger.info('[RESTORE] 快照已保存: %s', snapshot_path)
        else:
            print('⚠ 快照创建失败，继续恢复')

    # ============================================================
    # 步骤 3：下载全量 + 增量备份文件
    # ============================================================
    print(f'\n========== 下载备份文件 ==========')
    print(f'全量: {full_filename}')
    full_local = download_from_oss_by_key(cfg, full_oss_key, full_filename)
    if not full_local:
        return 1

    incr_local_paths: List[Path] = []
    if incr_oss_keys:
        print(f'\n下载 {len(incr_oss_keys)} 个增量备份...')
        for i_inc, oss_key in enumerate(incr_oss_keys, 1):
            fname = oss_key.split('/')[-1]
            print(f'  [{i_inc}/{len(incr_oss_keys)}] {fname}')
            loc = download_from_oss_by_key(cfg, oss_key, fname)
            if loc:
                incr_local_paths.append(loc)
        print(f'增量下载完成: {len(incr_local_paths)}/{len(incr_oss_keys)} 个')

    # ============================================================
    # 步骤 4：全量恢复到临时库（先强制清空已存在的临时库）
    # ============================================================
    from pymongo import MongoClient
    client_drop = None
    try:
        client_drop = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
        existing_dbs = client_drop.list_database_names()
        if target_db in existing_dbs:
            print(f'\n⚠ 检测到已存在的临时库 {target_db}，正在删除...')
            client_drop.drop_database(target_db)
            print(f'✓ 已删除旧临时库 {target_db}')
            logger.info('[RESTORE] 已删除旧临时库: %s', target_db)
    except Exception as e:
        logger.warning('[RESTORE] 删除旧临时库异常: %s', e)
    finally:
        if client_drop:
            try:
                client_drop.close()
            except Exception:
                pass

    print(f'\n========== 全量恢复 → {target_db} ==========')
    success = restore_backup(full_local, cfg, drop=True, target_db=target_db)
    if not success:
        print('⚠ 全量恢复失败')
        return 1
    print(f'✓ 全量恢复完成')

    # ============================================================
    # 步骤 5：增量回放到临时库（改写 oplog 命名空间后回放）
    # ============================================================
    # 先回放全量备份自带的 oplog.bson
    full_stem = full_local.name
    if full_stem.endswith('.tar.gz'):
        full_extract_name = full_stem[:-len('.tar.gz')]
    else:
        full_extract_name = full_local.stem
    full_extract_dir = BACKUP_DIR / full_extract_name
    full_oplog_dir = full_extract_dir / 'oplog'
    full_oplog_file = full_oplog_dir / 'oplog.bson'
    if full_oplog_file.exists():
        _rewrite_oplog_namespace(full_oplog_file, prod_db, target_db)
        print('回放全量 oplog...')
        replay_oplog(full_oplog_dir, cfg)

    # 逐个增量回放
    if incr_local_paths:
        print(f'\n========== 增量回放（共 {len(incr_local_paths)} 个） ==========')
        incr_ok = 0
        for i_inc, incr_path in enumerate(incr_local_paths, 1):
            print(f'[{i_inc}/{len(incr_local_paths)}] {incr_path.name}')
            istem = incr_path.name
            if istem.endswith('.tar.gz'):
                iextract = istem[:-len('.tar.gz')]
            else:
                iextract = incr_path.stem
            iextract_dir = BACKUP_DIR / iextract
            if iextract_dir.exists():
                shutil.rmtree(iextract_dir, ignore_errors=True)
            try:
                with tarfile.open(incr_path, 'r:gz') as tar:
                    tar.extractall(BACKUP_DIR)
            except Exception as err:
                logger.error('[RESTORE] 解压增量失败: %s | %s', incr_path.name, err)
                continue

            ioplog_file = iextract_dir / 'oplog' / 'oplog.bson'
            if ioplog_file.exists():
                _rewrite_oplog_namespace(ioplog_file, prod_db, target_db)
                if replay_oplog(iextract_dir / 'oplog', cfg):
                    incr_ok += 1
            shutil.rmtree(iextract_dir, ignore_errors=True)
        print(f'增量回放完成: {incr_ok}/{len(incr_local_paths)} 个')

    # ============================================================
    # 步骤 6：数据比对（文档数 + 索引）
    # ============================================================
    print(f'\n================ 数据比对 ================')
    print(f'生产库 ({prod_db}):')
    prod_counts = list_collections_with_counts(cfg, stage='生产库', db_override=prod_db)
    if prod_counts is None:
        print('⚠ 无法访问生产库')
        return 1
    print(f'\n恢复库 ({target_db}):')
    bak_counts = list_collections_with_counts(cfg, stage='恢复库', db_override=target_db)
    if bak_counts is None:
        print('⚠ 无法访问恢复库')
        return 1

    # 文档数对比
    print(f'\n----------- 文档数差异 -----------')
    compare_collections(prod_counts, bak_counts)

    # 索引对比
    prod_indexes = list_indexes(cfg, stage='生产库')
    bak_indexes = list_indexes(cfg, stage='恢复库')
    if prod_indexes is not None and bak_indexes is not None:
        print(f'\n----------- 索引差异 -----------')
        compare_indexes(prod_indexes, bak_indexes)
    else:
        if prod_indexes is None:
            print('⚠ 无法读取生产库索引')
        if bak_indexes is None:
            print('⚠ 无法读取恢复库索引')

    # ============================================================
    # 步骤 7：用户确认
    # ============================================================
    if not args.yes:
        print(f'\n即将把 {target_db} 替换到 {prod_db}')
        if args.keep_old:
            print(f'旧库将保留为 {prod_db}_old_<时间戳>')
        else:
            print('旧库将被覆盖')
        if snapshot_path:
            print(f'回滚快照: {snapshot_path}')
        answer = input('\n确认执行？输入 yes 继续，其他取消: ').strip().lower()
        if answer != 'yes':
            print('已取消，恢复库保留供手动检查')
            print(f'恢复库: {target_db}')
            if snapshot_path:
                print(f'回滚快照: {snapshot_path}')
            return 0

    # ============================================================
    # 步骤 8：保留旧库（可选）
    # ============================================================
    if args.keep_old:
        old_ts = _dt.datetime.now().strftime('%Y%m%d-%H%M%S')
        old_db = f'{prod_db}_old_{old_ts}'
        print(f'\n========== 保留旧库: {prod_db} → {old_db} ==========')
        from pymongo import MongoClient, errors as pymongo_errors
        client_old = None
        try:
            client_old = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
            admin_old = client_old['admin']
            src_old = client_old[prod_db]
            collections_old = src_old.list_collection_names()
            ok_old = 0
            for cname in collections_old:
                from_ns = f'{prod_db}.{cname}'
                to_ns = f'{old_db}.{cname}'
                try:
                    admin_old.command('renameCollection', from_ns, to=to_ns, dropTarget=True)
                    ok_old += 1
                except pymongo_errors.CollectionInvalid:
                    try:
                        client_old[old_db].create_collection(cname)
                        admin_old.command('renameCollection', from_ns, to=to_ns, dropTarget=True)
                        ok_old += 1
                    except Exception as e:
                        logger.error('[RESTORE] 旧库 rename 失败: %s | %s', cname, e)
                except Exception as e:
                    logger.error('[RESTORE] 旧库 rename 失败: %s | %s', cname, e)
            print(f'✓ 旧库已保留: {old_db}（{ok_old}/{len(collections_old)} 个集合）')
            logger.info('[RESTORE] 旧库保留: %s | %d/%d', old_db, ok_old, len(collections_old))
        except Exception as e:
            print(f'⚠ 旧库保留失败: {e}')
            logger.error('[RESTORE] 旧库保留异常: %s', e)
        finally:
            if client_old:
                try:
                    client_old.close()
                except Exception:
                    pass

    # ============================================================
    # 步骤 9：库名替换（swap: target_db → prod_db）
    # ============================================================
    print(f'\n========== 库名替换: {target_db} → {prod_db} ==========')
    if swap_databases(cfg, target_db, prod_db):
        print(f'✓ 替换完成！{prod_db} 已切换为备份数据')
    else:
        print(f'⚠ 替换部分失败，请手动检查 {prod_db} 和 {target_db}')
        if snapshot_path:
            print(f'回滚快照: {snapshot_path}')
        return 1

    # ============================================================
    # 完成
    # ============================================================
    print('\n================ 恢复完成 ================')
    logger.info('[RESTORE] ================ 恢复完成 ================')
    if snapshot_path:
        print(f'回滚快照: {snapshot_path}（确认无误后可删除）')
        logger.info('[RESTORE] 回滚快照: %s', snapshot_path)
    if args.keep_old:
        print(f'旧库已保留: {old_db}（确认无误后可手动 dropDatabase）')

    # 清理临时库（swap 后已空，可选删除）
    if not args.yes:
        answer = input(f'\n是否删除临时库 {target_db}（swap 后已为空）？输入 yes 删除，其他保留: ').strip().lower()
        if answer == 'yes':
            from pymongo import MongoClient
            client_clean = None
            try:
                client_clean = MongoClient(cfg['mongodb_uri'], serverSelectionTimeoutMS=10000)
                client_clean.drop_database(target_db)
                print(f'✓ 已删除临时库 {target_db}')
                logger.info('[RESTORE] 已删除临时库: %s', target_db)
            except Exception as e:
                print(f'⚠ 删除临时库失败: {e}（可手动 dropDatabase("{target_db}")）')
                logger.warning('[RESTORE] 删除临时库异常: %s', e)
            finally:
                if client_clean:
                    try:
                        client_clean.close()
                    except Exception:
                        pass
        else:
            print(f'临时库已保留: {target_db}（确认无误后可手动 dropDatabase）')
    return 0

if __name__ == '__main__':
    sys.exit(main())
