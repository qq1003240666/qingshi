<template>
	<view class="plaque" :class="[theme, { female: gender === 2, miniature: preview, carved: ready }]">
		<view class="inlay"></view>
		<view class="crest" :class="{ 'with-title': manage }" aria-hidden="true"></view>
		<view class="card-avatar">
			<image class="portrait" :src="avatar" mode="aspectFill" @error="$emit('avatar-error')" />
		</view>
		<image :key="plate" class="plate-art" :src="plate" mode="scaleToFill" @load="ready = true" @error="ready = false" />
		<view class="card-username" :class="{ compact: letters.length > 4 }">
			<text class="column">{{ letters.slice(0, 4).join('') }}</text>
			<text class="column" v-if="letters.length > 4">{{ letters.length > 8 ? letters.slice(4, 7).join('') + '…' : letters.slice(4).join('') }}</text>
		</view>
		<view v-if="relation" class="card-relationship">{{ relation }}</view>
		<view v-if="manage" class="card-title">可管理</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { APP_CONFIG } from '@/config/app'
const props = defineProps({
	theme: { type: String, default: 'wood' },
	gender: Number,
	avatar: String,
	name: String,
	relation: String,
	manage: Boolean,
	preview: Boolean,
})
defineEmits(['avatar-error'])
const letters = computed(() => Array.from(props.name || '未知成员'))
const plate = computed(() => (APP_CONFIG.familyPlaques[props.theme] || APP_CONFIG.familyPlaques.wood)[props.gender === 2 ? 1 : 0])
const ready = ref(false)
watch(plate, () => { ready.value = false })
</script>

<style scoped>
/* 与族谱布局的 90 × 160 逻辑像素一致，缩放统一交给画布。 */
.plaque {
	--edge: #875632;
	--trim: #debf89;
	--badge: #305e59;
	position: absolute;
	top: 0;
	left: 0;
	width: 90px;
	height: 160px;
	box-sizing: border-box;
	border: 2px solid var(--edge);
	border-radius: 14px 14px 7px 7px;
	color: #452815;
	background: repeating-linear-gradient(94deg, transparent 0 4px, rgba(122, 70, 24, 0.06) 5px 6px),
		linear-gradient(110deg, #dbac71, #ffedc3 44%, #ebc68c);
	box-shadow: inset 0 0 0 2px var(--trim), inset 0 -4px 10px #59301520;
	pointer-events: none;
}
.miniature {
	transform-origin: top left;
	transform: scale(0.41);
}
.paper {
	--edge: #b19976;
	--trim: #f1dfbf;
	background: linear-gradient(90deg, #f1e3c9, #fffaf0 16%, #fffdf7 80%, #f4e6cf);
	border-radius: 5px;
}
.classic {
	--edge: #514634;
	--trim: #d3b47a;
	background: radial-gradient(ellipse at 40% 35%, #73745a, #40493e 68%, #393222);
	color: #fff1ca;
	border-radius: 8px 8px 24px 24px;
}
.ink {
	--edge: #27303b;
	--trim: #b9ccd0;
	background: linear-gradient(135deg, #182b37, #435865 33%, #20333e 54%, #13242c);
	color: #f5f5ed;
	border-radius: 24px 24px 10px 10px;
}
.jade {
	--edge: #638476;
	--trim: #e5f2e3;
	background: linear-gradient(120deg, #b6d1be, #ecf6ed 36%, #c3ddce 78%, #92bca6);
	color: #214d40;
	border-radius: 28px 28px 18px 18px;
}
.rose {
	--edge: #926b37;
	--trim: #ebd8a8;
	background: repeating-linear-gradient(90deg, #ead5a3, #f6e6bc 10px, #d8be85 12px);
	border-radius: 6px;
	box-shadow: inset 0 5px #a57b42, inset 0 -5px #a57b42;
}
.female {
	--badge: #984938;
	border-top-left-radius: 44px;
	border-top-right-radius: 44px;
	border-bottom-left-radius: 17px;
	border-bottom-right-radius: 17px;
}
.inlay {
	position: absolute;
	inset: 4px;
	border-radius: inherit;
	border: 1px solid var(--edge);
	opacity: 0.65;
}
.classic .inlay, .ink .inlay { border-color: var(--trim); }
.crest {
	position: absolute;
	top: 8px;
	left: 50%;
	width: 7px;
	height: 7px;
	transform: translateX(-50%) rotate(45deg);
	background: var(--badge);
	box-shadow: 0 0 0 1px #ffedcd, 0 0 0 2px var(--badge);
}
.female .crest {
	width: 5px;
	height: 5px;
	border-radius: 50%;
	background: #ffedcd;
	box-shadow: 4px 0 var(--badge), -4px 0 var(--badge), 0 4px var(--badge), 0 -4px var(--badge);
}
.card-avatar, .card-username, .card-relationship, .card-title {
	position: absolute;
	left: 50%;
	transform: translateX(-50%);
	box-sizing: border-box;
	text-align: center;
}
.card-avatar {
	top: 27px;
	width: 52px;
	height: 52px;
	border: 2px solid #fff6e2;
	border-radius: 50%;
	overflow: hidden;
	box-shadow: 0 0 0 2px var(--badge), 0 3px 6px #35201340;
	background: #fff7e9;
}
.portrait { width: 100%; height: 100%; }
.card-username {
	top: 87px;
	width: 36px;
	height: 58px;
	display: flex;
	flex-direction: row-reverse;
	align-items: center;
	justify-content: center;
	font: 700 14px/17px "Songti SC", SimSun, serif;
	white-space: nowrap;
}
.column {
	writing-mode: vertical-rl;
	text-orientation: upright;
}
.card-username.compact { font-size: 13px; left: 46%; }
.card-relationship {
	left: auto;
	right: 8px;
	transform: none;
	bottom: 13px;
	max-height: 60px;
	min-height: 20px;
	padding: 4px 2px;
	writing-mode: vertical-rl;
	text-orientation: upright;
	line-height: 12px;
	font-size: 10px;
	font-weight: 600;
	color: #fffaf1;
	background: var(--badge);
	border-radius: 4px;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}
.female .card-relationship { border-radius: 10px; }
.card-title {
	top: 7px;
	width: 42px;
	background: var(--badge);
	color: #fffaef;
	border: 1px solid #ffe9bf;
	border-radius: 8px;
	font-size: 10px;
	line-height: 14px;
}
.crest.with-title {
	top: 95px;
	left: 15%;
}
.plate-art {
	position: absolute;
	inset: 0;
	width: 100%;
	height: 100%;
	opacity: 0;
}
.plaque.carved {
	background: transparent;
	border: none;
	box-shadow: none;
}
.carved .plate-art { opacity: 1; }
.carved .inlay, .carved .crest { display: none; }
.carved .card-avatar {
	border: none;
	box-shadow: none;
	top: 53px;
	width: 55px;
	height: 55px;
	transform: translate(-50%, -50%);
}
.carved.ink .card-avatar { top: 50px; }
.carved.female .card-avatar { top: 53px; width: 50px; height: 50px; left: 49%; }
.carved.ink.female { color: #522c26; }
.carved .card-title { width: 36px; font-size: 10px; line-height: 13px; }
.carved.wood.female .card-title { top: 10px; }
.carved .card-username { top: 88px; }
.carved .card-username.compact { left: 45%; }
.carved .card-relationship { right: 13px; bottom: 25px; padding: 3px 1px; max-height: 56px; }
.carved.ink:not(.female) .card-relationship { right: 10px; }
</style>
