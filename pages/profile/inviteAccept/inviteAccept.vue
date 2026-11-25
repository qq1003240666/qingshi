<template>
	<view class="invite-accept-page">
		<h5-back-btn />
		<view class="invite-card">
			<!-- 加载中 -->
			<view v-if="loading" class="invite-state">
				<text class="invite-state-text">正在获取邀请信息...</text>
			</view>

			<!-- 邀请失效 -->
			<view v-else-if="invalidReason" class="invite-state">
				<text class="invite-state-title">邀请已失效</text>
				<text class="invite-state-text">{{ invalidReason }}</text>
				<view class="invite-btn secondary" @click="goHome">
					<text class="invite-btn-text secondary">返回首页</text>
				</view>
			</view>

			<!-- 邀请信息 -->
			<template v-else>
				<view class="invite-header">
					<image v-if="headerAvatar" class="invite-avatar" :src="headerAvatar" mode="aspectFill"></image>
					<view v-else class="invite-avatar invite-avatar-placeholder">
						<text class="invite-avatar-placeholder-text">{{ headerAvatarText }}</text>
					</view>
					<text class="invite-title">{{ inviteTitle }}</text>
					<text class="invite-role">{{ inviteSubtitle }}</text>
				</view>

				<view class="invite-family-preview">
					<text class="invite-family-text">{{ invitePreviewText }}</text>
				</view>

				<!-- 查看关系预览：与登录页共用 FamilyInvitePreviewPopup -->
				<view class="invite-btn secondary" @click="previewVisible = true">
					<text class="invite-btn-text secondary">查看关系预览</text>
				</view>

				<!-- 已登录：直接同意 / 取消 -->
				<template v-if="isLoggedIn">
					<view class="invite-btn primary" :class="{ disabled: submitting }" @click="handleAccept">
						<text class="invite-btn-text">{{ submitting ? '加入中...' : acceptButtonText }}</text>
					</view>
					<view class="invite-btn secondary" @click="handleCancel">
						<text class="invite-btn-text secondary">取消</text>
					</view>
				</template>

				<!-- 未登录：跳登录/注册 -->
				<template v-else>
					<text class="invite-login-tip">你还未登录，登录或注册后即可加入</text>
					<view class="invite-btn primary" @click="goLogin">
						<text class="invite-btn-text">去登录 / 注册</text>
					</view>
				</template>
			</template>
		</view>

		<!-- 邀请关系预览弹窗：与登录页查看家庭关系弹窗为同一组件 -->
		<FamilyInvitePreviewPopup
			:visible="previewVisible"
			:invite-kind="inviteKind"
			:inviter-uid="inviterUid"
			:family-id="String(inviteInfo?.family_id || '')"
			:family-type="String(inviteInfo?.family_type || '')"
			:role="String(inviteInfo?.role || '')"
			:family-role="String(inviteInfo?.family_role || '')"
			:family-layer-data="inviteInfo?.family_layer_data || null"
			:invite-type="String(inviteInfo?.invite_type || '')"
			:anchor-uid="String(inviteInfo?.anchor_uid || '')"
			:org-info="inviteKind === 'org' ? inviteInfo : null"
			:members="Array.isArray(inviteInfo?.members) ? inviteInfo.members : []"
			:my-uid="myUid"
			:confirm-text="isLoggedIn ? acceptButtonText : '去登录 / 注册'"
			:confirm-tip="isLoggedIn ? '请确认下面的家庭关系正确，确认后同意加入家庭' : '请确认下面的家庭关系正确，确认后继续登录注册'"
			@update:visible="(v) => (previewVisible = v)"
			@confirm-join="handlePreviewConfirm"
		/>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import FamilyInvitePreviewPopup from '@/pages/familytree/components/popup/FamilyInvitePreviewPopup.vue'
import { getUserinfo, getCachedUser } from '@/utils/userCache'
import { requestGetInviteInfo, requestAcceptFamilyInvite } from '@/pages/familytree/adapters/familyTreeApi'
import { requestGetOrgInviteInfo, requestAcceptOrgInvite } from '@/utils/organization/orgtreeApi'

// 邀请类型：family=族谱家庭邀请（scene=fir=xxx）；org=组织邀请（scene=oir=xxx）
const inviteKind = ref('')
const loading = ref(true)
const submitting = ref(false)
const invalidReason = ref('')
const recordId = ref('')
const rawScene = ref('')
const inviteInfo = ref({})

// 当前登录用户 uid：体验登录不算已注册，按未登录处理（关系图中心卡显示"您"）
const myUid = computed(() => {
	const uid = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	const experienceUid = String(APP_CONFIG.experienceUser?.uid || '').trim()
	return uid && uid !== experienceUid ? uid : ''
})

const isLoggedIn = computed(() => {
	const token = String(uni.getStorageSync(APP_CONFIG.storageKeys.accessToken) || '').trim()
	return Boolean(token && myUid.value)
})

// 邀请相关成员公开摘要 → uid 索引（未登录、本地无缓存时兜底头像与昵称）
const memberInfoMap = computed(() => {
	const map = {}
	const members = Array.isArray(inviteInfo.value?.members) ? inviteInfo.value.members : []
	members.forEach((item) => {
		const uid = String(item?.uid || '').trim()
		if (uid) map[uid] = item
	})
	return map
})

const inviterUid = computed(() => String(inviteInfo.value?.inviter_uid || '').trim())
const inviterInfo = computed(() => {
	const uid = inviterUid.value
	if (!uid) return {}
	const cached = getCachedUser(uid) || {}
	if (cached.uid) return cached
	return memberInfoMap.value[uid] || {}
})
const inviterName = computed(() => String(inviterInfo.value?.nickname || inviterInfo.value?.username || '').trim() || (inviteKind.value === 'org' ? '组织管理员' : '你的家人'))
const inviterAvatar = computed(() => String(inviterInfo.value?.avatar || inviterInfo.value?.avatar_url || '').trim())

const anchorUid = computed(() => String(inviteInfo.value?.anchor_uid || '').trim())
const anchorInfo = computed(() => (anchorUid.value ? getCachedUser(anchorUid.value) || {} : {}))
const anchorName = computed(() => String(anchorInfo.value?.nickname || anchorInfo.value?.username || '').trim() || '该成员')

// 头部展示：组织邀请优先显示组织头像，族谱邀请显示邀请人头像
const orgName = computed(() => String(inviteInfo.value?.org_name || '').trim())
const headerAvatar = computed(() => (inviteKind.value === 'org' ? String(inviteInfo.value?.org_avatar || '').trim() : '') || inviterAvatar.value)
const headerAvatarText = computed(() => (inviteKind.value === 'org' ? (orgName.value || '组').slice(0, 1) : inviterName.value.slice(0, 1)))

const inviteTitle = computed(() => (inviteKind.value === 'org' ? `${inviterName.value} 邀请你加入「${orgName.value || '组织'}」` : `${inviterName.value} 邀请你加入家庭`))
const inviteSubtitle = computed(() => {
	if (inviteKind.value === 'org') {
		return `你将成为 ${anchorName.value} 的「${String(inviteInfo.value?.direction_label || '下级').trim()}」`
	}
	return `你将以「${inviteInfo.value?.family_role || '家庭成员'}」的身份加入`
})

const isNewLayer = computed(() => {
	const familyId = String(inviteInfo.value?.family_id || '').trim()
	return familyId === 'new_parent' || familyId === 'new_child'
})
const familyMemberCount = computed(() => {
	const layer = inviteInfo.value?.family_layer_data
	if (!layer) return 0
	const parents = (layer.parent_uids_list || []).filter((uid) => String(uid || '').trim()).length
	const childs = (layer.child_uids_list || []).filter((uid) => String(uid || '').trim()).length
	return parents + childs
})
const invitePreviewText = computed(() => {
	if (inviteKind.value === 'org') {
		return '同意后直接加入组织并建立组织关系'
	}
	return isNewLayer.value ? '同意后将与邀请人新建家庭关系' : `该家庭现有 ${familyMemberCount.value} 位成员，同意后直接建立家庭关系`
})
const acceptButtonText = computed(() => (inviteKind.value === 'org' ? '同意加入组织' : '同意加入家庭'))

// ============== 邀请关系预览弹窗（与登录页共用 FamilyInvitePreviewPopup） ==============
const previewVisible = ref(false)

// 弹窗确认：已登录 → 直接同意加入；未登录 → 跳登录/注册
function handlePreviewConfirm() {
	if (isLoggedIn.value) {
		handleAccept()
		return
	}
	goLogin()
}

onLoad(async (options = {}) => {
	// 微信扫码进入：options.scene 为 URL 编码后的 scene；测试入口可直传 record_id（fir_/oir_ 前缀）
	const decodedScene = decodeURIComponent(String(options?.scene || '').trim())
	let safeRecordId = ''
	if (decodedScene.startsWith('fir=')) {
		safeRecordId = decodedScene.slice(4).trim()
		rawScene.value = decodedScene
		inviteKind.value = 'family'
	} else if (decodedScene.startsWith('oir=')) {
		safeRecordId = decodedScene.slice(4).trim()
		rawScene.value = decodedScene
		inviteKind.value = 'org'
	} else {
		const directRecordId = String(options?.record_id || '').trim()
		if (directRecordId.startsWith('fir_')) {
			safeRecordId = directRecordId
			rawScene.value = `fir=${safeRecordId}`
			inviteKind.value = 'family'
		} else if (directRecordId.startsWith('oir_')) {
			safeRecordId = directRecordId
			rawScene.value = `oir=${safeRecordId}`
			inviteKind.value = 'org'
		}
	}
	if (!safeRecordId) {
		invalidReason.value = '邀请参数缺失，请重新扫码'
		loading.value = false
		return
	}
	recordId.value = safeRecordId

	const fetcher = inviteKind.value === 'org' ? requestGetOrgInviteInfo : requestGetInviteInfo
	const response = await fetcher({ record_id: safeRecordId }).finally(() => {
		loading.value = false
	})
	if (response.code !== 200) {
		invalidReason.value = response.message || '邀请不存在或已过期'
		return
	}
	if (String(response.data?.invite_type || '') !== 'register_join') {
		invalidReason.value = '该二维码不支持在此页面使用'
		return
	}
	inviteInfo.value = response.data || {}
	// 预取邀请人/锚点/本人信息用于关系图展示（get_invite_info 免登录，未登录同样可拉取）
	if (inviterUid.value) getUserinfo(inviterUid.value).catch(() => {})
	if (anchorUid.value && anchorUid.value !== inviterUid.value) getUserinfo(anchorUid.value).catch(() => {})
	if (myUid.value) getUserinfo(myUid.value).catch(() => {})
	// 加载完成自动打开关系预览弹窗（与登录页同一弹窗组件）
	previewVisible.value = true
})

async function handleAccept() {
	if (submitting.value || !recordId.value) return
	submitting.value = true
	const fetcher = inviteKind.value === 'org' ? requestAcceptOrgInvite : requestAcceptFamilyInvite
	const response = await fetcher({ record_id: recordId.value }).finally(() => {
		submitting.value = false
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '加入失败', icon: 'none' })
		return
	}
	uni.showToast({ title: response.message || (inviteKind.value === 'org' ? '已加入组织' : '已加入家庭'), icon: 'success' })
	setTimeout(() => {
		goTargetPage()
	}, 800)
}

// 取消加入：扫码用户查看关系后发现关系有误，返回生涯首页
function handleCancel() {
	uni.switchTab({ url: '/pages/career/career' })
}

function goTargetPage() {
	if (inviteKind.value === 'org') {
		const orgId = String(inviteInfo.value?.org_id || '').trim()
		if (orgId) {
			uni.redirectTo({ url: `/pages/discover/organization/orgtree/orgtree?org_id=${encodeURIComponent(orgId)}` })
			return
		}
	}
	uni.switchTab({ url: '/pages/familytree/familytree' })
}

function goHome() {
	uni.switchTab({ url: '/pages/familytree/familytree' })
}

function goLogin() {
	if (inviteKind.value === 'org') {
		// 组织邀请：未注册时单纯跳转登录页，不携带邀请参数（组织邀请不要求注册后自动加入）
		uni.navigateTo({ url: '/pages/profile/login/login' })
		return
	}
	// 家庭邀请：透传 scene，登录/注册完成后走原有注册加入逻辑
	uni.navigateTo({ url: `/pages/profile/login/login?scene=${encodeURIComponent(rawScene.value)}` })
}
</script>

<style scoped>
.invite-accept-page {
	min-height: 100vh;
	background: var(--vus-bg-panel);
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 48rpx 32rpx;
	box-sizing: border-box;
}

.invite-card {
	width: 100%;
	max-width: 640rpx;
	border-radius: 28rpx;
	background: linear-gradient(180deg, var(--vus-text-inverse) 0%, #f7efe2 100%);
	box-shadow: 0 24rpx 60rpx rgba(39, 25, 17, 0.18);
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	padding: 48rpx 36rpx;
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 24rpx;
}

.invite-state {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
	padding: 32rpx 0;
}

.invite-state-title {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
}

.invite-state-text {
	font-size: 24rpx;
	color: var(--vus-primary);
	text-align: center;
}

.invite-header {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
}

.invite-avatar {
	width: 120rpx;
	height: 120rpx;
	border-radius: 50%;
	border: 4rpx solid rgba(138, 75, 42, 0.25);
	background: rgba(138, 75, 42, 0.08);
}

.invite-avatar-placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-avatar-placeholder-text {
	font-size: 48rpx;
	font-weight: 700;
	color: var(--vus-accent);
}

.invite-title {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	text-align: center;
}

.invite-role {
	font-size: 26rpx;
	color: var(--vus-accent);
	text-align: center;
}

.invite-family-preview {
	width: 100%;
	padding: 20rpx 24rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.06);
	box-sizing: border-box;
}

.invite-family-text {
	font-size: 24rpx;
	color: var(--vus-primary-dark);
	text-align: center;
	display: block;
}

.invite-login-tip {
	font-size: 22rpx;
	color: var(--vus-primary);
	text-align: center;
}

.invite-btn {
	width: 100%;
	padding: 22rpx 0;
	border-radius: 999rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}

.invite-btn.primary {
	background: linear-gradient(180deg, #9a5a33 0%, var(--vus-accent) 100%);
	box-shadow: 0 10rpx 24rpx rgba(138, 75, 42, 0.3);
}

.invite-btn.secondary {
	background: rgba(138, 75, 42, 0.08);
}

.invite-btn.disabled {
	opacity: 0.6;
}

.invite-btn-text {
	font-size: 28rpx;
	font-weight: 700;
	color: var(--qs-panel);
}

.invite-btn-text.secondary {
	color: var(--vus-primary-dark);
}

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.invite-accept-page {
		padding: 40px 32px;
		box-sizing: border-box;
	}

	.invite-card {
		max-width: 720px;
		margin: 0 auto;
		padding: 24px 32px;
		border-radius: 20px;
		box-sizing: border-box;
	}

	.invite-avatar {
		width: 72px;
		height: 72px;
		border-width: 2px;
	}

	.invite-avatar-placeholder-text {
		font-size: 28px;
	}

	.invite-title,
	.invite-state-title {
		font-size: 20px;
	}

	.invite-role,
	.invite-state-text {
		font-size: 15px;
	}

	.invite-family-preview {
		padding: 14px 20px;
		border-radius: 12px;
	}

	.invite-family-text,
	.invite-login-tip {
		font-size: 14px;
	}

	.invite-btn {
		padding: 14px 0;
		max-width: 320px;
	}

	.invite-btn-text {
		font-size: 16px;
	}
}
/* #endif */
</style>
