<template>
	<view v-if="visible" class="ceremony-mask" :class="[kind, { slow }]">
		<view class="ceremony-halo" aria-hidden="true"></view>

		<view class="ceremony-scene">
			<!-- 步骤 1：标题文字与事件节点一起渐显（文字位置此后不再移动） -->
			<view class="event-text">
				<view v-if="dateParts" class="ceremony-date-row">
					<text v-if="dateParts.prefix" class="ceremony-date-sec">{{ dateParts.prefix }}</text>
					<text class="ceremony-date-year">{{ dateParts.year }}</text>
					<text class="ceremony-date-sec">{{ dateParts.suffix }}</text>
				</view>
				<view class="ceremony-title-row">
					<text class="ceremony-title">{{ displayTitle }}</text>
				</view>
				<view class="eyebrow-row">
					<view class="eyebrow-rule rule-l"></view>
					<text class="ceremony-eyebrow status-live" :class="{ faded: landed }">{{ leadText }}</text>
					<text class="ceremony-eyebrow status-end" :class="{ shown: landed }">{{ doneText }}</text>
					<view class="eyebrow-rule rule-r"></view>
				</view>
			</view>

			<view class="timeline-wrap">
				<!-- 步骤 2：时间轴轨道 + 月份刻度（仿生涯时间轴的双线轨道） -->
				<view class="axis-line" aria-hidden="true">
					<view class="axis-glow"></view>
				</view>

				<view class="axis-ticks" aria-hidden="true">
					<view
						v-for="(tick, i) in ticks"
						:key="'tick-' + i"
						class="tick"
						:class="{ center: tick.center }"
						:style="{ left: tick.left + '%', animationDelay: scaled(0.62 + i * 0.05) }"
					>
						<view class="tick-mark"></view>
						<text class="tick-label">{{ tick.label }}</text>
					</view>
				</view>

				<!-- 步骤 3/4：事件节点整体下移与轴重合，轴点落入后图标跳动 -->
				<view class="event-node">
					<view class="node-icon-box" :class="{ capsule: kind === 'capsule' }">
						<image v-if="iconSrc" class="node-icon-img" :src="iconSrc" mode="aspectFit" />
					</view>
					<view class="node-vertical-line" aria-hidden="true"></view>
					<view class="node-dot" aria-hidden="true"></view>
				</view>

				<!-- 落入时的轴面涟漪 -->
				<view class="impact-ring" aria-hidden="true"></view>

				<!-- 步骤 5：朱印落定 -->
				<view class="ceremony-seal" aria-hidden="true">
					<text class="seal-char">青</text>
					<text class="seal-char">史</text>
				</view>
			</view>

			<text v-if="meta" class="ceremony-meta">{{ meta }}</text>
		</view>
	</view>
</template>

<script setup>
	import { computed, ref, watch, onUnmounted } from 'vue'
	import { CEREMONY_SLOW, CEREMONY_SLOW_FACTOR } from '@/common/ceremonyTiming'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		// career：生涯事件入册；capsule：时光胶囊封存
		kind: { type: String, default: 'career' },
		title: { type: String, default: '' },
		date: { type: String, default: '' },
		meta: { type: String, default: '' },
		stamp: { type: String, default: '' },
		icon: { type: String, default: '' },
		// 可选：临时覆盖慢放开关（默认跟随 common/ceremonyTiming.js）
		slow: { type: Boolean, default: undefined }
	})

	const slow = computed(() => (props.slow === undefined ? CEREMONY_SLOW : props.slow))
	const factor = computed(() => (slow.value ? CEREMONY_SLOW_FACTOR : 1))

	function scaled(seconds) {
		return `${(seconds * factor.value).toFixed(3)}s`
	}

	// 音效与 CSS 动画共用同一时间轴
	const CUE = {
		build: 500,
		fall: 1250,
		impact: 1670
	}

	const kindLabel = computed(() => (props.kind === 'capsule' ? '时光胶囊' : '生涯'))
	const stampText = computed(() => props.stamp || (props.kind === 'capsule' ? '已封存' : '已入册'))
	const leadText = computed(() => `${kindLabel.value} · 录入中`)
	const doneText = computed(() => `${kindLabel.value} · ${stampText.value}`)
	const landed = ref(false)

	const iconSrc = computed(() => String(props.icon || '').trim())

	// 日期解析：1996-05-12 → 「1996 年5月12日」；-0399-01-01 → 「公元前 399 年1月1日」
	const dateParts = computed(() => {
		const raw = String(props.date || '').trim()
		if (!raw) return null
		const negative = raw[0] === '-'
		const parts = (negative ? raw.slice(1) : raw).split('-')
		if (parts.length < 3 || !parts[0] || !parts[1] || !parts[2]) return null
		return {
			prefix: negative ? '公元前' : '',
			year: String(Number(parts[0])),
			suffix: `年${Number(parts[1])}月${Number(parts[2])}日`
		}
	})

	const month = computed(() => {
		const raw = String(props.date || '').trim()
		const parts = (raw[0] === '-' ? raw.slice(1) : raw).split('-')
		const m = Number(parts[1] || 0)
		return m >= 1 && m <= 12 ? m : 1
	})

	// 轴下月份刻度：以事件月份为中心，左右各两个月
	const ticks = computed(() => {
		const wrap = value => ((value - 1 + 12) % 12) + 1
		const offsets = [-2, -1, 0, 1, 2]
		const lefts = [12, 31, 50, 69, 88]
		return offsets.map((offset, index) => ({
			label: `${wrap(month.value + offset)}月`,
			left: lefts[index],
			center: offset === 0
		}))
	})

	const displayTitle = computed(() => {
		const text = String(props.title || '').trim() || (props.kind === 'capsule' ? '时光胶囊' : '生涯事件')
		return text.length > 14 ? `${text.slice(0, 14)}…` : text
	})

	// ---------- 音效 ----------
	const SOUND_CONF = {
		build: { src: '/static/audio/ceremony_build.wav', volume: 0.55 },
		fall: { src: '/static/audio/ceremony_fall.wav', volume: 0.7 },
		stamp: { src: '/static/audio/ceremony_stamp.wav', volume: 0.9 }
	}
	const audioPool = {}
	const cueTimers = []

	function playSound(name) {
		try {
			let ctx = audioPool[name]
			if (!ctx) {
				const conf = SOUND_CONF[name]
				ctx = uni.createInnerAudioContext()
				ctx.autoplay = false
				ctx.src = conf.src
				ctx.volume = conf.volume
				audioPool[name] = ctx
			}
			ctx.stop()
			ctx.play()
		} catch (e) {
			// 音效播放失败时静默跳过，不影响过场本身
		}
	}

	function addCue(delay, fn) {
		cueTimers.push(setTimeout(() => {
			try { fn() } catch (e) { /* 同上，静默 */ }
		}, delay * factor.value))
	}

	function clearCues() {
		while (cueTimers.length) clearTimeout(cueTimers.pop())
	}

	watch(() => props.visible, value => {
		clearCues()
		if (!value) return
		landed.value = false
		// 时间轴构建
		addCue(CUE.build, () => playSound('build'))
		// 节点下坠
		addCue(CUE.fall, () => playSound('fall'))
		// 落在轴上：闷响 + 振动 + 状态切「已入册」
		addCue(CUE.impact, () => {
			playSound('stamp')
			landed.value = true
			try { uni.vibrateShort({ type: 'heavy' }) } catch (e) { /* 平台不支持则忽略 */ }
		})
	}, { immediate: true })

	onUnmounted(() => {
		clearCues()
		Object.keys(audioPool).forEach(key => {
			try { audioPool[key].destroy() } catch (e) { /* 忽略 */ }
		})
	})
</script>

<style scoped>
/* ---------- 节奏变量：改这里即可整体调速 ---------- */
.ceremony-mask {
	--t-fade: 0.4s;
	--d-fade: 0.04s;
	--t-axis: 0.6s;
	--d-axis: 0.5s;
	--t-anticipate: 0.13s;
	--d-anticipate: 1.12s;
	--t-fall: 0.42s;
	--d-fall: 1.25s;
	--t-bounce: 0.52s;
	--d-bounce: 1.67s;
	--t-ring: 0.6s;
	--d-ring: 1.67s;
	--t-seal: 0.46s;
	--d-seal: 2.1s;
	--t-meta: 0.4s;
	--d-meta: 2.2s;
	--t-mask-out: 0.35s;
	--d-mask-out: 2.5s;
}

/* 慢放 3 倍：仅用于调试观察 */
.ceremony-mask.slow {
	--t-fade: 1.2s;
	--d-fade: 0.12s;
	--t-axis: 1.8s;
	--d-axis: 1.5s;
	--t-anticipate: 0.39s;
	--d-anticipate: 3.36s;
	--t-fall: 1.26s;
	--d-fall: 3.75s;
	--t-bounce: 1.56s;
	--d-bounce: 5.01s;
	--t-ring: 1.8s;
	--d-ring: 5.01s;
	--t-seal: 1.38s;
	--d-seal: 6.3s;
	--t-meta: 1.2s;
	--d-meta: 6.6s;
	--t-mask-out: 1.05s;
	--d-mask-out: 7.5s;
}

/* ---------- 殿堂底色 ---------- */
.ceremony-mask {
	position: fixed;
	top: 0;
	right: 0;
	bottom: 0;
	left: 0;
	z-index: 9999;
	display: flex;
	align-items: center;
	justify-content: center;
	overflow: hidden;
	background:
		repeating-linear-gradient(0deg, rgba(255, 244, 224, 0.014) 0, 1rpx, transparent 1rpx, transparent 4rpx),
		radial-gradient(130% 100% at 50% 30%, #2b2116 0%, #1a130d 52%, #0d0906 100%);
	animation: ceremonyMaskIn 0.25s ease-out both, ceremonyMaskOut var(--t-mask-out) ease-in var(--d-mask-out) both;
}

.ceremony-halo {
	position: absolute;
	left: 50%;
	top: 38%;
	width: 900rpx;
	height: 900rpx;
	margin: -450rpx 0 0 -450rpx;
	border-radius: 50%;
	background: radial-gradient(circle, rgba(230, 200, 143, 0.07) 0%, rgba(230, 200, 143, 0.02) 42%, transparent 68%);
	animation: haloBreath 1.2s ease-out 0.1s both;
	pointer-events: none;
}

.ceremony-scene {
	position: relative;
	z-index: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	width: 100%;
	max-width: 660rpx;
	padding: 0 24rpx;
	animation: sceneImpact 0.34s cubic-bezier(0.33, 0, 0.67, 1) var(--d-ring) both;
}

/* ---------- 步骤 1：文字组，渐显后固定不动 ---------- */
.event-text {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 485rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	animation: textFadeIn var(--t-fade) cubic-bezier(0.215, 0.61, 0.355, 1) var(--d-fade) both;
}

.ceremony-date-row {
	display: flex;
	align-items: baseline;
	justify-content: center;
}

.ceremony-date-sec {
	font-family: var(--vus-font-serif);
	font-size: 26rpx;
	letter-spacing: 4rpx;
	color: rgba(230, 200, 143, 0.85);
}

.ceremony-date-year {
	margin: 0 4rpx;
	font-family: var(--vus-font-serif);
	font-size: 54rpx;
	letter-spacing: 6rpx;
	padding-left: 6rpx;
	color: #e6c88f;
	text-shadow: 0 0 30rpx rgba(230, 200, 143, 0.22);
}

.ceremony-title-row {
	margin-top: 4rpx;
	display: flex;
	justify-content: center;
}

.ceremony-title {
	font-family: var(--vus-font-serif);
	font-size: 40rpx;
	line-height: 1.45;
	letter-spacing: 2rpx;
	color: #f2e5cc;
	text-align: center;
	text-shadow: 0 0 26rpx rgba(243, 229, 204, 0.14);
}

.eyebrow-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	margin-top: 18rpx;
}

.eyebrow-rule {
	width: 48rpx;
	height: 1rpx;
}

.rule-l {
	background: linear-gradient(90deg, transparent, rgba(230, 200, 143, 0.36));
}

.rule-r {
	background: linear-gradient(270deg, transparent, rgba(230, 200, 143, 0.36));
}

.ceremony-eyebrow {
	font-size: 20rpx;
	letter-spacing: 7rpx;
	padding-left: 6rpx;
	color: rgba(230, 200, 143, 0.6);
}

.status-live {
	transition: opacity 0.3s ease;
}

.status-live.faded {
	opacity: 0;
}

.status-end {
	position: absolute;
	left: 50%;
	transform: translateX(-50%);
	white-space: nowrap;
	opacity: 0;
	transition: opacity 0.3s ease 0.08s;
}

.status-end.shown {
	opacity: 1;
}

/* ---------- 时间轴容器 ---------- */
/* 轴面 120 + 节点 166 + 起点上移 140 + 间距 26 + 文字 ≈ 680 */
.timeline-wrap {
	position: relative;
	width: 100%;
	height: 680rpx;
	margin-top: 26rpx;
}

/* ---------- 步骤 2：轨道（仿生涯时间轴：双线细轨） ---------- */
.axis-line {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 120rpx;
	height: 8rpx;
	box-sizing: border-box;
	border-top: 3rpx solid #c9ab7e;
	border-bottom: 1rpx solid rgba(230, 200, 143, 0.5);
	transform-origin: 0% 50%;
	animation: axisDraw var(--t-axis) cubic-bezier(0.19, 1, 0.22, 1) var(--d-axis) both;
}

.axis-glow {
	position: absolute;
	left: 50%;
	top: -14rpx;
	width: 300rpx;
	height: 34rpx;
	margin-left: -150rpx;
	border-radius: 50%;
	background: radial-gradient(ellipse at center, rgba(230, 200, 143, 0.34) 0%, transparent 70%);
	opacity: 0;
	animation: axisGlow var(--t-ring) ease-out var(--d-ring) both;
}

/* 轴下月份刻度 */
.axis-ticks {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 120rpx;
	height: 0;
}

.tick {
	position: absolute;
	top: 8rpx;
	transform: translateX(-50%);
	display: flex;
	flex-direction: column;
	align-items: center;
	animation: tickPop 0.3s ease-out both;
}

.tick-mark {
	width: 2rpx;
	height: 14rpx;
	background: rgba(230, 200, 143, 0.35);
}

.tick-label {
	margin-top: 12rpx;
	font-family: var(--vus-font-serif);
	font-size: 19rpx;
	letter-spacing: 1rpx;
	color: rgba(230, 200, 143, 0.42);
	white-space: nowrap;
}

.tick.center .tick-mark {
	height: 20rpx;
	background: rgba(230, 200, 143, 0.75);
}

.tick.center .tick-label {
	color: #e6c88f;
	letter-spacing: 2rpx;
}

/* ---------- 步骤 3：事件节点（图标 + 竖线 + 轴点） ---------- */
/* 静止位置 = 起点：255rpx；动画向下走 140rpx → 结束落在 115rpx
   115rpx 时轴点占 115~133rpx，中心 124rpx = 轨道中心线，即 node-dot 骑在时间轴上 */
.event-node {
	position: absolute;
	left: 50%;
	bottom: 255rpx;
	transform: translateX(-50%);
	display: flex;
	flex-direction: column;
	align-items: center;
	animation:
		fadeOnly var(--t-fade) ease-out var(--d-fade) both,
		nodeAnticipate var(--t-anticipate) cubic-bezier(0.4, 0, 1, 1) var(--d-anticipate) both,
		nodeFall var(--t-fall) cubic-bezier(0.55, 0.085, 0.68, 0.53) var(--d-fall) both;
}

/* 落到轴上后图标跳动 */
.node-icon-box {
	width: 58rpx;
	height: 58rpx;
	box-sizing: border-box;
	border: 2rpx solid rgba(201, 171, 126, 0.85);
	border-radius: 50%;
	background: radial-gradient(circle at 42% 36%, rgba(230, 200, 143, 0.22), rgba(230, 200, 143, 0.05) 70%, transparent);
	box-shadow: 0 0 26rpx rgba(230, 200, 143, 0.22);
	display: flex;
	align-items: center;
	justify-content: center;
	animation: nodeBounce var(--t-bounce) cubic-bezier(0.33, 0, 0.67, 1) var(--d-bounce) both;
}

.node-icon-box.capsule {
	border-radius: 16rpx;
}

.node-icon-img {
	width: 36rpx;
	height: 36rpx;
}

.node-vertical-line {
	width: 2rpx;
	height: 90rpx;
	background: linear-gradient(180deg, rgba(201, 171, 126, 0.5) 0%, rgba(201, 171, 126, 0.14) 100%);
}

.node-dot {
	width: 18rpx;
	height: 18rpx;
	box-sizing: border-box;
	border-radius: 50%;
	background: #14100b;
	border: 3rpx solid #c9ab7e;
	box-shadow: 0 0 0 4rpx rgba(201, 171, 126, 0.12);
	animation: dotPulse var(--t-bounce) ease-out var(--d-bounce) both;
}

/* 落入时的轴面涟漪 */
.impact-ring {
	position: absolute;
	left: 50%;
	bottom: 112rpx;
	width: 140rpx;
	height: 24rpx;
	margin-left: -70rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(230, 200, 143, 0.6);
	opacity: 0;
	animation: impactRipple var(--t-ring) ease-out var(--d-ring) both;
}

/* ---------- 步骤 5：朱印 ---------- */
.ceremony-seal {
	position: absolute;
	right: 6rpx;
	bottom: 152rpx;
	width: 82rpx;
	height: 82rpx;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	border: 4rpx solid rgba(186, 73, 56, 0.9);
	border-radius: 8rpx;
	background: rgba(186, 73, 56, 0.06);
	box-shadow: 0 0 26rpx rgba(186, 73, 56, 0.2);
	animation: sealPress var(--t-seal) cubic-bezier(0.34, 1.56, 0.64, 1) var(--d-seal) both;
}

.seal-char {
	font-family: var(--vus-font-serif);
	font-size: 24rpx;
	font-weight: 700;
	line-height: 1.2;
	letter-spacing: 2rpx;
	color: #c8503f;
}

.ceremony-meta {
	margin-top: 4rpx;
	font-size: 21rpx;
	letter-spacing: 2rpx;
	color: rgba(233, 220, 198, 0.5);
	text-align: center;
	animation: textFadeIn var(--t-meta) ease-out var(--d-meta) both;
}

/* ---------- 关键帧 ---------- */
@keyframes ceremonyMaskIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

@keyframes ceremonyMaskOut {
	from { opacity: 1; }
	to { opacity: 0; }
}

@keyframes haloBreath {
	from { opacity: 0; transform: scale(0.92); }
	to { opacity: 1; transform: scale(1); }
}

/* 步骤 1：文字与节点一起渐显 */
@keyframes textFadeIn {
	from { opacity: 0; transform: translateY(12rpx); }
	to { opacity: 1; transform: translateY(0); }
}

/* 只做透明度，不碰 transform，避免覆盖居中位移 */
@keyframes fadeOnly {
	from { opacity: 0; }
	to { opacity: 1; }
}

/* 步骤 2：轨道自左向右画出 */
@keyframes axisDraw {
	from { transform: scaleX(0); }
	to { transform: scaleX(1); }
}

@keyframes axisGlow {
	from { opacity: 0; transform: scaleX(0.4); }
	to { opacity: 1; transform: scaleX(1); }
}

@keyframes tickPop {
	from { opacity: 0; transform: translateX(-50%) scale(0.4); }
	to { opacity: 1; transform: translateX(-50%) scale(1); }
}

/* 步骤 3 前：微微一抬再松手 */
@keyframes nodeAnticipate {
	from { transform: translate(-50%, 0); }
	to { transform: translate(-50%, -14rpx); }
}

/* 步骤 3：起点上移 140rpx，终点仍落在轨道中心（位置不变） */
@keyframes nodeFall {
	from { transform: translate(-50%, -14rpx); }
	to { transform: translate(-50%, 140rpx); }
}

/* 步骤 4：落入后图标跳动（衰减弹跳） */
@keyframes nodeBounce {
	0% { transform: translateY(0); }
	18% { transform: translateY(16rpx) scale(1.08, 0.92); }
	42% { transform: translateY(-14rpx) scale(0.98, 1.03); }
	64% { transform: translateY(4rpx) scale(1.02, 0.99); }
	82% { transform: translateY(-5rpx); }
	100% { transform: translateY(0); }
}

/* 轴点：落入时的一圈脉冲 */
@keyframes dotPulse {
	0% { transform: scale(1); box-shadow: 0 0 0 4rpx rgba(201, 171, 126, 0.12); }
	22% { transform: scale(1.25); box-shadow: 0 0 0 12rpx rgba(201, 171, 126, 0.3); }
	60% { transform: scale(1); box-shadow: 0 0 0 6rpx rgba(201, 171, 126, 0.16); }
	100% { transform: scale(1); box-shadow: 0 0 0 4rpx rgba(201, 171, 126, 0.12); }
}

@keyframes impactRipple {
	0% { opacity: 0.85; transform: scaleX(0.3); }
	100% { opacity: 0; transform: scaleX(2.2); }
}

/* 落轴震感：极小幅度 */
@keyframes sceneImpact {
	0% { transform: translateY(0); }
	22% { transform: translateY(4rpx); }
	46% { transform: translateY(-3rpx); }
	70% { transform: translateY(1.5rpx); }
	100% { transform: translateY(0); }
}

@keyframes sealPress {
	0% { opacity: 0; transform: rotate(-18deg) scale(1.6); }
	55% { opacity: 1; transform: rotate(-7deg) scale(0.96); }
	76% { transform: rotate(-7deg) scale(1.03); }
	100% { opacity: 1; transform: rotate(-7deg) scale(1); }
}
</style>
