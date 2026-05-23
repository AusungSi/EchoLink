rm(list=ls())
library(tidyverse)
library(readxl)
library(pinyin)
library(writexl)
library(readxl)
source("FunctionSets.R")

csv <- read.csv("./data/raw/CEUS.csv")
ID <- select(csv, ID)
class <- select(csv, class)
modality <- "US+CEUS+PARA"
source("Para.R")
modality_combinations <- c("US", "CEUS", "PARA", "US+CEUS", "US+PARA", "CEUS+PARA", "US+CEUS+PARA")
cnt <- 1
for (modality in modality_combinations){
  path <- paste0("./result/", as.character(seed), '/', modality, "/weighted_features.csv")
  csv <- read.csv(path)
  csv <- select(csv, -c('class'))
  colnames(csv)[colnames(csv) == 'sig'] <- paste0("sig_", modality)
  if (cnt == 1){
    data <- data.frame(ID, csv)
    cnt <- cnt + 1
  }else if (cnt == length(modality_combinations)){
    exist_col <- colnames(data)
    new_col <- colnames(csv)
    new_col <- new_col[!new_col %in% exist_col]
    csv <- select(csv, all_of(new_col))
    data <- data.frame(data, csv, class)
  }
  else{
    # merge data but remove duplicated columns
    exist_col <- colnames(data)
    new_col <- colnames(csv)
    new_col <- new_col[!new_col %in% exist_col]
    csv <- select(csv, all_of(new_col))
    data <- data.frame(data, csv)
    cnt <- cnt + 1
  }
  
}

write.csv(data, paste0('./result/', as.character(seed), '/feats.csv'), row.names = FALSE)


















