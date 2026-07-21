# 刻碑页面前后端对接文档

## 1. 文档范围

本文档对应页面：`pages/discover/engraving/engraving.vue`

目标：

- 统计刻碑页面当前依赖的后端接口数量
- 说明每个接口的用途、调用时机、核心参数
- 说明前端画布、图片、连线、上传、定位的渲染与交互流程

## 2. 接口总览

按页面实际依赖划分为三类：

- `刻碑页面直接调用接口`：11 个
- `页面通过公共上传工具间接调用接口`：2 个
- `页面为“关联生涯/事迹”功能复用的通用接口`：3 个

总计：`13 个唯一后端接口`

如果只统计“刻碑主功能直接相关接口（不含关联人物/事迹、不含公共上传工具）”，则为：

- 核心刻碑接口：`8 个`
- 加上上传链路后的刻碑完整接口：`10 个`

## 3. 刻碑页面直接调用接口（11 个）

### 3.1 `/get_engraving_list`

- 用途：按当前视口范围加载画布内图片数据
- 调用位置：`refreshVisibleEngravings()`
- 调用时机：
  - 页面进入初始化
  - 缩放后重新 settle 视口
  - 拖拽到刷新阈值后
  - 新增图片、删除图片、连线变更后刷新
- 请求参数：
  - `showMinX`
  - `showMaxX`
  - `showMinY`
  - `showMaxY`
- 关键返回字段：
  - `list[].image_id`
  - `list[].image_url`
  - `list[].x`
  - `list[].y`
  - `list[].width`
  - `list[].height`
  - `list[].style`
  - `list[].uid`
  - `list[].uploader_name`
  - `list[].uploader_avatar`
  - `list[].created_at`
  - `list[].related_person`
  - `list[].related_event`
  - `list[].line_list`

### 3.2 `/engraving_image`

- 用途：确认把待摆放图片写入刻碑画布
- 调用位置：`confirmPendingUpload()`
- 调用时机：用户选择本地图片、拖拽摆放并点击“确认摆放”后
- 请求参数：
  - `upload_file_id`
  - `image_url`
  - `x`
  - `y`
  - `width`
  - `height`
  - `style`
  - `related_person`
  - `related_event`

### 3.3 `/get_all_of_my_image`

- 用途：加载“我上传的图片”列表
- 调用位置：`loadMyImages()`
- 调用时机：用户点击“快速跳转”弹窗里的“我上传的图片”

### 3.4 `/delete_of_my_image`

- 用途：删除当前用户自己上传的刻碑图片
- 调用位置：`deleteCurrentImage()`
- 调用时机：图片操作面板中点击“删除图片”
- 请求参数：
  - `image_id`

### 3.5 `/get_nearby_my_engraving_images`

- 用途：获取当前图片附近、可用于连线的目标图片
- 调用位置：`loadNearbyImages()`
- 调用时机：点击图片操作面板中的“添加连线”后
- 请求参数：
  - `image_id`
  - `range_x`
  - `range_y`

### 3.6 `/save_engraving_line`

- 用途：保存两张图片之间的连线关系
- 调用位置：`handleConnectLineTo()`
- 调用时机：在连线面板里选择目标图片并确认连线时
- 请求参数：
  - `image_id`
  - `target_image_id`
  - `line_type`

### 3.7 `/delete_engraving_line`

- 用途：删除两张图片之间已有的连线关系
- 调用位置：`handleDeleteConnectLine()`
- 调用时机：在连线面板里对已连线目标执行取消连线时
- 请求参数：
  - `image_id`
  - `target_image_id`

### 3.8 `/report_image`

- 用途：举报图片
- 调用位置：`confirmReport()`
- 调用时机：图片操作面板中点击“举报图片”并提交
- 请求参数：
  - `image_id`
  - `report_type`
  - `report_content`

### 3.9 `/get_career_list`

- 用途：获取某个人物的生涯列表，用于“关联生涯/事迹”选择
- 调用位置：`loadRelationEvents()`
- 调用时机：用户在上传待摆放图片时，选择要关联事迹的人物后
- 请求参数：
  - `get_uid`
  - `uid`

### 3.10 `/get_events`

- 用途：批量获取事件详情
- 调用位置：`loadRelationEvents()`
- 请求参数：`event_ids`

### 3.11 `/get_event`

- 用途：批量接口未返回时的单条兜底查询
- 调用位置：`loadRelationEvents()`
- 请求参数：`event_id`

说明：这两个接口属于“上传图片时关联事迹”的复用能力，不是刻碑画布本体接口，但页面确实依赖。

## 4. 通过公共上传工具间接调用的接口（2 个）

页面代码通过 `utils/upload.js` 中的 `uploadFilesWithOss()` 发起上传，实际又依赖 2 个后端接口。

### 4.1 `/get_oss_upload_signature`

- 用途：获取 OSS 直传签名
- 调用链：`confirmPendingUpload()` -> `uploadFilesWithOss()` -> `requestOssUploadSignature()`
- 请求参数：
  - `biz_type`
  - `of_uid`
  - `target_type`
  - `custom_object_key`
  - `file_name`
  - `file_size`
  - `content_type`
- 关键返回字段：
  - `host`
  - `object_key`
  - `upload_file_id`
  - `form_data`

### 4.2 `/confirm_oss_upload`

- 用途：OSS 上传成功后，让业务后端确认入库并返回可用 URL
- 调用链：`confirmPendingUpload()` -> `uploadFilesWithOss()` -> `confirmOssUpload()`
- 请求参数：
  - `upload_file_id`
  - `object_key`
- 关键返回字段：
  - `data.upload_file_id`
  - `data.url`
  - `data.file_info`

## 5. 非后端接口但属于关键依赖

### 5.1 OSS 直传

前端通过 `uni.uploadFile()` 直接把文件上传到 OSS `host`，这一步不是业务后端接口，但属于上传链路的一部分。

### 5.2 登录态注入

页面所有 `httpRequest()` 默认自动带 `accessToken`，如果没有 token 会跳登录页。

## 6. 前端渲染总流程

## 6.1 页面初始化

入口：`onLoad()`

执行顺序：

1. 读取设备窗口宽高
2. 恢复本地显示偏好：画布样式、是否隐藏作者信息
3. 调整画布尺寸：`windowWidth * 6`、`windowHeight * 6`
4. 恢复上次缓存的 `showX/showY/scale`
5. 调用 `settleViewport()`
6. 在 `settleViewport()` 里调用 `refreshVisibleEngravings()` 拉取首屏数据

## 6.2 画布坐标模型

页面用了三套关键坐标：

- `showX/showY`
  - 表示当前视口在“世界坐标”中的中心偏移基准
- `offsetX/offsetY`
  - 表示当前大画布 DOM 在屏幕上的实际平移值
- `scale`
  - 表示当前画布缩放值

核心做法：

- 后端永远存世界坐标 `x/y`
- 前端显示时通过 `toRenderX()`、`toRenderY()` 换算成当前画布内坐标
- 真正拖动画面时，不是移动单个图片，而是整体移动 `.engraving-board`

## 6.3 画布容器渲染

模板根容器：

- `.engraving-board`
- 通过 `boardStyle` 设置：
  - 画布背景主题
  - 连线颜色变量 `--engraving-line-color`
  - `width`
  - `height`
  - `transform: translate(...) scale(...)`

说明：

- 画布主题来自 `CANVAS_STYLE_PRESETS`
- 用户切换主题后，仅改变背景和连线颜色，不影响后端数据

## 6.4 图片渲染

数据源：`visibleEngravingList`，实际等于 `engravingList`

后端返回后，前端会在 `refreshVisibleEngravings()` 里对每张图片做一次预处理：

- 挂载 `worldX/worldY`
- 计算当前画布内位置 `renderX/renderY`
- 生成 `styleObject`

模板中每张图片渲染为：

- 外层绝对定位块 `.engraving-item`
- 内部 `<image>` 显示 `image_url`
- 底部信息条 `.engraving-item-meta`
  - 作者名
  - 坐标
  - 上传时间

图片样式支持：

- `circle`
- `rounded`
- `none`

## 6.5 连线渲染

数据源：每张图片返回的 `line_list`

前端不会使用 SVG，也没有用 canvas API 画线，而是使用多个绝对定位 `<view>` 片段模拟线段。

渲染链路：

1. `connectionLines` 遍历 `engravingList`
2. 建立 `image_id -> 图片对象` 映射
3. 对每条 `line_list` 计算起点和终点中心坐标
4. 根据 `line_type` 生成点集
5. 再把点集拆成多个短线段 `<view>` 渲染

支持的线型：

- `straight`：直线
- `smooth_curve_up`：上拱单曲线
- `smooth_curve_down`：下拱单曲线
- `s_curve`：S 型曲线
- `polyline_up`：90 度折线，先竖后横
- `polyline_down`：90 度折线，先横后竖

补充说明：

- 连线在图片层下方渲染
- 连线颜色来自当前画布主题的 `lineColor`
- 目标图片即使不在当前 `imageMap` 内，也可尝试使用 `line_list.target_x/target_y/target_width/target_height` 绘制

## 6.6 拖拽与缩放

### 拖拽

- 开始：`startDrag()`
- 过程：`moveDrag()`
- 结束：`endDrag()`

拖拽时逻辑：

- 更新 `offsetX/offsetY`
- 反推 `showX/showY`
- 达到阈值后触发 `settleViewport()`
- 再重新拉取后端视口数据

### 缩放

- 放大：`zoomIn()`
- 缩小：`zoomOut()`
- 实际计算：`applyScale()`

缩放时会保持当前屏幕中心不变，再通过 `settleViewport()` 重新加载视口内容。

## 6.7 上传图片渲染流程

### 阶段一：本地预览

入口：`handleUploadImage()`

步骤：

1. `chooseLocalImagesForPreview()` 选择本地图片
2. `resolveImageInfo()` 获取宽高
3. `preparePendingUploadPreview()` 生成待摆放卡片
4. 用户在画布上拖拽待摆放卡片，修改大小、样式、关联信息

这一阶段还没有写后端业务数据。

### 阶段二：确认落库

入口：`confirmPendingUpload()`

步骤：

1. `uploadFilesWithOss()` 走 OSS 上传链路，拿到 `upload_file_id` 和 `url`
2. 前端根据当前 `showX/showY/offsetX/offsetY/scale` 反算世界坐标 `x/y`
3. 调用 `/engraving_image` 落库存图
4. 成功后 `refreshVisibleEngravings()` 刷新画布

## 6.8 快速定位与我的图片

快速定位弹窗支持：

- 回到原点
- 预设专区坐标
- 随机跳转
- 我上传的图片

“我上传的图片”来自 `/get_all_of_my_image`，点击其中任意图片会把视口中心跳到该图片位置。

## 6.9 图片操作面板

点击任意图片后，底部操作面板支持：

- 查看大图
- 添加连线
- 查看关联事迹
- 查看关联生涯
- 举报图片
- 删除图片（仅本人可见）

## 7. 关键数据字段说明

### 7.1 图片对象建议字段

- `image_id`：图片唯一标识
- `uid`：上传者 uid
- `uploader_name`：上传者名称
- `uploader_avatar`：上传者头像
- `image_url`：图片地址
- `x` / `y`：世界坐标
- `width` / `height`：显示尺寸
- `style`：`circle | rounded | none`
- `created_at`：上传时间
- `related_person`：关联人物 uid
- `related_event`：关联事件 id
- `line_list`：连线列表

### 7.2 连线对象建议字段

- `target_image_id`
- `line_type`
- `target_x`
- `target_y`
- `target_width`
- `target_height`

## 8. 前后端对齐建议

### 8.1 必须稳定的后端返回字段

以下字段如果缺失，会直接影响渲染：

- `/get_engraving_list` 的 `x/y/width/height/image_url/image_id/style`
- `line_list` 的 `target_image_id/line_type`
- 若目标图片可能不在当前列表中，还需要：`target_x/target_y/target_width/target_height`

### 8.2 建议后端保证的数据格式

- `line_list` 最好始终返回数组，不要有时是字符串、有时是数组
- `created_at` 最好统一成 `YYYY-MM-DD HH:mm:ss`
- `style` 最好限制在：`circle`、`rounded`、`none`

### 8.3 当前前端对异常数据的容错

- `line_list` 是 JSON 字符串时，前端会尝试 `JSON.parse`
- 图片宽高最小值会被前端兜底到 `72`
- 上传时间为空时，前端会显示“暂无时间”

## 9. 文件定位

- 页面主文件：`pages/discover/engraving/engraving.vue`
- 请求封装：`utils/request.js`
- 上传工具：`utils/upload.js`
- 画布主题预设：`pages/relationshipTree/constants.js`

## 10. 结论

当前刻碑页面的接口数量可按三个口径理解：

- `8 个`：刻碑核心接口（画布加载、上传入库、我的图片、删除、连线、举报）
- `10 个`：刻碑完整主链路接口（核心接口 + 上传签名/确认）
- `13 个`：页面运行时全部依赖接口（再加关联生涯/事迹复用接口）

前端渲染核心是：

- 世界坐标 + 大画布平移缩放
- 图片绝对定位渲染
- 连线用多个 `<view>` 线段拼接渲染
- 上传采用“本地预览摆放 -> OSS 上传 -> 业务落库 -> 画布刷新”的两阶段流程
