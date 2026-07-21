/**
 * 族谱画布视口控制
 *
 * 职责：
 * 1. 单指拖拽平移画布
 * 2. 双指捏合缩放画布
 * 3. 缩放按钮（放大/缩小）
 * 4. 居中按钮
 * 5. 边界约束（画布不能拖出视口外）
 *
 * 视口变化结束时触发 onViewportChangeEnd 回调（用于持久化）
 * 缩放变化时触发 onViewportScaleChange 回调
 */
import { ref } from 'vue'

export function useFamilyViewport(options = {}) {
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
		onViewportChangeEnd,
		onViewportScaleChange,
	} = options

	const lastTouch = ref(null)
	const lastMoveTime = ref(0)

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

	function emitViewportChangeEnd() {
		onViewportChangeEnd?.({
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
		})
	}

	function emitViewportScaleChange() {
		onViewportScaleChange?.({
			offsetX: offsetX.value,
			offsetY: offsetY.value,
			scale: scale.value,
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

	function onPointerStart(event) {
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
			const constrained = checkBoundaries(offsetX.value + deltaX, offsetY.value + deltaY)
			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY
			lastTouch.value = {
				x: point.x,
				y: point.y,
			}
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
			const centerX = (Number(touch1.pageX || 0) + Number(touch2.pageX || 0)) / 2
			const centerY = (Number(touch1.pageY || 0) + Number(touch2.pageY || 0)) / 2
			const deltaOffsetX = (centerX - Number(offsetX.value || 0)) * (1 - scaleRatio)
			const deltaOffsetY = (centerY - Number(offsetY.value || 0)) * (1 - scaleRatio)
			scale.value = nextScale
			const constrained = checkBoundaries(offsetX.value + deltaOffsetX, offsetY.value + deltaOffsetY)
			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY
			lastTouch.value = {
				distance: nextDistance,
				centerX,
				centerY,
			}
		}
	}

	function onPointerEnd() {
		lastTouch.value = null
		emitViewportChangeEnd()
	}

	function handleMagnifierTap(type) {
		const currentScale = Number(scale.value || 1)
		const step = 0.1
		let nextScale = type === 'big'
			? Number((currentScale + step).toFixed(2))
			: Number((currentScale - step).toFixed(2))
		nextScale = Math.min(Math.max(nextScale, minScale), maxScale)
		const centerX = (Number(windowWidth.value || 0) / 2 - Number(offsetX.value || 0)) / currentScale
		const centerY = (Number(windowHeight.value || 0) / 2 - Number(offsetY.value || 0)) / currentScale
		const constrained = checkBoundaries(
			Number(windowWidth.value || 0) / 2 - centerX * nextScale,
			Number(windowHeight.value || 0) / 2 - centerY * nextScale,
		)
		scale.value = nextScale
		offsetX.value = constrained.offsetX
		offsetY.value = constrained.offsetY
		emitViewportScaleChange()
	}

	function handlerestoreCenter() {
		offsetX.value = -(Number(canvasWidth.value || 0) / 2) + (Number(windowWidth.value || 0) / 2)
		offsetY.value = -(Number(canvasHeight.value || 0) / 2) + (Number(windowHeight.value || 0) / 2)
		scale.value = 1
		emitViewportScaleChange()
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
