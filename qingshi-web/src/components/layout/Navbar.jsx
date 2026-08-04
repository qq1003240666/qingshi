import { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu, X, QrCode } from 'lucide-react';
import qrCodeImage from '../../assets/images/qrcode.png';

const navLinks = [
  { name: '首页', path: '/' },
  { name: '使用说明', path: '/guide' },
  { name: '关于我们', path: '/about' },
];

export default function Navbar() {
  const [isScrolled, setIsScrolled] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const [isQrModalOpen, setIsQrModalOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 10);
    };

    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const isActive = (path) => location.pathname === path;

  return (
    <>
      <nav
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
          isScrolled
            ? 'bg-qingshi-bg-dark/95 backdrop-blur-md shadow-lg'
            : 'bg-qingshi-bg-dark/80 backdrop-blur-md'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link
              to="/"
              className="font-serif-cn text-2xl text-white hover:text-qingshi-accent transition-colors"
            >
              青史
            </Link>

            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center space-x-8">
              {navLinks.map((link) => (
                <Link
                  key={link.path}
                  to={link.path}
                  className={`text-sm font-medium transition-colors ${
                    isActive(link.path)
                      ? 'text-qingshi-accent'
                      : 'text-white hover:text-qingshi-accent'
                  }`}
                >
                  {link.name}
                </Link>
              ))}
              <button
                onClick={() => setIsQrModalOpen(true)}
                className="px-4 py-2 bg-qingshi-primary hover:bg-qingshi-dark text-qingshi-text-light text-sm font-medium rounded-md transition-colors"
              >
                扫码体验
              </button>
            </div>

            {/* Mobile Menu Button */}
            <button
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
              className="md:hidden text-white hover:text-qingshi-accent transition-colors"
            >
              {isMobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
            </button>
          </div>

          {/* Mobile Navigation */}
          {isMobileMenuOpen && (
            <div className="md:hidden bg-qingshi-bg-dark/95 backdrop-blur-md border-t border-qingshi-primary/20">
              <div className="px-2 pt-2 pb-3 space-y-1">
                {navLinks.map((link) => (
                  <Link
                    key={link.path}
                    to={link.path}
                    onClick={() => setIsMobileMenuOpen(false)}
                    className={`block px-3 py-2 rounded-md text-base font-medium transition-colors ${
                      isActive(link.path)
                        ? 'text-qingshi-accent bg-qingshi-primary/10'
                        : 'text-white hover:text-qingshi-accent hover:bg-qingshi-primary/10'
                    }`}
                  >
                    {link.name}
                  </Link>
                ))}
                <button
                  onClick={() => { setIsQrModalOpen(true); setIsMobileMenuOpen(false); }}
                  className="block w-full text-left px-3 py-2 text-white text-base font-medium"
                >
                  扫码体验
                </button>
              </div>
            </div>
          )}
        </div>
      </nav>

      {/* 二维码弹窗 */}
      {isQrModalOpen && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center"
          onClick={() => setIsQrModalOpen(false)}
        >
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />
          <div
            className="relative bg-white rounded-2xl shadow-2xl p-8 max-w-sm w-full mx-4"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setIsQrModalOpen(false)}
              className="absolute top-4 right-4 text-qingshi-text/40 hover:text-qingshi-text transition-colors"
            >
              <X size={20} />
            </button>

            <div className="text-center">
              <QrCode className="w-8 h-8 text-qingshi-primary mx-auto mb-3" />
              <h3 className="font-serif-cn text-xl font-semibold text-qingshi-text mb-2">
                微信扫码体验
              </h3>
              <p className="text-sm text-qingshi-text/50 mb-6">
                打开微信，扫描下方二维码进入小程序
              </p>
              <div className="bg-qingshi-paper/30 rounded-xl p-4 mb-4">
                <img
                  src={qrCodeImage}
                  alt="青史小程序二维码"
                  className="w-48 h-48 mx-auto object-contain"
                />
              </div>
              <p className="text-xs text-qingshi-text/40">
                长按识别或微信扫一扫
              </p>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
