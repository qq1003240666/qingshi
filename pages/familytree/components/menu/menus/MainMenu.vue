<template>
	<view class="menu-buttons-group">
		<view v-if="showExpandParent" class="parent-sibling-box">
			<view class="menu-button parent-sibling-button" @click.stop="$emit('toggle-parent-family')">
				<text class="menu-button-text">展开父家庭</text>
				<view class="inline-sibling-switch" @click.stop>
					<text class="inline-sibling-text">显示兄弟姐妹</text>
					<switch class="inline-sibling-comp" :checked="displaySiblings" @change="$emit('toggle-display-siblings', !!$event.detail.value)"></switch>
				</view>
			</view>
		</view>
		<button v-if="showCloseParent" class="menu-button" @click.stop="$emit('toggle-parent-family')">收缩父家庭</button>
		<button v-if="showExpandChild" class="menu-button" @click.stop="$emit('toggle-child-family')">展开子家庭</button>
		<button v-if="showCloseChild" class="menu-button" @click.stop="$emit('toggle-child-family')">收缩子家庭</button>
		<button v-if="showSwitchChildFamily" class="menu-button" @click.stop="$emit('switch-child-family')">切换子家庭</button>
		<button class="menu-button" @click.stop="$emit('view-userinfo')">查看此人信息</button>
		<!-- 生涯按钮一直存在可点，权限验证在点击时由父组件请求后端完成 -->
		<button class="menu-button" @click.stop="$emit('view-career')">查看此人生涯</button>
		<button class="menu-button" @click.stop="$emit('open-ai-avatar')">AI分身</button>
		<button v-if="canManage" class="menu-button" @click.stop="$emit('open-family-view')">修改关系</button>
		<button v-if="canManage" class="menu-button" @click.stop="$emit('open-privacy-popup')">族谱隐私设置</button>
		<button v-if="showInviteReplaceButton" class="menu-button" @click.stop="$emit('invite-replace-user')">邀请新用户替换本用户</button>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	cardInfo: { type: Object, default: () => ({}) },
	userinfo: { type: Object, default: () => ({}) },
	displaySiblings: { type: Boolean, default: true },
})

defineEmits([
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
	'invite-replace-user',
])

const showExpandParent = computed(() => !props.cardInfo?.parentExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'child'))
const showCloseParent = computed(() => !!props.cardInfo?.parentExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'child'))
const showExpandChild = computed(() => !props.cardInfo?.childExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'parent'))
const showCloseChild = computed(() => !!props.cardInfo?.childExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'parent'))
const showSwitchChildFamily = computed(() => showCloseChild.value && Number(props.cardInfo?.ChildFamilyCount || 0) > 1)
const canManage = computed(() => Boolean(props.userinfo?.manage))
const showInviteReplaceButton = computed(() => {
	const safeUid = String(props.cardInfo?.uid || '').trim()
	return Boolean(props.userinfo?.manage) && safeUid.startsWith('2')
})
</script>

<style scoped>
.menu-buttons-group {
	margin-top: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.parent-sibling-box {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.parent-sibling-button {
	position: relative;
	justify-content: center;
	overflow: hidden;
}

.menu-button-text {
	position: absolute;
	left: 0;
	right: 0;
	font-size: 24rpx;
	font-weight: 600;
	color: inherit;
	line-height: 1;
	text-align: center;
	pointer-events: none;
}

.inline-sibling-switch {
	position: absolute;
	right: 5px;
	top: 5px;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 3px;
	flex-shrink: 0;
	width: 118rpx;
	height: auto;
	overflow: hidden;
	margin: auto;
}

.inline-sibling-text {
	font-size: 15rpx;
	line-height: 1;
	color: var(--vus-primary);
	display: block;
	text-align: center;
	margin: 0;
}

.inline-sibling-comp {
	transform: scale(0.5);
	transform-origin: center top;
	margin: 0;
	margin-top: -4rpx;
}

.menu-button {
	width: 100%;
	padding: 0 18rpx;
	height: 82rpx;
	line-height: 82rpx;
	border-radius: 18rpx;
	background: linear-gradient(180deg, rgba(255, 248, 236, 0.98) 0%, rgba(243, 227, 203, 0.98) 100%);
	border: 2rpx solid rgba(150, 108, 54, 0.3);
	color: #6b3f1d;
	font-size: 24rpx;
	font-weight: 600;
	box-shadow: 0 4rpx 10rpx rgba(120, 80, 36, 0.09), inset 0 1px 0 rgba(255, 255, 255, 0.7);
	display: flex;
	align-items: center;
	justify-content: center;
}

/* #ifdef H5 */
/* H5 下 rpx 会被放大，按钮统一改回固定像素尺寸 */
.menu-buttons-group {
	margin-top: 12px;
	gap: 10px;
}

.parent-sibling-box {
	gap: 10px;
}

.menu-button {
	height: 48px;
	line-height: 48px;
	padding: 0 16px;
	border-radius: 12px;
	font-size: 15px;
	border-width: 1px;
	transition: background 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.menu-button:hover {
	background: linear-gradient(180deg, #fffdf8 0%, #f7e9d2 100%);
	box-shadow: 0 4px 12px rgba(80, 52, 26, 0.1);
}

.menu-button:active {
	transform: scale(0.985);
}

.menu-button-text {
	font-size: 15px;
}

.inline-sibling-switch {
	width: 88px;
	top: 3px;
	right: 4px;
	gap: 2px;
}

.inline-sibling-text {
	font-size: 10px;
}

.inline-sibling-comp {
	margin-top: -2px;
}
/* #endif */
</style>
