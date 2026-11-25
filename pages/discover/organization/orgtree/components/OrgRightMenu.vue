<template>
	<view v-if="visible" class="org-right-menu-mask" @click="$emit('close')">
		<view class="org-right-menu-popup" @click.stop>
			<!-- 通用头部：直接复用族谱的头部组件，保持信息结构一致 -->
			<MenuHeader :uid="cardInfo.uid || ''" :userinfo="userinfo" />

			<view class="org-menu-buttons-group">
				<!-- 展开/收缩方向按钮：与族谱一致，根据卡片最近展开方向隐藏另一侧 -->
				<button v-if="showExpandParent" class="org-menu-button" @click.stop="$emit('toggle-parent')">展开父级</button>
				<button v-if="showCloseParent" class="org-menu-button" @click.stop="$emit('toggle-parent')">收缩父级</button>
				<button v-if="showExpandChild" class="org-menu-button" @click.stop="$emit('toggle-child')">展开子级</button>
				<button v-if="showCloseChild" class="org-menu-button" @click.stop="$emit('toggle-child')">收缩子级</button>

				<button class="org-menu-button" @click.stop="$emit('view-userinfo')">查看此人信息</button>
				<!-- 生涯按钮一直存在可点，权限验证在点击时由父组件请求后端完成 -->
				<button class="org-menu-button" @click.stop="$emit('view-career')">查看此人生涯</button>
				<button class="org-menu-button" @click.stop="$emit('open-ai-avatar')">AI分身</button>

				<button v-if="canEditRelation" class="org-menu-button" @click.stop="$emit('edit-relation')">修改关系</button>
				<!-- 组织隐私设置：仅当前选中成员的管理员可见（与族谱 canManage 一致，取 userinfo.manage） -->
				<button v-if="canManagePrivacy" class="org-menu-button" @click.stop="$emit('open-privacy-popup')">组织隐私设置</button>
				<!-- 设置成员标签：仅组织管理员可见，只设置当前这个菜单对应的成员 -->
				<button v-if="canEditRelation" class="org-menu-button" @click.stop="$emit('open-member-tag-manager')">设置成员标签</button>
			</view>
		</view>
	</view>
</template>

<script setup>
	import { computed } from 'vue'
	import MenuHeader from '@/pages/familytree/components/menu/menus/MenuHeader.vue'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		cardInfo: { type: Object, default: () => ({}) },
		userinfo: { type: Object, default: () => ({}) },
		canEditRelation: { type: Boolean, default: false },
	})

	defineEmits([
		'close',
		'toggle-parent',
		'toggle-child',
		'view-userinfo',
		'view-career',
		'open-ai-avatar',
		'edit-relation',
		'open-privacy-popup',
		'open-member-tag-manager',
	])

	// 与族谱 MainMenu 一致的显隐条件：根据卡片最近展开方向隐藏另一个方向的展开/收缩
	const showExpandParent = computed(() => !props.cardInfo?.parentExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'child'))
	const showCloseParent = computed(() => !!props.cardInfo?.parentExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'child'))
	const showExpandChild = computed(() => !props.cardInfo?.childExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'parent'))
	const showCloseChild = computed(() => !!props.cardInfo?.childExpandState && (props.cardInfo?.lastExpandDirection === 'root' || props.cardInfo?.lastExpandDirection === 'parent'))
	// 组织隐私设置仅当前成员的管理员可见可设（对齐族谱 MainMenu 的 canManage）
	const canManagePrivacy = computed(() => Boolean(props.userinfo?.manage))
</script>

<style scoped>
.org-right-menu-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(10, 18, 28, 0.26);
	z-index: 40;
	display: flex;
	justify-content: flex-end;
	animation: menuFadeIn 0.22s ease;
}

@keyframes menuFadeIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

.org-right-menu-popup {
	width: 50vw;
	min-width: 320rpx;
	max-width: 520rpx;
	height: 100vh;
	overflow-y: auto;
	padding: 0 22rpx 34rpx;
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.98) 0%, rgba(249, 241, 232, 0.98) 100%);
	box-shadow: -18rpx 0 42rpx rgba(39, 25, 17, 0.18);
	animation: menuSlideIn 0.26s ease;
}

@keyframes menuSlideIn {
	from { transform: translateX(100%); }
	to { transform: translateX(0); }
}

/* #ifdef H5 */
/* H5 端顶部有 44px 原生导航栏，遮罩和侧边栏需从其下方开始，避免被标题栏遮挡 */
.org-right-menu-mask {
	top: 44px;
}

.org-right-menu-popup {
	height: 100%;
}
/* #endif */

.org-menu-buttons-group {
	margin-top: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.org-menu-button {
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
