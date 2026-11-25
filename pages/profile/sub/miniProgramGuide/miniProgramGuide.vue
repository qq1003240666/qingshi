<template>
	<h5-back-btn />
	<scroll-view scroll-y class="qs-page guide-page">
		<view class="guide-hero qs-panel">
			<text class="guide-kicker">MINI PROGRAM GUIDE</text>
			<text class="guide-title">青史使用指南</text>
			<text class="guide-desc">一款记录人生经历、传承家族记忆的小程序。在这里，你可以记录自己的一生，绘制家族族谱，给未来留下时光胶囊，让每一段故事都被铭记。</text>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('quickstart')">
			<view class="guide-section-head">
				<text class="guide-section-title">🚀 快速上手</text>
				<text :class="['guide-section-arrow', sectionState.quickstart ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.quickstart ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-tip-list">
					<view class="guide-tip-item">
						<text class="guide-tip-index">01</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">完善个人资料</text>
							<text class="guide-tip-text">登录后先在「个人中心」完善你的生日、昵称等基本信息，这是记录生涯的基础。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">02</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">记录第一条生涯</text>
							<text class="guide-tip-text">进入「生涯」页面，点击底部 + 号，添加你人生中的第一个事件，可以是生日、入学、工作等任何值得纪念的时刻。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">03</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">探索更多功能</text>
							<text class="guide-tip-text">试试「族谱」搭建家族关系、「时光胶囊」给未来写信、「无限画布」留下你的痕迹，每一个功能都值得体验。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">04</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">使用 AI 助手</text>
							<text class="guide-tip-text">点击右下角的青灵助手，可以帮你导航页面、润色文案、回答问题，说"帮我润色一下"就能优化你正在编辑的内容。</text>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('features')">
			<view class="guide-section-head">
				<text class="guide-section-title">📖 功能详解</text>
				<text :class="['guide-section-arrow', sectionState.features ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.features ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-card-list">
					<view class="guide-card accent-card">
						<text class="guide-card-title">🗓️ 生涯</text>
						<text class="guide-card-text">以时间轴形式记录人生中的重要时刻。支持按年/按月/日历三种视图切换，可添加标题、时间、地点、详细内容和照片。</text>
						<text class="guide-card-sub">· 20 种事件标签：工作、学习、旅行、家庭、成就等，分类记录一目了然</text>
						<text class="guide-card-sub">· 阶段事件：记录持续一段时间的经历，如上学、工作任期</text>
						<text class="guide-card-sub">· 分享功能：生成专属分享页和二维码，让他人快速了解你的人生故事</text>
						<text class="guide-card-sub">· AI 助手支持：直接说"看看 2020 年的工作经历"就能快速定位并筛选</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">🌳 族谱</text>
						<text class="guide-card-text">绘制你的家族关系树，记录每一位家族成员的信息。支持添加临时用户，多人协作共同完善家族资料。</text>
						<text class="guide-card-sub">· 关系树视图：直观展示家族成员关系脉络</text>
						<text class="guide-card-sub">· 成员管理：添加、编辑家族成员基本信息</text>
						<text class="guide-card-sub">· 管理员机制：可设置正式用户为管理员，协助管理和审批</text>
						<text class="guide-card-sub">· 关联生涯：每位家庭成员都可以有独立的生涯记录</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">⏳ 时光胶囊</text>
						<text class="guide-card-text">给未来的自己或他人写一封信，封存文字、图片和视频，设定解锁日期，到时间才能打开。</text>
						<text class="guide-card-sub">· 设置接收人：可以写给自己，也可以写给指定的人</text>
						<text class="guide-card-sub">· 自定义解锁时间：几个月后、几年后，甚至几十年后</text>
						<text class="guide-card-sub">· 封存后不可修改：保留最真实的当下心情</text>
						<text class="guide-card-sub">· 到期提醒：解锁时会收到通知，开启来自过去的礼物</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">🎨 无限画布</text>
						<text class="guide-card-text">在一张无限大的公共画布上，留下属于你的痕迹。上传一张照片，配上一段故事，所有人都能看到你的分享。</text>
						<text class="guide-card-sub">· 自由定位：在画布上选择你喜欢的位置</text>
						<text class="guide-card-sub">· 关联生涯：画布上的每一个点都对应一段人生故事</text>
						<text class="guide-card-sub">· 探索他人：点击画布上的点，查看别人的人生经历</text>
						<text class="guide-card-sub">· 赞助墙：赞助用户的名字会永久展示在画布上</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">🏢 组织关系</text>
						<text class="guide-card-text">管理公司、学校、社团等组织的成员关系，搭建组织架构，记录每一位成员的角色和经历。</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">🔔 消息中心</text>
						<text class="guide-card-text">接收系统通知和审核消息。族谱添加成员、生涯同步申请等都需要在这里审批处理。</text>
					</view>
					<view class="guide-card">
						<text class="guide-card-title">🤖 青灵 AI 助手</text>
						<text class="guide-card-text">你的智能小助手，随时可以对话。支持页面导航、文案润色、功能咨询，帮你更高效地使用青史。</text>
						<text class="guide-card-sub">· 页面导航：说"去生涯""打开时光胶囊"直接跳转</text>
						<text class="guide-card-sub">· 文案润色：编辑时说"润色一下""帮我写得更好"优化内容</text>
						<text class="guide-card-sub">· 智能筛选：说"看看 2020 年的工作经历"自动定位+筛选</text>
						<text class="guide-card-sub">· 功能咨询：问"怎么用""有什么功能"获取使用帮助</text>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('tips')">
			<view class="guide-section-head">
				<text class="guide-section-title">💡 使用建议</text>
				<text :class="['guide-section-arrow', sectionState.tips ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.tips ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-tip-list">
					<view class="guide-tip-item">
						<text class="guide-tip-index">01</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">先完善个人资料</text>
							<text class="guide-tip-text">在「个人中心」完善生日、昵称等资料。在族谱页面可以添加临时用户，添加后自动成为对方管理员，可以管理其生涯和家族关系。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">02</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">合理使用存储空间</text>
							<text class="guide-tip-text">上传图片、视频和头像都会占用存储空间，可在「存储相册」里查看。清理对应生涯后会自动释放存储空间，建议根据需要选择是否上传原图。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">03</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">时光胶囊的仪式感</text>
							<text class="guide-tip-text">时光胶囊设定后内容不可查看，只有到解锁日期才能打开。建议写给重要的人或未来的自己，让时间赋予它特别的意义。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">04</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">谨慎设置管理员</text>
							<text class="guide-tip-text">管理员仅支持设置正式用户。设置后对方可以代替你操作多数事项，如修改生涯事件、协助审批消息等，请确保你信任对方。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">05</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">内容审核说明</text>
							<text class="guide-tip-text">本应用上传的所有文字、图片、视频都已接入内容审核。如发现涉政、涉黄等非法内容，系统将自动清理，请文明使用。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">06</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">善用 AI 助手</text>
							<text class="guide-tip-text">右下角的青灵助手可以帮你快速导航、润色文案、筛选生涯记录。不知道怎么用时，直接问青灵就好～</text>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('pricing')">
			<view class="guide-section-head">
				<text class="guide-section-title">💰 费用说明</text>
				<text :class="['guide-section-arrow', sectionState.pricing ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.pricing ? 'is-expanded' : 'is-collapsed']">
				<view class="guide-tip-list">
					<view class="guide-tip-item">
						<text class="guide-tip-index">01</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">基础功能完全免费</text>
							<text class="guide-tip-text">本小程序所有基础功能全部免费，包括生涯记录、族谱管理、时光胶囊、无限画布等核心功能。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">02</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">为什么需要收取存储费用</text>
							<text class="guide-tip-text">青史的使命是让数据永久留存。您上传的每一段经历、每一张照片、每一段视频、每一行文字，我们都需要考虑将其安全存储几十年甚至上百年，确保这些记忆能够跨越时间传递给后代。长期数据存储涉及持续的服务器、带宽和运维成本，因此需要收取一定的存储费用。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">03</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">基础存储空间</text>
							<text class="guide-tip-text">每位用户基础可上传约 20M 的图片或视频文件，足以记录人生中最珍贵的瞬间。文字记录不占用此配额。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">04</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">升级存储配额</text>
							<text class="guide-tip-text">如果您想记录更丰富的人生故事，需要上传更多视频或图片，可以选择升级存储配额，让更多记忆得以永久保存。</text>
						</view>
					</view>
					<view class="guide-tip-item">
						<text class="guide-tip-index">05</text>
						<view class="guide-tip-content">
							<text class="guide-tip-title">支持与赞助</text>
							<text class="guide-tip-text">如果您认同青史的理念，觉得它有意义，可以选择赞助小程序。赞助人名单将永久展示在无限画布页面，感谢您的支持，让这份事业得以延续。</text>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view class="guide-section qs-panel" @click="toggleSection('contact')">
			<view class="guide-section-head">
				<text class="guide-section-title">📮 联系我们</text>
				<text :class="['guide-section-arrow', sectionState.contact ? 'is-open' : '']">+</text>
			</view>
			<view :class="['guide-section-body', sectionState.contact ? 'is-expanded' : 'is-collapsed']">
				<view class="faq-list">
					<view class="faq-item contact-card">
						<text class="faq-question">功能建议与合作沟通</text>
						<text class="faq-answer">如果您在使用过程中有建议、发现问题，或希望和我们沟通合作，欢迎联系作者。</text>
						<text class="faq-answer">· 微信号：qq1003240666</text>
						<text class="faq-answer">· 抖音号：三十不立</text>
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
		<AiFloatingAssistant />
	</scroll-view>
</template>

<script setup>
	import { reactive, ref } from 'vue'
	import { onShow } from '@dcloudio/uni-app'
	import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'
	import { APP_CONFIG } from '@/config/app'

	const sectionState = reactive({
		quickstart: false,
		features: false,
		tips: false,
		pricing: false,
		contact: false
	})
	const currentUid = ref('')

	function toggleSection(sectionKey) {
		sectionState[sectionKey] = !sectionState[sectionKey]
	}

	function syncCurrentUid() {
		currentUid.value = String(uni.getStorageSync(APP_CONFIG.storageKeys.myUid) || '').trim()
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
		color: var(--vus-text-title);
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
		color: var(--vus-accent);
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
		max-height: 5000rpx;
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

	.guide-card-sub {
		display: block;
		margin-top: 8rpx;
		font-size: 23rpx;
		line-height: 1.7;
		color: #8a7360;
		padding-left: 12rpx;
		border-left: 4rpx solid rgba(138, 75, 42, 0.2);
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

	.guide-tip-content {
		flex: 1;
		display: flex;
		flex-direction: column;
		gap: 8rpx;
	}

	.guide-tip-title {
		font-size: 27rpx;
		font-weight: 600;
		color: #4e2c19;
		line-height: 1.4;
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
		color: var(--vus-accent);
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

	/* #ifdef H5 */
	@media screen and (min-width: 768px) {
		.guide-page {
			max-width: 760px;
			margin: 0 auto;
			padding: 24px 0 40px;
			box-sizing: border-box;
		}

		.guide-hero,
		.guide-section {
			margin-bottom: 16px;
		}

		.guide-hero {
			padding: 24px 28px;
			border-radius: 18px;
		}

		.guide-kicker {
			font-size: 12px;
			letter-spacing: 4px;
		}

		.guide-title {
			font-size: 30px;
		}

		.guide-desc,
		.guide-card-text,
		.guide-tip-text,
		.faq-answer {
			font-size: 16px;
			line-height: 1.8;
		}

		.guide-section {
			padding: 24px 28px;
			border-radius: 18px;
		}

		.guide-section-title {
			font-size: 20px;
		}

		.guide-card,
		.faq-item {
			padding: 20px;
			border-radius: 14px;
		}

		.guide-card-title,
		.faq-question {
			font-size: 18px;
		}

		.guide-card-sub,
		.guide-tip-title {
			font-size: 15px;
			line-height: 1.8;
		}

		.guide-tip-index {
			min-width: 32px;
			height: 32px;
			line-height: 32px;
			font-size: 13px;
		}

		.guide-section-body.is-expanded {
			max-height: none;
		}
	}
	/* #endif */
</style>
