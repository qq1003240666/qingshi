/**
 * TTS 本地文件缓存管理器
 *
 * 设计目标：
 * 1. 仅保存到前端 uni.saveFile 本地持久目录，后端不存储。
 * 2. 容量策略：累计大小超过 8MB 时按「最早最近一次使用时间」淘汰。
 * 3. 历史淘汰：超出 `aiHistoryMaxRounds`（默认 50 轮）的聊天记录对应的音频一并删除。
 * 4. 以 audioId（每条 AI 消息独立唯一）作为缓存主键；单个 audioId 可能包含多段音频段。
 *    每段保存为独立文件 `{audioId}_seg{index}.wav`。
 * 5. 元数据存储在 uni.setStorageSync 的 `tts_cache_index` 里，结构：
 *    {
 *      audioId: {
 *        id: audioId,
 *        createdAt: timestamp(ms),
 *        lastUsedAt: timestamp(ms),
 *        totalBytes: number,
 *        segments: [ { index, savedPath, sizeBytes } ]
 *      }
 *    }
 */

import { APP_CONFIG } from '@/config/app.js'

const INDEX_KEY = 'tts_cache_index'
// 保险起见按 8MB（不是 10MB），给小程序本地存储留出冗余空间
const CAPACITY_LIMIT_BYTES = 8 * 1024 * 1024
const HISTORY_MAX_ROUNDS = (APP_CONFIG && APP_CONFIG.aiHistoryMaxRounds) ? APP_CONFIG.aiHistoryMaxRounds : 50

/** 读取缓存索引（对象），失败返回空对象 */
function readIndex() {
  try {
    const data = uni.getStorageSync(INDEX_KEY)
    if (!data) return {}
    return (typeof data === 'string') ? JSON.parse(data || '{}') || {} : data
  } catch (e) {
    console.warn('[TTS-Cache] 读取索引失败', e)
    return {}
  }
}

/** 把索引写回本地存储 */
function writeIndex(index) {
  try {
    uni.setStorageSync(INDEX_KEY, index)
  } catch (e) {
    console.warn('[TTS-Cache] 写入索引失败', e)
  }
}

/** 计算当前已用容量（字节） */
export function getUsedBytes() {
  const index = readIndex()
  let total = 0
  Object.keys(index).forEach((k) => {
    total += (index[k] && index[k].totalBytes) ? index[k].totalBytes : 0
  })
  return total
}

/** 内部：安全移除一个已保存的文件（不再调用已废弃的 uni.removeSavedFile） */
function removeSavedFile(savedPath) {
  if (!savedPath) return
  try {
    const fs = uni.getFileSystemManager
      ? uni.getFileSystemManager()
      : (typeof wx !== 'undefined' && wx.getFileSystemManager ? wx.getFileSystemManager() : null)
    if (!fs) return
    if (typeof fs.removeSavedFileSync === 'function') {
      try { fs.removeSavedFileSync(savedPath) } catch (_) {}
    } else if (typeof fs.unlinkSync === 'function') {
      try { fs.unlinkSync(savedPath) } catch (_) {}
    }
  } catch (e) {
    // ignore
  }
}

/**
 * 删除指定 audioId 对应缓存，释放容量
 */
export function removeAudio(audioId) {
  if (!audioId) return 0
  const index = readIndex()
  const entry = index[audioId]
  if (!entry) return 0
  const freed = entry.totalBytes || 0
  ;(entry.segments || []).forEach((seg) => {
    removeSavedFile(seg.savedPath)
  })
  delete index[audioId]
  writeIndex(index)
  return freed
}

/**
 * 容量淘汰：按 lastUsedAt 从早到晚删除，直到使用量 <= 阈值
 * @returns 删除掉的条目数
 */
export function evictCapacity(overLimitBytes = CAPACITY_LIMIT_BYTES) {
  let index = readIndex()
  const entries = Object.keys(index)
    .map((k) => index[k])
    .filter(Boolean)
    .sort((a, b) => (a.lastUsedAt || 0) - (b.lastUsedAt || 0))
  let used = entries.reduce((sum, e) => sum + (e.totalBytes || 0), 0)
  let removed = 0
  for (let i = 0; i < entries.length && used > overLimitBytes; i++) {
    const e = entries[i]
    const freed = e.totalBytes || 0
    ;(e.segments || []).forEach((seg) => removeSavedFile(seg.savedPath))
    delete index[e.id]
    used -= freed
    removed++
  }
  if (removed > 0) writeIndex(index)
  return removed
}

/**
 * 历史淘汰：仅保留最近 N 个 audioId（N = aiHistoryMaxRounds），超出的从最早创建的开始删
 * @param activeAudioIds 当前仍被聊天历史引用的 audioId 列表；若提供则此列表内的都保留，其余按时间删
 * @returns 删除掉的条目数
 */
export function purgeOrphanAudios(activeAudioIds = []) {
  const index = readIndex()
  const ids = Object.keys(index)
  let removed = 0
  // 优先按传入的活跃 audioId 过滤，这些无论如何不删
  const activeSet = new Set((activeAudioIds || []).filter(Boolean))

  const candidates = ids
    .filter((id) => !activeSet.has(id))
    .map((id) => index[id])
    .filter(Boolean)
    .sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0))

  // 保留最后 HISTORY_MAX_ROUNDS 个非活跃条目（兜底避免快速淘汰）
  const keepFromInactive = Math.max(0, candidates.length > HISTORY_MAX_ROUNDS
    ? HISTORY_MAX_ROUNDS
    : candidates.length)
  const toDelete = candidates.slice(0, candidates.length - keepFromInactive)
  toDelete.forEach((e) => {
    const freed = e.totalBytes || 0
    ;(e.segments || []).forEach((seg) => removeSavedFile(seg.savedPath))
    delete index[e.id]
    removed++
    void freed
  })

  if (removed > 0) writeIndex(index)
  return removed
}

/**
 * 判断指定 audioId 是否已缓存
 */
export function hasAudio(audioId) {
  if (!audioId) return false
  const index = readIndex()
  const entry = index[audioId]
  return !!(entry && Array.isArray(entry.segments) && entry.segments.length > 0)
}

/** 获取缓存分段及完整性元数据；旧版没有 complete 字段时视为完整缓存。 */
export function getAudioInfo(audioId) {
  if (!audioId) return null
  const index = readIndex()
  const entry = index[audioId]
  if (!entry) return null
  entry.lastUsedAt = Date.now()
  writeIndex(index)
  const segments = (Array.isArray(entry.segments) ? entry.segments : [])
    .slice()
    .sort((a, b) => (a.index || 0) - (b.index || 0))
    .map((s) => ({
      index: s.index,
      savedPath: s.savedPath,
      sizeBytes: s.sizeBytes || 0,
    }))
  return {
    segments,
    totalSegments: Math.max(Number(entry.totalSegments) || 0, segments.length),
    complete: typeof entry.complete === 'boolean' ? entry.complete : true,
    failedSegments: Array.isArray(entry.failedSegments) ? entry.failedSegments.slice() : [],
  }
}

/** 更新流式缓存进度，不触碰已经保存成功的音频文件。 */
export function updateAudioMeta(audioId, meta = {}) {
  const index = readIndex()
  const entry = index[audioId]
  if (!entry) return false
  if (Number.isFinite(Number(meta.totalSegments))) {
    entry.totalSegments = Math.max(0, Number(meta.totalSegments))
  }
  if (typeof meta.complete === 'boolean') entry.complete = meta.complete
  if (Array.isArray(meta.failedSegments)) {
    entry.failedSegments = [...new Set(meta.failedSegments.map(Number).filter(Number.isInteger))].sort((a, b) => a - b)
  }
  entry.lastUsedAt = Date.now()
  writeIndex(index)
  return true
}

/**
 * 获取某 audioId 的全部缓存分段路径数组
 * 若命中会顺便更新 lastUsedAt
 */
export function getAudioSegments(audioId) {
  const info = getAudioInfo(audioId)
  return info && info.segments.length > 0 ? info.segments : null
}

/**
 * 保存多段音频到本地缓存。段数组中的每一项必须带有：
 *   - index:  序号（从 0 开始）
 *   - tempFilePath 或 base64: 其中之一即可；base64 会先写入临时文件再 saveFile
 *   - sizeBytes: 字节数
 * @returns { success, segments: [ {index, savedPath, sizeBytes} ], totalBytes }
 */
export function saveAudioFiles(audioId, segments, meta = {}) {
  if (!audioId || !Array.isArray(segments) || segments.length === 0) {
    return { success: false, segments: [], totalBytes: 0 }
  }
  const index = readIndex()
  const previous = index[audioId] || null
  const previousSegments = previous && Array.isArray(previous.segments) ? previous.segments : []

  const fs = uni.getFileSystemManager
    ? uni.getFileSystemManager()
    : (typeof wx !== 'undefined' && wx.getFileSystemManager ? wx.getFileSystemManager() : null)

  const savedSegs = []
  for (let i = 0; i < segments.length; i++) {
    const seg = segments[i] || {}
    const idx = typeof seg.index === 'number' ? seg.index : i
    const sizeBytes = seg.sizeBytes || 0
    let tempFilePath = seg.tempFilePath || ''

    // 优先传入临时路径；否则用 base64 写入一个临时 wav
    if (!tempFilePath && seg.base64) {
      const userDataPath = uni.env && uni.env.USER_DATA_PATH
      if (!fs || typeof fs.writeFileSync !== 'function' || !userDataPath) {
        // H5 等无本地文件系统的环境，直接使用 data URL 播放，避免访问小程序专有路径
        savedSegs.push({
          index: idx,
          savedPath: `data:audio/wav;base64,${seg.base64}`,
          sizeBytes,
        })
        continue
      }
      try {
        const tmp = `${userDataPath}/tts_${audioId}_seg${idx}_${Date.now()}.wav`
        fs.writeFileSync(tmp, seg.base64, 'base64')
        tempFilePath = tmp
      } catch (e) {
        console.warn('[TTS-Cache] base64 写入临时文件失败', e)
        continue
      }
    }

    if (!tempFilePath) continue
    try {
      // #ifdef MP-WEIXIN || MP-DOUYIN || APP-PLUS
      // uni.saveFileSync / wx.saveFile 已废弃，改用 FileSystemManager.saveFileSync
      const saved = (fs && typeof fs.saveFileSync === 'function')
        ? fs.saveFileSync(tempFilePath)
        : (typeof uni.saveFileSync === 'function' ? uni.saveFileSync(tempFilePath) : null)
      if (saved) {
        savedSegs.push({ index: idx, savedPath: saved, sizeBytes })
        try { if (fs && typeof fs.unlinkSync === 'function') fs.unlinkSync(tempFilePath) } catch (_) {}
        continue
      }
      // #endif
      savedSegs.push({ index: idx, savedPath: tempFilePath, sizeBytes })
    } catch (e) {
      console.warn('[TTS-Cache] 保存段失败', e, idx)
      savedSegs.push({ index: idx, savedPath: tempFilePath, sizeBytes })
    }
  }

  if (savedSegs.length === 0) {
    return { success: false, segments: previousSegments, totalBytes: previous ? previous.totalBytes || 0 : 0 }
  }

  // 按分段序号合并，成功段永远保留；只有同序号新段保存成功后才替换旧文件。
  const merged = new Map()
  previousSegments.forEach((seg) => merged.set(seg.index, seg))
  savedSegs.forEach((seg) => {
    const old = merged.get(seg.index)
    if (old && old.savedPath !== seg.savedPath) removeSavedFile(old.savedPath)
    merged.set(seg.index, seg)
  })
  const allSegments = Array.from(merged.values()).sort((a, b) => (a.index || 0) - (b.index || 0))
  const totalBytes = allSegments.reduce((sum, seg) => sum + (seg.sizeBytes || 0), 0)
  const now = Date.now()
  index[audioId] = {
    id: audioId,
    createdAt: previous ? previous.createdAt || now : now,
    lastUsedAt: now,
    totalBytes,
    segments: allSegments,
    totalSegments: Number.isFinite(Number(meta.totalSegments))
      ? Number(meta.totalSegments)
      : (previous && Number(previous.totalSegments)) || allSegments.length,
    complete: typeof meta.complete === 'boolean' ? meta.complete : true,
    failedSegments: Array.isArray(meta.failedSegments)
      ? meta.failedSegments.slice()
      : (previous && Array.isArray(previous.failedSegments) ? previous.failedSegments : []),
  }
  writeIndex(index)

  try { evictCapacity(CAPACITY_LIMIT_BYTES) } catch (_) {}
  return { success: true, segments: allSegments, totalBytes }
}

/**
 * 获取当前缓存概览：总数、已用容量等
 */
export function getCacheStats() {
  const index = readIndex()
  const ids = Object.keys(index)
  let used = 0
  ids.forEach((id) => { used += (index[id] && index[id].totalBytes) || 0 })
  return {
    count: ids.length,
    usedBytes: used,
    limitBytes: CAPACITY_LIMIT_BYTES,
    ratio: used / CAPACITY_LIMIT_BYTES,
  }
}

export default {
  INDEX_KEY,
  CAPACITY_LIMIT_BYTES,
  HISTORY_MAX_ROUNDS,
  getUsedBytes,
  hasAudio,
  getAudioInfo,
  getAudioSegments,
  updateAudioMeta,
  saveAudioFiles,
  removeAudio,
  evictCapacity,
  purgeOrphanAudios,
  getCacheStats,
}
