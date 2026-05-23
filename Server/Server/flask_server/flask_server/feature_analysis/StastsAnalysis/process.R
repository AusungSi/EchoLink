library(writexl)

source("statistical_pre_select.R")
source("FunctionSets.R")

print("[ResponseLog][INFO]: 初始化输入输出")

if (length(strsplit(modality, split = "\\+")[[1]]) != 1){
  modalities <- strsplit(modality, split = "\\+")[[1]]
  for (i in 1:length(modalities)){
    path <- paste0(input_path,modalities[i], ".csv")
    result <- dataload_normalize(path, normalzie_method,train_indices, test_indices, modalities[i])
    if (i == 1){
      train_data <- result$train_data[,1:ncol(result$train_data)-1]
      test_data <- result$test_data[,1:ncol(result$test_data)-1]
      data <- result$data[,1:ncol(result$data)-1]
      combined_data <- list(train_data = train_data, test_data = test_data, data = data)
    }else if (i == length(modalities)){
      combined_data$train_data <- cbind(combined_data$train_data, result$train_data)
      combined_data$test_data <- cbind(combined_data$test_data, result$test_data)
      combined_data$data <- cbind(combined_data$data, result$data)
    }
    else{
      combined_data$train_data <- cbind(combined_data$train_data, result$train_data[,-ncol(result$train_data)])
      combined_data$test_data <- cbind(combined_data$test_data, result$test_data[,-ncol(result$test_data)])
      combined_data$data <- cbind(combined_data$data, result$data[,-ncol(result$data)])
    }
  }
  result <- combined_data
}else{
  path <- paste0(input_path,modality, ".csv")
  result <- dataload_normalize(path, normalzie_method,train_indices, test_indices, modality)
}
print("[ResponseLog][PROGRESS]: 20")

savepath <-paste0(basepath, "/", modality)
if (!file.exists(savepath)) {
  dir.create(savepath, recursive = TRUE)
}else{
  file.remove(list.files(savepath, full.names = TRUE))
}


train_data <- result$train_data
test_data <- result$test_data
data <- result$data

print("[ResponseLog][INFO]: 开始特征选择")

### 特征选择 ###
# 初始特征选择--统计检验  t-test anova
selected_feats <- select_by_statis(train_data, 't-test')
cols <- c(unlist(selected_feats$feats))
train_feature <- train_data %>% select(all_of(cols))
train_feature$class <- train_data$class
test_feature <- test_data %>% select(all_of(cols))
test_feature$class <- test_data$class
data_feature <- data %>% select(all_of(cols))
data_feature$class <- data$class
print("[ResponseLog][PROGRESS]: 30")

print("[ResponseLog][INFO]: 开始绘制特征热力图")

# 绘制特征热力图
y_indices = which(names(data_feature)=='class')
A <- arrange(data_feature, class)
A <- A[-y_indices]
filename <- paste0(savepath, "/heatmap.png")
pheatmap(A, cellwidth = 5, cluster_cols = FALSE, show_colnames = T, show_rownames = F, angle_col = "45", cellheight = 2, fontsize = 5, filename = filename)
print("[ResponseLog][PROGRESS]: 45")

print("[ResponseLog][INFO]: 开始二次特征选择")

# 二次特征选择——机器学习  mRmR or glm
for (m in which(sapply(train_feature, class)!="numeric")){
  train_feature[,m]=as.numeric(unlist(train_feature[,m]))
} 

target_indices = which(names(train_feature)=='class')
if (feature_select_method == "mRmR"){
  selected_feats <- select_by_mRmR(train_feature, target_indices, number = num_of_feature)
}else if (feature_select_method == "glm"){
  selected_feats <- select_by_glm(train_feature, save_path=savepath)
  if (length(selected_feats$feats) > num_of_feature ){
    selected_feats$feats <- selected_feats$feats[order(-abs(selected_feats$score))][1:num_of_feature]
  }else{
    num_of_feature <- length(selected_feats$feats)
  }
  cv_lasso_model <- selected_feats$cv_lasso_model
  png(filename=paste0(savepath,"/cv_lasso_model.png"))
  plot(cv_lasso_model)

}

cols <- c(unlist(selected_feats$feats), "class")
train_fined_data <- train_feature %>% select(all_of(cols))
test_fined_data <- test_feature %>% select(all_of(cols))
fined_data <- data_feature %>% select(all_of(cols))

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的诺莫图")
print("[ResponseLog][PROGRESS]: 50")

# 绘制二次筛选后特征的诺莫图
if (num_of_feature < 5){
  dd=datadist(fined_data)
  options(datadist="dd")
  nomo <- plot_nomogram(fined_data)
#   plot(nomo)
#   pdf(file=paste0(savepath,"/nomogram.pdf"), width=10, height=6)
  ggsave(paste0(savepath,"/nomogram.png"), width=10, height=6,dpi = 360)

#   plot(nomo)
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的直方图")
print("[ResponseLog][PROGRESS]: 55")

# 绘制二次筛选后特征的直方图
hist <- plot_hist(cols[1:num_of_feature], fined_data)
for (i in 1:num_of_feature){
#   plot(hist[[i]])
#   pdf(file=paste0(savepath,"/hist_",cols[i],".pdf"), width=10, height=6)
  ggsave(paste0(savepath,"/hist_",cols[i],".png"), width=10, height=6,dpi = 360)
#   plot(hist[[i]])
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的箱线图")
print("[ResponseLog][PROGRESS]: 60")

# 绘制二次筛选后特征的箱线图
boxplot <- plot_boxplot(fined_data)
for (i in 1:num_of_feature){
  col <- colnames(fined_data)[i]
#   plot(boxplot[[col]])
#   pdf(file=paste0(savepath,"/boxplot_",cols[i],".pdf"), width=10, height=6)
  ggsave(paste0(savepath,"/boxplot_",cols[i],".png"), width=10, height=6,dpi = 360)
#   plot(boxplot[[col]])
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的相关性图")
print("[ResponseLog][PROGRESS]: 70")

# 绘制二次筛选后特征的相关性图
mcor <- cor(fined_data[-ncol(fined_data)]) # 计算相关矩阵
round(mcor, digits = 2) # 保留两位小数
tiff(file=paste0(savepath,"/corr.png"), width=10, height=6, units = 'in', res = 360)
corrplot(mcor,
              method = 'circle',
              type = 'full',
              order = 'original',
              tl.col = "black",
              tl.cex = 0.85,
              diag = FALSE, # 不显示对角线
              cl.length = 5,
              cl.cex = 1)

# 根据相关性图绘制散点图
scatter <- plot_scatter(mcor, savepath)


print("[ResponseLog][INFO]: 开始构建分类模型并绘制ROC曲线")

# 构建分类模型并绘制ROC曲线
dd=datadist(train_fined_data)
options(datadist="dd")
cls <- classification_model(train_fined_data, test_fined_data, model_names=c("SVM", "RF", "LR", "NB", "XGB"))
roc_data_list <- cls$roc_data_list

p_roc <- plot_multi_roc(cls$roc_data_list, auc_list= cls$auc_list, model_list=c("SVM", "RF", "LR", "NB", "XGB"), palette=myc, modality=modality)
ggsave(paste0(savepath,"/roc.png"), width=10, height=6, dpi=1080)
# plot(p_roc)


# DeLong test
# 选择想要比较的两个模型
roc_obj_list <- cls$roc_obj_list
model1 <- "SVM"
model2 <- "RF"
roc1 <- roc_obj_list[[model1]]
roc2 <- roc_obj_list[[model2]]
delong_test_result <- tryCatch(
  roc.test(roc1, roc2, method = "delong", conf.level = 0.95),
  error = function(e) {
    print(paste0("[ResponseLog][WARN]: DeLong test 跳过 (", model1, " vs ", model2, "): ", conditionMessage(e)))
    NULL
  }
)
if (!is.null(delong_test_result)) {
  print(paste("DeLong Test for", model1, "vs", model2))
  print(delong_test_result)
}


print("[ResponseLog][INFO]: 记录分类结果")

# 记录分类结果
result_df <- data.frame() 
for (i in 1:length(model_list)){
  model <- model_list[i]
  conf_matrix <- cls$confusion_matrix_list[[model]]
  auc <- cls$auc_list[[model]]
  metrics <- cbind(
    Accuracy = conf_matrix$overall["Accuracy"],
    Sensitivity = conf_matrix$byClass["Sensitivity"],
    Specificity = conf_matrix$byClass["Specificity"],
    Precision = conf_matrix$byClass["Pos Pred Value"],
    Negative_Predictive_Value = conf_matrix$byClass["Neg Pred Value"],
    AccLow = conf_matrix$overall["AccuracyLower"],
    AccHigh = conf_matrix$overall["AccuracyUpper"],
    F1_score = 2 * (conf_matrix$byClass["Pos Pred Value"] * conf_matrix$byClass["Sensitivity"]) /
      (conf_matrix$byClass["Pos Pred Value"] + conf_matrix$byClass["Sensitivity"]),
    AUC = auc
  )
  # Convert confusion matrix to a data frame
  metrics_df <- data.frame(Model = model, as.data.frame(metrics))
  result_df <- rbind(result_df, metrics_df)
}

write_xlsx(result_df, paste0(savepath, "/classification_result.csv"))



print("[ResponseLog][INFO]: 保存二次筛选后的数据")

# 增加特征加权列（tibble 的 fined_data[, i] 是子表而非向量，* 会报 non-numeric）
fined_df <- as.data.frame(fined_data)
nf <- min(num_of_feature, ncol(fined_df) - 1L)
feat_nm <- names(fined_df)[seq_len(nf)]
score_vec <- as.numeric(unlist(selected_feats$score, use.names = FALSE))
if (length(score_vec) < nf) {
  score_vec <- c(score_vec, rep(0, nf - length(score_vec)))
} else if (length(score_vec) > nf) {
  score_vec <- score_vec[seq_len(nf)]
}
sig <- rep(0, nrow(fined_df))
for (j in seq_len(nf)) {
  xj <- suppressWarnings(as.numeric(unlist(fined_df[[feat_nm[j]]], use.names = FALSE)))
  if (length(xj) != nrow(fined_df)) {
    xj <- rep(0, nrow(fined_df))
  }
  xj[!is.finite(xj)] <- 0
  sig <- sig + xj * score_vec[j]
}
fined_df$sig <- sig
fined_data <- fined_df[, c(feat_nm, "sig", "class"), drop = FALSE]

# 保存二次筛选后的数据
write.csv(fined_data, file = paste0(savepath, "/weighted_features.csv"), row.names = FALSE)

print("[ResponseLog][INFO]: 分析完成")
print("[ResponseLog][PROGRESS]: 100")
