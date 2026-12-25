export const APP_CONFIG = {
	appName: '青史永存',
	qinglingStoryUrl: 'https://oss.iyouwc.cn/base/qingling-story-v1.jpg',
	// 生涯与宣纸族谱共用的山水图，留空或加载失败时使用轻量图标。
	archiveLandscapeUrl: 'https://oss.iyouwc.cn/base/qingshi-landscape.jpg',
	familyPlaques: {
		wood: ['https://oss.iyouwc.cn/base/qingshi-pine-m-v1.png', 'https://oss.iyouwc.cn/base/qingshi-bamboo-f-v1.png'],
		ink: ['https://oss.iyouwc.cn/base/qingshi-onyx-m-v1.png', 'https://oss.iyouwc.cn/base/qingshi-lotus-f-v1.png'],
	},
	// 后端API地址
	apiBaseUrl: 'https://api.iyouwc.cn',
	// 个人主页静态托管地址
	pagesBaseUrl: 'https://pages.iyouwc.cn',
	// 登录页路径（403 登录态失效时跳转）
	loginPagePath: '/pages/profile/login/login',
	// 请求超时
	requestTimeout: 15000,
	// 本地缓存键名
	storageKeys: {
		accessToken: 'access_token',
		refreshToken: 'refresh_token',
		myUid: 'my_uid',
		allUserinfo: 'allUserinfo',
		allOrginfo: 'allOrginfo',
		userFollow: 'userFollow',
		profileQuotaInfo: 'profileQuotaInfo',
		unreadMessageCount: 'unreadMessageCount',
		previewImageCache: 'previewImageCache',
		engravingViewport: 'discover_engraving_viewport',
		engravingCanvasStyle: 'discover_engraving_canvas_style',
		engravingHideAuthor: 'discover_engraving_hide_author'
	},
	// AI 历史对话轮次
	aiHistoryMaxRounds: 50,
	// AI最大上下文 40K
	aiContextMaxChars: 40960,
	// 临时用户信息
	experienceUser: {
		uid: '100000000000000000',
		accessToken: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1aWQiOiIxMDAwMDAwMDAwMDAwMDAwMDAiLCJpYXQiOjE3Nzg3MjQyMDMsImV4cCI6OTk5OTk5OTk5OX0.jml0OwrG9V7WsfZHRX09V-NfRwW9xBxXafMU7_vDecM',
		refreshToken: ''
	},
}
