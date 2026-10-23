<template>
	<scroll-view scroll-y class="time-capsule-page" show-scrollbar="false" enhanced>
		<view class="capsule-hero">
			<text class="capsule-eyebrow vus-fs-10">TIME CAPSULE</text>
			<text class="capsule-title vus-fw-700">把这一刻封存</text>
			<text class="capsule-title vus-fw-700">留给未来打开</text>
			<text class="capsule-desc vus-fs-10">一枚时光胶囊，可以是一段心情、一组照片，或一份想留给家人的未来回应。</text>
		</view>

		<view class="capsule-grid">
			<view class="capsule-entry-card create-theme" @click="goTo('/pages/discover/timeCapsule/create')">
				<view class="capsule-entry-icon">✎</view>
				<view class="capsule-entry-body">
					<text class="capsule-entry-title vus-fs-14 vus-fw-700">新增胶囊</text>
					<text class="capsule-entry-desc vus-fs-10">写下标题和文字，配上图片，选择接收人与解锁日期，把当下交给未来。</text>
				</view>
				<view class="capsule-entry-link vus-fs-10 vus-fw-600">
					<text>开始封存</text>
					<text class="capsule-entry-arrow">›</text>
				</view>
			</view>

			<view class="capsule-entry-card mine-theme" @click="goTo('/pages/discover/timeCapsule/list')">
				<view class="capsule-entry-icon">◷</view>
				<view class="capsule-entry-body">
					<text class="capsule-entry-title vus-fs-14 vus-fw-700">我的胶囊</text>
					<text class="capsule-entry-desc vus-fs-10">查看我发送的胶囊和我收到的胶囊，看看哪些已经解锁，哪些仍在安静等待。</text>
				</view>
				<view class="capsule-entry-link vus-fs-10 vus-fw-600">
					<text>进入查看</text>
					<text class="capsule-entry-arrow">›</text>
				</view>
			</view>
		</view>

		<view class="capsule-card">
			<text class="capsule-section-title vus-fs-13 vus-fw-700">当前规则</text>
			<view class="capsule-note-box">
				<text class="capsule-note-text vus-fs-12">时光胶囊当前支持文字、图片和视频内容。你可以把它们封存；解锁之前，接收人只能看到外层信息，无法查看完整内容。</text>
			</view>
		</view>

		<AiFloatingAssistant />
	</scroll-view>
</template>

<script setup>
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

function goTo(url) {
	uni.navigateTo({ url })
}
</script>

<style scoped>
.time-capsule-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		radial-gradient(circle at left center, rgba(119, 147, 122, 0.12), transparent 28%),
		linear-gradient(180deg, #f8efe4 0%, #f5f4f8 36%, #f7f8fb 100%);
}

.capsule-hero,
.capsule-card {
	box-sizing: border-box;
	background: rgba(255, 255, 255, 0.94);
	border-radius: 30rpx;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.capsule-hero {
	position: relative;
	overflow: hidden;
	padding: 40rpx 30rpx;
	background: linear-gradient(135deg, #fff9f0 0%, #f4e4d6 56%, #ead5c2 100%);
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.capsule-hero::after {
	content: '';
	position: absolute;
	right: -36rpx;
	top: -24rpx;
	width: 180rpx;
	height: 180rpx;
	border-radius: 50%;
	background: rgba(255, 255, 255, 0.18);
	pointer-events: none;
}

.capsule-eyebrow {
	position: relative;
	z-index: 1;
	letter-spacing: 4rpx;
	color: #9d7250;
	margin-bottom: 6rpx;
}

.capsule-title {
	position: relative;
	z-index: 1;
	line-height: 1.3;
	color: #4f3528;
	font-size: 42rpx;
}

.capsule-desc {
	position: relative;
	z-index: 1;
	margin-top: 10rpx;
	line-height: 1.7;
	color: #8a7a70;
}

.capsule-grid {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.capsule-entry-card {
	box-sizing: border-box;
	position: relative;
	overflow: hidden;
	padding: 32rpx 28rpx;
	border-radius: 28rpx;
	color: #fffefb;
	box-shadow: 0 20rpx 40rpx rgba(73, 54, 37, 0.14);
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.capsule-entry-card.create-theme {
	background: linear-gradient(135deg, #885637 0%, #bb7a47 100%);
}

.capsule-entry-card.mine-theme {
	background: linear-gradient(135deg, #667760 0%, #90a57c 100%);
}

.capsule-entry-icon {
	width: 64rpx;
	height: 64rpx;
	line-height: 64rpx;
	text-align: center;
	font-size: 36rpx;
	color: #fffefb;
	background: rgba(255, 255, 255, 0.18);
	border-radius: 50%;
}

.capsule-entry-body {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.capsule-entry-desc {
	line-height: 1.7;
	opacity: 0.94;
}

.capsule-entry-link {
	position: relative;
	z-index: 1;
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.18);
	align-self: flex-start;
}

.capsule-entry-arrow {
	font-size: 28rpx;
	line-height: 1;
}

.capsule-card {
	padding: 28rpx;
	margin-top: 20rpx;
}

.capsule-section-title {
	color: #403028;
	font-size: 30rpx;
}

.capsule-note-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 22rpx;
	background: #fcfaf8;
}

.capsule-note-text {
	line-height: 1.8;
	color: #47362d;
}
</style>
