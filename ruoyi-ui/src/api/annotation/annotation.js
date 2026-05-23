import request from '@/utils/request'

// 查询标记列表
export function listAnnotation(query) {
  return request({
    url: '/annotation/annotation/list',
    method: 'get',
    params: query
  })
}

// 查询切片列表
export function getSlice(query) {
  return request({
    url: '/annotation/section/get/list',
    method: 'get',
    params: query
  })
}

// 保存标注数据
export function saveAnnotation(data) {
  return request({
    url: '/annotation/annotation/save',
    method: 'post',
    data: data
  })
}

// 查询标记详细
export function getAnnotation(id) {
  return request({
    url: '/annotation/annotation/' + id,
    method: 'get'
  })
}

// 新增标记
export function addAnnotation(data) {
  return request({
    url: '/annotation/annotation',
    method: 'post',
    data: data
  })
}

// 修改标记
export function updateAnnotation(data) {
  return request({
    url: '/annotation/annotation',
    method: 'put',
    data: data
  })
}

// 删除标记
export function delAnnotation(id) {
  return request({
    url: '/annotation/annotation/' + id,
    method: 'delete'
  })
}
