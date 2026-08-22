<template>
	<view class="page-container">
		<event-form
			ref="eventFormRef"
			page-title="添加生涯事件"
			submit-text="发布"
			submitting-text="发布中"
			:submitting="submitting"
			:owner-uid="targetUid"
			:min-selectable-date="birthDate"
			:initial-data="initialData"
			@submit="handleSubmit"
			@openAi="openAiAssistant"
		/>
		<view v-if="uploadingMedia" class="upload-progress-mask">
			<view class="upload-progress-card">
				<text class="upload-progress-title">正在上传媒体</text>
				<text class="upload-progress-text">{{ uploadProgressText }}</text>
				<view class="upload-progress-track">
					<view class="upload-progress-bar" :style="{ width: `${uploadProgress}%` }"></view>
			</view>
		</view>
		</view>
		<AiFloatingAssistant ref="aiAssistantRef" />
	</view>
</template>

<script setup>
import { computed, provide, ref, onMounted, onUnmounted } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import EventForm from './components/EventForm.vue'
import { httpRequest } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const submitting = ref(false)
const uploadingMedia = ref(false)
const eventFormRef = ref(null)
const aiAssistantRef = ref(null)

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
const targetUid = ref('')
const targetType = ref('user')
const targetOrgId = ref('')
const birthDate = ref('1000-01-01')
const initialData = ref({})

const uploadProgressText = computed(() => `${Math.min(Math.max(Math.round(Number(uploadProgress.value || 0)), 0), 100)}%`)

function buildOrganizationCareerMediaObjectKey(normalizedFile = {}) {
	const currentUid = String(targetUid.value || String(uni.getStorageSync('myUid') || '')).trim()
	const orgId = String(targetOrgId.value || '').trim()
	const fileName = String(normalizedFile.fileName || '').trim()
	const fileExt = fileName.includes('.') ? fileName.split('.').pop().toLowerCase() : ''
	const now = new Date()
	const year = now.getFullYear()
	const month = String(now.getMonth() + 1).padStart(2, '0')
	const day = String(now.getDate()).padStart(2, '0')
	const hour = String(now.getHours()).padStart(2, '0')
	const minute = String(now.getMinutes()).padStart(2, '0')
	const second = String(now.getSeconds()).padStart(2, '0')
	const millisecond = String(now.getMilliseconds()).padStart(3, '0')
	const randomText = Math.random().toString(16).slice(2, 8)
	const ext = fileExt || 'png'
	return `${currentUid}/${orgId}/career_media/${year}${month}${day}${hour}${minute}${second}${millisecond}_${randomText}.${ext}`
}

function buildUploadedMediaList(uploadResult) {
	return Array.isArray(uploadResult?.data)
		? uploadResult.data.filter(item => item?.code === 200 && item?.url && item?.upload_file_id).map(item => ({
			upload_file_id: item.upload_file_id,
			url: item.url,
			content_type: item.file_info?.content_type || 'image/jpeg'
		}))
		: []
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
		of_uid: targetUid.value || String(uni.getStorageSync('myUid') || '').trim(),
		custom_object_key_builder: targetType.value === 'organization' && targetOrgId.value
			? buildOrganizationCareerMediaObjectKey
			: null,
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
		const response = await httpRequest('/add_event', {
			of_type: targetType.value,
			org_id: targetOrgId.value,
			of_uid: targetUid.value,
			title: payload.title,
			content: payload.content,
			location: payload.location,
			start_date: payload.start_date,
			end_date: payload.end_date,
			is_Stage: payload.is_Stage,
			event_tag: payload.event_tag,
			share_uids: payload.share_uids,
			invite_uids: payload.invite_uids,
			media_list: buildUploadedMediaList(uploadResult)
		})
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '添加事件失败', icon: 'none' })
			return
		}
		const createdEventData = response.data?.event_data || response.event_data || {}
		if (createdEventData?.event_id) {
			uni.setStorageSync('careerCurrentEventData', createdEventData)
		}
		uni.$emit('career-event-added', {
			target_uid: targetUid.value,
			of_type: targetType.value,
			org_id: targetOrgId.value,
			event_id: response.data?.event_id || response.event_id || ''
		})
		uni.showToast({ title: '事件已发布', icon: 'success' })
		setTimeout(() => uni.navigateBack(), 800)
	} finally {
		uploadingMedia.value = false
		uploadProgress.value = 0
		submitting.value = false
	}
}

onLoad(options => {
	targetType.value = String(options?.type || options?.of_type || '').trim().toLowerCase() === 'organization' ? 'organization' : 'user'
	targetOrgId.value = String(options?.org_id || '').trim()
	targetUid.value = String(options?.uid || uni.getStorageSync('myUid') || '').trim()
	birthDate.value = String(options?.birthday || '').trim() || '1000-01-01'
	const selectedDate = String(options?.selectedDate || '').trim()
	const normalizedStartDate = selectedDate && selectedDate < birthDate.value ? birthDate.value : selectedDate
	const aiEventTag = String(options?.eventTag || '').trim()
	const aiIsStage = options?.isStage === 'true'
	const aiEndDate = String(options?.endDate || '').trim()
	initialData.value = {
		title: '',
		start_date: normalizedStartDate,
		end_date: aiEndDate || '',
		content: '',
		event_tag: aiEventTag || 'record',
		is_Stage: aiIsStage,
		share_uids: targetType.value === 'organization' ? [] : (targetUid.value ? [targetUid.value] : []),
		invite_uids: [],
		location: {},
		persisted_media_list: [],
		local_media_list: []
	}

	// 读取 AI 写操作回填的数据（标题/内容/时间等）
	const aiPreFill = uni.getStorageSync('aiPreFillData') || {}
	if (aiPreFill && (aiPreFill.title || aiPreFill.content || aiPreFill.start_date || aiPreFill.event_tag || aiPreFill.target_uid)) {
		if (aiPreFill.title) initialData.value.title = String(aiPreFill.title).slice(0, 30)
		if (aiPreFill.content) initialData.value.content = String(aiPreFill.content).slice(0, 300)
		if (aiPreFill.start_date) initialData.value.start_date = String(aiPreFill.start_date)
		if (aiPreFill.end_date) initialData.value.end_date = String(aiPreFill.end_date)
		if (aiPreFill.event_tag) initialData.value.event_tag = String(aiPreFill.event_tag)
		if (aiPreFill.is_stage) initialData.value.is_Stage = true
		if (aiPreFill.target_uid) targetUid.value = String(aiPreFill.target_uid)
		uni.removeStorageSync('aiPreFillData')
	}
})

onShow(() => {
	// #ifdef MP-TOUTIAO
	tt.setSwipeBackMode(0)
	// #endif
})

function applyPolishContent(data) {
	if (!eventFormRef.value || !eventFormRef.value.formData) return
	const fd = eventFormRef.value.formData
	if (data.title) fd.title = String(data.title).slice(0, 30)
	if (data.content) fd.content = String(data.content).slice(0, 300)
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

<style scoped>
	.page-container {
		padding-top: 20rpx;
	}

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
