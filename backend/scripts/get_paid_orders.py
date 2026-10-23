"""
查询已支付成功订单的脚本

用法：
  python scripts/get_paid_orders.py                     # 查询所有已支付订单
  python scripts/get_paid_orders.py --uid <uid>         # 按用户 uid 过滤
  python scripts/get_paid_orders.py --days 7            # 查询最近 N 天
  python scripts/get_paid_orders.py --collection storage # 只查 storage_quota_pay_orders
  python scripts/get_paid_orders.py --collection homepage # 只查 homepage_pay_orders
  python scripts/get_paid_orders.py --export-csv         # 导出 CSV 文件
"""

import argparse
import csv
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# 添加 backend 目录到 sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

load_dotenv(BACKEND_DIR / '.env')

MONGODB_URI = str(os.getenv('MONGODB_URI', '') or '').strip()
MONGODB_DB_NAME = str(os.getenv('MONGODB_DB_NAME', 'qingshi') or 'qingshi').strip() or 'qingshi'

TZ_SHANGHAI = timezone(timedelta(hours=8), name='Asia/Shanghai')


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


def format_amount(amount_fen: Any) -> str:
    try:
        fen = int(amount_fen or 0)
        return f'¥{fen / 100:.2f}'
    except (TypeError, ValueError):
        return '¥0.00'


def format_quota(quota_bytes: Any) -> str:
    try:
        size = int(quota_bytes or 0)
        if size >= 1024 * 1024 * 1024:
            return f'{size / (1024 * 1024 * 1024):.2f} GB'
        if size >= 1024 * 1024:
            return f'{size / (1024 * 1024):.2f} MB'
        if size >= 1024:
            return f'{size / 1024:.2f} KB'
        return f'{size} B'
    except (TypeError, ValueError):
        return '0 B'


def format_time(time_text: Any) -> str:
    if not time_text:
        return '-'
    return str(time_text).strip()


def build_query(args: argparse.Namespace) -> Dict[str, Any]:
    query: Dict[str, Any] = {'status': 'paid', 'quota_granted': True}

    if args.uid:
        query['uid'] = str(args.uid).strip()

    if args.days:
        since = datetime.now(TZ_SHANGHAI) - timedelta(days=args.days)
        since_text = since.strftime('%Y-%m-%d %H:%M:%S')
        query['pay_success_at'] = {'$gte': since_text}

    if args.min_amount:
        query['amount_fen'] = {'$gte': int(args.min_amount)}

    return query


def fetch_orders(collection: Collection, query: Dict[str, Any], limit: int) -> List[Dict[str, Any]]:
    try:
        cursor = collection.find(query).sort('pay_success_at', -1).limit(limit)
        return list(cursor)
    except Exception as e:
        print(f'[ERROR] 查询 {collection.name} 失败: {e}')
        return []


def print_order(order: Dict[str, Any], index: int, collection_name: str) -> None:
    order_no = str(order.get('order_no', '-'))
    uid = str(order.get('uid', '-'))
    package_name = str(order.get('package_name', '-'))
    amount = format_amount(order.get('amount_fen'))
    quota = format_quota(order.get('quota_bytes'))
    pay_channel = str(order.get('pay_channel', '-'))
    pay_success_at = format_time(order.get('pay_success_at'))
    trade_no = str(order.get('third_party_trade_no', '-'))
    status = str(order.get('status', '-'))

    print(f'\n{"─" * 70}')
    print(f'  #{index}  [{collection_name}]')
    print(f'  订单号:     {order_no}')
    print(f'  用户UID:    {uid}')
    print(f'  套餐:       {package_name}')
    print(f'  金额:       {amount}')
    print(f'  配额:       {quota}')
    print(f'  支付通道:   {pay_channel}')
    print(f'  支付时间:   {pay_success_at}')
    print(f'  交易号:     {trade_no}')
    print(f'  状态:       {status}')

    # 总结信息
    if collection_name == 'storage_quota_pay_orders':
        quote_type = str(order.get('quota_type', '')).strip()
        if quote_type:
            print(f'  配额类型:   {quote_type}')
    if collection_name == 'homepage_pay_orders':
        quota_type = str(order.get('quota_type', '')).strip()
        if quota_type:
            print(f'  配额类型:   {quota_type}')


def export_csv(all_orders: List[Dict[str, Any]], filename: str) -> None:
    if not all_orders:
        print('[WARN] 无数据可导出')
        return

    fieldnames = [
        'collection', 'order_no', 'uid', 'package_name', 'amount_fen', 'amount_yuan',
        'quota_bytes', 'quota_display', 'pay_channel', 'pay_success_at',
        'third_party_trade_no', 'status', 'quota_granted'
    ]

    filepath = BACKEND_DIR / filename
    try:
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for order in all_orders:
                writer.writerow({
                    'collection': order.get('_collection', ''),
                    'order_no': str(order.get('order_no', '')),
                    'uid': str(order.get('uid', '')),
                    'package_name': str(order.get('package_name', '')),
                    'amount_fen': int(order.get('amount_fen', 0) or 0),
                    'amount_yuan': format_amount(order.get('amount_fen')),
                    'quota_bytes': int(order.get('quota_bytes', 0) or 0),
                    'quota_display': format_quota(order.get('quota_bytes')),
                    'pay_channel': str(order.get('pay_channel', '')),
                    'pay_success_at': format_time(order.get('pay_success_at')),
                    'third_party_trade_no': str(order.get('third_party_trade_no', '')),
                    'status': str(order.get('status', '')),
                    'quota_granted': bool(order.get('quota_granted')),
                })
        print(f'[OK] 已导出到 {filepath}')
    except Exception as e:
        print(f'[ERROR] 导出 CSV 失败: {e}')


def print_summary(storage_orders: List[Dict], homepage_orders: List[Dict]) -> None:
    total_storage = sum(int(o.get('amount_fen', 0) or 0) for o in storage_orders)
    total_homepage = sum(int(o.get('amount_fen', 0) or 0) for o in homepage_orders)

    print(f'\n{"=" * 70}')
    print(f'  汇总统计')
    print(f'{"=" * 70}')
    print(f'  存储配额订单: {len(storage_orders)} 笔，合计 {format_amount(total_storage)}')
    print(f'  主页充值订单: {len(homepage_orders)} 笔，合计 {format_amount(total_homepage)}')
    print(f'  总计:         {len(storage_orders) + len(homepage_orders)} 笔，合计 {format_amount(total_storage + total_homepage)}')
    print(f'{"=" * 70}')


def main() -> None:
    parser = argparse.ArgumentParser(description='查询已支付成功的订单')
    parser.add_argument('--uid', type=str, default='', help='按用户 uid 过滤')
    parser.add_argument('--days', type=int, default=0, help='查询最近 N 天的订单')
    parser.add_argument('--min-amount', type=int, default=0, help='最低金额过滤（单位：分）')
    parser.add_argument('--collection', type=str, default='all',
                        choices=['all', 'storage', 'homepage'],
                        help='指定查询的集合 (默认 all)')
    parser.add_argument('--limit', type=int, default=100, help='每集合最多返回条数 (默认 100)')
    parser.add_argument('--export-csv', action='store_true', help='导出为 CSV 文件')

    args = parser.parse_args()

    db = connect_db()
    if db is None:
        sys.exit(1)

    query = build_query(args)

    print(f'\n查询条件: {query}')
    print(f'查询集合: {args.collection}')
    print(f'最大条数: {args.limit}')

    storage_orders: List[Dict] = []
    homepage_orders: List[Dict] = []

    if args.collection in ('all', 'storage'):
        col = db['storage_quota_pay_orders']
        storage_orders = fetch_orders(col, query, args.limit)
        for o in storage_orders:
            o['_collection'] = 'storage_quota_pay_orders'
        print(f'\n[存储配额订单] 查询到 {len(storage_orders)} 条已支付订单')

    if args.collection in ('all', 'homepage'):
        col = db['homepage_pay_orders']
        homepage_orders = fetch_orders(col, query, args.limit)
        for o in homepage_orders:
            o['_collection'] = 'homepage_pay_orders'
        print(f'[主页充值订单] 查询到 {len(homepage_orders)} 条已支付订单')

    # 打印明细
    all_orders = storage_orders + homepage_orders
    if not all_orders:
        print('\n[INFO] 没有找到符合条件的已支付订单')
        return

    idx = 0
    for order in storage_orders:
        idx += 1
        print_order(order, idx, 'storage_quota_pay_orders')

    for order in homepage_orders:
        idx += 1
        print_order(order, idx, 'homepage_pay_orders')

    print_summary(storage_orders, homepage_orders)

    if args.export_csv:
        export_csv(all_orders, 'paid_orders_export.csv')


if __name__ == '__main__':
    main()