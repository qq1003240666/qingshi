<template>
	<view class="qs-page detail-page">
		<view v-if="loading" class="qs-panel status-card">
			<text class="status-text">正在加载消息详情...</text>
		</view>

		<view v-else-if="loadError" class="qs-panel status-card">
			<text class="status-text">{{ loadError }}</text>
		</view>

		<template v-else>
			<view class="qs-panel detail-card">
				<text class="detail-kicker">MESSAGE DETAIL</text>
				<text class="detail-title">{{ messageTitleText }}</text>
				<view class="sender-row">
					<image class="sender-avatar" :src="senderAvatar" mode="aspectFill"></image>
					<view class="sender-copy">
						<text class="sender-name">{{ senderName }}</text>
						<text class="sender-meta">发送人</text>
					</view>
				</view>
				<view class="meta-list">
					<view class="meta-row">
						<text class="meta-label">发送时间</text>
						<text class="meta-value">{{ displayCreateTime }}</text>
					</view>
					<view class="meta-row">
						<text class="meta-label">消息状态</text>
						<view class="status-chip" :class="`status-chip-${statusType}`">
							<text class="status-chip-text">{{ statusText }}</text>
						</view>
					</view>
					<view class="meta-row">
						<text class="meta-label">消息类型</text>
						<text class="meta-value">{{ messageTypeLabel }}</text>
					</view>
				</view>
			</view>

			<view class="qs-panel detail-card">
				<text class="section-title">消息内容</text>
				<template v-if="isEventInviteMessage">
					<view class="detail-content detail-rich-content">
						<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ senderName }}</text>
						<text>邀请</text>
						<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ payloadTargetName }}</text>
						<text>加入</text>
						<image class="inline-user-avatar" :src="payloadFromUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ payloadFromUserName }}</text>
						<text>的下面这段经历，同意后这段经历会显示在</text>
						<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ payloadTargetName }}</text>
						<text>的生涯中。</text>
					</view>
					<view v-if="eventData.event_id" class="event-box">
						<text class="event-content-title">事件内容</text>
						<text class="event-box-title">{{ eventData.title || '未命名事件' }}</text>
						<text class="event-box-time">{{ eventDateText }}</text>
						<text class="event-box-content">{{ eventData.content || '暂无事件描述' }}</text>
						<view v-if="eventImageList.length" class="event-media-list">
							<image v-for="mediaItem in eventImageList" :key="mediaItem.url" class="event-media-image" :src="mediaItem.url" mode="aspectFill"></image>
						</view>
					</view>
				</template>
				<template v-else-if="isAddFamilyMessage || isDeleteFamilyMessage">
					<view class="detail-content detail-rich-content">
						<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ senderName }}</text>
						<text v-if="isDeleteFamilyMessage">发起了一条删除家庭成员申请，准备将</text>
						<text v-else>发起了一条添加家庭成员申请，准备将</text>
						<image class="inline-user-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ targetMemberName }}</text>
						<text v-if="isDeleteFamilyMessage">从</text>
						<text v-else>以{{ payloadRelationshipText }}身份加入</text>
						<image class="inline-user-avatar" :src="payloadFromUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ payloadFromUserName }}</text>
						<text>的{{ relationshipFamilyTypeLabel }}{{ isDeleteFamilyMessage ? '中移除' : '' }}。</text>
					</view>
					<view class="payload-box relationship-box">
						<view class="meta-row">
							<text class="meta-label">关系类型</text>
							<text class="meta-value">{{ payloadRelationshipText }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">家庭类型</text>
							<text class="meta-value">{{ relationshipFamilyTypeLabel }}</text>
						</view>
						<view class="relationship-preview-wrap">
							<text class="event-content-title">家庭关系预览</text>
							<view class="relationship-stage">
								<view class="relationship-parent-row">
									<view v-for="member in previewParents" :key="member.key" class="relationship-member-column">
										<text class="relationship-member-role">{{ member.role }}</text>
										<view class="relationship-member-card" :class="[`relationship-member-card-${resolveGenderType(member.user)}`, { 'relationship-member-card-focused': member.isFocused }]">
											<text class="relationship-member-focus-badge" :class="{ 'relationship-member-focus-badge-placeholder': !member.focusLabel }">{{ member.focusLabel || '占位标签' }}</text>
											<image class="relationship-member-avatar" :src="resolveAvatar(member.user)" mode="aspectFill"></image>
											<text class="relationship-member-name">{{ resolveName(member.user) }}</text>
										</view>
									</view>
								</view>
								<view class="relationship-divider"></view>
								<view class="relationship-child-row">
									<view v-for="member in previewChildren" :key="member.key" class="relationship-member-column relationship-child-column">
										<text class="relationship-member-role">{{ member.role }}</text>
										<view class="relationship-member-card" :class="[`relationship-member-card-${resolveGenderType(member.user)}`, { 'relationship-member-card-focused': member.isFocused }]">
											<text class="relationship-member-focus-badge" :class="{ 'relationship-member-focus-badge-placeholder': !member.focusLabel }">{{ member.focusLabel || '占位标签' }}</text>
											<image class="relationship-member-avatar" :src="resolveAvatar(member.user)" mode="aspectFill"></image>
											<text class="relationship-member-name">{{ resolveName(member.user) }}</text>
										</view>
									</view>
								</view>
							</view>
						</view>
					</view>
				</template>
				<template v-else-if="isOrgJoinMessage">
					<view class="detail-content detail-rich-content">
						<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ senderName }}</text>
						<text v-if="isOrgInviteMessage">邀请</text>
						<text v-else>申请加入</text>
						<image class="inline-user-avatar" :src="targetUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ payloadTargetName }}</text>
						<text>{{ isOrgInviteMessage ? '加入组织' : '进入组织' }}</text>
						<text class="inline-user-name">{{ orgDisplayName }}</text>
					</view>
					<view class="payload-box">
						<view class="org-summary-row">
							<image class="org-summary-avatar" :src="orgDisplayAvatar" mode="aspectFill"></image>
							<view class="org-summary-copy">
								<text class="org-summary-name">{{ orgDisplayName }}</text>
								<text class="org-summary-meta">{{ payloadOrgId || '未提供组织编号' }}</text>
							</view>
						</view>
						<view class="meta-row">
							<text class="meta-label">消息场景</text>
							<text class="meta-value">{{ isOrgInviteMessage ? '组织邀请成员加入' : '用户申请加入组织' }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">加入角色</text>
							<text class="meta-value">{{ payloadTargetRoleTitle || '成员' }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">组织根节点</text>
							<text class="meta-value">{{ payloadNodeId || '未提供' }}</text>
						</view>
					</view>
				</template>
				<template v-else-if="isOrgRelationMessage">
					<view class="detail-content detail-rich-content">
						<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ senderName }}</text>
						<text>{{ isAddOrgRelationMessage ? '发起了一条组织关系添加申请，准备将' : '发起了一条组织关系删除申请，准备将' }}</text>
						<image class="inline-user-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ targetMemberName }}</text>
						<text>{{ isAddOrgRelationMessage ? orgRelationActionText : '从组织关系中移除' }}</text>
						<image class="inline-user-avatar" :src="anchorUserAvatar" mode="aspectFill"></image>
						<text class="inline-user-name">{{ anchorUserName }}</text>
						<text>所在的组织结构中。</text>
					</view>
					<view class="payload-box">
						<view class="org-summary-row">
							<image class="org-summary-avatar" :src="orgDisplayAvatar" mode="aspectFill"></image>
							<view class="org-summary-copy">
								<text class="org-summary-name">{{ orgDisplayName }}</text>
								<text class="org-summary-meta">{{ payloadOrgId || '未提供组织编号' }}</text>
							</view>
						</view>
						<view class="meta-row">
							<text class="meta-label">关系方向</text>
							<text class="meta-value">{{ orgRelationDirectionText }}</text>
						</view>
						<view v-if="isAddOrgRelationMessage" class="meta-row">
							<text class="meta-label">添加区域</text>
							<text class="meta-value">{{ orgRelationZoneText }}</text>
						</view>
						<view v-if="isAddOrgRelationMessage" class="meta-row">
							<text class="meta-label">成员位置</text>
							<text class="meta-value">{{ orgRelationSlotText }}</text>
						</view>
						<view v-else class="meta-row">
							<text class="meta-label">删除角色</text>
							<text class="meta-value">{{ orgDeleteRoleText }}</text>
						</view>
						<view v-if="payloadLayerId" class="meta-row">
							<text class="meta-label">关系层编号</text>
							<text class="meta-value">{{ payloadLayerId }}</text>
						</view>
						<view class="org-relation-preview-grid">
							<view class="org-relation-person-card">
								<text class="org-relation-person-label">锚点成员</text>
								<image class="org-relation-person-avatar" :src="anchorUserAvatar" mode="aspectFill"></image>
								<text class="org-relation-person-name">{{ anchorUserName }}</text>
							</view>
							<view class="org-relation-arrow">{{ isAddOrgRelationMessage ? '→' : '×' }}</view>
							<view class="org-relation-person-card org-relation-person-card-target">
								<text class="org-relation-person-label">目标成员</text>
								<image class="org-relation-person-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
								<text class="org-relation-person-name">{{ targetMemberName }}</text>
							</view>
						</view>
					</view>
				</template>
				<template v-else-if="isAuditRejectMessage">
					<view class="detail-content">{{ fixedAuditRejectContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">审核场景</text>
							<text class="meta-value">{{ auditSceneName }}</text>
						</view>
					</view>
				</template>
				<template v-else-if="isStorageRechargeMessage">
					<view class="detail-content">{{ storageRechargeContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">套餐名称</text>
							<text class="meta-value">{{ storagePackageName }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">到账配额</text>
							<text class="meta-value">{{ storageQuotaDisplay }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">支付金额</text>
							<text class="meta-value">{{ storageAmountYuan }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">订单号</text>
							<text class="meta-value">{{ storageOrderNo || '未提供' }}</text>
						</view>
						<view class="action-hint-row">
							<text class="action-hint-text">{{ storageActionText }}</text>
						</view>
					</view>
				</template>
				<template v-else-if="isStorageSyncMessage">
					<view class="detail-content">{{ storageSyncContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">数据库记录</text>
							<text class="meta-value">{{ storageSyncUploadFilesTotal }} 条</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">OSS 文件</text>
							<text class="meta-value">{{ storageSyncOssFilesTotal }} 个</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">清理无效记录</text>
							<text class="meta-value">{{ storageSyncDbOrphanDeleted }} 条</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">清理 OSS 孤儿</text>
							<text class="meta-value">{{ storageSyncOssOrphanDeleted }} 个</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">回收配额</text>
							<text class="meta-value">{{ storageSyncReleasedBytesText }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">重新审核</text>
							<text class="meta-value">{{ storageSyncReauditSubmitted }} 个</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">实际使用</text>
							<text class="meta-value">{{ storageSyncActualUsedBytesText }}</text>
						</view>
						<view class="action-hint-row">
							<text class="action-hint-text">{{ storageSyncActionText }}</text>
						</view>
					</view>
				</template>
				<template v-else-if="isHomepageRechargeMessage">
					<view class="detail-content">{{ homepageMsgContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">充值类型</text>
							<text class="meta-value">{{ homepageRechargeQuotaLabel }}</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">充值数量</text>
							<text class="meta-value">{{ homepageRechargeQuotaCount }} 个</text>
						</view>
						<view class="meta-row">
							<text class="meta-label">订单号</text>
							<text class="meta-value">{{ homepageRechargeOrderNo || '未提供' }}</text>
						</view>
					</view>
				</template>
				<template v-else-if="isHomepageAuditPassMessage">
					<view class="detail-content">{{ homepageMsgContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">主页编号</text>
							<text class="meta-value">{{ homepageAuditHomepageId }}</text>
						</view>
						<view class="action-hint-row">
							<text class="action-hint-text">可以分享给他人查看，或在小程序中预览</text>
						</view>
					</view>
				</template>
				<template v-else-if="isHomepageAuditRejectMessage">
					<view class="detail-content">{{ homepageMsgContent }}</view>
					<view class="payload-box">
						<view class="meta-row">
							<text class="meta-label">主页编号</text>
							<text class="meta-value">{{ homepageAuditHomepageId }}</text>
						</view>
						<view class="action-hint-row">
							<text class="action-hint-text">可修改代码后重新上传提交审核</text>
						</view>
					</view>
				</template>
				<template v-else>
					<view class="payload-box">
						<text class="payload-text">{{ formattedPayload }}</text>
					</view>
				</template>
			</view>

			<view class="qs-panel detail-card">
				<text class="section-title">审批状态</text>
				<view v-if="approvalGroups.length" class="approval-group-list">
					<view v-for="groupItem in approvalGroups" :key="groupItem.group_name" class="approval-group-card">
						<view class="approval-group-head">
							<view class="approval-group-title-row">
								<text class="approval-group-title">{{ groupItem.group_name || '审批组' }}</text>
								<text class="approval-mode-chip">{{ getApprovalModeText(groupItem.approval_mode) }}</text>
							</view>
							<text class="approval-group-status">{{ getGroupStatusText(groupItem) }}</text>
						</view>
						<view class="approval-group-body">
							<view class="approval-user-panel">
								<text class="approval-panel-label">审批人</text>
								<scroll-view class="approval-user-scroll" scroll-x show-scrollbar="false">
									<view class="approval-user-list">
										<view v-for="approverItem in getGroupApproverList(groupItem)" :key="`${groupItem.group_name}-${approverItem.uid}`" class="approval-user-item">
											<image class="approval-user-avatar" :class="`approval-user-avatar-${getApproverStatus(groupItem, approverItem.uid)}`" :src="getUserAvatar(approverItem.uid)" mode="aspectFill"></image>
											<text class="approval-user-name">{{ getUserNickname(approverItem.uid) }}</text>
										</view>
									</view>
								</scroll-view>
							</view>
							<view class="approval-group-meta-row">
								<view class="approval-group-meta-item">
									<text class="approval-group-meta-label">审批状态</text>
									<text class="approval-group-meta-value">{{ getGroupStatusText(groupItem) }}</text>
								</view>
								<view class="approval-group-meta-item">
									<text class="approval-group-meta-label">审批时间</text>
									<text class="approval-group-meta-value">{{ getGroupActionTimeText(groupItem) }}</text>
								</view>
							</view>
						</view>
						<view v-if="hasGroupComment(groupItem)" class="approval-group-comment-box">
							<text class="approval-group-comment-label">审批备注</text>
							<text class="approval-group-comment-text">{{ getGroupCommentText(groupItem) }}</text>
						</view>
					</view>
				</view>
				<view v-else class="approval-empty-box">
					<text class="status-text">当前消息暂无审批信息</text>
				</view>
			</view>

			<view v-if="canAction" class="action-row">
				<input v-model="actionComment" class="action-comment-input" type="text" maxlength="100" placeholder="可选：填写审批备注"></input>
				<button class="qs-button qs-button-light action-btn" :disabled="actionLoading" @click="handleAction('refuse')">拒绝</button>
				<button class="qs-button action-btn" :disabled="actionLoading" @click="handleAction('approved')">确认同意</button>
			</view>
		</template>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { getCachedOrgInfo, getOrgInfo } from '@/utils/orgCache'
import { setUnreadMessageCount, unreadMessageCount } from '@/utils/messageUnread'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const defaultAvatar = '/static/navigationbar/profile.png'
const systemAvatar = '/static/base/史.png'
const loading = ref(true)
const loadError = ref('')
const actionLoading = ref(false)
const actionComment = ref('')
const messageId = ref('')
const currentUid = ref('')
const messageData = ref({})
const eventData = ref({})

const approvalGroups = computed(() => Array.isArray(messageData.value.approval_groups) ? messageData.value.approval_groups : [])
const isEventInviteMessage = computed(() => String(messageData.value.message_type || '') === 'event_participant_invite')
const isAddFamilyMessage = computed(() => String(messageData.value.message_type || '') === 'add_family_member')
const isDeleteFamilyMessage = computed(() => String(messageData.value.message_type || '') === 'del_family_member')
const isOrgInviteMessage = computed(() => String(messageData.value.message_type || '') === 'add_org_member_invite')
const isOrgApplyMessage = computed(() => String(messageData.value.message_type || '') === 'add_org_member_apply')
const isOrgJoinMessage = computed(() => isOrgInviteMessage.value || isOrgApplyMessage.value)
const isAddOrgRelationMessage = computed(() => String(messageData.value.message_type || '') === 'add_org_member')
const isDeleteOrgRelationMessage = computed(() => String(messageData.value.message_type || '') === 'del_org_member')
const isOrgRelationMessage = computed(() => isAddOrgRelationMessage.value || isDeleteOrgRelationMessage.value)
const isAuditRejectMessage = computed(() => String(messageData.value.message_type || '') === 'system_content_audit_reject')
const isStorageRechargeMessage = computed(() => String(messageData.value.message_type || '') === 'system_storage_quota_recharge_success')
const isStorageSyncMessage = computed(() => String(messageData.value.message_type || '') === 'system_storage_sync')
const isHomepageRechargeMessage = computed(() => String(messageData.value.message_type || '') === 'homepage_recharge_success')
const isHomepageAuditPassMessage = computed(() => String(messageData.value.message_type || '') === 'homepage_audit_pass')
const isHomepageAuditRejectMessage = computed(() => String(messageData.value.message_type || '') === 'homepage_audit_reject' || String(messageData.value.message_type || '') === 'homepage_audit_failed')
const isHomepageSystemMessage = computed(() => isHomepageRechargeMessage.value || isHomepageAuditPassMessage.value || isHomepageAuditRejectMessage.value)
const senderUserinfo = computed(() => getCachedUser(messageData.value.sender_uid) || {})
const senderAvatar = computed(() => String(messageData.value.sender_uid || '') === 'system' ? systemAvatar : (senderUserinfo.value.avatar || defaultAvatar))
const senderName = computed(() => String(messageData.value.sender_uid || '') === 'system' ? '管理员' : (senderUserinfo.value.nickname || String(messageData.value.sender_uid || '未知用户')))
const displayCreateTime = computed(() => formatDecisionTime(messageData.value.created_at || messageData.value.carete_at) || '暂无时间')
const payloadFromUid = computed(() => String(messageData.value.payload?.from_uid || '').trim())
const payloadFromUser = computed(() => getCachedUser(payloadFromUid.value) || {})
const payloadFromUserName = computed(() => payloadFromUser.value.nickname || payloadFromUser.value.username || payloadFromUid.value || '未知用户')
const payloadFromUserAvatar = computed(() => payloadFromUser.value.avatar || payloadFromUser.value.avatar_url || defaultAvatar)
const statusText = computed(() => {
	if (isAuditRejectMessage.value || isStorageSyncMessage.value || isHomepageSystemMessage.value) {
		return '系统通知'
	}
	const statusMap = { success: '已完成', done: '已完成', error: '异常', approval: '审批中', approved: '已审批', rejected: '已拒绝', refuse: '已拒绝' }
	return statusMap[String(messageData.value.message_status || 'approval')] || '审批中'
})
const statusType = computed(() => {
	if (isAuditRejectMessage.value || isStorageSyncMessage.value || isHomepageSystemMessage.value) {
		return 'approved'
	}
	const status = String(messageData.value.message_status || 'approval')
	if (status === 'success' || status === 'approved' || status === 'done') return 'approved'
	if (status === 'error' || status === 'rejected' || status === 'refuse') return 'rejected'
	return 'pending'
})
const messageTypeLabel = computed(() => {
	const typeMap = {
		event_participant_invite: '事件参与邀请',
		add_family_member: '添加家庭成员',
		del_family_member: '删除家庭成员',
		add_org_member_invite: '加入组织邀请',
		add_org_member_apply: '加入组织申请',
		add_org_member: '添加组织关系',
		del_org_member: '删除组织关系',
		system_content_audit_reject: '内容审核通知',
		system_storage_quota_recharge_success: '存储配额充值成功',
		system_storage_sync: '存储空间校验',
		homepage_recharge_success: '主页空间充值成功',
		homepage_audit_pass: '主页审核通过',
		homepage_audit_reject: '主页审核不通过',
		homepage_audit_failed: '主页审核异常'
	}
	return typeMap[String(messageData.value.message_type || '')] || '消息通知'
})
const messageTitleText = computed(() => messageTypeLabel.value)
const formattedPayload = computed(() => {
	try {
		return JSON.stringify(messageData.value.payload || {}, null, 2)
	} catch (error) {
		return '{}'
	}
})
const eventDateText = computed(() => {
	const startDate = String(eventData.value.start_date || '').trim()
	const endDate = String(eventData.value.end_date || '').trim()
	if (!startDate && !endDate) return '未设置时间'
	if (startDate && endDate && startDate !== endDate) {
		return `${startDate} ~ ${endDate}`
	}
	return startDate || endDate
})
const payloadAddUserUid = computed(() => String(messageData.value.payload?.add_user_uid || '').trim())
const payloadTargetUid = computed(() => String(messageData.value.payload?.target_uid || messageData.value.payload?.to_uid || messageData.value.payload?.delete_uid || '').trim())
const payloadTargetUser = computed(() => getCachedUser(payloadTargetUid.value) || {})
const payloadTargetName = computed(() => payloadTargetUser.value.nickname || payloadTargetUser.value.username || payloadTargetUid.value || '未提供')
const targetUserAvatar = computed(() => payloadTargetUser.value.avatar || payloadTargetUser.value.avatar_url || defaultAvatar)
const payloadRelationshipText = computed(() => {
	const payload = messageData.value.payload || {}
	const relationValue = String(payload.add_role || payload.relationship || payload.family_relationship || payload.relation || '').trim()
	const familyType = String(payload.family_type || payload.from_family_type || 'child').trim()
	const relationMap = {
		man: familyType === 'parent' ? '父亲' : '丈夫',
		woman: familyType === 'parent' ? '母亲' : '妻子',
		child: familyType === 'parent' ? '兄弟姐妹' : '子女'
	}
	return relationMap[relationValue] || '未提供'
})
const relationshipSourceFamilyData = computed(() => messageData.value.payload?.source_family_data || {})
const relationshipFamilyTypeLabel = computed(() => String(messageData.value.payload?.family_type || messageData.value.payload?.from_family_type || 'child').trim() === 'parent' ? '父家庭' : '子家庭')
const payloadOrgId = computed(() => String(messageData.value.payload?.org_id || '').trim())
const payloadNodeId = computed(() => String(messageData.value.payload?.node_id || '').trim())
const payloadTargetRoleTitle = computed(() => String(messageData.value.payload?.target_role_title || '').trim())
const payloadAnchorUid = computed(() => String(messageData.value.payload?.anchor_uid || messageData.value.payload?.from_uid || '').trim())
const anchorUser = computed(() => getCachedUser(payloadAnchorUid.value) || {})
const anchorUserName = computed(() => anchorUser.value.nickname || anchorUser.value.username || payloadAnchorUid.value || '当前成员')
const anchorUserAvatar = computed(() => anchorUser.value.avatar || anchorUser.value.avatar_url || defaultAvatar)
const cachedOrgProfile = computed(() => getCachedOrgInfo(payloadOrgId.value) || {})
const orgDisplayName = computed(() => String(messageData.value.payload?.org_name || cachedOrgProfile.value.org_name || payloadOrgId.value || '组织').trim() || '组织')
const orgDisplayAvatar = computed(() => cachedOrgProfile.value.avatar_display_url || cachedOrgProfile.value.avatar || defaultAvatar)
const orgRelationDirection = computed(() => String(messageData.value.payload?.direction || '').trim())
const orgRelationZone = computed(() => String(messageData.value.payload?.relation_zone || '').trim())
const orgRelationSlot = computed(() => String(messageData.value.payload?.relation_slot || '').trim())
const payloadLayerId = computed(() => String(messageData.value.payload?.layer_id || '').trim())
const payloadDeleteRole = computed(() => String(messageData.value.payload?.role || '').trim())
const orgRelationDirectionText = computed(() => orgRelationDirection.value === 'parent' ? '上级关系' : orgRelationDirection.value === 'child' ? '下级关系' : '未提供')
const orgRelationZoneText = computed(() => orgRelationZone.value === 'parent' ? '父级区域' : orgRelationZone.value === 'child' ? '子级区域' : '未提供')
const orgRelationSlotText = computed(() => orgRelationSlot.value === 'parent' ? '上级槽位' : orgRelationSlot.value === 'child' ? '下级槽位/同级槽位' : '未提供')
const orgDeleteRoleText = computed(() => payloadDeleteRole.value === 'parent' ? '删除上级成员' : payloadDeleteRole.value === 'child' ? '删除下级成员' : '未提供')
const orgRelationActionText = computed(() => {
	if (orgRelationDirection.value === 'parent' && orgRelationSlot.value === 'parent') return '添加为上级成员，与'
	if (orgRelationDirection.value === 'parent' && orgRelationSlot.value === 'child') return '添加为同级成员，加入'
	if (orgRelationDirection.value === 'child') return '添加为下级成员，挂接到'
	return '加入'
})
const fixedAuditRejectContent = '您上传的图片未通过内容审核，系统已自动删除该文件并释放对应配额，请在相关页面手动清理记录。'
function getAuditBizTypeLabel(bizTypeValue) {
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
const auditSceneName = computed(() => getAuditBizTypeLabel(messageData.value.payload?.biz_type || messageData.value.payload?.scene_name || ''))
const storageRechargeContent = computed(() => String(messageData.value.payload?.content || '您的存储配额充值已到账。').trim())
const storagePackageName = computed(() => String(messageData.value.payload?.package_name || '存储配额包').trim())
const storageQuotaDisplay = computed(() => String(messageData.value.payload?.quota_display || '').trim() || String(messageData.value.payload?.quota_bytes || 0))
const storageAmountYuan = computed(() => {
	const amountYuan = String(messageData.value.payload?.amount_yuan || '').trim()
	if (amountYuan) {
		return `${amountYuan} 元`
	}
	const amountFen = Number(messageData.value.payload?.amount_fen || 0)
	return `${(amountFen / 100).toFixed(2)} 元`
})
const storageOrderNo = computed(() => String(messageData.value.payload?.order_no || '').trim())
const storageActionText = computed(() => String(messageData.value.payload?.action_text || '查看存储相册').trim())

// 存储空间校验消息
const storageSyncContent = computed(() => String(messageData.value.payload?.content || '存储空间校验完成。').trim())
const storageSyncUploadFilesTotal = computed(() => Number(messageData.value.payload?.upload_files_total || 0))
const storageSyncOssFilesTotal = computed(() => Number(messageData.value.payload?.oss_files_total || 0))
const storageSyncDbOrphanDeleted = computed(() => Number(messageData.value.payload?.db_orphan_deleted || 0))
const storageSyncOssOrphanDeleted = computed(() => Number(messageData.value.payload?.oss_orphan_deleted || 0))
const storageSyncReleasedBytesText = computed(() => String(messageData.value.payload?.released_bytes_text || '0 B').trim())
const storageSyncReauditSubmitted = computed(() => Number(messageData.value.payload?.reaudit_submitted || 0))
const storageSyncActualUsedBytesText = computed(() => String(messageData.value.payload?.actual_used_bytes_text || '0 B').trim())
const storageSyncActionText = computed(() => String(messageData.value.payload?.action_text || '查看存储相册').trim())

// 个人主页空间消息
const homepageMsgTitle = computed(() => String(messageData.value.payload?.title || '个人主页空间通知').trim())
const homepageMsgContent = computed(() => String(messageData.value.payload?.content || '').trim())
const homepageRechargeQuotaLabel = computed(() => {
	const qt = String(messageData.value.payload?.quota_type || 'space').trim()
	return qt === 'audit' ? '审核次数' : '空间配额'
})
const homepageRechargeQuotaCount = computed(() => Number(messageData.value.payload?.quota_count || 0))
const homepageRechargeOrderNo = computed(() => String(messageData.value.payload?.order_no || '').trim())
const homepageAuditHomepageId = computed(() => String(messageData.value.payload?.homepage_id || '').trim())

/**
 * 富化 uid 为用户数据对象
 */
function enrichUid(uid) {
	if (!uid) return null
	const safeUid = String(uid).trim()
	const cached = getCachedUser(safeUid) || {}
	return { uid: safeUid, nickname: cached.nickname, username: cached.username, avatar: cached.avatar || cached.avatar_url, gender_index: cached.gender_index ?? cached.gender ?? 0 }
}

/**
 * 目标成员数据（正式用户从缓存取，临时用户从 tmp_user_data 取）
 */
const targetMemberData = computed(() => {
	const payload = messageData.value.payload || {}
	const td = payload.tmp_user_data || payload.add_tmp_user_data || payload.del_user_data || {}
	const tdName = td.username || td.nickname
	if (tdName) {
		return { nickname: tdName, username: tdName, avatar: td.avatar || td.avatar_url, gender_index: td.gender_index ?? td.gender ?? 0 }
	}
	return enrichUid(payload.add_user_uid || payload.target_uid || payload.del_user_uid || payload.delete_uid) || {}
})

const targetMemberAvatar = computed(() => targetMemberData.value.avatar || defaultAvatar)
const targetMemberName = computed(() => targetMemberData.value.nickname || targetMemberData.value.username || '待添加成员')

/**
 * 构建富化后的家庭关系预览数据
 * 1. 从 source_family_data 富化所有 uid
 * 2. 按 add_role 插入/替换目标用户
 * 3. 删除消息时移除目标用户
 */
const previewFamilyData = computed(() => {
	const source = relationshipSourceFamilyData.value || {}
	const relationship = String(messageData.value.payload?.add_role || messageData.value.payload?.relationship || '').trim()
	const familyType = String(messageData.value.payload?.family_type || messageData.value.payload?.from_family_type || 'child').trim()
	const fromUid = String(messageData.value.payload?.from_uid || '').trim()
	const isDelete = isDeleteFamilyMessage.value
	const targetUid = String(messageData.value.payload?.add_user_uid || messageData.value.payload?.target_uid || messageData.value.payload?.del_user_uid || messageData.value.payload?.delete_uid || '').trim()

	const rawParents = Array.isArray(source.parent_uids_list) ? source.parent_uids_list : ['', '']
	let parentUsers = [enrichUid(rawParents[0]), enrichUid(rawParents[1])]
	let childUsers = (Array.isArray(source.child_uids_list) ? source.child_uids_list : []).map(enrichUid).filter(Boolean)

	// 确保 fromUid 在子女列表中（父家庭场景）
	if (familyType === 'parent' && fromUid && !childUsers.find(u => u?.uid === fromUid)) {
		childUsers.unshift(enrichUid(fromUid))
	}

	// 应用添加/删除操作
	if (isDelete) {
		// 删除消息：保留被删除人位置，用 del_user_data 的数据替换，标记为待删除
		const delUser = targetMemberData.value
		const delMember = { uid: targetUid || '', nickname: delUser.nickname, username: delUser.username, avatar: delUser.avatar, gender_index: delUser.gender_index }
		if (relationship === 'man') parentUsers[0] = delMember
		if (relationship === 'woman') parentUsers[1] = delMember
		if (relationship === 'child') {
			const idx = childUsers.findIndex(u => u?.uid === targetUid)
			if (idx >= 0) {
				childUsers[idx] = delMember
			} else {
				childUsers.push(delMember)
			}
		}
	} else {
		const target = targetMemberData.value
		const targetUser = { uid: targetUid || '', nickname: target.nickname, username: target.username, avatar: target.avatar, gender_index: target.gender_index }
		if (relationship === 'man') parentUsers[0] = targetUser
		if (relationship === 'woman') parentUsers[1] = targetUser
		if (relationship === 'child') childUsers.push(targetUser)
	}

	const parentRoles = familyType === 'parent' ? ['父亲', '母亲'] : ['丈夫', '妻子']
	const parents = parentRoles.map((role, i) => {
		const user = parentUsers[i]
		const isTarget = targetUid && user?.uid === targetUid
		const isFrom = user?.uid && user.uid === fromUid
		return {
			key: `p${i}`,
			role,
			user,
			isFocused: isTarget || isFrom,
			focusLabel: isTarget ? (isDelete ? '待删除成员' : '待添加成员') : (isFrom ? '发起人' : ''),
		}
	})

	const childRole = familyType === 'parent' ? '兄弟姐妹' : '子女'
	const children = childUsers.map((u, i) => {
		const isTarget = targetUid && u?.uid === targetUid
		const isFrom = u?.uid && u.uid === fromUid
		return {
			key: `c${i}`,
			role: isFrom ? '本人' : childRole,
			user: u,
			isFocused: isTarget || isFrom,
			focusLabel: isTarget ? (isDelete ? '待删除成员' : '待添加成员') : (isFrom ? '发起人' : ''),
		}
	})

	return { parents, children }
})

const previewParents = computed(() => previewFamilyData.value.parents)
const previewChildren = computed(() => previewFamilyData.value.children)

function resolveGenderType(user) {
	const g = Number(user?.gender_index ?? 0)
	if (g === 1) return 'male'
	if (g === 2) return 'female'
	return 'unknown'
}

function resolveAvatar(user) {
	return user?.avatar || defaultAvatar
}

function resolveName(user) {
	return user?.nickname || user?.username || '待添加成员'
}

const eventImageList = computed(() => {
	const mediaList = Array.isArray(eventData.value.media_list) ? eventData.value.media_list : []
	return mediaList.filter(item => String(item?.media_type || '').trim() === 'image' && String(item?.url || '').trim()).map(item => ({
		url: String(item.url).trim()
	}))
})
const canAction = computed(() => {
	if (!currentUid.value) return false
	if (String(messageData.value.executed_status) === 'True' || messageData.value.executed_status === true) return false
	return approvalGroups.value.some(groupItem => {
		if (!getGroupApproverList(groupItem).some(item => item.uid === currentUid.value)) return false
		return !getApproverDecision(groupItem, currentUid.value)
	})
})

async function loadMessageDetail() {
	loading.value = true
	loadError.value = ''
	const cachedMessage = uni.getStorageSync('currentMessageItem')
	if (cachedMessage && String(cachedMessage.message_id || '').trim() === messageId.value) {
		messageData.value = cachedMessage
	}
	const response = await httpRequest('/get_message_detail', { message_id: messageId.value }, { showErrorToast: false })
	if (response.code !== 200) {
		loadError.value = response.message || '加载消息失败'
		loading.value = false
		return
	}
	messageData.value = response.message_data || response.data?.message_data || {}
	eventData.value = messageData.value.event_data || {}
	if (!isMessageReadByCurrentUser(messageData.value)) {
		const readResponse = await httpRequest('/read_message', { message_id: messageId.value }, { showErrorToast: false })
		if (readResponse.code === 200) {
			messageData.value = readResponse.message_data || readResponse.data?.message_data || messageData.value
			eventData.value = messageData.value.event_data || eventData.value
			setUnreadMessageCount(Math.max(0, Number(unreadMessageCount.value || 0) - 1))
		}
	}
	if (messageData.value.sender_uid && String(messageData.value.sender_uid || '').trim() !== 'system') {
		await getUserinfo(messageData.value.sender_uid)
	}
	await warmDetailUsers()
	if (eventData.value.of_uid) {
		await getUserinfo(eventData.value.of_uid)
	}
	uni.$emit('updateOneMessageStatus', {
		message_id: messageId.value,
		message_status: messageData.value.message_status,
		executed_status: messageData.value.executed_status,
		executed_at: messageData.value.executed_at,
		approval_groups: messageData.value.approval_groups || [],
		read_uids: messageData.value.read_uids || []
	})
	loading.value = false
}

function isMessageReadByCurrentUser(messageItem) {
	const readUids = Array.isArray(messageItem?.read_uids) ? messageItem.read_uids.map(item => String(item || '').trim()) : []
	return !!currentUid.value && readUids.includes(currentUid.value)
}

function getGroupApproverList(groupItem = {}) {
	const uidList = Array.isArray(groupItem?.approver_uids) ? groupItem.approver_uids : []
	return uidList.map(uid => ({ uid: String(uid || '').trim() })).filter(item => item.uid)
}

function getGroupDecisionList(groupItem = {}) {
	return Array.isArray(groupItem?.approver_decisions) ? groupItem.approver_decisions : []
}

function getApproverDecision(groupItem = {}, uid) {
	const safeUid = String(uid || '').trim()
	return getGroupDecisionList(groupItem).find(item => String(item?.uid || '').trim() === safeUid) || null
}

function getGroupStatusText(groupItem = {}) {
	const rawStatus = groupItem?.approver_status || 'pending'
	const statusMap = {
		success: '已完成',
		error: '异常',
		approval: '审批中',
		approved: '已审批',
		rejected: '已拒绝',
		refuse: '已拒绝',
		pending: '待处理'
	}
	return statusMap[String(rawStatus || 'approval')] || '审批中'
}

function getApprovalModeText(modeValue) {
	const modeMap = {
		any_one: '任一人审批',
		all: '全员审批'
	}
	return modeMap[String(modeValue || '').trim()] || '审批模式'
}


function getDecisionType(statusValue) {
	const safeStatus = String(statusValue || 'pending').trim().toLowerCase()
	if (['approved', 'approve', 'agreed', 'agree', 'success', 'pass', 'passed'].includes(safeStatus)) return 'approved'
	if (['rejected', 'reject', 'refused', 'refuse', 'error', 'deny', 'denied'].includes(safeStatus)) return 'rejected'
	return 'pending'
}

function getApproverStatus(groupItem = {}, uid) {
	const matchedDecision = getApproverDecision(groupItem, uid)
	return getDecisionType(matchedDecision?.status || matchedDecision?.decision || matchedDecision?.action || 'pending')
}

function formatDecisionTime(timeValue) {
	if (!timeValue) return ''
	return String(timeValue).replace('T', ' ').slice(0, 16)
}

function getDecisionStatusText(statusValue) {
	const statusMap = {
		success: '已完成',
		error: '异常',
		approval: '审批中',
		approved: '已同意',
		rejected: '已拒绝',
		refuse: '已拒绝',
		pending: '待审批'
	}
	return statusMap[String(statusValue || 'pending')] || '待审批'
}

function getApproverDisplayText(groupItem = {}, uid) {
	const matchedDecision = getApproverDecision(groupItem, uid)
	const statusTextValue = getDecisionStatusText(matchedDecision?.action || 'pending')
	const actionTime = formatDecisionTime(matchedDecision?.action_at || matchedDecision?.executed_at || matchedDecision?.updated_at)
	const commentText = String(matchedDecision?.comment || '').trim()
	const metaList = [statusTextValue]
	if (actionTime) {
		metaList.push(actionTime)
	}
	if (commentText) {
		metaList.push(`备注：${commentText}`)
	}
	return metaList.join(' · ')
}

function getGroupActionTimeText(groupItem = {}) {
	const decisionTimeList = getGroupDecisionList(groupItem)
		.map(item => formatDecisionTime(item?.action_at || item?.executed_at || item?.updated_at))
		.filter(Boolean)
	if (!decisionTimeList.length) {
		return '暂无'
	}
	return decisionTimeList[decisionTimeList.length - 1]
}

function getGroupCommentText(groupItem = {}) {
	const decisionList = getGroupDecisionList(groupItem)
	const lastComment = [...decisionList].reverse().map(item => String(item?.comment || '').trim()).find(Boolean)
	return lastComment || ''
}

function hasGroupComment(groupItem = {}) {
	return !!getGroupCommentText(groupItem)
}

function getUserAvatar(uid) {
	const userinfo = getCachedUser(uid) || {}
	return userinfo.avatar || userinfo.avatar_url || defaultAvatar
}

function getUserNickname(uid) {
	const safeUid = String(uid || '').trim()
	const userinfo = getCachedUser(safeUid) || {}
	return userinfo.nickname || userinfo.username || safeUid || '未知用户'
}

async function warmDetailUsers() {
	const uidSet = new Set()
	if (messageData.value.sender_uid && String(messageData.value.sender_uid || '').trim() !== 'system') {
		uidSet.add(String(messageData.value.sender_uid).trim())
	}
	if (payloadTargetUid.value) {
		uidSet.add(payloadTargetUid.value)
	}
	if (payloadAddUserUid.value) {
		uidSet.add(payloadAddUserUid.value)
	}
	if (payloadFromUid.value) {
		uidSet.add(payloadFromUid.value)
	}
	approvalGroups.value.forEach(groupItem => {
		getGroupApproverList(groupItem).forEach(approverItem => {
			uidSet.add(approverItem.uid)
		})
	})
	if (payloadAnchorUid.value) {
		uidSet.add(payloadAnchorUid.value)
	}
	await Promise.all(Array.from(uidSet).filter(Boolean).map(uid => getUserinfo(uid)))
	if (payloadOrgId.value) {
		await getOrgInfo(payloadOrgId.value)
	}
}

async function handleAction(action) {
	if (actionLoading.value) return
	actionLoading.value = true
	try {
		const response = await httpRequest('/message_action', {
			message_id: messageId.value,
			action,
			comment: String(actionComment.value || '').trim()
		}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showModal({
				title: '操作失败',
				content: response.message || '处理失败，请稍后重试',
				showCancel: false,
				confirmText: '我知道了'
			})
			return
		}
		// code === 200 但业务执行可能失败（审批全通过后 apply 阶段报错），
		// 此时 execute_success=false，需要展示后端的 execute_message 而非直接 toast "已同意"。
		const responseData = response.data || {}
		if (action === 'approved' && responseData.execute_success === false) {
			const errorContent = String(responseData.execute_message || '审批已记录，但执行实际写入时失败，请稍后重试').trim()
			uni.showModal({
				title: '审批通过但执行失败',
				content: errorContent,
				showCancel: false,
				confirmText: '我知道了'
			})
			actionComment.value = ''
			await loadMessageDetail()
			return
		}
		uni.showToast({ title: action === 'approved' ? '已同意邀请' : '已拒绝邀请', icon: 'success' })
		actionComment.value = ''
		await loadMessageDetail()
		uni.$emit('updateOneMessageStatus', {
			message_id: messageId.value,
			message_status: action,
			executed_status: true,
			executed_at: new Date().toISOString().slice(0, 19).replace('T', ' '),
			approval_groups: messageData.value.approval_groups || [],
			read_uids: messageData.value.read_uids || []
		})
	} finally {
		actionLoading.value = false
	}
}

onLoad(async options => {
	currentUid.value = String(uni.getStorageSync('myUid') || '').trim()
	messageId.value = String(options?.message_id || '').trim()
	if (!messageId.value) {
		loadError.value = '缺少 message_id'
		loading.value = false
		return
	}
	await loadMessageDetail()
})
</script>

<style scoped>
.detail-page {
	padding-bottom: 24rpx;
}

.detail-card,
.status-card {
	margin-bottom: 22rpx;
	padding: 30rpx;
}

.detail-kicker {
	display: block;
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: #a07f57;
	margin-bottom: 10rpx;
}

.detail-title,
.section-title,
.event-box-title {
	display: block;
	font-size: 32rpx;
	font-weight: 700;
	color: #4a2818;
}

.section-title {
	margin-bottom: 14rpx;
}

.sender-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	margin-top: 18rpx;
	margin-bottom: 18rpx;
}

.sender-avatar {
	width: 76rpx;
	height: 76rpx;
	border-radius: 50%;
}

.sender-copy {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.meta-list {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.meta-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
	padding: 14rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.meta-row:last-child {
	border-bottom: none;
	padding-bottom: 0;
}

.meta-label {
	font-size: 22rpx;
	color: #a07f57;
	flex-shrink: 0;
}

.meta-value {
	font-size: 24rpx;
	line-height: 1.6;
	color: #4a2818;
	text-align: right;
}

.sender-name {
	font-size: 28rpx;
	font-weight: 600;
	color: #4a2818;
}

.sender-meta,
.detail-content,
.event-box-time,
.event-box-content,
.approval-group-status,
.approval-user-name,
.approval-user-meta,
.status-text {
	font-size: 24rpx;
	line-height: 1.7;
	color: #7d6a58;
}

.detail-rich-content {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 10rpx;
}

.inline-user-avatar {
	width: 42rpx;
	height: 42rpx;
	border-radius: 50%;
	flex-shrink: 0;
}

.inline-user-name {
	font-weight: 600;
	color: #4a2818;
}

.status-chip {
	display: inline-flex;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
}

.status-chip-pending {
	background: rgba(217, 164, 65, 0.14);
	color: #8a6d3b;
}

.status-chip-approved {
	background: rgba(106, 153, 78, 0.14);
	color: #5c7e43;
}

.status-chip-rejected {
	background: rgba(196, 77, 52, 0.14);
	color: #a63e32;
}

.status-chip-text {
	font-size: 20rpx;
}

.event-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.org-summary-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding-bottom: 18rpx;
	margin-bottom: 18rpx;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.org-summary-avatar {
	width: 84rpx;
	height: 84rpx;
	border-radius: 20rpx;
	background: #eadcc9;
	flex-shrink: 0;
}

.org-summary-copy {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}

.org-summary-name {
	font-size: 28rpx;
	font-weight: 700;
	line-height: 1.4;
	color: #4a2818;
	word-break: break-all;
}

.org-summary-meta,
.action-hint-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: #7d6a58;
	word-break: break-all;
}

.org-relation-preview-grid {
	margin-top: 20rpx;
	display: grid;
	grid-template-columns: minmax(0, 1fr) 56rpx minmax(0, 1fr);
	gap: 14rpx;
	align-items: stretch;
}

.org-relation-person-card {
	padding: 18rpx 14rpx;
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.72);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	min-height: 190rpx;
	box-sizing: border-box;
}

.org-relation-person-card-target {
	border-color: rgba(180, 81, 47, 0.16);
	box-shadow: 0 0 0 4rpx rgba(180, 81, 47, 0.08);
}

.org-relation-person-label {
	font-size: 20rpx;
	line-height: 1.4;
	color: #a07f57;
}

.org-relation-person-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: #eadcc9;
}

.org-relation-person-name {
	font-size: 22rpx;
	line-height: 1.5;
	font-weight: 600;
	text-align: center;
	word-break: break-all;
	color: #4a2818;
}

.org-relation-arrow {
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 32rpx;
	font-weight: 700;
	color: #a07f57;
}

.audit-preview-wrap,
.action-hint-row {
	margin-top: 18rpx;
}

.audit-preview-image {
	width: 220rpx;
	height: 220rpx;
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.7);
}

.relationship-box {
	padding-bottom: 26rpx;
}

.relationship-preview-wrap {
	margin-top: 18rpx;
}

.relationship-stage {
	margin-top: 14rpx;
	padding: 18rpx;
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.7);
	border: 2rpx solid rgba(138, 75, 42, 0.06);
}

.relationship-parent-row,
.relationship-child-row {
	display: flex;
	flex-wrap: wrap;
	gap: 16rpx;
	justify-content: center;
}

.relationship-divider {
	height: 2rpx;
	margin: 18rpx 0;
	background: rgba(138, 75, 42, 0.12);
}

.relationship-member-column {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
	width: 148rpx;
}

.relationship-child-column {
	width: 148rpx;
}

.relationship-member-role {
	font-size: 20rpx;
	color: #a07f57;
}

.relationship-member-card {
	width: 100%;
	padding: 16rpx 12rpx;
	border-radius: 18rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	min-height: 178rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
}

.relationship-member-card-focused {
	position: relative;
	border-color: #b4512f;
	box-shadow: 0 0 0 4rpx rgba(180, 81, 47, 0.12);
}

.relationship-member-focus-badge {
	padding: 4rpx 12rpx;
	border-radius: 999rpx;
	font-size: 18rpx;
	line-height: 1.4;
	color: #fffaf4;
	background: linear-gradient(135deg, #c36a43 0%, #a44a2d 100%);
}


.relationship-member-focus-badge-placeholder {
	opacity: 0;
}

.relationship-member-card-male {
	background: linear-gradient(180deg, rgba(233, 245, 252, 0.98) 0%, rgba(217, 235, 246, 0.98) 100%);
}

.relationship-member-card-female {
	background: linear-gradient(180deg, rgba(252, 235, 244, 0.98) 0%, rgba(246, 221, 234, 0.98) 100%);
}

.relationship-member-card-unknown {
	background: linear-gradient(180deg, rgba(243, 241, 236, 0.98) 0%, rgba(233, 228, 220, 0.98) 100%);
}

.relationship-member-avatar {
	width: 68rpx;
	height: 68rpx;
	border-radius: 50%;
	background: #eadcc9;
}

.relationship-member-name {
	font-size: 20rpx;
	line-height: 1.4;
	text-align: center;
	word-break: break-all;
	color: #4a2818;
}

.payload-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: #6f6255;
	white-space: pre-wrap;
	word-break: break-all;
}

.event-box-time {
	display: block;
	margin-top: 8rpx;
	margin-bottom: 10rpx;
}

.event-content-title {
	display: block;
	margin-bottom: 14rpx;
	font-size: 22rpx;
	font-weight: 700;
	letter-spacing: 2rpx;
	color: #8a6d3b;
}

.event-media-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
	margin-top: 16rpx;
}

.event-media-image {
	width: 180rpx;
	height: 180rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.5);
}

.approval-group-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.approval-group-card {
	padding: 22rpx;
	border-radius: 22rpx;
	background: linear-gradient(180deg, rgba(255, 251, 245, 0.96) 0%, rgba(249, 242, 232, 0.96) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-shadow: 0 12rpx 32rpx rgba(95, 46, 24, 0.06);
}

.approval-group-body {
	display: grid;
	grid-template-columns: minmax(0, 1fr) 220rpx;
	align-items: stretch;
	gap: 18rpx;
}

.approval-group-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-wrap: wrap;
	gap: 12rpx;
	margin-bottom: 14rpx;
}

.approval-group-title-row {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10rpx;
}

.approval-group-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #4a2818;
}

.approval-mode-chip {
	padding: 4rpx 12rpx;
	border-radius: 999rpx;
	font-size: 18rpx;
	line-height: 1.4;
	color: #8a6d3b;
	background: rgba(217, 164, 65, 0.14);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
}

.approval-group-status {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
	line-height: 1.4;
	color: #8a6d3b;
	background: rgba(217, 164, 65, 0.14);
}

.approval-user-panel {
	display: flex;
	flex-direction: column;
	justify-content: center;
	padding: 16rpx;
	border-radius: 18rpx;
	min-width: 0;
}

.approval-panel-label {
	display: block;
	margin-bottom: 12rpx;
	font-size: 20rpx;
	letter-spacing: 2rpx;
	color: #a07f57;
}

.approval-user-scroll {
	white-space: nowrap;
	width: 100%;
}

.approval-user-list {
	display: inline-flex;
	align-items: flex-start;
	gap: 16rpx;
	padding-bottom: 2rpx;
}

.approval-user-item {
	display: inline-flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
	width: 112rpx;
}

.approval-user-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	border: 4rpx solid rgba(138, 109, 59, 0.16);
	background: #ede2d2;
	box-shadow: 0 8rpx 18rpx rgba(95, 46, 24, 0.08);
}

.approval-user-avatar-approved {
	border-color: #5c7e43;
	box-shadow: 0 0 0 6rpx rgba(92, 126, 67, 0.12);
}

.approval-user-avatar-rejected {
	border-color: #a63e32;
	box-shadow: 0 0 0 6rpx rgba(166, 62, 50, 0.1);
}

.approval-user-avatar-pending {
	border-color: #d1c0aa;
}

.approval-user-name {
	font-size: 20rpx;
	line-height: 1.4;
	text-align: center;
	word-break: break-all;
	color: #4a2818;
}

.approval-group-meta-row {
	display: flex;
	flex-direction: column;
	justify-content: center;
	gap: 10rpx;
	padding: 16rpx;
	border-radius: 18rpx;
}

.approval-group-meta-item {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.approval-group-meta-label {
	font-size: 20rpx;
	color: #a07f57;
}

.approval-group-meta-value {
	font-size: 22rpx;
	line-height: 1.5;
	color: #4a2818;
	word-break: break-all;
}

.approval-group-comment-box {
	margin-top: 14rpx;
	padding-top: 14rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.08);
}

.approval-group-comment-label {
	display: block;
	margin-bottom: 8rpx;
	font-size: 20rpx;
	color: #a07f57;
}

.approval-group-comment-text {
	display: block;
	font-size: 22rpx;
	line-height: 1.6;
	color: #4a2818;
	word-break: break-all;
}

.approval-empty-box {
	padding: 8rpx 0 4rpx;
}

.action-row {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 16rpx;
}

.action-comment-input {
	grid-column: 1 / span 2;
	height: 84rpx;
	padding: 0 24rpx;
	border-radius: 18rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	font-size: 24rpx;
	color: #4a2818;
}

.action-btn {
	width: 100%;
	margin: 0;
}
</style>
