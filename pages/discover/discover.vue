<template>
	<view class="qs-page">
		<view class="discover-hero">
			<text class="discover-title">发现</text>
			<text class="discover-subtitle">这里是一些小程序的附带功能，希望可以给您带来惊喜</text>
		</view>

		<view class="discover-grid">
			<view class="qs-panel discover-card amber-card" @click="navigateToTimeCapsule">
				<text class="card-tag">DISCOVER</text>
				<text class="card-title">时光胶囊</text>
				<text class="card-desc">可以帮助您对未来的自己或他人进行留言，设定未来的某一时刻以后对方才可以查看您发布胶囊时的留言内容</text>
			</view>

			<view class="qs-panel discover-card teal-card" @click="navigateToAiAvatar">
				<text class="card-tag">AI AVATAR</text>
				<text class="card-title">AI分身</text>
				<text class="card-desc">录制声音并填写问卷生成你的AI分身，其他用户可与分身对话，让ta的故事以对话的形式延续。</text>
			</view>

			<view class="qs-panel discover-card beige-card" @click="navigateToOrganization">
				<text class="card-tag">ORGANIZATION</text>
				<text class="card-title">组织关系</text>
				<text class="card-desc">可以创建一个组织，页面和族谱类似，可以帮助您表达非血缘的关系，针对于技艺传承等场景。</text>
			</view>

			<view class="qs-panel discover-card plum-card" @click="navigateToEngraving">
				<text class="card-tag">ENGRAVE</text>
				<text class="card-title">无限画布</text>
				<text class="card-desc">这是一张没有边界的画布，您可以上传图片并关联自己的生涯经历，让不同时代的人看见您的故事，与所有用户共同绘制历史。</text>
			</view>

			<view class="qs-panel discover-card sage-card" @click="navigateToMySpace">
				<text class="card-tag">MY SPACE</text>
				<text class="card-title">我的空间</text>
				<text class="card-desc">上传前端代码打造专属个人主页，审核通过后即可分享给他人查看你的故事。</text>
			</view>

			<view class="qs-panel discover-card sky-card" @click="openTmpUserManagerPopup">
				<text class="card-tag">TMP USER</text>
				<text class="card-title">虚拟用户管理</text>
				<text class="card-desc">查看当前账号可管理的虚拟用户，快速区分我创建的对象，并直接进入对应生涯页面。</text>
			</view>
		</view>

		<experience-login-banner :visible="showExperienceLoginBanner" />

		<uni-popup ref="tmpUserManagerPopupRef" type="bottom" :mask-click="true" :safeArea="false">
			<view class="tmp-user-panel">
				<view class="tmp-user-header">
					<view>
						<text class="tmp-user-title">虚拟用户管理</text>
						<text class="tmp-user-subtitle">展示当前账号可管理的全部虚拟用户</text>
					</view>
					<view class="tmp-user-header-actions">
						<view class="tmp-user-create-btn" @click="openCreateTmpUserPopup">添加</view>
						<view class="tmp-user-close" @click="closeTmpUserManagerPopup">×</view>
					</view>
				</view>
				<scroll-view scroll-y class="tmp-user-scroll">
					<view v-if="tmpUserListLoading" class="tmp-user-empty">正在加载虚拟用户列表...</view>
					<view v-else-if="tmpUserList.length" class="tmp-user-list">
						<view v-for="item in tmpUserList" :key="item.uid" class="tmp-user-item" :class="{ removing: deletingTmpUserListUid === item.uid }" @click="openTmpUserDetailPopup(item)">
							<image class="tmp-user-avatar" :src="item.avatar || defaultAvatar" mode="aspectFill"></image>
							<view class="tmp-user-main">
								<view class="tmp-user-name-row">
									<text class="tmp-user-name">{{ item.nickname || item.username || '未命名虚拟用户' }}</text>
									<text v-if="item.is_created_by_me" class="tmp-user-badge">我创建的</text>
								</view>
								<text class="tmp-user-meta">{{ buildTmpUserMeta(item) }}</text>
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
					<view v-else class="tmp-user-empty">暂无可管理的虚拟用户</view>
				</scroll-view>
			</view>
		</uni-popup>

		<uni-popup ref="tmpUserDetailPopupRef" type="center" :mask-click="true">
			<view class="tmp-user-detail-modal">
				<view class="tmp-user-detail-header">
					<text class="tmp-user-detail-title">虚拟用户详情</text>
					<view class="tmp-user-detail-close" @click="closeTmpUserDetailPopup">×</view>
				</view>
				<view v-if="tmpUserDetailLoading" class="tmp-user-detail-empty">正在加载详情...</view>
				<view v-else-if="tmpUserDetail.user.uid" class="tmp-user-detail-content">
					<view class="tmp-user-detail-profile">
						<image class="tmp-user-detail-avatar" :src="tmpUserDetail.user.avatar || defaultAvatar" mode="aspectFill"></image>
						<view class="tmp-user-detail-basic">
							<text class="tmp-user-detail-name">{{ tmpUserDetail.user.nickname || tmpUserDetail.user.username || '未命名虚拟用户' }}</text>
							<view class="tmp-user-detail-uid-row">
								<text class="tmp-user-detail-line">UID：{{ tmpUserDetail.user.uid || '--' }}</text>
								<view class="tmp-user-detail-copy-btn" @click="handleCopyTmpUserUid">
									<image class="tmp-user-detail-copy-icon" src="/static/base/copy.png" mode="aspectFit"></image>
								</view>
							</view>
							<text class="tmp-user-detail-line">生日：{{ tmpUserDetail.user.birthday || '未填写' }}</text>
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
							<view v-if="tmpUserDetail.organization_relation.exists && tmpUserDetailOrganizationNames.length" class="tmp-user-detail-org-list inline">
								<text v-for="orgName in tmpUserDetailOrganizationNames" :key="`${tmpUserDetail.user.uid}-${orgName}`" class="tmp-user-detail-org-chip">{{ orgName }}</text>
							</view>
							<text v-else class="tmp-user-detail-desc inline">未加入任何组织</text>
						</view>
						<text class="tmp-user-detail-desc">关联无限画布：{{ tmpUserDetail.engrave_relation.exists ? `已关联 ${tmpUserDetail.engrave_relation.count} 个无限画布图片` : '未关联无限画布' }}</text>
					</view>
					<view v-if="canDeleteTmpUser" class="tmp-user-detail-danger">
						<view class="tmp-user-detail-delete-btn" @click="handleDeleteTmpUser">删除这个虚拟用户</view>
						<text class="tmp-user-detail-danger-tip">仅当生涯事件为 0、未加入家族关系、未加入组织关系、未关联无限画布时，才可删除该虚拟用户。</text>
					</view>
				</view>
				<view v-else class="tmp-user-detail-empty">暂无详情数据</view>
			</view>
		</uni-popup>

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
					<picker mode="date" :value="createTmpUserForm.birthday" @change="handleCreateTmpUserBirthdayChange">
						<view class="tmp-user-picker-box">{{ createTmpUserForm.birthday || '请选择生日，可不填' }}</view>
					</picker>
				</view>
				<view class="tmp-user-create-actions">
					<view class="tmp-user-create-action secondary" @click="closeCreateTmpUserPopup">取消</view>
					<view class="tmp-user-create-action" :class="{ disabled: creatingTmpUser || uploadingTmpUserAvatar }" @click="handleCreateTmpUser">{{ creatingTmpUser ? '创建中...' : '确认创建' }}</view>
				</view>
			</view>
		</uni-popup>
		<AiFloatingAssistant ref="aiFabRef" />
	</view>
</template>

<script setup>
	import { computed, ref } from 'vue'
	import { onLoad, onShow } from '@dcloudio/uni-app'
	import { APP_CONFIG } from '@/config/app'
	import { requestCreateManageableTmpUser, requestDeleteManageableTmpUser, requestGetManageableTmpUserDetail, requestGetManageableTmpUserList } from '@/pages/discover/organization/adapters/organizationApi'
	import { getOrgInfo } from '@/utils/orgCache'
	import { getUserinfo } from '@/utils/userCache'
	import { httpRequest } from '@/utils/request'
	import { chooseLocalImagesForPreview, deleteUploadedOssFile, uploadFilesWithOss } from '@/utils/upload'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

	const aiFabRef = ref(null)

	onShow(() => {
		aiFabRef.value?.resetToInitial()
	})

	const experienceUid = APP_CONFIG.experienceUser?.uid || '100000000000'
	const currentMyUid = ref('')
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
		user: { uid: '', avatar: '', nickname: '', username: '', birthday: '', label: [], is_created_by_me: false },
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
	const createTmpUserAvatarPreview = computed(() => String(createTmpUserForm.value.avatarLocalPath || createTmpUserForm.value.avatar || defaultAvatar).trim() || defaultAvatar)
	const canDeleteTmpUser = computed(() => {
		return Boolean(
			tmpUserDetail.value.user.uid
			&& tmpUserDetail.value.user.is_created_by_me
			&& Number(tmpUserDetail.value.career_relation?.event_count || 0) === 0
			&& !tmpUserDetail.value.family_relation?.exists
			&& !tmpUserDetail.value.organization_relation?.exists
			&& !tmpUserDetail.value.engrave_relation?.exists
		)
	})
	const showExperienceLoginBanner = computed(() => String(currentMyUid.value || '').trim() === String(experienceUid || '').trim())
	function syncCurrentMyUid() {
		currentMyUid.value = String(uni.getStorageSync('myUid') || '').trim()
	}

	function navigateToTimeCapsule() {
		uni.navigateTo({
			url: '/pages/discover/timeCapsule/timeCapsule'
		})
	}

	function navigateToEngraving() {
		uni.navigateTo({
			url: '/pages/discover/engraving/engraving'
		})
	}

	function navigateToOrganization() {
		uni.navigateTo({
			url: '/pages/discover/organization/index'
		})
	}

	function navigateToMySpace() {
		uni.navigateTo({
			url: '/pages/discover/mySpace/mySpace'
		})
	}

	function navigateToAiAvatar() {
		uni.navigateTo({
			url: '/pages/aiAvatar/list'
		})
	}

	function normalizeTmpUserItem(item = {}) {
		return {
			uid: String(item.uid || '').trim(),
			nickname: String(item.nickname || item.username || '').trim(),
			username: String(item.username || '').trim(),
			avatar: String(item.avatar_display_url || item.avatar || item.avatar_url || '').trim() || defaultAvatar,
			birthday: String(item.birthday || '').trim(),
			deathday: String(item.deathday || '').trim(),
			created_at: String(item.created_at || '').trim(),
			gender: Number(item.gender || 0),
			is_created_by_me: String(item.of_uid || '').trim() === String(currentMyUid.value || '').trim(),
			label: Array.isArray(item.label) ? item.label.map(labelItem => String(labelItem || '').trim()).filter(Boolean) : []
		}
	}

	function sortTmpUserListByCreatedAtDesc(list = []) {
		const getCreatedAtTime = (item = {}) => {
			const safeCreatedAt = String(item?.created_at || '').trim()
			if (!safeCreatedAt) {
				return 0
			}
			const normalizedText = safeCreatedAt.replace(/-/g, '/')
			const timestamp = new Date(normalizedText).getTime()
			return Number.isFinite(timestamp) ? timestamp : 0
		}
		return [...list].sort((left, right) => getCreatedAtTime(right) - getCreatedAtTime(left))
	}

	function buildTmpUserMeta(item = {}) {
		const metaList = []
		if (item.gender === 1) {
			metaList.push('男')
		} else if (item.gender === 2) {
			metaList.push('女')
		}
		if (item.birthday) {
			metaList.push(`生于 ${item.birthday}`)
		}
		if (item.deathday) {
			metaList.push(`卒于 ${item.deathday}`)
		}
		return metaList.join(' · ') || `UID ${item.uid || '--'}`
	}

	async function loadManageableTmpUserList() {
		tmpUserListLoading.value = true
		try {
			const response = await requestGetManageableTmpUserList()
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '获取虚拟用户失败', icon: 'none' })
				tmpUserList.value = []
				return
			}
			const uidList = Array.isArray(response?.data?.list)
				? response.data.list.map(item => String(item || '').trim()).filter(Boolean)
				: []
			const userinfoList = await Promise.all(uidList.map(uid => getUserinfo(uid).catch(() => ({}))))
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
				user: { uid: '', avatar: '', nickname: '', username: '', birthday: '', label: [], is_created_by_me: false },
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
			uni.showToast({ title: '虚拟用户信息异常', icon: 'none' })
			return
		}
		resetTmpUserDetail()
		tmpUserDetailLoading.value = true
		tmpUserDetailPopupRef.value?.open?.()
		try {
			const response = await requestGetManageableTmpUserDetail(targetUid)
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '获取虚拟用户详情失败', icon: 'none' })
				return
			}
			const detailData = response?.data || {}
			tmpUserDetail.value = {
				user: {
					uid: String(detailData?.user?.uid || '').trim(),
					avatar: String(detailData?.user?.avatar || '').trim() || defaultAvatar,
					nickname: String(detailData?.user?.nickname || detailData?.user?.username || '').trim(),
					username: String(detailData?.user?.username || '').trim(),
					birthday: String(detailData?.user?.birthday || '').trim(),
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
			const response = await requestDeleteManageableTmpUser(targetUid)
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '删除虚拟用户失败', icon: 'none' })
				return
			}
			deletingTmpUserListUid.value = targetUid
			tmpUserList.value = tmpUserList.value.map(item => ({ ...item, _removing: String(item.uid || '').trim() === targetUid }))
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

	function handleCreateTmpUserBirthdayChange(event) {
		createTmpUserForm.value.birthday = String(event?.detail?.value || '').trim()
	}

	async function handleChooseTmpUserAvatar() {
		if (uploadingTmpUserAvatar.value) {
			return
		}
		try {
			const chooseResult = await chooseLocalImagesForPreview({
				count: 1,
				maxFileSizeBytes: avatarMaxFileSizeBytes,
				maxFileSizeMessage: '头像不能超过5M'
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
		} finally {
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
			const response = await requestCreateManageableTmpUser({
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
					maxFileSizeMessage: '头像不能超过5M'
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
					const uploadedAvatarItem = Array.isArray(uploadResult?.data) ? (uploadResult.data.find(item => String(item?.url || '').trim() === avatarUrl) || uploadResult.data[0] || {}) : {}
					const editResponse = await httpRequest('/edit_userinfo', {
						edit_user_uid: createdTmpUid,
						edit_dict: {
							avatar: avatarUrl,
						}
					})
					if (editResponse?.code !== 200) {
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
			uni.showToast({ title: '虚拟用户信息异常', icon: 'none' })
			return
		}
		closeTmpUserManagerPopup()
		uni.navigateTo({
			url: `/pages/career/careerDetail?uid=${encodeURIComponent(uid)}&type=user`
		})
	}

	function viewTmpUserProfile(item = {}) {
		const uid = String(item.uid || '').trim()
		if (!uid) {
			uni.showToast({ title: '虚拟用户信息异常', icon: 'none' })
			return
		}
		closeTmpUserManagerPopup()
		uni.navigateTo({
			url: `/pages/profile/viewUserinfo/viewUserinfo?uid=${encodeURIComponent(uid)}`
		})
	}

	onLoad(() => {
		syncCurrentMyUid()
	})

	onShow(() => {
		syncCurrentMyUid()
	})
</script>

<style scoped>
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
		padding: 34rpx;
		display: flex;
		flex-direction: column;
		gap: 14rpx;
	}

	.amber-card {
		background: linear-gradient(145deg, rgba(255, 243, 224, 0.96) 0%, rgba(252, 230, 196, 0.96) 100%);
	}

	.teal-card {
		background: linear-gradient(145deg, rgba(232, 248, 242, 0.96) 0%, rgba(208, 240, 228, 0.96) 100%);
	}

	.beige-card {
		background: linear-gradient(145deg, rgba(255, 248, 238, 0.88) 0%, rgba(248, 238, 218, 0.84) 100%);
	}

	.plum-card {
		background: linear-gradient(145deg, rgba(247, 242, 250, 0.96) 0%, rgba(235, 225, 243, 0.96) 100%);
	}

	.sage-card {
		background: linear-gradient(145deg, rgba(244, 248, 238, 0.96) 0%, rgba(230, 240, 215, 0.96) 100%);
	}

	.sky-card {
		background: linear-gradient(145deg, rgba(238, 244, 252, 0.96) 0%, rgba(220, 234, 250, 0.96) 100%);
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
		color: #6f6255;
	}

	.tmp-user-panel {
		height: 74vh;
		padding: 28rpx 28rpx 0;
		padding-bottom: calc(34rpx + constant(safe-area-inset-bottom));
		padding-bottom: calc(34rpx + env(safe-area-inset-bottom));
		border-radius: 32rpx 32rpx 0 0;
		background: linear-gradient(180deg, #fffaf4 0%, #fff 100%);
		display: flex;
		flex-direction: column;
		gap: 24rpx;
	}

	.tmp-user-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 16rpx;
	}

	.tmp-user-header-actions {
		display: flex;
		align-items: center;
		gap: 14rpx;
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
		width: 44rpx;
		height: 44rpx;
		border-radius: 12rpx;
		background: rgba(95, 46, 24, 0.08);
		display: flex;
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.tmp-user-detail-copy-icon {
		width: 24rpx;
		height: 24rpx;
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
