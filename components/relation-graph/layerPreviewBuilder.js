/**
 * 单层关系预览构建器（消息内容 / 扫码邀请 共用）
 *
 * 职责：把「层原始数据」(parent_uids_list / child_uids_list) 归一化为 RelationGraph 的 relationData，
 * 并内置必填卡补全规则：
 * - 族谱父家庭视角：parent_uids 必须 2 张卡（父亲+母亲），缺位补「未填入」卡
 * - 族谱子家庭视角：夫妻位必须 2 张（中心用户 + 配偶），配偶缺位补「未填入」卡
 * - 组织父级视角：parent_uids 必须 1 张卡，缺位补「未填入」上级卡
 *
 * 补全机制：blankContext 成员 + showAddSlots=false + requiredSlots（由 relationGraphBuilder 渲染为「未填入」卡），
 * 不渲染任何「添加 XX」卡与扩充关系卡（那是修改关系弹窗 edit 风格专属，本构建器不涉及）。
 *
 * 与「修改关系」的差异仅由调用方传参决定：
 * - 修改关系：displayMode=both + showAddSlots=true + 添加/删除交互（独立实现，不复用本构建器）
 * - 消息内容 / 邀请内容：本构建器输出的单层只读预览
 */

function _cleanUidList(list) {
	return (Array.isArray(list) ? list : []).map((uid) => String(uid || '').trim()).filter(Boolean)
}

function _blank(familyType, relationship, familyId) {
	return { blankContext: { familyType, relationship, familyId } }
}

/**
 * 构建单层关系预览 relationData
 * @param {Object} options
 * @param {'blood'|'org'} options.mode            族谱 / 组织
 * @param {'parent'|'child'} options.view         层作为父家庭（parent-only）或子家庭（child-only）渲染
 * @param {Object} options.layer                  层原始数据 { layer_id/family_id, parent_uids_list, child_uids_list }
 * @param {string} options.centerUid              中心卡 uid
 * @param {number} [options.centerGender]         中心卡性别（1男 2女 3未知，决定夫妻位左右布局）
 * @param {boolean} [options.centerMarkBorder]    中心卡高亮边框
 * @param {string} [options.centerMarkTag]        中心卡角标（如「待添加」）
 * @param {string} [options.highlightUid]         需要高亮边框的锚点成员 uid
 * @param {Object} [options.target]               待变更加入/移除的目标成员
 * @param {string} options.target.uid
 * @param {string} options.target.slot            blood: 'father'|'mother'|'spouse'|'child'；org: 'parent'|'child'
 * @param {string} [options.target.markTag]       目标卡角标（如「待添加」「待删除」）
 * @param {'add'|'remove'} [options.target.action]  add=插入/占据槽位；remove=标记已有卡
 * @returns {Object} relationData
 */
export function buildLayerPreviewData(options = {}) {
	const mode = options.mode === 'org' ? 'org' : 'blood'
	const view = options.view === 'parent' ? 'parent' : 'child'
	const layer = options.layer || {}
	const familyId = String(layer.layer_id || layer.family_id || '').trim()
	const centerUid = String(options.centerUid || '').trim()
	const centerGender = Number(options.centerGender ?? 3)
	const highlightUid = String(options.highlightUid || '').trim()
	const target = options.target && options.target.uid ? options.target : null
	const targetUid = target ? String(target.uid || '').trim() : ''
	const targetSlot = target ? String(target.slot || '').trim() : ''
	const targetTag = target ? String(target.markTag || '').trim() : ''
	const targetAction = target && target.action === 'remove' ? 'remove' : 'add'

	// parent_uids_list 槽位约定（normalize_parent_uid_slots）：[0]=父亲 [1]=母亲，空槽为 ''。
	// 族谱模式必须按槽位取，禁止过滤空串（否则母亲会错位到父亲槽位）
	const rawParentUids = Array.isArray(layer.parent_uids_list) ? layer.parent_uids_list : []
	const parentUidSlots = [String(rawParentUids[0] || '').trim(), String(rawParentUids[1] || '').trim()]
	// 组织模式/兜底查找用：过滤空槽的紧凑列表
	const parentUids = _cleanUidList(layer.parent_uids_list)
	const childUids = _cleanUidList(layer.child_uids_list)
	// label: 卡片角色称谓（与族谱画布/修改关系一致，显示在卡片名字下方）
	const mark = (uid, label = '') => ({ uid, appellation: label, ...(uid === highlightUid ? { markBorder: true } : {}) })

	// 目标加入子女行：add 追加（防重复）；remove 标记已有
	function applyChildTarget(childs, childLabel) {
		if (!target || targetSlot !== 'child') return childs
		if (targetAction === 'remove') {
			return childs.map((item) => (item.uid === targetUid ? { ...item, markTag: targetTag } : item))
		}
		if (targetUid && !childs.some((item) => item.uid === targetUid)) {
			return [...childs, { uid: targetUid, appellation: childLabel, markTag: targetTag }]
		}
		return childs.map((item) => (item.uid === targetUid ? { ...item, markTag: targetTag } : item))
	}

	const base = {
		...(mode === 'org' ? { mode: 'org' } : {}),
		centerUid,
		centerGender,
		...(options.centerMarkBorder ? { centerMarkBorder: true } : {}),
		...(options.centerMarkTag ? { centerMarkTag: String(options.centerMarkTag) } : {}),
		showAddSlots: false,
	}

	if (mode === 'org') {
		if (view === 'parent') {
			// 组织父级视角：上级必须 1 张卡，缺位补「未填入」
			const parentUid = parentUids.find((uid) => uid !== centerUid) || parentUids[0] || ''
			const parentEntry = target && targetSlot === 'parent'
				? { uid: targetUid, appellation: '上级', markTag: targetTag }
				: parentUid
					? mark(parentUid, '上级')
					: _blank('parent', 'parent', familyId)
			return {
				...base,
				displayMode: 'parent-only',
				requiredSlots: ['parent'],
				parentFamily: { familyId, parent: parentEntry, childs: applyChildTarget(childUids.map((uid) => mark(uid, '同级')), '同级') },
				childFamily: {},
			}
		}
		return {
			...base,
			displayMode: 'child-only',
			requiredSlots: [],
			parentFamily: {},
			childFamily: { familyId, childs: applyChildTarget(childUids.map((uid) => mark(uid, '下级')), '下级') },
		}
	}

	if (view === 'parent') {
		// 族谱父家庭视角：父/母必须各 1 张卡，缺位补「未填入」（按槽位取，[0]=父亲 [1]=母亲）
		const manUid = parentUidSlots[0] || ''
		const womanUid = parentUidSlots[1] || ''
		const manEntry = target && targetSlot === 'father'
			? { uid: targetUid, appellation: '父亲', markTag: targetTag }
			: manUid
				? mark(manUid, '父亲')
				: _blank('parent', 'man', familyId)
		const womanEntry = target && targetSlot === 'mother'
			? { uid: targetUid, appellation: '母亲', markTag: targetTag }
			: womanUid
				? mark(womanUid, '母亲')
				: _blank('parent', 'woman', familyId)
		return {
			...base,
			displayMode: 'parent-only',
			requiredSlots: ['father', 'mother'],
			parentFamily: { familyId, man: manEntry, woman: womanEntry, childs: applyChildTarget(childUids.map((uid) => mark(uid, '兄弟姐妹')), '兄弟姐妹') },
			childFamily: {},
		}
	}

	// 族谱子家庭视角：夫妻位必须 2 张（中心用户 + 配偶），配偶缺位补「未填入」
	// 配偶按中心卡性别取对侧槽位：中心为男→母亲槽位[1]，中心为女→父亲槽位[0]，未知→排除中心卡后第一个
	const spouseUid = centerGender === 1
		? (parentUidSlots[1] && parentUidSlots[1] !== centerUid ? parentUidSlots[1] : '')
		: centerGender === 2
			? (parentUidSlots[0] && parentUidSlots[0] !== centerUid ? parentUidSlots[0] : '')
			: parentUids.find((uid) => uid !== centerUid) || ''
	// 配偶称谓与槽位身份（blankContext 用）：中心为男→配偶为 woman，中心为女→配偶为 man
	const spouseAppellation = centerGender === 1 ? '妻子' : centerGender === 2 ? '丈夫' : '配偶'
	const spouseRelationship = centerGender === 1 ? 'woman' : centerGender === 2 ? 'man' : 'woman'
	const spouseEntry = target && targetSlot === 'spouse'
		? { uid: targetUid, appellation: spouseAppellation, markTag: targetTag }
		: spouseUid
			? mark(spouseUid, spouseAppellation)
			: _blank('child', spouseRelationship, familyId)
	return {
		...base,
		displayMode: 'child-only',
		requiredSlots: ['spouse'],
		parentFamily: {},
		childFamily: { familyId, spouse: spouseEntry, childs: applyChildTarget(childUids.map((uid) => mark(uid, '子女')), '子女') },
	}
}
