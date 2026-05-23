import request from '@/utils/request'

// 查询切片列表
export function listSection(query) {
  return request({
    url: '/annotation/section/list',
    method: 'get',
    params: query
  })
}

// 查询切片详细
export function getSection(id) {
  return request({
    url: '/annotation/section/' + id,
    method: 'get'
  })
}

// 新增切片
export function addSection(data) {
  return request({
    url: '/annotation/section',
    method: 'post',
    data: data
  })
}

// 修改切片
export function updateSection(data) {
  return request({
    url: '/annotation/section',
    method: 'put',
    data: data
  })
}

// 删除切片
export function delSection(id) {
  return request({
    url: '/annotation/section/' + id,
    method: 'delete'
  })
}
