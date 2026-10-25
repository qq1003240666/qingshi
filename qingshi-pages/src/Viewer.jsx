import { useEffect, useRef, useState, useMemo } from 'react';
import { API_BASE } from './config.js';

const REPORT_TYPES = [
  { value: 'porn', label: '色情低俗' },
  { value: 'violence', label: '暴力血腥' },
  { value: 'politics', label: '涉政敏感' },
  { value: 'fraud', label: '诈骗 / 虚假宣传' },
  { value: 'infringement', label: '侵犯他人权益（肖像/隐私/著作权等）' },
  { value: 'minor', label: '未成年人不良内容' },
  { value: 'other', label: '其他违规' },
];

function classNames(...arr) {
  return arr.filter(Boolean).join(' ');
}

// ============================================================
// 设备指纹：匿名举报无需登录，localStorage 持久化设备 ID 保证多次打开一致
// ============================================================
const DEVICE_ID_STORAGE_KEY = 'qingshi_homepage_device_id';
let cachedFingerprint = '';

function readCookieValue(key) {
  try {
    const pairs = (document.cookie || '').split(';');
    for (const pair of pairs) {
      const [name, ...rest] = pair.trim().split('=');
      if (name === key) return decodeURIComponent(rest.join('='));
    }
  } catch (_) {
    // cookie 不可用时忽略
  }
  return '';
}

function createDeviceId() {
  try {
    if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
      const bytes = new Uint8Array(16);
      crypto.getRandomValues(bytes);
      return Array.from(bytes).map((b) => b.toString(16).padStart(2, '0')).join('');
    }
  } catch (_) {
    // 退回时间戳随机串
  }
  const nav = typeof navigator !== 'undefined' ? navigator : {};
  const seed = `${Date.now()}|${Math.random()}|${nav.userAgent || ''}`;
  let hash = 0x811c9dc5;
  for (let i = 0; i < seed.length; i += 1) {
    hash = Math.imul(hash ^ seed.charCodeAt(i), 0x01000193) >>> 0;
  }
  return `${hash.toString(16).padStart(8, '0')}${Date.now().toString(16)}`;
}

function resolveDeviceId() {
  let deviceId = '';
  try {
    deviceId = localStorage.getItem(DEVICE_ID_STORAGE_KEY) || '';
  } catch (_) {
    deviceId = readCookieValue(DEVICE_ID_STORAGE_KEY);
  }
  if (/^[0-9a-zA-Z_-]{8,128}$/.test(deviceId)) return deviceId;
  const newDeviceId = createDeviceId();
  try {
    localStorage.setItem(DEVICE_ID_STORAGE_KEY, newDeviceId);
  } catch (_) {
    try {
      document.cookie = `${DEVICE_ID_STORAGE_KEY}=${newDeviceId}; path=/; max-age=31536000; SameSite=Lax`;
    } catch (_) {
      // 无持久化能力时退化为单次会话标识
    }
  }
  return newDeviceId;
}

function getReporterFingerprint() {
  if (!cachedFingerprint) cachedFingerprint = resolveDeviceId();
  return cachedFingerprint;
}

export default function Viewer() {
  const iframeRef = useRef(null);
  const postedRef = useRef(false);
  const timersRef = useRef([]);
  const loadCheckTimerRef = useRef(null);
  const receivedAckRef = useRef(false);

  /**
   * 解析主页入参，支持多种进入方式：
   *   1) 根路径：pages.iyouwc.cn/{homepage_id}
   *   2) 兼容旧路径：pages.iyouwc.cn/h/{homepage_id}
   *   3) query：?homepage_id=xxx / ?id=xxx / ?scene=xxx（小程序码透传）
   *   4) hash：#homepage_id=xxx
   */
  const homepage_id = useMemo(() => {
    if (typeof window === 'undefined') return '';
    const path = window.location.pathname || '';
    const parts = path.split('/').filter(Boolean);
    if (parts.length >= 1 && parts[0] !== 'h') return parts[0];
    if (parts.length >= 2 && parts[0] === 'h') return parts[1];

    const params = new URLSearchParams(window.location.search);
    let val = params.get('homepage_id') || params.get('id') || '';
    if (val) return val;
    const scene = params.get('scene');
    if (scene) { try { return decodeURIComponent(scene); } catch (_) { return scene; } }

    const hash = window.location.hash.replace(/^#/, '');
    if (!hash) return '';
    if (hash.indexOf('=') === -1) return hash.trim();
    for (const kv of hash.split('&')) {
      const idx = kv.indexOf('=');
      const k = idx === -1 ? '' : kv.slice(0, idx);
      const v = idx === -1 ? kv : kv.slice(idx + 1);
      if (['homepage_id', 'home_id', 'id', 'scene'].includes(k)) {
        try { return decodeURIComponent(v).trim(); } catch (_) { return v.trim(); }
      }
    }
    return '';
  }, []);

  // 管理员预览令牌：仅用于待审核主页预览，普通访问为空
  const preview_token = useMemo(() => {
    if (typeof window === 'undefined') return '';
    return new URLSearchParams(window.location.search).get('preview_token') || '';
  }, []);

  /**
   * 解析 query 控制参数（用于控制分享/举报按钮显隐）
   *   - hide_share=1   → 隐藏分享按钮
   *   - hide_report=1  → 隐藏举报按钮
   * 示例：pages.iyouwc.cn/xxx?hide_share=1&hide_report=1
   */
  const toolbarFlags = useMemo(() => {
    if (typeof window === 'undefined') return { hideShare: false, hideReport: false };
    const params = new URLSearchParams(window.location.search);
    const hideShare = params.get('hide_share') === '1' || params.get('hide_share') === 'true';
    const hideReport = params.get('hide_report') === '1' || params.get('hide_report') === 'true';
    return { hideShare, hideReport };
  }, []);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [homepage, setHomepage] = useState(null);
  const [careerData, setCareerData] = useState(null);

  const [reportOpen, setReportOpen] = useState(false);
  const [reportType, setReportType] = useState('');
  const [reportContent, setReportContent] = useState('');
  const [reportSubmitting, setReportSubmitting] = useState(false);
  const [reportTip, setReportTip] = useState(null);

  const [shareOpen, setShareOpen] = useState(false);

  useEffect(() => {
    return () => {
      timersRef.current.forEach((t) => clearTimeout(t));
      timersRef.current = [];
    };
  }, []);

  // 串行拉数据：get_published -> get_shared_career
  useEffect(() => {
    if (!homepage_id) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    setHomepage(null);
    setCareerData(null);
    postedRef.current = false;
    (async () => {
      let homepageData = null;
      try {
        const r = await fetch(`${API_BASE}/homepage/get_published`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ homepage_id, preview_token }),
        });
        const payload = await r.json();
        if (cancelled) return;
        if (payload.code !== 200 || !payload.data) {
          setError(payload.message || '主页不存在或未发布');
          setLoading(false);
          return;
        }
        homepageData = payload.data;
        setHomepage(homepageData);
      } catch (e) {
        if (!cancelled) { setError('网络异常，请稍后再试'); setLoading(false); }
        return;
      }

      const bindShareId = String(homepageData.bind_share_id || '').trim();
      const normalizeOwner = (raw) => {
        if (!raw || typeof raw !== 'object') return null;
        return {
          uid: String(raw.uid || ''),
          nickname: String(raw.nickname || ''),
          avatar_url: String(raw.avatar_url || ''),
          introduction: String(raw.introduction || ''),
          label: Array.isArray(raw.label) ? raw.label : [],
          birthday: String(raw.birthday || ''),
          deathday: String(raw.deathday || ''),
          gender: typeof raw.gender === 'number' ? raw.gender : 0,
        };
      };
      const normalizeEvents = (rawEvents) => {
        if (!Array.isArray(rawEvents)) return [];
        return rawEvents.map((evt) => {
          const rawMedia = evt.media_list || evt.mediaList || evt.media || [];
          let locationStr = '';
          if (typeof evt.location === 'string') locationStr = evt.location;
          else if (evt.location && typeof evt.location === 'object')
            locationStr = String(evt.location.name || evt.location.address || '').trim();
          return {
            event_id: String(evt.event_id || ''),
            title: String(evt.title || ''),
            content: String(evt.content || evt.description || ''),
            start_date: String(evt.start_date || evt.date || ''),
            end_date: String(evt.end_date || ''),
            is_phase_event: !!(evt.is_phase_event || evt.is_Stage),
            event_tag: String(evt.event_tag || evt.label || 'record'),
            location: locationStr,
            media_list: Array.isArray(rawMedia)
              ? rawMedia.filter(Boolean).map((m) => {
                  const ct = String(m.content_type || '').toLowerCase();
                  const mediaType = String(m.type || m.media_type || '').toLowerCase();
                  let type = 'image';
                  if (mediaType === 'video' || ct.startsWith('video')) type = 'video';
                  else if (mediaType === 'image' || ct.startsWith('image')) type = 'image';
                  return {
                    media_id: String(m.media_id || m.upload_file_id || ''),
                    url: String(m.url || ''),
                    type,
                    caption: String(m.caption || m.title || ''),
                  };
                })
              : [],
          };
        });
      };
      const buildCareerData = (ownerRaw, eventsRaw, shareId = '') => ({
        owner: normalizeOwner(ownerRaw),
        events: normalizeEvents(eventsRaw),
        share_id: shareId || bindShareId,
        homepage: {
          title: homepageData.title || '',
          description: homepageData.description || '',
        },
      });

      // 一次性拉取主页注入数据：所有者信息（含 OSS 头像）+ 分享事件
      try {
        const s = await fetch(`${API_BASE}/homepage/get_homepage_share_data`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ homepage_id, preview_token }),
        });
        const sp = await s.json();
        if (!cancelled && sp.code === 200 && sp.data) {
          setCareerData(buildCareerData(sp.data.owner, sp.data.events || [], sp.data.bind_share_id || ''));
        } else {
          setCareerData(buildCareerData(homepageData.owner, []));
        }
      } catch (_) {
        setCareerData(buildCareerData(homepageData.owner, []));
      }
      if (!cancelled) setLoading(false);
    })();
    return () => { cancelled = true; };
  }, [homepage_id, preview_token]);

  // entry_url / share_id 变化时重置探测
  useEffect(() => {
    postedRef.current = false;
    receivedAckRef.current = false;
    setLoadFailed(false);
    timersRef.current.forEach((t) => clearTimeout(t));
    timersRef.current = [];
    if (loadCheckTimerRef.current) { clearTimeout(loadCheckTimerRef.current); loadCheckTimerRef.current = null; }
  }, [homepage?.entry_url, careerData?.share_id]);

  // 监听 iframe 健康 ack
  useEffect(() => {
    function onMessage(ev) {
      try {
        const data = (ev && ev.data) || {};
        if (typeof data !== 'object') return;
        if (data.type === 'qingshi:alive' || data.type === 'qingshi:ready' || data.type === 'qingshi:init-reply') {
          receivedAckRef.current = true;
          if (loadCheckTimerRef.current) { clearTimeout(loadCheckTimerRef.current); loadCheckTimerRef.current = null; }
        }
      } catch (_) { /* ignore */ }
    }
    if (typeof window !== 'undefined') window.addEventListener('message', onMessage);
    return () => { if (typeof window !== 'undefined') window.removeEventListener('message', onMessage); };
  }, []);

  useEffect(() => {
    return () => { if (loadCheckTimerRef.current) clearTimeout(loadCheckTimerRef.current); };
  }, []);

  const doPostInit = () => {
    const w = iframeRef.current?.contentWindow;
    if (!w || !careerData) return;
    try { w.postMessage({ type: 'qingshi:init', data: careerData }, '*'); } catch (_) { /* ignore */ }
  };

  const postInitIfNeeded = () => {
    if (!careerData || !homepage?.entry_url) return;
    postedRef.current = true;
    [0, 300, 1000, 3000].forEach((ms) => {
      timersRef.current.push(setTimeout(doPostInit, ms));
    });
    const ping = () => {
      const w = iframeRef.current?.contentWindow;
      if (!w) return;
      try { w.postMessage({ type: 'qingshi:ping' }, '*'); } catch (_) { /* ignore */ }
    };
    [0, 500, 1500].forEach((ms) => timersRef.current.push(setTimeout(ping, ms)));
    if (loadCheckTimerRef.current) clearTimeout(loadCheckTimerRef.current);
    loadCheckTimerRef.current = setTimeout(() => {
      if (!receivedAckRef.current) setLoadFailed(true);
    }, 4500);
  };

  // 分享
  const shareTitle = homepage?.title ? `${homepage.title} - 青史个人主页` : '青史个人主页';
  const viewerUrl = useMemo(() => {
    if (typeof window === 'undefined') return `${import.meta.env.VITE_WEB_BASE || 'https://pages.iyouwc.cn'}/${homepage_id || ''}`;
    try {
      // 管理员预览地址含 preview_token，分享时剔除，避免令牌外泄
      const url = new URL(window.location.href);
      url.searchParams.delete('preview_token');
      return url.toString();
    } catch (_) {
      return window.location.href;
    }
  }, [homepage_id]);
  const webQrSrc = `https://api.qrserver.com/v1/create-qr-code/?size=360x360&margin=16&ecc=Q&data=${encodeURIComponent(viewerUrl)}`;


  async function copyViewerUrl() {
    try {
      await navigator.clipboard.writeText(viewerUrl);
      alert('网页访问链接已复制，可直接粘贴发送给好友。');
    } catch (_) {
      try {
        const textarea = document.createElement('textarea');
        textarea.value = viewerUrl;
        textarea.style.position = 'fixed';
        textarea.style.opacity = '0';
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        alert('网页访问链接已复制');
      } catch (e) {
        alert('复制失败，请手动复制：' + viewerUrl);
      }
    }
  }

  function handleShare() {
    setShareOpen(true);
  }

  // 举报
  function openReport() {
    setReportType(''); setReportContent(''); setReportTip(null); setReportOpen(true);
  }

  async function submitReport() {
    if (!reportType) { setReportTip({ type: 'error', message: '请先选择举报类型' }); return; }
    if (reportContent.length > 300) { setReportTip({ type: 'error', message: '补充说明不能超过 300 字' }); return; }
    setReportSubmitting(true); setReportTip(null);
    try {
      const reporterFingerprint = getReporterFingerprint();
      const token = (typeof localStorage !== 'undefined') ? (localStorage.getItem('qingshi_token') || '') : '';
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers.Authorization = `Bearer ${token}`;
      const r = await fetch(`${API_BASE}/homepage/report`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          homepage_id,
          report_type: reportType,
          report_content: reportContent,
          reporter_fingerprint: reporterFingerprint,
        }),
      });
      const payload = await r.json();
      if (payload.code === 200) {
        setReportTip({ type: 'success', message: payload.message || '举报提交成功，感谢您的反馈' });
        setTimeout(() => { setReportOpen(false); }, 1200);
      } else {
        setReportTip({ type: 'error', message: payload.message || '举报提交失败' });
      }
    } catch (_) {
      setReportTip({ type: 'error', message: '网络异常，请稍后再试' });
    } finally {
      setReportSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="hv-viewport">
        <div className="hv-center">
          <div className="hv-spinner" />
          <p className="hv-tip">加载中…</p>
        </div>
      </div>
    );
  }
  if (error || !homepage?.entry_url) {
    return (
      <div className="hv-viewport">
        <div className="hv-center">
          <div className="hv-error-card">
            <p className="hv-error-title">无法显示</p>
            <p className="hv-error-message">{error || '主页不存在或未发布'}</p>
            <button className="hv-btn hv-btn-primary" onClick={() => window.history.length > 1 ? window.history.back() : window.location.href = '/'}>
              返回
            </button>
          </div>
        </div>
      </div>
    );
  }
  if (loadFailed) {
    return (
      <div className="hv-viewport">
        <div className="hv-center">
          <div className="hv-error-card">
            <p className="hv-error-title">页面资源加载异常</p>
            <p className="hv-error-message">
              主页文件已发布，但网页的脚本 / 样式 / 图片等资源未能加载成功。
              <br />
              可能是上传时打包路径使用了绝对根路径，导致资源找不到。
              <br />
              请尝试重新上传 ZIP，或联系发布者确认页面文件完整性。
            </p>
            <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
              <button className="hv-btn hv-btn-outline" onClick={() => window.location.reload()}>重试</button>
              <button className="hv-btn hv-btn-primary" onClick={() => window.history.length > 1 ? window.history.back() : window.location.href = '/'}>返回</button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="hv-viewport">
      <iframe
        ref={iframeRef}
        className="hv-iframe"
        src={careerData && homepage.entry_url ? homepage.entry_url : undefined}
        title={homepage.title || '青史个人主页'}
        sandbox="allow-scripts allow-forms allow-same-origin allow-popups"
        referrerPolicy="no-referrer"
        loading="eager"
        onLoad={() => postInitIfNeeded()}
      />

      <div className="hv-toolbar">
        {!toolbarFlags.hideReport && (
          <button className="hv-toolbar-btn hv-toolbar-btn-ghost" onClick={openReport}>
            <span className="hv-toolbar-icon" aria-hidden>🚩</span>
            <span>举报</span>
          </button>
        )}
        {!toolbarFlags.hideShare && (
          <button className="hv-toolbar-btn hv-toolbar-btn-primary" onClick={handleShare}>
            <span className="hv-toolbar-icon" aria-hidden>↗</span>
            <span>分享</span>
          </button>
        )}
      </div>

      {shareOpen && (
        <div className="hv-modal-mask" onClick={() => setShareOpen(false)}>
          <div className="hv-modal hv-modal-share" onClick={(e) => e.stopPropagation()}>
            <div className="hv-modal-title">分享主页</div>
            <p className="hv-share-subtitle">
              {homepage?.title ? `${homepage.owner?.nickname || 'Ta'}的「${homepage.title}」` : '扫码打开个人主页'}
            </p>
            <div className="hv-qr-grid">
              <div className="hv-qr-card">
                <div className="hv-qr-card-title"><span className="hv-qr-card-icon" aria-hidden>🌐</span>网页访问</div>
                <div className="hv-qr-img-wrap">
                  <img className="hv-qr-img" src={webQrSrc} alt="网页访问二维码" crossOrigin="anonymous" loading="eager" onError={(e) => { e.currentTarget.style.opacity = '0.4'; }} />
                </div>
              </div>
            </div>
            <div className="hv-share-url-row">
              <input readOnly className="hv-share-url-input" value={viewerUrl} />
              <button className="hv-btn hv-btn-primary hv-btn-sm" onClick={copyViewerUrl}>复制链接</button>
            </div>
            <div className="hv-modal-actions hv-modal-actions-single">
              <button className="hv-btn hv-btn-outline hv-btn-block" onClick={() => setShareOpen(false)}>关闭</button>
            </div>
          </div>
        </div>
      )}

      {reportOpen && (
        <div className="hv-modal-mask" onClick={() => !reportSubmitting && setReportOpen(false)}>
          <div className="hv-modal" onClick={(e) => e.stopPropagation()}>
            <div className="hv-modal-title">举报此主页</div>
            <div className="hv-label">请选择举报类型 *</div>
            <div className="hv-report-types">
              {REPORT_TYPES.map((t) => (
                <div key={t.value} className={classNames('hv-report-type', reportType === t.value && 'hv-report-type-active')}
                  onClick={() => { setReportType(t.value); setReportTip(null); }}>
                  {t.label}
                </div>
              ))}
            </div>
            <div className="hv-label">补充说明（选填，≤ 300 字）</div>
            <textarea className="hv-textarea" value={reportContent} maxLength={300}
              placeholder="请描述具体违规情况，提供尽量详细的信息方便我们审核处理"
              onChange={(e) => setReportContent(e.target.value)} />
            <div className="hv-textarea-counter">{reportContent.length}/300</div>
            {reportTip && (<div className={classNames('hv-report-tip', reportTip.type)}>{reportTip.message}</div>)}
            <div className="hv-modal-actions">
              <button className="hv-btn hv-btn-outline" disabled={reportSubmitting} onClick={() => setReportOpen(false)}>取消</button>
              <button className={classNames('hv-btn hv-btn-primary', reportSubmitting && 'hv-btn-disabled')} disabled={reportSubmitting} onClick={submitReport}>
                {reportSubmitting ? '提交中…' : '提交举报'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
