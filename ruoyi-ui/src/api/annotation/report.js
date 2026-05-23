import request from '@/utils/request'

// 查询诊断报告，字段待定列表
export function listReport(query) {
  return request({
    url: '/annotation/report/list',
    method: 'get',
    params: query
  })
}

// 查询诊断报告，字段待定详细
export function getReport(id) {
  return request({
    url: '/annotation/report/' + id,
    method: 'get'
  })
}

// 新增诊断报告，字段待定
export function addReport(data) {
  return request({
    url: '/annotation/report',
    method: 'post',
    data: data
  })
}

// 修改诊断报告，字段待定
export function updateReport(data) {
  return request({
    url: '/annotation/report',
    method: 'put',
    data: data
  })
}

// 删除诊断报告，字段待定
export function delReport(id) {
  return request({
    url: '/annotation/report/' + id,
    method: 'delete'
  })
}
