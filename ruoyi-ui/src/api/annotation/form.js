import request from '@/utils/request'

// 查询诊断单，字段待定列表
export function listForm(query) {
  return request({
    url: '/annotation/form/list',
    method: 'get',
    params: query
  })
}

// 查询诊断单，字段待定详细
export function getForm(id) {
  return request({
    url: '/annotation/form/' + id,
    method: 'get'
  })
}

// 新增诊断单，字段待定
export function addForm(data) {
  return request({
    url: '/annotation/form',
    method: 'post',
    data: data
  })
}

// 修改诊断单，字段待定
export function updateForm(data) {
  return request({
    url: '/annotation/form',
    method: 'put',
    data: data
  })
}

// 删除诊断单，字段待定
export function delForm(id) {
  return request({
    url: '/annotation/form/' + id,
    method: 'delete'
  })
}
