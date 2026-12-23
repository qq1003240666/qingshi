<template>
	<view class="life-container">
		<h5-back-btn />
		<scroll-view class="page-scroll" scroll-y="true" :show-scrollbar="false">
			<view class="life-inner-wrapper">
				<!-- 头部信息 -->
				<view class="life-header vus-radius-22">
					<view
						v-if="showFollowEntry"
						class="life-follow-btn"
						:class="{ active: isTargetFollowed }"
						@click="followPickerVisible = true"
					>
						<uni-icons :type="isTargetFollowed ? 'star-filled' : 'star'" size="16" :color="isTargetFollowed ? '#fffaf3' : '#8a6d3b'"></uni-icons>
						<text class="life-follow-text">{{ isTargetFollowed ? '已收藏' : '收藏' }}</text>
					</view>
					<view class="avatar-name-box">
						<image class="avatar-img" :src="character.avatar_url || defaultAvatar" mode="aspectFill" @tap="previewCharacterAvatar"></image>
						<view class="header-copy">
							<view class="name-row">
								<text class="name vus-fw-700">{{ character.username || '未命名档案' }}</text>
								<text class="identity-badge">分享查看</text>
							</view>
							<view v-if="character.labels && character.labels.length" class="profile-label-list">
								<view v-for="(item, index) in character.labels" :key="`${item}-${index}`" class="profile-label-chip" :style="getProfileLabelStyle(index)">
									<text class="profile-label-text">{{ item }}</text>
								</view>
							</view>
						</view>
					</view>
					<text v-if="!shareHideAge" class="life-span">{{ lifeSpanText }}</text>
				</view>

				<!-- AI 提示 -->
				<view class="ai-hint-bar" @click="openAiAssistant">
					<image class="ai-hint-icon" src="/static/base/qingling.png" mode="aspectFit" />
					<text class="ai-hint-text vus-flex-1">问青灵，查找或梳理生涯经历</text>
					<uni-icons type="right" size="16" color="var(--vus-primary)" />
				</view>

				<!-- 分类筛选 -->
				<CareerEventSelector
					:available-event-type-options="availableEventTypeOptions"
					:active-filter-label="activeFilterLabel"
					:get-filter-tag-style="getFilterTagStyle"
					@select="setFilterLabel"
				/>

				<!-- 时间轴 -->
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
					:is-birthday-missing-for-edit="false"
					:loading="loading"
					:load-error="loadError"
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

				<!-- 日历视图 -->
				<view class="calendar-container vus-radius-18" v-show="isCalendarMode">
					<view class="calendar-header">
						<view class="calendar-nav" @click="changeCalendarMonth(-1)"><uni-icons type="left" size="18" color="var(--vus-primary)"></uni-icons></view>
						<text class="calendar-title vus-fw-700">{{ formatCareerYear(calendarYear) }}年{{ calendarMonth }}月</text>
						<view class="calendar-nav" @click="changeCalendarMonth(1)"><uni-icons type="right" size="18" color="var(--vus-primary)"></uni-icons></view>
					</view>
					<view class="calendar-weekday-row"><text v-for="wd in weekDays" :key="wd" class="calendar-weekday vus-text-center vus-fw-600">{{ wd }}</text></view>
					<view class="calendar-grid">
						<view v-for="(day, idx) in calendarDays" :key="idx" class="calendar-day-cell" :class="{ 'other-month': !day.isCurrentMonth, 'has-events': day.events.length > 0, 'is-today': day.isToday }">
							<text class="calendar-day-num" :class="{ 'today-badge': day.isToday }">{{ day.dayNum }}</text>
							<view v-if="day.phaseEvents && day.phaseEvents.length > 0" class="calendar-phase-bars"><view v-for="pe in day.phaseEvents" :key="pe.id" class="calendar-phase-bar" :style="{ background: getPhaseColor(pe) }"></view></view>
							<view class="calendar-day-events"><view v-for="evt in day.events" :key="evt.id" class="calendar-event-dot" :style="{ background: getEventDotColor(evt.label) }" @click="openExperienceDetail(evt)"><image class="calendar-event-icon" :src="getLabelIcon(evt.label)" mode="aspectFit"></image></view></view>
						</view>
					</view>
				</view>

				<!-- 事件列表 -->
				<view v-if="(filteredLifeExperiences.length || nearestExperiences.length) && (isCalendarMode || (currentLeftYear && currentLeftMonth))" class="nearest-event-box vus-radius-22">
					<text class="box-title vus-fw-700">
						{{ isCalendarMode ? `【${formatCareerYear(calendarYear)}年${calendarMonth}月】事件列表` : (currentGranularity === 1 ? `【${formatCareerYear(currentLeftYear)}年${currentLeftMonth}月】事件列表` : `【${formatCareerYear(nearest5YearScale)}年】事件列表`) }}
					</text>
					<view v-if="nearestExperiences.length" class="event-list">
						<template v-for="(experience, index) in nearestExperiences" :key="experience.id">
							<view v-if="index === firstPhaseEventIndex && firstPhaseEventIndex > 0" class="event-group-divider">
								<text class="event-group-divider-text vus-fw-600">阶段事件</text>
							</view>
							<view class="event-item vus-radius-18" @click="openExperienceDetail(experience)">
								<view class="event-top-row">
									<view class="event-title-row">
										<text class="event-title vus-fw-700" user-select>{{ experience.title }}</text>
										<view class="event-label-row compact" :style="getCompactLabelStyle(experience.label)">
											<image class="event-label-icon" :src="getLabelIcon(experience.label)" mode="aspectFit"></image>
											<text class="event-label-name">{{ getLabelText(experience.label) }}</text>
										</view>
									</view>
								</view>
								<text class="event-date vus-lh-1-7" user-select>{{ getExperienceDateDesc(experience) }}</text>
								<view class="event-content-wrap">
									<text class="event-content vus-lh-1-7" user-select>{{ experience.content || '暂无内容' }}</text>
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
		<AiFloatingAssistant hide-trigger ref="aiAssistantRef" />
	</view>

	<!-- 收藏面板：分组 + 备注（可空）；已收藏时可换分组、取消关注 -->
	<FollowGroupPicker
		v-model:visible="followPickerVisible"
		:target-uid="targetUid"
		:target-name="character.username"
	/>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, provide, ref, watch } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import { APP_CONFIG } from '@/config/app'
import FollowGroupPicker from '@/components/follow-group-picker/follow-group-picker.vue'
import { followState, loadFollowCache } from '@/utils/followCache'
import { addHistoryMonths, calculateTimelineAge } from '@/utils/historyDate'
import { useCareerDateTools } from './useCareerDateTools.js'
import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerLabelOpaqueBg, getCareerPhaseColor, formatCareerDate, formatCareerYear } from './useCareerDisplay.js'
import { useCareerTimelineScroll2 } from './useCareerTimelineScroll2.js'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import CareerTimeline from './components/CareerTimeline.vue'
import CareerEventSelector from './components/CareerEventSelector.vue'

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
const instance = getCurrentInstance()
const screenWidth = uni.getSystemInfoSync().windowWidth
const rpxToPxRatio = screenWidth / 750
const defaultTimelineViewportWidth = Math.max(screenWidth - 80 * rpxToPxRatio, 0)

const timelineViewportWidth = ref(defaultTimelineViewportWidth)
const careerTimelineRef = ref(null)
const isDragging = ref(false)
const scrollEndTimer = ref(null)
const scrollIntoViewId = ref('')
const isArrowClicking = ref(false)

const aiAssistantRef = ref(null)

function openAiAssistant() {
	aiAssistantRef.value?.openChat('你正在查看分享生涯，可以问我"分析一下他的经历""帮我看看他的工作经历"等～')
}

const shareId = ref('')
const targetUid = ref('')
const targetNickname = ref('')
// 组织分享以 org_ 前缀识别（share_career.uid 存组织 ID，不新增字段）
const isOrganizationMode = computed(() => String(targetUid.value || '').startsWith('org_'))
// 收藏入口：仅登录用户、非组织分享、非本人时显示
const followPickerVisible = ref(false)
const myUid = ref(String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim())
const hasAccessToken = String(uni.getStorageSync(APP_CONFIG.storageKeys.accessToken) || '').trim()
const showFollowEntry = computed(() => {
	const safeTargetUid = String(targetUid.value || '').trim()
	if (!hasAccessToken || !safeTargetUid || isOrganizationMode.value) {
		return false
	}
	return safeTargetUid !== String(myUid.value || '').trim()
})
const isTargetFollowed = computed(() => {
	const safeTargetUid = String(targetUid.value || '').trim()
	if (!safeTargetUid) {
		return false
	}
	return followState.value.items.some(item => String(item.target_uid || '').trim() === safeTargetUid)
})
const shareHideAge = ref(false)
const shareTimeRange = ref({})
const loading = ref(true)
const loadError = ref('')
const lifeExperiences = ref([])
const rawCharacter = ref({ username: '', avatar_url: '', introduction: '', birthday: '', deathday: '' })

provide('aiPageContext', computed(() => ({
	page: 'shareView',
	share_id: shareId.value,
	target_uid: targetUid.value,
	target_nickname: targetNickname.value,
})))

const character = ref({ username: '', avatar_url: '', introduction: '', labels: [], birthday: '', deathday: '', isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0 })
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
const granularityOptions = ref([{ label: '5年/屏幕宽度', value: 5 }, { label: '1年/屏幕宽度', value: 1 }])
const granularityIndex = ref(1)
const activeFilterLabel = ref('')
const isCalendarMode = ref(false)
const calendarYear = ref(new Date().getFullYear())
const calendarMonth = ref(new Date().getMonth() + 1)

const weekDays = ['一', '二', '三', '四', '五', '六', '日']
const eventTypeOptions = CAREER_EVENT_TYPE_OPTIONS

const currentGranularity = computed(() => granularityOptions.value[granularityIndex.value].value)

const availableEventTypeOptions = computed(() => {
	const labelSet = new Set(lifeExperiences.value.map(item => item.label || 'record'))
	return eventTypeOptions.filter(item => labelSet.has(item.value))
})

const filteredLifeExperiences = computed(() => {
	return lifeExperiences.value.filter(experience => {
		if (!activeFilterLabel.value) return true
		return (experience.label || 'record') === activeFilterLabel.value
	})
})

const currentAge = computed(() => calculateTimelineAge(
	character.value.birthday, currentLeftYear.value, currentLeftMonth.value, character.value.deathday
))
const currentAgeLabel = computed(() => shareHideAge.value ? '' : `${Math.max(currentAge.value, 0)}岁`)
const lifeSpanText = computed(() => {
	if (isOrganizationMode.value) {
		if (!character.value.birthday) return '暂无组织成立时间'
		return `组织成立：${formatCareerDate(character.value.birthday)}`
	}
	if (!character.value.birthday) return '暂无时间信息'
	return `${formatCareerDate(character.value.birthday)} - ${character.value.isDead ? formatCareerDate(character.value.deathday) : '至今'}（${character.value.isDead ? '享年' : '年龄'}${character.value.age}岁）`
})
const firstPhaseEventIndex = computed(() => nearestExperiences.value.findIndex(item => !!item?.is_phase_event))

const { parseDate, toDateNumber, getTotalMonthsBetweenDates, addMonthsToDate, calculateAge, addYearsToDate, getCurrentDateStr } = useCareerDateTools()

const monthUnitWidth = computed(() => timelineViewportWidth.value / (currentGranularity.value * 12))
const timelineStartDate = computed(() => {
	if (shareTimeRange.value.start_time) return shareTimeRange.value.start_time
	const bd = parseDate(character.value.birthday || '')
	if (!bd.year || !bd.month) return ''
	return `${bd.year}-${String(bd.month).padStart(2, '0')}-01`
})
const timelineEndDate = computed(() => {
	if (shareTimeRange.value.end_time) {
		const d = parseDate(shareTimeRange.value.end_time)
		return `${d.year}-${String(d.month || 12).padStart(2, '0')}-01`
	}
	if (!character.value.endYear || !character.value.endMonth) return ''
	return `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
})
const totalTimelineMonths = computed(() => {
	if (!timelineStartDate.value || !timelineEndDate.value) return 0
	return getTotalMonthsBetweenDates(timelineStartDate.value, timelineEndDate.value)
})
const timelineWidth = computed(() => totalTimelineMonths.value * monthUnitWidth.value)
const blankSpace = computed(() => timelineViewportWidth.value / 2)
const timelineOuterWidth = computed(() => timelineWidth.value + 2 * blankSpace.value)
const rulerYears = computed(() => {
	const years = []
	if (!timelineStartDate.value) return years
	for (let m = 0; m <= totalTimelineMonths.value; m++) {
		const d = addMonthsToDate(timelineStartDate.value, m)
		if (!d.year || !d.month) continue
		if (m === 0 || Number(d.month) === 1) years.push(Number(d.year))
	}
	return [...new Set(years)]
})
const monthRulerList = computed(() => {
	if (!timelineStartDate.value) return []
	const list = []
	for (let m = 0; m <= totalTimelineMonths.value; m++) {
		const d = addMonthsToDate(timelineStartDate.value, m)
		if (!d.year || !d.month) continue
		list.push({ key: `${d.year}-${d.month}`, year: Number(d.year), month: Number(d.month), monthOffset: m, left: m * monthUnitWidth.value })
	}
	return currentGranularity.value === 1 ? list : []
})
const groupedExperiences = computed(() => {
	const map = {}
	filteredLifeExperiences.value.filter(e => !e.is_phase_event).forEach(e => {
		const dk = getDateGroupKey(e.date)
		if (!map[dk]) map[dk] = { dateKey: dk, experiences: [] }
		map[dk].experiences.push(e)
	})
	return Object.values(map).sort((a, b) => toDateNumber(a.dateKey) - toDateNumber(b.dateKey))
})
// 中心光标最近的事件节点：随滚动实时变化，只放大距离中心最近的那一个
const nearestEventDateKey = computed(() => {
	const groupList = groupedExperiences.value
	if (groupList.length === 0 || monthUnitWidth.value <= 0) return ''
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

const calendarMonthEvents = computed(() => {
	const y = calendarYear.value; const m = calendarMonth.value
	return filteredLifeExperiences.value.filter(exp => {
		if (exp.is_phase_event) return false
		return getYearFromDate(exp.date) === y && getMonthFromDate(exp.date) === m
	})
})
const calendarMonthPhaseEvents = computed(() => {
	const y = calendarYear.value; const m = calendarMonth.value
	const range = getMonthRangeNumber(y, m)
	return filteredLifeExperiences.value.filter(exp => {
		if (!exp.is_phase_event || !exp.start_date) return false
		const phaseStart = toDateNumber(exp.start_date)
		const phaseEnd = toDateNumber(exp.end_date) || phaseStart
		if (!phaseStart) return false
		return !(range.end < phaseStart || range.start > phaseEnd)
	})
})
const calendarDays = computed(() => {
	const y = calendarYear.value; const m = calendarMonth.value
	const fd = createCalendarDate(y, m - 1, 1); const dim = createCalendarDate(y, m, 0).getDate()
	let sd = fd.getDay(); if (sd === 0) sd = 7; sd -= 1
	const today = new Date()
	const tk = today.getFullYear() + '-' + String(today.getMonth() + 1).padStart(2, '0') + '-' + String(today.getDate()).padStart(2, '0')
	const days = []
	const pl = createCalendarDate(y, m - 1, 0).getDate()
	for (let i = sd - 1; i >= 0; i--) days.push({ dayNum: pl - i, isCurrentMonth: false, isToday: false, events: [], phaseEvents: [] })
	for (let d = 1; d <= dim; d++) {
		const dk = y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0')
		// 只有年份的事件（如 "-551"）归到 1 日，保证日历中可见
		const de = calendarMonthEvents.value.filter(evt => (parseDate(evt.date).day || 1) === d)
		const dayNumber = y * 10000 + m * 100 + d
		const dp = calendarMonthPhaseEvents.value.filter(pe => {
			const phaseStart = toDateNumber(pe.start_date)
			const phaseEnd = toDateNumber(pe.end_date) || phaseStart
			return dayNumber >= phaseStart && dayNumber <= phaseEnd
		})
		days.push({ dayNum: d, isCurrentMonth: true, isToday: dk === tk, events: de, phaseEvents: dp })
	}
	while (days.length < 42) { const pad = days.length - sd - dim + 1; days.push({ dayNum: pad, isCurrentMonth: false, isToday: false, events: [], phaseEvents: [] }) }
	return days
})

function getYearFromDate(d) { return parseDate(d).year || 0 }
// 只有年份的事件按 1 月处理，保证时间轴与日历中可见
function getMonthFromDate(d) { return parseDate(d).month || 1 }
function getDateGroupKey(d) {
	const { year, month, day } = parseDate(d)
	const yearText = String(year)
	const monthText = String(month || 1).padStart(2, '0')
	const dayText = String(day || 1).padStart(2, '0')
	// 按月视图按“日”分组，让同月不同日期的事件在月份宽度内按日期分散显示；按年视图仍按月聚合
	if (currentGranularity.value === 1 && day) return `${yearText}-${monthText}-${dayText}`
	return `${yearText}-${monthText}`
}
function getLabelText(l) { return getCareerLabelText(l) }
function getLabelIcon(l) { return getCareerLabelIcon(l) }
function getPhaseColor(p) { return getCareerPhaseColor(p) }
function getFilterTagStyle(label, active) { const t = getCareerLabelTheme(label); return active ? { background: t.softBg, borderColor: t.border } : {} }
function getNodeIconStyle(label) { const t = getCareerLabelTheme(label); return { background: getCareerLabelOpaqueBg(label), borderColor: t.primary, boxShadow: `0 4rpx 10rpx ${t.glow}` } }
function getCompactLabelStyle(label) { const t = getCareerLabelTheme(label); return { background: t.softBg, border: `1rpx solid ${t.border}` } }
function getEventDotColor(label) { return getCareerLabelTheme(label).primary }
function isActiveYearMark(year) { if (!year) return false; return Number(year) === Number(currentGranularity.value === 1 ? currentLeftYear.value : nearest5YearScale.value) }
function isActiveMonthMark(mi) { if (!mi || currentGranularity.value !== 1) return false; return Number(mi.year) === Number(currentLeftYear.value) && Number(mi.month) === Number(currentLeftMonth.value) }
function isActiveEventNode(g) {
	if (!g?.dateKey) return false
	return g.dateKey === nearestEventDateKey.value
}
function getYearRulerLeft(year) {
	if (!timelineStartDate.value || !year) return 0
	for (let m = 0; m < totalTimelineMonths.value; m++) {
		const d = addMonthsToDate(timelineStartDate.value, m)
		if (Number(d.year) === Number(year) && (m === 0 || Number(d.month) === 1)) return m * monthUnitWidth.value
	}
	return 0
}
function getExperienceNodeLeft(dk) {
	if (!timelineStartDate.value || !dk) return 0
	const { year: yearNumber, month: monthNumber, day } = parseDate(dk)
	const monthOffset = getTotalMonthsBetweenDates(timelineStartDate.value, `${yearNumber}-${String(monthNumber || 1).padStart(2, '0')}-01`)
	if (!day) return monthOffset * monthUnitWidth.value
	// 同一月内按日期在月份宽度内偏移，避免所有事件都堆在月份起点
	const daysInMonth = createCalendarDate(yearNumber, monthNumber || 1, 0).getDate()
	const dayRatio = daysInMonth > 1 ? (day - 1) / daysInMonth : 0
	return (monthOffset + dayRatio) * monthUnitWidth.value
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
function isPhaseEventInMonth(exp, year, month) {
	const phaseStart = toDateNumber(exp.start_date)
	const phaseEnd = toDateNumber(exp.end_date) || phaseStart
	if (!phaseStart) return false
	const range = getMonthRangeNumber(year, month)
	return !(range.end < phaseStart || range.start > phaseEnd)
}
function getExperienceDateDesc(exp) {
	if (!exp) return '暂无日期信息'
	if (exp.is_phase_event) return `${formatCareerDate(exp.start_date)} - ${formatCareerDate(exp.end_date)}`
	return formatCareerDate(exp.date)
}
function setFilterLabel(label) {
	activeFilterLabel.value = label
	processPhaseExperiences()
	calculateNearestExperiences()
}

function processPhaseExperiences() {
	if (!character.value.birthday || filteredLifeExperiences.value.length === 0) { processedPhaseExperiences.value = []; return }
	const phaseExps = filteredLifeExperiences.value.filter(e => e.is_phase_event && e.start_date && e.end_date).sort((a, b) => toDateNumber(a.start_date) - toDateNumber(b.start_date))
	const ph = CONSTS.PHASE_EVENT_HEIGHT * rpxToPxRatio, pg = CONSTS.PHASE_EVENT_GAP * rpxToPxRatio, bt = CONSTS.PHASE_EVENT_BASE_TOP * rpxToPxRatio
	const occ = []
	const tss = String(timelineStartDate.value || '').trim()
	if (!tss) { processedPhaseExperiences.value = []; return }
	processedPhaseExperiences.value = phaseExps.map(exp => {
		const sm = getTotalMonthsBetweenDates(tss, exp.start_date), em = getTotalMonthsBetweenDates(tss, exp.end_date)
		const left = sm * monthUnitWidth.value
		const width = Math.max((em - sm) * monthUnitWidth.value, monthUnitWidth.value)
		let top = bt, zi = 1, oc = 0
		for (const o of occ) {
			if (!(em <= o.startMonths || sm >= o.endMonths)) {
				oc++
				if (oc < CONSTS.MAX_PHASE_EVENT_LAYER) { top = bt - (oc * (ph + pg)); zi = oc + 1 }
			}
		}
		// 同一时间超过 MAX_PHASE_EVENT_LAYER 个阶段事件，多余的不显示
		if (oc >= CONSTS.MAX_PHASE_EVENT_LAYER) return null
		occ.push({ startMonths: sm, endMonths: em, top, height: ph })
		return { ...exp, left, width, top, zIndex: zi, label: exp.label || 'record' }
	}).filter(Boolean)
}
function isExperienceInCurrentRange(exp) {
	if (isCalendarMode.value) {
		if (exp.is_phase_event) return isPhaseEventInMonth(exp, calendarYear.value, calendarMonth.value)
		return getYearFromDate(exp.date) === calendarYear.value && getMonthFromDate(exp.date) === calendarMonth.value
	}
	if (exp.is_phase_event) {
		return isPhaseEventInMonth(exp, currentLeftYear.value, currentLeftMonth.value)
	}
	const ey = getYearFromDate(exp.date), em = getMonthFromDate(exp.date)
	if (currentGranularity.value === 1) return ey === currentLeftYear.value && em === currentLeftMonth.value
	return ey === nearest5YearScale.value
}
function calculateNearestExperiences() {
	if (filteredLifeExperiences.value.length === 0) { nearestExperiences.value = []; return }
	nearestExperiences.value = filteredLifeExperiences.value.filter(isExperienceInCurrentRange)
		.sort((a, b) => {
			const aIsPhase = !!a?.is_phase_event, bIsPhase = !!b?.is_phase_event
			if (aIsPhase !== bIsPhase) return aIsPhase ? 1 : -1
			return toDateNumber(a?.start_date || a?.date) - toDateNumber(b?.start_date || b?.date)
		})
}

const { onTimelineScroll, onScrollTouchStart, onScrollTouchEnd, scrollToTargetYear, changeYear, onDateChange } = useCareerTimelineScroll2({
	instance,
	scrollViewRef: careerTimelineRef,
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
})

// 用户拖动时间轴时实时记录滚动位置，供最近节点判定使用
function handleTimelineScroll(event) {
	timelineScrollLeft.value = Number(event?.detail?.scrollLeft || 0)
	onTimelineScroll(event)
}

async function previewCharacterAvatar() {
	const avatarUrl = character.value.avatar_url || defaultAvatar
	await previewCachedImageUrls({ current: avatarUrl, urls: [avatarUrl] })
}
function openExperienceDetail(experience) {
	const safeExperience = experience || {}
	uni.setStorageSync('careerCurrentEventData', safeExperience)
	const targetQuery = isOrganizationMode.value
		? `org_id=${encodeURIComponent(targetUid.value)}&type=organization`
		: `uid=${encodeURIComponent(targetUid.value)}`
	uni.navigateTo({ url: `/pages/career/sub/eventDetail?event_id=${safeExperience.id || safeExperience.event_id || ''}&${targetQuery}&readonly=1&share_id=${encodeURIComponent(shareId.value)}` })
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
	return { background: palette.background, color: palette.color, border: `1rpx solid ${palette.border}` }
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

function switchGranularity(index) {
	if (!isCalendarMode.value && granularityIndex.value === index) return
	isCalendarMode.value = false
	granularityIndex.value = index
	nextTick(() => { processPhaseExperiences(); scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value); calculateNearestExperiences() })
}
function toggleCalendarMode() {
	if (!isCalendarMode.value) { calendarYear.value = currentLeftYear.value || new Date().getFullYear(); calendarMonth.value = currentLeftMonth.value || (new Date().getMonth() + 1) }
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

function buildFallbackBirthday() {
	const eventStartDates = lifeExperiences.value.map(item => item.start_date).filter(Boolean).sort()
	return eventStartDates[0] || getCurrentDateStr()
}
function initCharacterInfo() {
	const birthday = rawCharacter.value.birthday || buildFallbackBirthday()
	const origDeath = rawCharacter.value.deathday || ''
	character.value = { username: rawCharacter.value.username || '未命名档案', avatar_url: rawCharacter.value.avatar_url || defaultAvatar, introduction: rawCharacter.value.introduction || '', labels: Array.isArray(rawCharacter.value.labels) ? rawCharacter.value.labels : [], birthday, deathday: origDeath, isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0, entity_type: String(rawCharacter.value.entity_type || ''), org_id: String(rawCharacter.value.org_id || '') }
	const bd = parseDate(birthday)
	character.value.birthYear = bd.year; character.value.birthMonth = bd.month || 1
	if (origDeath) {
		character.value.isDead = true; character.value.age = calculateAge(birthday, origDeath)
		const dd = parseDate(origDeath); character.value.deathYear = dd.year; character.value.deathMonth = dd.month || 1
		const ce = addMonthsToDate(origDeath, 1); character.value.endYear = ce.year; character.value.endMonth = ce.month
	} else {
		const today = getCurrentDateStr(); const ca = calculateAge(birthday, today)
		const isOrganization = character.value.entity_type === 'organization'
		if (ca <= CONSTS.MAX_AGE || isOrganization) {
			character.value.isDead = false; character.value.age = ca; character.value.deathday = today
			const dd = parseDate(today); character.value.deathYear = dd.year; character.value.deathMonth = dd.month || 1
			const ce = addMonthsToDate(today, 1); character.value.endYear = ce.year; character.value.endMonth = ce.month
		} else {
			character.value.isDead = true; character.value.age = CONSTS.MAX_AGE
			const ad = addYearsToDate(birthday, CONSTS.MAX_AGE); character.value.deathday = ad
			const dd = parseDate(ad); character.value.deathYear = dd.year; character.value.deathMonth = dd.month || 1
			const ce = addMonthsToDate(ad, 1); character.value.endYear = ce.year; character.value.endMonth = ce.month
		}
	}
	startDate.value = character.value.birthday
	endDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
	// endYear / endMonth 是标尺右侧留白。首屏选中今天或生涯结束所在的月份。
	currentLeftYear.value = character.value.deathYear; currentLeftMonth.value = character.value.deathMonth
	currentDate.value = `${character.value.deathYear}-${String(character.value.deathMonth).padStart(2, '0')}-01`
	nearest5YearScale.value = character.value.deathYear
	scrollLeftValue.value = 0
	processPhaseExperiences()
	calculateNearestExperiences()
}

onLoad(async options => {
	const sid = options?.share_id || options?.scene || ''
	shareId.value = sid
	if (!sid) { loadError.value = '缺少分享参数'; loading.value = false; return }
	loading.value = true
	try {
		const res = await httpRequest('/get_shared_career', { share_id: shareId.value }, { method: 'POST', needToken: false, autoRefresh: false, showErrorToast: false })
		if (res?.code === 200 && res.data) {
			const si = res.data.share_info || {}
			shareHideAge.value = !!si.hide_age
			shareTimeRange.value = si.time_range || {}
			targetUid.value = si.uid || ''
			if (String(targetUid.value).startsWith('org_')) {
				const orgProfile = await getOrgInfo(targetUid.value).catch(() => null)
				if (orgProfile?.org_id) {
					rawCharacter.value = {
						username: orgProfile.org_name || '未命名组织',
						avatar_url: orgProfile.avatar_display_url || orgProfile.avatar || defaultAvatar,
						introduction: orgProfile.introduction || '',
						labels: Array.isArray(orgProfile.label) ? orgProfile.label : [],
						birthday: orgProfile.establishday || '',
						deathday: ''
					}
					targetNickname.value = orgProfile.org_name || ''
				}
			} else {
				const cached = getCachedUser(targetUid.value)
				const ui = (cached && cached.uid) ? cached : (await getUserinfo(targetUid.value).catch(() => ({})))
				rawCharacter.value = {
					username: ui.nickname || '未命名', avatar_url: ui.avatar_display_url || ui.avatar || defaultAvatar,
					introduction: ui.bio || '', labels: Array.isArray(ui.label) ? ui.label : [],
					birthday: ui.birthday || '', deathday: ui.deathday || ''
				}
				targetNickname.value = ui.nickname || ''
			}
			// 登录用户查看他人分享页时预热收藏状态，用于右上角按钮展示
			if (showFollowEntry.value) {
				loadFollowCache().catch(() => {})
			}
			const events = (res.data.events || []).map(evt => ({
				id: evt.event_id, date: evt.start_date || evt.date || '', start_date: evt.start_date || '', end_date: evt.end_date || '',
				is_phase_event: !!(evt.is_phase_event || evt.is_Stage), label: evt.event_tag || evt.label || 'record',
				title: evt.title || '无标题', content: evt.content || ''
			}))
			lifeExperiences.value = events
			initCharacterInfo()
			await nextTick()
			await syncTimelineViewportWidth()
			processPhaseExperiences()
			calculateNearestExperiences()
		} else { loadError.value = res?.message || '分享不存在或已删除' }
	} catch (e) { loadError.value = '加载失败' } finally { loading.value = false }
})

function handleAiScrollToDate(data) {
	if (!data || !data.year) return
	scrollToTargetYear(data.year, data.month || 1)
}

onShow(() => {
	uni.$on('ai-scroll-to-date', handleAiScrollToDate)
})

onUnload(() => {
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

.life-header {
	/* 浅色暖纸 Hero：与人物生涯页保持一致的色系，只靠光影拉层次 */
	background:
		radial-gradient(120% 70% at 50% -6%, #fffefb 0%, rgba(255, 254, 251, 0) 62%),
		linear-gradient(160deg, #fffdf8 0%, #f9f1e4 58%, #f3e8d7 100%);
	border: 1rpx solid rgba(138, 109, 59, 0.16);
	border-radius: 28rpx;
	box-shadow: 0 2rpx 4rpx rgba(93, 64, 55, 0.05), 0 18rpx 40rpx -14rpx rgba(93, 64, 55, 0.2), inset 0 1rpx 0 rgba(255, 255, 255, 0.9);
	padding: 32rpx 28rpx 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	text-align: center;
	position: relative;
}
.life-follow-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	z-index: 2;
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.18);
}
.life-follow-btn.active {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	border-color: transparent;
}
.life-follow-text {
	font-size: 22rpx;
	line-height: 1;
	color: #6f5647;
}
.life-follow-btn.active .life-follow-text {
	color: #fffaf3;
	font-weight: 600;
}
.life-follow-btn:active {
	opacity: 0.88;
}
.avatar-name-box {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 18rpx;
}
.avatar-img {
	width: 124rpx;
	height: 124rpx;
	border-radius: 50%;
	border: 3rpx solid #fffdf8;
	background: #ede2d2;
	flex-shrink: 0;
	box-shadow: 0 0 0 1rpx rgba(138, 109, 59, 0.22), 0 0 0 7rpx rgba(138, 109, 59, 0.06), 0 10rpx 22rpx rgba(93, 64, 55, 0.16);
}
.header-copy {
	display: flex;
	flex-direction: column;
	align-items: center;
	min-width: 0;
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
	color: var(--vus-text-title);
	letter-spacing: 0.04em;
}
.identity-badge {
	font-size: 22rpx;
	line-height: 1;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 1rpx solid rgba(138, 109, 59, 0.18);
	color: var(--vus-primary-dark);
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
	box-shadow: 0 4rpx 10rpx rgba(104, 78, 56, 0.06);
}
.profile-label-text {
	font-size: 22rpx;
	font-weight: 600;
	line-height: 1.3;
}
.life-span {
	display: block;
	margin-top: 18rpx;
	font-size: 24rpx;
	text-align: center;
	color: var(--vus-text-muted);
	letter-spacing: 0.06em;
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

.calendar-container {
	padding: 16rpx 8rpx;
	margin-bottom: 22rpx;
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	box-shadow: var(--vus-shadow-base);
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
	width: calc(100%/7);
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
	text-align: center;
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
	color: var(--vus-primary-dark);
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
	background: linear-gradient(90deg, rgba(138,109,59,0), rgba(138,109,59,0.32), rgba(138,109,59,0));
}
.event-group-divider-text {
	position: relative;
	padding: 0 18rpx;
	font-size: 22rpx;
	color: var(--vus-primary);
	background: rgba(255,251,244,0.96);
}
.event-item {
	padding: 22rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, var(--vus-bg-panel) 100%);
	border: 1rpx solid rgba(138,109,59,0.1);
}
.event-top-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}
.event-title-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex: 1;
	min-width: 0;
	flex-wrap: wrap;
}
.event-label-row.compact {
	padding: 6rpx 12rpx;
	border-radius: 999rpx;
	background: #f3eadc;
	flex-shrink: 0;
	display: flex;
	align-items: center;
	gap: 6rpx;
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
	line-height: 1.5;
}
.event-date {
	display: block;
	margin-top: 10rpx;
	font-size: 24rpx;
	color: var(--vus-text-muted);
}
.event-content-wrap {
	position: relative;
	margin-top: 10rpx;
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
.empty-event-tip {
	padding: 32rpx 24rpx;
	font-size: 26rpx;
	color: #766252;
	line-height: 1.7;
	background: linear-gradient(180deg, rgba(250,244,233,0.98) 0%, rgba(241,231,214,0.94) 100%);
	border: 1rpx dashed rgba(138,109,59,0.18);
	border-radius: 18rpx;
}
/* #ifdef H5 */
@media screen and (max-width: 767px) {
	.life-container {
		min-height: 0;
	}

	.page-scroll {
		height: calc(100vh - var(--window-top, 0px) - var(--window-bottom, 0px));
	}
}

@media screen and (min-width: 768px) {
	.life-container {
		width: 100%;
	}

	.life-inner-wrapper {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 96px;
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
}
/* #endif */
</style>
