# 最简单的测试脚本
print("[ResponseLog][INFO]: R脚本开始执行")
print("[ResponseLog][PROGRESS]: 10")

# 测试变量是否正确设置
print(paste("[ResponseLog][INFO]: modality =", modality))
print(paste("[ResponseLog][INFO]: input_path =", input_path))
print(paste("[ResponseLog][INFO]: output_path =", output_path))
print(paste("[ResponseLog][INFO]: class_label1 =", class_label1))
print(paste("[ResponseLog][INFO]: class_label2 =", class_label2))

print("[ResponseLog][PROGRESS]: 50")

# 测试文件是否存在
csv_path <- paste0(input_path, modality, ".csv")
print(paste("[ResponseLog][INFO]: 检查CSV文件:", csv_path))

if (file.exists(csv_path)) {
  print("[ResponseLog][INFO]: CSV文件存在")

  # 尝试读取
  tryCatch({
    data <- read.csv(csv_path)
    print(paste("[ResponseLog][INFO]: 成功读取CSV，行数:", nrow(data), "列数:", ncol(data)))
    print("[ResponseLog][PROGRESS]: 100")
  }, error = function(e) {
    print(paste("[ResponseLog][ERROR]: 读取CSV失败:", conditionMessage(e)))
  })
} else {
  print(paste("[ResponseLog][ERROR]: CSV文件不存在:", csv_path))
}
