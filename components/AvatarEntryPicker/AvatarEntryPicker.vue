<template>
	<view v-if="visible" class="aep-mask" @click="close">
		<view class="aep-sheet" @click.stop>
			<view class="aep-header">
				<text class="aep-title">选择AI分身</text>
				<view class="aep-close" @click="close"><text>×</text></view>
			</view>
			<view v-if="loading" class="aep-empty">正在查找可用的分身...</view>
			<view v-else-if="!avatars.length" class="aep-empty">
				<text class="aep-empty-text">{{ emptyText || '对方未开启AI分身' }}</text>
			</view>
			<scroll-view v-else scroll-y class="aep-scroll">
				<view v-for="item in avatars" :key="item.avatar_id" class="aep-item" @click="select(item)">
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
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: rgba(0, 0, 0, 0.5);
	z-index: 999;
	display: flex;
	align-items: flex-end;
}

.aep-sheet {
	width: 100%;
	background: #FAF6F0;
	border-radius: 24rpx 24rpx 0 0;
	max-height: 70vh;
	display: flex;
	flex-direction: column;
}

.aep-header {
	padding: 24rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.1);
}

.aep-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #402417;
}

.aep-close {
	width: 48rpx;
	height: 48rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.aep-close text {
	font-size: 36rpx;
	color: #a07f57;
}

.aep-scroll {
	max-height: 56vh;
	padding: 12rpx 24rpx;
}

.aep-empty {
	padding: 80rpx 20rpx;
	text-align: center;
}

.aep-empty-text {
	font-size: 24rpx;
	color: #a07f57;
}

.aep-item {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 18rpx 12rpx;
	border-radius: 12rpx;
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
	color: #402417;
	font-weight: 500;
}

.aep-item-target {
	font-size: 22rpx;
	color: #8a6d3b;
}

.aep-item-arrow {
	font-size: 32rpx;
	color: #a07f57;
}
</style>
