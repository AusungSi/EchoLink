import request from '@/utils/request'

// 检查图像是否有对应的mask文件
export function checkMaskExists(imagePath, datasetId) {
  return request({
    url: '/annotation/save/check_mask',
    method: 'get',
    params: {
      image_path: imagePath,
      dataset_id: datasetId
    }
  }).then(response => {
    return response.data && response.data.mask_exists
  })
}

// 对已标注数据进行特征提取
export function extractFeaturesFromAnnotated(data) {
  return request({
    url: '/feature/extraction/submit_annotated',
    method: 'post',
    data
  })
}

// 获取特征提取进度
export function getExtractionProgress(taskId) {
  return request({
    url: `/task/progress/${taskId}`,
    method: 'get'
  })
}

// 下载特征提取结果
export function downloadExtractionResult(taskId) {
  return request({
    url: `/task/result/${taskId}/download`,
    method: 'get',
    responseType: 'blob'
  }).then(response => {
    const blob = new Blob([response.data])
    const link = document.createElement('a')
    link.href = window.URL.createObjectURL(blob)
    link.download = `feature_extraction_${taskId}.csv`
    link.click()
    window.URL.revokeObjectURL(link.href)
  })
}

// 提交特征分析任务
export function submitFeatureAnalysis(data) {
  return request({
    url: '/feature/analysis/submit',
    method: 'post',
    data
  })
}

// 获取特征分析结果
export function getFeatureAnalysisResult(path) {
  return request({
    url: '/feature/analysis/result',
    method: 'get',
    params: { path }
  })
}

// 获取数据集中的图像列表
export function getDatasetImages(datasetId, modality) {
  return request({
    url: `/dataset/${datasetId}/images`,
    method: 'get',
    params: { modality }
  })
}