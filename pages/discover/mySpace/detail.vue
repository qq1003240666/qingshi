<template>
	<view class="detail-root">
	<scroll-view scroll-y class="detail-page" show-scrollbar="false" enhanced>
		<view v-if="loading" class="detail-status-block">
			<text class="vus-fs-13">正在加载主页详情...</text>
		</view>

		<template v-else-if="detail.homepage_id">
			<view class="detail-hero">
				<view class="folio-lines" aria-hidden="true"></view>
				<view class="detail-hero-content">
				<view class="detail-hero-head">
					<text class="detail-title vus-fw-700">{{ detail.title || '未命名主页' }}</text>
					<view class="detail-status-tag" :style="{ color: statusInfo.color, background: statusInfo.bg }">
						<text class="vus-fs-10">{{ statusInfo.text }}</text>
					</view>
				</view>
				<text v-if="detail.description" class="detail-desc vus-fs-12">{{ detail.description }}</text>
				<view class="detail-owner-row">
					<image
						v-if="ownerInfo.avatar_url"
						class="detail-owner-avatar"
						:src="ownerInfo.avatar_url"
						mode="aspectFill"
						@error="handleOwnerAvatarError"
					></image>
					<view v-else class="detail-owner-avatar detail-owner-avatar-placeholder">
						<text class="detail-owner-initial vus-fs-10">{{ ownerInitial }}</text>
					</view>
					<text class="detail-owner-name vus-fs-10">归属 {{ ownerInfo.nickname || detail.of_uid || '--' }}</text>
				</view>
				</view>
			</view>

			<view v-if="isFailedStatus && detail.reject_reason" class="detail-reason-card">
				<text class="vus-fs-12 vus-fw-700">处理结果</text>
				<text class="detail-reason-text vus-fs-12">{{ detail.reject_reason }}</text>
				<text class="detail-reason-tip vus-fs-10">请删除该主页后重新上传压缩包。</text>
			</view>

			<view v-if="isProcessingStatus" class="detail-processing-card">
				<text class="vus-fs-12 vus-fw-700">{{ processingText }}</text>
				<text class="detail-processing-tip vus-fs-10">处理完成后可刷新查看最新状态。</text>
				<view class="detail-refresh-btn" @click="loadDetail">
					<text class="vus-fs-12 vus-fw-600">刷新</text>
				</view>
			</view>

			<view v-if="releaseInfo" class="detail-release-card">
				<view class="detail-release-head">
					<text class="vus-fs-12 vus-fw-700">{{ releaseInfo.text }}</text>
					<view class="detail-status-tag" :style="{ color: releaseInfo.color, background: releaseInfo.bg }">
						<text class="vus-fs-10">v{{ detail.pending_version || detail.version || 1 }}</text>
					</view>
				</view>
				<text v-if="releaseHint" class="detail-release-tip vus-fs-10">{{ releaseHint }}</text>
				<view v-if="isReleaseProcessing" class="detail-refresh-btn" @click="loadDetail">
					<text class="vus-fs-12 vus-fw-600">刷新</text>
				</view>
			</view>

			<view class="detail-panel">
				<view class="detail-section-head">
					<text class="vus-fs-13 vus-fw-700">基础信息</text>
				</view>
				<view class="detail-info-grid">
					<view class="detail-info-item">
						<text class="detail-info-value vus-fs-14 vus-fw-700">{{ detail.view_count || 0 }}</text>
						<text class="detail-info-label vus-fs-10">访问量</text>
					</view>
					<view class="detail-info-item">
						<text class="detail-info-value vus-fs-14 vus-fw-700">{{ detail.file_count || 0 }}</text>
						<text class="detail-info-label vus-fs-10">文件数</text>
					</view>
					<view class="detail-info-item">
						<text class="detail-info-value vus-fs-14 vus-fw-700">{{ formatSizeText(detail.total_size) }}</text>
						<text class="detail-info-label vus-fs-10">总大小</text>
					</view>
				</view>
				<view class="detail-meta-list">
					<text class="detail-meta-line vus-fs-10">当前版本：v{{ detail.version || 1 }}</text>
					<text class="detail-meta-line vus-fs-10">发布时间：{{ formatDateTime(detail.published_at) }}</text>
					<text class="detail-meta-line vus-fs-10">最近访问：{{ formatDateTime(detail.last_view_at) }}</text>
					<text class="detail-meta-line vus-fs-10">创建时间：{{ formatDateTime(detail.created_at) }}</text>
					<text v-if="detail.bind_share_id" class="detail-meta-line vus-fs-10">已绑定分享页：{{ detail.bind_share_id }}</text>
				</view>
			</view>

			<view v-if="auditLogs.length" class="detail-panel">
				<view class="detail-section-head detail-section-toggle" @click="auditExpanded = !auditExpanded">
					<view class="detail-section-toggle-main">
						<text class="vus-fs-13 vus-fw-700">处理记录</text>
						<text class="detail-section-toggle-count vus-fs-10">{{ auditLogs.length }} 条</text>
					</view>
					<view class="detail-section-toggle-arrow" :class="{ expanded: auditExpanded }">
						<uni-icons type="down" size="16" color="var(--vus-text-secondary)"></uni-icons>
					</view>
				</view>
				<view v-if="auditExpanded" class="detail-timeline">
					<view v-for="(logItem, index) in auditLogs" :key="index" class="detail-timeline-item">
						<view class="detail-timeline-dot"></view>
						<view class="detail-timeline-body">
							<text class="vus-fs-12 vus-fw-600">{{ getAuditActionText(logItem.action || logItem.status) }}</text>
							<text v-if="logItem.remark || logItem.reason" class="detail-timeline-remark vus-fs-10">{{ logItem.remark || logItem.reason }}</text>
							<text class="detail-timeline-time vus-fs-10">{{ formatDateTime(logItem.created_at || logItem.time) }}</text>
						</view>
					</view>
				</view>
			</view>

			<view class="detail-action-panel">
				<template v-if="detail.status === 'active'">
					<view class="detail-action-btn primary" @click="goToWebview">
						<text class="vus-fs-12 vus-fw-600">访问主页</text>
					</view>
					<view class="detail-action-btn" @click="openQrcodePopup">
						<text class="vus-fs-12 vus-fw-600">分享二维码</text>
					</view>
					<view class="detail-action-btn" @click="openBindSharePopup">
						<text class="vus-fs-12 vus-fw-600">切换绑定分享内容</text>
					</view>
					<view class="detail-action-btn" @click="openEditPopup">
						<text class="vus-fs-12 vus-fw-600">修改信息</text>
					</view>
					<view v-if="canResubmit" class="detail-action-btn resubmit" @click="openResubmitPopup">
						<text class="vus-fs-12 vus-fw-600">重新发布</text>
					</view>
				</template>
				<view class="detail-action-btn danger" :class="{ disabled: deleting }" @click="handleDelete">
					<text class="vus-fs-12 vus-fw-600">{{ deleting ? '删除中...' : '删除主页' }}</text>
				</view>
			</view>
		</template>

		<view v-else class="detail-status-block">
			<text class="vus-fs-13">主页不存在或已被删除</text>
		</view>

	</scroll-view>

	<!-- 弹窗放在 scroll-view 外，避免小程序内 fixed 定位受滚动容器约束 -->
	<!-- 分享二维码弹窗 -->
	<view v-if="qrcodeVisible" class="detail-mask" @click="closeQrcodePopup">
		<view class="detail-dialog" @click.stop>
			<view class="detail-dialog-head">
				<text class="vus-fs-14 vus-fw-700">分享二维码</text>
				<text class="detail-dialog-close" @click="closeQrcodePopup">×</text>
			</view>
			<view class="detail-qrcode-body">
				<text v-if="qrcodeLoading" class="vus-fs-12">正在生成二维码...</text>
				<view v-else class="detail-qrcode-list">
					<view class="detail-qrcode-item">
						<text class="detail-qrcode-label vus-fs-12 vus-fw-600">小程序码</text>
						<image v-if="qrcodeImage" class="detail-qrcode-image" :src="qrcodeImage" mode="aspectFit" show-menu-by-longpress></image>
						<view v-else class="detail-qrcode-status">
							<text class="vus-fs-10">小程序码生成失败</text>
						</view>
						<text v-if="qrcodeImage" class="detail-qrcode-tip vus-fs-10">长按识别或保存小程序码</text>
					</view>
					<view class="detail-qrcode-item">
						<text class="detail-qrcode-label vus-fs-12 vus-fw-600">H5 网页二维码</text>
						<image v-if="h5QrcodeImage" class="detail-qrcode-image" :src="h5QrcodeImage" mode="aspectFit" show-menu-by-longpress></image>
						<view v-else class="detail-qrcode-status">
							<text class="vus-fs-10">H5 二维码生成失败</text>
						</view>
						<text v-if="h5QrcodeImage" class="detail-qrcode-tip vus-fs-10">微信外扫码打开，长按可保存</text>
					</view>
				</view>
			</view>
		</view>
	</view>

	<!-- 切换绑定分享内容弹窗 -->
	<view v-if="bindShareVisible" class="detail-mask" @click="closeBindSharePopup">
		<view class="detail-dialog" @click.stop>
			<view class="detail-dialog-head">
				<text class="vus-fs-14 vus-fw-700">切换绑定分享内容</text>
				<view class="detail-dialog-head-actions">
					<text class="detail-copy-link vus-fs-12" @click="handleCopyBindShareJson">复制 JSON</text>
					<text class="detail-dialog-close" @click="closeBindSharePopup">×</text>
				</view>
			</view>
			<view class="detail-dialog-body">
				<scroll-view scroll-y class="detail-share-scroll">
					<view v-if="bindShareLoading" class="detail-share-empty">
						<text class="vus-fs-12">正在加载分享列表...</text>
					</view>
					<view v-else-if="!bindShareList.length" class="detail-share-empty">
						<text class="vus-fs-12">该用户暂无生涯分享内容</text>
						<text class="vus-fs-10">请先在生涯页面创建分享后再来绑定</text>
					</view>
					<view
						v-for="shareItem in bindShareList"
						:key="shareItem.share_id"
						class="detail-share-item"
						:class="{ active: selectedBindShareId === shareItem.share_id }"
						@click="selectBindShare(shareItem.share_id)"
					>
						<view class="detail-share-info">
							<text class="detail-share-title vus-fs-12 vus-fw-600">{{ shareItem.title || '未命名分享' }}</text>
							<text class="detail-share-meta vus-fs-10">{{ (shareItem.event_ids || []).length }} 个生涯事件 · {{ formatDateTime(shareItem.created_at) }}</text>
						</view>
						<view class="detail-share-radio" :class="{ active: selectedBindShareId === shareItem.share_id }">
							<text v-if="selectedBindShareId === shareItem.share_id" class="vus-fs-10">✓</text>
						</view>
					</view>
				</scroll-view>
				<view class="detail-dialog-actions">
					<view class="detail-dialog-btn secondary" @click="closeBindSharePopup">
						<text class="vus-fs-12 vus-fw-600">取消</text>
					</view>
					<view class="detail-dialog-btn primary" :class="{ disabled: bindingShare || !selectedBindShareId }" @click="handleBindShare">
						<text class="vus-fs-12 vus-fw-600">{{ bindingShare ? '切换中...' : '确认切换' }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>

	<!-- 修改信息弹窗 -->
	<view v-if="editVisible" class="detail-mask" @click="closeEditPopup">
		<view class="detail-dialog" @click.stop>
			<view class="detail-dialog-head">
				<text class="vus-fs-14 vus-fw-700">修改信息</text>
				<text class="detail-dialog-close" @click="closeEditPopup">×</text>
			</view>
			<view class="detail-dialog-body">
				<view class="detail-dialog-field">
					<text class="vus-fs-12 vus-fw-600">标题（{{ editForm.title.length }}/50）</text>
					<input v-model="editForm.title" class="detail-dialog-input vus-fs-12" type="text" maxlength="50" placeholder="请输入主页标题" />
				</view>
				<view class="detail-dialog-field">
					<text class="vus-fs-12 vus-fw-600">描述（{{ (editForm.description || '').length }}/200）</text>
					<textarea v-model="editForm.description" class="detail-dialog-textarea vus-fs-12" maxlength="200" placeholder="请输入主页描述"></textarea>
				</view>
				<view class="detail-dialog-actions">
					<view class="detail-dialog-btn secondary" @click="closeEditPopup">
						<text class="vus-fs-12 vus-fw-600">取消</text>
					</view>
					<view class="detail-dialog-btn primary" :class="{ disabled: updating }" @click="handleUpdateInfo">
						<text class="vus-fs-12 vus-fw-600">{{ updating ? '保存中...' : '保存' }}</text>
					</view>
				</view>
			</view>
			</view>
		</view>

	<!-- 重新发布弹窗 -->
	<view v-if="resubmitVisible" class="detail-mask" @click="closeResubmitPopup">
		<view class="detail-dialog" @click.stop>
			<view class="detail-dialog-head">
				<text class="vus-fs-14 vus-fw-700">重新发布</text>
				<text class="detail-dialog-close" @click="closeResubmitPopup">×</text>
			</view>
			<view class="detail-dialog-body">
				<view class="detail-release-tip-card">
					<text class="vus-fs-10">当前线上版本 v{{ detail.version || 1 }}，重新发布将生成 v{{ (detail.version || 1) + 1 }}。审核期间线上版本继续可访问，审核通过后替换并清理旧版本。</text>
				</view>
				<view v-if="resubmitZip.path" class="detail-dialog-file">
					<text class="detail-dialog-file-name vus-fs-12 vus-fw-600">{{ resubmitZip.name }}</text>
					<text class="detail-dialog-file-size vus-fs-10">{{ formatSizeText(resubmitZip.size) }}</text>
					<text class="detail-dialog-file-remove" @click="removeResubmitZip">×</text>
				</view>
				<view v-else class="detail-dialog-file-picker" @click="chooseResubmitZipFile">
					<text class="vus-fs-12 vus-fw-600">选择新版本 ZIP 文件</text>
				</view>
				<text class="detail-dialog-hint vus-fs-10">仅支持 ZIP，大小不超过 {{ formatSizeText(maxZipSize) }}，解压后根目录需包含入口 index.html。</text>
				<view v-if="resubmitSubmitting" class="detail-dialog-progress">
					<text class="vus-fs-10">{{ resubmitProgressText }}</text>
				</view>
				<view class="detail-agree-row" @click="toggleResubmitAgreed">
					<view class="detail-agree-box" :class="{ checked: resubmitAgreed }">
						<text v-if="resubmitAgreed" class="vus-fs-10">✓</text>
					</view>
					<text class="detail-agree-text vus-fs-10">我已阅读并同意</text>
					<text class="detail-agree-link vus-fs-10" @click.stop="openDetailAgreement">《个人主页用户协议》</text>
				</view>
				<view class="detail-dialog-actions">
					<view class="detail-dialog-btn secondary" @click="closeResubmitPopup">
						<text class="vus-fs-12 vus-fw-600">取消</text>
					</view>
					<view class="detail-dialog-btn primary" :class="{ disabled: !resubmitZip.path || !resubmitAgreed || resubmitSubmitting }" @click="handleResubmit">
						<text class="vus-fs-12 vus-fw-600">{{ resubmitSubmitting ? '提交中...' : '提交新版本' }}</text>
					</view>
				</view>
			</view>
		</view>
	</view>

	<!-- 个人主页用户协议弹窗 -->
	<view v-if="detailAgreementVisible" class="detail-mask" @click="closeDetailAgreement">
		<view class="detail-dialog" @click.stop>
			<view class="detail-dialog-head">
				<text class="vus-fs-14 vus-fw-700">个人主页用户协议</text>
				<text class="detail-dialog-close" @click="closeDetailAgreement">×</text>
			</view>
			<scroll-view scroll-y class="detail-agreement-scroll" show-scrollbar="false" enhanced>
				<text v-if="detailAgreementLoading" class="vus-fs-12">正在加载协议内容...</text>
				<text v-else class="detail-agreement-text vus-fs-12">{{ detailAgreement.content || '暂无协议内容' }}</text>
			</scroll-view>
			<view class="detail-dialog-actions">
				<view class="detail-dialog-btn primary" @click="closeDetailAgreement">
					<text class="vus-fs-12 vus-fw-600">我知道了</text>
				</view>
			</view>
		</view>
	</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { getCurrentUid, httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { uploadFileWithSignature } from '@/utils/upload'
import { logInfo } from '@/utils/logger'
import { formatDateTime, formatSizeText, getAuditActionText, getHomepageReleaseStatus, getHomepageStatus } from './shared'

const MAX_ZIP_SIZE = 3 * 1024 * 1024

const homepageId = ref('')
const loading = ref(false)
const deleting = ref(false)
const detail = ref({})
const ownerInfo = ref({})

const qrcodeVisible = ref(false)
const qrcodeLoading = ref(false)
const qrcodeImage = ref('')
const h5QrcodeImage = ref('')
const h5ShareUrl = ref('')

const bindShareVisible = ref(false)
const bindShareList = ref([])
const bindShareLoading = ref(false)
const selectedBindShareId = ref('')
const bindingShare = ref(false)

const editVisible = ref(false)
const updating = ref(false)
const editForm = ref({ title: '', description: '' })

const resubmitVisible = ref(false)
const resubmitZip = ref({ path: '', name: '', size: 0 })
const resubmitAgreed = ref(false)
const resubmitSubmitting = ref(false)
const resubmitProgressText = ref('')
const maxZipSize = ref(MAX_ZIP_SIZE)

const detailAgreementVisible = ref(false)
const detailAgreementLoading = ref(false)
const detailAgreement = ref({ content: '', version: '' })

const statusInfo = computed(() => getHomepageStatus(detail.value?.status))
const ownerInitial = computed(() => String(ownerInfo.value?.nickname || '用').slice(0, 1))
const auditLogs = computed(() => (Array.isArray(detail.value?.audit_logs) ? detail.value.audit_logs : []))
// 处理记录默认收起，点击标题后再展开
const auditExpanded = ref(false)
const isFailedStatus = computed(() => ['rejected', 'failed'].includes(String(detail.value?.status || '')))
const isProcessingStatus = computed(() => ['draft', 'unpacking', 'pending_review'].includes(String(detail.value?.status || '')))
const processingText = computed(() => {
	const status = String(detail.value?.status || '')
	if (status === 'draft') return '上传完毕，等待解压'
	if (status === 'unpacking') return '正在解压处理中'
	if (status === 'pending_review') return '正在等待人工审核'
	return '正在处理中'
})

const isReleaseProcessing = computed(() => ['draft', 'unpacking', 'pending_review'].includes(String(detail.value?.release_status || '')))
const releaseInfo = computed(() => {
	const releaseStatus = String(detail.value?.release_status || '').trim()
	const info = getHomepageReleaseStatus(releaseStatus)
	if (info) return info
	if (!releaseStatus && String(detail.value?.pending_reject_reason || '').trim()) {
		return { text: '新版本未通过审核', color: '#b0413e', bg: 'rgba(176, 65, 62, 0.14)' }
	}
	return null
})
const releaseHint = computed(() => {
	const releaseStatus = String(detail.value?.release_status || '').trim()
	const pendingVersion = Number(detail.value?.pending_version || 0)
	if (releaseStatus === 'draft') return '新版本已提交，正在排队解压；线上版本继续可用。'
	if (releaseStatus === 'unpacking') return '新版本正在解压与安全扫描；线上版本继续可用。'
	if (releaseStatus === 'pending_review') return `新版本 v${pendingVersion} 正在等待人工审核；线上版本继续可用。`
	const rejectReason = String(detail.value?.pending_reject_reason || '').trim()
	if (!releaseStatus && rejectReason) return `原因：${rejectReason}。线上版本不受影响，可重新发布。`
	return ''
})
const canResubmit = computed(() => String(detail.value?.status || '') === 'active' && !isReleaseProcessing.value)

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
		logInfo('加载主页详情成功', { homepage_id: safeHomepageId, status: detail.value?.status })
		await loadOwnerInfo(detail.value?.of_uid)
	} finally {
		loading.value = false
	}
}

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

function goToWebview() {
	uni.navigateTo({ url: `/pages/discover/mySpace/webview?homepage_id=${encodeURIComponent(homepageId.value)}` })
}

async function openQrcodePopup() {
	qrcodeVisible.value = true
	qrcodeLoading.value = true
	qrcodeImage.value = ''
	h5QrcodeImage.value = ''
	h5ShareUrl.value = ''
	try {
		const response = await httpRequest('/homepage/get_share_qrcode', { homepage_id: homepageId.value })
		if (response?.code !== 200) {
			return
		}
		qrcodeImage.value = String(response?.data?.qr_code_base64 || '').trim()
		h5QrcodeImage.value = String(response?.data?.h5_qrcode_base64 || '').trim()
		h5ShareUrl.value = String(response?.data?.h5_share_url || '').trim()
	} finally {
		qrcodeLoading.value = false
	}
}

function closeQrcodePopup() {
	qrcodeVisible.value = false
}

async function openBindSharePopup() {
	selectedBindShareId.value = String(detail.value?.bind_share_id || '').trim()
	bindShareVisible.value = true
	await loadBindShareList()
}

async function loadBindShareList() {
	const targetUid = String(detail.value?.of_uid || '').trim()
	bindShareList.value = []
	if (!targetUid) {
		return
	}
	bindShareLoading.value = true
	try {
		const response = await httpRequest('/get_share_list', { target_uid: targetUid }, { showErrorToast: false })
		bindShareList.value = response?.code === 200 && Array.isArray(response?.data?.share_list)
			? response.data.share_list
			: []
	} finally {
		bindShareLoading.value = false
	}
}

function selectBindShare(shareId) {
	selectedBindShareId.value = String(shareId || '').trim()
}

// 复制当前选中分享内容的注入数据 JSON（所有者信息 + 分享事件），便于用户在自己的主页项目中对照数据结构
async function handleCopyBindShareJson() {
	const safeShareId = String(selectedBindShareId.value || '').trim()
	if (!safeShareId) {
		uni.showToast({ title: '请先选择一个分享内容', icon: 'none' })
		return
	}
	uni.showLoading({ title: '生成中...', mask: true })
	try {
		const response = await httpRequest('/homepage/get_homepage_share_data', {
			share_id: safeShareId
		}, { showErrorToast: false })
		if (response?.code !== 200 || !response?.data) {
			uni.showToast({ title: response?.message || '获取分享数据失败', icon: 'none' })
			return
		}
		uni.setClipboardData({
			data: JSON.stringify(response.data, null, 2),
			success: () => {
				logInfo('复制分享内容注入数据 JSON 成功', { share_id: safeShareId })
			},
			fail: () => {
				uni.showToast({ title: '复制失败', icon: 'none' })
			}
		})
	} finally {
		uni.hideLoading()
	}
}

function closeBindSharePopup() {
	bindShareVisible.value = false
}

async function handleBindShare() {
	if (bindingShare.value) {
		return
	}
	const safeShareId = String(selectedBindShareId.value || '').trim()
	if (!safeShareId) {
		uni.showToast({ title: '请选择要绑定的分享内容', icon: 'none' })
		return
	}
	bindingShare.value = true
	try {
		const response = await httpRequest('/homepage/bind_share', { homepage_id: homepageId.value, share_id: safeShareId })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '切换失败', icon: 'none' })
			return
		}
		uni.showToast({ title: '切换成功', icon: 'success' })
		closeBindSharePopup()
		await loadDetail()
	} finally {
		bindingShare.value = false
	}
}

function openEditPopup() {
	editForm.value = {
		title: String(detail.value?.title || '').trim(),
		description: String(detail.value?.description || '').trim()
	}
	editVisible.value = true
}

function closeEditPopup() {
	editVisible.value = false
}

async function handleUpdateInfo() {
	if (updating.value) {
		return
	}
	const safeTitle = String(editForm.value.title || '').trim()
	const safeDescription = String(editForm.value.description || '').trim()
	if (!safeTitle) {
		uni.showToast({ title: '请输入主页标题', icon: 'none' })
		return
	}
	if (safeTitle.length > 50) {
		uni.showToast({ title: '标题不能超过50字', icon: 'none' })
		return
	}
	if (safeDescription.length > 200) {
		uni.showToast({ title: '描述不能超过200字', icon: 'none' })
		return
	}
	updating.value = true
	try {
		const response = await httpRequest('/homepage/update_info', {
			homepage_id: homepageId.value,
			title: safeTitle,
			description: safeDescription
		})
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '保存失败', icon: 'none' })
			return
		}
		uni.showToast({ title: '保存成功', icon: 'success' })
		closeEditPopup()
		await loadDetail()
	} finally {
		updating.value = false
	}
}

async function openResubmitPopup() {
	resubmitZip.value = { path: '', name: '', size: 0 }
	resubmitAgreed.value = false
	resubmitSubmitting.value = false
	resubmitProgressText.value = ''
	resubmitVisible.value = true
	// 协议中的体积上限若与默认值不同，按协议下发值提示
	if (!detailAgreement.value.content) {
		await loadDetailAgreement()
	}
}

function closeResubmitPopup() {
	if (resubmitSubmitting.value) {
		return
	}
	resubmitVisible.value = false
}

function chooseResubmitZipFile() {
	// #ifdef MP-WEIXIN
	uni.chooseMessageFile({
		count: 1,
		type: 'file',
		extension: ['zip'],
		success: (result) => {
			const fileItem = Array.isArray(result?.tempFiles) ? result.tempFiles[0] : null
			const filePath = String(fileItem?.path || '').trim()
			const fileName = String(fileItem?.name || '').trim()
			const fileSize = Number(fileItem?.size || 0)
			if (!filePath || !fileName) {
				return
			}
			if (!fileName.toLowerCase().endsWith('.zip')) {
				uni.showToast({ title: '请选择 ZIP 文件', icon: 'none' })
				return
			}
			if (fileSize > maxZipSize.value) {
				uni.showToast({ title: `文件不能超过${formatSizeText(maxZipSize.value)}`, icon: 'none' })
				return
			}
			resubmitZip.value = { path: filePath, name: fileName, size: fileSize }
		},
		fail: (error) => {
			const errorMessage = String(error?.errMsg || '')
			if (errorMessage.includes('cancel')) {
				return
			}
			logInfo('选择新版本 ZIP 失败', { error: errorMessage || error })
			uni.showToast({ title: '选择文件失败', icon: 'none' })
		}
	})
	// #endif
	// #ifndef MP-WEIXIN
	uni.showToast({ title: '当前平台暂不支持选择文件', icon: 'none' })
	// #endif
}

function removeResubmitZip() {
	resubmitZip.value = { path: '', name: '', size: 0 }
}

function toggleResubmitAgreed() {
	resubmitAgreed.value = !resubmitAgreed.value
}

async function loadDetailAgreement() {
	detailAgreementLoading.value = true
	try {
		const response = await httpRequest('/homepage/get_agreement', {}, { needAccessToken: false, showErrorToast: false })
		if (response?.code !== 200) {
			detailAgreement.value = { content: '', version: '' }
			return
		}
		const agreementData = response?.data || {}
		detailAgreement.value = {
			content: String(agreementData?.content || ''),
			version: String(agreementData?.version || '')
		}
		const agreementMaxZipSize = Number(agreementData?.max_zip_size || 0)
		if (agreementMaxZipSize > 0) {
			maxZipSize.value = agreementMaxZipSize
		}
	} finally {
		detailAgreementLoading.value = false
	}
}

async function openDetailAgreement() {
	detailAgreementVisible.value = true
	if (!detailAgreement.value.content) {
		await loadDetailAgreement()
	}
}

function closeDetailAgreement() {
	detailAgreementVisible.value = false
}

async function handleResubmit() {
	if (resubmitSubmitting.value) {
		return
	}
	if (!resubmitZip.value.path) {
		uni.showToast({ title: '请选择 ZIP 文件', icon: 'none' })
		return
	}
	if (!resubmitAgreed.value) {
		uni.showToast({ title: '请先阅读并同意用户协议', icon: 'none' })
		return
	}
	const safeCurrentUid = getCurrentUid()
	if (!safeCurrentUid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	resubmitSubmitting.value = true
	resubmitProgressText.value = '正在获取上传凭证...'
	try {
		if (Number(resubmitZip.value.size || 0) > maxZipSize.value) {
			uni.showToast({ title: `文件不能超过${formatSizeText(maxZipSize.value)}`, icon: 'none' })
			return
		}
		// 1. 获取新版本直传凭证（服务端 CAS 占位 release_status=draft，版本为当前版本+1）
		const signatureResponse = await httpRequest('/homepage/get_zip_upload_signature', {
			mode: 'republish',
			homepage_id: homepageId.value,
			file_name: resubmitZip.value.name,
			file_size: resubmitZip.value.size
		})
		if (signatureResponse?.code !== 200) {
			uni.showToast({ title: signatureResponse?.message || '获取上传凭证失败', icon: 'none' })
			return
		}
		const signature = signatureResponse?.data || {}

		// 2. 直传 ZIP 到主页专用 bucket（不经通用配额预占/确认）
		resubmitProgressText.value = '正在上传压缩包...'
		const uploadResult = await uploadFileWithSignature({
			filePath: resubmitZip.value.path,
			fileName: resubmitZip.value.name,
			signature,
			onProgress: (progress) => {
				resubmitProgressText.value = `正在上传压缩包 ${Number(progress || 0)}%`
			}
		})
		if (uploadResult?.code !== 200) {
			uni.showToast({ title: uploadResult?.message || '上传失败', icon: 'none' })
			return
		}
		logInfo('主页新版本 ZIP 上传成功', { object_key: signature.object_key, homepage_id: signature.homepage_id, version: signature.version })

		// 3. 提交新版本审核（后端校验占位状态与 ZIP 后建解压任务）
		resubmitProgressText.value = '正在提交新版本...'
		const response = await httpRequest('/homepage/resubmit_audit', {
			homepage_id: homepageId.value
		})
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '提交失败', icon: 'none' })
			return
		}
		logInfo('主页重新发布提交成功', response?.data || {})
		uni.showToast({ title: '已提交，新版本处理中', icon: 'none' })
		resubmitVisible.value = false
		await loadDetail()
	} finally {
		resubmitSubmitting.value = false
		resubmitProgressText.value = ''
	}
}

async function handleDelete() {
	if (deleting.value) {
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '删除主页',
			content: '确认删除该主页吗？删除后将释放空间配额，且无法恢复。',
			confirmText: '确认删除',
			cancelText: '取消',
			success: res => resolve(Boolean(res?.confirm)),
			fail: () => resolve(false)
		})
	})
	if (!confirmResult) {
		return
	}
	deleting.value = true
	try {
		const response = await httpRequest('/homepage/delete', { homepage_id: homepageId.value })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '删除失败', icon: 'none' })
			return
		}
		uni.showToast({ title: '删除成功', icon: 'success' })
		setTimeout(() => {
			uni.navigateBack({ delta: 1 })
		}, 600)
	} finally {
		deleting.value = false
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
.detail-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.detail-hero,
.detail-panel,
.detail-reason-card,
.detail-processing-card,
.detail-release-card,
.detail-status-block,
.detail-action-panel {
	box-sizing: border-box;
	background: var(--vus-surface-card);
	border-radius: 30rpx;
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.detail-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f2e2ce);
	margin-bottom: 24rpx;
}

.detail-hero-content {
	position: relative;
	z-index: 1;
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

.detail-hero-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.detail-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	flex: 1;
	min-width: 0;
	font-size: 44rpx;
	line-height: 1.25;
	letter-spacing: 2rpx;
	color: var(--vus-primary-dark);
}

.detail-status-tag {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
	flex-shrink: 0;
}

.detail-desc {
	line-height: 1.8;
	color: #7a6858;
}

.detail-owner-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	margin-top: 6rpx;
}

.detail-owner-avatar {
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.24);
	border: 2rpx solid rgba(255, 250, 243, 0.85);
	box-shadow: 0 4rpx 10rpx rgba(126, 82, 52, 0.12);
}

.detail-owner-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.detail-owner-initial {
	color: var(--vus-accent);
	line-height: 1;
}

.detail-owner-name {
	color: var(--vus-text-secondary);
}

.detail-status-block {
	padding: 80rpx 28rpx;
	text-align: center;
	color: var(--vus-text-secondary);
}

.detail-reason-card {
	padding: 26rpx 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	border-color: rgba(176, 65, 62, 0.28);
}

.detail-reason-text {
	line-height: 1.8;
	color: #b0413e;
}

.detail-reason-tip {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-processing-card {
	padding: 26rpx 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	color: var(--vus-primary-dark);
}

.detail-processing-tip {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-refresh-btn {
	align-self: flex-start;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 12rpx 28rpx;
	border-radius: 999rpx;
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
	line-height: 1;
}

.detail-release-card {
	padding: 26rpx 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	border-color: rgba(169, 107, 62, 0.28);
	background: linear-gradient(160deg, var(--vus-text-inverse) 0%, #f8ecdf 100%);
}

.detail-release-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	color: var(--vus-primary-dark);
}

.detail-release-tip {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-panel {
	padding: 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.detail-section-head {
	color: var(--vus-primary-dark);
}

.detail-section-toggle {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.detail-section-toggle-main {
	display: flex;
	align-items: center;
	gap: 14rpx;
}

.detail-section-toggle-count {
	padding: 4rpx 14rpx;
	border-radius: 999rpx;
	background: rgba(169, 107, 62, 0.1);
	color: var(--vus-text-secondary);
}

.detail-section-toggle-arrow {
	display: flex;
	align-items: center;
	justify-content: center;
	transition: transform 0.2s ease;
}

.detail-section-toggle-arrow.expanded {
	transform: rotate(180deg);
}

.detail-info-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 14rpx;
}

.detail-info-item {
	padding: 18rpx 14rpx;
	border-radius: 20rpx;
	background: #fbf7f2;
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
}

.detail-info-value {
	color: var(--vus-primary-dark);
}

.detail-info-label {
	color: var(--vus-text-secondary);
}

.detail-meta-list {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.detail-meta-line {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-timeline {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.detail-timeline-item {
	display: flex;
	gap: 16rpx;
}

.detail-timeline-dot {
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
	background: var(--vus-accent);
	margin-top: 8rpx;
	flex-shrink: 0;
}

.detail-timeline-body {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	color: var(--vus-primary-dark);
}

.detail-timeline-remark,
.detail-timeline-time {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-action-panel {
	padding: 28rpx;
	margin-bottom: 40rpx;
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
}

.detail-action-btn {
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

.detail-action-btn:active {
	transform: scale(0.99);
	opacity: 0.92;
}

.detail-action-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.2);
}

.detail-action-btn.danger {
	grid-column: span 2;
	background: rgba(176, 65, 62, 0.12);
	color: #b0413e;
}

.detail-action-btn.disabled {
	opacity: 0.6;
}

/* 弹窗 */
.detail-mask {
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

.detail-dialog {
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

.detail-dialog-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	color: var(--vus-primary-dark);
}

.detail-dialog-close {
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

.detail-dialog-head-actions {
	display: flex;
	align-items: center;
	gap: 16rpx;
	flex-shrink: 0;
}

.detail-copy-link {
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
	line-height: 1;
	white-space: nowrap;
}

.detail-dialog-body {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.detail-share-scroll {
	height: 360rpx;
	overflow: hidden;
}

.detail-share-empty {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 10rpx;
	padding: 60rpx 20rpx;
	color: var(--vus-text-secondary);
}

.detail-share-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 20rpx 22rpx;
	margin-bottom: 14rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(208, 184, 156, 0.3);
	background: var(--vus-surface-card);
	box-sizing: border-box;
}

.detail-share-item.active {
	border-color: rgba(126, 82, 52, 0.72);
	background: rgba(248, 241, 232, 0.96);
}

.detail-share-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.detail-share-title {
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.detail-share-meta {
	color: var(--vus-text-secondary);
}

.detail-share-radio {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(126, 82, 52, 0.4);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	color: var(--vus-bg-card);
}

.detail-share-radio.active {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	border-color: transparent;
}

.detail-dialog-field {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	color: var(--vus-primary-dark);
}

.detail-dialog-input {
	min-height: 84rpx;
	padding: 0 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	color: var(--qs-ink);
	box-sizing: border-box;
}

.detail-dialog-textarea {
	min-height: 160rpx;
	padding: 20rpx 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	color: var(--qs-ink);
	box-sizing: border-box;
	width: 100%;
	line-height: 1.7;
}

.detail-dialog-actions {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
}

.detail-dialog-btn {
	min-height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	line-height: 1;
}

.detail-dialog-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
}

.detail-dialog-btn.secondary {
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
}

.detail-dialog-btn.disabled {
	opacity: 0.6;
}

.detail-qrcode-body {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
	padding: 20rpx 0;
	color: var(--vus-text-secondary);
	width: 100%;
	box-sizing: border-box;
}

.detail-qrcode-list {
	width: 100%;
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 18rpx;
}

.detail-qrcode-item {
	min-width: 0;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.detail-qrcode-label {
	color: var(--vus-primary-dark);
	text-align: center;
}

.detail-qrcode-image,
.detail-qrcode-status {
	width: 100%;
	height: 260rpx;
	border-radius: 20rpx;
	background: #fff;
	box-sizing: border-box;
}

.detail-qrcode-status {
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 20rpx;
	text-align: center;
	color: var(--vus-text-secondary);
	background: rgba(211, 174, 127, 0.1);
}

.detail-qrcode-tip {
	line-height: 1.7;
	text-align: center;
}

.detail-action-btn.resubmit {
	grid-column: span 2;
	background: linear-gradient(135deg, rgba(169, 107, 62, 0.18) 0%, rgba(214, 170, 122, 0.26) 100%);
	color: var(--vus-accent);
	border: 2rpx solid rgba(169, 107, 62, 0.34);
	box-shadow: inset 0 0 0 1rpx rgba(255, 250, 243, 0.6);
}

.detail-release-tip-card {
	padding: 18rpx 22rpx;
	border-radius: 20rpx;
	background: rgba(211, 174, 127, 0.12);
	line-height: 1.8;
	color: #7a6858;
}

.detail-dialog-file {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 20rpx 22rpx;
	border-radius: 20rpx;
	background: rgba(248, 241, 232, 0.96);
	border: 2rpx solid rgba(208, 184, 156, 0.3);
}

.detail-dialog-file-name {
	flex: 1;
	min-width: 0;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	color: var(--vus-primary-dark);
}

.detail-dialog-file-size {
	color: var(--vus-text-secondary);
	flex-shrink: 0;
}

.detail-dialog-file-remove {
	width: 40rpx;
	height: 40rpx;
	line-height: 40rpx;
	text-align: center;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	color: var(--qs-brand-deep);
	font-size: 28rpx;
	flex-shrink: 0;
}

.detail-dialog-file-picker {
	min-height: 96rpx;
	border-radius: 22rpx;
	border: 2rpx dashed rgba(169, 107, 62, 0.5);
	background: rgba(255, 250, 243, 0.9);
	display: flex;
	align-items: center;
	justify-content: center;
	color: var(--vus-accent);
}

.detail-dialog-hint {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.detail-dialog-progress {
	padding: 12rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(169, 107, 62, 0.1);
	color: var(--vus-accent);
	line-height: 1.6;
}

.detail-agree-row {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10rpx;
	padding: 6rpx 0;
}

.detail-agree-box {
	width: 34rpx;
	height: 34rpx;
	border-radius: 8rpx;
	border: 2rpx solid rgba(126, 82, 52, 0.42);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	color: var(--vus-bg-card);
	background: rgba(255, 255, 255, 0.9);
}

.detail-agree-box.checked {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	border-color: transparent;
}

.detail-agree-text {
	color: #7a6858;
}

.detail-agree-link {
	color: var(--vus-accent);
	text-decoration: underline;
}

.detail-agreement-scroll {
	height: 52vh;
	overflow: hidden;
	padding: 20rpx 22rpx;
	box-sizing: border-box;
	border-radius: 20rpx;
	background: rgba(248, 241, 232, 0.9);
}

.detail-agreement-text {
	line-height: 1.9;
	color: var(--vus-primary-dark);
	white-space: normal;
	word-break: break-all;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.detail-page {
		width: 100%;
		max-width: 820px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.detail-hero {
		display: flex;
		align-items: center;
		height: auto;
		aspect-ratio: 16 / 9;
		padding: 32px 36px;
		border-radius: 16px;
	}

	.detail-hero-content {
		width: 100%;
	}

	.detail-panel,
	.detail-reason-card,
	.detail-processing-card,
	.detail-release-card,
	.detail-action-panel {
		padding: 24px 28px;
		border-radius: 16px;
	}

	.detail-info-grid {
		gap: 12px;
	}

	.detail-action-btn {
		min-height: 48px;
		border-radius: 14px;
	}

	.detail-mask {
		padding: 24px;
		box-sizing: border-box;
	}

	.detail-dialog {
		width: 640px;
		max-width: 640px;
		margin: 0 auto;
		padding: 24px;
		border-radius: 16px;
	}

	.detail-dialog-input {
		min-height: 44px;
	}

	.detail-dialog-textarea {
		min-height: 110px;
	}

	.detail-dialog-btn {
		min-height: 48px;
		border-radius: 12px;
	}

	.detail-share-scroll {
		height: 320px;
	}

	.detail-agreement-scroll {
		height: 420px;
	}

	.detail-qrcode-image,
	.detail-qrcode-status {
		height: 220px;
	}
}
/* #endif */

.detail-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.detail-dialog-input, .detail-dialog-textarea { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.detail-dialog-input:focus-within, .detail-dialog-textarea:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.detail-panel { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.detail-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.detail-dialog-input, .detail-dialog-textarea { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.detail-dialog-input { height: 44px; padding: 0 12px; }
	.detail-panel { border-radius: 14px; padding: 14px; }
}
</style>
