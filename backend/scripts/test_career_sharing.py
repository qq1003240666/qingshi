"""生涯分享与共同经历回归测试。运行 python scripts/test_career_sharing.py。"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.career import service, share_service
from utils.mongodb_utils import db_operator


class CareerSharingTests(unittest.TestCase):
    def setUp(self):
        # 所有查询均使用本地样例，新增未模拟的数据库访问应立即失败。
        guard = patch.object(db_operator, 'connect', side_effect=AssertionError('禁止连接数据库'))
        guard.start()
        self.addCleanup(guard.stop)
        self.link = {'event_id': 'a', 'privacy_setting': 'private'}
        self.event = {'event_id': 'a', 'of_uid': 'owner', 'share_uids': ['owner', 'guest']}
        self.invite = {'payload': {'event_id': 'a', 'target_uid': 'guest'}}

    def test_only_linked_and_selected_events_are_shared(self):
        share = {'uid': 'owner', 'share_id': 's', 'event_ids': ['a', 'removed']}
        timeline = {'event_list': [self.link, {'event_id': 'unselected'}]}
        with patch.object(db_operator, 'find_one', return_value={'success': True, 'data': share}), \
                patch.object(share_service, 'get_career_timeline_document', return_value=timeline), \
                patch.object(db_operator, 'find_many', return_value={'success': True, 'data': [self.event]}) as find:
            for event_id in ('removed', 'unselected'):
                self.assertEqual(share_service.get_shared_career('s', event_id)['code'], 404)
            find.assert_not_called()
            result = share_service.get_shared_career('s', 'a')
            self.assertEqual(result['data']['events'], [self.event])
            find.assert_called_once_with('career_events', {'event_id': {'$in': ['a']}})

    def test_participant_needs_both_membership_and_timeline(self):
        with patch.object(db_operator, 'find_one', return_value={'success': True, 'data': self.event}), \
                patch.object(service, 'can_manage_target_user', return_value=True), \
                patch.object(service, 'resolve_user_career_access', return_value={'mode': 'denied'}), \
                patch.object(service, 'get_career_event_link_item', return_value=self.link) as lookup:
            def status():
                return service.resolve_career_event_read_access('guest', 'a')['code']
            self.assertEqual(status(), 200)
            lookup.return_value = {}
            self.assertNotEqual(status(), 200)
            lookup.return_value = self.link
            self.event['share_uids'] = ['owner']
            self.assertNotEqual(status(), 200)

    def test_decline_removes_only_the_pending_invitation(self):
        result = service.apply_event_participant_invite_action(self.invite, approved=False)
        self.assertEqual(len(result['operations']), 1)
        operation = result['operations'][0]
        self.assertEqual(operation['query']['event_id'], 'a')
        self.assertEqual(operation['update_data'], {'$pull': {'invite_uids': 'guest'}})

    def test_legacy_decline_does_not_block_a_new_invitation(self):
        self.event['invite_uids'] = ['guest']
        key = 'event_participant_invite:a,guest'
        rows = [{'biz_key': key, 'message_status': 'refuse', 'executed_status': True}]
        with patch.object(db_operator, 'find_many', return_value={'success': True, 'data': rows}):
            self.assertEqual(service.pending_event_invite_uids(self.event), [])
            rows.append({'biz_key': key, 'message_status': 'approval', 'executed_status': False})
            self.assertEqual(service.pending_event_invite_uids(self.event), ['guest'])

    def test_accept_copies_privacy_and_does_not_duplicate_links(self):
        event = {'of_uid': 'owner', 'event_id': 'a', 'invite_uids': ['guest']}
        timeline = {'uid': 'guest', 'event_list': []}
        with patch.object(db_operator, 'find_one', return_value={'success': True, 'data': event}), \
                patch.object(service, 'ensure_career_timeline_document', return_value=timeline), \
                patch.object(service, 'get_career_event_link_item', return_value=self.link):
            result = service.apply_event_participant_invite_action(self.invite, True)
            update, append = result['operations']
            self.assertTrue(update['require_match'])
            self.assertEqual(update['update_data']['$addToSet'], {'share_uids': 'guest'})
            self.assertEqual(append['update_data']['$push']['event_list'], self.link)
            timeline['event_list'].append(self.link)
            self.assertEqual(len(service.apply_event_participant_invite_action(self.invite, True)['operations']), 1)

    def test_list_keeps_order_without_reading_timeline_for_each_event(self):
        links = [{'event_id': key} for key in ('b', 'a')]
        with patch.object(db_operator, 'get_collection') as collection:
            collection.return_value.find.return_value = [self.event, {'event_id': 'b', 'of_uid': 'owner'}]
            items = service.build_career_event_list_from_link_items(links, 'owner', 'owner')
            self.assertEqual([row['event_id'] for row in items], ['b', 'a'])
            collection.assert_called_once_with('career_events')

    def test_stale_public_copy_cannot_override_private_original(self):
        data = [{'uid': 'owner', 'event_list': [self.link]}]
        with patch.object(db_operator, 'get_collection') as collection, \
                patch.object(db_operator, 'find_many', return_value={'success': True, 'data': data}), \
                patch.object(service, 'can_manage_target_user', return_value=False):
            collection.return_value.find.return_value = [self.event]
            links = [{'event_id': 'a', 'privacy_setting': 'all'}]
            self.assertEqual(service.build_career_event_list_from_link_items(links, 'viewer', 'guest'), [])


if __name__ == '__main__':
    unittest.main()
