<template>
	<view v-if="visible" class="tp-mask" @click="close">
		<view class="tp-sheet" @click.stop>
			<view class="tp-header">
				<text class="tp-title vus-fw-600" style="font-size:30rpx">选择为谁创建分身</text>
				<view class="tp-close" @click="close"><text>×</text></view>
			</view>
			<view v-if="loading" class="tp-empty"><text class="vus-fs-12">正在查找可创建分身的用户...</text></view>
			<view v-else-if="!candidates.length" class="tp-empty">
				<text class="tp-empty-text vus-fs-12">暂无可选用户</text>
			</view>
			<scroll-view v-else scroll-y class="tp-scroll">
				<view v-for="item in candidates" :key="item.target_uid" class="tp-item" @click="select(item)">
					<image class="tp-item-avatar" :src="item.avatar || defaultAvatar" mode="aspectFill" />
					<view class="tp-item-main">
						<text class="tp-item-name vus-fs-14 vus-fw-500">{{ item.nickname || '未知' }}</text>
						<text class="tp-item-tag vus-fs-10">{{ targetTypeText(item.target_type) }}</text>
					</view>
					<text class="tp-item-arrow vus-fs-18">›</text>
				</view>
			</scroll-view>
		</view>
	</view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { httpRequest } from '@/utils/request'
import { logInfo } from '@/utils/logger'

const props = defineProps({
	visible: { type: Boolean, default: false },
})
const emit = defineEmits(['close', 'select'])

const defaultAvatar = '/static/navigationbar/profile.png'
const loading = ref(false)
const candidates = ref([])

watch(() => props.visible, async (v) => {
	if (v) await loadCandidates()
}, { immediate: true })

function targetTypeText(t) {
	const m = { self: '本人', virtual: '虚拟用户', managed: '被管理用户' }
	return m[t] || t
}

async function loadCandidates() {
	loading.value = true
	try {
		const resp = await httpRequest('/ai_avatar/target_candidates', {}, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data) {
			candidates.value = resp.data.candidates || []
		}
	} catch (e) {
		logInfo('TargetPicker', 'loadCandidates error', e)
	} finally {
		loading.value = false
	}
}

function close() {
	emit('close')
}

function select(item) {
	emit('select', item)
	emit('close')
}
</script>

<style scoped>
.tp-mask {
	position: fixed;
	top: 0; left: 0; right: 0; bottom: 0;
	background: rgba(0, 0, 0, 0.4);
	z-index: 200;
	display: flex;
	align-items: flex-end;
}

.tp-sheet {
	width: 100%;
	max-height: 70vh;
	background: var(--vus-bg-panel);
	border-radius: 24rpx 24rpx 0 0;
	display: flex;
	flex-direction: column;
}

.tp-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 28rpx 28rpx 20rpx;
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.tp-title {
	color: var(--vus-text-title);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.tp-close {
	width: 56rpx;
	height: 56rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.tp-close text {
	font-size: 40rpx;
	color: #a08c75;
}

.tp-empty {
	padding: 60rpx 28rpx;
	text-align: center;
}

.tp-empty-text {
	color: #a08c75;
}

.tp-scroll {
	flex: 1;
	max-height: 55vh;
	padding: 12rpx 0;
}

.tp-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx 28rpx;
}

.tp-item-avatar {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: #eee;
}

.tp-item-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.tp-item-name {
	color: var(--vus-text-title);
}

.tp-item-tag {
	color: #a08c75;
}

.tp-item-arrow {
	color: #c4ad8e;
}

.tp-sheet { background: var(--vus-surface-card); border-radius: var(--qs-round) var(--qs-round) 0 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.tp-sheet { max-height: 90vh; overflow-y: auto; }
}
</style>
