<template>
	<view>
		<event-form ref="eventFormRef" page-title="编辑生涯事件" submit-text="保存" submitting-text="保存中" :submitting="submitting" :owner-uid="targetUid" :event-id="eventId" :min-selectable-date="birthDate"
			:show-invite-section="true" :initial-data="initialData" @submit="handleSubmit" />
		<view v-if="uploadingMedia" class="upload-progress-mask">
			<view class="upload-progress-card">
				<text class="upload-progress-title">正在上传媒体</text>
				<text class="upload-progress-text">{{ uploadProgressText }}</text>
				<view class="upload-progress-track">
					<view class="upload-progress-bar" :style="{ width: `${uploadProgress}%` }"></view>
				</view>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
	import { computed, provide, ref, onMounted, onUnmounted } from 'vue'
	import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
	import EventForm from './components/EventForm.vue'
	import { httpRequest } from '@/utils/request'
	import { uploadFilesWithOss } from '@/utils/upload'
	import { normalizeCareerMediaList } from './useCareerDisplay'
	import { getUserinfo } from '@/utils/userCache'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const submitting = ref(false)
	const uploadingMedia = ref(false)
	const eventFormRef = ref(null)

	// #ifdef H5
	onLoad(() => {
		const navBar = document.querySelector('uni-page-head')
		if (navBar) {
			navBar.style.display = 'none'
		}
	})
	onUnload(() => {
		const navBar = document.querySelector('uni-page-head')
		if (navBar) {
			navBar.style.display = ''
		}
	})
	// #endif

	provide('aiFormContext', computed(() => {
		const fd = eventFormRef.value?.formData
		return fd ? { title: fd.title || '', content: fd.content || '' } : null
	}))
	const uploadProgress = ref(0)
	const eventId = ref('')
	const targetUid = ref('')
	const birthDate = ref('1000-01-01')
	const initialData = ref({})

	const uploadProgressText = computed(() => `${Math.min(Math.max(Math.round(Number(uploadProgress.value || 0)), 0), 100)}%`)

	function buildUploadedMediaList(uploadResult) {
		return Array.isArray(uploadResult?.data) ?
			uploadResult.data.filter(item => item?.code === 200 && item?.url && item?.upload_file_id).map(item => ({
				upload_file_id: item.upload_file_id,
				url: item.url,
				content_type: item.file_info?.content_type || 'image/jpeg'
			})) :
			[]
	}

	async function uploadLocalMedia(localMediaList) {
		if (!Array.isArray(localMediaList) || !localMediaList.length) {
			return { success: true, data: [] }
		}
		uploadingMedia.value = true
		uploadProgress.value = 0
		return uploadFilesWithOss({
			files: localMediaList,
			biz_type: 'career_media',
			of_uid: targetUid.value,
			onProgress: (progress, index = 0, totalCount = 1) => {
				const safeProgress = Math.min(Math.max(Number(progress || 0), 0), 100)
				const safeIndex = Math.max(Number(index || 0), 0)
				const safeTotalCount = Math.max(Number(totalCount || 1), 1)
				uploadProgress.value = Math.min(Math.max(((safeIndex + safeProgress / 100) / safeTotalCount) * 100, 0), 100)
			}
		})
	}

	async function handleSubmit(payload) {
		if (submitting.value) {
			return
		}
		submitting.value = true
		try {
			const uploadResult = await uploadLocalMedia(payload.local_media_list)
			uploadProgress.value = uploadResult.success ? 100 : uploadProgress.value
			if (!uploadResult.success) {
				uni.showToast({ title: uploadResult.message || '媒体上传失败', icon: 'none' })
				return
			}
			const response = await httpRequest('/edit_event', {
				event_id: eventId.value,
				title: payload.title,
				content: payload.content,
				location: payload.location,
				start_date: payload.start_date,
				end_date: payload.end_date,
				is_Stage: payload.is_Stage,
				event_tag: payload.event_tag,
				share_uids: payload.share_uids,
				invite_uids: payload.invite_uids,
				media_list: [...(payload.persisted_media_list || []), ...buildUploadedMediaList(uploadResult)]
			})
			if (response.code !== 200) {
				uni.showToast({ title: response.message || '保存失败', icon: 'none' })
				return
			}
			const latestEventData = response.data?.event_data || response.event_data || {}
			if (latestEventData?.event_id) {
				uni.setStorageSync('careerCurrentEventData', latestEventData)
			}
			uni.$emit('career-event-updated', { target_uid: targetUid.value, uid: targetUid.value, event_id: eventId.value })
			uni.showToast({ title: '修改已保存', icon: 'success' })
			setTimeout(() => uni.navigateBack(), 800)
		} finally {
			uploadingMedia.value = false
			uploadProgress.value = 0
			submitting.value = false
		}
	}

	async function loadEventData() {
		const response = await httpRequest('/get_event', { event_id: eventId.value }, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '获取事件失败', icon: 'none' })
			return
		}
		const eventData = response.event_data || response.data || {}
		targetUid.value = String(eventData.of_uid || targetUid.value || '').trim()
		initialData.value = {
			title: eventData.title || '',
			start_date: eventData.start_date || '',
			end_date: eventData.end_date || '',
			content: eventData.content || '',
			location: eventData.location || {},
			event_tag: eventData.event_tag || eventData.label || 'record',
			is_Stage: !!(eventData.is_Stage ?? eventData.is_phase_event),
			share_uids: Array.isArray(eventData.share_uids) ? [...new Set([targetUid.value, ...eventData.share_uids])] : (targetUid.value ? [targetUid.value] : []),
			invite_uids: Array.isArray(eventData.invite_uids) ? eventData.invite_uids : [],
			persisted_media_list: normalizeCareerMediaList(eventData.media_list || []),
			local_media_list: []
		}
	}

	async function loadBirthDate() {
		if (!targetUid.value) {
			birthDate.value = '1000-01-01'
			return
		}
		const userinfo = await getUserinfo(targetUid.value)
		birthDate.value = String(userinfo?.birthday || '').trim() || '1000-01-01'
	}

	onLoad(async options => {
		eventId.value = String(options?.event_id || '').trim()
		targetUid.value = String(options?.uid || uni.getStorageSync('myUid') || '').trim()
		if (!eventId.value) {
			uni.showToast({ title: '缺少 event_id', icon: 'none' })
			setTimeout(() => uni.navigateBack(), 600)
			return
		}
		await loadEventData()
		await loadBirthDate()
	})

	onShow(() => {
		// #ifdef MP-TOUTIAO
		tt.setSwipeBackMode(0)
		// #endif
	})

	function applyPolishContent(data) {
		if (!eventFormRef.value || !eventFormRef.value.formData) return
		const fd = eventFormRef.value.formData
		if (data.title) fd.title = data.title
		if (data.content) fd.content = data.content
	}

	onMounted(() => {
		uni.$on('ai-polish-content', applyPolishContent)
	})

	onUnmounted(() => {
		uni.$off('ai-polish-content', applyPolishContent)
	})
</script>

<style scoped>
	.upload-progress-mask {
		position: fixed;
		inset: 0;
		z-index: 999;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 32rpx;
		background: rgba(56, 37, 24, 0.28);
	}

	.upload-progress-card {
		width: 100%;
		max-width: 520rpx;
		padding: 30rpx;
		border-radius: 24rpx;
		background: #fff9f0;
		box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.18);
	}

	.upload-progress-title {
		display: block;
		font-size: 30rpx;
		font-weight: 700;
		color: #4a2818;
	}

	.upload-progress-text {
		display: block;
		margin-top: 10rpx;
		font-size: 24rpx;
		color: #8a4b2a;
	}

	.upload-progress-track {
		margin-top: 18rpx;
		height: 16rpx;
		border-radius: 999rpx;
		overflow: hidden;
		background: rgba(138, 75, 42, 0.12);
	}

	.upload-progress-bar {
		height: 100%;
		border-radius: 999rpx;
		background: linear-gradient(90deg, #d4a76d 0%, #8a4b2a 100%);
		transition: width 0.18s ease;
	}
</style>