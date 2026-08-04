/**
 * 手机模拟器组件
 * 一个仿真iPhone边框，内部可放置截图，用于展示小程序界面
 * 边框样式用纯CSS实现，圆角、刘海、底部横条等细节
 *
 * @param {Object} props - 组件属性
 * @param {React.ReactNode} props.children - 子元素（通常是截图）
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.width - 手机宽度（像素）
 * @param {boolean} props.showNotch - 是否显示刘海
 */
export default function PhoneMockup({
  children,
  className = '',
  width = 280,
  showNotch = true,
}) {
  // 根据宽度计算高度（iPhone比例约为19.5:9）
  const height = Math.round(width * 2.16);

  return (
    <div
      className={`relative inline-block ${className}`}
      style={{ width, height }}
    >
      {/* 手机外框 */}
      <div
        className="absolute inset-0 bg-gray-900 rounded-[40px] shadow-2xl"
        style={{
          boxShadow: `
            0 0 0 2px #1a1a1a,
            0 0 0 4px #333,
            0 20px 40px rgba(0, 0, 0, 0.4)
          `,
        }}
      >
        {/* 侧边按钮 - 电源键 */}
        <div className="absolute right-[-3px] top-[80px] w-[3px] h-[40px] bg-gray-800 rounded-r-sm" />
        {/* 侧边按钮 - 音量+ */}
        <div className="absolute left-[-3px] top-[100px] w-[3px] h-[20px] bg-gray-800 rounded-l-sm" />
        {/* 侧边按钮 - 音量- */}
        <div className="absolute left-[-3px] top-[130px] w-[3px] h-[20px] bg-gray-800 rounded-l-sm" />
        {/* 静音开关 */}
        <div className="absolute left-[-3px] top-[70px] w-[3px] h-[12px] bg-gray-800 rounded-l-sm" />
      </div>

      {/* 屏幕容器 */}
      <div
        className="absolute bg-black rounded-[32px] overflow-hidden"
        style={{
          top: 8,
          left: 8,
          right: 8,
          bottom: 8,
        }}
      >
        {/* 刘海 */}
        {showNotch && (
          <div
            className="absolute top-0 left-1/2 -translate-x-1/2 bg-black z-20"
            style={{
              width: width * 0.35,
              height: 24,
              borderRadius: '0 0 16px 16px',
            }}
          >
            {/* 听筒 */}
            <div
              className="absolute top-[6px] left-1/2 -translate-x-1/2 bg-gray-900 rounded-full"
              style={{
                width: 40,
                height: 6,
              }}
            />
            {/* 前置摄像头 */}
            <div
              className="absolute top-[6px] right-[30%] bg-gray-800 rounded-full"
              style={{
                width: 8,
                height: 8,
              }}
            >
              <div className="absolute inset-[2px] bg-gray-700 rounded-full" />
            </div>
          </div>
        )}

        {/* 屏幕内容区域 */}
        <div className="absolute inset-0 bg-white">
          {children}
        </div>

        {/* 状态栏区域 */}
        <div
          className="absolute top-0 left-0 right-0 flex items-center justify-between px-6 z-10"
          style={{ height: 44 }}
        >
          <div className="text-black text-xs font-medium">9:41</div>
          <div className="flex items-center gap-1">
            {/* 信号强度 */}
            <div className="flex gap-[2px] items-end h-[12px]">
              <div className="w-[3px] h-[4px] bg-black rounded-sm" />
              <div className="w-[3px] h-[6px] bg-black rounded-sm" />
              <div className="w-[3px] h-[8px] bg-black rounded-sm" />
              <div className="w-[3px] h-[10px] bg-black rounded-sm" />
            </div>
            {/* WiFi */}
            <svg className="w-4 h-4" viewBox="0 0 24 24" fill="black">
              <path d="M12 18c1.1 0 2 .9 2 2s-.9 2-2 2-2-.9-2-2 .9-2 2-2zm5.2-5.2c.5.5.5 1.4 0 1.9-1.4 1.4-3.3 2.3-5.2 2.3s-3.8-.9-5.2-2.3c-.5-.5-.5-1.4 0-1.9s1.4-.5 1.9 0c.9.9 2.1 1.4 3.3 1.4s2.4-.5 3.3-1.4c.5-.5 1.4-.5 1.9 0zm3.5-3.5c.5.5.5 1.4 0 1.9-2.3 2.3-5.4 3.6-8.7 3.6s-6.4-1.3-8.7-3.6c-.5-.5-.5-1.4 0-1.9s1.4-.5 1.9 0c1.8 1.8 4.3 2.8 6.8 2.8s5-.9 6.8-2.8c.5-.5 1.4-.5 1.9 0z" />
            </svg>
            {/* 电池 */}
            <div className="flex items-center gap-1">
              <div className="relative w-[22px] h-[10px] border border-black rounded-sm">
                <div className="absolute inset-[1px] bg-black rounded-[1px]" style={{ width: '80%' }} />
              </div>
              <div className="w-[2px] h-[4px] bg-black rounded-r-sm" />
            </div>
          </div>
        </div>

        {/* 底部横条 */}
        <div
          className="absolute bottom-2 left-1/2 -translate-x-1/2 bg-white/50 rounded-full z-10"
          style={{
            width: width * 0.35,
            height: 4,
          }}
        />
      </div>
    </div>
  );
}