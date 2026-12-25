<template>
	<view class="life-header">
		<ArchiveLandscape fill />
		<!-- #ifdef H5 -->
		<view v-if="addVisible" class="header-add-btn" @click.stop="emit('addEvent')">
			<uni-icons type="plusempty" size="18" color="#fff"></uni-icons>
			<text>添加</text>
		</view>
		<!-- #endif -->
		<view v-if="aiAvatarVisible || shareVisible || homepageVisible || followVisible" class="header-more-btn" @click.stop="toggleMoreMenu">
			<uni-icons type="bars" size="24" color="#fff"></uni-icons>
		</view>
		<!-- 遮罩只负责 click-outside 关闭，铺满屏幕，但不承载菜单内容 -->
		<view v-if="moreMenuVisible" class="more-menu-overlay" @click="closeMoreMenu"></view>
		<!-- 菜单弹层相对于 .life-header（position:relative）绝对定位，锚定到右上角按钮下方 -->
		<view v-if="moreMenuVisible" class="more-menu-dropdown" @click.stop>
			<view v-if="followVisible" class="more-menu-item" @click="handleSelect('follow')">
				<uni-icons :type="followed ? 'star-filled' : 'star'" size="20" color="var(--vus-primary)"></uni-icons>
				<text class="more-menu-text">{{ followed ? '已收藏' : '收藏' }}</text>
			</view>
			<view v-if="aiAvatarVisible" class="more-menu-item" @click="handleSelect('aiAvatar')">
				<uni-icons type="chatbubble-filled" size="20" color="var(--vus-primary)"></uni-icons>
				<text class="more-menu-text">AI分身</text>
			</view>
			<view v-if="shareVisible" class="more-menu-item" @click="handleSelect('share')">
				<uni-icons type="paperplane-filled" size="20" color="var(--vus-primary)"></uni-icons>
				<text class="more-menu-text">分享</text>
			</view>
			<view v-if="homepageVisible" class="more-menu-item" @click="handleSelect('homepage')">
				<uni-icons type="home-filled" size="20" color="var(--vus-primary)"></uni-icons>
				<text class="more-menu-text">访问主页</text>
			</view>
		</view>
		<view class="avatar-name-box">
			<image class="avatar-img" :src="character.avatar_url || defaultAvatar" mode="aspectFill" @tap="$emit('previewAvatar')"></image>
			<view class="header-copy">
				<view class="name-row">
					<text class="name">{{ character.username || '未命名档案' }}</text>
					<text class="identity-badge">{{ currentIdentityText }}</text>
				</view>
				<view v-if="character.labels && character.labels.length" class="profile-label-list">
					<view v-for="(item, index) in character.labels" :key="`${item}-${index}`" class="profile-label-chip" :style="getProfileLabelStyle(index)">
						<text class="profile-label-text">{{ item }}</text>
					</view>
				</view>
			</view>
		</view>
		<text class="life-span">{{ lifeSpanText }}</text>
	</view>
</template>

<script setup>
import { ref } from 'vue'
import ArchiveLandscape from '@/components/ArchiveLandscape.vue'

defineProps({
	character: { type: Object, default: () => ({}) },
	currentIdentityText: { type: String, default: '' },
	lifeSpanText: { type: String, default: '' },
	defaultAvatar: { type: String, default: '' },
	aiAvatarVisible: { type: Boolean, default: true },
	addVisible: { type: Boolean, default: true },
	shareVisible: { type: Boolean, default: true },
	homepageVisible: { type: Boolean, default: false },
	// 是否展示「收藏」菜单项（查看他人生涯时可用）
	followVisible: { type: Boolean, default: false },
	followed: { type: Boolean, default: false },
	getProfileLabelStyle: { type: Function, default: () => ({}) }
})

const emit = defineEmits(['addEvent', 'openSharePopup', 'openAiAvatarEntry', 'openHomepagePopup', 'previewAvatar', 'openFollowPopup'])

const moreMenuVisible = ref(false)

function toggleMoreMenu() {
	moreMenuVisible.value = !moreMenuVisible.value
}

function closeMoreMenu() {
	moreMenuVisible.value = false
}

function handleSelect(type) {
	closeMoreMenu()
	if (type === 'share') {
		emit('openSharePopup')
	} else if (type === 'follow') {
		emit('openFollowPopup')
	} else if (type === 'aiAvatar') {
		emit('openAiAvatarEntry')
	} else if (type === 'homepage') {
		emit('openHomepagePopup')
	}
}
</script>

<style scoped>
.life-header {
	padding: 20rpx 24rpx 18rpx;
	margin-bottom: 16rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	text-align: center;
	position: relative;
	/* 浅色暖纸 Hero：靠光影与描边立层次，不跳出整页的暖米色系 */
	background:
		radial-gradient(120% 70% at 50% -6%, #fffefb 0%, rgba(255, 254, 251, 0) 62%),
		linear-gradient(160deg, #fffdf8 0%, #f9f1e4 58%, #f3e8d7 100%);
	border: 1rpx solid rgba(138, 109, 59, 0.16);
	border-radius: 28rpx;
	box-shadow: var(--vus-shadow-sm);
}

/* #ifdef H5 */
.header-add-btn {
	display: none;
}

@media screen and (max-width: 767px) {
	.header-add-btn {
		position: absolute;
		top: 20rpx;
		left: 20rpx;
		display: flex;
		align-items: center;
		gap: 6rpx;
		padding: 0 20rpx;
		height: 64rpx;
		border-radius: 32rpx;
		font-size: 26rpx;
		color: #fff;
		background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	}
}
/* #endif */

.header-more-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	width: 64rpx;
	height: 64rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.18);
	z-index: 2;
}

.more-menu-overlay {
	position: fixed;
	inset: 0;
	z-index: 60;
}

.more-menu-dropdown {
	/* 相对于 .life-header（position:relative）定位，锚定到右上角按钮正下方 */
	position: absolute;
	top: calc(20rpx + 64rpx + 8rpx); /* 按钮 top + 按钮高度 + 8rpx 间距 */
	right: 20rpx; /* 与按钮右边缘对齐 */
	min-width: 220rpx;
	background: var(--vus-bg-card);
	border-radius: 16rpx;
	box-shadow: 0 12rpx 40rpx rgba(93, 64, 55, 0.18);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	overflow: hidden;
	z-index: 61;
}

.more-menu-item {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 22rpx 28rpx;
}

.more-menu-item:active {
	background: rgba(138, 109, 59, 0.08);
}

.more-menu-item + .more-menu-item {
	border-top: 1rpx solid rgba(138, 109, 59, 0.08);
}

.more-menu-text {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
}

.avatar-name-box {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	max-width: 100%;
}

.avatar-img {
	width: 94rpx;
	height: 94rpx;
	border-radius: 50%;
	border: 3rpx solid #fffdf8;
	background: #ede2d2;
	flex-shrink: 0;
	box-shadow: 0 0 0 1rpx rgba(138, 109, 59, 0.22), 0 0 0 7rpx rgba(138, 109, 59, 0.06), 0 10rpx 22rpx rgba(93, 64, 55, 0.16);
}

.header-copy {
	max-width: 100%;
	display: flex;
	flex-direction: column;
	align-items: center;
	min-width: 0;
}

.name-row {
	max-width: 100%;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
	flex-wrap: wrap;
}

.name {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	max-width: 100%;
	font-size: 42rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	letter-spacing: 0.04em;
}

.identity-badge {
	font-size: 22rpx;
	line-height: 1;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 1rpx solid rgba(138, 109, 59, 0.18);
	color: var(--vus-primary-dark);
}

.profile-label-list {
	max-width: 100%;
	display: flex;
	flex-wrap: wrap;
	justify-content: center;
	gap: 10rpx;
	margin-top: 10rpx;
}

.profile-label-chip {
	max-width: 100%;
	overflow-wrap: anywhere;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	box-sizing: border-box;
	box-shadow: 0 4rpx 10rpx rgba(104, 78, 56, 0.06);
}

.profile-label-text {
	font-size: 22rpx;
	font-weight: 600;
	line-height: 1.3;
}

.life-span {
	position: relative;
	display: block;
	margin-top: 8rpx;
	font-size: 24rpx;
	text-align: center;
	color: var(--vus-primary-dark);
	letter-spacing: 0.06em;
}
</style>
