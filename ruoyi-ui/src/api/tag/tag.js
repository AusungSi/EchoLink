import request from '@/utils/request'

export function listTags(){

  return request(
    {
      url:"/tags",
      method:'get'
    }
  )
}
export function addTag(tag){
  return request(
    {
      url:"/tags",
      method:'post',
      data:tag
    }
  )
}

export function deleteTag(id){
  return request(
    {
      url:"/tags/"+id,
      method:'delete',
    }
  )
}
