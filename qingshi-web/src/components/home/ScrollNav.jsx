import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const sections = [
  { id: 'hero', label: '首页' },
  { id: 'philosophy', label: '理念' },
  { id: 'features', label: '功能' },
  { id: 'highlights', label: '亮点' },
  { id: 'stats', label: '数据' },
  { id: 'cta', label: '体验' },
];

const ScrollNav = () => {
  const [activeSection, setActiveSection] = useState('hero');
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      const scrollY = window.scrollY;
      setIsVisible(scrollY > 300);

      const windowHeight = window.innerHeight;
      const currentSectionIndex = Math.round(scrollY / windowHeight);
      const targetIndex = Math.min(Math.max(currentSectionIndex, 0), sections.length - 1);
      setActiveSection(sections[targetIndex].id);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToSection = (id) => {
    const index = sections.findIndex((s) => s.id === id);
    if (index !== -1) {
      const targetScroll = index * window.innerHeight;
      window.scrollTo({
        top: targetScroll,
        behavior: 'smooth',
      });
    }
  };

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ opacity: 0, x: 50 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: 50 }}
          transition={{ duration: 0.3 }}
          className="fixed right-6 top-1/2 -translate-y-1/2 z-50 hidden lg:block"
        >
          <div className="flex flex-col items-center gap-6">
            <div className="absolute left-1/2 -translate-x-1/2 top-0 bottom-0 w-px bg-qingshi-primary/30" />

            {sections.map((section) => (
              <motion.button
                key={section.id}
                onClick={() => scrollToSection(section.id)}
                className="relative group"
                whileHover={{ scale: 1.2 }}
                whileTap={{ scale: 0.95 }}
              >
                <div
                  className={`w-3 h-3 rounded-full transition-all duration-300 ${
                    activeSection === section.id
                      ? 'bg-qingshi-accent shadow-lg shadow-qingshi-accent/50'
                      : 'bg-qingshi-primary/50 hover:bg-qingshi-primary'
                  }`}
                />

                <motion.span
                  initial={{ opacity: 0, x: 10, display: 'none' }}
                  whileHover={{ opacity: 1, x: 0, display: 'block' }}
                  className="absolute right-6 top-1/2 -translate-y-1/2 px-3 py-1 bg-qingshi-bg-dark/95 backdrop-blur-md text-white text-sm rounded-md whitespace-nowrap border border-qingshi-primary/30"
                >
                  {section.label}
                </motion.span>
              </motion.button>
            ))}
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};

export default ScrollNav;