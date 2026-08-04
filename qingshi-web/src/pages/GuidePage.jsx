import { useParams, Navigate } from 'react-router-dom';
import GuideHome from '../components/guide/GuideHome';
import CareerGuide from '../components/guide/CareerGuide';
import TreeGuide from '../components/guide/TreeGuide';
import CapsuleGuide from '../components/guide/CapsuleGuide';
import CanvasGuide from '../components/guide/CanvasGuide';
import MessageGuide from '../components/guide/MessageGuide';
import OrganizationGuide from '../components/guide/OrganizationGuide';

export default function GuidePage() {
  const { module } = useParams();

  // 如果没有指定模块，显示总览页
  if (!module) {
    return <GuideHome />;
  }

  // 根据模块参数渲染对应的说明组件
  const guideComponents = {
    career: CareerGuide,
    tree: TreeGuide,
    capsule: CapsuleGuide,
    canvas: CanvasGuide,
    message: MessageGuide,
    organization: OrganizationGuide,
  };

  const GuideComponent = guideComponents[module];

  if (!GuideComponent) {
    return <Navigate to="/guide" replace />;
  }

  return <GuideComponent />;
}