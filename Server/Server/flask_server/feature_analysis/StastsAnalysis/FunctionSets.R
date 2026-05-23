library(ggpubr)
library(data.table)
library(Matrix)
library(glmnet)
library(Hmisc) # 诺莫图
library(Matrix)
library(rms) # 诺莫图
if (!require(ggplot2)) {
  install.packages(ggplot2)
  library(ggplot2)
}
library(corrplot) # 相关性矩阵图
library(ggpubr)
library(cowplot)
library(rstatix)
library(stats)
library(e1071)
library(pROC)
library(ROCR)
library(randomForest)
library(caret)
library(mRMRe)
library(tidyverse)
library(pheatmap)
library(RColorBrewer)
library(xgboost)
library(stringr)
library(tidyr)
library(dplyr)
library(ggridges)
graphics.off()
# 数据处理函数
process_data <- function(data, normalize_method) {
  # 处理缺失值
  # data <- na.omit(data)
  data[is.na(data)] <- runif(sum(is.na(data)))

  if (normalize_method == 'z-score'){
    # 特征归一化，可以使用自带的scale函数
    normalized_data <- scale(data) # z_score标准化,和python那边有一点非常小的差别
  }

  if (normalize_method == 'min-max'){

    preprocess_params <- preProcess(data, method = c("range"), rangeBounds = c(-1, 1))
    normalized_data <- predict(preprocess_params, newdata = data)
  }

  return(normalized_data)
}


preselect_stat <- function(y, x, data, method) {
  # 处理缺失值
  data <- na.omit(data)
  x <- as.numeric(unlist(x))
  if (method == 't-test'){
    group0 <- x[y == 0]
    group1 <- x[y == 1]
    # 判断是否符合正态分布
    if (shapiro.test(group0)$p.value > 0.05 & shapiro.test(group1)$p.value > 0.05){
      result_var_test <- var.test(group0, group1)  # 符合正态分布
    }else{
      result_var_test <- fligner.test(list(group0, group1))   # 不符合正态分布
    }
    if (result_var_test$p.value > 0.05){
      t_test_result <- t.test(group0, group1, var.equal = TRUE)
    }else{
      t_test_result <- t.test(group0, group1, var.equal = FALSE)
    }
    result  <- t_test_result$p.value
  }
  if (method == 'anova'){
    anova_result <- aov(x ~ y, data = data) # area需要是连续型随机变量
    result <- summary(anova_result)[[1]]$`Pr(>F)`[1]
  }
  if (method == 'chi'){
    chisq_result <- chisq.test(table(x, y))$p.value
    result <- chisq_result
  }
  return(result)
}


# 训练集划分n折交叉验证
manual_n_fold_cv <- function(data, n, response_var) {
  n_rows <- nrow(data)
  samples_per_fold <- floor(n_rows / n)
  shuffled_indices <- sample(1:n_rows)
  folds <- list()

  for (i in 1:n) {
    start_row <- (i - 1) * samples_per_fold + 1
    end_row <- i * samples_per_fold
    fold_indices <- shuffled_indices[start_row:end_row]
    folds[[i]] <- fold_indices
  }

  fold_list <- list()

  for (i in 1:n) {
    valid_indices <- folds[[i]]
    train_indices <- unlist(folds[-i])

    train_data_fold <- data[train_indices, ]
    valid_data_fold <- data[valid_indices, ]

    fold_list[[i]] <- list(train_data = train_data_fold, valid_data = valid_data_fold)
  }

  return(fold_list)
}

get_coef <- function(the_fit,the_lamb){
  Coefficients <- coef(the_fit, s=the_lamb)
  Active.Index <- which(Coefficients != 0) # 找出非零系数的索引
  Active.Coefficients <- Coefficients[Active.Index] # 提取非零系数
  re <- data.table('var_names'=rownames(Coefficients)[Active.Index],'coef'=Active.Coefficients)
  re$expcoef <- exp(re$coef)
  return(re)
}

plot_hist <- function(cols, train_fined_data){
  p_list <- list()
  for (i in 1:length(cols)){
    varn = cols[i]
    feats <- as.numeric(unlist(train_fined_data[varn]))
    class <- factor(train_fined_data$class,levels = c(0, 1), labels = c(class_label1, class_label2))
    x <- feats
    y <- as.numeric(unlist(train_fined_data$class))
    group0 <- x[y == 0]
    group1 <- x[y == 1]
    # 判断是否符合正态分布
    if (shapiro.test(group0)$p.value > 0.05 & shapiro.test(group1)$p.value > 0.05){
      result_var_test <- var.test(group0, group1)  # 符合正态分布
    }else{
      result_var_test <- fligner.test(list(group0, group1))   # 不符合正态分布
    }
    if (result_var_test$p.value > 0.05){
      t_test_result <- t.test(group0, group1, var.equal = TRUE)
    }else{
      t_test_result <- t.test(group0, group1, var.equal = FALSE)
    }
    p_value  <- t_test_result$p.value
    data_plot = data.frame(class, feats)
    colnames(data_plot) <-c("class",varn)
    p <- gghistogram(
      data_plot, x = varn, y = "..density..",
      add = "mean", rug = TRUE,bins = 30,
      fill = "class", palette = c("#00AFBB", "#E7B800"),
      add_density = TRUE
    )
    p <- p + annotate("text", x=0.55, y=Inf, label = sprintf("p-value = %.3e", p_value), hjust = 0, vjust = 1, size=5)
    p_list[[i]] <- p
  }
  return(p_list)
}




dataload_normalize <- function(path, normalzie_method = 'min-max', train_indices, test_indices, modality="US"){
  csv <- read.csv(path, check.names = FALSE, stringsAsFactors = FALSE)
  if (ncol(csv) >= 1L) {
    c1 <- names(csv)[1]
    if (c1 %in% c("", "X", "index") || grepl("^Unnamed", c1, ignore.case = TRUE)) {
      csv <- csv[, -1L, drop = FALSE]
    }
  }
  if (!"class" %in% names(csv)) {
    stop(paste0("[ResponseLog][ERROR]: CSV 缺少 class 列。列名: ", paste(names(csv), collapse = ", ")))
  }
  y <- suppressWarnings(as.integer(as.character(csv[["class"]])))
  if (anyNA(y)) {
    y <- suppressWarnings(as.numeric(as.character(csv[["class"]])))
  }
  meta_drop <- c(
    "image_id", "patient_id", "patient_name", "class_name", "category",
    "case", "modality", "pathology_number"
  )
  feat_names <- setdiff(setdiff(names(csv), "class"), meta_drop)
  if (length(feat_names) < 1L) {
    stop("[ResponseLog][ERROR]: 去掉 class 与元数据后无可用数值特征列")
  }
  feats <- csv[, feat_names, drop = FALSE]
  for (j in seq_along(feats)) {
    feats[[j]] <- suppressWarnings(as.numeric(as.character(feats[[j]])))
  }
  new_colnames <- paste(names(feats), paste0("_", modality), sep = "")
  names(feats) <- new_colnames
  normed <- process_data(feats, normalzie_method)
  data <- data.frame(normed, class = y, check.names = FALSE)
  train_data <- data[train_indices, , drop = FALSE]
  test_data <- data[test_indices, , drop = FALSE]
  return(list(train_data = train_data, test_data = test_data, data = data))
}


select_by_mRmR <- function(mrmr_feature, target_indices, number = 3){
  Data <- mRMR.data(data = data.frame(mrmr_feature))
  mrmr=mRMR.ensemble(data = Data, target_indices = target_indices,
                     feature_count = number, solution_count = 1)

  index=mrmr@filters[[as.character(mrmr@target_indices)]]
  score=mrmr@scores[[as.character(mrmr@target_indices)]]
  feats <- colnames(mrmr_feature)[index]

  print(paste("The number of further selected features: ", number))
  return (list(feats=feats, score=score))
}

select_by_glm <- function(train_feature, save_path){
  x <- as.matrix(train_feature[, -ncol(train_feature)])
  y <- train_feature$class
  cv_lasso_model <- cv.glmnet(x, y, family = "binomial", nfolds=5, type.measure='auc', seed=100)
  feats <- get_coef(cv_lasso_model, cv_lasso_model$lambda.min)$var_names
  feats <- feats[which(feats != "(Intercept)")]
  print(paste("The number of further selected features: ", length(feats)))
  coefficients <- coef(cv_lasso_model, s=cv_lasso_model$lambda.min)
  coefficients <- coefficients[which(coefficients != 0)] # 提取非零系数
  return(list(feats=feats, score=coefficients[-1], cv_lasso_model=cv_lasso_model))
}

plot_nomogram <- function(train_fined_data){
  Model1 <- lrm(class~., data=train_fined_data)
  Nomo <- nomogram(Model1,
                   fun=plogis, #  进行logit变换
                   lp=F, # 是否设置线性预测值，F表示否
                   fun.at = c(0.1,seq(0.3,0.8,by=0.3),0.9), # 概率坐标轴的范围与刻度
                   funlabel="Risk of ICC") # 概率坐标轴的名称
  return(Nomo)
}

classification_model <- function(train_fined_data, test_fined_data, model_names){
  mym <- model_names
  roc_data_list <- list()
  roc_obj_list <- list()
  auc_list <- list()
  confusion_matrix_list <- list()
  # 读取数据

  train_fined_data$class <- as.factor(train_fined_data$class)
  test_fined_data$class <- as.factor(test_fined_data$class)

  # write a for loop to iterate through the models
  for (i in 1:length(mym)){
    model_name <- mym[i]
    if (model_name == "SVM"){
      # SVM模型
      model <- svm(class ~ ., data = train_fined_data, kernel="linear", probability = TRUE)
      prediction <- predict(model, test_fined_data, probability = TRUE)
      prediction <- attr(prediction, "probabilities")[,2]
    }
    else if (model_name == "RF"){
      # 随机森林
      model <- randomForest(class ~ ., data = train_fined_data, ntree = 1000, probability = TRUE)
      prediction <- predict(model, test_fined_data, type="prob")[,2]
    }
    else if (model_name == "LR"){
      # 逻辑斯蒂回归
      model <- lrm(class ~ ., data = train_fined_data)
      prediction <- predict(model, test_fined_data, type='fitted')
    }
    else if (model_name == "NB"){
      # 朴素贝叶斯
      model <- naiveBayes(class ~ ., data = train_fined_data)
      prediction <- predict(model, test_fined_data, type = "raw")[,2]
    }
    else if (model_name == "XGB"){
      pred_cols <- setdiff(names(train_fined_data), "class")
      Xtr <- as.matrix(train_fined_data[, pred_cols, drop = FALSE])
      Xte <- as.matrix(test_fined_data[, pred_cols, drop = FALSE])
      yx <- as.integer(as.factor(train_fined_data$class)) - 1L
      dtrain <- xgb.DMatrix(data = Xtr, label = yx)
      dtest <- xgb.DMatrix(data = Xte)
      params <- list(
        objective = "binary:logistic",
        eval_metric = "logloss",
        max_depth = 4L,
        eta = 0.3,
        nthread = 1L
      )
      model <- xgb.train(params = params, data = dtrain, nrounds = 10L, verbose = 0L)
      prediction <- as.numeric(predict(model, dtest))
    }
    else{
      print("Error: model name is not correct!")
    }
    predicted_labels <- ifelse(prediction > 0.5, 1, 0)
    confusion_matrix <- confusionMatrix(data = factor(predicted_labels), reference = test_fined_data$class, positive = "1")
    confusion_matrix_list[[model_name]] <- confusion_matrix
    rocobj <- roc(test_class~prediction, data = data.frame(prediction, test_class=test_fined_data$class))
    roc_obj_list[[model_name]] <- rocobj
    sensitivity <- rocobj$sensitivities
    specificity <- rocobj$specificities
    roc_data <- data.frame(sensitivity, specificity)
    roc_data_list[[model_name]] <- roc_data
    auc_list[[model_name]] <- auc(rocobj)
  }

  return(list(roc_data_list=roc_data_list, roc_obj_list=roc_obj_list, auc_list=auc_list, confusion_matrix_list=confusion_matrix_list))


}


plot_multi_roc <- function(roc_data_list, auc_list, model_list, palette, modality){

  num_curves <- length(roc_data_list)
  for (i in 1:num_curves){
    auc_v <- as.numeric(str_extract_all(auc_list[[model_list[[i]]]], "-?\\d+\\.?\\d*")[[1]])
    model_list[[i]] <- paste(model_list[[i]], " (AUC = ", round(auc_v, 3), ")", sep = "")
  }
  roc_data <- do.call(rbind, Map(cbind, model = model_list, roc_data_list))

  p <- ggplot(roc_data, aes(x = 1 - specificity, y = sensitivity, color = model)) +
    ggtitle(paste0("ROC Curves", " ( ", modality, " )")) +
    geom_path(size = 1) +
    geom_segment(aes(x = 0, y = 0, xend = 1, yend = 1), colour = 'grey', linetype = 'dotdash', size = 2) +
    geom_segment(aes(x = -0.03, y = -0.02, xend = 1.05, yend = -0.02), colour = 'black', linetype = 'solid', size = 1.5) +
    geom_segment(aes(x = -0.02, y = -0.05, xend = -0.02, yend = 1.05), colour = 'black', linetype = 'solid', size = 1.5) +
    theme_bw() +
    labs(color = "Model") +
    scale_x_continuous(name = "1-Specificity", expand = c(0, 0)) +
    scale_y_continuous(name = "Sensitivity", expand = c(0, 0)) +
    scale_color_manual(values = palette[1:length(model_list)], breaks = model_list) +
    theme(
      plot.title = element_text(hjust = 0.5, size = 20),
      axis.text = element_text(size = 18),
      axis.title.x = element_text(size = 20),
      axis.title.y = element_text(size = 20),
      panel.border = element_blank(),
      panel.grid.major = element_blank(),
      panel.grid.minor = element_blank(),
      axis.ticks.length = unit(0.2, "cm"),
      legend.text = element_text(size = 18),
      legend.position = c(0.85, 0.25),
      legend.background = element_rect(color = "black", size = 0.5, linetype = "solid")
    )
  return (p)

}

plot_multi_roc_modality <- function(roc_data_list, modality_combinations, palette){
  roc_data <- do.call(rbind, Map(cbind, modality = modality_combinations, roc_data_list))
  p <- ggplot(roc_data, aes(x = 1 - specificity, y = sensitivity, color = modality)) +
    ggtitle("ROC Curves") +
    geom_path(size = 1) +
    geom_segment(aes(x = 0, y = 0, xend = 1, yend = 1), colour = 'grey', linetype = 'dotdash', size = 2) +
    geom_segment(aes(x = -0.03, y = -0.02, xend = 1.05, yend = -0.02), colour = 'black', linetype = 'solid', size = 1.5) +
    geom_segment(aes(x = -0.02, y = -0.05, xend = -0.02, yend = 1.05), colour = 'black', linetype = 'solid', size = 1.5) +
    theme_bw() +
    labs(color = "Model") +
    scale_x_continuous(name = "1-Specificity", expand = c(0, 0)) +
    scale_y_continuous(name = "Sensitivity", expand = c(0, 0)) +
    scale_color_manual(values = palette[1:length(modality_combinations)], breaks = modality_combinations) +
    theme(
      plot.title = element_text(hjust = 0.5, size = 20),
      axis.text = element_text(size = 18),
      axis.title.x = element_text(size = 20),
      axis.title.y = element_text(size = 20),
      panel.border = element_blank(),
      panel.grid.major = element_blank(),
      panel.grid.minor = element_blank(),
      axis.ticks.length = unit(0.2, "cm"),
      legend.text = element_text(size = 8),
      legend.position = c(0.85, 0.35),
      legend.background = element_rect(color = "black", size = 0.5, linetype = "solid")
    )
  return (p)
}

plot_boxplot <- function(data){

  box_list <- list()
  for (i in 1:(ncol(data)-1)) {
    col <- colnames(data)[i]
    cols <- c(col,"class")
    ttest.data <- data %>% select(cols)
    ttest.data$class <- factor(ttest.data$class,levels = c(0, 1), labels = c(class_label1, class_label2))
    colnames(ttest.data)[1] <- "Expression"
  p <- ggplot(ttest.data, aes(x = class, y = Expression)) +
    geom_boxplot(aes(color = factor(class)), outlier.alpha = 0, alpha = 0,notch = F) +
    ggbeeswarm::geom_quasirandom(aes(color = factor(class), fill = factor(class)),
                                 shape = 21, size=1.5, dodge.width = .75, alpha=1, show.legend = F) +
    geom_signif(comparisons = list(c(class_label1,class_label2)), test = 't.test', textsize = 3, step_increase = 0.1,na.rm = T, group="class") +
    theme_classic() +
    labs(x = '', y = 'Expression' ) +
    scale_color_brewer(palette = 'Set2') +
    scale_fill_brewer(palette = 'Set2') +
    theme(
      # 坐标轴
      axis.text.x = element_text(size = 12, angle = 0, hjust = 0.5, vjust = 0.5),
      axis.text.y = element_text(size = 10, angle = 0, hjust = 0.5, vjust = 0.5),
      # 图例
      # legend.title = element_blank(),
      legend.position = "none",
      # 分组
      strip.background = element_blank(),
      strip.text = element_text(size = 10, angle = 0),
      plot.title = element_text(size = 10, hjust = 0.5, vjust = 0.5))+
    ggtitle(col)

  box_list[[col]] <- p
  }
  return (box_list)
}


plot_scatter <- function(cor_matrix, savepath){
  scatter_plot <- list()
  highly_correlated <- which(upper.tri(cor_matrix, diag = FALSE) & abs(cor_matrix) > 0.45, arr.ind = TRUE)
  top_3_pairs <- head(highly_correlated, 3)
  for (i in 1:3) {
    x <- fined_data[, top_3_pairs[i, 1]]
    xn <- colnames(fined_data)[top_3_pairs[i, 1]]
    y <- fined_data[, top_3_pairs[i, 2]]
    yn <- colnames(fined_data)[top_3_pairs[i, 2]]
    class <- factor(fined_data$class,levels = c(0, 1), labels = c(class_label1, class_label2))
    d_data <- data.frame(x, y, class)
    p <- ggplot(d_data, aes(x = x, y = y, colour = class)) +
      geom_point(size = 3, alpha = 0.7) + # 绘制散点
      scale_colour_brewer(palette = "Set1") +
      geom_smooth(method = "lm", se = FALSE, linetype = "dashed", aes(group=class))+  # 添加拟合直线
      labs(x = xn, y = yn) +  # 添加标题和轴标签
      theme_minimal() +
      theme(
        legend.position = 'top',  # 将图例移到顶部
        legend.title = element_text(size = 12, face = "bold"),  # 调整图例标题字体大小和样式
        axis.text = element_text(size = 10),  # 调整坐标轴标签字体大小
        axis.title = element_text(size = 12)  # 调整坐标轴标题字体大小和样式
      )
    ggsave(paste0(savepath,"/scatter_",as.character(i),".png"), plot=p, bg='white', width=10, height=6, dpi = 360)
  }
  dev.off()

}

plot_multi_box <- function(combined_modalities, savepath){
  df <- combined_modalities %>%
    pivot_longer(cols = c('US', 'CEUS', 'PARA'), names_to = "Modality", values_to = "Sig") %>%
    select(Sig, Modality, class)

  df$class <- factor(df$class,levels = c(0, 1), labels = c(class_label1, class_label2))

  df$Modality <- as.factor(df$Modality)
  df$class <- as.factor(df$class)
  bxp <- ggboxplot(
    df, x = "Modality", y = "Sig",
    color = "class", palette = c("#00AFBB", "#E7B800")
  )

  stat.test <- df %>%
    group_by(Modality) %>%
    t_test(Sig ~ class) %>%
    adjust_pvalue(method = "bonferroni") %>%
    add_significance("p.adj")

  # Additional statistical test
  stat.test2 <- df %>%
    t_test(Sig ~ Modality, p.adjust.method = "bonferroni")

  stat.test <- stat.test %>%
    add_xy_position(x = "Modality", dodge = 0.8)
  bxp.complex <- bxp + stat_pvalue_manual(
    stat.test,  label = "p", tip.length = 0
  )
  # 2. Add stat.test2
  # Add more space between brackets using `step.increase`
  stat.test2 <- stat.test2 %>% add_xy_position(x = "Modality")
  bxp.complex <- bxp.complex +
    stat_pvalue_manual(
      stat.test2,  label = "p", tip.length = 0.02,
      step.increase = 0.05
    ) +
    scale_y_continuous(expand = expansion(mult = c(0.05, 0.1)))
  ggsave(paste0(savepath,"/multi_boxplot.png"), plot=bxp.complex, bg='white', width=10, height=6, dpi=360)
  dev.off()

  p <- ggboxplot(
    df, x = "class", y = "Sig",
    color = "class", palette = "jco",
    facet.by = "Modality",
    short.panel.labs = FALSE
  ) +
    stat_compare_means(
      method = "t.test", label = "p.format",
      comparisons=list(c(class_label1,class_label2))
    )

  p <- p + scale_y_continuous(expand = expansion(mult = c(0, 0.1))) + ylim (c(0, 13))
  ggsave(paste0(basepath,"/multi_boxplot2.png"), plot=p, bg='white', width=10, height=6, dpi=360)
}

plot_multi_density <- function(combined_modalities, savepath){
  tmp <- combined_modalities %>% select(-c("class"))
  df <- combined_modalities %>%
    pivot_longer(cols = c('US', 'CEUS', 'PARA', 'US+CEUS', 'US+PARA', 'CEUS+PARA', 'US+CEUS+PARA'), names_to = "Modality", values_to = "Sig") %>%
    select(Sig, Modality)
  theme_set(theme_minimal())
  p <- ggplot(df, aes(x = Sig, y = Modality)) +
    geom_density_ridges(aes(fill = Modality)) +
    stat_density_ridges(quantile_lines = TRUE, quantiles = c(0.025, 0.975), alpha = 0.7) +
    scale_fill_manual(values = grey.colors(7)) +
    theme(legend.position = "none",
          axis.text.x = element_text(size = 15),
          axis.text.y = element_text(size = 12, colour = "black")
    )

  ggsave(paste0(savepath,"/multi_density.png"), plot=p, bg='white', width=10, height=6, dpi=360)
}
