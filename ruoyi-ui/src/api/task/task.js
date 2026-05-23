import request from '@/utils/request'
import service from "@/utils/request";
import Qs from "qs";
import servicePython from "@/utils/request-python";

export function createFileExportTask(row){
  return servicePython(
    {
      url: "/tasks/export",
      method: 'post',
      data: row
    }
  )
}

export function creatDownloadTask(row){
  return servicePython(
    {
      url: "/tasks/download",
      method: 'post',
      data: row
    }
  )

}

export function createTask(task) {
  return request(
    {
      url: "/tasks",
      method: 'post',
      data: task
    }
  )
}

export function listTask(query) {
  return service.get('/tasks/list', {
    params: query,
    paramsSerializer: function (params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}

export function listTaskResultByIds(query) {
  return service.get('/tasks/listResult', {
    params: query,
    paramsSerializer: function (params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}
export function getTaskById(id) {
  return service.get('/tasks', {
    params: id,
    paramsSerializer: function (params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}
export function deleteTaskById(id) {
  return request({
    url:'tasks',
    method:'delete',
    params: {id:id}

  })
}
export function updateTask(task) {
  return request(
    {
      url: "/tasks",
      method: 'put',
      data: task
    }
  )
}
