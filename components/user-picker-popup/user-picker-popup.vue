<template>
	<view v-if="visible" class="picker-mask" @click="handleMaskClick">
		<view class="picker-panel" @click.stop>
			<view class="picker-header">
				<text class="picker-title">{{ title || '选择人员' }}</text>
				<uni-icons type="close" size="22" color="#666" @click="handleClose"></uni-icons>
			</view>

			<view class="search-input-wrapper">
				<input
					v-model="keyword"
					class="search-input"
					placeholder="请输入 uid / 手机号 / 昵称"
					confirm-type="search"
					@confirm="handleSearch"
				/>
				<uni-icons type="search" size="20" color="#8a6d3b" @click="handleSearch"></uni-icons>
			</view>

			<view v-if="searchedUser.uid" class="search-result-card">
				<image class="user-avatar" :src="getDisplayAvatar(searchedUser)" mode="aspectFill"></image>
				<view class="user-info">
					<text class="user-name">{{ getDisplayName(searchedUser) }}</text>
					<text class="user-meta">{{ formatUid(searchedUser.uid) }}</text>
				</view>
				<button class="add-btn" :class="{ 'is-disabled': isLocked(searchedUser.uid) || isBlocked(searchedUser.uid) || isSelected(searchedUser.uid) }" @click="toggleUser(searchedUser)" :disabled="isLocked(searchedUser.uid) || isBlocked(searchedUser.uid) || isSelected(searchedUser.uid)">
					{{ isBlocked(searchedUser.uid) || isSelected(searchedUser.uid) ? '已在列表中' : '添加' }}
				</button>
			</view>

			<view class="selected-users-area">
				<text class="list-title">已选择</text>
				<view v-if="selectedUserList.length === 0" class="selected-empty-tip">
					<text class="selected-empty-text">暂无已选用户，从下方列表添加</text>
				</view>
				<scroll-view v-else class="selected-users-scroll" scroll-x show-scrollbar="false">
					<view v-for="userItem in selectedUserList" :key="userItem.uid" class="selected-user-item">
						<image class="selected-avatar" :src="getDisplayAvatar(userItem)" mode="aspectFill"></image>
						<text class="selected-name">{{ getDisplayName(userItem) }}</text>
						<uni-icons v-if="!isLocked(userItem.uid)" type="closeempty" size="16" color="#999" class="remove-icon" @click="removeUser(userItem.uid)"></uni-icons>
					</view>
				</scroll-view>
			</view>

			<view class="user-list-area">
				<text class="list-title">可选用户</text>
				<scroll-view class="user-list-scroll" scroll-y>
					<view v-if="displayUserList.length" class="user-list">
						<view v-for="userItem in displayUserList" :key="userItem.uid" class="user-item">
							<image class="user-avatar" :src="getDisplayAvatar(userItem)" mode="aspectFill"></image>
							<view class="user-info">
								<text class="user-name">{{ getDisplayName(userItem) }}</text>
								<text class="user-meta">{{ formatUid(userItem.uid) }}</text>
							</view>
							<button class="add-btn" :class="{ 'is-disabled': isLocked(userItem.uid) || isBlocked(userItem.uid) || isSelected(userItem.uid) }" @click="toggleUser(userItem)" :disabled="isLocked(userItem.uid) || isBlocked(userItem.uid) || isSelected(userItem.uid)">
								{{ isBlocked(userItem.uid) || isSelected(userItem.uid) ? '已在列表中' : '添加' }}
							</button>
						</view>
					</view>
					<view v-else class="empty-result">
						<text>暂无可选用户</text>
					</view>
				</scroll-view>
			</view>

			<view class="popup-footer">
				<button class="confirm-btn" @click="handleConfirm">确定</button>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { getCachedUser, getCachedUserList, getUserinfoBySelect, searchCachedUsers } from '@/utils/userCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	title: { type: String, default: '选择人员' },
	includeMode: { type: String, default: 'all' },
	singleSelect: { type: Boolean, default: false },
	selectedUids: { type: Array, default: () => [] },
	lockedUids: { type: Array, default: () => [] },
	blockedUids: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:visible', 'confirm'])

const keyword = ref('')
const searchedUser = ref({})
const selectedUidList = ref([])
const defaultAvatar = '/static/navigationbar/profile.png'

function formatUid(uid) {
	const s = String(uid || '').trim()
	if (s.length <= 10) return s
	return s.slice(0, 6) + '...' + s.slice(-4)
}

const lockedUidSet = computed(() => new Set((props.lockedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)))
const blockedUidSet = computed(() => new Set((props.blockedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)))

const selectedUserList = computed(() => selectedUidList.value.map(uid => buildUserCard(getCachedUser(uid) || { uid })).filter(item => item.uid))

const displayUserList = computed(() => {
	const keywordValue = String(keyword.value || '').trim()
	const userList = keywordValue
		? searchCachedUsers(keywordValue, { includeMode: props.includeMode })
		: getCachedUserList().filter(userItem => matchIncludeMode(userItem.uid))
	return userList
		.map(userItem => buildUserCard(userItem))
		.filter(userItem => userItem.uid)
		.sort((a, b) => String(a.uid).localeCompare(String(b.uid)))
})

watch(() => props.visible, visible => {
	if (visible) {
		selectedUidList.value = (props.selectedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)
		keyword.value = ''
		searchedUser.value = {}
	}
}, { immediate: true })

function matchIncludeMode(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return false
	}
	if (props.includeMode === 'formal') {
		return safeUid.startsWith('1')
	}
	if (props.includeMode === 'tmp') {
		return safeUid.startsWith('2')
	}
	return true
}

function buildUserCard(userinfo = {}) {
	const uid = String(userinfo.uid || '').trim()
	if (!uid || !matchIncludeMode(uid)) {
		return {}
	}
	return {
		uid,
		nickname: String(userinfo.nickname || `用户${uid.slice(-6)}`).trim(),
		avatar: String(userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || defaultAvatar).trim(),
		phone: String(userinfo.phone || '').trim()
	}
}

function getDisplayAvatar(userItem) {
	return userItem?.avatar || defaultAvatar
}

function getDisplayName(userItem) {
	return userItem?.nickname || `用户${String(userItem?.uid || '').slice(-6)}`
}

function isLocked(uid) {
	return lockedUidSet.value.has(String(uid || '').trim())
}

function isBlocked(uid) {
	return blockedUidSet.value.has(String(uid || '').trim())
}

function isSelected(uid) {
	return selectedUidList.value.includes(String(uid || '').trim())
}

async function handleSearch() {
	const safeKeyword = String(keyword.value || '').trim()
	if (!safeKeyword) {
		searchedUser.value = {}
		return
	}
	if (safeKeyword.length !== 11 && safeKeyword.length !== 18) {
		searchedUser.value = {}
		return
	}
	const selectType = safeKeyword.length === 11 ? 'phone' : 'uid'
	const userinfo = await getUserinfoBySelect(selectType, safeKeyword, true)
	if (!userinfo?.uid || !matchIncludeMode(userinfo.uid)) {
		searchedUser.value = {}
		uni.showToast({ title: '未找到可选用户', icon: 'none' })
		return
	}
	searchedUser.value = buildUserCard(userinfo)
	if (!searchedUser.value.uid) {
		uni.showToast({ title: '未找到可选用户', icon: 'none' })
	}
}

function toggleUser(userItem) {
	const targetUid = String(userItem?.uid || '').trim()
	if (!targetUid || isLocked(targetUid) || isBlocked(targetUid)) {
		return
	}
	if (isSelected(targetUid)) {
		removeUser(targetUid)
		return
	}
	if (props.singleSelect) {
		selectedUidList.value = Array.from(new Set([
			...(props.lockedUids || []).map(uid => String(uid || '').trim()).filter(Boolean),
			targetUid,
		]))
		if (searchedUser.value.uid === targetUid) {
			searchedUser.value = buildUserCard(userItem)
		}
		return
	}
	selectedUidList.value = [...selectedUidList.value, targetUid]
	if (!searchedUser.value.uid) {
		return
	}
	if (searchedUser.value.uid === targetUid) {
		searchedUser.value = buildUserCard(userItem)
	}
}

function removeUser(uid) {
	const targetUid = String(uid || '').trim()
	if (!targetUid || isLocked(targetUid)) {
		return
	}
	selectedUidList.value = selectedUidList.value.filter(item => item !== targetUid)
}

function handleMaskClick() {
	handleClose()
}

function handleClose() {
	emit('update:visible', false)
}

function handleConfirm() {
	emit('confirm', [...selectedUidList.value])
	handleClose()
}
</script>

<style scoped>
.picker-mask {
	position: fixed;
	inset: 0;
	z-index: 999;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx;
	background: rgba(74, 40, 24, 0.24);
}

.picker-mask::before,
.picker-mask::after {
	content: '';
	position: absolute;
	width: 220rpx;
	height: 220rpx;
	border-radius: 50%;
	filter: blur(36rpx);
	opacity: 0.32;
	pointer-events: none;
}

.picker-mask::before {
	left: 20rpx;
	top: 120rpx;
	background: rgba(205, 143, 74, 0.34);
}

.picker-mask::after {
	right: 30rpx;
	bottom: 120rpx;
	background: rgba(138, 75, 42, 0.22);
}

.picker-panel {
	display: flex;
	flex-direction: column;
	width: 680rpx;
	max-height: 80vh;
	padding: 24rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.98) 0%, rgba(247, 238, 226, 0.97) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	border-radius: 28rpx;
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.12);
	position: relative;
	z-index: 1;
}

.picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding-bottom: 16rpx;
	margin-bottom: 20rpx;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.picker-title {
	font-size: 32rpx;
	font-weight: 600;
	color: #4a2818;
}

.search-input-wrapper {
	display: flex;
	align-items: center;
	padding: 0 20rpx;
	height: 78rpx;
	margin-bottom: 20rpx;
	background: rgba(255, 255, 255, 0.58);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	border-radius: 14rpx;
}

.search-input {
	flex: 1;
	height: 78rpx;
	font-size: 28rpx;
	color: #4a2818;
}

.search-result-card {
	display: flex;
	align-items: center;
	padding: 16rpx 18rpx;
	margin-bottom: 20rpx;
	background: linear-gradient(135deg, rgba(255, 246, 229, 0.98) 0%, rgba(244, 225, 196, 0.95) 100%);
	border: 2rpx solid rgba(214, 181, 139, 0.55);
	border-radius: 16rpx;
}

.user-list-area {
	flex: 1;
	margin-bottom: 20rpx;
	overflow: hidden;
}

.user-list-scroll {
	max-height: 320rpx;
}

.list-title {
	display: block;
	margin-bottom: 12rpx;
	font-size: 26rpx;
	color: #7d6a58;
}

.user-list,
.selected-users-scroll {
	white-space: nowrap;
}

.user-item {
	display: flex;
	align-items: center;
	padding: 18rpx 0;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.user-item:last-child {
	border-bottom: 0;
}

.user-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: rgba(255, 250, 242, 0.92);
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	box-shadow: 0 10rpx 22rpx rgba(95, 46, 24, 0.06);
}

.user-info {
	display: flex;
	flex-direction: column;
	justify-content: center;
	flex: 1;
	min-width: 0;
	margin-left: 18rpx;
	white-space: normal;
}

.user-name {
	font-size: 30rpx;
	color: #4a2818;
	line-height: 1.4;
}

.user-meta {
	font-size: 22rpx;
	color: #7d6a58;
	line-height: 1.5;
}

.add-btn {
	width: 138rpx;
	height: 58rpx;
	line-height: 58rpx;
	margin: 0;
	padding: 0;
	background: rgba(255, 250, 242, 0.86);
	color: #8a6d3b;
	border: 2rpx solid rgba(138, 75, 42, 0.14);
	border-radius: 12rpx;
	font-size: 24rpx;
}

.add-btn.is-disabled {
	background: rgba(138, 75, 42, 0.08);
	color: #9c8c7b;
	border-color: rgba(138, 75, 42, 0.08);
}

.selected-users-area {
	margin-bottom: 20rpx;
}

.selected-empty-tip {
	padding: 16rpx 0;
	text-align: center;
}

.selected-empty-text {
	font-size: 22rpx;
	color: #9a7d63;
}

.selected-user-item {
	display: inline-flex;
	align-items: center;
	padding: 10rpx 14rpx;
	margin-right: 12rpx;
	background: rgba(255, 250, 242, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	border-radius: 12rpx;
}

.selected-avatar {
	width: 42rpx;
	height: 42rpx;
	margin-right: 10rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.selected-name {
	margin-right: 8rpx;
	font-size: 24rpx;
	color: #4a2818;
}

.popup-footer {
	padding-top: 18rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.08);
}

.confirm-btn {
	width: 100%;
	height: 76rpx;
	line-height: 76rpx;
	margin: 0;
	background: linear-gradient(135deg, #8a4b2a 0%, #a86432 100%);
	color: #ffffff;
	border-radius: 999rpx;
	font-size: 28rpx;
	box-shadow: 0 12rpx 30rpx rgba(95, 46, 24, 0.14);
}

.empty-result {
	padding: 60rpx 0;
	text-align: center;
	font-size: 26rpx;
	color: #7d6a58;
}
</style>
