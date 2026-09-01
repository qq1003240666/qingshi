<template>
	<view v-if="visible" class="org-info-mask" @click="handleClose">
		<view class="org-info-dialog" @click.stop>
			<view class="org-info-head">
				<view class="org-info-head-copy">
					<text class="org-info-title">{{ editing ? '编辑组织信息' : '组织基本信息' }}</text>
					<text class="org-info-subtitle">{{ editing ? '修改组织名称、成立时间、标签、成员角色和头像' : '查看当前组织的名称、成立时间、状态和标签' }}</text>
				</view>
				<view class="org-info-close" @click="handleClose">×</view>
			</view>

			<scroll-view class="org-info-scroll" scroll-y>
				<template v-if="!editing">
					<view class="org-profile-hero org-info-section avatar-section readonly-hero">
						<image class="org-info-avatar" :src="previewAvatar" mode="aspectFill"></image>
						<view class="org-info-avatar-copy centered">
							<text class="org-info-avatar-name centered">{{ orgData.org_name || '未命名组织' }}</text>
						</view>
					</view>

					<view class="org-info-card-grid">
						<view class="org-info-section info-card wide">
							<text class="org-info-label">组织标签</text>
							<view v-if="readonlyLabelList.length" class="org-info-tag-list readonly-list">
								<view v-for="item in readonlyLabelList" :key="item" class="org-info-tag-chip readonly">
									<text class="org-info-tag-text">{{ item }}</text>
								</view>
							</view>
							<text v-else class="org-info-value">暂无组织标签</text>
						</view>
						<view class="org-info-section info-card compact-card">
							<text class="org-info-label">组织成立时间</text>
							<text class="org-info-value">{{ orgData.establishday || '未填写' }}</text>
						</view>
						<view class="org-info-section info-card compact-card">
							<text class="org-info-label">组织人数</text>
							<text class="org-info-value">{{ Number(orgData.member_count || 0) }}</text>
						</view>
						<view class="org-info-section info-card compact-card">
							<text class="org-info-label">组织状态</text>
							<text class="org-info-value">{{ orgData.is_dissolved ? '已解散' : '未解散' }}</text>
							<text v-if="orgData.is_dissolved" class="org-info-value">{{ orgData.dissolved_at || '未填写解散时间' }}</text>
						</view>
						<view class="org-info-section info-card compact-card">
							<text class="org-info-label">组织生涯事件数量</text>
							<text class="org-info-value">{{ Number(eventCount || 0) }}</text>
						</view>
						<view class="org-info-section info-card wide">
							<text class="org-info-label">组织成员角色</text>
							<view v-if="readonlyRoleList.length" class="org-info-tag-list readonly-list">
								<view v-for="tag in readonlyRoleList" :key="tag" class="org-info-tag-chip readonly">
									<text class="org-info-tag-text">{{ tag }}</text>
								</view>
							</view>
							<text v-else class="org-info-value">暂无组织成员角色</text>
						</view>
					</view>
				</template>

				<template v-else>
					<view class="org-edit-panel hero-edit-panel">
						<view class="org-edit-hero-row">
							<image class="org-info-avatar" :src="previewAvatar" mode="aspectFill"></image>
							<view class="org-edit-hero-copy">
								<text class="org-edit-title">组织头像</text>
								<text class="org-edit-desc">建议使用清晰方形图，便于关系树和列表展示</text>
								<view class="org-info-upload-btn" @click="chooseOrgAvatar">更换头像</view>
							</view>
						</view>
					</view>

					<view class="org-edit-panel">
						<text class="org-info-label">组织名称</text>
						<input v-model="draft.org_name" class="org-info-input" type="text" maxlength="30" placeholder="请输入组织名称" />
						<text class="org-info-label">组织标签</text>
						<view class="org-info-tag-row edit-tag-row">
							<input v-model="labelInput" class="org-info-input slim" type="text" maxlength="12" confirm-type="done" placeholder="输入组织标签后添加" @confirm="addLabel" />
							<view class="org-info-upload-btn small" @click.stop="addLabel">添加</view>
						</view>
						<view v-if="draft.label.length" class="org-info-tag-list elevated-list">
							<view v-for="item in draft.label" :key="item" class="org-info-tag-chip warm-chip">
								<text class="org-info-tag-text">{{ item }}</text>
								<text class="org-info-tag-remove" @click="removeLabel(item)">×</text>
							</view>
						</view>
						<text v-else class="org-info-empty-tip">还没有组织标签</text>
					</view>

					<view class="org-edit-panel split-panel">
						<view class="split-section">
							<text class="org-info-label">组织成立时间</text>
							<picker mode="date" :value="draft.establishday" @change="draft.establishday = String($event?.detail?.value || '').trim()">
								<view class="org-info-picker">{{ draft.establishday || '请选择组织成立时间' }}</view>
							</picker>
						</view>
						<view class="split-section dissolve-section">
							<view class="org-switch-row">
								<text class="org-info-label">组织是否解散</text>
								<switch :checked="draft.is_dissolved" @change="handleDissolvedSwitchChange"></switch>
							</view>
							<picker v-if="draft.is_dissolved" mode="date" :value="draft.dissolved_at" @change="draft.dissolved_at = String($event?.detail?.value || '').trim()">
								<view class="org-info-picker">{{ draft.dissolved_at || '请选择组织解散时间' }}</view>
							</picker>
						</view>
					</view>

					<view class="org-edit-panel">
						<view class="org-edit-panel-head">
							<text class="org-info-label">组织成员角色</text>
							<text class="org-edit-desc">用短标签维护组织内常见成员角色，例如创始人、师父、学员、顾问、成员</text>
						</view>
						<view class="org-info-tag-row edit-tag-row">
							<input v-model="roleInput" class="org-info-input slim" type="text" maxlength="12" confirm-type="done" placeholder="输入成员角色后添加" @confirm="addRole" />
							<view class="org-info-upload-btn small" @click.stop="addRole">添加</view>
						</view>
						<view v-if="draft.tag_options.length" class="org-info-tag-list elevated-list">
							<view v-for="tag in draft.tag_options" :key="tag" class="org-info-tag-chip">
								<text class="org-info-tag-text">{{ tag }}</text>
								<text class="org-info-tag-remove" @click="removeRole(tag)">×</text>
							</view>
						</view>
						<text v-else class="org-info-empty-tip">还没有组织成员角色</text>
					</view>
				</template>

				<view class="org-info-footer">
					<view class="org-info-btn secondary" @click="handleViewCareer">查看组织生涯</view>
					<view v-if="showViewTreeButton" class="org-info-btn secondary" @click="handleViewTree">查看组织关系树</view>
					<view v-if="canManage && !editing" class="org-info-btn primary" @click="startEdit">编辑</view>
					<template v-if="canManage && editing">
						<view class="org-info-btn light" @click="cancelEdit">取消</view>
						<view class="org-info-btn primary" @click="submitEdit">保存</view>
					</template>
					<view v-if="!canManage" class="org-info-btn light" @click="handleClose">关闭</view>
				</view>

				<view class="org-preview-danger-zone">
					<text class="org-preview-danger-tip">{{ deleteTip }}</text>
					<view v-if="canDelete" class="org-info-btn danger org-preview-delete-btn" @click="handleDelete">删除组织</view>
				</view>
			</scroll-view>
		</view>
	</view>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { chooseLocalImagesForPreview } from '@/utils/upload'

const props = defineProps({
	visible: { type: Boolean, default: false },
	orgData: { type: Object, default: () => ({}) },
	eventCount: { type: Number, default: 0 },
	defaultAvatar: { type: String, default: '/static/navigationbar/profile.png' },
	showViewTreeButton: { type: Boolean, default: true },
	deleteTip: { type: String, default: '只有在组织中没有其他成员，且没有关联经历时，才可以删除该组织。' },
	saveOrgInfo: { type: Function, default: null },
	viewCareer: { type: Function, default: null },
	viewTree: { type: Function, default: null },
	deleteOrg: { type: Function, default: null },
})

const emit = defineEmits(['close'])

const editing = ref(false)
const labelInput = ref('')
const roleInput = ref('')
const draft = reactive({
	org_name: '',
	avatar: '',
	avatarLocalPath: '',
	avatarFileName: '',
	label: [],
	establishday: '',
	is_dissolved: false,
	dissolved_at: '',
	tag_options: [],
})

const canManage = computed(() => Boolean(props.orgData?.is_manager))
const canDelete = computed(() => Boolean(props.orgData?.can_delete))
const readonlyLabelList = computed(() => Array.isArray(props.orgData?.label) ? props.orgData.label.map(item => String(item || '').trim()).filter(Boolean) : [])
const readonlyRoleList = computed(() => Array.isArray(props.orgData?.tag_options) ? props.orgData.tag_options.map(item => String(item || '').trim()).filter(Boolean) : [])
const previewAvatar = computed(() => String(draft.avatarLocalPath || draft.avatar || props.orgData?.avatar || props.defaultAvatar).trim() || props.defaultAvatar)

function normalizeTagList(list = []) {
	const nextList = []
	for (const item of Array.isArray(list) ? list : []) {
		const safeText = String(item || '').trim()
		if (safeText && !nextList.includes(safeText)) {
			nextList.push(safeText)
		}
	}
	return nextList
}

function getTodayDateText() {
	const now = new Date()
	const year = now.getFullYear()
	const month = String(now.getMonth() + 1).padStart(2, '0')
	const day = String(now.getDate()).padStart(2, '0')
	return `${year}-${month}-${day}`
}

function syncDraft() {
	draft.org_name = String(props.orgData?.org_name || '').trim()
	draft.avatar = String(props.orgData?.avatar || '').trim()
	draft.avatarLocalPath = ''
	draft.avatarFileName = ''
	draft.label = normalizeTagList(props.orgData?.label || [])
	draft.establishday = String(props.orgData?.establishday || '').trim()
	draft.is_dissolved = Boolean(props.orgData?.is_dissolved)
	draft.dissolved_at = String(props.orgData?.dissolved_at || '').trim()
	draft.tag_options = normalizeTagList(props.orgData?.tag_options || [])
	labelInput.value = ''
	roleInput.value = ''
}

watch(() => props.visible, value => {
	if (value) {
		syncDraft()
		editing.value = false
	}
})

function handleClose() {
	editing.value = false
	emit('close')
}

function handleViewCareer() {
	props.viewCareer?.()
	emit('close')
}

function handleViewTree() {
	props.viewTree?.()
	emit('close')
}

function startEdit() {
	syncDraft()
	editing.value = true
}

function cancelEdit() {
	syncDraft()
	editing.value = false
}

function addLabel() {
	const safeTag = String(labelInput.value || '').trim()
	if (!safeTag) {
		uni.showToast({ title: '请输入组织标签', icon: 'none' })
		return
	}
	draft.label = normalizeTagList([...(draft.label || []), safeTag])
	labelInput.value = ''
}

function removeLabel(tag = '') {
	const safeTag = String(tag || '').trim()
	draft.label = (draft.label || []).filter(item => item !== safeTag)
}

function addRole() {
	const safeTag = String(roleInput.value || '').trim()
	if (!safeTag) {
		uni.showToast({ title: '请输入成员角色', icon: 'none' })
		return
	}
	draft.tag_options = normalizeTagList([...(draft.tag_options || []), safeTag])
	roleInput.value = ''
}

function removeRole(tag = '') {
	const safeTag = String(tag || '').trim()
	draft.tag_options = (draft.tag_options || []).filter(item => item !== safeTag)
}

function handleDissolvedSwitchChange(event) {
	const nextValue = !!event?.detail?.value
	draft.is_dissolved = nextValue
	draft.dissolved_at = nextValue ? (String(draft.dissolved_at || '').trim() || getTodayDateText()) : ''
}

async function chooseOrgAvatar() {
	const chooseResult = await chooseLocalImagesForPreview({
		count: 1,
		maxFileSizeBytes: 5 * 1024 * 1024,
		maxFileSizeMessage: '头像不能超过5M',
	})
	if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
		return
	}
	draft.avatarLocalPath = String(chooseResult.data[0]?.filePath || '').trim()
	draft.avatarFileName = String(chooseResult.data[0]?.fileName || '').trim()
	if (draft.avatarLocalPath) {
		draft.avatar = ''
	}
}

async function submitEdit() {
	if (!String(draft.org_name || '').trim()) {
		uni.showToast({ title: '请输入组织名称', icon: 'none' })
		return
	}
	if (draft.is_dissolved && !String(draft.dissolved_at || '').trim()) {
		uni.showToast({ title: '已解散组织必须填写解散时间', icon: 'none' })
		return
	}
	const success = await props.saveOrgInfo?.({
		org_name: String(draft.org_name || '').trim(),
		label: normalizeTagList(draft.label || []),
		establishday: String(draft.establishday || '').trim(),
		is_dissolved: !!draft.is_dissolved,
		dissolved_at: String(draft.dissolved_at || '').trim(),
		tag_options: normalizeTagList(draft.tag_options || []),
		avatarLocalPath: String(draft.avatarLocalPath || '').trim(),
		avatarFileName: String(draft.avatarFileName || '').trim(),
	})
	if (success) {
		editing.value = false
		syncDraft()
	}
}

async function handleDelete() {
	const success = await props.deleteOrg?.()
	if (success) {
		handleClose()
	}
}
</script>

<style scoped>
.org-info-mask { position: fixed; inset: 0; z-index: 120; display: flex; align-items: center; justify-content: center; padding: 28rpx; background: rgba(42, 27, 20, 0.34); }
.org-info-dialog { width: 680rpx; max-width: calc(100vw - 56rpx); max-height: 82vh; padding: 26rpx; border-radius: 30rpx; background: linear-gradient(180deg, rgba(255, 251, 244, 0.99) 0%, rgba(247, 239, 226, 0.99) 100%); box-shadow: 0 24rpx 58rpx rgba(58, 33, 21, 0.16); box-sizing: border-box; display: flex; flex-direction: column; gap: 18rpx; }
.org-info-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20rpx; }
.org-info-head-copy { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 10rpx; }
.org-info-title { font-size: 34rpx; font-weight: 700; color: #5f3621; line-height: 1.4; }
.org-info-subtitle { font-size: 22rpx; line-height: 1.7; color: #8e745d; }
.org-info-close { width: 60rpx; height: 60rpx; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 34rpx; color: #8a4b2a; background: rgba(138, 75, 42, 0.08); flex-shrink: 0; }
.org-info-scroll { max-height: 58vh; min-height: 0; }
.org-profile-hero { display: flex; flex-direction: column; align-items: center; gap: 16rpx; padding: 18rpx 0 24rpx; }
.org-info-avatar { width: 132rpx; height: 132rpx; border-radius: 28rpx; background: #eadcc9; box-shadow: 0 14rpx 28rpx rgba(95, 54, 33, 0.12); }
.org-info-avatar-copy.centered { display: flex; justify-content: center; }
.org-info-avatar-name.centered { font-size: 34rpx; font-weight: 700; line-height: 1.4; color: #5f3621; text-align: center; }
.org-info-card-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18rpx; }
.org-info-section.info-card,.org-edit-panel { padding: 22rpx; border-radius: 22rpx; background: rgba(255, 255, 255, 0.72); border: 2rpx solid rgba(138, 109, 59, 0.08); box-sizing: border-box; display: flex; flex-direction: column; gap: 12rpx; }
.org-info-section.info-card.compact-card { padding: 18rpx 20rpx; gap: 8rpx; }
.org-info-section.info-card.wide { grid-column: span 2; }
.org-info-label { font-size: 22rpx; font-weight: 700; color: #7a5b3f; line-height: 1.5; }
.org-info-value { font-size: 24rpx; line-height: 1.7; color: #5f3621; word-break: break-all; }
.org-info-tag-list { display: flex; flex-wrap: wrap; gap: 10rpx; }
.org-info-tag-chip { padding: 8rpx 16rpx; border-radius: 999rpx; background: rgba(201, 132, 43, 0.12); }
.org-info-tag-chip.readonly { background: rgba(95, 54, 33, 0.10); }
.org-info-tag-chip.warm-chip { background: rgba(201, 132, 43, 0.12); }
.org-info-tag-text { font-size: 22rpx; line-height: 1.4; color: #8a4b2a; }
.org-info-footer { display: flex; flex-wrap: wrap; gap: 16rpx; }
.org-info-btn { flex: 1; min-width: 180rpx; min-height: 84rpx; border-radius: 22rpx; display: flex; align-items: center; justify-content: center; font-size: 26rpx; font-weight: 600; box-sizing: border-box; }
.org-info-btn.primary { background: linear-gradient(135deg, #8b5e34 0%, #b98453 100%); color: #fff; }
.org-info-btn.secondary { background: rgba(95, 54, 33, 0.08); color: #5f3621; }
.org-info-btn.light { background: rgba(138, 109, 59, 0.10); color: #7b624f; }
.org-info-btn.danger { background: linear-gradient(135deg, #b91c1c 0%, #ef4444 100%); color: #fff; }
.org-preview-danger-zone { padding-top: 8rpx; display: flex; flex-direction: column; gap: 14rpx; }
.org-preview-danger-tip { font-size: 22rpx; line-height: 1.8; color: #9a9188; }
.org-preview-delete-btn { width: 100%; }
.org-edit-panel.hero-edit-panel { padding: 0; background: transparent; border: none; }
.org-edit-hero-row { display: flex; align-items: center; gap: 18rpx; padding: 22rpx; border-radius: 22rpx; background: rgba(255, 255, 255, 0.72); border: 2rpx solid rgba(138, 109, 59, 0.08); }
.org-edit-hero-copy { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 10rpx; }
.org-edit-title { font-size: 24rpx; font-weight: 700; color: #5a321d; }
.org-edit-desc,.org-info-empty-tip { font-size: 22rpx; line-height: 1.6; color: #8d7967; }
.org-info-upload-btn { min-width: 132rpx; padding: 0 22rpx; min-height: 68rpx; border-radius: 18rpx; display: inline-flex; align-items: center; justify-content: center; background: rgba(138, 75, 42, 0.10); color: #8a4b2a; font-size: 22rpx; font-weight: 600; }
.org-info-upload-btn.small { min-height: 60rpx; min-width: 108rpx; }
.org-info-input,.org-info-picker { min-height: 82rpx; padding: 0 24rpx; border-radius: 20rpx; background: rgba(248, 241, 232, 0.92); font-size: 26rpx; color: #2f241d; display: flex; align-items: center; box-sizing: border-box; }
.org-info-input.slim { flex: 1; min-width: 0; }
.org-info-tag-row { display: flex; gap: 16rpx; align-items: center; }
.org-info-tag-row.edit-tag-row { align-items: center; }
.org-info-tag-remove { font-size: 24rpx; color: #8a4b2a; }
.elevated-list { padding-top: 4rpx; }
.split-panel { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18rpx; }
.split-section { display: flex; flex-direction: column; gap: 12rpx; }
.org-switch-row { display: flex; align-items: center; justify-content: space-between; gap: 14rpx; }

@media (max-width: 768px) {
	.org-info-dialog { max-height: 90vh; }
	.org-info-scroll { max-height: 62vh; }
	.org-info-card-grid,
	.split-panel { grid-template-columns: 1fr; }
	.org-info-section.info-card.wide { grid-column: span 1; }
	.org-edit-hero-row,
	.org-info-tag-row { flex-direction: column; align-items: stretch; }
}
</style>
