/**
 * AI 分身对话逻辑（组合式函数）
 *
 * 基于 ai.vue 的对话逻辑改造，主要差异：
 * 1. 对话接口从 /ai/chat 改为 /ai_avatar/chat，需传 avatar_id
 * 2. TTS 接口从 /ai/tts 改为 /ai_avatar/tts，payload 携带 avatar_id
 * 3. 不需要青灵助手那套 find_user / career_analysis / polish 等复杂动作分支
 * 4. 顶部展示分身头像+名称，所有 AI 消息头像也使用分身头像
 * 5. 清空历史与语音开关状态独立持久化（key 用 avatar:${avatarId}: 前缀）
 */

import { ref, nextTick, getCurrentInstance, computed, onUnmounted } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { APP_CONFIG } from '@/config/app'
import { useAsrVoice } from '@/composables/useAsrVoice'
import { useTtsPlayer } from '@/composables/useTtsPlayer'
import ttsFileCache from '@/utils/ttsFileCache.js'

export function useAvatarChat() {
	const instance = getCurrentInstance()
	const defaultAvatar = '/static/navigationbar/profile.png'

	// 分身信息（onLoad 拉取）
	const avatarInfo = ref({
		avatar_id: '',
		avatar_name: '',
		avatar_icon: '',
		target_uid: '',
		voice_status: '',
		greeting: '',
	})
	const targetUserInfo = ref({})

	const avatarDisplayIcon = computed(() => {
		return avatarInfo.value.avatar_icon
			|| targetUserInfo.value.avatar_display_url
			|| targetUserInfo.value.avatar
			|| defaultAvatar
	})

	const avatarDisplayName = computed(() => {
		return avatarInfo.value.avatar_name
			|| targetUserInfo.value.nickname
			|| 'AI分身'
	})

	// 当前用户头像（消息气泡用）
	const currentUserAvatar = computed(() => {
		const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
		if (!myUid) return defaultAvatar
		const allUserinfo = uni.getStorageSync(APP_CONFIG.storageKeys.allUserinfo) || {}
		const userInfo = allUserinfo[myUid]?.data || {}
		return userInfo.avatar_display_url || userInfo.avatar || userInfo.avatar_url || defaultAvatar
	})

	// ---------------------------
	// 语音回复（TTS）相关
	// ---------------------------
	// 复用 useTtsPlayer，但自定义接口为 /ai_avatar/tts，payload 携带 avatar_id
	const avatarIdRef = ref('')
	const { TTS_STATE, states: ttsStates, synthesize, play, stopCurrent, togglePlay, destroy: destroyTts } = useTtsPlayer({
		ttsEndpoint: '/ai_avatar/tts',
		buildTtsPayload: (text) => ({ avatar_id: avatarIdRef.value, text }),
	})

	const VOICE_ENABLED_KEY_PREFIX = 'avatar_ttsEnabled'
	function voiceEnabledKey() {
		return avatarIdRef.value ? `${VOICE_ENABLED_KEY_PREFIX}_${avatarIdRef.value}` : VOICE_ENABLED_KEY_PREFIX
	}
	const voiceEnabled = ref(false)

	function loadVoiceEnabledPref() {
		try {
			const v = uni.getStorageSync(voiceEnabledKey())
			if (v === '' || v === null || v === undefined) {
				voiceEnabled.value = false
			} else {
				voiceEnabled.value = !!v
			}
		} catch (_) {
			voiceEnabled.value = false
		}
	}
	function saveVoiceEnabledPref() {
		try { uni.setStorageSync(voiceEnabledKey(), voiceEnabled.value ? 1 : 0) } catch (_) {}
	}
	function toggleVoiceEnabled() {
		if (!voiceEnabled.value) {
			uni.showModal({
				title: '开启语音回复',
				content: '开启后，每次分身回复将以语音形式念出来。目前语音合成延迟较长，平均每句约需等待30秒，请耐心等待。你也可以在分身回复后，手动点击消息末尾的喇叭按钮获取语音。',
				confirmText: '开启',
				cancelText: '暂不',
				success: (res) => {
					if (res.confirm) {
						voiceEnabled.value = true
						saveVoiceEnabledPref()
						uni.showToast({ title: '语音回复已开启', icon: 'none', duration: 1200 })
					}
				},
			})
		} else {
			voiceEnabled.value = false
			saveVoiceEnabledPref()
			try { stopCurrent() } catch (_) {}
			uni.showToast({ title: '语音回复已关闭', icon: 'none', duration: 1200 })
		}
	}
	function handleTtsQuotaExhausted() {
		voiceEnabled.value = false
		try { stopCurrent() } catch (_) {}
		uni.showToast({ title: '语音合成额度用尽，已关闭语音回复', icon: 'none', duration: 2500 })
	}
	function getTtsState(audioId) {
		if (!audioId) return TTS_STATE.IDLE
		const s = ttsStates[audioId]
		return s ? s.state : TTS_STATE.IDLE
	}
	function handleSpeakerClick(item) {
		if (!item || !item.audioId) return
		togglePlay(item.audioId, item.content || '').catch((e) => {
			console.warn('[AvatarTTS] togglePlay 失败', e)
			uni.showToast({ title: '语音合成失败', icon: 'none' })
		})
	}
	function generateAudioId() {
		const ts = Date.now()
		const rand = Math.floor(Math.random() * 1e9).toString(36)
		return `ava_${ts}_${rand}`
	}
	function assignAudioIdForMessage(role, msg) {
		if (role !== 'ai') return ''
		const content = String(msg || '').trim()
		if (!content) return ''
		return generateAudioId()
	}
	function backfillAudioIdsForHistory(list) {
		if (!Array.isArray(list)) return
		list.forEach((item) => {
			if (item && item.role === 'ai' && !item.audioId) {
				item.audioId = generateAudioId()
			}
		})
	}
	function performCacheHousekeeping() {
		try {
			const activeIds = chatList.value
				.filter((m) => m && m.audioId)
				.map((m) => String(m.audioId))
			ttsFileCache.purgeOrphanAudios(activeIds)
			ttsFileCache.evictCapacity(ttsFileCache.CAPACITY_LIMIT_BYTES)
		} catch (e) {
			console.warn('[AvatarTTS] cache housekeeping 失败', e)
		}
	}

	// 聊天状态
	const chatList = ref([])
	const isListening = ref(false)
	const inputText = ref('')
	const scrollTop = ref(0)
	const isSending = ref(false)
	const defaultLoadingText = '分身正在思考...'
	const loadingText = ref(defaultLoadingText)

	// ASR 语音识别（复用青灵相同的逻辑）
	const {
		isRecording,
		recognizedText,
		recordingState,
		recordingStatusText,
		isConnecting,
		isRecognizing,
		handleTouchStart,
		handleTouchMove,
		handleTouchEnd,
		destroyAsr,
	} = useAsrVoice({
		debugTag: 'AVATAR-CHAT',
		isSending: () => isSending.value,
		onSend: (text) => {
			inputText.value = text
			sendText()
		},
		onAppend: (text) => {
			const combined = (inputText.value + ' ' + text).trim()
			if (combined.length > 200) {
				uni.showToast({ title: '追加后内容超过200字', icon: 'none' })
				return
			}
			inputText.value = combined
		},
	})

	// 滚动到底部
	function scrollToBottom() {
		const scroll = () => {
			uni.createSelectorQuery()
				.in(instance?.proxy || null)
				.select('.chat-list')
				.boundingClientRect((rect) => {
					if (rect && rect.height) {
						scrollTop.value = rect.height
					} else {
						scrollTop.value = 99999
					}
				})
				.exec()
		}
		nextTick(() => {
			scroll()
			setTimeout(scroll, 100)
			setTimeout(scroll, 300)
		})
	}

	function addMessage(role, content) {
		const audioId = assignAudioIdForMessage(role, content)
		const msg = {
			id: Date.now() + Math.random(),
			role,
			content,
			audioId,
		}
		chatList.value.push(msg)
		scrollToBottom()
		saveHistory()

		if (voiceEnabled.value && role === 'ai' && audioId && String(content || '').trim()) {
			play(audioId, content).catch((e) => {
				console.warn('[AvatarTTS] 自动播放失败', e)
			})
		}
		return msg
	}

	function historyStorageKey() {
		return `avatarChatHistory_${avatarIdRef.value}`
	}

	function loadHistory() {
		try {
			const saved = uni.getStorageSync(historyStorageKey())
			if (saved) {
				const parsed = JSON.parse(saved)
				if (Array.isArray(parsed) && parsed.length > 0) {
					const list = parsed.slice(-APP_CONFIG.aiHistoryMaxRounds * 2)
					backfillAudioIdsForHistory(list)
					chatList.value = list
					return
				}
			}
		} catch (e) {}
		const ownerName = targetUserInfo.value.nickname || avatarDisplayName.value
		const avatarPart = avatarInfo.value.avatar_name ? `我是「${avatarInfo.value.avatar_name}」，` : '我是'
		const customGreeting = String(avatarInfo.value.greeting || '').trim()
		const defaultGreeting = `你好，${avatarPart}${ownerName}的AI分身。你可以问我关于他的过往经历、性格爱好和生活故事，我会根据他记录的生涯内容，尽量使用他的性格语气来回应你。试试问我"你最喜欢什么"或"讲讲你最难忘的事"吧。`
		const welcome = [{
			id: 1,
			role: 'ai',
			content: customGreeting || defaultGreeting,
			audioId: generateAudioId(),
		}]
		chatList.value = welcome
		performCacheHousekeeping()
	}

	function saveHistory() {
		try {
			const maxItems = APP_CONFIG.aiHistoryMaxRounds * 2
			const toSave = chatList.value.slice(-maxItems)
			performCacheHousekeeping()
			const serializable = toSave.map((m) => ({
				id: m.id,
				role: m.role,
				content: m.content,
				audioId: m.audioId || '',
			}))
			uni.setStorageSync(historyStorageKey(), JSON.stringify(serializable))
		} catch (e) {}
	}

	function clearChatHistory() {
		uni.showModal({
			title: '清空聊天记录',
			content: '确定要清空当前所有聊天记录吗？（对应语音缓存也会一并清理）',
			confirmText: '清空',
			cancelText: '取消',
			success: (res) => {
				if (!res.confirm) return
				try {
					(chatList.value || []).forEach((m) => {
						if (m && m.audioId) ttsFileCache.removeAudio(m.audioId)
					})
				} catch (_) {}
				try { stopCurrent() } catch (_) {}
				uni.removeStorageSync(historyStorageKey())
				loadHistory()
				inputText.value = ''
				scrollToBottom()
			},
		})
	}

	function clearRecognizedText() {
		recognizedText.value = ''
	}

	// 发送文字
	async function sendText() {
		const text = inputText.value.trim()
		if (!text || isSending.value) return
		if (text.length > 200) {
			uni.showToast({ title: '输入内容不能超过200字', icon: 'none' })
			return
		}
		isSending.value = true
		inputText.value = ''
		addMessage('user', text)
		isListening.value = true

		// 组装历史
		const params = { avatar_id: avatarIdRef.value, message: text }
		if (chatList.value.length > 2) {
			const maxChars = APP_CONFIG.aiContextMaxChars
			const validItems = chatList.value.filter(item => item.role && item.content)
			const history = []
			let totalChars = 0
			for (let i = validItems.length - 1; i >= 0; i--) {
				const item = validItems[i]
				const contentLen = String(item.content || '').length
				if (totalChars + contentLen > maxChars) break
				history.unshift({ role: item.role, content: item.content })
				totalChars += contentLen
			}
			if (history.length > 0) params.history = history
		}

		try {
			loadingText.value = defaultLoadingText
			const response = await httpRequest('/ai_avatar/chat', params, { showErrorToast: false, timeout: 60000 })
			isListening.value = false
			loadingText.value = defaultLoadingText
			isSending.value = false
			if (response.code === 200 && response.data) {
				addMessage('ai', response.data.content || '抱歉，我没听懂')
			} else {
				addMessage('ai', response.message || '服务暂时不可用，请稍后再试')
			}
		} catch (error) {
			isListening.value = false
			loadingText.value = defaultLoadingText
			isSending.value = false
			addMessage('ai', '网络连接失败，请检查网络')
		}
	}

	// 拉取分身详情
	async function loadAvatarDetail(avatarId) {
		if (!avatarId) return
		try {
			const resp = await httpRequest('/ai_avatar/detail', { avatar_id: avatarId }, { method: 'GET', showErrorToast: false })
			if (resp.code === 200 && resp.data) {
				const d = resp.data
				avatarInfo.value = {
					avatar_id: String(d.avatar_id || '').trim(),
					avatar_name: String(d.avatar_name || '').trim(),
					avatar_icon: String(d.avatar_icon || '').trim(),
					target_uid: String(d.target_uid || '').trim(),
					voice_status: String(d.voice_status || '').trim(),
					greeting: String(d.greeting || '').trim(),
				}
				if (avatarInfo.value.target_uid) {
					const info = await getUserinfo(avatarInfo.value.target_uid)
					if (info && info.uid) {
						targetUserInfo.value = info
					}
				}
			}
		} catch (e) {
			// 静默
		}
	}

	function init(avatarId) {
		avatarIdRef.value = String(avatarId || '').trim()
		loadVoiceEnabledPref()
		performCacheHousekeeping()
		uni.$on('tts:quota-exhausted', handleTtsQuotaExhausted)
	}

	function onShowHook() {
		if (avatarIdRef.value) {
			loadHistory()
			nextTick(() => {
				setTimeout(scrollToBottom, 300)
			})
		}
	}

	function destroy() {
		destroyAsr()
		try { destroyTts() } catch (_) {}
		try { stopCurrent() } catch (_) {}
		uni.$off('tts:quota-exhausted', handleTtsQuotaExhausted)
	}

	return {
		// 状态
		avatarInfo,
		avatarDisplayIcon,
		avatarDisplayName,
		currentUserAvatar,
		chatList,
		isListening,
		inputText,
		scrollTop,
		isSending,
		loadingText,
		voiceEnabled,
		// TTS
		getTtsState,
		handleSpeakerClick,
		toggleVoiceEnabled,
		// ASR
		isRecording,
		recognizedText,
		recordingState,
		recordingStatusText,
		isConnecting,
		isRecognizing,
		handleTouchStart,
		handleTouchMove,
		handleTouchEnd,
		// 业务
		sendText,
		clearChatHistory,
		clearRecognizedText,
		loadAvatarDetail,
		init,
		onShowHook,
		destroy,
	}
}
