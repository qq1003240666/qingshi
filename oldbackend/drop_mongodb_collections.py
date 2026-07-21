from utils.mongodb_utils import db_operator


def main():
    # 连接数据库
    database = db_operator.connect()
    if database is None or db_operator.db is None:
        raise RuntimeError('MongoDB 连接失败，请检查 backend/.env 中的 MONGODB_URI 和 MONGODB_DB_NAME')
    
    # 获取所有集合
    collection_names = database.list_collection_names()
    if not collection_names:
        print(f'数据库 {database.name} 当前没有任何集合，无需清理')
        return

    # 展示集合
    print(f'数据库 {database.name} 包含以下集合：')
    for name in collection_names:
        print(f'- {name}')
    
    # 选择清理模式
    print("\n请选择清理模式：")
    print("1 - 仅清空所有集合数据（保留集合结构）")
    print("2 - 删除所有集合（彻底删除集合+数据）")
    
    while True:
        choice = input("\n请输入 1 或 2 选择模式：").strip()
        if choice in ["1", "2"]:
            break
        print("输入无效，请输入 1 或 2！")

    # 二次确认
    mode_text = "清空所有集合数据" if choice == "1" else "删除所有集合"
    confirm = input(f'\n⚠️  确认要【{mode_text}】吗？输入 YES 确认：').strip()
    if confirm != "YES":
        print("已取消清理操作")
        return

    # 执行操作
    print(f"\n开始执行：{mode_text}...")
    for coll_name in collection_names:
        if choice == "1":
            # 模式1：清空数据（保留集合）
            database[coll_name].delete_many({})
            print(f"[清空数据] 已清空集合：{coll_name}")
        else:
            # 模式2：删除集合
            database.drop_collection(coll_name)
            print(f"[删除集合] 已删除集合：{coll_name}")

    print(f"\n✅ 操作完成：{mode_text} 成功！")


if __name__ == '__main__':
    main()
