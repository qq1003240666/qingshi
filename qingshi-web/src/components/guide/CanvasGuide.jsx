import { motion } from 'framer-motion';
import { useInView } from 'framer-motion';
import { useRef, useState } from 'react';
import { ArrowLeft, Layout, ImagePlus, Link2, MapPin } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';
import PhoneMockup from './PhoneMockup';
import CanvasDemo from './CanvasDemo';

const steps = [
  {
    id: 1,
    icon: Layout,
    title: '画布页面',
    description: '查看无限画布主页面',
    detail: '浏览画布上已放置的图片和内容，自由缩放、拖拽查看不同区域。',
  },
  {
    id: 2,
    icon: ImagePlus,
    title: '上传&调整图片',
    description: '上传图片并调整位置大小',
    detail: '选择图片上传到画布，自由拖拽调整位置和尺寸，打造个性化布局。',
  },
  {
    id: 3,
    icon: Link2,
    title: '关联生涯事件',
    description: '将图片与生涯事件关联',
    detail: '为图片关联生涯事件，让每张照片背后都有故事，点击即可查看详情。',
  },
  {
    id: 4,
    icon: MapPin,
    title: '查看画布图片',
    description: '查看画布图片并设置显示位置',
    detail: '在画布上查看已上传的图片，拖拽设置图片在画布中的显示位置，打造个性化布局。',
  },
];

const CanvasGuide = () => {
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
              无限画布
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              自由布局生涯事件，创作独特的人生地图，让记忆可视化
            </p>
          </div>
        </ScrollReveal>

        {/* 主要内容区 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
          {/* 左侧时间轴 */}
          <div ref={timelineRef} className="relative">
            <ScrollReveal>
              <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gradient-to-b from-blue-500 via-cyan-500 to-blue-500/20" />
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
                          ? 'bg-blue-600 scale-125 shadow-lg'
                          : isCompleted
                          ? 'bg-blue-500'
                          : 'bg-white border-2 border-blue-500'
                      }`}
                    >
                      <Icon
                        className={`w-4 h-4 ${
                          isCurrent || isCompleted ? 'text-white' : 'text-blue-600'
                        }`}
                      />
                    </div>

                    {/* 内容卡片 */}
                    <div
                      className={`bg-white/80 backdrop-blur-sm rounded-xl p-5 shadow-md transition-all duration-300 border ${
                        isCurrent ? 'border-blue-500 shadow-lg' : 'border-transparent group-hover:border-blue-500/30'
                      }`}
                    >
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-blue-100 text-blue-700">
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
                <CanvasDemo activeStep={activeStep} />
              </PhoneMockup>
            </ScrollReveal>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CanvasGuide;