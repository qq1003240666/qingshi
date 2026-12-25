<template>
	<view>
		<view class="detail-content detail-rich-content">
			<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ senderName }}</text>
			<text>{{ isAdd ? '发起了一条组织关系添加申请，准备将' : '发起了一条组织关系删除申请，准备将' }}</text>
			<image class="inline-user-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ targetMemberName }}</text>
			<text>{{ isAdd ? orgRelationActionText : '从组织关系中移除' }}</text>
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
			<view v-if="isAdd" class="meta-row">
				<text class="meta-label">添加区域</text>
				<text class="meta-value">{{ orgRelationZoneText }}</text>
			</view>
			<view v-if="isAdd" class="meta-row">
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
			<!-- 添加消息：组织关系预览画布（含锚点当前层快照 + 待添加成员） -->
			<view v-if="isAdd" class="relationship-preview-wrap">
				<text class="event-content-title">组织关系预览</text>
				<view class="graph-wrap">
					<RelationGraph
						:relation-data="relationData"
						:canvas-width="620"
						:canvas-height="420"
						:card-width="56"
						:card-height="92"
						:get-userinfo="getMemberUserinfo"
						:draggable="true"
					/>
				</view>
			</view>
			<!-- 删除消息或无层快照时：保留锚点/目标双卡片预览 -->
			<view v-else class="org-relation-preview-grid">
				<view class="org-relation-person-card">
					<text class="org-relation-person-label">锚点成员</text>
					<image class="org-relation-person-avatar" :src="anchorUserAvatar" mode="aspectFill"></image>
					<text class="org-relation-person-name">{{ anchorUserName }}</text>
				</view>
				<view class="org-relation-arrow">{{ isAdd ? '→' : '×' }}</view>
				<view class="org-relation-person-card org-relation-person-card-target">
					<text class="org-relation-person-label">目标成员</text>
					<image class="org-relation-person-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
					<text class="org-relation-person-name">{{ targetMemberName }}</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import RelationGraph from '@/components/relation-graph/RelationGraph.vue'
import { buildLayerPreviewData } from '@/components/relation-graph/layerPreviewBuilder'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { getCachedOrgInfo } from '@/utils/orgCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const messageType = computed(() => String(props.messageData.message_type || '').trim())
const isAdd = computed(() => messageType.value === 'add_org_member')

const senderUser = computed(() => getCachedUser(props.messageData.sender_uid) || {})
const senderAvatar = computed(() => String(props.messageData.sender_uid || '') === 'system' ? SYSTEM_AVATAR : (senderUser.value.avatar || DEFAULT_AVATAR))
const senderName = computed(() => String(props.messageData.sender_uid || '') === 'system' ? '管理员' : (senderUser.value.nickname || String(props.messageData.sender_uid || '未知用户')))

const payload = computed(() => props.messageData.payload || {})
const payloadOrgId = computed(() => String(payload.value.org_id || '').trim())
const payloadLayerId = computed(() => String(payload.value.layer_id || '').trim())
const payloadDeleteRole = computed(() => String(payload.value.role || '').trim())

const orgRelationDirection = computed(() => String(payload.value.direction || '').trim())
const orgRelationZone = computed(() => String(payload.value.relation_zone || '').trim())
const orgRelationSlot = computed(() => String(payload.value.relation_slot || '').trim())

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

// 锚点成员
const anchorUid = computed(() => String(payload.value.anchor_uid || payload.value.from_uid || '').trim())
const anchorUser = computed(() => getCachedUser(anchorUid.value) || {})
const anchorUserName = computed(() => anchorUser.value.nickname || anchorUser.value.username || anchorUid.value || '当前成员')
const anchorUserAvatar = computed(() => anchorUser.value.avatar || anchorUser.value.avatar_url || DEFAULT_AVATAR)

// 目标成员（添加：add_user_uid 或 tmp_user_data；删除：delete_uid）
const targetUid = computed(() => String(payload.value.add_user_uid || payload.value.delete_uid || payload.value.target_uid || '').trim())
const targetMemberData = computed(() => {
	const p = payload.value
	const tmpData = p.tmp_user_data || p.add_tmp_user_data || {}
	const tmpName = tmpData.username || tmpData.nickname
	if (tmpName) {
		return { nickname: tmpName, username: tmpName, avatar: tmpData.avatar || tmpData.avatar_url, gender_index: tmpData.gender_index ?? tmpData.gender ?? 0 }
	}
	const cached = getCachedUser(targetUid.value) || {}
	return { nickname: cached.nickname, username: cached.username, avatar: cached.avatar || cached.avatar_url, gender_index: cached.gender_index ?? cached.gender ?? 0 }
})
const targetMemberAvatar = computed(() => targetMemberData.value.avatar || DEFAULT_AVATAR)
const targetMemberName = computed(() => targetMemberData.value.nickname || targetMemberData.value.username || '待添加成员')

// 锚点当前层快照（后端发送消息时富化）
const sourceOrgData = computed(() => {
	const source = payload.value.source_org_data
	return source && typeof source === 'object' ? source : {}
})
// 旧消息 payload 无快照：按锚点占位构造虚拟层，保证添加消息始终用画布渲染
const effectiveSourceOrgData = computed(() => {
	const source = sourceOrgData.value
	if (Array.isArray(source.parent_uids_list) || Array.isArray(source.child_uids_list)) {
		return source
	}
	const anchor = anchorUid.value
	if (orgRelationZone.value === 'parent') {
		return { layer_id: '', parent_uids_list: [], child_uids_list: anchor ? [anchor] : [] }
	}
	return { layer_id: '', parent_uids_list: anchor ? [anchor] : [], child_uids_list: [] }
})

const cachedOrgProfile = computed(() => getCachedOrgInfo(payloadOrgId.value) || {})
const orgDisplayName = computed(() => String(payload.value.org_name || cachedOrgProfile.value.org_name || payloadOrgId.value || '组织').trim() || '组织')
const orgDisplayAvatar = computed(() => cachedOrgProfile.value.avatar_display_url || cachedOrgProfile.value.avatar || DEFAULT_AVATAR)

// 同步读取缓存，未缓存则异步拉取（与 FamilyMemberContent 一致）
function getMemberUserinfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid || safeUid.startsWith('_blank_') || safeUid.startsWith('_unfilled_') || safeUid.startsWith('_me_')) return {}
	// 虚拟用户优先从 payload 富化的预设信息取
	if (safeUid === targetUid.value) {
		const td = payload.value.tmp_user_data || payload.value.add_tmp_user_data || {}
		if (td.uid || td.nickname || td.username) {
			return {
				uid: safeUid,
				nickname: td.nickname || td.username,
				username: td.username || td.nickname,
				avatar: td.avatar || td.avatar_url,
				avatar_url: td.avatar_url || td.avatar,
				avatar_display_url: td.avatar || td.avatar_url,
				gender: td.gender,
				gender_index: td.gender_index ?? td.gender,
				birthday: td.birthday,
			}
		}
	}
	const cached = getCachedUser(safeUid) || {}
	if (!cached.uid) {
		getUserinfo(safeUid).catch(() => {})
	}
	return cached
}

// 统一构造 RelationGraph 所需的 relationData（与邀请预览共用单层构建器，message 风格，组织模式）
const relationData = computed(() => {
	const source = effectiveSourceOrgData.value

	// 添加上级（zone=parent & slot=parent）：目标占据上级位；其余（同级/下级）：目标加入下级区
	const isAddParentSlot = orgRelationZone.value === 'parent' && orgRelationSlot.value === 'parent'

	return buildLayerPreviewData({
		mode: 'org',
		view: orgRelationZone.value === 'parent' ? 'parent' : 'child',
		layer: source,
		centerUid: anchorUid.value,
		centerMarkBorder: true,
		target: targetUid.value
			? { uid: targetUid.value, slot: isAddParentSlot ? 'parent' : 'child', markTag: '待添加', action: 'add' }
			: null,
	})
})
</script>

<style scoped>
.detail-rich-content {
	min-width: 0;
	overflow-wrap: anywhere;
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 10rpx;
	font-size: 28rpx;
	line-height: 1.7;
	color: var(--vus-text-body);
}
.inline-user-avatar {
	width: 42rpx;
	height: 42rpx;
	border-radius: 50%;
	flex-shrink: 0;
}
.inline-user-name {
	font-weight: 600;
	color: var(--vus-text-title);
}
.payload-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 18rpx;
	background: #faf2e6;
	border: 1rpx solid var(--vus-hairline);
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
	color: var(--vus-text-title);
	word-break: break-all;
}
.org-summary-meta {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
	word-break: break-all;
}
.meta-row {
	display: flex;
	align-items: flex-start;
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
	font-size: 24rpx;
	color: var(--vus-primary);
	flex-shrink: 0;
}
.meta-value {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 26rpx;
	line-height: 1.6;
	color: var(--vus-text-title);
	text-align: right;
}
.relationship-preview-wrap {
	margin-top: 18rpx;
}
.event-content-title {
	display: block;
	margin-bottom: 14rpx;
	font-size: 22rpx;
	font-weight: 700;
	letter-spacing: 2rpx;
	color: var(--vus-primary);
}
.graph-wrap {
	width: 100%;
	height: 500rpx;
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.7);
	border: 2rpx solid rgba(138, 75, 42, 0.06);
	overflow: hidden;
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
	color: var(--vus-primary);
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
	color: var(--vus-text-title);
}
.org-relation-arrow {
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-primary);
}
</style>
