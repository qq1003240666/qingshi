/**
 * 关系图构建工具
 * 将关系 JSON 转换为画布卡片列表 + 连线列表
 *
 * 关系 JSON 格式（统一）：
 * {
 *   centerUid: '当前用户uid',
 *   centerGender: 1 | 2,          // 1男 2女（决定配偶左右：男→配偶在右，女→配偶在左）
 *   layoutSpouseSide: 'auto' | 'left' | 'right',  // 可选，强制配偶位置（'left'→女性逻辑：配偶左、兄弟姐妹右；'right'→男性逻辑；'auto'→按 centerGender）
 *   centerMarkBorder: true,       // 可选，中心卡片加边框（被修改关系的人）
 *   centerMarkTag: '标签文本',     // 可选，中心卡片右上角标签
 *   displayMode: 'both' | 'parent-only' | 'child-only',  // 默认 'both'
 *   mode: 'blood' | 'org',  // 默认 'blood'（血缘模式）；'org' 组织模式差异：
 *                           //   1. 父级最多一个：parentFamily.parent 替代 man/woman，空位只补一张"添加上级"卡片
 *                           //   2. 无配偶位：childFamily 不渲染"添加妻子/添加丈夫"占位卡片
 *                           //   3. 占位卡片文案：添加兄弟姐妹→添加同级，添加子女→添加下级
 *   showAddSlots: true | false,   // 默认 true，false 时不 push "添加 XX" 占位
 *   requiredSlots: ['father','mother','spouse','child'],  // showAddSlots=false 时这些空位显示"未填入"卡片
 *   parentFamily: {
 *     familyId: 'xxx',
 *     man: { uid, markBorder, markTag } | { blankContext:{...} } | null,
 *     woman: { uid, markBorder, markTag } | { blankContext:{...} } | null,
 *     childs: [{ uid, markBorder, markTag }]
 *   },
 *   childFamily: {
 *     familyId: 'xxx',
 *     spouse: { uid, markBorder, markTag } | { blankContext:{...} } | null,
 *     childs: [{ uid, markBorder, markTag }]
 *   }
 * }
 *
 * 成员对象标记字段：
 * - markBorder: true → 卡片加边框（被修改关系的人）
 * - markTag: '标签文本' → 右上角标签（被添加的人，如"待添加"/"待删除"）
 */
import { TREE_CARD_SIZE } from '@/pages/familytree/constants'

let blankSeq = 0
function nextBlankUid(role) {
	blankSeq += 1
	return `_blank_${role}_${blankSeq}`
}

let unfilledSeq = 0
function nextUnfilledUid(role) {
	unfilledSeq += 1
	return `_unfilled_${role}_${unfilledSeq}`
}

/**
 * 判断是否为空白卡片的 uid（"添加 XX" 占位）
 */
export function isBlankCardUid(uid) {
	return String(uid || '').startsWith('_blank_')
}

/**
 * 判断是否为"未填入"卡片的 uid（必填位缺失）
 */
export function isUnfilledCardUid(uid) {
	return String(uid || '').startsWith('_unfilled_')
}

function makeCard(uid, x, y, extra = {}) {
	return { uid: String(uid), x: Math.round(x), y: Math.round(y), ...extra }
}

// 解析成员：有 uid 的为真实成员，否则按 showAddSlots/requiredSlots 决定生成"添加"占位 / "未填入"卡片 / 跳过
function resolveMember(member, blankRole, defaultAppellation, opts = {}) {
	const { showAddSlots = true, requiredSlots = [], slotKey = '' } = opts
	// 真实成员
	if (member && member.uid) {
		return {
			uid: String(member.uid).trim(),
			appellation: member.appellation || '',
			isBlank: false,
			isUnfilled: false,
			blankContext: null,
			markBorder: Boolean(member.markBorder),
			markTag: member.markTag || '',
		}
	}
	// 空位：showAddSlots=false 时
	if (!showAddSlots) {
		// 必填位 → "未填入"卡片
		if (slotKey && requiredSlots.includes(slotKey)) {
			return {
				uid: nextUnfilledUid(blankRole),
				appellation: '未填入',
				isBlank: false,
				isUnfilled: true,
				blankContext: null,
				markBorder: false,
				markTag: '',
			}
		}
		// 非必填位 → 跳过（返回 null，由调用方判断）
		return null
	}
	// showAddSlots=true → "添加 XX" 占位
	return {
		uid: nextBlankUid(blankRole),
		appellation: member?.appellation || defaultAppellation,
		isBlank: true,
		isUnfilled: false,
		blankContext: member?.blankContext || null,
		markBorder: false,
		markTag: '',
	}
}

/**
 * 从关系 JSON 构建画布数据
 * @param {Object} relationData - 关系 JSON
 * @param {{width: number, height: number}} canvasSize - 画布尺寸
 * @param {{width: number, height: number}} [cardSize] - 自定义卡片尺寸
 * @returns {{ cardList: Array, lineList: Array }}
 */
export function buildRelationGraph(relationData = {}, canvasSize = {}, cardSize = {}) {
	const cardList = []
	const lineList = []

	const centerUid = String(relationData.centerUid || '').trim()
	if (!centerUid) {
		return { cardList, lineList }
	}

	const canvasW = Number(canvasSize.width || TREE_CARD_SIZE.width * 10)
	const canvasH = Number(canvasSize.height || TREE_CARD_SIZE.height * 10)
	const cardW = Number(cardSize.width || TREE_CARD_SIZE.width)
	const cardH = Number(cardSize.height || TREE_CARD_SIZE.height)

	// 新增顶层字段（带默认值，向下兼容）
	const displayMode = String(relationData.displayMode || 'both').trim()
	const showAddSlots = relationData.showAddSlots !== false // 默认 true
	const requiredSlots = Array.isArray(relationData.requiredSlots) ? relationData.requiredSlots : []
	// blood=血缘模式（默认）；org=组织模式（父级最多一个、无配偶位）
	const graphMode = String(relationData.mode || 'blood').trim()
	const isOrgMode = graphMode === 'org'

	const memberOpts = { showAddSlots, requiredSlots }

	const hGap = 22 // 水平间距
	const vGap = 48 // 垂直行间距

	// 中心坐标
	const centerX = canvasW / 2 - cardW / 2
	const middleY = canvasH / 2 - cardH / 2
	const topY = middleY - cardH - vGap
	const bottomY = middleY + cardH + vGap

	const centerGender = Number(relationData.centerGender || 3)
	// 配偶位置：'auto'（按性别）/ 'left'（女性逻辑：配偶左、兄弟姐妹右）/ 'right'（男性逻辑：配偶右、兄弟姐妹左）
	const layoutSpouseSide = String(relationData.layoutSpouseSide || 'auto').trim()
	const spouseOnRight = layoutSpouseSide === 'left'
		? false
		: layoutSpouseSide === 'right'
			? true
			: centerGender === 1

	const showParentFamily = displayMode === 'both' || displayMode === 'parent-only'
	const showChildFamily = displayMode === 'both' || displayMode === 'child-only'

	// ============== 中排：兄弟姐妹 + 中心 + 配偶 ==============
	const centerMarkBorder = Boolean(relationData.centerMarkBorder)
	const centerMarkTag = relationData.centerMarkTag || ''
	const centerCard = makeCard(centerUid, centerX, middleY, { gender: centerGender, markBorder: centerMarkBorder, markTag: centerMarkTag })
	cardList.push(centerCard)

	// 兄弟姐妹（父家庭的其他子女）—— 仅 parent family 可见时显示
	let siblings = []
	if (showParentFamily) {
		const siblingChilds = (Array.isArray(relationData.parentFamily?.childs) ? relationData.parentFamily.childs : [])
			.filter(item => String(item?.uid || '').trim() && String(item.uid).trim() !== centerUid)
			.map(item => resolveMember(item, 'sibling', '兄弟姐妹', memberOpts))
			.filter(Boolean)
		// 添加兄弟姐妹占位（showAddSlots=true 时才 push；org 模式文案为"添加同级"）
		if (showAddSlots) {
			const siblingFamilyId = String(relationData.parentFamily?.familyId || '').trim()
			siblingChilds.push(resolveMember(
				{ blankContext: { familyType: 'parent', relationship: 'child', familyId: siblingFamilyId } },
				'sibling_add',
				isOrgMode ? '添加同级' : '添加兄弟姐妹',
				memberOpts
			))
		}
		siblings = siblingChilds
	}

	// 配偶（子家庭）—— 仅 child family 可见时显示；org 模式无配偶位，直接跳过
	let spouseResolved = null
	let spouseCard = null
	if (showChildFamily && !isOrgMode) {
		const spouseAppellation = centerGender === 1 ? '妻子' : '丈夫'
		spouseResolved = resolveMember(relationData.childFamily?.spouse, 'spouse', `添加${spouseAppellation}`, { ...memberOpts, slotKey: 'spouse' })
		if (spouseResolved) {
			spouseCard = makeCard(
				spouseResolved.uid,
				0,
				middleY,
				spouseResolved.isBlank
					? { appellation: spouseResolved.appellation, isBlank: true, blankContext: spouseResolved.blankContext, markBorder: spouseResolved.markBorder, markTag: spouseResolved.markTag }
					: { appellation: spouseResolved.appellation, markBorder: spouseResolved.markBorder, markTag: spouseResolved.markTag }
			)
		}
	}

	// 计算中排各卡片 x 坐标
	if (showChildFamily && spouseCard) {
		if (spouseOnRight) {
			// 左侧：兄弟姐妹；右侧：配偶
			spouseCard.x = centerX + cardW + hGap
			// 兄弟姐妹从中心向左排列
			siblings.forEach((sib, idx) => {
				const x = centerX - (idx + 1) * (cardW + hGap)
				cardList.push(makeCard(sib.uid, x, middleY, sib.isBlank
					? { appellation: sib.appellation, isBlank: true, blankContext: sib.blankContext, markBorder: sib.markBorder, markTag: sib.markTag }
					: { appellation: sib.appellation, markBorder: sib.markBorder, markTag: sib.markTag }))
			})
		} else {
			// 左侧：配偶；右侧：兄弟姐妹
			spouseCard.x = centerX - cardW - hGap
			siblings.forEach((sib, idx) => {
				const x = centerX + (idx + 1) * (cardW + hGap)
				cardList.push(makeCard(sib.uid, x, middleY, sib.isBlank
					? { appellation: sib.appellation, isBlank: true, blankContext: sib.blankContext, markBorder: sib.markBorder, markTag: sib.markTag }
					: { appellation: sib.appellation, markBorder: sib.markBorder, markTag: sib.markTag }))
			})
		}
		cardList.push(spouseCard)
	} else {
		// 无配偶卡片：兄弟姐妹正常排列（从中心向左或右）
		// org 模式：同级统一排在中心卡右侧，数组末位的"添加同级"自然落在最右边
		siblings.forEach((sib, idx) => {
			const x = isOrgMode
				? centerX + (idx + 1) * (cardW + hGap)
				: spouseOnRight
					? centerX - (idx + 1) * (cardW + hGap)
					: centerX + (idx + 1) * (cardW + hGap)
			cardList.push(makeCard(sib.uid, x, middleY, sib.isBlank
				? { appellation: sib.appellation, isBlank: true, blankContext: sib.blankContext, markBorder: sib.markBorder, markTag: sib.markTag }
				: { appellation: sib.appellation, markBorder: sib.markBorder, markTag: sib.markTag }))
		})
	}

	// ============== 上排：父亲 + 母亲（血缘）/ 单个上级（组织），仅 parent family 可见时 ==============
	let fatherResolved = null
	let motherResolved = null
	let orgParentResolved = null
	if (showParentFamily) {
		const pf = relationData.parentFamily || {}
		// 父母居中于 中心+配偶 对的上方（无配偶时以中心卡为准）
		const spouseX = spouseCard ? spouseCard.x : centerX + cardW
		const coupleMidX = (centerCard.x + spouseX) / 2
		if (isOrgMode) {
			// 组织模式：父级最多一个（pf.parent），空位只补一张"添加上级"卡片，居中于中心卡正上方
			orgParentResolved = resolveMember(pf.parent, 'parent', '添加上级', { ...memberOpts, slotKey: 'parent' })
			if (orgParentResolved) {
				const parentX = coupleMidX - cardW / 2
				cardList.push(makeCard(orgParentResolved.uid, parentX, topY, orgParentResolved.isBlank
					? { appellation: orgParentResolved.appellation, isBlank: true, blankContext: orgParentResolved.blankContext, markBorder: orgParentResolved.markBorder, markTag: orgParentResolved.markTag }
					: { appellation: orgParentResolved.appellation, markBorder: orgParentResolved.markBorder, markTag: orgParentResolved.markTag }))
			}
		} else {
			fatherResolved = resolveMember(pf.man, 'father', '添加父亲', { ...memberOpts, slotKey: 'father' })
			motherResolved = resolveMember(pf.woman, 'mother', '添加母亲', { ...memberOpts, slotKey: 'mother' })

			const fatherX = coupleMidX - cardW - hGap / 2
			const motherX = coupleMidX + hGap / 2

			if (fatherResolved) {
				cardList.push(makeCard(fatherResolved.uid, fatherX, topY, fatherResolved.isBlank
					? { appellation: fatherResolved.appellation, isBlank: true, blankContext: fatherResolved.blankContext, markBorder: fatherResolved.markBorder, markTag: fatherResolved.markTag }
					: { appellation: fatherResolved.appellation, markBorder: fatherResolved.markBorder, markTag: fatherResolved.markTag }))
			}
			if (motherResolved) {
				cardList.push(makeCard(motherResolved.uid, motherX, topY, motherResolved.isBlank
					? { appellation: motherResolved.appellation, isBlank: true, blankContext: motherResolved.blankContext, markBorder: motherResolved.markBorder, markTag: motherResolved.markTag }
					: { appellation: motherResolved.appellation, markBorder: motherResolved.markBorder, markTag: motherResolved.markTag }))
			}
		}
	}

	// ============== 下排：子女 + 添加子女（仅 child family 可见时） ==============
	let children = []
	if (showChildFamily) {
		const childMembers = (Array.isArray(relationData.childFamily?.childs) ? relationData.childFamily.childs : [])
			.filter(item => String(item?.uid || '').trim())
			.map(item => resolveMember(item, 'child', '子女', memberOpts))
			.filter(Boolean)
		// 添加子女占位（showAddSlots=true 时才 push；org 模式文案为"添加下级"）
		if (showAddSlots) {
			const childFamilyId = String(relationData.childFamily?.familyId || '').trim()
			childMembers.push(resolveMember(
				{ blankContext: { familyType: 'child', relationship: 'child', familyId: childFamilyId } },
				'child_add',
				isOrgMode ? '添加下级' : '添加子女',
				memberOpts
			))
		}
		children = childMembers

		// 子女居中于 中心+配偶 对的下方（无配偶时以中心卡为准）
		const spouseX = spouseCard ? spouseCard.x : centerX + cardW
		const coupleMidX = (centerCard.x + spouseX) / 2
		const totalChildWidth = children.length * cardW + Math.max(0, children.length - 1) * hGap
		const childStartX = coupleMidX - totalChildWidth / 2
		children.forEach((child, idx) => {
			const x = childStartX + idx * (cardW + hGap)
			cardList.push(makeCard(child.uid, x, bottomY, child.isBlank
				? { appellation: child.appellation, isBlank: true, blankContext: child.blankContext, markBorder: child.markBorder, markTag: child.markTag }
				: { appellation: child.appellation, markBorder: child.markBorder, markTag: child.markTag }))
		})
	}

	// ============== 连线 ==============
	// 1. 父母连线 —— 血缘模式：父-母夫妻线 + 向下连到中心和兄弟姐妹；组织模式：单上级向下连线
	if (showParentFamily && isOrgMode && orgParentResolved) {
		const siblingUids = siblings.map(s => s.uid)
		lineList.push({
			from_uid: centerUid,
			parent_left_uid: orgParentResolved.uid,
			parent_right_uid: '',
			child_uid: [centerUid, ...siblingUids],
		})
	} else if (showParentFamily && !isOrgMode && fatherResolved && motherResolved) {
		const siblingUids = siblings.map(s => s.uid)
		lineList.push({
			from_uid: centerUid,
			parent_left_uid: fatherResolved.uid,
			parent_right_uid: motherResolved.uid,
			child_uid: [centerUid, ...siblingUids],
		})
	}

	// 2. 中心-配偶连线 —— 血缘模式：夫妻线 + 向下连到子女；组织模式：无配偶，中心卡单独向下连线
	if (showChildFamily && isOrgMode && children.length) {
		const childUids = children.map(c => c.uid)
		lineList.push({
			from_uid: centerUid,
			parent_left_uid: centerUid,
			parent_right_uid: '',
			child_uid: childUids,
		})
	} else if (showChildFamily && !isOrgMode && spouseResolved) {
		const childUids = children.map(c => c.uid)
		lineList.push({
			from_uid: centerUid,
			parent_left_uid: spouseOnRight ? centerUid : spouseResolved.uid,
			parent_right_uid: spouseOnRight ? spouseResolved.uid : centerUid,
			child_uid: childUids,
		})
	}

	return { cardList, lineList }
}
