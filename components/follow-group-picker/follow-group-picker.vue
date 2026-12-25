<template>
	<view v-if="visible" class="follow-picker-mask" @click="close">
		<view class="follow-picker-card" @click.stop>
			<view class="follow-picker-header">
				<text class="follow-picker-title">{{ isFollowed ? '管理收藏' : '收藏' }}</text>
				<view class="follow-picker-close" @click="close">
					<text class="follow-picker-close-icon">×</text>
				</view>
			</view>
			<text v-if="targetName" class="follow-picker-subtitle">{{ targetName }}</text>

			<view class="follow-picker-section">
				<text class="follow-picker-label">分组</text>
				<scroll-view scroll-x show-scrollbar="false" class="follow-group-scroll">
					<view class="follow-group-scroll-inner">
						<view
							v-for="group in groupList"
							:key="group.group_id"
							class="follow-group-chip"
							:class="{ active: selectedGroupId === group.group_id }"
							@click="selectedGroupId = group.group_id"
						>
							<text>{{ group.name }}</text>
						</view>
					</view>
				</scroll-view>
			</view>

			<view class="follow-picker-section">
				<view class="follow-picker-label-row">
					<text class="follow-picker-label">备注</text>
					<text class="follow-picker-optional">可空，最多 20 字</text>
				</view>
				<view class="follow-remark-box">
					<input
						v-model="remark"
						class="follow-remark-input"
						type="text"
						maxlength="20"
						placeholder="给 TA 加个备注，方便以后查找"
					/>
					<text class="follow-remark-count">{{ remark.length }}/20</text>
				</view>
			</view>

			<view class="follow-picker-actions">
				<view v-if="isFollowed" class="follow-btn danger" @click="handleCancelFollow">取消关注</view>
				<view class="follow-btn primary" :class="{ disabled: submitting }" @click="handleConfirm">
					{{ submitting ? '处理中...' : (isFollowed ? '保存修改' : '确认收藏') }}
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import {
	DEFAULT_FOLLOW_GROUP_ID,
	addFollow,
	getFollowGroups,
	getFollowItem,
	loadFollowCache,
	removeFollow,
	updateFollow,
} from '@/utils/followCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	targetUid: { type: String, default: '' },
	targetName: { type: String, default: '' }
})

const emit = defineEmits(['update:visible', 'updated'])

const selectedGroupId = ref(DEFAULT_FOLLOW_GROUP_ID)
const remark = ref('')
const submitting = ref(false)

const groupList = computed(() => {
	const groups = getFollowGroups()
	if (groups.length) {
		return groups
	}
	return [{ group_id: DEFAULT_FOLLOW_GROUP_ID, name: '默认分组', is_default: true, sort: 0 }]
})

const currentItem = computed(() => getFollowItem(props.targetUid))
const isFollowed = computed(() => Boolean(currentItem.value))

watch(() => props.visible, async visible => {
	if (!visible) {
		return
	}
	submitting.value = false
	await loadFollowCache()
	const item = getFollowItem(props.targetUid)
	if (item) {
		selectedGroupId.value = item.group_id || DEFAULT_FOLLOW_GROUP_ID
		remark.value = item.remark || ''
		return
	}
	const defaultGroup = getFollowGroups().find(group => group.is_default) || groupList.value[0]
	selectedGroupId.value = defaultGroup?.group_id || DEFAULT_FOLLOW_GROUP_ID
	remark.value = ''
}, { immediate: true })

function close() {
	emit('update:visible', false)
}

async function handleConfirm() {
	if (submitting.value) {
		return
	}
	const safeTargetUid = String(props.targetUid || '').trim()
	if (!safeTargetUid) {
		uni.showToast({ title: '用户信息异常', icon: 'none' })
		return
	}
	submitting.value = true
	try {
		const result = isFollowed.value
			? await updateFollow(safeTargetUid, selectedGroupId.value, remark.value)
			: await addFollow(safeTargetUid, selectedGroupId.value, remark.value)
		if (!result.success) {
			return
		}
		emit('updated', { targetUid: safeTargetUid, followed: true })
		close()
	} finally {
		submitting.value = false
	}
}

function handleCancelFollow() {
	if (submitting.value) {
		return
	}
	const safeTargetUid = String(props.targetUid || '').trim()
	if (!safeTargetUid) {
		return
	}
	uni.showModal({
		title: '取消关注',
		content: '确定取消关注这个用户吗？',
		confirmColor: '#b7442e',
		success: async modalResult => {
			if (!modalResult.confirm) {
				return
			}
			submitting.value = true
			try {
				const result = await removeFollow(safeTargetUid)
				if (!result.success) {
					return
				}
				emit('updated', { targetUid: safeTargetUid, followed: false })
				close()
			} finally {
				submitting.value = false
			}
		}
	})
}
</script>

<style scoped>
.follow-picker-mask {
	position: fixed;
	inset: 0;
	z-index: 1200;
	display: flex;
	align-items: flex-end;
	justify-content: center;
	background: rgba(39, 24, 16, 0.42);
}

.follow-picker-card {
	width: 100%;
	max-height: 72vh;
	box-sizing: border-box;
	padding: 32rpx 32rpx calc(32rpx + env(safe-area-inset-bottom));
	border-radius: 32rpx 32rpx 0 0;
	background: linear-gradient(180deg, #fffaf4 0%, #ffffff 100%);
	border-top: 2rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 -16rpx 48rpx rgba(103, 65, 35, 0.16);
	display: flex;
	flex-direction: column;
	gap: 28rpx;
}

.follow-picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.follow-picker-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #3e2317;
}

.follow-picker-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.06);
	border-radius: 50%;
}
.follow-picker-close-icon {
	font-size: 36rpx;
	line-height: 1;
	color: #7d6a58;
}

.follow-picker-subtitle {
	font-size: 25rpx;
	color: #7d6a58;
	margin-top: -12rpx;
}

.follow-picker-section {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.follow-picker-label-row {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
}

.follow-picker-label {
	font-size: 26rpx;
	font-weight: 600;
	color: #4b2f1d;
}

.follow-picker-optional {
	font-size: 22rpx;
	color: #a2937f;
}

.follow-group-scroll {
	width: 100%;
	white-space: nowrap;
}
.follow-group-scroll-inner {
	display: inline-flex;
	gap: 14rpx;
	padding: 2rpx 0;
}
.follow-group-chip {
	flex-shrink: 0;
	padding: 12rpx 26rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
}
.follow-group-chip text {
	font-size: 25rpx;
	color: #6f5647;
}
.follow-group-chip.active {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	border-color: transparent;
}
.follow-group-chip.active text {
	color: #fffaf3;
	font-weight: 600;
}

.follow-remark-box {
	display: flex;
	align-items: center;
	height: 84rpx;
	padding: 0 22rpx;
	border-radius: 18rpx;
	background: #fdf6ec;
	border: 2rpx solid rgba(138, 109, 59, 0.14);
}
.follow-remark-input {
	flex: 1;
	height: 84rpx;
	font-size: 27rpx;
	color: #3e2317;
}
.follow-remark-count {
	flex-shrink: 0;
	margin-left: 12rpx;
	font-size: 22rpx;
	color: #a2937f;
}

.follow-picker-actions {
	display: flex;
	gap: 18rpx;
	margin-top: 4rpx;
}
.follow-btn {
	flex: 1;
	height: 88rpx;
	line-height: 88rpx;
	text-align: center;
	border-radius: 999rpx;
	font-size: 30rpx;
	font-weight: 600;
}
.follow-btn.primary {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
	color: #fffaf3;
	box-shadow: 0 10rpx 24rpx rgba(111, 86, 71, 0.18);
}
.follow-btn.primary.disabled {
	opacity: 0.6;
}
.follow-btn.danger {
	background: rgba(183, 68, 46, 0.08);
	border: 2rpx solid rgba(183, 68, 46, 0.24);
	color: #b7442e;
}
.follow-btn:active {
	opacity: 0.88;
}

/* #ifdef H5 */
/* H5 宽屏优化：收藏面板改为居中窄版抽屉，内部尺寸改用 px，避免 rpx 被放大 */
@media screen and (min-width: 768px) {
	.follow-picker-card {
		width: 520px;
		max-width: calc(100vw - 80px);
		max-height: 76vh;
		margin: 0 auto;
		padding: 24px 24px 24px;
		border-radius: 20px 20px 0 0;
		gap: 16px;
		box-shadow: 0 -12px 40px rgba(95, 46, 24, 0.16);
	}

	.follow-picker-title {
		font-size: 20px;
	}

	.follow-picker-close {
		width: 34px;
		height: 34px;
	}

	.follow-picker-close-icon {
		font-size: 22px;
	}

	.follow-picker-subtitle {
		font-size: 13px;
		margin-top: -6px;
	}

	.follow-picker-section {
		gap: 8px;
	}

	.follow-picker-label {
		font-size: 14px;
	}

	.follow-picker-optional {
		font-size: 11px;
	}

	.follow-group-scroll-inner {
		gap: 8px;
	}

	.follow-group-chip {
		padding: 6px 14px;
	}

	.follow-group-chip text {
		font-size: 12px;
	}

	.follow-remark-box {
		height: 40px;
		padding: 0 12px;
		border-radius: 9px;
	}

	.follow-remark-input {
		height: 40px;
		font-size: 13px;
	}

	.follow-remark-count {
		font-size: 11px;
	}

	.follow-picker-actions {
		gap: 10px;
	}

	.follow-btn {
		height: 44px;
		line-height: 44px;
		font-size: 14px;
	}
}
/* #endif */

.follow-picker-card { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.follow-remark-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.follow-remark-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
@media (orientation: landscape) and (max-height: 540px) {
	.follow-picker-card { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.follow-remark-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.follow-remark-input { height: 44px; padding: 0 12px; }
}
</style>
