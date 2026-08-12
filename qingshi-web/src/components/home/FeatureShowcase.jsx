import { motion } from 'framer-motion';
import ScrollReveal from '../shared/ScrollReveal';
import careerIcon from '../../assets/images/career-avtive.png';
import bookIcon from '../../assets/images/book-active.png';
import capsuleIcon from '../../assets/images/capsule.png';
import profileIcon from '../../assets/images/profile-active.png';
import virtualIcon from '../../assets/images/virtual.png';
import discoverIcon from '../../assets/images/discover-active.png';

const features = [
  {
    icon: careerIcon,
    title: '生涯',
    subtitle: '记录人生轨迹',
    desc: '以时间轴形式记录人生中的重要时刻，支持按年/月/日历三种视图切换，20种事件标签分类管理，快速查找过往日记。',
    features: ['时间轴记录', '20种标签', 'AI智能筛选', '快速查找日记', '分享功能'],
    color: '#A67C52',
  },
  {
    icon: bookIcon,
    title: '族谱',
    subtitle: '传承家族血脉',
    desc: '绘制家族关系树，几代人共同协作记录家族历史，永久保留先辈经历，了解父辈与先祖的故事，传承家族文化，增强家族认同感与自豪感。',
    features: ['关系可视化', '多人协作', '成员管理', '永久保留', '家族认同感', '关联生涯故事'],
    color: '#8a4b2a',
  },
  {
    icon: capsuleIcon,
    title: '时光胶囊',
    subtitle: '封存记忆给未来',
    desc: '给未来的自己或他人写一封信，设定解锁时间，到时间才能打开查看。',
    features: ['定时解锁', '多媒体封存', '给他人留言', '隐私保护'],
    color: '#C8956C',
  },
  {
    icon: profileIcon,
    title: '组织管理',
    subtitle: '传承非血缘纽带',
    desc: '为非血缘关系绘制关系树，针对有历史传承的公司或技艺传承者提供专属历史保存功能。支持组织生涯记录，记录团队的成长故事与里程碑。可为每位成员打上身份标签，清晰标注角色与职责，让组织文化代代相传。',
    features: ['非遗传承', '公司历史记录', '组织关系树', '组织生涯记录', '成员身份标签', '团队协作', '文化传承'],
    color: '#5B8C5A',
  },
  {
    icon: virtualIcon,
    title: '虚拟用户管理',
    subtitle: '为无法注册的角色保留记忆',
    desc: '针对无法注册的特殊角色单独创建用户档案，记录并管理他们的人生故事。可用于纪念已故亲人、为宠物留下成长记录、构建小说人物的完整生平、刻画第二人格的发展轨迹，让每一个有意义的生命都拥有自己的故事。',
    features: ['已故亲人纪念', '宠物成长记录', '小说人物档案', '第二人格刻画', '独立生涯故事', '专属时间轴'],
    color: '#9B6B9E',
  },
  {
    icon: discoverIcon,
    title: '无限画布',
    subtitle: '连接时空的故事网络',
    desc: '所有人共同在一张公共画布上分享故事，打破信息茧房。你可以埋藏彩蛋、分享人生经历，让不同时代的人都能看到你的故事。',
    features: ['公共画布', '埋藏彩蛋', '分享故事', '跨时代交流', '打破信息茧房'],
    color: '#667eea',
  },
];

const FeatureCard = ({ feature, index }) => {
  return (
    <motion.div
      className="group relative"
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.6, delay: index * 0.15 }}
    >
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-qingshi-bg-dark/80 to-qingshi-bg-dark border border-qingshi-primary/20 p-8 h-full transition-all duration-500 hover:border-qingshi-accent/50 hover:shadow-2xl hover:shadow-qingshi-primary/20">
        {/* 背景光效 */}
        <div
          className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
          style={{
            background: `radial-gradient(circle at 50% 0%, ${feature.color}15 0%, transparent 60%)`,
          }}
        />

        {/* 顶部装饰线 */}
        <div
          className="absolute top-0 left-0 right-0 h-1 opacity-60 group-hover:opacity-100 transition-opacity"
          style={{ background: `linear-gradient(90deg, transparent, ${feature.color}, transparent)` }}
        />

        {/* 内容 */}
        <div className="relative z-10">
          {/* 图标 + 标题 */}
          <div className="flex items-center gap-4 mb-6">
            <div className="w-14 h-14 rounded-xl bg-white flex items-center justify-center overflow-hidden group-hover:scale-110 transition-transform duration-300">
              <img
                src={feature.icon}
                alt={feature.title}
                className="w-10 h-10 object-contain"
              />
            </div>
            <div>
              <h3 className="font-serif-cn text-2xl font-bold text-qingshi-text-light">
                {feature.title}
              </h3>
              <p className="text-qingshi-accent text-sm">{feature.subtitle}</p>
            </div>
          </div>

          {/* 描述 */}
          <p className="text-qingshi-text-light/70 text-base leading-relaxed mb-6">
            {feature.desc}
          </p>

          {/* 特性标签 */}
          <div className="flex flex-wrap gap-2">
            {feature.features.map((feat, i) => (
              <span
                key={i}
                className="px-3 py-1.5 rounded-lg bg-qingshi-primary/10 text-qingshi-text-light/80 text-sm border border-qingshi-primary/20 hover:border-qingshi-accent/50 hover:bg-qingshi-primary/20 transition-all duration-300"
              >
                {feat}
              </span>
            ))}
          </div>
        </div>

        {/* 右下角装饰 */}
        <div
          className="absolute -bottom-10 -right-10 w-32 h-32 rounded-full opacity-10 group-hover:opacity-20 transition-opacity duration-500"
          style={{ background: feature.color }}
        />
      </div>
    </motion.div>
  );
};

const FeatureShowcase = () => {
  return (
    <section className="min-h-screen bg-qingshi-bg-dark py-5 px-4 relative overflow-hidden">
      {/* 背景装饰 */}
      <div className="absolute inset-0 opacity-30">
        <div className="absolute top-20 left-10 w-64 h-64 rounded-full bg-qingshi-primary/10 blur-3xl" />
        <div className="absolute bottom-20 right-10 w-80 h-80 rounded-full bg-qingshi-accent/10 blur-3xl" />
      </div>

      <div className="max-w-7xl mx-auto relative z-10">
        {/* 标题区 */}
        <ScrollReveal>
          <div className="text-center mb-16">
            <h2 className="font-serif-cn text-4xl md:text-5xl lg:text-6xl font-bold text-qingshi-text-light mb-4 tracking-wide">
              核心功能
            </h2>
            <p className="text-qingshi-accent text-lg">记录人生，传承记忆，分享故事</p>
          </div>
        </ScrollReveal>

        {/* 功能卡片网格 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <FeatureCard key={index} feature={feature} index={index} />
          ))}
        </div>
      </div>
    </section>
  );
};

export default FeatureShowcase;