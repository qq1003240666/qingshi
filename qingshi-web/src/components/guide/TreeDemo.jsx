import treeBrowse from '../../assets/guide/tree-browse.png';
import treeEasterEgg from '../../assets/guide/tree-easter-egg.png';
import treeEditRelation from '../../assets/guide/tree-edit-relation.png';
import treeAddUser from '../../assets/guide/tree-add-user.png';
import treePrivacy from '../../assets/guide/tree-privacy.png';

const TreeDemo = ({ activeStep }) => {
  const images = [
    { src: treeBrowse, alt: '预览族谱' },
    { src: treeEasterEgg, alt: '可操作菜单' },
    { src: treeEditRelation, alt: '修改家庭关系' },
    { src: treeAddUser, alt: '添加用户' },
    { src: treePrivacy, alt: '隐私设置' },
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

export default TreeDemo;