<template>
	<view class="share-create-container">
		<!-- 顶部导航 -->
		<view class="share-navbar">
			<view class="share-nav-btn" @click="handleCancel">取消</view>
			<text class="share-nav-title">{{ editShareId ? "修改生涯分享" : "新建生涯分享" }}</text>
			<view class="share-nav-btn confirm" @click="handleConfirm">确认分享</view>
		</view>

		<scroll-view class="page-scroll" scroll-y="true" show-scrollbar="false">
			<view class="share-inner">
				<!-- 统计 -->
				<view class="select-summary"><text>已选 {{ selectedCount }} / {{ totalCount }} 个事件</text></view>

				<!-- 隐私设置 -->
				<view class="privacy-section">
					<view class="privacy-row">
						<text class="privacy-label">不显示年龄</text>
						<switch :checked="hideAge" color="#8a6d3b" @change="hideAge = $event.detail.value" />
					</view>
					<view class="privacy-row">
						<text class="privacy-label">限定时间轴范围</text>
					</view>
					<view class="privacy-range-row">
						<picker mode="date" :value="rangeStart" :start="startDate" :end="rangeEnd || endDate" fields="day" @change="onRangeStartChange">
							<view class="range-chip">{{ rangeStart ? formatRangeDate(rangeStart) : '开始日期' }}</view>
						</picker>
						<text class="range-separator">~</text>
						<picker mode="date" :value="rangeEnd" :start="rangeStart || startDate" :end="endDate" fields="day" @change="onRangeEndChange">
							<view class="range-chip">{{ rangeEnd ? formatRangeDate(rangeEnd) : '结束日期' }}</view>
						</picker>
						<view v-if="rangeStart || rangeEnd" class="range-clear" @click="clearRange">清除</view>
					</view>
				</view>

				<!-- 筛选 + 时间选择器 -->
				<view class="selector-container">
					<scroll-view class="filter-tag-scroll" scroll-x="true" show-scrollbar="false">
						<view class="filter-tag-list">
							<view class="filter-tag" :class="{ active: activeFilterLabels.length === 0 }" @click="setFilterLabel('')">
								<text class="filter-tag-text">全部</text>
							</view>
							<view v-for="option in availableEventTypeOptions" :key="option.value" class="filter-tag" :class="{ active: activeFilterLabels.includes(option.value) }"
								:style="getFilterTagStyle(option.value, activeFilterLabels.includes(option.value))" @click="setFilterLabel(option.value)">
								<image class="filter-tag-icon" :src="option.icon" mode="aspectFit"></image>
								<text class="filter-tag-text">{{ option.label }}</text>
							</view>
						</view>
					</scroll-view>
					<view class="current-age-container">
						<picker mode="date" :value="currentDate" :start="startDate" :end="endDate" @change="onDateChange" fields="month" class="date-picker">
							<view class="picker-btn"><text class="time-label">时间：{{ currentLeftYear }}年{{ currentLeftMonth }}月</text><uni-icons type="arrowdown" size="16" color="#8a6d3b"></uni-icons>
							</view>
						</picker>
						<view class="age-arrow-group">
							<uni-icons type="left" size="20" color="#8a6d3b" @click="changeYear(-1)"></uni-icons>
							<text class="age-label">{{ currentAgeLabel }}</text>
							<uni-icons type="right" size="20" color="#8a6d3b" @click="changeYear(1)"></uni-icons>
						</view>
					</view>
				</view>

				<!-- 时间轴 -->
				<view class="timeline-card">
					<view class="timeline-card-header">
						<view class="timeline-card-header-left"><text class="timeline-card-title">生涯时间轴</text></view>
						<view class="granularity-tabs">
							<view class="tab-btn" :class="{ active: granularityIndex === 0 }" @click="switchGranularity(0)">按月</view>
							<view class="tab-btn" :class="{ active: granularityIndex === 1 }" @click="switchGranularity(1)">按年</view>
						</view>
					</view>
					<view v-if="isBirthdayMissingForEdit" class="timeline-warning-box"><text class="timeline-warning-text">当前人物还未设置生日，设置生日以后才可以编辑生涯经历</text></view>
					<view v-if="loading" class="status-box"><text class="status-text">正在加载生涯数据...</text></view>
					<view v-else-if="loadError" class="status-box status-box-error"><text class="status-text">{{ loadError }}</text></view>
					<view v-else-if="filteredLifeExperiences.length === 0" class="status-box"><text class="status-text">暂无人生事件数据</text></view>
					<view v-else class="timeline-scroll-wrapper">
						<view class="center-marker"></view>
						<scroll-view class="timeline-scroll" ref="scrollViewRef" scroll-x="true" show-scrollbar="true" @scroll="onTimelineScroll" scroll-with-animation="true"
							:scroll-into-view="scrollIntoViewId" :scroll-left="scrollLeftValue" @touchstart="onScrollTouchStart" @touchend="onScrollTouchEnd" @touchcancel="onScrollTouchEnd">
							<view class="timeline-outer-container" :style="{ width: timelineOuterWidth + 'px' }">
								<view class="timeline-container" :style="{ width: timelineWidth + 'px', left: blankSpace + 'px' }">
									<view class="timeline-line"></view>
									<view class="phase-events-container">
										<view v-for="phaseExperience in processedPhaseExperiences" :key="phaseExperience.id" class="phase-event-block"
											:class="{ unselected: !isEventSelected(phaseExperience.id) }"
											:style="{ left: phaseExperience.left + 'px', width: phaseExperience.width + 'px', top: phaseExperience.top + 'px', backgroundColor: isEventSelected(phaseExperience.id) ? getPhaseColor(phaseExperience) : '#ccc', zIndex: phaseExperience.zIndex }">
										</view>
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
										<view class="event-node" :class="{ active: isActiveEventNode(group), unselected: !isGroupSelected(group) }"
											:style="{ left: getExperienceNodeLeft(group.dateKey) + 'px' }">
											<view class="node-icon-box" :style="isGroupSelected(group) ? getNodeIconStyle(group.experiences[0].label) : { background: '#f0f0f0', borderColor: '#ccc' }">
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

				<!-- 可勾选的事件列表 -->
				<view class="event-select-list">
					<view v-for="exp in displayExperiences" :key="exp.id" class="event-select-item" :class="{ selected: isEventSelected(exp.id) }" @click="toggleEvent(exp.id)">
						<view class="event-check-box" :class="{ checked: isEventSelected(exp.id) }"><text v-if="isEventSelected(exp.id)" class="check-mark">✓</text></view>
						<view class="event-select-info">
							<view class="event-select-top">
								<view class="event-label-row compact" :style="getCompactLabelStyle(exp.label)">
									<image class="event-label-icon" :src="getLabelIcon(exp.label)" mode="aspectFit"></image><text class="event-label-name">{{ getLabelText(exp.label) }}</text>
								</view>
								<text v-if="exp.visibility !== 'all'" class="event-privacy-tag">{{ exp.visibility === 'private' ? '仅自己可见' : '指定人可见' }}</text>
							</view>
							<text class="event-select-title">{{ exp.title }}</text>
							<text class="event-select-date">{{ getExperienceDateDesc(exp) }}</text>
						</view>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="showNameDialog" class="name-dialog-mask" @click="showNameDialog = false">
			<view class="name-dialog" @click.stop>
				<text class="name-dialog-title">分享名称</text>
				<input v-model="shareName" class="name-dialog-input" placeholder="为本次分享取一个名字" maxlength="20" />
				<view class="name-dialog-btns">
					<view class="name-dialog-btn cancel" @click="showNameDialog = false">取消</view>
					<view class="name-dialog-btn confirm" @click="doCreateShare">确认创建</view>
				</view>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
	import { computed, getCurrentInstance, nextTick, ref } from 'vue'
	import { onLoad } from '@dcloudio/uni-app'
	import { httpRequest } from '@/utils/request'
	import { getUserinfo } from '@/utils/userCache'
	import { useCareerDateTools } from './useCareerDateTools.js'
	import { CAREER_EVENT_TYPE_OPTIONS, getCareerLabelIcon, getCareerLabelText, getCareerLabelTheme, getCareerPhaseColor, formatCareerDate } from './useCareerDisplay.js'
	import { useCareerTimelineScroll2 } from './useCareerTimelineScroll2.js'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const CONSTS = { SCROLL_DEBOUNCE_TIME: 5, BLANK_SPACE_RATIO: 0.5, SCROLL_TIMEOUT_DELAY: 50, MAX_AGE: 120, PHASE_EVENT_HEIGHT: 20, PHASE_EVENT_GAP: 8, PHASE_EVENT_BASE_TOP: 120,
		MAX_PHASE_EVENT_LAYER: 3 }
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

	const targetUid = ref('')
	const loading = ref(true)
	const loadError = ref('')
	const rawCharacter = ref({ username: '', avatar_url: '', introduction: '', birthday: '', deathday: '' })
	const lifeExperiences = ref([])
	const currentMyUid = ref('')
	const isExperienceMode = ref(false)

	const character = ref({ username: '', avatar_url: '', introduction: '', birthday: '', deathday: '', isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0,
		endMonth: 0 })
	const currentLeftYear = ref(0)
	const currentLeftMonth = ref(0)
	const startDate = ref('')
	const endDate = ref('')
	const currentDate = ref('')
	const nearest5YearScale = ref(0)
	const nearestExperiences = ref([])
	const scrollLeftValue = ref(0)
	const processedPhaseExperiences = ref([])
	const granularityOptions = ref([{ label: '1年/屏幕宽度', value: 1 }, { label: '5年/屏幕宽度', value: 5 }])
	const granularityIndex = ref(0)
	const activeFilterLabels = ref([])
	const selectedEventIds = ref(new Set())
	const editShareId = ref("")
	const shareName = ref("")
	const showNameDialog = ref(false)
	const hideAge = ref(false)
	const rangeStart = ref('')
	const rangeEnd = ref('')

	const eventTypeOptions = CAREER_EVENT_TYPE_OPTIONS
	const currentGranularity = computed(() => granularityOptions.value[granularityIndex.value].value)
	const isBirthdayMissingForEdit = computed(() => !String(rawCharacter.value.birthday || '').trim())

	const availableEventTypeOptions = computed(() => {
		const labelSet = new Set(lifeExperiences.value.map(item => item.label || 'record'))
		return eventTypeOptions.filter(item => labelSet.has(item.value))
	})

	const filteredLifeExperiences = computed(() => {
		let list = lifeExperiences.value
		if (activeFilterLabels.value.length > 0) {
			list = list.filter(experience => activeFilterLabels.value.includes(experience.label || 'record'))
		}
		if (rangeStart.value) {
			list = list.filter(experience => {
				const d = experience.start_date || experience.date || ''
				return d >= rangeStart.value
			})
		}
		if (rangeEnd.value) {
			list = list.filter(experience => {
				const d = experience.start_date || experience.date || ''
				return d <= rangeEnd.value
			})
		}
		return list
	})

	const { parseDate, getTotalMonthsBetweenDates, addMonthsToDate, calculateAge, addYearsToDate, getCurrentDateStr } = useCareerDateTools()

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
		if (currentGranularity.value === 1) return list
		return []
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
	const displayExperiences = computed(() => {
		return filteredLifeExperiences.value.sort((a, b) => (a.date || '').localeCompare(b.date || ''))
	})
	const currentAge = computed(() => {
		if (!currentLeftYear.value || !character.value.birthYear) return 0
		return currentLeftYear.value - character.value.birthYear
	})
	const currentAgeLabel = computed(() => hideAge.value ? '' : `${Math.max(currentAge.value, 0)}岁`)
	const totalCount = computed(() => lifeExperiences.value.length)
	const selectedCount = computed(() => selectedEventIds.value.size)

	function getYearFromDate(d) { const y = parseInt(String(d || '').split('-')[0] || 0, 10); return Number.isNaN(y) ? 0 : y }

	function getMonthFromDate(d) { const m = parseInt(String(d || '').split('-')[1] || 0, 10); return Number.isNaN(m) ? 0 : m }

	function getDateGroupKey(d) { const [y, m] = String(d || '').split('-'); return `${y}-${m}` }

	function getLabelText(l) { return getCareerLabelText(l) }

	function getLabelIcon(l) { return getCareerLabelIcon(l) }

	function getPhaseColor(p) { return getCareerPhaseColor(p) }

	function getFilterTagStyle(label, active) { const t = getCareerLabelTheme(label); return active ? { background: t.softBg, borderColor: t.border } : {} }

	function getNodeIconStyle(label) { const t = getCareerLabelTheme(label); return { background: t.softBg, borderColor: t.primary, boxShadow: `0 4rpx 10rpx ${t.glow}` } }

	function getCompactLabelStyle(label) { const t = getCareerLabelTheme(label); return { background: t.softBg, border: '1rpx solid ' + t.border } }

	function isActiveYearMark(year) { if (!year) return false; return Number(year) === Number(currentGranularity.value === 1 ? currentLeftYear.value : nearest5YearScale.value) }

	function isActiveMonthMark(mi) { if (!mi || currentGranularity.value !== 1) return false; return Number(mi.year) === Number(currentLeftYear.value) && Number(mi.month) === Number(currentLeftMonth
			.value) }

	function isActiveEventNode(g) {
		if (!g?.dateKey) return false
		const [yy, mm] = String(g.dateKey).split('-')
		const gy = Number(yy || 0),
			gm = Number(mm || 0)
		if (currentGranularity.value === 1) return gy === Number(currentLeftYear.value) && gm === Number(currentLeftMonth.value)
		return gy === Number(nearest5YearScale.value)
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
		if (!exp) return ''
		if (exp.is_phase_event) return (exp.start_date || '') + ' - ' + (exp.end_date || '')
		return exp.date || ''
	}

	function setFilterLabel(label) {
		if (!label) { activeFilterLabels.value = []; } else {
			const arr = [...activeFilterLabels.value]
			const idx = arr.indexOf(label)
			if (idx >= 0) arr.splice(idx, 1)
			else {
				arr.push(label)
				// only deselect all on first tag added
				if (arr.length === 1) selectedEventIds.value = new Set()
			}
			activeFilterLabels.value = arr
			// select events matching current filters
			if (arr.length > 0) {
				const matchIds = new Set(lifeExperiences.value.filter(e => arr.includes(e.label || 'record')).map(e => e.id))
				selectedEventIds.value = matchIds
			}
		}
		processPhaseExperiences()
		calculateNearestExperiences()
	}

	function processPhaseExperiences() {
		if (!character.value.birthday || filteredLifeExperiences.value.length === 0) { processedPhaseExperiences.value = []; return }
		const phaseExps = filteredLifeExperiences.value.filter(e => e.is_phase_event && e.start_date && e.end_date).sort((a, b) => new Date(a.start_date) - new Date(b.start_date))
		const rpxToPx = screenWidth / 750
		const ph = CONSTS.PHASE_EVENT_HEIGHT * rpxToPx,
			pg = CONSTS.PHASE_EVENT_GAP * rpxToPx,
			bt = CONSTS.PHASE_EVENT_BASE_TOP * rpxToPx
		const occ = []
		const tss = String(timelineStartDate.value || '').trim()
		if (!tss) { processedPhaseExperiences.value = []; return }
		processedPhaseExperiences.value = phaseExps.map(exp => {
			const sm = getTotalMonthsBetweenDates(tss, exp.start_date)
			const em = getTotalMonthsBetweenDates(tss, exp.end_date)
			const left = sm * monthUnitWidth.value
			const width = Math.max((em - sm) * monthUnitWidth.value, monthUnitWidth.value)
			let top = bt,
				zi = 1,
				oc = 0
			for (const o of occ) {
				if (!(em <= o.startMonths || sm >= o.endMonths)) { oc++; if (oc <= CONSTS.MAX_PHASE_EVENT_LAYER) { top = bt - (oc * (ph + pg));
						zi = oc + 1 } }
			}
			occ.push({ startMonths: sm, endMonths: em, top, height: ph })
			return { ...exp, left, width, top, zIndex: zi, label: exp.label || 'record' }
		})
	}

	function isExperienceInCurrentRange(exp) {
		if (exp.is_phase_event) {
			const es = new Date(exp.start_date);
			es.setHours(0, 0, 0, 0)
			const ee = new Date(exp.end_date);
			ee.setHours(23, 59, 59, 999)
			const cs = new Date(currentLeftYear.value, currentLeftMonth.value - 1, 1, 0, 0, 0)
			const ce = new Date(currentLeftYear.value, currentLeftMonth.value, 0, 23, 59, 59, 999)
			return !(ce < es || cs > ee)
		}
		const ey = getYearFromDate(exp.date),
			em = getMonthFromDate(exp.date)
		if (currentGranularity.value === 1) return ey === currentLeftYear.value && em === currentLeftMonth.value
		return ey === nearest5YearScale.value
	}

	function calculateNearestExperiences() {
		if (filteredLifeExperiences.value.length === 0) { nearestExperiences.value = []; return }
		nearestExperiences.value = filteredLifeExperiences.value.filter(isExperienceInCurrentRange)
	}

	const { onTimelineScroll, onScrollTouchStart, onScrollTouchEnd, scrollToTargetYear, changeYear, onDateChange } = useCareerTimelineScroll2({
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

	function clearRange() {
		rangeStart.value = ''
		rangeEnd.value = ''
		processPhaseExperiences()
		calculateNearestExperiences()
	}

	function formatRangeDate(dateStr) {
		if (!dateStr) return ''
		const [y, m, d] = dateStr.split('-')
		return `${y}年${m}月${d}日`
	}

	function onRangeStartChange(e) {
		rangeStart.value = e.detail.value
		processPhaseExperiences()
		calculateNearestExperiences()
	}

	function onRangeEndChange(e) {
		rangeEnd.value = e.detail.value
		processPhaseExperiences()
		calculateNearestExperiences()
	}

	function switchGranularity(index) {
		if (granularityIndex.value === index) return
		granularityIndex.value = index
		nextTick(() => { processPhaseExperiences();
			scrollToTargetYear(currentLeftYear.value, currentLeftMonth.value);
			calculateNearestExperiences() })
	}

	// 选择逻辑
	function isEventSelected(id) { return selectedEventIds.value.has(id) }

function toggleEvent(id) {
		const s = new Set(selectedEventIds.value)
		if (s.has(id)) {
			s.delete(id)
		} else {
			s.add(id)
			const exp = lifeExperiences.value.find(e => e.id === id)
			if (exp && exp.visibility !== 'all') {
				uni.showToast({ title: '此事件为非公开事件，他人可通过分享查看', icon: 'none', duration: 2000 })
			}
		}
		selectedEventIds.value = s
	}

	function isGroupSelected(group) { if (!group?.experiences) return false; return group.experiences.some(e => selectedEventIds.value.has(e.id)) }

	async function handleConfirm() {
		if (selectedCount.value === 0) { uni.showToast({ title: '请至少选择一个事件', icon: 'none' }); return }
		if (!editShareId.value) shareName.value = ''
		showNameDialog.value = true
	}
	async function doCreateShare() {
			showNameDialog.value = false
			const shareTitle = shareName.value || '未命名分享'
			try {
				const isEdit = !!editShareId.value
				const api = isEdit ? '/update_share' : '/create_share'
				const body = isEdit ? {
					share_id: editShareId.value, title: shareTitle, event_ids: [...selectedEventIds.value],
					hide_age: hideAge.value,
					time_range: { start_time: rangeStart.value || '', end_time: rangeEnd.value || '' }
				} : {
					target_uid: targetUid.value, title: shareTitle, event_ids: [...selectedEventIds.value],
					hide_age: hideAge.value,
					time_range: { start_time: rangeStart.value || '', end_time: rangeEnd.value || '' }
				}
				const r = await httpRequest(api, body, { method: 'POST', needToken: true })
				if (r?.code === 200) {
					const okMsg = isEdit ? '分享已更新' : '分享创建成功'
						uni.showModal({ title: isEdit ? '修改成功' : '创建成功', content: okMsg, showCancel: false, success: () => uni.navigateBack() })
					}
					else { uni.showToast({ title: r?.message || (isEdit ? '修改失败' : '创建失败'), icon: 'none' }) }
				} catch (e) { uni.showToast({ title: '创建失败', icon: 'none' }) }
			}

			function handleCancel() { uni.navigateBack() }

			function initCharacterInfo() {
				const bday = rawCharacter.value.birthday || getCurrentDateStr()
				const origDeath = rawCharacter.value.deathday || ''
				character.value = { username: rawCharacter.value.username || '未命名', avatar_url: rawCharacter.value.avatar_url || defaultAvatar, introduction: rawCharacter.value.introduction || '',
					birthday: bday, deathday: origDeath, isDead: false, age: 0, birthYear: 0, birthMonth: 0, deathYear: 0, deathMonth: 0, endYear: 0, endMonth: 0 }
				const bd = parseDate(bday);
				character.value.birthYear = bd.year;
				character.value.birthMonth = bd.month || 1
				if (origDeath) { character.value.isDead = true;
					character.value.age = calculateAge(bday, origDeath); const dd = parseDate(origDeath);
					character.value.deathYear = dd.year;
					character.value.deathMonth = dd.month || 1; const ce = addMonthsToDate(origDeath, 1);
					character.value.endYear = ce.year;
					character.value.endMonth = ce.month } else { const today = getCurrentDateStr(); const ca = calculateAge(bday, today); if (ca <= CONSTS.MAX_AGE) { character.value.isDead = false;
						character.value.age = ca;
						character.value.deathday = today; const dd = parseDate(today);
						character.value.deathYear = dd.year;
						character.value.deathMonth = dd.month || 1; const ce = addMonthsToDate(today, 1);
						character.value.endYear = ce.year;
						character.value.endMonth = ce.month } else { character.value.isDead = true;
						character.value.age = CONSTS.MAX_AGE; const ad = addYearsToDate(bday, CONSTS.MAX_AGE);
						character.value.deathday = ad; const dd = parseDate(ad);
						character.value.deathYear = dd.year;
						character.value.deathMonth = dd.month || 1; const ce = addMonthsToDate(ad, 1);
						character.value.endYear = ce.year;
						character.value.endMonth = ce.month } }
				startDate.value = character.value.birthday;
				endDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
				currentLeftYear.value = character.value.endYear;
				currentLeftMonth.value = character.value.endMonth
				currentDate.value = `${character.value.endYear}-${String(character.value.endMonth).padStart(2, '0')}-01`
				nearest5YearScale.value = character.value.endYear
			}

			onLoad(async (options) => {
				targetUid.value = options?.target_uid || ""
				editShareId.value = options?.share_id || ""
				try {
					// Fetch user info for character data
					const userinfo = await getUserinfo(targetUid.value)
					if (userinfo?.uid) {
						const ui = userinfo || {}
						rawCharacter.value = { username: ui.nickname || '未命名', avatar_url: ui.avatar_display_url || ui.avatar || defaultAvatar, introduction: ui.bio || '', birthday: ui
								.birthday || '', deathday: ui.deathday || '' }
					}
					// Fetch career list
					const careerRes = await httpRequest('/get_career_list', { get_uid: targetUid.value, id: targetUid.value, uid: targetUid.value }, { method: 'POST', needToken: true })
					const eventList = careerRes?.event_list || []
					lifeExperiences.value = eventList.map(ed => {
						const visibility = String(ed.visibility || 'all').trim() || 'all'
						return { id: ed.event_id, date: ed.start_date || ed.date || '', start_date: ed.start_date || '', end_date: ed.end_date || '', is_phase_event: !!(ed
								.is_phase_event || ed.is_Stage), label: ed.event_tag || ed.label || 'record', title: ed.title || '无标题', content: ed.content || '', visibility }
					}).filter(Boolean)

					if (editShareId.value) {
						const shareRes = await httpRequest('/get_share_list', { target_uid: targetUid.value }, { method: 'POST', needToken: true, showErrorToast: false })
						const shares = shareRes?.data?.share_list || []
						const cur = shares.find(s => s.share_id === editShareId.value)
						selectedEventIds.value = new Set(cur?.event_ids || [])
						shareName.value = cur?.title || ""
						hideAge.value = !!cur?.hide_age
						if (cur?.time_range && typeof cur.time_range === 'object') {
							rangeStart.value = cur.time_range.start_time || ''
							rangeEnd.value = cur.time_range.end_time || ''
						}
					} else {
						selectedEventIds.value = new Set(lifeExperiences.value.filter(e => e.visibility === 'all').map(e => e.id))
					}
					initCharacterInfo()
					await nextTick()
					processPhaseExperiences()
					calculateNearestExperiences()
				} catch (e) { console.error('load error', e);
					loadError.value = '加载失败' } finally { loading.value = false }
			})
</script>

<style scoped>
	.share-create-container {
		width: 100vw;
		min-height: 100vh;
		background: linear-gradient(180deg, #f8f3ea 0%, #efe4d1 100%);
	}

	.share-navbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 20rpx 24rpx;
		background: rgba(255, 251, 244, 0.96);
		border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	}

	.share-nav-title {
		font-size: 32rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.share-nav-btn {
		font-size: 26rpx;
		padding: 10rpx 20rpx;
		border-radius: 999rpx;
	}

	.share-nav-btn.confirm {
		background: linear-gradient(135deg, #8a6d3b, #6f5647);
		color: #fff;
		font-weight: 600;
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
		background: #faf8f3;
		border-radius: 22rpx;
		padding: 36rpx;
		display: flex;
		flex-direction: column;
		gap: 24rpx;
	}

	.name-dialog-title {
		font-size: 30rpx;
		font-weight: 700;
		color: #5d4037;
		text-align: center;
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
		color: #5d4037;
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
		font-weight: 600;
	}

	.name-dialog-btn.cancel {
		background: rgba(138, 109, 59, 0.08);
		color: #8a6d3b;
	}

	.name-dialog-btn.confirm {
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #fff;
	}

	.share-nav-btn.cancel {
		color: #8a6d3b;
	}




	.page-scroll {
		height: calc(100vh - 90rpx);
	}

	.share-inner {
		padding: 20rpx;
	}

	.share-top-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16rpx 24rpx;
		background: rgba(255, 251, 244, 0.96);
	}

	.share-top-title {
		font-size: 28rpx;
		font-weight: 700;
		color: #5d4037;
	}

	.share-top-count {
		font-size: 24rpx;
		color: #8a6d3b;
		font-weight: 600;
	}

	.select-summary {
		text-align: center;
		margin-bottom: 14rpx;
		padding: 12rpx;
		background: rgba(138, 109, 59, 0.08);
		border-radius: 12rpx;
		font-size: 26rpx;
		color: #5d4037;
		font-weight: 600;
	}

	.privacy-section {
		background: rgba(255, 251, 244, 0.96);
		border: 1rpx solid rgba(138, 109, 59, 0.12);
		border-radius: 22rpx;
		padding: 20rpx;
		margin-bottom: 22rpx;
	}

	.privacy-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 10rpx 0;
	}

	.privacy-label {
		font-size: 26rpx;
		font-weight: 600;
		color: #5d4037;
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
		color: #5d4037;
		white-space: nowrap;
	}

	.range-separator {
		font-size: 26rpx;
		font-weight: 700;
		color: #8a6d3b;
	}

	.range-clear {
		font-size: 22rpx;
		color: #c0392b;
		padding: 12rpx 16rpx;
	}

	/* selector-container + timeline-card styles from career2 */
	.selector-container,
	.timeline-card,
	.nearest-event-box {
		background: rgba(255, 251, 244, 0.96);
		border: 1rpx solid rgba(138, 109, 59, 0.12);
		border-radius: 22rpx;
		box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.08);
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
		border-color: #8a6d3b;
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
		gap: 12rpx;
		padding: 18rpx 20rpx;
		background: #f8f2e7;
		border-radius: 18rpx;
		border: 1rpx solid rgba(138, 109, 59, 0.12);
	}

	.picker-btn {
		width: 100%;
		justify-content: space-between;
		white-space: nowrap;
	}

	.time-label,
	.age-label {
		white-space: nowrap;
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
		color: #fff;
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

	.phase-event-block.unselected {
		opacity: 0.2;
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

	.ruler-mark {
		top: 146rpx;
	}

	.mark-line {
		width: 2rpx;
		height: 64rpx;
		background: rgba(138, 109, 59, 0.22);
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
		position: absolute;
		top: 70rpx;
		transform: translateX(-50%);
		display: flex;
		flex-direction: column;
		align-items: center;
		transition: transform 0.22s ease;
	}

	.event-node.active {
		transform: translateX(-50%) translateY(-13rpx) scale(1.12);
		z-index: 8;
	}

	.event-node.unselected {
		opacity: 0.25;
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
	.empty-tip {
		min-height: 100rpx;
		display: flex;
		align-items: center;
		justify-content: center;
		text-align: center;
		border-radius: 18rpx;
		background: rgba(245, 236, 222, 0.7);
	}

	.status-box-error {
		background: rgba(255, 235, 230, 0.9);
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
		border-radius: 14rpx;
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
		background: #8a6d3b;
		border-color: #8a6d3b;
	}

	.check-mark {
		color: #fff;
		font-size: 22rpx;
		font-weight: 700;
	}

	.event-select-info {
		flex: 1;
		min-width: 0;
	}

	.event-select-top {
		display: flex;
		align-items: center;
		gap: 6rpx;
		margin-bottom: 4rpx;
	}

	.event-label-row.compact {
		display: inline-flex;
		align-items: center;
		gap: 4rpx;
		padding: 4rpx 10rpx;
		border-radius: 999rpx;
	}

	.event-label-icon {
		width: 24rpx;
		height: 24rpx;
	}

	.event-label-name {
		font-size: 22rpx;
		color: #7a6358;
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
		font-weight: 600;
		color: #5d4037;
		display: block;
	}

	.event-select-date {
		font-size: 22rpx;
		color: #9a7d63;
		display: block;
		margin-top: 4rpx;
	}
</style>