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
		name: '宣纸暖棕',
		canvas: {
			backgroundColor: '#efe4d1',
			backgroundImage: [
				'radial-gradient(120% 80% at 50% -10%, rgba(255, 253, 246, 0.95) 0%, rgba(255, 253, 246, 0) 56%)',
				'radial-gradient(140% 90% at 50% 112%, rgba(146, 112, 70, 0.16) 0%, rgba(146, 112, 70, 0) 62%)',
				'repeating-linear-gradient(90deg, rgba(138, 109, 59, 0.035) 0px, rgba(138, 109, 59, 0.035) 1px, transparent 1px, transparent 6px)',
				'repeating-linear-gradient(0deg, rgba(138, 109, 59, 0.024) 0px, rgba(138, 109, 59, 0.024) 1px, transparent 1px, transparent 7px)',
				'radial-gradient(circle at 4px 4px, rgba(138, 109, 59, 0.05) 0, rgba(138, 109, 59, 0.05) 1px, transparent 1px)',
				'linear-gradient(180deg, #faf3e7 0%, #f0e3d0 55%, #e6d6bd 100%)',
			].join(', '),
			backgroundSize: '100% 100%, 100% 100%, 6px 6px, 7px 7px, 9px 9px, 100% 100%',
			backgroundPosition: '0 0, 0 0, 0 0, 0 0, 0 0, 0 0',
		},
		lineColor: '#96754d',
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
	{
		id: 'ink',
		name: '水墨青',
		canvas: {
			backgroundColor: '#e2e9ed',
			backgroundImage: [
				'radial-gradient(120% 80% at 50% -10%, rgba(255, 255, 255, 0.72) 0%, rgba(255, 255, 255, 0) 56%)',
				'radial-gradient(140% 90% at 50% 112%, rgba(74, 107, 124, 0.14) 0%, rgba(74, 107, 124, 0) 62%)',
				'repeating-linear-gradient(90deg, rgba(74, 107, 124, 0.032) 0px, rgba(74, 107, 124, 0.032) 1px, transparent 1px, transparent 6px)',
				'repeating-linear-gradient(0deg, rgba(74, 107, 124, 0.02) 0px, rgba(74, 107, 124, 0.02) 1px, transparent 1px, transparent 7px)',
				'linear-gradient(180deg, #edf2f5 0%, #dde7eb 55%, #cbd8de 100%)',
			].join(', '),
			backgroundSize: '100% 100%, 100% 100%, 6px 6px, 7px 7px, 100% 100%',
			backgroundPosition: '0 0, 0 0, 0 0, 0 0, 0 0',
		},
		lineColor: '#46697b',
	},
	{
		id: 'jade',
		name: '翡翠绿',
		canvas: {
			backgroundColor: '#dde8de',
			backgroundImage: [
				'radial-gradient(120% 80% at 50% -10%, rgba(255, 255, 255, 0.7) 0%, rgba(255, 255, 255, 0) 56%)',
				'radial-gradient(140% 90% at 50% 112%, rgba(90, 138, 106, 0.14) 0%, rgba(90, 138, 106, 0) 62%)',
				'repeating-linear-gradient(90deg, rgba(90, 138, 106, 0.03) 0px, rgba(90, 138, 106, 0.03) 1px, transparent 1px, transparent 6px)',
				'repeating-linear-gradient(0deg, rgba(90, 138, 106, 0.02) 0px, rgba(90, 138, 106, 0.02) 1px, transparent 1px, transparent 7px)',
				'linear-gradient(180deg, #eef4ee 0%, #dce8dd 55%, #c9d9ca 100%)',
			].join(', '),
			backgroundSize: '100% 100%, 100% 100%, 6px 6px, 7px 7px, 100% 100%',
			backgroundPosition: '0 0, 0 0, 0 0, 0 0, 0 0',
		},
		lineColor: '#5a8a6a',
	},
	{
		id: 'rose',
		name: '玫瑰金',
		canvas: {
			backgroundColor: '#f0dfe3',
			backgroundImage: [
				'radial-gradient(120% 80% at 50% -10%, rgba(255, 255, 255, 0.72) 0%, rgba(255, 255, 255, 0) 56%)',
				'radial-gradient(140% 90% at 50% 112%, rgba(176, 106, 130, 0.13) 0%, rgba(176, 106, 130, 0) 62%)',
				'repeating-linear-gradient(90deg, rgba(176, 106, 130, 0.03) 0px, rgba(176, 106, 130, 0.03) 1px, transparent 1px, transparent 6px)',
				'repeating-linear-gradient(0deg, rgba(176, 106, 130, 0.02) 0px, rgba(176, 106, 130, 0.02) 1px, transparent 1px, transparent 7px)',
				'linear-gradient(180deg, #f9eef0 0%, #eedade 55%, #e0c6cc 100%)',
			].join(', '),
			backgroundSize: '100% 100%, 100% 100%, 6px 6px, 7px 7px, 100% 100%',
			backgroundPosition: '0 0, 0 0, 0 0, 0 0, 0 0',
		},
		lineColor: '#a8687f',
	},
]

// ── 卡片样式预设 ────────────────────────────────────────────────────────
// 说明：族谱与组织关系树现在都通过 FamilyPlaque 渲染牌面（读 APP_CONFIG.familyPlaques 的 OSS 牌面图），
// 下面 texture/plateBase/crown 仅作为旧本地贴图方案的兜底数据保留，对应的 static/textures 已移到 archive/textures 不参与打包。

export const CARD_STYLE_PRESETS = [
	{
		id: 'wood',
		name: '木牌',
		card: {
			texture: '/static/textures/wood.jpg',
			plateBase: '/static/textures/plate_wood',
			crown: '/static/textures/crown_jade.png',
			namePlate: 'linear-gradient(180deg, rgba(24, 14, 8, 0.5) 0%, rgba(12, 7, 4, 0.6) 100%)',
			tint: 'linear-gradient(180deg, rgba(58, 34, 16, 0.16) 0%, rgba(30, 17, 8, 0.42) 100%)',
			male: {
				background: 'repeating-linear-gradient(92deg, rgba(58, 34, 18, 0.1) 0px, rgba(58, 34, 18, 0.1) 1px, transparent 1px, transparent 6px), repeating-linear-gradient(88deg, rgba(255, 224, 180, 0.05) 0px, rgba(255, 224, 180, 0.05) 2px, transparent 2px, transparent 13px), radial-gradient(120% 60% at 50% 0%, rgba(255, 226, 180, 0.26) 0%, rgba(255, 226, 180, 0) 62%), linear-gradient(180deg, #8a5a33 0%, #6d4526 55%, #58351c 100%)',
				border: '2px solid rgba(52, 30, 16, 0.6)',
				boxShadow: '0 6px 16px rgba(40, 24, 12, 0.28), inset 0 1px 0 rgba(255, 226, 180, 0.28), inset 0 -1px 0 rgba(30, 18, 8, 0.35)',
				color: '#3c2a14',
				titleColor: '#6e5628',
				avatarBorder: '2px solid rgba(92, 64, 32, 0.42)',
				avatarRatio: 0.578,
				avatarCenterY: 0.342,
			},
			female: {
				background: 'repeating-linear-gradient(92deg, rgba(60, 28, 20, 0.1) 0px, rgba(60, 28, 20, 0.1) 1px, transparent 1px, transparent 6px), repeating-linear-gradient(88deg, rgba(255, 214, 196, 0.05) 0px, rgba(255, 214, 196, 0.05) 2px, transparent 2px, transparent 13px), radial-gradient(120% 60% at 50% 0%, rgba(255, 214, 196, 0.24) 0%, rgba(255, 214, 196, 0) 62%), linear-gradient(180deg, #8f5744 0%, #74402f 55%, #5d3122 100%)',
				border: '2px solid rgba(58, 28, 20, 0.6)',
				boxShadow: '0 6px 16px rgba(48, 22, 16, 0.28), inset 0 1px 0 rgba(255, 214, 196, 0.26), inset 0 -1px 0 rgba(36, 16, 12, 0.35)',
				color: '#43291a',
				titleColor: '#7c5636',
				avatarBorder: '2px solid rgba(110, 70, 40, 0.42)',
				avatarRatio: 0.5,
				avatarCenterY: 0.349,
			},
			unknown: {
				background: 'repeating-linear-gradient(92deg, rgba(40, 32, 24, 0.1) 0px, rgba(40, 32, 24, 0.1) 1px, transparent 1px, transparent 6px), repeating-linear-gradient(88deg, rgba(255, 240, 214, 0.05) 0px, rgba(255, 240, 214, 0.05) 2px, transparent 2px, transparent 13px), radial-gradient(120% 60% at 50% 0%, rgba(255, 240, 214, 0.2) 0%, rgba(255, 240, 214, 0) 62%), linear-gradient(180deg, #7a6a58 0%, #5f5040 55%, #4a3d30 100%)',
				border: '2px solid rgba(40, 32, 24, 0.6)',
				boxShadow: '0 6px 16px rgba(36, 28, 20, 0.26), inset 0 1px 0 rgba(255, 240, 214, 0.22), inset 0 -1px 0 rgba(26, 20, 14, 0.32)',
				color: '#3f3424',
				titleColor: '#6b5b3c',
				avatarBorder: '2px solid rgba(96, 80, 52, 0.42)',
			},
		},
	},
	{
		id: 'paper',
		name: '宣纸本色',
		card: {
			male: {
				background: 'linear-gradient(180deg, #fffdf8 0%, #f3e8d5 100%)',
				border: '2px solid rgba(138, 109, 59, 0.26)',
				boxShadow: '0 6px 16px rgba(93, 64, 55, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.9)',
				color: '#3e2317',
				titleColor: '#8a6b45',
				avatarBorder: '2px solid rgba(255, 253, 248, 0.95)',
			},
			female: {
				background: 'linear-gradient(180deg, #fffaf6 0%, #f4e2da 100%)',
				border: '2px solid rgba(150, 96, 80, 0.24)',
				boxShadow: '0 6px 16px rgba(110, 60, 50, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.9)',
				color: '#4a2b26',
				titleColor: '#9a5a4e',
				avatarBorder: '2px solid rgba(255, 250, 246, 0.95)',
			},
			unknown: {
				background: 'linear-gradient(180deg, #fbfaf7 0%, #eee8de 100%)',
				border: '2px solid rgba(120, 110, 96, 0.24)',
				boxShadow: '0 6px 16px rgba(80, 70, 60, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.9)',
				color: '#3f3a33',
				titleColor: '#7a7062',
				avatarBorder: '2px solid rgba(255, 253, 249, 0.95)',
			},
		},
	},
	{
		id: 'classic',
		name: '青铜',
		card: {
			texture: '/static/textures/bronze.jpg',
			plateBase: '/static/textures/plate_bronze',
			crown: '/static/textures/crown_bronze.png',
			namePlate: 'linear-gradient(180deg, rgba(28, 22, 10, 0.46) 0%, rgba(14, 11, 5, 0.56) 100%)',
			tint: 'linear-gradient(180deg, rgba(80, 66, 30, 0.12) 0%, rgba(40, 32, 14, 0.38) 100%)',
			male: {
				background: 'repeating-linear-gradient(95deg, rgba(60, 45, 20, 0.08) 0px, rgba(60, 45, 20, 0.08) 1px, transparent 1px, transparent 7px), radial-gradient(120% 70% at 35% 0%, rgba(255, 235, 190, 0.2) 0%, rgba(255, 235, 190, 0) 55%), linear-gradient(160deg, #8a7a4a 0%, #6f5f36 50%, #57492a 100%)',
				border: '2px solid rgba(50, 40, 20, 0.55)',
				boxShadow: '0 6px 16px rgba(40, 32, 16, 0.3), inset 0 1px 0 rgba(255, 240, 200, 0.26), inset 0 -1px 0 rgba(30, 24, 12, 0.3)',
				color: '#f6efdc',
				titleColor: '#e0cfa0',
				avatarBorder: '2px solid rgba(255, 240, 200, 0.46)',
			},
			female: {
				background: 'repeating-linear-gradient(95deg, rgba(58, 34, 24, 0.08) 0px, rgba(58, 34, 24, 0.08) 1px, transparent 1px, transparent 7px), radial-gradient(120% 70% at 35% 0%, rgba(255, 226, 200, 0.2) 0%, rgba(255, 226, 200, 0) 55%), linear-gradient(160deg, #8a6a52 0%, #6e4f3a 50%, #553a29 100%)',
				border: '2px solid rgba(52, 30, 20, 0.55)',
				boxShadow: '0 6px 16px rgba(44, 26, 18, 0.28), inset 0 1px 0 rgba(255, 226, 200, 0.24), inset 0 -1px 0 rgba(32, 18, 12, 0.3)',
				color: '#f7ecdf',
				titleColor: '#e5c9ac',
				avatarBorder: '2px solid rgba(255, 226, 200, 0.46)',
			},
			unknown: {
				background: 'repeating-linear-gradient(95deg, rgba(40, 36, 28, 0.08) 0px, rgba(40, 36, 28, 0.08) 1px, transparent 1px, transparent 7px), radial-gradient(120% 70% at 35% 0%, rgba(246, 240, 226, 0.18) 0%, rgba(246, 240, 226, 0) 55%), linear-gradient(160deg, #7b7466 0%, #5f594d 50%, #49443a 100%)',
				border: '2px solid rgba(36, 32, 24, 0.55)',
				boxShadow: '0 6px 16px rgba(34, 30, 24, 0.26), inset 0 1px 0 rgba(246, 240, 226, 0.22), inset 0 -1px 0 rgba(24, 20, 16, 0.3)',
				color: '#f4f0e6',
				titleColor: '#ddd5c4',
				avatarBorder: '2px solid rgba(246, 240, 226, 0.42)',
			},
		},
	},
	{
		id: 'ink',
		name: '墨玉',
		card: {
			texture: '/static/textures/inkstone.jpg',
			plateBase: '/static/textures/plate_ink',
			crown: '/static/textures/crown_inkstone.png',
			namePlate: 'linear-gradient(180deg, rgba(8, 10, 14, 0.52) 0%, rgba(4, 6, 8, 0.62) 100%)',
			tint: 'linear-gradient(180deg, rgba(16, 20, 26, 0.28) 0%, rgba(8, 10, 14, 0.55) 100%)',
			male: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.16) 0%, rgba(255, 255, 255, 0) 50%), radial-gradient(90% 70% at 80% 100%, rgba(90, 130, 150, 0.16) 0%, rgba(90, 130, 150, 0) 62%), linear-gradient(160deg, #414750 0%, #2c323a 50%, #1f242b 100%)',
				border: '2px solid rgba(150, 170, 180, 0.32)',
				boxShadow: '0 6px 16px rgba(10, 14, 18, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.16)',
				color: '#eef3f6',
				titleColor: '#c9d6de',
				avatarBorder: '2px solid rgba(200, 216, 226, 0.35)',
			},
			female: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.14) 0%, rgba(255, 255, 255, 0) 50%), radial-gradient(90% 70% at 80% 100%, rgba(150, 110, 140, 0.16) 0%, rgba(150, 110, 140, 0) 62%), linear-gradient(160deg, #4a3b47 0%, #33262f 50%, #241a21 100%)',
				border: '2px solid rgba(190, 160, 180, 0.3)',
				boxShadow: '0 6px 16px rgba(16, 10, 16, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.14)',
				color: '#f7eff4',
				titleColor: '#e3cede',
				avatarBorder: '2px solid rgba(220, 196, 214, 0.34)',
			},
			unknown: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.14) 0%, rgba(255, 255, 255, 0) 50%), linear-gradient(160deg, #4d5054 0%, #373a3e 50%, #26292c 100%)',
				border: '2px solid rgba(170, 176, 182, 0.3)',
				boxShadow: '0 6px 16px rgba(14, 16, 18, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.14)',
				color: '#eef0f2',
				titleColor: '#d2d6da',
				avatarBorder: '2px solid rgba(200, 206, 212, 0.34)',
			},
		},
	},
	{
		id: 'jade',
		name: '玉简',
		card: {
			texture: '/static/textures/jade.jpg',
			plateBase: '/static/textures/plate_jade',
			crown: '/static/textures/crown_jade.png',
			namePlate: 'linear-gradient(180deg, rgba(255, 255, 255, 0.34) 0%, rgba(255, 255, 255, 0.14) 100%)',
			tint: 'linear-gradient(180deg, rgba(255, 255, 255, 0.06) 0%, rgba(46, 96, 76, 0.2) 100%)',
			male: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.55) 0%, rgba(255, 255, 255, 0) 55%), radial-gradient(90% 70% at 80% 100%, rgba(46, 104, 82, 0.24) 0%, rgba(46, 104, 82, 0) 62%), linear-gradient(160deg, #d6e8d8 0%, #b0cdba 48%, #8db39b 100%)',
				border: '2px solid rgba(255, 255, 255, 0.55)',
				boxShadow: '0 6px 16px rgba(40, 72, 56, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.65), inset 0 -1px 0 rgba(60, 100, 80, 0.18)',
				color: '#22402f',
				titleColor: '#3c5f4a',
				avatarBorder: '2px solid rgba(255, 255, 255, 0.6)',
				avatarRatio: 0.487,
				avatarCenterY: 0.369,
			},
			female: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.5) 0%, rgba(255, 255, 255, 0) 55%), radial-gradient(90% 70% at 80% 100%, rgba(160, 100, 130, 0.2) 0%, rgba(160, 100, 130, 0) 62%), linear-gradient(160deg, #f0dfe4 0%, #dcc0cb 48%, #c2a0b0 100%)',
				border: '2px solid rgba(255, 255, 255, 0.55)',
				boxShadow: '0 6px 16px rgba(90, 50, 70, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.6)',
				color: '#4a2b3a',
				titleColor: '#6b4356',
				avatarBorder: '2px solid rgba(255, 255, 255, 0.6)',
				avatarRatio: 0.511,
				avatarCenterY: 0.3275,
			},
			unknown: {
				background: 'radial-gradient(120% 80% at 35% 0%, rgba(255, 255, 255, 0.55) 0%, rgba(255, 255, 255, 0) 55%), linear-gradient(160deg, #eceae4 0%, #d5d2c9 48%, #bcb8ad 100%)',
				border: '2px solid rgba(255, 255, 255, 0.5)',
				boxShadow: '0 6px 16px rgba(70, 68, 60, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.55)',
				color: '#3f3a33',
				titleColor: '#5f5a50',
				avatarBorder: '2px solid rgba(255, 255, 255, 0.6)',
			},
		},
	},
	{
		id: 'rose',
		name: '竹简',
		card: {
			texture: '/static/textures/bamboo.jpg',
			plateBase: '/static/textures/plate_bamboo',
			crown: '/static/textures/crown_bamboo.png',
			namePlate: 'linear-gradient(180deg, rgba(255, 248, 220, 0.26) 0%, rgba(255, 248, 220, 0.1) 100%)',
			tint: 'linear-gradient(180deg, rgba(120, 96, 50, 0.1) 0%, rgba(80, 60, 28, 0.3) 100%)',
			male: {
				background: 'repeating-linear-gradient(90deg, rgba(96, 74, 30, 0.12) 0px, rgba(96, 74, 30, 0.12) 2px, transparent 2px, transparent 18px), repeating-linear-gradient(90deg, rgba(255, 244, 200, 0.08) 0px, rgba(255, 244, 200, 0.08) 1px, transparent 1px, transparent 9px), linear-gradient(180deg, #dcc88e 0%, #cbb273 55%, #b79a5b 100%)',
				border: '2px solid rgba(120, 94, 44, 0.45)',
				boxShadow: '0 6px 16px rgba(96, 74, 36, 0.22), inset 0 1px 0 rgba(255, 248, 214, 0.6)',
				color: '#3d3218',
				titleColor: '#6b5628',
				avatarBorder: '2px solid rgba(255, 248, 214, 0.6)',
			},
			female: {
				background: 'repeating-linear-gradient(90deg, rgba(120, 60, 40, 0.12) 0px, rgba(120, 60, 40, 0.12) 2px, transparent 2px, transparent 18px), linear-gradient(180deg, #d9b98f 0%, #c49b6d 55%, #ad8153 100%)',
				border: '2px solid rgba(110, 70, 40, 0.45)',
				boxShadow: '0 6px 16px rgba(96, 62, 36, 0.2), inset 0 1px 0 rgba(255, 240, 210, 0.55)',
				color: '#432c18',
				titleColor: '#75532e',
				avatarBorder: '2px solid rgba(255, 240, 210, 0.58)',
			},
			unknown: {
				background: 'repeating-linear-gradient(90deg, rgba(90, 84, 60, 0.1) 0px, rgba(90, 84, 60, 0.1) 2px, transparent 2px, transparent 18px), linear-gradient(180deg, #cfc9b4 0%, #bbb49c 55%, #a39b84 100%)',
				border: '2px solid rgba(90, 84, 60, 0.4)',
				boxShadow: '0 6px 16px rgba(72, 68, 52, 0.2), inset 0 1px 0 rgba(250, 246, 230, 0.55)',
				color: '#3b382c',
				titleColor: '#625c48',
				avatarBorder: '2px solid rgba(250, 246, 230, 0.56)',
			},
		},
	},
]

// ── 默认样式 ──────────────────────────────────────────────────────────

export const DEFAULT_CANVAS_STYLE_ID = 'classic'
export const DEFAULT_CARD_STYLE_ID = 'wood'
