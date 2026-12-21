"""
AI 工具注册表（MCP 风格 Function Calling）。

将小程序的后端操作封装为可被大模型调用的工具，分为两类：
- 读工具（READ_TOOLS）：查询类，模型在对话循环中直接执行，拿到结果后自然回答用户。
- 写工具（WRITE_TOOLS）：修改类（新增生涯、创建时光胶囊等），模型发起调用后
  由后端转换为跳转对应表单页的 navigate action，让用户确认信息并补充照片后自行发布。

所有执行函数都接受 (name, arguments, uid) 并返回 dict：
- 成功：{'success': True, 'data': ...}（读）或包含业务结果的 dict（写）
- 失败：{'success': False, 'message': ...}
"""
from typing import Any, Dict, List

from utils.logging_utils import get_logger

logger = get_logger('AI_TOOLS')

# 事件类型枚举（与 SYSTEM_PROMPT 中的事件类型表保持一致）
EVENT_TAG_VALUES = [
    'record', 'birthday', 'happy', 'family', 'friend', 'party', 'festival',
    'work', 'study', 'growth', 'achievement', 'challenge', 'idea', 'memorial',
    'summary', 'travel', 'scenery', 'food', 'memory', 'sad',
    'love', 'consume', 'save', 'turning',
]

READ_TOOLS = {
    'get_career_list',
    'get_career_events_detail',
    'get_message_list',
    'get_message_detail',
    'get_unread_message_count',
    'find_managed_users',
    'get_manageable_user_detail',
    'get_follow_list',
    'search_user',
    'get_org_list',
    'get_org_members',
    'get_org_career_list',
    'get_time_capsule_list',
    'get_time_capsule_detail',
    'get_share_list',
    'get_family_relations',
    'get_event_comments',
}

# 跳转类工具：只把用户带到对应页面自行确认操作，绝不落库。
# 与 WRITE_TOOLS 的区别是它们不会进入 /ai/execute，前端无法用它们直接改数据。
NAVIGATE_TOOLS = {
    'edit_career_event',
    'set_event_privacy',
    'delete_career_event',
    'add_family_member',
    'remove_family_member',
    'delete_time_capsule',
    'mark_time_capsule_read',
    'add_event_comment',
    'like_event',
    'update_profile',
    'approve_message',
}

# 真正会落库的写工具（必须经过用户确认后由 /ai/execute 执行）
WRITE_TOOLS = {
    'add_career_event',
    'create_time_capsule',
}


def build_tool_definitions() -> List[Dict[str, Any]]:
    """返回 OpenAI 兼容的 tools 参数（DeepSeek 支持）。"""
    return [
        {
            'type': 'function',
            'function': {
                'name': 'get_career_list',
                'description': '查询某位用户（默认是当前用户自己）的生涯/经历事件列表。可以按事件类型、年份、月份筛选，也可以按关键词搜索标题和内容。返回摘要信息（content 前120字，不含 location）。仅当已明确目标用户 uid 时调用；用户用亲属称谓（爷爷/奶奶/外公等）表达目标但拿不到 uid 时不要调用本工具，应返回 find_user 流程按家族关系链定位。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '目标用户uid，不填则查询当前用户自己'},
                        'event_tag': {'type': 'string', 'enum': EVENT_TAG_VALUES, 'description': '事件类型标签，如 work/travel/study 等'},
                        'year': {'type': 'integer', 'description': '筛选年份，如 2024'},
                        'month': {'type': 'integer', 'description': '筛选月份，1-12'},
                        'keyword': {'type': 'string', 'description': '标题或内容的模糊关键词'},
                        'limit': {'type': 'integer', 'description': '最多返回条数，默认 30'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_career_events_detail',
                'description': '查询生涯事件的完整详情（包含完整 content 正文和 location 位置信息），用于需要阅读事件全部内容的场景，如分析年终总结里的存款数字、回顾旅行去过的具体地点、总结工作经历细节等。参数和 get_career_list 一致，但返回的 content 是完整的、不截断的，且包含 location 对象（name/address/latitude/longitude）。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '目标用户uid，不填则查询当前用户自己'},
                        'event_tag': {'type': 'string', 'enum': EVENT_TAG_VALUES, 'description': '事件类型标签，如 work/travel/study 等'},
                        'year': {'type': 'integer', 'description': '筛选年份，如 2024'},
                        'month': {'type': 'integer', 'description': '筛选月份，1-12'},
                        'keyword': {'type': 'string', 'description': '标题或内容的模糊关键词'},
                        'limit': {'type': 'integer', 'description': '最多返回条数，默认 30'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_message_list',
                'description': '查询当前用户的消息列表，可选已收到/已发送/系统/全部。用于查看互动消息和待审批消息。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'tab': {'type': 'string', 'enum': ['all', 'received', 'sent', 'system'], 'description': '消息类型：all=全部，received=收到，sent=发送，system=系统'},
                        'page': {'type': 'integer', 'description': '页码，默认1'},
                        'page_size': {'type': 'integer', 'description': '每页条数，默认20，最多50'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_unread_message_count',
                'description': '查询当前用户有多少条未读消息。',
                'parameters': {'type': 'object', 'properties': {}, 'required': []},
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'find_managed_users',
                'description': '查找当前用户可管理的虚拟用户列表。仅当用户用具体姓名/昵称（如"王明"）点名非本人时才调用本工具；用户用亲属称谓（爸爸/妈妈/爷爷/奶奶等）表达目标时不要调用本工具，应返回 find_user 流程按家族关系链定位。',
                'parameters': {'type': 'object', 'properties': {}, 'required': []},
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_time_capsule_list',
                'description': '查询当前用户的时光胶囊列表（自己写的、别人写给自己的，或全部）。用于查看胶囊、打开某条胶囊详情时先拿到 capsule_id。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'tab': {'type': 'string', 'enum': ['mine', 'received', 'all'], 'description': 'mine=我写的，received=别人写给我的，all=全部，默认 all'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_share_list',
                'description': '查询当前用户的生涯分享列表。用于查看/打开某条共享生涯时先拿到 share_id。',
                'parameters': {'type': 'object', 'properties': {}, 'required': []},
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_family_relations',
                'description': '查询某位用户（默认自己）的家族关系：父母、配偶、子女、兄弟姐妹及各自昵称、生日、性别和数量。用于回答"有几个孩子/有几个兄弟姐妹/配偶是谁/父母是谁"等家庭关系问题。仅当已明确目标用户 uid 时调用；用户用亲属称谓（爷爷/奶奶/四姨等）表达且拿不到 uid 时不要调用本工具，应走 find_user 流程。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '目标用户uid，不填则查询当前用户自己'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'add_career_event',
                'description': '为某位用户（默认自己）新增一条生涯/经历事件记录。会跳转到生涯新增页面，让用户确认信息并补充照片后发布。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '目标用户uid，不填则记录到当前用户自己名下'},
                        'title': {'type': 'string', 'description': '事件标题'},
                        'content': {'type': 'string', 'description': '事件详细内容描述'},
                        'start_date': {'type': 'string', 'description': '开始日期，格式 YYYY-MM-DD'},
                        'end_date': {'type': 'string', 'description': '结束日期，格式 YYYY-MM-DD，阶段事件时填写'},
                        'event_tag': {'type': 'string', 'enum': EVENT_TAG_VALUES, 'description': '事件类型标签，默认 record'},
                        'is_stage': {'type': 'boolean', 'description': '是否为跨时间段阶段事件，默认 false'},
                        'location': {'type': 'string', 'description': '事件发生地点名称'},
                    },
                    'required': ['title', 'start_date'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'create_time_capsule',
                'description': '创建一条时光胶囊（给未来某个时间解封的信/留言）。会跳转到时光胶囊创建页面，让用户确认信息并补充照片后封存。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'title': {'type': 'string', 'description': '胶囊标题'},
                        'text_content': {'type': 'string', 'description': '胶囊正文内容'},
                        'unlock_date': {'type': 'string', 'description': '解封日期，格式 YYYY-MM-DD'},
                        'receiver_uid_list': {'type': 'array', 'items': {'type': 'string'}, 'description': '接收人uid列表，不填则默认写给未来的自己'},
                    },
                    'required': ['title', 'unlock_date'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_message_detail',
                'description': '查询某条消息的完整详情（标题、正文、审批内容、关联对象等）。用于回答"这条消息说了什么""这个申请要不要同意"。先通过 get_message_list 拿到 message_id。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'message_id': {'type': 'string', 'description': '消息ID'},
                    },
                    'required': ['message_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_manageable_user_detail',
                'description': '查询自己代管的虚拟用户详情与关联情况：资料、生涯事件数、族谱/组织/画布关联。用于判断该用户为什么删不掉，或了解ta还有哪些记录。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '虚拟用户uid'},
                    },
                    'required': ['target_uid'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_follow_list',
                'description': '查询我关注的好友列表及分组。可按分组筛选。用于回答"我关注了谁""好友分组有哪些""某个好友在哪个分组"。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'group_id': {'type': 'string', 'description': '分组ID，不填或all表示全部'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'search_user',
                'description': '找人：支持 11 位手机号、18 位 UID 精确查询，也支持按昵称关键词在我的好友和代管用户里模糊搜索。仅当好友列表和代管列表都定位不到、或用户直接给出手机号/UID时调用。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'keyword': {'type': 'string', 'description': '手机号、UID 或昵称关键词'},
                    },
                    'required': ['keyword'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_org_list',
                'description': '查询我加入的全部组织（公司/学校/社团等），含组织名、我的角色、是否管理员。用于回答"我在哪些组织""我是不是管理员"。',
                'parameters': {'type': 'object', 'properties': {}, 'required': []},
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_org_members',
                'description': '查询某个组织的全部成员（仅组织管理员可调用）。返回成员昵称与角色标签。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'org_id': {'type': 'string', 'description': '组织ID'},
                    },
                    'required': ['org_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_org_career_list',
                'description': '查询某个组织的生涯事件列表（组织大事记），可按年份、标签、关键词筛选。用于回答"我们组织有哪些大事""公司去年发生了什么"。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'org_id': {'type': 'string', 'description': '组织ID'},
                        'event_tag': {'type': 'string', 'enum': EVENT_TAG_VALUES, 'description': '事件类型标签'},
                        'year': {'type': 'integer', 'description': '筛选年份'},
                        'keyword': {'type': 'string', 'description': '标题或内容关键词'},
                        'limit': {'type': 'integer', 'description': '最多返回条数，默认30'},
                    },
                    'required': ['org_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_time_capsule_detail',
                'description': '查询某条时光胶囊的详情。未到解锁时间时只返回标题和解锁日期，不返回正文。先通过 get_time_capsule_list 拿到 capsule_id。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'capsule_id': {'type': 'string', 'description': '胶囊ID'},
                    },
                    'required': ['capsule_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'get_event_comments',
                'description': '查询某条生涯事件的评论列表（分页）。用于回答"有人评论我吗""这条事件大家说了什么"。先通过 get_career_list 拿到 event_id。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '事件ID'},
                        'page': {'type': 'integer', 'description': '页码，默认1'},
                        'page_size': {'type': 'integer', 'description': '每页条数，1-50，默认20'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'edit_career_event',
                'description': '修改某条生涯事件的标题/内容/时间等。不会直接改数据，只会跳转到编辑页面并带上 event_id 预填，由用户确认后保存。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '要编辑的事件ID'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'set_event_privacy',
                'description': '设置某条生涯事件的可见范围（公开/仅自己/指定人）。不直接改数据，跳转到事件详情页由用户设置。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '事件ID'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'delete_career_event',
                'description': '删除某条生涯事件。删除不可恢复，且共享事件会让所有共同经历人同时失去记录。不直接删，跳转到事件详情页由用户自行确认删除。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '事件ID'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'add_family_member',
                'description': '给族谱添加家庭成员。不直接写，跳转到族谱页由用户选择关系并走原有审批流程。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '要添加的用户uid，可留空'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'remove_family_member',
                'description': '从族谱移除家庭成员。不直接写，跳转到族谱页由用户自行操作。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'target_uid': {'type': 'string', 'description': '要移除的用户uid，可留空'},
                    },
                    'required': [],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'delete_time_capsule',
                'description': '删除某条时光胶囊。不直接删，跳转到胶囊详情页由用户自行确认。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'capsule_id': {'type': 'string', 'description': '胶囊ID'},
                    },
                    'required': ['capsule_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'mark_time_capsule_read',
                'description': '把收到的时光胶囊标记为已读。不直接改，跳转到胶囊详情页由用户操作。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'capsule_id': {'type': 'string', 'description': '胶囊ID'},
                    },
                    'required': ['capsule_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'add_event_comment',
                'description': '给某条生涯事件发表评论。不直接发，跳转到事件详情页由用户输入后发送。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '事件ID'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'like_event',
                'description': '给某条生涯事件点赞。不直接点，跳转到事件详情页由用户操作。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'event_id': {'type': 'string', 'description': '事件ID'},
                    },
                    'required': ['event_id'],
                },
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'update_profile',
                'description': '修改个人资料（昵称、生日、简介等）。不直接改，跳转到个人资料页由用户填写。',
                'parameters': {'type': 'object', 'properties': {}, 'required': []},
            },
        },
        {
            'type': 'function',
            'function': {
                'name': 'approve_message',
                'description': '处理一条待审批消息（同意/拒绝加家人、加组织等）。不直接审批，跳转到消息详情页由用户确认。先通过 get_message_detail 确认是哪条消息。',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'message_id': {'type': 'string', 'description': '消息ID'},
                    },
                    'required': ['message_id'],
                },
            },
        },
    ]


# ---------------------------------------------------------------------------
# 读工具执行
# ---------------------------------------------------------------------------

def _read_career_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.career.service import (
        ensure_career_timeline_document,
        filter_career_event_link_list_by_permission,
        build_career_event_list_from_link_items,
        resolve_user_career_access,
        get_shared_career_event_ids,
    )
    from shared.user_lookup import ensure_existing_user_uid

    target_uid = (str(args.get('target_uid') or '').strip()) or uid
    if not ensure_existing_user_uid(target_uid):
        return {'success': False, 'message': '目标用户不存在'}

    access = resolve_user_career_access(uid, target_uid, entry='family')
    if access['mode'] == 'denied':
        return {'success': False, 'message': access.get('message') or '你没有权限查看该用户的生涯'}

    timeline_document = ensure_career_timeline_document(target_uid)
    link_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
    apply_privacy_filter = True
    if access['mode'] == 'shared':
        allowed_ids = set(get_shared_career_event_ids(access['share_id']))
        link_list = [item for item in link_list if isinstance(item, dict) and str(item.get('event_id', '')).strip() in allowed_ids]
        apply_privacy_filter = False
    else:
        link_list = filter_career_event_link_list_by_permission(link_list, uid, target_uid, 'user', target_uid)
    event_list = build_career_event_list_from_link_items(link_list, uid, target_uid, 'user', target_uid, content_preview_limit=5000, apply_privacy_filter=apply_privacy_filter)

    # 过滤
    year = args.get('year')
    month = args.get('month')
    event_tag = (str(args.get('event_tag') or '').strip())
    keyword = (str(args.get('keyword') or '').strip())
    filtered = list(event_list)
    if isinstance(year, int):
        filtered = [it for it in filtered if str(it.get('start_date', '')).strip()[:4] == str(year)]
    if isinstance(month, int):
        filtered = [it for it in filtered if str(it.get('start_date', '')).strip()[5:7] == f'{int(month):02d}']
    if event_tag:
        filtered = [it for it in filtered if str(it.get('event_tag', '')).strip() == event_tag]
    if keyword:
        k = keyword.lower()
        filtered = [it for it in filtered if k in str(it.get('title', '')).lower() or k in str(it.get('content', '')).lower()]

    limit = int(args.get('limit') or 30)
    filtered = filtered[:limit]

    summaries = []
    for it in filtered:
        summary = {
            'event_id': str(it.get('event_id', '')).strip(),
            'title': str(it.get('title', '')).strip(),
            'start_date': str(it.get('start_date', '')).strip(),
            'event_tag': str(it.get('event_tag', '')).strip(),
            'is_Stage': bool(it.get('is_Stage', False)),
        }
        end_date = str(it.get('end_date', '')).strip()
        if end_date:
            summary['end_date'] = end_date
        content_text = str(it.get('content', '')).strip()
        if content_text:
            summary['content'] = content_text[:120]
        summaries.append(summary)
    return {'success': True, 'data': {'count': len(summaries), 'events': summaries}}


def _read_career_events_detail(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """查询生涯事件完整详情（完整 content + location），专供 AI 分析使用。"""
    from modules.career.service import (
        ensure_career_timeline_document,
        filter_career_event_link_list_by_permission,
        build_career_event_list_from_link_items,
        resolve_user_career_access,
        get_shared_career_event_ids,
    )
    from shared.user_lookup import ensure_existing_user_uid

    target_uid = (str(args.get('target_uid') or '').strip()) or uid
    if not ensure_existing_user_uid(target_uid):
        return {'success': False, 'message': '目标用户不存在'}

    access = resolve_user_career_access(uid, target_uid, entry='family')
    if access['mode'] == 'denied':
        return {'success': False, 'message': access.get('message') or '你没有权限查看该用户的生涯'}

    timeline_document = ensure_career_timeline_document(target_uid)
    link_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
    apply_privacy_filter = True
    if access['mode'] == 'shared':
        allowed_ids = set(get_shared_career_event_ids(access['share_id']))
        link_list = [item for item in link_list if isinstance(item, dict) and str(item.get('event_id', '')).strip() in allowed_ids]
        apply_privacy_filter = False
    else:
        link_list = filter_career_event_link_list_by_permission(link_list, uid, target_uid, 'user', target_uid)
    event_list = build_career_event_list_from_link_items(link_list, uid, target_uid, 'user', target_uid, content_preview_limit=5000, apply_privacy_filter=apply_privacy_filter)

    year = args.get('year')
    month = args.get('month')
    event_tag = (str(args.get('event_tag') or '').strip())
    keyword = (str(args.get('keyword') or '').strip())
    filtered = list(event_list)
    if isinstance(year, int):
        filtered = [it for it in filtered if str(it.get('start_date', '')).strip()[:4] == str(year)]
    if isinstance(month, int):
        filtered = [it for it in filtered if str(it.get('start_date', '')).strip()[5:7] == f'{int(month):02d}']
    if event_tag:
        filtered = [it for it in filtered if str(it.get('event_tag', '')).strip() == event_tag]
    if keyword:
        k = keyword.lower()
        filtered = [it for it in filtered if k in str(it.get('title', '')).lower() or k in str(it.get('content', '')).lower()]

    limit = int(args.get('limit') or 30)
    filtered = filtered[:limit]

    summaries = []
    for it in filtered:
        summary = {
            'event_id': str(it.get('event_id', '')).strip(),
            'title': str(it.get('title', '')).strip(),
            'start_date': str(it.get('start_date', '')).strip(),
            'event_tag': str(it.get('event_tag', '')).strip(),
            'is_Stage': bool(it.get('is_Stage', False)),
        }
        end_date = str(it.get('end_date', '')).strip()
        if end_date:
            summary['end_date'] = end_date
        content_text = str(it.get('content', '')).strip()
        if content_text:
            summary['content'] = content_text
        location = it.get('location')
        if isinstance(location, dict) and location:
            loc_data = {}
            name = str(location.get('name', '')).strip()
            address = str(location.get('address', '')).strip()
            latitude = location.get('latitude')
            longitude = location.get('longitude')
            if name:
                loc_data['name'] = name
            if address:
                loc_data['address'] = address
            if latitude is not None:
                loc_data['latitude'] = latitude
            if longitude is not None:
                loc_data['longitude'] = longitude
            if loc_data:
                summary['location'] = loc_data
        summaries.append(summary)
    return {'success': True, 'data': {'count': len(summaries), 'events': summaries}}


def _read_message_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from shared.time_utils import parse_request_int_field
    from modules.message.service import build_message_list_query, build_message_list_item
    from utils.mongodb_utils import db_operator

    tab = (str(args.get('tab') or 'all').strip().lower()) or 'all'
    page = parse_request_int_field(args.get('page', 1), default=1) or 1
    page_size = parse_request_int_field(args.get('page_size', 20), default=20) or 20
    page = max(page, 1)
    page_size = max(min(page_size, 50), 1)

    query = build_message_list_query(tab, uid)
    collection = db_operator.get_collection('messages')
    if collection is None:
        return {'success': False, 'message': '消息数据不可用'}
    skip = (page - 1) * page_size
    documents = list(collection.find(query).sort([('carete_at', -1), ('message_id', -1)]).skip(skip).limit(page_size))
    items = []
    for doc in documents:
        if isinstance(doc, dict):
            doc.pop('_id', None)
            items.append(build_message_list_item(doc))
    return {'success': True, 'data': {'count': len(items), 'list': items}}


def _read_unread_message_count(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.message.service import get_unread_message_count_for_user
    result = get_unread_message_count_for_user(uid)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询失败')}
    return {'success': True, 'data': {'unread_count': result.get('data', {}).get('unread_count', 0)}}


def _read_find_managed_users(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.profile.service import get_manageable_tmp_user_list
    from shared.user_lookup import get_userinfo_by_uid

    result = get_manageable_tmp_user_list(uid)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询失败')}
    users = []
    for managed_uid in (result.get('data', {}).get('list') or []):
        userinfo = get_userinfo_by_uid(managed_uid)
        if not userinfo:
            continue
        nickname = str(userinfo.get('nickname', '')).strip()
        if not nickname:
            continue
        users.append({'uid': managed_uid, 'nickname': nickname})
    return {'success': True, 'data': {'users': users}}


def _read_time_capsule_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from utils.mongodb_utils import db_operator
    from modules.time_capsule.service import format_time_capsule_datetime_text

    tab = (str(args.get('tab') or 'all').strip().lower()) or 'all'
    items = []
    seen = set()

    def _append_mine():
        result = db_operator.find_many('time_capsules', query={'sender_uid': uid, 'status': 'active'}, sort=[('created_at', -1)], limit=50)
        for doc in (result.get('data') or []) if result.get('success') else []:
            if not isinstance(doc, dict):
                continue
            cid = str(doc.get('capsule_id', '')).strip()
            if not cid or cid in seen:
                continue
            seen.add(cid)
            items.append({
                'capsule_id': cid,
                'title': str(doc.get('title', '')).strip(),
                'unlock_date': str(doc.get('unlock_date', '')).strip(),
                'create_time': format_time_capsule_datetime_text(doc.get('created_at') or doc.get('create_time')),
                'status': str(doc.get('status', 'active')).strip() or 'active',
                'direction': 'mine',
            })

    def _append_received():
        receiver_result = db_operator.find_many('time_capsule_receivers', query={'receiver_uid': uid}, sort=[('created_at', -1)], limit=50)
        receiver_docs = (receiver_result.get('data') or []) if receiver_result.get('success') else []
        capsule_ids = [str(d.get('capsule_id', '')).strip() for d in receiver_docs if isinstance(d, dict) and str(d.get('capsule_id', '')).strip()]
        capsule_map = {}
        if capsule_ids:
            capsule_result = db_operator.find_many('time_capsules', query={'capsule_id': {'$in': capsule_ids}, 'status': 'active'}, limit=len(capsule_ids))
            raw_capsules = (capsule_result.get('data') or []) if capsule_result.get('success') else []
            capsule_map = {str(d.get('capsule_id', '')).strip(): d for d in raw_capsules if isinstance(d, dict)}
        for doc in receiver_docs:
            if not isinstance(doc, dict):
                continue
            cid = str(doc.get('capsule_id', '')).strip()
            if not cid or cid in seen:
                continue
            capsule_doc = capsule_map.get(cid) or {}
            seen.add(cid)
            items.append({
                'capsule_id': cid,
                'title': str(capsule_doc.get('title', '')).strip() or '（未命名胶囊）',
                'unlock_date': str(capsule_doc.get('unlock_date', '')).strip(),
                'create_time': format_time_capsule_datetime_text(capsule_doc.get('created_at') or doc.get('created_at')),
                'status': str(capsule_doc.get('status', 'active')).strip() or 'active',
                'direction': 'received',
            })

    if tab in ('mine', 'all'):
        _append_mine()
    if tab in ('received', 'all'):
        _append_received()

    return {'success': True, 'data': {'count': len(items), 'capsules': items}}


def _read_share_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from utils.mongodb_utils import db_operator

    result = db_operator.find_many('share_career', query={'uid': uid}, sort=[('created_at', -1)], limit=50)
    shares = (result.get('data') or []) if result.get('success') else []
    items = []
    for doc in shares:
        if not isinstance(doc, dict):
            continue
        event_ids = doc.get('event_ids', []) if isinstance(doc.get('event_ids'), list) else []
        items.append({
            'share_id': str(doc.get('share_id', '')).strip(),
            'title': str(doc.get('title', '')).strip() or '（未命名分享）',
            'event_count': len(event_ids),
            'created_at': str(doc.get('created_at', '')).strip(),
        })
    return {'success': True, 'data': {'count': len(items), 'shares': items}}


def _read_family_relations(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.familytree.service import get_family_relations_summary

    target_uid = (str(args.get('target_uid') or '').strip()) or uid
    if not target_uid:
        return {'success': False, 'message': '目标用户为空'}
    summary = get_family_relations_summary(target_uid)
    return {'success': True, 'data': summary}


def _read_message_detail(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from utils.mongodb_utils import db_operator
    from modules.message.service import build_message_detail_data

    message_id = str(args.get('message_id') or '').strip()
    if not message_id:
        return {'success': False, 'message': '缺少消息ID'}
    result = db_operator.find_one('messages', {'message_id': message_id})
    if not result.get('success'):
        return {'success': False, 'message': '查询消息失败'}
    document = result.get('data') or {}
    if not document:
        return {'success': False, 'message': '消息不存在'}
    recv_uids = [str(item).strip() for item in (document.get('recv_uids') or []) if str(item).strip()]
    if uid != str(document.get('sender_uid', '')).strip() and uid not in recv_uids:
        return {'success': False, 'message': '没有查看该消息的权限'}
    return {'success': True, 'data': build_message_detail_data(document)}


def _read_manageable_user_detail(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.profile.service import get_manageable_tmp_user_detail

    target_uid = str(args.get('target_uid') or '').strip()
    if not target_uid:
        return {'success': False, 'message': '缺少目标用户'}
    result = get_manageable_tmp_user_detail(uid, target_uid)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询失败')}
    return {'success': True, 'data': result.get('data', {})}


def _read_follow_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.follow.service import list_follows
    from shared.user_lookup import get_userinfos_by_uids

    request_data = {}
    group_id = str(args.get('group_id') or '').strip()
    if group_id:
        request_data['group_id'] = group_id
    result = list_follows(uid, request_data)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询关注列表失败')}
    data = result.get('data', {})
    items = data.get('items') or []
    groups = data.get('groups') or []
    group_name_map = {str(g.get('group_id', '')).strip(): str(g.get('name', '')).strip() for g in groups}
    uid_list = [str(item.get('target_uid', '')).strip() for item in items if str(item.get('target_uid', '')).strip()]
    userinfo_map = get_userinfos_by_uids(uid_list) if uid_list else {}
    follows = []
    for item in items:
        target_uid = str(item.get('target_uid', '')).strip()
        userinfo = (userinfo_map or {}).get(target_uid, {})
        nickname = str(userinfo.get('nickname') or userinfo.get('username') or '').strip()
        follows.append({
            'uid': target_uid,
            'nickname': nickname or '（未命名）',
            'remark': str(item.get('remark', '')).strip(),
            'group_id': str(item.get('group_id', '')).strip(),
            'group_name': group_name_map.get(str(item.get('group_id', '')).strip(), '默认分组'),
        })
    return {'success': True, 'data': {
        'total': len(follows),
        'groups': [{'group_id': str(g.get('group_id', '')).strip(), 'name': str(g.get('name', '')).strip()} for g in groups],
        'follows': follows,
    }}


def _read_search_user(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from shared.user_lookup import get_userinfo_by_phone, get_userinfo_by_uid, get_userinfos_by_uids
    from modules.follow.service import list_follows
    from modules.profile.service import get_manageable_tmp_user_list

    keyword = str(args.get('keyword') or '').strip()
    if not keyword:
        return {'success': False, 'message': '请输入要查找的手机号、UID 或昵称'}

    # 手机号 / UID 精确查询
    exact_uid = ''
    if len(keyword) == 11 and keyword.isdigit():
        info = get_userinfo_by_phone(keyword)
        exact_uid = str((info or {}).get('uid', '')).strip()
    elif len(keyword) == 18 and keyword.isdigit():
        info = get_userinfo_by_uid(keyword)
        if info:
            exact_uid = keyword
    if exact_uid:
        info = get_userinfo_by_uid(exact_uid) or {}
        return {'success': True, 'data': {
            'match_type': 'exact',
            'users': [{
                'uid': exact_uid,
                'nickname': str(info.get('nickname') or info.get('username') or '').strip() or '（未命名）',
                'gender': info.get('gender'),
                'birthday': str(info.get('birthday', '')).strip(),
            }],
        }}

    # 昵称模糊搜索：好友 + 代管用户
    managed_result = get_manageable_tmp_user_list(uid)
    managed_uids = []
    if managed_result.get('success'):
        managed_uids = (managed_result.get('data') or {}).get('list') or []
    follow_result = list_follows(uid, {})
    follow_uids = []
    if follow_result.get('success'):
        follow_uids = [str(item.get('target_uid', '')).strip() for item in (follow_result.get('data') or {}).get('items', [])]
    candidate_uids = []
    for item in list(managed_uids) + list(follow_uids):
        safe_uid = str(item or '').strip()
        if safe_uid and safe_uid not in candidate_uids:
            candidate_uids.append(safe_uid)
    if not candidate_uids:
        return {'success': True, 'data': {'match_type': 'fuzzy', 'users': []}}

    userinfo_map = get_userinfos_by_uids(candidate_uids) or {}
    keyword_lower = keyword.lower()
    users = []
    for candidate_uid in candidate_uids:
        info = userinfo_map.get(candidate_uid) or {}
        nickname = str(info.get('nickname') or info.get('username') or '').strip()
        if nickname and keyword_lower in nickname.lower():
            users.append({
                'uid': candidate_uid,
                'nickname': nickname,
                'birthday': str(info.get('birthday', '')).strip(),
            })
    return {'success': True, 'data': {'match_type': 'fuzzy', 'users': users}}


def _read_org_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.organization.service import get_my_org_list

    result = get_my_org_list(uid)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询组织失败')}
    data = result.get('data', {})
    raw_list = data.get('list') or data.get('org_list') or []
    orgs = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        orgs.append({
            'org_id': str(item.get('org_id', '')).strip(),
            'org_name': str(item.get('org_name') or item.get('name') or '').strip(),
            'role': str(item.get('role') or item.get('role_title') or '').strip(),
            'is_manager': bool(item.get('is_manager')),
        })
    return {'success': True, 'data': {'total': len(orgs), 'orgs': orgs}}


def _read_org_members(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.organization.service import get_all_org_members

    org_id = str(args.get('org_id') or '').strip()
    if not org_id:
        return {'success': False, 'message': '缺少组织ID'}
    result = get_all_org_members(uid, {'org_id': org_id})
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询组织成员失败')}
    data = result.get('data', {})
    members = []
    for item in data.get('members') or []:
        members.append({
            'uid': str(item.get('uid', '')).strip(),
            'nickname': str(item.get('nickname', '')).strip() or '（未命名）',
            'role': str(item.get('role', '')).strip(),
            'is_manager': bool(item.get('is_manager')),
        })
    return {'success': True, 'data': {'org_id': org_id, 'total': len(members), 'members': members}}


def _read_org_career_list(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.career.service import (
        resolve_org_career_visibility_access,
        ensure_career_timeline_document,
        build_career_event_list_from_link_items,
    )

    org_id = str(args.get('org_id') or '').strip()
    if not org_id:
        return {'success': False, 'message': '缺少组织ID'}
    access = resolve_org_career_visibility_access(uid, org_id)
    if not access.get('allowed'):
        return {'success': False, 'message': access.get('message') or '无权查看该组织生涯'}

    timeline_document = ensure_career_timeline_document(org_id, 'organization', org_id)
    link_list = timeline_document.get('event_list') if isinstance(timeline_document.get('event_list'), list) else []
    event_list = build_career_event_list_from_link_items(
        link_list, uid, org_id, 'organization', org_id,
        content_preview_limit=5000, apply_privacy_filter=True,
    )

    year = args.get('year')
    event_tag = str(args.get('event_tag') or '').strip()
    keyword = str(args.get('keyword') or '').strip()
    filtered = list(event_list)
    if isinstance(year, int):
        filtered = [it for it in filtered if str(it.get('start_date', '')).strip()[:4] == str(year)]
    if event_tag:
        filtered = [it for it in filtered if str(it.get('event_tag', '')).strip() == event_tag]
    if keyword:
        key = keyword.lower()
        filtered = [it for it in filtered if key in str(it.get('title', '')).lower() or key in str(it.get('content', '')).lower()]
    limit = int(args.get('limit') or 30)
    filtered = filtered[:limit]

    events = []
    for it in filtered:
        events.append({
            'event_id': str(it.get('event_id', '')).strip(),
            'title': str(it.get('title', '')).strip(),
            'start_date': str(it.get('start_date', '')).strip(),
            'end_date': str(it.get('end_date', '')).strip(),
            'event_tag': str(it.get('event_tag', '')).strip(),
            'content': str(it.get('content', '')).strip()[:120],
        })
    return {'success': True, 'data': {'org_id': org_id, 'count': len(events), 'events': events}}


def _read_time_capsule_detail(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from utils.mongodb_utils import db_operator
    from modules.time_capsule.service import build_time_capsule_response

    capsule_id = str(args.get('capsule_id') or '').strip()
    if not capsule_id:
        return {'success': False, 'message': '缺少胶囊ID'}
    capsule_result = db_operator.find_one('time_capsules', {'capsule_id': capsule_id, 'status': 'active'})
    if not capsule_result.get('success'):
        return {'success': False, 'message': '查询时光胶囊失败'}
    document = capsule_result.get('data') or {}
    if not document:
        return {'success': False, 'message': '未找到时光胶囊'}

    source = 'send' if str(document.get('sender_uid', '')).strip() == uid else 'receive'
    receiver_relation = {}
    if source == 'receive':
        receiver_result = db_operator.find_one('time_capsule_receivers', {'capsule_id': capsule_id, 'receiver_uid': uid})
        receiver_relation = (receiver_result.get('data') or {}) if receiver_result.get('success') else {}
        if not receiver_relation:
            return {'success': False, 'message': '没有查看该胶囊的权限'}

    capsule_data = build_time_capsule_response(document)
    can_view_content = bool(capsule_data.get('is_unlocked', False))
    if not can_view_content:
        capsule_data['text_content'] = ''
        capsule_data['media_list'] = []
    return {'success': True, 'data': {
        'capsule_id': capsule_id,
        'title': str(capsule_data.get('title', '')).strip(),
        'unlock_date': str(capsule_data.get('unlock_date', '')).strip(),
        'is_unlocked': can_view_content,
        'source': source,
        'text_content': str(capsule_data.get('text_content', '')).strip() if can_view_content else '',
        'media_count': len(capsule_data.get('media_list') or []),
        'read_status': str(receiver_relation.get('read_status', '')).strip() if source == 'receive' else '',
    }}


def _read_event_comments(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from modules.career.service import resolve_career_event_read_access, get_career_event_comment_page

    event_id = str(args.get('event_id') or '').strip()
    if not event_id:
        return {'success': False, 'message': '缺少事件ID'}
    access = resolve_career_event_read_access(uid, event_id, {})
    if access.get('code') != 200:
        return {'success': False, 'message': access.get('message') or '无权查看该事件'}
    page = int(args.get('page') or 1)
    page_size = int(args.get('page_size') or 20)
    page = max(page, 1)
    page_size = min(max(page_size, 1), 50)
    result = get_career_event_comment_page(access.get('event_data') or {}, page, page_size)
    if not result.get('success'):
        return {'success': False, 'message': result.get('message', '查询评论失败')}
    return {'success': True, 'data': result.get('data', {})}


_READ_EXECUTORS = {
    'get_career_list': _read_career_list,
    'get_career_events_detail': _read_career_events_detail,
    'get_message_list': _read_message_list,
    'get_message_detail': _read_message_detail,
    'get_unread_message_count': _read_unread_message_count,
    'find_managed_users': _read_find_managed_users,
    'get_manageable_user_detail': _read_manageable_user_detail,
    'get_follow_list': _read_follow_list,
    'search_user': _read_search_user,
    'get_org_list': _read_org_list,
    'get_org_members': _read_org_members,
    'get_org_career_list': _read_org_career_list,
    'get_time_capsule_list': _read_time_capsule_list,
    'get_time_capsule_detail': _read_time_capsule_detail,
    'get_share_list': _read_share_list,
    'get_family_relations': _read_family_relations,
    'get_event_comments': _read_event_comments,
}


def execute_read_tool(name: str, arguments: Dict[str, Any], uid: str) -> Dict[str, Any]:
    executor = _READ_EXECUTORS.get(name)
    if not executor:
        return {'success': False, 'message': f'未知读工具: {name}'}
    try:
        return executor(uid, arguments or {})
    except Exception:
        logger.exception(f'[AI_TOOLS] 读工具执行异常 | name={name} | uid={uid}')
        return {'success': False, 'message': f'工具 {name} 执行失败'}


# ---------------------------------------------------------------------------
# 写工具执行（由 /ai/execute 调用，已通过用户确认）
# ---------------------------------------------------------------------------

def _write_add_career_event(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from shared.time_utils import format_time_text
    from shared.uid_utils import generate_career_event_id
    from shared.user_lookup import can_manage_target_user, ensure_existing_user_uid
    from shared.audit_trigger import audit_text_fields_before_save
    from utils.mongodb_utils import db_operator
    from modules.career.service import (
        normalize_career_event_payload,
        build_career_event_document,
        ensure_career_timeline_document,
        build_career_link_item,
    )

    target_uid = (str(args.get('target_uid') or '').strip()) or uid
    if target_uid != uid and not can_manage_target_user(uid, target_uid):
        return {'success': False, 'message': '你没有权限为该用户新增事件'}
    if not ensure_existing_user_uid(target_uid):
        return {'success': False, 'message': '目标用户不存在'}

    request_data = {
        'title': str(args.get('title', '')).strip(),
        'content': str(args.get('content', '')).strip(),
        'start_date': str(args.get('start_date', '')).strip(),
        'end_date': str(args.get('end_date', '')).strip(),
        'is_Stage': bool(args.get('is_stage', False)),
        'event_tag': str(args.get('event_tag', '') or 'record').strip() or 'record',
        'media_list': [],
        'share_uids': [],
        'invite_uids': [],
    }
    location_name = str(args.get('location', '')).strip()
    if location_name:
        request_data['location'] = {'name': location_name, 'address': '', 'latitude': 0, 'longitude': 0}

    normalized_result = normalize_career_event_payload(request_data)
    if not normalized_result['success']:
        return {'success': False, 'message': normalized_result['message']}
    normalized_data = normalized_result['data']
    normalized_data['of_type'] = 'user'
    normalized_data['of_id'] = target_uid

    audit_result = audit_text_fields_before_save(target_uid, 'add_event', {
        'title': normalized_data.get('title', ''),
        'content': normalized_data.get('content', ''),
    })
    if not audit_result.get('success'):
        return {'success': False, 'message': audit_result.get('message', '内容审核未通过')}

    event_id = generate_career_event_id()
    event_document = build_career_event_document(event_id, uid, target_uid, normalized_data, format_time_text())
    if not db_operator.insert_one('career_events', event_document).get('success'):
        return {'success': False, 'message': '写入事件失败'}
    event_document.pop('_id', None)

    timeline_document = ensure_career_timeline_document(target_uid)
    event_list = timeline_document.get('event_list', []) if isinstance(timeline_document.get('event_list'), list) else []
    next_event_list = list(event_list) + [build_career_link_item(event_document)]
    if not db_operator.update_one('career_timeline', {'uid': target_uid}, {'event_list': next_event_list}, upsert=False, use_set=True).get('success'):
        return {'success': False, 'message': '写入生涯时间轴失败'}

    return {'success': True, 'data': {'event_id': event_id, 'title': normalized_data.get('title', '')}}


def _write_create_time_capsule(uid: str, args: Dict[str, Any]) -> Dict[str, Any]:
    from shared.uid_utils import generate_time_capsule_id
    from shared.audit_trigger import audit_text_fields_before_save
    from utils.mongodb_utils import db_operator
    from modules.time_capsule.service import (
        normalize_create_time_capsule_request,
        build_time_capsule_document,
        build_time_capsule_receiver_documents,
        get_time_capsule_cover_url,
    )

    receiver_uid_list = args.get('receiver_uid_list') or [uid]
    request_data = {
        'title': str(args.get('title', '')).strip(),
        'text_content': str(args.get('text_content', '')).strip(),
        'receiver_uid_list': receiver_uid_list,
        'unlock_date': str(args.get('unlock_date', '')).strip(),
        'media_list': [],
    }
    normalized_result = normalize_create_time_capsule_request(request_data, uid)
    if not normalized_result['success']:
        return {'success': False, 'message': normalized_result['message']}
    normalized_data = normalized_result['data']

    audit_result = audit_text_fields_before_save(uid, 'time_capsule_create', {
        'title': normalized_data.get('title', ''),
        'text_content': normalized_data.get('text_content', ''),
    })
    if not audit_result.get('success'):
        return {'success': False, 'message': audit_result.get('message', '内容审核未通过')}

    normalized_data['cover_url'] = get_time_capsule_cover_url(normalized_data.get('media_list', []))
    capsule_id = generate_time_capsule_id()
    capsule_document = build_time_capsule_document(capsule_id, uid, normalized_data)
    receiver_documents = build_time_capsule_receiver_documents(capsule_document)
    transaction_result = db_operator.transaction_operation([
        {'collection': 'time_capsules', 'operation': 'insert_one', 'document': capsule_document},
        {'collection': 'time_capsule_receivers', 'operation': 'insert_many', 'documents': receiver_documents, 'ordered': True},
    ])
    if not transaction_result.get('success'):
        return {'success': False, 'message': '创建时光胶囊失败'}
    return {'success': True, 'data': {'capsule_id': capsule_id, 'title': normalized_data.get('title', '')}}


_WRITE_EXECUTORS = {
    'add_career_event': _write_add_career_event,
    'create_time_capsule': _write_create_time_capsule,
}


def execute_write_tool(name: str, arguments: Dict[str, Any], uid: str) -> Dict[str, Any]:
    executor = _WRITE_EXECUTORS.get(name)
    if not executor:
        return {'success': False, 'message': f'未知写工具: {name}'}
    try:
        return executor(uid, arguments or {})
    except Exception:
        logger.exception(f'[AI_TOOLS] 写工具执行异常 | name={name} | uid={uid}')
        return {'success': False, 'message': f'工具 {name} 执行失败'}