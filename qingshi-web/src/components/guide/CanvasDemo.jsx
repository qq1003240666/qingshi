import canvasPage from '../../assets/guide/canvas-page.png';
import canvasUpload from '../../assets/guide/canvas-upload.png';
import canvasLink from '../../assets/guide/canvas-link.png';
import canvasPosition from '../../assets/guide/canvas-position.png';

const CanvasDemo = ({ activeStep }) => {
  const images = [
    { src: canvasPage, alt: '画布页面' },
    { src: canvasUpload, alt: '上传&调整图片' },
    { src: canvasLink, alt: '关联生涯事件' },
    { src: canvasPosition, alt: '查看画布图片' },
  ];

  const current = images[activeStep] || images[0];

  return (
    <div className="w-full">
      <img
        src={current.src}
        alt={current.alt}
        className="w-full h-auto block"
        onError={(e) => {
          e.target.style.display = 'none';
        }}
      />
    </div>
  );
};

export default CanvasDemo;