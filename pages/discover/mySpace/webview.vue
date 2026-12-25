<template>
	<view class="webview-page">
		<web-view v-if="webviewUrl" :src="webviewUrl"></web-view>

		<view v-else class="webview-error">
			<view class="webview-orb webview-orb-a"></view>
			<view class="webview-orb webview-orb-b"></view>
			<view class="webview-error-card">
				<view class="webview-error-icon">
					<image src="/static/icons/myspace.png" class="space-symbol" mode="aspectFit" lazy-load />
				</view>
				<text class="webview-error-title vus-fs-14 vus-fw-700">无法打开个人主页</text>
				<text class="webview-error-reason vus-fs-12">缺少主页标识，请确认链接或二维码是否完整。</text>
				<view class="webview-error-btn" @click="goBack">
					<text class="vus-fs-12 vus-fw-600">返回上一页</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad, onShareAppMessage, onShareTimeline } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { logInfo } from '@/utils/logger'

const homepageId = ref('')
const previewToken = ref('')
const webviewUrl = ref('')

function goBack() {
	const pages = getCurrentPages()
	if (pages && pages.length > 1) {
		uni.navigateBack({ delta: 1 })
	} else {
		uni.switchTab({ url: '/pages/discover/discover' })
	}
}

onLoad((options) => {
	// 通用外链：个人中心「使用说明」等页面通过 url 参数打开
	const externalUrl = String(options?.url || '').trim()
	if (externalUrl) {
		let targetUrl = externalUrl
		try {
			targetUrl = decodeURIComponent(externalUrl)
		} catch (error) {
			targetUrl = externalUrl
		}
		webviewUrl.value = targetUrl
		let pageTitle = '使用说明'
		const rawTitle = String(options?.title || '').trim()
		if (rawTitle) {
			try {
				pageTitle = decodeURIComponent(rawTitle)
			} catch (error) {
				pageTitle = rawTitle
			}
		}
		uni.setNavigationBarTitle({ title: pageTitle })
		// #ifdef H5
		window.location.replace(targetUrl)
		// #endif
		return
	}
	let rawScene = ''
	if (options?.scene) {
		try {
			rawScene = decodeURIComponent(String(options.scene))
		} catch (error) {
			rawScene = String(options.scene)
		}
	}
	// 扫码进入 scene 格式：h=homepage_xxx
	let resolvedId = String(options?.homepage_id || '').trim()
	if (!resolvedId && rawScene) {
		const pairList = rawScene.split('&')
		for (const pair of pairList) {
			const eqIndex = pair.indexOf('=')
			if (eqIndex === -1) {
				continue
			}
			const key = pair.slice(0, eqIndex).trim()
			const value = pair.slice(eqIndex + 1).trim()
			if (key === 'h') {
				resolvedId = value
				break
			}
		}
		if (!resolvedId) {
			resolvedId = rawScene.trim()
		}
	}
	homepageId.value = resolvedId
	previewToken.value = String(options?.preview_token || '').trim()
	logInfo('个人主页 webview onLoad', { options, homepageId: resolvedId, rawScene })
	if (resolvedId) {
		const baseUrl = `${APP_CONFIG.pagesBaseUrl}/h/${encodeURIComponent(resolvedId)}`
		webviewUrl.value = previewToken.value
			? `${baseUrl}?preview_token=${encodeURIComponent(previewToken.value)}`
			: baseUrl
		// #ifdef H5
		// H5 扫码落地直接打开静态主页，避免目标页面的嵌套限制导致 iframe 空白。
		window.location.replace(webviewUrl.value)
		return
		// #endif
	}
})

onShareAppMessage(() => {
	const id = homepageId.value
	return {
		title: '青史个人主页',
		path: id ? `/pages/discover/mySpace/webview?scene=${encodeURIComponent('h=' + id)}` : '/pages/discover/discover'
	}
})

onShareTimeline(() => {
	const id = homepageId.value
	return {
		title: '青史个人主页',
		query: id ? `scene=${encodeURIComponent('h=' + id)}` : ''
	}
})
</script>

<style scoped>
.webview-page {
	width: 100vw;
	height: 100vh;
	background: #faf7f2;
}

.webview-error {
	position: relative;
	overflow: hidden;
	padding: 80rpx 40rpx;
	box-sizing: border-box;
	min-height: 100vh;
	display: flex;
	align-items: center;
	justify-content: center;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.webview-orb {
	position: absolute;
	border-radius: 50%;
	pointer-events: none;
}

.webview-orb-a {
	width: 320rpx;
	height: 320rpx;
	right: -120rpx;
	top: -140rpx;
	background: radial-gradient(circle, rgba(214, 170, 122, 0.45) 0%, rgba(214, 170, 122, 0) 70%);
}

.webview-orb-b {
	width: 240rpx;
	height: 240rpx;
	left: -110rpx;
	bottom: -120rpx;
	background: radial-gradient(circle, rgba(126, 82, 52, 0.2) 0%, rgba(126, 82, 52, 0) 70%);
}

.webview-error-card {
	position: relative;
	z-index: 1;
	width: 100%;
	padding: 56rpx 40rpx;
	box-sizing: border-box;
	border-radius: 30rpx;
	background: var(--vus-surface-card);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
	box-shadow: var(--vus-shadow-sm);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 20rpx;
	border-top: 6rpx double #cbb28f;
}

.webview-error-icon {
	width: 128rpx;
	height: 128rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 30% 25%, #f8ead9 0%, #e2c3a4 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 14rpx 30rpx rgba(126, 82, 52, 0.14);
	margin-bottom: 8rpx;
}

.webview-error-icon-text {
	font-size: 48rpx;
	font-weight: 700;
	color: var(--vus-accent);
	line-height: 1;
}

.webview-error-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	font-size: 32rpx;
	line-height: 1.4;
	letter-spacing: 1rpx;
	color: var(--vus-primary-dark);
}

.webview-error-reason {
	color: var(--vus-text-secondary);
	text-align: center;
	line-height: 1.7;
}

.webview-error-btn {
	margin-top: 16rpx;
	padding: 0 56rpx;
	height: 84rpx;
	border-radius: 999rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	line-height: 1;
	box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.2);
}

.webview-error-btn:active {
	transform: scale(0.98);
	opacity: 0.92;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.webview-error {
		padding: 48px 32px;
	}

	.webview-error-card {
		max-width: 520px;
		margin: 0 auto;
		padding: 40px 32px;
		border-radius: 16px;
	}

	.webview-error-btn {
		height: 48px;
	}
}
/* #endif */
.space-symbol { width: 72rpx; height: 72rpx; }
</style>
