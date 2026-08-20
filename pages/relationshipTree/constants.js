/**
 * 族谱关系树常量定义
 */

export const TREE_CANVAS_SIZE = {
	width: 4400,
	height: 5200,
}

export const TREE_CARD_SIZE = {
	width: 90,
	height: 160,
	horizontalGap: 32,
	levelGap: 180,
}

export const TREE_STORAGE_KEYS = {
	state: 'family-tree-state',
	cardList: 'family-tree-card-list',
	lineList: 'family-tree-line-list',
}

export const FAMILY_TREE_REFRESH_EVENT = 'family-tree-refresh'

export const TREE_SCALE_LIMIT = {
	min: 0.3,
	max: 2,
	step: 0.1,
}

/**
 * 血缘关系可见级别标签
 */
export const CAN_VIEW_LEVEL_LABELS = [
	'0 只有直系可见',
	'1 亲兄弟可见',
	'2 叔婶可见',
	'3 堂表兄弟可见',
	'4 子侄可见',
	'99 所有人可见',
]

export const CAN_VIEW_LEVEL_VALUES = [0, 1, 2, 3, 4, 99]

/**
 * 画布样式预设
 */
export {
	CANVAS_STYLE_PRESETS,
	CARD_STYLE_PRESETS,
	DEFAULT_CANVAS_STYLE_ID,
	DEFAULT_CARD_STYLE_ID,
	generateStarryStarsBg,
} from '@/components/tree-style-switcher/stylePresets'
