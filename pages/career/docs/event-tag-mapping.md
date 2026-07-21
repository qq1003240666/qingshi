# event_tag 统一映射表

## 说明

`event_tag` 是生涯事件（`career_events`）和生涯时间轴（`career_timeline.event_list`）中标记事件类型的字段。

本映射表是前端和后端的唯一数据来源，定义在 `pages/career/useCareerDisplay.js` 的 `CAREER_EVENT_TAG_OPTIONS` 常量中。

所有页面通过以下函数获取映射值：

- `getCareerTagLabel(tag)` → 中文显示
- `getCareerTagIcon(tag)` → 图标路径
- `getCareerLabelTheme(tag)` → 颜色主题

## 完整映射表

| value (event_tag) | label (中文) | icon (图标路径) |
|---|---|---|
| `record` | 记录 | `/static/event/记录.png` |
| `birthday` | 生日 | `/static/event/生日.png` |
| `happy` | 开心 | `/static/event/喜欢.png` |
| `family` | 家庭 | `/static/event/日常.png` |
| `friend` | 朋友 | `/static/event/喜欢.png` |
| `party` | 聚会 | `/static/event/喜欢.png` |
| `festival` | 节日 | `/static/event/生日.png` |
| `work` | 工作 | `/static/event/工作.png` |
| `study` | 学习 | `/static/event/学习.png` |
| `growth` | 成长 | `/static/event/成长.png` |
| `achievement` | 成就 | `/static/event/成就.png` |
| `challenge` | 挑战 | `/static/event/挑战.png` |
| `idea` | 想法 | `/static/event/想法.png` |
| `memorial` | 纪念 | `/static/event/总结.png` |
| `summary` | 总结 | `/static/event/总结.png` |
| `travel` | 旅行 | `/static/event/旅游.png` |
| `scenery` | 风景 | `/static/event/旅游.png` |
| `food` | 美食 | `/static/event/美食.png` |
| `memory` | 回忆 | `/static/event/记录.png` |
| `sad` | 伤心 | `/static/event/伤心.png` |

## 默认值

- 前端未知 tag 默认显示：标签 `记录`，图标 `/static/event/记录.png`，颜色 `record` 主题
- 后端写入默认值：`event_tag` 不传时前端默认 `record`

## 使用页面

- `pages/career/career.vue`
- `pages/career/careerDetail.vue`
- `pages/career/eventDetail.vue`
- `pages/career/addEvent.vue`
- `pages/career/editEvent.vue`
- `pages/career/shareCreate.vue`
- `pages/career/shareView.vue`
- `pages/career/components/EventForm.vue`

## 新增/修改标签

1. 修改 `CAREER_EVENT_TAG_OPTIONS` 数组
2. 修改 `TAG_THEME_MAP` 添加对应颜色主题
3. 确保 `/static/event/` 下对应图标文件存在
4. 所有页面自动生效，无需逐个修改
