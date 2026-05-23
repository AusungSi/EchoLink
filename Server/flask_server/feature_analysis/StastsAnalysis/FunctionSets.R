# 先加载会遮蔽 ggplot2 同名符号的包（如 randomForest::margin、e1071::element），最后再加载 ggplot2 / ggpubr
library(data.table)
library(Matrix)
library(stats)
library(glmnet)
library(Hmisc) # 诺莫图
suppressPackageStartupMessages(library(rms)) # datadist, lrm, nomogram；须在 Hmisc 之后加载
library(e1071)
library(pROC)
library(ROCR)
library(randomForest)
library(xgboost)
library(recipes) # caret 依赖；缺包时会报 there is no package called 'recipes'
library(caret)
library(mRMRe)
library(dplyr, warn.conflicts = FALSE)
library(tidyr, warn.conflicts = FALSE)
library(stringr)
library(ggplot2)
library(corrplot) # 相关性矩阵图
library(ggpubr)
library(cowplot)
library(rstatix)
library(pheatmap)
library(RColorBrewer)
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

  # 常数列/奇异值会导致 NaN、Inf，后续 pheatmap(dist)、颜色断点 seq 会报 'to' must be finite
  nm <- as.matrix(normalized_data)
  if (any(!is.finite(nm))) {
    nm[!is.finite(nm)] <- 0
    normalized_data <- as.data.frame(nm)
  }

  return(normalized_data)
}


# Shapiro 要求 3<=n<=5000 且非常数；否则不做正态性假设
.shapiro_normal_ok <- function(g) {
  g <- g[is.finite(g)]
  lg <- length(g)
  if (lg < 3L || lg > 5000L) return(FALSE)
  if (length(unique(g)) < 2L) return(FALSE)
  pv <- tryCatch(shapiro.test(g)$p.value, error = function(e) NA_real_)
  !is.na(pv) && pv > 0.05
}

# 两组连续变量比较 p 值：小样本用 Wilcoxon，避免 shapiro.test / t.test 报错
# 注意：分层划分后训练集可能出现一类仅 1 例（如 3vs2 按 0.7 划分）；此时仍可用 Wilcoxon 做探索性 p 值，不可再直接 return(1)
.two_sample_pvalue <- function(group0, group1) {
  n0 <- length(group0)
  n1 <- length(group1)
  if (n0 < 1L || n1 < 1L) return(1)
  if (n0 < 2L || n1 < 2L) {
    return(tryCatch(
      suppressWarnings(as.numeric(wilcox.test(group0, group1)$p.value)),
      error = function(e) 1
    ))
  }
  if (n0 < 3L || n1 < 3L) {
    return(tryCatch(suppressWarnings(wilcox.test(group0, group1)$p.value), error = function(e) 1))
  }
  if (.shapiro_normal_ok(group0) && .shapiro_normal_ok(group1)) {
    result_var_test <- tryCatch(var.test(group0, group1), error = function(e) NULL)
  } else {
    result_var_test <- tryCatch(fligner.test(list(group0, group1)), error = function(e) NULL)
  }
  if (is.null(result_var_test)) {
    return(tryCatch(suppressWarnings(wilcox.test(group0, group1)$p.value), error = function(e) 1))
  }
  pv_var <- result_var_test$p.value
  if (is.na(pv_var) || !is.finite(pv_var)) {
    return(tryCatch(suppressWarnings(wilcox.test(group0, group1)$p.value), error = function(e) 1))
  }
  if (pv_var > 0.05) {
    t_test_result <- tryCatch(t.test(group0, group1, var.equal = TRUE), error = function(e) NULL)
  } else {
    t_test_result <- tryCatch(t.test(group0, group1, var.equal = FALSE), error = function(e) NULL)
  }
  if (is.null(t_test_result)) {
    return(tryCatch(suppressWarnings(wilcox.test(group0, group1)$p.value), error = function(e) 1))
  }
  pv <- t_test_result$p.value
  if (is.na(pv) || !is.finite(pv)) {
    return(tryCatch(suppressWarnings(wilcox.test(group0, group1)$p.value), error = function(e) 1))
  }
  pv
}

preselect_stat <- function(y, x, data, method) {
  data <- na.omit(data)
  if (nrow(data) < 2L) return(1)
  feat_col <- names(data)[1L]
  class_col <- names(data)[ncol(data)]
  xv <- suppressWarnings(as.numeric(as.vector(data[[feat_col]])))
  if (anyNA(xv)) return(1)
  yv <- suppressWarnings(as.integer(as.character(data[[class_col]])))

  if (method == "t-test") {
    group0 <- xv[yv == 0L]
    group1 <- xv[yv == 1L]
    return(.two_sample_pvalue(group0, group1))
  }
  if (method == "anova") {
    df <- data.frame(x = xv, y = factor(yv))
    anova_result <- tryCatch(aov(x ~ y, data = df), error = function(e) NULL)
    if (is.null(anova_result)) return(1)
    sm <- summary(anova_result)[[1]]$`Pr(>F)`[1]
    if (length(sm) < 1L || is.na(sm) || !is.finite(sm)) return(1)
    return(sm)
  }
  if (method == "chi") {
    tab <- tryCatch(table(xv, yv), error = function(e) NULL)
    if (is.null(tab) || any(dim(tab) < 2L)) return(1)
    return(tryCatch(chisq.test(tab)$p.value, error = function(e) 1))
  }
  return(1)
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
    p_value <- .two_sample_pvalue(group0, group1)
    if (!is.finite(p_value)) p_value <- 1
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
  # Python 写出 to_csv(index=FALSE) 时无行号列；若仍删第 1 列会丢掉 mean_intensity 等首列特征。
  # 且 class 在 CSV 中往往不是最后一列（后面还有 pathology_number 等），不能用 csv[, ncol(csv)] 当标签。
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
  # 与 utils_process_impl 写入的元数据列一致：不参与 min-max，避免字符串列搞坏 caret preProcess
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

# 二项 glmnet 要求每类训练样本 ≥2；仅 1 例时无法拟合，用列方差排序做探索性特征次序
.fallback_feats_by_variance <- function(x) {
  cn <- colnames(x)
  if (length(cn) < 1L) {
    return(list(feats = character(0), score = numeric(0), cv_lasso_model = NULL))
  }
  v <- apply(x, 2L, function(z) {
    z <- as.numeric(z)
    if (length(z) < 2L) return(0)
    stats::var(z, na.rm = TRUE)
  })
  v[!is.finite(v)] <- 0
  ord <- order(-v)
  list(
    feats = cn[ord],
    score = as.numeric(v[ord]),
    cv_lasso_model = NULL
  )
}

select_by_glm <- function(train_feature, save_path){
  x <- as.matrix(train_feature[, -ncol(train_feature), drop = FALSE])
  y_int <- as.integer(as.character(train_feature$class))
  nr <- nrow(train_feature)
  if (nr < 2L) {
    stop("[ResponseLog][ERROR]: 训练集不足 2 行，无法进行 glmnet")
  }
  taby <- table(y_int)
  if (length(taby) < 2L) {
    stop("[ResponseLog][ERROR]: 训练集仅单一类别，无法做二分类特征选择")
  }
  min_class <- min(taby)
  set.seed(100)
  # cv.glmnet 默认折不是分层的，3 例(2+1)时某折会只有一类 → 报错；需分层 foldid 且 nfolds<=min_class
  nfolds_cv <- max(2L, min(5L, nr %/% 2L))
  nfolds_cv <- min(nfolds_cv, min_class)
  use_cv <- (min_class >= 2L && nfolds_cv >= 2L)

  cv_fit <- NULL
  if (use_cv) {
    foldid <- integer(nr)
    for (cl in sort(unique(y_int))) {
      ix <- which(y_int == cl)
      foldid[ix] <- sample(rep(seq_len(nfolds_cv), length.out = length(ix)))
    }
    cv_fit <- tryCatch({
      suppressWarnings(
        cv.glmnet(x, y_int, family = "binomial", foldid = foldid, type.measure = "auc")
      )
    }, error = function(e) {
      print(paste0("[ResponseLog][WARN]: cv.glmnet 失败: ", conditionMessage(e)))
      NULL
    })
    if (!is.null(cv_fit)) {
      feats_try <- get_coef(cv_fit, cv_fit$lambda.min)$var_names
      feats_try <- feats_try[feats_try != "(Intercept)"]
      if (length(feats_try) < 1L) {
        print("[ResponseLog][WARN]: lambda.min 下无非零系数，改用无交叉验证 glmnet")
        cv_fit <- NULL
      }
    }
  } else {
    print("[ResponseLog][WARN]: 训练集过小（如少数类在训练集中仅 1 例），无法做分层交叉验证")
  }

  if (!is.null(cv_fit)) {
    feats <- get_coef(cv_fit, cv_fit$lambda.min)$var_names
    feats <- feats[feats != "(Intercept)"]
    coefficients <- coef(cv_fit, s = cv_fit$lambda.min)
    coefficients <- coefficients[which(coefficients != 0)]
    print(paste("The number of further selected features:", length(feats)))
    return(list(feats = feats, score = as.numeric(coefficients[-1]), cv_lasso_model = cv_fit))
  }

  # family=binomial 的 glmnet 同样要求每类至少 2 个观测，否则直接报错
  if (min_class < 2L) {
    print(paste0(
      "[ResponseLog][WARN]: 训练集中少数类仅 ", min_class,
      " 例，glmnet 二项模型不可用；已按特征列方差排序代替 LASSO（仅探索，请扩充样本）"
    ))
    fb <- .fallback_feats_by_variance(x)
    print(paste("The number of further selected features:", length(fb$feats)))
    return(list(feats = fb$feats, score = fb$score, cv_lasso_model = NULL))
  }

  gfit <- tryCatch(
    suppressWarnings(glmnet(x, y_int, family = "binomial", standardize = TRUE)),
    error = function(e) {
      print(paste0("[ResponseLog][WARN]: glmnet ", conditionMessage(e)))
      NULL
    }
  )
  if (is.null(gfit)) {
    print("[ResponseLog][WARN]: glmnet 不可用，按列方差退回")
    fb <- .fallback_feats_by_variance(x)
    print(paste("The number of further selected features:", length(fb$feats)))
    return(list(feats = fb$feats, score = fb$score, cv_lasso_model = NULL))
  }
  lam_mid <- exp(median(log(gfit$lambda)))
  co <- as.matrix(coef(gfit, s = lam_mid))
  rn <- rownames(co)
  feats <- rn[abs(co[, 1]) > 0 & rn != "(Intercept)"]
  if (length(feats) < 1L) {
    co <- as.matrix(coef(gfit, s = min(gfit$lambda)))
    rn <- rownames(co)
    feats <- rn[abs(co[, 1]) > 0 & rn != "(Intercept)"]
  }
  if (length(feats) < 1L) {
    feats <- colnames(x)
    sc <- rep(1, length(feats))
    names(sc) <- feats
    print("[ResponseLog][WARN]: 当前数据下 lasso 无非零系数，暂用全部特征列")
    return(list(feats = feats, score = sc, cv_lasso_model = gfit))
  }
  sc <- as.numeric(co[feats, 1])
  names(sc) <- feats
  print(paste("The number of further selected features:", length(feats)))
  return(list(feats = feats, score = sc, cv_lasso_model = gfit))
}

plot_nomogram <- function(train_fined_data){
  Model1 <- suppressWarnings(lrm(class ~ ., data = train_fined_data))
  Nomo <- nomogram(Model1,
                   fun=plogis, #  进行logit变换
                   lp=F, # 是否设置线性预测值，F表示否
                   fun.at = c(0.1,seq(0.3,0.8,by=0.3),0.9), # 概率坐标轴的范围与刻度
                   funlabel="Risk of ICC") # 概率坐标轴的名称
  return(Nomo)
}

.classification_coerce_num <- function(v) {
  v <- unlist(v, use.names = FALSE, recursive = TRUE)
  if (is.numeric(v) && !is.factor(v)) {
    return(suppressWarnings(as.numeric(v)))
  }
  suppressWarnings(as.numeric(as.character(v)))
}

.classification_train_varies <- function(x) {
  xf <- x[is.finite(x)]
  if (length(xf) < 2L) {
    return(FALSE)
  }
  length(unique(xf)) >= 2L
}

classification_model <- function(train_fined_data, test_fined_data, model_names){
  mym <- model_names
  roc_data_list <- list()
  roc_obj_list <- list()
  auc_list <- list()
  confusion_matrix_list <- list()

  train_df <- as.data.frame(train_fined_data)
  test_df <- as.data.frame(test_fined_data)
  pred_cols <- setdiff(names(train_df), "class")

  for (nm in pred_cols) {
    train_df[[nm]] <- .classification_coerce_num(train_df[[nm]])
    test_df[[nm]] <- .classification_coerce_num(test_df[[nm]])
  }

  # 训练集上无至少 2 个不同有限值的列无法参与判别；用 unique 判断，避免 sd/浮点边界误杀
  drop_const <- vapply(pred_cols, function(nm) {
    !.classification_train_varies(train_df[[nm]])
  }, logical(1))
  if (any(drop_const)) {
    dc <- pred_cols[drop_const]
    print(paste0("[ResponseLog][WARN]: 分类模型剔除训练集无变异列: ", paste(dc, collapse = ", ")))
    pred_cols <- pred_cols[!drop_const]
    train_df <- train_df[, c(pred_cols, "class"), drop = FALSE]
    test_df <- test_df[, c(pred_cols, "class"), drop = FALSE]
  }

  y_tr <- suppressWarnings(as.integer(as.character(train_df$class)))
  y_te <- suppressWarnings(as.integer(as.character(test_df$class)))
  if (length(unique(stats::na.omit(y_tr))) < 2L) {
    stop("训练集仅含单一类别，无法拟合二分类模型；请检查类别列或 train/test 划分")
  }

  train_df$class <- factor(y_tr, levels = c(0L, 1L))
  test_df$class <- factor(y_te, levels = c(0L, 1L))

  # 小样本 + 二次筛选后，训练折上可能全部为常数；占位完成流程（非有效机器学习结论）
  if (length(pred_cols) < 1L) {
    print(paste0(
      "[ResponseLog][WARN]: 二次筛选特征在训练集上均无有效变异，已用 P=0.5 占位预测完成 ROC/报表；",
      "常见原因：样本过少、划分随机性、或组学特征在训练折上退化。可增加病例、调整 Para.R 中 train_ratio/seed，或改用 mRmR。"
    ))
    pred0 <- rep(0.5, nrow(test_df))
    for (model_name in mym) {
      predicted_labels <- ifelse(pred0 > 0.5, 1L, 0L)
      confusion_matrix_list[[model_name]] <- confusionMatrix(
        data = factor(predicted_labels, levels = c(0L, 1L)),
        reference = test_df$class,
        positive = "1"
      )
      rocobj <- tryCatch(
        roc(test_class ~ prediction, data = data.frame(prediction = pred0, test_class = test_df$class), quiet = TRUE),
        error = function(e) {
          roc(response = test_df$class, predictor = pred0, quiet = TRUE, direction = "auto")
        }
      )
      roc_obj_list[[model_name]] <- rocobj
      roc_data_list[[model_name]] <- data.frame(
        sensitivity = rocobj$sensitivities,
        specificity = rocobj$specificities
      )
      auc_list[[model_name]] <- auc(rocobj)
    }
    return(list(
      roc_data_list = roc_data_list,
      roc_obj_list = roc_obj_list,
      auc_list = auc_list,
      confusion_matrix_list = confusion_matrix_list
    ))
  }

  for (i in seq_along(mym)) {
    model_name <- mym[i]
    if (model_name == "SVM") {
      model <- svm(class ~ ., data = train_df, kernel = "linear", probability = TRUE)
      pr <- predict(model, test_df, probability = TRUE)
      prediction <- as.numeric(attr(pr, "probabilities")[, 2L])
    } else if (model_name == "RF") {
      # randomForest 无 probability 参数；误传会进 ... 并产生大量警告
      model <- randomForest(class ~ ., data = train_df, ntree = 1000L)
      pr <- predict(model, test_df, type = "prob")
      if (is.matrix(pr)) {
        nl <- colnames(pr)
        j <- if ("1" %in% nl) which(nl == "1") else ncol(pr)
        prediction <- as.numeric(pr[, j])
      } else {
        prediction <- as.numeric(pr)
      }
    } else if (model_name == "LR") {
      model <- suppressWarnings(lrm(class ~ ., data = train_df))
      prediction <- as.numeric(predict(model, test_df, type = "fitted"))
    } else if (model_name == "NB") {
      model <- naiveBayes(class ~ ., data = train_df)
      pr <- predict(model, test_df, type = "raw")
      prediction <- if (is.matrix(pr)) as.numeric(pr[, 2L]) else as.numeric(pr)
    } else if (model_name == "XGB") {
      Xtr <- as.matrix(train_df[, pred_cols, drop = FALSE])
      Xte <- as.matrix(test_df[, pred_cols, drop = FALSE])
      # factor(0,1) → 内部码 1,2 → 0/1 标签
      yx <- as.integer(train_df$class) - 1L
      # xgboost R >= 2.0：xgboost() 对数值 y 误判为回归且弃用 data=/label=/verbose=FALSE；改用 DMatrix + xgb.train
      dtrain <- xgb.DMatrix(data = Xtr, label = yx)
      dtest <- xgb.DMatrix(data = Xte)
      params <- list(
        objective = "binary:logistic",
        eval_metric = "logloss",
        max_depth = 4L,
        eta = 0.3,
        nthread = 1L
      )
      model <- xgb.train(
        params = params,
        data = dtrain,
        nrounds = 10L,
        verbose = 0L
      )
      prediction <- as.numeric(predict(model, dtest))
    } else {
      stop(paste("未知 model_name:", model_name))
    }

    predicted_labels <- ifelse(prediction > 0.5, 1L, 0L)
    confusion_matrix <- confusionMatrix(
      data = factor(predicted_labels, levels = c(0L, 1L)),
      reference = test_df$class,
      positive = "1"
    )
    confusion_matrix_list[[model_name]] <- confusion_matrix
    rocobj <- roc(test_class ~ prediction, data = data.frame(prediction, test_class = test_df$class), quiet = TRUE)
    roc_obj_list[[model_name]] <- rocobj
    roc_data_list[[model_name]] <- data.frame(
      sensitivity = rocobj$sensitivities,
      specificity = rocobj$specificities
    )
    auc_list[[model_name]] <- auc(rocobj)
  }

  list(
    roc_data_list = roc_data_list,
    roc_obj_list = roc_obj_list,
    auc_list = auc_list,
    confusion_matrix_list = confusion_matrix_list
  )
}


plot_multi_roc <- function(roc_data_list, auc_list, model_list, palette, modality){

  num_curves <- length(roc_data_list)
  for (i in 1:num_curves){
    raw_auc <- auc_list[[model_list[[i]]]]
    auc_v <- if (is.character(raw_auc)) {
      as.numeric(str_extract_all(raw_auc, "-?\\d+\\.?\\d*")[[1]])
    } else {
      as.numeric(raw_auc)
    }
    model_list[[i]] <- paste(model_list[[i]], " (AUC = ", round(auc_v, 3), ")", sep = "")
  }
  roc_data <- do.call(rbind, Map(cbind, model = model_list, roc_data_list))

  # annotate/固定线段勿用 geom_segment(aes(...))，否则继承主数据 32 行会触发「aesthetics length 1 but data has N rows」
  p <- ggplot(roc_data, aes(x = 1 - specificity, y = sensitivity, color = model)) +
    ggtitle(paste0("ROC Curves", " ( ", modality, " )")) +
    geom_path(linewidth = 1) +
    annotate("segment", x = 0, y = 0, xend = 1, yend = 1, colour = "grey", linetype = "dotdash", linewidth = 2) +
    annotate("segment", x = -0.03, y = -0.02, xend = 1.05, yend = -0.02, colour = "black", linetype = "solid", linewidth = 1.5) +
    annotate("segment", x = -0.02, y = -0.05, xend = -0.02, yend = 1.05, colour = "black", linetype = "solid", linewidth = 1.5) +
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
      legend.background = element_rect(color = "black", linewidth = 0.5, linetype = "solid")
    )
  return (p)

}

plot_multi_roc_modality <- function(roc_data_list, modality_combinations, palette){
  roc_data <- do.call(rbind, Map(cbind, modality = modality_combinations, roc_data_list))
  p <- ggplot(roc_data, aes(x = 1 - specificity, y = sensitivity, color = modality)) +
    ggtitle("ROC Curves") +
    geom_path(linewidth = 1) +
    annotate("segment", x = 0, y = 0, xend = 1, yend = 1, colour = "grey", linetype = "dotdash", linewidth = 2) +
    annotate("segment", x = -0.03, y = -0.02, xend = 1.05, yend = -0.02, colour = "black", linetype = "solid", linewidth = 1.5) +
    annotate("segment", x = -0.02, y = -0.05, xend = -0.02, yend = 1.05, colour = "black", linetype = "solid", linewidth = 1.5) +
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
      legend.background = element_rect(color = "black", linewidth = 0.5, linetype = "solid")
    )
  return (p)
}

plot_boxplot <- function(data){
  use_beeswarm <- requireNamespace("ggbeeswarm", quietly = TRUE)
  if (!use_beeswarm) {
    print("[ResponseLog][WARN]: 未安装 ggbeeswarm，箱线图散点改用 geom_jitter；可选: install.packages('ggbeeswarm')")
  }

  box_list <- list()
  for (i in 1:(ncol(data)-1)) {
    col <- colnames(data)[i]
    cols <- c(col,"class")
    ttest.data <- data %>% select(all_of(cols))
    ttest.data$class <- factor(ttest.data$class,levels = c(0, 1), labels = c(class_label1, class_label2))
    colnames(ttest.data)[1] <- "Expression"
    p <- ggplot(ttest.data, aes(x = class, y = Expression)) +
      geom_boxplot(aes(color = factor(class)), outlier.alpha = 0, alpha = 0, notch = FALSE)
    if (use_beeswarm) {
      p <- p + ggbeeswarm::geom_quasirandom(aes(color = factor(class), fill = factor(class)),
                                            shape = 21, size = 1.5, dodge.width = 0.75, alpha = 1, show.legend = FALSE)
    } else {
      p <- p + geom_jitter(aes(color = factor(class), fill = factor(class)),
                           shape = 21, size = 1.5, width = 0.15, alpha = 0.85, show.legend = FALSE)
    }
    p <- p +
      geom_signif(comparisons = list(c(class_label1,class_label2)), test = 't.test', textsize = 3, step_increase = 0.1, na.rm = TRUE, group = "class") +
      theme_classic() +
      labs(x = '', y = 'Expression' ) +
      scale_color_brewer(palette = 'Set2') +
      scale_fill_brewer(palette = 'Set2') +
      theme(
        axis.text.x = element_text(size = 12, angle = 0, hjust = 0.5, vjust = 0.5),
        axis.text.y = element_text(size = 10, angle = 0, hjust = 0.5, vjust = 0.5),
        legend.position = "none",
        strip.background = element_blank(),
        strip.text = element_text(size = 10, angle = 0),
        plot.title = element_text(size = 10, hjust = 0.5, vjust = 0.5)) +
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
      geom_smooth(method = "lm", se = FALSE, linetype = "dashed", formula = y ~ x, aes(group = class)) +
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
  tmp <- combined_modalities %>% select(-any_of("class"))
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
