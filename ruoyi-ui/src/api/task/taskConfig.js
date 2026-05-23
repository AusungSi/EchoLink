import request from "@/utils/request";
import service from "@/utils/request";
import Qs from "qs";

export function createTaskConfig(taskConfig) {
  return request(
    {
      url: "/task/configs",
      method: 'post',
      data: taskConfig
    }
  )
}
export function listTaskConfig(query) {
  return service.get('/task/configs/list', {
    params: query,
    paramsSerializer: function (params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}
export function deleteTaskConfig(query) {
  return service.delete('/task/configs', {
    params: query,
    paramsSerializer: function (params) {
      return Qs.stringify(params, {arrayFormat: 'repeat'})
    }
  })
}
