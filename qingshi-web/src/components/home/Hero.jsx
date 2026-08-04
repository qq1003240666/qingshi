import { motion, AnimatePresence } from 'framer-motion';
import { useState, useEffect, useMemo } from 'react';
import { ChevronDown } from 'lucide-react';
import TextReveal from '../ui/TextReveal';

const Hero = () => {
  const [particles, setParticles] = useState([]);

  // 生成金色粒子
  useEffect(() => {
    const particleCount = 25;
    const newParticles = Array.from({ length: particleCount }, (_, i) => ({
      id: i,
      x: Math.random() * 100,
      y: Math.random() * 100,
      size: Math.random() * 4 + 2,
      duration: Math.random() * 8 + 6,
      delay: Math.random() * 3,
    }));
    setParticles(newParticles);
  }, []);

  return (
    <section className="relative min-h-screen flex items-center justify-center overflow-hidden bg-qingshi-bg-dark">
      {/* 金色粒子背景 */}
      <div className="absolute inset-0 pointer-events-none">
        <AnimatePresence>
          {particles.map((particle) => (
            <motion.div
              key={particle.id}
              className="absolute rounded-full"
              style={{
                left: `${particle.x}%`,
                top: `${particle.y}%`,
                width: particle.size,
                height: particle.size,
                background: `radial-gradient(circle, rgba(200, 149, 108, 0.8) 0%, rgba(166, 124, 82, 0.4) 100%)`,
              }}
              initial={{
                opacity: 0,
                scale: 0,
                y: 0,
              }}
              animate={{
                opacity: [0.3, 0.8, 0.3],
                scale: [1, 1.5, 1],
                y: [0, -30, 0],
                x: [0, Math.random() * 20 - 10, 0],
              }}
              exit={{ opacity: 0 }}
              transition={{
                duration: particle.duration,
                delay: particle.delay,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
            />
          ))}
        </AnimatePresence>
      </div>

      {/* 主要内容 */}
      <div className="relative z-10 text-center px-4">
        {/* 大标题 */}
        <motion.h1
          className="font-serif-cn text-8xl md:text-9xl lg:text-[10rem] font-bold text-qingshi-text-light mb-8 tracking-widest"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5 }}
        >
          <TextReveal text="青史" delay={300} />
        </motion.h1>

        {/* 副标题 */}
        <motion.p
          className="font-serif-cn text-xl md:text-2xl lg:text-3xl text-qingshi-accent tracking-wide"
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.5, duration: 0.8 }}
        >
          每个人的一生，都值得被认真记录
        </motion.p>
      </div>

      {/* 底部滚动提示 */}
      <motion.div
        className="absolute bottom-12 left-1/2 transform -translate-x-1/2"
        animate={{
          y: [0, 10, 0],
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      >
        <ChevronDown className="w-8 h-8 text-qingshi-accent opacity-60" />
      </motion.div>
    </section>
  );
};

export default Hero;