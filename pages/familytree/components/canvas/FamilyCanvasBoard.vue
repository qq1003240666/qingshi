<template>
	<view
		class="canvas-container board-root"
		:style="[
			canvasContainerStyle,
			{
				transform: `translate(${offsetX}px, ${offsetY}px) scale(${scale})`,
				width: `${canvasWidth}px`,
				height: `${canvasHeight}px`,
			}
		]"
		@touchstart.stop()="onPointerStart"
		@touchmove.stop()="onPointerMove"
		@touchend.stop()="onPointerEnd"
		@mousedown.stop()="onPointerStart"
		@mousemove.stop()="onPointerMove"
		@mouseup.stop()="onPointerEnd"
		@mouseleave.stop()="onPointerEnd"
	>
		<view v-if="familyBadges && canvasTheme && canvasTheme !== 'starry'" class="paper-canvas" aria-hidden="true">
			<FamilyScenery :theme="canvasTheme" />
		</view>
		<!-- 星空背景图（image标签方式，避免CSS background-image长度限制） -->
		<image
			v-if="starryBgSrc"
			class="starry-bg-image"
			:src="starryBgSrc"
			mode="scaleToFill"
		/>
		<view v-for="segment in lineSegments" :key="segment.id" class="line-segment" :style="segment.style" />

		<view
			v-for="cardInfo in cardList"
			:key="cardInfo.uid"
			class="card board-card"
			:class="[
				`card-gender-${resolveGenderIndex(cardInfo.uid)}`,
				familyBadges ? 'family-card' : '',
				draggingCards.includes(cardInfo) || cardInfo.isZoomed ? 'zoomed' : '',
				focusLineage.active && focusLineage.uids.has(String(cardInfo.uid || '')) ? 'lineage' : '',
				String(cardInfo.uid || '') === String(activeUid || '') ? 'active' : '',
				familyBadges || getCardPlate(cardInfo) ? 'has-plate' : '',
			]"
			:style="{
				left: `${cardInfo.x}px`,
				top: `${cardInfo.y}px`,
				width: `${cardWidth}px`,
				height: `${cardHeight}px`,
				...(familyBadges ? {} : getCardBoxStyle(cardInfo)),
			}"
		>
			<view
				class="card-body"
				@touchstart.stop="onCardPressStart && onCardPressStart(cardInfo, $event)"
				@touchmove.stop="onCardPressMove && onCardPressMove($event)"
				@touchend.stop="onCardPressEnd && onCardPressEnd(cardInfo, $event)"
				@mousedown.stop="onCardPressStart && onCardPressStart(cardInfo, $event)"
				@mousemove.stop="onCardPressMove && onCardPressMove($event)"
				@mouseup.stop="onCardPressEnd && onCardPressEnd(cardInfo, $event)"
			>
				<FamilyPlaque v-if="familyBadges"
					:theme="cardTheme"
					:gender="resolveGenderIndex(cardInfo.uid)"
					:avatar="resolveAvatarUrl(cardInfo.uid)"
					:name="resolveUsername(cardInfo.uid)"
					:relation="cardInfo.appellation || cardInfo.relationship || ''"
					:manage="resolveManage(cardInfo.uid)"
					@avatar-error="handleAvatarError(cardInfo.uid)"
				/>
				<template v-else>
					<image
						v-if="getCardPlate(cardInfo)"
						class="card-plate"
						:src="getCardPlate(cardInfo)"
						mode="scaleToFill"
					/>
					<template v-else>
						<image v-if="cardTexture" class="card-texture" :src="cardTexture" mode="aspectFill" />
						<view v-if="cardTint" class="card-tint" :style="{ background: cardTint }"></view>
						<image v-if="cardCrown" class="card-crown" :src="cardCrown" mode="scaleToFill" />
					</template>
					<view class="card-avatar" :style="[getCardAvatarStyle(cardInfo), getAvatarBoxStyle(cardInfo)]">
						<image class="card-avatar-img" :src="resolveAvatarUrl(cardInfo.uid)" mode="aspectFill" @error="handleAvatarError(cardInfo.uid)" />
					</view>
					<view class="card-username" :class="{ 'has-plate': !!getCardPlate(cardInfo) }" :style="[getCardTextStyle(cardInfo), getCardNamePlateStyle()]">
						{{ resolveUsername(cardInfo.uid) }}
					</view>
					<view v-if="cardInfo.appellation || cardInfo.relationship" class="card-relationship" :style="getCardTextStyle(cardInfo)">
						<text>{{ (cardInfo.appellation || cardInfo.relationship || '') }}</text>
					</view>
					<view class="card-title" :style="getCardTitleStyle(cardInfo)">
						<text v-if="resolveManage(cardInfo.uid)">可管理</text>
					</view>
				</template>
			</view>
		</view>
	</view>
</template>

<script setup>
import FamilyPlaque from '@/components/tree-style-switcher/FamilyPlaque.vue'
import FamilyScenery from '@/components/tree-style-switcher/FamilyScenery.vue'
import { computed, reactive } from 'vue'
import { CANVAS_STYLE_PRESETS, CARD_STYLE_PRESETS } from '../../constants'

const props = defineProps({
	familyBadges: Boolean,
	canvasTheme: String,
	cardTheme: String,
	canvasContainerStyle: { type: Object, default: () => (CANVAS_STYLE_PRESETS[0] || {}).canvas || {} },
	starryBgSrc: { type: String, default: '' },
	offsetX: { type: Number, default: 0 },
	offsetY: { type: Number, default: 0 },
	scale: { type: Number, default: 1 },
	canvasWidth: { type: Number, default: 2200 },
	canvasHeight: { type: Number, default: 2600 },
	lineColor: { type: String, default: (CANVAS_STYLE_PRESETS[0] || {}).lineColor || '#a5845d' },
	onPointerStart: { type: Function, default: null },
	onPointerMove: { type: Function, default: null },
	onPointerEnd: { type: Function, default: null },
	cardList: { type: Array, default: () => [] },
	lineList: { type: Array, default: () => [] },
	getUserinfo: { type: Function, required: true },
	draggingCards: { type: Array, default: () => [] },
	cardWidth: { type: Number, default: 90 },
	cardHeight: { type: Number, default: 160 },
	onCardPressStart: { type: Function, default: null },
	onCardPressMove: { type: Function, default: null },
	onCardPressEnd: { type: Function, default: null },
	activeUid: { type: String, default: '' },
	// 血脉焦点：未选中卡片时，以此人为中心高亮直系祖先链
	focusUid: { type: String, default: '' },
	cardStyleConfig: { type: Object, default: () => (CARD_STYLE_PRESETS[0] || {}).card || {} },
})

const styleKeyMap = {
	1: 'male',
	2: 'female',
	3: 'unknown',
	0: 'unknown',
}

function getCanvasUserinfo(uid) {
	return props.getUserinfo(uid) || {}
}

function resolveGenderIndex(uid) {
	const userinfo = getCanvasUserinfo(uid)
	const index = Number(userinfo.gender_index ?? userinfo.gender ?? 3)
	// 只保留男、女两种卡片，未知性别按男性
	return index === 2 ? 2 : 1
}

// 加载失败的头像回退表：uid → 可立即展示的地址
const failedAvatarMap = reactive({})

function resolveAvatarUrl(uid) {
	if (failedAvatarMap[uid]) {
		return failedAvatarMap[uid]
	}
	const userinfo = getCanvasUserinfo(uid)
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || '/static/navigationbar/profile.png'
}

// 头像直接使用 CDN 地址；加载失败时退回未加图片处理参数的原始地址，避免坏图
function handleAvatarError(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid || failedAvatarMap[safeUid]) {
		return
	}
	const userinfo = getCanvasUserinfo(safeUid)
	const remoteUrl = String(userinfo.avatar || userinfo.avatar_url || '').trim()
	const displayUrl = String(userinfo.avatar_display_url || '').trim()
	failedAvatarMap[safeUid] = remoteUrl && remoteUrl !== displayUrl ? remoteUrl : '/static/navigationbar/profile.png'
}

function resolveUsername(uid) {
	const userinfo = getCanvasUserinfo(uid)
	return userinfo.username || userinfo.nickname || '未知成员'
}

function resolveManage(uid) {
	return Boolean(getCanvasUserinfo(uid)?.manage)
}

function getGenderStyle(cardInfo = {}) {
	const userinfo = getCanvasUserinfo(cardInfo.uid)
	const genderKey = styleKeyMap[Number(userinfo.gender_index ?? userinfo.gender ?? 3)] || 'unknown'
	// 卡片只保留男、女两种，未知性别按男性展示
	return props.cardStyleConfig?.[genderKey === 'female' ? 'female' : 'male'] || props.cardStyleConfig?.unknown || {}
}

function getCardBoxStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	const hasPlate = !!props.cardStyleConfig?.plateBase
	return {
		// 有材质贴图或整张牌面底图时，卡片本身透明
		background: (props.cardStyleConfig?.texture || hasPlate) ? 'transparent' : style.background,
		border: hasPlate ? 'none' : style.border,
		boxShadow: hasPlate ? 'none' : style.boxShadow,
		color: style.color,
	}
}

const cardTexture = computed(() => String(props.cardStyleConfig?.texture || ''))
const cardTint = computed(() => String(props.cardStyleConfig?.tint || ''))
const cardCrown = computed(() => String(props.cardStyleConfig?.crown || ''))

// 完整牌面底图：牌头圆窗、雕边、字板都已预渲染，按性别取 _m / _f
function getCardPlate(cardInfo = {}) {
	const base = String(props.cardStyleConfig?.plateBase || '')
	if (!base) return ''
	const userinfo = getCanvasUserinfo(cardInfo.uid)
	const genderKey = styleKeyMap[Number(userinfo.gender_index ?? userinfo.gender ?? 3)] || 'unknown'
	return genderKey === 'female' ? `${base}_f.png` : `${base}_m.png`
}

const CARD_BOX_WIDTH = 90
const CARD_BOX_HEIGHT = 160
const CARD_TOP_PADDING = 26

// 每套牌面的圆窗大小/位置不同，头像按该性别的配置落进窗内
function getAvatarBoxStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	const ratio = Number(style.avatarRatio || 0.578)
	const centerY = Number(style.avatarCenterY || 0.325)
	const size = Math.round(ratio * CARD_BOX_WIDTH)
	const top = centerY * CARD_BOX_HEIGHT - size / 2
	return {
		width: `${size}px`,
		height: `${size}px`,
		marginTop: `${Math.round((top - CARD_TOP_PADDING) * 10) / 10}px`,
	}
}

function getCardNamePlateStyle() {
	if (props.cardStyleConfig?.plateBase) return {}
	const plate = String(props.cardStyleConfig?.namePlate || '')
	return plate ? { background: plate } : {}
}

function getCardAvatarStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		// 整张牌面已自带金环，头像再描边会挤出一圈黑边
		border: getCardPlate(cardInfo) ? 'none' : style.avatarBorder,
	}
}

function getCardTextStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		color: style.color,
	}
}

function getCardTitleStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		color: style.titleColor || style.color,
	}
}

const lineThickness = 3
// 连线层级：夫妻横线最轻、主干最重、分支持中，避免所有线一个重量
const LINE_VARIANTS = {
	partner: { thickness: 2, opacity: 0.5 },
	trunk: { thickness: 3, opacity: 1 },
	branch: { thickness: 2, opacity: 0.78 },
}

function buildSegment(x1, y1, x2, y2, id, variant = 'branch', emphasized = null) {
	const dx = x2 - x1
	const dy = y2 - y1
	const length = Math.sqrt(dx * dx + dy * dy)
	if (!length) {
		return null
	}
	const angle = Math.atan2(dy, dx) * 180 / Math.PI
	const variantStyle = LINE_VARIANTS[variant] || LINE_VARIANTS.branch
	let thickness = variantStyle.thickness
	let opacity = variantStyle.opacity
	if (emphasized === true) {
		thickness += 1
		opacity = Math.min(1, opacity + 0.18)
	}
	return {
		id,
		style: {
			position: 'absolute',
			left: `${x1}px`,
			top: `${y1 - thickness / 2}px`,
			width: `${length}px`,
			height: `${thickness}px`,
			backgroundColor: props.lineColor,
			opacity,
			transformOrigin: '0 50%',
			transform: `rotate(${angle}deg)`,
			borderRadius: `${thickness}px`,
		},
	}
}

// 直系血脉：从焦点人物向上追溯父辈，收集需要高亮的卡片与连线
const focusLineage = computed(() => {
	const focus = String(props.activeUid || props.focusUid || '').trim()
	if (!focus) {
		return { active: false, uids: new Set(), connections: new Set() }
	}
	const childToLine = new Map()
	;(props.lineList || []).forEach((item, index) => {
		const kids = Array.isArray(item.child_uid) ? item.child_uid : []
		kids.forEach(kid => {
			const key = String(kid || '').trim()
			if (key && !childToLine.has(key)) {
				childToLine.set(key, index)
			}
		})
	})
	const uids = new Set([focus])
	const connections = new Set()
	let current = focus
	for (let depth = 0; depth < 12; depth += 1) {
		const lineIndex = childToLine.get(current)
		if (lineIndex === undefined || connections.has(lineIndex)) {
			break
		}
		connections.add(lineIndex)
		const item = props.lineList[lineIndex] || {}
		const parents = [item.parent_left_uid, item.parent_right_uid]
			.map(uid => String(uid || '').trim())
			.filter(Boolean)
		parents.forEach(uid => uids.add(uid))
		current = parents[0] || ''
		if (!current) {
			break
		}
	}
	// 找不到任何父辈连线时不做淡化，避免整棵树都被压暗
	if (!connections.size) {
		return { active: false, uids, connections }
	}
	return { active: true, uids, connections }
})

const lineSegments = computed(() => {
	const segments = []
	const focus = focusLineage.value
	;(props.lineList || []).forEach((lineItem, connectionIndex) => {
		const emphasized = focus.active ? focus.connections.has(connectionIndex) : null
		const parentUidList = [lineItem.parent_left_uid, lineItem.parent_right_uid].filter(Boolean)
		const childUidList = Array.isArray(lineItem.child_uid) ? lineItem.child_uid : []
		const parentCards = parentUidList
			.map(uid => (props.cardList || []).find(item => String(item?.uid || '') === String(uid || '')))
			.filter(Boolean)
			.sort((left, right) => Number(left.x || 0) - Number(right.x || 0))

		if (parentCards.length >= 2) {
			const leftParent = parentCards[0]
			const rightParent = parentCards[parentCards.length - 1]
			const partnerSegment = buildSegment(
				Number(leftParent.x || 0) + props.cardWidth,
				Number(leftParent.y || 0) + props.cardHeight / 2,
				Number(rightParent.x || 0),
				Number(rightParent.y || 0) + props.cardHeight / 2,
				`partner-${connectionIndex}`,
				'partner',
				emphasized,
			)
			if (partnerSegment) {
				segments.push(partnerSegment)
			}
		}

		const childCoords = childUidList
			.map(uid => {
				const childBox = (props.cardList || []).find(item => String(item?.uid || '') === String(uid || ''))
				if (!childBox) {
					return null
				}
				return {
					centerX: Number(childBox.x || 0) + props.cardWidth / 2,
					topY: Number(childBox.y || 0),
				}
			})
			.filter(Boolean)

		if (!childCoords.length) {
			return
		}

		// 双父级（夫妻对）：主干线从两卡中点；单父级（组织模式上级/锚点自己）：主干线从父卡底部中心垂直向下，避免穿过卡片
		const midPointX = parentCards.length >= 2
			? (Number(parentCards[0].x || 0) + props.cardWidth + Number(parentCards[parentCards.length - 1].x || 0)) / 2
			: parentCards.length === 1
				? Number(parentCards[0].x || 0) + props.cardWidth / 2
				: childCoords[0].centerX
		const midPointY = parentCards.length >= 2
			? Number(parentCards[0].y || 0) + props.cardHeight / 2
			: parentCards.length === 1
				? Number(parentCards[0].y || 0) + props.cardHeight
				: childCoords[0].topY - 80
		const transitionPointY = Math.min(...childCoords.map(child => child.topY)) - 10

		const trunkSegment = buildSegment(midPointX, midPointY, midPointX, transitionPointY, `trunk-${connectionIndex}`, 'trunk', emphasized)
		if (trunkSegment) {
			segments.push(trunkSegment)
		}

		childCoords.forEach((child, childIndex) => {
			const horizontalSegment = buildSegment(midPointX, transitionPointY, child.centerX, transitionPointY, `branch-${connectionIndex}-${childIndex}`, 'branch', emphasized)
			const verticalSegment = buildSegment(child.centerX, transitionPointY, child.centerX, child.topY, `child-${connectionIndex}-${childIndex}`, 'branch', emphasized)
			if (horizontalSegment) {
				segments.push(horizontalSegment)
			}
			if (verticalSegment) {
				segments.push(verticalSegment)
			}
		})
	})
	return segments
})
</script>

<style scoped>
.canvas-container {
	position: absolute;
	top: 0;
	left: 0;
	overflow: hidden;
	transform-origin: 0 0;
	touch-action: none;
}

.paper-canvas {
	position: absolute;
	left: 50%;
	top: 50%;
	width: 660px;
	height: 220px;
	margin: 52px 0 0 -268px;
	pointer-events: none;
}

.starry-bg-image {
	position: absolute;
	top: 0;
	left: 0;
	width: 100%;
	height: 100%;
	z-index: 0;
	pointer-events: none;
}

.board-root {
	overflow: hidden;
}

.line-segment {
	position: absolute;
	z-index: 1;
}

.board-card {
	position: absolute;
	border-radius: 10px;
	box-sizing: border-box;
	z-index: 2;
	transition: transform 0.16s ease, box-shadow 0.16s ease, filter 0.16s ease;
}

/* 卡片顶部一道极细高光，做出"纸片有厚度"的感觉 */
.board-card::after {
	content: '';
	position: absolute;
	top: 0;
	left: 8px;
	right: 8px;
	height: 1px;
	border-radius: 1px;
	background: linear-gradient(90deg, transparent 0%, rgba(255, 255, 255, 0.42) 50%, transparent 100%);
	pointer-events: none;
}

.board-card.active {
	transform: scale(1.05);
	filter: drop-shadow(0 10px 18px rgba(62, 35, 23, 0.28));
	z-index: 3;
}

/* 直系血脉上的卡片：一圈很轻的暖棕描边，与高亮连线呼应 */
.board-card.lineage::before {
	content: '';
	position: absolute;
	inset: -2px;
	border-radius: 12px;
	border: 1.5px solid rgba(138, 109, 59, 0.36);
	pointer-events: none;
}

/* 选中描边用伪元素：卡片的内联 boxShadow 会覆盖普通阴影，伪元素不受影响 */
.board-card.active::before {
	content: '';
	position: absolute;
	inset: -3px;
	border-radius: 12px;
	border: 2px solid rgba(138, 109, 59, 0.5);
	box-shadow: 0 0 0 4px rgba(138, 109, 59, 0.12);
	pointer-events: none;
}

.board-card.zoomed {
	transform: scale(1.04);
}

/* 令牌型牌面：矩形描边和高光会露出直角外框，改用贴合轮廓的投影 */
.board-card.has-plate::after,
.board-card.has-plate.active::before,
.board-card.has-plate.lineage::before {
	display: none;
}

.board-card.has-plate.lineage {
	filter: drop-shadow(0 0 4px rgba(138, 109, 59, 0.45));
}

.board-card.has-plate.active {
	filter: drop-shadow(0 10px 18px rgba(62, 35, 23, 0.3));
}

.card-body {
	position: relative;
	width: 100%;
	height: 100%;
	padding: 26px 5px 8px;
	box-sizing: border-box;
	border-radius: inherit;
	overflow: hidden;
	display: flex;
	flex-direction: column;
	align-items: center;
}

/* 整张牌面底图：牌头圆窗、雕边、字板已预渲染，尺寸与 90×160 卡片一一对应 */
.card-plate {
	position: absolute;
	inset: 0;
	width: 100%;
	height: 100%;
	z-index: 0;
	pointer-events: none;
}

/* 牌头雕花：独立 PNG，带透明通道，覆盖在材质与色调层之上 */
.card-crown {
	position: absolute;
	top: 2px;
	left: 5px;
	width: calc(100% - 10px);
	height: 18px;
	z-index: 3;
	pointer-events: none;
}

/* 材质贴图层 / 色调层：贴图负责纹理，色调层只负责把颜色压回当前主题 */
.card-texture {
	position: absolute;
	inset: 0;
	width: 100%;
	height: 100%;
	z-index: 0;
	pointer-events: none;
}

.card-tint {
	position: absolute;
	inset: 0;
	z-index: 1;
	pointer-events: none;
}

.card-avatar,
.card-username {
	position: relative;
	z-index: 2;
}

/* 画布使用固定 px 坐标，卡片内部尺寸也必须用 px，避免 H5 大屏 rpx 放大后撑破卡片 */
.card-avatar {
	width: 52px;
	height: 52px;
	border-radius: 50%;
	overflow: hidden;
	background: rgba(255, 255, 255, 0.16);
	box-sizing: border-box;
	flex-shrink: 0;
	box-shadow: 0 2px 6px rgba(62, 35, 23, 0.18);
}

.card-avatar-img {
	width: 100%;
	/* aspect-ratio: 1; */
	height: 100%;
}

.card-username,
.card-relationship,
.card-title {
	word-break: break-all;
}

.card-username {
	margin-top: 12px;
	height: 56px;
	width: 100%;
	padding: 4px 5px;
	box-sizing: border-box;
	border-radius: 4px;
	box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), inset 0 0 0 1px rgba(0, 0, 0, 0.16);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 13px;
	font-weight: 600;
	line-height: 1.25;
	writing-mode: vertical-lr;
	text-orientation: upright;
	letter-spacing: 1px;
	font-family: 'Songti SC', 'Source Han Serif SC', 'Noto Serif SC', serif;
}

/* 牌面自带字板，名字不再额外加内框 */
.card-username.has-plate {
	box-shadow: none;
}

.card-relationship {
	position: absolute;
	right: 14px;
	bottom: 16px;
	font-size: 10px;
	line-height: 1.2;
	opacity: 0.9;
	writing-mode: vertical-lr;
	text-orientation: upright;
	letter-spacing: 1px;
	text-align: center;
	z-index: 2;
}

.card-title {
	position: absolute;
	top: 14px;
	right: 16px;
	width: auto;
	font-size: 9px;
	line-height: 1;
	text-align: right;
	opacity: 0.85;
	z-index: 2;
}

/* 只调整牌内的对比度，保持 90 × 160 画布坐标和关系线锚点。 */
.family-card .card-body {
	padding: 0;
	border-radius: 0;
}
</style>
