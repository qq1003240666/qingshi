<template>
	<view class="history-date-picker">
		<view class="history-date-trigger" :class="{ 'is-disabled': disabled }" @click="openPicker">
			<slot :value="modelValue" :display-value="displayValue">
				<view class="history-date-trigger-default" :class="{ 'is-placeholder': !displayValue }">
					{{ displayValue || placeholder }}
				</view>
			</slot>
		</view>

		<view v-if="popupVisible" class="history-date-mask" @click="closePicker">
			<view class="picker-panel" @click.stop>
				<view class="picker-header">
					<text class="picker-title">{{ title }}</text>
					<view v-if="allowBC" class="era-toggle" :class="{ active: isBC }" @click="toggleBC">公元前</view>
				</view>

				<view class="date-input-row" :class="{ 'month-precision': precision === 'month' }">
					<view class="date-input-item year-item">
						<text class="date-input-label">年</text>
						<input
							class="date-input"
							:class="{ 'has-error': errorField === 'year' }"
							type="number"
							:value="yearInput"
							:focus="focusField === 'year'"
							maxlength="4"
							placeholder="如 2026"
							@input="handleYearInput"
						/>
					</view>
					<view class="date-input-item">
						<text class="date-input-label">月</text>
						<input
							class="date-input"
							:class="{ 'has-error': errorField === 'month' }"
							type="number"
							:value="monthInput"
							:focus="focusField === 'month'"
							maxlength="2"
							placeholder="1-12"
							@input="handleMonthInput"
						/>
					</view>
					<view v-if="precision === 'day'" class="date-input-item">
						<text class="date-input-label">日</text>
						<input
							class="date-input"
							:class="{ 'has-error': errorField === 'day' }"
							type="number"
							:value="dayInput"
							:focus="focusField === 'day'"
							maxlength="2"
							placeholder="1-31"
							@input="handleDayInput"
						/>
					</view>
				</view>

				<text class="date-preview">{{ previewText }}</text>
				<text class="date-error">{{ errorText }}</text>

				<view class="picker-actions">
					<view v-if="clearable && modelValue" class="picker-action clear-action" @click="handleClear">清空</view>
					<view class="picker-action cancel-action" @click="closePicker">取消</view>
					<view class="picker-action confirm-action" @click="handleConfirm">确认</view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import {
	compareHistoryDates,
	formatHistoryDate,
	getDaysInHistoryMonth,
	getTodayHistoryDate,
	normalizeHistoryDate,
	parseHistoryDate
} from '@/utils/historyDate'

const props = defineProps({
	modelValue: { type: String, default: '' },
	precision: { type: String, default: 'day' },
	allowBC: { type: Boolean, default: false },
	disabled: { type: Boolean, default: false },
	clearable: { type: Boolean, default: true },
	title: { type: String, default: '选择日期' },
	placeholder: { type: String, default: '请选择日期' },
	min: { type: String, default: '' },
	max: { type: String, default: '' }
})

const emit = defineEmits(['update:modelValue', 'change', 'clear'])
const popupVisible = ref(false)
const yearInput = ref('')
const monthInput = ref('')
const dayInput = ref('')
const isBC = ref(false)
const errorField = ref('')
const focusField = ref('')
const errorText = ref('')

const displayValue = computed(() => formatHistoryDate(props.modelValue, ''))
const previewText = computed(() => {
	const year = Number(yearInput.value)
	if (!year) return '请输入完整日期'
	const yearLabel = isBC.value ? `公元前${year}` : `${year}`
	const month = Number(monthInput.value)
	if (!month) return `${yearLabel}年`
	if (props.precision === 'month') return `${yearLabel}年${month}月`
	const day = Number(dayInput.value)
	return day ? `${yearLabel}年${month}月${day}日` : `${yearLabel}年${month}月`
})

watch(() => props.allowBC, value => {
	if (!value) isBC.value = false
})

function sanitizeInput(value, maxLength) {
	return String(value || '').replace(/\D/g, '').slice(0, maxLength)
}

function clearInputError(field) {
	if (errorField.value === field) errorField.value = ''
	errorText.value = ''
}

function handleYearInput(event) {
	yearInput.value = sanitizeInput(event.detail.value, 4)
	clearInputError('year')
}

function handleMonthInput(event) {
	monthInput.value = sanitizeInput(event.detail.value, 2)
	clearInputError('month')
}

function handleDayInput(event) {
	dayInput.value = sanitizeInput(event.detail.value, 2)
	clearInputError('day')
}

function openPicker() {
	if (props.disabled) return
	const current = parseHistoryDate(props.modelValue)
	const fallback = parseHistoryDate(props.min) || parseHistoryDate(getTodayHistoryDate())
	isBC.value = props.allowBC && !!current && current.year < 0
	yearInput.value = String(Math.abs(current?.year || fallback?.year || ''))
	monthInput.value = String(current?.month || fallback?.month || 1)
	dayInput.value = String(current?.day || fallback?.day || 1)
	errorField.value = ''
	focusField.value = ''
	errorText.value = ''
	popupVisible.value = true
}

function closePicker() {
	popupVisible.value = false
}

function toggleBC() {
	if (!props.allowBC) return
	isBC.value = !isBC.value
	clearInputError('')
}

function setError(field, message) {
	errorField.value = field
	errorText.value = message
	focusField.value = ''
	if (field) {
		nextTick(() => {
			focusField.value = field
		})
	}
	uni.showToast({ title: message, icon: 'none' })
}

function handleConfirm() {
	const absoluteYear = Number(yearInput.value)
	const month = Number(monthInput.value)
	const day = props.precision === 'month' ? 1 : Number(dayInput.value)
	if (!Number.isInteger(absoluteYear) || absoluteYear < 1 || absoluteYear > 9999) {
		setError('year', '请输入 1 至 9999 的年份')
		return
	}
	if (!Number.isInteger(month) || month < 1 || month > 12) {
		setError('month', '请输入 1 至 12 的月份')
		return
	}
	if (props.precision === 'day' && (!Number.isInteger(day) || day < 1 || day > getDaysInHistoryMonth(absoluteYear, month))) {
		setError('day', '请输入当前年份和月份下的有效日期')
		return
	}

	const signedYear = props.allowBC && isBC.value ? -absoluteYear : absoluteYear
	const candidate = `${signedYear}-${month}-${day}`
	const normalized = normalizeHistoryDate(candidate, props.precision)
	if (!normalized) {
		setError('day', '日期无效，请重新输入')
		return
	}
	const minResult = props.min ? compareHistoryDates(normalized, props.min, props.precision) : null
	const maxResult = props.max ? compareHistoryDates(normalized, props.max, props.precision) : null
	if (minResult !== null && minResult < 0) {
		setError('', `不能早于 ${formatHistoryDate(props.min)}`)
		return
	}
	if (maxResult !== null && maxResult > 0) {
		setError('', `不能晚于 ${formatHistoryDate(props.max)}`)
		return
	}

	emit('update:modelValue', normalized)
	emit('change', normalized)
	closePicker()
}

function handleClear() {
	emit('update:modelValue', '')
	emit('change', '')
	emit('clear')
	closePicker()
}
</script>

<style scoped>
.history-date-picker,
.history-date-trigger {
	width: 100%;
}

.history-date-trigger.is-disabled {
	opacity: 0.5;
	pointer-events: none;
}

.history-date-trigger-default {
	box-sizing: border-box;
	min-height: 88rpx;
	padding: 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.58);
	color: var(--vus-text-title, #3e2d24);
	font-size: 27rpx;
	line-height: 1.5;
}

.history-date-trigger-default.is-placeholder {
	color: var(--vus-text-secondary, #9a897b);
}

.history-date-mask {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	z-index: 9999;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(40, 28, 22, 0.55);
}

.picker-panel {
	box-sizing: border-box;
	width: 640rpx;
	max-width: 86vw;
	padding: 32rpx;
	border-radius: 28rpx;
	background: var(--vus-bg-card, #fffaf2);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
}

.picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 30rpx;
}

.picker-title {
	color: var(--vus-text-title, #3e2d24);
	font-size: 32rpx;
	font-weight: 700;
}

.era-toggle {
	padding: 12rpx 26rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.18);
	border-radius: 999rpx;
	color: var(--vus-accent, #8a4b2a);
	font-size: 25rpx;
}

.era-toggle.active {
	border-color: var(--vus-accent, #8a4b2a);
	background: var(--vus-accent, #8a4b2a);
	color: #ffffff;
}

.date-input-row {
	display: grid;
	grid-template-columns: 2fr 1fr 1fr;
	gap: 16rpx;
}

.date-input-row.month-precision {
	grid-template-columns: 2fr 1fr;
}

.date-input-item {
	min-width: 0;
}

.date-input-label {
	display: block;
	margin-bottom: 10rpx;
	color: var(--vus-text-secondary, #8a765f);
	font-size: 24rpx;
}

.date-input {
	box-sizing: border-box;
	width: 100%;
	height: 92rpx;
	padding: 0 16rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.14);
	border-radius: 16rpx;
	background: #ffffff;
	color: var(--vus-text-title, #3e2d24);
	font-size: 30rpx;
	text-align: center;
}

.date-input.has-error {
	border-color: #b84b3e;
}

.date-preview {
	display: block;
	margin-top: 26rpx;
	color: var(--vus-accent, #8a4b2a);
	font-size: 28rpx;
	text-align: center;
}

.date-error {
	display: block;
	min-height: 36rpx;
	margin-top: 12rpx;
	color: #b84b3e;
	font-size: 23rpx;
	text-align: center;
}

.picker-actions {
	display: flex;
	justify-content: flex-end;
	gap: 16rpx;
	margin-top: 20rpx;
}

.picker-action {
	min-width: 128rpx;
	padding: 20rpx 24rpx;
	border-radius: 999rpx;
	font-size: 27rpx;
	text-align: center;
}

.clear-action {
	margin-right: auto;
	color: #a04a3e;
}

.cancel-action {
	background: rgba(138, 75, 42, 0.08);
	color: var(--vus-text-secondary, #8a765f);
}

.confirm-action {
	background: var(--vus-accent, #8a4b2a);
	color: #ffffff;
}

.picker-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
@media (orientation: landscape) and (max-height: 540px) {
	.picker-title { font-size: 17px; }
}
</style>
