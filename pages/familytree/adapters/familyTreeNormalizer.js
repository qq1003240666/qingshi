/**
 * 族谱关系树数据规范化
 * 负责将后端返回的家庭数据转换为画布上的卡片和连线
 */
import { TREE_CARD_SIZE } from '../constants'

const TREE_HORIZONTAL_GAP = TREE_CARD_SIZE.horizontalGap

/**
 * 构建卡片基础结构
 * @param {Object} member - 后端返回的成员数据
 * @param {Object} overrides - 覆盖字段
 * @returns {Object} 卡片对象
 */
function buildBaseCard(member = {}, overrides = {}) {
	return {
		uid: String(member.uid || '').trim(),
		x: 0,
		y: 0,
		isZoomed: false,
		allChildCardExpandUidList: [],
		parentCardExpandUidList: [],
		childCardExpandUidList: [],
		current_distance: Number(member.current_distance || 0),
		lastExpandDirection: String(member.of_direction || 'root').trim() || 'root',
		parentExpandState: false,
		childExpandState: false,
		ChildFamilyCount: Number(overrides.ChildFamilyCount || 1),
		showChildFamilyIndex: Number(overrides.showChildFamilyIndex || 0),
		relationChain: Array.isArray(member.relation_chain) ? member.relation_chain : [],
		relationRanks: Array.isArray(member.relation_ranks) ? member.relation_ranks : [],
		appellation: String(member.appellation || '').trim(),
		isPlaceholder: Boolean(member.isPlaceholder),
		placeholderRole: String(member.placeholderRole || '').trim(),
		...overrides,
	}
}

/**
 * 构建根节点卡片（居中放置）
 * @param {string} rootUid - 根用户 uid
 * @param {{width: number, height: number}} canvasSize - 画布尺寸
 */
export function buildRootCard(rootUid, canvasSize) {
	return buildBaseCard(
		{ uid: rootUid, appellation: '我', current_distance: 0, relation_chain: [], of_direction: 'root' },
		{
			x: Math.round(canvasSize.width / 2 - TREE_CARD_SIZE.width / 2),
			y: Math.round(canvasSize.height / 2 - TREE_CARD_SIZE.height / 2),
			root: true,
			lastExpandDirection: 'root',
		}
	)
}

/**
 * 构建展开父家庭时新增的卡片
 * 父母放在上方一行，兄弟姐妹放在当前用户同一行
 * @param {Object} selectedCard - 当前选中的卡片
 * @param {Object} familyData - 后端返回的家庭数据 {man, woman, childs}
 * @param {number} childFamilyCount - 子家庭数量
 */
export function buildParentFamilyCards(selectedCard, familyData = {}, childFamilyCount = 0) {
	const nextCards = []
	const parentY = Number(selectedCard.y || 0) - TREE_CARD_SIZE.levelGap
	const baseCenterX = Number(selectedCard.x || 0) + TREE_CARD_SIZE.width / 2
	if (familyData.man?.uid) {
		nextCards.push(buildBaseCard(familyData.man, {
			x: Math.round(baseCenterX - TREE_CARD_SIZE.width - TREE_HORIZONTAL_GAP / 2),
			y: parentY,
			lastExpandDirection: 'child',
			ChildFamilyCount: 1,
		}))
	}
	if (familyData.woman?.uid) {
		nextCards.push(buildBaseCard(familyData.woman, {
			x: Math.round(baseCenterX + TREE_HORIZONTAL_GAP / 2),
			y: parentY,
			lastExpandDirection: 'child',
			ChildFamilyCount: 1,
		}))
	}
	const childUidList = Array.isArray(familyData.childs) ? familyData.childs : []
	const totalWidth = childUidList.length ? childUidList.length * TREE_CARD_SIZE.width + Math.max(childUidList.length - 1, 0) * TREE_HORIZONTAL_GAP : 0
	const startX = Math.round(baseCenterX - totalWidth / 2)
	childUidList.forEach((childItem, index) => {
		const childUid = String(childItem?.uid || '').trim()
		if (!childUid || childUid === String(selectedCard.uid || '').trim()) {
			return
		}
		nextCards.push(buildBaseCard(childItem, {
			x: startX + index * (TREE_CARD_SIZE.width + TREE_HORIZONTAL_GAP),
			y: Number(selectedCard.y || 0),
			lastExpandDirection: 'parent',
			ChildFamilyCount: childUid === String(selectedCard.uid || '').trim() ? childFamilyCount : 1,
		}))
	})
	return nextCards
}

/**
 * 构建父家庭的连线描述
 * @param {Object} selectedCard - 当前选中的卡片
 * @param {Object} familyData - 家庭数据
 */
export function buildParentFamilyLine(selectedCard, familyData = {}) {
	const childUidList = (Array.isArray(familyData.childs) ? familyData.childs : [])
		.map(item => String(item?.uid || '').trim())
		.filter(Boolean)
	return {
		from_uid: String(selectedCard.uid || '').trim(),
		family_direction: 'parent',
		parent_left_uid: String(familyData.man?.uid || '').trim(),
		parent_right_uid: String(familyData.woman?.uid || '').trim(),
		child_uid: childUidList,
	}
}

/**
 * 构建展开子家庭时新增的卡片
 * 配偶放在当前用户同一行，子女放在下方一行
 * @param {Object} selectedCard - 当前选中的卡片
 * @param {Object} familyData - 家庭数据
 * @param {number} childFamilyCount - 子家庭数量
 */
export function buildChildFamilyCards(selectedCard, familyData = {}, childFamilyCount = 0) {
	const nextCards = []
	const childY = Number(selectedCard.y || 0) + TREE_CARD_SIZE.levelGap
	const partnerY = Number(selectedCard.y || 0)
	const baseCenterX = Number(selectedCard.x || 0) + TREE_CARD_SIZE.width / 2
	if (familyData.man?.uid && String(familyData.man.uid || '').trim() !== String(selectedCard.uid || '').trim()) {
		nextCards.push(buildBaseCard(familyData.man, {
			x: Math.round(baseCenterX - TREE_CARD_SIZE.width - TREE_HORIZONTAL_GAP / 2),
			y: partnerY,
			lastExpandDirection: 'child',
			ChildFamilyCount: Number(familyData.man?.uid || '') === String(selectedCard.uid || '').trim() ? childFamilyCount : 1,
		}))
	}
	if (familyData.woman?.uid && String(familyData.woman.uid || '').trim() !== String(selectedCard.uid || '').trim()) {
		nextCards.push(buildBaseCard(familyData.woman, {
			x: Math.round(baseCenterX + TREE_HORIZONTAL_GAP / 2),
			y: partnerY,
			lastExpandDirection: 'child',
			ChildFamilyCount: Number(familyData.woman?.uid || '') === String(selectedCard.uid || '').trim() ? childFamilyCount : 1,
		}))
	}
	const childUidList = Array.isArray(familyData.childs) ? familyData.childs : []
	const totalWidth = childUidList.length ? childUidList.length * TREE_CARD_SIZE.width + Math.max(childUidList.length - 1, 0) * TREE_HORIZONTAL_GAP : 0
	const startX = Math.round(baseCenterX - totalWidth / 2)
	childUidList.forEach((childItem, index) => {
		nextCards.push(buildBaseCard(childItem, {
			x: startX + index * (TREE_CARD_SIZE.width + TREE_HORIZONTAL_GAP),
			y: childY,
			lastExpandDirection: 'parent',
			ChildFamilyCount: 1,
		}))
	})
	return nextCards
}

/**
 * 构建子家庭的连线描述
 * @param {Object} selectedCard - 当前选中的卡片
 * @param {Object} familyData - 家庭数据
 */
export function buildChildFamilyLine(selectedCard, familyData = {}) {
	const parentLeftUid = String(familyData.man?.uid || '').trim()
	const parentRightUid = String(familyData.woman?.uid || '').trim()
	const childUidList = (Array.isArray(familyData.childs) ? familyData.childs : [])
		.map(item => String(item?.uid || '').trim())
		.filter(Boolean)
	return {
		from_uid: String(selectedCard.uid || '').trim(),
		family_direction: 'child',
		parent_left_uid: parentLeftUid,
		parent_right_uid: parentRightUid,
		child_uid: childUidList,
	}
}

/**
 * 合并新旧卡片列表（按 uid 去重，已存在的 uid 跳过不覆盖）
 * @param {Array} currentCardList - 当前卡片列表
 * @param {Array} nextCards - 新增卡片列表
 */
export function mergeCardList(currentCardList = [], nextCards = []) {
	const cardMap = new Map((Array.isArray(currentCardList) ? currentCardList : []).map(item => [String(item.uid || '').trim(), item]))
	nextCards.forEach(cardItem => {
		const safeUid = String(cardItem?.uid || '').trim()
		if (!safeUid) {
			return
		}
		// 已存在的 uid 保留原位置与展开状态，但用最新数据刷新称谓/排行，避免旧称谓长期缓存
		const existingCard = cardMap.get(safeUid)
		if (existingCard) {
			if (cardItem.appellation) {
				existingCard.appellation = cardItem.appellation
			}
			if (Array.isArray(cardItem.relationRanks) && cardItem.relationRanks.length) {
				existingCard.relationRanks = cardItem.relationRanks
			}
			if (Array.isArray(cardItem.relationChain) && cardItem.relationChain.length && !Array.isArray(existingCard.relationChain)) {
				existingCard.relationChain = cardItem.relationChain
			}
			return
		}
		cardMap.set(safeUid, cardItem)
	})
	return Array.from(cardMap.values())
}

/**
 * 合并新旧连线列表（同一 from_uid + family_direction 替换）
 * @param {Array} currentLineList - 当前连线列表
 * @param {Object} nextLineItem - 新连线项
 */
export function mergeLineList(currentLineList = [], nextLineItem) {
	const lineList = Array.isArray(currentLineList) ? [...currentLineList] : []
	if (!nextLineItem?.from_uid) {
		return lineList
	}
	const fromUid = String(nextLineItem.from_uid || '').trim()
	const familyDirection = String(nextLineItem.family_direction || 'root').trim() || 'root'
	const filteredLineList = lineList.filter(item => String(item?.from_uid || '').trim() !== fromUid || String(item?.family_direction || 'root').trim() !== familyDirection)
	filteredLineList.push(nextLineItem)
	return filteredLineList
}
