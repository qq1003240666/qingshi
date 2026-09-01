<template>
	<view class="qs-page avatar-detail-page">
		<view v-if="loading" class="detail-loading">加载中...</view>
		<view v-else-if="!avatar.avatar_id" class="detail-empty">分身不存在或已被删除</view>
		<view v-else class="detail-content">
			<!-- 头部信息 -->
			<view class="hero-shell">
				<view class="hero-glow hero-glow-left"></view>
				<view class="hero-glow hero-glow-right"></view>
				<view class="qs-panel hero-panel">
					<view class="hero-top">
						<image class="hero-avatar" :src="avatar.avatar_icon || targetUserInfo.avatar_display_url || targetUserInfo.avatar || defaultAvatar" mode="aspectFill" />
						<view class="hero-copy">
							<text class="hero-kicker">AI AVATAR</text>
							<view class="hero-name-row">
								<text v-if="!editingName" class="hero-name">{{ avatar.avatar_name || '未命名分身' }}</text>
								<input v-else v-model="editNameValue" class="hero-name-input" maxlength="20" placeholder="输入分身名称" @blur="saveAvatarName" @confirm="saveAvatarName" />
								<view v-if="!editingName" class="hero-edit-btn" @click="startEditName">
									<text class="hero-edit-icon">✎</text>
								</view>
								<view v-if="editingName" class="hero-edit-btn confirm" @click="saveAvatarName">
									<text class="hero-edit-icon">✓</text>
								</view>
							</view>
							<view class="hero-meta-row">
								<text class="hero-tag" :class="`tag-${avatar.status}`">{{ statusText(avatar.status) }}</text>
								<text class="hero-target">归属：{{ targetUserInfo.nickname || '加载中...' }}</text>
							</view>
						</view>
					</view>
				</view>
			</view>

			<!-- 步骤进度条 -->
			<view class="qs-panel progress-panel">
				<view class="progress-step" :class="{ done: voiceDone, active: activeTab === 'voice' }" @click="activeTab = 'voice'">
					<view class="progress-step-dot">
						<text v-if="voiceDone" class="step-check">✓</text>
						<text v-else class="step-num">1</text>
					</view>
					<text class="progress-step-label">声音复刻</text>
				</view>
				<view class="progress-line" :class="{ filled: voiceDone }"></view>
				<view class="progress-step" :class="{ done: skillDone, active: activeTab === 'skill' }" @click="activeTab = 'skill'">
					<view class="progress-step-dot">
						<text v-if="skillDone" class="step-check">✓</text>
						<text v-else class="step-num">2</text>
					</view>
					<text class="progress-step-label">性格生成</text>
				</view>
				<view class="progress-line" :class="{ filled: skillDone }"></view>
				<view class="progress-step" :class="{ done: permDone, active: activeTab === 'perm' }" @click="activeTab = 'perm'">
					<view class="progress-step-dot">
						<text v-if="permDone" class="step-check">✓</text>
						<text v-else class="step-num">3</text>
					</view>
					<text class="progress-step-label">权限管理</text>
				</view>
			</view>

			<!-- ==================== Tab: 声音复刻 ==================== -->
			<view v-if="activeTab === 'voice'" class="tab-content">
				<!-- 朗读范本（仅未上传语音时显示） -->
				<view v-if="!avatar.voice_status" class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">STEP 01 · 朗读范本</text>
					</view>
					<view class="sample-text-box">
						<text class="sample-text-content">{{ sampleText }}</text>
					</view>
					<text class="step-hint">请按住下方按钮，朗读这段文字（约15秒），声音将上传进行音色复刻</text>
				</view>

				<!-- 复刻状态卡片（非初始状态时显示） -->
				<view v-if="avatar.voice_status" class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">复刻状态</text>
						<view class="voice-status-refresh" @click="refreshVoice"><text>刷新</text></view>
					</view>
					<view class="voice-status-display">
						<view class="voice-status-indicator" :class="`vsi-${avatar.voice_status}`"></view>
						<text class="voice-status-text" :class="`vs-${avatar.voice_status}`">{{ voiceStatusText(avatar.voice_status) }}</text>
					</view>
					<text v-if="avatar.voice_status === 'failed' && avatar.voice_error" class="voice-error-text">{{ avatar.voice_error }}</text>
					<view v-if="avatar.voice_sample_oss" class="voice-play-sample" @click="playSample">
						<text class="voice-play-sample-text">试听录音样本</text>
					</view>
					<text v-if="avatar.voice_status === 'pending'" class="voice-pending-hint">我们将对您的声音进行复刻，请等待一段时间后点击"刷新"查看结果</text>
					<!-- 复刻完成后可重新录制 -->
					<view v-if="avatar.voice_status === 'success'" class="reclone-btn-row">
						<view class="reclone-btn" @click="resetVoiceForReclone">
							<text>重新录制</text>
						</view>
					</view>
				</view>

				<!-- 录音 + 上传按钮（仅初始状态显示） -->
				<view v-if="!avatar.voice_status && !reclone.recording && !reclone.hasRecorded && !reclone.uploading && !reclone.audioFile" class="record-btn-area">
					<view class="record-btn" @touchstart="startReclone" @touchend="stopReclone" @touchcancel="stopReclone">
						<view class="record-btn-ring"></view>
						<view class="record-btn-core">
							<text class="record-icon">🎤</text>
							<text class="record-text">按住录音</text>
						</view>
					</view>
				</view>
				<view v-if="!avatar.voice_status && !reclone.recording && !reclone.hasRecorded && !reclone.uploading && !reclone.audioFile" class="upload-audio-area">
					<text class="upload-audio-or">— 或 —</text>
					<view class="upload-audio-btn" @click="chooseAudioFile">
						<text class="upload-audio-icon">📁</text>
						<text class="upload-audio-text">选择音频文件</text>
					</view>
					<text class="upload-audio-hint">支持 mp3、wav、m4a 格式，建议 10~30 秒</text>
				</view>

				<!-- 已选择音频文件预览 -->
				<view v-if="!avatar.voice_status && reclone.audioFile && !reclone.uploading && !reclone.hasRecorded" class="qs-panel preview-card">
					<text class="preview-hint">已选择：{{ reclone.audioFileName }}</text>
					<view class="preview-btns">
						<view class="preview-btn play" :class="{paused: !reclone.playing}" @click="playRecordedLocal">
							<text class="preview-btn-icon">{{ reclone.playing ? '⏸' : '▶' }}</text>
							<text class="preview-btn-text">{{ reclone.playing ? '暂停' : '试听' }}</text>
						</view>
						<view class="preview-btn redo" @click="resetReclone">
							<text class="preview-btn-icon">↻</text>
							<text class="preview-btn-text">重选</text>
						</view>
						<view class="preview-btn upload" @click="confirmUploadVoice">
							<text class="preview-btn-icon">↑</text>
							<text class="preview-btn-text">上传</text>
						</view>
					</view>
				</view>

				<!-- 录音进度条 -->
				<view v-if="reclone.recording" class="qs-panel record-progress-card">
					<view class="record-progress-header">
						<text class="record-progress-title">正在录音</text>
						<view class="recording-pulse"></view>
					</view>
					<view class="progress-bar">
						<view class="progress-fill" :class="{yellow: reclone.duration < 15, green: reclone.duration >= 15}" :style="'width:' + (reclone.duration / 30 * 100) + '%'" />
					</view>
					<view class="progress-info">
						<text class="progress-time">{{ reclone.duration }}s / 30s</text>
						<text v-if="reclone.duration < 15" class="progress-hint">至少录制15秒</text>
						<text v-else class="progress-hint green">随时可以松开</text>
					</view>
					<view class="stop-btn" @touchend="stopReclone" @touchcancel="stopReclone"><text>松开结束</text></view>
				</view>

				<!-- 试听 + 上传 -->
				<view v-if="reclone.hasRecorded && !reclone.uploading" class="qs-panel preview-card">
					<text class="preview-hint">已录制 {{ reclone.duration }} 秒，请试听确认后上传</text>
					<view class="preview-btns">
					<view class="preview-btn play" :class="{paused: !reclone.playing}" @click="playRecordedLocal">
						<text class="preview-btn-icon">{{ reclone.playing ? '⏸' : '▶' }}</text>
						<text class="preview-btn-text">{{ reclone.playing ? '暂停' : '试听' }}</text>
					</view>
						<view class="preview-btn redo" @click="resetReclone">
							<text class="preview-btn-icon">↻</text>
							<text class="preview-btn-text">重录</text>
						</view>
						<view class="preview-btn upload" @click="confirmUploadVoice">
							<text class="preview-btn-icon">↑</text>
							<text class="preview-btn-text">上传</text>
						</view>
					</view>
				</view>

				<!-- 上传中 -->
				<view v-if="reclone.uploading" class="qs-panel uploading-card">
					<view class="uploading-spinner"></view>
					<text class="uploading-text">正在上传并触发复刻...</text>
				</view>
			</view>

			<!-- ==================== Tab: 性格生成 ==================== -->
			<view v-if="activeTab === 'skill'" class="tab-content">
				<!-- 已有性格时显示编辑区 -->
				<view v-if="avatar.skill_text && !regenerating" class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">分身性格（可手动修改）</text>
						<view class="regen-btn" @click="startRegenerate"><text>重新生成</text></view>
					</view>
					<textarea v-model="skillEditValue" class="skill-textarea" maxlength="600" />
					<view class="qs-button save-btn" :class="{disabled: savingSkill}" @click="saveSkill">
						<text>{{ savingSkill ? '保存中' : '保存修改' }}</text>
					</view>
				</view>

				<!-- 问卷答题模式 -->
				<view v-else class="qs-panel quiz-card">
					<view class="quiz-header">
						<text class="step-kicker">STEP 02 · 性格问卷</text>
						<text class="quiz-progress-text">{{ currentQuestionIdx + 1 }} / {{ questions.length }}</text>
					</view>

					<!-- 进度条 -->
					<view class="quiz-progress-bar">
						<view class="quiz-progress-fill" :style="'width:' + ((currentQuestionIdx + 1) / questions.length * 100) + '%'" />
					</view>

					<!-- 当前题目 -->
					<view class="quiz-question-area">
						<view class="quiz-question-num">{{ currentQuestionIdx + 1 }}</view>
						<text class="quiz-question-title">{{ currentQuestion.title }}</text>
					</view>

					<!-- 选项 -->
					<view v-if="currentQuestion.options && currentQuestion.options.length" class="quiz-options">
						<view v-for="opt in currentQuestion.options" :key="opt.value" class="quiz-option" :class="{active: answers[currentQuestion.key] === opt.value}" @click="selectQuizAnswer(opt.value)">
							<text>{{ opt.label }}</text>
						</view>
					</view>
					<textarea v-else v-model="answers[currentQuestion.key]" class="quiz-input" :placeholder="currentQuestion.placeholder || '请输入'" maxlength="100" @blur="onQuizInputBlur" />

					<!-- 导航按钮 -->
					<view class="quiz-nav">
						<view class="quiz-nav-btn prev" :class="{disabled: currentQuestionIdx === 0}" @click="prevQuestion">
							<text>上一题</text>
						</view>
						<view v-if="currentQuestionIdx < questions.length - 1" class="quiz-nav-btn next" @click="nextQuestion">
							<text>下一题</text>
						</view>
						<view v-else class="quiz-nav-btn submit" :class="{disabled: generatingSkill}" @click="generateSkill">
							<text>{{ generatingSkill ? '生成中...' : '提交生成' }}</text>
						</view>
					</view>
				</view>
			</view>

			<!-- ==================== Tab: 权限管理 ==================== -->
			<view v-if="activeTab === 'perm'" class="tab-content">
				<view class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">STEP 03 · 生涯读取范围</text>
					</view>
					<text class="step-hint-small">该 AI 分身可以知晓主人的哪些生涯故事</text>
					<view class="radio-row">
						<view class="radio-item" :class="{active: permForm.career_scope === 'full'}" @click="permForm.career_scope = 'full'">
							<view class="radio-dot" :class="{on: permForm.career_scope === 'full'}"></view>
							<text>全部生涯</text>
						</view>
						<view class="radio-item" :class="{active: permForm.career_scope === 'shared'}" @click="openSharePicker">
							<view class="radio-dot" :class="{on: permForm.career_scope === 'shared'}"></view>
							<text>指定分享</text>
						</view>
					</view>
					<view v-if="permForm.career_scope === 'shared'" class="share-selected-box" @click="openSharePicker">
						<view class="share-selected-main">
							<text class="share-selected-title">{{ permForm.shared_title || '请选择分享生涯' }}</text>
							<text v-if="permForm.shared_id" class="share-selected-id">ID: {{ permForm.shared_id }}</text>
						</view>
						<text class="share-selected-arrow">›</text>
					</view>
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">初始提示</text>
					</view>
					<text class="step-hint-small">用户进入对话后看到的第一条消息，留空则使用默认提示</text>
					<textarea v-model="permForm.greeting" class="skill-textarea" placeholder="你好，我是{name}的AI分身。你可以问我关于ta的过往经历、性格爱好和生活故事..." maxlength="200" />
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">可见范围</text>
					</view>
					<view class="radio-col">
						<view class="radio-item-col" :class="{active: permForm.visibility === 'all'}" @click="permForm.visibility = 'all'">
							<view class="radio-dot" :class="{on: permForm.visibility === 'all'}"></view>
							<view class="radio-item-col-copy">
								<text class="radio-item-col-title">所有人可见</text>
								<text class="radio-item-col-desc">所有用户都可以与该分身对话</text>
							</view>
						</view>
						<view class="radio-item-col" :class="{active: permForm.visibility === 'self'}" @click="permForm.visibility = 'self'">
							<view class="radio-dot" :class="{on: permForm.visibility === 'self'}"></view>
							<view class="radio-item-col-copy">
								<text class="radio-item-col-title">仅自己可见</text>
								<text class="radio-item-col-desc">只有自己可以与该分身对话</text>
							</view>
						</view>
						<view class="radio-item-col" :class="{active: permForm.visibility === 'designated'}" @click="onClickDesignatedVisibility">
							<view class="radio-dot" :class="{on: permForm.visibility === 'designated'}"></view>
							<view class="radio-item-col-copy">
								<text class="radio-item-col-title">指定人可见</text>
								<text class="radio-item-col-desc">只有被选择的用户可以与该分身对话</text>
							</view>
						</view>
					</view>
					<view v-if="permForm.visibility === 'designated'" class="designated-box">
						<view v-if="!permForm.designated_uids.length" class="designated-empty" @click="openDesignatedUserPicker">
							<text class="designated-empty-text">点击选择用户</text>
							<text class="designated-empty-arrow">›</text>
						</view>
						<view v-else class="designated-selected" @click="openDesignatedUserPicker">
							<scroll-view scroll-x class="designated-scroll" show-scrollbar="false">
								<view class="designated-chip-list">
									<view v-for="(u, i) in designatedDisplayList" :key="i" class="designated-chip">
										<image class="designated-chip-avatar" :src="u.avatar || defaultAvatar" mode="aspectFill" />
										<text class="designated-chip-name">{{ u.nickname || u.uid }}</text>
									</view>
								</view>
							</scroll-view>
							<text class="designated-count">{{ permForm.designated_uids.length }}人</text>
							<text class="designated-empty-arrow">›</text>
						</view>
					</view>
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<text class="step-kicker">入口可见位置</text>
					</view>
					<text class="step-hint-small">勾选后，该分身会在对应页面的 AI 分身入口中出现</text>
					<view class="entry-list">
						<view class="entry-row">
							<view class="entry-copy">
								<text class="entry-title">生涯页</text>
								<text class="entry-desc">生涯详情顶部「AI分身」按钮（默认开启）</text>
							</view>
							<switch :checked="permForm.entries_career" disabled color="#8a6d3b" class="entry-switch-readonly" />
						</view>
						<view class="entry-row">
							<view class="entry-copy">
								<text class="entry-title">族谱页</text>
								<text class="entry-desc">族谱卡片右侧菜单「AI 分身」入口</text>
							</view>
							<switch :checked="permForm.entries_family" @change="(e)=>permForm.entries_family = !!e.detail.value" color="#8a6d3b" />
						</view>
						<view class="entry-row">
							<view class="entry-copy">
								<text class="entry-title">组织页</text>
								<text class="entry-desc">组织成员卡片右侧菜单「AI 分身」入口</text>
							</view>
							<switch :checked="permForm.entries_org" @change="onToggleEntryOrg" color="#8a6d3b" />
						</view>
					</view>
					<view v-if="permForm.entries_org" class="entry-org-panel">
						<view class="radio-row">
							<view class="radio-item" :class="{active: permForm.entries_org_scope === 'all'}" @click="permForm.entries_org_scope = 'all'">
								<view class="radio-dot" :class="{on: permForm.entries_org_scope === 'all'}"></view>
								<text>所有我所在的组织</text>
							</view>
							<view class="radio-item" :class="{active: permForm.entries_org_scope === 'selected'}" @click="onClickSelectedOrgScope">
								<view class="radio-dot" :class="{on: permForm.entries_org_scope === 'selected'}"></view>
								<text>指定组织</text>
							</view>
						</view>
						<view v-if="permForm.entries_org_scope === 'selected'" class="entry-org-selected-box">
							<view v-if="entryOrgLoading" class="entry-org-status">加载我的组织...</view>
							<view v-else-if="!entryOrgList.length" class="entry-org-status">暂无加入的组织</view>
							<view v-else class="entry-org-list">
								<view
									v-for="org in entryOrgList"
									:key="org.org_id"
									class="entry-org-card"
									:class="{active: permForm.entries_org_ids.includes(org.org_id)}"
									@click="toggleOrgId(org.org_id)"
								>
									<view class="entry-org-main">
										<text class="entry-org-name">{{ org.org_name || org.org_id }}</text>
										<text class="entry-org-role" v-if="org.role_title">{{ org.role_title }}</text>
									</view>
									<view v-if="permForm.entries_org_ids.includes(org.org_id)" class="entry-org-check">✓</view>
								</view>
							</view>
						</view>
					</view>
				</view>

				<view v-if="!readyToSave" class="qs-panel step-card">
					<text class="step-hint">需要先完成声音复刻和性格生成，才能保存 AI 形象</text>
				</view>
				<view class="qs-button save-btn" :class="{disabled: savingPerm || !readyToSave}" @click="savePerm">
					<text>{{ savingPerm ? '保存中...' : '保存 AI 形象' }}</text>
				</view>
			</view>

			<!-- 分享生涯选择弹窗 -->
			<view v-if="sharePickerVisible" class="share-picker-overlay" @click="closeSharePicker">
				<view class="share-picker-dialog" @click.stop>
					<view class="share-picker-header">
						<text class="share-picker-title">选择分享生涯</text>
						<view class="share-picker-close" @click="closeSharePicker">×</view>
					</view>
					<text class="share-picker-subtitle">为该分身选择要关联的生涯可见范围</text>
					<scroll-view scroll-y class="share-picker-scroll">
						<view v-if="shareListLoading" class="share-picker-status">加载中...</view>
						<view v-else-if="!shareList.length" class="share-picker-status">当前没有可选分享，请先创建生涯分享</view>
						<view v-else class="share-picker-list">
							<view
								v-for="item in shareList"
								:key="item.share_id"
								class="share-option-card"
								:class="{ active: permForm.shared_id === String(item.share_id || '').trim() }"
								@click="selectShare(item)"
							>
								<view class="share-option-main">
									<text class="share-option-title">{{ item.title || '未命名分享' }}</text>
									<text class="share-option-desc">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
								</view>
								<text v-if="permForm.shared_id === String(item.share_id || '').trim()" class="share-option-check">✓</text>
							</view>
						</view>
					</scroll-view>
					<view class="share-picker-actions">
						<view class="share-picker-btn ghost" @click="closeSharePicker"><text>取消</text></view>
						<view class="share-picker-btn confirm" @click="confirmSharePicker"><text>确定</text></view>
					</view>
				</view>
			</view>

			<!-- 指定人可见：用户选择弹窗 -->
			<user-picker-popup
				:visible="designatedPickerVisible"
				title="选择指定可见用户"
				include-mode="formal"
				:selected-uids="permForm.designated_uids"
				@update:visible="(v) => designatedPickerVisible = v"
				@confirm="onConfirmDesignatedUsers"
			/>

			
		</view>
	</view>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { httpRequest, getCurrentUid } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import { getUserinfo } from '@/utils/userCache'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import { requestGetMyOrganizationList } from '@/pages/discover/organization/adapters/organizationApi'

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(true)
const avatar = ref({})
const targetUserInfo = ref({})
const activeTab = ref('voice')
let avatarId = ''

// 编辑分身名称
const editingName = ref(false)
const editNameValue = ref('')

function startEditName() {
	editNameValue.value = avatar.value.avatar_name || ''
	editingName.value = true
}

async function saveAvatarName() {
	const name = String(editNameValue.value || '').trim()
	if (!name) {
		editingName.value = false
		return
	}
	if (name === avatar.value.avatar_name) {
		editingName.value = false
		return
	}
	try {
		const resp = await httpRequest('/ai_avatar/update_permission', {
			avatar_id: avatarId,
			avatar_name: name,
		}, { showErrorToast: false, method: 'PUT' })
		if (resp.code === 200) {
			avatar.value.avatar_name = name
			uni.showToast({ title: '名称已更新', icon: 'success' })
		} else {
			uni.showToast({ title: resp.message || '修改失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	}
	editingName.value = false
}

const sampleText = '生活中有很多美好的瞬间值得记录，比如春天的花开、夏天的蝉鸣、秋天的落叶和冬天的雪。这些点点滴滴汇聚成了我们独一无二的人生故事，让我们一起把这份记忆延续下去吧。'

const questions = [
	// ====== 模块一：语言DNA —— 让AI能直接模仿的说话素材 ======
	{ key: 'q1', title: '你说话最常蹦出来的词或口头禅是什么？', placeholder: '比如：说实话、然后呢、那个啥、其实吧...' },
	{ key: 'q2', title: '你常用哪些语气词结尾？', placeholder: '比如：呀、呢、吧、哈、嘛、咯、呗...' },
	{ key: 'q3', title: '你说话时句子和句子之间怎么连接？', options: [
		{ value: 'connector', label: '喜欢用"然后""而且"一串讲下去' },
		{ value: 'pause', label: '说完一句会停一下，再讲下一句' },
		{ value: 'jump', label: '跳来跳去，想到什么补什么' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q4', title: '你发微信消息的习惯更接近？', options: [
		{ value: 'one_shot', label: '一口气打完，一条发出' },
		{ value: 'split', label: '分好几条发，像在实时说话' },
		{ value: 'sticker', label: '经常用表情包或表情来补语气' },
		{ value: 'unsure', label: '不确定' },
	]},
	// ====== 模块二：对聊方式 —— 对话中的行为模式 ======
	{ key: 'q5', title: '和别人聊天时，你通常？', options: [
		{ value: 'ask', label: '更喜欢问对方问题' },
		{ value: 'tell', label: '更喜欢讲自己的事' },
		{ value: 'switch', label: '看情况，来回切换' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q6', title: '别人跟你意见不同的时候，你一般？', options: [
		{ value: 'debate', label: '会展开讲讲自己的道理' },
		{ value: 'deflect', label: '笑着说"行吧你赢了"换话题' },
		{ value: 'nod', label: '表面点头，心里保留意见' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q7', title: '你给别人讲一件事的时候通常？', options: [
		{ value: 'conclusion_first', label: '先说结论，再解释经过' },
		{ value: 'chronological', label: '从头到尾按时间讲' },
		{ value: 'scattered', label: '跳来跳去，讲到哪补到哪' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q8', title: '有人当面夸你，你的反应是？', options: [
		{ value: 'accept', label: '大方说谢谢，欣然接受' },
		{ value: 'shy', label: '不好意思，赶紧转移话题' },
		{ value: 'joke', label: '开个玩笑化解，比如"那可不"' },
		{ value: 'unsure', label: '不确定' },
	]},
	// ====== 模块三：社交本能 —— 和人相处时的默认反应 ======
	{ key: 'q9', title: '一场热闹的聚会结束后，你通常感觉？', options: [
		{ value: 'energized', label: '精神更好了，还能再聊一会' },
		{ value: 'tired_ok', label: '开心，但确实需要一个人静静' },
		{ value: 'drained', label: '累得不行，回去要缓很久' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q10', title: '和不熟的人两个人待在一起，你会？', options: [
		{ value: 'lead', label: '主动找话题打破安静' },
		{ value: 'wait', label: '等对方先开口' },
		{ value: 'ok_silence', label: '不说话各自待着也没关系' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q11', title: '半夜朋友发消息说"我搞砸了，好崩溃"，你第一反应？', options: [
		{ value: 'call', label: '马上打电话或语音过去' },
		{ value: 'long_msg', label: '发一大段话安慰和鼓励ta' },
		{ value: 'listen', label: '回"怎么了"，听ta慢慢说' },
		{ value: 'share', label: '说自己也经历过类似的，表示理解' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q12', title: '遇到烦心事的时候，你一般？', options: [
		{ value: 'vent', label: '找人说一说，倒出来就好了' },
		{ value: 'self', label: '自己消化，不太跟人说' },
		{ value: 'distract', label: '忙点别的事转移注意力' },
		{ value: 'unsure', label: '不确定' },
	]},
	// ====== 模块四：思维底色 —— 处理事情的大脑默认程序 ======
	{ key: 'q13', title: '做一个重要决定时，你最依赖？', options: [
		{ value: 'logic', label: '理性分析利弊，列出来对比' },
		{ value: 'gut', label: '跟着直觉和感觉走' },
		{ value: 'ask', label: '问问信任的人的意见' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q14', title: '遇到一个从来没做过的事，你的第一反应是？', options: [
		{ value: 'research', label: '先查资料、搞清楚再动手' },
		{ value: 'try', label: '先上手试试，边做边学' },
		{ value: 'draft', label: '先随便做个版本，再慢慢改' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q15', title: '出去旅行，你怎么规划？', options: [
		{ value: 'detailed', label: '提前做好详细攻略，按行程走' },
		{ value: 'loose', label: '定个大方向和住宿，其他随意' },
		{ value: 'no_plan', label: '完全不规划，到了再说' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q16', title: '看一件事情的时候，你更容易注意到？', options: [
		{ value: 'details', label: '具体的细微之处' },
		{ value: 'big_picture', label: '整体的感觉和走向' },
		{ value: 'both', label: '两者都会注意到' },
		{ value: 'unsure', label: '不确定' },
	]},
	// ====== 模块五：情绪指纹 —— 情绪怎么流露出来 ======
	{ key: 'q17', title: '你生气的时候一般？', options: [
		{ value: 'express', label: '会直接说出来，让对方知道' },
		{ value: 'silent', label: '沉默不说话，脸上写着不爽' },
		{ value: 'walk_away', label: '走开自己冷静一会儿' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q18', title: '熟人眼中你的幽默感更接近？', options: [
		{ value: 'funny', label: '挺好笑，说话经常把大家逗乐' },
		{ value: 'occasional', label: '偶尔冒一句，属于冷幽默型' },
		{ value: 'serious', label: '比较正经，不怎么开玩笑' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q19', title: '什么事情最容易点燃你的情绪？', placeholder: '不管是让你特开心、特生气还是特感动的事，一两句就好' },
	{ key: 'q20', title: '你开心的时候一般？', options: [
		{ value: 'share', label: '会主动跟身边的人分享' },
		{ value: 'quiet', label: '自己偷着乐，不太张扬' },
		{ value: 'same', label: '跟平时差不多，不太表现' },
		{ value: 'unsure', label: '不确定' },
	]},
	// ====== 模块六：价值罗盘 —— 决定你是什么样的人 ======
	{ key: 'q21', title: '做一件事，你最在意的是？', options: [
		{ value: 'result', label: '把事做成、看到成果' },
		{ value: 'process', label: '过程中的体验和乐趣' },
		{ value: 'people', label: '跟谁一起做、关系怎么样' },
		{ value: 'unsure', label: '不确定' },
	]},
	{ key: 'q22', title: '你最受不了别人怎样？', placeholder: '比如：说话不算话、不尊重人、整天负能量...一两句就行' },
	{ key: 'q23', title: '你希望这个AI分身怎么说话？', placeholder: '比如：像我一样直接点、温和一点、多带点幽默、少说废话...直接告诉它' },
	{ key: 'q24', title: '用你最自然的语气，随便说点什么', placeholder: '就当跟朋友闲聊，随便写两句你最真实的样子。这是AI模仿你最重要的素材' },
]

const answers = reactive({})
questions.forEach(q => { answers[q.key] = '' })

// 问卷答题逻辑
const currentQuestionIdx = ref(0)
const regenerating = ref(false)

const currentQuestion = computed(() => questions[currentQuestionIdx.value] || {})
const isCurrentAnswered = computed(() => String(answers[currentQuestion.value.key] || '').trim() !== '')

function selectQuizAnswer(value) {
	answers[currentQuestion.value.key] = value
}

function onQuizInputBlur() {
	// 输入框失焦时不自动跳转，等用户点"下一题"
}

function nextQuestion() {
	if (currentQuestionIdx.value < questions.length - 1) {
		currentQuestionIdx.value++
	}
}

function prevQuestion() {
	if (currentQuestionIdx.value > 0) {
		currentQuestionIdx.value--
	}
}

function startRegenerate() {
	uni.showModal({
		title: '重新生成性格',
		content: '重新生成将删除当前的分身性格描述，需要重新回答问卷，确定要重新生成吗？',
		confirmText: '确定',
		cancelText: '取消',
		success: (res) => {
			if (!res.confirm) return
			// 清除旧性格数据
			avatar.value.skill_text = ''
			skillEditValue.value = ''
			avatar.value.status = 'creating'
			// 重置问卷
			questions.forEach(q => { answers[q.key] = '' })
			currentQuestionIdx.value = 0
			regenerating.value = true
		}
	})
}

const allQuestionsAnswered = computed(() => questions.every(q => String(answers[q.key] || '').trim()))

const voiceDone = computed(() => avatar.value?.voice_status === 'success')
const skillDone = computed(() => !!avatar.value?.skill_text)
const permDone = computed(() => !!avatar.value?.permission?.visibility)
const readyToSave = computed(() => voiceDone.value && skillDone.value)

function statusText(s) { return { active: '已激活', creating: '创建中', disabled: '已禁用' }[s] || s }
function voiceStatusText(s) { return { pending: '声音复刻中', success: '声音就绪', failed: '声音复刻失败' }[s] || '未复刻' }
function targetTypeText(t) { return { self: '本人', virtual: '虚拟用户', managed: '被管理用户' }[t] || t }

async function loadDetail() {
	loading.value = true
	try {
		const resp = await httpRequest('/ai_avatar/detail', { avatar_id: avatarId }, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data) {
			avatar.value = normalizeAvatar(resp.data)
			syncPermForm()
			skillEditValue.value = avatar.value.skill_text || ''
			regenerating.value = false
			currentQuestionIdx.value = 0
			const targetUid = avatar.value.target_uid
			if (targetUid) {
				const info = await getUserinfo(targetUid)
				if (info && info.uid) targetUserInfo.value = info
			}
		} else {
			uni.showToast({ title: resp.message || '加载失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		loading.value = false
	}
}

function normalizeAvatar(d) {
	return {
		avatar_id: String(d.avatar_id || d._id || '').trim(),
		avatar_name: String(d.avatar_name || '').trim(),
		avatar_icon: String(d.avatar_icon || '').trim(),
		target_type: String(d.target_type || 'self').trim(),
		target_uid: String(d.target_uid || '').trim(),
		status: String(d.status || 'creating').trim(),
		voice_status: String(d.voice_status || '').trim(),
		voice_id: String(d.voice_id || '').trim(),
		voice_error: String(d.voice_error || '').trim(),
		voice_sample_oss: String(d.voice_sample_oss || '').trim(),
		skill_text: String(d.skill_text || '').trim(),
		career_scope: String(d.career_scope || 'full').trim(),
		shared_id: String(d.shared_id || '').trim(),
		permission: d.permission || { visibility: '' },
		greeting: String(d.greeting || '').trim(),
	}
}

// 刷新声音状态
async function refreshVoice() {
	try {
		const resp = await httpRequest('/ai_avatar/voice_status', { avatar_id: avatarId }, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data) {
			avatar.value.voice_status = resp.data.voice_status || 'pending'
			avatar.value.voice_error = resp.data.voice_error || ''
			avatar.value.voice_id = resp.data.voice_id || avatar.value.voice_id
			// 声音复刻成功 + 性格已完成 → 自动激活
			if (avatar.value.voice_status === 'success' && avatar.value.skill_text) {
				avatar.value.status = 'active'
			}
			uni.showToast({ title: voiceStatusText(avatar.value.voice_status), icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '查询失败', icon: 'none' })
	}
}

// 试听样本
let sampleAudioCtx = null
function playSample() {
	const url = avatar.value.voice_sample_oss
	if (!url) { uni.showToast({ title: '无录音样本', icon: 'none' }); return }
	if (sampleAudioCtx) { try { sampleAudioCtx.destroy() } catch (_) {} }
	sampleAudioCtx = uni.createInnerAudioContext()
	sampleAudioCtx.onError(() => uni.showToast({ title: '播放失败', icon: 'none' }))
	sampleAudioCtx.onCanplay(() => { try { sampleAudioCtx.play() } catch (_) {} })
	sampleAudioCtx.src = url
}

// 录音
const reclone = reactive({
	recording: false, uploading: false, hasRecorded: false, playing: false,
	duration: 0, startTs: 0, timer: null,
	recorderManager: null, localPath: '', audioCtx: null,
	audioFile: null, audioFileName: '',
})

function initRecloneRecorder() {
	if (reclone.recorderManager) return
	reclone.recorderManager = wx.getRecorderManager()
	reclone.recorderManager.onStart(() => {
		reclone.recording = true
		reclone.startTs = Date.now()
		reclone.timer = setInterval(() => {
			reclone.duration = Math.min(30, Math.floor((Date.now() - reclone.startTs) / 1000))
			if (reclone.duration >= 30) stopReclone()
		}, 1000)
	})
	reclone.recorderManager.onStop((res) => {
		reclone.recording = false
		if (reclone.timer) { clearInterval(reclone.timer); reclone.timer = null }
		if (res && res.duration) reclone.duration = Math.max(1, Math.round(res.duration / 1000))
		if (res && res.tempFilePath) {
			if (reclone.duration < 5) {
				uni.showToast({ title: '录音不足5秒，请重新录制', icon: 'none' })
				reclone.localPath = ''; reclone.duration = 0; return
			}
			reclone.localPath = res.tempFilePath
			reclone.hasRecorded = true
		}
	})
	reclone.recorderManager.onError(() => {
		reclone.recording = false
		if (reclone.timer) { clearInterval(reclone.timer); reclone.timer = null }
		uni.showToast({ title: '录音失败', icon: 'none' })
	})
}

function startReclone() {
	if (reclone.uploading) return
	reclone.hasRecorded = false; reclone.localPath = ''; reclone.duration = 0
	initRecloneRecorder()
	try {
		reclone.recorderManager.start({ duration: 30000, sampleRate: 16000, numberOfChannels: 1, format: 'mp3' })
	} catch (e) {
		uni.showToast({ title: '无法启动录音', icon: 'none' })
	}
}

function stopReclone() {
	if (!reclone.recording) return
	try { reclone.recorderManager.stop() } catch (_) {}
}

function chooseAudioFile() {
	if (reclone.uploading) return
	// #ifdef MP-WEIXIN
	wx.chooseMedia({
		count: 1,
		mediaType: ['mix'],
		sourceType: ['album', 'camera'],
		maxDuration: 30,
		camera: 'back',
		success(res) {
			const tempFile = (res.tempFiles && res.tempFiles[0]) || {}
			const tempFilePath = tempFile.tempFilePath || ''
			const fileName = `audio_${Date.now()}.${(tempFilePath.split('.').pop() || 'mp3').toLowerCase()}`
			if (!tempFilePath) {
				uni.showToast({ title: '选择文件失败', icon: 'none' })
				return
			}
			reclone.audioFile = tempFilePath
			reclone.audioFileName = fileName
			reclone.hasRecorded = false
			reclone.localPath = ''
			reclone.duration = 0
		},
		fail(err) {
			if (err && err.errMsg && err.errMsg.includes('cancel')) {
				return
			}
			uni.showToast({ title: '选择文件失败', icon: 'none' })
		}
	})
	// #endif
	// #ifndef MP-WEIXIN
	uni.chooseFile({
		count: 1,
		type: 'all',
		success(res) {
			const tempFile = (res.tempFiles && res.tempFiles[0]) || {}
			const filePath = tempFile.path || tempFile.tempFilePath || ''
			const fileName = tempFile.name || `audio_${Date.now()}.mp3`
			if (!filePath) {
				uni.showToast({ title: '选择文件失败', icon: 'none' })
				return
			}
			reclone.audioFile = filePath
			reclone.audioFileName = fileName
			reclone.hasRecorded = false
			reclone.localPath = ''
			reclone.duration = 0
		},
		fail(err) {
			if (err && err.errMsg && err.errMsg.includes('cancel')) {
				return
			}
			uni.showToast({ title: '选择文件失败', icon: 'none' })
		}
	})
	// #endif
}

function playRecordedLocal() {
	const audioPath = reclone.audioFile || reclone.localPath
	if (!audioPath) { uni.showToast({ title: '无音频文件', icon: 'none' }); return }

	// 如果正在播放，则暂停
	if (reclone.playing && reclone.audioCtx) {
		try { reclone.audioCtx.pause() } catch (_) {}
		reclone.playing = false
		return
	}

	// 如果已暂停，则继续播放
	if (reclone.audioCtx && !reclone.playing) {
		reclone.playing = true
		try { reclone.audioCtx.play() } catch (_) { reclone.playing = false }
		return
	}

	// 首次播放：创建新的音频上下文
	reclone.playing = true
	if (reclone.audioCtx) { try { reclone.audioCtx.destroy() } catch (_) {}; reclone.audioCtx = null }
	const ctx = uni.createInnerAudioContext()
	ctx.onError(() => { reclone.playing = false; uni.showToast({ title: '播放失败', icon: 'none' }) })
	ctx.onEnded(() => { reclone.playing = false })
	ctx.onStop(() => { reclone.playing = false })
	ctx.onPlay(() => { reclone.playing = true })
	ctx.src = audioPath
	reclone.audioCtx = ctx
	ctx.play()
}

function resetReclone() {
	if (reclone.audioCtx) { try { reclone.audioCtx.destroy() } catch (_) {}; reclone.audioCtx = null }
	reclone.localPath = ''; reclone.duration = 0; reclone.hasRecorded = false; reclone.playing = false
	reclone.audioFile = null; reclone.audioFileName = ''
}

// 复刻完成后重新录制：提示确认后清除旧数据再进入录音流程
function resetVoiceForReclone() {
	uni.showModal({
		title: '重新录制',
		content: '重新录制将删除之前的声音复刻模型和已上传的语音文件，确定要重新录制吗？',
		confirmText: '确定',
		cancelText: '取消',
		success: async (res) => {
			if (!res.confirm) return
			uni.showLoading({ title: '清理旧数据...' })
			try {
				await httpRequest('/ai_avatar/reset_voice', {
					avatar_id: avatarId,
				}, { showErrorToast: false })
			} catch (e) {
				// 清理失败不阻断
			}
			uni.hideLoading()
			if (reclone.audioCtx) { try { reclone.audioCtx.destroy() } catch (_) {}; reclone.audioCtx = null }
			avatar.value.voice_status = ''
			avatar.value.voice_error = ''
			avatar.value.voice_id = ''
			avatar.value.voice_sample_oss = ''
			avatar.value.status = 'creating'
			reclone.hasRecorded = false
			reclone.localPath = ''
			reclone.duration = 0
			reclone.playing = false
			reclone.audioFile = null; reclone.audioFileName = ''
		}
	})
}

async function confirmUploadVoice() {
	const uploadPath = reclone.audioFile || reclone.localPath
	if (!uploadPath) return
	const isAudioFile = !!reclone.audioFile
	if (!isAudioFile && !reclone.hasRecorded) return
	reclone.uploading = true
	try {
		const targetUid = String(avatar.value.target_uid || '').trim()
		if (!targetUid) { uni.showToast({ title: '缺少分身归属信息', icon: 'none' }); return }
		const uploadResult = await uploadFilesWithOss({
			files: [{ path: uploadPath, name: reclone.audioFileName || 'voice.mp3', type: 'audio/mpeg' }],
			biz_type: 'ai_avatar_voice',
			of_uid: targetUid,
			custom_object_key_builder: () => {
				const now = new Date()
				const pad = (n) => String(n).padStart(2, '0')
				const ts = `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}`
				const rand = Math.random().toString(36).substring(2, 8)
				return `${getCurrentUid()}/${targetUid}/aiAvatar/${ts}${rand}.mp3`
			},
		})
		if (!uploadResult.success || !uploadResult.data.length) { uni.showToast({ title: '上传失败', icon: 'none' }); return }
		const ossUrl = uploadResult.data[0].url || ''
		const isReclone = avatar.value.voice_status === 'success'
		const apiPath = isReclone ? '/ai_avatar/reclone_voice' : '/ai_avatar/clone_voice'
		const resp = await httpRequest(apiPath, { avatar_id: avatarId, oss_url: ossUrl }, { showErrorToast: false })
		if (resp.code === 200) {
			avatar.value.voice_status = 'pending'
			avatar.value.voice_error = ''
			avatar.value.voice_sample_oss = ossUrl
			reclone.hasRecorded = false; reclone.localPath = ''
			uni.showToast({ title: '已提交复刻，请稍后刷新', icon: 'none' })
		} else {
			uni.showToast({ title: resp.message || '提交失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		reclone.uploading = false
	}
}

// Skill 生成 + 编辑
const skillEditValue = ref('')
const savingSkill = ref(false)
const generatingSkill = ref(false)

async function generateSkill() {
	if (generatingSkill.value) return
	generatingSkill.value = true
	try {
		const resp = await httpRequest('/ai_avatar/save_skill', {
			avatar_id: avatarId,
			answers: { ...answers },
		}, { showErrorToast: false })
		if (resp.code === 200 && resp.data) {
			const skillText = String(resp.data.skill_text || '').trim()
			avatar.value.skill_text = skillText
			skillEditValue.value = skillText
			regenerating.value = false
			// 性格生成成功 + 声音已完成 → 自动激活
			if (avatar.value.voice_status === 'success') {
				avatar.value.status = 'active'
			}
			uni.showToast({ title: '性格生成成功', icon: 'success' })
		} else {
			uni.showToast({ title: resp.message || '生成失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		generatingSkill.value = false
	}
}

async function saveSkill() {
	if (savingSkill.value) return
	savingSkill.value = true
	try {
		const resp = await httpRequest('/ai_avatar/update_skill', {
			avatar_id: avatarId,
			skill_text: skillEditValue.value,
		}, { showErrorToast: false, method: 'PUT' })
		if (resp.code === 200) {
			avatar.value.skill_text = skillEditValue.value
			uni.showToast({ title: '已保存', icon: 'success' })
		} else {
			uni.showToast({ title: resp.message || '保存失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		savingSkill.value = false
	}
}

// 权限
const permForm = reactive({
	visibility: '',
	career_scope: 'full',
	shared_id: '',
	shared_title: '',
	greeting: '',
	// 指定人可见
	designated_uids: [],
	// 入口可见位置
	entries_career: true,
	entries_family: true,
	entries_org: false,
	entries_org_scope: 'all', // 'all' | 'selected'
	entries_org_ids: [], // string[]
})
const savingPerm = ref(false)

// 指定人选择弹窗
const designatedPickerVisible = ref(false)

// 组织列表（入口可见·组织·指定组织）
const entryOrgLoading = ref(false)
const entryOrgList = ref([])
let entryOrgLoaded = false

// 指定人回显信息
const designatedUserMap = ref({})
const designatedDisplayList = computed(() => {
	const list = []
	for (const uid of permForm.designated_uids) {
		const info = designatedUserMap.value[uid] || {}
		list.push({
			uid,
			nickname: info.nickname || info.username || '',
			avatar: info.avatar_display_url || info.avatar || '',
		})
	}
	return list
})

async function fetchDesignatedInfoIfNeed(uids) {
	const need = [...new Set(uids)].filter(uid => uid && !designatedUserMap.value[uid])
	if (!need.length) return
	await Promise.all(need.map(async (uid) => {
		const info = await getUserinfo(uid)
		if (info && info.uid) designatedUserMap.value[info.uid] = info
	}))
}

function onClickDesignatedVisibility() {
	permForm.visibility = 'designated'
	openDesignatedUserPicker()
}

function openDesignatedUserPicker() {
	designatedPickerVisible.value = true
}

function onConfirmDesignatedUsers(uidList) {
	const list = Array.isArray(uidList) ? uidList : []
	const clean = list.map(u => String(u || '').trim()).filter(u => u && u.startsWith('1'))
	if (!clean.length) {
		uni.showToast({ title: '请至少选择一位用户', icon: 'none' })
		return
	}
	permForm.designated_uids = clean
	fetchDesignatedInfoIfNeed(clean)
	designatedPickerVisible.value = false
}

function onToggleEntryOrg(e) {
	const checked = !!e.detail.value
	permForm.entries_org = checked
	if (checked) {
		// 默认 all；若用户之前设置的 selected 保留
		// 第一次加载组织列表
		if (!entryOrgLoaded) {
			permForm.entries_org_scope = 'all'
			permForm.entries_org_ids = []
		}
	}
}

async function onClickSelectedOrgScope() {
	permForm.entries_org_scope = 'selected'
	if (!entryOrgLoaded) await loadMyOrgList()
}

async function loadMyOrgList() {
	entryOrgLoading.value = true
	entryOrgList.value = []
	try {
		const resp = await requestGetMyOrganizationList()
		if (resp && resp.code === 200 && resp.data && Array.isArray(resp.data.list)) {
			entryOrgList.value = resp.data.list.map(item => ({
				org_id: String(item.org_id || '').trim(),
				org_name: String(item.org_name || item.name || '未命名组织').trim(),
				role_title: String(item.role_title || '').trim(),
			}))
		}
	} catch (e) {
		entryOrgList.value = []
	} finally {
		entryOrgLoading.value = false
		entryOrgLoaded = true
	}
}

function toggleOrgId(orgId) {
	const id = String(orgId || '').trim()
	if (!id) return
	const idx = permForm.entries_org_ids.indexOf(id)
	if (idx >= 0) permForm.entries_org_ids.splice(idx, 1)
	else permForm.entries_org_ids.push(id)
}

// 分享生涯选择弹窗
const sharePickerVisible = ref(false)
const shareList = ref([])
const shareListLoading = ref(false)
const tempShareId = ref('')
const tempShareTitle = ref('')

function syncPermForm() {
	const perm = avatar.value.permission || {}
	permForm.visibility = perm.visibility || ''
	permForm.career_scope = avatar.value.career_scope || 'full'
	permForm.shared_id = avatar.value.shared_id || ''
	permForm.shared_title = ''
	permForm.greeting = avatar.value.greeting || ''

	// designated_uids
	const des = Array.isArray(perm.designated_uids) ? perm.designated_uids.map(u => String(u || '').trim()).filter(Boolean) : []
	permForm.designated_uids = des
	fetchDesignatedInfoIfNeed(des)

	// entries：fallback 默认值
	const entries = perm.entries && typeof perm.entries === 'object' ? perm.entries : {}
	permForm.entries_career = Object.prototype.hasOwnProperty.call(entries, 'career') ? !!entries.career : true
	permForm.entries_family = Object.prototype.hasOwnProperty.call(entries, 'family_tree') ? !!entries.family_tree : true
	const orgTreeDefined = Object.prototype.hasOwnProperty.call(entries, 'org_tree')
	permForm.entries_org = orgTreeDefined ? !!entries.org_tree : false
	permForm.entries_org_scope = entries.org_scope === 'selected' ? 'selected' : 'all'
	permForm.entries_org_ids = Array.isArray(entries.org_ids) ? entries.org_ids.map(x => String(x || '').trim()).filter(Boolean) : []
}

async function openSharePicker() {
	permForm.career_scope = 'shared'
	sharePickerVisible.value = true
	tempShareId.value = permForm.shared_id || ''
	tempShareTitle.value = permForm.shared_title || ''
	await loadShareList()
}

async function loadShareList() {
	shareListLoading.value = true
	shareList.value = []
	try {
		const targetUid = String(avatar.value.target_uid || '').trim()
		if (!targetUid) return
		const resp = await httpRequest('/get_share_list', { target_uid: targetUid }, { method: 'POST', needToken: true, showErrorToast: false })
		if (resp?.code === 200) {
			shareList.value = resp?.data?.share_list || []
		}
	} catch (e) {
		// 静默失败
	} finally {
		shareListLoading.value = false
	}
}

function selectShare(item) {
	tempShareId.value = String(item.share_id || '').trim()
	tempShareTitle.value = String(item.title || '').trim() || tempShareId.value
}

function confirmSharePicker() {
	if (!tempShareId.value) {
		uni.showToast({ title: '请选择一个分享生涯', icon: 'none' })
		return
	}
	permForm.shared_id = tempShareId.value
	permForm.shared_title = tempShareTitle.value
	sharePickerVisible.value = false
}

function closeSharePicker() {
	sharePickerVisible.value = false
	if (!permForm.shared_id) {
		permForm.career_scope = 'full'
	}
}

async function savePerm() {
	if (savingPerm.value) return
	if (!readyToSave.value) { uni.showToast({ title: '请先完成声音复刻和性格生成', icon: 'none' }); return }
	if (!permForm.visibility) {
		uni.showToast({ title: '请选择可见范围', icon: 'none' }); return
	}
	if (permForm.visibility === 'designated' && !permForm.designated_uids.length) {
		uni.showToast({ title: '请选择至少一位指定用户', icon: 'none' }); return
	}
	if (permForm.career_scope === 'shared' && !permForm.shared_id.trim()) {
		uni.showToast({ title: '请选择分享生涯', icon: 'none' }); return
	}
	if (permForm.entries_org && permForm.entries_org_scope === 'selected' && !permForm.entries_org_ids.length) {
		uni.showToast({ title: '请至少选择一个组织', icon: 'none' }); return
	}
	// 至少一个入口开启
	if (!permForm.entries_career && !permForm.entries_family && !permForm.entries_org) {
		uni.showToast({ title: '至少开启一个可见入口', icon: 'none' }); return
	}
	savingPerm.value = true
	try {
		const permission = { visibility: permForm.visibility }
		if (permForm.visibility === 'designated') permission.designated_uids = permForm.designated_uids
		const resp = await httpRequest('/ai_avatar/update_permission', {
			avatar_id: avatarId,
			career_scope: permForm.career_scope,
			shared_id: permForm.career_scope === 'shared' ? permForm.shared_id.trim() : '',
			permission,
			designated_uids: permForm.visibility === 'designated' ? permForm.designated_uids : [],
			entries_career: !!permForm.entries_career,
			entries_family: !!permForm.entries_family,
			entries_org: !!permForm.entries_org,
			entries_org_scope: permForm.entries_org ? permForm.entries_org_scope : 'all',
			entries_org_ids: permForm.entries_org ? permForm.entries_org_ids : [],
			greeting: permForm.greeting,
			status: 'active',
		}, { showErrorToast: false, method: 'PUT' })
		if (resp.code === 200) {
			avatar.value.career_scope = permForm.career_scope
			avatar.value.shared_id = permForm.career_scope === 'shared' ? permForm.shared_id.trim() : ''
			const nextPerm = { visibility: permForm.visibility }
			if (permForm.visibility === 'designated') nextPerm.designated_uids = permForm.designated_uids
			nextPerm.entries = {
				career: !!permForm.entries_career,
				family_tree: !!permForm.entries_family,
				org_tree: !!permForm.entries_org,
				org_scope: permForm.entries_org ? permForm.entries_org_scope : 'all',
				org_ids: permForm.entries_org ? [...permForm.entries_org_ids] : [],
			}
			avatar.value.permission = nextPerm
			avatar.value.greeting = permForm.greeting
			avatar.value.status = 'active'
			uni.showToast({ title: 'AI 形象已保存并激活', icon: 'success' })
		} else {
			uni.showToast({ title: resp.message || '保存失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		savingPerm.value = false
	}
}

// 删除
const deleting = ref(false)
function confirmDelete() {
	uni.showModal({
		title: '删除分身',
		content: `确定要删除分身「${avatar.value.avatar_name || '未命名'}」吗？删除后不可恢复`,
		confirmText: '删除',
		confirmColor: '#ff4d4f',
		cancelText: '取消',
		success: (res) => { if (res.confirm) doDelete() },
	})
}
async function doDelete() {
	if (deleting.value) return
	deleting.value = true
	try {
		const resp = await httpRequest('/ai_avatar/delete', { avatar_id: avatarId }, { showErrorToast: false, method: 'DELETE' })
		if (resp.code === 200) {
			uni.showToast({ title: '已删除', icon: 'success' })
			setTimeout(() => uni.navigateBack(), 800)
		} else {
			uni.showToast({ title: resp.message || '删除失败', icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '网络错误', icon: 'none' })
	} finally {
		deleting.value = false
	}
}

onLoad((options) => {
	avatarId = String(options?.avatar_id || '').trim()
	if (!avatarId) {
		uni.showToast({ title: '缺少分身ID', icon: 'none' })
		setTimeout(() => uni.navigateBack(), 800)
		return
	}
	loadDetail()
})

onUnload(() => {
	if (reclone.timer) clearInterval(reclone.timer)
	if (sampleAudioCtx) { try { sampleAudioCtx.destroy() } catch (_) {} }
})
</script>

<style scoped>
.avatar-detail-page {
	background:
		radial-gradient(circle at top left, rgba(240, 212, 185, 0.35) 0, rgba(240, 212, 185, 0) 34%),
		linear-gradient(180deg, #fffaf4 0%, #f7efe7 100%);
	padding-bottom: calc(env(safe-area-inset-bottom) + 40rpx);
}

.detail-loading, .detail-empty {
	padding: 120rpx 20rpx;
	text-align: center;
	font-size: 26rpx;
	color: #a07f57;
}

.detail-content {
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

/* ===== Hero ===== */
.hero-shell {
	position: relative;
	margin-bottom: 4rpx;
}
.hero-glow {
	position: absolute;
	z-index: 0;
	width: 220rpx;
	height: 220rpx;
	border-radius: 50%;
	filter: blur(28rpx);
	opacity: 0.35;
}
.hero-glow-left {
	top: 20rpx;
	left: 10rpx;
	background: rgba(205, 143, 74, 0.35);
}
.hero-glow-right {
	right: 20rpx;
	top: 70rpx;
	background: rgba(138, 75, 42, 0.22);
}
.hero-panel {
	position: relative;
	z-index: 1;
	padding: 30rpx;
	background: linear-gradient(135deg, rgba(255, 248, 235, 0.96) 0%, rgba(255, 252, 247, 0.92) 100%);
}
.hero-top {
	display: flex;
	align-items: center;
	gap: 24rpx;
}
.hero-avatar {
	width: 132rpx;
	height: 132rpx;
	border-radius: 50%;
	border: 6rpx solid rgba(138, 75, 42, 0.1);
	box-shadow: 0 12rpx 28rpx rgba(95, 46, 24, 0.12);
	flex-shrink: 0;
}
.hero-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	min-width: 0;
}
.hero-kicker {
	font-size: 20rpx;
	letter-spacing: 6rpx;
	color: #a07f57;
}
.hero-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}
.hero-name {
	font-size: 38rpx;
	font-weight: 700;
	color: #5f2e18;
	line-height: 1.2;
}
.hero-name-input {
	flex: 1;
	height: 64rpx;
	padding: 0 16rpx;
	border: 2rpx solid #8a4b2a;
	border-radius: 12rpx;
	font-size: 32rpx;
	font-weight: 700;
	color: #5f2e18;
	background: rgba(255, 250, 242, 0.8);
	box-sizing: border-box;
}
.hero-edit-btn {
	width: 48rpx;
	height: 48rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}
.hero-edit-btn.confirm {
	background: #52c41a;
}
.hero-edit-icon {
	font-size: 26rpx;
	color: #8a4b2a;
	font-weight: 700;
}
.hero-edit-btn.confirm .hero-edit-icon {
	color: #fff;
}
.hero-meta-row {
	display: flex;
	align-items: center;
	gap: 12rpx;
	flex-wrap: wrap;
}
.hero-tag {
	font-size: 20rpx;
	padding: 4rpx 14rpx;
	border-radius: 10rpx;
}
.tag-active { background: rgba(82, 196, 26, 0.12); color: #52c41a; }
.tag-creating { background: rgba(217, 164, 65, 0.15); color: #d9a441; }
.tag-disabled { background: rgba(0, 0, 0, 0.06); color: #999; }
.hero-target {
	font-size: 24rpx;
	color: #7d6a58;
}

/* ===== Progress Steps ===== */
.progress-panel {
	display: flex;
	align-items: center;
	padding: 28rpx 24rpx;
}
.progress-step {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
	flex-shrink: 0;
}
.progress-step-dot {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: rgba(138, 75, 42, 0.08);
	border: 2rpx solid rgba(138, 75, 42, 0.15);
	display: flex;
	align-items: center;
	justify-content: center;
	transition: all 0.3s;
}
.progress-step.active .progress-step-dot {
	background: linear-gradient(135deg, #8a4b2a, #a86432);
	border-color: #8a4b2a;
	box-shadow: 0 6rpx 16rpx rgba(138, 75, 42, 0.3);
}
.progress-step.done .progress-step-dot {
	background: linear-gradient(135deg, #6b8e23, #78a237);
	border-color: #6b8e23;
}
.step-num {
	font-size: 26rpx;
	font-weight: 700;
	color: #a07f57;
}
.progress-step.active .step-num { color: #fff; }
.step-check {
	font-size: 28rpx;
	color: #fff;
	font-weight: 700;
}
.progress-step-label {
	font-size: 22rpx;
	color: #a07f57;
	font-weight: 500;
}
.progress-step.active .progress-step-label { color: #5f2e18; font-weight: 600; }
.progress-step.done .progress-step-label { color: #6b8e23; }
.progress-line {
	flex: 1;
	height: 4rpx;
	background: rgba(138, 75, 42, 0.12);
	margin: 0 -8rpx;
	margin-bottom: 24rpx;
	border-radius: 2rpx;
	transition: background 0.3s;
}
.progress-line.filled {
	background: linear-gradient(90deg, #6b8e23, #78a237);
}

/* ===== Tab Content ===== */
.tab-content {
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

/* ===== Step Card ===== */
.step-card {
	padding: 28rpx 30rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}
.step-card-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.step-kicker {
	font-size: 22rpx;
	letter-spacing: 4rpx;
	color: #a07f57;
	font-weight: 600;
}
.step-hint {
	font-size: 24rpx;
	color: #7d6a58;
	line-height: 1.6;
}
.step-hint-small {
	font-size: 22rpx;
	color: #a07f57;
	line-height: 1.5;
}

/* ===== Sample Text ===== */
.sample-text-box {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.04) 0%, rgba(217, 164, 65, 0.06) 100%);
	border-radius: 16rpx;
	padding: 24rpx 28rpx;
	border-left: 6rpx solid #8a4b2a;
}
.sample-text-content {
	font-size: 28rpx;
	color: #5f2e18;
	line-height: 1.9;
}

/* ===== Voice Status ===== */
.voice-status-refresh {
	padding: 8rpx 20rpx;
	border-radius: 24rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
}
.voice-status-refresh text {
	font-size: 22rpx;
	color: #8a4b2a;
	font-weight: 500;
}
.voice-status-display {
	display: flex;
	align-items: center;
	gap: 12rpx;
}
.voice-status-indicator {
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
}
.vsi-success { background: #52c41a; box-shadow: 0 0 12rpx rgba(82, 196, 26, 0.5); }
.vsi-pending { background: #d9a441; box-shadow: 0 0 12rpx rgba(217, 164, 65, 0.5); animation: pulse 1.5s infinite; }
.vsi-failed { background: #ff4d4f; box-shadow: 0 0 12rpx rgba(255, 77, 79, 0.5); }
@keyframes pulse {
	0%, 100% { opacity: 1; }
	50% { opacity: 0.4; }
}
.voice-status-text {
	font-size: 30rpx;
	font-weight: 600;
}
.vs-success { color: #52c41a; }
.vs-pending { color: #d9a441; }
.vs-failed { color: #ff4d4f; }
.voice-error-text {
	font-size: 22rpx;
	color: #ff4d4f;
	line-height: 1.5;
}
.voice-play-sample {
	align-self: flex-start;
	padding: 12rpx 28rpx;
	border-radius: 28rpx;
	background: rgba(82, 196, 26, 0.08);
	border: 1rpx solid rgba(82, 196, 26, 0.2);
}
.voice-play-sample-text {
	font-size: 24rpx;
	color: #52c41a;
	font-weight: 500;
}
.voice-pending-hint {
	font-size: 24rpx;
	color: #7d6a58;
	line-height: 1.6;
}
.reclone-btn-row {
	display: flex;
	justify-content: center;
	margin-top: 8rpx;
}
.reclone-btn {
	padding: 14rpx 40rpx;
	border-radius: 30rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.2);
}
.reclone-btn text {
	font-size: 24rpx;
	color: #8a4b2a;
	font-weight: 600;
}

/* ===== Upload Audio Button ===== */
.upload-audio-area {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
	padding: 16rpx 0;
}
.upload-audio-or {
	font-size: 22rpx;
	color: #a07f57;
}
.upload-audio-btn {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 18rpx 36rpx;
	border-radius: 28rpx;
	background: rgba(138, 75, 42, 0.06);
	border: 2rpx solid rgba(138, 75, 42, 0.15);
}
.upload-audio-icon {
	font-size: 32rpx;
}
.upload-audio-text {
	font-size: 26rpx;
	color: #8a4b2a;
	font-weight: 600;
}
.upload-audio-hint {
	font-size: 20rpx;
	color: #a07f57;
}

/* ===== Record Button ===== */
.record-btn-area {
	display: flex;
	justify-content: center;
	padding: 32rpx 0;
}
.record-btn {
	position: relative;
	width: 200rpx;
	height: 200rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.record-btn-ring {
	position: absolute;
	width: 100%;
	height: 100%;
	border-radius: 50%;
	border: 4rpx solid rgba(138, 75, 42, 0.2);
	animation: ring-pulse 2s infinite;
}
@keyframes ring-pulse {
	0% { transform: scale(1); opacity: 0.6; }
	100% { transform: scale(1.15); opacity: 0; }
}
.record-btn-core {
	width: 160rpx;
	height: 160rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #8a4b2a 0%, #a86432 100%);
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 8rpx;
	box-shadow: 0 12rpx 32rpx rgba(138, 75, 42, 0.35);
}
.record-icon {
	font-size: 48rpx;
}
.record-text {
	font-size: 22rpx;
	color: #fff8ef;
	font-weight: 500;
}

/* ===== Record Progress ===== */
.record-progress-card {
	padding: 28rpx 30rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}
.record-progress-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.record-progress-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #5f2e18;
}
.recording-pulse {
	width: 20rpx;
	height: 20rpx;
	border-radius: 50%;
	background: #ff4d4f;
	animation: pulse 1s infinite;
}
.progress-bar {
	height: 24rpx;
	background: rgba(138, 75, 42, 0.08);
	border-radius: 12rpx;
	overflow: hidden;
	border: 1rpx solid rgba(138, 75, 42, 0.1);
}
.progress-fill {
	height: 100%;
	border-radius: 12rpx;
	transition: width 0.3s linear;
}
.progress-fill.yellow {
	background: linear-gradient(90deg, #d9a441, #f0c060);
}
.progress-fill.green {
	background: linear-gradient(90deg, #6b8e23, #78a237);
}
.progress-info {
	display: flex;
	justify-content: space-between;
	align-items: center;
}
.progress-time {
	font-size: 26rpx;
	color: #5f2e18;
	font-weight: 700;
}
.progress-hint {
	font-size: 24rpx;
	color: #d9a441;
	font-weight: 500;
}
.progress-hint.green {
	color: #6b8e23;
}
.stop-btn {
	align-self: center;
	padding: 16rpx 56rpx;
	border-radius: 40rpx;
	background: rgba(255, 77, 79, 0.08);
	border: 1rpx solid rgba(255, 77, 79, 0.25);
}
.stop-btn text {
	font-size: 26rpx;
	color: #ff4d4f;
	font-weight: 600;
}

/* ===== Preview ===== */
.preview-card {
	padding: 28rpx 30rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}
.preview-hint {
	font-size: 24rpx;
	color: #7d6a58;
}
.preview-btns {
	display: flex;
	justify-content: center;
	gap: 20rpx;
}
.preview-btn {
	flex: 1;
	max-width: 200rpx;
	padding: 20rpx 0;
	border-radius: 16rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 6rpx;
}
.preview-btn-icon {
	font-size: 32rpx;
	font-weight: 700;
}
.preview-btn-text {
	font-size: 24rpx;
	font-weight: 500;
}
.preview-btn.play {
	background: rgba(82, 196, 26, 0.08);
	border: 1rpx solid rgba(82, 196, 26, 0.25);
}
.preview-btn.play .preview-btn-icon,
.preview-btn.play .preview-btn-text { color: #52c41a; }
.preview-btn.redo {
	background: rgba(217, 164, 65, 0.08);
	border: 1rpx solid rgba(217, 164, 65, 0.25);
}
.preview-btn.redo .preview-btn-icon,
.preview-btn.redo .preview-btn-text { color: #d9a441; }
.preview-btn.upload {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.12), rgba(168, 100, 50, 0.12));
	border: 1rpx solid rgba(138, 75, 42, 0.3);
}
.preview-btn.upload .preview-btn-icon,
.preview-btn.upload .preview-btn-text { color: #8a4b2a; }

/* ===== Uploading ===== */
.uploading-card {
	padding: 36rpx 30rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
}
.uploading-spinner {
	width: 48rpx;
	height: 48rpx;
	border: 4rpx solid rgba(138, 75, 42, 0.12);
	border-top-color: #8a4b2a;
	border-radius: 50%;
	animation: spin 0.8s linear infinite;
}
@keyframes spin {
	to { transform: rotate(360deg); }
}
.uploading-text {
	font-size: 26rpx;
	color: #8a4b2a;
	font-weight: 500;
}

/* ===== Quiz Card (one question at a time) ===== */
.quiz-card {
	padding: 32rpx 30rpx;
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}
.quiz-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.quiz-progress-text {
	font-size: 26rpx;
	font-weight: 700;
	color: #8a4b2a;
}
.quiz-progress-bar {
	height: 12rpx;
	background: rgba(138, 75, 42, 0.08);
	border-radius: 6rpx;
	overflow: hidden;
}
.quiz-progress-fill {
	height: 100%;
	border-radius: 6rpx;
	background: linear-gradient(90deg, #8a4b2a, #d9a441);
	transition: width 0.3s ease;
}
.quiz-question-area {
	display: flex;
	align-items: flex-start;
	gap: 16rpx;
	margin-top: 8rpx;
}
.quiz-question-num {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, #8a4b2a, #a86432);
	color: #fff8ef;
	font-size: 28rpx;
	font-weight: 700;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}
.quiz-question-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #5f2e18;
	line-height: 1.5;
	flex: 1;
	padding-top: 6rpx;
}
.quiz-options {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}
.quiz-option {
	padding: 20rpx 28rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	text-align: center;
	transition: all 0.2s;
}
.quiz-option text {
	font-size: 28rpx;
	color: #7d6a58;
}
.quiz-option.active {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.14), rgba(168, 100, 50, 0.1));
	border-color: #8a4b2a;
	box-shadow: 0 4rpx 16rpx rgba(138, 75, 42, 0.12);
}
.quiz-option.active text {
	color: #5f2e18;
	font-weight: 600;
}
.quiz-input {
	width: 100%;
	min-height: 100rpx;
	padding: 20rpx 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	border-radius: 14rpx;
	font-size: 28rpx;
	color: #5f2e18;
	background: rgba(255, 250, 242, 0.6);
	box-sizing: border-box;
	line-height: 1.6;
}
.quiz-nav {
	display: flex;
	gap: 16rpx;
	margin-top: 8rpx;
}
.quiz-nav-btn {
	flex: 1;
	height: 84rpx;
	border-radius: 14rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.quiz-nav-btn text {
	font-size: 28rpx;
	font-weight: 600;
}
.quiz-nav-btn.prev {
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
}
.quiz-nav-btn.prev text { color: #8a4b2a; }
.quiz-nav-btn.next {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.12), rgba(168, 100, 50, 0.1));
	border: 1rpx solid rgba(138, 75, 42, 0.25);
}
.quiz-nav-btn.next text { color: #5f2e18; }
.quiz-nav-btn.submit {
	background: linear-gradient(135deg, #8a4b2a, #a86432);
	box-shadow: 0 8rpx 24rpx rgba(138, 75, 42, 0.25);
}
.quiz-nav-btn.submit text { color: #fff8ef; }
.quiz-nav-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}
.regen-btn {
	padding: 8rpx 20rpx;
	border-radius: 24rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
}
.regen-btn text {
	font-size: 22rpx;
	color: #8a4b2a;
	font-weight: 500;
}

/* ===== Generate / Save Buttons ===== */
.generate-btn, .save-btn {
	margin-top: 4rpx;
}
.generate-btn.disabled, .save-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}

/* ===== Skill Textarea ===== */
.skill-textarea {
	width: 100%;
	min-height: 220rpx;
	padding: 16rpx 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	border-radius: 14rpx;
	font-size: 26rpx;
	color: #5f2e18;
	background: rgba(255, 250, 242, 0.6);
	box-sizing: border-box;
	line-height: 1.7;
}

/* ===== Permission ===== */
.form-input {
	width: 100%;
	height: 80rpx;
	padding: 0 24rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	border-radius: 14rpx;
	font-size: 28rpx;
	color: #5f2e18;
	background: rgba(255, 250, 242, 0.6);
	box-sizing: border-box;
}
.radio-row {
	display: flex;
	gap: 16rpx;
}
.radio-item {
	flex: 1;
	padding: 18rpx 0;
	border-radius: 14rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10rpx;
	transition: all 0.2s;
}
.radio-dot {
	width: 20rpx;
	height: 20rpx;
	border-radius: 50%;
	border: 3rpx solid rgba(138, 75, 42, 0.3);
	transition: all 0.2s;
}
.radio-dot.on {
	border-color: #8a4b2a;
	background: #8a4b2a;
}
.radio-item text {
	font-size: 26rpx;
	color: #7d6a58;
}
.radio-item.active {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.1), rgba(168, 100, 50, 0.08));
	border-color: #8a4b2a;
}
.radio-item.active text {
	color: #5f2e18;
	font-weight: 600;
}

/* ===== Radio Column (vertical) ===== */
.radio-col {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}
.radio-item-col {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	transition: all 0.2s;
}
.radio-item-col.active {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.1), rgba(168, 100, 50, 0.08));
	border-color: #8a4b2a;
}
.radio-item-col-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.radio-item-col-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #5f2e18;
}
.radio-item-col-desc {
	font-size: 22rpx;
	color: #a07f57;
	line-height: 1.4;
}

.checkbox-list {
	display: flex;
	flex-wrap: wrap;
	gap: 14rpx;
}
.checkbox-item {
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 14rpx 20rpx;
	border-radius: 12rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 75, 42, 0.12);
	transition: all 0.2s;
}
.checkbox-icon {
	width: 36rpx;
	height: 36rpx;
	border-radius: 8rpx;
	border: 2rpx solid rgba(138, 75, 42, 0.25);
	display: flex;
	align-items: center;
	justify-content: center;
}
.checkbox-icon text {
	font-size: 22rpx;
	color: #fff;
	font-weight: 700;
}
.checkbox-item.active {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.1), rgba(168, 100, 50, 0.08));
	border-color: #8a4b2a;
}
.checkbox-item.active .checkbox-icon {
	background: linear-gradient(135deg, #8a4b2a, #a86432);
	border-color: #8a4b2a;
}
.checkbox-label {
	font-size: 24rpx;
	color: #5f2e18;
}
.switch-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20rpx;
}
.switch-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}
.switch-title {
	font-size: 28rpx;
	color: #5f2e18;
	font-weight: 600;
}
.switch-desc {
	font-size: 22rpx;
	color: #7d6a58;
}
.switch-track {
	width: 92rpx;
	height: 52rpx;
	border-radius: 26rpx;
	background: rgba(138, 75, 42, 0.12);
	position: relative;
	transition: background 0.25s;
}
.switch-track.on {
	background: linear-gradient(135deg, #8a4b2a, #a86432);
}
.switch-thumb {
	position: absolute;
	top: 4rpx;
	left: 4rpx;
	width: 44rpx;
	height: 44rpx;
	border-radius: 50%;
	background: #fff;
	box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.15);
	transition: transform 0.25s;
}
.switch-track.on .switch-thumb {
	transform: translateX(40rpx);
}

/* ===== Share Selected Box ===== */
.share-selected-box {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.06), rgba(217, 164, 65, 0.06));
	border: 2rpx solid rgba(138, 75, 42, 0.15);
}
.share-selected-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.share-selected-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #5f2e18;
}
.share-selected-id {
	font-size: 22rpx;
	color: #a07f57;
}
.share-selected-arrow {
	font-size: 36rpx;
	color: #a07f57;
	flex-shrink: 0;
}

/* ===== Share Picker Popup ===== */
.share-picker-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 100;
}
.share-picker-dialog {
	width: 100%;
	max-height: 72vh;
	background: #fffaf2;
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	overflow: hidden;
}
.share-picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.share-picker-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #5d4037;
}
.share-picker-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #9a7d63;
}
.share-picker-subtitle {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8b7765;
}
.share-picker-scroll {
	flex: 1;
	overflow-y: auto;
}
.share-picker-status {
	padding: 40rpx 12rpx;
	text-align: center;
	font-size: 24rpx;
	color: #9a7d63;
	background: rgba(138, 75, 42, 0.04);
	border-radius: 18rpx;
}
.share-picker-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}
.share-option-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 20rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	transition: all 0.2s;
}
.share-option-card.active {
	background: rgba(138, 75, 42, 0.1);
	border-color: rgba(138, 75, 42, 0.3);
}
.share-option-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}
.share-option-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #5d4037;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}
.share-option-desc {
	font-size: 22rpx;
	color: #9a7d63;
}
.share-option-check {
	font-size: 28rpx;
	color: #8a4b2a;
	font-weight: 700;
	flex-shrink: 0;
}
.share-picker-actions {
	display: flex;
	gap: 12rpx;
	flex-shrink: 0;
}
.share-picker-btn {
	flex: 1;
	height: 84rpx;
	border-radius: 22rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.share-picker-btn text {
	font-size: 26rpx;
	font-weight: 700;
}
.share-picker-btn.ghost {
	background: rgba(88, 62, 40, 0.14);
}
.share-picker-btn.ghost text { color: #65452f; }
.share-picker-btn.confirm {
	background: linear-gradient(135deg, #8a4b2a, #a86432);
	box-shadow: 0 8rpx 24rpx rgba(138, 75, 42, 0.25);
}
.share-picker-btn.confirm text { color: #fff8ef; }

/* ===== Visibility: designated picker box ===== */
.designated-box {
	margin-top: 20rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 109, 59, 0.06);
	border: 2rpx dashed rgba(138, 109, 59, 0.35);
}
.designated-empty {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.designated-empty-text {
	font-size: 26rpx;
	color: #8a6d3b;
	font-weight: 500;
}
.designated-empty-arrow {
	font-size: 34rpx;
	color: #a07f57;
}
.designated-selected {
	display: flex;
	align-items: center;
	gap: 16rpx;
}
.designated-scroll {
	flex: 1;
	white-space: nowrap;
}
.designated-chip-list {
	display: inline-flex;
	gap: 14rpx;
	padding: 4rpx 0;
}
.designated-chip {
	display: inline-flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 6rpx;
	flex-shrink: 0;
}
.designated-chip-avatar {
	width: 76rpx;
	height: 76rpx;
	border-radius: 50%;
	background: rgba(138, 109, 59, 0.15);
}
.designated-chip-name {
	max-width: 140rpx;
	font-size: 20rpx;
	color: #6f5647;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
.designated-count {
	flex-shrink: 0;
	font-size: 22rpx;
	color: #8a6d3b;
	padding: 4rpx 14rpx;
	border-radius: 16rpx;
	background: rgba(138, 109, 59, 0.1);
}

/* ===== Entries panel ===== */
.entry-list {
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	margin-top: 18rpx;
}
.entry-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 18rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 109, 59, 0.06);
	gap: 16rpx;
}
.entry-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
	min-width: 0;
}
.entry-title {
	font-size: 28rpx;
	font-weight: 600;
	color: #402417;
}
.entry-desc {
	font-size: 22rpx;
	color: #a07f57;
	line-height: 1.5;
}
.entry-switch-readonly {
	opacity: 0.85;
}

.entry-org-panel {
	margin-top: 22rpx;
	padding-top: 20rpx;
	border-top: 2rpx solid rgba(138, 109, 59, 0.12);
}
.entry-org-status {
	padding: 40rpx 20rpx;
	text-align: center;
	font-size: 24rpx;
	color: #a07f57;
}
.entry-org-selected-box {
	margin-top: 18rpx;
}
.entry-org-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
	max-height: 560rpx;
	overflow-y: auto;
}
.entry-org-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 20rpx 22rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	gap: 16rpx;
}
.entry-org-card.active {
	border-color: #8a6d3b;
	background: rgba(138, 109, 59, 0.1);
}
.entry-org-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}
.entry-org-name {
	font-size: 26rpx;
	font-weight: 600;
	color: #402417;
}
.entry-org-role {
	font-size: 20rpx;
	color: #8a6d3b;
	padding: 2rpx 12rpx;
	border-radius: 10rpx;
	background: rgba(138, 109, 59, 0.12);
	align-self: flex-start;
}
.entry-org-check {
	flex-shrink: 0;
	font-size: 30rpx;
	color: #8a6d3b;
	font-weight: 700;
}

/* ===== Delete ===== */
.delete-section {
	margin-top: 12rpx;
}
.delete-btn {
	padding: 22rpx;
	border-radius: 16rpx;
	background: rgba(255, 77, 79, 0.06);
	border: 2rpx solid rgba(255, 77, 79, 0.2);
	display: flex;
	align-items: center;
	justify-content: center;
}
.delete-btn text {
	font-size: 28rpx;
	color: #ff4d4f;
	font-weight: 600;
}
.delete-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}
</style>
