<template>
	<view class="pu-page">
		<!-- ==================== 手机视图 ==================== -->
		<view v-if="mode === 'phone'" class="pu-shell">
			<view class="pu-card">
				<view class="pu-head">
					<view class="pu-seal">
						<text class="pu-seal-text">青史</text>
					</view>
					<view class="pu-head-copy">
						<text class="pu-title">把手机里的照片送回青史</text>
						<text class="pu-subtitle">照片先暂存在临时区，电脑确认后才会归档到你的生涯</text>
					</view>
				</view>

				<view class="pu-meta">
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ totalCount }}</text>
						<text class="pu-meta-label">已收到</text>
					</view>
					<view class="pu-meta-divider"></view>
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ maxFiles }}</text>
						<text class="pu-meta-label">最多张数</text>
					</view>
					<view class="pu-meta-divider"></view>
					<view class="pu-meta-item">
						<text class="pu-meta-value" :class="{ 'pu-meta-warn': expiresIn <= 120 }">{{ countdownText }}</text>
						<text class="pu-meta-label">剩余有效</text>
					</view>
				</view>

				<view v-if="errorText" class="pu-tip pu-tip-error">
					<text class="pu-tip-text">{{ errorText }}</text>
				</view>

				<!-- 已完成 -->
				<view v-if="finished" class="pu-done">
					<!-- 轮询中 -->
					<template v-if="previewMode === 'polling'">
						<view class="pu-done-mark">
							<view class="pu-spinner"></view>
							<text class="pu-done-mark-text">等待 AI 分类中</text>
						</view>
						<text class="pu-done-title">照片已送达电脑</text>
						<text class="pu-done-desc">正在识别内容、归并场次、准备分类预览…</text>
						<text class="pu-done-sub">（可关闭本页，电脑端 AI 完成后会自动保存）</text>
					</template>

					<!-- 预览就绪：完整分类工作台 -->
					<template v-else-if="previewMode === 'ready'">
						<view class="pu-preview-header">
							<text class="pu-preview-title">AI 已分好 {{ previewEvents.length }} 条 + {{ discardCount }} 张废弃</text>
							<text class="pu-preview-tip">点开每张可以改标题、删图、挪到废弃桶</text>
						</view>

						<!-- 正常事件卡片 -->
						<view v-for="(ev, idx) in previewEvents" :key="'ev-'+idx" class="pu-event-card" :class="{ 'is-open': ev._open }">
							<view class="pu-event-head" @click="ev._open = !ev._open">
								<text class="pu-event-num">#{{ idx + 1 }}</text>
								<text class="pu-event-title">{{ ev.title || '（未命名）' }}</text>
								<text class="pu-event-chev">{{ ev._open ? '▲' : '▼' }}</text>
							</view>
							<view class="pu-event-meta-row">
								<text class="pu-event-date-chip">{{ ev.startDate }}</text>
								<text class="pu-event-tag-chip">{{ ev.eventTag }}</text>
								<text v-if="ev.merge_to_event_id" class="pu-event-merge-chip">🔗 合并到已有</text>
							</view>
							<text v-if="ev.classification_basis" class="pu-event-basis">📎 {{ ev.classification_basis }}</text>

							<!-- 展开内容 -->
							<view v-if="ev._open" class="pu-event-detail">
								<view v-if="ev.images && ev.images.length" class="pu-event-img-grid">
									<view v-for="(img, ii) in ev.images" :key="img.object_key + ii" class="pu-event-img-cell">
										<image class="pu-event-img" :src="img.signed_url" mode="aspectFill" @click.stop="previewImage(img.signed_url)"></image>
										<view class="pu-event-img-badge">
											<text class="pu-event-img-badge-text">#{{ ii + 1 }}</text>
										</view>
										<view class="pu-event-img-remove" @click.stop="removeImageFromEvent(idx, ii)">
											<text class="pu-event-img-remove-text">✕</text>
										</view>
									</view>
								</view>

								<!-- 每张图的完整详情 -->
								<view v-for="(img, ii) in (ev.images || [])" :key="'meta-'+ii" class="pu-img-meta">
									<view class="pu-img-meta-head" @click="img._metaOpen = !img._metaOpen">
										<text class="pu-img-meta-num">图 #{{ ii + 1 }}</text>
										<text class="pu-img-meta-name">{{ img.file_name }}</text>
										<text class="pu-img-meta-chev">{{ img._metaOpen ? '▲' : '▼' }}</text>
									</view>
									<view v-if="img._metaOpen" class="pu-img-meta-body">
										<text class="pu-img-meta-line">⏱ 拍摄：{{ img.taken_at || '未知' }}{{ img.time_source === 'exif' ? '（EXIF）' : img.time_source ? '（⚠️' + img.time_source + '）' : '' }}</text>
										<text class="pu-img-meta-line">📍 GPS：{{ img.gps_lat ? img.gps_lat + ',' + img.gps_lon : '无' }}</text>
										<text class="pu-img-meta-line">📐 分辨率：{{ img.width }}×{{ img.height }} · {{ img.format }} · {{ formatBytes(img.size) }}</text>
										<view v-if="(ev.photos && ev.photos[ii] && ev.photos[ii].ai_analysis)" class="pu-img-ai">
											<text class="pu-img-ai-label">🤖 AI 识别：</text>
											<text class="pu-img-ai-text">{{ ev.photos[ii].ai_analysis }}</text>
										</view>
									</view>
								</view>

								<input class="pu-event-input" v-model="ev.title" placeholder="标题" />
								<textarea class="pu-event-textarea" v-model="ev.content" placeholder="正文描述" :maxlength="500"></textarea>
							</view>
						</view>

						<!-- 废弃桶 -->
						<view v-if="discardGroup && discardGroup.images && discardGroup.images.length" class="pu-discard">
							<view class="pu-discard-head" @click="discardGroup._open = !discardGroup._open">
								<text class="pu-discard-title">🗑️ 废弃桶 · {{ discardGroup.images.length }} 张</text>
								<text class="pu-discard-chev">{{ discardGroup._open ? '▲' : '▼' }}</text>
							</view>
							<view v-if="discardGroup._open" class="pu-discard-grid">
								<view v-for="(img, ii) in discardGroup.images" :key="'disc-'+ii" class="pu-event-img-cell">
									<image class="pu-event-img" :src="img.signed_url" mode="aspectFill" @click.stop="previewImage(img.signed_url)"></image>
									<view class="pu-event-img-badge">
										<text class="pu-event-img-badge-text">#{{ ii + 1 }}</text>
									</view>
									<view class="pu-event-img-restore" @click.stop="restoreImage(idx, ii)">
										<text class="pu-event-img-remove-text">↩</text>
									</view>
								</view>
							</view>
						</view>

						<!-- 操作区 -->
						<view class="pu-preview-actions">
							<view class="pu-btn pu-btn-ghost" @click="syncToBackend">
								<text class="pu-btn-text ghost">同步修改</text>
							</view>
							<view class="pu-btn pu-btn-primary" @click="confirmAll">
								<text class="pu-btn-text">确认并写入</text>
							</view>
						</view>
					</template>

					<!-- 已确认 -->
					<template v-else-if="previewMode === 'confirmed'">
						<view class="pu-done-mark">
							<text class="pu-done-mark-text">✅ 已确认</text>
						</view>
						<text class="pu-done-title">整理完成</text>
						<text class="pu-done-desc">AI 正在把这些图片写入青史永存的生涯记录…</text>
					</template>

					<!-- 超时 -->
					<template v-else-if="previewMode === 'timeout'">
						<view class="pu-done-mark">
							<text class="pu-done-mark-text">⏳ 等待超时</text>
						</view>
						<text class="pu-done-title">电脑端还在处理</text>
						<text class="pu-done-desc">请回到电脑查看进度，手机端可以关闭了</text>
					</template>
				</view>

				<template v-else>
					<!-- 已选照片列表 -->
					<scroll-view v-if="queue.length" class="pu-list" scroll-y="true" :show-scrollbar="false">
						<view v-for="(item, index) in queue" :key="`${item.name}-${index}`" class="pu-item">
							<image class="pu-thumb" :src="item.path" mode="aspectFill"></image>
							<view class="pu-item-body">
								<text class="pu-item-name">{{ item.name }}</text>
								<view class="pu-item-state">
									<text class="pu-state-text" :class="`is-${item.state}`">{{ stateText(item) }}</text>
								</view>
								<view v-if="item.state === 'uploading'" class="pu-progress">
									<view class="pu-progress-inner" :style="{ width: `${item.progress}%` }"></view>
								</view>
							</view>
							<view v-if="item.state === 'failed'" class="pu-retry" @click="retryItem(item)">
								<text class="pu-retry-text">重试</text>
							</view>
						</view>
					</scroll-view>

					<view v-else class="pu-empty" @click="choosePhotos">
						<text class="pu-empty-title">还没有选择照片</text>
						<text class="pu-empty-desc">点这里或下方按钮，从相册选择或直接拍摄</text>
					</view>

					<view class="pu-actions">
						<view class="pu-btn pu-btn-ghost" :class="{ 'is-disabled': !canChoose }" @click="choosePhotos">
							<text class="pu-btn-text ghost">{{ canChoose ? '选择照片' : '已达上限' }}</text>
						</view>
						<view class="pu-btn pu-btn-primary" :class="{ 'is-disabled': !canFinish }" @click="finishUpload">
							<text class="pu-btn-text">{{ finishButtonText }}</text>
						</view>
					</view>

					<text class="pu-foot-tip">最多同时暂存 {{ maxFiles }} 张；照片会原样保留，不会在手机上压缩</text>
				</template>
			</view>
		</view>

		<!-- ==================== 电脑视图 ==================== -->
		<view v-else-if="mode === 'desktop'" class="pu-shell">
			<view class="pu-card">
				<view class="pu-head">
					<view class="pu-seal">
						<text class="pu-seal-text">青史</text>
					</view>
					<view class="pu-head-copy">
						<text class="pu-title">{{ desktopTitle }}</text>
						<text class="pu-subtitle">{{ desktopSubtitle }}</text>
					</view>
				</view>

				<view class="pu-meta">
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ desktopFileCount }}</text>
						<text class="pu-meta-label">手机已传</text>
					</view>
					<view class="pu-meta-divider"></view>
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ desktopStatusText }}</text>
						<text class="pu-meta-label">当前状态</text>
					</view>
				</view>

				<view v-if="desktopNeedLogin" class="pu-empty">
					<text class="pu-empty-title">需要先登录</text>
					<text class="pu-empty-desc">登录后才能查看这台电脑的上传会话</text>
					<view class="pu-btn pu-btn-primary pu-btn-single" @click="goLogin">
						<text class="pu-btn-text">去登录</text>
					</view>
				</view>

				<template v-else>
					<view v-if="errorText" class="pu-tip pu-tip-error">
						<text class="pu-tip-text">{{ errorText }}</text>
					</view>

					<scroll-view v-if="desktopFiles.length" class="pu-list" scroll-y="true" :show-scrollbar="false">
						<view v-for="(item, index) in desktopFiles" :key="`${item.file_name}-${index}`" class="pu-item">
							<image class="pu-thumb" :src="item.url" mode="aspectFill"></image>
							<view class="pu-item-body">
								<text class="pu-item-name">{{ item.file_name }}</text>
								<text class="pu-item-sub">{{ formatSize(item.file_size) }}{{ item.taken_at ? ` · ${item.taken_at}` : '' }}</text>
							</view>
						</view>
					</scroll-view>

					<view v-else class="pu-empty">
						<text class="pu-empty-title">等待手机上传</text>
						<text class="pu-empty-desc">请用手机扫描二维码后选择照片</text>
					</view>

					<view class="pu-actions">
						<view class="pu-btn pu-btn-ghost" :class="{ 'is-disabled': desktopBusy }" @click="desktopCancel">
							<text class="pu-btn-text ghost">取消本次上传</text>
						</view>
						<view class="pu-btn pu-btn-primary" :class="{ 'is-disabled': desktopBusy || !desktopFileCount }" @click="desktopFinish">
							<text class="pu-btn-text">我已传完</text>
						</view>
					</view>
				</template>
			</view>
		</view>

		<!-- ==================== 参数缺失 ==================== -->
		<view v-else class="pu-shell">
			<view class="pu-card">
				<view class="pu-empty">
					<text class="pu-empty-title">上传链接无效</text>
					<text class="pu-empty-desc">请回到电脑，让青史插件重新生成二维码</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { getCurrentUid, httpRequest } from '@/utils/request'

const mode = ref('invalid')
const sessionId = ref('')
const phoneToken = ref('')

const queue = ref([])
const finished = ref(false)
const errorText = ref('')
const maxFiles = ref(50)
const expiresIn = ref(0)
const initialFileCount = ref(0)

// AI 分类预览
const previewMode = ref('none') // none | polling | ready | confirmed
const previewEvents = ref([])
const discardGroup = ref(null)
const previewPollTimer = ref(null)

const discardCount = computed(() => {
	if (discardGroup.value && discardGroup.value.images) return discardGroup.value.images.length
	return 0
})

function formatBytes(bytes) {
	if (!bytes) return '0B'
	if (bytes < 1024) return bytes + 'B'
	if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + 'KB'
	return (bytes / 1024 / 1024).toFixed(1) + 'MB'
}

function previewImage(url) {
	uni.previewImage({ urls: [url], current: url })
}

function removeImageFromEvent(eventIdx, imgIdx) {
	const ev = previewEvents.value[eventIdx]
	if (!ev || !ev.images || !ev.images[imgIdx]) return
	const removed = ev.images.splice(imgIdx, 1)[0]
	if (!discardGroup.value) discardGroup.value = { images: [], file_keys: [], title: '废弃', discard: true }
	discardGroup.value.images.push(removed)
	if (removed.object_key) discardGroup.value.file_keys.push(removed.object_key)
	uni.showToast({ title: '已移到废弃桶', icon: 'none' })
}

function restoreImage(eventIdx, imgIdx) {
	if (!discardGroup.value || !discardGroup.value.images || !discardGroup.value.images[imgIdx]) return
	const removed = discardGroup.value.images.splice(imgIdx, 1)[0]
	if (discardGroup.value.file_keys) discardGroup.value.file_keys.splice(imgIdx, 1)
	// 塞回第一个事件（如果有），否则新建一个
	if (previewEvents.value.length > 0) {
		previewEvents.value[0].images.unshift(removed)
	} else {
		previewEvents.value.push({
			title: '未分类',
			startDate: new Date().toISOString().slice(0, 10),
			eventTag: 'memory',
			content: '',
			file_keys: [removed.object_key],
			images: [removed],
			_open: true,
		})
	}
	uni.showToast({ title: '已恢复', icon: 'none' })
}

async function syncToBackend() {
	const planned_events = previewEvents.value.map((ev) => {
		const ev_copy = { ...ev }
		ev_copy.file_keys = (ev.images || []).map((img) => img.object_key).filter(Boolean)
		delete ev_copy.images
		delete ev_copy._open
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
	uni.showLoading({ title: '同步中', mask: true })
	const res = await api('/phone_upload/preview_update', {
		session_id: sessionId.value,
		token: phoneToken.value,
		planned_events,
		discard_group: discard_copy,
	})
	uni.hideLoading()
	if (res && res.code === 200) {
		uni.showToast({ title: '已同步到电脑', icon: 'success' })
	} else {
		uni.showToast({ title: res?.message || '同步失败', icon: 'none' })
	}
}

async function confirmAll() {
	// 先同步一次，再 confirm
	await syncToBackend()
	uni.showLoading({ title: '确认中', mask: true })
	const res = await api('/phone_upload/confirm', {
		session_id: sessionId.value,
		token: phoneToken.value,
	})
	uni.hideLoading()
	if (res && res.code === 200) {
		previewMode.value = 'confirmed'
	} else {
		uni.showToast({ title: res?.message || '确认失败', icon: 'none' })
	}
}
let running = false
let countdownTimer = null

const desktopFiles = ref([])
const desktopStatus = ref('')
const desktopNeedLogin = ref(false)
const desktopBusy = ref(false)
let pollTimer = null

const successCount = computed(() => queue.value.filter((item) => item.state === 'success').length)
const pendingCount = computed(() => queue.value.filter((item) => item.state === 'pending' || item.state === 'uploading').length)
const totalCount = computed(() => initialFileCount.value + successCount.value)
const canChoose = computed(() => !finished.value && expiresIn.value > 0 && totalCount.value < maxFiles.value)
const canFinish = computed(() => !finished.value && expiresIn.value > 0 && pendingCount.value === 0 && totalCount.value > 0)
const finishButtonText = computed(() => {
	if (pendingCount.value > 0) return `上传中 ${pendingCount.value} 张`
	if (!totalCount.value) return '完成，通知电脑'
	return '完成，通知电脑'
})

const countdownText = computed(() => {
	const seconds = Math.max(0, Number(expiresIn.value) || 0)
	const minute = Math.floor(seconds / 60)
	const second = seconds % 60
	return `${String(minute).padStart(2, '0')}:${String(second).padStart(2, '0')}`
})

const desktopFileCount = computed(() => desktopFiles.value.length)
const desktopStatusText = computed(() => {
	const map = {
		waiting: '等待扫码',
		uploading: '手机上传中',
		completed: '已传完',
		importing: '电脑整理中',
		done: '已归档',
		expired: '已过期',
		canceled: '已取消'
	}
	return map[desktopStatus.value] || '等待中'
})
const desktopTitle = computed(() => {
	if (desktopStatus.value === 'done') return '照片已归档'
	if (desktopStatus.value === 'importing') return '正在把照片归档到生涯'
	if (desktopStatus.value === 'canceled' || desktopStatus.value === 'expired') return '本次上传已结束'
	return '手机正在上传照片'
})
const desktopSubtitle = computed(() => {
	if (desktopStatus.value === 'done') return '临时区已清理，照片已进入你的生涯记录'
	if (desktopStatus.value === 'importing') return '请在青史插件窗口中确认分类与生涯归属'
	if (desktopStatus.value === 'canceled' || desktopStatus.value === 'expired') return '如需继续，请让插件重新生成二维码'
	return '保持本页打开，照片到达后会自动显示'
})

function api(path, data, needAuth = false) {
	return httpRequest(path, data, {
		needAccessToken: needAuth,
		autoRefreshAccessToken: needAuth,
		showErrorToast: false,
		showServerErrorMessage: false
	})
}

function filenameFromPath(filePath) {
	const text = String(filePath || '').replace(/\\/g, '/').split('/').pop() || ''
	return decodeURIComponent(text)
}

function contentTypeOf(fileName) {
	const extension = String(fileName || '').split('.').pop()?.toLowerCase() || ''
	const map = { jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', gif: 'image/gif', heic: 'image/heic', heif: 'image/heif' }
	return map[extension] || 'application/octet-stream'
}

function ensureExtension(fileName, contentType) {
	const name = String(fileName || '').trim()
	if (!name) return ''
	if (name.includes('.')) return name
	const extension = String(contentType || '').split('/').pop()?.toLowerCase() || 'jpg'
	return `${name}.${extension === 'jpeg' ? 'jpg' : extension}`
}

function parseTakenAt(fileName) {
	const text = String(fileName || '')
	let matched = text.match(/(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})[-_ T]?(\d{2})[-_.:]?(\d{2})[-_.:]?(\d{2})/)
	if (matched) {
		return `${matched[1]}-${matched[2]}-${matched[3]}T${matched[4]}:${matched[5]}:${matched[6]}`
	}
	matched = text.match(/(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})/)
	if (matched) {
		return `${matched[1]}-${matched[2]}-${matched[3]}T00:00:00`
	}
	return ''
}

function formatSize(fileSize) {
	const size = Number(fileSize || 0)
	if (size >= 1024 * 1024) return `${(size / (1024 * 1024)).toFixed(1)}MB`
	if (size >= 1024) return `${Math.ceil(size / 1024)}KB`
	return `${size}B`
}

function stateText(item) {
	const map = { pending: '等待上传', uploading: `上传中 ${item.progress}%`, success: '已上传', failed: '上传失败' }
	return item.state === 'failed' && item.error ? `失败：${item.error}` : map[item.state] || ''
}

function normalizePicked(chooseResult) {
	const paths = Array.isArray(chooseResult.tempFilePaths) ? chooseResult.tempFilePaths : []
	const rawFiles = Array.isArray(chooseResult.tempFiles) ? chooseResult.tempFiles : []
	return paths.map((path, index) => {
		const raw = rawFiles[index] || {}
		const rawPath = raw.path || raw.tempFilePath || path
		const rawName = raw.name || filenameFromPath(rawPath) || `photo_${Date.now()}_${index}.jpg`
		const contentType = raw.type || contentTypeOf(rawName)
		return {
			path: rawPath,
			name: ensureExtension(rawName, contentType),
			size: Number(raw.size || 0),
			type: contentType,
			progress: 0,
			state: 'pending',
			error: ''
		}
	})
}

function choosePhotos() {
	if (!canChoose.value) return
	const remain = maxFiles.value - totalCount.value
	// #ifdef H5
	// uni.chooseImage 在 H5 端最多只给 9 张，改用原生 input 多选，上限交给后端控制
	pickFilesByInput(remain).then((files) => {
		if (!files.length) return
		queue.value.push(...normalizeFileList(files))
		runQueue()
	})
	// #endif
	// #ifndef H5
	uni.chooseImage({
		count: Math.max(1, Math.min(maxFiles.value || 50, remain)),
		sizeType: ['original'],
		sourceType: ['album', 'camera'],
		success: (result) => {
			const picked = normalizePicked(result)
			if (!picked.length) return
			queue.value.push(...picked)
			runQueue()
		},
		fail: (error) => {
			const message = String(error?.errMsg || '')
			if (message.includes('cancel')) return
			uni.showToast({ title: '选择照片失败', icon: 'none' })
		}
	})
	// #endif
}

// #ifdef H5
function pickFilesByInput(limit) {
	return new Promise((resolve) => {
		const input = document.createElement('input')
		input.type = 'file'
		// 注意：微信内置浏览器对 accept="image/*" 会强制跳微信自己的选图器（硬卡 9 张）；
		// 写成具体 MIME 列表 → 跳系统原生选图器（iOS/Android 系统都没 9 张限制）
		input.accept = 'image/jpeg,image/png,image/heic,image/heif,image/webp,image/gif'
		input.multiple = true
		input.style.position = 'fixed'
		input.style.left = '-9999px'
		document.body.appendChild(input)
		let settled = false
		const finish = (files) => {
			if (settled) return
			settled = true
			clearTimeout(timer)
			document.body.removeChild(input)
			resolve(files)
		}
		const timer = setTimeout(() => finish([]), 60000)
		input.addEventListener('change', () => finish(Array.from(input.files || []).slice(0, Math.max(1, limit))))
		input.addEventListener('cancel', () => finish([]))
		input.click()
	})
}

function normalizeFileList(files) {
	return files.map((file, index) => {
		const rawName = file.name || `photo_${Date.now()}_${index}.jpg`
		const contentType = file.type || contentTypeOf(rawName)
		return {
			path: URL.createObjectURL(file),
			file,
			name: ensureExtension(rawName, contentType),
			size: Number(file.size || 0),
			type: contentType,
			progress: 0,
			state: 'pending',
			error: ''
		}
	})
}
// #endif

function retryItem(item) {
	if (item.state !== 'failed') return
	item.error = ''
	item.progress = 0
	item.state = 'pending'
	runQueue()
}

function uploadFilePromise(options, onProgress) {
	return new Promise((resolve, reject) => {
		const task = uni.uploadFile({
			...options,
			success: resolve,
			fail: reject
		})
		if (typeof onProgress === 'function' && task && typeof task.onProgressUpdate === 'function') {
			task.onProgressUpdate((result) => onProgress(Number(result.progress) || 0))
		}
	})
}

async function runQueue() {
	if (running) return
	running = true
	try {
		while (true) {
			const next = queue.value.find((item) => item.state === 'pending')
			if (!next) break
			if (expiresIn.value <= 0) {
				next.state = 'failed'
				next.error = '二维码已过期'
				continue
			}
			await uploadOne(next)
		}
	} finally {
		running = false
	}
}

async function uploadOne(item) {
	item.state = 'uploading'
	item.progress = 0
	item.error = ''
	try {
		const signResponse = await api('/phone_upload/sign', {
			session_id: sessionId.value,
			token: phoneToken.value,
			file_name: item.name,
			file_size: item.size
		})
		if (!signResponse || signResponse.code !== 200 || !signResponse.data) {
			throw new Error(signResponse?.message || '获取上传凭证失败')
		}
		const signature = signResponse.data
		const uploadResponse = await uploadFilePromise({
			url: signature.host,
			filePath: item.path,
			name: 'file',
			formData: {
				key: signature.key,
				policy: signature.policy,
				OSSAccessKeyId: signature.access_key_id,
				Signature: signature.signature,
				success_action_status: signature.success_action_status || '200'
			}
		}, (progress) => {
			item.progress = progress
		})
		const statusCode = Number(uploadResponse?.statusCode || 0)
		if (statusCode < 200 || statusCode >= 300) {
			throw new Error(`直传失败（${statusCode || '网络异常'}）`)
		}
		const completeResponse = await api('/phone_upload/complete', {
			session_id: sessionId.value,
			token: phoneToken.value,
			object_key: signature.key,
			file_name: item.name,
			file_size: item.size,
			content_type: item.type || contentTypeOf(item.name),
			taken_at: parseTakenAt(item.name)
		})
		if (!completeResponse || completeResponse.code !== 200) {
			throw new Error(completeResponse?.message || '登记失败')
		}
		item.state = 'success'
		item.progress = 100
	} catch (error) {
		item.state = 'failed'
		item.error = String(error?.message || '上传失败')
	}
}

async function finishUpload() {
	if (!canFinish.value) return
	uni.showLoading({ title: '通知电脑', mask: true })
	const response = await api('/phone_upload/finish', {
		session_id: sessionId.value,
		token: phoneToken.value
	})
	uni.hideLoading()
	if (!response || response.code !== 200) {
		uni.showToast({ title: response?.message || '通知失败', icon: 'none' })
		return
	}
	finished.value = true
	startPreviewPolling()
}

async function startPreviewPolling() {
	previewMode.value = 'polling'
	let attempts = 0
	const maxAttempts = 60 // 最多等 5 分钟（5s 一次）
	const poll = async () => {
		attempts++
		if (attempts > maxAttempts) {
			previewMode.value = 'timeout'
			return
		}
		try {
			const res = await api('/phone_upload/preview_read', {
				session_id: sessionId.value,
				token: phoneToken.value
			})
			if (res && res.code === 200 && res.data && res.data.has_preview) {
				previewEvents.value = res.data.planned_events || []
				discardGroup.value = res.data.discard_group || null
				// 默认展开第一个事件，方便用户立即看到
				if (previewEvents.value.length > 0) {
					previewEvents.value[0]._open = true
				}
				previewMode.value = 'ready'
				stopPreviewPolling()
				return
			}
		} catch (e) {
			// 静默，继续轮询
		}
	}
	poll()
	previewPollTimer.value = setInterval(poll, 5000)
}

function stopPreviewPolling() {
	if (previewPollTimer.value) {
		clearInterval(previewPollTimer.value)
		previewPollTimer.value = null
	}
}

function confirmPreview() {
	previewMode.value = 'confirmed'
	// TODO: 调后端 confirm 写入接口（目前后端还没这个）
	uni.showToast({ title: '已确认，电脑端会自动保存', icon: 'success' })
}

function startCountdown() {
	stopCountdown()
	countdownTimer = setInterval(() => {
		if (expiresIn.value > 0) {
			expiresIn.value -= 1
		}
	}, 1000)
}

function stopCountdown() {
	if (countdownTimer) {
		clearInterval(countdownTimer)
		countdownTimer = null
	}
}

async function loadPhoneSession() {
	uni.showLoading({ title: '加载中', mask: true })
	const response = await api('/phone_upload/info', {
		session_id: sessionId.value,
		token: phoneToken.value
	})
	uni.hideLoading()
	if (!response || response.code !== 200 || !response.data) {
		errorText.value = response?.message || '二维码已失效，请在电脑上重新发起上传'
		expiresIn.value = 0
		return
	}
	const data = response.data
	maxFiles.value = Number(data.max_files || 50)
	expiresIn.value = Number(data.expires_in || 0)
	initialFileCount.value = Number(data.file_count || 0)
	desktopStatus.value = String(data.status || '')
	if (['completed', 'importing', 'done'].includes(desktopStatus.value)) {
		finished.value = true
	}
	startCountdown()
	errorText.value = ''
}

async function pollDesktopStatus() {
	const response = await api('/phone_upload/status', { session_id: sessionId.value }, true)
	if (!response || response.code !== 200) {
		errorText.value = response?.message || ''
		return
	}
	const data = response.data
	if (!data) {
		errorText.value = '当前没有上传会话'
		return
	}
	errorText.value = ''
	desktopStatus.value = String(data.status || '')
	desktopFiles.value = Array.isArray(data.files) ? data.files : []
	if (['done', 'canceled', 'expired'].includes(desktopStatus.value)) {
		stopPolling()
	}
}

function startPolling() {
	stopPolling()
	pollDesktopStatus()
	pollTimer = setInterval(pollDesktopStatus, 2000)
}

function stopPolling() {
	if (pollTimer) {
		clearInterval(pollTimer)
		pollTimer = null
	}
}

async function desktopFinish() {
	if (desktopBusy.value) return
	desktopBusy.value = true
	const response = await api('/phone_upload/finish', { session_id: sessionId.value }, true)
	if (!response || response.code !== 200) {
		uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
	} else {
		uni.showToast({ title: '已标记完成', icon: 'success' })
	}
	desktopBusy.value = false
}

async function desktopCancel() {
	if (desktopBusy.value) return
	desktopBusy.value = true
	const response = await api('/phone_upload/cancel', { session_id: sessionId.value }, true)
	if (!response || response.code !== 200) {
		uni.showToast({ title: response?.message || '取消失败', icon: 'none' })
	} else {
		uni.showToast({ title: '已取消', icon: 'success' })
		desktopFiles.value = []
		desktopStatus.value = 'canceled'
		stopPolling()
	}
	desktopBusy.value = false
}

function goLogin() {
	uni.navigateTo({ url: APP_CONFIG.loginPagePath })
}

onLoad((options = {}) => {
	const sid = String(options.sid || '').trim()
	const token = String(options.t || options.token || '').trim()
	sessionId.value = sid
	phoneToken.value = token

	if (sid && token) {
		mode.value = 'phone'
		loadPhoneSession()
		return
	}
	if (sid) {
		mode.value = 'desktop'
		if (!getCurrentUid()) {
			desktopNeedLogin.value = true
			return
		}
		startPolling()
		return
	}
	mode.value = 'invalid'
})

onUnload(() => {
	stopCountdown()
	stopPolling()
})
</script>

<style scoped>
.pu-page {
	min-height: 100vh;
	padding: 32rpx 28rpx 64rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at 50% 0%, #fdf8ee 0%, #f7efe0 46%, #efe3cf 100%);
}

.pu-shell {
	max-width: 720rpx;
	margin: 0 auto;
}

.pu-card {
	position: relative;
	border-radius: 32rpx;
	padding: 36rpx 30rpx 32rpx;
	background: linear-gradient(180deg, #fffdf8 0%, #fdf6ea 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 20rpx 56rpx rgba(111, 86, 71, 0.12);
}

.pu-head {
	display: flex;
	align-items: center;
	gap: 20rpx;
}

.pu-seal {
	width: 76rpx;
	height: 76rpx;
	border-radius: 18rpx;
	background: linear-gradient(150deg, #b66234 0%, #8a4b2a 100%);
	box-shadow: 0 10rpx 22rpx rgba(138, 75, 42, 0.28);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.pu-seal-text {
	font-size: 26rpx;
	font-weight: 700;
	letter-spacing: 2rpx;
	color: #fff7ea;
}

.pu-head-copy {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.pu-title {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.pu-subtitle {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

.pu-meta {
	margin-top: 28rpx;
	padding: 20rpx 8rpx;
	border-radius: 22rpx;
	background: rgba(138, 109, 59, 0.06);
	display: flex;
	align-items: center;
}

.pu-meta-item {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
}

.pu-meta-value {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	font-variant-numeric: tabular-nums;
}

.pu-meta-value.pu-meta-warn {
	color: #b66234;
}

.pu-meta-label {
	font-size: 20rpx;
	color: var(--vus-text-light);
}

.pu-meta-divider {
	width: 2rpx;
	height: 44rpx;
	background: rgba(138, 109, 59, 0.14);
}

.pu-tip {
	margin-top: 22rpx;
	padding: 18rpx 22rpx;
	border-radius: 16rpx;
	background: rgba(214, 154, 66, 0.12);
}

.pu-tip-error {
	background: rgba(182, 98, 52, 0.12);
}

.pu-tip-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: var(--vus-accent);
}

.pu-list {
	margin-top: 26rpx;
	max-height: 620rpx;
}

.pu-item {
	display: flex;
	align-items: center;
	gap: 18rpx;
	padding: 16rpx 18rpx;
	margin-bottom: 14rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.72);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.pu-thumb {
	width: 92rpx;
	height: 92rpx;
	border-radius: 14rpx;
	background: #efe3cf;
	flex-shrink: 0;
}

.pu-item-body {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.pu-item-name {
	font-size: 24rpx;
	color: var(--vus-text-body);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.pu-item-sub {
	font-size: 20rpx;
	color: var(--vus-text-light);
}

.pu-state-text {
	font-size: 20rpx;
	color: var(--vus-text-muted);
}

.pu-state-text.is-uploading {
	color: var(--vus-primary);
}

.pu-state-text.is-success {
	color: #4e7a4b;
}

.pu-state-text.is-failed {
	color: #b66234;
}

.pu-progress {
	height: 6rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.12);
	overflow: hidden;
}

.pu-progress-inner {
	height: 100%;
	border-radius: 999rpx;
	background: linear-gradient(90deg, #d79a42 0%, #8a4b2a 100%);
	transition: width 0.2s ease;
}

.pu-retry {
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.1);
}

.pu-retry-text {
	font-size: 20rpx;
	color: var(--vus-accent);
}

.pu-empty {
	margin-top: 36rpx;
	padding: 56rpx 24rpx;
	border-radius: 24rpx;
	border: 2rpx dashed rgba(138, 109, 59, 0.22);
	background: rgba(255, 255, 255, 0.5);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.pu-empty-title {
	font-size: 28rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.pu-empty-desc {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	text-align: center;
}

.pu-actions {
	margin-top: 30rpx;
	display: flex;
	gap: 18rpx;
}

.pu-btn {
	flex: 1;
	height: 88rpx;
	border-radius: 999rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
}

.pu-btn-single {
	margin-top: 26rpx;
	width: 100%;
}

.pu-btn-primary {
	background: linear-gradient(160deg, #9a5a33 0%, #8a4b2a 55%, #6f3a1f 100%);
	box-shadow: 0 12rpx 26rpx rgba(138, 75, 42, 0.28);
}

.pu-btn-ghost {
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.16);
}

.pu-btn.is-disabled {
	opacity: 0.45;
}

.pu-btn-text {
	font-size: 28rpx;
	font-weight: 700;
	color: #fff8ed;
}

.pu-btn-text.ghost {
	color: var(--vus-primary-dark);
}

.pu-foot-tip {
	display: block;
	margin-top: 24rpx;
	font-size: 20rpx;
	line-height: 1.6;
	color: var(--vus-text-light);
	text-align: center;
}

.pu-done {
	margin-top: 34rpx;
	padding: 48rpx 24rpx;
	border-radius: 24rpx;
	background: rgba(138, 109, 59, 0.06);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
}

.pu-done-mark {
	padding: 12rpx 28rpx;
	border-radius: 999rpx;
	background: linear-gradient(150deg, #b66234 0%, #8a4b2a 100%);
}

.pu-done-mark-text {
	font-size: 22rpx;
	font-weight: 700;
	letter-spacing: 2rpx;
	color: #fff7ea;
}

.pu-done-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.pu-done-desc {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	text-align: center;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.pu-page {
		padding: 48px 32px 72px;
	}

	.pu-shell {
		max-width: 560px;
	}

	.pu-card {
		border-radius: 22px;
		padding: 28px 26px 24px;
	}

	.pu-seal {
		width: 52px;
		height: 52px;
		border-radius: 13px;
	}

	.pu-seal-text {
		font-size: 16px;
	}

	.pu-title {
		font-size: 20px;
	}

	.pu-subtitle {
		font-size: 13px;
	}

	.pu-meta {
		margin-top: 20px;
		padding: 14px 4px;
		border-radius: 14px;
	}

	.pu-meta-value {
		font-size: 19px;
	}

	.pu-meta-label {
		font-size: 12px;
	}

	.pu-list {
		margin-top: 18px;
		max-height: 430px;
	}

	.pu-item {
		padding: 10px 12px;
		margin-bottom: 9px;
		border-radius: 13px;
		gap: 12px;
	}

	.pu-thumb {
		width: 58px;
		height: 58px;
		border-radius: 9px;
	}

	.pu-item-name {
		font-size: 13px;
	}

	.pu-item-sub,
	.pu-state-text,
	.pu-retry-text {
		font-size: 12px;
	}

	.pu-actions {
		margin-top: 20px;
		gap: 12px;
	}

	.pu-btn {
		height: 48px;
	}

	.pu-btn-text {
		font-size: 15px;
	}

	.pu-empty {
		margin-top: 22px;
		padding: 34px 16px;
		border-radius: 16px;
	}

	.pu-empty-title {
		font-size: 16px;
	}

	.pu-empty-desc,
	.pu-tip-text,
	.pu-done-desc {
		font-size: 13px;
	}

	.pu-done {
		margin-top: 22px;
		padding: 30px 16px;
		border-radius: 16px;
	}

	.pu-done-title {
		font-size: 18px;
	}
}
/* #endif */

/* === AI 分类预览新样式 === */
.pu-spinner {
	width: 40px;
	height: 40px;
	border: 3px solid #e0e0e0;
	border-top-color: #4a9eff;
	border-radius: 50%;
	animation: pu-spin 0.8s linear infinite;
	margin: 0 auto 12px;
}
@keyframes pu-spin { to { transform: rotate(360deg); } }

.pu-done-sub {
	font-size: 13px;
	color: #999;
	margin-top: 4px;
}

.pu-preview { margin-top: 16px; }
.pu-preview-title {
	font-size: 15px;
	font-weight: 600;
	color: #333;
	display: block;
	margin-bottom: 12px;
}

.pu-event-card {
	background: #fff;
	border-radius: 12px;
	padding: 14px;
	margin-bottom: 12px;
	box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.pu-event-images {
	display: flex;
	flex-wrap: wrap;
	gap: 4px;
	margin-bottom: 10px;
}
.pu-event-img {
	width: calc(33.33% - 3px);
	aspect-ratio: 1;
	border-radius: 6px;
	background: #f5f5f5;
}
.pu-event-img-more {
	width: calc(33.33% - 3px);
	aspect-ratio: 1;
	border-radius: 6px;
	background: rgba(0,0,0,0.55);
	display: flex;
	align-items: center;
	justify-content: center;
}
.pu-event-img-more-text {
	color: #fff;
	font-size: 18px;
	font-weight: 600;
}

.pu-event-input, .pu-event-textarea {
	width: 100%;
	box-sizing: border-box;
	padding: 8px 10px;
	border: 1px solid #e8e8e8;
	border-radius: 8px;
	font-size: 14px;
	background: #fafafa;
	margin-bottom: 6px;
}
.pu-event-title-input {
	font-size: 15px;
	font-weight: 600;
	background: #fff;
	border-color: transparent;
	padding-left: 0;
}
.pu-event-meta {
	display: flex;
	gap: 8px;
	margin-bottom: 6px;
}
.pu-event-date {
	font-size: 12px;
	color: #888;
	background: #f0f0f0;
	padding: 2px 8px;
	border-radius: 10px;
}
.pu-event-tag {
	font-size: 12px;
	color: #4a9eff;
	background: rgba(74,158,255,0.1);
	padding: 2px 8px;
	border-radius: 10px;
}
.pu-event-textarea {
	min-height: 60px;
	resize: vertical;
	line-height: 1.5;
}

.pu-confirm-btn {
	background: linear-gradient(135deg, #4a9eff, #6c5ce7);
	color: #fff;
	text-align: center;
	padding: 14px;
	border-radius: 24px;
	margin-top: 8px;
}
.pu-confirm-btn-text {
	font-size: 16px;
	font-weight: 600;
	color: #fff;
}

/* === 分类工作台新样式 === */
.pu-preview-header {
	background: linear-gradient(135deg, rgba(74,158,255,0.08), rgba(108,92,231,0.08));
	border-radius: 12px;
	padding: 12px 14px;
	margin-bottom: 14px;
}
.pu-preview-tip {
	font-size: 12px;
	color: #888;
	display: block;
	margin-top: 4px;
}

.pu-event-card {
	background: #fff;
	border-radius: 12px;
	margin-bottom: 10px;
	box-shadow: 0 1px 3px rgba(0,0,0,0.05);
	overflow: hidden;
}
.pu-event-head {
	display: flex;
	align-items: center;
	padding: 12px 14px;
	cursor: pointer;
	gap: 8px;
}
.pu-event-num {
	font-size: 12px;
	font-weight: 700;
	color: #4a9eff;
	background: rgba(74,158,255,0.1);
	padding: 2px 8px;
	border-radius: 10px;
}
.pu-event-head .pu-event-title {
	flex: 1;
	font-size: 15px;
	font-weight: 600;
	color: #222;
}
.pu-event-chev {
	font-size: 10px;
	color: #999;
}
.pu-event-meta-row {
	display: flex;
	gap: 6px;
	padding: 0 14px 8px;
	flex-wrap: wrap;
}
.pu-event-date-chip, .pu-event-tag-chip, .pu-event-merge-chip {
	font-size: 11px;
	padding: 2px 8px;
	border-radius: 10px;
}
.pu-event-date-chip { background: #f0f0f0; color: #666; }
.pu-event-tag-chip { background: rgba(74,158,255,0.1); color: #4a9eff; }
.pu-event-merge-chip { background: rgba(255,159,64,0.15); color: #e67e22; }
.pu-event-basis {
	font-size: 12px;
	color: #888;
	padding: 0 14px 8px;
	display: block;
	line-height: 1.5;
}

.pu-event-detail { padding: 8px 14px 14px; border-top: 1px solid #f0f0f0; }
.pu-event-img-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 4px;
	margin-bottom: 10px;
}
.pu-event-img-cell {
	width: calc(25% - 3px);
	position: relative;
	aspect-ratio: 1;
}
.pu-event-img {
	width: 100%;
	height: 100%;
	border-radius: 6px;
	background: #f5f5f5;
}
.pu-event-img-badge {
	position: absolute;
	top: 2px;
	left: 2px;
	background: rgba(0,0,0,0.55);
	padding: 0 5px;
	border-radius: 8px;
}
.pu-event-img-badge-text {
	font-size: 10px;
	color: #fff;
	font-weight: 600;
}
.pu-event-img-remove {
	position: absolute;
	top: 2px;
	right: 2px;
	background: rgba(231,76,60,0.85);
	width: 20px;
	height: 20px;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
}
.pu-event-img-restore {
	position: absolute;
	top: 2px;
	right: 2px;
	background: rgba(46,204,113,0.85);
	width: 20px;
	height: 20px;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
}
.pu-event-img-remove-text {
	font-size: 12px;
	color: #fff;
	font-weight: 700;
}

.pu-img-meta {
	background: #fafafa;
	border-radius: 8px;
	margin-bottom: 6px;
	overflow: hidden;
}
.pu-img-meta-head {
	display: flex;
	align-items: center;
	padding: 8px 10px;
	cursor: pointer;
	gap: 6px;
}
.pu-img-meta-num {
	font-size: 12px;
	font-weight: 700;
	color: #4a9eff;
}
.pu-img-meta-name {
	flex: 1;
	font-size: 12px;
	color: #666;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.pu-img-meta-chev { font-size: 10px; color: #999; }
.pu-img-meta-body { padding: 6px 10px 10px; }
.pu-img-meta-line {
	display: block;
	font-size: 11px;
	color: #777;
	margin-bottom: 2px;
	line-height: 1.5;
}
.pu-img-ai {
	margin-top: 4px;
	background: rgba(74,158,255,0.06);
	border-radius: 6px;
	padding: 6px 8px;
}
.pu-img-ai-label {
	font-size: 11px;
	font-weight: 600;
	color: #4a9eff;
}
.pu-img-ai-text {
	display: block;
	font-size: 11px;
	color: #555;
	margin-top: 2px;
	line-height: 1.5;
}

.pu-event-input, .pu-event-textarea {
	width: 100%;
	box-sizing: border-box;
	padding: 8px 10px;
	border: 1px solid #e8e8e8;
	border-radius: 8px;
	font-size: 14px;
	background: #fafafa;
	margin-bottom: 6px;
}
.pu-event-input { font-weight: 600; font-size: 15px; background: #fff; border-color: #f0f0f0; padding-left: 0; border-left: none; border-right: none; }
.pu-event-textarea { min-height: 60px; resize: vertical; line-height: 1.5; }

.pu-discard {
	background: #fff8f0;
	border: 1px dashed #e67e22;
	border-radius: 12px;
	margin-bottom: 14px;
	overflow: hidden;
}
.pu-discard-head {
	display: flex;
	align-items: center;
	padding: 10px 14px;
	cursor: pointer;
	gap: 8px;
}
.pu-discard-title { flex: 1; font-size: 14px; font-weight: 600; color: #e67e22; }
.pu-discard-chev { font-size: 10px; color: #999; }
.pu-discard-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 4px;
	padding: 0 14px 14px;
}
.pu-discard-grid .pu-event-img-cell { width: calc(25% - 3px); }

.pu-preview-actions {
	display: flex;
	gap: 10px;
	padding: 4px 0 10px;
}
.pu-preview-actions .pu-btn { flex: 1; }
</style>
