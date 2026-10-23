<template>
	<view v-if="visible" class="launch-poster-mask" @tap="closePoster">
		<view class="launch-poster-container" @tap.stop>
			<!-- 跳过按钮 -->
			<view class="poster-skip" @tap="closePoster">
				<text class="poster-skip-text">跳过 {{ currentIndex + 1 }}/{{ posters.length }}</text>
			</view>

			<!-- 海报轮播 -->
			<swiper
				class="poster-swiper"
				:style="{ width: posterWidth + 'px', height: posterHeight + 'px' }"
				:current="currentIndex"
				:circular="false"
				:indicator-dots="false"
				@change="onSwiperChange"
			>
				<swiper-item v-for="(poster, idx) in posters" :key="idx">
					<view class="poster-slide">
						<image
							class="poster-image"
							:src="poster.image_base64"
							mode="aspectFill"
						></image>
					</view>
				</swiper-item>
			</swiper>

			<!-- 开始体验按钮 -->
			<view class="poster-close-btn" @tap="closePoster">
				<text class="poster-close-text">开始体验</text>
			</view>
		</view>
	</view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { httpRequest } from '@/utils/request'
import { logInfo } from '@/utils/logger'

const visible = ref(false)
const posters = ref([])
const currentIndex = ref(0)

// 海报尺寸：占屏幕宽度85%，保持图片原比例（1680x2240 ≈ 3:4）
const posterWidth = computed(() => {
	const sysInfo = uni.getSystemInfoSync()
	return Math.min(sysInfo.windowWidth * 0.85, 360)
})
const posterHeight = computed(() => posterWidth.value * (2240 / 1680))

async function fetchAndShowPosters() {
	try {
		const response = await httpRequest('/get_launch_posters', {}, {
			method: 'POST',
			needAccessToken: false,
			showErrorToast: false,
			showServerErrorMessage: false,
			autoRefreshAccessToken: false,
			timeout: 10000
		})

		if (response?.code !== 200 || !response?.data) return

		const list = Array.isArray(response.data.poster_list) ? response.data.poster_list : []
		if (!list.length) return

		posters.value = list
		currentIndex.value = 0
		visible.value = true
	} catch (e) {
		logInfo('获取启动海报失败', e)
	}
}

function onSwiperChange(e) {
	currentIndex.value = e.detail.current
}

function closePoster() {
	visible.value = false
}

onMounted(() => {
	fetchAndShowPosters()
})
</script>

<style scoped>
.launch-poster-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(0, 0, 0, 0.9);
	z-index: 9999;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-direction: column;
}

.launch-poster-container {
	position: relative;
	display: flex;
	flex-direction: column;
	align-items: center;
}

.poster-swiper {
	border-radius: 16rpx;
	overflow: hidden;
	box-shadow: 0 16rpx 60rpx rgba(0, 0, 0, 0.6);
}

.poster-slide {
	width: 100%;
	height: 100%;
	overflow: hidden;
}

.poster-image {
	width: 100%;
	height: 100%;
	display: block;
	border-radius: 16rpx;
}

.poster-close-btn {
	margin-top: 36rpx;
	width: 320rpx;
	height: 80rpx;
	border-radius: 40rpx;
	background: linear-gradient(135deg, #b98453 0%, #d4a66a 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 8rpx 30rpx rgba(185, 132, 83, 0.4);
}

.poster-close-text {
	font-size: 30rpx;
	font-weight: 600;
	color: #fff;
	letter-spacing: 6rpx;
}

.poster-skip {
	position: absolute;
	top: -56rpx;
	right: 0;
	z-index: 10;
	padding: 10rpx 24rpx;
}

.poster-skip-text {
	font-size: 26rpx;
	color: rgba(255, 255, 255, 0.5);
}
</style>
