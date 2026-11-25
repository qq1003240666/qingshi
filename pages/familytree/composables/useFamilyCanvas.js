/**
 * 族谱画布展开/收缩逻辑
 *
 * 职责：
 * 1. 展开/收缩父家庭（向上添加父母+兄弟姐妹）
 * 2. 展开/收缩子家庭（向下添加配偶+子女）
 * 3. 切换多个子家庭
 * 4. 卡片碰撞避让（横向平移避免重叠）
 *
 * 数据来源：通过 useFamilyTreeStore 共享状态
 * 注：根卡片初始化已迁移至 useCard.js
 */
import { buildParentFamilyCards, buildParentFamilyLine, buildChildFamilyCards, buildChildFamilyLine, mergeCardList, mergeLineList } from '../adapters/familyTreeNormalizer'
import { TREE_CARD_SIZE } from '../constants'
import { requestGetFamilyData } from '../adapters/familyTreeApi'
import { getCachedUser } from '@/utils/userCache'

export function useFamilyCanvas(store) {
	const {
		rootUid,
		canvasWidth,
		cardList,
		lineList,
		displaySiblings,
		saveCanvasData,
	} = store

	function getRootUid() {
		return String(rootUid?.value || '').trim()
	}

	function getRootBirthday() {
		const safeUid = getRootUid()
		if (!safeUid) {
			return ''
		}
		return String(getCachedUser(safeUid)?.birthday || '').trim()
	}

	function getCardByUid(uid) {
		const safeUid = String(uid || '').trim()
		return (cardList.value || []).find(item => String(item?.uid || '').trim() === safeUid) || {}
	}

	function createPlaceholderUid() {
		return `5${Date.now()}${Math.floor(Math.random() * 1000)}`
	}

	function buildMissingParentPlaceholder(role) {
		const isMan = role === 'man'
		return {
			uid: createPlaceholderUid(),
			appellation: '',
			username: '未填入',
			nickname: '未填入',
			gender_index: isMan ? 1 : 2,
			isPlaceholder: true,
			placeholderRole: role,
		}
	}

	function normalizeParentFamilyData(familyData = {}) {
		const nextFamilyData = {
			...familyData,
			childs: Array.isArray(familyData?.childs) ? familyData.childs : [],
		}
		if (!nextFamilyData.man?.uid) {
			nextFamilyData.man = buildMissingParentPlaceholder('man')
		}
		if (!nextFamilyData.woman?.uid) {
			nextFamilyData.woman = buildMissingParentPlaceholder('woman')
		}
		return nextFamilyData
	}

	function normalizeChildFamilyData(familyData = {}, selectedUid = '') {
		const nextFamilyData = {
			...familyData,
			childs: Array.isArray(familyData?.childs) ? familyData.childs : [],
		}
		const safeSelectedUid = String(selectedUid || '').trim()
		const hasChilds = nextFamilyData.childs.length > 0
		if (!hasChilds) {
			return nextFamilyData
		}
		const hasMan = Boolean(nextFamilyData.man?.uid)
		const hasWoman = Boolean(nextFamilyData.woman?.uid)
		if (!hasMan && !hasWoman) {
			return nextFamilyData
		}
		if (!hasMan) {
			nextFamilyData.man = buildMissingParentPlaceholder('man')
		}
		if (!hasWoman) {
			nextFamilyData.woman = buildMissingParentPlaceholder('woman')
		}
		return nextFamilyData
	}

	function updateCard(cardUid, patch = {}) {
		const safeUid = String(cardUid || '').trim()
		cardList.value = (cardList.value || []).map(item => String(item?.uid || '').trim() === safeUid ? { ...item, ...patch } : item)
	}

	function buildCardBox(cardInfo = {}, paddingX = 0, paddingY = 0) {
		const safePaddingX = Math.max(Number(paddingX || 0), 0)
		const safePaddingY = Math.max(Number(paddingY || 0), 0)
		return {
			left: Number(cardInfo.x || 0) - safePaddingX,
			top: Number(cardInfo.y || 0) - safePaddingY,
			right: Number(cardInfo.x || 0) + TREE_CARD_SIZE.width + safePaddingX,
			bottom: Number(cardInfo.y || 0) + TREE_CARD_SIZE.height + safePaddingY,
		}
	}

	function isBoxOverlap(leftBox = {}, rightBox = {}) {
		return !(leftBox.right <= rightBox.left || leftBox.left >= rightBox.right || leftBox.bottom <= rightBox.top || leftBox.top >= rightBox.bottom)
	}

	/**
	 * 解决新展开卡片的碰撞问题
	 * 在画布范围内横向平移新卡片，避免与已有卡片重叠
	 * 如果无法完全避免碰撞，则选择碰撞数量最少的位置
	 */
	function resolveExpandedCardLayout(nextCards = []) {
		const safeNextCards = Array.isArray(nextCards) ? nextCards.filter(item => item && String(item.uid || '').trim()) : []
		if (!safeNextCards.length) {
			return []
		}
		const rowGap = Math.max(Math.min(TREE_CARD_SIZE.horizontalGap, 12), 6)
		const collisionPaddingX = rowGap / 2
		const collisionPaddingY = 0
		const canvasPadding = 8
		const shiftStep = rowGap
		const nextUidSet = new Set(safeNextCards.map(item => String(item.uid || '').trim()))
		const fixedCardList = (cardList.value || []).filter(item => !nextUidSet.has(String(item?.uid || '').trim()))
		const fixedCardBoxList = fixedCardList.map(item => buildCardBox(item, collisionPaddingX, collisionPaddingY))
		const minX = Math.min(...safeNextCards.map(item => Number(item.x || 0)))
		const maxX = Math.max(...safeNextCards.map(item => Number(item.x || 0) + TREE_CARD_SIZE.width))
		const rawGroupWidth = Math.max(maxX - minX, TREE_CARD_SIZE.width)
		const maxLeft = Math.max(canvasPadding, Number(canvasWidth.value || 0) - rawGroupWidth - canvasPadding)
		const minShift = canvasPadding - minX
		const maxShift = maxLeft - minX

		const hasCollision = shiftedCards => {
			const shiftedBoxList = shiftedCards.map(item => buildCardBox(item, collisionPaddingX, collisionPaddingY))
			return shiftedBoxList.some(nextBox => fixedCardBoxList.some(fixedBox => isBoxOverlap(nextBox, fixedBox)))
		}

		const buildShiftedCards = shiftX => safeNextCards.map(item => ({ ...item, x: Math.round(Number(item.x || 0) + shiftX) }))
		const candidateShiftList = [0]
		for (let stepIndex = 1; stepIndex <= 80; stepIndex += 1) {
			candidateShiftList.push(stepIndex * shiftStep)
			candidateShiftList.push(-stepIndex * shiftStep)
		}

		for (const rawShift of candidateShiftList) {
			const shiftX = Math.max(minShift, Math.min(maxShift, rawShift))
			const shiftedCards = buildShiftedCards(shiftX)
			if (!hasCollision(shiftedCards)) {
				return shiftedCards
			}
		}

		let fallbackShift = Math.max(minShift, Math.min(maxShift, 0))
		let bestCollisionCount = Number.POSITIVE_INFINITY
		candidateShiftList.forEach(rawShift => {
			const shiftX = Math.max(minShift, Math.min(maxShift, rawShift))
			const shiftedCards = buildShiftedCards(shiftX)
			const shiftedBoxList = shiftedCards.map(item => buildCardBox(item, collisionPaddingX, collisionPaddingY))
			const collisionCount = shiftedBoxList.reduce((count, nextBox) => count + fixedCardBoxList.filter(fixedBox => isBoxOverlap(nextBox, fixedBox)).length, 0)
			if (collisionCount < bestCollisionCount) {
				bestCollisionCount = collisionCount
				fallbackShift = shiftX
			}
		})
		return buildShiftedCards(fallbackShift)
	}

	/**
	 * 收集要移除的 uid 集合（递归向下收集所有展开的后代）
	 */
	function collectRemoveUidSet(seedUidList = []) {
		const queue = [...seedUidList.map(item => String(item || '').trim()).filter(Boolean)]
		const removeUidSet = new Set()
		while (queue.length) {
			const currentUid = queue.shift()
			if (!currentUid || removeUidSet.has(currentUid)) {
				continue
			}
			removeUidSet.add(currentUid)
			const currentCard = getCardByUid(currentUid)
			;(currentCard.allChildCardExpandUidList || []).forEach(childUid => {
				const safeChildUid = String(childUid || '').trim()
				if (safeChildUid && !removeUidSet.has(safeChildUid)) {
					queue.push(safeChildUid)
				}
			})
		}
		return removeUidSet
	}

	/**
	 * 展开父家庭
	 * 调用后端 /get_family_data 获取父母和兄弟姐妹数据
	 * 在画布上方添加父母卡片，同层添加兄弟姐妹卡片
	 */
	async function expandParentFamily(cardInfo = {}) {
		const safeUid = String(cardInfo?.uid || '').trim()
		if (!safeUid) {
			return
		}
		const response = await requestGetFamilyData({
			select_uid: safeUid,
			root_uid: getRootUid(),
			root_birthday: getRootBirthday(),
			select_family_type: 'parent',
			current_distance: Number(cardInfo.current_distance || 0),
			relation_chain: Array.isArray(cardInfo.relationChain) ? cardInfo.relationChain : [],
			relation_ranks: Array.isArray(cardInfo.relationRanks) ? cardInfo.relationRanks : [],
			display_siblings: displaySiblings.value,
			select_child_family_index: Number(cardInfo.showChildFamilyIndex || 0),
		})
		if (response.code !== 200) {
			return
		}
		const familyData = normalizeParentFamilyData(response.data?.family_data || {})
		const childFamilyCount = Number(response.data?.child_family_count || 0)
		const nextCards = resolveExpandedCardLayout(buildParentFamilyCards(cardInfo, familyData, childFamilyCount))
		const expandedUidList = nextCards.map(item => item.uid)
		cardList.value = mergeCardList(cardList.value, nextCards)
		lineList.value = mergeLineList(lineList.value, buildParentFamilyLine(cardInfo, familyData))
		updateCard(safeUid, {
			parentExpandState: true,
			parentCardExpandUidList: expandedUidList,
			allChildCardExpandUidList: Array.from(new Set([...(cardInfo.allChildCardExpandUidList || []), ...expandedUidList])),
			ChildFamilyCount: childFamilyCount || Number(cardInfo.ChildFamilyCount || 1),
		})
		saveCanvasData()
	}

	function closeParentFamily(cardInfo = {}) {
		const removeUidSet = collectRemoveUidSet(cardInfo.parentCardExpandUidList || [])
		if (!removeUidSet.size) {
			return
		}
		const safeUid = String(cardInfo.uid || '').trim()
		cardList.value = (cardList.value || []).filter(item => !removeUidSet.has(String(item?.uid || '').trim()))
		lineList.value = (lineList.value || []).filter(item => {
			const fromUid = String(item?.from_uid || '').trim()
			const familyDirection = String(item?.family_direction || 'root').trim() || 'root'
			if (removeUidSet.has(fromUid)) {
				return false
			}
			if (fromUid === safeUid && familyDirection === 'parent') {
				return false
			}
			return true
		})
		updateCard(cardInfo.uid, {
			parentExpandState: false,
			parentCardExpandUidList: [],
			allChildCardExpandUidList: (cardInfo.allChildCardExpandUidList || []).filter(uid => !removeUidSet.has(String(uid || '').trim())),
		})
		saveCanvasData()
	}

	/**
	 * 展开子家庭
	 * 调用后端 /get_family_data 获取配偶和子女数据
	 * 在画布下方添加子女卡片，同层添加配偶卡片
	 */
	async function expandChildFamily(cardInfo = {}) {
		const safeUid = String(cardInfo?.uid || '').trim()
		if (!safeUid) {
			return
		}
		const response = await requestGetFamilyData({
			select_uid: safeUid,
			root_uid: getRootUid(),
			root_birthday: getRootBirthday(),
			select_family_type: 'child',
			current_distance: Number(cardInfo.current_distance || 0),
			relation_chain: Array.isArray(cardInfo.relationChain) ? cardInfo.relationChain : [],
			relation_ranks: Array.isArray(cardInfo.relationRanks) ? cardInfo.relationRanks : [],
			display_siblings: displaySiblings.value,
			select_child_family_index: Number(cardInfo.showChildFamilyIndex || 0),
		})
		if (response.code !== 200) {
			return
		}
		const familyData = normalizeChildFamilyData(response.data?.family_data || {}, safeUid)
		const childFamilyCount = Number(response.data?.child_family_count || 0)
		const nextCards = resolveExpandedCardLayout(buildChildFamilyCards(cardInfo, familyData, childFamilyCount))
		const expandedUidList = nextCards.map(item => item.uid)
		cardList.value = mergeCardList(cardList.value, nextCards)
		lineList.value = mergeLineList(lineList.value, buildChildFamilyLine(cardInfo, familyData))
		updateCard(safeUid, {
			childExpandState: true,
			childCardExpandUidList: expandedUidList,
			allChildCardExpandUidList: Array.from(new Set([...(cardInfo.allChildCardExpandUidList || []), ...expandedUidList])),
			ChildFamilyCount: childFamilyCount || Number(cardInfo.ChildFamilyCount || 1),
		})
		saveCanvasData()
	}

	function closeChildFamily(cardInfo = {}) {
		const removeUidSet = collectRemoveUidSet(cardInfo.childCardExpandUidList || [])
		if (!removeUidSet.size) {
			return
		}
		const safeUid = String(cardInfo.uid || '').trim()
		cardList.value = (cardList.value || []).filter(item => !removeUidSet.has(String(item?.uid || '').trim()))
		lineList.value = (lineList.value || []).filter(item => {
			const fromUid = String(item?.from_uid || '').trim()
			const familyDirection = String(item?.family_direction || 'root').trim() || 'root'
			if (removeUidSet.has(fromUid)) {
				return false
			}
			if (fromUid === safeUid && familyDirection === 'child') {
				return false
			}
			return true
		})
		updateCard(cardInfo.uid, {
			childExpandState: false,
			childCardExpandUidList: [],
			allChildCardExpandUidList: (cardInfo.allChildCardExpandUidList || []).filter(uid => !removeUidSet.has(String(uid || '').trim())),
		})
		saveCanvasData()
	}

	/**
	 * 切换子家庭（用户有多个子家庭时切换到下一个）
	 */
	async function switchChildFamily(cardInfo = {}) {
		const safeCount = Number(cardInfo.ChildFamilyCount || 0)
		if (safeCount <= 1) {
			return
		}
		const nextIndex = (Number(cardInfo.showChildFamilyIndex || 0) + 1) % safeCount
		closeChildFamily(cardInfo)
		updateCard(cardInfo.uid, {
			showChildFamilyIndex: nextIndex,
			childExpandState: false,
			childCardExpandUidList: [],
		})
		const nextCard = { ...getCardByUid(cardInfo.uid), showChildFamilyIndex: nextIndex }
		await expandChildFamily(nextCard)
	}

	return {
		getCardByUid,
		expandParentFamily,
		closeParentFamily,
		expandChildFamily,
		closeChildFamily,
		switchChildFamily,
	}
}
