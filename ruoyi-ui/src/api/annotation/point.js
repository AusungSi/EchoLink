import request from '@/utils/request'

// 查询点列表
export function listPoint(query) {
  return request({
    url: '/annotation/point/list',
    method: 'get',
    params: query
  })
}

// 查询点详细
export function getPoint(id) {
  return request({
    url: '/annotation/point/' + id,
    method: 'get'
  })
}

// 新增点
export function addPoint(data) {
  return request({
    url: '/annotation/point',
    method: 'post',
    data: data
  })
}

// 修改点
export function updatePoint(data) {
  return request({
    url: '/annotation/point',
    method: 'put',
    data: data
  })
}

// 删除点
export function delPoint(id) {
  return request({
    url: '/annotation/point/' + id,
    method: 'delete'
  })
}
