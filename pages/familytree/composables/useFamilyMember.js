/**
 * 族谱成员增删业务逻辑
 *
 * 职责：
 * 1. 添加家庭成员（正式用户 / 临时用户）
 * 2. 删除家庭成员
 * 3. 自动同意审批（当前用户有 manage 权限时）
 * 4. 操作后刷新用户缓存和画布
 * 5. 搜索用户（缓存优先，回退到后端查询）
 * 6. 加载家庭快照（修改关系菜单用）
 * 7. 邀请替换临时用户
 *
 * 审批流程：
 * - 前端调用 send_add_family_member / send_delete_family_member 创建消息
 * - 当前用户有 manage 权限时，前端自动调用 message_action 同意审批
 * - 后端 apply_add_family_member_action / apply_delete_family_member_action 实际写入 family_layer
 * - 操作完成后通过 emitFamilyTreeRefresh 通知画布刷新
 */
import { httpRequest } from '@/utils/request'
import { getUserinfo, getUserinfoBySelect, searchCachedUsers } from '@/utils/userCache'
import {
	requestGetAllFamilyData,
	requestGetTmpUserReplaceInviteInfo,
	requestMessageAction,
	requestSendAddFamilyMember,
	requestSendDeleteFamilyMember,
} from '../adapters/familyTreeApi'
import { emitFamilyTreeRefresh } from './useFamilyRefreshBridge'

export function useFamilyMember(store, canvas) {
	const {
		currentSelectCard,
		addFamilyContext,
		addUserUseTmp,
		searchId,
		searchResults,
		addTmpUserData,
		familySnapshotLoading,
		parentFamilyData,
		childFamilyData,
		closeCardMenu,
		switchMenuType,
		resetAddFamilyDraft,
		replaceInviteData,
		replaceInvitePopupVisible,
		familyAddPopupVisible,
		familyEditPopupVisible,
	} = store

	function handleSwitchAddUserType(type) {
		addUserUseTmp.value = type === 'tmp'
		searchResults.value = []
		const relationship = String(addFamilyContext.value?.relationship || '').trim()
		if (relationship === 'man') {
			addTmpUserData.value = { ...addTmpUserData.value, gender_index: 1 }
		}
		if (relationship === 'woman') {
			addTmpUserData.value = { ...addTmpUserData.value, gender_index: 2 }
		}
	}

	function handleUpdateSearchId(value) {
		const safeValue = String(value || '').trim()
		searchId.value = safeValue
		// 搜索输入清空时同步清空搜索结果（弹窗每次打开会触发）
		if (!safeValue) {
			searchResults.value = []
		}
	}

	function handleUpdateTmpUsername(value) {
		addTmpUserData.value = { ...addTmpUserData.value, username: String(value || '').trim() }
	}

	function handleUpdateTmpGender(value) {
		addTmpUserData.value = { ...addTmpUserData.value, gender_index: Number(value || 1) }
	}

	function handleUpdateTmpBirthday(value) {
		addTmpUserData.value = { ...addTmpUserData.value, birthday: String(value || '').trim() }
	}

	/**
	 * 搜索用户（缓存优先）
	 * 1. 先在本地 userCache 中搜索
	 * 2. 缓存未命中时调用后端 /get_userinfo 查询
	 */
	async function handlePerformSearch() {
		searchResults.value = []
		const keyword = String(searchId.value || '').trim()
		if (!keyword) {
			uni.showToast({ title: '请输入 UID 或手机号', icon: 'none' })
			return
		}
		const cachedList = searchCachedUsers(keyword, { includeMode: 'all', excludeUids: [currentSelectCard.value?.uid] })
		if (cachedList.length) {
			searchResults.value = cachedList.slice(0, 8)
			return
		}
		const isPhone = /^1[0-9]{10}$/.test(keyword)
		const selectType = isPhone ? 'phone' : 'uid'
		const userinfo = await getUserinfoBySelect(selectType, keyword, true)
		if (!userinfo?.uid || String(userinfo.uid) === String(currentSelectCard.value?.uid || '')) {
			uni.showToast({ title: '没有找到可添加的成员', icon: 'none' })
			return
		}
		searchResults.value = [userinfo]
	}

	/**
	 * 确认添加正式用户
	 */
	function handleConfirmFormalUserAdd(uid) {
		const fromUid = String(currentSelectCard.value?.uid || '').trim()
		if (!fromUid || !uid) {
			return
		}
		submitAddFamilyMemberAndAutoApprove({
			send_uid: fromUid,
			from_uid: fromUid,
			target_uid: String(uid || '').trim(),
			add_user_status: 'created',
			add_user_uid: String(uid || '').trim(),
			family_type: String(addFamilyContext.value?.familyType || '').trim(),
			from_family_type: String(addFamilyContext.value?.familyType || '').trim(),
			add_role: String(addFamilyContext.value?.relationship || '').trim(),
			relationship: String(addFamilyContext.value?.relationship || '').trim(),
			family_id: String(addFamilyContext.value?.familyId || '').trim(),
		})
	}

	/**
	 * 确认添加临时用户
	 */
	function handleConfirmTmpUserAdd() {
		if (!addTmpUserData.value.username || !addTmpUserData.value.birthday) {
			uni.showToast({ title: '请完善临时成员信息', icon: 'none' })
			return
		}
		const fromUid = String(currentSelectCard.value?.uid || '').trim()
		if (!fromUid) {
			return
		}
		const relationship = String(addFamilyContext.value?.relationship || '').trim()
		submitAddFamilyMemberAndAutoApprove({
			send_uid: fromUid,
			from_uid: fromUid,
			target_uid: `tmp:${Date.now()}`,
			add_user_status: 'tmp',
			family_type: String(addFamilyContext.value?.familyType || '').trim(),
			from_family_type: String(addFamilyContext.value?.familyType || '').trim(),
			add_role: relationship,
			relationship,
			family_id: String(addFamilyContext.value?.familyId || '').trim(),
			tmp_user_data: {
				username: String(addTmpUserData.value.username || '').trim(),
				gender_index: relationship === 'man' ? 1 : relationship === 'woman' ? 2 : Number(addTmpUserData.value.gender_index || 1),
				birthday: String(addTmpUserData.value.birthday || '').trim(),
			},
		})
	}

	/**
	 * 提交添加家庭成员申请并自动同意审批
	 * 1. 调用 send_add_family_member 创建消息
	 * 2. 自动调用 message_action 同意审批
	 * 3. 刷新相关用户缓存
	 * 4. 广播 family-tree-refresh 事件
	 *
	 * 提示策略（统一改为 toast，不再弹 showModal）：
	 * - send_add_family_member 返回 400（如关系校验失败）：toast 提示后端 message
	 * - message_action 返回 400 且 message === '当前没有可处理的审批组'：
	 *   说明当前用户不是审批人（需对方同意），toast "已发送邀请消息，等待对方同意，可去消息中心查看进度"
	 *   并关闭菜单与添加成员弹窗
	 * - message_action 返回其他 400/500：toast 提示后端 message
	 * - message_action 返回 200 但 execute_success === false（apply 阶段报错）：
	 *   toast 提示 execute_message
	 * - 全部成功：toast "自动同意成功，可以去族谱页面展开关系查看"
	 */
	async function submitAddFamilyMemberAndAutoApprove(payload = {}) {
		const response = await requestSendAddFamilyMember(payload, { showErrorToast: false })
		if (response.code !== 200) {
			// 取消 400 弹窗，统一改为 toast 提示后端 message
			uni.showToast({ title: response.message || '发送添加申请失败', icon: 'none' })
			return
		}
		const messageId = String(response.data?.message_id || response.message_id || '').trim()
		if (!messageId) {
			uni.showToast({ title: '添加申请已发送，但缺少消息编号', icon: 'none' })
			return
		}
		const actionResponse = await requestMessageAction({
			message_id: messageId,
			action: 'approved',
			comment: '',
		}, { showErrorToast: false })
		if (actionResponse.code !== 200) {
			// 取消 400 弹窗
			const actionMessage = String(actionResponse.message || '').trim()
			// 特殊场景：当前用户不是审批人（需对方同意），邀请消息已发送，等待对方审批
			if (actionMessage === '当前没有可处理的审批组') {
				uni.showToast({
					title: '已发送邀请消息，等待对方同意，可去消息中心查看进度',
					icon: 'none',
				})
				uni.$emit('sendMessageAddList')
				closeCardMenu()
				if (familyAddPopupVisible) {
					familyAddPopupVisible.value = false
				}
				if (familyEditPopupVisible) {
					familyEditPopupVisible.value = false
				}
				return
			}
			uni.showToast({ title: actionMessage || '自动同意添加申请失败', icon: 'none' })
			return
		}
		// code===200 但审批全通过后 apply 阶段仍可能报错（如父家庭唯一性冲突、二次校验失败），
		// 这里需要以 execute_success / execute_message 给用户明确提示。
		const actionData = actionResponse.data || {}
		if (actionData.execute_success === false) {
			// 取消弹窗，改为 toast 提示 execute_message
			const errorMessage = String(actionData.execute_message || '审批已记录，但写入家庭关系失败').trim()
			uni.showToast({ title: errorMessage, icon: 'none' })
			return
		}
		const fromUid = String(payload.from_uid || '').trim()
		const targetUid = String(payload.add_user_uid || payload.target_uid || '').trim()
		if (fromUid) {
			await getUserinfo(fromUid, true)
		}
		if (targetUid && !targetUid.startsWith('tmp:')) {
			await getUserinfo(targetUid, true)
		}
		emitFamilyTreeRefresh(actionResponse.data?.frontend_action || {})
		uni.$emit('sendMessageAddList')
		uni.showToast({ title: '自动同意成功，可以去族谱页面展开关系查看', icon: 'none' })
		closeCardMenu()
		if (familyAddPopupVisible) {
			familyAddPopupVisible.value = false
		}
		if (familyEditPopupVisible) {
			familyEditPopupVisible.value = false
		}
	}

	/**
	 * 删除家庭成员（弹窗确认后执行）
	 */
	function handleDeleteFamilyMemberRequest(context = {}) {
		const fromUid = String(currentSelectCard.value?.uid || '').trim()
		const deleteUid = String(context?.uid || '').trim()
		if (!fromUid || !deleteUid) {
			return
		}
		uni.showModal({
			title: '删除家庭成员',
			content: '是否发送删除该家庭成员的申请？',
			confirmText: '确定',
			cancelText: '取消',
			success: async res => {
				if (!res.confirm) return
				const response = await requestSendDeleteFamilyMember({
					send_uid: fromUid,
					from_uid: fromUid,
					del_user_uid: deleteUid,
					delete_uid: deleteUid,
					family_type: String(context?.familyType || '').trim(),
					relationship: String(context?.relationship || '').trim(),
					family_id: String(context?.familyId || '').trim(),
				})
				if (response.code !== 200) return
				const messageId = String(response.data?.message_id || response.message_id || '').trim()
				if (!messageId) {
					uni.showToast({ title: '删除申请已发送，但缺少消息编号', icon: 'none' })
					return
				}
				const actionResponse = await requestMessageAction({
					message_id: messageId,
					action: 'approved',
					comment: '',
				}, { showErrorToast: false })
				if (actionResponse.code !== 200) {
					uni.showModal({
						title: '自动同意失败',
						content: actionResponse.message || '自动同意删除申请失败，请稍后重试',
						showCancel: false,
						confirmText: '我知道了'
					})
					return
				}
				const actionData = actionResponse.data || {}
				if (actionData.execute_success === false) {
					const errorMessage = String(actionData.execute_message || '审批已记录，但删除家庭关系失败，请稍后重试').trim()
					uni.showModal({
						title: '自动同意失败',
						content: errorMessage,
						showCancel: false,
						confirmText: '我知道了'
					})
					return
				}
				await getUserinfo(fromUid, true)
				await getUserinfo(deleteUid, true)
				emitFamilyTreeRefresh(actionResponse.data?.frontend_action || {})
				uni.$emit('sendMessageAddList')
				uni.showToast({ title: '已自动同意删除申请', icon: 'success' })
				closeCardMenu()
			}
		})
	}

	/**
	 * 预热家庭数据中的所有用户资料
	 */
	async function warmFamilyUsers(familyData = {}) {
		const uidSet = new Set()
		const appendUid = uid => {
			const safeUid = String(uid || '').trim()
			if (safeUid) uidSet.add(safeUid)
		}
		const parentUidList = Array.isArray(familyData?.parent_uids_list) ? familyData.parent_uids_list : []
		appendUid(parentUidList[0] || familyData?.man_uid || familyData?.man?.uid || familyData?.man)
		appendUid(parentUidList[1] || familyData?.woman_uid || familyData?.woman?.uid || familyData?.woman)
		if (Array.isArray(familyData?.child_uids_list)) {
			familyData.child_uids_list.forEach(appendUid)
		} else if (Array.isArray(familyData?.child_uids)) {
			familyData.child_uids.forEach(appendUid)
		} else if (Array.isArray(familyData?.childs)) {
			familyData.childs.forEach(item => appendUid(item?.uid || item))
		} else if (Array.isArray(familyData?.child)) {
			familyData.child.forEach(appendUid)
		}
		await Promise.all(Array.from(uidSet).map(uid => getUserinfo(uid)))
	}

	/**
	 * 加载家庭快照（父家庭+所有子家庭）
	 * 用于"修改关系"菜单展示
	 */
	async function loadFamilySnapshot() {
		const safeUid = String(currentSelectCard.value?.uid || '').trim()
		if (!safeUid) return
		familySnapshotLoading.value = true
		const response = await requestGetAllFamilyData({ select_uid: safeUid })
		familySnapshotLoading.value = false
		if (response.code !== 200) return
		parentFamilyData.value = response.data?.parent_family_data || {}
		childFamilyData.value = Array.isArray(response.data?.child_family_data) ? response.data.child_family_data : []
		await Promise.all([
			warmFamilyUsers(parentFamilyData.value),
			...childFamilyData.value.map(item => warmFamilyUsers(item)),
		])
	}

	/**
	 * 邀请替换临时用户
	 * 获取邀请码和二维码
	 */
	async function handleInviteReplaceUser() {
		const targetUid = String(currentSelectCard.value?.uid || '').trim()
		if (!targetUid) {
			return
		}
		const confirmRes = await new Promise(resolve => {
			uni.showModal({
				title: '邀请替换',
				content: '确认生成或查看该临时成员的邀请码和二维码吗？',
				confirmText: '确认',
				cancelText: '取消',
				success: resolve,
				fail: () => resolve({ confirm: false })
			})
		})
		if (!confirmRes.confirm) {
			return
		}
		const response = await requestGetTmpUserReplaceInviteInfo({ tmp_uid: targetUid })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '获取替换邀请失败', icon: 'none' })
			return
		}
		replaceInviteData.value = {
			invite_code: String(response.data?.record_id || '').trim(),  // 用 record_id 作为邀请标识
			qr_code_base64: String(response.data?.qr_code_base64 || '').trim(),
			h5_qrcode_base64: String(response.data?.h5_qrcode_base64 || '').trim(),
			h5_share_url: String(response.data?.h5_share_url || '').trim(),
			target_uid: String(response.data?.tmp_uid || targetUid).trim(),
			record_id: String(response.data?.record_id || '').trim(),
			scene: String(response.data?.scene || '').trim(),
		}
		replaceInvitePopupVisible.value = true
	}

	function copyReplaceInviteCode() {
		const inviteCode = String(replaceInviteData.value?.invite_code || '').trim()
		if (!inviteCode) {
			uni.showToast({ title: '邀请码不存在', icon: 'none' })
			return
		}
		uni.setClipboardData({
			data: inviteCode,
			success: () => {
				uni.showToast({ title: '邀请码已复制', icon: 'success' })
			},
			fail: () => {
				uni.showToast({ title: '复制失败', icon: 'none' })
			}
		})
	}

	return {
		handleSwitchAddUserType,
		handleUpdateSearchId,
		handleUpdateTmpUsername,
		handleUpdateTmpGender,
		handleUpdateTmpBirthday,
		handlePerformSearch,
		handleConfirmFormalUserAdd,
		handleConfirmTmpUserAdd,
		handleDeleteFamilyMemberRequest,
		loadFamilySnapshot,
		handleInviteReplaceUser,
		copyReplaceInviteCode,
	}
}
