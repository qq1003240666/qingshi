<template>
	<view v-if="visible" class="tree-right-menu-mask" @click="$emit('close')">
		<view class="tree-right-menu-popup" @click.stop>
			<MenuHeader
				:uid="cardInfo.uid || ''"
				:userinfo="userinfo"
				:show-back="menuType !== 'menu'"
				@back="$emit('back')"
			/>

			<MainMenu
				v-if="menuType === 'menu'"
				:card-info="cardInfo"
				:userinfo="userinfo"
				:display-siblings="displaySiblings"
				@toggle-parent-family="$emit('toggle-parent-family')"
				@toggle-child-family="$emit('toggle-child-family')"
				@switch-child-family="$emit('switch-child-family')"
				@toggle-display-siblings="(v) => $emit('toggle-display-siblings', v)"
				@view-userinfo="$emit('view-userinfo')"
				@view-career="$emit('view-career')"
				@open-ai-avatar="$emit('open-ai-avatar')"
				@open-family-view="$emit('open-family-view')"
				@open-privacy-menu="$emit('open-privacy-menu')"
				@open-privacy-popup="$emit('open-privacy-popup')"
				@invite-replace-user="$emit('invite-replace-user')"
			/>

			<PrivacyMenu
				v-else-if="menuType === 'privacy'"
				:privacy-setting-loading="privacySettingLoading"
				:selected-career-visible="selectedCareerVisible"
				:selected-can-view-level="selectedCanViewLevel"
				:can-view-level-labels="canViewLevelLabels"
				:career-share-mode="careerShareMode"
				:selected-career-share-title="selectedCareerShareTitle"
				:userinfo="userinfo"
				:card-info="cardInfo"
				@submit-career-visible="(v) => $emit('submit-career-visible', v)"
				@submit-visible-level="(v) => $emit('submit-visible-level', v)"
				@submit-career-share-mode="(v) => $emit('submit-career-share-mode', v)"
				@open-career-share-picker="$emit('open-career-share-picker')"
			/>
		</view>
	</view>
</template>

<script setup>
import MenuHeader from './menus/MenuHeader.vue'
import MainMenu from './menus/MainMenu.vue'
import PrivacyMenu from './menus/PrivacyMenu.vue'

defineProps({
	visible: { type: Boolean, default: false },
	menuType: { type: String, default: 'menu' },
	cardInfo: { type: Object, default: () => ({}) },
	userinfo: { type: Object, default: () => ({}) },
	displaySiblings: { type: Boolean, default: true },
	privacySettingLoading: { type: Boolean, default: false },
	selectedCareerVisible: { type: Boolean, default: true },
	selectedCanViewLevel: { type: Number, default: 5 },
	canViewLevelLabels: { type: Array, default: () => [] },
	careerShareMode: { type: String, default: 'all' },
	selectedCareerShareTitle: { type: String, default: '' },
})

defineEmits([
	'close',
	'back',
	'toggle-parent-family',
	'toggle-child-family',
	'switch-child-family',
	'toggle-display-siblings',
	'view-userinfo',
	'view-career',
	'open-ai-avatar',
	'open-family-view',
	'open-privacy-menu',
	'open-privacy-popup',
	'submit-career-visible',
	'submit-visible-level',
	'submit-career-share-mode',
	'open-career-share-picker',
	'invite-replace-user',
])
</script>

<style scoped>
.tree-right-menu-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(10, 18, 28, 0.26);
	z-index: 50;
	display: flex;
	justify-content: flex-end;
	animation: menuFadeIn 0.22s ease;
}

@keyframes menuFadeIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

.tree-right-menu-popup {
	width: 50vw;
	min-width: 320rpx;
	max-width: 520rpx;
	height: 100vh;
	overflow-y: auto;
	padding: 26rpx 22rpx 34rpx;
	border-left: 2rpx solid rgba(138, 109, 59, 0.18);
	border-top-left-radius: 20rpx;
	border-bottom-left-radius: 20rpx;
	/* 顶部金线 + 右上柔光 + 竖向纸纹 + 米色底 */
	background:
		linear-gradient(90deg, rgba(185, 141, 78, 0) 0%, rgba(185, 141, 78, 0.85) 18%, rgba(223, 192, 138, 0.95) 50%, rgba(185, 141, 78, 0.85) 82%, rgba(185, 141, 78, 0) 100%) top left / 100% 3px no-repeat,
		radial-gradient(120% 60% at 100% 0%, rgba(255, 255, 255, 0.55), rgba(255, 255, 255, 0) 60%),
		repeating-linear-gradient(90deg, rgba(138, 109, 59, 0.035) 0, rgba(138, 109, 59, 0.035) 1px, rgba(138, 109, 59, 0) 1px, rgba(138, 109, 59, 0) 7rpx),
		linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 238, 227, 0.99) 100%);
	box-shadow: -18rpx 0 42rpx rgba(39, 25, 17, 0.18), inset 1px 0 0 rgba(255, 255, 255, 0.55);
	animation: menuSlideIn 0.26s ease;
}

@keyframes menuSlideIn {
	from { transform: translateX(100%); }
	to { transform: translateX(0); }
}

/* #ifdef H5 */
/* H5 端顶部有 44px 原生导航栏，遮罩和侧边栏需从其下方开始，避免被标题栏遮挡 */
.tree-right-menu-mask {
	top: 44px;
}

.tree-right-menu-popup {
	width: min(320px, 86vw);
	min-width: 0;
	max-width: none;
	height: 100%;
	padding: 16px 14px 20px;
	box-shadow: -8px 0 20px rgba(39, 25, 17, 0.18), inset 1px 0 0 rgba(255, 255, 255, 0.55);
}
/* #endif */
</style>
