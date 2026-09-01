<template>
	<view class="tree-page" :style="isStarryMode ? 'background:#050810' : ''">
		<OrgCanvasBoard
			:canvas-container-style="canvasContainerStyle"
			:starry-bg-src="isStarryMode ? starryBgSrc : ''"
			:card-list="cardList"
			:line-list="lineList"
			:dragging-cards="draggingCards"
			:canvas-width="canvasWidth"
			:canvas-height="canvasHeight"
			:line-color="canvasLineColor"
			:scale="scale"
			:offset-x="offsetX"
			:offset-y="offsetY"
			:get-userinfo="getCanvasUserinfo"
			:card-style-config="cardStyleConfig"
			:active-node-id="popupVisible ? String(currentSelectCard.node_id || '') : ''"
			:on-pointer-start="onPointerStart"
			:on-pointer-move="onPointerMove"
			:on-pointer-end="onPointerEnd"
			:on-card-press-start="handleCardPressStart"
			:on-card-press-move="handleCardPressMove"
			:on-card-press-end="handleCardPressEnd"
		/>

		<FamilyCanvasControls @zoom-out="handleMagnifierTap('small')" @center="handleCenterCanvas" @zoom-in="handleMagnifierTap('big')" />

		<view class="style-switch-btn" @click="styleSwitcherVisible = true">
			<uni-icons type="color-filled" size="22" color="#7b5636"></uni-icons>
		</view>

		<view v-if="orgProfile.org_name" class="org-badge" @click.stop="openOrgInfoPopup">
			<image class="org-badge-avatar" :src="orgProfile.avatar || '/static/navigationbar/profile.png'" mode="aspectFill"></image>
			<text class="org-badge-title">{{ orgProfile.org_name }}</text>
		</view>

		<OrganizationInfoDialog
			:visible="orgInfoPopupVisible"
			:org-data="orgProfile"
			:event-count="Number(orgEventCount || 0)"
			:default-avatar="'/static/navigationbar/profile.png'"
			:show-view-tree-button="false"
			:save-org-info="handleSaveTreeOrgInfo"
			:view-career="handleOpenOrganizationCareerFromPopup"
			:delete-org="null"
			@close="closeOrgInfoPopup"
		/>

		<view v-if="memberTagPickerVisible" class="org-info-mask" @click="closeMemberTagPicker">
			<view class="member-tag-dialog" @click.stop>
				<view class="member-tag-head">
					<view class="member-tag-member-hero">
						<image class="member-tag-member-avatar" :src="memberTagPickerAvatar" mode="aspectFill"></image>
						<view class="member-tag-head-copy">
							<text class="member-tag-title">{{ getMemberTagPickerDisplayName() }}</text>
							<text class="member-tag-subtitle">选择合适的成员标签，便于在组织关系树中快速识别身份。</text>
						</view>
					</view>
					<view class="org-info-close" @click="closeMemberTagPicker">×</view>
				</view>
				<view class="member-tag-current-row">
					<text class="org-info-label">当前标签</text>
					<text class="org-info-value">{{ memberTagCurrentTag || '未设置' }}</text>
				</view>
				<input v-model="memberTagSearchKeyword" class="member-tag-search-input" type="text" maxlength="20" placeholder="输入成员标签搜索" />
				<scroll-view class="member-tag-scroll" scroll-y>
					<view v-if="filteredMemberTagOptionList.length" class="member-tag-option-list">
						<view
							v-for="tag in filteredMemberTagOptionList"
							:key="tag"
							class="member-tag-option"
							:class="{ active: memberTagCurrentTag === tag, disabled: memberTagSaving }"
							@click="handleSelectMemberTag(tag)"
						>
							<text class="member-tag-option-text">{{ tag }}</text>
							<text v-if="memberTagCurrentTag === tag" class="member-tag-option-check">已选择</text>
						</view>
					</view>
					<view v-else class="member-tag-empty">没有匹配的成员标签</view>
				</scroll-view>
				<view class="member-tag-footer">
					<view class="org-info-btn light" :class="{ disabled: memberTagSaving || !memberTagCurrentTag }" @click="handleSelectMemberTag('')">清除标签</view>
					<view class="org-info-btn secondary" :class="{ disabled: memberTagSaving }" @click="closeMemberTagPicker">取消</view>
				</view>
			</view>
		</view>

		<OrgRightMenu
			:visible="popupVisible"
			:menu-type="currentMenuType"
			:selected-node="currentSelectCard"
			:org-profile="orgProfile"
			:selected-node-has-children="Boolean(currentSelectCard.has_child_branch)"
			:selected-node-parent-exists="Boolean(currentSelectCard.has_parent_branch)"
			:selected-node-parent-expanded="selectedNodeParentExpanded"
			:selected-node-child-expanded="selectedNodeChildExpanded"
			:can-manage-selected-node="canManageSelectedNode"
			:show-view-userinfo-button="showViewUserinfoButton"
			:show-view-career-button="showViewCareerButton"
			:privacy-setting-loading="privacySettingLoading"
			:selected-detail-visible-to-guest="selectedDetailVisibleToGuest"
			:selected-detail-visible-to-members="selectedDetailVisibleToMembers"
			:selected-career-visible-to-guest="selectedCareerVisibleToGuest"
			:selected-career-visible-to-members="selectedCareerVisibleToMembers"
			:career-share-mode="careerShareMode"
			:selected-career-share-id="selectedCareerShareId"
			:selected-career-share-title="selectedCareerShareTitle"
			:layer-manage-loading="layerManageLoading"
			:parent-layer-manage-list="parentLayerManageList"
			:child-layer-manage-list="childLayerManageList"
			:layer-editor-direction="layerEditorDirection"
			:layer-editor-mode="layerEditorMode"
			:creating-layer="creatingLayer"
			:parent-layer-selected-label="parentLayerSelectedLabel"
			:child-layer-selected-label="childLayerSelectedLabel"
			:add-user-use-tmp="addUserUseTmp"
			:search-id="searchId"
			:search-results="searchResults"
			:add-tmp-user-data="addTmpUserData"
			:get-userinfo="getCanvasUserinfo"
			@close="closeCardMenu"
			@back="handleMenuBack"
			@copy-member-uid="copyMemberUid"
			@toggle-parent-branch="handleToggleParentBranch"
			@toggle-child-branch="handleToggleChildBranch"
			@view-member-userinfo="handleViewUserinfo"
		@view-career="handleViewCareer"
		@open-ai-avatar="handleOpenAiAvatar"
		@open-org-privacy-setting="handleOpenOrgPrivacySetting"
			@submit-org-detail-guest-visible="handleSubmitOrgDetailGuestVisible"
			@submit-org-detail-member-visible="handleSubmitOrgDetailMemberVisible"
			@submit-org-career-guest-visible="handleSubmitOrgCareerGuestVisible"
			@submit-org-career-member-visible="handleSubmitOrgCareerMemberVisible"
			@submit-org-career-share-mode="handleSubmitOrgCareerShareMode"
			@open-org-career-share-picker="openCareerSharePopup"
			@open-org-tag-setting="handleOpenOrgTagSetting"
			@open-relation-menu="handleOpenRelationMenu"
			@open-create-parent-layer="handleOpenCreateLayer"
			@open-create-child-layer="handleOpenCreateLayer"
			@start-edit-layer="handleStartEditLayer"
			@delete-layer="handleDeleteLayer"
			@open-layer-user-picker="handleOpenLayerUserPicker"
			@submit-layer="handleSubmitLayer"
			@switch-add-user-type="handleSwitchAddUserType"
			@perform-search="handlePerformSearch"
			@update-search-id="handleUpdateSearchId"
			@update-tmp-username="handleUpdateTmpUsername"
			@update-tmp-gender="handleUpdateTmpGender"
			@update-tmp-birthday="handleUpdateTmpBirthday"
			@confirm-formal-user-add="handleConfirmFormalUserAdd"
			@confirm-tmp-user-add="handleConfirmTmpUserAdd"
			@delete-relation-member="handleDeleteRelationMemberRequest"
		/>

		<user-picker-popup
			@update:visible="handleLayerUserPickerVisibleChange"
			:visible="layerUserPickerVisible"
			:title="layerUserPickerTitle"
			:selected-uids="layerUserPickerSelectedUids"
			:locked-uids="layerUserPickerLockedUids"
			@confirm="handleLayerUserPickerConfirm"
		/>

		<view v-if="careerSharePopupVisible" class="org-info-mask" @click="closeCareerSharePopup">
			<view class="share-popup-dialog" @click.stop>
				<view class="share-popup-header">
					<text class="share-popup-title">选择组织生涯分享</text>
					<view class="share-popup-close" @click="closeCareerSharePopup">×</view>
				</view>
				<view class="share-popup-tabs">
					<view class="share-popup-tab" :class="{ active: careerSharePopupTab === 0 }" @click="careerSharePopupTab = 0">已有分享</view>
					<view class="share-popup-tab" :class="{ active: careerSharePopupTab === 1 }" @click="careerSharePopupTab = 1">新建分享</view>
				</view>
				<view v-if="careerSharePopupTab === 0" class="share-list-container">
					<view v-if="careerShareListLoading" class="share-list-status">加载中...</view>
					<view v-else-if="careerShareList.length === 0" class="share-list-status">暂无可选分享</view>
					<view v-else class="share-list">
						<view v-for="item in careerShareList" :key="item.share_id" class="share-card">
							<view class="share-card-info">
								<text class="share-card-title">{{ item.title || '未命名分享' }}</text>
								<text class="share-card-meta">{{ (item.event_ids && item.event_ids.length) || 0 }} 条事件</text>
							</view>
							<view class="share-card-actions">
								<view class="share-card-btn view" @click="previewCareerShare(item)">预览</view>
								<view class="share-card-btn select" @click="selectCareerShare(item)">选择</view>
								<view class="share-card-btn edit" @click="editCareerShare(item.share_id)">编辑</view>
							</view>
						</view>
					</view>
				</view>
				<view v-if="careerSharePopupTab === 1" class="share-create-entry">
					<text class="share-create-desc">如果当前没有合适的分享，可以先去创建一条新的生涯分享，再返回这里设置给组织成员查看。</text>
					<view class="share-create-btn" @click="goToCareerShareCreate">去创建生涯分享</view>
				</view>
			</view>
		</view>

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
		entry="org_tree"
		:target-uid="avatarEntryTargetUid"
		:org-id="orgId"
		@close="avatarEntryPickerVisible = false"
		@select="onSelectAvatarEntry"
	/>
	<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import FamilyCanvasControls from '../../../relationshipTree/components/FamilyCanvasControls.vue'
import { useFamilyInteraction } from '../../../relationshipTree/composables/useFamilyInteraction'
import { useFamilyViewport } from '../../../relationshipTree/composables/useFamilyViewport'
import TreeStyleSwitcher from '@/components/tree-style-switcher/tree-style-switcher.vue'
import { CANVAS_STYLE_PRESETS, CARD_STYLE_PRESETS, DEFAULT_CANVAS_STYLE_ID, DEFAULT_CARD_STYLE_ID, STARRY_STYLE_ID, generateStarryBgImage } from '@/components/tree-style-switcher/stylePresets'
import OrganizationInfoDialog from '@/pages/discover/organization/components/OrganizationInfoDialog.vue'
import OrgCanvasBoard from './components/OrgCanvasBoard.vue'
import OrgRightMenu from './components/OrgRightMenu.vue'
import AvatarEntryPicker from '@/components/AvatarEntryPicker/AvatarEntryPicker.vue'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import { cacheOrgInfo, getOrgInfo } from '@/utils/orgCache'
import { httpRequest } from '@/utils/request'
import {
	requestAddOrganizationRelationMember,
	requestCreateOrganizationRelationLayer,
	requestEditOrganizationMemberPrivacySetting,
	requestEditOrganizationMemberTag,
	requestDeleteOrganizationRelationLayer,
	requestGetOrganizationDetail,
	requestGetOrganizationMemberPrivacySetting,
	requestEditOrganizationRelationLayer,
	requestGetOrganizationRelationLayers,
	requestGetOrganizationTreeBranch,
	requestSendDeleteOrganizationRelationMember,
} from '../adapters/organizationApi'
import { getCachedUser, getUserinfo, getUserinfoBySelect, searchCachedUsers } from '@/utils/userCache'
import { saveOrganizationInfo } from '../services/orgProfileEditor'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const ORGANIZATION_TREE_REFRESH_EVENT = 'organization-tree-refresh'

const CARD_WIDTH = 90
const CARD_HEIGHT = 160
const CARD_GAP_X = 52
const CARD_GAP_Y = 26
const EXPAND_HORIZONTAL_GAP = 32
const EXPAND_LEVEL_GAP = 180
const CANVAS_WIDTH_VALUE = 2200
const CANVAS_HEIGHT_VALUE = 3200
const ORG_TREE_STORAGE_KEYS = {
	cardList: 'organization-tree-card-list-v2',
	lineList: 'organization-tree-line-list-v2',
}
const ORG_TREE_STATE_STORAGE_KEY = 'organization-tree-state-v2'

const orgId = ref('')
const orgProfile = ref({})
const windowWidth = ref(375)
const windowHeight = ref(667)
const canvasWidth = ref(CANVAS_WIDTH_VALUE)
const canvasHeight = ref(CANVAS_HEIGHT_VALUE)
const offsetX = ref(0)
const offsetY = ref(0)
const scale = ref(1)

const treeList = ref([])
const cardList = ref([])
const lineList = ref([])
const popupVisible = ref(false)
const currentMenuType = ref('menu')
const currentSelectCard = ref({})
const currentTreeMode = ref('root')
const currentTreeFocusUid = ref('')

const layerManageLoading = ref(false)
const parentLayerManageList = ref([])
const childLayerManageList = ref([])
const layerEditorDirection = ref('parent')
const relationAddZone = ref('parent')
const relationAddSlot = ref('parent')
const layerEditorMode = ref('create')
const editingLayerId = ref('')
const creatingLayer = ref(false)
const parentLayerSelectedUids = ref([])
const childLayerSelectedUids = ref([])
const addUserUseTmp = ref(false)
const searchId = ref('')
const searchResults = ref([])
const addTmpUserData = ref({ username: '', gender_index: 1, birthday: '' })
const layerUserPickerVisible = ref(false)
const layerUserPickerTarget = ref('parent')
const orgInfoPopupVisible = ref(false)
const orgEventCount = ref(0)
const memberTagPickerVisible = ref(false)
const memberTagSaving = ref(false)
const memberTagPickerUid = ref('')
const memberTagCurrentTag = ref('')
const memberTagOptionList = ref([])
const memberTagSearchKeyword = ref('')
const privacySettingLoading = ref(false)
const privacySettingState = ref({
	guest_show_userinfo: true,
	member_show_userinfo: true,
	guest_show_career: true,
	member_show_career: true,
	default_career: true,
	share_id: '',
	passwd: '',
})
const careerSharePopupVisible = ref(false)
const careerSharePopupTab = ref(0)
const careerShareList = ref([])
const careerShareListLoading = ref(false)
const styleSwitcherVisible = ref(false)
const canvasStyleId = ref(DEFAULT_CANVAS_STYLE_ID)
const cardStyleId = ref(DEFAULT_CARD_STYLE_ID)
const starryBgSrc = ref('')

function refreshStarryBg() {
	starryBgSrc.value = generateStarryBgImage(canvasWidth.value, canvasHeight.value)
}

const canvasStylePresets = CANVAS_STYLE_PRESETS
const cardStylePresets = CARD_STYLE_PRESETS
const currentCanvasPreset = computed(() => CANVAS_STYLE_PRESETS.find(item => item.id === canvasStyleId.value) || CANVAS_STYLE_PRESETS[0])
const currentCardPreset = computed(() => CARD_STYLE_PRESETS.find(item => item.id === cardStyleId.value) || CARD_STYLE_PRESETS[0])
// 画布容器样式：星空模式下仅设置深空底色，星星/星云通过 <image> 子元素渲染
const canvasContainerStyle = computed(() => {
	return { ...(currentCanvasPreset.value?.canvas || {}) }
})
const isStarryMode = computed(() => canvasStyleId.value === STARRY_STYLE_ID)
const canvasLineColor = computed(() => currentCanvasPreset.value?.lineColor || '#a5845d')
const cardStyleConfig = computed(() => currentCardPreset.value?.card || {})

const treeModeLabel = computed(() => {
	if (currentTreeMode.value === 'children') {
		return '当前查看：下级关系树'
	}
	if (currentTreeMode.value === 'parent_preview') {
		return '当前查看：上级关系树'
	}
	return '当前查看：完整关系树'
})
const filteredMemberTagOptionList = computed(() => {
	const keyword = String(memberTagSearchKeyword.value || '').trim().toLowerCase()
	const optionList = Array.isArray(memberTagOptionList.value) ? memberTagOptionList.value : []
	if (!keyword) {
		return optionList
	}
	return optionList.filter(tag => String(tag || '').toLowerCase().includes(keyword))
})
const memberTagPickerAvatar = computed(() => {
	const selectedUid = String(memberTagPickerUid.value || '').trim()
	if (!selectedUid) {
		return '/static/navigationbar/profile.png'
	}
	const userinfo = getCachedUser(selectedUid) || {}
	return String(userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || '/static/navigationbar/profile.png').trim() || '/static/navigationbar/profile.png'
})
const canManageSelectedNode = computed(() => Boolean(currentSelectCard.value?.can_manage_member))
const currentOrgMemberPrivacySetting = computed(() => {
	const privacySetting = currentSelectCard.value?.privacy_setting
	if (privacySetting && typeof privacySetting === 'object') {
		return privacySetting
	}
	return {}
})
const selectedDetailVisibleToGuest = computed(() => Boolean(privacySettingState.value?.guest_show_userinfo ?? true))
const selectedDetailVisibleToMembers = computed(() => Boolean(privacySettingState.value?.member_show_userinfo ?? true))
const selectedCareerVisibleToGuest = computed(() => Boolean(privacySettingState.value?.guest_show_career ?? true))
const selectedCareerVisibleToMembers = computed(() => Boolean(privacySettingState.value?.member_show_career ?? true))
const careerShareMode = computed(() => Boolean(privacySettingState.value?.default_career ?? true) ? 'all' : 'selected')
const selectedCareerShareId = computed(() => String(privacySettingState.value?.share_id || '').trim())
const selectedCareerShareTitle = computed(() => {
	const matchedItem = careerShareList.value.find(item => String(item?.share_id || '').trim() === selectedCareerShareId.value)
	if (matchedItem) {
		return String(matchedItem.title || '').trim() || selectedCareerShareId.value
	}
	return selectedCareerShareId.value
})
const showViewUserinfoButton = computed(() => {
	if (canManageSelectedNode.value) {
		return true
	}
	if (orgProfile.value?.is_member) {
		return Boolean(currentOrgMemberPrivacySetting.value?.member_show_userinfo ?? true)
	}
	return Boolean(currentOrgMemberPrivacySetting.value?.guest_show_userinfo ?? true)
})
const showViewCareerButton = computed(() => {
	if (canManageSelectedNode.value) {
		return true
	}
	if (orgProfile.value?.is_member) {
		return Boolean(currentOrgMemberPrivacySetting.value?.member_show_career ?? true)
	}
	return Boolean(currentOrgMemberPrivacySetting.value?.guest_show_career ?? true)
})

const selectedNodeParentExpanded = computed(() => Boolean(currentSelectCard.value?.parentExpandState))
const selectedNodeChildExpanded = computed(() => Boolean(currentSelectCard.value?.childExpandState))

const parentLayerSelectedLabel = computed(() => buildUserLabel(parentLayerSelectedUids.value))
const childLayerSelectedLabel = computed(() => buildUserLabel(childLayerSelectedUids.value))
const layerUserPickerTitle = computed(() => layerUserPickerTarget.value === 'parent' ? '选择上级成员' : '选择下级成员')
const layerUserPickerSelectedUids = computed(() => layerUserPickerTarget.value === 'parent' ? parentLayerSelectedUids.value : childLayerSelectedUids.value)
const layerUserPickerLockedUids = computed(() => {
	const currentUid = String(currentSelectCard.value?.member_uid || '').trim()
	if (!currentUid) {
		return []
	}
	if (layerUserPickerTarget.value === 'parent' && layerEditorDirection.value === 'child') {
		return [currentUid]
	}
	if (layerUserPickerTarget.value === 'child' && layerEditorDirection.value === 'parent') {
		return [currentUid]
	}
	return []
})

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
	checkBoundaries,
	onPointerStart,
	onPointerMove,
	onPointerEnd,
	handleMagnifierTap,
	handlerestoreCenter,
} = useFamilyViewport({
	windowWidth,
	windowHeight,
	canvasWidth,
	canvasHeight,
	offsetX,
	offsetY,
	scale,
	maxScale: 1.35,
	minScale: 0.3,
	padding: 5,
})

watch(cardList, () => {
	const selectedUid = String(currentSelectCard.value?.node_id || '').trim()
	if (!selectedUid) {
		return
	}
	const nextSelected = cardList.value.find(item => String(item.node_id || '').trim() === selectedUid)
	if (nextSelected) {
		currentSelectCard.value = nextSelected
	}
})

watch(
	() => [
		currentSelectCard.value?.node_id,
		currentSelectCard.value?.privacy_setting?.guest_show_userinfo,
		currentSelectCard.value?.privacy_setting?.member_show_userinfo,
		currentSelectCard.value?.privacy_setting?.guest_show_career,
		currentSelectCard.value?.privacy_setting?.member_show_career,
		currentSelectCard.value?.privacy_setting?.share_id,
		currentSelectCard.value?.privacy_setting?.passwd,
		currentSelectCard.value?.privacy_setting?.default_career,
	],
	() => {
		privacySettingState.value = normalizeOrgMemberPrivacyState(currentOrgMemberPrivacySetting.value)
	},
	{ immediate: true }
)

onLoad((options = {}) => {
	orgId.value = String(options.org_id || '').trim()
	orgInfoPopupVisible.value = false
	uni.$off(ORGANIZATION_TREE_REFRESH_EVENT, handleOrganizationTreeRefreshEvent)
	uni.$on(ORGANIZATION_TREE_REFRESH_EVENT, handleOrganizationTreeRefreshEvent)
	syncWindowSize()
	if (!orgId.value) {
		uni.showToast({ title: '请选择一个组织节点', icon: 'none' })
		setTimeout(() => {
			uni.navigateBack({ delta: 1 })
		}, 500)
		return
	}
	loadOrganizationTreePage()
})

onShow(() => {
	orgInfoPopupVisible.value = false
	if (canvasStyleId.value === STARRY_STYLE_ID) refreshStarryBg()
	if (orgId.value) {
		loadOrganizationDetail(false)
	}
})

onUnload(() => {
	uni.$off(ORGANIZATION_TREE_REFRESH_EVENT, handleOrganizationTreeRefreshEvent)
})

function syncWindowSize() {
	const info = uni.getSystemInfoSync()
	windowWidth.value = Number(info.windowWidth || 375)
	windowHeight.value = Number(info.windowHeight || 667)
	canvasWidth.value = CANVAS_WIDTH_VALUE
	canvasHeight.value = CANVAS_HEIGHT_VALUE
}

function handleCenterCanvas() {
	handlerestoreCenter()
}

function centerCardInViewport(cardInfo = {}) {
	const cardCenterX = Number(cardInfo.x || 0) + CARD_WIDTH / 2
	const cardCenterY = Number(cardInfo.y || 0) + CARD_HEIGHT / 2
	const nextOffsetX = Number(windowWidth.value || 0) / 2 - cardCenterX * Number(scale.value || 1)
	const nextOffsetY = Number(windowHeight.value || 0) / 2 - cardCenterY * Number(scale.value || 1)
	const constrained = checkBoundaries(nextOffsetX, nextOffsetY)
	offsetX.value = constrained.offsetX
	offsetY.value = constrained.offsetY
}

function getRootAnchorPosition() {
	return {
		x: Math.round(Number(canvasWidth.value || CANVAS_WIDTH_VALUE) / 2 - CARD_WIDTH / 2),
		y: Math.round(Number(canvasHeight.value || CANVAS_HEIGHT_VALUE) / 2 - CARD_HEIGHT / 2),
	}
}

function normalizeCanvasCardSemantics(cardItems = []) {
	const safeCardList = Array.isArray(cardItems) ? cardItems : []
	const rootNodeId = String(orgProfile.value.root_node_id || '').trim()
	if (!safeCardList.length) {
		return []
	}
	let shiftX = 0
	let shiftY = 0
	if (rootNodeId) {
		const rootCard = safeCardList.find(item => String(item?.node_id || item?.uid || '').trim() === rootNodeId)
		if (rootCard) {
			const anchorPosition = getRootAnchorPosition()
			shiftX = anchorPosition.x - Math.round(Number(rootCard.x || 0))
			shiftY = anchorPosition.y - Math.round(Number(rootCard.y || 0))
		}
	}
	return safeCardList.map(cardItem => {
		const currentNodeId = String(cardItem?.node_id || cardItem?.uid || '').trim()
		const isCenterRoot = Boolean(rootNodeId && currentNodeId === rootNodeId)
		return {
			...cardItem,
			uid: currentNodeId,
			x: Math.round(Number(cardItem?.x || 0) + shiftX),
			y: Math.round(Number(cardItem?.y || 0) + shiftY),
			root: isCenterRoot,
			isRoot: isCenterRoot,
			isEntry: isCenterRoot,
			lastExpandDirection: String(cardItem?.lastExpandDirection || (isCenterRoot ? 'root' : 'parent')).trim() || (isCenterRoot ? 'root' : 'parent'),
		}
	})
}

function buildScopedStorageKey(prefix = '') {
	return `${String(prefix || '').trim()}:${String(orgId.value || '').trim() || 'anonymous'}`
}

function getCardStorageKey() {
	return buildScopedStorageKey(ORG_TREE_STORAGE_KEYS.cardList)
}

function getLineStorageKey() {
	return buildScopedStorageKey(ORG_TREE_STORAGE_KEYS.lineList)
}

function getStateStorageKey() {
	return buildScopedStorageKey(ORG_TREE_STATE_STORAGE_KEY)
}

function saveCanvasData() {
	const safeOrgId = String(orgId.value || '').trim()
	if (!safeOrgId) {
		return
	}
	uni.setStorageSync(getCardStorageKey(), cardList.value)
	uni.setStorageSync(getLineStorageKey(), lineList.value)
}

function restoreCanvasData() {
	const nextCardList = uni.getStorageSync(getCardStorageKey())
	const nextLineList = uni.getStorageSync(getLineStorageKey())
	if (!Array.isArray(nextCardList) || !nextCardList.length) {
		return false
	}
	cardList.value = nextCardList
	lineList.value = Array.isArray(nextLineList) ? nextLineList : []
	return true
}

function savePageState() {
	uni.setStorageSync(getStateStorageKey(), {
		offsetX: offsetX.value,
		offsetY: offsetY.value,
		scale: scale.value,
		canvasStyleId: canvasStyleId.value,
		cardStyleId: cardStyleId.value,
		currentTreeMode: String(currentTreeMode.value || 'root').trim() || 'root',
		currentTreeFocusUid: String(currentTreeFocusUid.value || '').trim(),
	})
}

function restorePageState() {
	const state = uni.getStorageSync(getStateStorageKey())
	if (!state || typeof state !== 'object') {
		return false
	}
	offsetX.value = Number(state.offsetX ?? offsetX.value)
	offsetY.value = Number(state.offsetY ?? offsetY.value)
	scale.value = Number(state.scale || 1)
	const nextCanvasStyleId = String(state.canvasStyleId || '').trim()
	const nextCardStyleId = String(state.cardStyleId || '').trim()
	if (nextCanvasStyleId && CANVAS_STYLE_PRESETS.some(item => item.id === nextCanvasStyleId)) {
		canvasStyleId.value = nextCanvasStyleId
	}
	if (nextCardStyleId && CARD_STYLE_PRESETS.some(item => item.id === nextCardStyleId)) {
		cardStyleId.value = nextCardStyleId
	}
	currentTreeMode.value = String(state.currentTreeMode || currentTreeMode.value || 'root').trim() || 'root'
	currentTreeFocusUid.value = String(state.currentTreeFocusUid || currentTreeFocusUid.value || '').trim()
	return true
}

function handleSelectCanvas(id) {
	const safeId = String(id || '').trim()
	if (!safeId || !CANVAS_STYLE_PRESETS.some(item => item.id === safeId)) {
		return
	}
	canvasStyleId.value = safeId
	if (safeId === STARRY_STYLE_ID) refreshStarryBg()
	savePageState()
}

function handleSelectCard(id) {
	const safeId = String(id || '').trim()
	if (!safeId || !CARD_STYLE_PRESETS.some(item => item.id === safeId)) {
		return
	}
	cardStyleId.value = safeId
	savePageState()
}

function getSavedCanvasCardList() {
	const savedValue = uni.getStorageSync(getCardStorageKey())
	return Array.isArray(savedValue) ? savedValue : []
}

function applySavedCanvasPositions(cardItems = []) {
	const savedCardList = getSavedCanvasCardList()
	const savedPositionMap = {}
	;(savedCardList || []).forEach(cardItem => {
		const uid = String(cardItem?.uid || cardItem?.node_id || '').trim()
		if (!uid) {
			return
		}
		savedPositionMap[uid] = {
			x: Number(cardItem.x || 0),
			y: Number(cardItem.y || 0),
		}
	})
	;(Array.isArray(cardItems) ? cardItems : []).forEach(cardItem => {
		const uid = String(cardItem?.uid || cardItem?.node_id || '').trim()
		const savedPosition = savedPositionMap[uid]
		if (!uid || !savedPosition || typeof savedPosition !== 'object') {
			return
		}
		cardItem.x = Number(savedPosition.x || 0)
		cardItem.y = Number(savedPosition.y || 0)
	})
}

async function loadOrganizationTreePage() {
	const hasPageState = restorePageState()
	const hasCanvasData = restoreCanvasData()
	await loadOrganizationDetail(false)
	if (hasCanvasData) {
		cardList.value = normalizeCanvasCardSemantics(cardList.value)
		await warmTreeUserinfoCache(cardList.value)
		if (!hasPageState) {
			handleCenterCanvas()
		}
		saveCanvasData()
		savePageState()
		return
	}
	await loadOrganizationTree('root')
	if (!hasPageState) {
		handleCenterCanvas()
	}
	savePageState()
}

function buildUserLabel(uidList = []) {
	const safeList = Array.isArray(uidList) ? uidList : []
	if (!safeList.length) {
		return '未选择成员'
	}
	return safeList.map(uid => {
		const userinfo = getCachedUser(uid) || {}
		return String(userinfo.nickname || userinfo.username || uid).trim()
	}).join('、')
}

function getCanvasUserinfo(uid) {
	const safeUid = String(uid || '').trim()
	const cachedUserinfo = getCachedUser(safeUid) || {}
	if (safeUid && safeUid === String(uni.getStorageSync('myUid') || '').trim()) {
		return {
			...cachedUserinfo,
			manage: true,
		}
	}
	return cachedUserinfo
}

function updateSearchID(event) {
	return event?.detail?.value ?? event?.target?.value ?? ''
}

function handleSwitchAddUserType(type) {
	addUserUseTmp.value = type === 'tmp'
	searchResults.value = []
}

function handleUpdateSearchId(value) {
	searchId.value = String(value || '').trim()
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

function resetAddRelationDraft() {
	searchId.value = ''
	searchResults.value = []
	addUserUseTmp.value = false
	addTmpUserData.value = { username: '', gender_index: 1, birthday: '' }
}

async function handlePerformSearch() {
	searchResults.value = []
	const keyword = String(searchId.value || '').trim()
	if (!keyword) {
		uni.showToast({ title: '请输入手机号或 UID 进行搜索', icon: 'none' })
		return
	}
	const currentUid = String(currentSelectCard.value?.member_uid || currentSelectCard.value?.node_id || '').trim()
	const cachedList = searchCachedUsers(keyword, { includeMode: 'all', excludeUids: [currentUid] })
	if (cachedList.length) {
		searchResults.value = cachedList.slice(0, 8)
		return
	}
	const isPhone = /^1[0-9]{10}$/.test(keyword)
	const selectType = isPhone ? 'phone' : 'uid'
	const userinfo = await getUserinfoBySelect(selectType, keyword, true)
	if (!userinfo?.uid || String(userinfo.uid || '').trim() === currentUid) {
		uni.showToast({ title: '未找到可添加的成员', icon: 'none' })
		return
	}
	searchResults.value = [userinfo]
}

function buildAddRelationPayload(basePayload = {}) {
	const anchorUid = String(currentSelectCard.value?.member_uid || currentSelectCard.value?.node_id || '').trim()
	return {
		org_id: String(orgId.value || '').trim(),
		anchor_uid: anchorUid,
		from_uid: anchorUid,
		direction: String(layerEditorDirection.value || 'parent').trim(),
		relation_zone: String(relationAddZone.value || 'parent').trim(),
		relation_slot: String(relationAddSlot.value || 'parent').trim(),
		...basePayload,
	}
}

async function submitAddOrganizationRelation(payload = {}) {
	const response = await requestAddOrganizationRelationMember(payload)
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '添加组织成员失败', icon: 'none' })
		return false
	}
	uni.$emit('sendMessageAddList')
	uni.showToast({ title: response?.message || '已发送添加申请', icon: 'success' })
	closeCardMenu()
	return true
	}

async function handleConfirmFormalUserAdd(uid) {
	const targetUid = String(uid || '').trim()
	if (!targetUid) {
		return
	}
	await submitAddOrganizationRelation(buildAddRelationPayload({
		add_user_status: 'created',
		add_user_uid: targetUid,
	}))
}

async function handleConfirmTmpUserAdd() {
	if (!String(addTmpUserData.value.username || '').trim() || !String(addTmpUserData.value.birthday || '').trim()) {
		uni.showToast({ title: '请完整填写虚拟成员姓名和生日', icon: 'none' })
		return
	}
	await submitAddOrganizationRelation(buildAddRelationPayload({
		add_user_status: 'tmp',
		tmp_user_data: {
			username: String(addTmpUserData.value.username || '').trim(),
			gender_index: Number(addTmpUserData.value.gender_index || 1),
			birthday: String(addTmpUserData.value.birthday || '').trim(),
		},
	}))
}

async function handleDeleteRelationMemberRequest(context = {}) {
	const targetUid = String(context?.uid || '').trim()
	if (!targetUid) {
		return
	}
	const confirmed = await new Promise(resolve => {
		uni.showModal({
			title: '删除组织成员',
			content: '删除后会移除当前组织关系中的该成员连接，是否继续？',
			confirmText: '确认删除',
			cancelText: '取消',
			success: res => resolve(!!res.confirm),
			fail: () => resolve(false),
		})
	})
	if (!confirmed) {
		return
	}
	const anchorUid = String(currentSelectCard.value?.member_uid || currentSelectCard.value?.node_id || '').trim()
	const response = await requestSendDeleteOrganizationRelationMember({
		org_id: String(orgId.value || '').trim(),
		anchor_uid: anchorUid,
		from_uid: anchorUid,
		delete_uid: targetUid,
		target_uid: targetUid,
		layer_id: String(context?.layer_id || '').trim(),
		direction: String(context?.direction || '').trim(),
		role: String(context?.role || '').trim(),
	})
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '删除组织成员失败', icon: 'none' })
		return
	}
	uni.$emit('sendMessageAddList')
	uni.showToast({ title: response?.message || '已发送删除申请', icon: 'success' })
}

function normalizeOrganizationTreeRefreshAction(frontendAction = {}) {
	if (!frontendAction || typeof frontendAction !== 'object') {
		return null
	}
	if (String(frontendAction.type || '').trim() !== 'refresh_organization_tree') {
		return null
	}
	const nextOrgId = String(frontendAction.org_id || '').trim()
	if (!nextOrgId) {
		return null
	}
	return {
		org_id: nextOrgId,
		anchor_uid: String(frontendAction.anchor_uid || '').trim(),
		direction: String(frontendAction.direction || '').trim(),
	}
}

function emitOrganizationTreeRefresh(frontendAction = {}) {
	const normalizedAction = normalizeOrganizationTreeRefreshAction(frontendAction)
	if (!normalizedAction) {
		return false
	}
	uni.$emit(ORGANIZATION_TREE_REFRESH_EVENT, normalizedAction)
	return true
}

async function handleOrganizationTreeRefreshEvent(eventData = {}) {
	const normalizedAction = normalizeOrganizationTreeRefreshAction(eventData)
	if (!normalizedAction || normalizedAction.org_id !== String(orgId.value || '').trim()) {
		return
	}
	await loadOrganizationTree(currentTreeMode.value, currentTreeFocusUid.value)
	if (String(currentMenuType.value || '').trim() === 'manageLayers') {
		await loadLayerManageList()
	}
	if (popupVisible.value) {
		const focusUid = normalizedAction.anchor_uid || String(currentSelectCard.value?.member_uid || currentSelectCard.value?.node_id || '').trim()
		if (focusUid) {
			const refreshedCard = cardList.value.find(item => String(item?.member_uid || item?.node_id || '').trim() === focusUid)
			if (refreshedCard) {
				currentSelectCard.value = { ...refreshedCard }
			}
		}
	}
}


async function openOrgInfoPopup() {
	orgInfoPopupVisible.value = true
	const detailResponse = await requestGetOrganizationDetail(orgId.value)
	if (detailResponse?.code === 200) {
		const detailOrg = detailResponse.data?.org_profile || {}
		orgProfile.value = {
			...orgProfile.value,
			...detailOrg,
		}
		orgEventCount.value = Number(detailResponse.data?.event_count || 0)
	}
}

function closeOrgInfoPopup() {
	orgInfoPopupVisible.value = false
}

function handleOpenOrganizationCareerFromPopup() {
	closeOrgInfoPopup()
	goToOrganizationCareer()
}

function goToOrganizationCareer() {
	const safeOrgId = String(orgId.value || '').trim()
	if (!safeOrgId) {
		return
	}
	uni.navigateTo({ url: `/pages/career/careerDetail?type=organization&org_id=${safeOrgId}` })
}

async function handleSaveTreeOrgInfo(draft = {}) {
	const saveResult = await saveOrganizationInfo({
		orgId: orgId.value,
		currentUid: String(uni.getStorageSync('myUid') || '').trim(),
		draft,
	})
	if (!saveResult.success) {
		uni.showToast({ title: saveResult.message || '娣囨繂鐡ㄧ紒鍕矏娣団剝浼呮径杈Е', icon: 'none' })
		return false
	}
	if (saveResult.orgProfile?.org_id) {
		cacheOrgInfo(saveResult.orgProfile.org_id, saveResult.orgProfile)
		orgProfile.value = {
			...orgProfile.value,
			...saveResult.orgProfile,
		}
	}
	await loadOrganizationDetail(true, true)
	uni.showToast({ title: '娣囨繂鐡ㄩ幋鎰', icon: 'success' })
	return true
}

async function warmTreeUserinfoCache(cardItems = []) {
	const uidList = Array.from(new Set((Array.isArray(cardItems) ? cardItems : []).map(item => String(item?.member_uid || item?.node_id || '').trim()).filter(Boolean)))
	if (!uidList.length) {
		return
	}
	await Promise.all(uidList.map(uid => getUserinfo(uid).catch(() => ({}))))
}

function collectTreeNodeUidList(treeNodes = [], result = []) {
	for (const node of normalizeTreeNodeList(treeNodes)) {
		const safeUid = String(node?.member_uid || node?.node_id || '').trim()
		if (safeUid) {
			result.push(safeUid)
		}
		collectTreeNodeUidList(node?.children, result)
	}
	return result
}

function normalizeTreeNodeList(value) {
	return Array.isArray(value) ? value : []
}

function cloneNode(node = {}) {
	return {
		...node,
		children: normalizeTreeNodeList(node.children).map(child => cloneNode(child)),
	}
}

function getCardByNodeId(nodeId = '') {
	const safeNodeId = String(nodeId || '').trim()
	return (cardList.value || []).find(item => String(item?.node_id || item?.uid || '').trim() === safeNodeId) || {}
}

function updateCard(nodeId = '', patch = {}) {
	const safeNodeId = String(nodeId || '').trim()
	if (!safeNodeId) {
		return
	}
	cardList.value = (cardList.value || []).map(item => String(item?.node_id || item?.uid || '').trim() === safeNodeId ? { ...item, ...patch } : item)
	const selectedNodeId = String(currentSelectCard.value?.node_id || currentSelectCard.value?.uid || '').trim()
	if (selectedNodeId && selectedNodeId === safeNodeId) {
		const nextSelectedCard = getCardByNodeId(safeNodeId)
		if (nextSelectedCard?.node_id) {
			currentSelectCard.value = { ...nextSelectedCard }
		}
	}
}

function mergeCardList(currentCardList = [], nextCards = []) {
	const cardMap = new Map((Array.isArray(currentCardList) ? currentCardList : []).map(item => [String(item?.node_id || item?.uid || '').trim(), item]))
	for (const cardItem of Array.isArray(nextCards) ? nextCards : []) {
		const safeNodeId = String(cardItem?.node_id || cardItem?.uid || '').trim()
		if (!safeNodeId) {
			continue
		}
		cardMap.set(safeNodeId, { ...(cardMap.get(safeNodeId) || {}), ...cardItem })
	}
	return Array.from(cardMap.values())
}

function mergeLineList(currentLineList = [], nextLineList = [], branchDirection = 'root', sourceNodeId = '') {
	const safeSourceNodeId = String(sourceNodeId || '').trim()
	const safeBranchDirection = String(branchDirection || 'root').trim() || 'root'
	const lineListValue = Array.isArray(currentLineList) ? [...currentLineList] : []
	const filteredList = lineListValue.filter(item => !(String(item?.source_node_id || '').trim() === safeSourceNodeId && String(item?.branch_direction || 'root').trim() === safeBranchDirection))
	for (const lineItem of Array.isArray(nextLineList) ? nextLineList : []) {
		const hasFromUid = Boolean(String(lineItem?.from_uid || '').trim())
		const hasLegacyTarget = Boolean(String(lineItem?.to_uid || '').trim())
		const hasChildUidList = Array.isArray(lineItem?.child_uid) && lineItem.child_uid.some(uid => String(uid || '').trim())
		if (!hasFromUid || (!hasLegacyTarget && !hasChildUidList)) {
			continue
		}
		filteredList.push({
			...lineItem,
			branch_direction: safeBranchDirection,
			source_node_id: safeSourceNodeId,
		})
	}
	return filteredList
}

function buildCardBox(cardInfo = {}, paddingX = 0, paddingY = 0) {
	const safePaddingX = Math.max(Number(paddingX || 0), 0)
	const safePaddingY = Math.max(Number(paddingY || 0), 0)
	return {
		left: Number(cardInfo.x || 0) - safePaddingX,
		top: Number(cardInfo.y || 0) - safePaddingY,
		right: Number(cardInfo.x || 0) + CARD_WIDTH + safePaddingX,
		bottom: Number(cardInfo.y || 0) + CARD_HEIGHT + safePaddingY,
	}
}

function isBoxOverlap(leftBox = {}, rightBox = {}) {
	return !(leftBox.right <= rightBox.left || leftBox.left >= rightBox.right || leftBox.bottom <= rightBox.top || leftBox.top >= rightBox.bottom)
}

function resolveExpandedCardLayout(nextCards = []) {
	const safeNextCards = Array.isArray(nextCards) ? nextCards.filter(item => item && String(item.node_id || item.uid || '').trim()) : []
	if (!safeNextCards.length) {
		return []
	}
	const rowGap = Math.max(Math.min(EXPAND_HORIZONTAL_GAP, 12), 6)
	const collisionPaddingX = rowGap / 2
	const collisionPaddingY = 0
	const canvasPadding = 8
	const shiftStep = rowGap
	const nextUidSet = new Set(safeNextCards.map(item => String(item.node_id || item.uid || '').trim()))
	const fixedCardList = (cardList.value || []).filter(item => !nextUidSet.has(String(item?.node_id || item?.uid || '').trim()))
	const fixedCardBoxList = fixedCardList.map(item => buildCardBox(item, collisionPaddingX, collisionPaddingY))
	const minX = Math.min(...safeNextCards.map(item => Number(item.x || 0)))
	const maxX = Math.max(...safeNextCards.map(item => Number(item.x || 0) + CARD_WIDTH))
	const rawGroupWidth = Math.max(maxX - minX, CARD_WIDTH)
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

function collectRemoveNodeIdSet(seedNodeIdList = []) {
	const queue = [...(Array.isArray(seedNodeIdList) ? seedNodeIdList : []).map(item => String(item || '').trim()).filter(Boolean)]
	const removeNodeIdSet = new Set()
	const rootNodeId = String(orgProfile.value.root_node_id || '').trim()
	while (queue.length) {
		const currentNodeId = queue.shift()
		if (!currentNodeId || currentNodeId === rootNodeId || removeNodeIdSet.has(currentNodeId)) {
			continue
		}
		removeNodeIdSet.add(currentNodeId)
		const currentCard = getCardByNodeId(currentNodeId)
		;(currentCard.allChildCardExpandUidList || []).forEach(childNodeId => {
			const safeChildNodeId = String(childNodeId || '').trim()
			if (safeChildNodeId && !removeNodeIdSet.has(safeChildNodeId)) {
				queue.push(safeChildNodeId)
			}
		})
	}
	return removeNodeIdSet
}

function collectDescendantNodeIds(node = {}) {
	const uidList = []
	for (const child of normalizeTreeNodeList(node.children)) {
		const childNodeId = String(child?.node_id || '').trim()
		if (childNodeId) {
			uidList.push(childNodeId)
		}
		uidList.push(...collectDescendantNodeIds(child))
	}
	return Array.from(new Set(uidList))
}

function countLeafSize(node = {}) {
	const children = normalizeTreeNodeList(node.children)
	if (!children.length) {
		return 1
	}
	return children.reduce((sum, child) => sum + countLeafSize(child), 0)
}

function rebuildLineList(cardItems = []) {
	return (Array.isArray(cardItems) ? cardItems : []).map(cardItem => ({
		from_uid: String(cardItem?.parent_node_id || '').trim(),
		to_uid: String(cardItem?.node_id || '').trim(),
		connectorGapY: Number(cardItem?.connectorGapY || CARD_GAP_Y),
	})).filter(item => item.from_uid && item.to_uid)
}

function resolveCardExpandDirection(cardInfo = {}) {
	const currentNodeId = String(cardInfo?.node_id || '').trim()
	const focusNodeId = String(currentTreeFocusUid.value || '').trim()
	if (currentTreeMode.value === 'children') {
		return currentNodeId && currentNodeId === focusNodeId ? 'root' : 'parent'
	}
	if (currentTreeMode.value === 'parent_preview') {
		return currentNodeId && currentNodeId === focusNodeId ? 'root' : 'child'
	}
	return 'root'
}

function applyExpandStateToCards(cardItems = []) {
	const safeCardList = Array.isArray(cardItems) ? cardItems : []
	const focusNodeId = String(currentTreeFocusUid.value || '').trim()
	const expandedUidList = safeCardList.map(item => String(item?.node_id || item?.uid || '').trim()).filter(uid => uid && uid !== focusNodeId)
	safeCardList.forEach(cardItem => {
		const currentNodeId = String(cardItem?.node_id || cardItem?.uid || '').trim()
		const childDescendantUidList = collectDescendantNodeIds(cardItem)
		const isFocusCard = Boolean(currentNodeId && currentNodeId === focusNodeId)
		cardItem.lastExpandDirection = resolveCardExpandDirection(cardItem)
		cardItem.parentExpandState = currentTreeMode.value === 'parent_preview' && isFocusCard
		cardItem.childExpandState = currentTreeMode.value === 'children' && isFocusCard
		cardItem.parentCardExpandUidList = cardItem.parentExpandState ? expandedUidList : []
		cardItem.childCardExpandUidList = cardItem.childExpandState ? childDescendantUidList : []
		cardItem.allChildCardExpandUidList = childDescendantUidList
		cardItem.ChildFamilyCount = Math.max(Number(cardItem.children_count || normalizeTreeNodeList(cardItem.children).length || 0), 1)
	})
}

function rebuildCanvasCards() {
	const rootList = normalizeTreeNodeList(treeList.value).map(item => cloneNode(item))
	if (!rootList.length) {
		cardList.value = []
		return
	}

	const widthList = rootList.map(node => countLeafSize(node))
	const totalLeafCount = widthList.reduce((sum, size) => sum + size, 0)
	const stepX = CARD_WIDTH + CARD_GAP_X
	const baseLeft = (CANVAS_WIDTH_VALUE - ((Math.max(totalLeafCount, 1) - 1) * stepX + CARD_WIDTH)) / 2
	const baseTop = 260
	const nextCardList = []

	let currentLeafIndex = 0
	rootList.forEach((node, index) => {
		layoutTreeNode(node, 0, currentLeafIndex, widthList[index], baseLeft, baseTop, nextCardList)
		currentLeafIndex += widthList[index]
	})

	const rootNodeId = String(orgProfile.value.root_node_id || '').trim()
	const anchorCard = nextCardList.find(item => String(item.node_id || '').trim() === rootNodeId) || nextCardList[0]
	if (anchorCard) {
		const deltaX = Number(canvasWidth.value || CANVAS_WIDTH_VALUE) / 2 - (Number(anchorCard.x || 0) + CARD_WIDTH / 2)
		const deltaY = Number(canvasHeight.value || CANVAS_HEIGHT_VALUE) / 2 - (Number(anchorCard.y || 0) + CARD_HEIGHT / 2)
		nextCardList.forEach(cardItem => {
			cardItem.x = Number(cardItem.x || 0) + deltaX
			cardItem.y = Number(cardItem.y || 0) + deltaY
		})
	}

	applySavedCanvasPositions(nextCardList)
	applyExpandStateToCards(nextCardList)

	cardList.value = normalizeCanvasCardSemantics(nextCardList)
	lineList.value = rebuildLineList(nextCardList)
	warmTreeUserinfoCache(nextCardList)
	if (currentSelectCard.value?.node_id) {
		const nextSelected = nextCardList.find(item => String(item.node_id || '').trim() === String(currentSelectCard.value.node_id || '').trim())
		if (nextSelected) {
			currentSelectCard.value = nextSelected
		}
	}
	if (!popupVisible.value && nextCardList.length === 1) {
		currentSelectCard.value = nextCardList[0]
	}
	if (!popupVisible.value) {
		const rootFocusCard = nextCardList.find(item => String(item.node_id || '').trim() === String(orgProfile.value.root_node_id || '').trim()) || nextCardList[0]
		centerCardInViewport(rootFocusCard || {})
	}
	saveCanvasData()
	savePageState()
	}

function layoutTreeNode(node = {}, depth = 0, startLeafIndex = 0, leafSize = 1, baseLeft = 0, baseTop = 0, result = []) {
	const stepX = CARD_WIDTH + CARD_GAP_X
	const centerIndex = startLeafIndex + (leafSize - 1) / 2
	const x = baseLeft + centerIndex * stepX
	const y = baseTop + depth * (CARD_HEIGHT + CARD_GAP_Y)
	const card = {
		...node,
		uid: String(node.node_id || '').trim(),
		x,
		y,
		isZoomed: false,
		connectorGapY: CARD_GAP_Y,
		root: String(node.node_id || '').trim() === String(orgProfile.value.root_node_id || '').trim(),
		isRoot: String(node.node_id || '').trim() === String(orgProfile.value.root_node_id || '').trim(),
		isEntry: String(node.node_id || '').trim() === String(orgProfile.value.root_node_id || '').trim(),
		allChildCardExpandUidList: [],
		parentCardExpandUidList: [],
		childCardExpandUidList: [],
		current_distance: Number(node.current_distance || depth || 0),
		lastExpandDirection: 'root',
		parentExpandState: false,
		childExpandState: false,
		ChildFamilyCount: Math.max(Number(node.children_count || normalizeTreeNodeList(node.children).length || 0), 1),
		showChildFamilyIndex: 0,
		relationChain: Array.isArray(node.relation_chain) ? node.relation_chain : [],
		appellation: String(node.appellation || node.relationship || node.member_role_title || '成员').trim() || '成员',
		isPlaceholder: Boolean(node.isPlaceholder),
		placeholderRole: String(node.placeholderRole || '').trim(),
	}
	result.push(card)

	let childLeafIndex = startLeafIndex
	for (const child of normalizeTreeNodeList(node.children)) {
		const childLeafSize = countLeafSize(child)
		layoutTreeNode(child, depth + 1, childLeafIndex, childLeafSize, baseLeft, baseTop, result)
		childLeafIndex += childLeafSize
	}
	}

function buildParentBranchCards(selectedCard = {}, parentTreeList = []) {
	const safeParentTreeList = normalizeTreeNodeList(parentTreeList)
	if (!safeParentTreeList.length) {
		return []
	}
	const visibleParentTreeList = safeParentTreeList.filter(item => !Boolean(item?.isPlaceholder))
	const baseCenterX = Number(selectedCard.x || 0) + CARD_WIDTH / 2
	const parentY = Number(selectedCard.y || 0) - EXPAND_LEVEL_GAP
	const sameLevelY = Number(selectedCard.y || 0)
	const nextCards = []
	const parentTotalWidth = visibleParentTreeList.length
		? visibleParentTreeList.length * CARD_WIDTH + Math.max(visibleParentTreeList.length - 1, 0) * EXPAND_HORIZONTAL_GAP
		: 0
	const parentStartX = Math.round(baseCenterX - parentTotalWidth / 2)
	visibleParentTreeList.forEach((parentNode, index) => {
		nextCards.push({
			...layoutSingleNodeCard(parentNode, parentStartX + index * (CARD_WIDTH + EXPAND_HORIZONTAL_GAP), parentY, 'child'),
		})
	})
	const previewChildren = normalizeTreeNodeList(safeParentTreeList[0]?.children)
	const childTotalWidth = previewChildren.length
		? previewChildren.length * CARD_WIDTH + Math.max(previewChildren.length - 1, 0) * EXPAND_HORIZONTAL_GAP
		: 0
	const childStartX = Math.round(baseCenterX - childTotalWidth / 2)
	previewChildren.forEach((childNode, index) => {
		const childNodeId = String(childNode?.node_id || '').trim()
		const selectedNodeId = String(selectedCard.node_id || selectedCard.uid || '').trim()
		if (!childNodeId || childNodeId === selectedNodeId) {
			return
		}
		nextCards.push({
			...layoutSingleNodeCard(childNode, childStartX + index * (CARD_WIDTH + EXPAND_HORIZONTAL_GAP), sameLevelY, 'parent'),
		})
	})
	return resolveExpandedCardLayout(nextCards)
}

function layoutSingleNodeCard(node = {}, x = 0, y = 0, lastExpandDirection = 'root') {
	const nodeCard = {
		...node,
		uid: String(node.node_id || '').trim(),
		x: Math.round(Number(x || 0)),
		y: Math.round(Number(y || 0)),
		isZoomed: false,
		connectorGapY: CARD_GAP_Y,
		root: false,
		isRoot: false,
		isEntry: String(node.node_id || '').trim() === String(orgProfile.value.root_node_id || '').trim(),
		allChildCardExpandUidList: [],
		parentCardExpandUidList: [],
		childCardExpandUidList: [],
		current_distance: Number(node.current_distance || 0),
		lastExpandDirection,
		parentExpandState: false,
		childExpandState: false,
		ChildFamilyCount: Math.max(Number(node.children_count || normalizeTreeNodeList(node.children).length || 0), 1),
		showChildFamilyIndex: 0,
		relationChain: Array.isArray(node.relation_chain) ? node.relation_chain : [],
		appellation: String(node.appellation || node.relationship || node.member_role_title || '成员').trim() || '成员',
		isPlaceholder: Boolean(node.isPlaceholder),
		placeholderRole: String(node.placeholderRole || '').trim(),
	}
	return nodeCard
}

function buildChildBranchCards(selectedCard = {}, focusTree = {}) {
	const childTreeList = normalizeTreeNodeList(focusTree?.children).map(item => cloneNode(item))
	if (!childTreeList.length) {
		return []
	}
	const baseCenterX = Number(selectedCard.x || 0) + CARD_WIDTH / 2
	const childY = Number(selectedCard.y || 0) + EXPAND_LEVEL_GAP
	const nextCards = []
	const childTotalWidth = childTreeList.length
		? childTreeList.length * CARD_WIDTH + Math.max(childTreeList.length - 1, 0) * EXPAND_HORIZONTAL_GAP
		: 0
	const childStartX = Math.round(baseCenterX - childTotalWidth / 2)
	childTreeList.forEach((node, index) => {
		nextCards.push({
			...layoutSingleNodeCard(node, childStartX + index * (CARD_WIDTH + EXPAND_HORIZONTAL_GAP), childY, 'parent'),
		})
	})
	return resolveExpandedCardLayout(nextCards)
}

function buildParentBranchLineList(selectedCard = {}, parentTreeList = []) {
	const parentUidList = normalizeTreeNodeList(parentTreeList)
		.filter(item => !Boolean(item?.isPlaceholder))
		.map(item => String(item?.node_id || '').trim())
		.filter(Boolean)
	const childUidList = normalizeTreeNodeList(parentTreeList[0]?.children)
		.map(item => String(item?.node_id || '').trim())
		.filter(Boolean)
	if (!parentUidList.length || !childUidList.length) {
		return []
	}
	return [{
		from_uid: String(selectedCard?.node_id || selectedCard?.uid || '').trim(),
		family_direction: 'parent',
		parent_uid_list: parentUidList,
		child_uid: childUidList,
	}]
}

function buildChildBranchLineList(selectedCard = {}, cardItems = []) {
	const childUidList = (Array.isArray(cardItems) ? cardItems : [])
		.map(cardItem => String(cardItem?.node_id || cardItem?.uid || '').trim())
		.filter(Boolean)
	const selectedNodeId = String(selectedCard?.node_id || selectedCard?.uid || '').trim()
	if (!selectedNodeId || !childUidList.length) {
		return []
	}
	return [{
		from_uid: selectedNodeId,
		family_direction: 'child',
		parent_uid_list: [selectedNodeId],
		child_uid: childUidList,
	}]
}

async function expandParentBranch(cardInfo = {}) {
	const selectedNodeId = String(cardInfo?.node_id || cardInfo?.uid || '').trim()
	if (!selectedNodeId) {
		return
	}
	const existingNodeIdSet = new Set((cardList.value || []).map(item => String(item?.node_id || item?.uid || '').trim()).filter(Boolean))
	const response = await requestGetOrganizationTreeBranch({ org_id: orgId.value, mode: 'parent_preview', node_id: selectedNodeId })
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '閼惧嘲褰囨稉濠勯獓閸忓磭閮存径杈Е', icon: 'none' })
		return
	}
	const parentTreeList = normalizeTreeNodeList(response.data?.tree)
	await warmTreeUserinfoCache(collectTreeNodeUidList(parentTreeList).map(uid => ({ node_id: uid })))
	const nextCards = buildParentBranchCards(getCardByNodeId(selectedNodeId), parentTreeList)
	const expandedNodeIdList = nextCards.map(item => String(item?.node_id || item?.uid || '').trim()).filter(nodeId => nodeId && !existingNodeIdSet.has(nodeId))
	cardList.value = normalizeCanvasCardSemantics(mergeCardList(cardList.value, nextCards))
	lineList.value = mergeLineList(lineList.value, buildParentBranchLineList(getCardByNodeId(selectedNodeId), parentTreeList), 'parent', selectedNodeId)
	updateCard(selectedNodeId, {
		parentExpandState: true,
		parentCardExpandUidList: expandedNodeIdList,
		allChildCardExpandUidList: Array.from(new Set([...(cardInfo.allChildCardExpandUidList || []), ...expandedNodeIdList])),
	})
	saveCanvasData()
	savePageState()
}

function closeParentBranch(cardInfo = {}) {
	const selectedNodeId = String(cardInfo?.node_id || cardInfo?.uid || '').trim()
	const removeNodeIdSet = collectRemoveNodeIdSet(cardInfo.parentCardExpandUidList || [])
	if (!selectedNodeId) {
		return
	}
	if (!removeNodeIdSet.size) {
		updateCard(selectedNodeId, {
			parentExpandState: false,
			parentCardExpandUidList: [],
		})
		saveCanvasData()
		savePageState()
		return
	}
	cardList.value = (cardList.value || []).filter(item => !removeNodeIdSet.has(String(item?.node_id || item?.uid || '').trim()))
	lineList.value = (lineList.value || []).filter(item => {
		const fromUid = String(item?.from_uid || '').trim()
		const branchDirection = String(item?.branch_direction || 'root').trim() || 'root'
		if (removeNodeIdSet.has(fromUid)) {
			return false
		}
		if (String(item?.source_node_id || '').trim() === selectedNodeId && branchDirection === 'parent') {
			return false
		}
		return true
	})
	updateCard(selectedNodeId, {
		parentExpandState: false,
		parentCardExpandUidList: [],
		allChildCardExpandUidList: (cardInfo.allChildCardExpandUidList || []).filter(uid => !removeNodeIdSet.has(String(uid || '').trim())),
	})
	saveCanvasData()
	savePageState()
}

async function expandChildBranch(cardInfo = {}) {
	const selectedNodeId = String(cardInfo?.node_id || cardInfo?.uid || '').trim()
	if (!selectedNodeId) {
		return
	}
	const existingNodeIdSet = new Set((cardList.value || []).map(item => String(item?.node_id || item?.uid || '').trim()).filter(Boolean))
	const response = await requestGetOrganizationTreeBranch({ org_id: orgId.value, mode: 'children', node_id: selectedNodeId })
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '閼惧嘲褰囨稉瀣獓閸忓磭閮存径杈Е', icon: 'none' })
		return
	}
	const focusTree = normalizeTreeNodeList(response.data?.tree)[0] || {}
	await warmTreeUserinfoCache(collectTreeNodeUidList([focusTree]).map(uid => ({ node_id: uid })))
	const nextCards = buildChildBranchCards(getCardByNodeId(selectedNodeId), focusTree)
	const expandedNodeIdList = nextCards.map(item => String(item?.node_id || item?.uid || '').trim()).filter(nodeId => nodeId && !existingNodeIdSet.has(nodeId))
	cardList.value = normalizeCanvasCardSemantics(mergeCardList(cardList.value, nextCards))
	lineList.value = mergeLineList(lineList.value, buildChildBranchLineList(getCardByNodeId(selectedNodeId), nextCards), 'child', selectedNodeId)
	updateCard(selectedNodeId, {
		childExpandState: true,
		childCardExpandUidList: expandedNodeIdList,
		allChildCardExpandUidList: Array.from(new Set([...(cardInfo.allChildCardExpandUidList || []), ...expandedNodeIdList])),
		ChildFamilyCount: Math.max(Number(focusTree?.children_count || normalizeTreeNodeList(focusTree?.children).length || cardInfo.ChildFamilyCount || 1), 1),
	})
	saveCanvasData()
	savePageState()
}

function closeChildBranch(cardInfo = {}) {
	const selectedNodeId = String(cardInfo?.node_id || cardInfo?.uid || '').trim()
	const removeNodeIdSet = collectRemoveNodeIdSet(cardInfo.childCardExpandUidList || [])
	if (!selectedNodeId) {
		return
	}
	if (!removeNodeIdSet.size) {
		updateCard(selectedNodeId, {
			childExpandState: false,
			childCardExpandUidList: [],
		})
		saveCanvasData()
		savePageState()
		return
	}
	cardList.value = (cardList.value || []).filter(item => !removeNodeIdSet.has(String(item?.node_id || item?.uid || '').trim()))
	lineList.value = (lineList.value || []).filter(item => {
		const fromUid = String(item?.from_uid || '').trim()
		const branchDirection = String(item?.branch_direction || 'root').trim() || 'root'
		if (removeNodeIdSet.has(fromUid)) {
			return false
		}
		if (String(item?.source_node_id || '').trim() === selectedNodeId && branchDirection === 'child') {
			return false
		}
		return true
	})
	updateCard(selectedNodeId, {
		childExpandState: false,
		childCardExpandUidList: [],
		allChildCardExpandUidList: (cardInfo.allChildCardExpandUidList || []).filter(uid => !removeNodeIdSet.has(String(uid || '').trim())),
	})
	saveCanvasData()
	savePageState()
}

function getSelectedUid() {
	return String(currentSelectCard.value?.member_uid || currentSelectCard.value?.node_id || '').trim()
}

async function loadOrganizationDetail(showError = true, forceRefresh = false) {
	const orgInfo = await getOrgInfo(orgId.value, forceRefresh)
	if (!orgInfo?.org_id) {
		if (showError) {
			uni.showToast({ title: '组织信息加载失败', icon: 'none' })
		}
		return false
	}
	orgProfile.value = orgInfo
	return true
}

async function loadOrganizationTree(mode = 'root', targetUid = '') {
	if (!orgId.value) {
		return
	}
	const payload = {
		org_id: orgId.value,
		mode,
	}
	if (targetUid) {
		payload.node_id = targetUid
	}
	const response = await requestGetOrganizationTreeBranch(payload)
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '组织关系树加载失败', icon: 'none' })
		return
	}
	orgProfile.value = response.data?.org_profile || orgProfile.value || {}
	treeList.value = normalizeTreeNodeList(response.data?.tree)
	await warmTreeUserinfoCache(collectTreeNodeUidList(treeList.value).map(uid => ({ node_id: uid })))
	currentTreeMode.value = mode
	currentTreeFocusUid.value = String(response.data?.focus_node?.node_id || targetUid || orgProfile.value.root_node_id || '').trim()
	rebuildCanvasCards()
	const focusUid = String(response.data?.focus_node?.node_id || '').trim()
	if (focusUid) {
		const focusCard = cardList.value.find(item => String(item.node_id || '').trim() === focusUid)
		if (focusCard) {
			currentSelectCard.value = focusCard
		}
	}
	}

function openCardMenu(cardInfo = {}) {
	currentSelectCard.value = cardInfo || {}
	currentMenuType.value = 'menu'
	popupVisible.value = true
	}

function closeCardMenu() {
	popupVisible.value = false
	currentMenuType.value = 'menu'
	}

async function handleToggleParentBranch() {
	const currentCard = getCardByNodeId(getSelectedUid())
	if (!currentCard?.node_id) {
		return
	}
	if (currentCard.parentExpandState) {
		closeParentBranch(currentCard)
		return
	}
	await expandParentBranch(currentCard)
	}

async function handleToggleChildBranch() {
	const currentCard = getCardByNodeId(getSelectedUid())
	if (!currentCard?.node_id) {
		return
	}
	if (currentCard.childExpandState) {
		closeChildBranch(currentCard)
		return
	}
	await expandChildBranch(currentCard)
	}

function handleViewUserinfo() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		return
	}
	if (!showViewUserinfoButton.value) {
		uni.showToast({ title: '当前设置不允许查看该成员资料', icon: 'none' })
		return
	}
	uni.navigateTo({ url: `/pages/profile/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(selectedUid)}` })
	}

function handleViewCareer() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		return
	}
	if (canManageSelectedNode.value) {
		uni.navigateTo({ url: `/pages/career/careerDetail?uid=${encodeURIComponent(selectedUid)}&type=user` })
		return
	}
	if (!showViewCareerButton.value) {
		uni.showToast({ title: '当前设置不允许查看该成员生涯', icon: 'none' })
		return
	}
	if (Boolean(currentOrgMemberPrivacySetting.value?.default_career ?? true)) {
		uni.navigateTo({ url: `/pages/career/careerDetail?uid=${encodeURIComponent(selectedUid)}&type=user` })
		return
	}
	const shareId = String(currentOrgMemberPrivacySetting.value?.share_id || '').trim()
	if (!shareId) {
		uni.showToast({ title: '该成员还没有可查看的生涯分享', icon: 'none' })
		return
	}
	const password = String(currentOrgMemberPrivacySetting.value?.passwd || '').trim()
	uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}&pwd=${password}` })
	}

// ---------------------------
// AI 分身入口（组织树菜单触发）
// ---------------------------
const avatarEntryPickerVisible = ref(false)
const avatarEntryTargetUid = ref('')
const avatarEntryPickerRef = ref(null)

function handleOpenAiAvatar() {
	const targetUid = getSelectedUid()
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

function handleOpenOrgPrivacySetting() {
	if (!canManageSelectedNode.value) {
		return
	}
	loadOrgMemberPrivacySetting().then(loaded => {
		if (loaded === false) {
			return
		}
		currentMenuType.value = 'privacy'
	})
}

function handleOpenOrgTagSetting() {
	const selectedUid = getSelectedUid()
	const tagOptionList = Array.isArray(orgProfile.value?.tag_options) ? orgProfile.value.tag_options.map(item => String(item || '').trim()).filter(Boolean) : []
	if (!orgProfile.value?.is_manager) {
		return
	}
	if (!selectedUid) {
		uni.showToast({ title: '请先选择一个组织成员', icon: 'none' })
		return
	}
	if (!tagOptionList.length) {
		uni.showToast({ title: '当前组织还没有可用的成员标签', icon: 'none' })
		return
	}
	const currentCard = getCardByNodeId(selectedUid)
	memberTagPickerUid.value = selectedUid
	memberTagCurrentTag.value = String(currentCard?.tag || '').trim()
	memberTagOptionList.value = tagOptionList
	memberTagSearchKeyword.value = ''
	memberTagPickerVisible.value = true
	closeCardMenu()
}

function getMemberTagPickerDisplayName() {
	const selectedUid = String(memberTagPickerUid.value || '').trim()
	if (!selectedUid) {
		return '未选择成员'
	}
	const userinfo = getCachedUser(selectedUid) || {}
	return String(userinfo.nickname || userinfo.username || selectedUid).trim() || selectedUid
}

function closeMemberTagPicker(forceClose = false) {
	if (memberTagSaving.value && !forceClose) {
		return
	}
	memberTagPickerVisible.value = false
	memberTagPickerUid.value = ''
	memberTagCurrentTag.value = ''
	memberTagOptionList.value = []
	memberTagSearchKeyword.value = ''
}

async function handleSelectMemberTag(nextTagValue = '') {
	if (memberTagSaving.value) {
		return
	}
	const selectedUid = String(memberTagPickerUid.value || '').trim()
	const nextTag = String(nextTagValue || '').trim()
	if (!selectedUid) {
		return
	}
	if (nextTag && !memberTagOptionList.value.includes(nextTag)) {
		uni.showToast({ title: '所选标签不在可用列表中', icon: 'none' })
		return
	}
	if (nextTag === String(memberTagCurrentTag.value || '').trim()) {
		closeMemberTagPicker()
		return
	}
	memberTagSaving.value = true
	try {
		const response = await requestEditOrganizationMemberTag({
			org_id: orgId.value,
			uid: selectedUid,
			tag: nextTag,
		})
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '保存成员标签失败', icon: 'none' })
			return
		}
		memberTagCurrentTag.value = nextTag
		cardList.value = (cardList.value || []).map(cardItem => String(cardItem?.node_id || cardItem?.uid || '').trim() === selectedUid ? {
			...cardItem,
			tag: nextTag,
			member_role_title: nextTag || '成员',
			appellation: nextTag || '成员',
		} : cardItem)
		const nextSelectedCard = getCardByNodeId(selectedUid)
		if (nextSelectedCard?.node_id) {
			currentSelectCard.value = nextSelectedCard
		}
		saveCanvasData()
		uni.showToast({ title: nextTag ? '成员标签设置成功' : '成员标签已清除', icon: 'success' })
		closeMemberTagPicker(true)
	} finally {
		memberTagSaving.value = false
	}
}

function normalizeOrgMemberPrivacyState(privacySetting = {}) {
	const safePrivacySetting = privacySetting && typeof privacySetting === 'object' ? privacySetting : {}
	const shareId = String(safePrivacySetting.share_id || '').trim()
	return {
		guest_show_userinfo: Boolean(safePrivacySetting.guest_show_userinfo ?? true),
		member_show_userinfo: Boolean(safePrivacySetting.member_show_userinfo ?? true),
		guest_show_career: Boolean(safePrivacySetting.guest_show_career ?? true),
		member_show_career: Boolean(safePrivacySetting.member_show_career ?? true),
		default_career: Boolean(safePrivacySetting.default_career ?? (shareId ? false : true)),
		share_id: shareId,
		passwd: String(safePrivacySetting.passwd || '').trim(),
	}
}

function applyOrgMemberPrivacySetting(uid = '', privacySetting = {}) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return
	}
	const normalizedSetting = normalizeOrgMemberPrivacyState(privacySetting)
	cardList.value = (cardList.value || []).map(cardItem => String(cardItem?.node_id || cardItem?.uid || '').trim() === safeUid ? {
		...cardItem,
		privacy_setting: normalizedSetting,
	} : cardItem)
	const nextSelectedCard = getCardByNodeId(safeUid)
	if (nextSelectedCard?.node_id) {
		currentSelectCard.value = nextSelectedCard
	}
	saveCanvasData()
}

async function loadOrgMemberPrivacySetting() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		return false
	}
	privacySettingLoading.value = true
	const response = await requestGetOrganizationMemberPrivacySetting({ org_id: orgId.value, uid: selectedUid }).finally(() => {
		privacySettingLoading.value = false
	})
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '加载隐私设置失败', icon: 'none' })
		return false
	}
	const nextSetting = normalizeOrgMemberPrivacyState(response.data?.privacy_setting || {})
	privacySettingState.value = nextSetting
	applyOrgMemberPrivacySetting(selectedUid, nextSetting)
	return true
}

async function submitOrgMemberPrivacySetting(patch = {}, successTitle = '隐私设置已更新') {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		return false
	}
	const nextSetting = normalizeOrgMemberPrivacyState({
		...privacySettingState.value,
		...(patch || {}),
	})
	if (!(nextSetting.guest_show_career || nextSetting.member_show_career)) {
		nextSetting.default_career = true
		nextSetting.share_id = ''
		nextSetting.passwd = ''
	}
	privacySettingLoading.value = true
	const response = await requestEditOrganizationMemberPrivacySetting({
		org_id: orgId.value,
		uid: selectedUid,
		privacy_setting: nextSetting,
	}).finally(() => {
		privacySettingLoading.value = false
	})
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '保存隐私设置失败', icon: 'none' })
		return false
	}
	const savedSetting = normalizeOrgMemberPrivacyState(response.data?.privacy_setting || nextSetting)
	privacySettingState.value = savedSetting
	applyOrgMemberPrivacySetting(selectedUid, savedSetting)
	uni.showToast({ title: successTitle, icon: 'success' })
	return true
}

function handleSubmitOrgDetailGuestVisible(nextValue) {
	submitOrgMemberPrivacySetting({ guest_show_userinfo: Boolean(nextValue) })
}

function handleSubmitOrgDetailMemberVisible(nextValue) {
	submitOrgMemberPrivacySetting({ member_show_userinfo: Boolean(nextValue) })
}

function handleSubmitOrgCareerGuestVisible(nextValue) {
	submitOrgMemberPrivacySetting({ guest_show_career: Boolean(nextValue) })
}

function handleSubmitOrgCareerMemberVisible(nextValue) {
	submitOrgMemberPrivacySetting({ member_show_career: Boolean(nextValue) })
}

async function handleSubmitOrgCareerShareMode(mode) {
	if (String(mode || '') === 'selected') {
		await openCareerSharePopup()
		return
	}
	await submitOrgMemberPrivacySetting({ default_career: true, share_id: '', passwd: '' }, '已切换为默认生涯展示')
}

async function openCareerSharePopup() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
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

async function loadCareerShareList() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		careerShareList.value = []
		return
	}
	careerShareListLoading.value = true
	try {
		const response = await httpRequest('/get_share_list', { target_uid: selectedUid }, { method: 'POST', needToken: true, showErrorToast: false })
		careerShareList.value = response?.code === 200 ? (response?.data?.share_list || []) : []
	} catch (error) {
		careerShareList.value = []
	} finally {
		careerShareListLoading.value = false
	}
}

async function selectCareerShare(shareItem = {}) {
	const shareId = String(shareItem?.share_id || '').trim()
	if (!shareId) {
		return
	}
	const success = await submitOrgMemberPrivacySetting({
		default_career: false,
		share_id: shareId,
		passwd: String(shareItem?.password || shareItem?.passwd || '').trim(),
	}, '指定分享已设置成功')
	if (success) {
		closeCareerSharePopup()
	}
}

function previewCareerShare(shareItem = {}) {
	const shareId = String(shareItem?.share_id || '').trim()
	if (!shareId) {
		return
	}
	const password = String(shareItem?.password || shareItem?.passwd || '').trim()
	uni.navigateTo({ url: `/pages/career/shareView?share_id=${shareId}&pwd=${password}` })
}

function editCareerShare(shareId = '') {
	const selectedUid = getSelectedUid()
	closeCareerSharePopup()
	if (!selectedUid || !shareId) {
		return
	}
	uni.navigateTo({ url: `/pages/career/shareCreate?target_uid=${selectedUid}&share_id=${shareId}` })
}

function goToCareerShareCreate() {
	const selectedUid = getSelectedUid()
	closeCareerSharePopup()
	if (!selectedUid) {
		return
	}
	uni.navigateTo({ url: `/pages/career/shareCreate?target_uid=${selectedUid}` })
}

function copyMemberUid() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		return
	}
	uni.setClipboardData({ data: selectedUid })
	}

async function loadLayerManageList() {
	const selectedUid = getSelectedUid()
	if (!selectedUid || !orgProfile.value?.is_manager) {
		return
	}
	layerManageLoading.value = true
	try {
		const [parentResponse, childResponse] = await Promise.all([
			requestGetOrganizationRelationLayers({ org_id: orgId.value, anchor_uid: selectedUid, direction: 'parent' }),
			requestGetOrganizationRelationLayers({ org_id: orgId.value, anchor_uid: selectedUid, direction: 'child' }),
		])
		if (parentResponse?.code !== 200) {
			uni.showToast({ title: parentResponse?.message || '加载上级关系层失败', icon: 'none' })
			return
		}
		if (childResponse?.code !== 200) {
			uni.showToast({ title: childResponse?.message || '加载下级关系层失败', icon: 'none' })
			return
		}
		parentLayerManageList.value = Array.isArray(parentResponse.data?.list) ? parentResponse.data.list : []
		childLayerManageList.value = Array.isArray(childResponse.data?.list) ? childResponse.data.list : []
	} finally {
		layerManageLoading.value = false
	}
	}

async function handleOpenRelationMenu() {
	if (!orgProfile.value?.is_manager) {
		return
	}
	currentMenuType.value = 'manageLayers'
	await loadLayerManageList()
	}

function resetLayerEditor(direction = 'parent') {
	layerEditorDirection.value = direction
	layerEditorMode.value = 'create'
	editingLayerId.value = ''
	parentLayerSelectedUids.value = []
	childLayerSelectedUids.value = []
	}

function handleOpenCreateLayer(payload = 'parent') {
	const safePayload = payload && typeof payload === 'object' ? payload : { zone: String(payload || 'parent').trim(), slot: String(payload || 'parent').trim() }
	const zone = String(safePayload.zone || 'parent').trim() === 'child' ? 'child' : 'parent'
	const slot = String(safePayload.slot || 'parent').trim() === 'child' ? 'child' : 'parent'
	relationAddZone.value = zone
	relationAddSlot.value = slot
	resetLayerEditor(zone)
	resetAddRelationDraft()
	currentMenuType.value = 'editLayer'
	}

function handleStartEditLayer(layerItem = {}) {
	layerEditorMode.value = 'edit'
	editingLayerId.value = String(layerItem.layer_id || '').trim()
	parentLayerSelectedUids.value = Array.isArray(layerItem.parent_uids_list) ? [...layerItem.parent_uids_list] : []
	childLayerSelectedUids.value = Array.isArray(layerItem.child_uids_list) ? [...layerItem.child_uids_list] : []
	const parentUidSet = new Set(parentLayerSelectedUids.value.map(uid => String(uid || '').trim()))
	const currentUid = getSelectedUid()
	layerEditorDirection.value = parentUidSet.has(currentUid) ? 'child' : 'parent'
	resetAddRelationDraft()
	currentMenuType.value = 'editLayer'
	}

async function handleDeleteLayer(layerItem = {}) {
	const layerId = String(layerItem.layer_id || '').trim()
	if (!layerId) {
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '删除关系层',
			content: '删除后会移除这一层配置以及对应的关系连接，是否继续？',
			success: modalRes => resolve(Boolean(modalRes.confirm)),
			fail: () => resolve(false),
		})
	})
	if (!confirmResult) {
		return
	}
	const response = await requestDeleteOrganizationRelationLayer({ org_id: orgId.value, layer_id: layerId })
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '删除关系层失败', icon: 'none' })
		return
	}
	uni.showToast({ title: '关系层已删除', icon: 'success' })
	await loadLayerManageList()
	await loadOrganizationTree(currentTreeMode.value, currentTreeFocusUid.value)
	}

function handleOpenLayerUserPicker(target = 'parent') {
	layerUserPickerTarget.value = target === 'child' ? 'child' : 'parent'
	layerUserPickerVisible.value = true
	}

function handleLayerUserPickerVisibleChange(value) {
	layerUserPickerVisible.value = !!value
	}

function handleLayerUserPickerConfirm(uidList = []) {
	if (layerUserPickerTarget.value === 'child') {
		childLayerSelectedUids.value = Array.isArray(uidList) ? [...uidList] : []
		return
	}
	parentLayerSelectedUids.value = Array.isArray(uidList) ? [...uidList] : []
	}

async function handleSubmitLayer() {
	const selectedUid = getSelectedUid()
	if (!selectedUid) {
		uni.showToast({ title: '请先选择一个组织成员再保存关系层', icon: 'none' })
		return
	}
	creatingLayer.value = true
	try {
		const payload = {
			org_id: orgId.value,
			anchor_uid: selectedUid,
			parent_uids_list: parentLayerSelectedUids.value,
			child_uids_list: childLayerSelectedUids.value,
		}
		let response = null
		if (layerEditorMode.value === 'edit') {
			response = await requestEditOrganizationRelationLayer({
				...payload,
				layer_id: editingLayerId.value,
			})
		} else {
			response = await requestCreateOrganizationRelationLayer({
				...payload,
				direction: layerEditorDirection.value,
			})
		}
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '保存关系层失败', icon: 'none' })
			return
		}
		uni.showToast({ title: layerEditorMode.value === 'edit' ? '关系层已更新' : '关系层已创建', icon: 'success' })
		currentMenuType.value = 'manageLayers'
		await loadLayerManageList()
		await loadOrganizationTree(currentTreeMode.value, currentTreeFocusUid.value)
	} finally {
		creatingLayer.value = false
	}
	}

function handleMenuBack() {
	if (currentMenuType.value === 'editLayer') {
		currentMenuType.value = 'manageLayers'
		return
	}
	currentMenuType.value = 'menu'
	}
</script>

<style scoped>
.tree-page {
	position: relative;
	width: 100vw;
	height: 100vh;
	overflow: hidden;
	padding: 0;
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

	.org-badge {
		position: fixed;
		left: 50%;
		top: 20rpx;
		transform: translateX(-50%);
		z-index: 20;
		display: flex;
		align-items: center;
		gap: 12rpx;
		max-width: 520rpx;
		padding: 18rpx 22rpx;
		border-radius: 22rpx;
		background: rgba(255, 250, 243, 0.94);
		border: 2rpx solid rgba(138, 109, 59, 0.12);
		box-shadow: 0 12rpx 28rpx rgba(93, 64, 55, 0.08);
		box-sizing: border-box;
	}

	.org-badge-avatar {
		width: 56rpx;
		height: 56rpx;
		border-radius: 14rpx;
		background: #eadcc9;
		flex-shrink: 0;
	}

	.org-badge-title {
		font-size: 26rpx;
		font-weight: 700;
		color: #5f3621;
		line-height: 1.4;
		word-break: break-all;
		text-align: left;
	}

.org-info-mask {
	position: fixed;
	inset: 0;
	z-index: 60;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx;
	background: rgba(42, 27, 20, 0.34);
}

.org-info-dialog {
	width: 680rpx;
	max-width: calc(100vw - 56rpx);
	max-height: 82vh;
	padding: 26rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 239, 226, 0.99) 100%);
	box-shadow: 0 24rpx 58rpx rgba(58, 33, 21, 0.16);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.member-tag-dialog {
	width: 640rpx;
	max-width: calc(100vw - 56rpx);
	max-height: 82vh;
	padding: 28rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 239, 226, 0.99) 100%);
	box-shadow: 0 24rpx 58rpx rgba(58, 33, 21, 0.16);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.member-tag-head,
.member-tag-head-copy,
.member-tag-current-row,
.member-tag-footer {
	display: flex;
	align-items: center;
}

.member-tag-member-hero {
	display: flex;
	align-items: center;
	gap: 18rpx;
	flex: 1;
	min-width: 0;
}

.member-tag-member-avatar {
	width: 88rpx;
	height: 88rpx;
	border-radius: 22rpx;
	background: #eadcc9;
	flex-shrink: 0;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.member-tag-head {
	justify-content: space-between;
	gap: 16rpx;
	align-items: flex-start;
}

.member-tag-head-copy {
	flex: 1;
	min-width: 0;
	flex-direction: column;
	align-items: flex-start;
	gap: 8rpx;
}

.member-tag-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #5a321d;
}

.member-tag-subtitle {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8d7967;
}

.member-tag-current-row {
	justify-content: space-between;
	gap: 20rpx;
	padding: 2rpx 4rpx;
}

.member-tag-search-input {
	width: 100%;
	min-height: 82rpx;
	height: 82rpx;
	padding: 0 24rpx;
	line-height: 82rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	background: rgba(255, 255, 255, 0.84);
	font-size: 26rpx;
	color: #5c4436;
	box-sizing: border-box;
}

.member-tag-scroll {
	flex: 1;
	min-height: 0;
	max-height: calc(82vh - 260rpx);
}

.member-tag-option-list {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	padding: 2rpx 2rpx 4rpx;
}

.member-tag-option {
	padding: 22rpx 24rpx;
	border-radius: 22rpx;
	background: rgba(255, 255, 255, 0.82);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	box-sizing: border-box;
}

.member-tag-option.active {
	background: linear-gradient(135deg, rgba(143, 107, 66, 0.18) 0%, rgba(109, 77, 54, 0.18) 100%);
	border-color: rgba(143, 107, 66, 0.56);
	box-shadow: 0 0 0 2rpx rgba(143, 107, 66, 0.16), 0 12rpx 26rpx rgba(96, 67, 46, 0.14);
}

.member-tag-option.disabled,
.member-tag-footer .disabled {
	opacity: 0.55;
	pointer-events: none;
}

.member-tag-option-text {
	font-size: 26rpx;
	font-weight: 600;
	color: #5c4436;
	word-break: break-all;
}

.member-tag-option-check {
	font-size: 22rpx;
	color: #6d4d36;
	font-weight: 700;
	flex-shrink: 0;
}

.member-tag-empty {
	padding: 40rpx 12rpx;
	font-size: 24rpx;
	line-height: 1.7;
	color: #8d7967;
	text-align: center;
}

.member-tag-footer {
	justify-content: flex-end;
	gap: 14rpx;
	padding-top: 8rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.06);
}

.share-popup-dialog {
	width: 680rpx;
	max-width: calc(100vw - 56rpx);
	max-height: 82vh;
	padding: 26rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 239, 226, 0.99) 100%);
	box-shadow: 0 24rpx 58rpx rgba(58, 33, 21, 0.16);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.share-popup-header,
.share-card-actions,
.share-popup-tabs {
	display: flex;
	align-items: center;
}

.share-popup-header {
	justify-content: space-between;
	gap: 16rpx;
}

.share-popup-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #5a321d;
}

.share-popup-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: #8a4b2a;
	flex-shrink: 0;
}

.share-popup-tabs {
	gap: 12rpx;
}

.share-popup-tab {
	flex: 1;
	min-height: 72rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 24rpx;
	font-weight: 600;
	color: #724929;
}

.share-popup-tab.active {
	background: linear-gradient(135deg, #8f6b42 0%, #6d4d36 100%);
	color: #fff;
}

.share-list-container {
	flex: 1;
	min-height: 0;
	max-height: calc(82vh - 240rpx);
	overflow: hidden;
}

.share-list-status,
.share-create-desc {
	font-size: 24rpx;
	line-height: 1.7;
	color: #8d7967;
}

.share-list-status {
	padding: 50rpx 16rpx;
	text-align: center;
}

.share-list {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	max-height: calc(82vh - 240rpx);
	overflow: auto;
}

.share-card {
	padding: 24rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.82);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.share-card-info {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.share-card-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5a321d;
}

.share-card-meta {
	font-size: 22rpx;
	color: #8d7967;
}

.share-card-actions {
	justify-content: flex-end;
	gap: 12rpx;
}

.share-card-btn,
.share-create-btn {
	min-height: 68rpx;
	padding: 0 22rpx;
	border-radius: 999rpx;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	font-size: 22rpx;
	font-weight: 600;
	box-sizing: border-box;
}

.share-card-btn.view,
.share-card-btn.edit {
	background: rgba(111, 77, 54, 0.08);
	color: #6d4d36;
}

.share-card-btn.select,
.share-create-btn {
	background: linear-gradient(135deg, #8f6b42 0%, #6d4d36 100%);
	color: #fff;
}

.share-create-entry {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
	padding: 10rpx 4rpx 0;
}

.org-info-head {
	display: flex;
	justify-content: space-between;
	gap: 16rpx;
	align-items: flex-start;
}

.org-info-head-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.org-info-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #5a321d;
}

.org-info-subtitle {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8d7967;
}

.org-info-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: #8a4b2a;
	flex-shrink: 0;
}

.org-info-scroll {
	flex: 1;
	min-height: 0;
	height: 100%;
	max-height: calc(82vh - 220rpx);
}

.org-info-section {
	margin-bottom: 18rpx;
	padding: 20rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.72);
	border: 2rpx solid rgba(138, 75, 42, 0.07);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.org-profile-hero {
	padding: 28rpx 24rpx;
}

.readonly-hero {
	align-items: center;
	justify-content: center;
}

.org-info-card-grid {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
	padding-top: 4rpx;
}

.info-card {
	margin-bottom: 0;
	min-height: 150rpx;
	justify-content: space-between;
}

.info-card.wide {
	grid-column: span 2;
}

.org-edit-panel {
	margin-bottom: 18rpx;
	padding: 22rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.74);
	border: 2rpx solid rgba(138, 75, 42, 0.07);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.hero-edit-panel {
	background: linear-gradient(180deg, rgba(255, 252, 247, 0.94) 0%, rgba(247, 239, 225, 0.94) 100%);
}

.org-edit-hero-row {
	display: flex;
	align-items: center;
	gap: 22rpx;
}

.org-edit-hero-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.org-edit-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #5a321d;
}

.org-edit-desc {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8d7967;
}

.split-panel {
	gap: 0;
}

.split-section {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.org-edit-panel-head {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.edit-tag-row {
	align-items: center;
}

.avatar-section {
	background: linear-gradient(180deg, rgba(255, 252, 247, 0.94) 0%, rgba(247, 239, 225, 0.94) 100%);
}

.org-info-avatar {
	width: 120rpx;
	height: 120rpx;
	border-radius: 28rpx;
	background: #eadcc9;
	flex-shrink: 0;
}

.org-info-avatar-copy {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	min-width: 0;
	flex: 1;
}

.org-info-avatar-copy.centered {
	align-items: center;
	justify-content: center;
	text-align: center;
}

.org-info-avatar-name {
	font-size: 28rpx;
	font-weight: 700;
	color: #5a321d;
	word-break: break-all;
}

.org-info-avatar-name.centered {
	text-align: center;
}

.org-info-avatar-id,
.org-info-empty-tip {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8d7967;
}

.org-info-label {
	font-size: 24rpx;
	font-weight: 700;
	color: #5a321d;
}

.org-info-value {
	font-size: 24rpx;
	line-height: 1.7;
	color: #6f6255;
	word-break: break-all;
}

.org-info-value.multiline {
	white-space: pre-wrap;
}

.org-info-input,
.org-info-picker,
.org-info-textarea {
	width: 100%;
	padding: 22rpx 24rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	background: rgba(255, 255, 255, 0.84);
	font-size: 26rpx;
	color: #5c4436;
	box-sizing: border-box;
}

.org-info-input {
	min-height: 82rpx;
	height: 82rpx;
	padding-top: 0;
	padding-bottom: 0;
	line-height: 82rpx;
}

.org-info-input.slim {
	min-height: 74rpx;
	height: 74rpx;
	line-height: 74rpx;
}

.org-info-textarea {
	min-height: 160rpx;
	line-height: 1.7;
}

.org-info-tag-editor,
.org-info-tag-row,
.avatar-section,
.org-info-footer {
	display: flex;
	gap: 14rpx;
	align-items: center;
}

.org-info-tag-editor {
	flex-direction: column;
	align-items: stretch;
}

.org-info-tag-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.readonly-list {
	padding-top: 4rpx;
}

.elevated-list {
	padding-top: 2rpx;
}

.org-info-tag-chip {
	padding: 12rpx 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	display: inline-flex;
	align-items: center;
	gap: 10rpx;
}

.org-info-tag-chip.readonly {
	background: rgba(111, 77, 54, 0.08);
}

.org-info-tag-chip.warm-chip {
	background: rgba(193, 136, 61, 0.16);
	border: 2rpx solid rgba(193, 136, 61, 0.18);
}

.org-info-tag-text {
	font-size: 22rpx;
	color: #6f4d36;
}

.org-info-tag-remove {
	font-size: 22rpx;
	color: #8a4b2a;
}

.org-info-upload-btn,
.org-info-btn {
	min-height: 72rpx;
	padding: 0 24rpx;
	border-radius: 999rpx;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
	font-size: 24rpx;
	font-weight: 600;
}

.org-info-upload-btn,
.org-info-btn.primary {
	background: linear-gradient(135deg, #8f6b42 0%, #6d4d36 100%);
	color: #fff;
}

.org-info-upload-btn.small {
	min-width: 120rpx;
}

.org-info-btn.light {
	background: rgba(138, 75, 42, 0.08);
	color: #724929;
}

.org-info-btn.secondary {
	background: rgba(111, 77, 54, 0.08);
	color: #6d4d36;
}

.org-info-footer {
	justify-content: flex-end;
	padding-top: 8rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.06);
}

@media (max-width: 768px) {
	.org-info-card-grid {
		grid-template-columns: 1fr;
	}
	.info-card.wide {
		grid-column: span 1;
	}
	.org-edit-hero-row,
	.avatar-section {
		flex-direction: column;
		align-items: center;
	}
	.org-info-tag-row.edit-tag-row {
		align-items: stretch;
	}
}
</style>
