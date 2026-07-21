# MongoDB 统一操作规范

## 文档目的

`backend/utils/mongodb_utils.py` 是当前项目统一的 MongoDB 数据操作层。

项目中所有直接操作 MongoDB 的后端业务代码，原则上都应该通过这个文件中暴露的 `db_operator` 完成，不要在业务模块里重复创建 `MongoClient` 或直接散写原生数据库调用。

本文件重点说明：

1. `mongodb_utils.py` 的定位
2. 常用方法的职责和返回结构
3. `update_one()` 的使用规范
4. 为了避免误操作，哪些写法是禁止的

## 文件定位

`backend/utils/mongodb_utils.py` 当前提供了统一的数据库基础能力：

- `find_one()`：查询单条数据
- `find_many()`：查询多条数据
- `insert_one()`：插入单条数据
- `insert_many()`：批量插入数据
- `update_one()`：更新单条数据
- `delete_one()`：删除单条数据
- `delete_many()`：批量删除数据
- `transaction_operation()`：执行事务操作

项目中大多数业务修改数据库时，统一使用：

```python
db_operator.update_one(...)
```

如果一个业务需要多步写入且要求原子性，再考虑使用：

```python
db_operator.transaction_operation(...)
```

## 统一返回结构

`mongodb_utils.py` 中的方法都尽量返回统一结构：

```python
{
    'success': True,
    'data': {},
    'message': '操作成功'
}
```

说明：

- `success`：表示数据库操作是否成功执行
- `data`：返回操作结果数据
- `message`：当前操作说明或错误原因

业务层在接收结果时，必须优先判断 `success`，不要默认数据库操作一定成功。

## update_one() 方法说明

### 方法签名

```python
update_one(collection_name, query, update_data, upsert=False, use_set=True)
```

### 参数说明

- `collection_name`：集合名
- `query`：更新条件，必须是非空字典
- `update_data`：更新内容，必须是非空字典
- `upsert`：未匹配到数据时是否自动插入，默认 `False`
- `use_set`：如果 `update_data` 不是 Mongo 操作符表达式，是否自动包装成 `$set`，默认 `True`

### 默认行为

`update_one()` 默认会帮业务层自动处理最常见的普通字段更新。

例如你传入：

```python
{'nickname': '张三', 'bio': '测试简介'}
```

在 `use_set=True` 且 `update_data` 中没有 `$inc`、`$push`、`$unset` 这类操作符时，会自动转换成：

```python
{'$set': {'nickname': '张三', 'bio': '测试简介'}}
```

这样可以减少业务层重复写 `$set` 的成本。

### 返回数据

`update_one()` 成功时会返回：

```python
{
    'success': True,
    'data': {
        'matched_count': 1,
        'modified_count': 1,
        'upserted_id': ''
    },
    'message': '更新成功'
}
```

返回字段说明：

- `matched_count`：匹配到的文档数量
- `modified_count`：实际修改成功的文档数量
- `upserted_id`：如果发生了 upsert 插入，则返回新插入文档 id

## update_one() 使用规范

### 1. `query` 必须是非空字典

这是当前项目最重要的安全限制。

禁止这样写：

```python
db_operator.update_one('user_profile', {}, {'nickname': '张三'})
```

也禁止这样写：

```python
db_operator.update_one('user_profile', None, {'nickname': '张三'})
```

原因：

- 空条件更新会带来误更新风险
- 很容易把集合中的第一条数据错误改掉
- 这种问题在开发阶段不一定容易立刻发现

现在 `update_one()` 已经增加了保护：

- 如果 `query` 不是字典，直接失败
- 如果 `query` 是空字典，直接失败
- 返回信息为：`更新条件不能为空`

### 2. 普通字段更新优先使用默认 `use_set=True`

推荐写法：

```python
db_operator.update_one(
    'user_profile',
    {'uid': uid},
    {'nickname': nickname, 'updated_at': now_text},
    upsert=False,
    use_set=True
)
```

这种场景下不需要手动写 `$set`。

### 3. 需要 Mongo 操作符时直接传操作符字典

例如：

```python
db_operator.update_one(
    'user_profile',
    {'uid': uid},
    {'$inc': {'view_count': 1}}
)
```

由于更新内容中已经带 `$inc`，方法内部不会再重复包一层 `$set`。

### 4. `upsert=True` 只用于明确需要“存在则更新，不存在则创建”的场景

例如：

- 用户配额初始化
- 刷新 token 文档初始化
- 缓存型数据初始化

不要因为图省事，就对普通更新随手加 `upsert=True`。

### 5. 关键业务建议检查 `matched_count`

如果业务强依赖“必须更新到一条已有数据”，建议在业务层继续判断：

- `result['success']`
- `result['data']['matched_count'] > 0`

因为数据库执行成功，不代表一定匹配到了目标数据。

## 推荐示例

### 示例 1：按 uid 更新用户资料

```python
update_result = db_operator.update_one(
    'user_profile',
    {'uid': edit_user_uid},
    {'nickname': nickname, 'bio': bio},
    upsert=False,
    use_set=True
)

if not update_result['success']:
    return build_api_response(500, '修改用户信息失败')
```

### 示例 2：按订单号更新订单状态

```python
db_operator.update_one(
    'storage_quota_pay_orders',
    {'order_no': order_no},
    {
        'pay_status': 'paid',
        'paid_at': paid_at
    },
    upsert=False,
    use_set=True
)
```

### 示例 3：使用 `$inc` 自增字段

```python
db_operator.update_one(
    'stats',
    {'uid': uid},
    {'$inc': {'view_count': 1}},
    upsert=False,
    use_set=True
)
```

## 禁止写法

以下写法在项目中应视为危险用法：

### 禁止空条件更新

```python
db_operator.update_one('user_profile', {}, {'nickname': '张三'})
```

### 禁止缺少唯一或清晰条件的模糊更新

```python
db_operator.update_one('user_profile', {'status': 'active'}, {'nickname': '张三'})
```

如果业务语义是“只更新一条明确的数据”，那条件应该尽量使用唯一标识，例如：

- `uid`
- `org_id`
- `order_no`
- `refresh_token_hash`
- `package_id`

### 禁止在业务层重复创建 MongoClient

不要在模块里重新写：

```python
MongoClient(...)
```

统一使用 `db_operator`。

## 事务说明

如果一个业务需要多步数据库写入，并且这些写入必须整体成功或整体失败，应使用：

```python
db_operator.transaction_operation(operations)
```

事务适合的场景例如：

- 写订单同时扣减库存
- 写上传记录同时扣减用户配额
- 多集合同步更新且不能只成功一半

如果只是单条文档更新，不要滥用事务，优先使用 `update_one()`。

## 结论

`backend/utils/mongodb_utils.py` 是当前项目统一的数据库基础操作层。

其中最常用的写操作入口是 `update_one()`，使用时必须牢记：

1. `query` 必须为非空字典
2. 普通字段更新默认交给 `$set` 自动包装
3. 权限和业务条件要在业务层先判断清楚
4. 关键写操作要检查返回结果，不要只看代码有没有报错
