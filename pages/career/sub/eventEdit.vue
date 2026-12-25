<template>
	<view class="page-container">
		<event-form
			ref="eventFormRef"
			:page-title="isEditMode ? '编辑生涯事件' : '添加生涯事件'"
			:submit-text="isEditMode ? '保存' : '发布'"
			:submitting-text="isEditMode ? '保存中' : '发布中'"
			:submitting="submitting"
			:owner-uid="targetUid"
			:allow-b-c="allowBC"
			:event-id="eventId"
			:min-selectable-date="birthDate"
			:show-invite-section="isEditMode"
			:show-ai-entries="!isEditMode && !fromInterview"
			:initial-data="initialData"
			@submit="handleSubmit"
			@openAi="openAiAssistant"
		/>
		<view v-if="uploadingMedia" class="upload-progress-mask">
			<view class="upload-progress-card">
				<text class="upload-progress-title vus-fw-700">正在上传媒体</text>
				<text class="upload-progress-text">{{ uploadProgressText }}</text>
				<view class="upload-progress-track">
					<view class="upload-progress-bar" :style="{ width: `${uploadProgress}%` }"></view>
				</view>
			</view>
		</view>
		<AiFloatingAssistant ref="aiAssistantRef" />
		<insert-ceremony
			:visible="ceremonyVisible"
			kind="career"
			:title="ceremonyTitle"
			:date="ceremonyDate"
			:meta="ceremonyMeta"
			:icon="ceremonyIcon"
			stamp="已入册"
		/>
	</view>
</template>

<script setup>
import { computed, provide, ref, onMounted, onUnmounted } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import EventForm from '../components/EventForm.vue'
import { httpRequest } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import { normalizeCareerMediaList, getCareerTagIcon } from '../useCareerDisplay'
import { getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import InsertCeremony from '@/components/InsertCeremony.vue'
import { CEREMONY_TOTAL_MS } from '@/common/ceremonyTiming'
import { APP_CONFIG } from '@/config/app'

const submitting = ref(false)
const uploadingMedia = ref(false)
const eventFormRef = ref(null)
const aiAssistantRef = ref(null)
const fromInterview = ref(false)
const ceremonyVisible = ref(false)
const ceremonyTitle = ref('')
const ceremonyDate = ref('')
const ceremonyMeta = ref('')
const ceremonyIcon = ref('')

provide('aiFormContext', computed(() => {
	const fd = eventFormRef.value?.formData
	return fd ? { title: fd.title || '', content: fd.content || '' } : null
}))

const uploadProgress = ref(0)
const eventId = ref('')
const targetUid = ref('')
const targetType = ref('user')
const targetOrgId = ref('')
const birthDate = ref('1000-01-01')
const initialData = ref({})

const isEditMode = computed(() => !!String(eventId.value || '').trim())

// 公元前仅对虚拟用户（uid 以 2 开头）或组织生效，正式用户的生涯事件只可能是公元后
const allowBC = computed(() => targetType.value === 'organization' || String(targetUid.value || '').startsWith('2'))

const uploadProgressText = computed(() => `${Math.min(Math.max(Math.round(Number(uploadProgress.value || 0)), 0), 100)}%`)

function buildOrganizationCareerMediaObjectKey(normalizedFile = {}) {
	const currentUid = String(targetUid.value || String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '')).trim()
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
	const ofUid = targetUid.value || String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	// 组织生涯的 of_uid 是 org_id，必须显式声明 org_profile，
	// 否则后端默认按 user_profile 查询目标，确认上传时会报“上传目标不存在”
	const isOrgTarget = targetType.value === 'organization' && !!targetOrgId.value
	return uploadFilesWithOss({
		files: localMediaList,
		biz_type: 'career_media',
		of_uid: ofUid,
		target_type: isOrgTarget ? 'org_profile' : 'user_profile',
		custom_object_key_builder: !isEditMode.value && targetType.value === 'organization' && targetOrgId.value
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

// 新增事件成功后的入册过场：史轴展开 → 新节点插入 → 逐字录入 → 青史朱印落下
function playInsertCeremony(payload) {
	const title = String(payload?.title || '').trim()
	ceremonyTitle.value = title || '生涯事件'
	// 完整日期，公元前形如 -0399-01-01，由过场组件解析展示
	ceremonyDate.value = String(payload?.start_date || '').trim()
	// 节点圆圈里放事件类型图标
	ceremonyIcon.value = getCareerTagIcon(payload?.event_tag || 'record')
	ceremonyMeta.value = '已写入生涯时间轴'
	ceremonyVisible.value = true
}

async function handleSubmit(payload) {
	if (submitting.value) {
		return
	}
	submitting.value = true
	let backDelay = 800
	try {
		const uploadResult = await uploadLocalMedia(payload.local_media_list)
		uploadProgress.value = uploadResult.success ? 100 : uploadProgress.value
		if (!uploadResult.success) {
			uni.showToast({ title: uploadResult.message || '媒体上传失败', icon: 'none' })
			return
		}

		const basePayload = {
			title: payload.title,
			content: payload.content,
			location: payload.location,
			start_date: payload.start_date,
			end_date: payload.end_date,
			is_Stage: payload.is_Stage,
			event_tag: payload.event_tag
		}

		if (isEditMode.value) {
			// 共同经历邀请独立处理，保存正文时不覆盖他人刚刚接受或退出后的名单。
			const response = await httpRequest('/edit_event', {
				...basePayload,
				event_id: eventId.value,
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
			uni.$emit('career-event-updated', targetType.value === 'organization'
				? { target_uid: targetUid.value, uid: targetUid.value, org_id: targetOrgId.value || targetUid.value, of_type: 'organization', event_id: eventId.value }
				: { target_uid: targetUid.value, uid: targetUid.value, event_id: eventId.value })
			uni.showToast({ title: '修改已保存', icon: 'success' })
		} else {
			// 添加模式
			const response = await httpRequest('/add_event', {
				...basePayload,
				share_uids: payload.share_uids,
				of_type: targetType.value,
				org_id: targetOrgId.value,
				of_uid: targetUid.value,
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
			if (fromInterview.value) {
				uni.setStorageSync('interviewPublishSuccess', '1')
			}
			playInsertCeremony(payload)
			backDelay = CEREMONY_TOTAL_MS
		}
		setTimeout(() => uni.navigateBack(), backDelay)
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
	if (targetType.value === 'organization') {
		const orgProfile = await getOrgInfo(targetUid.value).catch(() => null)
		birthDate.value = String(orgProfile?.establishday || '').trim() || '1000-01-01'
		return
	}
	const userinfo = await getUserinfo(targetUid.value)
	birthDate.value = String(userinfo?.birthday || '').trim() || '1000-01-01'
}

function buildAddInitialData(options) {
	targetType.value = String(options?.type || options?.of_type || '').trim().toLowerCase() === 'organization' ? 'organization' : 'user'
	targetOrgId.value = String(options?.org_id || '').trim()
	targetUid.value = String(options?.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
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
	fromInterview.value = !!aiPreFill.from_interview
	if (aiPreFill && (aiPreFill.title || aiPreFill.content || aiPreFill.start_date || aiPreFill.event_tag || aiPreFill.target_uid)) {
		if (aiPreFill.title) initialData.value.title = String(aiPreFill.title).slice(0, 30)
		if (aiPreFill.content) initialData.value.content = String(aiPreFill.content).slice(0, 2000)
		if (aiPreFill.start_date) initialData.value.start_date = String(aiPreFill.start_date)
		if (aiPreFill.end_date) initialData.value.end_date = String(aiPreFill.end_date)
		if (aiPreFill.event_tag) initialData.value.event_tag = String(aiPreFill.event_tag)
		if (aiPreFill.is_stage) initialData.value.is_Stage = true
		if (aiPreFill.target_uid) {
			targetUid.value = String(aiPreFill.target_uid)
			if (targetType.value !== 'organization') {
				initialData.value.share_uids = [targetUid.value]
			}
		}
		if (aiPreFill.location && typeof aiPreFill.location === 'object') {
			initialData.value.location = { ...aiPreFill.location }
		}
		if (Array.isArray(aiPreFill.local_media_list) && aiPreFill.local_media_list.length) {
			initialData.value.local_media_list = aiPreFill.local_media_list.map(item => ({
				path: String(item.path || item.tempFilePath || ''),
				name: String(item.name || String(item.path || '').split('/').pop() || ''),
				media_type: item.media_type || 'image',
				contentType: item.contentType || ''
			})).filter(item => item.path)
		}
		uni.removeStorageSync('aiPreFillData')
	}
}

onLoad(async options => {
	const eventIdParam = String(options?.event_id || '').trim()
	uni.setNavigationBarTitle({ title: eventIdParam ? '编辑生涯事件' : '添加生涯事件' })
	if (eventIdParam) {
		// 编辑模式
		eventId.value = eventIdParam
		targetType.value = String(options?.type || options?.of_type || '').trim().toLowerCase() === 'organization' ? 'organization' : 'user'
		targetOrgId.value = String(options?.org_id || '').trim()
		targetUid.value = String(options?.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
		await loadEventData()
		await loadBirthDate()
	} else {
		// 添加模式
		buildAddInitialData(options)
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
	if (data.content) fd.content = String(data.content).slice(0, 2000)
}

function openAiAssistant() {
	aiAssistantRef.value?.openChat('把这段经历讲给我听，我帮你润色成更生动的描述；也可以说"进入访谈模式"，我边聊边帮你整理成事件～')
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
	background: var(--vus-bg-card);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.18);
}

.upload-progress-title {
	display: block;
	font-size: 30rpx;
	color: var(--vus-text-title);
}

.upload-progress-text {
	display: block;
	margin-top: 10rpx;
	font-size: 24rpx;
	color: var(--vus-accent);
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
	background: linear-gradient(90deg, #d4a76d 0%, var(--vus-accent) 100%);
	transition: width 0.18s ease;
}
/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.page-container {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 0;
		box-sizing: border-box;
		/* 内容超出时整页可向下滚动，不受固定高度限制 */
		height: auto;
		overflow: visible;
	}

	:deep(.form-card) {
		width: 100%;
		max-width: 720px;
		margin-left: auto;
		margin-right: auto;
	}

	.upload-progress-card {
		max-width: 640px;
	}
}
/* #endif */
</style>
