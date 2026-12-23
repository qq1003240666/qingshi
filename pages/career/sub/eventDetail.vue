<template>
	<view class="detail-page">
		<view class="top-nav" :style="navigationInsets">
			<view class="nav-left" @click="goBack">
				<uni-icons type="left" size="22" color="var(--vus-primary-dark)"></uni-icons>
			</view>
			<view class="nav-center">
				<image class="nav-avatar" :src="ownerAvatar" mode="aspectFill"></image>
				<text class="nav-name">{{ ownerName }}</text>
			</view>
			<view class="nav-right">
				<text v-if="canManageEvent && !isReadonly" class="nav-edit-btn" @click="goToEditEvent">修改</text>
			</view>
		</view>

		<scroll-view
			class="page-body"
			scroll-y="true"
			show-scrollbar="false"
			:scroll-into-view="commentScrollTarget"
			scroll-with-animation
		>
			<view class="media-area" v-if="mediaList.length">
				<swiper
					class="media-swiper"
					:indicator-dots="mediaList.length > 1"
					indicator-color="rgba(255,255,255,0.4)"
					indicator-active-color="#fff"
					:circular="true"
					:current="swiperCurrent"
					@change="onSwiperChange"
				>
					<swiper-item v-for="(item, idx) in mediaList" :key="idx">
						<view class="media-slide">
							<!-- 图片 -->
							<block v-if="item.media_type === 'image'">
								<image class="media-image" :src="item.url" mode="aspectFit" @click="onImageTap(idx)"></image>
								<view class="image-fullscreen-btn" @click="openImagePreview(idx)">
									<image class="image-fullscreen-icon" src="/static/base/全屏-白描边.png" mode="aspectFit"></image>
								</view>
							</block>
							<!-- 视频 -->
							<template v-else>
								<video
									:id="`video-${idx}`"
									class="media-video"
									:src="item.url"
									:controls="false"
									:autoplay="false"
									:loop="true"
									:show-progress="false"
									:enable-progress-gesture="false"
									object-fit="contain"
									@click="toggleVideoPlay(idx)"
								></video>
								<!-- 全屏按钮（右上角） -->
								<view class="video-fullscreen-btn" @click.stop="openVideoPlayer(idx)">
									<image class="video-fullscreen-icon" src="/static/base/全屏-白描边.png" mode="aspectFit"></image>
								</view>
								<!-- 播放/暂停遮罩（居中） -->
								<view class="video-overlay" @click="toggleVideoPlay(idx)">
									<view v-if="playingVideoIndex !== idx" class="video-play-icon">
										<image class="video-play-img" src="/static/base/播放.png" mode="aspectFit"></image>
									</view>
								</view>
							</template>
						</view>
					</swiper-item>
				</swiper>
				<!-- 媒体计数 -->
				<view v-if="mediaList.length > 1" class="media-counter">
					<text>{{ swiperCurrent + 1 }}/{{ mediaList.length }}</text>
				</view>
			</view>

			<!-- 全屏视频播放 -->
			<view v-if="fullscreenVideo" class="video-fullscreen">
				<view class="video-fullscreen-header">
					<view class="fullscreen-back-btn" @click="closeVideoPlayer">
						<uni-icons type="back" size="22" color="#fff"></uni-icons>
						<text class="fullscreen-back-text">返回</text>
					</view>
				</view>
				<video
					class="fullscreen-video"
					:src="fullscreenVideo.url"
					:controls="true"
					:autoplay="true"
					:direction="0"
					object-fit="contain"
				></video>
			</view>

			<view class="content-area">
				<view class="archive-page">
					<view class="tag-row">
						<view class="tag-badge" :style="{ backgroundColor: tagColor + '1a', borderColor: tagColor + '33', color: tagColor }">
							<image class="tag-icon" :src="tagIcon" mode="aspectFit"></image>
							<text class="tag-text">{{ tagLabel }}</text>
						</view>
						<view class="event-meta">
							<uni-icons type="calendar" size="16" color="var(--vus-text-secondary)" />
							<text class="meta-text">{{ displayDateText }}</text>
						</view>
					</view>

					<text class="event-title">{{ eventData.title || '未命名事件' }}</text>

					<view v-if="eventData.content" class="event-body">
						<text class="body-text" user-select>{{ eventData.content }}</text>
					</view>
				</view>

				<view v-if="hasLocation" class="location-row" @click="openLocation">
					<view class="location-icon-wrap">
						<uni-icons type="location" size="16" color="var(--vus-primary)"></uni-icons>
					</view>
					<text class="location-text">{{ locationText }}</text>
					<uni-icons type="right" size="14" color="#c4b8a8"></uni-icons>
				</view>

				<view v-if="shareUserCardList.length" class="share-section">
					<view class="section-title vus-box items-center vus-gap-sm">
						<image class="section-symbol" src="/static/icons/userManage.png" mode="aspectFit" />
						<text>共同经历人</text>
					</view>
					<view class="share-list">
						<view v-for="userItem in shareUserCardList" :key="userItem.uid" class="share-user">
							<image class="share-avatar" :src="userItem.avatar" mode="aspectFill"></image>
							<text class="share-name">{{ userItem.nickname }}</text>
						</view>
					</view>
				</view>

				<view v-if="!isReadonly" class="interaction-section">
					<view class="event-interaction-bar">
						<view class="event-like-btn" :class="{ liked: isTargetLiked('event', eventId), popping: likePopKey === 'event:' + eventId }" @click="handleLike('event', eventId)">
							<uni-icons :type="isTargetLiked('event', eventId) ? 'heart-filled' : 'heart'" size="22" :color="isTargetLiked('event', eventId) ? '#c05454' : 'var(--vus-primary)'"></uni-icons>
							<text>{{ isTargetLiked('event', eventId) ? '已赞' : '点赞' }} {{ eventLikeCount }}</text>
						</view>
						<view class="event-comment-total" @click="scrollToComments">
							<uni-icons type="chat" size="22" color="var(--vus-primary)"></uni-icons>
							<text>评论 {{ eventCommentCount }}</text>
						</view>
					</view>

					<view id="comment-section" class="comment-section">
						<view class="comment-header">
							<view class="comment-title vus-box items-center vus-gap-sm">
								<image class="section-symbol" src="/static/icons/comment.png" mode="aspectFit" />
								<text>评论</text>
							</view>
							<text class="comment-total">共 {{ eventCommentCount }} 条</text>
						</view>

						<view class="comment-composer">
							<textarea
								v-model="commentDraft"
								class="comment-input"
								placeholder="说点什么…"
								:maxlength="500"
								:auto-height="true"
								:disabled="isExperienceUser"
								:focus="commentInputFocused"
								:cursor-spacing="24"
								:adjust-position="true"
								@blur="commentInputFocused = false"
							></textarea>
							<view class="composer-footer">
								<text class="comment-length">{{ commentDraft.length }}/500</text>
								<view class="comment-submit" :class="{ disabled: commentSubmitting || isExperienceUser || !commentDraft.trim() }" @click="submitComment">
									{{ commentSubmitting ? '提交中…' : '发布' }}
								</view>
							</view>
						</view>
						<view v-if="isExperienceUser" class="comment-disabled-tip">体验账号暂不支持发表评论</view>
						<view v-if="commentQuotaTip" class="comment-quota-tip">今日评论已达 30 条上限，明天再来</view>

						<view v-if="commentLoading && !commentList.length" class="comment-skeleton">
							<view v-for="n in 3" :key="n" class="skeleton-item">
								<view class="skeleton-avatar"></view>
								<view class="skeleton-lines">
									<view class="skeleton-line w40"></view>
									<view class="skeleton-line w90"></view>
									<view class="skeleton-line w60"></view>
								</view>
							</view>
						</view>
						<view v-else-if="commentLoadError && !commentList.length" class="comment-error" @click="loadComments(true)">
							<text class="comment-error-text">评论加载失败，点击重试</text>
						</view>
						<view v-else-if="!commentList.length" class="comment-empty">
							<text class="comment-empty-title">还没有评论</text>
							<view v-if="!isExperienceUser && !commentQuotaTip" class="comment-empty-btn" @click="focusCommentComposer">写下第一条评论</view>
						</view>
						<view v-else class="comment-list">
							<view
								v-for="comment in commentList"
								:id="'comment-' + comment.comment_id"
								:key="comment.comment_id"
								class="comment-item"
								:class="{ highlighted: highlightedCommentId === comment.comment_id }"
							>
								<image class="comment-avatar" :src="comment.author?.avatar || defaultAvatar" mode="aspectFill"></image>
								<view class="comment-main">
									<view class="comment-author-row">
										<text class="comment-author">{{ comment.author?.nickname || '青史用户' }}</text>
										<text class="comment-time">{{ formatCommentTime(comment.created_at) }}</text>
									</view>
									<text class="comment-content" user-select>{{ comment.content }}</text>
									<view class="comment-actions">
										<view class="comment-action" :class="{ liked: isTargetLiked('comment', comment.comment_id), popping: likePopKey === 'comment:' + comment.comment_id }" @click="handleLike('comment', comment.comment_id)">
											<uni-icons :type="isTargetLiked('comment', comment.comment_id) ? 'heart-filled' : 'heart'" size="16" :color="isTargetLiked('comment', comment.comment_id) ? '#c05454' : '#9c8879'"></uni-icons>
											<text>{{ comment.like_count || 0 }}</text>
										</view>
										<text v-if="!isExperienceUser" class="comment-action" @click="startReply(comment)">回复</text>
										<text v-if="canDeleteComment(comment)" class="comment-action delete-comment" :class="{ disabled: commentDeletingId === comment.comment_id }" @click="deleteComment(comment)">删除</text>
									</view>
									<view
										v-if="replyingTo?.comment_id === comment.comment_id"
										:id="'comment-editor-' + comment.comment_id"
										class="inline-reply"
									>
										<view class="inline-reply-head">
											<text class="inline-reply-label">回复 @{{ comment.author?.nickname || '青史用户' }}</text>
											<text class="inline-reply-cancel" @click="cancelReply">取消</text>
										</view>
										<textarea
											v-model="replyDrafts[comment.comment_id]"
											class="inline-reply-input"
											:placeholder="`回复 @${comment.author?.nickname || '青史用户'}…`"
											:maxlength="500"
											:auto-height="true"
											:focus="replyEditorFocusId === comment.comment_id"
											:cursor-spacing="24"
											:adjust-position="true"
											@blur="replyEditorFocusId = ''"
										></textarea>
										<view class="inline-reply-footer">
											<text class="comment-length">{{ (replyDrafts[comment.comment_id] || '').length }}/500</text>
											<view
												class="comment-submit"
												:class="{ disabled: replySubmittingId === comment.comment_id || !String(replyDrafts[comment.comment_id] || '').trim() }"
												@click="submitReply(comment)"
											>{{ replySubmittingId === comment.comment_id ? '提交中…' : '发布' }}</view>
										</view>
									</view>
									<view v-if="comment.reply_count > 0" class="comment-reply-toggle" @click="toggleReplies(comment)">
										{{ comment.repliesExpanded ? '收起回复' : `查看 ${comment.reply_count} 条回复` }}
									</view>
									<view v-if="comment.repliesExpanded" class="reply-list">
										<view v-if="comment.repliesLoading" class="reply-loading">回复加载中…</view>
										<view v-else-if="comment.repliesError" class="reply-error" @click="loadReplies(comment, true)">回复加载失败，点击重试</view>
										<template v-else>
											<view
												v-for="reply in comment.replies"
												:id="'comment-' + reply.comment_id"
												:key="reply.comment_id"
												class="reply-item"
												:class="{ highlighted: highlightedCommentId === reply.comment_id }"
											>
												<image class="reply-avatar" :src="reply.author?.avatar || defaultAvatar" mode="aspectFill"></image>
												<view class="comment-main">
													<view class="comment-author-row">
														<text class="comment-author">{{ reply.author?.nickname || '青史用户' }}</text>
														<text class="comment-time">{{ formatCommentTime(reply.created_at) }}</text>
													</view>
													<text v-if="reply.reply_to_nickname" class="comment-reply-target">回复 {{ reply.reply_to_nickname }}</text>
													<text class="comment-content" user-select>{{ reply.content }}</text>
													<view class="comment-actions">
														<view class="comment-action" :class="{ liked: isTargetLiked('comment', reply.comment_id), popping: likePopKey === 'comment:' + reply.comment_id }" @click="handleLike('comment', reply.comment_id)">
															<uni-icons :type="isTargetLiked('comment', reply.comment_id) ? 'heart-filled' : 'heart'" size="16" :color="isTargetLiked('comment', reply.comment_id) ? '#c05454' : '#9c8879'"></uni-icons>
															<text>{{ reply.like_count || 0 }}</text>
														</view>
														<text v-if="!isExperienceUser" class="comment-action" @click="startReply(reply)">回复</text>
														<text v-if="canDeleteComment(reply)" class="comment-action delete-comment" :class="{ disabled: commentDeletingId === reply.comment_id }" @click="deleteComment(reply)">删除</text>
													</view>
													<view
														v-if="replyingTo?.comment_id === reply.comment_id"
														:id="'comment-editor-' + reply.comment_id"
														class="inline-reply"
													>
														<view class="inline-reply-head">
															<text class="inline-reply-label">回复 @{{ reply.author?.nickname || '青史用户' }}</text>
															<text class="inline-reply-cancel" @click="cancelReply">取消</text>
														</view>
														<textarea
															v-model="replyDrafts[reply.comment_id]"
															class="inline-reply-input"
															:placeholder="`回复 @${reply.author?.nickname || '青史用户'}…`"
															:maxlength="500"
															:auto-height="true"
															:focus="replyEditorFocusId === reply.comment_id"
															:cursor-spacing="24"
															:adjust-position="true"
															@blur="replyEditorFocusId = ''"
														></textarea>
														<view class="inline-reply-footer">
															<text class="comment-length">{{ (replyDrafts[reply.comment_id] || '').length }}/500</text>
															<view
																class="comment-submit"
																:class="{ disabled: replySubmittingId === reply.comment_id || !String(replyDrafts[reply.comment_id] || '').trim() }"
																@click="submitReply(reply)"
															>{{ replySubmittingId === reply.comment_id ? '提交中…' : '发布' }}</view>
														</view>
													</view>
												</view>
											</view>
										</template>
									</view>
								</view>
							</view>
						</view>
						<view v-if="commentHasMore" class="load-more-comments" @click="loadComments(false)">
							{{ commentLoading ? '加载中…' : '加载更多评论' }}
						</view>
						<view v-else-if="commentList.length && commentTotal > 20" class="comment-end">已经到底了</view>
					</view>
				</view>
			</view>
		</scroll-view>

		<view v-if="canDeleteEvent && !isReadonly" class="bottom-bar">
			<view v-if="canManageEvent" class="bottom-btn edit-btn" @click="goToEditEvent">
				<uni-icons type="compose" size="18" color="#fff"></uni-icons>
				<text>修改</text>
			</view>
			<view class="bottom-btn delete-btn" @click="handleDelete">
				<uni-icons :type="isOwnerCareerContext ? 'trash' : 'undo'" size="18" color="#984d39" />
				<text>{{ deleteActionLabel }}</text>
			</view>
		</view>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { httpRequest } from '@/utils/request'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getUserinfo } from '@/utils/userCache'
import { getOrgInfo } from '@/utils/orgCache'
import { getCachedProfileCard, preloadProfileCards } from '@/utils/profileCache'
import { formatCareerDateRange, getCareerTagColor, getCareerTagIcon, getCareerTagLabel, normalizeCareerMediaList } from '../useCareerDisplay'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
import { APP_CONFIG } from '@/config/app'

// 让导航栏按实际高度占位，微信端再为系统胶囊留出右侧空间。
const navigationInsets = {}
// #ifndef H5
const windowInfo = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
navigationInsets.paddingTop = `calc(${windowInfo.statusBarHeight || 0}px + 12rpx)`
// #endif
// #ifdef MP-WEIXIN
const capsule = uni.getMenuButtonBoundingClientRect?.()
if (capsule?.left && windowInfo.windowWidth > capsule.left) {
	navigationInsets.paddingRight = `calc(${windowInfo.windowWidth - capsule.left}px + 16rpx)`
}
// #endif

const eventId = ref('')
const targetUid = ref('')
const entry = ref('')
const isOrganizationMode = ref(false)
const isReadonly = ref(false)
const shareId = ref('')
const orgId = ref('')
const eventData = ref({})
const ownerUid = ref('')
const ownerName = ref('')
const ownerAvatar = ref('/static/navigationbar/profile.png')
const ownerManageUidList = ref([])
const targetManageUidList = ref([])
const defaultAvatar = '/static/navigationbar/profile.png'
const swiperCurrent = ref(0)
const fullscreenVideo = ref(null)
const playingVideoIndex = ref(-1)
const commentList = ref([])
const commentPage = ref(0)
const commentHasMore = ref(false)
const commentLoading = ref(false)
const commentSubmitting = ref(false)
const commentDraft = ref('')
const commentLoadError = ref(false)
const commentTotal = ref(0)
const commentScrollTarget = ref('')
const commentInputFocused = ref(false)
const replyDrafts = ref({})
const replySubmittingId = ref('')
const replyEditorFocusId = ref('')
const highlightedCommentId = ref('')
const commentQuotaTip = ref(false)
const commentDeletingId = ref('')
const likePopKey = ref('')
let highlightTimer = null
let likePopTimer = null
const replyingTo = ref(null)
const likePendingMap = ref({})
const likeStateVersion = ref(0)
let previousVideoIndex = -1

const currentUid = computed(() => String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim())
const isExperienceUser = computed(() => currentUid.value === APP_CONFIG.experienceUser.uid)
const eventCommentCount = computed(() => Math.max(Number(eventData.value.comment_count || 0), 0))
const eventLikeCount = computed(() => Math.max(Number(eventData.value.like_count || 0), 0))

const canManageEvent = computed(() => {
	const myUid = currentUid.value
	if (!myUid) return false
	if (!isOrganizationMode.value && ownerUid.value === myUid) return true
	return ownerManageUidList.value.includes(myUid)
})

// 当前查看的是否为事件归属人自己的生涯
const isOwnerCareerContext = computed(() => {
	if (isOrganizationMode.value) return true
	return String(targetUid.value || '').trim() === String(ownerUid.value || '').trim()
})

// 被共享人：只从当前生涯退出，不删除事件本体
const canQuitSharedEvent = computed(() => {
	if (isOrganizationMode.value || isOwnerCareerContext.value) return false
	const myUid = currentUid.value
	const careerUid = String(targetUid.value || '').trim()
	if (!myUid || !careerUid) return false
	const shareUids = (eventData.value.share_uids || []).map(item => String(item || '').trim()).filter(Boolean)
	if (!shareUids.includes(careerUid)) return false
	if (careerUid === myUid) return true
	return targetManageUidList.value.includes(myUid)
})

const canDeleteEvent = computed(() => {
	if (isOrganizationMode.value || isOwnerCareerContext.value) return canManageEvent.value
	return canQuitSharedEvent.value
})

const deleteActionLabel = computed(() => {
	if (isOrganizationMode.value || isOwnerCareerContext.value) return '删除'
	return '退出共同经历'
})

const mediaList = computed(() => normalizeCareerMediaList(eventData.value.media_list || []))
const displayDateText = computed(() => formatCareerDateRange(eventData.value.start_date, eventData.value.end_date, !!eventData.value.is_Stage))
const tagLabel = computed(() => getCareerTagLabel(eventData.value.event_tag || eventData.value.label || 'record'))
const tagIcon = computed(() => getCareerTagIcon(eventData.value.event_tag || eventData.value.label || 'record'))
const tagColor = computed(() => getCareerTagColor(eventData.value.event_tag || eventData.value.label || 'record'))
const hasLocation = computed(() => {
	const loc = eventData.value.location
	if (!loc || typeof loc !== 'object') return false
	return (loc.name || loc.address) && loc.latitude && loc.longitude
})
const locationText = computed(() => {
	const loc = eventData.value.location || {}
	return loc.name || loc.address || ''
})
const shareUserCardList = computed(() => (eventData.value.share_uids || []).map(uid => {
	// 按 uid 前缀统一读取用户 / 组织头像，组织 uid 也能拿到组织头像与名称
	const profile = getCachedProfileCard(uid) || {}
	return {
		uid,
		nickname: profile.nickname || `用户${String(uid).slice(-6)}`,
		avatar: profile.avatar || defaultAvatar
	}
}))

function decorateComment(comment) {
	return {
		...comment,
		replies: [],
		repliesLoaded: false,
		repliesLoading: false,
		repliesError: false,
		repliesExpanded: false
	}
}

function buildEventAccessPayload(extra = {}) {
	const payload = { ...extra }
	if (targetUid.value && !isOrganizationMode.value) payload.career_uid = targetUid.value
	if (entry.value) payload.entry = entry.value
	if (orgId.value) payload.org_id = orgId.value
	return payload
}

function findRootComment(commentId) {
	return commentList.value.find(root => root.comment_id === commentId) || null
}

function findRootByReply(commentId) {
	for (const root of commentList.value) {
		if ((root.replies || []).some(reply => reply.comment_id === commentId)) return root
	}
	return null
}

function updateCommentLike(commentId, likeCount) {
	const root = findRootComment(commentId)
	if (root) {
		root.like_count = likeCount
		return true
	}
	const parentRoot = findRootByReply(commentId)
	if (!parentRoot) return false
	const reply = (parentRoot.replies || []).find(item => item.comment_id === commentId)
	if (!reply) return false
	reply.like_count = likeCount
	return true
}

function formatCommentTime(value) {
	return String(value || '').slice(0, 16)
}

function canDeleteComment(comment) {
	return !!currentUid.value && (comment.uid === currentUid.value || canManageEvent.value)
}

function startReply(comment) {
	if (!comment) return
	replyingTo.value = comment
	replyEditorFocusId.value = ''
	setTimeout(() => {
		replyEditorFocusId.value = comment.comment_id
		scrollToElement(`comment-editor-${comment.comment_id}`, 80)
	}, 60)
}

function cancelReply() {
	replyingTo.value = null
	replyEditorFocusId.value = ''
}

function scrollToElement(elementId, delay = 30) {
	commentScrollTarget.value = ''
	setTimeout(() => {
		commentScrollTarget.value = elementId
	}, delay)
}

function scrollToComments() {
	scrollToElement('comment-section')
}

function toggleReplies(rootComment) {
	if (!rootComment) return
	if (rootComment.repliesExpanded) {
		rootComment.repliesExpanded = false
		return
	}
	rootComment.repliesExpanded = true
	if (!rootComment.repliesLoaded) loadReplies(rootComment)
}

async function loadReplies(rootComment, force = false) {
	if (!rootComment || rootComment.repliesLoading) return
	if (rootComment.repliesLoaded && !force) return
	rootComment.repliesLoading = true
	rootComment.repliesError = false
	try {
		const response = await httpRequest(
			'/get_event_comment_replies',
			buildEventAccessPayload({ event_id: eventId.value, root_comment_id: rootComment.comment_id }),
			{ showErrorToast: false }
		)
		if (response.code !== 200) {
			rootComment.repliesError = true
			if (force) uni.showToast({ title: response.message || '加载回复失败', icon: 'none' })
			return
		}
		const data = response.data || {}
		rootComment.replies = Array.isArray(data.list) ? data.list : []
		rootComment.reply_count = Number(data.total || rootComment.replies.length || 0)
		rootComment.repliesLoaded = true
		eventData.value = { ...eventData.value, comment_count: Number(data.event_comment_count || 0) }
	} catch (error) {
		rootComment.repliesError = true
	} finally {
		rootComment.repliesLoading = false
	}
}

function highlightComment(commentId) {
	if (!commentId) return
	highlightedCommentId.value = commentId
	clearTimeout(highlightTimer)
	highlightTimer = setTimeout(() => {
		highlightedCommentId.value = ''
	}, 1500)
}

function focusCommentComposer() {
	commentInputFocused.value = false
	setTimeout(() => {
		commentInputFocused.value = true
	}, 50)
}

async function loadComments(reset = false) {
	if (isReadonly.value || commentLoading.value) return
	if (!reset && commentPage.value > 0 && !commentHasMore.value) return
	const nextPage = reset ? 1 : commentPage.value + 1
	commentLoading.value = true
	commentLoadError.value = false
	try {
		const response = await httpRequest(
			'/get_event_comment_list',
			buildEventAccessPayload({ event_id: eventId.value, page: nextPage, page_size: 20 }),
			{ showErrorToast: false }
		)
		if (response.code !== 200) {
			if (reset) commentLoadError.value = true
			else uni.showToast({ title: response.message || '加载评论失败', icon: 'none' })
			return
		}
		const data = response.data || {}
		const nextList = (Array.isArray(data.list) ? data.list : []).map(decorateComment)
		commentList.value = reset ? nextList : commentList.value.concat(nextList)
		commentPage.value = Number(data.page || nextPage)
		commentHasMore.value = !!data.has_more
		commentTotal.value = Number(data.total || 0)
		eventData.value = { ...eventData.value, comment_count: Number(data.event_comment_count || 0) }
	} catch (error) {
		if (reset) commentLoadError.value = true
		else uni.showToast({ title: '加载评论失败', icon: 'none' })
	} finally {
		commentLoading.value = false
	}
}

async function postComment(content, parentCommentId = '') {
	if (!currentUid.value) {
		uni.showToast({ title: '请先登录后评论', icon: 'none' })
		return null
	}
	const response = await httpRequest(
		'/add_event_comment',
		buildEventAccessPayload({ event_id: eventId.value, content, parent_comment_id: parentCommentId }),
		{ showErrorToast: false }
	)
	if (response.code !== 200) {
		if (Number(response.code) === 429) commentQuotaTip.value = true
		uni.showToast({ title: response.message || '发表评论失败', icon: 'none' })
		return null
	}
	return response.data || {}
}

async function submitComment() {
	const content = String(commentDraft.value || '').trim()
	if (!content || commentSubmitting.value) return
	if (content.length > 500) {
		uni.showToast({ title: '评论不能超过 500 字', icon: 'none' })
		return
	}
	commentSubmitting.value = true
	try {
		const data = await postComment(content, '')
		if (!data) return
		const newComment = data.comment_data || {}
		eventData.value = { ...eventData.value, comment_count: Number(data.event_comment_count || 0) }
		emitInteractionChanged()
		commentDraft.value = ''
		commentQuotaTip.value = false
		uni.showToast({ title: '发表成功', icon: 'success' })
		// 顶层分页按偏移量查询，发表后刷新第一页，避免后续“加载更多”出现重复或漏项
		await loadComments(true)
		if (newComment.comment_id) {
			highlightComment(newComment.comment_id)
			scrollToElement(`comment-${newComment.comment_id}`, 120)
		}
	} catch (error) {
		uni.showToast({ title: '发表评论失败', icon: 'none' })
	} finally {
		commentSubmitting.value = false
	}
}

async function submitReply(comment) {
	const targetId = comment?.comment_id || ''
	if (!targetId || replySubmittingId.value) return
	const content = String(replyDrafts.value[targetId] || '').trim()
	if (!content) return
	if (content.length > 500) {
		uni.showToast({ title: '评论不能超过 500 字', icon: 'none' })
		return
	}
	replySubmittingId.value = targetId
	try {
		const data = await postComment(content, targetId)
		if (!data) return
		const newComment = data.comment_data || {}
		eventData.value = { ...eventData.value, comment_count: Number(data.event_comment_count || 0) }
		emitInteractionChanged()
		commentQuotaTip.value = false
		const rootComment = findRootComment(targetId) || findRootByReply(targetId)
		if (rootComment) {
			rootComment.repliesExpanded = true
			rootComment.reply_count = Number(rootComment.reply_count || 0) + 1
			if (rootComment.repliesLoaded) {
				rootComment.replies = (rootComment.replies || []).concat(newComment)
			} else {
				await loadReplies(rootComment, true)
			}
		} else {
			await loadComments(true)
		}
		const nextDrafts = { ...replyDrafts.value }
		delete nextDrafts[targetId]
		replyDrafts.value = nextDrafts
		cancelReply()
		uni.showToast({ title: '回复成功', icon: 'success' })
		if (newComment.comment_id) {
			highlightComment(newComment.comment_id)
			scrollToElement(`comment-${newComment.comment_id}`, 120)
		}
	} catch (error) {
		uni.showToast({ title: '发表回复失败', icon: 'none' })
	} finally {
		replySubmittingId.value = ''
	}
}

function getLocalLikeKey(targetType, targetId) {
	if (!currentUid.value || !targetId) return ''
	return `career_like:${currentUid.value}:${targetType}:${targetId}`
}

function isTargetLiked(targetType, targetId) {
	void likeStateVersion.value
	const key = getLocalLikeKey(targetType, targetId)
	return !!key && !!uni.getStorageSync(key)
}

async function handleLike(targetType, targetId) {
	if (isReadonly.value || !targetId) return
	if (isTargetLiked(targetType, targetId)) {
		uni.showToast({ title: '今天已经赞过啦', icon: 'none' })
		return
	}
	if (!currentUid.value) {
		uni.showToast({ title: '请先登录后点赞', icon: 'none' })
		return
	}
	const pendingKey = `${targetType}:${targetId}`
	if (likePendingMap.value[pendingKey]) return
	likePendingMap.value = { ...likePendingMap.value, [pendingKey]: true }
	try {
		const response = await httpRequest(
			'/add_career_like',
			buildEventAccessPayload({ target_type: targetType, target_id: targetId }),
			{ showErrorToast: false }
		)
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '点赞失败', icon: 'none' })
			return
		}
		const likeCount = Number(response.data?.like_count || 0)
		if (targetType === 'event') {
			eventData.value = { ...eventData.value, like_count: likeCount }
		} else {
			updateCommentLike(targetId, likeCount)
		}
		uni.setStorageSync(getLocalLikeKey(targetType, targetId), 1)
		likeStateVersion.value += 1
		likePopKey.value = pendingKey
		clearTimeout(likePopTimer)
		likePopTimer = setTimeout(() => {
			likePopKey.value = ''
		}, 200)
		if (targetType === 'event') emitInteractionChanged()
	} catch (error) {
		uni.showToast({ title: '点赞失败', icon: 'none' })
	} finally {
		const nextPendingMap = { ...likePendingMap.value }
		delete nextPendingMap[pendingKey]
		likePendingMap.value = nextPendingMap
	}
}

async function deleteComment(comment) {
	if (!comment || !canDeleteComment(comment)) return
	const isRootComment = !String(comment.parent_comment_id || '').trim()
	const replyTotal = isRootComment ? Number(comment.reply_count || 0) : 0
	const confirmed = await new Promise(resolve => {
		uni.showModal({
			title: '确认删除',
			content: comment.uid === currentUid.value
				? (replyTotal > 0 ? `删除后不可恢复，该评论及其下 ${replyTotal} 条回复将一并删除。` : '删除后不可恢复。')
				: (replyTotal > 0 ? `你正在以事件管理员身份删除他人评论，该评论及其下 ${replyTotal} 条回复将一并删除。` : '你正在以事件管理员身份删除他人评论，删除后不可恢复。'),
			confirmColor: '#c0392b',
			success: res => resolve(!!res.confirm),
			fail: () => resolve(false)
		})
	})
	if (!confirmed || commentDeletingId.value) return
	commentDeletingId.value = comment.comment_id
	try {
		const response = await httpRequest(
			'/delete_event_comment',
			buildEventAccessPayload({ comment_id: comment.comment_id }),
			{ showErrorToast: false }
		)
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '删除评论失败', icon: 'none' })
			return
		}
		if (isRootComment) {
			commentList.value = commentList.value.filter(root => root.comment_id !== comment.comment_id)
		} else {
			const rootComment = findRootByReply(comment.comment_id)
			if (rootComment) {
				rootComment.replies = (rootComment.replies || []).filter(reply => reply.comment_id !== comment.comment_id)
				rootComment.reply_count = Math.max(Number(rootComment.reply_count || 0) - 1, 0)
			}
		}
		eventData.value = { ...eventData.value, comment_count: Number(response.data?.event_comment_count || 0) }
		emitInteractionChanged()
		if (replyingTo.value?.comment_id === comment.comment_id) cancelReply()
		uni.showToast({ title: '已删除', icon: 'success' })
	} catch (error) {
		uni.showToast({ title: '删除评论失败', icon: 'none' })
	} finally {
		commentDeletingId.value = ''
	}
}

async function loadOwnerInfo(uid) {
	const safeUid = String(uid || '').trim()
	if (!safeUid) return
	if (safeUid.startsWith('org_')) {
		const orgProfile = await getOrgInfo(safeUid).catch(() => null)
		if (orgProfile?.org_id) {
			isOrganizationMode.value = true
			orgId.value = safeUid
			ownerUid.value = safeUid
			ownerName.value = orgProfile.org_name || '未命名组织'
			ownerAvatar.value = orgProfile.avatar_display_url || orgProfile.avatar || defaultAvatar
			ownerManageUidList.value = Array.isArray(orgProfile.manage_uids)
				? orgProfile.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
				: []
		}
		return
	}
	const userinfo = await getUserinfo(safeUid)
	if (userinfo?.uid) {
		ownerUid.value = safeUid
		ownerName.value = userinfo.nickname || '未命名'
		ownerAvatar.value = userinfo.avatar_display_url || userinfo.avatar || defaultAvatar
		ownerManageUidList.value = Array.isArray(userinfo.manage_uids)
			? userinfo.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
			: []
	}
}

// 当前查看生涯的可管理人列表，用于判断是否可「退出共同经历」
async function loadTargetCareerManager() {
	targetManageUidList.value = []
	if (isOrganizationMode.value) return
	const careerUid = String(targetUid.value || '').trim()
	const eventOwnerUid = String(eventData.value.of_uid || '').trim()
	if (!careerUid || careerUid === eventOwnerUid) return
	const userinfo = await getUserinfo(careerUid)
	if (userinfo?.uid) {
		targetManageUidList.value = Array.isArray(userinfo.manage_uids)
			? userinfo.manage_uids.map(item => String(item || '').trim()).filter(Boolean)
			: []
	}
}

async function loadEventDetail() {
	// 分享链接仅在分享范围内读取，不能因访问者有其他权限而回退到普通详情。
	const response = shareId.value
		? await httpRequest('/get_shared_career', { share_id: shareId.value, event_id: eventId.value }, { needAccessToken: false, autoRefreshAccessToken: false, showErrorToast: false })
		: await httpRequest('/get_event', buildEventAccessPayload({ event_id: eventId.value }), { showErrorToast: false })
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '加载事件失败', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 800)
		return
	}
	const detail = shareId.value
		? response.data?.events?.find(item => item.event_id === eventId.value)
		: response.event_data || response.data?.event_data || response.data
	if (!detail?.event_id) {
		uni.showToast({ title: '事件不存在或已移出分享', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 800)
		return
	}
	eventData.value = detail
	const eventOfType = String(eventData.value.of_type || '').trim().toLowerCase()
	if (eventOfType) isOrganizationMode.value = eventOfType === 'organization'
	await Promise.all([loadOwnerInfo(eventData.value.of_uid), loadTargetCareerManager()])
	// 按前缀统一预取共同经历人头像（用户走用户接口，org_ 走组织接口）
	await preloadProfileCards(eventData.value.share_uids || [])
	uni.setStorageSync('careerCurrentEventData', eventData.value)
	if (!isReadonly.value) await loadComments(true)
}

// 图片点击：单击全屏预览
function onImageTap(index) {
	openImagePreview(index)
}

// 视频播放/暂停切换
function toggleVideoPlay(index) {
	if (playingVideoIndex.value === index) {
		// 正在播放 → 暂停
		const ctx = uni.createVideoContext(`video-${index}`)
		ctx.pause()
		playingVideoIndex.value = -1
	} else {
		// 暂停中 → 播放（先暂停其他视频）
		if (playingVideoIndex.value >= 0) {
			const prevCtx = uni.createVideoContext(`video-${playingVideoIndex.value}`)
			prevCtx.pause()
		}
		const ctx = uni.createVideoContext(`video-${index}`)
		ctx.play()
		playingVideoIndex.value = index
	}
}

// 暂停当前播放的视频
function pauseCurrentVideo() {
	if (playingVideoIndex.value >= 0) {
		const ctx = uni.createVideoContext(`video-${playingVideoIndex.value}`)
		ctx.pause()
		playingVideoIndex.value = -1
	}
	if (previousVideoIndex >= 0 && previousVideoIndex !== playingVideoIndex.value) {
		const ctx = uni.createVideoContext(`video-${previousVideoIndex}`)
		ctx.pause()
	}
}

async function openImagePreview(index) {
	const urls = mediaList.value.filter(item => item.media_type === 'image').map(item => item.url)
	await previewCachedImageUrls({ current: urls[index] || urls[0], urls })
}

function openVideoPlayer(index) {
	pauseCurrentVideo()
	fullscreenVideo.value = mediaList.value[index]
}

function closeVideoPlayer() {
	fullscreenVideo.value = null
}

// swiper 切换：只暂停上一个视频，不自动播放新视频
function onSwiperChange(e) {
	const current = e.detail.current
	swiperCurrent.value = current
	pauseCurrentVideo()
	previousVideoIndex = current
}

function openLocation() {
	const loc = eventData.value.location || {}
	uni.openLocation({
		latitude: Number(loc.latitude || 0),
		longitude: Number(loc.longitude || 0),
		name: loc.name || '',
		address: loc.address || '',
		scale: 16
	})
}

function goToEditEvent() {
	if (!canManageEvent.value) return
	const orgQuery = isOrganizationMode.value ? `&type=organization&org_id=${encodeURIComponent(orgId.value)}` : ''
	uni.navigateTo({ url: `/pages/career/sub/eventEdit?event_id=${eventId.value}&uid=${ownerUid.value}${orgQuery}` })
}

function handleDelete() {
	if (!canDeleteEvent.value) return
	const isQuitShare = !isOrganizationMode.value && !isOwnerCareerContext.value
	uni.showModal({
		title: isQuitShare ? '退出共同经历' : '确认删除',
		content: isQuitShare
			? '仅从当前生涯移除，不会删除原事件。'
			: '删除后所有共同经历人都将看不到这条事件，且不可恢复。',
		confirmColor: '#c0392b',
		async success(res) {
			if (!res.confirm) return
			const payload = { event_id: eventId.value }
			if (!isOrganizationMode.value) {
				payload.career_uid = String(targetUid.value || ownerUid.value || '').trim()
			}
			const response = await httpRequest('/delete_event', payload)
			if (response.code !== 200) {
				uni.showToast({ title: response.message || (isQuitShare ? '退出失败' : '删除失败'), icon: 'none' })
				return
			}
			const action = String(response.data?.action || (isQuitShare ? 'quit_share' : 'delete_event')).trim()
			uni.removeStorageSync('careerCurrentEventData')
			uni.$emit('career-event-deleted', buildEventChangePayload())
			uni.showToast({ title: action === 'quit_share' ? '已退出共同经历' : '已删除', icon: 'success' })
			setTimeout(() => uni.navigateBack(), 700)
		}
	})
}

// 事件变更广播负载：组织维度附带 org_id 与 of_type，供生涯页按组织刷新
function buildEventChangePayload() {
	if (isOrganizationMode.value) {
		return { target_uid: orgId.value, uid: orgId.value, org_id: orgId.value, of_type: 'organization', event_id: eventId.value }
	}
	return { target_uid: targetUid.value, uid: targetUid.value, event_id: eventId.value }
}

function emitInteractionChanged() {
	uni.$emit('career-event-interaction-changed', buildEventChangePayload())
}

function goBack() {
	pauseCurrentVideo()
	uni.navigateBack({ fail: () => uni.switchTab({ url: '/pages/career/career' }) })
}

onLoad(async options => {
	eventId.value = String(options?.event_id || '').trim()
	targetUid.value = String(options?.uid || uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
	entry.value = String(options?.entry || '').trim().toLowerCase()
	orgId.value = String(options?.org_id || '').trim()
	const passedType = String(options?.type || options?.of_type || '').trim().toLowerCase()
	const hasPersonalTarget = passedType === 'user' || !!String(options?.uid || '').trim()
	isOrganizationMode.value = passedType === 'organization' || (!hasPersonalTarget && orgId.value.startsWith('org_'))
	shareId.value = String(options?.share_id || '').trim()
	isReadonly.value = !!shareId.value || String(options?.readonly || '') === '1'
	if (!eventId.value) {
		uni.showToast({ title: '缺少 event_id', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 600)
		return
	}
	await loadEventDetail()
})

// 编辑页保存后返回本页时，重新拉取最新事件数据，避免展示编辑前的旧内容
function handleCareerEventUpdated(payload) {
	const changedEventId = String(payload?.event_id || '').trim()
	if (!changedEventId || changedEventId === eventId.value) {
		loadEventDetail()
	}
}

onMounted(() => {
	uni.$on('career-event-updated', handleCareerEventUpdated)
})

onUnmounted(() => {
	uni.$off('career-event-updated', handleCareerEventUpdated)
})
</script>

<style scoped>
.detail-page {
	width: 100%;
	height: 100vh;
	/* #ifdef H5 */
	height: 100dvh;
	/* #endif */
	display: flex;
	flex-direction: column;
	background: linear-gradient(180deg, var(--vus-bg-panel) 0%, var(--vus-bg-deep) 100%);
	position: relative;
}

/* ===== 顶部导航栏 ===== */
.top-nav {
	flex-shrink: 0;
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 12rpx 24rpx;
	background: rgba(245, 236, 222, 0.96);
	backdrop-filter: blur(12px);
	border-bottom: 1rpx solid rgba(138, 109, 59, 0.08);
}

.nav-left {
	width: 64rpx;
	height: 64rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
}

.nav-center {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex: 1;
	min-width: 0;
	padding: 0 16rpx;
}

.nav-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	flex-shrink: 0;
	border: 2rpx solid rgba(138, 109, 59, 0.2);
}

.nav-name {
	font-size: 28rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.nav-right {
	min-width: 80rpx;
	flex-shrink: 0;
	display: flex;
	justify-content: flex-end;
}

.nav-edit-btn {
	font-size: 26rpx;
	font-weight: 600;
	color: var(--vus-primary);
	padding: 10rpx 24rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.1);
}

/* ===== 页面主体 ===== */
.page-body {
	height: 0;
	min-height: 0;
	flex: 1;
}

/* ===== 媒体区域 ===== */
.media-area {
	width: 100%;
	height: 420rpx;
	background: #faf6ef;
	position: relative;
}

.media-swiper {
	width: 100%;
	height: 100%;
}

.media-slide {
	width: 100%;
	height: 100%;
	background: #faf6ef;
	display: flex;
	align-items: center;
	justify-content: center;
	position: relative;
}

.media-image {
	width: 100%;
	height: 100%;
}

.media-video {
	width: 100%;
	height: 100%;
}

/* 图片全屏按钮 */
.image-fullscreen-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	width: 64rpx;
	height: 64rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.4);
	backdrop-filter: blur(6px);
	z-index: 5;
}

.image-fullscreen-icon {
	width: 32rpx;
	height: 32rpx;
}

/* 视频全屏按钮 */
.video-fullscreen-btn {
	position: absolute;
	top: 20rpx;
	right: 20rpx;
	width: 60rpx;
	height: 60rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.4);
	backdrop-filter: blur(6px);
	z-index: 6;
}

.video-fullscreen-icon {
	width: 30rpx;
	height: 30rpx;
}

/* 视频播放遮罩 */
.video-overlay {
	position: absolute;
	inset: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	z-index: 4;
}

.video-play-icon {
	width: 120rpx;
	height: 120rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(128, 128, 128, 0.5);
	backdrop-filter: blur(6px);
}

.video-play-img {
	width: 120rpx;
	height: 120rpx;
}

/* 媒体计数器 */
.media-counter {
	position: absolute;
	bottom: 20rpx;
	right: 24rpx;
	padding: 6rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(0, 0, 0, 0.5);
	backdrop-filter: blur(6px);
}

.media-counter text {
	font-size: 22rpx;
	color: #fff;
	font-weight: 500;
}

/* ===== 全屏视频 ===== */
.video-fullscreen {
	position: fixed;
	inset: 0;
	z-index: 100;
	background: #000;
}

.video-fullscreen-header {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	z-index: 10;
	display: flex;
	align-items: center;
	padding: calc(var(--status-bar-height, 44px) + 12rpx) 24rpx 12rpx;
	background: linear-gradient(180deg, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0) 100%);
}

.fullscreen-back-btn {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	background: rgba(255, 255, 255, 0.18);
}

.fullscreen-back-text {
	font-size: 26rpx;
	color: #fff;
	font-weight: 600;
}

.fullscreen-video {
	width: 100%;
	height: 100%;
}

/* ===== 内容区域 ===== */
.content-area {
	padding: 32rpx 28rpx calc(28rpx + env(safe-area-inset-bottom));
}

.archive-page {
	margin-bottom: 28rpx;
	padding: 30rpx 26rpx 34rpx 38rpx;
	background:
		linear-gradient(90deg, transparent 14rpx, rgba(155, 71, 51, 0.26) 14rpx 16rpx, transparent 16rpx),
		linear-gradient(110deg, #fff9ee, #fffdf8 68%, #fcf4e5);
	border-top: 6rpx double #cdb48e;
	border-bottom: 6rpx double #cdb48e;
	box-shadow: var(--vus-shadow-sm);
}

.tag-row {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 12rpx 20rpx;
	margin-bottom: 18rpx;
}

.tag-badge {
	display: inline-flex;
	align-items: center;
	gap: 8rpx;
	padding: 8rpx 18rpx;
	border-radius: 999rpx;
	border: 1rpx solid;
}

.tag-icon {
	width: 28rpx;
	height: 28rpx;
}

.tag-text {
	font-size: 22rpx;
	font-weight: 600;
}

.event-title {
	display: block;
	font-size: 40rpx;
	font-family: "Songti SC", SimSun, serif;
	letter-spacing: 0.04em;
	overflow-wrap: anywhere;
	font-weight: 700;
	color: var(--vus-text-title);
	line-height: 1.5;
}

.event-meta {
	display: flex;
	align-items: center;
	gap: 8rpx;
	min-width: 0;
}

.meta-text {
	font-size: 25rpx;
	color: var(--vus-text-secondary);
}

.event-body {
	margin-top: 18rpx;
	padding-top: 20rpx;
	border-top: 1rpx solid var(--vus-hairline);
}

.body-text {
	display: block;
	font-size: 31rpx;
	line-height: 1.9;
	color: var(--vus-text-body);
	white-space: pre-wrap;
	word-break: normal;
	overflow-wrap: anywhere;
}

/* ===== 位置 ===== */
.location-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	margin-bottom: 24rpx;
	padding: 18rpx 22rpx;
	background: rgba(138, 109, 59, 0.05);
	border-radius: 16rpx;
}

.location-icon-wrap {
	width: 44rpx;
	height: 44rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
}

.location-text {
	font-size: 25rpx;
	color: #6b5848;
	flex: 1;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

/* ===== 共同经历人 ===== */
.share-section {
	margin-bottom: 24rpx;
}

.section-title {
	font-size: 29rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
	margin-bottom: 16rpx;
}

.section-symbol {
	width: 38rpx;
	height: 38rpx;
}

.share-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}

.share-user {
	max-width: 100%;
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 10rpx 18rpx 10rpx 10rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
	border-radius: 999rpx;
}

.share-avatar {
	flex-shrink: 0;
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
}

.share-name {
	min-width: 0;
	overflow-wrap: anywhere;
	font-size: 24rpx;
	color: #5f3e28;
}

/* ===== 事件互动与评论 ===== */
.interaction-section {
	margin-top: 36rpx;
	padding-bottom: 36rpx;
}

.event-interaction-bar {
	display: flex;
	align-items: center;
	gap: 20rpx;
	margin-bottom: 24rpx;
	flex-wrap: wrap;
}

.event-like-btn,
.event-comment-total {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	min-height: 72rpx;
	padding: 0 24rpx;
	border-radius: 18rpx;
	background: rgba(255, 251, 244, 0.96);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	font-size: 26rpx;
	color: var(--vus-primary-dark);
}

.event-like-btn.liked {
	color: #c05454;
	border-color: rgba(192, 84, 84, 0.24);
	background: rgba(192, 84, 84, 0.06);
}

.comment-section {
	padding: 26rpx;
	border-radius: 22rpx;
	background: rgba(255, 251, 244, 0.82);
	border: 1rpx solid rgba(138, 109, 59, 0.1);
}

.comment-header {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
	margin-bottom: 16rpx;
}

.comment-title {
	font-size: 29rpx;
	font-weight: 600;
	color: var(--vus-primary-dark);
}

.comment-total {
	font-size: 23rpx;
	color: var(--vus-text-secondary);
}

.comment-skeleton {
	padding-top: 4rpx;
}

.skeleton-item {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
	padding: 22rpx 0;
	border-top: 1rpx solid rgba(138, 109, 59, 0.08);
}

.skeleton-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.1);
	animation: commentSkeleton 1.2s ease-in-out infinite;
}

.skeleton-lines {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	padding-top: 4rpx;
}

.skeleton-line {
	height: 20rpx;
	border-radius: 999rpx;
	background: rgba(138, 109, 59, 0.09);
	animation: commentSkeleton 1.2s ease-in-out infinite;
}

.skeleton-line.w40 {
	width: 40%;
}

.skeleton-line.w90 {
	width: 90%;
}

.skeleton-line.w60 {
	width: 60%;
}

@keyframes commentSkeleton {
	0%, 100% {
		opacity: 1;
	}
	50% {
		opacity: 0.5;
	}
}

.comment-empty {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 14rpx;
	padding: 16rpx 0;
}

.comment-empty-title {
	font-size: 25rpx;
	color: var(--vus-text-secondary);
}

.comment-empty-btn {
	margin-top: 6rpx;
	padding: 12rpx 28rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.24);
	font-size: 24rpx;
	color: var(--vus-primary);
}

.comment-error {
	padding: 48rpx 0;
	text-align: center;
}

.comment-error-text {
	font-size: 24rpx;
	color: #b7675e;
}

.comment-composer {
	margin-bottom: 24rpx;
	padding: 20rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.86);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
}

.composer-footer,
.comment-author-row,
.comment-actions,
.inline-reply-head,
.inline-reply-footer {
	display: flex;
	align-items: center;
}

.comment-input {
	width: 100%;
	min-height: 112rpx;
	box-sizing: border-box;
	font-size: 27rpx;
	line-height: 1.65;
	color: #5f4634;
}

.composer-footer {
	justify-content: space-between;
	margin-top: 14rpx;
}

.comment-length {
	font-size: 22rpx;
	color: #b2a294;
}

.comment-submit {
	padding: 12rpx 24rpx;
	border-radius: 999rpx;
	background: var(--vus-primary);
	color: #fff;
	font-size: 24rpx;
	font-weight: 600;
}

.comment-submit.disabled {
	opacity: 0.45;
}

.comment-quota-tip {
	margin: 12rpx 0 4rpx;
	padding: 12rpx 16rpx;
	border-radius: 12rpx;
	background: rgba(183, 103, 94, 0.1);
	font-size: 22rpx;
	color: #b7675e;
}

.comment-disabled-tip {
	margin: 12rpx 0 4rpx;
	padding: 12rpx 16rpx;
	border-radius: 12rpx;
	background: rgba(138, 109, 59, 0.08);
	font-size: 22rpx;
	color: #9c8879;
}

.inline-reply {
	margin-top: 14rpx;
	padding: 16rpx;
	border-radius: 16rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.28);
	background: rgba(255, 255, 255, 0.7);
}

.inline-reply-head {
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 10rpx;
}

.inline-reply-label {
	min-width: 0;
	font-size: 23rpx;
	font-weight: 600;
	color: var(--vus-primary);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.inline-reply-cancel {
	flex-shrink: 0;
	font-size: 22rpx;
	color: #9c8879;
}

.inline-reply-input {
	width: 100%;
	min-height: 80rpx;
	max-height: 240rpx;
	box-sizing: border-box;
	font-size: 26rpx;
	line-height: 1.6;
	color: #5f4634;
}

.inline-reply-footer {
	justify-content: space-between;
	margin-top: 10rpx;
}

.load-more-comments {
	border-top: 1rpx solid rgba(138, 109, 59, 0.08);
	padding: 30rpx 0;
	text-align: center;
	font-size: 24rpx;
	color: var(--vus-primary);
}

.comment-item {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
	padding: 22rpx 0;
	border-top: 1rpx solid rgba(138, 109, 59, 0.08);
	transition: background-color 0.6s ease;
}

.comment-item.highlighted,
.reply-item.highlighted {
	background: rgba(200, 160, 90, 0.14);
}

.comment-reply-toggle {
	display: flex;
	align-items: center;
	min-height: 44rpx;
	margin-top: 12rpx;
	font-size: 23rpx;
	color: var(--vus-primary);
}

.reply-list {
	margin-top: 6rpx;
	padding: 4rpx 0 4rpx 16rpx;
	border-left: 2rpx solid rgba(138, 109, 59, 0.12);
}

.reply-item {
	display: flex;
	align-items: flex-start;
	gap: 12rpx;
	padding: 16rpx 0;
	transition: background-color 0.6s ease;
}

.reply-item + .reply-item {
	border-top: 1rpx solid rgba(138, 109, 59, 0.06);
}

.reply-avatar {
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: #eee5d8;
}

.reply-loading,
.reply-error {
	padding: 14rpx 0;
	font-size: 23rpx;
	color: #9c8879;
}

.reply-error {
	color: #b7675e;
}

.comment-avatar {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	flex-shrink: 0;
	background: #eee5d8;
}

.comment-main {
	flex: 1;
	min-width: 0;
}

.comment-author-row {
	gap: 12rpx;
}

.comment-author {
	font-size: 25rpx;
	font-weight: 600;
	color: #654a34;
}

.comment-time {
	font-size: 21rpx;
	color: #b2a294;
}

.comment-reply-target {
	display: block;
	margin-top: 6rpx;
	font-size: 22rpx;
	color: #9c8879;
}

.comment-content {
	display: block;
	margin-top: 10rpx;
	font-size: 27rpx;
	line-height: 1.65;
	color: #5f4634;
	white-space: pre-wrap;
	word-break: break-all;
	overflow-wrap: break-word;
}

.comment-actions {
	gap: 26rpx;
	margin-top: 14rpx;
}

.comment-action {
	display: flex;
	align-items: center;
	gap: 6rpx;
	min-height: 44rpx;
	padding: 6rpx 0;
	font-size: 23rpx;
	color: #9c8879;
}

.comment-action.liked {
	color: #c05454;
}

.comment-action.disabled {
	opacity: 0.45;
}

.event-like-btn.popping,
.comment-action.popping {
	animation: likePop 160ms ease;
}

@keyframes likePop {
	0% {
		transform: scale(1);
	}
	50% {
		transform: scale(1.18);
	}
	100% {
		transform: scale(1);
	}
}

.comment-action.delete-comment {
	color: #b7675e;
}

.comment-end {
	padding: 24rpx 0 0;
	text-align: center;
	font-size: 22rpx;
	color: #c0b2a4;
}

/* ===== 底部操作栏 ===== */
.bottom-bar {
	flex-shrink: 0;
	width: 100%;
	display: flex;
	gap: 20rpx;
	padding: 18rpx 28rpx calc(18rpx + env(safe-area-inset-bottom));
	background: var(--vus-bg-card);
	border-top: 1rpx solid var(--vus-hairline);
	backdrop-filter: blur(10px);
}

.bottom-btn {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	padding: 24rpx 0;
	border-radius: 20rpx;
	font-size: 28rpx;
	font-weight: 600;
	transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.bottom-btn:active {
	transform: scale(0.97);
}

.edit-btn {
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
	color: #fff;
}

.delete-btn {
	color: #984d39;
	border: 2rpx solid rgba(152, 77, 57, 0.24);
	background: #fff7ef;
}
/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.detail-page {
		width: 100%;
	}

	.top-nav {
		padding: 12px 24px;
		box-sizing: border-box;
	}

	.media-area {
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		height: auto;
		aspect-ratio: 16 / 9;
	}

	.content-area {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 0;
		box-sizing: border-box;
	}

	.bottom-bar {
		max-width: 960px;
		margin: 0 auto;
		left: 0;
		right: 0;
		padding: 16px 24px calc(16px + env(safe-area-inset-bottom));
		box-sizing: border-box;
	}

	.bottom-btn {
		padding: 18px 0;
	}
}
/* #endif */
</style>
