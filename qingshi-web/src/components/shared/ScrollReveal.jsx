import { motion } from 'framer-motion';

/**
 * 滚动渐显组件
 * 基于Framer Motion的motion.div，使用whileInView实现元素进入视口时的动画效果
 *
 * @param {Object} props - 组件属性
 * @param {React.ReactNode} props.children - 子元素
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.delay - 动画延迟时间（秒）
 * @param {string} props.direction - 动画方向 'up' | 'down' | 'left' | 'right'
 * @param {number} props.duration - 动画持续时间（秒）
 * @param {number} props.distance - 移动距离（像素）
 */
export default function ScrollReveal({
  children,
  className = '',
  delay = 0,
  direction = 'up',
  duration = 0.6,
  distance = 30,
}) {
  // 根据方向设置初始偏移
  const directionOffset = {
    up: { y: distance },
    down: { y: -distance },
    left: { x: distance },
    right: { x: -distance },
  };

  const initialOffset = directionOffset[direction] || { y: distance };

  return (
    <motion.div
      initial={{
        opacity: 0,
        ...initialOffset,
      }}
      whileInView={{
        opacity: 1,
        x: 0,
        y: 0,
      }}
      viewport={{ once: true, margin: '-50px' }}
      transition={{
        duration,
        delay,
        ease: [0.25, 0.1, 0.25, 1],
      }}
      className={className}
    >
      {children}
    </motion.div>
  );
}