<template>
	<view>
		<view
			class="engraving-board"
			:style="boardStyle"
			@touchstart="onTouchStart"
			@touchmove="onTouchMove"
			@touchend="onTouchEnd"
			@mousedown="onMouseStart"
			@mousemove="onMouseMove"
			@mouseup="onMouseEnd"
			@mouseleave="onMouseEnd"
		>
			<!-- 星空背景图（image标签方式，避免CSS background-image长度限制） -->
			<image
				v-if="starryBgSrc"
				class="starry-bg-image"
				:src="starryBgSrc"
				mode="scaleToFill"
			/>
			<view class="engraving-line-layer">
				<view v-for="lineItem in lineLayerList" :key="lineItem.key" class="engraving-line-group">
					<view
						v-for="segment in lineItem.segmentList"
						:key="segment.key"
						class="engraving-line-segment"
						:style="segment.style"
					></view>
					<view class="engraving-line-endpoint" :style="lineItem.startDotStyle"></view>
					<view class="engraving-line-endpoint" :style="lineItem.endDotStyle"></view>
				</view>
			</view>

			<view
				v-for="item in visibleEngravingList"
				:key="item.image_id"
				class="engraving-item"
				:class="[`engraving-style-${item.style}`]"
				:style="item.styleObject"
				@touchstart.stop="handleImageTouchStart($event, item)"
				@touchmove.stop="handleImageTouchMove($event)"
				@touchend.stop.prevent="handleImageTouchEnd($event, item)"
				@touchcancel.stop="resetImageTouchState"
				@mousedown.stop
				@mousemove.stop
				@mouseup.stop
				@click.stop.prevent="handleImageClick(item)"
			>
				<image class="engraving-item-image" :src="getCompressedImageUrl(item.image_url)" mode="aspectFill"></image>
				<view class="engraving-item-meta">
					<text class="engraving-item-name">{{ `${item.uploader_name || item.uid || '未命名'}${item.created_at ? ` · ${String(item.created_at).slice(0, 10)}` : ''}` }}</text>
					<text class="engraving-item-coord">{{ item.worldX }}, {{ item.worldY }}</text>
				</view>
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
				@touchstart.stop="onPendingStart"
				@touchmove.stop="onPendingMove"
				@touchend.stop="onPendingEnd"
				@mousedown.stop="onPendingStart"
				@mousemove.stop="onPendingMove"
				@mouseup.stop="onPendingEnd"
				@mouseleave.stop="onPendingEnd"
			>
				<image class="pending-upload-image" :src="pendingUpload.imageUrl" mode="aspectFill"></image>
				<view class="pending-upload-badge">待摆放</view>
			</view>
		</view>

		<view class="top-zoom-group">
			<button class="control-btn light" @click="onZoomIn">+</button>
			<button class="control-btn light" @click="onZoomOut">-</button>
			<button class="control-btn share" @click="onShareViewport">
				<uni-icons type="redo-filled" size="20" color="#7a5236"></uni-icons>
			</button>
		</view>

		<uni-popup ref="imageActionPopupRef" type="bottom" :mask-click="true">
			<view class="image-action-panel">
				<view class="image-action-header">
					<text class="image-action-title">图片操作</text>
					<view class="image-action-close" @click="closeImageActionPanel">
						<uni-icons type="close" size="18" color="#64748b"></uni-icons>
					</view>
				</view>
				<view v-if="activeImageItem?.image_url" class="image-action-preview">
					<image class="image-action-preview-image" :src="activeImageItem.image_url" mode="aspectFill"></image>
					<view class="image-action-preview-copy">
						<text class="image-action-preview-name">{{ activeImageItem.uploader_name || '未命名' }}</text>
						<text class="image-action-preview-coord">X {{ activeImageItem.worldX }} · Y {{ activeImageItem.worldY }}</text>
					</view>
				</view>
				<view class="image-action-list">
					<button class="image-action-btn" @click="handleViewImage">查看图片</button>
					<button v-if="canAddLine" class="image-action-btn line" @click="handleAddLine">管理连线</button>
					<button v-if="hasRelatedEvent" class="image-action-btn link" @click="handleViewRelatedEvent">查看关联事迹</button>
					<button v-else-if="hasRelatedCareer" class="image-action-btn link" @click="handleViewRelatedCareer">查看关联生涯</button>
					<button class="image-action-btn report" @click="openReportPopup">举报图片</button>
					<button v-if="canDeleteCurrentImage" class="image-action-btn delete" @click="handleDeleteCurrentImage">删除图片</button>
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
				<button class="report-submit-btn" @click="handleConfirmReport">提交举报</button>
			</view>
		</uni-popup>
	</view>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
	canvasWidth: { type: Number, required: true },
	canvasHeight: { type: Number, required: true },
	boardStyle: { type: Object, required: true },
	starryBgSrc: { type: String, default: '' },
	renderLineList: { type: Array, default: () => [] },
	visibleEngravingList: { type: Array, default: () => [] },
	loading: { type: Boolean, default: false },
	pendingUpload: { type: Object, required: true },
	pendingUploadStyle: { type: Object, required: true },
	activeImageItem: { type: Object, default: null },
	hasRelatedEvent: { type: Boolean, default: false },
	hasRelatedCareer: { type: Boolean, default: false },
	canAddLine: { type: Boolean, default: false },
	canDeleteCurrentImage: { type: Boolean, default: false },
	reportTypeOptions: { type: Array, default: () => [] },
	getCompressedImageUrl: { type: Function, required: true },
	onTouchStart: { type: Function, required: true },
	onTouchMove: { type: Function, required: true },
	onTouchEnd: { type: Function, required: true },
	onMouseStart: { type: Function, required: true },
	onMouseMove: { type: Function, required: true },
	onMouseEnd: { type: Function, required: true },
	onPendingStart: { type: Function, required: true },
	onPendingMove: { type: Function, required: true },
	onPendingEnd: { type: Function, required: true },
	onZoomIn: { type: Function, required: true },
	onZoomOut: { type: Function, required: true },
	onShareViewport: { type: Function, required: true },
	onSelectImage: { type: Function, required: true },
	onViewImage: { type: Function, required: true },
	onAddLine: { type: Function, required: true },
	onViewRelatedEvent: { type: Function, required: true },
	onViewRelatedCareer: { type: Function, required: true },
	onDeleteCurrentImage: { type: Function, required: true },
	onConfirmReport: { type: Function, required: true },
})

const imageActionPopupRef = ref(null)
const reportPopupRef = ref(null)
const selectedReportTypeIndex = ref(0)
const reportContent = ref('')
const LONG_PRESS_DURATION = 500
const imageTouchTimer = ref(null)
const dragFromImage = ref(false)
const suppressNextClick = ref(false)

const LINE_WIDTH = 4
const ENDPOINT_SIZE = 10
const CURVE_SAMPLE_COUNT = 24

function getLineGeometry(lineItem) {
	const startX = Number(lineItem.startX || 0)
	const startY = Number(lineItem.startY || 0)
	const endX = Number(lineItem.endX || 0)
	const endY = Number(lineItem.endY || 0)
	const deltaX = endX - startX
	const deltaY = endY - startY
	const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY) || 1
	return { startX, startY, endX, endY, deltaX, deltaY, distance }
}

function getSmoothCurveControlPoint(lineItem) {
	const { startX, startY, endX, endY, distance } = getLineGeometry(lineItem)
	const controlOffset = Math.min(Math.max(distance * 0.22, 90), 260)
	const routeDirection = String(lineItem?.type || '').trim() === 'smooth_curve_down' ? 1 : -1
	const controlX = (startX + endX) / 2
	const controlY = Math.min(startY, endY) + (Math.abs(endY - startY) / 2) + routeDirection * controlOffset
	return { startX, startY, endX, endY, controlX, controlY }
}

function getSCurveControlPoint(lineItem) {
	const { startX, startY, endX, endY, deltaY, deltaX, distance } = getLineGeometry(lineItem)
	const firstOffset = Math.min(Math.max(distance * 0.18, 60), 180)
	const secondOffset = Math.min(Math.max(distance * 0.2, 70), 220)
	const control1X = startX + deltaX * 0.28 - deltaY / distance * firstOffset
	const control1Y = startY + deltaY * 0.28 + deltaX / distance * firstOffset
	const control2X = startX + deltaX * 0.72 + deltaY / distance * secondOffset
	const control2Y = startY + deltaY * 0.72 - deltaX / distance * secondOffset
	return { startX, startY, endX, endY, control1X, control1Y, control2X, control2Y }
}

function getQuadraticPoint(t, points) {
	const ratio = Math.max(0, Math.min(Number(t || 0), 1))
	const inverse = 1 - ratio
	return {
		x: inverse * inverse * points.startX + 2 * inverse * ratio * points.controlX + ratio * ratio * points.endX,
		y: inverse * inverse * points.startY + 2 * inverse * ratio * points.controlY + ratio * ratio * points.endY,
	}
}


function getBezierPoint(t, points) {
	const ratio = Math.max(0, Math.min(Number(t || 0), 1))
	const inverse = 1 - ratio
	return {
		x: inverse * inverse * inverse * points.startX + 3 * inverse * inverse * ratio * points.control1X + 3 * inverse * ratio * ratio * points.control2X + ratio * ratio * ratio * points.endX,
		y: inverse * inverse * inverse * points.startY + 3 * inverse * inverse * ratio * points.control1Y + 3 * inverse * ratio * ratio * points.control2Y + ratio * ratio * ratio * points.endY,
	}
}

function buildStraightPointList(lineItem) {
	return [
		{ x: Number(lineItem.startX || 0), y: Number(lineItem.startY || 0) },
		{ x: Number(lineItem.endX || 0), y: Number(lineItem.endY || 0) },
	]
}

function buildPolylinePointList(lineItem, type) {
	const { startX, startY, endX, endY } = getLineGeometry(lineItem)
	if (type === 'polyline_down') {
		return [
			{ x: startX, y: startY },
			{ x: startX, y: endY },
			{ x: endX, y: endY },
		]
	}
	return [
		{ x: startX, y: startY },
		{ x: endX, y: startY },
		{ x: endX, y: endY },
	]
}

function buildCurvePointList(lineItem, type) {
	if (type === 'polyline_up' || type === 'polyline_down') {
		return buildPolylinePointList(lineItem, type)
	}
	const pointList = []
	if (type === 'smooth_curve' || type === 'smooth_curve_up' || type === 'smooth_curve_down') {
		const controlPoints = getSmoothCurveControlPoint(lineItem)
		for (let index = 0; index <= CURVE_SAMPLE_COUNT; index += 1) {
			pointList.push(getQuadraticPoint(index / CURVE_SAMPLE_COUNT, controlPoints))
		}
		return pointList
	}
	const controlPoints = getSCurveControlPoint(lineItem)
	for (let index = 0; index <= CURVE_SAMPLE_COUNT; index += 1) {
		pointList.push(getBezierPoint(index / CURVE_SAMPLE_COUNT, controlPoints))
	}
	return pointList
}

function buildSegmentStyle(startPoint, endPoint) {
	const deltaX = Number(endPoint?.x || 0) - Number(startPoint?.x || 0)
	const deltaY = Number(endPoint?.y || 0) - Number(startPoint?.y || 0)
	const length = Math.sqrt(deltaX * deltaX + deltaY * deltaY)
	const angle = Math.atan2(deltaY, deltaX)
	return {
		left: `${Number(startPoint?.x || 0)}px`,
		top: `${Number(startPoint?.y || 0) - LINE_WIDTH / 2}px`,
		width: `${length}px`,
		height: `${LINE_WIDTH}px`,
		transform: `rotate(${angle}rad)`,
	}
}

function buildEndpointStyle(point) {
	return {
		left: `${Number(point?.x || 0) - ENDPOINT_SIZE / 2}px`,
		top: `${Number(point?.y || 0) - ENDPOINT_SIZE / 2}px`,
		width: `${ENDPOINT_SIZE}px`,
		height: `${ENDPOINT_SIZE}px`,
	}
}

const lineLayerList = computed(() => (props.renderLineList || []).map((lineItem, lineIndex) => {
	const safeLineType = String(lineItem?.type || '').trim()
	const pointList = safeLineType === 'straight'
		? buildStraightPointList(lineItem)
		: buildCurvePointList(lineItem, safeLineType)
	const segmentList = []
	for (let index = 0; index < pointList.length - 1; index += 1) {
		segmentList.push({
			key: `${String(lineItem?.key || lineIndex)}-segment-${index}`,
			style: buildSegmentStyle(pointList[index], pointList[index + 1]),
		})
	}
	return {
		key: String(lineItem?.key || `line-${lineIndex}`),
		segmentList,
		startDotStyle: buildEndpointStyle(pointList[0]),
		endDotStyle: buildEndpointStyle(pointList[pointList.length - 1]),
	}
}))

function clearImageTouchTimer() {
	if (!imageTouchTimer.value) return
	clearTimeout(imageTouchTimer.value)
	imageTouchTimer.value = null
}

function resetImageTouchState() {
	clearImageTouchTimer()
	dragFromImage.value = false
}

function handleImageTouchStart(event, item) {
	resetImageTouchState()
	imageTouchTimer.value = setTimeout(() => {
		dragFromImage.value = true
		suppressNextClick.value = true
		props.onTouchStart?.(event)
		props.onSelectImage?.(item)
		clearImageTouchTimer()
	}, LONG_PRESS_DURATION)
}

function handleImageTouchMove(event) {
	if (dragFromImage.value) {
		props.onTouchMove?.(event)
	}
}

async function handleImageTouchEnd(event, item) {
	const wasDragging = dragFromImage.value
	const wasPendingTap = Boolean(imageTouchTimer.value)
	clearImageTouchTimer()
	if (wasDragging) {
		await props.onTouchEnd?.(event)
		suppressNextClick.value = true
		openImageActionPanel(item)
	} else if (wasPendingTap) {
		suppressNextClick.value = true
		openImageActionPanel(item)
	}
	dragFromImage.value = false
}

function handleImageClick(item) {
	if (suppressNextClick.value) {
		suppressNextClick.value = false
		return
	}
	openImageActionPanel(item)
}

function openImageActionPanel(item) {
	props.onSelectImage?.(item)
	imageActionPopupRef.value?.open()
}

function closeImageActionPanel() {
	imageActionPopupRef.value?.close()
}

function openReportPopup() {
	selectedReportTypeIndex.value = 0
	reportContent.value = ''
	closeImageActionPanel()
	reportPopupRef.value?.open()
}

function closeReportPopup() {
	reportPopupRef.value?.close()
}

function closeAllPopups() {
	closeImageActionPanel()
	closeReportPopup()
}

function handleViewImage() {
	closeImageActionPanel()
	props.onViewImage?.()
}

function handleAddLine() {
	closeImageActionPanel()
	props.onAddLine?.()
}

function handleViewRelatedEvent() {
	closeImageActionPanel()
	props.onViewRelatedEvent?.()
}

function handleViewRelatedCareer() {
	closeImageActionPanel()
	props.onViewRelatedCareer?.()
}

async function handleDeleteCurrentImage() {
	await props.onDeleteCurrentImage?.()
}

function handleReportTypeChange(event) {
	selectedReportTypeIndex.value = Number(event?.detail?.value || 0)
}

async function handleConfirmReport() {
	await props.onConfirmReport?.({
		reportType: props.reportTypeOptions[selectedReportTypeIndex.value]?.value || 'other',
		reportContent: String(reportContent.value || '').trim() || '无',
	})
	closeReportPopup()
	selectedReportTypeIndex.value = 0
	reportContent.value = ''
}

defineExpose({
	openImageActionPanel,
	closeImageActionPanel,
	openReportPopup,
	closeReportPopup,
	closeAllPopups,
})
</script>

<style scoped>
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

.starry-bg-image {
	position: absolute;
	top: 0;
	left: 0;
	width: 100%;
	height: 100%;
	z-index: 0;
	pointer-events: none;
}

.engraving-line-layer {
	position: absolute;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	pointer-events: none;
	z-index: 0;
}

.engraving-line-group {
	position: absolute;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
}

.engraving-line-segment {
	position: absolute;
	transform-origin: 0 50%;
	border-radius: 999px;
	background: rgba(122, 82, 54, 0.92);
	box-shadow: 0 0 0 1px rgba(255, 246, 236, 0.12);
}

.engraving-line-endpoint {
	position: absolute;
	border-radius: 999px;
	background: rgba(122, 82, 54, 0.92);
	box-shadow: 0 0 0 2px rgba(255, 246, 236, 0.22);
}

.engraving-item {
	position: absolute;
	overflow: hidden;
	border-radius: 24rpx;
	background: rgba(255, 251, 246, 0.96);
	box-shadow: 0 18rpx 42rpx rgba(85, 61, 41, 0.16);
	border: 2rpx solid rgba(136, 102, 72, 0.12);
	box-sizing: border-box;
	display: flex;
	flex-direction: column;
	z-index: 1;
}

.engraving-style-circle {
	border-radius: 9999px;
}

.engraving-style-rounded {
	border-radius: 30rpx;
}

.engraving-style-none {
	border-radius: 0;
}

.engraving-item.engraving-style-none {
	background: transparent;
	border: none;
	box-shadow: none;
}

.engraving-item-image,
.pending-upload-image {
	width: 100%;
	height: 100%;
	display: block;
}

.engraving-item-meta {
	position: absolute;
	left: 8rpx;
	right: 8rpx;
	bottom: 8rpx;
	padding: 10rpx 12rpx;
	border-radius: 16rpx;
	background: rgba(48, 33, 24, 0.72);
	display: flex;
	align-items: center;
	gap: 10rpx;
}

.engraving-item-name {
	font-size: 20rpx;
	font-weight: 700;
	color: #fff6ec;
	flex: 1;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}

.engraving-item-coord {
	font-size: 18rpx;
	color: rgba(255, 246, 236, 0.82);
	white-space: nowrap;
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

.pending-upload-card {
	position: absolute;
	overflow: hidden;
	border-radius: 30rpx;
	border: 4rpx solid rgba(255, 223, 172, 0.9);
	box-shadow: 0 0 0 6rpx rgba(175, 118, 54, 0.18), 0 18rpx 42rpx rgba(85, 61, 41, 0.18);
	box-sizing: border-box;
	background: rgba(255, 250, 242, 0.96);
	z-index: 3;
}

.pending-upload-card.engraving-style-circle,
.pending-upload-card.circle {
	border-radius: 9999px;
}

.pending-upload-card.engraving-style-none,
.pending-upload-card.none {
	border: none;
	background: transparent;
	box-shadow: none;
	border-radius: 0;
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

.top-zoom-group {
	position: fixed;
	right: 24rpx;
	top: 32rpx;
	display: flex;
	flex-direction: column;
	gap: 14rpx;
	z-index: 20;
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

.control-btn::after,
.image-action-btn::after,
.report-submit-btn::after {
	border: none;
}

.control-btn.light {
	background: rgba(255, 250, 242, 0.96);
	color: #6f4b32;
}

.control-btn.share {
	background: linear-gradient(135deg, rgba(255, 248, 238, 0.98) 0%, rgba(245, 232, 214, 0.96) 100%);
	color: #7a5236;
	font-size: 24rpx;
	border: 2rpx solid rgba(138, 109, 59, 0.12);
	box-shadow: 0 12rpx 28rpx rgba(95, 66, 43, 0.1);
}

.image-action-panel {
	background: #fffaf3;
	border-radius: 28rpx 28rpx 0 0;
	padding: 24rpx;
	display: flex;
	flex-direction: column;
	gap: 18rpx;
}

.image-action-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.image-action-title,
.report-modal-title {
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
}

.image-action-preview-image {
	width: 110rpx;
	height: 110rpx;
	border-radius: 18rpx;
	background: #eadfce;
	flex-shrink: 0;
}

.image-action-preview-copy {
	display: flex;
	flex-direction: column;
	gap: 8rpx;
	min-width: 0;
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

.image-action-list {
	display: flex;
	flex-direction: column;
	gap: 12rpx;
}

.image-action-btn {
	height: 84rpx;
	line-height: 84rpx;
	border: none;
	border-radius: 18rpx;
	background: rgba(255, 249, 241, 0.96);
	font-size: 24rpx;
	font-weight: 600;
	color: #5d3d29;
}

.image-action-btn.link {
	color: #2563eb;
}

.image-action-btn.line {
	color: #7a5236;
}

.image-action-btn.report {
	color: #d97706;
}

.image-action-btn.delete {
	color: #dc2626;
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
	height: 84rpx;
	line-height: 84rpx;
	border: none;
	border-radius: 18rpx;
	background: linear-gradient(135deg, #b7793f 0%, #9a5a24 100%);
	font-size: 24rpx;
	font-weight: 700;
	color: #fff8ef;
}
</style>
