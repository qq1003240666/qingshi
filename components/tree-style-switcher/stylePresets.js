/**
 * 画布样式预设 & 卡片样式预设
 *
 * 星空背景方案（SVG → image 标签）：
 * - SVG 固定宽度 1000px，高度按画布宽高比计算
 * - 固定 200 颗星星，固定 6 个星云
 * - 星星大小随机 3~10px（SVG坐标系内）
 * - >5px：8芒星（宝剑形）+ 径向渐变光晕（光晕不超过星星大小）
 * - ≤5px：4芒星（十字形，中间宽两端细）
 * - 星云：径向渐变圆（边缘平滑模糊），多种明显颜色
 * - 生成 base64 data URI，通过 <image> 标签显示（避免CSS背景图长度限制）
 * - image 作为画布容器子元素，跟随画布自然拖动/缩放
 * - 无CSS动画，保证流畅
 */

export const STARRY_STYLE_ID = 'starry'

// ── 种子随机 ──────────────────────────────────────────────────────────
function mulberry32(seed) {
	let t = seed
	return function() {
		t = (t + 0x6D2B79F5) | 0
		let r = Math.imul(t ^ (t >>> 15), 1 | t)
		r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r
		return ((r ^ (r >>> 14)) >>> 0) / 4294967296
	}
}

// ── UTF-8 → Base64（不依赖 btoa，兼容小程序）──────────────────────────
function toBase64(str) {
	const C = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
	const bytes = []
	for (let i = 0; i < str.length; i++) {
		let c = str.charCodeAt(i)
		if (c < 0x80) { bytes.push(c) }
		else if (c < 0x800) { bytes.push(0xC0 | (c >> 6), 0x80 | (c & 0x3F)) }
		else if (c < 0xD800 || c >= 0xE000) { bytes.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 0x3F), 0x80 | (c & 0x3F)) }
		else { i++; const c2 = str.charCodeAt(i); c = 0x10000 + (((c & 0x3FF) << 10) | (c2 & 0x3FF)); bytes.push(0xF0 | (c >> 18), 0x80 | ((c >> 12) & 0x3F), 0x80 | ((c >> 6) & 0x3F), 0x80 | (c & 0x3F)) }
	}
	let out = '', i = 0
	while (i < bytes.length) {
		const b1 = bytes[i++], b2 = i < bytes.length ? bytes[i++] : 0, b3 = i < bytes.length ? bytes[i++] : 0
		out += C[b1 >> 2] + C[((b1 & 0x3) << 4) | (b2 >> 4)] + C[((b2 & 0xF) << 2) | (b3 >> 6)] + C[b3 & 0x3F]
	}
	const pad = bytes.length % 3
	if (pad === 1) out = out.slice(0, -2) + '=='
	else if (pad === 2) out = out.slice(0, -1) + '='
	return out
}

/**
 * 生成星空背景图的 data URI（供 <image> 标签 src 使用）
 * @param {number} cw 画布宽度
 * @param {number} ch 画布高度
 * @returns {string} data:image/svg+xml;base64,...
 */
export function generateStarryBgImage(cw, ch) {
	const canvasW = Number(cw) || 4400
	const canvasH = Number(ch) || 5200

	// SVG 固定宽度 1000px，高度按画布比例
	const W = 1000
	const H = Math.round(W * (canvasH / canvasW))

	const seed = (Date.now() & 0x7FFFFFFF)
	const rand = mulberry32(seed)

	// 星星颜色（冷白、暖白、淡蓝、淡金）
	const tints = ['#c8e1ff','#e1eeff','#ffffff','#fffaf0','#ffeec8','#ffd7a0','#a0c4ff','#bdb2ff','#f0e6ff','#ffe0c0']
	const TOTAL = 200
	const MIN_R = 3   // 原8~30缩小到1/3
	const MAX_R = 10
	const THRESHOLD = 5  // >5: 8芒星+光晕; ≤5: 4芒星

	// 星云配色（紫、蓝、品红等，提高亮度与透明度保证可见）
	const nebulae = [
		{ color: '#7a5ab0', opacity: 0.35 },
		{ color: '#3a6ab0', opacity: 0.30 },
		{ color: '#b05a8a', opacity: 0.28 },
		{ color: '#4a7ab0', opacity: 0.26 },
		{ color: '#6a5ab0', opacity: 0.26 },
		{ color: '#b06a5a', opacity: 0.22 },
	]

	let s = ''
	s += '<svg xmlns=\'http://www.w3.org/2000/svg\' width=\'' + W + '\' height=\'' + H + '\' viewBox=\'0 0 ' + W + ' ' + H + '\'>'
	s += '<defs>'
	// 星星光晕渐变（每种颜色一个，供大星复用）
	for (let i = 0; i < tints.length; i++) {
		s += '<radialGradient id=\'glow' + i + '\'>'
		s += '<stop offset=\'0%\' stop-color=\'' + tints[i] + '\' stop-opacity=\'0.32\'/>'
		s += '<stop offset=\'50%\' stop-color=\'' + tints[i] + '\' stop-opacity=\'0.12\'/>'
		s += '<stop offset=\'100%\' stop-color=\'' + tints[i] + '\' stop-opacity=\'0\'/>'
		s += '</radialGradient>'
	}
	// 星云渐变（中心到边缘透明度平滑递减 → 边缘模糊）
	for (let i = 0; i < nebulae.length; i++) {
		const o = nebulae[i].opacity
		s += '<radialGradient id=\'neb' + i + '\'>'
		s += '<stop offset=\'0%\' stop-color=\'' + nebulae[i].color + '\' stop-opacity=\'' + o.toFixed(2) + '\'/>'
		s += '<stop offset=\'40%\' stop-color=\'' + nebulae[i].color + '\' stop-opacity=\'' + (o * 0.6).toFixed(2) + '\'/>'
		s += '<stop offset=\'75%\' stop-color=\'' + nebulae[i].color + '\' stop-opacity=\'' + (o * 0.25).toFixed(2) + '\'/>'
		s += '<stop offset=\'100%\' stop-color=\'' + nebulae[i].color + '\' stop-opacity=\'0\'/>'
		s += '</radialGradient>'
	}
	s += '</defs>'
	s += '<rect width=\'100%\' height=\'100%\' fill=\'#050810\'/>'

	// 6 个星云（径向渐变圆，边缘自然模糊）
	for (let i = 0; i < nebulae.length; i++) {
		const nx = Math.round(rand() * W)
		const ny = Math.round(rand() * H)
		const nr = Math.round(W * (0.15 + rand() * 0.25))
		s += '<circle cx=\'' + nx + '\' cy=\'' + ny + '\' r=\'' + nr + '\' fill=\'url(#neb' + i + ')\'/>'
	}

	// 4芒星 points（十字形，中间宽两端细）
	// 8个点：4个尖角(0°,90°,180°,270°) + 4个内凹点(45°,135°,225°,315°)
	function p4(cx, cy, lr, iw) {
		const pts = []
		for (let i = 0; i < 8; i++) {
			const d = i >> 1
			let angle, radius
			if ((i & 1) === 0) {
				angle = d * Math.PI / 2         // 0°, 90°, 180°, 270°
				radius = lr
			} else {
				angle = d * Math.PI / 2 + Math.PI / 4  // 45°, 135°, 225°, 315°
				radius = iw
			}
			const px = Math.round(cx + Math.cos(angle) * radius)
			const py = Math.round(cy + Math.sin(angle) * radius)
			pts.push(px + ',' + py)
		}
		return pts.join(' ')
	}

	// 8芒星 points（宝剑形，横竖长芒、对角短芒、中间宽两端细）
	// 16个点：8个尖角 + 8个内凹点
	function p8(cx, cy, lr, sr, iw) {
		const pts = []
		for (let i = 0; i < 16; i++) {
			const d = i >> 1
			let angle, radius
			if ((i & 1) === 0) {
				angle = d * Math.PI / 4
				radius = (d & 1) === 0 ? lr : sr  // 横竖长芒，对角短芒
			} else {
				angle = d * Math.PI / 4 + Math.PI / 8
				radius = iw
			}
			const px = Math.round(cx + Math.cos(angle) * radius)
			const py = Math.round(cy + Math.sin(angle) * radius)
			pts.push(px + ',' + py)
		}
		return pts.join(' ')
	}

	// 生成星星
	for (let i = 0; i < TOTAL; i++) {
		const rLen = MIN_R + rand() * (MAX_R - MIN_R)
		const x = Math.round(rand() * W)
		const y = Math.round(rand() * H)
		const ti = Math.floor(rand() * tints.length)
		const col = tints[ti]
		const brightness = 0.35 + (rLen / MAX_R) * 0.45 + rand() * 0.2
		const op = Math.min(1, brightness).toFixed(2)
		const isBig = rLen > THRESHOLD

		if (isBig) {
			// ── 大星：8芒星 + 径向渐变光晕（光晕半径为星芒的85%，不超过星星大小） ──
			s += '<circle cx=\'' + x + '\' cy=\'' + y + '\' r=\'' + Math.round(rLen * 0.85) + '\' fill=\'url(#glow' + ti + ')\'/>'

			// 8芒星主体
			const dLen = Math.max(2, Math.round(rLen * (0.35 + rand() * 0.15)))
			const iw = Math.max(1, parseFloat((rLen * 0.16).toFixed(1)))
			s += '<polygon points=\'' + p8(x, y, Math.round(rLen), dLen, iw) + '\' fill=\'' + col + '\' opacity=\'' + op + '\'/>'
		} else {
			// ── 小星：4芒星 ──
			const iw = Math.max(1, parseFloat((rLen * 0.18).toFixed(1)))
			s += '<polygon points=\'' + p4(x, y, Math.round(rLen), iw) + '\' fill=\'' + col + '\' opacity=\'' + op + '\'/>'
		}

		// 中心亮核（所有星星）
		const cr = Math.max(1, Math.round(rLen * 0.22))
		const cop = Math.min(1, brightness + 0.25).toFixed(2)
		s += '<circle cx=\'' + x + '\' cy=\'' + y + '\' r=\'' + cr + '\' fill=\'#ffffff\' opacity=\'' + cop + '\'/>'
	}

	s += '</svg>'

	const b64 = toBase64(s)
	return 'data:image/svg+xml;base64,' + b64
}

// ── 画布样式预设 ────────────────────────────────────────────────────────

export const CANVAS_STYLE_PRESETS = [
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
	{
		id: 'starry',
		name: '星空',
		canvas: {
			// 星空模式：仅设置深空底色，星星/星云通过 <image> 子元素渲染
			backgroundColor: '#050810',
		},
		lineColor: '#8a9bb5',
	},
]

// ── 卡片样式预设 ────────────────────────────────────────────────────────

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

// ── 默认样式 ──────────────────────────────────────────────────────────

export const DEFAULT_CANVAS_STYLE_ID = 'classic'
export const DEFAULT_CARD_STYLE_ID = 'classic'
