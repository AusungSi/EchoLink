import request from '@/utils/request'

let apiBase = "/statistic"
export function getDataViewStatistic() {
  return request({
    url: apiBase + "/dataView", method: 'get'
  })
}
