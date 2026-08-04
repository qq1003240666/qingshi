import { motion } from 'framer-motion';
import { useInView } from 'framer-motion';
import { useRef, useState } from 'react';
import { ArrowLeft, Home, Plus, ListChecks, Eye } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';
import PhoneMockup from './PhoneMockup';
import CapsuleDemo from './CapsuleDemo';

const steps = [
  {
    id: 1,
    icon: Home,
    title: '胶囊主页',
    description: '浏览时光胶囊的入口页面',
    detail: '查看时光胶囊主页，了解所有功能入口和推荐内容。',
  },
  {
    id: 2,
    icon: Plus,
    title: '新增胶囊',
    description: '创建一个新的时光胶囊',
    detail: '点击新增按钮，写下想对未来的自己或他人说的话，并设定解锁时间。',
  },
  {
    id: 3,
    icon: ListChecks,
    title: '我的胶囊',
    description: '查看我创建的所有胶囊',
    detail: '查看我创建的所有胶囊列表，包括待解锁、已解锁等状态。',
  },
  {
    id: 4,
    icon: Eye,
    title: '查看胶囊',
    description: '开启并查看胶囊内容',
    detail: '解锁后查看胶囊内的完整内容，跨越时空与过去的自己或他人对话。',
  },
];

const CapsuleGuide = () => {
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
              时光胶囊
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              封存珍贵记忆，在特定时刻开启，与未来的自己对话
            </p>
          </div>
        </ScrollReveal>

        {/* 主要内容区 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
          {/* 左侧时间轴 */}
          <div ref={timelineRef} className="relative">
            <ScrollReveal>
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gradient-to-b from-purple-500 via-violet-500 to-purple-500/20" />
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
                          ? 'bg-purple-600 scale-125 shadow-lg'
                          : isCompleted
                          ? 'bg-purple-500'
                          : 'bg-white border-2 border-purple-500'
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 ${
                          isCurrent || isCompleted ? 'text-white' : 'text-purple-600'
                        }`}
                      />
                    </div>

                    {/* 内容卡片 */}
                    <div
                      className={`bg-white/80 backdrop-blur-sm rounded-xl p-5 shadow-md transition-all duration-300 border ${
                        isCurrent ? 'border-purple-500 shadow-lg' : 'border-transparent group-hover:border-purple-500/30'
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-purple-100 text-purple-700">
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
                <CapsuleDemo activeStep={activeStep} />
              </PhoneMockup>
            </ScrollReveal>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CapsuleGuide;