"""follow 模块：单向关注（好友）与分组管理。

集合：
- user_follow：关注关系（uid → target_uid，含分组与备注）
- user_follow_group：好友分组（默认分组 default 可改名、不可删除）

接口前缀：/follow
说明：单向关注仅用于选人便捷，不产生通知、不涉及对方隐私；虚拟用户也可被关注。
"""
