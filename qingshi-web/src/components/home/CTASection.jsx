import { QrCode } from 'lucide-react';
import MagneticButton from '../ui/MagneticButton';
import ScrollReveal from '../ui/ScrollReveal';
import qrCodeImage from '../../assets/images/qrcode.png';

const CTASection = () => {
  return (
    <section className="min-h-screen flex items-center justify-center bg-paper-texture py-20 px-4">
      <div className="max-w-2xl mx-auto text-center">
        {/* 标题 */}
        <ScrollReveal>
          <h2 className="font-serif-cn text-4xl md:text-5xl font-bold text-qingshi-text mb-12 tracking-wide">
            开始记录你的故事
          </h2>
        </ScrollReveal>

        {/* 小程序码 */}
        <ScrollReveal delay={0.2}>
          <div className="mb-10">
            <div className="inline-block p-6 rounded-2xl bg-white border-2 border-qingshi-primary/30 shadow-lg">
              <img
                src={qrCodeImage}
                alt="青史小程序码"
                className="w-48 h-48 md:w-56 md:h-56 rounded-lg object-contain"
              />
            </div>
          </div>
        </ScrollReveal>

        {/* 按钮 */}
        <ScrollReveal delay={0.4}>
          <MagneticButton className="mb-8 px-8 py-4 bg-qingshi-primary text-white font-serif-cn text-lg rounded-full hover:bg-qingshi-dark transition-colors duration-300 shadow-lg">
            微信扫码体验
          </MagneticButton>
        </ScrollReveal>

        {/* 说明文字 */}
        <ScrollReveal delay={0.6}>
          <p className="font-serif-cn text-qingshi-text/70 text-lg leading-relaxed">
            在微信中扫描上方小程序码
            <br />
            即可开始记录您的人生故事
          </p>
        </ScrollReveal>
      </div>
    </section>
  );
};

export default CTASection;