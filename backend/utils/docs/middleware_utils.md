# middleware_utils 使用说明

## 文档目的

`backend/utils/middleware_utils.py` 用于创建统一的请求日志中间件，并为每个请求生成独立的 `request_id`。

这个文件的核心目标有两个：

1. 统一记录每次请求和响应的日志
2. 给每个请求附加唯一 `request_id`，方便前后端联调和问题追踪

## 文件定位

当前文件主要提供：

- `REQUEST_ID_HEADER = 'X-Request-ID'`
- `create_request_log_middleware()`：创建请求日志中间件

内部还包含一个辅助异步生成器：

- `_async_body_iterator(chunks)`

它的作用是把被读取过的响应体重新包装回响应对象，避免响应 body 被日志逻辑消费掉以后前端收不到数据。

## request_id 的作用

每个进入后端的请求，当前中间件都会生成一个新的：

```python
uuid.uuid4()
```

生成后的 `request_id` 会被写到三个地方：

1. `request.state.request_id`
2. 响应头 `X-Request-ID`
3. 如果响应体是 JSON，则注入响应体字段 `request_id`

这样做的价值是：

- 前端拿到报错后，可以直接提供 `request_id`
- 后端可以通过 `request_id` 去日志中定位对应请求
- 一个请求链路中的日志、响应、排错信息可以串起来

## create_request_log_middleware() 的行为

调用 `create_request_log_middleware()` 后，会返回一个可注册到 FastAPI 的中间件函数。

这个中间件每次请求会执行以下流程。

### 1. 生成 request_id

请求进入后先生成唯一 `request_id`，并挂到：

```python
request.state.request_id
```

后续业务代码如果拿得到 `request` 对象，就可以继续使用这个 request_id。

### 2. 记录开始时间

中间件会记录：

```python
start_time = time.time()
```

用于统计本次请求总耗时。

### 3. 尝试读取请求体

中间件会读取请求 body：

```python
body_bytes = await request.body()
```

然后转换成 UTF-8 文本，用于请求日志打印。

如果读取失败，则兜底使用：

```python
'{}'
```

### 4. 打印请求日志

当前日志格式大致是：

```text
接收请求 | 请求方法 | 请求路径 | 请求体
```

例如：

```text
接收请求 | POST | /get_userinfo | {"select_type":"uid","select_value":"1001"}
```

当前这里记录了：

- 请求方法
- 请求 path
- 请求 body

### 5. 调用实际业务逻辑

通过：

```python
response = await call_next(request)
```

把请求继续传递给后面的路由处理逻辑。

### 6. 读取响应体

中间件会把 `response.body_iterator` 中的内容全部读出来并拼接成完整响应文本。

这样做的目的是为了：

- 给 JSON 响应体注入 `request_id`
- 重新设置响应体内容

### 7. 如果响应体是 JSON，则注入 request_id

中间件会尝试：

1. 把响应体解析为 JSON
2. 如果结果是字典
3. 并且当前响应中没有 `request_id`
4. 则自动添加：

```json
{
  "request_id": "xxxx"
}
```

如果响应不是 JSON，例如：

- 文件流
- 二进制流
- 其他不可解析文本

则跳过注入，不报错。

### 8. 回写响应体和响应头

中间件会把处理后的响应体重新写回响应对象，并额外设置：

- `X-Request-ID`
- `Content-Length`

其中：

- `X-Request-ID` 方便前端或网关层直接从响应头读取
- `Content-Length` 需要同步更新，避免响应长度不一致

### 9. 打印响应日志

请求结束后会打印：

```text
返回响应 | 请求方法 | 请求路径 | 耗时秒数
```

例如：

```text
返回响应 | POST | /get_userinfo | 0.032秒
```

## 当前实现的优点

### 1. request_id 能贯穿请求链路

这对排查线上问题非常有帮助。

前端如果拿到：

- 响应 body 中的 `request_id`
- 或响应头中的 `X-Request-ID`

都可以反馈给后端快速定位日志。

### 2. 统一记录请求和响应耗时

这对性能排查和慢接口定位很有价值。

### 3. 对非 JSON 响应做了兼容

不会因为文件流或特殊响应格式导致中间件报错。

## 当前实现的注意点

### 1. 当前请求日志里还没有直接打印 request_id

现在 `request_id` 已经写入：

- `request.state`
- 响应头
- JSON 响应体

但当前请求开始日志和响应结束日志本身还没有把 `request_id` 打印出来。

这意味着：

- 请求和响应虽然带了 request_id
- 但后端日志文本本身还不能直接按 request_id 搜索到每一条请求日志

如果后面你要继续优化，这里是一个很自然的增强点。

### 2. 请求体会被记录到日志

这有利于调试，但也要注意：

- 不要在日志里长期暴露敏感字段
- 像 token、隐私信息、大文本内容要谨慎处理

### 3. 响应体被整体读出后再回写

这是为了注入 `request_id` 必须做的处理，但也意味着：

- 对非常大的响应体要注意内存开销
- 对流式响应场景要评估是否继续适用这套逻辑

## 推荐接入方式

在 FastAPI 应用初始化时，把这个中间件注册进去。

典型思路是：

```python
from utils.middleware_utils import create_request_log_middleware

app.middleware('http')(create_request_log_middleware())
```

这样所有 HTTP 请求都会自动经过统一日志和 request_id 处理。

## 前后端联调建议

### 后端建议

1. 出错日志里尽量补充 request_id
2. 核心业务日志中尽量带上 request_id
3. 需要问题追踪的接口优先依赖这套中间件

### 前端建议

1. 接口报错时记录响应里的 `request_id`
2. 提交 bug 时把 `request_id` 一并带给后端
3. 不要依赖 `request_id` 做业务判断，它只用于追踪和排错

## 结论

`backend/utils/middleware_utils.py` 是当前项目的统一请求日志与请求链路追踪中间件。

它的核心价值在于：

1. 为每个请求生成唯一 `request_id`
2. 把 `request_id` 同时放进请求上下文、响应头和 JSON 响应体
3. 统一记录请求日志和接口耗时
4. 让前后端排查问题时有一条明确的追踪线索
