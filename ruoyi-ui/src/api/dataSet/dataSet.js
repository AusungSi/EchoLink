import request from '@/utils/request'

let apiBase = "/anaDataSet"

export function listDataSet(query) {
  return request({
    url: apiBase + "/list", method: 'get', params: query
  })
}

export function queryDataSet(query) {
  return request({
    url: apiBase + "/query", method: 'get', params: query
  })
}

export function addDataSet(formConfig) {
  return request({
    url: apiBase, method: 'post', data: formConfig
  })
}

export function deleteDataSet(id) {
  return request({
    url: apiBase, method: 'delete', params: id
  })
}


export function updateDataSet(formConfig) {
  return request({
    url: apiBase, method: 'put', data: formConfig
  })
}

