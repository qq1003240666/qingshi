import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, BookOpen, Info, Layers, Eye, CreditCard, Phone, ShieldCheck } from 'lucide-react';

const sections = [
  {
    id: 'intro',
    title: '项目简介',
    icon: Info,
  },
  {
    id: 'features',
    title: '项目功能',
    icon: Layers,
  },
  {
    id: 'vision',
    title: '项目愿景',
    icon: Eye,
  },
  {
    id: 'promise',
    title: '数据承诺',
    icon: ShieldCheck,
  },
  {
    id: 'pricing',
    title: '计费方式',
    icon: CreditCard,
  },
  {
    id: 'contact',
    title: '联系我们',
    icon: Phone,
  },
];

const AboutPage = () => {
  const navigate = useNavigate();
  const [activeId, setActiveId] = useState('intro');

  // 滚动监听，自动高亮当前章节
  useEffect(() => {
    const handleScroll = () => {
      const scrollPosition = window.scrollY + 120;
      for (let i = sections.length - 1; i >= 0; i--) {
        const el = document.getElementById(sections[i].id);
        if (el && el.offsetTop <= scrollPosition) {
          setActiveId(sections[i].id);
          break;
        }
      }
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToSection = (id) => {
    const el = document.getElementById(id);
    if (el) {
      window.scrollTo({ top: el.offsetTop - 80, behavior: 'smooth' });
    }
  };

  return (
    <div className="min-h-screen bg-paper-texture">
      {/* 顶部封面 */}
      <div className="bg-qingshi-bg-dark py-16 px-4">
        <div className="max-w-6xl mx-auto">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-white/70 hover:text-qingshi-accent transition-colors mb-8"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>返回</span>
          </button>
          <div className="flex items-center gap-4">
            <BookOpen className="w-10 h-10 text-qingshi-accent" />
            <div>
              <h1 className="font-serif-cn text-4xl font-bold text-white mb-1">关于青史</h1>
              <p className="text-white/60 text-lg">让每一段故事都被铭记</p>
            </div>
          </div>
        </div>
      </div>

      {/* 文档主体：左侧目录 + 右侧内容 */}
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <div className="flex gap-8">
          {/* 左侧目录 */}
          <aside className="hidden md:block w-56 flex-shrink-0">
            <div className="sticky top-20">
              <p className="font-serif-cn text-sm font-semibold text-qingshi-text/50 mb-3 px-3 uppercase tracking-wider">
                目录
              </p>
              <nav className="space-y-1">
                {sections.map((section) => {
                  const Icon = section.icon;
                  const isActive = activeId === section.id;
                  return (
                    <button
                      key={section.id}
                      onClick={() => scrollToSection(section.id)}
                      className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm transition-all ${
                        isActive
                          ? 'bg-qingshi-primary/10 text-qingshi-primary font-medium'
                          : 'text-qingshi-text/60 hover:text-qingshi-text hover:bg-qingshi-primary/5'
                      }`}
                    >
                      <Icon className={`w-4 h-4 ${isActive ? 'text-qingshi-primary' : 'text-qingshi-text/40'}`} />
                      <span>{section.title}</span>
                      {isActive && <span className="ml-auto w-1.5 h-1.5 rounded-full bg-qingshi-primary" />}
                    </button>
                  );
                })}
              </nav>

              {/* 目录底部装饰 */}
              <div className="mt-8 mx-3 border-t border-qingshi-primary/10 pt-6">
                <div className="bg-white/60 rounded-xl p-4 text-center">
                  <p className="font-serif-cn text-qingshi-text text-sm mb-1">青史永存</p>
                  <p className="text-xs text-qingshi-text/40">© {new Date().getFullYear()}</p>
                </div>
              </div>
            </div>
          </aside>

          {/* 右侧内容 */}
          <article className="flex-1 min-w-0">
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-md p-8 sm:p-12 space-y-16">
              {/* 1. 项目简介 */}
              <section id="intro" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-4 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <Info className="w-5 h-5 text-qingshi-primary" />
                  项目简介
                </h2>
                <div className="space-y-3 text-qingshi-text/80 leading-relaxed bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                  <p>
                    「青史」是一款专注于<strong className="text-qingshi-text">家庭家史、族谱档案、人物生涯、时光记忆</strong>数字化留存的工具型小程序，由成都市郫都区家史信息技术咨询服务部开发运营。
                  </p>
                  <p>
                    我们以"记录人生经历、传承家族记忆"为核心理念，为用户提供生涯事件记录、族谱关系管理、时光胶囊封存、无限画布创作等多元化功能，帮助每一位用户将人生中值得纪念的时刻永久保存，让记忆跨越时间传递给后代。
                  </p>
                  <p>
                    青史仅提供数据存储、内容记录、多人协作、展示分享的技术服务，不干预、不占有用户原创内容。您的数据归您所有，我们只是守护者。
                  </p>
                </div>
              </section>

              {/* 2. 项目功能 */}
              <section id="features" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-4 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <Layers className="w-5 h-5 text-qingshi-primary" />
                  项目功能
                </h2>
                <div className="space-y-5">
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">生涯记录</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      以时间轴形式记录人生中的重要时刻，支持按年/月/日历三种视图切换。提供 20 种事件标签（工作、学习、旅行、家庭、成就等）分类管理，支持添加标题、时间、地点、详细内容和照片，还可生成专属分享页让他人了解你的人生故事。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">族谱管理</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      绘制家族关系树，记录每一位家族成员的信息。支持添加临时成员（针对无法注册、非现实存在、已故的用户），多人协作共同完善家族资料，管理员机制协助管理。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">时光胶囊</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      给未来的自己或他人写一封信，封存文字、图片和视频，设定解锁日期。封存期间内容不可查看，只有到解锁时间才能打开，让时间赋予它特别的意义。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">无限画布</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      在一张无限大的公共画布上自由布局，上传照片、关联生涯事件，打造可视化的人生地图。所有人都能看到你的分享，点击即可查看背后的故事。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">青灵 AI 助手</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      智能小助手支持语音和文字交互，帮助快速导航页面、润色文案、智能筛选生涯记录，让使用更高效便捷。
                    </p>
                  </div>
                </div>
              </section>

              {/* 3. 项目愿景 */}
              <section id="vision" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-4 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <Eye className="w-5 h-5 text-qingshi-primary" />
                  项目愿景
                </h2>
                <div className="space-y-3 text-qingshi-text/80 leading-relaxed bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                  <p>
                    <strong className="text-qingshi-text">青史的使命是让数据永久留存。</strong>
                  </p>
                  <p>
                    每个人的一生都是一部独特的故事，有欢笑、有泪水、有成就、有遗憾。然而随着时间的流逝，太多珍贵的记忆被遗忘、太多家族的故事失传于世。我们希望用数字化的方式，为每一个普通人建立一座可以传承的记忆殿堂。
                  </p>
                  <p>
                    您上传的每一段经历、每一张照片、每一段视频、每一行文字，我们都将其安全存储几十年甚至上百年，确保这些记忆能够跨越时间传递给后代，让后人知道——我们曾经这样活过。
                  </p>
                  <p>
                    我们相信，记录本身就是一种力量。当无数个普通人的人生故事汇聚在一起，便是一部属于这个时代的「青史」。
                  </p>
                </div>
              </section>

              {/* 4. 数据长久保留承诺 */}
              <section id="promise" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-2 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-qingshi-primary" />
                  数据承诺
                </h2>
                <p className="font-serif-cn text-sm text-qingshi-text/50 mb-4">为什么我们愿意保证您的数据长久保留</p>
                <div className="space-y-5">
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">一、公益初心，非营利驱动</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      青史从立项之初就带有公益属性。用户充值的所有费用，我们将全额用于小程序的服务器、存储、带宽等运营成本，以及后续功能开发。我们不追求利润最大化，只求让这份事业能够自我维持、长久运转。当收入覆盖成本后，我们会将盈余投入到数据安全保障和功能迭代中，而非作为分红流出。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">二、成熟技术，多地冗余存储</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      我们的后台依托国内主流云平台，采用已经成熟稳定的对象存储技术。您的每一份照片、视频、文字，都会在多个地域的机房中冗余保存，即便单个数据中心发生故障，数据也不会丢失。这套存储架构已被大量企业和平台验证，具备工业级的可靠性。我们定期进行数据完整性校验，确保您的记忆始终安然无恙。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">三、透明治理，持续运营</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      青史不是一个人或一时的项目。我们制定了明确的长期发展规划，未来将逐步公布每位管理者的真实身份与职责，建立透明的治理机制。我们希望让每一位用户都清楚知道——是谁在守护你的数据，是谁在维护这个平台。通过公开透明的运作方式，让信任有据可依，让承诺经得起检验。
                    </p>
                  </div>
                  <p className="text-sm text-qingshi-text/50 leading-relaxed pt-2">
                    我们深知，数据的长久保留不是一句口号，而是需要技术、资金、制度三重保障的长期承诺。青史愿意为此倾注全力，因为您的记忆值得被认真对待。
                  </p>
                </div>
              </section>

              {/* 5. 计费方式 */}
              <section id="pricing" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-4 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <CreditCard className="w-5 h-5 text-qingshi-primary" />
                  计费方式
                </h2>
                <div className="space-y-4">
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">基础功能完全免费</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      青史所有基础功能全部免费，包括生涯记录、族谱管理、时光胶囊、无限画布等核心功能，无任何使用限制。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">基础存储空间</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      每位用户基础可上传约 20MB 的图片或视频文件，足以记录人生中最珍贵的瞬间。文字记录不占用此配额。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">存储扩容付费</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      如需上传更多视频或图片，可选择升级存储配额。付费服务仅为云端存储容量扩容，无实物商品。具体套餐价格以小程序页面实时展示为准。购买后可正常申请退款，退款后收回付费扩容配额，恢复为免费基础配额。
                    </p>
                  </div>
                  <div className="bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                    <h3 className="font-serif-cn text-lg font-semibold text-qingshi-text mb-2">赞助支持</h3>
                    <p className="text-qingshi-text/80 leading-relaxed">
                      如果您认同青史的理念，可以选择赞助小程序。赞助人名单将永久展示在无限画布页面，感谢您的支持，让这份事业得以延续。
                    </p>
                  </div>
                  <p className="text-sm text-qingshi-text/50 leading-relaxed pt-2">
                    说明：长期数据存储涉及持续的服务器、带宽和运维成本，因此需要收取一定的存储费用以维持服务的长期运营。
                  </p>
                </div>
              </section>

              {/* 6. 联系我们 */}
              <section id="contact" className="scroll-mt-20">
                <h2 className="font-serif-cn text-2xl font-semibold text-qingshi-text mb-4 pb-2 border-b border-qingshi-primary/15 flex items-center gap-2">
                  <Phone className="w-5 h-5 text-qingshi-primary" />
                  联系我们
                </h2>
                <div className="text-qingshi-text/70 space-y-1.5 bg-qingshi-paper/40 rounded-xl p-5 border border-qingshi-primary/10">
                  <p>微信号：qq1003240666</p>
                  <p>抖音号：三十不立</p>
                  <p>客服电话：18410072204</p>
                </div>
              </section>
            </div>
          </article>
        </div>
      </div>
    </div>
  );
};

export default AboutPage;
