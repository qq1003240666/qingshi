import { motion } from 'framer-motion';
import { ArrowLeft, Bell, Users, RefreshCw } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ScrollReveal from './ScrollReveal';

const features = [
  {
    id: 1,
    icon: Bell,
    title: '系统通知',
    description: '接收系统消息、更新公告、活动提醒等重要通知',
    color: 'from-pink-500 to-rose-600',
    detail: '及时了解平台动态，获取最新功能更新和活动信息。',
  },
  {
    id: 2,
    icon: Users,
    title: '族谱成员审批',
    description: '处理族谱成员的加入申请',
    color: 'from-green-500 to-emerald-600',
    detail: '作为族谱管理员，您可以审批或拒绝成员申请，确保家族成员身份真实。',
  },
  {
    id: 3,
    icon: RefreshCw,
    title: '生涯同步申请',
    description: '处理他人对您生涯事件的同步请求',
    color: 'from-blue-500 to-cyan-600',
    detail: '当他人申请同步您的生涯事件时，您可以选择同意或拒绝，保护您的隐私安全。',
  },
];

const MessageGuide = () => {
  const navigate = useNavigate();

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
              消息中心
            </h1>
            <p className="text-qingshi-text/70 text-lg max-w-2xl">
              统一管理系统通知、审批申请和同步提醒，不错过任何重要信息
            </p>
          </div>
        </ScrollReveal>

        {/* 功能卡片 */}
        <div className="space-y-6">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <ScrollReveal key={feature.id} delay={index * 0.1}>
                <motion.div
                  whileHover={{ scale: 1.01 }}
                  className="bg-white/80 backdrop-blur-sm rounded-2xl p-6 shadow-lg border border-qingshi-primary/10"
                >
                  <div className="flex items-start gap-5">
                    {/* 图标 */}
                    <div className={`w-14 h-14 rounded-xl bg-gradient-to-br ${feature.color} flex items-center justify-center flex-shrink-0`}>
                      <Icon className="w-7 h-7 text-white" />
                    </div>

                    {/* 内容 */}
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h3 className="font-serif-cn text-xl font-semibold text-qingshi-text">
                          {feature.title}
                        </h3>
                        <span className="text-xs px-2 py-0.5 rounded-full bg-qingshi-primary/10 text-qingshi-primary">
                          功能
                        </span>
                      </div>
                      <p className="text-qingshi-text/70 mb-2">{feature.description}</p>
                      <p className="text-qingshi-text/50 text-sm">{feature.detail}</p>
                    </div>
                  </div>
                </motion.div>
              </ScrollReveal>
            );
          })}
        </div>

        {/* 提示区 */}
        <ScrollReveal delay={0.4}>
          <div className="mt-12 bg-gradient-to-r from-pink-500/10 to-rose-500/10 rounded-2xl p-6 border border-pink-500/20">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 rounded-full bg-pink-500 flex items-center justify-center flex-shrink-0">
                <Bell className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">
                  消息提醒设置
                </h3>
                <p className="text-qingshi-text/70 text-sm leading-relaxed">
                  您可以在个人设置中自定义消息接收方式，选择推送通知、邮件提醒或站内消息，
                  确保及时获取重要信息，同时避免过度打扰。
                </p>
              </div>
            </div>
          </div>
        </ScrollReveal>
      </div>
    </div>
  );
};

export default MessageGuide;