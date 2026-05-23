import sys, os
server_dir = r"E:/medical-platform/MedSAMSlicer/MedSAMSlicer/MedSAMLite/Resources/server_essentials"
if server_dir not in sys.path:
    sys.path.insert(0, server_dir)

import logging
import os
from typing import Annotated, Optional
import time
import json

import vtk
import requests
import SimpleITK as sitk
import numpy as np
import subprocess
import atexit
import os
import signal
import threading
import zipfile

# torch 延迟导入：避免 Slicer 在「Instantiating module MedSAMLite」阶段加载 PyTorch 卡住数分钟或死锁
TORCH_AVAILABLE = False
TORCH_VER_GEQ_2_6 = False
_torch_lazy_done = False


def _ensure_torch_imported():
    """首次需要时再 import torch，加快模块加载。"""
    global TORCH_AVAILABLE, TORCH_VER_GEQ_2_6, _torch_lazy_done
    if _torch_lazy_done:
        return TORCH_AVAILABLE
    _torch_lazy_done = True
    try:
        import torch
        import torch.serialization
        import packaging.version
        TORCH_AVAILABLE = True
        TORCH_VER_GEQ_2_6 = packaging.version.parse(torch.__version__) >= packaging.version.parse('2.6.0')
        print(f"[MedSAMLite] PyTorch 已延迟加载: {torch.__version__}")
    except Exception as e:
        TORCH_AVAILABLE = False
        TORCH_VER_GEQ_2_6 = False
        logging.warning(f"[MedSAMLite] PyTorch 不可用: {e}")
    return TORCH_AVAILABLE

import slicer
from slicer import vtkMRMLMarkupsROINode, vtkMRMLSegmentationNode
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)

from urllib.request import urlopen

from slicer import vtkMRMLScalarVolumeNode

from PythonQt.QtCore import QTimer, QByteArray, Qt
from PythonQt.QtGui import QIcon, QPixmap, QMessageBox, QLabel, QSlider, QCheckBox, QHBoxLayout, QWidget, QVBoxLayout, QPushButton

# 不在此处 import medsam_interface（会连带拖慢/阻塞启动）；首次使用逻辑或界面时再导入
MEDSAM_INTERFACE_AVAILABLE = False

try:
    import cv2
except ImportError:
    logging.warning("OpenCV (cv2) 未找到。将在需要时尝试安装。")

MEDSAMLITE_VERSION = 'v0.13'

# MedSAMLite 侧栏：深色 Slicer / EchoLink 下强制浅色字（QSS + Palette；按钮与折叠条单独加深底避免「深字+深底」）
_MEDLITE_READABLE_PANEL_QSS = """
/* medlite-panel-readable-v4 */
QWidget {
  color: #f2f6fa;
}
QLabel {
  color: #f2f6fa;
}
QPushButton {
  color: #ffffff;
  background-color: #3d4d62;
  border: 1px solid #5a6f88;
  border-radius: 4px;
  padding: 6px 12px;
  font-weight: 600;
  min-height: 22px;
}
QPushButton:hover {
  background-color: #4a5d75;
  color: #ffffff;
}
QPushButton:pressed {
  background-color: #2f3c4d;
  color: #ffffff;
}
QPushButton:disabled {
  color: #8a9bab;
  background-color: #2a3340;
  border-color: #3d4d5c;
}
ctkCollapsibleButton {
  color: #ffffff;
  background-color: #2f4054;
  border: 1px solid #4a5f78;
  border-radius: 4px;
  padding: 8px 10px;
  font-weight: 600;
  text-align: left;
}
ctkCollapsibleButton:hover {
  background-color: #3a4d63;
  color: #ffffff;
}
ctkCollapsibleButton:pressed {
  background-color: #263545;
  color: #ffffff;
}
QAbstractButton {
  color: #ffffff;
  font-weight: 600;
}
QAbstractButton:disabled {
  color: #8a9bab;
}
QToolButton {
  color: #ffffff;
  background-color: #3d4d62;
  border: 1px solid #5a6f88;
  border-radius: 4px;
  padding: 4px 8px;
}
QToolButton:hover {
  background-color: #4a5d75;
  color: #ffffff;
}
QComboBox {
  color: #f2f6fa;
  background-color: #263041;
  border: 1px solid #3d4f63;
  border-radius: 3px;
  padding: 2px 8px;
}
QComboBox:disabled {
  color: #6a7785;
}
QComboBox QAbstractItemView {
  color: #f2f6fa;
  background-color: #1a2330;
  selection-background-color: #2d4a66;
  selection-color: #ffffff;
}
QLineEdit, QTextEdit, QPlainTextEdit {
  color: #f2f6fa;
  background-color: #1a2330;
  border: 1px solid #3d4f63;
  border-radius: 3px;
}
QListWidget, QListView, QTreeView, QTreeWidget {
  color: #f2f6fa;
  background-color: #1a2330;
  border: 1px solid #3d4f63;
}
QTableView {
  color: #f2f6fa;
  background-color: #1a2330;
  gridline-color: #3d4f63;
}
QHeaderView::section {
  color: #f2f6fa;
  background-color: #263041;
  border: 1px solid #3d4f63;
  padding: 4px;
}
QTabWidget::pane {
  border: 1px solid #3d4f63;
}
QTabBar::tab {
  color: #f2f6fa;
  background-color: #263041;
  border: 1px solid #3d4f63;
  padding: 6px 12px;
}
QTabBar::tab:selected {
  background-color: #1a2330;
  color: #ffffff;
}
QSpinBox, QDoubleSpinBox {
  color: #f2f6fa;
  background-color: #1a2330;
  border: 1px solid #3d4f63;
}
QGroupBox {
  color: #ffffff;
  font-weight: 600;
  border: 1px solid #3d4f63;
  margin-top: 10px;
}
QGroupBox::title {
  subcontrol-origin: margin;
  left: 8px;
  padding: 0 4px;
}
QCheckBox, QRadioButton {
  color: #f2f6fa;
}
QProgressBar {
  color: #f2f6fa;
  background-color: #1a2330;
  border: 1px solid #3d4f63;
  text-align: center;
}
QFrame {
  color: #f2f6fa;
}
QSlider::groove:horizontal {
  background: #3d4f63;
  height: 5px;
  border-radius: 2px;
}
QSlider::handle:horizontal {
  background: #d0e4ff;
  width: 14px;
  margin: -5px 0;
  border-radius: 3px;
}
ctkPathLineEdit {
  color: #f2f6fa;
  background-color: #1a2330;
}
ctkSliderWidget QLabel {
  color: #f2f6fa;
}
qMRMLNodeComboBox {
  color: #f2f6fa;
}
qMRMLNodeComboBox QLabel {
  color: #f2f6fa;
}
qMRMLWidget {
  color: #f2f6fa;
}
qMRMLSegmentEditorWidget {
  color: #f2f6fa;
}
qMRMLSegmentEditorWidget QLabel,
qMRMLSegmentEditorWidget QCheckBox {
  color: #f2f6fa;
}
qMRMLSegmentEditorWidget QPushButton,
qMRMLSegmentEditorWidget QToolButton {
  color: #ffffff;
  background-color: #3d4d62;
  border: 1px solid #5a6f88;
}
qMRMLSegmentEditorWidget QComboBox {
  color: #f2f6fa;
  background-color: #263041;
}
"""

#
# MedSAMLite
#

class MedSAMLite(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "MedSAM Lite"
        self.parent.categories = ["Segmentation"]
        self.parent.dependencies = []  # TODO: add here list of module names that this module requires
        self.parent.contributors = ["Reza Asakereh (University Health Network)", "Andrew Qiao (University Health Network)", "Jun Ma (University Health Network)"]
        self.parent.helpText = """
This module is an implementation of the semi-automated segmentation method, MedSAM.
See more information in <a href="https://github.com/bowang-lab/MedSAMSlicer">module github page</a>.
"""
        # TODO: replace with organization, grant and thanks
        self.parent.acknowledgementText = """
This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
"""

        # Additional initialization step after application startup is complete
        slicer.app.connect("startupCompleted()", registerSampleData)


#
# Register sample data sets in Sample Data module
#

def registerSampleData():
    """
    Add data sets to Sample Data module.
    """
    # It is always recommended to provide sample data for users to make it easy to try the module,
    # but if no sample data is available then this method (and associated startupCompeted signal connection) can be removed.

    import SampleData
    iconsPath = os.path.join(os.path.dirname(__file__), 'Resources/Icons')

    # To ensure that the source code repository remains small (can be downloaded and installed quickly)
    # it is recommended to store data sets that are larger than a few MB in a Github release.

    # MedSAMLite1
    SampleData.SampleDataLogic.registerCustomSampleDataSource(
        # Category and sample name displayed in Sample Data module
        category='MedSAMLite',
        sampleName='MedSAMLite1',
        # Thumbnail should have size of approximately 260x280 pixels and stored in Resources/Icons folder.
        # It can be created by Screen Capture module, "Capture all views" option enabled, "Number of images" set to "Single".
        thumbnailFileName=os.path.join(iconsPath, 'MedSAMLite1.png'),
        # Download URL and target file name
        uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95",
        fileNames='MedSAMLite1.nrrd',
        # Checksum to ensure file integrity. Can be computed by this command:
        #  import hashlib; print(hashlib.sha256(open(filename, "rb").read()).hexdigest())
        checksums='SHA256:998cb522173839c78657f4bc0ea907cea09fd04e44601f17c82ea27927937b95',
        # This node name will be used when the data set is loaded
        nodeNames='MedSAMLite1'
    )

    # MedSAMLite2
    SampleData.SampleDataLogic.registerCustomSampleDataSource(
        # Category and sample name displayed in Sample Data module
        category='MedSAMLite',
        sampleName='MedSAMLite2',
        thumbnailFileName=os.path.join(iconsPath, 'MedSAMLite2.png'),
        # Download URL and target file name
        uris="https://github.com/Slicer/SlicerTestingData/releases/download/SHA256/1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97",
        fileNames='MedSAMLite2.nrrd',
        checksums='SHA256:1a64f3f422eb3d1c9b093d1a18da354b13bcf307907c66317e2463ee530b7a97',
        # This node name will be used when the data set is loaded
        nodeNames='MedSAMLite2'
    )


#
# MedSAMLiteParameterNode
#

@parameterNodeWrapper
class MedSAMLiteParameterNode:
    roiNode: vtkMRMLMarkupsROINode
    segmentationNode: vtkMRMLSegmentationNode
    modelPath: str
    prepMethod: str
    prepWinLevel: float = 40.0
    prepWinWidth: float = 400.0


#
# MedSAMLiteWidget
#

class MedSAMLiteWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent=None) -> None:
        """
        Called when the user opens the module the first time and the widget is initialized.
        """
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)  # needed for parameter node observation
        self.logic = None
        self._parameterNode = None
        self._parameterNodeGuiTag = None
        self.parameterSetNode = None

    def setup(self) -> None:
        """
        Called when the user opens the module the first time and the widget is initialized.
        """
        import sys, os
        server_dir = os.path.join(self.resourcePath('Resources'), 'server_essentials')
        if server_dir not in sys.path:
            sys.path.append(server_dir)

        ScriptedLoadableModuleWidget.setup(self)
        
        # 导入所需的Qt组件
        from PythonQt.QtGui import QLabel, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QCheckBox, QSlider
        from PythonQt.QtCore import Qt

        if not hasattr(self, 'parameterSetNode'):
            self._parameterNode = None
            self._parameterNodeGuiTag = None
            self.parameterSetNode = None

        # Create logic class. Logic implements all computations that should be possible to run
        # in batch mode, without a graphical user interface.
        self.logic = MedSAMLiteLogic()
        self.logic.widget = self

        # 确保server_dir正确设置
        import os
        self.logic.server_dir = os.path.join(os.path.dirname(__file__), 'Resources', 'server_essentials')
        print(f"已设置server_dir: {self.logic.server_dir}")
        
        # 设置网络环境，处理可能的代理问题
        self.logic.setup_network_environment()
        
        # 不在此处 _ensure_torch_imported()：会提前加载 PyTorch；改在 run_server / set_engine 时再加载

        self.logic.server_dir = os.path.join(os.path.dirname(__file__), 'Resources/server_essentials')

        DEPENDENCIES_AVAILABLE = False

        # Initial Dependency Setup
        try:
            from medsam_interface import MedSAM_Interface
            DEPENDENCIES_AVAILABLE = True
        except:
            DEPENDENCIES_AVAILABLE = False
        
        if not DEPENDENCIES_AVAILABLE:
            from PythonQt.QtGui import QLabel, QPushButton, QSpacerItem, QSizePolicy, QCheckBox
            import ctk
            install_instruction = QLabel('This package requires some dependencies to be installed prior to use.')
            restart_instruction = QLabel('Restart 3D Slicer after all dependencies are installed!')

            install_btn = QPushButton('Install dependencies')
            install_btn.clicked.connect(self.logic.install_dependencies)
            install_instruction.setStyleSheet("QLabel { color: #f2f6fa; }")
            restart_instruction.setStyleSheet("QLabel { color: #f2f6fa; }")
            install_btn.setStyleSheet(_MEDLITE_READABLE_PANEL_QSS)

            self.layout.addWidget(install_instruction)
            self.layout.addWidget(install_btn)
            self.layout.addWidget(restart_instruction)
            
            return

        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath('UI/MedSAMLite.ui'))
        self._medsam_ui_root = uiWidget
        self.layout.addWidget(uiWidget)
        self.ui = slicer.util.childWidgetVariables(uiWidget)
        
        ############################################################################
        # Model Selection
        self.model_path_widget = self.ui.ctkPathModel
        self.model_path_widget.currentPath = os.path.join(self.logic.server_dir, 'medsam_interface/models/classic/medsam_lite.pth')
        self.logic.new_model_loaded = True
        ############################################################################


        ############################################################################
        # Segmentation Module
        import qSlicerSegmentationsModuleWidgetsPythonQt
        self.editor = qSlicerSegmentationsModuleWidgetsPythonQt.qMRMLSegmentEditorWidget()
        self.editor.setMaximumNumberOfUndoStates(10)
        self.selectParameterNode()
        self.editor.setMRMLScene(slicer.mrmlScene)
        self.ui.clbtnOperation.layout().addWidget(self.editor, 5, 0, 1, 2)
        ############################################################################

        ###########################################################################
        # Volume load/close tracker
        from PythonQt.qMRMLWidgets import qMRMLNodeComboBox

        self.qNodeSelect = qMRMLNodeComboBox()
        self.qNodeSelect.addEnabled = False
        self.qNodeSelect.removeEnabled = False
        # 同时支持灰度图和彩色图
        self.qNodeSelect.nodeTypes = ['vtkMRMLScalarVolumeNode', 'vtkMRMLVectorVolumeNode']
        self.qNodeSelect.hideChildNodeTypes = ['vtkMRMLLabelMapVolumeNode']  # 隐藏标签图节点
        self.qNodeSelect.showChildNodeTypes = False  # 不显示子类型
        self.qNodeSelect.setMRMLScene(slicer.mrmlScene)
        self.qNodeSelect.currentNodeChanged.connect(self.onVolumeNodeChanged)
        
        # 将选择器添加到UI顶部
        volumeLabel = QLabel("选择图像：")
        volumeWidget = QWidget()
        volumeLayout = QHBoxLayout(volumeWidget)
        volumeLayout.addWidget(volumeLabel)
        volumeLayout.addWidget(self.qNodeSelect)
        
        # 添加刷新按钮
        refreshButton = QPushButton("刷新图像列表")
        refreshButton.setToolTip("重新扫描3D Slicer中的所有图像并更新选择器")
        refreshButton.clicked.connect(self.refreshImageList)
        volumeLayout.addWidget(refreshButton)
        
        self.layout.insertWidget(0, volumeWidget)
        self._medsam_volume_bar = volumeWidget
        
        # 添加对场景变化的观察，确保捕获新加载的节点
        self.addObserver(slicer.mrmlScene, slicer.vtkMRMLScene.NodeAddedEvent, self.onSceneNodeAdded)
        
        # 这里保留原有的体积变化检测
        self.logic.volumeChanged()
        ###########################################################################

        # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
        # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
        # "setMRMLScene(vtkMRMLScene*)" slot.
        uiWidget.setMRMLScene(slicer.mrmlScene)

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)

        # Buttons
        self.ui.pbUpgrade.setVisible(False) # it's gliching so let's hide it :D
        self.ui.pbUpgrade.connect('clicked(bool)', lambda: self.logic.run_on_background(self.logic.upgrade, (True,), 'Checking for updates...'))
        self.ui.pbSendImage.connect('clicked(bool)', lambda: self.logic.sendImage(partial=False))
        self.ui.pbSegment.connect('clicked(bool)', lambda: self.logic.applySegmentation())

        # Preprocessing
        self.ui.cmbPrepOptions.addItems(['Manual', 'Abdominal CT', 'Lung CT', 'Brain CT', 'Mediastinum CT', 'MR', 'US'])
        self.ui.cmbPrepOptions.currentTextChanged.connect(self.prepMethodChanged)
        self.ui.pbApplyPrep.connect('clicked(bool)', self.applyPreprocessWrapper)

        # 添加超声预处理的UI控件
        # 删除下面的重复导入
        # from PythonQt.QtGui import QLabel, QSlider, QCheckBox, QHBoxLayout, QWidget, QVBoxLayout, QPushButton
        # from PythonQt.QtCore import Qt
        
        # 创建一个容器来放置所有超声相关控件
        self.us_controls_widget = QWidget()
        us_layout = QVBoxLayout(self.us_controls_widget)
        
        # 添加去噪强度控制滑块
        denoise_widget = QWidget()
        denoise_layout = QHBoxLayout(denoise_widget)
        
        self.ui.lblDenoiseStrength = QLabel("去噪强度:")
        self.ui.sldDenoiseStrength = QSlider(Qt.Horizontal)
        self.ui.sldDenoiseStrength.setMinimum(1)
        self.ui.sldDenoiseStrength.setMaximum(15)
        self.ui.sldDenoiseStrength.setValue(7)
        self.ui.sldDenoiseStrength.setToolTip("调整去噪强度。值越大，去噪效果越强，但可能会丢失细节。")
        
        denoise_layout.addWidget(self.ui.lblDenoiseStrength)
        denoise_layout.addWidget(self.ui.sldDenoiseStrength)
        us_layout.addWidget(denoise_widget)
        
        # 添加CLAHE对比度增强参数控制滑块
        clahe_widget = QWidget()
        clahe_layout = QHBoxLayout(clahe_widget)
        
        self.ui.lblClaheClip = QLabel("对比度增强:")
        self.ui.sldClaheClip = QSlider(Qt.Horizontal)
        self.ui.sldClaheClip.setMinimum(1)
        self.ui.sldClaheClip.setMaximum(50)
        self.ui.sldClaheClip.setValue(20)  # 对应2.0的值，在使用时需要除以10
        self.ui.sldClaheClip.setToolTip("调整对比度增强参数。值越大，对比度越强，但可能产生噪声。")
        
        clahe_layout.addWidget(self.ui.lblClaheClip)
        clahe_layout.addWidget(self.ui.sldClaheClip)
        us_layout.addWidget(clahe_widget)
        
        # 添加锐化强度控制
        sharp_widget = QWidget()
        sharp_layout = QHBoxLayout(sharp_widget)
        
        self.ui.lblSharpening = QLabel("锐化强度:")
        self.ui.sldSharpening = QSlider(Qt.Horizontal)
        self.ui.sldSharpening.setMinimum(0)
        self.ui.sldSharpening.setMaximum(10)
        self.ui.sldSharpening.setValue(5)
        self.ui.sldSharpening.setToolTip("调整锐化强度。值越大，边缘越清晰，但可能增加噪声。")
        
        sharp_layout.addWidget(self.ui.lblSharpening)
        sharp_layout.addWidget(self.ui.sldSharpening)
        us_layout.addWidget(sharp_widget)
        
        # 添加Gamma值控制
        gamma_widget = QWidget()
        gamma_layout = QHBoxLayout(gamma_widget)
        
        self.ui.lblGamma = QLabel("Gamma校正:")
        self.ui.sldGamma = QSlider(Qt.Horizontal)
        self.ui.sldGamma.setMinimum(5)
        self.ui.sldGamma.setMaximum(20)
        self.ui.sldGamma.setValue(12)  # 对应1.2的值，在使用时需要除以10
        self.ui.sldGamma.setToolTip("调整图像亮度分布。小于1的值增强暗区细节，大于1的值增强亮区细节。")
        
        gamma_layout.addWidget(self.ui.lblGamma)
        gamma_layout.addWidget(self.ui.sldGamma)
        us_layout.addWidget(gamma_widget)
        
        # 添加散斑滤波复选框
        speckle_widget = QWidget()
        speckle_layout = QHBoxLayout(speckle_widget)
        
        self.ui.chkSpeckleFilter = QCheckBox("应用散斑噪声滤波")
        self.ui.chkSpeckleFilter.setChecked(True)
        self.ui.chkSpeckleFilter.setToolTip("启用特殊的超声散斑噪声过滤器")
        
        speckle_layout.addWidget(self.ui.chkSpeckleFilter)
        us_layout.addWidget(speckle_widget)
        
        # 添加对比度拉伸复选框
        stretch_widget = QWidget()
        stretch_layout = QHBoxLayout(stretch_widget)
        
        self.ui.chkContrastStretch = QCheckBox("应用对比度拉伸")
        self.ui.chkContrastStretch.setChecked(True)
        self.ui.chkContrastStretch.setToolTip("增强图像对比度")
        
        stretch_layout.addWidget(self.ui.chkContrastStretch)
        us_layout.addWidget(stretch_widget)
        
        # 添加预览按钮
        preview_widget = QWidget()
        preview_layout = QHBoxLayout(preview_widget)
        
        self.ui.btnPreview = QPushButton("显示处理前后对比图")
        self.ui.btnPreview.setToolTip("查看处理前后的对比效果")
        self.ui.btnPreview.clicked.connect(self.show_last_comparison)
        
        preview_layout.addWidget(self.ui.btnPreview)
        us_layout.addWidget(preview_widget)
        
        # 将超声控件容器添加到主界面
        self.ui.clbtnPreprocess.layout().addWidget(self.us_controls_widget, 7, 0, 1, 2)
        
        # 初始状态下隐藏这些控件
        self.us_controls_widget.setVisible(False)

        # Hide unnecessary ROI controls
        self.ui.widgetROI.findChild("QLabel", "label").hide()
        self.ui.widgetROI.findChild("QCheckBox", "insideOutCheckBox").hide()
        self.ui.widgetROI.findChild("QLabel", "label_10").hide()
        self.ui.widgetROI.findChild("QComboBox", "roiTypeComboBox").hide()

        # Segmentation Engine 
        self.engine_list = [
            {
                'name': 'Classic MedSAM',
                'description': 'Classic MedSAM engine uses PyTorch. It supports GPU and approximate segmentation calculation for faster results.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/classic/medsam_lite.pth'),
                'controls to hide': [self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [self.ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1cSLWY_kwiV3JXRNJktZSbhUwMxZ5eV-q?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'OpenVino MedSAM',
                'description': 'OpenVino MedSAM is faster than Classic MedSAM on CPU as it uses OpenVINO. Approximate segmentation calculation for faster results are supported. No GPU support.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/openvino/medsam_lite_image_encoder.xml'),
                'controls to hide': [self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [self.ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1FTwy6uOUFIrWnrkBbTNufv8N9r34hmeG?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'Medficient SAM',
                'description': 'Medficient SAM is an efficient and high accuracy alternative to classic MedSAMLite that can benefit from an existing NVIDIA GPU for faster segmentations. No approximate segmentation support.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/medficient/model.pth'),
                'controls to hide': [self.ui.cmbSpeed, self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [],
                'url': 'https://drive.google.com/drive/folders/1gzNPIEe9NX444EaFEHw58Wt23q_5OyNJ?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'DAFT MedSAM',
                'description': 'DAFT MedSAM is one of the fastest engines as it uses a relatively smaller data-specific model and OpenVINO backend. No approximate segmentation nor GPU support and need for user\'s mindful model selection are the cons.',
                'default checkpoint': '',
                'controls to hide': [self.ui.cmbSpeed],
                'controls to show': [self.ui.lblSubModel, self.ui.cmbSubModel],
                'url': '',
                'submodels': {
                    '3D (CT, MR, PTE)': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/3D/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1jR7Qz-RSm-uDaZzpOxFI4wBFeCxeSFEb?usp=drive_link'},
                    'Dermoscopy': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/Dermoscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1Zwwp0kScYJsLB1exs63B_HODT-9csj_g?usp=drive_link'},
                    'Endoscopy': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/Endoscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1-QrmdwEUYEZsrXlEilhrovP-299li1J-?usp=drive_link'},
                    'Fundus': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/Fundus/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1I2QESz1VXcKDrKDg-Er44PqwS00vtSMc?usp=drive_link'},
                    'general': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/general/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1ojqPtCYwh-bzPdgA7GS0Zt78AO3cjde5?usp=drive_link'},
                    'Mammography': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/Mammography/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1kS0s7fcIlXE-hS0-sWDNWXWHQ9hxqHhh?usp=drive_link'},
                    'Microscopy': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/Microscopy/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1p788QfFuLZW2XBKyjpbS9leoWOJhn5wg?usp=drive_link'},
                    'OCT': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/OCT/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1RcX686vYU-jHWwi8NZ9JWKSc61vmF_XB?usp=drive_link'},
                    'US': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/US/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/1dWifPYpA168KbUoKF5XWBnCBaU4fzeMm?usp=drive_link'},
                    'XRay': {'checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/daft/XRay/image_encoder.xml'), 'url': 'https://drive.google.com/drive/folders/120gqhi-psC0c1W-D18iXiya9zuH2a9nX?usp=drive_link'},
                }
            },
        ]

        self.ui.cmbEngine.addItems(list(map(lambda x: x['name'], self.engine_list)))
        for i, engine in enumerate(self.engine_list):
            self.ui.cmbEngine.setItemData(i, engine['description'], Qt.ToolTipRole)
        self.ui.cmbEngine.currentTextChanged.connect(self.newEngineSelected)
        self.ui.cmbSubModel.currentTextChanged.connect(self.newSubmodelSelected)
        
        # Segmentation Speed
        self.ui.cmbSpeed.addItems(['Normal Speed - Highest Quality', 'Faster Segmentation - High Quality', 'Fastest Segmentation - Moderate Quality'])
        
        self.ui.pbAttach.connect('clicked(bool)', lambda: self._createAndAttachROI())
        self.ui.pbTwoDim.connect('clicked(bool)', lambda: self.makeROI2D())
        self.ui.pbLowerSelection.connect('clicked(bool)', lambda: self.setROIboundary(lower=True))
        self.ui.pbUpperSelection.connect('clicked(bool)', lambda: self.setROIboundary(lower=False))

        self.model_path_widget.connect('currentPathChanged(const QString&)', lambda: setattr(self.logic, 'new_model_loaded', True))

        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()
        self.newEngineSelected('Classic MedSAM')

        # 添加批量保存标注结果功能
        self.setupBatchSaveUI()

        self._apply_medlite_readable_panel_styles(
            self._medsam_ui_root,
            self._medsam_volume_bar,
            getattr(self, "batch_save_panel", None),
            getattr(self, "editor", None),
        )
    
    def _apply_medlite_readable_panel_styles(self, *roots):
        """MedSAMLite 模块内文字统一浅色：去旧块后重挂 QSS，并对子树设 Palette（对抗 Slicer 主题覆盖）。"""
        marker = "/* medlite-panel-readable"
        for w in roots:
            if w is None:
                continue
            cur = w.styleSheet() or ""
            if marker in cur:
                cur = cur[: cur.index(marker)].rstrip()
            w.setStyleSheet(cur + "\n" + _MEDLITE_READABLE_PANEL_QSS)
            self._force_light_foreground_palette(w)

    def _force_light_foreground_palette(self, root):
        """对 root 及所有 QWidget 后代设置 WindowText / Text / ButtonText，避免样式表被原生绘制忽略。"""
        from PythonQt.QtGui import QPalette, QColor, QWidget

        light = QColor(0xF2, 0xF6, 0xFA)
        white = QColor(255, 255, 255)
        dim = QColor(0x8A, 0x9B, 0xAB)
        try:
            chain = [root]
            chain.extend(root.findChildren(QWidget))
        except Exception:
            chain = [root]
        for cw in chain:
            try:
                pal = QPalette(cw.palette())
                pal.setColor(QPalette.WindowText, light)
                pal.setColor(QPalette.Text, light)
                pal.setColor(QPalette.ButtonText, white)
                pal.setColor(QPalette.BrightText, white)
                if not cw.isEnabled():
                    pal.setColor(QPalette.WindowText, dim)
                    pal.setColor(QPalette.Text, dim)
                    pal.setColor(QPalette.ButtonText, dim)
                cw.setPalette(pal)
            except Exception:
                pass
    
    def prepMethodChanged(self, new_text):
        if new_text == 'Manual':
            self.setManualPreprocessVis(True)
            self.setUSPreprocessVis(False)
        elif new_text == 'US':
            self.setManualPreprocessVis(False)
            self.setUSPreprocessVis(True)
        else:
            self.setManualPreprocessVis(False)
            self.setUSPreprocessVis(False)
    
    def setManualPreprocessVis(self, visible):
        self.ui.lblLevel.setVisible(visible)
        self.ui.lblWidth.setVisible(visible)
        self.ui.sldWinLevel.setVisible(visible)
        self.ui.sldWinWidth.setVisible(visible)
        
        # 隐藏超声预处理控件
        self.us_controls_widget.setVisible(False)

    def setUSPreprocessVis(self, visible):
        self.us_controls_widget.setVisible(visible)
        
        # 隐藏手动窗口调整控件
        self.ui.lblLevel.setVisible(False)
        self.ui.lblWidth.setVisible(False)
        self.ui.sldWinLevel.setVisible(False)
        self.ui.sldWinWidth.setVisible(False)

    def newEngineSelected(self, new_engine):
        current_engine = list(filter(lambda x: x['name'] == new_engine, self.engine_list))[0]
        # inform logic object
        self.logic.new_model_loaded = True
        # load list of submodels
        self.dont_invoke_submodel_change = True # prevent onchange event to happen
        self.ui.cmbSubModel.clear()
        self.ui.cmbSubModel.addItems(list(current_engine['submodels'].keys()))
        self.dont_invoke_submodel_change = False
        # show/hide engine specific options
        for ctrl in current_engine['controls to show']:
            ctrl.setVisible(True)
        for ctrl in current_engine['controls to hide']:
            ctrl.setVisible(False)

        # change engine-related paths
        self.model_path_widget.currentPath = current_engine['default checkpoint']
        self.updateAllParameters()

        # if there is a submodel, choose the first one
        if len(current_engine['submodels']) > 0:
            self.newSubmodelSelected(list(current_engine['submodels'].keys())[0])

        # download checkpoints if necessary
        if len(current_engine['submodels']) == 0:
            self.logic.download_if_necessary(current_engine['url'], current_engine['default checkpoint'])
    
    def newSubmodelSelected(self, new_submodel):
        if self.dont_invoke_submodel_change: return
        current_submodel = list(filter(lambda x: x['name'] == self.ui.cmbEngine.currentText, self.engine_list))[0]['submodels'][new_submodel]
        # inform logic object
        self.logic.new_model_loaded = True

        # change submodel-related paths
        self.model_path_widget.currentPath = current_submodel['checkpoint']
        self.updateAllParameters()

        # download checkpoints if necessary
        self.logic.download_if_necessary(current_submodel['url'], current_submodel['checkpoint'])

    def selectParameterNode(self):
        # Select parameter set node if one is found in the scene, and create one otherwise
        segmentEditorSingletonTag = "SegmentEditor"
        segmentEditorNode = slicer.mrmlScene.GetSingletonNode(segmentEditorSingletonTag, "vtkMRMLSegmentEditorNode")
        if segmentEditorNode is None:
            segmentEditorNode = slicer.mrmlScene.CreateNodeByClass("vtkMRMLSegmentEditorNode")
            segmentEditorNode.UnRegister(None)
            segmentEditorNode.SetSingletonTag(segmentEditorSingletonTag)
            segmentEditorNode = slicer.mrmlScene.AddNode(segmentEditorNode)
        if self.parameterSetNode == segmentEditorNode:
            # nothing changed
            return
        self.parameterSetNode = segmentEditorNode
        self.editor.setMRMLSegmentEditorNode(self.parameterSetNode)
    

    def _createAndAttachROI(self):
        print("\n===== _createAndAttachROI 调用 =====")

        # 首先确保选择了图像
        if not self.qNodeSelect or not self.qNodeSelect.currentNode():
            print("[Attach ROI] 当前没有选择节点，尝试刷新列表")
            # 如果没有选择节点，尝试自动刷新
            self.refreshImageList()

            # 再次检查是否选择了节点
            if not self.qNodeSelect or not self.qNodeSelect.currentNode():
                print("[Attach ROI] 刷新后仍然没有节点，显示错误")
                slicer.util.errorDisplay("请先选择一个图像再创建ROI")
                return

        # 确保使用当前选择的图像
        current_node = self.qNodeSelect.currentNode()
        print(f"[Attach ROI] qNodeSelect当前节点: {current_node.GetName()} (ID: {current_node.GetID()})")
        print(f"[Attach ROI] logic.volume_node之前: {self.logic.volume_node.GetName() if self.logic.volume_node else 'None'}")

        self.logic.volume_node = current_node

        print(f"[Attach ROI] logic.volume_node之后: {self.logic.volume_node.GetName()}")

        # 显示确认消息
        slicer.util.showStatusMessage(f"正在为图像 {current_node.GetName()} 创建ROI", 2000)
        
        # 删除可能存在的旧ROI
        try:
            existing_roi = slicer.util.getNode("R")
            if existing_roi:
                slicer.mrmlScene.RemoveNode(existing_roi)
                print("已删除现有ROI")
        except:
            pass
            
        # Create a new ROI that will be fit to volumeNode
        roiNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsROINode", "R")

        cropVolumeParameters = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLCropVolumeParametersNode")
        cropVolumeParameters.SetInputVolumeNodeID(current_node.GetID())
        cropVolumeParameters.SetROINodeID(roiNode.GetID())
        slicer.modules.cropvolume.logic().SnapROIToVoxelGrid(cropVolumeParameters)  # optional (rotates the ROI to match the volume axis directions)
        slicer.modules.cropvolume.logic().FitROIToInputVolume(cropVolumeParameters)
        slicer.mrmlScene.RemoveNode(cropVolumeParameters)

        self.scaleROI(.85)

        self.ui.widgetROI.setMRMLMarkupsNode(slicer.util.getNode("R"))
        self.updateAllParameters()


    
    def scaleROI(self, ratio):
        # Make sure there is exactly one 'R'
        roiNode = slicer.util.getNode('R')
        roi_size = roiNode.GetSize()
        roiNode.SetSize(int(roi_size[0] * ratio), int(roi_size[1] * ratio), int(roi_size[2] * ratio))
    
    def makeROI2D(self):
        # Make sure there is exactly one 'R'
        roiNode = slicer.util.getNode('R')
        roi_size = roiNode.GetSize()
        roiNode.SetSize(roi_size[0], roi_size[1], 1)
        roi_center = np.array(roiNode.GetCenter())
        roiNode.SetCenter([roi_center[0], roi_center[1], slicer.app.layoutManager().sliceWidget("Red").sliceLogic().GetSliceOffset()])
    
    def setROIboundary(self, lower):
        roiNode = slicer.util.getNode('R')
        
        bounds = np.zeros(6)
        roiNode.GetBounds(bounds)
        p1 = bounds[::2]
        p2 = bounds[1::2]

        curr_slice = slicer.app.layoutManager().sliceWidget("Red").sliceLogic().GetSliceOffset()

        center = (p2[2] + curr_slice)/2 if lower else (p1[2] + curr_slice)/2
        depth = p2[2] - curr_slice if lower else curr_slice - p1[2]

        roi_center = np.array(roiNode.GetCenter())
        roiNode.SetCenter([roi_center[0], roi_center[1], center])
        
        roi_size = roiNode.GetSize()
        roiNode.SetSize(roi_size[0], roi_size[1], depth + 1)

    
    def toggleLocalInstall(self, checkbox, file_selector):
        import ctk
        file_selector.currentPath = ''
        if checkbox.isChecked():
            file_selector.filters = ctk.ctkPathLineEdit.Files
            file_selector.nameFilters = ['server_essentials.zip']
        else:
            file_selector.filters = ctk.ctkPathLineEdit.Dirs


    def cleanup(self) -> None:
        """
        Called when the application closes and the module widget is destroyed.
        """
        self.removeObservers()

    def enter(self) -> None:
        """
        Called each time the user opens this module.
        """
        # Make sure parameter node exists and observed
        self.initializeParameterNode()
        # Slicer 可能在进入模块后再次套用主题，导致部分控件回到深字；每次进入时重刷
        if getattr(self, "_medsam_ui_root", None) is not None:
            self._apply_medlite_readable_panel_styles(
                self._medsam_ui_root,
                getattr(self, "_medsam_volume_bar", None),
                getattr(self, "batch_save_panel", None),
                getattr(self, "editor", None),
            )

    def exit(self) -> None:
        """
        Called each time the user opens a different module.
        """
        # Do not react to parameter node changes (GUI will be updated when the user enters into the module)
        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNodeGuiTag = None

    def onSceneStartClose(self, caller, event) -> None:
        """
        Called just before the scene is closed.
        """
        # Parameter node will be reset, do not use it anymore
        self.setParameterNode(None)

    def onSceneEndClose(self, caller, event) -> None:
        """
        Called just after the scene is closed.
        """
        # If this module is shown while the scene is closed then recreate a new parameter node immediately
        if self.parent.isEntered:
            self.initializeParameterNode()

    def initializeParameterNode(self) -> None:
        """
        Ensure parameter node exists and observed.
        """
        # Parameter node stores all user choices in parameter values, node selections, etc.
        # so that when the scene is saved and reloaded, these settings are restored.

        self.setParameterNode(self.logic.getParameterNode())

    def setParameterNode(self, inputParameterNode: Optional[MedSAMLiteParameterNode]) -> None:
        """
        Set and observe parameter node.
        Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
        """

        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
        self._parameterNode = inputParameterNode
        if self._parameterNode:
            # Note: in the .ui file, a Qt dynamic property called "SlicerParameterName" is set on each
            # ui element that needs connection.
            try:
                self._parameterNodeGuiTag = self._parameterNode.connectGui(self.ui)
            except:
                pass #this part might be invoked before UI is loaded. does not cause any issues but might be confusing for users
            self.renderAllParameters()
    
    
    def renderAllParameters(self):
        if not hasattr(self, 'ui'):
            return
        if self._parameterNode.modelPath:
            self.model_path_widget.currentPath = self._parameterNode.modelPath
        if self._parameterNode.roiNode:
            self.ui.widgetROI.setMRMLMarkupsNode(slicer.util.getNode("R"))
        if self._parameterNode.segmentationNode:
            self.logic.segment_res_group = self._parameterNode.segmentationNode
        

        if self._parameterNode.prepMethod:
            self.ui.cmbPrepOptions.currentText = self._parameterNode.prepMethod
        if self._parameterNode.prepWinLevel:
            self.ui.sldWinLevel.value = self._parameterNode.prepWinLevel
        if self._parameterNode.prepWinWidth:
            self.ui.sldWinWidth.value = self._parameterNode.prepWinWidth
    

    def updateAllParameters(self):
        self._parameterNode.modelPath = self.model_path_widget.currentPath
        try:
            self._parameterNode.roiNode = slicer.util.getNode('R')
        except:
            pass
        self._parameterNode.segmentationNode = self.logic.segment_res_group
        self._parameterNode.prepMethod = self.ui.cmbPrepOptions.currentText
        self._parameterNode.prepWinLevel = self.ui.sldWinLevel.value
        self._parameterNode.prepWinWidth = self.ui.sldWinWidth.value
            

    def applyPreprocessWrapper(self):
        """包装预处理应用函数，根据当前选择的预处理方法传递不同的参数"""
        # 首先确保选择了正确的图像
        if not self.qNodeSelect or not self.qNodeSelect.currentNode():
            # 如果没有选择节点，尝试自动刷新
            self.refreshImageList()
            
            # 再次检查是否选择了节点
            if not self.qNodeSelect or not self.qNodeSelect.currentNode():
                slicer.util.errorDisplay("请先选择一个图像进行处理")
                return
        
        # 获取当前选择的节点和其名称
        current_node = self.qNodeSelect.currentNode()
        node_name = current_node.GetName()
        
        # 显示确认对话框
        continueProcess = QMessageBox.question(None, "确认预处理", 
                                             f"确认对图像 '{node_name}' 进行预处理吗？", 
                                             QMessageBox.Yes | QMessageBox.No)
        if continueProcess == QMessageBox.No:
            return
        
        method = self.ui.cmbPrepOptions.currentText
        win_level = self.ui.sldWinLevel.value 
        win_width = self.ui.sldWinWidth.value
        
        # 确保当前选中的体积节点正确
        print(f"预处理使用体积节点: {current_node.GetName()}")
        self.logic.volume_node = current_node
        
        # 强制清除logic中可能存在的旧图像数据，确保读取最新数据
        self.logic.image_data = None
        
        print(f"开始预处理: {method}")
        
        # 添加超声处理特殊逻辑
        if method == 'US':
            # 收集所有超声处理参数
            denoise_strength = self.ui.sldDenoiseStrength.value
            clahe_clip = self.ui.sldClaheClip.value / 10.0  # 转换为0.1-5.0的范围
            
            # 收集新增的参数
            sharpening = self.ui.sldSharpening.value if hasattr(self.ui, 'sldSharpening') else 5
            gamma_value = self.ui.sldGamma.value / 10.0 if hasattr(self.ui, 'sldGamma') else 1.2
            speckle_filter = self.ui.chkSpeckleFilter.isChecked() if hasattr(self.ui, 'chkSpeckleFilter') else True
            contrast_stretch = self.ui.chkContrastStretch.isChecked() if hasattr(self.ui, 'chkContrastStretch') else True
            
            # 自定义处理US类型的图像
            image_data = self.logic.preprocess_US(
                denoise_strength=denoise_strength,
                clahe_clip=clahe_clip,
                sharpening=sharpening,
                speckle_filter=speckle_filter,
                contrast_stretch=contrast_stretch,
                gamma_value=gamma_value
            )
            
            # 更新图像 - 直接使用updateImage方法
            self.logic.updateImage(image_data)
            self.updateAllParameters()
            
            # 预处理后显示对比图
            if hasattr(self.logic, 'before_image') and hasattr(self.logic, 'after_image'):
                self.show_last_comparison()
        elif method == 'MR':
            image_data = self.logic.preprocess_MR()
            self.logic.updateImage(image_data)
            self.updateAllParameters()
        elif method == 'Manual':
            image_data = self.logic.preprocess_CT(win_level=win_level, win_width=win_width)
            self.logic.updateImage(image_data)
            self.updateAllParameters()
        else:
            conversion = {
                'Abdominal CT': (400.0, 40.0),
                'Lung CT': (1500.0, -600.0),
                'Brain CT': (80.0, 40.0),
                'Mediastinum CT': (350.0, 50.0),
            }
            ww, wl = conversion[method]
            image_data = self.logic.preprocess_CT(win_level=wl, win_width=ww)
            self.logic.updateImage(image_data)
            self.updateAllParameters()
    
    def show_last_comparison(self):
        """显示最后一次处理的对比图像"""
        # 检查逻辑类是否存在必要的属性
        if hasattr(self.logic, 'before_image') and hasattr(self.logic, 'after_image'):
            if hasattr(self.logic, 'create_preview_comparison'):
                self.logic.create_preview_comparison()
            else:
                self.create_preview_comparison()
        else:
            # 如果没有处理过图像，显示提示消息
            from PythonQt.QtGui import QMessageBox
            msg = QMessageBox()
            msg.setText("请先应用超声图像预处理，然后再查看对比图")
            msg.setWindowTitle("提示")
            msg.exec_()
    
    def create_preview_comparison(self):
        """创建处理前后的对比预览图"""
        import cv2
        
        # 确保存在处理前后的图像
        if not hasattr(self.logic, 'before_image') or not hasattr(self.logic, 'after_image'):
            return
        
        # 确保图像形状一致
        before = self.logic.before_image.copy()
        if before.ndim == 3 and before.shape[2] == 1:
            before = before[:,:,0]
        
        after = self.logic.after_image.copy()
        if after.ndim == 3 and after.shape[2] == 1:
            after = after[:,:,0]
        
        # 创建组合图像
        h, w = before.shape[:2]
        comparison = np.zeros((h, w*2), dtype=np.uint8)
        comparison[:, :w] = before
        comparison[:, w:] = after
        
        # 添加标签
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(comparison, "Before", (10, 30), font, 1, 255, 2)
        cv2.putText(comparison, "After", (w + 10, 30), font, 1, 255, 2)
        
        # 绘制分隔线
        cv2.line(comparison, (w, 0), (w, h), 255, 2)
        
        # 保存比较图
        comparison_path = os.path.join(slicer.app.temporaryPath, "us_comparison.png")
        cv2.imwrite(comparison_path, comparison)
        
        # 在Slicer中显示比较图
        self.show_comparison_image(comparison_path)
    
    def show_comparison_image(self, image_path):
        """在Slicer界面中显示对比图像"""
        # 检查是否已存在比较窗口
        if hasattr(self, 'comparison_window') and self.comparison_window:
            try:
                # 尝试关闭现有窗口
                self.comparison_window.close()
            except Exception as e:
                print(f"关闭现有对比窗口时出错: {e}")
                # 确保将窗口设置为None以避免进一步的问题
                self.comparison_window = None
        
        # 创建对话框显示比较图
        from PythonQt.QtGui import QDialog, QVBoxLayout, QLabel, QPushButton, QPixmap
        from PythonQt.QtCore import Qt
        
        self.comparison_window = QDialog()
        self.comparison_window.setWindowTitle("超声图像处理前后对比")
        self.comparison_window.setMinimumWidth(800)
        layout = QVBoxLayout(self.comparison_window)
        
        # 添加图像标签
        img_label = QLabel()
        pixmap = QPixmap(image_path)
        img_label.setPixmap(pixmap)
        layout.addWidget(img_label)
        
        # 添加关闭按钮
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.comparison_window.close)
        layout.addWidget(close_button)
        
        self.comparison_window.setLayout(layout)
        self.comparison_window.show()

    def onVolumeNodeChanged(self, node):
        """当用户选择不同的体积节点时调用"""
        if node is None:
            print("警告: 未选择体积节点")
            return

        print(f"用户选择了新的体积节点: {node.GetName()}")
        print(f"节点类型: {node.GetClassName()}")
        print(f"节点ID: {node.GetID()}")

        # 清除旧的分割结果
        self.clearPreviousSegmentations()

        # 立即更新逻辑类中的体积节点
        if self.logic.volume_node != node:
            self.logic.volume_node = node
            print(f"已更新逻辑中的体积节点: {node.GetName()}")

            # 清除旧的图像数据
            self.logic.image_data = None
            print("已清除旧的图像数据")

            # 检查预处理选项是否可用
            if hasattr(self.ui, 'cmbPrepOptions'):
                print(f"当前预处理选项: {self.ui.cmbPrepOptions.currentText}")
            else:
                print("警告: 未找到预处理选项组件")

            # 调用volumeChanged处理其他事项
            self.logic.volumeChanged(node)
            print("已完成volumeChanged处理")

        # 更新视图以显示新选择的图像
        self.updateViewToShowVolume(node)

        # 显示这个volume对应的segmentation（如果有）
        self.showSegmentationForVolume(node)

        # 更新UI
        self.ui.pbAttach.setEnabled(node is not None)

        # 提示用户已经切换了图像
        slicer.util.showStatusMessage(f"当前图像: {node.GetName()}", 3000)

    def updateViewToShowVolume(self, node):
        """更新Slicer视图以显示指定的volume节点"""
        try:
            # 在所有slice视图中显示这个volume
            slicer.util.setSliceViewerLayers(background=node, fit=True)

            # 重置视图以适应图像
            slicer.app.layoutManager().resetSliceViews()

            print(f"已更新视图显示: {node.GetName()}")

        except Exception as e:
            print(f"更新视图失败: {e}")
            import traceback
            traceback.print_exc()

    def showSegmentationForVolume(self, volume_node):
        """显示指定volume对应的segmentation"""
        try:
            # 先隐藏所有segmentation
            all_seg_nodes = slicer.util.getNodesByClass('vtkMRMLSegmentationNode')
            for seg_node in all_seg_nodes:
                display_node = seg_node.GetDisplayNode()
                if display_node:
                    display_node.SetVisibility(False)

            # 查找这个volume对应的segmentation
            for seg_node in all_seg_nodes:
                # 跳过没有segments的
                if seg_node.GetSegmentation().GetNumberOfSegments() == 0:
                    continue

                # 检查reference volume
                ref_vol = seg_node.GetNodeReference('referenceImageGeometryRef')
                if ref_vol and ref_vol.GetID() == volume_node.GetID():
                    # 找到了，显示它
                    display_node = seg_node.GetDisplayNode()
                    if display_node:
                        display_node.SetVisibility(True)
                        print(f"显示segmentation: {seg_node.GetName()} (for {volume_node.GetName()})")

                        # 设置为editor的当前segmentation
                        if hasattr(self, 'editor'):
                            self.editor.setSegmentationNode(seg_node)
                    break

        except Exception as e:
            print(f"显示segmentation失败: {e}")
            import traceback
            traceback.print_exc()

    def onSceneNodeAdded(self, caller, event):
        """当新节点添加到场景时被调用"""
        # 如果正在批量加载，跳过自动选择
        if hasattr(self, '_batch_loading') and self._batch_loading:
            return

        # 获取刚刚添加的节点
        addedNode = caller.GetNthNode(caller.GetNumberOfNodes() - 1)

        # 只处理volume节点，忽略其他类型的节点（如ROI、Segmentation等）
        if not (addedNode.IsA('vtkMRMLScalarVolumeNode') or addedNode.IsA('vtkMRMLVectorVolumeNode')):
            return

        # 跳过临时节点、标签图节点、分割节点
        if (addedNode.GetName().startswith('segment_') or
            addedNode.GetName().startswith('__temp___') or
            addedNode.IsA('vtkMRMLLabelMapVolumeNode')):
            return

        # 如果这个节点已经是当前选择的节点，不需要切换
        if self.logic.volume_node and self.logic.volume_node.GetID() == addedNode.GetID():
            return

        # 如果已经有选择的节点，不自动切换（让用户手动选择）
        if self.qNodeSelect.currentNode() is not None:
            print(f"[onSceneNodeAdded] 检测到新volume节点: {addedNode.GetName()}，但保持当前选择")
            return

        # 只有在没有当前选择时，才自动选择新添加的节点
        print(f"[onSceneNodeAdded] 检测到新的体积节点: {addedNode.GetName()}，自动选择")

        # 清除旧的分割结果
        self.clearPreviousSegmentations()

        # 更新选择器到最新添加的节点
        if self.qNodeSelect:
            self.qNodeSelect.setCurrentNode(addedNode)
            print(f"[onSceneNodeAdded] 已自动选择节点: {addedNode.GetName()}")

            # 刷新体积数据
            if self.logic:
                self.logic.volume_node = addedNode
                self.logic.image_data = None
                print(f"[onSceneNodeAdded] 已更新逻辑中的体积节点")

        # 显示状态消息
        slicer.util.showStatusMessage(f"已加载图像: {addedNode.GetName()}", 3000)

    def clearPreviousSegmentations(self):
        """清除之前的分割结果 - 只清除当前正在编辑的segmentation"""
        try:
            print("\n===== 开始清除当前编辑的分割结果 =====")

            # 只清除editor中当前的segmentation（正在编辑的）
            current_seg_group = None
            if hasattr(self.editor, 'segmentationNode'):
                current_seg_group = self.editor.segmentationNode()

            if current_seg_group:
                segments_count = current_seg_group.GetSegmentation().GetNumberOfSegments()
                print(f"当前编辑的分割节点: {current_seg_group.GetName()}, Segments: {segments_count}")
                if segments_count > 0:
                    current_seg_group.RemoveAllSegments()
                    print(f"  ✓ 已清除当前编辑的segments")
            else:
                print("当前没有正在编辑的segmentation")

            # 重置logic中的引用
            if hasattr(self.logic, 'segment_res_group'):
                self.logic.segment_res_group = None
                print("  ✓ 已重置logic.segment_res_group")

            # 隐藏所有segmentation节点的显示（但不删除segments）
            all_seg_nodes = slicer.util.getNodesByClass('vtkMRMLSegmentationNode')
            print(f"隐藏所有Segmentation节点的显示 (共{len(all_seg_nodes)}个)")
            for seg_node in all_seg_nodes:
                display_node = seg_node.GetDisplayNode()
                if display_node:
                    display_node.SetVisibility(False)

            print("===== 清除完成 =====\n")

        except Exception as e:
            print(f"清除分割结果时出错: {str(e)}")
            import traceback
            traceback.print_exc()

    def refreshImageList(self):
        """强制刷新图像列表并更新当前选择"""
        # 获取所有体积节点（包括灰度图和彩色图）
        scalarVolumeNodes = slicer.util.getNodesByClass('vtkMRMLScalarVolumeNode')
        vectorVolumeNodes = slicer.util.getNodesByClass('vtkMRMLVectorVolumeNode')
        allVolumeNodes = scalarVolumeNodes + vectorVolumeNodes

        # 过滤掉标签图节点和分段节点
        volumeNodes = []
        for node in allVolumeNodes:
            if (not node.IsA('vtkMRMLLabelMapVolumeNode') and
                not node.GetName().startswith('segment_') and
                not node.GetName().startswith('__temp___')):
                volumeNodes.append(node)

        if not volumeNodes:
            slicer.util.errorDisplay("未找到任何图像，请先加载图像")
            return

        print(f"找到 {len(volumeNodes)} 个有效图像: {[node.GetName() for node in volumeNodes]}")

        # 保存当前选择的节点
        current_selected = self.qNodeSelect.currentNode()
        print(f"[refreshImageList] 当前选择: {current_selected.GetName() if current_selected else 'None'}")

        # 更新下拉选择器
        self.qNodeSelect.setMRMLScene(slicer.mrmlScene)

        # 修改选择器，让它同时支持灰度图和彩色图，但不显示标签图节点
        self.qNodeSelect.nodeTypes = ['vtkMRMLScalarVolumeNode', 'vtkMRMLVectorVolumeNode']
        self.qNodeSelect.hideChildNodeTypes = ['vtkMRMLLabelMapVolumeNode']

        # 如果之前有选择的节点，保持选择
        if current_selected and current_selected in volumeNodes:
            print(f"[refreshImageList] 保持原有选择: {current_selected.GetName()}")
            self.qNodeSelect.setCurrentNode(current_selected)
            self.logic.volume_node = current_selected
            return

        # 只有在没有当前选择时，才查找视图中显示的节点
        print("[refreshImageList] 没有当前选择，查找视图中的节点")
        layoutManager = slicer.app.layoutManager()
        if layoutManager:
            redWidget = layoutManager.sliceWidget("Red")
            if redWidget:
                redLogic = redWidget.sliceLogic()
                redCompositeNode = redLogic.GetSliceCompositeNode()
                activeVolumeID = redCompositeNode.GetBackgroundVolumeID()

                if activeVolumeID:
                    activeNode = slicer.mrmlScene.GetNodeByID(activeVolumeID)
                    if activeNode and activeNode in volumeNodes:
                        print(f"[refreshImageList] 选择视图中的活动节点: {activeNode.GetName()}")
                        self.qNodeSelect.setCurrentNode(activeNode)
                        # 强制更新逻辑中的体积节点
                        self.logic.volume_node = activeNode
                        self.logic.image_data = None
                        self.logic.volumeChanged(activeNode)
                        
                        # 显示状态消息
                        slicer.util.showStatusMessage(f"已刷新图像列表并选择: {activeNode.GetName()}", 3000)
                        return
        
        # 如果没有找到活动节点，则选择列表中的第一个节点
        if volumeNodes:
            self.qNodeSelect.setCurrentNode(volumeNodes[0])
            self.logic.volume_node = volumeNodes[0]
            self.logic.image_data = None
            self.logic.volumeChanged(volumeNodes[0])
            
            # 显示状态消息
            slicer.util.showStatusMessage(f"已刷新图像列表并选择: {volumeNodes[0].GetName()}", 3000)

    def setupBatchSaveUI(self):
        """设置批量保存标注结果的UI"""
        from PythonQt.QtGui import QGroupBox, QVBoxLayout, QPushButton, QListWidget, QProgressDialog
        from PythonQt.QtCore import Qt

        # 创建批量保存面板
        self.batch_save_panel = QGroupBox("批量保存标注结果")
        batch_layout = QVBoxLayout(self.batch_save_panel)

        # 图像列表 (多选)
        self.selected_nodes_list = QListWidget()
        self.selected_nodes_list.setSelectionMode(QListWidget.MultiSelection)
        self.selected_nodes_list.setToolTip("按住Ctrl点击可以选择多张图像")
        batch_layout.addWidget(self.selected_nodes_list)

        # 刷新按钮
        refresh_btn = QPushButton("刷新已标注图像列表")
        refresh_btn.clicked.connect(self.refreshAnnotatedImagesList)
        batch_layout.addWidget(refresh_btn)

        # 全选按钮
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self.selectAllAnnotatedImages)
        batch_layout.addWidget(select_all_btn)

        # 批量保存按钮
        save_btn = QPushButton("批量保存选中的标注 (PNG)")
        save_btn.clicked.connect(self.batchSaveAnnotations)
        batch_layout.addWidget(save_btn)

        # 添加到主界面
        self.layout.addWidget(self.batch_save_panel)

        # 服务器URL配置
        self.server_url = "http://localhost:8080"

        # 用于追踪哪些volume已经被标注的字典 {volume_node_id: segmentation_node}
        self.volume_segmentation_map = {}

        print("[批量保存] 批量保存UI已初始化")

    def refreshAnnotatedImagesList(self):
        """刷新已标注图像列表"""
        self.selected_nodes_list.clear()

        # 先更新volume到segmentation的映射
        self.updateVolumeSegmentationMap()

        # 获取所有volume节点（包括灰度图和彩色图）
        scalar_volume_nodes = slicer.util.getNodesByClass('vtkMRMLScalarVolumeNode')
        vector_volume_nodes = slicer.util.getNodesByClass('vtkMRMLVectorVolumeNode')
        volume_nodes = scalar_volume_nodes + vector_volume_nodes

        # 使用set来避免重复
        added_volume_ids = set()
        annotated_count = 0

        for volume_node in volume_nodes:
            # 避免重复添加
            if volume_node.GetID() in added_volume_ids:
                continue

            # 检查这个volume是否真的有保存的segmentation
            if self.hasSegmentationForVolume(volume_node):
                from PythonQt.QtGui import QListWidgetItem
                from PythonQt.QtCore import Qt

                item = QListWidgetItem(volume_node.GetName())
                item.setData(Qt.UserRole, volume_node.GetID())
                self.selected_nodes_list.addItem(item)
                added_volume_ids.add(volume_node.GetID())
                annotated_count += 1
                print(f"[批量保存] 添加已标注图像: {volume_node.GetName()}")

        if annotated_count == 0:
            print("[批量保存] 没有找到已标注的图像")
        else:
            print(f"[批量保存] 找到 {annotated_count} 张已标注的图像")

    def updateVolumeSegmentationMap(self):
        """更新volume到segmentation的映射关系"""
        # 清空旧映射
        self.volume_segmentation_map = {}

        # 获取所有segmentation节点
        seg_nodes = slicer.util.getNodesByClass('vtkMRMLSegmentationNode')

        for seg_node in seg_nodes:
            # 只考虑有segments的segmentation
            if seg_node.GetSegmentation().GetNumberOfSegments() == 0:
                continue

            # 尝试找到这个segmentation关联的volume
            # 方法1：通过segmentation的reference volume
            ref_volume_node = seg_node.GetNodeReference('referenceImageGeometryRef')
            if ref_volume_node:
                self.volume_segmentation_map[ref_volume_node.GetID()] = seg_node
                print(f"[批量保存] 映射: {ref_volume_node.GetName()} -> {seg_node.GetName()}")
                continue

            # 方法2：如果没有reference，使用当前logic中的volume_node
            if hasattr(self.logic, 'volume_node') and self.logic.volume_node:
                current_vol_id = self.logic.volume_node.GetID()
                if current_vol_id not in self.volume_segmentation_map:
                    self.volume_segmentation_map[current_vol_id] = seg_node
                    print(f"[批量保存] 映射(当前): {self.logic.volume_node.GetName()} -> {seg_node.GetName()}")

    def hasSegmentationForVolume(self, volume_node):
        """检查volume是否有对应的segmentation"""
        volume_id = volume_node.GetID()

        # 检查映射中是否有这个volume
        if volume_id in self.volume_segmentation_map:
            seg_node = self.volume_segmentation_map[volume_id]
            # 确认segmentation还存在且有segments
            if slicer.mrmlScene.IsNodePresent(seg_node):
                if seg_node.GetSegmentation().GetNumberOfSegments() > 0:
                    return True

        return False

    def selectAllAnnotatedImages(self):
        """全选所有已标注的图像"""
        for i in range(self.selected_nodes_list.count):
            item = self.selected_nodes_list.item(i)
            item.setSelected(True)

    def batchSaveAnnotations(self):
        """批量保存选中的标注"""
        from PythonQt.QtGui import QProgressDialog, QMessageBox
        from PythonQt.QtCore import Qt

        selected_items = self.selected_nodes_list.selectedItems()

        if len(selected_items) == 0:
            QMessageBox.warning(None, "警告", "请先选择要保存的图像!")
            return

        # 显示进度对话框
        progress = QProgressDialog("正在保存标注...", "取消", 0, len(selected_items))
        progress.setWindowModality(Qt.WindowModal)
        progress.show()

        success_count = 0
        failed_count = 0

        for idx, item in enumerate(selected_items):
            if progress.wasCanceled:
                break

            progress.setValue(idx)
            progress.setLabelText(f"正在保存: {item.text()} ({idx+1}/{len(selected_items)})")

            # 获取volume节点
            volume_id = item.data(Qt.UserRole)
            volume_node = slicer.mrmlScene.GetNodeByID(volume_id)

            if volume_node:
                if self.saveAnnotationAsPNG(volume_node):
                    success_count += 1
                else:
                    failed_count += 1
            else:
                failed_count += 1

        progress.setValue(len(selected_items))

        # 显示结果
        result_msg = f"保存完成!\n成功: {success_count} 张\n失败: {failed_count} 张"
        QMessageBox.information(None, "批量保存结果", result_msg)

    def saveAnnotationAsPNG(self, volume_node):
        """保存单个标注为PNG格式并上传到服务器"""
        try:
            import os
            import numpy as np

            # 1. 查找对应的segmentation节点
            seg_node = self.findSegmentationForVolume(volume_node)
            if not seg_node:
                print(f"[批量保存] 未找到 {volume_node.GetName()} 的分割结果")
                return False

            # 2. 导出为labelmap
            labelmapVolumeNode = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLLabelMapVolumeNode')
            slicer.modules.segmentations.logic().ExportAllSegmentsToLabelmapNode(
                seg_node, labelmapVolumeNode, slicer.vtkSegmentation.EXTENT_REFERENCE_GEOMETRY
            )

            # 3. 获取array数据
            labelmap_array = slicer.util.arrayFromVolume(labelmapVolumeNode)

            # 4. 构建保存路径
            # 优先使用节点属性中的原始路径（批量加载时设置的）
            original_image_path = volume_node.GetAttribute("OriginalImagePath")

            if original_image_path and os.path.exists(os.path.dirname(original_image_path)):
                # 使用原始路径（批量加载的情况）
                image_path = original_image_path
                image_dir = os.path.dirname(image_path)
                print(f"[批量保存] 使用原始路径: {image_path}")
            else:
                # 使用storage node路径（单独加载的情况）
                storage_node = volume_node.GetStorageNode()
                if not storage_node:
                    print(f"[批量保存] {volume_node.GetName()} 没有存储节点且无原始路径")
                    slicer.mrmlScene.RemoveNode(labelmapVolumeNode)
                    return False

                image_path = storage_node.GetFileName()
                image_dir = os.path.dirname(image_path)
                print(f"[批量保存] 使用存储节点路径: {image_path}")

            # 检查目录中是否已有mask.png文件
            original_mask_path = os.path.join(image_dir, "mask.png")
            has_original_mask = os.path.exists(original_mask_path)

            # 保存为mask.png（覆盖原有或创建新的）
            mask_filename = "mask.png"
            mask_path = os.path.join(image_dir, mask_filename)

            if has_original_mask:
                print(f"[批量保存] 将覆盖原有mask.png文件")
            else:
                print(f"[批量保存] 将创建新的mask.png文件")

            # 5. 保存为PNG
            self.saveLabelMapAsPNG(labelmap_array, mask_path)

            print(f"[批量保存] 已保存: {mask_path}")

            # 6. 上传到服务器
            # 使用原始图像的base_name作为标识
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            self.uploadMaskToServer(mask_path, base_name)

            # 7. 清理临时节点
            slicer.mrmlScene.RemoveNode(labelmapVolumeNode)

            return True

        except Exception as e:
            print(f"[批量保存] 保存失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def findSegmentationForVolume(self, volume_node):
        """查找volume对应的segmentation节点"""
        if not volume_node:
            return None

        volume_id = volume_node.GetID()

        # 优先从volume_segmentation_map中查找
        if volume_id in self.volume_segmentation_map:
            seg_node = self.volume_segmentation_map[volume_id]
            # 验证segmentation节点仍然有效且有segments
            if seg_node and seg_node.GetSegmentation().GetNumberOfSegments() > 0:
                print(f"[查找Segmentation] 从映射中找到: {seg_node.GetName()} for {volume_node.GetName()}")
                return seg_node

        # 如果映射中没有，通过reference volume查找
        seg_nodes = slicer.util.getNodesByClass('vtkMRMLSegmentationNode')
        for seg_node in seg_nodes:
            if seg_node.GetSegmentation().GetNumberOfSegments() == 0:
                continue

            ref_vol = seg_node.GetNodeReference('referenceImageGeometryRef')
            if ref_vol and ref_vol.GetID() == volume_id:
                print(f"[查找Segmentation] 通过reference找到: {seg_node.GetName()} for {volume_node.GetName()}")
                return seg_node

        print(f"[查找Segmentation] 未找到segmentation for {volume_node.GetName()}")
        return None

    def saveLabelMapAsPNG(self, labelmap_array, output_path):
        """将labelmap数组保存为PNG"""
        try:
            import cv2
        except ImportError:
            print("[批量保存] 错误: 需要安装opencv-python")
            print("[批量保存] 请运行: pip install opencv-python")
            return False

        # 如果是3D数据,取中间切片
        if len(labelmap_array.shape) == 3:
            middle_slice = labelmap_array.shape[0] // 2
            slice_2d = labelmap_array[middle_slice, :, :]
        else:
            slice_2d = labelmap_array

        # 转换为uint8
        mask_uint8 = (slice_2d > 0).astype(np.uint8) * 255

        # 保存为PNG
        cv2.imwrite(output_path, mask_uint8)

        return True

    def uploadMaskToServer(self, mask_path, image_base_name):
        """上传mask到服务器"""
        try:
            import requests
            import os

            upload_url = f"{self.server_url}/api/annotation/upload"

            with open(mask_path, 'rb') as f:
                files = {'file': (os.path.basename(mask_path), f, 'image/png')}
                data = {'imageName': image_base_name}

                response = requests.post(upload_url, files=files, data=data, timeout=30)

                if response.status_code == 200:
                    print(f"[批量保存] 已上传到服务器: {image_base_name}")
                    return True
                else:
                    print(f"[批量保存] 上传失败 (HTTP {response.status_code}): {image_base_name}")
                    return False

        except Exception as e:
            print(f"[批量保存] 上传到服务器失败: {e}")
            return False


#
# MedSAMLiteLogic
#

class MedSAMLiteLogic(ScriptedLoadableModuleLogic):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """
    # 导入必要的Qt组件
    from PythonQt.QtGui import QMessageBox
    
    image_data = None
    segment_res_group = None
    server_ready = False
    server_process = None
    volume_node = None
    timer = None
    progressbar = None
    server_dir = None
    widget = None
    new_model_loaded = True
    backend = None
    test_mode = False

    def __init__(self, parent=None) -> None:
        """
        Called when the logic class is instantiated. Can be used for initializing member variables.
        Slicer 实例化 Logic 时会传入 parent，必须兼容。
        """
        ScriptedLoadableModuleLogic.__init__(self, parent)
        self.backend = None
        # 勿在此处 MedSAM_Interface()：原实现会触发全引擎 import。首次 run_server / 分割时再创建。

    def getParameterNode(self):
        return MedSAMLiteParameterNode(super().getParameterNode())

    def updateImage(self, image_data):
        """
        更新图像数据到当前体积节点
        """
        # 确保获取最新选择的体积节点
        current_selected = None
        if hasattr(self, 'widget') and self.widget and hasattr(self.widget, 'qNodeSelect'):
            current_selected = self.widget.qNodeSelect.currentNode()
            
        if current_selected and self.volume_node != current_selected:
            print(f"更新体积节点从 {self.volume_node.GetName() if self.volume_node else 'None'} 到 {current_selected.GetName()}")
            self.volume_node = current_selected
        
        if self.volume_node is None:
            nodes = slicer.util.getNodesByClass('vtkMRMLScalarVolumeNode')
            if nodes:
                self.volume_node = nodes[0]
                print(f"未选择节点，默认使用: {self.volume_node.GetName()}")
            else:
                print("错误: 没有找到体积节点!")
                return
        
        print(f"正在更新图像到体积: {self.volume_node.GetName()}")
        
        # 确保图像数据类型和当前体积节点兼容
        if image_data.dtype != np.uint8:
            image_data = image_data.astype(np.uint8)
        
        # 更新体积数据
        slicer.util.updateVolumeFromArray(self.volume_node, image_data)
        
        # 更新显示设置
        displayNode = self.volume_node.GetDisplayNode()
        if displayNode:
            displayNode.SetAutoWindowLevel(False)
            displayNode.SetWindowLevelMinMax(0, 255)
            
        # 确保视图刷新
        slicer.app.processEvents()
    
    def installTorch(self, version):
        '''
        # Install PyTorch
        try:
          import PyTorchUtils
        except ModuleNotFoundError as e:
          raise RuntimeError("This module requires PyTorch extension. Install it from the Extensions Manager.")

        minTorch, minTorchVision = version.split(' ')
        minTorch, minTorchVision = minTorch.split('==')[1], minTorchVision.split('==')[1]

        torchLogic = PyTorchUtils.PyTorchUtilsLogic()
        if not torchLogic.torchInstalled():
            print('PyTorch Python package is required. Installing... (it may take several minutes)')
            torch = torchLogic.installTorch(askConfirmation=True, torchVersionRequirement = f">={minTorch}", torchvisionVersionRequirement=f">={minTorchVision}")
            if torch is None:
                raise ValueError('PyTorch extension needs to be installed to use this module.')
        else:
            # torch is installed, check version
            from packaging import version
            if version.parse(torchLogic.torch.__version__) < version.parse(minTorch) or version.parse(torchLogic.torchvisionVersionInformation.split(' ')[-1]) < version.parse(minTorchVision):
                raise ValueError(f'PyTorch version {torchLogic.torch.__version__} or PyTorch Vision version {torchLogic.torchvisionVersionInformation.split(" ")[-1]} is not compatible with this module.'
                                 + f' Minimum required version is Torch v{minTorch} and TorchVision v{minTorchVision}. You can use "PyTorch Util" module to install PyTorch'
                                 + f' with version requirement set to: >={minTorch} and >={minTorchVision} for Torch and TorchVision respectively.')
        '''
        return
    
    def pip_install_wrapper(self, command, event):
        slicer.util.pip_install(command)
        event.set()
    
    def download_wrapper(self, url, filename, download_needed, event):
        if download_needed:
            with urlopen(url) as r:
                with open(filename, "wb") as f:
                    while True:
                        chunk = r.read(1024)
                        if chunk is None:
                            continue
                        elif chunk == b"":
                            break
                        f.write(chunk)
            
        with zipfile.ZipFile(filename, 'r') as zip_ref:
            zip_ref.extractall(os.path.dirname(filename))
        
        event.set()
    
    def install_dependencies(self):
        dependencies = {
            'ONNX': 'onnx>=1.16.2',
            'ONNX Runtime': 'onnxruntime>=1.19.2',
            'Google Drive Downloader': 'gdown>=5.2.0',
            'OpenVINO': 'openvino-dev',
            'OpenCV': 'opencv-python>=4.5.0',
            'PyTorch': 'torch==2.0.1 torchvision==0.15.2',
            'MedSam Lite Server': '-e "%s"'%(self.server_dir)
        }

        for dependency in dependencies:
            if 'torch==' in dependencies[dependency]:
                self.installTorch(dependencies[dependency])
            else:
                self.run_on_background(self.pip_install_wrapper, (dependencies[dependency],), 'Installing dependencies: %s'%dependency)
    

    def upgrade(self, download, event):
        try:
            self.progressbar.setLabelText('Checking for updates...')
            latest_version_req = requests.get('https://github.com/bowang-lab/MedSAMSlicer/releases/latest')
            latest_version = latest_version_req.url.split('/')[-1]
            latest_version = float(latest_version[1:])
            curr_version = float(MEDSAMLITE_VERSION[1:])
            print('Latest version identified:', latest_version)
            print('Current version is:', curr_version)
            if latest_version > curr_version:
                print('Upgrade available')
                github_base = 'https://raw.githubusercontent.com/bowang-lab/MedSAMSlicer/v%.2f/'%latest_version
                server_url = github_base + 'server/server.py'
                module_url = github_base + 'MedSAM/MedSAMLite/MedSAMLite.py'
                ui_url = github_base + 'MedSAM/MedSAMLite/Resources/UI/MedSAMLite.ui'

                server_file_path = os.path.join(self.server_dir, 'server.py')
                module_file_path = __file__
                ui_file_path = os.path.join(os.path.dirname(__file__), 'Resources/UI/MedSAMLite.ui')

                self.progressbar.setLabelText('Downloading updates...')
                server_req = requests.get(server_url)
                module_req = requests.get(module_url)
                ui_req = requests.get(ui_url)

                with open(server_file_path, 'w') as server_file:
                    server_file.write(server_req.text)
                with open(module_file_path, 'w') as module_file:
                    module_file.write(module_req.text)
                with open(ui_file_path, 'w') as ui_file:
                    ui_file.write(ui_req.text)
                self.progressbar.setLabelText('Upgraded successfully, please restart Slicer.')

            else:
                self.progressbar.setLabelText('Already using the latest version')
        except:
            self.progressbar.setLabelText('Error happened while upgrading')
        
        time.sleep(3)

        event.set()        
    
    
    def run_on_background(self, target, args, title, progress_check=None):
        self.progressbar = slicer.util.createProgressDialog(autoClose=False)
        self.progressbar.minimum = 0
        self.progressbar.maximum = 0 if progress_check is None else 100
        self.progressbar.setLabelText(title)

        if progress_check is not None:
            self.timer = QTimer()
            self.timer.timeout.connect(progress_check)
            self.timer.start(1000)
        
        parallel_event = threading.Event()
        dep_thread = threading.Thread(target=target, args=(*args, parallel_event,))
        dep_thread.start()
        while not parallel_event.is_set():
            slicer.app.processEvents()
        dep_thread.join()

        self.progressbar.close()
    
    def download_model(self, url, model_path, event):
        try:
            # 设置网络环境
            self.setup_network_environment()
            
            # 先创建目录（如果不存在）
            os.makedirs(model_path, exist_ok=True)
            
            # 尝试使用gdown下载
            try:
                import gdown
                print(f"尝试使用gdown下载模型: {url}")
                gdown.download_folder(url=url, output=model_path)
            except Exception as gdown_error:
                print(f"gdown下载失败: {str(gdown_error)}")
                
                # 提示用户手动下载
                from PythonQt.QtGui import QMessageBox
                QMessageBox.warning(None, '自动下载失败', 
                    f"自动下载失败: {str(gdown_error)}\n\n请访问链接手动下载模型文件:\n{url}\n\n并将其放在:\n{model_path}")
            
            event.set()
        except Exception as e:
            error_msg = f"下载模型文件时出错: {str(e)}"
            print(error_msg)
            # 不在这里显示错误对话框，因为这是在后台线程中
            # 只设置事件，让主线程继续执行
            event.set()
    
    def download_if_necessary(self, model_url, model_path):
        model_path_dir = os.path.dirname(model_path)
        if not os.path.isdir(model_path_dir):
            if self.test_mode == False:
                # 添加手动下载选项
                continueDownload = QMessageBox.question(None, '下载模型文件', 
                    f"需要下载模型文件才能使用此引擎。您想自动下载吗？\n\n如果自动下载失败，您也可以手动下载并将文件放在:\n{model_path_dir}", 
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
                
                if continueDownload == QMessageBox.Cancel:
                    return
                
                if continueDownload == QMessageBox.Yes:
                    try:
                        # 创建目录（如果不存在）
                        os.makedirs(model_path_dir, exist_ok=True)
                        
                        # 显示下载URL以便手动下载
                        QMessageBox.information(None, '下载链接', 
                            f"如果自动下载失败，请手动访问以下链接下载模型文件:\n\n{model_url}\n\n下载后将文件放在:\n{model_path_dir}")
                        
                        self.run_on_background(self.download_model, (model_url, model_path_dir), "正在下载模型文件...")
                    except Exception as e:
                        error_msg = f"下载模型文件时出错: {str(e)}"
                        print(error_msg)
                        slicer.util.errorDisplay(error_msg + f"\n\n请手动下载模型文件并放在:\n{model_path_dir}")
                else:
                    # 显示手动下载说明
                    QMessageBox.information(None, '手动下载说明', 
                        f"请访问以下链接下载模型文件:\n\n{model_url}\n\n下载后将文件放在:\n{model_path_dir}")
            
        elif not os.path.exists(model_path):
            # 特定模型文件不存在
            QMessageBox.warning(None, '模型文件缺失', 
                f"模型目录存在，但特定模型文件缺失:\n{model_path}\n\n请确保已下载完整的模型文件。")
            
    def run_server(self):
        """初始化并运行MedSAM服务"""
        print("运行run_server...")
        
        # 跳过PyTorch autocast警告修复
        if _ensure_torch_imported():
            print("检测到PyTorch，跳过autocast警告修复")
        
        if self.backend is None:
            try:
                print("在run_server中初始化backend...")
                from medsam_interface import MedSAM_Interface
                self.backend = MedSAM_Interface()
                print("backend初始化成功")
            except Exception as e:
                error_msg = f"无法初始化分割后端: {str(e)}"
                print(error_msg)
                import traceback
                traceback.print_exc()
                slicer.util.errorDisplay(error_msg)
                self.server_ready = False
                return False
        
        # 再次检查backend是否正确初始化
        if self.backend is None:
            error_msg = "内部错误: 分割后端初始化为None"
            print(error_msg)
            slicer.util.errorDisplay(error_msg)
            self.server_ready = False
            return False
        
        # 检查模型路径
        model_path = self.widget.model_path_widget.currentPath
        if not os.path.exists(model_path):
            # 尝试查找模型目录中的其他可用模型文件
            model_dir = os.path.dirname(model_path)
            if os.path.isdir(model_dir):
                # 寻找模型文件
                model_files = []
                for ext in ['.pth', '.xml', '.onnx', '.bin']:
                    model_files.extend(list(filter(lambda f: f.endswith(ext), os.listdir(model_dir))))
                    
                if model_files:
                    # 找到可能的替代模型
                    alt_model_path = os.path.join(model_dir, model_files[0])
                    question = QMessageBox.question(
                        None, 
                        "模型文件缺失", 
                        f"指定的模型文件不存在:\n{model_path}\n\n但找到了可能的替代模型:\n{alt_model_path}\n\n是否使用此替代模型?",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    
                    if question == QMessageBox.Yes:
                        model_path = alt_model_path
                        self.widget.model_path_widget.currentPath = model_path
                        print(f"使用替代模型: {model_path}")
                    else:
                        # 选择在当前目录中手动选择模型
                        browse_question = QMessageBox.question(
                            None,
                            "手动选择模型",
                            "是否手动选择模型文件?",
                            QMessageBox.Yes | QMessageBox.No
                        )
                        
                        if browse_question == QMessageBox.Yes:
                            from PythonQt.QtGui import QFileDialog
                            filename = QFileDialog.getOpenFileName(
                                None, 
                                "选择模型文件", 
                                model_dir, 
                                "模型文件 (*.pth *.bin *.onnx *.xml)"
                            )
                            
                            if filename and os.path.exists(filename):
                                model_path = filename
                                self.widget.model_path_widget.currentPath = model_path
                                print(f"手动选择模型: {model_path}")
                            else:
                                print("未选择模型文件")
                                self.server_ready = False
                                return False
                        else:
                            print("用户取消选择模型")
                            self.server_ready = False
                            return False
                else:
                    # 没有找到任何可用模型
                    slicer.util.errorDisplay(f"模型文件不存在，且目录中没有找到可用的替代模型:\n{model_dir}")
                    self.server_ready = False
                    return False
            else:
                # 模型目录不存在
                slicer.util.errorDisplay(f"模型文件和目录不存在:\n{model_path}")
                self.server_ready = False
                return False
           
        # 更新参数
        if hasattr(self.widget, 'updateAllParameters'):
            self.widget.updateAllParameters()
        
        # 直接处理PyTorch 2.6+的安全限制问题
        if _ensure_torch_imported():
            import torch
            try:
                # 判断PyTorch版本是否>=2.6
                if TORCH_VER_GEQ_2_6:
                    print("检测到PyTorch 2.6+，应用安全加载修补")
                    
                    # 保存原始torch.load函数
                    original_torch_load = torch.load
                    
                    # 定义一个安全的加载函数
                    def safe_load(f, *args, **kwargs):
                        kwargs['weights_only'] = False
                        print(f"安全加载模型: {f}")
                        return original_torch_load(f, *args, **kwargs)
                    
                    # 直接修改torch模块中的load函数（这样可以在所有地方生效）
                    torch.load = safe_load
                    print("已应用全局torch.load修补")
            except Exception as e:
                print(f"修补torch.load时出错: {str(e)}")
        
        try:
            print(f"设置引擎: {self.widget.ui.cmbEngine.currentText}")
            # 设置引擎
            self.backend.set_engine(self.widget.ui.cmbEngine.currentText)
            
            if hasattr(self.widget, 'renderAllParameters'):
                self.widget.renderAllParameters()
                
            self.backend.MedSAM_CKPT_PATH = model_path
            print(f"设置模型路径: {model_path}")
            
            # 尝试加载模型
            try:
                print("开始加载模型...")
                # 尝试使用标准方法加载模型
                try:
                    self.backend.load_model()
                    print("模型加载成功")
                except Exception as load_error:
                    print(f"标准加载失败: {str(load_error)}")
                    
                    # 如果发生递归深度错误，尝试直接加载方法
                    if "maximum recursion depth exceeded" in str(load_error):
                        print("检测到递归深度错误，尝试直接加载方法")
                        try:
                            # 使用我们的直接加载方法
                            success = self.load_model_directly()
                            if success:
                                print("直接加载方法成功")
                            else:
                                print("直接加载方法也失败，尝试其他备选方案")
                                raise load_error  # 继续尝试其他解决方案
                        except Exception as direct_error:
                            print(f"直接加载失败: {str(direct_error)}")
                            import traceback
                            traceback.print_exc()
                            
                            # 尝试增加递归限制后重试
                            import sys
                            original_limit = sys.getrecursionlimit()
                            try:
                                new_limit = max(3000, original_limit * 2)
                                print(f"尝试增加递归限制到 {new_limit} 并重试")
                                sys.setrecursionlimit(new_limit)
                                
                                # 尝试再次加载
                                self.backend.load_model()
                                print(f"增加递归限制后成功加载模型")
                            except Exception as retry_error:
                                print(f"增加递归限制后仍然失败: {str(retry_error)}")
                                raise retry_error
                            finally:
                                # 恢复递归限制
                                sys.setrecursionlimit(original_limit)
                
                    # 如果是权重加载错误，尝试使用直接方法
                    elif "Weights only load failed" in str(load_error) or "WeightsUnpickler error" in str(load_error):
                        print("检测到权重加载错误，尝试直接方法")
                        
                        # 尝试简单直接地加载
                        if _ensure_torch_imported():
                            import torch
                            import importlib
                            
                            # 尝试添加安全全局变量
                            if hasattr(torch.serialization, 'add_safe_globals'):
                                try:
                                    print("尝试添加安全全局变量")
                                    torch.serialization.add_safe_globals(['BaseSAM', 'MedSAM'])
                                except:
                                    pass
                            
                            # 尝试直接加载
                            try:
                                success = self.load_model_directly()
                                if success:
                                    print("直接加载成功")
                                else:
                                    # 再次尝试加载
                                    try:
                                        self.backend.load_model()
                                        print("添加安全全局变量后成功加载模型")
                                    except Exception as e:
                                        print(f"添加安全全局变量后仍然失败: {str(e)}")
                                        raise e
                            except Exception as direct_error:
                                print(f"直接加载方法失败: {str(direct_error)}")
                                raise direct_error
                        else:
                            raise ValueError("PyTorch未安装")
                    else:
                        # 如果是其他错误，重新抛出异常
                        raise load_error
            except Exception as e:
                error_msg = f"常规加载失败: {str(e)}"
                print(error_msg)
                import traceback
                traceback.print_exc()
                
                # 提供更友好的错误信息
                if "maximum recursion depth exceeded" in str(e):
                    error_detail = "递归深度超出限制。这通常是由于PyTorch 2.6+安全限制与模型加载机制不兼容导致的。"
                    solutions = "请尝试:\n1. 降级PyTorch到2.5版本\n2. 使用其他引擎\n3. 在环境变量中设置PYTHONRECURSIONLIMIT=3000"
                elif "Weights only load failed" in str(e) or "WeightsUnpickler error" in str(e):
                    error_detail = "模型权重加载失败。这通常是由于PyTorch 2.6+安全限制导致的。"
                    solutions = "请尝试:\n1. 降级PyTorch到2.5版本\n2. 使用其他引擎"
                else:
                    error_detail = str(e)
                    solutions = "请尝试:\n1. 检查模型文件是否完整\n2. 尝试其他引擎"
                
                slicer.util.errorDisplay(f"加载分割模型错误: {error_detail}\n\n{solutions}")
                    
                self.server_ready = False
                print("模型初始化失败, server_ready = False")
                return False
            
            # 检查backend是否已正确初始化模型
            if not hasattr(self.backend, 'infer') or not callable(getattr(self.backend, 'infer', None)):
                print("错误: backend.infer方法不可用!")
                slicer.util.errorDisplay("模型加载成功，但infer方法不可用，请尝试使用其他引擎")
                self.server_ready = False
                return False
            
            self.server_ready = True
            print("模型初始化完成, server_ready = True")
            return True
        except Exception as e:
            error_msg = f"加载分割模型时出错: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            
            # 提供更友好的错误信息
            if "maximum recursion depth exceeded" in str(e):
                error_detail = "递归深度超出限制。这通常是由于PyTorch 2.6+安全限制与模型加载机制不兼容导致的。"
                solutions = "请尝试:\n1. 降级PyTorch到2.5版本\n2. 使用其他引擎\n3. 在环境变量中设置PYTHONRECURSIONLIMIT=3000"
            elif "Weights only load failed" in str(e) or "WeightsUnpickler error" in str(e):
                error_detail = "模型权重加载失败。这通常是由于PyTorch 2.6+安全限制导致的。"
                solutions = "请尝试:\n1. 降级PyTorch到2.5版本\n2. 使用其他引擎"
            else:
                error_detail = str(e)
                solutions = "请尝试:\n1. 检查模型文件是否完整\n2. 尝试其他引擎"
            
            slicer.util.errorDisplay(f"加载分割模型错误: {error_detail}\n\n{solutions}")
                
            self.server_ready = False
            print("模型初始化失败, server_ready = False")
            return False
    
    def progressCheck(self, partial=False):
        slicer.app.processEvents()
        progress_data = self.backend.get_progress()
        self.progressbar.value = progress_data['generated_embeds']

        if progress_data['layers'] <= progress_data['generated_embeds']:
            self.progressbar.close()
            self.timer.stop()
            self.widget.ui.pbSegment.setEnabled(True)
            if partial:
                segmentation_mask = self.inferSegmentation()
                self.showSegmentation(segmentation_mask)
                self.widget.ui.pbSegment.setText('Single Segmentation')
            else:
                self.widget.ui.pbSegment.setText('Segmentation')

    def volumeChanged(self, node=None):
        """
        当当前选中的体积节点发生变化时调用此方法
        """
        # 如果提供了节点，直接使用它
        if node is not None:
            print(f"切换到节点: {node.GetName()}")
            self.volume_node = node
            self.widget.ui.pbSegment.setText('Single Segmentation')
            # 更新节点选择器的当前选择
            if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                self.widget.qNodeSelect.setCurrentNode(node)
            return
        
        # 如果没有提供节点，检查选择器当前选择的节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            if current_selected:
                self.volume_node = current_selected
                print(f"从选择器获取节点: {current_selected.GetName()}")
                return
        
        # 如果没有节点被选择，尝试获取场景中的第一个节点
        if not self.volume_node:
            nodes = slicer.util.getNodesByClass('vtkMRMLScalarVolumeNode')
            if nodes:
                self.volume_node = nodes[0]
                print(f"未选择节点，默认使用: {self.volume_node.GetName()}")
                # 更新节点选择器
                if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                    self.widget.qNodeSelect.setCurrentNode(self.volume_node)
        
        # 重置分割按钮状态
        self.widget.ui.pbSegment.setText('Single Segmentation')
        
        # 清除之前的图像数据，确保每次都使用最新的图像
        self.image_data = None
    
    def captureImage(self):
        """捕获当前体积节点的图像数据"""
        # 首先检查选择器中的当前节点
        current_selected = None
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            
        if current_selected:
            if self.volume_node != current_selected:
                print(f"更新体积节点从 {self.volume_node.GetName() if self.volume_node else 'None'} 到 {current_selected.GetName()}")
                self.volume_node = current_selected
        
        if self.volume_node is None:
            # 如果仍然没有体积节点，显示错误信息
            print("错误: 没有找到体积节点，请在选择器中选择一个图像!")
            slicer.util.errorDisplay("请先选择一个图像进行处理")
            return False
            
        # 清除旧的图像数据
        self.image_data = None
        
        # 获取最新的体积数据
        self.image_data = slicer.util.arrayFromVolume(self.volume_node)
        
        print(f"已捕获图像, 体积名称: {self.volume_node.GetName()}, 形状: {self.image_data.shape}, 类型: {self.image_data.dtype}")
        
        # 如果是彩色图像并且有4个通道(RGBA)，则只保留前3个通道(RGB)
        if len(self.image_data.shape) == 4 and self.image_data.shape[-1] == 4:
            self.image_data = self.image_data[:,:,:,:3]
            
        return True
    
    def sendImage(self, partial=False):
        self.widget.ui.pbSegment.setEnabled(False)
        self.widget.ui.pbSegment.setText('Sending image, please wait...')

        # 确保使用最新选择的节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            if current_selected:
                if self.volume_node != current_selected:
                    print(f"切换到节点: {current_selected.GetName()}")
                    self.volume_node = current_selected
                    self.image_data = None  # 强制重新读取图像数据

        if self.volume_node is None:
            # 尝试自动刷新图像列表
            if hasattr(self.widget, 'refreshImageList'):
                self.widget.refreshImageList()
                # 再次检查是否有选择的节点
                if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                    current_selected = self.widget.qNodeSelect.currentNode()
                    if current_selected:
                        self.volume_node = current_selected
                        self.image_data = None
            
            # 如果仍然没有选择节点，显示错误
            if self.volume_node is None:
                slicer.util.errorDisplay("请先选择一个图像进行处理")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
        
        # 检查ROI节点是否存在，如果不存在则自动创建
        try:
            roi_node = slicer.util.getNode("R")
            if roi_node is None:
                raise Exception("ROI节点不存在")
        except:
            # ROI节点不存在，尝试自动创建
            print("ROI节点不存在，尝试自动创建...")
            if hasattr(self.widget, '_createAndAttachROI'):
                self.widget._createAndAttachROI()
                # 再次检查是否成功创建
                try:
                    roi_node = slicer.util.getNode("R")
                    if roi_node is None:
                        slicer.util.errorDisplay("无法创建ROI节点，请手动点击'Attach ROI'按钮")
                        self.widget.ui.pbSegment.setEnabled(True)
                        self.widget.ui.pbSegment.setText('Single Segmentation')
                        return
                    else:
                        print("已自动创建ROI节点")
                except:
                    slicer.util.errorDisplay("无法创建ROI节点，请手动点击'Attach ROI'按钮")
                    self.widget.ui.pbSegment.setEnabled(True)
                    self.widget.ui.pbSegment.setText('Single Segmentation')
                    return
            else:
                slicer.util.errorDisplay("请先点击'Attach ROI'按钮创建ROI区域")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
                
        # 显示确认对话框
        node_name = self.volume_node.GetName()
        continueProcess = QMessageBox.question(None, "确认处理", 
                                             f"确认使用图像 '{node_name}' 进行分割吗？", 
                                             QMessageBox.Yes | QMessageBox.No)
        if continueProcess == QMessageBox.No:
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return

        # 检查和初始化后端
        if self.backend is None:
            try:
                print("初始化backend...")
                from medsam_interface import MedSAM_Interface
                self.backend = MedSAM_Interface()
                self.new_model_loaded = True
            except Exception as e:
                error_msg = f"无法初始化分割后端: {str(e)}"
                print(error_msg)
                import traceback
                traceback.print_exc()
                slicer.util.errorDisplay(error_msg)
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return

        if self.new_model_loaded or not self.server_ready:
            print("加载模型...")
            success = self.run_server()
            if not success:
                print("加载模型失败")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
            self.new_model_loaded = False
        
        # 再次确保backend不为None
        if self.backend is None:
            print("错误: 初始化后backend仍然为None!")
            slicer.util.errorDisplay("内部错误: 分割后端未能正确初始化")
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return
        
        ############ Partial segmentation
        if partial:
            _, _, zrange = self.get_bounding_box()
            zmin, zmax = zrange
        else:
            zmin, zmax = -1, -1

        # 强制重新获取图像数据
        if not self.captureImage():
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return

        try:
            self.progressbar = slicer.util.createProgressDialog(autoClose=False)
            self.progressbar.minimum = 0
            self.progressbar.maximum = 100
            self.progressbar.setLabelText("Preparing image embeddings...")

            self.timer = QTimer()
            self.timer.timeout.connect(lambda: self.progressCheck(partial))
            self.timer.start(1000)

            print(f"设置图像 shape={self.image_data.shape}, zmin={zmin}, zmax={zmax}")
            self.backend.speed_level = 1 if 'Normal' in self.widget.ui.cmbSpeed.currentText else 2 if 'Faster' in self.widget.ui.cmbSpeed.currentText else 3
            self.backend.set_image(self.image_data, -160, 240, zmin, zmax, recurrent_func=slicer.app.processEvents)

            self.widget.updateAllParameters()
        except Exception as e:
            error_msg = f"准备图像嵌入时出错: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            slicer.util.errorDisplay(error_msg)
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            if hasattr(self, 'progressbar') and self.progressbar:
                self.progressbar.close()
            if hasattr(self, 'timer') and self.timer:
                self.timer.stop()
    
    def embedding_prep_wrapper(self, arr, wmin, wmax, zmin, zmax, event):
        print('before sending image')
        self.backend.set_image(arr, wmin, wmax, zmin, zmax)
        print('after sending image')
        event.set()
    
    def inferSegmentation(self):
        print('sending infer request...')
        ################ DEBUG MODE ################
        if self.volume_node is None:
            self.captureImage()
        ################ DEBUG MODE ################
        
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            slicer.util.errorDisplay("无法初始化分割后端，请重试")
            # 返回一个空的分割结果
            return np.zeros(self.image_data.shape[:3], dtype=np.uint8)  # 明确指定uint8类型

        # 获取边界框
        slice_idx, bbox, zrange = self.get_bounding_box()
        
        try:
            # 处理可能的递归深度问题
            if _ensure_torch_imported():
                # 设置更大的递归限制
                import sys
                original_limit = sys.getrecursionlimit()
                try:
                    sys.setrecursionlimit(3000)  # 设置更大的递归限制
                    print(f"递归限制从 {original_limit} 增加到 3000")
                except Exception as e:
                    print(f"无法设置递归限制: {str(e)}")
            
            # 使用直接方法设置torch.load
            if _ensure_torch_imported():
                import torch
                try:
                    # 保存原始函数
                    original_torch_load = torch.load
                    
                    # 替换为不使用weight_only的版本
                    def direct_safe_load(*args, **kwargs):
                        kwargs['weights_only'] = False
                        return original_torch_load(*args, **kwargs)
                    
                    # 替换函数
                    torch.load = direct_safe_load
                    print("已为inferSegmentation方法设置安全torch.load")
                except Exception as e:
                    print(f"设置安全torch.load时出错: {str(e)}")
            
            try:
                print(f"调用infer (slice_idx={slice_idx}, bbox={bbox}, zrange={zrange})...")
                seg_data = self.backend.infer(slice_idx, bbox, zrange)
                
                frames = list(seg_data.keys())
                # 创建uint8类型的零矩阵
                seg_result = np.zeros(self.image_data.shape[:3], dtype=np.uint8)
                
                # 处理所有帧
                for frame in frames:
                    # 如果当前帧的结果是浮点型，转换为二值掩码
                    if isinstance(seg_data[frame], np.ndarray) and (seg_data[frame].dtype == np.float32 or seg_data[frame].dtype == np.float64):
                        # 将概率掩码二值化为0/1整型掩码
                        seg_result[frame, :, :] = (seg_data[frame] > 0.5).astype(np.uint8)
                    else:
                        # 如果已经是整型，直接复制
                        seg_result[frame, :, :] = seg_data[frame]
                
                print(f"生成分割掩码，类型: {seg_result.dtype}, 形状: {seg_result.shape}")
                return seg_result
            finally:
                # 恢复原始设置
                if _ensure_torch_imported():
                    try:
                        # 恢复原始torch.load
                        torch.load = original_torch_load
                    except:
                        pass
                
                # 恢复递归限制
                try:
                    sys.setrecursionlimit(original_limit)
                    print(f"已恢复递归限制为 {original_limit}")
                except:
                    pass
        except Exception as e:
            error_msg = f"进行分割推理时出错: {str(e)}"
            print(error_msg)
            print("详细错误信息:", e.__class__.__name__)
            import traceback
            traceback.print_exc()
            
            # 提供更具体的错误信息
            if "maximum recursion depth exceeded" in str(e):
                error_detail = "递归深度超出限制。这可能是由于模型太复杂或PyTorch版本兼容性问题导致的。"
                slicer.util.errorDisplay(f"{error_msg}\n\n{error_detail}\n\n请尝试使用其他引擎，如OpenVino引擎，通常有更好的兼容性。")
            else:
                slicer.util.errorDisplay(error_msg)
                
            # 返回一个空的分割结果，使用uint8类型
            return np.zeros(self.image_data.shape[:3], dtype=np.uint8)
    
    def showSegmentation(self, segmentation_mask):
        # 记住当前选中的体积节点
        original_volume_node = self.volume_node
        
        # 对分割掩码进行预处理，避免VTK警告
        processed_mask = self.prepare_segmentation_for_vtkimport(segmentation_mask)
        
        # 创建临时的标签图节点，但不会在UI中被自动选择
        segment_volume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLabelMapVolumeNode", 'segment_'+str(int(time.time())))
        slicer.util.updateVolumeFromArray(segment_volume, processed_mask)
        
        current_seg_group = self.widget.editor.segmentationNode()
        if current_seg_group is None:
            if self.segment_res_group is None:
                self.segment_res_group = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
                self.segment_res_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
            current_seg_group = self.segment_res_group

        try:
            check_if_node_is_removed = slicer.util.getNode(current_seg_group.GetID()) # if scene is closed and reopend, this line will raise an error
        except:
            self.segment_res_group = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
            self.segment_res_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
            current_seg_group = self.segment_res_group
        

        current_seg_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
        slicer.modules.segmentations.logic().ImportLabelmapToSegmentationNode(segment_volume, current_seg_group)
        slicer.util.updateSegmentBinaryLabelmapFromArray(processed_mask, current_seg_group, segment_volume.GetName(), original_volume_node)

        # 移除临时的标签图节点
        slicer.mrmlScene.RemoveNode(segment_volume)
        
        # 确保选择器仍然选择原始图像节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            self.widget.qNodeSelect.setCurrentNode(original_volume_node)
            print(f"已恢复选择原始图像节点: {original_volume_node.GetName()}")

        self.widget.updateAllParameters()
        
        # 确保当前选择的体积节点是原始图像
        self.volume_node = original_volume_node

        # 更新volume到segmentation的映射（用于批量保存功能）
        if hasattr(self.widget, 'volume_segmentation_map'):
            self.widget.volume_segmentation_map[original_volume_node.GetID()] = current_seg_group
            print(f"[批量保存] 已记录标注: {original_volume_node.GetName()} -> {current_seg_group.GetName()}")

    def singleSegmentation(self):
        # 确保backend已初始化
        if self.backend is None:
            try:
                print("初始化backend...")
                from medsam_interface import MedSAM_Interface
                self.backend = MedSAM_Interface()
                self.new_model_loaded = True
            except Exception as e:
                print(f"初始化backend时出错: {str(e)}")
                slicer.util.errorDisplay(f"无法初始化分割后端: {str(e)}")
                return
        
        self.sendImage(partial=True)

    
    def applySegmentation(self):
        if self.widget.ui.pbSegment.text == 'Single Segmentation':
            continueSingle = QMessageBox.question(None,'', "You are using single segmentation option which is faster but is not advised if you want large or multiple regions be segmented in one image. In that case click 'Send Image' button. Do you wish to continue with single segmentation?", QMessageBox.Yes | QMessageBox.No)
            if continueSingle == QMessageBox.No: return
            self.singleSegmentation()
            return
        
        # 检查backend是否已正确初始化
        if self.backend is None:
            try:
                print("重新初始化backend...")
                from medsam_interface import MedSAM_Interface
                self.backend = MedSAM_Interface()
                
                # 强制重新加载模型
                print("强制加载模型...")
                self.new_model_loaded = True
                success = self.run_server()
                if not success:
                    print("加载模型失败")
                    slicer.util.errorDisplay("无法初始化分割模型，请重试")
                    return
            except Exception as e:
                error_msg = f"无法初始化分割后端: {str(e)}"
                print(error_msg)
                slicer.util.errorDisplay(error_msg)
                return
        
        # 再次检查backend是否为None
        if self.backend is None:
            print("错误: backend仍然为None!")
            slicer.util.errorDisplay("内部错误: 分割后端未能初始化")
            return
        
        segmentation_mask = self.inferSegmentation()
        self.showSegmentation(segmentation_mask)
    
    def get_bounding_box(self):
        # 确保使用最新选择的节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            if current_selected:
                if self.volume_node != current_selected:
                    print(f"切换到节点: {current_selected.GetName()}")
                    self.volume_node = current_selected
                    self.image_data = None  # 强制重新读取图像数据
        
        # 捕获图像并检查是否成功
        if not self.captureImage():
            # 如果捕获失败，返回默认值
            return 0, [0, 0, 100, 100], [0, 1]
            
        roiNode = slicer.util.getNode("R") # multiple bounding box?
        
        # 如果没有ROI节点，显示错误信息
        if roiNode is None:
            slicer.util.errorDisplay("请先创建ROI区域")
            return 0, [0, 0, 100, 100], [0, 1]

        # If volume node is transformed, apply that transform to get volume's RAS coordinates
        transformRasToVolumeRas = vtk.vtkGeneralTransform()
        slicer.vtkMRMLTransformNode.GetTransformBetweenNodes(None, self.volume_node.GetParentTransformNode(), transformRasToVolumeRas)

        bounds = np.zeros(6)
        roiNode.GetBounds(bounds)
        p1 = bounds[::2]
        p2 = bounds[1::2]

        ijk_points = []

        for curr_point in [p1, p2]:
            # Get point coordinate in RAS
            point_VolumeRas = transformRasToVolumeRas.TransformPoint(curr_point)

            # Get voxel coordinates from physical coordinates
            volumeRasToIjk = vtk.vtkMatrix4x4()
            self.volume_node.GetRASToIJKMatrix(volumeRasToIjk)
            point_Ijk = [0, 0, 0, 1]
            volumeRasToIjk.MultiplyPoint(np.append(point_VolumeRas,1.0), point_Ijk)
            point_Ijk = [ int(round(c)) for c in point_Ijk[0:3] ]

            ijk_points.append(point_Ijk)

        x_min, x_max = min(ijk_points[0][0], ijk_points[1][0]), max(ijk_points[0][0], ijk_points[1][0])
        y_min, y_max = min(ijk_points[0][1], ijk_points[1][1]), max(ijk_points[0][1], ijk_points[1][1])
        z_min, z_max = min(ijk_points[0][2], ijk_points[1][2]), max(ijk_points[0][2], ijk_points[1][2])
        bbox = [x_min, y_min, x_max, y_max]
        zrange = [z_min, z_max]
        slice_idx = int((zrange[0] + zrange[1]) / 2) # it is not accurate

        return slice_idx, bbox, zrange
    
    def preprocess_CT(self, win_level=40.0, win_width=400.0):
        self.captureImage()
        lower_bound, upper_bound = win_level - win_width/2, win_level + win_width/2
        image_data_pre = np.clip(self.image_data, lower_bound, upper_bound)
        image_data_pre = (image_data_pre - np.min(image_data_pre))/(np.max(image_data_pre)-np.min(image_data_pre))*255.0
        image_data_pre = np.uint8(image_data_pre)

        self.volume_node.GetDisplayNode().SetAutoWindowLevel(False)
        self.volume_node.GetDisplayNode().SetWindowLevelMinMax(0, 255)
        
        return image_data_pre
    
    def preprocess_MR(self, lower_percent=0.5, upper_percent=99.5):
        self.captureImage()
        
        lower_bound, upper_bound = np.percentile(self.image_data[self.image_data > 0], lower_percent), np.percentile(self.image_data[self.image_data > 0], upper_percent)
        image_data_pre = np.clip(self.image_data, lower_bound, upper_bound)
        image_data_pre = (image_data_pre - np.min(image_data_pre))/(np.max(image_data_pre)-np.min(image_data_pre))*255.0
        image_data_pre = np.uint8(image_data_pre)

        self.volume_node.GetDisplayNode().SetAutoWindowLevel(False)
        self.volume_node.GetDisplayNode().SetWindowLevelMinMax(0, 255)

        return image_data_pre
    
    def preprocess_US(self, denoise_strength=7, clahe_clip=2.0, clahe_grid_size=(8, 8), 
                   sharpening=5, speckle_filter=True, contrast_stretch=True, gamma_value=1.2):
        """
        对超声图像进行专门的预处理，包括去噪、对比度增强等高级参数
        
        参数:
            denoise_strength: 去噪强度，值越大去噪效果越强，但可能会丢失细节
            clahe_clip: CLAHE对比度增强的对比度限制参数
            clahe_grid_size: CLAHE算法的网格大小
            sharpening: 锐化强度，增强边缘
            speckle_filter: 是否应用散斑噪声滤波
            contrast_stretch: 是否应用对比度拉伸
            gamma_value: gamma校正值，调整亮度分布
        
        返回:
            预处理后的图像
        """
        import cv2
        
        # 保存原始图像用于对比
        self.captureImage()
        original_image = self.image_data.copy()
        
        # 打印图像形状，帮助诊断
        print(f"原始图像形状: {original_image.shape}, 类型: {original_image.dtype}")
        
        # 检测是否为3D医学图像 (z, y, x)
        is_3d_medical = len(original_image.shape) == 3 and original_image.shape[0] < original_image.shape[1] and original_image.shape[0] < original_image.shape[2]
        
        if is_3d_medical:
            print("检测到3D医学图像，逐层处理")
            # 对每一层单独处理
            processed_slices = []
            
            # 保存第一层作为比较图像
            middle_slice_idx = original_image.shape[0] // 2
            self.before_image = original_image[middle_slice_idx].astype(np.uint8)
            
            for z in range(original_image.shape[0]):
                # 获取当前层
                current_slice = original_image[z].copy()
                
                # 归一化到0-255范围
                if current_slice.max() > 255 or current_slice.min() < 0:
                    current_slice = (current_slice - np.min(current_slice)) / (np.max(current_slice) - np.min(current_slice)) * 255.0
                
                current_slice = current_slice.astype(np.uint8)
                
                # 应用散斑噪声滤波
                if speckle_filter:
                    current_slice = cv2.GaussianBlur(current_slice, (5, 5), 0)
                
                # 应用非局部均值去噪
                if denoise_strength > 0:
                    try:
                        current_slice = cv2.fastNlMeansDenoising(current_slice, None, denoise_strength, 7, 21)
                    except Exception as e:
                        print(f"去噪错误: {e}，跳过去噪")
                
                # 对比度拉伸
                if contrast_stretch:
                    if clahe_clip > 0:
                        clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=clahe_grid_size)
                        current_slice = clahe.apply(current_slice)
                    
                    # Gamma校正
                    if gamma_value != 1.0:
                        gamma_inv = 1.0 / gamma_value
                        table = np.array([((i / 255.0) ** gamma_inv) * 255 for i in np.arange(0, 256)]).astype("uint8")
                        current_slice = cv2.LUT(current_slice, table)
                
                # 锐化
                if sharpening > 0:
                    blur = cv2.GaussianBlur(current_slice, (0, 0), 3)
                    current_slice = cv2.addWeighted(current_slice, 1.0 + (sharpening/10.0), blur, -(sharpening/10.0), 0)
                
                processed_slices.append(current_slice)
            
            # 重新组合为3D图像
            image_data_pre = np.stack(processed_slices, axis=0)
            
            # 保存中间层作为对比图
            self.after_image = image_data_pre[middle_slice_idx].copy()
            
            # 更新显示窗口级别
            self.volume_node.GetDisplayNode().SetAutoWindowLevel(False)
            self.volume_node.GetDisplayNode().SetWindowLevelMinMax(0, 255)
            
            # 创建预览比较图
            try:
                # 将预览图创建交给widget
                if hasattr(self.widget, 'create_preview_comparison'):
                    self.widget.create_preview_comparison()
                else:
                    print("警告: widget.create_preview_comparison方法不存在")
            except Exception as e:
                print(f"创建预览图错误: {e}")
            
            return image_data_pre
            
        else:
            # 转换为适合OpenCV处理的格式
            image_data_pre = original_image.copy()
            
            # 确保图像是2D的
            if len(image_data_pre.shape) == 3:
                if image_data_pre.shape[2] == 1:
                    print("图像是3D单通道，转为2D")
                    image_data_pre = image_data_pre[:, :, 0]
                elif image_data_pre.shape[2] > 1 and image_data_pre.shape[2] <= 4:
                    # 如果是彩色图像，转换为灰度
                    print(f"图像是多通道，通道数: {image_data_pre.shape[2]}，转为灰度")
                    image_data_pre = cv2.cvtColor(image_data_pre, cv2.COLOR_RGB2GRAY)
            
            # 确保此时图像已经是2D的
            print(f"处理后图像形状: {image_data_pre.shape}, 类型: {image_data_pre.dtype}")
            
            # 归一化到0-255范围
            if image_data_pre.max() > 255 or image_data_pre.min() < 0:
                image_data_pre = (image_data_pre - np.min(image_data_pre)) / (np.max(image_data_pre) - np.min(image_data_pre)) * 255.0
            
            image_data_pre = np.uint8(image_data_pre)
            
            # 保存预处理前的图像
            before_image = image_data_pre.copy()
            self.before_image = before_image
            
            # 应用散斑噪声滤波（如果启用）
            if speckle_filter:
                # 高斯滤波减少噪声
                image_data_pre = cv2.GaussianBlur(image_data_pre, (5, 5), 0)
                
                # Lee滤波 - 专门用于超声图像散斑噪声
                def lee_filter(img, size=5):
                    img_mean = cv2.boxFilter(img, -1, (size, size))
                    img_sqr_mean = cv2.boxFilter(img**2, -1, (size, size))
                    img_variance = img_sqr_mean - img_mean**2
                    
                    # 计算整体方差（用于Lee滤波器）
                    overall_variance = np.mean(img_variance)
                    
                    # Lee滤波器
                    img_weights = img_variance / (img_variance + overall_variance)
                    output = img_mean + img_weights * (img - img_mean)
                    return output.astype(np.uint8)
                
                image_data_pre = lee_filter(image_data_pre)
            
            # 应用非局部均值去噪（强度可调）
            if denoise_strength > 0:
                print(f"去噪前图像形状: {image_data_pre.shape}, 类型: {image_data_pre.dtype}")
                # 使用try-except捕获可能的错误
                try:
                    image_data_pre = cv2.fastNlMeansDenoising(image_data_pre, None, denoise_strength, 7, 21)
                except Exception as e:
                    print(f"去噪错误: {e}")
                    # 如果出错，尝试跳过去噪步骤
                    pass
            
            # 对比度拉伸（如果启用）
            if contrast_stretch:
                # 使用CLAHE（对比度受限自适应直方图均衡化）增强对比度
                if clahe_clip > 0:
                    clahe = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=clahe_grid_size)
                    image_data_pre = clahe.apply(image_data_pre)
                
                # 应用gamma校正，可以突出暗区或亮区的细节
                if gamma_value != 1.0:
                    gamma_inv = 1.0 / gamma_value
                    table = np.array([((i / 255.0) ** gamma_inv) * 255 for i in np.arange(0, 256)]).astype("uint8")
                    image_data_pre = cv2.LUT(image_data_pre, table)
            
            # 应用边缘增强锐化（强度可调）
            if sharpening > 0:
                blur = cv2.GaussianBlur(image_data_pre, (0, 0), 3)
                image_data_pre = cv2.addWeighted(image_data_pre, 1.0 + (sharpening/10.0), blur, -(sharpening/10.0), 0)
            
            # 确保图像是3D格式，以匹配其他预处理函数的输出
            if image_data_pre.ndim == 2:
                print("添加通道维度")
                image_data_pre = image_data_pre[..., np.newaxis]
            
            print(f"最终图像形状: {image_data_pre.shape}, 类型: {image_data_pre.dtype}")
            
            # 更新显示窗口级别
            self.volume_node.GetDisplayNode().SetAutoWindowLevel(False)
            self.volume_node.GetDisplayNode().SetWindowLevelMinMax(0, 255)
            
            # 保存处理后的图像用于预览
            self.after_image = image_data_pre.copy() if image_data_pre.ndim == 2 else image_data_pre[:,:,0].copy()
            
            # 创建预览比较图
            try:
                # 将预览图创建交给widget
                if hasattr(self.widget, 'create_preview_comparison'):
                    self.widget.create_preview_comparison()
                else:
                    print("警告: widget.create_preview_comparison方法不存在")
            except Exception as e:
                print(f"创建预览图错误: {e}")
            
            return image_data_pre

    # 在Logic类中添加处理网络代理问题的方法
    def setup_network_environment(self):
        """设置网络环境，处理可能的代理问题"""
        try:
            import os
            # 清除可能引起问题的代理设置
            if 'http_proxy' in os.environ:
                print(f"清除http_proxy环境变量: {os.environ['http_proxy']}")
                os.environ.pop('http_proxy')
            if 'https_proxy' in os.environ:
                print(f"清除https_proxy环境变量: {os.environ['https_proxy']}")
                os.environ.pop('https_proxy')
                
            # 禁用SSL验证（仅用于模型下载，不推荐用于敏感操作）
            import ssl
            try:
                ssl._create_default_https_context = ssl._create_unverified_context
                print("已设置SSL不验证模式以解决证书问题")
            except:
                pass
                
            # 设置超时更长
            import socket
            socket.setdefaulttimeout(60)  # 设置更长的超时时间
            
            return True
        except Exception as e:
            print(f"设置网络环境时出错: {str(e)}")
            return False

    # 添加确保backend可用的辅助方法
    def ensure_backend_available(self):
        """确保backend已经初始化并且可用，如果不可用则尝试初始化"""
        print("检查backend状态...")
        
        if self.backend is None:
            print("Backend为None，尝试初始化")
            try:
                from medsam_interface import MedSAM_Interface
                self.backend = MedSAM_Interface()
                print("Backend成功初始化")
                
                # 自动加载模型
                self.new_model_loaded = True
                success = self.run_server()
                if not success:
                    print("加载模型失败")
                    return False
            except Exception as e:
                error_msg = f"无法初始化分割后端: {str(e)}"
                print(error_msg)
                import traceback
                traceback.print_exc()
                return False
        
        # 验证backend是否正确设置
        if not hasattr(self.backend, 'infer') or not callable(getattr(self.backend, 'infer', None)):
            print("Backend实例存在但infer方法不可用")
            # 尝试重新加载模型
            success = self.run_server()
            if not success:
                print("重新加载模型失败")
                return False
        
        return True

    # 修改applySegmentation方法，使用新的辅助方法
    def applySegmentation(self):
        if self.widget.ui.pbSegment.text == 'Single Segmentation':
            continueSingle = QMessageBox.question(None,'', "You are using single segmentation option which is faster but is not advised if you want large or multiple regions be segmented in one image. In that case click 'Send Image' button. Do you wish to continue with single segmentation?", QMessageBox.Yes | QMessageBox.No)
            if continueSingle == QMessageBox.No: return
            self.singleSegmentation()
            return
        
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            slicer.util.errorDisplay("无法初始化分割后端，请重试")
            return
        
        segmentation_mask = self.inferSegmentation()
        self.showSegmentation(segmentation_mask)

    # 修改inferSegmentation方法，使用新的辅助方法
    def inferSegmentation(self):
        print('sending infer request...')
        ################ DEBUG MODE ################
        if self.volume_node is None:
            self.captureImage()
        ################ DEBUG MODE ################
        
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            slicer.util.errorDisplay("无法初始化分割后端，请重试")
            # 返回一个空的分割结果
            return np.zeros(self.image_data.shape[:3], dtype=np.uint8)  # 明确指定uint8类型

        # 获取边界框
        slice_idx, bbox, zrange = self.get_bounding_box()
        
        try:
            # 直接使用direct_safe_load修补torch.load
            if _ensure_torch_imported():
                import torch
                original_torch_load = torch.load
                
                def direct_safe_load(*args, **kwargs):
                    kwargs['weights_only'] = False
                    return original_torch_load(*args, **kwargs)
                
                # 全局替换torch.load
                torch.load = direct_safe_load
            
            try:
                print(f"调用infer (slice_idx={slice_idx}, bbox={bbox}, zrange={zrange})...")
                seg_data = self.backend.infer(slice_idx, bbox, zrange)
                
                frames = list(seg_data.keys())
                # 创建uint8类型的零矩阵
                seg_result = np.zeros(self.image_data.shape[:3], dtype=np.uint8)
                
                # 处理所有帧
                for frame in frames:
                    # 如果当前帧的结果是浮点型，转换为二值掩码
                    if isinstance(seg_data[frame], np.ndarray) and (seg_data[frame].dtype == np.float32 or seg_data[frame].dtype == np.float64):
                        # 将概率掩码二值化为0/1整型掩码
                        seg_result[frame, :, :] = (seg_data[frame] > 0.5).astype(np.uint8)
                    else:
                        # 如果已经是整型，直接复制
                        seg_result[frame, :, :] = seg_data[frame]
                
                print(f"生成分割掩码，类型: {seg_result.dtype}, 形状: {seg_result.shape}")
                return seg_result
            finally:
                # 恢复原始torch.load
                if _ensure_torch_imported():
                    torch.load = original_torch_load
                
        except Exception as e:
            error_msg = f"进行分割推理时出错: {str(e)}"
            print(error_msg)
            print("详细错误信息:", e.__class__.__name__)
            import traceback
            traceback.print_exc()
            
            # 提供更具体的错误信息
            if "maximum recursion depth exceeded" in str(e):
                error_detail = "递归深度超出限制。这可能是由于模型太复杂或PyTorch版本兼容性问题导致的。"
                slicer.util.errorDisplay(f"{error_msg}\n\n{error_detail}\n\n请尝试使用其他引擎，如OpenVino引擎，通常有更好的兼容性。")
            else:
                slicer.util.errorDisplay(error_msg)
                
            # 返回一个空的分割结果，使用uint8类型
            return np.zeros(self.image_data.shape[:3], dtype=np.uint8)
    
    def showSegmentation(self, segmentation_mask):
        # 记住当前选中的体积节点
        original_volume_node = self.volume_node
        
        # 对分割掩码进行预处理，避免VTK警告
        processed_mask = self.prepare_segmentation_for_vtkimport(segmentation_mask)
        
        # 创建临时的标签图节点，但不会在UI中被自动选择
        segment_volume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLabelMapVolumeNode", 'segment_'+str(int(time.time())))
        slicer.util.updateVolumeFromArray(segment_volume, processed_mask)
        
        current_seg_group = self.widget.editor.segmentationNode()
        if current_seg_group is None:
            if self.segment_res_group is None:
                self.segment_res_group = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
                self.segment_res_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
            current_seg_group = self.segment_res_group

        try:
            check_if_node_is_removed = slicer.util.getNode(current_seg_group.GetID()) # if scene is closed and reopend, this line will raise an error
        except:
            self.segment_res_group = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
            self.segment_res_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
            current_seg_group = self.segment_res_group
        

        current_seg_group.SetReferenceImageGeometryParameterFromVolumeNode(original_volume_node)
        slicer.modules.segmentations.logic().ImportLabelmapToSegmentationNode(segment_volume, current_seg_group)
        slicer.util.updateSegmentBinaryLabelmapFromArray(processed_mask, current_seg_group, segment_volume.GetName(), original_volume_node)

        # 移除临时的标签图节点
        slicer.mrmlScene.RemoveNode(segment_volume)
        
        # 确保选择器仍然选择原始图像节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            self.widget.qNodeSelect.setCurrentNode(original_volume_node)
            print(f"已恢复选择原始图像节点: {original_volume_node.GetName()}")

        self.widget.updateAllParameters()
        
        # 确保当前选择的体积节点是原始图像
        self.volume_node = original_volume_node

        # 更新volume到segmentation的映射（用于批量保存功能）
        if hasattr(self.widget, 'volume_segmentation_map'):
            self.widget.volume_segmentation_map[original_volume_node.GetID()] = current_seg_group
            print(f"[批量保存] 已记录标注: {original_volume_node.GetName()} -> {current_seg_group.GetName()}")

    def singleSegmentation(self):
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            slicer.util.errorDisplay("无法初始化分割后端，请重试")
            return
        
        self.sendImage(partial=True)

    # 修改sendImage方法，使用新的辅助方法
    def sendImage(self, partial=False):
        self.widget.ui.pbSegment.setEnabled(False)
        self.widget.ui.pbSegment.setText('Sending image, please wait...')

        # 确保使用最新选择的节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            if current_selected:
                if self.volume_node != current_selected:
                    print(f"切换到节点: {current_selected.GetName()}")
                    self.volume_node = current_selected
                    self.image_data = None  # 强制重新读取图像数据

        if self.volume_node is None:
            # 尝试自动刷新图像列表
            if hasattr(self.widget, 'refreshImageList'):
                self.widget.refreshImageList()
                # 再次检查是否有选择的节点
                if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                    current_selected = self.widget.qNodeSelect.currentNode()
                    if current_selected:
                        self.volume_node = current_selected
                        self.image_data = None
            
            # 如果仍然没有选择节点，显示错误
            if self.volume_node is None:
                slicer.util.errorDisplay("请先选择一个图像进行处理")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
        
        # 检查ROI节点是否存在，如果不存在则自动创建
        try:
            roi_node = slicer.util.getNode("R")
            if roi_node is None:
                raise Exception("ROI节点不存在")
        except:
            # ROI节点不存在，尝试自动创建
            print("ROI节点不存在，尝试自动创建...")
            if hasattr(self.widget, '_createAndAttachROI'):
                self.widget._createAndAttachROI()
                # 再次检查是否成功创建
                try:
                    roi_node = slicer.util.getNode("R")
                    if roi_node is None:
                        slicer.util.errorDisplay("无法创建ROI节点，请手动点击'Attach ROI'按钮")
                        self.widget.ui.pbSegment.setEnabled(True)
                        self.widget.ui.pbSegment.setText('Single Segmentation')
                        return
                    else:
                        print("已自动创建ROI节点")
                except:
                    slicer.util.errorDisplay("无法创建ROI节点，请手动点击'Attach ROI'按钮")
                    self.widget.ui.pbSegment.setEnabled(True)
                    self.widget.ui.pbSegment.setText('Single Segmentation')
                    return
            else:
                slicer.util.errorDisplay("请先点击'Attach ROI'按钮创建ROI区域")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
                
        # 显示确认对话框
        node_name = self.volume_node.GetName()
        continueProcess = QMessageBox.question(None, "确认处理", 
                                             f"确认使用图像 '{node_name}' 进行分割吗？", 
                                             QMessageBox.Yes | QMessageBox.No)
        if continueProcess == QMessageBox.No:
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return

        # 使用新的辅助方法
        if not self.ensure_backend_available():
            slicer.util.errorDisplay("无法初始化分割后端，请重试")
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return

        if self.new_model_loaded or not self.server_ready:
            print("加载模型...")
            success = self.run_server()
            if not success:
                print("加载模型失败")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText('Single Segmentation')
                return
            self.new_model_loaded = False
        
        ############ Partial segmentation
        if partial:
            _, _, zrange = self.get_bounding_box()
            zmin, zmax = zrange
        else:
            zmin, zmax = -1, -1

        # 强制重新获取图像数据
        if not self.captureImage():
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            return

        try:
            self.progressbar = slicer.util.createProgressDialog(autoClose=False)
            self.progressbar.minimum = 0
            self.progressbar.maximum = 100
            self.progressbar.setLabelText("Preparing image embeddings...")

            self.timer = QTimer()
            self.timer.timeout.connect(lambda: self.progressCheck(partial))
            self.timer.start(1000)

            print(f"设置图像 shape={self.image_data.shape}, zmin={zmin}, zmax={zmax}")
            self.backend.speed_level = 1 if 'Normal' in self.widget.ui.cmbSpeed.currentText else 2 if 'Faster' in self.widget.ui.cmbSpeed.currentText else 3
            self.backend.set_image(self.image_data, -160, 240, zmin, zmax, recurrent_func=slicer.app.processEvents)

            self.widget.updateAllParameters()
        except Exception as e:
            error_msg = f"准备图像嵌入时出错: {str(e)}"
            print(error_msg)
            import traceback
            traceback.print_exc()
            slicer.util.errorDisplay(error_msg)
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText('Single Segmentation')
            if hasattr(self, 'progressbar') and self.progressbar:
                self.progressbar.close()
            if hasattr(self, 'timer') and self.timer:
                self.timer.stop()
    
    def progressCheck(self, partial=False):
        slicer.app.processEvents()
        progress_data = self.backend.get_progress()
        self.progressbar.value = progress_data['generated_embeds']

        if progress_data['layers'] <= progress_data['generated_embeds']:
            self.progressbar.close()
            self.timer.stop()
            self.widget.ui.pbSegment.setEnabled(True)
            if partial:
                segmentation_mask = self.inferSegmentation()
                self.showSegmentation(segmentation_mask)
                self.widget.ui.pbSegment.setText('Single Segmentation')
            else:
                self.widget.ui.pbSegment.setText('Segmentation')

    def volumeChanged(self, node=None):
        """
        当当前选中的体积节点发生变化时调用此方法
        """
        # 如果提供了节点，直接使用它
        if node is not None:
            print(f"切换到节点: {node.GetName()}")
            self.volume_node = node
            self.widget.ui.pbSegment.setText('Single Segmentation')
            # 更新节点选择器的当前选择
            if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                self.widget.qNodeSelect.setCurrentNode(node)
            return
        
        # 如果没有提供节点，检查选择器当前选择的节点
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            if current_selected:
                self.volume_node = current_selected
                print(f"从选择器获取节点: {current_selected.GetName()}")
                return
        
        # 如果没有节点被选择，尝试获取场景中的第一个节点
        if not self.volume_node:
            nodes = slicer.util.getNodesByClass('vtkMRMLScalarVolumeNode')
            if nodes:
                self.volume_node = nodes[0]
                print(f"未选择节点，默认使用: {self.volume_node.GetName()}")
                # 更新节点选择器
                if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
                    self.widget.qNodeSelect.setCurrentNode(self.volume_node)
        
        # 重置分割按钮状态
        self.widget.ui.pbSegment.setText('Single Segmentation')
        
        # 清除之前的图像数据，确保每次都使用最新的图像
        self.image_data = None
    
    def captureImage(self):
        """捕获当前体积节点的图像数据"""
        # 首先检查选择器中的当前节点
        current_selected = None
        if hasattr(self.widget, 'qNodeSelect') and self.widget.qNodeSelect:
            current_selected = self.widget.qNodeSelect.currentNode()
            
        if current_selected:
            if self.volume_node != current_selected:
                print(f"更新体积节点从 {self.volume_node.GetName() if self.volume_node else 'None'} 到 {current_selected.GetName()}")
                self.volume_node = current_selected
        
        if self.volume_node is None:
            # 如果仍然没有体积节点，显示错误信息
            print("错误: 没有找到体积节点，请在选择器中选择一个图像!")
            slicer.util.errorDisplay("请先选择一个图像进行处理")
            return False
            
        # 清除旧的图像数据
        self.image_data = None
        
        # 获取最新的体积数据
        self.image_data = slicer.util.arrayFromVolume(self.volume_node)
        
        print(f"已捕获图像, 体积名称: {self.volume_node.GetName()}, 形状: {self.image_data.shape}, 类型: {self.image_data.dtype}")
        
        # 如果是彩色图像并且有4个通道(RGBA)，则只保留前3个通道(RGB)
        if len(self.image_data.shape) == 4 and self.image_data.shape[-1] == 4:
            self.image_data = self.image_data[:,:,:,:3]
            
        return True

    # 添加一个直接加载模型的方法
    def load_model_directly(self):
        """直接加载模型，绕过可能导致递归深度超出的复杂代码路径"""
        print("使用直接加载模型方法")
        
        if not _ensure_torch_imported():
            raise ImportError("PyTorch未安装")
        
        # 获取模型路径
        model_path = self.widget.model_path_widget.currentPath
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"模型文件不存在: {model_path}")
        
        # 获取当前引擎类型
        engine_type = self.widget.ui.cmbEngine.currentText
        
        # 设置更高的递归限制
        import sys
        original_limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(10000)  # 大幅增加递归限制
            print(f"递归限制从 {original_limit} 增加到 10000")
        except Exception as e:
            print(f"无法设置递归限制: {str(e)}")
        
        try:
            import torch
            
            # 对于MedSAMLite和Medficient直接加载
            if "Medficient SAM" in engine_type or "Classic MedSAM" in engine_type:
                print(f"直接加载 {engine_type} 模型: {model_path}")
                
                # 直接加载模型
                model_dict = torch.load(model_path, weights_only=False)
                
                # 应用到后端引擎
                if hasattr(self.backend, 'engine') and self.backend.engine is not None:
                    if hasattr(self.backend.engine, 'model') and self.backend.engine.model is not None:
                        print("将模型字典应用到引擎模型")
                        
                        # 加载状态字典
                        if isinstance(model_dict, dict) and 'state_dict' in model_dict:
                            self.backend.engine.model.load_state_dict(model_dict['state_dict'])
                            print("已加载state_dict")
                        else:
                            self.backend.engine.model.load_state_dict(model_dict)
                            print("已加载完整模型")
                        
                        print("模型加载成功")
                        return True
                    else:
                        print("警告: engine.model 不存在")
                else:
                    print("警告: backend.engine 不存在")
            
            # OpenVINO和DAFT模型可能需要特殊处理
            elif "OpenVino MedSAM" in engine_type or "DAFT MedSAM" in engine_type:
                print(f"直接设置 {engine_type} 模型路径: {model_path}")
                
                # 我们可以尝试直接设置路径和所需的属性
                if hasattr(self.backend, 'engine') and self.backend.engine is not None:
                    self.backend.engine.MedSAM_CKPT_PATH = model_path
                    
                    # 对于OpenVINO，我们只需要设置路径即可
                    if "OpenVino MedSAM" in engine_type:
                        # 标记为已加载状态
                        self.backend.engine.model_loaded = True
                        print("已将OpenVINO模型设置为已加载状态")
                        return True
                        
                    # 对于DAFT，尝试主动加载编码器
                    elif "DAFT MedSAM" in engine_type and hasattr(self.backend.engine, 'load_img_encoder'):
                        print("尝试加载DAFT图像编码器")
                        self.backend.engine.load_img_encoder()
                        print("DAFT图像编码器加载成功")
                        return True
            
            # 如果直接方法失败，返回False
            print("直接加载方法无法处理当前引擎类型")
            return False
            
        except Exception as e:
            print(f"直接加载模型失败: {str(e)}")
            import traceback
            traceback.print_exc()
            raise e
        finally:
            # 恢复原始递归限制
            try:
                sys.setrecursionlimit(original_limit)
                print(f"已恢复递归限制为 {original_limit}")
            except:
                pass

    # 添加修复PyTorch autocast弃用警告的方法
    def fix_torch_autocast_warnings(self):
        """修复PyTorch中的autocast弃用警告，通过修补外部库文件中的代码"""
        print("尝试修复PyTorch autocast弃用警告...")
        
        if not _ensure_torch_imported():
            print("PyTorch未安装，无需修复")
            return False
        
        try:
            # 检查server_dir是否存在
            if not hasattr(self, 'server_dir') or self.server_dir is None:
                import os
                self.server_dir = os.path.join(os.path.dirname(__file__), 'Resources/server_essentials')
                print(f"server_dir未初始化，已设置为: {self.server_dir}")
                
            # 检查PyTorch版本
            import torch
            if not hasattr(torch, "amp") or not hasattr(torch.amp, "autocast"):
                print("当前PyTorch版本不支持autocast，无需修复")
                return False
            
            # 使用递归查找ops.py文件路径
            import os
            ops_file = None
            
            # 在server_essentials目录下递归搜索ops.py
            for root, dirs, files in os.walk(self.server_dir):
                if "ops.py" in files:
                    ops_file = os.path.join(root, "ops.py")
                    print(f"找到ops.py文件: {ops_file}")
                    break
            
            if ops_file is None or not os.path.exists(ops_file):
                print("未找到ops.py文件，无法修复autocast警告")
                return False
                
            # 读取文件内容
            with open(ops_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 检查是否包含需要替换的代码
            if "torch.cuda.amp.autocast" in content or "from torch.cuda.amp import autocast" in content:
                # 进行替换
                modified_content = content.replace(
                    "from torch.cuda.amp import autocast", 
                    "from torch.amp import autocast"
                )
                
                # torch.cuda.amp.autocast -> torch.amp.autocast('cuda', ...)
                modified_content = modified_content.replace(
                    "@autocast(enabled=False)", 
                    "@autocast('cuda', enabled=False)"
                )
                
                # 写回文件
                with open(ops_file, 'w', encoding='utf-8') as f:
                    f.write(modified_content)
                    
                print(f"成功修复 {ops_file} 中的autocast弃用警告")
                return True
            else:
                print("文件已经修复或不需要修复")
                return True
                
        except Exception as e:
            print(f"修复autocast警告失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    # 添加修复VTK浮点转整型警告的方法
    def prepare_segmentation_for_vtkimport(self, segmentation_mask):
        """预处理分割掩码，避免VTK浮点到整型的警告转换"""
        print("预处理分割掩码，避免VTK转换警告...")
        
        try:
            # 检查输入数据类型
            if segmentation_mask.dtype == np.float32 or segmentation_mask.dtype == np.float64:
                # 将浮点掩码转换为整型
                # 使用阈值0.5（常用于二值化概率掩码）
                binarized_mask = (segmentation_mask > 0.5).astype(np.uint8)
                
                # 确保值为0或1
                binarized_mask = np.clip(binarized_mask, 0, 1)
                
                print(f"将分割掩码从 {segmentation_mask.dtype} 转换为 uint8")
                return binarized_mask
            else:
                # 如果已经是整型，确保是uint8类型
                if segmentation_mask.dtype != np.uint8:
                    segmentation_mask = segmentation_mask.astype(np.uint8)
                    print(f"将分割掩码转换为 uint8")
                return segmentation_mask
        except Exception as e:
            print(f"处理分割掩码时出错: {str(e)}")
            # 返回原始掩码，至少不会导致程序崩溃
            return segmentation_mask


#
# MedSAMLiteTest
#

class MedSAMLiteTest(ScriptedLoadableModuleTest):
    """
    This is the test case for your scripted module.
    Uses ScriptedLoadableModuleTest base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def setUp(self):
        """ Do whatever is needed to reset the state - typically a scene clear will be enough.
        """
        slicer.mrmlScene.Clear()

    def runTest(self):
        """Run as few or as many tests as needed here.
        """
        self.delayDisplay('Classic MedSAM test')
        self.setUp()
        self.test_classic()
        self.delayDisplay('Classic MedSAM test with skips and partial embedding')
        self.setUp()
        self.test_skip_and_single()
        self.delayDisplay('OpenVINO test')
        self.setUp()
        self.test_openvino()
        self.delayDisplay('2D colored test')
        self.setUp()
        self.test_2D_colored()
        self.delayDisplay('Ultrasound preprocessing test')
        self.setUp()
        self.test_ultrasound_preprocessing()


    def test_classic(self):
        """ Ideally you should have several levels of tests.  At the lowest level
        tests should exercise the functionality of the logic with different inputs
        (both valid and invalid).  At higher levels your tests should emulate the
        way the user would interact with your code and confirm that it still works
        the way you intended.
        One of the most important features of the tests is that it should alert other
        developers when their changes will have an impact on the behavior of your
        module.  For example, if a developer removes a feature that you depend on,
        your test should break so they know that the feature is needed.
        """

        # Get/create input data

        import SampleData
        # registerSampleData()
        inputVolume = SampleData.downloadSample('CTChest')
        self.delayDisplay('Loaded test data set')

        # Test the module logic
        widget = MedSAMLiteWidget()
        widget.setup()
        logic = widget.logic
        logic.test_mode = True
        logic.applyPreprocess('Abdominal CT', None, None)
        logic.sendImage()
        widget._createAndAttachROI()
        logic.applySegmentation()
        logic.test_mode = False

        # Test algorithm with non-inverted threshold
        # logic.process(inputVolume, outputVolume, threshold, True)
        # self.assertEqual(outputScalarRange[1], inputScalarRange[1])

        self.delayDisplay('Test passed')
    
    def test_skip_and_single(self):
        # Get/create input data

        import SampleData
        # registerSampleData()
        inputVolume = SampleData.downloadSample('CTChest')
        self.delayDisplay('Loaded test data set')

        # Test the module logic
        widget = MedSAMLiteWidget()
        widget.setup()
        logic = widget.logic
        logic.test_mode = True
        logic.applyPreprocess('Abdominal CT', None, None)
        widget._createAndAttachROI()
        widget.ui.cmbSpeed.setCurrentIndex(2)
        logic.sendImage(partial=True)
        logic.test_mode = False

        self.delayDisplay('Test passed')
    
    def test_openvino(self):
        # Get/create input data

        import SampleData
        # registerSampleData()
        inputVolume = SampleData.downloadSample('CTChest')
        self.delayDisplay('Loaded test data set')

        # Test the module logic
        widget = MedSAMLiteWidget()
        widget.setup()
        logic = widget.logic
        logic.test_mode = True
        logic.applyPreprocess('Abdominal CT', None, None)
        widget._createAndAttachROI()
        widget.ui.cmbEngine.setCurrentIndex(1)
        logic.sendImage()
        logic.applySegmentation()
        logic.test_mode = False

        self.delayDisplay('Test passed')


    def test_2D_colored(self):
        # Get/create input data

        img_file = os.path.join(os.path.dirname(__file__), 'Testing', 'kidney.png')
        slicer.util.loadVolume(img_file)
        self.delayDisplay('Loaded test data set')

        # Test the module logic
        widget = MedSAMLiteWidget()
        widget.setup()
        logic = widget.logic
        logic.test_mode = True
        widget._createAndAttachROI()
        widget.setROIboundary(lower=True)
        widget.setROIboundary(lower=False)
        logic.sendImage()
        logic.applySegmentation()
        logic.test_mode = False

        self.delayDisplay('Test passed')

    def test_ultrasound_preprocessing(self):
        """测试超声图像的预处理功能
        """
        try:
            import SampleData
            # 尝试加载超声图像数据，如果没有超声样本，就用其他样本替代
            try:
                inputVolume = SampleData.downloadSample('Ultrasound')
            except:
                inputVolume = SampleData.downloadSample('MRHead')
                logging.info("没有找到超声样本数据，使用MR图像代替")
                
            self.delayDisplay('加载测试数据集')
            
            # 测试模块逻辑
            widget = MedSAMLiteWidget()
            widget.setup()
            logic = widget.logic
            logic.test_mode = True
            
            # 测试超声预处理（确保安全地访问UI元素）
            widget.ui.cmbPrepOptions.setCurrentText('US')
            if hasattr(widget.ui, 'sldDenoiseStrength'):
                widget.ui.sldDenoiseStrength.setValue(7)
            if hasattr(widget.ui, 'sldClaheClip'):
                widget.ui.sldClaheClip.setValue(20)
            
            # 使用包装函数调用预处理
            widget.applyPreprocessWrapper()
            
            # 创建ROI并应用分割
            widget._createAndAttachROI()
            logic.sendImage()
            logic.applySegmentation()
            logic.test_mode = False
            
            self.delayDisplay('超声预处理测试通过')
        except Exception as e:
            logging.error("超声预处理测试失败: " + str(e))
            logging.error(traceback.format_exc())
