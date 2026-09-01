<template>
	<view v-if="visible && selectedNode" class="tree-right-menu-mask" @click="$emit('close')">
			<view class="tree-right-menu-popup" @click.stop>
				<view class="right-menu-userinfo">
					<view class="title-avatar">
						<image class="title-avatar-img" :src="selectedMemberAvatar" mode="aspectFill"></image>
					</view>
					<view class="title-copy">
							<view class="title-username">{{ displayName }}</view>
						<view class="title-uid-row">
							<view class="title-uid">{{ selectedNode.member_uid || selectedNode.node_id || '' }}</view>
							<text v-if="selectedNode.member_uid || selectedNode.node_id" class="title-uid-copy" @click.stop="$emit('copy-member-uid')">复制</text>
						</view>
					</view>
					<view v-if="menuType !== 'menu'" class="title-back" @click="$emit('back')">返回</view>
				</view>

			<view v-if="menuType === 'menu'" class="menu-buttons-group">
					<button v-if="showExpandParent" class="menu-button" @click.stop="$emit('toggle-parent-branch')">展开上级关系</button>
					<button v-if="showCloseParent" class="menu-button" @click.stop="$emit('toggle-parent-branch')">收缩上级关系</button>
					<button v-if="showExpandChild" class="menu-button" @click.stop="$emit('toggle-child-branch')">展开下级关系</button>
					<button v-if="showCloseChild" class="menu-button" @click.stop="$emit('toggle-child-branch')">收缩下级关系</button>
					<button v-if="showViewUserinfoButton" class="menu-button" @click.stop="$emit('view-member-userinfo')">查看此人信息</button>
				<button v-if="showViewCareerButton" class="menu-button" @click.stop="$emit('view-career')">查看此人生涯</button>
				<button class="menu-button" @click.stop="$emit('open-ai-avatar')">AI分身</button>
				<button v-if="canManageSelectedNode" class="menu-button" @click.stop="$emit('open-org-privacy-setting')">隐私设置</button>
					<button v-if="orgProfile.is_manager" class="menu-button" @click.stop="$emit('open-org-tag-setting')">标签设置</button>
					<button v-if="orgProfile.is_manager" class="menu-button" @click.stop="$emit('open-relation-menu')">修改关系</button>
				</view>

			<view v-if="menuType === 'privacy'" class="menu-buttons-group privacy-group">
				<view class="privacy-hero-card">
					<text class="privacy-hero-eyebrow">组织成员隐私设置</text>
					<text class="privacy-hero-title">控制这位成员在组织中的可见范围</text>
					<text class="privacy-hero-desc">设置会立即影响游客与组织其他成员查看此人的资料信息和生涯内容。</text>
				</view>

				<view class="privacy-panel">
					<view class="privacy-panel-head">
						<text class="privacy-panel-title">详细信息可见范围</text>
						<text v-if="privacySettingLoading" class="privacy-loading-text">加载中...</text>
					</view>
					<view class="setting-switch-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
						<view class="setting-switch-label-wrap">
							<text class="setting-switch-label">游客可查看详细信息</text>
						</view>
						<switch class="small-switch" :checked="selectedDetailVisibleToGuest" :disabled="privacySettingLoading" @change="$emit('submit-org-detail-guest-visible', !!$event.detail.value)"></switch>
					</view>
					<view class="setting-switch-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
						<view class="setting-switch-label-wrap">
							<text class="setting-switch-label">组织其他成员可查看详细信息</text>
						</view>
						<switch class="small-switch" :checked="selectedDetailVisibleToMembers" :disabled="privacySettingLoading" @change="$emit('submit-org-detail-member-visible', !!$event.detail.value)"></switch>
					</view>
				</view>

				<view class="privacy-panel">
					<view class="privacy-panel-head">
						<text class="privacy-panel-title">生涯内容可见范围</text>
					</view>
					<view class="setting-switch-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
						<view class="setting-switch-label-wrap">
							<text class="setting-switch-label">游客可查看生涯</text>
						</view>
						<switch class="small-switch" :checked="selectedCareerVisibleToGuest" :disabled="privacySettingLoading" @change="$emit('submit-org-career-guest-visible', !!$event.detail.value)"></switch>
					</view>
					<view class="setting-switch-item privacy-setting-item" :class="{ 'setting-item-disabled': privacySettingLoading }">
						<view class="setting-switch-label-wrap">
							<text class="setting-switch-label">组织其他成员可查看生涯</text>
						</view>
						<switch class="small-switch" :checked="selectedCareerVisibleToMembers" :disabled="privacySettingLoading" @change="$emit('submit-org-career-member-visible', !!$event.detail.value)"></switch>
					</view>
					<view v-if="showCareerShareScope" class="career-share-scope-box">
						<text class="career-share-scope-title">分享生涯</text>
						<view class="career-share-scope-actions">
							<view class="career-share-scope-btn" :class="{ active: careerShareMode === 'all', disabled: privacySettingLoading }" @click="$emit('submit-org-career-share-mode', 'all')">默认所有生涯</view>
							<view class="career-share-scope-btn" :class="{ active: careerShareMode === 'selected', disabled: privacySettingLoading }" @click="$emit('open-org-career-share-picker')">指定分享生涯</view>
						</view>
						<text v-if="careerShareMode === 'selected'" class="career-share-scope-current">当前分享：{{ selectedCareerShareTitle || selectedCareerShareId || '未选择' }}</text>
					</view>
					<view class="privacy-tip-box">
						<text class="privacy-tip-title">说明</text>
						<text class="privacy-tip-desc">只要游客或组织其他成员任一侧可以查看生涯，就可以继续设置默认展示全部生涯，或仅展示指定分享。</text>
					</view>
				</view>
			</view>

			<view v-if="menuType === 'manageLayers'" class="menu-buttons-group family-group">
				<view v-if="layerManageLoading" class="family-loading-box">
					<text class="placeholder-title">正在加载组织层...</text>
				</view>
				<template v-else>
					<view class="family-section org-layer-box">
						<view class="family-section-header">
							<text class="section-title">父级</text>
						</view>
						<view class="org-layer-block">
							<view class="child-row-scroll">
								<view class="member-row child-row">
									<view v-for="member in parentBoxParentMembers" :key="`parent-box-parent-${member.uid}`" class="family-member small-member">
										<view class="member-avatar-wrap">
											<image class="family-member-avatar" :src="getMemberAvatar(member.uid)" mode="aspectFill"></image>
											<text v-if="orgProfile.is_manager && !isCurrentSelected(member.uid)" class="member-close" @click.stop="$emit('delete-relation-member', { direction: 'parent', role: 'parent', uid: member.uid, layer_id: member.layer_id })">×</text>
										</view>
										<text class="family-member-name">{{ getMemberName(member.uid) }}</text>
									</view>
									<view v-if="orgProfile.is_manager && !parentBoxParentMembers.length" class="family-member small-member add-member-card" @click.stop="$emit('open-create-parent-layer', { zone: 'parent', slot: 'parent' })">
										<view class="add-avatar">+</view>
										<text class="family-member-name">添加上级</text>
									</view>
									<view v-else-if="!parentBoxParentMembers.length" class="org-layer-empty">暂无上级</view>
								</view>
							</view>
						</view>
						<view class="org-layer-block">
							<view class="child-row-scroll">
								<view class="member-row child-row">
									<view v-for="member in parentBoxChildMembers" :key="`parent-box-child-${member.uid}`" class="family-member small-member">
										<view class="member-avatar-wrap">
											<image class="family-member-avatar" :src="getMemberAvatar(member.uid)" mode="aspectFill"></image>
											<text v-if="orgProfile.is_manager && !isCurrentSelected(member.uid)" class="member-close" @click.stop="$emit('delete-relation-member', { direction: 'parent', role: 'child', uid: member.uid, layer_id: member.layer_id })">×</text>
										</view>
										<text class="family-member-name">{{ getMemberName(member.uid) }}</text>
									</view>
									<view v-if="orgProfile.is_manager" class="family-member small-member add-member-card" @click.stop="$emit('open-create-child-layer', { zone: 'parent', slot: 'child' })">
										<view class="add-avatar">+</view>
										<text class="family-member-name">添加同级</text>
									</view>
									<view v-else-if="!parentBoxChildMembers.length" class="org-layer-empty">暂无子级</view>
								</view>
							</view>
						</view>
					</view>

					<view class="family-section org-layer-box">
						<view class="family-section-header">
							<text class="section-title">子级</text>
						</view>
						<view class="org-layer-block">
							<view class="child-row-scroll">
								<view class="member-row child-row">
									<view v-for="member in childBoxParentMembers" :key="`child-box-parent-${member.uid}`" class="family-member small-member">
										<view class="member-avatar-wrap">
											<image class="family-member-avatar" :src="getMemberAvatar(member.uid)" mode="aspectFill"></image>
											<text v-if="orgProfile.is_manager && !isCurrentSelected(member.uid)" class="member-close" @click.stop="$emit('delete-relation-member', { direction: 'child', role: 'parent', uid: member.uid, layer_id: member.layer_id })">×</text>
										</view>
										<text class="family-member-name">{{ getMemberName(member.uid) }}</text>
									</view>
									<view v-if="!childBoxParentMembers.length" class="org-layer-empty">暂无父级</view>
								</view>
							</view>
						</view>
						<view class="org-layer-block">
							<view class="child-row-scroll">
								<view class="member-row child-row">
									<view v-for="member in childBoxChildMembers" :key="`child-box-child-${member.uid}`" class="family-member small-member">
										<view class="member-avatar-wrap">
											<image class="family-member-avatar" :src="getMemberAvatar(member.uid)" mode="aspectFill"></image>
											<text v-if="orgProfile.is_manager && !isCurrentSelected(member.uid)" class="member-close" @click.stop="$emit('delete-relation-member', { direction: 'child', role: 'child', uid: member.uid, layer_id: member.layer_id })">×</text>
										</view>
										<text class="family-member-name">{{ getMemberName(member.uid) }}</text>
									</view>
									<view v-if="orgProfile.is_manager" class="family-member small-member add-member-card" @click.stop="$emit('open-create-child-layer', { zone: 'child', slot: 'child' })">
										<view class="add-avatar">+</view>
										<text class="family-member-name">添加下级</text>
									</view>
									<view v-else-if="!childBoxChildMembers.length" class="org-layer-empty">暂无下级</view>
								</view>
							</view>
						</view>
					</view>
				</template>
			</view>

			<view v-if="menuType === 'editLayer'" class="menu-buttons-group family-placeholder-group">
				<text class="placeholder-title">添加成员</text>
				<text class="placeholder-desc">当前准备为 {{ selectedUid || '当前成员' }} 添加{{ addRelationTargetLabel }}成员。</text>
				<view class="switch-box">
					<button class="switch-button" :class="{ active: !resolvedAddUserUseTmp }" @click.stop="handleSwitchAddUserType('registry')">已注册用户</button>
					<button class="switch-button" :class="{ active: resolvedAddUserUseTmp }" @click.stop="handleSwitchAddUserType('tmp')">临时用户</button>
				</view>

				<view v-if="!resolvedAddUserUseTmp" class="search-section">
					<view class="search-row">
						<input class="search-input" :value="resolvedSearchId" placeholder="输入 UID 或手机号" @input="handleSearchIdInput" @confirm="$emit('perform-search')" />
						<button class="result-button" @click.stop="$emit('perform-search')">搜索</button>
					</view>
					<view v-for="item in resolvedSearchResults" :key="item.uid" class="result-item">
						<view class="result-avatar-wrap">
							<image class="result-avatar" :src="item.avatar_display_url || item.avatar || item.avatar_url || '/static/navigationbar/profile.png'" mode="aspectFill"></image>
						</view>
						<view class="result-copy">
							<text class="result-name">{{ item.nickname || item.username || item.uid }}</text>
							<text class="result-meta">{{ item.uid }}</text>
						</view>
						<button class="result-button" @click.stop="$emit('confirm-formal-user-add', item.uid)">添加</button>
					</view>
					<view v-if="resolvedSearchId && !resolvedSearchResults.length" class="empty-tips">没有找到匹配的已注册用户</view>
				</view>

				<view v-else class="tmp-user-form">
					<view class="form-item">
						<text class="form-label">用户名</text>
						<input class="form-input" :value="resolvedAddTmpUserData.username || ''" placeholder="输入对方用户名" @input="handleTmpUsernameInput" />
					</view>
					<view class="form-item">
						<text class="form-label">性别</text>
						<radio-group class="radio-row" @change="handleTmpGenderChange">
							<label class="radio-label">
								<radio :value="1" color="#4299e1" :checked="resolvedTmpGenderIndex === 1" /> 男
							</label>
							<label class="radio-label">
								<radio :value="2" color="#ff6b8b" :checked="resolvedTmpGenderIndex === 2" /> 女
							</label>
						</radio-group>
					</view>
					<view class="form-item">
						<text class="form-label">出生日期</text>
						<picker mode="date" :value="resolvedAddTmpUserData.birthday || ''" start="1000-01-01" end="2249-12-31" fields="day" @change="handleTmpBirthdayChange">
							<view class="birthday-picker">{{ resolvedAddTmpUserData.birthday || '未设置' }}</view>
						</picker>
					</view>
					<button class="menu-button confirm-button" @click.stop="$emit('confirm-tmp-user-add')">确认添加</button>
					<text class="tmp-user-tip">这里设置需要添加用户的基础信息，再审批完成后，您将成为这个临时用户的管理员，可以帮助这个临时用户修改头像、编辑生涯经历信息，或为这个用户添加其他组织关系信息。</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
	visible: { type: Boolean, default: false },
	menuType: { type: String, default: 'menu' },
	selectedNode: { type: Object, default: () => null },
	orgProfile: { type: Object, default: () => ({}) },
	selectedNodeCanExpand: { type: Boolean, default: false },
	selectedNodeCanCollapse: { type: Boolean, default: false },
	selectedNodeHasChildren: { type: Boolean, default: false },
	selectedNodeParentExists: { type: Boolean, default: false },
	selectedNodeParentExpanded: { type: Boolean, default: false },
	selectedNodeChildExpanded: { type: Boolean, default: false },
	canManageSelectedNode: { type: Boolean, default: false },
	showViewUserinfoButton: { type: Boolean, default: true },
	showViewCareerButton: { type: Boolean, default: true },
	privacySettingLoading: { type: Boolean, default: false },
	selectedDetailVisibleToGuest: { type: Boolean, default: true },
	selectedDetailVisibleToMembers: { type: Boolean, default: true },
	selectedCareerVisibleToGuest: { type: Boolean, default: true },
	selectedCareerVisibleToMembers: { type: Boolean, default: true },
	careerShareMode: { type: String, default: 'all' },
	selectedCareerShareId: { type: String, default: '' },
	selectedCareerShareTitle: { type: String, default: '' },
	hasScopedView: { type: Boolean, default: false },
	inviteEditorVisible: { type: Boolean, default: false },
	inviteUid: { type: String, default: '' },
	inviteRoleTitle: { type: String, default: '' },
	inviting: { type: Boolean, default: false },
	layerManageLoading: { type: Boolean, default: false },
	parentLayerManageList: { type: Array, default: () => [] },
	childLayerManageList: { type: Array, default: () => [] },
	layerEditorDirection: { type: String, default: 'parent' },
	layerEditorMode: { type: String, default: 'create' },
	creatingLayer: { type: Boolean, default: false },
	parentLayerSelectedLabel: { type: String, default: '未选择成员' },
	childLayerSelectedLabel: { type: String, default: '未选择成员' },
	addUserUseTmp: { type: Boolean, default: false },
	searchId: { type: String, default: '' },
	searchResults: { type: Array, default: () => [] },
	addTmpUserData: { type: Object, default: () => ({}) },
	getUserinfo: { type: Function, default: null },
})

const emit = defineEmits([
	'close',
	'back',
	'copy-node-id',
	'toggle-parent-branch',
	'toggle-child-branch',
	'focus-branch',
	'view-parent',
	'reset-tree',
	'focus-node',
	'view-member-userinfo',
	'copy-member-uid',
	'view-career',
	'open-ai-avatar',
	'open-org-privacy-setting',
	'submit-org-detail-guest-visible',
	'submit-org-detail-member-visible',
	'submit-org-career-guest-visible',
	'submit-org-career-member-visible',
	'submit-org-career-share-mode',
	'open-org-career-share-picker',
	'open-org-tag-setting',
	'open-create-parent-layer',
	'open-create-child-layer',
	'open-manage-parent-layers',
	'open-manage-child-layers',
	'toggle-invite-editor',
	'update:inviteUid',
	'update:inviteRoleTitle',
	'invite',
	'start-edit-layer',
	'delete-layer',
	'open-layer-user-picker',
	'submit-layer',
	'switch-add-user-type',
	'perform-search',
	'update-search-id',
	'update-tmp-username',
	'update-tmp-gender',
	'update-tmp-birthday',
	'confirm-formal-user-add',
	'confirm-tmp-user-add',
	'delete-relation-member',
])

const selectedUid = computed(() => String(props.selectedNode?.member_uid || props.selectedNode?.node_id || '').trim())
const displayName = computed(() => getMemberName(selectedUid.value))
const selectedMemberAvatar = computed(() => getMemberAvatar(selectedUid.value))
const showExpandParent = computed(() => !props.selectedNodeParentExpanded && (props.selectedNode?.lastExpandDirection === 'root' || props.selectedNode?.lastExpandDirection === 'child'))
const showCloseParent = computed(() => !!props.selectedNodeParentExpanded && (props.selectedNode?.lastExpandDirection === 'root' || props.selectedNode?.lastExpandDirection === 'child'))
const showExpandChild = computed(() => !props.selectedNodeChildExpanded && (props.selectedNode?.lastExpandDirection === 'root' || props.selectedNode?.lastExpandDirection === 'parent'))
const showCloseChild = computed(() => !!props.selectedNodeChildExpanded && (props.selectedNode?.lastExpandDirection === 'root' || props.selectedNode?.lastExpandDirection === 'parent'))
const showCareerShareScope = computed(() => props.selectedCareerVisibleToGuest || props.selectedCareerVisibleToMembers)
const localAddUserUseTmp = ref(!!props.addUserUseTmp)
const localSearchId = ref(String(props.searchId || '').trim())
const localAddTmpUserData = ref({
	username: String(props.addTmpUserData?.username || '').trim(),
	gender_index: Number(props.addTmpUserData?.gender_index || 1),
	birthday: String(props.addTmpUserData?.birthday || '').trim(),
})

watch(() => props.addUserUseTmp, value => {
	localAddUserUseTmp.value = !!value
})

watch(() => props.searchId, value => {
	localSearchId.value = String(value || '').trim()
})

watch(() => props.addTmpUserData, value => {
	localAddTmpUserData.value = {
		username: String(value?.username || '').trim(),
		gender_index: Number(value?.gender_index || 1),
		birthday: String(value?.birthday || '').trim(),
	}
}, { deep: true })

const normalizedParentLayerManageList = computed(() => normalizeLayerManageList(props.parentLayerManageList, 'parent'))
const normalizedChildLayerManageList = computed(() => normalizeLayerManageList(props.childLayerManageList, 'child'))
const parentBoxParentMembers = computed(() => mergeLayerMembers(normalizedParentLayerManageList.value, 'parent_members'))
const parentBoxChildMembers = computed(() => mergeLayerMembers(normalizedParentLayerManageList.value, 'child_members'))
const childBoxParentMembers = computed(() => mergeLayerMembers(normalizedChildLayerManageList.value, 'parent_members'))
const childBoxChildMembers = computed(() => mergeLayerMembers(normalizedChildLayerManageList.value, 'child_members'))
const resolvedAddUserUseTmp = computed(() => localAddUserUseTmp.value)
const resolvedSearchId = computed(() => localSearchId.value)
const resolvedSearchResults = computed(() => Array.isArray(props.searchResults) ? props.searchResults : [])
const resolvedAddTmpUserData = computed(() => localAddTmpUserData.value)
const addRelationTargetLabel = computed(() => {
	if (props.layerEditorDirection === 'parent') {
		return '上级/同级'
	}
	return '父级/下级'
})
const resolvedTmpGenderIndex = computed(() => Number(localAddTmpUserData.value?.gender_index || 1))

function getMemberUserinfo(uid) {
	const safeUid = String(uid || '').trim()
	return props.getUserinfo ? (props.getUserinfo(safeUid) || {}) : {}
}

function getMemberName(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) {
		return '未知成员'
	}
	const userinfo = getMemberUserinfo(safeUid)
	return String(userinfo.nickname || userinfo.username || safeUid).trim() || safeUid
}

function getMemberAvatar(uid) {
	const userinfo = getMemberUserinfo(uid)
	return userinfo.avatar_display_url || userinfo.avatar || userinfo.avatar_url || '/static/navigationbar/profile.png'
}

function isCurrentSelected(uid) {
	return String(uid || '').trim() === selectedUid.value
}

function normalizeLayerMemberList(memberList = [], fallbackUidList = [], fallbackLayerId = '') {
	const sourceList = Array.isArray(memberList) ? memberList : []
	const fallbackList = Array.isArray(fallbackUidList) ? fallbackUidList : []
	const mergedList = [...sourceList]
	fallbackList.forEach(uid => {
		const safeUid = String(uid || '').trim()
		if (!safeUid) {
			return
		}
		const exists = mergedList.some(item => String(item?.uid || '').trim() === safeUid)
		if (!exists) {
			mergedList.push({ uid: safeUid, layer_id: String(fallbackLayerId || '').trim() })
		}
	})
	return mergedList.map(item => ({ uid: String(item?.uid || '').trim(), layer_id: String(item?.layer_id || fallbackLayerId || '').trim() })).filter(item => item.uid)
}

function normalizeLayerManageList(layerList = [], direction = 'parent') {
	const safeList = Array.isArray(layerList) ? layerList : []
	const currentUid = selectedUid.value
	return safeList.map(layerItem => {
		const rawParentUidList = Array.isArray(layerItem?.parent_uids_list) ? layerItem.parent_uids_list : []
		const rawChildUidList = Array.isArray(layerItem?.child_uids_list) ? layerItem.child_uids_list : []
		const shouldAppendCurrentToParent = direction === 'child' && currentUid
		const shouldAppendCurrentToChild = direction === 'parent' && currentUid
		return {
			...layerItem,
			parent_members: normalizeLayerMemberList(layerItem?.parent_members, shouldAppendCurrentToParent ? [currentUid, ...rawParentUidList] : rawParentUidList, String(layerItem?.layer_id || '').trim()),
			child_members: normalizeLayerMemberList(layerItem?.child_members, shouldAppendCurrentToChild ? [currentUid, ...rawChildUidList] : rawChildUidList, String(layerItem?.layer_id || '').trim()),
		}
	})
}

function mergeLayerMembers(layerList = [], key = 'parent_members') {
	const memberMap = new Map()
	const safeLayerList = Array.isArray(layerList) ? layerList : []
	safeLayerList.forEach(layerItem => {
		const memberList = Array.isArray(layerItem?.[key]) ? layerItem[key] : []
		memberList.forEach(member => {
			const safeUid = String(member?.uid || '').trim()
			if (!safeUid || memberMap.has(safeUid)) {
				return
			}
			memberMap.set(safeUid, { uid: safeUid, layer_id: String(member?.layer_id || layerItem?.layer_id || '').trim() })
		})
	})
	return Array.from(memberMap.values())
}

function updateSearchID(event) {
	return event?.detail?.value ?? event?.target?.value ?? ''
}

function handleSwitchAddUserType(type = 'registry') {
	localAddUserUseTmp.value = type === 'tmp'
	emit('switch-add-user-type', type)
}

function handleSearchIdInput(event) {
	const nextValue = String(updateSearchID(event) || '')
	localSearchId.value = nextValue
	emit('update-search-id', nextValue)
}

function handleTmpUsernameInput(event) {
	const nextValue = String(updateSearchID(event) || '')
	localAddTmpUserData.value = {
		...localAddTmpUserData.value,
		username: nextValue,
	}
	emit('update-tmp-username', nextValue)
}

function handleTmpGenderChange(event) {
	const nextValue = Number(event?.detail?.value || 1)
	localAddTmpUserData.value = {
		...localAddTmpUserData.value,
		gender_index: nextValue,
	}
	emit('update-tmp-gender', nextValue)
}

function handleTmpBirthdayChange(event) {
	const nextValue = String(event?.detail?.value || '').trim()
	localAddTmpUserData.value = {
		...localAddTmpUserData.value,
		birthday: nextValue,
	}
	emit('update-tmp-birthday', nextValue)
}
</script>

<style scoped>
.tree-right-menu-mask { position: fixed; left: 0; top: 0; right: 0; bottom: 0; background: rgba(10, 18, 28, 0.26); z-index: 50; display: flex; justify-content: flex-end; }
.tree-right-menu-popup { width: 50vw; min-width: 320rpx; max-width: 520rpx; height: 100vh; overflow-y: auto; overflow-x: hidden; padding: 26rpx 22rpx 34rpx; background: linear-gradient(180deg, rgba(255, 251, 244, 0.98) 0%, rgba(249, 241, 232, 0.98) 100%); box-shadow: -18rpx 0 42rpx rgba(39, 25, 17, 0.18); box-sizing: border-box; }
.right-menu-userinfo { display: flex; align-items: center; gap: 16rpx; padding-bottom: 18rpx; border-bottom: 2rpx solid rgba(138, 109, 59, 0.08); }
.title-avatar { width: 74rpx; height: 74rpx; border-radius: 50%; overflow: hidden; background: #eadcc9; flex-shrink: 0; }
.title-avatar-img { width: 100%; height: 100%; }
.title-copy { flex: 1; min-width: 0; }
.title-username { font-size: 28rpx; font-weight: 700; color: #5f3621; line-height: 1.3; word-break: break-all; }
.title-uid-row { margin-top: 6rpx; display: flex; align-items: center; gap: 12rpx; flex-wrap: wrap; }
.title-uid { font-size: 20rpx; color: #9c7f65; word-break: break-all; }
.title-uid-copy { padding: 4rpx 12rpx; border-radius: 999rpx; background: rgba(138, 75, 42, 0.08); font-size: 20rpx; color: #8a4b2a; line-height: 1.4; flex-shrink: 0; }
.title-back { font-size: 22rpx; font-weight: 600; color: #8a4b2a; flex-shrink: 0; }
.menu-buttons-group { margin-top: 18rpx; display: flex; flex-direction: column; gap: 12rpx; }
.section-buttons { margin-top: 0; }
.menu-button { width: 100%; padding: 0 18rpx; min-height: 82rpx; border-radius: 18rpx; background: rgba(138, 75, 42, 0.07); color: #724929; font-size: 24rpx; font-weight: 600; border: 2rpx solid rgba(138, 109, 59, 0.08); box-sizing: border-box; display: flex; align-items: center; justify-content: center; text-align: center; }
.menu-button-primary { background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); color: #fff; border-color: transparent; }
.org-menu-section,.org-meta-card,.org-invite-panel,.org-selected-user-card { margin-top: 18rpx; padding: 18rpx; border-radius: 22rpx; background: rgba(255, 252, 246, 0.9); border: 2rpx solid rgba(138, 109, 59, 0.08); box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.5); box-sizing: border-box; }
.org-menu-section-title,.section-title,.placeholder-title,.org-selected-user-title,.org-invite-title { font-size: 24rpx; font-weight: 700; color: #6f4528; line-height: 1.4; }
.org-node-summary-grid { margin-top: 18rpx; display: grid; grid-template-columns: 1fr 1fr; gap: 12rpx; }
.org-node-summary-card { padding: 18rpx; border-radius: 18rpx; background: rgba(255, 252, 246, 0.9); border: 2rpx solid rgba(138, 109, 59, 0.08); box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.5); box-sizing: border-box; display: flex; flex-direction: column; gap: 8rpx; }
.org-node-summary-card.wide { grid-column: span 2; }
.org-node-summary-label,.org-meta-label,.org-invite-desc,.placeholder-desc,.family-member-subname { font-size: 20rpx; color: #9c7f65; line-height: 1.5; }
.org-node-summary-value,.org-meta-value,.org-selected-user-meta { font-size: 24rpx; font-weight: 600; color: #5f3621; line-height: 1.5; word-break: break-all; }
.ellipsis { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.org-meta-card { display: flex; flex-direction: column; gap: 12rpx; }
.org-meta-card-head { display: flex; align-items: center; justify-content: space-between; }
.org-meta-row { display: flex; justify-content: space-between; gap: 12rpx; align-items: center; padding-bottom: 10rpx; border-bottom: 1rpx solid rgba(138, 75, 42, 0.08); }
.org-meta-row:last-child { padding-bottom: 0; border-bottom: none; }
.org-invite-panel,.org-selected-user-card { display: flex; flex-direction: column; gap: 12rpx; }
.org-input { width: 100%; padding: 20rpx 22rpx; border-radius: 18rpx; background: rgba(138, 75, 42, 0.05); border: 2rpx solid rgba(138, 109, 59, 0.08); font-size: 24rpx; color: #6f4528; box-sizing: border-box; }
.family-group,.family-placeholder-group { margin-top: 18rpx; }
.family-loading-box,
.family-section { padding: 18rpx; border-radius: 20rpx; background: rgba(138, 75, 42, 0.05); border: 2rpx solid rgba(138, 109, 59, 0.06); }
.family-section-header { margin-bottom: 14rpx; }
.section-title { font-size: 24rpx; font-weight: 700; color: #6f4528; }
.member-row { display: flex; gap: 16rpx; align-items: flex-start; flex-wrap: wrap; }
.two-row { justify-content: flex-start; }
.child-row-scroll { overflow-x: auto; overflow-y: visible; margin-top: 12rpx; padding: 10rpx 0 8rpx; scrollbar-width: none; -ms-overflow-style: none; }
.child-row-scroll::-webkit-scrollbar { display: none; width: 0; height: 0; }
.child-row { flex-wrap: nowrap; justify-content: flex-start; }
.family-member { width: 130rpx; display: flex; flex-direction: column; align-items: center; gap: 8rpx; flex-shrink: 0; }
.small-member { width: 112rpx; }
.family-member-avatar { width: 68rpx; height: 68rpx; border-radius: 50%; background: #eadcc9; }
.member-avatar-wrap { position: relative; }
.member-close { position: absolute; right: -8rpx; top: -8rpx; width: 30rpx; height: 30rpx; border-radius: 50%; background: #bf4337; color: #fff; font-size: 22rpx; line-height: 30rpx; text-align: center; }
.member-add-action,
.add-avatar { width: 68rpx; height: 68rpx; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: rgba(138, 75, 42, 0.09); border: 2rpx dashed rgba(138, 109, 59, 0.26); font-size: 34rpx; font-weight: 700; color: #8a4b2a; }
.add-member-card { justify-content: center; }
.family-member-name { font-size: 20rpx; line-height: 1.4; text-align: center; color: #5f3621; word-break: break-all; }
.new-family-section { border-style: dashed; }
.org-layer-box { display: flex; flex-direction: column; gap: 14rpx; }
.org-layer-block { display: flex; flex-direction: column; gap: 10rpx; }
.org-layer-label { font-size: 20rpx; color: #8e745d; line-height: 1.4; }
.org-layer-empty { min-width: 112rpx; padding: 18rpx 12rpx; border-radius: 16rpx; background: rgba(138, 75, 42, 0.06); font-size: 20rpx; line-height: 1.5; text-align: center; color: #8e745d; box-sizing: border-box; }
.switch-box { display: flex; gap: 10rpx; margin-top: 8rpx; }
.switch-button { flex: 1; height: 74rpx; line-height: 74rpx; border-radius: 16rpx; background: rgba(138, 75, 42, 0.06); color: #8b6b4e; font-size: 22rpx; border: 2rpx solid rgba(138, 109, 59, 0.08); }
.switch-button.active { background: rgba(138, 75, 42, 0.14); color: #6d4020; }
.search-section,
.tmp-user-form { display: flex; flex-direction: column; gap: 12rpx; }
.search-row { display: flex; gap: 10rpx; }
.search-input,
.form-input,
.birthday-picker { flex: 1; min-height: 76rpx; padding: 0 18rpx; border-radius: 16rpx; background: rgba(255, 255, 255, 0.78); border: 2rpx solid rgba(138, 109, 59, 0.08); font-size: 22rpx; color: #5f3621; box-sizing: border-box; display: flex; align-items: center; }
.result-item { display: flex; align-items: center; gap: 12rpx; padding: 14rpx; border-radius: 16rpx; background: rgba(138, 75, 42, 0.04); }
.result-avatar-wrap { width: 64rpx; height: 64rpx; border-radius: 50%; overflow: hidden; flex-shrink: 0; }
.result-avatar { width: 100%; height: 100%; }
.result-copy { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6rpx; }
.result-name { font-size: 22rpx; font-weight: 600; color: #5f3621; word-break: break-all; }
.result-meta,
.empty-tips,
.form-label { font-size: 20rpx; color: #8e745d; }
.result-button { min-width: 96rpx; height: 68rpx; line-height: 68rpx; padding: 0 18rpx; border-radius: 14rpx; background: rgba(138, 75, 42, 0.12); color: #6d4020; font-size: 22rpx; border: none; }
.form-item { display: flex; flex-direction: column; gap: 8rpx; }
.radio-row { display: flex; gap: 22rpx; padding: 8rpx 0; }
.radio-label { font-size: 22rpx; color: #5f3621; }
.confirm-button { margin-top: 6rpx; }
.tmp-user-tip { font-size: 22rpx; line-height: 1.8; color: #8b7057; }
.privacy-group { gap: 16rpx; }
.privacy-hero-card { padding: 22rpx 20rpx; border-radius: 24rpx; background: linear-gradient(135deg, rgba(125, 79, 48, 0.95) 0%, rgba(92, 53, 29, 0.98) 100%); box-shadow: 0 18rpx 36rpx rgba(74, 43, 24, 0.18); display: flex; flex-direction: column; gap: 10rpx; }
.privacy-hero-eyebrow { font-size: 20rpx; letter-spacing: 2rpx; color: rgba(255, 241, 221, 0.72); }
.privacy-hero-title { font-size: 30rpx; font-weight: 700; line-height: 1.45; color: #fff7ed; }
.privacy-hero-desc { font-size: 21rpx; line-height: 1.7; color: rgba(255, 241, 221, 0.86); }
.privacy-panel { padding: 18rpx; border-radius: 22rpx; background: rgba(255, 252, 246, 0.9); border: 2rpx solid rgba(138, 109, 59, 0.08); box-shadow: inset 0 1rpx 0 rgba(255, 255, 255, 0.5); display: flex; flex-direction: column; gap: 14rpx; }
.privacy-panel-head { display: flex; align-items: center; justify-content: space-between; gap: 12rpx; }
.privacy-panel-title { font-size: 24rpx; font-weight: 700; color: #6f4528; }
.privacy-loading-text { font-size: 20rpx; color: #9c7f65; }
.setting-switch-item { display: flex; align-items: center; justify-content: space-between; gap: 18rpx; padding: 18rpx 20rpx; border-radius: 18rpx; background: rgba(255, 255, 255, 0.78); border: 2rpx solid rgba(138, 109, 59, 0.08); }
.setting-switch-label-wrap { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6rpx; }
.setting-switch-label { font-size: 22rpx; font-weight: 600; color: #5f3621; line-height: 1.6; }
.small-switch { transform: scale(0.9); transform-origin: right center; }
.privacy-setting-item { background: linear-gradient(180deg, rgba(255, 249, 241, 0.96) 0%, rgba(248, 239, 228, 0.92) 100%); border-color: rgba(138, 109, 59, 0.1); }
.career-share-scope-box { display: flex; flex-direction: column; gap: 12rpx; padding: 16rpx 18rpx; border-radius: 18rpx; background: rgba(138, 75, 42, 0.05); border: 2rpx solid rgba(138, 109, 59, 0.08); }
.career-share-scope-title { font-size: 22rpx; font-weight: 700; color: #724929; }
.career-share-scope-actions { display: flex; gap: 12rpx; }
.career-share-scope-btn { flex: 1; padding: 16rpx 14rpx; border-radius: 16rpx; text-align: center; font-size: 22rpx; font-weight: 600; color: #8a6d3b; background: rgba(255, 252, 246, 0.92); border: 2rpx solid rgba(138, 109, 59, 0.12); }
.career-share-scope-btn.active { color: #fff9f0; background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); border-color: transparent; box-shadow: 0 10rpx 20rpx rgba(111, 86, 71, 0.16); }
.career-share-scope-btn.disabled { opacity: 0.6; }
.career-share-scope-current { font-size: 20rpx; line-height: 1.6; color: #8e745d; word-break: break-all; }
.setting-item-disabled { opacity: 0.6; }
.privacy-tip-box { padding: 18rpx 20rpx; border-radius: 20rpx; background: rgba(138, 75, 42, 0.05); border: 2rpx dashed rgba(138, 109, 59, 0.12); display: flex; flex-direction: column; gap: 8rpx; }
.privacy-tip-title { font-size: 22rpx; font-weight: 700; color: #724929; }
.privacy-tip-desc { font-size: 20rpx; line-height: 1.7; color: #8e745d; }
.org-info-actions.compact { margin-top: 12rpx; display: flex; gap: 12rpx; flex-wrap: wrap; }
.org-tree-action-chip { display: inline-flex; align-items: center; justify-content: center; gap: 10rpx; min-height: 72rpx; padding: 0 22rpx; border-radius: 999rpx; box-sizing: border-box; background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%); color: #fff; font-size: 24rpx; font-weight: 600; box-shadow: 0 10rpx 24rpx rgba(74, 43, 24, 0.16); }
.org-tree-action-chip.secondary { background: rgba(138, 75, 42, 0.08); color: #724929; box-shadow: none; }
.org-tree-action-chip.danger { background: rgba(176, 56, 32, 0.12); color: #b03820; box-shadow: none; }
</style>
