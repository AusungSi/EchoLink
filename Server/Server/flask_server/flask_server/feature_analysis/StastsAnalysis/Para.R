print("[ResponseLog][INFO]: 正在划分数据集")

myc <- c('aquamarine3', 'firebrick3', 'dodgerblue3', 'cyan3', '#FF6600', '#FF9900', 'blueviolet')
model_list <- c("SVM", "RF", "LR", "NB", "XGB")


##################### 配置参数 #####################
# 随机种子
seed <- 666
# 归一化方式 z-score min-max
normalzie_method <- "min-max"
# 特征选择方式  glm  mRmR
feature_select_method <- "glm"
# 训练集比例
train_ratio <- 0.7
# 保留的特征数目
num_of_feature <- 10
####################################################

set.seed(seed)  # 设置随机种子以确保结果可重复


r <- try({
  modalities <- strsplit(modality, split = "\\+")[[1]]
  path <- paste0(input_path,  modalities[1], ".csv")
  savepath <- paste0(output_path)
  print(savepath)

  n <- nrow(read.csv(path))
  indices <- sample(1:n, n, replace = FALSE) # 索引
  train_size <- floor(train_ratio * n) # train, 下取整
  train_indices <- indices[1:train_size]  # 训练集
  test_indices <- indices[(train_size + 1):n]   # 测试集

  # 保存数据划分结果
  if (!file.exists(savepath)) {
    dir.create(savepath, recursive = TRUE)
  }
  write.table(train_indices, paste0(savepath, "train_indices.txt"), col.names = FALSE, row.names = FALSE)
  write.table(test_indices, paste0(savepath, "test_indices.txt"), col.names = FALSE, row.names = FALSE)
})
if (inherits(r, "try-error")) {
  print(paste("[ResponseLog][ERROR]: ",r))
  stop()
} else if (inherits(r, "try-warning")) {
  print(paste("[ResponseLog][WARN]: ",r))
}
print("[ResponseLog][INFO]: 数据集划分完成")
print("[ResponseLog][PROGRESS]: 10")



# 将数据框中的列转换为向量
basepath <- savepath

