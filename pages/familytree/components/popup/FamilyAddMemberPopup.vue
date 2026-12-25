<template>
	<uni-popup ref="popupRef" type="center" :mask-click="true" @change="handlePopupChange">
		<view class="add-popup">
			<!-- 标题栏 -->
			<FamilyDialogHeader :title="'添加' + addTargetLabel" @close="handleClose" />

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
							<text class="scene-hint-text">邀请尚未注册青史的家人，通过微信扫码完成注册并加入你的家庭。同意后建立家庭关系。</text>
						</view>
						<view class="qr-code-grid">
							<view class="qr-card">
								<text class="qr-title">微信小程序码</text>
							<view class="qr-section">
								<image v-if="qrCodeBase64" class="qr-image" :src="qrCodeBase64" mode="aspectFit" />
								<view v-else class="qr-placeholder" :class="{ 'scan-error': scanErrorMsg }">
									<text class="qr-placeholder-text">{{ qrLoading ? '二维码生成中...' : (scanErrorMsg || '二维码生成失败，请关闭重试') }}</text>
								</view>
							</view>
							<text class="qr-hint" v-if="qrCodeBase64">微信扫码注册并加入家庭</text>
						</view>
						<view class="qr-card">
								<text class="qr-title">H5 网页二维码</text>
								<view class="qr-section">
									<image v-if="h5QrCodeBase64" class="qr-image" :src="h5QrCodeBase64" mode="aspectFit" />
									<view v-else class="qr-placeholder">
										<text class="qr-placeholder-text">{{ qrLoading ? '二维码生成中...' : 'H5 二维码暂不可用' }}</text>
									</view>
								</view>
								<text class="qr-hint" v-if="h5QrCodeBase64">扫码打开 H5 邀请页面</text>
							</view>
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
						<text class="scene-hint-text">通过 UID 或手机号查找已在青史注册的用户，直接发送加入申请，无需重复注册。同意后建立家庭关系。</text>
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
						<text class="scene-hint-text">创建虚拟占位用户，仅在本族谱内有效。适合暂不便注册的成员（如老人、小孩、已故亲人或暂时无法联系的人），可先用虚拟用户占位，后续可由真实用户扫码替换继承。同意后建立家庭关系。</text>
					</view>
					<view class="form-item">
						<text class="form-label">用户名</text>
						<input
							class="form-input"
							:value="addTmpUserData.username || ''"
							placeholder="输入对方用户名"
							@input="emit('update-tmp-username', parseInputValue($event))"
						/>
					</view>
					<view class="form-item">
						<text class="form-label">性别</text>
						<radio-group class="radio-row" @change="handleTmpGenderChange">
							<label class="radio-label">
								<radio :value="1" color="#477467" :checked="resolvedTmpGenderIndex === 1" :disabled="genderSelectLocked && resolvedTmpGenderIndex !== 1" /> 男
							</label>
							<label class="radio-label">
								<radio :value="2" color="#9b4733" :checked="resolvedTmpGenderIndex === 2" :disabled="genderSelectLocked && resolvedTmpGenderIndex !== 2" /> 女
							</label>
						</radio-group>
					</view>
					<view class="form-item">
						<text class="form-label">出生日期</text>
						<HistoryDatePicker
							:model-value="addTmpUserData.birthday || ''"
							:allow-b-c="true"
							title="选择出生日期"
							@change="emit('update-tmp-birthday', $event)"
						>
							<view class="form-input birthday-picker">{{ addTmpUserData.birthday ? formatHistoryDate(addTmpUserData.birthday) : '未设置' }}</view>
						</HistoryDatePicker>
					</view>
					<button class="action-button confirm-button" @click="emit('confirm-tmp-user-add')">确认添加</button>
				</view>
			</view>
		</view>
	</uni-popup>
</template>

<script setup>
import FamilyDialogHeader from './FamilyDialogHeader.vue'
import { ref, computed, watch } from 'vue'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import { calculateHistoryAge, formatHistoryDate, parseHistoryDate } from '@/utils/historyDate'
import { requestGenerateFamilyInviteQrcode } from '@/pages/familytree/adapters/familyTreeApi'

const props = defineProps({
	visible: { type: Boolean, default: false },
	addFamilyContext: { type: Object, default: () => ({}) },
	searchId: { type: String, default: '' },
	searchResults: { type: Array, default: () => [] },
	addTmpUserData: { type: Object, default: () => ({}) },
	clientPlatform: { type: String, default: 'mp-weixin' },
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
const activeTab = ref('scan')
const qrCodeBase64 = ref('')
const h5QrCodeBase64 = ref('')
const h5ShareUrl = ref('')
const qrLoading = ref(false)
const inviteScene = ref('')
const scanErrorMsg = ref('')

const tabs = [
	{ key: 'scan', label: '扫码添加' },
	{ key: 'search', label: '搜索添加' },
	{ key: 'tmp', label: '虚拟用户' },
]

// 添加目标角色的中文标签（结合家庭类型与角色）
const addTargetLabel = computed(() => {
	const familyType = String(props.addFamilyContext?.familyType || '').trim()
	const rel = String(props.addFamilyContext?.relationship || '').trim()
	if (familyType === 'parent') {
		if (rel === 'man') return '父亲'
		if (rel === 'woman') return '母亲'
		if (rel === 'child') return '兄弟姐妹'
	}
	if (familyType === 'child') {
		if (rel === 'man') return '丈夫'
		if (rel === 'woman') return '妻子'
		if (rel === 'child') return '子女'
	}
	return '家庭成员'
})

// 性别锁定（某些角色性别固定，如父亲=男、母亲=女）
const fixedGenderIndex = computed(() => {
	const relationship = String(props.addFamilyContext?.relationship || '').trim()
	if (relationship === 'man') return 1
	if (relationship === 'woman') return 2
	return 0
})
const genderSelectLocked = computed(() => fixedGenderIndex.value === 1 || fixedGenderIndex.value === 2)
const resolvedTmpGenderIndex = computed(() => {
	if (genderSelectLocked.value) return fixedGenderIndex.value
	return Number(props.addTmpUserData?.gender_index || 1)
})

function parseInputValue(event) {
	return String(event?.detail?.value ?? event ?? '').trim()
}

// 省略 UID：前 4 位 + ... + 后 4 位，过长时中间省略
function formatUidShort(uid) {
	const safe = String(uid || '')
	if (safe.length <= 8) return safe
	return `${safe.slice(0, 4)}...${safe.slice(-4)}`
}

// 性别文本（兼容 int / string / 中文）
function getGenderText(gender) {
	if (gender === 1 || gender === '1' || gender === '男') return '男'
	if (gender === 2 || gender === '2' || gender === '女') return '女'
	return '未知'
}

// 性别样式类（男蓝女粉）
function getGenderClass(gender) {
	if (gender === 1 || gender === '1' || gender === '男') return 'gender-male'
	if (gender === 2 || gender === '2' || gender === '女') return 'gender-female'
	return 'gender-unknown'
}

function calcAge(birthday) {
	const text = String(birthday || '').trim()
	if (!parseHistoryDate(text)) return ''
	return String(calculateHistoryAge(text))
}

function switchTab(key) {
	activeTab.value = key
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

async function generateQrcode() {
	const ctx = props.addFamilyContext || {}
	if (!ctx.familyId || !ctx.familyType || !ctx.relationship) {
		scanErrorMsg.value = '邀请参数不完整，请关闭后重试'
		return
	}
	qrLoading.value = true
	qrCodeBase64.value = ''
	h5QrCodeBase64.value = ''
	h5ShareUrl.value = ''
	scanErrorMsg.value = ''
	inviteScene.value = ''
	try {
		const res = await requestGenerateFamilyInviteQrcode({
			anchor_uid: String(ctx.uid || '').trim(),
			family_id: ctx.familyId,
			family_type: ctx.familyType,
			relationship: ctx.relationship,
			client_platform: props.clientPlatform,
		})
		if (res?.code === 200 || res?.success) {
			const data = res.data || res
			qrCodeBase64.value = data.qr_code_base64 || ''
			h5QrCodeBase64.value = data.h5_qrcode_base64 || ''
			h5ShareUrl.value = data.h5_share_url || ''
			inviteScene.value = data.scene || ''
		} else {
			// 二维码位置显示详细原因，不再 toast（权限不足等长文案 toast 瞬间消失看不到）
			scanErrorMsg.value = String(res?.message || '二维码生成失败，请关闭重试').trim()
		}
	} catch (error) {
		console.warn('[familytree] generate invite qrcode failed:', error)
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

// 弹窗打开时自动生成二维码（无需手动点击）
watch(
	() => props.visible,
	(next) => {
		if (next) {
			popupRef.value?.open()
			qrCodeBase64.value = ''
			h5QrCodeBase64.value = ''
			h5ShareUrl.value = ''
			inviteScene.value = ''
			scanErrorMsg.value = ''
			activeTab.value = 'scan'
			// 每次打开清空上次搜索输入与结果
			emit('update-search-id', '')
			// 自动生成邀请二维码
			generateQrcode()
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
	background: var(--vus-bg-card);
	box-shadow: var(--vus-shadow-lg);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}




.tab-bar {
	display: flex;
	flex-shrink: 0;
	margin: 24rpx 24rpx 0;
	padding: 6rpx;
	background: var(--vus-bg-deep);
	border-radius: 999rpx;
}

.tab-item {
	flex: 1;
	text-align: center;
	padding: 16rpx 0;
	border-radius: 999rpx;
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}

.tab-item.active {
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
	color: #fff;
	font-weight: 600;
}

.popup-body {
	flex: 1;
	min-height: 0;
	overflow-y: auto;
	padding: 26rpx;
}

.tab-content {
	display: flex;
	flex-direction: column;
	gap: 28rpx;
}

/* 场景提示 */
.scene-hint {
	padding: 14rpx 20rpx;
	border-left: 4rpx solid #b4905f;
	background: #f7eedf;
}

.scene-hint-text {
	font-size: 22rpx;
	line-height: 1.65;
	color: #6b4a30;
}

/* 扫码 Tab */
.qr-code-grid {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 20rpx;
	align-items: start;
}

.qr-card {
	min-width: 0;
	background: #fff;
	border-radius: 20rpx;
	padding: 24rpx 16rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 20rpx;
	box-shadow: 0 4rpx 16rpx rgba(138, 75, 42, 0.06);
}

.qr-title {
	font-size: 24rpx;
	font-weight: 600;
	color: var(--vus-text-title);
	text-align: center;
}

.qr-section {
	width: 240rpx;
	height: 240rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 75, 42, 0.04);
	border-radius: 16rpx;
}

.qr-image {
	width: 220rpx;
	height: 220rpx;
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
	color: var(--vus-text-secondary);
}

.qr-hint {
	font-size: 26rpx;
	color: var(--vus-primary);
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
	color: var(--vus-primary);
	flex-shrink: 0;
}

.invite-scene-value {
	font-size: 24rpx;
	color: var(--vus-text-title);
	flex: 1;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.copy-btn {
	font-size: 24rpx;
	color: var(--vus-accent);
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
	color: var(--vus-primary);
}

/* 搜索 Tab */
.search-row {
	display: flex;
	gap: 16rpx;
	align-items: center;
}

.search-input {
	min-width: 0;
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
	min-width: 0;
	overflow-wrap: anywhere;
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.result-name {
	font-size: 28rpx;
	font-weight: 600;
	color: var(--vus-text-title);
}

.result-meta {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
	font-size: 22rpx;
	color: var(--vus-primary);
}

.meta-gender {
	padding: 2rpx 12rpx;
	border-radius: 8rpx;
	font-size: 20rpx;
	line-height: 1.6;
}

.meta-gender.gender-male {
	color: #35675d;
	background: #e6f0eb;
}

.meta-gender.gender-female {
	color: #93452e;
	background: #f7e7dc;
}

.meta-gender.gender-unknown {
	color: var(--vus-primary);
	background: rgba(142, 116, 93, 0.1);
}

.meta-age {
	color: #6b5a48;
}

.meta-uid {
	color: var(--vus-text-secondary);
	font-family: monospace;
}

.empty-tips {
	text-align: center;
	font-size: 26rpx;
	color: var(--vus-text-secondary);
	padding: 60rpx 0;
}

/* 虚拟用户 Tab */
.form-item {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.form-label {
	font-size: 26rpx;
	color: var(--vus-primary);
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
	color: var(--vus-text-title);
}

.birthday-picker {
	color: var(--vus-text-title);
}

.confirm-button {
	margin-top: 16rpx;
}

/* 通用按钮 */
.action-button {
	flex-shrink: 0;
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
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

.add-popup { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.form-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.form-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.confirm-button { background: var(--qs-action); color: #fffaf2; border-radius: 999rpx; }
.confirm-button:active { opacity: .82; }
.popup-body { min-height: 0; }
.form-label { font-weight: 600; color: var(--vus-text-title); }
@media (orientation: landscape) and (max-height: 540px) {
	.add-popup { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.form-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.form-input { height: 44px; padding: 0 12px; }
	.confirm-button { font-size: 15px; min-height: 42px; line-height: 42px; padding-top: 0; padding-bottom: 0; }
	.popup-body { padding: 12px 16px; }
	.form-label { font-size: 14px; }
}
</style>
