<script>
	import { APP_CONFIG } from '@/config/app'
	import { clearAuthStorage, refreshToken, getRefreshToken } from '@/utils/request'

	function safeGetStorage(key) {
		try {
			return uni.getStorageSync(key) || ''
		} catch (error) {
			return ''
		}
	}

	function safeSetStorage(key, value) {
		try {
			uni.setStorageSync(key, value)
		} catch (error) {}
	}

	// 解码 JWT payload，返回解析后的对象（解析失败返回 null）
	function decodeJwtPayload(token) {
		try {
			const parts = String(token || '').split('.')
			if (parts.length !== 3) {
				return null
			}
			const base64Url = parts[1]
			const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
			const jsonStr = decodeURIComponent(
				atob(base64)
					.split('')
					.map(c => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
					.join('')
			)
			return JSON.parse(jsonStr || '{}')
		} catch (error) {
			return null
		}
	}

	// 检测 accessToken 是否存在且未过期
	function isAccessTokenValid() {
		const accessToken = String(safeGetStorage(APP_CONFIG.storageKeys.accessToken) || '').trim()
		if (!accessToken) {
			return false
		}
		const payload = decodeJwtPayload(accessToken)
		if (!payload || typeof payload.exp !== 'number') {
			// 无法解析 exp，认为有效（交给后端 401 处理）
			return true
		}
		const nowSeconds = Math.floor(Date.now() / 1000)
		return payload.exp > nowSeconds
	}

	// 预载体验用户的鉴权信息（未登录时默认使用体验账号）
	function preloadExperienceAuth() {
		const storageKeys = APP_CONFIG.storageKeys || {}
		const experienceUser = APP_CONFIG.experienceUser || {}
		const currentAccessToken = String(safeGetStorage(storageKeys.accessToken) || '').trim()
		const currentUid = String(safeGetStorage(storageKeys.myUid) || '').trim()

		if (currentAccessToken && currentUid) {
			return
		}

		if (!currentAccessToken && experienceUser.accessToken) {
			safeSetStorage(storageKeys.accessToken, experienceUser.accessToken)
		}
		if (!currentUid && experienceUser.uid) {
			safeSetStorage(storageKeys.myUid, experienceUser.uid)
		}
	}

	// 检查登录态：无 token 或已过期则尝试刷新，刷新失败再跳转登录页
	async function checkAuthAndRedirect() {
		if (isAccessTokenValid()) {
			return
		}
		// 已在登录页则不重复跳转，避免循环
		const pages = getCurrentPages()
		const currentPage = pages[pages.length - 1]
		const currentRoute = currentPage ? String(currentPage.route || '') : ''
		const loginRoute = APP_CONFIG.loginPagePath.replace(/^\//, '')
		if (currentRoute === loginRoute) {
			return
		}
		// access_token 过期，但 refresh_token 还在，先尝试刷新
		const rt = String(getRefreshToken?.() || safeGetStorage(APP_CONFIG.storageKeys.refreshToken) || '').trim()
		if (rt) {
			try {
				const refreshResult = await refreshToken()
				if (refreshResult.code === 200) {
					return // 刷新成功，不跳转
				}
			} catch (e) {
				// 刷新失败，继续走登录跳转
			}
		}
		// 无 refresh_token 或刷新失败，清理后跳转登录页
		clearAuthStorage()
		uni.reLaunch({
			url: `${APP_CONFIG.loginPagePath}?message=${encodeURIComponent('登录已过期，请重新登录')}`
		})
	}

	// 扫码分享 AI 分身：暂存 avatar_id，由发现页 onShow 消费并打开聊天弹窗
	const PENDING_AVATAR_SHARE_KEY = 'pending_ai_avatar_share_id'
	function captureAvatarShareScene(options) {
		const rawScene = String(options?.query?.scene || options?.scene || '').trim()
		if (!rawScene) return
		let scene = rawScene
		try {
			scene = decodeURIComponent(rawScene)
		} catch (error) {}
		if (!scene.startsWith('a_')) return
		const avatarId = scene.slice(2).trim()
		if (avatarId) {
			safeSetStorage(PENDING_AVATAR_SHARE_KEY, avatarId)
		}
	}

	export default {
		onLaunch: function(options) {
			preloadExperienceAuth()
			captureAvatarShareScene(options)
			checkAuthAndRedirect()
		},
		onShow: function(options) {
			preloadExperienceAuth()
			captureAvatarShareScene(options)
			checkAuthAndRedirect()
		},
		onHide: function() {
		}
	}
</script>

<style>
	/* Vusui-CSS 已裁剪为仅保留项目实际使用的 32 个工具类（原 2671 个），完整版见 git 历史 */
	@import '@/common/vusui-uni.css';
	/* 图标字体全局引入已移除：全站未使用任何 vusuiIcon/vi-* 字体图标，画布图标改用 common/canvasControlIcons.js 的 SVG，主包减约 176KB */

	/*每个页面公共css */

	/* 青史主题色系 - 覆盖 Vusui-CSS 棕色为家谱暖棕 */
	page {
		/* CSS 变量（供 scoped style 中 var(--vus-*) 使用） */
		--vus-primary: #8a6d3b;
		--vus-primary-dark: #6f5647;
		--vus-primary-light: #b8965a;
		--vus-accent: #8a4b2a;
		--vus-text-title: #3e2317;
		--vus-text-body: #4b2f1d;
		--vus-text-secondary: #7d6a58;
		--vus-text-muted: #7f6c55;
		--vus-text-placeholder: #8a7560;
		--vus-text-light: #b8a48e;
		--vus-text-inverse: #fffaf3;
		--vus-bg-page: #fdf8f0;
		--vus-bg-card: #fffaf4;
		--vus-bg-panel: #f8f0e5;
		--vus-bg-deep: #f2e8d9;
		--vus-bg-hover: #f7efe7;
		--vus-border-light: rgba(138, 109, 59, 0.06);
		--vus-border-base: rgba(138, 109, 59, 0.12);
		--vus-border-active: rgba(138, 109, 59, 0.28);
		--vus-shadow-sm: inset 0 1rpx 0 rgba(255, 255, 255, 0.88), 0 2rpx 6rpx rgba(93, 64, 55, 0.05), 0 8rpx 20rpx -8rpx rgba(93, 64, 55, 0.14);
		--vus-shadow-base: inset 0 1rpx 0 rgba(255, 255, 255, 0.9), 0 2rpx 4rpx rgba(93, 64, 55, 0.06), 0 16rpx 40rpx -12rpx rgba(93, 64, 55, 0.18);
		--vus-shadow-lg: inset 0 1rpx 0 rgba(255, 255, 255, 0.9), 0 4rpx 8rpx rgba(93, 64, 55, 0.08), 0 32rpx 64rpx -16rpx rgba(93, 64, 55, 0.26);
		--vus-shadow-btn: 0 12rpx 28rpx rgba(111, 86, 71, 0.2);
		/* 卡片材质：浅色暖纸表面与描边 */
		--vus-surface-card: rgba(255, 251, 244, 0.96);
		--vus-hairline: rgba(138, 109, 59, 0.12);
		--vus-gradient-primary: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		--vus-gradient-light: linear-gradient(135deg, #b8965a 0%, #8a6d3b 100%);
		--vus-gradient-page: linear-gradient(180deg, #fdf8f0 0%, #f8f0e5 40%, #f2e8d9 100%);
		--vus-gradient-accent: linear-gradient(135deg, #8a4b2a 0%, #6f5647 100%);
		--vus-gradient-gold: linear-gradient(90deg, #d79a42 0%, #b66234 45%, #8a4b2a 100%);
		--vus-radius-sm: 16rpx;
		--vus-radius-base: 24rpx;
		--vus-radius-lg: 32rpx;
		--vus-radius-round: 999rpx;
		--vus-space-xs: 8rpx;
		--vus-space-sm: 16rpx;
		--vus-space-base: 24rpx;
		--vus-space-lg: 32rpx;
		--vus-space-xl: 48rpx;
		/* 标题衬线字体：为界面增加"史书/宣纸"的文化质感 */
		--vus-font-serif: 'Songti SC', 'Source Han Serif SC', 'Noto Serif SC', 'SimSun', serif;

		--qs-bg: #f3efe5;
		--qs-panel: #fffaf2;
		--qs-ink: #1f1a17;
		--qs-subtle: #6f6255;
		--qs-line: #d8ccb9;
		--qs-brand: var(--vus-accent);
		--qs-action: linear-gradient(135deg, #9b5733, #783919);
		--qs-success: #42674b;
		--qs-danger: #a2392c;
		--qs-tint: #f5ebdd;
		--qs-field: #fcf7ef;
		--qs-stroke: 1px solid #e7d8c4;
		--qs-round: 24rpx;
		--qs-field-round: 16rpx;
		--qs-pop-shadow: 0 12px 36px rgba(63, 38, 19, .16);
		--qs-brand-deep: #5f2e18;
		--qs-accent: #d9a441;
		background:
			radial-gradient(120% 70% at 50% -10%, #fffdf8 0%, rgba(255, 253, 248, 0) 58%),
			radial-gradient(140% 90% at 50% 112%, rgba(196, 168, 124, 0.26) 0%, rgba(233, 220, 199, 0) 62%),
			linear-gradient(180deg, #fbf6ea 0%, #efe5d4 52%, #e8dac4 100%);
		color: var(--qs-ink);
		font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif;
		font-variant-numeric: tabular-nums;
	}

	/* 覆盖 Vusui-CSS 棕色 → 家谱暖棕色系 */
	.vus-color--brown { color: #3e2317 !important; }       /* 标题深棕 */
	.vus-color--brown2 { color: #8a6d3b !important; }     /* 主色暖棕 */
	.vus-color--brown3 { color: var(--vus-text-muted) !important; }     /* 辅助浅棕 */
	.vus-bg--brown { background: #8a6d3b !important; }    /* 主色背景 */
	.vus-bg--brown2 { background: #6f5647 !important; }    /* 深棕背景 */
	.vus-bg--brown3 { background: rgba(138, 109, 59, 0.12) !important; } /* 浅棕背景 */
	.vus-border-brown { border-color: #8a6d3b !important; }
	.vus-border-brown2 { border-color: #6f5647 !important; }

	/* Vusui-CSS 补充：家谱主题独有工具类（库中不提供） */

	/* 文字大小 */
	.vus-text-xs { font-size: 22rpx; }
	.vus-text-sm { font-size: 25rpx; }
	.vus-text-base { font-size: 28rpx; }
	.vus-text-lg { font-size: 32rpx; }
	.vus-text-xl { font-size: 36rpx; }
	.vus-text-2xl { font-size: 42rpx; }
	.vus-font-bold { font-weight: 700; }
	.vus-font-semibold { font-weight: 600; }
	.vus-font-normal { font-weight: 400; }

	/* Flex 补充（Vusui-CSS 用 vus-box 体系，这里提供简写） */
	/* 覆盖库定义：vus-flex 库中原为 flex-grow:1（子元素），此处改为 display:flex（容器），符合通用预期 */
	.vus-flex { display: flex; }
	.vus-flex-center { display: flex; align-items: center; justify-content: center; }
	.vus-flex-col { display: flex; flex-direction: column; }
	.vus-flex-between { display: flex; align-items: center; justify-content: space-between; }
	.vus-flex-around { display: flex; align-items: center; justify-content: space-around; }
	.vus-flex-wrap { flex-wrap: wrap; }
	/* 覆盖库定义：vus-flex-1 库中原为 flex:0 0 100%（占满整行），此处改为 flex:1（占满剩余空间），符合通用预期 */
	.vus-flex-1 { flex: 1 1 0%; max-width: 100%; min-width: 0; }
	.vus-justify-end { justify-content: flex-end; }
	.vus-justify-center { justify-content: center; }
	.vus-gap-xs { gap: 8rpx; }
	.vus-gap-sm { gap: 16rpx; }
	.vus-gap-base { gap: 24rpx; }
	.vus-gap-lg { gap: 32rpx; }

	/* 宽度/溢出/文本 */
	.vus-w-full { width: 100%; }
	.vus-overflow-hidden { overflow: hidden; }
	.vus-ellipsis { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

	/* 圆角语义化别名（Vusui-CSS 原生为 vus-radius-N，N*2rpx） */
	.vus-radius-sm { border-radius: 16rpx; }
	.vus-radius-base { border-radius: 24rpx; }
	.vus-radius-lg { border-radius: 32rpx; }
	.vus-radius-round { border-radius: 999rpx; }

	/* 单方向 padding（Vusui-CSS 仅提供 vus-pa-*） */
	.vus-px-8 { padding-left: 8rpx; padding-right: 8rpx; }
	.vus-px-12 { padding-left: 12rpx; padding-right: 12rpx; }
	.vus-px-16 { padding-left: 16rpx; padding-right: 16rpx; }
	.vus-px-20 { padding-left: 20rpx; padding-right: 20rpx; }
	.vus-px-24 { padding-left: 24rpx; padding-right: 24rpx; }
	.vus-py-8 { padding-top: 8rpx; padding-bottom: 8rpx; }
	.vus-py-12 { padding-top: 12rpx; padding-bottom: 12rpx; }
	.vus-py-16 { padding-top: 16rpx; padding-bottom: 16rpx; }
	.vus-py-18 { padding-top: 18rpx; padding-bottom: 18rpx; }
	.vus-py-24 { padding-top: 24rpx; padding-bottom: 24rpx; }

	/* 阴影 */
	.vus-shadow-sm { box-shadow: 0 4rpx 16rpx rgba(103, 65, 35, 0.04); }
	.vus-shadow-base { box-shadow: 0 8rpx 32rpx rgba(103, 65, 35, 0.06); }
	.vus-shadow-lg { box-shadow: 0 12rpx 40rpx rgba(103, 65, 35, 0.08); }
	.vus-shadow-btn { box-shadow: 0 12rpx 28rpx rgba(111, 86, 71, 0.2); }

	/* 卡片面板 */
	.vus-card {
		background: rgba(255, 255, 255, 0.84);
		border-radius: 32rpx;
		border: 2rpx solid rgba(138, 109, 59, 0.12);
		box-shadow: 0 8rpx 32rpx rgba(103, 65, 35, 0.06);
	}
	.vus-panel {
		background: rgba(255, 255, 255, 0.72);
		border-radius: 32rpx;
		border: 2rpx solid rgba(138, 109, 59, 0.06);
		box-shadow: 0 4rpx 16rpx rgba(103, 65, 35, 0.04);
	}

	/* 按钮 */
	.vus-btn {
		height: 96rpx;
		line-height: 96rpx;
		border-radius: 999rpx;
		font-size: 30rpx;
		font-weight: 600;
		border: none;
		padding: 0;
		text-align: center;
	}
	.vus-btn-primary {
		background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
		color: #fffaf3;
		box-shadow: 0 12rpx 28rpx rgba(111, 86, 71, 0.2);
	}
	.vus-btn-accent {
		background: linear-gradient(135deg, #8a4b2a 0%, #6f5647 100%);
		color: #fffaf3;
	}
	.vus-btn-light {
		background: rgba(255, 255, 255, 0.88);
		color: #6f5647;
		border: 2rpx solid rgba(138, 109, 59, 0.12);
	}
	.vus-btn-ghost {
		background: transparent;
		color: #8a6d3b;
		border: 2rpx solid rgba(138, 109, 59, 0.28);
	}
	.vus-btn:active { opacity: 0.85; }

	/* 输入框 */
	.vus-input {
		background: rgba(253, 248, 240, 0.9);
		border-radius: 24rpx;
		border: 2rpx solid rgba(138, 109, 59, 0.12);
		height: 100rpx;
		font-size: 30rpx;
		color: #4b2f1d;
	}

	/* 渐变 */
	.vus-gradient-primary { background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); }
	.vus-gradient-light { background: linear-gradient(135deg, #b8965a 0%, #8a6d3b 100%); }
	.vus-gradient-page { background: linear-gradient(180deg, #fdf8f0 0%, #f8f0e5 40%, #f2e8d9 100%); }
	.vus-gradient-accent { background: linear-gradient(135deg, #8a4b2a 0%, #6f5647 100%); }
	.vus-gradient-gold { background: linear-gradient(90deg, #d79a42 0%, #b66234 45%, #8a4b2a 100%); }

	/* 页面容器 */
	.vus-page {
		min-height: 100vh;
		box-sizing: border-box;
		background: linear-gradient(180deg, #fdf8f0 0%, #f8f0e5 40%, #f2e8d9 100%);
	}

	/* 安全区 */
	.vus-safe-bottom { padding-bottom: env(safe-area-inset-bottom); }
	.vus-safe-top { padding-top: env(safe-area-inset-top); }

	view,
	text,
	image,
	button,
	scroll-view,
	swiper,
	swiper-item,
	navigator {
		box-sizing: border-box;
	}

	.qs-page {
		min-height: 100vh;
		padding: 28rpx;
	}

	.qs-panel {
		background: var(--vus-surface-card);
		border: var(--qs-stroke);
		border-radius: var(--qs-round);
		box-shadow: var(--vus-shadow-sm);
		/* 不使用 backdrop-filter：它会让面板成为 position: fixed 子元素的包含块，
		   导致面板内的弹窗遮罩只覆盖面板而不是整个屏幕 */
	}

	.qs-title {
		font-size: 42rpx;
		font-weight: 700;
		letter-spacing: 4rpx;
		color: var(--qs-brand-deep);
	}

	/* ---- 质感基底：衬线标题（生涯/族谱共用） ---- */
	.qs-title,
	.timeline-card-title,
	.box-title,
	.calendar-title,
	.life-header .name,
	.event-title {
		font-family: var(--vus-font-serif);
		letter-spacing: 0.04em;
	}

	/* 卡片顶部金色发丝线：用极轻的一笔把纯色块变成"有工艺的面" */
	.timeline-card,
	.nearest-event-box,
	.life-header {
		position: relative;
	}

	.timeline-card::after,
	.nearest-event-box::after,
	.life-header::after {
		content: '';
		position: absolute;
		top: 0;
		left: 24rpx;
		right: 24rpx;
		height: 1rpx;
		background: linear-gradient(90deg, transparent 0%, rgba(138, 109, 59, 0.2) 50%, transparent 100%);
		pointer-events: none;
	}

	.qs-subtitle {
		font-size: 26rpx;
		line-height: 1.7;
		color: var(--qs-subtle);
	}

	.qs-button:active, .qs-button-light:active, button:active {
		opacity: .8;
	}
	.qs-button {
		display: flex;
		align-items: center;
		justify-content: center;
		height: 88rpx;
		border-radius: 999rpx;
		border: none;
		background: var(--qs-action);
		color: #fff8ef;
		font-size: 30rpx;
		font-weight: 600;
		box-shadow: 0 12rpx 30rpx rgba(95, 46, 24, 0.18);
	}

	.qs-button-light {
		background: transparent;
		border: 2rpx solid rgba(138, 75, 42, 0.18);
		color: var(--qs-brand-deep);
		box-shadow: none;
		padding: 0rpx 10rpx;
	}

	.qs-empty {
		padding: 56rpx 36rpx;
		text-align: center;
		color: var(--qs-subtle);
		line-height: 1.8;
	}

	/* #ifdef H5 */
	/* H5 桌面宽屏统一基线：内容区限制 960px 居中。
	   原理：H5 的 rpx 在视口超过 960px 时按 960 换算，因此容器 960px 时
	   页面内部所有 rpx 元素与容器同比例缩放，呈现"手机端的等比放大版"，
	   不会出现单列列表被拉满整屏、图片被拉宽拉扁的问题。
	   画布/树类页面（族谱、无限画布、组织关系树）需要整屏空间，保持全宽。 */
	@media screen and (min-width: 768px) {
		uni-page-body {
			width: 100%;
			max-width: 960px;
			margin: 0 auto;
			box-sizing: border-box;
		}

		uni-page-body:has(.tree-page),
		uni-page-body:has(.engraving-page),
		uni-page-body:has(.orgtree-page) {
			max-width: none;
		}

		/* 顶部导航栏：对齐 960px 内容区并改为毛玻璃，消除"通栏白条"的廉价感 */
		.uni-page-head {
			left: 50% !important;
			right: auto !important;
			transform: translateX(-50%);
			width: 100%;
			max-width: 960px;
			background: rgba(251, 246, 234, 0.82) !important;
			backdrop-filter: saturate(180%) blur(14px);
			-webkit-backdrop-filter: saturate(180%) blur(14px);
			border-bottom: 1px solid rgba(138, 75, 42, 0.08) !important;
			border-radius: 0 0 20px 20px;
			box-shadow: 0 2px 14px rgba(62, 35, 23, 0.05);
		}

		.uni-page-head .uni-page-head__title {
			font-weight: 600;
			letter-spacing: 0.04em;
			color: var(--vus-text-title);
		}

		/* 底部 TabBar：收起为居中圆角 Dock（宽度 560px 居中，不再通栏拉满），
		   注意 bottom 必须保持 0：uni-app 的滚动容器高度已扣掉 tabBar 高度，
		   上移会遮挡列表最后一项。 */
		.uni-tabbar-bottom .uni-tabbar {
			left: 50% !important;
			right: auto !important;
			transform: translateX(-50%);
			width: calc(100% - 48px);
			max-width: 560px;
			bottom: 0 !important;
			border-top: none !important;
			border: 1px solid rgba(255, 255, 255, 0.75);
			border-bottom: none;
			border-radius: 24px 24px 0 0;
			overflow: hidden;
			background: rgba(255, 252, 246, 0.9) !important;
			backdrop-filter: saturate(180%) blur(18px);
			-webkit-backdrop-filter: saturate(180%) blur(18px);
			box-shadow: 0 -6px 26px rgba(62, 35, 23, 0.10), 0 -1px 0 rgba(255, 255, 255, 0.8);
			padding-bottom: 0 !important;
		}

		.uni-tabbar__item {
			transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1);
		}

		.uni-tabbar__item:hover {
			transform: translateY(-2px);
		}

		.uni-tabbar__label {
			font-weight: 500;
			letter-spacing: 0.02em;
		}
	}
	/* #endif */
	@media (orientation: landscape) and (max-height: 540px) {
		.qs-page { padding: 12px 20px; box-sizing: border-box; }
		.qs-button { height: 42px; font-size: 15px; }
		.qs-title { font-size: 20px; }
		.qs-subtitle { font-size: 13px; }
	}
</style>
