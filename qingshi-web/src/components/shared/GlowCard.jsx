import { useState } from 'react';
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion';

/**
 * 发光卡片组件
 * 带鼠标跟随倾斜效果和光泽反射
 * 使用Framer Motion实现鼠标位置追踪，卡片根据鼠标位置进行3D倾斜
 *
 * @param {Object} props - 组件属性
 * @param {React.ReactNode} props.children - 子元素
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.intensity - 倾斜强度（度数）
 */
export default function GlowCard({ children, className = '', intensity = 15 }) {
  const [isHovered, setIsHovered] = useState(false);

  // 鼠标位置
  const mouseX = useMotionValue(0);
  const mouseY = useMotionValue(0);

  // 使用spring实现平滑动画
  const springConfig = { stiffness: 300, damping: 30 };
  const rotateX = useSpring(useTransform(mouseY, [-0.5, 0.5], [intensity, -intensity]), springConfig);
  const rotateY = useSpring(useTransform(mouseX, [-0.5, 0.5], [-intensity, intensity]), springConfig);

  // 光泽层位置
  const glareX = useTransform(mouseX, [-0.5, 0.5], ['0%', '100%']);
  const glareY = useTransform(mouseY, [-0.5, 0.5], ['0%', '100%']);

  const handleMouseMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    const x = (e.clientX - centerX) / rect.width;
    const y = (e.clientY - centerY) / rect.height;
    mouseX.set(x);
    mouseY.set(y);
  };

  const handleMouseLeave = () => {
    setIsHovered(false);
    mouseX.set(0);
    mouseY.set(0);
  };

  return (
    <motion.div
      className={`relative ${className}`}
      style={{
        perspective: 1000,
      }}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={handleMouseLeave}
    >
      <motion.div
        className="relative w-full h-full bg-qingshi-paper rounded-2xl overflow-hidden shadow-lg border border-qingshi-primary/20"
        style={{
          rotateX,
          rotateY,
          transformStyle: 'preserve-3d',
        }}
      >
        {/* 内容区域 */}
        <div className="relative z-10 p-6">{children}</div>

        {/* 光泽层 */}
        <motion.div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(circle at ${isHovered ? glareX : '50%'} ${isHovered ? glareY : '50%'}, rgba(166, 124, 82, 0.15) 0%, transparent 60%)`,
          }}
        />

        {/* 边框发光效果 */}
        <motion.div
          className="absolute inset-0 rounded-2xl pointer-events-none"
          style={{
            boxShadow: isHovered
              ? '0 0 30px rgba(166, 124, 82, 0.3), inset 0 0 20px rgba(166, 124, 82, 0.1)'
              : 'none',
          }}
        />
      </motion.div>
    </motion.div>
  );
}