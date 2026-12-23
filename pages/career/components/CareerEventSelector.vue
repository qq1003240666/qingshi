<template>
	<view v-if="availableEventTypeOptions.length || activeFilterLabel" class="selector-container">
		<scroll-view class="filter-tag-scroll" scroll-x="true" :show-scrollbar="false">
			<view class="filter-tag-list">
				<view class="filter-tag" :class="{ active: activeFilterLabel === '' }" @click="$emit('select', '')">
					<text class="filter-tag-text">全部</text>
				</view>
				<view
					v-for="option in availableEventTypeOptions"
					:key="option.value"
					class="filter-tag"
					:class="{ active: activeFilterLabel === option.value }"
					:style="getFilterTagStyle(option.value, activeFilterLabel === option.value)"
					@click="$emit('select', option.value)"
				>
					<image class="filter-tag-icon" :src="option.icon" mode="aspectFit"></image>
					<text class="filter-tag-text">{{ option.label }}</text>
				</view>
			</view>
		</scroll-view>
	</view>
</template>

<script setup>
defineProps({
	availableEventTypeOptions: { type: Array, default: () => [] },
	activeFilterLabel: { type: String, default: '' },
	getFilterTagStyle: { type: Function, default: () => ({}) }
})

defineEmits(['select'])
</script>

<style scoped>
.selector-container {
	padding: 20rpx;
	margin-bottom: 22rpx;
	background: var(--vus-surface-card);
	border: 1rpx solid var(--vus-hairline);
	border-radius: 22rpx;
	box-shadow: var(--vus-shadow-base);
}

.filter-tag-scroll {
	white-space: nowrap;
}

.filter-tag-list {
	display: inline-flex;
	align-items: center;
	gap: 12rpx;
	width: max-content;
}

.filter-tag {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 18rpx;
	border-radius: 999rpx;
	background: #f5ecde;
	border: 1rpx solid rgba(138, 109, 59, 0.14);
}

.filter-tag.active {
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	border-color: var(--vus-primary);
	box-shadow: 0 4rpx 12rpx rgba(138, 109, 59, 0.18);
}

.filter-tag.active .filter-tag-text {
	color: #ffffff;
	font-weight: 700;
}

.filter-tag.active .filter-tag-icon {
	filter: brightness(0) invert(1);
}

.filter-tag-icon {
	width: 24rpx;
	height: 24rpx;
}

.filter-tag-text {
	font-size: 22rpx;
	color: #6d4c41;
}
</style>
