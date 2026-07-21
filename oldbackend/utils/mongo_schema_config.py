from pymongo import ASCENDING


# 入参：无；此变量作用：集中维护项目所有 MongoDB 集合与索引配置，供启动初始化和独立脚本重复复用。
COLLECTION_SCHEMAS = [
	{
		'collection': 'user_auth',
		'indexes': [
			{
				'keys': [('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_user_auth_uid_unique'}
			},
			{
				'keys': [('wx_openid', ASCENDING)],
				'options': {'unique': True, 'sparse': True, 'name': 'idx_user_auth_wx_openid_unique'}
			},
			{
				'keys': [('dy_openid', ASCENDING)],
				'options': {'unique': True, 'sparse': True, 'name': 'idx_user_auth_dy_openid_unique'}
			},
			{
				'keys': [('phone', ASCENDING)],
				'options': {'unique': True, 'sparse': True, 'name': 'idx_user_auth_phone_unique'}
			},
			{
				'keys': [('wechat_id', ASCENDING)],
				'options': {'unique': True, 'sparse': True, 'name': 'idx_user_auth_wechat_id_unique'}
			},
		]
	},
	{
		'collection': 'user_profile',
		'indexes': [
			{
				'keys': [('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_user_profile_uid_unique'}
			},
			{
				'keys': [('phone', ASCENDING)],
				'options': {'sparse': True, 'name': 'idx_user_profile_phone'}
			},
		]
	},
	{
		'collection': 'tmp_user_profile',
		'indexes': [
			{
				'keys': [('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_tmp_user_profile_uid_unique'}
			},
			{
				'keys': [('phone', ASCENDING)],
				'options': {'sparse': True, 'name': 'idx_tmp_user_profile_phone'}
			},
		]
	},
	{
		'collection': 'refresh_tokens',
		'indexes': [
			{
				'keys': [('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_refresh_tokens_uid_unique'}
			},
			{
				'keys': [('refresh_token_hash', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_refresh_tokens_hash_unique'}
			},
			{
				'keys': [('expires_at', ASCENDING)],
				'options': {'expireAfterSeconds': 0, 'name': 'idx_refresh_tokens_expires_at_ttl'}
			},
		]
	},
	{
		'collection': 'user_storage_quota',
		'indexes': [
			{
				'keys': [('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_user_storage_quota_uid_unique'}
			},
		]
	},
	{
		'collection': 'upload_jobs',
		'indexes': [
			{
				'keys': [('upload_job_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_upload_jobs_upload_job_id_unique'}
			},
			{
				'keys': [('object_key', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_upload_jobs_object_key_unique'}
			},
			{
				'keys': [('status', ASCENDING), ('expire_at', ASCENDING)],
				'options': {'name': 'idx_upload_jobs_status_expire_at'}
			},
			{
				'keys': [('cleanup_at', ASCENDING)],
				'options': {'expireAfterSeconds': 0, 'name': 'idx_upload_jobs_cleanup_at_ttl'}
			},
		]
	},
	{
		'collection': 'upload_files',
		'indexes': [
			{
				'keys': [('upload_file_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_upload_files_upload_file_id_unique'}
			},
			{
				'keys': [('object_key', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_upload_files_object_key_unique'}
			},
			{
				'keys': [('url', ASCENDING)],
				'options': {'name': 'idx_upload_files_url'}
			},
			{
				'keys': [('uid', ASCENDING), ('status', ASCENDING)],
				'options': {'name': 'idx_upload_files_uid_status'}
			},
			{
				'keys': [('uid', ASCENDING), ('biz_type', ASCENDING), ('of_uid', ASCENDING), ('status', ASCENDING)],
				'options': {'name': 'idx_upload_files_uid_biz_type_of_uid_status'}
			},
		]
	},
	{
		'collection': 'time_capsules',
		'indexes': [
			{
				'keys': [('capsule_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_time_capsules_capsule_id_unique'}
			},
			{
				'keys': [('sender_uid', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_time_capsules_sender_uid_created_at'}
			},
			{
				'keys': [('status', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_time_capsules_status_created_at'}
			},
			{
				'keys': [('unlock_at', ASCENDING)],
				'options': {'name': 'idx_time_capsules_unlock_at'}
			},
		]
	},
	{
		'collection': 'time_capsule_receivers',
		'indexes': [
			{
				'keys': [('receiver_record_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_time_capsule_receivers_receiver_record_id_unique'}
			},
			{
				'keys': [('capsule_id', ASCENDING), ('receiver_uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_time_capsule_receivers_capsule_id_receiver_uid_unique'}
			},
			{
				'keys': [('receiver_uid', ASCENDING), ('unlock_at', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_time_capsule_receivers_receiver_uid_unlock_at_created_at'}
			},
			{
				'keys': [('receiver_uid', ASCENDING), ('read_status', ASCENDING), ('unlock_at', ASCENDING)],
				'options': {'name': 'idx_time_capsule_receivers_receiver_uid_read_status_unlock_at'}
			},
			{
				'keys': [('sender_uid', ASCENDING), ('receiver_uid', ASCENDING)],
				'options': {'name': 'idx_time_capsule_receivers_sender_uid_receiver_uid'}
			},
		]
	},
	{
		'collection': 'career_timeline',
		'indexes': [
			{
				'keys': [('target_id', ASCENDING), ('target_type', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_career_timeline_target_id_target_type_unique'}
			},
			{
				'keys': [('timeline_status', ASCENDING)],
				'options': {'name': 'idx_career_timeline_timeline_status'}
			},
			{
				'keys': [('updated_at', ASCENDING)],
				'options': {'name': 'idx_career_timeline_updated_at'}
			},
			{
				'keys': [('event_list.event_id', ASCENDING)],
				'options': {'name': 'idx_career_timeline_event_list_event_id'}
			},
		]
	},
	{
		'collection': 'career_events',
		'indexes': [
			{
				'keys': [('event_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_career_events_event_id_unique'}
			},
			{
				'keys': [('event_status', ASCENDING), ('start_date', ASCENDING)],
				'options': {'name': 'idx_career_events_status_start_date'}
			},
			{
				'keys': [('label', ASCENDING), ('start_date', ASCENDING)],
				'options': {'name': 'idx_career_events_label_start_date'}
			},
			{
				'keys': [('of_id', ASCENDING), ('of_type', ASCENDING)],
				'options': {'name': 'idx_career_events_of_id_of_type'}
			},
			{
				'keys': [('participants.target_id', ASCENDING)],
				'options': {'name': 'idx_career_events_participants_target_id'}
			},
			{
				'keys': [('created_by.uid', ASCENDING)],
				'options': {'name': 'idx_career_events_created_by_uid'}
			},
		]
	},
	{
		'collection': 'messages',
		'indexes': [
			{
				'keys': [('message_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_messages_message_id_unique'}
			},
			{
				'keys': [('biz_key', ASCENDING)],
				'options': {'sparse': True, 'name': 'idx_messages_biz_key'}
			},
			{
				'keys': [('sender_uid', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_messages_sender_uid_created_at'}
			},
			{
				'keys': [('receiver_uids', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_messages_receiver_uids_created_at'}
			},
			{
				'keys': [('approval_groups.approver_uids', ASCENDING)],
				'options': {'name': 'idx_messages_approval_groups_approver_uids'}
			},
			{
				'keys': [('message_type', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_messages_message_type_created_at'}
			},
			{
				'keys': [('status', ASCENDING), ('created_at', ASCENDING)],
				'options': {'name': 'idx_messages_status_created_at'}
			},
			{
				'keys': [('approval_status', ASCENDING), ('execution_status', ASCENDING)],
				'options': {'name': 'idx_messages_approval_execution_status'}
			},
			{
				'keys': [('resource_status', ASCENDING)],
				'options': {'name': 'idx_messages_resource_status'}
			},
		]
	},
	{
		'collection': 'org_profile',
		'indexes': [
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_org_profile_org_id_unique'}
			},
			{
				'keys': [('org_mode', ASCENDING)],
				'options': {'name': 'idx_org_profile_org_mode'}
			},
			{
				'keys': [('manage_uids', ASCENDING)],
				'options': {'name': 'idx_org_profile_manage_uids'}
			},
		]
	},
	{
		'collection': 'org_uid_collation_layer',
		'indexes': [
			{
				'keys': [('uid', ASCENDING), ('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_org_uid_collation_layer_uid_org_id_unique'}
			},
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'name': 'idx_org_uid_collation_layer_org_id'}
			},
			{
				'keys': [('parent_layer_ids', ASCENDING)],
				'options': {'name': 'idx_org_uid_collation_layer_parent_layer_ids'}
			},
			{
				'keys': [('child_layer_ids', ASCENDING)],
				'options': {'name': 'idx_org_uid_collation_layer_child_layer_ids'}
			},
		]
	},
	{
		'collection': 'org_layer',
		'indexes': [
			{
				'keys': [('layer_id', ASCENDING), ('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_org_layer_layer_org_unique'}
			},
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'name': 'idx_org_layer_org_id'}
			},
			{
				'keys': [('layer_mode', ASCENDING)],
				'options': {'name': 'idx_org_layer_layer_mode'}
			},
			{
				'keys': [('parent_uids_list', ASCENDING)],
				'options': {'name': 'idx_org_layer_parent_uids_list'}
			},
			{
				'keys': [('child_uids_list', ASCENDING)],
				'options': {'name': 'idx_org_layer_child_uids_list'}
			},
		]
	},
	{
		'collection': 'default_blood_relation_collation',
		'indexes': [
			{
				'keys': [('org_id', ASCENDING), ('uid', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_default_blood_relation_collation_org_uid_unique'}
			},
			{
				'keys': [('uid', ASCENDING)],
				'options': {'name': 'idx_default_blood_relation_collation_uid'}
			},
			{
				'keys': [('parent_family_id', ASCENDING)],
				'options': {'name': 'idx_default_blood_relation_collation_parent_family_id'}
			},
		]
	},
	{
		'collection': 'default_blood_relation_number',
		'indexes': [
			{
				'keys': [('org_id', ASCENDING), ('family_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_default_blood_relation_number_org_family_unique'}
			},
			{
				'keys': [('father_uid', ASCENDING)],
				'options': {'name': 'idx_default_blood_relation_number_father_uid'}
			},
			{
				'keys': [('mother_uid', ASCENDING)],
				'options': {'name': 'idx_default_blood_relation_number_mother_uid'}
			},
			{
				'keys': [('children_uids', ASCENDING)],
				'options': {'name': 'idx_default_blood_relation_number_children_uids'}
			},
		]
	},
	{
		'collection': 'user_org_relation_collation',
		'indexes': [
			{
				'keys': [('uid', ASCENDING), ('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_user_org_relation_collation_uid_org_id_unique'}
			},
			{
				'keys': [('uid', ASCENDING)],
				'options': {'name': 'idx_user_org_relation_collation_uid'}
			},
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'name': 'idx_user_org_relation_collation_org_id'}
			},
		]
	},
	{
		'collection': 'org_relation_info',
		'indexes': [
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_org_relation_info_org_id_unique'}
			},
			{
				'keys': [('created_uid', ASCENDING)],
				'options': {'name': 'idx_org_relation_info_created_uid'}
			},
			{
				'keys': [('org_mode', ASCENDING)],
				'options': {'name': 'idx_org_relation_info_org_mode'}
			},
		]
	},
	{
		'collection': 'other_org_relation_collation',
		'indexes': [
			{
				'keys': [('uid', ASCENDING), ('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_other_org_relation_collation_uid_org_id_unique'}
			},
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'name': 'idx_other_org_relation_collation_org_id'}
			},
		]
	},
	{
		'collection': 'other_org_relation_number',
		'indexes': [
			{
				'keys': [('layer_id', ASCENDING), ('org_id', ASCENDING)],
				'options': {'unique': True, 'name': 'idx_other_org_relation_number_layer_org_unique'}
			},
			{
				'keys': [('org_id', ASCENDING)],
				'options': {'name': 'idx_other_org_relation_number_org_id'}
			},
		]
	},
]
