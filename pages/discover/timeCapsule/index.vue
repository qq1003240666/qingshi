<template>
	<h5-back-btn />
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
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f5f4f8 36%, #f7f8fb 100%);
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
	background: linear-gradient(135deg, #fdf6f3 0%, #f7e3dc 48%, #efd0c4 100%);
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	animation: hero-fade-in 0.5s ease-out;
}

@keyframes hero-fade-in {
	from { opacity: 0; transform: translateY(12rpx); }
	to   { opacity: 1; transform: translateY(0); }
}

/* 朱砂时轮星装饰（与 discover.vue 入口 card-capsule 造型呼应 —— 十二芒星，十二时辰封存） */
.capsule-hero::after {
	content: '';
	position: absolute;
	right: -20rpx;
	top: -16rpx;
	width: 180rpx;
	height: 180rpx;
	background-color: rgba(176, 87, 74, 0.28);
	clip-path: polygon(50% 0%, 45.6% 33.6%, 25% 6.7%, 38% 38%, 6.7% 25%, 33.6% 45.6%, 0% 50%, 33.6% 54.4%, 6.7% 75%, 38% 62%, 25% 93.3%, 45.6% 66.4%, 50% 100%, 54.4% 66.4%, 75% 93.3%, 62% 62%, 93.3% 75%, 66.4% 54.4%, 100% 50%, 66.4% 45.6%, 93.3% 25%, 62% 38%, 75% 6.7%, 54.4% 33.6%);
	animation: star-spin 30s linear infinite;
}

@keyframes star-spin {
	from { transform: rotate(0deg); }
	to   { transform: rotate(360deg); }
}

.capsule-eyebrow {
	position: relative;
	z-index: 1;
	letter-spacing: 4rpx;
	color: var(--vus-primary);
	margin-bottom: 6rpx;
}

.capsule-title {
	position: relative;
	z-index: 1;
	line-height: 1.3;
	color: var(--vus-primary-dark);
	font-size: 42rpx;
}

.capsule-desc {
	position: relative;
	z-index: 1;
	margin-top: 10rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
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
	border-radius: 30rpx;
	color: #fffefb;
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.14);
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.capsule-entry-card.create-theme {
	background: linear-gradient(135deg, #8a3f32 0%, #b0574a 100%);
}

.capsule-entry-card.mine-theme {
	background: linear-gradient(135deg, #b87a68 0%, #d4a08c 100%);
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
	border-radius: 30rpx;
	background: rgba(255, 255, 255, 0.94);
	box-shadow: 0 16rpx 38rpx rgba(63, 47, 31, 0.07);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.capsule-note-text {
	line-height: 1.8;
	color: #47362d;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.time-capsule-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 40px;
		box-sizing: border-box;
	}

	.capsule-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.capsule-card {
		margin-top: 16px;
	}
}
/* #endif */
</style>
