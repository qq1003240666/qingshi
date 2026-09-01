<template>
	<view class="life-container">
		<scroll-view class="page-scroll" scroll-y="true" show-scrollbar="false">
			<view class="life-inner-wrapper">
				<view class="life-header">
					<view class="avatar-name-box">
						<image class="avatar-img" :src="character.avatar_url || defaultAvatar" mode="aspectFill" @tap="previewCharacterAvatar"></image>
						<view class="header-copy">
							<view class="name-row">
								<text class="name">{{ character.username || '未命名档案' }}</text>
								<text class="identity-badge">分享查看</text>
							</view>
							<text v-if="character.introduction" class="intro-text" user-select>{{ character.introduction }}</text>
							<view v-if="character.labels && character.labels.length" class="profile-label-list">
								<view v-for="(item, index) in character.labels" :key="`${item}-${index}`" class="profile-label-chip" :style="getProfileLabelStyle(index)">
									<text class="profile-label-text">{{ item }}</text>
								</view>
							</view>
						</view>
					</view>
					<text v-if="!shareHideAge" class="life-span">{{ lifeSpanText }}</text>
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
						<view v-if="!shareHideAge" class="age-arrow-group">
							<uni-icons type="left" size="20" color="#ffffff" @click="changeYear(-1)"></uni-icons>
							<text class="age-label">{{ currentAgeLabel }}</text>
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
							<uni-icons type="calendar" size="16" color="#8a6d3b"></uni-icons>
							<text class="calendar-mode-text">日历</text>
						</view>
						<view class="granularity-tabs">
							<view class="tab-btn" :class="{ active: granularityIndex === 1 }" @click="switchGranularity(1)">按月</view>
							<view class="tab-btn" :class="{ active: granularityIndex === 0 }" @click="switchGranularity(0)">按年</view>
						</view>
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
		<AiFloatingAssistant ref="aiAssistantRef" />
	</view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, provide, ref } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { useCareerDateTools } from './useCareerDateTools'
import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerPhaseColor, formatCareerDate } from './useCareerDisplay'
import { useCareerTimelineScroll2 } from './useCareerTimelineScroll2'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const CONSTS = {
	SCROLL_DEBOUNCE_TIME: 5, SCROLL_TIMEOUT_DELAY: 50, MAX_AGE: 120,
	PHASE_EVENT_HEIGHT: 20, PHASE_EVENT_GAP: 8, PHASE_EVENT_BASE_TOP: 120, MAX_PHASE_EVENT_LAYER: 3
}

const defaultAvatar = '/static/navigationbar/profile.png'
const instance = getCurrentInstance()
const screenWidth = uni.getSystemInfoSync().windowWidth
const rpxToPxRatio = screenWidth / 750
const defaultTimelineViewportWidth = Math.max(screenWidth - 80 * rpxToPxRatio, 0)

const timelineViewportWidth = ref(defaultTimelineViewportWidth)
const scrollViewRef = ref(null)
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
const isBirthdayMissingForEdit = computed(() => !String(rawCharacter.value.birthday || '').trim())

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

const currentAge = computed(() => {
	if (!currentLeftYear.value || !character.value.birthYear) return 0
	return currentLeftYear.value - character.value.birthYear
})
const currentAgeLabel = computed(() => `${Math.max(currentAge.value, 0)}岁`)
const lifeSpanText = computed(() => {
	if (!character.value.birthday) return '暂无时间信息'
	return `${formatCareerDate(character.value.birthday)} - ${character.value.isDead ? formatCareerDate(character.value.deathday) : '至今'}（${character.value.isDead ? '享年' : '年龄'}${character.value.age}岁）`
})
const firstPhaseEventIndex = computed(() => nearestExperiences.value.findIndex(item => !!item?.is_phase_event))

const { parseDate, getTotalMonthsBetweenDates, addMonthsToDate, calculateAge, addYearsToDate, getCurrentDateStr } = useCareerDateTools()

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
	return Object.values(map).sort((a, b) => a.dateKey.localeCompare(b.dateKey))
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
	const ms = new Date(y, m - 1, 1); const me = new Date(y, m, 0, 23, 59, 59)
	return filteredLifeExperiences.value.filter(exp => {
		if (!exp.is_phase_event || !exp.start_date) return false
		const ps = new Date(exp.start_date); const pe = new Date(exp.end_date || exp.start_date)
		return ps <= me && pe >= ms
	})
})
const calendarDays = computed(() => {
	const y = calendarYear.value; const m = calendarMonth.value
	const fd = new Date(y, m - 1, 1); const dim = new Date(y, m, 0).getDate()
	let sd = fd.getDay(); if (sd === 0) sd = 7; sd -= 1
	const today = new Date()
	const tk = today.getFullYear() + '-' + String(today.getMonth() + 1).padStart(2, '0') + '-' + String(today.getDate()).padStart(2, '0')
	const days = []
	const pl = new Date(y, m - 1, 0).getDate()
	for (let i = sd - 1; i >= 0; i--) days.push({ dayNum: pl - i, isCurrentMonth: false, isToday: false, events: [], phaseEvents: [] })
	for (let d = 1; d <= dim; d++) {
		const dk = y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0')
		const de = calendarMonthEvents.value.filter(evt => String(evt.date || '').trim() === dk)
		const dd = new Date(y, m - 1, d)
		const dp = calendarMonthPhaseEvents.value.filter(pe => { const ps = new Date(pe.start_date); const peDate = new Date(pe.end_date || pe.start_date); return dd >= ps && dd <= peDate })
		days.push({ dayNum: d, isCurrentMonth: true, isToday: dk === tk, events: de, phaseEvents: dp })
	}
	while (days.length < 42) { const pad = days.length - sd - dim + 1; days.push({ dayNum: pad, isCurrentMonth: false, isToday: false, events: [], phaseEvents: [] }) }
	return days
})

function getYearFromDate(d) { const y = parseInt(String(d || '').split('-')[0] || 0, 10); return Number.isNaN(y) ? 0 : y }
function getMonthFromDate(d) { const m = parseInt(String(d || '').split('-')[1] || 0, 10); return Number.isNaN(m) ? 0 : m }
function getDateGroupKey(d) { const [y, m] = String(d || '').split('-'); return `${y}-${m}` }
function getLabelText(l) { return getCareerLabelText(l) }
function getLabelIcon(l) { return getCareerLabelIcon(l) }
function getPhaseColor(p) { return getCareerPhaseColor(p) }
function getFilterTagStyle(label, active) { const t = getCareerLabelTheme(label); return active ? { background: t.softBg, borderColor: t.border } : {} }
function getNodeIconStyle(label) { const t = getCareerLabelTheme(label); return { background: t.softBg, borderColor: t.primary, boxShadow: `0 4rpx 10rpx ${t.glow}` } }
function getCompactLabelStyle(label) { const t = getCareerLabelTheme(label); return { background: t.softBg, border: `1rpx solid ${t.border}` } }
function isActiveYearMark(year) { if (!year) return false; return Number(year) === Number(currentGranularity.value === 1 ? currentLeftYear.value : nearest5YearScale.value) }
function isActiveMonthMark(mi) { if (!mi || currentGranularity.value !== 1) return false; return Number(mi.year) === Number(currentLeftYear.value) && Number(mi.month) === Number(currentLeftMonth.value) }
function isActiveEventNode(g) {
	if (!g?.dateKey) return false
	const [yy, mm] = String(g.dateKey).split('-')
	if (currentGranularity.value === 1) return Number(yy) === Number(currentLeftYear.value) && Number(mm) === Number(currentLeftMonth.value)
	return Number(yy) === Number(nearest5YearScale.value)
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
	return getTotalMonthsBetweenDates(timelineStartDate.value, `${dk}-01`) * monthUnitWidth.value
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
	const phaseExps = filteredLifeExperiences.value.filter(e => e.is_phase_event && e.start_date && e.end_date).sort((a, b) => new Date(a.start_date) - new Date(b.start_date))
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
			if (!(em <= o.startMonths || sm >= o.endMonths)) { oc++; if (oc <= CONSTS.MAX_PHASE_EVENT_LAYER) { top = bt - (oc * (ph + pg)); zi = oc + 1 } }
		}
		occ.push({ startMonths: sm, endMonths: em, top, height: ph })
		return { ...exp, left, width, top, zIndex: zi, label: exp.label || 'record' }
	})
}
function isExperienceInCurrentRange(exp) {
	if (exp.is_phase_event) {
		const es = new Date(exp.start_date); es.setHours(0, 0, 0, 0)
		const ee = new Date(exp.end_date); ee.setHours(23, 59, 59, 999)
		const cs = new Date(currentLeftYear.value, currentLeftMonth.value - 1, 1, 0, 0, 0)
		const ce = new Date(currentLeftYear.value, currentLeftMonth.value, 0, 23, 59, 59, 999)
		return !(ce < es || cs > ee)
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
			return String(a?.start_date || a?.date || '').localeCompare(String(b?.start_date || b?.date || ''))
		})
}

const { onTimelineScroll, onScrollTouchStart, onScrollTouchEnd, scrollToTargetYear, changeYear, onDateChange, cleanup: cleanupTimeline } = useCareerTimelineScroll2({
	instance, scrollViewRef, isDragging, scrollEndTimer, scrollIntoViewId, isArrowClicking,
	currentLeftYear, currentLeftMonth, currentDate, nearest5YearScale, scrollLeftValue,
	monthUnitWidth, blankSpace, timelineOuterWidth, currentGranularity, viewportWidth: timelineViewportWidth, CONSTS,
	calculateNearestExperiences,
	getTimelineStartDate: () => timelineStartDate.value,
	getTimelineEndDate: () => timelineEndDate.value,
	getTotalMonthsBetweenDates, addMonthsToDate
})

async function previewCharacterAvatar() {
	const avatarUrl = character.value.avatar_url || defaultAvatar
	await previewCachedImageUrls({ current: avatarUrl, urls: [avatarUrl] })
}
function openExperienceDetail(experience) {
	const safeExperience = experience || {}
	uni.setStorageSync('careerCurrentEventData', safeExperience)
	uni.navigateTo({ url: `/pages/career/eventDetail?event_id=${safeExperience.id || safeExperience.event_id || ''}&uid=${targetUid.value}` })
}
function getEventDotColor(label) { return getCareerLabelTheme(label).primary }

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

function switchGranularity(index) {
	if (granularityIndex.value === index) return
	granularityIndex.value = index
	nextTick(() => { processPhaseExperiences(); scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value); calculateNearestExperiences() })
}
function toggleCalendarMode() {
	if (!isCalendarMode.value) { calendarYear.value = currentLeftYear.value || new Date().getFullYear(); calendarMonth.value = currentLeftMonth.value || (new Date().getMonth() + 1) }
	isCalendarMode.value = !isCalendarMode.value
	calculateNearestExperiences()
}
function changeCalendarMonth(step) {
	let m = calendarMonth.value + step; let y = calendarYear.value
	if (m > 12) { m = 1; y += 1 }; if (m < 1) { m = 12; y -= 1 }
	calendarYear.value = y; calendarMonth.value = m
	currentLeftYear.value = y; currentLeftMonth.value = m
	currentDate.value = `${y}-${String(m).padStart(2, '0')}-01`
	calculateNearestExperiences()
}
async function syncTimelineViewportWidth() { timelineViewportWidth.value = defaultTimelineViewportWidth }

function buildFallbackBirthday() {
	const eventStartDates = lifeExperiences.value.map(item => item.start_date).filter(Boolean).sort()
	return eventStartDates[0] || getCurrentDateStr()
}
function initCharacterInfo() {
	const birthday = rawCharacter.value.birthday || buildFallbackBirthday()
	const origDeath = rawCharacter.value.deathday || ''
	character.value = { username: rawCharacter.value.username || '未命名档案', avatar_url: rawCharacter.value.avatar_url || defaultAvatar, introduction: rawCharacter.value.introduction || '', labels: Array.isArray(rawCharacter.value.labels) ? rawCharacter.value.labels : [], birthday, deathday: origDeath, isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0 }
	const bd = parseDate(birthday)
	character.value.birthYear = bd.year; character.value.birthMonth = bd.month || 1
	if (origDeath) {
		character.value.isDead = true; character.value.age = calculateAge(birthday, origDeath)
		const dd = parseDate(origDeath); character.value.deathYear = dd.year; character.value.deathMonth = dd.month || 1
		const ce = addMonthsToDate(origDeath, 1); character.value.endYear = ce.year; character.value.endMonth = ce.month
	} else {
		const today = getCurrentDateStr(); const ca = calculateAge(birthday, today)
		if (ca <= CONSTS.MAX_AGE) {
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
	currentLeftYear.value = character.value.endYear; currentLeftMonth.value = character.value.endMonth
	currentDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
	nearest5YearScale.value = character.value.endYear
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

			const cached = getCachedUser(targetUid.value)
			const ui = (cached && cached.uid) ? cached : (await getUserinfo(targetUid.value).catch(() => ({})))
			rawCharacter.value = {
				username: ui.nickname || '未命名', avatar_url: ui.avatar_display_url || ui.avatar || defaultAvatar,
				introduction: ui.bio || '', labels: Array.isArray(ui.label) ? ui.label : [],
				birthday: ui.birthday || '', deathday: ui.deathday || ''
			}
			targetNickname.value = ui.nickname || ''
			const events = (res.data.events || []).map(evt => ({
				id: evt.event_id, date: evt.start_date || evt.date || '', start_date: evt.start_date || '', end_date: evt.end_date || '',
				is_phase_event: !!(evt.is_phase_event || evt.is_Stage), label: evt.event_tag || evt.label || 'record',
				title: evt.title || '无标题', content: evt.content || '', visibility: 'all'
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
	uni.$off('ai-scroll-to-date', handleAiScrollToDate)
})
</script>

<style scoped>
.life-container { width: 100vw; min-height: 100vh; background: linear-gradient(180deg, #f8f3ea 0%, #efe4d1 100%); position: relative; }
.page-scroll { height: 100vh; }
.life-inner-wrapper { padding: 24rpx 20rpx 160rpx; box-sizing: border-box; }
.life-header, .selector-container, .timeline-card, .nearest-event-box { background: rgba(255, 251, 244, 0.96); border: 1rpx solid rgba(138, 109, 59, 0.12); border-radius: 22rpx; box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.08); }
.life-header { padding: 26rpx; margin-bottom: 22rpx; display: flex; flex-direction: column; align-items: center; text-align: center; }
.ai-hint-bar { display: flex; align-items: center; gap: 12rpx; padding: 16rpx 24rpx; margin-bottom: 22rpx; border-radius: 18rpx; background: linear-gradient(135deg, #f5e6d3 0%, #e8d5b8 100%); border: 1rpx solid rgba(138, 109, 59, 0.2); }
.ai-hint-icon { width: 36rpx; height: 36rpx; flex-shrink: 0; }
.ai-hint-text { font-size: 24rpx; color: #8a6d3b; }
.avatar-name-box { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18rpx; }
.avatar-img { width: 116rpx; height: 116rpx; border-radius: 50%; border: 4rpx solid #8a6d3b; background: #ede2d2; flex-shrink: 0; }
.header-copy { display: flex; flex-direction: column; align-items: center; min-width: 0; }
.name-row { display: flex; align-items: center; justify-content: center; gap: 12rpx; flex-wrap: wrap; }
.name { font-size: 42rpx; font-weight: 700; color: #5d4037; }
.identity-badge { font-size: 22rpx; line-height: 1; padding: 8rpx 14rpx; border-radius: 999rpx; background: #f1e6d4; color: #8a6d3b; }
.intro-text { display: block; margin-top: 10rpx; font-size: 24rpx; line-height: 1.6; text-align: center; color: #7a6358; }
.profile-label-list { display: flex; flex-wrap: wrap; justify-content: center; gap: 10rpx; margin-top: 10rpx; }
.profile-label-chip { padding: 8rpx 18rpx; border-radius: 999rpx; box-sizing: border-box; box-shadow: 0 6rpx 14rpx rgba(104, 78, 56, 0.08); }
.profile-label-text { font-size: 22rpx; font-weight: 600; line-height: 1.3; }
.life-span { display: block; margin-top: 18rpx; font-size: 24rpx; text-align: center; color: #7a6358; }
.selector-container { padding: 20rpx; margin-bottom: 22rpx; }
.filter-tag-scroll { white-space: nowrap; }
.filter-tag-list { display: inline-flex; align-items: center; gap: 12rpx; width: max-content; }
.filter-tag { display: inline-flex; align-items: center; gap: 8rpx; padding: 12rpx 18rpx; border-radius: 999rpx; background: #f5ecde; border: 1rpx solid rgba(138, 109, 59, 0.14); }
.filter-tag.active { background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); border-color: #8a6d3b; box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.18); }
.filter-tag.active .filter-tag-text { color: #fff; font-weight: 700; }
.filter-tag.active .filter-tag-icon { filter: brightness(0) invert(1); }
.filter-tag-icon { width: 24rpx; height: 24rpx; }
.filter-tag-text { font-size: 22rpx; color: #6d4c41; }
.current-age-container { margin-top: 18rpx; display: flex; flex-wrap: nowrap; align-items: center; gap: 14rpx; }
.date-picker { display: block; flex: 1; min-width: 0; }
.picker-btn, .age-arrow-group { display: flex; align-items: center; justify-content: center; flex-wrap: nowrap; gap: 12rpx; padding: 18rpx 20rpx; box-sizing: border-box; border-radius: 18rpx; }
.picker-btn { width: 100%; justify-content: space-between; white-space: nowrap; background: #f8f2e7; border: 1rpx solid rgba(138, 109, 59, 0.12); border-bottom: 3rpx solid #8a6d3b; }
.time-label, .age-label { display: block; line-height: 1.2; white-space: nowrap; flex-shrink: 0; color: #7a6358; }
.age-arrow-group { flex: 0 0 auto; min-width: 148rpx; background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); border: none; border-radius: 999rpx; padding: 14rpx 20rpx; box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.16); }
.age-arrow-group .age-label, .age-arrow-group uni-icons { color: #fff !important; }
.granularity-tabs { display: inline-flex; padding: 6rpx; background: #efe4d1; border-radius: 999rpx; }
.tab-btn { padding: 12rpx 24rpx; font-size: 22rpx; color: #7a6358; border-radius: 999rpx; }
.tab-btn.active { background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); color: #fff; }
.calendar-mode-btn { display: inline-flex; align-items: center; }
.calendar-mode-btn.active { background: linear-gradient(135deg, #8a6d3b, #6f5647); color: #fff; }
.calendar-mode-text { margin-left: 4rpx; }
.timeline-card { padding: 20rpx; margin-bottom: 22rpx; }
.timeline-card-header { margin-bottom: 16rpx; display: flex; align-items: flex-start; justify-content: space-between; gap: 16rpx; }
.timeline-card-header-left { flex: 1; min-width: 0; }
.timeline-card-title { display: block; font-size: 30rpx; font-weight: 700; color: #5d4037; }
.timeline-scroll-wrapper { position: relative; }
.center-marker { position: absolute; left: 50%; top: 20rpx; transform: translateX(-50%); width: 4rpx; height: 220rpx; border-radius: 999rpx; background: linear-gradient(180deg, rgba(138,109,59,0) 0%, rgba(138,109,59,0.9) 28%, rgba(138,109,59,0.9) 72%, rgba(138,109,59,0) 100%); z-index: 6; pointer-events: none; }
.timeline-scroll { height: 320rpx; }
.timeline-outer-container { position: relative; height: 320rpx; }
.timeline-container { position: absolute; height: 320rpx; }
.timeline-line { position: absolute; left: 0; right: 0; top: 210rpx; height: 8rpx; border-radius: 999rpx; background: linear-gradient(90deg, #cdb79d 0%, #8a6d3b 45%, #cdb79d 100%); }
.phase-events-container { position: absolute; left: 0; top: 25px; right: 0; height: 150rpx; }
.phase-event-block { position: absolute; height: 18rpx; border-radius: 999rpx; opacity: 0.82; }
.year-ruler, .year-month-ruler { position: absolute; left: 0; right: 0; }
.ruler-mark, .month-ruler-mark { position: absolute; display: flex; flex-direction: column; align-items: flex-start; }
.ruler-mark { top: 146rpx; }
.mark-line { width: 2rpx; height: 64rpx; background: rgba(138,109,59,0.22); transform: translateX(-50%); transition: all 0.2s ease; }
.mark-line.active { width: 4rpx; height: 72rpx; background: linear-gradient(180deg, #8a6d3b 0%, #6f5647 100%); box-shadow: 0 0 10rpx rgba(138,109,59,0.2); }
.mark-year { display: block; margin-top: 40rpx; font-size: 20rpx; color: #7a6358; text-align: center; white-space: nowrap; transform: translateX(-50%); transition: all 0.2s ease; }
.mark-year.active { color: #4f3428; font-size: 22rpx; font-weight: 700; text-shadow: 0 2rpx 6rpx rgba(138,109,59,0.16); }
.month-ruler-mark { top: 176rpx; }
.month-mark-line { width: 2rpx; height: 30rpx; background: rgba(138,109,59,0.14); transform: translateX(-50%); transition: all 0.2s ease; }
.month-mark-line.active { width: 4rpx; height: 38rpx; background: rgba(138,109,59,0.26); }
.month-mark-text { display: block; margin-top: 18rpx; font-size: 18rpx; color: #9c8879; text-align: center; white-space: nowrap; transform: translateX(-50%); transition: all 0.2s ease; }
.month-mark-text.active { color: #9c8879; font-size: 20rpx; font-weight: 700; }
.event-node { position: absolute; top: 70rpx; transform: translateX(-50%); display: flex; flex-direction: column; align-items: center; transition: transform 0.22s ease; }
.event-node.active { transform: translateX(-50%) translateY(-13rpx) scale(1.12); z-index: 8; }
.node-icon-box { width: 56rpx; height: 56rpx; padding: 7rpx; background: #fff9f0; border-radius: 50%; border: 2rpx solid #8a6d3b; box-shadow: 0 4rpx 10rpx rgba(93,64,55,0.1); transition: all 0.22s ease; }
.event-node.active .node-icon-box { border-color: #3f8fbe; box-shadow: 0 0 0 8rpx rgba(63,143,190,0.12), 0 10rpx 22rpx rgba(63,143,190,0.22); background: #fffdf7; }
.node-icon-img, .event-label-icon { width: 100%; height: 100%; }
.node-vertical-line { width: 3rpx; height: 82rpx; margin: 6rpx auto 0; background: linear-gradient(180deg, rgba(60,109,154,0.92) 0%, rgba(93,137,176,0.64) 100%); transition: all 0.22s ease; }
.event-node.active .node-vertical-line { width: 4rpx; height: 90rpx; background: linear-gradient(180deg, rgba(31,82,126,0.96) 0%, rgba(63,143,190,0.78) 100%); box-shadow: 0 0 8rpx rgba(63,143,190,0.2); }
.node-dot { width: 18rpx; height: 18rpx; margin: -9rpx auto 0; border-radius: 50%; background: #fff4e4; border: 4rpx solid #8a6d3b; transition: all 0.22s ease; }
.event-node.active .node-dot { width: 22rpx; height: 22rpx; margin-top: -11rpx; border-color: #3f8fbe; background: #fffdf7; box-shadow: 0 0 10rpx rgba(63,143,190,0.24); }
.status-box, .empty-event-tip { min-height: 100rpx; display: flex; align-items: center; justify-content: center; text-align: center; border-radius: 18rpx; background: rgba(245,236,222,0.7); }
.empty-event-tip { padding: 32rpx 24rpx; font-size: 26rpx; font-weight: 600; color: #766252; line-height: 1.7; background: linear-gradient(180deg, rgba(250,244,233,0.98) 0%, rgba(241,231,214,0.94) 100%); border: 1rpx dashed rgba(138,109,59,0.18); box-shadow: inset 0 0 0 1rpx rgba(255,255,255,0.48); }
.status-box-error { background: rgba(255,235,230,0.9); }
.status-text { color: #7a6358; }
.calendar-container { padding: 16rpx 8rpx; background: rgba(255,251,244,0.96); border-radius: 18rpx; margin-bottom: 22rpx; }
.calendar-header { display: flex; align-items: center; justify-content: space-between; padding: 10rpx 12rpx 16rpx; }
.calendar-nav { width: 56rpx; height: 56rpx; display: flex; align-items: center; justify-content: center; border-radius: 50%; background: #f5ecde; }
.calendar-title { font-size: 30rpx; font-weight: 700; color: #5d4037; }
.calendar-weekday-row { display: flex; padding: 0 4rpx 8rpx; }
.calendar-weekday { flex: 1; text-align: center; font-size: 22rpx; font-weight: 600; color: #9a7d63; }
.calendar-grid { display: flex; flex-wrap: wrap; }
.calendar-day-cell { width: calc(100%/7); min-height: 80rpx; padding: 4rpx 2rpx 6rpx; box-sizing: border-box; border: 1rpx solid rgba(138,109,59,0.06); display: flex; flex-direction: column; align-items: center; position: relative; }
.calendar-day-cell.other-month { opacity: 0.3; }
.calendar-day-cell.is-today { background: rgba(138,109,59,0.06); }
.calendar-day-num { font-size: 22rpx; color: #5d4037; margin-bottom: 4rpx; }
.calendar-day-num.today-badge { background: #8a6d3b; color: #fff; width: 36rpx; height: 36rpx; line-height: 36rpx; text-align: center; border-radius: 50%; font-weight: 700; font-size: 20rpx; }
.calendar-day-events { display: flex; flex-wrap: wrap; justify-content: center; gap: 2rpx; }
.calendar-event-dot { width: 42rpx; height: 42rpx; border-radius: 50%; display: flex; align-items: center; justify-content: center; padding: 5rpx; }
.calendar-event-icon { width: 100%; height: 100%; }
.calendar-phase-bars { position: absolute; bottom: 1rpx; left: 0; right: 0; display: flex; flex-direction: column; gap: 1rpx; padding: 0 4rpx; box-sizing: border-box; }
.calendar-phase-bar { height: 3rpx; width: 100%; border-radius: 2rpx; opacity: 0.7; }
.nearest-event-box { padding: 22rpx; }
.box-title { display: block; font-size: 28rpx; font-weight: 700; color: #5d4037; margin-bottom: 16rpx; }
.event-list { display: flex; flex-direction: column; gap: 14rpx; }
.event-group-divider { position: relative; display: flex; align-items: center; justify-content: center; padding: 10rpx 0 4rpx; }
.event-group-divider::before { content: ''; position: absolute; left: 0; right: 0; top: 50%; height: 1rpx; background: linear-gradient(90deg, rgba(138,109,59,0), rgba(138,109,59,0.32), rgba(138,109,59,0)); }
.event-group-divider-text { position: relative; padding: 0 18rpx; font-size: 22rpx; font-weight: 600; color: #8a6d3b; background: rgba(255,251,244,0.96); }
.event-item { padding: 22rpx; border-radius: 18rpx; background: linear-gradient(180deg, #fffdf9 0%, #f6ecdf 100%); border: 1rpx solid rgba(138,109,59,0.1); }
.event-top-row { display: flex; align-items: center; justify-content: space-between; gap: 12rpx; }
.event-title-row { display: flex; align-items: center; gap: 12rpx; flex: 1; min-width: 0; flex-wrap: wrap; }
.event-label-row.compact { padding: 6rpx 12rpx; border-radius: 999rpx; background: #f3eadc; flex-shrink: 0; display: flex; align-items: center; gap: 6rpx; }
.event-label-icon { width: 28rpx; height: 28rpx; }
.event-label-name { font-size: 22rpx; color: #7a6358; }
.event-title { font-size: 30rpx; font-weight: 700; color: #5d4037; display: block; margin-top: 0; line-height: 1.5; }
.event-date { display: block; margin-top: 10rpx; font-size: 24rpx; line-height: 1.7; color: #7a6358; }
.event-content-wrap { position: relative; margin-top: 10rpx; }
.event-content { display: block; font-size: 24rpx; line-height: 1.7; max-height: 164rpx; overflow: hidden; color: #7a6358; }
.event-content-fade { position: absolute; left: 0; right: 0; bottom: 0; height: 56rpx; background: linear-gradient(180deg, rgba(246,236,223,0) 0%, rgba(246,236,223,0.92) 72%, #f6ecdf 100%); pointer-events: none; }
</style>
