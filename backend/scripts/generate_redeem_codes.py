"""
存储配额兑换码管理脚本（交互式）

用法：
  cd backend
  python scripts/generate_redeem_codes.py            # 交互式主菜单
  python scripts/generate_redeem_codes.py --mode gen # 直接进入生成模式
  python scripts/generate_redeem_codes.py --mode query # 直接进入查询模式

交互式主菜单：
  1. 生成兑换码
  2. 查询兑换码

生成模式交互项：
  1. 配额大小（MB）
  2. 过期天数（默认 7）
  3. 备注 note（为什么生成）
  4. 兑换提示语 reward_prompt（用户兑换成功后前端显示的文案，默认"您的配额已增加"）
  5. 创建人 created_by（谁生成的，默认 system）
  6. 生成数量（默认 1）

查询模式交互项：
  1. 查询条数（默认 10）
  2. 筛选状态（全部 / 未领取 / 已领取 / 已过期）

查询返回字段：
  兑换码、生成时间、创建人、是否领取、领取人、领取人UID、过期时间、备注
"""

import argparse
import os
import sys
import secrets
import string
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# 添加 backend 目录到 sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

load_dotenv(BACKEND_DIR / '.env')

MONGODB_URI = str(os.getenv('MONGODB_URI', '') or '').strip()
MONGODB_DB_NAME = str(os.getenv('MONGODB_DB_NAME', 'qingshi') or 'qingshi').strip() or 'qingshi'

TZ_SHANGHAI = timezone(timedelta(hours=8), name='Asia/Shanghai')

# 兑换码字符集：大写字母 + 数字，去除易混淆字符
CODE_CHARS = ''.join(c for c in string.ascii_uppercase + string.digits if c not in 'OI0L1')


def connect_db() -> Optional[Database]:
    if not MONGODB_URI:
        print('[ERROR] 缺少 MONGODB_URI 环境变量，请检查 .env 文件')
        return None
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        db = client[MONGODB_DB_NAME]
        print(f'[OK] 已连接 MongoDB: {MONGODB_DB_NAME}')
        return db
    except Exception as e:
        print(f'[ERROR] MongoDB 连接失败: {e}')
        return None


def generate_random_code(length: int = 12) -> str:
    """生成纯随机兑换码，无前缀"""
    return ''.join(secrets.choice(CODE_CHARS) for _ in range(length))


def generate_redeem_code_id() -> str:
    """生成 redeem_code_id"""
    now_str = datetime.now(TZ_SHANGHAI).strftime('%Y%m%d%H%M%S')
    return f'quota_redeem_{now_str}_{secrets.token_hex(3)}'


def build_redeem_code_document(
    code: str,
    quota_bytes: int,
    created_by: str = 'system',
    note: str = '',
    reward_prompt: str = '您的配额已增加',
    expire_days: int = 7
) -> Dict[str, Any]:
    now_text = datetime.now(TZ_SHANGHAI).strftime('%Y-%m-%d %H:%M:%S')
    stop_datetime = datetime.utcnow() + timedelta(days=expire_days)
    stop_text = stop_datetime.strftime('%Y-%m-%d %H:%M:%S')
    return {
        'redeem_code_id': generate_redeem_code_id(),
        'code': code,
        'quota_bytes': max(int(quota_bytes or 0), 0),
        'status': 'active',
        'reward_prompt': str(reward_prompt or '').strip() or '您的配额已增加',
        'created_at': now_text,
        'updated_at': now_text,
        'stop_redeem_at': stop_datetime,
        'stop_redeem_at_text': stop_text,
        'redeemed_at': '',
        'redeemed_uid': '',
        'created_by': str(created_by or 'system').strip() or 'system',
        'note': str(note or '').strip(),
    }


def insert_redeem_codes(db: Database, documents: List[Dict[str, Any]]) -> tuple:
    """插入兑换码，返回 (成功数, 冲突码列表)"""
    collection = db['storage_quota_redeem_codes']
    success = 0
    conflicts = []
    for doc in documents:
        existing = collection.find_one({'code': doc['code']})
        if existing:
            conflicts.append(doc['code'])
            continue
        try:
            collection.insert_one(doc)
            success += 1
        except DuplicateKeyError:
            conflicts.append(doc['code'])
            continue
    return success, conflicts


def format_quota(quota_bytes: int) -> str:
    size = int(quota_bytes or 0)
    if size >= 1024 * 1024 * 1024:
        return f'{size / (1024 * 1024 * 1024):.2f} GB'
    if size >= 1024 * 1024:
        return f'{size / (1024 * 1024):.2f} MB'
    if size >= 1024:
        return f'{size / 1024:.2f} KB'
    return f'{size} B'


def format_status(doc: Dict[str, Any]) -> str:
    status = str(doc.get('status', '')).strip().lower()
    redeemed_uid = str(doc.get('redeemed_uid', '') or '').strip()
    if status == 'redeemed' and redeemed_uid:
        return '已领取'
    if status == 'expired':
        return '已过期'
    if status == 'active':
        return '未领取'
    return status or '未知'


def print_gen_code(doc: Dict[str, Any], index: int) -> None:
    print(f'\n{"─" * 60}')
    print(f'  #{index}')
    print(f'  兑换码:       {doc["code"]}')
    print(f'  配额:         {format_quota(doc["quota_bytes"])}')
    print(f'  过期时间:     {doc["stop_redeem_at_text"]}')
    print(f'  兑换提示语:   {doc["reward_prompt"]}')
    print(f'  备注:         {doc["note"]}')
    print(f'  创建人:       {doc["created_by"]}')
    print(f'  状态:         {doc["status"]}')


def print_query_code(doc: Dict[str, Any], index: int, nickname_map: Dict[str, str] = None) -> None:
    code = str(doc.get('code', '') or '')
    created_at = str(doc.get('created_at', '') or '')
    created_by = str(doc.get('created_by', '') or '')
    status_text = format_status(doc)
    redeemed_at = str(doc.get('redeemed_at', '') or '')
    redeemed_uid = str(doc.get('redeemed_uid', '') or '')
    redeemed_nickname = ''
    if redeemed_uid and nickname_map:
        redeemed_nickname = nickname_map.get(redeemed_uid, '')
    stop_text = str(doc.get('stop_redeem_at_text', '') or '')
    note = str(doc.get('note', '') or '')
    quota_text = format_quota(doc.get('quota_bytes', 0))

    print(f'\n{"─" * 60}')
    print(f'  #{index}')
    print(f'  兑换码:       {code}')
    print(f'  配额:         {quota_text}')
    print(f'  生成时间:     {created_at}')
    print(f'  创建人:       {created_by}')
    print(f'  是否领取:     {status_text}')
    print(f'  领取时间:     {redeemed_at or "-"}')
    print(f'  领取人UID:    {redeemed_uid or "-"}')
    print(f'  领取人昵称:   {redeemed_nickname or "-"}')
    print(f'  过期时间:     {stop_text}')
    print(f'  备注:         {note or "-"}')


def interactive_gen_input() -> Dict[str, Any]:
    """交互式收集生成参数"""
    print('\n' + '=' * 60)
    print('  生成存储配额兑换码')
    print('=' * 60)

    # 配额大小
    while True:
        mb_input = input('\n请输入配额大小(MB): ').strip()
        if not mb_input:
            print('[ERROR] 配额大小不能为空')
            continue
        try:
            mb = int(mb_input)
            if mb <= 0:
                print('[ERROR] 配额大小必须大于 0')
                continue
            break
        except ValueError:
            print('[ERROR] 请输入数字')

    # 过期天数
    days_input = input('过期天数(默认 7): ').strip()
    expire_days = int(days_input) if days_input else 7

    # 备注
    note = input('备注(为什么生成此兑换码): ').strip()

    # 兑换提示语
    reward_prompt = input('兑换提示语(用户兑换成功后显示，默认"您的配额已增加"): ').strip()
    if not reward_prompt:
        reward_prompt = '您的配额已增加'

    # 创建人
    created_by = input('创建人(谁生成的，默认 system): ').strip()
    if not created_by:
        created_by = 'system'

    # 生成数量
    count_input = input('生成数量(默认 1): ').strip()
    count = int(count_input) if count_input else 1

    quota_bytes = mb * 1024 * 1024

    return {
        'quota_bytes': quota_bytes,
        'expire_days': expire_days,
        'note': note,
        'reward_prompt': reward_prompt,
        'created_by': created_by,
        'count': count,
    }


def interactive_query_input() -> Dict[str, Any]:
    """交互式收集查询参数"""
    print('\n' + '=' * 60)
    print('  查询兑换码')
    print('=' * 60)

    # 查询条数
    limit_input = input('\n查询最近多少条(默认 10): ').strip()
    limit = int(limit_input) if limit_input else 10
    if limit <= 0:
        limit = 10

    # 筛选状态
    print('\n  筛选状态:')
    print('  1. 全部')
    print('  2. 未领取')
    print('  3. 已领取')
    print('  4. 已过期')
    status_choice = input('选择(默认 1): ').strip()
    status_map = {
        '1': '',
        '2': 'active',
        '3': 'redeemed',
        '4': 'expired',
    }
    status_filter = status_map.get(status_choice, '')

    return {
        'limit': limit,
        'status': status_filter,
    }


def run_generate(db: Database) -> None:
    """生成兑换码"""
    params = interactive_gen_input()

    codes = [generate_random_code() for _ in range(params['count'])]
    docs = [build_redeem_code_document(
        code=codes[i],
        quota_bytes=params['quota_bytes'],
        created_by=params['created_by'],
        note=params['note'],
        reward_prompt=params['reward_prompt'],
        expire_days=params['expire_days']
    ) for i in range(params['count'])]

    # 展示确认
    print(f'\n{"=" * 60}')
    print('  即将生成以下兑换码:')
    print(f'{"=" * 60}')
    for idx, doc in enumerate(docs, 1):
        print_gen_code(doc, idx)

    confirm = input(f'\n确认写入数据库? (y/n, 默认 y): ').strip().lower() or 'y'
    if confirm != 'y':
        print('[INFO] 已取消')
        return

    success, conflicts = insert_redeem_codes(db, docs)
    print(f'\n[OK] 成功写入 {success} 个兑换码')
    if conflicts:
        print(f'[WARN] {len(conflicts)} 个兑换码冲突已跳过: {", ".join(conflicts)}')


def run_query(db: Database) -> None:
    """查询兑换码"""
    params = interactive_query_input()

    collection = db['storage_quota_redeem_codes']
    query: Dict[str, Any] = {}
    if params['status']:
        query['status'] = params['status']

    try:
        cursor = collection.find(query).sort('created_at', -1).limit(params['limit'])
        docs = list(cursor)
    except Exception as e:
        print(f'[ERROR] 查询失败: {e}')
        return

    print(f'\n{"=" * 60}')
    status_label = {'': '全部', 'active': '未领取', 'redeemed': '已领取', 'expired': '已过期'}.get(params['status'], '全部')
    print(f'  查询结果({status_label})，共 {len(docs)} 条')
    print(f'{"=" * 60}')

    if not docs:
        print('\n[INFO] 没有找到符合条件的兑换码')
        return

    # 批量查询领取人昵称
    redeemed_uids = [str(d.get('redeemed_uid', '') or '').strip() for d in docs if d.get('redeemed_uid')]
    nickname_map: Dict[str, str] = {}
    if redeemed_uids:
        unique_uids = list(set(redeemed_uids))
        try:
            profile_collection = db['user_profile']
            cursor = profile_collection.find(
                {'uid': {'$in': unique_uids}},
                {'uid': 1, 'nickname': 1}
            )
            for profile in cursor:
                uid = str(profile.get('uid', '') or '').strip()
                nickname = str(profile.get('nickname', '') or '').strip()
                if uid and nickname:
                    nickname_map[uid] = nickname
        except Exception as e:
            print(f'[WARN] 查询领取人昵称失败: {e}')

    for idx, doc in enumerate(docs, 1):
        print_query_code(doc, idx, nickname_map)

    # 汇总统计
    total = len(docs)
    redeemed = sum(1 for d in docs if str(d.get('status', '')).lower() == 'redeemed')
    active = sum(1 for d in docs if str(d.get('status', '')).lower() == 'active')
    expired = sum(1 for d in docs if str(d.get('status', '')).lower() == 'expired')
    total_quota = sum(int(d.get('quota_bytes', 0) or 0) for d in docs)

    print(f'\n{"=" * 60}')
    print(f'  汇总: 共 {total} 条 | 未领取 {active} | 已领取 {redeemed} | 已过期 {expired}')
    print(f'  涉及配额总量: {format_quota(total_quota)}')
    print(f'{"=" * 60}')


def show_menu() -> str:
    """显示主菜单，返回用户选择"""
    print('\n' + '=' * 60)
    print('  存储配额兑换码管理')
    print('=' * 60)
    print('  1. 生成兑换码')
    print('  2. 查询兑换码')
    print('  0. 退出')
    print('-' * 60)
    choice = input('请选择: ').strip()
    return choice


def main() -> None:
    parser = argparse.ArgumentParser(description='存储配额兑换码管理')
    parser.add_argument('--mode', type=str, default='', choices=['gen', 'query'],
                        help='直接进入模式: gen=生成, query=查询')
    args = parser.parse_args()

    db = connect_db()
    if db is None:
        sys.exit(1)

    # 命令行参数直接进入模式
    if args.mode == 'gen':
        run_generate(db)
        return
    if args.mode == 'query':
        run_query(db)
        return

    # 交互式主菜单
    while True:
        choice = show_menu()
        if choice == '1':
            run_generate(db)
        elif choice == '2':
            run_query(db)
        elif choice == '0':
            print('\n[INFO] 已退出')
            break
        else:
            print('[ERROR] 无效选择，请重试')

        # 操作完成后回到菜单
        input('\n按回车键继续...')
        # 清屏效果
        os.system('cls' if os.name == 'nt' else 'clear')


if __name__ == '__main__':
    main()
