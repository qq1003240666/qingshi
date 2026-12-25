<template>
	<view v-if="visible" class="tag-mask" @click="close">
		<view class="tag-dialog" @click.stop>
			<view class="tag-head">
				<text class="tag-title vus-fs-14 vus-fw-700">设置成员标签</text>
				<text class="tag-close" @click="close">×</text>
			</view>

			<!-- 只展示当前点开右侧菜单的成员，不支持切换目标 -->
			<view class="tag-member-bar">
				<image class="tag-member-avatar" :src="memberAvatar || defaultAvatar" mode="aspectFill"></image>
				<view class="tag-member-info">
					<text class="tag-member-name vus-fs-12 vus-fw-600">{{ memberName }}</text>
					<text class="tag-member-current vus-fs-10">当前标签：{{ originalTag || '未设置' }}</text>
				</view>
			</view>

			<view class="tag-body">
				<text class="tag-section-title vus-fs-11 vus-fw-600">选择标签</text>
				<view v-if="loading" class="tag-status">
					<text class="vus-fs-12">加载标签选项...</text>
				</view>
				<view v-else-if="loadError" class="tag-status">
					<text class="vus-fs-12">{{ loadError }}</text>
					<text class="tag-retry vus-fs-12" @click="loadTagOptions">点击重试</text>
				</view>
				<view v-else-if="!tagOptions.length" class="tag-status">
					<text class="vus-fs-12">组织暂未设置成员标签选项</text>
					<text class="tag-status-tip vus-fs-10">可先在「编辑组织信息」中添加标签选项</text>
				</view>
				<view v-else class="tag-option-list">
					<view
						class="tag-option"
						:class="{ active: selectedTag === '' }"
						@click="selectTag('')"
					>
						<text class="tag-option-text vus-fs-11">不设置</text>
						<text v-if="selectedTag === ''" class="tag-option-check vus-fs-11">✓</text>
					</view>
					<view
						v-for="opt in tagOptions"
						:key="opt"
						class="tag-option"
						:class="{ active: selectedTag === opt }"
						@click="selectTag(opt)"
					>
						<text class="tag-option-text vus-fs-11">{{ opt }}</text>
						<text v-if="selectedTag === opt" class="tag-option-check vus-fs-11">✓</text>
					</view>
				</view>
			</view>

			<view class="tag-footer">
				<view class="tag-footer-btn" @click="close">
					<text class="vus-fs-12 vus-fw-700">取消</text>
				</view>
				<view
					class="tag-footer-btn primary"
					:class="{ disabled: !canSave }"
					@click="saveTag"
				>
					<text class="vus-fs-12 vus-fw-700">{{ saving ? '保存中...' : '保存' }}</text>
				</view>
			</view>
		</view>
	</view>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { requestEditOrgMemberTag } from '../services/organizationApi'
import { getOrgInfo } from '@/utils/orgCache'

const props = defineProps({
	visible: { type: Boolean, default: false },
	orgId: { type: String, default: '' },
	// 当前点开右侧菜单的成员卡片：{ uid, nickname, avatar, role }
	member: { type: Object, default: () => ({}) },
	// 组织预设标签库，可由父组件从 orgCache 直接传入
	tagOptions: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:visible', 'saved'])

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(false)
const loadError = ref('')
const saving = ref(false)
const tagOptions = ref([])
const selectedTag = ref('')

const memberUid = computed(() => String(props.member?.uid || '').trim())
const memberName = computed(() => String(props.member?.nickname || '').trim() || (memberUid.value ? `用户${memberUid.value.slice(-6)}` : '未知成员'))
const memberAvatar = computed(() => String(props.member?.avatar || '').trim())
const originalTag = computed(() => String(props.member?.role || '').trim())
const canSave = computed(() => !saving.value && !!memberUid.value && selectedTag.value !== originalTag.value)

watch(() => props.visible, (val) => {
	if (val) {
		selectedTag.value = originalTag.value
		loadError.value = ''
		saving.value = false
		if (Array.isArray(props.tagOptions) && props.tagOptions.length) {
			tagOptions.value = props.tagOptions.filter(item => String(item || '').trim())
			loading.value = false
		} else {
			loadTagOptions()
		}
	} else {
		tagOptions.value = []
		loading.value = false
		loadError.value = ''
	}
})

watch(() => props.member?.uid, () => {
	if (props.visible) {
		selectedTag.value = originalTag.value
	}
})

async function loadTagOptions() {
	const orgId = String(props.orgId || '').trim()
	if (!orgId) {
		loadError.value = '缺少组织 ID'
		return
	}
	loading.value = true
	loadError.value = ''
	try {
		const profile = await getOrgInfo(orgId)
		const options = Array.isArray(profile?.tag_options) ? profile.tag_options : []
		tagOptions.value = options.map(item => String(item || '').trim()).filter(Boolean)
	} catch (e) {
		loadError.value = '加载标签选项失败'
	} finally {
		loading.value = false
	}
}

function selectTag(tag) {
	selectedTag.value = String(tag || '').trim()
}

function close() {
	if (saving.value) return
	emit('update:visible', false)
}

async function saveTag() {
	if (!canSave.value) {
		if (!saving.value && selectedTag.value === originalTag.value) {
			close()
		}
		return
	}
	const orgId = String(props.orgId || '').trim()
	if (!orgId || !memberUid.value) return
	saving.value = true
	try {
		const response = await requestEditOrgMemberTag({
			org_id: orgId,
			uid: memberUid.value,
			tag: selectedTag.value
		})
		if (response?.code === 200) {
			uni.showToast({ title: '保存成功', icon: 'success' })
			emit('saved', { uid: memberUid.value, tag: selectedTag.value })
			emit('update:visible', false)
		} else {
			uni.showToast({ title: response?.message || '设置成员标签失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误，请重试', icon: 'none' })
	} finally {
		saving.value = false
	}
}
</script>

<style scoped>
.tag-mask {
	position: fixed;
	inset: 0;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 215;
}

.tag-dialog {
	width: 620rpx;
	max-height: 84vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, #fbf3ea 100%);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.tag-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 22rpx 28rpx;
	border-bottom: 2rpx solid rgba(208, 184, 156, 0.24);
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.tag-title {
	color: var(--vus-primary-dark);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.tag-close {
	color: var(--vus-text-placeholder);
	font-size: 40rpx;
	line-height: 1;
	padding: 0 8rpx;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.tag-member-bar {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx 28rpx;
	background: rgba(138, 109, 59, 0.05);
	border-bottom: 1rpx solid rgba(208, 184, 156, 0.2);
}

.tag-member-avatar {
	width: 76rpx;
	height: 76rpx;
	border-radius: 50%;
	background: #eee5d8;
	flex-shrink: 0;
}

.tag-member-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.tag-member-name {
	color: var(--vus-primary-dark);
}

.tag-member-current {
	color: var(--vus-text-secondary);
}

.tag-body {
	flex: 1;
	padding: 20rpx 28rpx 24rpx;
	overflow-y: auto;
	max-height: 52vh;
}

.tag-section-title {
	color: var(--vus-text-secondary);
	display: block;
	margin-bottom: 14rpx;
}

.tag-status {
	text-align: center;
	padding: 40rpx 0;
	color: var(--vus-text-secondary);
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	align-items: center;
}

.tag-status-tip {
	color: var(--vus-text-placeholder);
}

.tag-retry {
	color: var(--vus-accent);
}

.tag-option-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}

.tag-option {
	min-width: 150rpx;
	padding: 14rpx 22rpx;
	border-radius: 999rpx;
	background: #f6ede4;
	border: 2rpx solid rgba(138, 109, 59, 0.16);
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	box-sizing: border-box;
}

.tag-option-text {
	color: #8a786e;
	line-height: 1.2;
}

.tag-option-check {
	color: transparent;
	line-height: 1.2;
}

.tag-option.active {
	background: linear-gradient(135deg, #b08a4f 0%, #8a6d3b 100%);
	border-color: #8a6d3b;
	box-shadow: 0 6rpx 14rpx rgba(138, 109, 59, 0.28);
}

.tag-option.active .tag-option-text,
.tag-option.active .tag-option-check {
	color: #ffffff;
	font-weight: 700;
}

.tag-footer {
	display: flex;
	gap: 14rpx;
	padding: 18rpx 28rpx;
	border-top: 2rpx solid rgba(208, 184, 156, 0.24);
}

.tag-footer-btn {
	flex: 1;
	text-align: center;
	padding: 16rpx 0;
	border-radius: 999rpx;
	background: #f7eee3;
	color: #7a5032;
	border: 2rpx solid var(--vus-border-base);
}

.tag-footer-btn.primary {
	background: linear-gradient(135deg, #b08a4f 0%, #8a6d3b 100%);
	color: #ffffff;
	border-color: transparent;
}

.tag-footer-btn.primary .vus-fs-12 {
	color: #ffffff;
}

.tag-footer-btn.disabled {
	opacity: 0.55;
}

.tag-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.tag-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
