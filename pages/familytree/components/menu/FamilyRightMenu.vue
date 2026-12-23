<template>
	<view v-if="visible" class="tree-right-menu-mask" @click="$emit('close')">
		<view class="tree-right-menu-popup" @click.stop>
			<MenuHeader
				:uid="cardInfo.uid || ''"
				:userinfo="userinfo"
				:show-back="menuType !== 'menu'"
				@back="$emit('back')"
				@close="$emit('close')"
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
	background: rgba(47, 32, 22, 0.4);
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
	width: 76vw;
	max-width: 620rpx;
	height: 100%;
	box-sizing: border-box;
	overflow-y: auto;
	padding: 32rpx 24rpx calc(36rpx + env(safe-area-inset-bottom));
	border-radius: 30rpx 0 0 30rpx;
	background: linear-gradient(160deg, #f3e4ce, var(--vus-bg-card) 28%, #f6eddd);
	box-shadow: -12rpx 0 40rpx rgba(63, 38, 19, 0.14);
	animation: menuSlideIn 0.26s ease;
}

@keyframes menuSlideIn {
	from { transform: translateX(100%); }
	to { transform: translateX(0); }
}

/* #ifdef H5 */
/* H5 端顶部有 44px 原生导航栏，遮罩和侧边栏需从其下方开始，避免被标题栏遮挡 */
.tree-right-menu-mask {
	top: var(--window-top, 44px);
	bottom: var(--window-bottom, 0px);
}
.tree-right-menu-popup {
	width: min(320px, 86vw);
	max-width: none;
}
/* #endif */
</style>
