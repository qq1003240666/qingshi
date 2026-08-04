import capsuleHome from '../../assets/guide/capsule-home.png';
import capsuleAdd from '../../assets/guide/capsule-add.png';
import capsuleMine from '../../assets/guide/capsule-mine.png';
import capsuleView from '../../assets/guide/capsule-view.png';

const CapsuleDemo = ({ activeStep }) => {
  const images = [
    { src: capsuleHome, alt: '胶囊主页' },
    { src: capsuleAdd, alt: '新增胶囊' },
    { src: capsuleMine, alt: '我的胶囊' },
    { src: capsuleView, alt: '查看胶囊' },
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

export default CapsuleDemo;