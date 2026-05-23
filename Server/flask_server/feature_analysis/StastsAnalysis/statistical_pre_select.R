# 依赖由 process.R 先 source 的 FunctionSets.R 统一加载，避免重复 source 与包遮蔽顺序错乱

select_by_statis<-function(data, stats_method){
  feats <- list()
  p_vals <- list()
  count <- 0
  method <- stats_method   # "t-test" "anova"
  
  for (i in 1:(ncol(data)-1)) 
  {
    col <- colnames(data)[i]
    cols <- c(col,"class")

    data_sub <- data %>% select(all_of(cols))
    x <- data_sub[col]
    y <- data_sub$class
    p <- try({
      preselect_stat(y, x, data_sub, method)
    }, silent = TRUE)

    if (inherits(p, "try-error")) {
      print(paste("[ERROR]：feature ",col," ", p))
      p <- 1
    } else if (inherits(p, "try-warning")) {
      print(paste("[WARN]：feature ",col," ", p))
      p <- 1
    }
    if (is.na(p) || !is.finite(p)) p <- 1
    if (p<0.05){
      count <- count + 1
      feats <- append(feats, col)
      p_vals <- append(p_vals, p)
    }
  }
  if (count==0){
    feat_names <- setdiff(colnames(data), "class")
    print(paste0(
      "[ResponseLog][WARN]: 统计检验无 p<0.05 的特征（样本很少时常发生）；保留全部 ",
      length(feat_names), " 个特征继续下游分析"
    ))
    feats <- as.list(feat_names)
    p_vals <- as.list(rep(1, length(feat_names)))
    return(list(feats = feats, p_vals = p_vals))
  }
  print(paste("The number of initially selected features: ", count))
  return (list(feats=feats, p_vals=p_vals))
}




















