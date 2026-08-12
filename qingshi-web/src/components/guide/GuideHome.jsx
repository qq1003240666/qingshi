import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import ScrollReveal from './ScrollReveal';
import careerIcon from '../../assets/images/career-avtive.png';
import bookIcon from '../../assets/images/book-active.png';
import capsuleIcon from '../../assets/images/capsule.png';
import discoverIcon from '../../assets/images/discover-active.png';
import messageIcon from '../../assets/images/message-avtive.png';
import profileIcon from '../../assets/images/profile-active.png';

const modules = [
  {
    id: 'career',
    title: '生涯',
    description: '记录人生轨迹，20种标签分类，快速查找过往日记',
    icon: careerIcon,
    path: '/guide/career',
  },
  {
    id: 'tree',
    title: '族谱',
    description: '几代人共同协作，永久保留先辈经历，增强家族认同感',
    icon: bookIcon,
    path: '/guide/tree',
  },
  {
    id: 'capsule',
    title: '时光胶囊',
    description: '给未来写信，设定解锁时间，到时间才能打开',
    icon: capsuleIcon,
    path: '/guide/capsule',
  },
  {
    id: 'canvas',
    title: '无限画布',
    description: '公共画布分享故事，埋藏彩蛋，跨时代交流',
    icon: discoverIcon,
    path: '/guide/canvas',
  },
  {
    id: 'message',
    title: '消息中心',
    description: '系统通知、族谱审批、生涯同步请求管理',
    icon: messageIcon,
    path: '/guide/message',
  },
  {
    id: 'organization',
    title: '组织关系',
    description: '创建组织，管理成员关系，清晰呈现团队结构',
    icon: profileIcon,
    path: '/guide/organization',
  },
];

const GuideHome = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-paper-texture py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        {/* 标题区 */}
        <ScrollReveal>
          <div className="text-center mb-12">
            <h1 className="font-serif-cn text-4xl sm:text-5xl font-bold text-qingshi-text mb-4">
              使用说明
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl mx-auto">
              了解青史各模块功能，开启您的人生记录之旅
            </p>
          </div>
        </ScrollReveal>

        {/* 模块卡片网格 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {modules.map((module, index) => (
            <ScrollReveal key={module.id} delay={index * 0.1}>
              <motion.div
                whileHover={{ scale: 1.02, y: -4 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => navigate(module.path)}
                className="cursor-pointer group"
              >
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-lg hover:shadow-xl transition-all duration-300 border border-qingshi-primary/10 h-full">
                  {/* 图标 */}
                  <div className="w-14 h-14 rounded-xl bg-white flex items-center justify-center mb-4 group-hover:scale-110 transition-transform duration-300">
                    <img src={module.icon} alt={module.title} className="w-10 h-10 object-contain" />
                  </div>

                  {/* 标题 */}
                  <h3 className="font-serif-cn text-xl font-semibold text-qingshi-text mb-2">
                    {module.title}
                  </h3>

                  {/* 描述 */}
                  <p className="text-qingshi-text/70 text-sm leading-relaxed">
                    {module.description}
                  </p>

                  {/* 查看详情提示 */}
                  <div className="mt-4 flex items-center text-qingshi-primary text-sm font-medium opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                    <span>查看详细说明</span>
                    <svg className="w-4 h-4 ml-1 transform group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                    </svg>
                  </div>
                </div>
              </motion.div>
            </ScrollReveal>
          ))}
        </div>

        {/* 底部提示 */}
        <ScrollReveal delay={0.6}>
          <div className="mt-16 text-center">
            <p className="text-qingshi-text/50 text-sm">
              点击任意模块卡片查看详细使用说明
            </p>
          </div>
        </ScrollReveal>
      </div>
    </div>
  );
};

export default GuideHome;