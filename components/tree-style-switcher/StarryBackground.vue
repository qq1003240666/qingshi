<template>
	<view class="starry-bg" v-if="visible">
		<!-- 光团：柔和的彩色光晕，缓慢呼吸脉动 -->
		<view
			v-for="orb in STARRY_ORBS"
			:key="'orb-' + orb.id"
			class="starry-orb"
			:style="{
				left: orb.x + '%',
				top: orb.y + '%',
				width: orb.size + 'px',
				height: orb.size + 'px',
				background: `radial-gradient(circle, rgba(${orb.color},0.18) 0%, rgba(${orb.color},0.06) 40%, transparent 70%)`,
				animationDuration: orb.duration + 's',
				animationDelay: orb.delay + 's',
			}"
		/>
		<!-- 星星：中心圆点 + 十字星芒，独立呼吸闪烁 -->
		<view
			v-for="star in STARRY_STARS"
			:key="'star-' + star.id"
			class="starry-star"
			:class="{ 'starry-star-glow': star.glow }"
			:style="{
				left: star.x + '%',
				top: star.y + '%',
				width: star.size + 'px',
				height: star.size + 'px',
				background: `rgb(${star.color})`,
				opacity: star.alpha,
				animationDuration: star.duration + 's',
				animationDelay: star.delay + 's',
			}"
		/>
	</view>
</template>

<script setup>
import { STARRY_STARS, STARRY_ORBS } from './stylePresets'

defineProps({
	visible: { type: Boolean, default: true },
})
</script>

<style scoped>
.starry-bg {
	position: absolute;
	top: 0;
	left: 0;
	width: 100%;
	height: 100%;
	pointer-events: none;
	z-index: 0;
	overflow: visible;
}

/* 光团缓慢脉动 */
.starry-orb {
	position: absolute;
	border-radius: 50%;
	transform: translate(-50%, -50%) scale(1);
	animation-name: orbPulse;
	animation-timing-function: ease-in-out;
	animation-iteration-count: infinite;
	pointer-events: none;
}

@keyframes orbPulse {
	0%, 100% {
		transform: translate(-50%, -50%) scale(1);
		opacity: 0.6;
	}
	50% {
		transform: translate(-50%, -50%) scale(1.25);
		opacity: 1;
	}
}

/* ===== 星星：中心圆点 + 十字星芒 ===== */
.starry-star {
	position: absolute;
	border-radius: 50%;
	transform: translate(-50%, -50%) scale(1);
	animation-name: starTwinkle;
	animation-timing-function: ease-in-out;
	animation-iteration-count: infinite;
	pointer-events: none;
	/* 十字星芒：水平 + 垂直两条光线 */
	box-shadow:
		0 0 3px 1px rgba(255, 255, 255, 0.25);
}

/* 水平星芒 */
.starry-star::before {
	content: '';
	position: absolute;
	top: 50%;
	left: 50%;
	width: 320%;
	height: 16%;
	min-height: 1px;
	background: inherit;
	border-radius: 2px;
	opacity: 0.5;
	transform: translate(-50%, -50%);
	pointer-events: none;
}

/* 垂直星芒 */
.starry-star::after {
	content: '';
	position: absolute;
	top: 50%;
	left: 50%;
	width: 16%;
	min-width: 1px;
	height: 320%;
	background: inherit;
	border-radius: 2px;
	opacity: 0.5;
	transform: translate(-50%, -50%);
	pointer-events: none;
}

/* 大星星（带光晕）：星芒更长更亮 */
.starry-star-glow {
	box-shadow:
		0 0 4px 2px rgba(255, 255, 255, 0.5),
		0 0 12px 5px rgba(255, 255, 255, 0.2),
		0 0 24px 8px rgba(200, 210, 255, 0.1);
}

.starry-star-glow::before {
	width: 450%;
	height: 20%;
	min-height: 1.5px;
	opacity: 0.7;
}

.starry-star-glow::after {
	width: 20%;
	min-width: 1.5px;
	height: 450%;
	opacity: 0.7;
}

/* 呼吸闪烁：中心和星芒一起缩放+增亮 */
@keyframes starTwinkle {
	0%, 100% {
		transform: translate(-50%, -50%) scale(1);
	}
	50% {
		transform: translate(-50%, -50%) scale(1.5);
		opacity: 1;
	}
}
</style>
