import request from '@/utils/request'
import Qs from "qs";
import service from "@/utils/request";

// 查询患者信息列表
export function listPatient(query) {
  return service.get('/patient/patient/list',{
    params: query,
    paramsSerializer: function(params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}

export function listPatientUnMarked(query) {
  return service.get('/patient/patient/listUnMarked',{
    params: query,
    paramsSerializer: function(params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}

export function listPatientSelected(pageSize,pageNum,query) {
  return service.post('/patient/patient/listSelected?pageSize='+pageSize+"&pageNum="+pageNum,query)
}

export function listSelectedContrary(pageSize,pageNum,query) {
  return service.post('/patient/patient/listSelectedContrary?pageSize='+pageSize+"&pageNum="+pageNum,query)
}
// 修改患者信息
export function deleteAnanotation(data) {
  return request({
    url: '/patient/patient/clear/doctor',
    method: 'post',
    data: data
  })
}


export function getlistcheckitem(query) {
  return request({
    url: '/patient/patient/getCheckItemStatistics',
    method: 'get',
    params: query
  })
}
// 查询患者信息数据统计
export function getPatientStatistics(query) { // 方法名为前端的调用方法，可以自己起名字
  return request({
    url: '/patient/patient/getStatistics', // 这里和接口文档上的url保持一致
    method: 'get',
    params: query
  })
}

// 查询患者信息详细
export function getPatient(id) {
  return request({
    url: '/patient/patient/' + id,
    method: 'get'
  })
}

// 新增患者信息
export function addPatient(data) {
  return request({
    url: '/patient/patient',
    method: 'post',
    data: data
  })
}

export function addPatientBatch(patients) {
  return request({
    url: '/patient/patient/saveOrUpdateBatch',
    method: 'post',
    data: patients
  })
}
// 修改患者信息
export function updatePatient(data) {
  return request({
    url: '/patient/patient',
    method: 'put',
    data: data
  })
}

// 删除患者信息
export function delPatient(id) {
  return request({
    url: '/patient/patient/' + id,
    method: 'delete'
  })
}
///annotation/section
export function uploadAnnotationImage(patientId,url,thumbUrl){
  return request({
    url: '/annotation/section',
    method: 'post',
    data: {
      patientId:patientId,
      url: url,
      thumbUrl: thumbUrl
    }
  })
}
