<template>
	<view v-if="visible" class="share-popup-overlay" @click="$emit('close')">
		<view class="share-popup-dialog" @click.stop>
			<view class="share-popup-header">
				<text class="share-popup-title">选择生涯分享</text>
				<view class="share-popup-close" @click="$emit('close')">x</view>
			</view>
			<view class="share-popup-tabs">
				<view class="share-popup-tab" :class="{ active: tab === 0 }" @click="$emit('update:tab', 0)">已有分享</view>
				<view class="share-popup-tab" :class="{ active: tab === 1 }" @click="$emit('update:tab', 1)">新建分享</view>
			</view>

			<!-- 已有分享列表 -->
			<view v-if="tab === 0" class="share-list-container">
				<view v-if="loading" class="share-list-status">加载中...</view>
				<view v-else-if="!shareList.length" class="share-list-status">暂无分享</view>
				<view v-else class="share-list">
					<view v-for="item in shareList" :key="item.share_id" class="share-card">
						<view class="share-card-info">
							<text class="share-card-title">{{ item.title || '未命名分享' }}</text>
							<text class="share-card-meta">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
						</view>
						<view class="share-card-actions">
							<view class="share-card-btn view" @click="$emit('preview', item)">查看</view>
							<view class="share-card-btn select" @click="$emit('select', item)">选择</view>
							<view class="share-card-btn edit" @click="$emit('edit', item.share_id)">修改</view>
						</view>
					</view>
				</view>
			</view>

			<!-- 新建分享入口 -->
			<view v-if="tab === 1" class="share-create-entry">
				<text class="share-create-desc">创建一个分享链接，他人可通过二维码查看你筛选的生涯事件</text>
				<view class="share-create-btn" @click="$emit('create')">新建生涯分享</view>
			</view>
		</view>
	</view>
</template>

<script setup>
defineProps({
	visible: { type: Boolean, default: false },
	tab: { type: Number, default: 0 },
	loading: { type: Boolean, default: false },
	shareList: { type: Array, default: () => [] },
})

defineEmits(['close', 'update:tab', 'preview', 'select', 'edit', 'create'])
</script>

<style scoped>
.share-popup-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 70;
}

.share-popup-dialog {
	width: 100%;
	max-height: 70vh;
	background: var(--qs-panel);
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx;
	display: flex;
	flex-direction: column;
}

.share-popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 20rpx;
}

.share-popup-title {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.share-popup-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 40rpx;
	color: var(--vus-text-secondary);
}

.share-popup-tabs {
	display: flex;
	margin-bottom: 20rpx;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
	padding: 6rpx;
}

.share-popup-tab {
	flex: 1;
	text-align: center;
	padding: 14rpx;
	font-size: 24rpx;
	color: var(--vus-text-muted);
	border-radius: 999rpx;
}

.share-popup-tab.active {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: #fff;
	font-weight: 600;
}

.share-list-container {
	flex: 1;
	overflow-y: auto;
	min-height: 200rpx;
}

.share-list-status {
	text-align: center;
	padding: 60rpx 0;
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}

.share-list {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.share-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 20rpx;
	background: var(--vus-bg-page);
	border-radius: 16rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	gap: 16rpx;
}

.share-card-info {
	flex: 1;
	min-width: 0;
}

.share-card-title {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
	display: block;
}

.share-card-meta {
	font-size: 22rpx;
	color: var(--vus-text-secondary);
	margin-top: 6rpx;
	display: block;
}

.share-card-actions {
	flex-shrink: 0;
	display: flex;
	gap: 8rpx;
	flex-wrap: wrap;
	justify-content: flex-end;
}

.share-card-btn {
	padding: 10rpx 20rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.15);
	background: rgba(255, 253, 249, 0.9);
	color: var(--vus-primary);
}

.share-card-btn.view,
.share-card-btn.edit {
	border-color: rgba(138, 109, 59, 0.2);
}

.share-card-btn.select {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	border-color: transparent;
	color: var(--vus-bg-card);
}

.share-create-entry {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 22rpx;
	padding: 30rpx 10rpx 20rpx;
}

.share-create-desc {
	font-size: 24rpx;
	line-height: 1.8;
	color: var(--vus-primary);
	text-align: center;
}

.share-create-btn {
	padding: 20rpx 36rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	font-size: 24rpx;
	font-weight: 600;
	color: #fff;
}

.share-popup-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.share-popup-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
@media (orientation: landscape) and (max-height: 540px) {
	.share-popup-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.share-popup-title { font-size: 17px; }
}
</style>
