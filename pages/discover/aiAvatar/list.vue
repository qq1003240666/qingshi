<template>
	<view class="avatar-list-page">
		<scroll-view scroll-y class="avatar-scroll" show-scrollbar="false" enhanced>
			<!-- Hero 区：统一发现页子功能风格 -->
			<view class="avatar-hero">
				<image class="avatar-scroll-art" src="/static/icons/avatar.png" mode="aspectFit" lazy-load aria-hidden="true" />
				<view class="avatar-hero-content">
					<text class="avatar-eyebrow">声音与记忆</text>
					<text class="avatar-title vus-fw-700">AI 分身</text>
					<text class="avatar-desc">为自己或你管理的人物录制声音，留下可以对话的故事。</text>
				</view>
				<view v-if="hasAnyAvatar" class="avatar-create-btn" @click="goCreate">
					<text class="avatar-create-btn-text vus-fs-12 vus-fw-600">+ 创建分身</text>
				</view>
			</view>

			<!-- 加载状态 -->
			<view v-if="loading" class="avatar-status-block"><text class="vus-fs-13">正在加载分身列表...</text></view>

			<!-- 空状态 -->
			<view v-else-if="!hasAnyAvatar" class="avatar-empty">
				<view class="avatar-empty-icon">
					<image class="avatar-symbol" src="/static/icons/first-page.png" mode="aspectFit" lazy-load />
				</view>
				<text class="avatar-empty-title vus-fs-16 vus-fw-700">还没有 AI 分身</text>
				<text class="avatar-empty-desc vus-fs-10">先为分身起个名字，之后再录音、填写性格问卷。</text>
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
							<view class="avatar-item-head">
								<image class="avatar-item-icon" :src="item.avatar_icon || getUserDisplay(item.target_uid).avatar || defaultAvatar" mode="aspectFill" />
								<view class="avatar-item-main">
									<view class="avatar-item-name-row">
										<text class="avatar-item-name vus-fw-700">{{ item.avatar_name || '未命名分身' }}</text>
										<text class="avatar-item-tag" :class="`tag-${item.status}`">{{ statusText(item.status) }}</text>
									</view>
									<text class="avatar-item-target">归属：{{ getUserDisplay(item.target_uid).nickname || '加载中...' }}</text>
									<view class="avatar-item-steps">
										<view class="step-chip" :class="voiceStepClass(item)">
											<view class="step-mark"></view>
											<text class="step-label">声音</text>
										</view>
										<view class="step-chip" :class="skillStepClass(item)">
											<view class="step-mark"></view>
											<text class="step-label">性格</text>
										</view>
										<view class="step-chip" :class="permStepClass(item)">
											<view class="step-mark"></view>
											<text class="step-label">权限</text>
										</view>
									</view>
								</view>
								<view v-if="item.status === 'active'" class="avatar-chat-btn" @click.stop="openChat(item)">
									<text class="avatar-chat-text">对话</text>
								</view>
							</view>

							<view class="avatar-item-foot">
								<view class="avatar-foot-del" @click.stop="confirmDelete(item)">
									<uni-icons type="trash" size="13" color="var(--qs-danger)"></uni-icons>
									<text class="avatar-foot-del-text">删除</text>
								</view>
								<view class="avatar-foot-actions">
									<view v-if="item.status === 'active'" class="avatar-foot-btn" @click.stop="openShare(item)">
										<image class="avatar-foot-qr" src="/static/icons/qrCode.png" mode="aspectFit" />
										<text class="avatar-foot-btn-text">二维码</text>
									</view>
									<view class="avatar-foot-btn" @click.stop="goDetail(item.avatar_id)">
										<text class="avatar-foot-btn-text">配置</text>
									</view>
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
	if (s === 'failed') return 'step-failed'
	return 'step-todo'
}
function skillStepClass(item) {
	return String(item.skill_text || '').trim() ? 'step-done' : 'step-todo'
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
		radial-gradient(circle at top right, rgba(138, 75, 42, 0.18), transparent 30%),
		radial-gradient(circle at left 60%, rgba(214, 170, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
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
	padding: 30rpx;
	margin-bottom: 24rpx;
	background: linear-gradient(115deg, #fffaf1, #f3e5d1);
	border-radius: 30rpx;
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(138, 75, 42, 0.16);
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	border-top: 5rpx double #cbb28f;
}


/* 青莲同心双环装饰（与 discover.vue 入口 card-avatar 造型呼应） */
.avatar-scroll-art {
	position: absolute;
	top: 34rpx;
	right: 24rpx;
	width: 136rpx;
	height: 136rpx;
	opacity: 0.72;
}
.avatar-hero-content {
	position: relative;
	z-index: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.avatar-eyebrow {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 23rpx;
	letter-spacing: 2rpx;
	color: var(--vus-accent);
}

.avatar-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	font-size: 44rpx;
	line-height: 1.25;
	color: var(--qs-brand-deep);
	letter-spacing: 2rpx;
}

.avatar-desc {
	font-size: 25rpx;
	line-height: 1.7;
	color: var(--qs-subtle);
	max-width: 74%;
}

.avatar-create-btn {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	margin-top: 8rpx;
	padding: 16rpx 30rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--qs-brand) 0%, var(--qs-brand-deep) 100%);
	box-shadow: 0 12rpx 24rpx rgba(138, 75, 42, 0.28);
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
	background: var(--vus-surface-card);
	box-shadow: var(--vus-shadow-sm);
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
	background: var(--vus-surface-card);
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	margin-bottom: 24rpx;
}

.avatar-empty-icon {
	width: 120rpx;
	height: 120rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 30% 25%, #fff7ea 0%, #eadcc4 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 14rpx 30rpx rgba(138, 75, 42, 0.18);
	margin-bottom: 6rpx;
}

.avatar-symbol { width: 112rpx; height: 72rpx; }

.avatar-empty-title {
	color: var(--qs-brand-deep);
}

.avatar-empty-desc {
	color: #69614f;
	text-align: center;
	line-height: 1.7;
}

.avatar-empty-btn {
	margin-top: 12rpx;
	padding: 16rpx 36rpx;
	border-radius: 999rpx;
	font-size: 26rpx;
	font-weight: 600;
	color: var(--qs-brand);
	background: rgba(138, 75, 42, 0.12);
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
	color: var(--qs-brand-deep);
	font-family: "Songti SC", SimSun, serif;
	padding-left: 14rpx;
	border-left: 5rpx solid #9b4733;
}

.avatar-group-count {
	color: var(--qs-brand);
	background: rgba(138, 75, 42, 0.12);
	padding: 4rpx 14rpx;
	border-radius: 16rpx;
}

.avatar-group-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

/* ---------- 分身卡片 ---------- */
.avatar-item {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
	padding: 22rpx 22rpx 16rpx;
	background: var(--vus-surface-card);
	border-radius: 26rpx;
	border: 2rpx solid rgba(208, 184, 156, 0.24);
	box-shadow: 0 8rpx 22rpx rgba(126, 94, 58, 0.05);
	transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.avatar-item:active {
	background: #fdf7ee;
}

.avatar-item-head {
	display: flex;
	align-items: flex-start;
	gap: 20rpx;
}

.avatar-item-icon {
	width: 96rpx;
	height: 96rpx;
	border-radius: 24rpx;
	flex-shrink: 0;
	background: rgba(138, 75, 42, 0.12);
	border: 1rpx solid rgba(208, 184, 156, 0.5);
}

.avatar-item-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.avatar-item-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	flex-wrap: wrap;
}

.avatar-item-name {
	font-family: var(--vus-font-serif);
	font-size: 32rpx;
	line-height: 1.35;
	letter-spacing: 1rpx;
	color: var(--qs-brand-deep);
	overflow-wrap: anywhere;
}

/* 印章感方章状态 */
.avatar-item-tag {
	padding: 1rpx 10rpx;
	border-radius: 6rpx;
	font-size: 19rpx;
	line-height: 1.6;
	letter-spacing: 1rpx;
}

.tag-active {
	color: #5f7d63;
	background: rgba(66, 103, 75, 0.08);
	border: 1rpx solid rgba(119, 147, 122, 0.5);
}

.tag-creating {
	color: var(--qs-brand);
	background: rgba(138, 75, 42, 0.07);
	border: 1rpx solid rgba(138, 75, 42, 0.35);
}

.tag-disabled {
	color: #8b8177;
	background: rgba(153, 153, 153, 0.06);
	border: 1rpx solid rgba(160, 150, 138, 0.4);
}

.avatar-item-target {
	font-size: 22rpx;
	line-height: 1.5;
	color: #69614f;
	overflow-wrap: anywhere;
}

/* 三段式完成度：圆点 + 名称 */
.avatar-item-steps {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 18rpx;
	margin-top: 4rpx;
}

.step-chip {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
}

.step-mark {
	width: 10rpx;
	height: 10rpx;
	border-radius: 50%;
	background: #c9bfb2;
}

.step-label {
	font-size: 20rpx;
	letter-spacing: 1rpx;
	color: var(--qs-subtle);
}

.step-chip.step-done .step-mark { background: var(--qs-success); }
.step-chip.step-done .step-label { color: #5f7d63; }
.step-chip.step-pending .step-mark { background: #d9a13c; }
.step-chip.step-pending .step-label { color: #a8762a; }
.step-chip.step-failed .step-mark { background: var(--qs-danger); }
.step-chip.step-failed .step-label { color: var(--qs-danger); }

.avatar-chat-btn {
	flex-shrink: 0;
	align-self: center;
	display: flex;
	align-items: center;
	justify-content: center;
	height: 68rpx;
	padding: 0 30rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--qs-brand) 0%, var(--qs-brand-deep) 100%);
	box-shadow: 0 10rpx 20rpx rgba(138, 75, 42, 0.22);
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.avatar-chat-btn:active {
	transform: scale(0.96);
	opacity: 0.9;
}

.avatar-chat-text {
	font-size: 25rpx;
	font-weight: 600;
	letter-spacing: 1rpx;
	color: #fffaf2;
}

/* 卡片底栏：删除 × 次要入口 */
.avatar-item-foot {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
	padding-top: 14rpx;
	border-top: 1rpx solid var(--vus-hairline);
}

.avatar-foot-del {
	display: inline-flex;
	align-items: center;
	gap: 6rpx;
	padding: 6rpx 4rpx;
}

.avatar-foot-del-text {
	font-size: 21rpx;
	letter-spacing: 1rpx;
	color: var(--qs-danger);
}

.avatar-foot-actions {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.avatar-foot-btn {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.05);
	border: 2rpx solid rgba(138, 75, 42, 0.16);
}

.avatar-foot-btn:active {
	background: rgba(138, 75, 42, 0.12);
}

.avatar-foot-btn-text {
	font-size: 21rpx;
	letter-spacing: 1rpx;
	color: var(--qs-brand);
}

.avatar-foot-qr {
	width: 30rpx;
	height: 30rpx;
	flex-shrink: 0;
	opacity: 0.82;
}

/* ---------- 底部提示 ---------- */
.avatar-tips {
	margin-top: 24rpx;
	padding: 20rpx 24rpx;
	text-align: center;
	border-radius: 22rpx;
	background: rgba(138, 75, 42, 0.06);
}

.avatar-tips-text {
	color: #69614f;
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
		padding: 16px 16px 12px;
		gap: 12px;
		border-radius: 16px;
	}

	.avatar-item-icon {
		width: 48px;
		height: 48px;
		border-radius: 12px;
	}

	.avatar-chat-btn {
		height: 34px;
		padding: 0 16px;
	}

	.avatar-chat-text {
		font-size: 13px;
	}

	.avatar-foot-btn {
		padding: 6px 12px;
		gap: 5px;
	}

	.avatar-foot-btn-text,
	.avatar-foot-del-text {
		font-size: 12px;
	}

	.avatar-foot-qr {
		width: 16px;
		height: 16px;
	}
}
/* #endif */

.avatar-item-name-row { flex-wrap: wrap; }
.avatar-item-name, .avatar-item-target { overflow-wrap: anywhere; }


</style>
