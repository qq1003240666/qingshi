import argparse
import secrets
import datetime
from typing import Iterable, List

from init_mongodb_collections import COLLECTION_SCHEMAS, ensure_collection
from modules.profile.service import build_storage_quota_redeem_code_document, format_storage_quota_size, normalize_storage_quota_redeem_code
from utils.mongodb_utils import db_operator


COLLECTION_NAME = 'storage_quota_redeem_codes'


def generate_code_text(prefix: str = 'GIFT') -> str:
    safe_prefix = normalize_storage_quota_redeem_code(prefix) or 'GIFT'
    return f'{safe_prefix}{secrets.token_hex(4).upper()}'


def pad_text(text, width):
    safe_text = str(text or '')
    return safe_text[:width].ljust(width)


def print_table(title: str, rows: List[dict], columns: List[tuple]):
    print(f'\n{title}')
    if not rows:
        print('（暂无数据）')
        return
    header = ' | '.join(pad_text(label, width) for label, _, width in columns)
    separator = '-+-'.join('-' * width for _, _, width in columns)
    print(header)
    print(separator)
    for row in rows:
        line = ' | '.join(pad_text(row.get(field, ''), width) for _, field, width in columns)
        print(line)


def calculate_remaining_days(stop_redeem_at_text: str) -> str:
    safe_text = str(stop_redeem_at_text or '').strip()
    if not safe_text:
        return '--'
    try:
        stop_time = datetime.datetime.strptime(safe_text, '%Y-%m-%d %H:%M:%S')
    except Exception:
        return '--'
    now_time = datetime.datetime.utcnow()
    remaining_seconds = int((stop_time - now_time).total_seconds())
    if remaining_seconds <= 0:
        return '已到期'
    remaining_days = remaining_seconds / 86400
    if remaining_days >= 1:
        return f'{remaining_days:.1f}天'
    remaining_hours = max(remaining_seconds // 3600, 1)
    return f'{remaining_hours}小时'


def ensure_redeem_code_collection():
    database = db_operator.connect()
    if database is None:
        raise RuntimeError('MongoDB 连接失败，请检查 backend/.env 配置')
    ensure_collection(database, COLLECTION_NAME, COLLECTION_SCHEMAS[COLLECTION_NAME])


def build_documents(count: int, quota_bytes: int, created_by: str, note: str, prefix: str, tag: str) -> List[dict]:
    document_list = []
    generated_codes = set()
    while len(document_list) < count:
        code = generate_code_text(prefix)
        if code in generated_codes:
            continue
        generated_codes.add(code)
        document_list.append(build_storage_quota_redeem_code_document(code, quota_bytes, created_by=created_by, note=note, tag=tag))
    return document_list


def get_collection():
    collection = db_operator.get_collection(COLLECTION_NAME)
    if collection is None:
        raise RuntimeError('兑换码集合不可用，请先检查 MongoDB 连接')
    return collection


def prompt_text(prompt: str, default: str = '') -> str:
    suffix = f'（默认 {default}）' if default else ''
    user_input = input(f'{prompt}{suffix}: ').strip()
    return user_input or default


def prompt_positive_int(prompt: str, default: int) -> int:
    while True:
        raw_value = prompt_text(prompt, str(default))
        try:
            value = int(raw_value)
        except Exception:
            print('请输入有效整数。')
            continue
        if value <= 0:
            print('请输入大于 0 的整数。')
            continue
        return value


def prompt_optional_tag() -> str:
    return prompt_text('请输入标识（可留空，用于活动批次筛选）', '')


def format_redeem_rows(documents: Iterable[dict]) -> List[dict]:
    row_list = []
    for item in documents:
        if not isinstance(item, dict):
            continue
        row_list.append({
            'code': str(item.get('code', '')).strip(),
            'tag': str(item.get('tag', '')).strip(),
            'quota': format_storage_quota_size(item.get('quota_bytes', 0)),
            'status': str(item.get('status', '')).strip(),
            'stop_redeem_at': str(item.get('stop_redeem_at_text', '')).strip(),
            'remaining_days': calculate_remaining_days(str(item.get('stop_redeem_at_text', '')).strip()),
            'redeemed_uid': str(item.get('redeemed_uid', '')).strip(),
            'redeemed_at': str(item.get('redeemed_at', '')).strip(),
            'note': str(item.get('note', '')).strip(),
        })
    return row_list


def query_unredeemed_codes(tag: str = '') -> List[dict]:
    collection = get_collection()
    query = {'status': 'active'}
    if tag:
        query['tag'] = tag
    documents = list(collection.find(query).sort([('created_at', -1)]).limit(200))
    return format_redeem_rows(documents)


def query_recent_redeemed_codes(tag: str = '', limit: int = 20) -> List[dict]:
    collection = get_collection()
    query = {'status': 'redeemed'}
    if tag:
        query['tag'] = tag
    safe_limit = max(int(limit or 0), 1)
    documents = list(collection.find(query).sort([('redeemed_at', -1), ('updated_at', -1)]).limit(safe_limit))
    return format_redeem_rows(documents)


def handle_view_unredeemed_codes():
    tag = prompt_optional_tag()
    rows = query_unredeemed_codes(tag)
    print_table('未核销兑换码', rows, [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('终止兑换时间', 'stop_redeem_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def handle_view_recent_redeemed_codes():
    tag = prompt_optional_tag()
    limit = prompt_positive_int('请输入查看最近多少条', 20)
    rows = query_recent_redeemed_codes(tag, limit)
    print_table('最近已核销兑换码', rows, [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('核销用户', 'redeemed_uid', 18),
        ('核销时间', 'redeemed_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def handle_generate_codes():
    count = prompt_positive_int('请输入生成数量', 1)
    quota_mb = prompt_positive_int('请输入每个兑换码赠送额度（MB）', 100)
    tag = prompt_text('请输入标识', '')
    note = prompt_text('请输入备注', '')
    created_by = prompt_text('请输入创建人标识', 'system')
    prefix = prompt_text('请输入兑换码前缀', 'GIFT')
    quota_bytes = quota_mb * 1024 * 1024
    document_list = build_documents(count, quota_bytes, created_by, note, prefix, tag)
    insert_result = db_operator.insert_many(COLLECTION_NAME, document_list, ordered=True)
    if not insert_result.get('success'):
        raise RuntimeError(insert_result.get('message', '兑换码写入失败'))
    print(f'\n已生成 {count} 个兑换码，每个赠送 {format_storage_quota_size(quota_bytes)}，未核销时 7 天后自动过期。')
    print_table('新生成兑换码', format_redeem_rows(document_list), [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('终止兑换时间', 'stop_redeem_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def run_create_command(count: int, quota_mb: int, tag: str, note: str, created_by: str, prefix: str):
    quota_bytes = max(int(quota_mb or 0), 1) * 1024 * 1024
    document_list = build_documents(max(int(count or 0), 1), quota_bytes, str(created_by or 'system').strip() or 'system', str(note or '').strip(), str(prefix or 'GIFT').strip(), str(tag or '').strip())
    insert_result = db_operator.insert_many(COLLECTION_NAME, document_list, ordered=True)
    if not insert_result.get('success'):
        raise RuntimeError(insert_result.get('message', '兑换码写入失败'))
    print(f'已生成 {len(document_list)} 个兑换码，每个赠送 {format_storage_quota_size(quota_bytes)}。')
    print_table('新生成兑换码', format_redeem_rows(document_list), [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('终止兑换时间', 'stop_redeem_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def run_list_active_command(tag: str):
    rows = query_unredeemed_codes(str(tag or '').strip())
    print_table('未核销兑换码', rows, [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('终止兑换时间', 'stop_redeem_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def run_list_redeemed_command(tag: str, limit: int):
    rows = query_recent_redeemed_codes(str(tag or '').strip(), max(int(limit or 0), 1))
    print_table('最近已核销兑换码', rows, [
        ('兑换码', 'code', 18),
        ('标识', 'tag', 12),
        ('赠送额度', 'quota', 12),
        ('核销用户', 'redeemed_uid', 18),
        ('核销时间', 'redeemed_at', 19),
        ('剩余时间', 'remaining_days', 10),
        ('备注', 'note', 18),
    ])


def parse_args():
    parser = argparse.ArgumentParser(description='存储配额兑换码管理工具')
    subparsers = parser.add_subparsers(dest='command')

    create_parser = subparsers.add_parser('create', help='生成兑换码')
    create_parser.add_argument('--count', type=int, default=1, help='生成数量，默认 1')
    create_parser.add_argument('--quota-mb', type=int, default=100, help='每个兑换码赠送额度（MB），默认 100')
    create_parser.add_argument('--tag', type=str, default='', help='标识')
    create_parser.add_argument('--note', type=str, default='', help='备注')
    create_parser.add_argument('--created-by', type=str, default='system', help='创建人标识')
    create_parser.add_argument('--prefix', type=str, default='GIFT', help='兑换码前缀')

    active_parser = subparsers.add_parser('list-active', help='查看未核销兑换码')
    active_parser.add_argument('--tag', type=str, default='', help='按标识筛选')

    redeemed_parser = subparsers.add_parser('list-redeemed', help='查看最近已核销兑换码')
    redeemed_parser.add_argument('--tag', type=str, default='', help='按标识筛选')
    redeemed_parser.add_argument('--limit', type=int, default=20, help='只看最近多少条，默认 20')

    return parser.parse_args()


def main():
    ensure_redeem_code_collection()
    args = parse_args()
    if args.command == 'create':
        run_create_command(args.count, args.quota_mb, args.tag, args.note, args.created_by, args.prefix)
        return
    if args.command == 'list-active':
        run_list_active_command(args.tag)
        return
    if args.command == 'list-redeemed':
        run_list_redeemed_command(args.tag, args.limit)
        return
    action_map = {
        '1': handle_view_unredeemed_codes,
        '2': handle_view_recent_redeemed_codes,
        '3': handle_generate_codes,
    }
    while True:
        print('\n===== 存储配额兑换码管理 =====')
        print('1. 查看未核销兑换码')
        print('2. 查看最近已核销兑换码信息')
        print('3. 生成兑换码')
        print('0. 退出')
        action = input('请选择操作: ').strip()
        if action == '0':
            print('已退出。')
            return
        handler = action_map.get(action)
        if handler is None:
            print('无效选项，请重新输入。')
            continue
        try:
            handler()
        except Exception as error:
            print(f'操作失败：{error}')


if __name__ == '__main__':
    main()
