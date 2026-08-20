<template>
	<view class="qs-page myspace-create-page">
		<!-- 顶部进度指示 -->
		<view class="step-indicator">
			<view v-for="n in 3" :key="n" class="step-dot" :class="{ active: currentStep >= n, done: currentStep > n }">
				<text class="step-dot-num">{{ currentStep > n ? '✓' : n }}</text>
			</view>
			<view class="step-line" :style="{ width: ((currentStep - 1) / 2 * 100) + '%' }"></view>
		</view>

		<scroll-view scroll-y class="step-scroll" :scroll-into-view="'step-' + currentStep">
			<!-- Step 1: 选归属 + 绑定分享 + 媒体资源（v-if 彻底销毁其他步骤，确保每步独立显示） -->
			<view v-if="currentStep === 1" id="step-1" class="step-section">
				<text class="step-title">第一步 · 选择需要传入的数据</text>
				<text class="prompt-intro">先选择主页归属人和生涯分享页，下方可按事件分类浏览该分享的媒体资源并复制 URL。</text>

				<view class="qs-panel owner-card">
					<text class="owner-label">主页归属对象</text>
					<text class="owner-hint">会显示所有被管理的人员，可以为其他人也制作主页</text>
					<scroll-view scroll-y class="owner-options" :show-scrollbar="true" enhanced :bounces="false">
						<view class="owner-option" :class="{ active: ofUid === currentUid }" @click="selectOwner(currentUid)">
							<image v-if="currentUserinfo?.avatar_display_url" class="owner-option-avatar" :src="currentUserinfo.avatar_display_url" mode="aspectFill" />
							<view v-else class="owner-option-avatar owner-option-avatar-placeholder">
								<text class="owner-option-avatar-text">{{ (currentUserinfo?.nickname || currentUserinfo?.username || '我').slice(0, 1) }}</text>
							</view>
							<text class="owner-option-name">{{ currentUserinfo?.nickname || currentUserinfo?.username || '本人' }}</text>
							<view v-if="ofUid === currentUid" class="owner-option-check">
								<text class="check-mark">✓</text>
							</view>
						</view>
						<view v-for="item in tmpUserList" :key="item.uid" class="owner-option"
							:class="{ active: ofUid === item.uid }" @click="selectOwner(item.uid)">
							<image v-if="item.avatar_display_url" class="owner-option-avatar" :src="item.avatar_display_url" mode="aspectFill" />
							<view v-else class="owner-option-avatar owner-option-avatar-placeholder">
								<text class="owner-option-avatar-text">{{ (item.nickname || item.username || '?').slice(0, 1) }}</text>
							</view>
							<text class="owner-option-name">{{ item.nickname || item.username || '未命名' }}</text>
							<view v-if="ofUid === item.uid" class="owner-option-check">
								<text class="check-mark">✓</text>
							</view>
						</view>
					</scroll-view>
					<view v-if="tmpUserListLoading" class="owner-loading">加载被管理人员列表...</view>
				</view>

				<view class="qs-panel share-card">
					<text class="owner-label">绑定生涯分享页（数据来源）</text>
					<view v-if="shareListLoading" class="owner-loading">加载分享列表...</view>
					<view v-else-if="shareList.length === 0" class="owner-loading">
						暂无分享页，请先在生涯页创建分享
						<text class="share-create-link" @click="goCreateShare">去创建</text>
					</view>
					<scroll-view scroll-y v-else class="share-options" :show-scrollbar="true" enhanced :bounces="false">
						<view v-for="item in shareList" :key="item.share_id" class="share-option"
							:class="{ active: bindShareId === item.share_id }" @click="selectShare(item.share_id)">
							<view class="share-option-info">
								<text class="share-option-title">{{ item.title || '未命名分享' }}</text>
								<text class="share-option-meta">{{ (item.event_ids && item.event_ids.length) || item.event_count || 0 }} 个事件</text>
							</view>
							<view class="share-check" :class="{ checked: bindShareId === item.share_id }">
								<text v-if="bindShareId === item.share_id" class="check-mark">✓</text>
							</view>
						</view>
					</scroll-view>
				</view>

				<!-- 生涯媒体资源（紧跟分享选择下方）-->
				<view class="qs-panel media-card">
					<view class="media-header">
						<view class="media-header-main">
							<text class="prompt-card-title">生涯媒体资源</text>
							<text class="media-subtitle">以下是你的主页可以使用的图片/视频资源</text>
						</view>
						<text v-if="bindShareId && totalMediaCount > 0" class="media-selected-count">共 {{ totalMediaCount }} 张</text>
					</view>

					<view v-if="!bindShareId" class="media-empty">
						<text class="media-empty-text">请先选择上方的生涯分享页，绑定后即可在此浏览事件媒体</text>
					</view>

					<view v-else>
						<!-- event_tag 筛选 chips（来自 useCareerDisplay.js）-->
						<scroll-view scroll-x class="tag-filter-scroll" :show-scrollbar="false">
							<view class="tag-filter-list">
								<view class="tag-chip" :class="{ active: !mediaFilterTag }" @click="setMediaFilter('')">
									<text class="tag-chip-text">全部</text>
								</view>
								<view v-for="tag in availableEventTags" :key="tag.value"
									class="tag-chip" :class="{ active: mediaFilterTag === tag.value }"
									@click="setMediaFilter(tag.value)">
									<image :src="tag.icon" class="tag-chip-icon" mode="aspectFit" />
									<text class="tag-chip-text">{{ tag.label }}</text>
								</view>
							</view>
						</scroll-view>

						<view v-if="mediaLibraryLoading" class="media-loading">加载中...</view>
						<view v-else-if="mediaEvents.length === 0" class="media-loading">该分类下暂无事件</view>
						<scroll-view scroll-y v-else class="event-list" :show-scrollbar="true" enhanced :bounces="false">
							<view v-for="evt in mediaEvents" :key="evt.event_id" class="event-item">
								<view class="event-header" @click="toggleEventExpand(evt.event_id)">
									<view class="event-info">
										<text class="event-title">{{ evt.title || '无标题' }}</text>
										<view class="event-meta">
											<text class="event-tag-badge">{{ getCareerTagLabel(evt.event_tag || 'record') }}</text>
											<text class="event-date">{{ evt.start_date || '未设置日期' }}</text>
											<text class="event-media-count">{{ getEventMediaList(evt).length }} 张图</text>
										</view>
									</view>
									<text class="event-expand-icon">{{ expandedEventId === evt.event_id ? '▾' : '▸' }}</text>
								</view>

								<view v-if="expandedEventId === evt.event_id" class="event-media-section">
									<view v-if="getEventMediaList(evt).length === 0" class="event-media-empty">
										<text class="event-media-empty-text">该事件暂无媒体资源</text>
									</view>
									<view v-else class="media-grid">
										<view v-for="(media, idx) in getEventMediaList(evt)" :key="idx" class="media-grid-cell">
											<image :src="media.url" class="media-thumb-grid" mode="aspectFill" />
										</view>
									</view>
								</view>
							</view>
						</scroll-view>
					</view>
				</view>

				<view class="step-btn primary" :class="{ disabled: !ofUid || !bindShareId }" @click="goStep2">下一步：开发提示词</view>
			</view>

			<!-- Step 2: 完整开发提示词 + 注入数据预览 + 上传前自检 -->
			<view v-if="currentStep === 2" id="step-2" class="step-section">
				<text class="step-title">第二步 · 开发提示词与注入数据</text>
				<text class="prompt-intro">先复制完整开发提示词发给 AI，再复制下方的真实注入数据 JSON 作为参考数据。AI 生成代码后请对照下方自检清单先自行检查，避免审核失败消耗配额。</text>

				<!-- 完整开发提示词框 -->
				<view class="copy-btn" :class="{ copied: promptCopied }" @click="copyFullPrompt">
					<text class="copy-btn-text">{{ promptCopied ? '已复制 ✓' : '一键复制完整开发提示词' }}</text>
				</view>

				<view class="qs-panel prompt-card prompt-merged-card">
					<view class="prompt-merged-header">
						<text class="prompt-card-title">完整开发提示词</text>
						<text class="prompt-merged-meta">{{ fullPromptText.length }} 字</text>
					</view>
					<scroll-view scroll-y class="prompt-merged-box" :show-scrollbar="false">
						<text class="prompt-merged-text" user-select decode>{{ fullPromptText }}</text>
					</scroll-view>
				</view>

				<!-- 真实注入数据预览框 -->
				<view class="copy-btn" :class="{ copied: injectionCopied }" @click="copyInjectionData">
					<text class="copy-btn-text">{{ injectionCopied ? '已复制 ✓' : '一键复制真实注入数据 JSON' }}</text>
				</view>

				<view class="qs-panel prompt-card prompt-merged-card">
					<view class="prompt-merged-header">
						<text class="prompt-card-title">真实注入数据（发送给 iframe）</text>
						<text class="prompt-merged-meta">{{ injectionDataPreviewText.length }} 字</text>
					</view>
					<scroll-view scroll-y class="prompt-merged-box" :show-scrollbar="false">
						<text class="prompt-merged-text prompt-json-text" user-select decode>{{ injectionDataPreviewText }}</text>
					</scroll-view>
				</view>

				<!-- 上传前 AI 代码审查自查提示词（给 AI 读，让 AI 先自查） -->
				<view class="copy-btn" :class="{ copied: auditCopied }" @click="copyAuditPrompt">
					<text class="copy-btn-text">{{ auditCopied ? '已复制 ✓' : '一键复制 AI 代码审查自查提示词' }}</text>
				</view>

				<view class="qs-panel prompt-card prompt-merged-card">
					<view class="prompt-merged-header">
						<text class="prompt-card-title">AI 代码审查自查提示词（发给 AI 自查）</text>
						<text class="prompt-merged-meta">{{ auditCheckPromptText.length }} 字</text>
					</view>
					<scroll-view scroll-y class="prompt-merged-box" :show-scrollbar="false">
						<text class="prompt-merged-text" user-select decode>{{ auditCheckPromptText }}</text>
					</scroll-view>
				</view>

				<view class="step-btn primary" @click="goStep3">下一步：上传代码</view>
				<view class="step-back-link" @click="backToStep1">← 返回选择数据</view>
			</view>

			<!-- Step 3: 上传前端代码 -->
			<view v-if="currentStep === 3" id="step-3" class="step-section">
				<text class="step-title">第三步 · 上传前端代码</text>
				<view class="qs-panel upload-card">
					<view v-if="!selectedFile" class="upload-pick" @click="pickZipFile">
						<text class="upload-pick-icon">+</text>
						<text class="upload-pick-text">选择 ZIP 文件</text>
						<text class="upload-pick-hint">包含 index.html，≤2M</text>
					</view>
					<view v-else class="upload-file">
						<text class="upload-file-name">{{ selectedFile.name }}</text>
						<text class="upload-file-size">{{ formatFileSize(selectedFile.size) }}</text>
						<text class="upload-file-change" @click="pickZipFile">更换</text>
					</view>
					<view v-if="uploadProgress > 0 && uploadProgress < 100" class="upload-progress">
						<view class="upload-progress-bar" :style="{ width: uploadProgress + '%' }"></view>
						<text class="upload-progress-text">{{ uploadProgress }}%</text>
					</view>
				</view>
				<view class="upload-hint upload-hint-tip">
					<text class="upload-hint-text">上传前可先去 pages.iyouwc.cn/?mode=verify 测试你的 ZIP 包能否在沙箱中正常运行，确认无误后再上传。</text>
				</view>
				<view class="upload-hint">
					<text class="upload-hint-text">上传后将自动提交审核，审核结果通过消息通知。审核通过即可预览和分享。</text>
				</view>
				<view class="step-btn primary" :class="{ disabled: !selectedFile || submitting }" @click="handleUpload">
					{{ submitting ? '上传中...' : '上传并提交审核' }}
				</view>
				<view class="step-back-link" @click="backToStep2">← 返回开发提示词</view>
			</view>
		</scroll-view>

		<!-- 上传前二次确认弹窗 -->
		<uni-popup ref="confirmPopupRef" type="center" :mask-click="false" :is-mask-click="false">
			<view class="confirm-modal">
				<view class="confirm-modal-header">
					<text class="confirm-modal-title">上传前自检确认</text>
				</view>
				<scroll-view scroll-y class="confirm-modal-body">
					<text class="confirm-modal-tip">提交审核后会消耗 1 次审核配额，请逐项确认以下内容已检查无误：</text>
					<view class="confirm-list">
						<view class="confirm-item" @click="toggleCheck(0)">
							<view class="confirm-check" :class="{ checked: checkList[0] }">
								<text v-if="checkList[0]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">入口文件为 index.html</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(1)">
							<view class="confirm-check" :class="{ checked: checkList[1] }">
								<text v-if="checkList[1]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">不含敏感、违规、涉政、涉黄内容</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(2)">
							<view class="confirm-check" :class="{ checked: checkList[2] }">
								<text v-if="checkList[2]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">未使用外链媒体，仅引用本小程序域名资源</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(3)">
							<view class="confirm-check" :class="{ checked: checkList[3] }">
								<text v-if="checkList[3]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">不含 eval、new Function 等恶意代码</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(4)">
							<view class="confirm-check" :class="{ checked: checkList[4] }">
								<text v-if="checkList[4]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">未尝试跳转外部链接</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(5)">
							<view class="confirm-check" :class="{ checked: checkList[5] }">
								<text v-if="checkList[5]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">未使用 localStorage / sessionStorage / cookie</text>
						</view>
						<view class="confirm-item" @click="toggleCheck(6)">
							<view class="confirm-check" :class="{ checked: checkList[6] }">
								<text v-if="checkList[6]" class="confirm-check-mark">✓</text>
							</view>
							<text class="confirm-item-text">ZIP 文件 ≤ 2M</text>
						</view>
					</view>
					<text class="confirm-modal-warning">⚠ 审核结果（通过或拒绝）都会消耗审核配额，确认无误后再提交。</text>
				</scroll-view>
				<view class="confirm-modal-actions">
					<view class="confirm-modal-action cancel" @click="cancelConfirm">取消</view>
					<view class="confirm-modal-action primary"
						:class="{ disabled: !allChecked || submitting }"
						@click="confirmUpload">
						{{ submitting ? '上传中...' : '确认提交' }}
					</view>
				</view>
			</view>
		</uni-popup>

		<!-- 微信小程序 隐私授权弹窗（仅在 MP-WEIXIN 端渲染） -->
		<!-- #ifdef MP-WEIXIN -->
		<uni-popup ref="privacyPopupRef" type="center" :mask-click="false" :is-mask-click="false">
			<view class="privacy-modal">
				<view class="privacy-modal-header">
					<text class="privacy-modal-title">隐私保护提示</text>
				</view>
				<view class="privacy-modal-body">
					<view class="privacy-tip-block">
						<text class="privacy-tip-title">开发者收集你选中的文件，用途是：</text>
						<text class="privacy-tip-desc">
你在「上传前端代码」步骤中主动选择的 ZIP 压缩包文件，将用于上传到本小程序服务器，审核通过后在本小程序内展示你自定义的个人主页预览和分享页面。
						</text>
					</view>
					<view class="privacy-tip-block">
						<text class="privacy-tip-title">我们如何存储和使用</text>
						<text class="privacy-tip-desc">
· 仅上传你主动选择的 ZIP 压缩包，不读取你的其他聊天文件。
· 上传后文件仅用于个人主页的预览、分享与审核，不会与任何第三方共享。
· 如果你在本小程序内删除对应主页，服务器上的 ZIP 文件会同步删除。
						</text>
					</view>
					<text class="privacy-modal-warning">
为符合微信平台隐私规范，选择文件前需征得你的同意。若不同意则无法上传代码，但不影响小程序其他功能的使用。
					</text>
				</view>
				<view class="privacy-modal-actions">
					<view class="privacy-modal-action cancel" @click="denyPrivacyAuthorization">不同意</view>
					<!-- 必须使用 open-type + 回调，才能满足微信"真实用户点击同意"的合规要求 -->
					<button
						class="privacy-modal-action primary privacy-confirm-btn"
						open-type="agreePrivacyAuthorization"
						@agreeprivacyauthorization="agreePrivacyAuthorization"
					>
						同意并继续
					</button>
				</view>
			</view>
		</uni-popup>
		<!-- #endif -->
	</view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { httpRequest, getCurrentUid } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import { getUserinfo } from '@/utils/userCache'
import { CAREER_EVENT_TAG_OPTIONS, getCareerTagLabel } from '@/pages/career/useCareerDisplay'

const currentStep = ref(1)
const HOMEPAGE_MAX_ZIP_SIZE = 3 * 1024 * 1024 // 与后端 HOMEPAGE_MAX_ZIP_SIZE 保持一致
const HOMEPAGE_MAX_ZIP_SIZE_MB = Math.round(HOMEPAGE_MAX_ZIP_SIZE / 1024 / 1024)

// Step1 归属 + 分享
const currentUid = ref('')
const currentUserinfo = ref(null)
const ofUid = ref('')
const tmpUserList = ref([])
const tmpUserListLoading = ref(false)
const shareList = ref([])
const shareListLoading = ref(false)
const bindShareId = ref('')

// Step3 上传
const selectedFile = ref(null)
const uploadProgress = ref(0)
const submitting = ref(false)

// 上传前二次确认
const confirmPopupRef = ref(null)
const checkList = ref([false, false, false, false, false, false, false])
const allChecked = computed(() => checkList.value.every(Boolean))

// Step 2 AI 代码审查自查提示词
const auditCopied = ref(false)

// 微信小程序 隐私授权
const privacyPopupRef = ref(null)
const pendingZipAfterPrivacy = ref(false) // 弹窗等待用户同意后调用选择 ZIP

/**
 * 微信隐私授权检查 + 选择 ZIP 前置链路：
 * 1. 已同意过 → 直接走 wx.chooseMessageFile
 * 2. 未同意 → 先调 wx.requirePrivacyAuthorize 触发平台弹窗
 * 3. 若平台未配置或触发失败 → 调起我们自定义的隐私协议弹窗（含 同意按钮）
 * 4. 最终用户同意 → 执行真正的 chooseMessageFile
 */
function checkPrivacyAuth() {
	return new Promise((resolve) => {
		// #ifndef MP-WEIXIN
		resolve(true)
		// #endif
		// #ifdef MP-WEIXIN
		try {
			if (typeof wx.getPrivacySetting !== 'function') {
				resolve(true)
				return
			}
			wx.getPrivacySetting({
				success: (res) => {
					// 平台判断是否需要隐私授权
					if (res.needAuthorization === false) {
						resolve(true)
					} else {
						resolve(false)
					}
				},
				fail: () => resolve(true)
			})
		} catch (e) {
			resolve(true)
		}
		// #endif
	})
}

function requestPlatformPrivacyAuth() {
	return new Promise((resolve) => {
		// #ifndef MP-WEIXIN
		resolve(false)
		// #endif
		// #ifdef MP-WEIXIN
		if (typeof wx.requirePrivacyAuthorize !== 'function') {
			resolve(false)
			return
		}
		wx.requirePrivacyAuthorize({
			success: () => resolve(true),
			fail: () => resolve(false)
		})
		// #endif
	})
}

function openPrivacyAuthPopup() {
	// 先通过 wx.openPrivacyContract 让用户点「？
	pendingZipAfterPrivacy.value = true
	// #ifdef MP-WEIXIN
	if (typeof wx.openPrivacyContract === 'function') {
		try {
			wx.openPrivacyContract({
				complete: () => {
					// 用户看完之后再展示我们自己的确认弹窗
					privacyPopupRef.value?.open?.()
				}
			})
			return
		} catch (e) {
			// 失败继续走自己的弹窗
		}
	}
	privacyPopupRef.value?.open?.()
	// #endif
	// #ifndef MP-WEIXIN
	privacyPopupRef.value?.open?.()
	// #endif
}

function denyPrivacyAuthorization() {
	privacyPopupRef.value?.close?.()
	pendingZipAfterPrivacy.value = false
	uni.showToast({ title: '未同意隐私授权，无法上传代码', icon: 'none' })
}

function agreePrivacyAuthorization() {
	privacyPopupRef.value?.close?.()
	const needPick = pendingZipAfterPrivacy.value
	pendingZipAfterPrivacy.value = false
	if (needPick) {
		_actualChooseZipWx()
	}
}

async function ensurePrivacyThenPickZip() {
	// 先查是否需要授权
	const already = await checkPrivacyAuth()
	if (already) {
		_actualChooseZipWx()
		return
	}
	// 先尝试用平台官方弹窗
	const platformOk = await requestPlatformPrivacyAuth()
	if (platformOk) {
		_actualChooseZipWx()
		return
	}
	// 平台弹窗没触发或不支持 -> 用我们自定义的授权弹窗
	openPrivacyAuthPopup()
}

function _actualChooseZipWx() {
	// 微信小程序
	// #ifdef MP-WEIXIN
	console.log('[pickZipFile] MP-WEIXIN actual chooseMessageFile')
	if (!wx.chooseMessageFile) {
		uni.showToast({ title: '当前环境不支持选择文件', icon: 'none' })
		return
	}
	wx.chooseMessageFile({
		count: 1,
		type: 'file',
		extension: ['zip'],
		success: (res) => {
			const f = res.tempFiles && res.tempFiles[0]
			if (!f) return
			_applySelectedZipFile({ path: f.path, name: f.name, size: f.size })
		},
		fail: (err) => {
			const msg = (err && (err.errMsg || err.message)) || JSON.stringify(err || {})
			console.log('[pickZipFile] MP-WEIXIN fail:', msg, err)
			if (msg && /cancel/i.test(msg)) return
			// 微信后台未在「隐私保护指引」里声明 chooseMessageFile scope → 特判提示
			const needDeclareInBackend =
				/scope is not declared/i.test(msg) ||
				/api scope is not declared/i.test(msg) ||
				(err && (err.errCode === 112 || err.errno === 112))
			if (needDeclareInBackend) {
				uni.showModal({
					title: '需在微信后台声明权限',
					content:
						'小程序管理员请前往「微信公众平台 → 设置 → 基本设置 → 用户隐私保护指引」中，新增收集"你选中的文件"(wx.chooseMessageFile)。用途文案已在使用说明中给出，请按指引填写后再重新尝试。',
					showCancel: false,
					confirmText: '我知道了'
				})
				return
			}
			uni.showToast({ title: '选择失败: ' + msg, icon: 'none', duration: 5000 })
		}
	})
	// #endif
}

// === 归属人用户信息（用于构造注入数据预览）===
const ownerUserinfo = ref(null)

// === 媒体资源浏览器状态 ===
const eventTagOptions = CAREER_EVENT_TAG_OPTIONS // 从 useCareerDisplay.js 导入，全量标签定义
const shareCareerData = ref(null) // /get_shared_career 返回的数据
const mediaLibraryLoading = ref(false)
const mediaFilterTag = ref('') // '' = 全部
const expandedEventId = ref('') // 当前展开查看媒体的事件 id
const selectedMediaUrls = ref([]) // 用户选中的媒体 URL 列表

// 只显示当前分享数据中实际存在事件的 event_tag
const availableEventTags = computed(() => {
	const events = shareCareerData.value?.events || []
	const usedTags = new Set(events.map(evt => evt.event_tag || 'record'))
	return CAREER_EVENT_TAG_OPTIONS.filter(tag => usedTags.has(tag.value))
})

// === 动态 event_tag 文本（注入到提示词中）===
const eventTagPromptText = computed(() => {
	return CAREER_EVENT_TAG_OPTIONS
		.map(item => `- ${item.value}: ${item.label}`)
		.join('\n')
})

// === 实际注入数据预览（用户选择分享后，要发送给 iframe 的真实数据）===
const injectionDataPreviewText = computed(() => {
	const ui = ownerUserinfo.value || {}
	const uid = ofUid.value || ''
	const owner = {
		uid,
		nickname: ui.nickname || ui.username || '',
		avatar_url: ui.avatar_display_url || ui.avatar_url || ui.avatar || '',
		introduction: ui.bio || ui.introduction || ui.summary || '',
		label: Array.isArray(ui.label) ? ui.label : [],
		birthday: ui.birthday || '',
		deathday: ui.deathday || '',
		gender: typeof ui.gender === 'number' ? ui.gender : (ui.gender == '男' ? 1 : ui.gender == '女' ? 2 : 0)
	}
	const events = (shareCareerData.value?.events || []).map(evt => {
		const rawMedia = evt.media_list || evt.mediaList || evt.media || []
		// location 可能是 string（旧数据）或 dict {name, address, latitude, longitude}
		let locationStr = ''
		if (typeof evt.location === 'string') {
			locationStr = evt.location
		} else if (evt.location && typeof evt.location === 'object') {
			locationStr = String(evt.location.name || evt.location.address || '').trim()
		}
		return {
			event_id: evt.event_id || '',
			title: evt.title || '',
			content: evt.content || evt.description || '',
			start_date: evt.start_date || evt.date || '',
			end_date: evt.end_date || '',
			is_phase_event: !!(evt.is_phase_event || evt.is_Stage),
			event_tag: evt.event_tag || evt.label || 'record',
			location: locationStr,
			media_list: Array.isArray(rawMedia) ? rawMedia.filter(Boolean).map(m => {
				const ct = String(m.content_type || '').toLowerCase()
				const mediaType = String(m.type || m.media_type || '').toLowerCase()
				let type = 'image'
				if (mediaType === 'video' || ct.startsWith('video')) {
					type = 'video'
				} else if (mediaType === 'image' || ct.startsWith('image')) {
					type = 'image'
				}
				return {
					media_id: m.media_id || m.upload_file_id || '',
					url: m.url || '',
					type,
					caption: m.caption || m.title || ''
				}
			}) : []
		}
	})
	const payload = { owner, events, share_id: bindShareId.value || '' }
	try {
		return JSON.stringify(payload, null, 2)
	} catch (err) {
		return String(payload)
	}
})

const injectionCopied = ref(false)

// 完整提示词（供一键复制 + 模板展示）；event_tag 列表从 useCareerDisplay.js 动态注入
const promptCopied = ref(false)
const fullPromptText = computed(() => `请帮我开发一个个人主页（单页应用），用于展示某个人物的生涯故事。这个页面将被部署在沙箱 iframe 中运行，访客通过小程序访问。

【交互流程 - 重要】
在开始写代码之前，请按以下顺序与我协作：
1. 【必须先做】向我索要「真实注入数据 JSON」——就是我在本页"真实注入数据（发送给 iframe）"那一栏里的 JSON 文本，请我整段复制粘贴给你。在我把真实 JSON 发给你之前，不得开始写代码，不得以下面的"注入数据完整示例"为真实数据开发。拿到真实 JSON 后，请根据其中真实的 owner 字段、events 条数、media_list 实际存在的图片来设计和填充页面，不要再自行编造演示数据。
2. 询问我对页面风格、配色、主题、交互方式的偏好
3. 询问我希望页面是时间轴、卡片瀑布流、还是其他布局
4. 询问我是否有特别想突出的内容或故事线
收集完以上信息后，再开始生成代码

【页面目标】
- 这是一个个人主页 / 纪念页，用于展示某个人物的生平经历与生涯事件
- 数据将通过 window message 事件注入，你需要监听 'qingshi:init' 事件获取数据
- 请根据注入的数据，设计一个美观、有故事感的展示页面
- 页面应支持响应式布局，适配手机端（主要场景）和桌面端
- 你可以使用任意前端框架（Vue / React / 原生等）开发，但最终必须打包为纯静态页面
- 打包后的所有静态资源（HTML / CSS / JS / 图片 / 字体）必须放在一个 ZIP 文件内
- ZIP 入口文件必须是 index.html，资源之间必须使用相对路径引用

【图片资源建议】
- UI 装饰类图片（图标、背景、纹理等）优先使用 SVG 内联或 SVG 文件，减少体积
- 若必须使用较大的图片（照片等），请直接使用注入数据中 events[].media_list 里的媒体资源（本小程序域名可直接访问）
- 使用生涯媒体时，请根据每张图片的用途（场景照、肖像、证件文件等）标注说明，或按 event_tag 分类自动匹配合适的图片

【数据获取方式】
页面加载后，父窗口会通过 postMessage 注入数据。请监听 message 事件，type 为 'qingshi:init' 时获取数据：

window.addEventListener('message', (e) => {
  if (e.data?.type === 'qingshi:init') {
    const { owner, events, share_id, homepage } = e.data.data
    // owner: 主页归属人信息
    // events: 生涯事件列表
    // share_id: 分享 ID
    // homepage: { title, description } 主页标题与描述（可选）
  }
});

【注入数据完整示例】
{
  "owner": {
    "uid": "用户唯一标识",
    "nickname": "张三",
    "avatar_url": "头像URL",
    "introduction": "一句话简介",
    "label": ["标签A", "标签B"],
    "birthday": "1990-01-01",
    "deathday": "",
    "gender": 1
  },
  "events": [
    {
      "event_id": "evt_001",
      "title": "出生",
      "content": "出生于北京，家中长子",
      "start_date": "1990-01-01",
      "end_date": "",
      "is_phase_event": false,
      "event_tag": "record",
      "location": "北京",
      "media_list": [
        {
          "media_id": "med_xxx",
          "url": "图片URL",
          "type": "image",
          "caption": "老照片"
        }
      ]
    },
    {
      "event_id": "evt_002",
      "title": "清华大学就读",
      "content": "计算机科学与技术专业，学士学位",
      "start_date": "2008-09-01",
      "end_date": "2012-06-30",
      "is_phase_event": true,
      "event_tag": "education",
      "location": "北京",
      "media_list": []
    }
  ],
  "share_id": "share_xxx"
}

【字段说明】
- owner.uid: 用户唯一标识（字符串）
- owner.nickname: 用户昵称（字符串，可能为空）
- owner.avatar_url: 用户头像 URL（可直接使用，本小程序域名）
- owner.introduction: 用户简介（字符串，可能为空）
- owner.label: 用户标签列表（字符串数组，可能为空数组）
- owner.birthday: 生日（字符串 YYYY-MM-DD，可能为空字符串）
- owner.deathday: 祭日（字符串 YYYY-MM-DD，可能为空字符串）
- owner.gender: 性别（数字，0=未知，1=男，2=女，可能为 0）
- events[]: 事件列表（数组，通常按 start_date 排序）
- events[].event_id: 事件唯一标识（字符串）
- events[].title: 事件标题（字符串）
- events[].content: 事件正文描述（字符串，可能为空）
- events[].start_date: 事件开始日期（字符串 YYYY-MM-DD，必填）
- events[].end_date: 事件结束日期（字符串 YYYY-MM-DD，瞬时事件可能为空）
- events[].is_phase_event: 是否为阶段事件（布尔值，true 表示是持续一段时间）
- events[].event_tag: 事件分类标签（字符串，常见值见下方）
- events[].location: 事件地点（字符串，可能为空）
- events[].media_list: 事件关联媒体列表（数组，可能为空）
- events[].media_list[].media_id: 媒体唯一标识（字符串）
- events[].media_list[].url: 媒体文件 URL（可直接使用，本小程序域名）
- events[].media_list[].type: 媒体类型（image / video）
- events[].media_list[].caption: 媒体说明文字（字符串，可能为空）
- share_id: 分享 ID（字符串，可用于标识来源）
- homepage: 主页信息（对象，可选）
- homepage.title: 主页标题（字符串，可能为空）
- homepage.description: 主页描述（字符串，可能为空）

【常见 event_tag 分类（可用于布局 / 配色自动匹配）】
${eventTagPromptText.value}

注意：不要自行请求外部 API 获取数据，只使用注入的数据。所有图片 URL 可直接使用，已通过本小程序域名代理。字段值可能为空，请做好空值处理。

【硬性限制 - 必须严格遵守，违反任意一条都将导致审核失败】

文件结构：
- 入口文件必须为 index.html
- 所有资源必须打包在 ZIP 内，使用相对路径引用
- ZIP ≤ 2M，解压后总体积 ≤ 5M

资源引用：
- 严禁使用任何外链 / CDN 资源，包括但不限于：图片、视频、音频、字体、CSS、JS、图标库
- 只允许两类图片来源：(a) ZIP 包内本地文件（用相对路径引用）；(b) 注入数据中 owner.avatar_url 或 events[].media_list[].url 提供的本小程序域名图片（直接用字符串，不要自行拼接域名）
- 绝对禁止使用示例图 / 占位图 / 随机图服务：unsplash.com、images.unsplash.com、picsum.photos、picsum.photos seed、placehold.co、placehold.it、placekitten、loremflickr、faker.js image 等
- 绝对禁止引入第三方字体：Google Fonts、fonts.googleapis.com、fonts.gstatic.com、cdn.jsdelivr.net/npm/font-awesome、unpkg、BootstrapCDN、cdnjs 等
- 所有依赖（Vue / React / 图标 / 工具库 / CSS 框架）必须与业务代码一起打包进 ZIP，不得以 <link>、<script src>、@import url() 方式引用任何外部地址
- SVG 内 xmlns="http://www.w3.org/2000/svg" 命名空间声明可以保留（这不会触发真实网络请求），但 SVG 的 <image href>、<use href>、<feImage> 等节点仍然不得引用外部域名
- ⚠️ 特别注意：如果你的 Vue/React 项目使用了 public/（或 static/）目录放置图片，打包后这些文件的引用会变成绝对路径（如 /images/xxx.png），在沙箱中会解析为 OSS 域名根路径而非上传目录，导致 404 加载失败！请改为：(1) 把图片放到 src/assets/ 下，通过 import 引入；(2) 或在 public/ 中使用相对路径（如 ./images/xxx.png 而非 /images/xxx.png）
- ⚠️ Vite 项目必须配置 base: './'（vite.config.js 中 export default 里加上 base: './'），否则打包产物中所有 JS/CSS/图片引用都会是 /assets/xxx 这种绝对路径，沙箱里全部 404。Webpack 项目对应配置 publicPath: './'

禁止的代码（命中即拒绝）：
- eval()、new Function()
- document.cookie、localStorage、sessionStorage
- 访问 parent、top、opener、window.parent
- document.referrer、document.domain
- 动态 import()、new WebSocket()
- fetch / XMLHttpRequest 请求外部 URL
- navigator.sendBeacon
- ⚠️ 禁止请求任何外部 API：代码中不得包含 fetch、XMLHttpRequest、axios.get/post 等调用非 iyouwc.cn 域名的接口（包括第三方数据接口、统计上报、埋点收集等）。只允许请求注入数据中的本小程序域名资源（如 events[].media_list[].url 中的图片/视频）

行为限制：
- 全站强制 CSP 安全头，所有外部请求都会被拦截
- 严禁跳转外部链接（a 标签 target="_blank"、location.href 等）
- 不得包含敏感、违规、涉政、涉黄、涉暴内容`)

// AI 代码审查自查提示词：用户复制后发送给生成代码的 AI，让 AI 在出 ZIP 前先做一轮自审，和后端静态扫描规则完全对齐
const auditCheckPromptText = computed(() => `【角色】你现在是一个严格的"个人主页上传代码审查官"，请按照以下规则逐行审查你刚才生成的个人主页 ZIP 包内的所有 HTML、CSS、JS 文件（含 index.html、css/style.css、js/main.js、所有内嵌资源）。
审查通过标准：必须 100% 满足下面全部规则，任何一条不通过都必须立即自行修改代码并重新审查，直到全部通过为止。审查不通过的地方，请直接重写对应代码，不要向用户说明或征求同意。

【审查规则 — 和后端静态扫描/人工审核完全一致，违反任一条都会被直接拒绝并消耗用户 1 次审核配额】
1. 【入口文件】
   - ZIP 根目录必须有且仅有 index.html 作为入口（允许有 index.htm 但优先 index.html）
   - 不得在 ZIP 内打包任何测试文件：包括但不限于 _test-local.html、.DS_Store、Thumbs.db、.git、.vscode、node_modules、*.log、*.bak、草稿文件等
   - ZIP 内不得包含任何未被 HTML 实际引用的资源（死文件），减小打包体积

2. 【文件结构与路径】
   - ZIP 打开后，index.html、css/、js/、img/ 等文件必须直接显示在 ZIP 的第一层（不能再套一层同名文件夹，例如 /homepage/index.html 是错的，必须 /index.html）
   - 所有文件引用必须使用相对路径，且一律以 ./ 开头（不允许 /xxx 这种绝对路径，不允许 ../ 跳出根目录，不允许 http(s):// 网络路径）
   - 正确示例：./css/style.css、./js/main.js、./img/portrait.jpg
    - 错误示例：/css/style.css、../shared/style.css、https://cdn.example.com/style.css
    - 特别注意 Vite base：Vite 项目必须在 vite.config.js 中配置 base: './'（Webpack 对应 publicPath: './'），否则打包产物中 /assets/ 下的所有引用都是绝对路径，沙箱里全部 404
    - 特别注意 public/ 目录：如果你的项目用了 public/images/（或 static/）目录，请确认打包后 ZIP 内所有对这些文件的引用都是相对路径（./images/xxx.png 而非 /images/xxx.png）。如果审查发现任何以 / 开头的静态资源路径，必须改为相对路径，否则在沙箱中会 404

3. 【禁止一切外链（唯一豁免：SVG 命名空间 www.w3.org）】
   - 不允许任何形式的外部链接出现在任何文件里：HTML <link>、@import url()、<script src>、<img src>、background: url()、font-face src() 等全部检查
   - 禁止 CDN：任何 *.jsdelivr.net、*.unpkg.com、*.bootcdn.net、*.cdnjs.cloudflare.com、*.staticfile.org 等一律禁止
   - 禁止字体外链：Google Fonts、fonts.googleapis.com、fonts.gstatic.com、阿里 iconfont cdn 链接（iconfont 必须下载字体文件放进 ./font/ 目录并用 @font-face 相对路径引用）
   - 禁止示例图服务：unsplash.com / picsum.photos / loremflickr.com / placeholder.com / dummyimage.com 等全部禁止，所有图片必须用本地文件
   - 唯一豁免声明：SVG 标签内 xmlns="http://www.w3.org/2000/svg" 或 xmlns:xlink 等 www.w3.org 域名属于 W3C 命名空间声明，不算外链，允许保留

4. 【禁止危险代码能力】
   - 禁止出现 eval()、Function() 构造器、setTimeout/setInterval 传入字符串形式的代码
   - 禁止 innerHTML += <script... / document.write / document.writeln（动态插入脚本一律禁止）
   - 禁止使用 WebAssembly / instantiateStreaming / compile
   - 禁止注册 Service Worker、SharedWorker、Web Worker、new Worker()
   - 禁止使用动态 import()、new Function()、async import()
   - 禁止使用任何 crypto.* 里的随机数之外的加密能力（如 SubtleCrypto 签名/验签/加解密），crypto.getRandomValues 允许
    - 禁止 new WebSocket()、new EventSource()、new EventSource()、fetch()、XMLHttpRequest、navigator.sendBeacon 等一切发起网络请求的 API
    - ⚠️ 特别注意外部 API：除了加载本小程序的媒体资源（图片/视频，域名为 *.iyouwc.cn）外，坚决禁止请求任何外部 API 接口（包括但不限于第三方数据接口、统计/埋点/上报服务、天气/地图/翻译 API 等）。代码中不得出现任何非 iyouwc.cn 域名的请求地址

5. 【禁止跳转外部链接】
   - 禁止 a 标签 target="_blank" 指向 http(s):// 链接；所有 a 标签要么是本站内部锚点，要么干脆无 href
   - 禁止 JavaScript 写 window.open()、location.href = 'https://...'、location.assign()、location.replace() 指向外链
   - 禁止 <meta http-equiv="refresh" content="0; url=https://..."> 这种 meta 刷新跳转
   - 禁止 <iframe src="https://..."> 嵌入任何外部网站

6. 【禁止读写本地存储】
   - 禁止使用 localStorage / sessionStorage / document.cookie / IndexedDB / WebSQL / CacheStorage / ApplicationCache
   - 禁止通过 URL.hash / URL.searchParams 将用户隐私数据写入可分享链接
   - 所有需要展示的数据：必须从页面加载时父窗口 postMessage 注入的 JSON（careerData）读取，不允许任何形式的客户端持久化

7. 【内容合规】
   - 不得包含任何敏感、违规、涉政、涉黄、涉暴、涉赌、涉毒、诱导未成年人不良内容
   - 不得出现"微信"、"支付宝"、"QQ"、"抖音"等平台导流联系方式（公众号二维码、微信号 id、加好友引导等）
   - 不得嵌入任何广告、付费墙、打赏引导、第三方支付按钮
   - 不得出现要求用户输入身份证号、手机号、家庭住址、银行卡号、密码等隐私信息的输入框或引导

8. 【打包大小】
   - ZIP 文件大小 ≤ 2MB（2097152 字节）。所有图片必须压缩到合理尺寸，推荐 JPG/WebP 格式，单张图片尽量 ≤ 300KB
   - JS/CSS 去注释去空行压缩（可以使用 terser/cssnano 或在线压缩工具）
   - 字体文件只保留实际用到的字（用 font-spider / fontmin 子集化）

【输出 & 最终要求】
- 审查通过后，请重新生成最终版 ZIP 包文件（保持结构：index.html / css/style.css / js/main.js），不需要额外说明审查过程
- 请确保用户使用你提供的 ZIP 去上传时，100% 通过上面全部 8 条规则，没有任何遗漏。`)

function copyFullPrompt() {
	uni.setClipboardData({
		data: fullPromptText.value,
		success: () => {
			promptCopied.value = true
			setTimeout(() => { promptCopied.value = false }, 2000)
		},
		fail: () => {
			uni.showToast({ title: '复制失败', icon: 'none' })
		}
	})
}

function copyInjectionData() {
	uni.setClipboardData({
		data: injectionDataPreviewText.value,
		success: () => {
			injectionCopied.value = true
			setTimeout(() => { injectionCopied.value = false }, 2000)
		},
		fail: () => {
			uni.showToast({ title: '复制失败', icon: 'none' })
		}
	})
}

function copyAuditPrompt() {
	uni.setClipboardData({
		data: auditCheckPromptText.value,
		success: () => {
			auditCopied.value = true
			setTimeout(() => { auditCopied.value = false }, 2000)
		},
		fail: () => {
			uni.showToast({ title: '复制失败', icon: 'none' })
		}
	})
}

async function loadOwnerUserinfo(uid) {
	if (!uid) {
		ownerUserinfo.value = null
		return
	}
	try {
		const ui = await getUserinfo(uid).catch(() => ({}))
		ownerUserinfo.value = ui && ui.uid ? ui : null
	} catch (err) {
		ownerUserinfo.value = null
	}
}

// === 媒体资源浏览器：按 event_tag 筛选事件并展示媒体 URL ===
const mediaEvents = computed(() => {
	const events = shareCareerData.value?.events || []
	if (!mediaFilterTag.value) return events
	return events.filter(evt => (evt.event_tag || 'record') === mediaFilterTag.value)
})

const totalMediaCount = computed(() => {
	const events = shareCareerData.value?.events || []
	let total = 0
	for (const evt of events) total += getEventMediaList(evt).length
	return total
})

function setMediaFilter(tag) {
	mediaFilterTag.value = tag
	expandedEventId.value = ''
}

function toggleEventExpand(eventId) {
	expandedEventId.value = expandedEventId.value === eventId ? '' : eventId
}

// 兼容后端可能返回的 media_list / mediaList 两种字段
function getEventMediaList(event) {
	if (!event) return []
	const list = event.media_list || event.mediaList || event.media || []
	if (!Array.isArray(list)) return []
	return list.filter(item => item && item.url)
}

function toggleMediaSelection(url) {
	const idx = selectedMediaUrls.value.indexOf(url)
	if (idx >= 0) {
		selectedMediaUrls.value.splice(idx, 1)
	} else {
		selectedMediaUrls.value.push(url)
	}
}

function selectAllMediaInEvent(mediaList) {
	const urls = (mediaList || []).map(m => m && m.url).filter(Boolean)
	if (!urls.length) {
		uni.showToast({ title: '该事件暂无媒体', icon: 'none' })
		return
	}
	let added = 0
	for (const u of urls) {
		if (!isMediaSelected(u)) {
			selectedMediaUrls.value.push(u)
			added++
		}
	}
	uni.showToast({
		title: added > 0 ? `已加入 ${added} 张` : '已全部选择',
		icon: 'none'
	})
}

function copyAllUrlsText(evt) {
	const list = getEventMediaList(evt || {})
	if (!list.length) {
		uni.showToast({ title: '暂无可复制的媒体', icon: 'none' })
		return
	}
	const text = list.map(m => m && m.url).filter(Boolean).join('\n')
	uni.setClipboardData({
		data: text,
		success: () => uni.showToast({ title: `已复制 ${list.length} 个 URL`, icon: 'success' }),
		fail: () => uni.showToast({ title: '复制失败', icon: 'none' })
	})
}

function isMediaSelected(url) {
	return selectedMediaUrls.value.indexOf(url) >= 0
}

function copySingleUrl(url) {
	uni.setClipboardData({
		data: url,
		success: () => uni.showToast({ title: '已复制', icon: 'success' }),
		fail: () => uni.showToast({ title: '复制失败', icon: 'none' })
	})
}

function copySelectedUrls() {
	if (!selectedMediaUrls.value.length) {
		uni.showToast({ title: '请先选择图片', icon: 'none' })
		return
	}
	uni.setClipboardData({
		data: selectedMediaUrls.value.join('\n'),
		success: () => uni.showToast({ title: `已复制 ${selectedMediaUrls.value.length} 个 URL`, icon: 'success' }),
		fail: () => uni.showToast({ title: '复制失败', icon: 'none' })
	})
}

async function loadShareCareerData(shareId) {
	if (!shareId) {
		shareCareerData.value = null
		return
	}
	mediaLibraryLoading.value = true
	try {
		const res = await httpRequest('/get_shared_career', { share_id: shareId }, {
			method: 'POST', needToken: false, autoRefresh: false, showErrorToast: false
		})
		if (res?.code === 200 && res.data) {
			shareCareerData.value = res.data
		} else {
			shareCareerData.value = null
		}
	} catch (err) {
		shareCareerData.value = null
	} finally {
		mediaLibraryLoading.value = false
	}
}

// 绑定分享变化时自动加载生涯数据 + 清空选中
watch(bindShareId, async (newId) => {
	selectedMediaUrls.value = []
	expandedEventId.value = ''
	if (newId) {
		await Promise.all([loadOwnerUserinfo(ofUid.value), loadShareCareerData(newId)])
	} else {
		shareCareerData.value = null
	}
})

onMounted(async () => {
	currentUid.value = getCurrentUid() || ''
	ofUid.value = currentUid.value
	// 先加载一次本人信息独立缓存（currentUserinfo），后续不会被 selectOwner 覆盖
	if (currentUid.value) {
		const ui = await getUserinfo(currentUid.value).catch(() => ({}))
		currentUserinfo.value = ui && ui.uid ? ui : null
	}
	await Promise.all([loadOwnerUserinfo(currentUid.value), loadTmpUserList(), loadShareList()])
})

onShow(async () => {
	// 从分享创建页返回时刷新分享列表（Step 1 是选数据步骤）
	if (currentStep.value === 1 && ofUid.value) {
		await loadShareList()
	}
})

async function loadTmpUserList() {
	tmpUserListLoading.value = true
	try {
		const response = await httpRequest('/get_manageable_tmp_user_list', {}, { showErrorToast: false })
		if (response?.code !== 200) {
			tmpUserList.value = []
			return
		}
		const uidList = Array.isArray(response?.data?.list)
			? response.data.list.map(item => String(item || '').trim()).filter(Boolean)
			: []
		const userinfoList = await Promise.all(uidList.map(uid => getUserinfo(uid).catch(() => ({}))))
		tmpUserList.value = userinfoList.filter(item => item && item.uid)
	} catch (err) {
		tmpUserList.value = []
	} finally {
		tmpUserListLoading.value = false
	}
}

async function loadShareList() {
	shareListLoading.value = true
	try {
		const targetUid = ofUid.value || currentUid.value
		const response = await httpRequest('/get_share_list', { target_uid: targetUid }, { showErrorToast: false })
		if (response?.code === 200) {
			shareList.value = response.data?.share_list || []
		} else {
			shareList.value = []
		}
	} catch (err) {
		shareList.value = []
	} finally {
		shareListLoading.value = false
	}
}

async function selectOwner(uid) {
	ofUid.value = uid
	bindShareId.value = ''
	await Promise.all([loadOwnerUserinfo(uid), loadShareList()])
}

function selectShare(shareId) {
	bindShareId.value = shareId
}

function goCreateShare() {
	uni.navigateTo({ url: '/pages/career/shareCreate?target_uid=' + (ofUid.value || currentUid.value) })
}

// Step 1 (选归属+分享) → Step 2 (提示词+注入预览)
function goStep2() {
	if (!ofUid.value || !bindShareId.value) {
		uni.showToast({ title: '请先选择归属和分享页', icon: 'none' })
		return
	}
	currentStep.value = 2
}

// Step 2 (提示词+注入预览) → Step 3 (上传)
function goStep3() {
	if (!ofUid.value || !bindShareId.value) {
		uni.showToast({ title: '请返回第一步选择数据', icon: 'none' })
		return
	}
	currentStep.value = 3
}

// Step 2 → Step 1
function backToStep1() {
	currentStep.value = 1
}

// Step 3 → Step 2
function backToStep2() {
	currentStep.value = 2
}

function _applySelectedZipFile(file) {
	if (!file || !file.path) return false
	if (file.size > HOMEPAGE_MAX_ZIP_SIZE) {
		uni.showToast({ title: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`, icon: 'none' })
		return false
	}
	const name = file.name || (file.path ? file.path.split('/').pop() : 'archive.zip')
	selectedFile.value = { path: file.path, name, size: file.size }
	return true
}

function pickZipFile() {
	// H5：用 document.createElement 动态创建原生 input，完全跳过 uni-app 对 input 的编译，避免尺寸/事件层失效
	// #ifdef H5
	console.log('[pickZipFile] H5 branch')
	try {
		const inputEl = document.createElement('input')
		inputEl.type = 'file'
		inputEl.accept = '.zip,application/zip,application/x-zip-compressed,application/octet-stream'
		inputEl.multiple = false
		inputEl.style.position = 'fixed'
		inputEl.style.left = '0'
		inputEl.style.top = '0'
		inputEl.style.opacity = '0'
		inputEl.style.pointerEvents = 'none'
		// 兼容 iOS Safari：必须在同步调用链最后 append 到 DOM 再 click
		document.body.appendChild(inputEl)
		const cleanup = () => {
			try {
				document.body.removeChild(inputEl)
			} catch (_) { /* ignore */ }
		}
		inputEl.onchange = (ev) => {
			const file = ev.target && ev.target.files && ev.target.files[0]
			cleanup()
			if (!file) return
			const ext = (file.name || '').split('.').pop().toLowerCase()
			if (ext !== 'zip') {
				uni.showToast({ title: '请选择 .zip 格式的压缩包', icon: 'none' })
				return
			}
			if (file.size > HOMEPAGE_MAX_ZIP_SIZE) {
				uni.showToast({ title: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`, icon: 'none' })
				return
			}
			const path = URL.createObjectURL(file)
			selectedFile.value = { path, name: file.name, size: file.size, file }
		}
		// setTimeout 0 保证 input 已经加入 DOM，部分浏览器需要
		setTimeout(() => { inputEl.click() }, 0)
	} catch (e) {
		console.error('[pickZipFile] H5 error:', e)
		uni.showToast({ title: '唤起文件选择失败，请重试', icon: 'none' })
	}
	// #endif

	// 微信小程序：先走隐私授权检查，通过后才调 chooseMessageFile
	// #ifdef MP-WEIXIN
	console.log('[pickZipFile] MP-WEIXIN branch, go ensurePrivacyThenPickZip')
	ensurePrivacyThenPickZip()
	// #endif

	// 抖音小程序
	// #ifdef MP-TOUTIAO
	console.log('[pickZipFile] MP-TOUTIAO branch')
	if (typeof tt.chooseMessageFile === 'function') {
		tt.chooseMessageFile({
			count: 1,
			type: 'file',
			success: (res) => {
				const f = res.tempFiles && res.tempFiles[0]
				if (!f) return
				if (!f.name || !/\.zip$/i.test(f.name)) {
					uni.showToast({ title: '请选择 .zip 格式的压缩包', icon: 'none' })
					return
				}
				_applySelectedZipFile({ path: f.path, name: f.name, size: f.size })
			},
			fail: (err) => {
				const msg = (err && (err.errMsg || err.message)) || JSON.stringify(err || {})
				console.log('[pickZipFile] MP-TOUTIAO tt.chooseMessageFile fail:', msg)
				if (msg && /cancel/i.test(msg)) return
				uni.showToast({ title: '选择失败', icon: 'none' })
			}
		})
	} else if (typeof uni.chooseFile === 'function') {
		uni.chooseFile({
			count: 1,
			extension: ['zip'],
			success: (res) => {
				const f = res.tempFiles && res.tempFiles[0]
				if (!f) return
				_applySelectedZipFile({ path: f.path, name: f.name, size: f.size })
			},
			fail: (err) => {
				const msg = (err && (err.errMsg || err.message)) || JSON.stringify(err || {})
				console.log('[pickZipFile] MP-TOUTIAO uni.chooseFile fail:', msg)
				if (msg && /cancel/i.test(msg)) return
				uni.showToast({ title: '选择失败: ' + msg, icon: 'none', duration: 5000 })
			}
		})
	} else {
		uni.showToast({ title: '当前环境不支持选择文件，请使用 H5 端操作', icon: 'none' })
	}
	// #endif

	// APP 等其他端
	// #ifndef H5
	// #ifndef MP-WEIXIN
	// #ifndef MP-TOUTIAO
	console.log('[pickZipFile] APP/other branch')
	if (typeof uni.chooseFile === 'function') {
		uni.chooseFile({
			count: 1,
			extension: ['zip'],
			success: (res) => {
				const f = res.tempFiles && res.tempFiles[0]
				if (!f) return
				_applySelectedZipFile({ path: f.path, name: f.name, size: f.size })
			},
			fail: (err) => {
				const msg = (err && (err.errMsg || err.message)) || JSON.stringify(err || {})
				console.log('[pickZipFile] uni.chooseFile fail:', msg)
				if (msg && /cancel/i.test(msg)) return
				uni.showToast({ title: '选择失败: ' + msg, icon: 'none', duration: 5000 })
			}
		})
	} else {
		uni.showToast({ title: '当前环境不支持选择文件，请使用 H5 端操作', icon: 'none' })
	}
	// #endif
	// #endif
	// #endif
}

// H5 input change 回调
function onH5ZipFileChange(e) {
	const target = e && e.target
	const file = target && target.files && target.files[0]
	if (!file) return
	const ext = (file.name || '').split('.').pop().toLowerCase()
	if (ext !== 'zip') {
		uni.showToast({ title: '请选择 .zip 格式的压缩包', icon: 'none' })
		return
	}
	if (file.size > HOMEPAGE_MAX_ZIP_SIZE) {
		uni.showToast({ title: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`, icon: 'none' })
		return
	}
	// H5 下把 File 对象本身也挂上去，上传时既能用 path(blob URL) 也能用原始 File
	const path = URL.createObjectURL(file)
	selectedFile.value = { path, name: file.name, size: file.size, file }
}

function formatFileSize(size) {
	const kb = size / 1024
	if (kb < 1024) return kb.toFixed(1) + 'KB'
	return (kb / 1024).toFixed(2) + 'MB'
}

function handleUpload() {
	if (!selectedFile.value || submitting.value) return
	// 重置自检清单
	checkList.value = [false, false, false, false, false, false, false]
	confirmPopupRef.value?.open?.()
}

function toggleCheck(index) {
	checkList.value[index] = !checkList.value[index]
}

function cancelConfirm() {
	if (submitting.value) return
	confirmPopupRef.value?.close?.()
}

async function confirmUpload() {
	if (!allChecked.value || submitting.value) return
	await doUpload()
	confirmPopupRef.value?.close?.()
}

async function doUpload() {
	if (!selectedFile.value || submitting.value) return
	submitting.value = true
	uploadProgress.value = 0
	try {
		const uploadResult = await uploadFilesWithOss({
			files: [selectedFile.value],
			biz_type: 'homepage',
			of_uid: ofUid.value,
			target_type: ofUid.value.startsWith('2') ? 'tmp_user_profile' : 'user_profile',
			onProgress: (progress) => {
				uploadProgress.value = Math.round(progress || 0)
			},
			maxFileSizeBytes: HOMEPAGE_MAX_ZIP_SIZE,
			maxFileSizeMessage: `文件超过${HOMEPAGE_MAX_ZIP_SIZE_MB}M限制`
		})
		if (!uploadResult?.success || !uploadResult.data?.length) {
			uni.showToast({ title: uploadResult?.message || '上传失败', icon: 'none' })
			return
		}
		const uploadFileId = uploadResult.data[0]?.upload_file_id || ''
		if (!uploadFileId) {
			uni.showToast({ title: '未获取到文件标识', icon: 'none' })
			return
		}
		// 创建草稿
		const finalResult = await httpRequest('/homepage/upload', {
			upload_file_id: uploadFileId,
			of_uid: ofUid.value
		}, { showErrorToast: false })
		if (finalResult?.code !== 200) {
			if (finalResult?.data?.need_recharge) {
				uni.showModal({
					title: '空间配额不足',
					content: '当前可用空间配额为 0，需要充值后才能创建个人主页。是否前往充值？',
					confirmText: '去充值',
					cancelText: '取消',
					success: (res) => {
						if (res.confirm) {
							uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceRecharge' })
						}
					}
				})
				return
			}
			uni.showToast({ title: finalResult?.message || '创建失败', icon: 'none' })
			return
		}
		const homepageId = finalResult.data?.homepage_id || ''
		// 绑定分享
		if (bindShareId.value) {
			await httpRequest('/homepage/bind_share', {
				homepage_id: homepageId,
				share_id: bindShareId.value
			}, { showErrorToast: false })
		}
		// 提交审核
		const auditResult = await httpRequest('/homepage/submit_audit', { homepage_id: homepageId }, { showErrorToast: false })
		if (auditResult?.code === 200) {
			const status = auditResult.data?.status
			if (status === 'active') {
				uni.showModal({
					title: '审核通过',
					content: '您的个人主页已发布，是否立即查看？',
					confirmText: '去查看',
					cancelText: '返回列表',
					success: (res) => {
						if (res.confirm) {
							uni.redirectTo({ url: '/pages/discover/mySpace/mySpaceDetail?homepage_id=' + homepageId })
						} else {
							uni.redirectTo({ url: '/pages/discover/mySpace/mySpaceList' })
						}
					}
				})
			} else if (status === 'rejected') {
				uni.showModal({
					title: '审核未通过',
					content: auditResult.data?.reject_reason ? '原因：' + auditResult.data.reject_reason : '请修改后重新上传',
					showCancel: false,
					confirmText: '我知道了'
				})
				uni.redirectTo({ url: '/pages/discover/mySpace/mySpaceDetail?homepage_id=' + homepageId })
			} else {
				uni.showToast({ title: '已提交，等待审核结果', icon: 'none' })
				uni.redirectTo({ url: '/pages/discover/mySpace/mySpaceList' })
			}
		} else {
			if (auditResult?.data?.need_recharge) {
				uni.showModal({
					title: '审核配额不足',
					content: '当前可用审核配额为 0，需要充值后才能提交审核。是否前往充值？（草稿已保存）',
					confirmText: '去充值',
					cancelText: '稍后',
					success: (res) => {
						if (res.confirm) {
							uni.navigateTo({ url: '/pages/discover/mySpace/mySpaceRecharge' })
						} else {
							uni.redirectTo({ url: '/pages/discover/mySpace/mySpaceDetail?homepage_id=' + homepageId })
						}
					}
				})
				return
			}
			uni.showToast({ title: auditResult?.message || '提交审核失败', icon: 'none' })
		}
	} catch (err) {
		uni.showToast({ title: '上传异常', icon: 'none' })
	} finally {
		submitting.value = false
	}
}
</script>

<style lang="scss" scoped>
.myspace-create-page {
	display: flex;
	flex-direction: column;
	height: 100vh;
}

.step-indicator {
	position: relative;
	display: flex;
	justify-content: space-between;
	padding: 32rpx 96rpx 24rpx;
}

.step-line {
	position: absolute;
	top: 48rpx;
	left: 128rpx;
	right: 128rpx;
	height: 4rpx;
	background: #E8DFD3;
	z-index: 0;
}

.step-dot {
	position: relative;
	z-index: 1;
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	background: #E8DFD3;
	display: flex;
	align-items: center;
	justify-content: center;
}

.step-dot.active {
	background: #A67C52;
}

.step-dot-num {
	font-size: 24rpx;
	color: #9C8B78;
	font-weight: 600;
}

.step-dot.active .step-dot-num {
	color: #FFFFFF;
}

.step-scroll {
	flex: 1;
	overflow: hidden;
}

.step-section {
	padding: 16rpx 32rpx 48rpx;
	display: flex;
	flex-direction: column;
}

.step-title {
	font-size: 36rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-bottom: 24rpx;
}

.prompt-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border: 1rpx solid #E8DFD3;
	margin-bottom: 24rpx;
}

.prompt-card-title {
	display: block;
	font-size: 30rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-bottom: 16rpx;
}

.prompt-intro {
	display: block;
	font-size: 26rpx;
	color: #9C8B78;
	line-height: 1.6;
	margin-bottom: 20rpx;
}

.prompt-text {
	font-size: 26rpx;
	color: #6B5A48;
	line-height: 1.7;
	display: block;
	margin-bottom: 16rpx;
}

.prompt-subtitle {
	display: block;
	font-size: 26rpx;
	font-weight: 700;
	color: #3A2A1A;
	margin-top: 20rpx;
	margin-bottom: 8rpx;
}

.prompt-line {
	font-size: 25rpx;
	color: #6B5A48;
	line-height: 1.8;
	display: block;
}

.prompt-code {
	display: block;
	font-size: 22rpx;
	color: #5A4A38;
	background: #F5F0E8;
	border-radius: 12rpx;
	padding: 16rpx;
	margin: 12rpx 0;
	line-height: 1.6;
	white-space: pre-wrap;
}

.prompt-warning {
	display: block;
	font-size: 24rpx;
	color: #8A5A1C;
	background: #FFF7E6;
	border-left: 6rpx solid #E8A93C;
	border-radius: 8rpx;
	padding: 16rpx;
	margin-top: 16rpx;
	line-height: 1.6;
}

/* === 合并后的单一提示词框 === */
.prompt-merged-card {
	padding: 24rpx;
}

.prompt-merged-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 16rpx;
}

.prompt-merged-meta {
	font-size: 22rpx;
	color: #9C8B78;
}

.prompt-merged-box {
	max-height: 40vh;
	background: #F5F0E8;
	border-radius: 16rpx;
	padding: 0;
	box-sizing: border-box;
}

.prompt-merged-text {
	display: block;
	font-size: 24rpx;
	color: #5A4A38;
	line-height: 1.7;
	white-space: pre-wrap;
	word-break: break-all;
	padding: 24rpx;
	padding-bottom: 64rpx;
	box-sizing: border-box;
}

.prompt-json-text {
	font-family: Consolas, Monaco, 'Courier New', monospace;
	color: #4A3A28;
	tab-size: 2;
}

/* === 媒体资源浏览器 === */
.media-card {
	padding: 24rpx;
}

.media-header {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 16rpx;
}

.media-header-main {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	flex: 1;
	min-width: 0;
}

.media-subtitle {
	font-size: 22rpx;
	color: #9C8B78;
	line-height: 1.5;
}

.media-selected-count {
	font-size: 22rpx;
	color: #FFFFFF;
	background: #A67C52;
	padding: 4rpx 16rpx;
	border-radius: 20rpx;
	flex-shrink: 0;
	margin-top: 2rpx;
}

.media-empty {
	display: flex;
	flex-direction: column;
	align-items: center;
	padding: 32rpx 16rpx;
}

.media-empty-text {
	font-size: 26rpx;
	color: #9C8B78;
	line-height: 1.6;
	text-align: center;
	margin-bottom: 16rpx;
}

.media-empty-btn {
	padding: 12rpx 40rpx;
	background: #A67C52;
	color: #FFFFFF;
	font-size: 26rpx;
	border-radius: 32rpx;
}

.tag-filter-scroll {
	white-space: nowrap;
	margin-bottom: 16rpx;
}

.tag-filter-list {
	display: inline-flex;
	gap: 12rpx;
	padding: 4rpx 0;
}

.tag-chip {
	display: inline-flex;
	align-items: center;
	gap: 6rpx;
	padding: 10rpx 20rpx;
	background: #F5F0E8;
	border-radius: 28rpx;
	border: 2rpx solid transparent;
	flex-shrink: 0;
}

.tag-chip.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.tag-chip-icon {
	width: 28rpx;
	height: 28rpx;
}

.tag-chip-text {
	font-size: 24rpx;
	color: #6B5A48;
}

.tag-chip.active .tag-chip-text {
	color: #A67C52;
	font-weight: 600;
}

.media-loading {
	font-size: 26rpx;
	color: #9C8B78;
	padding: 24rpx 0;
	text-align: center;
}

.event-list {
	max-height: 800rpx;
	width: 100%;
	box-sizing: border-box;
}

.event-item {
	background: #F5F0E8;
	border-radius: 16rpx;
	overflow: hidden;
	flex-shrink: 0;
	margin-bottom: 12rpx;
	box-sizing: border-box;
}

.event-item:last-child {
	margin-bottom: 0;
}

.event-header {
	display: flex;
	align-items: center;
	padding: 20rpx 24rpx;
	gap: 12rpx;
}

.event-info {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}

.event-title {
	font-size: 28rpx;
	color: #3A2A1A;
	font-weight: 600;
}

.event-meta {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
}

.event-tag-badge {
	font-size: 20rpx;
	color: #FFFFFF;
	background: #A67C52;
	padding: 2rpx 12rpx;
	border-radius: 16rpx;
}

.event-date {
	font-size: 22rpx;
	color: #9C8B78;
}

.event-media-count {
	font-size: 22rpx;
	color: #6B5A48;
}

.event-expand-icon {
	font-size: 28rpx;
	color: #9C8B78;
	width: 40rpx;
	text-align: center;
}

.event-media-section {
	padding: 0 24rpx 24rpx;
}

.event-media-empty {
	padding: 16rpx 0;
}

.event-media-empty-text {
	font-size: 24rpx;
	color: #9C8B78;
}

.media-grid {
	display: grid;
	grid-template-columns: repeat(3, 1fr);
	gap: 10rpx;
	padding: 8rpx 0 20rpx;
}

.media-grid-cell {
	width: 100%;
	aspect-ratio: 1 / 1;
	overflow: hidden;
	border-radius: 12rpx;
	background: #F5F0E8;
}

.media-thumb-wrap {
	position: relative;
	width: 100%;
	height: 100%;
}

.media-thumb-grid {
	width: 100%;
	height: 100%;
	display: block;
	background: #E8DFD3;
}

.media-check {
	position: absolute;
	top: 8rpx;
	right: 8rpx;
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: rgba(166, 124, 82, 0.95);
	display: flex;
	align-items: center;
	justify-content: center;
	border: 4rpx solid #FFFFFF;
	box-shadow: 0 4rpx 10rpx rgba(0, 0, 0, 0.08);
}

.media-check-icon {
	font-size: 24rpx;
	color: #FFFFFF;
	font-weight: 700;
	line-height: 1;
}

.event-media-toolbar {
	display: flex;
	gap: 16rpx;
	align-items: center;
	justify-content: flex-end;
	padding-top: 4rpx;
}

.event-tool-btn {
	flex: 1;
	height: 60rpx;
	border-radius: 30rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: #FFFCF7;
	border: 2rpx solid #D4BE9C;
}

.event-tool-btn.select-all {
	background: #FFFCF7;
	border-color: #D4BE9C;
}

.event-tool-btn.copy-all {
	background: #A67C52;
	border-color: #A67C52;
}

.event-tool-btn-text {
	font-size: 24rpx;
	color: #6B5A48;
	font-weight: 500;
}

.event-tool-btn.copy-all .event-tool-btn-text {
	color: #FFFFFF;
}

.media-copy-all {
	margin-top: 16rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	height: 72rpx;
	background: #A67C52;
	border-radius: 36rpx;
}

.media-copy-all-text {
	font-size: 26rpx;
	color: #FFFFFF;
	font-weight: 600;
}

.copy-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 80rpx;
	border-radius: 40rpx;
	background: #A67C52;
	margin-bottom: 24rpx;
}

.copy-btn.copied {
	background: #4CAF50;
}

.copy-btn-text {
	font-size: 28rpx;
	color: #FFFFFF;
	font-weight: 600;
}

.owner-card, .share-card {
	padding: 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	margin-bottom: 24rpx;
}

.owner-label {
	font-size: 28rpx;
	font-weight: 600;
	color: #3A2A1A;
	margin-bottom: 8rpx;
	display: block;
}

.owner-hint {
	display: block;
	font-size: 22rpx;
	color: #B8A088;
	margin-bottom: 16rpx;
	line-height: 1.5;
}

.owner-options {
	max-height: 240rpx;
	width: 100%;
	box-sizing: border-box;
}

/* H5/小程序通用滚动条样式（H5 fallback，小程序端 scroll-view 自行渲染滚动条） */
.owner-options::-webkit-scrollbar,
.share-options::-webkit-scrollbar,
.event-list::-webkit-scrollbar {
	width: 6rpx;
}
.owner-options::-webkit-scrollbar-thumb,
.share-options::-webkit-scrollbar-thumb,
.event-list::-webkit-scrollbar-thumb {
	background: #C9A977;
	border-radius: 6rpx;
}
.owner-options::-webkit-scrollbar-track,
.share-options::-webkit-scrollbar-track,
.event-list::-webkit-scrollbar-track {
	background: #F5F0E8;
	border-radius: 6rpx;
}

.owner-option {
	display: inline-flex;
	align-items: center;
	padding: 12rpx 24rpx 12rpx 12rpx;
	background: #F5F0E8;
	border-radius: 40rpx;
	border: 2rpx solid transparent;
	position: relative;
	flex-shrink: 0;
	margin: 0 16rpx 16rpx 0;
	box-sizing: border-box;
}

.owner-option.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.owner-option-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	flex-shrink: 0;
	margin-right: 12rpx;
}

.owner-option-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
	background: #E8DFD3;
}

.owner-option-avatar-text {
	font-size: 24rpx;
	color: #9C8B78;
	font-weight: 600;
}

.owner-option-name {
	font-size: 26rpx;
	color: #6B5A48;
}

.owner-option.active .owner-option-name {
	color: #A67C52;
	font-weight: 600;
}

.owner-option-check {
	width: 32rpx;
	height: 32rpx;
	border-radius: 50%;
	background: #A67C52;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-left: 12rpx;
	flex-shrink: 0;
}

.owner-option-check .check-mark {
	color: #FFFFFF;
	font-size: 22rpx;
	font-weight: 700;
}

.owner-loading {
	font-size: 26rpx;
	color: #9C8B78;
	padding: 16rpx 0;
}

.share-create-link {
	color: #A67C52;
	margin-left: 12rpx;
}

.share-options {
	max-height: 360rpx;
	width: 100%;
	box-sizing: border-box;
}

.share-option {
	display: flex;
	align-items: center;
	padding: 24rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
	border: 2rpx solid transparent;
	flex-shrink: 0;
	margin-bottom: 16rpx;
	box-sizing: border-box;
}

.share-option:last-child {
	margin-bottom: 0;
}

.share-option.active {
	background: #FFFCF7;
	border-color: #A67C52;
}

.share-option-info {
	flex: 1;
	display: flex;
	flex-direction: column;
}

.share-option-title {
	font-size: 28rpx;
	color: #3A2A1A;
	font-weight: 600;
}

.share-option-meta {
	margin-top: 4rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.share-check {
	width: 40rpx;
	height: 40rpx;
	border: 2rpx solid #C9A977;
	border-radius: 50%;
	display: flex;
	align-items: center;
	justify-content: center;
}

.share-check.checked {
	background: #A67C52;
	border-color: #A67C52;
}

.check-mark {
	color: #FFFFFF;
	font-size: 28rpx;
	font-weight: 700;
}

.upload-card {
	padding: 48rpx 32rpx;
	border-radius: 24rpx;
	background: #FFFCF7;
	border: 2rpx dashed #C9A977;
	margin-bottom: 24rpx;
}

.upload-pick {
	display: flex;
	flex-direction: column;
	align-items: center;
	padding: 32rpx;
}

.upload-pick-icon {
	font-size: 72rpx;
	color: #C9A977;
	line-height: 1;
}

.upload-pick-text {
	margin-top: 16rpx;
	font-size: 30rpx;
	color: #3A2A1A;
	font-weight: 600;
}

.upload-pick-hint {
	margin-top: 8rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.upload-file {
	display: flex;
	align-items: center;
	padding: 24rpx;
	background: #F5F0E8;
	border-radius: 16rpx;
}

.upload-file-name {
	flex: 1;
	font-size: 28rpx;
	color: #3A2A1A;
}

.upload-file-size {
	margin: 0 16rpx;
	font-size: 24rpx;
	color: #9C8B78;
}

.upload-file-change {
	font-size: 26rpx;
	color: #A67C52;
}

.upload-progress {
	margin-top: 16rpx;
	height: 12rpx;
	background: #E8DFD3;
	border-radius: 6rpx;
	overflow: hidden;
	position: relative;
}

.upload-progress-bar {
	height: 100%;
	background: #A67C52;
	transition: width 0.3s;
}

.upload-progress-text {
	position: absolute;
	right: 8rpx;
	top: -2rpx;
	font-size: 20rpx;
	color: #6B5A48;
}

.upload-hint {
	padding: 16rpx 0;
}

.upload-hint-text {
	font-size: 24rpx;
	color: #9C8B78;
	line-height: 1.6;
}

.upload-hint-tip {
	background: rgba(166, 124, 82, 0.06);
	border-radius: 12rpx;
	padding: 16rpx 20rpx;
	margin-bottom: 8rpx;
}

.upload-hint-tip .upload-hint-text {
	color: #A67C52;
}

.step-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 88rpx;
	border-radius: 44rpx;
	font-size: 30rpx;
	font-weight: 600;
	margin-top: 16rpx;
}

.step-btn.primary {
	background: #A67C52;
	color: #FFFFFF;
}

.step-btn.disabled {
	background: #E8DFD3;
	color: #9C8B78;
}

.step-back-link {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 72rpx;
	font-size: 26rpx;
	color: #9C8B78;
	margin-top: 8rpx;
}

/* 上传前二次确认弹窗 */
.confirm-modal {
	width: 640rpx;
	max-height: 80vh;
	background: #FFFCF7;
	border-radius: 24rpx;
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.confirm-modal-header {
	padding: 32rpx;
	border-bottom: 1rpx solid #E8DFD3;
}

.confirm-modal-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #3A2A1A;
}

.confirm-modal-body {
	flex: 1;
	max-height: 56vh;
	padding: 24rpx 32rpx;
}

.confirm-modal-tip {
	display: block;
	font-size: 26rpx;
	color: #6B5A48;
	line-height: 1.6;
	margin-bottom: 24rpx;
}

.confirm-list {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.confirm-item {
	display: flex;
	align-items: flex-start;
}

.confirm-check {
	width: 40rpx;
	height: 40rpx;
	border: 2rpx solid #C9A977;
	border-radius: 8rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	margin-right: 16rpx;
	flex-shrink: 0;
	margin-top: 2rpx;
}

.confirm-check.checked {
	background: #A67C52;
	border-color: #A67C52;
}

.confirm-check-mark {
	color: #FFFFFF;
	font-size: 28rpx;
	font-weight: 700;
}

.confirm-item-text {
	flex: 1;
	font-size: 26rpx;
	color: #3A2A1A;
	line-height: 1.5;
}

.confirm-modal-warning {
	display: block;
	margin-top: 24rpx;
	padding: 16rpx;
	background: #FFF7E6;
	border-left: 6rpx solid #E8A93C;
	border-radius: 8rpx;
	font-size: 24rpx;
	color: #8A5A1C;
	line-height: 1.6;
}

.confirm-modal-actions {
	display: flex;
	gap: 16rpx;
	padding: 16rpx 32rpx 32rpx;
}

.confirm-modal-action {
	flex: 1;
	height: 88rpx;
	border-radius: 44rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 30rpx;
	font-weight: 600;
}

.confirm-modal-action.cancel {
	background: #F5F0E8;
	color: #6B5A48;
}

.confirm-modal-action.primary {
	background: #A67C52;
	color: #FFFFFF;
}

.confirm-modal-action.primary.disabled {
	background: #E8DFD3;
	color: #9C8B78;
}
</style>
