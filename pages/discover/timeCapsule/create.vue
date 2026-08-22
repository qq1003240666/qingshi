<template>
	<scroll-view scroll-y class="time-capsule-page hidden-scroll-view" show-scrollbar="false" enhanced>
		<view class="capsule-hero">
			<view class="capsule-eyebrow">CREATE CAPSULE</view>
			<view class="capsule-title">新增胶囊</view>
			<view class="capsule-desc">把想写给未来的文字、照片或一段视频封存起来，等到约定的时间再被打开。</view>
		</view>

		<!-- AI 润色提示条 -->
		<view class="ai-hint-banner" @click="openAiAssistant">
			<view class="ai-hint-icon">✦</view>
			<view class="ai-hint-text">
				<text class="ai-hint-title">青灵可以帮你润色内容</text>
				<text class="ai-hint-desc">点击这里或右下角 AI 按钮，试试帮你润色标题和文字吧～</text>
			</view>
			<view class="ai-hint-arrow">›</view>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<view class="capsule-section-title">胶囊标题</view>
				<view class="capsule-input-count">{{ form.title.length }}/30</view>
			</view>
			<input
				class="capsule-title-input"
				maxlength="30"
				placeholder="给这枚胶囊起一个标题，例如：写给未来的你"
				placeholder-class="capsule-title-placeholder"
				:value="form.title"
				@input="onTitleInput"
			/>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<view class="capsule-section-title">文字内容</view>
				<view class="capsule-input-count">{{ form.textContent.length }}/500</view>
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
				<view class="capsule-section-title">媒体内容</view>
				<view class="capsule-input-count">{{ combinedMediaList.length }}/9</view>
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
					<view class="capsule-media-type-badge">{{ mediaItem.media_type === 'video' ? '视频' : '图片' }}</view>
					<view class="capsule-image-remove" @click.stop="removeMediaItem(mediaItem)">×</view>
				</view>
				<view v-if="combinedMediaList.length < 9" class="capsule-upload-add" @click="chooseMediaFiles">
					<view class="capsule-upload-plus">+</view>
					<view class="capsule-upload-add-text">添加媒体</view>
				</view>
			</view>
			<view class="capsule-small-desc" style="margin-top: 16rpx;">支持图片和视频，可直接从相册选择或现场拍摄。</view>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<view class="capsule-section-title">接收人</view>
			</view>
			<view class="capsule-selector-box" @click="openReceiverPopup">
				<view v-if="selectedReceiverList.length" class="receiver-preview-row">
					<view v-for="item in selectedReceiverPreview" :key="item.uid" class="receiver-chip">
						<image class="receiver-chip-avatar" :src="item.avatar_display_url || item.avatar_url || defaultAvatar" mode="aspectFill"></image>
						<text>{{ item.username || '未命名成员' }}</text>
					</view>
					<view v-if="selectedReceiverList.length > 3" class="receiver-chip">+{{ selectedReceiverList.length - 3 }}</view>
				</view>
				<view v-else class="capsule-hint">请选择至少一位接收人</view>
				<view>›</view>
			</view>
			<view v-if="selectedReceiverList.length" class="capsule-small-desc" style="margin-top: 16rpx;">已选择 {{ selectedReceiverList.length }} 位接收人</view>
			<view v-else class="capsule-small-desc" style="margin-top: 16rpx;">点击上方区域打开接收人选择窗口，仅支持正式用户。</view>
		</view>

		<view class="capsule-panel">
			<view class="capsule-section-head">
				<view class="capsule-section-title">解锁时间</view>
			</view>
			<picker mode="date" :value="form.unlockDate" :start="minUnlockDate" end="2099-12-31" fields="day" @change="onUnlockDateChange">
				<view class="capsule-selector-box">
					<view>
						<view class="capsule-user-name">{{ form.unlockDate }}</view>
						<view class="capsule-small-desc">{{ formatUnlockText(form.unlockDate) }}</view>
					</view>
					<view>›</view>
				</view>
			</picker>
		</view>

		<button class="capsule-primary-btn" :loading="submitting || mediaUploading" @click="submitCapsule">{{ submitButtonText }}</button>

		<view v-if="mediaUploading" class="capsule-uploading-mask">
			<view class="capsule-uploading-dialog">
				<view class="capsule-section-title">正在上传媒体</view>
				<view class="capsule-small-desc" style="margin-top: 12rpx;">请稍候，上传完成后会自动继续封存时光胶囊。</view>
				<view class="capsule-progress-track">
					<view class="capsule-progress-fill" :style="{ width: `${mediaUploadProgress}%` }"></view>
				</view>
				<view class="capsule-progress-text">{{ mediaUploadProgress }}%</view>
			</view>
		</view>

		<user-picker-popup
			v-model:visible="receiverPickerVisible"
			title="选择接收人"
			include-mode="formal"
			:selected-uids="selectedReceiverUidList"
			@confirm="handleReceiverConfirm"
		/>
		<AiFloatingAssistant ref="aiAssistantRef" />
	</scroll-view>
</template>

<script setup>
	import { computed, provide, reactive, ref, onMounted, onUnmounted } from 'vue'
	import { onLoad,onShow } from '@dcloudio/uni-app'
	import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
	import { getCurrentUid } from '@/utils/request'
	import { previewCachedImageUrls } from '@/utils/previewImageCache'
	import { getCachedUser, getUserinfo } from '@/utils/userCache'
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
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const myUid = ref('')
	const receiverPickerVisible = ref(false)
	const selectedReceiverList = ref([])
	const mediaUploading = ref(false)
	const mediaUploadProgress = ref(0)
	const submitting = ref(false)
const aiAssistantRef = ref(null)
	const form = reactive({
		title: '',
		textContent: '',
		tmpMediaList: [],
		unlockDate: getTomorrowDate()
	})

	provide('aiFormContext', computed(() => ({ title: form.title || '', content: form.textContent || '' })))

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
	const submitButtonText = computed(() => {
		if (mediaUploading.value) return '等待媒体上传完成'
		if (submitting.value) return '封存中'
		return '确认封存'
	})

	function buildReceiverCard(userinfo = {}, fallbackUid = '') {
		const safeUid = String(userinfo.uid || fallbackUid || '').trim()
		if (!safeUid) {
			return {}
		}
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

	function onUnlockDateChange(event) {
		form.unlockDate = event.detail.value
	}

	function getMediaTypeByContentType(contentType = '', fallbackPath = '') {
		const normalizedContentType = String(contentType || '').trim().toLowerCase()
		if (normalizedContentType.startsWith('video/')) {
			return 'video'
		}
		if (normalizedContentType.startsWith('image/')) {
			return 'image'
		}
		const extension = String(fallbackPath || '').split('.').pop()?.toLowerCase() || ''
		return ['mp4', 'mov', 'm4v', 'webm'].includes(extension) ? 'video' : 'image'
	}

	function getFileInfoByPath(filePath) {
		return new Promise((resolve, reject) => {
			uni.getFileInfo({ filePath, success: resolve, fail: reject })
		})
	}

	async function chooseMediaFiles() {
		if (mediaUploading.value) {
			return
		}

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
				if (!filePath) {
					continue
				}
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
		if (mediaUploading.value) {
			return
		}
		form.tmpMediaList = form.tmpMediaList.filter(item => item.path !== mediaItem.path)
	}

	async function previewSelectedMedia(index = 0) {
		const currentMedia = combinedMediaList.value[index]
		if (!currentMedia || currentMedia.media_type !== 'image') {
			return
		}
		const imageUrlList = combinedMediaList.value.filter(item => item.media_type === 'image').map(item => item.url).filter(Boolean)
		if (!imageUrlList.length) {
			return
		}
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
		if (!validateForm() || submitting.value || mediaUploading.value) {
			return
		}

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
		if (!confirmed) {
			return
		}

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
					onProgress: progress => {
						mediaUploadProgress.value = Number(progress || 0)
					}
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
				if (uploadResult) {
					await cleanupUploadedCapsuleImages(uploadResult)
				}
				uni.showToast({ title: response?.message || '封存失败', icon: 'none' })
				return
			}

			uni.showToast({ title: '胶囊已封存', icon: 'success' })
			setTimeout(() => {
				uni.redirectTo({ url: '/pages/discover/timeCapsule/mine' })
			}, 420)
		} finally {
			mediaUploading.value = false
			submitting.value = false
		}
	}

	onLoad(async (options) => {
		myUid.value = getCurrentUid()
		if (myUid.value) {
			await getUserinfo(myUid.value)
		}
		// 接收 AI 导航传入的 capsuleYear 参数，自动设置解锁年份
		const capsuleYear = options?.capsuleYear
		if (capsuleYear && /^\d{4}$/.test(String(capsuleYear))) {
			const year = parseInt(capsuleYear, 10)
			if (year >= 2020 && year <= 2099) {
				form.unlockDate = `${year}-06-15`
			}
		}
		// 读取 AI 写操作回填的数据（标题/内容/解锁时间）
		const aiPreFill = uni.getStorageSync('aiPreFillData') || {}
		if (aiPreFill && (aiPreFill.title || aiPreFill.content || aiPreFill.unlock_date)) {
			if (aiPreFill.title) form.title = String(aiPreFill.title).slice(0, 30)
			if (aiPreFill.content) form.textContent = String(aiPreFill.content).slice(0, 300)
			if (aiPreFill.unlock_date && /^\d{4}-\d{2}-\d{2}$/.test(String(aiPreFill.unlock_date))) {
				form.unlockDate = String(aiPreFill.unlock_date)
			}
			uni.removeStorageSync('aiPreFillData')
		}
	}),
	
	
	onShow(async () => {
		myUid.value = getCurrentUid()
		if (myUid.value) {
			await getUserinfo(myUid.value)
		}
	})

	function applyPolishContent(data) {
		if (data.title) form.title = String(data.title).slice(0, 30)
		if (data.content) form.textContent = String(data.content).slice(0, 300)
	}

	function openAiAssistant() {
		aiAssistantRef.value?.openChat('请告诉我你想记录的内容，比如"2024年夏天和朋友去海边的经历"，我会帮你润色成更生动的描述～')
	}

	onMounted(() => {
		uni.$on('ai-polish-content', applyPolishContent)
	})

	onUnmounted(() => {
		uni.$off('ai-polish-content', applyPolishContent)
	})
</script>

<style>
	.time-capsule-page {
		min-height: 100vh;
		padding: 24rpx;
		box-sizing: border-box;
		background:
			radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
			radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
			linear-gradient(180deg, #f8efe4 0%, #f5f4f8 36%, #f7f8fb 100%);
		overflow-x: hidden;
	}

	.hidden-scroll-view {
		scrollbar-width: none;
		-ms-overflow-style: none;
	}

	.hidden-scroll-view::-webkit-scrollbar,
	.hidden-scroll-view ::-webkit-scrollbar {
		display: none;
		width: 0;
		height: 0;
		background: transparent;
	}

	.capsule-hero,
	.capsule-panel {
		box-sizing: border-box;
		background: rgba(255, 255, 255, 0.94);
		border-radius: 30rpx;
		box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
		border: 2rpx solid rgba(208, 184, 156, 0.18);
	}

	/* AI 润色提示条 */
	.ai-hint-banner {
		display: flex;
		align-items: center;
		padding: 20rpx 24rpx;
		margin-bottom: 22rpx;
		background: linear-gradient(135deg, #f0e6ff 0%, #e8dcf8 100%);
		border-radius: 20rpx;
		border: 2rpx solid rgba(102, 126, 234, 0.15);
	}

	.ai-hint-icon {
		width: 48rpx;
		height: 48rpx;
		line-height: 48rpx;
		text-align: center;
		font-size: 28rpx;
		color: #667eea;
		background: rgba(102, 126, 234, 0.1);
		border-radius: 50%;
		flex-shrink: 0;
	}

	.ai-hint-text {
		flex: 1;
		margin-left: 16rpx;
		display: flex;
		flex-direction: column;
	}

	.ai-hint-title {
		font-size: 26rpx;
		font-weight: 600;
		color: #5a3e85;
	}

	.ai-hint-desc {
		font-size: 22rpx;
		color: #8a6dab;
		margin-top: 4rpx;
	}

	.ai-hint-arrow {
		font-size: 32rpx;
		color: #8a6dab;
		padding: 0 8rpx;
	}

	.capsule-hero {
		position: relative;
		overflow: hidden;
		padding: 36rpx 30rpx;
		background: linear-gradient(135deg, #fff9f0 0%, #f4e4d6 56%, #ead5c2 100%);
		margin-bottom: 22rpx;
	}

	.capsule-hero::after {
		content: '';
		position: absolute;
		right: -36rpx;
		top: -24rpx;
		width: 180rpx;
		height: 180rpx;
		border-radius: 50%;
		background: rgba(255, 255, 255, 0.18);
		pointer-events: none;
	}

	.capsule-eyebrow {
		position: relative;
		z-index: 1;
		font-size: 22rpx;
		letter-spacing: 4rpx;
		color: #9d7250;
		margin-bottom: 12rpx;
	}

	.capsule-title {
		position: relative;
		z-index: 1;
		font-size: 42rpx;
		line-height: 1.3;
		font-weight: 700;
		color: #4f3528;
	}

	.capsule-desc,
	.capsule-small-desc,
	.capsule-hint,
	.capsule-input-count {
		font-size: 24rpx;
		line-height: 1.7;
		color: #8a7a70;
	}

	.capsule-desc {
		position: relative;
		z-index: 1;
		margin-top: 14rpx;
	}

	.capsule-panel {
		padding: 28rpx;
		margin-bottom: 20rpx;
	}

	.capsule-section-title {
		font-size: 30rpx;
		font-weight: 700;
		color: #403028;
	}

	.capsule-section-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16rpx;
	}

	.capsule-primary-btn {
		height: 92rpx;
		line-height: 92rpx;
		border-radius: 999rpx;
		font-size: 30rpx;
		font-weight: 700;
		background: linear-gradient(135deg, #7b5033 0%, #b17645 100%);
		color: #fff7ef;
		box-shadow: 0 16rpx 28rpx rgba(123, 80, 51, 0.22);
	}

	.capsule-primary-btn::after {
		border: none;
	}

	.capsule-user-name {
		font-size: 28rpx;
		font-weight: 600;
		color: #443128;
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
		color: #b39d90;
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
		font-size: 20rpx;
		line-height: 1;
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
		font-size: 22rpx;
	}

	.capsule-selector-box {
		margin-top: 18rpx;
		padding: 22rpx;
		border-radius: 22rpx;
		background: #fcfaf8;
		font-size: 27rpx;
		line-height: 1.8;
		color: #47362d;
		margin-top: 0;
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
		background: #f7efe7;
		font-size: 22rpx;
		color: #725846;
	}

	.receiver-chip-avatar {
		width: 40rpx;
		height: 40rpx;
		border-radius: 50%;
		background: #eee4db;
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
		font-size: 24rpx;
		color: #7e6958;
	}
</style>
