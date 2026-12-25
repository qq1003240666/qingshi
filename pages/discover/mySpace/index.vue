<template>
	<view class="myspace-root">
	<scroll-view
		scroll-y
		class="myspace-page"
		show-scrollbar="false"
		enhanced
		refresher-enabled
		:refresher-triggered="refreshing"
		@refresherrefresh="handleRefresherRefresh"
	>
		<view class="myspace-hero">
			<view class="folio-lines" aria-hidden="true"></view>
			<view class="myspace-hero-main">
				<text class="myspace-eyebrow">记录与分享</text>
				<text class="myspace-title vus-fw-700">个人主页</text>
				<text class="myspace-desc">上传网页压缩包，审核通过后即可分享你的主页。</text>
			</view>
			<view class="myspace-hero-seal">
				<text class="myspace-hero-seal-text">主页</text>
			</view>
		</view>

		<view class="myspace-quota-card">
			<view class="myspace-quota-head">
				<view class="myspace-quota-info">
					<text class="vus-fs-13 vus-fw-700">空间配额</text>
					<text class="myspace-quota-text vus-fs-10">已用 {{ quota.space_used }} / 共 {{ quota.space_total }} 个空间</text>
				</view>
				<view class="myspace-quota-actions">
					<view v-if="quota.is_admin" class="myspace-admin-btn" @click="goToAdmin">
						<text class="vus-fs-10 vus-fw-600">审核管理</text>
					</view>
					<view class="myspace-create-btn" @click="openAgreementPopup">
						<text class="vus-fs-10 vus-fw-600">新建主页</text>
					</view>
				</view>
			</view>
			<view class="myspace-quota-track">
				<view class="myspace-quota-fill" :style="{ width: quotaPercent + '%' }"></view>
			</view>
		</view>

		<view v-if="loading" class="myspace-status-block">
			<text class="vus-fs-13">正在加载主页列表...</text>
		</view>
		<view v-else-if="!homepageList.length" class="myspace-empty">
			<view class="myspace-empty-icon">
				<image class="space-art" src="/static/icons/myspace.png" mode="aspectFit" lazy-load />
			</view>
			<text class="myspace-empty-title vus-fs-14 vus-fw-700">还没有个人主页</text>
			<text class="myspace-empty-desc vus-fs-10">上传一个静态网站 ZIP 压缩包，把想展示的内容做成自己的个人主页。</text>
			<button class="myspace-secondary-btn vus-fs-12 vus-fw-700" @click="openAgreementPopup">去新建</button>
		</view>

		<view v-else>
			<view class="myspace-section-head">
				<view class="myspace-section-bar"></view>
				<text class="myspace-section-title vus-fs-12 vus-fw-700">我的主页</text>
				<text class="myspace-section-count vus-fs-10">共 {{ homepageList.length }} 个</text>
			</view>
			<view v-for="item in homepageList" :key="item.homepage_id" class="myspace-card" @click="goToDetail(item)">
				<view class="myspace-card-cover">
					<text class="myspace-card-cover-text">{{ getTitleInitial(item.title) }}</text>
				</view>
				<view class="myspace-card-body">
					<view class="myspace-card-head">
						<text class="myspace-card-title vus-fs-13 vus-fw-700">{{ item.title || '未命名主页' }}</text>
						<view v-if="getReleaseInfo(item)" class="myspace-status-tag myspace-release-tag" :style="{ color: getReleaseInfo(item).color, background: getReleaseInfo(item).bg }">
							<text class="vus-fs-10">{{ getReleaseInfo(item).text }}</text>
						</view>
						<view class="myspace-status-tag" :style="{ color: getHomepageStatus(item.status).color, background: getHomepageStatus(item.status).bg }">
							<text class="vus-fs-10">{{ getHomepageStatus(item.status).text }}</text>
						</view>
					</view>
					<view class="myspace-card-owner">
						<image
							v-if="getOwnerInfo(item.of_uid).avatar_url"
							class="myspace-owner-avatar"
							:src="getOwnerInfo(item.of_uid).avatar_url"
							mode="aspectFill"
							@error="handleOwnerAvatarError(item.of_uid)"
						></image>
						<view v-else class="myspace-owner-avatar myspace-owner-avatar-placeholder">
							<text class="myspace-owner-initial vus-fs-10">{{ getOwnerInitial(item.of_uid) }}</text>
						</view>
						<text class="myspace-owner-name vus-fs-10">归属 {{ getOwnerInfo(item.of_uid).nickname || item.of_uid || '--' }}</text>
					</view>
					<text v-if="item.description" class="myspace-card-desc vus-fs-10">{{ item.description }}</text>
					<view class="myspace-card-meta">
						<text class="vus-fs-10">v{{ item.version || 1 }} · 访问 {{ item.view_count || 0 }} 次</text>
						<text class="vus-fs-10">创建于 {{ formatDateTime(item.created_at) }}</text>
					</view>
				</view>
			</view>
		</view>

	</scroll-view>

	<!-- 协议弹窗（放在 scroll-view 外，避免小程序内 fixed 定位受滚动容器约束） -->
	<view v-if="agreementVisible" class="myspace-mask" @click="closeAgreementPopup">
		<view class="myspace-dialog" @click.stop>
			<view class="myspace-dialog-head">
				<text class="vus-fs-14 vus-fw-700">个人主页服务协议</text>
				<text class="myspace-dialog-close" @click="closeAgreementPopup">×</text>
			</view>
			<scroll-view scroll-y class="myspace-agreement-body" show-scrollbar="false" enhanced>
				<text v-if="agreementLoading" class="vus-fs-12">正在加载协议内容...</text>
				<text v-else class="myspace-agreement-text vus-fs-12">{{ agreement.content || '暂无协议内容' }}</text>
			</scroll-view>
			<view v-if="agreement.version" class="myspace-agreement-meta">
				<text class="vus-fs-10">协议版本 {{ agreement.version }} · ZIP 不超过 {{ formatSizeText(agreement.max_zip_size) }} · 解压后不超过 {{ formatSizeText(agreement.max_unpacked_size) }}</text>
			</view>
			<view class="myspace-dialog-actions">
				<view class="myspace-dialog-btn secondary" @click="closeAgreementPopup">
					<text class="vus-fs-12 vus-fw-600">暂不同意</text>
				</view>
				<view class="myspace-dialog-btn primary" :class="{ disabled: agreementLoading }" @click="handleAgree">
					<text class="vus-fs-12 vus-fw-600">我已阅读并同意</text>
				</view>
			</view>
		</view>
	</view>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { getUserinfo } from '@/utils/userCache'
import { logInfo } from '@/utils/logger'
import { formatDateTime, formatSizeText, getHomepageReleaseStatus, getHomepageStatus } from './shared'

const loading = ref(false)
const refreshing = ref(false)
const quota = ref({ space_total: 0, space_used: 0, is_admin: false })
const homepageList = ref([])
const ownerMap = ref({})

const quotaPercent = computed(() => {
	const total = Number(quota.value.space_total || 0)
	const used = Number(quota.value.space_used || 0)
	if (!total) {
		return 0
	}
	return Math.min(100, Math.max(0, Math.round((used / total) * 100)))
})

function getTitleInitial(title) {
	return String(title || '主').trim().slice(0, 1) || '主'
}

function getOwnerInfo(uid) {
	return ownerMap.value[String(uid || '').trim()] || {}
}

// 已发布主页存在待审新版本时展示额外标签
function getReleaseInfo(item) {
	const releaseStatus = String(item?.release_status || '').trim()
	if (!releaseStatus) {
		return null
	}
	return getHomepageReleaseStatus(releaseStatus)
}

function getOwnerInitial(uid) {
	const info = getOwnerInfo(uid)
	return String(info.nickname || '用').slice(0, 1)
}

function handleOwnerAvatarError(uid) {
	// 头像加载失败时回退到昵称首字占位
	const safeUid = String(uid || '').trim()
	if (!safeUid || !ownerMap.value[safeUid]) {
		return
	}
	ownerMap.value = {
		...ownerMap.value,
		[safeUid]: { ...ownerMap.value[safeUid], avatar_url: '' }
	}
}

async function loadOwnerInfos(list) {
	const uidList = []
	list.forEach((item) => {
		const uid = String(item?.of_uid || '').trim()
		if (uid && !uidList.includes(uid)) {
			uidList.push(uid)
		}
	})
	if (!uidList.length) {
		return
	}
	const infos = await Promise.all(uidList.map(async (uid) => {
		const info = await getUserinfo(uid).catch(() => ({}))
		return {
			uid,
			nickname: String(info?.nickname || ''),
			avatar_url: String(info?.avatar_display_url || info?.avatar || info?.avatar_url || '')
		}
	}))
	const nextMap = {}
	infos.forEach((info) => {
		nextMap[info.uid] = { nickname: info.nickname, avatar_url: info.avatar_url }
	})
	ownerMap.value = nextMap
}

const agreementVisible = ref(false)
const agreementLoading = ref(false)
const agreement = ref({ content: '', version: '', max_zip_size: 0, max_unpacked_size: 0, default_space_quota: 0 })

async function loadQuota() {
	const response = await httpRequest('/homepage/get_quota')
	if (response?.code !== 200) {
		return
	}
	quota.value = {
		space_total: Number(response?.data?.space_total || 0),
		space_used: Number(response?.data?.space_used || 0),
		is_admin: Boolean(response?.data?.is_admin)
	}
}

async function loadHomepageList() {
	loading.value = true
	try {
		const response = await httpRequest('/homepage/get_my_list', { page: 1, page_size: 50 })
		if (response?.code !== 200) {
			homepageList.value = []
			return
		}
		homepageList.value = Array.isArray(response?.data?.homepage_list) ? response.data.homepage_list : []
		await loadOwnerInfos(homepageList.value)
	} finally {
		loading.value = false
	}
}

async function loadData() {
	await Promise.all([loadQuota(), loadHomepageList()])
}

async function handleRefresherRefresh() {
	refreshing.value = true
	await loadData()
	refreshing.value = false
}

function goToDetail(item) {
	const homepageId = String(item?.homepage_id || '').trim()
	if (!homepageId) {
		uni.showToast({ title: '主页信息异常', icon: 'none' })
		return
	}
	uni.navigateTo({ url: `/pages/discover/mySpace/detail?homepage_id=${encodeURIComponent(homepageId)}` })
}

function goToAdmin() {
	uni.navigateTo({ url: '/pages/discover/mySpace/admin' })
}

async function openAgreementPopup() {
	agreementVisible.value = true
	agreementLoading.value = true
	try {
		const response = await httpRequest('/homepage/get_agreement', {}, { needAccessToken: false })
		if (response?.code !== 200) {
			agreement.value = { content: '', version: '', max_zip_size: 0, max_unpacked_size: 0, default_space_quota: 0 }
			return
		}
		agreement.value = {
			content: String(response?.data?.content || '').trim(),
			version: String(response?.data?.version || '').trim(),
			max_zip_size: Number(response?.data?.max_zip_size || 0),
			max_unpacked_size: Number(response?.data?.max_unpacked_size || 0),
			default_space_quota: Number(response?.data?.default_space_quota || 0)
		}
		logInfo('加载主页协议成功', { version: agreement.value.version })
	} finally {
		agreementLoading.value = false
	}
}

function closeAgreementPopup() {
	agreementVisible.value = false
}

function handleAgree() {
	if (agreementLoading.value) {
		return
	}
	closeAgreementPopup()
	uni.navigateTo({ url: '/pages/discover/mySpace/create' })
}

onShow(() => {
	loadData()
})
</script>

<style scoped>
.myspace-page {
	min-height: 100vh;
	padding: 24rpx;
	box-sizing: border-box;
	background:
		radial-gradient(circle at top right, rgba(214, 170, 122, 0.22), transparent 30%),
		linear-gradient(180deg, var(--vus-bg-panel) 0%, #f9f3e9 36%, #f4ebdc 100%);
}

.myspace-hero,
.myspace-quota-card,
.myspace-card,
.myspace-empty,
.myspace-status-block {
	box-sizing: border-box;
	background: var(--vus-surface-card);
	border-radius: 30rpx;
	box-shadow: var(--vus-shadow-sm);
	border: 2rpx solid rgba(208, 184, 156, 0.18);
}

.myspace-hero {
	position: relative;
	overflow: hidden;
	padding: 30rpx;
	background: linear-gradient(115deg, #fffaf1, #f2e2ce);
	margin-bottom: 24rpx;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
	border-top: 5rpx double #cbb28f;
}

@keyframes hero-fade-in {
	from { opacity: 0; transform: translateY(12rpx); }
	to   { opacity: 1; transform: translateY(0); }
}

.myspace-hero-main {
	position: relative;
	z-index: 1;
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.folio-lines {
	position: absolute;
	inset: 10rpx;
	border: 4rpx double rgba(157, 113, 63, 0.22);
	border-radius: 20rpx;
	pointer-events: none;
}

.myspace-hero-seal {
	position: relative;
	z-index: 1;
	width: 86rpx;
	height: 86rpx;
	border-radius: 12rpx;
	background: #9b4733;
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: inset 0 0 0 5rpx #9b4733, inset 0 0 0 7rpx #ffe9cd;
	transform: rotate(-6deg);
	flex-shrink: 0;
}

.myspace-hero-seal-text {
	font-size: 26rpx;
	line-height: 1;
	letter-spacing: 2rpx;
	font-weight: 700;
	color: #fff7ee;
}

.myspace-eyebrow {
	position: relative;
	z-index: 1;
	align-self: flex-start;
	border-left: 4rpx solid #9b4733;
	padding-left: 12rpx;
	font-size: 23rpx;
	letter-spacing: 2rpx;
	color: var(--vus-accent);
}

.myspace-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	font-size: 44rpx;
	line-height: 1.25;
	letter-spacing: 2rpx;
	color: var(--vus-primary-dark);
}

.myspace-desc,
.myspace-quota-text,
.myspace-card-desc,
.myspace-card-meta,
.myspace-empty-desc {
	line-height: 1.7;
	color: var(--vus-text-secondary);
}

.myspace-quota-card {
	padding: 28rpx;
	margin-bottom: 24rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}

.myspace-quota-head {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 16rpx;
}

.myspace-quota-info {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	color: var(--vus-primary-dark);
}

.myspace-quota-track {
	height: 10rpx;
	border-radius: 999rpx;
	background: rgba(126, 82, 52, 0.12);
	overflow: hidden;
}

.myspace-quota-fill {
	height: 100%;
	border-radius: 999rpx;
	background: linear-gradient(90deg, #b98a5e 0%, var(--vus-accent) 100%);
	box-shadow: 0 2rpx 8rpx rgba(126, 82, 52, 0.28);
	transition: width 0.3s ease;
}

.myspace-section-head {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin: 4rpx 4rpx 18rpx;
}

.myspace-section-bar {
	width: 6rpx;
	height: 26rpx;
	border-radius: 6rpx;
	background: linear-gradient(180deg, #c99a6b 0%, var(--vus-accent) 100%);
}

.myspace-section-title {
	color: var(--vus-primary-dark);
	letter-spacing: 1rpx;
}

.myspace-section-count {
	margin-left: auto;
	color: #a18d7f;
}

.myspace-quota-actions {
	display: flex;
	align-items: center;
	gap: 14rpx;
	flex-shrink: 0;
}

.myspace-create-btn,
.myspace-admin-btn {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 14rpx 24rpx;
	border-radius: 999rpx;
	line-height: 1;
	transition: transform 0.2s ease, opacity 0.2s ease;
}

.myspace-create-btn:active,
.myspace-admin-btn:active {
	transform: scale(0.97);
	opacity: 0.9;
}

.myspace-create-btn {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
	box-shadow: 0 12rpx 24rpx rgba(126, 82, 52, 0.2);
}

.myspace-admin-btn {
	background: #f2e3d7;
	color: var(--vus-accent);
}

.myspace-status-block,
.myspace-empty {
	padding: 80rpx 28rpx;
	text-align: center;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
}

.myspace-empty-title {
	color: var(--vus-primary-dark);
}

.myspace-secondary-btn {
	width: 220rpx;
	height: 88rpx;
	line-height: 88rpx;
	border-radius: 999rpx;
	background: #fff7f0;
	color: #7a5032;
	border: 2rpx solid var(--vus-border-base);
	margin-top: 12rpx;
}

.myspace-secondary-btn::after {
	border: none;
}

.myspace-card {
	padding: 24rpx;
	margin-bottom: 20rpx;
	display: flex;
	align-items: stretch;
	gap: 20rpx;
	transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.myspace-card:active {
	transform: scale(0.99);
	box-shadow: 0 8rpx 22rpx rgba(63, 47, 31, 0.08);
}

.myspace-card-cover {
	width: 96rpx;
	height: 96rpx;
	border-radius: 22rpx;
	background: linear-gradient(135deg, #f6e7d7 0%, #d9b48c 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	box-shadow: inset 0 0 0 2rpx rgba(255, 250, 243, 0.55);
}

.myspace-card-cover-text {
	font-size: 34rpx;
	font-weight: 700;
	color: var(--vus-accent);
	line-height: 1;
}

.myspace-card-body {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	justify-content: center;
}

.myspace-empty-icon {
	width: 120rpx;
	height: 120rpx;
	border-radius: 50%;
	background: radial-gradient(circle at 30% 25%, #f8ead9 0%, #e2c3a4 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 14rpx 30rpx rgba(126, 82, 52, 0.14);
	margin-bottom: 6rpx;
}

.space-art { width: 68rpx; height: 68rpx; }

.myspace-card-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.myspace-card-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	flex: 1;
	min-width: 0;
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.myspace-status-tag {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	line-height: 1;
	flex-shrink: 0;
}

.myspace-release-tag {
	padding: 6rpx 14rpx;
	font-size: 20rpx;
}

.myspace-card-owner {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.myspace-owner-avatar {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: rgba(214, 170, 122, 0.24);
}

.myspace-owner-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.myspace-owner-initial {
	color: var(--vus-accent);
	line-height: 1;
}

.myspace-owner-name {
	color: var(--vus-text-secondary);
}

.myspace-card-meta {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

/* 弹窗 */
.myspace-mask {
	position: fixed;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	width: 100%;
	height: 100%;
	background: rgba(40, 28, 22, 0.55);
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 210;
}

.myspace-dialog {
	width: 640rpx;
	max-width: calc(100vw - 72rpx);
	max-height: 84vh;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-bg-card) 0%, #fbf3ea 100%);
	box-shadow: 0 24rpx 56rpx rgba(63, 47, 31, 0.18);
	border: 2rpx solid rgba(208, 184, 156, 0.32);
	display: flex;
	flex-direction: column;
	overflow: hidden;
	padding: 30rpx;
	box-sizing: border-box;
	gap: 20rpx;
}

.myspace-dialog-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	color: var(--vus-primary-dark);
}

.myspace-dialog-close {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: var(--qs-brand-deep);
	flex-shrink: 0;
}

.myspace-agreement-body {
	/* 小程序 scroll-view 必须有确定高度才会内部滚动，max-height 不会裁剪内容 */
	height: 52vh;
	overflow: hidden;
	padding: 20rpx;
	box-sizing: border-box;
	border-radius: 20rpx;
	background: rgba(255, 255, 255, 0.86);
	border: 2rpx solid rgba(208, 184, 156, 0.24);
}

.myspace-agreement-text {
	line-height: 1.9;
	color: var(--vus-primary-dark);
	white-space: pre-wrap;
	word-break: break-all;
}

.myspace-agreement-meta {
	line-height: 1.6;
	color: var(--vus-text-secondary);
}

.myspace-dialog-actions {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16rpx;
}

.myspace-dialog-btn {
	min-height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	line-height: 1;
}

.myspace-dialog-btn.primary {
	background: linear-gradient(135deg, var(--vus-accent) 0%, var(--vus-accent) 100%);
	color: var(--vus-bg-card);
}

.myspace-dialog-btn.secondary {
	background: rgba(211, 174, 127, 0.16);
	color: var(--vus-accent);
}

.myspace-dialog-btn.disabled {
	opacity: 0.6;
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.myspace-page {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px;
		box-sizing: border-box;
	}

	.myspace-hero {
		padding: 28px 32px;
		border-radius: 16px;
	}

	.myspace-quota-card {
		padding: 20px 24px;
		border-radius: 16px;
	}

	.myspace-secondary-btn {
		width: 160px;
		height: 48px;
		line-height: 48px;
	}

	.myspace-page :deep(.uni-scroll-view-content > *:has(.myspace-section-head)) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 16px;
	}

	.myspace-page :deep(.uni-scroll-view-content > *:has(.myspace-section-head) > .myspace-section-head) {
		grid-column: 1 / -1;
	}

	.myspace-card {
		height: 100%;
		margin-bottom: 0;
		padding: 16px;
		gap: 12px;
		border-radius: 16px;
		align-items: flex-start;
	}

	.myspace-card-cover {
		width: 56px;
		height: 56px;
		border-radius: 12px;
	}

	.myspace-card-cover-text {
		font-size: 20px;
	}

	.myspace-card-head {
		justify-content: flex-start;
		flex-wrap: wrap;
	}

	.myspace-card-meta {
		flex-direction: column;
		align-items: flex-start;
		gap: 4px;
	}

	.myspace-mask {
		padding: 24px;
		box-sizing: border-box;
	}

	.myspace-dialog {
		width: 640px;
		max-width: 640px;
		margin: 0 auto;
		padding: 24px;
		border-radius: 16px;
	}

	.myspace-agreement-body {
		height: 420px;
	}
}
/* #endif */

.myspace-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.myspace-card { background: var(--vus-surface-card); border: var(--qs-stroke); border-radius: var(--qs-round); box-shadow: var(--vus-shadow-sm); }
@media (orientation: landscape) and (max-height: 540px) {
	.myspace-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.myspace-card { border-radius: 14px; padding: 14px; }
}
</style>
