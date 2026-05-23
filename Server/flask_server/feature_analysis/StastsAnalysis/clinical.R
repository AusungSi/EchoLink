





rm(list=ls())
library(tidyverse)
library(readxl)
library(pinyin)
library(writexl)
library(readxl)
source("FunctionSets.R")


modality <- "CEUS"
source("Para.R")
# 读取数据
HCC <- read_excel("./data/clinical/HCC2.xlsx")
HCC <- HCC[complete.cases(HCC$姓名), ]
ICC <- read_excel("./data/clinical/ICC2.xlsx")
ICC <- ICC[complete.cases(ICC$姓名), ]
df <- bind_rows(HCC, ICC)
colnames(df)[colnames(df) == '序号'] <- 'ID'
feats <- read.csv(paste0("./result/", as.character(seed), "/feats.csv"), header = TRUE)
class <- select(feats, class)
feats <- select(feats, -c('class'))
df <- data.frame(feats, df)
df$class <- class$class



savepath <- "./result/stats"
if (!file.exists(savepath)) {
  dir.create(savepath, recursive = TRUE)
}else{
  file.remove(list.files(savepath, full.names = TRUE))
}
# 计算每列的缺失值数量
missing_counts <- df %>%
  summarise_all(~ sum(is.na(.)))

# 将结果按缺失值数量排序
sorted_missing_counts <- missing_counts %>%
  gather(key = "column", value = "missing_count") %>%
  arrange(desc(missing_count))

varn_list <- c("性别", "乙肝史","形状","边界","回声","内部回声","声晕",'血流',"动脉期增强程度","门脉相","延迟相")
for (varn in varn_list){
  df_no_na <- na.omit(df[c("class", varn)])
  frequency_table <- table(df_no_na$class, factor(df_no_na[[varn]]), useNA = "ifany")
  relative_frequency_table <- prop.table(frequency_table, margin = 1)
  p <- barplot(relative_frequency_table, beside = TRUE, col = c("skyblue", "lightcoral"), 
               main = paste0(varn, "统计"), 
               xlab = "", ylab = "比例",
               legend.text = rownames(relative_frequency_table), args.legend = list(x = "topright", bty = "n"))
  dev.print(tiff, file = paste0(savepath, '/直方统计_', varn, '.tiff'), width = 10, height = 6, units = "in", res = 360)
}


varn_list <- c("始增时间")
for (varn in varn_list){
  df_no_na <- na.omit(df[c("class", varn)])
  frequency_table <- table(df_no_na$class, factor(df_no_na[[varn]]), useNA = "ifany")
  relative_frequency_table <- prop.table(frequency_table, margin = 1)
  p <- barplot(relative_frequency_table, beside = TRUE, col = c("skyblue", "lightcoral"), 
               main = paste0(varn, "统计"), 
               xlab = "", ylab = "比例",
               legend.text = rownames(relative_frequency_table), args.legend = list(x = "topright", bty = "n"))
  dev.print(tiff, file = paste0(savepath, '/直方统计_', varn, '.tiff'), width = 10, height = 6, units = "in", res = 360)
}

data <- df %>% select(all_of(c("始增时间","等回声时间","达峰时间","低回声时间",'class')))
for (i in 1:(ncol(data)-1)) {
  col <- colnames(data)[i]
  cols <- c(col,"class")
  ttest.data <- data %>% select(cols)
  ttest.data <- na.omit(ttest.data)
  ttest.data <- as.data.frame(ttest.data)
  ttest.data[col] <- as.numeric(unlist(ttest.data[col]))
  colnames(ttest.data)[1] <- 'Expression'
  p <- ggplot(ttest.data, aes(x = class, y = Expression)) +
    geom_boxplot(aes(color = factor(class)), outlier.alpha = 0, alpha = 0,notch = F) +
    ggbeeswarm::geom_quasirandom(aes(color = factor(class), fill = factor(class)),
                                 shape = 21, size=1.5, dodge.width = .75, alpha=1, show.legend = F) +
    geom_signif(comparisons = list(c("HCC","ICC")), test = 't.test', textsize = 3, step_increase = 0.1,na.rm = T, group="class") +
    theme_classic() +
    labs(x = '', y = 'T (sec)' ) +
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
  ggsave(paste0(savepath,"/boxplot_",cols,".tiff"), plot=p, width=10, height=6,dpi = 360)
}

# # 提取中文姓名列
# chinese_names <- clinical_table$姓名
# # 对列表中的每个元素进行相同操作
# pinyin_names <- lapply(chinese_names, function(name) {
#   pinyin_name <- py(char = name, sep = " ", dic = pydic(method = "toneless"))
#   pinyin_name <- paste(toupper(gsub("[^a-zA-Z ]", "", unlist(strsplit(pinyin_name, " ")))), collapse = " ")
#   return(pinyin_name)
# })
# clinical_table <- clinical_table[,-ncol(clinical_table)]
# # 将拼音列添加到数据框
# clinical_table$拼音 <- as.character(pinyin_names)
# # 保存为xlsx文件
# write_xlsx(clinical_table, "./data/clinical/HCC2.xlsx")

# clinical_table <- read_xlsx("./data/clinical/HCC2.xlsx")
# df <- as.data.frame(clinical_table)
# 读取患者姓名
patients_hcc <- read_excel("data/clinical/患者姓名.xlsx", sheet = "HCC")
print(paste("The total number of HCC patients: ", nrow(patients_hcc)))
numbers <- str_extract(patients_hcc$姓名, "\\d+")
sorted_numbers <- sort(as.numeric(numbers))


