<template>
	<uni-popup ref="popupRef" type="center" :mask-click="true" @change="handlePopupChange">
		<view class="add-popup">
			<!-- 标题栏 -->
			<view class="popup-header">
				<text class="popup-title">添加{{ addTargetLabel }}</text>
				<text class="popup-close" @click="handleClose">×</text>
			</view>

			<!-- 分段器 -->
			<view class="tab-bar">
				<view
					v-for="tab in tabs"
					:key="tab.key"
					class="tab-item"
					:class="{ active: activeTab === tab.key }"
					@click="switchTab(tab.key)"
				>
					<text>{{ tab.label }}</text>
				</view>
			</view>

			<view class="popup-body">
				<!-- Tab 1: 扫码添加 -->
					<view v-if="activeTab === 'scan'" class="tab-content scan-tab">
						<view class="scene-hint">
							<text class="scene-hint-text">邀请用户微信扫码，在邀请页同意后直接加入组织并建立{{ addTargetLabel }}关系，无需审批。</text>
						</view>
						<view class="qr-card">
							<view class="qr-section">
								<image v-if="qrCodeBase64" class="qr-image" :src="qrCodeBase64" mode="aspectFit" />
								<view v-else class="qr-placeholder" :class="{ 'scan-error': scanErrorMsg }">
									<text class="qr-placeholder-text">{{ qrLoading ? '二维码生成中...' : (scanErrorMsg || '二维码生成失败，请关闭重试') }}</text>
								</view>
							</view>
							<text class="qr-hint" v-if="qrCodeBase64">对方扫码同意后即可加入组织</text>
						</view>
						<view v-if="inviteScene" class="invite-scene-row">
							<text class="invite-scene-label">邀请码</text>
							<text class="invite-scene-value">{{ inviteScene }}</text>
							<view class="copy-btn" @click="copyScene">
								<text>复制</text>
							</view>
						</view>
						<!-- 两种接收方式提示 -->
						<view v-if="qrCodeBase64" class="invite-way-tip">
							<text class="invite-way-tip-text">对方可使用微信扫码进入接收页面；也可打开青史，进入「我的 → 个人中心 → 接收邀请」，输入上方邀请码接收邀请。</text>
						</view>
					</view>

				<!-- Tab 2: 搜索添加 -->
				<view v-else-if="activeTab === 'search'" class="tab-content search-tab">
					<view class="scene-hint">
						<text class="scene-hint-text">通过 UID 或手机号查找已在青史注册的用户，直接发送加入申请，无需重复注册。同意后建立组织关系。</text>
					</view>
					<view class="search-row">
						<input
							class="search-input"
							:value="searchId"
							placeholder="输入 UID 或手机号"
							@input="emit('update-search-id', parseInputValue($event))"
							@confirm="emit('perform-search')"
						/>
						<button class="action-button" @click="emit('perform-search')">搜索</button>
					</view>
					<view class="search-results">
						<view v-for="item in searchResults" :key="item.uid" class="result-item">
							<view class="result-avatar-wrap">
								<image class="result-avatar" :src="item.avatar_display_url || item.avatar || item.avatar_url || '/static/navigationbar/profile.png'" mode="aspectFill" />
							</view>
							<view class="result-copy">
								<text class="result-name">{{ item.nickname || item.username || item.uid }}</text>
								<view class="result-meta">
									<text class="meta-gender" :class="getGenderClass(item.gender)">{{ getGenderText(item.gender) }}</text>
									<text v-if="calcAge(item.birthday)" class="meta-age">{{ calcAge(item.birthday) }}岁</text>
									<text class="meta-uid">{{ formatUidShort(item.uid) }}</text>
								</view>
							</view>
							<button class="action-button" @click="emit('confirm-formal-user-add', item.uid)">添加</button>
						</view>
						<view v-if="searchId && !searchResults.length" class="empty-tips">没有找到匹配的已注册用户</view>
						<view v-else-if="!searchId" class="empty-tips">请输入 UID 或手机号搜索已注册用户</view>
					</view>
				</view>

				<!-- Tab 3: 添加虚拟用户 -->
				<view v-else class="tab-content tmp-tab">
					<view class="scene-hint">
						<text class="scene-hint-text">创建虚拟占位用户，仅在本组织内有效。适合暂不便注册的成员（如未到岗、暂时无法联系的人），可先用虚拟用户占位。同意后建立组织关系。</text>
					</view>
					<view class="form-item">
						<text class="form-label">用户名</text>
						<input
							class="form-input"
							:value="tmpUserData.username || ''"
							placeholder="输入对方用户名"
							@input="emit('update-tmp-username', parseInputValue($event))"
						/>
					</view>
					<view class="form-item">
						<text class="form-label">性别</text>
						<radio-group class="radio-row" @change="handleTmpGenderChange">
							<label class="radio-label">
								<radio :value="1" color="#4299e1" :checked="Number(tmpUserData.gender_index || 1) === 1" /> 男
							</label>
							<label class="radio-label">
								<radio :value="2" color="#ff6b8b" :checked="Number(tmpUserData.gender_index || 1) === 2" /> 女
							</label>
						</radio-group>
					</view>
					<view class="form-item">
						<text class="form-label">出生日期</text>
						<picker
							mode="date"
							:value="tmpUserData.birthday || ''"
							start="1000-01-01"
							end="2249-12-31"
							fields="day"
							@change="emit('update-tmp-birthday', $event.detail.value || '')"
						>
							<view class="form-input birthday-picker">{{ tmpUserData.birthday || '未设置' }}</view>
						</picker>
					</view>
					<button class="action-button confirm-button" @click="emit('confirm-tmp-user-add')">确认添加</button>
				</view>
			</view>
		</view>
	</uni-popup>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { requestGenerateOrgInviteQrcode } from '@/utils/organization/orgtreeApi'

const props = defineProps({
	visible: { type: Boolean, default: false },
	// 添加上下文：{ direction: 'parent' | 'sibling' | 'child', anchorUid, orgId }
	addContext: { type: Object, default: () => ({}) },
	searchId: { type: String, default: '' },
	searchResults: { type: Array, default: () => [] },
	tmpUserData: { type: Object, default: () => ({}) },
})

const emit = defineEmits([
	'update:visible',
	'update-search-id',
	'perform-search',
	'confirm-formal-user-add',
	'update-tmp-username',
	'update-tmp-gender',
	'update-tmp-birthday',
	'confirm-tmp-user-add',
])

const popupRef = ref(null)
const activeTab = ref('search')

const tabs = [
	{ key: 'scan', label: '扫码添加' },
	{ key: 'search', label: '搜索添加' },
	{ key: 'tmp', label: '虚拟用户' },
]

// 添加方向中文标签
const addTargetLabel = computed(() => {
	const direction = String(props.addContext?.direction || '').trim()
	if (direction === 'parent') return '上级'
	if (direction === 'sibling') return '同级'
	if (direction === 'child') return '下级'
	return '成员'
})

function parseInputValue(event) {
	return String(event?.detail?.value ?? event ?? '').trim()
}

// 省略 UID：前 4 位 + ... + 后 4 位
function formatUidShort(uid) {
	const safe = String(uid || '')
	if (safe.length <= 8) return safe
	return `${safe.slice(0, 4)}...${safe.slice(-4)}`
}

function getGenderText(gender) {
	if (gender === 1 || gender === '1' || gender === '男') return '男'
	if (gender === 2 || gender === '2' || gender === '女') return '女'
	return '未知'
}

function getGenderClass(gender) {
	if (gender === 1 || gender === '1' || gender === '男') return 'gender-male'
	if (gender === 2 || gender === '2' || gender === '女') return 'gender-female'
	return 'gender-unknown'
}

function calcAge(birthday) {
	const text = String(birthday || '').trim()
	if (!text) return ''
	const match = text.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/)
	if (!match) return ''
	const birthYear = parseInt(match[1], 10)
	const birthMonth = parseInt(match[2], 10)
	const birthDay = parseInt(match[3], 10)
	const now = new Date()
	let age = now.getFullYear() - birthYear
	const monthDiff = now.getMonth() + 1 - birthMonth
	if (monthDiff < 0 || (monthDiff === 0 && now.getDate() < birthDay)) {
		age -= 1
	}
	return age >= 0 ? String(age) : ''
}

// ===================== 扫码添加：组织邀请二维码 =====================
const qrLoading = ref(false)
const qrCodeBase64 = ref('')
const inviteScene = ref('')
const scanErrorMsg = ref('')

async function generateQrcode() {
	const ctx = props.addContext || {}
	if (!ctx.orgId || !ctx.anchorUid || !ctx.direction) {
		scanErrorMsg.value = '邀请参数不完整，请关闭后重试'
		qrCodeBase64.value = ''
		inviteScene.value = ''
		return
	}
	qrLoading.value = true
	qrCodeBase64.value = ''
	inviteScene.value = ''
	scanErrorMsg.value = ''
	try {
		const res = await requestGenerateOrgInviteQrcode({
			org_id: ctx.orgId,
			anchor_uid: ctx.anchorUid,
			direction: ctx.direction,
		})
		if (res?.code === 200) {
			const data = res.data || {}
			qrCodeBase64.value = data.qr_code_base64 || ''
			inviteScene.value = data.scene || ''
		} else {
			// 二维码位置显示详细原因，不再 toast（长文案 toast 瞬间消失看不到）
			scanErrorMsg.value = String(res?.message || '二维码生成失败，请关闭重试').trim()
		}
	} catch (error) {
		console.warn('[orgtree] generate invite qrcode failed:', error)
		scanErrorMsg.value = '网络异常，二维码生成失败，请关闭后重试'
	} finally {
		qrLoading.value = false
	}
}

function copyScene() {
	if (!inviteScene.value) return
	uni.setClipboardData({
		data: inviteScene.value,
		success: () => uni.showToast({ title: '已复制邀请码', icon: 'none' }),
	})
}

function switchTab(key) {
	activeTab.value = key
	if (key === 'scan' && !qrCodeBase64.value && !qrLoading.value) {
		generateQrcode()
	}
}

function handleTmpGenderChange(event) {
	emit('update-tmp-gender', Number(event.detail.value || 1))
}

function handleClose() {
	emit('update:visible', false)
}

function handlePopupChange(event) {
	if (!event?.show) {
		emit('update:visible', false)
	}
}

watch(
	() => props.visible,
	(next) => {
		if (next) {
			popupRef.value?.open()
			// 默认落在扫码添加（与 familytree 一致），并自动生成邀请二维码
			activeTab.value = 'scan'
			qrCodeBase64.value = ''
			inviteScene.value = ''
			scanErrorMsg.value = ''
			generateQrcode()
			// 每次打开清空上次搜索输入与结果
			emit('update-search-id', '')
		} else {
			popupRef.value?.close()
		}
	}
)
</script>

<style scoped>
.add-popup {
	width: 680rpx;
	height: 80vh;
	max-height: 85vh;
	border-radius: 28rpx;
	background: #fffaf3;
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 28rpx 32rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.12);
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.06), rgba(200, 150, 101, 0.06));
}

.popup-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #3a2a1a;
}

.popup-close {
	font-size: 44rpx;
	color: #8a4b2a;
	width: 56rpx;
	height: 56rpx;
	line-height: 50rpx;
	text-align: center;
}

.tab-bar {
	display: flex;
	padding: 0 24rpx;
	background: #fffaf3;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
}

.tab-item {
	flex: 1;
	text-align: center;
	padding: 24rpx 0;
	font-size: 28rpx;
	color: #8e745d;
	border-bottom: 4rpx solid transparent;
	transition: all 0.2s;
}

.tab-item.active {
	color: #8a4b2a;
	font-weight: 600;
	border-bottom-color: #c89665;
}

.popup-body {
	flex: 1;
	overflow-y: auto;
	padding: 32rpx;
}

.tab-content {
	display: flex;
	flex-direction: column;
	gap: 28rpx;
}

.scene-hint {
	padding: 18rpx 22rpx;
	border-radius: 14rpx;
	background: rgba(255, 241, 224, 0.7);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.scene-hint-text {
	font-size: 22rpx;
	line-height: 1.65;
	color: #6b4a30;
}

/* 扫码 Tab */
.qr-card {
	background: #fff;
	border-radius: 20rpx;
	padding: 40rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 20rpx;
	box-shadow: 0 4rpx 16rpx rgba(138, 75, 42, 0.06);
}

.qr-section {
	width: 360rpx;
	height: 360rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.04);
	border-radius: 16rpx;
}

.qr-image {
	width: 340rpx;
	height: 340rpx;
}

.qr-placeholder {
	text-align: center;
}

.qr-placeholder.scan-error {
	text-align: left;
	padding: 32rpx 28rpx;
	background: rgba(180, 60, 30, 0.05);
	border-radius: 16rpx;
	border: 2rpx dashed rgba(180, 60, 30, 0.3);
	min-height: 240rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.qr-placeholder.scan-error .qr-placeholder-text {
	color: #a0533b;
	font-size: 24rpx;
	line-height: 1.8;
}

.qr-placeholder-text {
	font-size: 26rpx;
	color: #b09c84;
}

.qr-hint {
	font-size: 26rpx;
	color: #8e745d;
	text-align: center;
}

.invite-scene-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border-radius: 12rpx;
	padding: 16rpx 20rpx;
}

.invite-scene-label {
	font-size: 24rpx;
	color: #8e745d;
	flex-shrink: 0;
}

.invite-scene-value {
	font-size: 24rpx;
	color: #3a2a1a;
	flex: 1;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.copy-btn {
	font-size: 24rpx;
	color: #8a4b2a;
	padding: 8rpx 20rpx;
	background: rgba(138, 75, 42, 0.1);
	border-radius: 8rpx;
}

/* 接收方式提示 */
.invite-way-tip {
	background: rgba(138, 75, 42, 0.04);
	border-radius: 12rpx;
	padding: 14rpx 20rpx;
}

.invite-way-tip-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: #8e745d;
}

.search-row {
	display: flex;
	gap: 16rpx;
	align-items: center;
}

.search-input {
	flex: 1;
	height: 72rpx;
	padding: 0 20rpx;
	background: #fff;
	border-radius: 12rpx;
	font-size: 28rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.2);
}

.search-results {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.result-item {
	display: flex;
	align-items: center;
	gap: 20rpx;
	padding: 20rpx;
	background: #fff;
	border-radius: 16rpx;
	box-shadow: 0 2rpx 8rpx rgba(138, 75, 42, 0.04);
}

.result-avatar-wrap {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	overflow: hidden;
	flex-shrink: 0;
}

.result-avatar {
	width: 100%;
	height: 100%;
}

.result-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.result-name {
	font-size: 28rpx;
	font-weight: 600;
	color: #3a2a1a;
}

.result-meta {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
	font-size: 22rpx;
	color: #8e745d;
}

.meta-gender {
	padding: 2rpx 12rpx;
	border-radius: 8rpx;
	font-size: 20rpx;
	line-height: 1.6;
}

.meta-gender.gender-male {
	color: #2d6cdf;
	background: rgba(45, 108, 223, 0.1);
}

.meta-gender.gender-female {
	color: #d24b6b;
	background: rgba(210, 75, 107, 0.1);
}

.meta-gender.gender-unknown {
	color: #8e745d;
	background: rgba(142, 116, 93, 0.1);
}

.meta-age {
	color: #6b5a48;
}

.meta-uid {
	color: #b09c84;
	font-family: monospace;
}

.empty-tips {
	text-align: center;
	font-size: 26rpx;
	color: #b09c84;
	padding: 60rpx 0;
}

.form-item {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.form-label {
	font-size: 26rpx;
	color: #8e745d;
	font-weight: 600;
}

.form-input {
	height: 72rpx;
	padding: 0 20rpx;
	background: #fff;
	border-radius: 12rpx;
	font-size: 28rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.2);
	display: flex;
	align-items: center;
}

.radio-row {
	display: flex;
	gap: 40rpx;
	padding: 8rpx 0;
}

.radio-label {
	font-size: 28rpx;
	color: #3a2a1a;
}

.birthday-picker {
	color: #3a2a1a;
}

.confirm-button {
	margin-top: 16rpx;
}

.action-button {
	background: linear-gradient(135deg, #8a4b2a, #c89665);
	color: #fff;
	font-size: 28rpx;
	border-radius: 12rpx;
	padding: 0 32rpx;
	height: 72rpx;
	line-height: 72rpx;
	border: none;
}

.action-button[disabled] {
	opacity: 0.6;
}
</style>
