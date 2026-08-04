import { motion } from 'framer-motion';
import { useInView } from 'framer-motion';
import { useRef, useState } from 'react';
import { ArrowLeft, Building2, UserPlus, GitBranch } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';
import PhoneMockup from './PhoneMockup';

const steps = [
  {
    id: 1,
    icon: Building2,
    title: '创建组织',
    description: '建立一个新的组织架构',
    detail: '填写组织名称、类型等基本信息，创建您的组织空间。',
  },
  {
    id: 2,
    icon: UserPlus,
    title: '添加成员',
    description: '邀请成员加入组织',
    detail: '通过链接或邀请码，邀请相关人员加入您的组织。',
  },
  {
    id: 3,
    icon: GitBranch,
    title: '成员关系树',
    description: '查看和管理组织成员关系',
    detail: '以可视化方式展示组织架构和成员关系，支持层级设置和权限管理。',
  },
];

const OrganizationGuide = () => {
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
              组织关系
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              创建组织架构，管理成员关系，清晰呈现团队结构
            </p>
          </div>
        </ScrollReveal>

        {/* 主要内容区 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
          {/* 左侧时间轴 */}
          <div ref={timelineRef} className="relative">
            <ScrollReveal>
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gradient-to-b from-indigo-500 via-purple-500 to-indigo-500/20" />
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
                          ? 'bg-indigo-600 scale-125 shadow-lg'
                          : isCompleted
                          ? 'bg-indigo-500'
                          : 'bg-white border-2 border-indigo-500'
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 ${
                          isCurrent || isCompleted ? 'text-white' : 'text-indigo-600'
                        }`}
                      />
                    </div>

                    {/* 内容卡片 */}
                    <div
                      className={`bg-white/80 backdrop-blur-sm rounded-xl p-5 shadow-md transition-all duration-300 border ${
                        isCurrent ? 'border-indigo-500 shadow-lg' : 'border-transparent group-hover:border-indigo-500/30'
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700">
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
                <div className="flex flex-col items-center justify-center h-full text-center p-6">
                  <div className="w-16 h-16 rounded-full bg-indigo-100 flex items-center justify-center mb-4">
                    {steps[activeStep] && (() => {
                      const Icon = steps[activeStep].icon;
                      return <Icon className="w-8 h-8 text-indigo-600" />;
                    })()}
                  </div>
                  <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">
                    {steps[activeStep]?.title || '选择步骤'}
                  </h3>
                  <p className="text-qingshi-text/60 text-sm">
                    {steps[activeStep]?.description || '点击左侧步骤查看详细说明'}
                  </p>
                </div>
              </PhoneMockup>
            </ScrollReveal>
          </div>
        </div>
      </div>
    </div>
  );
};

export default OrganizationGuide;