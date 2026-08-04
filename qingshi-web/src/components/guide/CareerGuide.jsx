import { motion } from 'framer-motion';
import { useInView } from 'framer-motion';
import { useRef, useState } from 'react';
import { ArrowLeft, Eye, Plus, Share2, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';
import PhoneMockup from './PhoneMockup';
import CareerDemo from './CareerDemo';

const steps = [
  {
    id: 1,
    icon: Eye,
    title: '浏览生涯',
    description: '时间轴视图快速定位，按年份筛选',
    detail: '在生涯页面，通过时间轴浏览您的人生轨迹，点击年份标签快速切换，查看不同时期的经历。',
  },
  {
    id: 2,
    icon: Plus,
    title: '添加生涯',
    description: '填写标题、选择标签、地点、上传图片',
    detail: '点击"+"按钮添加新事件，选择20种标签分类，填写地点和详细内容，上传相关照片记录。',
  },
  {
    id: 3,
    icon: Share2,
    title: '分享生涯',
    description: '生成分享海报，分享给好友',
    detail: '选择喜欢的生涯事件，生成精美的分享海报，发送给朋友一起回顾美好时光。',
  },
  {
    id: 4,
    icon: Eye,
    title: '显示事件',
    description: '查看事件详情、媒体、地点信息',
    detail: '点击任意生涯事件，查看完整的事件详情，包括图片、视频、文字内容、地点等信息。',
  },
];

const CareerGuide = () => {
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
              生涯模块
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              记录人生旅途中的每一个重要时刻，编织属于您的独特人生轨迹
            </p>
          </div>
        </ScrollReveal>

        {/* 主要内容区 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
          {/* 左侧时间轴 */}
          <div ref={timelineRef} className="relative">
            <ScrollReveal>
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gradient-to-b from-qingshi-primary via-qingshi-accent to-qingshi-primary/20" />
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
                          ? 'bg-qingshi-primary scale-125 shadow-lg'
                          : isCompleted
                          ? 'bg-qingshi-accent'
                          : 'bg-white border-2 border-qingshi-primary'
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 ${
                          isCurrent || isCompleted ? 'text-white' : 'text-qingshi-primary'
                        }`}
                      />
                    </div>

                    {/* 内容卡片 */}
                    <div
                      className={`bg-white/80 backdrop-blur-sm rounded-xl p-5 shadow-md transition-all duration-300 border ${
                        isCurrent ? 'border-qingshi-primary shadow-lg' : 'border-transparent group-hover:border-qingshi-primary/30'
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-qingshi-primary/10 text-qingshi-primary">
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
                <CareerDemo activeStep={activeStep} />
              </PhoneMockup>
            </ScrollReveal>
          </div>
        </div>

        {/* 特色功能说明 */}
        <ScrollReveal delay={0.3}>
          <div className="mt-16 bg-gradient-to-r from-qingshi-primary/10 to-qingshi-accent/10 rounded-2xl p-6 sm:p-8 border border-qingshi-primary/20">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center flex-shrink-0">
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <div>
                <h3 className="font-serif-cn text-xl font-semibold text-qingshi-text mb-2 flex items-center gap-2">
                  AI智能筛选
                  <span className="text-xs px-2 py-0.5 rounded-full bg-qingshi-primary/20 text-qingshi-primary">
                    审核缘故暂不开放
                  </span>
                </h3>
                <p className="text-qingshi-text/70 leading-relaxed">
                  通过AI技术，系统可以智能识别和筛选您的生涯事件，自动分类、标注关键信息，
                  并为您生成个性化的生涯回顾报告。此功能目前正在完善中，敬请期待。
                </p>
              </div>
            </div>
          </div>
        </ScrollReveal>
      </div>
    </div>
  );
};

export default CareerGuide;