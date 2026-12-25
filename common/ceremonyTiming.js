// 仪式过场节奏开关
// 调试时把 CEREMONY_SLOW 设为 true：所有动画、音效、跳转延时统一按 3 倍慢放，
// 方便逐帧观察图片落位；调完改回 false 即恢复正式速度。
export const CEREMONY_SLOW = false
export const CEREMONY_SLOW_FACTOR = 3

// 正式速度下过场总时长（毫秒），慢放时自动乘以倍率
export const CEREMONY_BASE_MS = 2900
export const CEREMONY_TOTAL_MS = CEREMONY_SLOW ? CEREMONY_BASE_MS * CEREMONY_SLOW_FACTOR : CEREMONY_BASE_MS

// 时光胶囊「手稿入封 → 合盖 → 滴蜡封字 → 化光入河 → 漂至亲启之日」过场
export const CAPSULE_BASE_MS = 6900
export const CAPSULE_TOTAL_MS = CEREMONY_SLOW ? CAPSULE_BASE_MS * CEREMONY_SLOW_FACTOR : CAPSULE_BASE_MS
