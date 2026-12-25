<template>
	<view>
		<view class="detail-content detail-rich-content">
			<image class="inline-user-avatar" :src="senderAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ senderName }}</text>
			<text>{{ isDelete ? '发起了一条删除家庭成员申请，准备将' : '发起了一条添加家庭成员申请，准备将' }}</text>
			<image class="inline-user-avatar" :src="targetMemberAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ targetMemberName }}</text>
			<text>{{ isDelete ? '从' : `以${relationshipText}身份加入` }}</text>
			<image class="inline-user-avatar" :src="fromUserAvatar" mode="aspectFill"></image>
			<text class="inline-user-name">{{ fromUserName }}</text>
			<text>的{{ familyTypeLabel }}{{ isDelete ? '中移除' : '' }}。</text>
		</view>
		<view class="payload-box relationship-box">
			<view class="meta-row">
				<text class="meta-label">关系类型</text>
				<text class="meta-value">{{ relationshipText }}</text>
			</view>
			<view class="meta-row">
				<text class="meta-label">家庭类型</text>
				<text class="meta-value">{{ familyTypeLabel }}</text>
			</view>
			<view class="relationship-preview-wrap">
				<text class="event-content-title">家庭关系预览</text>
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
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import RelationGraph from '@/components/relation-graph/RelationGraph.vue'
import { buildLayerPreviewData } from '@/components/relation-graph/layerPreviewBuilder'
import { getCachedUser, getUserinfo } from '@/utils/userCache'

const DEFAULT_AVATAR = '/static/navigationbar/profile.png'
const SYSTEM_AVATAR = '/static/base/史.png'

const props = defineProps({
	messageData: { type: Object, default: () => ({}) }
})

const messageType = computed(() => String(props.messageData.message_type || '').trim())
const isDelete = computed(() => messageType.value === 'del_family_member')

const senderUser = computed(() => getCachedUser(props.messageData.sender_uid) || {})
const senderAvatar = computed(() => String(props.messageData.sender_uid || '') === 'system' ? SYSTEM_AVATAR : (senderUser.value.avatar || DEFAULT_AVATAR))
const senderName = computed(() => String(props.messageData.sender_uid || '') === 'system' ? '管理员' : (senderUser.value.nickname || String(props.messageData.sender_uid || '未知用户')))

const payload = computed(() => props.messageData.payload || {})
const fromUid = computed(() => String(payload.value.from_uid || '').trim())
const fromUser = computed(() => getCachedUser(fromUid.value) || {})
const fromUserName = computed(() => fromUser.value.nickname || fromUser.value.username || fromUid.value || '未知用户')
const fromUserAvatar = computed(() => fromUser.value.avatar || fromUser.value.avatar_url || DEFAULT_AVATAR)
const fromUserGender = computed(() => Number(fromUser.value.gender_index ?? fromUser.value.gender ?? 3))

const familyType = computed(() => String(payload.value.family_type || payload.value.from_family_type || 'child').trim())
const familyTypeLabel = computed(() => familyType.value === 'parent' ? '父家庭' : '子家庭')

const relationshipValue = computed(() => String(payload.value.add_role || payload.value.relationship || payload.value.family_relationship || payload.value.relation || '').trim())
const relationshipText = computed(() => {
	const relationMap = {
		man: familyType.value === 'parent' ? '父亲' : '丈夫',
		woman: familyType.value === 'parent' ? '母亲' : '妻子',
		child: familyType.value === 'parent' ? '兄弟姐妹' : '子女'
	}
	return relationMap[relationshipValue.value] || '未提供'
})

// 目标成员
const targetUid = computed(() => String(payload.value.add_user_uid || payload.value.target_uid || payload.value.del_user_uid || payload.value.delete_uid || '').trim())
const targetMemberData = computed(() => {
	const p = payload.value
	const td = p.tmp_user_data || p.add_tmp_user_data || p.del_user_data || {}
	const tdName = td.username || td.nickname
	if (tdName) {
		return { nickname: tdName, username: tdName, avatar: td.avatar || td.avatar_url, gender_index: td.gender_index ?? td.gender ?? 0 }
	}
	return enrichUid(targetUid.value) || {}
})
const targetMemberAvatar = computed(() => targetMemberData.value.avatar || DEFAULT_AVATAR)
const targetMemberName = computed(() => targetMemberData.value.nickname || targetMemberData.value.username || '待添加成员')

const sourceFamilyData = computed(() => payload.value.source_family_data || {})

// 富化 uid 为用户数据对象
function enrichUid(uid) {
	if (!uid) return null
	const safeUid = String(uid).trim()
	const cached = getCachedUser(safeUid) || {}
	return {
		uid: safeUid,
		nickname: cached.nickname,
		username: cached.username,
		avatar: cached.avatar || cached.avatar_url,
		gender_index: cached.gender_index ?? cached.gender ?? 0
	}
}

// 同步读取缓存，未缓存则异步拉取（与 useCard / FamilyInvitePreviewPopup 一致）
function getMemberUserinfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid || safeUid.startsWith('_blank_') || safeUid.startsWith('_unfilled_') || safeUid.startsWith('_me_')) return {}
	// 拦截：target_uid 是虚拟用户时，优先从 payload 富化的预设信息取（后端 enrich_family_member_payload 已富化）
	if (safeUid === targetUid.value) {
		const td = payload.value.tmp_user_data || payload.value.add_tmp_user_data || payload.value.del_user_data || {}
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

// 统一构造 RelationGraph 所需的 relationData（与邀请预览共用单层构建器，message 风格）
const relationData = computed(() => {
	const source = sourceFamilyData.value || {}
	const fType = familyType.value
	const relationship = relationshipValue.value
	const markTagText = isDelete.value ? '待删除' : '待添加'

	// 目标成员槽位映射：父家庭视角 man→father / woman→mother；子家庭视角 man/woman→spouse；child→child
	const slotMap = fType === 'parent'
		? { man: 'father', woman: 'mother', child: 'child' }
		: { man: 'spouse', woman: 'spouse', child: 'child' }

	return buildLayerPreviewData({
		mode: 'blood',
		view: fType === 'parent' ? 'parent' : 'child',
		layer: source,
		centerUid: fromUid.value,
		centerGender: fromUserGender.value,
		centerMarkBorder: true,
		target: targetUid.value
			? { uid: targetUid.value, slot: slotMap[relationship] || 'child', markTag: markTagText, action: isDelete.value ? 'remove' : 'add' }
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
.relationship-box {
	padding-bottom: 26rpx;
}
.meta-row {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 20rpx;
	padding: 14rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}
.meta-row:last-of-type {
	border-bottom: none;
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
</style>
