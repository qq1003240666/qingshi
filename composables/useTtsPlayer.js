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
import { httpRequest } from '@/utils/request.js'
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
    segIndex: 0,
    stopped: false,
  })

  // -------------------------------------------------------------------------
  // 合成
  // -------------------------------------------------------------------------
  async function synthesize(audioId, text, { force = false } = {}) {
    if (!audioId) return null
    const info = _ensure(audioId)

    if (!force) {
      // 已经缓存直接返回
      const cached = ttsFileCache.hasAudio(audioId)
      if (cached) {
        const segs = ttsFileCache.getAudioSegments(audioId) || []
        info.totalSegments = segs.length
        info.state = info.state === TTS_STATE.SYNTHESIZING ? TTS_STATE.IDLE : info.state
        return { fromCache: true, segments: segs }
      }
      // 正在合成则复用
      if (synthPromises.has(audioId)) {
        return synthPromises.get(audioId)
      }
    }

    info.state = TTS_STATE.SYNTHESIZING
    info.errorMsg = ''

    const promise = (async () => {
      try {
        const resp = await httpRequest(ttsEndpoint, buildTtsPayload(String(text || '')), {
          timeout: 120000, // 长文本合成可能比较慢，给 120s
          showErrorToast: false,
        })
        if (!resp || resp.code !== 200 || !resp.data) {
          const msg = (resp && resp.message) ? resp.message : '语音合成失败'
          info.state = TTS_STATE.ERROR
          info.errorMsg = msg
          // 识别额度用尽：直接持久化关闭语音开关，并通过全局事件通知 UI 刷新
          const errCode = resp && resp.data && resp.data.error_code
          if (errCode === 'tts_quota_exhausted' || msg === '语音合成额度用尽') {
            try {
              uni.setStorageSync('aiTtsVoiceEnabled', false)
              uni.$emit('tts:quota-exhausted', { message: msg, data: resp && resp.data })
            } catch (_) {}
          }
          throw new Error(msg)
        }
        const data = resp.data || {}
        const segsIn = Array.isArray(data.segments) ? data.segments : []
        const toSave = segsIn.map((seg) => ({
          index: typeof seg.index === 'number' ? seg.index : 0,
          base64: seg.audio,
          sizeBytes: Number(seg.size_bytes) || 0,
        }))
        const saved = ttsFileCache.saveAudioFiles(audioId, toSave)
        if (!saved.success) {
          info.state = TTS_STATE.ERROR
          info.errorMsg = '音频本地缓存失败'
          throw new Error(info.errorMsg)
        }
        info.totalSegments = saved.segments.length
        info.state = TTS_STATE.IDLE
        return { fromCache: false, segments: saved.segments }
      } catch (e) {
        if (info.state === TTS_STATE.SYNTHESIZING) {
          info.state = TTS_STATE.ERROR
          info.errorMsg = e && e.message ? e.message : '合成异常'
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

  function _playNext() {
    if (currentCtx.stopped) return
    const id = currentCtx.audioId
    const info = states[id]
    if (!info) { stopCurrent(); return }
    if (currentCtx.segIndex >= currentCtx.segments.length) {
      // 全部播完
      info.state = TTS_STATE.IDLE
      info.currentIndex = 0
      stopCurrent()
      return
    }
    info.currentIndex = currentCtx.segIndex
    const seg = currentCtx.segments[currentCtx.segIndex]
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
      currentCtx.segIndex += 1
      _playNext()
    })
    ctx.onError((err) => {
      console.warn('[TTS-Player] 播放段异常', err, id, currentCtx.segIndex)
      // 单段失败时跳过继续（不整体中断），若最后一段则结束
      currentCtx.segIndex += 1
      if (currentCtx.segIndex >= currentCtx.segments.length) {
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
          // 浏览器自动播放策略拦截：不算错误，仅置为暂停
          if (info.state === TTS_STATE.PLAYING) {
            info.state = TTS_STATE.PAUSED
          }
        })
      }
    } catch (e) {
      console.warn('[TTS-Player] ctx.play 抛出异常', e)
    }
  }

  async function play(audioId, text, { fromPause = false } = {}) {
    if (!audioId) return
    const info = _ensure(audioId)
    if (info.state === TTS_STATE.SYNTHESIZING) return // 合成中不重复启动

    // 1) 如果缓存中不存在，则先合成
    if (!ttsFileCache.hasAudio(audioId)) {
      info.state = TTS_STATE.SYNTHESIZING
      try {
        await synthesize(audioId, text)
      } catch (e) {
        // synthesize 内部已改 state 为 ERROR
        return
      }
    } else {
      // 刷新 lastUsedAt
      ttsFileCache.getAudioSegments(audioId)
    }

    // 此时缓存必有
    const segments = ttsFileCache.getAudioSegments(audioId) || []
    if (segments.length === 0) {
      info.state = TTS_STATE.ERROR
      info.errorMsg = '音频段为空'
      return
    }
    info.totalSegments = segments.length

    // 如果当前在播放其他 audioId，则按方案约定**不打断**；直接把新的排到自己的上下文
    stopCurrent()

    // 继续播放支持：暂停时从 currentIndex 继续
    let startIdx = 0
    if (fromPause && info.currentIndex > 0 && info.currentIndex < segments.length) {
      startIdx = info.currentIndex
    }
    currentCtx.audioId = audioId
    currentCtx.segments = segments
    currentCtx.segIndex = startIdx
    currentCtx.stopped = false
    info.state = TTS_STATE.PLAYING
    _playNext()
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
      } : { state: TTS_STATE.IDLE, currentIndex: 0, totalSegments: 0, errorMsg: '' }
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
