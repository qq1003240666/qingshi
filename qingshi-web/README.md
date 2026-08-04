# 青史官网

青史小程序官方网站，展示产品功能和使用说明。

## 技术栈

- **框架**: React 19 + Vite 8
- **样式**: Tailwind CSS 4
- **动画**: Framer Motion 12 + GSAP
- **滚动**: Lenis Smooth Scroll
- **路由**: React Router 7
- **图标**: Lucide React

## 项目结构

```
qingshi-web/
├── public/
│   └── favicon.svg
├── src/
│   ├── components/
│   │   ├── layout/          # 布局组件
│   │   │   ├── Navbar.jsx   # 顶部导航（毛玻璃效果）
│   │   │   └── Footer.jsx   # 底部
│   │   ├── home/            # 主页区块
│   │   │   ├── Hero.jsx     # 3D 粒子背景 + 大标题
│   │   │   ├── Philosophy.jsx
│   │   │   ├── FeatureShowcase.jsx
│   │   │   ├── Highlights.jsx
│   │   │   └── CTASection.jsx
│   │   ├── guide/           # 使用说明
│   │   │   ├── GuideHome.jsx
│   │   │   ├── CareerGuide.jsx
│   │   │   └── ...
│   │   └── shared/          # 共享组件
│   │       ├── ScrollReveal.jsx   # 滚动渐显
│   │       ├── GlowCard.jsx       # 发光卡片
│   │       ├── MagneticButton.jsx # 磁吸按钮
│   │       ├── TextReveal.jsx     # 文字逐字显现
│   │       ├── ParallaxImage.jsx  # 视差图片
│   │       └── PhoneMockup.jsx    # 手机模拟器
│   ├── pages/
│   │   ├── HomePage.jsx
│   │   └── GuidePage.jsx
│   ├── data/
│   │   └── guides.js        # 使用说明数据
│   ├── App.jsx
│   ├── main.jsx
│   └── index.css            # Tailwind + 全局样式
├── index.html
├── vite.config.js
└── package.json
```

## 快速开始

### 安装依赖

```bash
cd qingshi-web
npm install
```

### 开发模式

```bash
npm run dev
```

访问 http://localhost:5173

### 构建生产版本

```bash
npm run build
```

输出目录：`dist/`

### 预览生产版本

```bash
npm run preview
```

## 主要功能

### 主页

- **Hero 区**: 深色背景 + 金色粒子飘散 + 大标题逐字显现
- **核心理念区**: 宣纸纹理背景 + 文字滚动渐显
- **功能展示区**: 4张发光卡片（鼠标跟随倾斜效果）
- **亮点数据区**: 数字滚动动画
- **扫码入口区**: 小程序码 + 磁吸按钮

### 使用说明页

- **总览页**: 6个模块入口卡片
- **详情页**: 左侧步骤时间轴 + 右侧手机模拟器

## 色彩体系

```css
--color-qingshi-primary: #A67C52;   /* 古铜棕 */
--color-qingshi-dark: #8a4b2a;      /* 深棕 */
--color-qingshi-accent: #C8956C;    /* 浅金棕 */
--color-qingshi-paper: #F5F0E8;     /* 宣纸米 */
--color-qingshi-bg-dark: #2C1810;   /* 深棕黑 */
--color-qingshi-text: #3D2B1F;      /* 深棕文字 */
```

## 组件使用示例

### ScrollReveal - 滚动渐显

```jsx
<ScrollReveal>
  <p>这段文字会在进入视口时渐显</p>
</ScrollReveal>
```

### GlowCard - 发光卡片

```jsx
<GlowCard className="p-6">
  <h3>标题</h3>
  <p>内容...</p>
</GlowCard>
```

### MagneticButton - 磁吸按钮

```jsx
<MagneticButton>
  点击体验
</MagneticButton>
```

### TextReveal - 文字逐字显现

```jsx
<TextReveal text="青史" className="text-6xl font-bold" />
```

### PhoneMockup - 手机模拟器

```jsx
<PhoneMockup>
  <img src="/screenshots/career.png" alt="生涯页面" />
</PhoneMockup>
```

## 部署

项目为纯静态构建，可部署到任意静态托管：

- Vercel
- Netlify
- GitHub Pages
- 腾讯云 COS
- 阿里云 OSS

```bash
npm run build
# 上传 dist/ 目录
```

## 注意事项

1. 小程序截图需替换 `public/images/` 下的占位图
2. 小程序码需替换 CTASection 组件中的占位图
3. AI 功能标注了"审核缘故暂不开放"

## License

MIT