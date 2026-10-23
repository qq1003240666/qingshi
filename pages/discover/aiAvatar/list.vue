<template>
	<view class="avatar-list-page">
		<!-- 顶部说明 + 创建按钮 -->
		<view class="avatar-header">
			<view class="avatar-header-text">
				<text class="avatar-header-title vus-fw-700" style="font-size:32rpx">AI分身</text>
				<text class="avatar-header-subtitle vus-fs-10">为本人或管理的用户创建AI分身，让ta的故事以对话的形式延续</text>
			</view>
			<view class="avatar-create-btn" @click="goCreate">
				<text class="avatar-create-btn-text vus-fs-12 vus-fw-600">+ 创建分身</text>
			</view>
		</view>

		<!-- 加载状态 -->
		<view v-if="loading" class="avatar-loading"><text class="vus-fs-13">正在加载分身列表...</text></view>

		<!-- 空状态 -->
		<view v-else-if="!hasAnyAvatar" class="avatar-empty">
			<text class="avatar-empty-icon">🤖</text>
			<text class="avatar-empty-title vus-fs-16 vus-fw-600">还没有AI分身</text>
			<text class="avatar-empty-desc vus-fs-10">点击上方"创建分身"，录制声音并填写问卷即可生成分身</text>
		</view>

		<!-- 列表分组 -->
		<view v-else class="avatar-groups">
			<view v-for="group in groupList" :key="group.key" class="avatar-group">
				<view v-if="group.list.length" class="avatar-group-header">
					<text class="avatar-group-title vus-fs-13 vus-fw-600">{{ group.title }}</text>
					<text class="avatar-group-count vus-fs-10">{{ group.list.length }}</text>
				</view>
				<view v-if="group.list.length" class="avatar-group-list">
					<view v-for="item in group.list" :key="item.avatar_id" class="avatar-item" @click="goDetail(item.avatar_id)">
						<image class="avatar-item-icon" :src="item.avatar_icon || getUserDisplay(item.target_uid).avatar || defaultAvatar" mode="aspectFill" />
						<view class="avatar-item-main">
							<view class="avatar-item-name-row">
								<text class="avatar-item-name vus-fs-14 vus-fw-600">{{ item.avatar_name || '未命名分身' }}</text>
								<text class="avatar-item-tag" :class="`tag-${item.status}`">{{ statusText(item.status) }}</text>
							</view>
							<text class="avatar-item-target vus-fs-10">归属：{{ getUserDisplay(item.target_uid).nickname || '加载中...' }}</text>
							<view class="avatar-item-steps">
								<text class="step-dot" :class="voiceStepClass(item)">声音{{ voiceStepText(item) }}</text>
								<text class="step-dot" :class="skillStepClass(item)">性格{{ skillStepText(item) }}</text>
								<text class="step-dot" :class="permStepClass(item)">权限{{ permStepText(item) }}</text>
							</view>
						</view>
						<view class="avatar-item-actions">
							<view v-if="item.status === 'active'" class="avatar-action-btn chat" @click.stop="openChat(item)">
								<text class="avatar-action-text vus-fs-10 vus-fw-600">对话</text>
							</view>
							<view class="avatar-action-btn config" @click.stop="goDetail(item.avatar_id)">
								<text class="avatar-action-text vus-fs-10 vus-fw-600">配置</text>
							</view>
							<view class="avatar-action-btn del" @click.stop="confirmDelete(item)">
								<text class="avatar-action-text vus-fs-10 vus-fw-600">删除</text>
							</view>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view v-if="!loading && hasAnyAvatar" class="avatar-tips">
			<text class="avatar-tips-text vus-fs-10">提示：分身对话使用语音合成额度，每月5000字</text>
		</view>

		<!-- AI分身对话弹窗 -->
		<AiAvatarFloatingAssistant
			:visible="chatPopupVisible"
			:avatar-id="chatAvatarId"
			:target-uid="chatTargetUid"
			@update:visible="chatPopupVisible = $event"
			@close="chatPopupVisible = false"
		/>
	</view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { logInfo } from '@/utils/logger'
import AiAvatarFloatingAssistant from '@/components/AiAvatarFloatingAssistant/AiAvatarFloatingAssistant.vue'

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(true)
const avatarList = ref([])
const userInfoMap = ref({})

// 对话弹窗状态
const chatPopupVisible = ref(false)
const chatAvatarId = ref('')
const chatTargetUid = ref('')

const hasAnyAvatar = computed(() => avatarList.value.length > 0)

const groupList = computed(() => {
	const groups = { self: [], virtual: [], managed: [] }
	avatarList.value.forEach(item => {
		const t = String(item.target_type || 'self').trim()
		if (t === 'self') groups.self.push(item)
		else if (t === 'virtual') groups.virtual.push(item)
		else groups.managed.push(item)
	})
	return [
		{ key: 'self', title: '本人AI分身', list: groups.self },
		{ key: 'virtual', title: '虚拟用户AI分身', list: groups.virtual },
		{ key: 'managed', title: '被管理用户AI分身', list: groups.managed },
	]
})

function getUserDisplay(uid) {
	const info = userInfoMap.value[String(uid || '').trim()]
	return {
		nickname: info.nickname || '',
		avatar: info.avatar_display_url || info.avatar || '',
	}
}

function statusText(status) {
	const map = { active: '已激活', creating: '创建中', disabled: '已禁用' }
	return map[status] || status
}
function voiceStepClass(item) {
	const s = String(item.voice_status || '')
	if (s === 'success') return 'step-done'
	if (s === 'pending') return 'step-pending'
	return 'step-todo'
}
function voiceStepText(item) {
	const s = String(item.voice_status || '')
	if (s === 'success') return '✓'
	if (s === 'pending') return '⏳'
	if (s === 'failed') return '✗'
	return '○'
}
function skillStepClass(item) {
	return String(item.skill_text || '').trim() ? 'step-done' : 'step-todo'
}
function skillStepText(item) {
	return String(item.skill_text || '').trim() ? '✓' : '○'
}
function permStepClass(item) {
	const perm = item.permission || {}
	const vis = String(perm.visibility || '').trim()
	const entries = perm.entries && typeof perm.entries === 'object' ? perm.entries : null
	let entriesOpen = false
	if (entries) {
		entriesOpen = !!entries.career || !!entries.family_tree || !!entries.org_tree
	} else {
		entriesOpen = true
	}
	return vis && entriesOpen ? 'step-done' : 'step-todo'
}
function permStepText(item) {
	return permStepClass(item) === 'step-done' ? '✓' : '○'
}

async function confirmDelete(item) {
	const name = String(item.avatar_name || '未命名分身').trim()
	uni.showModal({
		title: '删除分身',
		content: `确定要删除「${name}」吗？删除后不可恢复`,
		confirmText: '删除',
		confirmColor: '#ff4d4f',
		cancelText: '取消',
		success: (res) => { if (res.confirm) doDelete(item) },
	})
}
async function doDelete(item) {
	try {
		const resp = await httpRequest('/ai_avatar/delete', {
			avatar_id: item.avatar_id,
		}, { showErrorToast: false, method: 'DELETE' })
		if (resp.code === 200) {
			uni.showToast({ title: '已删除', icon: 'success' })
			loadList()
		} else {
			uni.showToast({ title: resp.message || '删除失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	}
}

async function loadList() {
	loading.value = true
	try {
		const resp = await httpRequest('/ai_avatar/list', {}, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data && Array.isArray(resp.data.avatars)) {
			avatarList.value = normalizeList(resp.data.avatars)
			await fetchUserInfoBatch(avatarList.value)
		} else {
			uni.showToast({ title: resp.message || '加载失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络连接失败', icon: 'none' })
	} finally {
		loading.value = false
	}
}

async function fetchUserInfoBatch(list) {
	const uids = [...new Set(list.map(item => item.target_uid).filter(Boolean))]
	await Promise.all(uids.map(async (uid) => {
		const info = await getUserinfo(uid)
		if (info && info.uid) {
			userInfoMap.value = { ...userInfoMap.value, [uid]: info }
		}
	}))
}

function normalizeList(list) {
	if (!Array.isArray(list)) return []
	return list.map((item) => ({
		avatar_id: String(item.avatar_id || item._id || '').trim(),
		avatar_name: String(item.avatar_name || '').trim(),
		avatar_icon: String(item.avatar_icon || '').trim(),
		target_uid: String(item.target_uid || '').trim(),
		target_type: String(item.target_type || 'self').trim(),
		status: String(item.status || 'creating').trim(),
		voice_status: String(item.voice_status || '').trim(),
		skill_text: String(item.skill_text || '').trim(),
		permission: item.permission || {},
		create_step: Number(item.create_step || 0),
	}))
}

function goCreate() {
	uni.navigateTo({ url: '/pages/discover/aiAvatar/create' })
}
function goDetail(avatarId) {
	uni.navigateTo({ url: `/pages/discover/aiAvatar/detail?avatar_id=${encodeURIComponent(avatarId)}` })
}
function openChat(item) {
	chatAvatarId.value = item.avatar_id
	chatTargetUid.value = String(item.target_uid || '').trim()
	chatPopupVisible.value = true
}

onLoad(() => {
	loadList()
})

onShow(() => {
	if (!loading.value) loadList()
})

onPullDownRefresh(() => {
	loadList().finally(() => {
		uni.stopPullDownRefresh()
	})
})
</script>

<style scoped>
.avatar-list-page {
	min-height: 100vh;
	background: #F5F0E8;
	padding: 24rpx 28rpx calc(env(safe-area-inset-bottom) + 40rpx);
	box-sizing: border-box;
}

.avatar-header {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 24rpx 28rpx;
	background: rgba(255, 255, 255, 0.9);
	border-radius: 24rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	margin-bottom: 24rpx;
}

.avatar-header-text {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.avatar-header-title {
	color: #402417;
}

.avatar-header-subtitle {
	color: #a07f57;
	line-height: 1.5;
}

.avatar-create-btn {
	padding: 14rpx 24rpx;
	border-radius: 30rpx;
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.25);
	flex-shrink: 0;
	white-space: nowrap;
}

.avatar-create-btn-text {
	color: #fff;
}

.avatar-loading,
.avatar-empty {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	padding: 120rpx 40rpx;
	gap: 16rpx;
}

.avatar-empty-icon {
	font-size: 96rpx;
	opacity: 0.5;
}

.avatar-empty-title {
	color: #8a6d3b;
}

.avatar-empty-desc {
	color: #a07f57;
	text-align: center;
	line-height: 1.6;
}

.avatar-groups {
	display: flex;
	flex-direction: column;
	gap: 32rpx;
}

.avatar-group-header {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 0 8rpx 12rpx;
}

.avatar-group-title {
	color: #6f5647;
}

.avatar-group-count {
	color: #a07f57;
	background: rgba(138, 109, 59, 0.1);
	padding: 4rpx 14rpx;
	border-radius: 16rpx;
}

.avatar-group-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.avatar-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx;
	background: rgba(255, 255, 255, 0.92);
	border-radius: 24rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.1);
	box-shadow: 0 2rpx 8rpx rgba(103, 65, 35, 0.05);
}

.avatar-item:active {
	transform: scale(0.99);
}

.avatar-item-icon {
	width: 88rpx;
	height: 88rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.avatar-item-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}

.avatar-item-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.avatar-item-name {
	color: #402417;
}

.avatar-item-tag {
	font-size: 18rpx;
	padding: 2rpx 10rpx;
	border-radius: 10rpx;
}

.tag-active {
	color: #52c41a;
	background: rgba(82, 196, 26, 0.12);
}

.tag-creating {
	color: #667eea;
	background: rgba(102, 126, 234, 0.12);
}

.tag-disabled {
	color: #999;
	background: rgba(153, 153, 153, 0.12);
}

.avatar-item-target {
	color: #8a6d3b;
}

.avatar-item-steps {
	display: flex;
	gap: 12rpx;
	flex-wrap: wrap;
	margin-top: 6rpx;
}

.step-dot {
	font-size: 20rpx;
	padding: 2rpx 10rpx;
	border-radius: 8rpx;
}

.step-dot.step-done {
	background: rgba(82, 196, 26, 0.1);
	color: #52c41a;
}

.step-dot.step-pending {
	background: rgba(250, 173, 20, 0.1);
	color: #faad14;
}

.step-dot.step-todo {
	background: rgba(0, 0, 0, 0.04);
	color: #bfbfbf;
}

.avatar-item-actions {
	display: flex;
	gap: 10rpx;
	flex-shrink: 0;
}

.avatar-action-btn {
	padding: 10rpx 18rpx;
	border-radius: 20rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.15);
}

.avatar-action-btn.chat {
	background: linear-gradient(135deg, rgba(82, 196, 26, 0.12), rgba(82, 196, 26, 0.06));
	border-color: rgba(82, 196, 26, 0.3);
}
.avatar-action-btn.chat .avatar-action-text { color: #52c41a; }

.avatar-action-btn.config {
	background: linear-gradient(135deg, rgba(138, 109, 59, 0.12), rgba(138, 109, 59, 0.06));
}
.avatar-action-btn.config .avatar-action-text { color: #8a4b2a; }

.avatar-action-btn.del {
	background: linear-gradient(135deg, rgba(255, 77, 79, 0.08), rgba(255, 77, 79, 0.04));
	border-color: rgba(255, 77, 79, 0.2);
}
.avatar-action-btn.del .avatar-action-text { color: #ff4d4f; }

.avatar-tips {
	margin-top: 40rpx;
	padding: 16rpx 20rpx;
	text-align: center;
}

.avatar-tips-text {
	color: #a07f57;
}
</style>
