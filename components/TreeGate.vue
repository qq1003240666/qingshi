<template>
	<view v-if="visible" class="gate" :class="{ organization, opening }" aria-hidden="true">
		<view v-for="side in ['left','right']" :key="side" class="door" :class="side">
			<view class="panel">
				<view class="lattice"></view>
				<view class="lattice foot"></view>
			</view>
			<view class="rail">
				<view class="boss"><view class="ring"></view></view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
defineProps({ organization: Boolean })
const visible = ref(true)
const opening = ref(false)
let startTimer, endTimer
function close() {
	clearTimeout(startTimer)
	clearTimeout(endTimer)
	visible.value = false
	opening.value = false
}
function open() {
	close()
	visible.value = true
	// 先让小程序渲染合拢的两扇门，再触发过渡。
	startTimer = setTimeout(() => { opening.value = true }, 200)
	endTimer = setTimeout(close, 1280)
}
defineExpose({ open, close })
// 组件晚于页面就绪时也能独立完成开门。
onMounted(() => { if (!endTimer) open() })
onUnmounted(close)
</script>

<style scoped>
.gate {
	--wood: #793f2d;
	--light: #a45e40;
	--shade: #48271f;
	position: fixed;
	top: 0;
	bottom: 0;
	top: var(--window-top, 0px);
	bottom: var(--window-bottom, 0px);
	left: 0;
	right: 0;
	z-index: 10010;
	perspective: 1250px;
	overflow: hidden;
	pointer-events: none;
}
.organization { --wood: #23514b; --light: #47756a; --shade: #142f2b; }
.door {
	position: absolute;
	top: 0;
	bottom: 0;
	width: 50%;
	background-color: var(--wood);
	background: repeating-linear-gradient(91deg, transparent 0 5px, #321a1114 6px 7px),
		linear-gradient(110deg, var(--shade), var(--light) 42%, var(--wood) 74%, var(--shade));
	box-shadow: inset 0 0 0 2px var(--shade), inset 0 0 46px #1c0c0466;
	transform: translateX(0);
	transition: transform 960ms cubic-bezier(.55,.04,.26,1), opacity 270ms 680ms;
}
.left { left: 0; transform-origin: left center; }
.right { right: 0; transform-origin: right center; }
.panel {
	position: absolute;
	top: 5%; bottom: 5%; left: 13%; right: 13%;
	border: 4px double #ce9f66;
	box-shadow: 0 0 0 6px var(--wood), 0 0 0 7px #d0a47188, inset 0 0 20px #1b0b0670;
}
.lattice {
	height: 23%;
	border-bottom: 5px double #c49a63;
	background: repeating-linear-gradient(45deg, transparent 0 15px, #e7bd8155 15px 17px),
		repeating-linear-gradient(-45deg, transparent 0 15px, #e7bd8155 15px 17px), #24100733;
}
.foot { position: absolute; width: 100%; bottom: 0; transform: rotate(180deg); }
.rail {
	position: absolute;
	right: 0;
	top: 44%;
	width: 100%;
	height: 104rpx;
	background: linear-gradient(var(--light), var(--wood) 14%, var(--wood) 85%, var(--shade));
	border-block: 1px solid #b98952;
}
.boss {
	position: absolute;
	top: 50%;
	right: 36rpx;
	transform: translateY(-50%);
	width: 78rpx;
	height: 78rpx;
	border-radius: 50%;
	background: radial-gradient(circle, #ffe4a1 5%, #aa7137 22%, #684424 26%, #ecc479 45%, #96602d 56%, #ebbf71 66%, #674120 70%);
	box-shadow: 0 5px 8px #210c0577;
}
.right .boss { left: 36rpx; }
.ring {
	position: absolute;
	top: 42%;
	left: 6%;
	width: 88%;
	height: 88%;
	box-sizing: border-box;
	border: 9rpx solid #d1a158;
	border-top-color: #ffe1a1;
	border-radius: 50%;
	box-shadow: 0 4px 5px #2c1408aa, inset 0 2px 4px #27140799;
}
.opening .left { transform: translateX(-101%); }
.opening .right { transform: translateX(101%); }
/* #ifdef H5 */
.opening .left { transform: rotateY(-99deg); opacity: 0; }
.opening .right { transform: rotateY(99deg); opacity: 0; }
@media (prefers-reduced-motion: reduce) { .gate { display: none; } }
/* #endif */
</style>
