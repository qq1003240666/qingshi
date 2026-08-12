<template>
	<view class="myspace-webview-page">
		<!-- 正常：用 web-view 加载 Viewer H5；失败（白名单未配/加载失败）显示降级面板 -->
		<web-view
			v-if="showWebview"
			:src="webviewUrl"
			@load="onWebviewLoad"
			@error="onWebviewError"
		></web-view>

		<view v-else class="fallback-panel">
			<view class="fallback-icon">
				<uni-icons type="info" size="44" color="#A67C52"></uni-icons>
			</view>
			<text class="fallback-title">无法在小程序内直接打开</text>
			<text class="fallback-reason">{{ fallbackReasonText }}</text>
			<view class="fallback-url-card">
				<text class="fallback-url-label">个人主页访问链接：</text>
				<text class="fallback-url-value">{{ webviewUrl || '-' }}</text>
			</view>
			<view class="fallback-btn-group">
				<button class="fallback-btn fallback-btn-primary" @click="copyViewerLink">
					<uni-icons type="copy" size="16" color="#ffffff"></uni-icons>
					<text>复制链接</text>
				</button>
				<button class="fallback-btn fallback-btn-ghost" @click="goBack">
					<uni-icons type="back" size="16" color="#A67C52"></uni-icons>
					<text>返回上一页</text>
				</button>
			</view>
			<view class="fallback-domain-card">
				<text class="fallback-domain-label">建议把以下域名（带 www / 不带 www / OSS）都加入小程序后台「业务域名」：</text>
				<view class="fallback-domain-list">
					<view
						v-for="(d, idx) in suggestedBusinessDomains"
						:key="idx"
						class="fallback-domain-chip"
						@click="copyText(d)"
					>
						<uni-icons type="copy" size="14" color="#A67C52"></uni-icons>
						<text>{{ d }}</text>
					</view>
				</view>
			</view>
			<text class="fallback-tip">
				若要小程序内直接打开，请在小程序后台配置「业务域名」，把上面列出的域名全部加入白名单（需要每个域名下都放一份校验文件）。
			</text>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { onLoad, onShareAppMessage, onShareTimeline } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'

const homeId = ref('')
const webviewUrl = ref('')
const showWebview = ref(true)
const webviewErrorInfo = ref(null)
const webviewLoadSuccessLocked = ref(false)
// 防止同一个请求反复触发小程序侧代调
const pendingQrRequestNonce = ref('')

const viewerDomain = computed(() => {
	try {
		const u = new URL(webviewUrl.value || APP_CONFIG.webBaseUrl || 'https://www.iyouwc.cn')
		return u.hostname || 'www.iyouwc.cn'
	} catch (_) {
		return 'www.iyouwc.cn'
	}
})
const viewerDomainNoWww = computed(() => {
	const d = viewerDomain.value
	if (d.startsWith('www.')) return d.slice(4)
	return d
})
const viewerDomainWithWww = computed(() => {
	const d = viewerDomain.value
	if (d.startsWith('www.')) return d
	return 'www.' + d
})
const staticResourceHostCandidates = computed(() => {
	const base = viewerDomainNoWww.value
	const set = new Set()
	if (base) {
		set.add('oss.' + base)
		set.add('cdn.' + base)
		set.add('static.' + base)
		set.add('img.' + base)
	}
	return Array.from(set)
})
function extractHostname(anyUrl) {
	const s = String(anyUrl || '').trim()
	if (!s) return ''
	try {
		if (/^https?:\/\//i.test(s)) {
			const u = new URL(s)
			return u.hostname || ''
		}
		if (s.indexOf('/') === -1 && s.indexOf(':') === -1) return s
	} catch (_) {}
	const m = s.match(/https?:\/\/([a-zA-Z0-9._-]+)(?::\d+)?(?:[\/?#]|$)/i)
	if (m && m[1]) return m[1]
	return ''
}
const suggestedBusinessDomains = computed(() => {
	const set = new Set()
	set.add(viewerDomain.value)
	set.add(viewerDomainNoWww.value)
	set.add(viewerDomainWithWww.value)
	staticResourceHostCandidates.value.forEach(h => set.add(h))
	const info = webviewErrorInfo.value
	if (info) {
		const hostFromUrl = extractHostname(info.url)
		const hostFromFullUrl = extractHostname(info.fullUrl)
		const hostFromSrc = extractHostname(info.src)
		const hostFromErrMsg = extractHostname(info.errMsg)
		const hostFromMessage = extractHostname(info.message)
		;[hostFromUrl, hostFromFullUrl, hostFromSrc, hostFromErrMsg, hostFromMessage].forEach(h => {
			const safe = String(h || '').trim().toLowerCase()
			if (safe) set.add(safe)
		})
	}
	return Array.from(set).filter(Boolean)
})

const fallbackReasonText = computed(() => {
	const info = webviewErrorInfo.value
	if (!info) {
		return '当前域名未加入小程序业务域名白名单，或加载过程出错。已为您准备备用访问方式。'
	}
	const rawMsg = String((info && info.errMsg) || (info && info.message) || JSON.stringify(info) || '')
	if (rawMsg) {
		return '详情：' + rawMsg
	}
	return '当前域名未加入小程序业务域名白名单，或加载过程出错。已为您准备备用访问方式。'
})

function onWebviewLoad(e) {
	console.log('[mySpaceWebview] 加载成功', e)
	webviewLoadSuccessLocked.value = true
	showWebview.value = true
}

function onWebviewError(e) {
	const detail = e && e.detail ? e.detail : e
	const errMsg = String((detail && detail.errMsg) || (detail && detail.message) || '')
	const failedHost = extractHostname(detail.url || detail.fullUrl || detail.src || errMsg)
	console.error('[mySpaceWebview] web-view 加载失败', {
		errMsg,
		detail,
		fullUrl: String(webviewUrl.value || ''),
		failedHost,
		hasLoadedSuccessBefore: webviewLoadSuccessLocked.value,
	})
	if (webviewLoadSuccessLocked.value) {
		webviewErrorInfo.value = detail
		return
	}
	webviewErrorInfo.value = detail
	showWebview.value = false
}

function copyViewerLink() {
	const url = webviewUrl.value
	if (!url) {
		uni.showToast({ title: '链接生成失败', icon: 'none' })
		return
	}
	try {
		uni.setClipboardData({
			data: url,
			success: () => {
				setTimeout(() => {
					uni.showModal({
						title: '链接已复制',
						content:
							'个人主页链接已复制，可在微信/浏览器中粘贴打开：\n' + url,
						confirmText: '好的',
						showCancel: false,
					})
				}, 300)
			},
			fail: (err) => {
				console.error('[mySpaceWebview] 复制失败', err)
				uni.showModal({
					title: '复制失败，请手动复制',
					content: url,
					showCancel: false,
				})
			},
		})
	} catch (_) {
		uni.showModal({
			title: '访问链接',
			content: '请在浏览器手动打开：\n' + url,
			showCancel: false,
		})
	}
}

function goBack() {
	const pages = getCurrentPages()
	if (pages && pages.length > 1) {
		uni.navigateBack({ delta: 1 })
	} else {
		uni.switchTab({ url: '/pages/discover/discover' })
	}
}
function copyText(text) {
	const safe = String(text || '').trim()
	if (!safe) return
	uni.setClipboardData({
		data: safe,
		success: () => uni.showToast({ title: '已复制', icon: 'success', duration: 1000 }),
		fail: () => uni.showToast({ title: '复制失败', icon: 'none' }),
	})
}

/**
 * 解析 webviewUrl 中的 hash（#k=v&k2=v2...），返回 { key, value } map。
 * Viewer H5 和小程序侧通过 hash 通信：
 *   Viewer H5 → 小程序：#__mp_qr_request_<nonce>=<encodeURIComponent(homepage_id)>
 *   小程序侧 → Viewer H5：#__mp_qr_result_<nonce>=<encodeURIComponent(base64/qrcode_data_uri)>
 */
function parseWebviewHash(url) {
	const s = String(url || '')
	const idx = s.indexOf('#')
	const raw = idx === -1 ? '' : s.slice(idx + 1)
	const result = {}
	if (!raw) return result
	try {
		const clean = decodeURIComponent(raw)
		clean.split('&').forEach(kv => {
			const eq = kv.indexOf('=')
			if (eq === -1) {
				result[kv] = ''
			} else {
				result[kv.slice(0, eq)] = kv.slice(eq + 1)
			}
		})
	} catch (_) {
		raw.split('&').forEach(kv => {
			const eq = kv.indexOf('=')
			if (eq === -1) {
				result[kv] = ''
			} else {
				try {
					result[kv.slice(0, eq)] = decodeURIComponent(kv.slice(eq + 1))
				} catch (_2) {
					result[kv.slice(0, eq)] = kv.slice(eq + 1)
				}
			}
		})
	}
	return result
}

/**
 * 从 base URL 里移除 hash，再拼新 hash 返回。
 * 注意：只替换 hash，不要改 path/query，否则会重新加载整个 web-view。
 */
function buildWebviewUrlWithNewHash(baseUrl, newHashContent) {
	const s = String(baseUrl || '')
	const idx = s.indexOf('#')
	const head = idx === -1 ? s : s.slice(0, idx)
	const hashStr = String(newHashContent || '').trim()
	return hashStr ? head + '#' + hashStr : head
}

/**
 * 复用 career 同款链路：小程序侧 httpRequest POST /homepage/get_share_qrcode
 * 此函数只负责"调接口 + 返回 qrcode_data_uri 字符串"，不弹 toast，不在 UI 上显示东西。
 */
async function generateHomepageQrCodeOnMiniSide(homepage_id) {
	const id = String(homepage_id || '').trim()
	if (!id) throw new Error('缺少 homepage_id')
	console.log('[mySpaceWebview] 小程序侧代调 /homepage/get_share_qrcode：', { homepage_id: id })
	const res = await httpRequest(
		'/homepage/get_share_qrcode',
		{ homepage_id: id },
		{ method: 'POST', needToken: false, showErrorToast: false, showLoading: false }
	)
	const code = res?.code
	const ok = code === 200 || code === 0 || res?.success === true
	const data = res?.data || {}
	const dataUri = String(data.qrcode_data_uri || '').trim()
	const pureB64 = String(data.qrcode_base64 || '').trim()
	const finalDataUri = dataUri || (pureB64 ? `data:image/png;base64,${pureB64}` : '')
	console.log('[mySpaceWebview] 小程序侧代调结果：', {
		homepage_id: id,
		code,
		ok,
		res_message: res?.message,
		data_keys: data ? Object.keys(data) : null,
		data_uri_len: dataUri.length,
		base64_len: pureB64.length,
		final_len: finalDataUri.length,
		final_prefix: finalDataUri ? finalDataUri.slice(0, 60) + '...' : '',
	})
	if (!ok || !finalDataUri) {
		const msg = res?.message || `生成失败 code=${code ?? 'unknown'}`
		console.error('[mySpaceWebview] 小程序侧代调失败：', msg)
		throw new Error(msg)
	}
	return finalDataUri
}

/**
 * 静默 fallback：H5 端 share 弹窗请求被小程序 request 白名单拦截时，
 * Viewer H5 把请求写入 hash 的 __mp_qr_request_<nonce>，小程序侧 watch 到后
 * 代调后端生成官方小程序码，再写回 hash 的 __mp_qr_result_<nonce>，
 * Viewer H5 从 hashchange 读取后直接把图片填到分享弹窗卡片。
 * 全程无弹窗、无 toast，用户无感知。
 */
async function handleQrRequestFromHashIfNeeded(url) {
	const hash = parseWebviewHash(url)
	const keys = Object.keys(hash)
	console.log('[mySpaceWebview] handleQrRequestFromHashIfNeeded：hash keys =', keys)
	const reqKey = keys.find(k => k.startsWith('__mp_qr_request_'))
	if (!reqKey) {
		console.log('[mySpaceWebview] hash 中无 __mp_qr_request_*，跳过')
		return
	}
	const nonce = reqKey.slice('__mp_qr_request_'.length)
	console.log('[mySpaceWebview] 发现 request：nonce =', nonce, '| pendingQrRequestNonce =', pendingQrRequestNonce.value)
	if (pendingQrRequestNonce.value === nonce) {
		console.log('[mySpaceWebview] 同 nonce 已处理过，跳过')
		return
	}
	pendingQrRequestNonce.value = nonce

	const reqId = String(hash[reqKey] || '').trim()
	console.log('[mySpaceWebview] 请求 homepage_id =', reqId)
	if (!reqId) {
		console.warn('[mySpaceWebview] 请求缺少 homepage_id，直接写回空结果')
		writeQrResultToHash(nonce, '', '缺少 homepage_id')
		return
	}
	try {
		const qrDataUri = await generateHomepageQrCodeOnMiniSide(reqId)
		console.log('[mySpaceWebview] 代调成功，qrDataUri 长度 =', qrDataUri.length, '| 准备写入 hash')
		writeQrResultToHash(nonce, qrDataUri, '')
	} catch (e) {
		console.error('[mySpaceWebview] 小程序侧代调异常', e)
		const msg = String((e && (e.message || e.errMsg)) || '生成失败')
		writeQrResultToHash(nonce, '', msg)
	}
}

function writeQrResultToHash(nonce, qrDataUri, errorMsg) {
	const current = webviewUrl.value
	const hash = parseWebviewHash(current)
	// 1) 先把旧的 request/result 都清掉，避免后续 watcher 再触发
	const cleanPairs = []
	Object.keys(hash).forEach(k => {
		if (k.startsWith('__mp_qr_')) return
		cleanPairs.push(encodeURIComponent(k) + '=' + encodeURIComponent(hash[k]))
	})
	// 2) 写入 result：__mp_qr_result_<nonce>=dataURI（若失败则带 error 参数）
	const resultKey = '__mp_qr_result_' + nonce
	const errorKey = '__mp_qr_error_' + nonce
	cleanPairs.push(encodeURIComponent(resultKey) + '=' + encodeURIComponent(qrDataUri || ''))
	if (errorMsg) {
		cleanPairs.push(encodeURIComponent(errorKey) + '=' + encodeURIComponent(errorMsg))
	}
	const newHashStr = cleanPairs.join('&')
	const next = buildWebviewUrlWithNewHash(current, newHashStr)
	console.log('[mySpaceWebview] 回写小程序码结果到 hash：', {
		nonce,
		len: qrDataUri.length,
		error: errorMsg || null,
		new_hash_prefix: (newHashStr || '').slice(0, 120) + ((newHashStr || '').length > 120 ? '...' : ''),
	})
	webviewUrl.value = next
}

// 核心：webviewUrl 每次变化（尤其是 H5 端改了 hash）时，检查是否有代调请求
watch(
	() => webviewUrl.value,
	(nv, ov) => {
		if (!nv || nv === ov) return
		try {
			handleQrRequestFromHashIfNeeded(nv)
		} catch (e) {
			console.error('[mySpaceWebview] handleQrRequestFromHashIfNeeded 异常', e)
		}
	}
)

onLoad((options) => {
	let rawScene = ''
	if (options?.scene) {
		try {
			rawScene = decodeURIComponent(String(options.scene))
		} catch (_) {
			rawScene = String(options.scene)
		}
	}
	const resolvedId = String(rawScene || options?.home_id || options?.homepage_id || '').trim()
	homeId.value = resolvedId
	console.log('[mySpaceWebview] onLoad', { options, homeId: resolvedId, rawScene })
	if (resolvedId) {
		const url = (APP_CONFIG.pagesBaseUrl || 'https://pages.iyouwc.cn') + '/' + encodeURIComponent(resolvedId)
		webviewUrl.value = url
		showWebview.value = true
	} else {
		showWebview.value = false
		webviewErrorInfo.value = { message: '缺少主页标识（home_id 或 homepage_id 或 scene 参数）' }
	}
})

// ========== 小程序官方原生分享：右上角「…」触发 ==========
onShareAppMessage(() => {
	const id = homeId.value
	const path = id ? '/pages/discover/mySpace/mySpaceWebview?scene=' + encodeURIComponent(id) : '/pages/discover/discover'
	return {
		title: '青史个人主页',
		path,
	}
})
onShareTimeline(() => {
	const id = homeId.value
	const query = id ? 'scene=' + encodeURIComponent(id) : ''
	return {
		title: '青史个人主页',
		query,
	}
})
</script>

<style scoped>
.myspace-webview-page {
	width: 100vw;
	height: 100vh;
	background: #faf7f2;
}
.fallback-panel {
	padding: 56rpx 40rpx 40rpx;
	box-sizing: border-box;
	min-height: 100vh;
	display: flex;
	flex-direction: column;
	align-items: center;
}
.fallback-icon {
	width: 120rpx;
	height: 120rpx;
	border-radius: 60rpx;
	background: #f4ead9;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-bottom: 28rpx;
}
.fallback-title {
	font-size: 34rpx;
	font-weight: 600;
	color: #2f2a24;
	margin-bottom: 16rpx;
}
.fallback-reason {
	font-size: 26rpx;
	color: #7a6c5c;
	text-align: center;
	line-height: 1.6;
	max-width: 640rpx;
	margin-bottom: 32rpx;
}
.fallback-url-card {
	align-self: stretch;
	background: #fff;
	border: 1rpx solid #e7dcc9;
	border-radius: 16rpx;
	padding: 24rpx;
	margin-bottom: 40rpx;
}
.fallback-url-label {
	font-size: 24rpx;
	color: #9c8b78;
	display: block;
	margin-bottom: 12rpx;
}
.fallback-url-value {
	font-size: 26rpx;
	color: #2f2a24;
	word-break: break-all;
	line-height: 1.5;
	display: block;
}
.fallback-btn-group {
	width: 100%;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
	margin-bottom: 40rpx;
}
.fallback-btn {
	height: 88rpx;
	border-radius: 44rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	font-size: 30rpx;
	line-height: 1;
	border: none;
}
.fallback-btn::after {
	border: none;
}
.fallback-btn text {
	line-height: 1;
}
.fallback-btn-primary {
	background: #A67C52;
	color: #ffffff;
}
.fallback-btn-ghost {
	background: transparent;
	color: #A67C52;
	border: 1rpx solid #A67C52 !important;
}
.fallback-domain-card {
	align-self: stretch;
	background: #fff;
	border: 1rpx solid #e7dcc9;
	border-radius: 16rpx;
	padding: 24rpx;
	margin-bottom: 24rpx;
}
.fallback-domain-label {
	font-size: 24rpx;
	color: #9c8b78;
	display: block;
	margin-bottom: 16rpx;
	line-height: 1.5;
}
.fallback-domain-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}
.fallback-domain-chip {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 10rpx 22rpx;
	background: #f4ead9;
	border-radius: 30rpx;
	font-size: 24rpx;
	color: #A67C52;
	line-height: 1.2;
}
.fallback-domain-chip text {
	line-height: 1.2;
}
.fallback-tip {
	font-size: 24rpx;
	color: #9c8b78;
	text-align: center;
	line-height: 1.6;
	max-width: 640rpx;
}
</style>
