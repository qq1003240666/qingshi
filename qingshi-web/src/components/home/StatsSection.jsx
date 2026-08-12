import { motion, useInView } from 'framer-motion';
import { useRef, useEffect, useState } from 'react';
import { Users, BookOpen, GitBranch, ImagePlus } from 'lucide-react';
import ScrollReveal from '../ui/ScrollReveal';

const API_BASE = import.meta.env.VITE_API_BASE || 'https://api.iyouwc.cn';

const AnimatedNumber = ({ value }) => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true });
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    if (isInView && value > 0) {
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

  return <span ref={ref}>{displayValue.toLocaleString()}</span>;
};

const statItems = [
  {
    key: 'user_count',
    icon: Users,
    label: '注册用户',
    desc: '已加入青史，开启记忆传承之旅',
    color: '#A67C52',
  },
  {
    key: 'career_event_count',
    icon: BookOpen,
    label: '生涯记录',
    desc: '段人生故事被认真记录，定格珍贵瞬间',
    color: '#C8956C',
  },
  {
    key: 'family_count',
    icon: GitBranch,
    label: '家庭档案',
    desc: '个家庭在此留存血脉与亲情的印记',
    color: '#8a4b2a',
  },
  {
    key: 'memory_count',
    icon: ImagePlus,
    label: '回忆片段',
    desc: '份照片与视频被永久封存，跨越时光',
    color: '#5B8C5A',
  },
];

const StatsSection = () => {
  const [stats, setStats] = useState({
    user_count: 0,
    career_event_count: 0,
    family_count: 0,
    memory_count: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/web/stats`)
      .then((res) => res.json())
      .then((data) => {
        if (data.code === 200 && data.data) {
          setStats(data.data);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="min-h-screen bg-paper-texture flex items-center justify-center py-20 px-4">
      <div className="max-w-6xl w-full">
        {/* 标题 */}
        <ScrollReveal>
          <div className="text-center mb-16">
            <h2 className="font-serif-cn text-4xl md:text-5xl lg:text-6xl font-bold text-qingshi-text mb-4 tracking-wide">
              数据见证传承
            </h2>
            <p className="text-qingshi-text/60 text-lg">
              每一个数字背后，都是一段被认真对待的人生
            </p>
          </div>
        </ScrollReveal>

        {/* 统计卡片 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {statItems.map((item, index) => {
            const Icon = item.icon;
            const value = stats[item.key] || 0;
            return (
              <ScrollReveal key={item.key} delay={index * 0.15}>
                <motion.div
                  className="relative overflow-hidden rounded-2xl bg-white/80 backdrop-blur-sm border border-qingshi-primary/15 p-8 h-full hover:shadow-xl transition-shadow duration-300"
                  whileHover={{ y: -6 }}
                  transition={{ duration: 0.3 }}
                >
                  {/* 顶部装饰线 */}
                  <div
                    className="absolute top-0 left-0 right-0 h-1 opacity-60"
                    style={{ background: `linear-gradient(90deg, transparent, ${item.color}, transparent)` }}
                  />

                  {/* 图标 */}
                  <div
                    className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
                    style={{ backgroundColor: `${item.color}15` }}
                  >
                    <Icon className="w-6 h-6" style={{ color: item.color }} />
                  </div>

                  {/* 数字 */}
                  <div className="mb-3">
                    {loading ? (
                      <span className="font-serif-cn text-4xl md:text-5xl font-bold text-qingshi-text/30">—</span>
                    ) : (
                      <span className="font-serif-cn text-4xl md:text-5xl font-bold text-qingshi-text">
                        <AnimatedNumber value={value} />
                      </span>
                    )}
                  </div>

                  {/* 标签 */}
                  <h3 className="font-serif-cn text-xl font-semibold text-qingshi-text mb-2">
                    {item.label}
                  </h3>

                  {/* 说明 */}
                  <p className="text-qingshi-text/50 text-sm leading-relaxed">
                    {item.desc}
                  </p>
                </motion.div>
              </ScrollReveal>
            );
          })}
        </div>

        {/* 底部标语 */}
        <ScrollReveal delay={0.6}>
          <div className="mt-16 text-center">
            <p className="font-serif-cn text-qingshi-text/40 text-base">
              数据持续增长中，每一份记录都是对时间的温柔抵抗
            </p>
          </div>
        </ScrollReveal>
      </div>
    </section>
  );
};

export default StatsSection;
