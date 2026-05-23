import request from '@/utils/request'

let apiBase = "/anaClass"

export function listClass(query) {
  return request({
    url: apiBase + "/query", method: 'post', data: query
  })
}
export function getLabelClass(id) {
  return request({
    url: apiBase + "/id", method: 'get', params: {id:id}
  })
}
export function addClass(formConfig) {
  return request({
    url: apiBase, method: 'post', data: formConfig
  })
}

export function deleteClass(id) {
  return request({
    url: apiBase, method: 'delete', params: id
  })
}


export function updateClass(formConfig) {
  return request({
    url: apiBase, method: 'put', data: formConfig
  })
}
