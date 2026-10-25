/**
 * 消息类型配置与工具函数
 * 集中管理 message_type 到标题、是否需审批、摘要、状态文本的映射
 */
import { getCachedUser } from '@/utils/userCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'

/**
 * 消息类型配置表
 * title: 详情页标题
 * needsApproval: 是否需要审批（控制审批区块与操作按钮显示）
 */
export const MESSAGE_TYPE_CONFIG = {
	// === 需审批消息 ===
	event_participant_invite: { title: '事件参与邀请', needsApproval: true },
	add_family_member: { title: '添加家庭成员', needsApproval: true },
	del_family_member: { title: '删除家庭成员', needsApproval: true },
	add_org_member_invite: { title: '加入组织邀请', needsApproval: true },
	add_org_member_apply: { title: '加入组织申请', needsApproval: true },
	add_org_member: { title: '添加组织关系', needsApproval: true },
	del_org_member: { title: '删除组织关系', needsApproval: true },

	// === 无需审批消息（系统通知） ===
	system_content_audit_reject: { title: '内容审核通知', needsApproval: false },
	system_storage_quota_recharge_success: { title: '存储配额充值成功', needsApproval: false },
	system_storage_sync: { title: '存储空间校验', needsApproval: false },
	homepage_recharge_success: { title: '主页空间充值成功', needsApproval: false },
	homepage_audit_pass: { title: '主页审核通过', needsApproval: false },
	homepage_audit_reject: { title: '主页审核不通过', needsApproval: false },
	homepage_audit_failed: { title: '主页审核异常', needsApproval: false },
	homepage_release_pass: { title: '主页新版本已上线', needsApproval: false },
	homepage_release_reject: { title: '主页新版本未通过', needsApproval: false },
	homepage_release_failed: { title: '主页新版本处理失败', needsApproval: false },
	system_invite_quota_reward: { title: '邀请配额到账', needsApproval: false },
	qrcode_family_member_added_notify: { title: '扫码添加家庭成员', needsApproval: false }
}

/** 是否为系统通知类型（无需审批且 sender 为 system） */
function isSystemNotificationType(messageType) {
	const type = String(messageType || '').trim()
	return type.startsWith('system_') || type.startsWith('homepage_') || type.startsWith('qrcode_')
}

/** 审核场景中文映射 */
export function getAuditBizTypeLabel(bizTypeValue) {
	const bizTypeMap = {
		career_event_media: '生涯事件图片',
		career_media: '生涯事件图片',
		avatar: '头像图片',
		tmp_avatar: '临时成员头像',
		family_image: '族谱图片',
		time_capsule: '时光胶囊图片',
		engraving: '无限画布图片',
		attachment: '附件文件'
	}
	return bizTypeMap[String(bizTypeValue || '').trim()] || '媒体内容'
}

/** 获取消息标题 */
export function getMessageTitle(messageItem) {
	const type = String(messageItem?.message_type || '').trim()
	return MESSAGE_TYPE_CONFIG[type]?.title || '消息通知'
}

/** 是否需要审批 */
export function needsMessageApproval(messageItem) {
	const type = String(messageItem?.message_type || '').trim()
	return !!MESSAGE_TYPE_CONFIG[type]?.needsApproval
}

/** 获取发送人名称 */
export function getSenderName(messageItem) {
	if (String(messageItem?.sender_uid || '') === 'system') return '管理员'
	const userinfo = getCachedUser(messageItem?.sender_uid) || {}
	return userinfo.nickname || String(messageItem?.sender_uid || '未知用户')
}

/** 获取发送人头像 */
export function getSenderAvatar(messageItem) {
	if (String(messageItem?.sender_uid || '') === 'system') return SYSTEM_AVATAR
	const userinfo = getCachedUser(messageItem?.sender_uid) || {}
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || DEFAULT_AVATAR
}

/** 获取消息摘要（列表卡片展示） */
export function getMessageSummary(messageItem) {
	const senderName = getSenderName(messageItem)
	const type = String(messageItem?.message_type || '').trim()
	switch (type) {
		case 'event_participant_invite':
			return `${senderName} 邀请你加入一段共同经历，确认后这段事件会同步进入对应人物生涯。`
		case 'add_family_member':
			return `${senderName} 发起了一条添加家庭成员申请。`
		case 'del_family_member':
			return `${senderName} 发起了一条删除家庭成员申请。`
		case 'add_org_member_invite':
		case 'add_org_member_apply':
			return `${senderName} 发起了一条组织加入申请。`
		case 'add_org_member':
			return `${senderName} 发起了一条添加组织关系申请。`
		case 'del_org_member':
			return `${senderName} 发起了一条删除组织关系申请。`
		case 'system_content_audit_reject': {
			const sceneText = getAuditBizTypeLabel(messageItem?.payload?.biz_type)
			return `审核场景：${sceneText}`
		}
		case 'system_storage_quota_recharge_success': {
			const packageName = String(messageItem?.payload?.package_name || '存储配额包').trim()
			const quotaDisplay = String(messageItem?.payload?.quota_display || '').trim()
			return `您充值的${packageName}${quotaDisplay ? `已到账，新增配额 ${quotaDisplay}。` : '已到账。'}`
		}
		case 'system_storage_sync': {
			const payload = messageItem?.payload || {}
			const dbDeleted = Number(payload.db_orphan_deleted || 0)
			const ossDeleted = Number(payload.oss_orphan_deleted || 0)
			const reauditCount = Number(payload.reaudit_submitted || 0)
			if (dbDeleted > 0 || ossDeleted > 0 || reauditCount > 0) {
				const parts = []
				if (dbDeleted > 0) parts.push(`清理无效记录 ${dbDeleted} 条`)
				if (ossDeleted > 0) parts.push(`清理 OSS 孤儿文件 ${ossDeleted} 个`)
				if (reauditCount > 0) parts.push(`重新审核 ${reauditCount} 个`)
				return parts.join('，')
			}
			return '数据一致，无需修复'
		}
		case 'homepage_recharge_success': {
			const quotaLabel = String(messageItem?.payload?.quota_type || 'space').trim() === 'audit' ? '审核次数' : '空间配额'
			return `您充值的${Number(messageItem?.payload?.quota_count || 0)}个${quotaLabel}已到账。`
		}
		case 'homepage_audit_pass':
			return '您的个人主页代码审核已通过，可以分享给他人查看。'
		case 'homepage_audit_reject':
			return '您的个人主页代码审核未通过，可修改后重新提交。'
		case 'homepage_audit_failed':
			return '个人主页审核过程发生异常，可重新上传提交。'
		case 'homepage_release_pass':
			return `您提交的个人主页新版本 v${Number(messageItem?.payload?.version || 1)} 已审核通过并替换线上版本。`
		case 'homepage_release_reject':
			return `您提交的个人主页新版本 v${Number(messageItem?.payload?.version || 1)} 未通过审核，线上版本不受影响。`
		case 'homepage_release_failed':
			return `您提交的个人主页新版本 v${Number(messageItem?.payload?.version || 1)} 处理失败，线上版本不受影响。`
		case 'system_invite_quota_reward': {
			const quotaDisplay = String(messageItem?.payload?.quota_display || '').trim()
			const quotaMb = Math.floor(Number(messageItem?.payload?.quota_bytes || 0) / (1024 * 1024))
			const quotaText = quotaDisplay || (quotaMb > 0 ? `${quotaMb}MB` : '')
			return `有新用户通过你的邀请码注册，你获得了${quotaText}存储空间。`
		}
		case 'qrcode_family_member_added_notify': {
			const newUid = String(messageItem?.payload?.new_user_uid || '').trim()
			const inviterUid = String(messageItem?.payload?.inviter_uid || '').trim()
			const notifyType = String(messageItem?.payload?.notify_type || '').trim()
			const roleLabel = String(messageItem?.payload?.role_label || '家庭成员').trim()
			if (notifyType === 'qrcode_added_inviter') {
				const newUser = getCachedUser(newUid) || {}
				const newName = newUser.nickname || newUid || '新用户'
				return `${newName}已通过扫码加入你的家庭，关系：${roleLabel}。`
			}
			const inviter = getCachedUser(inviterUid) || {}
			const inviterName = inviter.nickname || inviterUid || '邀请人'
			return `你已通过扫码加入${inviterName}的家庭，关系：${roleLabel}。`
		}
		default:
			return '点击查看消息详情'
	}
}

/** 获取消息状态文本 */
export function getMessageStatusText(messageItem) {
	const type = String(messageItem?.message_type || '').trim()
	if (isSystemNotificationType(type)) return '系统通知'
	const status = String(messageItem?.message_status || 'approval')
	const statusTextMap = {
		success: '已完成',
		done: '已完成',
		error: '异常',
		approval: '审批中',
		approved: '已审批',
		refuse: '已拒绝',
		rejected: '已拒绝'
	}
	return statusTextMap[status] || '审批中'
}

/** 获取消息状态样式类型（pending / approved / rejected） */
export function getMessageStatusType(messageItem) {
	const type = String(messageItem?.message_type || '').trim()
	if (isSystemNotificationType(type)) return 'approved'
	const status = String(messageItem?.message_status || 'approval')
	if (status === 'success' || status === 'approved' || status === 'done') return 'approved'
	if (status === 'error' || status === 'refuse' || status === 'rejected') return 'rejected'
	return 'pending'
}

/** 格式化时间（截取前 16 位） */
export function formatMessageTime(dateValue) {
	if (!dateValue) return ''
	return String(dateValue).slice(0, 16)
}
