<template>
	<view class="qs-page myspace-detail-page">
		<view v-if="loading" class="status-box">
			<text class="status-text">加载中...</text>
		</view>
		<view v-else-if="!detail.homepage_id" class="status-box">
			<text class="status-text">主页不存在</text>
		</view>
		<scroll-view v-else scroll-y class="detail-scroll">
			<!-- ========== 顶部 Hero 标题卡 ========== -->
			<view class="hero-card" :class="'hero-' + detail.status">
				<view class="hero-deco"></view>
				<view class="hero-deco-2"></view>
				<view class="hero-top">
					<view class="hero-status-badge" :class="'badge-' + detail.status">
						<text class="hero-status-dot"></text>
						<text class="hero-status-text">{{ statusLabel(detail.status) }}</text>
					</view>
					<view class="hero-edit" @click="openEditPopup">
						<text class="hero-edit-icon">✎</text>
						<text class="hero-edit-text">编辑</text>
					</view>
				</view>
				<text class="hero-title">{{ detail.title || '未命名主页' }}</text>
				<text v-if="detail.description" class="hero-desc">{{ detail.description }}</text>
				<view v-else class="hero-desc empty-desc">暂无描述，点击右上角编辑添加</view>
			</view>

			<!-- ========== 元信息小卡 ========== -->
			<view class="meta-grid">
				<view class="meta-item">
					<view class="meta-icon version-icon">
						<text class="meta-icon-text">V</text>
					</view>
					<view class="meta-content">
						<text class="meta-label">版本</text>
						<text class="meta-value">v{{ detail.version }}</text>
					</view>
				</view>
				<view class="meta-item">
					<view class="meta-icon size-icon">
						<text class="meta-icon-text">📦</text>
					</view>
					<view class="meta-content">
						<text class="meta-label">文件大小</text>
						<text class="meta-value">{{ formatFileSize(detail.file_size) }}</text>
					</view>
				</view>
				<view class="meta-item">
					<view class="meta-icon time-icon">
						<text class="meta-icon-text">📅</text>
					</view>
					<view class="meta-content">
						<text class="meta-label">创建日期</text>
						<text class="meta-value">{{ formatDate(detail.created_at) || '-' }}</text>
					</view>
				</view>
				<view v-if="detail.published_at" class="meta-item">
					<view class="meta-icon publish-icon">
						<text class="meta-icon-text">🚀</text>
					</view>
					<view class="meta-content">
						<text class="meta-label">发布日期</text>
						<text class="meta-value">{{ formatDate(detail.published_at) }}</text>
					</view>
				</view>
			</view>

			<!-- ========== 拒绝原因卡 ========== -->
			<view v-if="detail.status === 'rejected' && detail.reject_reason" class="reject-card">
				<view class="reject-header">
					<text class="reject-icon">⚠️</text>
					<text class="reject-title">审核未通过</text>
				</view>
				<view class="reject-divider"></view>
				<text class="reject-text">{{ detail.reject_reason }}</text>
				<view class="reject-suggestion">
					<text class="reject-suggestion-text">💡 修改代码后可点击下方「重新上传」再次提交</text>
				</view>
			</view>

			<!-- ========== 审核中提示卡 ========== -->
			<view v-if="detail.status === 'pending_audit' || detail.status === 'ai_auditing'" class="audit-card">
				<view class="audit-left">
					<view class="audit-spinner"></view>
				</view>
				<view class="audit-right">
					<text class="audit-title">代码审核中</text>
					<text class="audit-sub">正在通过静态扫描 + AI 智能审核，预计几分钟内完成，请稍候...</text>
				</view>
			</view>

			<!-- ========== 数据统计卡 ========== -->
			<view v-if="detail.status === 'active'" class="stats-card">
				<view class="stats-card-header">
					<text class="stats-icon">📊</text>
					<text class="stats-title">数据概览</text>
				</view>
				<view class="stats-body">
					<view class="stat-block">
						<view class="stat-num-wrap">
							<text class="stat-num">{{ detail.view_count || 0 }}</text>
						</view>
						<text class="stat-label">浏览次数</text>
						<view class="stat-bar">
							<view class="stat-bar-fill" :style="{ width: Math.min(100, (detail.view_count || 0) / Math.max(1, (detail.view_count || 1)) * 100) + '%' }"></view>
						</view>
					</view>
					<view class="stats-divider"></view>
					<view class="stat-block">
						<view class="stat-num-wrap">
							<text class="stat-num stat-report">{{ detail.report_count || 0 }}</text>
						</view>
						<text class="stat-label">举报次数</text>
						<view class="stat-bar">
							<view class="stat-bar-fill report-fill" :style="{ width: (detail.report_count > 0 ? 100 : 0) + '%' }"></view>
						</view>
					</view>
				</view>
			</view>

			<!-- ========== 绑定分享卡 ========== -->
			<view class="bind-card">
				<view class="bind-card-header">
					<view class="bind-card-title-wrap">
						<text class="bind-card-icon">🔗</text>
						<text class="bind-card-title">绑定分享页</text>
					</view>
					<view class="bind-action" @click="openSharePicker">{{ detail.bind_share_id ? '更换' : '去绑定' }}</view>
				</view>
				<view class="bind-body">
					<view class="bind-status-wrap">
						<view class="bind-status-dot" :class="{ bound: !!detail.bind_share_id }"></view>
						<text class="bind-status-text">{{ detail.bind_share_id ? '已绑定生涯分享页' : '暂未绑定分享页' }}</text>
					</view>
					<text v-if="detail.bind_share_id" class="bind-sub-text">注入的事件、图片、视频数据来自该分享页</text>
					<text v-else class="bind-sub-text bind-unbound">未绑定则主页无法注入个人数据</text>
				</view>
			</view>

			<!-- ========== 操作区 ========== -->
			<view class="action-section">
				<text class="action-section-title">操作</text>
				<view class="action-grid">
					<view v-if="detail.status === 'active'" class="action-card action-preview" @click="handlePreview">
						<text class="action-card-icon">👁️</text>
						<text class="action-card-name">预览主页</text>
					</view>
					<view v-if="detail.status === 'active'" class="action-card action-share" @click="handleShare">
						<text class="action-card-icon">↗</text>
						<text class="action-card-name">分享</text>
					</view>
					<view v-if="detail.status === 'rejected' || detail.status === 'active'" class="action-card action-upload" @click="handleReupload">
						<text class="action-card-icon">⟳</text>
						<text class="action-card-name">重新上传</text>
					</view>
					<view class="action-card action-delete" @click="handleDelete">
						<text class="action-card-icon">🗑</text>
						<text class="action-card-name">删除主页</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<uni-popup ref="sharePopupRef" type="bottom" :mask-click="true">
			<view class="share-panel">
				<view class="share-header">
					<text class="share-title">分享主页</text>
					<view class="share-close" @click="closeSharePopup">×</view>
				</view>
				<view class="share-link-box">
					<text class="share-link-text">{{ shareUrl }}</text>
					<view class="share-copy-btn" @click="copyShareLink">复制链接</view>
				</view>
				<text class="share-tip">{{ isWechat ? '复制链接可在浏览器中打开查看，或分享给微信好友' : '复制链接可在浏览器中打开查看，或分享给抖音好友' }}</text>
				<button class="share-friend-btn" open-type="share">{{ isWechat ? '分享给微信好友' : '分享给抖音好友' }}</button>
			</view>
		</uni-popup>

		<uni-popup ref="editPopupRef" type="bottom" :mask-click="true">
			<view class="edit-panel">
				<view class="edit-header">
					<text class="edit-title">编辑主页信息</text>
					<view class="edit-close" @click="closeEditPopup">×</view>
				</view>
				<view class="edit-form">
					<view class="edit-field">
						<text class="edit-label">主页标题</text>
						<input class="edit-input" v-model="editForm.title" placeholder="请输入主页标题" maxlength="50" />
						<text class="edit-count">{{ editForm.title.length }}/50</text>
					</view>
					<view class="edit-field">
						<text class="edit-label">主页描述</text>
						<textarea class="edit-textarea" v-model="editForm.description" placeholder="请输入主页描述（选填）" maxlength="200" />
						<text class="edit-count">{{ editForm.description.length }}/200</text>
					</view>
					<view class="edit-field">
						<text class="edit-label">版本号</text>
						<text class="edit-readonly">v{{ detail.version }}</text>
						<text class="edit-hint">版本号随重新上传自动递增，不可手动修改</text>
					</view>
				</view>
				<view class="edit-save-btn" :class="{ disabled: editSaving }" @click="confirmEdit">
					{{ editSaving ? '保存中...' : '保存修改' }}
				</view>
			</view>
		</uni-popup>

		<uni-popup ref="sharePickerRef" type="bottom" :mask-click="true">
			<view class="picker-panel">
				<view class="picker-header">
					<text class="picker-title">选择分享页</text>
					<view class="picker-close" @click="closeSharePicker">×</view>
				</view>
				<scroll-view scroll-y class="picker-scroll">
					<view v-if="shareListLoading" class="picker-empty">加载中...</view>
					<view v-else-if="shareList.length === 0" class="picker-empty">
						暂无分享页，
						<text class="picker-create-link" @click="goCreateShare">去创建</text>
					</view>
					<view v-else class="picker-list">
						<view v-for="item in shareList" :key="item.share_id" class="picker-item"
							:class="{ active: pickedShareId === item.share_id }" @click="pickShare(item.share_id)">
							<text class="picker-item-title">{{ item.title || '未命名分享' }}</text>
							<text class="picker-item-meta">{{ (item.event_ids && item.event_ids.length) || item.event_count || 0 }} 个事件</text>
						</view>
					</view>
				</scroll-view>
				<view v-if="shareList.length > 0" class="picker-confirm-btn" @click="confirmBindShare">确认绑定</view>
			</view>
		</uni-popup>
	</view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShareAppMessage } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import { APP_CONFIG } from '@/config/app'

const HOMEPAGE_MAX_ZIP_SIZE = 3 * 1024 * 1024
const HOMEPAGE_MAX_ZIP_SIZE_MB = Math.round(HOMEPAGE_MAX_ZIP_SIZE / 1024 / 1024)

const homepageId = ref('')
const detail = ref({})
const loading = ref(true)
const reuploading = ref(false)
const reuploadFile = ref(null)

const sharePopupRef = ref(null)
const sharePickerRef = ref(null)
const shareList = ref([])
const shareListLoading = ref(false)
const pickedShareId = ref('')

const editPopupRef = ref(null)
const editForm = ref({ title: '', description: '' })
const editSaving = ref(false)

const shareUrl = computed(() => {
	if (!homepageId.value) return ''
	return APP_CONFIG.pagesBaseUrl + '/' + homepageId.value
})

const isWechat = computed(() => {
	// #ifdef MP-WEIXIN
	return true
	// #endif
	// #ifdef MP-TOUTIAO
	return false
	// #endif
	return true
})

onLoad(async (options) => {
	homepageId.value = String(options?.homepage_id || options?.home_id || '').trim()
	if (homepageId.value) {
		await loadDetail()
	}
})

async function loadDetail() {
	loading.value = true
	try {
		const response = await httpRequest('/homepage/get_detail', { homepage_id: homepageId.value }, { showErrorToast: false })
		if (response?.code === 200) {
			detail.value = response.data || {}
		}
	} catch (err) {
		// 静默
	} finally {
		loading.value = false
	}
}

function statusLabel(status) {
	const map = {
		draft: '草稿',
		pending_audit: '静态审核中',
		ai_auditing: 'AI 审核中',
		active: '已发布',
		rejected: '已拒绝',
		deleted: '已删除'
	}
	return map[status] || status
}

function formatFileSize(size) {
	if (!size) return '0B'
	const kb = size / 1024
	if (kb < 1024) return kb.toFixed(1) + 'KB'
	return (kb / 1024).toFixed(2) + 'MB'
}

function formatDate(dateStr) {
	if (!dateStr) return ''
	return String(dateStr).slice(0, 10)
}

function handlePreview() {
	// H5（Web 端）：直接打开独立沙箱渲染页
	// #ifdef H5
	const viewerUrl = APP_CONFIG.pagesBaseUrl + '/' + homepageId.value
	window.open(viewerUrl, '_blank')
	// #endif

	// 微信小程序
	// #ifdef MP-WEIXIN
	uni.navigateTo({
		url: '/pages/discover/mySpace/mySpaceWebview?home_id=' + homepageId.value
	})
	// #endif

	// 抖音小程序
	// #ifdef MP-TOUTIAO
	uni.navigateTo({
		url: '/pages/discover/mySpace/mySpaceWebview?home_id=' + homepageId.value
	})
	// #endif

	// APP 等其他端兜底
	// #ifndef H5
	// #ifndef MP-WEIXIN
	// #ifndef MP-TOUTIAO
	uni.navigateTo({
		url: '/pages/discover/mySpace/mySpaceWebview?home_id=' + homepageId.value
	})
	// #endif
	// #endif
	// #endif
}

function handleShare() {
	sharePopupRef.value?.open?.()
}

function closeSharePopup() {
	sharePopupRef.value?.close?.()
}

function copyShareLink() {
	uni.setClipboardData({
		data: shareUrl.value,
		success: () => {
			uni.showToast({ title: '链接已复制', icon: 'success' })
		}
	})
}

onShareAppMessage(() => {
	return {
		title: detail.value.title || '来看看我的个人主页',
		path: '/pages/discover/mySpace/mySpaceWebview?home_id=' + homepageId.value
	}
})

async function handleReupload() {
	uni.showModal({
		title: '重新上传',
		content: '重新上传将创建新版本，审核通过后版本号自动递增，当前版本会被替换。是否继续？',
		confirmText: '继续',
		cancelText: '取消',
		success: async (res) => {
			if (!res.confirm) return
			await pickAndReupload()
		}
	})
}

async function pickAndReupload() {
	// H5
	// #ifdef H5
	try {
		const input = document.createElement('input')
		input.type = 'file'
		input.accept = '.zip,application/zip'
		input.style.display = 'none'
		document.body.appendChild(input)
		input.onchange = async (ev) => {
			const file = ev.target?.files?.[0]
			document.body.removeChild(input)
			if (!file) return
			const ext = (file.name || '').split('.').pop().toLowerCase()
			if (ext !== 'zip') { uni.showToast({ title: '请选择 .zip 文件', icon: 'none' }); return }
			if (file.size > HOMEPAGE_MAX_ZIP_SIZE) { uni.showToast({ title: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`, icon: 'none' }); return }
			await doReupload({ path: URL.createObjectURL(file), name: file.name, size: file.size, file })
		}
		setTimeout(() => input.click(), 0)
	} catch (e) { uni.showToast({ title: '选择文件失败', icon: 'none' }) }
	// #endif

	// #ifdef MP-WEIXIN
	wx.chooseMessageFile({
		count: 1, type: 'file', extension: ['zip'],
		success: async (res) => {
			const f = res.tempFiles?.[0]
			if (!f) return
			if (f.size > HOMEPAGE_MAX_ZIP_SIZE) { uni.showToast({ title: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`, icon: 'none' }); return }
			await doReupload({ path: f.path, name: f.name, size: f.size })
		},
		fail: (err) => { if (!/cancel/i.test(err?.errMsg || '')) uni.showToast({ title: '选择失败', icon: 'none' }) }
	})
	// #endif
}

async function doReupload(file) {
	if (reuploading.value) return
	reuploading.value = true
	uni.showLoading({ title: '上传中...' })
	try {
		const uploadResult = await uploadFilesWithOss({
			files: [file],
			biz_type: 'homepage',
			of_uid: detail.value.of_uid,
			target_type: detail.value.target_type || 'user_profile',
			maxFileSizeBytes: HOMEPAGE_MAX_ZIP_SIZE,
			maxFileSizeMessage: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`
		})
		if (!uploadResult?.success || !uploadResult.data?.length) {
			uni.showToast({ title: uploadResult?.message || '上传失败', icon: 'none' })
			return
		}
		const uploadFileId = uploadResult.data[0]?.upload_file_id || ''
		if (!uploadFileId) {
			uni.showToast({ title: '未获取到文件标识', icon: 'none' })
			return
		}
		uni.hideLoading()
		uni.showLoading({ title: '提交审核中...' })
		const updateResult = await httpRequest('/homepage/upload', {
			upload_file_id: uploadFileId,
			of_uid: detail.value.of_uid,
			homepage_id: homepageId.value
		}, { showErrorToast: false })
		if (updateResult?.code !== 200) {
			uni.showToast({ title: updateResult?.message || '更新失败', icon: 'none' })
			return
		}
		const auditResult = await httpRequest('/homepage/submit_audit', {
			homepage_id: homepageId.value
		}, { showErrorToast: false })
		if (auditResult?.code !== 200) {
			if (auditResult?.data?.need_recharge) {
				uni.showModal({
					title: '审核配额不足',
					content: '当前审核配额已用完，需要充值后才能提交审核。是否前往充值？',
					confirmText: '去充值',
					cancelText: '取消',
					success: (r) => { if (r.confirm) uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceRecharge' }) }
				})
			} else {
				uni.showToast({ title: auditResult?.message || '提交审核失败', icon: 'none' })
			}
			return
		}
		detail.value.status = 'pending_audit'
		uni.showToast({ title: '已提交审核', icon: 'success' })
		setTimeout(() => loadDetail(), 800)
	} catch (err) {
		uni.showToast({ title: '操作失败', icon: 'none' })
	} finally {
		reuploading.value = false
		uni.hideLoading()
	}
}

function handleDelete() {
	uni.showModal({
		title: '删除主页',
		content: '删除后不可恢复，确认删除？',
		confirmText: '删除',
		confirmColor: '#E57373',
		cancelText: '取消',
		success: async (res) => {
			if (!res.confirm) return
			const response = await httpRequest('/homepage/delete', { homepage_id: homepageId.value }, { showErrorToast: false })
			if (response?.code === 200) {
				uni.showToast({ title: '已删除', icon: 'success' })
				setTimeout(() => uni.navigateBack(), 800)
			} else {
				uni.showToast({ title: response?.message || '删除失败', icon: 'none' })
			}
		}
	})
}

function openEditPopup() {
	editForm.value.title = detail.value.title || ''
	editForm.value.description = detail.value.description || ''
	editPopupRef.value?.open?.()
}

function closeEditPopup() {
	editPopupRef.value?.close?.()
}

async function confirmEdit() {
	const title = (editForm.value.title || '').trim()
	if (!title) {
		uni.showToast({ title: '标题不能为空', icon: 'none' })
		return
	}
	editSaving.value = true
	try {
		const response = await httpRequest('/homepage/update_info', {
			homepage_id: homepageId.value,
			title: title,
			description: (editForm.value.description || '').trim()
		}, { showErrorToast: false })
		if (response?.code === 200) {
			detail.value.title = title
			detail.value.description = (editForm.value.description || '').trim()
			uni.showToast({ title: '修改成功', icon: 'success' })
			closeEditPopup()
		} else {
			uni.showToast({ title: response?.message || '修改失败', icon: 'none' })
		}
	} catch (err) {
		uni.showToast({ title: '网络异常', icon: 'none' })
	} finally {
		editSaving.value = false
	}
}

async function openSharePicker() {
	sharePickerRef.value?.open?.()
	pickedShareId.value = detail.value.bind_share_id || ''
	await loadShareList()
}

async function loadShareList() {
	shareListLoading.value = true
	try {
		const targetUid = detail.value.of_uid || ''
		const response = await httpRequest('/get_share_list', { target_uid: targetUid }, { showErrorToast: false })
		if (response?.code === 200) {
			shareList.value = response.data?.share_list || []
		} else {
			shareList.value = []
		}
	} catch (err) {
		shareList.value = []
	} finally {
		shareListLoading.value = false
	}
}

function closeSharePicker() {
	sharePickerRef.value?.close?.()
}

function pickShare(shareId) {
	pickedShareId.value = shareId
}

async function confirmBindShare() {
	if (!pickedShareId.value) {
		uni.showToast({ title: '请选择分享页', icon: 'none' })
		return
	}
	const response = await httpRequest('/homepage/bind_share', {
		homepage_id: homepageId.value,
		share_id: pickedShareId.value
	}, { showErrorToast: false })
	if (response?.code === 200) {
		uni.showToast({ title: '绑定成功', icon: 'success' })
		detail.value.bind_share_id = pickedShareId.value
		closeSharePicker()
	} else {
		uni.showToast({ title: response?.message || '绑定失败', icon: 'none' })
	}
}

function goCreateShare() {
	const targetUid = detail.value.of_uid || ''
	uni.navigateTo({ url: '/pages/career/shareCreate?target_uid=' + targetUid })
}
</script>

<style lang="scss" scoped>
.myspace-detail-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	background: #FAF6EF;
}

.detail-scroll {
	flex: 1;
	overflow: hidden;
	padding: 0 0 80rpx;
}

/* ========== Hero 卡 ========== */
.hero-card {
	position: relative;
	margin: 0 32rpx 24rpx;
	padding: 40rpx 32rpx 40rpx;
	border-radius: 32rpx;
	overflow: hidden;
	box-shadow: 0 12rpx 32rpx rgba(166, 124, 82, 0.10);
}

.hero-deco, .hero-deco-2 {
	position: absolute;
	border-radius: 50%;
	pointer-events: none;
}

.hero-deco {
	width: 320rpx;
	height: 320rpx;
	top: -120rpx;
	right: -80rpx;
	opacity: 0.25;
}

.hero-deco-2 {
	width: 180rpx;
	height: 180rpx;
	bottom: -60rpx;
	left: -40rpx;
	opacity: 0.2;
}

/* 已发布：绿金色系 */
.hero-active {
	background: linear-gradient(135deg, #3A2A1A 0%, #5D4328 40%, #A67C52 100%);
}
.hero-active .hero-deco { background: radial-gradient(circle, #FFE6A8 0%, transparent 70%); }
.hero-active .hero-deco-2 { background: radial-gradient(circle, #D4AF70 0%, transparent 70%); }
.hero-active .hero-title, .hero-active .hero-desc { color: #FFFCF7; }
.hero-active .hero-desc.empty-desc { color: rgba(255, 252, 247, 0.55); }

/* 拒绝：红色系 */
.hero-rejected {
	background: linear-gradient(135deg, #4A1F1F 0%, #7A2E2E 50%, #C94C4C 100%);
}
.hero-rejected .hero-deco { background: radial-gradient(circle, #FFBABA 0%, transparent 70%); }
.hero-rejected .hero-deco-2 { background: radial-gradient(circle, #E57373 0%, transparent 70%); }
.hero-rejected .hero-title, .hero-rejected .hero-desc { color: #FFFAF0; }
.hero-rejected .hero-desc.empty-desc { color: rgba(255, 250, 240, 0.55); }

/* 静态审核中 / AI审核中：琥珀色系 */
.hero-pending_audit, .hero-ai_auditing {
	background: linear-gradient(135deg, #3A2A10 0%, #6B4C1A 50%, #C9962A 100%);
}
.hero-pending_audit .hero-deco, .hero-ai_auditing .hero-deco { background: radial-gradient(circle, #FFE89C 0%, transparent 70%); }
.hero-pending_audit .hero-deco-2, .hero-ai_auditing .hero-deco-2 { background: radial-gradient(circle, #E8B94A 0%, transparent 70%); }
.hero-pending_audit .hero-title, .hero-ai_auditing .hero-title,
.hero-pending_audit .hero-desc, .hero-ai_auditing .hero-desc { color: #FFFCF0; }
.hero-pending_audit .hero-desc.empty-desc, .hero-ai_auditing .hero-desc.empty-desc { color: rgba(255, 252, 240, 0.55); }

/* 草稿 / 其它：棕色系 暖 米色 */
.hero-draft {
	background: linear-gradient(135deg, #F7EFE2 0%, #EDE0CA 100%);
}
.hero-draft .hero-deco { background: radial-gradient(circle, rgba(166,124,82,0.3) 0%, transparent 70%); }
.hero-draft .hero-deco-2 { background: radial-gradient(circle, rgba(201,150,42,0.25) 0%, transparent 70%); }
.hero-draft .hero-title { color: #3A2A1A; }
.hero-draft .hero-desc { color: #5D4A36; }
.hero-draft .hero-desc.empty-desc { color: rgba(93, 74, 54, 0.5); }

.hero-top {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24rpx;
	position: relative;
	z-index: 1;
}

.hero-status-badge {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 18rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.18);
	backdrop-filter: blur(4px);
}

.hero-status-dot {
	width: 12rpx;
	height: 12rpx;
	border-radius: 50%;
	background: #FFC94C;
}

.badge-active .hero-status-dot { background: #6BE58A; box-shadow: 0 0 12rpx #6BE58A; }
.badge-rejected .hero-status-dot { background: #FF7A7A; box-shadow: 0 0 12rpx #FF7A7A; }
.badge-pending_audit .hero-status-dot, .badge-ai_auditing .hero-status-dot {
	background: #FFC94C;
	box-shadow: 0 0 12rpx #FFC94C;
	animation: pulse-dot 1.5s ease-in-out infinite;
}
.badge-draft .hero-status-dot { background: #B5A48F; }

@keyframes pulse-dot {
	0%, 100% { opacity: 0.5; }
	50% { opacity: 1; }
}

.hero-status-text {
	font-size: 22rpx;
	color: #FFF;
	font-weight: 600;
}

.hero-draft .hero-status-text { color: #3A2A1A; }

.hero-edit {
	display: inline-flex;
	align-items: center;
	gap: 6rpx;
	padding: 8rpx 18rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.18);
}

.hero-edit-icon {
	font-size: 24rpx;
	color: #FFF;
	font-weight: 600;
}
.hero-edit-text {
	font-size: 22rpx;
	color: #FFF;
	font-weight: 500;
}
.hero-draft .hero-edit-icon, .hero-draft .hero-edit-text { color: #3A2A1A; }

.hero-title {
	font-size: 48rpx;
	font-weight: 800;
	line-height: 1.25;
	position: relative;
	z-index: 1;
	letter-spacing: 1rpx;
}

.hero-desc {
	margin-top: 16rpx;
	font-size: 26rpx;
	line-height: 1.65;
	position: relative;
	z-index: 1;
	opacity: 0.9;
}

.empty-desc {
	opacity: 0.6;
	font-style: italic;
}

/* ========== 元信息 2x2 grid ========== */
.meta-grid {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 16rpx;
	margin: 0 32rpx 24rpx;
}

.meta-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx 20rpx;
	background: #FFFCF7;
	border-radius: 20rpx;
	border: 1rpx solid rgba(166, 124, 82, 0.08);
	box-shadow: 0 4rpx 12rpx rgba(166, 124, 82, 0.04);
}

.meta-icon {
	width: 64rpx;
	height: 64rpx;
	border-radius: 16rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.version-icon { background: linear-gradient(135deg, #E0D1B8 0%, #C9B28E 100%); }
.size-icon { background: linear-gradient(135deg, #F2DCD1 0%, #E8B9A0 100%); }
.time-icon { background: linear-gradient(135deg, #D5E4D2 0%, #9FC199 100%); }
.publish-icon { background: linear-gradient(135deg, #F3E2C0 0%, #E2B96A 100%); }

.meta-icon-text {
	font-size: 28rpx;
	color: #FFF;
	font-weight: 800;
}

.version-icon .meta-icon-text { font-size: 26rpx; }

.meta-content {
	display: flex;
	flex-direction: column;
	min-width: 0;
}

.meta-label {
	font-size: 22rpx;
	color: #9C8B78;
	line-height: 1.2;
}

.meta-value {
	margin-top: 6rpx;
	font-size: 26rpx;
	color: #3A2A1A;
	font-weight: 700;
	line-height: 1.2;
}

/* ========== 拒绝原因卡 ========== */
.reject-card {
	margin: 0 32rpx 24rpx;
	padding: 28rpx 28rpx;
	border-radius: 24rpx;
	background: linear-gradient(135deg, #FFF4F4 0%, #FFE8E8 100%);
	border: 1rpx solid rgba(229, 115, 115, 0.25);
	box-shadow: 0 8rpx 20rpx rgba(229, 115, 115, 0.08);
}

.reject-header {
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.reject-icon { font-size: 36rpx; }

.reject-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #C62828;
}

.reject-divider {
	height: 1rpx;
	background: rgba(198, 40, 40, 0.15);
	margin: 20rpx 0 16rpx;
}

.reject-text {
	font-size: 26rpx;
	color: #8B1E1E;
	line-height: 1.7;
	white-space: pre-wrap;
}

.reject-suggestion {
	margin-top: 20rpx;
	padding: 16rpx 20rpx;
	background: rgba(255, 255, 255, 0.6);
	border-radius: 14rpx;
}

.reject-suggestion-text {
	font-size: 24rpx;
	color: #8B1E1E;
}

/* ========== 审核中卡 ========== */
.audit-card {
	margin: 0 32rpx 24rpx;
	padding: 28rpx 24rpx;
	border-radius: 24rpx;
	background: linear-gradient(135deg, #FFF9EC 0%, #FFEDC8 100%);
	border: 1rpx solid rgba(201, 150, 42, 0.25);
	display: flex;
	gap: 20rpx;
	box-shadow: 0 8rpx 20rpx rgba(201, 150, 42, 0.08);
}

.audit-left {
	flex-shrink: 0;
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: rgba(201, 150, 42, 0.15);
	display: flex;
	align-items: center;
	justify-content: center;
}

.audit-spinner {
	width: 40rpx;
	height: 40rpx;
	border: 4rpx solid rgba(201, 150, 42, 0.2);
	border-top-color: #C9962A;
	border-radius: 50%;
	animation: spin 1s linear infinite;
}

@keyframes spin {
	to { transform: rotate(360deg); }
}

.audit-right {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	justify-content: center;
}

.audit-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #6B4A10;
}

.audit-sub {
	font-size: 24rpx;
	color: #8B6A2E;
	line-height: 1.5;
}

/* ========== 数据统计卡 ========== */
.stats-card {
	margin: 0 32rpx 24rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border: 1rpx solid rgba(166, 124, 82, 0.08);
	box-shadow: 0 8rpx 20rpx rgba(166, 124, 82, 0.05);
}

.stats-card-header {
	display: flex;
	align-items: center;
	gap: 10rpx;
	margin-bottom: 20rpx;
}

.stats-icon { font-size: 30rpx; }

.stats-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.stats-body {
	display: flex;
	background: rgba(166, 124, 82, 0.04);
	border-radius: 18rpx;
	padding: 12rpx;
}

.stat-block {
	flex: 1;
	padding: 12rpx 16rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.stats-divider {
	width: 1rpx;
	background: rgba(166, 124, 82, 0.1);
}

.stat-num-wrap {
	display: flex;
	align-items: baseline;
}

.stat-num {
	font-size: 48rpx;
	font-weight: 800;
	color: #3A2A1A;
	line-height: 1;
	letter-spacing: -1rpx;
	background: linear-gradient(135deg, #3A2A1A 0%, #A67C52 100%);
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
}

.stat-num.stat-report {
	background: linear-gradient(135deg, #3A2A1A 0%, #C9962A 100%);
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
}

.stat-label {
	font-size: 22rpx;
	color: #9C8B78;
}

.stat-bar {
	height: 6rpx;
	border-radius: 4rpx;
	background: rgba(166, 124, 82, 0.08);
	overflow: hidden;
}

.stat-bar-fill {
	height: 100%;
	border-radius: 4rpx;
	background: linear-gradient(90deg, #8B6F47 0%, #A67C52 100%);
	transition: width 0.5s ease;
}

.stat-bar-fill.report-fill {
	background: linear-gradient(90deg, #C9962A 0%, #E8B94A 100%);
}

/* ========== 绑定分享卡 ========== */
.bind-card {
	margin: 0 32rpx 24rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border: 1rpx solid rgba(166, 124, 82, 0.08);
	box-shadow: 0 8rpx 20rpx rgba(166, 124, 82, 0.05);
}

.bind-card-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 20rpx;
}

.bind-card-title-wrap {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.bind-card-icon { font-size: 30rpx; }

.bind-card-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.bind-action {
	font-size: 26rpx;
	color: #A67C52;
	padding: 12rpx 24rpx;
	border-radius: 24rpx;
	background: rgba(166, 124, 82, 0.1);
	font-weight: 600;
}

.bind-body {
	padding: 20rpx 24rpx;
	background: rgba(166, 124, 82, 0.04);
	border-radius: 18rpx;
}

.bind-status-wrap {
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.bind-status-dot {
	width: 14rpx;
	height: 14rpx;
	border-radius: 50%;
	background: #C4B49A;
	flex-shrink: 0;
}

.bind-status-dot.bound {
	background: #4CAF50;
	box-shadow: 0 0 0 6rpx rgba(76, 175, 80, 0.12);
}

.bind-status-text {
	font-size: 28rpx;
	font-weight: 600;
	color: #3A2A1A;
}

.bind-sub-text {
	display: block;
	margin-top: 12rpx;
	margin-left: 26rpx;
	font-size: 24rpx;
	color: #9C8B78;
	line-height: 1.5;
}

.bind-sub-text.bind-unbound {
	color: #C9782A;
}

/* ========== 操作区 ========== */
.action-section {
	margin: 0 32rpx 0;
}

.action-section-title {
	display: block;
	font-size: 26rpx;
	color: #9C8B78;
	font-weight: 600;
	margin-bottom: 16rpx;
	padding-left: 8rpx;
}

.action-grid {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 16rpx;
}

.action-card {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 28rpx 16rpx;
	border-radius: 20rpx;
	background: #FFFCF7;
	border: 1rpx solid rgba(166, 124, 82, 0.08);
	box-shadow: 0 6rpx 16rpx rgba(166, 124, 82, 0.04);
	transition: all 0.15s ease;
}

.action-card:active {
	transform: scale(0.97);
}

.action-card-icon {
	width: 64rpx;
	height: 64rpx;
	border-radius: 18rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 32rpx;
	line-height: 1;
}

.action-preview .action-card-icon {
	background: linear-gradient(135deg, #5D8F5A 0%, #94B88F 100%);
}
.action-share .action-card-icon {
	background: linear-gradient(135deg, #4A6FA5 0%, #8FB0DE 100%);
}
.action-upload .action-card-icon {
	background: linear-gradient(135deg, #A67C52 0%, #D4AE82 100%);
}
.action-delete .action-card-icon {
	background: linear-gradient(135deg, #C75454 0%, #E59A9A 100%);
}

.action-card-name {
	font-size: 26rpx;
	font-weight: 600;
	color: #3A2A1A;
}

.action-delete .action-card-name {
	color: #8B2E2E;
}

/* ========== loading 状态 ========== */
.status-box {
	display: flex;
	align-items: center;
	justify-content: center;
	flex: 1;
}

.status-text {
	font-size: 28rpx;
	color: #9C8B78;
}

/* ========== 通用弹窗 ========== */
.share-panel {
	background: #FFFCF7;
	border-radius: 32rpx 32rpx 0 0;
	padding: 32rpx;
}

.share-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24rpx;
}

.share-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.share-close {
	font-size: 48rpx;
	color: #9C8B78;
}

.share-link-box {
	display: flex;
	align-items: center;
	background: #F5F0E8;
	border-radius: 16rpx;
	padding: 24rpx;
}

.share-link-text {
	flex: 1;
	font-size: 24rpx;
	color: #6B5A48;
	word-break: break-all;
}

.share-copy-btn {
	margin-left: 16rpx;
	font-size: 26rpx;
	color: #A67C52;
	font-weight: 600;
}

.share-tip {
	margin-top: 16rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.share-friend-btn {
	margin-top: 24rpx;
	height: 88rpx;
	border-radius: 44rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	line-height: 88rpx;
}

.picker-panel {
	background: #FFFCF7;
	border-radius: 32rpx 32rpx 0 0;
	padding: 32rpx;
	max-height: 70vh;
	display: flex;
	flex-direction: column;
}

.picker-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24rpx;
}

.picker-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.picker-close {
	font-size: 48rpx;
	color: #9C8B78;
}

.picker-scroll {
	max-height: 50vh;
}

.picker-empty {
	text-align: center;
	padding: 48rpx;
	font-size: 26rpx;
	color: #9C8B78;
}

.picker-create-link {
	color: #A67C52;
}

.picker-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.picker-item {
	padding: 24rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
	border: 2rpx solid transparent;
}

.picker-item.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.picker-item-title {
	font-size: 28rpx;
	color: #3A2A1A;
	font-weight: 600;
	display: block;
}

.picker-item-meta {
	margin-top: 4rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.picker-confirm-btn {
	margin-top: 24rpx;
	height: 88rpx;
	border-radius: 44rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	display: flex;
	align-items: center;
	justify-content: center;
}

.edit-panel {
	background: #FFFCF7;
	border-radius: 32rpx 32rpx 0 0;
	padding: 32rpx;
}

.edit-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24rpx;
}

.edit-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.edit-close {
	font-size: 48rpx;
	color: #9C8B78;
}

.edit-form {
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.edit-field {
	position: relative;
}

.edit-label {
	font-size: 26rpx;
	color: #9C8B78;
	display: block;
	margin-bottom: 12rpx;
}

.edit-input {
	width: 100%;
	height: 80rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
	padding: 0 24rpx;
	font-size: 28rpx;
	color: #3A2A1A;
	box-sizing: border-box;
}

.edit-textarea {
	width: 100%;
	min-height: 120rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
	padding: 20rpx 24rpx;
	font-size: 28rpx;
	color: #3A2A1A;
	box-sizing: border-box;
}

.edit-count {
	position: absolute;
	right: 16rpx;
	bottom: 8rpx;
	font-size: 22rpx;
	color: #C4B49A;
}

.edit-readonly {
	font-size: 28rpx;
	color: #3A2A1A;
	font-weight: 600;
	display: block;
}

.edit-hint {
	font-size: 22rpx;
	color: #9C8B78;
	display: block;
	margin-top: 8rpx;
}

.edit-save-btn {
	margin-top: 32rpx;
	height: 88rpx;
	border-radius: 44rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	display: flex;
	align-items: center;
	justify-content: center;
}

.edit-save-btn.disabled {
	opacity: 0.6;
}
</style>
