# 测试R环境初始化
print("[ResponseLog][INFO]: 开始测试R环境")
print("[ResponseLog][PROGRESS]: 5")

# 测试库加载
tryCatch({
  print("[ResponseLog][INFO]: 加载FunctionSets.R")
  source("FunctionSets.R")
  print("[ResponseLog][INFO]: FunctionSets.R加载成功")
  print("[ResponseLog][PROGRESS]: 50")
}, error = function(e) {
  print(paste("[ResponseLog][ERROR]: 加载FunctionSets.R失败:", conditionMessage(e)))
  quit(status = 1)
})

print("[ResponseLog][INFO]: R环境测试完成")
print("[ResponseLog][PROGRESS]: 100")
