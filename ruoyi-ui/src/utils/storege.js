export const saveObj=(key,data)=>{
  localStorage.setItem(key,JSON.stringify(data))
}

export const getObj=(key)=>{
  return JSON.parse(localStorage.getItem(key))
}
