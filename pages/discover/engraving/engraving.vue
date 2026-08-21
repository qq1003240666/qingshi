<template>
	<view class="engraving-page">
		<view class="engraving-stage">
			<view
				class="engraving-board"
				:style="boardStyle"
				@touchstart="handleTouchStart"
				@touchmove="handleTouchMove"
				@touchend="handleTouchEnd"
				@mousedown="handleMouseStart"
				@mousemove="handleMouseMove"
				@mouseup="handleMouseEnd"
				@mouseleave="handleMouseEnd"
			>
				<!-- 星空背景：独立DOM星星，GPU合成动画，拖动不卡 -->
				<StarryBackground :visible="canvasStyleId === 'starry'" />

				<view
					v-for="item in backgroundEngravingList"
					:key="item.image_id"
					class="engraving-item engraving-background-item"
					:class="[`engraving-style-${item.style}`]"
					:style="item.styleObject"
				>
					<image class="engraving-item-image" :src="item.image_url" mode="aspectFill"></image>
				</view>

				<view
					v-for="item in normalEngravingList"
					:key="item.image_id"
					class="engraving-item"
					:class="[`engraving-style-${item.style}`]"
					:style="item.styleObject"
					@click.stop="openImageActionPanel(item)"
				>
					<image class="engraving-item-image" :src="item.image_url" mode="aspectFill"></image>
					<view v-if="!hideImageAuthorInfo" class="engraving-item-meta">
						<text class="engraving-item-name">{{ item.uploader_name || item.uid || '未命名' }}</text>
						<text class="engraving-item-coord">{{ item.worldX }}, {{ item.worldY }}</text>
						<text class="engraving-item-time">{{ formatEngravingTime(item.created_at) }}</text>
					</view>
				</view>

				<view
					v-for="line in connectionLines"
					:key="line.key"
					class="engraving-line"
					:style="{
						left: line.sx + 'px',
						top: line.top + 'px',
						width: line.dist + 'px',
						transform: `rotate(${line.angle}deg)`
					}"
				>
					<view v-if="line.showStartDot" class="engraving-line-dot start"></view>
					<view class="engraving-line-body"></view>
					<view v-if="line.showEndDot" class="engraving-line-dot end"></view>
				</view>

				<view v-if="!loading && !visibleEngravingList.length" class="board-empty-card">
					<text class="board-empty-title">当前视口暂无雕刻内容</text>
					<text class="board-empty-desc">可以上传图片进行雕刻,我们将永久为您保留雕刻数据。</text>
				</view>

				<view
					v-if="pendingUpload.visible"
					class="pending-upload-card"
					:class="[`engraving-style-${pendingUpload.style}`, { 'pending-background-card': isPendingBackground }]"
					:style="pendingUploadStyle"
					@touchstart.stop="handlePendingStart"
					@touchmove.stop="handlePendingMove"
					@touchend.stop="handlePendingEnd"
					@mousedown.stop="handlePendingStart"
					@mousemove.stop="handlePendingMove"
					@mouseup.stop="handlePendingEnd"
					@mouseleave.stop="handlePendingEnd"
				>
					<image class="pending-upload-image" :src="pendingUpload.localPath" mode="aspectFill"></image>
					<view v-if="isPendingBackground" class="background-split-overlay">
						<view v-for="line in backgroundPreviewLines" :key="line.key" class="background-split-line" :class="line.type" :style="line.style"></view>
					</view>
					<view class="pending-upload-badge">{{ pendingUploadBadgeText }}</view>
				</view>
			</view>

			<view class="top-zoom-group">
				<button class="control-btn light" @click="zoomIn">+</button>
				<button class="control-btn light" @click="zoomOut">-</button>
				<view class="style-switch-btn" @click="openSharePopup">
					<uni-icons type="redo" size="22" color="#7b5636"></uni-icons>
				</view>
				<view class="style-switch-btn" @click="openCanvasStylePopup">
					<uni-icons type="color-filled" size="22" color="#7b5636"></uni-icons>
				</view>
				<view class="style-switch-btn" :class="{ active: hideImageAuthorInfo }" @click="toggleImageAuthorInfo">
					<uni-icons type="eye" size="22" :color="hideImageAuthorInfo ? '#9a7d63' : '#7b5636'"></uni-icons>
				</view>
			</view>

			<view v-if="pendingUpload.visible" class="pending-config-panel qs-panel">
				<view class="pending-config-section">
					<view class="slider-title-row">
						<text class="pending-config-title">显示大小</text>
						<text class="slider-value">{{ pendingUpload.width }}px<template v-if="isPendingBackground"> × {{ pendingUpload.height }}px</template> · {{ minUploadImageWidth }}px - {{ maxUploadImageWidth }}px</text>
					</view>
					<slider class="width-slider" :value="pendingUpload.width" :min="minUploadImageWidth" :max="maxUploadImageWidth" :step="10" @change="handlePendingWidthChange" @touchstart.stop @mousedown.stop />
				</view>

				<view v-if="isPendingBackground" class="pending-config-section">
					<text class="pending-config-title">自动分割</text>
					<view class="background-auto-split-card">
						<text class="background-auto-split-main">{{ pendingUpload.backgroundSplitCols }}列 × {{ pendingUpload.backgroundSplitRows }}行</text>
						<text class="background-auto-split-sub">{{ pendingUpload.mode === 'background-edit' ? '调整时分割不可修改' : `单块不超过 ${backgroundTileMaxSize}px` }}</text>
					</view>
				</view>

				<view v-if="!isPendingBackground" class="pending-config-section">
					<text class="pending-config-title">关联设置</text>
					<view class="relation-option-list">
						<view class="relation-option-item" :class="{ active: pendingUpload.linkCareer }" @click="openCareerPicker">
							<text class="relation-option-text">关联个人生涯</text>
							<uni-icons v-if="pendingUpload.linkCareer" type="checkmarkempty" size="18" color="#16a34a"></uni-icons>
						</view>
						<view class="relation-option-item" :class="{ active: pendingUpload.linkExperience }" @click="openExperiencePicker">
							<text class="relation-option-text">关联个人事件</text>
							<uni-icons v-if="pendingUpload.linkExperience" type="checkmarkempty" size="18" color="#2563eb"></uni-icons>
						</view>
						<view class="relation-option-item" :class="{ active: pendingUpload.linkOrgCareer }" @click="openOrgCareerPicker">
							<text class="relation-option-text">关联组织生涯</text>
							<uni-icons v-if="pendingUpload.linkOrgCareer" type="checkmarkempty" size="18" color="#8a6d3b"></uni-icons>
						</view>
						<view class="relation-option-item" :class="{ active: pendingUpload.linkOrgEvent }" @click="openOrgEventPicker">
							<text class="relation-option-text">关联组织事件</text>
							<uni-icons v-if="pendingUpload.linkOrgEvent" type="checkmarkempty" size="18" color="#d97706"></uni-icons>
						</view>
						<view class="relation-option-item" :class="{ active: Boolean(pendingUpload.linkedHomepageId) }" @click="openHomepagePicker">
							<text class="relation-option-text">管理主页</text>
							<uni-icons v-if="pendingUpload.linkedHomepageId" type="checkmarkempty" size="18" color="#A67C52"></uni-icons>
						</view>
					</view>
					<!-- 个人关联卡片 -->
					<view v-if="pendingUpload.relatedUserName" class="linked-user-card">
						<image class="linked-user-avatar" :src="pendingUpload.relatedUserAvatar || defaultAvatar" mode="aspectFill"></image>
						<view class="linked-user-copy">
							<text class="linked-user-label">{{ pendingUpload.linkExperience ? '已关联个人事件' : '已关联个人生涯' }}</text>
							<text class="linked-user-name">{{ pendingUpload.relatedUserName }}</text>
							<text v-if="pendingUpload.linkExperience && pendingUpload.relatedEventTitle" class="linked-user-extra">{{ pendingUpload.relatedEventTitle }}</text>
							<text v-else-if="pendingUpload.linkCareer" class="linked-user-extra">{{ pendingUpload.relatedCareerMode === 'selected' ? (pendingUpload.relatedCareerShareTitle || '指定分享') : '全部生涯' }}</text>
						</view>
						<view class="linked-user-clear" @click="clearRelationSelection">清除</view>
					</view>
					<!-- 组织关联卡片 -->
					<view v-if="pendingUpload.relatedOrgName" class="linked-user-card linked-org-card">
						<view class="linked-home-icon">
							<uni-icons type="flag-filled" size="20" color="#8a6d3b"></uni-icons>
						</view>
						<view class="linked-user-copy">
							<text class="linked-user-label">{{ pendingUpload.linkOrgEvent ? '已关联组织事件' : '已关联组织生涯' }}</text>
							<text class="linked-user-name">{{ pendingUpload.relatedOrgName }}</text>
							<text v-if="pendingUpload.linkOrgEvent && pendingUpload.relatedOrgEventTitle" class="linked-user-extra">{{ pendingUpload.relatedOrgEventTitle }}</text>
							<text v-else-if="pendingUpload.linkOrgCareer" class="linked-user-extra">{{ pendingUpload.relatedOrgCareerMode === 'selected' ? (pendingUpload.relatedOrgCareerShareTitle || '指定分享') : '全部生涯' }}</text>
						</view>
						<view class="linked-user-clear" @click="clearOrgRelationSelection">清除</view>
					</view>
					<view v-if="pendingUpload.linkedHomepageId" class="linked-user-card linked-home-card">
						<view class="linked-home-icon">
							<uni-icons type="home-filled" size="20" color="#A67C52"></uni-icons>
						</view>
						<view class="linked-user-copy">
							<text class="linked-user-label">已关联个人主页</text>
							<text class="linked-user-name">{{ pendingUpload.linkedHomepageTitle || '未命名主页' }}</text>
							<text class="linked-user-extra">点击图片时跳转到该主页</text>
						</view>
						<view class="linked-user-clear" @click="clearLinkedHomepage">清除</view>
					</view>
				</view>

				<view v-if="!isPendingBackground" class="pending-config-section">
					<text class="pending-config-title">图片样式</text>
					<view class="frame-style-list bottom-frame-style-list">
						<view v-for="item in frameStyleOptions" :key="item.value" class="frame-style-item" :class="{ active: pendingUpload.style === item.value }" @click="selectPendingStyle(item.value)">
							<view class="frame-style-preview" :class="[`preview-${item.value}`]">
								<view class="frame-style-preview-inner"></view>
							</view>
							<text class="frame-style-text">{{ item.label }}</text>
						</view>
					</view>
				</view>

				<view class="pending-config-actions">
					<button class="pending-config-btn confirm" :disabled="saving" @click="confirmPendingUpload">{{ saving ? '保存中' : pendingConfirmText }}</button>
					<button class="pending-config-btn ghost" @click="cancelPendingUpload">{{ pendingCancelText }}</button>
				</view>
			</view>
		</view>

		<view class="bottom-toolbar">
			<view class="floating-info-card bottom-info-card qs-panel">
				<text class="floating-info-label">当前坐标</text>
				<view class="coordinate-input-row">
					<view class="coordinate-input-item">
						<text class="coordinate-prefix">X</text>
						<input v-model="inputShowX" class="coordinate-input" type="text" @blur="handleCoordinateBlur" />
					</view>
					<view class="coordinate-input-item">
						<text class="coordinate-prefix">Y</text>
						<input v-model="inputShowY" class="coordinate-input" type="text" @blur="handleCoordinateBlur" />
					</view>
				</view>
				<text class="floating-info-meta">缩放 {{ scalePercent }}% · {{ loading ? '加载中...' : `已加载 ${visibleEngravingList.length} 条` }}</text>
			</view>

			<view class="floating-control-group bottom-control-group">
				<button class="control-btn accent" :disabled="uploading" @click="handleUploadImage">{{ uploading ? '上传中' : '上传图片' }}</button>
				<button class="control-btn jump" @click="openQuickLocatePopup">快速跳转</button>
			</view>
		</view>

		<user-picker-popup
			v-model:visible="userPickerVisible"
			:title="userPickerTitle"
			include-mode="all"
			:single-select="true"
			:selected-uids="pickerSelectedUids"
			:blocked-uids="relationUserBlockedUids"
			@confirm="handleUserPickerConfirm"
		/>

		<uni-popup ref="eventPickerPopupRef" type="bottom" :mask-click="true">
			<view class="event-picker-panel">
				<view class="event-picker-header">
					<view>
						<text class="event-picker-title">选择关联事迹</text>
						<text class="event-picker-subtitle">先选择人物，再从他可关联的事迹中选择一条</text>
					</view>
					<view class="event-picker-close" @click="closeEventPickerPopup">
						<uni-icons type="close" size="18" color="#64748b"></uni-icons>
					</view>
				</view>
				<scroll-view scroll-y class="event-picker-scroll">
					<view v-if="eventPickerLoading" class="event-picker-empty">正在加载可关联事迹...</view>
					<view v-else-if="!eventOptions.length" class="event-picker-empty">当前用户暂无可关联事迹</view>
					<view v-else class="event-picker-list">
						<view v-for="item in eventOptions" :key="item.event_id" class="event-picker-item" @click="selectExperienceEvent(item)">
							<view class="event-picker-main">
								<text class="event-picker-name">{{ item.title || '无标题事迹' }}</text>
								<text class="event-picker-time">{{ item.start_date || item.date || '无时间' }}</text>
							</view>
							<uni-icons v-if="pendingUpload.relatedEvent === item.event_id" type="checkmarkempty" size="18" color="#2563eb"></uni-icons>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<view v-if="careerLinkModePopupVisible" class="career-link-popup-overlay" @click="closeCareerLinkModePopup">
			<view class="career-link-popup-dialog" @click.stop>
				<view class="career-link-popup-header">
					<text class="career-link-popup-title">选择生涯关联方式</text>
					<view class="career-link-popup-close" @click="closeCareerLinkModePopup">x</view>
				</view>
				<text class="career-link-popup-subtitle">为 {{ pendingCareerRelationUserName || '所选用户' }} 选择要关联的生涯可见范围</text>

				<view class="career-link-option-list">
					<view class="career-link-option-card" :class="{ active: selectedCareerLinkMode === 'all' }" @click="selectCareerLinkMode('all')">
						<view class="career-link-option-main">
							<text class="career-link-option-title">全部生涯</text>
							<text class="career-link-option-desc">关联该用户的完整生涯</text>
						</view>
						<uni-icons v-if="selectedCareerLinkMode === 'all'" type="checkmarkempty" size="20" color="#8a6d3b"></uni-icons>
					</view>

					<view class="career-link-share-panel">
						<text class="career-link-share-label">可分享生涯</text>
						<view v-if="careerLinkShareLoading" class="career-link-share-status">加载中...</view>
						<view v-else-if="!careerLinkShareList.length" class="career-link-share-status">当前没有可选分享，仍可使用“全部生涯”</view>
						<view v-else class="career-link-share-list">
							<view
								v-for="item in careerLinkShareList"
								:key="item.share_id"
								class="career-link-option-card share"
								:class="{ active: selectedCareerLinkMode === 'selected' && selectedCareerLinkShareId === String(item.share_id || '').trim() }"
								@click="selectCareerLinkShare(item)"
							>
								<view class="career-link-option-main">
									<text class="career-link-option-title">{{ item.title || '未命名分享' }}</text>
									<text class="career-link-option-desc">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
								</view>
								<uni-icons v-if="selectedCareerLinkMode === 'selected' && selectedCareerLinkShareId === String(item.share_id || '').trim()" type="checkmarkempty" size="20" color="#8a6d3b"></uni-icons>
							</view>
						</view>
					</view>
				</view>

				<view class="career-link-popup-actions">
					<button class="pending-config-btn ghost" @click="closeCareerLinkModePopup">取消</button>
					<button class="pending-config-btn confirm" :disabled="careerLinkShareLoading" @click="confirmCareerLinkMode">确定关联</button>
				</view>
			</view>
		</view>

		<!-- 主页选择器：选择要关联的已发布个人主页 -->
		<uni-popup ref="homepagePickerPopupRef" type="bottom" :mask-click="true">
			<view class="event-picker-panel homepage-picker-panel">
				<view class="event-picker-header">
					<view>
						<text class="event-picker-title">关联个人主页</text>
						<text class="event-picker-subtitle">选择一张已发布的主页，图片点击时跳转过去</text>
					</view>
					<view class="event-picker-close" @click="closeHomepagePicker">
						<uni-icons type="close" size="18" color="#64748b"></uni-icons>
					</view>
				</view>
				<scroll-view scroll-y class="event-picker-scroll">
					<view v-if="homepagePickerLoading" class="event-picker-empty">正在加载我的主页...</view>
					<view v-else-if="!homepagePickerList.length" class="event-picker-empty">
						<text>暂无已发布的个人主页</text>
						<text style="margin-top:6px;font-size:12px;color:#9C8B78">
							只有审核通过（状态 active）的主页才能被关联；草稿、审核中、被驳回的不会显示
						</text>
					</view>
					<view v-else class="event-picker-list">
						<view
							v-for="item in homepagePickerList"
							:key="item.homepage_id"
							class="event-picker-item"
							@click="selectHomepageItem(item)"
						>
							<view class="event-picker-main">
								<text class="event-picker-name">{{ item.title || '未命名个人主页' }}</text>
								<text class="event-picker-time">
									{{ item.description || '暂无描述' }}
								</text>
							</view>
							<uni-icons
								v-if="pendingUpload.linkedHomepageId === String(item.homepage_id || '').trim()"
								type="checkmarkempty"
								size="18"
								color="#A67C52"
							></uni-icons>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<!-- 组织选择器：选择要关联的组织 -->
		<uni-popup ref="orgPickerPopupRef" type="bottom" :mask-click="true">
			<view class="event-picker-panel">
				<view class="event-picker-header">
					<view>
						<text class="event-picker-title">{{ orgPickerTitle }}</text>
						<text class="event-picker-subtitle">选择你要关联的组织</text>
					</view>
					<view class="event-picker-close" @click="closeOrgPicker">
						<uni-icons type="close" size="18" color="#64748b"></uni-icons>
					</view>
				</view>
				<scroll-view scroll-y class="event-picker-scroll">
					<view v-if="orgPickerLoading" class="event-picker-empty">正在加载可管理组织...</view>
					<view v-else-if="!orgPickerList.length" class="event-picker-empty">暂无可管理的组织</view>
					<view v-else class="event-picker-list">
						<view
							v-for="item in orgPickerList"
							:key="item.org_id"
							class="event-picker-item"
							@click="selectOrgItem(item)"
						>
							<view class="event-picker-main">
								<text class="event-picker-name">{{ item.org_name || '未命名组织' }}</text>
								<text class="event-picker-time">{{ item.role_title || '成员' }}</text>
							</view>
							<uni-icons
								v-if="pendingUpload.relatedOrgId === String(item.org_id || '').trim()"
								type="checkmarkempty"
								size="18"
								color="#8a6d3b"
							></uni-icons>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<!-- 组织事件选择器 -->
		<uni-popup ref="orgEventPickerPopupRef" type="bottom" :mask-click="true">
			<view class="event-picker-panel">
				<view class="event-picker-header">
					<view>
						<text class="event-picker-title">选择关联组织事件</text>
						<text class="event-picker-subtitle">从 {{ pendingOrgRelationOrgName || '所选组织' }} 的事件中选择一条</text>
					</view>
					<view class="event-picker-close" @click="closeOrgEventPickerPopup">
						<uni-icons type="close" size="18" color="#64748b"></uni-icons>
					</view>
				</view>
				<scroll-view scroll-y class="event-picker-scroll">
					<view v-if="orgEventPickerLoading" class="event-picker-empty">正在加载组织事件...</view>
					<view v-else-if="!orgEventOptions.length" class="event-picker-empty">当前组织暂无可关联事件</view>
					<view v-else class="event-picker-list">
						<view v-for="item in orgEventOptions" :key="item.event_id" class="event-picker-item" @click="selectOrgEventItem(item)">
							<view class="event-picker-main">
								<text class="event-picker-name">{{ item.title || '无标题事件' }}</text>
								<text class="event-picker-time">{{ item.start_date || item.date || '无时间' }}</text>
							</view>
							<uni-icons v-if="pendingUpload.relatedOrgEventId === item.event_id" type="checkmarkempty" size="18" color="#d97706"></uni-icons>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<!-- 组织生涯关联方式选择 -->
		<view v-if="orgCareerLinkModePopupVisible" class="career-link-popup-overlay" @click="closeOrgCareerLinkModePopup">
			<view class="career-link-popup-dialog" @click.stop>
				<view class="career-link-popup-header">
					<text class="career-link-popup-title">选择组织生涯关联方式</text>
					<view class="career-link-popup-close" @click="closeOrgCareerLinkModePopup">x</view>
				</view>
				<text class="career-link-popup-subtitle">为 {{ pendingOrgCareerRelationOrgName || '所选组织' }} 选择要关联的生涯可见范围</text>

				<view class="career-link-option-list">
					<view class="career-link-option-card" :class="{ active: selectedOrgCareerLinkMode === 'all' }" @click="selectOrgCareerLinkMode('all')">
						<view class="career-link-option-main">
							<text class="career-link-option-title">全部生涯</text>
							<text class="career-link-option-desc">关联该组织的完整生涯</text>
						</view>
						<uni-icons v-if="selectedOrgCareerLinkMode === 'all'" type="checkmarkempty" size="20" color="#8a6d3b"></uni-icons>
					</view>

					<view class="career-link-share-panel">
						<text class="career-link-share-label">可分享生涯</text>
						<view v-if="orgCareerLinkShareLoading" class="career-link-share-status">加载中...</view>
						<view v-else-if="!orgCareerLinkShareList.length" class="career-link-share-status">当前没有可选分享，仍可使用"全部生涯"</view>
						<view v-else class="career-link-share-list">
							<view
								v-for="item in orgCareerLinkShareList"
								:key="item.share_id"
								class="career-link-option-card share"
								:class="{ active: selectedOrgCareerLinkMode === 'selected' && selectedOrgCareerLinkShareId === String(item.share_id || '').trim() }"
								@click="selectOrgCareerLinkShare(item)"
							>
								<view class="career-link-option-main">
									<text class="career-link-option-title">{{ item.title || '未命名分享' }}</text>
									<text class="career-link-option-desc">{{ (item.event_ids && item.event_ids.length) || 0 }} 个事件</text>
								</view>
								<uni-icons v-if="selectedOrgCareerLinkMode === 'selected' && selectedOrgCareerLinkShareId === String(item.share_id || '').trim()" type="checkmarkempty" size="20" color="#8a6d3b"></uni-icons>
							</view>
						</view>
					</view>
				</view>

				<view class="career-link-popup-actions">
					<button class="pending-config-btn ghost" @click="closeOrgCareerLinkModePopup">取消</button>
					<button class="pending-config-btn confirm" :disabled="orgCareerLinkShareLoading" @click="confirmOrgCareerLinkMode">确定关联</button>
				</view>
			</view>
		</view>

		<uni-popup ref="imageActionPopupRef" type="bottom" :mask-click="true" :safeArea="false">
			<view class="image-action-panel">
				<view class="image-action-head">
					<text class="image-action-title">图片操作</text>
					<view class="image-action-close" @click="closeImageActionPanel">
						<uni-icons type="close" size="18" color="#8b7765"></uni-icons>
					</view>
				</view>
				<view class="image-action-preview">
					<image class="image-action-preview-img" :src="activeImageItem?.image_url" mode="aspectFill"></image>
					<view class="image-action-preview-info">
						<view class="image-action-preview-user">
							<image class="image-action-preview-avatar" :src="activeImageUserAvatar" mode="aspectFill"></image>
							<text class="image-action-preview-name">{{ activeImageItem?.uploader_name || '未命名' }}</text>
						</view>
						<text class="image-action-preview-coord">坐标 ({{ activeImageItem?.worldX }}, {{ activeImageItem?.worldY }})</text>
						<text class="image-action-preview-time">{{ activeImageItem?.created_at || '暂无时间' }}</text>
					</view>
				</view>
				<view class="image-action-list">
					<view class="action-row" @click="viewImage">
						<uni-icons type="eye" size="18" color="#5d3d29"></uni-icons>
						<text>查看大图</text>
					</view>
					<view class="action-row" @click="handleConnectLine">
						<uni-icons type="minus" size="18" color="#5d3d29"></uni-icons>
						<text>添加连线</text>
					</view>
					<view v-if="hasRelatedEvent" class="action-row" @click="viewRelatedEvent">
						<uni-icons type="link" size="18" color="#2563eb"></uni-icons>
						<text>查看关联个人事件</text>
					</view>
					<view v-else-if="hasRelatedCareer" class="action-row" @click="viewRelatedCareer">
						<uni-icons type="person" size="18" color="#0f766e"></uni-icons>
						<text>查看关联个人生涯</text>
					</view>
					<view v-if="hasRelatedOrgEvent" class="action-row" @click="viewRelatedOrgEvent">
						<uni-icons type="flag-filled" size="18" color="#d97706"></uni-icons>
						<text>查看关联组织事件</text>
					</view>
					<view v-else-if="hasRelatedOrgCareer" class="action-row" @click="viewRelatedOrgCareer">
						<uni-icons type="flag-filled" size="18" color="#8a6d3b"></uni-icons>
						<text>查看关联组织生涯</text>
					</view>
					<view v-if="hasRelatedHomepage" class="action-row" @click="viewRelatedHomepage">
						<uni-icons type="home-filled" size="18" color="#A67C52"></uni-icons>
						<text>查看关联主页{{ activeImageItem?.link_homepage_title ? ` · ${activeImageItem.link_homepage_title}` : '' }}</text>
					</view>
					<view v-if="hasRelatedHomepage" class="action-row" @click="copyRelatedHomepageLink">
						<uni-icons type="paperclip" size="18" color="#8b7765"></uni-icons>
						<text>复制关联主页链接</text>
					</view>
					<view v-if="canDeleteCurrentImage" class="action-row" @click="startAdjustCurrentImage">
						<uni-icons type="compose" size="18" color="#0f766e"></uni-icons>
						<text>调整图片</text>
					</view>
					<view class="action-row" @click="openReportPopup">
						<uni-icons type="flag" size="18" color="#d97706"></uni-icons>
						<text>举报图片</text>
					</view>
					<view v-if="canDeleteCurrentImage" class="action-row danger" @click="deleteCurrentImage">
						<uni-icons type="trash" size="18" color="#dc2626"></uni-icons>
						<text>删除图片</text>
					</view>
				</view>
			</view>
		</uni-popup>

		<uni-popup ref="connectLinePopupRef" type="bottom" :mask-click="true" :safeArea="false">
			<view class="connect-line-panel">
				<view class="connect-line-head">
					<text class="connect-line-title">添加连线</text>
					<view class="connect-line-close" @click="closeConnectLinePopup">×</view>
				</view>

				<view class="connect-line-source">
					<image class="connect-line-source-img" :src="activeImageItem?.image_url" mode="aspectFill"></image>
					<view class="connect-line-source-info">
						<text class="connect-line-source-name">{{ activeImageItem?.uploader_name || '未命名' }}</text>
						<text class="connect-line-source-coord">({{ activeImageItem?.worldX }}, {{ activeImageItem?.worldY }})</text>
					</view>
				</view>

				<view class="connect-line-type-section">
					<text class="connect-line-section-label">连线类型</text>
					<scroll-view scroll-x class="connect-line-type-scroll">
						<view class="connect-line-type-list">
							<view
								v-for="item in connectLineTypeOptions"
								:key="item.value"
								class="connect-line-type-chip"
								:class="{ active: connectLineType === item.value }"
								@click="connectLineType = item.value"
							>{{ item.label }}</view>
						</view>
					</scroll-view>
				</view>

				<view class="connect-line-nearby">
					<text class="connect-line-section-label">附近图片</text>
					<view v-if="nearbyLoading" class="connect-line-empty">正在查找附近图片...</view>
					<view v-else-if="!nearbyImages.length" class="connect-line-empty">附近没有找到可连线的图片</view>
					<view v-else class="connect-line-list">
						<view v-for="item in nearbyImages" :key="item.image_id" class="connect-line-item">
							<image class="connect-line-item-img" :src="item.image_url" mode="aspectFill"></image>
							<view class="connect-line-item-info">
								<text class="connect-line-item-name">{{ item.uploader_name || '未命名' }}</text>
								<text class="connect-line-item-coord">({{ item.x }}, {{ item.y }})</text>
								<text v-if="isImageConnected(item.image_id)" class="connect-line-item-linked">已连线 · {{ getConnectedLineType(item.image_id) }}</text>
							</view>
							<view
								v-if="!isImageConnected(item.image_id)"
								class="connect-line-action connect"
								@click="handleConnectLineTo(item)"
							>连线</view>
							<view
								v-else
								class="connect-line-action cancel"
								@click="handleDeleteConnectLine(item)"
							>取消</view>
						</view>
					</view>
				</view>
			</view>
		</uni-popup>

		<uni-popup ref="reportPopupRef" type="center" :mask-click="true">
			<view class="report-modal">
				<text class="report-modal-title">举报图片</text>
				<picker mode="selector" :range="reportTypeOptions" range-key="label" :value="selectedReportTypeIndex" @change="handleReportTypeChange">
					<view class="report-picker-display">{{ reportTypeOptions[selectedReportTypeIndex]?.label || '请选择举报类型' }}</view>
				</picker>
				<textarea v-model="reportContent" class="report-textarea" maxlength="120" placeholder="补充举报原因（选填）"></textarea>
				<button class="report-submit-btn" @click="confirmReport">提交举报</button>
			</view>
		</uni-popup>

		<uni-popup ref="quickLocatePopupRef" type="center" :mask-click="true">
			<view class="quick-locate-modal">
				<scroll-view scroll-y class="quick-locate-scroll">
					<view class="quick-locate-header">
						<view>
							<text class="quick-locate-title">快速定位</text>
							<text class="quick-locate-subtitle">快速跳到专属坐标、预设专区，或你上传过的图片位置</text>
						</view>
						<view class="quick-locate-close" @click="closeQuickLocatePopup">
							<uni-icons type="close" size="18" color="#64748b"></uni-icons>
						</view>
					</view>

					<view class="quick-action-list">
						<button class="quick-action-card" @click="jumpToHomeCoord">
							<uni-icons type="home-filled" size="18" color="#1d4ed8"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">专属坐标</text>
								<text class="quick-action-desc">跳转到你的专属坐标 {{ homeCoordLabel }}</text>
							</view>
						</button>
						<button class="quick-action-card" @click="toggleClassicPositionPanel">
							<uni-icons type="help" size="18" color="#0f766e"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">预设专区</text>
								<text class="quick-action-desc">历史、墨宝、诗词等常用专区坐标</text>
							</view>
						</button>
						<view v-if="classicPositionPanelVisible" class="my-image-panel">
							<view v-for="item in classicPositionList" :key="item.key" class="my-image-card classic-position-card">
								<view class="classic-position-main">
									<view class="classic-position-title-wrap">
										<text class="classic-position-tag">专区</text>
										<text class="classic-position-title">{{ item.label }}</text>
									</view>
									<text class="classic-position-coord">X {{ item.x }} · Y {{ item.y }}</text>
								</view>
								<view class="my-image-actions classic-position-actions">
									<button class="my-image-action jump classic-position-jump" @click="jumpToClassicPosition(item)">跳转</button>
								</view>
							</view>
						</view>
						<button class="quick-action-card" @click="jumpToRandomPosition">
							<uni-icons type="loop" size="18" color="#9333ea"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">随机跳转</text>
								<text class="quick-action-desc">随机跳到画布中的一个位置</text>
							</view>
						</button>
						<button class="quick-action-card" @click="loadMyImages">
							<uni-icons type="image" size="18" color="#b45309"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">我上传的图片</text>
								<text class="quick-action-desc">展开查看并快速跳转到图片位置</text>
							</view>
						</button>
					</view>

					<view class="my-image-panel" v-if="myImagePanelVisible">
						<view v-if="myImageLoading" class="my-image-empty">正在加载你上传的图片...</view>
						<view v-else-if="myImageLoaded && !myImageList.length" class="my-image-empty">暂时还没有找到你上传的图片</view>
						<view v-else>
							<view v-for="item in myImageList" :key="item.image_id" class="my-image-card">
								<image class="my-image-thumb" :src="item.image_url" mode="aspectFill"></image>
								<view class="my-image-meta">
								<view class="my-image-copy">
									<view class="my-image-title-row">
										<text class="my-image-type-tag" :class="{ background: item.is_background }">{{ item.is_background ? '背景图' : '普通图片' }}</text>
										<text class="my-image-coord">X {{ item.worldX ?? item.x }} · Y {{ item.worldY ?? item.y }}</text>
									</view>
									<text class="my-image-time">{{ item.created_at || '无时间信息' }}</text>
								</view>
									<view class="my-image-actions compact-actions">
										<button class="my-image-action jump compact" @click="jumpToMyImage(item)">跳转</button>
										<view class="my-image-more-wrap">
											<button class="my-image-more-btn" @click.stop="toggleMyImageMoreMenu(item)">...</button>
											<view v-if="myImageMoreMenuId === getMyImageMenuKey(item)" class="my-image-more-menu" @click.stop>
												<view class="my-image-more-item" @click="handleMyImageMoreAdjust(item)">{{ item.is_background ? '调整背景' : '调整图片' }}</view>
												<view class="my-image-more-item danger" @click="handleMyImageMoreDelete(item)">{{ item.is_background ? '删除背景' : '删除图片' }}</view>
											</view>
										</view>
									</view>
								</view>
							</view>
						</view>
					</view>
				</scroll-view>
			</view>
		</uni-popup>

		<view v-if="canvasStyleSwitcherVisible" class="style-switcher-overlay" @click="closeCanvasStylePopup">
			<view class="style-switcher-dialog" @click.stop>
				<view class="style-switcher-header">
					<text class="style-switcher-title">画布样式</text>
					<view class="style-switcher-close" @click="closeCanvasStylePopup">x</view>
				</view>

				<view class="style-switcher-tabs">
					<view class="style-switcher-tab active">
						<text class="style-switcher-tab-text">画布</text>
					</view>
				</view>

				<view class="style-preset-list">
					<view
						v-for="preset in CANVAS_STYLE_PRESETS"
						:key="preset.id"
						class="style-preset-card"
						:class="{ active: preset.id === canvasStyleId }"
						@click="selectCanvasStyle(preset.id)"
					>
						<view class="preset-canvas-preview" :style="preset.canvas">
							<view class="preset-line" :style="{ background: preset.lineColor }"></view>
						</view>
						<view class="preset-info">
							<view class="preset-name-row">
								<text class="preset-name">{{ preset.name }}</text>
								<view v-if="preset.id === canvasStyleId" class="preset-active-tag">已选</view>
							</view>
						</view>
					</view>
				</view>
			</view>
		</view>

		<view v-if="sharePopupVisible" class="share-popup-overlay" @click="closeSharePopup">
			<view class="share-popup-dialog" @click.stop>
				<view class="share-popup-header">
					<text class="share-popup-title">分享当前位置</text>
					<view class="share-popup-close" @click="closeSharePopup">x</view>
				</view>
				<text class="share-popup-subtitle">扫码后会自动定位到当前画布中心附近。</text>
				<view class="share-popup-meta-card">
					<text class="share-popup-meta-text">中心坐标 X {{ shareCenterX }} · Y {{ shareCenterY }}</text>
					<text class="share-popup-meta-text">当前缩放 {{ scalePercent }}%</text>
				</view>
				<view v-if="sharePopupLoading" class="share-popup-loading">二维码生成中...</view>
				<image v-else-if="shareQrcodeBase64" class="share-popup-qrcode" :src="shareQrcodeBase64" mode="widthFix"></image>
				<view v-else class="share-popup-loading">二维码暂不可用</view>
			</view>
		</view>
		<canvas canvas-id="backgroundCropCanvas" id="backgroundCropCanvas" class="background-crop-canvas" :width="cropCanvasWidth" :height="cropCanvasHeight" :style="backgroundCropCanvasStyle"></canvas>
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'
import { onLoad, onUnload, onHide } from '@dcloudio/uni-app'
import { APP_CONFIG } from '@/config/app'
import { getCurrentUid, httpRequest } from '@/utils/request'
import { chooseLocalImagesForPreview, deleteUploadedOssFile, uploadFilesWithOss } from '@/utils/upload'
import { previewCachedImageUrls } from '@/utils/previewImageCache'
import { getCachedUser, getCachedUserList } from '@/utils/userCache'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import { CANVAS_STYLE_PRESETS } from '@/pages/relationshipTree/constants'
import StarryBackground from '@/components/tree-style-switcher/StarryBackground.vue'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

function getClientPlatform() {
	// #ifdef MP-WEIXIN
	return 'mp-weixin'
	// #endif
	// #ifdef MP-TOUTIAO
	return 'mp-toutiao'
	// #endif
	return 'mp-weixin'
}

const minScale = 0.3
const maxScale = 2.0
const zoomStep = 0.1
const boardPadding = 0
const boardSizeMultiplier = 11
const DRAG_THRESHOLD = 180
const defaultAvatar = '/static/base/profile.png'
const ENGRAVING_VIEWPORT_CACHE_KEY = 'discover_engraving_viewport'
// 旧独立存储 key（用于做一次性迁移，迁移后不再使用）
const LEGACY_ENGRAVING_CANVAS_STYLE_KEY = 'discover_engraving_canvas_style'
const LEGACY_ENGRAVING_HIDE_AUTHOR_KEY = 'discover_engraving_hide_author'
const ENGRAVING_CACHE_VERSION = 2
const frameStyleOptions = [
	{ label: '头像圆框', value: 'circle' },
	{ label: '小圆角', value: 'rounded' },
	{ label: '无边框', value: 'none' },
]
const backgroundMinUploadWidth = 500
const backgroundMaxUploadWidth = 1500
const backgroundTileMaxSize = 500
const lineVisualHeight = 12
const curveSegmentCount = 18

const windowWidth = ref(375)
const windowHeight = ref(667)
const canvasWidth = ref(375 * boardSizeMultiplier)
const canvasHeight = ref(667 * boardSizeMultiplier)
const offsetX = ref(0)
const offsetY = ref(0)
const scale = ref(1)
const showX = ref(0)
const showY = ref(0)
const dragState = ref(null)
const pinchState = ref(null)
const loading = ref(false)
const engravingList = ref([])
const uploading = ref(false)
const saving = ref(false)
const cropCanvasWidth = ref(300)
const cropCanvasHeight = ref(300)
const pendingDrag = ref(null)
const isAtBoundary = ref(false)
const lastRequestedShowX = ref(0)
const lastRequestedShowY = ref(0)
const VIEWPORT_REFRESH_THRESHOLD = 180
const userPickerVisible = ref(false)
const pickerMode = ref('career')
const selectedRelationUser = ref(null)
const pendingCareerRelationUser = ref(null)
const eventPickerPopupRef = ref(null)
const imageActionPopupRef = ref(null)
const connectLinePopupRef = ref(null)
const reportPopupRef = ref(null)
const quickLocatePopupRef = ref(null)
const nearbyImages = ref([])
const nearbyLoading = ref(false)
const connectLineType = ref('straight')
const connectLineTypeOptions = [
	{ label: '直线', value: 'straight' },
	{ label: '单曲线（上）', value: 'smooth_curve_up' },
	{ label: '单曲线（下）', value: 'smooth_curve_down' },
	{ label: 'S型曲线', value: 's_curve' },
	{ label: '折线（上）', value: 'polyline_up' },
	{ label: '折线（下）', value: 'polyline_down' },
]
const eventPickerLoading = ref(false)
const eventOptions = ref([])
const careerLinkModePopupVisible = ref(false)
const careerLinkShareLoading = ref(false)
const careerLinkShareList = ref([])
const selectedCareerLinkMode = ref('all')
const selectedCareerLinkShareId = ref('')
const selectedCareerLinkShareTitle = ref('')
// 主页选择器（关联主页到雕刻图片）
const homepagePickerPopupRef = ref(null)
const homepagePickerVisible = ref(false)
const homepagePickerLoading = ref(false)
const homepagePickerList = ref([])
// 组织选择器
const orgPickerPopupRef = ref(null)
const orgPickerLoading = ref(false)
const orgPickerList = ref([])
const orgPickerMode = ref('career') // 'career' | 'event'
const orgEventPickerPopupRef = ref(null)
const orgEventPickerLoading = ref(false)
const orgEventOptions = ref([])
const pendingOrgRelationOrgName = ref('')
const pendingOrgRelationOrgId = ref('')
// 组织生涯关联方式
const orgCareerLinkModePopupVisible = ref(false)
const orgCareerLinkShareLoading = ref(false)
const orgCareerLinkShareList = ref([])
const selectedOrgCareerLinkMode = ref('all')
const selectedOrgCareerLinkShareId = ref('')
const selectedOrgCareerLinkShareTitle = ref('')
const pendingOrgCareerRelationOrgName = ref('')
const activeImageItem = ref(null)
const selectedReportTypeIndex = ref(0)
const reportContent = ref('')
const reportTypeOptions = [
	{ label: '黄色不雅', value: 'porn' },
	{ label: '血腥暴力', value: 'violence' },
	{ label: '广告骚扰', value: 'advertisement' },
	{ label: '辱骂攻击', value: 'abuse' },
	{ label: '其他违规', value: 'other' },
]
const myImageList = ref([])
const myImageLoading = ref(false)
const myImageLoaded = ref(false)
const myImagePanelVisible = ref(false)
const myImageMoreMenuId = ref('')
const classicPositionPanelVisible = ref(false)
const canvasStyleId = ref((CANVAS_STYLE_PRESETS[0] || {}).id || 'classic')

const hideImageAuthorInfo = ref(false)
const canvasStyleSwitcherVisible = ref(false)
const sharePopupVisible = ref(false)
const sharePopupLoading = ref(false)
const shareQrcodeBase64 = ref('')
const classicPositionList = [
	{ key: 'classic-personal-homepage', label: '个人主页专区', x: 30000, y: 100000 },
	{ key: 'classic-shici', label: '诗词', x: 100759, y: 411133 },
	{ key: 'classic-mobao', label: '墨宝', x: 742978, y: 638665 },
	{ key: 'classic-lishi', label: '历史', x: 386979, y: 718686 },
]
const homeCoordX = ref(0)
const homeCoordY = ref(0)
const homeCoordLoaded = ref(false)
const homeCoordIsNew = ref(false)
const homeCoordLabel = computed(() => {
	if (!homeCoordLoaded.value) return '加载中...'
	return `X: ${homeCoordX.value}, Y: ${homeCoordY.value}`
})
const pendingUpload = ref({
	mode: 'create',
	imageId: '',
	visible: false,
	localPath: '',
	imageUrl: '',
	uploadFileId: '',
	width: 0,
	height: 0,
	left: 0,
	top: 0,
	style: 'rounded',
	linkCareer: false,
	linkExperience: false,
	relatedCareerMode: 'all',
	relatedCareerShareId: '',
	relatedCareerShareTitle: '',
	relatedPerson: '',
	relatedEvent: '',
	relatedUserName: '',
	relatedUserAvatar: '',
	relatedEventTitle: '',
	linkedHomepageId: '',
	linkedHomepageTitle: '',
	linkOrgCareer: false,
	linkOrgEvent: false,
	relatedOrgCareerMode: 'all',
	relatedOrgCareerShareId: '',
	relatedOrgCareerShareTitle: '',
	relatedOrgId: '',
	relatedOrgName: '',
	relatedOrgEventId: '',
	relatedOrgEventTitle: '',
	backgroundGroupId: '',
	backgroundSourceRatio: 1,
	backgroundSplitRows: 1,
	backgroundSplitCols: 1,
	backgroundOriginalWidth: 0,
	backgroundOriginalHeight: 0,
})

const backgroundCropCanvasStyle = computed(() => ({
	position: 'fixed',
	left: '-9999px',
	top: '-9999px',
	width: `${cropCanvasWidth.value}px`,
	height: `${cropCanvasHeight.value}px`,
	pointerEvents: 'none',
	opacity: 0,
}))

const currentCanvasPreset = computed(() => {
	return CANVAS_STYLE_PRESETS.find(item => item.id === canvasStyleId.value) || CANVAS_STYLE_PRESETS[0] || {}
})

const boardStyle = computed(() => {
	const base = { ...(currentCanvasPreset.value.canvas || {}) }
	// 星点通过 StarryBackground 组件以独立 DOM 元素渲染，不再放在 backgroundImage 中
	return {
		...base,
		'--engraving-line-color': currentCanvasPreset.value.lineColor || '#8B5E3C',
		width: `${canvasWidth.value}px`,
		height: `${canvasHeight.value}px`,
		transform: `translate(${offsetX.value}px, ${offsetY.value}px) scale(${scale.value})`
	}
})

const originStyle = computed(() => ({
	left: `${toRenderX(0)}px`,
	top: `${toRenderY(0)}px`
}))

const visibleEngravingList = computed(() => engravingList.value)
const backgroundEngravingList = computed(() => engravingList.value.filter(item => item?.is_background))
const normalEngravingList = computed(() => engravingList.value.filter(item => !item?.is_background))
const isPendingBackground = computed(() => pendingUpload.value.mode === 'background-create' || pendingUpload.value.mode === 'background-edit')
const isPendingBackgroundCreate = computed(() => pendingUpload.value.mode === 'background-create')
const pendingUploadBadgeText = computed(() => {
	if (pendingUpload.value.mode === 'background-edit') return '背景调整中'
	if (pendingUpload.value.mode === 'background-create') return '背景待摆放'
	return pendingUpload.value.mode === 'edit' ? '调整中' : '待摆放'
})
const pendingConfirmText = computed(() => {
	if (pendingUpload.value.mode === 'background-edit') return '确认调整'
	if (pendingUpload.value.mode === 'background-create') return '确认摆放'
	return pendingUpload.value.mode === 'edit' ? '确认调整' : '确认摆放'
})
const pendingCancelText = computed(() => {
	if (pendingUpload.value.mode === 'background-edit') return '取消调整'
	if (pendingUpload.value.mode === 'background-create') return '取消摆放'
	return pendingUpload.value.mode === 'edit' ? '取消调整' : '取消摆放'
})
const backgroundPreviewLines = computed(() => {
	if (!isPendingBackground.value) return []
	const rows = Math.max(Number(pendingUpload.value.backgroundSplitRows || 1), 1)
	const cols = Math.max(Number(pendingUpload.value.backgroundSplitCols || 1), 1)
	const lines = []
	for (let col = 1; col < cols; col += 1) {
		lines.push({ key: `v-${col}`, type: 'vertical', style: { left: `${(col / cols) * 100}%` } })
	}
	for (let row = 1; row < rows; row += 1) {
		lines.push({ key: `h-${row}`, type: 'horizontal', style: { top: `${(row / rows) * 100}%` } })
	}
	return lines
})

const connectionLines = computed(() => {
	const imageMap = new Map()
	engravingList.value.forEach(item => {
		const imageId = String(item?.image_id || '').trim()
		if (imageId) imageMap.set(imageId, item)
	})

	const lines = []
	engravingList.value.forEach(sourceItem => {
		const sourceId = String(sourceItem?.image_id || '').trim()
		if (!sourceId) return

		parseLineList(sourceItem?.line_list).forEach((lineData, index) => {
			const targetId = String(lineData?.target_image_id || '').trim()
			if (!targetId) return

			const sourceWidth = Number(sourceItem?.width || 0)
			const sourceHeight = Number(sourceItem?.height || 0)
			const sx = Number(sourceItem?.renderX ?? toLoadedRenderX(sourceItem?.x ?? sourceItem?.worldX)) + sourceWidth / 2
			const sy = Number(sourceItem?.renderY ?? toLoadedRenderY(sourceItem?.y ?? sourceItem?.worldY)) + sourceHeight / 2

			const targetItem = imageMap.get(targetId)
			const targetWidth = Number(targetItem ? targetItem.width || 0 : lineData.target_width || 0)
			const targetHeight = Number(targetItem ? targetItem.height || 0 : lineData.target_height || 0)
			const tx = Number(targetItem?.renderX ?? toLoadedRenderX(lineData.target_x)) + targetWidth / 2
			const ty = Number(targetItem?.renderY ?? toLoadedRenderY(lineData.target_y)) + targetHeight / 2

			if (!Number.isFinite(sx) || !Number.isFinite(sy) || !Number.isFinite(tx) || !Number.isFinite(ty)) {
				return
			}

			lines.push(...createLineSegments({
				keyPrefix: `${sourceId}-${targetId}-${index}`,
				sx,
				sy,
				tx,
				ty,
				lineType: String(lineData?.line_type || 'straight').trim() || 'straight',
			}))
		})
	})

	return lines
})

const pendingUploadStyle = computed(() => {
	const rawWidth = Number(pendingUpload.value.width || 0)
	const rawHeight = Number(pendingUpload.value.height || 0)
	const safeWidth = Math.max(rawWidth, 72)
	const safeHeight = Math.max(rawHeight, 72)
	if (pendingUpload.value.style !== 'circle') {
		return {
			left: `${pendingUpload.value.left}px`,
			top: `${pendingUpload.value.top}px`,
			width: `${safeWidth}px`,
			height: `${safeHeight}px`,
		}
	}
	const circleSize = Math.min(safeWidth, safeHeight)
	return {
		left: `${Number(pendingUpload.value.left || 0) + (safeWidth - circleSize) / 2}px`,
		top: `${Number(pendingUpload.value.top || 0) + (safeHeight - circleSize) / 2}px`,
		width: `${circleSize}px`,
		height: `${circleSize}px`,
	}
})

const currentShowX = computed(() => Math.round(showX.value))
const currentShowY = computed(() => Math.round(showY.value))
const scalePercent = computed(() => Math.round(scale.value * 100))
const shareCenterX = computed(() => Math.round(Number(showX.value || 0) + windowWidth.value / (2 * getSafeScale())))
const shareCenterY = computed(() => Math.round(Number(showY.value || 0) + windowHeight.value / (2 * getSafeScale())))
const currentUid = computed(() => String(getCurrentUid() || '').trim())
const minUploadImageWidth = computed(() => isPendingBackground.value ? backgroundMinUploadWidth : 50)
const maxUploadImageWidth = computed(() => isPendingBackground.value ? backgroundMaxUploadWidth : 300)
const userPickerTitle = computed(() => pickerMode.value === 'experience' ? '选择要关联事迹的人物' : '选择要关联生涯的人物')
const orgPickerTitle = computed(() => orgPickerMode.value === 'event' ? '选择要关联事件的组织' : '选择要关联生涯的组织')
const pickerSelectedUids = computed(() => pendingUpload.value.relatedPerson ? [pendingUpload.value.relatedPerson] : [])
const manageableUidSet = computed(() => {
	const safeCurrentUid = currentUid.value
	const uidSet = new Set(safeCurrentUid ? [safeCurrentUid] : [])
	getCachedUserList().forEach(userItem => {
		const targetUid = String(userItem.uid || '').trim()
		const manageUids = Array.isArray(userItem.manage_uids) ? userItem.manage_uids.map(uid => String(uid || '').trim()) : []
		if (targetUid && manageUids.includes(safeCurrentUid)) {
			uidSet.add(targetUid)
		}
	})
	return uidSet
})
const relationUserBlockedUids = computed(() => {
	if (pickerMode.value !== 'career') return []
	return getCachedUserList()
		.map(item => String(item.uid || '').trim())
		.filter(uid => uid && !manageableUidSet.value.has(uid))
})
const pendingCareerRelationUserName = computed(() => {
	if (!String(pendingCareerRelationUser.value?.uid || '').trim()) return ''
	return getDisplayName(pendingCareerRelationUser.value || {})
})
const hasRelatedEvent = computed(() => Boolean(String(activeImageItem.value?.related_event || '').trim()))
const hasRelatedCareer = computed(() => {
	return Boolean(String(activeImageItem.value?.related_person_career || activeImageItem.value?.related_person || '').trim()) && !hasRelatedEvent.value
})
const hasRelatedHomepage = computed(() => Boolean(String(activeImageItem.value?.link_homepage_id || '').trim()))
const hasRelatedOrgCareer = computed(() => {
	const orgCareer = String(activeImageItem.value?.related_org_career || '').trim()
	return Boolean(orgCareer) && !hasRelatedOrgEvent.value
})
const hasRelatedOrgEvent = computed(() => Boolean(String(activeImageItem.value?.related_org_event_id || '').trim()))
const canDeleteCurrentImage = computed(() => String(activeImageItem.value?.uid || '').trim() === currentUid.value)
const activeImageUserAvatar = computed(() => String(activeImageItem.value?.uploader_avatar || activeImageItem.value?.avatar || defaultAvatar || '').trim() || defaultAvatar)
const inputShowX = ref('0')
const inputShowY = ref('0')

function getBaselineOffsetX() {
	return (windowWidth.value - canvasWidth.value * getSafeScale()) / 2
}

function getBaselineOffsetY() {
	return (windowHeight.value - canvasHeight.value * getSafeScale()) / 2
}

function getSafeScale(scaleValue = scale.value) {
	return Math.max(minScale, Math.min(maxScale, Number(scaleValue || 1)))
}

function getViewportLocalOriginX(scaleValue = scale.value) {
	const safeScale = getSafeScale(scaleValue)
	return canvasWidth.value / 2 - windowWidth.value / (2 * safeScale)
}

function getViewportLocalOriginY(scaleValue = scale.value) {
	const safeScale = getSafeScale(scaleValue)
	return canvasHeight.value / 2 - windowHeight.value / (2 * safeScale)
}

function resetCanvasViewport() {
	offsetX.value = getBaselineOffsetX()
	offsetY.value = getBaselineOffsetY()
}

function toRenderX(worldX) {
	return Number(worldX || 0) - showX.value + getViewportLocalOriginX()
}

function toRenderY(worldY) {
	return Number(worldY || 0) - showY.value + getViewportLocalOriginY()
}

function toLoadedRenderX(worldX) {
	return Number(worldX || 0) - lastRequestedShowX.value + getViewportLocalOriginX()
}

function toLoadedRenderY(worldY) {
	return Number(worldY || 0) - lastRequestedShowY.value + getViewportLocalOriginY()
}

function createLineSegments({ keyPrefix, sx, sy, tx, ty, lineType }) {
	const points = createLinePoints(sx, sy, tx, ty, lineType)
	const segments = []
	for (let index = 0; index < points.length - 1; index += 1) {
		const start = points[index]
		const end = points[index + 1]
		const dx = end.x - start.x
		const dy = end.y - start.y
		const dist = Math.sqrt(dx * dx + dy * dy)
		if (!Number.isFinite(dist) || dist < 1) continue
		segments.push({
			key: `${keyPrefix}-${index}`,
			sx: start.x,
			top: start.y - lineVisualHeight / 2,
			dist,
			angle: Math.atan2(dy, dx) * 180 / Math.PI,
			showStartDot: index === 0,
			showEndDot: index === points.length - 2,
		})
	}
	return segments
}

function createLinePoints(sx, sy, tx, ty, lineType) {
	const mx = (sx + tx) / 2
	const my = (sy + ty) / 2
	const dx = tx - sx
	const dy = ty - sy
	const dist = Math.sqrt(dx * dx + dy * dy)
	const offset = Math.min(Math.max(dist * 0.28, 48), 160)

	switch (lineType) {
		case 'smooth_curve_up':
			return sampleQuadraticCurve({ x: sx, y: sy }, { x: mx, y: my - offset }, { x: tx, y: ty })
		case 'smooth_curve_down':
			return sampleQuadraticCurve({ x: sx, y: sy }, { x: mx, y: my + offset }, { x: tx, y: ty })
		case 's_curve':
			return sampleCubicCurve(
				{ x: sx, y: sy },
				{ x: sx + dx * 0.25, y: sy + dy * 0.25 + offset },
				{ x: sx + dx * 0.75, y: sy + dy * 0.75 - offset },
				{ x: tx, y: ty }
			)
		case 'polyline_up':
			return [{ x: sx, y: sy }, { x: sx, y: ty }, { x: tx, y: ty }]
		case 'polyline_down':
			return [{ x: sx, y: sy }, { x: tx, y: sy }, { x: tx, y: ty }]
		case 'straight':
		default:
			return [{ x: sx, y: sy }, { x: tx, y: ty }]
	}
}

function sampleQuadraticCurve(start, control, end) {
	const points = []
	for (let index = 0; index <= curveSegmentCount; index += 1) {
		const t = index / curveSegmentCount
		const reverse = 1 - t
		points.push({
			x: reverse * reverse * start.x + 2 * reverse * t * control.x + t * t * end.x,
			y: reverse * reverse * start.y + 2 * reverse * t * control.y + t * t * end.y,
		})
	}
	return points
}

function sampleCubicCurve(start, controlA, controlB, end) {
	const points = []
	for (let index = 0; index <= curveSegmentCount; index += 1) {
		const t = index / curveSegmentCount
		const reverse = 1 - t
		points.push({
			x: reverse * reverse * reverse * start.x + 3 * reverse * reverse * t * controlA.x + 3 * reverse * t * t * controlB.x + t * t * t * end.x,
			y: reverse * reverse * reverse * start.y + 3 * reverse * reverse * t * controlA.y + 3 * reverse * t * t * controlB.y + t * t * t * end.y,
		})
	}
	return points
}

function parseLineList(lineList) {
	if (Array.isArray(lineList)) return lineList
	if (typeof lineList !== 'string') return []
	try {
		const parsed = JSON.parse(lineList)
		return Array.isArray(parsed) ? parsed : []
	} catch (error) {
		return []
	}
}

function formatEngravingTime(value) {
	const text = String(value || '').trim()
	if (!text) return '暂无时间'
	const datePart = text.replace('T', ' ').split(' ')[0] || text
	const matched = datePart.match(/^\d{4}[-/](\d{1,2})[-/](\d{1,2})/)
	if (matched) {
		return `${matched[1].padStart(2, '0')}-${matched[2].padStart(2, '0')}`
	}
	return text.length > 8 ? text.slice(0, 8) : text
}

function checkBoundaries(nextOffsetX, nextOffsetY) {
	const width = windowWidth.value
	const height = windowHeight.value
	const safeScale = getSafeScale()
	const scaledWidth = canvasWidth.value * safeScale
	const scaledHeight = canvasHeight.value * safeScale

	let constrainedX = nextOffsetX
	let constrainedY = nextOffsetY

	if (scaledWidth <= width - 2 * boardPadding) {
		constrainedX = (width - scaledWidth) / 2
	} else {
		const minX = width - scaledWidth - boardPadding
		const maxX = boardPadding
		constrainedX = Math.max(minX, Math.min(nextOffsetX, maxX))
	}

	if (scaledHeight <= height - 2 * boardPadding) {
		constrainedY = (height - scaledHeight) / 2
	} else {
		const minY = height - scaledHeight - boardPadding
		const maxY = boardPadding
		constrainedY = Math.max(minY, Math.min(nextOffsetY, maxY))
	}

	isAtBoundary.value = constrainedX !== nextOffsetX || constrainedY !== nextOffsetY

	return { offsetX: constrainedX, offsetY: constrainedY }
}

function setCanvasSize() {
	canvasWidth.value = windowWidth.value * boardSizeMultiplier
	canvasHeight.value = windowHeight.value * boardSizeMultiplier
}

// 统一把视口坐标 + 显示偏好（画布风格 / 是否隐藏作者）写入同一个 storage 对象
function persistViewportPosition() {
	const safeScale = Number(scale.value || 1)
	const centerX = Number(showX.value || 0) + windowWidth.value / (2 * safeScale)
	const centerY = Number(showY.value || 0) + windowHeight.value / (2 * safeScale)
	const payload = {
		v: ENGRAVING_CACHE_VERSION,
		centerX: Number(centerX || 0),
		centerY: Number(centerY || 0),
		scale: safeScale,
		// 保留旧字段兼容
		showX: Number(showX.value || 0),
		showY: Number(showY.value || 0),
		// 偏好字段，之前是分开两个 key 存的，现在合并进来
		canvasStyleId: String(canvasStyleId.value || '').trim(),
		hideImageAuthorInfo: hideImageAuthorInfo.value === true,
	}
	uni.setStorageSync(ENGRAVING_VIEWPORT_CACHE_KEY, payload)
}

function loadEngravingCache() {
	const raw = uni.getStorageSync(ENGRAVING_VIEWPORT_CACHE_KEY) || {}
	const cachedState = raw && typeof raw === 'object' ? raw : {}
	// 一次性迁移：如果旧独立 storage 有值但新对象里没有，就把旧值读进来
	if (!cachedState.canvasStyleId) {
		const legacyStyle = String(uni.getStorageSync(LEGACY_ENGRAVING_CANVAS_STYLE_KEY) || '').trim()
		if (legacyStyle) cachedState.canvasStyleId = legacyStyle
	}
	if (cachedState.hideImageAuthorInfo === undefined || cachedState.hideImageAuthorInfo === null) {
		const legacyHide = uni.getStorageSync(LEGACY_ENGRAVING_HIDE_AUTHOR_KEY)
		if (legacyHide === true || legacyHide === false) cachedState.hideImageAuthorInfo = legacyHide
	}
	return cachedState
}

function restoreViewportPosition() {
	const cachedState = loadEngravingCache()
	const scale = Number(cachedState.scale || 1)
	const centerX = Number(cachedState.centerX)
	const centerY = Number(cachedState.centerY)
	const result = {
		centerX: 0,
		centerY: 0,
		scale,
		hasCenterCache: false,
	}
	if (Number.isFinite(centerX) && Number.isFinite(centerY)) {
		result.centerX = centerX
		result.centerY = centerY
		result.hasCenterCache = true
		return result
	}
	// 兼容旧缓存（用 showX/showY 推算中心坐标，保证跨机型一致性）
	const legacyShowX = Number(cachedState.showX || 0)
	const legacyShowY = Number(cachedState.showY || 0)
	result.centerX = legacyShowX + windowWidth.value / (2 * scale)
	result.centerY = legacyShowY + windowHeight.value / (2 * scale)
	return result
}

function restoreDisplayPreferences() {
	const cachedState = loadEngravingCache()
	const cachedCanvasStyleId = String(cachedState.canvasStyleId || '').trim()
	if (cachedCanvasStyleId && CANVAS_STYLE_PRESETS.some(item => item.id === cachedCanvasStyleId)) {
		canvasStyleId.value = cachedCanvasStyleId
	}
	hideImageAuthorInfo.value = cachedState.hideImageAuthorInfo === true
}

function resetPendingUpload() {
	pendingUpload.value = {
		mode: 'create',
		imageId: '',
		visible: false,
		localPath: '',
		imageUrl: '',
		uploadFileId: '',
		width: 0,
		height: 0,
		left: 0,
		top: 0,
		style: 'rounded',
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
		linkedHomepageId: '',
		linkedHomepageTitle: '',
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
		backgroundGroupId: '',
		backgroundSourceRatio: 1,
		backgroundSplitRows: 1,
		backgroundSplitCols: 1,
		backgroundOriginalWidth: 0,
		backgroundOriginalHeight: 0,
	}
	pendingDrag.value = null
	selectedRelationUser.value = null
	pendingCareerRelationUser.value = null
	eventOptions.value = []
	careerLinkShareList.value = []
	selectedCareerLinkMode.value = 'all'
	orgEventOptions.value = []
	orgCareerLinkShareList.value = []
	selectedOrgCareerLinkMode.value = 'all'
	selectedOrgCareerLinkShareId.value = ''
	selectedOrgCareerLinkShareTitle.value = ''
	selectedCareerLinkShareId.value = ''
	selectedCareerLinkShareTitle.value = ''
	careerLinkModePopupVisible.value = false
}

function preparePendingUploadPreview({ localPath = '', ratio = 1 }) {
	const targetWidth = Math.min(Math.max(Math.round(windowWidth.value * 0.42), 120), 240)
	const targetHeight = Math.max(Math.round(targetWidth * (Number(ratio || 1) || 1)), 120)
	pendingUpload.value = {
		mode: 'create',
		imageId: '',
		visible: true,
		localPath,
		imageUrl: '',
		uploadFileId: '',
		width: targetWidth,
		height: targetHeight,
		originalRatio: Math.max(Number(ratio || 1), 0.2),
		left: (canvasWidth.value - targetWidth) / 2,
		top: (canvasHeight.value - targetHeight) / 2,
		style: 'rounded',
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
		linkedHomepageId: '',
		linkedHomepageTitle: '',
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
		backgroundGroupId: '',
		backgroundSourceRatio: 1,
		backgroundSplitRows: 1,
		backgroundSplitCols: 1,
		backgroundOriginalWidth: 0,
		backgroundOriginalHeight: 0,
	}
	clampPendingUploadToScreen()
}

function preparePendingBackgroundPreview({ localPath = '', ratio = 1, originalWidth = 0, originalHeight = 0 }) {
	const targetWidth = Math.min(Math.max(Math.round(windowWidth.value * 0.6), backgroundMinUploadWidth), backgroundMaxUploadWidth)
	const safeRatio = Math.max(Number(ratio || 1), 0.2)
	const targetHeight = Math.max(Math.round(targetWidth * safeRatio), 72)
	const split = calculateBackgroundAutoSplit(targetWidth, targetHeight)
	pendingUpload.value = {
		mode: 'background-create',
		imageId: '',
		visible: true,
		localPath,
		imageUrl: '',
		uploadFileId: '',
		width: targetWidth,
		height: targetHeight,
		left: (canvasWidth.value - targetWidth) / 2,
		top: (canvasHeight.value - targetHeight) / 2,
		style: 'none',
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
		linkedHomepageId: '',
		linkedHomepageTitle: '',
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
		backgroundGroupId: '',
		backgroundSourceRatio: safeRatio,
		backgroundSplitRows: split.rows,
		backgroundSplitCols: split.cols,
		backgroundOriginalWidth: Number(originalWidth || 0),
		backgroundOriginalHeight: Number(originalHeight || 0),
	}
	clampPendingUploadToScreen()
}

function prepareExistingImageAdjust(item = {}) {
	const safeWidth = Math.max(Number(item.width || 0), 72)
	const safeHeight = Math.max(Number(item.height || 0), 72)
	const relatedCareerUid = String(item.related_person_career || '').trim()
	const relatedEventUid = String(item.related_person_event || '').trim()
	const relatedPersonUid = String(item.related_person || '').trim()
	const relatedUid = relatedCareerUid || relatedEventUid || relatedPersonUid
	const relatedUser = getCachedUser(relatedUid) || { uid: relatedUid }
	pendingUpload.value = {
		mode: 'edit',
		imageId: String(item.image_id || '').trim(),
		visible: true,
		localPath: String(item.image_url || '').trim(),
		imageUrl: String(item.image_url || '').trim(),
		uploadFileId: String(item.upload_file_id || '').trim(),
		width: safeWidth,
		height: safeHeight,
		originalRatio: Math.max(safeHeight / safeWidth, 0.2),
		left: Number(item.renderX || 0),
		top: Number(item.renderY || 0),
		style: String(item.style || 'rounded').trim() || 'rounded',
		linkCareer: Boolean(relatedCareerUid),
		linkExperience: Boolean(String(item.related_event || '').trim()),
		relatedCareerMode: String(item.related_share_id || '').trim() ? 'selected' : 'all',
		relatedCareerShareId: String(item.related_share_id || '').trim(),
		relatedCareerShareTitle: String(item.related_share_title || '').trim(),
		relatedPerson: relatedUid,
		relatedEvent: String(item.related_event || '').trim(),
		relatedUserName: relatedUid ? getDisplayName(relatedUser) : '',
		relatedUserAvatar: relatedUid ? getDisplayAvatar(relatedUser) : '',
		relatedEventTitle: String(item.related_event_title || '').trim(),
		linkedHomepageId: String(item.link_homepage_id || '').trim(),
		linkedHomepageTitle: String(item.link_homepage_title || '').trim(),
		linkOrgCareer: Boolean(String(item.related_org_career || '').trim()),
		linkOrgEvent: Boolean(String(item.related_org_event_id || '').trim()),
		relatedOrgCareerMode: String(item.related_org_career_share_id || '').trim() ? 'selected' : 'all',
		relatedOrgCareerShareId: String(item.related_org_career_share_id || '').trim(),
		relatedOrgCareerShareTitle: String(item.related_org_career_share_title || '').trim(),
		relatedOrgId: String(item.related_org_career || item.related_org_event || '').trim(),
		relatedOrgName: String(item.related_org_name || '').trim(),
		relatedOrgEventId: String(item.related_org_event_id || '').trim(),
		relatedOrgEventTitle: String(item.related_org_event_title || '').trim(),
		backgroundGroupId: '',
		backgroundSourceRatio: 1,
		backgroundSplitRows: 1,
		backgroundSplitCols: 1,
		backgroundOriginalWidth: 0,
		backgroundOriginalHeight: 0,
	}
	clampPendingUploadToScreen()
}

function prepareBackgroundGroupAdjust(item = {}) {
	const groupId = String(item.background_group_id || '').trim()
	if (!groupId) return
	const groupItems = backgroundEngravingList.value.filter(bg => String(bg.background_group_id || '').trim() === groupId)
	const sourceItem = groupItems.length ? groupItems[0] : item
	const minX = groupItems.length ? Math.min(...groupItems.map(bg => Number(bg.worldX ?? bg.x ?? 0))) : Number(sourceItem.worldX ?? sourceItem.x ?? 0)
	const minY = groupItems.length ? Math.min(...groupItems.map(bg => Number(bg.worldY ?? bg.y ?? 0))) : Number(sourceItem.worldY ?? sourceItem.y ?? 0)
	const renderX = toLoadedRenderX(minX)
	const renderY = toLoadedRenderY(minY)
	const groupWidth = Math.max(Number(sourceItem.background_width || 0), Number(sourceItem.width || 0), 150)
	const groupHeight = Math.max(Number(sourceItem.background_height || 0), Number(sourceItem.height || 0), 72)
	const sourceRatio = Math.max(groupHeight / Math.max(groupWidth, 1), 0.2)
	pendingUpload.value = {
		mode: 'background-edit',
		imageId: '',
		visible: true,
		localPath: String(sourceItem.image_url || '').trim(),
		imageUrl: String(sourceItem.image_url || '').trim(),
		uploadFileId: String(sourceItem.upload_file_id || '').trim(),
		width: groupWidth,
		height: groupHeight,
		left: renderX,
		top: renderY,
		style: 'none',
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
		backgroundGroupId: groupId,
		backgroundSourceRatio: sourceRatio,
		backgroundSplitRows: Math.max(Number(sourceItem.background_rows || 1), 1),
		backgroundSplitCols: Math.max(Number(sourceItem.background_cols || 1), 1),
		backgroundOriginalWidth: Number(sourceItem.background_source_width || groupWidth),
		backgroundOriginalHeight: Number(sourceItem.background_source_height || groupHeight),
	}
	clampPendingUploadToScreen()
}

function clampPendingUploadToScreen() {
	if (!pendingUpload.value.visible) return
	const currentScale = getSafeScale()
	const imgScreenW = Number(pendingUpload.value.width || 0) * currentScale
	const imgScreenH = Number(pendingUpload.value.height || 0) * currentScale
	const screenX = Number(offsetX.value || 0) + Number(pendingUpload.value.left || 0) * currentScale
	const screenY = Number(offsetY.value || 0) + Number(pendingUpload.value.top || 0) * currentScale
	const sideMargin = 20
	const bottomMargin = 240
	let adjustedLeft = Number(pendingUpload.value.left || 0)
	let adjustedTop = Number(pendingUpload.value.top || 0)
	if (screenX < sideMargin) {
		adjustedLeft = (sideMargin - Number(offsetX.value || 0)) / currentScale
	} else if (screenX + imgScreenW > windowWidth.value - sideMargin) {
		adjustedLeft = (windowWidth.value - sideMargin - imgScreenW - Number(offsetX.value || 0)) / currentScale
	}
	if (screenY < sideMargin) {
		adjustedTop = (sideMargin - Number(offsetY.value || 0)) / currentScale
	} else if (screenY + imgScreenH > windowHeight.value - bottomMargin) {
		adjustedTop = (windowHeight.value - bottomMargin - imgScreenH - Number(offsetY.value || 0)) / currentScale
	}
	pendingUpload.value = {
		...pendingUpload.value,
		left: adjustedLeft,
		top: adjustedTop,
	}
}

function getDisplayName(userinfo = {}) {
	return String(userinfo.nickname || userinfo.username || `用户${String(userinfo.uid || '').slice(-6)}`).trim()
}

function getDisplayAvatar(userinfo = {}) {
	return String(userinfo.avatar || userinfo.avatar_url || defaultAvatar).trim()
}

function selectPendingStyle(styleValue) {
	pendingUpload.value = {
		...pendingUpload.value,
		style: String(styleValue || 'rounded').trim() || 'rounded'
	}
}

function calculateBackgroundAutoSplit(width, height) {
	return {
		rows: Math.max(Math.ceil(Math.max(Number(height || 0), 1) / backgroundTileMaxSize), 1),
		cols: Math.max(Math.ceil(Math.max(Number(width || 0), 1) / backgroundTileMaxSize), 1),
	}
}

function handlePendingWidthChange(event) {
	const nextWidth = Math.min(Math.max(Number(event?.detail?.value || event || pendingUpload.value.width), minUploadImageWidth.value), maxUploadImageWidth.value)
	const ratio = isPendingBackground.value
		? Math.max(Number(pendingUpload.value.backgroundSourceRatio || 1), 0.2)
		: Math.max(Number(pendingUpload.value.originalRatio || 1), 0.2)
	const nextHeight = Math.max(Math.round(nextWidth * ratio), 72)
	const split = isPendingBackgroundCreate.value ? calculateBackgroundAutoSplit(nextWidth, nextHeight) : null
	pendingUpload.value = {
		...pendingUpload.value,
		width: nextWidth,
		height: nextHeight,
		backgroundSplitRows: split ? split.rows : pendingUpload.value.backgroundSplitRows,
		backgroundSplitCols: split ? split.cols : pendingUpload.value.backgroundSplitCols,
	}
}

function buildRect(left, top, width, height) {
	const safeLeft = Number(left || 0)
	const safeTop = Number(top || 0)
	const safeWidth = Math.max(Number(width || 0), 72)
	const safeHeight = Math.max(Number(height || 0), 72)
	return {
		left: safeLeft,
		top: safeTop,
		right: safeLeft + safeWidth,
		bottom: safeTop + safeHeight,
	}
}

function isRectOverlapped(first, second) {
	return first.left < second.right && first.right > second.left && first.top < second.bottom && first.bottom > second.top
}

function hasLocalPositionConflict(x, y, width, height, excludeImageId = '', options = {}) {
	const nextRect = buildRect(x, y, width, height)
	const safeExcludeImageId = String(excludeImageId || '').trim()
	const backgroundOnly = Boolean(options.backgroundOnly)
	const safeExcludeBackgroundGroupId = String(options.excludeBackgroundGroupId || '').trim()
	const targetList = backgroundOnly ? backgroundEngravingList.value : normalEngravingList.value
	return targetList.some(item => {
		const imageId = String(item?.image_id || '').trim()
		if (safeExcludeImageId && imageId === safeExcludeImageId) return false
		const groupId = String(item?.background_group_id || '').trim()
		if (backgroundOnly && safeExcludeBackgroundGroupId && groupId === safeExcludeBackgroundGroupId) return false
		const itemRect = buildRect(item?.worldX ?? item?.x, item?.worldY ?? item?.y, item?.width, item?.height)
		return isRectOverlapped(nextRect, itemRect)
	})
}

function clearRelationSelection() {
	pendingUpload.value = {
		...pendingUpload.value,
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
		backgroundGroupId: '',
		backgroundSourceRatio: 1,
		backgroundSplitRows: 1,
		backgroundSplitCols: 1,
		backgroundOriginalWidth: 0,
		backgroundOriginalHeight: 0,
	}
	selectedRelationUser.value = null
	pendingCareerRelationUser.value = null
	eventOptions.value = []
	careerLinkShareList.value = []
	selectedCareerLinkMode.value = 'all'
	selectedCareerLinkShareId.value = ''
	selectedCareerLinkShareTitle.value = ''
	careerLinkModePopupVisible.value = false
}

function openCareerPicker() {
	if (manageableUidSet.value.size <= 0) {
		uni.showToast({ title: '暂无可管理人物可供选择', icon: 'none' })
		return
	}
	pickerMode.value = 'career'
	userPickerVisible.value = true
}

function openExperiencePicker() {
	pickerMode.value = 'experience'
	userPickerVisible.value = true
}

async function openCareerLinkModePopup(userinfo = {}) {
	pendingCareerRelationUser.value = userinfo || {}
	selectedCareerLinkMode.value = 'all'
	selectedCareerLinkShareId.value = ''
	selectedCareerLinkShareTitle.value = ''
	careerLinkModePopupVisible.value = true
	careerLinkShareLoading.value = true
	careerLinkShareList.value = []
	try {
		const targetUid = String(userinfo?.uid || '').trim()
		if (!targetUid) return
		const response = await httpRequest('/get_share_list', { target_uid: targetUid }, { method: 'POST', needToken: true, showErrorToast: false })
		careerLinkShareList.value = response?.code === 200 ? (response?.data?.share_list || []) : []
	} finally {
		careerLinkShareLoading.value = false
	}
}

function closeCareerLinkModePopup() {
	careerLinkModePopupVisible.value = false
	pendingCareerRelationUser.value = null
	careerLinkShareList.value = []
	selectedCareerLinkMode.value = 'all'
	selectedCareerLinkShareId.value = ''
	selectedCareerLinkShareTitle.value = ''
}

function selectCareerLinkMode(mode) {
	selectedCareerLinkMode.value = String(mode || 'all') === 'selected' ? 'selected' : 'all'
	if (selectedCareerLinkMode.value !== 'selected') {
		selectedCareerLinkShareId.value = ''
		selectedCareerLinkShareTitle.value = ''
	}
}

function selectCareerLinkShare(shareItem = {}) {
	selectedCareerLinkMode.value = 'selected'
	selectedCareerLinkShareId.value = String(shareItem?.share_id || '').trim()
	selectedCareerLinkShareTitle.value = String(shareItem?.title || '').trim() || selectedCareerLinkShareId.value
	if (!selectedCareerLinkShareId.value) {
		selectedCareerLinkMode.value = 'all'
	}
}

function confirmCareerLinkMode() {
	const selectedUid = String(pendingCareerRelationUser.value?.uid || '').trim()
	if (!selectedUid) {
		uni.showToast({ title: '请选择人物', icon: 'none' })
		return
	}
	if (selectedCareerLinkMode.value === 'selected' && !selectedCareerLinkShareId.value) {
		uni.showToast({ title: '请选择一个可分享生涯', icon: 'none' })
		return
	}
	const userinfo = pendingCareerRelationUser.value || {}
	pendingUpload.value = {
		...pendingUpload.value,
		linkCareer: true,
		linkExperience: false,
		relatedCareerMode: selectedCareerLinkMode.value,
		relatedCareerShareId: selectedCareerLinkMode.value === 'selected' ? selectedCareerLinkShareId.value : '',
		relatedCareerShareTitle: selectedCareerLinkMode.value === 'selected' ? selectedCareerLinkShareTitle.value : '全部生涯',
		relatedPerson: selectedUid,
		relatedEvent: '',
		relatedUserName: getDisplayName(userinfo),
		relatedUserAvatar: getDisplayAvatar(userinfo),
		relatedEventTitle: '',
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
	}
	selectedRelationUser.value = userinfo
	closeCareerLinkModePopup()
}

// ============================================================
// 关联组织生涯 & 组织事件
// ============================================================
function clearOrgRelationSelection() {
	pendingUpload.value = {
		...pendingUpload.value,
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
	}
	orgEventOptions.value = []
	orgCareerLinkShareList.value = []
	selectedOrgCareerLinkMode.value = 'all'
	selectedOrgCareerLinkShareId.value = ''
	selectedOrgCareerLinkShareTitle.value = ''
	orgCareerLinkModePopupVisible.value = false
}

async function loadMyOrgList() {
	orgPickerLoading.value = true
	orgPickerList.value = []
	try {
		const response = await httpRequest('/get_my_org_list', {}, { showErrorToast: false })
		if (response.code === 200) {
			orgPickerList.value = response.data?.list || []
		}
	} finally {
		orgPickerLoading.value = false
	}
}

function openOrgCareerPicker() {
	orgPickerMode.value = 'career'
	loadMyOrgList()
	orgPickerPopupRef.value?.open()
}

function openOrgEventPicker() {
	orgPickerMode.value = 'event'
	loadMyOrgList()
	orgPickerPopupRef.value?.open()
}

function closeOrgPicker() {
	orgPickerPopupRef.value?.close()
}

async function selectOrgItem(orgItem) {
	const orgId = String(orgItem?.org_id || '').trim()
	const orgName = String(orgItem?.org_name || '未命名组织').trim()
	if (!orgId) return
	closeOrgPicker()
	pendingOrgRelationOrgId.value = orgId
	pendingOrgRelationOrgName.value = orgName

	if (orgPickerMode.value === 'career') {
		// 打开组织生涯关联方式选择
		await openOrgCareerLinkModePopup(orgItem)
	} else {
		// 加载组织事件列表
		const loaded = await loadOrgEvents(orgId)
		if (!loaded) return
		if (!orgEventOptions.value.length) {
			uni.showToast({ title: '该组织暂无可关联事件', icon: 'none' })
			return
		}
		// 预设组织关联信息
		pendingUpload.value = {
			...pendingUpload.value,
			linkOrgCareer: false,
			linkOrgEvent: false,
			relatedOrgId: orgId,
			relatedOrgName: orgName,
			relatedOrgEventId: '',
			relatedOrgEventTitle: '',
			linkCareer: false,
			linkExperience: false,
			relatedCareerMode: 'all',
			relatedCareerShareId: '',
			relatedCareerShareTitle: '',
			relatedPerson: '',
			relatedEvent: '',
			relatedUserName: '',
			relatedUserAvatar: '',
			relatedEventTitle: '',
		}
		orgEventPickerPopupRef.value?.open()
	}
}

async function loadOrgEvents(orgId) {
	orgEventPickerLoading.value = true
	orgEventOptions.value = []
	try {
		const response = await httpRequest('/get_career_list', {
			of_type: 'organization',
			org_id: orgId,
		}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '获取组织事件列表失败', icon: 'none' })
			return false
		}
		const eventList = response.event_list || []
		orgEventOptions.value = eventList
		return true
	} finally {
		orgEventPickerLoading.value = false
	}
}

function selectOrgEventItem(item) {
	pendingUpload.value = {
		...pendingUpload.value,
		linkOrgCareer: false,
		linkOrgEvent: true,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgEventId: String(item?.event_id || '').trim(),
		relatedOrgEventTitle: String(item?.title || '无标题事件').trim(),
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
	}
	closeOrgEventPickerPopup()
}

function closeOrgEventPickerPopup() {
	orgEventPickerPopupRef.value?.close()
}

// 组织生涯关联方式弹窗
async function openOrgCareerLinkModePopup(orgItem = {}) {
	const orgName = String(orgItem?.org_name || '').trim()
	pendingOrgCareerRelationOrgName.value = orgName
	selectedOrgCareerLinkMode.value = 'all'
	selectedOrgCareerLinkShareId.value = ''
	selectedOrgCareerLinkShareTitle.value = ''
	orgCareerLinkModePopupVisible.value = true
	orgCareerLinkShareLoading.value = true
	orgCareerLinkShareList.value = []
	try {
		const orgId = String(orgItem?.org_id || '').trim()
		if (!orgId) return
		const response = await httpRequest('/get_share_list', {
			target_uid: orgId,
			of_type: 'organization',
		}, { method: 'POST', needToken: true, showErrorToast: false })
		orgCareerLinkShareList.value = response?.code === 200 ? (response?.data?.share_list || []) : []
	} finally {
		orgCareerLinkShareLoading.value = false
	}
}

function closeOrgCareerLinkModePopup() {
	orgCareerLinkModePopupVisible.value = false
	orgCareerLinkShareList.value = []
	selectedOrgCareerLinkMode.value = 'all'
	selectedOrgCareerLinkShareId.value = ''
	selectedOrgCareerLinkShareTitle.value = ''
}

function selectOrgCareerLinkMode(mode) {
	selectedOrgCareerLinkMode.value = String(mode || 'all') === 'selected' ? 'selected' : 'all'
	if (selectedOrgCareerLinkMode.value !== 'selected') {
		selectedOrgCareerLinkShareId.value = ''
		selectedOrgCareerLinkShareTitle.value = ''
	}
}

function selectOrgCareerLinkShare(shareItem = {}) {
	selectedOrgCareerLinkMode.value = 'selected'
	selectedOrgCareerLinkShareId.value = String(shareItem?.share_id || '').trim()
	selectedOrgCareerLinkShareTitle.value = String(shareItem?.title || '').trim() || selectedOrgCareerLinkShareId.value
	if (!selectedOrgCareerLinkShareId.value) {
		selectedOrgCareerLinkMode.value = 'all'
	}
}

function confirmOrgCareerLinkMode() {
	const orgId = String(pendingOrgRelationOrgId.value || '').trim()
	if (!orgId) {
		uni.showToast({ title: '请选择组织', icon: 'none' })
		return
	}
	if (selectedOrgCareerLinkMode.value === 'selected' && !selectedOrgCareerLinkShareId.value) {
		uni.showToast({ title: '请选择一个可分享生涯', icon: 'none' })
		return
	}
	pendingUpload.value = {
		...pendingUpload.value,
		linkOrgCareer: true,
		linkOrgEvent: false,
		relatedOrgCareerMode: selectedOrgCareerLinkMode.value,
		relatedOrgCareerShareId: selectedOrgCareerLinkMode.value === 'selected' ? selectedOrgCareerLinkShareId.value : '',
		relatedOrgCareerShareTitle: selectedOrgCareerLinkMode.value === 'selected' ? selectedOrgCareerLinkShareTitle.value : '全部生涯',
		relatedOrgId: orgId,
		relatedOrgName: pendingOrgRelationOrgName.value,
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
		linkCareer: false,
		linkExperience: false,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedPerson: '',
		relatedEvent: '',
		relatedUserName: '',
		relatedUserAvatar: '',
		relatedEventTitle: '',
	}
	closeOrgCareerLinkModePopup()
}

// ============================================================
// 关联主页：选择器 & 跳转
// ============================================================
async function loadMyPublishedHomepages() {
	homepagePickerLoading.value = true
	homepagePickerList.value = []
	try {
		const resp = await httpRequest('/homepage/get_my_list', {}, { showErrorToast: false })
		if (resp.code !== 200) {
			uni.showToast({ title: resp.message || '加载我的主页失败', icon: 'none' })
			return
		}
		// 后端 get_my_list 实际返回结构：{ data: { homepage_list: [...], page, page_size } }
		// 这里用多级兜底优先取真实字段名 homepage_list
		const rawList = (resp.data && (resp.data.homepage_list || resp.data.list))
			|| resp.homepage_list
			|| resp.list
			|| (Array.isArray(resp.data) ? resp.data : [])
		const isArray = Array.isArray(rawList)

		// ========== 调试：打印真实返回值给用户检查 ==========
		const statusCounter = {}
		if (isArray) {
			rawList.forEach((it, idx) => {
				const s = String((it && it.status) || '').trim() || '(空字符串)'
				statusCounter[s] = (statusCounter[s] || 0) + 1
				if (idx < 5) {
					console.log('[关联主页调试] 第' + (idx + 1) + '项', {
						homepage_id: it && it.homepage_id,
						title: it && it.title,
						status: it && it.status,
						typeof_status: typeof (it && it.status),
					})
				}
			})
		}
		const statusText = Object.keys(statusCounter).length
			? Object.keys(statusCounter).map(k => `${k}:${statusCounter[k]}`).join(', ')
			: '无记录'
		console.log('[关联主页调试] 总条数=' + (isArray ? rawList.length : '非数组'),
			'状态分布=' + statusText,
			'isArray=' + isArray,
			'响应顶层字段=', Object.keys(resp || {}),
			'resp.data 字段=', Object.keys((resp && resp.data) || {}))

		// 只允许 status === 'active' 的主页关联（审核通过、已发布、Viewer /get_published 能正常返回）
		// 其它状态：draft 草稿 / pending_audit 审核中 / rejected 审核未通过 / deleted 已删除，都不可关联
		const ALLOWED_PUBLISHED_STATUS = new Set(['active'])
		const filtered = isArray ? rawList.filter(item => {
			const s = String((item && item.status) || '').trim()
			return ALLOWED_PUBLISHED_STATUS.has(s)
		}) : []
		homepagePickerList.value = filtered

		// 空列表但有数据 → 提示用户实际 status 分布，帮他区分"没主页"还是"主页都未审核通过"
		if (!filtered.length && (isArray && rawList.length)) {
			setTimeout(() => {
				uni.showModal({
					title: '关联主页提示',
					content:
						'后端返回了 ' + rawList.length + ' 条主页，但都不是已发布状态(active)。\n' +
						'实际状态分布：' + statusText + '\n' +
						'只有审核通过（status=active）的主页才能被关联。',
					showCancel: false,
					confirmText: '知道了',
				})
			}, 300)
		} else if (!isArray) {
			setTimeout(() => {
				uni.showModal({
					title: '关联主页提示',
					content:
						'接口返回未成功解析成数组，请检查字段名。\n' +
						'resp.data 类型：' + typeof (resp && resp.data) + '\n' +
						'resp.data keys：' + Object.keys((resp && resp.data) || {}).join(','),
					showCancel: false,
					confirmText: '知道了',
				})
			}, 300)
		}
	} catch (err) {
		console.error('[关联主页调试] 请求异常', err)
		uni.showToast({ title: '加载我的主页失败', icon: 'none' })
	} finally {
		homepagePickerLoading.value = false
	}
}
function openHomepagePicker() {
	homepagePickerVisible.value = true
	try {
		if (homepagePickerPopupRef.value && typeof homepagePickerPopupRef.value.open === 'function') {
			homepagePickerPopupRef.value.open()
		}
	} catch (_) {}
	loadMyPublishedHomepages()
}
function closeHomepagePicker() {
	homepagePickerVisible.value = false
	try {
		if (homepagePickerPopupRef.value && typeof homepagePickerPopupRef.value.close === 'function') {
			homepagePickerPopupRef.value.close()
		}
	} catch (_) {}
}
function selectHomepageItem(item) {
	const homepageId = String(item?.homepage_id || '').trim()
	if (!homepageId) return
	pendingUpload.value.linkedHomepageId = homepageId
	pendingUpload.value.linkedHomepageTitle = String(item?.title || '未命名主页').trim()
	uni.showToast({ title: '已关联主页', icon: 'success' })
	closeHomepagePicker()
}
function clearLinkedHomepage() {
	pendingUpload.value.linkedHomepageId = ''
	pendingUpload.value.linkedHomepageTitle = ''
	uni.showToast({ title: '已清除关联主页', icon: 'none' })
}
function jumpToHomepageViewer(homepageId, homepageTitle) {
	const safeId = String(homepageId || '').trim()
	const safeTitle = String(homepageTitle || '').trim()
	console.log('[查看关联主页] jumpToHomepageViewer 触发', {
		homepageId: safeId,
		homepageTitle: safeTitle,
		platform: uni.getSystemInfoSync?.()?.platform,
	})
	if (!safeId) {
		uni.showToast({ title: '关联主页标识无效', icon: 'none' })
		return
	}
	const viewerH5Url = (APP_CONFIG.pagesBaseUrl || '') + '/' + encodeURIComponent(safeId)
	const title = safeTitle ? `打开「${safeTitle}」` : '打开关联主页'
	// ---------- H5 ----------
	// #ifdef H5
	// 重要：必须在用户点击手势的同步调用栈内执行跳转/打开新窗口，否则 setTimeout 后 window.open(_blank) 会被浏览器当成弹窗拦截（无报错、无效果）
	// 这里优先用当前页跳转（不被拦截），同时尝试备用新窗口打开方案
	let didOpen = false
	try {
		if (window && typeof window.open === 'function') {
			const win = window.open(viewerH5Url, '_blank', 'noopener,noreferrer')
			if (win) {
				didOpen = true
			} else {
				// 返回 null = 被浏览器拦截
				console.warn('[查看关联主页] window.open 被拦截，降级为当前页跳转', viewerH5Url)
			}
		}
	} catch (err) {
		console.warn('[查看关联主页] window.open 抛异常，降级当前页跳转', err)
	}
	if (!didOpen) {
		try {
			if (window && window.location && window.location.href !== undefined) {
				window.location.href = viewerH5Url
				didOpen = true
			}
		} catch (err) {
			console.error('[查看关联主页] location.href 跳转失败', err)
		}
	}
	if (didOpen) return
	// H5 兜底（比如非浏览器环境 window.open/location 都不支持）
	gotoCopyFallback(viewerH5Url, title)
	return
	// #endif
	// ---------- 微信小程序 ----------
	// #ifdef MP-WEIXIN
	try {
		uni.navigateTo({
			url: '/pages/discover/mySpace/mySpaceWebview?home_id=' + encodeURIComponent(safeId),
			success: () => console.log('[查看关联主页] 小程序 navigateTo 成功'),
			fail: (err) => {
				console.error('[查看关联主页] 小程序 navigateTo 失败', err)
				// 兼容失败降级：用复制 + 提示
				gotoCopyFallback(viewerH5Url, title)
			},
		})
		return
	} catch (err) {
		console.error('[查看关联主页] 小程序 navigateTo 抛异常', err)
	}
	// #endif
	// ---------- 其它端（APP / 非微信小程序 / H5 兜底） ----------
	gotoCopyFallback(viewerH5Url, title)
}
function gotoCopyFallback(url, title) {
	uni.showToast({ title: '正在复制主页链接...', icon: 'none', duration: 800 })
	try {
		uni.setClipboardData({
			data: url,
			success: () => {
				setTimeout(() => {
					uni.showModal({
						title: title || '关联主页链接已复制',
						content: `链接已复制，可粘贴到浏览器打开：\n${url}`,
						showCancel: false,
						confirmText: '知道了',
					})
				}, 400)
			},
			fail: (err) => {
				console.error('[查看关联主页] 复制剪贴板失败', err)
				setTimeout(() => {
					uni.showModal({
						title: title || '关联主页链接',
						content: `无法自动跳转，请手动复制链接后在浏览器打开：\n${url}`,
						showCancel: false,
						confirmText: '好的',
					})
				}, 400)
			},
		})
	} catch (err) {
		console.error('[查看关联主页] setClipboardData 抛异常', err)
		setTimeout(() => {
			uni.showModal({
				title: '关联主页链接',
				content: `无法自动跳转，请在浏览器手动访问：\n${url}`,
				showCancel: false,
			})
		}, 400)
	}
}
function viewRelatedHomepage() {
	const id = String(activeImageItem.value?.link_homepage_id || '').trim()
	const title = String(activeImageItem.value?.link_homepage_title || '').trim()
	console.log('[查看关联主页] viewRelatedHomepage 触发', {
		id,
		title,
		hasId: Boolean(id),
		activeImageItem: activeImageItem.value ? {
			homepage_id: activeImageItem.value.link_homepage_id,
			homepage_title: activeImageItem.value.link_homepage_title,
		} : null,
	})
	if (!id) {
		uni.showToast({ title: '当前图片没有关联主页', icon: 'none' })
		return
	}
	// 先执行跳转（保持在用户点击的同步栈内，避免 setTimeout 后 window.open 被浏览器拦截）
	jumpToHomepageViewer(id, title)
	// 再关面板，不影响跳转逻辑
	setTimeout(() => closeImageActionPanel(), 100)
}
function copyRelatedHomepageLink() {
	const id = String(activeImageItem.value?.link_homepage_id || '').trim()
	const title = String(activeImageItem.value?.link_homepage_title || '').trim()
	console.log('[复制关联主页] 触发', { id, title, hasId: Boolean(id) })
	if (!id) {
		uni.showToast({ title: '当前图片没有关联主页', icon: 'none' })
		return
	}
	const viewerH5Url = (APP_CONFIG.pagesBaseUrl || 'https://pages.iyouwc.cn') + '/' + encodeURIComponent(id)
	const modalTitle = title ? `「${title}」链接` : '关联主页链接'
	uni.setClipboardData({
		data: viewerH5Url,
		success: () => {
			setTimeout(() => {
				uni.showModal({
					title: '链接已复制',
					content: `个人主页链接已复制，可在微信或浏览器中粘贴打开：\n${viewerH5Url}`,
					showCancel: false,
					confirmText: '好的',
				})
			}, 300)
		},
		fail: (err) => {
			console.error('[复制关联主页] 复制失败', err)
			uni.showModal({
				title: modalTitle,
				content: `复制失败，请手动复制以下链接：\n${viewerH5Url}`,
				showCancel: false,
			})
		},
	})
}
// 结束主页关联相关函数

async function loadRelationEvents(uid) {
	eventPickerLoading.value = true
	eventOptions.value = []
	try {
		const careerResponse = await httpRequest('/get_career_list', { get_uid: uid, uid }, { showErrorToast: false })
		if (careerResponse.code !== 200) {
			uni.showToast({ title: careerResponse.message || '获取可关联事迹失败', icon: 'none' })
			return false
		}
		const careerList = careerResponse.career_list || careerResponse.data?.career_list || []
		const eventIds = careerList.map(item => String(item?.event_id || '').trim()).filter(Boolean)
		if (!eventIds.length) {
			eventOptions.value = []
			return true
		}
		const eventsResponse = await httpRequest('/get_events', { event_ids: eventIds }, { showErrorToast: false })
		const eventList = eventsResponse.data?.event_list || eventsResponse.event_list || []
		if (eventsResponse.code === 200 && Array.isArray(eventList) && eventList.length) {
			eventOptions.value = eventList
			return true
		}
		const fallbackList = await Promise.all(eventIds.map(async eventId => {
			const eventResponse = await httpRequest('/get_event', { event_id: eventId }, { showErrorToast: false })
			return eventResponse.code === 200 ? eventResponse.event_data || null : null
		}))
		eventOptions.value = fallbackList.filter(Boolean)
		return true
	} finally {
		eventPickerLoading.value = false
	}
}

async function handleUserPickerConfirm(uidList = []) {
	const selectedUid = String(Array.isArray(uidList) ? uidList[0] || '' : '').trim()
	if (!selectedUid) return
	if (pickerMode.value === 'career' && !manageableUidSet.value.has(selectedUid)) {
		uni.showToast({ title: '只能选择你有管理权限的人物', icon: 'none' })
		return
	}
	const userinfo = getCachedUser(selectedUid) || { uid: selectedUid }
	selectedRelationUser.value = userinfo
	if (pickerMode.value === 'career') {
		await openCareerLinkModePopup(userinfo)
		return
	}
	const loaded = await loadRelationEvents(selectedUid)
	if (!loaded) return
	if (!eventOptions.value.length) {
		uni.showToast({ title: '该人物暂无可关联事迹', icon: 'none' })
		return
	}
	userPickerVisible.value = false
	setTimeout(() => {
		eventPickerPopupRef.value?.open()
	}, 30)
	selectedRelationUser.value = userinfo
	pendingUpload.value = {
		...pendingUpload.value,
		linkCareer: false,
		linkExperience: false,
		relatedPerson: selectedUid,
		relatedEvent: '',
		relatedUserName: getDisplayName(userinfo),
		relatedUserAvatar: getDisplayAvatar(userinfo),
		relatedEventTitle: '',
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
	}
}

function closeEventPickerPopup() {
	eventPickerPopupRef.value?.close()
}

function openImageActionPanel(item) {
	if (item?.is_background) return
	activeImageItem.value = item || null
	imageActionPopupRef.value?.open()
}

function closeImageActionPanel() {
	imageActionPopupRef.value?.close()
}

function startAdjustCurrentImage() {
	if (!canDeleteCurrentImage.value || !activeImageItem.value) return
	closeImageActionPanel()
	prepareExistingImageAdjust(activeImageItem.value)
}

function startAdjustMyImage(item = {}) {
	myImageMoreMenuId.value = ''
	closeQuickLocatePopup()
	prepareExistingImageAdjust(item)
}

function getMyImageMenuKey(item = {}) {
	return String(item.image_id || item.background_group_id || '').trim()
}

function toggleMyImageMoreMenu(item = {}) {
	const menuKey = getMyImageMenuKey(item)
	if (!menuKey) return
	myImageMoreMenuId.value = myImageMoreMenuId.value === menuKey ? '' : menuKey
}

function handleMyImageMoreAdjust(item = {}) {
	myImageMoreMenuId.value = ''
	if (item.is_background) {
		startAdjustBackgroundGroup(item)
		return
	}
	startAdjustMyImage(item)
}

function handleMyImageMoreDelete(item = {}) {
	myImageMoreMenuId.value = ''
	if (item.is_background) {
		deleteBackgroundGroup(item)
		return
	}
	deleteMyImage(item)
}

async function startAdjustBackgroundGroup(item = {}) {
	myImageMoreMenuId.value = ''
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '调整背景图',
			content: '背景图分割在上传时已固定，调整时只能修改整组位置和显示大小，分割不可修改。',
			confirmText: '继续调整',
			success: resolve,
			fail: () => resolve({ confirm: false })
		})
	})
	if (!confirmResult.confirm) return
	closeQuickLocatePopup()
	prepareBackgroundGroupAdjust(item)
}

async function deleteBackgroundGroup(item = {}) {
	myImageMoreMenuId.value = ''
	const groupId = String(item.background_group_id || '').trim()
	if (!groupId) {
		uni.showToast({ title: '背景图组标识缺失', icon: 'none' })
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '删除背景图',
			content: '删除后会移除该背景图的所有分片和 OSS 文件，是否继续？',
			confirmText: '删除',
			confirmColor: '#dc2626',
			success: resolve,
			fail: () => resolve({ confirm: false })
		})
	})
	if (!confirmResult.confirm) return
	const response = await httpRequest('/delete_engraving_background_group', {
		background_group_id: groupId,
	}, { showErrorToast: false })
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '删除背景图失败', icon: 'none' })
		return
	}
	if (String(pendingUpload.value.backgroundGroupId || '').trim() === groupId) {
		resetPendingUpload()
	}
	myImageList.value = myImageList.value.filter(imageItem => String(imageItem.background_group_id || '').trim() !== groupId)
	uni.showToast({ title: '背景图已删除', icon: 'success' })
	await refreshVisibleEngravings()
}

function handleConnectLine() {
	closeImageActionPanel()
	connectLineType.value = 'straight'
	nearbyImages.value = []
	connectLinePopupRef.value?.open()
	loadNearbyImages()
}

function closeConnectLinePopup() {
	connectLinePopupRef.value?.close()
}

function isImageConnected(targetImageId) {
	const lineList = Array.isArray(activeImageItem.value?.line_list) ? activeImageItem.value.line_list : []
	return lineList.some(item => String(item.target_image_id || '') === String(targetImageId || ''))
}

function getConnectedLineType(targetImageId) {
	const lineList = Array.isArray(activeImageItem.value?.line_list) ? activeImageItem.value.line_list : []
	const found = lineList.find(item => String(item.target_image_id || '') === String(targetImageId || ''))
	if (!found) return ''
	const typeMap = { straight: '直线', smooth_curve_up: '单曲线（上）', smooth_curve_down: '单曲线（下）', s_curve: 'S型曲线', polyline_up: '折线（上）', polyline_down: '折线（下）' }
	return typeMap[found.line_type] || found.line_type || ''
}

async function loadNearbyImages() {
	nearbyLoading.value = true
	try {
		const response = await httpRequest('/get_nearby_my_engraving_images', {
			image_id: activeImageItem.value?.image_id,
			range_x: 1000,
			range_y: 2000,
		}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '查找附近图片失败', icon: 'none' })
			return
		}
		nearbyImages.value = Array.isArray(response.data?.list) ? response.data.list : []
	} finally {
		nearbyLoading.value = false
	}
}

async function handleConnectLineTo(targetItem) {
	const imageId = String(activeImageItem.value?.image_id || '').trim()
	const targetImageId = String(targetItem?.image_id || '').trim()
	if (!imageId || !targetImageId) return
	const response = await httpRequest('/save_engraving_line', {
		image_id: imageId,
		target_image_id: targetImageId,
		line_type: connectLineType.value,
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '连线失败', icon: 'none' })
		return
	}
	uni.showToast({ title: '连线成功', icon: 'success' })
	await refreshVisibleEngravings()
	closeConnectLinePopup()
}

async function handleDeleteConnectLine(targetItem) {
	const imageId = String(activeImageItem.value?.image_id || '').trim()
	const targetImageId = String(targetItem?.image_id || '').trim()
	if (!imageId || !targetImageId) return
	const response = await httpRequest('/delete_engraving_line', {
		image_id: imageId,
		target_image_id: targetImageId,
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '取消连线失败', icon: 'none' })
		return
	}
	uni.showToast({ title: '已取消连线', icon: 'success' })
	await refreshVisibleEngravings()
	closeConnectLinePopup()
}

async function viewImage() {
	const imageUrl = String(activeImageItem.value?.image_url || '').trim()
	if (!imageUrl) {
		uni.showToast({ title: '图片地址为空', icon: 'none' })
		return
	}
	closeImageActionPanel()
	await previewCachedImageUrls({ urls: [imageUrl], current: imageUrl })
}

function viewRelatedCareer() {
	const uid = String(activeImageItem.value?.related_person_career || activeImageItem.value?.related_person || '').trim()
	if (!uid) {
		uni.showToast({ title: '关联生涯不存在', icon: 'none' })
		return
	}
	const shareId = String(activeImageItem.value?.related_share_id || '').trim()
	closeImageActionPanel()
	if (shareId) {
		uni.navigateTo({ url: `/pages/career/shareView?share_id=${encodeURIComponent(shareId)}` })
		return
	}
	uni.navigateTo({ url: `/pages/career/careerDetail?uid=${encodeURIComponent(uid)}` })
}

function viewRelatedEvent() {
	const eventId = String(activeImageItem.value?.related_event || '').trim()
	if (!eventId) {
		uni.showToast({ title: '关联事迹不存在', icon: 'none' })
		return
	}
	closeImageActionPanel()
	uni.navigateTo({ url: `/pages/career/eventDetail?event_id=${encodeURIComponent(eventId)}` })
}

function viewRelatedOrgCareer() {
	const orgId = String(activeImageItem.value?.related_org_career || '').trim()
	if (!orgId) {
		uni.showToast({ title: '关联组织生涯不存在', icon: 'none' })
		return
	}
	const shareId = String(activeImageItem.value?.related_org_career_share_id || '').trim()
	closeImageActionPanel()
	if (shareId) {
		uni.navigateTo({ url: `/pages/career/shareView?share_id=${encodeURIComponent(shareId)}` })
		return
	}
	uni.navigateTo({ url: `/pages/career/careerDetail?type=organization&org_id=${encodeURIComponent(orgId)}` })
}

function viewRelatedOrgEvent() {
	const eventId = String(activeImageItem.value?.related_org_event_id || '').trim()
	if (!eventId) {
		uni.showToast({ title: '关联组织事件不存在', icon: 'none' })
		return
	}
	closeImageActionPanel()
	uni.navigateTo({ url: `/pages/career/eventDetail?event_id=${encodeURIComponent(eventId)}` })
}

function openReportPopup() {
	selectedReportTypeIndex.value = 0
	reportContent.value = ''
	closeImageActionPanel()
	reportPopupRef.value?.open()
}

function handleReportTypeChange(event) {
	selectedReportTypeIndex.value = Number(event?.detail?.value || 0)
}

async function confirmReport() {
	const imageId = String(activeImageItem.value?.image_id || '').trim()
	if (!imageId) {
		uni.showToast({ title: '未选中图片', icon: 'none' })
		return
	}
	const response = await httpRequest('/report_image', {
		image_id: imageId,
		report_type: reportTypeOptions[selectedReportTypeIndex.value]?.value || 'other',
		report_content: String(reportContent.value || '').trim() || '无',
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '举报失败', icon: 'none' })
		return
	}
	reportPopupRef.value?.close()
	uni.showToast({ title: '举报成功', icon: 'success' })
}

async function deleteCurrentImage() {
	const imageId = String(activeImageItem.value?.image_id || '').trim()
	const deleted = await deleteNormalImageById(imageId)
	if (!deleted) return
	closeImageActionPanel()
	uni.showToast({ title: '删除成功', icon: 'success' })
	await refreshVisibleEngravings()
}

async function deleteMyImage(item = {}) {
	myImageMoreMenuId.value = ''
	const imageId = String(item?.image_id || '').trim()
	const deleted = await deleteNormalImageById(imageId)
	if (!deleted) return
	myImageList.value = myImageList.value.filter(imageItem => String(imageItem.image_id || '').trim() !== imageId)
	uni.showToast({ title: '删除成功', icon: 'success' })
	await refreshVisibleEngravings()
}

async function deleteNormalImageById(imageId) {
	if (!imageId) {
		uni.showToast({ title: '图片标识缺失', icon: 'none' })
		return false
	}
	const confirmRes = await new Promise(resolve => {
		uni.showModal({
			title: '确认删除',
			content: '删除后将无法恢复，是否继续？',
			confirmText: '删除',
			confirmColor: '#dc2626',
			success: resolve,
			fail: () => resolve({ confirm: false })
		})
	})
	if (!confirmRes.confirm) return false
	const response = await httpRequest('/delete_of_my_image', { image_id: imageId })
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '删除失败', icon: 'none' })
		return false
	}
	return true
}

function selectExperienceEvent(item) {
	pendingUpload.value = {
		...pendingUpload.value,
		linkCareer: false,
		linkExperience: true,
		relatedCareerMode: 'all',
		relatedCareerShareId: '',
		relatedCareerShareTitle: '',
		relatedEvent: String(item?.event_id || '').trim(),
		relatedEventTitle: String(item?.title || '无标题事迹').trim(),
		linkOrgCareer: false,
		linkOrgEvent: false,
		relatedOrgCareerMode: 'all',
		relatedOrgCareerShareId: '',
		relatedOrgCareerShareTitle: '',
		relatedOrgId: '',
		relatedOrgName: '',
		relatedOrgEventId: '',
		relatedOrgEventTitle: '',
	}
	closeEventPickerPopup()
}

async function refreshVisibleEngravings() {
	loading.value = true
	lastRequestedShowX.value = Number(showX.value || 0)
	lastRequestedShowY.value = Number(showY.value || 0)
	const viewportWorldWidth = windowWidth.value / getSafeScale()
	const viewportWorldHeight = windowHeight.value / getSafeScale()
	const response = await httpRequest('/get_engraving_list', {
		showMinX: showX.value - viewportWorldWidth,
		showMaxX: showX.value + viewportWorldWidth * 2,
		showMinY: showY.value - viewportWorldHeight,
		showMaxY: showY.value + viewportWorldHeight * 2,
	}, {
		showErrorToast: false
	}).finally(() => {
		loading.value = false
	})
	if (response.code !== 200) {
		engravingList.value = []
		uni.showToast({ title: response.message || '加载雕刻内容失败', icon: 'none' })
		return
	}
	engravingList.value = Array.isArray(response.data?.list)
		? response.data.list.map(item => {
			const safeWidth = Math.max(Number(item.width || 0), 72)
			const safeHeight = Math.max(Number(item.height || 0), 72)
			const renderX = toLoadedRenderX(item.x)
			const renderY = toLoadedRenderY(item.y)
			const isCircle = String(item.style || '').trim() === 'circle'
			const circleSize = Math.min(safeWidth, safeHeight)
			return {
				...item,
				worldX: Number(item.x || 0),
				worldY: Number(item.y || 0),
				renderX,
				renderY,
				styleObject: isCircle
					? {
						left: `${renderX + (safeWidth - circleSize) / 2}px`,
						top: `${renderY + (safeHeight - circleSize) / 2}px`,
						width: `${circleSize}px`,
						height: `${circleSize}px`
					}
					: {
						left: `${renderX}px`,
						top: `${renderY}px`,
						width: `${safeWidth}px`,
						height: `${safeHeight}px`
					}
			}
		})
		: []
}

function resolveImageInfo(src) {
	return new Promise((resolve, reject) => {
		uni.getImageInfo({ src, success: resolve, fail: reject })
	})
}

async function settleViewport(nextState = {}) {
	const hadPending = pendingUpload.value.visible
	let pendingScreenX = 0
	let pendingScreenY = 0
	if (hadPending) {
		const oldScale = getSafeScale()
		pendingScreenX = Number(offsetX.value || 0) + Number(pendingUpload.value.left || 0) * oldScale
		pendingScreenY = Number(offsetY.value || 0) + Number(pendingUpload.value.top || 0) * oldScale
	}
	scale.value = getSafeScale(nextState.scale ?? scale.value)
	showX.value = Number(nextState.showX ?? showX.value)
	showY.value = Number(nextState.showY ?? showY.value)
	inputShowX.value = String(Math.round(showX.value))
	inputShowY.value = String(Math.round(showY.value))
	persistViewportPosition()
	await refreshVisibleEngravings()
	resetCanvasViewport()
	if (hadPending) {
		const newScale = getSafeScale()
		pendingUpload.value = {
			...pendingUpload.value,
			left: (pendingScreenX - Number(offsetX.value || 0)) / newScale,
			top: (pendingScreenY - Number(offsetY.value || 0)) / newScale,
		}
		clampPendingUploadToScreen()
	}
}

async function resetToOrigin() {
	await settleViewport({ showX: 0, showY: 0, scale: 1 })
}

async function handleQuickJump() {
	const nextX = Number(String(inputShowX.value || '').trim() || 0)
	const nextY = Number(String(inputShowY.value || '').trim() || 0)
	await settleViewport({ showX: nextX, showY: nextY, scale: scale.value })
}

async function handleCoordinateBlur() {
	await handleQuickJump()
}

function openQuickLocatePopup() {
	quickLocatePopupRef.value?.open()
}

function closeQuickLocatePopup() {
	myImageMoreMenuId.value = ''
	classicPositionPanelVisible.value = false
	quickLocatePopupRef.value?.close()
}

function openCanvasStylePopup() {
	canvasStyleSwitcherVisible.value = true
}

function closeCanvasStylePopup() {
	canvasStyleSwitcherVisible.value = false
}

function closeSharePopup() {
	sharePopupVisible.value = false
}

async function openSharePopup() {
	sharePopupVisible.value = true
	sharePopupLoading.value = true
	shareQrcodeBase64.value = ''
	try {
		const response = await httpRequest('/get_engraving_qrcode', {
			center_x: shareCenterX.value,
			center_y: shareCenterY.value,
			client_platform: getClientPlatform(),
		}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '二维码生成失败', icon: 'none' })
			return
		}
		shareQrcodeBase64.value = String(response.data?.qrcode_base64 || '').trim()
	} finally {
		sharePopupLoading.value = false
	}
}

function parseSharedCenterPosition(options = {}) {
	const safeOptions = options && typeof options === 'object' ? options : {}
	const rawScene = decodeURIComponent(String(safeOptions.scene || '').trim())
	const rawCenterX = String(safeOptions.center_x || safeOptions.x || '').trim()
	const rawCenterY = String(safeOptions.center_y || safeOptions.y || '').trim()
	let centerX = Number(rawCenterX)
	let centerY = Number(rawCenterY)
	// 注意：Number('') === 0，必须额外判断非空，否则没传参数时会被当成 (0,0) 返回，缓存坐标就永远用不上
	if (rawCenterX !== '' && rawCenterY !== '' && Number.isFinite(centerX) && Number.isFinite(centerY)) {
		return { centerX, centerY }
	}
	const sceneText = rawScene.startsWith('g=') ? rawScene.slice(2) : rawScene
	const sceneMatch = sceneText.match(/^(-?\d+)_(-?\d+)$/)
	if (!sceneMatch) {
		return null
	}
	centerX = Number(sceneMatch[1])
	centerY = Number(sceneMatch[2])
	if (!Number.isFinite(centerX) || !Number.isFinite(centerY)) {
		return null
	}
	return { centerX, centerY }
}

function buildViewportStateFromCenter(centerX = 0, centerY = 0, nextScale = 1) {
	const safeScale = getSafeScale(nextScale)
	return {
		showX: Number(centerX || 0) - windowWidth.value / (2 * safeScale),
		showY: Number(centerY || 0) - windowHeight.value / (2 * safeScale),
		scale: safeScale,
	}
}

function selectCanvasStyle(styleId) {
	const safeStyleId = String(styleId || '').trim()
	if (!CANVAS_STYLE_PRESETS.some(item => item.id === safeStyleId)) return
	canvasStyleId.value = safeStyleId
	persistViewportPosition()
	closeCanvasStylePopup()
}

function toggleImageAuthorInfo() {
	hideImageAuthorInfo.value = !hideImageAuthorInfo.value
	persistViewportPosition()
}

async function jumpToOrigin() {
	await settleViewport({
		showX: -windowWidth.value / 2,
		showY: -windowHeight.value / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
}

async function jumpToHomeCoord() {
	if (!homeCoordLoaded.value) {
		uni.showToast({ title: '专属坐标加载中，请稍后', icon: 'none' })
		return
	}
	await settleViewport({
		showX: Number(homeCoordX.value) - windowWidth.value / 2,
		showY: Number(homeCoordY.value) - windowHeight.value / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
}

async function loadHomeCoord() {
	try {
		const response = await httpRequest('/get_engraving_home_coord', {}, { showErrorToast: false })
		if (response.code === 200 && response.data) {
			homeCoordX.value = Number(response.data.home_x || 0)
			homeCoordY.value = Number(response.data.home_y || 0)
			homeCoordIsNew.value = response.data.is_new === true
			homeCoordLoaded.value = true
			if (homeCoordIsNew.value) {
				uni.showModal({
					title: '专属坐标',
					content: `已为您分配专属画布坐标（${homeCoordX.value}, ${homeCoordY.value}），您可以在此位置开始您的创作，后续可通过「快速跳转」一键回到这里`,
					showCancel: false,
					confirmText: '知道了',
				})
			}
			return { homeX: homeCoordX.value, homeY: homeCoordY.value, isNew: homeCoordIsNew.value }
		}
	} catch (e) {
		console.error('[专属坐标] 加载失败', e)
	}
	homeCoordX.value = 0
	homeCoordY.value = 0
	homeCoordLoaded.value = true
	return { homeX: 0, homeY: 0, isNew: false }
}

function toggleClassicPositionPanel() {
	classicPositionPanelVisible.value = !classicPositionPanelVisible.value
	if (classicPositionPanelVisible.value) {
		myImagePanelVisible.value = false
	}
}

async function jumpToClassicPosition(item) {
	if (!item) return
	await settleViewport({
		showX: Number(item.x || 0) - windowWidth.value / 2,
		showY: Number(item.y || 0) - windowHeight.value / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
}

async function jumpToRandomPosition() {
	const randomX = Math.round((Math.random() - 0.5) * canvasWidth.value * 3)
	const randomY = Math.round((Math.random() - 0.5) * canvasHeight.value * 3)
	await settleViewport({
		showX: randomX - windowWidth.value / 2,
		showY: randomY - windowHeight.value / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
}

async function loadMyImages() {
	myImageMoreMenuId.value = ''
	if (myImagePanelVisible.value && myImageLoaded.value && !myImageLoading.value) {
		myImagePanelVisible.value = false
		return
	}
	myImagePanelVisible.value = true
	classicPositionPanelVisible.value = false
	myImageLoading.value = true
	try {
		const response = await httpRequest('/get_all_of_my_image', {}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '获取我的图片失败', icon: 'none' })
			myImageList.value = []
			return
		}
		const list = response.data?.list || response.list || []
		myImageList.value = normalizeMyImageList(Array.isArray(list) ? list : [])
		myImageLoaded.value = true
	} finally {
		myImageLoading.value = false
	}
}

function normalizeMyImageList(list = []) {
	const result = []
	const backgroundGroupMap = new Map()
	list.forEach(item => {
		if (!item?.is_background) {
			result.push(item)
			return
		}
		const groupId = String(item.background_group_id || '').trim()
		if (!groupId) {
			result.push(item)
			return
		}
		const existing = backgroundGroupMap.get(groupId)
		const itemX = Number(item.x ?? item.worldX ?? 0)
		const itemY = Number(item.y ?? item.worldY ?? 0)
		if (!existing) {
			backgroundGroupMap.set(groupId, {
				...item,
				image_id: `background-${groupId}`,
				x: itemX,
				y: itemY,
				worldX: itemX,
				worldY: itemY,
				width: Math.max(Number(item.background_width || item.width || 0), 150),
				height: Math.max(Number(item.background_height || item.height || 0), 72),
				created_at: item.created_at,
			})
			return
		}
		const minX = Math.min(Number(existing.x || 0), itemX)
		const minY = Math.min(Number(existing.y || 0), itemY)
		backgroundGroupMap.set(groupId, {
			...existing,
			x: minX,
			y: minY,
			worldX: minX,
			worldY: minY,
		})
	})
	return [...backgroundGroupMap.values(), ...result]
}

async function jumpToMyImage(item) {
	myImageMoreMenuId.value = ''
	if (!item) return
	const imageX = Number(item.x ?? item.worldX ?? 0)
	const imageY = Number(item.y ?? item.worldY ?? 0)
	const imageWidth = Math.max(Number(item.width || 0), 0)
	const imageHeight = Math.max(Number(item.height || 0), 0)
	await settleViewport({
		showX: imageX - windowWidth.value / 2 + imageWidth / 2,
		showY: imageY - windowHeight.value / 2 + imageHeight / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
}

async function handleUploadImage() {
	if (uploading.value) return
	const uid = getCurrentUid()
	if (!uid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	uni.showActionSheet({
		itemList: ['上传普通图片', '上传背景图'],
		success: result => {
			if (Number(result.tapIndex) === 1) {
				handleUploadBackgroundImage()
				return
			}
			handleUploadNormalImage()
		}
	})
}

async function handleUploadNormalImage() {
	if (uploading.value) return
	const uid = getCurrentUid()
	if (!uid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	uploading.value = true
	try {
		const chooseResult = await chooseLocalImagesForPreview({ count: 1 })
		if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
			return
		}
		const localFile = chooseResult.data[0] || {}
		const localPath = String(localFile.filePath || '').trim()
		if (!localPath) {
			uni.showToast({ title: '选择图片失败', icon: 'none' })
			return
		}
		const imageInfo = await resolveImageInfo(localPath)
		preparePendingUploadPreview({
			localPath,
			ratio: Number((Number(imageInfo.height || 1) / Number(imageInfo.width || 1)) || 1),
		})
	} catch (error) {
		const errorMessage = String(error?.errMsg || error?.message || '')
		if (!errorMessage.includes('cancel') && !errorMessage.includes('denied')) {
			uni.showToast({ title: '选择图片失败', icon: 'none' })
		}
	} finally {
		uploading.value = false
	}
}

function getPointerPoint(event) {
	return getTouchPoint(event) || getMousePoint(event)
}

function handlePendingStart(event) {
	const point = getPointerPoint(event)
	if (!point || !pendingUpload.value.visible) return
	pendingDrag.value = {
		startX: point.x,
		startY: point.y,
		baseLeft: pendingUpload.value.left,
		baseTop: pendingUpload.value.top,
	}
}

async function handleUploadBackgroundImage() {
	if (uploading.value) return
	const uid = getCurrentUid()
	if (!uid) {
		uni.showToast({ title: '请先登录', icon: 'none' })
		return
	}
	const confirmResult = await new Promise(resolve => {
		uni.showModal({
			title: '上传背景图',
			content: '背景图只作为区域底图展示，画布上不能直接点击。保存后可在“我上传的图片”中调整背景位置和大小。',
			confirmText: '选择图片',
			success: resolve,
			fail: () => resolve({ confirm: false })
		})
	})
	if (!confirmResult.confirm) return
	uploading.value = true
	try {
		const chooseResult = await chooseLocalImagesForPreview({ count: 1 })
		if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
			return
		}
		const localFile = chooseResult.data[0] || {}
		const localPath = String(localFile.filePath || '').trim()
		if (!localPath) {
			uni.showToast({ title: '选择图片失败', icon: 'none' })
			return
		}
		const imageInfo = await resolveImageInfo(localPath)
		await settleViewport({ showX: showX.value, showY: showY.value, scale: minScale })
		preparePendingBackgroundPreview({
			localPath,
			ratio: Number((Number(imageInfo.height || 1) / Number(imageInfo.width || 1)) || 1),
			originalWidth: Number(imageInfo.width || 0),
			originalHeight: Number(imageInfo.height || 0),
		})
	} catch (error) {
		const errorMessage = String(error?.errMsg || error?.message || '')
		if (!errorMessage.includes('cancel') && !errorMessage.includes('denied')) {
			uni.showToast({ title: '选择图片失败', icon: 'none' })
		}
	} finally {
		uploading.value = false
	}
}

function getPendingWorldRect() {
	const currentScale = getSafeScale()
	return {
		x: Number(showX.value || 0) + Number(pendingUpload.value.left || 0) + Number(offsetX.value || 0) / currentScale,
		y: Number(showY.value || 0) + Number(pendingUpload.value.top || 0) + Number(offsetY.value || 0) / currentScale,
		width: Math.max(Number(pendingUpload.value.width || 0), 72),
		height: Math.max(Number(pendingUpload.value.height || 0), 72),
	}
}

function getBackgroundTileRect(totalWidth, totalHeight, rows, cols, row, col) {
	const baseTileWidth = Math.floor(totalWidth / cols)
	const baseTileHeight = Math.floor(totalHeight / rows)
	return {
		width: Math.max(col === cols - 1 ? totalWidth - baseTileWidth * col : baseTileWidth, 1),
		height: Math.max(row === rows - 1 ? totalHeight - baseTileHeight * row : baseTileHeight, 1),
	}
}

function drawCanvasAsync(ctx) {
	return new Promise(resolve => ctx.draw(false, () => resolve()))
}

function canvasToTempFilePathAsync(options = {}) {
	return new Promise((resolve, reject) => {
		uni.canvasToTempFilePath({ ...options, success: resolve, fail: reject })
	})
}

async function cropBackgroundTileToTempFile({ localPath, sourceWidth, sourceHeight, rows, cols, row, col, outputWidth, outputHeight }) {
	cropCanvasWidth.value = outputWidth
	cropCanvasHeight.value = outputHeight
	await nextTick()
	const ctx = uni.createCanvasContext('backgroundCropCanvas')
	const sx = Math.floor(sourceWidth / cols * col)
	const sy = Math.floor(sourceHeight / rows * row)
	const sw = col === cols - 1 ? sourceWidth - sx : Math.floor(sourceWidth / cols)
	const sh = row === rows - 1 ? sourceHeight - sy : Math.floor(sourceHeight / rows)
	ctx.clearRect(0, 0, outputWidth, outputHeight)
	ctx.drawImage(localPath, sx, sy, sw, sh, 0, 0, outputWidth, outputHeight)
	await drawCanvasAsync(ctx)
	const result = await canvasToTempFilePathAsync({
		canvasId: 'backgroundCropCanvas',
		x: 0,
		y: 0,
		width: outputWidth,
		height: outputHeight,
		destWidth: outputWidth,
		destHeight: outputHeight,
		fileType: 'png',
		quality: 1,
	})
	return String(result.tempFilePath || '').trim()
}

async function cropBackgroundImageToTiles(localPath, rows, cols, totalWidth, totalHeight) {
	const imageInfo = await resolveImageInfo(localPath)
	const sourceWidth = Number(imageInfo.width || pendingUpload.value.backgroundOriginalWidth || totalWidth)
	const sourceHeight = Number(imageInfo.height || pendingUpload.value.backgroundOriginalHeight || totalHeight)
	const tiles = []
	for (let row = 0; row < rows; row += 1) {
		for (let col = 0; col < cols; col += 1) {
			const rect = getBackgroundTileRect(totalWidth, totalHeight, rows, cols, row, col)
			const path = await cropBackgroundTileToTempFile({
				localPath,
				sourceWidth,
				sourceHeight,
				rows,
				cols,
				row,
				col,
				outputWidth: rect.width,
				outputHeight: rect.height,
			})
			if (!path) throw new Error('背景图裁剪失败')
			tiles.push({
				path,
				name: `background_${rows}x${cols}_${row}_${col}.png`,
				contentType: 'image/png',
				row,
				col,
				width: rect.width,
				height: rect.height,
			})
		}
	}
	return { tiles, sourceWidth, sourceHeight }
}

async function cleanupUploadedBackgroundTiles(uploadedItems = []) {
	for (const item of uploadedItems) {
		const uploadFileId = String(item?.upload_file_id || '').trim()
		const url = String(item?.url || '').trim()
		if (!uploadFileId && !url) continue
		try {
			await deleteUploadedOssFile({ upload_file_id: uploadFileId, url })
		} catch (error) {
			console.warn('清理背景图分片失败', error)
		}
	}
}

async function confirmPendingBackgroundUpload() {
	if (!pendingUpload.value.visible || saving.value) return
	saving.value = true
	let uploadedItems = []
	try {
		const uid = getCurrentUid()
		if (!uid) {
			uni.showToast({ title: '请先登录', icon: 'none' })
			return
		}
		const rect = getPendingWorldRect()
		const split = calculateBackgroundAutoSplit(rect.width, rect.height)
		const rows = split.rows
		const cols = split.cols
		if (hasLocalPositionConflict(rect.x, rect.y, rect.width, rect.height, '', { backgroundOnly: true })) {
			uni.showToast({ title: '当前位置已有背景图，不能摆放', icon: 'none' })
			return
		}
		const checkResponse = await httpRequest('/check_engraving_background_position', rect, { showErrorToast: false })
		if (checkResponse.code !== 200) {
			uni.showToast({ title: checkResponse.message || '当前位置已有背景图，不能摆放', icon: 'none' })
			return
		}
		const localPath = String(pendingUpload.value.localPath || '').trim()
		const cropResult = await cropBackgroundImageToTiles(localPath, rows, cols, Math.round(rect.width), Math.round(rect.height))
		const uploadResult = await uploadFilesWithOss({
			files: cropResult.tiles.map(tile => ({ path: tile.path, name: tile.name, contentType: tile.contentType })),
			biz_type: 'engraving',
			of_uid: uid,
		})
		if (!uploadResult.success || !Array.isArray(uploadResult.data) || uploadResult.data.length !== cropResult.tiles.length) {
			uni.showToast({ title: uploadResult.message || '上传背景图失败', icon: 'none' })
			return
		}
		uploadedItems = uploadResult.data
		const saveResponse = await httpRequest('/save_engraving_background_batch', {
			x: rect.x,
			y: rect.y,
			width: rect.width,
			height: rect.height,
			source_width: cropResult.sourceWidth,
			source_height: cropResult.sourceHeight,
			split_rows: rows,
			split_cols: cols,
			items: cropResult.tiles.map((tile, index) => ({
				row: tile.row,
				col: tile.col,
				upload_file_id: String(uploadedItems[index]?.upload_file_id || '').trim(),
				image_url: String(uploadedItems[index]?.url || '').trim(),
			})),
		}, { showErrorToast: false })
		if (saveResponse.code !== 200) {
			await cleanupUploadedBackgroundTiles(uploadedItems)
			uni.showToast({ title: saveResponse.message || '保存背景图失败', icon: 'none' })
			return
		}
		resetPendingUpload()
		uni.showToast({ title: '背景图已保存', icon: 'success' })
		await refreshVisibleEngravings()
	} catch (error) {
		if (uploadedItems.length) await cleanupUploadedBackgroundTiles(uploadedItems)
		uni.showToast({ title: String(error?.message || '保存背景图失败'), icon: 'none' })
	} finally {
		saving.value = false
	}
}

async function confirmPendingBackgroundAdjust() {
	if (!pendingUpload.value.visible || saving.value) return
	saving.value = true
	try {
		const groupId = String(pendingUpload.value.backgroundGroupId || '').trim()
		if (!groupId) {
			uni.showToast({ title: '背景图组标识缺失', icon: 'none' })
			return
		}
		const rect = getPendingWorldRect()
		if (hasLocalPositionConflict(rect.x, rect.y, rect.width, rect.height, '', { backgroundOnly: true, excludeBackgroundGroupId: groupId })) {
			uni.showToast({ title: '当前位置已有背景图，不能摆放', icon: 'none' })
			return
		}
		const response = await httpRequest('/update_engraving_background_group', {
			background_group_id: groupId,
			x: rect.x,
			y: rect.y,
			width: rect.width,
			height: rect.height,
		}, { showErrorToast: false })
		if (response.code !== 200) {
			uni.showToast({ title: response.message || '调整背景图失败', icon: 'none' })
			return
		}
		resetPendingUpload()
		uni.showToast({ title: '背景图已调整', icon: 'success' })
		await refreshVisibleEngravings()
	} finally {
		saving.value = false
	}
}

function handlePendingMove(event) {
	const point = getPointerPoint(event)
	if (!point || !pendingDrag.value || !pendingUpload.value.visible) return
	const deltaX = (point.x - pendingDrag.value.startX) / getSafeScale()
	const deltaY = (point.y - pendingDrag.value.startY) / getSafeScale()
	pendingUpload.value = {
		...pendingUpload.value,
		left: pendingDrag.value.baseLeft + deltaX,
		top: pendingDrag.value.baseTop + deltaY,
	}
}

function handlePendingEnd() {
	pendingDrag.value = null
}

function cancelPendingUpload() {
	resetPendingUpload()
}

async function confirmPendingUpload() {
	if (!pendingUpload.value.visible || saving.value) return
	if (pendingUpload.value.mode === 'background-create') {
		await confirmPendingBackgroundUpload()
		return
	}
	if (pendingUpload.value.mode === 'background-edit') {
		await confirmPendingBackgroundAdjust()
		return
	}
	saving.value = true
	try {
		const uid = getCurrentUid()
		if (!uid) {
			uni.showToast({ title: '请先登录', icon: 'none' })
			return
		}
		const rect = getPendingWorldRect()
		const x = rect.x
		const y = rect.y
		if (hasLocalPositionConflict(x, y, pendingUpload.value.width, pendingUpload.value.height, pendingUpload.value.imageId)) {
			uni.showToast({ title: '当前位置已有图片，不能摆放', icon: 'none' })
			return
		}
		let response = null
		if (pendingUpload.value.mode === 'edit') {
			const imageId = String(pendingUpload.value.imageId || '').trim()
			if (!imageId) {
				uni.showToast({ title: '图片标识缺失', icon: 'none' })
				return
			}
			response = await httpRequest('/update_engraving_image', {
				image_id: imageId,
				x,
				y,
				width: pendingUpload.value.width,
				height: pendingUpload.value.height,
				style: pendingUpload.value.style,
				related_person: pendingUpload.value.relatedPerson,
				related_event: pendingUpload.value.relatedEvent,
				related_person_career: pendingUpload.value.linkCareer ? pendingUpload.value.relatedPerson : '',
				related_person_event: pendingUpload.value.linkExperience ? pendingUpload.value.relatedPerson : '',
				related_share_id: pendingUpload.value.relatedCareerMode === 'selected' ? pendingUpload.value.relatedCareerShareId : '',
				related_share_title: pendingUpload.value.relatedCareerMode === 'selected' ? pendingUpload.value.relatedCareerShareTitle : '',
				link_homepage_id: pendingUpload.value.linkedHomepageId || '',
				link_homepage_title: pendingUpload.value.linkedHomepageTitle || '',
				related_org_career: pendingUpload.value.linkOrgCareer ? pendingUpload.value.relatedOrgId : '',
				related_org_event: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgId : '',
				related_org_event_id: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgEventId : '',
				related_org_event_title: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgEventTitle : '',
				related_org_name: pendingUpload.value.relatedOrgName || '',
				related_org_career_share_id: pendingUpload.value.linkOrgCareer && pendingUpload.value.relatedOrgCareerMode === 'selected' ? pendingUpload.value.relatedOrgCareerShareId : '',
				related_org_career_share_title: pendingUpload.value.linkOrgCareer && pendingUpload.value.relatedOrgCareerMode === 'selected' ? pendingUpload.value.relatedOrgCareerShareTitle : '',
			})
		} else {
			const localPath = String(pendingUpload.value.localPath || '').trim()
			if (!localPath) {
				uni.showToast({ title: '图片数据异常', icon: 'none' })
				return
			}
			const uploadResult = await uploadFilesWithOss({
				files: [{ path: localPath }],
				biz_type: 'engraving',
				of_uid: uid,
			})
			if (!uploadResult.success || !Array.isArray(uploadResult.data) || !uploadResult.data.length) {
				uni.showToast({ title: uploadResult.message || '上传图片失败', icon: 'none' })
				return
			}
			const uploadedItem = uploadResult.data[0] || {}
			const imageUrl = String(uploadedItem.url || '').trim()
			const uploadFileId = String(uploadedItem.upload_file_id || '').trim()
			if (!imageUrl || !uploadFileId) {
				uni.showToast({ title: '上传结果无效', icon: 'none' })
				return
			}
			response = await httpRequest('/engraving_image', {
				upload_file_id: uploadFileId,
				image_url: imageUrl,
				x,
				y,
				width: pendingUpload.value.width,
				height: pendingUpload.value.height,
				style: pendingUpload.value.style,
				related_person: pendingUpload.value.relatedPerson,
				related_event: pendingUpload.value.relatedEvent,
				related_person_career: pendingUpload.value.linkCareer ? pendingUpload.value.relatedPerson : '',
				related_person_event: pendingUpload.value.linkExperience ? pendingUpload.value.relatedPerson : '',
				related_share_id: pendingUpload.value.relatedCareerMode === 'selected' ? pendingUpload.value.relatedCareerShareId : '',
				related_share_title: pendingUpload.value.relatedCareerMode === 'selected' ? pendingUpload.value.relatedCareerShareTitle : '',
				link_homepage_id: pendingUpload.value.linkedHomepageId || '',
				link_homepage_title: pendingUpload.value.linkedHomepageTitle || '',
				related_org_career: pendingUpload.value.linkOrgCareer ? pendingUpload.value.relatedOrgId : '',
				related_org_event: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgId : '',
				related_org_event_id: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgEventId : '',
				related_org_event_title: pendingUpload.value.linkOrgEvent ? pendingUpload.value.relatedOrgEventTitle : '',
				related_org_name: pendingUpload.value.relatedOrgName || '',
				related_org_career_share_id: pendingUpload.value.linkOrgCareer && pendingUpload.value.relatedOrgCareerMode === 'selected' ? pendingUpload.value.relatedOrgCareerShareId : '',
				related_org_career_share_title: pendingUpload.value.linkOrgCareer && pendingUpload.value.relatedOrgCareerMode === 'selected' ? pendingUpload.value.relatedOrgCareerShareTitle : '',
			})
		}
		if (response.code !== 200) {
			uni.showToast({ title: response.message || (pendingUpload.value.mode === 'edit' ? '更新雕刻内容失败' : '保存雕刻内容失败'), icon: 'none' })
			return
		}
		const successTitle = pendingUpload.value.mode === 'edit' ? '调整成功' : '已加入画布'
		resetPendingUpload()
		uni.showToast({ title: successTitle, icon: 'success' })
		await refreshVisibleEngravings()
	} finally {
		saving.value = false
	}
}

function getTouchPoint(event) {
	const touch = event?.touches?.[0] || event?.changedTouches?.[0]
	if (!touch) return null
	return { x: Number(touch.clientX || touch.pageX || 0), y: Number(touch.clientY || touch.pageY || 0) }
}

function getTwoTouchInfo(event) {
	const touches = event?.touches
	if (!touches || touches.length < 2) return null
	const t1 = touches[0]
	const t2 = touches[1]
	const x1 = Number(t1.clientX || t1.pageX || 0)
	const y1 = Number(t1.clientY || t1.pageY || 0)
	const x2 = Number(t2.clientX || t2.pageX || 0)
	const y2 = Number(t2.clientY || t2.pageY || 0)
	const dx = x2 - x1
	const dy = y2 - y1
	return {
		distance: Math.sqrt(dx * dx + dy * dy),
		centerX: (x1 + x2) / 2,
		centerY: (y1 + y2) / 2,
	}
}

function startPinch(touchInfo) {
	if (!touchInfo) return
	const s = getSafeScale()
	const curOx = Number(offsetX.value || 0)
	const curOy = Number(offsetY.value || 0)
	const curSx = Number(showX.value || 0)
	const curSy = Number(showY.value || 0)
	// 记录双指开始时屏幕中心点对应的世界坐标，作为缩放锚点
	const cwX = (windowWidth.value - curOx) / s + curSx - canvasWidth.value / 2
	const cwY = (windowHeight.value - curOy) / s + curSy - canvasHeight.value / 2
	// 立即转换到基准偏移模式（steady state），视觉无跳跃（数学等价）
	offsetX.value = getBaselineOffsetX()
	offsetY.value = getBaselineOffsetY()
	showX.value = cwX - windowWidth.value / (2 * s)
	showY.value = cwY - windowHeight.value / (2 * s)
	pinchState.value = {
		lastDistance: touchInfo.distance,
		centerWorldX: cwX,
		centerWorldY: cwY,
	}
	// 开始双指缩放时取消单指拖拽
	dragState.value = null
}

function movePinch(touchInfo) {
	if (!touchInfo || !pinchState.value) return
	const { distance } = touchInfo
	const lastDist = Number(pinchState.value.lastDistance || 0)
	if (lastDist < 1) {
		pinchState.value.lastDistance = distance
		return
	}
	const ratio = distance / lastDist
	const nextScale = getSafeScale(getSafeScale() * ratio)
	if (Math.abs(nextScale - getSafeScale()) < 0.001) {
		pinchState.value.lastDistance = distance
		return
	}

	// 以屏幕中心为锚点缩放：缩放前后屏幕中心对应的世界坐标保持不变
	const cwX = pinchState.value.centerWorldX
	const cwY = pinchState.value.centerWorldY
	const newShowX = cwX - windowWidth.value / (2 * nextScale)
	const newShowY = cwY - windowHeight.value / (2 * nextScale)

	scale.value = nextScale
	showX.value = newShowX
	showY.value = newShowY
	// 使用基准偏移（steady state 渲染），保证印记位置正确
	offsetX.value = getBaselineOffsetX()
	offsetY.value = getBaselineOffsetY()

	pinchState.value.lastDistance = distance
}

function endPinch() {
	pinchState.value = null
}

function getMousePoint(event) {
	if (event?.clientX === undefined) return null
	return { x: Number(event.clientX || 0), y: Number(event.clientY || 0) }
}

function startDrag(point) {
	if (!point) return
	isAtBoundary.value = false
	dragState.value = {
		startX: point.x,
		startY: point.y,
		lastX: point.x,
		lastY: point.y,
		startShowX: Number(showX.value || 0),
		startShowY: Number(showY.value || 0),
		startOffsetX: Number(offsetX.value || 0),
		startOffsetY: Number(offsetY.value || 0)
	}
}

function moveDrag(point) {
	if (!point || !dragState.value) return
	const deltaX = point.x - dragState.value.startX
	const deltaY = point.y - dragState.value.startY
	const scaleRatio = getSafeScale()
	const constrained = checkBoundaries(dragState.value.startOffsetX + deltaX, dragState.value.startOffsetY + deltaY)
	dragState.value.lastX = point.x
	dragState.value.lastY = point.y

	offsetX.value = constrained.offsetX
	offsetY.value = constrained.offsetY

	const offsetDeltaX = constrained.offsetX - dragState.value.startOffsetX
	const offsetDeltaY = constrained.offsetY - dragState.value.startOffsetY
	showX.value = dragState.value.startShowX - offsetDeltaX / scaleRatio
	showY.value = dragState.value.startShowY - offsetDeltaY / scaleRatio
	inputShowX.value = String(Math.round(showX.value))
	inputShowY.value = String(Math.round(showY.value))
	clampPendingUploadToScreen()
}


async function endDrag() {
	if (!dragState.value) return
	const requestDx = Number(showX.value || 0) - Number(lastRequestedShowX.value || 0)
	const requestDy = Number(showY.value || 0) - Number(lastRequestedShowY.value || 0)
	const distance = Math.sqrt(requestDx * requestDx + requestDy * requestDy)
	const shouldRefresh = distance >= VIEWPORT_REFRESH_THRESHOLD || isAtBoundary.value
	if (shouldRefresh) {
		await settleViewport({ showX: showX.value, showY: showY.value, scale: scale.value })
	} else {
		persistViewportPosition()
	}
	dragState.value = null
	isAtBoundary.value = false
}

function handleTouchStart(event) {
	const twoTouch = getTwoTouchInfo(event)
	if (twoTouch) {
		startPinch(twoTouch)
		return
	}
	startDrag(getTouchPoint(event))
}

function handleTouchMove(event) {
	const twoTouch = getTwoTouchInfo(event)
	if (twoTouch && pinchState.value) {
		movePinch(twoTouch)
		return
	}
	if (twoTouch && !pinchState.value) {
		// 第二根手指按下，开始捏合缩放
		startPinch(twoTouch)
		return
	}
	// 单指拖动（仅在没有捏合状态时）
	if (!pinchState.value) {
		moveDrag(getTouchPoint(event))
	}
}

async function handleTouchEnd(event) {
	// 如果还有手指在屏幕上，检查是否从双指变为单指
	const remainingTouches = event?.touches
	if (remainingTouches && remainingTouches.length >= 1 && pinchState.value) {
		// 双指变单指：结束缩放，同步坐标显示，不开始新拖拽避免跳动
		await finishPinch()
		dragState.value = null
		return
	}
	// 所有手指抬起
	if (pinchState.value) {
		await finishPinch()
		return
	}
	await endDrag()
}

async function finishPinch() {
	endPinch()
	inputShowX.value = String(Math.round(showX.value))
	inputShowY.value = String(Math.round(showY.value))
	clampPendingUploadToScreen()
	const requestDx = Number(showX.value || 0) - Number(lastRequestedShowX.value || 0)
	const requestDy = Number(showY.value || 0) - Number(lastRequestedShowY.value || 0)
	const distance = Math.sqrt(requestDx * requestDx + requestDy * requestDy)
	if (distance >= VIEWPORT_REFRESH_THRESHOLD || isAtBoundary.value) {
		await settleViewport({ showX: showX.value, showY: showY.value, scale: scale.value })
	} else {
		persistViewportPosition()
	}
	isAtBoundary.value = false
}

function handleMouseStart(event) {
	startDrag(getMousePoint(event))
}

function handleMouseMove(event) {
	moveDrag(getMousePoint(event))
}

async function handleMouseEnd() {
	await endDrag()
}

async function applyScale(nextScale) {
	const previousScale = getSafeScale()
	const safeScale = getSafeScale(nextScale)
	if (Math.abs(safeScale - previousScale) < 0.001) return
	const centerWorldX = Number(showX.value || 0) + windowWidth.value / (2 * previousScale)
	const centerWorldY = Number(showY.value || 0) + windowHeight.value / (2 * previousScale)
	const nextShowX = centerWorldX - windowWidth.value / (2 * safeScale)
	const nextShowY = centerWorldY - windowHeight.value / (2 * safeScale)
	await settleViewport({ showX: nextShowX, showY: nextShowY, scale: safeScale })
}

async function zoomIn() {
	await applyScale(Number((scale.value + zoomStep).toFixed(2)))
}

async function zoomOut() {
	await applyScale(Number((scale.value - zoomStep).toFixed(2)))
}

onLoad(async (options = {}) => {
	const systemInfo = uni.getSystemInfoSync()
	windowWidth.value = Number(systemInfo.windowWidth || 375)
	windowHeight.value = Number(systemInfo.windowHeight || 667)
	restoreDisplayPreferences()
	setCanvasSize()
	const cachedViewport = restoreViewportPosition()
	const sharedCenterPosition = parseSharedCenterPosition(options)
	// 提前加载专属坐标（快速定位弹窗需要展示）
	const homeResult = await loadHomeCoord()
	// 优先级：URL 带的坐标（分享/跳转链接）> 本地缓存的中心坐标（用户上次离开位置）> 专属坐标
	if (sharedCenterPosition) {
		await settleViewport(buildViewportStateFromCenter(sharedCenterPosition.centerX, sharedCenterPosition.centerY, cachedViewport.scale || 1))
		return
	}
	if (cachedViewport.hasCenterCache || Number.isFinite(cachedViewport.centerX)) {
		await settleViewport(buildViewportStateFromCenter(cachedViewport.centerX, cachedViewport.centerY, cachedViewport.scale || 1))
		return
	}
	// 无缓存坐标，使用专属坐标
	await settleViewport(buildViewportStateFromCenter(homeResult.homeX, homeResult.homeY, cachedViewport.scale || 1))
})

// 页面隐藏（切后台 / 被新页面覆盖）时再存一次，避免 onUnload 不触发时丢失最后位置
onHide(() => {
	try { persistViewportPosition() } catch (e) { /* ignore */ }
})

// 页面销毁时强制保存最后视口坐标
onUnload(() => {
	try { persistViewportPosition() } catch (e) { /* ignore */ }
})
</script>

<style scoped>
.engraving-page {
	width: 100vw;
	height: 100vh;
	overflow: hidden;
	background:
		radial-gradient(circle at top left, rgba(255, 243, 220, 0.8), transparent 24%),
		linear-gradient(180deg, #f8efe4 0%, #efe7dd 46%, #e8dfd5 100%);
}

.engraving-stage {
	position: relative;
	width: 100%;
	height: 100%;
	overflow: hidden;
}

.engraving-board {
	position: absolute;
	left: 0;
	top: 0;
	transform-origin: 0 0;
	background-color: #0a0a1a;
	background-image:
		radial-gradient(ellipse at 25% 30%, rgba(60, 30, 110, 0.25) 0%, transparent 55%),
		radial-gradient(ellipse at 65% 60%, rgba(20, 50, 130, 0.2) 0%, transparent 55%),
		radial-gradient(ellipse at 40% 12%, rgba(70, 20, 90, 0.18) 0%, transparent 40%),
		radial-gradient(ellipse at 80% 25%, rgba(40, 50, 140, 0.15) 0%, transparent 45%),
		radial-gradient(1px 1px at 5% 15%, rgba(255,255,255,0.9), transparent),
		radial-gradient(1.5px 1.5px at 12% 8%, rgba(255,255,255,0.85), transparent),
		radial-gradient(1px 1px at 20% 22%, rgba(255,255,255,0.75), transparent),
		radial-gradient(2px 2px at 28% 35%, rgba(255,255,255,0.9), transparent),
		radial-gradient(1px 1px at 35% 10%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1px 1px at 42% 28%, rgba(255,255,255,0.8), transparent),
		radial-gradient(1.5px 1.5px at 50% 18%, rgba(255,255,255,0.85), transparent),
		radial-gradient(1px 1px at 55% 45%, rgba(255,255,255,0.7), transparent),
		radial-gradient(2px 2px at 62% 12%, rgba(255,255,255,0.9), transparent),
		radial-gradient(1px 1px at 68% 38%, rgba(255,255,255,0.75), transparent),
		radial-gradient(1.5px 1.5px at 75% 20%, rgba(255,255,255,0.8), transparent),
		radial-gradient(1px 1px at 82% 32%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1px 1px at 88% 8%, rgba(255,255,255,0.85), transparent),
		radial-gradient(1.5px 1.5px at 93% 42%, rgba(255,255,255,0.75), transparent),
		radial-gradient(1px 1px at 8% 50%, rgba(255,255,255,0.65), transparent),
		radial-gradient(1px 1px at 18% 58%, rgba(255,255,255,0.7), transparent),
		radial-gradient(2px 2px at 25% 70%, rgba(255,255,255,0.85), transparent),
		radial-gradient(1px 1px at 33% 78%, rgba(255,255,255,0.65), transparent),
		radial-gradient(1.5px 1.5px at 45% 52%, rgba(255,255,255,0.75), transparent),
		radial-gradient(1px 1px at 52% 65%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1px 1px at 60% 75%, rgba(255,255,255,0.65), transparent),
		radial-gradient(2px 2px at 70% 58%, rgba(255,255,255,0.8), transparent),
		radial-gradient(1px 1px at 78% 70%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1.5px 1.5px at 85% 80%, rgba(255,255,255,0.75), transparent),
		radial-gradient(1px 1px at 15% 88%, rgba(255,255,255,0.65), transparent),
		radial-gradient(1px 1px at 38% 90%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1.5px 1.5px at 55% 85%, rgba(255,255,255,0.75), transparent),
		radial-gradient(1px 1px at 72% 88%, rgba(255,255,255,0.65), transparent),
		radial-gradient(2px 2px at 90% 55%, rgba(255,255,255,0.8), transparent),
		radial-gradient(1px 1px at 95% 72%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1px 1px at 2% 38%, rgba(255,255,255,0.65), transparent),
		radial-gradient(2px 2px at 48% 85%, rgba(255,255,255,0.85), transparent),
		radial-gradient(1px 1px at 15% 38%, rgba(255,255,255,0.7), transparent),
		radial-gradient(1.5px 1.5px at 82% 52%, rgba(255,255,255,0.75), transparent);
	box-shadow: inset 0 0 0 2px rgba(100, 130, 180, 0.1);
}

.engraving-line {
	position: absolute;
	height: 12px;
	transform-origin: left center;
	display: flex;
	align-items: center;
	z-index: 4;
	pointer-events: none;
}

.engraving-line-body {
	flex: 1;
	height: 3px;
	background: var(--engraving-line-color, #8B5E3C);
	border-radius: 3px;
}

.engraving-line-dot {
	width: 8px;
	height: 8px;
	border-radius: 50%;
	background: #C4966C;
	border: 2px solid #6B3A1F;
	flex-shrink: 0;
	z-index: 1;
}

.engraving-line-dot.start {
	margin-left: -4px;
}

.engraving-line-dot.end {
	margin-right: -4px;
}

.board-origin-mark {
	position: absolute;
	transform: translate(-50%, -50%);
	display: flex;
	align-items: center;
	gap: 12rpx;
	padding: 14rpx 18rpx;
	border-radius: 999rpx;
	background: rgba(74, 49, 33, 0.84);
	box-shadow: 0 12rpx 28rpx rgba(74, 49, 33, 0.18);
}

.origin-dot {
	width: 16rpx;
	height: 16rpx;
	border-radius: 50%;
	background: #ffd9a8;
}

.origin-text {
	font-size: 22rpx;
	font-weight: 600;
	color: #fff8ef;
}

.engraving-item {
	position: absolute;
	z-index: 6;
	overflow: hidden;
	border-radius: 24rpx;
	background: rgba(255, 251, 246, 0.96);
	box-shadow: 0 18rpx 42rpx rgba(85, 61, 41, 0.16);
	border: 2rpx solid rgba(136, 102, 72, 0.12);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
}

.engraving-background-item {
	z-index: 2;
	pointer-events: none;
	border-radius: 0;
	border: 0;
	box-shadow: none;
	background: transparent;
}

.pending-upload-card {
	position: absolute;
	overflow: hidden;
	border-radius: 30rpx;
	border: 4rpx solid rgba(255, 223, 172, 0.9);
	box-shadow: 0 0 0 6rpx rgba(175, 118, 54, 0.18), 0 18rpx 42rpx rgba(85, 61, 41, 0.18);
	box-sizing: border-box;
	background: rgba(255, 250, 242, 0.96);
	z-index: 12;
}

.pending-background-card {
	border-radius: 0;
	border-color: rgba(45, 111, 86, 0.85);
	box-shadow: 0 0 0 6rpx rgba(45, 111, 86, 0.16), 0 18rpx 42rpx rgba(33, 69, 54, 0.16);
}

.pending-adjusting-card {
	border: 6rpx solid rgba(37, 99, 235, 0.92);
	box-shadow: 0 0 0 8rpx rgba(37, 99, 235, 0.18), 0 18rpx 42rpx rgba(30, 64, 175, 0.2);
}

.pending-upload-card.engraving-style-circle,
.pending-upload-card.circle {
	border-radius: 9999px;
}

.pending-upload-image {
	width: 100%;
	height: 100%;
	display: block;
}

.pending-adjusting-card .pending-upload-image {
	opacity: 0.7;
}

.pending-upload-badge {
	position: absolute;
	left: 10rpx;
	top: 10rpx;
	padding: 8rpx 14rpx;
	border-radius: 999rpx;
	background: rgba(76, 51, 31, 0.76);
	font-size: 20rpx;
	font-weight: 700;
	color: #fff6ec;
}

.background-split-overlay {
	position: absolute;
	inset: 0;
	pointer-events: none;
}

.background-split-line {
	position: absolute;
	background: rgba(255, 255, 255, 0.86);
	box-shadow: 0 0 0 1rpx rgba(45, 111, 86, 0.42);
}

.background-split-line.vertical {
	top: 0;
	bottom: 0;
	width: 2rpx;
}

.background-split-line.horizontal {
	left: 0;
	right: 0;
	height: 2rpx;
}

.pending-config-panel {
	position: fixed;
	left: 0;
	right: 0;
	bottom: 0;
	padding: 20rpx 24rpx calc(20rpx + env(safe-area-inset-bottom));
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	z-index: 30;
	border-radius: 28rpx 28rpx 0 0;
}

.pending-config-section {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.pending-config-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.slider-title-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.slider-value {
	font-size: 22rpx;
	font-weight: 600;
	color: #8a4b2a;
}

.width-slider {
	margin: 0;
}

.relation-option-list {
	display: flex;
	flex-wrap: wrap;
	gap: 12rpx;
}

.background-auto-split-card {
	padding: 16rpx 18rpx;
	border-radius: 16rpx;
	background: rgba(45, 111, 86, 0.08);
	border: 2rpx solid rgba(45, 111, 86, 0.12);
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
}

.background-auto-split-main {
	font-size: 24rpx;
	font-weight: 700;
	color: #214536;
}

.background-auto-split-sub {
	font-size: 20rpx;
	color: #64748b;
}

.relation-option-item {
	padding: 14rpx 18rpx;
	border-radius: 18rpx;
	background: rgba(138, 109, 59, 0.08);
	border: 2rpx solid rgba(138, 109, 59, 0.1);
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.relation-option-item.active {
	background: rgba(255, 244, 228, 0.96);
	border-color: rgba(138, 109, 59, 0.22);
}

.relation-option-text {
	font-size: 22rpx;
	color: #6f4b32;
}

.linked-user-card {
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(255, 249, 241, 0.96);
	display: flex;
	align-items: center;
	gap: 14rpx;
}

.linked-user-avatar {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: #eadfce;
	flex-shrink: 0;
}

.linked-user-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.linked-user-label {
	font-size: 20rpx;
	color: #9a7d63;
}

.linked-user-name {
	font-size: 22rpx;
	font-weight: 700;
	color: #5d3d29;
}

.linked-user-extra {
	font-size: 20rpx;
	color: #7b6656;
	line-height: 1.6;
}

.linked-user-clear {
	font-size: 20rpx;
	color: #a75f25;
	flex-shrink: 0;
}

.linked-home-card .linked-home-icon {
	width: 64rpx;
	height: 64rpx;
	border-radius: 50%;
	background: rgba(166, 124, 82, 0.1);
	flex-shrink: 0;
	display: inline-flex;
	align-items: center;
	justify-content: center;
}

.frame-style-list {
	display: flex;
	gap: 12rpx;
}

.bottom-frame-style-list {
	justify-content: space-between;
}

.frame-style-item {
	flex: 1;
	padding: 3rpx 3rpx;
	border-radius: 10rpx;
	background: rgba(255, 249, 241, 0.9);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 4rpx;
}

.frame-style-item.active {
	border-color: rgba(167, 95, 37, 0.28);
	box-shadow: 0 10rpx 20rpx rgba(167, 95, 37, 0.08);
}

.frame-style-preview {
	width: 36rpx;
	height: 36rpx;
	border-radius: 10rpx;
	background: linear-gradient(180deg, #e8d8c3 0%, #c59d73 100%);
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 4rpx;
	box-sizing: border-box;
}

.frame-style-preview-inner {
	width: 100%;
	height: 100%;
	background: #fff9f2;
	border-radius: 7rpx;
	border: 2rpx solid rgba(111, 75, 50, 0.18);
	box-sizing: border-box;
}

.preview-circle {
	border-radius: 9999px;
}

.preview-circle .frame-style-preview-inner {
	border-radius: 9999px;
}

.preview-rounded .frame-style-preview-inner {
	border-radius: 10rpx;
}

.preview-none .frame-style-preview-inner {
	border-radius: 2rpx;
}

.frame-style-text {
	font-size: 16rpx;
	color: #6f4b32;
}

.event-picker-panel {
	background: #fffaf3;
	border-radius: 28rpx 28rpx 0 0;
	padding: 24rpx;
	max-height: 70vh;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.event-picker-header {
	display: flex;
	justify-content: space-between;
	gap: 16rpx;
}

.event-picker-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
}

.event-picker-subtitle {
	display: block;
	margin-top: 6rpx;
	font-size: 21rpx;
	line-height: 1.6;
	color: #8b7765;
}

.event-picker-close {
	padding: 4rpx;
}

.event-picker-scroll {
	max-height: 52vh;
}

.career-link-popup-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 60;
}

.career-link-popup-dialog {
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

.career-link-popup-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.career-link-popup-title {
	font-size: 30rpx;
	font-weight: 700;
	color: #5d4037;
}

.career-link-popup-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #9a7d63;
}

.career-link-popup-subtitle {
	font-size: 22rpx;
	line-height: 1.6;
	color: #8b7765;
}

.career-link-option-list {
	flex: 1;
	overflow-y: auto;
	display: flex;
	flex-direction: column;
	gap: 16rpx;
}

.career-link-option-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16rpx;
	padding: 18rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.career-link-option-card.active {
	background: rgba(138, 75, 42, 0.1);
	border-color: rgba(138, 75, 42, 0.3);
}

.career-link-option-main {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.career-link-option-title {
	font-size: 26rpx;
	font-weight: 700;
	color: #5d4037;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}

.career-link-option-desc {
	font-size: 22rpx;
	color: #9a7d63;
}

.career-link-share-panel {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.career-link-share-label {
	font-size: 24rpx;
	font-weight: 700;
	color: #6f4b32;
}

.career-link-share-status {
	padding: 32rpx 12rpx;
	text-align: center;
	font-size: 22rpx;
	color: #9a7d63;
	background: rgba(138, 75, 42, 0.04);
	border-radius: 18rpx;
}

.career-link-share-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.career-link-popup-actions {
	display: flex;
	gap: 12rpx;
	flex-shrink: 0;
}

.event-picker-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.event-picker-item {
	padding: 18rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12rpx;
}

.event-picker-main {
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.event-picker-name {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.event-picker-time {
	font-size: 20rpx;
	color: #8b7765;
}

.event-picker-empty {
	padding: 36rpx 18rpx;
	text-align: center;
	font-size: 22rpx;
	color: #8b7765;
}

.image-action-panel {
	background: #fffaf3;
	border-radius: 28rpx 28rpx 0 0;
	padding: 24rpx 24rpx calc(24rpx + env(safe-area-inset-bottom));
}

.image-action-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 18rpx;
}

.image-action-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
}

.image-action-preview {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(255, 249, 241, 0.96);
	margin-bottom: 18rpx;
}

.image-action-preview-img {
	width: 100rpx;
	height: 100rpx;
	border-radius: 16rpx;
	background: #eadfce;
	flex-shrink: 0;
}

.image-action-preview-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.image-action-preview-user {
	display: flex;
	align-items: center;
	gap: 8rpx;
}

.image-action-preview-avatar {
	width: 32rpx;
	height: 32rpx;
	border-radius: 50%;
	background: #eadfce;
	flex-shrink: 0;
}

.image-action-preview-name {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.image-action-preview-coord {
	font-size: 20rpx;
	color: #8b7765;
}

.image-action-preview-time {
	font-size: 20rpx;
	color: #8b7765;
}

.image-action-list {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
}

.action-row {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 12rpx;
	padding: 18rpx 20rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	font-size: 24rpx;
	font-weight: 600;
	color: #5d3d29;
}

.action-row:active {
	background: rgba(138, 109, 59, 0.08);
}

.action-row.danger {
	color: #dc2626;
}

.action-row.danger:active {
	background: rgba(220, 38, 38, 0.06);
}

.connect-line-panel {
	background: #fffaf3;
	border-radius: 28rpx 28rpx 0 0;
	padding: 24rpx 24rpx calc(24rpx + env(safe-area-inset-bottom));
	max-height: 80vh;
	display: flex;
	flex-direction: column;
}

.connect-line-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	margin-bottom: 16rpx;
	flex-shrink: 0;
}

.connect-line-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
}

.connect-line-close {
	width: 48rpx;
	height: 48rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 32rpx;
	color: #8b7765;
}

.connect-line-source {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 16rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	margin-bottom: 16rpx;
	flex-shrink: 0;
}

.connect-line-source-img {
	width: 72rpx;
	height: 72rpx;
	border-radius: 14rpx;
	background: #eadfce;
	flex-shrink: 0;
}

.connect-line-source-info {
	flex: 1;
	min-width: 0;
}

.connect-line-source-name {
	display: block;
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.connect-line-source-coord {
	display: block;
	margin-top: 4rpx;
	font-size: 20rpx;
	color: #8b7765;
}

.connect-line-section-label {
	display: block;
	font-size: 24rpx;
	font-weight: 600;
	color: #6f4b32;
	margin-bottom: 12rpx;
	flex-shrink: 0;
}

.connect-line-type-section {
	margin-bottom: 16rpx;
	flex-shrink: 0;
}

.connect-line-type-scroll {
	white-space: nowrap;
}

.connect-line-type-list {
	display: inline-flex;
	gap: 12rpx;
}

.connect-line-type-chip {
	padding: 12rpx 20rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	font-weight: 600;
	color: #6f4b32;
	background: rgba(255, 249, 241, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	white-space: nowrap;
}

.connect-line-type-chip.active {
	background: linear-gradient(135deg, #7b5033 0%, #b17645 100%);
	color: #fff7ef;
	border-color: transparent;
}

.connect-line-nearby {
	flex: 1;
	min-height: 0;
	display: flex;
	flex-direction: column;
}

.connect-line-list {
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	overflow-y: auto;
}

.connect-line-item {
	display: flex;
	align-items: center;
	gap: 14rpx;
	padding: 14rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
}

.connect-line-item-img {
	width: 64rpx;
	height: 64rpx;
	border-radius: 14rpx;
	background: #eadfce;
	flex-shrink: 0;
}

.connect-line-item-info {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 4rpx;
}

.connect-line-item-name {
	font-size: 22rpx;
	font-weight: 600;
	color: #5d3d29;
}

.connect-line-item-coord {
	font-size: 20rpx;
	color: #8b7765;
}

.connect-line-item-linked {
	font-size: 18rpx;
	color: #0f766e;
}

.connect-line-action {
	padding: 12rpx 22rpx;
	border-radius: 999rpx;
	font-size: 22rpx;
	font-weight: 600;
	flex-shrink: 0;
}

.connect-line-action.connect {
	background: linear-gradient(135deg, #7b5033 0%, #b17645 100%);
	color: #fff7ef;
}

.connect-line-action.cancel {
	background: rgba(220, 38, 38, 0.08);
	color: #dc2626;
}

.connect-line-empty {
	padding: 40rpx 18rpx;
	text-align: center;
	font-size: 22rpx;
	color: #8b7765;
}

.report-submit-btn::after {
	border: none;
}

.report-modal {
	width: 620rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: #fffaf3;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.report-modal-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
	text-align: center;
}

.report-picker-display {
	padding: 20rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	font-size: 22rpx;
	color: #5d3d29;
}

.report-textarea {
	width: 100%;
	min-height: 180rpx;
	padding: 18rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	font-size: 22rpx;
	line-height: 1.7;
	color: #5d3d29;
	box-sizing: border-box;
}

.report-submit-btn {
	height: 78rpx;
	line-height: 78rpx;
	border: none;
	border-radius: 22rpx;
	background: linear-gradient(135deg, #b7793f 0%, #9a5a24 100%);
	font-size: 24rpx;
	font-weight: 700;
	color: #fff8ef;
}

.quick-locate-modal {
	width: 660rpx;
	max-height: 76vh;
	padding: 24rpx;
	border-radius: 28rpx;
	background: #fffaf3;
	box-sizing: border-box;
}

.quick-locate-scroll {
	max-height: 68vh;
}

.quick-locate-header {
	display: flex;
	justify-content: space-between;
	gap: 16rpx;
	margin-bottom: 18rpx;
}

.quick-locate-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
}

.quick-locate-subtitle {
	display: block;
	margin-top: 6rpx;
	font-size: 21rpx;
	line-height: 1.6;
	color: #8b7765;
}

.quick-action-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.quick-action-card {
	width: 100%;
	padding: 18rpx;
	border: none;
	border-radius: 20rpx;
	background: rgba(255, 249, 241, 0.96);
	display: flex;
	align-items: center;
	gap: 14rpx;
	text-align: left;
}

.quick-action-card::after,
.my-image-action::after {
	border: none;
}

.quick-action-copy {
	display: flex;
	flex-direction: column;
	gap: 6rpx;
	min-width: 0;
}

.quick-action-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.quick-action-desc {
	font-size: 20rpx;
	line-height: 1.6;
	color: #8b7765;
}

.my-image-panel {
	margin-top: 14rpx;
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.my-image-card {
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(255, 249, 241, 0.96);
	display: flex;
	gap: 14rpx;
	align-items: center;
}

.my-image-thumb {
	width: 110rpx;
	height: 110rpx;
	border-radius: 18rpx;
	background: #eadfce;
	flex-shrink: 0;
}

.my-image-meta,
.classic-position-main {
	flex: 1;
	min-width: 0;
	display: flex;
	align-items: center;
	justify-content: space-around;
	gap: 16rpx;
}

.my-image-copy {
	flex: 1;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.my-image-title-row {
	display: flex;
	align-items: center;
	gap: 8rpx;
	min-width: 0;
}

.my-image-type-tag {
	flex-shrink: 0;
	padding: 4rpx 10rpx;
	border-radius: 999rpx;
	background: rgba(143, 100, 65, 0.12);
	font-size: 18rpx;
	font-weight: 700;
	color: #8f6441;
}

.my-image-type-tag.background {
	background: rgba(45, 111, 86, 0.12);
	color: #2d6f56;
}

.my-image-coord,
.classic-position-coord {
	font-size: 22rpx;
	font-weight: 700;
	color: #5d3d29;
}

.my-image-time {
	font-size: 20rpx;
	color: #8b7765;
}

.my-image-actions,
.classic-position-actions {
	flex-shrink: 0;
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.my-image-actions.stacked-actions {
	flex-direction: column;
	align-items: stretch;
	gap: 8rpx;
}

.my-image-actions.compact-actions {
	position: relative;
	align-items: center;
	gap: 8rpx;
}

.my-image-action {
	width: 104rpx;
	height: 78rpx;
	line-height: 78rpx;
	padding: 0 18rpx;
	border: none;
	border-radius: 22rpx;
	background: linear-gradient(135deg, #8f6441 0%, #6f452a 100%);
	font-size: 22rpx;
	font-weight: 700;
	color: #fff7ef;
}

.my-image-empty {
	padding: 28rpx 18rpx;
	text-align: center;
	font-size: 22rpx;
	color: #8b7765;
}

.classic-position-card {
	justify-content: space-between;
}

.classic-position-title-wrap {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.classic-position-tag {
	padding: 6rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(15, 118, 110, 0.12);
	font-size: 18rpx;
	font-weight: 700;
	color: #0f766e;
}

.classic-position-title {
	font-size: 24rpx;
	font-weight: 700;
	color: #5d3d29;
}

.engraving-style-circle {
	border-radius: 9999px;
}

.engraving-style-rounded {
	border-radius: 30rpx;
}

.engraving-style-none {
	border-radius: 12rpx;
}

.my-image-action.compact {
	width: 92rpx;
	height: 52rpx;
	line-height: 52rpx;
	padding: 0 12rpx;
	border-radius: 16rpx;
	font-size: 20rpx;
}

.my-image-more-wrap {
	position: relative;
	width: 52rpx;
	height: 52rpx;
	flex-shrink: 0;
}

.my-image-more-btn {
	width: 52rpx;
	height: 52rpx;
	line-height: 44rpx;
	padding: 0;
	border: none;
	border-radius: 16rpx;
	background: rgba(93, 61, 41, 0.1);
	font-size: 26rpx;
	font-weight: 800;
	color: #5d3d29;
}

.my-image-more-btn::after {
	border: none;
}

.my-image-more-menu {
	position: absolute;
	right: 0;
	top: 60rpx;
	width: 150rpx;
	padding: 8rpx;
	border-radius: 16rpx;
	background: #fffaf2;
	box-shadow: 0 12rpx 34rpx rgba(85, 61, 41, 0.18);
	z-index: 60;
}

.my-image-more-item {
	height: 54rpx;
	line-height: 54rpx;
	padding: 0 14rpx;
	border-radius: 12rpx;
	font-size: 22rpx;
	font-weight: 700;
	color: #5d3d29;
	white-space: nowrap;
}

.my-image-more-item.danger {
	color: #dc2626;
}

.engraving-background-item.engraving-style-circle,
.engraving-background-item.engraving-style-rounded,
.engraving-background-item.engraving-style-none {
	border-radius: 0;
}

.engraving-item-image {
	width: 100%;
	height: 100%;
	display: block;
}

.engraving-item-meta {
	position: absolute;
	left: 8rpx;
	right: 8rpx;
	bottom: 8rpx;
	height: 44rpx;
	padding: 0 12rpx;
	border-radius: 16rpx;
	background: rgba(48, 33, 24, 0.72);
	display: flex;
	align-items: center;
	gap: 10rpx;
	box-sizing: border-box;
	overflow: hidden;
}

.my-image-action.background-adjust {
	width: 136rpx;
	background: linear-gradient(135deg, #2d6f56 0%, #214536 100%);
}

.my-image-action.normal-adjust {
	width: 136rpx;
	background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
}

.my-image-action.background-delete {
	width: 136rpx;
	background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%);
}

.my-image-action.normal-delete {
	width: 136rpx;
	background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%);
}

.stacked-actions .my-image-action {
	width: 136rpx;
	height: 48rpx;
	line-height: 48rpx;
	padding: 0 12rpx;
	border-radius: 14rpx;
	font-size: 20rpx;
}

.background-crop-canvas {
	position: fixed;
	left: -9999px;
	top: -9999px;
	pointer-events: none;
	opacity: 0;
}

.engraving-item-name {
	flex: 1;
	min-width: 0;
	font-size: 20rpx;
	font-weight: 700;
	color: #fff6ec;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.engraving-item-coord,
.engraving-item-time {
	min-width: 0;
	font-size: 18rpx;
	color: rgba(255, 246, 236, 0.82);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.engraving-item-coord {
	max-width: 42%;
}

.engraving-item-time {
	max-width: 28%;
}

.board-empty-card {
	position: absolute;
	left: 50%;
	top: 50%;
	transform: translate(-50%, -50%);
	width: 420rpx;
	padding: 28rpx;
	border-radius: 24rpx;
	background: rgba(255, 251, 246, 0.96);
	box-shadow: 0 18rpx 42rpx rgba(85, 61, 41, 0.12);
	border: 2rpx solid rgba(136, 102, 72, 0.1);
	display: flex;
	flex-direction: column;
	gap: 10rpx;
	text-align: center;
}

.board-empty-title {
	font-size: 28rpx;
	font-weight: 700;
	color: #5d3d29;
}

.board-empty-desc {
	font-size: 23rpx;
	line-height: 1.7;
	color: #7b6656;
}

.top-zoom-group {
	position: fixed;
	right: 24rpx;
	top: 32rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	z-index: 20;
}

.style-switch-btn {
	width: 78rpx;
	height: 78rpx;
	border-radius: 24rpx;
	background: rgba(255, 250, 243, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.14);
	box-shadow: 0 12rpx 28rpx rgba(93, 64, 55, 0.08);
	display: flex;
	align-items: center;
	justify-content: center;
}

.top-zoom-group .control-btn {
	width: 78rpx;
	min-width: 78rpx;
	height: 78rpx;
	padding: 0;
	border-radius: 24rpx;
}

.style-switch-btn.active {
	background: rgba(138, 109, 59, 0.16);
	border-color: rgba(138, 109, 59, 0.28);
}

.style-switcher-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: flex-end;
	z-index: 60;
	animation: fadeIn 0.24s ease;
}

.share-popup-overlay {
	position: fixed;
	inset: 0;
	background: rgba(31, 26, 23, 0.48);
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 32rpx;
	z-index: 80;
	animation: fadeIn 0.24s ease;
}

.share-popup-dialog {
	width: 620rpx;
	max-width: calc(100vw - 64rpx);
	padding: 28rpx;
	border-radius: 28rpx;
	background: #fffaf2;
	box-shadow: 0 24rpx 56rpx rgba(74, 49, 33, 0.2);
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 18rpx;
	box-sizing: border-box;
}

.share-popup-header {
	width: 100%;
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.share-popup-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #5d4037;
}

.share-popup-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #9a7d63;
}

.share-popup-subtitle,
.share-popup-loading,
.share-popup-meta-text {
	font-size: 24rpx;
	line-height: 1.6;
	color: #7d6a58;
	text-align: center;
}

.share-popup-meta-card {
	width: 100%;
	padding: 18rpx 20rpx;
	border-radius: 18rpx;
	background: rgba(138, 75, 42, 0.06);
	border: 2rpx solid rgba(138, 75, 42, 0.08);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.share-popup-qrcode {
	width: 420rpx;
	height: 420rpx;
	border-radius: 20rpx;
	background: #fff;
}

@keyframes fadeIn {
	from { opacity: 0; }
	to { opacity: 1; }
}

.style-switcher-dialog {
	width: 100%;
	max-height: 70vh;
	background: #fffaf2;
	border-radius: 28rpx 28rpx 0 0;
	padding: 28rpx;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
	overflow: hidden;
	animation: slideUpIn 0.28s ease;
}

@keyframes slideUpIn {
	from { transform: translateY(100%); }
	to { transform: translateY(0); }
}

.style-switcher-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	flex-shrink: 0;
}

.style-switcher-title {
	font-size: 32rpx;
	font-weight: 700;
	color: #5d4037;
}

.style-switcher-close {
	width: 52rpx;
	height: 52rpx;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 36rpx;
	color: #9a7d63;
}

.style-switcher-tabs {
	display: flex;
	background: #efe4d1;
	border-radius: 999rpx;
	padding: 6rpx;
	flex-shrink: 0;
}

.style-switcher-tab {
	flex: 1;
	text-align: center;
	padding: 14rpx;
	border-radius: 999rpx;
}

.style-switcher-tab.active {
	background: linear-gradient(135deg, #8a6d3b 0%, #6f5647 100%);
}

.style-switcher-tab-text {
	font-size: 24rpx;
	color: #fff;
	font-weight: 600;
}

.style-preset-list {
	flex: 1;
	overflow-y: auto;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.style-preset-card {
	display: flex;
	align-items: center;
	gap: 16rpx;
	padding: 16rpx;
	border-radius: 20rpx;
	background: rgba(138, 75, 42, 0.04);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
}

.style-preset-card.active {
	background: rgba(138, 75, 42, 0.1);
	border-color: rgba(138, 75, 42, 0.3);
}

.preset-canvas-preview {
	width: 140rpx;
	height: 80rpx;
	border-radius: 12rpx;
	position: relative;
	overflow: hidden;
	flex-shrink: 0;
}

.preset-line {
	width: 60rpx;
	height: 2rpx;
	position: absolute;
	top: 50%;
	left: 50%;
	transform: translate(-50%, -50%);
	opacity: 0.6;
}

.preset-info {
	flex: 1;
	min-width: 0;
}

.preset-name-row {
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.preset-name {
	font-size: 26rpx;
	font-weight: 700;
	color: #5d4037;
}

.preset-active-tag {
	padding: 2rpx 12rpx;
	border-radius: 999rpx;
	background: rgba(138, 75, 42, 0.85);
	font-size: 18rpx;
	color: #fffaf2;
}

.bottom-toolbar {
	position: fixed;
	left: 24rpx;
	right: 24rpx;
	bottom: 24rpx;
	display: flex;
	align-items: stretch;
	gap: 18rpx;
	z-index: 20;
}

.floating-info-card {
	padding: 20rpx 22rpx;
	border-radius: 22rpx;
	background: rgba(255, 250, 242, 0.94);
	box-shadow: 0 12rpx 28rpx rgba(88, 62, 40, 0.12);
	display: flex;
	flex-direction: column;
	gap: 6rpx;
}

.bottom-info-card {
	flex: 1;
	min-width: 0;
}

.floating-info-label {
	font-size: 20rpx;
	letter-spacing: 2rpx;
	color: #9a7d63;
}

.floating-info-value {
	font-size: 28rpx;
	font-weight: 700;
	color: #5b3823;
}

.floating-info-meta {
	font-size: 22rpx;
	color: #7d6552;
}

.floating-control-group {
	display: flex;
	flex-direction: column;
	gap: 14rpx;
}

.bottom-control-group {
	flex-shrink: 0;
	justify-content: flex-end;
}

.control-btn {
	min-width: 90rpx;
	height: 78rpx;
	padding: 0 20rpx;
	border-radius: 22rpx;
	border: none;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 28rpx;
	font-weight: 700;
	box-shadow: 0 12rpx 28rpx rgba(88, 62, 40, 0.12);
}

.control-btn::after {
	border: none;
}

.control-btn.light {
	background: rgba(255, 250, 242, 0.96);
	color: #6f4b32;
}

.control-btn.accent {
	background: linear-gradient(135deg, #c98649 0%, #a75f25 100%);
	color: #fff7ef;
}

.control-btn.jump {
	background: linear-gradient(135deg, #5f7c8a 0%, #3d5b69 100%);
	color: #eef8ff;
}

.control-btn.confirm {
	background: linear-gradient(135deg, #6f8e57 0%, #4f6b39 100%);
	color: #f8fff1;
}

.control-btn.ghost {
	background: rgba(88, 62, 40, 0.14);
	color: #65452f;
}

.control-btn.highlight {
	background: linear-gradient(135deg, #8f6441 0%, #6f452a 100%);
	color: #fff7ef;
}

.coordinate-input-row {
	display: flex;
	gap: 12rpx;
	margin-top: 6rpx;
}

.coordinate-input-item {
	flex: 1;
	display: flex;
	align-items: center;
	gap: 10rpx;
	padding: 14rpx 16rpx;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	border: 2rpx solid rgba(138, 109, 59, 0.08);
	box-sizing: border-box;
}

.coordinate-prefix {
	font-size: 22rpx;
	font-weight: 700;
	color: #6f4b32;
	flex-shrink: 0;
}

.coordinate-input {
	flex: 1;
	min-width: 0;
	font-size: 24rpx;
	font-weight: 600;
	color: #5d3d29;
	background: transparent;
}

.pending-config-actions {
	display: flex;
	gap: 12rpx;
}

.pending-config-btn {
	flex: 1;
	height: 78rpx;
	line-height: 78rpx;
	border: none;
	border-radius: 22rpx;
	font-size: 24rpx;
	font-weight: 700;
}

.pending-config-btn::after {
	border: none;
}

.pending-config-btn.confirm {
	background: linear-gradient(135deg, #6f8e57 0%, #4f6b39 100%);
	color: #f8fff1;
}

.pending-config-btn.ghost {
	background: rgba(88, 62, 40, 0.14);
	color: #65452f;
}
</style>
