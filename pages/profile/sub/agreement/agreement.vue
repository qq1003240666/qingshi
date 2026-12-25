<template>
	<view class="qs-page">
		<view class="qs-panel agreement-panel vus-box column">
			<text v-if="!content.startsWith('# ')" class="qs-title">{{ pageTitle }}</text>
			<!-- <text class="qs-subtitle">当前内容来自新的后端协议接口；如果接口未启动，会先显示本地占位提示。</text> -->
			<view class="agreement-scroll-shell vus-radius-12">
				<scroll-view scroll-y enhanced :show-scrollbar="false" class="agreement-scroll" @scroll="handleAgreementScroll">
					<view class="agreement-content vus-color--brown">
						<view v-for="(line,i) in lines" :key="i" :class="'legal-' + line.kind">
							<text v-for="(part,j) in line.parts" :key="j" :class="{ emphasis: part.bold }">{{ part.text }}</text>
						</view>
					</view>
				</scroll-view>
				<view v-if="shouldShowScrollBar" class="agreement-scrollbar">
					<view class="agreement-scrollbar-thumb" :style="scrollThumbStyle"></view>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { httpRequest } from '@/utils/request'

const pageInstance = getCurrentInstance()
const agreementType = ref('user')
// 仅处理两份协议用到的 Markdown 子集，服务端内容始终作为文本显示。
const lines = computed(() => content.value.split(/\r?\n/).map(raw => raw.trim()).filter(Boolean).map(raw => {
	const title = raw.match(/^(#{1,3})\s+/)
	const kind = title ? 'h' + title[1].length : 'p'
	const body = raw.replace(/^#{1,3}\s+/, '').replace(/^- /, '• ')
	return { kind, parts: body.split(/(\*\*[^*]+\*\*)/g).map((text,i) =>
		i % 2 ? { text: text.slice(2,-2), bold: true } : { text, bold: false }) }
}))
const content = ref('协议内容加载中...')
const scrollTop = ref(0)
const scrollViewHeight = ref(0)
const scrollContentHeight = ref(0)

const pageTitle = computed(() => agreementType.value === 'privacy' ? '隐私政策' : '用户协议')
const shouldShowScrollBar = computed(() => scrollContentHeight.value > scrollViewHeight.value + 4)
const scrollThumbStyle = computed(() => {
	const viewHeight = Number(scrollViewHeight.value || 0)
	const contentHeight = Number(scrollContentHeight.value || 0)
	if (!viewHeight || !contentHeight || contentHeight <= viewHeight) {
		return { height: '100%', transform: 'translateY(0)' }
	}
	const thumbHeight = Math.max((viewHeight / contentHeight) * viewHeight, 32)
	const maxThumbTop = Math.max(viewHeight - thumbHeight, 0)
	const maxScrollTop = Math.max(contentHeight - viewHeight, 1)
	const thumbTop = Math.min((scrollTop.value / maxScrollTop) * maxThumbTop, maxThumbTop)
	return {
		height: `${thumbHeight}px`,
		transform: `translateY(${thumbTop}px)`
	}
})

function updateScrollMetrics() {
	nextTick(() => {
		const query = pageInstance?.proxy ? uni.createSelectorQuery().in(pageInstance.proxy) : uni.createSelectorQuery()
		query.select('.agreement-scroll').boundingClientRect(rect => {
			scrollViewHeight.value = Number(rect?.height || 0)
		})
		query.select('.agreement-content').boundingClientRect(rect => {
			scrollContentHeight.value = Number(rect?.height || 0)
		})
		query.exec()
	})
}

function handleAgreementScroll(event) {
	const detail = event?.detail || {}
	scrollTop.value = Math.max(Number(detail.scrollTop || 0), 0)
	if (Number(detail.scrollHeight || 0) > 0) {
		scrollContentHeight.value = Number(detail.scrollHeight)
	}
	if (!scrollViewHeight.value) {
		updateScrollMetrics()
	}
}

onLoad(async options => {
	agreementType.value = options?.type === 'privacy' ? 'privacy' : 'user'
	const agreementEndpoint = APP_CONFIG.agreementEndpoint || '/agreement_content'
	const response = await httpRequest(agreementEndpoint, { type: agreementType.value }, { needToken: false, showErrorToast: false })
	content.value = response.code === 200 ? String(response.data?.content || '') : '后端协议接口暂未返回内容。'
	updateScrollMetrics()
})
</script>

<style scoped>
.agreement-panel {
	padding: 36rpx;
	gap: 20rpx;
}

.agreement-scroll-shell {
	position: relative;
	height: 80vh;
	background: rgba(138, 75, 42, 0.06);
	overflow: hidden;
}

.agreement-scroll {
	height: 80vh;
	box-sizing: border-box;
	padding: 24rpx 44rpx 24rpx 24rpx;
	overflow-y: auto;
	scrollbar-width: none;
	-ms-overflow-style: none;
}

.agreement-content {
	display: block;
	font-size: 26rpx;
	line-height: 1.9;
	white-space: pre-wrap;
}

.agreement-scrollbar {
	position: absolute;
	top: 0;
	right: 14rpx;
	bottom: 0;
	width: 8rpx;
	border-radius: var(--vus-radius-round);
	background: rgba(138, 75, 42, 0.12);
	pointer-events: none;
}

.agreement-scrollbar-thumb {
	width: 100%;
	border-radius: var(--vus-radius-round);
	background: rgba(138, 75, 42, 0.55);
}

.agreement-scroll::-webkit-scrollbar {
	display: none;
	width: 0;
	height: 0;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.agreement-panel {
		max-width: 760px;
		margin: 0 auto;
		padding: 32px;
		box-sizing: border-box;
	}

	.agreement-scroll {
		padding: 16px 36px 16px 16px;
	}

	.agreement-content {
		max-width: 760px;
		margin: 0 auto;
		font-size: 16px;
		line-height: 1.8;
	}
}
/* #endif */
.legal-h1, .legal-h2, .legal-h3, .emphasis { color: var(--qs-brand-deep); font-weight: 700; }
.legal-h1 { font: 700 21px/1.5 var(--vus-font-serif); }
.legal-h2 { border-top: var(--qs-stroke); margin-top: 20px; padding-top: 16px; font-size: 17px; }
.legal-h3 { margin-top: 16px; font-size: 15px; }
.legal-p { margin-top: 10px; line-height: 1.85; overflow-wrap: anywhere; }
</style>
