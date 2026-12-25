<template>
	<view class="share-create-container">
		<!-- 头部信息（原生导航栏已含返回按钮，此处显示头像+名字+确认按钮） -->
		<view class="share-navbar">
			<view class="share-navbar-left">
				<image class="nav-avatar" :src="character.avatar_url || defaultAvatar" mode="aspectFill"></image>
				<text class="nav-name vus-fw-600">{{ character.username || '未命名档案' }}</text>
			</view>
			<view class="share-nav-btn confirm vus-fw-600" @click="handleConfirm">确认分享</view>
		</view>

		<scroll-view class="page-scroll" scroll-y="true" show-scrollbar="false">
			<view class="share-inner">
				<!-- 统计 -->
				<view class="select-summary vus-text-center vus-radius-16">
					<text class="vus-fw-600">已选 {{ selectedCount }} / {{ totalCount }} 个事件</text>
				</view>

				<!-- 隐私设置 -->
				<view class="privacy-section vus-radius-16">
					<view class="privacy-row">
						<text class="privacy-label vus-fw-600">不显示年龄</text>
						<switch :checked="hideAge" color="var(--vus-primary)" @change="hideAge = $event.detail.value" />
					</view>
					<view class="privacy-row">
						<text class="privacy-label vus-fw-600">限定时间轴范围</text>
					</view>
					<view class="privacy-range-row">
						<HistoryDatePicker
							:model-value="rangeStart"
							:min="startDate"
							:max="rangeEnd || endDate"
							:allow-b-c="true"
							:clearable="false"
							title="分享开始日期"
							@change="onRangeStartChange"
						>
							<view class="range-chip">{{ rangeStart ? formatRangeDate(rangeStart) : '开始日期' }}</view>
						</HistoryDatePicker>
						<text class="range-separator vus-fw-700">~</text>
						<HistoryDatePicker
							:model-value="rangeEnd"
							:min="rangeStart || startDate"
							:max="endDate"
							:allow-b-c="true"
							:clearable="false"
							title="分享结束日期"
							@change="onRangeEndChange"
						>
							<view class="range-chip">{{ rangeEnd ? formatRangeDate(rangeEnd) : '结束日期' }}</view>
						</HistoryDatePicker>
						<view v-if="rangeStart || rangeEnd" class="range-clear" @click="clearRange">清除</view>
					</view>
				</view>

				<!-- 筛选 + 时间选择器 -->
				<view class="selector-container vus-radius-16">
					<scroll-view class="filter-tag-scroll" scroll-x="true" show-scrollbar="false">
						<view class="filter-tag-list">
							<view class="filter-tag" :class="{ active: activeFilterLabels.length === 0 }" @click="setFilterLabel('')">
								<text class="filter-tag-text">全部</text>
							</view>
							<view
								v-for="option in availableEventTypeOptions"
								:key="option.value"
								class="filter-tag"
								:class="{ active: activeFilterLabels.includes(option.value) }"
								:style="getFilterTagStyle(option.value, activeFilterLabels.includes(option.value))"
								@click="setFilterLabel(option.value)"
							>
								<image class="filter-tag-icon" :src="option.icon" mode="aspectFit"></image>
								<text class="filter-tag-text">{{ option.label }}</text>
							</view>
						</view>
					</scroll-view>
				</view>

				<!-- 时间轴 -->
				<view class="timeline-card vus-radius-16">
					<CareerTimeline
						:currentDate="currentDate"
						:startDate="startDate"
						:endDate="endDate"
						:currentLeftYear="currentLeftYear"
						:currentLeftMonth="currentLeftMonth"
						:currentAgeLabel="currentAgeLabel"
						:calendar-enabled="false"
						:granularityIndex="granularityIndex"
						:isBirthdayMissingForEdit="isBirthdayMissingForEdit"
						:loading="loading"
						:loadError="loadError"
						:filteredLifeExperiences="filteredLifeExperiences"
						:processedPhaseExperiences="processedPhaseExperiences"
						:rulerYears="rulerYears"
						:monthRulerList="monthRulerList"
						:groupedExperiences="groupedExperiences"
						:currentGranularity="currentGranularity"
						:nearest5YearScale="nearest5YearScale"
						:timelineOuterWidth="timelineOuterWidth"
						:timelineWidth="timelineWidth"
						:blankSpace="blankSpace"
						:scrollIntoViewId="scrollIntoViewId"
						:scrollLeftValue="scrollLeftValue"
						:getPhaseColor="getPhaseColor"
						:getYearRulerLeft="getYearRulerLeft"
						:isActiveYearMark="isActiveYearMark"
						:isActiveMonthMark="isActiveMonthMark"
						:getExperienceNodeLeft="getExperienceNodeLeft"
						:isActiveEventNode="isActiveEventNode"
						:getNodeIconStyle="getNodeIconStyle"
						:getLabelIcon="getLabelIcon"
						@dateChange="onDateChange"
						@changeYear="changeYear"
						@switchGranularity="switchGranularity"
						@timelineScroll="handleTimelineScroll"
						@scrollTouchStart="onScrollTouchStart"
						@scrollTouchEnd="onScrollTouchEnd"
					/>
				</view>

				<!-- 可勾选的事件列表 -->
				<view class="event-select-list">
					<view
						v-for="exp in displayExperiences"
						:key="exp.id"
						class="event-select-item vus-radius-16"
						:class="{ selected: isEventSelected(exp.id) }"
						@click="toggleEvent(exp.id)"
					>
						<view class="event-check-box" :class="{ checked: isEventSelected(exp.id) }">
							<text v-if="isEventSelected(exp.id)" class="check-mark vus-fw-700">✓</text>
						</view>
						<view class="event-select-info">
							<view class="event-select-top">
								<text class="event-select-title vus-fw-600">{{ exp.title }}</text>
								<view class="event-label-row compact" :style="getCompactLabelStyle(exp.label)">
									<image class="event-label-icon" :src="getLabelIcon(exp.label)" mode="aspectFit"></image>
									<text class="event-label-name">{{ getLabelText(exp.label) }}</text>
								</view>
								<text v-if="exp.privacy_setting === 'private'" class="event-privacy-tag">仅自己可见</text>
								<text v-else-if="exp.privacy_setting === 'selected'" class="event-privacy-tag">指定人可见</text>
							</view>
							<text class="event-select-date">{{ getExperienceDateDesc(exp) }}</text>
						</view>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="showNameDialog" class="name-dialog-mask" @click="showNameDialog = false">
			<view class="name-dialog vus-radius-16" @click.stop>
				<text class="name-dialog-title vus-fw-700 vus-text-center">分享名称</text>
				<input v-model="shareName" class="name-dialog-input" placeholder="为本次分享取一个名字" maxlength="20" />
				<view class="name-dialog-btns">
					<view class="name-dialog-btn cancel vus-fw-600" @click="showNameDialog = false">取消</view>
					<view class="name-dialog-btn confirm vus-fw-600" @click="doCreateShare">确认创建</view>
				</view>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref, watch } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import { calculateTimelineAge } from '@/utils/historyDate'
import { useCareerDateTools } from '../useCareerDateTools.js'
import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerLabelOpaqueBg, getCareerPhaseColor, formatCareerDate } from '../useCareerDisplay.js'
import { useCareerTimelineScroll2 } from '../useCareerTimelineScroll2.js'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import CareerTimeline from '../components/CareerTimeline.vue'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'

const CONSTS = {
	SCROLL_DEBOUNCE_TIME: 5,
	BLANK_SPACE_RATIO: 0.5,
	SCROLL_TIMEOUT_DELAY: 50,
	MAX_AGE: 120,
	MAX_PHASE_EVENT_LAYER: 3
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
const careerTimelineRef = ref(null)

const targetUid = ref('')
const targetOrgId = ref('')
const isOrganizationMode = ref(false)
const loading = ref(true)
const loadError = ref('')
const rawCharacter = ref({ username: '', avatar_url: '', introduction: '', birthday: '', deathday: '' })
const lifeExperiences = ref([])

const character = ref({
	username: '', avatar_url: '', introduction: '', birthday: '', deathday: '',
	isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0
})
const currentLeftYear = ref(0)
const currentLeftMonth = ref(0)
const startDate = ref('')
const endDate = ref('')
const currentDate = ref('')
const nearest5YearScale = ref(0)
const scrollLeftValue = ref(0)
// 时间轴实际滚动位置：用户拖动时实时更新，用于判定离中心光标最近的事件节点
const timelineScrollLeft = ref(0)
const processedPhaseExperiences = computed(processPhaseExperiences)
const granularityOptions = ref([{ label: '1年/屏幕宽度', value: 1 }, { label: '5年/屏幕宽度', value: 5 }])
const granularityIndex = ref(0)
const activeFilterLabels = ref([])
const selectedEventIds = ref(new Set())
const editShareId = ref('')
const shareName = ref('')
const showNameDialog = ref(false)
const hideAge = ref(false)
const rangeStart = ref('')
const rangeEnd = ref('')

const eventTypeOptions = CAREER_EVENT_TYPE_OPTIONS
const currentGranularity = computed(() => granularityOptions.value[granularityIndex.value].value)
const isBirthdayMissingForEdit = computed(() => !isOrganizationMode.value && !String(rawCharacter.value.birthday || '').trim())

const availableEventTypeOptions = computed(() => {
	const labelSet = new Set(lifeExperiences.value.map(item => item.label || 'record'))
	return eventTypeOptions.filter(item => labelSet.has(item.value))
})

// 时间轴数据源：仅显示已勾选且在时间范围内的事件
const filteredLifeExperiences = computed(() => {
	return lifeExperiences.value.filter(e => selectedEventIds.value.has(e.id) && isEventInRange(e))
})

// 仅按时间范围（重叠）过滤的事件列表，用于事件勾选列表（不受标签筛选影响）
function isEventInRange(exp) {
	const rs = rangeStart.value
	const re = rangeEnd.value
	if (!rs && !re) return true
	const start = toDateNumber(exp.start_date || exp.date)
	const end = toDateNumber(exp.end_date || exp.date) || start
	if (rs && end < toDateNumber(rs)) return false
	if (re && start > toDateNumber(re)) return false
	return true
}
const rangeExperiences = computed(() => lifeExperiences.value.filter(e => isEventInRange(e)))

const { parseDate, toDateNumber, getTotalMonthsBetweenDates, addMonthsToDate, calculateAge, addYearsToDate, getCurrentDateStr } = useCareerDateTools()

const monthUnitWidth = computed(() => timelineViewportWidth.value / (currentGranularity.value * 12))
const timelineStartDate = computed(() => {
	if (rangeStart.value) return rangeStart.value
	const bday = String(character.value.birthday || '').trim()
	if (!bday) return ''
	const bd = parseDate(bday)
	if (!bd.year || !bd.month) return ''
	return `${bd.year}-${String(bd.month).padStart(2, '0')}-01`
})
const timelineEndDate = computed(() => {
	if (rangeEnd.value) {
		const d = parseDate(rangeEnd.value)
		return `${d.year}-${String((d.month || 12)).padStart(2, '0')}-01`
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
const displayExperiences = computed(() => rangeExperiences.value.sort((a, b) => toDateNumber(a.date) - toDateNumber(b.date)))
const currentAge = computed(() => calculateTimelineAge(
	character.value.birthday, currentLeftYear.value, currentLeftMonth.value, character.value.deathday
))
const currentAgeLabel = computed(() => (hideAge.value ? '' : `${Math.max(currentAge.value, 0)}岁`))
const totalCount = computed(() => rangeExperiences.value.length)
const selectedCount = computed(() => selectedEventIds.value.size)

function getYearFromDate(d) {
	return parseDate(d).year || 0
}
function getMonthFromDate(d) {
	// 只有年份的事件按 1 月处理，保证时间轴与日历中可见
	return parseDate(d).month || 1
}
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
function getFilterTagStyle(label, active) {
	const t = getCareerLabelTheme(label)
	return active ? { background: t.softBg, borderColor: t.border } : {}
}
function getNodeIconStyle(label) {
	const t = getCareerLabelTheme(label)
	// 节点图标框使用不透明底色，避免时间轴横线/其他节点透出
	return { background: getCareerLabelOpaqueBg(label), borderColor: t.primary, boxShadow: `0 4rpx 10rpx ${t.glow}` }
}
function getCompactLabelStyle(label) {
	const t = getCareerLabelTheme(label)
	return { background: t.softBg, border: '1rpx solid ' + t.border }
}
function isActiveYearMark(year) {
	if (!year) return false
	return Number(year) === Number(currentGranularity.value === 1 ? currentLeftYear.value : nearest5YearScale.value)
}
function isActiveMonthMark(mi) {
	if (!mi || currentGranularity.value !== 1) return false
	return Number(mi.year) === Number(currentLeftYear.value) && Number(mi.month) === Number(currentLeftMonth.value)
}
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
// 一次性设置年月日，兼容公元前年份、0-99 年被 Date 映射到 1900+ 以及跨年月份溢出
function createCalendarDate(year, monthIndex, day) {
	const date = new Date(2000, 0, 1)
	date.setFullYear(Number(year) || 0, monthIndex, day)
	return date
}
function getExperienceDateDesc(exp) {
	if (!exp) return ''
	if (exp.is_phase_event) return `${formatCareerDate(exp.start_date)} - ${formatCareerDate(exp.end_date)}`
	return formatCareerDate(exp.date)
}

function setFilterLabel(label) {
	const inRange = rangeExperiences.value
	let targets
	if (!label) {
		// 全部：切换所有范围内事件
		activeFilterLabels.value = []
		targets = inRange
	} else {
		// 切换 activeFilterLabels（仅影响时间轴显示，不影响事件列表）
		const arr = [...activeFilterLabels.value]
		const idx = arr.indexOf(label)
		if (idx >= 0) arr.splice(idx, 1)
		else arr.push(label)
		activeFilterLabels.value = arr
		targets = inRange.filter(e => (e.label || 'record') === label)
	}
	const targetIds = targets.map(e => e.id)
	const allSelected = targetIds.length > 0 && targetIds.every(id => selectedEventIds.value.has(id))
	const s = new Set(selectedEventIds.value)
	if (allSelected) {
		targetIds.forEach(id => s.delete(id))
	} else {
		targetIds.forEach(id => s.add(id))
	}
	selectedEventIds.value = s
}

// 取消勾选所有不在当前时间范围内的事件
function uncheckOutOfRange() {
	const inRangeIds = new Set(rangeExperiences.value.map(e => e.id))
	const s = new Set(selectedEventIds.value)
	let changed = false
	for (const id of [...s]) {
		if (!inRangeIds.has(id)) {
			s.delete(id)
			changed = true
		}
	}
	if (changed) selectedEventIds.value = s
}

function processPhaseExperiences() {
	if (!character.value.birthday || filteredLifeExperiences.value.length === 0) {
		return []
	}
	const phaseExps = filteredLifeExperiences.value
		.filter(e => e.is_phase_event && e.start_date && e.end_date)
		.sort((a, b) => toDateNumber(a.start_date) - toDateNumber(b.start_date))
	const occ = []
	const tss = String(timelineStartDate.value || '').trim()
	if (!tss) {
		return []
	}
	return phaseExps.map(exp => {
		const sm = getTotalMonthsBetweenDates(tss, exp.start_date)
		const em = getTotalMonthsBetweenDates(tss, exp.end_date)
		const left = sm * monthUnitWidth.value
		const width = Math.max((em - sm) * monthUnitWidth.value, monthUnitWidth.value)
		let zi = 1, oc = 0
		for (const o of occ) {
			if (!(em <= o.startMonths || sm >= o.endMonths)) {
				oc++
				if (oc < CONSTS.MAX_PHASE_EVENT_LAYER) {
					zi = oc + 1
				}
			}
		}
		if (oc >= CONSTS.MAX_PHASE_EVENT_LAYER) return null
		occ.push({ startMonths: sm, endMonths: em })
		return { ...exp, left, width, zIndex: zi, label: exp.label || 'record' }
	}).filter(Boolean)
}

const { onTimelineScroll, onScrollTouchStart, onScrollTouchEnd, scrollToTargetYear, changeYear, onDateChange } = useCareerTimelineScroll2({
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
	calculateNearestExperiences: () => {},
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

function clearRange() {
	rangeStart.value = ''
	rangeEnd.value = ''
	uncheckOutOfRange()
}
function formatRangeDate(dateStr) {
	if (!dateStr) return ''
	return formatCareerDate(dateStr)
}
function onRangeStartChange(value) {
	rangeStart.value = String(value || '')
	uncheckOutOfRange()
}
function onRangeEndChange(value) {
	rangeEnd.value = String(value || '')
	uncheckOutOfRange()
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
	if (granularityIndex.value === index) return
	granularityIndex.value = index
	nextTick(() => {
		scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value)
	})
}
function isEventSelected(id) { return selectedEventIds.value.has(id) }
function toggleEvent(id) {
	const s = new Set(selectedEventIds.value)
	if (s.has(id)) {
		s.delete(id)
	} else {
		s.add(id)
		const exp = lifeExperiences.value.find(e => e.id === id)
		if (exp && exp.privacy_setting === 'private') {
			uni.showToast({
				title: isOrganizationMode.value ? '已选中仅组织内成员可见的事件，他人可通过分享查看' : '已选中仅自己可见的事件，他人可通过分享查看',
				icon: 'none',
				duration: 2000
			})
		} else if (exp && exp.privacy_setting === 'selected') {
			uni.showToast({ title: '已选中指定人可见的事件，他人可通过分享查看', icon: 'none', duration: 2000 })
		}
	}
	selectedEventIds.value = s
}

async function handleConfirm() {
	if (selectedCount.value === 0) {
		uni.showToast({ title: '请至少选择一个事件', icon: 'none' })
		return
	}
	if (!editShareId.value) shareName.value = ''
	showNameDialog.value = true
}
async function doCreateShare() {
	showNameDialog.value = false
	const shareTitle = shareName.value || '未命名分享'
	try {
		const isEdit = !!editShareId.value
		const api = isEdit ? '/update_share' : '/create_share'
		const body = isEdit
			? { share_id: editShareId.value, title: shareTitle, event_ids: [...selectedEventIds.value], hide_age: hideAge.value, time_range: { start_time: rangeStart.value || '', end_time: rangeEnd.value || '' } }
			: {
				target_uid: targetUid.value,
				of_type: isOrganizationMode.value ? 'organization' : 'user',
				org_id: isOrganizationMode.value ? targetOrgId.value : '',
				title: shareTitle,
				event_ids: [...selectedEventIds.value],
				hide_age: hideAge.value,
				time_range: { start_time: rangeStart.value || '', end_time: rangeEnd.value || '' }
			}
		const r = await httpRequest(api, body, { method: 'POST', needToken: true })
		if (r?.code === 200) {
			uni.showModal({
				title: isEdit ? '修改成功' : '创建成功',
				content: isEdit ? '分享已更新' : '分享创建成功',
				showCancel: false,
				success: () => uni.navigateBack()
			})
		} else {
			uni.showToast({ title: r?.message || (isEdit ? '修改失败' : '创建失败'), icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '创建失败', icon: 'none' })
	}
}
function handleCancel() { uni.navigateBack() }

function initCharacterInfo() {
	const bday = rawCharacter.value.birthday || getCurrentDateStr()
	const origDeath = rawCharacter.value.deathday || ''
	character.value = {
		username: rawCharacter.value.username || '未命名',
		avatar_url: rawCharacter.value.avatar_url || defaultAvatar,
		introduction: rawCharacter.value.introduction || '',
		birthday: bday, deathday: origDeath, isDead: false, age: 0,
		birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0,
		entity_type: String(rawCharacter.value.entity_type || ''),
		org_id: String(rawCharacter.value.org_id || '')
	}
	const bd = parseDate(bday)
	character.value.birthYear = bd.year
	character.value.birthMonth = bd.month || 1
	if (origDeath) {
		character.value.isDead = true
		character.value.age = calculateAge(bday, origDeath)
		const dd = parseDate(origDeath)
		character.value.deathYear = dd.year
		character.value.deathMonth = dd.month || 1
		const ce = addMonthsToDate(origDeath, 1)
		character.value.endYear = ce.year
		character.value.endMonth = ce.month
	} else {
		const today = getCurrentDateStr()
		const ca = calculateAge(bday, today)
		const isOrganization = character.value.entity_type === 'organization'
		if (ca <= CONSTS.MAX_AGE || isOrganization) {
			character.value.isDead = false
			character.value.age = ca
			character.value.deathday = today
			const dd = parseDate(today)
			character.value.deathYear = dd.year
			character.value.deathMonth = dd.month || 1
			const ce = addMonthsToDate(today, 1)
			character.value.endYear = ce.year
			character.value.endMonth = ce.month
		} else {
			character.value.isDead = true
			character.value.age = CONSTS.MAX_AGE
			const ad = addYearsToDate(bday, CONSTS.MAX_AGE)
			character.value.deathday = ad
			const dd = parseDate(ad)
			character.value.deathYear = dd.year
			character.value.deathMonth = dd.month || 1
			const ce = addMonthsToDate(ad, 1)
			character.value.endYear = ce.year
			character.value.endMonth = ce.month
		}
	}
	startDate.value = character.value.birthday
	endDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
	currentLeftYear.value = character.value.endYear
	currentLeftMonth.value = character.value.endMonth
	currentDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
	nearest5YearScale.value = character.value.endYear
}

onLoad(async (options) => {
	isOrganizationMode.value = String(options?.type || options?.of_type || '').trim().toLowerCase() === 'organization'
		|| String(options?.org_id || '').startsWith('org_')
	targetOrgId.value = String(options?.org_id || '').trim()
	targetUid.value = isOrganizationMode.value ? targetOrgId.value : (options?.target_uid || '')
	editShareId.value = options?.share_id || ''
	try {
		if (isOrganizationMode.value) {
			const orgProfile = await getOrgInfo(targetOrgId.value)
			if (orgProfile?.org_id) {
				rawCharacter.value = {
					username: orgProfile.org_name || '未命名组织',
					avatar_url: orgProfile.avatar_display_url || orgProfile.avatar || defaultAvatar,
					introduction: orgProfile.introduction || '',
					birthday: orgProfile.establishday || '',
					deathday: ''
				}
			}
		} else {
			const userinfo = await getUserinfo(targetUid.value)
			if (userinfo?.uid) {
				const ui = userinfo || {}
				rawCharacter.value = {
					username: ui.nickname || '未命名',
					avatar_url: ui.avatar_display_url || ui.avatar || defaultAvatar,
					introduction: ui.bio || '',
					birthday: ui.birthday || '',
					deathday: ui.deathday || ''
				}
			}
		}
		const careerPayload = isOrganizationMode.value
			? { of_type: 'organization', type: 'organization', org_id: targetOrgId.value }
			: { get_uid: targetUid.value, id: targetUid.value, uid: targetUid.value }
		const careerRes = await httpRequest('/get_career_list', careerPayload, { method: 'POST', needToken: true })
		const eventList = careerRes?.event_list || []
		lifeExperiences.value = eventList.map(ed => {
			const privacySetting = String(ed.privacy_setting || 'all').trim() || 'all'
			return {
				id: ed.event_id,
				date: ed.start_date || ed.date || '',
				start_date: ed.start_date || '',
				end_date: ed.end_date || '',
				is_phase_event: !!(ed.is_phase_event || ed.is_Stage),
				label: ed.event_tag || ed.label || 'record',
				title: ed.title || '无标题',
				content: ed.content || '',
				privacy_setting: privacySetting
			}
		}).filter(Boolean)

		if (editShareId.value) {
			const shareRes = await httpRequest('/get_share_list', { target_uid: targetUid.value }, { method: 'POST', needToken: true, showErrorToast: false })
			const shares = shareRes?.data?.share_list || []
			const cur = shares.find(s => s.share_id === editShareId.value)
			selectedEventIds.value = new Set(cur?.event_ids || [])
			shareName.value = cur?.title || ''
			hideAge.value = !!cur?.hide_age
			if (cur?.time_range && typeof cur.time_range === 'object') {
				rangeStart.value = cur.time_range.start_time || ''
				rangeEnd.value = cur.time_range.end_time || ''
			}
		} else {
			selectedEventIds.value = new Set()
		}
		initCharacterInfo()
		await nextTick()
		await syncTimelineViewportWidth()
	} catch (e) {
		console.error('load error', e)
		loadError.value = '加载失败'
	} finally {
		loading.value = false
	}
})

onUnload(() => {
	clearTimeout(timelineResizeTimer)
	uni.offWindowResize(handleTimelineViewportResize)
})
</script>

<style scoped>
.share-create-container {
	width: 100%;
	height: 100vh;
	display: flex;
	flex-direction: column;
	background:
		radial-gradient(120% 68% at 50% -8%, #fffdf8 0%, rgba(255, 253, 248, 0) 58%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, var(--vus-bg-deep) 100%);
}

.share-navbar {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 16rpx 24rpx;
	background: rgba(255, 251, 244, 0.96);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.share-navbar-left {
	display: flex;
	align-items: center;
	gap: 12rpx;
	min-width: 0;
	flex: 1;
}

.nav-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 109, 59, 0.3);
	background: #ede2d2;
	flex-shrink: 0;
}

.nav-name {
	font-size: 30rpx;
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	max-width: 280rpx;
}

.share-nav-btn {
	font-size: 26rpx;
	padding: 12rpx 28rpx;
	border-radius: 999rpx;
	flex-shrink: 0;
}

.share-nav-btn.confirm {
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
	color: #fff;
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.22);
}

.share-nav-btn.confirm:active {
	opacity: 0.85;
}

.name-dialog-mask {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 100;
}

.name-dialog {
	width: 560rpx;
	background: var(--vus-bg-card);
	padding: 36rpx;
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.name-dialog-title {
	font-size: 30rpx;
	color: var(--vus-primary-dark);
}

.name-dialog-input {
	width: 100%;
	height: 80rpx;
	line-height: 80rpx;
	box-sizing: border-box;
	padding: 0 24rpx;
	border-radius: 14rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.15);
	font-size: 28rpx;
	color: var(--vus-primary-dark);
}

.name-dialog-btns {
	display: flex;
	gap: 20rpx;
}

.name-dialog-btn {
	flex: 1;
	text-align: center;
	padding: 18rpx 0;
	border-radius: 14rpx;
	font-size: 28rpx;
}

.name-dialog-btn.cancel {
	background: rgba(138, 109, 59, 0.08);
	color: var(--vus-primary);
}

.name-dialog-btn.confirm {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
}

.page-scroll {
	flex: 1;
	overflow: hidden;
}

.share-inner {
	padding: 20rpx;
}

.select-summary {
	margin-bottom: 22rpx;
	padding: 14rpx;
	background: rgba(138, 109, 59, 0.08);
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	box-shadow: 0 4rpx 12rpx rgba(93, 64, 55, 0.06);
}

.privacy-section {
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	padding: 20rpx;
	margin-bottom: 22rpx;
	box-shadow: var(--vus-shadow-base);
}

.privacy-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 10rpx 0;
}

.privacy-label {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
}

.privacy-range-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin-top: 12rpx;
}

.range-chip {
	padding: 16rpx 24rpx;
	border-radius: 14rpx;
	background: #f8f2e7;
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	font-size: 24rpx;
	color: var(--vus-primary-dark);
	white-space: nowrap;
}

.range-separator {
	font-size: 26rpx;
	color: var(--vus-primary);
}

.range-clear {
	font-size: 22rpx;
	color: #c0392b;
	padding: 12rpx 16rpx;
}

.selector-container,
.timeline-card {
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	box-shadow: var(--vus-shadow-base);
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
	background: #fff8ef;
	border-color: var(--vus-primary);
}

.filter-tag-icon {
	width: 24rpx;
	height: 24rpx;
}

.filter-tag-text {
	font-size: 22rpx;
	color: #6d4c41;
}

.timeline-card {
	padding: 20rpx;
	margin-bottom: 22rpx;
}

/* 事件选择列表 */
.event-select-list {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	padding-bottom: 40rpx;
}

.event-select-item {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 14rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.event-select-item.selected {
	border-color: rgba(138, 109, 59, 0.35);
	background: #fffdf6;
}

.event-select-item:not(.selected) {
	opacity: 0.55;
}

.event-check-box {
	width: 38rpx;
	height: 38rpx;
	border-radius: 50%;
	border: 3rpx solid rgba(138, 109, 59, 0.25);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.event-check-box.checked {
	background: var(--vus-primary);
	border-color: var(--vus-primary);
}

.check-mark {
	color: #fff;
	font-size: 22rpx;
}

.event-select-info {
	flex: 1;
	min-width: 0;
}

.event-select-top {
	display: flex;
	align-items: center;
	gap: 8rpx;
	flex-wrap: nowrap;
}

.event-label-row.compact {
	display: inline-flex;
	align-items: center;
	gap: 4rpx;
	padding: 4rpx 10rpx;
	border-radius: 999rpx;
	flex-shrink: 0;
}

.event-label-icon {
	width: 24rpx;
	height: 24rpx;
}

.event-label-name {
	font-size: 22rpx;
	color: var(--vus-text-muted);
}

.event-privacy-tag {
	font-size: 20rpx;
	padding: 4rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(192, 57, 43, 0.08);
	color: #c0392b;
	flex-shrink: 0;
}

.event-select-title {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	flex: 1;
	min-width: 0;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.event-select-date {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	display: block;
	margin-top: 4rpx;
}
/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.share-create-container {
		width: 100%;
	}

	.share-navbar {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 16px 32px;
		box-sizing: border-box;
	}

	.share-inner {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.event-select-list {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
		padding-bottom: 24px;
	}

	.name-dialog {
		width: 100%;
		max-width: 640px;
		border-radius: 16px;
	}
}
/* #endif */

.name-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.name-dialog-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.name-dialog-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.name-dialog-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
@media (orientation: landscape) and (max-height: 540px) {
	.name-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.name-dialog-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.name-dialog-input { height: 44px; padding: 0 12px; }
	.name-dialog-title { font-size: 17px; }
}
</style>
