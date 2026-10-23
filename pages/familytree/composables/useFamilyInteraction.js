/**
 * 族谱卡片交互逻辑
 *
 * 职责：
 * 1. 单击卡片 -> 打开右侧菜单
 * 2. 长按卡片 -> 进入拖拽模式（可拖动卡片及其所有已展开的后代）
 * 3. 拖拽时按 scale 反向换算位移
 *
 * 交互判定：
 * - 触摸开始时启动 500ms 定时器
 * - 500ms 内手指抬起 -> 单击（打开菜单）
 * - 500ms 后仍在触摸 -> 长按（进入拖拽模式）
 */
import { ref } from 'vue'

export function useFamilyInteraction(options = {}) {
	const {
		cardList,
		scale,
		openCardMenu,
		saveCanvasData,
	} = options

	const clickTimer = ref(null)
	const draggingStartX = ref(0)
	const draggingStartXList = ref([])
	const isDragging = ref(false)
	const draggingCards = ref([])
	const longPressDuration = 500

	function getClickCoordFromEvent(event) {
		if (event?.touches?.length) {
			return { clientX: Number(event.touches[0].clientX || 0) }
		}
		if (event?.clientX !== undefined) {
			return { clientX: Number(event.clientX || 0) }
		}
		return null
	}

	/**
	 * 递归收集所有后代 uid
	 * @param {string} targetUid - 起始 uid
	 * @param {Set} uidSet - 收集集合
	 * @param {'root'|'parent'|'child'} direction - 收集方向
	 * @param {boolean} includeSelf - 是否包含自己
	 */
	function collectAllDescendants(targetUid, uidSet, direction = 'root', includeSelf = false) {
		const safeUid = String(targetUid || '').trim()
		if (!safeUid) {
			return
		}
		if (includeSelf) {
			uidSet.add(safeUid)
		}
		const currentCard = (cardList.value || []).find(item => String(item?.uid || '').trim() === safeUid)
		if (!currentCard) {
			return
		}
		let targetUidList = []
		if (direction === 'root') {
			targetUidList = currentCard.allChildCardExpandUidList || []
		} else if (direction === 'parent') {
			targetUidList = currentCard.parentCardExpandUidList || []
		} else if (direction === 'child') {
			targetUidList = currentCard.childCardExpandUidList || []
		}
		for (const childUid of targetUidList) {
			const nextUid = String(childUid || '').trim()
			if (!nextUid || uidSet.has(nextUid)) {
				continue
			}
			uidSet.add(nextUid)
			collectAllDescendants(nextUid, uidSet, 'root', false)
		}
	}

	function clearClickTimer() {
		if (!clickTimer.value) {
			return
		}
		clearTimeout(clickTimer.value)
		clickTimer.value = null
	}

	function resetDraggingState() {
		isDragging.value = false
		draggingCards.value = []
		draggingStartXList.value = []
	}

	function handleCardPressStart(cardInfo = {}, event) {
		const point = getClickCoordFromEvent(event)
		if (!point || cardInfo?.root) {
			return
		}
		clearClickTimer()
		isDragging.value = false
		clickTimer.value = setTimeout(() => {
			isDragging.value = true
			cardInfo.isZoomed = true
			draggingStartX.value = point.clientX
			const moveUidSet = new Set()
			collectAllDescendants(cardInfo.uid, moveUidSet, 'root', true)
			draggingCards.value = (cardList.value || []).filter(card => moveUidSet.has(String(card?.uid || '').trim()))
			draggingStartXList.value = draggingCards.value.map(card => Number(card.x || 0))
		}, longPressDuration)
		event?.stopPropagation?.()
	}

	function handleCardPressMove(event) {
		if (!isDragging.value || !draggingCards.value.length) {
			return
		}
		const point = getClickCoordFromEvent(event)
		if (!point) {
			return
		}
		const dx = (point.clientX - draggingStartX.value) / Number(scale.value || 1)
		draggingCards.value.forEach((card, index) => {
			card.x = draggingStartXList.value[index] + dx
		})
	}

	function handleCardPressEnd(cardInfo = {}) {
		clearClickTimer()
		if (!isDragging.value) {
			openCardMenu(cardInfo)
		} else {
			saveCanvasData()
		}
		cardInfo.isZoomed = false
		resetDraggingState()
	}

	return {
		draggingCards,
		collectAllDescendants,
		handleCardPressStart,
		handleCardPressMove,
		handleCardPressEnd,
		clearClickTimer,
	}
}
