<template>
	<view class="iv-page">
		<!-- H5 悬浮返回：顶栏右上角已有归属/语音控件，按钮下移避开 -->
		<h5-back-btn top="100rpx" />
		<view class="iv-glow iv-glow-a"></view>
		<view class="iv-glow iv-glow-b"></view>

		<!-- 顶部 -->
		<view class="iv-topbar" :style="{ paddingTop: `${statusBarHeight}px` }">
			<view class="iv-nav">
				<view class="iv-back" @click="goBack">
					<text class="iv-back-icon">‹</text>
				</view>
				<view class="iv-title-box">
					<text class="iv-title vus-fw-600">AI 访谈</text>
					<text class="iv-subtitle vus-fs-10">青灵陪你慢慢说</text>
				</view>
				<view class="iv-owner" @click="openOwnerPicker">
					<image class="iv-owner-avatar" :src="ownerAvatar" mode="aspectFill" />
					<text class="iv-owner-name">{{ ownerNickname }}</text>
					<text class="iv-owner-arrow">⌄</text>
				</view>
				<view class="iv-voice" :class="{ 'iv-voice-on': voiceEnabled }" @click="toggleVoice">
					<text class="iv-voice-text vus-fs-10">{{ voiceEnabled ? '朗读开' : '已静音' }}</text>
				</view>
			</view>
		</view>

		<!-- 对话 -->
		<scroll-view class="iv-scroll" scroll-y show-scrollbar="false" :scroll-top="scrollTop" scroll-with-animation>
			<view class="iv-list">
				<view
					v-for="item in messages"
					:key="item.id"
					class="iv-row"
					:class="item.role === 'user' ? 'iv-row-user' : 'iv-row-ai'"
				>
					<view v-if="item.role === 'ai'" class="iv-avatar-wrap">
						<image class="iv-avatar" src="/static/base/qingling.png" mode="aspectFit" />
						<view class="iv-pulse"></view>
					</view>
					<view class="iv-bubble" :class="item.role === 'user' ? 'iv-bubble-user' : 'iv-bubble-ai'">
						<text class="iv-text vus-fs-13">{{ item.content }}</text>
						<view v-if="item.role === 'ai' && item.audioId" class="iv-speak" @click.stop="handleSpeak(item)">
							<text class="iv-speak-text vus-fs-10">{{ speakLabel(item.audioId) }}</text>
						</view>
					</view>
				</view>

				<view v-if="isSending" class="iv-row iv-row-ai">
					<view class="iv-avatar-wrap">
						<image class="iv-avatar" src="/static/base/qingling.png" mode="aspectFit" />
					</view>
					<view class="iv-bubble iv-bubble-ai iv-thinking">
						<view class="iv-dots">
							<view class="iv-dot"></view>
							<view class="iv-dot"></view>
							<view class="iv-dot"></view>
						</view>
						<text class="iv-thinking-text vus-fs-12">青灵正在整理...</text>
					</view>
				</view>
			</view>
		</scroll-view>

		<!-- 待提交素材（仅本地展示，不上传） -->
		<scroll-view v-if="pendingMedia.length" class="iv-media-strip" scroll-x show-scrollbar="false">
			<view v-for="(mediaItem, index) in pendingMedia" :key="mediaItem.path" class="iv-media-item">
				<image class="iv-media-thumb" :src="mediaItem.path" mode="aspectFill" />
				<view v-if="mediaItem.media_type === 'video'" class="iv-media-type">
					<text class="vus-fs-10">视频</text>
				</view>
				<view class="iv-media-del" @click="removePendingMedia(index)">
					<text>×</text>
				</view>
			</view>
		</scroll-view>

		<!-- 已选地点 -->
		<view v-if="pickedLocation" class="iv-location-card" @click="chooseInterviewLocation">
			<view class="iv-location-main">
				<text class="iv-location-name vus-fs-12 vus-fw-500">{{ pickedLocation.name || '已选地点' }}</text>
				<text class="iv-location-address vus-fs-10">{{ pickedLocation.address || '点击重新选点' }}</text>
			</view>
			<text class="iv-location-action vus-fs-10">重新选点</text>
		</view>

		<!-- 整理结果确认卡 -->
		<view v-if="confirmSummary" class="iv-confirm">
			<view class="iv-confirm-head">
				<text class="iv-confirm-title vus-fs-13 vus-fw-600">整理好了，确认一下？</text>
				<view class="iv-confirm-close" @click="closeConfirmCard">
					<text>×</text>
				</view>
			</view>
			<view class="iv-confirm-body">
				<view class="iv-confirm-body-inner">
					<view class="iv-confirm-row">
						<text class="iv-confirm-label vus-fs-10">标题</text>
						<text class="iv-confirm-value vus-fs-12">{{ confirmSummary.title || '未命名' }}</text>
					</view>
					<view class="iv-confirm-row">
						<text class="iv-confirm-label vus-fs-10">时间</text>
						<text class="iv-confirm-value vus-fs-12">{{ confirmDateText }}</text>
					</view>
					<view class="iv-confirm-row">
						<text class="iv-confirm-label vus-fs-10">标签</text>
						<text class="iv-confirm-value vus-fs-12">{{ confirmTagLabel }}</text>
					</view>
					<view class="iv-confirm-content">
						<text class="iv-confirm-text vus-fs-12">{{ confirmSummary.content }}</text>
					</view>
					<view v-if="pickedLocation" class="iv-confirm-extra">
						<text class="vus-fs-10">地点：{{ pickedLocation.name || pickedLocation.address }}</text>
					</view>
					<view v-if="pendingMedia.length" class="iv-confirm-extra">
						<text class="vus-fs-10">素材：{{ pendingMedia.length }} 个，将随事件一起上传</text>
					</view>
					<view class="iv-confirm-disclaimer">
						<text class="vus-fs-9">内容由 AI 生成仅供参考</text>
					</view>
				</view>
			</view>
			<view class="iv-confirm-actions">
				<view class="iv-btn iv-btn-ghost" @click="reviseSummary">
					<text class="vus-fs-12 vus-fw-600">修改一下</text>
				</view>
				<view class="iv-btn iv-btn-primary" @click="confirmWrite">
					<text class="vus-fs-12 vus-fw-600">{{ isSending ? '写入中...' : '确认写入' }}</text>
				</view>
			</view>
		</view>

		<!-- 底部声纹区：纯代码渲染，点击切换监听 -->
		<view class="iv-voice-stage">
			<text v-if="partialText" class="iv-partial vus-fs-11">{{ partialText }}</text>
			<view class="iv-wave-stage" :class="{ 'iv-wave-live': isListening, 'iv-wave-busy': ttsBusy }" @click="toggleVoiceDock">
				<view class="iv-wave">
					<view
						v-for="(h, index) in waveBars"
						:key="index"
						class="iv-wave-bar"
						:style="{ height: `${h}px` }"
					></view>
				</view>
			</view>
			<text class="iv-voice-hint vus-fs-11">{{ voiceDockHint }}</text>
		</view>

		<!-- 归属用户选择 -->
		<view v-if="ownerPickerVisible" class="iv-mask" @click="ownerPickerVisible = false">
			<view class="iv-sheet" @click.stop="noop">
				<view class="iv-sheet-head">
					<text class="iv-sheet-title vus-fs-13 vus-fw-600">为谁记录这段经历</text>
					<view class="iv-sheet-close" @click="ownerPickerVisible = false">
						<text>×</text>
					</view>
				</view>
				<scroll-view scroll-y class="iv-sheet-scroll">
					<view v-if="ownerLoading" class="iv-sheet-empty">
						<text class="vus-fs-12">正在加载可管理用户...</text>
					</view>
					<block v-else-if="candidates.length">
						<view
							v-for="item in candidates"
							:key="item.target_uid"
							class="iv-owner-item"
							:class="{ 'iv-owner-active': item.target_uid === targetUid }"
							@click="selectOwner(item)"
						>
							<image class="iv-owner-item-avatar" :src="item.avatar || defaultAvatar" mode="aspectFill" />
							<view class="iv-owner-item-main">
								<text class="iv-owner-item-name vus-fs-13 vus-fw-500">{{ item.nickname || '未命名' }}</text>
								<text class="iv-owner-item-type vus-fs-10">{{ ownerTypeText(item.target_type) }}</text>
							</view>
							<text v-if="item.target_uid === targetUid" class="iv-owner-check">✓</text>
						</view>
					</block>
					<view v-else class="iv-sheet-empty">
						<text class="vus-fs-12">暂无可选用户</text>
					</view>
				</scroll-view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, computed, nextTick, onUnmounted } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { APP_CONFIG } from '@/config/app'
import { logInfo } from '@/utils/logger'
import { useContinuousAsr } from '@/composables/useContinuousAsr'
import { useTtsPlayer } from '@/composables/useTtsPlayer'
import { CAREER_EVENT_TAG_OPTIONS, getCareerTagLabel, formatCareerDateRange } from '../useCareerDisplay'

const VOICE_ENABLED_KEY = 'aiTtsVoiceEnabled'
const HISTORY_KEY_PREFIX = 'interviewHistory_v1_'
const INTERRUPT_KEYWORDS = ['打断', '暂停', '停止', '别说了', '停一下', '先停']
const FILLER_PATTERN = /^(?:嗯+|啊+|呃+|额+|哦+|噢+|唉+|诶+|那个|这个|就是|然后|所以|其实|总之|怎么说呢|就是说|你知道吗)[，,、。.\s]*/g
const defaultAvatar = '/static/navigationbar/profile.png'
const VALID_EVENT_TAGS = new Set(CAREER_EVENT_TAG_OPTIONS.map(item => item.value))

const statusBarHeight = ref(0)
const messages = ref([])
const isSending = ref(false)
const scrollTop = ref(0)

const myUid = ref('')
const targetUid = ref('')
const candidates = ref([])
const ownerLoading = ref(false)
const ownerPickerVisible = ref(false)

const pendingMedia = ref([])
const pickedLocation = ref(null)
const confirmSummary = ref(null)
const lastSummary = ref(null)
let navigating = false

const { TTS_STATE, states: ttsStates, play, stopCurrent, togglePlay, destroy: destroyTts } = useTtsPlayer()

const voiceEnabled = ref(true)

const currentOwner = computed(() => candidates.value.find(item => item.target_uid === targetUid.value) || null)
const ownerNickname = computed(() => currentOwner.value?.nickname || '我')
const ownerAvatar = computed(() => currentOwner.value?.avatar || defaultAvatar)

const confirmDateText = computed(() => {
	if (!confirmSummary.value) return ''
	const text = formatCareerDateRange(
		confirmSummary.value.start_date,
		confirmSummary.value.end_date,
		confirmSummary.value.is_stage
	)
	return text || '未填写'
})

const confirmTagLabel = computed(() => getCareerTagLabel(confirmSummary.value?.event_tag || 'record'))

const ttsBusy = computed(() => Object.keys(ttsStates).some((id) => {
	const state = ttsStates[id]?.state
	return state === TTS_STATE.PLAYING || state === TTS_STATE.SYNTHESIZING
}))

const voiceDockHint = computed(() => {
	if (isSending.value) return '青灵正在整理，稍等一下…'
	if (ttsBusy.value) return '青灵正在说，点这里可以打断'
	if (isListening.value) return isConnecting.value ? '正在连接语音识别…' : '我在听，说完停顿一下就好'
	return '点一下，我们开始聊'
})

const waveBars = computed(() => {
	// 31 根条，高斯镜像：中间波动极大、两端几乎不动
	// 空闲时全部 6px 短线；监听时中间柱子能冲到 90px、两端只有 ~9px
	const baseLevels = [
		0.08, 0.12, 0.17, 0.23, 0.30, 0.38, 0.47, 0.57, 0.68, 0.80, 0.93, 1.07, 1.22, 1.38, 1.55,
		1.70,
		1.55, 1.38, 1.22, 1.07, 0.93, 0.80, 0.68, 0.57, 0.47, 0.38, 0.30, 0.23, 0.17, 0.12, 0.08
	]
	const loudness = isListening.value ? Math.max(Number(volume.value || 0), 3) : 0
	return baseLevels.map((factor) => {
		const height = Math.round(6 + loudness * factor * 1.5)
		return Math.min(90, Math.max(6, height))
	})
})

const symmetricWaveColors = ['#8fd4ff', '#7cc8ff', '#69bbff', '#56aeff', '#43a1ff', '#3094ff', '#1d87ff', '#0a7aff']

function loadVoiceEnabledPref() {
	try {
		const stored = uni.getStorageSync(VOICE_ENABLED_KEY)
		voiceEnabled.value = (stored === '' || stored === null || stored === undefined) ? true : !!stored
	} catch (_) {
		voiceEnabled.value = true
	}
}

function saveVoiceEnabledPref() {
	try { uni.setStorageSync(VOICE_ENABLED_KEY, voiceEnabled.value ? 1 : 0) } catch (_) {}
}

function getHistoryKey(uid) {
	return `${HISTORY_KEY_PREFIX}${uid || 'guest'}`
}

function saveHistoryCache() {
	if (!targetUid.value) return
	try {
		const list = messages.value
			.filter(item => item && item.content)
			.slice(-40)
			.map(item => ({ role: item.role, content: item.content }))
		uni.setStorageSync(getHistoryKey(targetUid.value), list)
	} catch (_) {}
}

function restoreHistoryCache() {
	let cached = []
	try {
		const stored = uni.getStorageSync(getHistoryKey(targetUid.value))
		if (Array.isArray(stored)) cached = stored
	} catch (_) {}
	messages.value = cached
		.filter(item => item && item.content)
		.map((item, index) => ({
			id: `restore_${Date.now()}_${index}`,
			role: item.role === 'user' ? 'user' : 'ai',
			content: String(item.content),
			audioId: item.role === 'ai' ? generateAudioId() : ''
		}))
	if (messages.value.length) scrollToBottom()
}

function toggleVoice() {
	voiceEnabled.value = !voiceEnabled.value
	saveVoiceEnabledPref()
	if (!voiceEnabled.value) {
		try { stopCurrent() } catch (_) {}
	}
	uni.showToast({ title: voiceEnabled.value ? '已开启自动朗读' : '已静音', icon: 'none', duration: 1200 })
}

function handleTtsQuotaExhausted() {
	voiceEnabled.value = false
	saveVoiceEnabledPref()
	try { stopCurrent() } catch (_) {}
	resumeListening()
	uni.showToast({ title: '语音合成额度用尽，已关闭朗读', icon: 'none', duration: 2500 })
}

function generateAudioId() {
	return `iv_${Date.now()}_${Math.floor(Math.random() * 1e9).toString(36)}`
}

function speakLabel(audioId) {
	const state = ttsStates[audioId]?.state || TTS_STATE.IDLE
	if (state === TTS_STATE.SYNTHESIZING) return '合成中'
	if (state === TTS_STATE.PLAYING) return '暂停'
	return '朗读'
}

async function handleSpeak(item) {
	if (!item?.audioId) return
	pauseListening()
	try {
		await togglePlay(item.audioId, item.content || '')
		await waitForTtsDone(item.audioId)
	} catch (error) {
		logInfo('INTERVIEW', 'tts toggle failed', error)
		uni.showToast({ title: '语音播放失败', icon: 'none' })
	}
	resumeListening()
}

function waitForTtsDone(audioId, timeout = 120000) {
	return new Promise((resolve) => {
		const startedAt = Date.now()
		const timer = setInterval(() => {
			const state = audioId ? (ttsStates[audioId]?.state || TTS_STATE.IDLE) : TTS_STATE.IDLE
			const busy = state === TTS_STATE.PLAYING || state === TTS_STATE.SYNTHESIZING
			if (!busy || Date.now() - startedAt > timeout) {
				clearInterval(timer)
				resolve()
			}
		}, 250)
	})
}

function toggleVoiceDock() {
	if (isSending.value) {
		uni.showToast({ title: '青灵还在整理，请稍候', icon: 'none' })
		return
	}
	if (ttsBusy.value) {
		try { stopCurrent() } catch (_) {}
		uni.showToast({ title: '已打断朗读', icon: 'none', duration: 1200 })
		return
	}
	if (isListening.value) {
		stopListening()
		return
	}
	try { stopCurrent() } catch (_) {}
	startListening()
}

function cleanVoiceText(raw) {
	let text = String(raw || '').replace(/\s+/g, ' ').trim()
	for (let i = 0; i < 5; i += 1) {
		const next = text.replace(FILLER_PATTERN, '').trim()
		if (next === text) break
		text = next
	}
	return text.replace(/[，,]\s*(?:嗯+|啊+|呃+|额+|哦+|噢+|唉+|诶+)[，,、]/g, '，').trim()
}

function containsInterruptKeyword(text) {
	// 只把短句当作打断指令，避免叙述中出现“停止”等词被误判
	if (String(text || '').length > 12) return false
	return INTERRUPT_KEYWORDS.some(keyword => text.includes(keyword))
}

function handleVoiceResult(rawText) {
	if (isSending.value) return
	const text = cleanVoiceText(rawText)
	if (!text) return
	if (containsInterruptKeyword(text)) {
		try { stopCurrent() } catch (_) {}
		uni.showToast({ title: '已打断朗读', icon: 'none', duration: 1200 })
		return
	}
	if (text.length > 500) {
		uni.showToast({ title: '语音内容超过500字，已截断', icon: 'none' })
	}
	sendMessage(text.slice(0, 500))
}

function scrollToBottom() {
	const scroll = () => {
		uni.createSelectorQuery()
			.select('.iv-list')
			.boundingClientRect((rect) => {
				scrollTop.value = rect && rect.height ? rect.height : 99999
			})
			.exec()
	}
	nextTick(() => {
		scroll()
		setTimeout(scroll, 100)
		setTimeout(scroll, 300)
	})
}

function addAiMessage(content, action = null, { autoPlay = true } = {}) {
	const text = String(content || '').trim()
	if (!text) return ''
	const audioId = generateAudioId()
	messages.value.push({
		id: `ai_${Date.now()}_${Math.random()}`,
		role: 'ai',
		content: text,
		audioId,
		action
	})
	scrollToBottom()
	saveHistoryCache()
	if (autoPlay && voiceEnabled.value) {
		play(audioId, text).catch((error) => {
			logInfo('INTERVIEW', 'tts auto play failed', error)
		})
		return audioId
	}
	return ''
}

function addUserMessage(content) {
	messages.value.push({
		id: `user_${Date.now()}_${Math.random()}`,
		role: 'user',
		content: String(content || '')
	})
	scrollToBottom()
	saveHistoryCache()
}

function buildHistory() {
	const list = messages.value.filter(item => item && item.content)
	const history = []
	let totalChars = 0
	const maxChars = APP_CONFIG.aiContextMaxChars || 12000
	for (let i = list.length - 1; i >= 0; i--) {
		const contentLen = String(list[i].content).length
		if (totalChars + contentLen > maxChars) break
		history.unshift({
			role: list[i].role === 'ai' ? 'ai' : 'user',
			content: String(list[i].content)
		})
		totalChars += contentLen
	}
	return history.slice(-30)
}

async function sendMessage(rawText, options = {}) {
	const text = String(rawText || '').trim()
	if (!text) return
	if (isSending.value) {
		uni.showToast({ title: '青灵还在回复，请稍候', icon: 'none' })
		return
	}
	if (!targetUid.value) {
		uni.showToast({ title: '请先选择为谁记录', icon: 'none' })
		return
	}

	const history = buildHistory()
	try { stopCurrent() } catch (_) {}
	pauseListening()
	confirmSummary.value = null
	isSending.value = true
	addUserMessage(text)

	const payload = {
		message: text,
		pagePath: 'pages/career/sub/interview',
		interview: true,
		target_uid: targetUid.value,
		history
	}
	if (options.draft && typeof options.draft === 'object') {
		payload.draft = options.draft
	}

	let playedAudioId = ''
	try {
		const response = await httpRequest('/ai/chat', payload, { showErrorToast: false, timeout: 60000 })

		isSending.value = false
		if (response.code === 200) {
			const aiResponse = response.data || {}
			const action = aiResponse.action || null
			playedAudioId = addAiMessage(aiResponse.content || '抱歉，我没听懂', action)
			handleAiAction(action)
		} else {
			playedAudioId = addAiMessage(response.message || '服务暂时不可用，请稍后再试')
		}
	} catch (error) {
		isSending.value = false
		logInfo('INTERVIEW', 'chat request failed', error)
		playedAudioId = addAiMessage('网络连接失败，请检查网络后重试')
	}
	if (playedAudioId) {
		await waitForTtsDone(playedAudioId)
	}
	resumeListening()
}

function normalizeSummary(summary) {
	const data = summary && typeof summary === 'object' ? summary : {}
	const tag = String(data.event_tag || 'record')
	return {
		title: String(data.title || '').slice(0, 30),
		content: String(data.content || '').slice(0, 2000),
		start_date: String(data.start_date || ''),
		end_date: String(data.end_date || ''),
		event_tag: VALID_EVENT_TAGS.has(tag) ? tag : 'record',
		is_stage: !!data.is_stage
	}
}

function handleAiAction(action) {
	if (!action) return
	const type = String(action.type || '')
	if (type === 'open_media_picker') {
		setTimeout(() => { chooseInterviewMedia() }, 260)
		return
	}
	if (type === 'open_location_picker') {
		setTimeout(() => { chooseInterviewLocation() }, 260)
		return
	}
	if (type === 'confirm_event') {
		const summary = normalizeSummary(action.summary)
		lastSummary.value = summary
		confirmSummary.value = summary
		scrollToBottom()
		return
	}
	if (type === 'navigate' && action.path === '/pages/career/sub/eventEdit') {
		finalizeToEventEdit(action)
	}
}

async function chooseInterviewMedia() {
	const remain = Math.max(9 - pendingMedia.value.length, 1)
	try {
		const chooseResult = await new Promise((resolve, reject) => {
			uni.chooseMedia({
				count: remain,
				mediaType: ['image', 'video'],
				sourceType: ['album', 'camera'],
				sizeType: ['compressed', 'original'],
				success: resolve,
				fail: reject
			})
		})
		const tempFiles = Array.isArray(chooseResult.tempFiles) ? chooseResult.tempFiles : []
		const added = tempFiles.map(item => {
			const path = String(item.tempFilePath || item.path || '')
			return {
				path,
				name: path.split('/').pop() || '',
				size: Number(item.size || 0),
				media_type: item.fileType === 'video' ? 'video' : 'image',
				contentType: item.fileType === 'video' ? 'video/mp4' : 'image/jpeg'
			}
		}).filter(item => item.path)
		if (!added.length) return
		pendingMedia.value = [...pendingMedia.value, ...added].slice(0, 9)
		scrollToBottom()
		await sendMessage('素材已添加')
	} catch (error) {
		const errorMessage = String(error?.errMsg || '')
		if (errorMessage.includes('cancel')) return
		uni.showToast({ title: '选择素材失败', icon: 'none' })
	}
}

function removePendingMedia(index) {
	pendingMedia.value = pendingMedia.value.filter((_, itemIndex) => itemIndex !== index)
}

function chooseInterviewLocation() {
	uni.getSetting({
		success(res) {
			if (res.authSetting && res.authSetting['scope.userLocation'] === false) {
				uni.showModal({
					title: '需要位置权限',
					content: '请在设置中开启位置权限后使用地图选点功能',
					confirmText: '去设置',
					success(modalRes) {
						if (modalRes.confirm) {
							uni.openSetting({})
						}
					}
				})
				return
			}
			doChooseInterviewLocation()
		},
		fail() {
			doChooseInterviewLocation()
		}
	})
}

function doChooseInterviewLocation() {
	uni.chooseLocation({
		success(res) {
			pickedLocation.value = {
				name: res.name || '',
				address: res.address || '',
				latitude: res.latitude,
				longitude: res.longitude
			}
			scrollToBottom()
			const label = `${res.name || ''}${res.address ? ` ${res.address}` : ''}`.trim()
			sendMessage(`地点选好了：${label || '已选好地点'}`)
		},
		fail(err) {
			if (String(err.errMsg || '').includes('cancel')) return
			uni.showToast({ title: '选择地点失败，请检查定位权限', icon: 'none' })
		}
	})
}

function closeConfirmCard() {
	confirmSummary.value = null
}

function reviseSummary() {
	confirmSummary.value = null
	sendMessage('我想修改一下这段记录，可以说说哪里需要改吗')
}

function confirmWrite() {
	if (isSending.value) return
	const draft = lastSummary.value ? { ...lastSummary.value } : null
	confirmSummary.value = null
	sendMessage('对，就这么记', { draft })
}

function finalizeToEventEdit(action) {
	if (navigating) return
	navigating = true
	try { stopListening() } catch (_) {}
	const summary = lastSummary.value || {}
	const isStage = (action.is_stage === undefined || action.is_stage === '')
		? !!summary.is_stage
		: !!action.is_stage
	const eventTag = String(action.event_tag || summary.event_tag || 'record')
	const prefill = {
		title: String(action.title || summary.title || '').slice(0, 30),
		content: String(action.content || summary.content || '').slice(0, 2000),
		start_date: String(action.start_date || summary.start_date || ''),
		end_date: isStage ? String(action.end_date || summary.end_date || '') : '',
		event_tag: VALID_EVENT_TAGS.has(eventTag) ? eventTag : 'record',
		is_stage: isStage,
		target_uid: targetUid.value,
		location: pickedLocation.value ? { ...pickedLocation.value } : {},
		local_media_list: pendingMedia.value.map(item => ({
			path: item.path,
			name: item.name,
			media_type: item.media_type,
			contentType: item.contentType
		})),
		from_interview: true
	}
	uni.setStorageSync('aiPreFillData', prefill)
	confirmSummary.value = null
	lastSummary.value = null
	pendingMedia.value = []
	pickedLocation.value = null
	setTimeout(() => {
		uni.navigateTo({ url: '/pages/career/sub/eventEdit' })
		navigating = false
	}, 300)
}

function openOwnerPicker() {
	ownerPickerVisible.value = true
	if (!candidates.value.length && !ownerLoading.value) {
		loadCandidates()
	}
}

function ownerTypeText(type) {
	const map = { self: '本人', virtual: '虚拟用户', managed: '被管理用户' }
	return map[type] || '用户'
}

function selectOwner(item) {
	ownerPickerVisible.value = false
	const nextUid = String(item?.target_uid || '').trim()
	if (!nextUid || nextUid === targetUid.value) return
	pauseListening()
	saveHistoryCache()
	targetUid.value = nextUid
	pendingMedia.value = []
	pickedLocation.value = null
	confirmSummary.value = null
	lastSummary.value = null
	messages.value = []
	restoreHistoryCache()
	let playedAudioId = ''
	if (!messages.value.length) {
		playedAudioId = addAiMessage(`好，我们改为记录「${item.nickname || '这位家人'}」的经历。之前选的地点和素材已经清空了，你接着说吧。`)
	}
	if (playedAudioId) {
		waitForTtsDone(playedAudioId).then(() => resumeListening())
	} else {
		resumeListening()
	}
}

async function loadCandidates() {
	ownerLoading.value = true
	try {
		const response = await httpRequest('/ai_avatar/target_candidates', {}, { method: 'GET', showErrorToast: false })
		if (response.code === 200 && response.data) {
			candidates.value = Array.isArray(response.data.candidates) ? response.data.candidates : []
		}
	} catch (error) {
		logInfo('INTERVIEW', 'load candidates failed', error)
	} finally {
		ownerLoading.value = false
	}
}

function goBack() {
	if (getCurrentPages().length > 1) {
		uni.navigateBack()
		return
	}
	uni.switchTab({ url: '/pages/career/career' })
}

function noop() {}

const {
	isListening,
	volume,
	partialText,
	isConnecting,
	startListening,
	stopListening,
	pauseListening,
	resumeListening,
	destroy: destroyAsr
} = useContinuousAsr({
	debugTag: 'INTERVIEW',
	onSend: handleVoiceResult
})

onLoad((options) => {
	const systemInfo = uni.getSystemInfoSync()
	statusBarHeight.value = Number(systemInfo.statusBarHeight || 0)
	myUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	targetUid.value = String(options?.target_uid || myUid.value || '').trim()
	loadVoiceEnabledPref()
	restoreHistoryCache()
	loadCandidates()
	uni.$on('tts:quota-exhausted', handleTtsQuotaExhausted)
	if (!messages.value.length) {
		addAiMessage('今天你想和我聊点什么呢？是最近发生的一件事，还是一段很久远的记忆？')
	}
})

onShow(() => {
	// 从 eventEdit 发布成功返回
	const justPublished = uni.getStorageSync('interviewPublishSuccess')
	if (justPublished) {
		uni.removeStorageSync('interviewPublishSuccess')
		uni.removeStorageSync('aiPreFillData')
		const playedAudioId = addAiMessage('已经成功添加了这段经历，您还想和我聊些什么故事呢？')
		if (playedAudioId) {
			waitForTtsDone(playedAudioId).then(() => {
				try { startListening() } catch (_) {}
			})
		} else {
			try { startListening() } catch (_) {}
		}
	}
})

onUnmounted(() => {
	saveHistoryCache()
	try { destroyAsr() } catch (_) {}
	try { destroyTts() } catch (_) {}
	uni.$off('tts:quota-exhausted', handleTtsQuotaExhausted)
})
</script>

<style scoped>
/* ========== 页面基础：淡蓝渐变背景 ========== */
.iv-page {
	position: relative;
	display: flex;
	flex-direction: column;
	height: 100vh;
	background: linear-gradient(180deg, #f0f7ff 0%, #e6f4fa 55%, #f2f8fc 100%);
	overflow: hidden;
}

.iv-glow {
	position: absolute;
	border-radius: 50%;
	pointer-events: none;
}

.iv-glow-a {
	top: -160rpx;
	left: -120rpx;
	width: 520rpx;
	height: 520rpx;
	background: radial-gradient(circle, rgba(74, 134, 204, 0.2) 0%, rgba(74, 134, 204, 0) 68%);
}

.iv-glow-b {
	bottom: 120rpx;
	right: -160rpx;
	width: 560rpx;
	height: 560rpx;
	background: radial-gradient(circle, rgba(46, 150, 184, 0.18) 0%, rgba(46, 150, 184, 0) 70%);
}

/* ========== 顶部栏 ========== */
.iv-topbar {
	position: relative;
	z-index: 2;
	flex-shrink: 0;
	background: rgba(240, 247, 255, 0.92);
	border-bottom: 1rpx solid rgba(74, 134, 204, 0.15);
}

.iv-nav {
	display: flex;
	align-items: center;
	padding: 12rpx 24rpx 14rpx;
}

/* #ifdef MP-WEIXIN */
.iv-nav {
	padding-right: 240rpx;
}
/* #endif */

.iv-back {
	width: 56rpx;
	height: 56rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 16rpx;
	background: rgba(74, 134, 204, 0.1);
	flex-shrink: 0;
}

.iv-back-icon {
	font-size: 40rpx;
	color: #3a6fa6;
	line-height: 1;
}

.iv-title-box {
	display: flex;
	flex-direction: column;
	flex-shrink: 0;
	margin-left: 8rpx;
}

.iv-title {
	font-size: 30rpx;
	color: #1a3a5c;
	letter-spacing: 2rpx;
}

.iv-subtitle {
	color: rgba(74, 110, 156, 0.5);
}

.iv-owner {
	margin-left: auto;
	display: flex;
	align-items: center;
	padding: 6rpx 14rpx 6rpx 8rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(74, 134, 204, 0.28);
	background: rgba(74, 134, 204, 0.07);
	flex-shrink: 0;
}

.iv-owner-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: rgba(74, 134, 204, 0.08);
}

.iv-owner-name {
	font-size: 22rpx;
	color: #2a4a6c;
	max-width: 150rpx;
	overflow: hidden;
	white-space: nowrap;
	text-overflow: ellipsis;
}

.iv-owner-arrow {
	font-size: 20rpx;
	color: rgba(74, 110, 156, 0.6);
}

.iv-voice {
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(74, 134, 204, 0.22);
	background: rgba(255, 255, 255, 0.7);
	flex-shrink: 0;
}

.iv-voice-on {
	border-color: rgba(62, 200, 223, 0.45);
	background: rgba(62, 200, 223, 0.08);
}

.iv-voice-text {
	color: rgba(74, 110, 156, 0.75);
}

.iv-voice-on .iv-voice-text {
	color: #2a96b8;
}

/* ========== 对话滚动区 ========== */
.iv-scroll {
	flex: 1;
	overflow: hidden;
	position: relative;
	z-index: 1;
}

.iv-list {
	padding: 24rpx 24rpx 8rpx;
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.iv-row {
	display: flex;
	align-items: flex-start;
	gap: 14rpx;
}

.iv-row-user {
	flex-direction: row-reverse;
}

.iv-avatar-wrap {
	position: relative;
	width: 60rpx;
	height: 60rpx;
	flex-shrink: 0;
}

.iv-avatar {
	width: 60rpx;
	height: 60rpx;
	border-radius: 50%;
	background: rgba(74, 134, 204, 0.1);
	border: 1rpx solid rgba(74, 134, 204, 0.25);
}

.iv-pulse {
	position: absolute;
	right: 0;
	bottom: 2rpx;
	width: 14rpx;
	height: 14rpx;
	border-radius: 50%;
	background: #3ec8df;
	box-shadow: 0 0 12rpx rgba(62, 200, 223, 0.65);
}

/* ========== 对话气泡 ========== */
.iv-bubble {
	max-width: 78%;
	padding: 20rpx 22rpx;
	border-radius: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.iv-bubble-ai {
	background: #f5faff;
	border: 1rpx solid rgba(74, 134, 204, 0.2);
	border-top-left-radius: 8rpx;
}

.iv-bubble-user {
	background: linear-gradient(135deg, #6ba3e3 0%, #4a86cc 100%);
	border-top-right-radius: 8rpx;
	box-shadow: 0 4rpx 14rpx rgba(74, 134, 204, 0.22);
}

.iv-text {
	line-height: 1.7;
	word-break: break-all;
}

.iv-bubble-ai .iv-text {
	color: #1a3a5c;
}

.iv-bubble-user .iv-text {
	color: #ffffff;
}

.iv-speak {
	align-self: flex-start;
	padding: 4rpx 14rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(62, 200, 223, 0.28);
	background: rgba(62, 200, 223, 0.07);
}

.iv-speak-text {
	color: #2a96b8;
}

.iv-thinking {
	flex-direction: row;
	align-items: center;
	gap: 14rpx;
}

.iv-thinking-text {
	color: rgba(74, 110, 156, 0.65);
}

.iv-dots {
	display: flex;
	gap: 6rpx;
}

.iv-dot {
	width: 10rpx;
	height: 10rpx;
	border-radius: 50%;
	background: #4a86cc;
	animation: iv-blink 1.2s infinite ease-in-out;
}

.iv-dot:nth-child(2) {
	animation-delay: 0.2s;
}

.iv-dot:nth-child(3) {
	animation-delay: 0.4s;
}

@keyframes iv-blink {
	0%, 100% { opacity: 0.25; transform: translateY(0); }
	50% { opacity: 1; transform: translateY(-4rpx); }
}

/* ========== 素材条 ========== */
.iv-media-strip {
	flex-shrink: 0;
	white-space: nowrap;
	padding: 12rpx 24rpx;
	background: rgba(240, 247, 255, 0.75);
}

.iv-media-item {
	position: relative;
	display: inline-block;
	width: 132rpx;
	height: 132rpx;
	margin-right: 14rpx;
	border-radius: 18rpx;
	overflow: hidden;
	border: 1rpx solid rgba(74, 134, 204, 0.2);
}

.iv-media-thumb {
	width: 132rpx;
	height: 132rpx;
	background: rgba(74, 134, 204, 0.06);
}

.iv-media-type {
	position: absolute;
	left: 8rpx;
	bottom: 8rpx;
	padding: 2rpx 10rpx;
	border-radius: 8rpx;
	background: rgba(0, 0, 0, 0.4);
	color: #ffffff;
}

.iv-media-del {
	position: absolute;
	top: 4rpx;
	right: 4rpx;
	width: 34rpx;
	height: 34rpx;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.45);
	display: flex;
	align-items: center;
	justify-content: center;
	color: #ffffff;
	font-size: 26rpx;
}

/* ========== 地点卡 ========== */
.iv-location-card {
	flex-shrink: 0;
	margin: 0 24rpx 10rpx;
	padding: 18rpx 22rpx;
	border-radius: 18rpx;
	border: 1rpx solid rgba(74, 134, 204, 0.25);
	background: #f5faff;
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.iv-location-main {
	display: flex;
	flex-direction: column;
	flex: 1;
	min-width: 0;
}

.iv-location-name {
	color: #1a3a5c;
}

.iv-location-address {
	color: rgba(74, 110, 156, 0.5);
	overflow: hidden;
	white-space: nowrap;
	text-overflow: ellipsis;
}

.iv-location-action {
	color: #2a96b8;
	flex-shrink: 0;
}

/* ========== 确认卡 ========== */
.iv-confirm {
	position: relative;
	z-index: 2;
	flex-shrink: 0;
	margin: 0 24rpx 12rpx;
	padding: 22rpx;
	border-radius: 24rpx;
	border: 1rpx solid rgba(74, 134, 204, 0.28);
	background: #ffffff;
	box-shadow: 0 -6rpx 32rpx rgba(74, 134, 204, 0.1);
}

.iv-confirm-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.iv-confirm-title {
	color: #1a3a5c;
}

.iv-confirm-close {
	width: 44rpx;
	height: 44rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	color: rgba(74, 110, 156, 0.55);
	font-size: 30rpx;
}

.iv-confirm-body {
	margin-top: 14rpx;
}

.iv-confirm-body-inner {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.iv-confirm-row {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
}

.iv-confirm-label {
	width: 64rpx;
	flex-shrink: 0;
	color: rgba(74, 110, 156, 0.5);
	padding-top: 4rpx;
}

.iv-confirm-value {
	color: #1a3a5c;
	flex: 1;
}

.iv-confirm-content {
	padding: 14rpx 16rpx;
	border-radius: 14rpx;
	background: #f5faff;
}

.iv-confirm-text {
	color: #2a4a6c;
	line-height: 1.7;
}

.iv-confirm-extra {
	color: rgba(74, 110, 156, 0.55);
}

.iv-confirm-disclaimer {
	margin-top: 6rpx;
	text-align: center;
	color: rgba(74, 110, 156, 0.38);
}

.iv-confirm-actions {
	margin-top: 18rpx;
	display: flex;
	gap: 16rpx;
}

.iv-btn {
	flex: 1;
	height: 72rpx;
	border-radius: 36rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.iv-btn-ghost {
	border: 1rpx solid rgba(74, 134, 204, 0.4);
	background: #ffffff;
	color: #3a6fa6;
}

.iv-btn-primary {
	background: linear-gradient(135deg, #4a86cc 0%, #6ba3e3 100%);
	color: #ffffff;
	box-shadow: 0 8rpx 22rpx rgba(74, 134, 204, 0.28);
}

/* ========== 底部声纹区 ========== */
.iv-voice-stage {
	position: relative;
	z-index: 2;
	flex-shrink: 0;
	padding: 24rpx 0 calc(24rpx + env(safe-area-inset-bottom));
	background: rgba(240, 247, 255, 0.96);
	border-top: 1rpx solid rgba(74, 134, 204, 0.15);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
}

.iv-partial {
	padding: 0 32rpx;
	max-width: 520rpx;
	color: rgba(46, 150, 184, 0.85);
	text-align: center;
}

/* ========== 声纹条容器（彻底无卡片感） ========== */
.iv-wave-stage {
	display: flex;
	flex-direction: column;
	align-items: center;
	padding: 12rpx 0;
}

/* ========== 密集双向柱子波形 ========== */
.iv-wave {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 120px;
}

.iv-wave-bar {
	display: inline-block;
	width: 3px;
	margin: 0 1px;
	min-height: 6px;
	max-height: 90px;
	border-radius: 2px;
	background: linear-gradient(180deg, #a0c5e8 0%, #6ba3e3 55%, #4a86cc 100%);
	transition: height 0.1s linear;
	flex-shrink: 0;
}

.iv-wave-stage.iv-wave-live .iv-wave-bar {
	background: linear-gradient(180deg, #a0e7ff 0%, #3ec8df 55%, #2a96b8 100%);
}

.iv-wave-stage.iv-wave-busy .iv-wave-bar {
	background: linear-gradient(180deg, #b0cce8 0%, #7a9ec4 55%, #5a83a8 100%);
}

.iv-voice-hint {
	color: rgba(74, 110, 156, 0.55);
	padding-bottom: 10rpx;
}

/* ========== 归属用户弹层 ========== */
.iv-mask {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	z-index: 300;
	background: rgba(0, 0, 0, 0.3);
	display: flex;
	align-items: flex-end;
}

.iv-sheet {
	width: 100%;
	max-height: 70vh;
	border-radius: 28rpx 28rpx 0 0;
	background: #ffffff;
	border-top: 1rpx solid rgba(74, 134, 204, 0.18);
	display: flex;
	flex-direction: column;
	padding-bottom: env(safe-area-inset-bottom);
}

.iv-sheet-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 26rpx 28rpx 20rpx;
	border-bottom: 1rpx solid rgba(74, 134, 204, 0.12);
}

.iv-sheet-title {
	color: #1a3a5c;
}

.iv-sheet-close {
	width: 48rpx;
	height: 48rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	color: rgba(74, 110, 156, 0.55);
	font-size: 32rpx;
}

.iv-sheet-scroll {
	max-height: 52vh;
	padding: 10rpx 0;
}

.iv-sheet-empty {
	padding: 56rpx 28rpx;
	text-align: center;
	color: rgba(74, 110, 156, 0.5);
}

.iv-owner-item {
	display: flex;
	align-items: center;
	padding: 20rpx 28rpx;
}

.iv-owner-active {
	background: rgba(62, 200, 223, 0.06);
}

.iv-owner-item-avatar {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: rgba(74, 134, 204, 0.08);
	flex-shrink: 0;
}

.iv-owner-item-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	margin-left: 16rpx;
}

.iv-owner-item-name {
	color: #1a3a5c;
}

.iv-owner-item-type {
	color: rgba(74, 110, 156, 0.5);
}

.iv-owner-check {
	color: #2a96b8;
	font-size: 30rpx;
	flex-shrink: 0;
}
/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.iv-page {
		width: 100%;
	}

	.iv-topbar {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.iv-list {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 8px;
		box-sizing: border-box;
	}

	.iv-bubble {
		max-width: 720px;
	}

	.iv-media-strip {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.iv-location-card {
		width: calc(100% - 64px);
		max-width: 960px;
		margin: 0 auto 10px;
		box-sizing: border-box;
	}

	.iv-confirm {
		width: calc(100% - 64px);
		max-width: 960px;
		margin: 0 auto 12px;
		box-sizing: border-box;
	}

	.iv-voice-stage {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		box-sizing: border-box;
	}

	.iv-mask {
		left: calc(max(0px, (100vw - 960px) / 2));
		right: calc(max(0px, (100vw - 960px) / 2));
	}

	.iv-sheet {
		width: 100%;
		max-width: 640px;
		margin: 0 auto;
		border-radius: 16px 16px 0 0;
	}
}
/* #endif */
</style>
