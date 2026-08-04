const PhoneMockup = ({ children, className = '' }) => {
  return (
    <div className={`relative mx-auto ${className}`} style={{ width: '364px' }}>
      {/* 手机外框 */}
      <div className="relative bg-qingshi-bg-dark rounded-[46px] p-2.5 shadow-2xl">
        {/* 屏幕 */}
        <div className="bg-white rounded-[36px] overflow-hidden" style={{ height: '728px' }}>
          {/* 状态栏 */}
          <div className="bg-qingshi-paper px-6 py-2 flex justify-between items-center text-xs text-qingshi-text">
            <span>9:41</span>
            <div className="flex gap-1">
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                <path d="M12 3C7.46 3 3.34 4.78.29 7.67c-.18.18-.29.43-.29.71 0 .28.11.53.29.71l11 11c.18.18.43.29.71.29s.53-.11.71-.29l11-11c.18-.18.29-.43.29-.71 0-.28-.11-.53-.29-.71C20.66 4.78 16.54 3 12 3z"/>
              </svg>
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                <path d="M17 4h-3V2h-4v2H7v18h10V4z"/>
              </svg>
            </div>
          </div>
          {/* 内容区 - 可滚动 */}
          <div className="overflow-y-auto" style={{ height: 'calc(728px - 36px)', scrollbarWidth: 'none' }}>
            {children || (
              <div className="flex items-center justify-center h-full text-qingshi-text/40 text-sm">
                操作截图占位
              </div>
            )}
          </div>
        </div>
        {/* 底部指示条 */}
        <div className="absolute bottom-2 left-1/2 -translate-x-1/2 w-36 h-1.5 bg-white/20 rounded-full" />
      </div>
      {/* 顶部刘海 */}
      <div className="absolute top-5 left-1/2 -translate-x-1/2 w-26 h-6 bg-qingshi-bg-dark rounded-b-2xl" />
    </div>
  );
};

export default PhoneMockup;