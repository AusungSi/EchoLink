# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: python-server
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/19
# @Time        : 下午2:40
# @Description :
# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file '.\webhomepage.ui'
#
# Created by: PyQt5 UI code generator 5.14.1
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QDesktopWidget, QWidget
from PyQt5 import QtWebEngineWidgets

from Utils.config import global_config


class Ui_WebHomePage(object):
    def setupUi(self, WebHomePage):
        WebHomePage.setObjectName("WebHomePage")

        self.verticalLayout_2 = QtWidgets.QVBoxLayout(WebHomePage)
        self.verticalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.verticalLayout_2.setSpacing(0)
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.webEngineView = QtWebEngineWidgets.QWebEngineView(WebHomePage)
        self.webEngineView.setUrl(QtCore.QUrl(global_config['WEB_URL']))
        self.webEngineView.setObjectName("webEngineView")
        self.verticalLayout_2.addWidget(self.webEngineView)

        self.retranslateUi(WebHomePage)
        QtCore.QMetaObject.connectSlotsByName(WebHomePage)


    def retranslateUi(self, WebHomePage):
        _translate = QtCore.QCoreApplication.translate
        WebHomePage.setWindowTitle(_translate("Form", "超声造影智能标注平台"))

class WebHomePage(QWidget,Ui_WebHomePage):
    def __init__(self):
        super(WebHomePage, self).__init__()
        self.setupUi(self)

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    Form = QtWidgets.QWidget()
    ui = Ui_WebHomePage()
    ui.setupUi(Form)
    Form.show()
    sys.exit(app.exec_())
