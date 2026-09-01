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
		@touchstart.stop="onPointerStart && onPointerStart($event)"
		@touchmove.stop="onPointerMove && onPointerMove($event)"
		@touchend.stop="onPointerEnd && onPointerEnd($event)"
		@mousedown.stop="onPointerStart && onPointerStart($event)"
		@mousemove.stop="onPointerMove && onPointerMove($event)"
		@mouseup.stop="onPointerEnd && onPointerEnd($event)"
		@mouseleave.stop="onPointerEnd && onPointerEnd($event)"
	>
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
			:key="cardInfo.node_id"
			class="card board-card"
			:class="[
				`card-gender-${getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.gender_index ?? getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.gender ?? 3}`,
				props.draggingCards.includes(cardInfo) || cardInfo.isZoomed ? 'zoomed' : '',
				String(cardInfo.node_id || '') === String(activeNodeId || '') ? 'active' : ''
			]"
			:style="{
				left: `${cardInfo.x}px`,
				top: `${cardInfo.y}px`,
				width: `${cardWidth}px`,
				height: `${cardHeight}px`,
				...getCardBoxStyle(cardInfo),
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
				<view class="card-avatar" :style="getCardAvatarStyle(cardInfo)">
					<image class="card-avatar-img" :src="getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.avatar_display_url || getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.avatar_url || getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.avatar || '/static/navigationbar/profile.png'" mode="aspectFill" />
				</view>
				<view class="card-username" :style="getCardTextStyle(cardInfo)">
					{{ getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.username || getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.nickname || '未知成员' }}
				</view>
				<view class="card-relationship" :style="getCardTextStyle(cardInfo)">
					<text>{{ cardInfo.isPlaceholder ? '' : (cardInfo.tag || cardInfo.appellation || cardInfo.relationship || cardInfo.member_role_title || '成员') }}</text>
				</view>
				<view class="card-title" :style="getCardTitleStyle(cardInfo)">
					<text v-if="getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)?.manage">可管理</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'
import { CANVAS_STYLE_PRESETS, CARD_STYLE_PRESETS } from '@/components/tree-style-switcher/stylePresets'

const props = defineProps({
	canvasContainerStyle: { type: Object, default: () => (CANVAS_STYLE_PRESETS[0] || {}).canvas || {} },
	starryBgSrc: { type: String, default: '' },
	offsetX: { type: Number, default: 0 },
	offsetY: { type: Number, default: 0 },
	scale: { type: Number, default: 1 },
	canvasWidth: { type: Number, default: 2200 },
	canvasHeight: { type: Number, default: 2600 },
	cardList: { type: Array, default: () => [] },
	lineList: { type: Array, default: () => [] },
	draggingCards: { type: Array, default: () => [] },
	cardWidth: { type: Number, default: 90 },
	cardHeight: { type: Number, default: 160 },
	lineColor: { type: String, default: (CANVAS_STYLE_PRESETS[0] || {}).lineColor || '#a5845d' },
	getUserinfo: { type: Function, default: null },
	cardStyleConfig: { type: Object, default: () => (CARD_STYLE_PRESETS[0] || {}).card || {} },
	activeNodeId: { type: String, default: '' },
	onPointerStart: { type: Function, default: null },
	onPointerMove: { type: Function, default: null },
	onPointerEnd: { type: Function, default: null },
	onCardPressStart: { type: Function, default: null },
	onCardPressMove: { type: Function, default: null },
	onCardPressEnd: { type: Function, default: null },
})

const lineThickness = 3

const styleKeyMap = {
	1: 'male',
	2: 'female',
	3: 'unknown',
	0: 'unknown',
}

function getCanvasUserinfo(uid) {
	return props.getUserinfo?.(uid) || {}
}

function getGenderStyle(cardInfo = {}) {
	const userinfo = getCanvasUserinfo(cardInfo.member_uid || cardInfo.node_id)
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

function getCardTitleStyle(cardInfo = {}) {
	const style = getGenderStyle(cardInfo)
	return {
		color: style.titleColor || style.color,
	}
}

function buildSegment(x1, y1, x2, y2, id) {
	const dx = x2 - x1
	const dy = y2 - y1
	const length = Math.sqrt(dx * dx + dy * dy)
	if (!length) {
		return null
	}
	const angle = Math.atan2(dy, dx) * 180 / Math.PI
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
	const cardMap = new Map((props.cardList || []).map(item => [String(item.node_id || item.uid || '').trim(), item]))
	const segments = []
	const sourceLineList = Array.isArray(props.lineList) && props.lineList.length
		? props.lineList
		: (props.cardList || []).map(card => ({
			from_uid: String(card?.parent_node_id || '').trim(),
			to_uid: String(card?.node_id || card?.uid || '').trim(),
			connectorGapY: Number(card?.connectorGapY || 136),
		}))
	;(sourceLineList || []).forEach(lineItem => {
		const familyDirection = String(lineItem?.family_direction || '').trim()
		const parentUidList = Array.isArray(lineItem?.parent_uid_list)
			? lineItem.parent_uid_list.map(uid => String(uid || '').trim()).filter(Boolean)
			: [lineItem?.parent_left_uid, lineItem?.parent_right_uid].map(uid => String(uid || '').trim()).filter(Boolean)
		const familyChildUidList = Array.isArray(lineItem?.child_uid)
			? lineItem.child_uid.map(uid => String(uid || '').trim()).filter(Boolean)
			: []
		if (familyDirection && parentUidList.length && familyChildUidList.length) {
			const parentCards = parentUidList
				.map(uid => cardMap.get(uid))
				.filter(Boolean)
				.sort((left, right) => Number(left.x || 0) - Number(right.x || 0))
			const childCoords = familyChildUidList
				.map(uid => {
					const childBox = cardMap.get(uid)
					if (!childBox) {
						return null
					}
					return {
						centerX: Number(childBox.x || 0) + props.cardWidth / 2,
						topY: Number(childBox.y || 0),
					}
				})
				.filter(Boolean)
			if (!parentCards.length || !childCoords.length) {
				return
			}
			if (parentCards.length >= 2) {
				const leftParent = parentCards[0]
				const rightParent = parentCards[parentCards.length - 1]
				const partnerSegment = buildSegment(
					Number(leftParent.x || 0) + props.cardWidth,
					Number(leftParent.y || 0) + props.cardHeight / 2,
					Number(rightParent.x || 0),
					Number(rightParent.y || 0) + props.cardHeight / 2,
					`${String(lineItem?.from_uid || '').trim()}-partner`,
				)
				if (partnerSegment) {
					segments.push(partnerSegment)
				}
			}
			const middleParent = parentCards[Math.floor(parentCards.length / 2)]
			const midPointX = parentCards.length >= 2
				? (Number(parentCards[0].x || 0) + props.cardWidth + Number(parentCards[parentCards.length - 1].x || 0)) / 2
				: Number(middleParent.x || 0) + props.cardWidth / 2
			const midPointY = familyDirection === 'child'
				? Number(middleParent.y || 0) + props.cardHeight
				: Number(middleParent.y || 0) + props.cardHeight / 2
			const transitionPointY = Math.min(...childCoords.map(child => child.topY)) - 10
			const trunkSegment = buildSegment(midPointX, midPointY, midPointX, transitionPointY, `${String(lineItem?.from_uid || '').trim()}-trunk`)
			if (trunkSegment) {
				segments.push(trunkSegment)
			}
			childCoords.forEach((child, childIndex) => {
				const horizontalSegment = buildSegment(midPointX, transitionPointY, child.centerX, transitionPointY, `${String(lineItem?.from_uid || '').trim()}-branch-${childIndex}`)
				const verticalSegment = buildSegment(child.centerX, transitionPointY, child.centerX, child.topY, `${String(lineItem?.from_uid || '').trim()}-child-${childIndex}`)
				if (horizontalSegment) {
					segments.push(horizontalSegment)
				}
				if (verticalSegment) {
					segments.push(verticalSegment)
				}
			})
			return
		}
		const parentNodeId = String(lineItem?.from_uid || '').trim()
		const childNodeId = String(lineItem?.to_uid || '').trim()
		const lineMode = String(lineItem?.line_mode || '').trim()
		if (!parentNodeId) {
			return
		}
		const parentCard = cardMap.get(parentNodeId)
		const childCard = cardMap.get(childNodeId)
		if (!parentCard) {
			return
		}
		if (!childCard) {
			return
		}
		if (lineMode === 'same_level') {
			const fromX = Number(parentCard.x || 0) + props.cardWidth
			const fromY = Number(parentCard.y || 0) + props.cardHeight / 2
			const toX = Number(childCard.x || 0)
			const toY = Number(childCard.y || 0) + props.cardHeight / 2
			const siblingSegment = buildSegment(fromX, fromY, toX, toY, `${parentNodeId}-${childNodeId}-same`)
			if (siblingSegment) {
				segments.push(siblingSegment)
			}
			return
		}
		const parentBottomX = Number(parentCard.x || 0) + props.cardWidth / 2
		const parentBottomY = Number(parentCard.y || 0) + props.cardHeight
		const childTopX = Number(childCard.x || 0) + props.cardWidth / 2
		const childTopY = Number(childCard.y || 0)
		const middleY = parentBottomY + (Number(lineItem?.connectorGapY || childCard?.connectorGapY || 136) / 2)
		const segmentKey = childNodeId || `${parentNodeId}-${childTopX}-${childTopY}`
		const firstSegment = buildSegment(parentBottomX, parentBottomY, parentBottomX, middleY, `${segmentKey}-v1`)
		const secondSegment = buildSegment(parentBottomX, middleY, childTopX, middleY, `${segmentKey}-h`)
		const thirdSegment = buildSegment(childTopX, middleY, childTopX, childTopY, `${segmentKey}-v2`)
		if (firstSegment) segments.push(firstSegment)
		if (secondSegment) segments.push(secondSegment)
		if (thirdSegment) segments.push(thirdSegment)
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
	border-radius: 18rpx;
	box-sizing: border-box;
	z-index: 2;
	transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.board-card.active {
	transform: scale(1.04);
	box-shadow: 0 0 0 8rpx rgba(255, 255, 255, 0.12), 0 18rpx 36rpx rgba(19, 29, 39, 0.24);
}

.board-card.zoomed {
	transform: scale(1.04);
}

.card-body {
	position: relative;
	width: 100%;
	height: 100%;
	padding: 12rpx 10rpx 14rpx;
	box-sizing: border-box;
	border-radius: inherit;
	display: flex;
	flex-direction: column;
	align-items: center;
}

.card-avatar {
	width: 140rpx;
	height: 140rpx;
	border-radius: 50%;
	overflow: hidden;
	background: rgba(255, 255, 255, 0.12);
	box-sizing: border-box;
	flex-shrink: 0;
}

.card-avatar-img {
	width: 100%;
	height: 100%;
}


.card-username,
.card-relationship,
.card-title {
	word-break: break-all;
}

.card-username {
	margin-top: 24rpx;
	height: 120rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 26rpx;
	font-weight: 600;
	line-height: 1.2;
	writing-mode: vertical-lr;
	text-orientation: upright;
	letter-spacing: 2rpx;
}


.card-relationship {
	position: absolute;
	right: 16rpx;
	bottom: 18rpx;
	font-size: 22rpx;
	line-height: 1.2;
	opacity: 0.96;
	text-align: center;
	writing-mode: vertical-lr;
	text-orientation: upright;
	letter-spacing: 2rpx;
}


.card-title {
	position: absolute;
	top: 10rpx;
	right: 10rpx;
	width: auto;
	font-size: 20rpx;
	line-height: 1;
	text-align: right;
}
</style>
