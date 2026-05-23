# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file '.\mainwindow.ui'
#
# Created by: PyQt5 UI code generator 5.14.1
#
# WARNING! All changes made in this file will be lost!


from PyQt5 import QtCore, QtGui, QtWidgets


class Ui_medicalMainWindow(object):
    def setupUi(self, medicalMainWindow):
        medicalMainWindow.setObjectName("medicalMainWindow")
        medicalMainWindow.resize(800, 600)
        self.centralwidget = QtWidgets.QWidget(medicalMainWindow)
        self.centralwidget.setObjectName("centralwidget")
        medicalMainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QtWidgets.QMenuBar(medicalMainWindow)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 800, 22))
        self.menubar.setObjectName("menubar")
        medicalMainWindow.setMenuBar(self.menubar)
        self.statusbar = QtWidgets.QStatusBar(medicalMainWindow)
        self.statusbar.setObjectName("statusbar")
        medicalMainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(medicalMainWindow)
        QtCore.QMetaObject.connectSlotsByName(medicalMainWindow)

    def retranslateUi(self, medicalMainWindow):
        _translate = QtCore.QCoreApplication.translate
        medicalMainWindow.setWindowTitle(_translate("medicalMainWindow", "MainWindow"))


if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    medicalMainWindow = QtWidgets.QMainWindow()
    ui = Ui_medicalMainWindow()
    ui.setupUi(medicalMainWindow)
    medicalMainWindow.show()
    sys.exit(app.exec_())
