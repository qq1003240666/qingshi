// V3 手机扫码上传页：只负责把手机照片送到 OSS 临时区。
// 分类、预览、写入全部在电脑端完成；本页不展示分类结果。
<template>
	<view class="pu-page">
		<view class="pu-shell">
			<view class="pu-card">
				<view class="pu-head">
					<view class="pu-seal"><text class="pu-seal-text">青史</text></view>
					<view class="pu-head-copy">
						<text class="pu-title">把手机里的照片送回青史</text>
						<text class="pu-subtitle">照片先暂存在临时区，电脑确认后才会归档到生涯</text>
					</view>
				</view>

				<view v-if="targetName" class="pu-target">
					<text class="pu-target-label">本次接收人</text>
					<text class="pu-target-name">{{ targetName }}</text>
				</view>

				<view class="pu-meta">
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ queue.length }}</text>
						<text class="pu-meta-label">已选择</text>
					</view>
					<view class="pu-meta-divider"></view>
					<view class="pu-meta-item">
						<text class="pu-meta-value">{{ uploadedCount }}</text>
						<text class="pu-meta-label">已上传</text>
					</view>
					<view class="pu-meta-divider"></view>
					<view class="pu-meta-item">
						<text class="pu-meta-value" :class="{ 'pu-meta-warn': expiresIn <= 120 }">{{ countdownText }}</text>
						<text class="pu-meta-label">剩余有效</text>
					</view>
				</view>

				<view v-if="errorText" class="pu-tip pu-tip-error"><text class="pu-tip-text">{{ errorText }}</text></view>

				<view v-if="pageState === 'loading'" class="pu-loading">
					<view class="pu-spinner"></view>
					<text class="pu-loading-text">正在连接会话…</text>
				</view>

				<template v-else-if="pageState === 'done'">
					<view class="pu-done">
						<text class="pu-done-mark">✓</text>
						<text class="pu-done-title">照片已送达电脑</text>
						<text class="pu-done-desc">可以关闭本页，接下来的分类和确认都在电脑上完成。</text>
					</view>
				</template>

				<template v-else>
					<view class="pu-actions">
						<view class="pu-btn pu-btn-primary" :class="{ 'is-disabled': busy }" @click="pickImages">
							<text class="pu-btn-text">选择照片</text>
						</view>
						<view class="pu-btn pu-btn-ghost" :class="{ 'is-disabled': busy || !queue.length }" @click="uploadAll">
							<text class="pu-btn-text-ghost">{{ busy ? '上传中…' : '开始上传' }}</text>
						</view>
					</view>

					<view v-if="queue.length" class="pu-list">
						<view v-for="(item, index) in queue" :key="item.id" class="pu-item" :class="{ 'is-fail': item.state === 'failed' }">
							<image class="pu-thumb" :src="item.path" mode="aspectFill"></image>
							<view class="pu-item-body">
								<text class="pu-item-name">{{ index + 1 }}. {{ item.name }}</text>
								<text class="pu-item-state">{{ stateText(item) }}</text>
							</view>
							<view v-if="item.state === 'failed'" class="pu-item-retry" @click="retryOne(index)">
								<text class="pu-item-retry-text">重试</text>
							</view>
						</view>
					</view>

					<view v-if="queue.length && !busy" class="pu-actions pu-actions-bottom">
						<view class="pu-btn pu-btn-primary" @click="finishUpload">
							<text class="pu-btn-text">完成上传</text>
						</view>
					</view>

					<text class="pu-hint">一次可选多张，也可以分多次选择；所有照片上传完成后再点「完成上传」。</text>
				</template>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'

const sessionId = ref('')
const phoneToken = ref('')
const targetName = ref('')
const pageState = ref('loading') // loading | ready | done | invalid
const errorText = ref('')
const busy = ref(false)
const expiresIn = ref(0)
const queue = ref([])

let seq = 0
let countdownTimer = null

const uploadedCount = computed(() => queue.value.filter((item) => item.state === 'success').length)
const countdownText = computed(() => {
	const total = Math.max(0, expiresIn.value)
	const h = Math.floor(total / 3600)
	const m = Math.floor((total % 3600) / 60)
	return h > 0 ? `${h}小时${m}分` : `${m}分钟`
})

function api(path, data) {
	return httpRequest(path, data, {
		needAccessToken: false,
		autoRefreshAccessToken: false,
		showErrorToast: false,
		showServerErrorMessage: false,
	})
}

function stateText(item) {
	if (item.state === 'success') return `已上传 · ${formatSize(item.size)}`
	if (item.state === 'uploading') return '上传中…'
	if (item.state === 'failed') return item.error || '上传失败'
	return `等待上传 · ${formatSize(item.size)}`
}

function formatSize(size) {
	const n = Number(size || 0)
	if (n >= 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)}MB`
	if (n >= 1024) return `${Math.ceil(n / 1024)}KB`
	return `${n}B`
}

function fileNameOf(path) {
	const text = String(path || '').replace(/\\/g, '/').split('/').pop() || ''
	return decodeURIComponent(text)
}

function extensionOf(name) {
	const index = String(name || '').lastIndexOf('.')
	return index > 0 ? name.slice(index + 1).toLowerCase() : ''
}

// 微信/系统相册给的临时路径经常没有扩展名（文件名是 UUID），
// 不能因为“没有扩展名”就拒绝；按 文件名 → 路径 → MIME 依次判断。
function extensionOfItem(item) {
	const fromName = extensionOf(item.name)
	if (fromName) return fromName
	const cleanPath = String(item.path || '').split('?')[0].split('#')[0]
	const fromPath = extensionOf(fileNameOf(cleanPath))
	if (fromPath) return fromPath
	const mimeMap = {
		'image/jpeg': 'jpg', 'image/jpg': 'jpg', 'image/png': 'png',
		'image/webp': 'webp', 'image/gif': 'gif', 'image/bmp': 'bmp',
		'image/heic': 'heic', 'image/heif': 'heif',
	}
	return mimeMap[String(item.type || '').toLowerCase()] || ''
}

function takenAtFromName(name) {
	const matched = String(name || '').match(/(20\d{2})[-_.]?(\d{2})[-_.]?(\d{2})[-_ T]?(\d{2})[-_.:]?(\d{2})[-_.:]?(\d{2})/)
	if (matched) return `${matched[1]}-${matched[2]}-${matched[3]}T${matched[4]}:${matched[5]}:${matched[6]}`
	return ''
}

async function loadInfo() {
	const res = await api('/import/phone_info', { session_id: sessionId.value, token: phoneToken.value })
	if (!res || res.code !== 200 || !res.data) {
		pageState.value = 'invalid'
		errorText.value = res?.message || '二维码已失效，请回到电脑重新生成'
		return
	}
	const data = res.data
	targetName.value = data.target_name || ''
	expiresIn.value = Number(data.expires_in || 0)
	if (data.status === 'done' || data.status === 'canceled' || data.status === 'expired') {
		pageState.value = 'done'
		return
	}
	pageState.value = 'ready'
	startCountdown()
}

function startCountdown() {
	if (countdownTimer) clearInterval(countdownTimer)
	countdownTimer = setInterval(() => {
		expiresIn.value = Math.max(0, expiresIn.value - 1)
		if (expiresIn.value <= 0) {
			clearInterval(countdownTimer)
			countdownTimer = null
			errorText.value = '会话已过期，请回到电脑重新生成二维码'
		}
	}, 1000)
}

// H5 浏览器单次可以选更多；微信小程序的 chooseImage 平台上限是 9 张
let pickCount = 9
// #ifdef H5
pickCount = 50
// #endif

function pickImages() {
	if (busy.value) return
	uni.chooseImage({
		count: pickCount,
		sizeType: ['original'],
		sourceType: ['album', 'camera'],
		success: (res) => {
			for (const path of res.tempFilePaths || []) {
				seq += 1
				const meta = (res.tempFiles || []).find((f) => f.path === path) || {}
				queue.value.push({
					id: `item-${Date.now()}-${seq}`,
					path,
					name: String(meta.name || fileNameOf(path)),
					size: Number(meta.size || 0),
					type: String(meta.type || ''),
					state: 'pending',
					error: '',
				})
			}
		},
	})
}

async function uploadOne(item) {
	item.state = 'uploading'
	item.error = ''
	try {
		const ext = extensionOfItem(item)
		if (['heic', 'heif'].includes(ext)) {
			// HEIC/HEIF（苹果原图格式）全链路拒绝：请先在手机相册导出为 JPG
			throw new Error('不支持 HEIC/HEIF，请先导出为 JPG 再上传')
		}
		// 没有扩展名（微信临时路径常见）不阻断：后端会按默认 jpg 生成 object_key。
		// 只有能明确判断为不支持的格式时才提示。
		const sign = await api('/import/phone_sign', {
			session_id: sessionId.value,
			token: phoneToken.value,
			file_name: item.name,
			file_size: item.size || 1,
		})
		if (!sign || sign.code !== 200) throw new Error(sign?.message || '申请上传签名失败')
		const sig = sign.data || {}
		const uploadRes = await new Promise((resolve, reject) => {
			uni.uploadFile({
				url: sig.host,
				filePath: item.path,
				name: 'file',
				formData: {
					key: sig.key || sig.object_key,
					OSSAccessKeyId: sig.access_key_id,
					policy: sig.policy,
					signature: sig.signature,
					success_action_status: String(sig.success_action_status || '200'),
				},
				success: resolve,
				fail: reject,
			})
		})
		if (!uploadRes || (uploadRes.statusCode && uploadRes.statusCode >= 300)) {
			throw new Error(`上传失败（HTTP ${uploadRes?.statusCode || '?'}）`)
		}
		const done = await api('/import/phone_complete', {
			session_id: sessionId.value,
			token: phoneToken.value,
			object_key: sig.key || sig.object_key,
			file_name: item.name,
			file_size: item.size || 1,
			taken_at: takenAtFromName(item.name),
		})
		if (!done || done.code !== 200) throw new Error(done?.message || '登记失败')
		item.state = 'success'
	} catch (error) {
		item.state = 'failed'
		item.error = String(error?.message || error).slice(0, 120)
	}
}

async function uploadAll() {
	if (busy.value || !queue.value.length) return
	busy.value = true
	errorText.value = ''
	for (const item of queue.value) {
		if (item.state === 'success') continue
		await uploadOne(item)
	}
	busy.value = false
}

async function retryOne(index) {
	if (busy.value) return
	const item = queue.value[index]
	if (!item) return
	busy.value = true
	await uploadOne(item)
	busy.value = false
}

async function finishUpload() {
	if (busy.value) return
	const pending = queue.value.filter((item) => item.state !== 'success')
	if (pending.length) {
		uni.showToast({ title: '还有照片没上传成功', icon: 'none' })
		return
	}
	busy.value = true
	const res = await api('/import/phone_finish', { session_id: sessionId.value, token: phoneToken.value })
	busy.value = false
	if (res && res.code === 200) {
		pageState.value = 'done'
	} else {
		errorText.value = res?.message || '标记完成失败，请重试'
	}
}

onLoad((options = {}) => {
	sessionId.value = String(options.sid || '').trim()
	phoneToken.value = String(options.t || options.token || '').trim()
	if (!sessionId.value || !phoneToken.value) {
		pageState.value = 'invalid'
		errorText.value = '缺少会话参数，请回到电脑重新扫码'
		return
	}
	loadInfo()
})

onUnload(() => {
	if (countdownTimer) clearInterval(countdownTimer)
})
</script>

<style scoped>
.pu-page {
	min-height: 100vh;
	background: #fbf6ea;
	padding: 32rpx 28rpx 60rpx;
	box-sizing: border-box;
}
.pu-shell { max-width: 720rpx; margin: 0 auto; }
.pu-card { background: #fffdf7; border-radius: 28rpx; padding: 36rpx 30rpx; box-shadow: 0 12rpx 40rpx rgba(90, 70, 40, 0.08); }
.pu-head { display: flex; align-items: center; gap: 20rpx; }
.pu-seal { width: 88rpx; height: 88rpx; border-radius: 20rpx; background: #a8331f; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.pu-seal-text { color: #fff8ec; font-size: 30rpx; letter-spacing: 2rpx; }
.pu-head-copy { display: flex; flex-direction: column; gap: 8rpx; }
.pu-title { font-size: 36rpx; font-weight: 600; color: #2b2118; }
.pu-subtitle { font-size: 24rpx; color: #8a7a63; line-height: 1.5; }
.pu-target { margin-top: 24rpx; padding: 18rpx 22rpx; background: #f6efe0; border-radius: 16rpx; display: flex; align-items: center; justify-content: space-between; }
.pu-target-label { font-size: 24rpx; color: #8a7a63; }
.pu-target-name { font-size: 28rpx; color: #2b2118; font-weight: 600; }
.pu-meta { margin-top: 26rpx; display: flex; align-items: center; justify-content: space-between; background: #f6efe0; border-radius: 18rpx; padding: 22rpx 10rpx; }
.pu-meta-item { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6rpx; }
.pu-meta-value { font-size: 38rpx; font-weight: 700; color: #2b2118; }
.pu-meta-warn { color: #a8331f; }
.pu-meta-label { font-size: 22rpx; color: #8a7a63; }
.pu-meta-divider { width: 2rpx; height: 46rpx; background: #e6dcc8; }
.pu-tip { margin-top: 20rpx; padding: 16rpx 20rpx; border-radius: 14rpx; }
.pu-tip-error { background: #fbebe6; }
.pu-tip-text { font-size: 24rpx; color: #a8331f; line-height: 1.5; }
.pu-loading { padding: 60rpx 0; display: flex; flex-direction: column; align-items: center; gap: 18rpx; }
.pu-spinner { width: 44rpx; height: 44rpx; border: 4rpx solid #e6dcc8; border-top-color: #a8331f; border-radius: 50%; animation: pu-spin 0.9s linear infinite; }
@keyframes pu-spin { to { transform: rotate(360deg); } }
.pu-loading-text { font-size: 24rpx; color: #8a7a63; }
.pu-actions { margin-top: 28rpx; display: flex; gap: 20rpx; }
.pu-actions-bottom { margin-top: 14rpx; }
.pu-btn { flex: 1; height: 88rpx; border-radius: 44rpx; display: flex; align-items: center; justify-content: center; }
.pu-btn-primary { background: #a8331f; }
.pu-btn-ghost { background: #f6efe0; }
.pu-btn.is-disabled { opacity: 0.5; }
.pu-btn-text { color: #fff8ec; font-size: 28rpx; font-weight: 600; }
.pu-btn-text-ghost { color: #6b5844; font-size: 28rpx; font-weight: 600; }
.pu-list { margin-top: 26rpx; display: flex; flex-direction: column; gap: 16rpx; }
.pu-item { display: flex; align-items: center; gap: 18rpx; background: #fbf7ee; border-radius: 16rpx; padding: 16rpx; }
.pu-item.is-fail { background: #fbebe6; }
.pu-thumb { width: 96rpx; height: 96rpx; border-radius: 12rpx; background: #e6dcc8; flex-shrink: 0; }
.pu-item-body { flex: 1; display: flex; flex-direction: column; gap: 6rpx; min-width: 0; }
.pu-item-name { font-size: 24rpx; color: #2b2118; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pu-item-state { font-size: 22rpx; color: #8a7a63; }
.pu-item-retry { padding: 10rpx 20rpx; background: #a8331f; border-radius: 999rpx; }
.pu-item-retry-text { font-size: 22rpx; color: #fff8ec; }
.pu-hint { display: block; margin-top: 24rpx; font-size: 22rpx; color: #a2937c; line-height: 1.6; }
.pu-done { padding: 70rpx 20rpx; display: flex; flex-direction: column; align-items: center; gap: 16rpx; }
.pu-done-mark { font-size: 72rpx; color: #3f7d4e; }
.pu-done-title { font-size: 34rpx; font-weight: 600; color: #2b2118; }
.pu-done-desc { font-size: 24rpx; color: #8a7a63; text-align: center; line-height: 1.6; }
</style>
