import re
import secrets

from shared.time_utils import format_ymdhms_for_id, now_ms


def generate_uid(prefix: str = '1') -> str:
    """生成用户 UID（与 app.py 原格式一致）"""
    safe_prefix = str(prefix or '1').strip() or '1'
    return f"{safe_prefix}{now_ms()}{secrets.randbelow(9000) + 1000}"


def generate_tmp_user_uid() -> str:
    return generate_uid('2')


def is_tmp_user_uid(uid: str) -> bool:
    return bool(re.fullmatch(r'2\d+', str(uid or '').strip()))


def is_normal_user_uid(uid: str) -> bool:
    return bool(re.fullmatch(r'1\d+', str(uid or '').strip()))


def is_valid_user_uid(uid: str) -> bool:
    safe_uid = str(uid or '').strip()
    return is_normal_user_uid(safe_uid) or is_tmp_user_uid(safe_uid)


def ensure_existing_user_uid(uid: str) -> str:
    safe_uid = str(uid or '').strip()
    if is_valid_user_uid(safe_uid):
        return safe_uid
    return ''


def generate_upload_file_id() -> str:
    return f"file_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_career_event_id() -> str:
    return f"event_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_career_event_comment_id() -> str:
    return f"comment_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_family_layer_id() -> str:
    return f"blood_family_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_org_id() -> str:
    return f"org_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_org_member_id() -> str:
    return f"org_member_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_org_layer_id() -> str:
    return f"org_layer_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_org_user_relation_id() -> str:
    return f"org_user_relation_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_message_id() -> str:
    return f"message_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_time_capsule_id() -> str:
    return f"capsule_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_time_capsule_receiver_record_id() -> str:
    return f"capsule_receiver_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_storage_quota_pay_order_no() -> str:
    return f"SQ{format_ymdhms_for_id()}{secrets.randbelow(9000) + 1000}"


def generate_storage_quota_pay_log_id() -> str:
    return f"quota_pay_log_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_storage_quota_redeem_code_id() -> str:
    return f"quota_redeem_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_invite_code_id() -> str:
    return f"invite_code_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_engraving_image_id() -> str:
    return f"engraving_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_engraving_report_id() -> str:
    return f"engraving_report_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_id() -> str:
    return f"homepage_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_unpack_task_id() -> str:
    return f"hputask_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_homepage_report_id() -> str:
    return f"homepage_report_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"


def generate_invite_code() -> str:
    """生成 8 位邀请码（剔除易混淆字符）"""
    chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(secrets.choice(chars) for _ in range(8))


def generate_share_id() -> str:
    """生成匿名分享凭证（密码级强度）。

    share_id 直接作为 get_shared_career / get_homepage_share_data 的匿名访问密钥，
    必须具备不可预测性：毫秒时间戳仅作排序用途，真正的随机量由 token_hex(6) 提供
    （48 bit，约 281 万亿种），远强于原先 generate_uid('share_') 的 4 位数字。
    旧 share_id 不迁移，读取链路不做格式校验，前后两版可共存。
    """
    return f"share_{now_ms()}_{secrets.token_hex(6)}"


def generate_tmp_user_replace_secret() -> str:
    """生成临时用户替换密钥"""
    return secrets.token_hex(3)


def generate_follow_group_id() -> str:
    """生成好友分组 ID（默认分组使用固定值 default，其余用此生成）"""
    return f"follow_group_{format_ymdhms_for_id()}_{secrets.token_hex(3)}"
