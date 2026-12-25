<template>
	<view class="capsule-page">
		<view class="top-nav" :style="mpNavStyle">
			<view class="nav-action nav-action-left" @click="goBack">
				<uni-icons type="left" size="18" color="var(--vus-accent)"></uni-icons>
				<text class="nav-action-text">返回</text>
			</view>
			<text class="nav-title">写时光胶囊</text>
			<view class="nav-action nav-action-right" :class="{ 'nav-action-disabled': submitting || mediaUploading }" @click="submitCapsule">
				<text class="nav-action-text nav-action-text-strong">{{ submitting ? '封存中' : '确认封存' }}</text>
			</view>
		</view>

	<scroll-view scroll-y class="time-capsule-page" show-scrollbar="false" enhanced :style="mpPageStyle">
		<view class="capsule-panel">
			<view class="capsule-section-head">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">信件标题</text>
				<text class="capsule-input-count vus-fs-10">{{ form.title.length }}/30</text>
			</view>
			<input
				class="capsule-title-input"
				maxlength="30"
				placeholder="给这枚胶囊起一个标题，例如：写给未来的你"
				placeholder-class="capsule-title-placeholder"
				:value="form.title"
				@input="onTitleInput"
			/>
			<view class="capsule-section-head">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">写给未来的话</text>
				<text class="capsule-input-count vus-fs-10">{{ form.textContent.length }}/500</text>
			</view>
			<textarea
				class="capsule-textarea"
				maxlength="500"
				placeholder="写下一段此刻想留给未来的话，也可以只上传媒体。"
				placeholder-class="capsule-textarea-placeholder"
				:value="form.textContent"
				@input="onTextInput"
			/>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">随信照片与视频</text>
				<text class="capsule-input-count vus-fs-10">{{ combinedMediaList.length }}/9</text>
			</view>
			<view class="capsule-image-grid">
				<view v-for="(mediaItem, index) in combinedMediaList" :key="mediaItem.key" class="capsule-image-card">
					<image
						v-if="mediaItem.media_type === 'image'"
						class="capsule-selected-image"
						:src="mediaItem.url"
						mode="aspectFill"
						@click="previewSelectedMedia(index)"
					></image>
					<video
						v-else
						class="capsule-selected-image"
						:src="mediaItem.url"
						:poster="mediaItem.poster || ''"
						object-fit="cover"
						:show-center-play-btn="true"
						:controls="false"
						:muted="true"
					></video>
					<view class="capsule-media-type-badge vus-fs-10">{{ mediaItem.media_type === 'video' ? '视频' : '图片' }}</view>
					<view class="capsule-image-remove" @click.stop="removeMediaItem(mediaItem)">×</view>
				</view>
				<view v-if="combinedMediaList.length < 9" class="capsule-upload-add" @click="chooseMediaFiles">
					<view class="capsule-upload-plus">+</view>
					<text class="capsule-upload-add-text vus-fs-10">添加媒体</text>
				</view>
			</view>
			<text class="capsule-small-desc vus-fs-10" style="margin-top: 16rpx;">支持图片和视频，可直接从相册选择或现场拍摄。</text>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">寄给谁</text>
			</view>
			<view class="capsule-selector-box" @click="openReceiverPopup">
				<view v-if="selectedReceiverList.length" class="receiver-preview-row">
					<view v-for="item in selectedReceiverPreview" :key="item.uid" class="receiver-chip">
						<image class="receiver-chip-avatar" :src="item.avatar_display_url || item.avatar_url || defaultAvatar" mode="aspectFill"></image>
						<text class="vus-fs-10">{{ item.username || '未命名成员' }}</text>
					</view>
					<view v-if="selectedReceiverList.length > 3" class="receiver-chip vus-fs-10">+{{ selectedReceiverList.length - 3 }}</view>
				</view>
				<text v-else class="capsule-hint vus-fs-10">请选择至少一位接收人</text>
				<text class="capsule-selector-arrow">›</text>
			</view>
			<text v-if="selectedReceiverList.length" class="capsule-small-desc vus-fs-10" style="margin-top: 16rpx;">已选择 {{ selectedReceiverList.length }} 位接收人</text>
			<text v-else class="capsule-small-desc vus-fs-10" style="margin-top: 16rpx;">点击上方区域打开接收人选择窗口，仅支持正式用户。</text>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">哪天开启</text>
			</view>
			<HistoryDatePicker
				:model-value="form.unlockDate"
				:min="minUnlockDate"
				max="2099-12-31"
				:clearable="false"
				title="选择解锁日期"
				@change="onUnlockDateChange"
			>
				<view class="capsule-selector-box">
					<view>
						<text class="capsule-user-name vus-fs-13 vus-fw-600">{{ form.unlockDate }}</text>
						<text class="capsule-small-desc vus-fs-10" style="margin-top: 6rpx; display: block;">{{ formatUnlockText(form.unlockDate) }}</text>
					</view>
					<text class="capsule-selector-arrow">›</text>
				</view>
			</HistoryDatePicker>
		</view>

		<view v-if="mediaUploading" class="capsule-uploading-mask">
			<view class="capsule-uploading-dialog">
				<text class="capsule-section-title vus-fs-13 vus-fw-700">正在上传媒体</text>
				<text class="capsule-small-desc vus-fs-10" style="margin-top: 12rpx; display: block;">请稍候，上传完成后会自动继续封存时光胶囊。</text>
				<view class="capsule-progress-track">
					<view class="capsule-progress-fill" :style="{ width: `${mediaUploadProgress}%` }"></view>
				</view>
				<text class="capsule-progress-text vus-fs-10">{{ mediaUploadProgress }}%</text>
			</view>
		</view>

		<user-picker-popup
			v-model:visible="receiverPickerVisible"
			title="选择接收人"
			include-mode="formal"
			:selected-uids="selectedReceiverUidList"
			@confirm="handleReceiverConfirm"
		/>

		<AiFloatingAssistant v-if="!receiverPickerVisible" />

		<capsule-ceremony
			:visible="ceremonyVisible"
			:title="ceremonyTitle"
			:date="ceremonyDate"
			:meta="ceremonyMeta"
		/>
	</scroll-view>
	</view>
</template>

<script setup>
	import { computed, onMounted, onUnmounted, provide, reactive, ref } from 'vue'
	import { onLoad, onShow } from '@dcloudio/uni-app'
	import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import CapsuleCeremony from '@/components/CapsuleCeremony.vue'
	import { CAPSULE_TOTAL_MS } from '@/common/ceremonyTiming'
	import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
	import { getCurrentUid } from '@/utils/request'
	import { getCachedUser, getUserinfo } from '@/utils/userCache'
	import { previewCachedImageUrls } from '@/utils/previewImageCache'
	import {
		buildCapsuleMediaListFromUploadResult,
		cleanupUploadedCapsuleImages,
		defaultAvatar,
		formatUnlockText,
		getTodayDate,
		getTomorrowDate,
		submitTimeCapsule,
		uploadTimeCapsuleFiles
	} from './shared'

	const myUid = ref('')
	const receiverPickerVisible = ref(false)
	const selectedReceiverList = ref([])
	const mediaUploading = ref(false)
	const mediaUploadProgress = ref(0)
	const submitting = ref(false)
	const ceremonyVisible = ref(false)
	const ceremonyTitle = ref('')
	const ceremonyDate = ref('')
	const ceremonyMeta = ref('')
	const form = reactive({
		title: '',
		textContent: '',
		tmpMediaList: [],
		unlockDate: getTomorrowDate()
	})

	// 提供给 AI 悬浮助手：润色时携带当前表单上下文
	provide('aiFormContext', computed(() => {
		return (form.title || form.textContent) ? { title: form.title || '', content: form.textContent || '' } : null
	}))

	const minUnlockDate = computed(() => getTodayDate())
	const selectedReceiverPreview = computed(() => selectedReceiverList.value.slice(0, 3))
	const selectedReceiverUidList = computed(() => selectedReceiverList.value.map(item => String(item.uid || '')).filter(Boolean))
	const combinedMediaList = computed(() => {
		return form.tmpMediaList.map(item => ({
			key: item.path,
			url: item.path,
			path: item.path,
			media_type: item.media_type,
			poster: item.poster || '',
			name: item.name || '',
			size: Number(item.size || 0),
			contentType: item.contentType || ''
		}))
	})
	// 小程序端自定义导航：胶囊按钮独占状态栏下方一条带（约 44px），
	// 顶栏内容整体下移到胶囊下方；H5 端这两个样式串为空，走样式表里的 H5 规则。
	let mpNavStyle = ''
	let mpPageStyle = ''
	// #ifdef MP
	try {
		const sys = uni.getSystemInfoSync()
		const statusBarHeight = Number(sys.statusBarHeight) || 0
		let menuBandHeight = 44
		try {
			const menu = uni.getMenuButtonBoundingClientRect()
			if (menu && menu.height) {
				menuBandHeight = (menu.top - statusBarHeight) * 2 + menu.height
			}
		} catch (e) {}
		const navTop = statusBarHeight + menuBandHeight
		const navHeight = navTop + 44
		mpNavStyle = `padding-top:${navTop}px;padding-bottom:0;height:${navHeight}px;box-sizing:border-box;`
		mpPageStyle = `padding-top:${navHeight + 8}px;`
	} catch (e) {}
	// #endif

	function goBack() {
		if (getCurrentPages().length > 1) {
			uni.navigateBack()
			return
		}
		// 直接打开（页面栈只有 1 层）时回发现页兜底
		uni.switchTab({ url: '/pages/discover/discover' })
	}

	function buildReceiverCard(userinfo = {}, fallbackUid = '') {
		const safeUid = String(userinfo.uid || fallbackUid || '').trim()
		if (!safeUid) return {}
		return {
			uid: safeUid,
			username: userinfo.nickname || userinfo.username || `用户${safeUid.slice(-6)}`,
			avatar_url: userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || defaultAvatar,
			avatar_display_url: userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || defaultAvatar
		}
	}

	function onTitleInput(event) {
		form.title = event.detail.value || ''
	}

	function onTextInput(event) {
		form.textContent = event.detail.value || ''
	}

	function onUnlockDateChange(value) {
		form.unlockDate = String(value || '')
	}

	function getMediaTypeByContentType(contentType = '', fallbackPath = '') {
		const normalizedContentType = String(contentType || '').trim().toLowerCase()
		if (normalizedContentType.startsWith('video/')) return 'video'
		if (normalizedContentType.startsWith('image/')) return 'image'
		const extension = String(fallbackPath || '').split('.').pop()?.toLowerCase() || ''
		return ['mp4', 'mov', 'm4v', 'webm'].includes(extension) ? 'video' : 'image'
	}

	function getFileInfoByPath(filePath) {
		return new Promise((resolve, reject) => {
			uni.getFileInfo({ filePath, success: resolve, fail: reject })
		})
	}

	async function chooseMediaFiles() {
		if (mediaUploading.value) return
		const remainCount = 9 - combinedMediaList.value.length
		if (remainCount <= 0) {
			uni.showToast({ title: '最多选择 9 个媒体文件', icon: 'none' })
			return
		}
		try {
			const chooseResult = await new Promise((resolve, reject) => {
				uni.chooseMedia({
					count: remainCount,
					mediaType: ['image', 'video'],
					sourceType: ['album'],
					sizeType: ['compressed', 'original'],
					success: resolve,
					fail: reject
				})
			})
			const tempFiles = Array.isArray(chooseResult?.tempFiles) ? chooseResult.tempFiles : []
			const fileMap = new Map(form.tmpMediaList.map(item => [item.path, item]))
			for (const fileItem of tempFiles) {
				const filePath = String(fileItem?.tempFilePath || fileItem?.path || '').trim()
				if (!filePath) continue
				const fileInfo = await getFileInfoByPath(filePath)
				fileMap.set(filePath, {
					path: filePath,
					name: filePath.split('/').pop() || filePath.split('\\').pop() || `capsule_media_${Date.now()}`,
					size: Number(fileInfo?.size || fileItem?.size || 0),
					contentType: String(fileItem?.fileType || '').trim().toLowerCase(),
					media_type: getMediaTypeByContentType(fileItem?.fileType || '', filePath),
					poster: String(fileItem?.thumbTempFilePath || '').trim()
				})
			}
			form.tmpMediaList = Array.from(fileMap.values())
		} catch (error) {
			if (!String(error?.errMsg || '').includes('cancel')) {
				uni.showToast({ title: '选择媒体失败', icon: 'none' })
			}
		}
	}

	function removeMediaItem(mediaItem) {
		if (mediaUploading.value) return
		form.tmpMediaList = form.tmpMediaList.filter(item => item.path !== mediaItem.path)
	}

	async function previewSelectedMedia(index = 0) {
		const currentMedia = combinedMediaList.value[index]
		if (!currentMedia || currentMedia.media_type !== 'image') return
		const imageUrlList = combinedMediaList.value.filter(item => item.media_type === 'image').map(item => item.url).filter(Boolean)
		if (!imageUrlList.length) return
		await previewCachedImageUrls({ current: currentMedia.url, urls: imageUrlList })
	}

	function openReceiverPopup() {
		receiverPickerVisible.value = true
	}

	function handleReceiverConfirm(uidList = []) {
		selectedReceiverList.value = uidList
			.map(uid => buildReceiverCard(getCachedUser(uid), uid))
			.filter(item => item.uid)
	}

	function validateForm() {
		if (!myUid.value) {
			uni.showToast({ title: '请先登录', icon: 'none' })
			return false
		}
		if (!form.title.trim()) {
			uni.showToast({ title: '请输入胶囊标题', icon: 'none' })
			return false
		}
		if (!form.textContent.trim() && !form.tmpMediaList.length) {
			uni.showToast({ title: '请至少填写文字、上传图片或视频', icon: 'none' })
			return false
		}
		if (!selectedReceiverList.value.length) {
			uni.showToast({ title: '请选择接收人', icon: 'none' })
			return false
		}
		if (!form.unlockDate) {
			uni.showToast({ title: '请选择解锁时间', icon: 'none' })
			return false
		}
		return true
	}

	function buildLocalUploadFiles() {
		return form.tmpMediaList
			.map(item => ({
				path: item.path,
				name: item.name,
				size: Number(item.size || 0),
				contentType: item.contentType || item.media_type || '',
				type: item.contentType || item.media_type || ''
			}))
			.filter(item => item.path && item.name && item.size > 0)
	}

	async function submitCapsule() {
		if (!validateForm() || submitting.value || mediaUploading.value) return
		const confirmed = await new Promise(resolve => {
			uni.showModal({
				title: '确认封存',
				content: '提交后将发送给接收人，当前版本暂不支持修改与撤回，确定继续吗？',
				confirmText: '确定',
				cancelText: '取消',
				success: res => resolve(!!res.confirm),
				fail: () => resolve(false)
			})
		})
		if (!confirmed) return
		submitting.value = true
		let uploadResult = null
		try {
			const localUploadFiles = buildLocalUploadFiles()
			if (localUploadFiles.length) {
				mediaUploading.value = true
				mediaUploadProgress.value = 0
				uploadResult = await uploadTimeCapsuleFiles({
					files: localUploadFiles,
					ofUid: myUid.value,
					onProgress: progress => { mediaUploadProgress.value = Number(progress || 0) }
				})
				mediaUploading.value = false
				if (!uploadResult?.success) {
					uni.showToast({ title: uploadResult?.message || '媒体上传失败', icon: 'none' })
					return
				}
			}
			const currentMediaList = uploadResult ? buildCapsuleMediaListFromUploadResult(uploadResult) : []
			const response = await submitTimeCapsule({
				title: form.title.trim(),
				text_content: form.textContent.trim(),
				receiver_uid_list: selectedReceiverList.value.map(item => String(item.uid)),
				unlock_date: form.unlockDate,
				media_list: currentMediaList
			})
			if (response?.code !== 200) {
				if (uploadResult) await cleanupUploadedCapsuleImages(uploadResult)
				uni.showToast({ title: response?.message || '封存失败', icon: 'none' })
				return
			}
			ceremonyTitle.value = form.title.trim() || '时光胶囊'
			ceremonyDate.value = String(form.unlockDate || '')
			ceremonyMeta.value = `开启 · 交给 ${selectedReceiverList.value.length} 位接收人`
			ceremonyVisible.value = true
			setTimeout(() => {
				// 从胶囊列表进来的话直接返回，避免 redirectTo 在栈里再压一个列表页
				const pages = getCurrentPages()
				const prevRoute = pages.length > 1 ? String(pages[pages.length - 2].route || '') : ''
				if (prevRoute === 'pages/discover/timeCapsule/list') {
					uni.navigateBack({ delta: 1 })
				} else {
					uni.redirectTo({ url: '/pages/discover/timeCapsule/list' })
				}
			}, CAPSULE_TOTAL_MS)
		} finally {
			mediaUploading.value = false
			submitting.value = false
		}
	}

	onLoad(async (options) => {
		myUid.value = getCurrentUid()
		if (myUid.value) await getUserinfo(myUid.value)
		// 兼容外部传入的解锁年份（如 AI 导航）
		const capsuleYear = options?.capsuleYear
		if (capsuleYear && /^\d{4}$/.test(String(capsuleYear))) {
			const year = parseInt(capsuleYear, 10)
			if (year >= 2020 && year <= 2099) form.unlockDate = `${year}-06-15`
		}
		// 读取 AI 写操作回填的数据（标题/内容/解锁日期）
		const aiPreFill = uni.getStorageSync('aiPreFillData') || {}
		if (aiPreFill && (aiPreFill.title || aiPreFill.content || aiPreFill.unlock_date)) {
			if (aiPreFill.title) form.title = String(aiPreFill.title).slice(0, 30)
			if (aiPreFill.content) form.textContent = String(aiPreFill.content).slice(0, 500)
			if (aiPreFill.unlock_date && /^\d{4}-\d{2}-\d{2}$/.test(String(aiPreFill.unlock_date))) form.unlockDate = String(aiPreFill.unlock_date)
			uni.removeStorageSync('aiPreFillData')
		}
	})

	// AI 润色回填：悬浮助手发出 ai-polish-content 事件时就地更新表单
	function applyPolishContent(data) {
		if (!data) return
		if (data.title) form.title = String(data.title).slice(0, 30)
		if (data.content) form.textContent = String(data.content).slice(0, 500)
	}

	onMounted(() => {
		uni.$on('ai-polish-content', applyPolishContent)
	})

	onUnmounted(() => {
		uni.$off('ai-polish-content', applyPolishContent)
	})

	onShow(async () => {
		myUid.value = getCurrentUid()
		if (myUid.value) await getUserinfo(myUid.value)
	})
</script>

<style scoped>
.capsule-page {
	position: relative;
	min-height: 100vh;
}

.top-nav {
	position: fixed;
	left: 0;
	right: 0;
	top: 0;
	z-index: 30;
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: calc(18rpx + env(safe-area-inset-top)) 24rpx 18rpx;
	/* #ifndef H5 */
	padding: calc(18rpx + var(--status-bar-height, 44px)) 24rpx 18rpx;
	/* #endif */
	background: rgba(251, 246, 234, 0.96);
	backdrop-filter: blur(8px);
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.nav-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.nav-action {
	display: flex;
	align-items: center;
	gap: 6rpx;
	min-width: 108rpx;
}

.nav-action-left {
	justify-content: flex-start;
}

.nav-action-right {
	justify-content: flex-end;
}

.nav-action-disabled {
	opacity: 0.45;
}

.nav-action-text {
	font-size: 26rpx;
	color: var(--vus-accent);
}

.nav-action-text-strong {
	font-weight: 700;
}

.time-capsule-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.capsule-panel {
	box-sizing: border-box;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.capsule-small-desc,
.capsule-hint,
.capsule-input-count {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.capsule-panel {
	padding: 28rpx;
	margin-bottom: 20rpx;
}

.capsule-section-title {
	color: #403028;
	font-size: 30rpx;
}

.capsule-section-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.capsule-title-input,
.capsule-textarea {
	background: #fcfaf8;
	border-radius: 22rpx;
	padding: 24rpx;
	font-size: 28rpx;
	line-height: 1.7;
	color: #443128;
	border: 2rpx solid #f1e5d9;
	background-clip: padding-box;
	display: block;
	width: calc(100% - 52rpx);
}

.capsule-title-placeholder,
.capsule-textarea-placeholder {
	color: var(--vus-text-placeholder);
}

.capsule-textarea {
	min-height: 220rpx;
}

.capsule-image-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 14rpx;
	margin-top: 18rpx;
}

.capsule-image-card {
	position: relative;
	border-radius: 22rpx;
	overflow: hidden;
}

.capsule-selected-image {
	width: 100%;
	height: 204rpx;
	border-radius: 22rpx;
	background: #efe3d8;
}

.capsule-media-type-badge {
	position: absolute;
	left: 10rpx;
	bottom: 10rpx;
	padding: 6rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(35, 28, 23, 0.58);
	color: #fff;
	z-index: 2;
}

.capsule-image-remove {
	position: absolute;
	top: 10rpx;
	right: 10rpx;
	width: 42rpx;
	height: 42rpx;
	border-radius: 50%;
	background: rgba(43, 33, 25, 0.56);
	color: #fff;
	font-size: 30rpx;
	line-height: 42rpx;
	text-align: center;
	z-index: 2;
}

.capsule-upload-add {
	width: 100%;
	height: 204rpx;
	border-radius: 22rpx;
	background: #faf4ee;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	border: 2rpx dashed #dcc6b5;
	color: #9a7557;
}

.capsule-upload-plus {
	font-size: 48rpx;
	line-height: 1;
	font-weight: 300;
}

.capsule-upload-add-text {
	margin-top: 8rpx;
}

.capsule-selector-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	border: 2rpx dashed #ead9ca;
	background: linear-gradient(180deg, #fffdfa 0%, #faf5f0 100%);
}

.receiver-preview-row {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.receiver-chip {
	display: inline-flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx 14rpx;
	border-radius: 999rpx;
	background: var(--vus-bg-hover);
	color: #725846;
}

.receiver-chip-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: #eee4db;
}

.capsule-selector-arrow {
	font-size: 32rpx;
	color: var(--vus-text-placeholder);
}

.capsule-user-name {
	color: #443128;
}

.capsule-uploading-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(36, 27, 19, 0.34);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 60;
}

.capsule-uploading-dialog {
	width: 560rpx;
	padding: 34rpx 30rpx;
	border-radius: 28rpx;
	background: #fffaf6;
	box-shadow: 0 22rpx 40rpx rgba(46, 34, 25, 0.16);
}

.capsule-progress-track {
	height: 14rpx;
	margin-top: 18rpx;
	border-radius: 999rpx;
	background: #eaded1;
	overflow: hidden;
}

.capsule-progress-fill {
	height: 100%;
	border-radius: 999rpx;
	background: linear-gradient(90deg, #7b5033 0%, #b17645 100%);
	transition: width 0.2s ease;
}

.capsule-progress-text {
	margin-top: 14rpx;
	color: #7e6958;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.time-capsule-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 96px 32px 40px;
		box-sizing: border-box;
	}

	.top-nav {
		padding: 14px 24px;
	}

	.nav-title {
		font-size: 17px;
	}

	.nav-action-text {
		font-size: 14px;
	}

	.capsule-panel {
		width: 100%;
		max-width: 760px;
		margin-left: auto;
		margin-right: auto;
	}

	.capsule-selected-image,
	.capsule-upload-add {
		height: auto;
		aspect-ratio: 4 / 3;
	}

	.capsule-uploading-dialog {
		width: 100%;
		max-width: 640px;
		margin: 0 auto;
		border-radius: 16px;
	}
}
/* #endif */

.capsule-panel { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
.capsule-section-title { font-family: var(--vus-font-serif); border-left: 3px solid var(--qs-brand); padding-left: 16rpx; color: var(--qs-brand-deep); }
.capsule-textarea, .capsule-title-input { box-sizing: border-box; width: 100%; }
.capsule-title-input { height: 90rpx; padding: 0 22rpx; }
.capsule-selector-box { min-height: 86rpx; box-sizing: border-box; }
.capsule-selector-box:active { background: var(--qs-tint); }
@media (orientation: landscape) and (max-height: 540px) {
	.time-capsule-page { padding: 12px 20px; }
	.capsule-panel { padding: 16px; margin-bottom: 12px; }
	.capsule-section-title { font-size: 16px; }
	.capsule-input-count { font-size: 13px; }
	.capsule-textarea { min-height: 100px; padding: 12px; }
	.capsule-selector-box { min-height: 44px; padding: 10px 12px; }
}

.capsule-title-input, .capsule-textarea, .capsule-selector-box { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.capsule-title-input:focus-within, .capsule-textarea:focus-within, .capsule-selector-box:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
@media (orientation: landscape) and (max-height: 540px) {
	.capsule-title-input, .capsule-textarea, .capsule-selector-box { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.capsule-title-input { height: 44px; padding: 0 12px; }
}
.time-capsule-page {height:calc(100vh - var(--window-top, 0px));background:#f7f0e5;padding-top: calc(108rpx + var(--status-bar-height, 44px));}
.capsule-panel .capsule-section-head {margin-bottom:10px}
.capsule-title-input + .capsule-section-head {margin-top:22px}
.capsule-panel .capsule-textarea { background:repeating-linear-gradient(#fffcf6 0,#fffcf6 29px,#eadfcc 30px);line-height:30px;padding:0 12px;min-height:150px; }
.capsule-panel .capsule-section-title {font-size:16px;}
.capsule-panel .capsule-selector-box {background:#f9f1e5; border:0; }
@media(min-width:768px){.capsule-panel{max-width:760px;margin-left:auto;margin-right:auto}}
</style>
