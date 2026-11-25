<template>
	<view class="avatar-list-page">
		<h5-back-btn />
		<scroll-view scroll-y class="avatar-scroll" show-scrollbar="false" enhanced>
			<!-- Hero 区：统一发现页子功能风格 -->
			<view class="avatar-hero">
				<!-- 青莲同心双环装饰（与 discover.vue 入口 card-avatar 造型呼应） -->
				<view class="avatar-hero-deco">
					<view class="avatar-hero-ring ring-outer"></view>
					<view class="avatar-hero-ring ring-inner"></view>
				</view>
				<view class="avatar-hero-content">
					<text class="avatar-eyebrow">AI AVATAR</text>
					<text class="avatar-title vus-fw-700">AI 分身</text>
					<text class="avatar-desc vus-fs-10">为本人或管理的用户创建 AI 分身，录制声音、填写性格问卷，让 ta 的故事以对话的形式延续。</text>
				</view>
				<view class="avatar-create-btn" @click="goCreate">
					<text class="avatar-create-btn-text vus-fs-12 vus-fw-600">+ 创建分身</text>
				</view>
			</view>

			<!-- 加载状态 -->
			<view v-if="loading" class="avatar-status-block"><text class="vus-fs-13">正在加载分身列表...</text></view>

			<!-- 空状态 -->
			<view v-else-if="!hasAnyAvatar" class="avatar-empty">
				<view class="avatar-empty-icon">
					<text class="avatar-empty-emoji">🤖</text>
				</view>
				<text class="avatar-empty-title vus-fs-16 vus-fw-700">还没有 AI 分身</text>
				<text class="avatar-empty-desc vus-fs-10">点击上方「创建分身」，录制声音并填写问卷即可生成专属分身。</text>
				<view class="avatar-empty-btn" @click="goCreate">去创建分身</view>
			</view>

			<!-- 列表分组 -->
			<view v-else>
				<view v-for="group in groupList" :key="group.key" class="avatar-group">
					<view v-if="group.list.length" class="avatar-group-header">
						<text class="avatar-group-title vus-fs-13 vus-fw-700">{{ group.title }}</text>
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
								<view v-if="item.status === 'active'" class="avatar-action-btn share" aria-label="分享二维码" @click.stop="openShare(item)">
									<QrCodeIcon :size="28" color="#a37342" />
								</view>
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
				<text class="avatar-tips-text vus-fs-10">提示：分身对话使用语音合成额度，每月 5000 字</text>
			</view>
		</scroll-view>

		<!-- AI分身对话弹窗 -->
		<AiAvatarFloatingAssistant
			:visible="chatPopupVisible"
			:avatar-id="chatAvatarId"
			:target-uid="chatTargetUid"
			@update:visible="chatPopupVisible = $event"
			@close="chatPopupVisible = false"
		/>

		<AiAvatarSharePopup
			:key="shareAvatar.avatar_id || 'share'"
			:visible="sharePopupVisible"
			:avatar="shareAvatar"
			@update:visible="sharePopupVisible = $event"
			@close="sharePopupVisible = false"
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
import AiAvatarSharePopup from '@/components/AiAvatarSharePopup.vue'
import QrCodeIcon from '@/components/QrCodeIcon.vue'

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(true)
const avatarList = ref([])
const userInfoMap = ref({})

// 对话弹窗状态
const chatPopupVisible = ref(false)
const chatAvatarId = ref('')
const chatTargetUid = ref('')

// 分享弹窗状态
const sharePopupVisible = ref(false)
const shareAvatar = ref({})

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

function openShare(item) {
	shareAvatar.value = item
	sharePopupVisible.value = true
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
/* ========== 统一发现页子功能风格：青莲主题 ========== */
.avatar-list-page {
	min-height: 100vh;
	padding: 0;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(110, 90, 143, 0.18), transparent 30%),
		radial-gradient(circle at left 60%, rgba(214, 170, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f5f4f8 36%, #f7f8fb 100%);
}

.avatar-scroll {
	height: calc(100vh - 88rpx);
	padding: 24rpx 24rpx calc(env(safe-area-inset-bottom) + 40rpx);
	box-sizing: border-box;
}

/* ---------- Hero 区（统一模板） ---------- */
.avatar-hero {
	position: relative;
	overflow: hidden;
	padding: 40rpx 30rpx;
	margin-bottom: 24rpx;
	background: linear-gradient(135deg, #f8f5fc 0%, #ede7f5 48%, #e8def3 100%);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(110, 90, 143, 0.16);
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	animation: hero-fade-in 0.5s ease-out;
}

@keyframes hero-fade-in {
	from { opacity: 0; transform: translateY(12rpx); }
	to   { opacity: 1; transform: translateY(0); }
}

/* 青莲同心双环装饰（与 discover.vue 入口 card-avatar 造型呼应） */
.avatar-hero-deco {
	position: absolute;
	right: -40rpx;
	top: -30rpx;
	width: 220rpx;
	height: 220rpx;
	pointer-events: none;
}

.avatar-hero-ring {
	position: absolute;
	border-radius: 50%;
	border: 2rpx solid rgba(110, 90, 143, 0.34);
	background: rgba(110, 90, 143, 0.08);
}

.avatar-hero-ring.ring-outer {
	right: 0;
	top: 0;
	width: 180rpx;
	height: 180rpx;
}

.avatar-hero-ring.ring-inner {
	right: 36rpx;
	top: 36rpx;
	width: 108rpx;
	height: 108rpx;
	background: rgba(110, 90, 143, 0.14);
	animation: ring-pulse 4s ease-in-out infinite;
}

@keyframes ring-pulse {
	0%, 100% { transform: scale(1);   opacity: 0.8; }
	50%      { transform: scale(1.06); opacity: 1; }
}

.avatar-hero-content {
	position: relative;
	z-index: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.avatar-eyebrow {
	letter-spacing: 4rpx;
	font-size: 20rpx;
	color: #6e5a8f;
}

.avatar-title {
	font-size: 44rpx;
	line-height: 1.25;
	color: #3d2f5c;
	letter-spacing: 2rpx;
}

.avatar-desc {
	line-height: 1.7;
	color: #7a6c94;
	max-width: 80%;
}

.avatar-create-btn {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	margin-top: 8rpx;
	padding: 16rpx 30rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, #6e5a8f 0%, #8b72b0 100%);
	box-shadow: 0 12rpx 24rpx rgba(110, 90, 143, 0.28);
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.avatar-create-btn:active {
	transform: scale(0.97);
	opacity: 0.9;
}

.avatar-create-btn-text {
	color: #fff;
}

/* ---------- 通用块样式 ---------- */
.avatar-status-block {
	padding: 80rpx 28rpx;
	text-align: center;
	border-radius: 30rpx;
	background: rgba(255, 255, 255, 0.94);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	color: var(--vus-text-secondary);
}

.avatar-empty {
	padding: 100rpx 40rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
	border-radius: 30rpx;
	background: rgba(255, 255, 255, 0.94);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	margin-bottom: 24rpx;
}

.avatar-empty-icon {
	width: 120rpx;
	height: 120rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 30% 25%, #f0e8fa 0%, #d4c3e8 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 14rpx 30rpx rgba(110, 90, 143, 0.18);
	margin-bottom: 6rpx;
}

.avatar-empty-emoji {
	font-size: 56rpx;
	line-height: 1;
}

.avatar-empty-title {
	color: #3d2f5c;
}

.avatar-empty-desc {
	color: #8c7fa4;
	text-align: center;
	line-height: 1.7;
}

.avatar-empty-btn {
	margin-top: 12rpx;
	padding: 16rpx 36rpx;
	border-radius: 999rpx;
	font-size: 26rpx;
	font-weight: 600;
	color: #6e5a8f;
	background: rgba(110, 90, 143, 0.12);
}

/* ---------- 列表 ---------- */
.avatar-group {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	margin-bottom: 24rpx;
}

.avatar-group-header {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 0 8rpx 4rpx;
}

.avatar-group-title {
	color: #3d2f5c;
}

.avatar-group-count {
	color: #6e5a8f;
	background: rgba(110, 90, 143, 0.12);
	padding: 4rpx 14rpx;
	border-radius: 16rpx;
}

.avatar-group-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.avatar-item {
	display: flex;
	align-items: center;
	gap: 20rpx;
	padding: 24rpx;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.avatar-item:active {
	transform: scale(0.995);
	box-shadow: 0 8rpx 22rpx rgba(63, 47, 31, 0.08);
}

.avatar-item-icon {
	width: 88rpx;
	height: 88rpx;
	border-radius: 22rpx;
	background: rgba(110, 90, 143, 0.12);
	flex-shrink: 0;
}

.avatar-item-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	min-width: 0;
}

.avatar-item-name-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.avatar-item-name {
	color: #3d2f5c;
}

.avatar-item-tag {
	font-size: 20rpx;
	padding: 4rpx 14rpx;
	border-radius: 999rpx;
}

.tag-active {
	color: #52c41a;
	background: rgba(82, 196, 26, 0.12);
}

.tag-creating {
	color: #6e5a8f;
	background: rgba(110, 90, 143, 0.14);
}

.tag-disabled {
	color: #999;
	background: rgba(153, 153, 153, 0.12);
}

.avatar-item-target {
	color: #8c7fa4;
}

.avatar-item-steps {
	display: flex;
	gap: 10rpx;
	flex-wrap: wrap;
}

.step-dot {
	font-size: 20rpx;
	padding: 4rpx 12rpx;
	border-radius: 10rpx;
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
	width: auto;
	display: flex;
	flex-wrap: nowrap;
	align-items: center;
	justify-content: flex-end;
	gap: 10rpx;
	flex-shrink: 0;
}

.avatar-action-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	padding: 12rpx 18rpx;
	border-radius: 18rpx;
	border: 2rpx solid rgba(208, 184, 156, 0.22);
	white-space: nowrap;
	transition: transform 0.2s ease;
}

.avatar-action-btn:active {
	transform: scale(0.95);
}

.avatar-action-btn.share {
	background: rgba(179, 132, 77, 0.09);
	border-color: rgba(179, 132, 77, 0.24);
}

.avatar-action-btn.chat {
	background: rgba(82, 196, 26, 0.08);
	border-color: rgba(82, 196, 26, 0.26);
}
.avatar-action-btn.chat .avatar-action-text { color: #52c41a; }

.avatar-action-btn.config {
	background: rgba(110, 90, 143, 0.1);
	border-color: rgba(110, 90, 143, 0.22);
}
.avatar-action-btn.config .avatar-action-text { color: #6e5a8f; }

.avatar-action-btn.del {
	background: rgba(255, 77, 79, 0.06);
	border-color: rgba(255, 77, 79, 0.2);
}
.avatar-action-btn.del .avatar-action-text { color: #ff4d4f; }

/* ---------- 底部提示 ---------- */
.avatar-tips {
	margin-top: 24rpx;
	padding: 20rpx 24rpx;
	text-align: center;
	border-radius: 22rpx;
	background: rgba(110, 90, 143, 0.06);
}

.avatar-tips-text {
	color: #8c7fa4;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.avatar-scroll {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 40px;
		box-sizing: border-box;
		height: calc(100vh - 54px);
	}

	.avatar-hero {
		padding: 28px 32px;
		border-radius: 16px;
	}

	.avatar-group {
		gap: 16px;
		margin-bottom: 16px;
	}

	.avatar-group-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
		gap: 16px;
	}

	.avatar-item {
		padding: 16px;
		gap: 12px;
		flex-wrap: wrap;
		border-radius: 16px;
	}

	.avatar-item-icon {
		width: 56px;
		height: 56px;
		border-radius: 14px;
	}

	.avatar-item-actions {
		width: 100%;
		justify-content: flex-end;
	}
}
/* #endif */
</style>
