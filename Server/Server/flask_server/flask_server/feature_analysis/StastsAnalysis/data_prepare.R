rm(list=ls())
library(tidyverse)
library(readxl)
library(pinyin)
library(writexl)
library(readxl)
source("FunctionSets.R")


# 读取数据
HCC_CEUS <- read_excel("./data/raw/result/HCC_CEUS.xlsx")
ICC_CEUS <- read_excel("./data/raw/result/ICC_CEUS.xlsx")

# concatenate two table and add class column
HCC_CEUS <- mutate(HCC_CEUS, class = 0)
ICC_CEUS <- mutate(ICC_CEUS, class = 1)
CEUS <- rbind(HCC_CEUS, ICC_CEUS)

HCC_US <- read_excel("./data/raw/result/HCC_US.xlsx")
ICC_US <- read_excel("./data/raw/result/ICC_US.xlsx")
HCC_US <- mutate(HCC_US, class = 0)
ICC_US <- mutate(ICC_US, class = 1)
US <- rbind(HCC_US, ICC_US)

HCC_PARA <- read_excel("./data/raw/result/HCC_PARA.xlsx")
ICC_PARA <- read_excel("./data/raw/result/ICC_PARA.xlsx")
HCC_PARA <- mutate(HCC_PARA, class = 0)
ICC_PARA <- mutate(ICC_PARA, class = 1)
PARA <- rbind(HCC_PARA, ICC_PARA)

# save data as csv file
write.csv(CEUS, "./data/raw/CEUS.csv", row.names = FALSE)
write.csv(US, "./data/raw/US.csv", row.names = FALSE)
write.csv(PARA, "./data/raw/PARA.csv", row.names = FALSE)



  
  
  














