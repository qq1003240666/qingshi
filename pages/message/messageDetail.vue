<template>
	<view class="qs-page detail-page">
		<view v-if="loading" class="qs-panel status-card">
			<text class="status-text">正在加载消息详情...</text>
		</view>

		<view v-else-if="loadError" class="qs-panel status-card">
			<text class="status-text">{{ loadError }}</text>
		</view>

		<template v-else>
			<!-- 固定头部：标题、发送人、发送时间、消息状态、消息类型 -->
			<view class="qs-panel detail-card letter-head">
				<view class="vus-flex-between">
					<text class="detail-kicker">{{ needsApproval ? '审批消息' : '通知' }}</text>
					<view class="status-chip" :class="`status-chip-${statusType}`">
						<text class="status-chip-text">{{ statusText }}</text>
					</view>
				</view>
				<text class="detail-title">{{ messageTitleText }}</text>
				<view class="sender-row">
					<image class="sender-avatar" :src="senderAvatar" mode="aspectFill"></image>
					<view class="sender-copy">
						<text class="sender-name">{{ senderName }}</text>
						<text class="sender-meta">{{ displayCreateTime }}</text>
					</view>
				</view>
			</view>


			<!-- 消息内容：按 message_type 渲染对应组件（小程序不支持 <component :is>，使用 v-if 分支） -->
			<view class="qs-panel detail-card">
				<text class="section-title">消息内容</text>
				<EventInviteContent v-if="messageType === 'event_participant_invite'" :message-data="messageData" />
				<FamilyMemberContent v-else-if="messageType === 'add_family_member' || messageType === 'del_family_member'" :message-data="messageData" />
				<OrgJoinContent v-else-if="messageType === 'add_org_member_invite' || messageType === 'add_org_member_apply'" :message-data="messageData" />
				<OrgRelationContent v-else-if="messageType === 'add_org_member' || messageType === 'del_org_member'" :message-data="messageData" />
				<AuditRejectContent v-else-if="messageType === 'system_content_audit_reject'" :message-data="messageData" />
				<StorageRechargeContent v-else-if="messageType === 'system_storage_quota_recharge_success'" :message-data="messageData" />
				<StorageSyncContent v-else-if="messageType === 'system_storage_sync'" :message-data="messageData" />
				<HomepageRechargeContent v-else-if="messageType === 'homepage_recharge_success'" :message-data="messageData" />
				<HomepageAuditContent v-else-if="messageType === 'homepage_audit_pass' || messageType === 'homepage_audit_reject' || messageType === 'homepage_audit_failed' || messageType === 'homepage_release_pass' || messageType === 'homepage_release_reject' || messageType === 'homepage_release_failed'" :message-data="messageData" />
				<InviteQuotaRewardContent v-else-if="messageType === 'system_invite_quota_reward'" :message-data="messageData" />
				<FamilyMemberAddedContent v-else-if="messageType === 'qrcode_family_member_added_notify'" :message-data="messageData" />
				<GenericMessageContent v-else :message-data="messageData" />
			</view>

			<!-- 审批状态：仅 needsApproval=true 时显示 -->
			<view v-if="needsApproval" class="qs-panel detail-card">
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

			<!-- 重组家庭提示：被邀请人管理员组审批时展示 -->
			<view v-if="showNewChildFamilyWarning" class="new-child-family-warning">
				<text class="warning-icon">!</text>
				<text class="warning-text">对方已有子家庭，同意后将新建一个子家庭，不影响其原有家庭关系。</text>
			</view>

			<!-- 操作按钮：仅需审批且当前用户为未决策审批人时显示 -->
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
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { getCachedUser, getUserinfo, getUserinfos } from '@/utils/userCache'
import { getCachedOrgInfo, getOrgInfo } from '@/utils/orgCache'
import { setUnreadMessageCount, unreadMessageCount } from '@/utils/messageUnread'
import {
	MESSAGE_TYPE_CONFIG,
	getMessageTitle,
	getMessageStatusText,
	getMessageStatusType,
	getSenderName,
	getSenderAvatar
} from './composables/useMessageTypes'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

// 消息内容组件（按 message_type 拆分，放在 pages/message/components 下）
import EventInviteContent from './components/EventInviteContent.vue'
import FamilyMemberContent from './components/FamilyMemberContent.vue'
import OrgJoinContent from './components/OrgJoinContent.vue'
import OrgRelationContent from './components/OrgRelationContent.vue'
import AuditRejectContent from './components/AuditRejectContent.vue'
import StorageRechargeContent from './components/StorageRechargeContent.vue'
import StorageSyncContent from './components/StorageSyncContent.vue'
import HomepageRechargeContent from './components/HomepageRechargeContent.vue'
import HomepageAuditContent from './components/HomepageAuditContent.vue'
import InviteQuotaRewardContent from './components/InviteQuotaRewardContent.vue'
import FamilyMemberAddedContent from './components/FamilyMemberAddedContent.vue'
import GenericMessageContent from './components/GenericMessageContent.vue'

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(true)
const loadError = ref('')
const actionLoading = ref(false)
const actionComment = ref('')
const messageId = ref('')
const currentUid = ref('')
const messageData = ref({})

const approvalGroups = computed(() => Array.isArray(messageData.value.approval_groups) ? messageData.value.approval_groups : [])
const messageType = computed(() => String(messageData.value.message_type || '').trim())
const needsApproval = computed(() => {
	const type = String(messageData.value.message_type || '').trim()
	return !!MESSAGE_TYPE_CONFIG[type]?.needsApproval
})

const senderUser = computed(() => getCachedUser(messageData.value.sender_uid) || {})
const senderAvatar = computed(() => getSenderAvatar(messageData.value))
const senderName = computed(() => getSenderName(messageData.value))
const displayCreateTime = computed(() => formatDecisionTime(messageData.value.created_at || messageData.value.carete_at) || '暂无时间')
const statusText = computed(() => getMessageStatusText(messageData.value))
const statusType = computed(() => getMessageStatusType(messageData.value))
const messageTypeLabel = computed(() => getMessageTitle(messageData.value))
const messageTitleText = computed(() => messageTypeLabel.value)

// 是否可操作：需审批 + 未执行 + 当前用户是某组未决策审批人
const canAction = computed(() => {
	if (!needsApproval.value) return false
	if (!currentUid.value) return false
	// executed_status 兼容 bool / 字符串 / 数字
	const rawExecuted = messageData.value.executed_status
	const isExecuted = rawExecuted === true
		|| rawExecuted === 1
		|| String(rawExecuted).toLowerCase() === 'true'
		|| String(rawExecuted).toLowerCase() === 'yes'
	if (isExecuted) return false
	return approvalGroups.value.some(groupItem => {
		if (!getGroupApproverList(groupItem).some(item => item.uid === currentUid.value)) return false
		return !getApproverDecision(groupItem, currentUid.value)
	})
})

// 重组家庭提示：当前用户属于"被邀请人管理员"组且本次同意将新建子家庭时展示
const showNewChildFamilyWarning = computed(() => {
	if (!currentUid.value) return false
	const payload = messageData.value.payload || {}
	if (!payload.will_create_new_child_family) return false
	return approvalGroups.value.some(groupItem => {
		if (String(groupItem.group_name || '').trim() !== '被邀请人管理员') return false
		return getGroupApproverList(groupItem).some(item => item.uid === currentUid.value)
	})
})

async function loadMessageDetail() {
	loading.value = true
	loadError.value = ''
	const cachedMessage = uni.getStorageSync('currentMessageItem')
	if (cachedMessage && String(cachedMessage.message_id || '').trim() === messageId.value) {
		messageData.value = cachedMessage
	}
	const response = await httpRequest('/message/get_message_detail', { message_id: messageId.value }, { showErrorToast: false })
	if (response.code !== 200) {
		loadError.value = response.message || '加载消息失败'
		loading.value = false
		return
	}
	messageData.value = response.message_data || response.data?.message_data || {}
	if (!isMessageReadByCurrentUser(messageData.value)) {
		const readResponse = await httpRequest('/message/read_message', { message_id: messageId.value }, { showErrorToast: false })
		if (readResponse.code === 200) {
			messageData.value = readResponse.message_data || readResponse.data?.message_data || messageData.value
			setUnreadMessageCount(Math.max(0, Number(unreadMessageCount.value || 0) - 1))
		}
	}
	await warmDetailUsers()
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
		success: '已完成', error: '异常', approval: '审批中',
		approved: '已审批', rejected: '已拒绝', refuse: '已拒绝', pending: '待处理'
	}
	return statusMap[String(rawStatus || 'approval')] || '审批中'
}

function getApprovalModeText(modeValue) {
	const modeMap = { any_one: '任一人审批', all: '全员审批' }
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

function getGroupActionTimeText(groupItem = {}) {
	const decisionTimeList = getGroupDecisionList(groupItem)
		.map(item => formatDecisionTime(item?.action_at || item?.executed_at || item?.updated_at))
		.filter(Boolean)
	if (!decisionTimeList.length) return '暂无'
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
	const senderUid = String(messageData.value.sender_uid || '').trim()
	if (senderUid && senderUid !== 'system') uidSet.add(senderUid)
	const payload = messageData.value.payload || {}
	console.log('[warmDetailUsers] payload=', payload)
	console.log('[warmDetailUsers] of_uid=', payload.of_uid, 'target_uid=', payload.target_uid, 'from_uid=', payload.from_uid)
	;['target_uid', 'from_uid', 'of_uid', 'add_user_uid', 'delete_uid', 'del_user_uid', 'anchor_uid', 'operator_uid'].forEach(key => {
		const v = String(payload[key] || '').trim()
		if (v) uidSet.add(v)
	})
	approvalGroups.value.forEach(groupItem => {
		getGroupApproverList(groupItem).forEach(approverItem => uidSet.add(approverItem.uid))
	})
	const uids = Array.from(uidSet).filter(Boolean)
	console.log('[warmDetailUsers] 最终要请求的 uids=', uids)
	if (uids.length) {
		try {
			const result = await getUserinfos(uids)
			console.log('[warmDetailUsers] getUserinfos 返回 keys=', Object.keys(result || {}))
		} catch (err) {
			console.warn('[warmDetailUsers] getUserinfos 失败，降级逐个', err?.message || err)
			await Promise.all(uids.map(uid => getUserinfo(uid).catch(() => ({}))))
		}
	}
	const orgId = String(payload.org_id || '').trim()
	if (orgId) await getOrgInfo(orgId)
}

async function handleAction(action) {
	if (actionLoading.value) return
	actionLoading.value = true
	try {
		const response = await httpRequest('/message/message_action', {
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
	currentUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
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

.letter-head {
	background: linear-gradient(120deg, #fffaf1, #f4e6d2);
	border-top: 6rpx double #c7ad81;
}
.detail-kicker, .section-title {
	border-left: 5rpx solid #99452e;
	padding-left: 14rpx;
}
.detail-kicker {
	font-size: 24rpx;
	color: var(--vus-primary-dark);
}
.detail-card .detail-title {
	margin-top: 20rpx;
	font: 700 39rpx/1.45 "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
}

.detail-title,
.section-title {
	display: block;
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.section-title {
	margin-bottom: 14rpx;
}

.sender-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	margin-top: 18rpx;
	padding-top: 20rpx;
	border-top: 1rpx solid var(--vus-hairline);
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

.sender-copy { min-width: 0; }
.sender-name {
	overflow-wrap: anywhere;
	font-size: 28rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}

.sender-meta,
.status-text {
	font-size: 24rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.status-chip {
	display: inline-flex;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
}

.status-chip-pending {
	background: rgba(217, 164, 65, 0.14);
	color: var(--vus-primary);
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
	font-size: 23rpx;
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
	color: var(--vus-text-title);
}

.approval-mode-chip {
	padding: 4rpx 12rpx;
	border-radius: 999rpx;
	font-size: 18rpx;
	line-height: 1.4;
	color: var(--vus-primary);
	background: rgba(217, 164, 65, 0.14);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
}

.approval-group-status {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
	line-height: 1.4;
	color: var(--vus-primary);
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
	color: var(--vus-primary);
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
	color: var(--vus-text-title);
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
	color: var(--vus-primary);
}

.approval-group-meta-value {
	font-size: 22rpx;
	line-height: 1.5;
	color: var(--vus-text-title);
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
	color: var(--vus-primary);
}

.approval-group-comment-text {
	display: block;
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-title);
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
	color: var(--vus-text-title);
}

.action-btn {
	width: 100%;
	margin: 0;
}

.new-child-family-warning {
	display: flex;
	align-items: flex-start;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(184, 129, 78, 0.12);
	border: 2rpx solid rgba(184, 129, 78, 0.25);
	margin-bottom: 16rpx;
}

.warning-icon {
	width: 36rpx;
	height: 36rpx;
	line-height: 36rpx;
	text-align: center;
	border-radius: 50%;
	background: rgba(184, 129, 78, 0.5);
	color: var(--vus-text-inverse);
	font-size: 26rpx;
	font-weight: 700;
	flex-shrink: 0;
}

.warning-text {
	flex: 1;
	font-size: 24rpx;
	color: #6d4020;
	line-height: 1.5;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.detail-page {
		width: 100%;
		max-width: 760px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
		font-size: 17px;
	}

	.detail-card,
	.status-card {
		margin-bottom: 14px;
		padding: 20px 24px;
		border-radius: 16px;
	}



	.approval-group-card {
		padding: 16px;
		border-radius: 14px;
	}

	.action-comment-input {
		height: 44px;
	}

	.action-btn {
		height: 48px;
		border-radius: 12px;
	}
}
/* #endif */
@media screen and (max-width: 375px) {
	.approval-group-body { grid-template-columns: minmax(0, 1fr); }
}

.action-comment-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.action-comment-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.approval-group-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.action-comment-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.approval-group-card { border-radius: 14px; padding: 14px; }
}
</style>
