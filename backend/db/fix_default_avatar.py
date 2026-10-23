"""一次性数据修复：qingshi_pro 中 tmp_user_profile / user_profile 的默认头像路径统一。

老默认头像三种写法 -> 新默认头像：
  /static/navigationbar/profile.png  ->  /static/base/史.png
  /static/base/profile.png           ->  /static/base/史.png
  /static/images/profile.png         ->  /static/base/史.png

用法（后端容器内，与迁移脚本同款 URI）：
  预演：python /app/db/fix_default_avatar.py --uri "<URI>" --db qingshi_pro
  正式：python /app/db/fix_default_avatar.py --uri "<URI>" --db qingshi_pro --execute
可重复执行：改完后重跑命中 0 条。
"""

import argparse

from pymongo import MongoClient

OLD_VALUES = [
    '/static/navigationbar/profile.png',
    '/static/base/profile.png',
    '/static/images/profile.png',
]
NEW_VALUE = '/static/base/史.png'
COLLECTIONS = ['tmp_user_profile', 'user_profile']


def main():
    parser = argparse.ArgumentParser(description='统一 qingshi_pro 默认头像路径')
    parser.add_argument('--uri', required=True, help='MongoDB 连接串')
    parser.add_argument('--db', default='qingshi_pro', help='目标库名（默认 qingshi_pro）')
    parser.add_argument('--execute', action='store_true', help='不加则只统计预演，不写库')
    args = parser.parse_args()

    client = MongoClient(args.uri, serverSelectionTimeoutMS=8000)
    client.admin.command('ping')
    database = client[args.db]
    print(f'连接库：{args.db} | 模式: {"正式写入" if args.execute else "预演(不写库)"}')

    total_modified = 0
    for name in COLLECTIONS:
        col = database[name]
        query = {'avatar': {'$in': OLD_VALUES}}
        matched = col.count_documents(query)
        print(f'\n===== {name} | 命中 {matched} 条 =====')
        for old in OLD_VALUES:
            count = col.count_documents({'avatar': old})
            print(f'  {old}: {count} 条')
        for doc in col.find(query, {'uid': 1, 'avatar': 1}).limit(3):
            print(f"  样例 uid={doc.get('uid')} avatar={doc.get('avatar')}")
        if not args.execute:
            continue
        result = col.update_many(query, {'$set': {'avatar': NEW_VALUE}})
        print(f'  已更新 {result.modified_count} 条 -> {NEW_VALUE}')
        total_modified += result.modified_count

    if args.execute:
        print(f'\n[完成] 两个集合共更新 {total_modified} 条')
    else:
        print('\n[预演结束] 确认无误后加 --execute 正式更新。')


if __name__ == '__main__':
    main()
