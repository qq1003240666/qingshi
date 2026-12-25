<template>
	<view v-if="visible" class="org-dialog-mask" @click="handleClose">
		<view class="org-dialog" @click.stop>
			<view class="org-dialog-head">
				<text class="org-dialog-title vus-fs-14 vus-fw-700">组织详情</text>
				<text class="org-dialog-close" @click="handleClose">×</text>
			</view>

			<scroll-view scroll-y class="org-dialog-body" show-scrollbar="false" enhanced>
				<view v-if="loading" class="org-dialog-status">
					<text class="vus-fs-12">正在加载组织信息...</text>
				</view>
				<view v-else-if="!orgDetail.org_id" class="org-dialog-status">
					<text class="vus-fs-12">组织信息加载失败</text>
				</view>
				<view v-else>
					<!-- 头像行：头像 + 星标收藏 | 名称 + 数据概览 | 编辑入口 -->
					<view class="org-dialog-avatar-row">
						<view class="org-dialog-avatar-wrap">
							<image class="org-dialog-avatar" :src="avatarDisplay" mode="aspectFill"></image>
							<view class="org-fav-star" @click.stop="handleToggleFavorite">
								<uni-icons :type="orgDetail.is_favorite ? 'star-filled' : 'star'" size="20" :color="orgDetail.is_favorite ? '#e8a33d' : 'var(--vus-text-placeholder)'"></uni-icons>
							</view>
						</view>
						<view class="org-dialog-avatar-meta">
							<text class="org-dialog-name vus-fs-13 vus-fw-700">{{ orgDetail.org_name || '未命名组织' }}</text>
							<view class="org-dialog-meta-row">
								<text class="org-small-desc vus-fs-10">成员 {{ orgDetail.member_count || 0 }}</text>
								<text class="org-meta-dot">·</text>
								<text class="org-small-desc vus-fs-10">收藏 {{ orgDetail.favorite_count || 0 }}</text>
							</view>
							<text class="org-small-desc vus-fs-10">成立 {{ formatDateText(orgDetail.establishday) || '--' }}</text>
						</view>
						<view v-if="orgDetail.is_manager" class="org-edit-inline-btn" @click.stop="$emit('edit')">
							<text class="org-edit-inline-text vus-fs-10 vus-fw-600">编辑信息</text>
						</view>
					</view>

					<!-- 组织简介 -->
					<view class="org-dialog-section">
						<view class="org-dialog-section-head">
							<text class="vus-fs-12 vus-fw-600">组织简介</text>
						</view>
						<text class="org-dialog-text vus-fs-12">{{ orgDetail.introduction || '暂无简介' }}</text>
					</view>

					<!-- 组织标签 -->
					<view class="org-dialog-section">
						<view class="org-dialog-section-head">
							<text class="vus-fs-12 vus-fw-600">组织标签</text>
						</view>
						<view v-if="labelList.length" class="org-dialog-label-grid">
							<view v-for="(label, index) in labelList" :key="index" class="org-dialog-chip">
								<text class="vus-fs-10">{{ label }}</text>
							</view>
						</view>
						<text v-else class="org-small-desc vus-fs-10">暂无标签</text>
					</view>

					<!-- 成员角色选项（有配置时展示） -->
					<view v-if="tagOptionList.length" class="org-dialog-section">
						<view class="org-dialog-section-head">
							<text class="vus-fs-12 vus-fw-600">成员角色选项</text>
						</view>
						<view class="org-dialog-label-grid">
							<view v-for="(option, index) in tagOptionList" :key="index" class="org-dialog-chip">
								<text class="vus-fs-10">{{ option }}</text>
							</view>
						</view>
					</view>
				</view>
			</scroll-view>

			<view class="org-dialog-action-row">
				<view v-if="canViewOrgCareer" class="org-dialog-action-btn primary" @click.stop="goToOrgCareer">
					<text class="vus-fs-12 vus-fw-600">查看组织生涯</text>
				</view>
				<view v-if="orgDetail.can_delete" class="org-dialog-action-btn danger" @click.stop="handleDeleteOrg">
					<text class="vus-fs-12 vus-fw-600">删除组织</text>
				</view>
				<text v-if="orgDetail.is_manager && !orgDetail.can_delete" class="org-small-desc vus-fs-10 org-delete-hint">
					组织内还有其他成员或已产生组织生涯事件，暂不可删除
				</text>
			</view>
		</view>
	</view>
</template>

<script setup>
	import { computed, ref, watch } from 'vue'
	import { logInfo } from '@/utils/logger'
	import { formatHistoryDate } from '@/utils/historyDate'
	import { requestGetOrgDetail, requestToggleOrgFavorite, requestDeleteOrg } from '@/pages/discover/organization/services/organizationApi'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		orgId: { type: String, default: '' }
	})
	const emit = defineEmits(['update:visible', 'refresh', 'deleted', 'edit'])

	const defaultAvatar = '/static/navigationbar/profile.png'

	const loading = ref(false)
	const orgDetail = ref({})
	const eventCount = ref(0)

	const avatarDisplay = computed(() => String(orgDetail.value.avatar || '').trim() || defaultAvatar)
	const labelList = computed(() => (Array.isArray(orgDetail.value.label) ? orgDetail.value.label : []).filter(item => String(item || '').trim()))
	const tagOptionList = computed(() => (Array.isArray(orgDetail.value.tag_options) ? orgDetail.value.tag_options : []).filter(item => String(item || '').trim()))
	const canViewOrgCareer = computed(() => !!String(orgDetail.value.org_id || '').trim())

	watch(() => [props.visible, props.orgId], () => {
		if (props.visible && props.orgId) {
			loadOrgDetail()
		}
	})

	function formatDateText(dateValue) {
		return formatHistoryDate(dateValue, '--')
	}

	async function loadOrgDetail() {
		const orgId = String(props.orgId || '').trim()
		if (!orgId) return
		loading.value = true
		try {
			const response = await requestGetOrgDetail({ org_id: orgId })
			if (response?.code === 200) {
				orgDetail.value = response?.data?.org_profile || response?.data || {}
				eventCount.value = Number(response?.data?.event_count || 0)
			} else {
				uni.showToast({ title: response?.message || '加载失败', icon: 'none' })
			}
		} finally {
			loading.value = false
		}
	}

	function handleClose() {
		emit('update:visible', false)
	}

	async function handleToggleFavorite() {
		const orgId = String(orgDetail.value.org_id || '').trim()
		if (!orgId) return
		const previousFavorite = !!orgDetail.value.is_favorite
		orgDetail.value = { ...orgDetail.value, is_favorite: !previousFavorite }
		try {
			const response = await requestToggleOrgFavorite({ org_id: orgId })
			if (response?.code !== 200) {
				orgDetail.value = { ...orgDetail.value, is_favorite: previousFavorite }
				uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
				return
			}
			orgDetail.value = {
				...orgDetail.value,
				is_favorite: !previousFavorite,
				favorite_count: Number(orgDetail.value.favorite_count || 0) + (previousFavorite ? -1 : 1)
			}
			emit('refresh')
		} catch (error) {
			orgDetail.value = { ...orgDetail.value, is_favorite: previousFavorite }
			uni.showToast({ title: '操作失败', icon: 'none' })
		}
	}

	async function handleDeleteOrg() {
		const orgId = String(orgDetail.value.org_id || '').trim()
		if (!orgId) return
		uni.showModal({
			title: '删除组织',
			content: '删除后组织及成员关系将无法恢复，是否继续？',
			confirmColor: '#b8604e',
			success: async (res) => {
				if (!res.confirm) return
				try {
					const response = await requestDeleteOrg({ org_id: orgId })
					if (response?.code === 200) {
						logInfo('OrgInfoDialog', 'deleteOrg success', { org_id: orgId })
						uni.showToast({ title: '已删除', icon: 'success' })
						emit('deleted', orgId)
						handleClose()
					} else {
						uni.showToast({ title: response?.message || '删除失败', icon: 'none' })
					}
				} catch (error) {
					uni.showToast({ title: '删除失败', icon: 'none' })
				}
			}
		})
	}

	function goToOrgCareer() {
		const orgId = String(orgDetail.value.org_id || '').trim()
		if (!orgId) return
		// 组织级隐私：按 career_visibility 预检，无权限时只提示不跳转（旧接口无该字段时交给后端拦截）
		const visibility = String(orgDetail.value.career_visibility || '').trim()
		const isManager = !!orgDetail.value.is_manager
		const isMember = !!orgDetail.value.is_member
		if (visibility === 'manage_only' && !isManager) {
			uni.showToast({ title: '没有权限查看该组织的生涯', icon: 'none' })
			return
		}
		if (visibility === 'members_only' && !isMember && !isManager) {
			uni.showToast({ title: '没有权限查看该组织的生涯', icon: 'none' })
			return
		}
		handleClose()
		uni.navigateTo({
			url: `/pages/career/sub/careerDetail?org_id=${encodeURIComponent(orgId)}&type=organization`
		})
	}
</script>

<style scoped>
.org-dialog-mask {
	position: fixed;
	inset: 0;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 200;
}

.org-dialog {
	width: 640rpx;
	max-height: 80vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, #fbf3ea 100%);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.org-dialog-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 24rpx 28rpx;
	border-bottom: 2rpx solid rgba(208, 184, 156, 0.24);
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.org-dialog-title {
	color: var(--vus-primary-dark);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.org-dialog-close {
	color: var(--vus-text-placeholder);
	font-size: 40rpx;
	line-height: 1;
	padding: 0 8rpx;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.org-dialog-body {
	flex: 1;
	padding: 24rpx 28rpx;
	overflow: auto;
}

.org-dialog-status {
	text-align: center;
	padding: 40rpx 0;
	color: var(--vus-text-secondary);
}

.org-dialog-avatar-row {
	display: flex;
	align-items: center;
	gap: 20rpx;
	padding-bottom: 22rpx;
	border-bottom: 1rpx solid rgba(208, 184, 156, 0.24);
	margin-bottom: 22rpx;
}

.org-dialog-avatar {
	width: 132rpx;
	height: 132rpx;
	border-radius: 22rpx;
	background: #efe4d9;
	border: 2rpx solid var(--vus-border-base);
	flex-shrink: 0;
}

.org-dialog-avatar-meta {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	flex: 1;
	min-width: 0;
}

.org-dialog-name {
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.org-dialog-meta-row {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.org-meta-dot {
	color: var(--vus-text-placeholder);
}

.org-small-desc {
	color: var(--vus-text-secondary);
	line-height: 1.6;
}

.org-dialog-section {
	margin-bottom: 22rpx;
}

.org-dialog-section-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 12rpx;
}

.org-dialog-text {
	line-height: 1.7;
	color: var(--vus-primary-dark);
}

.org-dialog-label-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.org-dialog-chip {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: #f2e3d7;
	color: var(--vus-accent);
}

/* ===== 底部操作区（不随内容滚动） ===== */
.org-dialog-action-row {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
	padding: 18rpx 28rpx;
	border-top: 2rpx solid rgba(208, 184, 156, 0.24);
}

.org-dialog-action-btn {
	flex: 1;
	min-width: 180rpx;
	text-align: center;
	padding: 16rpx 18rpx;
	border-radius: 999rpx;
	background: #f7eee3;
	color: #7a5032;
	border: 2rpx solid var(--vus-border-base);
}

.org-dialog-action-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	border-color: transparent;
}

.org-dialog-action-btn.danger {
	background: #fbede7;
	color: #b8604e;
	border-color: #ecb9a8;
}

.org-delete-hint {
	width: 100%;
	text-align: center;
}

/* ===== 头像行内操作 ===== */
.org-dialog-avatar-wrap {
	position: relative;
	flex-shrink: 0;
}

.org-fav-star {
	position: absolute;
	right: -12rpx;
	top: -12rpx;
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	background: rgba(255, 249, 240, 0.96);
	border: 2rpx solid var(--vus-border-base);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 4rpx 12rpx rgba(63, 47, 31, 0.12);
}

.org-edit-inline-btn {
	flex-shrink: 0;
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	box-shadow: 0 6rpx 16rpx rgba(126, 82, 52, 0.22);
}

.org-edit-inline-text {
	color: var(--vus-bg-card);
}

.org-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.org-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
