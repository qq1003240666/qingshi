<template>
	<scroll-view scroll-y class="time-capsule-page" show-scrollbar="false" enhanced>
		<view class="capsule-hero">
			<view class="letter" aria-hidden="true"><view class="letter-seal"></view></view>
			<text class="capsule-eyebrow">时光胶囊</text>
			<text class="capsule-title vus-fw-700">寄给未来的信</text>

			<text class="capsule-desc">写给家人，也写给未来的自己。</text>
		</view>

		<view class="capsule-grid">
			<view class="capsule-entry-card create-theme" @click="goTo('/pages/discover/timeCapsule/create')">
				<view class="capsule-entry-icon"><uni-icons type="compose" size="20" color="#fffaf0" /></view>
				<view class="capsule-entry-body">
					<text class="capsule-entry-title vus-fs-14 vus-fw-700">写时光胶囊</text>
					<text class="capsule-entry-desc vus-fs-12">写一段话，附上照片或视频，约定开启日期。</text>
				</view>
				<view class="capsule-entry-link vus-fs-12 vus-fw-600">
					<text>开始写信</text>
					<text class="capsule-entry-arrow">›</text>
				</view>
			</view>

			<view class="capsule-entry-card mine-theme" @click="goTo('/pages/discover/timeCapsule/list')">
				<view class="capsule-entry-icon"><uni-icons type="calendar" size="20" color="#fffaf0" /></view>
				<view class="capsule-entry-body">
					<text class="capsule-entry-title vus-fs-14 vus-fw-700">我的胶囊</text>
					<text class="capsule-entry-desc vus-fs-12">查看寄出和收到的胶囊，看看哪一封已经可以打开。</text>
				</view>
				<view class="capsule-entry-link vus-fs-12 vus-fw-600">
					<text>打开信箱</text>
					<text class="capsule-entry-arrow">›</text>
				</view>
			</view>
		</view>

		<view class="capsule-card">
			<text class="capsule-section-title vus-fs-13 vus-fw-700">开启前，谁能看见内容？</text>
			<view class="capsule-note-box">
				<text class="capsule-note-text vus-fs-12">开启前，收件人只能看到胶囊的基本信息。到了约定日期，才能查看其中的文字、照片和视频。</text>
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
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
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
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f5e1cb);
	margin-bottom: 22rpx;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	border-top: 5rpx double #cbb28f;
}


/* 朱砂时轮星装饰（与 discover.vue 入口 card-capsule 造型呼应 —— 十二芒星，十二时辰封存） */
.letter {
	position: absolute;
	right: 36rpx;
	top: 70rpx;
	width: 178rpx;
	height: 116rpx;
	border: 2rpx solid #c6a376;
	border-radius: 8rpx;
	transform: rotate(9deg);
	background: linear-gradient(32deg, transparent 49%, #d8b78c 50%, transparent 51%),
		linear-gradient(-32deg, transparent 49%, #d8b78c 50%, transparent 51%), #fff6df;
	box-shadow: 0 10rpx 18rpx #7e512422;
}
.letter-seal {
	position: absolute;
	left: 50%;
	top: 50%;
	width: 26%;
	padding-top: 26%;
	border-radius: 50%;
	transform: translate(-50%, -50%);
	background: #a34e36;
	box-shadow: inset 0 0 0 4rpx #9a452e, inset 0 0 0 6rpx #d29264;
}



.capsule-eyebrow {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 23rpx;
	letter-spacing: 2rpx;
	color: var(--vus-accent);
}

.capsule-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	position: relative;
	z-index: 1;
	line-height: 1.3;
	color: var(--vus-primary-dark);
	font-size: 42rpx;
}

.capsule-desc {
	font-size: 25rpx;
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
	background: linear-gradient(135deg, #315b54, #4b7467);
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
	margin-top: 14rpx;
	color: var(--vus-text-secondary);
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
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 16px;
	}

	.capsule-card {
		margin-top: 16px;
	}
}
/* #endif */
.capsule-grid .capsule-entry-card { border-radius:16px; padding:20px; border:1px solid #e9d6bd; box-shadow:var(--vus-shadow-sm); }
.capsule-grid .create-theme {background:linear-gradient(130deg,#80442e,#a65d3f)}
.capsule-grid .mine-theme {background:linear-gradient(130deg,#38534a,#587467)}
.capsule-entry-card .capsule-entry-title {font:700 20px var(--vus-font-serif)}
.capsule-entry-link {align-self:flex-start;margin-top:auto}
.capsule-grid {margin-bottom:16px}
@media(min-width:768px){.capsule-entry-card{min-height:208px}}
</style>
