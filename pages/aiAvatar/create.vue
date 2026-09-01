<template>
	<view class="create-page">
		<view class="create-header">
			<text class="create-title">创建 AI 分身</text>
			<text class="create-subtitle">选择为谁创建分身并命名，之后可在详情页逐步完成声音复刻、性格生成和权限设置</text>
		</view>

		<view class="form-section">
			<view class="step-block">
				<text class="step-block-title">为谁创建分身</text>
				<view class="target-picker" @click="showTargetPicker = true">
					<image class="target-picker-avatar" :src="targetUser.avatar || defaultAvatar" mode="aspectFill" />
					<view class="target-picker-main">
						<text class="target-picker-name">{{ targetUser.nickname || '请选择' }}</text>
						<text class="target-picker-tag">{{ targetTypeText(targetUser.target_type) }}</text>
					</view>
					<text class="target-picker-arrow">›</text>
				</view>
			</view>

			<view class="step-block">
				<text class="step-block-title">分身名称</text>
				<input v-model="avatarName" class="form-input" placeholder="给分身取个名字（选填，默认用昵称）" maxlength="20" />
			</view>
		</view>

		<view class="bottom-bar">
			<view class="bottom-btn primary" :class="{ disabled: !canCreate || creating }" @click="handleCreate">
				<text>{{ creating ? '创建中...' : '创建并配置' }}</text>
			</view>
		</view>

		<TargetPicker
			:visible="showTargetPicker"
			@close="showTargetPicker = false"
			@select="onSelectTarget"
		/>
	</view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { httpRequest, getCurrentUid } from '@/utils/request'
import TargetPicker from './components/TargetPicker.vue'

const defaultAvatar = '/static/navigationbar/profile.png'

const targetUser = ref({
	target_uid: '',
	nickname: '',
	avatar: '',
	target_type: 'self',
})
const avatarName = ref('')
const showTargetPicker = ref(false)
const creating = ref(false)

const canCreate = computed(() => !!targetUser.value.target_uid)

function targetTypeText(t) {
	const m = { self: '本人', virtual: '虚拟用户', managed: '被管理用户' }
	return m[t] || t
}

function onSelectTarget(item) {
	targetUser.value = {
		target_uid: String(item.target_uid || item.uid || '').trim(),
		nickname: String(item.nickname || '').trim(),
		avatar: String(item.avatar || '').trim(),
		target_type: String(item.target_type || 'self').trim(),
	}
	showTargetPicker.value = false
}

async function handleCreate() {
	if (!canCreate.value || creating.value) return
	creating.value = true
	try {
		const resp = await httpRequest('/ai_avatar/create', {
			target_uid: targetUser.value.target_uid,
			avatar_name: avatarName.value.trim(),
		}, { showErrorToast: false })
		console.log('[AI分身] create response:', JSON.stringify(resp))
		if (resp.code === 200) {
			// 兼容多种响应结构
			const newAvatarId = (resp.data && resp.data.avatar_id) || resp.avatar_id || (resp.data && resp.data._id) || ''
			console.log('[AI分身] newAvatarId:', newAvatarId)
			if (newAvatarId) {
				uni.showToast({ title: '创建成功', icon: 'success', duration: 1000 })
				setTimeout(() => {
					uni.redirectTo({
						url: `/pages/aiAvatar/detail?avatar_id=${newAvatarId}`,
						fail: (err) => {
							console.error('[AI分身] redirectTo fail:', err)
							uni.navigateTo({
								url: `/pages/aiAvatar/detail?avatar_id=${newAvatarId}`,
								fail: (err2) => {
									console.error('[AI分身] navigateTo fail:', err2)
								}
							})
						}
					})
				}, 1000)
			} else {
				console.error('[AI分身] avatar_id 为空，resp:', resp)
				uni.showToast({ title: '创建成功但未返回ID', icon: 'none' })
			}
		} else {
			uni.showToast({ title: resp.message || '创建失败', icon: 'none' })
		}
	} catch (e) {
		console.error('[AI分身] create error:', e)
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		creating.value = false
	}
}
</script>

<style lang="scss" scoped>
.create-page {
	min-height: 100vh;
	background: #f5f0e8;
	padding: 28rpx 28rpx 160rpx;
	display: flex;
	flex-direction: column;
}

.create-header {
	margin-bottom: 28rpx;
}

.create-title {
	display: block;
	font-size: 40rpx;
	font-weight: 700;
	color: #402417;
	margin-bottom: 12rpx;
}

.create-subtitle {
	display: block;
	font-size: 26rpx;
	color: #8a6d3b;
	line-height: 1.6;
}

.form-section {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.step-block {
	background: rgba(255, 255, 255, 0.9);
	border-radius: 18rpx;
	padding: 24rpx 28rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.step-block-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #402417;
}

.step-block-hint {
	font-size: 22rpx;
	color: #a08c75;
	line-height: 1.5;
}

.target-picker {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 16rpx 0;
}

.target-picker-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: #eee;
}

.target-picker-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.target-picker-name {
	font-size: 28rpx;
	color: #402417;
	font-weight: 500;
}

.target-picker-tag {
	font-size: 22rpx;
	color: #a08c75;
}

.target-picker-arrow {
	font-size: 36rpx;
	color: #c4ad8e;
}

.form-input {
	width: 100%;
	height: 72rpx;
	padding: 0 20rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.2);
	border-radius: 12rpx;
	font-size: 28rpx;
	color: #402417;
	background: rgba(255, 255, 255, 0.6);
	box-sizing: border-box;
}

.bottom-bar {
	position: fixed;
	left: 0;
	right: 0;
	bottom: 0;
	padding: 20rpx 28rpx calc(20rpx + env(safe-area-inset-bottom));
	background: rgba(245, 240, 232, 0.96);
	border-top: 1rpx solid rgba(138, 109, 59, 0.12);
	display: flex;
	gap: 16rpx;
}

.bottom-btn {
	flex: 1;
	height: 80rpx;
	border-radius: 14rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.bottom-btn.primary {
	background: linear-gradient(135deg, #7b5636, #5a3e26);
}

.bottom-btn.primary text {
	color: #fff;
	font-size: 28rpx;
	font-weight: 600;
}

.bottom-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}
</style>
