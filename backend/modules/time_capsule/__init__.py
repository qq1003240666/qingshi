"""time_capsule 模块：时光胶囊（封存 → 解锁 → 阅读 → 删除）。

集合：
- time_capsules：胶囊主表（文字/图片/视频 + 接收人列表 + 解锁时间）
- time_capsule_receivers：接收关系（每条记录 = 一个接收人 + 一枚胶囊，含已读状态）

接口前缀：/time_capsule
"""
