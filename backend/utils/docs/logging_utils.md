# logging_utils 使用说明

## 文档目的

`backend/utils/logging_utils.py` 是当前项目统一的后端日志初始化与日志获取工具。

它的职责不是执行业务逻辑，而是统一管理：

1. 日志输出格式
2. 控制台日志输出
3. 文件日志输出
4. 日志文件滚动切分
5. 各模块 logger 的统一获取方式

后端各模块需要打印日志时，应该统一通过这个文件获取 logger，不要在业务模块里重复手动创建 handler。

## 文件定位

当前文件主要提供两个公开方法：

- `setup_logging()`：初始化全局日志系统
- `get_logger(module_name)`：获取普通模块 logger
- `get_rotating_file_logger(logger_name, file_name)`：获取独立滚动文件 logger

## 日志目录和文件

当前日志目录和默认日志文件定义在：

- `LOG_DIR`：`backend/logs/`
- `LOG_FILE`：`backend/logs/app.log`

也就是说，默认情况下：

- 控制台会输出日志
- 文件 `backend/logs/app.log` 也会同步记录日志

## 默认日志格式

当前统一日志格式为：

```text
%(asctime)s | %(name)s | %(levelname)s | %(message)s
```

实际效果类似：

```text
2026-07-18 10:00:00 | PROFILE | INFO | 获取用户信息成功
```

字段含义：

- `asctime`：日志时间
- `name`：logger 名称，通常表示模块名
- `levelname`：日志级别
- `message`：日志正文

## setup_logging() 作用

`setup_logging()` 是整个日志系统的初始化入口。

当前行为如下：

1. 如果已经初始化过，则直接返回，避免重复初始化
2. 自动创建日志目录 `backend/logs/`
3. 创建控制台输出 handler
4. 创建文件滚动输出 handler
5. 设置 root logger 级别为 `INFO`
6. 清空 root logger 现有 handlers
7. 重新挂载控制台和文件 handler

这意味着项目日志初始化是全局统一的，不希望每个模块单独配自己的日志输出规则。

## 文件滚动策略

当前使用的是：

```python
RotatingFileHandler
```

配置如下：

- 单个日志文件最大 `5MB`
- 最多保留 `3` 个备份文件
- 编码为 `utf-8`

也就是说日志文件不会无限增长，而是达到阈值后自动滚动切分。

## get_logger(module_name) 用法

这是业务模块最常用的日志获取方式。

示例：

```python
from utils.logging_utils import get_logger

logger = get_logger('PROFILE')
logger.info('获取用户信息成功')
```

使用规则：

1. 模块统一通过 `get_logger()` 获取 logger
2. `module_name` 应该使用明确的模块标识
3. 不要在业务代码里自己创建 `StreamHandler` 或 `RotatingFileHandler`

推荐命名示例：

- `PROFILE`
- `CAREER`
- `ORG`
- `REQUEST`
- `UPLOAD`

## get_rotating_file_logger(logger_name, file_name) 用法

这个方法用于给某些特殊业务创建独立日志文件。

适用场景：

- 内容审核日志
- 上传日志
- 支付回调日志
- 第三方接口调用日志
- 安全类日志

示例：

```python
from utils.logging_utils import get_rotating_file_logger

audit_logger = get_rotating_file_logger('CONTENT_AUDIT', 'content_audit.log')
audit_logger.info('审核记录写入成功')
```

当前方法的实现特点：

1. 会先执行 `setup_logging()`，确保日志目录已初始化
2. 会对 `logger_name + file_name` 做缓存，避免重复创建
3. 同一个 logger 如果已经有对应文件 handler，不会重复挂载
4. `propagate = False`，避免这类专用文件日志重复冒泡到 root logger

## 当前实现细节说明

### 1. root logger 会被重置

`setup_logging()` 中有这段逻辑：

```python
root_logger.handlers.clear()
```

这表示初始化时会清空 root logger 已有 handler，再重新挂统一的控制台和文件 handler。

这样做的目的是避免日志重复输出，但也意味着：

- 如果未来项目里引入别的日志系统
- 或者别的初始化逻辑先往 root logger 上挂了 handler

后执行 `setup_logging()` 时可能会覆盖它们。

因此项目里应统一约定：

- 后端日志配置以 `logging_utils.py` 为唯一入口

### 2. `_initialized` 用于防止重复初始化

当前使用 `_initialized` 标记日志系统是否已初始化。

这样做的好处是：

- 任何地方多次调用 `get_logger()` 都不会重复创建控制台和文件 handler

### 3. `_file_logger_cache` 用于复用独立文件 logger

这保证了：

- 相同 `logger_name + file_name` 组合不会无限新增 handler
- 避免日志重复写入同一个文件

## 推荐使用规范

### 普通业务日志

统一使用：

```python
logger = get_logger('模块名')
```

### 独立文件日志

统一使用：

```python
logger = get_rotating_file_logger('日志名', '文件名.log')
```

### 日志内容建议

日志内容应尽量满足下面要求：

1. 能说明当前操作是什么
2. 能说明当前操作对象是谁
3. 出错时能带上必要上下文
4. 不要打印敏感完整凭证

例如：

- 可以打印 token 前缀
- 不要完整打印 accessToken、refreshToken、手机号、身份证号等敏感信息

## 不推荐的写法

### 不要在业务模块里手动创建 handler

不要这样写：

```python
import logging

logger = logging.getLogger('PROFILE')
handler = logging.StreamHandler()
logger.addHandler(handler)
```

原因：

- 容易导致日志格式不统一
- 容易出现重复日志
- 后期不方便统一维护

### 不要把敏感信息完整写入日志

例如以下内容应避免完整打印：

- accessToken
- refreshToken
- 用户隐私原文
- 完整支付凭证

## 结论

`backend/utils/logging_utils.py` 是当前项目统一的日志基础设施。

所有模块应该通过它获取 logger，保证：

1. 日志格式统一
2. 控制台和文件输出统一
3. 文件滚动规则统一
4. 后期排查问题时日志来源清晰
