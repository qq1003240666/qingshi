<template>
	<view class="orgtree-page" :style="isStarryMode ? 'background:#050810' : ''">
		<h5-back-btn />
		<FamilyCanvasBoard
			:canvas-container-style="canvasContainerStyle"
			:starry-bg-src="isStarryMode ? starryBgSrc : ''"
			:line-color="canvasLineColor"
			:card-style-config="cardStyleConfig"
			:card-list="cardList"
			:line-list="lineList"
			:canvas-width="canvasWidth"
			:canvas-height="canvasHeight"
			:scale="scale"
			:offset-x="offsetX"
			:offset-y="offsetY"
			:get-userinfo="getCanvasUserinfo"
			:dragging-cards="draggingCards"
			:active-uid="cardMenuVisible ? String(currentCard.uid || '') : ''"
			:focus-uid="String(rootUid || '')"
			:on-pointer-start="onPointerStart"
			:on-pointer-move="onPointerMove"
			:on-pointer-end="onPointerEnd"
			:on-card-press-start="handleCardPressStart"
			:on-card-press-move="handleCardPressMove"
			:on-card-press-end="handleCardPressEnd"
		/>

		<FamilyCanvasControls
			@zoom-out="handleMagnifierTap('small')"
			@center="handleCenterCanvas"
			@zoom-in="handleMagnifierTap('big')"
		/>

		<view class="style-switch-btn" @click="styleSwitcherVisible = true">
			<uni-icons type="color-filled" size="22" color="#7b5636"></uni-icons>
		</view>

		<!-- 组织分享按钮：右上角控件区，点击生成分享二维码 -->
		<view class="org-share-btn" @click="openOrgShareQrcode">
			<uni-icons type="redo" size="22" color="#7b5636"></uni-icons>
		</view>

		<!-- 组织分享二维码弹窗 -->
		<view v-if="orgShareVisible" class="org-share-mask" @click="closeOrgShareQrcode">
			<view class="org-share-dialog" @click.stop>
				<view class="org-share-title">分享组织</view>
				<view class="org-share-desc">{{ orgName }} · 扫码进入组织页面</view>
				<view class="org-share-body">
					<view v-if="orgShareLoading" class="org-share-loading vus-text-center">二维码生成中...</view>
					<view v-else-if="orgShareQrcode && orgShareH5Qrcode" class="org-share-codes">
						<view class="org-share-code-item">
							<text class="org-share-code-title">小程序码</text>
							<image class="org-share-qrcode" :src="orgShareQrcode" mode="aspectFit" />
							<text class="org-share-code-desc">扫码进入小程序组织页面</text>
						</view>
						<view class="org-share-code-item">
							<text class="org-share-code-title">H5 网页二维码</text>
							<image class="org-share-qrcode" :src="orgShareH5Qrcode" mode="aspectFit" />
							<text class="org-share-code-desc">扫码进入 H5 组织页面</text>
						</view>
					</view>
					<view v-else class="org-share-loading error vus-text-center">{{ orgShareError || '二维码生成失败，请重新生成' }}</view>
				</view>
				<view class="org-share-tip">仅当组织开启「所有人可搜索」时，其他用户扫码可直接进入</view>
				<view v-if="!orgShareLoading && (!orgShareQrcode || !orgShareH5Qrcode)" class="org-share-retry" @click="openOrgShareQrcode">重新生成</view>
				<view class="org-share-close" @click="closeOrgShareQrcode">关闭</view>
			</view>
		</view>

		<!-- 组织悬浮入口：固定在屏幕左上，点击打开组织详情 -->
		<view class="org-float-entry" @click="openOrgInfo">
			<image class="org-float-avatar" :src="orgAvatar" mode="aspectFill"></image>
			<text class="org-float-name">{{ orgName }}</text>
		</view>

		<!-- 卡片右侧菜单（仿 familytree 右侧抽屉） -->
		<OrgRightMenu
			:visible="cardMenuVisible"
			:card-info="currentCard"
			:userinfo="currentCardUserinfo"
			:can-edit-relation="canEditRelation"
			@close="closeCardMenu"
			@toggle-parent="handleExpandParent"
			@toggle-child="handleExpandChild"
			@view-userinfo="handleViewUserinfo"
			@view-career="handleViewCareer"
			@open-ai-avatar="handleOpenAiAvatar"
			@edit-relation="handleEditRelation"
			@open-privacy-popup="handleOpenPrivacyPopup"
			@open-member-tag-manager="handleOpenMemberTagManager"
		/>

		<!-- 组织隐私设置弹窗（个人信息/生涯 访客与成员两维度 + 生涯跳转方式，对齐族谱隐私设置） -->
		<OrgPrivacyPopup
			:visible="privacyPopupVisible"
			:loading="privacySettingLoading"
			:privacy-setting="privacySettingState"
			:share-title="privacySettingState.share_title"
			@close="privacyPopupVisible = false"
			@submit-scope="handleSubmitPrivacyScope"
			@submit-share-mode="handleSubmitShareMode"
			@open-share-picker="openCareerSharePopup"
		/>

		<!-- 设置成员标签弹窗（仅组织管理员可打开，只针对当前点开右侧菜单的成员） -->
		<OrgMemberTagManager
			:visible="tagManagerVisible"
			:org-id="orgId"
			:member="tagManagerMember"
			:tag-options="orgProfile.tag_options || []"
			@update:visible="(v) => (tagManagerVisible = v)"
			@saved="handleMemberTagsSaved"
		/>

		<!-- 生涯分享选择弹窗（复用族谱组件，指定分享模式下选择具体分享） -->
		<CareerSharePopup
			:visible="careerSharePopupVisible"
			:tab="careerSharePopupTab"
			:loading="careerShareListLoading"
			:share-list="careerShareList"
			@close="closeCareerSharePopup"
			@update:tab="(v) => (careerSharePopupTab = v)"
			@preview="previewCareerShare"
			@select="selectCareerShare"
			@edit="editCareerShare"
			@create="goToCareerShareCreate"
		/>

		<!-- AI分身入口选择器（复用全局组件，entry=orgtree 带 org_id） -->
		<AvatarEntryPicker
			:visible="avatarEntryPickerVisible"
			entry="orgtree"
			:target-uid="avatarEntryTargetUid"
			:org-id="orgId"
			@close="avatarEntryPickerVisible = false"
			@select="onSelectAvatarEntry"
		/>

		<!-- AI分身对话弹窗（与 list.vue 复用同一组件） -->
		<AiAvatarFloatingAssistant
			:visible="aiChatVisible"
			:avatar-id="aiChatAvatarId"
			:target-uid="aiChatTargetUid"
			@update:visible="aiChatVisible = $event"
			@close="aiChatVisible = false"
		/>

		<OrgInfoDialog
			:visible="orgInfoVisible"
			:org-id="orgId"
			@update:visible="(v) => (orgInfoVisible = v)"
			@refresh="handleOrgInfoRefresh"
			@deleted="handleOrgDeleted"
			@edit="handleOrgEdit"
		/>

		<!-- 编辑组织信息弹窗（与新建组织共用 OrgFormDialog） -->
		<OrgFormDialog
			:visible="orgEditVisible"
			mode="edit"
			:org-id="orgId"
			@update:visible="(v) => (orgEditVisible = v)"
			@success="handleOrgEdited"
		/>

		<!-- 修改关系弹窗（仿 familytree 修改关系，上级只有一个） -->
		<OrgEditRelationPopup
			:visible="editRelationVisible"
			:org-id="orgId"
			:current-uid="String(currentCard.uid || '')"
			:userinfo="currentCardUserinfo"
			:can-manage="canEditRelation"
			@update:visible="(v) => (editRelationVisible = v)"
			@add-member="handleAddMember"
			@delete-member="handleDeleteMemberRequest"
		/>

		<!-- 添加成员弹窗（扫码占位 / 搜索添加 / 虚拟用户） -->
		<OrgAddMemberPopup
			:visible="orgAddMemberVisible"
			:add-context="orgAddContext"
			:search-id="orgSearchId"
			:search-results="orgSearchResults"
			:tmp-user-data="orgTmpUserData"
			@update:visible="(v) => (orgAddMemberVisible = v)"
			@update-search-id="handleUpdateOrgSearchId"
			@perform-search="handlePerformOrgSearch"
			@confirm-formal-user-add="handleConfirmOrgFormalUserAdd"
			@update-tmp-username="handleUpdateOrgTmpUsername"
			@update-tmp-gender="handleUpdateOrgTmpGender"
			@update-tmp-birthday="handleUpdateOrgTmpBirthday"
			@confirm-tmp-user-add="handleConfirmOrgTmpUserAdd"
		/>

		<TreeStyleSwitcher
			:visible="styleSwitcherVisible"
			:canvas-presets="canvasStylePresets"
			:card-presets="cardStylePresets"
			:canvas-id="canvasStyleId"
			:card-id="cardStyleId"
			@update:visible="(v) => (styleSwitcherVisible = v)"
			@select-canvas="handleSelectCanvas"
			@select-card="handleSelectCard"
		/>

		<AiFloatingAssistant ref="aiFabRef" />
	</view>
</template>

<script setup>
	import { computed, ref, watch } from 'vue'
	import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
	import { logInfo, logRequestError } from '@/utils/logger'
	import { httpRequest } from '@/utils/request'
	import { getCachedUser, getUserinfo, searchCachedUsers, getUserinfoBySelect } from '@/utils/userCache'
	import FamilyCanvasBoard from '@/pages/familytree/components/canvas/FamilyCanvasBoard.vue'
	import FamilyCanvasControls from '@/pages/familytree/components/canvas/FamilyCanvasControls.vue'
	import TreeStyleSwitcher from '@/components/tree-style-switcher/tree-style-switcher.vue'
	import AiAvatarFloatingAssistant from '@/components/AiAvatarFloatingAssistant/AiAvatarFloatingAssistant.vue'
	import { useCanvasViewport } from '@/composables/useCanvasViewport'
	import { useFamilyInteraction } from '@/pages/familytree/composables/useFamilyInteraction'
	import { useLineStyles, DEFAULT_CANVAS_STYLE_ID, STARRY_STYLE_ID, generateStarryBgImage } from '@/pages/familytree/styles/lineStyles'
	import { useCardStyles, DEFAULT_CARD_STYLE_ID } from '@/pages/familytree/styles/cardStyles'
	import { TREE_CANVAS_SIZE, TREE_CARD_SIZE, TREE_SCALE_LIMIT, CANVAS_STYLE_PRESETS, CARD_STYLE_PRESETS } from '@/pages/familytree/constants'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'
	import OrgInfoDialog from './components/OrgInfoDialog.vue'
	import OrgFormDialog from '../components/OrgFormDialog.vue'
	import OrgRightMenu from './components/OrgRightMenu.vue'
	import OrgEditRelationPopup from './components/OrgEditRelationPopup.vue'
	import OrgAddMemberPopup from './components/OrgAddMemberPopup.vue'
	import OrgPrivacyPopup from './components/OrgPrivacyPopup.vue'
	import OrgMemberTagManager from '../components/OrgMemberTagManager.vue'
	import CareerSharePopup from '@/pages/familytree/components/popup/CareerSharePopup.vue'
	import { getOrgInfo, getCachedOrgInfo } from '@/utils/orgCache'
	import {
		requestGetOrgLayerData,
		requestSendDeleteOrgRelationMember,
		requestGetOrgMemberPrivacySetting,
		requestEditOrgMemberPrivacySetting,
		requestSendAddOrgMember,
		requestMessageAction,
	} from '@/utils/organization/orgtreeApi'

	const defaultAvatar = '/static/navigationbar/profile.png'
	// 画布缓存 key（按组织 ID 独立存储：卡片列表 / 连线列表 / 视口与样式状态）
	const ORG_TREE_STATE_KEY = 'org-tree-page-state'
	const ORG_TREE_CARD_KEY = 'org-tree-card-list'
	const ORG_TREE_LINE_KEY = 'org-tree-line-list'

	const orgId = ref('')
	// 组织分享二维码弹窗状态
	const orgShareVisible = ref(false)
	const orgShareQrcode = ref('')
	const orgShareH5Qrcode = ref('')
	const orgShareH5ShareUrl = ref('')
	const orgShareLoading = ref(false)
	const orgShareError = ref('')
	const rootUid = ref('')
	const orgProfile = ref({})
	const cardList = ref([])
	const lineList = ref([])
	const canvasWidth = ref(TREE_CANVAS_SIZE.width)
	const canvasHeight = ref(TREE_CANVAS_SIZE.height)
	const windowWidth = ref(0)
	const windowHeight = ref(0)
	const offsetX = ref(0)
	const offsetY = ref(0)
	const scale = ref(1)
	const currentCard = ref({})
	const cardMenuVisible = ref(false)
	const aiFabRef = ref(null)
	const orgInfoVisible = ref(false)
	const orgEditVisible = ref(false)
	const editRelationVisible = ref(false)
	const tagManagerVisible = ref(false)
	// 当前点开右侧菜单的成员（设置成员标签弹窗只作用于该成员）
	const tagManagerMember = ref({})
	const styleSwitcherVisible = ref(false)
	const canvasStyleId = ref(DEFAULT_CANVAS_STYLE_ID)
	const cardStyleId = ref(DEFAULT_CARD_STYLE_ID)
	const starryBgSrc = ref('')

	// ── 成员隐私设置与生涯可见性（仿 familytree useFamilyPrivacy） ──────────
	const privacySettingLoading = ref(false)
	// 隐私设置读取失败时的响应码（400 = 仅本人/该成员的替身管理员可读）
	const privacySettingLoadCode = ref(0)
	const privacyPopupVisible = ref(false)
	// 当前选中卡片成员的组织隐私设置（org_uid_collation_layer.privacy_setting）
	// share_title 仅前端展示用（从分享列表按 share_id 解析），不入库
	const privacySettingState = ref({
		guest_show_userinfo: true,
		member_show_userinfo: true,
		guest_show_career: true,
		member_show_career: true,
		default_career: true,
		passwd: '',
		share_id: '',
		share_title: '',
	})
	// 生涯分享选择弹窗（复用族谱 CareerSharePopup）
	const careerShareList = ref([])
	const careerShareListLoading = ref(false)
	const careerSharePopupVisible = ref(false)
	const careerSharePopupTab = ref(0)

	// ── AI 分身入口（组织树菜单触发，复用全局 AvatarEntryPicker） ──────────
	const avatarEntryPickerVisible = ref(false)
	const avatarEntryTargetUid = ref('')
	// AI 分身对话弹窗（复用全局 AiAvatarFloatingAssistant，与 list.vue 一致）
	const aiChatVisible = ref(false)
	const aiChatAvatarId = ref('')
	const aiChatTargetUid = ref('')

	// ── 画布/卡片样式（与 familytree 同一套预设） ──────────────────────────
	const { isStarryMode, canvasContainerStyle, canvasLineColor, setCanvasStyle: setCanvasStyleBase } = useLineStyles({
		canvasStyleId,
		canvasWidth,
		canvasHeight,
	})
	const { cardStyleConfig, setCardStyle: setCardStyleBase } = useCardStyles({ cardStyleId })

	// ── 视口（拖动画布 / 双指缩放 / 放大缩小居中） ─────────────────────────
	const {
		onPointerStart,
		onPointerMove,
		onPointerEnd,
		handleMagnifierTap,
		handlerestoreCenter,
	} = useCanvasViewport({
		windowWidth,
		windowHeight,
		canvasWidth,
		canvasHeight,
		offsetX,
		offsetY,
		scale,
		maxScale: TREE_SCALE_LIMIT.max,
		minScale: TREE_SCALE_LIMIT.min,
		padding: 5,
		onViewportChangeEnd: savePageState,
		onViewportScaleChange: savePageState,
	})

	// ── 卡片交互（单击开菜单 / 长按拖拽） ──────────────────────────────────
	const {
		draggingCards,
		handleCardPressStart,
		handleCardPressMove,
		handleCardPressEnd,
	} = useFamilyInteraction({
		cardList,
		scale,
		openCardMenu,
		saveCanvasData,
	})

	// ── 计算属性 ────────────────────────────────────────────────────────────
	const stateStorageKey = computed(() => `${ORG_TREE_STATE_KEY}:${orgId.value || 'anonymous'}`)
	const cardStorageKey = computed(() => `${ORG_TREE_CARD_KEY}:${orgId.value || 'anonymous'}`)
	const lineStorageKey = computed(() => `${ORG_TREE_LINE_KEY}:${orgId.value || 'anonymous'}`)
	const canEditRelation = computed(() => !!orgProfile.value.is_manager || !!orgProfile.value.manage)
	const orgAvatar = computed(() => String(orgProfile.value.avatar || '').trim() || defaultAvatar)
	const orgName = computed(() => String(orgProfile.value.org_name || '').trim() || '未命名组织')
	// 右侧菜单头部用户信息（与画布卡片渲染同一数据源）
	const currentCardUserinfo = computed(() => getCanvasUserinfo(currentCard.value?.uid))

	const canvasStylePresets = CANVAS_STYLE_PRESETS
	const cardStylePresets = CARD_STYLE_PRESETS

	// ── 基础工具 ────────────────────────────────────────────────────────────
	function normalizeTreeNodeList(value) {
		return Array.isArray(value) ? value : []
	}

	function getCardByUid(uid) {
		const safeUid = String(uid || '').trim()
		if (!safeUid) {
			return null
		}
		return (cardList.value || []).find(item => String(item?.uid || '').trim() === safeUid) || null
	}

	function updateCard(uid, patch = {}) {
		const safeUid = String(uid || '').trim()
		if (!safeUid) {
			return
		}
		cardList.value = (cardList.value || []).map(item => {
			if (String(item?.uid || '').trim() !== safeUid) {
				return item
			}
			return { ...item, ...patch }
		})
	}

	function mergeCardList(currentCardList = [], nextCards = []) {
		const cardMap = new Map((Array.isArray(currentCardList) ? currentCardList : []).map(item => [String(item?.uid || '').trim(), item]))
		;(Array.isArray(nextCards) ? nextCards : []).forEach(cardItem => {
			const safeUid = String(cardItem?.uid || '').trim()
			if (!safeUid || cardMap.has(safeUid)) {
				return
			}
			cardMap.set(safeUid, cardItem)
		})
		return Array.from(cardMap.values()).filter(item => String(item?.uid || '').trim())
	}

	function mergeLineList(currentLineList = [], nextLineList = [], branchDirection = 'root', sourceUid = '') {
		const safeSourceUid = String(sourceUid || '').trim()
		const safeDirection = String(branchDirection || 'root').trim() || 'root'
		const filteredList = (Array.isArray(currentLineList) ? [...currentLineList] : []).filter(item => {
			const sameSource = Boolean(safeSourceUid) && String(item?.source_node_id || '').trim() === safeSourceUid
			const sameDirection = String(item?.branch_direction || 'root').trim() === safeDirection
			return !(sameSource && sameDirection)
		})
		;(Array.isArray(nextLineList) ? nextLineList : []).forEach(lineItem => {
			if (!String(lineItem?.from_uid || '').trim()) {
				return
			}
			filteredList.push({ ...lineItem, branch_direction: safeDirection, source_node_id: safeSourceUid })
		})
		return filteredList
	}

	// ── 卡片/连线构建（节点 uid 即成员 uid，见后端 build_org_user_node_response） ──
	function buildNodeCard(node = {}, x = 0, y = 0, extra = {}) {
		const uid = String(node?.node_id || node?.member_uid || node?.uid || '').trim()
		if (!uid) {
			return null
		}
		return {
			uid,
			x: Math.round(Number(x || 0)),
			y: Math.round(Number(y || 0)),
			nickname: String(node?.nickname || '').trim(),
			avatar: String(node?.avatar || '').trim(),
			role: String(node?.role || node?.tag || '').trim(),
			appellation: String(node?.appellation || node?.member_role_title || '').trim(),
			// 卡片右下角显示身份标签（role），代替血缘模式的称谓
			relationship: String(node?.role || node?.tag || '').trim(),
			can_manage_member: Boolean(node?.can_manage_member),
			has_parent_branch: Boolean(node?.has_parent_branch),
			has_child_branch: Boolean(node?.has_child_branch),
			children_count: Number(node?.children_count || 0),
			isZoomed: false,
			parentExpandState: false,
			childExpandState: false,
			parentCardExpandUidList: [],
			childCardExpandUidList: [],
			allChildCardExpandUidList: [],
			// 展开方向（与族谱一致）：root=根卡片可双向展开；parent=由父向展开生成，只能继续子向；child=反之
			lastExpandDirection: 'root',
			root: false,
			...extra,
		}
	}

	function buildCardBox(cardItem, paddingX, paddingY) {
		return {
			left: Number(cardItem?.x || 0) - paddingX,
			right: Number(cardItem?.x || 0) + TREE_CARD_SIZE.width + paddingX,
			top: Number(cardItem?.y || 0) - paddingY,
			bottom: Number(cardItem?.y || 0) + TREE_CARD_SIZE.height + paddingY,
		}
	}

	function isBoxOverlap(boxA, boxB) {
		return boxA.left < boxB.right && boxA.right > boxB.left && boxA.top < boxB.bottom && boxA.bottom > boxB.top
	}

	function resolveExpandedCardLayout(nextCards = []) {
		const safeNextCards = (Array.isArray(nextCards) ? nextCards : []).filter(item => item && String(item.uid || '').trim())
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
			const shiftedBoxes = shiftedCards.map(item => buildCardBox(item, collisionPaddingX, collisionPaddingY))
			return shiftedBoxes.some(box => fixedCardBoxList.some(fixedBox => isBoxOverlap(box, fixedBox)))
		}
		const buildShiftedCards = shiftX => safeNextCards.map(item => ({ ...item, x: Number(item.x || 0) + shiftX }))

		const candidateShiftList = [0]
		for (let stepIndex = 1; stepIndex <= 80; stepIndex += 1) {
			const positiveShift = stepIndex * shiftStep
			const negativeShift = -stepIndex * shiftStep
			if (positiveShift <= maxShift) {
				candidateShiftList.push(positiveShift)
			}
			if (negativeShift >= minShift) {
				candidateShiftList.push(negativeShift)
			}
			if (positiveShift > maxShift && negativeShift < minShift) {
				break
			}
		}

		for (const shiftX of candidateShiftList) {
			const shiftedCards = buildShiftedCards(shiftX)
			if (!hasCollision(shiftedCards)) {
				return shiftedCards
			}
		}
		return buildShiftedCards(candidateShiftList[candidateShiftList.length - 1] || 0)
	}

	// 展开父级卡片构建（对齐族谱 buildParentFamilyCards：org 把 man 位换成唯一上级、无 woman 位，childs=父层同级成员）
	function buildParentBranchCards(selectedCard = {}, parentMember = null, siblingList = []) {
		const anchorUid = String(selectedCard.uid || '').trim()
		const nextCards = []
		const parentY = Number(selectedCard.y || 0) - TREE_CARD_SIZE.levelGap
		const baseCenterX = Number(selectedCard.x || 0) + TREE_CARD_SIZE.width / 2
		// 上级放锚点上方一行左侧（对应族谱 man 位）
		const parentUid = String(parentMember?.node_id || parentMember?.member_uid || parentMember?.uid || '').trim()
		if (parentUid) {
			nextCards.push(buildNodeCard(
				parentMember,
				Math.round(baseCenterX - TREE_CARD_SIZE.width - TREE_CARD_SIZE.horizontalGap / 2),
				parentY,
				{ lastExpandDirection: 'child' },
			))
		}
		// 同级（对应族谱兄弟姐妹）放锚点同一行居中排列，过滤锚点自己
		const siblingNodeList = (Array.isArray(siblingList) ? siblingList : []).filter(item => {
			const uid = String(item?.node_id || item?.member_uid || item?.uid || '').trim()
			return uid && uid !== anchorUid
		})
		const totalWidth = siblingNodeList.length ? siblingNodeList.length * TREE_CARD_SIZE.width + Math.max(siblingNodeList.length - 1, 0) * TREE_CARD_SIZE.horizontalGap : 0
		const startX = Math.round(baseCenterX - totalWidth / 2)
		siblingNodeList.forEach((node, index) => {
			nextCards.push(buildNodeCard(
				node,
				startX + index * (TREE_CARD_SIZE.width + TREE_CARD_SIZE.horizontalGap),
				Number(selectedCard.y || 0),
				{ lastExpandDirection: 'parent' },
			))
		})
		return resolveExpandedCardLayout(nextCards.filter(Boolean))
	}

	// 展开父级连线（对齐族谱 buildParentFamilyLine：org 无 woman 位，parent_right_uid 置空；child_uid 含锚点自己）
	function buildParentBranchLineList(selectedCard = {}, parentMember = null, siblingList = []) {
		const anchorUid = String(selectedCard.uid || '').trim()
		const parentUid = String(parentMember?.node_id || parentMember?.member_uid || parentMember?.uid || '').trim()
		const childUidList = (Array.isArray(siblingList) ? siblingList : [])
			.map(item => String(item?.node_id || item?.member_uid || item?.uid || '').trim())
			.filter(Boolean)
		if (!anchorUid || (!parentUid && !childUidList.length)) {
			return []
		}
		return [{
			from_uid: anchorUid,
			family_direction: 'parent',
			parent_left_uid: parentUid,
			parent_right_uid: '',
			child_uid: [anchorUid, ...childUidList],
			branch_direction: 'parent',
			source_node_id: anchorUid,
		}]
	}

	function buildChildBranchCards(selectedCard = {}, childNodeList = []) {
		const visibleChildList = normalizeTreeNodeList(childNodeList).filter(item => !item?.isPlaceholder && String(item?.node_id || item?.member_uid || item?.uid || '').trim())
		if (!visibleChildList.length) {
			return []
		}
		const baseCenterX = Number(selectedCard.x || 0) + TREE_CARD_SIZE.width / 2
		const childY = Number(selectedCard.y || 0) + TREE_CARD_SIZE.levelGap
		const totalWidth = visibleChildList.length * TREE_CARD_SIZE.width + Math.max(visibleChildList.length - 1, 0) * TREE_CARD_SIZE.horizontalGap
		const startX = Math.round(baseCenterX - totalWidth / 2)
		const nextCards = visibleChildList.map((node, index) => buildNodeCard(
			node,
			startX + index * (TREE_CARD_SIZE.width + TREE_CARD_SIZE.horizontalGap),
			childY,
			{ lastExpandDirection: 'parent' },
		)).filter(Boolean)
		return resolveExpandedCardLayout(nextCards)
	}

	function buildChildBranchLineList(selectedCard = {}, childCards = []) {
		const anchorUid = String(selectedCard.uid || '').trim()
		const childUidList = (Array.isArray(childCards) ? childCards : []).map(item => String(item?.uid || '').trim()).filter(Boolean)
		if (!anchorUid || !childUidList.length) {
			return []
		}
		return [{
			from_uid: anchorUid,
			family_direction: 'child',
			// parent_left/right 同置锚点：让 FamilyCanvasBoard 的主干线从锚点卡片中心垂直向下
			parent_left_uid: anchorUid,
			parent_right_uid: anchorUid,
			child_uid: childUidList,
			branch_direction: 'child',
			source_node_id: anchorUid,
		}]
	}

	function collectRemoveUidSet(seedUidList = []) {
		const queue = (Array.isArray(seedUidList) ? seedUidList : []).map(item => String(item || '').trim()).filter(Boolean)
		const removeUidSet = new Set()
		while (queue.length) {
			const currentUid = queue.shift()
			if (!currentUid || currentUid === String(rootUid.value || '').trim() || removeUidSet.has(currentUid)) {
				continue
			}
			removeUidSet.add(currentUid)
			const currentCardItem = getCardByUid(currentUid)
			;(currentCardItem?.allChildCardExpandUidList || []).forEach(childUid => {
				const safeChildUid = String(childUid || '').trim()
				if (safeChildUid && !removeUidSet.has(safeChildUid)) {
					queue.push(safeChildUid)
				}
			})
		}
		return removeUidSet
	}

	// ── 用户信息（画布卡片渲染 + 缓存预热） ────────────────────────────────
	function getCanvasUserinfo(uid) {
		const safeUid = String(uid || '').trim()
		const cardItem = getCardByUid(safeUid)
		const cachedUser = getCachedUser(safeUid) || {}
		return {
			username: String(cardItem?.nickname || cachedUser.nickname || cachedUser.username || '').trim() || safeUid || '成员',
			avatar_display_url: String(cardItem?.avatar || cachedUser.avatar || cachedUser.avatar_url || '').trim(),
			gender_index: Number(cachedUser.gender_index ?? cachedUser.gender ?? 3),
			// 统一取用户缓存的 manage（/get_userinfo 按本人或 manage_uids 计算），不做二次计算
			manage: Boolean(cachedUser?.manage),
		}
	}

	async function warmTreeUserinfoCache(cardItems = []) {
		const uidList = Array.from(new Set((Array.isArray(cardItems) ? cardItems : [])
			.map(item => String(item?.uid || '').trim())
			.filter(Boolean)))
		if (!uidList.length) {
			return
		}
		await Promise.all(uidList.map(uid => getUserinfo(uid).catch(() => ({}))))
	}

	// ── 展开父级 / 子级（仿 familytree：只记本次新增 uid，收起时递归级联删除） ──
	async function expandParentBranch(cardInfo = {}) {
		const anchorUid = String(cardInfo?.uid || '').trim()
		if (!anchorUid) {
			return false
		}
		const existingUidSet = new Set((cardList.value || []).map(item => String(item?.uid || '').trim()).filter(Boolean))
		try {
			const response = await requestGetOrgLayerData({ org_id: orgId.value, select_uid: anchorUid, select_tree_type: 'parent' })
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '展开上级失败', icon: 'none' })
				return false
			}
			// 展开父级：parent=唯一上级（对应族谱 man 位），childs=父层同级成员（对应族谱兄弟姐妹，含锚点自己由构建函数过滤）
			const parentMember = response?.data?.parent || null
			const siblingList = Array.isArray(response?.data?.childs) ? response.data.childs : []
			if (!parentMember && !siblingList.length) {
				uni.showToast({ title: '暂无上级成员', icon: 'none' })
				return false
			}
			const anchorCard = getCardByUid(anchorUid)
			const nextCards = buildParentBranchCards(anchorCard, parentMember, siblingList)
			if (!nextCards.length) {
				uni.showToast({ title: '暂无上级成员', icon: 'none' })
				return false
			}
			const expandedUidList = nextCards.map(item => String(item?.uid || '').trim()).filter(uid => uid && !existingUidSet.has(uid))
			await warmTreeUserinfoCache(nextCards)
			cardList.value = mergeCardList(cardList.value, nextCards)
			lineList.value = mergeLineList(lineList.value, buildParentBranchLineList(anchorCard, parentMember, siblingList), 'parent', anchorUid)
			updateCard(anchorUid, {
				parentExpandState: true,
				parentCardExpandUidList: expandedUidList,
				allChildCardExpandUidList: Array.from(new Set([...(anchorCard?.allChildCardExpandUidList || []), ...expandedUidList])),
			})
			saveCanvasData()
			savePageState()
			return true
		} catch (error) {
			logRequestError('OrgTree', 'expandParentBranch', error)
			uni.showToast({ title: '展开上级失败', icon: 'none' })
			return false
		}
	}

	async function expandChildBranch(cardInfo = {}) {
		const anchorUid = String(cardInfo?.uid || '').trim()
		if (!anchorUid) {
			return false
		}
		const existingUidSet = new Set((cardList.value || []).map(item => String(item?.uid || '').trim()).filter(Boolean))
		try {
			const response = await requestGetOrgLayerData({ org_id: orgId.value, select_uid: anchorUid, select_tree_type: 'child' })
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '展开下级失败', icon: 'none' })
				return false
			}
			// 新接口返回 childs 为下级成员列表
			const childNodeList = Array.isArray(response?.data?.childs) ? response.data.childs : []
			if (!childNodeList.length) {
				uni.showToast({ title: '暂无下级成员', icon: 'none' })
				return false
			}
			const anchorCard = getCardByUid(anchorUid)
			const nextCards = buildChildBranchCards(anchorCard, childNodeList)
			if (!nextCards.length) {
				uni.showToast({ title: '暂无下级成员', icon: 'none' })
				return false
			}
			const expandedUidList = nextCards.map(item => String(item?.uid || '').trim()).filter(uid => uid && !existingUidSet.has(uid))
			await warmTreeUserinfoCache(nextCards)
			cardList.value = mergeCardList(cardList.value, nextCards)
			lineList.value = mergeLineList(lineList.value, buildChildBranchLineList(anchorCard, nextCards), 'child', anchorUid)
			updateCard(anchorUid, {
				childExpandState: true,
				childCardExpandUidList: expandedUidList,
				allChildCardExpandUidList: Array.from(new Set([...(anchorCard?.allChildCardExpandUidList || []), ...expandedUidList])),
			})
			saveCanvasData()
			savePageState()
			return true
		} catch (error) {
			logRequestError('OrgTree', 'expandChildBranch', error)
			uni.showToast({ title: '展开下级失败', icon: 'none' })
			return false
		}
	}

	function closeParentBranch(cardInfo = {}) {
		const anchorUid = String(cardInfo?.uid || '').trim()
		if (!anchorUid) {
			return
		}
		const removeUidSet = collectRemoveUidSet(cardInfo?.parentCardExpandUidList || [])
		if (removeUidSet.size) {
			cardList.value = (cardList.value || []).filter(item => !removeUidSet.has(String(item?.uid || '').trim()))
			lineList.value = (lineList.value || []).filter(item => {
				if (removeUidSet.has(String(item?.from_uid || '').trim())) {
					return false
				}
				if (String(item?.source_node_id || '').trim() === anchorUid && String(item?.branch_direction || 'root').trim() === 'parent') {
					return false
				}
				return true
			})
		}
		updateCard(anchorUid, {
			parentExpandState: false,
			parentCardExpandUidList: [],
			allChildCardExpandUidList: (cardInfo?.allChildCardExpandUidList || []).filter(uid => !removeUidSet.has(String(uid || '').trim())),
		})
		saveCanvasData()
		savePageState()
	}

	function closeChildBranch(cardInfo = {}) {
		const anchorUid = String(cardInfo?.uid || '').trim()
		if (!anchorUid) {
			return
		}
		const removeUidSet = collectRemoveUidSet(cardInfo?.childCardExpandUidList || [])
		if (removeUidSet.size) {
			cardList.value = (cardList.value || []).filter(item => !removeUidSet.has(String(item?.uid || '').trim()))
			lineList.value = (lineList.value || []).filter(item => {
				if (removeUidSet.has(String(item?.from_uid || '').trim())) {
					return false
				}
				if (String(item?.source_node_id || '').trim() === anchorUid && String(item?.branch_direction || 'root').trim() === 'child') {
					return false
				}
				return true
			})
		}
		updateCard(anchorUid, {
			childExpandState: false,
			childCardExpandUidList: [],
			allChildCardExpandUidList: (cardInfo?.allChildCardExpandUidList || []).filter(uid => !removeUidSet.has(String(uid || '').trim())),
		})
		saveCanvasData()
		savePageState()
	}

	// ── 卡片菜单 ────────────────────────────────────────────────────────────
	function openCardMenu(cardInfo) {
		currentCard.value = { ...(cardInfo || {}) }
		cardMenuVisible.value = true
	}

	function closeCardMenu() {
		cardMenuVisible.value = false
		currentCard.value = {}
	}

	// ── 隐私设置 / 查看信息 / 查看生涯 / AI分身（仿 familytree 对应逻辑） ──
	// 加载当前选中卡片成员的组织隐私设置（无权限时静默回退默认值）
	async function loadPrivacySetting() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid || !orgId.value) {
			return false
		}
		privacySettingLoading.value = true
		privacySettingLoadCode.value = 0
		try {
			const response = await requestGetOrgMemberPrivacySetting({ org_id: orgId.value, uid: safeUid })
			if (response?.code === 200) {
				const next = response?.data?.privacy_setting || {}
				privacySettingState.value = {
					guest_show_userinfo: Boolean(next.guest_show_userinfo ?? true),
					member_show_userinfo: Boolean(next.member_show_userinfo ?? true),
					guest_show_career: Boolean(next.guest_show_career ?? true),
					member_show_career: Boolean(next.member_show_career ?? true),
					default_career: Boolean(next.default_career ?? true),
					passwd: String(next.passwd || '').trim(),
					share_id: String(next.share_id || '').trim(),
					share_title: '',
				}
				// 如果存在指定分享，静默拉取分享列表解析标题
				if (privacySettingState.value.share_id) {
					await resolveShareTitle(safeUid)
				}
				return true
			}
			privacySettingLoadCode.value = Number(response?.code || 0)
		} catch (error) {
			privacySettingLoadCode.value = 500
			logInfo('orgtree loadPrivacySetting failed', { error: String(error) })
		} finally {
			privacySettingLoading.value = false
		}
		return false
	}

	// 根据 share_id 从分享列表解析标题（静默，不出 loading）
	async function resolveShareTitle(safeUid) {
		try {
			const res = await httpRequest('/get_share_list', { target_uid: safeUid }, { method: 'POST', needToken: true, showErrorToast: false })
			const list = res?.code === 200 ? (res?.data?.share_list || []) : []
			const found = list.find(item => String(item?.share_id || '').trim() === privacySettingState.value.share_id)
			if (found) {
				privacySettingState.value.share_title = String(found.title || '').trim()
			}
		} catch {
			// 静默失败
		}
	}

	// 查看此人信息：走组织隐私权限校验（本人/替身管理员/组织管理员直通，其余按成员/访客开关）
	async function handleViewUserinfo() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		const navigate = () => uni.navigateTo({ url: `/pages/profile/sub/viewUserinfo/viewUserinfo?uid=${safeUid}` })
		if (Boolean(currentCardUserinfo.value?.manage)) {
			navigate()
			return
		}
		uni.showLoading({ title: '正在验证访问权限', mask: true })
		try {
			const response = await httpRequest('/organization/get_org_userinfo_access', {
				org_id: orgId.value,
				target_uid: safeUid,
			}, { method: 'POST', needToken: true, showErrorToast: false })
			if (response?.code === 200 && response?.data?.allowed) {
				navigate()
				return
			}
			// 兼容旧服务端：接口尚未部署时（HTTP 404）降级为直接查看，避免功能不可用
			if (response?.code === 404) {
				logInfo('orgtree get_org_userinfo_access not deployed, fallback to direct view')
				navigate()
				return
			}
			uni.showToast({
				title: String(response?.data?.message || response?.message || '').trim() || '该用户隐私设置不允许查看相关内容',
				icon: 'none',
			})
		} catch (error) {
			logInfo('orgtree handleViewUserinfo failed', { error: String(error) })
			uni.showToast({ title: '网络错误，请重试', icon: 'none' })
		} finally {
			uni.hideLoading()
		}
	}

	// 查看此人生涯：点击时才请求后端隐私设置做验证，再决定跳转
	async function handleViewCareer() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		// 组织管理员直接查看完整生涯，但仍需带组织入口，后端按 org 管理者放行
		if (canEditRelation.value) {
			uni.navigateTo({ url: `/pages/career/sub/careerDetail?uid=${safeUid}&type=user&entry=org&org_id=${encodeURIComponent(orgId.value)}` })
			return
		}
		// 拉取该成员最新隐私设置：组织成员看 member_show_career，访客看 guest_show_career
		const loaded = await loadPrivacySetting()
		if (!loaded) {
			// 400「没有修改该成员隐私设置的权限」：非本人/非该成员的替身管理员，直接视为不允许查看，不跳转
			if (privacySettingLoadCode.value === 400) {
				uni.showToast({ title: '该成员隐私设置不允许查看', icon: 'none' })
				return
			}
		}
		if (loaded) {
			const setting = privacySettingState.value || {}
			const visible = orgProfile.value.is_member
				? Boolean(setting.member_show_career ?? true)
				: Boolean(setting.guest_show_career ?? true)
			if (!visible) {
				uni.showToast({ title: '该用户隐藏了生涯', icon: 'none' })
				return
			}
			if (!Boolean(setting.default_career ?? true)) {
				const shareId = String(setting.share_id || '').trim()
				if (shareId) {
					uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}` })
					return
				}
			}
		}
		// 只有非权限类失败（网络/服务异常）才兜底进生涯详情，并保留组织上下文供后端鉴权
		uni.navigateTo({ url: `/pages/career/sub/careerDetail?uid=${safeUid}&type=user&entry=org&org_id=${encodeURIComponent(orgId.value)}` })
	}

	function handleOpenAiAvatar() {
		avatarEntryTargetUid.value = String(currentCard.value?.uid || '').trim()
		avatarEntryPickerVisible.value = true
	}

	function onSelectAvatarEntry(item) {
		avatarEntryPickerVisible.value = false
		if (!item?.avatar_id) {
			return
		}
		// 聊天是弹窗组件，不跳转页面（原 /pages/aiAvatar/chat 路径不存在）
		aiChatAvatarId.value = String(item.avatar_id || '').trim()
		aiChatTargetUid.value = String(item.target_uid || avatarEntryTargetUid.value || '').trim()
		aiChatVisible.value = true
	}

	async function handleOpenPrivacyPopup() {
		// 只收起菜单但保留 currentCard，隐私弹窗提交修改时仍需目标 uid
		cardMenuVisible.value = false
		// 打开弹窗时才加载最新隐私设置（不再随卡片点击预加载）
		await loadPrivacySetting()
		privacyPopupVisible.value = true
	}

	// 提交隐私开关（访客/成员 个人信息/生涯 四个维度，整体覆盖提交与后端 normalize 对齐）
	async function handleSubmitPrivacyScope({ scope, value } = {}) {
		const safeUid = String(currentCard.value?.uid || '').trim()
		const safeScope = String(scope || '').trim()
		const validScopes = ['guest_show_userinfo', 'member_show_userinfo', 'guest_show_career', 'member_show_career']
		if (!safeUid || !orgId.value || !validScopes.includes(safeScope)) {
			return
		}
		privacySettingLoading.value = true
		const response = await requestEditOrgMemberPrivacySetting({
			org_id: orgId.value,
			uid: safeUid,
			privacy_setting: {
				...privacySettingState.value,
				[safeScope]: Boolean(value),
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response?.code !== 200) {
			return
		}
		const next = response?.data?.privacy_setting || {}
		privacySettingState.value = {
			guest_show_userinfo: Boolean(next.guest_show_userinfo ?? true),
			member_show_userinfo: Boolean(next.member_show_userinfo ?? true),
			guest_show_career: Boolean(next.guest_show_career ?? true),
			member_show_career: Boolean(next.member_show_career ?? true),
			default_career: Boolean(next.default_career ?? true),
			passwd: String(next.passwd || '').trim(),
			share_id: String(next.share_id || '').trim(),
			share_title: privacySettingState.value.share_title,
		}
		uni.showToast({ title: '隐私设置已更新', icon: 'success' })
	}

	// 提交生涯分享模式：all=全部生涯，selected=指定分享（打开选择弹窗）
	async function handleSubmitShareMode(mode) {
		if (String(mode || '') === 'selected') {
			await openCareerSharePopup()
			return
		}
		// 切回全部生涯
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid || !orgId.value) {
			return
		}
		privacySettingLoading.value = true
		const response = await requestEditOrgMemberPrivacySetting({
			org_id: orgId.value,
			uid: safeUid,
			privacy_setting: {
				...privacySettingState.value,
				default_career: true,
				share_id: '',
				passwd: '',
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response?.code !== 200) {
			return
		}
		const next = response?.data?.privacy_setting || {}
		privacySettingState.value = {
			guest_show_userinfo: Boolean(next.guest_show_userinfo ?? true),
			member_show_userinfo: Boolean(next.member_show_userinfo ?? true),
			guest_show_career: Boolean(next.guest_show_career ?? true),
			member_show_career: Boolean(next.member_show_career ?? true),
			default_career: Boolean(next.default_career ?? true),
			passwd: String(next.passwd || '').trim(),
			share_id: String(next.share_id || '').trim(),
			share_title: '',
		}
		uni.showToast({ title: '已切换为全部生涯', icon: 'success' })
	}

	// 打开生涯分享选择弹窗
	async function openCareerSharePopup() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid) {
			return
		}
		careerSharePopupVisible.value = true
		careerSharePopupTab.value = 0
		await loadCareerShareList()
	}

	function closeCareerSharePopup() {
		careerSharePopupVisible.value = false
		careerSharePopupTab.value = 0
	}

	// 加载生涯分享列表
	async function loadCareerShareList() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		if (!safeUid) {
			careerShareList.value = []
			return
		}
		careerShareListLoading.value = true
		try {
			const response = await httpRequest('/get_share_list', { target_uid: safeUid }, { method: 'POST', needToken: true, showErrorToast: false })
			careerShareList.value = response?.code === 200 ? (response?.data?.share_list || []) : []
		} catch (error) {
			careerShareList.value = []
		} finally {
			careerShareListLoading.value = false
		}
	}

	// 选择指定生涯分享
	async function selectCareerShare(shareItem = {}) {
		const safeUid = String(currentCard.value?.uid || '').trim()
		const shareId = String(shareItem?.share_id || '').trim()
		const shareTitle = String(shareItem?.title || '').trim() || shareId
		const sharePasswd = String(shareItem?.password || '').trim()
		if (!safeUid || !orgId.value || !shareId) {
			return
		}
		privacySettingLoading.value = true
		const response = await requestEditOrgMemberPrivacySetting({
			org_id: orgId.value,
			uid: safeUid,
			privacy_setting: {
				...privacySettingState.value,
				default_career: false,
				share_id: shareId,
				passwd: sharePasswd,
			},
		}).finally(() => {
			privacySettingLoading.value = false
		})
		if (response?.code !== 200) {
			return
		}
		privacySettingState.value = {
			guest_show_userinfo: Boolean(privacySettingState.value?.guest_show_userinfo ?? true),
			member_show_userinfo: Boolean(privacySettingState.value?.member_show_userinfo ?? true),
			guest_show_career: Boolean(privacySettingState.value?.guest_show_career ?? true),
			member_show_career: Boolean(privacySettingState.value?.member_show_career ?? true),
			default_career: false,
			passwd: sharePasswd,
			share_id: shareId,
			share_title: shareTitle,
		}
		closeCareerSharePopup()
		uni.showToast({ title: '指定分享已更新', icon: 'success' })
	}

	// 预览分享
	function previewCareerShare(shareItem = {}) {
		const shareId = String(shareItem?.share_id || '').trim()
		if (!shareId) {
			return
		}
		const password = String(shareItem?.password || '').trim()
		uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}&pwd=${password}` })
	}

	// 编辑分享
	function editCareerShare(shareId) {
		const safeUid = String(currentCard.value?.uid || '').trim()
		closeCareerSharePopup()
		if (!safeUid) {
			return
		}
		uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${safeUid}&share_id=${shareId}` })
	}

	// 新建分享
	function goToCareerShareCreate() {
		const safeUid = String(currentCard.value?.uid || '').trim()
		closeCareerSharePopup()
		if (!safeUid) {
			return
		}
		uni.navigateTo({ url: `/pages/career/sub/shareCreate?target_uid=${safeUid}` })
	}

	async function handleExpandParent() {
		const anchorCard = getCardByUid(currentCard.value?.uid)
		if (!anchorCard?.uid) {
			return
		}
		if (anchorCard.parentExpandState) {
			closeParentBranch(anchorCard)
		} else {
			await expandParentBranch(anchorCard)
		}
		cardMenuVisible.value = false
	}

	async function handleExpandChild() {
		const anchorCard = getCardByUid(currentCard.value?.uid)
		if (!anchorCard?.uid) {
			return
		}
		if (anchorCard.childExpandState) {
			closeChildBranch(anchorCard)
		} else {
			await expandChildBranch(anchorCard)
		}
		cardMenuVisible.value = false
	}

	// ── 关系层维护 ──────────────────────────────────────────────────────────
	function handleOpenMemberTagManager() {
		if (!canEditRelation.value) {
			uni.showToast({ title: '仅组织管理员可设置成员标签', icon: 'none' })
			return
		}
		const uid = String(currentCard.value?.uid || '').trim()
		if (!uid) {
			uni.showToast({ title: '未获取到成员信息', icon: 'none' })
			return
		}
		// 只针对当前打开右侧菜单的成员设置标签
		tagManagerMember.value = {
			uid,
			nickname: String(currentCard.value?.nickname || '').trim(),
			avatar: String(currentCard.value?.avatar || '').trim(),
			role: String(currentCard.value?.role || currentCard.value?.relationship || '').trim(),
		}
		cardMenuVisible.value = false
		tagManagerVisible.value = true
	}

	function handleMemberTagsSaved({ uid, tag } = {}) {
		const safeUid = String(uid || '').trim()
		if (!safeUid) {
			return
		}
		const nextTag = String(tag || '').trim()
		// 卡片右下角展示取 appellation（组织节点 appellation = 标签，空标签回退「成员」）
		const nextAppellation = nextTag || '成员'
		// 就地更新卡片：role/relationship 为标签值，appellation 为卡片展示值
		updateCard(safeUid, { role: nextTag, relationship: nextTag, appellation: nextAppellation })
		// 同步落盘画布缓存，重新进入页面无需重新展开即可看到新标签
		saveCanvasData()
		if (String(currentCard.value?.uid || '').trim() === safeUid) {
			currentCard.value = { ...currentCard.value, role: nextTag, relationship: nextTag, appellation: nextAppellation }
		}
		if (String(tagManagerMember.value?.uid || '').trim() === safeUid) {
			tagManagerMember.value = { ...tagManagerMember.value, role: nextTag }
		}
	}

	function handleEditRelation() {
		const anchorCard = getCardByUid(currentCard.value?.uid)
		if (!anchorCard?.uid) {
			return
		}
		// 先收起右侧抽屉再打开修改关系弹窗，避免两层弹窗叠加
		cardMenuVisible.value = false
		editRelationVisible.value = true
	}

	// ── 添加组织成员（扫码占位 / 搜索添加 / 虚拟用户，仿 familytree） ──────────
	const orgAddMemberVisible = ref(false)
	// 添加上下文：{ direction: 'parent'|'sibling'|'child', anchorUid }
	const orgAddContext = ref({})
	const orgSearchId = ref('')
	const orgSearchResults = ref([])
	const orgTmpUserData = ref({ username: '', gender_index: 1, birthday: '' })

	// 添加成员入口：由修改关系弹窗的空白卡片点击触发
	function handleAddMember(context = {}) {
		const anchorUid = String(context?.anchorUid || currentCard.value?.uid || '').trim()
		if (!anchorUid || !orgId.value) {
			return
		}
		cardMenuVisible.value = false
		editRelationVisible.value = false
		orgAddContext.value = {
			direction: String(context?.direction || 'child').trim(),
			anchorUid,
			orgId: orgId.value,
		}
		orgSearchResults.value = []
		orgTmpUserData.value = { username: '', gender_index: 1, birthday: '' }
		orgAddMemberVisible.value = true
	}

	function handleUpdateOrgSearchId(value) {
		orgSearchId.value = String(value || '').trim()
		if (!orgSearchId.value) {
			orgSearchResults.value = []
		}
	}

	// 搜索用户（缓存优先，未命中走 /get_userinfo）
	async function handlePerformOrgSearch() {
		orgSearchResults.value = []
		const keyword = String(orgSearchId.value || '').trim()
		if (!keyword) {
			uni.showToast({ title: '请输入 UID 或手机号', icon: 'none' })
			return
		}
		const anchorUid = String(orgAddContext.value?.anchorUid || '').trim()
		const cachedList = searchCachedUsers(keyword, { includeMode: 'all', excludeUids: [anchorUid] })
		if (cachedList.length) {
			orgSearchResults.value = cachedList.slice(0, 8)
			return
		}
		const isPhone = /^1[0-9]{10}$/.test(keyword)
		const selectType = isPhone ? 'phone' : 'uid'
		const userinfo = await getUserinfoBySelect(selectType, keyword, true)
		if (!userinfo?.uid || String(userinfo.uid) === anchorUid) {
			uni.showToast({ title: '没有找到可添加的成员', icon: 'none' })
			return
		}
		orgSearchResults.value = [userinfo]
	}

	// 添加方向 → 后端 relation_zone / relation_slot 映射
	// parent（添加上级）→ zone=parent slot=parent；sibling（添加同级）→ zone=parent slot=child；child（添加下级）→ zone=child slot=child
	function resolveOrgRelationPosition(direction) {
		if (direction === 'parent') {
			return { direction: 'parent', relation_zone: 'parent', relation_slot: 'parent' }
		}
		if (direction === 'sibling') {
			return { direction: 'parent', relation_zone: 'parent', relation_slot: 'child' }
		}
		return { direction: 'child', relation_zone: 'child', relation_slot: 'child' }
	}

	// 提交添加申请并尝试自动同意（当前用户是唯一审批人时直接通过）
	async function submitAddOrgMemberAndAutoApprove(payload = {}) {
		const response = await requestSendAddOrgMember(payload)
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '发送添加申请失败', icon: 'none' })
			return
		}
		const messageId = String(response.data?.message_id || '').trim()
		if (!messageId) {
			uni.showToast({ title: '添加申请已发送，但缺少消息编号', icon: 'none' })
			return
		}
		const actionResponse = await requestMessageAction({
			message_id: messageId,
			action: 'approved',
			comment: '',
		})
		if (actionResponse.code !== 200) {
			const actionMessage = String(actionResponse.message || '').trim()
			// 当前用户不是审批人（需组织管理员或对方同意），邀请消息已发送等待审批
			if (actionMessage === '当前没有可处理的审批组') {
				uni.showToast({ title: '已发送邀请消息，等待对方同意，可去消息中心查看进度', icon: 'none' })
				uni.$emit('sendMessageAddList')
				orgAddMemberVisible.value = false
				return
			}
			uni.showToast({ title: actionMessage || '自动同意添加申请失败', icon: 'none' })
			return
		}
		const actionData = actionResponse.data || {}
		if (actionData.execute_success === false) {
			const executeMessage = String(actionData.execute_message || '').trim()
			if (executeMessage) {
				uni.showToast({ title: executeMessage, icon: 'none' })
				return
			}
			// 审批组已记录但消息未全部通过（如还需被添加人管理员确认），提示等待
			uni.showToast({ title: '已同意，等待被添加人管理员确认后生效', icon: 'none' })
			uni.$emit('sendMessageAddList')
			orgAddMemberVisible.value = false
			return
		}
		// 成功：刷新用户缓存与组织树画布
		const targetUid = String(payload.add_user_uid || '').trim()
		if (targetUid) {
			await getUserinfo(targetUid, true).catch(() => ({}))
		}
		orgAddMemberVisible.value = false
		refreshTree()
		uni.$emit('sendMessageAddList')
		uni.showToast({ title: '已添加成功，组织树已刷新', icon: 'none' })
	}

	function handleConfirmOrgFormalUserAdd(uid) {
		const anchorUid = String(orgAddContext.value?.anchorUid || '').trim()
		const targetUid = String(uid || '').trim()
		if (!orgId.value || !anchorUid || !targetUid) {
			return
		}
		submitAddOrgMemberAndAutoApprove({
			org_id: orgId.value,
			anchor_uid: anchorUid,
			add_user_status: 'created',
			add_user_uid: targetUid,
			...resolveOrgRelationPosition(String(orgAddContext.value?.direction || 'child').trim()),
		})
	}

	function handleUpdateOrgTmpUsername(value) {
		orgTmpUserData.value = { ...orgTmpUserData.value, username: String(value || '').trim() }
	}

	function handleUpdateOrgTmpGender(value) {
		orgTmpUserData.value = { ...orgTmpUserData.value, gender_index: Number(value || 1) }
	}

	function handleUpdateOrgTmpBirthday(value) {
		orgTmpUserData.value = { ...orgTmpUserData.value, birthday: String(value || '').trim() }
	}

	function handleConfirmOrgTmpUserAdd() {
		if (!orgTmpUserData.value.username || !orgTmpUserData.value.birthday) {
			uni.showToast({ title: '请完善虚拟成员信息', icon: 'none' })
			return
		}
		const anchorUid = String(orgAddContext.value?.anchorUid || '').trim()
		if (!orgId.value || !anchorUid) {
			return
		}
		submitAddOrgMemberAndAutoApprove({
			org_id: orgId.value,
			anchor_uid: anchorUid,
			add_user_status: 'tmp',
			...resolveOrgRelationPosition(String(orgAddContext.value?.direction || 'child').trim()),
			tmp_user_data: {
				username: String(orgTmpUserData.value.username || '').trim(),
				gender_index: Number(orgTmpUserData.value.gender_index || 1),
				birthday: String(orgTmpUserData.value.birthday || '').trim(),
			},
		})
	}

	// ── 删除组织成员（仿 familytree：在修改关系弹窗内点击卡片右上角红❌触发） ──
	function handleDeleteMemberRequest(context = {}) {
		const anchorUid = String(context?.anchorUid || currentCard.value?.uid || '').trim()
		const deleteUid = String(context?.uid || '').trim()
		if (!orgId.value || !anchorUid || !deleteUid) {
			return
		}
		uni.showModal({
			title: '删除组织成员',
			content: '是否发送删除该组织成员的申请？',
			confirmText: '确定',
			cancelText: '取消',
			success: async res => {
				if (!res.confirm) {
					return
				}
				const response = await requestSendDeleteOrgRelationMember({
					org_id: orgId.value,
					anchor_uid: anchorUid,
					from_uid: anchorUid,
					delete_uid: deleteUid,
					target_uid: deleteUid,
					layer_id: String(context?.layerId || '').trim(),
					direction: String(context?.direction || '').trim(),
					role: String(context?.role || '').trim(),
				})
				if (response.code !== 200) {
					return
				}
				const messageId = String(response.data?.message_id || response.message_id || '').trim()
				if (!messageId) {
					uni.showToast({ title: '删除申请已发送，但缺少消息编号', icon: 'none' })
					return
				}
				const actionResponse = await requestMessageAction({
					message_id: messageId,
					action: 'approved',
					comment: '',
				})
				if (actionResponse.code !== 200) {
					uni.showModal({
						title: '自动同意失败',
						content: actionResponse.message || '自动同意删除申请失败，请稍后重试',
						showCancel: false,
						confirmText: '我知道了',
					})
					return
				}
				const actionData = actionResponse.data || {}
				if (actionData.execute_success === false) {
					uni.showModal({
						title: '自动同意失败',
						content: String(actionData.execute_message || '审批已记录，但删除组织关系失败，请稍后重试').trim(),
						showCancel: false,
						confirmText: '我知道了',
					})
					return
				}
				await getUserinfo(anchorUid, true).catch(() => ({}))
				await getUserinfo(deleteUid, true).catch(() => ({}))
				editRelationVisible.value = false
				cardMenuVisible.value = false
				refreshTree()
				uni.$emit('sendMessageAddList')
				uni.showToast({ title: '已自动删除该组织成员', icon: 'success' })
			},
		})
	}

	// ── 数据加载 / 缓存 ─────────────────────────────────────────────────────
	// 进入组织：请求组织基本信息并写入 orgCache（头像/名称/组织ID/根用户uid/组织标签/成员标签），失败时回退缓存
	function getClientPlatform() {
		// #ifdef MP-WEIXIN
		return 'mp-weixin'
		// #endif
		// #ifdef MP-TOUTIAO
		return 'mp-toutiao'
		// #endif
		return 'mp-weixin'
	}

	function closeOrgShareQrcode() {
		orgShareVisible.value = false
		orgShareQrcode.value = ''
		orgShareH5Qrcode.value = ''
		orgShareH5ShareUrl.value = ''
		orgShareLoading.value = false
		orgShareError.value = ''
	}

	// 生成组织分享二维码：后端校验管理员身份与「所有人可搜索」开关
	async function openOrgShareQrcode() {
		if (!orgId.value || orgShareLoading.value) {
			return
		}
		orgShareVisible.value = true
		orgShareQrcode.value = ''
		orgShareH5Qrcode.value = ''
		orgShareH5ShareUrl.value = ''
		orgShareError.value = ''
		orgShareLoading.value = true
		try {
			const res = await httpRequest('/organization/get_org_share_qrcode', {
				org_id: orgId.value,
				client_platform: getClientPlatform(),
			}, { method: 'POST', showErrorToast: false })
			const data = res?.data || {}
			const miniQrcode = String(data.qrcode_base64 || '').trim()
			const h5Qrcode = String(data.h5_qrcode_base64 || '').trim()
			orgShareH5ShareUrl.value = String(data.h5_share_url || '').trim()
			if (res?.code === 200 && miniQrcode && h5Qrcode) {
				orgShareQrcode.value = miniQrcode
				orgShareH5Qrcode.value = h5Qrcode
			} else {
				orgShareError.value = res?.code === 200
					? '二维码数据不完整，请重新生成'
					: String(res?.message || '二维码生成失败，请重新生成').trim()
			}
		} catch (error) {
			logRequestError('OrgTree', 'openOrgShareQrcode', error)
			orgShareError.value = '网络异常，二维码生成失败，请重新生成'
		} finally {
			orgShareLoading.value = false
		}
	}

	async function loadOrgDetail() {
		try {
			let profile = await getOrgInfo(orgId.value, true)
			if (!profile?.org_id) {
				profile = getCachedOrgInfo(orgId.value)
			}
			if (!profile?.org_id) {
				uni.showToast({ title: '无法访问该组织（可能未开放陌生人访问）', icon: 'none' })
				return
			}
			orgProfile.value = profile
			rootUid.value = String(profile.root_node_id || '').trim()
		} catch (error) {
			logRequestError('OrgTree', 'loadOrgDetail', error)
		}
	}

	// 首次进入：用组织根用户 uid（root_node_id）绘制根卡片并居中
	async function loadInitialTree() {
		if (!orgId.value || !rootUid.value) {
			return
		}
		const safeRootUid = String(rootUid.value).trim()
		const rootCard = buildNodeCard(
			{ node_id: safeRootUid },
			Math.round(canvasWidth.value / 2 - TREE_CARD_SIZE.width / 2),
			Math.round(canvasHeight.value / 2 - TREE_CARD_SIZE.height / 2),
			{ root: true },
		)
		if (!rootCard) {
			return
		}
		cardList.value = [rootCard]
		lineList.value = []
		await warmTreeUserinfoCache([rootCard])
		// 根节点仅有 uid，展示昵称/头像从用户缓存补齐
		const cachedUser = getCachedUser(safeRootUid) || {}
		updateCard(safeRootUid, {
			nickname: String(cachedUser.nickname || cachedUser.username || '').trim(),
			avatar: String(cachedUser.avatar || cachedUser.avatar_url || '').trim(),
		})
		saveCanvasData()
	}

	function refreshTree() {
		cardList.value = []
		lineList.value = []
		if (orgId.value) {
			uni.removeStorageSync(cardStorageKey.value)
			uni.removeStorageSync(lineStorageKey.value)
		}
		loadInitialTree()
	}

	function saveCanvasData() {
		if (!orgId.value) {
			return
		}
		uni.setStorageSync(cardStorageKey.value, cardList.value)
		uni.setStorageSync(lineStorageKey.value, lineList.value)
	}

	function restoreCanvasData() {
		const nextCardList = uni.getStorageSync(cardStorageKey.value)
		const nextLineList = uni.getStorageSync(lineStorageKey.value)
		if (!Array.isArray(nextCardList) || !nextCardList.length) {
			return false
		}
		// 旧缓存卡片兜底补齐展开方向字段，保证菜单展开/收缩按钮显隐正确
		cardList.value = nextCardList.map(item => ({
			lastExpandDirection: 'root',
			...(item || {}),
		}))
		lineList.value = Array.isArray(nextLineList) ? nextLineList : []
		return true
	}

	function savePageState() {
		if (!orgId.value) {
			return
		}
		uni.setStorageSync(stateStorageKey.value, {
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
			canvasStyleId: canvasStyleId.value,
			cardStyleId: cardStyleId.value,
		})
	}

	function restorePageState() {
		const state = uni.getStorageSync(stateStorageKey.value)
		if (!state || typeof state !== 'object') {
			return false
		}
		offsetX.value = Number(state.offsetX ?? offsetX.value)
		offsetY.value = Number(state.offsetY ?? offsetY.value)
		scale.value = Number(state.scale || 1)
		const storedCanvasId = String(state.canvasStyleId || '').trim()
		const storedCardId = String(state.cardStyleId || '').trim()
		// 一次性升级：仍是旧默认（星空 + 经典蓝粉）的用户，自动切到新的「宣纸暖棕 + 宣纸本色」
		const useLegacyDefault = (!storedCanvasId || storedCanvasId === 'starry') && (!storedCardId || storedCardId === 'classic' || storedCardId === 'paper')
		const nextCanvasId = useLegacyDefault ? DEFAULT_CANVAS_STYLE_ID : storedCanvasId
		const nextCardId = useLegacyDefault ? DEFAULT_CARD_STYLE_ID : storedCardId
		if (nextCanvasId && CANVAS_STYLE_PRESETS.some(item => item.id === nextCanvasId)) {
			canvasStyleId.value = nextCanvasId
			if (nextCanvasId === STARRY_STYLE_ID) {
				refreshStarryBg()
			}
		}
		if (nextCardId && CARD_STYLE_PRESETS.some(item => item.id === nextCardId)) {
			cardStyleId.value = nextCardId
		}
		return true
	}

	function syncWindowSize() {
		const systemInfo = uni.getSystemInfoSync()
		windowWidth.value = Number(systemInfo.windowWidth || 0)
		windowHeight.value = Number(systemInfo.windowHeight || 0)
	}

	function refreshStarryBg() {
		starryBgSrc.value = generateStarryBgImage(canvasWidth.value, canvasHeight.value)
	}

	function handleCenterCanvas() {
		handlerestoreCenter()
	}

	function handleSelectCanvas(presetId) {
		setCanvasStyleBase(presetId, { onStarry: refreshStarryBg })
		savePageState()
	}

	function handleSelectCard(presetId) {
		setCardStyleBase(presetId)
		savePageState()
	}

	async function initCanvas() {
		if (!orgId.value || !rootUid.value) {
			return
		}
		const hasPageState = restorePageState()
		if (isStarryMode.value) {
			refreshStarryBg()
		}
		if (restoreCanvasData()) {
			warmTreeUserinfoCache(cardList.value)
			if (!hasPageState) {
				handlerestoreCenter()
			}
			return
		}
		await loadInitialTree()
		if (!hasPageState) {
			handlerestoreCenter()
		}
		savePageState()
	}

	// ── 组织信息弹窗 ────────────────────────────────────────────────────────
	function openOrgInfo() {
		orgInfoVisible.value = true
	}

	function handleOrgInfoRefresh() {
		loadOrgDetail()
	}

	// 组织详情弹窗内点击「编辑信息」：关闭详情弹窗，打开编辑弹窗（与新建共用 OrgFormDialog）
	function handleOrgEdit() {
		orgInfoVisible.value = false
		orgEditVisible.value = true
	}

	async function handleOrgEdited() {
		await loadOrgDetail()
		orgInfoVisible.value = true
	}

	function handleOrgDeleted() {
		setTimeout(() => {
			uni.navigateBack()
		}, 600)
	}

	// ── 生命周期 ────────────────────────────────────────────────────────────
	onLoad(options => {
		// 支持小程序码 scene 携带的 org_id（扫码直接进入组织页面）
		const rawScene = String(options?.scene || '').trim()
		let sceneOrgId = ''
		if (rawScene) {
			try {
				sceneOrgId = decodeURIComponent(rawScene)
			} catch (e) {
				sceneOrgId = rawScene
			}
		}
		orgId.value = String(options?.org_id || sceneOrgId || '').trim()
		if (!orgId.value) {
			uni.showToast({ title: '缺少组织 ID', icon: 'none' })
			setTimeout(() => uni.navigateBack(), 600)
			return
		}
		syncWindowSize()
		loadOrgDetail().then(() => initCanvas())
	})

	onShow(() => {
		aiFabRef.value?.resetToInitial?.()
		if (isStarryMode.value) {
			refreshStarryBg()
		}
	})

	onUnload(() => {
		orgInfoVisible.value = false
		orgEditVisible.value = false
		closeOrgShareQrcode()
		editRelationVisible.value = false
		privacyPopupVisible.value = false
		careerSharePopupVisible.value = false
		avatarEntryPickerVisible.value = false
		aiChatVisible.value = false
		cardMenuVisible.value = false
		if (orgId.value) {
			saveCanvasData()
			savePageState()
		}
	})

	watch([cardList, lineList], () => {
		saveCanvasData()
	}, { deep: true })
</script>

<style scoped>
	.orgtree-page {
		width: 100vw;
		height: 100vh;
		position: relative;
		overflow: hidden;
		background: linear-gradient(180deg, #f5efe5, #efe7da);
	}

	/* ===== 组织悬浮入口（固定左上，点击打开组织详情） ===== */
	.org-float-entry {
		position: fixed;
		top: 24rpx;
		left: 24rpx;
		z-index: 30;
		display: flex;
		align-items: center;
		gap: 12rpx;
		max-width: 60vw;
		padding: 8rpx 24rpx 8rpx 8rpx;
		border-radius: 999rpx;
		background: rgba(255, 250, 243, 0.96);
		border: 1rpx solid rgba(138, 109, 59, 0.12);
		box-shadow: 0 8rpx 24rpx rgba(93, 64, 55, 0.12);
	}

	.org-float-avatar {
		width: 56rpx;
		height: 56rpx;
		border-radius: 50%;
		flex-shrink: 0;
		border: 2rpx solid rgba(138, 109, 59, 0.2);
	}

	.org-float-name {
		font-size: 26rpx;
		font-weight: 600;
		color: var(--vus-primary-dark);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	/* ===== 画布样式切换按钮 ===== */
	.style-switch-btn {
		position: fixed;
		right: 24rpx;
		top: 370rpx;
		width: 48px;
		height: 48px;
		border-radius: 14px;
		background: rgba(255, 252, 246, 0.94);
		border: 1px solid rgba(138, 109, 59, 0.14);
		box-shadow: 0 12px 28px rgba(62, 35, 23, 0.14), inset 0 1rpx 0 rgba(255, 255, 255, 0.9);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 20;
		transition: transform 0.15s ease;
	}

	.style-switch-btn:active {
		transform: scale(0.94);
	}

	/* ===== 组织分享按钮 + 二维码弹窗 ===== */
	.org-share-btn {
		position: fixed;
		right: 24rpx;
		top: 480rpx;
		width: 48px;
		height: 48px;
		border-radius: 14px;
		background: rgba(255, 252, 246, 0.94);
		border: 1px solid rgba(138, 109, 59, 0.14);
		box-shadow: 0 12px 28px rgba(62, 35, 23, 0.14), inset 0 1rpx 0 rgba(255, 255, 255, 0.9);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 20;
		transition: transform 0.15s ease;
	}

	.org-share-btn:active {
		transform: scale(0.94);
	}

	.org-share-mask {
		position: fixed;
		left: 0;
		top: 0;
		right: 0;
		bottom: 0;
		padding: 24rpx;
		box-sizing: border-box;
		background: rgba(10, 18, 28, 0.45);
		z-index: 60;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.org-share-dialog {
		width: 680rpx;
		max-width: 100%;
		max-height: 90vh;
		overflow-y: auto;
		box-sizing: border-box;
		padding: 36rpx 32rpx;
		border-radius: 28rpx;
		background: linear-gradient(180deg, #fffbf4, #f7efe3);
		box-shadow: 0 20rpx 48rpx rgba(39, 25, 17, 0.24);
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	.org-share-title {
		font-size: 32rpx;
		font-weight: 700;
		color: #5b3a22;
	}

	.org-share-desc {
		margin-top: 10rpx;
		font-size: 24rpx;
		color: #8a6d4b;
		text-align: center;
	}

	.org-share-body {
		width: 100%;
		min-height: 320rpx;
		margin: 24rpx 0;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.org-share-codes {
		width: 100%;
		display: flex;
		align-items: stretch;
		justify-content: center;
		gap: 16rpx;
	}

	.org-share-code-item {
		flex: 1;
		min-width: 0;
		padding: 16rpx 8rpx;
		border-radius: 20rpx;
		background: rgba(138, 109, 59, 0.05);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12rpx;
	}

	.org-share-code-title {
		font-size: 26rpx;
		font-weight: 600;
		color: #5b3a22;
	}

	.org-share-qrcode {
		width: 260rpx;
		height: 260rpx;
		flex-shrink: 0;
	}

	.org-share-code-desc {
		font-size: 20rpx;
		line-height: 1.5;
		color: #8a6d4b;
		text-align: center;
	}

	.org-share-loading {
		width: 100%;
		min-height: 280rpx;
		padding: 0 20rpx;
		box-sizing: border-box;
		display: flex;
		align-items: center;
		justify-content: center;
		font-size: 24rpx;
		line-height: 1.7;
		color: #9a8b76;
	}

	.org-share-loading.error {
		color: #a0533b;
	}

	.org-share-retry {
		margin-top: 20rpx;
		padding: 14rpx 36rpx;
		border-radius: 999rpx;
		background: rgba(138, 75, 42, 0.12);
		color: #724929;
		font-size: 24rpx;
	}

	.org-share-tip {
		font-size: 22rpx;
		line-height: 1.5;
		color: #9a8b76;
		text-align: center;
	}

	.org-share-close {
		margin-top: 24rpx;
		width: 100%;
		height: 76rpx;
		line-height: 76rpx;
		text-align: center;
		border-radius: 18rpx;
		background: rgba(138, 75, 42, 0.1);
		color: #724929;
		font-size: 26rpx;
		font-weight: 600;
	}

	/* #ifdef H5 */
	/* H5 下有原生导航栏（约 44px = 88rpx），悬浮入口需要下移避免遮挡 */
	.org-float-entry {
		top: 112rpx;
	}
	/* #endif */

</style>
