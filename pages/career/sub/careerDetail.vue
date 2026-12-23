<template>
	<view class="life-container">
		<h5-back-btn />
		<scroll-view class="page-scroll" scroll-y="true" :show-scrollbar="false">
			<view class="life-inner-wrapper">
				<CareerAvatarBar
					:add-visible="isCurrentUserManager"
					:share-visible="isCurrentUserManager"
					@add-event="handleAddEvent"
					:character="character"
					:current-identity-text="currentIdentityText"
					:life-span-text="lifeSpanText"
					:default-avatar="defaultAvatar"
					:ai-avatar-visible="!isOrganizationMode"
					:homepage-visible="!isOrganizationMode"
					:follow-visible="showFollowEntry"
					:followed="isTargetFollowed"
					:get-profile-label-style="getProfileLabelStyle"
					@open-share-popup="openSharePopup"
					@open-follow-popup="followPickerVisible = true"
					@open-ai-avatar-entry="openAiAvatarEntry"
					@open-homepage-popup="openHomepagePopup"
					@preview-avatar="previewCharacterAvatar"
				/>

				<view class="ai-hint-bar" @click="openAiAssistant">
					<image class="ai-hint-icon" src="/static/base/qingling.png" mode="aspectFit" />
					<text class="ai-hint-text vus-flex-1">问青灵，查找或梳理生涯经历</text>
					<uni-icons type="right" size="16" color="var(--vus-primary)" />
				</view>

				<CareerEventSelector
					:available-event-type-options="availableEventTypeOptions"
					:active-filter-label="activeFilterLabel"
					:get-filter-tag-style="getFilterTagStyle"
					@select="setFilterLabel"
				/>

				<CareerTimeline
				ref="careerTimelineRef"
				:current-date="currentDate"
				:start-date="startDate"
				:end-date="endDate"
				:current-left-year="currentLeftYear"
				:current-left-month="currentLeftMonth"
				:current-age-label="currentAgeLabel"
				:is-calendar-mode="isCalendarMode"
				:granularity-index="granularityIndex"
				:is-birthday-missing-for-edit="isBirthdayMissingForEdit"
				:loading="loading"
				:load-error="loadError"
				:keep-timeline-when-empty="isSegmentedTimeline"
				:filtered-life-experiences="filteredLifeExperiences"
				:processed-phase-experiences="processedPhaseExperiences"
				:ruler-years="rulerYears"
				:month-ruler-list="monthRulerList"
				:grouped-experiences="groupedExperiences"
				:current-granularity="currentGranularity"
				:nearest5-year-scale="nearest5YearScale"
				:timeline-outer-width="timelineOuterWidth"
				:timeline-width="timelineWidth"
				:blank-space="blankSpace"
				:scroll-into-view-id="scrollIntoViewId"
				:scroll-left-value="scrollLeftValue"
				:get-phase-color="getPhaseColor"
				:get-year-ruler-left="getYearRulerLeft"
				:is-active-year-mark="isActiveYearMark"
				:is-active-month-mark="isActiveMonthMark"
				:get-experience-node-left="getExperienceNodeLeft"
				:is-active-event-node="isActiveEventNode"
				:get-node-icon-style="getNodeIconStyle"
				:get-label-icon="getLabelIcon"
				@date-change="onDateChange"
				@change-year="changeYear"
				@toggle-calendar-mode="toggleCalendarMode"
				@switch-granularity="switchGranularity"
				@timeline-scroll="handleTimelineScroll"
				@scroll-touch-start="onScrollTouchStart"
				@scroll-touch-end="onScrollTouchEnd"
				@open-experience-detail="openExperienceDetail"
			/>

				<view class="calendar-container" v-show="isCalendarMode">
					<view class="calendar-header">
						<view class="calendar-nav" @click="changeCalendarMonth(-1)"><uni-icons type="left" size="18" color="var(--vus-primary)"></uni-icons></view>
						<text class="calendar-title vus-fw-700">{{ formatCareerYear(calendarYear) }}年{{ calendarMonth }}月</text>
					<view class="calendar-nav" @click="changeCalendarMonth(1)"><uni-icons type="right" size="18" color="var(--vus-primary)"></uni-icons></view>
				</view>
				<view class="calendar-weekday-row"><text v-for="wd in weekDays" :key="wd" class="calendar-weekday vus-text-center vus-fw-600">{{ wd }}</text></view>
					<view class="calendar-grid">
						<view v-for="(day, idx) in calendarDays" :key="idx" class="calendar-day-cell" :class="{ 'other-month': !day.isCurrentMonth, 'has-events': day.events.length > 0, 'is-today': day.isToday }">
							<text class="calendar-day-num" :class="{ 'today-badge': day.isToday, 'vus-text-center': day.isToday, 'vus-fw-700': day.isToday }">{{ day.dayNum }}</text>
							<view v-if="day.phaseEvents && day.phaseEvents.length > 0" class="calendar-phase-bars"><view v-for="pe in day.phaseEvents" :key="pe.id" class="calendar-phase-bar" :style="{ background: getPhaseColor(pe) }"></view></view>
							<view class="calendar-day-events"><view v-for="evt in day.events" :key="evt.id" class="calendar-event-dot" :style="{ background: getEventDotColor(evt.label) }" @click="openExperienceDetail(evt)"><image class="calendar-event-icon" :src="getLabelIcon(evt.label)" mode="aspectFit"></image></view></view>
						</view>
					</view>
				</view>

				<view v-if="(filteredLifeExperiences.length || nearestExperiences.length) && (isCalendarMode || (currentLeftYear && currentLeftMonth))" class="nearest-event-box">
					<text class="box-title vus-fw-700">
						{{ isCalendarMode ? `【${formatCareerYear(calendarYear)}年${calendarMonth}月】事件列表` : (currentGranularity === 1 ? `【${formatCareerYear(currentLeftYear)}年${currentLeftMonth}月】事件列表` : `【${formatCareerYear(nearest5YearScale)}年】事件列表`) }}
					</text>
					<view v-if="nearestExperiences.length" class="event-list">
						<template v-for="(experience, index) in nearestExperiences" :key="experience.id">
							<view v-if="index === firstPhaseEventIndex && firstPhaseEventIndex > 0" class="event-group-divider">
								<text class="event-group-divider-text vus-fw-600">阶段事件</text>
							</view>
							<view class="event-item" @click="openExperienceDetail(experience)">
								<view class="event-top-row">
									<view class="event-title-row">
										<text class="event-title vus-fw-700" user-select>{{ experience.title }}</text>
										<view class="event-label-row compact" :style="getCompactLabelStyle(experience.label)">
											<image class="event-label-icon" :src="getLabelIcon(experience.label)" mode="aspectFit"></image>
											<text class="event-label-name">{{ getLabelText(experience.label) }}</text>
										</view>
									</view>
									<text
										class="event-visibility small"
										:class="{ 'visibility-clickable': isCurrentUserManager }"
										@click.stop="isCurrentUserManager ? openPrivacyActionSheet(experience.id, experience.visibility) : null"
									>{{ getVisibilityText(experience.visibility) }}</text>
								</view>
								<text class="event-date vus-lh-1-7" user-select>{{ getExperienceDateDesc(experience) }}</text>
							<view class="event-content-wrap">
								<text class="event-content vus-lh-1-7" user-select>{{ experience.content || '暂无内容' }}</text>
								</view>
								<view class="event-interaction-counts">
									<text class="event-count-item">评论 {{ experience.fullEventData.comment_count || 0 }}</text>
									<text class="event-count-item">点赞 {{ experience.fullEventData.like_count || 0 }}</text>
								</view>
							</view>
						</template>
					</view>
					<view v-else class="empty-event-tip vus-text-center vus-fw-600">
						<text>{{ isCalendarMode ? `暂无${formatCareerYear(calendarYear)}年${calendarMonth}月的事件` : (currentGranularity === 1 ? `暂无${formatCareerYear(currentLeftYear)}年${currentLeftMonth}月的事件` : `暂无${formatCareerYear(nearest5YearScale)}年的事件`) }}</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="isCurrentUserManager" class="floating-btns">
			<view class="fab-item" @click="handleAddEvent">
				<view class="add-career-btn">
					<uni-icons type="plus-filled" size="56" color="var(--vus-primary)"></uni-icons>
				</view>
				<text class="fab-label vus-fw-600 vus-text-center">添加</text>
			</view>
		</view>

		<view v-if="sharePopupVisible" class="share-popup-overlay" @click="closeSharePopup">
			<view class="share-popup-dialog" @click.stop>
				<view class="share-popup-header">
					<text class="share-popup-title vus-fw-700">生涯分享</text>
					<view class="share-popup-close" @click="closeSharePopup">×</view>
				</view>
				<view class="share-popup-tabs">
					<view class="share-popup-tab vus-text-center" :class="{ active: sharePopupTab === 0 }" @click="sharePopupTab = 0">已有分享</view>
					<view class="share-popup-tab vus-text-center" :class="{ active: sharePopupTab === 1 }" @click="sharePopupTab = 1">新建分享</view>
				</view>
				<view v-if="sharePopupTab === 0" class="share-list-container">
					<view v-if="shareListLoading" class="share-list-status vus-text-center">加载中...</view>
					<view v-else-if="shareList.length === 0" class="share-list-status vus-text-center">暂无分享</view>
					<view v-else class="share-list">
						<view v-for="item in shareList" :key="item.share_id" class="share-card vus-radius-16">
							<view class="share-card-info">
								<view class="share-card-title-row">
									<text class="share-card-title vus-fw-600">{{ item.title || '未命名分享' }}</text>
									<text v-if="item.is_default" class="share-default-badge">默认</text>
								</view>
								<text class="share-card-meta">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
							</view>
							<view class="share-card-actions">
								<view class="share-card-actions-row">
									<view class="share-card-btn view" @click="viewShareDetail(item)">查看</view>
									<view class="share-card-btn edit" @click="editShare(item.share_id)">修改</view>
									<view class="share-card-btn del" @click="deleteShareItem(item.share_id)">删除</view>
								</view>
								<view class="share-card-actions-row share-card-actions-row--default">
									<view class="share-default-toggle" :class="{ active: item.is_default }" @click="toggleDefaultShare(item)">
										<view class="share-default-switch" :class="{ active: item.is_default }">
											<view class="share-default-dot"></view>
										</view>
										<text class="share-default-toggle-text">{{ item.is_default ? '默认分享' : '设为默认' }}</text>
									</view>
									<view class="share-default-help" @click.stop="showDefaultShareTip">?</view>
								</view>
							</view>
						</view>
					</view>
				</view>
				<view v-if="sharePopupTab === 1" class="share-create-entry">
					<text class="share-create-desc vus-text-center">创建一个分享链接，他人可通过二维码查看你筛选的生涯事件。</text>
					<view class="share-create-btn vus-fw-600" @click="goToShareCreate">新建生涯分享</view>
				</view>
			</view>
		</view>

		<view v-if="shareDetailVisible" class="share-detail-overlay" @click="shareDetailVisible = false">
			<view class="share-detail-dialog" @click.stop>
				<view class="share-detail-header">
					<text class="share-detail-title vus-fw-700">{{ shareDetailItem.title || '未命名分享' }}</text>
					<view class="share-detail-close" @click="shareDetailVisible = false">×</view>
				</view>
				<view class="share-detail-qrcodes">
					<view class="share-detail-qrcode-item">
						<text class="share-detail-qrcode-label vus-fw-600">小程序码</text>
						<image v-if="shareDetailQrcode" class="share-detail-qrcode" :src="shareDetailQrcode" mode="aspectFit"></image>
						<view v-else class="share-detail-loading vus-text-center">{{ shareDetailLoading ? '二维码加载中...' : '小程序码生成失败' }}</view>
						<text class="share-detail-qrcode-desc">扫码进入小程序</text>
					</view>
					<view class="share-detail-qrcode-item">
						<text class="share-detail-qrcode-label vus-fw-600">H5 网页二维码</text>
						<image v-if="shareDetailH5Qrcode" class="share-detail-qrcode" :src="shareDetailH5Qrcode" mode="aspectFit"></image>
						<view v-else class="share-detail-loading vus-text-center">{{ shareDetailLoading ? '二维码加载中...' : 'H5 二维码生成失败' }}</view>
						<text class="share-detail-qrcode-desc">扫码进入网页</text>
					</view>
				</view>
				<view v-if="shareDetailError" class="share-detail-error vus-text-center">{{ shareDetailError }}</view>
				<view class="share-detail-btn vus-fw-600" @click="previewShare()">预览分享</view>
			</view>
		</view>

		<CareerHomepagePopup
			:visible="homepagePopupVisible"
			:target-uid="targetUid"
			@update:visible="homepagePopupVisible = $event"
			@create="goHomepageCreate"
		/>

		<experience-login-banner :visible="isExperienceMode" />

		<user-picker-popup
			:visible="privacyPickerVisible"
			title="选择指定可见用户"
			include-mode="formal"
			:selected-uids="privacyDesignatedUids"
			@update:visible="privacyPickerVisible = $event"
			@confirm="handleConfirmPrivacyUsers"
		/>
		<AiFloatingAssistant hide-trigger ref="aiFabRef" />
		<AiAvatarFloatingAssistant
			:visible="aiAvatarChatVisible"
			:avatar-id="aiAvatarChatId"
			:target-uid="aiAvatarChatTargetUid"
			@update:visible="aiAvatarChatVisible = $event"
			@close="aiAvatarChatVisible = false"
		/>
		<AvatarEntryPicker
			:visible="aiAvatarEntryVisible"
			entry="career"
			:target-uid="targetUid"
			@close="aiAvatarEntryVisible = false"
			@select="onSelectAiAvatarEntry"
		/>
		<FollowGroupPicker
			v-model:visible="followPickerVisible"
			:target-uid="targetUid"
			:target-name="character.username"
		/>
</view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, provide, ref, watch } from 'vue'
import { onLoad, onPullDownRefresh, onShow, onUnload } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser } from '@/utils/userCache'
import { addHistoryMonths, calculateTimelineAge } from '@/utils/historyDate'
import { useCareerDateTools } from '../useCareerDateTools'
import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerLabelOpaqueBg, getCareerPhaseColor, getCareerVisibilityText, formatCareerDate, formatCareerYear } from '../useCareerDisplay'
import { useCareerPageLoader } from '../useCareerPageLoader'
import { useCareerTimelineScroll2 } from '../useCareerTimelineScroll2'
import ExperienceLoginBanner from '@/components/experience-login-banner/experience-login-banner.vue'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import AiAvatarFloatingAssistant from '@/components/AiAvatarFloatingAssistant/AiAvatarFloatingAssistant.vue'
import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'
import CareerAvatarBar from '../components/CareerAvatarBar.vue'
import FollowGroupPicker from '@/components/follow-group-picker/follow-group-picker.vue'
import { followState, loadFollowCache } from '@/utils/followCache'
import CareerHomepagePopup from '../components/CareerHomepagePopup.vue'
import CareerEventSelector from '../components/CareerEventSelector.vue'
import CareerTimeline from '../components/CareerTimeline.vue'

const CONSTS = {
	SCROLL_DEBOUNCE_TIME: 5,
	SCROLL_TIMEOUT_DELAY: 50,
	MAX_AGE: 120,
	PHASE_EVENT_HEIGHT: 20,
	PHASE_EVENT_GAP: 8,
	PHASE_EVENT_BASE_TOP: 120,
	MAX_PHASE_EVENT_LAYER: 3
}

const defaultAvatar = '/static/navigationbar/profile.png'
const experienceUid = APP_CONFIG.experienceUser?.uid || '100000000000'
const experienceAccessToken = APP_CONFIG.experienceUser?.accessToken || ''
const loginPagePath = APP_CONFIG.loginPagePath || '/pages/profile/login/login'
const instance = getCurrentInstance()
const aiFabRef = ref(null)
const targetNickname = ref('')
const careerEntry = ref('')
const careerEntryOrgId = ref('')

provide('aiPageContext', computed(() => ({
	page: 'career',
	target_uid: targetUid.value,
	target_nickname: targetNickname.value,
})))

function openAiAssistant() {
	aiFabRef.value?.openChat('你正在查看生涯时间轴，可以问我"分析一下我的经历""帮我看看2020年的事件"等～')
}
const screenWidth = uni.getSystemInfoSync().windowWidth

onShow(() => {
	aiFabRef.value?.resetToInitial()
	uni.$on('ai-scroll-to-date', handleAiScrollToDate)
})

function handleAiScrollToDate(data) {
	if (!data || !data.year) return
	scrollToTargetYear(data.year, data.month || 1)
}

const pageHorizontalPaddingRpx = 40
const timelineCardHorizontalPaddingRpx = 40
const rpxToPxRatio = screenWidth / 750
const defaultTimelineViewportWidth = Math.max(screenWidth - (pageHorizontalPaddingRpx + timelineCardHorizontalPaddingRpx) * rpxToPxRatio, 0)

const timelineViewportWidth = ref(defaultTimelineViewportWidth)
const scrollViewRef = ref(null)
const careerTimelineRef = ref(null)
const isDragging = ref(false)
const scrollEndTimer = ref(null)
const scrollIntoViewId = ref('')
const isArrowClicking = ref(false)
const loadOptions = ref({})
const isInitializing = ref(false)

const {
	loading,
	loadError,
	rawCharacter,
	lifeExperiences,
	targetUid,
	targetType,
	targetOrgId,
	currentMyUid,
	isExperienceMode,
	pageReady,
	manageUids,
	resolveTargetInfo,
	loadCareerPage,
	loadRawCharacter,
	loadCareerList,
	registerCareerEventListeners,
	unregisterCareerEventListeners
} = useCareerPageLoader({
	experienceUid,
	experienceAccessToken,
	getCurrentDateStr: () => getCurrentDateStr(),
	defaultAvatar,
	formatCareerExperience,
	afterLoad: async () => {
		processedPhaseExperiences.value = []
		nearestExperiences.value = []
		await initTimeline()
	},
	// 事件增删改后只重新加载了首屏区间，需要清空懒加载缓存，保证拖动时会重新请求
	afterRefresh: async ({ yearStart } = {}) => {
		lazyLoadedSegments.clear()
		lazyLoadingSegments.clear()
		lazyLastSegKey.value = ''
		if (isSegmentedTimeline.value && yearStart) {
			lazyLoadedSegments.add(_segmentKey(Number(yearStart)))
		}
	}
})

const aiAvatarEntryVisible = ref(false)
const aiAvatarChatVisible = ref(false)
const aiAvatarChatId = ref('')
const aiAvatarChatTargetUid = ref('')
function openAiAvatarEntry() {
	if (!targetUid.value) {
		uni.showToast({ title: '当前无可用用户', icon: 'none' })
		return
	}
	aiAvatarEntryVisible.value = true
}
function onSelectAiAvatarEntry(item) {
	aiAvatarEntryVisible.value = false
	if (!item?.avatar_id) return
	aiAvatarChatId.value = String(item.avatar_id).trim()
	aiAvatarChatTargetUid.value = String(item.target_uid || targetUid.value || '').trim()
	aiAvatarChatVisible.value = true
}

const character = ref({
	username: '',
	avatar_url: '',
	introduction: '',
	labels: [],
	birthday: '',
	deathday: '',
	isDead: false,
	age: 0,
	birthYear: 0,
	birthMonth: 0,
	deathYear: 0,
	deathMonth: 0,
	endYear: 0,
	endMonth: 0
})
const currentLeftYear = ref(0)
const currentLeftMonth = ref(0)
const startDate = ref('')
const endDate = ref('')
const currentDate = ref('')
const nearest5YearScale = ref(0)
const nearestExperiences = ref([])
const scrollLeftValue = ref(0)
// 时间轴实际滚动位置：用户拖动时实时更新，用于判定离中心光标最近的事件节点
const timelineScrollLeft = ref(0)
const processedPhaseExperiences = ref([])
const granularityOptions = ref([
	{ label: '5年/屏幕宽度', value: 5 },
	{ label: '1年/屏幕宽度', value: 1 }
])
const granularityIndex = ref(1)
// 时间轴跨度过大时的锁粒度控制
const MAX_SPAN_FOR_FULL_GRANULARITY = 1000
const SEGMENT_SIZE_YEARS = 100
const timelineLockGranularity = ref(false)
// 是否处于分段懒加载模式（仅超长时间轴开启）
const isSegmentedTimeline = ref(false)
// 分段懒加载：已加载/加载中的分段（key = `segStart__segEnd`）
const lazyLoadedSegments = new Set()
const lazyLoadingSegments = new Set()
const lazyLastSegKey = ref('')
const activeFilterLabel = ref('')
const isCalendarMode = ref(false)
const calendarYear = ref(new Date().getFullYear())
const calendarMonth = ref(new Date().getMonth() + 1)
const sharePopupVisible = ref(false)
const sharePopupTab = ref(0)
const shareList = ref([])
const shareListLoading = ref(false)
const shareDetailVisible = ref(false)
const shareDetailItem = ref({})
const shareDetailQrcode = ref('')
const shareDetailH5Qrcode = ref('')
const shareDetailLoading = ref(false)
const shareDetailError = ref('')
const homepagePopupVisible = ref(false)
const privacyPickerVisible = ref(false)
const privacyDesignatedUids = ref([])
const privacyEventId = ref('')
const pendingPrivacySetting = ref('all')

const eventTypeOptions = CAREER_EVENT_TYPE_OPTIONS
const weekDays = ['一', '二', '三', '四', '五', '六', '日']

const currentGranularity = computed(() => granularityOptions.value[granularityIndex.value].value)
const isOrganizationMode = computed(() => targetType.value === 'organization')
const currentIdentityText = computed(() => {
	if (isOrganizationMode.value) {
		return '组织生涯'
	}
	if (isExperienceMode.value) {
		return '体验用户'
	}
	return '人物生涯'
})
const isBirthdayMissingForEdit = computed(() => !isOrganizationMode.value && !String(rawCharacter.value.birthday || '').trim())
const isCurrentUserManager = computed(() => {
	const myUid = String(currentMyUid.value || '').trim()
	if (!myUid) return false
	return myUid === targetUid.value || manageUids.value.includes(myUid)
})
// 收藏（单向关注）：查看他人生涯时展示，可从右上角菜单进入
const followPickerVisible = ref(false)
const showFollowEntry = computed(() => {
	const safeTargetUid = String(targetUid.value || '').trim()
	const safeMyUid = String(currentMyUid.value || '').trim()
	if (!safeTargetUid || !safeMyUid || isOrganizationMode.value) {
		return false
	}
	return safeTargetUid !== safeMyUid
})
const isTargetFollowed = computed(() => {
	const safeTargetUid = String(targetUid.value || '').trim()
	if (!safeTargetUid) {
		return false
	}
	return followState.value.items.some(item => String(item.target_uid || '').trim() === safeTargetUid)
})
watch([targetUid, currentMyUid], () => {
	if (showFollowEntry.value) {
		loadFollowCache().catch(() => {})
	}
}, { immediate: true })
const availableEventTypeOptions = computed(() => {
	const labelSet = new Set(lifeExperiences.value.map(item => item.label || 'record'))
	return eventTypeOptions.filter(item => labelSet.has(item.value))
})
const filteredLifeExperiences = computed(() => {
	return lifeExperiences.value.filter(experience => {
		if (!activeFilterLabel.value) {
			return true
		}
		return (experience.label || 'record') === activeFilterLabel.value
	})
})

// 时间轴阶段条只排列“与当前所选时间重叠”的阶段事件（与下方事件列表同口径），
// 不再使用 ±20 年窗口：避免窗口内非当前时间的事件抢占层级，把当前发生的事件挤掉。
const currentTimePhaseExperiences = computed(() => filteredLifeExperiences.value.filter(isPhaseInCurrentTime))

const calendarMonthEvents = computed(() => {
	const year = calendarYear.value
	const month = calendarMonth.value
	return filteredLifeExperiences.value.filter(experience => {
		if (experience.is_phase_event) return false
		return getYearFromDate(experience.date) === year && getMonthFromDate(experience.date) === month
	})
})
const calendarMonthPhaseEvents = computed(() => {
	const range = getMonthRangeNumber(calendarYear.value, calendarMonth.value)
	return filteredLifeExperiences.value.filter(experience => {
		if (!experience.is_phase_event || !experience.start_date) return false
		const phaseStart = toDateNumber(experience.start_date)
		const phaseEnd = toDateNumber(experience.end_date) || phaseStart
		if (!phaseStart) return false
		return !(range.end < phaseStart || range.start > phaseEnd)
	})
})
const calendarDays = computed(() => {
	const year = calendarYear.value
	const month = calendarMonth.value
	const firstDay = createCalendarDate(year, month - 1, 1)
	const daysInMonth = createCalendarDate(year, month, 0).getDate()
	let startDow = firstDay.getDay()
	if (startDow === 0) startDow = 7
	startDow -= 1
	const today = new Date()
	const todayKey = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
	const days = []
	const prevLast = createCalendarDate(year, month - 1, 0).getDate()
	for (let index = startDow - 1; index >= 0; index -= 1) {
		days.push({ dayNum: prevLast - index, isCurrentMonth: false, isToday: false, events: [], dateKey: '', phaseEvents: [] })
	}
	for (let day = 1; day <= daysInMonth; day += 1) {
		const dateKey = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
		// 只有年份的事件（如 "-551"）归到 1 日，保证日历中可见
		const dayEvents = calendarMonthEvents.value.filter(evt => (parseDate(evt.date).day || 1) === day)
		const dayNumber = year * 10000 + month * 100 + day
		const dayPhase = calendarMonthPhaseEvents.value.filter(phaseEvent => {
			const phaseStart = toDateNumber(phaseEvent.start_date)
			const phaseEnd = toDateNumber(phaseEvent.end_date) || phaseStart
			return dayNumber >= phaseStart && dayNumber <= phaseEnd
		})
		days.push({ dayNum: day, isCurrentMonth: true, isToday: dateKey === todayKey, events: dayEvents, dateKey, phaseEvents: dayPhase })
	}
	while (days.length < 42) {
		const pad = days.length - startDow - daysInMonth + 1
		days.push({ dayNum: pad, isCurrentMonth: false, isToday: false, events: [], dateKey: '', phaseEvents: [] })
	}
	return days
})
const lifeSpanText = computed(() => {
	if (isOrganizationMode.value) {
		if (!character.value.birthday) {
			return '暂无组织成立时间'
		}
		return `组织成立：${formatCareerDate(character.value.birthday)}`
	}
	if (!character.value.birthday) {
		return '暂无时间信息'
	}
	return `${formatCareerDate(character.value.birthday)} - ${character.value.isDead ? formatCareerDate(character.value.deathday) : '至今'}（${character.value.isDead ? '享年' : '年龄'}${character.value.age}岁）`
})
const firstPhaseEventIndex = computed(() => nearestExperiences.value.findIndex(item => !!item?.is_phase_event))

const {
	parseDate,
	toDateNumber,
	getTotalMonthsBetweenDates,
	addMonthsToDate,
	calculateAge,
	addYearsToDate,
	getCurrentDateStr
} = useCareerDateTools()

const monthUnitWidth = computed(() => timelineViewportWidth.value / (currentGranularity.value * 12))
const timelineStartDate = computed(() => {
	const birthdayText = String(character.value.birthday || '').trim()
	if (!birthdayText) {
		return ''
	}
	const birthDate = parseDate(birthdayText)
	if (!birthDate.year || !birthDate.month) {
		return ''
	}
	return `${birthDate.year}-${String(birthDate.month).padStart(2, '0')}-01`
})
const timelineEndDate = computed(() => {
	if (!character.value.endYear || !character.value.endMonth) {
		return ''
	}
	return `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
})
const totalTimelineMonths = computed(() => {
	if (!timelineStartDate.value || !timelineEndDate.value) {
		return 0
	}
	return getTotalMonthsBetweenDates(timelineStartDate.value, timelineEndDate.value)
})
const timelineWidth = computed(() => totalTimelineMonths.value * monthUnitWidth.value)
const blankSpace = computed(() => timelineViewportWidth.value / 2)
const timelineOuterWidth = computed(() => timelineWidth.value + 2 * blankSpace.value)
const rulerYears = computed(() => {
	const years = []
	if (!timelineStartDate.value) {
		return years
	}
	const start = parseDate(timelineStartDate.value)
	const end = parseDate(timelineEndDate.value || timelineStartDate.value)
	const startYear = Number(start.year)
	const endYear = Number(end.year)
	if (!startYear) return years
	for (let y = startYear; y <= endYear; y++) {
		years.push(y)
	}
	return years
})
const monthRulerList = computed(() => {
	if (!timelineStartDate.value || currentGranularity.value !== 1) {
		return []
	}
	const list = []
	for (let monthOffset = 0; monthOffset <= totalTimelineMonths.value; monthOffset += 1) {
		const targetDate = addMonthsToDate(timelineStartDate.value, monthOffset)
		if (!targetDate.year || !targetDate.month) {
			continue
		}
		list.push({
			key: `${targetDate.year}-${targetDate.month}`,
			year: Number(targetDate.year),
			month: Number(targetDate.month),
			monthOffset,
			left: monthOffset * monthUnitWidth.value
		})
	}
	return list
})
const groupedExperiences = computed(() => {
	const groupMap = {}
	filteredLifeExperiences.value.filter(experience => !experience.is_phase_event).forEach(experience => {
		const dateKey = getDateGroupKey(experience.date)
		if (!groupMap[dateKey]) {
			groupMap[dateKey] = { dateKey, experiences: [] }
		}
		groupMap[dateKey].experiences.push(experience)
	})
	return Object.values(groupMap).sort((firstItem, secondItem) => toDateNumber(firstItem.dateKey) - toDateNumber(secondItem.dateKey))
})
// 中心光标最近的事件节点：随滚动实时变化，只放大距离中心最近的那一个
const nearestEventDateKey = computed(() => {
	const groupList = groupedExperiences.value
	if (groupList.length === 0 || monthUnitWidth.value <= 0) {
		return ''
	}
	const centerOffset = Number(timelineScrollLeft.value || 0) / monthUnitWidth.value
	let nearestKey = ''
	let nearestDistance = Number.POSITIVE_INFINITY
	groupList.forEach((group) => {
		const nodeOffset = getExperienceNodeLeft(group.dateKey) / monthUnitWidth.value
		const distance = Math.abs(nodeOffset - centerOffset)
		if (distance < nearestDistance) {
			nearestDistance = distance
			nearestKey = group.dateKey
		}
	})
	return nearestKey
})
const currentAge = computed(() => calculateTimelineAge(
	character.value.birthday, currentLeftYear.value, currentLeftMonth.value, character.value.deathday
))
const currentAgeLabel = computed(() => `${Math.max(currentAge.value, 0)}岁`)

const {
	onTimelineScroll,
	onScrollTouchStart,
	onScrollTouchEnd,
	scrollToTargetYear,
	changeYear,
	onDateChange,
	cleanup: cleanupTimeline
} = useCareerTimelineScroll2({
	instance,
	scrollViewRef,
	queryScrollLeft: () => careerTimelineRef.value?.queryScrollLeft?.(),
	isDragging,
	scrollEndTimer,
	scrollIntoViewId,
	isArrowClicking,
	currentLeftYear,
	currentLeftMonth,
	currentDate,
	nearest5YearScale,
	scrollLeftValue,
	monthUnitWidth,
	blankSpace,
	timelineOuterWidth,
	currentGranularity,
	viewportWidth: timelineViewportWidth,
	CONSTS,
	calculateNearestExperiences,
	getTimelineStartDate: () => timelineStartDate.value,
	getTimelineEndDate: () => timelineEndDate.value,
	getTotalMonthsBetweenDates,
	addMonthsToDate
})

// 程序化滚动（日期选择、箭头切换、定位）时同步滚动位置，保证“最近事件节点”判定一致
watch(scrollLeftValue, (value) => {
	timelineScrollLeft.value = Number(value || 0)
	// 程序化滚动（日期选择、箭头切换、AI 跳转）同样触发分段懒加载
	_maybeLoadAroundScroll(timelineScrollLeft.value)
})

// 当前所选时间（滚动 currentLeftYear / 粒度变化 / 数据加载）变化后重算时间轴阶段条。
// 阶段条只取与当前时间重叠的事件，随滚动切换，保证显示的就是当前发生的阶段事件。
watch(currentTimePhaseExperiences, () => {
	nextTick(() => processPhaseExperiences())
})
// 数据（含分段懒加载 merge 追加）变化后刷新下方事件列表
watch(lifeExperiences, () => {
	nextTick(() => calculateNearestExperiences())
}, { deep: true })

// 根据滚动位置换算出视口年份，触发当前段与前后段懒加载
function _maybeLoadAroundScroll(scrollLeftPx) {
	if (!isSegmentedTimeline.value) {
		return
	}
	const monthWidth = Number(monthUnitWidth.value || 0)
	const startDate = parseDate(timelineStartDate.value || character.value.birthday || '')
	const startYear = Number(startDate.year || 0)
	if (monthWidth <= 0 || !startYear) {
		return
	}
	const scrollMonths = Number(scrollLeftPx || 0) / monthWidth
	const viewportYear = Math.round(startYear + scrollMonths / 12)
	_triggerLazyAroundYear(viewportYear)
}

// 用户拖动时间轴时实时记录滚动位置，供最近节点判定使用
function handleTimelineScroll(event) {
	timelineScrollLeft.value = Number(event?.detail?.scrollLeft || 0)
	onTimelineScroll(event)

	// 分段懒加载：根据当前视口年份预加载前后各一段
	_maybeLoadAroundScroll(timelineScrollLeft.value)
}

function getYearFromDate(dateStr) {
	return parseDate(dateStr).year || 0
}

function getMonthFromDate(dateStr) {
	// 只有年份的事件按 1 月处理，保证时间轴与日历中可见
	return parseDate(dateStr).month || 1
}

function getDateGroupKey(dateStr) {
	const { year, month, day } = parseDate(dateStr)
	const yearText = String(year)
	const monthText = String(month || 1).padStart(2, '0')
	const dayText = String(day || 1).padStart(2, '0')
	// 按月视图按“日”分组，让同月不同日期的事件在月份宽度内按日期分散显示；按年视图仍按月聚合
	if (currentGranularity.value === 1 && day) {
		return `${yearText}-${monthText}-${dayText}`
	}
	return `${yearText}-${monthText}`
}

function getLabelText(label) {
	return getCareerLabelText(label)
}

function getLabelIcon(label) {
	return getCareerLabelIcon(label)
}

function getPhaseColor(phaseExperience) {
	return getCareerPhaseColor(phaseExperience)
}

function getFilterTagStyle(label, isActive = false) {
	const theme = getCareerLabelTheme(label)
	return isActive ? {
		background: theme.softBg,
		borderColor: theme.border
	} : {}
}

function getNodeIconStyle(label) {
	const theme = getCareerLabelTheme(label)
	return {
		// 节点图标框使用不透明底色，避免时间轴横线/其他节点透出
		background: getCareerLabelOpaqueBg(label),
		borderColor: theme.primary,
		boxShadow: `0 4rpx 10rpx ${theme.glow}`
	}
}

function getCompactLabelStyle(label) {
	const theme = getCareerLabelTheme(label)
	return {
		background: theme.softBg,
		border: `1rpx solid ${theme.border}`
	}
}

const profileLabelPalette = [
	{ background: 'rgba(143, 107, 66, 0.16)', color: '#6d4d36', border: 'rgba(143, 107, 66, 0.28)' },
	{ background: 'rgba(74, 108, 140, 0.16)', color: '#35536f', border: 'rgba(74, 108, 140, 0.28)' },
	{ background: 'rgba(132, 84, 118, 0.16)', color: '#6a415f', border: 'rgba(132, 84, 118, 0.28)' },
	{ background: 'rgba(80, 124, 98, 0.16)', color: '#3f6b52', border: 'rgba(80, 124, 98, 0.28)' },
	{ background: 'rgba(168, 96, 60, 0.16)', color: '#8a5133', border: 'rgba(168, 96, 60, 0.28)' },
	{ background: 'rgba(98, 110, 160, 0.16)', color: '#3e4978', border: 'rgba(98, 110, 160, 0.28)' },
	{ background: 'rgba(156, 78, 98, 0.16)', color: '#7a3e50', border: 'rgba(156, 78, 98, 0.28)' },
	{ background: 'rgba(56, 128, 96, 0.16)', color: '#2d684e', border: 'rgba(56, 128, 96, 0.28)' },
]

function getProfileLabelStyle(index = 0) {
	const paletteIndex = index % profileLabelPalette.length
	const palette = profileLabelPalette[paletteIndex]
	return {
		background: palette.background,
		color: palette.color,
		border: `1rpx solid ${palette.border}`,
	}
}

function getVisibilityText(visibility) {
	if (isOrganizationMode.value && String(visibility || '').trim() === 'private') {
		return '仅组织内成员可见'
	}
	return getCareerVisibilityText(visibility)
}

function isActiveYearMark(year) {
	if (!year) {
		return false
	}
	const focusYear = currentGranularity.value === 1 ? currentLeftYear.value : nearest5YearScale.value
	return Number(year) === Number(focusYear)
}

function isActiveMonthMark(monthItem) {
	if (!monthItem || currentGranularity.value !== 1) {
		return false
	}
	return Number(monthItem.year) === Number(currentLeftYear.value) && Number(monthItem.month) === Number(currentLeftMonth.value)
}

function isActiveEventNode(group) {
	if (!group?.dateKey) {
		return false
	}
	return group.dateKey === nearestEventDateKey.value
}

function normalizeVisibilityValue(careerItem = {}) {
	const visibility = String(careerItem.privacy_setting || careerItem.visibility || careerItem.visible_scope || '').trim()
	if (visibility) {
		return visibility
	}
	if (typeof careerItem.make_public === 'boolean') {
		return careerItem.make_public ? 'all' : 'private'
	}
	return 'all'
}

function setFilterLabel(label) {
	activeFilterLabel.value = label
	processPhaseExperiences()
	calculateNearestExperiences()
}

function processPhaseExperiences() {
	if (!character.value.birthday || filteredLifeExperiences.value.length === 0) {
		processedPhaseExperiences.value = []
		return
	}
	// 只排列与当前所选时间重叠的阶段事件；层级上限 3 层：≤3 条全显，>3 条并发时仅显示 3 条
	const phaseExperiences = currentTimePhaseExperiences.value
		.filter(experience => experience.end_date)
		.sort((firstItem, secondItem) => toDateNumber(firstItem.start_date) - toDateNumber(secondItem.start_date))

	const phaseEventHeightPx = CONSTS.PHASE_EVENT_HEIGHT * rpxToPxRatio
	const phaseEventGapPx = CONSTS.PHASE_EVENT_GAP * rpxToPxRatio
	const baseTopPx = CONSTS.PHASE_EVENT_BASE_TOP * rpxToPxRatio
	const timelineStartDateText = String(timelineStartDate.value || '').trim()
	if (!timelineStartDateText) {
		processedPhaseExperiences.value = []
		return
	}
	// 按“最低空闲层”分配阶段条层级：某层内所有已放区间都与新事件不重叠时，才能放进该层；
	// 找不到空闲层且已达层数上限（3）时隐藏该条。≤3 条并发全显，>3 条只显 3 条。
	const phaseLayers = []
	processedPhaseExperiences.value = phaseExperiences.map(experience => {
		const startMonths = getTotalMonthsBetweenDates(timelineStartDateText, experience.start_date)
		const endMonths = getTotalMonthsBetweenDates(timelineStartDateText, experience.end_date)
		const left = startMonths * monthUnitWidth.value
		const width = Math.max((endMonths - startMonths) * monthUnitWidth.value, monthUnitWidth.value)

		let layerIndex = -1
		for (let i = 0; i < phaseLayers.length; i += 1) {
			// 能放进第 i 层 ⟺ 与该层内每个已放区间都不重叠（结束在其开始之前，或开始在其结束之后）
			const canPlaceInLayer = phaseLayers[i].every(interval => endMonths <= interval.startMonths || startMonths >= interval.endMonths)
			if (canPlaceInLayer) {
				layerIndex = i
				break
			}
		}
		if (layerIndex === -1) {
			if (phaseLayers.length >= CONSTS.MAX_PHASE_EVENT_LAYER) {
				return null
			}
			layerIndex = phaseLayers.length
			phaseLayers.push([])
		}
		phaseLayers[layerIndex].push({ startMonths, endMonths })

		return {
			...experience,
			left,
			width,
			top: baseTopPx - (layerIndex * (phaseEventHeightPx + phaseEventGapPx)),
			zIndex: layerIndex + 1,
			label: experience.label || 'record'
		}
	}).filter(Boolean)
}

function getMonthRangeNumber(year, month) {
	const numericYear = Number(year) || 0
	const numericMonth = Number(month) || 1
	return {
		start: numericYear * 10000 + numericMonth * 100 + 1,
		end: numericYear * 10000 + numericMonth * 100 + 31
	}
}

// 一次性设置年月日，兼容公元前年份、0-99 年被 Date 映射到 1900+ 以及跨年月份溢出
function createCalendarDate(year, monthIndex, day) {
	const date = new Date(2000, 0, 1)
	date.setFullYear(Number(year) || 0, monthIndex, day)
	return date
}

function isPhaseEventInMonth(experience, year, month) {
	const phaseStart = toDateNumber(experience.start_date)
	const phaseEnd = toDateNumber(experience.end_date) || phaseStart
	if (!phaseStart) {
		return false
	}
	const range = getMonthRangeNumber(year, month)
	return !(range.end < phaseStart || range.start > phaseEnd)
}

function getYearRangeNumber(year) {
	const numericYear = Number(year) || 0
	return {
		start: numericYear * 10000 + 101,
		end: numericYear * 10000 + 1231
	}
}

function isPhaseEventInYear(experience, year) {
	const phaseStart = toDateNumber(experience.start_date)
	const phaseEnd = toDateNumber(experience.end_date) || phaseStart
	if (!phaseStart) {
		return false
	}
	const range = getYearRangeNumber(year)
	return !(range.end < phaseStart || range.start > phaseEnd)
}

// 阶段事件是否与“当前所选时间”重叠：日历模式按日历月、月视图按当前月、年视图按当前所选年。
// 时间轴阶段条与下方事件列表共用此判定，保证两者显示的阶段事件口径完全一致。
function isPhaseInCurrentTime(experience) {
	if (!experience || !experience.is_phase_event || !experience.start_date) {
		return false
	}
	if (isCalendarMode.value) {
		return isPhaseEventInMonth(experience, calendarYear.value, calendarMonth.value)
	}
	if (currentGranularity.value === 1) {
		return isPhaseEventInMonth(experience, currentLeftYear.value, currentLeftMonth.value)
	}
	return isPhaseEventInYear(experience, nearest5YearScale.value)
}

function isExperienceInCurrentRange(experience) {
	if (experience.is_phase_event) {
		// 阶段事件：时间轴阶段条与下方列表共用同一口径——只显示与当前所选时间重叠的
		return isPhaseInCurrentTime(experience)
	}

	// 点事件
	if (isCalendarMode.value) {
		return getYearFromDate(experience.date) === calendarYear.value && getMonthFromDate(experience.date) === calendarMonth.value
	}
	const experienceYear = getYearFromDate(experience.date)
	const experienceMonth = getMonthFromDate(experience.date)
	if (currentGranularity.value === 1) {
		return experienceYear === currentLeftYear.value && experienceMonth === currentLeftMonth.value
	}
	return experienceYear === nearest5YearScale.value
}

function calculateNearestExperiences() {
	if (filteredLifeExperiences.value.length === 0) {
		nearestExperiences.value = []
		return
	}
	nearestExperiences.value = filteredLifeExperiences.value
		.filter(isExperienceInCurrentRange)
		.sort((firstItem, secondItem) => {
			const firstIsPhase = !!firstItem?.is_phase_event
			const secondIsPhase = !!secondItem?.is_phase_event
			if (firstIsPhase !== secondIsPhase) {
				return firstIsPhase ? 1 : -1
			}
			const firstStart = firstItem?.start_date || firstItem?.date || ''
			const secondStart = secondItem?.start_date || secondItem?.date || ''
			return toDateNumber(firstStart) - toDateNumber(secondStart)
		})
}

function getYearRulerLeft(year) {
	if (!timelineStartDate.value || !year) {
		return 0
	}
	const start = parseDate(timelineStartDate.value)
	if (!start.year) return 0
	const startYear = Number(start.year)
	const startMonth = Number(start.month || 1)
	const targetYear = Number(year)
	const monthOffset = (targetYear - startYear) * 12 + (1 - startMonth)
	if (monthOffset < 0 || monthOffset > totalTimelineMonths.value) return 0
	return monthOffset * monthUnitWidth.value
}

function getExperienceNodeLeft(dateKey) {
	if (!timelineStartDate.value || !dateKey) {
		return 0
	}
	const { year: yearNumber, month: monthNumber, day } = parseDate(dateKey)
	const monthOffset = getTotalMonthsBetweenDates(timelineStartDate.value, `${yearNumber}-${String(monthNumber || 1).padStart(2, '0')}-01`)
	if (!day) {
		return monthOffset * monthUnitWidth.value
	}
	// 同一月内按日期在月份宽度内偏移，避免所有事件都堆在月份起点
	const daysInMonth = createCalendarDate(yearNumber, monthNumber || 1, 0).getDate()
	const dayRatio = daysInMonth > 1 ? (day - 1) / daysInMonth : 0
	return (monthOffset + dayRatio) * monthUnitWidth.value
}

function getExperienceDateDesc(experience) {
	if (!experience) {
		return '暂无日期信息'
	}
	if (experience.is_phase_event) {
		return `${formatCareerDate(experience.start_date)} - ${formatCareerDate(experience.end_date)}`
	}
	return formatCareerDate(experience.date)
}

async function previewCharacterAvatar() {
	const avatarUrl = character.value.avatar_url || defaultAvatar
	await previewCachedImageUrls({ current: avatarUrl, urls: [avatarUrl] })
}

function closeSharePopup() {
	sharePopupVisible.value = false
}

// 分享归属 uid：组织维度用组织 ID，个人维度用用户 uid
const shareTargetUid = computed(() => isOrganizationMode.value ? targetOrgId.value : targetUid.value)
const shareOrgQuery = computed(() => isOrganizationMode.value
	? `&type=organization&org_id=${encodeURIComponent(targetOrgId.value)}`
	: '')

async function loadShareList() {
	shareListLoading.value = true
	try {
		const res = await httpRequest('/get_share_list', { target_uid: shareTargetUid.value }, { method: 'POST', needToken: true, showErrorToast: false })
		if (res?.code === 200) {
			shareList.value = res?.data?.share_list || []
		}
	} catch (error) {
		shareList.value = []
	}
	shareListLoading.value = false
}

function getClientPlatform() {
	// #ifdef MP-WEIXIN
	return 'mp-weixin'
	// #endif
	// #ifdef MP-TOUTIAO
	return 'mp-toutiao'
	// #endif
	return 'mp-weixin'
}

async function viewShareDetail(item) {
	shareDetailItem.value = item
	shareDetailVisible.value = true
	shareDetailQrcode.value = ''
	shareDetailH5Qrcode.value = ''
	shareDetailError.value = ''
	shareDetailLoading.value = true
	try {
		const res = await httpRequest('/get_share_qrcode', { share_id: item.share_id, client_platform: getClientPlatform() }, { method: 'POST', needToken: true, showErrorToast: false })
		if (res?.code === 200) {
			shareDetailQrcode.value = String(res?.data?.qrcode_base64 || '').trim()
			shareDetailH5Qrcode.value = String(res?.data?.h5_qrcode_base64 || '').trim()
			if (!shareDetailQrcode.value && !shareDetailH5Qrcode.value) {
				shareDetailError.value = '二维码生成失败，请稍后重试'
			} else if (!shareDetailQrcode.value || !shareDetailH5Qrcode.value) {
				shareDetailError.value = '部分二维码生成失败，请稍后重试'
			}
		} else {
			shareDetailError.value = res?.message || '二维码生成失败，请稍后重试'
		}
	} catch (error) {
		shareDetailError.value = '网络错误，请稍后重试'
	} finally {
		shareDetailLoading.value = false
	}
}

function previewShare() {
	const item = shareDetailItem.value
	if (!item?.share_id) return
	shareDetailVisible.value = false
	uni.navigateTo({ url: `/pages/career/shareView?share_id=${item.share_id}` })
}

function editShare(shareId) {
	sharePopupVisible.value = false
	uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${shareTargetUid.value}&share_id=${shareId}${shareOrgQuery.value}` })
}

async function deleteShareItem(shareId) {
	const ok = await new Promise(resolve => uni.showModal({
		title: '确认删除',
		content: '删除后将移除这条生涯分享，已分享出去的链接也会失效。',
		success: res => resolve(res.confirm)
	}))
	if (!ok) return
	try {
		await httpRequest('/delete_share', { share_id: shareId }, { method: 'POST', needToken: true })
		uni.showToast({ title: '删除成功', icon: 'success' })
		loadShareList()
	} catch (error) {}
}

function showDefaultShareTip() {
	uni.showModal({
		title: '默认分享',
		content: '开启后，陌生人或好友通过搜索找到该用户时，可以查看这条分享里的生涯事件。',
		showCancel: false,
		confirmText: '知道了',
	})
}

async function toggleDefaultShare(item = {}) {
	const shareId = String(item.share_id || '').trim()
	if (!shareId) return
	const nextIsDefault = !item.is_default
	try {
		const res = await httpRequest('/set_default_share', {
			share_id: shareId,
			is_default: nextIsDefault,
		}, { method: 'POST', needToken: true, showErrorToast: false })
		if (res?.code !== 200) {
			uni.showToast({ title: res?.message || '设置失败', icon: 'none' })
			return
		}
		uni.showToast({ title: nextIsDefault ? '已设为默认分享' : '已取消默认分享', icon: 'success' })
		await loadShareList()
	} catch (error) {
		uni.showToast({ title: '设置失败', icon: 'none' })
	}
}

function goToShareCreate() {
	uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${shareTargetUid.value}${shareOrgQuery.value}` })
}

function openSharePopup() {
	sharePopupVisible.value = true
	sharePopupTab.value = 0
	loadShareList()
}

function openHomepagePopup() {
	if (!targetUid.value) {
		uni.showToast({ title: '当前无可用用户', icon: 'none' })
		return
	}
	homepagePopupVisible.value = true
}

function goHomepageCreate() {
	homepagePopupVisible.value = false
	uni.navigateTo({ url: `/pages/discover/mySpace/create?of_uid=${encodeURIComponent(targetUid.value)}` })
}

// 跳转事件页时保留归属及族谱/组织访问入口，供事件与互动接口复用同一套权限链
const targetQuery = computed(() => {
	if (targetType.value === 'organization') {
		return `org_id=${encodeURIComponent(targetOrgId.value)}&type=organization`
	}
	const query = [`uid=${encodeURIComponent(targetUid.value)}`]
	if (careerEntry.value) query.push(`entry=${encodeURIComponent(careerEntry.value)}`)
	if (careerEntryOrgId.value) query.push(`org_id=${encodeURIComponent(careerEntryOrgId.value)}`)
	return query.join('&')
})

// 事件变更广播负载：组织维度附带 org_id 与 of_type，供生涯页按组织刷新
function buildEventChangePayload(eventIdVal = '') {
	if (isOrganizationMode.value) {
		return { target_uid: targetOrgId.value, uid: targetOrgId.value, org_id: targetOrgId.value, of_type: 'organization', event_id: eventIdVal }
	}
	return { target_uid: targetUid.value, uid: targetUid.value, event_id: eventIdVal }
}

function handleAddEvent() {
	if (isExperienceMode.value || !currentMyUid.value) {
		goToLoginFromExperience()
		return
	}
	if (isBirthdayMissingForEdit.value) {
		uni.showToast({ title: '请先设置生日后再编辑生涯经历', icon: 'none' })
		return
	}
	const baseQuery = `birthday=${character.value.birthday}&deathday=${character.value.deathday}&selectedDate=${currentDate.value}`
	uni.navigateTo({
		url: `/pages/career/sub/eventEdit?${baseQuery}&${targetQuery.value}`
	})
}

function openExperienceDetail(experience) {
	const safeExperience = experience || {}
	uni.setStorageSync('careerCurrentEventData', safeExperience)
	uni.navigateTo({
		url: `/pages/career/sub/eventDetail?event_id=${safeExperience.id || safeExperience.event_id || ''}&${targetQuery.value}`
	})
}

function goToLoginFromExperience() {
	uni.reLaunch({ url: loginPagePath })
}

function applyAiNavigateParams() {
	try {
		const params = uni.getStorageSync('aiCareerNavigateParams')
		if (!params || typeof params !== 'object') return
		uni.removeStorageSync('aiCareerNavigateParams')

		const targetYear = parseInt(params.targetYear, 10)
		const targetMonth = parseInt(params.targetMonth, 10)
		const viewMode = String(params.viewMode || '').trim()
		const eventTag = String(params.eventTag || '').trim()

		const validYear = Number.isInteger(targetYear) && targetYear > 1900 && targetYear < 2200
		const validMonth = Number.isInteger(targetMonth) && targetMonth >= 1 && targetMonth <= 12

		const validEventTags = ['record', 'birthday', 'happy', 'family', 'friend', 'party', 'festival', 'work', 'study', 'growth', 'achievement', 'challenge', 'idea', 'memorial', 'summary', 'travel', 'scenery', 'food', 'memory', 'sad']
		const validEventTag = validEventTags.includes(eventTag)
		if (validEventTag) {
			setFilterLabel(eventTag)
		}

		if (viewMode === 'calendar') {
			if (validYear) {
				calendarYear.value = targetYear
			}
			if (validMonth) {
				calendarMonth.value = targetMonth
			}
			if (!isCalendarMode.value) {
				toggleCalendarMode()
			}
			if (validYear) {
				currentLeftYear.value = targetYear
				if (validMonth) {
					currentLeftMonth.value = targetMonth
					currentDate.value = `${targetYear}-${String(targetMonth).padStart(2, '0')}-01`
				}
			}
			calculateNearestExperiences()
			return
		}

		if (viewMode === 'month' || viewMode === 'year') {
			const targetIndex = viewMode === 'month' ? 1 : 0
			if (granularityIndex.value !== targetIndex) {
				granularityIndex.value = targetIndex
			}
		}

		if (isCalendarMode.value) {
			toggleCalendarMode()
		}

		if (validYear) {
			const month = validMonth ? targetMonth : 1
			currentLeftYear.value = targetYear
			currentLeftMonth.value = month
			currentDate.value = `${targetYear}-${String(month).padStart(2, '0')}-01`
			nextTick(() => {
				scrollToTargetYear(targetYear, month)
				calculateNearestExperiences()
			})
		} else if (validEventTag) {
			nextTick(() => {
				calculateNearestExperiences()
			})
		}
	} catch (e) {
		console.error('[career] 应用AI跳转参数失败', e)
	}
}

function openPrivacyActionSheet(eventId, currentVisibility) {
	if (!isCurrentUserManager.value) return
	privacyEventId.value = eventId
	pendingPrivacySetting.value = currentVisibility
	uni.showActionSheet({
		itemList: isOrganizationMode.value
			? ['所有人可见', '仅组织内成员可见', '指定人可见']
			: ['所有人可见', '仅自己可见', '指定人可见'],
		success(res) {
			if (res.tapIndex === 0) changePrivacySetting('all')
			else if (res.tapIndex === 1) changePrivacySetting('private')
			else if (res.tapIndex === 2) openPrivacyUserPicker()
		}
	})
}

async function changePrivacySetting(nextSetting) {
	const eventIdVal = privacyEventId.value
	if (!eventIdVal) return
	const designatedUids = nextSetting === 'selected' ? privacyDesignatedUids.value : []
	const response = await httpRequest('/edit_career_event_privacy_setting', {
		event_id: eventIdVal,
		privacy_setting: nextSetting,
		designated_uid: designatedUids
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '设置失败', icon: 'none' })
		return
	}
	uni.showToast({ title: '可见范围已更新', icon: 'success' })
	uni.$emit('career-event-updated', buildEventChangePayload(eventIdVal))
}

function openPrivacyUserPicker() {
	privacyPickerVisible.value = true
}

async function handleConfirmPrivacyUsers(uidList) {
	const nextUidList = (Array.isArray(uidList) ? uidList : [])
		.map(item => String(item || '').trim())
		.filter(uid => uid && uid.startsWith('1'))
	if (!nextUidList.length) {
		uni.showToast({ title: '请至少选择一位用户', icon: 'none' })
		return
	}
	privacyDesignatedUids.value = nextUidList
	await changePrivacySetting('selected')
}

function buildFallbackBirthday() {
	const eventStartDates = lifeExperiences.value.map(item => item.start_date).filter(Boolean).sort()
	return eventStartDates[0] || getCurrentDateStr()
}

function syncRawCharacterFromUserCache() {
	if (!targetUid.value) {
		return false
	}
	const cachedUserinfo = getCachedUser(targetUid.value)
	if (!cachedUserinfo?.uid) {
		return false
	}
	const hasBirthdayField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'birthday')
	const hasDeathdayField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'deathday')
	const hasBioField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'bio')
	const hasNicknameField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'nickname')
	const hasAvatarField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'avatar')
	const hasAvatarUrlField = Object.prototype.hasOwnProperty.call(cachedUserinfo, 'avatar_url')
		rawCharacter.value = {
		...rawCharacter.value,
		username: hasNicknameField ? String(cachedUserinfo.nickname || '').trim() || rawCharacter.value.username || '未命名档案' : (cachedUserinfo.username || rawCharacter.value.username || '未命名档案'),
		avatar_url: cachedUserinfo.avatar_display_url || (hasAvatarField ? String(cachedUserinfo.avatar || '').trim() : '') || (hasAvatarUrlField ? String(cachedUserinfo.avatar_url || '').trim() : '') || rawCharacter.value.avatar_url || defaultAvatar,
		introduction: hasBioField ? String(cachedUserinfo.bio || '').trim() : (cachedUserinfo.introduction || ''),
		labels: Array.isArray(cachedUserinfo.label) ? cachedUserinfo.label.map(item => String(item || '').trim()).filter(Boolean) : [],
			birthday: hasBirthdayField ? String(cachedUserinfo.birthday || '').trim() : String(rawCharacter.value.birthday || '').trim(),
			deathday: hasDeathdayField ? String(cachedUserinfo.deathday || '').trim() : String(rawCharacter.value.deathday || '').trim()
		}
		return true
}

function initCharacterInfo() {
	const preservedLeftYear = currentLeftYear.value
	const preservedLeftMonth = currentLeftMonth.value
	const preservedCurrentDate = currentDate.value
	const preservedNearest5YearScale = nearest5YearScale.value
	const preservedScrollLeftValue = scrollLeftValue.value
	const birthday = rawCharacter.value.birthday || buildFallbackBirthday()
	const originalDeathday = rawCharacter.value.deathday || ''
	const username = rawCharacter.value.username || '未命名档案'
	const avatarUrl = rawCharacter.value.avatar_url || defaultAvatar
	targetNickname.value = username
	const introduction = rawCharacter.value.introduction || ''
	const labels = Array.isArray(rawCharacter.value.labels) ? rawCharacter.value.labels : []

	character.value = {
		username,
		avatar_url: avatarUrl,
		introduction,
		labels,
		birthday,
		deathday: originalDeathday,
		isDead: false,
		age: 0,
		birthYear: 0,
		birthMonth: 0,
		deathYear: 0,
		deathMonth: 0,
		endYear: 0,
		endMonth: 0,
		entity_type: String(rawCharacter.value.entity_type || ''),
		org_id: String(rawCharacter.value.org_id || ''),
	}

	const birthDate = parseDate(birthday)
	character.value.birthYear = birthDate.year
	character.value.birthMonth = birthDate.month || 1

	if (originalDeathday) {
		character.value.isDead = true
		character.value.age = calculateAge(birthday, originalDeathday)
		const deathDate = parseDate(originalDeathday)
		character.value.deathYear = deathDate.year
		character.value.deathMonth = deathDate.month || 1
		const computedEndDate = addMonthsToDate(originalDeathday, 1)
		character.value.endYear = computedEndDate.year
		character.value.endMonth = computedEndDate.month
	} else {
		const today = getCurrentDateStr()
		const currentAgeValue = calculateAge(birthday, today)
		const isOrganization = character.value.entity_type === 'organization'
		if (currentAgeValue <= CONSTS.MAX_AGE || isOrganization) {
			character.value.isDead = false
			character.value.age = currentAgeValue
			character.value.deathday = today
			const deathDate = parseDate(today)
			character.value.deathYear = deathDate.year
			character.value.deathMonth = deathDate.month || 1
			const computedEndDate = addMonthsToDate(today, 1)
			character.value.endYear = computedEndDate.year
			character.value.endMonth = computedEndDate.month
		} else {
			character.value.isDead = true
			character.value.age = CONSTS.MAX_AGE
			const autoDeathDay = addYearsToDate(birthday, CONSTS.MAX_AGE)
			character.value.deathday = autoDeathDay
			const deathDate = parseDate(autoDeathDay)
			character.value.deathYear = deathDate.year
			character.value.deathMonth = deathDate.month || 1
			const computedEndDate = addMonthsToDate(autoDeathDay, 1)
			character.value.endYear = computedEndDate.year
			character.value.endMonth = computedEndDate.month
		}
	}

	startDate.value = character.value.birthday
	endDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`

	// 时间轴跨度过大：锁粒度为 5年/屏幕宽度，禁用切换到按年；同时启用分段懒加载
	const spanYears = Math.abs(Number(character.value.endYear || 0) - Number(character.value.birthYear || 0))
	timelineLockGranularity.value = spanYears > MAX_SPAN_FOR_FULL_GRANULARITY
	isSegmentedTimeline.value = timelineLockGranularity.value
	if (timelineLockGranularity.value) {
		granularityIndex.value = 0
	}

	const preservedYearNumber = Number(preservedLeftYear)
	const hasPreservedPosition = Number.isFinite(preservedYearNumber) && preservedYearNumber !== 0 && Number(preservedLeftMonth) > 0
	if (hasPreservedPosition) {
		currentLeftYear.value = preservedLeftYear
		currentLeftMonth.value = preservedLeftMonth
		currentDate.value = preservedCurrentDate || `${preservedLeftYear}-${String(preservedLeftMonth).padStart(2, '0')}-01`
		nearest5YearScale.value = preservedNearest5YearScale || preservedLeftYear
		scrollLeftValue.value = preservedScrollLeftValue
	} else if (isSegmentedTimeline.value) {
		// 超长时间轴的分段模式：首屏定位在出生/成立年，先展示最早的历史
		currentLeftYear.value = character.value.birthYear
		currentLeftMonth.value = character.value.birthMonth || 1
		currentDate.value = `${character.value.birthYear}-${String(character.value.birthMonth || 1).padStart(2, '0')}-01`
		nearest5YearScale.value = character.value.birthYear
		scrollLeftValue.value = 0
	} else {
		// endYear / endMonth 是标尺右侧留白。首屏选中今天或生涯结束所在的月份。
		currentLeftYear.value = character.value.deathYear
		currentLeftMonth.value = character.value.deathMonth
		currentDate.value = `${character.value.deathYear}-${String(character.value.deathMonth).padStart(2, '0')}-01`
		nearest5YearScale.value = character.value.deathYear
		scrollLeftValue.value = 0
	}
	processPhaseExperiences()
	calculateNearestExperiences()
}

function formatCareerExperience(eventData, careerData = {}) {
	const startDateValue = eventData.start_date || eventData.date || ''
	const endDateValue = eventData.end_date || startDateValue
	const isStageEvent = !!(eventData.is_Stage ?? eventData.is_phase_event)
	const eventLabel = String(eventData.event_tag || eventData.label || 'record').trim() || 'record'
	return {
		id: eventData.event_id,
		date: startDateValue,
		start_date: startDateValue,
		end_date: endDateValue,
		is_phase_event: isStageEvent,
		label: eventLabel,
		title: eventData.title || '无标题',
		content: eventData.content || '',
		visibility: normalizeVisibilityValue(careerData),
		fullEventData: eventData
	}
}

async function initTimeline() {
	const preservedLeftYear = currentLeftYear.value
	const preservedLeftMonth = currentLeftMonth.value
	initCharacterInfo()
	await nextTick()
	await syncTimelineViewportWidth()
	if ((preservedLeftYear && preservedLeftMonth) || currentLeftYear.value) {
		await scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
	}
	calculateNearestExperiences()
}

// 时间轴可视宽度必须以真实容器宽度为准：
// H5 桌面端 uni-page-body 被限宽 960px，用窗口宽度推算会偏大，
// 导致中心点错位、按年跳转和拖动反算月份全部偏移。
async function syncTimelineViewportWidth() {
	const measuredWidth = Number((await careerTimelineRef.value?.queryScrollViewWidth?.()) || 0)
	timelineViewportWidth.value = measuredWidth > 0 ? measuredWidth : defaultTimelineViewportWidth
}

// 窗口尺寸变化后重新测量并按新宽度重新对齐当前月份
let timelineResizeTimer = null
function handleTimelineViewportResize() {
	clearTimeout(timelineResizeTimer)
	timelineResizeTimer = setTimeout(async () => {
		await syncTimelineViewportWidth()
		if (currentLeftYear.value && currentLeftMonth.value) {
			await scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
		}
	}, 150)
}
uni.onWindowResize(handleTimelineViewportResize)

// 首次加载时 loading 结束时时间轴才真正渲染（v-else 分支），
// 在此之前测量会得到 0 并回退到窗口宽度估算值，所以必须等 loading 结束再测一次。
watch(loading, async (val) => {
	if (val) return
	await nextTick()
	await syncTimelineViewportWidth()
	if (currentLeftYear.value && currentLeftMonth.value) {
		await scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
	}
})

function toggleCalendarMode() {
	if (!isCalendarMode.value) {
		calendarYear.value = currentLeftYear.value || new Date().getFullYear()
		calendarMonth.value = currentLeftMonth.value || (new Date().getMonth() + 1)
	}
	isCalendarMode.value = !isCalendarMode.value
	calculateNearestExperiences()
}

function changeCalendarMonth(step) {
	const { year, month } = addHistoryMonths(`${calendarYear.value}-${calendarMonth.value}-01`, step)
	if (!year || Math.abs(year) > 9999) return
	calendarYear.value = year
	calendarMonth.value = month
	currentLeftYear.value = year
	currentLeftMonth.value = month
	currentDate.value = `${year}-${String(month).padStart(2, '0')}-01`
	calculateNearestExperiences()
}

function getEventDotColor(label) {
	return getCareerLabelTheme(label).primary
}

function switchGranularity(index) {
	if (!isCalendarMode.value && granularityIndex.value === index) {
		return
	}
	if (timelineLockGranularity.value && index === 1) {
		uni.showToast({ title: '时间轴跨度过大，已锁定粗粒度显示', icon: 'none' })
		return
	}
	isCalendarMode.value = false
	granularityIndex.value = index
	nextTick(() => {
		processPhaseExperiences()
		scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
		calculateNearestExperiences()
	})
}

async function initializeCareerPage(options = {}) {
	if (isInitializing.value) {
		return
	}
	isInitializing.value = true
	try {
		loadOptions.value = options || {}
		await resolveTargetInfo(loadOptions.value)
		pageReady.value = true

		lazyLoadedSegments.clear()
		lazyLoadingSegments.clear()
		lazyLastSegKey.value = ''
		isSegmentedTimeline.value = false

		// loadCareerPage 内部完成：加载角色数据 → 跨度过大时只取首个 100 年段 → 执行 afterLoad（构建时间轴与头像）
		const pageResult = await loadCareerPage({
			autoSegment: true,
			segmentSize: SEGMENT_SIZE_YEARS,
			segmentThreshold: MAX_SPAN_FOR_FULL_GRANULARITY
		})
		isSegmentedTimeline.value = !!pageResult?.segmented
		if (pageResult?.segmented && pageResult.yearStart) {
			lazyLoadedSegments.add(_segmentKey(Number(pageResult.yearStart)))
			// 首屏只加载了当前段，预取相邻分段，拖动时更顺滑
			_triggerLazyAroundYear(Number(currentLeftYear.value || pageResult.anchorYear || 0))
		}
	} catch (err) {
		console.error('initializeCareerPage error:', err)
		loadError.value = '加载失败，请重试'
		loading.value = false
	} finally {
		isInitializing.value = false
	}
}

function _segmentBounds(year) {
	const start = Math.floor(Number(year || 0) / SEGMENT_SIZE_YEARS) * SEGMENT_SIZE_YEARS
	return { start, end: start + SEGMENT_SIZE_YEARS - 1 }
}

function _segmentKey(year) {
	const b = _segmentBounds(year)
	return `${b.start}__${b.end}`
}

function _yearToBackendStr(year) {
	const n = Number(year)
	if (!Number.isFinite(n)) return '1'
	return String(n)
}

// 分段懒加载：请求某年份所在的段（merge=true，追加到现有 lifeExperiences）
async function _loadSegmentByYear(year) {
	if (!isSegmentedTimeline.value) return
	const key = _segmentKey(year)
	if (lazyLoadedSegments.has(key) || lazyLoadingSegments.has(key)) return
	lazyLoadingSegments.add(key)
	const seg = _segmentBounds(year)
	const yearStart = _yearToBackendStr(seg.start)
	const yearEnd = _yearToBackendStr(seg.end)
	try {
		const result = await loadCareerList({ yearStart, yearEnd, merge: true })
		if (result?.success) {
			lazyLoadedSegments.add(key)
		}
	} catch (err) {
		console.error('lazy segment load error:', key, err)
	} finally {
		lazyLoadingSegments.delete(key)
	}
}

// 触发当前视口年及前后各一段的懒加载（节流版）
let _lazyScrollTimer = null
function _triggerLazyAroundYear(year) {
	if (!year) return
	const nowKey = _segmentKey(year)
	if (nowKey === lazyLastSegKey.value) return
	lazyLastSegKey.value = nowKey
	if (_lazyScrollTimer) clearTimeout(_lazyScrollTimer)
	_lazyScrollTimer = setTimeout(() => {
		const seg = _segmentBounds(year)
		_loadSegmentByYear(seg.start - SEGMENT_SIZE_YEARS)
		_loadSegmentByYear(year)
		_loadSegmentByYear(seg.start + SEGMENT_SIZE_YEARS)
	}, 200)
}

onLoad(async options => {
	const safeOptions = { ...(options || {}) }
	careerEntry.value = String(safeOptions.entry || '').trim().toLowerCase()
	careerEntryOrgId.value = String(safeOptions.org_id || '').trim()
	registerCareerEventListeners()
	await initializeCareerPage(safeOptions)
})

onShow(async () => {
	if (!pageReady.value || isInitializing.value) {
		return
	}

	const hasAiParams = !!uni.getStorageSync('aiCareerNavigateParams')
	if (hasAiParams) {
		applyAiNavigateParams()
		return
	}

	const previousMyUid = String(currentMyUid.value || '').trim()
	const latestMyUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (latestMyUid !== previousMyUid) {
		await initializeCareerPage(loadOptions.value)
		return
	}
	if (!syncRawCharacterFromUserCache()) {
		return
	}
	const preservedLeftYear = currentLeftYear.value
	const preservedLeftMonth = currentLeftMonth.value
	const preservedCurrentDate = currentDate.value
	const preservedNearest5YearScale = nearest5YearScale.value
	const preservedScrollLeftValue = scrollLeftValue.value
	initCharacterInfo()
	currentLeftYear.value = preservedLeftYear
	currentLeftMonth.value = preservedLeftMonth
	currentDate.value = preservedCurrentDate
	nearest5YearScale.value = preservedNearest5YearScale
	scrollLeftValue.value = preservedScrollLeftValue
	await nextTick()
	await syncTimelineViewportWidth()
	if (preservedLeftYear && preservedLeftMonth) {
		await scrollToTargetYear(preservedLeftYear, preservedLeftMonth)
	}
	processPhaseExperiences()
	calculateNearestExperiences()
})

onPullDownRefresh(async () => {
	try {
		await initializeCareerPage(loadOptions.value)
	} finally {
		uni.stopPullDownRefresh()
	}
})

onUnload(() => {
	unregisterCareerEventListeners()
	cleanupTimeline()
	clearTimeout(timelineResizeTimer)
	uni.offWindowResize(handleTimelineViewportResize)
	uni.$off('ai-scroll-to-date', handleAiScrollToDate)
})
</script>

<style scoped>
.life-container {
	width: 100%;
	min-height: 100vh;
	background:
		radial-gradient(120% 68% at 50% -8%, #fffdf8 0%, rgba(255, 253, 248, 0) 58%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, var(--vus-bg-deep) 100%);
	position: relative;
}

.page-scroll {
	height: 100vh;
}

.life-inner-wrapper {
	padding: 24rpx 20rpx 160rpx;
	box-sizing: border-box;
}

.ai-hint-bar {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 16rpx 24rpx;
	margin-bottom: 22rpx;
	border-radius: 18rpx;
	background: linear-gradient(135deg, #f5e6d3 0%, #e8d5b8 100%);
	border: 1rpx solid rgba(138, 109, 59, 0.2);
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

.nearest-event-box {
	padding: 22rpx;
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	border-radius: 22rpx;
	box-shadow: var(--vus-shadow-base);
}

.box-title {
	display: block;
	font-size: 28rpx;
	margin-bottom: 16rpx;
	color: var(--vus-primary-dark);
}

.event-list {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.event-group-divider {
	position: relative;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 10rpx 0 4rpx;
}

.event-group-divider::before {
	content: '';
	position: absolute;
	left: 0;
	right: 0;
	top: 50%;
	height: 1rpx;
	background: linear-gradient(90deg, rgba(138, 109, 59, 0), rgba(138, 109, 59, 0.32), rgba(138, 109, 59, 0));
}

.event-group-divider-text {
	position: relative;
	padding: 0 18rpx;
	font-size: 22rpx;
	color: var(--vus-primary);
	background: rgba(255, 251, 244, 0.96);
}

.event-item {
	padding: 22rpx;
	border-radius: 18rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, var(--vus-bg-panel) 100%);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
}

.event-top-row,
.event-label-row,
.detail-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.event-label-row {
	justify-content: flex-start;
}

.event-label-row.compact {
	padding: 6rpx 12rpx;
	border-radius: 999rpx;
	background: #f3eadc;
	flex-shrink: 0;
}

.event-title-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex: 1;
	min-width: 0;
	flex-wrap: wrap;
}

.event-label-icon {
	width: 28rpx;
	height: 28rpx;
}

.event-label-name {
	font-size: 22rpx;
	color: var(--vus-text-muted);
}

.event-title {
	font-size: 30rpx;
	color: var(--vus-primary-dark);
	display: block;
	margin-top: 0;
	line-height: 1.5;
}

.detail-title {
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.event-visibility.small {
	font-size: 20rpx;
	padding: 6rpx 10rpx;
	border-radius: 999rpx;
	background: #f6efe4;
	line-height: 1.2;
	flex-shrink: 0;
	color: var(--vus-text-muted);
}

.event-visibility.visibility-clickable {
	background: rgba(138, 109, 59, 0.1);
	color: var(--vus-primary);
}

.event-date,
.detail-date,
.detail-visibility,
.detail-content {
	display: block;
	margin-top: 10rpx;
	font-size: 24rpx;
	color: var(--vus-text-muted);
}

.detail-date,
.detail-visibility,
.detail-content {
	line-height: 1.7;
}

.event-content {
	display: -webkit-box;
	-webkit-box-orient: vertical;
	-webkit-line-clamp: 4;
	font-size: 26rpx;
	max-height: 6.8em;
	overflow: hidden;
	color: var(--vus-text-muted);
}

.event-content-wrap {
	position: relative;
	margin-top: 10rpx;
}


.event-interaction-counts {
	display: flex;
	align-items: center;
	gap: 24rpx;
	margin-top: 14rpx;
}

.event-count-item {
	font-size: 22rpx;
	color: #9c8879;
}

.empty-event-tip {
	min-height: 100rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 32rpx 24rpx;
	font-size: 26rpx;
	color: #766252;
	line-height: 1.7;
	background: linear-gradient(180deg, rgba(250, 244, 233, 0.98) 0%, rgba(241, 231, 214, 0.94) 100%);
	border: 1rpx dashed rgba(138, 109, 59, 0.18);
	border-radius: 18rpx;
}

.calendar-container {
	padding: 16rpx 8rpx;
	background: rgba(255, 251, 244, 0.96);
	border-radius: 18rpx;
	margin-bottom: 22rpx;
}

.calendar-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 10rpx 12rpx 16rpx;
}

.calendar-nav {
	width: 56rpx;
	height: 56rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: #f5ecde;
}

.calendar-title {
	font-size: 30rpx;
	color: var(--vus-primary-dark);
}

.calendar-weekday-row {
	display: flex;
	padding: 0 4rpx 8rpx;
}

.calendar-weekday {
	flex: 1;
	font-size: 22rpx;
	color: var(--vus-text-secondary);
}

.calendar-grid {
	display: flex;
	flex-wrap: wrap;
}

.calendar-day-cell {
	width: calc(100% / 7);
	min-height: 80rpx;
	padding: 4rpx 2rpx 6rpx;
	box-sizing: border-box;
	border: 1rpx solid rgba(138, 109, 59, 0.06);
	display: flex;
	flex-direction: column;
	align-items: center;
	position: relative;
}

.calendar-day-cell.other-month {
	opacity: 0.3;
}

.calendar-day-cell.is-today {
	background: rgba(138, 109, 59, 0.06);
}

.calendar-day-num {
	font-size: 22rpx;
	color: var(--vus-primary-dark);
	margin-bottom: 4rpx;
}

.calendar-day-num.today-badge {
	background: var(--vus-primary);
	color: #fff;
	width: 36rpx;
	height: 36rpx;
	line-height: 36rpx;
	border-radius: 50%;
	font-size: 20rpx;
}

.calendar-day-events {
	display: flex;
	flex-wrap: wrap;
	justify-content: center;
	gap: 2rpx;
}

.calendar-event-dot {
	width: 42rpx;
	height: 42rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 5rpx;
}

.calendar-event-icon {
	width: 100%;
	height: 100%;
}

.calendar-phase-bars {
	position: absolute;
	bottom: 1rpx;
	left: 0;
	right: 0;
	display: flex;
	flex-direction: column;
	gap: 1rpx;
	padding: 0 4rpx;
	box-sizing: border-box;
}

.calendar-phase-bar {
	height: 3rpx;
	width: 100%;
	border-radius: 2rpx;
	opacity: 0.7;
}

.floating-btns {
	position: fixed;
	right: 40rpx;
	bottom: 36rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: flex-end;
	height: 120rpx;
	z-index: 20;
	padding-bottom: env(safe-area-inset-bottom);
}

.fab-item {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
}

.fab-label {
	font-size: 20rpx;
	color: var(--vus-primary);
	line-height: 1;
}

.add-career-btn {
	width: 100rpx;
	height: 100rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: #ffffff;
	box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.14);
}

.share-popup-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 50;
}

.share-popup-dialog {
	width: 100%;
	max-height: 70vh;
	background: var(--vus-bg-card);
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx 24rpx calc(28rpx + env(safe-area-inset-bottom));
	display: flex;
	flex-direction: column;
}

.share-popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 20rpx;
}

.share-popup-title {
	font-size: 32rpx;
	color: var(--vus-primary-dark);
}

.share-popup-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 40rpx;
	color: var(--vus-text-secondary);
}

.share-popup-tabs {
	display: flex;
	margin-bottom: 20rpx;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
	padding: 6rpx;
}

.share-popup-tab {
	flex: 1;
	padding: 14rpx;
	font-size: 24rpx;
	color: var(--vus-text-muted);
	border-radius: 999rpx;
}

.share-popup-tab.active {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
}

.share-list-container {
	flex: 1;
	overflow-y: auto;
	min-height: 200rpx;
}

.share-list-status {
	padding: 60rpx 0;
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}

.share-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.share-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
	padding: 20rpx;
	background: var(--vus-bg-page);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
}

.share-card-title-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
	min-width: 0;
}

.share-default-badge {
	flex-shrink: 0;
	font-size: 20rpx;
	line-height: 1;
	padding: 6rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.12);
	color: var(--vus-primary-dark);
}

.share-card-actions-row {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.share-card-actions-row--default {
	gap: 10rpx;
}

.share-default-toggle {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.share-default-toggle-text {
	font-size: 20rpx;
	color: var(--vus-text-secondary);
}

.share-default-toggle.active .share-default-toggle-text {
	color: var(--vus-primary-dark);
	font-weight: 600;
}

.share-default-switch {
	flex-shrink: 0;
	width: 60rpx;
	height: 34rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.16);
	position: relative;
	transition: background 0.18s ease;
}

.share-default-switch.active {
	background: var(--vus-primary);
}

.share-default-dot {
	position: absolute;
	top: 4rpx;
	left: 4rpx;
	width: 26rpx;
	height: 26rpx;
	border-radius: 50%;
	background: #fff;
	transition: transform 0.18s ease;
}

.share-default-switch.active .share-default-dot {
	transform: translateX(26rpx);
}

.share-default-help {
	flex-shrink: 0;
	width: 28rpx;
	height: 28rpx;
	border-radius: 50%;
	border: 1rpx solid rgba(138, 109, 59, 0.28);
	color: var(--vus-text-secondary);
	font-size: 20rpx;
	line-height: 1;
	display: flex;
	align-items: center;
	justify-content: center;
}

.share-card-info {
	flex: 1;
	min-width: 0;
}

.share-card-title {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	display: block;
}

.share-card-meta {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	margin-top: 6rpx;
	display: block;
}

.share-card-actions {
	flex-shrink: 0;
	display: flex;
	flex-direction: column;
	align-items: flex-end;
	gap: 10rpx;
}

.share-card-btn {
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.15);
	background: rgba(255, 253, 249, 0.9);
	color: var(--vus-primary);
}

.share-card-btn.del {
	color: #c0392b;
	border-color: rgba(192, 57, 43, 0.2);
}

.share-card-btn.view,
.share-card-btn.edit {
	border-color: rgba(138, 109, 59, 0.2);
}

.share-create-entry {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 28rpx;
	padding: 40rpx 0;
}

.share-create-desc {
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}

.share-create-btn {
	padding: 20rpx 48rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
	font-size: 28rpx;
	box-shadow: 0 8rpx 20rpx rgba(138, 109, 59, 0.2);
}

.share-detail-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 60;
}

.share-detail-dialog {
	width: 680rpx;
	max-width: calc(100% - 48rpx);
	max-height: 90vh;
	overflow-y: auto;
	box-sizing: border-box;
	background: var(--vus-bg-card);
	border-radius: 22rpx;
	padding: 28rpx 24rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
}

.share-detail-header {
	width: 100%;
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 20rpx;
}

.share-detail-title {
	font-size: 28rpx;
	color: var(--vus-primary-dark);
}

.share-detail-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 40rpx;
	color: var(--vus-text-secondary);
}

.share-detail-qrcodes {
	width: 100%;
	display: flex;
	align-items: stretch;
	justify-content: center;
	gap: 16rpx;
}

.share-detail-qrcode-item {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
	padding: 16rpx 8rpx;
	border-radius: 18rpx;
	background: rgba(138, 109, 59, 0.05);
}

.share-detail-qrcode-label {
	font-size: 24rpx;
	color: var(--vus-primary-dark);
}

.share-detail-qrcode {
	width: 260rpx;
	height: 260rpx;
	flex-shrink: 0;
}

.share-detail-qrcode-desc {
	font-size: 20rpx;
	color: var(--vus-text-muted);
	text-align: center;
}

.share-detail-loading {
	width: 260rpx;
	height: 260rpx;
	padding: 20rpx;
	box-sizing: border-box;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 22rpx;
	color: var(--vus-text-secondary);
}

.share-detail-error {
	margin-top: 16rpx;
	font-size: 22rpx;
	color: #b34a3c;
}

.share-detail-btn {
	margin-top: 16rpx;
	padding: 18rpx 48rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
	font-size: 28rpx;
}
/* #ifdef H5 */
@media screen and (max-width: 767px) {
	.life-container {
		min-height: 0;
	}

	.page-scroll {
		height: calc(100vh - var(--window-top, 0px) - var(--window-bottom, 0px));
	}

	.floating-btns {
		display: none;
	}
}

@media screen and (min-width: 768px) {
	.life-container {
		width: 100%;
	}

	.life-inner-wrapper {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 160px;
		box-sizing: border-box;
	}

	.calendar-container {
		padding: 16px 20px;
	}

	.nearest-event-box {
		padding: 24px;
	}

	.event-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.event-group-divider {
		grid-column: 1 / -1;
	}

	.event-item {
		padding: 20px;
	}

	.floating-btns {
		right: calc(max(0px, (100vw - 960px) / 2) + 32px);
		bottom: 24px;
		height: auto;
	}

	.share-popup-dialog {
		max-width: 640px;
		margin: 0 auto;
		border-radius: 16px 16px 0 0;
	}

	.share-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.share-card {
		padding: 16px;
	}

	.share-detail-dialog {
		width: 100%;
		max-width: 640px;
		margin: 0 auto;
		border-radius: 16px;
	}
}
/* #endif */
</style>
