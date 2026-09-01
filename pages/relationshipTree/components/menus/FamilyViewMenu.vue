<template>
	<view class="menu-buttons-group family-group">
		<view v-if="familySnapshotLoading" class="family-loading-box">
			<text class="placeholder-title">正在加载家庭关系...</text>
		</view>
		<template v-else>
			<!-- 父家庭 -->
			<view class="family-section">
				<view class="family-section-header">
					<text class="section-title">父家庭</text>
				</view>
				<view class="member-row two-row">
					<view class="family-member">
						<template v-if="parentFamilyFatherUid">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(parentFamilyFatherUid)" mode="aspectFill"></image>
								<text v-if="canManage && !isCurrentSelected(parentFamilyFatherUid)" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'parent', relationship: 'man', uid: parentFamilyFatherUid, familyId: parentFamilyId })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(parentFamilyFatherUid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'parent', relationship: 'man', familyId: parentFamilyId })">+</view>
							<text class="family-member-name">添加父亲</text>
						</template>
					</view>
					<view class="family-member">
						<template v-if="parentFamilyMotherUid">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(parentFamilyMotherUid)" mode="aspectFill"></image>
								<text v-if="canManage && !isCurrentSelected(parentFamilyMotherUid)" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'parent', relationship: 'woman', uid: parentFamilyMotherUid, familyId: parentFamilyId })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(parentFamilyMotherUid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'parent', relationship: 'woman', familyId: parentFamilyId })">+</view>
							<text class="family-member-name">添加母亲</text>
						</template>
					</view>
				</view>
				<view class="child-row-scroll">
					<view class="member-row child-row">
						<view v-for="memberUid in parentChildDisplayList" :key="memberUid" class="family-member small-member">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(memberUid)" mode="aspectFill"></image>
								<text v-if="canManage && !isCurrentSelected(memberUid)" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'parent', relationship: 'child', uid: memberUid, familyId: parentFamilyId })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(memberUid) }}</text>
						</view>
						<view v-if="canManage" class="family-member small-member add-member-card" @click.stop="$emit('open-add-menu', { familyType: 'parent', relationship: 'child', familyId: parentFamilyId })">
							<view class="add-avatar">+</view>
							<text class="family-member-name">添加兄弟姐妹</text>
						</view>
					</view>
				</view>
			</view>

			<!-- 已有子家庭 -->
			<view v-for="childFamily in normalizedChildFamilyData" :key="childFamily.layer_id" class="family-section">
				<view class="family-section-header">
					<text class="section-title">子家庭</text>
				</view>
				<view class="member-row two-row">
					<view class="family-member">
						<template v-if="childFamily.man_uid">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(childFamily.man_uid)" mode="aspectFill"></image>
								<text v-if="canManage && !isCurrentSelected(childFamily.man_uid)" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'child', relationship: 'man', uid: childFamily.man_uid, familyId: childFamily.layer_id })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(childFamily.man_uid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'man', familyId: childFamily.layer_id })">+</view>
							<text class="family-member-name">添加丈夫</text>
						</template>
					</view>
					<view class="family-member">
						<template v-if="childFamily.woman_uid">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(childFamily.woman_uid)" mode="aspectFill"></image>
								<text v-if="canManage && !isCurrentSelected(childFamily.woman_uid)" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'child', relationship: 'woman', uid: childFamily.woman_uid, familyId: childFamily.layer_id })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(childFamily.woman_uid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'woman', familyId: childFamily.layer_id })">+</view>
							<text class="family-member-name">添加妻子</text>
						</template>
					</view>
				</view>
				<view class="child-row-scroll">
					<view class="member-row child-row">
						<view v-for="memberUid in childFamily.child_uids" :key="memberUid" class="family-member small-member">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(memberUid)" mode="aspectFill"></image>
								<text v-if="canManage" class="member-close" @click.stop="$emit('delete-family-member', { familyType: 'child', relationship: 'child', uid: memberUid, familyId: childFamily.layer_id })">×</text>
							</view>
							<text class="family-member-name">{{ getMemberName(memberUid) }}</text>
						</view>
						<view v-if="canManage" class="family-member small-member add-member-card" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'child', familyId: childFamily.layer_id })">
							<view class="add-avatar">+</view>
							<text class="family-member-name">添加子女</text>
						</view>
					</view>
				</view>
			</view>

			<!-- 新子家庭（用户可重组新家庭） -->
			<view class="family-section new-family-section">
				<view class="family-section-header">
					<text class="section-title">新子家庭</text>
				</view>
				<view class="member-row two-row">
					<view class="family-member">
						<template v-if="showCurrentUserAsFather">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(currentUid)" mode="aspectFill"></image>
							</view>
							<text class="family-member-name">{{ getMemberName(currentUid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'man', familyId: 'new_child_family' })">+</view>
							<text class="family-member-name">添加丈夫</text>
						</template>
					</view>
					<view class="family-member">
						<template v-if="showCurrentUserAsMother">
							<view class="member-avatar-wrap">
								<image class="family-member-avatar" :src="getMemberAvatar(currentUid)" mode="aspectFill"></image>
							</view>
							<text class="family-member-name">{{ getMemberName(currentUid) }}</text>
						</template>
						<template v-else>
							<view class="add-avatar" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'woman', familyId: 'new_child_family' })">+</view>
							<text class="family-member-name">添加妻子</text>
						</template>
					</view>
				</view>
				<view class="child-row-scroll">
					<view class="member-row child-row">
						<view v-if="canManage" class="family-member small-member add-member-card" @click.stop="$emit('open-add-menu', { familyType: 'child', relationship: 'child', familyId: 'new_child_family' })">
							<view class="add-avatar">+</view>
							<text class="family-member-name">添加子女</text>
						</view>
					</view>
				</view>
			</view>

			<!-- 关系说明 -->
			<view class="family-tip-box">
				<text class="family-tip-title">关系说明</text>
				<text class="family-tip-desc">1. 父家庭表示当前用户作为子女所在的家庭。</text>
				<text class="family-tip-desc">2. 子家庭表示该用户作为丈夫或者妻子，和他人组成的家庭。</text>
				<text class="family-tip-desc">3. 新子家庭表示该用户可能不止一段婚姻，可与他人重组新的家庭。</text>
				<text class="family-tip-desc">4. 你可以基于当前选中用户发起添加或删除成员申请；发起后通常需要当前家庭中的父、母以及被添加人审批后才会生效，临时用户作为被添加人时无需其本人审批。</text>
				<text class="family-tip-desc">5. 审批消息可在消息页面中查看。</text>
			</view>
		</template>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	currentUid: { type: String, default: '' },
	userinfo: { type: Object, default: () => ({}) },
	familySnapshotLoading: { type: Boolean, default: false },
	parentFamilyData: { type: Object, default: () => ({}) },
	childFamilyData: { type: Array, default: () => [] },
	getUserinfo: { type: Function, default: null },
})

defineEmits(['open-add-menu', 'delete-family-member'])

const canManage = computed(() => Boolean(props.userinfo?.manage))
const selectedGenderIndex = computed(() => Number(props.userinfo?.gender_index ?? props.userinfo?.gender ?? 3))
const showCurrentUserAsFather = computed(() => selectedGenderIndex.value === 1)
const showCurrentUserAsMother = computed(() => selectedGenderIndex.value === 2)

const parentFamilyId = computed(() => String(props.parentFamilyData?.layer_id || props.parentFamilyData?.family_id || '').trim())
const parentFamilyFatherUid = computed(() => {
	const parentUidList = Array.isArray(props.parentFamilyData?.parent_uids_list) ? props.parentFamilyData.parent_uids_list : []
	return String(parentUidList[0] || props.parentFamilyData?.man_uid || props.parentFamilyData?.man || '').trim()
})
const parentFamilyMotherUid = computed(() => {
	const parentUidList = Array.isArray(props.parentFamilyData?.parent_uids_list) ? props.parentFamilyData.parent_uids_list : []
	return String(parentUidList[1] || props.parentFamilyData?.woman_uid || props.parentFamilyData?.woman || '').trim()
})
const parentChildUidList = computed(() => {
	if (Array.isArray(props.parentFamilyData?.child_uids_list)) return props.parentFamilyData.child_uids_list
	if (Array.isArray(props.parentFamilyData?.child_uids)) return props.parentFamilyData.child_uids
	if (Array.isArray(props.parentFamilyData?.child)) return props.parentFamilyData.child
	return []
})
const parentChildDisplayList = computed(() => {
	const baseList = Array.isArray(parentChildUidList.value) ? [...parentChildUidList.value] : []
	const currentUid = String(props.currentUid || '').trim()
	if (!parentFamilyId.value && currentUid && !baseList.includes(currentUid)) {
		baseList.unshift(currentUid)
	}
	return baseList.filter(Boolean)
})

const normalizedChildFamilyData = computed(() => {
	return (Array.isArray(props.childFamilyData) ? props.childFamilyData : []).map(item => {
		const parentUidList = Array.isArray(item?.parent_uids_list) ? item.parent_uids_list : []
		return {
			layer_id: String(item?.layer_id || item?.family_id || '').trim(),
			man_uid: String(parentUidList[0] || item?.man_uid || item?.man || '').trim(),
			woman_uid: String(parentUidList[1] || item?.woman_uid || item?.woman || '').trim(),
			child_uids: Array.isArray(item?.child_uids_list) ? item.child_uids_list : (Array.isArray(item?.child_uids) ? item.child_uids : (Array.isArray(item?.child) ? item.child : [])),
		}
	})
})

function getMemberUserinfo(uid) {
	return props.getUserinfo ? (props.getUserinfo(uid) || {}) : {}
}

function getMemberName(uid) {
	const user = getMemberUserinfo(uid)
	return user.nickname || user.username || String(uid || '').trim() || '未知成员'
}

function getMemberAvatar(uid) {
	const user = getMemberUserinfo(uid)
	return user.avatar_display_url || user.avatar || user.avatar_url || '/static/navigationbar/profile.png'
}

function isCurrentSelected(uid) {
	return String(uid || '').trim() === String(props.currentUid || '').trim()
}
</script>

<style scoped>
.menu-buttons-group {
	margin-top: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.family-group {
	gap: 16rpx;
}

.family-loading-box,
.family-section {
	padding: 18rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.05);
	border: 2rpx solid rgba(138, 109, 59, 0.06);
}

.family-tip-box {
	padding: 18rpx 20rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.05);
	border: 2rpx dashed rgba(138, 109, 59, 0.12);
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.family-tip-title {
	font-size: 22rpx;
	font-weight: 700;
	color: #724929;
}

.family-tip-desc {
	font-size: 20rpx;
	line-height: 1.7;
	color: #8e745d;
}

.family-section-header {
	margin-bottom: 14rpx;
}

.section-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #6f4528;
}

.member-row {
	display: flex;
	gap: 16rpx;
	align-items: flex-start;
	flex-wrap: wrap;
}

.two-row {
	justify-content: flex-start;
}

.child-row-scroll {
	overflow-x: auto;
	overflow-y: visible;
	margin-top: 16rpx;
	padding: 0 0 8rpx;
	scrollbar-width: none;
	-ms-overflow-style: none;
}

.child-row-scroll::-webkit-scrollbar {
	display: none;
	width: 0;
	height: 0;
}

.child-row {
	flex-wrap: nowrap;
	justify-content: flex-start;
}

.family-member {
	width: 130rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
	flex-shrink: 0;
}

.small-member {
	width: 112rpx;
}

.family-member-avatar {
	width: 68rpx;
	height: 68rpx;
	border-radius: 50%;
	background: #eadcc9;
}

.member-avatar-wrap {
	position: relative;
}

.member-close {
	position: absolute;
	right: -8rpx;
	top: -8rpx;
	width: 30rpx;
	height: 30rpx;
	border-radius: 50%;
	background: #bf4337;
	color: #fff;
	font-size: 22rpx;
	line-height: 30rpx;
	text-align: center;
}

.add-avatar {
	width: 68rpx;
	height: 68rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.09);
	border: 2rpx dashed rgba(138, 109, 59, 0.26);
	font-size: 34rpx;
	font-weight: 700;
	color: #8a4b2a;
}

.add-member-card {
	justify-content: center;
}

.family-member-name {
	font-size: 20rpx;
	line-height: 1.4;
	text-align: center;
	color: #5f3621;
	word-break: break-all;
}

.new-family-section {
	border-style: dashed;
}

.placeholder-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #5f3621;
}
</style>
