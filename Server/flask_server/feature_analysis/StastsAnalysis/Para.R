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

  df <- read.csv(path)
  n <- nrow(df)
  if (!"class" %in% names(df)) {
    stop("CSV 缺少 class 列，无法划分训练/测试集")
  }
  # 分层划分：避免纯随机导致训练集只有单一 class，进而 cv.glmnet 报错
  train_indices <- integer(0)
  test_indices <- integer(0)
  for (cl in sort(unique(df$class))) {
    ix <- which(df$class == cl)
    ni <- length(ix)
    sh <- sample(ix)
    if (ni == 1L) {
      train_indices <- c(train_indices, sh)
    } else {
      nt <- max(1L, min(ni - 1L, floor(train_ratio * ni)))
      train_indices <- c(train_indices, sh[seq_len(nt)])
      test_indices <- c(test_indices, sh[seq.int(nt + 1L, ni)])
    }
  }
  if (length(test_indices) < 1L) {
    stop("样本过少或类别极不平衡，无法划分出测试集；请增加病例（建议每类≥2例）")
  }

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

