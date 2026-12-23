<template>
	<view class="right-menu-userinfo">
		<view class="title-avatar">
			<image class="title-avatar-img" :src="avatarUrl" mode="aspectFill"></image>
		</view>
		<view class="title-copy">
			<view class="title-name-row">
				<view class="title-username" :class="{ 'title-username-long': isLongName }">{{ displayName }}</view>
				<view v-if="showBack" class="title-back" @click="$emit('back')">返回</view>
			</view>
			<view class="title-uid-row">
				<view class="title-uid" @click.stop="copyUid">UID {{ uidShort }}</view>
				<view v-if="uid" class="title-uid-copy" @click.stop="copyUid">
					<image class="title-uid-copy-icon" src="/static/base/copy.png" mode="aspectFit"></image>
				</view>
			</view>
		</view>
		<view class="title-close vus-box items-center" aria-label="关闭" @click="$emit('close')">
			<uni-icons type="closeempty" size="20" color="var(--vus-primary-dark)" />
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	uid: { type: String, default: '' },
	userinfo: { type: Object, default: () => ({}) },
	showBack: { type: Boolean, default: false },
})

defineEmits(['back', 'close'])

const avatarUrl = computed(() => props.userinfo.avatar_display_url || props.userinfo.avatar || props.userinfo.avatar_url || '/static/navigationbar/profile.png')
const displayName = computed(() => props.userinfo.username || props.userinfo.nickname || props.uid || '未知成员')
const isLongName = computed(() => displayName.value.length > 6)
const uidShort = computed(() => {
	const safe = String(props.uid || '')
	if (safe.length <= 8) return safe
	return `${safe.slice(0, 4)}...${safe.slice(-4)}`
})

function copyUid() {
	const uid = String(props.uid || '').trim()
	if (!uid) {
		uni.showToast({ title: 'UID 不存在', icon: 'none' })
		return
	}
	uni.setClipboardData({
		data: uid,
		success: () => {
			uni.showToast({ title: 'UID 已复制', icon: 'success' })
		},
		fail: () => {
			uni.showToast({ title: '复制失败', icon: 'none' })
		}
	})
}
</script>

<style scoped>
.right-menu-userinfo {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding-bottom: 18rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.08);
}

.title-avatar {
	width: 88rpx;
	height: 88rpx;
	border: 4rpx solid #fffbf2;
	box-shadow: var(--vus-shadow-sm);
	border-radius: 50%;
	overflow: hidden;
	background: #eadcc9;
	flex-shrink: 0;
}

.title-avatar-img {
	width: 100%;
	height: 100%;
}

.title-copy {
	flex: 1;
	min-width: 0;
}

.title-name-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
}

.title-close {
	width: 60rpx;
	height: 60rpx;
	border-radius: 50%;
	justify-content: center;
	background: rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
	cursor: pointer;
}

.title-username {
	font-family: "Songti SC", SimSun, serif;
	flex: 1;
	min-width: 0;
	font-size: 28rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	line-height: 1.3;
	word-break: break-all;
}

.title-username-long {
	font-size: 22rpx;
}

.title-uid-row {
	margin-top: 6rpx;
	display: flex;
	align-items: center;
	gap: 8rpx;
	flex-wrap: wrap;
}

.title-uid {
	font-size: 22rpx;
	color: var(--vus-primary);
	word-break: break-all;
}

.title-uid-copy {
	width: 36rpx;
	height: 36rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	flex-shrink: 0;
	display: flex;
	align-items: center;
	justify-content: center;
}

.title-uid-copy-icon {
	width: 22rpx;
	height: 22rpx;
}

.title-back {
	font-size: 22rpx;
	font-weight: 600;
	color: var(--vus-accent);
	flex-shrink: 0;
}

/* #ifdef H5 */
/* H5 下 rpx 会被放大，头部信息区统一改回固定像素尺寸（两套菜单共用） */
.right-menu-userinfo {
	gap: 10px;
	padding-bottom: 12px;
	border-bottom-width: 1px;
}

.title-avatar {
	width: 40px;
	height: 40px;
}

.title-name-row {
	gap: 8px;
}

.title-username {
	font-size: 16px;
}

.title-username-long {
	font-size: 14px;
}

.title-uid-row {
	margin-top: 4px;
	gap: 6px;
}

.title-uid {
	font-size: 12px;
}

.title-uid-copy {
	width: 18px;
	height: 18px;
}

.title-uid-copy-icon {
	width: 11px;
	height: 11px;
}

.title-back {
	font-size: 12px;
}
/* #endif */
</style>
