import { useRef } from 'react';
import { motion, useMotionValue, useSpring } from 'framer-motion';

/**
 * 磁吸按钮组件
 * 鼠标靠近时按钮被"吸引"的效果
 * 使用Framer Motion的useMotionValue和useSpring实现平滑的磁吸动画
 *
 * @param {Object} props - 组件属性
 * @param {React.ReactNode} props.children - 子元素
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.strength - 磁吸强度（像素）
 * @param {number} props.distance - 触发磁吸的距离（像素）
 * @param {Function} props.onClick - 点击事件处理函数
 */
export default function MagneticButton({
  children,
  className = '',
  strength = 20,
  distance = 100,
  onClick,
}) {
  const ref = useRef(null);

  // 鼠标偏移值
  const x = useMotionValue(0);
  const y = useMotionValue(0);

  // 使用spring实现平滑动画
  const springConfig = { stiffness: 150, damping: 15, mass: 0.1 };
  const springX = useSpring(x, springConfig);
  const springY = useSpring(y, springConfig);

  const handleMouseMove = (e) => {
    if (!ref.current) return;

    const rect = ref.current.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;

    const distX = e.clientX - centerX;
    const distY = e.clientY - centerY;
    const actualDistance = Math.sqrt(distX * distX + distY * distY);

    if (actualDistance < distance) {
      // 计算磁吸强度（距离越近，强度越大）
      const factor = 1 - actualDistance / distance;
      x.set(distX * factor * (strength / 100));
      y.set(distY * factor * (strength / 100));
    }
  };

  const handleMouseLeave = () => {
    x.set(0);
    y.set(0);
  };

  return (
    <motion.button
      ref={ref}
      className={`relative inline-flex items-center justify-center px-6 py-3
        bg-qingshi-primary text-white rounded-lg font-medium
        hover:bg-qingshi-dark transition-colors duration-300
        focus:outline-none focus:ring-2 focus:ring-qingshi-primary focus:ring-offset-2
        ${className}`}
      style={{
        x: springX,
        y: springY,
      }}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={onClick}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
    >
      {children}
    </motion.button>
  );
}