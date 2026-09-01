/**
 * 通用分页列表加载逻辑（从 mySpace.vue / mySpaceList.vue 抽取）
 *
 * 用法：
 *   const { list, loading, noMore, loadList, loadMore } = usePagedList({
 *     endpoint: '/homepage/get_my_list',
 *     dataKey: 'homepage_list',
 *     buildParams: () => ({ status: currentStatus.value }),  // 可选，返回额外请求参数
 *   })
 *
 * 模板侧通过解构重命名即可保持原变量名：
 *   const { list: homepageList, ... } = usePagedList(...)
 */
import { ref } from 'vue'
import { httpRequest } from '@/utils/request'

export function usePagedList(options = {}) {
	const {
		endpoint,
		buildParams = () => ({}),
		dataKey = 'homepage_list',
		pageSize = 20,
		silent = true,
	} = options

	const list = ref([])
	const loading = ref(false)
	const page = ref(1)
	const noMore = ref(false)

	async function loadList(reset = false) {
		if (loading.value) return
		if (reset) {
			page.value = 1
			noMore.value = false
			list.value = []
		}
		if (noMore.value) return
		loading.value = true
		try {
			const response = await httpRequest(endpoint, {
				...buildParams(),
				page: page.value,
				page_size: pageSize,
			}, { showErrorToast: silent })
			if (response?.code === 200) {
				const incoming = response.data?.[dataKey] || []
				list.value = reset ? incoming : [...list.value, ...incoming]
				if (incoming.length < pageSize) {
					noMore.value = true
				} else {
					page.value++
				}
			}
		} catch (err) {
			// 静默
		} finally {
			loading.value = false
		}
	}

	function loadMore() {
		if (!loading.value && !noMore.value) {
			loadList(false)
		}
	}

	return { list, loading, page, noMore, loadList, loadMore }
}
