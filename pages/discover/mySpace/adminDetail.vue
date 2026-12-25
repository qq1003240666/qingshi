<template>
	<view class="review-root">
	<scroll-view scroll-y class="review-page" show-scrollbar="false" enhanced>
		<view v-if="loading" class="review-status-block">
			<text class="vus-fs-13">正在加载审核详情...</text>
		</view>

		<template v-else-if="detail.homepage_id">
			<view class="review-hero">
				<view class="folio-lines" aria-hidden="true"></view>
				<view class="review-hero-main">
					<view class="review-hero-head">
						<text class="review-title vus-fw-700">{{ detail.title || '未命名主页' }}</text>
						<view class="review-status-tag" :style="{ color: statusInfo.color, background: statusInfo.bg }">
							<text class="vus-fs-10">{{ statusInfo.text }}</text>
						</view>
					</view>
					<text v-if="detail.description" class="review-desc vus-fs-12">{{ detail.description }}</text>
					<view class="review-owner-row">
						<image
							v-if="ownerInfo.avatar_url"
							class="review-owner-avatar"
							:src="ownerInfo.avatar_url"
							mode="aspectFill"
							@error="handleOwnerAvatarError"
						></image>
						<view v-else class="review-owner-avatar review-owner-avatar-placeholder">
							<text class="review-owner-initial vus-fs-10">{{ ownerInitial }}</text>
						</view>
						<text class="review-owner-name vus-fs-10">归属 {{ ownerInfo.nickname || detail.of_uid || '--' }}</text>
					</view>
				</view>
				<view class="review-hero-seal">
					<text class="review-hero-seal-text">详</text>
				</view>
			</view>

			<view class="review-panel">
				<view class="review-section-head">
					<text class="vus-fs-13 vus-fw-700">基础信息</text>
				</view>
				<view class="review-meta-list">
						<text class="review-meta-line vus-fs-10">主页 ID：{{ detail.homepage_id }}</text>
						<text class="review-meta-line vus-fs-10">当前线上版本：v{{ detail.version || 1 }}</text>
					<text class="review-meta-line vus-fs-10">归属用户 UID：{{ detail.of_uid || '--' }}</text>
					<text class="review-meta-line vus-fs-10">访问量：{{ detail.view_count || 0 }} · 文件数：{{ detail.file_count || 0 }} · 总大小：{{ formatSizeText(detail.total_size) }}</text>
					<text class="review-meta-line vus-fs-10">入口路径：{{ detail.entry_path || '--' }}</text>
					<text class="review-meta-line vus-fs-10">OSS 前缀：{{ detail.oss_prefix || '--' }}</text>
					<text v-if="detail.reject_reason" class="review-meta-line review-meta-danger vus-fs-10">拒绝原因：{{ detail.reject_reason }}</text>
					<text class="review-meta-line vus-fs-10">创建时间：{{ formatDateTime(detail.created_at) }}</text>
					<text class="review-meta-line vus-fs-10">发布时间：{{ formatDateTime(detail.published_at) }}</text>
					<text class="review-meta-line vus-fs-10">审核时间：{{ formatDateTime(detail.reviewed_at) }}</text>
					<text class="review-meta-line vus-fs-10">最近访问：{{ formatDateTime(detail.last_view_at) }}</text>
					<text v-if="detail.bind_share_id" class="review-meta-line vus-fs-10">已绑定分享页：{{ detail.bind_share_id }}</text>
				</view>
			</view>

			<view v-if="detail.release_status" class="review-panel review-pending-panel">
				<view class="review-section-head">
					<text class="vus-fs-13 vus-fw-700">待审核新版本</text>
				</view>
				<view class="review-meta-list">
					<text class="review-meta-line vus-fs-10">待审版本：v{{ detail.pending_version || '--' }}</text>
					<text class="review-meta-line vus-fs-10">提交时间：{{ formatDateTime(detail.pending_submit_at) }}</text>
					<text class="review-meta-line vus-fs-10">文件数：{{ detail.pending_file_count || 0 }} · 总大小：{{ formatSizeText(detail.pending_total_size) }}</text>
					<text class="review-meta-line vus-fs-10">入口路径：{{ detail.pending_entry_path || '--' }}</text>
					<text class="review-meta-line vus-fs-10">线上版本继续可访问，审核通过后替换线上版本并清理旧版本文件。</text>
				</view>
			</view>

			<view v-if="detail.pending_reject_reason" class="review-panel">
				<view class="review-section-head">
					<text class="vus-fs-13 vus-fw-700">上次新版本审核结果</text>
				</view>
				<text class="review-meta-line review-meta-danger vus-fs-10">拒绝原因：{{ detail.pending_reject_reason }}</text>
			</view>

			<view v-if="reportList.length" class="review-panel">
				<view class="review-section-head">
					<text class="vus-fs-13 vus-fw-700">举报记录（{{ reportList.length }}）</text>
				</view>
				<view class="review-report-list">
					<view v-for="(reportItem, index) in reportList" :key="index" class="review-report-item">
						<view class="review-report-head">
							<text class="vus-fs-12 vus-fw-600">{{ getReportTypeText(reportItem.report_type) }}</text>
							<text class="review-report-status vus-fs-10">{{ reportItem.report_reviewed_at ? '已处理' : '审核中' }}</text>
						</view>
						<text v-if="reportItem.report_content" class="review-report-content vus-fs-10">补充说明：{{ reportItem.report_content }}</text>
						<text class="review-report-meta vus-fs-10">举报人：{{ reportItem.reporter_uid || '匿名访客' }} · 设备 {{ getFingerprintShort(reportItem.reporter_fingerprint) }}</text>
						<text class="review-report-meta vus-fs-10">举报时间：{{ formatDateTime(reportItem.report_created_at) }}</text>
						<view class="review-report-actions">
							<text
								v-if="!reportItem.report_reviewed_at"
								class="review-report-btn"
								@click="handleAckReport(reportItem)"
							>已知晓</text>
							<text class="review-report-btn review-report-btn-danger" @click="handleDeleteReport(reportItem)">删除</text>
						</view>
					</view>
				</view>
			</view>

			<view v-if="auditLogs.length" class="review-panel">
				<view class="review-section-head">
					<text class="vus-fs-13 vus-fw-700">审核留痕</text>
				</view>
				<view class="review-timeline">
					<view v-for="(logItem, index) in auditLogs" :key="index" class="review-timeline-item">
						<view class="review-timeline-dot"></view>
						<view class="review-timeline-body">
							<text class="vus-fs-12 vus-fw-600">{{ getAuditActionText(logItem.action || logItem.status) }}</text>
							<text v-if="logItem.remark || logItem.reason" class="review-timeline-remark vus-fs-10">{{ logItem.remark || logItem.reason }}</text>
							<text class="review-timeline-time vus-fs-10">{{ formatDateTime(logItem.created_at || logItem.time) }}</text>
						</view>
					</view>
				</view>
			</view>

			<view class="review-action-panel">
				<view v-if="canPreview" class="review-action-btn" @click="goPreview">
					<text class="vus-fs-12 vus-fw-600">{{ previewLoading ? '正在准备预览...' : previewLabel }}</text>
				</view>
				<template v-if="canReview">
					<view class="review-action-btn primary" :class="{ disabled: operating }" @click="handlePass">
						<text class="vus-fs-12 vus-fw-600">{{ isReleaseReview ? '通过新版本' : '通过' }}</text>
					</view>
					<view class="review-action-btn danger" @click="openReasonPopup('reject')">
						<text class="vus-fs-12 vus-fw-600">{{ isReleaseReview ? '拒绝新版本' : '拒绝' }}</text>
					</view>
				</template>
				<view v-if="detail.status === 'active'" class="review-action-btn danger" @click="openReasonPopup('offline')">
					<text class="vus-fs-12 vus-fw-600">{{ isReleaseReview ? '下架（含待审版本）' : '下架' }}</text>
				</view>
			</view>
		</template>

		<view v-else class="review-status-block">
			<text class="vus-fs-13">主页不存在或已被删除</text>
		</view>

	</scroll-view>

	<!-- 拒绝/下架原因弹窗（放在 scroll-view 外，避免小程序内 fixed 定位受滚动容器约束） -->
	<view v-if="reasonVisible" class="review-mask" @click="closeReasonPopup">
		<view class="review-dialog" @click.stop>
			<view class="review-dialog-head">
				<text class="vus-fs-14 vus-fw-700">{{ reasonMode === 'reject' ? (isReleaseReview ? '拒绝新版本' : '拒绝主页') : '下架主页' }}</text>
				<text class="review-dialog-close" @click="closeReasonPopup">×</text>
			</view>
			<view class="review-dialog-body">
				<textarea
					v-model="reasonText"
					class="review-dialog-textarea vus-fs-12"
					maxlength="200"
					:placeholder="reasonMode === 'reject' ? '请填写拒绝原因（必填，将展示给用户；线上版本不受影响）' : '请填写下架原因（可选）'"
				></textarea>
				<view class="review-dialog-actions">
					<view class="review-dialog-btn secondary" @click="closeReasonPopup">
						<text class="vus-fs-12 vus-fw-600">取消</text>
					</view>
					<view class="review-dialog-btn primary" :class="{ disabled: operating }" @click="handleReasonSubmit">
						<text class="vus-fs-12 vus-fw-600">{{ operating ? '提交中...' : '确认' }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { logInfo } from '@/utils/logger'
import { formatDateTime, formatSizeText, getAuditActionText, getHomepageStatus } from './shared'

const REPORT_TYPE_TEXT = {
	porn: '色情低俗',
	violence: '暴力血腥',
	politics: '涉政敏感',
	fraud: '诈骗 / 虚假宣传',
	infringement: '侵犯他人权益（肖像/隐私/著作权等）',
	minor: '未成年人不良内容',
	other: '其他违规',
}

function getReportTypeText(value) {
	const key = String(value || '').trim()
	if (!key) return '未选择举报类型'
	return REPORT_TYPE_TEXT[key] || key
}

function getFingerprintShort(value) {
	const text = String(value || '').trim()
	if (!text) return '--'
	return text.length > 8 ? `${text.slice(0, 8)}…` : text
}

const homepageId = ref('')
const loading = ref(false)
const operating = ref(false)
const previewLoading = ref(false)
const detail = ref({})
const ownerInfo = ref({})

const reasonVisible = ref(false)
const reasonMode = ref('reject')
const reasonText = ref('')

const statusInfo = computed(() => getHomepageStatus(detail.value?.status))
const isReleaseReview = computed(() => String(detail.value?.release_status || '').trim() === 'pending_review')
const canReview = computed(() => String(detail.value?.status || '').trim() === 'pending_review' || isReleaseReview.value)
const canPreview = computed(() => ['active', 'pending_review'].includes(String(detail.value?.status || '').trim()))
const previewLabel = computed(() => (isReleaseReview.value ? '预览待审核新版本' : '预览主页内容'))
const auditLogs = computed(() => (Array.isArray(detail.value?.audit_logs) ? detail.value.audit_logs : []))
const reportList = computed(() => (Array.isArray(detail.value?.report) ? detail.value.report : []))
const ownerInitial = computed(() => String(ownerInfo.value?.nickname || '用').slice(0, 1))

async function loadOwnerInfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		ownerInfo.value = {}
		return
	}
	const info = await getUserinfo(safeUid).catch(() => ({}))
	ownerInfo.value = {
		nickname: String(info?.nickname || ''),
		avatar_url: String(info?.avatar_display_url || info?.avatar || info?.avatar_url || '')
	}
}

function handleOwnerAvatarError() {
	ownerInfo.value = { ...ownerInfo.value, avatar_url: '' }
}

async function loadDetail() {
	const safeHomepageId = String(homepageId.value || '').trim()
	if (!safeHomepageId) {
		return
	}
	loading.value = true
	try {
		const response = await httpRequest('/homepage/get_detail', { homepage_id: safeHomepageId })
		if (response?.code !== 200) {
			detail.value = {}
			return
		}
		detail.value = response?.data || {}
		await loadOwnerInfo(detail.value?.of_uid)
		logInfo('加载审核详情成功', { homepage_id: safeHomepageId, status: detail.value?.status })
	} finally {
		loading.value = false
	}
}

function goToWebview() {
	uni.navigateTo({ url: `/pages/discover/mySpace/webview?homepage_id=${encodeURIComponent(homepageId.value)}` })
}

async function goPreview() {
	if (previewLoading.value) {
		return
	}
	// 已发布主页且无待审版本时直接访问；待审新版本需换取 pending 预览令牌；首次发布待审需换取 live 预览令牌
	if (detail.value?.status === 'active' && !isReleaseReview.value) {
		goToWebview()
		return
	}
	previewLoading.value = true
	try {
		const payload = { homepage_id: homepageId.value }
		if (isReleaseReview.value) {
			payload.version_type = 'pending'
		}
		const response = await httpRequest('/homepage/admin_preview_token', payload)
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '获取预览地址失败', icon: 'none' })
			return
		}
		const previewToken = String(response?.data?.preview_token || '').trim()
		if (!previewToken) {
			uni.showToast({ title: '获取预览地址失败', icon: 'none' })
			return
		}
		uni.navigateTo({
			url: `/pages/discover/mySpace/webview?homepage_id=${encodeURIComponent(homepageId.value)}&preview_token=${encodeURIComponent(previewToken)}`
		})
	} finally {
		previewLoading.value = false
	}
}

async function handleAckReport(reportItem) {
	if (operating.value || !reportItem?.report_id) {
		return
	}
	operating.value = true
	try {
		const response = await httpRequest('/homepage/admin_ack_report', {
			homepage_id: homepageId.value,
			report_id: reportItem.report_id
		})
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
			return
		}
		uni.showToast({ title: '已标记已知晓', icon: 'success' })
		await loadDetail()
	} finally {
		operating.value = false
	}
}

function handleDeleteReport(reportItem) {
	if (operating.value || !reportItem?.report_id) {
		return
	}
	uni.showModal({
		title: '删除举报记录',
		content: '删除后该条举报不再展示，并释放该设备指纹的审核中额度，确定删除？',
		confirmColor: '#b0413e',
		success: async (modalRes) => {
			if (!modalRes.confirm) {
				return
			}
			operating.value = true
			try {
				const response = await httpRequest('/homepage/admin_delete_report', {
					homepage_id: homepageId.value,
					report_id: reportItem.report_id
				})
				if (response?.code !== 200) {
					uni.showToast({ title: response?.message || '删除失败', icon: 'none' })
					return
				}
				uni.showToast({ title: '已删除', icon: 'success' })
				await loadDetail()
			} finally {
				operating.value = false
			}
		}
	})
}

async function handlePass() {
	if (operating.value) {
		return
	}
	operating.value = true
	try {
		const response = await httpRequest('/homepage/admin_review_pass', { homepage_id: homepageId.value })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
			return
		}
		uni.showToast({ title: isReleaseReview.value ? '新版本已上线' : '已通过', icon: 'success' })
		await loadDetail()
	} finally {
		operating.value = false
	}
}

function openReasonPopup(mode) {
	reasonMode.value = mode === 'offline' ? 'offline' : 'reject'
	reasonText.value = ''
	reasonVisible.value = true
}

function closeReasonPopup() {
	reasonVisible.value = false
}

async function handleReasonSubmit() {
	if (operating.value) {
		return
	}
	const safeReason = String(reasonText.value || '').trim()
	if (reasonMode.value === 'reject' && !safeReason) {
		uni.showToast({ title: '请填写拒绝原因', icon: 'none' })
		return
	}
	operating.value = true
	try {
		const api = reasonMode.value === 'reject' ? '/homepage/admin_review_reject' : '/homepage/admin_review_offline'
		const payload = { homepage_id: homepageId.value, reason: safeReason }
		const response = await httpRequest(api, payload)
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
			return
		}
		uni.showToast({ title: reasonMode.value === 'reject' ? '已拒绝' : '已下架', icon: 'success' })
		closeReasonPopup()
		await loadDetail()
	} finally {
		operating.value = false
	}
}

onLoad((options) => {
	homepageId.value = String(options?.homepage_id || '').trim()
	if (!homepageId.value) {
		uni.showToast({ title: '缺少主页标识', icon: 'none' })
		return
	}
	loadDetail()
})
</script>

<style scoped>
.review-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.review-hero,
.review-panel,
.review-status-block,
.review-action-panel {
	box-sizing: border-box;
	background: var(--vus-surface-card);
	border-radius: 30rpx;
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.review-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f2e2ce);
	margin-bottom: 22rpx;
	display: flex;
	align-items: center;
	gap: 20rpx;
}

.review-hero-main {
	position: relative;
	z-index: 1;
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.folio-lines {
	position: absolute;
	inset: 10rpx;
	border: 4rpx double rgba(157, 113, 63, 0.22);
	border-radius: 20rpx;
	pointer-events: none;
}

.review-hero-seal {
	position: relative;
	z-index: 1;
	width: 100rpx;
	height: 100rpx;
	border-radius: 50%;
	background: #9b4733;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: inset 0 0 0 5rpx #9b4733, inset 0 0 0 7rpx #ffe9cd;
	flex-shrink: 0;
}

.review-hero-seal-text {
	font-size: 38rpx;
	line-height: 1;
	font-weight: 700;
	color: #fff7ee;
}

.review-hero-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.review-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	flex: 1;
	min-width: 0;
	font-size: 44rpx;
	line-height: 1.3;
	letter-spacing: 2rpx;
	color: var(--vus-primary-dark);
}

.review-status-tag {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
	flex-shrink: 0;
}

.review-desc {
	line-height: 1.8;
	color: #7a6858;
}

.review-owner-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.review-owner-avatar {
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.24);
	border: 2rpx solid rgba(255, 250, 243, 0.85);
	box-shadow: 0 4rpx 10rpx rgba(126, 82, 52, 0.16);
}

.review-owner-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.review-owner-initial {
	color: var(--vus-accent);
	line-height: 1;
}

.review-owner-name {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.review-status-block {
	padding: 80rpx 28rpx;
	text-align: center;
	color: var(--vus-text-secondary);
}

.review-panel {
	padding: 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.review-pending-panel {
	border-color: rgba(169, 107, 62, 0.34);
	background: linear-gradient(160deg, var(--vus-text-inverse) 0%, #f8ecdf 100%);
}

.review-section-head {
	padding-left: 18rpx;
	border-left: 6rpx solid #b98a5e;
	border-radius: 4rpx;
	color: var(--vus-primary-dark);
	letter-spacing: 1rpx;
	line-height: 1.5;
}

.review-meta-list {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.review-meta-line {
	line-height: 1.7;
	color: var(--vus-text-secondary);
	word-break: break-all;
}

.review-meta-danger {
	color: #b0413e;
}

.review-report-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.review-report-item {
	padding: 20rpx 22rpx;
	border-radius: 20rpx;
	background: rgba(176, 65, 62, 0.06);
	border: 2rpx solid rgba(176, 65, 62, 0.16);
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	color: var(--vus-primary-dark);
}

.review-report-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.review-report-status {
	color: #b0413e;
}

.review-report-content {
	color: var(--vus-primary-dark);
	line-height: 1.7;
	word-break: break-all;
}

.review-report-actions {
	display: flex;
	align-items: center;
	justify-content: flex-end;
	gap: 16rpx;
	margin-top: 6rpx;
}

.review-report-btn {
	padding: 6rpx 22rpx;
	border-radius: 999rpx;
	border: 2rpx solid rgba(138, 106, 79, 0.35);
	background: rgba(255, 255, 255, 0.7);
	color: #8a6a4f;
}

.review-report-btn-danger {
	border-color: rgba(176, 65, 62, 0.35);
	color: #b0413e;
}

.review-report-meta {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.review-timeline {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.review-timeline-item {
	display: flex;
	gap: 16rpx;
}

.review-timeline-dot {
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
	background: var(--vus-accent);
	margin-top: 8rpx;
	flex-shrink: 0;
}

.review-timeline-body {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	color: var(--vus-primary-dark);
}

.review-timeline-remark,
.review-timeline-time {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.review-action-panel {
	padding: 28rpx;
	margin-bottom: 40rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.review-action-btn {
	min-height: 88rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
	line-height: 1;
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.review-action-btn:active {
	transform: scale(0.99);
	opacity: 0.9;
}

.review-action-btn.primary {
	background: linear-gradient(135deg, #2f7c58 0%, #4c9c74 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 12rpx 24rpx rgba(47, 124, 88, 0.2);
}

.review-action-btn.danger {
	background: rgba(176, 65, 62, 0.12);
	color: #b0413e;
}

.review-action-btn.disabled {
	opacity: 0.6;
}

/* 弹窗 */
.review-mask {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	width: 100%;
	height: 100%;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 210;
}

.review-dialog {
	width: 640rpx;
	max-width: calc(100vw - 72rpx);
	max-height: 84vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, #fbf3ea 100%);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	display: flex;
	flex-direction: column;
	overflow: hidden;
	padding: 30rpx;
	box-sizing: border-box;
	gap: 20rpx;
}

.review-dialog-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	color: var(--vus-primary-dark);
}

.review-dialog-close {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: var(--qs-brand-deep);
	flex-shrink: 0;
}

.review-dialog-body {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.review-dialog-textarea {
	min-height: 180rpx;
	padding: 20rpx 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	color: var(--qs-ink);
	box-sizing: border-box;
	width: 100%;
	line-height: 1.7;
}

.review-dialog-actions {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
}

.review-dialog-btn {
	min-height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	line-height: 1;
}

.review-dialog-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
}

.review-dialog-btn.secondary {
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
}

.review-dialog-btn.disabled {
	opacity: 0.6;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.review-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.review-hero {
		padding: 28px 32px;
		border-radius: 16px;
	}

	.review-panel,
	.review-action-panel,
	.review-status-block {
		padding: 24px 28px;
		border-radius: 16px;
	}

	.review-report-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.review-action-btn {
		min-height: 48px;
		border-radius: 14px;
	}

	.review-mask {
		padding: 24px;
		box-sizing: border-box;
	}

	.review-dialog {
		width: 640px;
		max-width: 640px;
		margin: 0 auto;
		padding: 24px;
		border-radius: 16px;
	}

	.review-dialog-textarea {
		min-height: 110px;
	}

	.review-dialog-btn {
		min-height: 48px;
		border-radius: 12px;
	}
}
/* #endif */

.review-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.review-dialog-textarea { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.review-dialog-textarea:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.review-panel { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.review-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.review-dialog-textarea { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.review-panel { border-radius: 14px; padding: 14px; }
}
</style>
