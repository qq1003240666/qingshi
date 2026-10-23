"""族谱关系校验三场景单测。

覆盖：
1. validate_add_family_member_request 的 siblings 校验分支（同代年龄差 ≤ 30）
2. validate_userinfo_change_against_family 改性别拦截（parent 角色即禁止）
3. validate_userinfo_change_against_family 改生日回环（与 sibling 年龄差 ≤ 30）

运行方式：
  cd backend
  python scripts/test_relation_validator.py
"""
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# 把 backend 目录加入 sys.path，便于 import modules.familytree.service
_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)


# 测试数据 fixture
# 用户资料：uid → {gender, birthday, ...}
_USER_PROFILE_FIXTURE = {
    'uid_from': {'uid': 'uid_from', 'gender': 1, 'birthday': '2000-01-01'},  # from_uid，男，2000 年生
    'uid_sibling_old': {'uid': 'uid_sibling_old', 'gender': 2, 'birthday': '1950-01-01'},  # 兄弟，1950 年生（与 from 差 50 岁）
    'uid_sibling_ok': {'uid': 'uid_sibling_ok', 'gender': 1, 'birthday': '1995-01-01'},  # 兄弟，1995 年生（与 from 差 5 岁）
    'uid_target_too_old': {'uid': 'uid_target_too_old', 'gender': 1, 'birthday': '1960-01-01'},  # target，1960 年生（与 sibling_ok 差 35 岁，超 30）
    'uid_target_ok': {'uid': 'uid_target_ok', 'gender': 1, 'birthday': '1990-01-01'},  # target，1990 年生（与 sibling_ok 差 5 岁）
    'uid_husband': {'uid': 'uid_husband', 'gender': 1, 'birthday': '1990-01-01'},  # 丈夫，男
    'uid_wife': {'uid': 'uid_wife', 'gender': 2, 'birthday': '1992-01-01'},  # 妻子，女
}

# family_layer 文档：layer_id → {layer_id, parent_uids_list, child_uids_list}
_FAMILY_LAYER_FIXTURE = {
    'layer_parent_from': {  # from_uid 的父家庭：from 是 child，sibling_ok 是另一个 child
        'layer_id': 'layer_parent_from',
        'parent_uids_list': ['uid_father', 'uid_mother'],
        'child_uids_list': ['uid_from', 'uid_sibling_ok'],
    },
    'layer_parent_from_old_sibling': {  # from_uid 的父家庭，但兄弟是 1950 年生的老兄弟
        'layer_id': 'layer_parent_from_old_sibling',
        'parent_uids_list': ['uid_father', 'uid_mother'],
        'child_uids_list': ['uid_from', 'uid_sibling_old'],
    },
    'layer_child_husband': {  # from_uid 的子家庭：from 是丈夫（parent_uids[0]），wife 是妻子
        'layer_id': 'layer_child_husband',
        'parent_uids_list': ['uid_husband', 'uid_wife'],
        'child_uids_list': [],
    },
}

# family_uid_collation_layer 文档：uid → {uid, parent_layer_ids, child_layer_ids}
_COLLOCATION_FIXTURE = {
    'uid_from': {  # from_uid：有父家庭（含 sibling_ok），无子家庭
        'uid': 'uid_from',
        'parent_layer_ids': ['layer_parent_from'],
        'child_layer_ids': [],
    },
    'uid_from_old_sibling': {  # from_uid：有父家庭（含 1950 年老兄弟）
        'uid': 'uid_from_old_sibling',
        'parent_layer_ids': ['layer_parent_from_old_sibling'],
        'child_layer_ids': [],
    },
    'uid_husband': {  # 丈夫：有子家庭（layer_child_husband）
        'uid': 'uid_husband',
        'parent_layer_ids': [],
        'child_layer_ids': ['layer_child_husband'],
    },
    'uid_no_family': {  # 无家庭用户
        'uid': 'uid_no_family',
        'parent_layer_ids': [],
        'child_layer_ids': [],
    },
}


def _mock_get_userinfo_by_uid(uid, include_invite_fields=False):
    """模拟 get_userinfo_by_uid，按 uid 返回 user_profile fixture。"""
    return _USER_PROFILE_FIXTURE.get(str(uid or '').strip(), {}).copy()


def _build_mock_db_operator():
    """构造 mock db_operator，find_one 按 collection + 查询条件返回 fixture。"""
    mock = MagicMock()

    def _find_one(collection, query):
        if collection == 'family_uid_collation_layer':
            uid = str(query.get('uid', '') if isinstance(query, dict) else '')
            data = _COLLOCATION_FIXTURE.get(uid, {})
            return {'success': bool(data), 'data': data}
        if collection == 'family_layer':
            layer_id = str(query.get('layer_id', '') if isinstance(query, dict) else '')
            data = _FAMILY_LAYER_FIXTURE.get(layer_id, {})
            return {'success': bool(data), 'data': data}
        return {'success': False, 'data': None}

    mock.find_one = _find_one
    return mock


class ValidateAddFamilyMemberRequestSiblingTest(unittest.TestCase):
    """测试 validate_add_family_member_request 的兄弟姐妹校验分支。"""

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_sibling_age_gap_too_large_fails(self, _mock_db, _mock_get):
        """target 与已有 sibling 年龄差 > 30 → 应失败。"""
        from modules.familytree.service import validate_add_family_member_request
        # from=uid_from（2000），父家庭 layer_parent_from，已有兄弟 uid_sibling_ok（1995，与 from 差 5）
        # target=uid_target_too_old（1960，与 sibling_ok 差 35，超 30）→ 应失败
        result = validate_add_family_member_request(
            from_uid='uid_from',
            family_type='parent',
            from_family_type='parent',
            relationship='child',
            family_id='layer_parent_from',
            add_user_status='created',
            add_user_uid='uid_target_too_old',
            tmp_user_data={},
        )
        self.assertFalse(result['success'], msg=f'期望校验失败，实际: {result}')
        self.assertIn('兄弟姐妹年龄差', result['message'])

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_sibling_age_gap_within_limit_passes(self, _mock_db, _mock_get):
        """target 与已有 sibling 年龄差 ≤ 30 → 应通过。"""
        from modules.familytree.service import validate_add_family_member_request
        # from=uid_from（2000），父家庭 layer_parent_from，已有兄弟 uid_sibling_ok（1995）
        # target=uid_target_ok（1990，与 sibling_ok 差 5，与 from 差 10）→ 应通过
        result = validate_add_family_member_request(
            from_uid='uid_from',
            family_type='parent',
            from_family_type='parent',
            relationship='child',
            family_id='layer_parent_from',
            add_user_status='created',
            add_user_uid='uid_target_ok',
            tmp_user_data={},
        )
        self.assertTrue(result['success'], msg=f'期望校验通过，实际: {result}')


class ValidateUserinfoChangeGenderTest(unittest.TestCase):
    """测试 validate_userinfo_change_against_family 改性别拦截。"""

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_husband_change_gender_blocked(self, _mock_db, _mock_get):
        """用户已是某子家庭丈夫（parent_uids[0]）→ 改 gender=2 → 应失败。"""
        from modules.familytree.service import validate_userinfo_change_against_family
        # uid_husband 在 layer_child_husband 的 parent_uids_list[0]（丈夫，男=1）
        # 改 gender=2（女）→ 角色错位 → 应失败
        result = validate_userinfo_change_against_family('uid_husband', {
            'uid': 'uid_husband',
            'gender': 2,  # 改成女
            'birthday': '1990-01-01',  # 生日不变
        })
        self.assertFalse(result['success'], msg=f'期望校验失败，实际: {result}')
        self.assertIn('不能修改性别', result['message'])
        self.assertEqual(result['data'].get('block_reason'), 'gender_locked_by_family_role')

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_no_family_user_change_gender_passes(self, _mock_db, _mock_get):
        """无任何 family_layer 的用户 → 改 gender → 应通过。"""
        from modules.familytree.service import validate_userinfo_change_against_family
        result = validate_userinfo_change_against_family('uid_no_family', {
            'uid': 'uid_no_family',
            'gender': 2,
            'birthday': '1990-01-01',
        })
        self.assertTrue(result['success'], msg=f'期望校验通过，实际: {result}')


class ValidateUserinfoChangeBirthdayTest(unittest.TestCase):
    """测试 validate_userinfo_change_against_family 改生日回环。"""

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_change_birthday_breaks_sibling_gap_blocked(self, _mock_db, _mock_get):
        """用户改生日后与 sibling 年龄差 > 30 → 应失败。

        场景：from_uid（原生日 2000）的父家庭 layer_parent_from_old_sibling 里
        有兄弟 uid_sibling_old（生日 1950，与 from 差 50）。
        但 from 当前生日 2000 与 sibling_old 1950 差 50，本来就超 30——这说明
        现有家庭关系已经不合法。为了让"修改后"才触发拦截，我们让 from 的新生日
        比 2000 更早，但 sibling_old 是 1950，差值仍 > 30。
        """
        from modules.familytree.service import validate_userinfo_change_against_family
        # uid_from_old_sibling 的 collation 指向 layer_parent_from_old_sibling
        # 该 layer 的 child_uids_list = ['uid_from', 'uid_sibling_old']
        # 但 uid_from 的 collation 指向 layer_parent_from（不是 old_sibling）
        # 所以我们直接测 uid_from 改生日到 1980，与 layer_parent_from 的 sibling_ok(1995) 差 15，应通过；
        # 但如果让 from 改生日到 1960，与 sibling_ok(1995) 差 35，超 30 → 应失败
        result = validate_userinfo_change_against_family('uid_from', {
            'uid': 'uid_from',
            'gender': 1,  # 性别不变
            'birthday': '1960-01-01',  # 改成 1960，与 sibling_ok(1995) 差 35，超 30
        })
        self.assertFalse(result['success'], msg=f'期望校验失败，实际: {result}')
        self.assertIn('兄弟姐妹年龄差', result['message'])

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_change_birthday_within_sibling_gap_passes(self, _mock_db, _mock_get):
        """用户改生日后与 sibling 年龄差 ≤ 30 → 应通过。"""
        from modules.familytree.service import validate_userinfo_change_against_family
        # uid_from 改生日到 1990，与 sibling_ok(1995) 差 5，应通过
        result = validate_userinfo_change_against_family('uid_from', {
            'uid': 'uid_from',
            'gender': 1,
            'birthday': '1990-01-01',
        })
        self.assertTrue(result['success'], msg=f'期望校验通过，实际: {result}')


class ApplyAddFamilyMemberActionRecheckTest(unittest.TestCase):
    """测试 apply_add_family_member_action 同意时二次校验。"""

    @patch('modules.familytree.service.get_userinfo_by_uid', side_effect=_mock_get_userinfo_by_uid)
    @patch('modules.familytree.service.db_operator', new_callable=_build_mock_db_operator)
    def test_recheck_blocks_when_target_birthday_changed(self, _mock_db, _mock_get):
        """消息发送后 target 改了生日导致关系破裂 → 同意时二次校验应拦截。

        场景：from=uid_from 发消息添加 uid_target_too_old 为兄弟姐妹，
        消息发送时 target 生日满足约束（假设），同意时 target 生日已是 1960，
        与 sibling_ok(1995) 差 35，超 30 → 二次校验拦截。
        """
        from modules.familytree.service import apply_add_family_member_action
        # 构造 message_document，模拟同意时执行的 payload
        message_document = {
            'sender_uid': 'uid_from',
            'payload': {
                'from_uid': 'uid_from',
                'family_id': 'layer_parent_from',
                'family_type': 'parent',
                'from_family_type': 'parent',
                'is_new_family': False,
                'relationship': 'child',
                'add_user_uid': 'uid_target_too_old',
                'target_uid': 'uid_target_too_old',
                'add_user_status': 'created',
                'tmp_user_data': {},
            },
        }
        result = apply_add_family_member_action(message_document, approved=True)
        self.assertFalse(result.get('success'), msg=f'期望二次校验拦截，实际: {result}')
        self.assertEqual(result.get('data', {}).get('block_reason'), 'validation_failed')
        self.assertIn('兄弟姐妹年龄差', result.get('message', ''))


if __name__ == '__main__':
    unittest.main(verbosity=2)
