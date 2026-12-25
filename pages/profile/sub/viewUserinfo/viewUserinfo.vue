<template>
	<view class="vus-page vus-pa-16" style="padding-bottom: 120rpx;">
		<view class="vus-panel vus-radius-base vus-mb-16 vus-overflow-hidden">
			<view class="vus-pa-24 vus-bg--brown3">
				<text class="vus-color--brown vus-text-base vus-font-semibold">基本信息</text>
			</view>

			<view>
				<view class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }" @click="handleAvatarClick">
					<view class="menu-label-wrap">
						<text class="menu-label">头像</text>
					</view>
					<view class="menu-value-wrap">
						<image class="avatar vus-radius-round" :src="displayAvatar" mode="aspectFill" @tap.stop="previewCurrentAvatar"></image>
						<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }" @click="showNicknameInputModal">
					<view class="menu-label-wrap">
						<text class="menu-label">昵称</text>
					</view>
					<view class="menu-value-wrap">
						<text class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ displayNickname }}</text>
						<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }">
				<picker class="menu-picker" mode="selector" :range="genderLabels" :value="genderPickerIndex" @change="handleChangeGender" :disabled="!canManageCurrentUser">
						<view class="vus-flex-between vus-w-full">
							<view class="menu-label-wrap">
								<text class="menu-label">性别</text>
							</view>
							<view class="menu-value-wrap">
								<text class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ displayGender }}</text>
								<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</picker>
				</view>

				<view class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }">
					<HistoryDatePicker
						class="menu-date-picker"
						:model-value="currentUserinfo.birthday || ''"
						:max="currentUserinfo.deathday || ''"
						:allow-b-c="allowBC"
						:clearable="false"
						:disabled="!canManageCurrentUser"
						title="选择生日"
						@change="handleChangeBirthday"
					>
						<view class="vus-flex-between vus-w-full">
							<view class="menu-label-wrap">
								<text class="menu-label">生日</text>
							</view>
							<view class="menu-value-wrap">
								<text class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ displayBirthday }}</text>
								<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</HistoryDatePicker>
				</view>

				<view class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }" @click="openLabelEditor">
					<view class="menu-label-wrap">
						<text class="menu-label">个人标签</text>
					</view>
					<view class="menu-value-wrap" style="align-items: flex-start;">
						<view v-if="displayLabelList.length" class="vus-flex vus-flex-1 vus-flex-wrap vus-justify-end vus-gap-xs" style="margin-right: 18rpx;">
							<text v-for="tag in displayLabelList" :key="tag" class="vus-bg--brown3 vus-color--brown2 vus-text-xs label-chip vus-radius-round">{{ tag }}</text>
						</view>
						<text v-else class="vus-color--gray vus-text-base vus-flex-1 vus-text-right">未设置</text>
						<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view v-if="isFormalUser" class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }" @click="openPhoneModal">
					<view class="menu-label-wrap">
						<text class="menu-label">手机号</text>
					</view>
					<view class="menu-value-wrap">
						<text class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ displayPhone || '未绑定' }}</text>
						<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>
			</view>
		</view>

		<view v-if="canManageCurrentUser" class="vus-panel vus-radius-base vus-mb-16 vus-overflow-hidden">
			<view class="vus-pa-24 vus-bg--brown3" @click="toggleLifeStatusSetting">
				<view class="vus-flex-between">
					<text class="vus-color--brown vus-text-base vus-font-semibold">特殊设置</text>
					<uni-icons :type="lifeStatusShow ? 'arrowup' : 'arrowright'" size="16" color="#999"></uni-icons>
				</view>
			</view>

			<view v-if="lifeStatusShow">
				<view class="menu-item">
					<view class="menu-label-wrap">
						<text class="menu-label">是否已去世</text>
					</view>
					<view class="menu-value-wrap">
						<switch class="small-switch" :checked="hasDeathday" :disabled="!canManageCurrentUser" @change="handleChangeDeathStatus" />
					</view>
				</view>

				<view v-if="hasDeathday" class="menu-item" :class="{ 'vus-disabled': !canManageCurrentUser, 'vus-disabled-opacity': !canManageCurrentUser }">
					<HistoryDatePicker
						class="menu-date-picker"
						:model-value="currentUserinfo.deathday || ''"
						:min="currentUserinfo.birthday || ''"
						:allow-b-c="allowBC"
						:clearable="false"
						:disabled="!canManageCurrentUser"
						title="选择去世时间"
						@change="handleChangeDeathday"
					>
						<view class="vus-flex-between vus-w-full">
							<view class="menu-label-wrap">
								<text class="menu-label">去世时间</text>
							</view>
							<view class="menu-value-wrap">
								<text class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ displayDeathday }}</text>
								<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</HistoryDatePicker>
				</view>
			</view>
		</view>

		<view v-if="canManageCurrentUser" class="vus-panel vus-radius-base vus-mb-16 vus-overflow-hidden">
			<view class="vus-pa-24 vus-bg--brown3" @click="toggleManagerSetting">
				<view class="vus-flex-between">
					<text class="vus-color--brown vus-text-base vus-font-semibold">管理员设置</text>
					<uni-icons :type="managerSettingShow ? 'arrowup' : 'arrowright'" size="16" color="#999"></uni-icons>
				</view>
			</view>

			<view v-if="managerSettingShow">
				<view class="menu-item" @click="openManagerPicker">
					<view class="menu-label-wrap">
						<text class="menu-label">设置管理员</text>
						<view class="help-icon" @click.stop="showManagerHelp">
							<uni-icons type="help" size="16" color="#b0a090"></uni-icons>
						</view>
					</view>
					<view class="menu-value-wrap">
						<view v-if="managerAvatarList.length" class="vus-flex-center vus-justify-end" style="margin-right: 12rpx;">
							<image
								v-for="managerItem in managerAvatarList"
								:key="managerItem.uid"
								class="avatar-sm"
								:src="managerItem.avatar"
								mode="aspectFill"
							></image>
						</view>
						<text v-else class="vus-color--gray vus-text-base vus-flex-1 vus-text-right vus-ellipsis">{{ manageUserSummary }}</text>
						<uni-icons type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>
			</view>
		</view>

		<button v-if="uid === myUid && myUid" class="logout-btn vus-btn vus-btn-light vus-radius-round" @click="navigateToLogin">退出登录</button>

		<user-picker-popup
			:visible="managerPickerVisible"
			:title="'选择管理员'"
			:description="'设置管理员后，被设置的用户将拥有您的所有权限，包括修改生涯事件、审批消息等。建议仅为老人或其他需要辅助管理生涯和消息的信赖之人设置。'"
			:include-mode="'formal'"
			:selected-uids="currentManagerUidList"
			:locked-uids="[myUid]"
			@update:visible="managerPickerVisible = $event"
			@confirm="handleConfirmManagerUids"
		/>

		<view v-if="labelEditorVisible" class="mask-layer" @click="closeLabelEditor">
			<view class="modal-card" @click.stop>
				<!-- 头部 -->
				<view class="modal-header">
					<text class="modal-title">编辑个人标签</text>
					<view class="modal-close" @click="closeLabelEditor">
						<text class="vus-color--brown3">×</text>
					</view>
				</view>

				<!-- 输入 + 添加 -->
				<view class="vus-flex vus-gap-sm" style="margin-bottom: 28rpx;">
					<input
						v-model="labelInputValue"
						class="modal-input vus-flex-1"
						type="text"
						maxlength="12"
						placeholder="输入标签后点击添加"
						confirm-type="done"
						@confirm="handleAddLabel"
					/>
					<view class="modal-btn-add" @click="handleAddLabel">
						<text class="vus-color--brown2 vus-text-sm vus-font-semibold">添加</text>
					</view>
				</view>

				<!-- 标签列表 -->
				<view class="label-box">
					<view v-if="editingLabelList.length" class="vus-flex vus-flex-wrap" style="gap: 14rpx;">
						<view v-for="tag in editingLabelList" :key="tag" class="tag-item">
							<text class="tag-text">{{ tag }}</text>
							<view class="tag-remove" @click="handleRemoveLabel(tag)">
								<text class="vus-color--brown3" style="font-size: 24rpx; line-height: 1;">×</text>
							</view>
						</view>
					</view>
					<view v-else class="vus-flex-center" style="min-height: 110rpx;">
						<text class="vus-color--brown3 vus-text-sm">暂未添加标签，输入内容后点击添加</text>
					</view>
				</view>

				<!-- 底部按钮 -->
				<button class="modal-btn-primary" :loading="savingLabels" @click="handleConfirmLabels">确认保存</button>
			</view>
		</view>

		<view v-if="phoneModalVisible" class="mask-layer" @click="closePhoneModal">
			<view class="modal-card" @click.stop>
				<!-- 头部 -->
				<view class="modal-header">
					<text class="modal-title">{{ phoneModalMode === 'bind' ? '绑定手机号' : '解绑手机号' }}</text>
					<view class="modal-close" @click="closePhoneModal">
						<text class="vus-color--brown3">×</text>
					</view>
				</view>

				<!-- 说明 -->
				<view class="modal-tip">
					<text class="modal-tip-text">仅用于绑定登录信息，绑定后可在网页端登录，他人可通过手机号搜索到您</text>
				</view>

				<template v-if="phoneModalMode === 'bind'">
					<!-- 手机号 -->
					<view class="vus-mb-20">
						<input
							v-model="phoneModalPhone"
							class="modal-input vus-w-full"
							type="number"
							placeholder="请输入手机号"
							maxlength="11"
						/>
					</view>
					<!-- 验证码 -->
					<view class="vus-flex vus-gap-sm" style="margin-bottom: 32rpx;">
						<input
							v-model="phoneModalCode"
							class="modal-input vus-flex-1"
							type="number"
							placeholder="请输入验证码"
							maxlength="6"
						/>
						<view
							class="modal-btn-code"
							:class="{ 'is-disabled': phoneCountdown > 0 || phoneSendingCode }"
							@click="onSendPhoneCode"
						>
							<text class="modal-btn-code-text">
								{{ phoneCountdown > 0 ? `${phoneCountdown}s` : (phoneSendingCode ? '发送中' : '获取验证码') }}
							</text>
						</view>
					</view>
					<button class="modal-btn-primary" :loading="phoneSubmitting" @click="onConfirmPhoneAction">确认绑定</button>
				</template>

				<template v-else>
					<view v-if="phoneUnbindStep === 0">
						<view class="phone-display">
							<text class="phone-display-label">当前手机号</text>
							<text class="phone-display-number">{{ displayPhone }}</text>
						</view>
						<button class="modal-btn-primary" style="margin-top: 32rpx;" @click="onStartUnbind">确认解绑</button>
					</view>
					<view v-else>
						<view class="phone-display" style="margin-bottom: 24rpx;">
							<text class="phone-display-label">当前手机号</text>
							<text class="phone-display-number">{{ displayPhone }}</text>
						</view>
						<view class="vus-flex vus-gap-sm" style="margin-bottom: 32rpx;">
							<input
								v-model="phoneModalCode"
								class="modal-input vus-flex-1"
								type="number"
								placeholder="请输入验证码"
								maxlength="6"
							/>
							<view
								class="modal-btn-code"
								:class="{ 'is-disabled': phoneCountdown > 0 || phoneSendingCode }"
								@click="onSendPhoneCode"
							>
								<text class="modal-btn-code-text">
									{{ phoneCountdown > 0 ? `${phoneCountdown}s` : (phoneSendingCode ? '发送中' : '获取验证码') }}
								</text>
							</view>
						</view>
						<button class="modal-btn-primary" :loading="phoneSubmitting" @click="onConfirmPhoneAction">确认解绑</button>
					</view>
				</template>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref, onUnmounted } from 'vue'
import { onLoad,onShow } from '@dcloudio/uni-app'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import { formatHistoryDate, getTodayHistoryDate } from '@/utils/historyDate'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { clearUserCache, getUserinfo, userCache } from '@/utils/userCache'
import { chooseAndUploadImagesWithOss } from '@/utils/upload'
import { APP_CONFIG } from '@/config/app'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const uid = ref('')
const myUid = ref('')
const lifeStatusShow = ref(false)
const managerSettingShow = ref(false)
const managerPickerVisible = ref(false)
const uploading = ref(false)
const labelEditorVisible = ref(false)
const labelInputValue = ref('')
const editingLabelList = ref([])
const savingLabels = ref(false)
const defaultAvatar = '/static/navigationbar/profile.png'

const phoneModalVisible = ref(false)
const phoneModalMode = ref('bind')
const phoneModalPhone = ref('')
const phoneModalCode = ref('')
const phoneCountdown = ref(0)
const phoneSendingCode = ref(false)
const phoneSubmitting = ref(false)
const phoneUnbindStep = ref(0)
let phoneTimer = null
const genderLabels = ['男', '女']
const genderTextMap = {
	0: '男',
	1: '女'
}

const currentUserinfo = computed(() => {
	if (!uid.value) {
		return {}
	}
	return userCache.value[uid.value]?.data || {}
})

const canManageCurrentUser = computed(() => uid.value && (uid.value === myUid.value || !!currentUserinfo.value.manage))
const displayAvatar = computed(() => currentUserinfo.value.avatar || defaultAvatar)
const displayNickname = computed(() => currentUserinfo.value.nickname || '未设置')
const displayBirthday = computed(() => formatHistoryDate(currentUserinfo.value.birthday))
const displayLabelList = computed(() => {
	const labelList = currentUserinfo.value.label || []
	return Array.isArray(labelList)
		? labelList.map(item => String(item || '').trim()).filter(Boolean)
		: []
})
const displayDeathday = computed(() => formatHistoryDate(currentUserinfo.value.deathday))
const hasDeathday = computed(() => !!currentUserinfo.value.deathday)
const isFormalUser = computed(() => uid.value && uid.value.startsWith('1'))
// 虚拟用户（uid 以 2 开头）才允许选择公元前生日/忌日
const allowBC = computed(() => String(uid.value || '').startsWith('2'))
const displayPhone = computed(() => {
	const phone = String(currentUserinfo.value.phone || '').trim()
	if (!phone) return ''
	if (phone.length === 11) return phone.slice(0, 3) + '****' + phone.slice(7)
	return phone
})
const genderPickerIndex = computed(() => {
	const currentGender = Number(currentUserinfo.value.gender)
	if (currentGender === 1) return 0
	if (currentGender === 2) return 1
	return 0
})
const displayGender = computed(() => {
	const genderValue = Number(currentUserinfo.value.gender)
	if (genderValue === 1) return '男'
	if (genderValue === 2) return '女'
	return '未设置'
})
const manageUserSummary = computed(() => {
	const manageUidList = currentUserinfo.value.manage_uids || []
	if (!Array.isArray(manageUidList) || !manageUidList.length) {
		return '未设置'
	}
	return `${manageUidList.length} 位管理员`
})
const currentManagerUidList = computed(() => {
	const manageUidList = currentUserinfo.value.manage_uids || []
	return Array.isArray(manageUidList)
		? manageUidList.map(item => String(item || '').trim()).filter(Boolean)
		: []
})
const managerAvatarList = computed(() => {
	const manageUidList = currentManagerUidList.value
	if (!Array.isArray(manageUidList) || !manageUidList.length) {
		return []
	}
	return manageUidList.map(managerUid => {
		const managerUserinfo = userCache.value[managerUid]?.data || {}
		return {
			uid: managerUid,
			avatar: managerUserinfo.avatar || defaultAvatar
		}
	})
})

function syncPageUid() {
	myUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	if (!uid.value) {
		uid.value = myUid.value
	}
}

async function loadCurrentUserinfo(forceRefresh = false) {
	syncPageUid()
	if (!uid.value) {
		return
	}
	await getUserinfo(uid.value, forceRefresh)
	const manageUidList = currentUserinfo.value.manage_uids || []
	if (!Array.isArray(manageUidList) || !manageUidList.length) {
		return
	}
	for (const manageUid of manageUidList) {
		if (manageUid) {
			await getUserinfo(manageUid)
		}
	}
}

async function previewCurrentAvatar() {
	await previewCachedImageUrls({
		current: displayAvatar.value,
		urls: [displayAvatar.value]
	})
}

function canEditCurrentUser() {
	if (!canManageCurrentUser.value) {
		uni.showToast({ title: '暂无权限修改', icon: 'none' })
		return false
	}
	return true
}

async function updateUserinfoField(editDict, successTitle = '') {
	if (!canEditCurrentUser()) {
		return false
	}
	const response = await httpRequest('/edit_userinfo', {
		edit_user_uid: uid.value,
		edit_dict: editDict
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '修改失败', icon: 'none' })
		return false
	}
	await loadCurrentUserinfo(true)
	if (successTitle) {
		uni.showToast({ title: successTitle, icon: 'success' })
	}
	return true
}

function getTodayDateString() {
	return getTodayHistoryDate()
}

async function handleAvatarClick() {
	if (!canEditCurrentUser() || uploading.value) {
		return
	}
	uploading.value = true
	try {
		const uploadResult = await chooseAndUploadImagesWithOss({
			count: 1,
			biz_type: 'avatar',
			of_uid: uid.value,
			showResultToast: false,
		})
		if (uploadResult.success && Array.isArray(uploadResult.data) && uploadResult.data.length) {
			const avatarUrl = String(uploadResult.data[0]?.url || '').trim()
			if (avatarUrl) {
				await updateUserinfoField({ avatar: avatarUrl }, '头像修改成功')
				return
			}
		}
		if (uploadResult.success && uploadResult.successList.length) {
			await loadCurrentUserinfo(true)
			return
		}
		// 上传失败（showResultToast 已关闭，此处统一提示）
		if (!uploadResult.success) {
			uni.showToast({ title: uploadResult.message || '头像上传失败', icon: 'none' })
		}
	} finally {
		uploading.value = false
	}
}

function showNicknameInputModal() {
	if (!canEditCurrentUser()) {
		return
	}
	uni.showModal({
		title: '输入昵称',
		editable: true,
		placeholderText: '请输入昵称',
		content: currentUserinfo.value.nickname || '',
		confirmText: '保存',
		async success(res) {
			if (!res.confirm) {
				return
			}
			const nextNickname = String(res.content || '').trim()
			if (!nextNickname) {
				uni.showToast({ title: '昵称不能为空', icon: 'none' })
				return
			}
			if (nextNickname.length > 8) {
				uni.showToast({ title: '昵称最多8个字符', icon: 'none' })
				return
			}
			await updateUserinfoField({ nickname: nextNickname }, '昵称修改成功')
		}
	})
}

function buildNormalizedLabelList(labelList) {
	const normalizedLabelList = []
	for (const item of Array.isArray(labelList) ? labelList : []) {
		const nextLabel = String(item || '').trim()
		if (!nextLabel || normalizedLabelList.includes(nextLabel)) {
			continue
		}
		normalizedLabelList.push(nextLabel)
	}
	return normalizedLabelList
}

function openLabelEditor() {
	if (!canEditCurrentUser()) {
		return
	}
	labelInputValue.value = ''
	editingLabelList.value = buildNormalizedLabelList(currentUserinfo.value.label || [])
	labelEditorVisible.value = true
}

function closeLabelEditor() {
	if (savingLabels.value) {
		return
	}
	labelEditorVisible.value = false
	labelInputValue.value = ''
}

function handleAddLabel() {
	const nextLabel = String(labelInputValue.value || '').trim()
	if (!nextLabel) {
		uni.showToast({ title: '请输入标签内容', icon: 'none' })
		return
	}
	if (nextLabel.length > 12) {
		uni.showToast({ title: '单个标签最多12个字符', icon: 'none' })
		return
	}
	if (editingLabelList.value.includes(nextLabel)) {
		uni.showToast({ title: '标签已存在', icon: 'none' })
		return
	}
	if (editingLabelList.value.length >= 12) {
		uni.showToast({ title: '最多添加12个标签', icon: 'none' })
		return
	}
	editingLabelList.value = [...editingLabelList.value, nextLabel]
	labelInputValue.value = ''
}

function handleRemoveLabel(tag) {
	editingLabelList.value = editingLabelList.value.filter(item => item !== tag)
}

async function handleConfirmLabels() {
	if (savingLabels.value) {
		return
	}
	savingLabels.value = true
	try {
		const nextLabelList = buildNormalizedLabelList(editingLabelList.value)
		const success = await updateUserinfoField({ label: nextLabelList }, '标签修改成功')
		if (success) {
			labelEditorVisible.value = false
			labelInputValue.value = ''
		}
	} finally {
		savingLabels.value = false
	}
}

async function handleChangeGender(event) {
	const pickerIndex = Number(event.detail.value)
	const nextGender = pickerIndex === 0 ? 1 : 2
	await updateUserinfoField({ gender: nextGender }, '性别修改成功')
}

async function handleChangeBirthday(value) {
	const nextBirthday = String(value || '')
	if (!nextBirthday) return
	await updateUserinfoField({ birthday: nextBirthday }, '生日修改成功')
}

async function handleChangeDeathStatus(event) {
	const isDead = !!event.detail.value
	const nextDeathday = isDead ? (currentUserinfo.value.deathday || getTodayDateString()) : ''
	await updateUserinfoField({ deathday: nextDeathday }, isDead ? '已设置去世状态' : '已取消去世状态')
}

async function handleChangeDeathday(value) {
	const nextDeathday = String(value || '')
	if (!nextDeathday) return
	await updateUserinfoField({ deathday: nextDeathday }, '去世时间修改成功')
}

function toggleLifeStatusSetting() {
	lifeStatusShow.value = !lifeStatusShow.value
}

function toggleManagerSetting() {
	managerSettingShow.value = !managerSettingShow.value
}

function showManagerHelp() {
	uni.showToast({ title: '当前登录用户默认保留为管理员，其他管理员可在弹窗中增删', icon: 'none' })
}

function openManagerPicker() {
	if (!canEditCurrentUser()) {
		return
	}
	managerPickerVisible.value = true
}

async function handleConfirmManagerUids(nextManagerUids) {
	const normalizedUidList = (Array.isArray(nextManagerUids) ? nextManagerUids : [])
		.map(item => String(item || '').trim())
		.filter(uidItem => uidItem && uidItem.startsWith('1'))

	if (!normalizedUidList.includes(myUid.value)) {
		normalizedUidList.unshift(myUid.value)
	}

	const dedupedUidList = [...new Set(normalizedUidList)]
	if (!dedupedUidList.length) {
		uni.showToast({ title: '请至少保留一个管理员', icon: 'none' })
		return
	}

	const response = await httpRequest('/edit_userinfo', {
		edit_user_uid: uid.value,
		edit_dict: { manage_uids: dedupedUidList }
	})

	if (response.code !== 200) {
		uni.showToast({ title: response.message || '更新管理员失败', icon: 'none' })
		return
	}

	await loadCurrentUserinfo(true)
	uni.showToast({ title: '管理员更新成功', icon: 'success' })
}

function navigateToLogin() {
	clearUserCache()
	uni.clearStorageSync()
	uni.reLaunch({ url: '/pages/profile/login/login' })
}

function startPhoneCountdown() {
	phoneCountdown.value = 60
	phoneTimer = setInterval(() => {
		phoneCountdown.value--
		if (phoneCountdown.value <= 0) {
			clearInterval(phoneTimer)
			phoneTimer = null
		}
	}, 1000)
}

function openPhoneModal() {
	if (!canEditCurrentUser()) {
		return
	}
	const currentPhone = String(currentUserinfo.value.phone || '').trim()
	phoneModalMode.value = currentPhone ? 'unbind' : 'bind'
	phoneModalPhone.value = currentPhone
	phoneModalCode.value = ''
	phoneCountdown.value = 0
	phoneSendingCode.value = false
	phoneSubmitting.value = false
	phoneUnbindStep.value = 0
	phoneModalVisible.value = true
}

function closePhoneModal() {
	if (phoneSubmitting.value) {
		return
	}
	phoneModalVisible.value = false
	phoneModalCode.value = ''
	phoneUnbindStep.value = 0
	if (phoneTimer) {
		clearInterval(phoneTimer)
		phoneTimer = null
	}
}

function onStartUnbind() {
	uni.showModal({
		title: '确认解绑',
		content: '解绑后该手机号将无法用于网页登录和被搜索，确定要解绑吗？',
		confirmText: '确认',
		cancelText: '取消',
		success(res) {
			if (res.confirm) {
				phoneUnbindStep.value = 1
			}
		}
	})
}

async function onSendPhoneCode() {
	const phone = phoneModalPhone.value.trim()
	if (!phone || !/^1[3-9]\d{9}$/.test(phone)) {
		uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
		return
	}
	if (phoneCountdown.value > 0 || phoneSendingCode.value) {
		return
	}
	const scene = phoneModalMode.value === 'bind' ? 'bind' : 'unbind'
	phoneSendingCode.value = true
	try {
		const response = await httpRequest('/login/sms_send', { phone, scene }, { showErrorToast: false })
		if (response && response.code === 200) {
			uni.showToast({ title: '验证码已发送', icon: 'none' })
			startPhoneCountdown()
		} else {
			uni.showToast({ title: response?.message || '验证码发送失败', icon: 'none' })
		}
	} catch (error) {
		uni.showToast({ title: '验证码发送失败', icon: 'none' })
	} finally {
		phoneSendingCode.value = false
	}
}

async function onConfirmPhoneAction() {
	const phone = phoneModalPhone.value.trim()
	const code = phoneModalCode.value.trim()
	if (!phone || !/^1[3-9]\d{9}$/.test(phone)) {
		uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
		return
	}
	if (!code) {
		uni.showToast({ title: '请输入验证码', icon: 'none' })
		return
	}
	phoneSubmitting.value = true
	try {
		const api = phoneModalMode.value === 'bind' ? '/login/sms_bind' : '/login/sms_unbind'
		const response = await httpRequest(api, {
			target_uid: uid.value,
			phone,
			code
		}, { showErrorToast: false })
		if (response && response.code === 200) {
			uni.showToast({ title: response.message || '操作成功', icon: 'success' })
			phoneModalVisible.value = false
			phoneModalCode.value = ''
			if (phoneTimer) {
				clearInterval(phoneTimer)
				phoneTimer = null
			}
			await loadCurrentUserinfo(true)
		} else {
			uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
		}
	} catch (error) {
		uni.showToast({ title: '操作失败', icon: 'none' })
	} finally {
		phoneSubmitting.value = false
	}
}

onUnmounted(() => {
	if (phoneTimer) {
		clearInterval(phoneTimer)
	}
})

onLoad(async options => {
	uid.value = String(options?.uid || '').trim()
	await loadCurrentUserinfo()
})


</script>

<style scoped>
/* 菜单项：左右两栏统一结构 */
.menu-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 28rpx 32rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.16);
}
.menu-item:last-child {
	border-bottom: none;
}
/* 左侧标签：比区块标题色浅，常规字重，区分标题/不可点击区 */
.menu-label {
	color: var(--vus-primary);
	font-size: 28rpx;
	font-weight: 400;
	white-space: nowrap;
}
/* 左侧标签容器：固定宽度保证所有行左对齐 */
.menu-label-wrap {
	width: 24vw;
	flex-shrink: 0;
	display: flex;
	align-items: center;
	gap: 6rpx;
}
/* 右侧值容器：占满剩余空间，内容右对齐 */
.menu-value-wrap {
	flex: 1;
	min-width: 0;
	display: flex;
	align-items: center;
	justify-content: flex-end;
}
/* 个人标签 chip：紧凑尺寸 */
.label-chip {
	padding: 6rpx 18rpx;
	line-height: 1.4;
}
/* 问号图标：独立点击区，阻止冒泡 */
.help-icon {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 32rpx;
	height: 32rpx;
}
.menu-date-picker {
	width: 100%;
}
/* 原生 picker 默认按内容收缩，需占满整行才能与其它菜单行右对齐 */
.menu-picker {
	flex: 1;
	min-width: 0;
	width: 100%;
}
.vus-disabled {
	pointer-events: none;
}
.vus-disabled-opacity {
	opacity: 0.56;
}

/* 头像 */
.avatar {
	width: 80rpx;
	height: 80rpx;
	border: 4rpx solid var(--vus-border-base);
	box-shadow: var(--vus-shadow-sm);
	margin-right: 30rpx;
}
.avatar-sm {
	width: 60rpx;
	height: 60rpx;
	margin-left: 12rpx;
	border: 2rpx solid var(--vus-border-base);
	background: rgba(255, 250, 242, 0.9);
}

/* switch 缩放 */
.small-switch {
	transform: scale(0.8);
	transform-origin: center right;
}

/* 退出登录按钮颜色覆盖（红色主题） */
.logout-btn {
	margin: 28rpx 22rpx 40rpx;
	height: 88rpx;
	line-height: 88rpx;
	color: #a63e32;
	border: 2rpx solid rgba(166, 62, 50, 0.18);
}

/* 弹窗遮罩 */
.mask-layer {
	position: fixed;
	inset: 0;
	z-index: 90;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx;
	background: rgba(39, 24, 16, 0.42);
}

/* ========== 弹窗通用 ========== */
.modal-card {
	width: 640rpx;
	background: var(--vus-bg-card);
	border-radius: 28rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 16rpx 48rpx rgba(103, 65, 35, 0.14);
	padding: 36rpx 32rpx 32rpx;
	box-sizing: border-box;
}

/* 头部 */
.modal-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 28rpx;
}
.modal-title {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-text-title);
	letter-spacing: 1rpx;
}
.modal-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.06);
	border-radius: 50%;
}
.modal-close text {
	font-size: 36rpx;
	line-height: 1;
	color: var(--vus-text-secondary);
}

/* 输入框 */
.modal-input {
	height: 88rpx;
	background: #fdf6ec;
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	border-radius: 16rpx;
	padding: 0 24rpx;
	font-size: 28rpx;
	color: var(--vus-text-body);
	box-sizing: border-box;
}

/* 说明提示 */
.modal-tip {
	background: rgba(138, 109, 59, 0.06);
	border-radius: 14rpx;
	padding: 18rpx 22rpx;
	margin-bottom: 28rpx;
}
.modal-tip-text {
	font-size: 23rpx;
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

/* 主按钮 */
.modal-btn-primary {
	width: 100%;
	height: 88rpx;
	line-height: 88rpx;
	border-radius: 999rpx;
	background: linear-gradient(135deg, var(--vus-primary) 0%, var(--vus-primary-dark) 100%);
	color: var(--vus-text-inverse);
	font-size: 30rpx;
	font-weight: 600;
	text-align: center;
	border: none;
	padding: 0;
	box-shadow: 0 10rpx 24rpx rgba(111, 86, 71, 0.18);
}
.modal-btn-primary:active {
	opacity: 0.88;
}

/* ========== 编辑标签弹窗 ========== */
.modal-btn-add {
	height: 88rpx;
	min-width: 132rpx;
	padding: 0 28rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.1);
	border: 2rpx solid rgba(138, 109, 59, 0.18);
	border-radius: 16rpx;
	box-sizing: border-box;
}
.modal-btn-add:active {
	background: rgba(138, 109, 59, 0.16);
}

.label-box {
	min-height: 140rpx;
	background: #fdf6ec;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 18rpx;
	padding: 20rpx;
	margin-bottom: 28rpx;
	box-sizing: border-box;
}
.tag-item {
	display: inline-flex;
	align-items: center;
	background: rgba(138, 109, 59, 0.12);
	border-radius: 999rpx;
	padding: 8rpx 10rpx 8rpx 20rpx;
}
.tag-text {
	font-size: 26rpx;
	color: var(--vus-primary-dark);
	margin-right: 8rpx;
}
.tag-remove {
	width: 36rpx;
	height: 36rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.12);
	border-radius: 50%;
}

/* ========== 手机号弹窗 ========== */
.modal-btn-code {
	height: 88rpx;
	min-width: 180rpx;
	padding: 0 24rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: rgba(138, 109, 59, 0.1);
	border: 2rpx solid rgba(138, 109, 59, 0.18);
	border-radius: 16rpx;
	box-sizing: border-box;
	flex-shrink: 0;
}
.modal-btn-code.is-disabled {
	opacity: 0.5;
}
.modal-btn-code-text {
	font-size: 25rpx;
	color: var(--vus-primary-dark);
	white-space: nowrap;
}

.phone-display {
	background: #fdf6ec;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	border-radius: 18rpx;
	padding: 24rpx 28rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.phone-display-label {
	font-size: 26rpx;
	color: var(--vus-text-secondary);
}
.phone-display-number {
	font-size: 32rpx;
	font-weight: 600;
	color: var(--vus-text-title);
	letter-spacing: 2rpx;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.vus-page {
		max-width: 720px;
		margin: 0 auto;
		padding-left: 32px;
		padding-right: 32px;
		box-sizing: border-box;
	}

	.menu-item {
		padding: 18px 24px;
	}

	.menu-label-wrap {
		width: 120px;
	}

	.menu-label {
		font-size: 16px;
	}

	.avatar {
		width: 44px;
		height: 44px;
		border-width: 2px;
	}

	.avatar-sm {
		width: 32px;
		height: 32px;
		border-width: 1px;
	}

	.logout-btn {
		margin: 20px auto 32px;
		height: 48px;
		line-height: 48px;
	}

	.mask-layer {
		padding: 24px;
	}

	.modal-card {
		width: 100%;
		max-width: 640px;
		padding: 28px 24px 24px;
		border-radius: 16px;
	}

	.modal-title {
		font-size: 18px;
	}

	.modal-input,
	.modal-btn-add,
	.modal-btn-code {
		height: 48px;
	}

	.modal-input {
		font-size: 15px;
	}

	.modal-btn-primary {
		height: 48px;
		line-height: 48px;
		font-size: 16px;
	}

	.modal-tip-text {
		font-size: 13px;
	}

	.label-box {
		min-height: 96px;
	}
}
/* #endif */

.modal-card { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.modal-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.modal-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.modal-btn-primary { background: var(--qs-action); color: #fffaf2; border-radius: 999rpx; }
.modal-btn-primary:active { opacity: .82; }
.modal-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
@media (orientation: landscape) and (max-height: 540px) {
	.modal-card { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.modal-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.modal-input { height: 44px; padding: 0 12px; }
	.modal-btn-primary { font-size: 15px; min-height: 42px; line-height: 42px; padding-top: 0; padding-bottom: 0; }
	.modal-title { font-size: 17px; }
}
</style>
