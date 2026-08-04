import ScrollReveal from '../ui/ScrollReveal';

const Philosophy = () => {
  const philosophies = [
    '时光流转，岁月如歌，每个生命都是一部值得珍藏的历史。',
    '我们相信，记录本身就是一种尊重，一种传承，一种永恒。',
    '让每一个平凡的日子，都成为后世追忆的珍贵记忆。',
  ];

  return (
    <section className="min-h-screen flex items-center justify-center bg-paper-texture py-20 px-4">
      <div className="max-w-4xl mx-auto text-center">
        {/* 主标题 */}
        <ScrollReveal>
          <h2 className="font-serif-cn text-4xl md:text-5xl lg:text-6xl font-bold text-qingshi-text mb-16 leading-relaxed tracking-wide">
            每个人的一生，
            <br />
            都值得被认真记录
          </h2>
        </ScrollReveal>

        {/* 理念阐述 */}
        <div className="space-y-8">
          {philosophies.map((text, index) => (
            <ScrollReveal key={index} delay={0.2 * (index + 1)}>
              <p className="font-serif-cn text-xl md:text-2xl text-qingshi-text/80 leading-loose tracking-wide">
                {text}
              </p>
            </ScrollReveal>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Philosophy;