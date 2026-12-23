// 青灵主页和悬浮对话框共用，避免两处给出不同的输入提示。
export const assistantWelcome = [
	'你好，我是青灵。想从哪段故事开始？',
	'“爷爷年轻时做过什么？”\n“帮我总结去年的经历。”\n“帮我记录今天的家庭聚会。”',
	'我也可以帮你在族谱中找人、润色文字，或解答青史的使用问题。',
].join('\n\n')

let placeholder = '输入你想说的话'
// #ifndef H5
placeholder = '输入文字或按住说话'
// #endif
export const assistantPlaceholder = placeholder
