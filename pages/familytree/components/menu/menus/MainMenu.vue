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
	background: rgba(138, 75, 42, 0.07);
	color: #724929;
	font-size: 24rpx;
	font-weight: 600;
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
}
</style>
