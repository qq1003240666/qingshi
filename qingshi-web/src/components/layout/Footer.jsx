import { Link } from 'react-router-dom';

const footerLinks = [
  { name: '关于我们', href: '/about' },
  { name: '使用条款', href: '/legal/terms' },
  { name: '隐私政策', href: '/legal/privacy' },
];

export default function Footer() {
  return (
    <footer className="bg-qingshi-bg-dark text-qingshi-text-light">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col items-center space-y-4">
          {/* Logo */}
          <Link
            to="/"
            className="font-serif-cn text-2xl text-qingshi-text-light hover:text-qingshi-accent transition-colors"
          >
            青史
          </Link>

          {/* Links */}
          <nav className="flex flex-wrap justify-center gap-6 text-sm">
            {footerLinks.map((link) => (
              <Link
                key={link.name}
                to={link.href}
                className="text-qingshi-text-light/80 hover:text-qingshi-accent transition-colors"
              >
                {link.name}
              </Link>
            ))}
          </nav>

          {/* Copyright */}
          <p className="text-qingshi-text-light/60 text-sm text-center">
            © {new Date().getFullYear()} 青史. 保留所有权利.
          </p>
        </div>
      </div>
    </footer>
  );
}