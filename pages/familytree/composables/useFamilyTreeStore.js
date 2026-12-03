/**
 * 族谱关系树统一状态管理
 *
 * 设计目的：
 * 1. 集中所有响应式状态，避免 props drilling（原代码 index.vue 传 20+ props 给 FamilyRightMenu）
 * 2. 各 composable 和组件通过本 store 共享数据
 * 3. 通过模块级单例保证全局唯一性
 *
 * 状态分组：
 * - 用户态：rootUid, currentMyUid, experienceUid
 * - 画布态：cardList, lineList, canvasWidth/Height, offsetX/Y, scale
 * - 视口态：windowWidth, windowHeight
 * - 菜单态：currentSelectCard, popupVisible, currentMenuType, displaySiblings
 * - 添加家庭：addFamilyContext, addUserUseTmp, searchId, searchResults, addTmpUserData
 * - 家庭快照：familySnapshotLoading, parentFamilyData, childFamilyData
 * - 隐私：privacySettingLoading, privacySettingState, careerShareList, careerSharePopupVisible
 * - 替换邀请：replaceInviteData
 */
import { computed, ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import { getCachedUser } from '@/utils/userCache'
import { TREE_CANVAS_SIZE, TREE_SCALE_LIMIT, TREE_STORAGE_KEYS, CAN_VIEW_LEVEL_LABELS } from '../constants'
import { useCardStyles, CARD_STYLE_PRESETS, DEFAULT_CARD_STYLE_ID } from '../styles/cardStyles'
import { useLineStyles, CANVAS_STYLE_PRESETS, DEFAULT_CANVAS_STYLE_ID, STARRY_STYLE_ID } from '../styles/lineStyles'
import { generateStarryBgImage } from '@/components/tree-style-switcher/stylePresets'

const experienceUid = APP_CONFIG.experienceUser?.uid || '100000000000'

// ── 用户态 ──────────────────────────────────────────────────────────────
const rootUid = ref('')
const currentMyUid = ref('')

// ── 画布态 ──────────────────────────────────────────────────────────────
const canvasWidth = ref(TREE_CANVAS_SIZE.width)
const canvasHeight = ref(TREE_CANVAS_SIZE.height)
const offsetX = ref(0)
const offsetY = ref(0)
const scale = ref(1)
const cardList = ref([])
const lineList = ref([])

// ── 视口态 ──────────────────────────────────────────────────────────────
const windowWidth = ref(0)
const windowHeight = ref(0)

// ── 样式预设 ────────────────────────────────────────────────────────────
const canvasStyleId = ref(DEFAULT_CANVAS_STYLE_ID)
const cardStyleId = ref(DEFAULT_CARD_STYLE_ID)
// 星空背景图 data URI（通过 <image> 标签渲染，不使用CSS background-image）
const starryBgSrc = ref('')

function refreshStarryBg() {
	starryBgSrc.value = generateStarryBgImage(canvasWidth.value, canvasHeight.value)
}

// 卡片样式 & 连线样式（从 styles 模块注入）
const { currentCardPreset, cardStyleConfig, setCardStyle: setCardStyleBase } = useCardStyles({ cardStyleId })
const { currentCanvasPreset, isStarryMode, canvasContainerStyle, canvasLineColor, setCanvasStyle: setCanvasStyleBase } = useLineStyles({
	canvasStyleId,
	canvasWidth,
	canvasHeight,
})

// ── 菜单态 ──────────────────────────────────────────────────────────────
const displaySiblings = ref(true)
const currentSelectCard = ref({})
const popupVisible = ref(false)
const currentMenuType = ref('menu')
const privacyPopupVisible = ref(false)

// ── 添加家庭上下文 ──────────────────────────────────────────────────────
const addFamilyContext = ref({})
const addUserUseTmp = ref(false)
const searchId = ref('')
const searchResults = ref([])
const addTmpUserData = ref({ username: '', gender_index: 1, birthday: '' })

// ── 家庭快照（修改关系弹窗用） ──────────────────────────────────────────
const familySnapshotLoading = ref(false)
const parentFamilyData = ref({})
const childFamilyData = ref([])
const familyEditPopupVisible = ref(false)
const familyAddPopupVisible = ref(false)
// 当前编辑的子家庭 family_id（'' 表示新建子家庭；切换面板用）
const currentEditFamilyId = ref('')

// ── 隐私设置 ────────────────────────────────────────────────────────────
const privacySettingLoading = ref(false)
const privacySettingState = ref({
	show_career: true,
	member_show_career: true,
	member_show_userinfo: true,
	visible_level: 99,
	share_id: '',
	default_career: true,
	share_title: '',
})
const careerShareList = ref([])
const careerShareListLoading = ref(false)
const careerSharePopupVisible = ref(false)
const careerSharePopupTab = ref(0)

// ── 替换邀请 ────────────────────────────────────────────────────────────
const replaceInviteData = ref({ invite_code: '', qr_code_base64: '', h5_qrcode_base64: '', h5_share_url: '', target_uid: '' })
const replaceInvitePopupVisible = ref(false)

// ── 计算属性 ────────────────────────────────────────────────────────────
const stateStorageKey = computed(() => `${TREE_STORAGE_KEYS.state}:${rootUid.value || 'anonymous'}`)
const cardStorageKey = computed(() => `${TREE_STORAGE_KEYS.cardList}:${rootUid.value || 'anonymous'}`)
const lineStorageKey = computed(() => `${TREE_STORAGE_KEYS.lineList}:${rootUid.value || 'anonymous'}`)

const showExperienceLoginBanner = computed(() => String(currentMyUid.value || '').trim() === String(experienceUid || '').trim())

const selectedCareerVisible = computed(() => Boolean(privacySettingState.value?.show_career ?? true))
const selectedCareerShareId = computed(() => String(privacySettingState.value?.share_id || '').trim())
const careerShareMode = computed(() => Boolean(privacySettingState.value?.default_career ?? true) ? 'all' : 'selected')
const selectedCanViewLevel = computed(() => {
	const rawValue = Number(privacySettingState.value?.visible_level ?? 99)
	if (rawValue >= 99) return 5
	return Math.max(0, Math.min(rawValue, 4))
})

const selectedCareerShareTitle = computed(() => {
	const savedTitle = String(privacySettingState.value?.share_title || '').trim()
	if (savedTitle) return savedTitle
	const matchedItem = careerShareList.value.find(item => String(item?.share_id || '').trim() === selectedCareerShareId.value)
	if (matchedItem) {
		return String(matchedItem.title || '').trim() || selectedCareerShareId.value
	}
	return selectedCareerShareId.value
})

const currentCardUserinfo = computed(() => {
	const safeUid = String(currentSelectCard.value?.uid || '').trim()
	if (!safeUid) return {}
	return getCachedUser(safeUid) || {}
})

const currentCareerPrivacySetting = computed(() => {
	const userPrivacySetting = currentCardUserinfo.value?.privacy_setting
	if (userPrivacySetting && typeof userPrivacySetting === 'object') {
		return userPrivacySetting
	}
	const cardPrivacySetting = currentSelectCard.value?.privacy_setting
	if (cardPrivacySetting && typeof cardPrivacySetting === 'object') {
		return cardPrivacySetting
	}
	return {}
})

const showViewCareerButton = computed(() => {
	if (Boolean(currentCardUserinfo.value?.manage)) {
		return true
	}
	return Boolean(currentCareerPrivacySetting.value?.show_career)
})

// ── 持久化方法 ──────────────────────────────────────────────────────────
function saveCanvasData() {
	uni.setStorageSync(cardStorageKey.value, cardList.value)
	uni.setStorageSync(lineStorageKey.value, lineList.value)
}

function restoreCanvasData() {
	const nextCardList = uni.getStorageSync(cardStorageKey.value)
	const nextLineList = uni.getStorageSync(lineStorageKey.value)
	if (!Array.isArray(nextCardList) || !nextCardList.length) {
		return false
	}
	cardList.value = nextCardList
	lineList.value = Array.isArray(nextLineList) ? nextLineList : []
	return true
}

function savePageState() {
	uni.setStorageSync(stateStorageKey.value, {
		offsetX: offsetX.value,
		offsetY: offsetY.value,
		scale: scale.value,
		displaySiblings: displaySiblings.value,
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
	displaySiblings.value = Boolean(state.displaySiblings ?? true)
	const storedCanvasId = String(state.canvasStyleId || '').trim()
	const storedCardId = String(state.cardStyleId || '').trim()
	// 一次性升级：仍是旧默认（星空 + 经典蓝粉）的用户，自动切到新的「宣纸暖棕 + 宣纸本色」
	const useLegacyDefault = (!storedCanvasId || storedCanvasId === 'starry') && (!storedCardId || storedCardId === 'classic' || storedCardId === 'paper')
	const nextCanvasId = useLegacyDefault ? DEFAULT_CANVAS_STYLE_ID : storedCanvasId
	const nextCardId = useLegacyDefault ? DEFAULT_CARD_STYLE_ID : storedCardId
	if (nextCanvasId && CANVAS_STYLE_PRESETS.some(item => item.id === nextCanvasId)) {
		canvasStyleId.value = nextCanvasId
		if (nextCanvasId === STARRY_STYLE_ID) refreshStarryBg()
	}
	if (nextCardId && CARD_STYLE_PRESETS.some(item => item.id === nextCardId)) {
		cardStyleId.value = nextCardId
	}
	return true
}

function restoreCenter() {
	offsetX.value = -(canvasWidth.value / 2) + (windowWidth.value / 2)
	offsetY.value = -(canvasHeight.value / 2) + (windowHeight.value / 2)
	scale.value = 1
}

// ── 菜单操作 ────────────────────────────────────────────────────────────
function openCardMenu(cardInfo = {}) {
	currentSelectCard.value = cardInfo || {}
	currentMenuType.value = 'menu'
	popupVisible.value = true
}

function closeCardMenu() {
	popupVisible.value = false
	currentMenuType.value = 'menu'
	addFamilyContext.value = {}
}

/**
 * 关闭全部弹窗与侧边菜单（页面 onShow 初始化用）
 * 覆盖：右侧菜单、修改关系、添加成员、隐私设置、生涯分享、替换邀请
 * 仅重置显隐状态，不清画布数据与用户草稿输入
 */
function closeAllPopups() {
	popupVisible.value = false
	currentMenuType.value = 'menu'
	privacyPopupVisible.value = false
	familyEditPopupVisible.value = false
	familyAddPopupVisible.value = false
	careerSharePopupVisible.value = false
	replaceInvitePopupVisible.value = false
	addFamilyContext.value = {}
}

function switchMenuType(nextType = 'menu') {
	currentMenuType.value = String(nextType || 'menu').trim() || 'menu'
}

function setAddFamilyContext(context = {}) {
	addFamilyContext.value = context || {}
}

function menuBack() {
	if (currentMenuType.value === 'menu') {
		closeCardMenu()
		return
	}
	currentMenuType.value = 'menu'
}

// ── 视口缩放 ────────────────────────────────────────────────────────────
function updateScale(action) {
	if (action === 'in') {
		scale.value = Math.min(TREE_SCALE_LIMIT.max, Number((scale.value + TREE_SCALE_LIMIT.step).toFixed(2)))
	} else if (action === 'out') {
		scale.value = Math.max(TREE_SCALE_LIMIT.min, Number((scale.value - TREE_SCALE_LIMIT.step).toFixed(2)))
	} else {
		scale.value = 1
	}
	savePageState()
}

// ── 添加成员草稿 ────────────────────────────────────────────────────────
function resetAddFamilyDraft() {
	searchId.value = ''
	searchResults.value = []
	addUserUseTmp.value = false
	addTmpUserData.value = { username: '', gender_index: 1, birthday: '' }
	const relationship = String(addFamilyContext.value?.relationship || '').trim()
	if (relationship === 'man') {
		addTmpUserData.value = { ...addTmpUserData.value, gender_index: 1 }
	}
	if (relationship === 'woman') {
		addTmpUserData.value = { ...addTmpUserData.value, gender_index: 2 }
	}
}

// ── 用户态同步 ──────────────────────────────────────────────────────────
function syncCurrentMyUid() {
	currentMyUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}

function applyRouteParams(options = {}) {
	rootUid.value = String(options.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}

function syncWindowSize() {
	const systemInfo = uni.getSystemInfoSync()
	windowWidth.value = Number(systemInfo.windowWidth || 0)
	windowHeight.value = Number(systemInfo.windowHeight || 0)
}

// ── 工具方法 ────────────────────────────────────────────────────────────
function isGeneratedPlaceholderUid(uid) {
	return /^5\d+$/.test(String(uid || '').trim())
}

function setCanvasStyle(presetId) {
	setCanvasStyleBase(presetId, { onStarry: refreshStarryBg })
	savePageState()
}

function setCardStyle(presetId) {
	setCardStyleBase(presetId)
	savePageState()
}

export function useFamilyTreeStore() {
	return {
		// 用户态
		rootUid,
		currentMyUid,
		experienceUid,
		syncCurrentMyUid,
		applyRouteParams,
		// 画布态
		canvasWidth,
		canvasHeight,
		offsetX,
		offsetY,
		scale,
		cardList,
		lineList,
		saveCanvasData,
		restoreCanvasData,
		savePageState,
		restorePageState,
		restoreCenter,
		updateScale,
		// 视口态
		windowWidth,
		windowHeight,
		syncWindowSize,
		// 菜单态
		displaySiblings,
		currentSelectCard,
		popupVisible,
		currentMenuType,
		privacyPopupVisible,
		openCardMenu,
		closeCardMenu,
		closeAllPopups,
		switchMenuType,
		setAddFamilyContext,
		menuBack,
		// 添加家庭
		addFamilyContext,
		addUserUseTmp,
		searchId,
		searchResults,
		addTmpUserData,
		resetAddFamilyDraft,
		// 家庭快照
		familySnapshotLoading,
		parentFamilyData,
		childFamilyData,
		familyEditPopupVisible,
		familyAddPopupVisible,
		currentEditFamilyId,
		// 隐私设置
		privacySettingLoading,
		privacySettingState,
		careerShareList,
		careerShareListLoading,
		careerSharePopupVisible,
		careerSharePopupTab,
		replaceInviteData,
		replaceInvitePopupVisible,
		// 计算属性
		stateStorageKey,
		cardStorageKey,
		lineStorageKey,
		showExperienceLoginBanner,
		selectedCareerVisible,
		selectedCareerShareId,
		careerShareMode,
		selectedCanViewLevel,
		selectedCareerShareTitle,
		currentCardUserinfo,
		currentCareerPrivacySetting,
		showViewCareerButton,
		// 常量（供模板使用）
		canViewLevelLabels: CAN_VIEW_LEVEL_LABELS,
		canvasStylePresets: CANVAS_STYLE_PRESETS,
		cardStylePresets: CARD_STYLE_PRESETS,
		// 样式预设
		canvasStyleId,
		cardStyleId,
		currentCanvasPreset,
		currentCardPreset,
		canvasContainerStyle,
		isStarryMode,
		canvasLineColor,
		cardStyleConfig,
		setCanvasStyle,
		setCardStyle,
		refreshStarryBg,
		starryBgSrc,
		// 工具方法
		isGeneratedPlaceholderUid,
	}
}
