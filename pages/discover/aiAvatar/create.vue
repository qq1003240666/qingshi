<template>
	<view class="create-page">
		<view class="create-header">
			<text class="create-title vus-fw-700" style="font-size:40rpx">为故事留一个声音</text>
			<text class="create-subtitle vus-fs-13">先选择人物，给分身起一个名字。声音、性格和可见权限可以稍后设置。</text>
		</view>

		<view class="form-section">
			<view class="step-block">
				<text class="step-block-title vus-fs-14 vus-fw-600">01　选择人物</text>
				<view class="target-picker" @click="showTargetPicker = true">
					<image class="target-picker-avatar" :src="targetUser.avatar || defaultAvatar" mode="aspectFill" />
					<view class="target-picker-main">
						<text class="target-picker-name vus-fs-14 vus-fw-500">{{ targetUser.nickname || '请选择' }}</text>
						<text class="target-picker-tag vus-fs-10">{{ targetTypeText(targetUser.target_type) }}</text>
					</view>
					<text class="target-picker-arrow vus-fs-18">›</text>
				</view>
			</view>

			<view class="step-block">
				<text class="step-block-title vus-fs-14 vus-fw-600">02　分身名称 · 选填</text>
				<input v-model="avatarName" class="form-input" placeholder="不填写时使用人物昵称" maxlength="20" />
			</view>
		</view>

		<view class="bottom-bar">
			<view class="bottom-btn primary" :class="{ disabled: !canCreate || creating }" @click="handleCreate">
				<text class="vus-fs-14 vus-fw-600">{{ creating ? '创建中...' : '创建并配置声音' }}</text>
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
import { logInfo } from '@/utils/logger'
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
		logInfo('AIAvatarCreate', 'create response', resp)
		if (resp.code === 200) {
			const newAvatarId = (resp.data && resp.data.avatar_id) || resp.avatar_id || (resp.data && resp.data._id) || ''
			logInfo('AIAvatarCreate', 'newAvatarId', newAvatarId)
			if (newAvatarId) {
				uni.showToast({ title: '创建成功', icon: 'success', duration: 1000 })
				setTimeout(() => {
					uni.redirectTo({
						url: `/pages/discover/aiAvatar/detail?avatar_id=${newAvatarId}`,
						fail: () => {
							uni.navigateTo({
								url: `/pages/discover/aiAvatar/detail?avatar_id=${newAvatarId}`,
							})
						}
					})
				}, 1000)
			} else {
				uni.showToast({ title: '创建成功但未返回ID', icon: 'none' })
			}
		} else {
			uni.showToast({ title: resp.message || '创建失败', icon: 'none' })
		}
	} catch (e) {
		logInfo('AIAvatarCreate', 'create error', e)
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		creating.value = false
	}
}
</script>

<style scoped>
.create-page {
	min-height: 100vh;
	background: var(--vus-bg-panel);
	padding: 28rpx 28rpx 160rpx;
	display: flex;
	flex-direction: column;
}

.create-header {
	border-left: 5rpx solid #9b4733;
	padding-left: 22rpx;
	margin-bottom: 28rpx;
}

.create-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	display: block;
	color: var(--vus-text-title);
	margin-bottom: 12rpx;
}

.create-subtitle {
	display: block;
	color: var(--vus-primary);
	line-height: 1.6;
}

.form-section {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
	border-top: 5rpx double #cbb28f;
}

.step-block {
	background: rgba(255, 255, 255, 0.9);
	border-radius: 24rpx;
	padding: 24rpx 28rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.step-block-title {
	color: var(--vus-text-title);
	font-family: "Songti SC", SimSun, serif;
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
	color: var(--vus-text-title);
	overflow-wrap: anywhere;
}

.target-picker-tag {
	color: #a08c75;
}

.target-picker-arrow {
	color: #c4ad8e;
}

.form-input {
	width: 100%;
	height: 72rpx;
	padding: 0 20rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.2);
	border-radius: 12rpx;
	font-size: 28rpx;
	color: var(--vus-text-title);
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
}

.bottom-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.create-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 120px;
		box-sizing: border-box;
	}

	.create-header,
	.form-section {
		width: 100%;
		max-width: 760px;
		margin-left: auto;
		margin-right: auto;
	}

	.step-block {
		border-radius: 16px;
	}

	.bottom-bar {
		left: 0;
		right: 0;
		max-width: 960px;
		margin: 0 auto;
		padding: 16px 32px calc(16px + env(safe-area-inset-bottom));
		box-sizing: border-box;
		border-radius: 16px 16px 0 0;
	}
}
/* #endif */

.create-page { box-sizing: border-box; }
.form-section { border-top: none; }
.step-block { border: var(--qs-stroke); background: var(--vus-surface-card); box-shadow: var(--vus-shadow-sm); }
.step-block-title { border-left: 3px solid var(--qs-brand); padding-left: 16rpx; }
.target-picker { border: var(--qs-stroke); background: var(--qs-field); border-radius: var(--qs-field-round); }
.target-picker-main { min-width: 0; overflow-wrap: anywhere; }
.bottom-btn.primary { background: var(--qs-action); border-radius: 999rpx; }
@media (orientation: landscape) and (max-height: 540px) {
	.create-page { padding: 16px 24px calc(86px + env(safe-area-inset-bottom)); }
	.create-header { margin-bottom: 12px; }
	.create-title { font-size: 21px !important; }
	.create-subtitle, .step-block-title, .bottom-btn text { font-size: 14px; }
	.form-section { gap: 12px; }
	.step-block { padding: 14px; gap: 8px; }
	.bottom-bar { padding: 8px 20px calc(8px + env(safe-area-inset-bottom)); }
	.bottom-btn { height: 42px; }
}

.form-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.form-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.step-block { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.form-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.form-input { height: 44px; padding: 0 12px; }
	.step-block { border-radius: 14px; padding: 14px; }
}
.create-page { box-sizing:border-box; max-width:720px; margin:auto; padding-bottom:36px; }
.create-header { padding:24px 20px; background:linear-gradient(120deg,#fffaf2,#ecdfcb); border-radius:14px; }
.create-page .bottom-bar { position:static; padding:16px 0; background:none; border:0; }
.create-page .step-block { padding:18px; gap:14px; }
.form-input { min-height:44px; }
@media(min-width:760px){ .bottom-bar { justify-content:flex-end } .bottom-btn { max-width:240px; } }
</style>
