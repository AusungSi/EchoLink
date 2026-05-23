# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: python-server
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/19
# @Time        : 下午3:31
# @Description :
import os
import sys

import subprocess
import qt as PyQt5
from PyQt5.QtCore import QObject, QProcess, Qt
from PyQt5 import QtWidgets
from PyQt5.QtGui import QPixmap

from ui.HomePage import MainWindow
from ui.WebHomePage import WebHomePage


class Application(QtWidgets.QApplication):
    '''
        应用启动类
            子进程启动flask服务
            主进程启动Qt UI
    '''

    def __init__(self, argv):
        super().__init__(argv)
        self.flask_process = None
        self.web_widget = None
        self.main_window = None
        self.loading_page = QtWidgets.QSplashScreen()
        self.loading_page.setPixmap(QPixmap("../Resources/logo/loading.png"))

    def run(self):
        # 加载窗口
        self.loading_page.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)  # 置顶+去除边框
        self.loading_page.show()
        self.main_window = MainWindow()
        self.web_widget = WebHomePage()
        self.flask_process = QProcess()
        # 启动子进程
        os.environ['FLASK_APP'] = 'app.py'
        os.environ['FLASK_ENV'] = 'development'
        os.environ['FLASK_DEBUG'] = '0'
        self.flask_process.readyReadStandardOutput.connect(self.read_flask_output)
        self.flask_process.readyReadStandardError.connect(self.read_flask_error)
        self.flask_process.start('python', ['-m', 'flask', 'run'])

        self.aboutToQuit.connect(self.stop)
        self.exec_()
        sys.exit()

    def started(self):
        # 等待flask服务后显示主窗口
        self.loading_page.hide()
        self.main_window.show()
        self.main_window.set_content(self.web_widget)
        self.main_window.raise_()  # 移动到顶层

    def read_flask_output(self):
        out = self.flask_process.readAllStandardOutput().data().decode()
        print(out)
        if "Running on" in out:
            self.started()

    def read_flask_error(self):
        out = self.flask_process.readAllStandardError().data().decode()
        print(out)
        if "Running on" in out:
            self.started()

    def stop(self):
        print("程序中止")
        self.flask_process.terminate()


if __name__ == '__main__':
    app = Application(sys.argv)
    app.run()
