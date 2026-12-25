<template>
	<!-- v-if 遮罩实现（与 orgtree 的 OrgEditRelationPopup 一致），避免 uni-popup 状态机竞态导致二次打开失效 -->
	<view v-if="visible" class="edit-mask" @click="handleClose">
		<view class="edit-popup" @click.stop>
			<!-- 标题栏 -->
			<FamilyDialogHeader title="修改关系" @close="handleClose">
				<view class="switch-family-btn" @click="toggleSwitchPanel">
					<text class="switch-family-label">切换子家庭</text>
					<uni-icons :type="showFamilySwitchPanel ? 'up' : 'down'" size="12" color="var(--vus-primary-dark)" />
				</view>
				<view class="question-mark" aria-label="子家庭说明" @click.stop="showSwitchHint = true">?</view>
			</FamilyDialogHeader>

			<!-- 共享编辑提示 -->
			<view v-if="!familySnapshotLoading" class="edit-tip">
				<text class="edit-tip-lead">点空白卡片添加成员，拖动查看关系图</text>
				<text class="edit-tip-text">族谱由家人共同编辑。添加申请需该家庭的父母和被添加人同意，可在消息中心查看审批进度。</text>
			</view>

			<!-- 切换子家庭问号提示 -->
			<view v-if="showSwitchHint" class="switch-hint-mask" @click="showSwitchHint = false">
				<view class="switch-hint-card" @click.stop>
					<text class="edit-tip-lead">子家庭说明</text>
					<text class="switch-hint-text">针对重组过家庭的情况，可切换查看/编辑不同的子家庭。新建家庭用于建立全新的子家庭关系。</text>
					<text class="switch-hint-close" @click="showSwitchHint = false">知道了</text>
				</view>
			</view>

			<!-- 子家庭切换面板 -->
			<view v-if="showFamilySwitchPanel && !familySnapshotLoading" class="family-switch-panel">
				<view
					v-for="(family, idx) in switchableFamilies"
					:key="family.selectedKey"
					class="family-switch-item"
					:class="{ active: family.selectedKey === activeFamilyKey || (family.selectedKey !== 'new' && !activeFamilyKey && idx === 0) }"
					@click="switchFamily(family)"
				>
					<text class="family-switch-label">{{ family.label }}</text>
					<text v-if="family.familyId && idx === 0" class="primary-tag">主要</text>
					<text v-if="family.familyId && idx > 0" class="set-primary-btn" @click.stop="setPrimary(family)">设为主要</text>
				</view>
			</view>

			<!-- 加载中 -->
			<view v-if="familySnapshotLoading" class="popup-loading">
				<text>正在加载家庭关系...</text>
			</view>

			<!-- 关系图 -->
			<view v-else class="popup-body">
				<view class="relation-scroll">
					<RelationGraph
						:card-style-config="paperCard"
						:relation-data="relationData"
						:canvas-width="canvasWidth"
						:canvas-height="canvasHeight"
						:get-userinfo="getUserinfo"
						:active-uid="currentUid"
						:show-delete="canManage"
						:non-deletable-uids="nonDeletableUids"
						:draggable="true"
						@blank-card-click="handleBlankCardClick"
						@delete-card="handleDeleteCard"
					/>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import FamilyDialogHeader from './FamilyDialogHeader.vue'
import { ref, computed, watch } from 'vue'
import { CARD_STYLE_PRESETS } from '@/components/tree-style-switcher/stylePresets'
import RelationGraph from '@/components/relation-graph/RelationGraph.vue'
import { requestSetPrimaryChildFamily } from '../../adapters/familyTreeApi'

const props = defineProps({
	visible: { type: Boolean, default: false },
	currentUid: { type: String, default: '' },
	userinfo: { type: Object, default: () => ({}) },
	familySnapshotLoading: { type: Boolean, default: false },
	parentFamilyData: { type: Object, default: () => ({}) },
	childFamilyData: { type: Array, default: () => [] },
	getUserinfo: { type: Function, default: null },
})

const emit = defineEmits([
	'update:visible',
	'open-add-card',
	'delete-family-member',
	'refresh-family-snapshot',
])

// 子家庭切换状态：'' = 默认（首个含当前用户的子家庭），'new' = 新建子家庭，其它 = 指定 family_id
const paperCard = CARD_STYLE_PRESETS.find(item => item.id === 'paper')?.card
const activeFamilyKey = ref('')
const showFamilySwitchPanel = ref(false)
const showSwitchHint = ref(false)

// 画布尺寸与弹窗内容区一致，卡片缩小适配
const canvasWidth = computed(() => 600)
const canvasHeight = computed(() => 480)

const canManage = computed(() => Boolean(props.userinfo?.manage))
const selectedGenderIndex = computed(() => Number(props.userinfo?.gender_index ?? props.userinfo?.gender ?? 3))

const nonDeletableUids = computed(() => {
	return [String(props.currentUid || '').trim()].filter(Boolean)
})

const parentFamilyId = computed(() => {
	const raw = String(props.parentFamilyData?.layer_id || props.parentFamilyData?.family_id || '').trim()
	// 邀请人无父家庭时用 'new_parent' 占位，后端 join_family_by_invite 会自动创建 family_layer
	return raw || 'new_parent'
})

// 统一构建关系数据（缺失成员携带 blankContext，由 builder 生成空白卡片）
const relationData = computed(() => {
	const currentUid = String(props.currentUid || '').trim()
	const currentGender = selectedGenderIndex.value // 1男 2女

	// ---------- 父家庭 ----------
	const pf = props.parentFamilyData || {}
	const pfParentList = Array.isArray(pf.parent_uids_list) ? pf.parent_uids_list : []
	const pfManUid = String(pfParentList[0] || pf.man_uid || pf.man || '').trim()
	const pfWomanUid = String(pfParentList[1] || pf.woman_uid || pf.woman || '').trim()
	const pfChilds = Array.isArray(pf.child_uids_list) ? pf.child_uids_list : (Array.isArray(pf.child_uids) ? pf.child_uids : [])

	const parentFamily = {
		familyId: parentFamilyId.value,
		man: pfManUid ? { uid: pfManUid } : { blankContext: { familyType: 'parent', relationship: 'man', familyId: parentFamilyId.value } },
		woman: pfWomanUid ? { uid: pfWomanUid } : { blankContext: { familyType: 'parent', relationship: 'woman', familyId: parentFamilyId.value } },
		childs: pfChilds
			.filter(uid => String(uid || '').trim() && String(uid).trim() !== currentUid)
			.map(uid => ({ uid: String(uid).trim() })),
	}

	// ---------- 子家庭（按 activeFamilyKey 选择；默认取首个含当前用户的子家庭） ----------
	const families = Array.isArray(props.childFamilyData) ? props.childFamilyData : []
	let myFamily = null
	if (activeFamilyKey.value === 'new') {
		// 新建子家庭：当前用户 + 空配偶 + 空子女
		myFamily = null
	} else if (activeFamilyKey.value) {
		// 切换到指定子家庭
		myFamily = families.find(item => String(item?.layer_id || item?.family_id || '').trim() === activeFamilyKey.value) || null
	} else {
		// 默认：取首个包含当前用户的子家庭
		myFamily = families.find(item => {
			const pList = Array.isArray(item?.parent_uids_list) ? item.parent_uids_list : []
			return pList.some(p => String(p || '').trim() === currentUid)
		}) || null
	}

	const childFamilyId = myFamily ? String(myFamily.layer_id || myFamily.family_id || '').trim() : 'new_child'

	let spouseUid = ''
	let childUidList = []
	if (myFamily) {
		const pList = Array.isArray(myFamily.parent_uids_list) ? myFamily.parent_uids_list : []
		const manUid = String(pList[0] || myFamily.man_uid || myFamily.man || '').trim()
		const womanUid = String(pList[1] || myFamily.woman_uid || myFamily.woman || '').trim()
		spouseUid = currentGender === 1 ? womanUid : manUid
		childUidList = Array.isArray(myFamily.child_uids_list) ? myFamily.child_uids_list : (Array.isArray(myFamily.child_uids) ? myFamily.child_uids : [])
	}

	const spouseRelationship = currentGender === 1 ? 'woman' : 'man'
	const childFamily = {
		familyId: childFamilyId,
		spouse: spouseUid ? { uid: spouseUid } : { blankContext: { familyType: 'child', relationship: spouseRelationship, familyId: childFamilyId } },
		childs: childUidList.filter(uid => String(uid || '').trim()).map(uid => ({ uid: String(uid).trim() })),
	}

	return { centerUid: currentUid, centerGender: currentGender, layoutSpouseSide: 'left', displayMode: 'both', showAddSlots: true, parentFamily, childFamily }
})

// 可切换的子家庭列表（末尾追加"新建子家庭"选项）
const switchableFamilies = computed(() => {
	const families = Array.isArray(props.childFamilyData) ? props.childFamilyData : []
	const list = families.map((item, idx) => {
		const fid = String(item?.layer_id || item?.family_id || '').trim()
		return {
			selectedKey: fid || `existing_${idx}`,
			familyId: fid,
			label: `子家庭 ${idx + 1}`,
		}
	})
	list.push({ selectedKey: 'new', familyId: '', label: '新建子家庭' })
	return list
})

// 每次打开重置子家庭切换状态（v-if 直接由 visible 驱动渲染，无需手动 open/close）
watch(
	() => props.visible,
	(next) => {
		if (next) {
			activeFamilyKey.value = ''
			showFamilySwitchPanel.value = false
			showSwitchHint.value = false
		}
	}
)

function toggleSwitchPanel() {
	showFamilySwitchPanel.value = !showFamilySwitchPanel.value
}

function switchFamily(family) {
	activeFamilyKey.value = family.selectedKey === 'new' ? 'new' : (family.familyId || '')
	showFamilySwitchPanel.value = false
}

async function setPrimary(family) {
	const targetUid = String(props.currentUid || '').trim()
	const familyId = family.familyId
	if (!targetUid || !familyId) return
	const res = await requestSetPrimaryChildFamily({ uid: targetUid, family_id: familyId })
	if (res?.code === 200) {
		uni.showToast({ title: '已设为主要', icon: 'success' })
		emit('refresh-family-snapshot')
	}
}

function handleClose() {
	emit('update:visible', false)
}

// 点击空白卡片 -> 设置添加上下文，展开表单
function handleBlankCardClick(cardInfo) {
	const context = cardInfo?.blankContext
	if (context) {
		emit('open-add-card', context)
	}
}

function handleDeleteCard(cardInfo) {
	const uid = String(cardInfo?.uid || '').trim()
	if (!uid) return
	const familyContext = findMemberContext(uid)
	if (familyContext) {
		emit('delete-family-member', familyContext)
	}
}

function findMemberContext(uid) {
	const safeUid = String(uid).trim()
	const center = String(props.currentUid || '').trim()
	if (safeUid === center) return null

	// 父家庭
	const pf = props.parentFamilyData || {}
	const parentUidList = Array.isArray(pf.parent_uids_list) ? pf.parent_uids_list : []
	const manUid = String(parentUidList[0] || pf.man_uid || pf.man || '').trim()
	const womanUid = String(parentUidList[1] || pf.woman_uid || pf.woman || '').trim()
	if (safeUid === manUid) {
		return { familyType: 'parent', relationship: 'man', uid: safeUid, familyId: parentFamilyId.value }
	}
	if (safeUid === womanUid) {
		return { familyType: 'parent', relationship: 'woman', uid: safeUid, familyId: parentFamilyId.value }
	}
	const pfChilds = Array.isArray(pf.child_uids_list) ? pf.child_uids_list : (Array.isArray(pf.child_uids) ? pf.child_uids : [])
	if (pfChilds.some(c => String(c).trim() === safeUid)) {
		return { familyType: 'parent', relationship: 'child', uid: safeUid, familyId: parentFamilyId.value }
	}

	// 子家庭
	const families = Array.isArray(props.childFamilyData) ? props.childFamilyData : []
	for (const item of families) {
		const pList = Array.isArray(item?.parent_uids_list) ? item.parent_uids_list : []
		const mUid = String(pList[0] || item?.man_uid || item?.man || '').trim()
		const wUid = String(pList[1] || item?.woman_uid || item?.woman || '').trim()
		const fid = String(item?.layer_id || item?.family_id || '').trim()
		if (safeUid === mUid) return { familyType: 'child', relationship: 'man', uid: safeUid, familyId: fid }
		if (safeUid === wUid) return { familyType: 'child', relationship: 'woman', uid: safeUid, familyId: fid }
		const cList = Array.isArray(item?.child_uids_list) ? item.child_uids_list : (Array.isArray(item?.child_uids) ? item.child_uids : [])
		if (cList.some(c => String(c).trim() === safeUid)) {
			return { familyType: 'child', relationship: 'child', uid: safeUid, familyId: fid }
		}
	}
	return null
}
</script>

<style scoped>
/* 遮罩层：fixed 全屏，z-index 需高于右侧菜单遮罩（z-index 50） */
.edit-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(40, 28, 22, 0.4);
	z-index: 60;
	display: flex;
	align-items: center;
	justify-content: center;
}

.edit-popup {
	width: 680rpx;
	height: 80vh;
	max-height: 85vh;
	border-radius: 28rpx;
	background: var(--vus-bg-card);
	box-shadow: var(--vus-shadow-lg);
	display: flex;
	flex-direction: column;
	overflow: hidden;
	position: relative;
}




.switch-family-btn {
	display: flex;
	align-items: center;
	padding: 12rpx 16rpx;
	gap: 8rpx;
	border-radius: 30rpx;
	background: rgba(138, 109, 59, 0.1);
}

.switch-family-label {
	font-size: 22rpx;
	color: #6d4020;
}

.question-mark {
	width: 52rpx;
	height: 52rpx;
	text-align: center;
	line-height: 52rpx;
	border-radius: 50%;
	background: #efe2ca;
	color: var(--vus-primary-dark);
	font-size: 28rpx;
}

.switch-hint-mask {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: rgba(0, 0, 0, 0.35);
	z-index: 90;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 40rpx;
}

.switch-hint-card {
	width: 100%;
	background: var(--vus-bg-card);
	box-sizing: border-box;
	border-radius: 20rpx;
	padding: 32rpx 28rpx 24rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 20rpx;
}

.switch-hint-text {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	line-height: 1.6;
	text-align: center;
}

.switch-hint-close {
	padding: 18rpx 64rpx;
	border-radius: 18rpx;
	background: var(--vus-primary-dark);
	color: #fff;
	font-size: 26rpx;
}

.family-switch-panel {
	padding: 16rpx 28rpx;
	background: rgba(138, 75, 42, 0.04);
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	max-height: 24vh;
	flex-shrink: 0;
	overflow-y: auto;
}

.family-switch-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 16rpx 20rpx;
	border-radius: 14rpx;
	background: rgba(255, 255, 255, 0.6);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.family-switch-item.active {
	background: rgba(138, 75, 42, 0.14);
	border-color: rgba(138, 75, 42, 0.3);
}

.family-switch-label {
	flex: 1;
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	font-weight: 600;
}

.primary-tag {
	font-size: 20rpx;
	color: #b8814e;
	background: rgba(184, 129, 78, 0.16);
	padding: 4rpx 12rpx;
	border-radius: 10rpx;
}

.set-primary-btn {
	font-size: 22rpx;
	color: #6d4020;
	background: rgba(138, 75, 42, 0.12);
	padding: 6rpx 16rpx;
	border-radius: 12rpx;
}


.edit-tip {
	padding: 20rpx 28rpx;
	border-bottom: 1rpx solid var(--vus-hairline);
}

.edit-tip-lead {
	display: block;
	margin-bottom: 8rpx;
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}
.edit-tip-text {
	display: block;
	font-size: 23rpx;
	line-height: 1.55;
	color: var(--vus-text-secondary);
}

.popup-loading {
	padding: 60rpx;
	text-align: center;
	color: var(--vus-primary);
	font-size: 24rpx;
}

.popup-body {
	flex: 1;
	overflow: hidden;
	display: flex;
	flex-direction: column;
}

.relation-scroll {
	background: radial-gradient(ellipse at center, #fffdf7, #f5ead8);
	width: 100%;
	flex: 1;
	overflow: hidden;
}

.add-form-section {
	border-top: 4rpx solid rgba(138, 109, 59, 0.12);
	padding: 18rpx 24rpx;
	background: rgba(138, 75, 42, 0.04);
	flex-shrink: 0;
}

.add-form-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 12rpx;
}

.add-form-title {
	font-size: 26rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.add-form-close {
	font-size: 36rpx;
	color: var(--vus-primary);
	line-height: 1;
}

.switch-box {
	display: flex;
	gap: 10rpx;
	margin-bottom: 12rpx;
}

.switch-button {
	flex: 1;
	height: 68rpx;
	line-height: 68rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
	color: #8b6b4e;
	font-size: 22rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.switch-button.active {
	background: rgba(138, 75, 42, 0.14);
	color: #6d4020;
}

.search-section,
.tmp-user-form {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.search-row {
	display: flex;
	gap: 10rpx;
}

.search-input,
.form-input,
.birthday-picker {
	flex: 1;
	min-height: 72rpx;
	padding: 0 18rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.78);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	font-size: 22rpx;
	color: var(--vus-primary-dark);
	display: flex;
	align-items: center;
}

.result-item {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 12rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
}

.result-avatar-wrap {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	overflow: hidden;
	flex-shrink: 0;
}

.result-avatar {
	width: 100%;
	height: 100%;
}

.result-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.result-name {
	font-size: 22rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
	word-break: break-all;
}

.result-meta,
.empty-tips,
.form-label {
	font-size: 20rpx;
	color: var(--vus-primary);
}

.action-button {
	min-width: 88rpx;
	height: 64rpx;
	line-height: 64rpx;
	padding: 0 18rpx;
	border-radius: 14rpx;
	background: rgba(138, 75, 42, 0.12);
	color: #6d4020;
	font-size: 22rpx;
	border: none;
}

.form-item {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.radio-row {
	display: flex;
	gap: 22rpx;
	padding: 6rpx 0;
}

.radio-label {
	font-size: 22rpx;
	color: var(--vus-primary-dark);
}

.confirm-button {
	margin-top: 4rpx;
	width: 100%;
}

.edit-popup { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.popup-body { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.edit-popup { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.popup-body { padding: 12px 16px; }
}
</style>
