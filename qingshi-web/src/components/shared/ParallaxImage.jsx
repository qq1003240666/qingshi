import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

// 注册GSAP插件
gsap.registerPlugin(ScrollTrigger);

/**
 * 视差图片组件
 * 使用GSAP的ScrollTrigger实现滚动视差效果
 * 图片随页面滚动产生视差位移
 *
 * @param {Object} props - 组件属性
 * @param {string} props.src - 图片地址
 * @param {string} props.alt - 图片替代文本
 * @param {string} props.className - 额外的CSS类名
 * @param {number} props.speed - 视差速度（负值向上移动，正值向下移动）
 * @param {string} props.containerClassName - 容器的CSS类名
 */
export default function ParallaxImage({
  src,
  alt = '',
  className = '',
  speed = -0.5,
  containerClassName = '',
}) {
  const containerRef = useRef(null);
  const imageRef = useRef(null);

  useEffect(() => {
    const container = containerRef.current;
    const image = imageRef.current;

    if (!container || !image) return;

    // 创建视差动画
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: container,
        start: 'top bottom',
        end: 'bottom top',
        scrub: true,
      },
    });

    tl.fromTo(
      image,
      {
        y: -50 * speed,
      },
      {
        y: 50 * speed,
        ease: 'none',
      }
    );

    return () => {
      ScrollTrigger.getAll().forEach(trigger => {
        if (trigger.trigger === container) {
          trigger.kill();
        }
      });
    };
  }, [speed]);

  return (
    <div
      ref={containerRef}
      className={`relative overflow-hidden ${containerClassName}`}
    >
      <img
        ref={imageRef}
        src={src}
        alt={alt}
        className={`w-full h-full object-cover ${className}`}
        loading="lazy"
      />
    </div>
  );
}