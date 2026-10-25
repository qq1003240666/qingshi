import { httpRequest } from './request'
import { logInfo } from './logger'


// 上传文件统一结果结构
// success: 整体是否有成功项；message: 提示文案；data: 每个文件的详细结果
// successList: 成功上传的 url 列表；failCount: 失败数量
function buildUploadResult(success, message, data = [], extra = {}) {
	return {
		success,
		message,
		data,
		successList: extra.successList || [],
		failCount: extra.failCount || 0
	}
}


function formatFileSizeText(fileSize) {
	const safeFileSize = Number(fileSize || 0)
	if (safeFileSize <= 0) {
		return '0B'
	}
	if (safeFileSize >= 1024 * 1024 * 1024) {
		return `${(safeFileSize / (1024 * 1024 * 1024)).toFixed(Number.isInteger(safeFileSize / (1024 * 1024 * 1024)) ? 0 : 1)}G`
	}
	if (safeFileSize >= 1024 * 1024) {
		return `${(safeFileSize / (1024 * 1024)).toFixed(0)}M`
	}
	if (safeFileSize >= 1024) {
		return `${Math.ceil(safeFileSize / 1024)}KB`
	}
	return `${safeFileSize}B`
}


function getFileNameFromPath(filePath) {
	const safeFilePath = String(filePath || '').trim()
	if (!safeFilePath) {
		return ''
	}
	return safeFilePath.replace(/\\/g, '/').split('/').pop() || ''
}


function getContentTypeByFileName(fileName) {
	const extension = String(fileName || '').split('.').pop()?.toLowerCase() || ''
	const contentTypeMap = {
		jpg: 'image/jpeg',
		jpeg: 'image/jpeg',
		png: 'image/png',
		gif: 'image/gif',
		webp: 'image/webp',
		bmp: 'image/bmp',
		svg: 'image/svg+xml',
		mp4: 'video/mp4',
		mov: 'video/quicktime',
		m4v: 'video/x-m4v',
		webm: 'video/webm',
		pdf: 'application/pdf',
		doc: 'application/msword',
		docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
		xls: 'application/vnd.ms-excel',
		xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
		txt: 'text/plain',
		zip: 'application/zip',
		rar: 'application/x-rar-compressed',
		'7z': 'application/x-7z-compressed',
		gz: 'application/gzip',
		tar: 'application/x-tar'
	}
	return contentTypeMap[extension] || 'application/octet-stream'
}


function normalizeContentType(contentType, fileName) {
	const safeContentType = String(contentType || '').trim().toLowerCase()
	if (safeContentType.includes('/')) {
		return safeContentType
	}
	if (safeContentType === 'image') {
		return 'image/jpeg'
	}
	if (safeContentType === 'video') {
		return 'video/mp4'
	}
	return getContentTypeByFileName(fileName)
}


function getLocalFileInfo(filePath) {
	return new Promise((resolve, reject) => {
		uni.getFileInfo({
			filePath,
			success: resolve,
			fail: reject
		})
	})
}


function uploadFilePromise(uploadOptions, onProgress) {
	return new Promise((resolve, reject) => {
		const uploadTask = uni.uploadFile({
			...uploadOptions,
			success: resolve,
			fail: reject
		})

		if (typeof onProgress === 'function' && uploadTask?.onProgressUpdate) {
			uploadTask.onProgressUpdate(progressResult => {
				onProgress(progressResult.progress)
			})
		}
	})
}


async function chooseLocalImages(count = 1, options = {}) {
	const { sizeType = [] } = options
	const finalSizeType = Array.isArray(sizeType) && sizeType.length ? sizeType : ['compressed', 'original']
	return new Promise((resolve, reject) => {
		// #ifdef MP-WEIXIN || MP-TOUTIAO
		uni.chooseMedia({
			count,
			mediaType: ['image'],
			sourceType: ['album'],
			sizeType: finalSizeType,
			success: resolve,
			fail: (error) => {
				logInfo('chooseMedia 调用失败', { error: error?.errMsg || error })
				reject(error)
			}
		})
		// #else
		uni.chooseImage({
			count,
			sourceType: ['album'],
			sizeType: finalSizeType,
			success: resolve,
			fail: (error) => {
				logInfo('chooseImage 调用失败', { error: error?.errMsg || error })
				reject(error)
			}
		})
		// #endif
	})
}


export async function chooseLocalImagesForPreview(options = {}) {
	const { count = 1, maxFileSizeBytes = 0, maxFileSizeMessage = '', sizeType = [] } = options

	try {
		const chooseResponse = await chooseLocalImages(count, { sizeType })
		const rawTempFiles = Array.isArray(chooseResponse.tempFiles)
			? chooseResponse.tempFiles
			: Array.isArray(chooseResponse.tempFilePaths)
				? chooseResponse.tempFilePaths.map(filePath => ({ path: filePath }))
				: []

		const chooseFiles = rawTempFiles.map((fileItem, index) => ({
			path: fileItem.tempFilePath || fileItem.path || chooseResponse.tempFilePaths?.[index] || '',
			size: fileItem.size || 0,
			name: getFileNameFromPath(fileItem.tempFilePath || fileItem.path || chooseResponse.tempFilePaths?.[index] || ''),
			contentType: getContentTypeByFileName(fileItem.tempFilePath || fileItem.path || chooseResponse.tempFilePaths?.[index] || '')
		}))

		const normalizedFiles = await normalizeLocalFiles({ files: chooseFiles })
		if (!normalizedFiles.length) {
			uni.showToast({ title: '请选择文件', icon: 'none' })
			return buildUploadResult(false, '无文件', [], { successList: [], failCount: 0 })
		}

		const safeMaxFileSizeBytes = Number(maxFileSizeBytes || 0)
		if (safeMaxFileSizeBytes > 0) {
			const oversizedFile = normalizedFiles.find(fileItem => Number(fileItem.fileSize || 0) > safeMaxFileSizeBytes)
			if (oversizedFile) {
				const toastTitle = String(maxFileSizeMessage || '').trim() || `文件不能超过${formatFileSizeText(safeMaxFileSizeBytes)}`
				uni.showToast({ title: toastTitle, icon: 'none' })
				return buildUploadResult(false, toastTitle, [], { successList: [], failCount: 0 })
			}
		}

	return buildUploadResult(true, '选择成功', normalizedFiles, { successList: [], failCount: 0 })
	} catch (error) {
		const errorMessage = error?.errMsg || ''
		if (errorMessage.includes('cancel') || errorMessage.includes('denied')) {
			return buildUploadResult(false, '用户取消', [], { successList: [], failCount: 0 })
		}
		logInfo('选择图片失败', { error: error?.message || error })
		uni.showToast({ title: '选择图片失败', icon: 'none' })
		return buildUploadResult(false, error?.message || '选择图片失败', [], { successList: [], failCount: 0 })
	}
}


function ensureFileExtension(fileName, contentType) {
	const safeFileName = String(fileName || '').trim()
	if (!safeFileName) {
		return ''
	}
	if (safeFileName.includes('.')) {
		return safeFileName
	}
	const extMap = {
		'image/jpeg': 'jpg',
		'image/png': 'png',
		'image/gif': 'gif',
		'image/webp': 'webp',
		'image/bmp': 'bmp',
		'image/svg+xml': 'svg',
		'video/mp4': 'mp4',
		'video/quicktime': 'mov',
		'video/x-m4v': 'm4v',
		'video/webm': 'webm',
		'application/pdf': 'pdf',
		'application/zip': 'zip',
		'application/x-zip-compressed': 'zip',
		'application/x-rar-compressed': 'rar',
		'application/vnd.rar': 'rar',
		'application/x-7z-compressed': '7z',
		'application/gzip': 'gz',
		'application/x-gzip': 'gz',
		'application/x-tar': 'tar'
	}
	const safeContentType = String(contentType || '').trim().toLowerCase()
	const ext = extMap[safeContentType] || 'jpg'
	return `${safeFileName}.${ext}`
}


async function normalizeLocalFiles({ files = [], tempFilePaths = [] } = {}) {
	if (Array.isArray(files) && files.length > 0) {
		const normalizedFiles = []
		for (const fileItem of files) {
			const filePath = String(fileItem.path || fileItem.tempFilePath || fileItem.filePath || '').trim()
			if (!filePath) {
				continue
			}
		const fileName = ensureFileExtension(
			String(fileItem.name || getFileNameFromPath(filePath)).trim(),
			fileItem.type || fileItem.contentType
		)
		let fileSize = Number(fileItem.size || 0)

			if (fileSize <= 0) {
				try {
					const fileInfo = await getLocalFileInfo(filePath)
					fileSize = Number(fileInfo.size || 0)
				} catch (error) {
					logInfo('获取本地文件信息失败', { error: error?.message || error, filePath, fileName })
				}
			}

			normalizedFiles.push({
				filePath,
				fileName,
				fileSize,
				contentType: normalizeContentType(fileItem.type || fileItem.contentType, fileName)
			})
		}

		return normalizedFiles.filter(fileItem => fileItem.filePath && fileItem.fileName && fileItem.fileSize > 0)
	}

	if (!Array.isArray(tempFilePaths) || tempFilePaths.length === 0) {
		return []
	}

	const normalizedFiles = []
	for (const tempFilePath of tempFilePaths) {
		const filePath = String(tempFilePath || '').trim()
		if (!filePath) {
			continue
		}
		const fileName = ensureFileExtension(getFileNameFromPath(filePath))
		let fileSize = 0
		try {
			const fileInfo = await getLocalFileInfo(filePath)
			fileSize = Number(fileInfo.size || 0)
		} catch (error) {
			logInfo('获取本地文件信息失败', { error: error?.message || error, filePath, fileName })
		}
		normalizedFiles.push({
			filePath,
			fileName,
			fileSize,
			contentType: getContentTypeByFileName(fileName)
		})
	}

	return normalizedFiles.filter(fileItem => fileItem.filePath && fileItem.fileName && fileItem.fileSize > 0)
}


export async function requestOssUploadSignature(payload = {}) {
	logInfo('请求 OSS 上传签名', payload)
	return httpRequest('/get_oss_upload_signature', payload)
}


async function requestSingleFileSignature(normalizedFile, uploadOptions) {
	const resolvedCustomObjectKey = typeof uploadOptions.custom_object_key_builder === 'function'
		? String(uploadOptions.custom_object_key_builder(normalizedFile) || '').trim()
		: String(uploadOptions.custom_object_key || '').trim()
	return requestOssUploadSignature({
		biz_type: uploadOptions.biz_type,
		of_uid: uploadOptions.of_uid,
		target_type: uploadOptions.target_type,
		custom_object_key: resolvedCustomObjectKey,
		file_name: normalizedFile.fileName,
		file_size: normalizedFile.fileSize,
		content_type: normalizedFile.contentType
	})
}


async function uploadSingleFileToOss(normalizedFile, signatureResult, index, totalCount, onProgress) {
	logInfo('开始直传 OSS 文件', {
		index,
		totalCount,
		filePath: normalizedFile.filePath,
		fileName: normalizedFile.fileName,
		object_key: signatureResult.object_key,
		host: signatureResult.host
	})

	const uploadResponse = await uploadFilePromise({
		url: signatureResult.host,
		filePath: normalizedFile.filePath,
		name: 'file',
		formData: signatureResult.form_data
	}, progress => {
		if (typeof onProgress === 'function') {
			onProgress(progress, index, totalCount, normalizedFile)
		}
	})

	logInfo('OSS 直传返回结果', {
		index,
		totalCount,
		fileName: normalizedFile.fileName,
		statusCode: uploadResponse?.statusCode,
		data: uploadResponse?.data || ''
	})

	if (Number(uploadResponse.statusCode) !== 200) {
		throw new Error(`OSS 上传失败，状态码 ${uploadResponse.statusCode}`)
	}
}


async function confirmOssUpload(signatureResult) {
	logInfo('请求确认 OSS 上传', {
		upload_file_id: signatureResult.upload_file_id,
		object_key: signatureResult.object_key
	})
	return httpRequest('/confirm_oss_upload', {
		upload_file_id: signatureResult.upload_file_id,
		object_key: signatureResult.object_key
	})
}


function buildSingleUploadItem(normalizedFile, signatureResult, confirmResult) {
	return {
		code: confirmResult.code,
		message: confirmResult.message || '上传成功',
		tempFilePath: normalizedFile.filePath,
		file_name: normalizedFile.fileName,
		object_key: signatureResult.object_key,
		upload_file_id: confirmResult?.data?.upload_file_id || '',
		url: confirmResult?.data?.url || '',
		file_info: confirmResult?.data?.file_info || {}
	}
}


export async function uploadFilesWithOss(options = {}) {
	const {
		files = [],
		tempFilePaths = [],
		biz_type = '',
		of_uid = '',
		target_type = '',
		custom_object_key = '',
		custom_object_key_builder = null,
		onProgress,
		maxFileSizeBytes = 0,
		maxFileSizeMessage = '',
		showResultToast = true
	} = options

	if (!biz_type || !of_uid) {
		uni.showToast({ title: '缺少上传参数', icon: 'none' })
		return buildUploadResult(false, '缺少上传参数', [], { successList: [], failCount: 0 })
	}

	const normalizedFiles = await normalizeLocalFiles({ files, tempFilePaths })
	logInfo('归一化后的上传文件列表', {
		biz_type,
		of_uid,
		fileCount: normalizedFiles.length,
		files: normalizedFiles
	})
	if (!normalizedFiles.length) {
		uni.showToast({ title: '请选择文件', icon: 'none' })
		return buildUploadResult(false, '无文件', [], { successList: [], failCount: 0 })
	}

	const safeMaxFileSizeBytes = Number(maxFileSizeBytes || 0)
	if (safeMaxFileSizeBytes > 0) {
		const oversizedFile = normalizedFiles.find(fileItem => Number(fileItem.fileSize || 0) > safeMaxFileSizeBytes)
		if (oversizedFile) {
			const toastTitle = String(maxFileSizeMessage || '').trim() || `文件不能超过${formatFileSizeText(safeMaxFileSizeBytes)}`
			uni.showToast({ title: toastTitle, icon: 'none' })
			return buildUploadResult(false, toastTitle, [], { successList: [], failCount: 0 })
		}
	}

	const uploadResults = []
	for (let index = 0; index < normalizedFiles.length; index += 1) {
		const normalizedFile = normalizedFiles[index]
		try {
			logInfo('开始处理单个上传文件', {
				index,
				totalCount: normalizedFiles.length,
				fileName: normalizedFile.fileName,
				fileSize: normalizedFile.fileSize,
				contentType: normalizedFile.contentType
			})

			const signatureResponse = await requestSingleFileSignature(normalizedFile, {
				biz_type,
				of_uid,
				target_type,
				custom_object_key,
				custom_object_key_builder,
			})
			if (!signatureResponse || signatureResponse.code !== 200) {
				throw new Error(signatureResponse?.message || '获取签名失败')
			}
			logInfo('获取上传签名成功', signatureResponse)

			await uploadSingleFileToOss(normalizedFile, signatureResponse.data || {}, index, normalizedFiles.length, onProgress)
			const confirmResult = await confirmOssUpload(signatureResponse.data || {})
			if (!confirmResult || confirmResult.code !== 200) {
				throw new Error(confirmResult?.message || '确认上传失败')
			}
			logInfo('确认上传成功', confirmResult)

			uploadResults.push(buildSingleUploadItem(normalizedFile, signatureResponse.data || {}, confirmResult))
		} catch (error) {
			logInfo('单个文件上传失败', {
				error: error?.message || error,
				index,
				totalCount: normalizedFiles.length,
				fileName: normalizedFile.fileName,
				filePath: normalizedFile.filePath
			})
			uploadResults.push({
				code: 500,
				message: error?.message || '上传失败',
				tempFilePath: normalizedFile.filePath,
				file_name: normalizedFile.fileName,
				object_key: '',
				upload_file_id: '',
				url: '',
				file_info: {}
			})
		}
	}

	const successList = uploadResults.filter(item => item.code === 200).map(item => item.url)
	const failCount = uploadResults.length - successList.length
	logInfo('上传流程结束', {
		successList,
		failCount,
		uploadResults
	})

	if (!successList.length) {
		if (showResultToast) {
			uni.showToast({ title: '全部上传失败', icon: 'none' })
		}
		return buildUploadResult(false, '全部上传失败', uploadResults, { successList: [], failCount })
	}

	if (showResultToast) {
		if (failCount > 0) {
			uni.showToast({ title: `成功${successList.length}个，失败${failCount}个`, icon: 'none' })
		} else {
			uni.showToast({ title: '上传成功', icon: 'success' })
		}
	}

	return buildUploadResult(true, `成功${successList.length}个，失败${failCount}个`, uploadResults, { successList, failCount })
}


// 使用后端签发的专用直传凭证上传单个文件（如主页 ZIP 链路）。
// 与 uploadFilesWithOss 的区别：不走通用配额预占/confirm 确认流程，
// signature 由业务专用接口（如 /homepage/get_zip_upload_signature）返回，
// 结构为 { host, object_key, form_data }，直传成功即完成。
export async function uploadFileWithSignature({ filePath = '', fileName = '', signature = {}, onProgress } = {}) {
	const safeFilePath = String(filePath || '').trim()
	const host = String(signature.host || '').trim()
	const objectKey = String(signature.object_key || '').trim()
	const formData = signature.form_data || {}
	if (!safeFilePath || !host || !objectKey) {
		return { code: 400, message: '上传参数不完整', data: {} }
	}

	logInfo('开始专用凭证直传 OSS', { filePath: safeFilePath, fileName, object_key: objectKey, host })
	try {
		const uploadResponse = await uploadFilePromise({
			url: host,
			filePath: safeFilePath,
			name: 'file',
			formData
		}, progress => {
			if (typeof onProgress === 'function') {
				onProgress(progress)
			}
		})
		logInfo('专用凭证直传返回结果', { object_key: objectKey, statusCode: uploadResponse?.statusCode, data: uploadResponse?.data || '' })
		if (Number(uploadResponse.statusCode) !== 200) {
			return { code: Number(uploadResponse.statusCode) || 500, message: `OSS 上传失败，状态码 ${uploadResponse.statusCode}`, data: {} }
		}
		return { code: 200, message: '上传成功', data: { object_key: objectKey } }
	} catch (error) {
		logInfo('专用凭证直传失败', { error: error?.message || error?.errMsg || error, object_key: objectKey })
		return { code: 500, message: error?.message || '上传失败', data: {} }
	}
}


export async function chooseAndUploadImagesWithOss(options = {}) {
	const {
		count = 1,
		biz_type = '',
		of_uid = '',
		target_type = '',
		custom_object_key = '',
		custom_object_key_builder = null,
		onProgress,
		maxFileSizeBytes = 0,
		maxFileSizeMessage = '',
		sizeType = [],
		showResultToast = true
	} = options

	try {
		const chooseResult = await chooseLocalImagesForPreview({
			count,
			maxFileSizeBytes,
			maxFileSizeMessage,
			sizeType
		})
		if (!chooseResult.success || !Array.isArray(chooseResult.data) || !chooseResult.data.length) {
			return chooseResult
		}

		return uploadFilesWithOss({
			files: chooseResult.data,
			biz_type,
			of_uid,
			target_type,
			custom_object_key,
			custom_object_key_builder,
			onProgress,
			maxFileSizeBytes,
			maxFileSizeMessage,
			showResultToast
		})
	} catch (error) {
		const errorMessage = error?.errMsg || ''
		if (errorMessage.includes('cancel') || errorMessage.includes('denied')) {
			return buildUploadResult(false, '用户取消', [], { successList: [], failCount: 0 })
		}
		logInfo('选择图片失败', { error: error?.message || error })
		uni.showToast({ title: '选择图片失败', icon: 'none' })
		return buildUploadResult(false, error?.message || '选择图片失败', [], { successList: [], failCount: 0 })
	}
}


// 删除已上传的 OSS 文件
//
// 责任分工说明：
// 本方法只负责调用后端 /delete_oss_file 接口，完成「upload_files 状态更新 + OSS 对象删除 + 用户配额释放」。
// 「业务引用清除」由调用方（页面/业务模块）负责，不在本方法内处理。
// 原因：业务引用分散在各业务集合（如 career_events.media、time_capsules.attachment、homepage_agreement 等），
// 上传层无法感知具体业务字段，强行清理会越权且易错。
// 调用方删除流程：
//   1. 先清除业务集合中的文件引用字段（如把 career_events.media 中对应 url 置空或移除）
//   2. 再调用本方法 deleteUploadedOssFile({ upload_file_id, url }) 清理文件生命周期记录
// 两个步骤的顺序不可颠倒：先清业务引用，再删文件，避免出现"文件已删但业务还引用"的悬空状态。
export async function deleteUploadedOssFile({ upload_file_id = '', file_url = '', url = '' } = {}) {
	const finalUrl = String(file_url || url || '').trim()
	if (!upload_file_id && !finalUrl) {
		uni.showToast({ title: '缺少删除参数', icon: 'none' })
		return { code: 400, message: '缺少删除参数', data: {} }
	}

	logInfo('请求删除 OSS 文件', { upload_file_id, url: finalUrl })
	const response = await httpRequest('/delete_oss_file', {
		upload_file_id,
		url: finalUrl
	})
	logInfo('删除 OSS 文件返回结果', {
		upload_file_id,
		url: finalUrl,
		response
	})
	if (response.code !== 200) {
		uni.showToast({ title: response.message || '删除失败', icon: 'none' })
		return response
	}

	uni.showToast({ title: '删除成功', icon: 'success' })
	return response
}


export async function uploadFiles(files = [], options = {}) {
	return uploadFilesWithOss({
		files,
		...options
	})
}


export async function deleteUploadedFile(payload = {}) {
	return deleteUploadedOssFile(payload)
}
