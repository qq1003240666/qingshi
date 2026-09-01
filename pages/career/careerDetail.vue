<template>
	<view class="life-container">
		<scroll-view class="page-scroll" scroll-y="true" show-scrollbar="false">
			<view class="life-inner-wrapper">
				<view class="life-header">
				<view v-if="isOrganizationMode" class="header-org-tree-btn" @click="goToOrgTree">
					<uni-icons type="home" size="22" color="#fff"></uni-icons>
					<text class="header-org-tree-label">关系树</text>
				</view>
				<view v-if="isManager && !isOrganizationMode" class="header-share-btn" @click="openSharePopup">
					<uni-icons type="paperplane-filled" size="22" color="#fff"></uni-icons>
					<text class="header-share-label">生涯分享</text>
				</view>
				<view v-if="isOrganizationMode" class="header-org-share-btn" @click="generateOrgShareQrcode">
				<uni-icons type="redo" size="22" color="#fff"></uni-icons>
				<text class="header-org-share-label">分享</text>
			</view>
				<view class="header-ai-avatar-btn" @click="openAiAvatarEntry">
					<uni-icons type="chatbubble-filled" size="20" color="#fff"></uni-icons>
					<text class="header-ai-avatar-label">AI分身</text>
				</view>
					<view class="avatar-name-box">
						<image class="avatar-img" :src="character.avatar_url || defaultAvatar" mode="aspectFill" @tap="previewCharacterAvatar"></image>
						<view class="header-copy">
							<view class="name-row">
								<text class="name">{{ character.username || '未命名档案' }}</text>
								<text class="identity-badge">{{ currentIdentityText }}</text>
							</view>
							<view v-if="character.labels && character.labels.length" class="profile-label-list">
								<view v-for="(item, index) in character.labels" :key="`${item}-${index}`" class="profile-label-chip" :style="getProfileLabelStyle(item, index)">
									<text class="profile-label-text">{{ item }}</text>
								</view>
							</view>
						</view>
					</view>
					<text class="life-span">{{ lifeSpanText }}</text>
					<view v-if="isExperienceMode" class="experience-entry" @click="goToLoginFromExperience">
						<text class="experience-entry-text">当前为体验用户，点击去登录</text>
					</view>
				</view>

				<view class="ai-hint-bar" @click="openAiAssistant">
					<image class="ai-hint-icon" src="/static/base/qingling.png" mode="aspectFit" />
					<text class="ai-hint-text">青灵可以帮你查询内容、分析生涯，点击试试～</text>
				</view>

				<view class="selector-container">
					<scroll-view class="filter-tag-scroll" scroll-x="true" show-scrollbar="false">
						<view class="filter-tag-list">
							<view class="filter-tag" :class="{ active: activeFilterLabel === '' }" @click="setFilterLabel('')">
								<text class="filter-tag-text">全部</text>
							</view>
							<view
								v-for="option in availableEventTypeOptions"
								:key="option.value"
								class="filter-tag"
								:class="{ active: activeFilterLabel === option.value }"
								:style="getFilterTagStyle(option.value, activeFilterLabel === option.value)"
								@click="setFilterLabel(option.value)"
							>
								<image class="filter-tag-icon" :src="option.icon" mode="aspectFit"></image>
								<text class="filter-tag-text">{{ option.label }}</text>
							</view>
						</view>
					</scroll-view>

					<view class="current-age-container">
						<picker mode="date" :value="currentDate" :start="startDate" :end="endDate" @change="onDateChange" fields="month" class="date-picker">
							<view class="picker-btn">
								<text class="time-label">时间：{{ currentLeftYear }}年{{ currentLeftMonth }}月</text>
								<uni-icons type="arrowdown" size="16" color="#8a6d3b"></uni-icons>
							</view>
						</picker>
						<view class="age-arrow-group">
							<uni-icons type="left" size="20" color="#ffffff" @click="changeYear(-1)"></uni-icons>
							<text class="age-label" style="color:#ffffff">{{ currentAgeLabel }}</text>
							<uni-icons type="right" size="20" color="#ffffff" @click="changeYear(1)"></uni-icons>
						</view>
					</view>
				</view>

				<view class="timeline-card">
					<view class="timeline-card-header">
						<view class="timeline-card-header-left">
							<text class="timeline-card-title">生涯时间轴</text>
						</view>
						<view class="tab-btn calendar-mode-btn" :class="{ active: isCalendarMode }" @click="toggleCalendarMode">
							<uni-icons type="calendar" size="22" color="#8a6d3b"></uni-icons>
							<text style="margin-left:4rpx;">日历</text>
						</view>
						<view class="granularity-tabs">
							<view class="tab-btn" :class="{ active: granularityIndex === 1 }" @click="switchGranularity(1)">按月</view>
							<view class="tab-btn" :class="{ active: granularityIndex === 0 }" @click="switchGranularity(0)">按年</view>
						</view>
					</view>
					<view v-if="isBirthdayMissingForEdit" class="timeline-warning-box">
						<text class="timeline-warning-text">当前人物还未设置生日，设置生日以后才可以编辑生涯经历</text>
					</view>

					<view v-if="loading" class="status-box">
						<text class="status-text">正在加载生涯数据...</text>
					</view>
					<view v-else-if="loadError" class="status-box status-box-error">
						<text class="status-text">{{ loadError }}</text>
					</view>
					<view v-else-if="filteredLifeExperiences.length === 0" class="status-box">
						<text class="status-text">暂无人生事件数据</text>
					</view>
					<view v-else class="timeline-scroll-wrapper" v-show="!isCalendarMode">
						<view class="center-marker"></view>
						<scroll-view
							class="timeline-scroll"
							ref="scrollViewRef"
							scroll-x="true"
							show-scrollbar="true"
							@scroll="onTimelineScroll"
							scroll-with-animation="true"
							:scroll-into-view="scrollIntoViewId"
							:scroll-left="scrollLeftValue"
							@touchstart="onScrollTouchStart"
							@touchend="onScrollTouchEnd"
							@touchcancel="onScrollTouchEnd"
						>
							<view class="timeline-outer-container" :style="{ width: timelineOuterWidth + 'px' }">
								<view class="timeline-container" :style="{ width: timelineWidth + 'px', left: blankSpace + 'px' }">
									<view class="timeline-line"></view>

									<view class="phase-events-container">
										<view
											v-for="phaseExperience in processedPhaseExperiences"
											:key="phaseExperience.id"
											class="phase-event-block"
											:style="{
												left: phaseExperience.left + 'px',
												width: phaseExperience.width + 'px',
												top: phaseExperience.top + 'px',
												backgroundColor: getPhaseColor(phaseExperience),
												zIndex: phaseExperience.zIndex
											}"
										></view>
									</view>

									<view class="year-ruler">
										<view v-for="year in rulerYears" :key="year" class="ruler-mark" :style="{ left: getYearRulerLeft(year) + 'px' }" :id="'year-' + year">
											<view class="mark-line" :class="{ active: isActiveYearMark(year) }"></view>
											<text class="mark-year" :class="{ active: isActiveYearMark(year) }">{{ year }}</text>
										</view>
									</view>

									<view class="year-month-ruler" v-if="currentGranularity === 1">
										<view v-for="monthItem in monthRulerList" :key="monthItem.key" class="month-ruler-mark" :style="{ left: monthItem.left + 'px' }">
											<view class="month-mark-line" :class="{ active: isActiveMonthMark(monthItem) }"></view>
											<text class="month-mark-text" :class="{ active: isActiveMonthMark(monthItem) }">{{ monthItem.month }}月</text>
										</view>
									</view>

									<template v-for="group in groupedExperiences" :key="group.dateKey">
										<view class="event-node" :class="{ active: isActiveEventNode(group) }" :style="{ left: getExperienceNodeLeft(group.dateKey) + 'px' }" @click="openExperienceDetail(group.experiences[0])">
											<view class="node-icon-box" :style="getNodeIconStyle(group.experiences[0].label)">
												<image class="node-icon-img" :src="getLabelIcon(group.experiences[0].label)" mode="aspectFill"></image>
											</view>
											<view class="node-vertical-line"></view>
											<view class="node-dot"></view>
										</view>
									</template>
								</view>
							</view>
						</scroll-view>
					</view>
				</view>

				<view class="calendar-container" v-show="isCalendarMode">
					<view class="calendar-header">
						<view class="calendar-nav" @click="changeCalendarMonth(-1)"><uni-icons type="left" size="18" color="#8a6d3b"></uni-icons></view>
						<text class="calendar-title">{{ calendarYear }}年{{ calendarMonth }}月</text>
						<view class="calendar-nav" @click="changeCalendarMonth(1)"><uni-icons type="right" size="18" color="#8a6d3b"></uni-icons></view>
					</view>
					<view class="calendar-weekday-row"><text v-for="wd in weekDays" :key="wd" class="calendar-weekday">{{ wd }}</text></view>
					<view class="calendar-grid">
						<view v-for="(day, idx) in calendarDays" :key="idx" class="calendar-day-cell" :class="{ 'other-month': !day.isCurrentMonth, 'has-events': day.events.length > 0, 'is-today': day.isToday }">
							<text class="calendar-day-num" :class="{ 'today-badge': day.isToday }">{{ day.dayNum }}</text>
							<view v-if="day.phaseEvents && day.phaseEvents.length > 0" class="calendar-phase-bars"><view v-for="pe in day.phaseEvents" :key="pe.id" class="calendar-phase-bar" :style="{ background: getPhaseColor(pe) }"></view></view>
							<view class="calendar-day-events"><view v-for="evt in day.events" :key="evt.id" class="calendar-event-dot" :style="{ background: getEventDotColor(evt.label) }" @click="openExperienceDetail(evt)"><image class="calendar-event-icon" :src="getLabelIcon(evt.label)" mode="aspectFit"></image></view></view>
						</view>
					</view>
				</view>

				<view class="nearest-event-box">
					<text class="box-title">
						{{ isCalendarMode ? `【${calendarYear}年${calendarMonth}月】事件列表` : (currentGranularity === 1 ? `【${currentLeftYear}年${currentLeftMonth}月】事件列表` : `【${nearest5YearScale}年】事件列表`) }}
					</text>
					<view v-if="nearestExperiences.length" class="event-list">
						<template v-for="(experience, index) in nearestExperiences" :key="experience.id">
							<view v-if="index === firstPhaseEventIndex && firstPhaseEventIndex > 0" class="event-group-divider">
								<text class="event-group-divider-text">阶段事件</text>
							</view>
							<view class="event-item" @click="openExperienceDetail(experience)">
								<view class="event-top-row">
									<view class="event-title-row">
										<text class="event-title" user-select>{{ experience.title }}</text>
										<view class="event-label-row compact" :style="getCompactLabelStyle(experience.label)">
											<image class="event-label-icon" :src="getLabelIcon(experience.label)" mode="aspectFit"></image>
											<text class="event-label-name">{{ getLabelText(experience.label) }}</text>
										</view>
									</view>
									<text
										class="event-visibility small"
										:class="{ 'visibility-clickable': isManager }"
										@click.stop="isManager ? openPrivacyActionSheet(experience.id, experience.visibility) : null"
									>{{ getVisibilityText(experience.visibility) }}</text>
								</view>
								<text class="event-date" user-select>{{ getExperienceDateDesc(experience) }}</text>
								<view class="event-content-wrap">
									<text class="event-content" user-select>{{ experience.content || '暂无内容' }}</text>
									<view v-if="experience.content" class="event-content-fade"></view>
								</view>
							</view>
						</template>
					</view>
					<view v-else class="empty-event-tip">
						<text>{{ isCalendarMode ? `暂无${calendarYear}年${calendarMonth}月的事件` : (currentGranularity === 1 ? `暂无${currentLeftYear}年${currentLeftMonth}月的事件` : `暂无${nearest5YearScale}年的事件`) }}</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="isManager" class="floating-btns">
			<view class="fab-item" @click="handleAddEvent">
				<view class="add-career-btn">
					<uni-icons type="plus-filled" size="56" color="#8a6d3b"></uni-icons>
				</view>
				<text class="fab-label">添加</text>
			</view>
		</view>
		<view v-if="sharePopupVisible" class="share-popup-overlay" @click="closeSharePopup">
			<view class="share-popup-dialog" @click.stop>
				<view class="share-popup-header">
					<text class="share-popup-title">生涯分享</text>
					<view class="share-popup-close" @click="closeSharePopup">x</view>
				</view>
				<view class="share-popup-tabs">
					<view class="share-popup-tab" :class="{ active: sharePopupTab === 0 }" @click="sharePopupTab = 0">已有分享</view>
					<view class="share-popup-tab" :class="{ active: sharePopupTab === 1 }" @click="sharePopupTab = 1">新建分享</view>
				</view>
				<view v-if="sharePopupTab === 0" class="share-list-container">
					<view v-if="shareListLoading" class="share-list-status">加载中...</view>
					<view v-else-if="shareList.length === 0" class="share-list-status">暂无分享</view>
					<view v-else class="share-list">
						<view v-for="item in shareList" :key="item.share_id" class="share-card">
							<view class="share-card-info">
								<text class="share-card-title">{{ item.title || '未命名分享' }}</text>
								<text class="share-card-meta">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
							</view>
							<view class="share-card-actions">
								<view class="share-card-btn view" @click="viewShareDetail(item)">查看</view>
								<view class="share-card-btn edit" @click="editShare(item.share_id)">修改</view>
								<view class="share-card-btn del" @click="deleteShareItem(item.share_id)">删除</view>
							</view>
						</view>
					</view>
				</view>
				<view v-if="sharePopupTab === 1" class="share-create-entry">
					<text class="share-create-desc">创建一个分享链接，他人可通过二维码查看你筛选的生涯事件。</text>
					<view class="share-create-btn" @click="goToShareCreate">新建生涯分享</view>
				</view>
			</view>
		</view>
		<view v-if="shareDetailVisible" class="share-detail-overlay" @click="shareDetailVisible = false">
			<view class="share-detail-dialog" @click.stop>
				<view class="share-detail-header">
					<text class="share-detail-title">{{ shareDetailItem.title || '未命名分享' }}</text>
					<view class="share-detail-close" @click="shareDetailVisible = false">x</view>
				</view>
				<image v-if="shareDetailQrcode" class="share-detail-qrcode" :src="shareDetailQrcode" mode="widthFix"></image>
				<view v-else class="share-detail-loading">二维码加载中...</view>
				<view class="share-detail-btn" @click="previewShare(shareDetailItem.share_id)">预览分享</view>
			</view>
		</view>

		<view v-if="orgQrcodeVisible" class="org-qrcode-overlay" @click="orgQrcodeVisible = false">
			<view class="org-qrcode-dialog" @click.stop>
				<view class="org-qrcode-header">
					<text class="org-qrcode-title">组织生涯分享</text>
					<view class="org-qrcode-close" @click="orgQrcodeVisible = false">x</view>
				</view>
				<text class="org-qrcode-tip">扫码即可查看组织生涯</text>
				<image v-if="orgQrcodeBase64" class="org-qrcode-img" :src="orgQrcodeBase64" mode="widthFix"></image>
				<view v-else class="org-qrcode-loading">二维码生成中...</view>
			</view>
		</view>

		<user-picker-popup :visible="privacyPickerVisible" title="选择指定可见用户" include-mode="formal" :selected-uids="privacyDesignatedUids" @update:visible="privacyPickerVisible = $event" @confirm="handleConfirmPrivacyUsers" />
		<AiFloatingAssistant ref="aiAssistantRef" />
	<AvatarEntryPicker
		:visible="aiAvatarEntryVisible"
		entry="career_detail"
		:target-uid="targetUid"
		@close="aiAvatarEntryVisible = false"
		@select="onSelectAiAvatarEntry"
	/>
</view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, provide, ref } from 'vue'
import { onLoad, onPullDownRefresh, onShow, onUnload } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser } from '@/utils/userCache'
import { useCareerDateTools } from './useCareerDateTools'
import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerPhaseColor, getCareerVisibilityText, formatCareerDate } from './useCareerDisplay'
import { useCareerPageLoader } from './useCareerPageLoader'
import { useCareerTimelineScroll2 } from './useCareerTimelineScroll2'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'

const CONSTS = {
	SCROLL_DEBOUNCE_TIME: 5,
	BLANK_SPACE_RATIO: 0.5,
	SCROLL_TIMEOUT_DELAY: 50,
	TOAST_DURATION: 1000,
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
const screenWidth = uni.getSystemInfoSync().windowWidth
const PAGE_HORIZONTAL_PADDING_RPX = 40
const TIMELINE_CARD_HORIZONTAL_PADDING_RPX = 40
const rpxToPxRatio = screenWidth / 750
const defaultTimelineViewportWidth = Math.max(screenWidth - (PAGE_HORIZONTAL_PADDING_RPX + TIMELINE_CARD_HORIZONTAL_PADDING_RPX) * rpxToPxRatio, 0)
const timelineViewportWidth = ref(defaultTimelineViewportWidth)
const scrollViewRef = ref(null)
const isDragging = ref(false)
const scrollEndTimer = ref(null)
const scrollIntoViewId = ref('')
const isArrowClicking = ref(false)
const loadOptions = ref({})
const sharePopupVisible = ref(false)
const sharePopupTab = ref(0)
const shareList = ref([])
const shareListLoading = ref(false)
const shareDetailVisible = ref(false)
const shareDetailItem = ref({})
const aiAssistantRef = ref(null)
const targetNickname = ref('')

provide('aiPageContext', computed(() => ({
	page: 'careerDetail',
	target_uid: targetUid.value,
	target_nickname: targetNickname.value,
})))

function openAiAssistant() {
	aiAssistantRef.value?.openChat('你正在查看生涯详情，可以问我"分析一下他的经历""帮我看看2024年的事件"等～')
}
const shareDetailQrcode = ref('')
const orgQrcodeVisible = ref(false)
const orgQrcodeBase64 = ref('')
const orgQrcodeLoading = ref(false)
const privacyPickerVisible = ref(false)
const privacyDesignatedUids = ref([])
const privacyEventId = ref('')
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
	}
})

// AI 分身入口（生涯详情页顶部按钮）
const aiAvatarEntryVisible = ref(false)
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
	uni.navigateTo({ url: `/pages/aiAvatar/chat?avatar_id=${encodeURIComponent(item.avatar_id)}` })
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
const processedPhaseExperiences = ref([])
const granularityOptions = ref([
	{ label: '5年/屏幕宽度', value: 5 },
	{ label: '1年/屏幕宽度', value: 1 }
])
const granularityIndex = ref(1)
const activeFilterLabel = ref('')
const isCalendarMode = ref(false)
const calendarYear = ref(new Date().getFullYear())
const calendarMonth = ref(new Date().getMonth() + 1)
const eventTypeOptions = CAREER_EVENT_TYPE_OPTIONS
const weekDays = ['一', '二', '三', '四', '五', '六', '日']

const currentGranularity = computed(() => granularityOptions.value[granularityIndex.value].value)
const isOrganizationMode = computed(() => targetType.value === 'organization')
const currentIdentityText = computed(() => {
	if (isOrganizationMode.value) {
		return '组织生涯'
	}
	if (isExperienceMode.value) {
		return '体验访问'
	}
	return '人物生涯'
})
const isBirthdayMissingForEdit = computed(() => !isOrganizationMode.value && !String(rawCharacter.value.birthday || '').trim())

const isManager = computed(() => {
	const myUid = String(currentMyUid.value || '').trim()
	if (!myUid) return false
	return manageUids.value.includes(myUid)
})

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

const calendarMonthEvents = computed(() => {
	const y = calendarYear.value
	const m = calendarMonth.value
	return filteredLifeExperiences.value.filter(exp => {
		if (exp.is_phase_event) return false
		const ey = getYearFromDate(exp.date)
		const em = getMonthFromDate(exp.date)
		return ey === y && em === m
	})
})
const calendarMonthPhaseEvents = computed(() => {
	const y = calendarYear.value
	const m = calendarMonth.value
	const monthStart = new Date(y, m - 1, 1)
	const monthEnd = new Date(y, m, 0, 23, 59, 59)
	return filteredLifeExperiences.value.filter(exp => {
		if (!exp.is_phase_event || !exp.start_date) return false
		const ps = new Date(exp.start_date)
		const pe = new Date(exp.end_date || exp.start_date)
		return ps <= monthEnd && pe >= monthStart
	})
})
const calendarDays = computed(() => {
	const year = calendarYear.value
	const month = calendarMonth.value
	const firstDay = new Date(year, month - 1, 1)
	const daysInMonth = new Date(year, month, 0).getDate()
	let startDow = firstDay.getDay()
	if (startDow === 0) startDow = 7
	startDow -= 1
	const today = new Date()
	const todayKey = today.getFullYear() + '-' + String(today.getMonth() + 1).padStart(2, '0') + '-' + String(today.getDate()).padStart(2, '0')
	const days = []
	const prevLast = new Date(year, month - 1, 0).getDate()
	for (let i = startDow - 1; i >= 0; i--) days.push({ dayNum: prevLast - i, isCurrentMonth: false, isToday: false, events: [], dateKey: '', phaseEvents: [] })
	for (let d = 1; d <= daysInMonth; d++) {
		const dk = year + '-' + String(month).padStart(2, '0') + '-' + String(d).padStart(2, '0')
		const dayEvents = calendarMonthEvents.value.filter(evt => String(evt.date || '').trim() === dk)
		const dayDate = new Date(year, month - 1, d)
		const dayPhase = calendarMonthPhaseEvents.value.filter(pe => {
			const ps = new Date(pe.start_date)
			const peDate = new Date(pe.end_date || pe.start_date)
			return dayDate >= ps && dayDate <= peDate
		})
		days.push({ dayNum: d, isCurrentMonth: true, isToday: dk === todayKey, events: dayEvents, dateKey: dk, phaseEvents: dayPhase })
	}
	while (days.length < 42) {
		const pad = days.length - startDow - daysInMonth + 1
		days.push({ dayNum: pad, isCurrentMonth: false, isToday: false, events: [], dateKey: '', phaseEvents: [] })
	}
	return days
})

const lifeSpanText = computed(() => {
	if (isOrganizationMode.value) {
		return character.value.birthday ? `组织成立：${formatCareerDate(character.value.birthday)}` : '暂无组织成立时间'
	}
	if (!character.value.birthday) {
		return '暂无时间信息'
	}
	return `${formatCareerDate(character.value.birthday)} - ${character.value.isDead ? formatCareerDate(character.value.deathday) : '至今'}（${character.value.isDead ? '享年' : '年龄'}${character.value.age}岁）`
})
const firstPhaseEventIndex = computed(() => nearestExperiences.value.findIndex(item => !!item?.is_phase_event))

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
	for (let monthOffset = 0; monthOffset <= totalTimelineMonths.value; monthOffset += 1) {
		const targetDate = addMonthsToDate(timelineStartDate.value, monthOffset)
		if (!targetDate.year || !targetDate.month) {
			continue
		}
		if (monthOffset === 0 || Number(targetDate.month) === 1) {
			years.push(Number(targetDate.year))
		}
	}
	return [...new Set(years)]
})
const monthRulerList = computed(() => {
	if (!timelineStartDate.value) {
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
	if (currentGranularity.value === 1) {
		return list
	}
	return []
})
const groupedExperiences = computed(() => {
	const groupMap = {}
	filteredLifeExperiences.value.filter(experience => !experience.is_phase_event).forEach(experience => {
		const dateKey = getDateGroupKey(experience.date)
		if (!groupMap[dateKey]) {
			groupMap[dateKey] = {
				dateKey,
				experiences: []
			}
		}
		groupMap[dateKey].experiences.push(experience)
	})
	return Object.values(groupMap).sort((firstItem, secondItem) => firstItem.dateKey.localeCompare(secondItem.dateKey))
})
const currentAge = computed(() => {
	if (!currentLeftYear.value || !character.value.birthYear) {
		return 0
	}
	return currentLeftYear.value - character.value.birthYear
})
const currentAgeLabel = computed(() => {
	return `${Math.max(currentAge.value, 0)}岁`
})

const {
	parseDate,
	getTotalMonthsBetweenDates,
	addMonthsToDate,
	calculateAge,
	addYearsToDate,
	getCurrentDateStr
} = useCareerDateTools()

function getYearFromDate(dateStr) {
	const year = parseInt(String(dateStr || '').split('-')[0] || 0, 10)
	return Number.isNaN(year) ? 0 : year
}

function getMonthFromDate(dateStr) {
	const month = parseInt(String(dateStr || '').split('-')[1] || 0, 10)
	return Number.isNaN(month) ? 0 : month
}

function getDateGroupKey(dateStr) {
	const [year, month] = String(dateStr || '').split('-')
	return `${year}-${month}`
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
		background: theme.softBg,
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
]

function getProfileLabelStyle(label, index = 0) {
	const safeLabel = String(label || '').trim()
	const paletteIndex = Math.abs((safeLabel.split('').reduce((sum, char) => sum + char.charCodeAt(0), 0) || index)) % profileLabelPalette.length
	const palette = profileLabelPalette[paletteIndex]
	return {
		background: palette.background,
		color: palette.color,
		border: `1rpx solid ${palette.border}`,
	}
}

function getVisibilityText(visibility) {
	if (isOrganizationMode.value && visibility === 'private') {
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
	const [yearText, monthText] = String(group.dateKey).split('-')
	const groupYear = Number(yearText || 0)
	const groupMonth = Number(monthText || 0)
	if (currentGranularity.value === 1) {
		return groupYear === Number(currentLeftYear.value) && groupMonth === Number(currentLeftMonth.value)
	}
	return groupYear === Number(nearest5YearScale.value)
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

	const phaseExperiences = filteredLifeExperiences.value
		.filter(experience => experience.is_phase_event && experience.start_date && experience.end_date)
		.sort((firstItem, secondItem) => new Date(firstItem.start_date) - new Date(secondItem.start_date))

	const rpxToPx = screenWidth / 750
	const phaseEventHeightPx = CONSTS.PHASE_EVENT_HEIGHT * rpxToPx
	const phaseEventGapPx = CONSTS.PHASE_EVENT_GAP * rpxToPx
	const baseTopPx = CONSTS.PHASE_EVENT_BASE_TOP * rpxToPx
	const occupiedIntervals = []

	const timelineStartDateText = String(timelineStartDate.value || '').trim()
	if (!timelineStartDateText) {
		processedPhaseExperiences.value = []
		return
	}
	processedPhaseExperiences.value = phaseExperiences.map(experience => {
		const startMonths = getTotalMonthsBetweenDates(timelineStartDateText, experience.start_date)
		const endMonths = getTotalMonthsBetweenDates(timelineStartDateText, experience.end_date)
		const left = startMonths * monthUnitWidth.value
		const width = Math.max((endMonths - startMonths) * monthUnitWidth.value, monthUnitWidth.value)
		let top = baseTopPx
		let zIndex = 1
		let overlapCount = 0

		for (const occupied of occupiedIntervals) {
			const isOverlap = !(endMonths <= occupied.startMonths || startMonths >= occupied.endMonths)
			if (isOverlap) {
				overlapCount += 1
				if (overlapCount <= CONSTS.MAX_PHASE_EVENT_LAYER) {
					top = baseTopPx - (overlapCount * (phaseEventHeightPx + phaseEventGapPx))
					zIndex = overlapCount + 1
				}
			}
		}

		occupiedIntervals.push({ startMonths, endMonths, top, height: phaseEventHeightPx })

		return {
			...experience,
			left,
			width,
			top,
			zIndex,
			label: experience.label || 'record'
		}
	})
}

function isExperienceInCurrentRange(experience) {
	if (experience.is_phase_event) {
		const experienceStart = new Date(experience.start_date)
		experienceStart.setHours(0, 0, 0, 0)
		const experienceEnd = new Date(experience.end_date)
		experienceEnd.setHours(23, 59, 59, 999)
		const currentMonthStart = new Date(currentLeftYear.value, currentLeftMonth.value - 1, 1, 0, 0, 0)
		const currentMonthEnd = new Date(currentLeftYear.value, currentLeftMonth.value, 0, 23, 59, 59, 999)
		return !(currentMonthEnd < experienceStart || currentMonthStart > experienceEnd)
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
			const firstStart = String(firstItem?.start_date || firstItem?.date || '').trim()
			const secondStart = String(secondItem?.start_date || secondItem?.date || '').trim()
			return firstStart.localeCompare(secondStart)
		})
}

const {
	onTimelineScroll,
	onScrollTouchStart,
	onScrollTouchEnd,
	scrollToTargetYear,
	changeYear,
	onDateChange
} = useCareerTimelineScroll2({
	instance,
	scrollViewRef,
	isDragging,
	scrollEndTimer,
	scrollIntoViewId,
	isArrowClicking,
	currentLeftYear,
	currentLeftMonth,
	currentDate,
	nearest5YearScale,
	scrollLeftValue,
	character,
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

function getYearRulerLeft(year) {
	if (!timelineStartDate.value || !year) {
		return 0
	}
	for (let monthOffset = 0; monthOffset < totalTimelineMonths.value; monthOffset += 1) {
		const targetDate = addMonthsToDate(timelineStartDate.value, monthOffset)
		if (Number(targetDate.year) === Number(year) && (monthOffset === 0 || Number(targetDate.month) === 1)) {
			return monthOffset * monthUnitWidth.value
		}
	}
	return 0
}

function getExperienceNodeLeft(dateKey) {
	if (!timelineStartDate.value || !dateKey) {
		return 0
	}
	return getTotalMonthsBetweenDates(timelineStartDate.value, `${dateKey}-01`) * monthUnitWidth.value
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

function openExperienceDetail(experience) {
	const safeExperience = experience || {}
	const extraQuery = isOrganizationMode.value ? `&type=organization&org_id=${targetOrgId.value}` : ''
	uni.setStorageSync('careerCurrentEventData', safeExperience)
	uni.navigateTo({
		url: `/pages/career/eventDetail?event_id=${safeExperience.id || safeExperience.event_id || ''}&uid=${targetUid.value}${extraQuery}`
	})
}

function handleAddEvent() {
	if (isExperienceMode.value || !currentMyUid.value) {
		goToLoginFromExperience()
		return
	}
	if (isBirthdayMissingForEdit.value) {
		uni.showToast({ title: '请先设置生日后再添加生涯事件', icon: 'none' })
		return
	}
	const baseQuery = isOrganizationMode.value
		? `type=organization&org_id=${targetOrgId.value}&birthday=${character.value.birthday}&selectedDate=${currentDate.value}`
		: `birthday=${character.value.birthday}&deathday=${character.value.deathday}&selectedDate=${currentDate.value}`
	uni.navigateTo({
		url: `/pages/career/addEvent?${baseQuery}&uid=${targetUid.value}`
	})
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

function openSharePopup() { sharePopupVisible.value = true; sharePopupTab.value = 0; loadShareList() }
function closeSharePopup() { sharePopupVisible.value = false }
function goToOrgTree() {
	const orgId = String(targetOrgId.value || '').trim()
	if (!orgId) {
		uni.showToast({ title: '组织信息缺失', icon: 'none' })
		return
	}
	uni.navigateTo({ url: `/pages/discover/organization/tree/index?org_id=${orgId}` })
}
async function generateOrgShareQrcode() {
	const orgId = String(targetOrgId.value || '').trim()
	if (!orgId) {
		uni.showToast({ title: '组织信息缺失', icon: 'none' })
		return
	}
	orgQrcodeVisible.value = true
	if (orgQrcodeBase64.value) return
	orgQrcodeLoading.value = true
	try {
		const res = await httpRequest('/get_org_career_qrcode', {
			org_id: orgId,
			client_platform: getClientPlatform()
		}, { method: 'POST', needToken: true, showErrorToast: false })
		if (res?.code === 200 && res?.data?.qrcode_base64) {
			orgQrcodeBase64.value = res.data.qrcode_base64
		} else {
			uni.showToast({ title: res?.message || '二维码生成失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '二维码生成失败', icon: 'none' })
	}
	orgQrcodeLoading.value = false
}
async function loadShareList() { shareListLoading.value = true; try { const res = await httpRequest('/get_share_list', { target_uid: targetUid.value }, { method: 'POST', needToken: true, showErrorToast: false }); if (res?.code === 200) shareList.value = res?.data?.share_list || [] } catch (e) { shareList.value = [] }; shareListLoading.value = false }
function viewShareDetail(item) { shareDetailItem.value = item; shareDetailVisible.value = true; uni.showLoading({ title: '正在加载二维码...' }); httpRequest('/get_share_qrcode', { share_id: item.share_id, client_platform: getClientPlatform() }, { method: 'POST', needToken: true, showErrorToast: false }).then(res => { uni.hideLoading(); shareDetailQrcode.value = (res?.code === 200 && res?.data?.qrcode_base64) ? res.data.qrcode_base64 : '' }).catch(() => { uni.hideLoading() }) }
	function previewShare(shareId) { shareDetailVisible.value = false; uni.navigateTo({ url: '/pages/career/shareView?share_id=' + shareId }) }
	function editShare(shareId) { sharePopupVisible.value = false; uni.navigateTo({ url: '/pages/career/shareCreate?target_uid=' + targetUid.value + '&share_id=' + shareId }) }
	async function deleteShareItem(shareId) { const ok = await new Promise(r => uni.showModal({ title: '确认删除', content: '删除后将移除这条生涯分享，已分享出去的链接也会失效。', success: res => r(res.confirm) })); if (!ok) return; try { await httpRequest('/delete_share', { share_id: shareId }, { method: 'POST', needToken: true }); uni.showToast({ title: '删除成功', icon: 'success' }); loadShareList() } catch (e) {} }
	function goToShareCreate() { sharePopupVisible.value = false; uni.navigateTo({ url: '/pages/career/shareCreate?target_uid=' + targetUid.value }) }

	function goToLoginFromExperience() {
	uni.reLaunch({ url: loginPagePath })
}

function openPrivacyActionSheet(eventId, currentVisibility) {
	if (!isManager.value) return
	privacyEventId.value = eventId
	if (isOrganizationMode.value) {
		uni.showActionSheet({
			itemList: ['所有人可见', '仅组织内成员可见', '指定人可见'],
			success(res) {
				if (res.tapIndex === 0) changePrivacySetting('all')
				else if (res.tapIndex === 1) changePrivacySetting('private')
				else if (res.tapIndex === 2) openPrivacyUserPicker()
			}
		})
	} else {
		uni.showActionSheet({
			itemList: ['所有人可见', '仅自己可见', '指定人可见'],
			success(res) {
				if (res.tapIndex === 0) changePrivacySetting('all')
				else if (res.tapIndex === 1) changePrivacySetting('private')
				else if (res.tapIndex === 2) openPrivacyUserPicker()
			}
		})
	}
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
	uni.$emit('career-event-updated', { target_uid: targetUid.value, uid: targetUid.value, event_id: eventIdVal })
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
	if (Array.isArray(cachedUserinfo.manage_uids)) {
		manageUids.value = cachedUserinfo.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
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
	const introduction = rawCharacter.value.introduction || ''
	const labels = Array.isArray(rawCharacter.value.labels) ? rawCharacter.value.labels : []
	targetNickname.value = username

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
		endMonth: 0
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
		if (currentAgeValue <= CONSTS.MAX_AGE) {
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

	const hasPreservedPosition = Number(preservedLeftYear) > 0 && Number(preservedLeftMonth) > 0
	if (hasPreservedPosition) {
		currentLeftYear.value = preservedLeftYear
		currentLeftMonth.value = preservedLeftMonth
		currentDate.value = preservedCurrentDate || `${preservedLeftYear}-${String(preservedLeftMonth).padStart(2, '0')}-01`
		nearest5YearScale.value = preservedNearest5YearScale || preservedLeftYear
		scrollLeftValue.value = preservedScrollLeftValue
	} else {
		currentLeftYear.value = character.value.endYear
		currentLeftMonth.value = character.value.endMonth
		currentDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
		nearest5YearScale.value = character.value.endYear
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
		title: eventData.title || '未命名事件',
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
		scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
	}
	calculateNearestExperiences()
}

async function syncTimelineViewportWidth() {
	timelineViewportWidth.value = defaultTimelineViewportWidth
}

function syncDisplayedMonth(year, month) {
	currentLeftYear.value = Number(year || 0)
	currentLeftMonth.value = Number(month || 1)
	currentDate.value = `${currentLeftYear.value}-${String(currentLeftMonth.value).padStart(2, '0')}-01`
	nearest5YearScale.value = currentLeftYear.value
	calculateNearestExperiences()
}

async function toggleCalendarMode() {
	if (!isCalendarMode.value) {
		calendarYear.value = currentLeftYear.value || new Date().getFullYear()
		calendarMonth.value = currentLeftMonth.value || (new Date().getMonth() + 1)
		isCalendarMode.value = true
		calculateNearestExperiences()
		return
	}
	isCalendarMode.value = false
	await nextTick()
	await scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
}

function changeCalendarMonth(step) {
	let m = calendarMonth.value + step
	let y = calendarYear.value
	if (m > 12) {
		m = 1
		y += 1
	}
	if (m < 1) {
		m = 12
		y -= 1
	}
	calendarYear.value = y
	calendarMonth.value = m
	syncDisplayedMonth(y, m)
}
function getEventDotColor(label) { const theme = getCareerLabelTheme(label); return theme.primary }

function switchGranularity(index) {
	if (granularityIndex.value === index) {
		return
	}
	granularityIndex.value = index
	nextTick(() => {
		processPhaseExperiences()
		scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
		calculateNearestExperiences()
	})
}

async function initializeCareerPage(options = {}) {
	loadOptions.value = options || {}
	await resolveTargetInfo(loadOptions.value)
	pageReady.value = true
	await loadCareerPage()
}

function extractOrgIdFromScene(optionsValue = {}) {
	const safeOptions = optionsValue && typeof optionsValue === 'object' ? optionsValue : {}
	let rawScene = decodeURIComponent(String(safeOptions.scene || safeOptions.q || '').trim()).replace(/^g=/, '')
	if (rawScene && rawScene.startsWith('org_')) {
		return rawScene
	}
	try {
		const launchQuery = uni.getLaunchOptionsSync()?.query || {}
		rawScene = decodeURIComponent(String(launchQuery.scene || launchQuery.q || '').trim()).replace(/^g=/, '')
		if (rawScene && rawScene.startsWith('org_')) {
			return rawScene
		}
	} catch (e) { /* ignore */ }
	try {
		const enterQuery = uni.getEnterOptionsSync()?.query || {}
		rawScene = decodeURIComponent(String(enterQuery.scene || enterQuery.q || '').trim()).replace(/^g=/, '')
		if (rawScene && rawScene.startsWith('org_')) {
			return rawScene
		}
	} catch (e) { /* ignore */ }
	return ''
}

onLoad(async options => {
	const safeOptions = { ...(options || {}) }
	const orgIdFromScene = extractOrgIdFromScene(safeOptions)
	console.log('[careerDetail onLoad] options:', JSON.stringify(options), 'orgIdFromScene:', orgIdFromScene)
	if (orgIdFromScene) {
		safeOptions.type = 'organization'
		safeOptions.org_id = orgIdFromScene
	}
	registerCareerEventListeners()
	await initializeCareerPage(safeOptions)
})

onShow(async () => {
	uni.$on('ai-scroll-to-date', handleAiScrollToDate)
	if (!pageReady.value) {
		return
	}
	const previousMyUid = String(currentMyUid.value || '').trim()
	const latestMyUid = String(uni.getStorageSync('myUid') || '').trim()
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
	uni.$off('ai-scroll-to-date', handleAiScrollToDate)
})

function handleAiScrollToDate(data) {
	if (!data || !data.year) return
	scrollToTargetYear(data.year, data.month || 1)
}
</script>

<style scoped>
	.life-container {
		width: 100vw;
		min-height: 100vh;
		background: linear-gradient(180deg, #f8f3ea 0%, #efe4d1 100%);
		position: relative;
	}

	.page-scroll {
		height: 100vh;
	}

	.life-inner-wrapper {
		padding: 24rpx 20rpx 160rpx;
		box-sizing: border-box;
	}

	.life-header,
	.selector-container,
	.timeline-card,
	.nearest-event-box,
	.detail-panel {
		background: rgba(255, 251, 244, 0.96);
		border: 1rpx solid rgba(138, 109, 59, 0.12);
		border-radius: 22rpx;
		box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.08);
	}

	.life-header {
		padding: 26rpx;
		margin-bottom: 22rpx;
		display: flex;
		flex-direction: column;
		align-items: center;
		text-align: center;
		position: relative;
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
		font-size: 24rpx;
		color: #8a6d3b;
	}

	.header-share-btn {
		position: absolute;
		top: 22rpx;
		right: 22rpx;
		display: inline-flex;
		align-items: center;
		gap: 6rpx;
		padding: 10rpx 18rpx;
		border-radius: 999rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.18);
		z-index: 2;
	}

	.header-share-label {
		font-size: 20rpx;
		color: #ffffff;
		font-weight: 600;
		line-height: 1;
	}

	.header-org-tree-btn {
		position: absolute;
		top: 22rpx;
		left: 22rpx;
		display: inline-flex;
		align-items: center;
		gap: 6rpx;
		padding: 10rpx 18rpx;
		border-radius: 999rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.18);
		z-index: 2;
	}

	.header-org-tree-label {
		font-size: 20rpx;
		color: #ffffff;
		font-weight: 600;
		line-height: 1;
	}

	.header-org-share-btn {
		position: absolute;
		top: 22rpx;
		right: 22rpx;
		display: inline-flex;
		align-items: center;
		gap: 6rpx;
		padding: 10rpx 18rpx;
		border-radius: 999rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.18);
		z-index: 2;
	}

	.header-org-share-label {
	font-size: 20rpx;
	color: #ffffff;
	font-weight: 600;
	line-height: 1;
}

.header-ai-avatar-btn {
	position: absolute;
	top: 22rpx;
	left: 22rpx;
	display: inline-flex;
	align-items: center;
	gap: 6rpx;
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, rgba(91, 64, 138, 0.92) 0%, rgba(56, 40, 96, 0.95) 100%);
	box-shadow: 0 6rpx 16rpx rgba(56, 40, 96, 0.24);
	z-index: 2;
}

.header-ai-avatar-label {
	font-size: 20rpx;
	color: #ffffff;
	font-weight: 600;
	line-height: 1;
}

	.avatar-name-box {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 18rpx;
	}

	.avatar-img {
		width: 116rpx;
		height: 116rpx;
		border-radius: 50%;
		border: 4rpx solid #8a6d3b;
		background: #ede2d2;
		flex-shrink: 0;
	}

	.header-copy {
		display: flex;
		flex-direction: column;
		align-items: center;
		min-width: 0;
	}

	.profile-label-list {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: 10rpx;
		margin-top: 10rpx;
	}

	.profile-label-chip {
		padding: 8rpx 18rpx;
		border-radius: 999rpx;
		box-sizing: border-box;
		box-shadow: 0 6rpx 14rpx rgba(104, 78, 56, 0.08);
	}

	.profile-label-text {
		font-size: 22rpx;
		font-weight: 600;
		line-height: 1.3;
	}

	.name-row {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 12rpx;
		flex-wrap: wrap;
	}

	.name {
		font-size: 42rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.identity-text,
	.life-span,
	.intro-text,
	.status-text,
	.time-label,
	.age-label,
	.box-title,
	.event-date,
	.event-content,
	.event-visibility,
	.detail-date,
	.detail-visibility,
	.detail-content {
		color: #7a6358;
	}

	.identity-badge {
		font-size: 22rpx;
		line-height: 1;
		padding: 8rpx 14rpx;
		border-radius: 999rpx;
		background: #f1e6d4;
		color: #8a6d3b;
	}

	.intro-text {
		display: block;
		margin-top: 10rpx;
		font-size: 24rpx;
		line-height: 1.6;
		text-align: center;
	}

	.life-span {
		display: block;
		margin-top: 18rpx;
		font-size: 24rpx;
		text-align: center;
	}

	.experience-entry {
		margin-top: 18rpx;
		padding: 14rpx 18rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		border-radius: 999rpx;
		display: inline-flex;
		align-self: center;
	}

	.experience-entry-text {
		font-size: 22rpx;
		font-weight: 600;
		color: #ffffff;
	}

	.selector-container {
		padding: 20rpx;
		margin-bottom: 22rpx;
	}

	.filter-tag-scroll {
		white-space: nowrap;
	}

	.filter-tag-list {
		display: inline-flex;
		align-items: center;
		gap: 12rpx;
		width: max-content;
	}

	.filter-tag {
		display: inline-flex;
		align-items: center;
		gap: 8rpx;
		padding: 12rpx 18rpx;
		border-radius: 999rpx;
		background: #f5ecde;
		border: 1rpx solid rgba(138, 109, 59, 0.14);
	}

	.filter-tag.active {
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		border-color: #8a6d3b;
		box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.18);
	}

	.filter-tag.active .filter-tag-text {
		color: #ffffff;
		font-weight: 700;
	}

	.filter-tag.active .filter-tag-icon {
		filter: brightness(0) invert(1);
	}

	.filter-tag-icon {
		width: 24rpx;
		height: 24rpx;
	}

	.filter-tag-text {
		font-size: 22rpx;
		color: #6d4c41;
	}

	.current-age-container {
		margin-top: 18rpx;
		display: flex;
		flex-wrap: nowrap;
		align-items: center;
		gap: 14rpx;
	}

	.date-picker {
		display: block;
		flex: 1;
		min-width: 0;
	}

	.picker-btn,
	.age-arrow-group {
		display: flex;
		align-items: center;
		justify-content: center;
		flex-wrap: nowrap;
		gap: 12rpx;
		padding: 18rpx 20rpx;
		box-sizing: border-box;
		border-radius: 18rpx;
	}

	.picker-btn {
		width: 100%;
		justify-content: space-between;
		white-space: nowrap;
		background: #f8f2e7;
		border: 1rpx solid rgba(138, 109, 59, 0.12);
		border-bottom: 3rpx solid #8a6d3b;
	}

	.time-label,
	.age-label {
		display: block;
		line-height: 1.2;
		white-space: nowrap;
		flex-shrink: 0;
	}

	.age-arrow-group {
		flex: 0 0 auto;
		min-width: 148rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		border: none;
		border-radius: 999rpx;
		padding: 14rpx 20rpx;
		box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.16);
	}

	.age-arrow-group .age-label,
	.age-arrow-group uni-icons {
		color: #ffffff !important;
	}

	.granularity-tabs {
		display: inline-flex;
		padding: 6rpx;
		background: #efe4d1;
		border-radius: 999rpx;
	}

	.tab-btn {
		padding: 12rpx 24rpx;
		font-size: 22rpx;
		color: #7a6358;
		border-radius: 999rpx;
	}

	.tab-btn.active {
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #ffffff;
	}

	.timeline-card {
		padding: 20rpx;
		margin-bottom: 22rpx;
	}

	.timeline-card-header {
		margin-bottom: 16rpx;
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 16rpx;
	}

	.timeline-card-header-left {
		flex: 1;
		min-width: 0;
	}

	.timeline-card-title {
		display: block;
		font-size: 30rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.timeline-card-desc {
		display: block;
		margin-top: 8rpx;
		font-size: 22rpx;
		color: #8c7465;
	}

	.timeline-scroll-wrapper {
		position: relative;
	}

	.center-marker {
		position: absolute;
		left: 50%;
		top: 20rpx;
		transform: translateX(-50%);
		width: 4rpx;
		height: 220rpx;
		border-radius: 999rpx;
		background: linear-gradient(180deg, rgba(138, 109, 59, 0) 0%, rgba(138, 109, 59, 0.9) 28%, rgba(138, 109, 59, 0.9) 72%, rgba(138, 109, 59, 0) 100%);
		z-index: 6;
		pointer-events: none;
	}

	.timeline-scroll {
		height: 320rpx;
	}

	.timeline-outer-container {
		position: relative;
		height: 320rpx;
	}

	.timeline-container {
		position: absolute;
		height: 320rpx;
	}

	.timeline-line {
		position: absolute;
		left: 0;
		right: 0;
		top: 210rpx;
		height: 8rpx;
		border-radius: 999rpx;
		background: linear-gradient(90deg, #cdb79d 0%, #8a6d3b 45%, #cdb79d 100%);
	}

	.phase-events-container {
		position: absolute;
		left: 0;
		top: 25px;
		right: 0;
		height: 150rpx;
	}

	.phase-event-block {
		position: absolute;
		height: 18rpx;
		border-radius: 999rpx;
		opacity: 0.82;
	}

	.year-ruler,
	.year-month-ruler {
		position: absolute;
		left: 0;
		right: 0;
	}

	.ruler-mark,
	.month-ruler-mark {
		position: absolute;
		display: flex;
		flex-direction: column;
		align-items: flex-start;
	}

	.event-node {
		position: absolute;
		transform: translateX(-50%);
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	.ruler-mark {
		top: 146rpx;
	}

	.mark-line {
		width: 2rpx;
		height: 64rpx;
		background: rgba(138, 109, 59, 0.22);
		margin: 0;
		transform: translateX(-50%);
		transition: all 0.2s ease;
	}

	.mark-line.active {
		width: 4rpx;
		height: 72rpx;
		background: linear-gradient(180deg, #8a6d3b 0%, #6f5647 100%);
		box-shadow: 0 0 10rpx rgba(138, 109, 59, 0.2);
	}

	.mark-year {
		display: block;
		margin-top: 40rpx;
		font-size: 20rpx;
		color: #7a6358;
		text-align: center;
		white-space: nowrap;
		transform: translateX(-50%);
		transition: all 0.2s ease;
	}

	.mark-year.active {
		color: #4f3428;
		font-size: 22rpx;
		font-weight: 700;
		text-shadow: 0 2rpx 6rpx rgba(138, 109, 59, 0.16);
	}

	.month-ruler-mark {
		top: 176rpx;
	}

	.month-mark-line {
		width: 2rpx;
		height: 30rpx;
		background: rgba(138, 109, 59, 0.14);
		margin: 0;
		transform: translateX(-50%);
		transition: all 0.2s ease;
	}

	.month-mark-line.active {
		width: 4rpx;
		height: 38rpx;
		background: rgba(138, 109, 59, 0.26);
	}

	.month-mark-text {
		display: block;
		margin-top: 18rpx;
		font-size: 18rpx;
		color: #9c8879;
		text-align: center;
		white-space: nowrap;
		transform: translateX(-50%);
		transition: all 0.2s ease;
	}

	.month-mark-text.active {
		color: #9c8879;
		font-size: 20rpx;
		font-weight: 700;
	}

	.event-node {
		top: 70rpx;
		transition: transform 0.22s ease;
	}

	.event-node.active {
		transform: translateX(-50%) translateY(-13rpx) scale(1.12);
		z-index: 8;
	}

	.node-icon-box {
		width: 56rpx;
		height: 56rpx;
		padding: 7rpx;
		background: #fff9f0;
		border-radius: 50%;
		border: 2rpx solid #8a6d3b;
		box-shadow: 0 4rpx 10rpx rgba(93, 64, 55, 0.1);
		transition: all 0.22s ease;
	}

	.event-node.active .node-icon-box {
		border-color: #3f8fbe;
		box-shadow: 0 0 0 8rpx rgba(63, 143, 190, 0.12), 0 10rpx 22rpx rgba(63, 143, 190, 0.22);
		background: #fffdf7;
	}

	.node-icon-img,
	.event-label-icon {
		width: 100%;
		height: 100%;
	}

	.node-vertical-line {
		width: 3rpx;
		height: 82rpx;
		margin: 6rpx auto 0;
		background: linear-gradient(180deg, rgba(60, 109, 154, 0.92) 0%, rgba(93, 137, 176, 0.64) 100%);
		transition: all 0.22s ease;
	}

	.event-node.active .node-vertical-line {
		width: 4rpx;
		height: 90rpx;
		background: linear-gradient(180deg, rgba(31, 82, 126, 0.96) 0%, rgba(63, 143, 190, 0.78) 100%);
		box-shadow: 0 0 8rpx rgba(63, 143, 190, 0.2);
	}

	.node-dot {
		width: 18rpx;
		height: 18rpx;
		margin: -9rpx auto 0;
		border-radius: 50%;
		background: #fff4e4;
		border: 4rpx solid #8a6d3b;
		transition: all 0.22s ease;
	}

	.event-node.active .node-dot {
		width: 22rpx;
		height: 22rpx;
		margin-top: -11rpx;
		border-color: #3f8fbe;
		background: #fffdf7;
		box-shadow: 0 0 10rpx rgba(63, 143, 190, 0.24);
	}

	.timeline-warning-box {
		margin-bottom: 18rpx;
		padding: 20rpx 24rpx;
		border-radius: 18rpx;
		background: rgba(255, 243, 224, 0.92);
		border: 1rpx solid rgba(201, 126, 58, 0.18);
	}

	.timeline-warning-text {
		font-size: 25rpx;
		line-height: 1.7;
		color: #9a5b22;
		text-align: center;
	}

	.status-box,
	.empty-event-tip {
		min-height: 100rpx;
		display: flex;
		align-items: center;
		justify-content: center;
		text-align: center;
		border-radius: 18rpx;
		background: rgba(245, 236, 222, 0.7);
	}

	.empty-event-tip {
		padding: 32rpx 24rpx;
		font-size: 26rpx;
		font-weight: 600;
		color: #766252;
		line-height: 1.7;
		background: linear-gradient(180deg, rgba(250, 244, 233, 0.98) 0%, rgba(241, 231, 214, 0.94) 100%);
		border: 1rpx dashed rgba(138, 109, 59, 0.18);
		box-shadow: inset 0 0 0 1rpx rgba(255, 255, 255, 0.48);
	}

	.status-box-error {
		background: rgba(255, 235, 230, 0.9);
	}

	.nearest-event-box {
		padding: 22rpx;
	}

	.box-title {
		display: block;
		font-size: 28rpx;
		font-weight: 700;
		margin-bottom: 16rpx;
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
		font-weight: 600;
		color: #8a6d3b;
		background: rgba(255, 251, 244, 0.96);
	}

	.event-item {
		padding: 22rpx;
		border-radius: 18rpx;
		background: linear-gradient(180deg, #fffdf9 0%, #f6ecdf 100%);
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
		color: #7a6358;
	}

	.event-title,
	.detail-title {
		font-size: 30rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.event-title {
		display: block;
		margin-top: 0;
		line-height: 1.5;
	}

	.event-visibility.small {
		font-size: 20rpx;
		padding: 6rpx 10rpx;
		border-radius: 999rpx;
		background: #f6efe4;
		line-height: 1.2;
		flex-shrink: 0;
	}

	.event-visibility.visibility-clickable {
		background: rgba(138, 109, 59, 0.1);
		color: #8a6d3b;
	}

	.event-date,
	.detail-date,
	.detail-visibility,
	.detail-content {
		display: block;
		margin-top: 10rpx;
		font-size: 24rpx;
		line-height: 1.7;
	}

	.event-content {
		display: block;
		font-size: 24rpx;
		line-height: 1.7;
		max-height: 164rpx;
		overflow: hidden;
	}

	.event-content-wrap {
		position: relative;
		margin-top: 10rpx;
	}

	.event-content-fade {
		position: absolute;
		left: 0;
		right: 0;
		bottom: 0;
		height: 56rpx;
		background: linear-gradient(180deg, rgba(246, 236, 223, 0) 0%, rgba(246, 236, 223, 0.92) 72%, #f6ecdf 100%);
		pointer-events: none;
	}

	.floating-btns {
		position: fixed;
		right: 28rpx;
		bottom: 36rpx;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 20rpx;
		z-index: 20;
		padding-bottom: env(safe-area-inset-bottom);
	}

	.fab-item {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 6rpx;
	}

	.fab-label {
		font-size: 20rpx;
		color: #8a6d3b;
		font-weight: 600;
		text-align: center;
		line-height: 1;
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
		background: #faf8f3;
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
		font-weight: 700;
		color: #5d4037;
	}

	.share-popup-close {
		width: 52rpx;
		height: 52rpx;
		display: flex;
		align-items: center;
		justify-content: center;
		font-size: 40rpx;
		color: #9a7d63;
	}

	.share-popup-tabs {
		display: flex;
		margin-bottom: 20rpx;
		background: #efe4d1;
		border-radius: 999rpx;
		padding: 6rpx;
	}

	.share-popup-tab {
		flex: 1;
		text-align: center;
		padding: 14rpx;
		font-size: 24rpx;
		color: #7a6358;
		border-radius: 999rpx;
	}

	.share-popup-tab.active {
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #fff;
		font-weight: 600;
	}

	.share-list-container {
		flex: 1;
		overflow-y: auto;
		min-height: 200rpx;
	}

	.share-list-status {
		text-align: center;
		padding: 60rpx 0;
		font-size: 26rpx;
		color: #9a7d63;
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
		padding: 20rpx;
		background: #fdf8f0;
		border-radius: 16rpx;
		border: 1rpx solid rgba(138, 109, 59, 0.12);
	}

	.share-card-info {
		flex: 1;
		min-width: 0;
	}

	.share-card-title {
		font-size: 26rpx;
		font-weight: 600;
		color: #5d4037;
		display: block;
	}

	.share-card-meta {
		font-size: 22rpx;
		color: #9a7d63;
		margin-top: 6rpx;
		display: block;
	}

	.share-card-actions {
		flex-shrink: 0;
		display: flex;
		gap: 8rpx;
	}

	.share-card-btn {
		padding: 10rpx 20rpx;
		border-radius: 999rpx;
		font-size: 22rpx;
		border: 1rpx solid rgba(138, 109, 59, 0.15);
		background: rgba(255, 253, 249, 0.9);
		color: #8a6d3b;
	}

	.share-card-btn.view {
		border-color: rgba(138, 109, 59, 0.2);
	}

	.share-card-btn.edit {
		border-color: rgba(138, 109, 59, 0.2);
	}

	.share-card-btn.del {
		color: #c0392b;
		border-color: rgba(192, 57, 43, 0.2);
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
		color: #9a7d63;
		text-align: center;
	}

	.share-create-btn {
		padding: 20rpx 48rpx;
		border-radius: 999rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #fff;
		font-size: 28rpx;
		font-weight: 600;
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
		width: 540rpx;
		background: #faf8f3;
		border-radius: 22rpx;
		padding: 36rpx;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 20rpx;
	}

	.share-detail-header {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.share-detail-title {
		font-size: 30rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.share-detail-close {
		font-size: 40rpx;
		color: #9a7d63;
	}

	.share-detail-qrcode {
		width: 360rpx;
		height: 360rpx;
		border-radius: 12rpx;
	}

	.share-detail-loading {
		width: 360rpx;
		height: 360rpx;
		display: flex;
		align-items: center;
		justify-content: center;
		background: #f5ecde;
		border-radius: 12rpx;
		color: #9a7d63;
	}

	.share-detail-btn {
		padding: 16rpx 60rpx;
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #fff;
		border-radius: 999rpx;
		font-size: 28rpx;
		font-weight: 600;
	}

	.org-qrcode-overlay {
		position: fixed;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		background: rgba(0, 0, 0, 0.5);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 1000;
	}

	.org-qrcode-dialog {
		width: 500rpx;
		background: #fff;
		border-radius: 24rpx;
		padding: 40rpx 30rpx 30rpx;
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	.org-qrcode-header {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 16rpx;
	}

	.org-qrcode-title {
		font-size: 32rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.org-qrcode-close {
		font-size: 36rpx;
		color: #999;
		padding: 0 10rpx;
	}

	.org-qrcode-tip {
		font-size: 24rpx;
		color: #999;
		margin-bottom: 24rpx;
	}

	.org-qrcode-img {
		width: 320rpx;
		height: 320rpx;
	}

	.org-qrcode-loading {
		width: 320rpx;
		height: 320rpx;
		display: flex;
		align-items: center;
		justify-content: center;
		background: #f5f5f5;
		border-radius: 12rpx;
		color: #999;
		font-size: 26rpx;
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

	.detail-mask {
		position: fixed;
		left: 0;
		right: 0;
		top: 0;
		bottom: 0;
		padding: 26rpx;
		background: rgba(46, 33, 26, 0.42);
		display: flex;
		align-items: flex-end;
		z-index: 30;
	}

	.detail-panel {
		width: 100%;
		padding: 26rpx;
		border-radius: 28rpx;
	}

	.calendar-container{padding:16rpx 8rpx;background:rgba(255,251,244,0.96);border-radius:18rpx;margin-bottom:22rpx;}.calendar-header{display:flex;align-items:center;justify-content:space-between;padding:10rpx 12rpx 16rpx;}.calendar-nav{width:56rpx;height:56rpx;display:flex;align-items:center;justify-content:center;border-radius:50%;background:#f5ecde;}.calendar-nav:active{background:#e8d5b8;}.calendar-title{font-size:30rpx;font-weight:700;color:#5d4037;}.calendar-weekday-row{display:flex;padding:0 4rpx 8rpx;}.calendar-weekday{flex:1;text-align:center;font-size:22rpx;font-weight:600;color:#9a7d63;}.calendar-grid{display:flex;flex-wrap:wrap;}.calendar-day-cell{width:calc(100%/7);min-height:80rpx;padding:4rpx 2rpx 6rpx;box-sizing:border-box;border:1rpx solid rgba(138,109,59,0.06);display:flex;flex-direction:column;align-items:center;position:relative;}.calendar-day-cell.other-month{opacity:0.3;}.calendar-day-cell.is-today{background:rgba(138,109,59,0.06);}.calendar-day-num{font-size:22rpx;color:#5d4037;margin-bottom:4rpx;}.calendar-day-num.today-badge{background:#8a6d3b;color:#fff;width:36rpx;height:36rpx;line-height:36rpx;text-align:center;border-radius:50%;font-weight:700;font-size:20rpx;}.calendar-day-events{display:flex;flex-wrap:wrap;justify-content:center;gap:2rpx;}.calendar-event-dot{width:42rpx;height:42rpx;border-radius:50%;display:flex;align-items:center;justify-content:center;padding:5rpx;}.calendar-event-icon{width:100%;height:100%;}.calendar-phase-bars{position:absolute;bottom:1rpx;left:0;right:0;display:flex;flex-direction:column;gap:1rpx;padding:0 4rpx;box-sizing:border-box;}.calendar-phase-bar{height:3rpx;width:100%;border-radius:2rpx;opacity:0.7;}.calendar-mode-btn{display:inline-flex;align-items:center;background:rgba(138,109,59,0.06);}.calendar-mode-btn .uni-icons{color:#8a6d3b!important;}.calendar-mode-btn.active{background:linear-gradient(135deg,#8a6d3b,#6f5647);color:#fff;}.calendar-mode-btn.active .uni-icons{color:#ffffff!important;}
</style>
