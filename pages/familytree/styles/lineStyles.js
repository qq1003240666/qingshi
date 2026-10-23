/**
 * 连线样式 & 画布背景样式管理
 *
 * 职责：
 * 1. 管理画布样式预设的选择
 * 2. 计算画布容器样式、连线颜色
 * 3. 处理星空背景图生成
 * 4. 持久化画布样式选择
 *
 * 画布样式预设来自 components/tree-style-switcher/stylePresets.js
 */
import { computed } from 'vue'
import { CANVAS_STYLE_PRESETS, DEFAULT_CANVAS_STYLE_ID, STARRY_STYLE_ID, generateStarryBgImage } from '@/components/tree-style-switcher/stylePresets'

export function useLineStyles({ canvasStyleId, canvasWidth, canvasHeight, onStyleChange }) {
	// 当前选中的画布样式预设
	const currentCanvasPreset = computed(() => {
		return CANVAS_STYLE_PRESETS.find(item => item.id === canvasStyleId.value) || CANVAS_STYLE_PRESETS[0]
	})

	// 是否星空模式
	const isStarryMode = computed(() => canvasStyleId.value === STARRY_STYLE_ID)

	// 画布容器样式（背景色等）
	const canvasContainerStyle = computed(() => {
		return { ...(currentCanvasPreset.value.canvas || {}) }
	})

	// 连线颜色
	const canvasLineColor = computed(() => currentCanvasPreset.value.lineColor)

	/**
	 * 设置画布样式
	 * @param {string} presetId - 样式预设 id
	 * @param {object} options
	 * @param {Function} options.onStarry - 切换到星空模式时的回调（用于刷新背景图）
	 */
	function setCanvasStyle(presetId, options = {}) {
		const safeId = String(presetId || '').trim()
		if (!safeId || !CANVAS_STYLE_PRESETS.some(item => item.id === safeId)) return
		canvasStyleId.value = safeId
		if (safeId === STARRY_STYLE_ID) {
			options.onStarry?.()
		}
		onStyleChange?.()
	}

	return {
		currentCanvasPreset,
		isStarryMode,
		canvasContainerStyle,
		canvasLineColor,
		setCanvasStyle,
	}
}

export { CANVAS_STYLE_PRESETS, DEFAULT_CANVAS_STYLE_ID, STARRY_STYLE_ID, generateStarryBgImage }
