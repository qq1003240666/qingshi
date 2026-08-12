import { useEffect, useRef } from 'react';
import Hero from '../components/home/Hero';
import Philosophy from '../components/home/Philosophy';
import FeatureShowcase from '../components/home/FeatureShowcase';
import Highlights from '../components/home/Highlights';
import StatsSection from '../components/home/StatsSection';
import CTASection from '../components/home/CTASection';
import ScrollNav from '../components/home/ScrollNav';

const sections = ['hero', 'philosophy', 'features', 'highlights', 'stats', 'cta'];

function smoothScrollTo(container, targetY, duration = 800) {
  const startY = container.scrollTop;
  const startTime = performance.now();

  const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);

  function animate(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const easeProgress = easeOutCubic(progress);

    container.scrollTop = startY + (targetY - startY) * easeProgress;

    if (progress < 1) {
      requestAnimationFrame(animate);
    }
  }

  requestAnimationFrame(animate);
}

export default function HomePage() {
  const containerRef = useRef(null);
  const isScrolling = useRef(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleWheel = (e) => {
      // 小屏不启用吸附
      if (window.innerWidth < 1024) return;

      if (isScrolling.current) {
        e.preventDefault();
        return;
      }
      
      const windowHeight = window.innerHeight;
      const currentScroll = container.scrollTop;
      const scrollDirection = e.deltaY > 0 ? 'down' : 'up';

      const currentIndex = Math.round(currentScroll / windowHeight);
      let targetIndex = currentIndex;

      if (scrollDirection === 'down') {
        targetIndex = Math.min(currentIndex + 1, sections.length - 1);
      } else {
        targetIndex = Math.max(currentIndex - 1, 0);
      }

      if (targetIndex !== currentIndex) {
        e.preventDefault();
        isScrolling.current = true;
        const targetScroll = targetIndex * windowHeight;
        
        smoothScrollTo(container, targetScroll, 1200);

        setTimeout(() => {
          isScrolling.current = false;
        }, 1300);
      }
    };

    container.addEventListener('wheel', handleWheel, { passive: false });
    return () => container.removeEventListener('wheel', handleWheel);
  }, []);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleTouch = () => {
      // 小屏不启用吸附
      if (window.innerWidth < 1024) return;

      if (isScrolling.current) return;

      const windowHeight = window.innerHeight;
      const currentScroll = container.scrollTop;
      const currentIndex = Math.round(currentScroll / windowHeight);
      const targetScroll = currentIndex * windowHeight;

      if (Math.abs(currentScroll - targetScroll) > 50) {
        isScrolling.current = true;
        smoothScrollTo(container, targetScroll, 1200);
        setTimeout(() => {
          isScrolling.current = false;
        }, 1300);
      }
    };

    let touchTimeout;
    container.addEventListener('touchmove', () => {
      clearTimeout(touchTimeout);
    });
    container.addEventListener('touchend', () => {
      touchTimeout = setTimeout(handleTouch, 150);
    });

    return () => {
      clearTimeout(touchTimeout);
    };
  }, []);

  return (
    <>
      <div 
        ref={containerRef}
        className="fixed inset-0 top-16 overflow-y-scroll"
      >
        <ScrollNav />
        <section id="hero" className="h-screen"><Hero /></section>
        <section id="philosophy" className="h-screen"><Philosophy /></section>
        <section id="features" className="min-h-screen"><FeatureShowcase /></section>
        <section id="highlights" className="min-h-screen"><Highlights /></section>
        <section id="stats" className="min-h-screen"><StatsSection /></section>
        <section id="cta" className="min-h-screen"><CTASection /></section>
      </div>
      <style>{`footer { display: none; }`}</style>
    </>
  );
}