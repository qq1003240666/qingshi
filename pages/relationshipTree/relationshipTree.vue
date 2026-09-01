<template>
	<view class="tree-page" :style="isStarryMode ? 'background:#050810' : ''">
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
			:active-uid="popupVisible ? String(currentSelectCard.uid || '') : ''"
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

		<FamilyRightMenu
			:visible="popupVisible"
			:menu-type="currentMenuType"
			:card-info="currentSelectCard"
			:userinfo="currentCardUserinfo"
			:display-siblings="displaySiblings"
			:family-snapshot-loading="familySnapshotLoading"
			:parent-family-data="parentFamilyData"
			:child-family-data="childFamilyData"
			:get-userinfo="getCanvasUserinfo"
			:add-family-context="addFamilyContext"
			:add-user-use-tmp="addUserUseTmp"
			:search-id="searchId"
			:search-results="searchResults"
			:add-tmp-user-data="addTmpUserData"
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
			@open-add-menu="handleOpenAddMenu"
			@delete-family-member="handleDeleteFamilyMemberRequest"
			@submit-career-visible="handleSubmitCareerVisible"
			@submit-visible-level="handleSubmitVisibleLevel"
			@submit-career-share-mode="handleSubmitCareerShareMode"
			@open-career-share-picker="openCareerSharePopup"
			@switch-add-user-type="handleSwitchAddUserType"
			@perform-search="handlePerformSearch"
			@update-search-id="handleUpdateSearchId"
			@update-tmp-username="handleUpdateTmpUsername"
			@update-tmp-gender="handleUpdateTmpGender"
			@update-tmp-birthday="handleUpdateTmpBirthday"
			@confirm-formal-user-add="handleConfirmFormalUserAdd"
			@confirm-tmp-user-add="handleConfirmTmpUserAdd"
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

		<AvatarEntryPicker
			ref="avatarEntryPickerRef"
			:visible="avatarEntryPickerVisible"
			:entry="'family_tree'"
			:target-uid="avatarEntryTargetUid"
			@close="avatarEntryPickerVisible = false"
			@select="onSelectAvatarEntry"
		/>

		<experience-login-banner :visible="showExperienceLoginBanner" />
		<AiFloatingAssistant ref="aiFabRef" />
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import FamilyCanvasBoard from './components/FamilyCanvasBoard.vue'
import FamilyCanvasControls from './components/FamilyCanvasControls.vue'
import FamilyRightMenu from './components/FamilyRightMenu.vue'
import CareerSharePopup from './components/CareerSharePopup.vue'
import ReplaceInvitePopup from './components/ReplaceInvitePopup.vue'
import TreeStyleSwitcher from '@/components/tree-style-switcher/tree-style-switcher.vue'
import { useFamilyTreeStore } from './composables/useFamilyTreeStore'
import { useFamilyCanvas } from './composables/useFamilyCanvas'
import { useFamilyViewport } from './composables/useFamilyViewport'
import { useFamilyInteraction } from './composables/useFamilyInteraction'
import { useFamilyMenu } from './composables/useFamilyMenu'
import { useFamilyMember } from './composables/useFamilyMember'
import { useFamilyPrivacy } from './composables/useFamilyPrivacy'
import { bindFamilyTreeRefresh, normalizeFamilyTreeRefreshAction, unbindFamilyTreeRefresh } from './composables/useFamilyRefreshBridge'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'

const store = useFamilyTreeStore()

const aiFabRef = ref(null)

onShow(() => {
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
	addFamilyContext,
	addUserUseTmp,
	searchId,
	searchResults,
	addTmpUserData,
	familySnapshotLoading,
	parentFamilyData,
	childFamilyData,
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

const styleSwitcherVisible = ref(false)

const canvasContainerStyle = computed(() => store.canvasContainerStyle.value)
const canvasLineColor = computed(() => store.canvasLineColor.value)
const cardStyleConfig = computed(() => store.cardStyleConfig.value)
const loadOptions = ref({})

const canvas = useFamilyCanvas(store)
const {
	initRootCard,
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
} = useFamilyViewport({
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
} = memberOps

const privacyOps = useFamilyPrivacy(store)
const {
	loadPrivacySetting,
	handleSubmitCareerVisible,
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
})

const userinfoLoadingUidSet = new Set()

/**
 * 获取画布上卡片的用户信息
 * 处理三种情况：
 * 1. 占位符 uid（5开头）-> 返回占位符用户信息
 * 2. 已缓存 -> 返回缓存数据
 * 3. 未缓存 -> 异步加载，返回空对象（加载完成后响应式更新）
 */
function ensureUserinfoLoaded(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return {}
	}
	if (isGeneratedPlaceholderUid(safeUid)) {
		const placeholderCard = (cardList.value || []).find(item => String(item?.uid || '').trim() === safeUid)
		const isMan = String(placeholderCard?.placeholderRole || '').trim() === 'man'
		return {
			uid: safeUid,
			username: placeholderCard?.username || placeholderCard?.nickname || '未填入',
			nickname: placeholderCard?.nickname || placeholderCard?.username || '未填入',
			gender_index: isMan ? 1 : 2,
			avatar_url: '/static/navigationbar/profile.png',
			manage: false,
		}
	}
	const cachedUser = getCachedUser(safeUid) || {}
	if (cachedUser.uid || userinfoLoadingUidSet.has(safeUid)) {
		return cachedUser
	}
	userinfoLoadingUidSet.add(safeUid)
	getUserinfo(safeUid).finally(() => {
		userinfoLoadingUidSet.delete(safeUid)
	})
	return cachedUser
}

function getCanvasUserinfo(uid) {
	return ensureUserinfoLoaded(uid)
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

function handleOpenAiAvatar() {
	const targetUid = String(currentSelectCard.value?.uid || '').trim()
	avatarEntryTargetUid.value = targetUid
	avatarEntryPickerVisible.value = true
}

function onSelectAvatarEntry(item) {
	avatarEntryPickerVisible.value = false
	if (!item?.avatar_id) return
	uni.navigateTo({
		url: `/pages/aiAvatar/chat?avatar_id=${encodeURIComponent(item.avatar_id)}`,
	})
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
	if (String(currentMenuType.value || '').trim() === 'showFamily') {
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
		privacySettingState.value = {
			show_career: Boolean(privacySource?.show_career ?? true),
			visible_level: Number(privacySource?.visible_level ?? 99),
			share_id: String(privacySource?.share_id || '').trim(),
			default_career: Boolean(privacySource?.default_career ?? (String(privacySource?.share_id || '').trim() ? false : true)),
		}
	},
	{ immediate: true }
)

watch(
	() => currentSelectCard.value?.uid,
	uid => {
		ensureUserinfoLoaded(uid)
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
	background: linear-gradient(180deg, #f5efe5 0%, #efe7da 100%);
}

.style-switch-btn {
	position: fixed;
	right: 24rpx;
	top: 370rpx;
	width: 78rpx;
	height: 78rpx;
	border-radius: 24rpx;
	background: rgba(255, 250, 243, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 12rpx 28rpx rgba(93, 64, 55, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 20;
}
</style>
