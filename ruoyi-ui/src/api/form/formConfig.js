import request from '@/utils/request'

export function listFormConfig(formConfig){

  return request(
    {
      url:"/anaFormConfig/query",
      method:'post',
      data:formConfig
    }
  )
}

export function getFormConfig(query){

  return request(
    {
      url:"/anaFormConfig/id",
      method:'get',
      params:query
    }
  )
}
export function addFormConfig(formConfig){
  return request(
    {
      url:"/anaFormConfig",
      method:'post',
      data:formConfig
    }
  )
}

export function deleteFormConfig(id){
  return request(
    {
      url:"/anaFormConfig/"+id,
      method:'delete',
    }
  )
}


export function updateFormConfig(formConfig){
  return request(
    {
      url:"/anaFormConfig",
      method:'put',
      data:formConfig
    }
  )
}
