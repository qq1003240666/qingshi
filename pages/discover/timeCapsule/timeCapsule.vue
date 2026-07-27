<template>
	<scroll-view scroll-y class="time-capsule-page hidden-scroll-view" show-scrollbar="false" enhanced>
		<view class="capsule-hero">
			<view class="capsule-eyebrow">TIME CAPSULE</view>
			<view class="capsule-title">把这一刻封存，留给未来打开</view>
			<view class="capsule-desc">一枚时光胶囊，可以是一段心情、一组照片，或一份想留给家人活自己的未来回应。</view>
		</view>

		<view class="capsule-grid-two">
			<view class="capsule-entry-card create-theme" @click="goTo('/pages/discover/timeCapsule/create')">
				<view class="capsule-entry-title">新增胶囊</view>
				<view class="capsule-entry-desc">写下标题和文字，配上图片，选择接收人与解锁日期，把当下交给未来。</view>
				<view class="capsule-entry-link">
					<text>开始封存</text>
					<text>›</text>
				</view>
			</view>

			<view class="capsule-entry-card mine-theme" @click="goTo('/pages/discover/timeCapsule/mine')">
				<view class="capsule-entry-title">我的胶囊</view>
				<view class="capsule-entry-desc">查看我发送的胶囊和我收到的胶囊，看看哪些已经解锁，哪些仍在安静等待。</view>
				<view class="capsule-entry-link">
					<text>进入查看</text>
					<text>›</text>
				</view>
			</view>
		</view>

		<view class="capsule-card">
			<view class="capsule-section-title">当前规则</view>
			<view class="capsule-note-box">
				时光胶囊当前支持文字、图片和视频内容。你可以把它们封存；解锁之前，接收人只能看到外层信息，无法查看完整内容。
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
	overflow-x: hidden;
}

.hidden-scroll-view {
	scrollbar-width: none;
	-ms-overflow-style: none;
}

.hidden-scroll-view::-webkit-scrollbar,
.hidden-scroll-view ::-webkit-scrollbar {
	display: none;
	width: 0;
	height: 0;
	background: transparent;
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
	padding: 36rpx 30rpx;
	background: linear-gradient(135deg, #fff9f0 0%, #f4e4d6 56%, #ead5c2 100%);
	margin-bottom: 22rpx;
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
	font-size: 22rpx;
	letter-spacing: 4rpx;
	color: #9d7250;
	margin-bottom: 12rpx;
}

.capsule-title {
	position: relative;
	z-index: 1;
	font-size: 42rpx;
	line-height: 1.3;
	font-weight: 700;
	color: #4f3528;
}

.capsule-desc {
	position: relative;
	z-index: 1;
	margin-top: 14rpx;
	font-size: 24rpx;
	line-height: 1.7;
	color: #8a7a70;
}

.capsule-grid-two {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.capsule-entry-title,
.capsule-section-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #403028;
}

.capsule-entry-card {
	box-sizing: border-box;
	position: relative;
	overflow: hidden;
	padding: 32rpx 28rpx;
	border-radius: 28rpx;
	color: #fffefb;
	box-shadow: 0 20rpx 40rpx rgba(73, 54, 37, 0.14);
}

.capsule-entry-card.create-theme {
	background: linear-gradient(135deg, #885637 0%, #bb7a47 100%);
}

.capsule-entry-card.mine-theme {
	background: linear-gradient(135deg, #667760 0%, #90a57c 100%);
}

.capsule-entry-desc {
	position: relative;
	z-index: 1;
	margin-top: 12rpx;
	font-size: 25rpx;
	line-height: 1.7;
	opacity: 0.94;
}

.capsule-entry-link {
	position: relative;
	z-index: 1;
	margin-top: 22rpx;
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.18);
	font-size: 24rpx;
	font-weight: 600;
}

.capsule-card {
	padding: 28rpx;
	margin-top: 20rpx;
}

.capsule-note-box {
	margin-top: 18rpx;
	padding: 22rpx;
	border-radius: 22rpx;
	background: #fcfaf8;
	font-size: 27rpx;
	line-height: 1.8;
	color: #47362d;
}
</style>
