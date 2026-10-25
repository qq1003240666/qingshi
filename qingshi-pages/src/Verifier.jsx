import { useEffect, useRef, useState, useCallback } from 'react';

const SAMPLE_CAREER_DATA = JSON.stringify(
  {
    owner: {
      uid: 'demo_001',
      nickname: '张三',
      avatar_url: '',
      introduction: '这是一段测试简介',
      label: ['作家', '学者'],
      birthday: '1900-01-01',
      deathday: '1980-12-31',
      gender: 1,
    },
    events: [
      {
        event_id: 'evt_001',
        title: '出生',
        content: '生于浙江绍兴',
        start_date: '1900-01-01',
        end_date: '',
        is_phase_event: false,
        event_tag: 'record',
        location: '浙江绍兴',
        media_list: [],
      },
      {
        event_id: 'evt_002',
        title: '求学时期',
        content: '就读于北京大学',
        start_date: '1918-09-01',
        end_date: '1922-07-01',
        is_phase_event: true,
        event_tag: 'education',
        location: '北京',
        media_list: [],
      },
      {
        event_id: 'evt_003',
        title: '代表作发表',
        content: '发表代表作《示例作品》',
        start_date: '1935-05-01',
        end_date: '',
        is_phase_event: false,
        event_tag: 'achievement',
        location: '上海',
        media_list: [],
      },
    ],
    share_id: 'demo_share_001',
    homepage: {
      title: '测试主页',
      description: '这是一个用于沙箱预览的测试主页',
    },
  },
  null,
  2,
);

function classNames(...arr) {
  return arr.filter(Boolean).join(' ');
}

function logTime() {
  const d = new Date();
  return (
    d.getHours().toString().padStart(2, '0') +
    ':' +
    d.getMinutes().toString().padStart(2, '0') +
    ':' +
    d.getSeconds().toString().padStart(2, '0')
  );
}

export default function Verifier() {
  const iframeRef = useRef(null);
  const [localUrl, setLocalUrl] = useState('http://localhost:5173/');
  const [careerJson, setCareerJson] = useState(SAMPLE_CAREER_DATA);
  const [careerData, setCareerData] = useState(null);
  const [jsonError, setJsonError] = useState('');
  const [iframeKey, setIframeKey] = useState(0);
  const [status, setStatus] = useState('idle'); // idle | ready | error
  const [logs, setLogs] = useState([]);
  const [leftOpen, setLeftOpen] = useState(true);
  const [rightOpen, setRightOpen] = useState(true);
  const postedRef = useRef(false);
  const timersRef = useRef([]);

  useEffect(() => {
    return () => {
      timersRef.current.forEach((t) => clearTimeout(t));
    };
  }, []);

  const addLog = useCallback((msg, type) => {
    const time = logTime();
    setLogs((prev) => [...prev, { time, msg, type: type || 'info' }]);
  }, []);

  const clearLogs = useCallback(() => setLogs([]), []);

  const parseCareerJson = useCallback(() => {
    try {
      const parsed = JSON.parse(careerJson);
      setCareerData(parsed);
      setJsonError('');
      return parsed;
    } catch (e) {
      setJsonError('JSON 格式错误: ' + e.message);
      return null;
    }
  }, [careerJson]);

  const doPostInit = useCallback(
    (data) => {
      const w = iframeRef.current?.contentWindow;
      if (!w || !data) return;
      try {
        w.postMessage({ type: 'qingshi:init', data }, '*');
        addLog('postMessage 发送 qingshi:init 生涯数据', 'success');
      } catch (_) {
        addLog('postMessage 发送失败', 'error');
      }
    },
    [addLog],
  );

  const handleIframeLoad = useCallback(() => {
    postedRef.current = false;
    timersRef.current.forEach((t) => clearTimeout(t));
    timersRef.current = [];

    const data = careerData || parseCareerJson();
    if (!data) {
      addLog('iframe 加载完成，但生涯数据为空，跳过 postMessage', 'warn');
      return;
    }

    addLog('iframe 加载完成，开始发送生涯数据', 'info');
    postedRef.current = true;
    [0, 300, 1000, 3000].forEach((ms) => {
      timersRef.current.push(setTimeout(() => doPostInit(data), ms));
    });
  }, [careerData, parseCareerJson, doPostInit, addLog]);

  const handleUrlSubmit = useCallback(() => {
    if (!localUrl.trim()) return;
    addLog('加载远程 URL: ' + localUrl.trim(), 'info');
    setStatus('ready');
    setIframeKey((k) => k + 1);
    addLog('iframe 已设置 src，等待加载...', 'info');
    const data = parseCareerJson();
    if (data) {
      setTimeout(() => doPostInit(data), 500);
    }
  }, [localUrl, parseCareerJson, doPostInit, addLog]);

  const handleRefresh = useCallback(() => {
    if (status === 'ready') {
      addLog('手动刷新预览...', 'info');
      setIframeKey((k) => k + 1);
      const data = careerData || parseCareerJson();
      if (data) {
        setTimeout(() => doPostInit(data), 500);
      }
    }
  }, [status, careerData, parseCareerJson, doPostInit, addLog]);

  const handleApplySample = useCallback(() => {
    setCareerJson(SAMPLE_CAREER_DATA);
    setJsonError('');
    try {
      setCareerData(JSON.parse(SAMPLE_CAREER_DATA));
    } catch (_) {}
    addLog('已填入示例生涯数据', 'info');
  }, [addLog]);

  return (
    <div className="hv-viewport">
      {/* 顶部栏 */}
      <div className="ve-topbar">
        <div className="ve-topbar-left">
          <button
            className={classNames('ve-toggle-btn', leftOpen && 've-toggle-btn-active')}
            onClick={() => setLeftOpen(!leftOpen)}
            title="控制面板"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <rect x="1" y="2" width="14" height="2" rx="1" />
              <rect x="1" y="7" width="14" height="2" rx="1" />
              <rect x="1" y="12" width="14" height="2" rx="1" />
            </svg>
          </button>
          <span className="ve-topbar-title">沙箱预览验证</span>
        </div>
        <div className="ve-topbar-actions">
          <button
            className="ve-topbar-icon-btn"
            onClick={handleRefresh}
            disabled={status !== 'ready'}
            title="刷新"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M2 8a6 6 0 0 1 10.47-4M14 8a6 6 0 0 1-10.47 4" />
              <polyline points="10.5,1.5 14,4 10.5,6.5" />
              <polyline points="5.5,9.5 2,12 5.5,14.5" />
            </svg>
          </button>
          <button
            className={classNames('ve-topbar-icon-btn', rightOpen && 've-topbar-icon-btn-active')}
            onClick={() => setRightOpen(!rightOpen)}
            title="日志"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <rect x="2" y="2" width="12" height="12" rx="1.5" />
              <rect x="5" y="5" width="6" height="1" rx="0.5" />
              <rect x="5" y="8" width="6" height="1" rx="0.5" />
              <rect x="5" y="11" width="4" height="1" rx="0.5" />
            </svg>
          </button>
        </div>
      </div>

      <div className="ve-body">
        {/* 左侧控制面板 */}
        <div className={classNames('ve-left', !leftOpen && 've-left-closed')}>
          <div className="ve-left-scroll">
            {/* 使用说明 */}
            <details className="ve-guide">
              <summary className="ve-guide-summary">使用说明</summary>
              <div className="ve-guide-body">
                <ol>
                  <li>输入你的 <code>npm run dev</code> 本地地址（默认 <code>http://localhost:5173/</code>）</li>
                  <li>编辑 <b>模拟生涯数据</b>：模拟平台 <code>postMessage</code> 发送的真实数据</li>
                  <li>点击 <b>加载</b> 在沙箱中预览</li>
                  <li>确认无误后前往青史小程序上传发布</li>
                </ol>
              </div>
            </details>

            {/* URL 输入 */}
            <div className="ve-section">
              <div className="ve-url-row">
                <input
                  className="ve-url-input"
                  type="url"
                  placeholder="http://localhost:5173"
                  value={localUrl}
                  onChange={(e) => setLocalUrl(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleUrlSubmit()}
                />
                <button className="hv-btn hv-btn-primary hv-btn-sm" onClick={handleUrlSubmit}>
                  加载
                </button>
              </div>
            </div>

            {/* 生涯数据 */}
            <div className="ve-section">
              <div className="ve-section-header">
                <span className="ve-section-title">模拟生涯数据</span>
                <button className="hv-btn hv-btn-outline hv-btn-sm" onClick={handleApplySample}>
                  填入示例
                </button>
              </div>
              <textarea
                className="ve-career-textarea"
                value={careerJson}
                onChange={(e) => {
                  setCareerJson(e.target.value);
                  setJsonError('');
                }}
                onBlur={parseCareerJson}
                placeholder="粘贴 JSON 格式的生涯数据..."
                spellCheck={false}
              />
              {jsonError && <div className="ve-status ve-status-error">{jsonError}</div>}
              <div className="ve-career-hint">
                <code>{'{ type: "qingshi:init", data: { owner, events, share_id, homepage } }'}</code>
              </div>
            </div>
          </div>
        </div>

        {/* 中间预览区 */}
        <div className="ve-center">
          {status === 'idle' && (
            <div className="ve-preview-empty">输入本地 URL 后点击「加载」开始预览</div>
          )}
          {status === 'ready' && (
            <iframe
              key={'preview-' + iframeKey}
              ref={iframeRef}
              className="ve-iframe"
              src={localUrl.trim()}
              title="预览"
              sandbox="allow-scripts allow-forms allow-same-origin allow-popups"
              referrerPolicy="no-referrer"
              loading="eager"
              onLoad={handleIframeLoad}
            />
          )}
        </div>

        {/* 右侧日志栏 */}
        <div className={classNames('ve-right', !rightOpen && 've-right-closed')}>
          <div className="ve-right-header">
            <span className="ve-right-title">日志</span>
            <button className="ve-log-clear" onClick={clearLogs} title="清空日志">
              清空
            </button>
          </div>
          <div className="ve-log-list">
            {logs.length === 0 && (
              <div className="ve-log-empty">暂无日志</div>
            )}
            {logs.map((log, i) => (
              <div key={i} className={classNames('ve-log-item', 've-log-' + log.type)}>
                <span className="ve-log-time">{log.time}</span>
                <span className="ve-log-msg">{log.msg}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* 底部状态栏 */}
      <div className="ve-footer">
        <span className="ve-footer-status">
          {status === 'idle' && '等待操作'}
          {status === 'ready' && '预览中'}
        </span>
        <span>验证通过后可前往青史小程序上传发布</span>
      </div>
    </div>
  );
}