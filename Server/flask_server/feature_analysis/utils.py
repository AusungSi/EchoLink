import os
import time

try:
    import init  # noqa: F401
except Exception:
    init = None

try:
    import rpy2.robjects as robjects
    from rpy2.robjects.packages import importr
    RPY2_AVAILABLE = True
    RPY2_IMPORT_ERROR = None
except Exception as exc:
    robjects = None
    importr = None
    RPY2_AVAILABLE = False
    RPY2_IMPORT_ERROR = exc


def ensure_rpy2_available():
    if not RPY2_AVAILABLE:
        raise RuntimeError(
            "R feature analysis dependencies are unavailable: "
            f"{RPY2_IMPORT_ERROR}"
        )


class RFeatureAnalysisApi:
    _initialized = False

    def __init__(self):
        ensure_rpy2_available()
        if self.__class__._initialized:
            return
        r_base = importr('base')
        r_base.setwd('StastsAnalysis')
        robjects.r.source("FunctionSets.R")
        robjects.r.source("Para.R")
        robjects.r.source("process.R")
        self.__class__._initialized = True

    @staticmethod
    def dataset_divide():
        ensure_rpy2_available()
        return robjects.r.dataset_divide()

    @staticmethod
    def data_file_init():
        ensure_rpy2_available()
        return robjects.r.data_file_init()

    @staticmethod
    def draw_heatmap():
        ensure_rpy2_available()
        return robjects.r.draw_heatmap()

    @staticmethod
    def feature_select():
        ensure_rpy2_available()
        return robjects.r.feature_select()

    @staticmethod
    def draw_nomogram():
        ensure_rpy2_available()
        return robjects.r.draw_nomogram()

    @staticmethod
    def draw_hist():
        ensure_rpy2_available()
        return robjects.r.draw_hist()

    @staticmethod
    def draw_boxlplot():
        ensure_rpy2_available()
        return robjects.r.draw_boxlplot()

    @staticmethod
    def draw_corr():
        ensure_rpy2_available()
        return robjects.r.draw_corr()

    @staticmethod
    def draw_scatter():
        ensure_rpy2_available()
        return robjects.r.draw_scatter()

    @staticmethod
    def draw_roc():
        ensure_rpy2_available()
        return robjects.r.draw_roc()

    @staticmethod
    def record_result():
        ensure_rpy2_available()
        return robjects.r.record_result()

    @staticmethod
    def save_feature_select_result():
        ensure_rpy2_available()
        return robjects.r.save_feature_select_result()


class FeatureUtils:
    def __init__(self):
        ensure_rpy2_available()
        self.api = RFeatureAnalysisApi()

    def analysis(self, mode_list: list, class_label1: str, class_label2: str, input_path: str, output_path: str):
        ensure_rpy2_available()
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

        self.api.dataset_divide()
        self.api.data_file_init()
        self.api.draw_heatmap()
        self.api.feature_select()
        self.api.draw_nomogram()
        self.api.draw_hist()
        self.api.draw_boxlplot()
        self.api.draw_corr()
        self.api.draw_scatter()
        self.api.draw_roc()
        self.api.record_result()
        self.api.save_feature_select_result()
        print("coust:" + str(time.process_time() - b))


if __name__ == '__main__':
    if not RPY2_AVAILABLE:
        raise SystemExit(f"rpy2 unavailable: {RPY2_IMPORT_ERROR}")
    f = FeatureUtils()
    f.analysis(["US"],
               "L1", "L2",
               r'D:\code\Win11\project\annotation-xxr\data\code\StastsAnalysis\data\raw',
               r'D:\code\Win11\project\annotation-xxr\data\code\StastsAnalysis\result\777')
