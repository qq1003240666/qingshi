<template>
	<view class="imp-page">
		<view class="imp-shell">

			<!-- ============ 顶部：归属人卡 ============ -->
			<view v-if="targetUser.uid" class="imp-hero-card">
				<view class="imp-hero-avatar-wrap">
					<image v-if="targetUser.avatar_display_url" class="imp-hero-avatar"
						:src="targetUser.avatar_display_url" mode="aspectFill"></image>
					<view v-else class="imp-hero-avatar imp-hero-avatar-empty">
						<text class="imp-hero-avatar-text">史</text>
					</view>
				</view>
				<view class="imp-hero-body">
					<view class="imp-hero-label">本次录入归属</view>
					<view class="imp-hero-name">{{ targetUser.nickname || '青史用户' }}</view>
					<view class="imp-hero-meta">
						<text v-if="targetUser.gender_text" class="imp-chip">{{ targetUser.gender_text }}</text>
						<text v-if="targetUser.age_text" class="imp-chip">{{ targetUser.age_text }}</text>
						<text class="imp-chip imp-chip-count">{{ plannedEvents.length }} 条事件</text>
					</view>
				</view>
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

			<!-- ============ 事件卡片区 ============ -->
			<view v-if="loaded && plannedEvents.length > 0" class="imp-grid">
				<view v-for="(ev, idx) in plannedEvents" :key="'ev-' + idx" class="imp-event-card"
					:class="{ 'is-stage': ev.isStage, 'is-compact': !ev._open }">

					<!-- 卡片头部 -->
					<view class="imp-card-head" @click="toggleEvent(idx)">
						<view class="imp-card-head-left">
							<view class="imp-stage-badge" :class="{ 'is-stage': ev.isStage }">
								{{ ev.isStage ? '时期' : '事件' }}
							</view>
							<text class="imp-card-num">#{{ idx + 1 }}</text>
						</view>
						<view class="imp-card-head-right">
							<image v-if="getTagIcon(ev.eventTag)" class="imp-tag-icon"
								:src="getTagIcon(ev.eventTag)" mode="aspectFit"></image>
							<text class="imp-tag-label" :style="{ color: getTagColor(ev.eventTag) }">
								{{ getTagLabel(ev.eventTag) || '记录' }}
							</text>
							<text class="imp-card-chev">{{ ev._open ? '▲' : '▼' }}</text>
						</view>
					</view>

					<!-- 卡片标题（可点编辑） -->
					<view class="imp-card-title-row">
						<input v-if="ev._editingTitle" class="imp-card-title-input" v-model="ev.title"
							placeholder="事件标题" @blur="ev._editingTitle = false" @confirm="ev._editingTitle = false" />
						<text v-else class="imp-card-title" @click.stop="ev._editingTitle = true">
							{{ ev.title || '（未命名）' }}
						</text>
					</view>

					<!-- 日期行 -->
					<view class="imp-card-date-row">
						<view class="imp-date-chip" @click="editDate(idx, 'start')">
							<text class="imp-date-icon">📅</text>
							<text class="imp-date-text">{{ ev.startDate || '开始日期' }}</text>
						</view>
						<view v-if="ev.isStage && ev.endDate" class="imp-date-sep">
							<text class="imp-date-sep-text">→</text>
						</view>
						<view v-if="ev.isStage" class="imp-date-chip" @click="editDate(idx, 'end')">
							<text class="imp-date-icon">🏁</text>
							<text class="imp-date-text">{{ ev.endDate || '结束日期' }}</text>
						</view>
						<view v-if="ev.isStage" class="imp-stage-toggle"
							@click="ev.isStage = false">
							<text class="imp-stage-toggle-text">取消时期</text>
						</view>
						<view v-else class="imp-stage-toggle imp-stage-toggle-on"
							@click="ev.isStage = true">
							<text class="imp-stage-toggle-text">设为时期</text>
						</view>
					</view>

					<!-- 标签选择器（只在展开时显示） -->
					<view v-if="ev._open" class="imp-tag-picker">
						<view v-for="opt in TAG_OPTIONS" :key="opt.value" class="imp-tag-pill"
							:class="{ 'is-active': ev.eventTag === opt.value }"
							:style="{ borderColor: ev.eventTag === opt.value ? getTagColor(opt.value) : '', background: ev.eventTag === opt.value ? getTagSoftBg(opt.value) : '' }"
							@click.stop="ev.eventTag = opt.value">
							<image v-if="opt.icon" class="imp-tag-pill-icon" :src="opt.icon" mode="aspectFit"></image>
							<text class="imp-tag-pill-text" :style="{ color: ev.eventTag === opt.value ? getTagColor(opt.value) : '' }">
								{{ opt.label }}
							</text>
						</view>
					</view>

					<!-- 图片网格（展开时） -->
					<view v-if="ev._open" class="imp-card-img-section">
						<view v-if="ev.images && ev.images.length" class="imp-img-grid">
							<view v-for="(img, ii) in ev.images" :key="img.object_key + ii" class="imp-img-cell">
								<image class="imp-img" :src="img.signed_url || img.url" mode="aspectFill"
									@click.stop="previewImage(img.signed_url || img.url)"></image>
								<view class="imp-img-badge">
									<text class="imp-img-badge-text">{{ ii + 1 }}</text>
								</view>
								<view class="imp-img-remove" @click.stop="removeImageFromEvent(idx, ii)">
									<text class="imp-img-remove-text">✕</text>
								</view>
							</view>
						</view>
						<view v-else class="imp-img-empty">
							<text class="imp-img-empty-text">（无图片）</text>
						</view>
					</view>

					<!-- 正文（展开时） -->
					<view v-if="ev._open" class="imp-card-text-section">
						<textarea class="imp-textarea" v-model="ev.content" placeholder="描述这段经历…"
							:maxlength="500" auto-height></textarea>
					</view>

					<!-- 收起时的图片缩略条 -->
					<view v-if="!ev._open && ev.images && ev.images.length" class="imp-card-thumb-row">
						<image v-for="(img, ii) in ev.images.slice(0, 5)" :key="'thumb-' + ii" class="imp-card-thumb"
							:src="img.signed_url || img.url" mode="aspectFill"></image>
						<view v-if="ev.images.length > 5" class="imp-card-thumb-more">
							<text class="imp-card-thumb-more-text">+{{ ev.images.length - 5 }}</text>
						</view>
					</view>
				</view>
			</view>

			<!-- ============ 废弃桶 ============ -->
			<view v-if="loaded && discardGroup && discardGroup.images && discardGroup.images.length" class="imp-discard">
				<view class="imp-discard-head" @click="discardGroup._open = !discardGroup._open">
					<text class="imp-discard-title">🗑️ 废弃桶 · {{ discardGroup.images.length }} 张</text>
					<text class="imp-discard-chev">{{ discardGroup._open ? '▲' : '▼' }}</text>
				</view>
				<view v-if="discardGroup._open" class="imp-discard-grid">
					<view v-for="(img, ii) in discardGroup.images" :key="'disc-' + ii" class="imp-img-cell">
						<image class="imp-img" :src="img.signed_url || img.url" mode="aspectFill"
							@click.stop="previewImage(img.signed_url || img.url)"></image>
						<view class="imp-img-restore" @click.stop="restoreImage(ii)">
							<text class="imp-img-restore-text">↩ 恢复</text>
						</view>
					</view>
				</view>
			</view>

			<!-- ============ 空状态 ============ -->
			<view v-if="loaded && plannedEvents.length === 0 && !discardGroup" class="imp-empty">
				<text class="imp-empty-icon">📭</text>
				<text class="imp-empty-text">暂无可预览的内容</text>
			</view>

			<!-- ============ 底部固定按钮 ============ -->
			<view v-if="loaded" class="imp-bottom-bar">
				<view class="imp-bottom-inner">
					<view class="imp-btn imp-btn-ghost" @click="loadPreview">
						<text class="imp-btn-text ghost">🔄 刷新预览</text>
					</view>
					<view class="imp-btn imp-btn-primary"
						:class="{ 'is-disabled': sessionStatus !== 'prepared' && sessionStatus !== 'waiting' }"
						@click="confirmImport">
						<text class="imp-btn-text">{{ confirmButtonText }}</text>
					</view>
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
import { CAREER_EVENT_TAG_OPTIONS, getCareerTagLabel, getCareerTagIcon, getCareerLabelTheme }
	from '@/pages/career/useCareerDisplay'

const TAG_OPTIONS = CAREER_EVENT_TAG_OPTIONS

const sessionId = ref('')
const pluginToken = ref('')
const loading = ref(false)
const loaded = ref(false)
const errorText = ref('')
const sessionStatus = ref('')
const plannedEvents = ref([])
const discardGroup = ref(null)
const targetUid = ref('')
const targetUser = ref({})

let statusPollTimer = null

// ============ Tag 映射 ============
function getTagLabel(tag) { return getCareerTagLabel(tag) }
function getTagIcon(tag) { return getCareerTagIcon(tag) }
function getTagColor(tag) { return getCareerLabelTheme(tag)?.primary || '#6f8f52' }
function getTagSoftBg(tag) { return getCareerLabelTheme(tag)?.softBg || 'rgba(111,143,82,0.14)' }

// ============ 归属人 ============
async function loadTargetUser(uid) {
	if (!uid) return
	const user = await getUserinfo(uid)
	if (!user || !user.uid) return
	const birthDate = String(user.birth_date || user.birthday || '')
	let ageText = ''
	if (birthDate && /^\d{4}/.test(birthDate)) {
		const year = parseInt(birthDate.slice(0, 4), 10)
		if (year > 1900 && year < 2100) ageText = `${new Date().getFullYear() - year}岁`
	}
	const genderMap = { m: '男', f: '女', male: '男', female: '女' }
	const rawGender = String(user.gender || '').toLowerCase()
	const genderText = genderMap[rawGender] || (user.gender === 1 ? '男' : user.gender === 2 ? '女' : '')
	targetUser.value = { ...user, gender_text: genderText, age_text: ageText }
}

// ============ 加载预览 ============
async function loadPreview() {
	if (!sessionId.value) { errorText.value = '缺少 session_id 参数'; return }
	loading.value = true; loaded.value = false; errorText.value = ''
	const body = { session_id: sessionId.value }
	if (pluginToken.value) body.token = pluginToken.value
	const res = await httpRequest('/import/prepare_read', body, {
		needAccessToken: false, autoRefreshAccessToken: false, showErrorToast: false, showServerErrorMessage: true,
	})
	loading.value = false
	if (!res || res.code !== 200 || !res.data) { errorText.value = res?.message || '加载预览失败'; return }
	const data = res.data
	sessionStatus.value = String(data.status || data.session_status || 'prepared')
	const allEvents = Array.isArray(data.planned_events) ? data.planned_events : []
	const normalEvents = allEvents.filter(ev => !ev.discard)
	const discardEv = allEvents.find(ev => ev.discard) || data.discard_group || null

	// 归一化字段：补 isStage、兼容旧字段名
	plannedEvents.value = normalEvents.map((ev, i) => ({
		title: String(ev.title || ev.description || '').trim() || '（未命名）',
		content: String(ev.content || ev.desc || ev.description || ''),
		startDate: String(ev.startDate || ev.start_date || ev.date || ''),
		endDate: String(ev.endDate || ev.end_date || ''),
		eventTag: String(ev.eventTag || ev.event_tag || 'record'),
		isStage: Boolean(ev.isStage || ev.is_stage || (ev.startDate && ev.endDate && ev.startDate !== ev.endDate)),
		file_keys: Array.isArray(ev.file_keys) ? ev.file_keys : [],
		images: Array.isArray(ev.images) ? ev.images : [],
		photos: Array.isArray(ev.photos) ? ev.photos : [],
		_open: i === 0,
		_editingTitle: false,
	}))

	discardGroup.value = discardEv ? { ...discardEv, _open: false } : null
	targetUid.value = String(data.person_uid || data.target_uid || data.uid || '')
	loadTargetUser(targetUid.value)
	loaded.value = true
	if (sessionStatus.value === 'confirmed') startStatusPolling()
}

// ============ 编辑 ============
function toggleEvent(idx) { plannedEvents.value[idx]._open = !plannedEvents.value[idx]._open }

function editDate(idx, which) {
	const ev = plannedEvents.value[idx]
	const field = which === 'end' ? 'endDate' : 'startDate'
	const placeholder = which === 'end' ? 'YYYY-MM-DD（可选）' : 'YYYY-MM-DD'
	uni.showModal({
		title: which === 'end' ? '修改结束日期' : '修改开始日期',
		editable: true, placeholderText: placeholder, content: ev[field] || '',
		success: (r) => { if (r.confirm) ev[field] = r.content?.trim() || '' },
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
	if (removed.object_key) {
		if (!discardGroup.value.file_keys) discardGroup.value.file_keys = []
		if (!discardGroup.value.file_keys.includes(removed.object_key)) {
			discardGroup.value.file_keys.push(removed.object_key)
		}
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
			title: '未分类', startDate: new Date().toISOString().slice(0, 10),
			eventTag: 'memory', content: '', isStage: false,
			file_keys: [removed.object_key].filter(Boolean), images: [removed],
			_open: true, _editingTitle: false,
		})
	}
	uni.showToast({ title: '已恢复', icon: 'none' })
}

function previewImage(url) { if (url) uni.previewImage({ urls: [url], current: url }) }

// ============ 同步 ============
async function syncToBackend() {
	const planned_events = plannedEvents.value.map((ev) => {
		const ev_copy = { ...ev }
		ev_copy.file_keys = (ev.images || []).map((img) => img.object_key).filter(Boolean)
		delete ev_copy.images; delete ev_copy._open; delete ev_copy._editingTitle
		if (ev_copy.photos) ev_copy.photos.forEach((p) => { delete p._metaOpen })
		return ev_copy
	})
	const discard_copy = discardGroup.value ? { ...discardGroup.value } : null
	if (discard_copy) {
		discard_copy.file_keys = (discard_copy.images || []).map((img) => img.object_key).filter(Boolean)
		delete discard_copy.images; delete discard_copy._open
	}
	const body = { session_id: sessionId.value, planned_events }
	if (discard_copy) body.discard_group = discard_copy
	const res = await httpRequest('/import/update', body, {
		needAccessToken: true, autoRefreshAccessToken: true, showErrorToast: false,
	})
	return res?.code === 200
}

// ============ 确认 ============
const confirmButtonText = computed(() => ({
	waiting: '确认并录入青史',
	prepared: '确认并录入青史',
	confirmed: '已确认，等待 AI 录入',
	done: '已录入完成',
}[sessionStatus.value] || '确认并录入青史'))

async function confirmImport() {
	if (sessionStatus.value === 'confirmed' || sessionStatus.value === 'done') return
	uni.showModal({
		title: '确认录入',
		content: `共有 ${plannedEvents.value.length} 条事件${discardGroup.value ? `，${discardGroup.value.images.length} 张废弃` : ''}，确认后 AI 将写入青史。确定继续？`,
		success: async (r) => {
			if (!r.confirm) return
			uni.showLoading({ title: '同步并确认', mask: true })
			await syncToBackend()
			const res = await httpRequest('/import/confirm', { session_id: sessionId.value }, {
				needAccessToken: true, autoRefreshAccessToken: true, showErrorToast: false,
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

// ============ 轮询 ============
function startStatusPolling() {
	stopStatusPolling(); pollStatus()
	statusPollTimer = setInterval(pollStatus, 5000)
}
function stopStatusPolling() {
	if (statusPollTimer) { clearInterval(statusPollTimer); statusPollTimer = null }
}
async function pollStatus() {
	const res = await httpRequest('/import/status', { session_id: sessionId.value }, {
		needAccessToken: true, autoRefreshAccessToken: true, showErrorToast: false,
	})
	if (res && res.code === 200 && res.data) {
		const ns = String(res.data.status || res.data.session_status || '')
		if (ns) {
			sessionStatus.value = ns
			if (['done', 'failed', 'canceled'].includes(ns)) stopStatusPolling()
		}
	}
}

// ============ 生命周期 ============
onLoad((options = {}) => {
	const sid = String(options.sid || '').trim()
	const token = String(options.t || '').trim()
	const oauth = String(options.a || '').trim()
	const refresh = String(options.r || '').trim()
	const uid = String(options.u || '').trim()
	sessionId.value = sid; pluginToken.value = token
	// 🔴 三个都要存：access_token / refresh_token / my_uid
	// request.js 的 autoRefreshAccessToken 需要 refresh_token 来续约
	if (oauth) uni.setStorageSync(APP_CONFIG.storageKeys.accessToken, oauth)
	if (refresh) uni.setStorageSync(APP_CONFIG.storageKeys.refreshToken, refresh)
	if (uid) uni.setStorageSync(APP_CONFIG.storageKeys.myUid, uid)
	if (!sid) { errorText.value = '缺少 session_id 参数'; return }
	loadPreview()
})
onUnload(() => stopStatusPolling())
</script>

<style scoped>
/* ==================== 基础容器 ==================== */
.imp-page {
	min-height: 100vh;
	padding: 32rpx 24rpx 180rpx;
	box-sizing: border-box;
	background: linear-gradient(180deg, #fbf6ea 0%, #f4ead6 100%);
}
.imp-shell { max-width: 1280px; margin: 0 auto; }

/* ==================== Hero 归属人卡 ==================== */
.imp-hero-card {
	display: flex; align-items: center; gap: 24rpx;
	padding: 32rpx 28rpx;
	background: linear-gradient(135deg, #fffdf8 0%, #faf0dc 100%);
	border-radius: 24rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 6rpx 20rpx rgba(138, 109, 59, 0.1);
	margin-bottom: 28rpx;
}
.imp-hero-avatar-wrap { flex-shrink: 0; }
.imp-hero-avatar { width: 96rpx; height: 96rpx; border-radius: 50%; background: #efe3cf; }
.imp-hero-avatar-empty {
	display: flex; align-items: center; justify-content: center;
	background: linear-gradient(135deg, #b66234, #8a4b2a);
}
.imp-hero-avatar-text { color: #fff7ea; font-size: 32rpx; font-weight: 700; }
.imp-hero-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 8rpx; }
.imp-hero-label { font-size: 22rpx; color: #8a6d3b; letter-spacing: 2rpx; }
.imp-hero-name { font-size: 34rpx; font-weight: 700; color: #3a2d1a; }
.imp-hero-meta { display: flex; gap: 10rpx; flex-wrap: wrap; }
.imp-chip {
	font-size: 22rpx; color: #6f5838;
	background: rgba(138, 109, 59, 0.1);
	padding: 4rpx 16rpx; border-radius: 20rpx;
}
.imp-chip-count {
	color: #fff; background: linear-gradient(135deg, #8a6d3b, #6e5428);
	font-weight: 600;
}

/* ==================== 状态横幅 ==================== */
.imp-banner {
	display: flex; align-items: center; gap: 14rpx;
	padding: 24rpx 28rpx; border-radius: 20rpx; margin-bottom: 24rpx;
}
.imp-banner-locked { background: rgba(217, 122, 95, 0.12); border: 2rpx solid rgba(217, 122, 95, 0.25); color: #b55f46; }
.imp-banner-done { background: rgba(75, 154, 120, 0.12); border: 2rpx solid rgba(75, 154, 120, 0.25); color: #34785a; }
.imp-banner-loading { background: rgba(84, 118, 185, 0.1); border: 2rpx solid rgba(84, 118, 185, 0.25); color: #3f5f9b; }
.imp-banner-error { background: rgba(184, 92, 77, 0.1); border: 2rpx solid rgba(184, 92, 77, 0.25); color: #954437; }
.imp-banner-icon { font-size: 32rpx; }
.imp-banner-text { font-size: 26rpx; font-weight: 500; }
.imp-spinner {
	width: 28rpx; height: 28rpx; border: 3rpx solid rgba(84, 118, 185, 0.3);
	border-top-color: #3f5f9b; border-radius: 50%; animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* ==================== 事件网格 ==================== */
.imp-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(560rpx, 1fr));
	gap: 24rpx;
}

/* ==================== 事件卡片 ==================== */
.imp-event-card {
	background: #fffdf8;
	border-radius: 20rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	box-shadow: 0 4rpx 16rpx rgba(138, 109, 59, 0.06);
	overflow: hidden;
	transition: box-shadow 0.2s;
}
.imp-event-card.is-stage {
	border-color: rgba(138, 109, 59, 0.25);
	background: linear-gradient(180deg, #fffdf8 0%, #faf5eb 100%);
}
.imp-event-card.is-compact {
	box-shadow: 0 2rpx 8rpx rgba(138, 109, 59, 0.04);
}

/* 卡片头部 */
.imp-card-head {
	display: flex; align-items: center; justify-content: space-between;
	padding: 20rpx 24rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0.06) 0%, transparent 100%);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.08);
}
.imp-card-head-left { display: flex; align-items: center; gap: 12rpx; }
.imp-stage-badge {
	font-size: 20rpx; font-weight: 600;
	color: #6f5838;
	background: rgba(138, 109, 59, 0.12);
	padding: 4rpx 14rpx; border-radius: 16rpx;
}
.imp-stage-badge.is-stage {
	color: #8a4b2a;
	background: linear-gradient(135deg, rgba(182, 98, 52, 0.15), rgba(138, 75, 42, 0.1));
	border: 1rpx solid rgba(182, 98, 52, 0.25);
}
.imp-card-num { font-size: 22rpx; color: #8a6d3b; font-weight: 600; }
.imp-card-head-right { display: flex; align-items: center; gap: 8rpx; }
.imp-tag-icon { width: 28rpx; height: 28rpx; }
.imp-tag-label { font-size: 22rpx; font-weight: 600; }
.imp-card-chev { font-size: 20rpx; color: #8a6d3b; margin-left: 8rpx; }

/* 标题行 */
.imp-card-title-row { padding: 16rpx 24rpx 4rpx; }
.imp-card-title {
	font-size: 30rpx; font-weight: 700; color: #3a2d1a;
	line-height: 1.4;
	display: block;
}
.imp-card-title-input {
	font-size: 30rpx; font-weight: 700; color: #3a2d1a;
	background: transparent; border: none; outline: none;
	width: 100%; padding: 0;
}

/* 日期行 */
.imp-card-date-row {
	display: flex; align-items: center; gap: 12rpx;
	padding: 8rpx 24rpx 16rpx; flex-wrap: wrap;
}
.imp-date-chip {
	display: flex; align-items: center; gap: 6rpx;
	font-size: 22rpx; color: #5f4575;
	background: rgba(94, 157, 141, 0.12);
	padding: 6rpx 14rpx; border-radius: 14rpx;
}
.imp-date-icon { font-size: 18rpx; }
.imp-date-sep { color: #8a6d3b; font-size: 22rpx; }
.imp-stage-toggle {
	font-size: 20rpx; color: #8a6d3b;
	padding: 6rpx 14rpx; border-radius: 14rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.3);
	background: transparent;
}
.imp-stage-toggle-on {
	color: #b66234; border-color: rgba(182, 98, 52, 0.4);
	background: rgba(182, 98, 52, 0.08);
}
.imp-stage-toggle-text { font-size: 20rpx; }

/* Tag 选择器 */
.imp-tag-picker {
	display: flex; flex-wrap: wrap; gap: 10rpx;
	padding: 8rpx 24rpx 16rpx;
	border-top: 1rpx solid rgba(138, 109, 59, 0.06);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.06);
}
.imp-tag-pill {
	display: flex; align-items: center; gap: 6rpx;
	font-size: 22rpx; color: #6f5838;
	border: 1rpx solid rgba(138, 109, 59, 0.2);
	padding: 6rpx 14rpx; border-radius: 14rpx;
	background: #fff;
}
.imp-tag-pill.is-active { font-weight: 600; }
.imp-tag-pill-icon { width: 24rpx; height: 24rpx; }

/* 图片网格 */
.imp-card-img-section { padding: 16rpx 24rpx; }
.imp-img-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(160rpx, 1fr));
	gap: 10rpx;
}
.imp-img-cell { position: relative; aspect-ratio: 1/1; border-radius: 12rpx; overflow: hidden; }
.imp-img { width: 100%; height: 100%; }
.imp-img-badge {
	position: absolute; top: 6rpx; left: 6rpx;
	background: rgba(0,0,0,0.5); color: #fff;
	font-size: 18rpx; padding: 2rpx 8rpx; border-radius: 8rpx;
}
.imp-img-remove {
	position: absolute; top: 6rpx; right: 6rpx;
	width: 36rpx; height: 36rpx; border-radius: 50%;
	background: rgba(184, 92, 77, 0.9);
	display: flex; align-items: center; justify-content: center;
}
.imp-img-remove-text { color: #fff; font-size: 22rpx; font-weight: 700; }
.imp-img-restore {
	position: absolute; bottom: 6rpx; left: 50%; transform: translateX(-50%);
	background: rgba(75, 154, 120, 0.9); color: #fff;
	font-size: 18rpx; padding: 4rpx 12rpx; border-radius: 12rpx;
}
.imp-img-empty { padding: 20rpx; text-align: center; }
.imp-img-empty-text { font-size: 22rpx; color: #8a6d3b; }

/* 正文 */
.imp-card-text-section { padding: 0 24rpx 20rpx; }
.imp-textarea {
	width: 100%; min-height: 120rpx;
	font-size: 26rpx; color: #3a2d1a; line-height: 1.6;
	background: rgba(138, 109, 59, 0.04);
	border-radius: 12rpx; padding: 16rpx;
	box-sizing: border-box;
}

/* 收起时缩略条 */
.imp-card-thumb-row {
	display: flex; gap: 6rpx; padding: 8rpx 24rpx 16rpx;
}
.imp-card-thumb { width: 80rpx; height: 80rpx; border-radius: 8rpx; }
.imp-card-thumb-more {
	width: 80rpx; height: 80rpx; border-radius: 8rpx;
	background: rgba(0,0,0,0.4); color: #fff;
	display: flex; align-items: center; justify-content: center;
}
.imp-card-thumb-more-text { font-size: 20rpx; }

/* ==================== 废弃桶 ==================== */
.imp-discard {
	margin-top: 28rpx; padding: 20rpx;
	background: rgba(184, 92, 77, 0.06); border: 2rpx dashed rgba(184, 92, 77, 0.3);
	border-radius: 20rpx;
}
.imp-discard-head { display: flex; align-items: center; justify-content: space-between; }
.imp-discard-title { font-size: 26rpx; color: #954437; font-weight: 600; }
.imp-discard-chev { font-size: 20rpx; color: #954437; }
.imp-discard-grid {
	display: grid; grid-template-columns: repeat(auto-fill, minmax(140rpx, 1fr)); gap: 10rpx;
	margin-top: 16rpx;
}

/* ==================== 空状态 ==================== */
.imp-empty {
	text-align: center; padding: 80rpx 0;
	display: flex; flex-direction: column; align-items: center; gap: 16rpx;
}
.imp-empty-icon { font-size: 64rpx; }
.imp-empty-text { font-size: 26rpx; color: #8a6d3b; }

/* ==================== 底部固定按钮 ==================== */
.imp-bottom-bar {
	position: fixed; left: 0; right: 0; bottom: 0;
	background: linear-gradient(0deg, #f4ead6 0%, rgba(244,234,214,0.95) 80%, transparent 100%);
	padding: 20rpx 24rpx 40rpx;
	z-index: 100;
}
.imp-bottom-inner {
	max-width: 1280px; margin: 0 auto;
	display: flex; gap: 20rpx;
}
.imp-btn {
	flex: 1; height: 88rpx; border-radius: 44rpx;
	display: flex; align-items: center; justify-content: center;
}
.imp-btn-ghost {
	background: transparent;
	border: 2rpx solid rgba(138, 109, 59, 0.3);
}
.imp-btn-primary {
	background: linear-gradient(135deg, #8a6d3b 0%, #6e5428 100%);
	box-shadow: 0 6rpx 20rpx rgba(138, 109, 59, 0.35);
}
.imp-btn-primary.is-disabled {
	opacity: 0.5; box-shadow: none;
}
.imp-btn-text { font-size: 28rpx; font-weight: 600; color: #fff; }
.imp-btn-text.ghost { color: #8a6d3b; }
</style>
