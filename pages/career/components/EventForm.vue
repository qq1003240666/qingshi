<template>
	<view class="form-page" :style="mpPageStyle">
		<view class="top-nav" :style="mpNavStyle">
			<view class="nav-action nav-action-left" @click="goBack">
				<uni-icons type="left" size="18" color="var(--vus-accent)"></uni-icons>
				<text class="nav-action-text">返回</text>
			</view>
			<text class="nav-title">{{ pageTitle }}</text>
			<view class="nav-action nav-action-right" :class="{ 'nav-action-disabled': submitting || !canSubmit }" @click="emitSubmit">
				<text class="nav-action-text nav-action-text-strong">{{ submitting ? submittingText : submitText }}</text>
			</view>
		</view>

		<!-- AI 入口：一行提示，点击唤起青灵助手（润色与访谈都在助手内） -->
		<view v-if="showAiEntries && !eventId" class="ai-hint-bar" @click="emit('openAi')">
			<image class="ai-hint-icon" src="/static/base/qingling.png" mode="aspectFit" />
			<text class="ai-hint-text vus-flex-1">问青灵：润色这段经历，或聊聊往事自动整理</text>
			<uni-icons type="right" size="16" color="var(--vus-primary)" />
		</view>

		<view class="qs-panel form-card">
			<text class="form-chapter">事件信息</text>
			<view class="field-block">
				<text class="field-label">标题</text>
				<input v-model="formData.title" class="field-input" maxlength="30" placeholder="给这段经历起一个名字" />
			</view>

			<view class="field-block">
				<view class="field-head">
					<text class="field-label">时间</text>
					<view class="switch-row">
						<text class="switch-label">阶段事件</text>
						<switch :checked="isStageEvent" color="var(--vus-accent)" @change="handleChangeStageSwitch" />
					</view>
				</view>
				<view class="time-grid" :class="{ 'time-grid-single': !isStageEvent }">
					<HistoryDatePicker
						v-model="formData.start_date"
						:allow-b-c="allowBC"
						title="选择开始时间"
						placeholder="选择开始时间"
					/>
					<view v-if="isStageEvent" class="time-separator">~</view>
					<HistoryDatePicker
						v-if="isStageEvent"
						v-model="formData.end_date"
						:allow-b-c="allowBC"
						:min="formData.start_date"
						title="选择结束时间"
						placeholder="选择结束时间"
					/>
				</view>
			</view>

			<view class="field-block">
				<text class="field-label">内容</text>
				<textarea v-model="formData.content" class="field-textarea" maxlength="2000" auto-height placeholder="记录这段经历的故事、片段与意义" />
			<text class="field-counter">{{ contentCount }}/2000</text>
			</view>

		</view>
		<view class="qs-panel form-card">
			<text class="form-chapter">地点与人物</text>
			<view class="field-block">
				<view class="field-head">
					<text class="field-label">事件地点</text>
					<text class="field-tip" @click="chooseLocation">地图选点</text>
				</view>
				<view class="location-display" @click="chooseLocation">
					<uni-icons type="location" size="18" color="var(--vus-primary)"></uni-icons>
					<text class="location-text">{{ formData.location.address || formData.location.name || '点击选择事件地点' }}</text>
				</view>
			</view>

			<view class="field-block">
				<view class="field-head">
					<text class="field-label">事件标签</text>
					<text class="field-tip" @click="tagExpanded = !tagExpanded">{{ tagExpanded ? '收起' : '展开全部' }}</text>
				</view>
				<view class="tag-row" :class="{ 'tag-row-collapsed': !tagExpanded }" v-if="tagExpanded">
					<view v-for="tagItem in CAREER_EVENT_TAG_OPTIONS" :key="tagItem.value" class="tag-chip" :class="{ 'tag-chip-active': formData.event_tag === tagItem.value }"
						@click="formData.event_tag = tagItem.value">
						<image class="tag-icon" :src="tagItem.icon" mode="aspectFit"></image>
						<text class="tag-text">{{ tagItem.label }}</text>
					</view>
				</view>
				<scroll-view v-else class="tag-scroll" scroll-x show-scrollbar="false">
					<view class="tag-row tag-row-inline">
						<view v-for="tagItem in CAREER_EVENT_TAG_OPTIONS" :key="tagItem.value" class="tag-chip" :class="{ 'tag-chip-active': formData.event_tag === tagItem.value }"
							@click="formData.event_tag = tagItem.value">
							<image class="tag-icon" :src="tagItem.icon" mode="aspectFit"></image>
							<text class="tag-text">{{ tagItem.label }}</text>
						</view>
					</view>
				</scroll-view>
			</view>

			<view class="field-block">
				<view class="field-head">
					<text class="field-label">共同经历人</text>
				</view>
				<scroll-view class="user-scroll" scroll-x show-scrollbar="false">
					<view class="selected-user-list">
						<view v-for="userItem in selectedUserCardList" :key="userItem.uid" class="selected-user-item">
							<image class="selected-user-avatar" :src="userItem.avatar" mode="aspectFill"></image>
							<text class="selected-user-name">{{ userItem.nickname }}</text>
						</view>
					</view>
				</scroll-view>
			</view>

			<view v-if="showInviteSection" class="field-block">
				<view class="field-head">
					<text class="field-label">邀请共同经历人</text>
				</view>
				<view class="invite-user-grid">
					<view v-for="userItem in inviteUserCardList" :key="userItem.uid" class="selected-user-item invite-user-item">
						<image class="selected-user-avatar" :src="userItem.avatar" mode="aspectFill"></image>
						<text class="selected-user-name">{{ userItem.nickname }}</text>
					</view>
					<view class="selected-user-add invite-user-add" @click="openInviteUserPicker">
						<uni-icons type="plusempty" size="18" color="var(--vus-primary)"></uni-icons>
					</view>
				</view>
			</view>

		</view>
		<view class="qs-panel form-card">
			<text class="form-chapter">照片与附件</text>
			<view class="field-block">
				<view class="field-head">
					<text class="field-label">媒体</text>
					<text class="field-tip" @click="chooseMediaFiles">添加图片或视频</text>
				</view>
				<view class="media-grid">
					<view v-for="mediaItem in mergedMediaList" :key="mediaItem.key" class="media-card">
						<image v-if="mediaItem.media_type === 'image'" class="media-cover" :src="mediaItem.url" mode="aspectFill" @click="previewMedia(mediaItem)"></image>
						<video v-else class="media-cover" :src="mediaItem.url" object-fit="cover" :controls="true"></video>
						<view class="media-remove" @click="removeMedia(mediaItem)">
							<uni-icons type="closeempty" size="16" color="#ffffff"></uni-icons>
						</view>
					</view>
					<view v-if="mergedMediaList.length < MAX_MEDIA_COUNT" class="media-card media-card-add" @click="chooseMediaFiles">
						<uni-icons type="plusempty" size="24" color="var(--vus-accent)"></uni-icons>
						<text class="media-add-text">添加</text>
					</view>
				</view>
			</view>
		</view>

		<view v-if="showDelete" class="bottom-actions">
			<button class="qs-button qs-button-light danger-button" :disabled="deleting" @click="emitDelete">{{ deleting ? deletingText : deleteText }}</button>
		</view>

		<user-picker-popup :visible="invitePickerVisible" :title="'选择邀请参与人'" :description="'添加共同经历人后，对方将在消息中心收到审批邀请。对方同意后，这篇生涯经历会出现在对方自己的生涯页时间轴上。'" :include-mode="'all'" :selected-uids="[]" :blocked-uids="blockedInviteUids" @update:visible="invitePickerVisible = $event"
			@confirm="handleConfirmInviteUsers" />
	</view>
</template>

<script setup>
	import { computed, ref, watch } from 'vue'
	import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
	import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
	import { compareHistoryDates, normalizeHistoryDate } from '@/utils/historyDate'
	import { httpRequest } from '@/utils/request'
	import { previewCachedImageUrls } from '@/utils/previewImageCache'
	import { getCachedProfileCard, preloadProfileCards } from '@/utils/profileCache'
	import { CAREER_EVENT_TAG_OPTIONS } from '../useCareerDisplay'

	const props = defineProps({
		pageTitle: { type: String, default: '生涯事件' },
		submitText: { type: String, default: '保存' },
		submittingText: { type: String, default: '保存中' },
		deleteText: { type: String, default: '删除事件' },
		deletingText: { type: String, default: '删除中' },
		submitting: { type: Boolean, default: false },
		deleting: { type: Boolean, default: false },
		showDelete: { type: Boolean, default: false },
		ownerUid: { type: String, default: '' },
		allowBC: { type: Boolean, default: false },
		eventId: { type: String, default: '' },
		showInviteSection: { type: Boolean, default: false },
		showAiEntries: { type: Boolean, default: true },
		initialData: {
			type: Object,
			default: () => ({
				title: '',
				start_date: '',
				end_date: '',
				content: '',
				event_tag: 'record',
				is_Stage: false,
				share_uids: [],
				invite_uids: [],
				persisted_media_list: [],
				local_media_list: []
			})
		}
	})

	const emit = defineEmits(['submit', 'delete', 'openAi'])

	// 小程序端自定义导航：胶囊按钮独占状态栏下方一条带（约 44px），
	// 所以顶栏内容整体下移到胶囊下方，避免「发布」被胶囊按钮遮挡；
	// H5 端这两个样式串为空，走样式表里的 H5 规则。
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

	const defaultAvatar = '/static/navigationbar/profile.png'
	const invitePickerVisible = ref(false)
	const tagExpanded = ref(false)
	const formData = ref(createDefaultForm())
	const removedMediaUrlList = ref([])
	const lockedSharedUids = computed(() => {
		const safeOwnerUid = String(props.ownerUid || '').trim()
		return safeOwnerUid ? [safeOwnerUid] : []
	})

	const isStageEvent = computed(() => !!formData.value.is_Stage)
	const contentCount = computed(() => String(formData.value.content || '').length)
	const canSubmit = computed(() => {
		if (!String(formData.value.title || '').trim()) {
			return false
		}
		if (!String(formData.value.start_date || '').trim()) {
			return false
		}
		if (formData.value.is_Stage && !String(formData.value.end_date || '').trim()) {
			return false
		}
		return true
	})

	// 单个生涯事件媒体总数上限；微信单次最多选 9 个，可分批继续添加
	const MAX_MEDIA_COUNT = 30

	const mergedMediaList = computed(() => {
		const persistedList = (formData.value.persisted_media_list || []).map(item => ({
			key: `persisted-${item.url}`,
			type: 'persisted',
			url: item.url,
			media_type: item.media_type || 'image',
			content_type: item.content_type || ''
		}))
		const localList = (formData.value.local_media_list || []).map(item => ({
			key: `local-${item.path}`,
			type: 'local',
			url: item.path,
			path: item.path,
			name: item.name,
			size: item.size,
			contentType: item.contentType,
			media_type: item.media_type || 'image'
		}))
		return [...persistedList, ...localList]
	})

	const selectedUserCardList = computed(() => {
		return (formData.value.share_uids || []).map(uid => {
			// 按 uid 前缀统一读取：组织 uid 也能读到组织头像/名称
			const profile = getCachedProfileCard(uid) || {}
			return {
				uid,
				nickname: profile.nickname || `用户${String(uid).slice(-6)}`,
				avatar: profile.avatar || defaultAvatar
			}
		})
	})
	const inviteUserCardList = computed(() => {
		return (formData.value.invite_uids || []).map(uid => {
			const profile = getCachedProfileCard(uid) || {}
			return {
				uid,
				nickname: profile.nickname || `用户${String(uid).slice(-6)}`,
				avatar: profile.avatar || defaultAvatar
			}
		})
	})
	const blockedInviteUids = computed(() => {
		const ownerUid = String(props.ownerUid || '').trim()
		const shareUidList = Array.isArray(formData.value.share_uids) ? formData.value.share_uids.map(item => String(item || '').trim()).filter(Boolean) : []
		const inviteUidList = Array.isArray(formData.value.invite_uids) ? formData.value.invite_uids.map(item => String(item || '').trim()).filter(Boolean) : []
		return [...new Set([ownerUid, ...shareUidList, ...inviteUidList].filter(Boolean))]
	})

	watch(() => props.initialData, value => {
		formData.value = normalizeInitialData(value)
		formData.value.share_uids = ensureOwnerInSharedUsers(formData.value.share_uids)
		removedMediaUrlList.value = []
	}, { immediate: true, deep: true })

	// 共同经历人 / 邀请人含组织 uid 时按前缀补齐资料，否则只读用户缓存拿不到组织头像
	watch(
		() => [...(formData.value.share_uids || []), ...(formData.value.invite_uids || [])],
		uidList => {
			preloadProfileCards(uidList)
		},
		{ immediate: true }
	)

	function createDefaultForm() {
		return {
			title: '',
			start_date: '',
			end_date: '',
			content: '',
			event_tag: 'record',
			is_Stage: false,
			share_uids: [],
			invite_uids: [],
			persisted_media_list: [],
			local_media_list: [],
			location: {},
		}
	}

	function normalizeInitialData(data = {}) {
		return {
			...createDefaultForm(),
			title: String(data.title || '').trim(),
			start_date: String(data.start_date || '').trim(),
			end_date: String(data.end_date || '').trim(),
			content: String(data.content || '').trim(),
			event_tag: String(data.event_tag || data.label || 'record').trim() || 'record',
			is_Stage: !!(data.is_Stage ?? data.is_phase_event),
			share_uids: Array.isArray(data.share_uids) ? data.share_uids.map(item => String(item || '').trim()).filter(Boolean) : [],
			invite_uids: Array.isArray(data.invite_uids) ? data.invite_uids.map(item => String(item || '').trim()).filter(Boolean) : [],
			persisted_media_list: Array.isArray(data.persisted_media_list) ? data.persisted_media_list : [],
			local_media_list: Array.isArray(data.local_media_list) ? data.local_media_list : [],
			location: data.location && typeof data.location === 'object' ? { ...data.location } : {},
		}
	}

	function ensureOwnerInSharedUsers(uidList = []) {
		const safeOwnerUid = String(props.ownerUid || '').trim()
		const normalizedUidList = (Array.isArray(uidList) ? uidList : []).map(item => String(item || '').trim()).filter(Boolean)
		if (!safeOwnerUid) {
			return [...new Set(normalizedUidList)]
		}
		if (!normalizedUidList.includes(safeOwnerUid)) {
			normalizedUidList.unshift(safeOwnerUid)
		}
		return [...new Set(normalizedUidList)]
	}

	function handleChangeStageSwitch(event) {
		formData.value.is_Stage = !!event.detail.value
		if (!formData.value.is_Stage) {
			formData.value.end_date = ''
		}
	}

	function openInviteUserPicker() {
		if (!props.showInviteSection || !String(props.eventId || '').trim()) {
			return
		}
		invitePickerVisible.value = true
	}

	async function handleConfirmInviteUsers(uidList) {
		const nextUidList = (Array.isArray(uidList) ? uidList : []).map(item => String(item || '').trim()).filter(uid => uid && !blockedInviteUids.value.includes(uid))
		if (!nextUidList.length) {
			uni.showToast({ title: '请选择有效的邀请参与人', icon: 'none' })
			return
		}
		uni.showModal({
			title: '确认发送邀请',
			content: `确认将这 ${nextUidList.length} 位用户添加到本事件中吗？系统会向对方管理员发送确认消息。`,
			confirmColor: 'var(--vus-accent)',
			async success(res) {
				if (!res.confirm) {
					return
				}
				const response = await httpRequest('/add_event_share', {
					event_id: props.eventId,
					target_uids: nextUidList
				})
				if (response.code !== 200) {
					uni.showToast({ title: response.message || '邀请发送失败', icon: 'none' })
					return
				}
				formData.value.invite_uids = [...new Set([...(formData.value.invite_uids || []), ...(response.data?.invite_uids || nextUidList)])]
				uni.showToast({ title: '邀请已发送', icon: 'success' })
			}
		})
	}

	async function chooseMediaFiles() {
		const remainCount = MAX_MEDIA_COUNT - mergedMediaList.value.length
		if (remainCount <= 0) {
			uni.showToast({ title: `最多添加 ${MAX_MEDIA_COUNT} 个图片或视频`, icon: 'none' })
			return
		}
		try {
			const chooseResult = await new Promise((resolve, reject) => {
			uni.chooseMedia({
				// 微信单次最多选 9 个，剩余额度不足时按剩余数量选择
				count: Math.min(remainCount, 9),
				mediaType: ['image', 'video'],
			sourceType: ['album'],
			sizeType: ['compressed', 'original'],
				success: resolve,
				fail: reject
			})
		})
			const tempFiles = Array.isArray(chooseResult.tempFiles) ? chooseResult.tempFiles : []
			formData.value.local_media_list = [
				...(formData.value.local_media_list || []),
				...tempFiles.map(item => ({
					path: item.tempFilePath || item.path || '',
					name: String(item.tempFilePath || item.path || '').split('/').pop() || '',
					size: Number(item.size || 0),
					contentType: item.fileType === 'video' ? 'video/mp4' : 'image/jpeg',
					media_type: item.fileType === 'video' ? 'video' : 'image'
				})).filter(item => item.path)
			]
		} catch (error) {
		const errorMessage = String(error?.errMsg || '')
		if (errorMessage.includes('cancel')) {
			return
		}
		uni.showToast({ title: '选择媒体失败', icon: 'none' })
	}
}

	async function previewMedia(mediaItem) {
		if (!mediaItem?.url || mediaItem.media_type !== 'image') {
			return
		}
		const imageUrlList = mergedMediaList.value.filter(item => item.media_type === 'image').map(item => item.url)
		await previewCachedImageUrls({ current: mediaItem.url, urls: imageUrlList })
	}

	function removeMedia(mediaItem) {
		if (mediaItem.type === 'persisted') {
			removedMediaUrlList.value = [...removedMediaUrlList.value, mediaItem.url]
			formData.value.persisted_media_list = (formData.value.persisted_media_list || []).filter(item => item.url !== mediaItem.url)
			return
		}
		formData.value.local_media_list = (formData.value.local_media_list || []).filter(item => item.path !== mediaItem.path)
	}

	function emitSubmit() {
		if (!canSubmit.value || props.submitting) {
			return
		}
		const payload = { ...formData.value }
		payload.start_date = normalizeHistoryDate(payload.start_date)
		payload.end_date = payload.is_Stage ? normalizeHistoryDate(payload.end_date) : ''
		if (!payload.start_date || (payload.is_Stage && !payload.end_date)) {
			uni.showToast({ title: '请选择有效的事件日期', icon: 'none' })
			return
		}
		if (payload.is_Stage && compareHistoryDates(payload.end_date, payload.start_date) < 0) {
			uni.showToast({ title: '结束时间不能早于开始时间', icon: 'none' })
			return
		}
		emit('submit', {
			...payload,
			removed_media_url_list: [...removedMediaUrlList.value]
		})
	}

	function emitDelete() {
		emit('delete')
	}

	function goBack() {
		if (getCurrentPages().length > 1) {
			uni.navigateBack()
			return
		}
		// 直接打开（页面栈只有 1 层）时回生涯首页兜底
		uni.switchTab({ url: '/pages/career/career' })
	}

	function chooseLocation() {
		uni.getSetting({
			success(res) {
				// 用户明确拒绝过定位权限
				if (res.authSetting['scope.userLocation'] === false) {
					uni.showModal({
						title: '需要位置权限',
						content: '请在设置中开启位置权限后使用地图选点功能',
						confirmText: '去设置',
						success(modalRes) {
							if (modalRes.confirm) {
								uni.openSetting({})
							}
						}
					})
					return
				}
				// 已授权或权限状态未知（新版隐私授权下可能为 undefined），
				// 直接调用 chooseLocation，未授权时微信会弹出默认隐私授权弹窗
				doChooseLocation()
			},
			fail() {
				doChooseLocation()
			}
		})
	}

	function doChooseLocation() {
		uni.chooseLocation({
			success(res) {
				formData.value.location = {
					name: res.name || '',
					address: res.address || '',
					latitude: res.latitude,
					longitude: res.longitude,
				}
			},
			fail(err) {
				if (String(err.errMsg || '').includes('cancel')) return
				uni.showToast({ title: '选择地点失败，请检查定位权限', icon: 'none' })
			}
		})
	}

	defineExpose({ formData })
</script>

<style scoped>
	.form-page {
		/* 本页使用自定义导航（pages.json navigationStyle: custom），
		   顶部栏由 .top-nav 自绘，需额外让出小程序状态栏高度（H5 该变量为 0） */
		padding-top: calc(108rpx + var(--status-bar-height, 44px));
		padding-bottom: 120rpx;
	}

	/* AI 入口：一行提示条 */
	.ai-hint-bar {
		display: flex;
		align-items: center;
		gap: 12rpx;
		margin: 20rpx 30rpx;
		padding: 16rpx 24rpx;
		border-radius: 18rpx;
		background: linear-gradient(110deg, #f3e3cb, #faf3e6);
		border: 1rpx solid var(--vus-hairline);
	}

	.ai-hint-icon {
		width: 36rpx;
		height: 36rpx;
		flex-shrink: 0;
	}

	.ai-hint-text {
		font-size: 26rpx;
		color: var(--vus-primary-dark);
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
		/* 小程序自定义导航：webview 覆盖状态栏，用状态栏高度占位 */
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

	.form-card {
		margin-bottom: 22rpx;
		padding: 30rpx;
		width: calc(100% - 24rpx);
		max-width: 690rpx;
		margin-left: auto;
		margin-right: auto;
		box-sizing: border-box;
	}

	.form-card {
		display: flex;
		flex-direction: column;
		gap: 28rpx;
	}

	.field-block {
		display: flex;
		flex-direction: column;
		gap: 14rpx;
	}

	.field-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 18rpx;
	}

	.field-label {
		font-size: 28rpx;
		font-weight: 700;
		color: var(--vus-text-title);
	}

	.field-tip,
	.switch-label {
		font-size: 23rpx;
		color: var(--vus-accent);
	}

	.field-input,
	.field-textarea {
		width: 100%;
		box-sizing: border-box;
		padding: 24rpx;
		border-radius: 18rpx;
		background: rgba(255, 255, 255, 0.58);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
		font-size: 28rpx;
		line-height: 1.5;
		color: var(--vus-text-title);
	}

	.field-input {
		height: 92rpx;
		/* min-height: 92rpx; */
	}

	.field-textarea {
		min-height: 180rpx;
	}

	.field-counter {
		align-self: flex-end;
		font-size: 22rpx;
		color: #8a765f;
	}

	.location-display {
		display: flex;
		align-items: center;
		gap: 12rpx;
		padding: 24rpx;
		border-radius: 18rpx;
		background: rgba(255, 255, 255, 0.58);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
	}

	.location-text {
		font-size: 26rpx;
		color: var(--qs-brand-deep);
		flex: 1;
	}

	.switch-row {
		display: flex;
		align-items: center;
		gap: 10rpx;
	}

	.time-grid {
		display: grid;
		grid-template-columns: 1fr auto 1fr;
		gap: 14rpx;
		align-items: center;
	}

	.time-grid-single {
		grid-template-columns: 1fr;
	}

	.date-chip {
		padding: 24rpx;
		border-radius: 18rpx;
		background: rgba(255, 255, 255, 0.58);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
		font-size: 26rpx;
		color: var(--qs-brand-deep);
	}

	.time-separator {
		font-size: 28rpx;
		font-weight: 700;
		color: var(--vus-accent);
		text-align: center;
	}

	.tag-row {
		display: flex;
		flex-wrap: wrap;
		gap: 12rpx;
	}

	.tag-row-collapsed {
		max-height: none;
	}

	.tag-row-inline {
		flex-wrap: nowrap;
		width: max-content;
	}

	.tag-scroll {
		width: 100%;
		white-space: nowrap;
	}

	/* #ifdef H5 */
	@media screen and (min-width: 768px) {
		/* 顶部栏与内容区统一对齐到 960px 居中，避免通栏白条 */
		.top-nav {
			left: 50%;
			right: auto;
			transform: translateX(-50%);
			width: 100%;
			max-width: 960px;
			box-sizing: border-box;
			border-radius: 0 0 20px 20px;
			box-shadow: 0 2px 14px rgba(62, 35, 23, 0.05);
		}

		.form-page {
			/* 让出自绘顶部栏的高度（18rpx*2 + 内容 ≈ 76rpx） */
			padding-top: 90rpx;
			height: auto;
			min-height: 100vh;
			overflow: visible;
			box-sizing: border-box;
		}

		.ai-hint-bar,
		.form-card {
			width: 100%;
			max-width: 720px;
			margin-left: auto;
			margin-right: auto;
			box-sizing: border-box;
		}
	}

	.tag-scroll ::v-deep(::-webkit-scrollbar) {
		display: none;
	}

	.tag-scroll {
		scrollbar-width: none;
		-ms-overflow-style: none;
	}

	.tag-scroll ::v-deep(uni-scroll-view) {
		scrollbar-width: none;
		-ms-overflow-style: none;
	}

	.tag-scroll ::v-deep(uni-scroll-view::-webkit-scrollbar) {
		display: none;
	}
	/* #endif */

	.tag-chip {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 8rpx;
		padding: 14rpx 16rpx;
		border-radius: 999rpx;
		background: rgba(255, 255, 255, 0.48);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
		max-width: 100%;
		box-sizing: border-box;
	}

	.tag-chip-active {
		background: linear-gradient(135deg, rgba(255, 246, 229, 0.98) 0%, rgba(244, 225, 196, 0.95) 100%);
		border-color: rgba(138, 75, 42, 0.16);
	}

	.tag-icon {
		width: 28rpx;
		height: 28rpx;
	}

	.tag-text {
		font-size: 22rpx;
		color: var(--qs-brand-deep);
	}

	.user-scroll {
		white-space: nowrap;
	}

	.selected-user-list {
		display: inline-flex;
		gap: 12rpx;
		padding-bottom: 4rpx;
	}

	.selected-user-item,
	.selected-user-add {
		display: inline-flex;
		align-items: center;
		gap: 10rpx;
		padding: 12rpx 16rpx;
		border-radius: 14rpx;
		background: rgba(255, 250, 242, 0.9);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
	}

	.invite-user-item {
		background: rgba(245, 237, 226, 0.92);
		border-style: dashed;
	}

	.selected-user-avatar {
		width: 44rpx;
		height: 44rpx;
		border-radius: 50%;
	}

	.selected-user-name {
		font-size: 24rpx;
		color: var(--vus-text-title);
	}


	.invite-user-grid {
		display: flex;
		flex-wrap: wrap;
		gap: 12rpx;
	}

	.invite-user-add {
		justify-content: center;
		min-width: 76rpx;
	}

	.media-grid {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 14rpx;
		width: 100%;
	}

	.media-card {
		position: relative;
		height: 180rpx;
		min-width: 0;
		width: 100%;
		box-sizing: border-box;
		border-radius: 20rpx;
		overflow: hidden;
		background: rgba(255, 255, 255, 0.48);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
	}

	.media-cover {
		width: 100%;
		height: 100%;
	}

	.media-card-add {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 10rpx;
	}

	.media-add-text {
		font-size: 24rpx;
		color: var(--vus-accent);
	}

	.media-remove {
		position: absolute;
		top: 10rpx;
		right: 10rpx;
		width: 34rpx;
		height: 34rpx;
		border-radius: 50%;
		background: rgba(74, 40, 24, 0.58);
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.bottom-actions {
		margin-top: 4rpx;
	}

	.danger-button {
		color: #a63e32;
		border-color: rgba(166, 62, 50, 0.18);
	}

/* 	@media (max-width: 375px) {

		.time-grid:not(.time-grid-single),
		.time-grid {
			grid-template-columns: 1fr;
		}

		.time-separator {
			display: none;
		}

		.form-card {
			width: calc(100% - 20rpx);
			padding: 24rpx;
		}
	} */

.form-card { box-sizing: border-box; width: calc(100% - 48rpx); max-width: 760px; padding: 28rpx; }
.form-chapter {
	display: block;
	font-family: var(--vus-font-serif);
	color: var(--qs-brand-deep);
	font-weight: 700;
	font-size: 32rpx;
	border-left: 3px solid var(--qs-brand);
	padding-left: 16rpx;
}
.field-block + .field-block { border-top: 1px solid var(--vus-hairline); padding-top: 24rpx; }
.field-head { flex-wrap: wrap; gap: 10rpx; }
.field-label { font-weight: 600; }
.ai-hint-bar { max-width: 760px; margin: 20rpx auto; width: calc(100% - 48rpx); box-sizing: border-box; }
@media (orientation: landscape) and (max-height: 540px) {
	.form-card { width: 94%; padding: 16px; gap: 14px; }
	.ai-hint-bar { margin: 10px auto; width: 94%; padding: 8px 12px; border-radius: 9px; }
	.ai-hint-icon { width: 18px; height: 18px; }
	.ai-hint-text, .nav-action-text { font-size: 14px; }
	.nav-title { font-size: 17px; }
	/* #ifdef H5 */
	.top-nav { padding: 12px 20px; }
	.form-page { padding-top: calc(48px + env(safe-area-inset-top)); }
	/* #endif */
	.form-chapter { font-size: 17px; }
	.field-block { gap: 8px; }
	.field-block + .field-block { padding-top: 12px; }
	.field-label, .field-input, .field-textarea { font-size: 15px; }
	.field-input { height: 44px; padding: 0 12px; }
	.field-textarea { min-height: 104px; padding: 12px; }
	.field-tip, .field-counter, .switch-label { font-size: 12px; }
}

.field-input, .field-textarea { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.field-input:focus-within, .field-textarea:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
@media (orientation: landscape) and (max-height: 540px) {
	.field-input, .field-textarea { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.field-input { height: 44px; padding: 0 12px; }
}
.form-page { background: #f7f0e5; min-height: 100vh; box-sizing: border-box; }
</style>
