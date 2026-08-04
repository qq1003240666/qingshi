import careerBrowse from '../../assets/guide/career-browse.png';
import careerAdd from '../../assets/guide/career-add.png';
import careerShare from '../../assets/guide/career-share.png';
import careerDetail from '../../assets/guide/career-detail.png';

const CareerDemo = ({ activeStep }) => {
  const images = [
    { src: careerBrowse, alt: '浏览生涯' },
    { src: careerAdd, alt: '添加生涯' },
    { src: careerShare, alt: '分享生涯' },
    { src: careerDetail, alt: '显示事件' },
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

export default CareerDemo;