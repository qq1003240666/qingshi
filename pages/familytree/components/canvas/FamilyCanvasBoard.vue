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
				draggingCards.includes(cardInfo) || cardInfo.isZoomed ? 'zoomed' : '',
				String(cardInfo.uid || '') === String(activeUid || '') ? 'active' : '',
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
					<image class="card-avatar-img" :src="resolveAvatarUrl(cardInfo.uid)" mode="aspectFill" @error="handleAvatarError(cardInfo.uid)" />
				</view>
				<view class="card-username" :style="getCardTextStyle(cardInfo)">
					{{ resolveUsername(cardInfo.uid) }}
				</view>
				<view class="card-relationship" :style="getCardTextStyle(cardInfo)">
					<text>{{ cardInfo.appellation || cardInfo.relationship || '' }}</text>
				</view>
				<view class="card-title" :style="getCardTitleStyle(cardInfo)">
					<text v-if="resolveManage(cardInfo.uid)">可管理</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, reactive } from 'vue'
import { CANVAS_STYLE_PRESETS, CARD_STYLE_PRESETS } from '../../constants'
import { fallbackAvatarToRemote } from '@/utils/avatarCache'

const props = defineProps({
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
	return Number(userinfo.gender_index ?? userinfo.gender ?? 3)
}

// 加载失败的头像回退表：uid → 可立即展示的 OSS 地址（本地缓存文件失效时不再使用 avatar_display_url 死路径）
const failedAvatarMap = reactive({})

function resolveAvatarUrl(uid) {
	if (failedAvatarMap[uid]) {
		return failedAvatarMap[uid]
	}
	const userinfo = getCanvasUserinfo(uid)
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || '/static/navigationbar/profile.png'
}

// 头像未加载或加载失败时：移除失效的本地缓存映射、后台重新下载，并立即回退到 OSS 地址显示
function handleAvatarError(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid || failedAvatarMap[safeUid]) {
		return
	}
	const userinfo = getCanvasUserinfo(safeUid)
	const remoteUrl = String(userinfo.avatar || userinfo.avatar_url || '').trim()
	failedAvatarMap[safeUid] = fallbackAvatarToRemote(remoteUrl) || '/static/navigationbar/profile.png'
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

const lineThickness = 3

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
	const segments = []
	;(props.lineList || []).forEach((lineItem, connectionIndex) => {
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

		const trunkSegment = buildSegment(midPointX, midPointY, midPointX, transitionPointY, `trunk-${connectionIndex}`)
		if (trunkSegment) {
			segments.push(trunkSegment)
		}

		childCoords.forEach((child, childIndex) => {
			const horizontalSegment = buildSegment(midPointX, transitionPointY, child.centerX, transitionPointY, `branch-${connectionIndex}-${childIndex}`)
			const verticalSegment = buildSegment(child.centerX, transitionPointY, child.centerX, child.topY, `child-${connectionIndex}-${childIndex}`)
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
	/* aspect-ratio: 1; */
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
	writing-mode: vertical-lr;
	text-orientation: upright;
	letter-spacing: 2rpx;
	text-align: center;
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
