import { computed, ref } from 'vue'
import { httpRequest } from '@/utils/request'
import { logInfo } from '@/utils/logger'
import { useContinuousAsr } from './useContinuousAsr'

// 访谈口述会话：负责「一段话是否说完」的判定、草稿拼接与监听闸门。
// 组件只负责渲染，判定与状态都收敛在这里，方便访谈页与助手面板共用。

const FILLER_ONLY_PATTERN = /^(?:嗯+|啊+|哦+|噢+|唉+|诶+|对|是|好|行|然后|那个|这个)[，,、。.\s]*$/
const FORCE_COMPLETE_CHARS = 400 // 草稿超过这个长度强制提交，避免一直不结束
const FORCE_COMPLETE_MS = 60000 // 单次口述超过 60 秒强制提交，防止内容丢失
const HINT_DELAY_MS = 600 // 提示语延迟播报，给用户继续说话的机会
const HINT_COOLDOWN_MS = 8000 // 同一提示 8 秒内不重复播

export function useInterviewSession(options = {}) {
	const {
		getRecentHistory,
		onComplete,
		onSpeakHint,
		onPhaseChange,
		debugTag = 'INTERVIEW_SESSION'
	} = options

	// phase: idle（空闲）/ merging（没说完，继续听）/ judging（判定中）/ complete（开始整理）
	const phase = ref('idle')
	const draftText = ref('')
	const judgeReason = ref('')

	const asr = useContinuousAsr({ debugTag, onUtterance: handleUtterance })
	const { isListening, volume, partialText } = asr

	let segmentCount = 0
	let firstSegmentAt = 0
	let judgeSeq = 0
	let lastHintAt = 0
	let hintTimer = null
	let destroyed = false

	const hasDraft = computed(() => draftText.value.trim().length > 0)
	const isJudging = computed(() => phase.value === 'judging')

	function setPhase(next) {
		if (phase.value === next) return
		phase.value = next
		if (typeof onPhaseChange === 'function') onPhaseChange(next)
	}

	function normalize(text) {
		return String(text || '').replace(/\s+/g, ' ').trim()
	}

	/** 合并两段口述：去 ASR 尾首重叠，缺标点时补逗号 */
	function mergeSegment(prev, next) {
		const head = normalize(prev)
		const tail = normalize(next)
		if (!head) return tail
		if (!tail) return head
		let incoming = tail
		const maxOverlap = Math.min(head.length, tail.length, 10)
		for (let size = maxOverlap; size >= 3; size -= 1) {
			if (head.slice(-size) === tail.slice(0, size)) {
				incoming = tail.slice(size)
				break
			}
		}
		if (!incoming) return head
		const needComma = !/[，,、；;：:。！？!?…—]$/.test(head)
		return `${head}${needComma ? '，' : ''}${incoming}`
	}

	function resetDraftState() {
		draftText.value = ''
		segmentCount = 0
		firstSegmentAt = 0
		clearTimeout(hintTimer)
		hintTimer = null
	}

	async function handleUtterance(payload) {
		if (destroyed) return
		const text = normalize(payload?.text)
		if (!text) return

		if (!firstSegmentAt) firstSegmentAt = Date.now()
		segmentCount += 1
		draftText.value = mergeSegment(draftText.value, text)
		setPhase('merging')

		const elapsed = Date.now() - firstSegmentAt
		if (draftText.value.length >= FORCE_COMPLETE_CHARS || elapsed >= FORCE_COMPLETE_MS) {
			await commitDraft('forced')
			return
		}
		// 整段只是语气词时不判定，继续等用户往下说
		if (FILLER_ONLY_PATTERN.test(draftText.value)) return
		await judgeDraft()
	}

	async function judgeDraft() {
		const text = normalize(draftText.value)
		if (!text) return
		const seq = judgeSeq + 1
		judgeSeq = seq
		setPhase('judging')

		const recent = typeof getRecentHistory === 'function' ? getRecentHistory(2) : []
		try {
			const response = await httpRequest('/ai/interview/utterance_check', {
				text,
				segment_count: segmentCount,
				elapsed_ms: firstSegmentAt ? Date.now() - firstSegmentAt : 0,
				recent: Array.isArray(recent) ? recent : []
			}, { showErrorToast: false, timeout: 5000 })

			// 判定期间用户又说了新的一段，这次结果作废，交给新的一段重新判定
			if (destroyed || seq !== judgeSeq) return

			const data = response?.data || {}
			judgeReason.value = String(data.reason || '')
			if (response?.code === 200 && String(data.status || '') === 'complete') {
				await commitDraft('model')
				return
			}

			setPhase('merging')
			const hint = normalize(data.hint)
			// 超时/异常不打扰用户，只保留草稿继续等
			if (hint && judgeReason.value !== 'timeout' && judgeReason.value !== 'error') {
				scheduleHint(hint)
			}
		} catch (error) {
			if (destroyed || seq !== judgeSeq) return
			judgeReason.value = 'network'
			setPhase('merging')
			logInfo(debugTag, 'utterance check failed', error)
		}
	}

	/** 提示语延迟播报：用户已开口就放弃，避免打断 */
	function scheduleHint(hint) {
		if (!isListening.value) return
		if (Date.now() - lastHintAt < HINT_COOLDOWN_MS) return
		clearTimeout(hintTimer)
		hintTimer = setTimeout(() => {
			hintTimer = null
			if (destroyed || !isListening.value) return
			if (Number(volume.value || 0) > 6) return
			lastHintAt = Date.now()
			if (typeof onSpeakHint === 'function') onSpeakHint(hint)
		}, HINT_DELAY_MS)
	}

	/** 提交草稿：先停录音，再把合并后的完整一段交给上层去分析 */
	async function commitDraft(reason = 'manual') {
		const text = normalize(draftText.value)
		if (!text) return
		judgeSeq += 1
		judgeReason.value = reason
		asr.pauseListening()
		setPhase('complete')
		resetDraftState()
		try {
			if (typeof onComplete === 'function') await onComplete(text)
		} catch (error) {
			logInfo(debugTag, 'commit draft failed', error)
		} finally {
			if (!destroyed) setPhase('idle')
		}
	}

	/** 用户手动点「我说完了，开始分析」 */
	function submitNow() {
		if (!hasDraft.value) return
		return commitDraft('manual')
	}

	function startListening() {
		if (destroyed) return
		asr.startListening()
	}

	/** keepDraft=true 用于暂停监听（切模式、关面板），草稿留到下次继续 */
	function stopListening(keepDraft = false) {
		judgeSeq += 1
		asr.stopListening()
		if (!keepDraft) resetDraftState()
		setPhase('idle')
	}

	function pause() {
		asr.pauseListening()
	}

	function resume() {
		asr.resumeListening()
	}

	function destroy() {
		destroyed = true
		judgeSeq += 1
		clearTimeout(hintTimer)
		hintTimer = null
		resetDraftState()
		asr.destroy()
	}

	return {
		phase,
		draftText,
		judgeReason,
		hasDraft,
		isJudging,
		isListening,
		volume,
		partialText,
		startListening,
		stopListening,
		pause,
		resume,
		submitNow,
		commitDraft,
		destroy
	}
}

export default useInterviewSession
