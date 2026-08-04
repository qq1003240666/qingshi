import { useMemo } from 'react';
import { motion } from 'framer-motion';

/**
 * 文字逐字显现组件
 * 接收一个字符串，逐字淡入显示
 * 每个字符用span包裹，使用Framer Motion的staggerChildren实现错开动画
 *
 * @param {Object} props - 组件属性
 * @param {string} props.text - 要显示的文字
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.delay - 动画延迟时间（秒）
 * @param {number} props.duration - 单个字符动画持续时间（秒）
 * @param {number} props.staggerDelay - 字符之间的延迟（秒）
 * @param {string} props.as - 容器元素类型
 */
export default function TextReveal({
  text,
  className = '',
  delay = 0,
  duration = 0.05,
  staggerDelay = 0.03,
  as = 'span',
}) {
  // 将文字拆分为字符数组
  const characters = useMemo(() => text.split(''), [text]);

  // 容器动画配置
  const containerVariants = {
    hidden: {},
    visible: {
      transition: {
        staggerChildren: staggerDelay,
        delayChildren: delay,
      },
    },
  };

  // 单个字符动画配置
  const charVariants = {
    hidden: {
      opacity: 0,
      y: 10,
    },
    visible: {
      opacity: 1,
      y: 0,
      transition: {
        duration,
        ease: [0.25, 0.1, 0.25, 1],
      },
    },
  };

  const Container = motion[as] || motion.span;

  return (
    <Container
      className={`inline-flex flex-wrap ${className}`}
      variants={containerVariants}
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true }}
    >
      {characters.map((char, index) => (
        <motion.span
          key={`${char}-${index}`}
          variants={charVariants}
          className="inline-block"
          style={{
            // 保留空格
            minWidth: char === ' ' ? '0.3em' : 'auto',
          }}
        >
          {char === ' ' ? '\u00A0' : char}
        </motion.span>
      ))}
    </Container>
  );
}