import { motion } from 'framer-motion';
import { useState } from 'react';

const GlowCard = ({ children, className = '', glowColor = 'rgba(166, 124, 82, 0.3)' }) => {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <motion.div
      className={`relative rounded-2xl overflow-hidden ${className}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      whileHover={{ scale: 1.02 }}
      transition={{ duration: 0.3 }}
    >
      {/* 发光效果 */}
      <motion.div
        className="absolute inset-0 rounded-2xl pointer-events-none"
        initial={{ opacity: 0 }}
        animate={{ opacity: isHovered ? 1 : 0 }}
        transition={{ duration: 0.3 }}
        style={{
          boxShadow: `0 0 30px ${glowColor}, 0 0 60px ${glowColor}`,
        }}
      />

      {/* 卡片内容 */}
      <div className="relative z-10 bg-qingshi-paper/80 backdrop-blur-sm border border-qingshi-primary/20 h-full">
        {children}
      </div>
    </motion.div>
  );
};

export default GlowCard;