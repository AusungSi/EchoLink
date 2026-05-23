# R包安装脚本
# 用于医学影像特征分析系统

cat(paste(rep("=", 70), collapse=""), "\n")
cat("开始安装R包依赖\n")
cat(paste(rep("=", 70), collapse=""), "\n\n")

# 设置CRAN镜像（使用清华镜像，速度较快）
options(repos = c(CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"))

# 需要安装的包列表
required_packages <- c(
  "ggpubr",
  "data.table",
  "Matrix",
  "glmnet",
  "Hmisc",
  "rms",
  "ggplot2",
  "corrplot",
  "cowplot",
  "rstatix",
  "stats",
  "e1071",
  "future",
  "future.apply",
  "recipes",
  "pROC",
  "ROCR",
  "randomForest",
  "caret",
  "mRMRe",
  "tidyverse",
  "pheatmap",
  "RColorBrewer",
  "xgboost",
  "stringr",
  "tidyr",
  "dplyr",
  "ggridges",
  "ggbeeswarm",
  "writexl",   # process.R 等导出 xlsx
  "readxl",    # clinical.R / data_*.R
  "pinyin"     # clinical.R / data_*.R
)

cat("需要安装的包:\n")
print(required_packages)
cat("\n")

# 安装函数
install_if_missing <- function(package_name) {
  if (!require(package_name, character.only = TRUE, quietly = TRUE)) {
    cat(sprintf("正在安装: %s\n", package_name))
    tryCatch({
      install.packages(package_name, dependencies = TRUE)
      cat(sprintf("✓ %s 安装成功\n", package_name))
      return(TRUE)
    }, error = function(e) {
      cat(sprintf("✗ %s 安装失败: %s\n", package_name, e$message))
      return(FALSE)
    })
  } else {
    cat(sprintf("✓ %s 已安装\n", package_name))
    return(TRUE)
  }
}

# 安装所有包
success_count <- 0
failed_packages <- c()

for (pkg in required_packages) {
  if (install_if_missing(pkg)) {
    success_count <- success_count + 1
  } else {
    failed_packages <- c(failed_packages, pkg)
  }
  cat("\n")
}

# 总结
cat(paste(rep("=", 70), collapse=""), "\n")
cat("安装完成\n")
cat(paste(rep("=", 70), collapse=""), "\n")
cat(sprintf("成功: %d/%d\n", success_count, length(required_packages)))

if (length(failed_packages) > 0) {
  cat("\n失败的包:\n")
  print(failed_packages)
  cat("\n你可以尝试手动安装这些包:\n")
  for (pkg in failed_packages) {
    cat(sprintf("  install.packages('%s')\n", pkg))
  }
} else {
  cat("\n所有包都已成功安装！\n")
}

cat("\n")
