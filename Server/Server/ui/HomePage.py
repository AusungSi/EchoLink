# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: python-server
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/19
# @Time        : 下午3:13
# @Description :
# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file '.\mainwindow.ui'
#
# Created by: PyQt5 UI code generator 5.14.1
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QDesktopWidget, QMainWindow

from ui.WebHomePage import Ui_WebHomePage


class Ui_medicalMainWindow(object):
    def setupUi(self, medicalMainWindow):
        self.medicalMainWindow = medicalMainWindow
        medicalMainWindow.setWindowIcon(QIcon('resources/logo/ibrain_x32.ico'))

        medicalMainWindow.setObjectName("medicalMainWindow")
        desktop = QDesktopWidget()
        screenRect = desktop.screenGeometry()

        medicalMainWindow.setGeometry(screenRect.width() - screenRect.width() * 0.6,
                                screenRect.height() - screenRect.height() * 0.6, screenRect.width() * 0.6,
                                screenRect.height() * 0.6)
        self.centralwidget = QtWidgets.QWidget(medicalMainWindow)
        self.centralwidget.setObjectName("centralwidget")

        medicalMainWindow.setCentralWidget(self.centralwidget)
        # self.menubar = QtWidgets.QMenuBar(medicalMainWindow)
        # self.menubar.setGeometry(QtCore.QRect(0, 0, 800, 22))
        # self.menubar.setObjectName("menubar")
        # medicalMainWindow.setMenuBar(self.menubar)
        # self.statusbar = QtWidgets.QStatusBar(medicalMainWindow)
        # self.statusbar.setObjectName("statusbar")
        # medicalMainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(medicalMainWindow)
        QtCore.QMetaObject.connectSlotsByName(medicalMainWindow)
        windowRect = medicalMainWindow.frameGeometry()
        centerPoint = desktop.availableGeometry().center()
        windowRect.moveCenter(centerPoint)
        medicalMainWindow.move(windowRect.topLeft())


    def set_content(self,widget):
        layout = QtWidgets.QVBoxLayout(self.centralwidget)  # create a vertical layout
        layout.addWidget(widget)  # add the input widget to the layout
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.centralwidget.setLayout(layout)
    def retranslateUi(self, medicalMainWindow):
        _translate = QtCore.QCoreApplication.translate
        medicalMainWindow.setWindowTitle(_translate("medicalMainWindow", "超声造影智能标注平台"))

class MainWindow(QMainWindow,Ui_medicalMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setupUi(self)
    def set_content_resize(self,widget):
        layout = QtWidgets.QVBoxLayout(self.centralwidget)  # create a vertical layout
        layout.addWidget(widget)  # add the input widget to the layout
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.centralwidget.setLayout(layout)
        self.resize(widget.width() ,widget.height())
    def closeEvent(self,event):
        reply = QtWidgets.QMessageBox.question(self,
                                               '提醒',
                                               "确认要退出程序？",
                                               QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                                               QtWidgets.QMessageBox.No)
        if reply == QtWidgets.QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()




if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    medicalMainWindow = QtWidgets.QMainWindow()
    ui = Ui_medicalMainWindow()
    ui.setupUi(medicalMainWindow)
    medicalMainWindow.show()
    Form = QtWidgets.QWidget()
    web_ui = Ui_WebHomePage()
    web_ui.setupUi(Form)
    ui.set_content(Form)
    sys.exit(app.exec_())
