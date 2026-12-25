<template>
	<view v-if="visible" class="org-form-mask" :class="{ standalone }" @click="!standalone && handleClose()">
		<view class="org-form-dialog" @click.stop>
			<view class="org-form-head" v-if="!standalone">
				<text class="org-form-title vus-fs-14 vus-fw-700">{{ mode === 'edit' ? '编辑组织信息' : '新建组织' }}</text>
				<text class="org-form-close" @click="handleClose">×</text>
			</view>

			<scroll-view scroll-y class="org-form-body" show-scrollbar="false" enhanced>
				<view v-if="loadingDetail" class="org-form-status">
					<text class="vus-fs-12">正在加载组织信息...</text>
				</view>
				<view v-else>
					<view v-if="standalone" class="org-intro">建立组织档案</view>
					<!-- 组织头像 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织头像</text>
						</view>
						<view class="org-form-avatar-row" @click="chooseAvatar">
							<image class="org-form-avatar" :src="avatarDisplay" mode="aspectFill"></image>
							<view class="org-form-avatar-action">
								<text class="vus-fs-12 vus-fw-600">{{ form.avatar || avatarLocalPath ? '更换头像' : '上传头像' }}</text>
								<text class="org-form-desc vus-fs-10">可不上传，使用默认头像</text>
							</view>
						</view>
					</view>

					<!-- 组织名称 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织名称</text>
							<text class="org-form-count vus-fs-10">{{ form.org_name.length }}/30</text>
						</view>
						<input
							class="org-form-input"
							maxlength="30"
							placeholder="给组织起个名字"
							placeholder-class="org-form-placeholder"
							:value="form.org_name"
							@input="onOrgNameInput"
						/>
					</view>

					<!-- 组织简介 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织简介</text>
							<text class="org-form-count vus-fs-10">{{ form.introduction.length }}/200</text>
						</view>
						<textarea
							class="org-form-textarea"
							maxlength="200"
							placeholder="一句话描述这个组织是做什么的"
							placeholder-class="org-form-placeholder"
							:value="form.introduction"
							@input="onIntroductionInput"
						/>
					</view>

					<!-- 组织标签 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织标签</text>
							<text class="org-form-count vus-fs-10">{{ form.label.length }}/5</text>
						</view>
						<view class="org-form-chip-grid">
							<view v-for="(label, index) in form.label" :key="index" class="org-form-chip">
								<text class="vus-fs-10">{{ label }}</text>
								<text class="org-form-chip-remove" @click="removeLabel(index)">×</text>
							</view>
							<view v-if="form.label.length < 5" class="org-form-chip-add" @click="addLabel">
								<text class="vus-fs-10">+ 添加</text>
							</view>
						</view>
						<input
							v-if="labelInputVisible"
							class="org-form-input"
							placeholder="输入标签后回车确认"
							placeholder-class="org-form-placeholder"
							:value="labelDraft"
							:adjust-position="false"
							:focus="labelInputVisible"
							@confirm="confirmLabelInput"
							@blur="cancelLabelInput"
						/>
					</view>

					<!-- 成立日期 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">成立日期</text>
						</view>
						<HistoryDatePicker
							:model-value="form.establishday"
							:max="maxDate"
							:allow-b-c="true"
							title="选择成立日期"
							@change="onEstablishdayChange"
						>
							<view class="org-form-selector">
								<view>
									<text class="vus-fs-12 vus-fw-600">{{ form.establishday ? formatHistoryDate(form.establishday) : '请选择成立日期' }}</text>
									<text class="org-form-desc vus-fs-10" style="margin-top: 4rpx; display: block;">留空时使用创建当天</text>
								</view>
								<text class="org-form-arrow">›</text>
							</view>
						</HistoryDatePicker>
					</view>

					<!-- 成员角色选项 -->
					<view class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">成员角色选项</text>
							<text class="org-form-count vus-fs-10">{{ form.tag_options.length }}/10</text>
						</view>
						<text class="org-form-desc vus-fs-10" style="margin-bottom: 12rpx; display: block;">作为成员的角色标签供下拉选择</text>
						<view class="org-form-chip-grid">
							<view v-for="(option, index) in form.tag_options" :key="index" class="org-form-chip">
								<text class="vus-fs-10">{{ option }}</text>
								<text class="org-form-chip-remove" @click="removeTagOption(index)">×</text>
							</view>
							<view v-if="form.tag_options.length < 10" class="org-form-chip-add" @click="addTagOption">
								<text class="vus-fs-10">+ 添加</text>
							</view>
						</view>
						<input
							v-if="tagOptionInputVisible"
							class="org-form-input"
							placeholder="输入角色选项后回车确认"
							placeholder-class="org-form-placeholder"
							:value="tagOptionDraft"
							:adjust-position="false"
							:focus="tagOptionInputVisible"
							@confirm="confirmTagOptionInput"
							@blur="cancelTagOptionInput"
						/>
					</view>

					<!-- 组织管理员（仅编辑模式显示） -->
					<view v-if="mode === 'edit'" class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织管理员</text>
							<text class="org-form-count vus-fs-10">{{ form.manage_uids.length }} 人（至少 1 人）</text>
						</view>
						<view class="org-form-chip-grid">
							<view
								v-for="uid in form.manage_uids"
								:key="uid"
								class="org-form-chip org-form-user-chip"
							>
								<text class="vus-fs-10">{{ getManagerNickname(uid) }}</text>
								<text class="org-form-chip-remove" @click="removeManager(uid)">×</text>
							</view>
							<view class="org-form-chip-add" @click="addManager">
								<text class="vus-fs-10">+ 添加管理员</text>
							</view>
						</view>
						<text class="org-form-desc vus-fs-10" style="margin-top: 10rpx; display: block;">只有管理员可修改组织信息、设置成员标签、添加或移除管理员</text>
					</view>

					<!-- 隐私设置：默认收起，点击标题展开（仅编辑模式显示） -->
					<view v-if="mode === 'edit'" class="org-form-section">
						<view class="org-form-privacy-head" @click.stop="togglePrivacyPanel">
							<text class="vus-fs-12 vus-fw-600">隐私设置</text>
							<view class="org-form-privacy-head-right">
								<text class="org-form-privacy-summary vus-fs-10">{{ privacySummary }}</text>
								<uni-icons :type="privacyExpanded ? 'arrowup' : 'arrowright'" size="14" color="#7a5032"></uni-icons>
							</view>
						</view>
						<view v-if="privacyExpanded" class="org-form-privacy-body">
							<view class="org-form-privacy-sub-item">
								<view class="org-form-privacy-sub-head">
									<text class="org-form-privacy-sub-title vus-fs-11 vus-fw-600">搜索可见性</text>
									<text class="org-form-privacy-sub-value vus-fs-10">{{ form.searchable ? '所有人可搜索' : '仅成员可搜索' }}</text>
								</view>
								<view class="org-form-privacy-item" :class="{ active: form.searchable }" @click="form.searchable = true">
									<view class="org-form-privacy-radio" :class="{ checked: form.searchable }"></view>
									<view class="org-form-privacy-text">
										<text class="vus-fs-11 vus-fw-600">允许陌生人搜索到本组织</text>
										<text class="org-form-desc vus-fs-10">默认开启，任何用户都能通过搜索找到本组织</text>
									</view>
								</view>
								<view class="org-form-privacy-item" :class="{ active: !form.searchable }" @click="form.searchable = false">
									<view class="org-form-privacy-radio" :class="{ checked: !form.searchable }"></view>
									<view class="org-form-privacy-text">
										<text class="vus-fs-11 vus-fw-600">仅组织成员可搜索到</text>
										<text class="org-form-desc vus-fs-10">非成员搜索不到本组织，只能通过邀请或组织ID进入</text>
									</view>
								</view>
							</view>
							<view class="org-form-privacy-sub-item">
								<view class="org-form-privacy-sub-head">
									<text class="org-form-privacy-sub-title vus-fs-11 vus-fw-600">组织生涯管理</text>
									<text class="org-form-privacy-sub-value vus-fs-10">{{ careerVisibilityText }}</text>
								</view>
								<view
									class="org-form-privacy-item"
									:class="{ active: form.career_visibility === 'public' }"
									@click="form.career_visibility = 'public'"
								>
									<view class="org-form-privacy-radio" :class="{ checked: form.career_visibility === 'public' }"></view>
									<view class="org-form-privacy-text">
										<text class="vus-fs-11 vus-fw-600">所有人可见</text>
										<text class="org-form-desc vus-fs-10">默认设置，任何登录用户都可浏览此组织的生涯事件</text>
									</view>
								</view>
								<view
									class="org-form-privacy-item"
									:class="{ active: form.career_visibility === 'members_only' }"
									@click="form.career_visibility = 'members_only'"
								>
									<view class="org-form-privacy-radio" :class="{ checked: form.career_visibility === 'members_only' }"></view>
									<view class="org-form-privacy-text">
										<text class="vus-fs-11 vus-fw-600">仅组织成员可见</text>
										<text class="org-form-desc vus-fs-10">非成员查看会被拒绝</text>
									</view>
								</view>
								<view
									class="org-form-privacy-item"
									:class="{ active: form.career_visibility === 'manage_only' }"
									@click="form.career_visibility = 'manage_only'"
								>
									<view class="org-form-privacy-radio" :class="{ checked: form.career_visibility === 'manage_only' }"></view>
									<view class="org-form-privacy-text">
										<text class="vus-fs-11 vus-fw-600">仅管理员可见</text>
										<text class="org-form-desc vus-fs-10">更严格，只有组织管理员可查看生涯事件</text>
									</view>
								</view>
							</view>
						</view>
					</view>

					<!-- 组织关系树起点（仅创建时显示，创建后不可更改） -->
					<view v-if="mode === 'create'" class="org-form-section">
						<view class="org-form-section-head">
							<text class="vus-fs-12 vus-fw-600">组织关系树起点</text>
							<text class="org-form-lock vus-fs-10">创建后不可更改</text>
						</view>
						<text class="org-form-desc vus-fs-10" style="margin-bottom: 12rpx; display: block;">选择自己、已有用户，或创建一个临时节点作为关系树根节点。</text>
						<view class="org-form-founder-grid">
							<view class="org-form-founder-card" :class="{ active: form.initial_user_mode === 'self' }" @click="setInitialUserMode('self')">
								<text class="vus-fs-12 vus-fw-700">我自己</text>
								<text class="org-form-desc vus-fs-10">当前用户作为根节点</text>
							</view>
							<view class="org-form-founder-card" :class="{ active: form.initial_user_mode === 'existing' }" @click="setInitialUserMode('existing')">
								<text class="vus-fs-12 vus-fw-700">已有用户</text>
								<text class="org-form-desc vus-fs-10">指定已有用户</text>
							</view>
							<view class="org-form-founder-card" :class="{ active: form.initial_user_mode === 'tmp' }" @click="setInitialUserMode('tmp')">
								<text class="vus-fs-12 vus-fw-700">临时节点</text>
								<text class="org-form-desc vus-fs-10">创建虚拟用户</text>
							</view>
						</view>

						<view v-if="form.initial_user_mode === 'existing'" class="org-form-founder-extra">
							<view class="org-form-subhead">
								<text class="vus-fs-12 vus-fw-600">已选用户</text>
								<text class="org-form-count vus-fs-10">仅限你可管理的用户</text>
							</view>
							<view v-if="founderUserInfo.uid" class="org-form-user-picked" @click="openFounderPicker">
								<image class="org-form-user-avatar" :src="founderUserInfo.avatar" mode="aspectFill"></image>
								<view class="org-form-user-meta">
									<text class="org-form-user-name vus-fs-12 vus-fw-700">{{ founderUserInfo.nickname }}</text>
									<text class="org-form-user-uid vus-fs-10">uid：{{ founderUserInfo.uid }}</text>
								</view>
								<text class="org-form-user-swap vus-fs-12">{{ founderPickerLoading ? '加载中...' : '重新选择' }}</text>
							</view>
							<view v-else class="org-form-user-pick" @click="openFounderPicker">
								<uni-icons type="plusempty" size="16" color="#7a5032"></uni-icons>
								<text class="vus-fs-12 vus-fw-600">{{ founderPickerLoading ? '加载中...' : '选择已有用户' }}</text>
							</view>
						</view>

						<view v-if="form.initial_user_mode === 'tmp'" class="org-form-founder-extra">
							<view class="org-form-subhead">
								<text class="vus-fs-12 vus-fw-600">临时节点信息</text>
								<text class="org-form-count vus-fs-10">将创建虚拟用户</text>
							</view>
							<view class="org-form-field">
								<text class="org-form-field-label vus-fs-12">姓名</text>
								<input
									class="org-form-input"
									placeholder="临时节点姓名"
									placeholder-class="org-form-placeholder"
									:value="form.tmp_user_data.username"
									@input="onTmpUsernameInput"
								/>
							</view>
							<view class="org-form-field">
								<text class="org-form-field-label vus-fs-12">性别</text>
								<view class="org-form-gender-switch">
									<view class="org-form-gender-chip" :class="{ active: form.tmp_user_data.gender_index === 1 }" @click="setTmpGender(1)">
										<text class="vus-fs-10">男</text>
									</view>
									<view class="org-form-gender-chip" :class="{ active: form.tmp_user_data.gender_index === 2 }" @click="setTmpGender(2)">
										<text class="vus-fs-10">女</text>
									</view>
								</view>
							</view>
							<view class="org-form-field">
								<text class="org-form-field-label vus-fs-12">生日</text>
								<HistoryDatePicker
									:model-value="form.tmp_user_data.birthday"
									:max="maxDate"
									:allow-b-c="true"
									title="选择生日"
									@change="onTmpBirthdayChange"
								>
									<view class="org-form-selector">
										<text class="vus-fs-12">{{ form.tmp_user_data.birthday ? formatHistoryDate(form.tmp_user_data.birthday) : '请选择生日（可选）' }}</text>
										<text class="org-form-arrow">›</text>
									</view>
								</HistoryDatePicker>
							</view>
						</view>
					</view>
				</view>
			</scroll-view>

			<view class="org-form-footer">
				<view class="org-form-footer-btn" @click="handleClose">
					<text class="vus-fs-12 vus-fw-700">取消</text>
				</view>
				<view class="org-form-footer-btn primary" :class="{ disabled: submitting }" @click="handleSubmit">
					<text class="vus-fs-12 vus-fw-700">{{ submitButtonText }}</text>
				</view>
			</view>
		</view>

		<view v-if="founderPickerVisible" @click.stop>
			<user-picker-popup
				:visible="founderPickerVisible"
				title="选择已有用户"
				description="仅可选择你有管理权限的用户（正式用户或你创建的虚拟用户）"
				include-mode="all"
				:single-select="true"
				:selected-uids="founderPickerSelectedUids"
				:whitelist-uids="manageableUids"
				@update:visible="onFounderPickerVisibleChange"
				@confirm="onFounderUserConfirm"
			/>
		</view>

		<view v-if="managerPickerVisible" @click.stop>
			<user-picker-popup
				:visible="managerPickerVisible"
				title="添加组织管理员"
				description="仅可选择正式用户（uid 以 1 开头），不能选择虚拟历史人物"
				include-mode="formal"
				:single-select="false"
				:selected-uids="managerPickerSelectedUids"
				@update:visible="onManagerPickerVisibleChange"
				@confirm="onManagerPickerConfirm"
			/>
		</view>

		<view v-if="avatarUploading" class="org-form-uploading" @click.stop>
			<view class="org-form-uploading-dialog">
				<text class="vus-fs-12 vus-fw-700">正在上传头像</text>
				<text class="org-form-desc vus-fs-10">请稍候...</text>
				<view class="org-form-progress-track">
					<view class="org-form-progress-fill" :style="{ width: `${avatarUploadProgress}%` }"></view>
				</view>
				<text class="org-form-desc vus-fs-10">{{ avatarUploadProgress }}%</text>
			</view>
		</view>
	</view>
</template>

<script setup>
	import { computed, ref, watch } from 'vue'
	import { logInfo } from '@/utils/logger'
	import { APP_CONFIG } from '@/config/app'
	import { httpRequest } from '@/utils/request'
	import { getCachedUser, getUserinfos } from '@/utils/userCache'
	import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
	import HistoryDatePicker from '@/components/history-date-picker/HistoryDatePicker.vue'
	import { formatHistoryDate, getTodayHistoryDate } from '@/utils/historyDate'
	import { requestGetOrgDetail } from '@/pages/discover/organization/services/organizationApi'
	import { submitCreateOrg, submitEditOrgInfo } from '../services/orgProfileEditor'

	const props = defineProps({
		standalone: Boolean,
		visible: { type: Boolean, default: false },
		// create 新建组织 / edit 编辑组织信息
		mode: { type: String, default: 'create' },
		orgId: { type: String, default: '' }
	})
	const emit = defineEmits(['update:visible', 'success'])

	const defaultAvatar = '/static/navigationbar/profile.png'
	const maxDate = getTodayHistoryDate()

	const loadingDetail = ref(false)
	const submitting = ref(false)
	const avatarLocalPath = ref('')
	const avatarUploading = ref(false)
	const avatarUploadProgress = ref(0)
	const oldAvatarUrl = ref('')
	const labelInputVisible = ref(false)
	const labelDraft = ref('')
	const tagOptionInputVisible = ref(false)
	const tagOptionDraft = ref('')
	const founderPickerVisible = ref(false)
	const founderPickerLoading = ref(false)
	const managerPickerVisible = ref(false)
	// 隐私设置面板默认收起
	const privacyExpanded = ref(false)

	function togglePrivacyPanel() {
		privacyExpanded.value = !privacyExpanded.value
	}
	// 关系树起点「已有用户」仅可从当前用户可管理的用户中挑选
	const manageableUids = ref([])

	function emptyForm() {
		return {
			org_name: '',
			avatar: '',
			introduction: '',
			label: [],
			establishday: '',
			tag_options: [],
			manage_uids: [],
			searchable: true,
			career_visibility: 'public',
			initial_user_mode: 'self',
			initial_user_uid: '',
			tmp_user_data: { username: '', gender_index: 1, birthday: '' }
		}
	}

	const form = ref(emptyForm())

	const avatarDisplay = computed(() => {
		const safeUrl = String(form.value.avatar || '').trim()
		return safeUrl ? safeUrl : (avatarLocalPath.value || defaultAvatar)
	})

	const submitButtonText = computed(() => {
		if (submitting.value) return props.mode === 'edit' ? '保存中...' : '创建中...'
		return props.mode === 'edit' ? '保存修改' : '创建组织'
	})

	// 收起状态下的隐私设置摘要
	const careerVisibilityText = computed(() => {
		const visibilityMap = { public: '所有人可见', members_only: '仅组织成员', manage_only: '仅管理员' }
		return visibilityMap[form.value.career_visibility] || '仅组织成员'
	})

	const privacySummary = computed(() => {
		const searchText = form.value.searchable ? '可被搜索' : '仅成员可搜'
		return `${searchText} · ${careerVisibilityText.value}`
	})

	const founderUserInfo = computed(() => {
		const uid = String(form.value.initial_user_uid || '').trim()
		if (!uid) {
			return { uid: '', nickname: '', avatar: '' }
		}
		const cachedUser = getCachedUser(uid)
		return {
			uid,
			nickname: String(cachedUser.nickname || `用户${uid.slice(-6)}`).trim(),
			avatar: String(cachedUser.avatar_display_url || cachedUser.avatar || cachedUser.avatar_url || defaultAvatar).trim()
		}
	})

	const founderPickerSelectedUids = computed(() => {
		const uid = String(form.value.initial_user_uid || '').trim()
		return uid ? [uid] : []
	})

	watch(() => [props.visible, props.mode, props.orgId], () => {
		if (!props.visible) {
			avatarLocalPath.value = ''
			avatarUploading.value = false
			oldAvatarUrl.value = ''
			labelInputVisible.value = false
			tagOptionInputVisible.value = false
			founderPickerVisible.value = false
			managerPickerVisible.value = false
			privacyExpanded.value = false
			return
		}
		privacyExpanded.value = false
		if (props.mode === 'edit') {
			loadOrgDetailForEdit()
		} else {
			form.value = emptyForm()
		}
	})

	async function loadOrgDetailForEdit() {
		const orgId = String(props.orgId || '').trim()
		if (!orgId) {
			form.value = emptyForm()
			return
		}
		loadingDetail.value = true
		try {
			const response = await requestGetOrgDetail({ org_id: orgId })
			if (response?.code === 200) {
				const detail = response?.data?.org_profile || response?.data || {}
				oldAvatarUrl.value = String(detail.avatar || '')
				form.value = {
					org_name: String(detail.org_name || ''),
					avatar: String(detail.avatar || ''),
					introduction: String(detail.introduction || ''),
					label: Array.isArray(detail.label) ? [...detail.label] : [],
					establishday: String(detail.establishday || ''),
					tag_options: Array.isArray(detail.tag_options) ? [...detail.tag_options] : [],
					manage_uids: Array.isArray(detail.manage_uids) ? [...detail.manage_uids] : [],
					searchable: detail.searchable !== false,
					career_visibility: String(detail.career_visibility || 'public'),
				}
			} else {
				form.value = emptyForm()
				uni.showToast({ title: response?.message || '加载组织信息失败', icon: 'none' })
			}
		} catch (error) {
			form.value = emptyForm()
			uni.showToast({ title: '加载组织信息失败', icon: 'none' })
		} finally {
			loadingDetail.value = false
		}
	}

	function handleClose() {
		if (submitting.value || avatarUploading.value) return
		emit('update:visible', false)
	}

	function onOrgNameInput(event) {
		form.value.org_name = String(event?.detail?.value || '').slice(0, 30)
	}
	function onIntroductionInput(event) {
		form.value.introduction = String(event?.detail?.value || '').slice(0, 200)
	}

	function addLabel() {
		if (form.value.label.length >= 5) return
		labelInputVisible.value = true
		labelDraft.value = ''
	}
	function confirmLabelInput(event) {
		const value = String(event?.detail?.value || '').trim()
		if (value && !form.value.label.includes(value)) {
			form.value.label = [...form.value.label, value]
		}
		labelInputVisible.value = false
		labelDraft.value = ''
	}
	function cancelLabelInput() {
		labelInputVisible.value = false
		labelDraft.value = ''
	}
	function removeLabel(index) {
		form.value.label = form.value.label.filter((_, idx) => idx !== index)
	}

	function addTagOption() {
		if (form.value.tag_options.length >= 10) return
		tagOptionInputVisible.value = true
		tagOptionDraft.value = ''
	}
	function confirmTagOptionInput(event) {
		const value = String(event?.detail?.value || '').trim()
		if (value && !form.value.tag_options.includes(value)) {
			form.value.tag_options = [...form.value.tag_options, value]
		}
		tagOptionInputVisible.value = false
		tagOptionDraft.value = ''
	}
	function cancelTagOptionInput() {
		tagOptionInputVisible.value = false
		tagOptionDraft.value = ''
	}
	function removeTagOption(index) {
		form.value.tag_options = form.value.tag_options.filter((_, idx) => idx !== index)
	}

	function onEstablishdayChange(value) {
		form.value.establishday = String(value || '')
	}

	function setInitialUserMode(type) {
		form.value.initial_user_mode = String(type || 'self').trim()
	}
	async function openFounderPicker() {
		if (founderPickerLoading.value) return
		founderPickerLoading.value = true
		try {
			const response = await httpRequest('/get_manageable_tmp_user_list')
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '获取可管理用户失败', icon: 'none' })
				return
			}
			const uidList = Array.isArray(response?.data?.list)
				? response.data.list.map(uid => String(uid || '').trim()).filter(Boolean)
				: []
			// 批量拉资料（userCache 自动缓存 + inflight 共享，不会重复请求）
			await getUserinfos(uidList)
			manageableUids.value = uidList
			if (form.value.initial_user_uid && !uidList.includes(form.value.initial_user_uid)) {
				form.value.initial_user_uid = ''
			}
			founderPickerVisible.value = true
		} catch (error) {
			uni.showToast({ title: '获取可管理用户失败', icon: 'none' })
		} finally {
			founderPickerLoading.value = false
		}
	}
	function onFounderPickerVisibleChange(visible) {
		founderPickerVisible.value = !!visible
	}
	function onFounderUserConfirm(uidList) {
		const pickedUid = Array.isArray(uidList) ? String(uidList[0] || '').trim() : ''
		if (!pickedUid) {
			uni.showToast({ title: '请选择一个用户', icon: 'none' })
			return
		}
		form.value.initial_user_uid = pickedUid
		founderPickerVisible.value = false
	}

	const managerPickerSelectedUids = computed(() => [...(form.value.manage_uids || [])])

	function getManagerNickname(uid) {
		if (!uid) return ''
		const cached = getCachedUser(uid)
		if (cached?.nickname) return String(cached.nickname).trim()
		return `用户${String(uid).slice(-6)}`
	}

	function removeManager(uid) {
		if (form.value.manage_uids.length <= 1) {
			uni.showToast({ title: '组织至少需要一名管理员', icon: 'none' })
			return
		}
		form.value.manage_uids = form.value.manage_uids.filter(item => item !== uid)
	}

	function addManager() {
		managerPickerVisible.value = true
	}

	function onManagerPickerVisibleChange(visible) {
		managerPickerVisible.value = !!visible
	}

	async function onManagerPickerConfirm(uidList) {
		const picked = (Array.isArray(uidList) ? uidList : [])
			.map(uid => String(uid || '').trim())
			.filter(uid => uid && !form.value.manage_uids.includes(uid))
		if (picked.length) {
			await Promise.all(picked.map(uid => getUserinfo(uid).catch(() => ({}))))
			form.value.manage_uids = [...form.value.manage_uids, ...picked]
		}
		managerPickerVisible.value = false
	}
	function onTmpUsernameInput(event) {
		form.value.tmp_user_data = {
			...form.value.tmp_user_data,
			username: String(event?.detail?.value || '').trim()
		}
	}
	function setTmpGender(index) {
		form.value.tmp_user_data = {
			...form.value.tmp_user_data,
			gender_index: Number(index) === 2 ? 2 : 1
		}
	}
	function onTmpBirthdayChange(value) {
		form.value.tmp_user_data = {
			...form.value.tmp_user_data,
			birthday: String(value || '')
		}
	}

	function chooseAvatar() {
		uni.chooseImage({
			count: 1,
			sizeType: ['compressed'],
			sourceType: ['album', 'camera'],
			success: (res) => {
				const tempPath = Array.isArray(res?.tempFilePaths) ? res.tempFilePaths[0] : ''
				if (!tempPath) return
				avatarLocalPath.value = tempPath
				form.value.avatar = ''
			}
		})
	}

	async function handleSubmit() {
		if (submitting.value || loadingDetail.value) return
		const orgName = String(form.value.org_name || '').trim()
		if (!orgName) {
			uni.showToast({ title: '请填写组织名称', icon: 'none' })
			return
		}
		if (props.mode === 'create' && form.value.initial_user_mode === 'existing' && !String(form.value.initial_user_uid || '').trim()) {
			uni.showToast({ title: '请选择已有用户', icon: 'none' })
			return
		}
		if (props.mode === 'create' && form.value.initial_user_mode === 'tmp' && !String(form.value.tmp_user_data?.username || '').trim()) {
			uni.showToast({ title: '请输入临时节点姓名', icon: 'none' })
			return
		}
		submitting.value = true
		if (props.mode === 'create' && avatarLocalPath.value && !form.value.avatar) {
			avatarUploading.value = true
		}
		try {
			const myUid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
			if (props.mode === 'edit') {
				const response = await submitEditOrgInfo({
					orgId: String(props.orgId || ''),
					form: form.value,
					avatarLocalPath: avatarLocalPath.value,
					oldAvatarUrl: oldAvatarUrl.value,
					ofUid: myUid
				})
				if (response?.code === 200) {
					logInfo('OrgFormDialog', 'submitEditOrgInfo success', { org_id: props.orgId })
					uni.showToast({ title: '保存成功', icon: 'success' })
					emit('success')
					emit('update:visible', false)
				} else {
					uni.showToast({ title: response?.message || '保存失败', icon: 'none' })
				}
			} else {
				const response = await submitCreateOrg({
					form: form.value,
					avatarLocalPath: avatarLocalPath.value,
					ofUid: myUid,
					onAvatarProgress: (progress) => {
						avatarUploadProgress.value = Math.max(0, Math.min(100, Number(progress || 0)))
					}
				})
				avatarUploading.value = false
				if (response?.code === 200) {
					logInfo('OrgFormDialog', 'submitCreateOrg success', { org_id: response?.data?.org_id })
					uni.showToast({ title: '组织创建成功', icon: 'success' })
					emit('success', response?.data?.org_id || '')
					emit('update:visible', false)
				} else {
					uni.showToast({ title: response?.message || '创建失败', icon: 'none' })
				}
			}
		} catch (error) {
			avatarUploading.value = false
			uni.showToast({ title: props.mode === 'edit' ? '保存失败' : '创建失败', icon: 'none' })
		} finally {
			submitting.value = false
		}
	}
</script>

<style scoped>
.org-form-mask {
	position: fixed;
	inset: 0;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 210;
}

.org-form-dialog {
	width: 640rpx;
	max-height: 84vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, #fbf3ea 100%);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.org-form-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 22rpx 28rpx;
	border-bottom: 2rpx solid rgba(208, 184, 156, 0.24);
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.org-form-title {
	color: var(--vus-primary-dark);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.org-form-close {
	color: var(--vus-text-placeholder);
	font-size: 40rpx;
	line-height: 1;
	padding: 0 8rpx;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.org-form-body {
	flex: 1;
	padding: 4rpx 28rpx;
	box-sizing: border-box;
	max-height: 60vh;
	overflow: hidden;
}

.org-form-status {
	text-align: center;
	padding: 40rpx 0;
	color: var(--vus-text-secondary);
}

.org-form-section {
	padding: 20rpx 0;
	border-bottom: 1rpx solid rgba(208, 184, 156, 0.2);
}

.org-form-section-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 14rpx;
}

.org-form-count {
	color: var(--vus-text-placeholder);
}

.org-form-desc {
	color: var(--vus-text-secondary);
	line-height: 1.6;
}

.org-form-lock {
	color: #b8604e;
	background: #fbede7;
	padding: 4rpx 12rpx;
	border-radius: 999rpx;
}

.org-form-avatar-row {
	display: flex;
	align-items: center;
	gap: 20rpx;
}

.org-form-avatar {
	width: 100rpx;
	height: 100rpx;
	border-radius: 20rpx;
	background: #efe4d9;
	border: 2rpx solid var(--vus-border-base);
	flex-shrink: 0;
}

.org-form-avatar-action {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.org-form-input,
.org-form-textarea {
	width: 100%;
	box-sizing: border-box;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: #fbf6f0;
	border: 2rpx solid var(--vus-border-base);
	color: var(--vus-primary-dark);
}

.org-form-input {
	height: 80rpx;
}

.org-form-textarea {
	min-height: 140rpx;
}

.org-form-placeholder {
	color: var(--vus-text-placeholder);
}

.org-form-chip-grid {
	display: flex;
	flex-wrap: wrap;
	gap: 10rpx;
}

.org-form-chip {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: #f2e3d7;
	color: var(--vus-accent);
}

.org-form-chip-remove {
	color: #b8604e;
	padding: 0 4rpx;
	font-size: 26rpx;
	line-height: 1;
}

.org-form-chip-add {
	display: inline-flex;
	align-items: center;
	padding: 8rpx 16rpx;
	border-radius: 999rpx;
	background: #f7eee3;
	color: #7a5032;
	border: 2rpx dashed var(--vus-border-base);
}

.org-form-privacy-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 6rpx 0;
}

.org-form-privacy-head-right {
	display: flex;
	align-items: center;
	gap: 8rpx;
	flex-shrink: 0;
}

.org-form-privacy-summary {
	color: var(--vus-text-muted);
}

.org-form-privacy-body {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	margin-top: 12rpx;
}

.org-form-privacy-sub-item {
	padding: 16rpx;
	border-radius: 14rpx;
	background: rgba(248, 242, 231, 0.7);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.org-form-privacy-sub-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.org-form-privacy-sub-title {
	color: #7a5032;
}

.org-form-privacy-sub-value {
	color: var(--vus-text-muted);
	flex-shrink: 0;
}

.org-form-privacy-item {
	display: flex;
	align-items: flex-start;
	gap: 14rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: #fbf6f0;
	border: 2rpx solid transparent;
	transition: all 0.15s ease;
}

.org-form-privacy-item.active {
	background: rgba(138, 109, 59, 0.1);
	border-color: var(--vus-accent);
}

.org-form-privacy-radio {
	width: 28rpx;
	height: 28rpx;
	border-radius: 50%;
	border: 3rpx solid #c4b3a0;
	background: transparent;
	flex-shrink: 0;
	margin-top: 4rpx;
	position: relative;
}

.org-form-privacy-radio.checked {
	border-color: var(--vus-accent);
}

.org-form-privacy-radio.checked::after {
	content: '';
	position: absolute;
	inset: 5rpx;
	border-radius: 50%;
	background: var(--vus-accent);
}

.org-form-privacy-text {
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.org-form-selector {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 16rpx 20rpx;
	border-radius: 16rpx;
	background: #fbf6f0;
	border: 2rpx solid var(--vus-border-base);
}

.org-form-arrow {
	color: var(--vus-text-placeholder);
	font-size: 32rpx;
	line-height: 1;
}

.org-form-founder-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 12rpx;
}

.org-form-founder-card {
	padding: 14rpx 10rpx;
	border-radius: 16rpx;
	background: #fbf7f2;
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
	transition: all 0.2s ease;
	border: 2rpx solid transparent;
	box-sizing: border-box;
}

.org-form-founder-card.active {
	background: linear-gradient(135deg, #fff3e6 0%, #f0dfcb 100%);
	border: 2rpx solid rgba(138, 93, 58, 0.38);
	box-shadow: inset 0 0 0 2rpx rgba(138, 93, 58, 0.12);
}

.org-form-founder-extra {
	margin-top: 14rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.org-form-subhead {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 14rpx;
	padding-bottom: 8rpx;
}

.org-form-field {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.org-form-field-label {
	color: var(--vus-primary-dark);
}

.org-form-user-pick {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 18rpx 20rpx;
	border-radius: 16rpx;
	background: #fbf6f0;
	border: 2rpx dashed var(--vus-border-base);
	color: #7a5032;
}

.org-form-user-picked {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 14rpx 20rpx;
	border-radius: 16rpx;
	background: #fbf6f0;
	border: 2rpx solid var(--vus-border-base);
}

.org-form-user-avatar {
	width: 72rpx;
	height: 72rpx;
	border-radius: 50%;
	background: #efe4d9;
	flex-shrink: 0;
}

.org-form-user-meta {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.org-form-user-name {
	color: var(--vus-primary-dark);
}

.org-form-user-uid {
	color: var(--vus-text-secondary);
}

.org-form-user-swap {
	color: var(--vus-accent);
	flex-shrink: 0;
}

.org-form-gender-switch {
	display: inline-flex;
	align-items: center;
	align-self: flex-start;
	gap: 8rpx;
	padding: 6rpx;
	border-radius: 999rpx;
	background: #f6ede4;
}

.org-form-gender-chip {
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	color: #8a786e;
}

.org-form-gender-chip.active {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
}

.org-form-footer {
	display: flex;
	gap: 14rpx;
	padding: 18rpx 28rpx;
	border-top: 2rpx solid rgba(208, 184, 156, 0.24);
}

.org-form-footer-btn {
	flex: 1;
	text-align: center;
	padding: 16rpx 0;
	border-radius: 999rpx;
	background: #f7eee3;
	color: #7a5032;
	border: 2rpx solid var(--vus-border-base);
}

.org-form-footer-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	border-color: transparent;
}

.org-form-footer-btn.disabled {
	opacity: 0.6;
}

.org-form-uploading {
	position: fixed;
	inset: 0;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 220;
}

.org-form-uploading-dialog {
	width: 560rpx;
	padding: 36rpx 28rpx;
	border-radius: 28rpx;
	background: rgba(255, 250, 243, 0.98);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.org-form-progress-track {
	width: 100%;
	height: 12rpx;
	border-radius: 999rpx;
	background: #f0e1d3;
	overflow: hidden;
}

.org-form-progress-fill {
	height: 100%;
	background: linear-gradient(90deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	transition: width 0.2s ease;
}

.org-form-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.org-form-input, .org-form-textarea { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.org-form-input:focus-within, .org-form-textarea:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.org-form-founder-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
.org-form-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.org-form-body { min-height: 0; }
.org-form-field-label { font-weight: 600; color: var(--vus-text-title); }
@media (orientation: landscape) and (max-height: 540px) {
	.org-form-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.org-form-input, .org-form-textarea { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.org-form-input { height: 44px; padding: 0 12px; }
	.org-form-founder-card { border-radius: 14px; padding: 14px; }
	.org-form-title { font-size: 17px; }
	.org-form-body { padding: 12px 16px; }
	.org-form-field-label { font-size: 14px; }
}
.org-form-mask.standalone { top: var(--window-top, 0px); background: #f7f0e5; }
.standalone .org-form-dialog { width: 100%; max-width: 760px; border: 0; border-radius: 0; box-shadow: none; background: transparent; height: 100%; max-height: none; overflow: hidden; }
.standalone .org-form-body { height: 0; max-height: none; padding: 0 14px; }
.org-intro { font: 700 22px var(--vus-font-serif); color: var(--qs-brand-deep); margin: 20px 4px; }
.standalone .org-form-section { background: var(--vus-surface-card); padding: 16px; border: var(--qs-stroke); border-radius: 14px; margin-bottom: 12px; }
.standalone .org-form-footer { background: #fffaf3; padding: 12px 16px calc(12px + env(safe-area-inset-bottom)); }
</style>
