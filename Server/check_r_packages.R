# 检查R包是否已安装

cat("检查R包安装状态...\n\n")

# 需要的包列表
required_packages <- c(
  "ggpubr", "data.table", "Matrix", "glmnet", "Hmisc",
  "rms", "ggplot2", "corrplot", "cowplot", "rstatix",
  "stats", "e1071", "pROC", "ROCR", "randomForest",
  "caret", "mRMRe", "tidyverse", "pheatmap", "RColorBrewer",
  "xgboost", "stringr", "tidyr", "dplyr", "ggridges"
)

installed_count <- 0
missing_packages <- c()

for (pkg in required_packages) {
  if (require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat(sprintf("✓ %s\n", pkg))
    installed_count <- installed_count + 1
  } else {
    cat(sprintf("✗ %s (未安装)\n", pkg))
    missing_packages <- c(missing_packages, pkg)
  }
}

cat("\n")
cat(paste(rep("=", 50), collapse=""), "\n")
cat(sprintf("安装状态: %d/%d\n", installed_count, length(required_packages)))
cat(paste(rep("=", 50), collapse=""), "\n")

if (length(missing_packages) > 0) {
  cat("\n缺失的包:\n")
  print(missing_packages)
  cat("\n状态: 未完成\n")
} else {
  cat("\n状态: 全部安装完成！\n")
}
