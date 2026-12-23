<template>
	<view class="menu-buttons-group">
		<view v-if="showExpandParent" class="parent-sibling-box">
			<view class="menu-button parent-sibling-button" @click.stop="$emit('toggle-parent-family')">
				<uni-icons type="up" size="19" color="var(--vus-primary)" />
				<text class="menu-button-text">展开父家庭</text>
			</view>
			<view class="inline-sibling-switch vus-box nowrap items-center" @click.stop>
				<text class="inline-sibling-text">显示兄弟姐妹</text>
				<switch class="inline-sibling-comp" color="#8a6d3b" :checked="displaySiblings" @change="$emit('toggle-display-siblings', !!$event.detail.value)"></switch>
			</view>
		</view>
		<button v-if="showCloseParent" class="menu-button" @click.stop="$emit('toggle-parent-family')">
			<uni-icons type="up" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">收缩父家庭</text>
		</button>
		<button v-if="showExpandChild" class="menu-button" @click.stop="$emit('toggle-child-family')">
			<uni-icons type="down" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">展开子家庭</text>
		</button>
		<button v-if="showCloseChild" class="menu-button" @click.stop="$emit('toggle-child-family')">
			<uni-icons type="up" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">收缩子家庭</text>
		</button>
		<button v-if="showSwitchChildFamily" class="menu-button" @click.stop="$emit('switch-child-family')">
			<uni-icons type="loop" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">切换子家庭</text>
		</button>
		<button class="menu-button section-start" @click.stop="$emit('view-userinfo')">
			<uni-icons type="person" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">查看此人信息</text>
		</button>
		<!-- 生涯按钮一直存在可点，权限验证在点击时由父组件请求后端完成 -->
		<button class="menu-button" @click.stop="$emit('view-career')">
			<uni-icons type="calendar" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">查看此人生涯</text>
		</button>
		<button class="menu-button" @click.stop="$emit('open-ai-avatar')">
			<uni-icons type="chatbubble" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">AI分身</text>
		</button>
		<button v-if="canManage" class="menu-button section-start" @click.stop="$emit('open-family-view')">
			<uni-icons type="link" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">修改关系</text>
		</button>
		<button v-if="canManage" class="menu-button" @click.stop="$emit('open-privacy-popup')">
			<uni-icons type="locked" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">族谱隐私设置</text>
		</button>
		<button v-if="showInviteReplaceButton" class="menu-button" @click.stop="$emit('invite-replace-user')">
			<uni-icons type="personadd" size="19" color="var(--vus-primary)" />
			<text class="menu-button-text">邀请新用户替换本用户</text>
		</button>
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
}
.menu-button {
	display: flex;
	align-items: center;
	justify-content: flex-start;
	gap: 18rpx;
	text-align: left;
	width: 100%;
	box-sizing: border-box;
	min-height: 90rpx;
	padding: 16rpx;
	color: var(--vus-text-body);
	font-size: 28rpx;
	line-height: 1.45;
	border-radius: 14rpx;
	background: transparent;
}
.menu-button::after {
	position: static;
	width: 12rpx;
	height: 12rpx;
	flex-shrink: 0;
	border: 0;
	border-top: 2rpx solid #af9574;
	border-right: 2rpx solid #af9574;
	border-radius: 0;
	transform: rotate(45deg);
	content: '';
}
.menu-button-text {
	flex: 1;
}
.section-start {
	margin-top: 14rpx;
	border-top: 1rpx solid var(--vus-hairline);
	border-radius: 0;
}
.inline-sibling-switch {
	padding: 0 6rpx 0 72rpx;
	justify-content: space-between;
	min-height: 68rpx;
}
.inline-sibling-text {
	font-size: 25rpx;
	color: var(--vus-text-secondary);
}
.inline-sibling-comp {
	transform: scale(0.78);
	transform-origin: right center;
}
.menu-button:active {
	background: var(--vus-bg-deep);
}
/* #ifdef H5 */
.menu-button {
	cursor: pointer;
}
@media (hover: hover) {
	.menu-button:hover {
		background: rgba(138, 109, 59, 0.07);
	}
}
/* #endif */
</style>
