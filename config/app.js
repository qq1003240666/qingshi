export const APP_CONFIG = {
	appName: '青史永存',
	apiBaseUrl: 'https://api.iyouwc.cn',
	webBaseUrl: 'https://www.iyouwc.cn',
	pagesBaseUrl: 'https://pages.iyouwc.cn',
	loginPagePath: '/pages/profile/login/login',
	agreementEndpoint: '/agreement_content',
	requestTimeout: 15000,
	aiHistoryMaxRounds: 50,
	aiContextMaxChars: 40960,
	experienceUser: {
		uid: '100000000000000000',
		accessToken: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1aWQiOiIxMDAwMDAwMDAwMDAwMDAwMDAiLCJpYXQiOjE3Nzg3MjQyMDMsImV4cCI6OTk5OTk5OTk5OX0.jml0OwrG9V7WsfZHRX09V-NfRwW9xBxXafMU7_vDecM',
		refreshToken: ''
	},
	storageKeys: {
		accessToken: 'accessToken',
		refreshToken: 'refreshToken',
		myUid: 'myUid',
		unreadMessageCount: 'unreadMessageCount',
		allUserinfo: 'allUserinfo',
		allOrginfo: 'allOrginfo',
		profileQuotaInfo: 'profileQuotaInfo',
		avatarImageCache: 'avatarImageCache',
		previewImageCache: 'previewImageCache'
	}
}
