<template>
	<view class="org-page">
		<view class="hero-card">
			<text class="hero-kicker">ORGANIZATION</text>
			<text class="hero-title">组织关系</text>
			<text class="hero-desc">查询组织、新建组织、查看我的组织和收藏组织，都从这里进入。</text>
		</view>

		<view class="action-grid">
			<view class="action-card warm" @click="openDialog('search')">
				<text class="action-title">查询组织</text>
				<text class="action-desc">搜索组织并查看关系树、组织历程。</text>
			</view>
			<view class="action-card deep" @click="openDialog('create')">
				<text class="action-title">新建组织</text>
				<text class="action-desc">创建组织并设置创始人、组织标签成员角色和成立时间</text>
			</view>
			<view class="action-card paper" @click="openDialog('mine')">
				<text class="action-title">我的组织</text>
				<text class="action-desc">查看我创建的组织和已加入的组织。</text>
			</view>
			<view class="action-card accent" @click="openDialog('favorite')">
				<text class="action-title">收藏组织</text>
				<text class="action-desc">查看已收藏组织并快速进入关系树或历程。</text>
			</view>
		</view>

		<view v-if="activeDialog" class="dialog-mask" @click="closeDialog">
			<view class="dialog-panel" :class="`dialog-panel-${activeDialog}`" @click.stop>
				<view class="dialog-head">
					<view>
						<text class="dialog-title">{{ dialogTitleMap[activeDialog] }}</text>
						<text class="dialog-subtitle">{{ dialogSubtitleMap[activeDialog] }}</text>
					</view>
					<view class="dialog-close" @click="closeDialog">×</view>
				</view>

				<template v-if="activeDialog === 'search'">
					<view class="search-bar">
						<input v-model="searchKeyword" class="search-input" type="text" confirm-type="search" placeholder="输入组织名称或组织 ID" @confirm="handleSearch" />
						<view class="search-btn" @click="handleSearch">搜索</view>
					</view>
					<scroll-view class="dialog-scroll" scroll-y>
						<view class="result-summary-bar">
							<text class="result-summary-title">组织结果</text>
							<text class="result-summary-meta">{{ searching ? '查询中' : `${searchList.length} 条结果` }}</text>
						</view>
						<view v-if="searching" class="empty-box">正在查询组织...</view>
						<view v-else-if="searchList.length" class="result-list">
							<view v-for="item in searchList" :key="item.org_id" class="result-card unified-result-card" @click.stop="openOrgPreview(item)">
								<view class="result-card-top">
									<image class="result-avatar" :src="item.avatar || defaultOrgAvatar" mode="aspectFill"></image>
									<view class="result-copy-block">
									<view class="result-copy-head">
									<text class="result-name">{{ item.org_name || '未命名组织' }}</text>
										<view class="favorite-icon-btn" @click.stop="toggleFavorite(item)">
											<uni-icons :type="item.is_favorite ? 'star-filled' : 'star'" size="22" :color="item.is_favorite ? '#c5842b' : '#9c7f65'"></uni-icons>
										</view>
									</view>
									<view v-if="item.label && item.label.length" class="result-tag-list">
										<view v-for="tag in item.label" :key="tag" class="result-tag-chip warm-chip">
											<text class="result-tag-text">{{ tag }}</text>
										</view>
									</view>
									<text v-else class="result-desc">暂无组织标签</text>
								</view>
							</view>
								<view class="result-actions unified-actions action-count-2">
								<view class="result-action-btn" @click.stop="goToTree(item.org_id)">关系树</view>
								<view class="result-action-btn secondary" @click.stop="goToCareer(item.org_id)">历程</view>
								</view>
							</view>
						</view>
						<view v-else class="empty-box">输入关键词后，组织结果会显示在这里</view>
					</scroll-view>
</template>

				<template v-else-if="activeDialog === 'create'">
					<scroll-view class="dialog-scroll" scroll-y>
						<view class="form-panel feature-panel">
							<view class="panel-head">
								<text class="panel-title">组织形象</text>
								<text class="panel-desc">上传丢个组织头像，让查询结果和关系页更容易识别</text>
							</view>
							<view class="avatar-feature-row">
								<image class="org-avatar-preview" :src="organizationAvatarPreviewUrl" mode="aspectFill"></image>
								<view class="avatar-feature-copy">
									<text class="avatar-feature-title">组织头像</text>
									<text class="avatar-feature-desc">建议使用清晰方形图，便于在列表卡片中展示</text>
									<view class="inline-btn" @click="chooseOrganizationAvatar">上传头像</view>
								</view>
							</view>
						</view>

						<view class="form-panel compact-panel">
							<text class="field-label">组织名称</text>
							<input v-model="createForm.org_name" class="text-input" type="text" maxlength="30" placeholder="请输入组织名称" />
							<text class="field-label">组织标签</text>
							<view class="tag-input-row aligned-tag-row">
								<input v-model="labelInput" class="text-input slim" type="text" maxlength="12" confirm-type="done" placeholder="输入组织标签后添加" @input="handleLabelInput" @blur="handleLabelInput" @confirm="handleAddLabel" />
								<view class="inline-btn" @click.stop="handleAddLabel">添加</view>
							</view>
							<view v-if="createForm.label.length" class="tag-list elevated-tag-list">
								<view v-for="item in createForm.label" :key="item" class="tag-chip warm-chip">
									<text class="tag-chip-text">{{ item }}</text>
									<text class="tag-chip-remove" @click="removeLabel(item)">×</text>
								</view>
							</view>
							<view v-else class="tag-empty-hint">添加后的组织标签会显示在这里，并用于组织生涯头部展示</view>
						</view>

						<view class="form-panel compact-panel founder-panel">
							<view class="panel-head founder-head">
							<text class="panel-title">创始人设置</text>
							<text class="panel-desc">确定谁作为组织根节点用户，并决定初始展示对象</text>
							</view>
							<view class="founder-choice-grid">
								<view class="choice-chip" :class="{ active: createForm.initial_user_mode === 'self' }" @click="setInitialUserMode('self')">我自己</view>
								<view class="choice-chip" :class="{ active: createForm.initial_user_mode === 'existing' }" @click="setInitialUserMode('existing')">其他用户</view>
								<view class="choice-chip" :class="{ active: createForm.initial_user_mode === 'tmp' }" @click="setInitialUserMode('tmp')">新虚拟用户</view>
							</view>
							<view v-if="createForm.initial_user_mode === 'self'" class="selected-user-box">
								<text class="selected-user-text">当前登录用户将作为组织根节点用户</text>
							</view>
							<view v-if="createForm.initial_user_mode === 'existing'" class="selected-user-box">
								<view class="selected-user-row">
									<view class="selected-user-copy">
										<text class="selected-user-title">已创始人</text>
									<text class="selected-user-text">{{ selectedInitialUserLabel || '请选择当前可管理的用户' }}</text>
									</view>
									<view class="inline-btn" @click="initialUserPickerVisible = true">选择用户</view>
								</view>
							</view>
							<view v-if="createForm.initial_user_mode === 'tmp'" class="tmp-user-box">
								<text class="selected-user-title">虚拟创始人信息</text>
								<input v-model="createForm.tmp_user_data.username" class="text-input" type="text" maxlength="20" placeholder="虚拟用户名字" />
								<view class="chip-row compact">
									<view v-for="item in tmpGenderOptions" :key="item.value" class="choice-chip small" :class="{ active: createForm.tmp_user_data.gender_index === item.value }" @click="createForm.tmp_user_data.gender_index = item.value">{{ item.label }}</view>
								</view>
								<picker mode="date" :value="createForm.tmp_user_data.birthday" @change="handleTmpBirthdayChange">
									<view class="picker-box">{{ createForm.tmp_user_data.birthday || '生日选填' }}</view>
								</picker>
							</view>
						</view>

						<view class="form-panel compact-panel">
							<text class="field-label">组织成立时间</text>
							<picker mode="date" :value="createForm.establishday" @change="handleEstablishdayChange">
								<view class="picker-box">{{ createForm.establishday || '请选择组织成立时间' }}</view>
							</picker>
						</view>

						<view class="form-panel compact-panel tag-panel">
							<view class="panel-head founder-head">
							<text class="panel-title">组织成员角色</text>
							<text class="panel-desc">用短标签维护组织内常见成员角色，例如创始人、师父、学员、顾问、成员</text>
							</view>
							<view class="tag-input-row aligned-tag-row">
								<input v-model="roleInput" class="text-input slim" type="text" maxlength="12" confirm-type="done" placeholder="输入成员角色后添加" @input="handleRoleInput" @blur="handleRoleInput" @confirm="handleAddRole" />
								<view class="inline-btn" @click.stop="handleAddRole">添加</view>
							</view>
							<view v-if="createForm.tag_options.length" class="tag-list elevated-tag-list">
								<view v-for="tag in createForm.tag_options" :key="tag" class="tag-chip">
									<text class="tag-chip-text">{{ tag }}</text>
									<text class="tag-chip-remove" @click="removeRole(tag)">×</text>
								</view>
							</view>
							<view v-else class="tag-empty-hint">添加后的组织成员角色会显示在这里，可供关系页成员标签设置使用</view>
						</view>
					</scroll-view>
					<view class="dialog-footer">
						<view class="footer-btn light" @click="closeDialog">取消</view>
						<view class="footer-btn primary" @click="handleCreate">确定创建</view>
					</view>
</template>

				<template v-else-if="activeDialog === 'mine'">
					<scroll-view class="dialog-scroll" scroll-y>
						<view class="result-summary-bar">
							<text class="result-summary-title">我的组织</text>
							<text class="result-summary-meta">{{ loadingMine ? '加载中' : `${myOrgList.length} 个组织` }}</text>
						</view>
						<view v-if="loadingMine" class="empty-box">正在加载我的组织...</view>
						<view v-else-if="myOrgList.length" class="result-list">
							<view v-for="item in myOrgList" :key="item.org_id" class="result-card unified-result-card mine-result-card" @click.stop="openOrgPreview(item)">
								<view class="result-card-top">
									<image class="result-avatar" :src="item.avatar || defaultOrgAvatar" mode="aspectFill"></image>
									<view class="result-copy-block">
									<view class="result-copy-head">
									<text class="result-name">{{ item.org_name || '未命名组织' }}</text>
									<view class="result-status-chip">{{ item.role_title || (item.is_manager ? '管理员' : '成员') }}</view>
									</view>
									<view v-if="item.label && item.label.length" class="result-tag-list">
										<view v-for="tag in item.label" :key="tag" class="result-tag-chip warm-chip">
											<text class="result-tag-text">{{ tag }}</text>
										</view>
									</view>
									<text v-else class="result-desc">暂无组织标签</text>
								</view>
							</view>
								<view class="result-actions unified-actions action-count-2 full-width-actions">
									<view class="result-action-btn" @click.stop="goToTree(item.org_id)">查看组织关系树</view>
									<view class="result-action-btn secondary" @click.stop="goToCareer(item.org_id)">查看组织生涯</view>
								</view>
							</view>
						</view>
						<view v-else class="empty-box">当前用户还没有组织记录</view>
					</scroll-view>
</template>

				<template v-else-if="activeDialog === 'favorite'">
					<scroll-view class="dialog-scroll" scroll-y>
						<view class="result-summary-bar">
							<text class="result-summary-title">收藏组织</text>
							<text class="result-summary-meta">{{ loadingFavorite ? '加载中' : `${favoriteOrgList.length} 个组织` }}</text>
						</view>
						<view v-if="loadingFavorite" class="empty-box">正在加载收藏组织...</view>
						<view v-else-if="favoriteOrgList.length" class="result-list">
							<view v-for="item in favoriteOrgList" :key="item.org_id" class="result-card unified-result-card favorite-result-card" @click.stop="openOrgPreview(item)">
								<view class="result-card-top">
									<image class="result-avatar" :src="item.avatar || defaultOrgAvatar" mode="aspectFill"></image>
									<view class="result-copy-block">
									<view class="result-copy-head">
									<text class="result-name">{{ item.org_name || '未命名组织' }}</text>
										<view class="favorite-icon-btn" @click.stop="toggleFavorite(item)">
											<uni-icons type="star-filled" size="22" color="#c5842b"></uni-icons>
										</view>
									</view>
									<view v-if="item.label && item.label.length" class="result-tag-list">
										<view v-for="tag in item.label" :key="tag" class="result-tag-chip warm-chip">
											<text class="result-tag-text">{{ tag }}</text>
										</view>
									</view>
									<text v-else class="result-desc">暂无组织标签</text>
								</view>
							</view>
								<view class="result-actions unified-actions action-count-2">
								<view class="result-action-btn" @click.stop="goToTree(item.org_id)">关系树</view>
								<view class="result-action-btn secondary" @click.stop="goToCareer(item.org_id)">历程</view>
							</view>
						</view>
						</view>
						<view v-else class="empty-box">还没有收藏任何组织</view>
					</scroll-view>
</template>
			</view>
		</view>

		<user-picker-popup
			:visible="initialUserPickerVisible"
			:title="'选择创始人'"
			:include-mode="'all'"
			:single-select="true"
			:selected-uids="selectedInitialUserUid ? [selectedInitialUserUid] : []"
			:blocked-uids="initialUserBlockedUids"
			@update:visible="initialUserPickerVisible = $event"
			@confirm="handleConfirmInitialUser"
		/>

		<OrganizationInfoDialog
			:visible="orgPreviewVisible"
			:org-data="orgPreviewData"
			:event-count="Number(orgPreviewData.event_count || 0)"
			:default-avatar="defaultOrgAvatar"
			:show-view-tree-button="true"
			:save-org-info="handleSaveOrgPreviewInfo"
			:view-career="() => goToCareer(orgPreviewData.org_id)"
			:view-tree="() => goToTree(orgPreviewData.org_id)"
			:delete-org="() => handleDeleteOrganization(orgPreviewData)"
			@close="closeOrgPreview"
		/>

		<experience-login-banner :visible="showExperienceLoginBanner" />
		<AiFloatingAssistant />
	</view>
	<ai-voice-assistant />
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import OrganizationInfoDialog from '@/pages/discover/organization/components/OrganizationInfoDialog.vue'
import { cacheOrgInfo } from '@/utils/orgCache'
import { getCachedUser, getCachedUserList } from '@/utils/userCache'
import { chooseLocalImagesForPreview } from '@/utils/upload'
import {
	requestCreateOrganization,
	requestGetOrganizationDetail,
	requestDeleteOrganization,
	requestGetMyFavoriteOrganizationList,
	requestGetMyOrganizationList,
	requestSearchOrganizationList,
	requestToggleOrganizationFavorite,
} from './adapters/organizationApi'
import { normalizeOrganizationTagOptions, saveOrganizationInfo } from './services/orgProfileEditor'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const experienceUid = APP_CONFIG.experienceUser?.uid || '100000000000'
const defaultOrgAvatar = '/static/navigationbar/profile.png'
const activeDialog = ref('')
const currentMyUid = ref('')
const searching = ref(false)
const creating = ref(false)
const loadingMine = ref(false)
const loadingFavorite = ref(false)
const initialUserPickerVisible = ref(false)
const searchKeyword = ref('')
const searchList = ref([])
const myOrgList = ref([])
const favoriteOrgList = ref([])
const orgPreviewVisible = ref(false)
const labelInput = ref('')
const roleInput = ref('')

const tmpGenderOptions = [
	{ value: 1, label: '?' },
	{ value: 2, label: '?' },
]

const dialogTitleMap = {
	search: '查询组织',
	create: '新建组织',
	mine: '我的组织',
	favorite: '收藏组织',
}

const dialogSubtitleMap = {
	search: '搜索后可查看关系树、组织历程并收藏组织',
	create: '填写组织标签、成员角色与创始人后立即创建组织并写入数据库',
	mine: '显示当前用户创建或已加入的组',
	favorite: '显示当前用户收藏过的组织',
}

const createForm = reactive({
	org_name: '',
	avatar: '',
	avatarLocalPath: '',
	avatarFileName: '',
	initial_user_mode: 'self',
	initial_user_uid: '',
	tmp_user_data: {
		username: '',
		gender_index: 0,
		birthday: '',
	},
	establishday: '',
	label: [],
	tag_options: [],
})

const showExperienceLoginBanner = computed(() => String(currentMyUid.value || '').trim() === String(experienceUid || '').trim())
const organizationAvatarPreviewUrl = computed(() => String(createForm.avatarLocalPath || createForm.avatar || defaultOrgAvatar).trim() || defaultOrgAvatar)
const selectedInitialUserUid = computed(() => String(createForm.initial_user_uid || '').trim())
const manageableUidSet = computed(() => {
	const safeCurrentUid = String(currentMyUid.value || '').trim()
	const uidSet = new Set([safeCurrentUid])
	getCachedUserList().forEach(userItem => {
		const targetUid = String(userItem.uid || '').trim()
		const manageUids = Array.isArray(userItem.manage_uids) ? userItem.manage_uids.map(uid => String(uid || '').trim()) : []
		if (targetUid && manageUids.includes(safeCurrentUid)) {
			uidSet.add(targetUid)
		}
	})
	return uidSet
})
const initialUserBlockedUids = computed(() => getCachedUserList().map(item => String(item.uid || '').trim()).filter(uid => uid && !manageableUidSet.value.has(uid)))
const selectedInitialUserLabel = computed(() => {
	const safeUid = selectedInitialUserUid.value
	if (!safeUid) {
		return ''
	}
	const cachedUser = getCachedUser(safeUid) || {}
	return `${String(cachedUser.nickname || cachedUser.username || safeUid).trim()}（${safeUid}）`
})
const orgPreviewData = reactive({
	org_id: '',
	org_name: '',
	avatar: '',
	label: [],
	establishday: '',
	is_dissolved: false,
	dissolved_at: '',
	tag_options: [],
	can_delete: false,
	member_count: 0,
	event_count: 0,
	is_manager: false,
})

function syncCurrentUid() {
	currentMyUid.value = String(uni.getStorageSync('myUid') || '').trim()
}

function resetCreateForm() {
	createForm.org_name = ''
	createForm.avatar = ''
	createForm.avatarLocalPath = ''
	createForm.avatarFileName = ''
	createForm.initial_user_mode = 'self'
	createForm.initial_user_uid = ''
	createForm.tmp_user_data = { username: '', gender_index: 0, birthday: '' }
	createForm.establishday = ''
	createForm.label = []
	createForm.tag_options = []
	labelInput.value = ''
	roleInput.value = ''
}

function openDialog(type) {
	if (type === 'search') {
		searchKeyword.value = ''
		searchList.value = []
		searching.value = false
	}
	activeDialog.value = type
	if (type === 'mine') {
		loadMyOrganizations()
	}
	if (type === 'favorite') {
		loadFavoriteOrganizations()
	}
	if (type === 'create') {
		resetCreateForm()
	}
}

function closeDialog() {
	activeDialog.value = ''
}

function normalizeOrgPreviewData(item = {}) {
	return {
		org_id: String(item.org_id || '').trim(),
		org_name: String(item.org_name || '').trim(),
		avatar: String(item.avatar || '').trim(),
		label: Array.isArray(item.label) ? item.label.map(tag => String(tag || '').trim()).filter(Boolean) : [],
		establishday: String(item.establishday || '').trim(),
		is_dissolved: Boolean(item.is_dissolved),
		dissolved_at: String(item.dissolved_at || '').trim(),
		tag_options: Array.isArray(item.tag_options) ? item.tag_options.map(tag => String(tag || '').trim()).filter(Boolean) : [],
		can_delete: Boolean(item.can_delete),
		member_count: Number(item.member_count || 0),
		event_count: Number(item.event_count || 0),
		is_manager: Boolean(item.is_manager),
	}
}

async function openOrgPreview(item = {}) {
	Object.assign(orgPreviewData, normalizeOrgPreviewData(item))
	orgPreviewVisible.value = true
	const orgId = String(item.org_id || '').trim()
	if (!orgId) {
		return
	}
	const detailResponse = await requestGetOrganizationDetail(orgId)
	if (detailResponse?.code === 200) {
		const detailOrg = detailResponse.data?.org_profile || {}
		Object.assign(orgPreviewData, {
			...normalizeOrgPreviewData(detailOrg),
			member_count: Number(detailOrg.member_count || orgPreviewData.member_count || 0),
			event_count: Number(detailResponse.data?.event_count || detailOrg.event_count || orgPreviewData.event_count || 0),
			can_delete: Boolean(detailOrg.can_delete ?? orgPreviewData.can_delete),
		})
	}
}

function closeOrgPreview() {
	orgPreviewVisible.value = false
}

function applyOrgProfileToLists(nextOrgProfile = {}) {
	const safeOrgId = String(nextOrgProfile.org_id || '').trim()
	if (!safeOrgId) {
		return
	}
	searchList.value = searchList.value.map(item => String(item.org_id || '').trim() === safeOrgId ? { ...item, ...nextOrgProfile } : item)
	myOrgList.value = myOrgList.value.map(item => String(item.org_id || '').trim() === safeOrgId ? { ...item, ...nextOrgProfile } : item)
	favoriteOrgList.value = favoriteOrgList.value.map(item => String(item.org_id || '').trim() === safeOrgId ? { ...item, ...nextOrgProfile } : item)
}

async function handleSaveOrgPreviewInfo(draft = {}) {
	const orgId = String(orgPreviewData.org_id || '').trim()
	if (!orgId) {
		return false
	}
	const saveResult = await saveOrganizationInfo({
		orgId,
		currentUid: currentMyUid.value,
		draft,
	})
	if (!saveResult.success) {
		uni.showToast({ title: saveResult.message || '保存组织信息失败', icon: 'none' })
		return false
	}
	if (saveResult.orgProfile?.org_id) {
		cacheOrgInfo(saveResult.orgProfile.org_id, saveResult.orgProfile)
		Object.assign(orgPreviewData, {
			...normalizeOrgPreviewData({ ...orgPreviewData, ...saveResult.orgProfile }),
			event_count: Number(orgPreviewData.event_count || 0),
		})
		applyOrgProfileToLists(saveResult.orgProfile)
	}
	uni.showToast({ title: '保存成功', icon: 'success' })
	return true
}

function setInitialUserMode(mode) {
	createForm.initial_user_mode = String(mode || 'self').trim() || 'self'
	if (createForm.initial_user_mode !== 'existing') {
		createForm.initial_user_uid = ''
	}
}

function handleConfirmInitialUser(uidList = []) {
	createForm.initial_user_uid = String((uidList || [])[0] || '').trim()
}

function handleTmpBirthdayChange(event) {
	createForm.tmp_user_data.birthday = String(event?.detail?.value || '').trim()
}

function handleEstablishdayChange(event) {
	createForm.establishday = String(event?.detail?.value || '').trim()
}

function handleAddLabel() {
	const safeTag = String(labelInput.value || '').trim()
	if (!safeTag) {
		uni.showToast({ title: '请输入组织标识', icon: 'none' })
		return
	}
	if (createForm.label.includes(safeTag)) {
		labelInput.value = ''
		return
	}
	createForm.label = normalizeOrganizationTagOptions([...(createForm.label || []), safeTag])
	labelInput.value = ''
}

function handleLabelInput(event) {
	labelInput.value = String(event?.detail?.value || event?.target?.value || '')
}

function removeLabel(tag) {
	const safeTag = String(tag || '').trim()
	createForm.label = createForm.label.filter(item => item !== safeTag)
}

function handleAddRole() {
	const safeTag = String(roleInput.value || '').trim()
	if (!safeTag) {
		uni.showToast({ title: '请输入成员角色', icon: 'none' })
		return
	}
	if (createForm.tag_options.includes(safeTag)) {
		roleInput.value = ''
		return
	}
	createForm.tag_options = normalizeOrganizationTagOptions([...createForm.tag_options, safeTag])
	roleInput.value = ''
}

function handleRoleInput(event) {
	roleInput.value = String(event?.detail?.value || event?.target?.value || '')
}

function removeRole(tag) {
	const safeTag = String(tag || '').trim()
	createForm.tag_options = createForm.tag_options.filter(item => item !== safeTag)
}

async function chooseOrganizationAvatar() {
	if (!currentMyUid.value) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	const chooseResult = await chooseLocalImagesForPreview({
		count: 1,
		maxFileSizeBytes: 5 * 1024 * 1024,
		maxFileSizeMessage: '头像不能超过5M',
	})
	if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
		return
	}
	createForm.avatarLocalPath = String(chooseResult.data[0]?.filePath || '').trim()
	createForm.avatarFileName = String(chooseResult.data[0]?.fileName || '').trim()
	createForm.avatar = ''
}

async function handleSearch() {
	const keyword = String(searchKeyword.value || '').trim()
	if (!keyword) {
		uni.showToast({ title: '请输入搜索内容', icon: 'none' })
		return
	}
	searching.value = true
	try {
		const response = await requestSearchOrganizationList(keyword)
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '搜索失败', icon: 'none' })
			searchList.value = []
			return
		}
		searchList.value = (response.data?.list || []).map(item => ({
			...item,
			is_favorite: !!item.is_favorite,
		}))
		searchList.value.forEach(item => {
			cacheOrgInfo(item.org_id, item)
		})
	} finally {
		searching.value = false
	}
}

async function loadMyOrganizations() {
	loadingMine.value = true
	try {
		const response = await requestGetMyOrganizationList()
		myOrgList.value = response?.code === 200 ? (response.data?.list || []) : []
		myOrgList.value.forEach(item => {
			cacheOrgInfo(item.org_id, item)
		})
	} finally {
		loadingMine.value = false
	}
}

async function loadFavoriteOrganizations() {
	loadingFavorite.value = true
	try {
		const response = await requestGetMyFavoriteOrganizationList()
		favoriteOrgList.value = response?.code === 200 ? (response.data?.list || []) : []
		favoriteOrgList.value.forEach(item => {
			cacheOrgInfo(item.org_id, item)
		})
	} finally {
		loadingFavorite.value = false
	}
}

async function toggleFavorite(item = {}) {
	const orgId = String(item.org_id || '').trim()
	if (!orgId) {
		return
	}
	const response = await requestToggleOrganizationFavorite(orgId)
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '操作失败', icon: 'none' })
		return
	}
	const nextFavorited = !!response.data?.favorited
	searchList.value = searchList.value.map(searchItem => String(searchItem.org_id || '').trim() === orgId ? { ...searchItem, is_favorite: nextFavorited, favorite_count: Number(response.data?.favorite_count || 0) } : searchItem)
	if (activeDialog.value === 'favorite') {
		await loadFavoriteOrganizations()
	}
	uni.showToast({ title: nextFavorited ? '已收藏' : '已取消收藏', icon: 'success' })
}

async function handleDeleteOrganization(item = {}) {
	const orgId = String(item.org_id || '').trim()
	if (!orgId) {
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '删除组织',
			content: '删除后会清空该组织的组织关系、组织生涯组织事件和组织头像，且不可恢复，是否继续？',
			success: res => resolve(!!res.confirm),
			fail: () => resolve(false),
		})
	})
	if (!confirmResult) {
		return
	}
	const response = await requestDeleteOrganization(orgId)
	if (response?.code !== 200) {
		uni.showToast({ title: response?.message || '删除组织失败', icon: 'none' })
		return
	}
	uni.showToast({ title: '删除组织成功', icon: 'success' })
	await loadMyOrganizations()
	await loadFavoriteOrganizations()
	searchList.value = searchList.value.filter(searchItem => String(searchItem.org_id || '').trim() !== orgId)
}

function normalizeCreatePayload() {
	return {
		org_name: String(createForm.org_name || '').trim(),
		avatar: String(createForm.avatar || '').trim(),
		avatar_local_path: String(createForm.avatarLocalPath || '').trim(),
		avatar_file_name: String(createForm.avatarFileName || '').trim(),
		initial_user_mode: String(createForm.initial_user_mode || 'self').trim() || 'self',
		initial_user_uid: String(createForm.initial_user_uid || '').trim(),
		tmp_user_data: {
			username: String(createForm.tmp_user_data.username || '').trim(),
			gender_index: Number(createForm.tmp_user_data.gender_index || 0),
			birthday: String(createForm.tmp_user_data.birthday || '').trim(),
		},
		establishday: String(createForm.establishday || '').trim(),
		label: normalizeOrganizationTagOptions(createForm.label),
		tag_options: normalizeOrganizationTagOptions(createForm.tag_options),
	}
}

async function handleCreate() {
	if (creating.value) {
		return
	}
	const payload = normalizeCreatePayload()
	if (!payload.org_name) {
		uni.showToast({ title: '请输入组织名称', icon: 'none' })
		return
	}
	if (payload.initial_user_mode === 'existing' && !payload.initial_user_uid) {
		uni.showToast({ title: '请选择创始人', icon: 'none' })
		return
	}
	if (payload.initial_user_mode === 'tmp' && !payload.tmp_user_data.username) {
		uni.showToast({ title: '请输入虚拟用户名字', icon: 'none' })
		return
	}
	creating.value = true
	try {
		const response = await requestCreateOrganization(payload)
		if (response?.code !== 200) {
			uni.showToast({ title: response?.message || '创建失败', icon: 'none' })
			return
		}
		const newOrgId = String(response.data?.org_id || '').trim()
		if (newOrgId) {
			const saveInfoResult = await saveOrganizationInfo({
				orgId: newOrgId,
				currentUid: currentMyUid.value,
				draft: {
					avatarLocalPath: payload.avatar_local_path,
					avatarFileName: payload.avatar_file_name,
				},
			})
			if (!saveInfoResult.success) {
				uni.showToast({ title: saveInfoResult.message || '组织头像上传失败', icon: 'none' })
				return
			}
		}
		uni.showToast({ title: '创建成功', icon: 'success' })
		await loadMyOrganizations()
		closeDialog()
		if (newOrgId) {
			setTimeout(() => {
				goToTree(newOrgId)
			}, 300)
		}
	} finally {
		creating.value = false
	}
}

function goToTree(orgId) {
	const safeOrgId = String(orgId || '').trim()
	if (!safeOrgId) {
		return
	}
	uni.navigateTo({ url: `/pages/discover/organization/tree/index?org_id=${safeOrgId}` })
}

function goToCareer(orgId) {
	const safeOrgId = String(orgId || '').trim()
	if (!safeOrgId) {
		return
	}
	uni.navigateTo({ url: `/pages/career/careerDetail?type=organization&org_id=${safeOrgId}` })
}

onLoad(() => {
	syncCurrentUid()
	loadMyOrganizations()
	loadFavoriteOrganizations()
})

onShow(() => {
	syncCurrentUid()
	if (activeDialog.value === 'mine') {
		loadMyOrganizations()
	}
	if (activeDialog.value === 'favorite') {
		loadFavoriteOrganizations()
	}
})
</script>

<style scoped>
.org-page {
	min-height: 100vh;
	padding: 28rpx 24rpx 40rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top left, rgba(232, 198, 128, 0.22), transparent 32%),
		linear-gradient(180deg, #f7efe2 0%, #efe3d1 100%);
}

.hero-card {
	padding: 34rpx 30rpx;
	border-radius: 34rpx;
	background: linear-gradient(135deg, rgba(255, 250, 241, 0.96) 0%, rgba(247, 234, 210, 0.98) 100%);
	box-shadow: 0 18rpx 44rpx rgba(84, 50, 31, 0.08);
	border: 2rpx solid rgba(154, 118, 72, 0.08);
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.hero-kicker {
	font-size: 22rpx;
	letter-spacing: 6rpx;
	color: #9b7a50;
}

.hero-title {
	font-size: 50rpx;
	font-weight: 700;
	color: #59311e;
}

.hero-desc {
	font-size: 25rpx;
	line-height: 1.8;
	color: #7d6957;
}

.action-grid {
	margin-top: 28rpx;
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 20rpx;
}

.action-card {
	min-height: 240rpx;
	padding: 28rpx 24rpx;
	border-radius: 30rpx;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	justify-content: space-between;
	gap: 14rpx;
	box-shadow: 0 14rpx 34rpx rgba(90, 55, 35, 0.08);
	border: 2rpx solid rgba(255, 255, 255, 0.22);
}

.action-card.warm {
	background: linear-gradient(155deg, #fff4d7 0%, #f4ddb1 100%);
}

.action-card.deep {
	background: linear-gradient(155deg, #6c4b39 0%, #3f2a22 100%);
}

.action-card.paper {
	background: linear-gradient(155deg, #fffdf7 0%, #efe5d7 100%);
}

.action-card.accent {
	background: linear-gradient(155deg, #e5f0eb 0%, #c9ddd3 100%);
}

.action-title {
	font-size: 34rpx;
	font-weight: 700;
	color: #5a321d;
}

.action-card.deep .action-title,
.action-card.deep .action-desc {
	color: #fff7ef;
}

.action-desc {
	font-size: 24rpx;
	line-height: 1.7;
	color: #715f52;
}

.dialog-mask {
	position: fixed;
	inset: 0;
	z-index: 90;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 28rpx 24rpx;
	background: rgba(48, 29, 21, 0.32);
}

.dialog-panel {
	width: 100%;
	max-width: 690rpx;
	height: 88vh;
	max-height: 88vh;
	padding: 28rpx 24rpx 24rpx;
	border-radius: 34rpx;
	background: linear-gradient(180deg, rgba(255, 251, 245, 0.99) 0%, rgba(245, 237, 224, 0.99) 100%);
	box-shadow: 0 20rpx 54rpx rgba(56, 34, 24, 0.18);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.dialog-head {
	display: flex;
	justify-content: space-between;
	gap: 16rpx;
	align-items: flex-start;
}

.dialog-title {
	display: block;
	font-size: 36rpx;
	font-weight: 700;
	color: #56311e;
}

.dialog-subtitle {
	display: block;
	margin-top: 8rpx;
	font-size: 23rpx;
	line-height: 1.7;
	color: #8a7664;
}

.dialog-close {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: #8a4b2a;
	flex-shrink: 0;
}

.dialog-scroll {
	flex: 1;
	min-height: 0;
	height: calc(88vh - 200rpx);
	max-height: calc(88vh - 200rpx);
	padding-right: 4rpx;
}

.search-bar,
.tag-input-row,
.avatar-row,
.result-actions,
.dialog-footer,
.chip-row {
	display: flex;
	gap: 14rpx;
	align-items: center;
}

.chip-row {
	flex-wrap: wrap;
}

.chip-row.compact {
	gap: 12rpx;
}


.picker-box {
	width: 100%;
	padding: 22rpx 24rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	background: rgba(255, 255, 255, 0.84);
	font-size: 26rpx;
	color: #5c4436;
	box-sizing: border-box;
	box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.68);
}

.search-input,
.text-input {
	display: block;
	width: auto;
	max-width: 100%;
	min-height: 82rpx;
	height: 82rpx;
	padding: 0 24rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	background: rgba(255, 255, 255, 0.84);
	font-size: 26rpx;
	line-height: 82rpx;
	color: #5c4436;
	align-self: stretch;
}

.text-area {
	display: block;
	width: auto;
	max-width: 100%;
	min-height: 170rpx;
	padding: 22rpx 24rpx;
	border-radius: 22rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	background: rgba(255, 255, 255, 0.84);
	font-size: 26rpx;
	line-height: 1.7;
	color: #5c4436;
	align-self: stretch;
}

.search-bar .search-input {
	flex: 1;
	width: 0;
	min-width: 0;
}

.text-input.slim {
	min-height: 74rpx;
	height: 74rpx;
	line-height: 74rpx;
}

.search-input::placeholder,
.text-input::placeholder,
.text-area::placeholder {
	color: #ab9480;
}

.search-btn,
.inline-btn,
.footer-btn,
.result-action-btn {
	flex-shrink: 0;
	padding: 0 24rpx;
	min-height: 74rpx;
	min-width: 132rpx;
	border-radius: 22rpx;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	box-sizing: border-box;
	font-size: 24rpx;
	font-weight: 600;
}

.search-btn,
.footer-btn.primary,
.inline-btn,
.result-action-btn {
	background: linear-gradient(135deg, #8f6b42 0%, #6d4d36 100%);
	color: #fff;
}

.result-action-btn.secondary,
.footer-btn.light {
	background: rgba(138, 75, 42, 0.08);
	color: #724929;
}

.result-action-btn.danger {
	background: linear-gradient(180deg, rgba(196, 83, 60, 0.16) 0%, rgba(176, 56, 32, 0.1) 100%);
	border: 2rpx solid rgba(176, 56, 32, 0.12);
	color: #b03820;
}

.empty-box {
	padding: 80rpx 24rpx;
	text-align: center;
	font-size: 26rpx;
	line-height: 1.7;
	color: #8d7967;
}

.result-list,
.form-section {
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.form-panel {
	margin-bottom: 22rpx;
	padding: 24rpx;
	border-radius: 28rpx;
	background: rgba(255, 255, 255, 0.72);
	border: 2rpx solid rgba(138, 75, 42, 0.07);
	box-shadow: 0 12rpx 28rpx rgba(95, 57, 34, 0.05);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.feature-panel {
	background: linear-gradient(180deg, rgba(255, 252, 247, 0.92) 0%, rgba(247, 239, 225, 0.92) 100%);
}

.compact-panel {
	gap: 14rpx;
}

.panel-head {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.panel-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #59321f;
}

.panel-desc {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8b7563;
}

.form-section {
	margin-bottom: 22rpx;
}

.field-label {
	font-size: 26rpx;
	font-weight: 700;
	color: #5a321d;
}

.result-card,
.selected-user-box,
.tmp-user-box {
	padding: 20rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.74);
	border: 2rpx solid rgba(138, 75, 42, 0.07);
	box-shadow: 0 10rpx 26rpx rgba(95, 57, 34, 0.05);
	box-sizing: border-box;
}

.result-card {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.unified-result-card {
	gap: 16rpx;
	padding: 22rpx;
}

.result-card-top {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
}

.result-copy-block {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.result-copy-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 12rpx;
}

.unified-actions {
	padding-top: 2rpx;
}

.result-actions {
	display: grid;
	gap: 14rpx;
	align-items: stretch;
}

.result-actions.action-count-2 {
	grid-template-columns: repeat(2, minmax(0, 1fr));
}

.result-actions.action-count-3 {
	grid-template-columns: repeat(3, minmax(0, 1fr));
}

.result-action-btn {
	width: 100%;
	min-width: 0;
	padding: 0 14rpx;
	justify-content: center;
	text-align: center;
	line-height: 1.35;
	box-shadow: 0 10rpx 22rpx rgba(95, 57, 34, 0.08);
	font-size: 22rpx;
	min-height: 72rpx;
}

.result-action-btn.secondary {
	border: 2rpx solid rgba(138, 75, 42, 0.1);
	box-shadow: none;
}

.result-action-btn.danger {
	box-shadow: none;
}

.result-summary-bar {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 8rpx 4rpx 18rpx;
}

.result-summary-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5a321d;
}

.result-summary-meta {
	font-size: 22rpx;
	color: #8d7967;
}

.result-card + .result-card {
	margin-top: 4rpx;
}

.result-avatar,
.org-avatar-preview {
	width: 96rpx;
	height: 96rpx;
	border-radius: 24rpx;
	background: #eadcc9;
	flex-shrink: 0;
}

.org-avatar-preview {
	width: 120rpx;
	height: 120rpx;
	border-radius: 28rpx;
}

.result-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.result-status-chip {
	padding: 10rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(111, 77, 54, 0.09);
	font-size: 21rpx;
	line-height: 1;
	color: #6d4d36;
	flex-shrink: 0;
}

.result-name {
	font-size: 28rpx;
	font-weight: 700;
	color: #5a321d;
	line-height: 1.4;
	word-break: break-all;
	flex: 1;
	min-width: 0;
}

.result-desc,
.selected-user-text,
.tag-chip-text {
	font-size: 22rpx;
	line-height: 1.6;
	color: #7a6757;
}

.result-desc {
	display: -webkit-box;
	overflow: hidden;
	-webkit-box-orient: vertical;
	-webkit-line-clamp: 3;
}

.result-tag-list {
	display: flex;
	flex-wrap: wrap;
	gap: 10rpx;
}

.result-tag-chip {
	padding: 10rpx 18rpx;
	border-radius: 999rpx;
	display: inline-flex;
	align-items: center;
	box-sizing: border-box;
}

.result-tag-text {
	font-size: 22rpx;
	line-height: 1.4;
	font-weight: 600;
}

.favorite-icon-btn {
	width: 68rpx;
	height: 68rpx;
	border-radius: 20rpx;
	background: linear-gradient(180deg, rgba(255, 247, 220, 0.96) 0%, rgba(244, 228, 185, 0.96) 100%);
	border: 2rpx solid rgba(197, 132, 43, 0.12);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.choice-chip,
.tag-chip {
	padding: 14rpx 22rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	color: #6e4a33;
	font-size: 23rpx;
	line-height: 1;
	display: inline-flex;
	align-items: center;
	gap: 10rpx;
}

.choice-chip.active {
	background: linear-gradient(135deg, #8f6b42 0%, #6d4d36 100%);
	color: #fff;
}

.warm-chip {
	background: rgba(193, 136, 61, 0.16);
	color: #8a5133;
	border: 2rpx solid rgba(193, 136, 61, 0.18);
}

.choice-chip.small {
	padding: 12rpx 18rpx;
	font-size: 22rpx;
}

.selected-user-box,
.tmp-user-box {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.founder-panel {
	gap: 18rpx;
}

.founder-head {
	padding-bottom: 4rpx;
}

.founder-choice-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 12rpx;
	align-items: stretch;
}

.founder-choice-grid .choice-chip {
	justify-content: center;
	text-align: center;
	min-height: 78rpx;
	padding: 0 12rpx;
	min-width: 0;
	white-space: nowrap;
	font-size: 22rpx;
}

.selected-user-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.selected-user-row .inline-btn {
	min-width: 144rpx;
}

.selected-user-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.selected-user-title,
.avatar-feature-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #5a321d;
}

.avatar-feature-row {
	display: flex;
	align-items: center;
	gap: 22rpx;
}

.avatar-feature-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.avatar-feature-desc,
.tag-empty-hint {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8d7967;
}

.aligned-tag-row {
	align-items: center;
}

.tag-panel {
	gap: 16rpx;
}

.elevated-tag-list {
	padding-top: 4rpx;
}

.tmp-user-box {
	padding-top: 18rpx;
	padding-bottom: 18rpx;
	background: linear-gradient(180deg, rgba(255, 253, 248, 0.9) 0%, rgba(248, 241, 230, 0.9) 100%);
}

.tag-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.tag-chip-remove {
	font-size: 24rpx;
	color: #8a4b2a;
}

.dialog-footer {
	justify-content: flex-end;
	padding-top: 6rpx;
	border-top: 2rpx solid rgba(138, 75, 42, 0.06);
}

.footer-btn {
	min-width: 176rpx;
}

.preview-mask {
	z-index: 120;
}

.org-preview-dialog {
	width: 680rpx;
	max-width: calc(100vw - 56rpx);
	max-height: 82vh;
	padding: 26rpx;
	border-radius: 30rpx;
	background: linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 239, 226, 0.99) 100%);
	box-shadow: 0 24rpx 58rpx rgba(58, 33, 21, 0.16);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.org-preview-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 20rpx;
}

.org-preview-scroll {
	max-height: 58vh;
	min-height: 0;
}

.org-preview-hero {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
	padding: 18rpx 0 24rpx;
}

.org-preview-avatar {
	width: 132rpx;
	height: 132rpx;
	border-radius: 28rpx;
	background: #eadcc9;
	box-shadow: 0 14rpx 28rpx rgba(95, 54, 33, 0.12);
}

.org-preview-name {
	font-size: 34rpx;
	font-weight: 700;
	line-height: 1.4;
	color: #5f3621;
	text-align: center;
}

.org-preview-grid {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 18rpx;
}

.org-preview-card {
	padding: 22rpx;
	border-radius: 22rpx;
	background: rgba(255, 255, 255, 0.72);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.org-preview-card.wide {
	grid-column: span 2;
}

.org-preview-card.compact-card {
	padding: 18rpx 20rpx;
	gap: 8rpx;
}

.org-preview-label {
	font-size: 22rpx;
	font-weight: 700;
	color: #7a5b3f;
	line-height: 1.5;
}

.org-preview-value {
	font-size: 24rpx;
	line-height: 1.7;
	color: #5f3621;
	word-break: break-all;
}

.org-preview-tag-list {
	display: flex;
	flex-wrap: wrap;
	gap: 10rpx;
}

.org-preview-tag-chip {
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: rgba(201, 132, 43, 0.12);
}

.org-preview-tag-chip.role-chip {
	background: rgba(95, 54, 33, 0.10);
}

.org-preview-tag-text {
	font-size: 22rpx;
	line-height: 1.4;
	color: #8a4b2a;
}

.org-preview-footer {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 18rpx;
	padding-top: 6rpx;
}

.org-preview-danger-zone {
	padding-top: 8rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.org-preview-danger-tip {
	font-size: 22rpx;
	line-height: 1.8;
	color: #9a9188;
}

.org-preview-delete-btn {
	width: 100%;
	justify-content: center;
}

.full-width-actions {
	grid-template-columns: repeat(2, minmax(0, 1fr));
}

.footer-btn.danger,
.result-action-btn.danger {
	background: linear-gradient(135deg, #b91c1c 0%, #ef4444 100%);
	color: #fff;
	border-color: transparent;
}

@media (max-width: 768px) {
	.action-grid {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}
	.dialog-panel {
		height: 90vh;
		max-height: 90vh;
	}
	.dialog-scroll {
		height: calc(90vh - 200rpx);
		max-height: calc(90vh - 200rpx);
	}
	.search-bar,
	.tag-input-row,
	.avatar-row {
		align-items: stretch;
	}
	.selected-user-row,
	.avatar-feature-row {
		flex-direction: column;
		align-items: stretch;
	}
}
</style>
