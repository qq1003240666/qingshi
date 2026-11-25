<template>
	<view v-if="visible" class="mask-layer" @click="handleMaskClick">
		<view class="picker-card" @click.stop>
			<!-- 头部 -->
			<view class="picker-header">
				<text class="picker-title">{{ title || '选择人员' }}</text>
				<view class="picker-close" @click="handleClose">
					<text class="picker-close-icon">×</text>
				</view>
			</view>

			<!-- 说明文字（可选） -->
			<view v-if="description" class="picker-desc">
				<text class="picker-desc-text">{{ description }}</text>
			</view>

			<!-- 搜索框 -->
			<view class="picker-search">
				<uni-icons type="search" size="18" color="#b0a090" class="picker-search-icon"></uni-icons>
				<input
					v-model="keyword"
					class="picker-search-input"
					type="text"
					placeholder="输入 uid / 手机号 搜索"
					confirm-type="search"
					@confirm="handleSearch"
					@blur="handleSearch"
				/>
				<view class="picker-search-btn" @click="handleSearch">
					<text>搜索</text>
				</view>
			</view>

			<!-- 已选择 -->
			<view class="picker-section">
				<text class="picker-section-title">已选择（{{ selectedUserList.length }}）</text>
				<view v-if="selectedUserList.length === 0" class="picker-empty">
					<text class="picker-empty-text">暂无已选用户</text>
				</view>
				<scroll-view v-else scroll-x show-scrollbar="false" class="picker-selected-scroll">
					<view v-for="userItem in selectedUserList" :key="userItem.uid" class="picker-selected-item">
						<image class="picker-selected-avatar" :src="getDisplayAvatar(userItem)" mode="aspectFill"></image>
						<text class="picker-selected-name">{{ getDisplayName(userItem) }}</text>
						<view v-if="!isLocked(userItem.uid)" class="picker-selected-remove" @click="removeUser(userItem.uid)">
							<text>×</text>
						</view>
					</view>
				</scroll-view>
			</view>

			<!-- 可选用户 -->
			<view class="picker-section picker-section--grow">
				<text class="picker-section-title">可选用户</text>
				<scroll-view scroll-y class="picker-list-scroll">
					<view v-if="displayUserList.length">
						<view v-for="userItem in displayUserList" :key="userItem.uid" class="picker-list-item">
							<image class="picker-avatar" :src="getDisplayAvatar(userItem)" mode="aspectFill"></image>
							<view class="picker-user-info">
								<text class="picker-user-name">{{ getDisplayName(userItem) }}</text>
								<text class="picker-user-uid">{{ formatUid(userItem.uid) }}</text>
							</view>
							<view
								class="picker-add-btn"
								:class="{ 'is-disabled': isLocked(userItem.uid) || isBlocked(userItem.uid) || isSelected(userItem.uid) }"
								@click="toggleUser(userItem)"
							>
								<text>{{ isBlocked(userItem.uid) || isSelected(userItem.uid) ? '已添加' : '添加' }}</text>
							</view>
						</view>
					</view>
					<view v-else class="picker-empty">
						<text class="picker-empty-text">暂无可选用户</text>
					</view>
				</scroll-view>
			</view>

			<!-- 底部按钮 -->
			<button class="picker-confirm-btn" @click="handleConfirm">确定</button>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { getCachedUser, getCachedUserList, getUserinfoBySelect, searchCachedUsers } from '@/utils/userCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	title: { type: String, default: '选择人员' },
	description: { type: String, default: '' },
	includeMode: { type: String, default: 'all' },
	singleSelect: { type: Boolean, default: false },
	selectedUids: { type: Array, default: () => [] },
	lockedUids: { type: Array, default: () => [] },
	blockedUids: { type: Array, default: () => [] },
	// 非空时仅允许在这些 uid 范围内选择（用于限定「可管理用户」等白名单场景）
	whitelistUids: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:visible', 'confirm'])

const keyword = ref('')
const searchedUid = ref('')
const selectedUidList = ref([])
const defaultAvatar = '/static/navigationbar/profile.png'

function formatUid(uid) {
	const s = String(uid || '').trim()
	if (s.length <= 10) return s
	return s.slice(0, 6) + '...' + s.slice(-4)
}

const lockedUidSet = computed(() => new Set((props.lockedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)))
const blockedUidSet = computed(() => new Set((props.blockedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)))
const whitelistUidSet = computed(() => new Set((props.whitelistUids || []).map(uid => String(uid || '').trim()).filter(Boolean)))

const selectedUserList = computed(() => selectedUidList.value.map(uid => buildUserCard(getCachedUser(uid) || { uid })).filter(item => item.uid))

const displayUserList = computed(() => {
	const keywordValue = String(keyword.value || '').trim()
	let userList = keywordValue
		? searchCachedUsers(keywordValue, { includeMode: props.includeMode })
		: getCachedUserList().filter(userItem => matchIncludeMode(userItem.uid))
	userList = userList
		.map(userItem => buildUserCard(userItem))
		.filter(userItem => userItem.uid && matchWhitelist(userItem.uid))
	// 搜索到的用户置顶
	const safeSearchedUid = String(searchedUid.value || '').trim()
	if (safeSearchedUid) {
		const searchedUserItem = userList.find(item => item.uid === safeSearchedUid) || buildUserCard(getCachedUser(safeSearchedUid))
		if (searchedUserItem.uid) {
			userList = [searchedUserItem, ...userList.filter(item => item.uid !== safeSearchedUid)]
			return userList
		}
	}
	return userList.sort((a, b) => String(a.uid).localeCompare(String(b.uid)))
})

watch(() => props.visible, visible => {
	if (visible) {
		selectedUidList.value = (props.selectedUids || []).map(uid => String(uid || '').trim()).filter(Boolean)
		keyword.value = ''
		searchedUid.value = ''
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

function matchWhitelist(uid) {
	if (!whitelistUidSet.value.size) {
		return true
	}
	return whitelistUidSet.value.has(String(uid || '').trim())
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
		searchedUid.value = ''
		return
	}
	if (safeKeyword.length !== 11 && safeKeyword.length !== 18) {
		searchedUid.value = ''
		return
	}
	const selectType = safeKeyword.length === 11 ? 'phone' : 'uid'
	const userinfo = await getUserinfoBySelect(selectType, safeKeyword, true)
	if (!userinfo?.uid || !matchIncludeMode(userinfo.uid) || !matchWhitelist(userinfo.uid)) {
		searchedUid.value = ''
		uni.showToast({ title: '未找到可选用户', icon: 'none' })
		return
	}
	searchedUid.value = String(userinfo.uid || '').trim()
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
		return
	}
	selectedUidList.value = [...selectedUidList.value, targetUid]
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
/* 遮罩 */
.mask-layer {
	position: fixed;
	inset: 0;
	z-index: 999;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx;
	background: rgba(39, 24, 16, 0.42);
}

/* 卡片 */
.picker-card {
	width: 640rpx;
	max-height: 82vh;
	background: #fffaf4;
	border-radius: 28rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 16rpx 48rpx rgba(103, 65, 35, 0.14);
	padding: 32rpx;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

/* 头部 */
.picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 24rpx;
	flex-shrink: 0;
}
.picker-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #3e2317;
}
.picker-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.06);
	border-radius: 50%;
}
.picker-close-icon {
	font-size: 36rpx;
	line-height: 1;
	color: #7d6a58;
}

/* 说明文字 */
.picker-desc {
	margin-bottom: 24rpx;
	padding: 18rpx 22rpx;
	background: rgba(138, 109, 59, 0.06);
	border-radius: 14rpx;
	border-left: 6rpx solid #8a6d3b;
	flex-shrink: 0;
}
.picker-desc-text {
	font-size: 24rpx;
	line-height: 1.6;
	color: #7d6a58;
}

/* 搜索框 */
.picker-search {
	display: flex;
	align-items: center;
	height: 80rpx;
	background: #fdf6ec;
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	border-radius: 16rpx;
	padding: 0 22rpx;
	margin-bottom: 24rpx;
	flex-shrink: 0;
}
.picker-search-icon {
	flex-shrink: 0;
}
.picker-search-input {
	flex: 1;
	height: 80rpx;
	margin-left: 14rpx;
	font-size: 27rpx;
	color: #4b2f1d;
}
.picker-search-btn {
	flex-shrink: 0;
	height: 56rpx;
	padding: 0 24rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	border-radius: 999rpx;
	margin-left: 12rpx;
}
.picker-search-btn text {
	font-size: 24rpx;
	color: #fffaf3;
	white-space: nowrap;
}
.picker-search-btn:active {
	opacity: 0.88;
}

/* 区块 */
.picker-section {
	margin-bottom: 20rpx;
	flex-shrink: 0;
}
.picker-section--grow {
	flex: 1;
	min-height: 0;
	display: flex;
	flex-direction: column;
	margin-bottom: 24rpx;
}
.picker-section-title {
	display: block;
	font-size: 25rpx;
	color: #7d6a58;
	margin-bottom: 14rpx;
	font-weight: 600;
}

/* 用户列表项 */
.picker-list-item {
	display: flex;
	align-items: center;
	padding: 16rpx 0;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
}
.picker-list-item:last-child {
	border-bottom: none;
}

/* 头像 */
.picker-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: #fffaf2;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	flex-shrink: 0;
}

/* 用户信息 */
.picker-user-info {
	flex: 1;
	min-width: 0;
	margin-left: 18rpx;
	display: flex;
	flex-direction: column;
	justify-content: center;
}
.picker-user-name {
	font-size: 28rpx;
	color: #3e2317;
	line-height: 1.4;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.picker-user-uid {
	font-size: 22rpx;
	color: var(--vus-text-muted);
	line-height: 1.4;
	margin-top: 4rpx;
}

/* 添加按钮 */
.picker-add-btn {
	flex-shrink: 0;
	height: 56rpx;
	padding: 0 24rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.1);
	border: 2rpx solid rgba(138, 109, 59, 0.18);
	border-radius: 999rpx;
	margin-left: 12rpx;
}
.picker-add-btn text {
	font-size: 24rpx;
	color: #6f5647;
	white-space: nowrap;
}
.picker-add-btn.is-disabled {
	background: rgba(138, 109, 59, 0.06);
	opacity: 0.5;
}
.picker-add-btn.is-disabled text {
	color: #9c8c7b;
}

/* 已选横向滚动 */
.picker-selected-scroll {
	white-space: nowrap;
	width: 100%;
}
.picker-selected-item {
	display: inline-flex;
	align-items: center;
	background: rgba(138, 109, 59, 0.1);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	border-radius: 999rpx;
	padding: 8rpx 10rpx 8rpx 8rpx;
	margin-right: 12rpx;
}
.picker-selected-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	margin-right: 8rpx;
}
.picker-selected-name {
	font-size: 24rpx;
	color: #4b2f1d;
	margin-right: 8rpx;
	max-width: 160rpx;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.picker-selected-remove {
	width: 32rpx;
	height: 32rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.14);
	border-radius: 50%;
}
.picker-selected-remove text {
	font-size: 22rpx;
	line-height: 1;
	color: #7d6a58;
}

/* 可选列表滚动 */
.picker-list-scroll {
	flex: 1;
	min-height: 0;
	max-height: 360rpx;
}

/* 空状态 */
.picker-empty {
	padding: 40rpx 0;
	text-align: center;
}
.picker-empty-text {
	font-size: 25rpx;
	color: var(--vus-text-muted);
}

/* 底部确定按钮 */
.picker-confirm-btn {
	width: 100%;
	height: 88rpx;
	line-height: 88rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	color: #fffaf3;
	font-size: 30rpx;
	font-weight: 600;
	text-align: center;
	border: none;
	padding: 0;
	box-shadow: 0 10rpx 24rpx rgba(111, 86, 71, 0.18);
	flex-shrink: 0;
}
.picker-confirm-btn:active {
	opacity: 0.88;
}
</style>
