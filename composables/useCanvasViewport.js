/**
 * 画布视口控制（族谱 / 组织树 / 无限画布共用）
 *
 * 职责：
 * 1. 单指拖拽平移画布
 * 2. 双指捏合缩放画布
 * 3. 缩放按钮（放大/缩小）
 * 4. 居中按钮
 * 5. 边界约束（画布不能拖出视口外）
 *
 * zoomAnchor 缩放锚点：
 * - 'pinch'（默认）：双指中点锚定缩放（族谱 / 组织树）
 * - 'center'：屏幕中心锚定缩放（无限画布，缩放前后屏幕中心对应的世界坐标不变）
 *
 * 视口变化过程中触发 onViewportChange 回调（无限画布用于同步世界坐标 showX/showY）
 * 视口变化结束时触发 onViewportChangeEnd 回调（用于持久化）
 * 缩放变化时触发 onViewportScaleChange 回调
 * 回调 payload 均携带 { offsetX, offsetY, scale, atBoundary }
 */
import { ref } from 'vue'

export function useCanvasViewport(options = {}) {
	const {
		windowWidth,
		windowHeight,
		canvasWidth,
		canvasHeight,
		offsetX,
		offsetY,
		scale,
		maxScale = 1.35,
		minScale = 0.3,
		padding = 5,
		step = 0.1,
		zoomAnchor = 'pinch',
		onViewportChange,
		onViewportChangeEnd,
		onViewportScaleChange,
	} = options

	const lastTouch = ref(null)
	const lastMoveTime = ref(0)
	let lastAtBoundary = false

	function getFirstPoint(event) {
		if (event?.touches?.length) {
			return {
				x: Number(event.touches[0].pageX || 0),
				y: Number(event.touches[0].pageY || 0),
			}
		}
		if (event?.pageX !== undefined) {
			return {
				x: Number(event.pageX || 0),
				y: Number(event.pageY || 0),
			}
		}
		return null
	}

	function emitViewportChange(atBoundary) {
		lastAtBoundary = atBoundary === true
		onViewportChange?.({
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
			atBoundary: lastAtBoundary,
		})
	}

	function emitViewportChangeEnd() {
		onViewportChangeEnd?.({
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
			atBoundary: lastAtBoundary,
		})
	}

	function emitViewportScaleChange(atBoundary) {
		lastAtBoundary = atBoundary === true
		onViewportScaleChange?.({
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
			atBoundary: lastAtBoundary,
		})
	}

	/**
	 * 边界约束
	 * 画布小于视口时居中，大于视口时限制不能拖出边界
	 */
	function checkBoundaries(newOffsetX, newOffsetY) {
		const viewportWidth = Number(windowWidth.value || 0)
		const viewportHeight = Number(windowHeight.value || 0)
		const scaledWidth = Number(canvasWidth.value || 0) * Number(scale.value || 1)
		const scaledHeight = Number(canvasHeight.value || 0) * Number(scale.value || 1)
		let constrainedX = Number(newOffsetX || 0)
		let constrainedY = Number(newOffsetY || 0)

		if (scaledWidth <= viewportWidth - 2 * padding) {
			constrainedX = (viewportWidth - scaledWidth) / 2
		} else {
			const minX = viewportWidth - scaledWidth - padding
			const maxX = padding
			constrainedX = Math.max(minX, Math.min(constrainedX, maxX))
		}

		if (scaledHeight <= viewportHeight - 2 * padding) {
			constrainedY = (viewportHeight - scaledHeight) / 2
		} else {
			const minY = viewportHeight - scaledHeight - padding
			const maxY = padding
			constrainedY = Math.max(minY, Math.min(constrainedY, maxY))
		}

		return {
			offsetX: constrainedX,
			offsetY: constrainedY,
		}
	}

	// 应用边界约束并记录是否触界
	function applyConstrained(newOffsetX, newOffsetY) {
		const constrained = checkBoundaries(newOffsetX, newOffsetY)
		const atBoundary = constrained.offsetX !== Number(newOffsetX || 0)
			|| constrained.offsetY !== Number(newOffsetY || 0)
		return { ...constrained, atBoundary }
	}

	function onPointerStart(event) {
		lastAtBoundary = false
		const point = getFirstPoint(event)
		if (!point) {
			return
		}
		if (event?.touches?.length === 1 || !event?.touches) {
			lastTouch.value = {
				x: point.x,
				y: point.y,
				time: Date.now(),
			}
			return
		}
		if (event?.touches?.length === 2) {
			const [touch1, touch2] = event.touches
			const dx = Number(touch2.pageX || 0) - Number(touch1.pageX || 0)
			const dy = Number(touch2.pageY || 0) - Number(touch1.pageY || 0)
			lastTouch.value = {
				distance: Math.sqrt(dx * dx + dy * dy),
				centerX: (Number(touch1.pageX || 0) + Number(touch2.pageX || 0)) / 2,
				centerY: (Number(touch1.pageY || 0) + Number(touch2.pageY || 0)) / 2,
			}
		}
	}

	function onPointerMove(event) {
		const now = Date.now()
		if (now - Number(lastMoveTime.value || 0) < 16) {
			return
		}
		lastMoveTime.value = now

		const point = getFirstPoint(event)
		if (!point) {
			return
		}

		if ((event?.touches?.length === 1 || !event?.touches) && lastTouch.value?.x !== undefined) {
			const deltaX = point.x - Number(lastTouch.value.x || 0)
			const deltaY = point.y - Number(lastTouch.value.y || 0)
			const constrained = applyConstrained(offsetX.value + deltaX, offsetY.value + deltaY)
			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY
			lastTouch.value = {
				x: point.x,
				y: point.y,
			}
			emitViewportChange(constrained.atBoundary)
			return
		}

		if (event?.touches?.length === 2 && lastTouch.value?.distance) {
			const [touch1, touch2] = event.touches
			const dx = Number(touch2.pageX || 0) - Number(touch1.pageX || 0)
			const dy = Number(touch2.pageY || 0) - Number(touch1.pageY || 0)
			const nextDistance = Math.sqrt(dx * dx + dy * dy)
			const rawScale = Number(scale.value || 1) * (nextDistance / Number(lastTouch.value.distance || 1))
			const nextScale = Math.min(Math.max(rawScale, minScale), maxScale)
			const scaleRatio = nextScale / Number(scale.value || 1)
			// 锚点：双指中点（pinch）或屏幕中心（center）
			const centerX = zoomAnchor === 'center'
				? Number(windowWidth.value || 0) / 2
				: (Number(touch1.pageX || 0) + Number(touch2.pageX || 0)) / 2
			const centerY = zoomAnchor === 'center'
				? Number(windowHeight.value || 0) / 2
				: (Number(touch1.pageY || 0) + Number(touch2.pageY || 0)) / 2
			const deltaOffsetX = (centerX - Number(offsetX.value || 0)) * (1 - scaleRatio)
			const deltaOffsetY = (centerY - Number(offsetY.value || 0)) * (1 - scaleRatio)
			scale.value = nextScale
			const constrained = applyConstrained(offsetX.value + deltaOffsetX, offsetY.value + deltaOffsetY)
			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY
			lastTouch.value = {
				distance: nextDistance,
				centerX,
				centerY,
			}
			emitViewportChange(constrained.atBoundary)
		}
	}

	function onPointerEnd() {
		lastTouch.value = null
		emitViewportChangeEnd()
	}

	function handleMagnifierTap(type) {
		const currentScale = Number(scale.value || 1)
		const stepValue = Number(step || 0.1)
		let nextScale = type === 'big'
			? Number((currentScale + stepValue).toFixed(2))
			: Number((currentScale - stepValue).toFixed(2))
		nextScale = Math.min(Math.max(nextScale, minScale), maxScale)
		const centerX = (Number(windowWidth.value || 0) / 2 - Number(offsetX.value || 0)) / currentScale
		const centerY = (Number(windowHeight.value || 0) / 2 - Number(offsetY.value || 0)) / currentScale
		const constrained = applyConstrained(
			Number(windowWidth.value || 0) / 2 - centerX * nextScale,
			Number(windowHeight.value || 0) / 2 - centerY * nextScale,
		)
		scale.value = nextScale
		offsetX.value = constrained.offsetX
		offsetY.value = constrained.offsetY
		emitViewportScaleChange(constrained.atBoundary)
	}

	function handlerestoreCenter() {
		offsetX.value = -(Number(canvasWidth.value || 0) / 2) + (Number(windowWidth.value || 0) / 2)
		offsetY.value = -(Number(canvasHeight.value || 0) / 2) + (Number(windowHeight.value || 0) / 2)
		scale.value = 1
		emitViewportScaleChange(false)
	}

	return {
		checkBoundaries,
		onPointerStart,
		onPointerMove,
		onPointerEnd,
		handleMagnifierTap,
		handlerestoreCenter,
	}
}
