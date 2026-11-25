/**
 * AI 聊天 TTS 播放器（组合式函数）
 *
 * 提供给 AiFloatingAssistant / pages/ai/ai.vue 使用，功能：
 *   1. synthesize(audioId, text)  —— 调用后端 /ai/tts 合成语音并写入 ttsFileCache
 *      - 若缓存里已经存在对应 audioId 的音频段则跳过合成
 *      - 如果合成时已经存在「正在合成中的同 audioId Promise」，则复用（避免重复请求）
 *   2. play(audioId, text) —— 按 audioId 分段顺序播放（若未合成则自动合成），返回 Promise
 *   3. stopCurrent() —— 停止当前播放（重置播放上下文）
 *   4. ttsState(audioId) —— 返回 reactive 状态：idle / synthesizing / playing / paused
 *   5. togglePlay(audioId, text) —— 页面上的喇叭按钮点击时调用
 *   6. destroy() —— 组件卸载时清理音频上下文和事件监听
 *
 * 约定：
 *   - 每次 AI 消息（assistant 回复）都要生成**唯一的 audioId**（例如 `${uuid}_${timestamp}`）
 *   - 前端通过 uni.createInnerAudioContext 实现顺序播放，每段播完再切换下一段
 *   - 不做「新消息打断旧消息」机制，按方案 V4 两条回复互不打断
 */

import { ref, reactive, computed } from 'vue'
import { httpStreamRequest } from '@/utils/request.js'
import ttsFileCache from '@/utils/ttsFileCache.js'

/**
 * 音频状态字典（给 UI 四态用）
 *   idle          未播放 / 未合成（显示普通喇叭）
 *   synthesizing  合成中（转圈 loading，不可点暂停）
 *   playing       播放中（显示暂停图标）
 *   paused        已暂停（点击喇叭可继续播放，从最近的段号继续）
 *   error         失败（图标灰显）
 */
export const TTS_STATE = {
  IDLE: 'idle',
  SYNTHESIZING: 'synthesizing',
  PLAYING: 'playing',
  PAUSED: 'paused',
  ERROR: 'error',
}

export function useTtsPlayer(options = {}) {
  // --- 每条消息的状态字典 ---
  //   states[audioId] = {
  //      state: idle|synthesizing|playing|paused|error,
  //      totalSegments: number,
  //      currentIndex: number,  (下一段/当前段的 index)
  //      errorMsg: string,
  //   }
  const states = reactive(Object.create(null))

  // 可选配置：自定义 TTS 接口路径与 payload（供 AI 分身等场景复用）
  const ttsEndpoint = String(options.ttsEndpoint || '/ai/tts').trim()
  const buildTtsPayload = typeof options.buildTtsPayload === 'function'
    ? options.buildTtsPayload
    : (text) => ({ text })

  function _ensure(audioId) {
    if (!states[audioId]) {
      states[audioId] = {
        state: TTS_STATE.IDLE,
        totalSegments: 0,
        currentIndex: 0,
        errorMsg: '',
        failedSegments: [],
        synthesisDone: false,
      }
    }
    return states[audioId]
  }

  // 用于合成中合并去重
  const synthPromises = new Map() // audioId -> Promise

  // 当前播放上下文
  const currentCtx = reactive({
    audioId: '',
    ctx: null, // InnerAudioContext 实例
    segments: [], // [{ savedPath }]
    segIndex: 0, // 下一段的真实分段序号（允许中间有失败段）
    stopped: false,
    waiting: false,
  })

  // -------------------------------------------------------------------------
  // 合成
  // -------------------------------------------------------------------------
  async function synthesize(audioId, text, { force = false } = {}) {
    if (!audioId) return null
    const info = _ensure(audioId)
    const cached = ttsFileCache.getAudioInfo(audioId)

    if (cached) {
      info.totalSegments = cached.totalSegments
      info.failedSegments = cached.failedSegments.slice()
      info.synthesisDone = cached.complete
    } else {
      info.totalSegments = 0
      info.failedSegments = []
      info.synthesisDone = false
    }

    if (!force && cached && cached.complete && cached.segments.length > 0) {
      if (info.state === TTS_STATE.SYNTHESIZING) info.state = TTS_STATE.IDLE
      return { fromCache: true, segments: cached.segments }
    }
    if (synthPromises.has(audioId)) return synthPromises.get(audioId)

    const cachedIndexes = new Set((cached ? cached.segments : []).map((seg) => seg.index))
    let retryIndexes = null
    if (cached && cached.totalSegments > 0) {
      retryIndexes = []
      for (let index = 0; index < cached.totalSegments; index++) {
        if (force || !cachedIndexes.has(index)) retryIndexes.push(index)
      }
      if (retryIndexes.length === 0) {
        info.synthesisDone = true
        info.failedSegments = []
        ttsFileCache.updateAudioMeta(audioId, { complete: true, failedSegments: [] })
        return { fromCache: true, segments: cached.segments }
      }
    }

    if (info.state !== TTS_STATE.PLAYING && info.state !== TTS_STATE.PAUSED) {
      info.state = TTS_STATE.SYNTHESIZING
    }
    info.errorMsg = ''
    info.synthesisDone = false

    const promise = (async () => {
      const failed = new Set(info.failedSegments || [])
      let fatalEvent = null
      let receivedDone = false
      const syncFailed = () => {
        info.failedSegments = Array.from(failed).sort((a, b) => a - b)
        ttsFileCache.updateAudioMeta(audioId, {
          totalSegments: info.totalSegments,
          complete: false,
          failedSegments: info.failedSegments,
        })
      }
      const fail = (message, errorData = null) => {
        const latest = ttsFileCache.getAudioInfo(audioId)
        const segments = latest ? latest.segments : []
        const savedIndexes = new Set(segments.map((seg) => seg.index))
        if (info.totalSegments > 0) {
          for (let index = 0; index < info.totalSegments; index++) {
            if (!savedIndexes.has(index)) failed.add(index)
          }
        }
        info.synthesisDone = true
        syncFailed()
        info.errorMsg = segments.length > 0
          ? `${message}，成功分段已保留，点击喇叭可重试`
          : message
        if (info.state !== TTS_STATE.PLAYING && info.state !== TTS_STATE.PAUSED) {
          info.state = TTS_STATE.ERROR
        }
        const errCode = errorData && errorData.error_code
        if (errCode === 'tts_quota_exhausted' || message === '语音合成额度用尽') {
          try {
            uni.setStorageSync('aiTtsVoiceEnabled', false)
            uni.$emit('tts:quota-exhausted', { message, data: errorData })
          } catch (_) {}
        }
        _onSegmentsReady(audioId, segments)
        return new Error(message)
      }

      try {
        const payload = {
          ...buildTtsPayload(String(text || '')),
          stream: true,
        }
        if (retryIndexes !== null) payload.segment_indexes = retryIndexes
        const resp = await httpStreamRequest(ttsEndpoint, payload, {
          timeout: 600000,
          showErrorToast: false,
          onEvent: (event) => {
            if (!event || typeof event !== 'object') return
            if (event.type === 'start') {
              info.totalSegments = Number(event.total_segments) || info.totalSegments
              info.synthesisDone = false
              syncFailed()
              return
            }
            if (event.type === 'segment') {
              const index = Number(event.index)
              if (!Number.isInteger(index) || !event.audio) {
                if (Number.isInteger(index)) failed.add(index)
                syncFailed()
                return
              }
              const saved = ttsFileCache.saveAudioFiles(audioId, [{
                index,
                base64: event.audio,
                sizeBytes: Number(event.size_bytes) || 0,
              }], {
                totalSegments: info.totalSegments,
                complete: false,
                failedSegments: Array.from(failed),
              })
              if (!saved.success) {
                failed.add(index)
                syncFailed()
                return
              }
              failed.delete(index)
              info.totalSegments = Math.max(info.totalSegments, saved.segments.length)
              syncFailed()
              _onSegmentsReady(audioId, saved.segments)
              return
            }
            if (event.type === 'segment_error') {
              const index = Number(event.index)
              if (Number.isInteger(index)) failed.add(index)
              info.errorMsg = event.message || '部分语音合成失败'
              syncFailed()
              return
            }
            if (event.type === 'fatal') {
              fatalEvent = event
              return
            }
            if (event.type === 'done') {
              receivedDone = true
              info.totalSegments = Number(event.total_segments) || info.totalSegments
              ;(Array.isArray(event.failed_segments) ? event.failed_segments : []).forEach((index) => failed.add(Number(index)))
            }
          },
        })

        if (fatalEvent) {
          throw fail(fatalEvent.message || '语音合成失败', fatalEvent.data || null)
        }
        if (!resp || resp.code !== 200) {
          const message = resp && resp.message ? resp.message : '语音合成失败'
          throw fail(message, resp && resp.data)
        }
        if (!receivedDone) throw fail('语音合成响应中断')

        const latest = ttsFileCache.getAudioInfo(audioId)
        const segments = latest ? latest.segments : []
        const savedIndexes = new Set(segments.map((seg) => seg.index))
        for (let index = 0; index < info.totalSegments; index++) {
          if (!savedIndexes.has(index)) failed.add(index)
        }
        info.synthesisDone = true
        info.failedSegments = Array.from(failed).sort((a, b) => a - b)
        const complete = info.totalSegments > 0 && segments.length >= info.totalSegments && info.failedSegments.length === 0
        ttsFileCache.updateAudioMeta(audioId, {
          totalSegments: info.totalSegments,
          complete,
          failedSegments: info.failedSegments,
        })
        if (!complete) {
          info.errorMsg = `${info.failedSegments.length}段语音合成失败，点击喇叭可重试`
          if (info.state !== TTS_STATE.PLAYING && info.state !== TTS_STATE.PAUSED) info.state = TTS_STATE.ERROR
        } else {
          info.errorMsg = ''
          if (info.state === TTS_STATE.SYNTHESIZING) info.state = TTS_STATE.IDLE
        }
        _onSegmentsReady(audioId, segments)
        if (segments.length === 0 && info.failedSegments.length > 0) throw new Error(info.errorMsg)
        return { fromCache: false, segments, partial: !complete, failedSegments: info.failedSegments }
      } catch (e) {
        if (!info.synthesisDone) {
          const message = e && e.message ? e.message : '语音合成异常'
          throw fail(message)
        }
        throw e
      } finally {
        synthPromises.delete(audioId)
      }
    })()

    synthPromises.set(audioId, promise)
    return promise
  }

  // -------------------------------------------------------------------------
  // 播放控制
  // -------------------------------------------------------------------------
  function stopCurrent({ keepPauseState = false } = {}) {
    try {
      const ctx = currentCtx.ctx
      const id = currentCtx.audioId
      currentCtx.stopped = true
      if (ctx && typeof ctx.stop === 'function') {
        try { ctx.stop() } catch (_) {}
      }
      // 清理事件监听，避免累积
      if (ctx) {
        try {
          ctx.onEnded && ctx.onEnded(() => {})
          ctx.onError && ctx.onError(() => {})
        } catch (_) {}
      }
      currentCtx.ctx = null
      currentCtx.segments = []
      currentCtx.segIndex = 0
      currentCtx.waiting = false
      // 把对应状态设为暂停或闲置
      if (keepPauseState && id && states[id]) {
        if (states[id].state === TTS_STATE.PLAYING) states[id].state = TTS_STATE.PAUSED
      } else if (id && states[id] && states[id].state === TTS_STATE.PLAYING) {
        states[id].state = TTS_STATE.IDLE
        states[id].currentIndex = 0
      }
      currentCtx.audioId = ''
    } catch (e) {
      console.warn('[TTS-Player] stopCurrent error', e)
    }
  }

  function _createCtx() {
    if (typeof uni.createInnerAudioContext === 'function') {
      const c = uni.createInnerAudioContext()
      // 默认扬声器播放，无需特殊配置
      if (typeof c.obeyMuteSwitch === 'boolean') c.obeyMuteSwitch = false
      return c
    }
    // #ifdef H5
    try {
      // H5 兜底：返回一个可控制的 Audio 对象包装器
      return {
        _audio: null,
        src: '',
        _onEnded: null,
        _onError: null,
        play() {
          if (!this._audio) this._audio = new Audio()
          this._audio.src = this.src
          this._audio.onended = () => { this._onEnded && this._onEnded() }
          this._audio.onerror = (e) => { this._onError && this._onError(e) }
          return this._audio.play()
        },
        stop() {
          if (!this._audio) return
          try { this._audio.pause() } catch (_) {}
          this._audio.currentTime = 0
        },
        pause() {
          if (!this._audio) return
          try { this._audio.pause() } catch (_) {}
        },
        destroy() {
          if (!this._audio) return
          try { this._audio.pause() } catch (_) {}
          this._audio = null
        },
        onEnded(fn) { this._onEnded = fn },
        onError(fn) { this._onError = fn },
      }
    } catch (e) {
      return null
    }
    // #endif
  }

  function _onSegmentsReady(audioId, segments) {
    if (currentCtx.audioId !== audioId || currentCtx.stopped) return
    currentCtx.segments = Array.isArray(segments) ? segments : []
    const hasNext = currentCtx.segments.some((seg) => seg.index >= currentCtx.segIndex)
    if (currentCtx.waiting || (!currentCtx.ctx && hasNext)) {
      currentCtx.waiting = false
      states[audioId].state = TTS_STATE.PLAYING
      _playNext()
    }
  }

  function _playNext() {
    if (currentCtx.stopped) return
    const id = currentCtx.audioId
    const info = states[id]
    if (!info) { stopCurrent(); return }
    const seg = currentCtx.segments.find((item) => item.index >= currentCtx.segIndex)
    if (!seg) {
      // 流式合成仍在继续时等待下一段；收到新段或 done 后会再次唤醒。
      if (!info.synthesisDone || synthPromises.has(id)) {
        currentCtx.waiting = true
        info.state = TTS_STATE.PLAYING
        return
      }
      currentCtx.waiting = false
      info.currentIndex = 0
      if (info.failedSegments.length > 0) {
        info.state = TTS_STATE.ERROR
        if (!info.errorMsg) info.errorMsg = '部分语音合成失败，点击喇叭可重试'
      } else {
        info.state = TTS_STATE.IDLE
      }
      stopCurrent()
      return
    }
    currentCtx.waiting = false
    info.currentIndex = seg.index
    // 建一个新的 context 以避免小程序上偶发段间不播放的问题
    try { if (currentCtx.ctx && typeof currentCtx.ctx.destroy === 'function') currentCtx.ctx.destroy() } catch (_) {}
    const ctx = _createCtx()
    if (!ctx) {
      info.state = TTS_STATE.ERROR
      info.errorMsg = '当前环境不支持音频播放'
      return
    }
    currentCtx.ctx = ctx
    ctx.src = seg.savedPath
    ctx.onEnded(() => {
      if (currentCtx.stopped || currentCtx.audioId !== id) return
      currentCtx.segIndex = seg.index + 1
      _playNext()
    })
    ctx.onError((err) => {
      console.warn('[TTS-Player] 播放段异常', err, id, seg.index)
      currentCtx.segIndex = seg.index + 1
      const hasNext = currentCtx.segments.some((item) => item.index >= currentCtx.segIndex)
      if (!hasNext && info.synthesisDone) {
        info.state = TTS_STATE.ERROR
        info.errorMsg = (err && err.errMsg) ? err.errMsg : '音频播放异常'
        stopCurrent()
        return
      }
      _playNext()
    })
    try {
      const r = ctx.play()
      // H5 下 play 返回 Promise，可能被浏览器自动播放策略拦截
      if (r && typeof r.catch === 'function') {
        r.catch((err) => {
          console.warn('[TTS-Player] 自动播放被拦截或失败', err)
          if (info.state === TTS_STATE.PLAYING) info.state = TTS_STATE.PAUSED
        })
      }
    } catch (e) {
      console.warn('[TTS-Player] ctx.play 抛出异常', e)
    }
  }

  async function play(audioId, text, { fromPause = false } = {}) {
    if (!audioId) return
    const info = _ensure(audioId)
    if (info.state === TTS_STATE.SYNTHESIZING) return

    const cached = ttsFileCache.getAudioInfo(audioId)
    const cachedSegments = cached ? cached.segments : []
    const needsSynthesis = !cached || !cached.complete || cached.failedSegments.length > 0
    if (!needsSynthesis && cachedSegments.length === 0) {
      info.state = TTS_STATE.ERROR
      info.errorMsg = '音频段为空'
      return
    }

    stopCurrent()
    let startIdx = 0
    if (fromPause && info.currentIndex > 0 && (!cached || info.currentIndex < cached.totalSegments)) {
      startIdx = info.currentIndex
    }
    currentCtx.audioId = audioId
    currentCtx.segments = cachedSegments
    currentCtx.segIndex = startIdx
    currentCtx.stopped = false
    currentCtx.waiting = false
    info.totalSegments = cached ? cached.totalSegments : 0
    info.failedSegments = cached ? cached.failedSegments.slice() : []
    info.synthesisDone = cached ? cached.complete : false

    // 已有成功段时先播放，同时在后台补齐失败/缺失段。
    if (cachedSegments.length > 0) {
      info.state = TTS_STATE.PLAYING
      _playNext()
    } else if (needsSynthesis) {
      info.state = TTS_STATE.SYNTHESIZING
    }

    if (needsSynthesis) {
      try {
        await synthesize(audioId, text)
      } catch (e) {
        // synthesize 已保留成功段并设置可重试状态
        return
      }
    }

    const latest = ttsFileCache.getAudioInfo(audioId)
    const segments = latest ? latest.segments : []
    if (segments.length === 0) {
      info.state = TTS_STATE.ERROR
      if (!info.errorMsg) info.errorMsg = '音频段为空'
      return
    }
    if (currentCtx.audioId === audioId && !currentCtx.stopped) {
      currentCtx.segments = segments
      if (currentCtx.waiting || !currentCtx.ctx) {
        info.state = TTS_STATE.PLAYING
        _playNext()
      }
    }
  }

  function togglePlay(audioId, text) {
    if (!audioId) return Promise.resolve()
    const info = _ensure(audioId)
    if (info.state === TTS_STATE.PLAYING) {
      // 暂停：置为 PAUSED，并保留 currentIndex
      stopCurrent({ keepPauseState: true })
      info.state = TTS_STATE.PAUSED
      return Promise.resolve()
    }
    if (info.state === TTS_STATE.PAUSED) {
      return play(audioId, text, { fromPause: true })
    }
    if (info.state === TTS_STATE.SYNTHESIZING) {
      return Promise.resolve()
    }
    // idle / error：从 0 开始
    info.currentIndex = 0
    return play(audioId, text)
  }

  // 只读：获取一条消息当前状态（返回 computed-ref 给模板）
  function ttsState(audioId) {
    return computed(() => {
      const s = audioId && states[audioId]
      return s ? s.state : TTS_STATE.IDLE
    })
  }

  function ttsMeta(audioId) {
    return computed(() => {
      const s = audioId && states[audioId]
      return s ? {
        state: s.state,
        currentIndex: s.currentIndex,
        totalSegments: s.totalSegments,
        errorMsg: s.errorMsg,
        failedSegments: s.failedSegments,
        synthesisDone: s.synthesisDone,
      } : { state: TTS_STATE.IDLE, currentIndex: 0, totalSegments: 0, errorMsg: '', failedSegments: [], synthesisDone: false }
    })
  }

  function destroy() {
    stopCurrent()
    synthPromises.clear()
    try {
      Object.keys(states).forEach((k) => { delete states[k] })
    } catch (_) {}
  }

  return {
    TTS_STATE,
    states,
    ttsState,
    ttsMeta,
    synthesize,
    play,
    stopCurrent,
    togglePlay,
    destroy,
  }
}

export default useTtsPlayer
