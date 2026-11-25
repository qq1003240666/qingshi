import {
	addHistoryMonths,
	addHistoryYears,
	calculateHistoryAge,
	getTodayHistoryDate,
	getTotalMonthsBetweenHistoryDates,
	parseHistoryDate,
	toHistoryDateNumber
} from '@/utils/historyDate'

export function useCareerDateTools() {
	const parseDate = (dateStr) => parseHistoryDate(dateStr) || { year: 0, month: 0, day: 0 }
	const toDateNumber = (dateStr) => toHistoryDateNumber(dateStr) || 0
	const getTotalMonthsBetweenDates = getTotalMonthsBetweenHistoryDates
	const addMonthsToDate = addHistoryMonths
	const calculateAge = calculateHistoryAge
	const addYearsToDate = addHistoryYears
	const getCurrentDateStr = getTodayHistoryDate

	return {
		parseDate,
		toDateNumber,
		getTotalMonthsBetweenDates,
		addMonthsToDate,
		calculateAge,
		addYearsToDate,
		getCurrentDateStr
	}
}
