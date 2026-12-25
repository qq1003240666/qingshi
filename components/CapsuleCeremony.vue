<template>
	<view v-if="visible" class="cc-mask" :class="{ slow }">
		<view class="cc-halo" aria-hidden="true"></view>

		<!-- 环境微尘 -->
		<view class="cc-dust-field" aria-hidden="true">
			<view v-for="n in 8" :key="'du' + n" class="cc-dust" :style="dustStyle(n)"></view>
		</view>

		<view class="cc-stage">
			<!-- 眉题：封存中 / 已封存 -->
			<view class="cc-eyebrow-row">
				<view class="cc-rule rl" aria-hidden="true"></view>
				<view class="cc-eyebrow-box">
					<text class="cc-eyebrow" :class="{ faded: landed }">时光胶囊 · 封存中</text>
					<text class="cc-eyebrow cc-eyebrow-end" :class="{ shown: landed }">时光胶囊 · 已封存</text>
				</view>
				<view class="cc-rule rr" aria-hidden="true"></view>
			</view>

			<!-- 胶囊标题 -->
			<view class="cc-title-row">
				<text class="cc-title">{{ displayTitle }}</text>
			</view>

			<!-- 时间长河：全程存在 -->
			<view class="cc-river" aria-hidden="true">
				<view class="cc-flow f1" aria-hidden="true"></view>
				<view class="cc-flow f2" aria-hidden="true"></view>
				<view class="cc-flow f3" aria-hidden="true"></view>
			</view>

			<!-- 约定之日的刻度：光粒最终漂到这里点亮 -->
			<view class="cc-dest" aria-hidden="true">
				<view class="cc-dest-dot" aria-hidden="true"></view>
				<text class="cc-dest-date">{{ dateLabel }}</text>
			</view>

			<!-- 光粒入水的涟漪 -->
			<view class="cc-ripple" aria-hidden="true"></view>

			<!-- 信封组：按真实信封结构分层
				 后片（高出前片一截，形成口部背边）→ 打开的盖子（后片延伸，手稿在其前面滑入）
				 → 手稿 → 前片口袋 → 口沿缝 → 折下的盖子（盖住口部）→ 蜡 + 封字印（压在盖子尖端） -->
			<view class="cc-envelope" aria-hidden="true">
				<!-- 后片 -->
				<view class="cc-env-back">
					<view class="cc-env-back-crease"></view>
				</view>
				<!-- 打开的盖子：在手稿后面，折叠前半段压平 -->
				<view class="cc-env-flap-open">
					<view class="cc-env-flap-tri"></view>
					<view class="cc-env-flap-tri2"></view>
				</view>
				<!-- 手稿裁剪框：底边就是信封口沿。手稿只在口沿之上可见，
					 一旦沉过口沿线即被物理裁掉——真正"进口袋"，不依赖 z-index -->
				<view class="cc-ms-clip">
					<view class="cc-manuscript">
						<view class="cc-ms-line" style="width: 82%"></view>
						<view class="cc-ms-line" style="width: 90%"></view>
						<view class="cc-ms-line" style="width: 68%"></view>
						<view class="cc-ms-line" style="width: 86%"></view>
						<view class="cc-ms-line" style="width: 44%"></view>
					</view>
				</view>
				<!-- 前片口袋 -->
				<view class="cc-env-front"></view>
				<!-- 口沿缝 -->
				<view class="cc-env-mouth"></view>
				<!-- 折下的盖子：折叠后半段翻到前面，盖住口部 -->
				<view class="cc-env-flap-closed">
					<view class="cc-env-flap-tri"></view>
					<view class="cc-env-flap-tri2"></view>
				</view>
				<!-- 滴蜡 + 封字印：压在折下盖子的尖端 -->
				<view class="cc-env-wax">
					<view class="cc-wax-ring"></view>
				</view>
				<view class="cc-env-seal">
					<text class="cc-env-seal-char">封</text>
				</view>
			</view>

			<!-- 化光：闪光 + 光粒 -->
			<view class="cc-flash" aria-hidden="true"></view>
			<view class="cc-orb" aria-hidden="true"></view>

			<!-- 承诺文案：随机一条，漂移途中浮现 -->
			<view class="cc-promise">
				<text class="cc-p1">{{ activePromise.p1 }}</text>
				<text class="cc-p2">{{ activePromise.p2 }}</text>
			</view>

			<text v-if="meta" class="cc-meta">{{ meta }}</text>
		</view>
	</view>
</template>

<script setup>
	import { computed, ref, watch, onUnmounted } from 'vue'
	import { CEREMONY_SLOW, CEREMONY_SLOW_FACTOR } from '@/common/ceremonyTiming'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		title: { type: String, default: '' },
		date: { type: String, default: '' },
		meta: { type: String, default: '' },
		slow: { type: Boolean, default: undefined }
	})

	const slow = computed(() => (props.slow === undefined ? CEREMONY_SLOW : props.slow))
	const factor = computed(() => (slow.value ? CEREMONY_SLOW_FACTOR : 1))

	// 各幕的音效时刻（毫秒），与 CSS 变量一一对应
	const CUE = {
		msShow: 350,    // 手稿浮现
		msDrop: 1300,   // 手稿落入信封（完全没入）
		flap: 1950,     // 盖子开始折下
		wax: 2350,      // 滴蜡
		seal: 2750,     // 封字印压下
		glow: 3500,     // 信封化光收缩
		dive: 4000,     // 光粒坠入河中
		arrive: 5750,   // 光粒到达约定之日
		done: 5850      // 眉题切「已封存」
	}

	// 承诺文案：每次封存随机一条
	const PROMISES = [
		{ p1: '时辰未至，无人可阅', p2: '至期之日，唯你我可见' },
		{ p1: '缄于今日，藏于流年', p2: '待到佳期，与君共启' },
		{ p1: '此心封缄，付与光阴', p2: '千日之后，方许重逢' },
		{ p1: '一纸心事，深藏于河', p2: '他年此日，唯君可览' },
		{ p1: '字句既藏，天地不知', p2: '约期而至，独与君阅' },
		{ p1: '封于此刻，无人得见', p2: '启于来日，你我共之' },
		{ p1: '藏之心笺，托付长河', p2: '佳期如约，启者唯卿' },
		{ p1: '此时缄默，来时方开', p2: '一诺千金，唯待君来' }
	]
	const activePromise = ref(PROMISES[0])

	const displayTitle = computed(() => {
		const text = String(props.title || '').trim() || '时光胶囊'
		return text.length > 12 ? `${text.slice(0, 12)}…` : text
	})

	const dateParts = computed(() => {
		const raw = String(props.date || '').trim()
		if (!raw) return null
		const negative = raw[0] === '-'
		const parts = (negative ? raw.slice(1) : raw).split('-')
		if (parts.length < 3 || !parts[0] || !parts[1] || !parts[2]) return null
		return {
			year: String(Number(parts[0])),
			month: Number(parts[1]),
			day: Number(parts[2])
		}
	})

	const dateLabel = computed(() => (dateParts.value ? `${dateParts.value.year} 年${dateParts.value.month}月${dateParts.value.day}日` : '来日'))
	const landed = ref(false)

	// 微尘位置：确定性伪随机，避免每次刷新跳动
	function dustStyle(n) {
		const seed = (n * 2654435761) % 100000
		const left = 6 + ((seed % 880) / 10)
		const top = 20 + (((seed * 7) % 640) / 10)
		const size = 4 + ((seed * 13) % 9)
		const delay = ((seed * 31) % 2600) / 1000
		const duration = 3 + ((seed * 17) % 2600) / 1000
		return {
			left: `${left}%`,
			top: `${top}%`,
			width: `${size}rpx`,
			height: `${size}rpx`,
			animationDelay: `${delay}s`,
			animationDuration: `${duration}s`
		}
	}

	// ---------- 音效 ----------
	const SOUND_CONF = {
		tick: { src: '/static/audio/ceremony_tick.wav', volume: 0.32 },
		build: { src: '/static/audio/ceremony_build.wav', volume: 0.5 },
		fall: { src: '/static/audio/ceremony_fall.wav', volume: 0.6 },
		insert: { src: '/static/audio/ceremony_insert.wav', volume: 0.45 },
		stamp: { src: '/static/audio/ceremony_stamp.wav', volume: 0.85 }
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
			// 音效失败不阻断过场
		}
	}

	function addCue(delay, fn) {
		cueTimers.push(setTimeout(() => {
			try { fn() } catch (e) { /* 静默 */ }
		}, delay * factor.value))
	}

	function clearCues() {
		while (cueTimers.length) clearTimeout(cueTimers.pop())
	}

	watch(() => props.visible, value => {
		clearCues()
		if (!value) return
		landed.value = false
		activePromise.value = PROMISES[Math.floor(Math.random() * PROMISES.length)]
		addCue(CUE.msShow, () => playSound('tick'))
		addCue(CUE.msDrop, () => playSound('fall'))
		addCue(CUE.flap, () => playSound('insert'))
		addCue(CUE.wax, () => playSound('insert'))
		addCue(CUE.seal, () => {
			playSound('stamp')
			try { uni.vibrateShort({ type: 'light' }) } catch (e) { /* 忽略 */ }
		})
		addCue(CUE.glow, () => playSound('build'))
		addCue(CUE.dive, () => playSound('fall'))
		addCue(CUE.arrive, () => {
			playSound('insert')
			try { uni.vibrateShort({ type: 'medium' }) } catch (e) { /* 忽略 */ }
		})
		addCue(CUE.done, () => {
			playSound('tick')
			landed.value = true
			try { uni.vibrateShort({ type: 'heavy' }) } catch (e) { /* 忽略 */ }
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
/* ---------- 节奏变量（正式速度） ---------- */
.cc-mask {
	--t-letter: 0.4s;
	--d-letter: 0.2s;
	--t-river: 0.5s;
	--d-river: 0.15s;
	--t-env: 0.4s;
	--d-env: 0.3s;
	--t-ms: 0.35s;
	--d-ms: 0.95s;
	--t-msdrop: 0.5s;
	--d-msdrop: 1.3s;
	--t-flap-fold: 0.22s;
	--d-flap: 1.95s;
	--d-flap2: 2.17s;
	--t-wax: 0.35s;
	--d-wax: 2.35s;
	--t-seal: 0.4s;
	--d-seal: 2.75s;
	--t-shrink: 0.4s;
	--d-shrink: 3.5s;
	--t-emerge: 0.28s;
	--d-emerge: 3.78s;
	--t-flash: 0.42s;
	--d-flash: 3.82s;
	--t-drop: 0.55s;
	--d-drop: 4.0s;
	--t-ripple: 0.7s;
	--d-ripple: 4.7s;
	--t-drift: 1.1s;
	--d-drift: 4.65s;
	--t-promise: 0.45s;
	--d-promise: 4.9s;
	--t-arrive: 0.5s;
	--d-arrive: 5.75s;
	--t-date: 0.4s;
	--d-date: 5.85s;
	--t-meta: 0.4s;
	--d-meta: 5.85s;
	--t-out: 0.4s;
	--d-out: 6.4s;
}

/* 慢放 3 倍：仅调试用 */
.cc-mask.slow {
	--t-letter: 1.2s; --d-letter: 0.6s;
	--t-river: 1.5s; --d-river: 0.45s;
	--t-env: 1.2s; --d-env: 0.9s;
	--t-ms: 1.05s; --d-ms: 2.85s;
	--t-msdrop: 1.5s; --d-msdrop: 3.9s;
	--t-flap-fold: 0.66s; --d-flap: 5.85s;
	--d-flap2: 6.51s;
	--t-wax: 1.05s; --d-wax: 7.05s;
	--t-seal: 1.2s; --d-seal: 8.25s;
	--t-shrink: 1.2s; --d-shrink: 10.5s;
	--t-emerge: 0.84s; --d-emerge: 11.34s;
	--t-flash: 1.26s; --d-flash: 11.46s;
	--t-drop: 1.65s; --d-drop: 12.0s;
	--t-ripple: 2.1s; --d-ripple: 14.1s;
	--t-drift: 3.3s; --d-drift: 13.95s;
	--t-promise: 1.35s; --d-promise: 14.7s;
	--t-arrive: 1.5s; --d-arrive: 17.25s;
	--t-date: 1.2s; --d-date: 17.55s;
	--t-meta: 1.2s; --d-meta: 17.55s;
	--t-out: 1.2s; --d-out: 19.2s;
}

/* ---------- 幕布 ---------- */
.cc-mask {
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
		repeating-linear-gradient(0deg, rgba(255, 244, 224, 0.012) 0, 1rpx, transparent 1rpx, transparent 5rpx),
		radial-gradient(130% 100% at 50% 30%, #241a10 0%, #150f0a 55%, #090604 100%);
	animation: ccMaskIn 0.25s ease-out both, ccMaskOut var(--t-out) ease-in var(--d-out) both;
}

.cc-halo {
	position: absolute;
	left: 50%;
	top: 44%;
	width: 960rpx;
	height: 960rpx;
	margin: -480rpx 0 0 -480rpx;
	border-radius: 50%;
	background: radial-gradient(circle, rgba(230, 200, 143, 0.07) 0%, rgba(230, 200, 143, 0.02) 45%, transparent 70%);
	animation: ccHaloIn 1s ease-out 0.1s both;
	pointer-events: none;
}

.cc-dust-field {
	position: absolute;
	top: 0;
	right: 0;
	bottom: 0;
	left: 0;
	overflow: hidden;
	pointer-events: none;
}

.cc-dust {
	position: absolute;
	border-radius: 50%;
	background: radial-gradient(circle, rgba(240, 216, 158, 0.85) 0%, rgba(240, 216, 158, 0) 70%);
	animation: ccDustFloat ease-in-out infinite both;
	opacity: 0;
}

/* ---------- 舞台 ---------- */
.cc-stage {
	position: relative;
	width: 100%;
	max-width: 660rpx;
	height: 900rpx;
}

/* ---------- 眉题 ---------- */
.cc-eyebrow-row {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 848rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 18rpx;
	animation: ccFade var(--t-letter) ease-out var(--d-letter) both;
}

.cc-rule {
	width: 56rpx;
	height: 1rpx;
}

.cc-rule.rl { background: linear-gradient(90deg, transparent, rgba(230, 200, 143, 0.4)); }
.cc-rule.rr { background: linear-gradient(270deg, transparent, rgba(230, 200, 143, 0.4)); }

.cc-eyebrow-box {
	position: relative;
}

.cc-eyebrow {
	font-size: 20rpx;
	letter-spacing: 7rpx;
	padding-left: 7rpx;
	color: rgba(230, 200, 143, 0.62);
}

.cc-eyebrow.faded {
	opacity: 0;
	transition: opacity 0.3s ease;
}

.cc-eyebrow-end {
	position: absolute;
	top: 0;
	left: 50%;
	transform: translateX(-50%);
	white-space: nowrap;
	opacity: 0;
	transition: opacity 0.3s ease 0.08s;
}

.cc-eyebrow-end.shown {
	opacity: 1;
}

/* ---------- 胶囊标题 ---------- */
.cc-title-row {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 778rpx;
	display: flex;
	justify-content: center;
	animation: ccTitleIn var(--t-letter) cubic-bezier(0.215, 0.61, 0.355, 1) var(--d-letter) both;
	z-index: 9;
}

.cc-title {
	font-family: var(--vus-font-serif);
	font-size: 32rpx;
	letter-spacing: 3rpx;
	color: #e6c88f;
	text-shadow: 0 0 26rpx rgba(230, 200, 143, 0.24);
	max-width: 600rpx;
	overflow: hidden;
	white-space: nowrap;
	text-overflow: ellipsis;
}

/* ---------- 时间长河：全程存在 ---------- */
.cc-river {
	position: absolute;
	left: 4%;
	right: 4%;
	bottom: 320rpx;
	height: 36rpx;
	border-radius: 50%;
	background:
		linear-gradient(90deg,
			rgba(230, 200, 143, 0) 0%,
			rgba(230, 200, 143, 0.34) 12%,
			rgba(230, 200, 143, 0.42) 50%,
			rgba(230, 200, 143, 0.34) 88%,
			rgba(230, 200, 143, 0) 100%);
	box-shadow: 0 0 34rpx rgba(230, 200, 143, 0.14);
	animation: ccFade var(--t-river) ease-out var(--d-river) both;
	z-index: 1;
	overflow: hidden;
}

.cc-flow {
	position: absolute;
	bottom: 14rpx;
	width: 46rpx;
	height: 5rpx;
	border-radius: 3rpx;
	background: linear-gradient(90deg, rgba(240, 216, 158, 0), rgba(240, 216, 158, 0.75), rgba(240, 216, 158, 0));
	animation: ccFlow linear infinite both;
}

.cc-flow.f1 { animation-duration: 3.6s; animation-delay: 0.4s; }
.cc-flow.f2 { width: 34rpx; animation-duration: 4.4s; animation-delay: 1.6s; }
.cc-flow.f3 { width: 40rpx; animation-duration: 3.9s; animation-delay: 2.8s; }

/* ---------- 约定之日刻度 ---------- */
.cc-dest {
	position: absolute;
	left: 84%;
	bottom: 320rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	transform: translateX(-50%);
	z-index: 9;
}

.cc-dest-dot {
	width: 14rpx;
	height: 14rpx;
	margin-bottom: 46rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 40% 34%, #fff3d4 0%, #e6c88f 55%, rgba(230, 200, 143, 0.2) 100%);
	box-shadow: 0 0 16rpx rgba(240, 216, 158, 0.6);
	animation: ccArriveGlow var(--t-arrive) cubic-bezier(0.33, 1, 0.68, 1) var(--d-arrive) both;
}

.cc-dest-date {
	margin-top: 4rpx;
	font-family: var(--vus-font-serif);
	font-size: 21rpx;
	letter-spacing: 2rpx;
	white-space: nowrap;
	color: #e6c88f;
	text-shadow: 0 0 16rpx rgba(230, 200, 143, 0.4);
	opacity: 0;
	animation: ccDestDateIn var(--t-date) ease-out var(--d-date) both;
}

/* ---------- 信封组：真实信封分层 ----------
   后片(z1，高出前片 24rpx 形成口部背边) → 打开的盖子(z1，后片延伸)
   → 手稿(z2，口袋内) → 前片口袋(z3) → 口沿缝(z4)
   → 折下的盖子(z5，内面朝外盖住口部) → 蜡(z6) + 封印(z7，压在盖子尖端) */
.cc-envelope {
	position: absolute;
	left: 50%;
	bottom: 480rpx;
	width: 360rpx;
	height: 260rpx;
	margin-left: -180rpx;
	animation:
		ccEnvelopeIn var(--t-env) cubic-bezier(0.215, 0.61, 0.355, 1) var(--d-env) both,
		ccShrink var(--t-shrink) cubic-bezier(0.55, 0.085, 0.68, 0.53) var(--d-shrink) both;
	z-index: 4;
}

/* 后片：一整张纸，比前片高 24rpx；露出的口部背边压暗（口袋内侧） */
.cc-env-back {
	position: absolute;
	left: 10rpx;
	bottom: 0;
	width: 340rpx;
	height: 214rpx;
	box-sizing: border-box;
	border-radius: 10rpx 10rpx 14rpx 14rpx;
	background:
		linear-gradient(180deg, rgba(74, 54, 32, 0.5) 0, rgba(74, 54, 32, 0.18) 24rpx, transparent 56rpx),
		repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.03) 0, 2rpx, transparent 2rpx, 4rpx),
		linear-gradient(180deg, #d3bf95 0%, #c3ab7e 100%);
	border: 1rpx solid rgba(150, 121, 84, 0.7);
	box-shadow:
		inset 0 2rpx 0 rgba(255, 250, 235, 0.2),
		inset 0 -6rpx 12rpx rgba(96, 72, 46, 0.3);
	z-index: 1;
}

.cc-env-back-crease {
	position: absolute;
	left: 10%;
	right: 10%;
	top: 36rpx;
	height: 2rpx;
	border-radius: 1rpx;
	background: linear-gradient(90deg, transparent, rgba(120, 94, 62, 0.32) 30%, rgba(120, 94, 62, 0.32) 70%, transparent);
}

/* 盖子（打开态）：后片的延伸三角，从背板顶部竖起；
   折叠前半段：绕根部压平（手稿在其前面滑入口袋，符合真实透视） */
.cc-env-flap-open {
	position: absolute;
	left: 40rpx;
	bottom: 210rpx;
	width: 280rpx;
	height: 100rpx;
	transform-origin: 50% 100%;
	animation: ccFlapFlatten var(--t-flap-fold) ease-in var(--d-flap) both;
	z-index: 1;
}

/* 盖子（折下态）：后半段从压平状态翻到信封正面，内面朝外 */
.cc-env-flap-closed {
	position: absolute;
	left: 40rpx;
	bottom: 210rpx;
	width: 280rpx;
	height: 100rpx;
	transform-origin: 50% 100%;
	animation: ccFlapClose var(--t-flap-fold) ease-out var(--d-flap2) both;
	z-index: 5;
}

/* 盖子三角：双层（外层暗、内层亮），翻下后内面朝外 */
.cc-env-flap-tri {
	position: absolute;
	left: 0;
	bottom: 0;
	width: 0;
	height: 0;
	border-left: 140rpx solid transparent;
	border-right: 140rpx solid transparent;
	border-bottom: 100rpx solid #d8c39c;
	filter: drop-shadow(0 4rpx 6rpx rgba(0, 0, 0, 0.22));
}

.cc-env-flap-tri2 {
	position: absolute;
	left: 10rpx;
	bottom: 5rpx;
	width: 0;
	height: 0;
	border-left: 130rpx solid transparent;
	border-right: 130rpx solid transparent;
	border-bottom: 90rpx solid #ecdcb4;
}

/* 手稿裁剪框：底边即信封口沿（bottom 186），overflow hidden 物理裁剪——
   手稿沉过口沿的部分直接消失（像沉入口袋），与 z-index 无关 */
.cc-ms-clip {
	position: absolute;
	left: 30rpx;
	bottom: 186rpx;
	width: 300rpx;
	height: 200rpx;
	overflow: hidden;
	z-index: 2;
}

/* 手稿：240×160，比信封小一圈；初始悬在口沿上方（裁剪框内 bottom 16），
   下沉 196rpx 后整体沉到裁剪框底边之下——从外面完全看不见 */
.cc-manuscript {
	position: absolute;
	left: 30rpx;
	bottom: 16rpx;
	width: 240rpx;
	height: 160rpx;
	box-sizing: border-box;
	border-radius: 6rpx;
	background:
		radial-gradient(120% 160% at 50% 0%, rgba(255, 254, 248, 0.99) 0%, rgba(246, 238, 222, 0.97) 78%, rgba(236, 224, 202, 0.97) 100%);
	border: 1rpx solid rgba(200, 186, 158, 0.75);
	box-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.22);
	animation:
		ccMsIn var(--t-ms) ease-out var(--d-ms) both,
		ccMsDrop var(--t-msdrop) cubic-bezier(0.55, 0.085, 0.68, 0.53) var(--d-msdrop) both;
}

.cc-ms-line {
	height: 7rpx;
	margin: 0 auto;
	border-radius: 4rpx;
	background: linear-gradient(90deg, rgba(147, 117, 90, 0.78), rgba(147, 117, 90, 0.62));
	opacity: 0.75;
}

.cc-ms-line:nth-child(1) { margin-top: 26rpx; }
.cc-ms-line:nth-child(2),
.cc-ms-line:nth-child(3),
.cc-ms-line:nth-child(4) { margin-top: 17rpx; }
.cc-ms-line:nth-child(5) { margin-top: 21rpx; }

/* 前片口袋：侧翼 + 底翼的正面，白净暖纸色 */
.cc-env-front {
	position: absolute;
	left: 10rpx;
	bottom: 0;
	width: 340rpx;
	height: 190rpx;
	box-sizing: border-box;
	border-radius: 10rpx 10rpx 14rpx 14rpx;
	background:
		linear-gradient(158deg, transparent 49.2%, rgba(150, 121, 84, 0.26) 49.9%, transparent 50.6%),
		linear-gradient(-158deg, transparent 49.2%, rgba(150, 121, 84, 0.26) 49.9%, transparent 50.6%),
		repeating-linear-gradient(90deg, rgba(255, 255, 255, 0.025) 0, 2rpx, transparent 2rpx, 4rpx),
		linear-gradient(180deg, #f7f0da 0%, #e9dab6 100%);
	border: 1rpx solid rgba(170, 143, 105, 0.7);
	box-shadow:
		inset 0 3rpx 0 rgba(255, 254, 246, 0.55),
		inset 0 8rpx 16rpx rgba(96, 72, 46, 0.2),
		inset 0 -4rpx 0 rgba(120, 94, 62, 0.28);
	z-index: 3;
}

/* 口沿缝：前片上沿的细缝 */
.cc-env-mouth {
	position: absolute;
	left: 24rpx;
	bottom: 186rpx;
	width: 312rpx;
	height: 4rpx;
	border-radius: 2rpx;
	background: linear-gradient(90deg, transparent, rgba(110, 86, 56, 0.55) 15%, rgba(110, 86, 56, 0.55) 85%, transparent);
	z-index: 4;
}

/* 滴蜡：压在折下盖子的尖端，把盖子粘在信封上 */
.cc-env-wax {
	position: absolute;
	left: 160rpx;
	bottom: 100rpx;
	width: 40rpx;
	height: 40rpx;
	box-sizing: border-box;
	border-radius: 50%;
	background: radial-gradient(circle at 40% 34%, #c05642 0%, #a3412f 62%, #8c3626 100%);
	box-shadow:
		0 4rpx 10rpx rgba(0, 0, 0, 0.35),
		0 0 18rpx rgba(184, 73, 58, 0.45);
	animation: ccWaxDrop var(--t-wax) cubic-bezier(0.34, 1.56, 0.64, 1) var(--d-wax) both;
	z-index: 6;
}

.cc-wax-ring {
	position: absolute;
	left: 50%;
	top: 50%;
	width: 22rpx;
	height: 22rpx;
	margin: -11rpx 0 0 -11rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(255, 235, 220, 0.4);
}

/* 封字印：压在蜡上（盖子尖端处） */
.cc-env-seal {
	position: absolute;
	left: 152rpx;
	bottom: 90rpx;
	width: 56rpx;
	height: 56rpx;
	box-sizing: border-box;
	display: flex;
	align-items: center;
	justify-content: center;
	border: 4rpx solid rgba(186, 73, 56, 0.92);
	border-radius: 10rpx;
	background: rgba(26, 16, 10, 0.35);
	box-shadow:
		0 6rpx 14rpx rgba(0, 0, 0, 0.4),
		0 0 20rpx rgba(200, 80, 63, 0.35);
	animation: ccEnvSealPress var(--t-seal) cubic-bezier(0.34, 1.56, 0.64, 1) var(--d-seal) both;
	z-index: 7;
}

.cc-env-seal-char {
	font-family: var(--vus-font-serif);
	font-size: 30rpx;
	font-weight: 700;
	color: #c8503f;
}

/* ---------- 化光 ---------- */
.cc-flash {
	position: absolute;
	left: 50%;
	bottom: 599rpx;
	width: 100rpx;
	height: 100rpx;
	margin-left: -50rpx;
	box-sizing: border-box;
	border-radius: 50%;
	border: 2rpx solid rgba(240, 216, 158, 0.8);
	opacity: 0;
	animation: ccFlash var(--t-flash) ease-out var(--d-flash) both;
	z-index: 8;
}

.cc-orb {
	position: absolute;
	left: 50%;
	bottom: 599rpx;
	width: 22rpx;
	height: 22rpx;
	margin-left: -11rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 42% 36%, #fff8e2 0%, #f0d89e 45%, rgba(240, 216, 158, 0.2) 100%);
	box-shadow: 0 0 26rpx rgba(240, 216, 158, 0.75);
	animation:
		ccOrbEmerge var(--t-emerge) ease-out var(--d-emerge) both,
		ccOrbDrop var(--t-drop) cubic-bezier(0.55, 0.085, 0.68, 0.53) var(--d-drop) both,
		ccOrbDrift var(--t-drift) cubic-bezier(0.33, 1, 0.68, 1) var(--d-drift) both;
	z-index: 8;
}

.cc-ripple {
	position: absolute;
	left: 50%;
	bottom: 331rpx;
	width: 150rpx;
	height: 24rpx;
	margin-left: -75rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(240, 216, 158, 0.6);
	opacity: 0;
	animation: ccRipple var(--t-ripple) ease-out var(--d-ripple) both;
	z-index: 2;
}

/* ---------- 承诺文案 ---------- */
.cc-promise {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 620rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
	animation: ccPromiseIn var(--t-promise) cubic-bezier(0.215, 0.61, 0.355, 1) var(--d-promise) both;
	z-index: 9;
}

.cc-p1 {
	font-family: var(--vus-font-serif);
	font-size: 30rpx;
	letter-spacing: 4rpx;
	color: #f2e5cc;
	text-shadow: 0 0 22rpx rgba(243, 229, 204, 0.18);
}

.cc-p2 {
	font-family: var(--vus-font-serif);
	font-size: 24rpx;
	letter-spacing: 5rpx;
	padding-left: 5rpx;
	color: rgba(230, 200, 143, 0.78);
}

.cc-meta {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 44rpx;
	text-align: center;
	font-size: 21rpx;
	letter-spacing: 2rpx;
	color: rgba(233, 220, 198, 0.5);
	animation: ccFade var(--t-meta) ease-out var(--d-meta) both;
	z-index: 9;
}

/* ---------- 关键帧 ---------- */
@keyframes ccMaskIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

@keyframes ccMaskOut {
	from { opacity: 1; }
	to { opacity: 0; }
}

@keyframes ccHaloIn {
	from { opacity: 0; transform: scale(0.94); }
	to { opacity: 1; transform: scale(1); }
}

@keyframes ccFade {
	from { opacity: 0; }
	to { opacity: 1; }
}

@keyframes ccDustFloat {
	0% { opacity: 0; transform: translateY(0) scale(0.6); }
	25% { opacity: 0.7; }
	60% { opacity: 0.35; }
	100% { opacity: 0; transform: translateY(-80rpx) scale(1); }
}

@keyframes ccTitleIn {
	from { opacity: 0; transform: translateY(12rpx); }
	to { opacity: 1; transform: translateY(0); }
}

@keyframes ccFlow {
	from { transform: translateX(-70rpx); opacity: 0; }
	20% { opacity: 0.8; }
	80% { opacity: 0.8; }
	to { transform: translateX(660rpx); opacity: 0; }
}

@keyframes ccEnvelopeIn {
	from { opacity: 0; transform: translateY(16rpx) scale(0.96); }
	to { opacity: 1; transform: translateY(0) scale(1); }
}

/* 手稿浮现：只做透明度，位移交给下落动画（避免双 transform 动画冲突） */
@keyframes ccMsIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

/* 手稿沉入口袋：下沉 196rpx（裁剪框内 16 → -180），
   整张沉到口沿线之下被裁剪——下落过程中沉过口沿的部分即时消失 */
@keyframes ccMsDrop {
	0% { transform: translateY(0) scaleY(1); }
	82% { transform: translateY(196rpx) scaleY(0.97); }
	92% { transform: translateY(190rpx) scaleY(1.01); }
	100% { transform: translateY(196rpx) scaleY(1); }
}

/* 盖子折叠前半段：打开的三角绕根部压平（手稿已在其前面没入口袋） */
@keyframes ccFlapFlatten {
	from { transform: scaleY(1); }
	to { transform: scaleY(0.04); }
}

/* 盖子折叠后半段：从压平状态翻到信封正面，内面朝外，尖朝下盖住口部 */
@keyframes ccFlapClose {
	from { transform: scaleY(0.04); }
	to { transform: scaleY(-1); }
}

@keyframes ccWaxDrop {
	0% { opacity: 0; transform: translateY(-120rpx) scale(0.45); }
	55% { opacity: 1; transform: translateY(0) scale(0.9); }
	75% { transform: translateY(0) scale(1.18, 0.82); }
	90% { transform: translateY(0) scale(0.96, 1.04); }
	100% { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes ccEnvSealPress {
	0% { opacity: 0; transform: rotate(-16deg) scale(1.7); }
	55% { opacity: 1; transform: rotate(-8deg) scale(0.94); }
	78% { transform: rotate(-8deg) scale(1.05); }
	100% { opacity: 1; transform: rotate(-8deg) scale(1); }
}

/* 信封组整体收缩成光粒 */
@keyframes ccShrink {
	0% { transform: scale(1); opacity: 1; }
	55% { transform: scale(0.34); opacity: 1; }
	85% { transform: scale(0.12); opacity: 0.45; }
	100% { transform: scale(0.05); opacity: 0; }
}

@keyframes ccFlash {
	0% { opacity: 0.9; transform: scale(0.3); }
	100% { opacity: 0; transform: scale(2.4); }
}

@keyframes ccOrbEmerge {
	from { opacity: 0; transform: translateY(0) scale(0.1); }
	to { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes ccOrbDrop {
	0% { transform: translateY(0) scale(1); }
	80% { transform: translateY(260rpx) scale(1.24, 0.62); }
	92% { transform: translateY(253rpx) scale(0.94, 1.08); }
	100% { transform: translateY(257rpx) scale(1); }
}

@keyframes ccOrbDrift {
	0% { transform: translate(0, 257rpx) scale(1); opacity: 1; }
	40% { transform: translate(96rpx, 250rpx) scale(0.92); opacity: 1; }
	80% { transform: translate(200rpx, 256rpx) scale(0.78); opacity: 0.95; }
	100% { transform: translate(224rpx, 257rpx) scale(0.5); opacity: 0.3; }
}

@keyframes ccArriveGlow {
	0% { transform: scale(1); box-shadow: 0 0 16rpx rgba(240, 216, 158, 0.6); }
	35% { transform: scale(2.2); box-shadow: 0 0 40rpx rgba(240, 216, 158, 1); }
	70% { transform: scale(1.15); box-shadow: 0 0 22rpx rgba(240, 216, 158, 0.8); }
	100% { transform: scale(1.4); box-shadow: 0 0 30rpx rgba(240, 216, 158, 0.95); }
}

@keyframes ccDestDateIn {
	from { opacity: 0; transform: translateY(10rpx); }
	to { opacity: 1; transform: translateY(0); }
}

@keyframes ccRipple {
	0% { opacity: 0.85; transform: scaleX(0.3); }
	100% { opacity: 0; transform: scaleX(2.2); }
}

@keyframes ccPromiseIn {
	from { opacity: 0; transform: translateY(14rpx); }
	to { opacity: 1; transform: translateY(0); }
}
</style>
