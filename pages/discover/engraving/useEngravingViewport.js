import { ref } from 'vue'

export function useEngravingViewport(options) {
	const {
		windowWidth,
		windowHeight,
		canvasWidth,
		canvasHeight,
		offsetX,
		offsetY,
		scale,
		showX,
		showY,
		inputShowX,
		inputShowY,
		lastTouch,
		lastMoveTime,
		canvasMaxEnlargeScale,
		canvasMaxReductionScale,
		padding,
		lastRenderedShowX,
		lastRenderedShowY,
		refreshThreshold = 180,
		onInteractionStart,
		onPointerEndCompleted,
		onViewportSettled,
	} = options

	const startShowX = ref(0)
	const startShowY = ref(0)
	const startOffsetX = ref(0)
	const startOffsetY = ref(0)
	const isAtBoundary = ref(false)

	function getFirstPoint(event) {
		if (event.touches && event.touches.length > 0) {
			return {
				x: event.touches[0].pageX,
				y: event.touches[0].pageY,
			}
		}

		if (event.pageX !== undefined) {
			return {
				x: event.pageX,
				y: event.pageY,
			}
		}

		return null
	}

	function checkBoundaries(newOffsetX, newOffsetY) {
		const W = windowWidth.value
		const H = windowHeight.value
		const SW = canvasWidth.value * scale.value
		const SH = canvasHeight.value * scale.value
		const p = padding

		let constrainedX = newOffsetX
		let constrainedY = newOffsetY

		if (SW <= W - 2 * p) {
			constrainedX = (W - SW) / 2
		} else {
			const minX = W - SW - p
			const maxX = p
			constrainedX = Math.max(minX, Math.min(newOffsetX, maxX))
		}

		if (SH <= H - 2 * p) {
			constrainedY = (H - SH) / 2
		} else {
			const minY = H - SH - p
			const maxY = p
			constrainedY = Math.max(minY, Math.min(newOffsetY, maxY))
		}

		isAtBoundary.value = constrainedX !== newOffsetX || constrainedY !== newOffsetY

		return {
			offsetX: constrainedX,
			offsetY: constrainedY,
		}
	}

	function settleViewport() {
		onViewportSettled?.({
			showX: Number(showX.value || 0),
			showY: Number(showY.value || 0),
			scale: Number(scale.value || 1),
		})
	}

	const onPointerStart = event => {
		const point = getFirstPoint(event)
		if (!point) return

		onInteractionStart?.()

		if (event.touches?.length === 1 || !event.touches) {
			startShowX.value = Number(showX.value || 0)
			startShowY.value = Number(showY.value || 0)
			startOffsetX.value = Number(offsetX.value || 0)
			startOffsetY.value = Number(offsetY.value || 0)
			lastTouch.value = { x: point.x, y: point.y }
		} else if (event.touches?.length === 2) {
			const [t1, t2] = event.touches
			const dx = t2.pageX - t1.pageX
			const dy = t2.pageY - t1.pageY
			lastTouch.value = {
				distance: Math.sqrt(dx * dx + dy * dy),
				centerX: (t1.pageX + t2.pageX) / 2,
				centerY: (t1.pageY + t2.pageY) / 2,
			}
		}
	}

	const onPointerMove = event => {
		const now = Date.now()
		if (now - lastMoveTime.value < 16) return
		lastMoveTime.value = now

		const point = getFirstPoint(event)
		if (!point) return

		if ((event.touches?.length === 1 || !event.touches) && lastTouch.value?.x !== undefined) {
			const deltaX = point.x - lastTouch.value.x
			const deltaY = point.y - lastTouch.value.y
			const currentScale = Math.max(Number(scale.value || 1), 0.1)
			const constrained = checkBoundaries(offsetX.value + deltaX, offsetY.value + deltaY)

			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY

			const offsetDeltaX = constrained.offsetX - startOffsetX.value
			const offsetDeltaY = constrained.offsetY - startOffsetY.value
			showX.value = startShowX.value - offsetDeltaX / currentScale
			showY.value = startShowY.value - offsetDeltaY / currentScale
			inputShowX.value = String(parseInt(showX.value + windowWidth.value / 2, 10))
			inputShowY.value = String(parseInt(showY.value + windowHeight.value / 2, 10))

			lastTouch.value = { x: point.x, y: point.y }
		} else if (event.touches?.length === 2 && lastTouch.value?.distance) {
			const [t1, t2] = event.touches
			const dx = t2.pageX - t1.pageX
			const dy = t2.pageY - t1.pageY
			const newDistance = Math.sqrt(dx * dx + dy * dy)
			const centerX = (t1.pageX + t2.pageX) / 2
			const centerY = (t1.pageY + t2.pageY) / 2
			const rawScale = scale.value * (newDistance / lastTouch.value.distance)
			const clampedScale = Math.min(Math.max(rawScale, canvasMaxReductionScale), canvasMaxEnlargeScale)
			const scaleRatio = clampedScale / scale.value
			const offsetDeltaX = (centerX - offsetX.value) * (1 - scaleRatio)
			const offsetDeltaY = (centerY - offsetY.value) * (1 - scaleRatio)
			const constrained = checkBoundaries(offsetX.value + offsetDeltaX, offsetY.value + offsetDeltaY)

			scale.value = clampedScale
			offsetX.value = constrained.offsetX
			offsetY.value = constrained.offsetY
			lastTouch.value = { distance: newDistance, centerX, centerY }
		}
	}

	const onPointerEnd = () => {
		const requestDx = Number(showX.value || 0) - Number(lastRenderedShowX?.value || 0)
		const requestDy = Number(showY.value || 0) - Number(lastRenderedShowY?.value || 0)
		const distance = Math.sqrt(requestDx * requestDx + requestDy * requestDy)
		const shouldRefresh = distance >= refreshThreshold || isAtBoundary.value

		lastTouch.value = null
		isAtBoundary.value = false

		onPointerEndCompleted?.({
			shouldRefresh,
			showX: Number(showX.value || 0),
			showY: Number(showY.value || 0),
			scale: Number(scale.value || 1),
			offsetX: Number(offsetX.value || 0),
			offsetY: Number(offsetY.value || 0),
		})

		if (shouldRefresh) {
			settleViewport()
		}
	}

	const handleMagnifierTap = type => {
		const lastScale = scale.value
		const step = 0.1
		let nextScale = type === 'big'
			? parseFloat((lastScale + step).toFixed(2))
			: parseFloat((lastScale - step).toFixed(2))

		nextScale = Math.min(Math.max(nextScale, canvasMaxReductionScale), canvasMaxEnlargeScale)
		if (nextScale === lastScale) return

		const centerX = Number(windowWidth.value || 0) / 2
		const centerY = Number(windowHeight.value || 0) / 2
		const scaleRatio = nextScale / lastScale
		const offsetDeltaX = (centerX - Number(offsetX.value || 0)) * (1 - scaleRatio)
		const offsetDeltaY = (centerY - Number(offsetY.value || 0)) * (1 - scaleRatio)
		const nextOffsetX = Number(offsetX.value || 0) + offsetDeltaX
		const nextOffsetY = Number(offsetY.value || 0) + offsetDeltaY
		scale.value = nextScale
		const constrained = checkBoundaries(nextOffsetX, nextOffsetY)
		offsetX.value = constrained.offsetX
		offsetY.value = constrained.offsetY
	}

	return {
		checkBoundaries,
		onPointerStart,
		onPointerMove,
		onPointerEnd,
		handleMagnifierTap,
		settleViewport,
	}
}
