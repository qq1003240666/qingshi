/**
 * 卡片样式管理
 *
 * 职责：
 * 1. 管理卡片样式预设的选择
 * 2. 计算当前卡片样式配置
 * 3. 持久化卡片样式选择
 *
 * 卡片样式预设来自 components/tree-style-switcher/stylePresets.js
 */
import { computed } from 'vue'
import { CARD_STYLE_PRESETS, DEFAULT_CARD_STYLE_ID } from '@/components/tree-style-switcher/stylePresets'

export function useCardStyles({ cardStyleId, onStyleChange }) {
	// 当前选中的卡片样式预设
	const currentCardPreset = computed(() => {
		return CARD_STYLE_PRESETS.find(item => item.id === cardStyleId.value) || CARD_STYLE_PRESETS[0]
	})

	// 卡片样式配置（传递给画布组件）
	const cardStyleConfig = computed(() => currentCardPreset.value.card)

	/**
	 * 设置卡片样式
	 * @param {string} presetId - 样式预设 id
	 */
	function setCardStyle(presetId) {
		const safeId = String(presetId || '').trim()
		if (!safeId || !CARD_STYLE_PRESETS.some(item => item.id === safeId)) return
		cardStyleId.value = safeId
		onStyleChange?.()
	}

	return {
		currentCardPreset,
		cardStyleConfig,
		setCardStyle,
	}
}

export { CARD_STYLE_PRESETS, DEFAULT_CARD_STYLE_ID }
