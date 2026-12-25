<template>
	<view class="qs-page avatar-detail-page">
		<view v-if="loading" class="detail-loading"><text class="vus-fs-13">加载中...</text></view>
		<view v-else-if="!avatar.avatar_id" class="detail-empty"><text class="vus-fs-13">分身不存在或已被删除</text></view>
		<view v-else class="detail-content">
			<!-- 头部信息 -->
			<view class="hero-shell">
				<view class="hero-glow hero-glow-left"></view>
				<view class="hero-glow hero-glow-right"></view>
				<view class="qs-panel hero-panel">
					<view class="hero-top">
						<image class="hero-avatar" :src="avatar.avatar_icon || targetUserInfo.avatar_display_url || targetUserInfo.avatar || defaultAvatar" mode="aspectFill" />
						<view class="hero-copy">
							<text class="hero-kicker vus-fs-10">分身档案</text>
							<view class="hero-name-row">
								<text v-if="!editingName" class="hero-name vus-fw-700" style="font-size:38rpx">{{ avatar.avatar_name || '未命名分身' }}</text>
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
								<text class="hero-target vus-fs-12">归属：{{ targetUserInfo.nickname || '加载中...' }}</text>
							</view>
						</view>
					</view>
					<view v-if="avatar.status === 'active'" class="hero-share-btn" aria-label="分享二维码" @click="shareQrcodeVisible = true">
						<image class="hero-share-icon" src="/static/icons/qrCode.png" mode="aspectFit" />
					</view>
				</view>
			</view>

			<!-- 步骤进度条 -->
			<view class="qs-panel progress-panel">
				<view class="progress-step" :class="{ done: voiceDone, active: activeTab === 'voice' }" @click="activeTab = 'voice'">
					<view class="progress-step-dot">
						<text v-if="voiceDone" class="step-check">✓</text>
						<text v-else class="step-num vus-fw-700" style="font-size:26rpx">1</text>
					</view>
					<text class="progress-step-label vus-fs-12">声音复刻</text>
				</view>
				<view class="progress-line" :class="{ filled: voiceDone }"></view>
				<view class="progress-step" :class="{ done: skillDone, active: activeTab === 'skill' }" @click="activeTab = 'skill'">
					<view class="progress-step-dot">
						<text v-if="skillDone" class="step-check">✓</text>
						<text v-else class="step-num vus-fw-700" style="font-size:26rpx">2</text>
					</view>
					<text class="progress-step-label vus-fs-12">性格生成</text>
				</view>
				<view class="progress-line" :class="{ filled: skillDone }"></view>
				<view class="progress-step" :class="{ done: permDone, active: activeTab === 'perm' }" @click="activeTab = 'perm'">
					<view class="progress-step-dot">
						<text v-if="permDone" class="step-check">✓</text>
						<text v-else class="step-num vus-fw-700" style="font-size:26rpx">3</text>
					</view>
					<text class="progress-step-label vus-fs-12">权限管理</text>
				</view>
			</view>

			<!-- ==================== Tab: 声音复刻 ==================== -->
			<view v-if="activeTab === 'voice'" class="tab-content">
				<!-- 朗读范本 -->
				<view v-if="!avatar.voice_status" class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">朗读范本</text>
						</view>
						<text class="step-tag vus-fs-10">第一步</text>
					</view>
					<view class="sample-text-box">
						<text class="sample-text-content vus-fs-14">{{ sampleText }}</text>
					</view>
					<text class="step-hint vus-fs-12">请按住下方按钮，朗读这段文字（约15秒），声音将上传进行音色复刻</text>
				</view>

				<!-- 复刻状态卡片 -->
				<view v-if="avatar.voice_status" class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">复刻状态</text>
						</view>
						<view class="voice-status-refresh" @click="refreshVoice"><text class="vus-fs-10">刷新</text></view>
					</view>
					<view class="voice-status-display">
						<view class="voice-status-indicator" :class="`vsi-${avatar.voice_status}`"></view>
						<text class="voice-status-text" :class="`vs-${avatar.voice_status}`">{{ voiceStatusText(avatar.voice_status) }}</text>
					</view>
					<text v-if="avatar.voice_status === 'failed' && avatar.voice_error" class="voice-error-text vus-fs-10">{{ avatar.voice_error }}</text>
					<view v-if="avatar.voice_sample_oss" class="voice-play-sample" @click="playSample">
						<text class="voice-play-sample-text vus-fs-12">试听录音样本</text>
					</view>
					<text v-if="avatar.voice_status === 'pending'" class="voice-pending-hint vus-fs-10">我们将对您的声音进行复刻，请等待一段时间后点击"刷新"查看结果</text>
					<view v-if="avatar.voice_status === 'success'" class="reclone-btn-row">
						<view class="reclone-btn" @click="resetVoiceForReclone">
							<text class="vus-fs-12">重新录制</text>
						</view>
					</view>
				</view>

				<!-- 录音 + 上传按钮 -->
				<view v-if="!avatar.voice_status && !reclone.recording && !reclone.hasRecorded && !reclone.uploading && !reclone.audioFile" class="record-btn-area">
					<view class="record-btn" @touchstart="startReclone" @touchend="stopReclone" @touchcancel="stopReclone">
						<view class="record-btn-ring"></view>
						<view class="record-btn-core">
							<uni-icons type="mic-filled" size="28" color="#fffaf2" />
							<text class="record-text vus-fs-12">按住录音</text>
						</view>
					</view>
				</view>
				<view v-if="!avatar.voice_status && !reclone.recording && !reclone.hasRecorded && !reclone.uploading && !reclone.audioFile" class="upload-audio-area">
					<text class="upload-audio-or vus-fs-10">— 或 —</text>
					<view class="upload-audio-btn" @click="chooseAudioFile">
						<uni-icons type="upload" size="19" color="#8a4b2a" />
						<text class="upload-audio-text vus-fs-12">选择音频文件</text>
					</view>
					<text class="upload-audio-hint vus-fs-10">支持 mp3、wav、m4a 格式，建议 10~30 秒</text>
				</view>

				<!-- 已选择音频文件预览 -->
				<view v-if="!avatar.voice_status && reclone.audioFile && !reclone.uploading && !reclone.hasRecorded" class="qs-panel preview-card">
					<text class="preview-hint vus-fs-12">已选择：{{ reclone.audioFileName }}</text>
					<view class="preview-btns">
						<view class="preview-btn play" :class="{paused: !reclone.playing}" @click="playRecordedLocal">
							<text class="preview-btn-icon">{{ reclone.playing ? '⏸' : '▶' }}</text>
							<text class="preview-btn-text vus-fs-12">{{ reclone.playing ? '暂停' : '试听' }}</text>
						</view>
						<view class="preview-btn redo" @click="resetReclone">
							<text class="preview-btn-icon">↻</text>
							<text class="preview-btn-text vus-fs-12">重选</text>
						</view>
						<view class="preview-btn upload" @click="confirmUploadVoice">
							<text class="preview-btn-icon">↑</text>
							<text class="preview-btn-text vus-fs-12">上传</text>
						</view>
					</view>
				</view>

				<!-- 录音进度条 -->
				<view v-if="reclone.recording" class="qs-panel record-progress-card">
					<view class="record-progress-header">
						<text class="record-progress-title vus-fs-13">正在录音</text>
						<view class="recording-pulse"></view>
					</view>
					<view class="progress-bar">
						<view class="progress-fill" :class="{yellow: reclone.duration < 15, green: reclone.duration >= 15}" :style="'width:' + (reclone.duration / 30 * 100) + '%'" />
					</view>
					<view class="progress-info">
						<text class="progress-time vus-fs-12">{{ reclone.duration }}s / 30s</text>
						<text v-if="reclone.duration < 15" class="progress-hint vus-fs-10">至少录制15秒</text>
						<text v-else class="progress-hint green vus-fs-10">随时可以松开</text>
					</view>
					<view class="stop-btn" @touchend="stopReclone" @touchcancel="stopReclone"><text class="vus-fs-12">松开结束</text></view>
				</view>

				<!-- 试听 + 上传 -->
				<view v-if="reclone.hasRecorded && !reclone.uploading" class="qs-panel preview-card">
					<text class="preview-hint vus-fs-12">已录制 {{ reclone.duration }} 秒，请试听确认后上传</text>
					<view class="preview-btns">
						<view class="preview-btn play" :class="{paused: !reclone.playing}" @click="playRecordedLocal">
							<text class="preview-btn-icon">{{ reclone.playing ? '⏸' : '▶' }}</text>
							<text class="preview-btn-text vus-fs-12">{{ reclone.playing ? '暂停' : '试听' }}</text>
						</view>
						<view class="preview-btn redo" @click="resetReclone">
							<text class="preview-btn-icon">↻</text>
							<text class="preview-btn-text vus-fs-12">重录</text>
						</view>
						<view class="preview-btn upload" @click="confirmUploadVoice">
							<text class="preview-btn-icon">↑</text>
							<text class="preview-btn-text vus-fs-12">上传</text>
						</view>
					</view>
				</view>

				<!-- 上传中 -->
				<view v-if="reclone.uploading" class="qs-panel uploading-card">
					<view class="uploading-spinner"></view>
					<text class="uploading-text vus-fs-12">正在上传并触发复刻...</text>
				</view>
			</view>

			<!-- ==================== Tab: 性格生成 ==================== -->
			<view v-if="activeTab === 'skill'" class="tab-content">
				<view v-if="avatar.skill_text && !regenerating" class="qs-panel step-card">
						<view class="step-card-head">
							<view class="step-title-wrap">
								<view class="step-title-bar"></view>
								<text class="step-title">分身性格（可手动修改）</text>
							</view>
							<view class="skill-action-btns">
								<view class="regen-btn" @click="startRegenerate"><text class="vus-fs-10">重新生成</text></view>
								<view class="regen-btn" @click="skillEditing = !skillEditing">
									<text class="vus-fs-10">{{ skillEditing ? '取消' : '编辑' }}</text>
								</view>
							</view>
						</view>
						<textarea v-if="skillEditing" v-model="skillEditValue" class="skill-textarea" maxlength="600" />
						<text v-else class="skill-preview vus-fs-13">{{ skillEditValue || '暂无内容' }}</text>
						<view v-if="skillEditing" class="qs-button save-btn" :class="{disabled: savingSkill}" @click="saveSkill">
							<text class="vus-fs-13">{{ savingSkill ? '保存中' : '保存修改' }}</text>
						</view>
					</view>

				<view v-else class="qs-panel quiz-card">
					<view class="quiz-header">
						<text class="step-kicker vus-fs-10">第二步 · 性格问卷</text>
						<text class="quiz-progress-text vus-fs-10">{{ currentQuestionIdx + 1 }} / {{ questions.length }}</text>
					</view>
					<view class="quiz-progress-bar">
						<view class="quiz-progress-fill" :style="'width:' + ((currentQuestionIdx + 1) / questions.length * 100) + '%'" />
					</view>
					<view class="quiz-intro">
						<text class="quiz-intro-text vus-fs-12">请回答下面的问题，我们会根据您的回答帮您生成一个个人 Skill。</text>
						<text class="quiz-intro-tip vus-fs-10">回答完我们只会帮您生成初步性格 Skill 模板，后续您可以手动修改或重新生成。</text>
					</view>
					<view class="quiz-question-area">
						<view class="quiz-question-meta">
							<text class="quiz-question-num vus-fw-700" style="font-size:32rpx">{{ currentQuestionIdx + 1 }}</text>
							<text class="quiz-question-cat vus-fs-10">· 正在确认{{ currentQuestionCategory }}</text>
						</view>
						<text class="quiz-question-title vus-fs-14">{{ currentQuestion.title }}</text>
					</view>
					<view v-if="currentQuestion.options && currentQuestion.options.length" class="quiz-options">
							<view v-for="opt in currentQuestion.options" :key="opt.value" class="quiz-option" :class="{active: answers[currentQuestion.key] === opt.value}" @click="selectQuizAnswer(opt.value)">
								<text class="vus-fs-13">{{ opt.label }}</text>
							</view>
						</view>
						<textarea v-if="isCustomSelected" v-model="answers[currentQuestion.key + '_custom']" class="quiz-input" placeholder="请说明你的想法（选填）" maxlength="200" />
					<view class="quiz-nav">
						<view class="quiz-nav-btn prev" :class="{disabled: currentQuestionIdx === 0}" @click="prevQuestion">
							<text class="vus-fs-12">上一题</text>
						</view>
						<view v-if="currentQuestionIdx < questions.length - 1" class="quiz-nav-btn next" @click="nextQuestion">
							<text class="vus-fs-12">下一题</text>
						</view>
						<view v-else class="quiz-nav-btn submit" :class="{disabled: generatingSkill}" @click="generateSkill">
							<text class="vus-fs-12">{{ generatingSkill ? '生成中...' : '提交生成' }}</text>
						</view>
					</view>
				</view>
			</view>

			<!-- ==================== Tab: 权限管理 ==================== -->
			<view v-if="activeTab === 'perm'" class="tab-content permission-form">
				<view class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">生涯读取范围</text>
						</view>
						<text class="step-tag vus-fs-10">第三步</text>
					</view>
					<text class="step-hint-small vus-fs-12">选择分身回答问题时可以参考的生涯记录。</text>
					<view class="seg-control">
						<view class="seg-item" :class="{active: permForm.career_scope === 'full'}" @click="permForm.career_scope = 'full'">
							<text class="vus-fs-13">全部生涯</text>
						</view>
						<view class="seg-item" :class="{active: permForm.career_scope === 'shared'}" @click="openSharePicker">
							<text class="vus-fs-13">指定分享</text>
						</view>
					</view>
					<view v-if="permForm.career_scope === 'shared'" class="share-selected-box" @click="openSharePicker">
						<view class="share-selected-main">
							<text class="share-selected-title vus-fs-13">{{ permForm.shared_title || '请选择分享生涯' }}</text>
							<text v-if="permForm.shared_id" class="share-selected-id vus-fs-10">ID: {{ permForm.shared_id }}</text>
						</view>
						<text class="share-selected-arrow vus-fs-18">›</text>
					</view>
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">分身的开场白</text>
						</view>
					</view>
					<text class="step-hint-small vus-fs-12">用户进入对话后看到的第一条消息，留空则使用默认提示</text>
					<textarea v-model="permForm.greeting" class="skill-textarea greeting-textarea" placeholder="你好，我是{name}的AI分身。你可以问我关于ta的过往经历、性格爱好和生活故事..." maxlength="200" />
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">谁可以与分身对话</text>
						</view>
					</view>
					<text class="step-hint-small vus-fs-12">选择谁可以和这个分身对话</text>
					<view class="option-list visibility-options">
						<view class="option-row" :class="{active: permForm.visibility === 'all'}" @click="permForm.visibility = 'all'">
							<view class="option-copy">
								<text class="option-title vus-fs-13">所有人可见</text>
								<text class="option-desc vus-fs-10">所有用户都可以与该分身对话</text>
							</view>
							<view class="option-check"><text v-if="permForm.visibility === 'all'" class="option-check-mark">✓</text></view>
						</view>
						<view class="option-row" :class="{active: permForm.visibility === 'self'}" @click="permForm.visibility = 'self'">
							<view class="option-copy">
								<text class="option-title vus-fs-13">仅自己可见</text>
								<text class="option-desc vus-fs-10">只有自己可以与该分身对话</text>
							</view>
							<view class="option-check"><text v-if="permForm.visibility === 'self'" class="option-check-mark">✓</text></view>
						</view>
						<view class="option-row" :class="{active: permForm.visibility === 'designated'}" @click="onClickDesignatedVisibility">
							<view class="option-copy">
								<text class="option-title vus-fs-13">指定人可见</text>
								<text class="option-desc vus-fs-10">只有被选择的用户可以与该分身对话</text>
							</view>
							<view class="option-check"><text v-if="permForm.visibility === 'designated'" class="option-check-mark">✓</text></view>
						</view>
					</view>
					<view v-if="permForm.visibility === 'designated'" class="designated-box">
						<view v-if="!permForm.designated_uids.length" class="designated-empty" @click="openDesignatedUserPicker">
							<text class="designated-empty-text vus-fs-12">点击选择用户</text>
							<text class="designated-empty-arrow vus-fs-18">›</text>
						</view>
						<view v-else class="designated-selected" @click="openDesignatedUserPicker">
							<scroll-view scroll-x class="designated-scroll" show-scrollbar="false">
								<view class="designated-chip-list">
									<view v-for="(u, i) in designatedDisplayList" :key="i" class="designated-chip">
										<image class="designated-chip-avatar" :src="u.avatar || defaultAvatar" mode="aspectFill" />
										<text class="designated-chip-name vus-fs-10">{{ u.nickname || u.uid }}</text>
									</view>
								</view>
							</scroll-view>
							<text class="designated-count vus-fs-10">{{ permForm.designated_uids.length }}人</text>
							<text class="designated-empty-arrow vus-fs-18">›</text>
						</view>
					</view>
				</view>

				<view class="qs-panel step-card">
					<view class="step-card-head">
						<view class="step-title-wrap">
							<view class="step-title-bar"></view>
							<text class="step-title">在哪里展示分身</text>
						</view>
					</view>
					<text class="step-hint-small vus-fs-12">勾选后，访客可在对应页面找到这个分身</text>
					<view class="option-list">
						<view class="option-row">
							<view class="option-copy">
								<text class="option-title vus-fs-13">生涯页</text>
								<text class="option-desc vus-fs-10">生涯详情顶部「AI分身」按钮</text>
							</view>
							<switch :checked="permForm.entries_career" @change="(e)=>permForm.entries_career = !!e.detail.value" color="var(--vus-primary)" />
						</view>
						<view class="option-row">
							<view class="option-copy">
								<text class="option-title vus-fs-13">族谱页</text>
								<text class="option-desc vus-fs-10">族谱卡片右侧菜单「AI 分身」入口</text>
							</view>
							<switch :checked="permForm.entries_family" @change="(e)=>permForm.entries_family = !!e.detail.value" color="var(--vus-primary)" />
						</view>
						<view class="option-row">
							<view class="option-copy">
								<text class="option-title vus-fs-13">组织页</text>
								<text class="option-desc vus-fs-10">组织成员卡片右侧菜单「AI 分身」入口</text>
							</view>
							<switch :checked="permForm.entries_org" @change="onToggleEntryOrg" color="var(--vus-primary)" />
						</view>
					</view>
					<view v-if="permForm.entries_org" class="entry-org-panel">
						<view class="seg-control">
							<view class="seg-item" :class="{active: permForm.entries_org_scope === 'all'}" @click="permForm.entries_org_scope = 'all'">
								<text class="vus-fs-13">所有我所在的组织</text>
							</view>
							<view class="seg-item" :class="{active: permForm.entries_org_scope === 'selected'}" @click="onClickSelectedOrgScope">
								<text class="vus-fs-13">指定组织</text>
							</view>
						</view>
						<view v-if="permForm.entries_org_scope === 'selected'" class="entry-org-selected-box">
							<view v-if="entryOrgLoading" class="entry-org-status vus-fs-10">加载我的组织...</view>
							<view v-else-if="!entryOrgList.length" class="entry-org-status vus-fs-10">暂无加入的组织</view>
							<view v-else class="entry-org-list">
								<view
									v-for="org in entryOrgList"
									:key="org.org_id"
									class="entry-org-card"
									:class="{active: permForm.entries_org_ids.includes(org.org_id)}"
									@click="toggleOrgId(org.org_id)"
								>
									<view class="entry-org-main">
										<text class="entry-org-name vus-fs-13">{{ org.org_name || org.org_id }}</text>
										<text class="entry-org-role vus-fs-10" v-if="org.role_title">{{ org.role_title }}</text>
									</view>
									<view v-if="permForm.entries_org_ids.includes(org.org_id)" class="entry-org-check">✓</view>
								</view>
							</view>
						</view>
					</view>
				</view>

				<view v-if="!readyToSave" class="qs-panel step-card">
					<text class="step-hint vus-fs-12">需要先完成声音复刻和性格生成，才能保存 AI 形象</text>
				</view>
				<view class="qs-button save-btn" :class="{disabled: savingPerm || !readyToSave}" @click="savePerm">
					<text class="vus-fs-13">{{ savingPerm ? '保存中...' : '保存 AI 形象' }}</text>
				</view>
			</view>

			<!-- 分享生涯选择弹窗 -->
			<view v-if="sharePickerVisible" class="share-picker-overlay" @click="closeSharePicker">
				<view class="share-picker-dialog" @click.stop>
					<view class="share-picker-header">
						<text class="share-picker-title vus-fs-13 vus-fw-600">选择分享生涯</text>
						<view class="share-picker-close" @click="closeSharePicker">×</view>
					</view>
					<text class="share-picker-subtitle vus-fs-10">为该分身选择要关联的生涯可见范围</text>
					<scroll-view scroll-y class="share-picker-scroll">
						<view v-if="shareListLoading" class="share-picker-status vus-fs-12">加载中...</view>
						<view v-else-if="!shareList.length" class="share-picker-status vus-fs-12">当前没有可选分享，请先创建生涯分享</view>
						<view v-else class="share-picker-list">
							<view
							v-for="item in shareList"
							:key="item.share_id"
							class="share-option-card"
							:class="{ active: tempShareId === String(item.share_id || '').trim() }"
							@click="selectShare(item)"
						>
							<view class="share-option-main">
								<text class="share-option-title vus-fs-13">{{ item.title || '未命名分享' }}</text>
								<text class="share-option-desc vus-fs-10">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
							</view>
							<view v-if="tempShareId === String(item.share_id || '').trim()" class="share-option-check"><text class="share-option-check-icon">✓</text></view>
						</view>
						</view>
					</scroll-view>
					<view class="share-picker-actions">
						<view class="share-picker-btn ghost" @click="closeSharePicker"><text class="vus-fs-13">取消</text></view>
						<view class="share-picker-btn confirm" @click="confirmSharePicker"><text class="vus-fs-13">确定</text></view>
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

		<AiAvatarSharePopup
			:visible="shareQrcodeVisible"
			:avatar="avatar"
			@update:visible="shareQrcodeVisible = $event"
			@close="shareQrcodeVisible = false"
		/>
		</view>
	</view>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { httpRequest, getCurrentUid } from '@/utils/request'
import { uploadFilesWithOss } from '@/utils/upload'
import { getUserinfo } from '@/utils/userCache'
import { logInfo } from '@/utils/logger'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import AiAvatarSharePopup from '@/components/AiAvatarSharePopup.vue'

const defaultAvatar = '/static/navigationbar/profile.png'

const loading = ref(true)
const avatar = ref({})
const targetUserInfo = ref({})
const activeTab = ref('voice')
let avatarId = ''

const shareQrcodeVisible = ref(false)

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
	// ====== 情绪反应（最影响 AI 怎么回应别人）======
	{ key: 'q1', category: 'emotion', title: '半夜朋友发消息说"我搞砸了，好崩溃"，你第一反应？', options: [
		{ value: 'call', label: '马上打电话或语音过去' },
		{ value: 'long_msg', label: '发一大段话安慰和鼓励ta' },
		{ value: 'listen', label: '回"怎么了"，听ta慢慢说' },
		{ value: 'share', label: '说自己也经历过类似的，表示理解' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q2', category: 'emotion', title: '你生气的时候一般？', options: [
		{ value: 'express', label: '会直接说出来，让对方知道' },
		{ value: 'silent', label: '沉默不说话，脸上写着不爽' },
		{ value: 'walk_away', label: '走开自己冷静一会儿' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q3', category: 'emotion', title: '遇到烦心事的时候，你一般？', options: [
		{ value: 'vent', label: '找人说一说，倒出来就好了' },
		{ value: 'self', label: '自己消化，不太跟人说' },
		{ value: 'distract', label: '忙点别的事转移注意力' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q4', category: 'emotion', title: '你开心的时候一般？', options: [
		{ value: 'share', label: '会主动跟身边的人分享' },
		{ value: 'quiet', label: '自己偷着乐，不太张扬' },
		{ value: 'same', label: '跟平时差不多，不太表现' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q5', category: 'emotion', title: '熟人眼中你的幽默感更接近？', options: [
		{ value: 'funny', label: '挺好笑，说话经常把大家逗乐' },
		{ value: 'occasional', label: '偶尔冒一句，属于冷幽默型' },
		{ value: 'serious', label: '比较正经，不怎么开玩笑' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q6', category: 'emotion', title: '你最受不了别人怎样？（比如说话不算话、不尊重人、整天负能量...）', options: [
		{ value: 'dishonest', label: '说话不算话、言而无信' },
		{ value: 'disrespect', label: '不尊重人、自以为是的态度' },
		{ value: 'negativity', label: '整天负能量、怨天尤人' },
		{ value: 'hypocrisy', label: '两面派、当面一套背后一套' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q7', category: 'emotion', title: '什么事情最容易点燃你的情绪？（特开心、特生气或特感动的事）', options: [
		{ value: 'injustice', label: '看到不公平或欺负弱小的事' },
		{ value: 'family_friends', label: '家人或朋友的事情被触动' },
		{ value: 'achievement', label: '完成了一件自己很在意的事' },
		{ value: 'creature', label: '小动物、小孩或者老人相关' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},

	// ====== 决策风格（决定 AI 怎么做事）======
	{ key: 'q8', category: 'decision', title: '做一个重要决定时，你最依赖？', options: [
		{ value: 'logic', label: '理性分析利弊，列出来对比' },
		{ value: 'gut', label: '跟着直觉和感觉走' },
		{ value: 'ask', label: '问问信任的人的意见' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q9', category: 'decision', title: '遇到一个从来没做过的事，你的第一反应是？', options: [
		{ value: 'research', label: '先查资料、搞清楚再动手' },
		{ value: 'try', label: '先上手试试，边做边学' },
		{ value: 'draft', label: '先随便做个版本，再慢慢改' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q10', category: 'decision', title: '做一件事，你最在意的是？', options: [
		{ value: 'result', label: '把事做成、看到成果' },
		{ value: 'process', label: '过程中的体验和乐趣' },
		{ value: 'people', label: '跟谁一起做、关系怎么样' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q11', category: 'decision', title: '看一件事情的时候，你更容易注意到？', options: [
		{ value: 'details', label: '具体的细微之处' },
		{ value: 'big_picture', label: '整体的感觉和走向' },
		{ value: 'both', label: '两者都会注意到' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q12', category: 'decision', title: '你希望这个 AI 分身怎么说话？（比如像你一样直接点、温和一点、多带幽默...）', options: [
		{ value: 'just_like_me', label: '就像我本人一样' },
		{ value: 'gentle', label: '温和一点、多包容' },
		{ value: 'direct', label: '直接点、别绕弯子' },
		{ value: 'humorous', label: '多带点幽默感' },
		{ value: 'concise', label: '少说废话、言简意赅' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},

	// ====== 性格特征 ======
	{ key: 'q13', category: 'personality', title: '和别人聊天时，你通常？', options: [
		{ value: 'ask', label: '更喜欢问对方问题' },
		{ value: 'tell', label: '更喜欢讲自己的事' },
		{ value: 'switch', label: '看情况，来回切换' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q14', category: 'personality', title: '别人跟你意见不同的时候，你一般？', options: [
		{ value: 'debate', label: '会展开讲讲自己的道理' },
		{ value: 'deflect', label: '笑着说"行吧你赢了"换话题' },
		{ value: 'nod', label: '表面点头，心里保留意见' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q15', category: 'personality', title: '有人当面夸你，你的反应是？', options: [
		{ value: 'accept', label: '大方说谢谢，欣然接受' },
		{ value: 'shy', label: '不好意思，赶紧转移话题' },
		{ value: 'joke', label: '开个玩笑化解，比如"那可不"' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q16', category: 'personality', title: '一场热闹的聚会结束后，你通常感觉？', options: [
		{ value: 'energized', label: '精神更好了，还能再聊一会' },
		{ value: 'tired_ok', label: '开心，但确实需要一个人静静' },
		{ value: 'drained', label: '累得不行，回去要缓很久' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},

	// ====== 说话习惯（精简）======
	{ key: 'q17', category: 'speaking', title: '你说话的节奏更接近？', options: [
		{ value: 'connector', label: '喜欢用"然后""而且"一串讲下去' },
		{ value: 'pause', label: '说完一句会停一下，再讲下一句' },
		{ value: 'jump', label: '跳来跳去，想到什么补什么' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
	{ key: 'q18', category: 'speaking', title: '你发消息的习惯？', options: [
		{ value: 'one_shot', label: '一口气打完，一条发出' },
		{ value: 'split', label: '分好几条发，像在实时说话' },
		{ value: 'sticker', label: '经常用表情包补语气' },
		{ value: 'custom', label: '其他（请补充）', custom: true },
	]},
]

const answers = reactive({})
questions.forEach(q => { answers[q.key] = '' })

const currentQuestionIdx = ref(0)
const regenerating = ref(false)

const currentQuestion = computed(() => questions[currentQuestionIdx.value] || {})

const categoryLabelMap = {
	speaking: '说话习惯',
	personality: '性格特征',
	emotion: '情绪反应',
	decision: '决策风格',
}
const currentQuestionCategory = computed(() => categoryLabelMap[currentQuestion.value.category] || '性格')
const isCustomSelected = computed(() => {
	const opts = currentQuestion.value.options || []
	const picked = answers[currentQuestion.value.key]
	return opts.some(o => o.value === picked && o.custom)
})

function selectQuizAnswer(value) {
	answers[currentQuestion.value.key] = value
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
			avatar.value.skill_text = ''
			skillEditValue.value = ''
			avatar.value.status = 'creating'
			questions.forEach(q => { answers[q.key] = '' })
			currentQuestionIdx.value = 0
			regenerating.value = true
		}
	})
}

const voiceDone = computed(() => avatar.value?.voice_status === 'success')
const skillDone = computed(() => !!avatar.value?.skill_text)
const permDone = computed(() => !!avatar.value?.permission?.visibility)
const readyToSave = computed(() => voiceDone.value && skillDone.value)

function statusText(s) { return { active: '已激活', creating: '创建中', disabled: '已禁用' }[s] || s }
function voiceStatusText(s) { return { pending: '声音复刻中', success: '声音就绪', failed: '声音复刻失败' }[s] || '未复刻' }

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

async function refreshVoice() {
	try {
		const resp = await httpRequest('/ai_avatar/voice_status', { avatar_id: avatarId }, { method: 'GET', showErrorToast: false })
		if (resp.code === 200 && resp.data) {
			avatar.value.voice_status = resp.data.voice_status || 'pending'
			avatar.value.voice_error = resp.data.voice_error || ''
			avatar.value.voice_id = resp.data.voice_id || avatar.value.voice_id
			if (avatar.value.voice_status === 'success' && avatar.value.skill_text) {
				avatar.value.status = 'active'
			}
			uni.showToast({ title: voiceStatusText(avatar.value.voice_status), icon: 'none' })
		}
	} catch (e) {
		uni.showToast({ title: '查询失败', icon: 'none' })
	}
}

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
			if (err && err.errMsg && err.errMsg.includes('cancel')) return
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
			if (err && err.errMsg && err.errMsg.includes('cancel')) return
			uni.showToast({ title: '选择文件失败', icon: 'none' })
		}
	})
	// #endif
}

function playRecordedLocal() {
	const audioPath = reclone.audioFile || reclone.localPath
	if (!audioPath) { uni.showToast({ title: '无音频文件', icon: 'none' }); return }
	if (reclone.playing && reclone.audioCtx) {
		try { reclone.audioCtx.pause() } catch (_) {}
		reclone.playing = false
		return
	}
	if (reclone.audioCtx && !reclone.playing) {
		reclone.playing = true
		try { reclone.audioCtx.play() } catch (_) { reclone.playing = false }
		return
	}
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
				logInfo('AIAvatarDetail', 'reset_voice error', e)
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

const skillEditValue = ref('')
const savingSkill = ref(false)
const skillEditing = ref(false)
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
			skillEditing.value = false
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

const permForm = reactive({
	visibility: '',
	career_scope: 'full',
	shared_id: '',
	shared_title: '',
	greeting: '',
	designated_uids: [],
	entries_career: true,
	entries_family: true,
	entries_org: false,
	entries_org_scope: 'all',
	entries_org_ids: [],
})
const savingPerm = ref(false)

const designatedPickerVisible = ref(false)

const entryOrgLoading = ref(false)
const entryOrgList = ref([])
let entryOrgLoaded = false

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
		const resp = await httpRequest('/organization/get_my_org_list', {}, { showErrorToast: false })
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

	const des = Array.isArray(perm.designated_uids) ? perm.designated_uids.map(u => String(u || '').trim()).filter(Boolean) : []
	permForm.designated_uids = des
	fetchDesignatedInfoIfNeed(des)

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
		logInfo('AIAvatarDetail', 'loadShareList error', e)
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
		linear-gradient(180deg, var(--vus-bg-card) 0%, var(--vus-bg-hover) 100%);
	padding: 24rpx 24rpx calc(env(safe-area-inset-bottom) + 40rpx);
}

.detail-loading, .detail-empty {
	padding: 120rpx 20rpx;
	text-align: center;
	color: var(--vus-primary);
}

.detail-content {
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

.qs-panel {
	background: var(--vus-surface-card);
	border-radius: 28rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.08);
	box-shadow: 0 4rpx 16rpx rgba(95, 46, 24, 0.04);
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
	border-top: 5rpx double #cbb28f;
	position: relative;
	z-index: 1;
	padding: 30rpx;
	background: linear-gradient(135deg, rgba(255, 248, 235, 0.96) 0%, rgba(255, 252, 247, 0.92) 100%);
}
.hero-top {
	display: flex;
	align-items: center;
	gap: 24rpx;
	padding-right: 104rpx;
	box-sizing: border-box;
}
.hero-share-btn {
	position: absolute;
	top: 24rpx;
	right: 24rpx;
	z-index: 2;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 10rpx 12rpx;
	border-radius: 999rpx;
	border: 1rpx solid rgba(138, 75, 42, 0.22);
	background: rgba(138, 75, 42, 0.09);
}
.hero-share-icon {
	width: 40rpx;
	height: 40rpx;
	flex-shrink: 0;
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
	min-width: 0;
}
.hero-kicker {
	letter-spacing: 6rpx;
	color: var(--vus-primary);
}
.hero-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}
.hero-name {
	color: var(--qs-brand-deep);
	line-height: 1.2;
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
}
.hero-name-input {
	flex: 1;
	height: 64rpx;
	padding: 0 16rpx;
	border: 2rpx solid var(--vus-accent);
	border-radius: 12rpx;
	font-size: 32rpx;
	font-weight: 700;
	color: var(--qs-brand-deep);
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
	background: var(--qs-success);
}
.hero-edit-icon {
	font-size: 26rpx;
	color: var(--vus-accent);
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
.tag-active { background: rgba(66, 103, 75, 0.12); color: var(--qs-success); }
.tag-creating { background: rgba(217, 164, 65, 0.15); color: var(--qs-accent); }
.tag-disabled { background: rgba(0, 0, 0, 0.06); color: var(--qs-subtle); }
.hero-target {
	color: var(--vus-text-secondary);
}

/* ===== Progress Steps ===== */
.progress-panel {
	display: flex;
	align-items: center;
	padding: 28rpx 24rpx;
	border-top: 5rpx double #cbb28f;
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
	background: linear-gradient(135deg, var(--vus-accent), #a86432);
	border-color: var(--vus-accent);
	box-shadow: 0 6rpx 16rpx rgba(138, 75, 42, 0.3);
}
.progress-step.done:not(.active) .progress-step-dot {
	background: var(--qs-success);
	border-color: var(--qs-success);
}
.step-num {
	color: var(--vus-primary);
}
.progress-step.active .step-num { color: #fff; }
.step-check {
	font-size: 28rpx;
	color: #fff;
	font-weight: 700;
}
.progress-step-label {
	color: var(--vus-primary);
	font-weight: 500;
}
.progress-step.active .progress-step-label { color: var(--qs-brand-deep); font-weight: 600; }
.progress-step.done:not(.active) .progress-step-label { color: var(--qs-success); }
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
	background: var(--qs-success);
}

/* ===== Tab Content ===== */
.tab-content {
	display: flex;
	flex-direction: column;
	gap: 24rpx;
}

/* ===== Step Card ===== */
.step-card {
	padding: 32rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}
.step-card-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.step-kicker {
	letter-spacing: 4rpx;
	color: var(--vus-primary);
	font-weight: 600;
}
.step-hint {
	color: var(--vus-text-secondary);
	line-height: 1.6;
}
.step-hint-small {
	color: var(--vus-primary);
	line-height: 1.5;
}

/* ===== Sample Text ===== */
.sample-text-box {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.04) 0%, rgba(217, 164, 65, 0.06) 100%);
	border-radius: 16rpx;
	padding: 24rpx 28rpx;
	border-left: 6rpx solid var(--vus-accent);
}
.sample-text-content {
	color: var(--qs-brand-deep);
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
	color: var(--vus-accent);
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
.vsi-pending { background: var(--qs-brand); }
.vsi-success { background: var(--qs-success); }
.vsi-failed { background: var(--qs-danger); }
.voice-status-text {
	font-size: 28rpx;
	font-weight: 600;
}
.vs-pending { color: var(--qs-brand); }
.vs-success { color: var(--qs-success); }
.vs-failed { color: var(--qs-danger); }
.voice-error-text {
	color: var(--qs-danger);
}
.voice-play-sample {
	padding: 14rpx 24rpx;
	border-radius: 24rpx;
	background: var(--qs-action);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
	text-align: center;
}
.voice-play-sample-text {
	color: white;
	font-weight: 500;
}
.voice-pending-hint {
	color: var(--vus-primary);
	line-height: 1.5;
}
.reclone-btn-row {
	display: flex;
	justify-content: center;
}
.reclone-btn {
	padding: 14rpx 32rpx;
	border-radius: 24rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.2);
}

/* ===== Record / Upload ===== */
.record-btn-area {
	display: flex;
	justify-content: center;
	padding: 20rpx;
}
.record-btn {
	width: 180rpx;
	height: 180rpx;
	border-radius: 50%;
	background: var(--qs-action);
	display: flex;
	align-items: center;
	justify-content: center;
	box-shadow: 0 12rpx 32rpx rgba(138, 109, 59, 0.35);
	position: relative;
}
.record-btn-ring {
	position: absolute;
	top: -10rpx;
	left: -10rpx;
	right: -10rpx;
	bottom: -10rpx;
	border-radius: 50%;
	border: 3rpx solid rgba(138, 109, 59, 0.25);
}
.record-btn-core {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8rpx;
}

.record-text {
	color: #fff;
	font-weight: 600;
}
.upload-audio-area {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 12rpx;
	padding: 20rpx;
}
.upload-audio-or {
	color: var(--vus-primary);
}
.upload-audio-btn {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding: 14rpx 28rpx;
	border-radius: 24rpx;
	background: rgba(255, 255, 255, 0.9);
	border: 1rpx solid rgba(138, 109, 59, 0.15);
}

.upload-audio-text {
	color: var(--vus-accent);
	font-weight: 500;
}
.upload-audio-hint {
	color: var(--vus-primary);
}

/* ===== Preview / Upload Progress ===== */
.preview-card {
	padding: 24rpx 28rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}
.preview-hint {
	color: var(--vus-text-secondary);
}
.preview-btns {
	display: flex;
	gap: 12rpx;
}
.preview-btn {
	flex: 1;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
	padding: 14rpx 8rpx;
	border-radius: 16rpx;
	background: rgba(138, 109, 59, 0.06);
	border: 1rpx solid rgba(138, 109, 59, 0.15);
}
.preview-btn.play {
	background: linear-gradient(135deg, rgba(66, 103, 75, 0.12), rgba(66, 103, 75, 0.06));
	border-color: rgba(66, 103, 75, 0.3);
}
.preview-btn.play .preview-btn-icon,
.preview-btn.play .preview-btn-text { color: var(--qs-success); }
.preview-btn.redo {
	background: rgba(138, 75, 42, 0.06);
}
.preview-btn.redo .preview-btn-icon,
.preview-btn.redo .preview-btn-text { color: var(--vus-accent); }
.preview-btn.upload {
	background: linear-gradient(135deg, rgba(138, 109, 59, 0.18), rgba(138, 109, 59, 0.1));
}
.preview-btn.upload .preview-btn-icon,
.preview-btn.upload .preview-btn-text { color: var(--qs-brand-deep); }
.preview-btn-icon {
	font-size: 32rpx;
}
.preview-btn-text {
	font-weight: 600;
}

.record-progress-card {
	padding: 24rpx 28rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}
.record-progress-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.record-progress-title {
	color: var(--qs-brand-deep);
	font-weight: 600;
}
.recording-pulse {
	width: 24rpx;
	height: 24rpx;
	border-radius: 50%;
	background: var(--qs-danger);
	animation: recPulse 1s ease-in-out infinite;
}
@keyframes recPulse {
	0%, 100% { opacity: 0.4; transform: scale(0.8); }
	50% { opacity: 1; transform: scale(1.2); }
}
.progress-bar {
	height: 12rpx;
	background: rgba(0, 0, 0, 0.06);
	border-radius: 6rpx;
	overflow: hidden;
}
.progress-fill {
	height: 100%;
	border-radius: 6rpx;
	transition: width 0.3s ease;
}
.progress-fill.yellow {
	background: linear-gradient(90deg, var(--qs-brand), #ffc53d);
}
.progress-fill.green {
	background: var(--qs-success);
}
.progress-info {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.progress-time {
	color: var(--qs-brand-deep);
	font-weight: 600;
}
.progress-hint {
	color: var(--qs-brand);
}
.progress-hint.green {
	color: var(--qs-success);
}
.stop-btn {
	padding: 14rpx;
	border-radius: 24rpx;
	background: rgba(255, 77, 79, 0.08);
	border: 1rpx solid rgba(255, 77, 79, 0.2);
	text-align: center;
}
.stop-btn text {
	color: var(--qs-danger);
	font-weight: 600;
}

.uploading-card {
	padding: 40rpx 28rpx;
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16rpx;
}
.uploading-spinner {
	width: 56rpx;
	height: 56rpx;
	border: 4rpx solid rgba(138, 109, 59, 0.15);
	border-top-color: var(--vus-primary);
	border-radius: 50%;
	animation: spinUpload 0.8s linear infinite;
}
@keyframes spinUpload {
	from { transform: rotate(0deg); }
	to { transform: rotate(360deg); }
}
.uploading-text {
	color: var(--vus-text-secondary);
}

/* ===== Skill / Quiz ===== */
.skill-textarea {
	width: 100%;
	min-height: 240rpx;
	padding: 20rpx;
	border-radius: 16rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.15);
	background: rgba(255, 255, 255, 0.8);
	font-size: 26rpx;
	line-height: 1.7;
	color: var(--vus-text-title);
	box-sizing: border-box;
}
.skill-preview {
	width: 100%;
	padding: 20rpx;
	border-radius: 16rpx;
	border: 1rpx solid rgba(138, 109, 59, 0.12);
	background: rgba(255, 255, 255, 0.6);
	line-height: 1.7;
	color: var(--vus-text-title);
	box-sizing: border-box;
	white-space: pre-wrap;
}
.greeting-textarea {
	min-height: 132rpx;
}
.qs-button {
	height: 80rpx;
	border-radius: 14rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	background: linear-gradient(135deg, #7b5636, #5a3e26);
}
.qs-button text {
	color: #fff;
	font-weight: 600;
}
.qs-button.disabled {
	opacity: 0.4;
	pointer-events: none;
}
.regen-btn {
	padding: 8rpx 20rpx;
	border-radius: 24rpx;
	background: rgba(138, 75, 42, 0.08);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
}
.skill-action-btns {
	display: flex;
	gap: 12rpx;
}
.regen-btn text {
	color: var(--vus-accent);
	font-weight: 500;
}
.quiz-card {
	padding: 28rpx 30rpx;
	display: flex;
	flex-direction: column;
	gap: 20rpx;
}
.quiz-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.quiz-progress-text {
	color: var(--vus-primary);
	font-weight: 500;
}
.quiz-progress-bar {
	height: 8rpx;
	background: rgba(0, 0, 0, 0.06);
	border-radius: 4rpx;
	overflow: hidden;
}
.quiz-progress-fill {
	height: 100%;
	background: linear-gradient(90deg, var(--vus-primary), #a86432);
	border-radius: 4rpx;
	transition: width 0.3s ease;
}
.quiz-intro {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 109, 59, 0.06);
	border: 1rpx solid rgba(138, 109, 59, 0.12);
}
.quiz-intro-text {
	color: var(--qs-brand-deep);
	line-height: 1.6;
	font-weight: 600;
}
.quiz-intro-tip {
	color: var(--vus-primary);
	line-height: 1.6;
}
.quiz-question-area {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}
.quiz-question-meta {
	display: flex;
	align-items: center;
	gap: 14rpx;
}
.quiz-question-num {
	width: 56rpx;
	height: 56rpx;
	border-radius: 50%;
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
	color: #fff;
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}
.quiz-question-cat {
	color: var(--vus-primary);
	font-weight: 500;
}
.quiz-question-title {
	flex: 1;
	color: var(--qs-brand-deep);
	line-height: 1.5;
}
.quiz-options {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}
.quiz-option {
	padding: 18rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(255, 255, 255, 0.7);
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	transition: all 0.2s;
}
.quiz-option.active {
	background: linear-gradient(135deg, rgba(138, 75, 42, 0.12), rgba(138, 75, 42, 0.06));
	border-color: var(--vus-accent);
}
.quiz-input {
	width: 100%;
	min-height: 120rpx;
	padding: 18rpx 20rpx;
	border-radius: 16rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.15);
	background: rgba(255, 255, 255, 0.8);
	font-size: 26rpx;
	line-height: 1.6;
	color: var(--vus-text-title);
	box-sizing: border-box;
}
.quiz-nav {
	display: flex;
	gap: 12rpx;
}
.quiz-nav-btn {
	flex: 1;
	height: 76rpx;
	border-radius: 14rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.quiz-nav-btn text {
	font-weight: 600;
}
.quiz-nav-btn.prev {
	background: rgba(138, 109, 59, 0.08);
	border: 1rpx solid rgba(138, 109, 59, 0.15);
}
.quiz-nav-btn.prev text { color: var(--vus-accent); }
.quiz-nav-btn.next {
	background: linear-gradient(135deg, var(--vus-primary), var(--vus-primary-dark));
}
.quiz-nav-btn.next text { color: #fff; }
.quiz-nav-btn.submit {
	background: var(--qs-success);
}
.quiz-nav-btn.submit text { color: #fff; }
.quiz-nav-btn.disabled {
	opacity: 0.4;
	pointer-events: none;
}

/* ===== Permission ===== */
.step-title-wrap {
	display: flex;
	align-items: center;
	gap: 12rpx;
}
.step-title-bar { width: 5rpx; height: 32rpx; background: #9b4733; flex-shrink: 0; }
.step-title {
	font-family: "Songti SC", SimSun, serif;
	overflow-wrap: anywhere;
	font-size: 30rpx;
	font-weight: 700;
	color: var(--qs-brand-deep);
}
.step-tag {
	color: #c4ad8e;
	letter-spacing: 2rpx;
}

/* 分段控件（双选项） */
.seg-control {
	display: flex;
	gap: 6rpx;
	padding: 6rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.06);
	box-sizing: border-box;
}
.seg-item {
	flex: 1;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 16rpx 0;
	border-radius: 12rpx;
	color: var(--vus-text-secondary);
	box-sizing: border-box;
}
.seg-item.active {
	background: #fff;
	color: var(--vus-accent);
	font-weight: 600;
	box-shadow: 0 2rpx 8rpx rgba(95, 46, 24, 0.08);
}

/* 行式选项（多选项 / 开关行） */
.option-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}
.option-row {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx solid transparent;
	box-sizing: border-box;
}
.option-row.active {
	background: rgba(138, 75, 42, 0.08);
	border-color: var(--vus-accent);
}
.option-copy {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.option-title {
	color: var(--qs-brand-deep);
	font-weight: 600;
}
.option-desc {
	color: var(--vus-primary);
}
.option-check {
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
	border: 2rpx solid rgba(138, 75, 42, 0.25);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
	box-sizing: border-box;
}
.option-row.active .option-check {
	background: var(--vus-accent);
	border-color: var(--vus-accent);
}
.option-check-mark {
	color: #fff;
	font-size: 22rpx;
	font-weight: 700;
}
.share-selected-box {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx solid rgba(138, 75, 42, 0.1);
}
.share-selected-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.share-selected-title {
	color: var(--qs-brand-deep);
	font-weight: 500;
}
.share-selected-id {
	color: var(--vus-primary);
}
.share-selected-arrow {
	color: #c4ad8e;
}
.designated-box {
	margin-top: 4rpx;
}
.designated-empty {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx dashed rgba(138, 75, 42, 0.2);
}
.designated-empty-text {
	color: var(--vus-primary);
}
.designated-empty-arrow {
	color: #c4ad8e;
}
.designated-selected {
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx solid rgba(138, 75, 42, 0.1);
}
.designated-scroll {
	flex: 1;
}
.designated-chip-list {
	display: flex;
	gap: 12rpx;
}
.designated-chip {
	display: flex;
	align-items: center;
	gap: 8rpx;
	padding: 6rpx 14rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.08);
	flex-shrink: 0;
}
.designated-chip-avatar {
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
}
.designated-chip-name {
	color: var(--qs-brand-deep);
}
.designated-count {
	color: var(--vus-accent);
	font-weight: 600;
}
.entry-org-panel {
	margin-top: 4rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}
.entry-org-selected-box {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}
.entry-org-status {
	color: var(--vus-primary);
	padding: 12rpx;
	text-align: center;
}
.entry-org-list {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}
.entry-org-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
	padding: 20rpx 24rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx solid rgba(138, 75, 42, 0.1);
}
.entry-org-card.active {
	background: rgba(138, 75, 42, 0.08);
	border-color: var(--vus-accent);
}
.entry-org-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.entry-org-name {
	color: var(--qs-brand-deep);
	font-weight: 500;
}
.entry-org-role {
	color: var(--vus-primary);
}
.entry-org-check {
	width: 40rpx;
	height: 40rpx;
	border-radius: 50%;
	background: var(--vus-accent);
	color: #fff;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 24rpx;
	font-weight: 700;
}
.save-btn {
	margin-top: 8rpx;
}

/* ===== Share Picker ===== */
.share-picker-overlay {
	position: fixed;
	top: 0; left: 0; right: 0; bottom: 0;
	background: rgba(0, 0, 0, 0.4);
	z-index: 300;
	display: flex;
	align-items: center;
	justify-content: center;
}
.share-picker-dialog {
	width: 640rpx;
	max-height: 80vh;
	background: var(--vus-bg-card);
	border-radius: 28rpx;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
	padding: 28rpx;
}
.share-picker-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}
.share-picker-title {
	color: var(--qs-brand-deep);
	font-family: "Songti SC", SimSun, serif;
}
.share-picker-close {
	width: 52rpx;
	height: 52rpx;
	border-radius: 50%;
	background: rgba(95, 46, 24, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 34rpx;
	color: var(--qs-brand-deep);
}
.share-picker-subtitle {
	color: var(--vus-primary);
}
.share-picker-scroll {
	flex: 1;
	max-height: 50vh;
}
.share-picker-status {
	padding: 40rpx 20rpx;
	text-align: center;
	color: var(--vus-primary);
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
	gap: 12rpx;
	padding: 18rpx 20rpx;
	border-radius: 16rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 1rpx solid rgba(138, 75, 42, 0.1);
}
.share-option-card.active {
	background: rgba(138, 75, 42, 0.1);
	border: 2rpx solid var(--vus-accent);
}
.share-option-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}
.share-option-title {
	color: var(--qs-brand-deep);
	font-weight: 500;
}
.share-option-desc {
	color: var(--vus-primary);
}
.share-option-check {
	width: 36rpx;
	height: 36rpx;
	border-radius: 50%;
	background: var(--vus-accent);
	display: flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}
.share-option-check-icon {
	color: #fff;
	font-size: 22rpx;
	font-weight: 700;
	line-height: 1;
}
.share-picker-actions {
	display: flex;
	gap: 16rpx;
}
.share-picker-btn {
	flex: 1;
	height: 76rpx;
	border-radius: 14rpx;
	display: flex;
	align-items: center;
	justify-content: center;
}
.share-picker-btn.ghost {
	background: rgba(138, 75, 42, 0.06);
	border: 1rpx solid rgba(138, 75, 42, 0.15);
}
.share-picker-btn.ghost text { color: var(--vus-accent); font-weight: 600; }
.share-picker-btn.confirm {
	background: linear-gradient(135deg, #7b5636, #5a3e26);
}
.share-picker-btn.confirm text { color: #fff; font-weight: 600; }

/* #ifdef H5 */
@media screen and (min-width: 768px) {
	.avatar-detail-page {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 32px 40px;
		box-sizing: border-box;
	}

	.detail-content {
		width: 100%;
		max-width: 760px;
		margin-left: auto;
		margin-right: auto;
	}

	.share-picker-dialog {
		width: 100%;
		max-width: 640px;
		margin: 0 auto;
		border-radius: 16px;
	}
}
/* #endif */

.progress-step.active .progress-step-dot { box-shadow: 0 0 0 8rpx var(--qs-tint); }
.progress-line.filled { background: #b4c5b3; }
.progress-step:active, .voice-status-refresh:active, .upload-audio-btn:active { opacity: .78; }
.step-card { border: 1px solid var(--vus-hairline); }
.voice-play-sample, .reclone-btn { padding: 20rpx 28rpx; }


.permission-form .step-card { border: var(--qs-stroke); padding: 28rpx; }
.permission-form .step-title { font-family: var(--vus-font-serif); font-size: 32rpx; }
.permission-form .seg-control { background: var(--qs-tint); border-radius: 40rpx; padding: 6rpx; }
.permission-form .seg-item { border-radius: 36rpx; text-align: center; }
.permission-form .seg-item.active { background: var(--qs-action); color: white; }
.option-row { border: var(--qs-stroke); background: var(--qs-field); min-height: 84rpx; box-sizing: border-box; }
.option-row.active { background: #f8eddf; border-color: #b17b54; }
.option-copy { min-width: 0; overflow-wrap: anywhere; }
.option-check { flex-shrink: 0; }
.permission-form .option-list + .entry-org-panel { padding-top: 14rpx; }
@media (orientation: landscape) and (max-height: 540px) {
	.detail-content { max-width: 720px; margin: 0 auto; gap: 12px; }
	.hero-shell .hero-panel { padding: 12px 16px; }
	.hero-top { gap: 14px; padding-right: 60px; }
	.hero-avatar { width: 52px; height: 52px; border-width: 2px; }
	.hero-copy { gap: 4px; }
	.hero-kicker { display: none; }
	.hero-name { font-size: 18px; }
	.hero-tag, .hero-target { font-size: 12px; }
	.hero-share-btn { top: 10px; right: 12px; width: 40px; height: 40px; }
	.hero-share-icon { width: 20px; height: 20px; }
	.permission-form .seg-item { padding: 8px 0; }
	.permission-form .seg-item text, .permission-form .step-hint-small { font-size: 13px; }
	.progress-panel, .permission-form .step-card { padding: 14px; gap: 10px; }
	.progress-step-dot { width: 32px; height: 32px; }
	.permission-form .step-title { font-size: 17px; }
	.option-row { min-height: 46px; padding: 10px 14px; }
	.option-list { gap: 8px; }
	.option-title, .option-desc, .step-hint-small, .progress-step-label { font-size: 13px; }
}

.share-picker-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
.skill-textarea, .quiz-input { background: var(--qs-field); border: var(--qs-stroke); border-radius: var(--qs-field-round); color: var(--vus-text-title); box-sizing: border-box; }
.skill-textarea:focus-within, .quiz-input:focus-within { border-color: #ad774c; box-shadow: 0 0 0 2px rgba(138,75,42,.08); }
.share-picker-title { color: var(--qs-brand-deep); font-family: var(--vus-font-serif); font-weight: 700; overflow-wrap: anywhere; }
.share-picker-scroll { min-height: 0; }
@media (orientation: landscape) and (max-height: 540px) {
	.share-picker-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
	.skill-textarea, .quiz-input { font-size: 15px; padding: 10px 12px; border-radius: 9px; }
	.share-picker-title { font-size: 17px; }
	.share-picker-scroll { padding: 12px 16px; }
}
.avatar-detail-page .detail-content { max-width:760px; margin:auto; }
.step-card .step-title { font-family:var(--vus-font-serif); color:var(--qs-brand-deep); }
.step-card { box-shadow:none; border:var(--qs-stroke); padding:18px; gap:14px; }
.progress-panel { background:linear-gradient(115deg,#fffaf4,#f5ead8); }
.quiz-option, .entry-org-card, .share-selected-box { border-radius:12px; border:var(--qs-stroke); }
.option-row.active { box-shadow:inset 3px 0 #9b5733; }
.skill-textarea { line-height:1.8; }
@media(min-width:768px){ .visibility-options {display:grid;grid-template-columns:repeat(3,1fr)} .visibility-options .option-row {align-items:flex-start;padding:14px;} .save-btn { min-width:240px; align-self:center; } }
</style>
