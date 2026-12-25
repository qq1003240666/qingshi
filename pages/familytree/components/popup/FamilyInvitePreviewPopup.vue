<template>
	<uni-popup ref="popupRef" type="center" :mask-click="false" @change="handlePopupChange">
		<view class="invite-preview-popup">
			<view class="popup-header">
				<text class="popup-title">{{ popupTitle }}</text>
				<text class="popup-close" @click="handleClose">×</text>
			</view>
			<!-- 顶部提示条：标注邀请人（头像+姓名） + 加入身份说明 -->
			<view v-if="inviterUid || familyRole || isTmpReplace || isOrgInvite" class="invite-banner">
				<view v-if="inviterUid" class="inviter-row">
					<image class="inviter-avatar" :src="inviterAvatar" mode="aspectFill"></image>
					<view class="inviter-info">
						<text class="inviter-label">邀请人</text>
						<text class="inviter-name">{{ inviterName }}</text>
					</view>
				</view>
				<!-- 组织邀请：组织信息行 -->
				<view v-if="isOrgInvite" class="tmp-replace-row">
					<image class="tmp-avatar" :src="orgAvatar" mode="aspectFill"></image>
					<view class="tmp-info">
						<text class="tmp-label">邀请加入的组织</text>
						<text class="tmp-name">{{ orgName }}</text>
					</view>
				</view>
				<text v-if="isOrgInvite" class="invite-role-text">
					你将以<text class="invite-role-strong">{{ orgRoleLabel }}</text>的身份加入该组织
				</text>
				<!-- tmp_replace：替换虚拟用户提示 -->
				<view v-if="isTmpReplace && tmpUserInfo" class="tmp-replace-row">
					<image class="tmp-avatar" :src="tmpUserAvatar" mode="aspectFill"></image>
					<view class="tmp-info">
						<text class="tmp-label">将替换的虚拟用户</text>
						<text class="tmp-name">{{ tmpUserNickname }}</text>
					</view>
				</view>
				<text v-if="isTmpReplace" class="invite-role-text">
					您将替换上述虚拟用户<text class="invite-role-strong">{{ tmpUserNickname }}</text>，继承其家庭关系
				</text>
				<text v-else-if="!isOrgInvite && familyRole" class="invite-role-text">
					你将以<text class="invite-role-strong">{{ familyRole }}</text>的身份加入 {{ inviterName }} 的家庭，成为该家庭中的一员
				</text>
			</view>
			<view class="popup-body">
				<view v-if="loading" class="loading-tips">
					<text>加载家庭关系中...</text>
				</view>
				<view v-else-if="relationData.centerUid" class="graph-wrap">
					<RelationGraph
						:relation-data="relationData"
						:canvas-width="620"
						:canvas-height="460"
						:card-width="56"
						:card-height="92"
						:get-userinfo="getMemberUserinfo"
						:inviter-uid="inviterUid"
						:show-add-slots="false"
						:draggable="true"
					/>
				</view>
				<view v-else class="empty-tips">
					<text>暂无关系数据</text>
				</view>
			</view>
			<!-- 底部确认按钮：用户查看关系图后方可执行登录 -->
			<view v-if="!loading && relationData.centerUid" class="popup-footer">
				<text class="confirm-tip vus-color--gray">{{ confirmTipText }}</text>
				<button class="qs-button confirm-button" :disabled="confirming" @click="handleConfirm">
					{{ confirming ? '处理中...' : confirmButtonText }}
				</button>
			</view>
		</view>
	</uni-popup>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import RelationGraph from '@/components/relation-graph/RelationGraph.vue'
import { buildLayerPreviewData } from '@/components/relation-graph/layerPreviewBuilder'
import { APP_CONFIG } from '@/config/app'
import { getCachedUser, getUserinfo } from '@/utils/userCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	inviterUid: { type: String, default: '' },
	familyId: { type: String, default: '' },
	familyType: { type: String, default: '' },     // parent / child
	role: { type: String, default: '' },            // man / woman / child
	familyRole: { type: String, default: '' },      // 中文角色标签
	familyLayerData: { type: Object, default: null }, // 真实 family_id 时由父组件传入的 family_layer 文档
	loading: { type: Boolean, default: false },
	// 场景 5：虚拟用户替换邀请
	inviteType: { type: String, default: '' },        // register_join / tmp_replace
	tmpUserInfo: { type: Object, default: null },     // 虚拟用户的公开资料
	tmpUserFamilyPreview: { type: Array, default: () => [] }, // 虚拟用户的家庭关系预览
	// 组织邀请：inviteKind='org' 时按 orgInfo 渲染组织关系预览（与 inviteAccept 落地页共用本弹窗）
	inviteKind: { type: String, default: 'family' },  // family / org
	orgInfo: { type: Object, default: null },         // 组织邀请信息（anchor_uid/layer_type/role/layer_id/source_org_data/org_name/org_avatar）
	anchorUid: { type: String, default: '' },         // 被点击/被修改关系的锚点成员（缺省回退 inviterUid）
	members: { type: Array, default: () => [] },      // 邀请相关成员公开摘要（未登录/无缓存时兜底头像与姓名）
	// 当前用户 uid：扫码落地页显式传入（体验登录/未登录传空串）；不传时回退本地存储并排除体验用户
	myUid: { type: String, default: null },
	// 底部确认按钮文案（ inviteAccept 已登录场景覆盖默认值 ）
	confirmText: { type: String, default: '' },
	confirmTip: { type: String, default: '' },
})

const emit = defineEmits(['update:visible', 'confirm-join'])

const popupRef = ref(null)
const confirming = ref(false)

function handleClose() {
	emit('update:visible', false)
}

function handlePopupChange(event) {
	if (!event?.show) {
		emit('update:visible', false)
	}
}

function handleConfirm() {
	if (confirming.value) return
	confirming.value = true
	emit('confirm-join')
}

function resetConfirming() {
	confirming.value = false
}

defineExpose({ resetConfirming })

// 邀请相关成员公开摘要 → uid 索引（未登录/本地无缓存时兜底展示头像与姓名）
const memberInfoMap = computed(() => {
	const map = {}
	;(Array.isArray(props.members) ? props.members : []).forEach((item) => {
		const uid = String(item?.uid || '').trim()
		if (uid) map[uid] = item
	})
	return map
})

// 同步读取缓存（与 useCard.getCardUserinfo 相同模式：同步返回缓存，异步拉取触发响应式更新）
function getCachedUserinfoSync(uid) {
	const safeUid = String(uid || '').trim()
	// 空白卡片和"您"卡片不请求用户信息
	if (!safeUid || safeUid.startsWith('_blank_') || safeUid.startsWith('_me_')) return {}
	const cached = getCachedUser(safeUid) || {}
	if (cached.uid) return cached
	// 后端 members 摘要兜底（扫码落地页未登录场景）
	const summary = memberInfoMap.value[safeUid]
	if (summary) {
		return {
			uid: safeUid,
			nickname: summary.nickname,
			username: summary.username || summary.nickname,
			avatar: summary.avatar,
			avatar_display_url: summary.avatar,
			gender: summary.gender,
			gender_index: summary.gender,
		}
	}
	// 未缓存则异步拉取，拉取后缓存更新会触发 computed 重新计算
	getUserinfo(safeUid).catch(() => {})
	return cached
}

// 邀请人信息（从 userCache 取，确保头像和姓名展示）
const inviterInfo = computed(() => {
	const uid = String(props.inviterUid || '').trim()
	if (!uid) return {}
	return getCachedUserinfoSync(uid)
})

const inviterName = computed(() => {
	const info = inviterInfo.value
	return String(info.nickname || info.username || '').trim() || '邀请人'
})

const inviterAvatar = computed(() => {
	const info = inviterInfo.value
	return info.avatar_display_url || info.avatar || info.avatar_url || '/static/navigationbar/profile.png'
})

// 是否为虚拟用户替换邀请（场景 5）
const isTmpReplace = computed(() => String(props.inviteType || '').trim() === 'tmp_replace')

// 虚拟用户资料字段
const tmpUserNickname = computed(() => {
	const info = props.tmpUserInfo || {}
	return String(info.nickname || info.username || '').trim() || '虚拟用户'
})

const tmpUserAvatar = computed(() => {
	const info = props.tmpUserInfo || {}
	return String(info.avatar || info.avatar_url || '').trim() || '/static/navigationbar/profile.png'
})

// 虚拟用户性别，用于推断其在新家庭拓扑中的位置
const tmpUserGender = computed(() => {
	const info = props.tmpUserInfo || {}
	const g = Number(info.gender || 0)
	return g === 1 || g === 2 ? g : 0
})

// ============== 通用：中心卡 / 组织邀请 / 文案 ==============
// 已登录（存在真实登录用户）时中心卡显示真实头像与名字；未登录/体验登录保留"您"占位
const storageMyUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
const effectiveMyUid = computed(() => {
	if (props.myUid !== null && props.myUid !== undefined) {
		return String(props.myUid || '').trim()
	}
	const experienceUid = String(APP_CONFIG.experienceUser?.uid || '').trim()
	return storageMyUid && storageMyUid !== experienceUid ? storageMyUid : ''
})
const ME_UID = '_me_'
const centerUidValue = computed(() => effectiveMyUid.value || ME_UID)

// 已登录时优先用本人真实性别决定配偶左右布局；否则按加入身份推导
function resolveCenterGender(roleGender) {
	if (effectiveMyUid.value) {
		const info = getCachedUserinfoSync(effectiveMyUid.value)
		const g = Number(info?.gender ?? info?.gender_index ?? 0)
		if (g === 1 || g === 2) return g
	}
	return roleGender
}

// 组织邀请
const isOrgInvite = computed(() => String(props.inviteKind || '').trim() === 'org')
const orgName = computed(() => String(props.orgInfo?.org_name || '').trim() || '组织')
const orgAvatar = computed(() => String(props.orgInfo?.org_avatar || '').trim() || '/static/navigationbar/profile.png')
const orgRoleLabel = computed(() => String(props.orgInfo?.direction_label || '下级').trim() || '下级')

const popupTitle = computed(() => {
	if (isOrgInvite.value) return '查看即将加入的组织'
	return isTmpReplace.value ? '查看即将继承的家庭' : '查看即将加入的家庭'
})
const confirmButtonText = computed(() => {
	if (props.confirmText) return props.confirmText
	return isTmpReplace.value ? '确认替换并登录' : '确认加入并登录'
})
const confirmTipText = computed(() => String(props.confirmTip || '').trim() || '请确认上述关系后，再继续登录注册')

// 普通空白 blankContext
function makePlainBlank(familyType, relationship, familyId = '') {
	return { blankContext: { familyType, relationship, familyId } }
}

// 族谱/组织通用的锚点成员（被点击/被修改关系的用户，缺省回退邀请人）
const anchorUidValue = computed(() => String(props.anchorUid || '').trim() || String(props.inviterUid || '').trim())

// 锚点成员性别（占位层合成用；与后端 _join_family_by_invite_with_new_layer 默认按男性占位一致）
function resolveAnchorGender() {
	const info = getCachedUserinfoSync(anchorUidValue.value) || {}
	const g = Number(info.gender ?? info.gender_index ?? 0)
	return g === 1 || g === 2 ? g : 1
}

/**
 * 邀请预览统一走共享单层构建器（invite 风格：中心=您/当前登录用户，锚点成员高亮边框，无添加/删除卡）
 *
 * 视角由「邀请角色」决定，必须与后端落位保持一致（join_family_by_invite / add_user_to_family_layer）：
 * - role=man/woman（父亲/母亲/丈夫/妻子）→ 您在父母世代：blood 子家庭视角（中心=您，配偶位=层内另一位父母或锚点，子女行=层内子女）
 * - role=child（兄弟姐妹/子女）        → 您在子女世代：blood 父家庭视角（父/母位=层内父母，您与层内子女同排）
 * 落位层数据：
 * - 真实 family_id → 用 familyLayerData 原样渲染（family_type 不再决定视角）
 * - new_parent 占位 → 锚点尚无父家庭：合成层 child_uids_list=[锚点]（后端会把锚点作为子女、您作为父母建层）
 * - new_child 占位  → 锚点尚无子家庭：合成层 parent_uids_list=[锚点按性别占位]（后端会把锚点作为父母建层，锚点性别未知时按男性占位）
 */
function buildFamilyInviteRelationData() {
	const role = String(props.role || '').trim()
	const familyId = String(props.familyId || '').trim()
	const anchor = anchorUidValue.value
	// 您在子女世代（兄弟姐妹/子女）→ 父家庭视角；否则（父母/配偶）→ 子家庭视角
	const isChildGeneration = role === 'child'
	// man/woman 由邀请角色固定性别（决定父/母或配偶占位）；child 用本人真实性别（决定同排左右）
	const centerGender = role === 'man' ? 1 : role === 'woman' ? 2 : resolveCenterGender(3)

	let layer = props.familyLayerData || null
	if (familyId === 'new_parent') {
		// 锚点尚无父家庭：新建层，锚点在子女行
		layer = { layer_id: 'new_parent', parent_uids_list: [], child_uids_list: anchor ? [anchor] : [] }
	} else if (familyId === 'new_child') {
		// 锚点尚无子家庭：新建层，锚点占父/母位
		// - 您在子女世代：锚点按自身性别占位（锚点即您的父/母）
		// - 您在配偶位：锚点占您对侧槽位（您为妻→锚点为夫[0]，您为夫→锚点为妻[1]）
		const anchorSlot = isChildGeneration
			? (resolveAnchorGender() === 2 ? 1 : 0)
			: (role === 'woman' ? 0 : 1)
		const anchorParentUids = ['', '']
		anchorParentUids[anchorSlot] = anchor
		layer = { layer_id: 'new_child', parent_uids_list: anchorParentUids, child_uids_list: [] }
	}
	if (!layer) {
		return { centerUid: '', parentFamily: {}, childFamily: {} }
	}
	return buildLayerPreviewData({
		mode: 'blood',
		view: isChildGeneration ? 'parent' : 'child',
		layer,
		centerUid: centerUidValue.value,
		centerGender,
		centerMarkTag: '待添加',
		highlightUid: anchor,
	})
}

/**
 * 组织邀请：共享单层构建器（组织模式）
 * - role=parent：您成为该层上级 → 子级视角（成员行在下方）
 * - role=child：您与该层成员同级/或为下级 → 父级视角（上级必要卡缺位补「未填入」）
 */
function buildOrgRelationData() {
	const info = props.orgInfo || {}
	const layerType = String(info.layer_type || 'child').trim().toLowerCase()
	const role = String(info.role || 'child').trim().toLowerCase()
	const placeholder = String(info.layer_id || '').trim()
	const source = info.source_org_data
	const anchor = anchorUidValue.value

	let layer
	if (source && (Array.isArray(source.parent_uids_list) || Array.isArray(source.child_uids_list))) {
		layer = source
	} else if (placeholder === 'new_parent' || layerType === 'parent') {
		// 将新建父级层：锚点位于该层下方
		layer = { layer_id: '', parent_uids_list: [], child_uids_list: anchor ? [anchor] : [] }
	} else {
		// 将新建子级层：锚点位于该层上方
		layer = { layer_id: '', parent_uids_list: anchor ? [anchor] : [], child_uids_list: [] }
	}

	return buildLayerPreviewData({
		mode: 'org',
		view: role === 'parent' ? 'child' : 'parent',
		layer,
		centerUid: centerUidValue.value,
		centerGender: 3,
		centerMarkTag: '待添加',
		highlightUid: anchor,
	})
}

// 统一 relationData 计算入口
const relationData = computed(() => {
	// 组织邀请 — 独立拓扑分发
	if (isOrgInvite.value) {
		return buildOrgRelationData()
	}
	// 场景 5：虚拟用户替换 — 优先分发
	if (isTmpReplace.value) {
		return buildTmpReplaceRelationData()
	}
	if (!props.familyId && !props.familyLayerData) return { centerUid: '', parentFamily: {}, childFamily: {} }
	return buildFamilyInviteRelationData()
})

/**
 * 场景 5：虚拟用户替换
 * 以虚拟用户的现有家庭关系预览（tmp_user_family_preview）构造拓扑，
 * 虚拟用户位置由"您"（ME_UID）承接，其他成员保留原位。
 *
 * preview 数据结构（每项）：
 * {
 *   layer_id, family_type: 'parent'|'child', title,
 *   parents: [{ role, user: {uid,nickname,avatar,gender,...} }, ...],   // parent family: 父亲+母亲；child family: 丈夫+妻子
 *   children: [{ role, user, is_focus }]                                // parent family: 本人+兄弟姐妹；child family: 子女
 * }
 */
function buildTmpReplaceRelationData() {
	const previewList = Array.isArray(props.tmpUserFamilyPreview) ? props.tmpUserFamilyPreview : []
	const tmpUid = String(props.tmpUserInfo?.uid || '').trim()
	const tmpGender = tmpUserGender.value
	const centerGender = tmpGender === 1 ? 1 : (tmpGender === 2 ? 2 : 3)

	// 父家庭（虚拟用户作为子女）
	const parentPreview = previewList.find(item => String(item.family_type || '').trim() === 'parent')
	let parentFamily
	if (parentPreview) {
		const parents = Array.isArray(parentPreview.parents) ? parentPreview.parents : []
		const children = Array.isArray(parentPreview.children) ? parentPreview.children : []
		const fatherUid = String(parents[0]?.user?.uid || '').trim()
		const motherUid = String(parents[1]?.user?.uid || '').trim()
		// 子女列表：is_focus 的（虚拟用户本人）替换为"您"
		const childMembers = children
			.map(item => {
				const childUid = String(item?.user?.uid || '').trim()
				if (!childUid) return null
				if (item.is_focus || childUid === tmpUid) {
					return { uid: ME_UID }
				}
				return { uid: childUid }
			})
			.filter(Boolean)
		parentFamily = {
			familyId: String(parentPreview.layer_id || '').trim() || 'tmp_parent',
			man: fatherUid ? { uid: fatherUid } : makePlainBlank('parent', 'man', ''),
			woman: motherUid ? { uid: motherUid } : makePlainBlank('parent', 'woman', ''),
			childs: childMembers,
		}
	} else {
		// 无父家庭：空白占位
		parentFamily = {
			familyId: 'new_parent',
			man: makePlainBlank('parent', 'man', 'new_parent'),
			woman: makePlainBlank('parent', 'woman', 'new_parent'),
			childs: [],
		}
	}

	// 子家庭（虚拟用户作为父母/配偶）
	const childPreview = previewList.find(item => String(item.family_type || '').trim() === 'child')
	let childFamily
	if (childPreview) {
		const parents = Array.isArray(childPreview.parents) ? childPreview.parents : []
		const children = Array.isArray(childPreview.children) ? childPreview.children : []
		// 子家庭 parents 数组：position 0=丈夫，position 1=妻子
		// 找出虚拟用户所在位置，其余位置作为配偶
		const husbandUid = String(parents[0]?.user?.uid || '').trim()
		const wifeUid = String(parents[1]?.user?.uid || '').trim()
		let spouseUid = ''
		if (husbandUid && husbandUid !== tmpUid) spouseUid = husbandUid
		else if (wifeUid && wifeUid !== tmpUid) spouseUid = wifeUid
		// 子女列表
		const childMembers = children
			.map(item => {
				const childUid = String(item?.user?.uid || '').trim()
				if (!childUid) return null
				return { uid: childUid }
			})
			.filter(Boolean)
		childFamily = {
			familyId: String(childPreview.layer_id || '').trim() || 'tmp_child',
			spouse: spouseUid ? { uid: spouseUid } : null, // 配偶未知，只读不显示占位
			childs: childMembers,
		}
	} else {
		// 无子家庭：不显示占位
		childFamily = {
			familyId: 'new_child',
			spouse: null,
			childs: [],
		}
	}

	return { centerUid: ME_UID, centerGender, showAddSlots: false, requiredSlots: ['father','mother'], parentFamily, childFamily }
}

// 传给 RelationGraph 的 getUserinfo：同步返回缓存，未缓存则异步拉取（与 useCard 一致）
function getMemberUserinfo(uid) {
	return getCachedUserinfoSync(uid)
}

watch(
	() => props.visible,
	(next) => {
		if (next) {
			popupRef.value?.open()
		} else {
			popupRef.value?.close()
			confirming.value = false
		}
	}
)
</script>

<style scoped>
.invite-preview-popup {
	width: 680rpx;
	height: 80vh;
	max-height: 85vh;
	border-radius: 28rpx;
	background: var(--vus-text-inverse);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 28rpx 32rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.12);
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.06), rgba(200, 150, 101, 0.06));
}

.invite-banner {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	padding: 20rpx 32rpx;
	background: rgba(138, 75, 42, 0.06);
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.08);
}

.inviter-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
}

.inviter-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.3);
}

.inviter-info {
	display: flex;
	flex-direction: column;
	gap: 2rpx;
}

.inviter-label {
	font-size: 22rpx;
	color: var(--vus-primary);
}

.inviter-name {
	font-size: 28rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

/* 场景 5：虚拟用户替换提示 */
.tmp-replace-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding-top: 8rpx;
	border-top: 2rpx dashed rgba(138, 109, 59, 0.18);
}

.tmp-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.4);
	opacity: 0.7;
}

.tmp-info {
	display: flex;
	flex-direction: column;
	gap: 2rpx;
}

.tmp-label {
	font-size: 22rpx;
	color: var(--vus-primary);
}

.tmp-name {
	font-size: 28rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.invite-role-text {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
}

.invite-role-strong {
	font-size: 28rpx;
	font-weight: 700;
	color: var(--vus-accent);
	margin-left: 6rpx;
}

.popup-title {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
}

.popup-close {
	font-size: 44rpx;
	color: var(--vus-accent);
	width: 56rpx;
	height: 56rpx;
	line-height: 50rpx;
	text-align: center;
}

.popup-body {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 32rpx;
}

.graph-wrap {
	width: 100%;
	height: 100%;
}

.loading-tips,
.empty-tips {
	text-align: center;
	font-size: 28rpx;
	color: var(--vus-primary);
}

.popup-footer {
	padding: 24rpx 32rpx;
	border-top: 2rpx solid rgba(138, 109, 59, 0.12);
	background: rgba(138, 75, 42, 0.04);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
}

.confirm-tip {
	font-size: 24rpx;
	opacity: 0.8;
}

.confirm-button {
	width: 100%;
}

.invite-preview-popup { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.confirm-button { background: var(--qs-action); color: #fffaf2; border-radius: 999rpx; }
.confirm-button:active { opacity: .82; }
.popup-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.popup-body { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.invite-preview-popup { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.confirm-button { font-size: 15px; min-height: 42px; line-height: 42px; padding-top: 0; padding-bottom: 0; }
	.popup-title { font-size: 17px; }
	.popup-body { padding: 12px 16px; }
}
</style>
