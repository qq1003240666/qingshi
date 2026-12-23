const DATE_PATTERN = /^(-)?(\d{1,4})(?:[-/](\d{1,2})(?:[-/](\d{1,2}))?)?(?:[T\s]+(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:?\d{2})?)?$/

function padNumber(value, length) {
	return String(value).padStart(length, '0')
}

function serializeParts(parts, precision = 'day') {
	const year = Number(parts?.year)
	if (!Number.isInteger(year) || year === 0 || Math.abs(year) > 9999) return ''
	const prefix = year < 0 ? '-' : ''
	const yearText = `${prefix}${padNumber(Math.abs(year), 4)}`
	if (precision === 'year') return yearText
	const month = Number(parts.month) || 1
	const monthText = padNumber(month, 2)
	if (precision === 'month') return `${yearText}-${monthText}`
	return `${yearText}-${monthText}-${padNumber(Number(parts.day) || 1, 2)}`
}

export function isLeapHistoryYear(year) {
	const absoluteYear = Math.abs(Number(year))
	if (!Number.isInteger(absoluteYear) || absoluteYear < 1) return false
	return absoluteYear % 4 === 0 && (absoluteYear % 100 !== 0 || absoluteYear % 400 === 0)
}

export function getDaysInHistoryMonth(year, month) {
	const normalizedMonth = Number(month)
	if (!Number.isInteger(normalizedMonth) || normalizedMonth < 1 || normalizedMonth > 12 || !Number(year)) return 0
	if (normalizedMonth === 2) return isLeapHistoryYear(year) ? 29 : 28
	return [4, 6, 9, 11].includes(normalizedMonth) ? 30 : 31
}

// 仅通过拆分字符串解析，兼容 YYYY、YYYY-MM、YYYY-MM-DD 和可选时分秒。
export function parseHistoryDate(dateValue) {
	if (dateValue instanceof Date) {
		if (Number.isNaN(dateValue.getTime())) return null
		return {
			year: dateValue.getFullYear(),
			month: dateValue.getMonth() + 1,
			day: dateValue.getDate(),
			hour: dateValue.getHours(),
			minute: dateValue.getMinutes(),
			second: dateValue.getSeconds(),
			precision: 'day'
		}
	}
	const text = String(dateValue || '').trim()
	if (!text) return null
	const match = text.match(DATE_PATTERN)
	if (!match) return null
	const year = Number(match[2]) * (match[1] ? -1 : 1)
	const month = Number(match[3] || 0)
	const day = Number(match[4] || 0)
	const hour = Number(match[5] || 0)
	const minute = Number(match[6] || 0)
	const second = Number(match[7] || 0)
	if (!year || Math.abs(year) > 9999) return null
	if (match[3] && (month < 1 || month > 12)) return null
	if (match[4] && (day < 1 || day > getDaysInHistoryMonth(year, month))) return null
	if (hour > 23 || minute > 59 || second > 59) return null
	return {
		year,
		month,
		day,
		hour,
		minute,
		second,
		precision: match[4] ? 'day' : (match[3] ? 'month' : 'year')
	}
}

export function normalizeHistoryDate(dateValue, precision = 'day') {
	const parts = parseHistoryDate(dateValue)
	if (!parts) return ''
	return serializeParts(parts, precision)
}

export function formatHistoryDate(dateValue, emptyText = '未设置') {
	const text = String(dateValue || '').trim()
	if (!text) return emptyText
	const parts = parseHistoryDate(text)
	if (!parts) return text
	const yearLabel = parts.year < 0 ? `公元前${-parts.year}` : `${parts.year}`
	if (parts.precision === 'year' || !parts.month) return `${yearLabel}年`
	if (parts.precision === 'month' || !parts.day) return `${yearLabel}年${parts.month}月`
	return `${yearLabel}年${parts.month}月${parts.day}日`
}

export function formatHistoryDateTime(dateValue, emptyText = '--') {
	const text = String(dateValue || '').trim()
	if (!text) return emptyText
	const parts = parseHistoryDate(text)
	if (!parts) return text.replace('T', ' ')
	const dateText = serializeParts(parts, 'day')
	if (!text.match(/[T\s]+\d{1,2}:\d{2}/)) return dateText
	return `${dateText} ${padNumber(parts.hour, 2)}:${padNumber(parts.minute, 2)}`
}

export function toHistoryDateNumber(dateValue) {
	const parts = parseHistoryDate(dateValue)
	if (!parts) return null
	return parts.year * 10000 + (parts.month || 1) * 100 + (parts.day || 1)
}

export function compareHistoryDates(leftDate, rightDate, precision = 'day') {
	const left = parseHistoryDate(leftDate)
	const right = parseHistoryDate(rightDate)
	if (!left || !right) return null
	if (left.year !== right.year) return left.year < right.year ? -1 : 1
	const leftMonth = left.month || 1
	const rightMonth = right.month || 1
	if (leftMonth !== rightMonth) return leftMonth < rightMonth ? -1 : 1
	if (precision === 'month') return 0
	const leftDay = left.day || 1
	const rightDay = right.day || 1
	if (leftDay === rightDay) return 0
	return leftDay < rightDay ? -1 : 1
}

export function compareHistoryDateTimes(leftDate, rightDate) {
	const dateResult = compareHistoryDates(leftDate, rightDate)
	if (dateResult !== 0) return dateResult
	const left = parseHistoryDate(leftDate)
	const right = parseHistoryDate(rightDate)
	const leftSeconds = left.hour * 3600 + left.minute * 60 + left.second
	const rightSeconds = right.hour * 3600 + right.minute * 60 + right.second
	if (leftSeconds === rightSeconds) return 0
	return leftSeconds < rightSeconds ? -1 : 1
}

export function calculateHistoryAge(birthDate, endDate = '') {
	const normalizedEndDate = endDate || getTodayHistoryDate()
	const birth = parseHistoryDate(birthDate)
	const end = parseHistoryDate(normalizedEndDate)
	if (!birth || !end || compareHistoryDates(birthDate, normalizedEndDate) > 0) return 0
	const birthMonth = birth.month || 1
	const birthDay = birth.day || 1
	const endMonth = end.month || 1
	const endDay = end.day || 1
	let age = end.year - birth.year
	if (birth.year < 0 && end.year > 0) age -= 1
	if (endMonth < birthMonth || (endMonth === birthMonth && endDay < birthDay)) age -= 1
	return Math.max(age, 0)
}

// 月刻度按月末计算周岁，最后一个月最多算到今天或档案的结束日。
export function calculateTimelineAge(birthday, year, month, endDate = '') {
	if (!birthday || !year || !month) return 0
	const monthEnd = [year, month, getDaysInHistoryMonth(year, month)].join('-')
	const limit = endDate || getTodayHistoryDate()
	return calculateHistoryAge(birthday, compareHistoryDates(monthEnd, limit) > 0 ? limit : monthEnd)
}

export function getTotalMonthsBetweenHistoryDates(startDate, endDate) {
	const start = parseHistoryDate(startDate)
	const end = parseHistoryDate(endDate)
	if (!start || !end) return 0
	const startOrdinalYear = start.year > 0 ? start.year - 1 : start.year
	const endOrdinalYear = end.year > 0 ? end.year - 1 : end.year
	return (endOrdinalYear - startOrdinalYear) * 12 + ((end.month || 1) - (start.month || 1))
}

export function addHistoryMonths(dateValue, months) {
	const parts = parseHistoryDate(dateValue)
	if (!parts) return { year: 0, month: 0 }
	const ordinalYear = parts.year > 0 ? parts.year - 1 : parts.year
	const totalMonths = ordinalYear * 12 + ((parts.month || 1) - 1) + Number(months || 0)
	const nextOrdinalYear = Math.floor(totalMonths / 12)
	return {
		year: nextOrdinalYear >= 0 ? nextOrdinalYear + 1 : nextOrdinalYear,
		month: ((totalMonths % 12) + 12) % 12 + 1
	}
}

export function addHistoryYears(dateValue, years) {
	const parts = parseHistoryDate(dateValue)
	if (!parts) return String(dateValue || '')
	let targetYear = parts.year + Number(years || 0)
	if (parts.year < 0 && targetYear >= 0) targetYear += 1
	if (parts.year > 0 && targetYear <= 0) targetYear -= 1
	const month = parts.month || 1
	const day = Math.min(parts.day || 1, getDaysInHistoryMonth(targetYear, month))
	return serializeParts({ year: targetYear, month, day }, 'day')
}

export function getTodayHistoryDate() {
	return serializeParts(parseHistoryDate(new Date()), 'day')
}

export function getHistoryDateAfterDays(days = 0) {
	const date = new Date()
	date.setDate(date.getDate() + Number(days || 0))
	return serializeParts(parseHistoryDate(date), 'day')
}

// 仅用于需要本地时间戳的公元后业务，采用数值参数构造以避开 iOS 字符串解析。
export function historyDateToTimestamp(dateValue) {
	const parts = parseHistoryDate(dateValue)
	if (!parts || !parts.month || !parts.day) return null
	const date = new Date(0)
	date.setFullYear(parts.year, parts.month - 1, parts.day)
	date.setHours(parts.hour, parts.minute, parts.second, 0)
	const timestamp = date.getTime()
	return Number.isNaN(timestamp) ? null : timestamp
}
