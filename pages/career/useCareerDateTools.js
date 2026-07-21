export function useCareerDateTools() {
	const parseDate = (dateStr) => {
		if (!dateStr) return { year: 0, month: 0, day: 0 }
		const [year, month, day] = dateStr.split('-').map(Number)
		return { year, month, day }
	}

	const getTotalMonthsBetweenDates = (startDate, endDate) => {
		const start = parseDate(startDate)
		const end = parseDate(endDate)
		return (end.year - start.year) * 12 + (end.month - start.month)
	}

	const addMonthsToDate = (dateStr, months) => {
		const { year, month } = parseDate(dateStr)
		const totalMonths = (year * 12 + (month - 1)) + months
		const newYear = Math.floor(totalMonths / 12)
		const newMonth = (totalMonths % 12) + 1
		return { year: newYear, month: newMonth }
	}

	const calculateAge = (birthDate, endDate) => {
		const birth = new Date(birthDate)
		const end = new Date(endDate)
		let age = end.getFullYear() - birth.getFullYear()
		const monthDiff = end.getMonth() - birth.getMonth()
		if (monthDiff < 0 || (monthDiff === 0 && end.getDate() < birth.getDate())) {
			age--
		}
		return Math.max(age, 0)
	}

	const addYearsToDate = (dateStr, years) => {
		const date = new Date(dateStr)
		date.setFullYear(date.getFullYear() + years)
		const year = date.getFullYear()
		const month = String(date.getMonth() + 1).padStart(2, '0')
		const day = String(date.getDate()).padStart(2, '0')
		return `${year}-${month}-${day}`
	}

	const getCurrentDateStr = () => {
		const now = new Date()
		const year = now.getFullYear()
		const month = String(now.getMonth() + 1).padStart(2, '0')
		const day = String(now.getDate()).padStart(2, '0')
		return `${year}-${month}-${day}`
	}

	return {
		parseDate,
		getTotalMonthsBetweenDates,
		addMonthsToDate,
		calculateAge,
		addYearsToDate,
		getCurrentDateStr
	}
}
