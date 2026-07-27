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

				<view
					v-for="item in visibleEngravingList"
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
					:class="[`engraving-style-${pendingUpload.style}`]"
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
					<view class="pending-upload-badge">{{ pendingUpload.mode === 'edit' ? '调整中' : '待摆放' }}</view>
				</view>
			</view>

			<view class="top-zoom-group">
				<button class="control-btn light" @click="zoomIn">+</button>
				<button class="control-btn light" @click="zoomOut">-</button>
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
						<text class="slider-value">{{ pendingUpload.width }}px</text>
					</view>
					<slider class="width-slider" :value="pendingUpload.width" :min="minUploadImageWidth" :max="maxUploadImageWidth" :step="10" @change="handlePendingWidthChange" @touchstart.stop @mousedown.stop />
				</view>

				<view class="pending-config-section">
					<text class="pending-config-title">关联设置</text>
					<view class="relation-option-list">
						<view class="relation-option-item" :class="{ active: pendingUpload.linkCareer }" @click="openCareerPicker">
							<text class="relation-option-text">关联生涯</text>
							<uni-icons v-if="pendingUpload.linkCareer" type="checkmarkempty" size="18" color="#16a34a"></uni-icons>
						</view>
						<view class="relation-option-item" :class="{ active: pendingUpload.linkExperience }" @click="openExperiencePicker">
							<text class="relation-option-text">关联事迹</text>
							<uni-icons v-if="pendingUpload.linkExperience" type="checkmarkempty" size="18" color="#2563eb"></uni-icons>
						</view>
					</view>
					<view v-if="pendingUpload.relatedUserName" class="linked-user-card">
						<image class="linked-user-avatar" :src="pendingUpload.relatedUserAvatar || defaultAvatar" mode="aspectFill"></image>
						<view class="linked-user-copy">
							<text class="linked-user-label">{{ pendingUpload.linkExperience ? '已关联事迹' : '已关联生涯' }}</text>
							<text class="linked-user-name">{{ pendingUpload.relatedUserName }}</text>
							<text v-if="pendingUpload.linkExperience && pendingUpload.relatedEventTitle" class="linked-user-extra">{{ pendingUpload.relatedEventTitle }}</text>
							<text v-else-if="pendingUpload.linkCareer" class="linked-user-extra">{{ pendingUpload.relatedCareerMode === 'selected' ? (pendingUpload.relatedCareerShareTitle || '指定分享') : '全部生涯' }}</text>
						</view>
						<view class="linked-user-clear" @click="clearRelationSelection">清除</view>
					</view>
				</view>

				<view class="pending-config-section">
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
					<button class="pending-config-btn confirm" :disabled="saving" @click="confirmPendingUpload">{{ saving ? '保存中' : (pendingUpload.mode === 'edit' ? '确认调整' : '确认摆放') }}</button>
					<button class="pending-config-btn ghost" @click="cancelPendingUpload">{{ pendingUpload.mode === 'edit' ? '取消调整' : '取消摆放' }}</button>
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
						<text>查看关联事迹</text>
					</view>
					<view v-else-if="hasRelatedCareer" class="action-row" @click="viewRelatedCareer">
						<uni-icons type="person" size="18" color="#0f766e"></uni-icons>
						<text>查看关联生涯</text>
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
							<text class="quick-locate-subtitle">快速跳到原点、预设专区，或你上传过的图片位置</text>
						</view>
						<view class="quick-locate-close" @click="closeQuickLocatePopup">
							<uni-icons type="close" size="18" color="#64748b"></uni-icons>
						</view>
					</view>

					<view class="quick-action-list">
						<button class="quick-action-card" @click="jumpToOrigin">
							<uni-icons type="location" size="18" color="#1d4ed8"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">回到原点</text>
								<text class="quick-action-desc">快速跳转到 0,0</text>
							</view>
						</button>
						<button class="quick-action-card" @click="toggleClassicPositionPanel">
							<uni-icons type="help" size="18" color="#0f766e"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">预设专区</text>
								<text class="quick-action-desc">历史、墨宝、诗词等常用专区坐标</text>
							</view>
						</button>
						<button class="quick-action-card" @click="jumpToRandomPosition">
							<uni-icons type="loop" size="18" color="#9333ea"></uni-icons>
							<view class="quick-action-copy">
								<text class="quick-action-title">随机跳转</text>
								<text class="quick-action-desc">随机跳到画布中的一个位置</text>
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
										<text class="my-image-coord">X {{ item.worldX ?? item.x }} · Y {{ item.worldY ?? item.y }}</text>
										<text class="my-image-time">{{ item.created_at || '无时间信息' }}</text>
									</view>
									<view class="my-image-actions">
										<button class="my-image-action jump" @click="jumpToMyImage(item)">跳转</button>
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
		<AiFloatingAssistant />
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { getCurrentUid, httpRequest } from '@/utils/request'
import { chooseLocalImagesForPreview, uploadFilesWithOss } from '@/utils/upload'
import { getCachedUser, getCachedUserList } from '@/utils/userCache'
import UserPickerPopup from '@/components/user-picker-popup/user-picker-popup.vue'
import { CANVAS_STYLE_PRESETS } from '@/pages/relationshipTree/constants'
import AiFloatingAssistant from '@/components/AiFloatingAssistant/AiFloatingAssistant.vue'

const minScale = 0.7
const maxScale = 2.0
const zoomStep = 0.1
const boardPadding = 0
const DRAG_THRESHOLD = 180
const defaultAvatar = '/static/base/profile.png'
const ENGRAVING_VIEWPORT_CACHE_KEY = 'discover_engraving_viewport'
const ENGRAVING_CANVAS_STYLE_KEY = 'discover_engraving_canvas_style'
const ENGRAVING_HIDE_AUTHOR_KEY = 'discover_engraving_hide_author'
const frameStyleOptions = [
	{ label: '头像圆框', value: 'circle' },
	{ label: '小圆角', value: 'rounded' },
	{ label: '无边框', value: 'none' },
]
const lineVisualHeight = 12
const curveSegmentCount = 18

const windowWidth = ref(375)
const windowHeight = ref(667)
const canvasWidth = ref(1125)
const canvasHeight = ref(2001)
const offsetX = ref(0)
const offsetY = ref(0)
const scale = ref(1)
const showX = ref(0)
const showY = ref(0)
const dragState = ref(null)
const loading = ref(false)
const engravingList = ref([])
const uploading = ref(false)
const saving = ref(false)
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
const classicPositionPanelVisible = ref(false)
const canvasStyleId = ref((CANVAS_STYLE_PRESETS[0] || {}).id || 'classic')
const hideImageAuthorInfo = ref(false)
const canvasStyleSwitcherVisible = ref(false)
const classicPositionList = [
	{ key: 'classic-0-0', label: '原点坐标', x: 0, y: 0 },
	{ key: 'classic-shici', label: '诗词', x: 100759, y: 411133 },
	{ key: 'classic-mobao', label: '墨宝', x: 742978, y: 638665 },
	{ key: 'classic-lishi', label: '历史', x: 386979, y: 718686 },
]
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
})

const currentCanvasPreset = computed(() => {
	return CANVAS_STYLE_PRESETS.find(item => item.id === canvasStyleId.value) || CANVAS_STYLE_PRESETS[0] || {}
})

const boardStyle = computed(() => ({
	...(currentCanvasPreset.value.canvas || {}),
	'--engraving-line-color': currentCanvasPreset.value.lineColor || '#8B5E3C',
	width: `${canvasWidth.value}px`,
	height: `${canvasHeight.value}px`,
	transform: `translate(${offsetX.value}px, ${offsetY.value}px) scale(${scale.value})`
}))

const originStyle = computed(() => ({
	left: `${toRenderX(0)}px`,
	top: `${toRenderY(0)}px`
}))

const visibleEngravingList = computed(() => engravingList.value)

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
const currentUid = computed(() => String(getCurrentUid() || '').trim())
const minUploadImageWidth = computed(() => 120)
const maxUploadImageWidth = computed(() => Math.min(Math.max(Math.round(windowWidth.value * 0.72), 220), 420))
const userPickerTitle = computed(() => pickerMode.value === 'experience' ? '选择要关联事迹的人物' : '选择要关联生涯的人物')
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
const canDeleteCurrentImage = computed(() => String(activeImageItem.value?.uid || '').trim() === currentUid.value)
const activeImageUserAvatar = computed(() => String(activeImageItem.value?.uploader_avatar || activeImageItem.value?.avatar || defaultAvatar || '').trim() || defaultAvatar)
const inputShowX = ref('0')
const inputShowY = ref('0')

function getBaselineOffsetX() {
	return -(canvasWidth.value - windowWidth.value) / 2
}

function getBaselineOffsetY() {
	return -(canvasHeight.value - windowHeight.value) / 2
}

function resetCanvasViewport() {
	offsetX.value = getBaselineOffsetX()
	offsetY.value = getBaselineOffsetY()
}

function toRenderX(worldX) {
	return Number(worldX || 0) - showX.value + (canvasWidth.value - windowWidth.value) / (2 * Math.max(scale.value, 0.1))
}

function toRenderY(worldY) {
	return Number(worldY || 0) - showY.value + (canvasHeight.value - windowHeight.value) / (2 * Math.max(scale.value, 0.1))
}

function toLoadedRenderX(worldX) {
	return Number(worldX || 0) - lastRequestedShowX.value + (canvasWidth.value - windowWidth.value) / (2 * Math.max(scale.value, 0.1))
}

function toLoadedRenderY(worldY) {
	return Number(worldY || 0) - lastRequestedShowY.value + (canvasHeight.value - windowHeight.value) / (2 * Math.max(scale.value, 0.1))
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
	const scaledWidth = canvasWidth.value * scale.value
	const scaledHeight = canvasHeight.value * scale.value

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
	canvasWidth.value = windowWidth.value * 6
	canvasHeight.value = windowHeight.value * 6
}

function persistViewportPosition() {
	uni.setStorageSync(ENGRAVING_VIEWPORT_CACHE_KEY, {
		showX: Number(showX.value || 0),
		showY: Number(showY.value || 0),
		scale: Number(scale.value || 1),
	})
}

function restoreViewportPosition() {
	const cachedState = uni.getStorageSync(ENGRAVING_VIEWPORT_CACHE_KEY) || {}
	return {
		showX: Number(cachedState.showX || 0),
		showY: Number(cachedState.showY || 0),
		scale: Number(cachedState.scale || 1),
	}
}

function restoreDisplayPreferences() {
	const cachedCanvasStyleId = String(uni.getStorageSync(ENGRAVING_CANVAS_STYLE_KEY) || '').trim()
	if (cachedCanvasStyleId && CANVAS_STYLE_PRESETS.some(item => item.id === cachedCanvasStyleId)) {
		canvasStyleId.value = cachedCanvasStyleId
	}
	hideImageAuthorInfo.value = uni.getStorageSync(ENGRAVING_HIDE_AUTHOR_KEY) === true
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
	}
	pendingDrag.value = null
	selectedRelationUser.value = null
	pendingCareerRelationUser.value = null
	eventOptions.value = []
	careerLinkShareList.value = []
	selectedCareerLinkMode.value = 'all'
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
	}
	clampPendingUploadToScreen()
}

function clampPendingUploadToScreen() {
	if (!pendingUpload.value.visible) return
	const currentScale = Math.max(Number(scale.value || 1), 0.1)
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

function handlePendingWidthChange(event) {
	const nextWidth = Math.min(Math.max(Number(event?.detail?.value || event || pendingUpload.value.width), minUploadImageWidth.value), maxUploadImageWidth.value)
	const ratio = Math.max(Number(pendingUpload.value.height || 1) / Math.max(Number(pendingUpload.value.width || 1), 1), 0.2)
	pendingUpload.value = {
		...pendingUpload.value,
		width: nextWidth,
		height: Math.max(Math.round(nextWidth * ratio), 72)
	}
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
	}
	selectedRelationUser.value = userinfo
	closeCareerLinkModePopup()
}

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
	}
}

function closeEventPickerPopup() {
	eventPickerPopupRef.value?.close()
}

function openImageActionPanel(item) {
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

function viewImage() {
	const imageUrl = String(activeImageItem.value?.image_url || '').trim()
	if (!imageUrl) return
	closeImageActionPanel()
	uni.previewImage({
		urls: [imageUrl],
		current: imageUrl,
		fail: () => {
			uni.showToast({ title: '预览图片失败', icon: 'none' })
		}
	})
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
	if (!imageId) {
		uni.showToast({ title: '图片标识缺失', icon: 'none' })
		return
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
	if (!confirmRes.confirm) return
	const response = await httpRequest('/delete_of_my_image', { image_id: imageId })
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '删除失败', icon: 'none' })
		return
	}
	closeImageActionPanel()
	uni.showToast({ title: '删除成功', icon: 'success' })
	await refreshVisibleEngravings()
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
	}
	closeEventPickerPopup()
}

async function refreshVisibleEngravings() {
	loading.value = true
	lastRequestedShowX.value = Number(showX.value || 0)
	lastRequestedShowY.value = Number(showY.value || 0)
	const response = await httpRequest('/get_engraving_list', {
		showMinX: showX.value - windowWidth.value,
		showMaxX: showX.value + windowWidth.value * 2,
		showMinY: showY.value - windowHeight.value,
		showMaxY: showY.value + windowHeight.value * 2,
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
		const oldScale = Math.max(Number(scale.value || 1), 0.1)
		pendingScreenX = Number(offsetX.value || 0) + Number(pendingUpload.value.left || 0) * oldScale
		pendingScreenY = Number(offsetY.value || 0) + Number(pendingUpload.value.top || 0) * oldScale
	}
	showX.value = Number(nextState.showX ?? showX.value)
	showY.value = Number(nextState.showY ?? showY.value)
	scale.value = Number(nextState.scale ?? scale.value)
	inputShowX.value = String(Math.round(showX.value))
	inputShowY.value = String(Math.round(showY.value))
	persistViewportPosition()
	await refreshVisibleEngravings()
	resetCanvasViewport()
	if (hadPending) {
		const newScale = Math.max(Number(scale.value || 1), 0.1)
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
	classicPositionPanelVisible.value = false
	quickLocatePopupRef.value?.close()
}

function openCanvasStylePopup() {
	canvasStyleSwitcherVisible.value = true
}

function closeCanvasStylePopup() {
	canvasStyleSwitcherVisible.value = false
}

function selectCanvasStyle(styleId) {
	const safeStyleId = String(styleId || '').trim()
	if (!CANVAS_STYLE_PRESETS.some(item => item.id === safeStyleId)) return
	canvasStyleId.value = safeStyleId
	uni.setStorageSync(ENGRAVING_CANVAS_STYLE_KEY, safeStyleId)
	closeCanvasStylePopup()
}

function toggleImageAuthorInfo() {
	hideImageAuthorInfo.value = !hideImageAuthorInfo.value
	uni.setStorageSync(ENGRAVING_HIDE_AUTHOR_KEY, hideImageAuthorInfo.value)
}

async function jumpToOrigin() {
	await settleViewport({
		showX: -windowWidth.value / 2,
		showY: -windowHeight.value / 2,
		scale: scale.value
	})
	closeQuickLocatePopup()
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
		myImageList.value = Array.isArray(list) ? list : []
		myImageLoaded.value = true
	} finally {
		myImageLoading.value = false
	}
}

async function jumpToMyImage(item) {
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

function handlePendingMove(event) {
	const point = getPointerPoint(event)
	if (!point || !pendingDrag.value || !pendingUpload.value.visible) return
	const deltaX = (point.x - pendingDrag.value.startX) / Math.max(scale.value, 0.1)
	const deltaY = (point.y - pendingDrag.value.startY) / Math.max(scale.value, 0.1)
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
	saving.value = true
	try {
		const uid = getCurrentUid()
		if (!uid) {
			uni.showToast({ title: '请先登录', icon: 'none' })
			return
		}
		const currentScale = Math.max(Number(scale.value || 1), 0.1)
		const x = Number(showX.value || 0) + Number(pendingUpload.value.left || 0) + Number(offsetX.value || 0) / currentScale
		const y = Number(showY.value || 0) + Number(pendingUpload.value.top || 0) + Number(offsetY.value || 0) / currentScale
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
	const scaleRatio = Math.max(scale.value, 0.1)
	const adaptedDeltaX = deltaX / scaleRatio
	const adaptedDeltaY = deltaY / scaleRatio
	const constrained = checkBoundaries(dragState.value.startOffsetX + adaptedDeltaX, dragState.value.startOffsetY + adaptedDeltaY)
	dragState.value.lastX = point.x
	dragState.value.lastY = point.y

	offsetX.value = constrained.offsetX
	offsetY.value = constrained.offsetY

	const offsetDeltaX = constrained.offsetX - dragState.value.startOffsetX
	const offsetDeltaY = constrained.offsetY - dragState.value.startOffsetY
	showX.value = dragState.value.startShowX - offsetDeltaX
	showY.value = dragState.value.startShowY - offsetDeltaY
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
	startDrag(getTouchPoint(event))
}

function handleTouchMove(event) {
	moveDrag(getTouchPoint(event))
}

async function handleTouchEnd() {
	await endDrag()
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
	const previousScale = Math.max(Number(scale.value || 1), 0.1)
	const safeScale = Math.max(minScale, Math.min(maxScale, Number(nextScale || 1)))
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

onLoad(async () => {
	const systemInfo = uni.getSystemInfoSync()
	windowWidth.value = Number(systemInfo.windowWidth || 375)
	windowHeight.value = Number(systemInfo.windowHeight || 667)
	restoreDisplayPreferences()
	setCanvasSize()
	const cachedViewport = restoreViewportPosition()
	await settleViewport({ showX: cachedViewport.showX, showY: cachedViewport.showY, scale: cachedViewport.scale || 1 })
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
	background-color: #f6efe5;
	background-image:
		linear-gradient(rgba(145, 114, 83, 0.12) 1px, transparent 1px),
		linear-gradient(90deg, rgba(145, 114, 83, 0.12) 1px, transparent 1px),
		radial-gradient(circle at center, rgba(165, 132, 97, 0.08) 0, rgba(165, 132, 97, 0.08) 140px, transparent 140px);
	background-size: 80px 80px, 80px 80px, 600px 600px;
	box-shadow: inset 0 0 0 2px rgba(124, 92, 66, 0.12);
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

.pending-upload-card.engraving-style-circle,
.pending-upload-card.circle {
	border-radius: 9999px;
}

.pending-upload-image {
	width: 100%;
	height: 100%;
	display: block;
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
