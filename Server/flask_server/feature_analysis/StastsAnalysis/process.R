library(writexl)

source("FunctionSets.R")
source("statistical_pre_select.R")

print("[ResponseLog][INFO]: 初始化输入输出")

# 添加错误处理包装
tryCatch({
  if (length(strsplit(modality, split = "\\+")[[1]]) != 1){
    modalities <- strsplit(modality, split = "\\+")[[1]]
    print(paste("[ResponseLog][INFO]: 处理多模态数据:", paste(modalities, collapse=", ")))
    for (i in 1:length(modalities)){
      path <- paste0(input_path,modalities[i], ".csv")
      print(paste("[ResponseLog][INFO]: 读取文件:", path))

      if (!file.exists(path)){
        stop(paste("[ResponseLog][ERROR]: 文件不存在:", path))
      }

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
  print(paste("[ResponseLog][INFO]: 处理单模态数据:", modality))
  print(paste("[ResponseLog][INFO]: 读取文件:", path))

  if (!file.exists(path)){
    stop(paste("[ResponseLog][ERROR]: 文件不存在:", path))
  }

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

# 绘制特征热力图（须为有限数值矩阵；否则 dist()/颜色映射 seq 会失败）
y_indices <- which(names(data_feature) == "class")
A <- arrange(data_feature, class)
A <- A[-y_indices]
filename <- paste0(savepath, "/heatmap.png")
if (ncol(A) < 1L || nrow(A) < 1L) {
  print("[ResponseLog][WARN]: 无特征列，跳过热力图")
} else {
  A_mat <- data.matrix(A)
  if (any(!is.finite(A_mat))) {
    print("[ResponseLog][WARN]: 热力图数据含 NA/Inf，已用 0 替代以便绘图")
    A_mat[!is.finite(A_mat)] <- 0
  }
  cr_first <- nrow(A_mat) > 1L
  nc <- ncol(A_mat)
  nr <- nrow(A_mat)
  # 画布英寸：为左侧树、上方留白、45° 列名与图例留足边距（过小会裁掉 dendrogram / 标签）
  w_in <- max(11, min(26, 2.8 + nc * 0.48))
  h_in <- max(9, min(32, 2.6 + nr * 0.16 + ifelse(cr_first, 2.8, 0.6)))
  ch <- max(4, min(14, 220 / max(nr, 1L)))
  thr <- ifelse(cr_first, max(72L, min(180L, as.integer(50 + nr * 2))), 0L)
  hm_ok <- tryCatch({
    pheatmap(A_mat, cellwidth = 6, cluster_cols = FALSE, cluster_rows = cr_first,
             show_colnames = TRUE, show_rownames = FALSE, angle_col = "45",
             cellheight = ch, fontsize = 7, fontsize_col = 8,
             treeheight_row = thr, legend = TRUE,
             filename = filename, limitsize = FALSE, width = w_in, height = h_in)
    TRUE
  }, error = function(e) {
    print(paste0("[ResponseLog][WARN]: 热力图失败(行聚类=", cr_first, "): ", conditionMessage(e)))
    FALSE
  })
  if (!isTRUE(hm_ok)) {
    tryCatch({
      pheatmap(A_mat, cellwidth = 6, cluster_cols = FALSE, cluster_rows = FALSE,
               show_colnames = TRUE, show_rownames = FALSE, angle_col = "45",
               cellheight = ch, fontsize = 7, fontsize_col = 8,
               treeheight_row = 0L, legend = TRUE,
               filename = filename, limitsize = FALSE, width = w_in, height = h_in)
    }, error = function(e2) {
      print(paste0("[ResponseLog][WARN]: 跳过热力图: ", conditionMessage(e2)))
    })
  }
}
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
  feat_vec <- unlist(selected_feats$feats, use.names = FALSE)
  sc_vec <- as.numeric(selected_feats$score)
  nf <- length(feat_vec)
  if (nf > num_of_feature) {
    o <- order(-abs(sc_vec))
    feat_vec <- feat_vec[o][seq_len(num_of_feature)]
    sc_vec <- sc_vec[o][seq_len(num_of_feature)]
    selected_feats$feats <- feat_vec
    selected_feats$score <- sc_vec
  } else {
    num_of_feature <- nf
    selected_feats$feats <- feat_vec
    selected_feats$score <- sc_vec
  }
  cv_lasso_model <- selected_feats$cv_lasso_model
  if (!is.null(cv_lasso_model)) {
    png(filename = paste0(savepath, "/cv_lasso_model.png"), width = 8, height = 6, units = "in", res = 200, bg = "white")
    if (inherits(cv_lasso_model, "cv.glmnet")) {
      plot(cv_lasso_model)
    } else {
      plot(cv_lasso_model, xvar = "lambda", label = TRUE)
    }
    dev.off()
  } else {
    print("[ResponseLog][WARN]: 未生成 cv_lasso_model.png（样本过少未拟合 glmnet，已用方差序代替）")
  }

}

cols <- c(unlist(selected_feats$feats), "class")
train_fined_data <- train_feature %>% select(all_of(cols))
test_fined_data <- test_feature %>% select(all_of(cols))
fined_data <- data_feature %>% select(all_of(cols))

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的诺莫图")
print("[ResponseLog][PROGRESS]: 50")

# 绘制二次筛选后特征的诺莫图（rms::nomogram 为 base/grid 图，不能用 ggsave）
if (num_of_feature < 5){
  dd=datadist(fined_data)
  options(datadist="dd")
  nomo <- plot_nomogram(fined_data)
  png(filename = paste0(savepath, "/nomogram.png"), width = 10, height = 6, units = "in", res = 360, bg = "white")
  plot(nomo)
  dev.off()
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的直方图")
print("[ResponseLog][PROGRESS]: 55")

# 绘制二次筛选后特征的直方图
hist <- plot_hist(cols[1:num_of_feature], fined_data)
for (i in 1:num_of_feature){
  ggsave(paste0(savepath,"/hist_", cols[i], ".png"), plot = hist[[i]], width = 10, height = 6, dpi = 360, bg = "white")
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的箱线图")
print("[ResponseLog][PROGRESS]: 60")

# 绘制二次筛选后特征的箱线图
boxplot <- plot_boxplot(fined_data)
for (i in 1:num_of_feature){
  col <- colnames(fined_data)[i]
  ggsave(paste0(savepath,"/boxplot_", cols[i], ".png"), plot = boxplot[[col]], width = 10, height = 6, dpi = 360, bg = "white")
}

print("[ResponseLog][INFO]: 开始绘制二次筛选后特征的相关性图")
print("[ResponseLog][PROGRESS]: 70")

# 绘制二次筛选后特征的相关性图（须为数值矩阵；tibble/因子/字符列会使 cor() 报 'x' must be numeric）
feat_names <- setdiff(names(fined_data), "class")
if (length(feat_names) < 2L) {
  print("[ResponseLog][WARN]: 特征列不足 2，跳过相关性矩阵与散点图")
  mcor <- NULL
} else {
  feat_block <- as.data.frame(fined_data[, feat_names, drop = FALSE])
  feat_mx <- sapply(feat_block, function(z) suppressWarnings(as.numeric(as.character(z))))
  if (!is.matrix(feat_mx)) {
    feat_mx <- matrix(feat_mx, ncol = length(feat_names), dimnames = list(NULL, feat_names))
  } else {
    colnames(feat_mx) <- feat_names
  }
  feat_mx[!is.finite(feat_mx)] <- NA
  mcor <- tryCatch(
    cor(feat_mx, use = "pairwise.complete.obs"),
    error = function(e) {
      print(paste0("[ResponseLog][WARN]: cor() 失败: ", conditionMessage(e)))
      NULL
    }
  )
}
if (!is.null(mcor)) {
  mcor[!is.finite(mcor)] <- 0
  round(mcor, digits = 2)
  tryCatch({
    # 使用 PNG 便于浏览器内预览（tiff 写入 .png 时常见客户端无法显示）
    png(filename = paste0(savepath, "/corr.png"), width = 10, height = 6, units = "in", res = 360, bg = "white")
    par(bg = "white")
    corrplot(mcor,
             method = "circle",
             type = "full",
             order = "original",
             tl.col = "black",
             tl.cex = 0.85,
             diag = FALSE,
             cl.length = 5,
             cl.cex = 1)
    dev.off()
  }, error = function(e) {
    print(paste0("[ResponseLog][WARN]: corrplot/tiff 失败: ", conditionMessage(e)))
    tryCatch(dev.off(), error = function(e2) NULL)
  })
  scatter <- tryCatch(plot_scatter(mcor, savepath), error = function(e) {
    print(paste0("[ResponseLog][WARN]: plot_scatter 失败: ", conditionMessage(e)))
    NULL
  })
}


print("[ResponseLog][INFO]: 开始构建分类模型并绘制ROC曲线")

# 构建分类模型并绘制ROC曲线
dd=datadist(train_fined_data)
options(datadist="dd")
cls <- classification_model(train_fined_data, test_fined_data, model_names=c("SVM", "RF", "LR", "NB", "XGB"))
roc_data_list <- cls$roc_data_list

p_roc <- plot_multi_roc(cls$roc_data_list, auc_list= cls$auc_list, model_list=c("SVM", "RF", "LR", "NB", "XGB"), palette=myc, modality=modality)
ggsave(paste0(savepath,"/roc.png"), plot = p_roc, width = 10, height = 6, dpi = 320, bg = "white")
# plot(p_roc)


# DeLong test
# 选择想要比较的两个模型
roc_obj_list <- cls$roc_obj_list
model1 <- "SVM"
model2 <- "RF"
roc1 <- roc_obj_list[[model1]]
roc2 <- roc_obj_list[[model2]]
# direction="both" 在两条 ROC 自动方向不一致时会报错；去掉后由 pROC 推断，失败则仅打日志不中断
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

}, error = function(e) {
  # 捕获所有错误并输出详细信息
  error_msg <- paste("[ResponseLog][ERROR]: R脚本执行失败:", conditionMessage(e))
  print(error_msg)
  print(paste("[ResponseLog][ERROR]: 错误位置:", deparse(conditionCall(e))))
  print(paste("[ResponseLog][ERROR]: 错误堆栈:", paste(sys.calls(), collapse=" -> ")))
  quit(status = 1)
})
# 不在 tryCatch 里挂 warning 处理器：invokeRestart("muffleWarning") 在部分警告的调用栈下不存在，会导致整段脚本直接 halt
