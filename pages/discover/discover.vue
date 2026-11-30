<template>
	<view class="discover-page">
		<view class="discover-hero">
			<text class="discover-title">发现</text>
			<text class="discover-subtitle">这里是一些小程序的附带功能，希望可以给您带来惊喜</text>
		</view>

		<view class="discover-grid">
				<view class="discover-card card-user" @click="openTmpUserManagerPopup">
					<text class="card-tag">USER MANAGE</text>
					<text class="card-title">用户管理</text>
					<text class="card-desc">查看当前账号可管理的全部用户（含虚拟用户与正式用户），快速区分用户类型，并直接进入对应生涯页面。</text>
				</view>
				<view class="discover-card card-message" @click="goToMessagePage">
					<text class="card-tag">MESSAGE</text>
					<text class="card-title">消息管理</text>
					<text class="card-desc">查看你的全部消息通知，包括系统通知、审批消息和邀请信息。</text>
				</view>
				<view class="discover-card card-avatar" @click="goToAvatarList">
					<text class="card-tag">AI AVATAR</text>
					<text class="card-title">AI分身</text>
					<text class="card-desc">为本人或管理的用户创建AI分身，录制声音、填写性格问卷，让ta的故事以对话的形式延续。</text>
				</view>
				<view class="discover-card card-capsule" @click="goToTimeCapsule">
					<text class="card-tag">TIME CAPSULE</text>
					<text class="card-title">时光胶囊</text>
					<text class="card-desc">把此刻的文字、照片或视频封存起来，约定一个解锁日期，让这份心意在未来被打开。</text>
				</view>
				<view class="discover-card card-org" @click="goToOrganization">
					<text class="card-tag">ORGANIZATION</text>
					<text class="card-title">组织管理</text>
					<text class="card-desc">建立组织、添加成员，并以关系树的形式组织你管理的人脉资源。</text>
				</view>
				<view class="discover-card card-engraving" @click="goToEngraving">
					<text class="card-tag">INFINITE CANVAS</text>
					<text class="card-title">无限画布</text>
					<text class="card-desc">在一张无边界的画布上摆放照片、绘制连线、关联生涯与事迹，用坐标把回忆连成一片。</text>
				</view>
				<view class="discover-card card-myspace" @click="goToMySpace">
					<text class="card-tag">PERSONAL HOMEPAGE</text>
					<text class="card-title">个人主页</text>
					<text class="card-desc">上传个人主页压缩包，审核通过后拥有专属的个人展示页面，扫码即可分享。</text>
				</view>
			</view>

		<!-- 用户列表弹窗 -->
		<uni-popup ref="tmpUserManagerPopupRef" type="bottom" :mask-click="true" :safeArea="false">
			<view class="tmp-user-panel">
				<view class="tmp-user-header-row">
					<text class="tmp-user-title">用户管理</text>
					<view class="tmp-user-header-actions">
						<view class="tmp-user-search">
							<input
								v-model="tmpUserSearchKeyword"
								class="tmp-user-search-input"
								type="text"
								placeholder="搜姓名或标签"
								confirm-type="search"
								@confirm="onTmpUserSearchConfirm"
							/>
							<view
								v-if="tmpUserSearchKeyword"
								class="tmp-user-search-clear"
								@click="tmpUserSearchKeyword = ''"
							>×</view>
						</view>
						<view class="tmp-user-create-btn" @click="openCreateTmpUserPopup">添加</view>
						<view class="tmp-user-close" @click="closeTmpUserManagerPopup">×</view>
					</view>
				</view>
				<text class="tmp-user-subtitle">展示当前账号可管理的全部用户（虚拟用户与正式用户）</text>
				<scroll-view scroll-y class="tmp-user-scroll">
					<view v-if="tmpUserListLoading" class="tmp-user-empty">正在加载用户列表...</view>
					<view v-else-if="!filteredTmpUserList.length" class="tmp-user-empty">{{ tmpUserSearchKeyword ? `没有匹配「${tmpUserSearchKeyword}」的用户` : '暂无可管理的用户' }}</view>
					<view v-else class="tmp-user-list">
						<view
							v-for="item in filteredTmpUserList"
							:key="item.uid"
							class="tmp-user-item"
							:class="{ removing: deletingTmpUserListUid === item.uid }"
							@click="openTmpUserDetailPopup(item)"
						>
							<image class="tmp-user-avatar" :class="{ deceased: item.is_deceased }" :src="item.avatar || defaultAvatar" mode="aspectFill"></image>
							<view class="tmp-user-main">
								<view class="tmp-user-name-row">
									<text class="tmp-user-name">{{ item.nickname || item.username || '未命名用户' }}</text>
									<text class="tmp-user-badge" :class="item.user_type === 'tmp' ? 'tmp-badge' : 'formal-badge'">{{ item.user_type === 'tmp' ? '虚拟用户' : '正式用户' }}</text>
									<text v-if="item.is_created_by_me" class="tmp-user-badge">我创建的</text>
								</view>
								<text class="tmp-user-meta">{{ buildUserMeta(item) }}</text>
								<view v-if="item.label && item.label.length" class="tmp-user-labels">
									<text v-for="labelItem in item.label" :key="`${item.uid}-${labelItem}`" class="tmp-user-label">{{ labelItem }}</text>
								</view>
							</view>
							<view class="tmp-user-actions">
								<view class="tmp-user-action secondary" @click.stop="viewTmpUserProfile(item)">查看资料</view>
								<view class="tmp-user-action" @click.stop="viewTmpUserCareer(item)">查看生涯</view>
							</view>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<!-- 用户详情弹窗 -->
		<uni-popup ref="tmpUserDetailPopupRef" type="center" :mask-click="true">
			<view class="tmp-user-detail-modal">
				<view class="tmp-user-detail-header">
					<text class="tmp-user-detail-title">用户详情</text>
					<view class="tmp-user-detail-close" @click="closeTmpUserDetailPopup">×</view>
				</view>
				<view v-if="tmpUserDetailLoading" class="tmp-user-detail-empty">正在加载详情...</view>
				<view v-else-if="tmpUserDetail.user.uid" class="tmp-user-detail-content">
					<view class="tmp-user-detail-profile">
						<image class="tmp-user-detail-avatar" :class="{ deceased: tmpUserDetail.user.is_deceased }" :src="tmpUserDetail.user.avatar || defaultAvatar" mode="aspectFill"></image>
						<view class="tmp-user-detail-basic">
							<view class="tmp-user-name-row">
								<text class="tmp-user-detail-name">{{ tmpUserDetail.user.nickname || tmpUserDetail.user.username || '未命名用户' }}</text>
								<text class="tmp-user-badge" :class="tmpUserDetail.user.user_type === 'tmp' ? 'tmp-badge' : 'formal-badge'">{{ tmpUserDetail.user.user_type === 'tmp' ? '虚拟用户' : '正式用户' }}</text>
							</view>
							<view class="tmp-user-detail-uid-row">
								<text class="tmp-user-detail-line">UID：{{ tmpUserDetail.user.uid || '--' }}</text>
								<view class="tmp-user-detail-copy-btn" @click="handleCopyTmpUserUid">
									<text class="copy-text">复制</text>
								</view>
							</view>
							<text class="tmp-user-detail-line">{{ buildUserMeta(tmpUserDetail.user) }}</text>
						</view>
					</view>
					<view class="tmp-user-detail-section">
						<text class="tmp-user-detail-section-title">标签</text>
						<view v-if="tmpUserDetail.user.label.length" class="tmp-user-detail-tag-list">
							<text v-for="labelItem in tmpUserDetail.user.label" :key="`detail-${tmpUserDetail.user.uid}-${labelItem}`" class="tmp-user-detail-tag">{{ labelItem }}</text>
						</view>
						<text v-else class="tmp-user-detail-desc">暂无标签</text>
					</view>
					<view class="tmp-user-detail-section">
						<text class="tmp-user-detail-section-title">关联信息</text>
						<text class="tmp-user-detail-desc">生涯事件：{{ tmpUserDetail.career_relation.event_count }} 个</text>
						<text class="tmp-user-detail-desc">家族关系：{{ tmpUserDetail.family_relation.exists ? '在家族关系中' : '未加入家族关系' }}</text>
						<view class="tmp-user-detail-org-block">
							<text class="tmp-user-detail-desc">组织关系：</text>
							<view v-if="tmpUserDetail.organization_relation.exists && tmpUserDetailOrganizationNames.length" class="tmp-user-detail-org-list">
								<text v-for="orgName in tmpUserDetailOrganizationNames" :key="`${tmpUserDetail.user.uid}-${orgName}`" class="tmp-user-detail-org-chip">{{ orgName }}</text>
							</view>
							<text v-else class="tmp-user-detail-desc inline">未加入任何组织</text>
						</view>
						<text class="tmp-user-detail-desc">关联无限画布：{{ tmpUserDetail.engrave_relation.exists ? `已关联 ${tmpUserDetail.engrave_relation.count} 个无限画布图片` : '未关联无限画布' }}</text>
					</view>
					<view v-if="canDeleteTmpUser" class="tmp-user-detail-danger">
						<view class="tmp-user-detail-delete-btn" @click="handleDeleteTmpUser">删除这个虚拟用户</view>
						<text class="tmp-user-detail-danger-tip">仅虚拟用户可删除，且需满足：生涯事件为 0、未加入家族关系、未加入组织关系、未关联无限画布。</text>
					</view>
				</view>
				<view v-else class="tmp-user-detail-empty">暂无详情数据</view>
			</view>
		</uni-popup>

		<!-- 创建虚拟用户弹窗 -->
		<uni-popup ref="createTmpUserPopupRef" type="center" :mask-click="true">
			<view class="tmp-user-create-modal">
				<view class="tmp-user-create-header">
					<text class="tmp-user-create-title">添加虚拟用户</text>
					<view class="tmp-user-create-close" @click="closeCreateTmpUserPopup">×</view>
				</view>
				<view class="tmp-user-avatar-section">
					<image class="tmp-user-avatar-preview" :src="createTmpUserAvatarPreview" mode="aspectFill"></image>
					<view class="tmp-user-avatar-upload-btn" :class="{ disabled: uploadingTmpUserAvatar }" @click="handleChooseTmpUserAvatar">{{ uploadingTmpUserAvatar ? '上传中...' : '上传头像' }}</view>
				</view>
				<view class="tmp-user-form-item">
					<text class="tmp-user-form-label">姓名</text>
					<input v-model="createTmpUserForm.username" class="tmp-user-form-input" type="text" maxlength="20" placeholder="请输入虚拟用户姓名" />
				</view>
				<view class="tmp-user-form-item">
					<text class="tmp-user-form-label">性别</text>
					<view class="tmp-user-gender-list">
						<view v-for="item in tmpGenderOptions" :key="item.value" class="tmp-user-gender-chip" :class="{ active: createTmpUserForm.gender_index === item.value }" @click="createTmpUserForm.gender_index = item.value">{{ item.label }}</view>
					</view>
				</view>
				<view class="tmp-user-form-item">
					<text class="tmp-user-form-label">生日</text>
					<HistoryDatePicker v-model="createTmpUserForm.birthday" :allow-b-c="true" title="选择生日">
						<view class="tmp-user-picker-box">{{ createTmpUserForm.birthday ? formatHistoryDate(createTmpUserForm.birthday) : '请选择生日，可不填' }}</view>
					</HistoryDatePicker>
				</view>
				<view class="tmp-user-create-actions">
					<view class="tmp-user-create-action secondary" @click="closeCreateTmpUserPopup">取消</view>
					<view class="tmp-user-create-action" :class="{ disabled: creatingTmpUser || uploadingTmpUserAvatar }" @click="handleCreateTmpUser">{{ creatingTmpUser ? '创建中...' : '确认创建' }}</view>
				</view>
			</view>
		</uni-popup>

		<AiAvatarFloatingAssistant
			:key="aiChatAvatarId"
			:visible="aiChatVisible"
			:avatar-id="aiChatAvatarId"
			@update:visible="aiChatVisible = $event"
			@close="aiChatVisible = false"
		/>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { getUserinfos } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import { httpRequest } from '@/utils/request'
import { chooseLocalImagesForPreview, deleteUploadedOssFile, uploadFilesWithOss } from '@/utils/upload'
import { logInfo } from '@/utils/logger'
import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
import AiAvatarFloatingAssistant from '@/components/AiAvatarFloatingAssistant/AiAvatarFloatingAssistant.vue'
import { calculateHistoryAge, compareHistoryDateTimes, formatHistoryDate, parseHistoryDate } from '@/utils/historyDate'

const defaultAvatar = '/static/navigationbar/profile.png'
const tmpUserManagerPopupRef = ref(null)
const tmpUserDetailPopupRef = ref(null)
const createTmpUserPopupRef = ref(null)
const tmpUserList = ref([])
const tmpUserListLoading = ref(false)
const deletingTmpUserListUid = ref('')
const tmpUserDetailLoading = ref(false)
const tmpUserDetailOrganizationNames = ref([])
const deletingTmpUser = ref(false)
const tmpUserDetail = ref({
	user: { uid: '', user_type: '', avatar: '', nickname: '', username: '', birthday: '', deathday: '', is_deceased: false, label: [], is_created_by_me: false },
	family_relation: { exists: false },
	organization_relation: { exists: false, org_id_list: [] },
	engrave_relation: { exists: false, count: 0, image_id_list: [] },
	career_relation: { event_count: 0 },
})
const creatingTmpUser = ref(false)
const uploadingTmpUserAvatar = ref(false)
const avatarMaxFileSizeBytes = 5 * 1024 * 1024
const createTmpUserForm = ref({ username: '', gender_index: -1, birthday: '', avatar: '', avatarLocalPath: '' })
const tmpGenderOptions = [
	{ label: '男', value: 1 },
	{ label: '女', value: 2 },
]
const currentMyUid = ref('')
const tmpUserSearchKeyword = ref('')
const PENDING_AVATAR_SHARE_KEY = 'pending_ai_avatar_share_id'
const aiChatVisible = ref(false)
const aiChatAvatarId = ref('')

function consumePendingAvatarShare() {
	const pendingAvatarId = String(uni.getStorageSync(PENDING_AVATAR_SHARE_KEY) || '').trim()
	if (!pendingAvatarId || !currentMyUid.value) return
	// 先移除再打开，避免每次返回发现页都重复弹窗
	uni.removeStorageSync(PENDING_AVATAR_SHARE_KEY)
	aiChatAvatarId.value = pendingAvatarId
	aiChatVisible.value = true
}

function onTmpUserSearchConfirm() {
	// 前端实时筛选无需额外动作，留钩子兼容确认型输入
}

const filteredTmpUserList = computed(() => {
	const keyword = String(tmpUserSearchKeyword.value || '').trim().toLowerCase()
	const baseList = Array.isArray(tmpUserList.value) ? tmpUserList.value : []
	if (!keyword) {
		return baseList
	}
	return baseList.filter(item => {
		const nickname = String(item?.nickname || '').toLowerCase()
		const username = String(item?.username || '').toLowerCase()
		const labels = Array.isArray(item?.label) ? item.label.map(labelItem => String(labelItem || '').toLowerCase()) : []
		if (nickname.includes(keyword) || username.includes(keyword)) {
			return true
		}
		return labels.some(labelItem => labelItem.includes(keyword))
	})
})

const createTmpUserAvatarPreview = computed(() => String(createTmpUserForm.value.avatarLocalPath || createTmpUserForm.value.avatar || defaultAvatar).trim() || defaultAvatar)

const canDeleteTmpUser = computed(() => {
	return Boolean(
		tmpUserDetail.value.user.uid
		&& tmpUserDetail.value.user.user_type === 'tmp'
		&& tmpUserDetail.value.user.is_created_by_me
		&& Number(tmpUserDetail.value.career_relation?.event_count || 0) === 0
		&& !tmpUserDetail.value.family_relation?.exists
		&& !tmpUserDetail.value.organization_relation?.exists
		&& !tmpUserDetail.value.engrave_relation?.exists
	)
})

function syncCurrentMyUid() {
	currentMyUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
}

function normalizeTmpUserItem(item = {}) {
	const safeUid = String(item.uid || '').trim()
	const deathday = String(item.deathday || '').trim()
	return {
		uid: safeUid,
		user_type: safeUid.startsWith('2') ? 'tmp' : 'formal',
		nickname: String(item.nickname || item.username || '').trim(),
		username: String(item.username || '').trim(),
		avatar: String(item.avatar_display_url || item.avatar || item.avatar_url || '').trim() || defaultAvatar,
		birthday: String(item.birthday || '').trim(),
		deathday,
		is_deceased: Boolean(deathday),
		created_at: String(item.created_at || '').trim(),
		gender: Number(item.gender || 0),
		is_created_by_me: String(item.of_uid || '').trim() === String(currentMyUid.value || '').trim(),
		label: Array.isArray(item.label) ? item.label.map(labelItem => String(labelItem || '').trim()).filter(Boolean) : [],
	}
}

function sortTmpUserListByCreatedAtDesc(list = []) {
	return [...list].sort((left, right) => {
		const result = compareHistoryDateTimes(right?.created_at, left?.created_at)
		if (result !== null) return result
		return String(right?.created_at || '').localeCompare(String(left?.created_at || ''))
	})
}

function calculateAge(birthday, deathday) {
	const safeBirthday = String(birthday || '').trim()
	const safeDeathday = String(deathday || '').trim()
	if (!parseHistoryDate(safeBirthday) || (safeDeathday && !parseHistoryDate(safeDeathday))) return ''
	return String(calculateHistoryAge(safeBirthday, safeDeathday))
}

function buildUserMeta(item = {}) {
	const metaList = []
	if (item.gender === 1) {
		metaList.push('男')
	} else if (item.gender === 2) {
		metaList.push('女')
	}
	const age = calculateAge(item.birthday, item.deathday)
	if (age) {
		metaList.push(item.is_deceased ? `${age} 岁（已故）` : `${age} 岁`)
	}
	return metaList.join(' · ') || `UID ${item.uid || '--'}`
}

async function loadManageableTmpUserList() {
	tmpUserListLoading.value = true
	try {
		const response = await httpRequest('/get_manageable_tmp_user_list')
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '获取用户列表失败', icon: 'none' })
			tmpUserList.value = []
			return
		}
		const uidList = Array.isArray(response?.data?.list)
			? response.data.list.map(item => String(item || '').trim()).filter(Boolean)
			: []
		// 批量拉资料 → userCache 自动缓存；缺什么拉什么，命中全走 storage
		const infoMap = await getUserinfos(uidList)
		const userinfoList = uidList.map(uid => infoMap[uid] || {})
		tmpUserList.value = sortTmpUserListByCreatedAtDesc(userinfoList.map(normalizeTmpUserItem).filter(item => item.uid))
	} finally {
		tmpUserListLoading.value = false
	}
}

async function openTmpUserManagerPopup() {
	tmpUserManagerPopupRef.value?.open?.()
	await loadManageableTmpUserList()
}

function closeTmpUserManagerPopup() {
	tmpUserManagerPopupRef.value?.close?.()
}

function resetTmpUserDetail() {
	tmpUserDetail.value = {
		user: { uid: '', user_type: '', avatar: '', nickname: '', username: '', birthday: '', deathday: '', is_deceased: false, label: [], is_created_by_me: false },
		family_relation: { exists: false },
		organization_relation: { exists: false, org_id_list: [] },
		engrave_relation: { exists: false, count: 0, image_id_list: [] },
		career_relation: { event_count: 0 },
	}
	tmpUserDetailOrganizationNames.value = []
}

async function resolveTmpUserOrganizationNames(orgIdList = []) {
	const safeOrgIdList = Array.isArray(orgIdList) ? orgIdList.map(item => String(item || '').trim()).filter(Boolean) : []
	if (!safeOrgIdList.length) {
		tmpUserDetailOrganizationNames.value = []
		return
	}
	const orgInfoList = await Promise.all(safeOrgIdList.map(orgId => getOrgInfo(orgId).catch(() => ({}))))
	tmpUserDetailOrganizationNames.value = safeOrgIdList.map((orgId, index) => String(orgInfoList[index]?.org_name || '').trim() || orgId)
}

async function openTmpUserDetailPopup(item = {}) {
	const targetUid = String(item.uid || '').trim()
	if (!targetUid) {
		uni.showToast({ title: '用户信息异常', icon: 'none' })
		return
	}
	resetTmpUserDetail()
	tmpUserDetailLoading.value = true
	tmpUserDetailPopupRef.value?.open?.()
	try {
		const response = await httpRequest('/get_manageable_tmp_user_detail', { target_uid: targetUid })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '获取用户详情失败', icon: 'none' })
			return
		}
		const detailData = response?.data || {}
		const deathday = String(detailData?.user?.deathday || '').trim()
		tmpUserDetail.value = {
			user: {
				uid: String(detailData?.user?.uid || '').trim(),
				user_type: String(detailData?.user?.user_type || (String(detailData?.user?.uid || '').startsWith('2') ? 'tmp' : 'formal')).trim(),
				avatar: String(detailData?.user?.avatar || '').trim() || defaultAvatar,
				nickname: String(detailData?.user?.nickname || detailData?.user?.username || '').trim(),
				username: String(detailData?.user?.username || '').trim(),
				birthday: String(detailData?.user?.birthday || '').trim(),
				deathday,
				is_deceased: Boolean(deathday),
				label: Array.isArray(detailData?.user?.label) ? detailData.user.label.map(labelItem => String(labelItem || '').trim()).filter(Boolean) : [],
				is_created_by_me: Boolean(detailData?.user?.is_created_by_me),
			},
			family_relation: {
				exists: Boolean(detailData?.family_relation?.exists),
			},
			organization_relation: {
				exists: Boolean(detailData?.organization_relation?.exists),
				org_id_list: Array.isArray(detailData?.organization_relation?.org_id_list) ? detailData.organization_relation.org_id_list.map(orgId => String(orgId || '').trim()).filter(Boolean) : [],
			},
			engrave_relation: {
				exists: Boolean(detailData?.engrave_relation?.exists),
				count: Number(detailData?.engrave_relation?.count || 0),
				image_id_list: Array.isArray(detailData?.engrave_relation?.image_id_list) ? detailData.engrave_relation.image_id_list : [],
			},
			career_relation: {
				event_count: Number(detailData?.career_relation?.event_count || 0),
			},
		}
		await resolveTmpUserOrganizationNames(tmpUserDetail.value.organization_relation.org_id_list)
	} finally {
		tmpUserDetailLoading.value = false
	}
}

function closeTmpUserDetailPopup() {
	tmpUserDetailPopupRef.value?.close?.()
}

function handleCopyTmpUserUid() {
	const targetUid = String(tmpUserDetail.value.user.uid || '').trim()
	if (!targetUid) {
		uni.showToast({ title: 'UID 不存在', icon: 'none' })
		return
	}
	uni.setClipboardData({
		data: targetUid,
		success: () => {
			uni.showToast({ title: 'UID 已复制', icon: 'success' })
		},
		fail: () => {
			uni.showToast({ title: '复制失败', icon: 'none' })
		},
	})
}

async function handleDeleteTmpUser() {
	const targetUid = String(tmpUserDetail.value.user.uid || '').trim()
	if (!targetUid || deletingTmpUser.value || !canDeleteTmpUser.value) {
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '删除虚拟用户',
			content: '确认删除这个虚拟用户吗？删除后将清理对应资料、时间线索引和相关 OSS 文件。',
			confirmText: '确认删除',
			cancelText: '取消',
			success: res => resolve(Boolean(res?.confirm)),
			fail: () => resolve(false),
		})
	})
	if (!confirmResult) {
		return
	}
	deletingTmpUser.value = true
	try {
		const response = await httpRequest('/delete_manageable_tmp_user', { target_uid: targetUid })
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '删除虚拟用户失败', icon: 'none' })
			return
		}
		deletingTmpUserListUid.value = targetUid
		uni.showToast({ title: '删除成功', icon: 'success' })
		await new Promise(resolve => setTimeout(resolve, 180))
		tmpUserList.value = tmpUserList.value.filter(item => String(item.uid || '').trim() !== targetUid)
		closeTmpUserDetailPopup()
		await loadManageableTmpUserList()
	} finally {
		deletingTmpUserListUid.value = ''
		deletingTmpUser.value = false
	}
}

function resetCreateTmpUserForm() {
	createTmpUserForm.value = { username: '', gender_index: -1, birthday: '', avatar: '', avatarLocalPath: '' }
}

function openCreateTmpUserPopup() {
	resetCreateTmpUserForm()
	createTmpUserPopupRef.value?.open?.()
}

function closeCreateTmpUserPopup() {
	createTmpUserPopupRef.value?.close?.()
}

async function handleChooseTmpUserAvatar() {
	if (uploadingTmpUserAvatar.value) {
		return
	}
	try {
		const chooseResult = await chooseLocalImagesForPreview({
			count: 1,
			maxFileSizeBytes: avatarMaxFileSizeBytes,
			maxFileSizeMessage: '头像不能超过5M',
		})
		if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
			return
		}
		const localFile = chooseResult.data[0] || {}
		const avatarLocalPath = String(localFile.filePath || '').trim()
		if (!avatarLocalPath) {
			uni.showToast({ title: '头像文件异常', icon: 'none' })
			return
		}
		createTmpUserForm.value.avatarLocalPath = avatarLocalPath
		createTmpUserForm.value.avatar = ''
	} catch (error) {
		logInfo('TmpUserManager', 'chooseAvatar error', error)
	}
}

async function handleCreateTmpUser() {
	if (creatingTmpUser.value || uploadingTmpUserAvatar.value) {
		return
	}
	const username = String(createTmpUserForm.value.username || '').trim()
	if (!username) {
		uni.showToast({ title: '请输入虚拟用户姓名', icon: 'none' })
		return
	}
	if (![1, 2].includes(Number(createTmpUserForm.value.gender_index))) {
		uni.showToast({ title: '请选择性别', icon: 'none' })
		return
	}
	creatingTmpUser.value = true
	try {
		const avatarLocalPath = String(createTmpUserForm.value.avatarLocalPath || '').trim()
		const response = await httpRequest('/create_manageable_tmp_user', {
			tmp_user_data: {
				username,
				gender_index: Number(createTmpUserForm.value.gender_index || 0),
				birthday: String(createTmpUserForm.value.birthday || '').trim(),
			},
		})
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '创建虚拟用户失败', icon: 'none' })
			return
		}
		const createdTmpUid = String(response?.data?.user?.uid || '').trim()
		if (avatarLocalPath && createdTmpUid) {
			uploadingTmpUserAvatar.value = true
			const uploadResult = await uploadFilesWithOss({
				files: [{ path: avatarLocalPath }],
				biz_type: 'avatar',
				of_uid: createdTmpUid,
				target_type: 'tmp_user_profile',
				maxFileSizeBytes: avatarMaxFileSizeBytes,
				maxFileSizeMessage: '头像不能超过5M',
			})
			uploadingTmpUserAvatar.value = false
			if (!uploadResult.success || !uploadResult.successList.length) {
				uni.showToast({ title: uploadResult.message || '头像上传失败，已创建默认头像用户', icon: 'none' })
				closeCreateTmpUserPopup()
				await loadManageableTmpUserList()
				return
			}
			const avatarUrl = String(uploadResult.successList[0] || '').trim()
			if (avatarUrl) {
				const editResponse = await httpRequest('/edit_userinfo', {
					edit_user_uid: createdTmpUid,
					edit_dict: {
						avatar: avatarUrl,
					},
				})
				if (editResponse?.code !== 200) {
					const uploadedAvatarItem = Array.isArray(uploadResult?.data) ? (uploadResult.data.find(item => String(item?.url || '').trim() === avatarUrl) || uploadResult.data[0] || {}) : {}
					const uploadFileId = String(uploadedAvatarItem?.upload_file_id || '').trim()
					if (uploadFileId || avatarUrl) {
						await deleteUploadedOssFile({
							upload_file_id: uploadFileId,
							url: avatarUrl,
						}).catch(() => ({}))
					}
					uni.showToast({ title: editResponse?.message || '头像保存失败，已创建默认头像用户', icon: 'none' })
					closeCreateTmpUserPopup()
					await loadManageableTmpUserList()
					return
				}
			}
		}
		uni.showToast({ title: '创建成功', icon: 'success' })
		closeCreateTmpUserPopup()
		await loadManageableTmpUserList()
	} finally {
		uploadingTmpUserAvatar.value = false
		creatingTmpUser.value = false
	}
}

function viewTmpUserCareer(item = {}) {
	const uid = String(item.uid || '').trim()
	if (!uid) {
		uni.showToast({ title: '用户信息异常', icon: 'none' })
		return
	}
	closeTmpUserManagerPopup()
	uni.navigateTo({
		url: `/pages/career/sub/careerDetail?uid=${encodeURIComponent(uid)}&type=user`,
	})
}

function goToMessagePage() {
	uni.navigateTo({ url: '/pages/message/message' })
}

function goToAvatarList() {
	uni.navigateTo({ url: '/pages/discover/aiAvatar/list' })
}

function goToTimeCapsule() {
	uni.navigateTo({ url: '/pages/discover/timeCapsule/index' })
}

function goToOrganization() {
	uni.navigateTo({ url: '/pages/discover/organization/list' })
}

function goToEngraving() {
	uni.navigateTo({ url: '/pages/discover/engraving/engraving' })
}

function goToMySpace() {
	uni.navigateTo({ url: '/pages/discover/mySpace/index' })
}

function viewTmpUserProfile(item = {}) {
	const uid = String(item.uid || '').trim()
	if (!uid) {
		uni.showToast({ title: '用户信息异常', icon: 'none' })
		return
	}
	closeTmpUserManagerPopup()
	uni.navigateTo({
		url: `/pages/profile/sub/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(uid)}`,
	})
}

onLoad((options) => {
	// H5 分享链接通过 hash 路由 query 携带分身 ID，新链接统一复用 scene
	let sharedAvatarId = String(options?.avatar_share_id || '').trim()
	if (!sharedAvatarId) {
		let scene = String(options?.scene || '').trim()
		try { scene = decodeURIComponent(scene) } catch (e) {}
		if (scene.startsWith('a_')) sharedAvatarId = scene.slice(2).trim()
	}
	if (sharedAvatarId) {
		uni.setStorageSync(PENDING_AVATAR_SHARE_KEY, sharedAvatarId)
	}
	syncCurrentMyUid()
})

onShow(() => {
	syncCurrentMyUid()
	consumePendingAvatarShare()
})
</script>

<style scoped>
.discover-page {
	min-height: 100vh;
	padding: 28rpx;
	background-color: #F5F0E8;
}

.discover-hero {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	margin-bottom: 28rpx;
}

.discover-title {
	font-size: 48rpx;
	font-weight: 700;
	color: #5f2e18;
}

.discover-subtitle {
	font-size: 26rpx;
	line-height: 1.8;
	color: #7c6a58;
}

.discover-grid {
	display: grid;
	gap: 22rpx;
}

.discover-card {
	position: relative;
	overflow: hidden;
	padding: 34rpx 34rpx 34rpx 48rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	border-radius: 28rpx;
	background: #fbf7f1;
	border: 2rpx solid rgba(160, 127, 87, 0.16);
	box-shadow: 0 10rpx 26rpx rgba(95, 46, 24, 0.06);
}

/* 功能识别竖条：颜色随功能变化 */
.discover-card::before {
	content: '';
	position: absolute;
	left: 22rpx;
	top: 34rpx;
	bottom: 34rpx;
	width: 6rpx;
	border-radius: 999rpx;
	background-color: #a07f57;
}

/* 右上角图形：每张卡片一套独立造型（形状由各功能类各自定义） */
.discover-card::after {
	content: '';
	position: absolute;
	right: 26rpx;
	top: 26rpx;
	width: 84rpx;
	height: 84rpx;
}

.card-tag {
	font-size: 22rpx;
	letter-spacing: 6rpx;
	color: #a07f57;
}

.card-title {
	font-size: 36rpx;
	font-weight: 700;
	color: #5f2e18;
}

.card-desc {
	font-size: 26rpx;
	line-height: 1.8;
	color: #6b6055;
}

/* 用户管理 —— 黛蓝 */
.card-user {
	background: linear-gradient(150deg, #f5f8fc 0%, #e7eff7 100%);
	border-color: rgba(78, 108, 140, 0.18);
}
.card-user::before {
	background-color: #4e6c8c;
}
/* 用户管理造型：正圆环 + 中心点（人即圆心） */
.card-user::after {
	right: -30rpx;
	top: -30rpx;
	width: 200rpx;
	height: 200rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(78, 108, 140, 0.34);
	background: radial-gradient(circle at 50% 50%, rgba(78, 108, 140, 0.34) 0 22%, transparent 23%), rgba(78, 108, 140, 0.08);
}
.card-user .card-tag {
	color: #4e6c8c;
}

/* 消息管理 —— 琥珀 */
.card-message {
	background: linear-gradient(150deg, #fffaf1 0%, #f8edda 100%);
	border-color: rgba(169, 118, 47, 0.18);
}
.card-message::before {
	background-color: #a9762f;
}
/* 消息管理造型：斜置圆角方块（斜贴的信笺） */
.card-message::after {
	right: -42rpx;
	top: -42rpx;
	width: 200rpx;
	height: 200rpx;
	border-radius: 12rpx;
	border: 2rpx solid rgba(169, 118, 47, 0.34);
	background: rgba(169, 118, 47, 0.08);
	box-shadow: inset 0 0 0 6rpx rgba(169, 118, 47, 0.12);
	transform: rotate(45deg);
}
.card-message .card-tag {
	color: #a9762f;
}

/* AI 分身 —— 青莲 */
.card-avatar {
	background: linear-gradient(150deg, #f8f5fc 0%, #ede7f5 100%);
	border-color: rgba(110, 90, 143, 0.18);
}
.card-avatar::before {
	background-color: #6e5a8f;
}
/* AI 分身造型：同心双环（镜像回声） */
.card-avatar::after {
	right: -30rpx;
	top: -30rpx;
	width: 200rpx;
	height: 200rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(110, 90, 143, 0.34);
	background: rgba(110, 90, 143, 0.08);
	box-shadow: inset 0 0 0 50rpx rgba(110, 90, 143, 0.16);
}
.card-avatar .card-tag {
	color: #6e5a8f;
}

/* 时光胶囊 —— 朱砂 */
.card-capsule {
	background: linear-gradient(150deg, #fdf6f3 0%, #f8e6e0 100%);
	border-color: rgba(176, 87, 74, 0.18);
}
.card-capsule::before {
	background-color: #b0574a;
}
/* 时光胶囊造型：十二芒时轮星（十二时辰，封存待启） */
.card-capsule::after {
	right: -26rpx;
	top: -26rpx;
	width: 200rpx;
	height: 200rpx;
	background-color: rgba(176, 87, 74, 0.24);
	clip-path: polygon(50% 0%, 45.6% 33.6%, 25% 6.7%, 38% 38%, 6.7% 25%, 33.6% 45.6%, 0% 50%, 33.6% 54.4%, 6.7% 75%, 38% 62%, 25% 93.3%, 45.6% 66.4%, 50% 100%, 54.4% 66.4%, 75% 93.3%, 62% 62%, 93.3% 75%, 66.4% 54.4%, 100% 50%, 66.4% 45.6%, 93.3% 25%, 62% 38%, 75% 6.7%, 54.4% 33.6%);
}
.card-capsule .card-tag {
	color: #b0574a;
}

/* 组织管理 —— 松绿 */
.card-org {
	background: linear-gradient(150deg, #f4f8f5 0%, #e3efe8 100%);
	border-color: rgba(79, 122, 99, 0.18);
}
.card-org::before {
	background-color: #4f7a63;
}
/* 组织管理造型：层叠错位双方块（上下成序，层级分明） */
.card-org::after {
	right: 30rpx;
	top: 10rpx;
	width: 150rpx;
	height: 150rpx;
	border-radius: 50rpx;
	border: 2rpx solid rgba(79, 122, 99, 0.34);
	background: rgba(79, 122, 99, 0.08);
	box-shadow: 32rpx 32rpx 0 -2rpx rgba(79, 122, 99, 0.16);
}
.card-org .card-tag {
	color: #4f7a63;
}

/* 无限画布 —— 石青 */
.card-engraving {
	background: linear-gradient(150deg, #f4f8fa 0%, #e3edf1 100%);
	border-color: rgba(63, 106, 120, 0.18);
}
.card-engraving::before {
	background-color: #3f6a78;
}
/* 无限画布造型：点阵坐标网格（无界平面上的坐标点） */
.card-engraving::after {
	right: -34rpx;
	top: -34rpx;
	width: 200rpx;
	height: 200rpx;
	border-radius: 36rpx;
	border: 2rpx solid rgba(63, 106, 120, 0.34);
	background-color: rgba(63, 106, 120, 0.06);
	background-image: radial-gradient(rgba(63, 106, 120, 0.34) 2rpx, transparent 3rpx);
	background-size: 24rpx 24rpx;
	transform: rotate(12deg);
}
.card-engraving .card-tag {
	color: #3f6a78;
}

/* 个人主页 —— 赭石 */
.card-myspace {
	background: linear-gradient(150deg, #fbf5ef 0%, #f1e2d4 100%);
	border-color: rgba(149, 81, 51, 0.18);
}
.card-myspace::before {
	background-color: #955133;
}
/* 个人主页造型：卷轴圆角矩形 + 内描边（一方个人天地） */
.card-myspace::after {
	right: -36rpx;
	top: -36rpx;
	width: 200rpx;
	height: 200rpx;
	border-radius: 40rpx;
	border: 2rpx solid rgba(149, 81, 51, 0.34);
	background: rgba(149, 81, 51, 0.08);
	box-shadow: inset 0 0 0 16rpx rgba(149, 81, 51, 0.12);
}
.card-myspace .card-tag {
	color: #955133;
}

/* 用户列表弹窗 */
.tmp-user-panel {
	height: 74vh;
	padding: 28rpx 28rpx 0;
	border-radius: 32rpx 32rpx 0 0;
	background: linear-gradient(180deg, #fffaf4 0%, #fff 100%);
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.tmp-user-header-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.tmp-user-header-actions {
	display: flex;
	align-items: center;
	gap: 14rpx;
	flex-shrink: 0;
}

.tmp-user-title {
	display: block;
	font-size: 34rpx;
	font-weight: 700;
	color: #2f241d;
}

.tmp-user-subtitle {
	display: block;
	margin-top: 10rpx;
	font-size: 24rpx;
	line-height: 1.7;
	color: #8a7868;
}

.tmp-user-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #5f2e18;
}

.tmp-user-create-btn {
	padding: 12rpx 24rpx;
	border-radius: 999rpx;
	font-size: 24rpx;
	font-weight: 600;
	color: #fff;
	background: linear-gradient(135deg, #0f766e 0%, #14b8a6 100%);
	flex-shrink: 0;
}

.tmp-user-search {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding: 0 16rpx;
	height: 52rpx;
	border-radius: 999rpx;
	background: rgba(248, 241, 232, 0.92);
	min-width: 240rpx;
	max-width: 320rpx;
	flex-shrink: 0;
}

.tmp-user-search-input {
	flex: 1;
	min-width: 0;
	height: 44rpx;
	line-height: 44rpx;
	font-size: 24rpx;
	color: #2f241d;
	background: transparent;
}

.tmp-user-search-clear {
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.1);
	color: #5f2e18;
	font-size: 24rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	line-height: 1;
}

.tmp-user-scroll {
	flex: 1;
	min-height: 0;
}

.tmp-user-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.tmp-user-item {
	padding: 22rpx;
	border-radius: 26rpx;
	background: rgba(255, 255, 255, 0.96);
	box-shadow: 0 14rpx 34rpx rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	gap: 18rpx;
	transition: opacity 0.18s ease, transform 0.18s ease;
}

.tmp-user-item:active {
	transform: scale(0.995);
}

.tmp-user-item.removing {
	opacity: 0;
	transform: scale(0.96);
	pointer-events: none;
}

.tmp-user-avatar {
	width: 92rpx;
	height: 92rpx;
	border-radius: 24rpx;
	background: #f4eadf;
	flex-shrink: 0;
}

.tmp-user-avatar.deceased,
.tmp-user-detail-avatar.deceased {
	filter: grayscale(100%);
	opacity: 0.7;
}

.tmp-user-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.tmp-user-name-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
}

.tmp-user-name {
	font-size: 30rpx;
	font-weight: 600;
	color: #2f241d;
}

.tmp-user-badge {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
	color: #0f766e;
	background: rgba(15, 118, 110, 0.12);
}

.tmp-user-badge.tmp-badge {
	color: #8b5e34;
	background: rgba(211, 174, 127, 0.18);
}

.tmp-user-badge.formal-badge {
	color: #1d4ed8;
	background: rgba(59, 130, 246, 0.14);
}

.tmp-user-meta {
	font-size: 22rpx;
	line-height: 1.7;
	color: #8a7868;
}

.tmp-user-labels {
	display: flex;
	flex-wrap: wrap;
	gap: 10rpx;
}

.tmp-user-label {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 20rpx;
	color: #8b5e34;
	background: rgba(211, 174, 127, 0.14);
}

.tmp-user-actions {
	flex-shrink: 0;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.tmp-user-action {
	padding: 14rpx 20rpx;
	border-radius: 18rpx;
	font-size: 24rpx;
	font-weight: 600;
	color: #fff;
	background: linear-gradient(135deg, #8b5e34 0%, #b98453 100%);
}

.tmp-user-action.secondary {
	color: #8b5e34;
	background: rgba(211, 174, 127, 0.16);
}

.tmp-user-empty {
	padding: 80rpx 24rpx;
	text-align: center;
	font-size: 26rpx;
	line-height: 1.8;
	color: #8a7868;
}

/* 用户详情弹窗 */
.tmp-user-detail-modal {
	width: 660rpx;
	max-width: calc(100vw - 72rpx);
	max-height: 78vh;
	padding: 30rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, #fffaf4 0%, #ffffff 100%);
	display: flex;
	flex-direction: column;
	gap: 22rpx;
}

.tmp-user-detail-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.tmp-user-detail-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #2f241d;
}

.tmp-user-detail-close {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: #5f2e18;
}

.tmp-user-detail-content {
	display: flex;
	flex-direction: column;
	gap: 22rpx;
}

.tmp-user-detail-profile {
	display: flex;
	gap: 20rpx;
	align-items: center;
}

.tmp-user-detail-avatar {
	width: 128rpx;
	height: 128rpx;
	border-radius: 30rpx;
	background: #f4eadf;
	flex-shrink: 0;
}

.tmp-user-detail-basic {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	min-width: 0;
}

.tmp-user-detail-name {
	font-size: 32rpx;
	font-weight: 700;
	color: #2f241d;
}

.tmp-user-detail-uid-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
}

.tmp-user-detail-copy-btn {
	padding: 6rpx 16rpx;
	border-radius: 12rpx;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.copy-text {
	font-size: 22rpx;
	color: #5f2e18;
}

.tmp-user-detail-line,
.tmp-user-detail-desc {
	font-size: 24rpx;
	line-height: 1.8;
	color: #7a6858;
}

.tmp-user-detail-desc.inline {
	display: inline;
}

.tmp-user-detail-section {
	padding: 22rpx;
	border-radius: 24rpx;
	background: rgba(248, 241, 232, 0.6);
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.tmp-user-detail-section-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #6a4b32;
}

.tmp-user-detail-tag-list,
.tmp-user-detail-org-list {
	display: flex;
	flex-wrap: wrap;
	gap: 10rpx;
}

.tmp-user-detail-tag,
.tmp-user-detail-org-chip {
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	color: #8b5e34;
	background: rgba(211, 174, 127, 0.16);
}

.tmp-user-detail-org-block {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10rpx;
}

.tmp-user-detail-org-list.inline {
	display: inline-flex;
	align-items: center;
}

.tmp-user-detail-empty {
	padding: 56rpx 24rpx;
	text-align: center;
	font-size: 26rpx;
	line-height: 1.8;
	color: #8a7868;
}

.tmp-user-detail-danger {
	padding-top: 8rpx;
}

.tmp-user-detail-delete-btn {
	min-height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 26rpx;
	font-weight: 700;
	color: #fff;
	background: linear-gradient(135deg, #b91c1c 0%, #ef4444 100%);
}

.tmp-user-detail-danger-tip {
	display: block;
	margin-top: 14rpx;
	font-size: 22rpx;
	line-height: 1.8;
	color: #9a9188;
}

/* 创建虚拟用户弹窗 */
.tmp-user-create-modal {
	width: 640rpx;
	max-width: calc(100vw - 72rpx);
	padding: 30rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, #fffaf4 0%, #ffffff 100%);
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.tmp-user-create-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.tmp-user-avatar-section {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
}

.tmp-user-avatar-preview {
	width: 144rpx;
	height: 144rpx;
	border-radius: 36rpx;
	background: #f4eadf;
}

.tmp-user-avatar-upload-btn {
	padding: 14rpx 26rpx;
	border-radius: 999rpx;
	font-size: 24rpx;
	font-weight: 600;
	color: #0f766e;
	background: rgba(15, 118, 110, 0.12);
}

.tmp-user-avatar-upload-btn.disabled {
	opacity: 0.6;
}

.tmp-user-create-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #2f241d;
}

.tmp-user-create-close {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: #5f2e18;
}

.tmp-user-form-item {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.tmp-user-form-label {
	font-size: 24rpx;
	font-weight: 600;
	color: #6a4b32;
}

.tmp-user-form-input,
.tmp-user-picker-box {
	min-height: 84rpx;
	padding: 0 24rpx;
	border-radius: 22rpx;
	background: rgba(248, 241, 232, 0.92);
	font-size: 26rpx;
	color: #2f241d;
	display: flex;
	align-items: center;
}

.tmp-user-gender-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}

.tmp-user-gender-chip {
	padding: 14rpx 24rpx;
	border-radius: 999rpx;
	font-size: 24rpx;
	color: #7a6252;
	background: rgba(248, 241, 232, 0.92);
}

.tmp-user-gender-chip.active {
	color: #fff;
	background: linear-gradient(135deg, #8b5e34 0%, #b98453 100%);
}

.tmp-user-create-actions {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
}

.tmp-user-create-action {
	min-height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 26rpx;
	font-weight: 600;
	color: #fff;
	background: linear-gradient(135deg, #8b5e34 0%, #b98453 100%);
}

.tmp-user-create-action.secondary {
	color: #8b5e34;
	background: rgba(211, 174, 127, 0.16);
}

.tmp-user-create-action.disabled {
	opacity: 0.6;
}
</style>
