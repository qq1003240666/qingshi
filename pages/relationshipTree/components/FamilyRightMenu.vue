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
				@invite-replace-user="$emit('invite-replace-user')"
			/>

			<FamilyViewMenu
				v-else-if="menuType === 'showFamily'"
				:current-uid="cardInfo.uid || ''"
				:userinfo="userinfo"
				:family-snapshot-loading="familySnapshotLoading"
				:parent-family-data="parentFamilyData"
				:child-family-data="childFamilyData"
				:get-userinfo="getUserinfo"
				@open-add-menu="(ctx) => $emit('open-add-menu', ctx)"
				@delete-family-member="(ctx) => $emit('delete-family-member', ctx)"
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

			<AddMemberMenu
				v-else-if="menuType === 'add'"
				:current-uid="cardInfo.uid || ''"
				:add-family-context="addFamilyContext"
				:add-user-use-tmp="addUserUseTmp"
				:search-id="searchId"
				:search-results="searchResults"
				:add-tmp-user-data="addTmpUserData"
				@switch-add-user-type="(t) => $emit('switch-add-user-type', t)"
				@perform-search="$emit('perform-search')"
				@update-search-id="(v) => $emit('update-search-id', v)"
				@update-tmp-username="(v) => $emit('update-tmp-username', v)"
				@update-tmp-gender="(v) => $emit('update-tmp-gender', v)"
				@update-tmp-birthday="(v) => $emit('update-tmp-birthday', v)"
				@confirm-formal-user-add="(uid) => $emit('confirm-formal-user-add', uid)"
				@confirm-tmp-user-add="$emit('confirm-tmp-user-add')"
			/>
		</view>
	</view>
</template>

<script setup>
import MenuHeader from './menus/MenuHeader.vue'
import MainMenu from './menus/MainMenu.vue'
import FamilyViewMenu from './menus/FamilyViewMenu.vue'
import AddMemberMenu from './menus/AddMemberMenu.vue'
import PrivacyMenu from './menus/PrivacyMenu.vue'

defineProps({
	visible: { type: Boolean, default: false },
	menuType: { type: String, default: 'menu' },
	cardInfo: { type: Object, default: () => ({}) },
	userinfo: { type: Object, default: () => ({}) },
	displaySiblings: { type: Boolean, default: true },
	familySnapshotLoading: { type: Boolean, default: false },
	parentFamilyData: { type: Object, default: () => ({}) },
	childFamilyData: { type: Array, default: () => [] },
	getUserinfo: { type: Function, default: null },
	addFamilyContext: { type: Object, default: () => ({}) },
	addUserUseTmp: { type: Boolean, default: false },
	searchId: { type: String, default: '' },
	searchResults: { type: Array, default: () => [] },
	addTmpUserData: { type: Object, default: () => ({}) },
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
	'open-add-menu',
	'delete-family-member',
	'switch-add-user-type',
	'perform-search',
	'update-search-id',
	'update-tmp-username',
	'update-tmp-gender',
	'update-tmp-birthday',
	'confirm-formal-user-add',
	'confirm-tmp-user-add',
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
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.98) 0%, rgba(249, 241, 232, 0.98) 100%);
	box-shadow: -18rpx 0 42rpx rgba(39, 25, 17, 0.18);
	animation: menuSlideIn 0.26s ease;
}

@keyframes menuSlideIn {
	from { transform: translateX(100%); }
	to { transform: translateX(0); }
}
</style>
