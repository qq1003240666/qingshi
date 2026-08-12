<template>
	<view class="qs-page myspace-page">
		<!-- 顶部配额卡片 -->
		<view class="quota-card" @click="goRecharge">
			<view class="quota-card-header">
				<view class="quota-card-title-wrap">
					<text class="quota-card-icon">🗂️</text>
					<text class="quota-card-title">我的配额</text>
				</view>
				<text class="quota-card-action">去充值 ›</text>
			</view>
			<view class="quota-card-body">
				<view class="quota-block">
					<view class="quota-block-label">
						<text class="quota-block-dot space-dot"></text>
						<text class="quota-block-name">空间配额</text>
					</view>
					<view class="quota-block-row">
						<text class="quota-block-num">{{ quota.spaceUsed }}</text>
						<text class="quota-block-sep">/</text>
						<text class="quota-block-total">{{ quota.spaceTotal }}</text>
						<text class="quota-block-unit">个</text>
					</view>
					<view class="quota-progress">
						<view class="quota-progress-fill space-fill" :style="{ width: spacePercent + '%' }"></view>
					</view>
					<text class="quota-block-hint">剩余 {{ quota.spaceTotal - quota.spaceUsed }} 个空间</text>
				</view>
				<view class="quota-card-divider"></view>
				<view class="quota-block">
					<view class="quota-block-label">
						<text class="quota-block-dot audit-dot"></text>
						<text class="quota-block-name">审核次数</text>
						<text class="quota-month-tag">本月</text>
					</view>
					<view class="quota-block-row">
						<text class="quota-block-num quota-num-highlight">{{ quota.auditRemaining }}</text>
						<text class="quota-block-total">/ {{ quota.auditTotal }}</text>
						<text class="quota-block-unit">次</text>
					</view>
					<view class="quota-progress">
						<view class="quota-progress-fill audit-fill" :style="{ width: auditPercent + '%' }"></view>
					</view>
					<text class="quota-block-hint">每月1号0点自动重置</text>
				</view>
			</view>
		</view>

		<!-- 列表 -->
		<scroll-view scroll-y class="list-scroll" @scrolltolower="loadMore">
			<view v-if="loading && homepageList.length === 0" class="status-box">
				<text class="status-text">正在加载...</text>
			</view>
			<view v-else-if="homepageList.length === 0" class="empty-box">
				<text class="empty-icon">◯</text>
				<text class="empty-text">还没有个人空间</text>
				<text class="empty-sub">点击下方 + 创建你的第一个空间</text>
			</view>
			<view v-else class="list-inner">
				<view v-for="item in homepageList" :key="item.homepage_id" class="qs-panel list-card"
					@click="goDetail(item.homepage_id)">
					<view class="card-top">
						<text class="card-title">{{ item.title || '未命名主页' }}</text>
						<text class="card-status" :class="'status-' + item.status">{{ statusLabel(item.status) }}</text>
					</view>
					<view class="card-meta">
						<text class="card-meta-text">v{{ item.version }}</text>
						<text class="card-meta-text">{{ formatFileSize(item.file_size) }}</text>
						<text class="card-meta-text">{{ formatDate(item.created_at) }}</text>
					</view>
					<view v-if="item.status === 'rejected' && item.reject_reason" class="card-reject">
						<text class="card-reject-text">{{ item.reject_reason }}</text>
					</view>
					<view v-if="item.status === 'active'" class="card-stats">
						<text class="card-stat">浏览 {{ item.view_count }}</text>
					</view>
				</view>
				<view v-if="loading" class="load-more-text">加载中...</view>
				<view v-else-if="noMore && homepageList.length > 0" class="load-more-text">没有更多了</view>
			</view>

			<!-- 使用说明入口（始终位于列表最末） -->
			<view class="guide-entry" @click="openGuide">
				<text class="guide-entry-icon">📖</text>
				<text class="guide-entry-text">使用说明</text>
				<text class="guide-entry-arrow">›</text>
			</view>

			<!-- 浏览他人主页 -->
			<view class="explore-card" @click="goExploreHomepages">
				<view class="explore-deco"></view>
				<view class="explore-deco-2"></view>
				<view class="explore-left">
					<text class="explore-emoji">🧭</text>
				</view>
				<view class="explore-middle">
					<text class="explore-title">浏览他人的主页</text>
					<text class="explore-sub">跳转到无限画布，发现更多精彩个人主页</text>
					<text class="explore-coord">坐标 X 30000 · Y 100000</text>
				</view>
				<view class="explore-right">
					<text class="explore-btn">立即前往</text>
				</view>
			</view>
		</scroll-view>

		<!-- 底部创建按钮 -->
		<view class="create-fab" @click="handleCreate">+</view>

		<!-- 协议弹窗（不可关闭） -->
		<uni-popup ref="agreementPopupRef" type="center" :mask-click="false" :is-mask-click="false">
			<view class="agreement-modal">
				<view class="agreement-modal-header">
					<text class="agreement-modal-title">个人主页空间用户协议</text>
				</view>
				<scroll-view scroll-y class="agreement-modal-body">
					<text class="agreement-modal-text">{{ agreementContent }}</text>
				</scroll-view>
				<view class="agreement-modal-confirm" @click="toggleAgreementChecked">
					<view class="check-box" :class="{ checked: agreementChecked }">
						<text v-if="agreementChecked" class="check-mark">✓</text>
					</view>
					<text class="agreement-confirm-text">我已完整阅读并同意上述协议</text>
				</view>
				<view class="agreement-modal-btn" :class="{ disabled: !agreementChecked || confirming }"
					@click="confirmAgreement">
					{{ confirming ? '确认中...' : '确认并继续' }}
				</view>
			</view>
		</uni-popup>

		<!-- 使用说明弹窗 -->
		<uni-popup ref="guidePopupRef" type="center" :mask-click="true">
			<view class="guide-modal">
				<view class="guide-modal-header">
					<text class="guide-modal-title">使用说明</text>
					<view class="guide-modal-close" @click="closeGuide">×</view>
				</view>
				<scroll-view scroll-y class="guide-modal-body">
					<view class="guide-section">
						<text class="guide-section-title">一、功能介绍</text>
						<text class="guide-section-text">您将自行开发完成的前端代码打包为 ZIP 上传后，我们会进行安全审核；审核通过后会自动为您部署一个独立的公开主页，您可以通过小程序码或链接分享给他人在小程序、网页、微信中访问。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">① 在「生涯」页面选择要展示的事件，创建一份分享页（会生成一个 share_id）。</text>
							<text class="guide-check-item">② 进入「我的空间 → 创建主页」，在第一步中绑定刚才的分享页。</text>
							<text class="guide-check-item">③ 按照开发提示词编写前端代码，并将代码打包成 ZIP（入口文件必须是 ZIP 根目录下的 index.html）。</text>
							<text class="guide-check-item">④ 上传 ZIP 提交审核，审核通过后自动生成专属主页。</text>
						</text>
					</view>

					<view class="guide-section">
						<text class="guide-section-title">二、安全限制</text>
						<text class="guide-section-text">为了保护小程序平台的稳定运行和用户隐私，您上传的代码将在浏览器沙箱 iframe 中执行，并被全局 CSP 安全策略严格拦截。以下限制违反任意一条，都会被安全扫描拒绝并消耗 1 次审核配额，还望理解。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">• 禁止任何外部链接或 CDN：不得引用 http(s) 域名下的 CSS、JS、字体、图片、图标库；只能使用 ZIP 内的相对路径资源，或注入数据中提供的小程序域名下的图片与视频。</text>
							<text class="guide-check-item">• 禁止发起任何网络请求：不得包含 fetch、XMLHttpRequest、WebSocket、EventSource、navigator.sendBeacon、动态 import 等。禁止请求非 iyouwc.cn 域名的外部 API（如第三方数据接口、统计埋点等）。</text>
							<text class="guide-check-item">• 禁止跳转外部链接：不得使用 a href、location.href、window.open、meta refresh、iframe src 指向任何外部链接。</text>
							<text class="guide-check-item">• 禁止危险代码能力：eval、new Function、setTimeout 代码字符串、innerHTML 拼接脚本、document.write、Worker 与 SharedWorker。</text>
							<text class="guide-check-item">• 禁止访问父窗口：parent、top、window.parent、opener、document.referrer、document.domain。</text>
							<text class="guide-check-item">• 禁止本地持久化：localStorage、sessionStorage、document.cookie、IndexedDB、CacheStorage。</text>
							<text class="guide-check-item">• 禁止敏感或违规内容：不得包含涉政、涉黄、涉暴、诱导、打赏引导、联系方式（微信号、手机号、支付宝等）。</text>
							<text class="guide-check-item">• 文件大小：ZIP 包不超过 2MB，解压后总体积不超过 5MB；入口文件必须是 ZIP 根目录下的 index.html，不能再嵌套一层文件夹。</text>
						</text>
					</view>

					<view class="guide-section">
						<text class="guide-section-title">三、图片与媒体使用</text>
						<text class="guide-section-text">您的代码中只能使用以下两类图片或视频来源，其它来源（如外链图、示例图、随机图）一律禁止。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">• ZIP 包内本地资源：使用相对路径，例如 ./img/portrait.jpg、./svg/icon.svg。</text>
							<text class="guide-check-item">• 生涯事件中的媒体：使用注入数据 events.media_list.url 提供的图片或视频链接，可直接写入 img src 或 video src。</text>
						</text>
						<text class="guide-section-text">若需要让生涯中的图片出现在注入数据中，请先完成下面步骤。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">① 进入「生涯」页面，确认要展示的事件和图片都已完整记录。</text>
							<text class="guide-check-item">② 在生涯模块中创建分享，选择需要展示的事件，这一步会生成一个 share_id。</text>
							<text class="guide-check-item">③ 在「我的空间 → 创建主页」第一步中，选择刚才创建的这份分享页。</text>
							<text class="guide-check-item">④ 绑定后，分享页中所有事件包含的媒体图片或视频 URL 都会出现在注入 JSON 的 events.media_list 字段中，可直接使用。</text>
						</text>
					</view>

					<view class="guide-section">
						<text class="guide-section-title">四、数据获取</text>
						<text class="guide-section-text">页面加载完成后，父窗口会通过 postMessage 向 iframe 注入归属人信息和生涯事件列表。请在您的代码中监听 window 的 message 事件，当消息的 type 为 qingshi:init 时，即可拿到归属人信息 owner、生涯事件列表 events、绑定的分享 ID share_id 以及主页信息 homepage。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">• 不要自行请求外部 API，所有需要的数据都来自注入的内容。</text>
							<text class="guide-check-item">• 所有图片与视频 URL 可直接使用，已通过小程序域名代理。</text>
							<text class="guide-check-item">• 字段可能为空，请在代码中做好空值处理。</text>
							<text class="guide-check-item">• 字段含义的完整说明与常见事件标签，已在「创建主页 → 第二步」的开发提示词中完整列出，您可以从那里获取详细的字段结构示例。</text>
						</text>
					</view>

					<view class="guide-section">
						<text class="guide-section-title">五、配额与计费</text>
						<text class="guide-checklist">
							<text class="guide-check-item">• 空间配额：每位用户默认拥有 1 个空间配额，即最多同时保留 1 个已发布或审核中的个人主页；如需更多可充值，10 元每个，永久有效。</text>
							<text class="guide-check-item">• 审核配额：每月免费赠送 2 次，用于提交新的 ZIP 代码进行安全审核；当月免费额度用完后可充值，1 元每次，充值的审核额度永久有效。</text>
							<text class="guide-check-item">• 重置规则：免费审核配额在每月 1 号零点自动重置为 2 次；当月未用完的免费额度不累积，充值审核额度不重置、不失效。</text>
							<text class="guide-check-item">• 消耗规则：审核配额在审核结果产生（通过或拒绝）时消耗 1 次；优先扣减免费额度，再扣减充值额度；技术异常不消耗审核配额。</text>
						</text>
					</view>

					<view class="guide-section">
						<text class="guide-section-title">六、上传前自检</text>
						<text class="guide-section-text">每次提交代码都会消耗 1 次审核配额，为了避免浪费，建议在打包 ZIP 上传前先完成以下自检。</text>
						<text class="guide-checklist">
							<text class="guide-check-item">① 在「创建主页 → 第二步」复制 AI 代码审查自查提示词，把提示词连同 ZIP 代码一起发给为您生成代码的 AI，要求 AI 先自查并修改不通过项后再上传。</text>
							<text class="guide-check-item">② 对照页面下方的上传前自检清单逐项核对，勾选确认后再上传。</text>
							<text class="guide-check-item">③ 本地使用浏览器打开 index.html 自查，确认没有缺失图片、没有 404 报错、没有外部资源请求；可在 Chrome DevTools 的 Network 面板中观察请求情况。</text>
						</text>
						<text class="guide-warning">提交审核后，每次审核结果（通过或拒绝）都会消耗 1 次审核配额。请务必确认无误后再上传，避免浪费宝贵的审核机会。</text>
					</view>
				</scroll-view>
				<view class="guide-modal-btn" @click="closeGuide">我知道了</view>
			</view>
		</uni-popup>
	</view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'

const quota = ref({ spaceUsed: 0, spaceTotal: 0, auditRemaining: 0, auditTotal: 0 })
const spacePercent = computed(() => {
	if (!quota.value.spaceTotal) return 0
	return Math.min(100, Math.round((quota.value.spaceUsed / quota.value.spaceTotal) * 100))
})
const auditPercent = computed(() => {
	if (!quota.value.auditTotal) return 0
	return Math.min(100, Math.round(((quota.value.auditTotal - quota.value.auditRemaining) / quota.value.auditTotal) * 100))
})
const homepageList = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = 20
const noMore = ref(false)

const agreementPopupRef = ref(null)
const agreementChecked = ref(false)
const confirming = ref(false)
const guidePopupRef = ref(null)

const agreementContent = ref(`个人主页空间用户协议

欢迎使用个人主页空间功能。为维护平台稳定运行、保护用户隐私与合法权益，请您在使用前仔细阅读以下协议条款；点击"确认并继续"即表示您已完整阅读、理解并同意本协议的全部内容。

一、服务内容
1.1 本功能允许您上传自行开发完成的前端代码，并以 ZIP 包形式提交。
1.2 提交后，平台会对代码进行安全审核；审核通过后，平台自动为您部署一个独立的公开主页，可供他人在小程序、网页、微信中通过小程序码或链接访问。
1.3 平台会将您在小程序中记录的生涯事件，以及相关的媒体文件链接，作为主页数据注入到您上传的页面中，供访客浏览。
1.4 正常使用流程：
（1）在「生涯」页面选择要展示的事件，创建一份分享页（会生成一个 share_id）；
（2）进入「我的空间 → 创建主页」，在第一步中绑定刚才的分享页；
（3）按照开发提示词编写前端代码，并将代码打包成 ZIP（入口文件必须是 ZIP 根目录下的 index.html）；
（4）上传 ZIP 提交审核，审核通过后自动生成专属主页。

二、安全限制与合规要求
为了保护小程序平台的稳定运行和用户隐私，您上传的代码将在浏览器沙箱 iframe 中执行，并被全局 CSP 安全策略严格拦截。以下限制违反任意一条，都会被安全扫描拒绝并消耗 1 次审核配额，由此造成的损失由用户自行承担。
2.1 禁止任何外部链接或 CDN：不得引用 http(s) 域名下的 CSS、JS、字体、图片、图标库；只能使用 ZIP 内的相对路径资源，或注入数据中提供的小程序域名下的图片与视频。
2.2 禁止发起任何网络请求：不得包含 fetch、XMLHttpRequest、WebSocket、EventSource、navigator.sendBeacon、动态 import 等。
2.3 禁止跳转外部链接：不得使用 a href、location.href、window.open、meta refresh、iframe src 指向任何外部链接。
2.4 禁止危险代码能力：eval、new Function、setTimeout 代码字符串、innerHTML 拼接脚本、document.write、Worker 与 SharedWorker。
2.5 禁止访问父窗口：parent、top、window.parent、opener、document.referrer、document.domain。
2.6 禁止本地持久化：localStorage、sessionStorage、document.cookie、IndexedDB、CacheStorage。
2.7 禁止敏感或违规内容：不得包含涉政、涉黄、涉暴、诱导、打赏引导、联系方式（微信号、手机号、支付宝等），以及违反法律法规或公序良俗的其他内容。
2.8 文件大小限制：ZIP 包不超过 2MB，解压后总体积不超过 5MB；入口文件必须是 ZIP 根目录下的 index.html，不能再嵌套一层文件夹。

三、媒体资源使用规范
3.1 您的代码中只能使用以下两类图片或视频来源，其它来源（如外链图、示例图、随机图）一律禁止：
（1）ZIP 包内本地资源：使用相对路径，例如 ./img/portrait.jpg、./svg/icon.svg；
（2）生涯事件中的媒体：使用注入数据 events.media_list.url 提供的图片或视频链接，可直接写入 img src 或 video src。
3.2 若需要让生涯中的图片出现在注入数据中，请先完成下面步骤：
（1）进入「生涯」页面，确认要展示的事件和图片都已完整记录；
（2）在生涯模块中创建分享，选择需要展示的事件，这一步会生成一个 share_id；
（3）在「我的空间 → 创建主页」第一步中，选择刚才创建的这份分享页；
（4）绑定后，分享页中所有事件包含的媒体图片或视频 URL 都会出现在注入 JSON 的 events.media_list 字段中，可直接使用。

四、数据来源与使用
4.1 页面加载完成后，父窗口会通过 postMessage 向 iframe 注入归属人信息和生涯事件列表。用户应在代码中监听 window 的 message 事件，当消息的 type 为 qingshi:init 时，即可拿到归属人信息 owner、生涯事件列表 events、绑定的分享 ID share_id 以及主页信息 homepage。
4.2 用户不得自行请求外部 API，所有需要的数据均只能使用平台注入的内容。
4.3 所有图片与视频 URL 可直接使用，已通过小程序域名代理；字段可能为空，请在代码中做好空值处理。
4.4 字段含义的完整说明与常见事件标签，已在「创建主页 → 第二步」的开发提示词中完整列出，用户可以从那里获取详细的字段结构示例。

五、配额与计费
5.1 空间配额：每位用户默认拥有 1 个空间配额，即最多同时保留 1 个已发布或审核中的个人主页；如需更多可充值，10 元每个，充值后永久有效。
5.2 审核配额：每月免费赠送 2 次，用于提交新的 ZIP 代码进行安全审核；当月免费额度用完后可充值，1 元每次，充值的审核额度永久有效。
5.3 重置规则：免费审核配额在每月 1 号零点自动重置为 2 次；当月未用完的免费额度不累积；充值审核额度不重置、不失效。
5.4 消耗规则：审核配额在审核结果产生（通过或拒绝）时消耗 1 次；优先扣减免费额度，再扣减充值额度；技术异常不消耗审核配额。
5.5 所有费用一经支付，在服务已正常提供的情况下不予退还。

六、上传前自检与责任
6.1 每次提交代码都会消耗 1 次审核配额，为避免浪费，用户在打包 ZIP 上传前应自行完成以下自检：
（1）在「创建主页 → 第二步」复制 AI 代码审查自查提示词，把提示词连同 ZIP 代码一起发给为您生成代码的 AI，要求 AI 先自查并修改不通过项后再上传；
（2）对照页面下方的上传前自检清单逐项核对，勾选确认后再上传；
（3）本地使用浏览器打开 index.html 自查，确认没有缺失图片、没有 404 报错、没有外部资源请求，可在 Chrome DevTools 的 Network 面板中观察请求情况。
6.2 用户应对其上传的代码内容承担全部法律责任；因代码侵权、违法、违规或违反本协议造成的任何损失，由用户自行承担，平台有权根据违规情况对相关主页进行下架、封号处理。
6.3 平台有权在必要时对已发布的主页进行复查，若复查中发现违规内容，可随时撤销主页发布，并扣除相应的审核与空间配额。

七、其他条款
7.1 本协议自用户点击"确认并继续"时起生效。
7.2 平台有权根据法律法规及业务需要对本协议进行修订，修订后的协议将在页面公布并适用于后续使用行为。
7.3 本协议的最终解释权归小程序运营者所有。`)

onMounted(() => {
	// 首次加载交给 onShow 统一处理，避免重复请求
})

onShow(async () => {
	// 从创建页 / 充值页返回时刷新配额
	await loadQuota()
	await loadList(true)
})

function applyQuotaInfo(quotaInfo = {}) {
	if (!quotaInfo || typeof quotaInfo !== 'object') return
	quota.value = {
		spaceUsed: Number(quotaInfo.space_used || 0),
		spaceTotal: Number(quotaInfo.space_total || 0),
		auditRemaining: Number(quotaInfo.audit_remaining || 0),
		auditTotal: Number(quotaInfo.audit_free_total || 0) + Number(quotaInfo.audit_paid_total || quotaInfo.audit_paid_remaining || 0),
	}
}

async function loadQuota() {
	const response = await httpRequest('/homepage/get_quota', {}, { showErrorToast: false })
	if (response?.code === 200 && response.data) {
		applyQuotaInfo(response.data)
	}
}

async function loadList(reset = false) {
	if (loading.value) return
	if (reset) {
		page.value = 1
		noMore.value = false
		homepageList.value = []
	}
	if (noMore.value) return
	loading.value = true
	try {
		const response = await httpRequest('/homepage/get_my_list', {
			page: page.value,
			page_size: pageSize
		}, { showErrorToast: false })
		if (response?.code === 200) {
			const list = response.data?.homepage_list || []
			homepageList.value = reset ? list : [...homepageList.value, ...list]
			if (list.length < pageSize) {
				noMore.value = true
			} else {
				page.value++
			}
		}
	} catch (err) {
		// 静默
	} finally {
		loading.value = false
	}
}

function loadMore() {
	if (!loading.value && !noMore.value) {
		loadList(false)
	}
}

function handleCreate() {
	const spaceRemaining = quota.value.spaceTotal - quota.value.spaceUsed
	if (spaceRemaining <= 0) {
		uni.showModal({
			title: '空间配额不足',
			content: '当前可用空间配额为 0，需要充值后才能创建个人主页。是否前往充值？',
			confirmText: '去充值',
			cancelText: '取消',
			success: (res) => {
				if (res.confirm) {
					goRecharge()
				}
			}
		})
		return
	}
	// 有剩余空间配额，弹出协议
	agreementChecked.value = false
	agreementPopupRef.value?.open?.()
}

function toggleAgreementChecked() {
	agreementChecked.value = !agreementChecked.value
}

async function confirmAgreement() {
	if (!agreementChecked.value || confirming.value) return
	confirming.value = true
	try {
		const response = await httpRequest('/homepage/confirm_agreement', {}, { showErrorToast: false })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '确认协议失败', icon: 'none' })
			return
		}
		agreementPopupRef.value?.close?.()
		uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceCreate' })
	} catch (err) {
		uni.showToast({ title: '确认异常', icon: 'none' })
	} finally {
		confirming.value = false
	}
}

function statusLabel(status) {
	const map = {
		draft: '草稿',
		pending_audit: '审核中',
		active: '已发布',
		rejected: '已拒绝',
		deleted: '已删除'
	}
	return map[status] || status
}

function formatFileSize(size) {
	if (!size) return '0B'
	const kb = size / 1024
	if (kb < 1024) return kb.toFixed(1) + 'KB'
	return (kb / 1024).toFixed(2) + 'MB'
}

function formatDate(dateStr) {
	if (!dateStr) return ''
	return String(dateStr).slice(0, 10)
}

function goDetail(homepageId) {
	uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceDetail?homepage_id=' + homepageId })
}

function goRecharge() {
	uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceRecharge' })
}

function openGuide() {
	guidePopupRef.value?.open?.()
}

function goExploreHomepages() {
	// 跳转到无限画布（雕刻）页面，定位到 X=30000, Y=100000
	const url = '/pages/discover/engraving/engraving?center_x=30000&center_y=100000'
	uni.navigateTo({ url })
}

function closeGuide() {
	guidePopupRef.value?.close?.()
}
</script>

<style lang="scss" scoped>
.myspace-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
	position: relative;
}

.quota-card {
	margin: 24rpx 32rpx 12rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: linear-gradient(135deg, #FFFCF7 0%, #F7EFE2 100%);
	border: 1rpx solid rgba(166, 124, 82, 0.15);
	box-shadow: 0 8rpx 24rpx rgba(166, 124, 82, 0.08);
	position: relative;
	overflow: hidden;
}

.quota-card::before {
	content: '';
	position: absolute;
	top: -60rpx;
	right: -40rpx;
	width: 180rpx;
	height: 180rpx;
	background: radial-gradient(circle, rgba(166, 124, 82, 0.12) 0%, transparent 70%);
	border-radius: 50%;
	pointer-events: none;
}

.quota-card-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24rpx;
	position: relative;
	z-index: 1;
}

.quota-card-title-wrap {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.quota-card-icon {
	font-size: 32rpx;
}

.quota-card-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.quota-card-action {
	font-size: 24rpx;
	color: #A67C52;
	font-weight: 600;
}

.quota-card-body {
	display: flex;
	flex-direction: row;
	align-items: stretch;
	background: rgba(255, 255, 255, 0.6);
	border-radius: 18rpx;
	padding: 20rpx 8rpx;
	position: relative;
	z-index: 1;
}

.quota-card-divider {
	width: 1rpx;
	background: rgba(166, 124, 82, 0.12);
	margin: 0 4rpx;
}

.quota-block {
	flex: 1;
	padding: 0 16rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.quota-block-label {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.quota-block-dot {
	width: 12rpx;
	height: 12rpx;
	border-radius: 50%;
	display: inline-block;
}

.space-dot {
	background: #8B6F47;
	box-shadow: 0 0 0 4rpx rgba(139, 111, 71, 0.12);
}

.audit-dot {
	background: #C9962A;
	box-shadow: 0 0 0 4rpx rgba(201, 150, 42, 0.12);
}

.quota-block-name {
	font-size: 24rpx;
	color: #9C8B78;
	font-weight: 500;
}

.quota-month-tag {
	font-size: 20rpx;
	color: #C9962A;
	background: rgba(201, 150, 42, 0.1);
	padding: 2rpx 10rpx;
	border-radius: 10rpx;
	margin-left: auto;
}

.quota-block-row {
	display: flex;
	align-items: baseline;
	gap: 2rpx;
}

.quota-block-num {
	font-size: 44rpx;
	font-weight: 800;
	color: #3A2A1A;
	line-height: 1;
	letter-spacing: -1rpx;
}

.quota-num-highlight {
	background: linear-gradient(135deg, #A67C52 0%, #C9962A 100%);
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
}

.quota-block-sep {
	font-size: 28rpx;
	color: #B5A48F;
	font-weight: 500;
	margin: 0 2rpx;
}

.quota-block-total {
	font-size: 24rpx;
	color: #B5A48F;
	font-weight: 500;
}

.quota-block-unit {
	font-size: 22rpx;
	color: #B5A48F;
	margin-left: 2rpx;
}

.quota-progress {
	height: 8rpx;
	border-radius: 6rpx;
	background: rgba(166, 124, 82, 0.08);
	overflow: hidden;
	margin-top: 2rpx;
}

.quota-progress-fill {
	height: 100%;
	border-radius: 6rpx;
	transition: width 0.5s ease;
}

.space-fill {
	background: linear-gradient(90deg, #8B6F47 0%, #A67C52 100%);
}

.audit-fill {
	background: linear-gradient(90deg, #C9962A 0%, #E8B94A 100%);
}

.quota-block-hint {
	font-size: 20rpx;
	color: #B5A48F;
	line-height: 1.4;
}

.list-scroll {
	flex: 1;
	overflow: hidden;
}

.list-inner {
	padding: 24rpx 32rpx 24rpx;
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.guide-entry {
	display: flex;
	align-items: center;
	margin: 16rpx 32rpx 0;
	padding: 28rpx 32rpx;
	background: #FFFCF7;
	border-radius: 20rpx;
	border: 1rpx solid #E8DFD3;
}

/* ========== 浏览他人主页卡片 ========== */
.explore-card {
	position: relative;
	overflow: hidden;
	display: flex;
	align-items: center;
	gap: 20rpx;
	margin: 20rpx 32rpx 120rpx;
	padding: 28rpx 24rpx;
	border-radius: 24rpx;
	background: linear-gradient(135deg, #3A2A1A 0%, #5D4328 45%, #A67C52 100%);
	box-shadow: 0 12rpx 28rpx rgba(166, 124, 82, 0.22);
}

.explore-deco, .explore-deco-2 {
	position: absolute;
	border-radius: 50%;
	pointer-events: none;
}

.explore-deco {
	width: 260rpx;
	height: 260rpx;
	right: -80rpx;
	top: -100rpx;
	background: radial-gradient(circle, #FFE6A8 0%, transparent 70%);
	opacity: 0.4;
}

.explore-deco-2 {
	width: 140rpx;
	height: 140rpx;
	left: -40rpx;
	bottom: -60rpx;
	background: radial-gradient(circle, #D4AF70 0%, transparent 70%);
	opacity: 0.35;
}

.explore-left {
	position: relative;
	z-index: 1;
	width: 88rpx;
	height: 88rpx;
	border-radius: 22rpx;
	background: rgba(255, 255, 255, 0.15);
	display: flex;
	align-items: center;
	justify-content: center;
	backdrop-filter: blur(4px);
	flex-shrink: 0;
}

.explore-emoji {
	font-size: 44rpx;
	line-height: 1;
}

.explore-middle {
	position: relative;
	z-index: 1;
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}

.explore-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #FFFCF7;
	line-height: 1.2;
}

.explore-sub {
	font-size: 24rpx;
	color: rgba(255, 252, 247, 0.75);
	line-height: 1.3;
}

.explore-coord {
	display: inline-block;
	margin-top: 4rpx;
	align-self: flex-start;
	font-size: 20rpx;
	color: rgba(255, 230, 168, 0.85);
	background: rgba(255, 230, 168, 0.12);
	padding: 4rpx 14rpx;
	border-radius: 10rpx;
	line-height: 1.4;
}

.explore-right {
	position: relative;
	z-index: 1;
	flex-shrink: 0;
}

.explore-btn {
	display: inline-block;
	padding: 14rpx 22rpx;
	border-radius: 22rpx;
	background: #FFFCF7;
	color: #5D4328;
	font-size: 24rpx;
	font-weight: 700;
}

.guide-entry-icon {
	font-size: 36rpx;
	margin-right: 16rpx;
}

.guide-entry-text {
	flex: 1;
	font-size: 28rpx;
	color: #3A2A1A;
	font-weight: 600;
}

.guide-entry-arrow {
	font-size: 36rpx;
	color: #9C8B78;
}

.status-box, .empty-box {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	padding: 120rpx 32rpx;
}

.status-text {
	font-size: 28rpx;
	color: #9C8B78;
}

.empty-icon {
	font-size: 96rpx;
	color: #E8DFD3;
	line-height: 1;
}

.empty-text {
	margin-top: 24rpx;
	font-size: 30rpx;
	color: #6B5A48;
	font-weight: 600;
}

.empty-sub {
	margin-top: 8rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.list-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border-left: 8rpx solid #A67C52;
}

.card-top {
	display: flex;
	justify-content: space-between;
	align-items: flex-start;
}

.card-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
	flex: 1;
}

.card-status {
	font-size: 24rpx;
	padding: 4rpx 16rpx;
	border-radius: 12rpx;
}

.status-pending_audit {
	color: #E8A93C;
	background: #FFF7E6;
}

.status-active {
	color: #4CAF50;
	background: #E8F5E9;
}

.status-rejected {
	color: #E57373;
	background: #FFEBEE;
}

.status-draft {
	color: #9C8B78;
	background: #F5F0E8;
}

.card-meta {
	display: flex;
	gap: 24rpx;
	margin-top: 16rpx;
}

.card-meta-text {
	font-size: 24rpx;
	color: #9C8B78;
}

.card-reject {
	margin-top: 16rpx;
	padding: 16rpx;
	background: #FFEBEE;
	border-radius: 12rpx;
}

.card-reject-text {
	font-size: 24rpx;
	color: #E57373;
	line-height: 1.5;
}

.card-stats {
	display: flex;
	gap: 24rpx;
	margin-top: 16rpx;
}

.card-stat {
	font-size: 24rpx;
	color: #6B5A48;
}

.load-more-text {
	text-align: center;
	padding: 24rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.create-fab {
	position: fixed;
	right: 48rpx;
	bottom: 120rpx;
	width: 96rpx;
	height: 96rpx;
	border-radius: 50%;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 56rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 8rpx 24rpx rgba(166, 124, 82, 0.4);
}

/* 协议弹窗 */
.agreement-modal {
	width: 640rpx;
	max-height: 80vh;
	background: #FFFCF7;
	border-radius: 24rpx;
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.agreement-modal-header {
	padding: 32rpx;
	border-bottom: 1rpx solid #E8DFD3;
}

.agreement-modal-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.agreement-modal-body {
	box-sizing: border-box;
	flex: 1;
	max-height: 52vh;
	padding: 24rpx 32rpx 32rpx;
	overflow: hidden;
}

.agreement-modal-text {
	box-sizing: border-box;
	display: block;
	width: 100%;
	overflow: hidden;
	font-size: 26rpx;
	color: #6B5A48;
	line-height: 1.8;
	white-space: pre-wrap;
	padding: 0 0 24rpx;
	word-break: break-all;
}

.agreement-modal-confirm {
	display: flex;
	align-items: center;
	padding: 24rpx 32rpx;
	border-top: 1rpx solid #E8DFD3;
}

.check-box {
	width: 40rpx;
	height: 40rpx;
	border: 2rpx solid #C9A977;
	border-radius: 8rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-right: 16rpx;
}

.check-box.checked {
	background: #A67C52;
	border-color: #A67C52;
}

.check-mark {
	color: #FFFFFF;
	font-size: 28rpx;
	font-weight: 700;
}

.agreement-confirm-text {
	font-size: 28rpx;
	color: #3A2A1A;
}

.agreement-modal-btn {
	margin: 16rpx 32rpx 32rpx;
	height: 88rpx;
	border-radius: 44rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	display: flex;
	align-items: center;
	justify-content: center;
}

.agreement-modal-btn.disabled {
	background: #E8DFD3;
	color: #9C8B78;
}

/* 使用说明弹窗 */
.guide-modal {
	width: 640rpx;
	max-height: 80vh;
	background: #FFFCF7;
	border-radius: 24rpx;
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.guide-modal-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 32rpx;
	border-bottom: 1rpx solid #E8DFD3;
}

.guide-modal-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.guide-modal-close {
	font-size: 44rpx;
	color: #9C8B78;
	line-height: 1;
	padding: 0 8rpx;
}

.guide-modal-body {
	flex: 1;
	max-height: 56vh;
	padding: 24rpx 32rpx;
}

.guide-section {
	margin-bottom: 28rpx;
}

.guide-section:last-child {
	margin-bottom: 0;
}

.guide-section-title {
	display: block;
	font-size: 28rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-bottom: 12rpx;
}

.guide-section-text {
	font-size: 26rpx;
	color: #6B5A48;
	line-height: 1.7;
}

.guide-section-sub {
	display: block;
	margin-top: 16rpx;
	margin-bottom: 10rpx;
	font-size: 25rpx;
	font-weight: 600;
	color: #5A4A38;
}

.guide-code-block {
	margin-top: 14rpx;
	margin-bottom: 10rpx;
	padding: 20rpx 22rpx;
	background: #2B2118;
	border-radius: 14rpx;
	border: 1rpx solid #4A3B2C;
}

.guide-code-line {
	display: block;
	font-family: Consolas, Monaco, 'Courier New', monospace;
	font-size: 24rpx;
	line-height: 1.65;
	color: #E8D9C6;
	white-space: pre-wrap;
	word-break: break-all;
}

.guide-checklist {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.guide-check-item {
	font-size: 25rpx;
	color: #6B5A48;
	line-height: 1.5;
}

.guide-warning {
	display: block;
	margin-top: 16rpx;
	padding: 16rpx;
	background: #FFF7E6;
	border-left: 6rpx solid #E8A93C;
	border-radius: 8rpx;
	font-size: 24rpx;
	color: #8A5A1C;
	line-height: 1.6;
}

.guide-modal-btn {
	margin: 16rpx 32rpx 32rpx;
	height: 88rpx;
	border-radius: 44rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 30rpx;
	font-weight: 600;
	display: flex;
	align-items: center;
	justify-content: center;
}
</style>
