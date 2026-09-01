<template>
	<view class="menu-buttons-group family-placeholder-group">
		<text class="placeholder-title">添加成员</text>
		<text class="placeholder-desc">当前准备为 {{ currentUid || '当前成员' }} 添加{{ addFamilyTargetLabel }}成员。</text>
		<view class="switch-box">
			<button class="switch-button" :class="{ active: !addUserUseTmp }" @click.stop="$emit('switch-add-user-type', 'registry')">已注册用户</button>
			<button class="switch-button" :class="{ active: addUserUseTmp }" @click.stop="$emit('switch-add-user-type', 'tmp')">临时用户</button>
		</view>

		<!-- 已注册用户搜索 -->
		<view v-if="!addUserUseTmp" class="search-section">
			<view class="search-row">
				<input class="search-input" :value="searchId" placeholder="输入 UID 或手机号" @input="$emit('update-search-id', parseInputValue($event))" @confirm="$emit('perform-search')" />
				<button class="result-button" @click.stop="$emit('perform-search')">搜索</button>
			</view>
			<view v-for="item in searchResults" :key="item.uid" class="result-item">
				<view class="result-avatar-wrap">
					<image class="result-avatar" :src="item.avatar_display_url || item.avatar || item.avatar_url || '/static/navigationbar/profile.png'" mode="aspectFill"></image>
				</view>
				<view class="result-copy">
					<text class="result-name">{{ item.nickname || item.username || item.uid }}</text>
					<text class="result-meta">{{ item.uid }}</text>
				</view>
				<button class="result-button" @click.stop="$emit('confirm-formal-user-add', item.uid)">添加</button>
			</view>
			<view v-if="searchId && !searchResults.length" class="empty-tips">没有找到匹配的已注册用户</view>
		</view>

		<!-- 临时用户表单 -->
		<view v-else class="tmp-user-form">
			<view class="form-item">
				<text class="form-label">用户名</text>
				<input class="form-input" :value="addTmpUserData.username || ''" placeholder="输入对方用户名" @input="$emit('update-tmp-username', parseInputValue($event))" />
			</view>
			<view class="form-item">
				<text class="form-label">性别</text>
				<radio-group class="radio-row" @change="handleTmpGenderChange">
					<label class="radio-label">
						<radio :value="1" color="#4299e1" :checked="resolvedTmpGenderIndex === 1" :disabled="genderSelectLocked && resolvedTmpGenderIndex !== 1" /> 男
					</label>
					<label class="radio-label">
						<radio :value="2" color="#ff6b8b" :checked="resolvedTmpGenderIndex === 2" :disabled="genderSelectLocked && resolvedTmpGenderIndex !== 2" /> 女
					</label>
				</radio-group>
			</view>
			<view class="form-item">
				<text class="form-label">出生日期</text>
				<picker mode="date" :value="addTmpUserData.birthday || ''" start="1000-01-01" end="2249-12-31" fields="day" @change="$emit('update-tmp-birthday', $event.detail.value || '')">
					<view class="birthday-picker">{{ addTmpUserData.birthday || '未设置' }}</view>
				</picker>
			</view>
			<button class="menu-button confirm-button" @click.stop="$emit('confirm-tmp-user-add')">确认添加</button>
			<text class="tmp-user-tip">这里设置需要添加用户的基础信息，再审批完成后，您将成为这个临时用户的管理员，可以帮助这个临时用户修改头像、编辑生涯经历信息，或为这个用户添加其他亲属信息。</text>
		</view>
	</view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	currentUid: { type: String, default: '' },
	addFamilyContext: { type: Object, default: () => ({}) },
	addUserUseTmp: { type: Boolean, default: false },
	searchId: { type: String, default: '' },
	searchResults: { type: Array, default: () => [] },
	addTmpUserData: { type: Object, default: () => ({}) },
})

const emit = defineEmits([
	'switch-add-user-type',
	'perform-search',
	'update-search-id',
	'update-tmp-username',
	'update-tmp-gender',
	'update-tmp-birthday',
	'confirm-formal-user-add',
	'confirm-tmp-user-add',
])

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

const addFamilyTargetLabel = computed(() => {
	const familyType = String(props.addFamilyContext?.familyType || '').trim()
	const relationship = String(props.addFamilyContext?.relationship || '').trim()
	if (familyType === 'parent') {
		if (relationship === 'man') return '父'
		if (relationship === 'woman') return '母'
		return '兄弟姐妹'
	}
	if (familyType === 'child') {
		if (relationship === 'man') return '丈夫'
		if (relationship === 'woman') return '妻子'
		return '子女'
	}
	if (relationship === 'man') return '父/夫'
	if (relationship === 'woman') return '母/妻'
	return '子女/兄弟姐妹'
})

function parseInputValue(event) {
	return event?.detail?.value ?? event?.target?.value ?? ''
}

function handleTmpGenderChange(event) {
	if (genderSelectLocked.value) {
		emit('update-tmp-gender', fixedGenderIndex.value)
		return
	}
	emit('update-tmp-gender', Number(event?.detail?.value || 1))
}
</script>

<style scoped>
.menu-buttons-group {
	margin-top: 18rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.family-placeholder-group {
	padding: 10rpx 4rpx;
}

.placeholder-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #5f3621;
}

.placeholder-desc {
	display: block;
	margin-top: 8rpx;
	font-size: 21rpx;
	line-height: 1.6;
	color: #8e745d;
}

.switch-box {
	display: flex;
	gap: 10rpx;
	margin-top: 8rpx;
}

.switch-button {
	flex: 1;
	height: 74rpx;
	line-height: 74rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
	color: #8b6b4e;
	font-size: 22rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.switch-button.active {
	background: rgba(138, 75, 42, 0.14);
	color: #6d4020;
}

.search-section,
.tmp-user-form {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.search-row {
	display: flex;
	gap: 10rpx;
}

.search-input,
.form-input,
.birthday-picker {
	flex: 1;
	min-height: 76rpx;
	padding: 0 18rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.78);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	font-size: 22rpx;
	color: #5f3621;
	display: flex;
	align-items: center;
}

.result-item {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 14rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
}

.result-avatar-wrap {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	overflow: hidden;
	flex-shrink: 0;
}

.result-avatar {
	width: 100%;
	height: 100%;
}

.result-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.result-name {
	font-size: 22rpx;
	font-weight: 600;
	color: #5f3621;
	word-break: break-all;
}

.result-meta,
.empty-tips,
.form-label {
	font-size: 20rpx;
	color: #8e745d;
}

.result-button {
	min-width: 96rpx;
	height: 68rpx;
	line-height: 68rpx;
	padding: 0 18rpx;
	border-radius: 14rpx;
	background: rgba(138, 75, 42, 0.12);
	color: #6d4020;
	font-size: 22rpx;
	border: none;
}

.form-item {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
}

.radio-row {
	display: flex;
	gap: 22rpx;
	padding: 8rpx 0;
}

.radio-label {
	font-size: 22rpx;
	color: #5f3621;
}

.menu-button {
	width: 100%;
	padding: 0 18rpx;
	height: 82rpx;
	line-height: 82rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.07);
	color: #724929;
	font-size: 24rpx;
	font-weight: 600;
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
}

.confirm-button {
	margin-top: 6rpx;
}

.tmp-user-tip {
	font-size: 22rpx;
	line-height: 1.8;
	color: #8b7057;
}
</style>
