<template>
	<scroll-view scroll-y class="qs-page guide-page">
		<view class="guide-hero qs-panel">
			<text class="guide-kicker">MINI PROGRAM GUIDE</text>
			<text class="guide-title">小程序说明</text>
			<text class="guide-desc">本应用励志做一款能够帮助用户将自己存在过的证明永久保留，可以给未来的人提供一份了解祖先和我们经历这个时代的数据。</text>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('features')">
			<view class="guide-section-head">
				<text class="guide-section-title">你可以做什么</text>
				<text :class="['guide-section-arrow', sectionState.features ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.features ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-card-list">
					<view class="guide-card accent-card">
						<text class="guide-card-title">族谱</text>
						<text class="guide-card-text">家族关系管理，查看家族关系树、浏览家族成员，并逐步完善人物资料与生涯等关联信息，可以与其他人账号同步共同查看和管理家族信息。</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">生涯</text>
						<text class="guide-card-text">可以 为自己或其他人 记录事迹以时间线的方式展示，快速查看某个时间段发生的事件，分享功能将自己或其他人希望对外展示的经历，单独形成分享页面，提供一个二维码提供他人扫码查看，让别人快速了解自己或其他用户</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">时光胶囊</text>
						<text class="guide-card-text">封存当下想留给未来 的文字或视频图片，设置接收人和解锁日期，到指定的日期解封让接收人可以查看。</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">消息管理</text>
						<text class="guide-card-text">族谱中添加&删除家庭关系成员，生涯同步经历，等需要审核可以在消息管理中 审批，系统会发送部分通知用户的消息。</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">无限画布</text>
						<text class="guide-card-text">可以在一张无限大的画布留下您的痕迹，记录属于自己的坐标与内容。</text>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('tips')">
			<view class="guide-section-head">
				<text class="guide-section-title">使用建议</text>
				<text :class="['guide-section-arrow', sectionState.tips ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.tips ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-tip-list">
					<view class="guide-tip-item">
						<text class="guide-tip-index">01</text>
						<text class="guide-tip-text">先完善自己的个人资料，在族谱页面可以再继续添加临时用户，添加临时用户后自动成为对方管理员，可以对临时用户的生涯或家族关系进行管理。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">02</text>
						<text class="guide-tip-text">小程序上传图片、视频和头像都会占用存储空间，可在“存储相册”里查看，清理对应生涯后自动会释放存储空间，建议在上传图片的时候确定是否需要原图来节省空间。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">03</text>
						<text class="guide-tip-text">时光胶囊，在设定时光胶囊后内容不可查看，只有到解锁事件才可以查看。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">04</text>
						<text class="guide-tip-text">请在资料设置中妥善设置管理员，管理员仅支持设置正是用户，设置其他人为管理员后，对方可以代替你操作多数事项，比如修改生涯事件、协助审批消息等。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">05</text>
						<text class="guide-tip-text">本应用上传的所有文字、图片、视频都已经接入内容审核，如果内容审核发现有涉政、涉黄、等非法言论或媒体将进行自动清理。</text>
					</view>
				</view>
			</view>
		</view>

		<!-- 		
		<view class="guide-section qs-panel" @click="toggleSection('faq')">
			<view class="guide-section-head">
				<text class="guide-section-title">常见提示</text>
				<text :class="['guide-section-arrow', sectionState.faq ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.faq ? 'is-expanded' : 'is-collapsed']">
				<view class="faq-list">
				<view class="faq-item">
					<text class="faq-question">登录后为什么有些内容还是空白？</text>
					<text class="faq-answer">部分页面会根据当前账号、资料完整度和关联数据动态展示，初次使用时需要先补充人物或生涯信息。</text>
				</view>
				<view class="faq-item">
					<text class="faq-question">上传内容删除后会怎样？</text>
					<text class="faq-answer">删除资源后，相关存储空间会同步释放；如果是业务数据引用的媒体，删除前建议先确认是否仍在使用。</text>
				</view>
				<view class="faq-item">
					<text class="faq-question">为什么搜不到某些用户？</text>
					<text class="faq-answer">部分功能只支持正式用户参与，若目标用户不是正式账号，系统不会出现在对应的可选列表中。</text>
				</view>
				</view>
			</view>
		</view> -->

		<view class="guide-section qs-panel" @click="toggleSection('pricing')">
			<view class="guide-section-head">
				<text class="guide-section-title">费用说明</text>
				<text :class="['guide-section-arrow', sectionState.pricing ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.pricing ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-tip-list">
					<view class="guide-tip-item">
						<text class="guide-tip-index">01</text>
						<text class="guide-tip-text">本小程序所有基础功能全部免费。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">02</text>
						<text class="guide-tip-text">但是考虑到小程序运行成本和高额的存储费用，我们会限制用户可以上传文件的大小，每个用户基础可上传约 20M 的图片或视频文件。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">03</text>
						<text class="guide-tip-text">如果你想让自己的生涯更丰富，需要上传更多的视频或图片，可以选择升级配额。</text>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">04</text>
						<text class="guide-tip-text">如果您喜欢本应用的功能，并且觉得本应用有意义，也可以选择赞助小程序。我们会将赞助人名单永久放在无限画布页面，感谢您的支持。</text>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('contact')">
			<view class="guide-section-head">
				<text class="guide-section-title">联系我们</text>
				<text :class="['guide-section-arrow', sectionState.contact ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.contact ? 'is-expanded' : 'is-collapsed']">
				<view class="faq-list">
					<view class="faq-item contact-card">
						<text class="faq-question">功能建议与合作沟通</text>
						<text class="faq-answer">如果您在使用过程中有建议、发现问题，或希望和我们沟通合作，欢迎联系作者微信号：qq1003240666，抖音号 三十bu。</text>
					</view>
				</view>
			</view>
		</view>
		<!-- 
		<view class="guide-section qs-panel invite-entry-card">
			<text class="guide-section-title">完善资料调试入口</text>
			<text class="guide-card-text">用于测试自动注册后的分步完善资料流程，可直接跳转到新的完善资料页面。</text>
			<view class="invite-entry-link" @click="openCompleteProfilePage">
				<text class="invite-entry-link-text">进入完善资料页</text>
				<text class="invite-entry-link-meta">uid={{ currentUid || '未登录用户' }}</text>
			</view>
		</view>
		 -->
	</scroll-view>
</template>

<script setup>
	import { reactive, ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'

	const sectionState = reactive({
		features: false,
		tips: false,
		faq: false,
		pricing: false,
		contact: false
	})
	const currentUid = ref('')

	function toggleSection(sectionKey) {
		sectionState[sectionKey] = !sectionState[sectionKey]
	}

	function syncCurrentUid() {
		currentUid.value = String(uni.getStorageSync('myUid') || '').trim()
	}

	// function openCompleteProfilePage() {
	// 	const safeUid = String(currentUid.value || '').trim()
	// 	uni.navigateTo({
	// 		url: `/pages/profile/completeProfile/completeProfile?uid=${encodeURIComponent(safeUid)}&auto_registered=1`
	// 	})
	// }

	onShow(() => {
		syncCurrentUid()
	})

	// function openInviteRegistryPage() {
	// 	uni.navigateTo({
	// 		url: '/pages/profile/inviteRegistry/inviteRegistry?u=217788392346988364&s=6600d3'
	// 	})
	// }
</script>

<style scoped>
	.guide-page {
		padding-bottom: 28rpx;
	}

	.guide-hero,
	.guide-section {
		margin-bottom: 22rpx;
	}

	.guide-hero {
		padding: 34rpx 30rpx;
		background: linear-gradient(140deg, rgba(255, 245, 227, 0.98) 0%, rgba(249, 236, 214, 0.95) 52%, rgba(255, 252, 247, 0.96) 100%);
		border-radius: 32rpx;
		box-shadow: 0 18rpx 40rpx rgba(95, 46, 24, 0.08);
		display: flex;
		flex-direction: column;
		gap: 14rpx;
	}

	.guide-kicker {
		font-size: 20rpx;
		letter-spacing: 6rpx;
		color: #9a7650;
	}

	.guide-title {
		font-size: 44rpx;
		font-weight: 700;
		line-height: 1.2;
		color: #4a2818;
	}

	.guide-desc {
		font-size: 26rpx;
		line-height: 1.8;
		color: #6f5a49;
	}

	.guide-section {
		padding: 28rpx;
		background: linear-gradient(145deg, rgba(255, 251, 244, 0.96) 0%, rgba(246, 238, 227, 0.96) 100%);
		border-radius: 28rpx;
	}

	.guide-section-head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16rpx;
		margin-bottom: 18rpx;
		padding-bottom: 8rpx;
	}

	.guide-section-title {
		display: block;
		font-size: 32rpx;
		font-weight: 700;
		color: #4f2c1a;
	}

	.guide-section-arrow {
		min-width: 44rpx;
		height: 44rpx;
		line-height: 44rpx;
		text-align: center;
		border-radius: 50%;
		background: rgba(138, 75, 42, 0.1);
		font-size: 28rpx;
		font-weight: 700;
		color: #8a4b2a;
		transform: rotate(0deg);
		transition: transform 0.22s ease, background-color 0.22s ease;
	}

	.guide-section-arrow.is-open {
		transform: rotate(45deg);
		background: rgba(138, 75, 42, 0.16);
	}

	.guide-section-body {
		overflow: hidden;
		transform-origin: top center;
		transition: max-height 0.26s ease, opacity 0.2s ease, transform 0.22s ease, margin-top 0.22s ease;
	}

	.guide-section-body.is-expanded {
		max-height: 2400rpx;
		opacity: 1;
		transform: translateY(0);
	}

	.guide-section-body.is-collapsed {
		max-height: 0;
		opacity: 0;
		transform: translateY(-8rpx);
	}

	.guide-card-list,
	.guide-tip-list,
	.faq-list {
		display: flex;
		flex-direction: column;
		gap: 16rpx;
	}

	.guide-card,
	.faq-item {
		padding: 22rpx;
		border-radius: 22rpx;
		background: rgba(255, 255, 255, 0.62);
		border: 2rpx solid rgba(138, 75, 42, 0.08);
	}

	.contact-card {
		background: linear-gradient(135deg, rgba(255, 248, 233, 0.98) 0%, rgba(245, 233, 208, 0.95) 100%);
	}

	.accent-card {
		background: linear-gradient(135deg, rgba(255, 244, 220, 0.98) 0%, rgba(247, 226, 188, 0.95) 100%);
	}

	.guide-card-title,
	.faq-question {
		display: block;
		margin-bottom: 10rpx;
		font-size: 28rpx;
		font-weight: 700;
		color: #4e2c19;
	}

	.guide-card-text,
	.faq-answer {
		font-size: 25rpx;
		line-height: 1.8;
		color: #6e5a4a;
	}

	.guide-tip-item {
		display: flex;
		align-items: flex-start;
		gap: 16rpx;
		padding: 20rpx 0;
		border-bottom: 2rpx solid rgba(138, 75, 42, 0.08);
	}

	.guide-tip-item:last-child {
		border-bottom: 0;
		padding-bottom: 0;
	}

	.guide-tip-index {
		min-width: 54rpx;
		height: 54rpx;
		line-height: 54rpx;
		text-align: center;
		border-radius: 50%;
		background: rgba(138, 75, 42, 0.12);
		font-size: 22rpx;
		font-weight: 700;
		color: #8a4b2a;
	}

	.guide-tip-text {
		flex: 1;
		font-size: 25rpx;
		line-height: 1.8;
		color: #5d493b;
	}

	.invite-entry-card {
		display: flex;
		flex-direction: column;
		gap: 16rpx;
	}

	.invite-entry-link {
		padding: 22rpx;
		border-radius: 22rpx;
		background: linear-gradient(135deg, rgba(255, 244, 220, 0.98) 0%, rgba(247, 226, 188, 0.95) 100%);
		border: 2rpx solid rgba(138, 75, 42, 0.12);
		display: flex;
		flex-direction: column;
		gap: 8rpx;
	}

	.invite-entry-link-text {
		font-size: 28rpx;
		font-weight: 700;
		color: #4e2c19;
	}

	.invite-entry-link-meta {
		font-size: 22rpx;
		line-height: 1.6;
		color: #7a6553;
		word-break: break-all;
	}
</style>