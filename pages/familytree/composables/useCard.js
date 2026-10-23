/**
 * 卡片逻辑
 *
 * 职责：
 * 1. 初始化第一张（根）卡片 —— 居中放置在画布中央
 * 2. 画布卡片的用户信息加载（缓存优先，异步回退）
 * 3. 占位符卡片判断（5 开头的 uid 为临时占位符）
 * 4. 占位符用户信息构造
 *
 * 使用方式：
 *   const { initRootCard, getCardUserinfo } = useCard({ rootUid, cardList, lineList, canvasWidth, canvasHeight, saveCanvasData, isGeneratedPlaceholderUid })
 */
import { getCachedUser, getUserinfo } from '@/utils/userCache'
import { buildRootCard } from '../adapters/familyTreeNormalizer'

/**
 * @param {object} options
 * @param {import('vue').Ref<string>} options.rootUid - 根用户 uid
 * @param {import('vue').Ref<Array>} options.cardList - 画布卡片列表
 * @param {import('vue').Ref<Array>} options.lineList - 画布连线列表
 * @param {import('vue').Ref<number>} options.canvasWidth - 画布宽度
 * @param {import('vue').Ref<number>} options.canvasHeight - 画布高度
 * @param {Function} options.saveCanvasData - 持久化画布数据
 * @param {(uid: string) => boolean} options.isGeneratedPlaceholderUid - 占位符 uid 判断函数
 */
export function useCard(options = {}) {
	const { rootUid, cardList, lineList, canvasWidth, canvasHeight, saveCanvasData, isGeneratedPlaceholderUid } = options

	/**
	 * 初始化第一张（根）卡片
	 * 将根用户卡片居中放置在画布中央，清空连线列表
	 */
	function initRootCard() {
		const safeRootUid = String(rootUid.value || '').trim()
		if (!safeRootUid) {
			return
		}
		cardList.value = [buildRootCard(safeRootUid, { width: canvasWidth.value, height: canvasHeight.value })]
		lineList.value = []
		saveCanvasData?.()
	}

	// 正在加载中的 uid 集合，避免重复请求
	const loadingUidSet = new Set()

	/**
	 * 获取画布卡片的用户信息
	 * 处理三种情况：
	 * 1. 占位符 uid（5开头）-> 返回占位符用户信息
	 * 2. 已缓存 -> 返回缓存数据
	 * 3. 未缓存 -> 异步加载，返回空对象（加载完成后响应式更新）
	 */
	function getCardUserinfo(uid) {
		const safeUid = String(uid || '').trim()
		if (!safeUid) {
			return {}
		}
		// 空白占位卡片（关系图空位）不请求用户信息
		if (safeUid.startsWith('_blank_')) {
			return {}
		}
		// 占位符卡片
		if (isGeneratedPlaceholderUid && isGeneratedPlaceholderUid(safeUid)) {
			const placeholderCard = (cardList.value || []).find(item => String(item?.uid || '').trim() === safeUid)
			const isMan = String(placeholderCard?.placeholderRole || '').trim() === 'man'
			return {
				uid: safeUid,
				username: placeholderCard?.username || placeholderCard?.nickname || '未填入',
				nickname: placeholderCard?.nickname || placeholderCard?.username || '未填入',
				gender_index: isMan ? 1 : 2,
				avatar_url: '/static/navigationbar/profile.png',
				manage: false,
			}
		}
		// 已缓存或正在加载
		const cachedUser = getCachedUser(safeUid) || {}
		if (cachedUser.uid || loadingUidSet.has(safeUid)) {
			return cachedUser
		}
		// 异步加载
		loadingUidSet.add(safeUid)
		getUserinfo(safeUid).finally(() => {
			loadingUidSet.delete(safeUid)
		})
		return cachedUser
	}

	return {
		initRootCard,
		getCardUserinfo,
		loadingUidSet,
	}
}
