<template>
	<view class="archive-landscape" :class="{ 'on-canvas': canvas, 'is-fill': fill }" aria-hidden="true">
		<image class="ink-scene" :src="source" mode="aspectFill" lazy-load @error="source = vignette" />
	</view>
</template>

<script setup>
import { ref } from 'vue'
import { APP_CONFIG } from '@/config/app'
import vignette from '@/static/icons/ink-vignette.png'

// fill：铺满父容器高度（不再限制 260rpx），用于内容较高的卡片，避免顶部露出空白
defineProps({ canvas: Boolean, fill: Boolean })
const source = ref(APP_CONFIG.archiveLandscapeUrl || vignette)
</script>

<style scoped>
.archive-landscape {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 0;
	height: 100%;
	max-height: 260rpx;
	border-radius: 28rpx;
	overflow: hidden;
	pointer-events: none;
}

.ink-scene {
	width: 100%;
	height: 100%;
	opacity: 0.55;
}

.archive-landscape::after {
	content: '';
	position: absolute;
	inset: 0;
	background: radial-gradient(ellipse 43% 86% at 50% 66%, #fffaf1 14%, rgba(255, 250, 241, 0.72) 50%, transparent 100%);
}

.is-fill {
	max-height: none;
}

.on-canvas {
	max-height: none;
	border-radius: 0;
	-webkit-mask-image: linear-gradient(transparent, #000 22%, #000 76%, transparent);
	mask-image: linear-gradient(transparent, #000 22%, #000 76%, transparent);
}

.on-canvas .ink-scene {
	opacity: 0.45;
}

.on-canvas::after {
	content: none;
}
</style>
