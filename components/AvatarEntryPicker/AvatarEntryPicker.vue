<template>
	<view v-if="visible" class="aep-mask" @click="close">
		<view class="aep-sheet" @click.stop>
			<view class="aep-header">
				<text class="aep-title vus-fw-700">选择AI分身</text>
				<view class="aep-close" @click="close"><text>×</text></view>
			</view>
			<view v-if="loading" class="aep-empty vus-text-center">
				<text class="aep-empty-text">正在查找可用的分身...</text>
			</view>
			<view v-else-if="!avatars.length" class="aep-empty vus-text-center">
				<text class="aep-empty-text">{{ emptyText || '对方未开启AI分身' }}</text>
			</view>
			<scroll-view v-else scroll-y class="aep-scroll">
				<view v-for="item in avatars" :key="item.avatar_id" class="aep-item vus-radius-16" @click="select(item)">
					<image class="aep-item-avatar" :src="item.avatar_icon || getUserDisplay(item.target_uid).avatar || defaultAvatar" mode="aspectFill" />
					<view class="aep-item-main">
						<text class="aep-item-name">{{ item.avatar_name || '未命名分身' }}</text>
						<text class="aep-item-target">归属：{{ getUserDisplay(item.target_uid).nickname || '加载中...' }}</text>
					</view>
					<text class="aep-item-arrow">›</text>
				</view>
			</scroll-view>
		</view>
	</view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	entry: { type: String, default: '' },
	targetUid: { type: String, default: '' },
	orgId: { type: String, default: '' },
	emptyText: { type: String, default: '' },
})
const emit = defineEmits(['close', 'select'])

const defaultAvatar = '/static/navigationbar/profile.png'
const loading = ref(false)
const avatars = ref([])
const userInfoMap = ref({})

function getUserDisplay(uid) {
	const info = userInfoMap.value[String(uid || '').trim()] || {}
	return {
		nickname: info.nickname || '',
		avatar: info.avatar_display_url || info.avatar || '',
	}
}

function normalizeItem(item) {
	return {
		avatar_id: String(item.avatar_id || item._id || '').trim(),
		avatar_name: String(item.avatar_name || '').trim(),
		avatar_icon: String(item.avatar_icon || '').trim(),
		target_uid: String(item.target_uid || '').trim(),
	}
}

async function load() {
	if (!props.entry || !props.targetUid) {
		avatars.value = []
		return
	}
	loading.value = true
	avatars.value = []
	try {
		const params = {
			entry: props.entry,
			target_uid: props.targetUid,
		}
		if (String(props.orgId || '').trim()) {
			params.org_id = String(props.orgId || '').trim()
		}
		const resp = await httpRequest('/ai_avatar/visible', params, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data && Array.isArray(resp.data.avatars)) {
			avatars.value = resp.data.avatars.map(normalizeItem)
			await Promise.all([...new Set(avatars.value.map(a => a.target_uid).filter(Boolean))].map(async (uid) => {
				const info = await getUserinfo(uid)
				if (info && info.uid) {
					userInfoMap.value = { ...userInfoMap.value, [uid]: info }
				}
			}))
		} else {
			avatars.value = []
		}
	} catch (e) {
		avatars.value = []
	} finally {
		loading.value = false
	}
}

watch(() => props.visible, (val) => {
	if (val) {
		load()
	} else {
		avatars.value = []
		loading.value = false
	}
})

function select(item) {
	emit('select', item)
	close()
}

function close() {
	emit('close')
}

defineExpose({ load })
</script>

<style scoped>
.aep-mask {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	z-index: 50;
	display: flex;
	align-items: flex-end;
}

.aep-sheet {
	width: 100%;
	background: #faf8f3;
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx 24rpx calc(28rpx + env(safe-area-inset-bottom));
	max-height: 70vh;
	display: flex;
	flex-direction: column;
}

.aep-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 20rpx;
}

.aep-title {
	font-size: 32rpx;
	color: #5d4037;
}

.aep-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.aep-close text {
	font-size: 40rpx;
	color: #9a7d63;
}

.aep-scroll {
	max-height: 56vh;
	padding: 12rpx 0;
}

.aep-empty {
	padding: 80rpx 0;
}

.aep-empty-text {
	font-size: 26rpx;
	color: #9a7d63;
}

.aep-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 18rpx 12rpx;
}

.aep-item:active {
	background: rgba(138, 109, 59, 0.08);
}

.aep-item-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.aep-item-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
	min-width: 0;
}

.aep-item-name {
	font-size: 26rpx;
	color: #5d4037;
	font-weight: 500;
}

.aep-item-target {
	font-size: 22rpx;
	color: #9a7d63;
}

.aep-item-arrow {
	font-size: 32rpx;
	color: #9a7d63;
}

.aep-sheet { background: var(--vus-surface-card); border-radius: var(--qs-round) var(--qs-round) 0 0; }
.aep-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.aep-scroll { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.aep-sheet { max-height: 90vh; overflow-y: auto; }
	.aep-title { font-size: 17px; }
	.aep-scroll { padding: 12px 16px; }
}
</style>
