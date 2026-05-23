rm(list=ls())
source("FunctionSets.R")

# 运行超声脚本
# 设定模态
modality <- "US"
source("Para.R")
source("process.R")

rm(list=ls())
modality <- "CEUS"
source("Para.R")
source("process.R")

rm(list=ls())
modality <- "PARA"
source("Para.R")
source("process.R")

# 多模态
rm(list=ls())
modality <- "US+CEUS"
source("Para.R")
source("process.R")

rm(list=ls())
modality <- "US+PARA"
source("Para.R")
source("process.R")

rm(list=ls())
modality <- "CEUS+PARA"
source("Para.R")
source("process.R")

rm(list=ls())
modality <- "US+CEUS+PARA"
source("Para.R")
source("process.R")

# 比较不同模态融合的性能
rm(list=ls())
modality <- "US+CEUS+PARA"
source("Para.R")
source("FunctionSets.R")

modality_combinations <- c("US", "CEUS", "PARA", "US+CEUS", "US+PARA", "CEUS+PARA", "US+CEUS+PARA")
roc_data_list <- list()
i <- 1
combined_modalities <- data.frame()
for (modality in modality_combinations){
  filepath <- paste0(basepath, '/', modality, "/weighted_features.csv")
  data <- read.csv(filepath)
  test_data <- data[test_indices,]
  rocobj <- roc(class~sig, data = test_data %>% select(all_of(c('sig', 'class'))))
  sensitivity <- rocobj$sensitivities
  specificity <- rocobj$specificities
  roc_data <- data.frame(sensitivity, specificity)
  roc_data_list[[modality]] <- roc_data
  auc_v <- as.numeric(str_extract_all(auc(rocobj), "-?\\d+\\.?\\d*")[[1]])
  modality_combinations[[i]] <- paste(modality_combinations[[i]], " (AUC = ", round(auc_v, 3), ")", sep = "")
  modalities <- select(data, 'sig')
  names(modalities) <- modality
  if (i == 1){
    combined_modalities <- modalities
  }else{
    combined_modalities <- cbind(combined_modalities, modalities)
  }
  i <- i + 1
}

combined_modalities <- cbind(combined_modalities, select(data, 'class'))

basepath <- paste0(basepath, "/multi_modality")
if (!file.exists(basepath)) {
  dir.create(basepath, recursive = TRUE)
}else{
  file.remove(list.files(basepath, full.names = TRUE))
}
# 画多模态诺莫图
nomo_data <- combined_modalities %>% select(-all_of(c("US+CEUS", "US+PARA", "CEUS+PARA", "US+CEUS+PARA")))
dd=datadist(nomo_data)
options(datadist="dd")
nomo <- plot_nomogram(nomo_data)
dev.new()
plot(nomo)
pdf(file=paste0(basepath,"/nomogram.pdf"), width=10, height=6)
plot(nomo)
dev.off()


# 画多模态ROC曲线
p <- plot_multi_roc_modality (roc_data_list, modality_combinations, palette=myc)
ggsave(paste0(basepath,"/multi_roc.pdf"), plot=p, width=10, height=6)
ggsave(paste0(basepath,"/multi_roc.tiff"), plot=p, bg='white', width=10, height=6, dpi=360)
plot(p)


# 画多模态箱线图
plot_multi_box(combined_modalities, savepath = basepath)


# 画多模态密度图
plot_multi_density(combined_modalities, savepath = basepath)



