import { motion, useInView } from 'framer-motion';
import { useRef, useEffect, useState } from 'react';
import ScrollReveal from '../ui/ScrollReveal';

const AnimatedNumber = ({ value, suffix = '' }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    if (isInView) {
      const duration = 2000;
      const steps = 60;
      const stepDuration = duration / steps;
      const increment = value / steps;
      let current = 0;

      const timer = setInterval(() => {
        current += increment;
        if (current >= value) {
          setDisplayValue(value);
          clearInterval(timer);
        } else {
          setDisplayValue(Math.floor(current));
        }
      }, stepDuration);

      return () => clearInterval(timer);
    }
  }, [isInView, value]);

  return (
    <span ref={ref} className="font-serif-cn">
      {displayValue}
      {suffix}
    </span>
  );
};

const Highlights = () => {
  const highlights = [
    { number: 20, suffix: '种', label: '事件标签', desc: '涵盖人生各个维度' },
    { number: 100, suffix: '%', label: '永续数据存储', desc: '确保记忆永恒传承' },
    { number: 50, suffix: '+', label: '多人协作族谱', desc: '共同构建家族历史' },
  ];

  return (
    <section className="min-h-screen bg-qingshi-bg-dark flex items-center justify-center py-20 px-4">
      <div className="max-w-7xl w-full">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {highlights.map((item, index) => (
            <ScrollReveal key={index} delay={0.2 * index}>
              <motion.div
                className="text-center p-8 rounded-2xl bg-gradient-to-b from-qingshi-primary/10 to-transparent border border-qingshi-primary/20"
                whileHover={{ scale: 1.05 }}
                transition={{ duration: 0.3 }}
              >
                {/* 数字 */}
                <div className="mb-4">
                  <span className="font-serif-cn text-6xl md:text-7xl font-bold text-qingshi-accent">
                    <AnimatedNumber value={item.number} suffix={item.suffix} />
                  </span>
                </div>

                {/* 标签 */}
                <h3 className="font-serif-cn text-2xl font-bold text-qingshi-text-light mb-3">
                  {item.label}
                </h3>

                {/* 说明 */}
                <p className="text-qingshi-text-light/70 text-lg">{item.desc}</p>
              </motion.div>
            </ScrollReveal>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Highlights;