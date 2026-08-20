export const CANVAS_STYLE_PRESETS = [
	{
		id: 'starry',
		name: '星空',
		canvas: {
			backgroundColor: '#0a0a1a',
			backgroundImage: [
				'radial-gradient(ellipse at 25% 30%, rgba(60, 30, 110, 0.25) 0%, transparent 55%)',
				'radial-gradient(ellipse at 65% 60%, rgba(20, 50, 130, 0.2) 0%, transparent 55%)',
				'radial-gradient(ellipse at 40% 12%, rgba(70, 20, 90, 0.18) 0%, transparent 40%)',
				'radial-gradient(ellipse at 80% 25%, rgba(40, 50, 140, 0.15) 0%, transparent 45%)',
			].join(', '),
			backgroundSize: '100% 100%',
			backgroundRepeat: 'no-repeat',
			boxShadow: 'inset 0 0 0 2px rgba(100, 130, 180, 0.1)',
		},
		lineColor: '#8a9bb5',
	},
	{
		id: 'classic',
		name: '经典暖棕',
		canvas: {
			backgroundColor: '#efe4d1',
			backgroundImage: [
				'radial-gradient(circle at 24px 24px, rgba(255,255,255,0.18) 0, rgba(255,255,255,0.18) 2px, transparent 2px)',
				'linear-gradient(135deg, rgba(255,255,255,0.08) 25%, transparent 25%, transparent 50%, rgba(255,255,255,0.08) 50%, rgba(255,255,255,0.08) 75%, transparent 75%, transparent)',
				'linear-gradient(180deg, #f7efe1 0%, #ecdcc4 55%, #e1ceb0 100%)',
			].join(', '),
			backgroundSize: '48px 48px, 48px 48px, 100% 100%',
			backgroundPosition: '0 0, 0 0, 0 0',
		},
		lineColor: '#a5845d',
	},
	{
		id: 'ink',
		name: '水墨青',
		canvas: {
			backgroundColor: '#e6ecef',
			backgroundImage: [
				'radial-gradient(circle at 24px 24px, rgba(255,255,255,0.16) 0, rgba(255,255,255,0.16) 2px, transparent 2px)',
				'linear-gradient(180deg, #eef3f6 0%, #d9e3e8 55%, #c5d2d9 100%)',
			].join(', '),
			backgroundSize: '48px 48px, 100% 100%',
			backgroundPosition: '0 0, 0 0',
		},
		lineColor: '#4a6b7c',
	},
	{
		id: 'jade',
		name: '翡翠绿',
		canvas: {
			backgroundColor: '#dde8df',
			backgroundImage: [
				'radial-gradient(circle at 24px 24px, rgba(255,255,255,0.18) 0, rgba(255,255,255,0.18) 2px, transparent 2px)',
				'linear-gradient(180deg, #ecf2ed 0%, #d2e0d5 55%, #bccfbf 100%)',
			].join(', '),
			backgroundSize: '48px 48px, 100% 100%',
			backgroundPosition: '0 0, 0 0',
		},
		lineColor: '#5a8a6a',
	},
	{
		id: 'rose',
		name: '玫瑰金',
		canvas: {
			backgroundColor: '#f0e0e4',
			backgroundImage: [
				'radial-gradient(circle at 24px 24px, rgba(255,255,255,0.2) 0, rgba(255,255,255,0.2) 2px, transparent 2px)',
				'linear-gradient(180deg, #f8ecee 0%, #ecd8dc 55%, #dec4ca 100%)',
			].join(', '),
			backgroundSize: '48px 48px, 100% 100%',
			backgroundPosition: '0 0, 0 0',
		},
		lineColor: '#b06a82',
	},
]

export const CARD_STYLE_PRESETS = [
	{
		id: 'classic',
		name: '经典蓝粉',
		card: {
			male: {
				background: 'linear-gradient(180deg, #315c73 0%, #17384a 100%)',
				border: '3rpx solid rgba(191, 227, 231, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(18, 52, 70, 0.28)',
				color: '#f3fbfc',
				titleColor: '#d6f4f7',
				avatarBorder: '3rpx solid rgba(230, 248, 250, 0.65)',
			},
			female: {
				background: 'linear-gradient(180deg, #75506b 0%, #4d3147 100%)',
				border: '3rpx solid rgba(247, 214, 228, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(82, 47, 67, 0.24)',
				color: '#fff6fb',
				titleColor: '#ffe0ee',
				avatarBorder: '3rpx solid rgba(255, 230, 242, 0.72)',
			},
			unknown: {
				background: 'linear-gradient(180deg, #5f6770 0%, #38404a 100%)',
				border: '3rpx solid rgba(224, 229, 235, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(42, 50, 60, 0.22)',
				color: '#f7fafc',
				titleColor: '#eef3f8',
				avatarBorder: '3rpx solid rgba(240, 244, 248, 0.68)',
			},
		},
	},
	{
		id: 'ink',
		name: '水墨青',
		card: {
			male: {
				background: 'linear-gradient(180deg, #3a6e8a 0%, #1f4259 100%)',
				border: '3rpx solid rgba(184, 214, 230, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(20, 50, 70, 0.28)',
				color: '#eef7fb',
				titleColor: '#c8e6f2',
				avatarBorder: '3rpx solid rgba(220, 240, 248, 0.65)',
			},
			female: {
				background: 'linear-gradient(180deg, #8a6e7a 0%, #5a4250 100%)',
				border: '3rpx solid rgba(232, 214, 222, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(82, 60, 72, 0.24)',
				color: '#fbf2f6',
				titleColor: '#f0d8e4',
				avatarBorder: '3rpx solid rgba(248, 228, 238, 0.72)',
			},
			unknown: {
				background: 'linear-gradient(180deg, #6a737d 0%, #42495a 100%)',
				border: '3rpx solid rgba(220, 226, 232, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(46, 54, 66, 0.22)',
				color: '#f5f8fb',
				titleColor: '#e2e8f0',
				avatarBorder: '3rpx solid rgba(236, 240, 246, 0.68)',
			},
		},
	},
	{
		id: 'jade',
		name: '翡翠绿',
		card: {
			male: {
				background: 'linear-gradient(180deg, #3a6b50 0%, #1d4230 100%)',
				border: '3rpx solid rgba(186, 224, 198, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(20, 60, 40, 0.28)',
				color: '#eef8f1',
				titleColor: '#c8e8d2',
				avatarBorder: '3rpx solid rgba(220, 244, 228, 0.65)',
			},
			female: {
				background: 'linear-gradient(180deg, #9a5a78 0%, #623048 100%)',
				border: '3rpx solid rgba(236, 206, 220, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(96, 50, 72, 0.24)',
				color: '#fbf0f5',
				titleColor: '#f0d2e0',
				avatarBorder: '3rpx solid rgba(248, 222, 234, 0.72)',
			},
			unknown: {
				background: 'linear-gradient(180deg, #6a7570 0%, #424a48 100%)',
				border: '3rpx solid rgba(222, 230, 226, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(46, 54, 52, 0.22)',
				color: '#f5f8f7',
				titleColor: '#e2e8e5',
				avatarBorder: '3rpx solid rgba(236, 242, 238, 0.68)',
			},
		},
	},
	{
		id: 'rose',
		name: '玫瑰金',
		card: {
			male: {
				background: 'linear-gradient(180deg, #6a4a7a 0%, #3e2a4e 100%)',
				border: '3rpx solid rgba(214, 196, 230, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(60, 40, 80, 0.28)',
				color: '#f5eefb',
				titleColor: '#dcc8ee',
				avatarBorder: '3rpx solid rgba(232, 218, 246, 0.65)',
			},
			female: {
				background: 'linear-gradient(180deg, #c08a64 0%, #8a5238 100%)',
				border: '3rpx solid rgba(240, 220, 198, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(120, 70, 50, 0.24)',
				color: '#fbf2ea',
				titleColor: '#f0d8c0',
				avatarBorder: '3rpx solid rgba(248, 232, 214, 0.72)',
			},
			unknown: {
				background: 'linear-gradient(180deg, #8a7080 0%, #584858 100%)',
				border: '3rpx solid rgba(230, 222, 226, 0.85)',
				boxShadow: '0 12rpx 24rpx rgba(72, 60, 70, 0.22)',
				color: '#f8f2f4',
				titleColor: '#e8dce2',
				avatarBorder: '3rpx solid rgba(242, 236, 240, 0.68)',
			},
		},
	},
]

export const DEFAULT_CANVAS_STYLE_ID = 'starry'
export const DEFAULT_CARD_STYLE_ID = 'classic'

/**
 * 生成星空背景的随机星点（600颗），每次调用返回新的一组随机星点
 * 无限画布、族谱、组织关系树共用此函数，确保星空样式一致
 */
export function generateStarryStarsBg() {
	const stars = []
	for (let i = 0; i < 600; i++) {
		const x = Math.floor(Math.random() * 100 * 10) / 10
		const y = Math.floor(Math.random() * 100 * 10) / 10
		const size = (2 + Math.random() * 11).toFixed(1)
		const alpha = (0.6 + Math.random() * 0.4).toFixed(2)
		const warm = Math.random() > 0.8 ? '255,240,210' : '255,255,255'
		stars.push(`radial-gradient(${size}px ${size}px at ${x}% ${y}%, rgba(${warm},${alpha}), transparent)`)
	}
	return stars.join(', ')
}
