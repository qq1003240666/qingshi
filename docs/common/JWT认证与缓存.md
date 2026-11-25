# 通用模块 · JWT 认证与缓存 — 业务流程梳理

> **文档定位**：场景级执行说明 —— 按「页面操作 → 接口调用 → 字段变化」串联单个功能，保留操作步骤级细节，不复述产品规则。
> **模块文档**：[模块功能说明](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/模块功能说明.md)（30 秒索引）｜[产品文档](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/产品文档.md)（用户可见行为 / 权限 / 限额）｜[技术设计](file:///E:/Desktop/项目2/青史/核心代码/docs/modules/common/技术设计.md)（接口 / 字段 / 调用链）
> **口径优先级**：代码 > `collections.json` > 模块三件套 > 本文件。若本文与代码不一致，以代码为准，并回改本文与三件套。

> 本文件描述后端统一 JWT 验证机制、token 刷新、体验用户限制，以及用户信息、组织信息、头像/图片、第三方 token 的缓存策略。
> 关联代码：[jwt_utils.py](file:///E:/Desktop/项目2/青史/核心代码/backend/utils/jwt_utils.py)、[auth_deps.py](file:///E:/Desktop/项目2/青史/核心代码/backend/shared/auth_deps.py)、[user_lookup.py](file:///E:/Desktop/项目2/青史/核心代码/backend/shared/user_lookup.py)、[config.py](file:///E:/Desktop/项目2/青史/核心代码/backend/config.py#L33)。

---

## 一、JWT 认证体系总览

本项目采用 **JWT access_token + refresh_token** 双令牌模式：

- **access_token**：JWT 格式，自包含 `uid`，默认 120 分钟过期，无状态（不存服务端）。
- **refresh_token**：随机字符串，存 MongoDB（SHA-256 hash），默认 7 天过期，用于无感刷新 access_token。按「uid + 客户端平台」隔离存储，支持手机 / H5 / 小程序多端同时登录。

```
登录成功
  │
  ├─ generate_jwt_token(uid, 120min) → access_token (JWT)
  │     payload: { uid, iat, exp }
  │
  └─ create_refresh_token(uid, client_platform) → refresh_token (随机字符串)
        存 refresh_tokens: { uid, client_platform, refresh_token_hash, expires_at }
        （uid + client_platform 复合唯一：同端覆盖，异端共存）

┌──────────── 每次请求 ────────────┐
│  Authorization: Bearer {access_token} │
│         │                         │
│         ▼                         │
│  require_valid_token(token)       │
│  → verify_jwt_token(token)        │
│  → 解码 JWT，校验签名 + 过期       │
│  → 返回 { uid }                   │
│         │                         │
│         ▼                         │
│  业务逻辑（用 uid 查库）           │
└───────────────────────────────────┘

access_token 过期
  │
  ▼
POST /get_token (Authorization: Bearer {refresh_token})
  │
  ├─ 查 refresh_tokens（按 token hash），校验 hash + 过期
  ├─ 延长 refresh_token 过期时间（滑动过期）
  └─ generate_jwt_token(uid, 120min) → 新 access_token
```

---

## 二、JWT 生成与验证

### 2.1 生成 access_token

**函数**：`generate_jwt_token(uid, expire_minutes=60)`

```python
payload = {
    'uid': uid.strip(),
    'iat': now,          # 签发时间（Asia/Shanghai 时区）
    'exp': expire_at     # 过期时间 = now + expire_minutes
}
token = jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')
```

| 配置项 | 默认值 | 环境变量 |
|--------|--------|----------|
| access_token 过期时间 | 120 分钟 | `ACCESS_TOKEN_EXPIRE_MINUTES` |
| 签名算法 | HS256 | 固定 |
| 密钥 | — | `JWT_SECRET_KEY` |

**返回**：`{ token, expire_at }`（`expire_at` 为 Unix 时间戳）

### 2.2 验证 access_token

**函数**：`verify_jwt_token(token)`

| 场景 | code | message |
|------|------|---------|
| token 为空 | 400 | 缺少 Token |
| 签名校验通过 | 200 | Token 校验成功，返回 `uid`、`exp` |
| 已过期 | 401 | Token 已过期 |
| 签名无效 | 403 | Token 无效 |
| 其他异常 | 500 | Token 校验异常 |

> **关键**：JWT 验证是无状态的，不需要查库。`uid` 直接从 token payload 中取出，业务层再用 `uid` 查 MongoDB 获取用户信息。

### 2.3 请求级鉴权依赖

**函数**：`require_valid_token(token=Depends(oauth2_scheme))`

- 通过 FastAPI `Depends` 注入到需要鉴权的路由；
- `oauth2_scheme = OAuth2PasswordBearer(tokenUrl='get_token', auto_error=False)`；
- 从 `Authorization: Bearer {token}` 头提取 token；
- 调用 `verify_jwt_token`，返回 payload（含 `uid`）。

### 2.4 体验用户限制

**函数**：`ensure_experience_user_action_allowed(payload, action_type)`

- 体验用户 uid 固定为 `EXPERIENCE_USER_UID`（`'100000000000000000'`）；
- `action_type='upload'` → 返回「体验用户暂不支持上传媒体资源」；
- 其他写操作 → 返回「体验用户暂不支持修改数据」；
- 正常用户返回 `None`（放行）。

---

## 三、Token 刷新机制（`/get_token`）

### 3.1 Refresh Token 存储

`refresh_tokens` 集合字段：

| 字段 | 说明 |
|------|------|
| `uid` | 用户 uid |
| `client_platform` | 客户端平台（mp-weixin/mp-toutiao/h5/app-plus/unknown），用于多端会话隔离 |
| `refresh_token_hash` | refresh_token 的 SHA-256 hash（不存明文） |
| `expires_at` | 过期时间文本 |

**多端登录**：`uid + client_platform` 为复合唯一索引。同一用户在不同平台登录时会各自写入一条记录并行共存；同一平台重复登录只覆盖自己的旧会话，不会影响其他端。平台来源优先级：请求头 `X-Client-Platform` > 请求体 `client_platform` / `platform` > UA 兜底 > `unknown`（由 `normalize_client_platform` 归一化）。

### 3.2 刷新流程

| 步骤 | 动作 | 说明 |
|------|------|------|
| 1 | 提取 refresh_token | 从 Authorization 头 |
| 2 | 查 refresh_tokens | `get_refresh_token_record` 支持 hash 匹配 + 明文 fallback |
| 3 | 校验过期 | `now_ts() > expires_at` → 返回 403「登录已过期」 |
| 4 | 校验用户存在 | `get_user_auth_by_field('uid', uid)` |
| 5 | 滑动续期 | 更新 `expires_at = now + REFRESH_TOKEN_EXPIRE_MINUTES`（默认 7 天） |
| 6 | 生成新 access_token | `generate_jwt_token(uid, ACCESS_TOKEN_EXPIRE_MINUTES)` |

| 配置项 | 默认值 | 环境变量 |
|--------|--------|----------|
| refresh_token 过期时间 | 7 天 | `REFRESH_TOKEN_EXPIRE_MINUTES` |

> **安全设计**：refresh_token 只存 hash，不存明文；每次刷新续期（滑动过期），保持用户活跃会话不中断。

---

## 四、缓存策略

### 4.1 用户信息缓存 — **无缓存，直查 MongoDB**

**函数**：`get_user_profile(uid)` / `get_tmp_user_profile(uid)` / `get_userinfo_by_uid(uid)`

```python
# 直接查 MongoDB，无任何缓存层
result = db_operator.find_one('user_profile', {'uid': uid})
```

| 特性 | 说明 |
|------|------|
| 缓存介质 | 无 |
| 缓存 Key | — |
| 过期时间 | — |
| 一致性 | 每次查询都是最新数据 |

**查询优先级**：`user_profile` → `tmp_user_profile`（临时用户）。

> **设计取舍**：用户信息变更不频繁但要求强一致（昵称、头像等需即时生效），且项目未引入 Redis，因此采用直查 MongoDB。`user_profile.uid` 有唯一索引，查询性能可接受。

### 4.2 组织信息缓存 — **无缓存，直查 MongoDB**

组织信息存储在 `org_profile` 集合，业务层通过 `db_operator.find_one('org_profile', {...})` 直接查询，无缓存层。

| 特性 | 说明 |
|------|------|
| 缓存介质 | 无 |
| 一致性 | 每次查询都是最新数据 |

### 4.3 头像/图片缓存 — **无服务端缓存，直接返回 OSS 公开 URL**

**函数**：`build_oss_public_url(object_key)`

```python
# 直接拼接 OSS 公开访问 URL，无服务端代理/缓存
if OSS_PUBLIC_BASE_URL:
    return f"{OSS_PUBLIC_BASE_URL.rstrip('/')}/{normalized_object_key}"
return f"{get_oss_upload_host().rstrip('/')}/{normalized_object_key}"
```

| 特性 | 说明 |
|------|------|
| 缓存介质 | 无（OSS 侧由 CDN/浏览器缓存） |
| URL 生成 | 每次实时拼接，不缓存 URL 字符串 |
| 缓存头 | 未设置 `Cache-Control`，依赖 OSS/CDN 默认策略 |

> **设计说明**：头像和图片通过 OSS 公开 URL 直接访问，不经过后端代理。缓存完全交给 OSS/CDN 和浏览器。Object Key 包含时间戳和随机串，更新头像时生成新 key，天然避免缓存脏读。

### 4.4 第三方 Access Token 缓存 — **内存字典缓存**

这是项目中**唯一**的服务端缓存层，用于缓存微信/抖音平台的 access_token（调用第三方 API 所需，有频率限制）。

**缓存对象**（定义在 [config.py](file:///E:/Desktop/项目2/青史/核心代码/backend/config.py#L34)）：

```python
WECHAT_TOKEN_CACHE = {'access_token': '', 'expire_at': 0}
DOUYIN_TOKEN_CACHE = {'access_token': '', 'expire_at': 0}
```

**读取逻辑**：

```python
if cache['access_token'] and current_time < cache['expire_at']:
    return cache['access_token']   # 命中缓存
# 否则调用第三方接口获取新 token
cache['access_token'] = new_token
cache['expire_at'] = current_time + expires_in - 200   # 提前 200 秒过期
```

| 特性 | 说明 |
|------|------|
| 缓存介质 | 进程内存（dict） |
| 缓存 Key | 单一全局对象（每种平台一个） |
| 过期时间 | 第三方返回的 `expires_in` - 200 秒（提前过期容错） |
| 一致性 | 进程内共享，多进程部署时各进程独立缓存 |
| 失效方式 | 时间过期自动重新获取 |

> **注意**：内存缓存在进程重启后丢失，多进程部署时每个进程会各自缓存一份（可能多次调用第三方接口，但频率极低，可接受）。

---

## 五、缓存策略对比总表

| 数据类型 | 缓存介质 | 缓存 Key | 过期时间 | 一致性 | 失效方式 |
|----------|----------|----------|----------|--------|----------|
| 用户信息 | 无（直查 MongoDB） | — | — | 强一致 | — |
| 组织信息 | 无（直查 MongoDB） | — | — | 强一致 | — |
| 头像/图片 | 无（OSS 公开 URL） | — | — | 强一致（新 key 天然失效） | — |
| 微信 access_token | 进程内存 dict | 全局单例 | expires_in - 200s | 最终一致 | 时间过期 |
| 抖音 access_token | 进程内存 dict | 全局单例 | expires_in - 200s | 最终一致 | 时间过期 |
| JWT access_token | 无（自包含） | — | 120 分钟 | 强一致（签发即有效） | 签名过期 |
| refresh_token | MongoDB | refresh_token_hash | 7 天（滑动续期） | 强一致 | 过期/登出删除 |

---

## 六、关键设计决策

1. **JWT 无状态验证**：access_token 自包含 `uid`，验证不需要查库，降低数据库压力，支持水平扩展。
2. **双令牌分离**：access_token 短有效期（120min）降低泄露风险，refresh_token 长有效期（7天）+ 滑动续期保证用户体验。
3. **refresh_token 只存 hash**：即使数据库泄露，攻击者无法直接使用 refresh_token。
4. **用户/组织信息不缓存**：未引入 Redis，且用户信息要求强一致，直查 MongoDB（uid 有唯一索引）。
5. **头像用新 Object Key 失效缓存**：更新头像生成新 key，旧 URL 自然失效，无需主动刷新 CDN。
6. **第三方 token 内存缓存**：微信/抖音 access_token 有调用频率限制，用进程内存 dict 缓存，提前 200 秒过期容错。
