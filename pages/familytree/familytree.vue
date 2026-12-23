<template>
	<view class="tree-page" :style="isStarryMode ? 'background:#050810' : ''">
		<FamilyCanvasBoard
			family-badges
			:canvas-container-style="canvasContainerStyle"
			:canvas-theme="canvasStyleId"
			:card-theme="cardStyleId"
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
			:active-uid="popupVisible ? String(currentSelectCard.uid || '') : ''"
			:focus-uid="String(rootUid || '')"
			:on-pointer-start="onPointerStart"
			:on-pointer-move="onPointerMove"
			:on-pointer-end="onPointerEnd"
			:on-card-press-start="handleCardPressStart"
			:on-card-press-move="handleCardPressMove"
			:on-card-press-end="handleCardPressEnd"
		/>

		<FamilyCanvasControls
			show-labels
			top-offset="calc(var(--window-top, 0rpx) + 20rpx)"
			@zoom-out="handleMagnifierTap('small')"
			@center="handleCenterCanvas"
			@zoom-in="handleMagnifierTap('big')"
		>
			<view class="style-switch-btn vus-flex-col" @click="styleSwitcherVisible = true">
				<image class="style-symbol" src="/static/icons/brush.png" mode="aspectFit" />
				<text>样式</text>
			</view>
		</FamilyCanvasControls>

		<FamilyRightMenu
			:visible="popupVisible"
			:menu-type="currentMenuType"
			:card-info="currentSelectCard"
			:userinfo="currentCardUserinfo"
			:display-siblings="displaySiblings"
			:privacy-setting-loading="privacySettingLoading"
			:selected-career-visible="selectedCareerVisible"
			:selected-can-view-level="selectedCanViewLevel"
			:can-view-level-labels="canViewLevelLabels"
			:career-share-mode="careerShareMode"
			:selected-career-share-title="selectedCareerShareTitle"
			@close="closeCardMenu"
			@back="menuBack"
			@toggle-parent-family="handleToggleParentFamily"
			@toggle-child-family="handleToggleChildFamily"
			@switch-child-family="handleSwitchChildFamily"
			@toggle-display-siblings="handleToggleDisplaySiblings"
			@view-userinfo="handleViewUserinfo"
			@view-career="handleViewCareer"
			@open-ai-avatar="handleOpenAiAvatar"
			@open-family-view="handleOpenFamilyView"
			@open-privacy-menu="handleOpenPrivacyMenu"
			@open-privacy-popup="handleOpenPrivacyPopup"
			@submit-career-visible="handleSubmitCareerVisible"
			@submit-visible-level="handleSubmitVisibleLevel"
			@submit-career-share-mode="handleSubmitCareerShareMode"
			@open-career-share-picker="openCareerSharePopup"
			@invite-replace-user="handleInviteReplaceUser"
		/>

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

		<ReplaceInvitePopup
			:visible="replaceInvitePopupVisible"
			:data="replaceInviteData"
			@update:visible="(v) => (replaceInvitePopupVisible = v)"
			@copy="copyReplaceInviteCode"
		/>

		<FamilyEditPopup
			:visible="familyEditPopupVisible"
			:current-uid="String(currentSelectCard?.uid || '')"
			:userinfo="currentCardUserinfo"
			:family-snapshot-loading="familySnapshotLoading"
			:parent-family-data="parentFamilyData"
			:child-family-data="childFamilyData"
			:get-userinfo="getCanvasUserinfo"
			@update:visible="(v) => (familyEditPopupVisible = v)"
			@open-add-card="handleOpenAddMenu"
			@delete-family-member="handleDeleteFamilyMemberRequest"
			@refresh-family-snapshot="loadFamilySnapshot"
		/>

		<FamilyAddMemberPopup
			:visible="familyAddPopupVisible"
			:add-family-context="addFamilyContext"
			:search-id="searchId"
			:search-results="searchResults"
			:add-tmp-user-data="addTmpUserData"
			:client-platform="clientPlatform"
			@update:visible="(v) => (familyAddPopupVisible = v)"
			@update-search-id="handleUpdateSearchId"
			@perform-search="handlePerformSearch"
			@confirm-formal-user-add="handleConfirmFormalUserAdd"
			@update-tmp-username="handleUpdateTmpUsername"
			@update-tmp-gender="handleUpdateTmpGender"
			@update-tmp-birthday="handleUpdateTmpBirthday"
			@confirm-tmp-user-add="handleConfirmTmpUserAdd"
		/>

		<FamilyPrivacyPopup
			:visible="privacyPopupVisible"
			:privacy-setting-loading="privacySettingLoading"
			:privacy-setting="privacySettingState"
			:selected-can-view-level="selectedCanViewLevel"
			:can-view-level-labels="canViewLevelLabels"
			:selected-career-share-title="selectedCareerShareTitle"
			@close="privacyPopupVisible = false"
			@submit-scope="handleSubmitPrivacyScope"
			@submit-visible-level="handleSubmitVisibleLevel"
			@submit-career-share-mode="handleSubmitCareerShareMode"
			@open-career-share-picker="openCareerSharePopup"
		/>

		<TreeStyleSwitcher
			family
			:visible="styleSwitcherVisible"
			:canvas-presets="canvasStylePresets"
			:card-presets="cardStylePresets"
			:canvas-id="canvasStyleId"
			:card-id="cardStyleId"
			@update:visible="(v) => (styleSwitcherVisible = v)"
			@select-canvas="handleSelectCanvas"
			@select-card="handleSelectCard"
		/>

		<AvatarEntryPicker
			ref="avatarEntryPickerRef"
			:visible="avatarEntryPickerVisible"
			:entry="'family_tree'"
			:target-uid="avatarEntryTargetUid"
			@close="avatarEntryPickerVisible = false"
			@select="onSelectAvatarEntry"
		/>

		<experience-login-banner :visible="showExperienceLoginBanner" />
		<!-- 弹窗期间收起悬浮入口，保留助手实例和会话。 -->
		<view v-show="!familyOverlayVisible">
			<AiFloatingAssistant ref="aiFabRef" />
		</view>
		<AiAvatarFloatingAssistant
			:visible="aiAvatarChatVisible"
			:avatar-id="aiAvatarChatId"
			:target-uid="aiAvatarChatTargetUid"
			@update:visible="aiAvatarChatVisible = $event"
			@close="aiAvatarChatVisible = false"
		/>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { getUserinfo } from '@/utils/userCache'
import { detectClientPlatform } from '@/utils/platform'
import FamilyCanvasBoard from './components/canvas/FamilyCanvasBoard.vue'
import FamilyCanvasControls from './components/canvas/FamilyCanvasControls.vue'
import FamilyRightMenu from './components/menu/FamilyRightMenu.vue'
import CareerSharePopup from './components/popup/CareerSharePopup.vue'
import ReplaceInvitePopup from './components/popup/ReplaceInvitePopup.vue'
import FamilyEditPopup from './components/popup/FamilyEditPopup.vue'
import FamilyAddMemberPopup from './components/popup/FamilyAddMemberPopup.vue'
import FamilyPrivacyPopup from './components/popup/FamilyPrivacyPopup.vue'
import TreeStyleSwitcher from '@/components/tree-style-switcher/tree-style-switcher.vue'
import { useFamilyTreeStore } from './composables/useFamilyTreeStore'
import { useFamilyCanvas } from './composables/useFamilyCanvas'
import { useCanvasViewport } from '@/composables/useCanvasViewport'
import { useFamilyInteraction } from './composables/useFamilyInteraction'
import { useFamilyMenu } from './composables/useFamilyMenu'
import { useFamilyMember } from './composables/useFamilyMember'
import { useFamilyPrivacy } from './composables/useFamilyPrivacy'
import { useCard } from './composables/useCard'
import { bindFamilyTreeRefresh, normalizeFamilyTreeRefreshAction, unbindFamilyTreeRefresh } from './composables/useFamilyRefreshBridge'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import AiAvatarFloatingAssistant from '@/components/AiAvatarFloatingAssistant/AiAvatarFloatingAssistant.vue'
import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'

const store = useFamilyTreeStore()

const aiFabRef = ref(null)
const clientPlatform = ref(detectClientPlatform())

onShow(() => {
	// 每次进入/返回页面时初始化：关闭残留弹窗（右侧菜单、修改关系、添加成员、隐私、分享、替换邀请、样式切换、AI分身选择）
	store.closeAllPopups()
	styleSwitcherVisible.value = false
	avatarEntryPickerVisible.value = false
	aiAvatarChatVisible.value = false
	aiFabRef.value?.resetToInitial()
	if (store.isStarryMode.value) store.refreshStarryBg()
})

const {
	rootUid,
	canvasWidth,
	canvasHeight,
	windowWidth,
	windowHeight,
	offsetX,
	offsetY,
	scale,
	cardList,
	lineList,
	displaySiblings,
	currentSelectCard,
	popupVisible,
	currentMenuType,
	privacyPopupVisible,
	addFamilyContext,
	searchId,
	searchResults,
	addTmpUserData,
	familySnapshotLoading,
	parentFamilyData,
	childFamilyData,
	familyEditPopupVisible,
	familyAddPopupVisible,
	privacySettingLoading,
	privacySettingState,
	careerShareList,
	careerShareListLoading,
	careerSharePopupVisible,
	careerSharePopupTab,
	replaceInviteData,
	replaceInvitePopupVisible,
	currentCardUserinfo,
	showExperienceLoginBanner,
	selectedCareerVisible,
	selectedCanViewLevel,
	careerShareMode,
	selectedCareerShareTitle,
	canViewLevelLabels,
	canvasStylePresets,
	cardStylePresets,
	canvasStyleId,
	cardStyleId,
	setCanvasStyle,
	setCardStyle,
	refreshStarryBg,
	starryBgSrc,
	isStarryMode,
	applyRouteParams,
	syncWindowSize,
	syncCurrentMyUid,
	saveCanvasData,
	restoreCanvasData,
	savePageState,
	restorePageState,
	restoreCenter,
	openCardMenu,
	closeCardMenu,
	switchMenuType,
	setAddFamilyContext,
	menuBack,
	resetAddFamilyDraft,
	isGeneratedPlaceholderUid,
} = store

// 卡片逻辑：初始化第一张卡片 + 用户信息加载（缓存优先 + 异步回退）
const { initRootCard, getCardUserinfo } = useCard({
	rootUid,
	cardList: store.cardList,
	lineList,
	canvasWidth,
	canvasHeight,
	saveCanvasData,
	isGeneratedPlaceholderUid,
})

const styleSwitcherVisible = ref(false)
const familyOverlayVisible = computed(() => styleSwitcherVisible.value || popupVisible.value ||
	familyEditPopupVisible.value || familyAddPopupVisible.value || replaceInvitePopupVisible.value)

const canvasContainerStyle = computed(() => store.canvasContainerStyle.value)
const canvasLineColor = computed(() => store.canvasLineColor.value)
const cardStyleConfig = computed(() => store.cardStyleConfig.value)
const loadOptions = ref({})

const canvas = useFamilyCanvas(store)
const {
	getCardByUid,
	expandParentFamily,
	closeParentFamily,
	expandChildFamily,
	closeChildFamily,
	switchChildFamily,
} = canvas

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

const {
	onPointerStart,
	onPointerMove,
	onPointerEnd,
	handleMagnifierTap,
	handlerestoreCenter,
} = useCanvasViewport({
	windowWidth: store.windowWidth,
	windowHeight: store.windowHeight,
	canvasWidth,
	canvasHeight,
	offsetX,
	offsetY,
	scale,
	maxScale: 1.35,
	minScale: 0.3,
	padding: 5,
	onViewportChangeEnd: savePageState,
	onViewportScaleChange: savePageState,
})

const memberOps = useFamilyMember(store, canvas)
const {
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
} = memberOps

const privacyOps = useFamilyPrivacy(store)
const {
	loadPrivacySetting,
	handleSubmitCareerVisible,
	handleSubmitPrivacyScope,
	handleSubmitVisibleLevel,
	handleSubmitCareerShareMode,
	openCareerSharePopup,
	handleViewCareer,
	closeCareerSharePopup,
	selectCareerShare,
	previewCareerShare,
	editCareerShare,
	goToCareerShareCreate,
} = privacyOps

const {
	handleToggleParentFamily,
	handleToggleChildFamily,
	handleSwitchChildFamily,
	handleToggleDisplaySiblings,
	handleOpenFamilyView,
	handleOpenPrivacyMenu,
	handleOpenPrivacyPopup,
	handleOpenAddMenu,
	handleViewUserinfo,
} = useFamilyMenu({
	currentSelectCard,
	displaySiblings,
	closeCardMenu,
	switchMenuType,
	setAddFamilyContext,
	resetAddFamilyDraft,
	loadFamilySnapshot,
	loadPrivacySetting,
	expandParentFamily,
	closeParentFamily,
	expandChildFamily,
	closeChildFamily,
	switchChildFamily,
	familyEditPopupVisible,
	familyAddPopupVisible,
	privacyPopupVisible,
})

function getCanvasUserinfo(uid) {
	return getCardUserinfo(uid)
}

function handleCenterCanvas() {
	handlerestoreCenter()
}

function handleSelectCanvas(id) {
	setCanvasStyle(id)
}
function handleSelectCard(id) {
	setCardStyle(id)
}

// ---------------------------
// AI 分身入口（族谱树菜单触发）
// ---------------------------
const avatarEntryPickerVisible = ref(false)
const avatarEntryTargetUid = ref('')
const avatarEntryPickerRef = ref(null)
const aiAvatarChatVisible = ref(false)
const aiAvatarChatId = ref('')
const aiAvatarChatTargetUid = ref('')

function handleOpenAiAvatar() {
	const targetUid = String(currentSelectCard.value?.uid || '').trim()
	avatarEntryTargetUid.value = targetUid
	avatarEntryPickerVisible.value = true
}

function onSelectAvatarEntry(item) {
	avatarEntryPickerVisible.value = false
	if (!item?.avatar_id) return
	aiAvatarChatId.value = String(item.avatar_id || '').trim()
	aiAvatarChatTargetUid.value = String(item.target_uid || avatarEntryTargetUid.value || '').trim()
	aiAvatarChatVisible.value = true
}

/**
 * 刷新当前选中卡片的展开视图
 * 审批操作后后端返回 frontend_action，触发对应方向的重新展开
 */
async function refreshCurrentRelationshipView(selectUid = '', direction = '') {
	const safeUid = String(selectUid || currentSelectCard.value?.uid || '').trim()
	const safeDirection = String(direction || '').trim()
	if (!safeUid) {
		return
	}
	const latestCard = getCardByUid(safeUid)
	const shouldRefreshParent = safeDirection === 'parent' ? Boolean(latestCard?.parentExpandState) : false
	const shouldRefreshChild = safeDirection === 'child' ? Boolean(latestCard?.childExpandState) : false
	if (shouldRefreshParent) {
		closeParentFamily(latestCard)
	}
	if (shouldRefreshChild) {
		closeChildFamily(latestCard)
	}
	const refreshedCard = getCardByUid(safeUid)
	if (shouldRefreshParent) {
		await expandParentFamily(refreshedCard)
	}
	const refreshedCardAfterParent = getCardByUid(safeUid)
	if (shouldRefreshChild) {
		await expandChildFamily(refreshedCardAfterParent)
	}
	const finalCard = getCardByUid(safeUid)
	if (finalCard?.uid) {
		currentSelectCard.value = { ...finalCard }
	}
	if (familyEditPopupVisible.value) {
		await loadFamilySnapshot()
	}
}

async function handleFamilyTreeRefreshEvent(eventData = {}) {
	const normalizedAction = normalizeFamilyTreeRefreshAction(eventData)
	if (!normalizedAction) {
		return
	}
	await refreshCurrentRelationshipView(normalizedAction.uid, normalizedAction.direction)
}

/**
 * 监听隐私设置来源变化，同步到 privacySettingState
 */
watch(
	() => [
		currentSelectCard.value?.uid,
		currentCardUserinfo.value?.privacy_setting?.show_career,
		currentCardUserinfo.value?.privacy_setting?.visible_level,
		currentCardUserinfo.value?.privacy_setting?.share_id,
		currentCardUserinfo.value?.privacy_setting?.default_career,
		currentSelectCard.value?.privacy_setting?.show_career,
		currentSelectCard.value?.privacy_setting?.visible_level,
		currentSelectCard.value?.privacy_setting?.share_id,
		currentSelectCard.value?.privacy_setting?.default_career,
	],
	() => {
			const privacySource = store.currentCareerPrivacySetting.value && typeof store.currentCareerPrivacySetting.value === 'object'
				? store.currentCareerPrivacySetting.value
				: {}
			const current = privacySettingState.value || {}
			privacySettingState.value = {
				show_career: Boolean(privacySource?.show_career ?? true),
				// 卡片快照通常不含拆分维度字段，缺失时保留当前 state 值（以 loadPrivacySetting 拉取为准）
				member_show_career: Boolean(privacySource?.member_show_career ?? current.member_show_career ?? privacySource?.show_career ?? true),
				member_show_userinfo: Boolean(privacySource?.member_show_userinfo ?? current.member_show_userinfo ?? true),
				visible_level: Number(privacySource?.visible_level ?? 99),
				share_id: String(privacySource?.share_id || '').trim(),
				share_title: String(privacySource?.share_title || current.share_title || '').trim(),
				default_career: Boolean(privacySource?.default_career ?? (String(privacySource?.share_id || '').trim() ? false : true)),
			}
		},
		{ immediate: true }
	)

watch(
	() => currentSelectCard.value?.uid,
	uid => {
		getCardUserinfo(uid)
	},
	{ immediate: true }
)

async function initPageData() {
	if (!rootUid.value) {
		return
	}
	syncWindowSize()
	await getUserinfo(rootUid.value)
	const hasPageState = restorePageState()
	if (!restoreCanvasData()) {
		initRootCard()
	}
	if (!hasPageState) {
		restoreCenter()
	}
	savePageState()
}

async function initializeRelationshipTreePage(options = {}) {
	loadOptions.value = options || {}
	syncCurrentMyUid()
	applyRouteParams(loadOptions.value)
	syncWindowSize()
	await initPageData()
}

onLoad(async options => {
	bindFamilyTreeRefresh(handleFamilyTreeRefreshEvent)
	await initializeRelationshipTreePage(options || {})
})

onShow(async () => {
	const previousMyUid = String(store.currentMyUid.value || '').trim()
	syncCurrentMyUid()
	if (String(store.currentMyUid.value || '').trim() !== previousMyUid) {
		await initializeRelationshipTreePage(loadOptions.value)
		return
	}
	if (!rootUid.value) {
		applyRouteParams({})
	}
	await getUserinfo(rootUid.value)
})

onUnload(() => {
	unbindFamilyTreeRefresh(handleFamilyTreeRefreshEvent)
})
</script>

<style scoped>
.tree-page {
	height: 100vh;
	padding: 0;
	overflow: hidden;
	position: relative;
	background:
		radial-gradient(120% 70% at 50% -10%, #fbf7ee 0%, rgba(251, 247, 238, 0) 60%),
		linear-gradient(180deg, #f5efe5 0%, #efe7da 100%);
}

.style-switch-btn {
	width: 86rpx;
	height: 88rpx;
	gap: 4rpx;
	border-top: 1rpx solid var(--vus-hairline);
	color: var(--vus-primary-dark);
	font-size: 21rpx;
	line-height: 1.2;
	align-items: center;
	justify-content: center;
	cursor: pointer;
	transition: transform 0.15s ease;
}

.style-symbol {
	width: 38rpx;
	height: 38rpx;
}
.style-switch-btn:active {
	transform: scale(0.94);
}
</style>
