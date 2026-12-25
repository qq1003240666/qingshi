<template>
	<scroll-view scroll-y class="create-page" show-scrollbar="false" enhanced>
		<view class="create-hero">
			<view class="folio-lines" aria-hidden="true"></view>
			<view class="create-hero-main">
				<text class="create-eyebrow">个人主页</text>
				<text class="create-title vus-fw-700">新建个人主页</text>
				<text class="create-desc">选择人物和生涯资料，再按提示上传网页 ZIP 包。</text>
			</view>
			<view class="create-step-chip">
				<text class="create-step-chip-num">{{ currentStep }}</text>
				<text class="create-step-chip-label">/ 3</text>
			</view>
		</view>

		<view class="create-steps">
			<view class="create-step-dot" :class="{ active: currentStep >= 1, done: currentStep > 1 }">
				<text class="vus-fs-10">{{ currentStep > 1 ? '✓' : '1' }}</text>
			</view>
			<view class="create-step-line" :class="{ done: currentStep > 1 }"></view>
			<view class="create-step-dot" :class="{ active: currentStep >= 2, done: currentStep > 2 }">
				<text class="vus-fs-10">{{ currentStep > 2 ? '✓' : '2' }}</text>
			</view>
			<view class="create-step-line" :class="{ done: currentStep > 2 }"></view>
			<view class="create-step-dot" :class="{ active: currentStep >= 3 }">
				<text class="vus-fs-10">3</text>
			</view>
		</view>

		<!-- 第一步：选择归属用户 -->
		<view v-if="currentStep === 1" class="create-panel">
			<text class="create-section-head vus-fs-13 vus-fw-700">第一步 · 选择归属用户</text>
			<text class="create-hint vus-fs-10">可以为本人，或你有管理权限的用户创建个人主页。</text>
			<view v-if="ownerLoading" class="create-loading">
				<text class="vus-fs-12">正在加载可管理用户...</text>
			</view>
			<scroll-view v-else scroll-y class="create-option-list" show-scrollbar="false">
				<view
					v-for="item in ownerList"
					:key="item.uid"
					class="create-owner-item"
					:class="{ active: ofUid === item.uid }"
					@click="selectOwner(item.uid)"
				>
					<image v-if="item.avatar_url" class="create-owner-avatar" :src="item.avatar_url" mode="aspectFill" @error="handleOwnerAvatarError(item)"></image>
					<view v-else class="create-owner-avatar create-avatar-placeholder">
						<text class="create-avatar-text vus-fs-12">{{ (item.nickname || '我').slice(0, 1) }}</text>
					</view>
					<view class="create-owner-info">
						<text class="vus-fs-12 vus-fw-600">{{ item.nickname || item.uid }}</text>
						<text class="create-owner-uid vus-fs-10">{{ item.uid === currentUid ? '本人' : '可管理用户' }}</text>
					</view>
					<view v-if="ofUid === item.uid" class="create-owner-check">
						<text class="vus-fs-10">✓</text>
					</view>
				</view>
			</scroll-view>
			<view class="create-step-btn" :class="{ disabled: !ofUid }" @click="goStep2">
				<text class="vus-fs-13 vus-fw-700">下一步：选择生涯数据</text>
			</view>
		</view>

		<!-- 第二步：选择生涯数据 -->
		<view v-else-if="currentStep === 2" class="create-panel">
			<text class="create-section-head vus-fs-13 vus-fw-700">第二步 · 选择可使用的生涯数据</text>
			<text class="create-hint vus-fs-10">主页通过生涯分享页取回事件数据并渲染。需要展示全部生涯时，可在新建分享时全选事件。</text>
			<view class="create-owner-line">
				<image
					v-if="ownerAvatarUrl"
					class="create-owner-line-avatar"
					:src="ownerAvatarUrl"
					mode="aspectFill"
					@error="handleOwnerAvatarError(selectedOwner)"
				></image>
				<view v-else class="create-owner-line-avatar create-avatar-placeholder">
					<text class="create-avatar-text vus-fs-10">{{ (ownerDisplayName || '用').slice(0, 1) }}</text>
				</view>
				<text class="vus-fs-10">主页归属：{{ ownerDisplayName }}</text>
			</view>
			<view v-if="shareLoading" class="create-loading">
				<text class="vus-fs-12">正在加载生涯分享页...</text>
			</view>
			<view v-else-if="!shareList.length" class="create-empty">
				<text class="vus-fs-12">该用户还没有生涯分享页</text>
				<view class="create-link-btn" @click="goCreateShare">
					<text class="vus-fs-10 vus-fw-600">去新建分享</text>
				</view>
			</view>
			<scroll-view v-else scroll-y class="create-option-list" show-scrollbar="false">
				<view
					v-for="item in shareList"
					:key="item.share_id"
					class="create-owner-item"
					:class="{ active: selectedShareId === item.share_id }"
					@click="selectShare(item.share_id)"
				>
					<view class="create-owner-info">
						<text class="vus-fs-12 vus-fw-600">{{ item.title || '未命名分享' }}</text>
						<text class="create-owner-uid vus-fs-10">{{ (item.event_ids && item.event_ids.length) || 0 }} 个生涯事件</text>
					</view>
					<view v-if="selectedShareId === item.share_id" class="create-owner-check">
						<text class="vus-fs-10">✓</text>
					</view>
				</view>
			</scroll-view>
			<view class="create-link-row" @click="goCreateShare">
				<text class="create-link-text vus-fs-10">还没有合适的分享？新建生涯分享 →</text>
			</view>
			<view class="create-link-row" @click="loadShareList">
				<text class="create-link-text vus-fs-10">{{ shareLoading ? '正在刷新分享列表...' : '刷新分享列表' }}</text>
			</view>
			<view class="create-step-btn" :class="{ disabled: !selectedShareId }" @click="goStep3">
				<text class="vus-fs-13 vus-fw-700">下一步：获取开发提示词</text>
			</view>
			<view class="create-back-link" @click="backToStep1">
				<text class="vus-fs-10">← 返回选择归属用户</text>
			</view>
		</view>

		<!-- 第三步：提示词 + 测试页 + 上传 -->
		<view v-else class="create-panel">
			<text class="create-section-head vus-fs-13 vus-fw-700">第三步 · 提示词与上传</text>
			<text class="create-hint vus-fs-10">您可以使用您的 WorkBuddy 等 AI 工具帮您制作一份个人主页。主页需要符合以下条件，请提前把这些限制告诉您的 AI 工具。</text>

			<view class="create-prompt-card">
				<view class="create-prompt-head">
					<text class="vus-fs-12 vus-fw-700">完整开发限制提示词</text>
					<view class="create-copy-btn" @click="copyPrompt">
						<text class="vus-fs-10">{{ promptCopied ? '已复制' : '复制' }}</text>
					</view>
				</view>
				<scroll-view scroll-y class="create-prompt-body" show-scrollbar="false">
					<text class="create-prompt-text vus-fs-10" user-select>{{ fullPromptText }}</text>
				</scroll-view>
			</view>

			<view class="create-test-card">
				<view class="create-test-head">
					<view class="create-test-head-main">
						<text class="vus-fs-12 vus-fw-700">专属测试页</text>
						<text class="create-test-head-desc vus-fs-10">先在电脑浏览器验证效果，确认无误再打包上传</text>
					</view>
					<view class="create-copy-btn" @click="copyVerifyUrl">
						<text class="vus-fs-10">{{ verifyCopied ? '已复制' : '复制链接' }}</text>
					</view>
				</view>
				<view class="create-test-url-box">
					<text class="create-test-url vus-fs-10" user-select>{{ verifyPageUrl }}</text>
				</view>
				<view class="create-test-tip">
					<view class="create-test-tip-dot"></view>
					<text class="create-test-tip-text vus-fs-10">在测试页「本地预览地址」填 http://localhost:5173/ ，再把下方生涯数据粘贴到「模拟生涯数据」，点击验证即可预览。</text>
				</view>
				<view class="create-test-career-btn" @click="copyCareerData">
					<text class="vus-fs-12 vus-fw-600">{{ careerCopying ? '正在生成...' : '复制选择生涯数据' }}</text>
				</view>
			</view>

			<view class="create-form-item">
				<text class="create-form-label vus-fs-12 vus-fw-600">标题（{{ title.length }}/50）</text>
				<input v-model="title" class="create-form-input vus-fs-12" type="text" maxlength="50" placeholder="请输入主页标题" />
			</view>
			<view class="create-form-item">
				<text class="create-form-label vus-fs-12 vus-fw-600">描述（{{ description.length }}/200）</text>
				<textarea v-model="description" class="create-form-textarea vus-fs-12" maxlength="200" placeholder="简单介绍这个主页的内容与用途"></textarea>
			</view>

			<view v-if="zipFile.path" class="create-file-card">
				<view class="create-file-info">
					<text class="create-file-name vus-fs-12 vus-fw-600">{{ zipFile.name }}</text>
					<text class="create-file-size vus-fs-10">{{ formatSizeText(zipFile.size) }}</text>
				</view>
				<view class="create-file-remove" @click="removeZipFile">×</view>
			</view>
			<view v-else class="create-file-picker" @click="chooseZipFile">
				<text class="create-file-picker-plus">+</text>
				<text class="vus-fs-12 vus-fw-600">选择 ZIP 文件</text>
			</view>
			<text class="create-hint vus-fs-10">仅支持 ZIP，大小不超过 {{ formatSizeText(MAX_ZIP_SIZE) }}，解压后需在根目录包含入口 index.html。</text>

			<view v-if="submitting" class="create-progress-panel">
				<text class="vus-fs-12 vus-fw-600">{{ progressText }}</text>
				<view class="create-progress-track">
					<view class="create-progress-bar" :style="{ width: `${uploadProgress}%` }"></view>
				</view>
			</view>

			<view class="create-submit-btn" :class="{ disabled: submitting }" @click="handleSubmit">
				<text class="vus-fs-14 vus-fw-700">{{ submitting ? '正在提交...' : '提交审核' }}</text>
			</view>
			<view class="create-back-link" @click="backToStep2">
				<text class="vus-fs-10">← 返回选择生涯数据</text>
			</view>
		</view>
	</scroll-view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { getCurrentUid, httpRequest } from '@/utils/request'
import { getUserinfos, getUserinfo } from '@/utils/userCache'
import { uploadFileWithSignature } from '@/utils/upload'
import { logInfo } from '@/utils/logger'
import { APP_CONFIG } from '@/config/app'
import { formatSizeText } from './shared'

const MAX_ZIP_SIZE = 3 * 1024 * 1024
const verifyPageUrl = `${APP_CONFIG.pagesBaseUrl}/?mode=verify`

const currentStep = ref(1)
const currentUid = ref('')
const ownerList = ref([])
const ownerLoading = ref(false)
const ofUid = ref('')
const shareList = ref([])
const shareLoading = ref(false)
const selectedShareId = ref('')
const title = ref('')
const description = ref('')
const zipFile = ref({ path: '', name: '', size: 0 })
const submitting = ref(false)
const uploadProgress = ref(0)
const progressText = ref('')
const promptCopied = ref(false)
const verifyCopied = ref(false)
const careerCopying = ref(false)

const ownerDisplayName = computed(() => {
	const target = ownerList.value.find(item => item.uid === ofUid.value)
	return target ? (target.nickname || target.uid) : ofUid.value
})

const selectedOwner = computed(() => ownerList.value.find(item => item.uid === ofUid.value) || null)
const ownerAvatarUrl = computed(() => String(selectedOwner.value?.avatar_url || ''))

const fullPromptText = `请和我一起为一个真实的人制作一份"个人主页"静态站点。它不是通用模板 Demo，而是一份有个人印记、内容密度足够、视觉完成度较高的作品级主页。

【开发目的】
1. 访客打开首屏就能记住这个人：姓名 / 头像 / 一句最有辨识度的介绍
2. 把这个人的生涯故事按清晰的叙事线索展开，而不是把数据平铺成列表
3. 成为可以在手机上流畅浏览、也值得被分享出去的个人展示页

【第一步：先做需求访谈，不要立刻写代码】
请以产品设计师 + 前端工程师的身份，先一次性向我提出下面这些问题，等我回答后再给方案与代码：
1. 这个主页属于谁？他/她最希望被记住的身份、标签或一句话介绍是什么？
2. 主页面向谁（亲友 / 后辈 / 同事 / 公开访客）？希望访客看完后的第一感受是什么（温暖、厚重、克制、文艺、专业、热烈……）？
3. 希望包含哪些模块（可多选，也可自行补充）：
   - 首屏主视觉（姓名、头像、一句话简介、快速跳转）
   - 人生时间轴 / 生涯年表（按年份分组，重要事件可展开或做成跨栏大卡）
   - 能力图 / 技能雷达图 / 性格标签云
   - 照片墙 / 影像画廊（分组、拼贴、点击放大）
   - 作品集 / 荣誉墙 / 里程碑
   - 足迹地图或城市列表
   - 亲友评价 / 寄语 / 推荐语
   - 家谱或人物关系示意
   - 联系方式 / 留言入口
4. 视觉偏好：配色（例：米白宣纸 + 赭石、墨绿 + 黄铜、深色 + 暖金）、字体气质（宋体 / 楷体 / 现代无衬线）、留白程度、圆角与装饰倾向、是否加入中式元素（印章、卷轴、纹样）
5. 交互偏好：页面结构（单页长滚动 / 多页导航）、滚动动效（淡入、视差、逐条浮现）、章节侧边导航、悬停细节、移动端优先还是桌面端优先、是否需要深色模式
6. 内容边界：哪些信息不能展示？数据为空时希望用什么兜底文案？

如果我没有回答或回答不完整，请基于"中式米白 + 赭石 + 暖金、克制的文艺感"给出 2 个方案（每个方案包含模块组合、视觉方向、首屏构图），让我选择后再开发。
在目标、模块、风格确认之前，不要直接输出代码。

【第二步：开发与设计要求】
1. 产出静态站点：页面数量不做限制，你可以自行设计单页或多页结构（可包含导航、子页面、详情页等），也可以参考成熟的 GitHub 个人主页 / 作品集项目来设计信息架构；站点会在 iframe（移动端 WebView）中访问，多页之间跳转必须使用相对路径
2. 至少 5 个视觉差异明显的内容区块，每个区块都要有独立的设计语言，不能只是同样的卡片重复堆叠
3. 移动端优先、桌面端自适应；首屏 3 秒内可见并可交互，避免一次性加载超大资源
4. 视觉质感：统一的字号层级与行高、8pt 间距节奏、克制的动效、图片按比例占位与懒加载、长文本可读性、点击态清晰
5. 定制化：围绕我提供的故事线做专属编排（如阶段主题色、关键事件跨栏大卡、照片墙不规则拼贴、数据可视化），避免通用渐变大标题、无意义图标墙、千篇一律的卡片
6. 空数据处理：events 可能为 0，字段可能缺失，请为每个区块设计体面的空态，不出现大片空白或破版
7. 可访问性：语义标签、对比度达标、桌面端键盘可操作

【数据注入方式】
父页面会在 iframe 加载完成后，通过 postMessage 多次发送数据。请监听 message 事件：
window.addEventListener('message', (e) => {
  if (e.data && e.data.type === 'qingshi:init') {
    const { owner, events, share_id, homepage } = e.data.data
  }
});

注入数据结构：
{
  "owner": { "uid": "", "nickname": "", "avatar_url": "", "introduction": "", "label": [], "birthday": "", "deathday": "", "gender": 0 },
  "events": [{
    "event_id": "", "title": "", "content": "", "start_date": "YYYY-MM-DD", "end_date": "",
    "is_phase_event": false, "event_tag": "record", "location": "",
    "media_list": [{ "media_id": "", "url": "", "type": "image", "caption": "" }]
  }],
  "share_id": "",
  "homepage": { "title": "", "description": "" }
}

字段说明（请按用途设计展示，缺失值一律兜底）：
- owner.uid：用户唯一标识，仅用于逻辑判断或调试，不建议直接展示给访客
- owner.nickname：姓名 / 称呼，用作首屏标题
- owner.avatar_url：头像地址，可能为空，为空时用首字或图形占位
- owner.introduction：一句话简介，可用作首屏副标题或关于我
- owner.label：标签数组，可用于身份标签、性格标签云、筛选
- owner.birthday / deathday：出生 / 逝世日期，均可能为空；有值时可用于纪念式展示
- owner.gender：性别标识，缺失或为 0 时按未知处理
- events[].event_id：事件唯一标识，用作锚点、展开详情或动画 key
- events[].title：事件标题
- events[].content：事件正文，可能较长，需处理换行、段落与折叠
- events[].start_date / end_date：起止日期（YYYY-MM-DD），end_date 可能为空表示持续或单点事件
- events[].is_phase_event：是否为阶段事件，true 适合做成章节封面或跨栏大卡
- events[].event_tag：事件类型标识，可用于筛选、配色或图标区分（具体取值以数据为准）
- events[].location：地点，可能为空，可用于足迹地图 / 城市列表
- events[].media_list：媒体数组，可能为空；url 为可直接访问的资源地址，type 为 image / video，caption 为图注
- share_id：本次分享标识，可用于分享入口或调试
- homepage.title / description：主页标题与描述，可用作文档标题和首屏文案
- events 按 start_date 升序，数量可能为 0，字段可能为空，请做好空值兜底
- 数据可能延迟到达：请先渲染骨架或空状态，收到 qingshi:init 后再渲染内容

【本地开发与预览（请按此流程先自测，再打包上传）】
1. 使用 Vite 初始化项目（npm create vite@latest），然后执行 npm install
2. vite.config.js 必须设置 base: './'，并固定开发端口：server: { port: 5173, strictPort: true }
3. 执行 npm run dev，确认可以在浏览器打开 http://localhost:5173/ 看到页面
4. 数据兜底：页面启动后先渲染骨架或空状态；若 3 秒内没有收到 qingshi:init，则尝试 fetch('./mock-career.json') 并用其中的数据渲染（该文件放在 public 目录，内容就是我复制给你的模拟生涯数据，仅用于本地调试）
5. 联调步骤：打开 https://pages.iyouwc.cn/?mode=verify ，在「本地预览地址」填 http://localhost:5173/ ，在「模拟生涯数据」粘贴我提供的 JSON，点击验证；确认页面能收到 qingshi:init 并正确渲染
6. 自测通过后执行 npm run build，把 dist 目录内的文件直接作为 ZIP 根目录（根目录必须是 index.html，不要再套一层 dist 文件夹），打包前可删除 mock-career.json 与本地兜底代码
7. 上传前请逐条核对下方规则；你也可以把这份提示词和生成结果交给 AI，让它按清单逐条检查并给出修改

【必须遵守的打包与安全规则，违反任意一条都会审核失败】
1. ZIP 根目录必须有 index.html 作为入口（允许多个页面共存，但入口必须是根目录的 index.html），不能再套一层同名文件夹
2. 所有资源使用相对路径且以 ./ 开头，禁止以 / 开头的绝对路径，禁止 ../ 跳出根目录
3. 所有依赖（框架、字体、图标、样式库）必须打包进 ZIP；禁止任何外链 CDN、Google Fonts、字体图标 CDN、图片占位服务（unsplash、picsum、placehold 等）
4. 只允许两类图片：ZIP 内本地图片、注入数据中的 owner.avatar_url 与 events[].media_list[].url
5. ZIP 不超过 3MB，解压后总大小不超过 5MB；不要打包测试文件、node_modules、.git、日志等无用文件
6. 禁止 eval、new Function、document.cookie、localStorage、sessionStorage、parent/top/opener、document.referrer/domain、动态 import()、WebSocket、sendBeacon
7. 禁止向任何外部域名发起 fetch / XMLHttpRequest / axios 请求
8. 禁止跳转外部链接（target="_blank"、location.href 指向站外）
9. 使用 Vite 时必须配置 base: './'；使用 Webpack 时必须配置 publicPath: './'；public/ 目录中的资源请改用相对路径引用
10. 内容不得包含违法、违规、涉政、涉黄、涉暴等敏感信息

【交付要求】
1. 先给方案（模块组合 + 视觉方向 + 首屏构图），我确认后再给代码
2. 代码请一次性给出完整的 HTML / CSS / JS 文件清单与内容，我复制后自行打包成 ZIP 上传
3. 最后附一段自查清单，逐条说明是否满足上述限制与设计要求`

onLoad(async (options = {}) => {
	const uid = getCurrentUid()
	currentUid.value = uid
	if (!uid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	await loadOwnerList()
	// 从生涯页「访问主页 → 新建主页」进入时，预选归属用户
	const targetOfUid = String(options?.of_uid || '').trim()
	if (targetOfUid && ownerList.value.some(item => item.uid === targetOfUid)) {
		ofUid.value = targetOfUid
	}
})

onShow(async () => {
	// 从新建分享页返回时刷新分享列表
	if (currentStep.value === 2 && ofUid.value) {
		await loadShareList()
	}
})

async function loadOwnerList() {
	ownerLoading.value = true
	try {
		const me = await getUserinfo(currentUid.value).catch(() => ({}))
		const list = [{
			uid: currentUid.value,
			nickname: String(me?.nickname || ''),
			avatar_url: String(me?.avatar_display_url || me?.avatar || me?.avatar_url || '')
		}]
		const response = await httpRequest('/get_manageable_tmp_user_list', {}, { showErrorToast: false })
		const uidList = response?.code === 200 && Array.isArray(response?.data?.list)
			? response.data.list.map(item => String(item || '').trim()).filter(Boolean)
			: []
		const infoMap = await getUserinfos(uidList)
		const infos = uidList.map(uid => {
			const info = infoMap[uid] || {}
			return {
				uid,
				nickname: String(info?.nickname || ''),
				avatar_url: String(info?.avatar_display_url || info?.avatar || info?.avatar_url || '')
			}
		})
		infos.forEach((info) => {
			if (info.uid && info.uid !== currentUid.value) {
				list.push(info)
			}
		})
		ownerList.value = list
		if (!ofUid.value) {
			ofUid.value = currentUid.value
		}
	} finally {
		ownerLoading.value = false
	}
}

let shareRequestSeq = 0

async function loadShareList() {
	const requestSeq = ++shareRequestSeq
	const targetUid = String(ofUid.value || '').trim()
	if (!targetUid) {
		shareList.value = []
		return
	}
	shareLoading.value = true
	try {
		const response = await httpRequest('/get_share_list', { target_uid: targetUid }, { showErrorToast: false })
		// 归属用户已切换或已有更新的请求时，丢弃这次结果，避免旧数据覆盖
		if (requestSeq !== shareRequestSeq || targetUid !== String(ofUid.value || '').trim()) {
			return
		}
		shareList.value = response?.code === 200 && Array.isArray(response?.data?.share_list)
			? response.data.share_list
			: []
	} catch (error) {
		logInfo('加载生涯分享列表失败', { error: String(error?.message || error) })
		if (requestSeq === shareRequestSeq) {
			shareList.value = []
		}
	} finally {
		if (requestSeq === shareRequestSeq) {
			shareLoading.value = false
		}
	}
}

function handleOwnerAvatarError(item) {
	// 头像加载失败时回退到昵称首字占位，避免列表出现空白头像
	if (item) {
		item.avatar_url = ''
	}
}

function selectOwner(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return
	}
	ofUid.value = safeUid
	selectedShareId.value = ''
	shareList.value = []
}

function selectShare(shareId) {
	selectedShareId.value = String(shareId || '').trim()
}

async function goStep2() {
	if (!ofUid.value) {
		uni.showToast({ title: '请选择归属用户', icon: 'none' })
		return
	}
	currentStep.value = 2
	// 进入第二步时按当前归属用户重新拉取全部分享生涯，避免使用预取时的旧结果
	await loadShareList()
}

function goStep3() {
	if (!selectedShareId.value) {
		uni.showToast({ title: '请选择生涯分享页', icon: 'none' })
		return
	}
	currentStep.value = 3
}

function backToStep1() {
	currentStep.value = 1
}

function backToStep2() {
	currentStep.value = 2
}

function goCreateShare() {
	if (!ofUid.value) {
		return
	}
	uni.navigateTo({ url: '/pages/career/sub/shareCreate?target_uid=' + ofUid.value })
}

function copyPrompt() {
	uni.setClipboardData({
		data: fullPromptText,
		success: () => {
			promptCopied.value = true
			uni.showToast({ title: '提示词已复制', icon: 'none' })
			setTimeout(() => { promptCopied.value = false }, 2000)
		}
	})
}

function copyVerifyUrl() {
	uni.setClipboardData({
		data: verifyPageUrl,
		success: () => {
			verifyCopied.value = true
			uni.showToast({ title: '测试页地址已复制', icon: 'none' })
			setTimeout(() => { verifyCopied.value = false }, 2000)
		}
	})
}

function buildOwnerPayload(ownerInfo) {
	const info = ownerInfo || {}
	let gender = 0
	if (typeof info.gender === 'number') {
		gender = info.gender
	} else if (info.gender === '男' || info.gender === '1') {
		gender = 1
	} else if (info.gender === '女' || info.gender === '2') {
		gender = 2
	}
	return {
		uid: ofUid.value,
		nickname: String(info.nickname || info.username || ''),
		avatar_url: String(info.avatar_display_url || info.avatar_url || info.avatar || ''),
		introduction: String(info.bio || info.introduction || info.summary || ''),
		label: Array.isArray(info.label) ? info.label : [],
		birthday: String(info.birthday || ''),
		deathday: String(info.deathday || ''),
		gender
	}
}

function mapEventForInjection(evt) {
	const rawMedia = evt?.media_list || evt?.mediaList || evt?.media || []
	let locationStr = ''
	if (typeof evt?.location === 'string') {
		locationStr = evt.location
	} else if (evt?.location && typeof evt.location === 'object') {
		locationStr = String(evt.location.name || evt.location.address || '').trim()
	}
	return {
		event_id: String(evt?.event_id || ''),
		title: String(evt?.title || ''),
		content: String(evt?.content || evt?.description || ''),
		start_date: String(evt?.start_date || evt?.date || ''),
		end_date: String(evt?.end_date || ''),
		is_phase_event: !!(evt?.is_phase_event || evt?.is_Stage),
		event_tag: String(evt?.event_tag || evt?.label || 'record'),
		location: locationStr,
		media_list: Array.isArray(rawMedia)
			? rawMedia.filter(Boolean).map((media) => {
				const contentType = String(media?.content_type || '').toLowerCase()
				const mediaType = String(media?.type || media?.media_type || '').toLowerCase()
				let type = 'image'
				if (mediaType === 'video' || contentType.startsWith('video')) {
					type = 'video'
				}
				return {
					media_id: String(media?.media_id || media?.upload_file_id || ''),
					url: String(media?.url || ''),
					type,
					caption: String(media?.caption || media?.title || '')
				}
			})
			: []
	}
}

async function copyCareerData() {
	if (!selectedShareId.value) {
		uni.showToast({ title: '请先选择生涯分享页', icon: 'none' })
		return
	}
	if (careerCopying.value) {
		return
	}
	careerCopying.value = true
	try {
		const response = await httpRequest('/homepage/get_homepage_share_data', {
			share_id: selectedShareId.value
		}, { showErrorToast: false })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '获取生涯数据失败', icon: 'none' })
			return
		}
		const eventList = Array.isArray(response?.data?.events) ? response.data.events : []
		const ownerInfo = response?.data?.owner || {}
		const payload = {
			owner: buildOwnerPayload(ownerInfo),
			events: eventList.map(mapEventForInjection),
			share_id: selectedShareId.value,
			homepage: {
				title: String(title.value || '').trim() || '个人主页',
				description: String(description.value || '').trim()
			}
		}
		uni.setClipboardData({
			data: JSON.stringify(payload, null, 2),
			success: () => {
				uni.showToast({ title: `已复制 ${eventList.length} 个生涯事件`, icon: 'none' })
			},
			fail: () => {
				uni.showToast({ title: '复制失败', icon: 'none' })
			}
		})
	} catch (error) {
		logInfo('复制生涯数据失败', { error: String(error?.message || error) })
		uni.showToast({ title: '复制失败', icon: 'none' })
	} finally {
		careerCopying.value = false
	}
}

function chooseZipFile() {
	// #ifdef MP-WEIXIN
	uni.chooseMessageFile({
		count: 1,
		type: 'file',
		extension: ['zip'],
		success: (result) => {
			const fileItem = Array.isArray(result?.tempFiles) ? result.tempFiles[0] : null
			const filePath = String(fileItem?.path || '').trim()
			const fileName = String(fileItem?.name || '').trim()
			const fileSize = Number(fileItem?.size || 0)
			if (!filePath || !fileName) {
				return
			}
			if (!fileName.toLowerCase().endsWith('.zip')) {
				uni.showToast({ title: '请选择 ZIP 文件', icon: 'none' })
				return
			}
			if (fileSize > MAX_ZIP_SIZE) {
				uni.showToast({ title: `文件不能超过${formatSizeText(MAX_ZIP_SIZE)}`, icon: 'none' })
				return
			}
			zipFile.value = { path: filePath, name: fileName, size: fileSize }
		},
		fail: (error) => {
			const errorMessage = String(error?.errMsg || '')
			if (errorMessage.includes('cancel')) {
				return
			}
			logInfo('选择 ZIP 文件失败', { error: errorMessage || error })
			uni.showToast({ title: '选择文件失败', icon: 'none' })
		}
	})
	// #endif
	// #ifndef MP-WEIXIN
	uni.showToast({ title: '当前平台暂不支持选择文件', icon: 'none' })
	// #endif
}

function removeZipFile() {
	zipFile.value = { path: '', name: '', size: 0 }
}

async function handleSubmit() {
	if (submitting.value) {
		return
	}
	if (!ofUid.value) {
		uni.showToast({ title: '请选择归属用户', icon: 'none' })
		return
	}
	if (!selectedShareId.value) {
		uni.showToast({ title: '请选择生涯分享页', icon: 'none' })
		return
	}
	const safeTitle = String(title.value || '').trim()
	const safeDescription = String(description.value || '').trim()
	if (!safeTitle) {
		uni.showToast({ title: '请输入主页标题', icon: 'none' })
		return
	}
	if (safeTitle.length > 50) {
		uni.showToast({ title: '标题不能超过50字', icon: 'none' })
		return
	}
	if (safeDescription.length > 200) {
		uni.showToast({ title: '描述不能超过200字', icon: 'none' })
		return
	}
	if (!zipFile.value.path) {
		uni.showToast({ title: '请选择 ZIP 文件', icon: 'none' })
		return
	}
	const safeCurrentUid = getCurrentUid()
	if (!safeCurrentUid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}

	submitting.value = true
	uploadProgress.value = 0
	progressText.value = '正在获取上传凭证...'
	try {
		if (Number(zipFile.value.size || 0) > MAX_ZIP_SIZE) {
			uni.showToast({ title: `文件不能超过${formatSizeText(MAX_ZIP_SIZE)}`, icon: 'none' })
			return
		}
		// 1. 获取主页 ZIP 专用 bucket 直传凭证（服务端预生成 homepage_id，首次版本固定 v1）
		const signatureResponse = await httpRequest('/homepage/get_zip_upload_signature', {
			mode: 'create',
			of_uid: ofUid.value,
			file_name: zipFile.value.name,
			file_size: zipFile.value.size
		})
		if (signatureResponse?.code !== 200) {
			uni.showToast({ title: signatureResponse?.message || '获取上传凭证失败', icon: 'none' })
			return
		}
		const signature = signatureResponse?.data || {}
		logInfo('获取主页 ZIP 上传凭证成功', { homepage_id: signature.homepage_id, version: signature.version })

		// 2. 直传 ZIP 到主页专用 bucket（不经通用配额预占/确认）
		progressText.value = '正在上传压缩包...'
		const uploadResult = await uploadFileWithSignature({
			filePath: zipFile.value.path,
			fileName: zipFile.value.name,
			signature,
			onProgress: (progress) => {
				uploadProgress.value = Number(progress || 0)
				progressText.value = `正在上传压缩包 ${uploadProgress.value}%`
			}
		})
		if (uploadResult?.code !== 200) {
			uni.showToast({ title: uploadResult?.message || '上传失败', icon: 'none' })
			return
		}
		logInfo('主页 ZIP 上传成功', { object_key: signature.object_key, homepage_id: signature.homepage_id })

		// 3. 提交审核（后端 HEAD 校验 ZIP 后建主页与解压任务）
		uploadProgress.value = 100
		progressText.value = '正在提交审核...'
		const submitResponse = await httpRequest('/homepage/submit_audit', {
			homepage_id: signature.homepage_id,
			of_uid: ofUid.value,
			bind_share_id: selectedShareId.value,
			title: safeTitle,
			description: safeDescription
		})
		if (submitResponse?.code !== 200) {
			uni.showToast({ title: submitResponse?.message || '提交审核失败', icon: 'none' })
			return
		}
		logInfo('主页提交审核成功', submitResponse?.data || {})
		uni.showToast({ title: '已提交，正在解压处理', icon: 'none' })
		setTimeout(() => {
			uni.navigateBack({ delta: 1 })
		}, 600)
	} finally {
		submitting.value = false
	}
}
</script>

<style scoped>
.create-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.create-hero,
.create-panel,
.create-progress-panel,
.create-steps {
	box-sizing: border-box;
	background: var(--vus-surface-card);
	border-radius: 30rpx;
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.create-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f2e2ce);
	margin-bottom: 24rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
}

.create-hero-main {
	position: relative;
	z-index: 1;
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.folio-lines {
	position: absolute;
	inset: 10rpx;
	border: 4rpx double rgba(157, 113, 63, 0.22);
	border-radius: 20rpx;
	pointer-events: none;
}

.create-step-chip {
	position: relative;
	z-index: 1;
	min-width: 104rpx;
	height: 96rpx;
	padding: 0 20rpx;
	border-radius: 24rpx;
	background: rgba(255, 250, 243, 0.78);
	border: 2rpx solid rgba(166, 124, 82, 0.26);
	display: flex;
	align-items: baseline;
	justify-content: center;
	flex-shrink: 0;
	box-shadow: 0 12rpx 26rpx rgba(126, 82, 52, 0.12);
}

.create-step-chip-num {
	font-size: 44rpx;
	font-weight: 700;
	line-height: 96rpx;
	color: var(--vus-accent);
}

.create-step-chip-label {
	font-size: 22rpx;
	color: #a18d7f;
}

.create-eyebrow {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 23rpx;
	letter-spacing: 2rpx;
	color: var(--vus-accent);
}

.create-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	font-size: 44rpx;
	line-height: 1.25;
	letter-spacing: 2rpx;
	color: var(--vus-primary-dark);
}

.create-desc,
.create-hint {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.create-steps {
	display: flex;
	align-items: center;
	padding: 24rpx 36rpx;
	margin-bottom: 22rpx;
}

.create-step-dot {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	color: var(--vus-primary);
	background: rgba(248, 241, 232, 0.9);
	border: 2rpx solid rgba(166, 124, 82, 0.28);
	flex-shrink: 0;
}

.create-step-dot.active {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	border-color: transparent;
	color: var(--vus-bg-card);
}

.create-step-dot.done {
	background: rgba(126, 82, 52, 0.14);
	border-color: rgba(126, 82, 52, 0.3);
	color: var(--vus-accent);
}

.create-step-line {
	flex: 1;
	height: 2rpx;
	margin: 0 12rpx;
	background: rgba(166, 124, 82, 0.24);
}

.create-step-line.done {
	background: rgba(126, 82, 52, 0.6);
}

.create-panel {
	padding: 28rpx;
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.create-section-head {
	color: var(--vus-primary-dark);
	line-height: 1.4;
	padding-left: 18rpx;
	border-left: 6rpx solid #b98a5e;
	border-radius: 4rpx;
}

.create-loading,
.create-empty {
	padding: 40rpx 0;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
	color: var(--vus-text-secondary);
}

.create-link-btn {
	padding: 14rpx 34rpx;
	border-radius: 999rpx;
	background: rgba(126, 82, 52, 0.1);
	color: var(--vus-accent);
}

.create-option-list {
	height: 420rpx;
	border-radius: 24rpx;
	background: rgba(248, 241, 232, 0.6);
	box-sizing: border-box;
	padding: 12rpx;
}

.create-owner-item {
	display: flex;
	align-items: center;
	gap: 18rpx;
	padding: 18rpx 20rpx;
	border-radius: 22rpx;
	margin-bottom: 12rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid transparent;
}

.create-owner-item.active {
	border-color: rgba(126, 82, 52, 0.5);
	background: rgba(255, 249, 240, 0.98);
}

.create-owner-avatar {
	width: 76rpx;
	height: 76rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.28);
}

.create-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.create-avatar-text {
	color: var(--vus-accent);
}

.create-owner-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	color: var(--qs-ink);
}

.create-owner-uid {
	color: var(--vus-text-secondary);
}

.create-owner-check {
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	flex-shrink: 0;
}

.create-owner-line {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 14rpx 20rpx;
	border-radius: 18rpx;
	background: rgba(248, 241, 232, 0.9);
	color: var(--vus-primary-dark);
}

.create-owner-line-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.24);
}

.create-link-row {
	text-align: center;
	padding: 6rpx 0;
}

.create-link-text {
	color: var(--vus-accent);
}

.create-back-link {
	text-align: center;
	padding: 8rpx 0 4rpx;
	color: var(--vus-text-secondary);
}

.create-form-item {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.create-form-label {
	color: var(--vus-primary-dark);
}

.create-form-input {
	min-height: 84rpx;
	padding: 0 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	color: var(--qs-ink);
	box-sizing: border-box;
}

.create-form-textarea {
	min-height: 180rpx;
	padding: 20rpx 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	color: var(--qs-ink);
	box-sizing: border-box;
	width: 100%;
	line-height: 1.7;
}

.create-prompt-card,
.create-test-card {
	padding: 22rpx;
	border-radius: 24rpx;
	background: rgba(248, 241, 232, 0.86);
	border: 2rpx solid rgba(208, 184, 156, 0.24);
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.create-test-card {
	padding: 24rpx;
	gap: 16rpx;
}

.create-test-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
}

.create-test-head-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	color: var(--vus-primary-dark);
}

.create-test-head-desc {
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

.create-test-url-box {
	padding: 18rpx 20rpx;
	border-radius: 18rpx;
	background: rgba(255, 255, 255, 0.96);
	border: 2rpx dashed rgba(166, 124, 82, 0.34);
}

.create-test-tip {
	display: flex;
	gap: 12rpx;
	padding: 16rpx 18rpx;
	border-radius: 18rpx;
	background: rgba(126, 82, 52, 0.06);
}

.create-test-tip-dot {
	width: 10rpx;
	height: 10rpx;
	border-radius: 50%;
	background: #b98a5e;
	margin-top: 12rpx;
	flex-shrink: 0;
}

.create-test-tip-text {
	flex: 1;
	min-width: 0;
	line-height: 1.7;
	color: #7a6858;
}

.create-test-career-btn {
	min-height: 80rpx;
	border-radius: 20rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.18);
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.create-test-career-btn:active {
	transform: scale(0.99);
	opacity: 0.92;
}

.create-prompt-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	color: var(--vus-primary-dark);
}

.create-copy-btn {
	padding: 8rpx 24rpx;
	border-radius: 999rpx;
	background: rgba(126, 82, 52, 0.12);
	color: var(--vus-accent);
}

.create-copy-btn.primary {
	padding: 14rpx 30rpx;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
}

.create-prompt-body {
	height: 560rpx;
	border-radius: 18rpx;
	background: var(--vus-surface-card);
	padding: 18rpx;
	box-sizing: border-box;
}

.create-prompt-text {
	line-height: 1.8;
	color: var(--vus-primary-dark);
	white-space: pre-wrap;
	word-break: break-all;
}

.create-test-url {
	line-height: 1.7;
	color: var(--vus-accent);
	word-break: break-all;
}

.create-file-picker {
	min-height: 180rpx;
	border-radius: 22rpx;
	border: 2rpx dashed rgba(138, 93, 58, 0.32);
	background: rgba(248, 241, 232, 0.6);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 14rpx;
	color: var(--vus-accent);
}

.create-file-picker-plus {
	font-size: 48rpx;
	line-height: 1;
}

.create-file-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 22rpx 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
}

.create-file-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.create-file-name {
	color: var(--qs-ink);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.create-file-size {
	color: var(--vus-text-secondary);
}

.create-file-remove {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: var(--qs-brand-deep);
	flex-shrink: 0;
}

.create-progress-panel {
	padding: 24rpx 28rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
	color: var(--vus-primary-dark);
}

.create-progress-track {
	height: 16rpx;
	border-radius: 999rpx;
	background: rgba(248, 241, 232, 0.92);
	overflow: hidden;
}

.create-progress-bar {
	height: 100%;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	transition: width 0.2s ease;
}

.create-step-btn {
	min-height: 92rpx;
	border-radius: 26rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 14rpx 28rpx rgba(126, 82, 52, 0.2);
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.create-step-btn:active {
	transform: scale(0.99);
	opacity: 0.92;
}

.create-step-btn.disabled {
	opacity: 0.55;
	box-shadow: none;
}

.create-submit-btn {
	min-height: 96rpx;
	border-radius: 28rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 16rpx 32rpx rgba(126, 82, 52, 0.24);
	margin-bottom: 10rpx;
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.create-submit-btn:active {
	transform: scale(0.99);
	opacity: 0.92;
}

.create-submit-btn.disabled {
	opacity: 0.6;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.create-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.create-hero {
		padding: 28px 32px;
		border-radius: 16px;
	}

	.create-steps {
		padding: 16px 28px;
		border-radius: 16px;
	}

	.create-panel {
		padding: 24px 28px;
		border-radius: 16px;
	}

	.create-option-list {
		height: 360px;
	}

	.create-option-list :deep(.uni-scroll-view-content) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		align-content: start;
		grid-auto-rows: max-content;
		gap: 16px;
	}

	.create-owner-item {
		padding: 14px 16px;
	}

	.create-prompt-body {
		height: 420px;
	}

	.create-file-picker {
		min-height: 120px;
	}

	.create-form-textarea {
		min-height: 120px;
	}

	.create-step-btn,
	.create-submit-btn {
		min-height: 52px;
	}
}
/* #endif */

.create-form-input, .create-form-textarea { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.create-form-input:focus-within, .create-form-textarea:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.create-submit-btn { background: var(--qs-action); color: #fffaf2; border-radius: 999rpx; }
.create-submit-btn:active { opacity: .82; }
.create-panel { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
.create-form-label { font-weight: 600; color: var(--vus-text-title); }
@media (orientation: landscape) and (max-height: 540px) {
	.create-form-input, .create-form-textarea { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.create-form-input { height: 44px; padding: 0 12px; }
	.create-submit-btn { font-size: 15px; min-height: 42px; line-height: 42px; padding-top: 0; padding-bottom: 0; }
	.create-panel { border-radius: 14px; padding: 14px; }
	.create-form-label { font-size: 14px; }
}
.create-owner-item { min-width: 0; box-sizing: border-box; }
</style>
