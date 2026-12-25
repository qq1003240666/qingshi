<template>
	<view>
		<view v-if="currentLeftYear && currentLeftMonth" class="current-age-container">
			<HistoryDatePicker
				class="date-picker"
				:model-value="currentDate"
				:min="startDate"
				:max="endDate"
				:allow-b-c="true"
				:clearable="false"
				precision="month"
				title="跳转到年月"
				@change="$emit('dateChange', { detail: { value: $event } })"
			>
				<view class="picker-btn">
					<text class="time-label">{{ formatCareerYear(currentLeftYear) }}年{{ currentLeftMonth }}月</text>
					<uni-icons type="arrow-down" size="16" color="var(--vus-primary)"></uni-icons>
				</view>
			</HistoryDatePicker>
			<view class="age-arrow-group">
				<view class="age-step vus-flex-center" aria-label="上一年" @click="$emit('changeYear', -1)">
					<uni-icons type="left" size="18" color="#ffffff" />
				</view>
				<text class="age-label">{{ currentAgeLabel }}</text>
				<view class="age-step vus-flex-center" aria-label="下一年" @click="$emit('changeYear', 1)">
					<uni-icons type="right" size="18" color="#ffffff" />
				</view>
			</view>
		</view>

		<view class="timeline-card">
			<view class="timeline-card-header">
				<view class="timeline-card-header-left vus-box nowrap items-center">
					<view class="year-seal" aria-hidden="true">年谱</view>
					<text class="timeline-card-title">生涯时间轴</text>
				</view>
				<view v-if="calendarEnabled" class="tab-btn calendar-mode-btn" :class="{ active: isCalendarMode }" @click="$emit('toggleCalendarMode')">
					<uni-icons type="calendar" size="17" :color="isCalendarMode ? '#fff' : 'var(--vus-primary)'" />
					<text class="calendar-mode-text">日历</text>
				</view>
				<view class="granularity-tabs">
					<view class="tab-btn" :class="{ active: !isCalendarMode && granularityIndex === 1 }" @click="$emit('switchGranularity', 1)">按月</view>
					<view class="tab-btn" :class="{ active: !isCalendarMode && granularityIndex === 0 }" @click="$emit('switchGranularity', 0)">按年</view>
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
			<view v-else-if="filteredLifeExperiences.length === 0 && !keepTimelineWhenEmpty" v-show="!isCalendarMode" class="status-box vus-flex-col">
				<image class="empty-journal" src="/static/icons/first-page.png" mode="aspectFit" lazy-load aria-hidden="true" />
				<text class="status-text">暂无生涯记录</text>
			</view>
			<view
				v-else
				class="timeline-scroll-wrapper"
				:class="{ 'h5-dragging': h5Dragging }"
				v-show="!isCalendarMode"
			>
				<view class="center-marker"></view>
				<scroll-view
					class="timeline-scroll"
					ref="scrollViewRef"
					scroll-x="true"
					:show-scrollbar="showTimelineScrollbar"
					@scroll="onRulerScroll"
					:scroll-with-animation="!resizing"
					:scroll-into-view="scrollIntoViewId"
					:scroll-left="scrollLeftValue"
					@touchstart="startRulerDrag"
					@touchend="$emit('scrollTouchEnd')"
					@touchcancel="$emit('scrollTouchEnd')"
				>
					<view class="timeline-outer-container" :style="{ width: timelineOuterWidth + 'px' }">
						<view class="timeline-container" :style="{ width: timelineWidth + 'px', left: blankSpace + 'px' }">
							<view class="timeline-line"></view>
							<view v-if="todayLeft >= 0" class="today-pin" :style="{ left: todayLeft + 'px' }"
								aria-label="今天添加生涯事件" @click.stop="emit('addToday')">
								<view class="today-icon-box">
									<text class="today-plus">＋</text>
								</view>
								<view class="today-vertical-line"></view>
							</view>
							<view class="phase-events-container">
								<view
									v-for="phaseExperience in processedPhaseExperiences"
									:key="phaseExperience.id"
									class="phase-event-block"
									:class="'phase-layer-' + phaseExperience.zIndex"
									:style="{
										left: phaseExperience.left + 'px',
										width: phaseExperience.width + 'px',

										backgroundColor: getPhaseColor(phaseExperience),
										zIndex: phaseExperience.zIndex
									}"
								></view>
							</view>
							<view class="year-ruler">
								<view v-for="year in rulerYears" :key="year" class="ruler-mark" :style="{ left: getYearRulerLeft(year) + 'px' }" :id="'year-' + year">
									<view class="mark-line" :class="{ active: isActiveYearMark(year) }"></view>
									<text class="mark-year" :class="{ active: isActiveYearMark(year) }">{{ year === 0 ? '公元元年' : formatCareerYear(year) + '年' }}</text>
								</view>
							</view>
							<view class="year-month-ruler" v-if="currentGranularity === 1">
								<view v-for="monthItem in monthRulerList" :key="monthItem.key" class="month-ruler-mark" :style="{ left: monthItem.left + 'px' }">
									<view class="month-mark-line" :class="{ active: isActiveMonthMark(monthItem) }"></view>
									<text class="month-mark-text" :class="{ active: isActiveMonthMark(monthItem) }">{{ monthItem.month }}月</text>
								</view>
							</view>
							<template v-for="group in groupedExperiences" :key="group.dateKey">
								<view class="event-node" :class="{ active: isActiveEventNode(group) }" :style="{ left: getExperienceNodeLeft(group.dateKey) + 'px' }" @click="handleEventNodeClick(group.experiences[0])">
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
				<view v-if="filteredLifeExperiences.length === 0" class="timeline-empty-overlay">
					<text class="status-text">暂无人生事件数据，可拖动时间轴加载其他年代</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, getCurrentInstance, onMounted, onUnmounted } from 'vue'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import { formatCareerYear } from '../useCareerDisplay'

defineProps({
	currentDate: { type: String, default: '' },
	startDate: { type: String, default: '' },
	endDate: { type: String, default: '' },
	currentLeftYear: { type: Number, default: 0 },
	currentLeftMonth: { type: Number, default: 0 },
	currentAgeLabel: { type: String, default: '' },
	calendarEnabled: { type: Boolean, default: true },
	isCalendarMode: { type: Boolean, default: false },
	granularityIndex: { type: Number, default: 1 },
	isBirthdayMissingForEdit: { type: Boolean, default: false },
	loading: { type: Boolean, default: false },
	loadError: { type: String, default: '' },
	// 无事件时是否仍渲染时间轴（分段懒加载场景需要，否则无法拖动触发加载）
	keepTimelineWhenEmpty: { type: Boolean, default: false },
	filteredLifeExperiences: { type: Array, default: () => [] },
	processedPhaseExperiences: { type: Array, default: () => [] },
	rulerYears: { type: Array, default: () => [] },
	monthRulerList: { type: Array, default: () => [] },
	groupedExperiences: { type: Array, default: () => [] },
	currentGranularity: { type: Number, default: 1 },
	nearest5YearScale: { type: Number, default: 0 },
	timelineOuterWidth: { type: Number, default: 0 },
	todayLeft: { type: Number, default: -1 },
	timelineWidth: { type: Number, default: 0 },
	blankSpace: { type: Number, default: 0 },
	scrollIntoViewId: { type: String, default: '' },
	scrollLeftValue: { type: Number, default: 0 },
	getPhaseColor: { type: Function, default: () => '' },
	getYearRulerLeft: { type: Function, default: () => 0 },
	isActiveYearMark: { type: Function, default: () => false },
	isActiveMonthMark: { type: Function, default: () => false },
	getExperienceNodeLeft: { type: Function, default: () => 0 },
	isActiveEventNode: { type: Function, default: () => false },
	getNodeIconStyle: { type: Function, default: () => ({}) },
	getLabelIcon: { type: Function, default: () => '' }
})

const emit = defineEmits(['addToday', 'dateChange', 'changeYear', 'toggleCalendarMode', 'switchGranularity', 'timelineScroll', 'scrollTouchStart', 'scrollTouchEnd', 'openExperienceDetail'])

const scrollViewRef = ref(null)
const childInstance = getCurrentInstance()

// 父页在窗口变化后重新测量并定位。期间浏览器会先按旧刻度裁剪滚动位置，
// 这些中间值不能用于反算选中月份。手动拖动优先。
const resizing = ref(false)
let resizeTimer
// #ifdef H5
let lastWindowWidth = 0
// #endif
function prepareRulerResize() {
	// #ifdef H5
	lastWindowWidth = window.innerWidth
	// #endif
	resizing.value = true
	clearTimeout(resizeTimer)
	resizeTimer = setTimeout(() => { resizing.value = false }, 350)
}

function onRulerScroll(event) {
	// #ifdef H5
	// H5 容器变宽时 scroll 事件可能比 uni 的窗口回调更早到达。
	if (lastWindowWidth && lastWindowWidth !== window.innerWidth) prepareRulerResize()
	// #endif
	if (!resizing.value) emit('timelineScroll', event)
}

function startRulerDrag() {
	resizing.value = false
	emit('scrollTouchStart')
}

// H5 端隐藏底部横向滚动条（已支持鼠标拖动，不需要滚动条占位）
let showTimelineScrollbar = true
// #ifdef H5
showTimelineScrollbar = false
// #endif

function queryScrollLeft() {
	return new Promise((resolve) => {
		uni.createSelectorQuery().in(childInstance).select('.timeline-scroll').fields({ scrollLeft: true }).exec((res) => {
			resolve(Number(res?.[0]?.scrollLeft || 0))
		})
	})
}

// 返回时间轴滚动区的真实宽度（px）。
// H5 桌面端内容区被限宽（uni-page-body max-width: 960px），不能用窗口宽度推算，
// 必须以实际渲染宽度为准，否则中心点、按年跳转、拖动反算月份都会偏移。
function queryScrollViewWidth() {
	return new Promise((resolve) => {
		uni.createSelectorQuery().in(childInstance).select('.timeline-scroll').boundingClientRect().exec((res) => {
			let width = Number(res?.[0]?.width || 0)
			// #ifdef H5
			if (!width) {
				const el = document.querySelector('.timeline-scroll')
				width = Number(el?.getBoundingClientRect?.().width || 0)
			}
			// #endif
			resolve(width)
		})
	})
}

// ------------------------------------------------------------------
// H5 端鼠标拖动时间轴
// 小程序 / App 的 scroll-view 支持手指拖动；H5 端浏览器不会把鼠标按住拖动
// 转成横向滚动，只能拖底部滚动条，这里补一套鼠标拖拽逻辑（仅 H5 生效）
// 说明：H5 下 <view> 的 mousedown 不一定能可靠透传，因此统一在 document 上
// 监听，再从事件目标反查对应的滚动容器。
// ------------------------------------------------------------------
const h5Dragging = ref(false)
let h5JustDragged = false
let h5JustDraggedTimer = null
let activeH5Drag = null

function stopH5Drag() {
	if (!activeH5Drag) return
	window.removeEventListener('mousemove', activeH5Drag.move)
	window.removeEventListener('mouseup', activeH5Drag.up)
	activeH5Drag = null
}

// 从事件目标向上找到本组件时间轴的滚动容器
// 注意：uni-app H5 的 scroll-view 是三层结构：
//   <uni-scroll-view class="timeline-scroll">
//     <div class="uni-scroll-view">            ← 外层容器，无 overflow
//       <div class="uni-scroll-view" style="overflow-x:auto">  ← 真正滚动的这层
//         <div class="uni-scroll-view-content">…
// 所以不能简单取第一个 .uni-scroll-view，必须按 overflow-x 判断哪层可滚动。
function resolveH5ScrollEl(event) {
	const target = event?.target
	if (!target || typeof target.closest !== 'function') return null
	const scrollViewEl = target.closest('.timeline-scroll')
	if (!scrollViewEl) return null
	const isScrollableX = (el) => {
		const overflowX = window.getComputedStyle(el).overflowX
		return (overflowX === 'auto' || overflowX === 'scroll') && el.scrollWidth > el.clientWidth
	}
	const uniScrollList = scrollViewEl.querySelectorAll('.uni-scroll-view')
	for (const el of uniScrollList) {
		if (isScrollableX(el)) return el
	}
	for (const el of scrollViewEl.querySelectorAll('*')) {
		if (isScrollableX(el)) return el
	}
	// 兜底：最内层的 .uni-scroll-view 就是 H5 下带 overflow-x:auto 的滚动层
	return uniScrollList.length ? uniScrollList[uniScrollList.length - 1] : null
}

function handleDocumentMouseDown(event) {
	// #ifdef H5
	if (!event || Number(event.button || 0) !== 0) return
	const scrollEl = resolveH5ScrollEl(event)
	if (!scrollEl) return
	// 落在原生滚动条上的按下交给浏览器处理，不要拦截，否则滚动条会拖不动
	const rect = scrollEl.getBoundingClientRect?.()
	if (rect) {
		const offsetX = Number(event.clientX || 0) - Number(rect.left || 0)
		const offsetY = Number(event.clientY || 0) - Number(rect.top || 0)
		if (offsetY > scrollEl.clientHeight || offsetX > scrollEl.clientWidth) return
	}
	// 阻止默认行为，避免拖动过程中选中文字或触发图片原生拖拽
	event.preventDefault()
	stopH5Drag()
	const startX = Number(event.clientX || 0)
	const startScrollLeft = Number(scrollEl.scrollLeft || 0)
	let movedDistance = 0
	h5Dragging.value = true
	startRulerDrag()
	const handleMouseMove = (moveEvent) => {
		const deltaX = Number(moveEvent.clientX || 0) - startX
		if (Math.abs(deltaX) > movedDistance) {
			movedDistance = Math.abs(deltaX)
		}
		scrollEl.scrollLeft = startScrollLeft - deltaX
		// 主动补发一次滚动事件，保证父级记录的 scrollLeft 与真实位置一致
		emit('timelineScroll', { detail: { scrollLeft: Number(scrollEl.scrollLeft || 0) } })
	}
	const handleMouseUp = () => {
		stopH5Drag()
		h5Dragging.value = false
		if (movedDistance > 5) {
			// 拖动结束后的 click 不应被当作“打开事件详情”
			h5JustDragged = true
			clearTimeout(h5JustDraggedTimer)
			h5JustDraggedTimer = setTimeout(() => {
				h5JustDragged = false
			}, 300)
		}
		emit('scrollTouchEnd')
	}
	activeH5Drag = { move: handleMouseMove, up: handleMouseUp }
	window.addEventListener('mousemove', handleMouseMove)
	window.addEventListener('mouseup', handleMouseUp)
	// #endif
}

onMounted(() => {
	uni.onWindowResize(prepareRulerResize)
	// #ifdef H5
	lastWindowWidth = window.innerWidth
	document.addEventListener('mousedown', handleDocumentMouseDown, { passive: false })
	// #endif
})

onUnmounted(() => {
	uni.offWindowResize(prepareRulerResize)
	clearTimeout(resizeTimer)
	// #ifdef H5
	document.removeEventListener('mousedown', handleDocumentMouseDown)
	// #endif
	stopH5Drag()
	clearTimeout(h5JustDraggedTimer)
})

function handleEventNodeClick(experience) {
	// H5 拖动结束瞬间触发的 click 忽略，避免误打开详情
	if (h5JustDragged) {
		h5JustDragged = false
		return
	}
	emit('openExperienceDetail', experience)
}

defineExpose({ scrollViewRef, queryScrollLeft, queryScrollViewWidth })
</script>

<style scoped>
.current-age-container {
	margin-top: 18rpx;
	margin-bottom: 22rpx;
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
	height: 72rpx;
	padding: 0 20rpx;
	box-sizing: border-box;
	border-radius: 10rpx;
}

.picker-btn {
	width: 100%;
	justify-content: space-between;
	white-space: nowrap;
	background: #f8f2e7;
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 18rpx;
	cursor: pointer;
}

.time-label {
	font-size: 28rpx;
	font-weight: 600;
}

.time-label,
.age-label {
	display: block;
	line-height: 1.2;
	white-space: nowrap;
	flex-shrink: 0;
	color: var(--vus-text-muted);
}

.age-arrow-group {
	flex: 0 0 auto;
	padding: 0;
	gap: 0;
	font-size: 27rpx;
	min-width: 148rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	border: none;
	border-radius: 30rpx;
	box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.16);
}

.age-step {
	width: 76rpx;
	height: 100%;
	cursor: pointer;
}

.age-arrow-group .age-label {
	color: #fff;
}

.timeline-card {
	padding: 20rpx;
	margin-bottom: 22rpx;
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	border-radius: 22rpx;
	box-shadow: var(--vus-shadow-sm);
}

.timeline-card-header {
	padding-bottom: 14rpx;
	margin-bottom: 8rpx;
	border-bottom: 1rpx solid var(--vus-hairline);
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.timeline-card-header-left {
	flex: 1;
	min-width: 0;
	gap: 10rpx;
}

.year-seal {
	box-sizing: content-box;
	width: 1em;
	padding: 4rpx 6rpx;
	background: #9b4733;
	color: #fff8ec;
	border-radius: 6rpx;
	font: 600 22rpx/1.05 "Songti SC", SimSun, serif;
	text-align: center;
	flex-shrink: 0;
}

.timeline-card-title {
	display: block;
	font-family: "Songti SC", SimSun, serif;
	letter-spacing: 0.06em;
	font-size: 30rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.granularity-tabs {
	display: inline-flex;
	align-items: center;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
}

.tab-btn {
	height: 64rpx;
	padding: 0 20rpx;
	cursor: pointer;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	font-size: 25rpx;
	color: var(--vus-text-secondary);
	border-radius: 32rpx;
	box-sizing: border-box;
}

.tab-btn.active {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #ffffff;
}

.calendar-mode-btn {
	display: inline-flex;
	align-items: center;
	background: rgba(138, 109, 59, 0.1);
}



.calendar-mode-btn.active {
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
	color: #fff;
}

.calendar-mode-text {
	margin-left: 4rpx;
}

.timeline-warning-box {
	padding: 16rpx;
	margin-bottom: 12rpx;
	border-radius: 12rpx;
	background: rgba(255, 193, 7, 0.12);
	border: 1rpx solid rgba(255, 193, 7, 0.3);
}

.timeline-warning-text {
	font-size: 24rpx;
	color: #b8860b;
}

.status-box {
	padding: 40rpx 0;
	text-align: center;
}

.empty-journal {
	width: 216rpx;
	height: 108rpx;
	display: block;
	margin: 0 auto 18rpx;
}

.status-box-error {
	background: rgba(255, 0, 0, 0.04);
}

.status-text {
	font-size: 26rpx;
	color: var(--vus-text-muted);
}

.timeline-scroll-wrapper {
	position: relative;
}

/* #ifdef H5 */
/* H5 端支持鼠标按住拖动时间轴，给出可拖拽的光标提示 */
.timeline-scroll-wrapper {
	cursor: grab;
	user-select: none;
}

.timeline-scroll-wrapper.h5-dragging {
	cursor: grabbing;
}

.timeline-scroll-wrapper.h5-dragging .event-node {
	cursor: grabbing;
}

/* H5 端隐藏时间轴底部横向滚动条（滚动条样式在各浏览器实现不同，这里一并处理） */
.timeline-scroll :deep(.uni-scroll-view)::-webkit-scrollbar {
	display: none;
	width: 0;
	height: 0;
}

.timeline-scroll :deep(.uni-scroll-view) {
	scrollbar-width: none;
	-ms-overflow-style: none;
}
/* #endif */

/* 空态提示叠加在时间轴之上，不阻断拖动 */
.timeline-empty-overlay {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 24rpx;
	text-align: center;
	pointer-events: none;
	z-index: 7;
}

.center-marker {
	position: absolute;
	left: 50%;
	top: 20rpx;
	transform: translateX(-50%);
	width: 2rpx;
	height: 240rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0) 0%, rgba(138, 109, 59, 0.24) 24%, rgba(138, 109, 59, 0.68) 50%, rgba(138, 109, 59, 0.24) 76%, rgba(138, 109, 59, 0) 100%);
	z-index: 6;
	pointer-events: none;
}

/* 中心金色菱形：给时间轴一个明确的"此刻"锚点 */
.center-marker::before {
	content: '';
	position: absolute;
	left: 50%;
	top: 190rpx;
	width: 22rpx;
	height: 22rpx;
	transform: translate(-50%, -50%) rotate(45deg);
	background: linear-gradient(135deg, #fffdf8 0%, #f0e4d0 60%, #ddc9a9 100%);
	border: 2rpx solid rgba(138, 109, 59, 0.7);
	box-shadow: 0 0 0 5rpx rgba(138, 109, 59, 0.08), 0 6rpx 16rpx rgba(93, 64, 55, 0.18);
}

/* 菱形外柔光，让中心点"亮"起来而不是一根灰线 */
.center-marker::after {
	content: '';
	position: absolute;
	left: 50%;
	top: 190rpx;
	width: 110rpx;
	height: 110rpx;
	transform: translate(-50%, -50%);
	background: radial-gradient(circle, rgba(138, 109, 59, 0.12) 0%, rgba(138, 109, 59, 0) 68%);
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
	/* 首尾刻度和图标可伸入两侧留白，实际可视范围由外层滚动区裁切。 */
	overflow: visible;
}

.timeline-line {
	position: absolute;
	left: 0;
	right: 0;
	top: 210rpx;
	height: 8rpx;
	box-sizing: border-box;
	border-top: 3rpx solid #b49a71;
	border-bottom: 1rpx solid #cbb894;
}

.phase-events-container {
	position: absolute;
	overflow: hidden;
	left: 0;
	top: 50rpx;
	right: 0;
	height: 150rpx;
}

/* 阶段条与刻度统一使用 rpx，避免宽屏 H5 的窗口宽度与实际标尺比例不同。 */
.phase-layer-1 { top: 120rpx; }
.phase-layer-2 { top: 92rpx; }
.phase-layer-3 { top: 64rpx; }
.phase-event-block {
	position: absolute;
	height: 18rpx;
	border-radius: 999rpx;
	opacity: 0.9;
	box-sizing: border-box;
	border: 1rpx solid rgba(255, 255, 255, 0.5);
	box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.55), 0 3rpx 8rpx rgba(93, 64, 55, 0.14);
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
	width: max-content;
	display: flex;
	flex-direction: column;
	align-items: flex-start;
}

.ruler-mark {
	top: 180rpx;
}

.mark-line {
	width: 2rpx;
	height: 64rpx;
	background: rgba(138, 109, 59, 0.16);
	transform: translateX(-50%);
	transition: all 0.2s ease;
}

.mark-line.active {
	width: 3rpx;
	height: 72rpx;
	background: linear-gradient(180deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	box-shadow: 0 0 10rpx rgba(138, 109, 59, 0.2);
}

.mark-year,
.month-mark-text {
	white-space: nowrap;
	line-height: 1.1;
}

.mark-year {
	display: block;
	margin-top: 44rpx;
	font-size: 20rpx;
	color: var(--vus-text-secondary);
	text-align: center;
	/* 让年份文字对准刻度线，而不是从刻度线右侧开始 */
	transform: translateX(-50%);
}

.mark-year.active {
	font-weight: 700;
	font-size: 21rpx;
	margin-top: 34rpx;
	padding: 4rpx 12rpx;
	border-radius: 8rpx;
	color: #fff8ec;
	background: #9b4733;
}

.year-month-ruler {
	top: 230rpx;
}

.month-ruler-mark {
	top: 0;
}

.month-mark-line {
	width: 1rpx;
	height: 24rpx;
	background: rgba(138, 109, 59, 0.12);
}

.month-mark-line.active {
	width: 2rpx;
	height: 30rpx;
	background: #9b4733;
}

.month-mark-text {
	display: block;
	transform: translateX(-50%);
	margin-top: 2rpx;
	font-size: 20rpx;
	color: var(--vus-text-secondary);
}

.month-mark-text.active {
	color: #9b4733;
	font-weight: 700;
}

.event-node {
	position: absolute;
	top: 120rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	transform: translateX(-50%);
	transform-origin: 50% calc(100% - 70rpx);
	cursor: pointer;
	z-index: 5;
	transition: transform 0.22s ease;
}

.event-node.active {
	transform: translateX(-50%) translateY(-15rpx) scale(1.2);
	z-index: 8;
}

.node-icon-box {
	width: 58rpx;
	height: 58rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	border: 2rpx solid;
	box-sizing: border-box;
	margin-top: -62rpx;
	box-shadow: 0 4rpx 10rpx rgba(93, 64, 55, 0.12);
	transition: all 0.22s ease;
}

.node-icon-img {
	width: 36rpx;
	height: 36rpx;
}

.node-vertical-line {
	width: 2rpx;
	height: 90rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0.32) 0%, rgba(138, 109, 59, 0.1) 100%);
	transition: all 0.22s ease;
}

.node-dot {
	width: 18rpx;
	height: 18rpx;
	box-sizing: border-box;
	border-radius: 50%;
	background: #fffaf4;
	border: 3rpx solid var(--vus-primary);
	box-shadow: 0 0 0 4rpx rgba(138, 109, 59, 0.1);
	transition: all 0.22s ease;
}

.event-node.active .node-icon-box {
	box-shadow: 0 0 0 8rpx rgba(138, 109, 59, 0.1), 0 12rpx 26rpx rgba(93, 64, 55, 0.24);
}

.event-node.active .node-vertical-line {
	width: 4rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0.96) 0%, rgba(138, 109, 59, 0.5) 100%);
	box-shadow: 0 0 8rpx rgba(138, 109, 59, 0.2);
}

.event-node.active .node-dot {
	background: #9b4733;
	border-color: #fff8ec;
	box-shadow: 0 0 0 5rpx rgba(138, 109, 59, 0.16), 0 0 14rpx rgba(138, 109, 59, 0.3);
}
/* 今天节点：定位逻辑与普通事件节点一致（圆形在轴线上方 + 向下连线），默认不放大 */
.today-pin {
	position: absolute;
	top: 120rpx;
	transform: translateX(-50%);
	display: flex;
	flex-direction: column;
	align-items: center;
	z-index: 6;
	cursor: pointer;
}
.today-icon-box {
	width: 58rpx;
	height: 58rpx;
	margin-top: -62rpx;
	box-sizing: border-box;
	border-radius: 50%;
	border: 2rpx dashed rgba(138, 109, 59, 0.55);
	background: transparent;
	display: flex;
	align-items: center;
	justify-content: center;
}
.today-plus {
	font-size: 30rpx;
	line-height: 1;
	color: var(--vus-primary);
}
.today-vertical-line {
	width: 2rpx;
	height: 94rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0.32) 0%, rgba(138, 109, 59, 0.1) 100%);
}
.today-pin:active { opacity: .8; }
</style>
