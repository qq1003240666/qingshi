import { nextTick } from 'vue'

export function useCareerTimelineScroll2(options) {
	const {
		instance,
		scrollViewRef,
		queryScrollLeft,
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
		viewportWidth,
		CONSTS,
		calculateNearestExperiences,
		getTimelineStartDate,
		getTimelineEndDate,
		getTotalMonthsBetweenDates,
		addMonthsToDate
	} = options

	const runCalculateNearestExperiences = () => {
		if (typeof calculateNearestExperiences === 'function') {
			calculateNearestExperiences()
		}
	}

	// 保存滚动过程中最新的 scrollLeft，避免松手时异步查询返回 0
	let latestScrollLeft = 0

	const getViewportWidth = () => Number(viewportWidth?.value || viewportWidth || 0)
	const getStartDateText = () => String(typeof getTimelineStartDate === 'function' ? getTimelineStartDate() : '').trim()
	const getEndDateText = () => String(typeof getTimelineEndDate === 'function' ? getTimelineEndDate() : '').trim()
	const getMaxMonthOffset = () => {
		const startDateText = getStartDateText()
		const endDateText = getEndDateText()
		if (!startDateText || !endDateText) {
			return 0
		}
		return Math.max(getTotalMonthsBetweenDates(startDateText, endDateText), 0)
	}

	const normalizeMonthOffset = (monthOffset) => {
		const safeOffset = Math.floor(Number(monthOffset || 0))
		return Math.min(Math.max(safeOffset, 0), getMaxMonthOffset())
	}

	const getTimelineCenterMonthOffset = (scrollLeft) => {
		if (monthUnitWidth.value <= 0) {
			return 0
		}
		const screenCenterPos = Number(scrollLeft || 0) + (getViewportWidth() / 2)
		const timelineCenterPos = screenCenterPos - blankSpace.value
		// 浏览器会将 scrollLeft 取整，避免落在刻度左侧不足半个像素时退回上个月。
		return normalizeMonthOffset((timelineCenterPos + 0.5) / monthUnitWidth.value)
	}

	const applyMonthOffsetToCurrentDate = (monthOffset) => {
		const startDateText = getStartDateText()
		if (!startDateText) {
			return
		}
		const targetDate = addMonthsToDate(startDateText, normalizeMonthOffset(monthOffset))
		currentLeftYear.value = Number(targetDate.year || 0)
		currentLeftMonth.value = Number(targetDate.month || 1)
		currentDate.value = `${currentLeftYear.value}-${String(currentLeftMonth.value).padStart(2, '0')}-01`
		nearest5YearScale.value = currentLeftYear.value
	}

	const calculateScrollPosition = (scrollLeft) => {
		if (isArrowClicking.value) return
		applyMonthOffsetToCurrentDate(getTimelineCenterMonthOffset(scrollLeft))
		runCalculateNearestExperiences()
	}

	const handleScrollCalculate = (scrollLeft) => {
		clearTimeout(scrollEndTimer.value)
		scrollEndTimer.value = setTimeout(() => {
			calculateScrollPosition(scrollLeft)
		}, CONSTS.SCROLL_DEBOUNCE_TIME)
	}

	const onTimelineScroll = (e) => {
		const currentScrollLeft = Number(e?.detail?.scrollLeft || 0)
		latestScrollLeft = currentScrollLeft
		if (!isArrowClicking.value) {
			calculateScrollPosition(currentScrollLeft)
			handleScrollCalculate(currentScrollLeft)
		}
	}

	const onScrollTouchStart = () => {
		isDragging.value = true
		clearTimeout(scrollEndTimer.value)
		isArrowClicking.value = false
	}

	const onScrollTouchEnd = () => {
		isDragging.value = false
		isArrowClicking.value = false
		// 直接用滚动过程中保存的最新 scrollLeft，避免异步查询返回 0 导致时间回退
		calculateScrollPosition(latestScrollLeft)
	}

	const getScrollLeftByDate = (year, month = 1) => {
		const startDateText = getStartDateText()
		if (!startDateText || !year) {
			return 0
		}
		const targetDate = `${year}-${String(month).padStart(2, '0')}-01`
		const monthOffset = normalizeMonthOffset(getTotalMonthsBetweenDates(startDateText, targetDate))
		let targetScrollLeft = blankSpace.value + monthOffset * monthUnitWidth.value - (getViewportWidth() / 2)
		targetScrollLeft = Math.max(targetScrollLeft, 0)
		targetScrollLeft = Math.min(targetScrollLeft, Math.max(timelineOuterWidth.value - getViewportWidth(), 0))
		return targetScrollLeft
	}

	const normalizeTargetMonth = (targetYear, targetMonth = 1) => {
		const startDateText = getStartDateText()
		const endDateText = getEndDateText()
		if (!startDateText || !endDateText) {
			return { year: Number(targetYear || 0), month: Number(targetMonth || 1) || 1 }
		}
		const rawMonth = Math.min(Math.max(Number(targetMonth || 1) || 1, 1), 12)
		const targetDate = `${Number(targetYear || 0)}-${String(rawMonth).padStart(2, '0')}-01`
		const monthOffset = normalizeMonthOffset(getTotalMonthsBetweenDates(startDateText, targetDate))
		const normalizedDate = addMonthsToDate(startDateText, monthOffset)
		return { year: Number(normalizedDate.year || 0), month: Number(normalizedDate.month || 1) }
	}

	const scrollToTargetYear = async (targetYear, targetMonth = 1) => {
		const normalizedDate = normalizeTargetMonth(targetYear, targetMonth)
		if (!normalizedDate.year) {
			isArrowClicking.value = false
			return
		}
		currentLeftYear.value = normalizedDate.year
		currentLeftMonth.value = normalizedDate.month
		currentDate.value = `${normalizedDate.year}-${String(normalizedDate.month).padStart(2, '0')}-01`
		nearest5YearScale.value = normalizedDate.year
		await nextTick()
		const targetScrollLeft = getScrollLeftByDate(normalizedDate.year, normalizedDate.month)
		scrollIntoViewId.value = ''
		if (scrollLeftValue.value === targetScrollLeft) {
			scrollLeftValue.value = Math.max(targetScrollLeft - 1, 0)
			await nextTick()
		}
		latestScrollLeft = targetScrollLeft
		scrollLeftValue.value = targetScrollLeft
		_setSafeTimeout(() => {
			runCalculateNearestExperiences()
			isArrowClicking.value = false
		}, CONSTS.SCROLL_TIMEOUT_DELAY)
	}

	const changeYear = (step) => {
		isArrowClicking.value = true
		scrollToTargetYear(currentLeftYear.value + Number(step || 0), currentLeftMonth.value)
		_setSafeTimeout(() => {
			isArrowClicking.value = false
		}, 300)
	}

	const onDateChange = (e) => {
		isArrowClicking.value = true
		const selectedDate = String(e?.detail?.value || '').trim()
		// 兼容公元前日期，例如 '-551-09'
		const isBC = selectedDate.startsWith('-')
		const [yearText, monthText] = (isBC ? selectedDate.slice(1) : selectedDate).split('-')
		const year = Number(yearText) * (isBC ? -1 : 1)
		const month = Number(monthText)
		if (!year || !month) {
			isArrowClicking.value = false
			return
		}
		scrollToTargetYear(year, month)
		_setSafeTimeout(() => {
			isArrowClicking.value = false
		}, 300)
	}

	const _timers = []
	const _setSafeTimeout = (fn, delay) => {
		const id = setTimeout(fn, delay)
		_timers.push(id)
		return id
	}

	const cleanup = () => {
		clearTimeout(scrollEndTimer.value)
		_timers.forEach(id => clearTimeout(id))
		_timers.length = 0
	}

	return {
		onTimelineScroll,
		onScrollTouchStart,
		onScrollTouchEnd,
		getScrollLeftByDate,
		scrollToTargetYear,
		changeYear,
		onDateChange,
		cleanup
	}
}
