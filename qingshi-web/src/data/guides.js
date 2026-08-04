// 各模块使用说明数据
export const guidesData = {
  career: {
    id: 'career',
    title: '生涯',
    icon: 'ScrollText',
    description: '以时间轴形式记录人生中的重要时刻，支持按年/月/日历三种视图切换。',
    color: '#A67C52',
    steps: [
      {
        title: '添加事件',
        desc: '点击右下角"+"按钮，开始记录你的人生故事',
      },
      {
        title: '填写内容',
        desc: '输入标题、时间、地点、详细内容',
      },
      {
        title: '选择标签',
        desc: '从20种标签中选择：工作、学习、旅行、家庭等',
      },
      {
        title: '上传照片',
        desc: '可选上传照片，让记忆更生动',
      },
      {
        title: '保存发布',
        desc: '点击保存，事件将出现在你的时间轴上',
      },
    ],
    features: [
      '按年/月/日历视图切换',
      '20种事件标签分类',
      '阶段事件记录',
      '生成分享页和二维码',
      'AI智能筛选（审核缘故暂不开放）',
    ],
  },
  tree: {
    id: 'tree',
    title: '族谱',
    icon: 'GitBranch',
    description: '绘制你的家族关系树，记录每一位家族成员的信息。',
    color: '#8a4b2a',
    steps: [
      {
        title: '添加成员',
        desc: '输入成员姓名、关系等基本信息',
      },
      {
        title: '设置关系',
        desc: '建立成员之间的关系连接',
      },
      {
        title: '邀请协作',
        desc: '邀请家人一起完善族谱',
      },
      {
        title: '族谱可视化',
        desc: '自动生成家族关系树',
      },
    ],
    features: [
      '多人协作编辑',
      '家族关系可视化',
      '成员信息管理',
      '家谱导入导出',
    ],
  },
  capsule: {
    id: 'capsule',
    title: '时光胶囊',
    icon: 'Clock',
    description: '给未来的自己或他人写一封信，设定解锁时间，到时才能打开。',
    color: '#C8956C',
    steps: [
      {
        title: '创建胶囊',
        desc: '点击创建，开始写信',
      },
      {
        title: '写信内容',
        desc: '写下你想对未来的话',
      },
      {
        title: '设定解锁时间',
        desc: '选择多久后解锁：1年、5年、10年...',
      },
      {
        title: '等待解锁',
        desc: '时间到后，收件人会收到通知',
      },
    ],
    features: [
      '给未来的自己写信',
      '给他人留言',
      '定时解锁提醒',
      '胶囊列表管理',
    ],
  },
  canvas: {
    id: 'canvas',
    title: '无限画布',
    icon: 'Image',
    description: '上传图片关联生涯经历，所有人共享一张大画布。',
    color: '#667eea',
    steps: [
      {
        title: '上传图片',
        desc: '选择一张有意义的照片',
      },
      {
        title: '关联生涯',
        desc: '选择关联的生涯事件',
      },
      {
        title: '放置画布',
        desc: '将图片放置在公共画布上',
      },
      {
        title: '他人查看',
        desc: '点击画布上的图片，查看他人的故事',
      },
    ],
    features: [
      '公共共享画布',
      '图片关联生涯',
      '发现他人故事',
      '缩放浏览',
    ],
  },
  message: {
    id: 'message',
    title: '消息中心',
    icon: 'Bell',
    description: '接收系统通知和审核消息，处理族谱成员申请等。',
    color: '#f59e0b',
    features: [
      '系统通知',
      '族谱成员审批',
      '生涯同步申请',
      '消息提醒',
    ],
  },
  organization: {
    id: 'organization',
    title: '组织关系',
    icon: 'Building',
    description: '管理组织/团体的成员关系，查看组织架构。',
    color: '#10b981',
    steps: [
      {
        title: '创建组织',
        desc: '输入组织名称和基本信息',
      },
      {
        title: '添加成员',
        desc: '邀请成员加入组织',
      },
      {
        title: '关系树',
        desc: '查看组织成员关系树',
      },
    ],
    features: [
      '组织创建',
      '成员管理',
      '组织关系树',
      '权限设置',
    ],
  },
};

// 功能特性数据
export const featuresData = [
  {
    icon: 'ScrollText',
    title: '生涯',
    description: '以时间轴形式记录人生中的重要时刻',
    features: ['按年/月/日历视图', '20种事件标签', 'AI智能筛选'],
    color: '#A67C52',
  },
  {
    icon: 'GitBranch',
    title: '族谱',
    description: '绘制家族关系树，记录每一位家族成员',
    features: ['多人协作编辑', '关系可视化', '家谱导入导出'],
    color: '#8a4b2a',
  },
  {
    icon: 'Clock',
    title: '时光胶囊',
    description: '给未来的自己或他人写一封信',
    features: ['定时解锁', '给他人留言', '胶囊管理'],
    color: '#C8956C',
  },
  {
    icon: 'Image',
    title: '无限画布',
    description: '上传图片关联生涯，共享大画布',
    features: ['公共画布', '关联生涯', '发现故事'],
    color: '#667eea',
  },
];

// 亮点数据
export const highlightsData = [
  { value: 20, suffix: '+', label: '种事件标签', desc: '工作、学习、旅行、家庭...' },
  { value: '∞', suffix: '', label: '永续存储', desc: '数据存至数十年甚至上百年' },
  { value: '∞', suffix: '', label: '协作族谱', desc: '多人共同编辑家族历史' },
];