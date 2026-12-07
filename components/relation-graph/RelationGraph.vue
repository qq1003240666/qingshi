<template>
	<view
		ref="containerRef"
		class="relation-graph"
		:style="{
			width: '100%',
			height: '100%',
			position: 'relative',
			overflow: 'hidden',
		}"
	>
		<!-- 可拖动模式：movable-area + movable-view -->
		<movable-area v-if="draggable" class="rg-movable-area" :style="{ width: '100%', height: '100%' }">
			<movable-view
				class="rg-movable-view"
				direction="all"
				:out-of-bounds="false"
				:inertia="true"
				:style="{
					width: `${dragContentSize.width}px`,
					height: `${dragContentSize.height}px`,
				}"
			>
				<view
					v-for="segment in dragLineSegments"
					:key="segment.id"
					class="line-segment"
					:style="segment.style"
				/>
				<view
					v-for="cardInfo in cardList"
					:key="cardInfo.uid"
					class="rg-card"
					:class="{
						'rg-blank': isBlankCardUid(cardInfo.uid),
						'rg-unfilled': isUnfilledCardUid(cardInfo.uid),
						'rg-active': String(cardInfo.uid) === String(activeUid),
						'rg-me': isMeUid(cardInfo.uid),
						'rg-inviter': isInviterCard(cardInfo),
						'rg-mark-border': cardInfo.markBorder,
						'rg-mark-pending': cardInfo.markTag === '待添加',
					}"
					:style="{
						left: `${cardInfo.x + dragContentOffset.x}px`,
						top: `${cardInfo.y + dragContentOffset.y}px`,
						width: `${cardWidth}px`,
						height: `${cardHeight}px`,
						...getCardBoxStyle(cardInfo),
					}"
					@click.stop="handleCardClick(cardInfo)"
				>
					<!-- "未填入" 卡片（必填位缺失） -->
					<template v-if="isUnfilledCardUid(cardInfo.uid)">
						<view class="rg-unfilled-avatar">
							<image class="rg-avatar-img" src="/static/base/史.png" mode="aspectFill" />
						</view>
						<text class="rg-unfilled-label">{{ cardInfo.appellation || '未填入' }}</text>
					</template>
					<!-- "添加 XX" 占位卡片 -->
					<template v-else-if="isBlankCardUid(cardInfo.uid)">
						<view class="rg-blank-plus" :class="{ 'rg-mark-join': cardInfo.blankContext?.markJoin }">+</view>
						<text class="rg-blank-label" :class="{ 'rg-mark-join-label': cardInfo.blankContext?.markJoin }">
							{{ cardInfo.blankContext?.markJoin ? '你将加入' : (cardInfo.appellation || '添加') }}
						</text>
					</template>
					<!-- 真实成员卡片 -->
					<template v-else>
						<text v-if="isInviterCard(cardInfo)" class="rg-inviter-badge">邀请人</text>
						<text v-if="cardInfo.markTag" class="rg-mark-tag">{{ cardInfo.markTag }}</text>
						<text
							v-if="showDelete && canDeleteCard(cardInfo)"
							class="rg-delete"
							@click.stop="handleDelete(cardInfo)"
						>×</text>
						<view class="rg-avatar" :style="getCardAvatarStyle(cardInfo)">
							<image class="rg-avatar-img" :src="resolveAvatarUrl(cardInfo.uid)" mode="aspectFill" @error="handleAvatarError(cardInfo.uid)" />
						</view>
						<view class="rg-username" :style="getCardTextStyle(cardInfo)">
							{{ resolveUsername(cardInfo.uid) }}
						</view>
						<view class="rg-relationship" :style="getCardTextStyle(cardInfo)">
							<text>{{ cardInfo.appellation || cardInfo.relationship || '' }}</text>
						</view>
					</template>
				</view>
			</movable-view>
		</movable-area>
		<!-- 自动缩放模式（默认） -->
		<view
			v-else
			class="rg-content"
			:style="{
				position: 'absolute',
				left: '50%',
				top: '50%',
				transform: `translate(-50%, -50%) scale(${contentScale})`,
				transformOrigin: 'center center',
				width: `${canvasW}px`,
				height: `${canvasH}px`,
			}"
		>
			<view v-for="segment in lineSegments" :key="segment.id" class="line-segment" :style="segment.style" />

			<view
				v-for="cardInfo in cardList"
				:key="cardInfo.uid"
				class="rg-card"
				:class="{
					'rg-blank': isBlankCardUid(cardInfo.uid),
					'rg-unfilled': isUnfilledCardUid(cardInfo.uid),
					'rg-active': String(cardInfo.uid) === String(activeUid),
					'rg-me': isMeUid(cardInfo.uid),
					'rg-inviter': isInviterCard(cardInfo),
					'rg-mark-border': cardInfo.markBorder,
					'rg-mark-pending': cardInfo.markTag === '待添加',
				}"
				:style="{
					left: `${cardInfo.x}px`,
					top: `${cardInfo.y}px`,
					width: `${cardWidth}px`,
					height: `${cardHeight}px`,
					...getCardBoxStyle(cardInfo),
				}"
				@click.stop="handleCardClick(cardInfo)"
			>
				<!-- "未填入" 卡片（必填位缺失） -->
				<template v-if="isUnfilledCardUid(cardInfo.uid)">
					<view class="rg-unfilled-avatar">
						<image class="rg-avatar-img" src="/static/base/史.png" mode="aspectFill" />
					</view>
					<text class="rg-unfilled-label">{{ cardInfo.appellation || '未填入' }}</text>
				</template>
				<!-- "添加 XX" 占位卡片 -->
				<template v-else-if="isBlankCardUid(cardInfo.uid)">
					<view class="rg-blank-plus" :class="{ 'rg-mark-join': cardInfo.blankContext?.markJoin }">+</view>
					<text class="rg-blank-label" :class="{ 'rg-mark-join-label': cardInfo.blankContext?.markJoin }">
						{{ cardInfo.blankContext?.markJoin ? '你将加入' : (cardInfo.appellation || '添加') }}
					</text>
				</template>
				<!-- 真实成员卡片 -->
				<template v-else>
					<text v-if="isInviterCard(cardInfo)" class="rg-inviter-badge">邀请人</text>
					<text v-if="cardInfo.markTag" class="rg-mark-tag">{{ cardInfo.markTag }}</text>
					<text
						v-if="showDelete && canDeleteCard(cardInfo)"
						class="rg-delete"
						@click.stop="handleDelete(cardInfo)"
					>×</text>
					<view class="rg-avatar" :style="getCardAvatarStyle(cardInfo)">
						<image class="rg-avatar-img" :src="resolveAvatarUrl(cardInfo.uid)" mode="aspectFill" @error="handleAvatarError(cardInfo.uid)" />
					</view>
					<view class="rg-username" :style="getCardTextStyle(cardInfo)">
						{{ resolveUsername(cardInfo.uid) }}
					</view>
					<view class="rg-relationship" :style="getCardTextStyle(cardInfo)">
						<text>{{ cardInfo.appellation || cardInfo.relationship || '' }}</text>
					</view>
				</template>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { CARD_STYLE_PRESETS, CANVAS_STYLE_PRESETS } from '@/pages/familytree/constants'
import { buildRelationGraph, isBlankCardUid, isUnfilledCardUid } from './relationGraphBuilder'

// 判断是否为"当前用户（您）"的特殊卡片 uid
function isMeUid(uid) {
	return String(uid || '').startsWith('_me_')
}

// 判断是否为邀请人卡片
function isInviterCard(cardInfo) {
	const invUid = String(props.inviterUid || '').trim()
	if (!invUid) return false
	const cardUid = String(cardInfo?.uid || '').trim()
	return cardUid === invUid
}

const props = defineProps({
	relationData: { type: Object, default: () => ({}) },
	canvasWidth: { type: Number, default: 600 },
	canvasHeight: { type: Number, default: 500 },
	cardWidth: { type: Number, default: 54 },
	cardHeight: { type: Number, default: 88 },
	lineColor: { type: String, default: (CANVAS_STYLE_PRESETS[0] || {}).lineColor || '#a5845d' },
	getUserinfo: { type: Function, default: () => ({}) },
	activeUid: { type: String, default: '' },
	inviterUid: { type: String, default: '' },
	// 修改关系弹窗沿用旧默认卡片（青铜），不跟随新增的木牌/玉牌预设
	cardStyleConfig: { type: Object, default: () => (CARD_STYLE_PRESETS.find(p => p.id === 'classic') || CARD_STYLE_PRESETS[0] || {}).card || {} },
	showDelete: { type: Boolean, default: false },
	// 不可删除的 uid 列表（如中心卡片）
	nonDeletableUids: { type: Array, default: () => [] },
	// ↓↓↓ 新增：显示模式控制 ↓↓↓
	mode: { type: String, default: 'blood' },                  // 'blood' 血缘模式 | 'org' 组织模式
	displayMode: { type: String, default: 'both' },           // 'both' | 'parent-only' | 'child-only'
	showAddSlots: { type: Boolean, default: true },            // false 时不显示"添加 XX"占位
	requiredSlots: { type: Array, default: () => [] },         // showAddSlots=false 时缺失的必填位显示"未填入"卡片
	draggable: { type: Boolean, default: false },              // true 时画布可拖动（movable-area + movable-view），不自动缩放
})

const emit = defineEmits(['blank-card-click', 'card-click', 'delete-card'])

const containerRef = ref(null)
// 实际容器尺寸（测量得到）
const containerSize = ref({ width: 0, height: 0 })

function measureContainer() {
	nextTick(() => {
		// 不使用 .in(getCurrentInstance())，在微信小程序下可能返回 null
		// 直接用页面级查询，加 component 实例的 ref 代替
		uni.createSelectorQuery()
			.select('.relation-graph')
			.boundingClientRect(rect => {
				if (rect && rect.width > 0) {
					containerSize.value = { width: rect.width, height: rect.height }
				}
			})
			.exec()
	})
}

onMounted(() => {
	measureContainer()
	// 延迟再测一次，确保容器已渲染完成
	setTimeout(measureContainer, 100)
	setTimeout(measureContainer, 300)
})

// 画布逻辑尺寸（用 props 的，内容居中后整体缩放适配容器）
const canvasW = computed(() => Number(props.canvasWidth || 600))
const canvasH = computed(() => Number(props.canvasHeight || 500))

const graph = computed(() => {
	// 将 props 层的显示控制合并进 relationData（props 优先，relationData 顶层字段作为兜底）
	const merged = {
		...props.relationData,
		mode: props.relationData?.mode || props.mode,
		displayMode: props.relationData?.displayMode || props.displayMode,
		showAddSlots: props.relationData?.showAddSlots ?? props.showAddSlots,
		requiredSlots: props.relationData?.requiredSlots?.length ? props.relationData.requiredSlots : props.requiredSlots,
	}
	return buildRelationGraph(
		merged,
		{ width: canvasW.value, height: canvasH.value },
		{ width: props.cardWidth, height: props.cardHeight }
	)
})
const cardList = computed(() => graph.value.cardList)
const lineList = computed(() => graph.value.lineList)

// 计算内容边界，决定缩放比例
const contentBounds = computed(() => {
	const cards = cardList.value || []
	if (!cards.length) return { width: 0, height: 0, minX: 0, minY: 0, maxX: 0, maxY: 0 }
	let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity
	cards.forEach(c => {
		minX = Math.min(minX, c.x)
		maxX = Math.max(maxX, c.x + props.cardWidth)
		minY = Math.min(minY, c.y)
		maxY = Math.max(maxY, c.y + props.cardHeight)
	})
	return { width: maxX - minX, height: maxY - minY, minX, minY, maxX, maxY }
})

const contentScale = computed(() => {
	// 可拖动模式不缩放
	if (props.draggable) return 1
	const cw = containerSize.value.width
	const ch = containerSize.value.height
	if (!cw || !ch) return 1
	const bw = contentBounds.value.width
	const bh = contentBounds.value.height
	if (!bw || !bh) return 1
	// 留 8px 内边距
	const scaleX = (cw - 16) / bw
	const scaleY = (ch - 16) / bh
	return Math.min(scaleX, scaleY, 1) // 不放大，只缩小
})

// 可拖动模式的参数
const DRAG_PADDING = 24 // 内边距
// movable-view 尺寸：至少充满容器，超出时按内容+padding 扩展，可横向/纵向拖动
const dragContentSize = computed(() => {
	const b = contentBounds.value
	const cw = containerSize.value.width || 0
	const ch = containerSize.value.height || 0
	return {
		width: Math.max(cw, (b.width || 0) + DRAG_PADDING * 2),
		height: Math.max(ch, (b.height || 0) + DRAG_PADDING * 2),
	}
})
// 卡片在 movable-view 内的偏移：内容小于容器时居中显示，大于容器时从 padding 开始（拖动查看其余部分）
const dragContentOffset = computed(() => {
	const b = contentBounds.value
	const cw = containerSize.value.width || 0
	const ch = containerSize.value.height || 0
	const contentW = b.width || 0
	const contentH = b.height || 0
	const viewW = Math.max(cw, contentW + DRAG_PADDING * 2)
	const viewH = Math.max(ch, contentH + DRAG_PADDING * 2)
	return {
		x: (viewW - contentW) / 2 - (b.minX || 0),
		y: (viewH - contentH) / 2 - (b.minY || 0),
	}
})

function canDeleteCard(cardInfo) {
	const uid = String(cardInfo?.uid || '').trim()
	if (!uid) return false
	if (props.nonDeletableUids.map(u => String(u)).includes(uid)) return false
	return true
}

function handleDelete(cardInfo) {
	emit('delete-card', cardInfo)
}

const styleKeyMap = {
	1: 'male',
	2: 'female',
	3: 'unknown',
	0: 'unknown',
}

function getMemberUserinfo(uid) {
	// 空白卡片、"未填入"卡片和"您"卡片不请求用户信息
	if (isBlankCardUid(uid) || isUnfilledCardUid(uid) || isMeUid(uid)) return {}
	if (typeof props.getUserinfo !== 'function') return {}
	return props.getUserinfo(uid) || {}
}

function resolveGenderIndex(uid) {
	const userinfo = getMemberUserinfo(uid)
	return Number(userinfo.gender_index ?? userinfo.gender ?? 3)
}

function resolveAvatarUrl(uid) {
	// "您"卡片使用默认头像
	if (isMeUid(uid)) return '/static/base/史.png'
	// 加载失败回退：本地缓存文件失效时直接使用 OSS 地址，不再引用 avatar_display_url 死路径
	if (failedAvatarMap[uid]) {
		return failedAvatarMap[uid]
	}
	const userinfo = getMemberUserinfo(uid)
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || '/static/navigationbar/profile.png'
}

// 加载失败的头像回退表：uid → 可立即展示的地址
const failedAvatarMap = reactive({})

// 头像直接使用 CDN 地址；加载失败时退回未加图片处理参数的原始地址，避免坏图
function handleAvatarError(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid || isMeUid(safeUid) || failedAvatarMap[safeUid]) {
		return
	}
	const userinfo = getMemberUserinfo(safeUid)
	const remoteUrl = String(userinfo.avatar || userinfo.avatar_url || '').trim()
	const displayUrl = String(userinfo.avatar_display_url || '').trim()
	failedAvatarMap[safeUid] = remoteUrl && remoteUrl !== displayUrl ? remoteUrl : '/static/navigationbar/profile.png'
}

function resolveUsername(uid) {
	// "您"卡片名称固定为"您"
	if (isMeUid(uid)) return '您'
	const userinfo = getMemberUserinfo(uid)
	return userinfo.username || userinfo.nickname || '未知成员'
}

function getGenderStyle(cardInfo = {}) {
	// 优先使用卡片自带的 gender（如"您"卡片由 relationData.centerGender 决定）
	const genderFromCard = Number(cardInfo.gender || 0)
	if (genderFromCard === 1 || genderFromCard === 2) {
		const genderKey = styleKeyMap[genderFromCard]
		return props.cardStyleConfig?.[genderKey] || props.cardStyleConfig?.unknown || {}
	}
	const userinfo = getMemberUserinfo(cardInfo.uid)
	const genderKey = styleKeyMap[Number(userinfo.gender_index ?? userinfo.gender ?? 3)] || 'unknown'
	return props.cardStyleConfig?.[genderKey] || props.cardStyleConfig?.unknown || {}
}

function getCardBoxStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		background: style.background,
		border: style.border,
		boxShadow: style.boxShadow,
		color: style.color,
	}
}

function getCardAvatarStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		border: style.avatarBorder,
	}
}

function getCardTextStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		color: style.color,
	}
}

const lineThickness = 3

function buildSegment(x1, y1, x2, y2, id) {
	const dx = x2 - x1
	const dy = y2 - y1
	const length = Math.sqrt(dx * dx + dy * dy)
	if (!length) return null
	const angle = (Math.atan2(dy, dx) * 180) / Math.PI
	return {
		id,
		style: {
			position: 'absolute',
			left: `${x1}px`,
			top: `${y1 - lineThickness / 2}px`,
			width: `${length}px`,
			height: `${lineThickness}px`,
			backgroundColor: props.lineColor,
			transformOrigin: '0 50%',
			transform: `rotate(${angle}deg)`,
			borderRadius: `${lineThickness}px`,
		},
	}
}

const lineSegments = computed(() => {
	const segments = []
	;(lineList.value || []).forEach((lineItem, connectionIndex) => {
		const parentUidList = [lineItem.parent_left_uid, lineItem.parent_right_uid].filter(Boolean)
		const childUidList = Array.isArray(lineItem.child_uid) ? lineItem.child_uid : []
		const parentCards = parentUidList
			.map(uid => (cardList.value || []).find(item => String(item?.uid || '') === String(uid || '')))
			.filter(Boolean)
			.sort((l, r) => Number(l.x || 0) - Number(r.x || 0))

		if (parentCards.length >= 2) {
			const leftParent = parentCards[0]
			const rightParent = parentCards[parentCards.length - 1]
			const seg = buildSegment(
				Number(leftParent.x || 0) + props.cardWidth,
				Number(leftParent.y || 0) + props.cardHeight / 2,
				Number(rightParent.x || 0),
				Number(rightParent.y || 0) + props.cardHeight / 2,
				`partner-${connectionIndex}`,
			)
			if (seg) segments.push(seg)
		}

		const childCoords = childUidList
			.map(uid => {
				const box = (cardList.value || []).find(item => String(item?.uid || '') === String(uid || ''))
				if (!box) return null
				return {
					centerX: Number(box.x || 0) + props.cardWidth / 2,
					topY: Number(box.y || 0),
				}
			})
			.filter(Boolean)

		if (!childCoords.length) return

		const midPointX =
			parentCards.length >= 2
				? (Number(parentCards[0].x || 0) + props.cardWidth + Number(parentCards[parentCards.length - 1].x || 0)) / 2
				: parentCards.length === 1
					? Number(parentCards[0].x || 0) + props.cardWidth / 2
					: childCoords[0].centerX
		// 单张父卡（如组织模式的上单级）时主干线从父卡底部起画，避免穿卡遮挡
		const midPointY = parentCards.length
			? parentCards.length >= 2
				? Number(parentCards[0].y || 0) + props.cardHeight / 2
				: Number(parentCards[0].y || 0) + props.cardHeight
			: childCoords[0].topY - 80
		const transitionPointY = Math.min(...childCoords.map(c => c.topY)) - 10

		const trunk = buildSegment(midPointX, midPointY, midPointX, transitionPointY, `trunk-${connectionIndex}`)
		if (trunk) segments.push(trunk)

		childCoords.forEach((child, idx) => {
			const horizontal = buildSegment(midPointX, transitionPointY, child.centerX, transitionPointY, `branch-${connectionIndex}-${idx}`)
			const vertical = buildSegment(child.centerX, transitionPointY, child.centerX, child.topY, `child-${connectionIndex}-${idx}`)
			if (horizontal) segments.push(horizontal)
			if (vertical) segments.push(vertical)
		})
	})
	return segments
})

// 可拖动模式的连线段（已应用偏移，避免模板中用 parseFloat）
const dragLineSegments = computed(() => {
	if (!props.draggable) return lineSegments.value
	const offset = dragContentOffset.value
	return lineSegments.value.map(seg => ({
		id: seg.id,
		style: {
			...seg.style,
			left: `${parseFloat(seg.style.left) + offset.x}px`,
			top: `${parseFloat(seg.style.top) + offset.y}px`,
		},
	}))
})

function handleCardClick(cardInfo) {
	if (isBlankCardUid(cardInfo.uid)) {
		emit('blank-card-click', cardInfo)
	} else {
		emit('card-click', cardInfo)
	}
}
</script>

<style scoped>
.relation-graph {
	position: relative;
}

.rg-movable-area {
	position: relative;
	overflow: hidden;
}

.rg-movable-view {
	position: relative;
}

.line-segment {
	pointer-events: none;
}

.rg-card {
	position: absolute;
	border-radius: 10px;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 3px;
	cursor: pointer;
	user-select: none;
	padding: 4px;
	box-sizing: border-box;
}

.rg-avatar {
	width: 32px;
	height: 32px;
	border-radius: 50%;
	overflow: hidden;
}

.rg-avatar-img {
	width: 100%;
	height: 100%;
}

.rg-username {
	font-size: 11px;
	font-weight: 600;
	line-height: 1.2;
	text-align: center;
	max-width: 100%;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.rg-relationship {
	font-size: 10px;
	line-height: 1.2;
	text-align: center;
}

.rg-blank {
	background: rgba(138, 75, 42, 0.03) !important;
	border: 2px dashed rgba(138, 109, 59, 0.3) !important;
	box-shadow: none !important;
	color: #8e745d !important;
}

.rg-blank-plus {
	font-size: 22px;
	font-weight: 700;
	line-height: 1;
	color: #8a4b2a;
}

.rg-blank-label {
	font-size: 10px;
	color: #8e745d;
	text-align: center;
	line-height: 1.2;
}

/* "你将加入" 高亮标识 */
.rg-mark-join {
	color: #ffffff;
	background: linear-gradient(135deg, #d49f52, #8a4b2a);
	border-radius: 50%;
	width: 22px;
	height: 22px;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 0 6px rgba(212, 159, 82, 0.6);
}

.rg-mark-join-label {
	font-size: 11px;
	font-weight: 700;
	color: #8a4b2a;
}

.rg-active {
	outline: 2px solid #c89665;
	outline-offset: 1px;
}

/* "您"卡片高亮标识 */
.rg-me {
	outline: 2px solid #8a4b2a;
	outline-offset: 1px;
	z-index: 1;
}

/* 邀请人卡片 */
.rg-inviter {
	outline: 2px solid #c89665;
	outline-offset: 1px;
}

/* 邀请人角标（左上角） */
.rg-inviter-badge {
	position: absolute;
	left: -6px;
	top: -8px;
	z-index: 3;
	font-size: 9px;
	line-height: 1;
	padding: 3px 6px;
	border-radius: 8px 8px 8px 2px;
	background: linear-gradient(135deg, #c89665, #8a4b2a);
	color: #fff;
	font-weight: 700;
	letter-spacing: 0.5px;
	box-shadow: 0 2px 4px rgba(138, 75, 42, 0.3);
}

.rg-delete {
	position: absolute;
	right: -5px;
	top: -5px;
	width: 16px;
	height: 16px;
	border-radius: 50%;
	background: #bf4337;
	color: #fff;
	font-size: 13px;
	line-height: 16px;
	text-align: center;
	z-index: 2;
}

/* 被修改关系的人 — 边框高亮 */
.rg-mark-border {
	outline: 3px solid #d49f52;
	outline-offset: 2px;
	z-index: 2;
}

/* 待添加卡片 — 虚线重点标识（角标为「待添加」的成员，扫码用户本人即将落入的位置） */
.rg-mark-pending {
	outline: 2px dashed #8a4b2a;
	outline-offset: 3px;
	z-index: 2;
}

/* 被添加的人 — 右上角标签 */
.rg-mark-tag {
	position: absolute;
	right: -6px;
	top: -8px;
	z-index: 3;
	font-size: 9px;
	line-height: 1;
	padding: 3px 6px;
	border-radius: 8px 8px 2px 8px;
	background: linear-gradient(135deg, #d49f52, #8a4b2a);
	color: #fff;
	font-weight: 700;
	letter-spacing: 0.5px;
	box-shadow: 0 2px 4px rgba(138, 75, 42, 0.3);
}

/* "未填入" 卡片 — 必填位缺失 */
.rg-unfilled {
	background: rgba(138, 109, 59, 0.04) !important;
	border: 2px dashed rgba(138, 109, 59, 0.2) !important;
	box-shadow: none !important;
	color: #b0a08c !important;
}

.rg-unfilled-avatar {
	width: 32px;
	height: 32px;
	border-radius: 50%;
	overflow: hidden;
	opacity: 0.5;
}

.rg-unfilled-label {
	font-size: 10px;
	color: #b0a08c;
	text-align: center;
	line-height: 1.2;
}
</style>
