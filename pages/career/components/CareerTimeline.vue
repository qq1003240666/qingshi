<template>
	<view>
		<view class="current-age-container">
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
					<text class="time-label">时间：{{ formatCareerYear(currentLeftYear) }}年{{ currentLeftMonth }}月</text>
					<uni-icons type="arrowdown" size="20" color="var(--vus-primary)"></uni-icons>
				</view>
			</HistoryDatePicker>
			<view class="age-arrow-group">
				<uni-icons type="left" size="20" color="#ffffff" @click="$emit('changeYear', -1)"></uni-icons>
				<text class="age-label">{{ currentAgeLabel }}</text>
				<uni-icons type="right" size="20" color="#ffffff" @click="$emit('changeYear', 1)"></uni-icons>
			</view>
		</view>

		<view class="timeline-card">
			<view class="timeline-card-header">
				<view class="timeline-card-header-left">
					<text class="timeline-card-title">生涯时间轴</text>
				</view>
				<view class="tab-btn calendar-mode-btn" :class="{ active: isCalendarMode }" @click="$emit('toggleCalendarMode')">
					<uni-icons class="calendar-mode-uni" type="calendar" size="22" color="var(--vus-primary)"></uni-icons>
					<text class="calendar-mode-text">日历</text>
				</view>
				<view class="granularity-tabs">
					<view class="tab-btn" :class="{ active: granularityIndex === 1 }" @click="$emit('switchGranularity', 1)">按月</view>
					<view class="tab-btn" :class="{ active: granularityIndex === 0 }" @click="$emit('switchGranularity', 0)">按年</view>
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
			<view v-else-if="filteredLifeExperiences.length === 0 && !keepTimelineWhenEmpty" class="status-box">
				<text class="status-text">暂无人生事件数据</text>
			</view>
			<view v-else class="timeline-scroll-wrapper" v-show="!isCalendarMode">
				<view class="center-marker"></view>
				<scroll-view
					class="timeline-scroll"
					ref="scrollViewRef"
					scroll-x="true"
					:show-scrollbar="true"
					@scroll="$emit('timelineScroll', $event)"
					scroll-with-animation="true"
					:scroll-into-view="scrollIntoViewId"
					:scroll-left="scrollLeftValue"
					@touchstart="$emit('scrollTouchStart')"
					@touchend="$emit('scrollTouchEnd')"
					@touchcancel="$emit('scrollTouchEnd')"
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
								<view class="event-node" :class="{ active: isActiveEventNode(group) }" :style="{ left: getExperienceNodeLeft(group.dateKey) + 'px' }" @click="$emit('openExperienceDetail', group.experiences[0])">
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
import { ref, getCurrentInstance } from 'vue'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import { formatCareerYear } from '../useCareerDisplay'

defineProps({
	currentDate: { type: String, default: '' },
	startDate: { type: String, default: '' },
	endDate: { type: String, default: '' },
	currentLeftYear: { type: Number, default: 0 },
	currentLeftMonth: { type: Number, default: 0 },
	currentAgeLabel: { type: String, default: '' },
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

defineEmits(['dateChange', 'changeYear', 'toggleCalendarMode', 'switchGranularity', 'timelineScroll', 'scrollTouchStart', 'scrollTouchEnd', 'openExperienceDetail'])

const scrollViewRef = ref(null)
const childInstance = getCurrentInstance()

function queryScrollLeft() {
	return new Promise((resolve) => {
		uni.createSelectorQuery().in(childInstance).select('.timeline-scroll').fields({ scrollLeft: true }).exec((res) => {
			resolve(Number(res?.[0]?.scrollLeft || 0))
		})
	})
}

defineExpose({ scrollViewRef, queryScrollLeft })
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
	border-bottom: 3rpx solid var(--vus-primary);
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
	min-width: 148rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	border: none;
	border-radius: 30rpx;
	box-shadow: 0 6rpx 16rpx rgba(138, 109, 59, 0.16);
}

.age-arrow-group .age-label,
.age-arrow-group .uni-icons {
	color: #ffffff !important;
}

.timeline-card {
	padding: 20rpx;
	margin-bottom: 22rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 22rpx;
	box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.08);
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
	color: var(--vus-primary-dark);
}

.granularity-tabs {
	display: inline-flex;
	align-items: center;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
}

.tab-btn {
	height: 52rpx;
	padding: 0 24rpx;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	font-size: 22rpx;
	color: var(--vus-text-muted);
	border-radius: 25rpx;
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

.calendar-mode-btn.active .uni-icons {
	color: #ffffff !important;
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
	overflow: hidden;
}

.timeline-line {
	position: absolute;
	left: 0;
	right: 0;
	top: 210rpx;
	height: 8rpx;
	border-radius: 999rpx;
	background: linear-gradient(90deg, #cdb79d 0%, var(--vus-primary) 45%, #cdb79d 100%);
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

.ruler-mark {
	top: 180rpx;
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
	background: linear-gradient(180deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	box-shadow: 0 0 10rpx rgba(138, 109, 59, 0.2);
}

.mark-year {
	display: block;
	margin-top: 40rpx;
	font-size: 20rpx;
	color: var(--vus-text-muted);
	text-align: center;
}

.mark-year.active {
	font-weight: 700;
	color: var(--vus-primary-dark);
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
	background: rgba(138, 109, 59, 0.15);
}

.month-mark-line.active {
	width: 2rpx;
	height: 30rpx;
	background: var(--vus-primary);
}

.month-mark-text {
	display: block;
	margin-top: 6rpx;
	font-size: 18rpx;
	color: rgba(122, 99, 88, 0.7);
}

.month-mark-text.active {
	color: var(--vus-primary-dark);
	font-weight: 600;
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
	transition: all 0.22s ease;
}

.node-icon-img {
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
}

.node-vertical-line {
	width: 2rpx;
	height: 90rpx;
	background: rgba(138, 109, 59, 0.3);
	transition: all 0.22s ease;
}

.node-dot {
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
	background: var(--vus-primary);
	transition: all 0.22s ease;
}

.event-node.active .node-icon-box {
	box-shadow: 0 0 0 8rpx rgba(138, 109, 59, 0.12), 0 10rpx 22rpx rgba(138, 109, 59, 0.22);
}

.event-node.active .node-vertical-line {
	width: 4rpx;
	background: linear-gradient(180deg, rgba(138, 109, 59, 0.96) 0%, rgba(138, 109, 59, 0.5) 100%);
	box-shadow: 0 0 8rpx rgba(138, 109, 59, 0.2);
}

.event-node.active .node-dot {
	background: #fffdf7;
	box-shadow: 0 0 10rpx rgba(138, 109, 59, 0.24);
}
</style>
