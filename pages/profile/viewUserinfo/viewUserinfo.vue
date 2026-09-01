<template>
	<view class="container">
		<view class="section-card">
			<view class="menu-item section-header">
				<view class="left-section">
					<text class="label">基本信息</text>
				</view>
			</view>

			<view class="menu-list">
				<view class="menu-item" :class="{ disabledItem: !canManageCurrentUser }" @click="handleAvatarClick">
					<view class="left-section">
						<text class="label">头像</text>
					</view>
					<view class="right-section">
						<image class="avatar" :src="displayAvatar" mode="aspectFill" @tap.stop="previewCurrentAvatar"></image>
						<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view class="menu-item" :class="{ disabledItem: !canManageCurrentUser }" @click="showNicknameInputModal">
					<view class="left-section">
						<text class="label">昵称</text>
					</view>
					<view class="right-section">
						<text class="value">{{ displayNickname }}</text>
						<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view class="menu-item" :class="{ disabledItem: !canManageCurrentUser }">
					<picker class="menu-picker-inner" mode="selector" :range="genderLabels" :value="genderPickerIndex" @change="handleChangeGender" :disabled="!canManageCurrentUser">
						<view class="menu-item-inner">
							<view class="left-section">
								<text class="label">性别</text>
							</view>
							<view class="right-section">
								<text class="value">{{ displayGender }}</text>
								<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</picker>
				</view>

				<view class="menu-item" :class="{ disabledItem: !canManageCurrentUser }">
					<picker class="menu-picker-inner" mode="date" :value="birthdayPickerValue" start="1000-01-01" end="2030-12-31" fields="day" @change="handleChangeBirthday" :disabled="!canManageCurrentUser">
						<view class="menu-item-inner">
							<view class="left-section">
								<text class="label">生日</text>
							</view>
							<view class="right-section">
								<text class="value">{{ displayBirthday }}</text>
								<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</picker>
				</view>

			<view class="menu-item" :class="{ disabledItem: !canManageCurrentUser }" @click="openLabelEditor">
					<view class="left-section">
						<text class="label">个人标签</text>
					</view>
					<view class="right-section label-right">
						<view v-if="displayLabelList.length" class="profile-tag-list">
							<text v-for="tag in displayLabelList" :key="tag" class="profile-tag-item">{{ tag }}</text>
						</view>
						<text v-else class="value multilineValue">未设置</text>
						<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>

				<view v-if="isFormalUser" class="menu-item" :class="{ disabledItem: !canManageCurrentUser }" @click="openPhoneModal">
					<view class="left-section">
						<text class="label">手机号</text>
					</view>
					<view class="right-section">
						<text class="value">{{ displayPhone || '未绑定' }}</text>
						<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>
			</view>
		</view>

		<view v-if="canManageCurrentUser" class="section-card">
			<view class="menu-item section-header" @click="toggleLifeStatusSetting">
				<view class="left-section">
					<text class="label">特殊设置</text>
				</view>
				<view class="right-section">
					<uni-icons class="menu-arrow" :type="lifeStatusShow ? 'arrowup' : 'arrowright'" size="16" color="#999"></uni-icons>
				</view>
			</view>

			<view v-if="lifeStatusShow" class="menu-list">
				<view class="menu-item">
					<view class="left-section">
						<text class="label">是否已去世</text>
					</view>
					<view class="right-section">
						<switch class="small-switch" :checked="hasDeathday" :disabled="!canManageCurrentUser" @change="handleChangeDeathStatus" />
					</view>
				</view>

				<view v-if="hasDeathday" class="menu-item" :class="{ disabledItem: !canManageCurrentUser }">
					<picker class="menu-picker-inner" mode="date" :value="deathdayPickerValue" start="1000-01-01" end="2030-12-31" fields="day" @change="handleChangeDeathday" :disabled="!canManageCurrentUser">
						<view class="menu-item-inner">
							<view class="left-section">
								<text class="label">去世时间</text>
							</view>
							<view class="right-section">
								<text class="value">{{ displayDeathday }}</text>
								<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
							</view>
						</view>
					</picker>
				</view>
			</view>
		</view>

		<view v-if="canManageCurrentUser" class="section-card">
			<view class="menu-item section-header" @click="toggleManagerSetting">
				<view class="left-section">
					<text class="label">管理员设置</text>
				</view>
				<view class="right-section">
					<uni-icons class="menu-arrow" :type="managerSettingShow ? 'arrowup' : 'arrowright'" size="16" color="#999"></uni-icons>
				</view>
			</view>

			<view v-if="managerSettingShow" class="menu-list">
				<view class="menu-item" @click="openManagerPicker">
					<view class="left-section help-left-section">
						<text class="label">设置管理员用户</text>
						<uni-icons type="help" size="18" color="#999" @click.stop="showManagerHelp"></uni-icons>
					</view>
					<view class="right-section">
						<view v-if="managerAvatarList.length" class="manager-avatar-list">
							<image
								v-for="managerItem in managerAvatarList"
								:key="managerItem.uid"
								class="avatar-sm"
								:src="managerItem.avatar"
								mode="aspectFill"
							></image>
						</view>
						<text v-else class="value">{{ manageUserSummary }}</text>
						<uni-icons class="menu-arrow" type="arrowright" size="16" color="#999"></uni-icons>
					</view>
				</view>
			</view>
		</view>

		<button v-if="uid === myUid && myUid" class="logout-btn" @click="navigateToLogin">退出登录</button>

		<user-picker-popup
			:visible="managerPickerVisible"
			:title="'选择管理员'"
			:include-mode="'formal'"
			:selected-uids="currentManagerUidList"
			:locked-uids="[myUid]"
			@update:visible="managerPickerVisible = $event"
			@confirm="handleConfirmManagerUids"
		/>

		<view v-if="labelEditorVisible" class="tag-editor-mask" @click="closeLabelEditor">
			<view class="tag-editor-panel" @click.stop>
				<view class="tag-editor-header">
					<text class="tag-editor-title">编辑个人标签</text>
					<text class="tag-editor-close" @click="closeLabelEditor">×</text>
				</view>
				<view class="tag-input-row">
					<input
						v-model="labelInputValue"
						class="tag-input"
						type="text"
						maxlength="12"
						placeholder="请输入标签"
						confirm-type="done"
						@confirm="handleAddLabel"
					/>
					<button class="tag-add-button" @click="handleAddLabel">添加</button>
				</view>
				<view class="tag-editor-body">
					<view v-if="editingLabelList.length" class="tag-editor-list">
						<view v-for="tag in editingLabelList" :key="tag" class="tag-editor-item">
							<text class="tag-editor-item-text">{{ tag }}</text>
							<text class="tag-editor-item-remove" @click="handleRemoveLabel(tag)">×</text>
						</view>
					</view>
					<text v-else class="tag-editor-empty">暂未添加标签</text>
				</view>
				<button class="tag-confirm-button" :loading="savingLabels" @click="handleConfirmLabels">确认</button>
			</view>
		</view>

		<view v-if="phoneModalVisible" class="tag-editor-mask" @click="closePhoneModal">
			<view class="tag-editor-panel phone-modal-panel" @click.stop>
				<view class="tag-editor-header">
					<text class="tag-editor-title">{{ phoneModalMode === 'bind' ? '绑定手机号' : '解绑手机号' }}</text>
					<text class="tag-editor-close" @click="closePhoneModal">×</text>
				</view>
				<view class="phone-notice">
					<text class="phone-notice-text">我们只用于绑定您的登录信息，不会映射您的手机和家庭成员身份，绑定手机号后可以在网页登录，其他人在添加家庭成员或组织成员时可以通过手机号搜索到您</text>
				</view>

				<template v-if="phoneModalMode === 'bind'">
					<view class="phone-input-row">
						<input
							v-model="phoneModalPhone"
							class="phone-input"
							type="number"
							placeholder="请输入手机号"
							maxlength="11"
						/>
					</view>
					<view class="phone-input-row">
						<input
							v-model="phoneModalCode"
							class="phone-input phone-input-code"
							type="number"
							placeholder="请输入验证码"
							maxlength="6"
						/>
						<view
							class="phone-code-btn"
							:class="{ 'phone-code-btn-disabled': phoneCountdown > 0 || phoneSendingCode }"
							@click="onSendPhoneCode"
						>
							<text class="phone-code-btn-text">
								{{ phoneCountdown > 0 ? `${phoneCountdown}s` : (phoneSendingCode ? '发送中' : '获取验证码') }}
							</text>
						</view>
					</view>
					<button class="tag-confirm-button" :loading="phoneSubmitting" @click="onConfirmPhoneAction">
						确认绑定
					</button>
				</template>

				<template v-else>
					<view v-if="phoneUnbindStep === 0" class="phone-unbind-info">
						<view class="phone-display-row">
							<text class="phone-display-label">当前手机号</text>
							<text class="phone-display-value">{{ displayPhone }}</text>
							<text class="phone-unbind-action" @click="onStartUnbind">解绑</text>
						</view>
					</view>
					<view v-else class="phone-unbind-verify">
						<view class="phone-display-row">
							<text class="phone-display-label">当前手机号</text>
							<text class="phone-display-value">{{ displayPhone }}</text>
						</view>
						<view class="phone-input-row">
							<input
								v-model="phoneModalCode"
								class="phone-input phone-input-code"
								type="number"
								placeholder="请输入验证码"
								maxlength="6"
							/>
							<view
								class="phone-code-btn"
								:class="{ 'phone-code-btn-disabled': phoneCountdown > 0 || phoneSendingCode }"
								@click="onSendPhoneCode"
							>
								<text class="phone-code-btn-text">
									{{ phoneCountdown > 0 ? `${phoneCountdown}s` : (phoneSendingCode ? '发送中' : '获取验证码') }}
								</text>
							</view>
						</view>
						<button class="tag-confirm-button" :loading="phoneSubmitting" @click="onConfirmPhoneAction">
							确认解绑
						</button>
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
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { clearUserCache, getUserinfo, userCache } from '@/utils/userCache'
import { chooseAndUploadImagesWithOss } from '@/utils/upload'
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
const displayBirthday = computed(() => currentUserinfo.value.birthday || '未设置')
const displayLabelList = computed(() => {
	const labelList = currentUserinfo.value.label || []
	return Array.isArray(labelList)
		? labelList.map(item => String(item || '').trim()).filter(Boolean)
		: []
})
const displayDeathday = computed(() => currentUserinfo.value.deathday || '未设置')
const hasDeathday = computed(() => !!currentUserinfo.value.deathday)
const isFormalUser = computed(() => uid.value && uid.value.startsWith('1'))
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
const birthdayPickerValue = computed(() => currentUserinfo.value.birthday || '2000-01-01')
const deathdayPickerValue = computed(() => currentUserinfo.value.deathday || getTodayDateString())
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
	myUid.value = String(uni.getStorageSync('myUid') || '').trim()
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
	const now = new Date()
	const year = now.getFullYear()
	const month = String(now.getMonth() + 1).padStart(2, '0')
	const day = String(now.getDate()).padStart(2, '0')
	return `${year}-${month}-${day}`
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

async function handleChangeBirthday(event) {
	const nextBirthday = String(event.detail.value || '')
	if (!nextBirthday) {
		return
	}
	await updateUserinfoField({ birthday: nextBirthday }, '生日修改成功')
}

async function handleChangeDeathStatus(event) {
	const isDead = !!event.detail.value
	const nextDeathday = isDead ? (currentUserinfo.value.deathday || getTodayDateString()) : ''
	await updateUserinfoField({ deathday: nextDeathday }, isDead ? '已设置去世状态' : '已取消去世状态')
}

async function handleChangeDeathday(event) {
	const nextDeathday = String(event.detail.value || '')
	if (!nextDeathday) {
		return
	}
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
.container {
	min-height: 100vh;
	padding: 18rpx 18rpx 120rpx;
	background: radial-gradient(circle at top, #fbf6ea 0%, #efe5d4 48%, #eadcc8 100%);
}

.section-card {
	margin-bottom: 20rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.96) 0%, rgba(247, 238, 226, 0.96) 100%);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	border-radius: 24rpx;
	overflow: hidden;
	box-shadow: 0 16rpx 40rpx rgba(95, 46, 24, 0.06);
}

.section-header {
	background: rgba(138, 75, 42, 0.06);
}

.menu-list {
	background: transparent;
}

.menu-item {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 28rpx 32rpx;
	background: transparent;
	border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
}

.menu-item:last-child {
	border-bottom: none;
}

.left-section {
	display: flex;
	align-items: center;
	gap: 10rpx;
	width: 24vw;
}

.help-left-section {
	width: auto;
	max-width: 48vw;
}

.right-section {
	display: flex;
	flex: 1;
	align-items: center;
	justify-content: flex-end;
	min-width: 0;
}

.label {
	font-size: 30rpx;
	color: #4a2818;
	font-weight: 600;
}

.avatar {
	width: 80rpx;
	height: 80rpx;
	border-radius: 50%;
	border: 4rpx solid rgba(138, 75, 42, 0.12);
	box-shadow: 0 10rpx 22rpx rgba(95, 46, 24, 0.08);
	margin-right: 30rpx;
}

.value {
	flex: 1;
	margin-right: 30rpx;
	font-size: 30rpx;
	color: #7d6a58;
	text-align: right;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.menu-arrow {
	color: #8a4b2a !important;
}


.label-right {
	align-items: flex-start;
}

.menu-picker-inner {
	display: block;
	width: 100%;
}

.menu-item-inner {
	display: flex;
	align-items: center;
	width: 100%;
}

.multilineValue {
	margin-right: 18rpx;
	white-space: normal;
	line-height: 1.6;
}

.profile-tag-list {
	display: flex;
	flex: 1;
	flex-wrap: wrap;
	justify-content: flex-end;
	gap: 12rpx;
	margin-right: 18rpx;
}

.profile-tag-item {
	padding: 10rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.12);
	color: #8a4b2a;
	font-size: 24rpx;
	line-height: 1;
}

.tag-editor-mask {
	position: fixed;
	inset: 0;
	z-index: 90;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx;
	background: rgba(39, 24, 16, 0.42);
}

.tag-editor-panel {
	width: 100%;
	max-width: 680rpx;
	padding: 30rpx;
	border-radius: 30rpx;
	background: linear-gradient(145deg, rgba(255, 251, 244, 0.98) 0%, rgba(247, 238, 226, 0.98) 100%);
	box-shadow: 0 18rpx 48rpx rgba(95, 46, 24, 0.16);
}

.tag-editor-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 24rpx;
}

.tag-editor-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #402417;
}

.tag-editor-close {
	width: 52rpx;
	height: 52rpx;
	line-height: 52rpx;
	text-align: center;
	font-size: 42rpx;
	color: #8a6d3b;
}

.tag-input-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	margin-bottom: 24rpx;
}

.tag-input {
	flex: 1;
	height: 84rpx;
	padding: 0 24rpx;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.88);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	font-size: 28rpx;
	color: #4a4037;
}

.tag-add-button,
.tag-confirm-button {
	display: flex;
	align-items: center;
	justify-content: center;
	border: none;
	border-radius: 999rpx;
	font-size: 28rpx;
	font-weight: 600;
	line-height: 1.2;
	text-align: center;
	box-sizing: border-box;
}

.tag-add-button {
	min-width: 144rpx;
	height: 84rpx;
	padding: 0 26rpx;
	background: linear-gradient(135deg, #f5e2c8 0%, #ecd0aa 100%);
	color: #7f4a29;
	border: 2rpx solid rgba(138, 75, 42, 0.18);
	box-shadow: 0 8rpx 20rpx rgba(95, 46, 24, 0.08);
}

.tag-editor-body {
	min-height: 140rpx;
	padding: 20rpx;
	margin-bottom: 26rpx;
	border-radius: 22rpx;
	background: transparent;
	border: 2rpx solid rgba(138, 75, 42, 0.08);
}

.tag-editor-list {
	display: flex;
	flex-wrap: wrap;
	gap: 16rpx;
}

.tag-editor-item {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 12rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.12);
}

.tag-editor-item-text {
	font-size: 30rpx;
	color: #8a4b2a;
	line-height: 1;
}

.tag-editor-item-remove {
	font-size: 28rpx;
	line-height: 1;
	color: #9c5232;
}

.tag-editor-empty {
	font-size: 26rpx;
	line-height: 1.7;
	color: #8d7864;
}

.tag-confirm-button {
	width: 100%;
	height: 88rpx;
	background: linear-gradient(135deg, #9a5a34 0%, #7f4527 100%);
	color: #fff8ef;
	box-shadow: 0 14rpx 28rpx rgba(95, 46, 24, 0.14);
}

.manager-avatar-list {
	display: flex;
	align-items: center;
	justify-content: flex-end;
	margin-right: 12rpx;
}

.avatar-sm {
	width: 60rpx;
	height: 60rpx;
	margin-left: 12rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	background: rgba(255, 250, 242, 0.9);
}

.small-switch {
	transform: scale(0.8);
	transform-origin: center right;
}

.disabledItem {
	opacity: 0.56;
}

.logout-btn {
	margin: 28rpx 22rpx 40rpx;
	height: 88rpx;
	line-height: 88rpx;
	border-radius: 999rpx;
	background: rgba(255, 250, 242, 0.96);
	color: #a63e32;
	border: 2rpx solid rgba(166, 62, 50, 0.18);
	font-size: 30rpx;
	box-shadow: 0 14rpx 30rpx rgba(95, 46, 24, 0.06);
}

.phone-modal-panel {
	max-width: 680rpx;
}

.phone-notice {
	padding: 20rpx 24rpx;
	margin-bottom: 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
}

.phone-notice-text {
	font-size: 24rpx;
	line-height: 1.8;
	color: #6f6255;
}

.phone-input-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	margin-bottom: 20rpx;
}

.phone-input {
	flex: 1;
	height: 88rpx;
	padding: 0 24rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	font-size: 28rpx;
	color: #442517;
}

.phone-input-code {
	flex: 1;
}

.phone-code-btn {
	flex-shrink: 0;
	padding: 12rpx 24rpx;
	border-radius: 12rpx;
	background: rgba(138, 75, 42, 0.08);
}

.phone-code-btn-disabled {
	opacity: 0.5;
}

.phone-code-btn-text {
	font-size: 24rpx;
	color: #8a4b2a;
	white-space: nowrap;
}

.phone-unbind-info {
	padding: 8rpx 0;
}

.phone-display-row {
	display: flex;
	align-items: center;
	gap: 20rpx;
	padding: 24rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
}

.phone-display-label {
	font-size: 28rpx;
	color: #6f6255;
	flex-shrink: 0;
}

.phone-display-value {
	flex: 1;
	font-size: 32rpx;
	font-weight: 600;
	color: #4a2818;
}

.phone-unbind-action {
	font-size: 28rpx;
	color: #a63e32;
	padding: 8rpx 24rpx;
	border-radius: 999rpx;
	background: rgba(166, 62, 50, 0.08);
	flex-shrink: 0;
}

.phone-unbind-verify {
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}
</style>
