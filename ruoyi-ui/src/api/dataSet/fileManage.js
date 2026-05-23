import servicePython from "@/utils/request-python";
import request from "@/utils/request";

let apiBase = "/dataset/manage"
export function getPathInfo(query) {
  return servicePython({
    url: apiBase + "/pathInfo", method: 'get', params: query
  })
}

export function getDatasetFileInfo(query) {
  return servicePython({
    url: apiBase + "/datasetFileInfo", method: 'get', params: query
  })
}

export function getPathFileNum(query) {
  return servicePython({
    url: apiBase + "/getPathFileNum", method: 'get', params: query
  })
}
export function getReIndexes(query) {
  return servicePython({
    url: apiBase + "/reIndexes", method: 'get', params: query
  })
}

export function getReIndexesState(query) {
  return servicePython({
    url: apiBase + "/reIndexes/state", method: 'get', params: query
  })
}
export function uploadFileBatch(query,data) {
  return servicePython({
    url: apiBase + "/uploadBatch", method: 'post', data: data,params:query
  })
}
export function getDataSetFileIndexes(query) {
  return servicePython({
    url: apiBase + "/indexes", method: 'get', params: query
  })
}
