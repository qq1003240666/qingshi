<template>
	<view v-if="visible" class="org-edit-mask" @click="handleClose">
		<view class="org-edit-dialog" @click.stop>
			<!-- 标题栏 -->
			<view class="org-edit-header">
				<text class="org-edit-title">修改关系</text>
				<text class="org-edit-close" @click="handleClose">×</text>
			</view>

			<!-- 共享编辑提示 -->
			<view v-if="!loading" class="org-edit-tip">
				<text class="org-edit-tip-text">点击关系图中的空白卡片可添加组织成员；本组织关系可以由多人共享编辑，发送添加申请后需由该组织的管理员和被邀请人同意后才会加入，请关注消息中心的审批进度。</text>
			</view>

			<!-- 加载中 -->
			<view v-if="loading" class="org-edit-loading">
				<text>正在加载关系数据...</text>
			</view>

			<!-- 关系图（标准渲染组件，org 模式：单上级、无配偶位） -->
			<view v-else class="org-edit-body">
				<RelationGraph
					:relation-data="relationData"
					:canvas-width="canvasWidth"
					:canvas-height="canvasHeight"
					:get-userinfo="getUserinfoSync"
					:active-uid="safeCurrentUid"
					:show-delete="canManage"
					:non-deletable-uids="nonDeletableUids"
					:draggable="true"
					@blank-card-click="handleBlankCardClick"
					@delete-card="handleDeleteCard"
				/>
			</view>
		</view>
	</view>
</template>

<script setup>
	import { ref, computed, watch } from 'vue'
	import RelationGraph from '@/components/relation-graph/RelationGraph.vue'
	import { requestGetAllOrgLayerData } from '@/utils/organization/orgtreeApi'
	import { getCachedUser, getUserinfo } from '@/utils/userCache'
	import { logInfo } from '@/utils/logger'

	const props = defineProps({
		visible: { type: Boolean, default: false },
		orgId: { type: String, default: '' },
		currentUid: { type: String, default: '' },
		userinfo: { type: Object, default: () => ({}) },
		canManage: { type: Boolean, default: false },
	})

	const emit = defineEmits(['update:visible', 'add-member', 'delete-member'])

	// 画布尺寸与弹窗内容区一致（与 family 修改关系弹窗一致）
	const canvasWidth = 600
	const canvasHeight = 480

	const loading = ref(false)
	// 原始层数据：get_all_org_layer_data 返回的 org_layer 文档
	const parentLayerData = ref({})
	const childLayerData = ref([])

	const safeCurrentUid = computed(() => String(props.currentUid || '').trim())
	const centerGender = computed(() => Number(props.userinfo?.gender_index ?? props.userinfo?.gender ?? 3))
	// 中心卡片（当前成员自己）不可删除
	const nonDeletableUids = computed(() => [safeCurrentUid.value].filter(Boolean))

	watch(
		() => props.visible,
		(next) => {
			if (next) {
				loadRelationData()
			}
		}
	)

	async function loadRelationData() {
		if (!props.orgId || !safeCurrentUid.value) {
			return
		}
		loading.value = true
		parentLayerData.value = {}
		childLayerData.value = []
		try {
			// 通过 org_uid_collation_layer 拿 parent_layer_ids / child_layer_ids，再查 org_layer 组合返回
			const response = await requestGetAllOrgLayerData({ org_id: props.orgId, select_uid: safeCurrentUid.value })
			if (response?.code !== 200) {
				uni.showToast({ title: response?.message || '加载关系数据失败', icon: 'none' })
				return
			}
			const parentLayer = response?.data?.parent_layer_data || {}
			const childLayers = Array.isArray(response?.data?.child_layer_data) ? response.data.child_layer_data : []
			// 预热用户缓存后渲染（RelationGraph 通过同步 getUserinfo 读缓存）
			const uidSet = new Set([safeCurrentUid.value])
			;(Array.isArray(parentLayer.parent_uids_list) ? parentLayer.parent_uids_list : []).forEach(uid => uid && uidSet.add(String(uid)))
			;(Array.isArray(parentLayer.child_uids_list) ? parentLayer.child_uids_list : []).forEach(uid => uid && uidSet.add(String(uid)))
			childLayers.forEach(layer => {
				;(Array.isArray(layer?.child_uids_list) ? layer.child_uids_list : []).forEach(uid => uid && uidSet.add(String(uid)))
			})
			await Promise.all(Array.from(uidSet).map(uid => getUserinfo(uid).catch(() => null)))
			parentLayerData.value = parentLayer
			childLayerData.value = childLayers
		} catch (error) {
			logInfo('OrgEditRelation loadRelationData failed', { error: String(error) })
		} finally {
			loading.value = false
		}
	}

	function getUserinfoSync(uid) {
		return getCachedUser(uid) || {}
	}

	// 统一构建关系数据（org 模式：parentFamily.parent 单上级；childFamily 无配偶位）
	const relationData = computed(() => {
		const centerUid = safeCurrentUid.value
		if (!centerUid) {
			return {}
		}
		// ---------- 上级层：parent_uids_list 最多一个；同级 = 该层其他下级 ----------
		const pf = parentLayerData.value || {}
		const parentLayerId = String(pf.layer_id || '').trim() || 'new_parent'
		const parentUid = String((Array.isArray(pf.parent_uids_list) ? pf.parent_uids_list : [])[0] || '').trim()
		const siblingUidList = (Array.isArray(pf.child_uids_list) ? pf.child_uids_list : [])
			.map(uid => String(uid || '').trim())
			.filter(uid => uid && uid !== centerUid)

		const parentFamily = {
			familyId: parentLayerId,
			parent: parentUid
				? { uid: parentUid }
				: { blankContext: { familyType: 'parent', relationship: 'parent', familyId: parentLayerId } },
			childs: siblingUidList.map(uid => ({ uid })),
		}

		// ---------- 下级层：取首个层作为容器，汇总全部下级层成员 ----------
		const layers = Array.isArray(childLayerData.value) ? childLayerData.value : []
		const childFamilyId = String(layers[0]?.layer_id || '').trim() || 'new_child'
		const childUidSet = new Set()
		layers.forEach(layer => {
			;(Array.isArray(layer?.child_uids_list) ? layer.child_uids_list : []).forEach(uid => {
				const safeUid = String(uid || '').trim()
				if (safeUid) {
					childUidSet.add(safeUid)
				}
			})
		})

		const childFamily = {
			familyId: childFamilyId,
			childs: Array.from(childUidSet).map(uid => ({ uid })),
		}

		return {
			mode: 'org',
			centerUid,
			centerGender: centerGender.value,
			displayMode: 'both',
			// 非管理员不渲染"添加 XX"占位卡片
			showAddSlots: props.canManage,
			parentFamily,
			childFamily,
		}
	})

	// 点击空白卡片 → 推导添加方向并向上抛出（具体添加逻辑由页面层接入）
	function handleBlankCardClick(cardInfo) {
		if (!props.canManage) {
			return
		}
		const context = cardInfo?.blankContext
		if (!context) {
			return
		}
		// parent 层 + relationship=parent → 添加上级；parent 层 + relationship=child → 添加同级；child 层 → 添加下级
		let direction = 'child'
		if (context.familyType === 'parent') {
			direction = context.relationship === 'parent' ? 'parent' : 'sibling'
		}
		emit('add-member', { direction, ...context, anchorUid: safeCurrentUid.value })
	}

	// 点击卡片右上角红❌ → 定位该成员所在层与角色后向上抛出删除申请
	function handleDeleteCard(cardInfo) {
		const uid = String(cardInfo?.uid || '').trim()
		if (!uid) {
			return
		}
		const context = findMemberContext(uid)
		if (context) {
			emit('delete-member', context)
		}
	}

	// 按 org 层结构定位删除上下文：上级层 parent=上级 / parent层 child=同级 / child层 child=下级
	function findMemberContext(uid) {
		const safeUid = String(uid || '').trim()
		const center = safeCurrentUid.value
		if (!safeUid || safeUid === center) {
			return null
		}
		const pf = parentLayerData.value || {}
		const parentLayerId = String(pf.layer_id || '').trim()
		const parentUid = String((Array.isArray(pf.parent_uids_list) ? pf.parent_uids_list : [])[0] || '').trim()
		if (safeUid === parentUid) {
			return { uid: safeUid, direction: 'parent', role: 'parent', layerId: parentLayerId, anchorUid: center }
		}
		const siblingUidList = (Array.isArray(pf.child_uids_list) ? pf.child_uids_list : []).map(item => String(item || '').trim())
		if (siblingUidList.some(item => item === safeUid)) {
			return { uid: safeUid, direction: 'parent', role: 'child', layerId: parentLayerId, anchorUid: center }
		}
		const layers = Array.isArray(childLayerData.value) ? childLayerData.value : []
		for (const layer of layers) {
			const layerId = String(layer?.layer_id || '').trim()
			const childUidList = (Array.isArray(layer?.child_uids_list) ? layer.child_uids_list : []).map(item => String(item || '').trim())
			if (childUidList.some(item => item === safeUid)) {
				return { uid: safeUid, direction: 'child', role: 'child', layerId, anchorUid: center }
			}
		}
		return null
	}

	function handleClose() {
		emit('update:visible', false)
	}
</script>

<style scoped>
.org-edit-mask {
	position: fixed;
	left: 0;
	top: 0;
	right: 0;
	bottom: 0;
	background: rgba(40, 28, 22, 0.4);
	z-index: 45;
	display: flex;
	align-items: center;
	justify-content: center;
}

.org-edit-dialog {
	width: 680rpx;
	height: 80vh;
	max-height: 85vh;
	border-radius: 28rpx;
	background: var(--vus-text-inverse);
	display: flex;
	flex-direction: column;
	overflow: hidden;
}

.org-edit-header {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 24rpx 28rpx;
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.1);
	flex-shrink: 0;
	background: linear-gradient(115deg, #f3e4cd, var(--vus-bg-card));
	flex-shrink: 0;
}

.org-edit-title {
	font-size: 32rpx;
	font-weight: 700;
	color: var(--vus-primary-dark);
	font-family: "Songti SC", SimSun, serif;
	border-left: 5rpx solid #9b4733;
	padding-left: 14rpx;
	overflow-wrap: anywhere;
}

.org-edit-close {
	font-size: 40rpx;
	color: var(--vus-primary);
	line-height: 1;
	padding: 0 8rpx;
	min-width: 54rpx;
	text-align: center;
	cursor: pointer;
}

.org-edit-tip {
	padding: 14rpx 28rpx;
	background: rgba(138, 75, 42, 0.05);
	border-bottom: 2rpx solid rgba(138, 109, 59, 0.08);
	flex-shrink: 0;
}

.org-edit-tip-text {
	font-size: 22rpx;
	line-height: 1.7;
	color: var(--vus-primary);
}

.org-edit-loading {
	padding: 60rpx;
	text-align: center;
	color: var(--vus-primary);
	font-size: 24rpx;
}

.org-edit-body {
	flex: 1;
	overflow: hidden;
	display: flex;
	flex-direction: column;
}

.org-edit-dialog { background: var(--vus-surface-card); border-radius: var(--qs-round); box-shadow: var(--qs-pop-shadow); box-sizing: border-box; max-width: 94vw; }
@media (orientation: landscape) and (max-height: 540px) {
	.org-edit-dialog { max-width: 620px; max-height: 88vh; overflow-y: auto; border-radius: 16px; }
}
</style>
