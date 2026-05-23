import os
import time

import init
import rpy2.robjects as robjects

from rpy2.robjects.packages import importr


class RFeatureAnalysisApi:
    def __init__(self):
        r_base = importr('base')
        r_base.setwd('StastsAnalysis')
        robjects.r.source("FunctionSets.R")

        robjects.r.source("Para.R")
        robjects.r.source("process.R")

    @staticmethod
    def dataset_divide():
        return robjects.r.dataset_divide()

    @staticmethod
    def data_file_init():
        return robjects.r.data_file_init()

    @staticmethod
    def draw_heatmap():
        return robjects.r.draw_heatmap()

    @staticmethod
    def feature_select():
        return robjects.r.feature_select()

    @staticmethod
    def draw_nomogram():
        return robjects.r.draw_nomogram()

    @staticmethod
    def draw_hist():
        return robjects.r.draw_hist()

    @staticmethod
    def draw_boxlplot():
        return robjects.r.draw_boxlplot()

    @staticmethod
    def draw_corr():
        return robjects.r.draw_corr()

    @staticmethod
    def draw_scatter():
        return robjects.r.draw_scatter()

    @staticmethod
    def draw_roc():
        return robjects.r.draw_roc()

    @staticmethod
    def record_result():
        return robjects.r.record_result()

    @staticmethod
    def save_feature_select_result():
        return robjects.r.save_feature_select_result()


RFeatureAnalysisApi()


class FeatureUtils:
    def __init__(self):
        pass

    def analysis(self, mode_list: list, class_label1: str, class_label2: str, input_path: str, output_path: str):
        input_path = input_path.replace('\\', '/')
        output_path = output_path.replace('\\', '/')
        if not input_path.endswith('/'):
            input_path += '/'
        if not output_path.endswith('/'):
            output_path += '/'
        b = time.process_time()
        robjects.r('modality <<- "{}"'.format("+".join(mode_list)))
        robjects.r('class_label1 <<- "{}"'.format(class_label1))
        robjects.r('class_label2 <<- "{}"'.format(class_label2))
        robjects.r('input_path <<- "{}"'.format(input_path))
        robjects.r('output_path <<- "{}"'.format(output_path))
        robjects.r('cols <- 1')
        robjects.r('data <- 1')

        # robjects.r.source("Para.R")
        # robjects.r.source("process.R") # coust:10.171875
        RFeatureAnalysisApi.dataset_divide()
        RFeatureAnalysisApi.data_file_init()
        RFeatureAnalysisApi.draw_heatmap()
        RFeatureAnalysisApi.feature_select()
        RFeatureAnalysisApi.draw_nomogram()
        RFeatureAnalysisApi.draw_hist()
        RFeatureAnalysisApi.draw_boxlplot()
        RFeatureAnalysisApi.draw_corr()
        RFeatureAnalysisApi.draw_scatter()
        RFeatureAnalysisApi.draw_roc()
        RFeatureAnalysisApi.record_result()
        RFeatureAnalysisApi.save_feature_select_result()
        print("coust:" + str(time.process_time() - b))

        pass




if __name__ == '__main__':
    f = FeatureUtils()
    f.analysis(["US"],
               "L1", "L2",
               r'D:\code\Win11\project\annotation-xxr\data\code\StastsAnalysis\data\raw',
               r'D:\code\Win11\project\annotation-xxr\data\code\StastsAnalysis\result\777')
