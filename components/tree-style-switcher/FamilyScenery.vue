<template>
	<view class="scenery" :class="theme" aria-hidden="true">
		<ArchiveLandscape v-if="theme === 'classic'" canvas />
		<template v-else-if="theme === 'ink'">
			<view class="sun"></view>
			<view class="hill far"></view>
			<view class="hill near"></view>
			<view class="hill coast"></view>
		</template>
		<template v-else>
			<view v-for="n in 3" :key="n" class="branch" :class="'branch-' + n">
				<view v-for="j in 4" :key="j" class="leaf" :class="'leaf-' + j"></view>
			</view>
		</template>
	</view>
</template>

<script setup>
import ArchiveLandscape from '@/components/ArchiveLandscape.vue'
defineProps({ theme: String })
</script>

<style scoped>
.scenery {
	position: absolute;
	inset: 0;
	overflow: hidden;
	pointer-events: none;
	-webkit-mask-image: radial-gradient(ellipse 63% 62% at center, black 38%, transparent 85%);
	mask-image: radial-gradient(ellipse 63% 62% at center, black 38%, transparent 85%);
}
.sun {
	position: absolute;
	left: 29%;
	top: 26%;
	width: 7%;
	padding-top: 7%;
	border-radius: 50%;
	background: rgba(182, 92, 66, 0.3);
}
.hill {
	position: absolute;
	width: 47%;
	height: 62%;
	border-radius: 25% 80% 0 0;
	background: linear-gradient(165deg, rgba(52, 91, 107, 0.24), transparent 58%);
}
.far { top: 40%; left: 47%; transform: rotate(-18deg); }
.near { top: 46%; left: 7%; transform: rotate(14deg); }
.coast { top: 60%; left: 31%; transform: rotate(-10deg); }
.jade { color: #456c55; }
.rose { color: #99565a; }
.branch {
	position: absolute;
	height: 115%;
	width: 0.55%;
	left: 25%;
	top: 9%;
	background: currentColor;
	transform: rotate(18deg);
	opacity: 0.24;
}
.branch-2 { left: 19%; top: 30%; transform: rotate(-5deg); opacity: 0.16; }
.branch-3 { left: 71%; top: 18%; transform: rotate(-34deg); }
.leaf {
	position: absolute;
	height: 32%;
	width: 320%;
	background: currentColor;
	border-radius: 100% 0;
	transform-origin: bottom;
}
.leaf-1 { transform: rotate(45deg); }
.leaf-2 { top: 10%; transform: rotate(-66deg); }
.leaf-3 { top: 31%; transform: rotate(63deg); }
.leaf-4 { top: 37%; transform: rotate(-42deg); }
.rose .branch { transform: rotate(48deg); width: 0.36%; }
.rose .branch-3 { transform: rotate(-62deg); }
.rose .leaf {
	height: 9%;
	width: 850%;
	border-radius: 50% 50% 0 50%;
	box-shadow: 7px 6px currentColor, -6px 7px currentColor;
}
</style>
