from pymongo import ASCENDING, DESCENDING

from utils.mongodb_utils import db_operator


COLLECTION_SCHEMAS = {
    'refresh_tokens': {
        'sample': {
            'created_at': '',
            'expires_at': '',
            'refresh_token': '',
            'refresh_token_hash': '',
            'uid': '',
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': False},
            {'keys': [('refresh_token_hash', ASCENDING)], 'unique': True},
            {'keys': [('expires_at', ASCENDING)], 'unique': False},
        ],
    },
    'user_auth': {
        'sample': {
            'created_at': '',
            'dy_openid': '',
            'last_login_at': '',
            'phone': '',
            'password_hash': '',
            'register_source': '',
            'uid': '',
            'wx_openid': '',
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
            {'keys': [('wx_openid', ASCENDING)], 'unique': False},
            {'keys': [('dy_openid', ASCENDING)], 'unique': False},
        ],
    },
    'user_profile': {
        'sample': {
            'avatar': '',
            'bio': '',
            'birthday': '',
            'deathday': '',
            'gender': 0,
            'label': [],
            'manage_uids': [],
            'nickname': '',
            'phone': '',
            'region': '',
            'uid': '',
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
            {'keys': [('manage_uids', ASCENDING)], 'unique': False},
            {'keys': [('phone', ASCENDING)], 'unique': False},
        ],
    },
    'tmp_user_profile': {
        'sample': {
            'avatar': '',
            'bio': '',
            'birthday': '',
            'gender': 0,
            'label': [],
            'manage_uids': [],
            'nickname': '',
            'phone': '',
            'region': '',
            'uid': '',
            'of_uid': '',
            'invite_info': {},
            'replace_invite_qrcode': '',
            'replace_invite_scene': '',
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
            {'keys': [('manage_uids', ASCENDING)], 'unique': False},
            {'keys': [('of_uid', ASCENDING)], 'unique': False},
        ],
    },
    'user_storage_quota': {
        'sample': {
            'last_pay_order_no': '',
            'reserved_bytes': 0,
            'storage_limit_bytes': 0,
            'total_gift_quota_bytes': 0,
            'total_paid_quota_bytes': 0,
            'uid': '',
            'used_bytes': 0,
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
        ],
    },
    'storage_quota_packages': {
        'sample': {
            'created_at': '',
            'description': '',
            'display_price': '',
            'display_size': '',
            'package_id': '',
            'package_name': '',
            'price_fen': 0,
            'quota_bytes': 0,
            'sort_order': 0,
            'status': 'enabled',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('package_id', ASCENDING)], 'unique': True},
            {'keys': [('status', ASCENDING), ('sort_order', ASCENDING)], 'unique': False},
        ],
    },
    'storage_quota_pay_orders': {
        'sample': {
            'amount_fen': 0,
            'client_platform': '',
            'closed_at': '',
            'created_at': '',
            'currency': 'CNY',
            'order_no': '',
            'package_id': '',
            'package_name': '',
            'pay_action': '',
            'pay_channel': '',
            'pay_error_message': '',
            'pay_success_at': '',
            'payer_id': '',
            'payer_platform': '',
            'quota_bytes': 0,
            'status': 'pending',
            'third_party_trade_no': '',
            'uid': '',
            'updated_at': '',
            'wx_prepay_id': '',
        },
        'indexes': [
            {'keys': [('order_no', ASCENDING)], 'unique': True},
            {'keys': [('uid', ASCENDING), ('created_at', ASCENDING)], 'unique': False},
            {'keys': [('status', ASCENDING), ('created_at', ASCENDING)], 'unique': False},
            {'keys': [('third_party_trade_no', ASCENDING)], 'unique': False},
        ],
    },
    'storage_quota_pay_logs': {
        'sample': {
            'action': '',
            'content': {},
            'created_at': '',
            'log_id': '',
            'operator_type': 'system',
            'order_no': '',
        },
        'indexes': [
            {'keys': [('log_id', ASCENDING)], 'unique': True},
            {'keys': [('order_no', ASCENDING), ('created_at', ASCENDING)], 'unique': False},
        ],
    },
    'storage_quota_redeem_codes': {
        'sample': {
            'redeem_code_id': '',
            'code': '',
            'quota_bytes': 0,
            'status': 'active',
            'tag': '',
            'created_at': '',
            'updated_at': '',
            'stop_redeem_at': None,
            'stop_redeem_at_text': '',
            'redeemed_at': '',
            'redeemed_uid': '',
            'created_by': 'system',
            'note': '',
        },
        'indexes': [
            {'keys': [('code', ASCENDING)], 'unique': True},
            {'keys': [('tag', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('status', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('redeemed_uid', ASCENDING), ('redeemed_at', DESCENDING)], 'unique': False},
            {'keys': [('stop_redeem_at', ASCENDING)], 'unique': False, 'expire_after_seconds': 0},
        ],
    },
    'upload_files': {
        'sample': {
            'upload_file_id': '',
            'uid': '',
            'of_uid': '',
            'biz_type': '',
            'object_key': '',
            'url': '',
            'file_name': '',
            'file_ext': '',
            'content_type': '',
            'file_size': 0,
            'status': 'pending',
            'usage_status': 'pending',
            'audit_status': 'pending',
            'target_type': 'user_profile',
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('upload_file_id', ASCENDING)], 'unique': True},
            {'keys': [('uid', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('of_uid', ASCENDING)], 'unique': False},
            {'keys': [('url', ASCENDING)], 'unique': False},
            {'keys': [('object_key', ASCENDING)], 'unique': False},
            {'keys': [('biz_type', ASCENDING), ('of_uid', ASCENDING)], 'unique': False},
        ],
    },
    'career_timeline': {
        'sample': {
            'uid': '',
            'event_list': [
                {
                    'event_id': '',
                    'privacy_setting': 'all',
                    'designated_uid': [],
                    'sort_order': 0,
                    'is_pinned': False,
                    'source_type': 'self',
                    'owner_id': '',
                    'join_role': 'owner',
                    'joined_at': '',
                    'participant_ids': [],
                }
            ],
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
        ],
    },
    'career_events': {
        'sample': {
            'event_id': '',
            'event_status': 'active',
            'event_type': 'life_event',
            'title': '',
            'content': '',
            'summary': '',
            'start_date': '',
            'end_date': '',
            'is_phase_event': False,
            'time_precision': 'day',
            'label': 'record',
            'media_list': [
                {
                    'url': '',
                    'content_type': '',
                    'media_type': '',
                    'upload_file_id': '',
                }
            ],
            'share_uids': [],
            'invite_uids': [],
            'participants': [
                {
                    'target_id': '',
                    'target_type': 'user',
                    'joined_at': '',
                }
            ],
            'pending_participants': [],
            'of_uid': '',
            'of_type': 'user',
            'first_of_id': '',
            'uid': '',
            'created_by': {'uid': '', 'type': 'user'},
            'event_tag': '',
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('event_id', ASCENDING)], 'unique': True},
            {'keys': [('of_uid', ASCENDING), ('of_type', ASCENDING)], 'unique': False},
            {'keys': [('uid', ASCENDING)], 'unique': False},
            {'keys': [('label', ASCENDING), ('start_date', ASCENDING)], 'unique': False},
            {'keys': [('event_status', ASCENDING), ('start_date', ASCENDING)], 'unique': False},
            {'keys': [('participants.target_id', ASCENDING)], 'unique': False},
            {'keys': [('pending_participants.target_id', ASCENDING)], 'unique': False},
            {'keys': [('created_by.uid', ASCENDING)], 'unique': False},
        ],
    },
    'family_uid_collation_layer': {
        'sample': {
            'parent_layer_ids': [],
            'child_layer_ids': [],
            'privacy_setting': {
                'show_career': True,
                'visible_level': 99,
                'share_id': '',
                'passwd': '',
                'default_career': True,
            },
            'uid': '',
        },
        'indexes': [
            {'keys': [('uid', ASCENDING)], 'unique': True},
        ],
    },
    'family_layer': {
        'sample': {
            'layer_id': '',
            'parent_uids_list': ['', ''],
            'child_uids_list': [],
            'man_uid': '',
            'woman_uid': '',
            'child_uids': [],
            'child_index': {},
        },
        'indexes': [
            {'keys': [('layer_id', ASCENDING)], 'unique': True},
        ],
    },
    'time_capsules': {
        'sample': {
            'capsule_id': '',
            'sender_uid': '',
            'title': '',
            'content_type': 'image_text',
            'text_content': '',
            'media_list': [
                {
                    'url': '',
                    'content_type': '',
                    'media_type': '',
                    'upload_file_id': '',
                }
            ],
            'cover_url': '',
            'created_at': '',
            'updated_at': '',
            'receiver_uid_list': [],
            'receiver_count': 0,
            'unlock_date': '',
            'unlock_at': '',
            'status': 'active',
            'deleted_at': '',
        },
        'indexes': [
            {'keys': [('capsule_id', ASCENDING)], 'unique': True},
            {'keys': [('sender_uid', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('status', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('unlock_at', ASCENDING)], 'unique': False},
        ],
    },
    'time_capsule_receivers': {
        'sample': {
            'receiver_record_id': '',
            'capsule_id': '',
            'sender_uid': '',
            'receiver_uid': '',
            'unlock_at': '',
            'read_status': 'unread',
            'read_at': '',
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('receiver_record_id', ASCENDING)], 'unique': True},
            {'keys': [('capsule_id', ASCENDING), ('receiver_uid', ASCENDING)], 'unique': True},
            {'keys': [('receiver_uid', ASCENDING), ('unlock_at', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('receiver_uid', ASCENDING), ('read_status', ASCENDING), ('unlock_at', ASCENDING)], 'unique': False},
            {'keys': [('sender_uid', ASCENDING), ('receiver_uid', ASCENDING)], 'unique': False},
        ],
    },
    'engrave': {
        'sample': {
            'image_id': '',
            'image_url': '',
            'upload_file_id': '',
            'uid': '',
            'x': 0,
            'y': 0,
            'width': 0,
            'height': 0,
            'style': 'circle',
            'is_background': False,
            'related_type': '',
            'related_person_career': '',
            'related_person_event': '',
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('image_id', ASCENDING)], 'unique': True},
            {'keys': [('uid', ASCENDING)], 'unique': False},
            {'keys': [('x', ASCENDING), ('y', ASCENDING)], 'unique': False},
        ],
    },
    'org_profile': {
        'sample': {
            'org_id': '',
            'org_name': '',
            'avatar': '',
            'introduction': '',
            'label': [],
            'created_uid': '',
            'manage_uids': [],
            'root_node_id': '',
            'org_mode': 'single_parent_multi_child',
            'status': 'active',
            'establishday': '',
            'is_dissolved': False,
            'dissolved_at': '',
            'tag_options': [],
            'member_count': 0,
            'favorite_count': 0,
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('org_id', ASCENDING)], 'unique': True},
            {'keys': [('created_uid', ASCENDING)], 'unique': False},
            {'keys': [('manage_uids', ASCENDING)], 'unique': False},
            {'keys': [('root_node_id', ASCENDING)], 'unique': False},
            {'keys': [('status', ASCENDING)], 'unique': False},
        ],
    },
    'org_layer': {
        'sample': {
            'layer_id': '',
            'org_id': '',
            'parent_uids_list': [],
            'child_uids_list': [],
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('layer_id', ASCENDING)], 'unique': True},
            {'keys': [('org_id', ASCENDING)], 'unique': False},
            {'keys': [('org_id', ASCENDING), ('parent_uids_list', ASCENDING)], 'unique': False},
            {'keys': [('org_id', ASCENDING), ('child_uids_list', ASCENDING)], 'unique': False},
        ],
    },
    'org_uid_collation_layer': {
        'sample': {
            'org_id': '',
            'uid': '',
            'parent_layer_ids': [],
            'child_layer_ids': [],
            'privacy_setting': {
                'default_career': True,
                'passwd': '',
                'share_id': '',
                'other_show_career': True,
                'number_show_career': True,
            },
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('org_id', ASCENDING), ('uid', ASCENDING)], 'unique': True},
            {'keys': [('org_id', ASCENDING), ('parent_layer_ids', ASCENDING)], 'unique': False},
            {'keys': [('org_id', ASCENDING), ('child_layer_ids', ASCENDING)], 'unique': False},
        ],
    },
    'org_favorite': {
        'sample': {
            'favorite_id': '',
            'org_id': '',
            'uid': '',
            'created_at': '',
        },
        'indexes': [
            {'keys': [('favorite_id', ASCENDING)], 'unique': True},
            {'keys': [('org_id', ASCENDING), ('uid', ASCENDING)], 'unique': True},
            {'keys': [('uid', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
        ],
    },
    'messages': {
        'sample': {
            'message_id': '',
            'sender_uid': '',
            'carete_at': '',
            'recv_uids': [],
            'read_uids': [],
            'approval_groups': [
                {
                    'approval_mode': 'any_one',
                    'approver_uids': [],
                    'group_name': '',
                    'approver_status': 'pending',
                    'approver_decisions': [
                        {
                            'action': '',
                            'action_at': '',
                            'comment': '',
                            'uid': '',
                        }
                    ],
                }
            ],
            'biz_key': '',
            'message_type': '',
            'message_status': 'approval',
            'executed_status': False,
            'executed_at': '',
            'payload': {},
        },
        'indexes': [
            {'keys': [('message_id', ASCENDING)], 'unique': True},
            {'keys': [('sender_uid', ASCENDING), ('carete_at', DESCENDING)], 'unique': False},
            {'keys': [('recv_uids', ASCENDING), ('carete_at', DESCENDING)], 'unique': False},
            {'keys': [('biz_key', ASCENDING)], 'unique': False},
            {'keys': [('message_type', ASCENDING), ('message_status', ASCENDING)], 'unique': False},
        ],
    },
    'share_career': {
        'sample': {
            'share_id': '',
            'uid': '',
            'title': '',
            'password': '',
            'event_ids': [],
            'status': 'active',
            'view_count': 0,
            'qrcode_base64': '',
            'created_at': '',
            'updated_at': '',
        },
        'indexes': [
            {'keys': [('share_id', ASCENDING)], 'unique': True},
            {'keys': [('uid', ASCENDING), ('created_at', DESCENDING)], 'unique': False},
            {'keys': [('status', ASCENDING)], 'unique': False},
        ],
    },
}


def ensure_collection(database, collection_name, config):
    if collection_name not in database.list_collection_names():
        database.create_collection(collection_name)
        print(f'[create] 集合已创建: {collection_name}')
    else:
        print(f'[skip] 集合已存在: {collection_name}')
    collection = database[collection_name]
    for index_config in config.get('indexes', []):
        keys = index_config.get('keys', [])
        unique = bool(index_config.get('unique', False))
        index_options = {'unique': unique}
        if 'expire_after_seconds' in index_config:
            index_options['expireAfterSeconds'] = int(index_config.get('expire_after_seconds', 0) or 0)
        collection.create_index(keys, **index_options)
        print(f"[index] {collection_name} -> {keys} options={index_options}")


def main():
    database = db_operator.connect()
    if database is None or db_operator.db is None:
        raise RuntimeError('MongoDB 连接失败，请检查 backend/.env 中的 MONGODB_URI 和 MONGODB_DB_NAME')
    print(f'开始初始化 MongoDB 集合，数据库: {database.name}')
    for collection_name, config in COLLECTION_SCHEMAS.items():
        ensure_collection(database, collection_name, config)
    print('\n初始化完成，以下是各集合建议字段结构示例：\n')
    for collection_name, config in COLLECTION_SCHEMAS.items():
        print(f'## {collection_name}')
        print(config.get('sample', {}))
        print('')


if __name__ == '__main__':
    main()
