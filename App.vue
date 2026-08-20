<script>
	import { APP_CONFIG } from './config/app'
	import { getUserinfo } from './utils/userCache'
	import { clearUnreadMessageCount, refreshUnreadMessageCount } from './utils/messageUnread'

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

	function preloadExperienceAuth() {
		const storageKeys = APP_CONFIG.storageKeys || {}
		const experienceUser = APP_CONFIG.experienceUser || {}
		const currentAccessToken = String(safeGetStorage(storageKeys.accessToken) || '').trim()
		const currentRefreshToken = String(safeGetStorage(storageKeys.refreshToken) || '').trim()
		const currentUid = String(safeGetStorage(storageKeys.myUid) || '').trim()
		const needRefreshToken = !!String(experienceUser.refreshToken || '').trim()

		if (currentAccessToken && currentUid && (!needRefreshToken || currentRefreshToken)) {
			return
		}

		if (!currentAccessToken && experienceUser.accessToken) {
			safeSetStorage(storageKeys.accessToken, experienceUser.accessToken)
		}
		if (!currentRefreshToken && experienceUser.refreshToken) {
			safeSetStorage(storageKeys.refreshToken, experienceUser.refreshToken)
		}
		if (!currentUid && experienceUser.uid) {
			safeSetStorage(storageKeys.myUid, experienceUser.uid)
		}
	}

	let profileCheckDone = false

	async function checkNeedCompleteProfile() {
		if (profileCheckDone) {
			return
		}
		profileCheckDone = true

		const myUid = String(safeGetStorage(APP_CONFIG.storageKeys.myUid) || '').trim()
		const experienceUid = String(APP_CONFIG.experienceUser?.uid || '').trim()

		if (!myUid || myUid === experienceUid) {
			return
		}

		try {
			const userinfo = await getUserinfo(myUid, false)
			const nickname = String(userinfo.nickname || '').trim()
			const birthday = String(userinfo.birthday || '').trim()

			if (nickname.startsWith('新用户') && !birthday) {
				uni.reLaunch({
					url: '/pages/profile/completeProfile/completeProfile'
				})
			}
		} catch (e) {
			// ignore
		}
	}

	async function refreshAppUnreadMessageCount() {
		const myUid = String(safeGetStorage(APP_CONFIG.storageKeys.myUid) || '').trim()
		const accessToken = String(safeGetStorage(APP_CONFIG.storageKeys.accessToken) || '').trim()
		if (!myUid || !accessToken) {
			clearUnreadMessageCount()
			return
		}
		try {
			await refreshUnreadMessageCount()
		} catch (e) {
			// ignore
		}
	}

	// 微信新版隐私授权处理器
	// #ifdef MP-WEIXIN
	let privacyResolveHandler = null
	let privacyResolved = false

	function onNeedPrivacyAuthorization(resolve, eventInfo) {
		privacyResolveHandler = resolve
		privacyResolved = false
		uni.showModal({
			title: '隐私授权提示',
			content: '为了使用地图选点功能，需要您同意隐私授权。点击"同意"后将继续。',
			confirmText: '同意',
			cancelText: '拒绝',
			confirmColor: '#8a4b2a',
			success(modalRes) {
				if (modalRes.confirm) {
					privacyResolved = true
					resolve({ buttonId: 'agree', event: 'agree' })
				} else {
					resolve({ buttonId: 'disagree', event: 'disagree' })
				}
			},
			fail() {
				resolve({ buttonId: 'disagree', event: 'disagree' })
			}
		})
	}
	// #endif

	export default {
		onLaunch: function() {
			// console.log('App Launch')
			preloadExperienceAuth()
			checkNeedCompleteProfile()
			refreshAppUnreadMessageCount()

			// #ifdef MP-WEIXIN
			if (wx.onNeedPrivacyAuthorization) {
				wx.onNeedPrivacyAuthorization(onNeedPrivacyAuthorization)
			}
			// #endif
		},
		onShow: function() {
			// console.log('App Show')
			preloadExperienceAuth()
			checkNeedCompleteProfile()
		},
		onHide: function() {
			// console.log('App Hide')
		}
	}
</script>

<style>
	/*每个页面公共css */

	/* 青史主题色系 - 暖色古风 */
	page {
		--qs-bg: #f3efe5;
		--qs-panel: #fffaf2;
		--qs-ink: #1f1a17;
		--qs-subtle: #6f6255;
		--qs-line: #d8ccb9;
		--qs-brand: #8a4b2a;
		--qs-brand-deep: #5f2e18;
		--qs-accent: #d9a441;
		--bg-primary: #F5F0E8;
		--bg-card: #FAF6F0;
		--bg-white: #FFFFFF;
		--bg-progress-track: #EDE5D8;
		--bg-progress-fill: #A67C52;
		--bg-pill: #F0EAE0;
		--bg-menu-icon: #A67C52;
		--text-primary: #2D2418;
		--text-secondary: #6B5B4A;
		--text-tertiary: #9C8B78;
		--border-divider: #EDE5D8;
		--border-card: #E8DFD0;
		--shadow-card: 0 2px 8px rgba(139, 90, 43, 0.08);
		background: radial-gradient(circle at top, #fbf6ea 0%, #efe5d4 48%, #eadcc8 100%);
		color: var(--qs-ink);
		font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif;
	}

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
		background: rgba(255, 250, 242, 0.92);
		border: 2rpx solid rgba(138, 75, 42, 0.14);
		border-radius: 28rpx;
		box-shadow: 0 20rpx 60rpx rgba(95, 46, 24, 0.08);
		backdrop-filter: blur(6px);
	}

	.qs-title {
		font-size: 42rpx;
		font-weight: 700;
		letter-spacing: 4rpx;
		color: var(--qs-brand-deep);
	}

	.qs-subtitle {
		font-size: 26rpx;
		line-height: 1.7;
		color: var(--qs-subtle);
	}

	.qs-button {
		display: flex;
		align-items: center;
		justify-content: center;
		height: 88rpx;
		border-radius: 999rpx;
		border: none;
		background: linear-gradient(135deg, var(--qs-brand) 0%, #a86432 100%);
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
	}

	.qs-empty {
		padding: 56rpx 36rpx;
		text-align: center;
		color: var(--qs-subtle);
		line-height: 1.8;
	}
</style>
