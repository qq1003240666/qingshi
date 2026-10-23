/**
 * 无限画布（雕刻）页面常量
 * 存储 key 统一登记在 config/app.js 的 APP_CONFIG.storageKeys，此处仅做语义化映射
 */
import { APP_CONFIG } from '@/config/app'

export const ENGRAVING_STORAGE_KEYS = {
	// 视口缓存（缩放/偏移/画布样式/作者显隐）
	viewport: APP_CONFIG.storageKeys.engravingViewport,
	// 旧独立存储 key（一次性迁移用，迁移后不再写入）
	legacyCanvasStyle: APP_CONFIG.storageKeys.engravingCanvasStyle,
	legacyHideAuthor: APP_CONFIG.storageKeys.engravingHideAuthor,
}
