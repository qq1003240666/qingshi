export const APP_CONFIG = {
	appName: '青史永存',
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
		profileQuotaInfo: 'profileQuotaInfo',
		unreadMessageCount: 'unreadMessageCount',
		avatarImageCache: 'avatarImageCache',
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
