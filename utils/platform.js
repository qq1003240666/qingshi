/**
 * 客户端平台检测（从 profile.vue / storage-quota-upgrade-popup.vue 抽取）
 *
 * 利用 uni-app 条件编译，在编译期决定平台标识；
 * 若所有条件均未命中（极少见），回退到运行时 systemInfo.uniPlatform，最后兜底 'web'。
 */
export function detectClientPlatform() {
	// #ifdef MP-WEIXIN
	return 'mp-weixin'
	// #endif
	// #ifdef MP-TOUTIAO
	return 'mp-toutiao'
	// #endif
	// #ifdef APP-PLUS
	return 'app-plus'
	// #endif
	// #ifdef H5
	return 'h5'
	// #endif
	try {
		const systemInfo = uni.getSystemInfoSync()
		return systemInfo.uniPlatform || 'web'
	} catch (error) {
		return 'web'
	}
}
