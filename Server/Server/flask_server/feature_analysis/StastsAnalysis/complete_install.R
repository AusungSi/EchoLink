# ========================================
# R包完整安装脚本
# 解决依赖链问题，一次性安装所有需要的包
# ========================================

cat("开始完整安装所有R包依赖...\n\n")

# 设置CRAN镜像（选择最快的镜像）
options(repos = c(CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"))
# 备选镜像：
# options(repos = c(CRAN = "https://cran.rstudio.com/"))
# options(repos = c(CRAN = "https://mirrors.ustc.edu.cn/CRAN/"))

cat("使用镜像源:", getOption("repos"), "\n\n")

# ========================================
# 第一步：安装基础依赖包
# ========================================
cat("第一步：安装基础依赖包\n")
cat("=" * 60, "\n")

base_packages <- c(
  "rlang",
  "cli",
  "glue",
  "vctrs",
  "tibble",
  "pillar",
  "lifecycle",
  "generics",
  "tidyselect",
  "magrittr",
  "R6",
  "Rcpp"
)

for (pkg in base_packages) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 第二步：安装future系列包
# ========================================
cat("\n第二步：安装future系列包\n")
cat("=" * 60, "\n")

future_packages <- c(
  "globals",
  "listenv",
  "parallelly",
  "future",
  "future.apply"
)

for (pkg in future_packages) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 第三步：安装dplyr及其依赖
# ========================================
cat("\n第三步：安装dplyr及其依赖\n")
cat("=" * 60, "\n")

dplyr_packages <- c(
  "dplyr",
  "tidyr",
  "purrr",
  "stringr",
  "forcats"
)

for (pkg in dplyr_packages) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 第四步：安装recipes及其依赖
# ========================================
cat("\n第四步：安装recipes及其依赖\n")
cat("=" * 60, "\n")

recipes_deps <- c(
  "ipred",
  "timeDate",
  "gower",
  "hardhat",
  "recipes"
)

for (pkg in recipes_deps) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 第五步：安装caret及其依赖
# ========================================
cat("\n第五步：安装caret及其依赖\n")
cat("=" * 60, "\n")

caret_deps <- c(
  "ModelMetrics",
  "foreach",
  "recipes",
  "caret"
)

for (pkg in caret_deps) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 第六步：安装其他必需包
# ========================================
cat("\n第六步：安装其他必需包\n")
cat("=" * 60, "\n")

other_packages <- c(
  "glmnet",
  "pROC",
  "ggplot2",
  "randomForest",
  "e1071",
  "MASS",
  "survival",
  "gbm",
  "lattice",
  "Matrix"
)

for (pkg in other_packages) {
  if (!require(pkg, character.only = TRUE, quietly = TRUE)) {
    cat("安装:", pkg, "...\n")
    install.packages(pkg, dependencies = TRUE)
  } else {
    cat("已安装:", pkg, "\n")
  }
}

# ========================================
# 验证所有关键包
# ========================================
cat("\n\n")
cat("=" * 60, "\n")
cat("验证安装结果\n")
cat("=" * 60, "\n\n")

critical_packages <- c(
  "future.apply",
  "recipes",
  "caret",
  "glmnet",
  "pROC",
  "ggplot2"
)

all_success <- TRUE
for (pkg in critical_packages) {
  result <- tryCatch({
    library(pkg, character.only = TRUE, quietly = TRUE)
    version <- as.character(packageVersion(pkg))
    cat(sprintf("✓ %-20s 版本: %s\n", pkg, version))
    TRUE
  }, error = function(e) {
    cat(sprintf("✗ %-20s 失败: %s\n", pkg, conditionMessage(e)))
    FALSE
  })

  if (!result) all_success <- FALSE
}

cat("\n")
if (all_success) {
  cat("======================================\n")
  cat("✓✓✓ 所有包安装成功！✓✓✓\n")
  cat("======================================\n")
} else {
  cat("======================================\n")
  cat("✗✗✗ 部分包安装失败 ✗✗✗\n")
  cat("======================================\n")
  cat("\n请检查上面的错误信息，可能需要：\n")
  cat("1. 更新R到最新版本\n")
  cat("2. 以管理员权限运行R\n")
  cat("3. 检查网络连接\n")
  cat("4. 手动安装失败的包\n")
}

# 输出环境信息
cat("\nR环境信息:\n")
cat("R版本:", R.version.string, "\n")
cat("库路径:", .libPaths()[1], "\n")
cat("已安装包数量:", nrow(installed.packages()), "\n")