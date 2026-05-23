library(RColorBrewer)
library(colorspace)
library(ggplot2)
library(lattice)
library(caret)
library(tidyverse)
source("FunctionSets.R")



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
    if (p<0.05){
      count <- count + 1
      feats <- append(feats, col)
      p_vals <- append(p_vals, p)
    }
  }
  if (count==0){
    print("[ResponseLog][ERROR]: 没有可用的特征")
    stop("[ResponseLog][ERROR]: 没有可用的特征")
  }
  print(paste("The number of initially selected features: ", count))
  return (list(feats=feats, p_vals=p_vals))
}




















