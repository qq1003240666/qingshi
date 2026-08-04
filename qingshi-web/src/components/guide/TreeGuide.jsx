import { motion } from 'framer-motion';
import { useInView } from 'framer-motion';
import { useRef, useState } from 'react';
import { ArrowLeft, Eye, Sparkles, Edit, UserPlus, Shield } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';
import PhoneMockup from './PhoneMockup';
import TreeDemo from './TreeDemo';

const steps = [
  {
    id: 1,
    icon: Eye,
    title: '预览族谱',
    description: '查看家族关系树状图',
    detail: '以树状图直观展示家族血脉传承，了解父辈与先祖的故事，增强家族认同感。',
  },
  {
    id: 2,
    icon: Sparkles,
    title: '可操作菜单',
    description: '发现隐藏的互动功能',
    detail: '在族谱中隐藏了可操作菜单，等待你探索发现。',
  },
  {
    id: 3,
    icon: Edit,
    title: '修改家庭关系',
    description: '编辑成员之间的亲属关系',
    detail: '点击成员节点，可以修改其家庭关系，包括父子、配偶、兄弟姐妹等。',
  },
  {
    id: 4,
    icon: UserPlus,
    title: '添加用户',
    description: '录入新的家庭成员',
    detail: '支持两种添加方式：添加小程序已注册用户，或添加临时成员（针对无法注册、非现实存在、已故的用户）。',
  },
  {
    id: 5,
    icon: Shield,
    title: '隐私设置',
    description: '控制成员信息可见范围',
    detail: '设置成员信息的隐私级别，保护敏感信息不被未授权用户查看。',
  },
];

const TreeGuide = () => {
  const navigate = useNavigate();
  const [activeStep, setActiveStep] = useState(0);
  const timelineRef = useRef(null);
  const isInView = useInView(timelineRef, { once: true, margin: '-100px' });

  return (
    <div className="min-h-screen bg-paper-texture py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        {/* 返回按钮 */}
        <ScrollReveal>
          <button
            onClick={() => navigate('/guide')}
            className="flex items-center gap-2 text-qingshi-primary hover:text-qingshi-dark transition-colors mb-8"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>返回使用说明</span>
          </button>
        </ScrollReveal>

        {/* 标题区 */}
        <ScrollReveal delay={0.1}>
          <div className="mb-12">
            <h1 className="font-serif-cn text-4xl sm:text-5xl font-bold text-qingshi-text mb-4">
              族谱模块
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              构建家族关系网络，传承血脉记忆，让家族历史永续流传
            </p>
          </div>
        </ScrollReveal>

        {/* 主要内容区 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
          {/* 左侧时间轴 */}
          <div ref={timelineRef} className="relative">
            <ScrollReveal>
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gradient-to-b from-green-500 via-emerald-500 to-green-500/20" />
            </ScrollReveal>

            <div className="space-y-8">
              {steps.map((step, index) => {
                const Icon = step.icon;
                const isCompleted = activeStep > index;
                const isCurrent = activeStep === index;

                return (
                  <motion.div
                    key={step.id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={isInView ? { opacity: 1, x: 0 } : { opacity: 0, x: -20 }}
                    transition={{ delay: index * 0.15, duration: 0.5 }}
                    onClick={() => setActiveStep(index)}
                    className={`relative pl-12 cursor-pointer group ${
                      isCurrent ? 'opacity-100' : isCompleted ? 'opacity-80' : 'opacity-60'
                    }`}
                  >
                    {/* 时间轴节点 */}
                    <div
                      className={`absolute left-0 w-8 h-8 rounded-full flex items-center justify-center transition-all duration-300 ${
                        isCurrent
                          ? 'bg-green-600 scale-125 shadow-lg'
                          : isCompleted
                          ? 'bg-green-500'
                          : 'bg-white border-2 border-green-500'
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 ${
                          isCurrent || isCompleted ? 'text-white' : 'text-green-600'
                        }`}
                      />
                    </div>

                    {/* 内容卡片 */}
                    <div
                      className={`bg-white/80 backdrop-blur-sm rounded-xl p-5 shadow-md transition-all duration-300 border ${
                        isCurrent ? 'border-green-500 shadow-lg' : 'border-transparent group-hover:border-green-500/30'
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-green-100 text-green-700">
                          步骤 {step.id}
                        </span>
                        <h3 className="font-serif-cn font-semibold text-qingshi-text">
                          {step.title}
                        </h3>
                      </div>
                      <p className="text-qingshi-text/70 text-sm">{step.description}</p>
                      {isCurrent && (
                        <motion.p
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          className="mt-2 text-qingshi-text/60 text-xs"
                        >
                          {step.detail}
                        </motion.p>
                      )}
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </div>

          {/* 右侧手机模拟器 */}
          <div className="lg:sticky lg:top-8">
            <ScrollReveal delay={0.2}>
              <PhoneMockup>
                <TreeDemo activeStep={activeStep} />
              </PhoneMockup>
            </ScrollReveal>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TreeGuide;