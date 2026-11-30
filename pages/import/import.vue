<template>
	<view class="imp-page">
		<view class="imp-shell">
			<!-- ============ 顶部归属人 ============ -->
			<view v-if="targetUser.uid" class="imp-target-bar">
				<image v-if="targetUser.avatar_display_url" class="imp-target-avatar"
					:src="targetUser.avatar_display_url" mode="aspectFill"></image>
				<view v-else class="imp-target-avatar imp-target-avatar-empty">
					<text class="imp-target-avatar-text">史</text>
				</view>
				<view class="imp-target-info">
					<text class="imp-target-name">{{ targetUser.nickname || '青史用户' }}</text>
					<view class="imp-target-meta">
						<text v-if="targetUser.gender_text" class="imp-target-chip">{{ targetUser.gender_text }}</text>
						<text v-if="targetUser.age_text" class="imp-target-chip">{{ targetUser.age_text }}</text>
					</view>
				</view>
				<text class="imp-target-label">本次录入给</text>
			</view>

			<!-- ============ 状态横幅 ============ -->
			<view v-if="sessionStatus === 'confirmed'" class="imp-banner imp-banner-locked">
				<text class="imp-banner-icon">🔒</text>
				<text class="imp-banner-text">已确认，AI 正在录入青史</text>
			</view>
			<view v-else-if="sessionStatus === 'done'" class="imp-banner imp-banner-done">
				<text class="imp-banner-icon">✅</text>
				<text class="imp-banner-text">已录入完成，可以关闭此页面</text>
			</view>
			<view v-else-if="loading" class="imp-banner imp-banner-loading">
				<view class="imp-spinner"></view>
				<text class="imp-banner-text">加载预览中…</text>
			</view>
			<view v-else-if="errorText" class="imp-banner imp-banner-error">
				<text class="imp-banner-icon">⚠️</text>
				<text class="imp-banner-text">{{ errorText }}</text>
			</view>
			<view v-else-if="!loading && plannedEvents.length === 0 && !discardGroup" class="imp-banner imp-banner-empty">
				<text class="imp-banner-icon">📭</text>
				<text class="imp-banner-text">暂无可预览的内容</text>
			</view>

			<!-- ============ 事件列表 ============ -->
			<template v-if="loaded">
				<view v-for="(ev, idx) in plannedEvents" :key="'ev-' + idx" class="imp-event-card"
					:class="{ 'is-open': ev._open }">
					<view class="imp-event-head" @click="toggleEvent(idx)">
						<text class="imp-event-num">#{{ idx + 1 }}</text>
						<input v-if="ev._editingTitle" class="imp-event-title-input" v-model="ev.title"
							placeholder="标题" @blur="ev._editingTitle = false" @confirm="ev._editingTitle = false" />
						<text v-else class="imp-event-title"
							@click.stop="ev._editingTitle = true">{{ ev.title || '（未命名）' }}</text>
						<text class="imp-event-chev">{{ ev._open ? '▲' : '▼' }}</text>
					</view>

					<view class="imp-event-meta-row">
						<text class="imp-event-date-chip" @click="editDate(idx)">{{ ev.startDate || '点选日期' }}</text>
						<text class="imp-event-tag-chip" @click="editTag(idx)">{{ ev.eventTag || '标签' }}</text>
						<text v-if="ev.merge_to_event_id" class="imp-event-merge-chip">🔗 合并到已有</text>
					</view>
					<text v-if="ev.classification_basis" class="imp-event-basis">📎 {{ ev.classification_basis }}</text>

					<view v-if="ev._open" class="imp-event-detail">
						<view v-if="ev.images && ev.images.length" class="imp-event-img-grid">
							<view v-for="(img, ii) in ev.images" :key="img.object_key + ii" class="imp-event-img-cell">
								<image class="imp-event-img" :src="img.signed_url" mode="aspectFill"
									@click.stop="previewImage(img.signed_url)"></image>
								<view class="imp-event-img-badge">
									<text class="imp-event-img-badge-text">#{{ ii + 1 }}</text>
								</view>
								<view class="imp-event-img-remove" @click.stop="removeImageFromEvent(idx, ii)">
									<text class="imp-event-img-remove-text">✕</text>
								</view>
							</view>
						</view>
						<view v-else class="imp-event-img-empty">
							<text class="imp-event-img-empty-text">（无图片）</text>
						</view>

						<textarea class="imp-event-textarea" v-model="ev.content" placeholder="正文描述"
							:maxlength="500" auto-height></textarea>
					</view>
				</view>

				<!-- ============ 废弃桶 ============ -->
				<view v-if="discardGroup && discardGroup.images && discardGroup.images.length" class="imp-discard">
					<view class="imp-discard-head" @click="discardGroup._open = !discardGroup._open">
						<text class="imp-discard-title">🗑️ 废弃桶 · {{ discardGroup.images.length }} 张</text>
						<text class="imp-discard-chev">{{ discardGroup._open ? '▲' : '▼' }}</text>
					</view>
					<view v-if="discardGroup._open" class="imp-discard-grid">
						<view v-for="(img, ii) in discardGroup.images" :key="'disc-' + ii" class="imp-event-img-cell">
							<image class="imp-event-img" :src="img.signed_url" mode="aspectFill"
								@click.stop="previewImage(img.signed_url)"></image>
							<view class="imp-event-img-badge">
								<text class="imp-event-img-badge-text">#{{ ii + 1 }}</text>
							</view>
							<view class="imp-event-img-restore" @click.stop="restoreImage(ii)">
								<text class="imp-event-img-restore-text">↩</text>
							</view>
						</view>
					</view>
				</view>
			</template>

			<!-- ============ 底部按钮 ============ -->
			<view v-if="loaded" class="imp-actions">
				<view class="imp-btn imp-btn-ghost" @click="loadPreview">
					<text class="imp-btn-text ghost">🔄 刷新</text>
				</view>
				<view class="imp-btn imp-btn-primary" :class="{ 'is-disabled': sessionStatus !== 'prepared' && sessionStatus !== 'waiting' }"
					@click="confirmImport">
					<text class="imp-btn-text">{{ confirmButtonText }}</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'

const sessionId = ref('')
const pluginToken = ref('')

const loading = ref(false)
const loaded = ref(false)
const errorText = ref('')
const sessionStatus = ref('') // waiting | prepared | confirmed | done
const plannedEvents = ref([])
const discardGroup = ref(null)
const targetUid = ref('')
const targetUser = ref({})

let statusPollTimer = null

// ============ 归属人资料 ============
async function loadTargetUser(uid) {
	if (!uid) return
	const user = await getUserinfo(uid)
	if (!user || !user.uid) return
	const birthDate = String(user.birth_date || user.birthday || '')
	let ageText = ''
	if (birthDate && /^\d{4}/.test(birthDate)) {
		const year = parseInt(birthDate.slice(0, 4), 10)
		if (year > 1900 && year < 2100) {
			ageText = `${new Date().getFullYear() - year}岁`
		}
	}
	const genderMap = { m: '男', f: '女', male: '男', female: '女' }
	const rawGender = String(user.gender || '').toLowerCase()
	const genderText = genderMap[rawGender] || (user.gender === 1 ? '男' : user.gender === 2 ? '女' : '')
	targetUser.value = {
		...user,
		gender_text: genderText,
		age_text: ageText,
	}
}

// ============ 预览加载 ============
async function loadPreview() {
	if (!sessionId.value) {
		errorText.value = '缺少 session_id 参数'
		return
	}
	loading.value = true
	loaded.value = false
	errorText.value = ''

	const body = { session_id: sessionId.value }
	if (pluginToken.value) body.token = pluginToken.value

	const res = await httpRequest('/import/prepare_read', body, {
		needAccessToken: false,
		autoRefreshAccessToken: false,
		showErrorToast: false,
		showServerErrorMessage: true,
	})

	loading.value = false

	if (!res || res.code !== 200 || !res.data) {
		errorText.value = res?.message || '加载预览失败'
		return
	}

	const data = res.data
	sessionStatus.value = String(data.status || data.session_status || 'prepared')

	// 处理 planned_events（剔除 discard_group）
	const allEvents = Array.isArray(data.planned_events) ? data.planned_events : []
	const normalEvents = allEvents.filter(ev => !ev.discard)
	const discardEv = allEvents.find(ev => ev.discard) || data.discard_group || null

	// 给事件加展开状态
	plannedEvents.value = normalEvents.map((ev, i) => ({
		...ev,
		_open: i === 0, // 默认展开第一个
		_editingTitle: false,
	}))

	discardGroup.value = discardEv ? { ...discardEv, _open: false } : null

	targetUid.value = String(data.target_uid || '')
	loadTargetUser(targetUid.value)

	loaded.value = true

	// 如果已经 confirmed 或 done，开始轮询状态
	if (sessionStatus.value === 'confirmed') {
		startStatusPolling()
	}
}

// ============ 编辑能力 ============
function toggleEvent(idx) {
	plannedEvents.value[idx]._open = !plannedEvents.value[idx]._open
}

function editDate(idx) {
	const ev = plannedEvents.value[idx]
	uni.showModal({
		title: '修改日期',
		editable: true,
		placeholderText: 'YYYY-MM-DD',
		content: ev.startDate || '',
		success: (r) => {
			if (r.confirm && r.content) {
				ev.startDate = r.content.trim()
			}
		},
	})
}

function editTag(idx) {
	const ev = plannedEvents.value[idx]
	uni.showModal({
		title: '修改标签',
		editable: true,
		content: ev.eventTag || '',
		success: (r) => {
			if (r.confirm && r.content) {
				ev.eventTag = r.content.trim()
			}
		},
	})
}

function removeImageFromEvent(eventIdx, imgIdx) {
	const ev = plannedEvents.value[eventIdx]
	if (!ev || !ev.images || !ev.images[imgIdx]) return
	const removed = ev.images.splice(imgIdx, 1)[0]
	if (!discardGroup.value) {
		discardGroup.value = { images: [], file_keys: [], discard: true, _open: false }
	}
	discardGroup.value.images.push(removed)
	if (removed.object_key) discardGroup.value.file_keys = discardGroup.value.file_keys || []
	if (removed.object_key && !discardGroup.value.file_keys.includes(removed.object_key)) {
		discardGroup.value.file_keys.push(removed.object_key)
	}
	uni.showToast({ title: '已移到废弃桶', icon: 'none' })
}

function restoreImage(imgIdx) {
	if (!discardGroup.value || !discardGroup.value.images || !discardGroup.value.images[imgIdx]) return
	const removed = discardGroup.value.images.splice(imgIdx, 1)[0]
	if (discardGroup.value.file_keys) {
		const ki = discardGroup.value.file_keys.indexOf(removed.object_key)
		if (ki >= 0) discardGroup.value.file_keys.splice(ki, 1)
	}
	if (plannedEvents.value.length > 0) {
		plannedEvents.value[0].images.unshift(removed)
	} else {
		plannedEvents.value.push({
			title: '未分类',
			startDate: new Date().toISOString().slice(0, 10),
			eventTag: 'memory',
			content: '',
			file_keys: [removed.object_key].filter(Boolean),
			images: [removed],
			_open: true,
			_editingTitle: false,
		})
	}
	uni.showToast({ title: '已恢复', icon: 'none' })
}

function previewImage(url) {
	if (!url) return
	uni.previewImage({ urls: [url], current: url })
}

// ============ 同步修改 ============
async function syncToBackend() {
	const planned_events = plannedEvents.value.map((ev) => {
		const ev_copy = { ...ev }
		ev_copy.file_keys = (ev.images || []).map((img) => img.object_key).filter(Boolean)
		delete ev_copy.images
		delete ev_copy._open
		delete ev_copy._editingTitle
		if (ev_copy.photos) {
			ev_copy.photos.forEach((p) => { delete p._metaOpen })
		}
		return ev_copy
	})
	const discard_copy = discardGroup.value ? { ...discardGroup.value } : null
	if (discard_copy) {
		discard_copy.file_keys = (discard_copy.images || []).map((img) => img.object_key).filter(Boolean)
		delete discard_copy.images
		delete discard_copy._open
	}
	const body = { session_id: sessionId.value, planned_events }
	if (discard_copy) body.discard_group = discard_copy
	const res = await httpRequest('/import/update', body, {
		needAccessToken: true,
		autoRefreshAccessToken: true,
		showErrorToast: false,
	})
	return res?.code === 200
}

// ============ 确认录入 ============
const confirmButtonText = computed(() => {
	const map = {
		waiting: '确认并录入青史',
		prepared: '确认并录入青史',
		confirmed: '已确认，等待 AI 录入',
		done: '已录入完成',
	}
	return map[sessionStatus.value] || '确认并录入青史'
})

async function confirmImport() {
	if (sessionStatus.value === 'confirmed' || sessionStatus.value === 'done') {
		return
	}
	uni.showModal({
		title: '确认录入',
		content: `共有 ${plannedEvents.value.length} 条事件${discardGroup.value ? `，${discardGroup.value.images.length} 张废弃` : ''}，确认后 AI 将写入青史。确定继续？`,
		success: async (r) => {
			if (!r.confirm) return
			uni.showLoading({ title: '同步并确认', mask: true })
			await syncToBackend()
			const res = await httpRequest('/import/confirm', {
				session_id: sessionId.value,
			}, {
				needAccessToken: true,
				autoRefreshAccessToken: true,
				showErrorToast: false,
			})
			uni.hideLoading()
			if (res && res.code === 200) {
				sessionStatus.value = 'confirmed'
				uni.showToast({ title: '已确认', icon: 'success' })
				startStatusPolling()
			} else {
				uni.showToast({ title: res?.message || '确认失败', icon: 'none' })
			}
		},
	})
}

// ============ 轮询状态 ============
function startStatusPolling() {
	stopStatusPolling()
	pollStatus()
	statusPollTimer = setInterval(pollStatus, 5000)
}

function stopStatusPolling() {
	if (statusPollTimer) {
		clearInterval(statusPollTimer)
		statusPollTimer = null
	}
}

async function pollStatus() {
	const res = await httpRequest('/import/status', {
		session_id: sessionId.value,
	}, {
		needAccessToken: true,
		autoRefreshAccessToken: true,
		showErrorToast: false,
	})
	if (res && res.code === 200 && res.data) {
		const newStatus = String(res.data.status || res.data.session_status || '')
		if (newStatus) {
			sessionStatus.value = newStatus
			if (newStatus === 'done' || newStatus === 'failed' || newStatus === 'canceled') {
				stopStatusPolling()
			}
		}
	}
}

// ============ 生命周期 ============
onLoad((options = {}) => {
	const sid = String(options.sid || '').trim()
	const token = String(options.t || '').trim()
	const oauth = String(options.a || '').trim()
	sessionId.value = sid
	pluginToken.value = token
	// 🔴 修复：URL 参数 a= 是 OAuth2 access_token（给后续 getUserinfo 等接口用）
	// URL 参数 t= 是 phone_token（只给 prepare_read 用），绝对不能存成 access_token！
	if (oauth) {
		uni.setStorageSync(APP_CONFIG.storageKeys.accessToken, oauth)
	}
	if (!sid) {
		errorText.value = '缺少 session_id 参数'
		return
	}
	loadPreview()
})

onUnload(() => {
	stopStatusPolling()
})
</script>

<style scoped>
/* ==================== 基础容器 ==================== */
.imp-page {
	min-height: 100vh;
	padding: 24rpx 20rpx 120rpx;
	box-sizing: border-box;
	background: linear-gradient(180deg, #fbf6ea 0%, #f4ead6 100%);
}

.imp-shell {
	max-width: 1200px;
	margin: 0 auto;
}

/* ==================== 顶部归属人 ==================== */
.imp-target-bar {
	display: flex;
	align-items: center;
	gap: 18rpx;
	padding: 24rpx 22rpx;
	background: linear-gradient(135deg, #fffdf8 0%, #faf0dc 100%);
	border-radius: 20rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 4rpx 16rpx rgba(138, 109, 59, 0.08);
	margin-bottom: 20rpx;
}

.imp-target-avatar {
	width: 84rpx;
	height: 84rpx;
	border-radius: 50%;
	background: #efe3cf;
	flex-shrink: 0;
}

.imp-target-avatar-empty {
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, #b66234, #8a4b2a);
}

.imp-target-avatar-text {
	color: #fff7ea;
	font-size: 28rpx;
	font-weight: 700;
}

.imp-target-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.imp-target-name {
	font-size: 28rpx;
	font-weight: 700;
	color: #3a2d1a;
}

.imp-target-meta {
	display: flex;
	gap: 10rpx;
	flex-wrap: wrap;
}

.imp-target-chip {
	font-size: 20rpx;
	color: #6f5838;
	background: rgba(138, 109, 59, 0.1);
	padding: 2rpx 14rpx;
	border-radius: 20rpx;
}

.imp-target-label {
	font-size: 20rpx;
	color: #8a6d3b;
}

/* ==================== 状态横幅 ==================== */
.imp-banner {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	margin-bottom: 20rpx;
}

.imp-banner-icon {
	font-size: 32rpx;
}

.imp-banner-text {
	font-size: 24rpx;
	font-weight: 600;
}

.imp-banner-locked {
	background: rgba(182, 98, 52, 0.12);
}

.imp-banner-done {
	background: rgba(78, 122, 75, 0.12);
}

.imp-banner-loading {
	background: rgba(74, 158, 255, 0.08);
}

.imp-banner-error {
	background: rgba(192, 57, 43, 0.12);
}

.imp-banner-empty {
	background: rgba(138, 109, 59, 0.08);
}

.imp-spinner {
	width: 28rpx;
	height: 28rpx;
	border: 3rpx solid #e8dfc8;
	border-top-color: #4a9eff;
	border-radius: 50%;
	animation: imp-spin 0.8s linear infinite;
}

@keyframes imp-spin {
	to { transform: rotate(360deg); }
}

/* ==================== 事件卡片 ==================== */
.imp-event-card {
	background: #fffdf8;
	border-radius: 16rpx;
	margin-bottom: 16rpx;
	box-shadow: 0 2rpx 10rpx rgba(138, 109, 59, 0.08);
	overflow: hidden;
	border: 2rpx solid rgba(138, 109, 59, 0.06);
}

.imp-event-head {
	display: flex;
	align-items: center;
	padding: 22rpx 24rpx;
	cursor: pointer;
	gap: 12rpx;
}

.imp-event-num {
	font-size: 22rpx;
	font-weight: 700;
	color: #b66234;
	background: rgba(182, 98, 52, 0.12);
	padding: 2rpx 12rpx;
	border-radius: 10rpx;
}

.imp-event-title {
	flex: 1;
	font-size: 28rpx;
	font-weight: 600;
	color: #3a2d1a;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.imp-event-title-input {
	flex: 1;
	font-size: 28rpx;
	font-weight: 600;
	color: #3a2d1a;
	background: rgba(138, 109, 59, 0.06);
	padding: 4rpx 12rpx;
	border-radius: 8rpx;
}

.imp-event-chev {
	font-size: 18rpx;
	color: #999;
}

.imp-event-meta-row {
	display: flex;
	gap: 8rpx;
	padding: 0 24rpx 12rpx;
	flex-wrap: wrap;
}

.imp-event-date-chip,
.imp-event-tag-chip,
.imp-event-merge-chip {
	font-size: 20rpx;
	padding: 2rpx 14rpx;
	border-radius: 20rpx;
}

.imp-event-date-chip {
	background: #f0ead8;
	color: #6f5838;
}

.imp-event-tag-chip {
	background: rgba(74, 158, 255, 0.1);
	color: #3b7dd8;
}

.imp-event-merge-chip {
	background: rgba(255, 159, 64, 0.15);
	color: #e67e22;
}

.imp-event-basis {
	font-size: 22rpx;
	color: #888;
	padding: 0 24rpx 12rpx;
	display: block;
	line-height: 1.5;
}

.imp-event-detail {
	padding: 8rpx 24rpx 24rpx;
	border-top: 2rpx solid rgba(138, 109, 59, 0.08);
}

.imp-event-img-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 8rpx;
	margin-bottom: 16rpx;
}

.imp-event-img-cell {
	width: calc(25% - 6rpx);
	position: relative;
	aspect-ratio: 1;
}

.imp-event-img {
	width: 100%;
	height: 100%;
	border-radius: 10rpx;
	background: #f5f0e6;
}

.imp-event-img-badge {
	position: absolute;
	top: 4rpx;
	left: 4rpx;
	background: rgba(0, 0, 0, 0.55);
	padding: 0 8rpx;
	border-radius: 10rpx;
}

.imp-event-img-badge-text {
	font-size: 18rpx;
	color: #fff;
	font-weight: 600;
}

.imp-event-img-remove,
.imp-event-img-restore {
	position: absolute;
	top: 4rpx;
	right: 4rpx;
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
}

.imp-event-img-remove {
	background: rgba(231, 76, 60, 0.85);
}

.imp-event-img-restore {
	background: rgba(46, 204, 113, 0.85);
}

.imp-event-img-remove-text,
.imp-event-img-restore-text {
	font-size: 22rpx;
	color: #fff;
	font-weight: 700;
}

.imp-event-img-empty {
	text-align: center;
	padding: 20rpx 0;
	margin-bottom: 12rpx;
}

.imp-event-img-empty-text {
	font-size: 22rpx;
	color: #aaa;
}

.imp-event-textarea {
	width: 100%;
	box-sizing: border-box;
	padding: 12rpx 16rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 12rpx;
	font-size: 26rpx;
	background: rgba(138, 109, 59, 0.04);
	line-height: 1.6;
	min-height: 120rpx;
}

/* ==================== 废弃桶 ==================== */
.imp-discard {
	background: #fff8f0;
	border: 2rpx dashed #e67e22;
	border-radius: 16rpx;
	margin-bottom: 20rpx;
	overflow: hidden;
}

.imp-discard-head {
	display: flex;
	align-items: center;
	padding: 20rpx 24rpx;
	gap: 8rpx;
}

.imp-discard-title {
	flex: 1;
	font-size: 26rpx;
	font-weight: 600;
	color: #e67e22;
}

.imp-discard-chev {
	font-size: 18rpx;
	color: #999;
}

.imp-discard-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 8rpx;
	padding: 0 24rpx 24rpx;
}

.imp-discard-grid .imp-event-img-cell {
	width: calc(25% - 6rpx);
}

/* ==================== 底部按钮 ==================== */
.imp-actions {
	position: fixed;
	left: 0;
	right: 0;
	bottom: 0;
	display: flex;
	gap: 16rpx;
	padding: 20rpx 24rpx calc(20rpx + env(safe-area-inset-bottom));
	background: linear-gradient(to top, rgba(251, 246, 234, 0.98), rgba(251, 246, 234, 0.9));
	backdrop-filter: blur(12px);
	z-index: 100;
}

.imp-btn {
	flex: 1;
	height: 88rpx;
	border-radius: 999rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.imp-btn-primary {
	background: linear-gradient(160deg, #9a5a33 0%, #8a4b2a 55%, #6f3a1f 100%);
	box-shadow: 0 8rpx 20rpx rgba(138, 75, 42, 0.3);
}

.imp-btn-ghost {
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.2);
}

.imp-btn.is-disabled {
	opacity: 0.45;
	pointer-events: none;
}

.imp-btn-text {
	font-size: 28rpx;
	font-weight: 700;
	color: #fff8ed;
}

.imp-btn-text.ghost {
	color: #6f3a1f;
}

/* ==================== 桌面端适配 ==================== */
/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.imp-page {
		padding: 28px 32px 100px;
	}

	.imp-target-bar {
		padding: 20px 22px;
		border-radius: 14px;
		gap: 14px;
	}

	.imp-target-avatar {
		width: 52px;
		height: 52px;
	}

	.imp-target-name {
		font-size: 16px;
	}

	.imp-target-chip,
	.imp-target-label {
		font-size: 12px;
	}

	.imp-banner {
		padding: 14px 18px;
		border-radius: 12px;
	}

	.imp-banner-text {
		font-size: 13px;
	}

	.imp-spinner {
		width: 16px;
		height: 16px;
		border-width: 2px;
	}

	.imp-event-card {
		border-radius: 12px;
		margin-bottom: 12px;
	}

	.imp-event-head {
		padding: 14px 18px;
	}

	.imp-event-num {
		font-size: 12px;
	}

	.imp-event-title,
	.imp-event-title-input {
		font-size: 15px;
	}

	.imp-event-meta-row {
		padding: 0 18px 8px;
	}

	.imp-event-date-chip,
	.imp-event-tag-chip,
	.imp-event-merge-chip {
		font-size: 11px;
	}

	.imp-event-detail {
		padding: 8px 18px 18px;
	}

	.imp-event-img-cell {
		width: calc(20% - 8px);
	}

	.imp-event-textarea {
		font-size: 14px;
		padding: 8px 12px;
		border-radius: 8px;
		min-height: 60px;
	}

	.imp-discard {
		border-radius: 12px;
		margin-bottom: 16px;
	}

	.imp-discard-head {
		padding: 12px 18px;
	}

	.imp-discard-title {
		font-size: 14px;
	}

	.imp-actions {
		position: fixed;
		left: 50%;
		transform: translateX(-50%);
		max-width: 560px;
		padding: 14px 20px;
		border-radius: 28px;
		margin: 0 auto;
		bottom: 24px;
	}

	.imp-btn {
		height: 46px;
	}

	.imp-btn-text {
		font-size: 15px;
	}
}
/* #endif */
</style>
