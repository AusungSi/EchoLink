export function isNotNull(data){
  return data!==null&&data!==undefined
}

export function getOrDefault(data,defaultValue){
  return isNotNull(data)?data:defaultValue
}
