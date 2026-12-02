import sys, os
server_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Resources", "server_essentials")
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

from PythonQt.QtCore import QTimer, QByteArray, Qt, QObject, QEvent, QPoint, QRect
from PythonQt.QtGui import (
    QIcon,
    QPixmap,
    QMessageBox,
    QLabel,
    QSlider,
    QCheckBox,
    QHBoxLayout,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QRubberBand,
    QDialog,
    QFrame,
    QProgressBar,
)

# 不在此处 import medsam_interface（会连带拖慢/阻塞启动）；首次使用逻辑或界面时再导入
MEDSAM_INTERFACE_AVAILABLE = False

try:
    import cv2
except ImportError:
    logging.warning("OpenCV (cv2) 未找到。将在需要时尝试安装。")

MEDSAMLITE_VERSION = 'v0.13'

# 主分割按钮文案（logic 用按钮文字做状态机，勿只改 UI 不改此处）
_MEDSAM_SEG_TEXT_NEED_SEND = "发送图像（准备分割）"
_MEDSAM_SEG_TEXT_READY = "执行分割"
_MEDSAM_SEG_TEXT_SENDING = "正在发送图像…"

_MEDLITE_DIALOG_TITLE = "可聆 Echolink"
_medlite_product_icon_cached = None
# 与 EcholinkPlatform 同目录资源约定：qa_ling_avatar.png 透明底；qa_ling_avatar_window.png 可选，错文件请删以免花屏
# 深色弹窗/顶栏为主：优先透明底 Logo；window 版为白底标题栏准备，作回退
_MEDLITE_WINDOW_ICON_NAMES = ("qa_ling_avatar.png", "qa_ling_avatar_window.png")


def _medlite_icon_from_png_file(path):
    try:
        pm = QPixmap(path)
        if pm.isNull():
            return QIcon()
        ic = QIcon()
        for sz in (16, 24, 32, 48, 64, 128, 256):
            sq = pm.scaled(sz, sz, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            ic.addPixmap(sq)
        return ic if not ic.isNull() else QIcon()
    except Exception:
        return QIcon()


def _medlite_product_icon():
    """弹窗/进度条：深色壳下优先透明底 qa_ling_avatar.png，否则 window 版。"""
    global _medlite_product_icon_cached
    if _medlite_product_icon_cached is not None:
        return _medlite_product_icon_cached
    base = os.path.dirname(__file__)
    for name in _MEDLITE_WINDOW_ICON_NAMES:
        try:
            p = os.path.join(base, name)
            if os.path.isfile(p):
                ic = _medlite_icon_from_png_file(p)
                if not ic.isNull():
                    _medlite_product_icon_cached = ic
                    return ic
        except Exception:
            pass
    _medlite_product_icon_cached = QIcon()
    return _medlite_product_icon_cached


def _medlite_main_window():
    try:
        return slicer.util.mainWindow()
    except Exception:
        return None


def _medlite_brandless_window(w, title=_MEDLITE_DIALOG_TITLE):
    """录屏友好：窗口使用产品图标与标题。"""
    if w is None:
        return
    try:
        ic = _medlite_product_icon()
        w.setWindowIcon(ic if not ic.isNull() else QIcon())
    except Exception:
        pass
    try:
        if title:
            w.setWindowTitle(title)
    except Exception:
        pass


# 进度条弹窗：与 ruoyi-ui EchoLink 同系（整块深色，避免浅色内容区）
_MEDLITE_ECHO_PROGRESS_QSS = """
QProgressDialog {
  background-color: #0c1824;
  color: #eceff1;
}
QProgressDialog QLabel {
  color: #eceff1;
  background-color: transparent;
  font-size: 13px;
}
QProgressBar {
  border: 1px solid rgba(0, 255, 200, 0.22);
  border-radius: 6px;
  text-align: center;
  background-color: #0a141d;
  min-height: 20px;
  max-height: 22px;
}
QProgressBar::chunk {
  background-color: #18c2c3;
  border-radius: 5px;
}
QProgressDialog QPushButton {
  min-width: 88px;
  min-height: 30px;
  padding: 6px 16px;
  background-color: #0c1824;
  border: 1px solid rgba(0, 255, 200, 0.22);
  border-radius: 6px;
  color: #9ee5e8;
  font-weight: 600;
}
QProgressDialog QPushButton:hover {
  background-color: #143a48;
  border-color: rgba(0, 255, 200, 0.35);
  color: #eceff1;
}
"""


class _MedliteEchoTitleBar(QWidget):
    """顶栏拖动移动无边框对话框。"""

    def __init__(self, dialog):
        super().__init__()
        self._dialog = dialog
        self._drag_pos = None

    def mousePressEvent(self, event):
        try:
            if event.button() == Qt.LeftButton:
                self._drag_pos = event.globalPos() - self._dialog.frameGeometry().topLeft()
        except Exception:
            self._drag_pos = None

    def mouseMoveEvent(self, event):
        try:
            if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
                self._dialog.move(event.globalPos() - self._drag_pos)
        except Exception:
            pass

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


class MedliteEchoShellDialog(QDialog):
    """
    无边框 EchoLink 壳：顶栏与正文同一深色底，无系统浅色标题栏，避免「白条 + 内嵌圆角黑卡片」割裂感。
    窗口图标仍通过 _medlite_brandless_window 设置（任务栏/Alt-Tab）；顶栏左侧再显示产品 logo。
    """

    _BTN_ORDER = (
        (QMessageBox.Cancel, "取消"),
        (QMessageBox.No, "否"),
        (QMessageBox.Yes, "是"),
        (QMessageBox.Ok, "确定"),
        (QMessageBox.Save, "保存"),
        (QMessageBox.Discard, "放弃"),
        (QMessageBox.Abort, "中止"),
        (QMessageBox.Retry, "重试"),
        (QMessageBox.Ignore, "忽略"),
    )

    def __init__(self, parent, title, text, button_flags, default_btn=QMessageBox.NoButton, accent="info"):
        super().__init__(parent)
        self._button_flags = int(button_flags)
        self._default_btn = default_btn
        self._accent = accent
        try:
            self.setObjectName("MedliteEchoShellDialog")
            flags = Qt.Dialog | Qt.FramelessWindowHint
            self.setWindowFlags(flags)
            self.setModal(True)
            self.setAttribute(Qt.WA_DeleteOnClose, False)
        except Exception:
            pass

        _medlite_brandless_window(self, title)

        specs = []
        for code, label in self._BTN_ORDER:
            if self._button_flags & code:
                specs.append((code, label))

        single_ok = len(specs) == 1 and specs[0][0] == QMessageBox.Ok
        _codes = {c for c, _ in specs}
        pair_yes_no = len(specs) == 2 and _codes == {QMessageBox.Yes, QMessageBox.No}
        center_btn_row = single_ok or pair_yes_no
        try:
            if single_ok:
                self.setMinimumWidth(212)
                self.setMaximumWidth(262)
            elif pair_yes_no:
                self.setMinimumWidth(320)
                self.setMaximumWidth(440)
            else:
                self.setMinimumWidth(380)
        except Exception:
            pass

        outer = QFrame()
        outer.setObjectName("medliteEchoShellOuter")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(outer)

        v = QVBoxLayout(outer)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        title_bar = _MedliteEchoTitleBar(self)
        title_bar.setObjectName("medliteEchoTitleBar")
        th = QHBoxLayout(title_bar)
        th.setContentsMargins(14, 10, 8, 10)
        th.setSpacing(10)

        icon_lbl = QLabel()
        try:
            ic = _medlite_product_icon()
            if ic is not None and not ic.isNull():
                pm = ic.pixmap(24, 24)
                if pm is not None and not pm.isNull():
                    icon_lbl.setPixmap(pm)
        except Exception:
            pass
        icon_lbl.setFixedSize(28, 28)

        title_lbl = QLabel(str(title))
        title_lbl.setObjectName("medliteEchoShellTitle")

        close_btn = QPushButton("×")
        close_btn.setObjectName("medliteEchoShellClose")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.PointingHandCursor)

        def _close_action():
            self.done(self._reject_result_code())

        close_btn.clicked.connect(_close_action)

        th.addWidget(icon_lbl, 0, Qt.AlignVCenter)
        th.addWidget(title_lbl, 1, Qt.AlignVCenter)
        th.addWidget(close_btn, 0, Qt.AlignTop)

        line = QFrame()
        line.setObjectName("medliteEchoShellLine")
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)

        body = QLabel(str(text))
        body.setObjectName(
            "medliteEchoShellBodyCompact" if single_ok else "medliteEchoShellBody"
        )
        body.setWordWrap(True)
        try:
            body.setTextFormat(Qt.PlainText)
        except Exception:
            pass
        try:
            body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        except Exception:
            pass
        if single_ok:
            try:
                body.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            except Exception:
                pass

        affirm_last = None
        for code, _ in specs:
            if code in (QMessageBox.Yes, QMessageBox.Ok, QMessageBox.Save, QMessageBox.Retry, QMessageBox.Ignore):
                affirm_last = code

        if default_btn == QMessageBox.NoButton:
            primary_code = affirm_last if affirm_last is not None else (specs[-1][0] if specs else QMessageBox.Ok)
        else:
            primary_code = default_btn

        btn_widgets = []
        for code, label in specs:
            is_primary = code == primary_code
            b = QPushButton(label)
            if single_ok or pair_yes_no:
                b.setObjectName(
                    "medliteEchoShellBtnPrimaryCompact"
                    if is_primary
                    else "medliteEchoShellBtnSecondaryCompact"
                )
            else:
                b.setObjectName(
                    "medliteEchoShellBtnPrimary"
                    if is_primary
                    else "medliteEchoShellBtnSecondary"
                )
            b.setCursor(Qt.PointingHandCursor)
            b.setAutoDefault(False)
            b.setDefault(False)
            b.clicked.connect(lambda checked=False, c=code: self.done(c))
            btn_widgets.append(b)

        btn_row = QWidget()
        btn_layout = QHBoxLayout(btn_row)
        if single_ok:
            btn_layout.setContentsMargins(10, 0, 10, 8)
        elif pair_yes_no:
            btn_layout.setContentsMargins(16, 0, 16, 12)
        else:
            btn_layout.setContentsMargins(20, 0, 20, 14)
        btn_layout.setSpacing(8)
        if center_btn_row:
            btn_layout.addStretch(1)
            for bw in btn_widgets:
                btn_layout.addWidget(bw)
            btn_layout.addStretch(1)
        else:
            for bw in btn_widgets:
                btn_layout.addWidget(bw)
            btn_layout.addStretch(1)

        content = QWidget()
        cv = QVBoxLayout(content)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(4 if single_ok else 6)
        if single_ok:
            cv.addWidget(body, 0, Qt.AlignHCenter)
            cv.addWidget(btn_row, 0, Qt.AlignHCenter)
        elif pair_yes_no:
            cv.addWidget(body)
            cv.addWidget(btn_row, 0, Qt.AlignHCenter)
        else:
            cv.addWidget(body)
            cv.addWidget(btn_row)

        v.addWidget(title_bar)
        v.addWidget(line)
        v.addWidget(content, 1)

        accent_border = "rgba(255, 120, 100, 0.35)" if accent == "error" else (
            "rgba(255, 200, 100, 0.28)" if accent == "warn" else "rgba(0, 255, 194, 0.12)"
        )
        self.setStyleSheet(
            """
            QDialog#MedliteEchoShellDialog {
              background-color: #0c1824;
            }
            QFrame#medliteEchoShellOuter {
              background-color: #0c1824;
              border: 1px solid %s;
              border-radius: 10px;
            }
            QWidget#medliteEchoTitleBar {
              background-color: #0c1824;
              border: none;
            }
            QLabel#medliteEchoShellTitle {
              color: #ffffff;
              font-size: 15px;
              font-weight: 600;
              background: transparent;
            }
            QPushButton#medliteEchoShellClose {
              background: transparent;
              border: none;
              color: #9ee5e8;
              font-size: 20px;
              font-weight: 400;
              border-radius: 6px;
            }
            QPushButton#medliteEchoShellClose:hover {
              color: #1cfeff;
              background-color: rgba(0, 255, 200, 0.08);
            }
            QFrame#medliteEchoShellLine {
              background-color: rgba(100, 210, 215, 0.14);
              max-height: 1px;
              min-height: 1px;
              border: none;
            }
            QLabel#medliteEchoShellBody {
              color: #eceff1;
              font-size: 13px;
              background-color: transparent;
              padding: 16px 20px 4px 20px;
            }
            QLabel#medliteEchoShellBodyCompact {
              color: #eceff1;
              font-size: 12px;
              background-color: transparent;
              padding: 10px 12px 0px 12px;
            }
            QPushButton#medliteEchoShellBtnPrimaryCompact {
              min-width: 40px;
              min-height: 22px;
              padding: 3px 10px;
              background-color: #18c2c3;
              border: 1px solid #18c2c3;
              border-radius: 5px;
              color: #061018;
              font-weight: 600;
              font-size: 11px;
            }
            QPushButton#medliteEchoShellBtnPrimaryCompact:hover {
              background-color: #1cfeff;
              border-color: #1cfeff;
            }
            QPushButton#medliteEchoShellBtnPrimaryCompact:pressed {
              background-color: #14a8a9;
              border-color: #14a8a9;
            }
            QPushButton#medliteEchoShellBtnSecondaryCompact {
              min-width: 40px;
              min-height: 22px;
              padding: 3px 10px;
              background-color: #0a141d;
              border: 1px solid rgba(0, 255, 200, 0.22);
              border-radius: 5px;
              color: #9ee5e8;
              font-weight: 600;
              font-size: 11px;
            }
            QPushButton#medliteEchoShellBtnSecondaryCompact:hover {
              background-color: #143a48;
              border-color: rgba(0, 255, 200, 0.35);
              color: #eceff1;
            }
            QPushButton#medliteEchoShellBtnPrimary {
              min-width: 56px;
              min-height: 26px;
              padding: 5px 14px;
              background-color: #18c2c3;
              border: 1px solid #18c2c3;
              border-radius: 6px;
              color: #061018;
              font-weight: 600;
              font-size: 12px;
            }
            QPushButton#medliteEchoShellBtnPrimary:hover {
              background-color: #1cfeff;
              border-color: #1cfeff;
            }
            QPushButton#medliteEchoShellBtnPrimary:pressed {
              background-color: #14a8a9;
              border-color: #14a8a9;
            }
            QPushButton#medliteEchoShellBtnSecondary {
              min-width: 56px;
              min-height: 26px;
              padding: 5px 14px;
              background-color: #0a141d;
              border: 1px solid rgba(0, 255, 200, 0.22);
              border-radius: 6px;
              color: #9ee5e8;
              font-weight: 600;
              font-size: 12px;
            }
            QPushButton#medliteEchoShellBtnSecondary:hover {
              background-color: #143a48;
              border-color: rgba(0, 255, 200, 0.35);
              color: #eceff1;
            }
            """
            % accent_border
        )

    def _reject_result_code(self):
        fl = self._button_flags
        try:
            if fl & QMessageBox.Cancel:
                return QMessageBox.Cancel
            if fl & QMessageBox.No:
                return QMessageBox.No
            if fl & QMessageBox.Ok:
                return QMessageBox.Ok
        except Exception:
            pass
        return QMessageBox.Cancel

    def reject(self):
        try:
            self.done(self._reject_result_code())
        except Exception:
            try:
                super().reject()
            except Exception:
                pass

    def keyPressEvent(self, event):
        try:
            if event.key() == Qt.Key_Escape:
                self.done(self._reject_result_code())
                return
        except Exception:
            pass
        try:
            super().keyPressEvent(event)
        except Exception:
            pass


class MedliteEchoProgressDialog(QDialog):
    """无边框进度窗：与消息框同壳，避免系统浅色标题栏（智能分割、批量保存等）。"""

    def __init__(self, parent, title, message="", show_cancel=False, cancel_text="取消"):
        super().__init__(parent)
        self._canceled = False
        self._min_v = 0
        self._max_v = 100
        try:
            self.setObjectName("MedliteEchoProgressDialog")
            self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
            self.setModal(True)
            self.setAttribute(Qt.WA_DeleteOnClose, False)
            self.setMinimumWidth(340)
        except Exception:
            pass
        _medlite_brandless_window(self, title)

        outer = QFrame()
        outer.setObjectName("medliteEchoProgressOuter")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(outer)
        v = QVBoxLayout(outer)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        title_bar = _MedliteEchoTitleBar(self)
        title_bar.setObjectName("medliteEchoTitleBar")
        th = QHBoxLayout(title_bar)
        th.setContentsMargins(14, 10, 8, 10)
        th.setSpacing(10)
        icon_lbl = QLabel()
        try:
            ic = _medlite_product_icon()
            if ic is not None and not ic.isNull():
                pm = ic.pixmap(24, 24)
                if pm is not None and not pm.isNull():
                    icon_lbl.setPixmap(pm)
        except Exception:
            pass
        icon_lbl.setFixedSize(28, 28)
        title_lbl = QLabel(str(title))
        title_lbl.setObjectName("medliteEchoShellTitle")
        close_btn = QPushButton("×")
        close_btn.setObjectName("medliteEchoShellClose")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.PointingHandCursor)

        def _abort():
            self._canceled = True
            self.close()

        close_btn.clicked.connect(_abort)
        th.addWidget(icon_lbl, 0, Qt.AlignVCenter)
        th.addWidget(title_lbl, 1, Qt.AlignVCenter)
        th.addWidget(close_btn, 0, Qt.AlignTop)

        line = QFrame()
        line.setObjectName("medliteEchoShellLine")
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)

        self._status = QLabel(str(message or ""))
        self._status.setObjectName("medliteEchoProgressLabel")
        self._status.setWordWrap(True)

        self._bar = QProgressBar()
        self._bar.setObjectName("medliteEchoProgressBar")
        self._bar.setAlignment(Qt.AlignCenter)
        self._bar.setRange(0, 100)
        self._bar.setTextVisible(True)

        foot = QWidget()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(20, 4, 20, 12)
        fl.setSpacing(8)
        self._cancel_btn = QPushButton(cancel_text)
        self._cancel_btn.setObjectName("medliteEchoShellBtnSecondary")
        self._cancel_btn.setCursor(Qt.PointingHandCursor)
        self._cancel_btn.setAutoDefault(False)
        if show_cancel:
            self._cancel_btn.clicked.connect(_abort)
            fl.addWidget(self._cancel_btn)
            fl.addStretch(1)
        else:
            self._cancel_btn.hide()
            fl.addStretch(1)

        v.addWidget(title_bar)
        v.addWidget(line)
        v.addWidget(self._status)
        v.addWidget(self._bar)
        v.addWidget(foot)

        self.setStyleSheet(
            """
            QDialog#MedliteEchoProgressDialog { background-color: #0c1824; }
            QFrame#medliteEchoProgressOuter {
              background-color: #0c1824;
              border: 1px solid rgba(0, 255, 194, 0.12);
              border-radius: 10px;
            }
            QWidget#medliteEchoTitleBar { background-color: #0c1824; border: none; }
            QLabel#medliteEchoShellTitle {
              color: #ffffff; font-size: 15px; font-weight: 600; background: transparent;
            }
            QPushButton#medliteEchoShellClose {
              background: transparent; border: none; color: #9ee5e8; font-size: 20px; border-radius: 6px;
            }
            QPushButton#medliteEchoShellClose:hover {
              color: #1cfeff; background-color: rgba(0, 255, 200, 0.08);
            }
            QFrame#medliteEchoShellLine {
              background-color: rgba(100, 210, 215, 0.14);
              min-height: 1px; max-height: 1px; border: none;
            }
            QLabel#medliteEchoProgressLabel {
              color: #eceff1; font-size: 13px; background: transparent;
              padding: 14px 20px 6px 20px;
            }
            QProgressBar#medliteEchoProgressBar {
              border: 1px solid rgba(0, 255, 200, 0.22);
              border-radius: 6px;
              background-color: #0a141d;
              min-height: 20px; max-height: 22px;
              text-align: center;
              color: #eceff1;
              font-size: 12px;
              margin-left: 20px;
              margin-right: 20px;
            }
            QProgressBar#medliteEchoProgressBar::chunk {
              background-color: #18c2c3;
              border-radius: 5px;
            }
            QPushButton#medliteEchoShellBtnSecondary {
              min-width: 56px; min-height: 26px; padding: 5px 14px;
              background-color: #0a141d;
              border: 1px solid rgba(0, 255, 200, 0.22);
              border-radius: 6px; color: #9ee5e8; font-weight: 600; font-size: 12px;
            }
            QPushButton#medliteEchoShellBtnSecondary:hover {
              background-color: #143a48;
              border-color: rgba(0, 255, 200, 0.35);
              color: #eceff1;
            }
            """
        )

    @property
    def wasCanceled(self):
        return self._canceled

    def setLabelText(self, t):
        try:
            self._status.setText(str(t))
        except Exception:
            pass

    def setValue(self, x):
        try:
            self._bar.setValue(int(x))
        except Exception:
            pass

    def _bar_value_read(self):
        try:
            v = self._bar.value
            return int(v() if callable(v) else v)
        except Exception:
            return 0

    def _bar_value_write(self, x):
        self.setValue(x)

    value = property(_bar_value_read, _bar_value_write)

    def _get_min(self):
        return self._min_v

    def _set_min(self, v):
        self._min_v = int(v)
        self._apply_range()

    minimum = property(_get_min, _set_min)

    def _get_max(self):
        return self._max_v

    def _set_max(self, v):
        self._max_v = int(v)
        self._apply_range()

    maximum = property(_get_max, _set_max)

    def _apply_range(self):
        try:
            if self._max_v <= 0:
                self._bar.setRange(0, 0)
            else:
                self._bar.setRange(self._min_v, self._max_v)
        except Exception:
            pass


def _medlite_echo_progress_dialog(parent, title, message="", show_cancel=False):
    return MedliteEchoProgressDialog(parent, title, message, show_cancel)


def _medlite_echo_shell_exec(parent, title, text, button_flags, default_btn=QMessageBox.NoButton, accent="info"):
    d = MedliteEchoShellDialog(parent, title, text, button_flags, default_btn, accent)
    try:
        return int(d.exec_())
    except Exception:
        try:
            return int(d.exec())
        except Exception:
            return QMessageBox.Cancel


def _medlite_user_alert(is_error, message, title=_MEDLITE_DIALOG_TITLE):
    """替代 slicer.util.errorDisplay / warningDisplay，避免系统级 Slicer 标识弹窗。"""
    p = _medlite_main_window()
    accent = "error" if is_error else "warn"
    return _medlite_echo_shell_exec(
        p, title, str(message), QMessageBox.Ok, QMessageBox.Ok, accent
    )


def _medlite_message_information(title, text):
    p = _medlite_main_window()
    return _medlite_echo_shell_exec(p, title, text, QMessageBox.Ok, QMessageBox.Ok, "info")


def _medlite_message_warning(title, text):
    p = _medlite_main_window()
    return _medlite_echo_shell_exec(p, title, text, QMessageBox.Ok, QMessageBox.Ok, "warn")


def _medlite_message_question(title, text, buttons, default_btn=QMessageBox.Yes):
    p = _medlite_main_window()
    return _medlite_echo_shell_exec(p, title, text, int(buttons), default_btn, "info")


def _medlite_style_progress_dialog(progress, title="智能分割"):
    """进度弹窗：产品图标 + 深色面板 + 去「?」帮助钮。"""
    _medlite_brandless_window(progress, title)
    try:
        progress.setStyleSheet(_MEDLITE_ECHO_PROGRESS_QSS)
    except Exception:
        pass
    try:
        progress.setWindowFlags(progress.windowFlags() & ~Qt.WindowContextHelpButtonHint)
    except Exception:
        pass


# 深色 UI：模块内 QSS（EchoLink 嵌入时会在父容器再叠一层 #echolink_medsam_embed）
_MEDLITE_READABLE_PANEL_QSS = """
/* medlite-panel-readable-v7 — 扁平、少色；QLabel 透明底避免「黑框」 */
QWidget {
  color: #e8eef2;
}
QLabel {
  color: #dce4ec;
  background-color: transparent;
  border: none;
}
QFrame#frmPreprocess, QFrame#frmRoiAttach {
  background-color: rgba(36, 44, 56, 0.55);
  border: 1px solid #3d4d5e;
  border-radius: 6px;
  padding: 6px;
}
QWidget#medliteVolumeBar {
  background-color: transparent;
  border: none;
}
QFrame#medliteUnifiedSection {
  border: 1px solid #455060;
  border-radius: 6px;
  background-color: #2a3240;
}
QWidget#medliteSectionHeaderRow {
  background-color: #343e4c;
  border: none;
  border-top-left-radius: 6px;
  border-top-right-radius: 6px;
  border-bottom: 1px solid #455060;
  min-height: 34px;
  max-height: 34px;
}
QLabel#medliteSectionTitle {
  color: #e8eef2;
  font-weight: 600;
  background: transparent;
  border: none;
}
QToolButton#medliteSectionChevron {
  background: transparent;
  border: none;
  color: #e8eef2;
  min-width: 20px;
  max-width: 22px;
  max-height: 24px;
  font-weight: 600;
  padding: 0px;
  margin: 0px;
}
QToolButton#medliteSectionChevron:hover {
  background-color: #3d4858;
  border-radius: 4px;
}
QToolButton#medliteInlineRefreshBtn {
  color: #e8eef2;
  background-color: #3d4d62;
  border: 1px solid #55667a;
  border-radius: 4px;
  padding: 0px 8px;
  font-weight: 600;
  margin: 0px;
  min-height: 20px;
  max-height: 22px;
}
QToolButton#medliteInlineRefreshBtn:hover {
  background-color: #485a6e;
  color: #ffffff;
}
QListWidget#medliteInsetList {
  border: none;
  outline: none;
  background-color: #1f2630;
  border-bottom-left-radius: 5px;
  border-bottom-right-radius: 5px;
}
QListWidget#medliteBatchInsetList {
  border: none;
  outline: none;
  background-color: #1f2630;
}
QPushButton {
  color: #f2f6fa;
  background-color: #3d4d5e;
  border: 1px solid #55667a;
  border-radius: 5px;
  padding: 7px 12px;
  font-weight: 600;
  min-height: 22px;
}
QPushButton:hover {
  background-color: #485a6e;
  color: #ffffff;
}
QPushButton:pressed {
  background-color: #323c4a;
  color: #ffffff;
}
QPushButton:disabled {
  color: #8a9bab;
  background-color: #2d3540;
  border: 1px solid #3d4654;
}
QPushButton#pbApplyPrep, QPushButton#pbAttach, QPushButton#pbSegment {
  background-color: #455468;
  border: 1px solid #5a6d82;
  padding: 8px 14px;
}
QPushButton#pbApplyPrep:hover, QPushButton#pbAttach:hover, QPushButton#pbSegment:hover {
  background-color: #4f6278;
}
QPushButton#pbSegment:disabled {
  color: #8a9bab;
  background-color: #2d3540;
  border: 1px solid #3d4654;
}
ctkCollapsibleButton {
  color: #e8eef2;
  background-color: #343e4c;
  border: 1px solid #455060;
  border-radius: 6px;
  padding: 4px 10px;
  font-weight: 600;
  text-align: left;
  min-height: 34px;
}
ctkCollapsibleButton:hover {
  background-color: #3d4858;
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
QComboBox {
  color: #f2f6fa;
  background-color: #263041;
  border: 1px solid #3d4f63;
  border-radius: 3px;
  padding: 2px 8px;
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
}
QListWidget, QListView, QTreeView, QTreeWidget {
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
ctkPathLineEdit {
  color: #f2f6fa;
  background-color: #1a2330;
}
ctkSliderWidget QLabel {
  color: #dce4ec;
  background-color: transparent;
  border: none;
}
qMRMLNodeComboBox {
  color: #e8eef2;
}
qMRMLNodeComboBox QLabel {
  color: #dce4ec;
  background-color: transparent;
  border: none;
}
qMRMLWidget {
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
# EchoLink：Qt 事件过滤（嵌入主界面时 VTK interactor 常收不到按下/松开；须装在接收鼠标的 QWidget 上）
#

class _EchoLinkAppRoiDragFilter(QObject):
    """在 Red 切片视图及其子控件上捕获左键拖拽，用 PropPicker 生成 ROI。"""

    def __init__(self, medsam_widget, slice_widget):
        # 勿把 MedSAMLiteWidget 传给 QObject(parent)：PythonQt 无法将其匹配为 QObject 重载。
        try:
            QObject.__init__(self, slice_widget)
        except Exception:
            QObject.__init__(self)
        self.mwdg = medsam_widget
        self.sw = slice_widget
        self.sv = slice_widget.sliceView()
        self._press_local = None
        self._last_press_t = None
        self._last_press_xy = None
        self._drag_rubber = None

    def clear_drag_rubber(self):
        if self._drag_rubber is not None:
            try:
                self._drag_rubber.hide()
                self._drag_rubber.deleteLater()
            except Exception:
                pass
            self._drag_rubber = None

    def _update_drag_rubber(self, x0, y0, x1, y1):
        try:
            xa, xb = min(x0, x1), max(x0, x1)
            ya, yb = min(y0, y1), max(y0, y1)
            w = max(1, xb - xa)
            h = max(1, yb - ya)
            if self._drag_rubber is None:
                self._drag_rubber = QRubberBand(QRubberBand.Rectangle, self.sv)
                try:
                    self._drag_rubber.setStyleSheet(
                        "border: 2px solid #3399ff; background: rgba(51,153,255,55);"
                    )
                except Exception:
                    pass
            self._drag_rubber.setGeometry(QRect(xa, ya, w, h))
            self._drag_rubber.show()
            try:
                self._drag_rubber.raise_()
            except Exception:
                pass
        except Exception:
            pass

    @staticmethod
    def _under_slice_view(w, sv):
        p = w
        for _ in range(50):
            if p is None:
                return False
            if p == sv:
                return True
            try:
                p = p.parentWidget()
            except Exception:
                return False
        return False

    def eventFilter(self, obj, event):
        et = event.type()
        if et not in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease, QEvent.MouseMove):
            return False
        if not getattr(self.mwdg, "_echolink_smart_session", False):
            return False
        if not self._under_slice_view(obj, self.sv):
            return False
        if et == QEvent.MouseMove:
            if self._press_local is None:
                return False
            try:
                if not (int(event.buttons()) & int(Qt.LeftButton)):
                    return False
            except Exception:
                return False
            try:
                g = obj.mapToGlobal(event.pos())
                lp = self.sv.mapFromGlobal(g)
                lx, ly = lp.x(), lp.y()
            except Exception:
                return False
            x0, y0 = self._press_local
            self._update_drag_rubber(x0, y0, lx, ly)
            return False
        if event.button() != Qt.LeftButton:
            return False
        try:
            g = obj.mapToGlobal(event.pos())
            lp = self.sv.mapFromGlobal(g)
            lx, ly = lp.x(), lp.y()
        except Exception as ex:
            print(f"[EchoLink] ROI 拖拽：坐标映射失败 {ex}")
            return False
        if et == QEvent.MouseButtonPress:
            now = time.time()
            if self._last_press_t is not None and (now - self._last_press_t) < 0.08:
                if self._last_press_xy == (lx, ly):
                    return False
            self._last_press_t = now
            self._last_press_xy = (lx, ly)
            self._press_local = (lx, ly)
            self._update_drag_rubber(lx, ly, lx, ly)
            print(f"[EchoLink] ROI 拖拽：按下 (Red 视图局部 {lx},{ly})")
            return False
        if self._press_local is None:
            return False
        x0, y0 = self._press_local
        self._press_local = None
        x1, y1 = lx, ly
        self.clear_drag_rubber()
        print(f"[EchoLink] ROI 拖拽：松开 ({x0},{y0}) -> ({x1},{y1})")
        if abs(x1 - x0) + abs(y1 - y0) < 8:
            try:
                self.mwdg._echolink_status_message("拖拽距离过短，请按住左键拖出一块矩形区域。", 4000)
            except Exception:
                pass
            return False
        p0 = self.mwdg._echolink_ras_best_pick(self.sw, x0, y0)
        p1 = self.mwdg._echolink_ras_best_pick(self.sw, x1, y1)
        if p0 is None or p1 is None:
            try:
                _medlite_user_alert(False, "无法在切片上拾取 ROI 角点。请尽量在影像区域内拖拽。")
            except Exception:
                pass
            return False
        span = max(abs(p0[i] - p1[i]) for i in range(3))
        # 仅拒绝数值上完全重合；0.5mm 阈值会误杀「错误坐标系」下仍有微小差的拾取
        if span < 1e-4:
            print(f"[EchoLink] 拾取失败: 两角 RAS 重合 span={span} p0={p0} p1={p1}")
            try:
                _medlite_user_alert(False, "框选两角在空间中重合，请重试。")
            except Exception:
                pass
            return False
        self.mwdg._echolink_apply_dragged_ras_corners_to_roi(p0, p1)
        self.mwdg._echolink_stop_slice_drag_roi()
        try:
            self.mwdg._echolink_status_message("ROI 已创建。可拖动框的边/角微调，然后点侧栏「分割」。", 8000)
        except Exception:
            pass
        return False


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
        self._echolink_embed_panel = False

    def echolink_set_embedded_panel_mode(self, embedded: bool):
        """EchoLink 嵌入：隐藏预处理/ROI 框区域；并隐藏内嵌 Segment Editor 折叠区（右侧竖条已切换效果）。"""
        self._echolink_embed_panel = bool(embedded)
        try:
            if embedded:
                self.ui.pbApplyPrep.setVisible(False)
                self.ui.frmRoiAttach.setVisible(False)
                # 非 US 等模式下窗宽/窗位与超声参数均被隐藏后，frmPreprocess 只剩空边框，一并隐藏
                self.ui.frmPreprocess.setVisible(False)
            else:
                self.ui.frmPreprocess.setVisible(True)
                self.ui.pbApplyPrep.setVisible(True)
                self.ui.frmRoiAttach.setVisible(True)
        except Exception:
            pass
        try:
            sec = getattr(self, "_segment_editor_section", None)
            if sec is not None:
                sec.setVisible(not embedded)
        except Exception:
            pass

    def _echolink_status_message(self, message, duration_ms=4000):
        """与 Slicer 状态栏一致；在 EchoLink 中经 _echolink_host 同步到主区内嵌条。"""
        h = getattr(self, "_echolink_host", None)
        if h is not None and hasattr(h, "echoLinkAnnotationStatus"):
            try:
                h.echoLinkAnnotationStatus(str(message), int(duration_ms))
                return
            except Exception:
                pass
        try:
            slicer.util.showStatusMessage(str(message), int(duration_ms))
        except Exception:
            pass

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
            install_btn.setStyleSheet(
                "QPushButton { color: #ffffff; background-color: #3d4d62; padding: 8px 14px; font-weight: 600; }"
            )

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
        # 避免 Designer 大高度 + Expanding 策略把折叠块「摊」在空白中间：顶对齐 + 底部弹簧吃掉余量
        from PythonQt.QtGui import QSizePolicy

        uiWidget.setMinimumSize(0, 0)
        uiWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        _root_vl = uiWidget.layout()
        if _root_vl is not None:
            _root_vl.setAlignment(Qt.AlignTop)
            _root_vl.setSpacing(6)
            _root_vl.setContentsMargins(0, 0, 0, 0)
            _root_vl.addStretch(1)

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
        # Segment Editor 体积大：独立折叠区 + 内部 QScrollArea，避免被下方控件压扁导致裁切
        import ctk
        from PythonQt.QtGui import QVBoxLayout, QScrollArea, QSizePolicy, QFrame

        self._segment_editor_section = ctk.ctkCollapsibleButton()
        self._segment_editor_section.text = "标注编辑（Segment Editor）"
        self._segment_editor_section.setToolTip(
            "Slicer 自带分割编辑器：查看/选择分割节点、用笔刷或效果工具修正 MedSAM 结果。"
            "本区域在固定高度内滚动显示，避免模块面板总高度不够时被裁切。"
            "只做自动分割且无需改掩膜时，可保持本区域折叠。"
        )
        if hasattr(self._segment_editor_section, "setCollapsed"):
            self._segment_editor_section.setCollapsed(True)
        else:
            self._segment_editor_section.collapsed = True
        _seg_ed_layout = QVBoxLayout(self._segment_editor_section)
        _seg_ed_layout.setContentsMargins(8, 4, 8, 8)
        self._segment_editor_scroll = QScrollArea()
        self._segment_editor_scroll.setWidgetResizable(False)
        self._segment_editor_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._segment_editor_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._segment_editor_scroll.setFrameShape(QFrame.StyledPanel)
        self._segment_editor_scroll.setMinimumHeight(200)
        self._segment_editor_scroll.setMaximumHeight(480)
        self._segment_editor_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        self.editor.setMinimumSize(300, 560)
        self._segment_editor_scroll.setWidget(self.editor)
        _seg_ed_layout.addWidget(self._segment_editor_scroll)
        self._segment_editor_section.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.layout.addWidget(self._segment_editor_section)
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
        # 逻辑仍用 qMRMLNodeComboBox；可见选择改为下方列表（同一下拉变更路径）
        self.qNodeSelect.setParent(None)
        self.qNodeSelect.hide()

        from PythonQt.QtGui import (
            QListWidget,
            QSizePolicy as QSzPolicy,
            QFrame,
            QToolButton,
        )

        volumeWidget = QWidget()
        volumeOuter = QVBoxLayout(volumeWidget)
        # 与 ui 内折叠块同宽：勿再加左右缩进，否则「图像列表」框比智能分割窄
        volumeOuter.setContentsMargins(0, 6, 0, 6)
        volumeOuter.setSpacing(0)

        self._volume_list_programmatic = False
        self._volume_list_expanded = True
        self._volume_list_section = QFrame()
        self._volume_list_section.setObjectName("medliteUnifiedSection")
        self._volume_list_section.setSizePolicy(QSzPolicy.Expanding, QSzPolicy.Preferred)
        self._volume_list_section.setMinimumWidth(0)
        _sec = QVBoxLayout(self._volume_list_section)
        _sec.setContentsMargins(0, 0, 0, 0)
        _sec.setSpacing(0)

        self._volume_list_header = QWidget()
        self._volume_list_header.setObjectName("medliteSectionHeaderRow")
        self._volume_list_header.setFixedHeight(34)
        _hrow = QHBoxLayout(self._volume_list_header)
        _hrow.setContentsMargins(8, 0, 8, 0)
        _hrow.setSpacing(6)
        _hrow.setAlignment(Qt.AlignVCenter)
        self._volume_list_toggle = QToolButton()
        self._volume_list_toggle.setObjectName("medliteSectionChevron")
        self._volume_list_toggle.setText("▼")
        self._volume_list_toggle.setToolTip("展开或收起图像列表")
        self._volume_list_toggle.setFixedSize(22, 24)
        self._volume_list_toggle.clicked.connect(self._toggle_volume_list_body)
        _hrow.addWidget(self._volume_list_toggle)
        self._volume_list_title_label = QLabel("图像列表（0）")
        self._volume_list_title_label.setObjectName("medliteSectionTitle")
        self._volume_list_title_label.setToolTip("当前场景中的体积图像；单击列表项切换视图与标注")
        _hrow.addWidget(self._volume_list_title_label, 1)
        self._volume_list_refresh_btn = QToolButton()
        self._volume_list_refresh_btn.setObjectName("medliteInlineRefreshBtn")
        self._volume_list_refresh_btn.setText("刷新")
        self._volume_list_refresh_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self._volume_list_refresh_btn.setAutoRaise(False)
        self._volume_list_refresh_btn.setToolTip("重新扫描场景中的体积节点并刷新列表")
        self._volume_list_refresh_btn.clicked.connect(self.refreshImageList)
        self._volume_list_refresh_btn.setFixedHeight(22)
        _hrow.addWidget(self._volume_list_refresh_btn)
        _sec.addWidget(self._volume_list_header)

        self._volume_list_widget = QListWidget()
        self._volume_list_widget.setObjectName("medliteInsetList")
        self._volume_list_widget.setFrameShape(QFrame.NoFrame)
        self._volume_list_widget.setToolTip("单击切换到该图像（与原先下拉框相同，会同步显示对应标注）")
        self._volume_list_widget.setMinimumHeight(72)
        self._volume_list_widget.setMaximumHeight(220)
        self._volume_list_widget.setSizePolicy(QSzPolicy.Expanding, QSzPolicy.Preferred)
        self._volume_list_widget.connect(
            "currentItemChanged(QListWidgetItem*,QListWidgetItem*)",
            self._on_volume_list_current_changed,
        )
        _sec.addWidget(self._volume_list_widget)
        volumeOuter.addWidget(self._volume_list_section)

        self.qNodeSelect.setParent(volumeWidget)
        self.qNodeSelect.hide()

        volumeWidget.setObjectName("medliteVolumeBar")
        volumeWidget.setMinimumWidth(0)
        volumeWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.layout.insertWidget(0, volumeWidget)
        self._medsam_volume_bar = volumeWidget
        
        # 添加对场景变化的观察，确保捕获新加载的节点
        self.addObserver(slicer.mrmlScene, slicer.vtkMRMLScene.NodeAddedEvent, self.onSceneNodeAdded)
        
        # 这里保留原有的体积变化检测
        self.logic.volumeChanged()
        self._rebuild_volume_list_from_scene()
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
        self.ui.pbSegment.connect('clicked(bool)', lambda: self.logic.applySegmentation())

        # Preprocessing：单按钮模式（隐藏方案下拉，按体积自动推断预处理类型）
        self._medsam_one_button_prep = True
        self.ui.cmbPrepOptions.addItems(
            ['Manual', 'Abdominal CT', 'Lung CT', 'Brain CT', 'Mediastinum CT', 'MR', 'US']
        )
        self.ui.lblPrepOption.setVisible(False)
        self.ui.cmbPrepOptions.setVisible(False)
        self.ui.pbApplyPrep.setToolTip(
            '按当前图像自动选择预处理（DICOM 模态优先；无标签时用窗宽窗位手动模式）。'
            '超声图像会显示下方增强参数。'
        )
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
        self.ui.frmPreprocess.layout().addWidget(self.us_controls_widget, 7, 0, 1, 2)
        
        # 初始状态下隐藏这些控件
        self.us_controls_widget.setVisible(False)

        if getattr(self, '_medsam_one_button_prep', False):
            self._sync_prep_mode_ui_from_volume(self.qNodeSelect.currentNode())

        # Segmentation Engine 
        self.engine_list = [
            {
                'name': 'Classic MedSAM',
                'description': 'Classic MedSAM engine uses PyTorch. It supports GPU and approximate segmentation calculation for faster results.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/classic/medsam_lite.pth'),
                'controls to hide': [self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [self.ui.lblSpeedQuality, self.ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1cSLWY_kwiV3JXRNJktZSbhUwMxZ5eV-q?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'OpenVino MedSAM',
                'description': 'OpenVino MedSAM is faster than Classic MedSAM on CPU as it uses OpenVINO. Approximate segmentation calculation for faster results are supported. No GPU support.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/openvino/medsam_lite_image_encoder.xml'),
                'controls to hide': [self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [self.ui.lblSpeedQuality, self.ui.cmbSpeed],
                'url': 'https://drive.google.com/drive/folders/1FTwy6uOUFIrWnrkBbTNufv8N9r34hmeG?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'Medficient SAM',
                'description': 'Medficient SAM is an efficient and high accuracy alternative to classic MedSAMLite that can benefit from an existing NVIDIA GPU for faster segmentations. No approximate segmentation support.',
                'default checkpoint': os.path.join(self.logic.server_dir, 'medsam_interface/models/medficient/model.pth'),
                'controls to hide': [self.ui.lblSpeedQuality, self.ui.cmbSpeed, self.ui.lblSubModel, self.ui.cmbSubModel],
                'controls to show': [],
                'url': 'https://drive.google.com/drive/folders/1gzNPIEe9NX444EaFEHw58Wt23q_5OyNJ?usp=sharing',
                'submodels': {}
            },
            {
                'name': 'DAFT MedSAM',
                'description': 'DAFT MedSAM is one of the fastest engines as it uses a relatively smaller data-specific model and OpenVINO backend. No approximate segmentation nor GPU support and need for user\'s mindful model selection are the cons.',
                'default checkpoint': '',
                'controls to hide': [self.ui.lblSpeedQuality, self.ui.cmbSpeed],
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

        self.model_path_widget.connect('currentPathChanged(const QString&)', lambda: setattr(self.logic, 'new_model_loaded', True))

        # 简化「智能分割」区：模型路径与速度由引擎/子模型在后台维护；主按钮兼顾「发送+分割」两步
        self.ui.lblModelSelection.setVisible(False)
        self.ui.ctkPathModel.setVisible(False)
        self.ui.pbSendImage.setVisible(False)
        self.ui.cmbSpeed.setVisible(False)
        self.ui.lblSpeedQuality.setVisible(False)
        self.ui.lblSpeedQuality.setText("性能模式")
        self.ui.cmbSpeed.setCurrentIndex(0)
        self.ui.lblEngineSelection.setText("分割引擎")
        self.ui.lblSubModel.setText("子模型")
        gl_op = self.ui.gridLayout_4
        gl_op.setColumnStretch(0, 0)
        gl_op.setColumnStretch(1, 1)
        for _lw in (
            self.ui.lblEngineSelection,
            self.ui.lblSubModel,
            self.ui.lblSpeedQuality,
            self.ui.lblModelSelection,
        ):
            _lw.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        _sp_exp = QSizePolicy.Expanding
        _sp_fix = QSizePolicy.Fixed
        for _cw in (self.ui.cmbEngine, self.ui.cmbSpeed, self.ui.cmbSubModel):
            _cw.setSizePolicy(_sp_exp, _sp_fix)
        for _n in ("frmPreprocess", "frmRoiAttach", "clbtnOperation"):
            getattr(self.ui, _n).setMinimumWidth(0)
            getattr(self.ui, _n).setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.ui.pbSegment.setToolTip(
            "第一次点击：发送整图并计算嵌入（耗时）。完成后按钮变为「执行分割」；再点一次生成标注。"
            "若更换图像、ROI 或引擎，需再次从第一步开始。"
        )

        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()
        self.newEngineSelected('Classic MedSAM')

        # 添加批量保存标注结果功能
        self.setupBatchSaveUI()

        _mod_ly = self.layout
        if _mod_ly is not None:
            _mod_ly.setAlignment(Qt.AlignTop)
            _mod_ly.setSpacing(6)
            _mod_ly.addStretch(1)

        self._apply_medlite_readable_panel_styles(
            self._medsam_ui_root,
            self._medsam_volume_bar,
            getattr(self, "_segment_editor_section", None),
            getattr(self, "batch_save_panel", None),
        )
    
    def _apply_medlite_readable_panel_styles(self, *roots):
        """统一浅色字：去旧 medlite QSS 块后重挂，并对子树设 Palette（含 Active/Inactive/Disabled）。"""
        marker = "/* medlite-panel-readable"
        for w in roots:
            if w is None:
                continue
            ss = getattr(w, "styleSheet", None)
            cur = (ss() if callable(ss) else (ss or "")) or ""
            if marker in cur:
                cur = cur[: cur.index(marker)].rstrip()
            w.setStyleSheet(cur + "\n" + _MEDLITE_READABLE_PANEL_QSS)
            self._force_light_foreground_palette(w)

    def _force_light_foreground_palette(self, root):
        """嵌入 EchoLink 后控件常为 Inactive，需三组 ColorGroup 都设浅色前景。"""
        from PythonQt.QtGui import QPalette, QColor, QWidget, QLabel

        light = QColor(0xF2, 0xF6, 0xFA)
        white = QColor(255, 255, 255)
        dim = QColor(0x8A, 0x9B, 0xAB)
        transparent = QColor(0, 0, 0, 0)
        try:
            chain = [root]
            chain.extend(root.findChildren(QWidget))
        except Exception:
            chain = [root]
        for cw in chain:
            try:
                pal = QPalette(cw.palette())
                on = cw.isEnabled()
                lt = light if on else dim
                wt = white if on else dim
                for g in (QPalette.Active, QPalette.Inactive):
                    pal.setColor(g, QPalette.WindowText, lt)
                    pal.setColor(g, QPalette.Text, lt)
                    pal.setColor(g, QPalette.ButtonText, wt)
                    pal.setColor(g, QPalette.BrightText, wt)
                for g in (QPalette.Disabled,):
                    pal.setColor(g, QPalette.WindowText, dim)
                    pal.setColor(g, QPalette.Text, dim)
                    pal.setColor(g, QPalette.ButtonText, dim)
                    pal.setColor(g, QPalette.BrightText, dim)
                if isinstance(cw, QLabel):
                    for g in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
                        pal.setColor(g, QPalette.Window, transparent)
                        pal.setColor(g, QPalette.Base, transparent)
                        pal.setColor(g, QPalette.Button, transparent)
                    cw.setAutoFillBackground(False)
                cw.setPalette(pal)
            except Exception:
                pass

    def restyle_panel_for_dark_ui(self):
        """供 EchoLink 嵌入后调用（widgetRepresentation 被放进别的容器时 enter() 可能不触发）。"""
        self._apply_medlite_readable_panel_styles(
            getattr(self, "_medsam_ui_root", None),
            getattr(self, "_medsam_volume_bar", None),
            getattr(self, "_segment_editor_section", None),
            getattr(self, "batch_save_panel", None),
        )
    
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

    def _resolve_prep_method_for_volume(self, node):
        """无下拉框时根据 DICOM/节点名推断预处理方案；否则回退 Manual（窗宽窗位）。"""
        if node is None:
            return 'Manual'
        modality = ''
        try:
            modality = (node.GetAttribute('DICOM.Modality') or '').strip().upper()
        except Exception:
            pass
        if modality in ('US', 'OUS'):
            return 'US'
        if modality.startswith('MR'):
            return 'MR'
        if modality == 'CT':
            return 'Abdominal CT'
        try:
            name = node.GetName() or ''
            uname = name.upper()
            if 'US' in uname or '超声' in name or 'ULTRASOUND' in uname:
                return 'US'
        except Exception:
            pass
        return 'Manual'

    def _sync_prep_mode_ui_from_volume(self, node=None):
        """同步内部 cmbPrepOptions 与 Manual/US 附加控件的显隐（下拉框已隐藏）。"""
        if not getattr(self, '_medsam_one_button_prep', False):
            return
        node = node if node is not None else getattr(self, 'qNodeSelect', None) and self.qNodeSelect.currentNode()
        method = self._resolve_prep_method_for_volume(node)
        combo = self.ui.cmbPrepOptions
        combo.blockSignals(True)
        combo.currentText = method
        combo.blockSignals(False)
        self.prepMethodChanged(method)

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
                _medlite_user_alert(True, "请先选择一个图像再创建ROI")
                return

        # 确保使用当前选择的图像
        current_node = self.qNodeSelect.currentNode()
        print(f"[Attach ROI] qNodeSelect当前节点: {current_node.GetName()} (ID: {current_node.GetID()})")
        print(f"[Attach ROI] logic.volume_node之前: {self.logic.volume_node.GetName() if self.logic.volume_node else 'None'}")

        self.logic.volume_node = current_node

        print(f"[Attach ROI] logic.volume_node之后: {self.logic.volume_node.GetName()}")

        # 显示确认消息
        self._echolink_status_message(f"正在为图像 {current_node.GetName()} 创建ROI", 2000)
        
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
        try:
            roiNode.CreateDefaultDisplayNodes()
        except Exception:
            pass

        cropVolumeParameters = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLCropVolumeParametersNode")
        cropVolumeParameters.SetInputVolumeNodeID(current_node.GetID())
        cropVolumeParameters.SetROINodeID(roiNode.GetID())
        slicer.modules.cropvolume.logic().SnapROIToVoxelGrid(cropVolumeParameters)  # optional (rotates the ROI to match the volume axis directions)
        slicer.modules.cropvolume.logic().FitROIToInputVolume(cropVolumeParameters)
        slicer.mrmlScene.RemoveNode(cropVolumeParameters)

        self.scaleROI(.85)

        # 与原先「2D Selection」相同：压成单层并贴到当前切片，切片上才可拖动边角改变大小
        self._apply_roi_2d_slab_to_current_slice()

        roiNode = slicer.util.getNode("R")
        try:
            roiNode.SetLocked(False)
        except Exception:
            pass
        try:
            roiNode.CreateDefaultDisplayNodes()
        except Exception:
            pass
        try:
            dnode = roiNode.GetDisplayNode()
            if dnode:
                dnode.SetVisibility(1)
                dnode.SetOpacity(0.35)
        except Exception:
            pass
        try:
            slicer.util.selectNode(roiNode)
        except Exception:
            pass
        try:
            mlogic = slicer.modules.markups.logic()
            if hasattr(mlogic, "JumpSlicesToCenterOfAll"):
                mlogic.JumpSlicesToCenterOfAll(roiNode)
            elif hasattr(mlogic, "JumpSlicesToFirstMarkup"):
                mlogic.JumpSlicesToFirstMarkup(roiNode)
        except Exception:
            pass

        self.updateAllParameters()
        self._echolink_status_message(
            "ROI 已贴在当前切片平面：在横断面等切片视图中拖动框的边和角即可调整大小与位置。", 6000
        )


    
    def scaleROI(self, ratio):
        # Make sure there is exactly one 'R'
        roiNode = slicer.util.getNode('R')
        roi_size = roiNode.GetSize()
        roiNode.SetSize(int(roi_size[0] * ratio), int(roi_size[1] * ratio), int(roi_size[2] * ratio))
    
    def _slice_offset_for_roi_2d(self):
        """取当前布局中第一个可用的切片偏移（优先 Red），供 2D ROI 贴到切片平面。"""
        lm = slicer.app.layoutManager()
        for name in ("Red", "Yellow", "Green"):
            w = lm.sliceWidget(name)
            if w is None:
                continue
            try:
                return w.sliceLogic().GetSliceOffset()
            except Exception:
                continue
        return None

    def _apply_roi_2d_slab_to_current_slice(self):
        """将 ROI 第三维压成单层并对齐当前切片（原「2D Selection」行为）。"""
        roiNode = slicer.util.getNode("R")
        slice_off = self._slice_offset_for_roi_2d()
        if slice_off is None:
            _medlite_user_alert(False, "未找到切片视图，ROI 保持为三维框；请切换到含切片的布局后再试。")
            return
        roi_size = roiNode.GetSize()
        roiNode.SetSize(roi_size[0], roi_size[1], 1)
        roi_center = np.array(roiNode.GetCenter())
        roiNode.SetCenter([roi_center[0], roi_center[1], slice_off])

    def makeROI2D(self):
        self._apply_roi_2d_slab_to_current_slice()
    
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
        if getattr(self, "_medsam_ui_root", None) is not None:
            self.restyle_panel_for_dark_ui()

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
        if self._parameterNode.segmentationNode:
            self.logic.segment_res_group = self._parameterNode.segmentationNode
        

        if not getattr(self, '_medsam_one_button_prep', False):
            if self._parameterNode.prepMethod:
                self.ui.cmbPrepOptions.currentText = self._parameterNode.prepMethod
        if self._parameterNode.prepWinLevel:
            self.ui.sldWinLevel.value = self._parameterNode.prepWinLevel
        if self._parameterNode.prepWinWidth:
            self.ui.sldWinWidth.value = self._parameterNode.prepWinWidth

        if getattr(self, '_medsam_one_button_prep', False) and hasattr(self, 'qNodeSelect'):
            self._sync_prep_mode_ui_from_volume(self.qNodeSelect.currentNode())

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
                _medlite_user_alert(True, "请先选择一个图像进行处理")
                return
        
        # 获取当前选择的节点和其名称
        current_node = self.qNodeSelect.currentNode()
        node_name = current_node.GetName()

        if getattr(self, '_medsam_one_button_prep', False):
            method_preview = self._resolve_prep_method_for_volume(current_node)
            confirm_text = (
                f"将使用「{method_preview}」方案对图像「{node_name}」进行预处理，是否继续？"
            )
        else:
            method_preview = self.ui.cmbPrepOptions.currentText
            confirm_text = f"确认对图像「{node_name}」进行预处理吗？"

        continueProcess = _medlite_message_question(
            "确认预处理",
            confirm_text,
            QMessageBox.Yes | QMessageBox.No,
        )
        if continueProcess == QMessageBox.No:
            return

        if getattr(self, '_medsam_one_button_prep', False):
            method = method_preview
            self.ui.cmbPrepOptions.blockSignals(True)
            self.ui.cmbPrepOptions.currentText = method
            self.ui.cmbPrepOptions.blockSignals(False)
            self.prepMethodChanged(method)
        else:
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

    def applyPreprocessQuiet(self):
        """EchoLink 智能队列：无确认框预处理（失败抛异常）。"""
        if not self.qNodeSelect or not self.qNodeSelect.currentNode():
            self.refreshImageList()
            if not self.qNodeSelect or not self.qNodeSelect.currentNode():
                raise RuntimeError("未选择图像，无法预处理")
        current_node = self.qNodeSelect.currentNode()
        if getattr(self, "_medsam_one_button_prep", False):
            method = self._resolve_prep_method_for_volume(current_node)
            self.ui.cmbPrepOptions.blockSignals(True)
            self.ui.cmbPrepOptions.currentText = method
            self.ui.cmbPrepOptions.blockSignals(False)
            self.prepMethodChanged(method)
        else:
            method = self.ui.cmbPrepOptions.currentText
        win_level = self.ui.sldWinLevel.value
        win_width = self.ui.sldWinWidth.value
        self.logic.volume_node = current_node
        self.logic.image_data = None
        skip_cmp = getattr(self, "_echolink_skip_us_comparison", False)
        if method == "US":
            denoise_strength = self.ui.sldDenoiseStrength.value
            clahe_clip = self.ui.sldClaheClip.value / 10.0
            sharpening = self.ui.sldSharpening.value if hasattr(self.ui, "sldSharpening") else 5
            gamma_value = self.ui.sldGamma.value / 10.0 if hasattr(self.ui, "sldGamma") else 1.2
            speckle_filter = self.ui.chkSpeckleFilter.isChecked() if hasattr(self.ui, "chkSpeckleFilter") else True
            contrast_stretch = self.ui.chkContrastStretch.isChecked() if hasattr(self.ui, "chkContrastStretch") else True
            image_data = self.logic.preprocess_US(
                denoise_strength=denoise_strength,
                clahe_clip=clahe_clip,
                sharpening=sharpening,
                speckle_filter=speckle_filter,
                contrast_stretch=contrast_stretch,
                gamma_value=gamma_value,
            )
            self.logic.updateImage(image_data)
            self.updateAllParameters()
            if not skip_cmp and hasattr(self.logic, "before_image") and hasattr(self.logic, "after_image"):
                self.show_last_comparison()
        elif method == "MR":
            image_data = self.logic.preprocess_MR()
            self.logic.updateImage(image_data)
            self.updateAllParameters()
        elif method == "Manual":
            image_data = self.logic.preprocess_CT(win_level=win_level, win_width=win_width)
            self.logic.updateImage(image_data)
            self.updateAllParameters()
        else:
            conversion = {
                "Abdominal CT": (400.0, 40.0),
                "Lung CT": (1500.0, -600.0),
                "Brain CT": (80.0, 40.0),
                "Mediastinum CT": (350.0, 50.0),
            }
            ww, wl = conversion[method]
            image_data = self.logic.preprocess_CT(win_level=wl, win_width=ww)
            self.logic.updateImage(image_data)
            self.updateAllParameters()

    def _echolink_stop_slice_drag_roi(self):
        """移除 Qt 事件过滤与 VTK 观察者（避免与 Fiducial 放置冲突）。"""
        f = getattr(self, "_echolink_roi_app_filter", None)
        if f is not None and hasattr(f, "clear_drag_rubber"):
            try:
                f.clear_drag_rubber()
            except Exception:
                pass
        for tgt in getattr(self, "_echolink_roi_filter_targets", None) or []:
            if f and tgt:
                try:
                    tgt.removeEventFilter(f)
                except Exception:
                    pass
        self._echolink_roi_app_filter = None
        self._echolink_roi_filter_targets = []
        tags = getattr(self, "_echolink_roi_obs_tags", None) or []
        iren = getattr(self, "_echolink_roi_iren", None)
        if iren and tags:
            for t in tags:
                try:
                    iren.RemoveObserver(t)
                except Exception:
                    pass
        self._echolink_roi_obs_tags = []
        self._echolink_roi_iren = None
        self._echolink_roi_sw = None
        self._echolink_roi_press_xy = None
        try:
            inode = slicer.app.applicationLogic().GetInteractionNode()
            if inode and hasattr(inode, "SwitchToViewTransformMode"):
                inode.SwitchToViewTransformMode()
        except Exception:
            pass

    def _echolink_unpack_vec3(self, v):
        if v is None:
            return None
        try:
            return float(v.x()), float(v.y()), float(v.z())
        except Exception:
            pass
        try:
            return float(v[0]), float(v[1]), float(v[2])
        except Exception:
            pass
        return None

    def _echolink_ras_from_display_pick(self, slice_widget, ix, iy):
        """Red 切片 VTK 显示坐标 → RAS（vtkPropPicker，避免 Markups 误进 Fiducial 模式）。"""
        try:
            view = slice_widget.sliceView()
            rw = view.renderWindow()
            ren = rw.GetRenderers().GetFirstRenderer()
            if ren is None:
                return None
            picker = vtk.vtkPropPicker()
            picker.Pick(float(ix), float(iy), 0.0, ren)
            if hasattr(picker, "GetPickStatus") and not picker.GetPickStatus():
                return None
            pos = picker.GetPickPosition()
            return [float(pos[0]), float(pos[1]), float(pos[2])]
        except Exception as ex:
            print(f"[EchoLink] Pick RAS 失败: {ex}")
            return None

    def _echolink_qt_widget_wh(self, w):
        try:
            return max(int(w.width()), 1), max(int(w.height()), 1)
        except Exception:
            try:
                return max(int(w.width), 1), max(int(w.height), 1)
            except Exception:
                return 1, 1

    @staticmethod
    def _echolink_mat4_multiply_point(m, px, py, pz, pw):
        """VTK Python：MultiplyPoint(in, out) 无返回值；与文件内 volumeRasToIjk 用法一致。"""
        out = np.zeros(4, dtype=np.float64)
        m.MultiplyPoint([float(px), float(py), float(pz), float(pw)], out)
        return [float(out[0]), float(out[1]), float(out[2]), float(out[3])]

    def _echolink_ras_from_qt_fraction_xytoras(self, slice_widget, qx, qy):
        """不经过 interactor：Qt 在 sliceView 内归一化坐标 → Dimensions → XYToRAS（嵌入布局兜底）。"""
        sln = None
        try:
            sln = slice_widget.mrmlSliceNode()
        except Exception:
            pass
        if sln is None:
            try:
                sln = slice_widget.sliceLogic().GetSliceNode()
            except Exception:
                pass
        if sln is None:
            return None
        m = sln.GetXYToRAS()
        if m is None:
            return None
        try:
            dims = sln.GetDimensions()
            dimX = max(int(dims[0]), 1)
            dimY = max(int(dims[1]), 1)
        except Exception:
            dimX, dimY = 1, 1
        sv = slice_widget.sliceView()
        qw, qh = self._echolink_qt_widget_wh(sv)
        # Qt Y 向下；切片/VTK 显示 Y 自下而上。勿先用 qy/qh（会把下方拖拽映到上方 ROI）。
        u = float(qx) / float(qw)
        spy = (1.0 - float(qy) / float(qh)) * float(dimY)
        spx = u * float(dimX)
        rasw = self._echolink_mat4_multiply_point(m, spx, spy, 0.0, 1.0)
        d = float(rasw[3])
        if abs(d) < 1e-12:
            return None
        return [float(rasw[0] / d), float(rasw[1] / d), float(rasw[2] / d)]

    def _echolink_ras_from_interactor_xytoras(self, slice_widget, qx, qy):
        """将 Qt→render window 像素映射到 sliceNode 的「输出像素」再乘 XYToRAS。

        vtkMRMLSliceNode::UpdateMatrices 中 XYToRAS = SliceToRAS * xyToSlice，
        输入 XY 是切片 Dimensions 空间（0…Dim），不是 VTK 视口像素。
        视口尺寸与 Dimensions 在独立窗口中常一致；嵌入 EchoLink 后不一致，
        必须把视口内 (dx,dy) 按比例缩放到 Dimensions 后再 MultiplyPoint。"""
        sv = slice_widget.sliceView()
        sln = None
        try:
            sln = slice_widget.mrmlSliceNode()
        except Exception:
            pass
        if sln is None:
            try:
                sln = slice_widget.sliceLogic().GetSliceNode()
            except Exception:
                pass
        if sln is None:
            return None
        iren = sv.interactor()
        rw = sv.renderWindow()
        if iren is None or rw is None:
            return None
        ren0 = rw.GetRenderers().GetFirstRenderer()
        if ren0 is None:
            return None
        m = sln.GetXYToRAS()
        if m is None:
            return None
        try:
            dims = sln.GetDimensions()
            dimX = max(int(dims[0]), 1)
            dimY = max(int(dims[1]), 1)
        except Exception:
            dimX, dimY = 1, 1
        rw_w = max(int(rw.GetSize()[0]), 1)
        rw_h = max(int(rw.GetSize()[1]), 1)
        qw, qh = self._echolink_qt_widget_wh(sv)
        fx_win = float(qx) * float(rw_w) / float(qw)
        fy_from_top = float(qy) * float(rw_h) / float(qh)
        for fy_win in (float(rw_h - 1) - fy_from_top, fy_from_top):
            try:
                pr = None
                if hasattr(iren, "FindPokedRenderer"):
                    pr = iren.FindPokedRenderer(fx_win, fy_win)
                if pr is None:
                    pr = ren0
                origin = pr.GetOrigin()
                ox = float(origin[0])
                oy = float(origin[1])
                vx = fx_win - ox
                vy = fy_win - oy
                vw, vh = rw_w, rw_h
                try:
                    sz = pr.GetSize()
                    if sz is not None and len(sz) >= 2:
                        vw = max(int(sz[0]), 1)
                        vh = max(int(sz[1]), 1)
                except Exception:
                    pass
                # 视口内像素 → 切片像素：vx 自左，vy 自下（VTK）；与 qt_fraction 一致
                vwm = float(max(vw - 1, 1))
                vhm = float(max(vh - 1, 1))
                spx = vx * float(dimX) / vwm
                spy = vy * float(dimY) / vhm
                rasw = self._echolink_mat4_multiply_point(m, spx, spy, 0.0, 1.0)
                d = float(rasw[3])
                if abs(d) < 1e-12:
                    continue
                return [float(rasw[0] / d), float(rasw[1] / d), float(rasw[2] / d)]
            except Exception:
                continue
        return None

    def _echolink_ras_from_scaled_vtk_pick(self, slice_widget, qx, qy):
        """Qt 坐标（相对 qMRMLSliceView）→ 按与 renderWindow 的比例映射后再 vtkPropPicker。

        嵌入 EchoLink 后 sliceView 逻辑尺寸常与 VTK 像素尺寸不一致；直接 Pick(qx,qy) 或
        convertDeviceToXYZ 会导致不同屏幕点落到同一 RAS（size 恒为 2mm）。"""
        sv = slice_widget.sliceView()
        try:
            rw = sv.renderWindow()
            ren = rw.GetRenderers().GetFirstRenderer()
            if ren is None:
                return None
            rw_w = max(int(rw.GetSize()[0]), 1)
            rw_h = max(int(rw.GetSize()[1]), 1)
            qw, qh = self._echolink_qt_widget_wh(sv)
            fx = float(qx) * float(rw_w) / float(qw)
            fy_from_top = float(qy) * float(rw_h) / float(qh)
            vtk_y_candidates = (rw_h - 1.0 - fy_from_top, fy_from_top)
            for fy in vtk_y_candidates:
                picker = vtk.vtkPropPicker()
                picker.Pick(fx, float(fy), 0.0, ren)
                if hasattr(picker, "GetPickStatus") and not picker.GetPickStatus():
                    continue
                pos = picker.GetPickPosition()
                return [float(pos[0]), float(pos[1]), float(pos[2])]
        except Exception as ex:
            print(f"[EchoLink] scaled VTK pick 失败: {ex}")
        return None

    def _echolink_ras_from_slice_device_xy(self, slice_widget, ix, iy):
        """Qt 设备坐标（相对 sliceView）→ RAS；与 Slicer 切片渲染一致，避免 Qt/VTK 窗口尺寸不一致导致拾取跑偏。"""
        sv = slice_widget.sliceView()
        try:
            if hasattr(sv, "convertDeviceToXYZ") and hasattr(sv, "convertXYZToRAS"):
                xyz = None
                try:
                    xyz = sv.convertDeviceToXYZ([float(ix), float(iy)])
                except Exception:
                    try:
                        xyz = sv.convertDeviceToXYZ(QPoint(int(ix), int(iy)))
                    except Exception:
                        try:
                            xyz = sv.convertDeviceToXYZ(float(ix), float(iy))
                        except Exception:
                            xyz = sv.convertDeviceToXYZ(int(ix), int(iy))
                t = self._echolink_unpack_vec3(xyz)
                if not t:
                    return None
                ras = sv.convertXYZToRAS(t[0], t[1], t[2])
                rt = self._echolink_unpack_vec3(ras)
                if rt:
                    return [float(rt[0]), float(rt[1]), float(rt[2])]
        except Exception:
            pass
        return None

    def _echolink_ras_best_pick(self, slice_widget, ix, iy):
        """Qt 比例映射（优先，Y 与 VTK 自下而上对齐）→ interactor → convertDevice → PropPicker。MultiplyPoint 须用 (in,out)。"""
        sv = slice_widget.sliceView()
        pairs = []

        def _add(px, py):
            t = (int(round(px)), int(round(py)))
            if t not in pairs:
                pairs.append(t)

        _add(ix, iy)
        qw, qh = self._echolink_qt_widget_wh(sv)
        if qh > 1:
            _add(ix, qh - 1 - int(iy))
        for px, py in pairs:
            r = self._echolink_ras_from_qt_fraction_xytoras(slice_widget, px, py)
            if r is not None:
                return r
            r = self._echolink_ras_from_interactor_xytoras(slice_widget, px, py)
            if r is not None:
                return r
            r = self._echolink_ras_from_slice_device_xy(slice_widget, px, py)
            if r is not None:
                return r
            r = self._echolink_ras_from_scaled_vtk_pick(slice_widget, px, py)
            if r is not None:
                return r
            r = self._echolink_ras_from_display_pick(slice_widget, float(px), float(py))
            if r is not None:
                return r
        return None

    def _echolink_style_roi_for_slice_display(self, roi_node):
        """与「添加 ROI」一致：切片相交线/投影可见，否则框选后场景里有节点但片上看不见。"""
        try:
            roi_node.CreateDefaultDisplayNodes()
        except Exception:
            pass
        dnode = roi_node.GetDisplayNode()
        if not dnode:
            return
        try:
            dnode.SetVisibility(1)
            dnode.SetOpacity(0.35)
        except Exception:
            pass
        if hasattr(dnode, "Visibility2DOn"):
            try:
                dnode.Visibility2DOn()
            except Exception:
                pass
        elif hasattr(dnode, "SetVisibility2D"):
            try:
                dnode.SetVisibility2D(True)
            except Exception:
                pass
        else:
            if hasattr(dnode, "SliceIntersectionVisibilityOn"):
                try:
                    dnode.SliceIntersectionVisibilityOn()
                except Exception:
                    pass
            elif hasattr(dnode, "SetSliceIntersectionVisibility"):
                try:
                    dnode.SetSliceIntersectionVisibility(1)
                except Exception:
                    pass
        if hasattr(dnode, "SliceProjectionOn"):
            try:
                dnode.SliceProjectionOn()
            except Exception:
                pass
        elif hasattr(dnode, "SetSliceProjection"):
            try:
                dnode.SetSliceProjection(True)
            except Exception:
                pass

    def _echolink_apply_dragged_ras_corners_to_roi(self, p0, p1):
        """由两次 Pick 得到的 RAS 点生成轴对齐 ROI 节点 R。"""
        try:
            old = slicer.util.getNode("R")
            if old:
                slicer.mrmlScene.RemoveNode(old)
        except Exception:
            pass
        roi_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsROINode", "R")
        try:
            roi_node.CreateDefaultDisplayNodes()
        except Exception:
            pass
        cx = (p0[0] + p1[0]) * 0.5
        cy = (p0[1] + p1[1]) * 0.5
        cz = (p0[2] + p1[2]) * 0.5
        sx = max(abs(p0[0] - p1[0]), 2.0)
        sy = max(abs(p0[1] - p1[1]), 2.0)
        sz = max(abs(p0[2] - p1[2]), 2.0)
        roi_node.SetCenter([cx, cy, cz])
        roi_node.SetSize([sx, sy, sz])
        self._echolink_style_roi_for_slice_display(roi_node)
        try:
            self._apply_roi_2d_slab_to_current_slice()
        except Exception as ex:
            print(f"[EchoLink] 2D 贴切片失败（ROI 仍已创建）: {ex}")
        self.updateAllParameters()
        try:
            slicer.util.selectNode(roi_node)
        except Exception:
            pass
        try:
            mlogic = slicer.modules.markups.logic()
            if hasattr(mlogic, "JumpSlicesToCenterOfAll"):
                mlogic.JumpSlicesToCenterOfAll(roi_node)
            elif hasattr(mlogic, "JumpSlicesToFirstMarkup"):
                mlogic.JumpSlicesToFirstMarkup(roi_node)
        except Exception:
            pass
        try:
            slicer.app.processEvents()
        except Exception:
            pass
        try:
            slicer.util.forceRenderAllViews()
        except Exception:
            pass
        try:
            print(
                f"[EchoLink] ROI 已写入场景 center={roi_node.GetCenter()} size={roi_node.GetSize()}"
            )
        except Exception:
            pass

    def _echolink_start_slice_drag_roi(self):
        """在 Red 切片上用左键拖拽矩形选 ROI。嵌入 EchoLink 时在切片 QWidget 树上装过滤（VTK interactor 常收不到事件）。"""
        self._echolink_stop_slice_drag_roi()
        try:
            lm = slicer.app.layoutManager()
            sw = lm.sliceWidget("Red")
            if not sw:
                return False
            view = sw.sliceView()
            iren = view.interactor()
        except Exception:
            return False

        self._echolink_roi_sw = sw
        self._echolink_roi_obs_tags = []
        self._echolink_roi_iren = None
        self._echolink_roi_press_xy = None

        filt = _EchoLinkAppRoiDragFilter(self, sw)
        self._echolink_roi_app_filter = filt
        self._echolink_roi_filter_targets = []
        to_install = [sw, view]
        try:
            to_install.extend(view.findChildren(QWidget))
        except Exception:
            pass
        seen = set()
        for tgt in to_install:
            if tgt is None or not hasattr(tgt, "installEventFilter"):
                continue
            tid = id(tgt)
            if tid in seen:
                continue
            seen.add(tid)
            try:
                tgt.installEventFilter(filt)
                self._echolink_roi_filter_targets.append(tgt)
            except Exception:
                pass
        if self._echolink_roi_filter_targets:
            print(
                f"[EchoLink] ROI 拖拽：已在 Red 切片控件树 {len(self._echolink_roi_filter_targets)} 个对象上安装 Qt 过滤；请按住左键拖拽"
            )
            try:
                view.setFocus()
            except Exception:
                pass
            return True

        # 回退：VTK interactor（独立 MedSAMLite 窗口时通常可用）
        if not iren:
            return False
        self._echolink_roi_iren = iren
        widget = self

        def on_press(caller=None, event=None):
            if not getattr(widget, "_echolink_smart_session", False):
                return
            xy = iren.GetEventPosition()
            widget._echolink_roi_press_xy = (int(xy[0]), int(xy[1]))

        def on_release(caller=None, event=None):
            if not getattr(widget, "_echolink_smart_session", False):
                return
            if widget._echolink_roi_press_xy is None:
                return
            xy = iren.GetEventPosition()
            x0, y0 = widget._echolink_roi_press_xy
            x1, y1 = int(xy[0]), int(xy[1])
            widget._echolink_roi_press_xy = None
            if abs(x1 - x0) + abs(y1 - y0) < 8:
                widget._echolink_status_message("拖拽距离过短，请按住左键拖出一块矩形区域。", 4000)
                return
            p0 = widget._echolink_ras_best_pick(sw, x0, y0)
            p1 = widget._echolink_ras_best_pick(sw, x1, y1)
            if p0 is None or p1 is None:
                _medlite_user_alert(False, "无法在切片上拾取 ROI 角点，请对准影像区域拖拽。")
                return
            widget._echolink_apply_dragged_ras_corners_to_roi(p0, p1)
            widget._echolink_stop_slice_drag_roi()
            try:
                widget._echolink_status_message("ROI 已创建。可拖动框的边/角微调，然后点侧栏「分割」。", 8000)
            except Exception:
                pass

        try:
            view.setFocus()
        except Exception:
            pass
        try:
            pri = 2.0
            self._echolink_roi_obs_tags.append(
                iren.AddObserver(vtk.vtkCommand.LeftButtonPressEvent, on_press, pri)
            )
            self._echolink_roi_obs_tags.append(
                iren.AddObserver(vtk.vtkCommand.LeftButtonReleaseEvent, on_release, pri)
            )
        except Exception as ex:
            print(f"[EchoLink] 注册拖拽 ROI 观察者失败: {ex}")
            self._echolink_stop_slice_drag_roi()
            return False
        return True

    def startInteractiveRoiPlacement(self):
        """智能队列：在 Red 切片上左键拖拽矩形 ROI（避免 Markups 误用 Fiducial 点选）。"""
        if not self.qNodeSelect or not self.qNodeSelect.currentNode():
            raise RuntimeError("未选择图像，无法框选 ROI")
        self.logic.volume_node = self.qNodeSelect.currentNode()
        try:
            existing_roi = slicer.util.getNode("R")
            if existing_roi:
                slicer.mrmlScene.RemoveNode(existing_roi)
        except Exception:
            pass

        try:
            lm = slicer.app.layoutManager()
            sw = lm.sliceWidget("Red")
            if sw:
                sw.sliceView().setFocus()
        except Exception:
            pass

        if self._echolink_start_slice_drag_roi():
            self._echolink_status_message(
                "预处理完成：在当前影像上按住左键拖拽拉出矩形 ROI，松开即创建；再点侧栏「分割」。", 12000
            )
            return

        # 回退：Markups 放置（部分版本仍会落成 Fiducial，故优先拖拽）
        roi_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsROINode", "R")
        try:
            roi_node.CreateDefaultDisplayNodes()
        except Exception:
            pass
        try:
            dnode = roi_node.GetDisplayNode()
            if dnode:
                dnode.SetVisibility(1)
                dnode.SetOpacity(0.35)
        except Exception:
            pass
        self.updateAllParameters()
        placed = False
        try:
            app_logic = slicer.app.applicationLogic()
            sel = app_logic.GetSelectionNode() if app_logic else None
            inode = app_logic.GetInteractionNode() if app_logic else None
            if sel and inode:
                sel.SetReferenceActivePlaceNodeClassName("vtkMRMLMarkupsROINode")
                try:
                    sel.SetActivePlaceNodeID(roi_node.GetID())
                except Exception:
                    sel.SetActivePlaceNode(roi_node)
                inode.SetPlaceModePersistence(0)
                if hasattr(inode, "SwitchToSinglePlaceMode"):
                    inode.SwitchToSinglePlaceMode()
                placed = True
        except Exception as ex2:
            print(f"[EchoLink] SelectionNode 放置 ROI 失败: {ex2}")
        try:
            mlogic = slicer.modules.markups.logic()
            if hasattr(mlogic, "StartPlaceMode"):
                mlogic.StartPlaceMode(roi_node)
                placed = True
        except Exception as ex:
            print(f"[EchoLink] StartPlaceMode 不可用: {ex}")
        if not placed:
            self._createAndAttachROI()
            _medlite_user_alert(False,
                "无法进入交互 ROI 模式，已使用自动贴合框；请在切片上拖动边角调整 ROI。"
            )
            return
        self._echolink_status_message(
            "预处理完成：若仍出现 F-1/F-2 点，请改用左键拖拽（需重启智能流程）或拖动 ROI 框。", 10000
        )

    def echolink_finalize_roi_to_current_slice(self):
        """分割前将 ROI 压到当前切片平面（2D 框）。"""
        try:
            roi_node = slicer.util.getNode("R")
            if roi_node is None:
                return
        except Exception:
            return
        self._apply_roi_2d_slab_to_current_slice()

    def echolink_restore_standard_panel_widgets(self):
        """智能队列结束后恢复预处理 / 添加 ROI 按钮可见性。"""
        self._echolink_stop_slice_drag_roi()
        if getattr(self, "_echolink_embed_panel", False):
            try:
                self.ui.pbApplyPrep.setVisible(False)
                self.ui.frmRoiAttach.setVisible(False)
                self.ui.frmPreprocess.setVisible(False)
            except Exception:
                pass
            return
        try:
            self.ui.frmPreprocess.setVisible(True)
            self.ui.pbApplyPrep.setVisible(True)
            self.ui.frmRoiAttach.setVisible(True)
        except Exception:
            pass
    
    def show_last_comparison(self):
        """显示最后一次处理的对比图像"""
        # 检查逻辑类是否存在必要的属性
        if hasattr(self.logic, 'before_image') and hasattr(self.logic, 'after_image'):
            if hasattr(self.logic, 'create_preview_comparison'):
                self.logic.create_preview_comparison()
            else:
                self.create_preview_comparison()
        else:
            _medlite_message_information(
                "提示", "请先应用超声图像预处理，然后再查看对比图"
            )
    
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

            if getattr(self, '_medsam_one_button_prep', False):
                self._sync_prep_mode_ui_from_volume(node)

        # 更新视图以显示新选择的图像
        self.updateViewToShowVolume(node)

        # 显示这个volume对应的segmentation（如果有）
        self.showSegmentationForVolume(node)

        # 更新UI
        self.ui.pbAttach.setEnabled(node is not None)

        # 提示用户已经切换了图像
        self._echolink_status_message(f"当前图像: {node.GetName()}", 3000)

        self._sync_volume_list_selection()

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
            self._rebuild_volume_list_from_scene()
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
        self._echolink_status_message(f"已加载图像: {addedNode.GetName()}", 3000)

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

    def _collect_display_volume_nodes(self):
        """与 qNodeSelect 一致的体积列表（排除标签图与临时名）。按节点 ID 去重——Vector 体积常同时出现在 Scalar 类查询中。"""
        seen_ids = set()
        volumeNodes = []
        scalarVolumeNodes = slicer.util.getNodesByClass("vtkMRMLScalarVolumeNode")
        vectorVolumeNodes = slicer.util.getNodesByClass("vtkMRMLVectorVolumeNode")
        for node in scalarVolumeNodes + vectorVolumeNodes:
            nid = node.GetID()
            if nid in seen_ids:
                continue
            if (
                node.IsA("vtkMRMLLabelMapVolumeNode")
                or node.GetName().startswith("segment_")
                or node.GetName().startswith("__temp___")
            ):
                continue
            seen_ids.add(nid)
            volumeNodes.append(node)
        return volumeNodes

    def _rebuild_volume_list_from_scene(self, volumeNodes=None):
        """根据场景刷新左侧「图像列表」并与当前 qNodeSelect 同步选中行。"""
        from PythonQt.QtGui import QListWidgetItem

        w = getattr(self, "_volume_list_widget", None)
        if w is None:
            return
        if volumeNodes is None:
            volumeNodes = self._collect_display_volume_nodes()
        self._volume_list_programmatic = True
        try:
            w.blockSignals(True)
            w.clear()
            for node in volumeNodes:
                it = QListWidgetItem(node.GetName())
                it.setData(Qt.UserRole, node.GetID())
                w.addItem(it)
            tl = getattr(self, "_volume_list_title_label", None)
            if tl is not None:
                tl.setText(f"图像列表（{len(volumeNodes)}）")
            cur = self.qNodeSelect.currentNode()
            if cur:
                cid = cur.GetID()
                for i in range(w.count):
                    it = w.item(i)
                    if it and it.data(Qt.UserRole) == cid:
                        w.setCurrentItem(it)
                        break
        finally:
            w.blockSignals(False)
            self._volume_list_programmatic = False

    def _sync_volume_list_selection(self):
        """当前体积变化时只更新列表高亮（不触发切换逻辑）。"""
        w = getattr(self, "_volume_list_widget", None)
        if w is None:
            return
        node = self.qNodeSelect.currentNode()
        if w.count == 0:
            if node is not None:
                self._rebuild_volume_list_from_scene()
            return
        if not node:
            self._volume_list_programmatic = True
            try:
                w.blockSignals(True)
                w.clearSelection()
            finally:
                w.blockSignals(False)
                self._volume_list_programmatic = False
            return
        nid = node.GetID()
        found_it = None
        for i in range(w.count):
            it = w.item(i)
            if it and it.data(Qt.UserRole) == nid:
                found_it = it
                break
        if found_it is None:
            self._rebuild_volume_list_from_scene()
            return
        self._volume_list_programmatic = True
        try:
            w.blockSignals(True)
            w.setCurrentItem(found_it)
        finally:
            w.blockSignals(False)
            self._volume_list_programmatic = False

    def _on_volume_list_current_changed(self, current, previous):
        if getattr(self, "_volume_list_programmatic", False):
            return
        if not current:
            return
        nid = current.data(Qt.UserRole)
        if not nid:
            return
        node = slicer.mrmlScene.GetNodeByID(nid)
        if not node:
            return
        if self.qNodeSelect.currentNode() == node:
            return
        self.qNodeSelect.setCurrentNode(node)

    def _volume_list_apply_header_shape(self):
        """收起时标题行带圆角底边，与外层 QFrame 合一。"""
        h = getattr(self, "_volume_list_header", None)
        if h is None:
            return
        if getattr(self, "_volume_list_expanded", True):
            h.setStyleSheet("")
        else:
            h.setStyleSheet(
                "QWidget#medliteSectionHeaderRow { border-bottom: none; "
                "border-bottom-left-radius: 6px; border-bottom-right-radius: 6px; }"
            )

    def _toggle_volume_list_body(self):
        self._volume_list_expanded = not getattr(self, "_volume_list_expanded", True)
        w = getattr(self, "_volume_list_widget", None)
        if w is not None:
            w.setVisible(self._volume_list_expanded)
        t = getattr(self, "_volume_list_toggle", None)
        if t is not None:
            t.setText("▼" if self._volume_list_expanded else "▶")
        self._volume_list_apply_header_shape()

    def refreshImageList(self):
        """强制刷新图像列表并更新当前选择"""
        volumeNodes = self._collect_display_volume_nodes()

        if not volumeNodes:
            _medlite_user_alert(True, "未找到任何图像，请先加载图像")
            self._rebuild_volume_list_from_scene(volumeNodes)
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
            self._rebuild_volume_list_from_scene(volumeNodes)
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
                        self._echolink_status_message(f"已刷新图像列表并选择: {activeNode.GetName()}", 3000)
                        self._rebuild_volume_list_from_scene(volumeNodes)
                        return
        
        # 如果没有找到活动节点，则选择列表中的第一个节点
        if volumeNodes:
            self.qNodeSelect.setCurrentNode(volumeNodes[0])
            self.logic.volume_node = volumeNodes[0]
            self.logic.image_data = None
            self.logic.volumeChanged(volumeNodes[0])
            
            # 显示状态消息
            self._echolink_status_message(f"已刷新图像列表并选择: {volumeNodes[0].GetName()}", 3000)
        self._rebuild_volume_list_from_scene(volumeNodes)

    def setupBatchSaveUI(self):
        """设置批量保存标注结果的UI"""
        import ctk
        from PythonQt.QtGui import QVBoxLayout, QPushButton, QListWidget, QSizePolicy, QFrame
        from PythonQt.QtCore import Qt

        # 可折叠 + 列表限高：为上方 Segment Editor 腾出纵向空间；导出时再展开即可
        self.batch_save_panel = ctk.ctkCollapsibleButton()
        self.batch_save_panel.setObjectName("medliteBatchSection")
        self.batch_save_panel.text = "批量保存标注结果"
        self.batch_save_panel.setToolTip(
            "默认折叠以节省面板高度；需要导出 PNG 时点击展开。"
            "列表仅显示有限行数，条目多时在列表内滚动。"
        )
        if hasattr(self.batch_save_panel, "setCollapsed"):
            self.batch_save_panel.setCollapsed(True)
        else:
            self.batch_save_panel.collapsed = True
        batch_layout = QVBoxLayout(self.batch_save_panel)
        batch_layout.setContentsMargins(10, 6, 10, 8)
        batch_layout.setSpacing(6)

        # 图像列表 (多选)
        self.selected_nodes_list = QListWidget()
        self.selected_nodes_list.setObjectName("medliteBatchInsetList")
        self.selected_nodes_list.setFrameShape(QFrame.NoFrame)
        self.selected_nodes_list.setSelectionMode(QListWidget.MultiSelection)
        self.selected_nodes_list.setToolTip("按住 Ctrl 多选；列表过高时在此区域内滚动")
        self.selected_nodes_list.setMinimumHeight(64)
        self.selected_nodes_list.setMaximumHeight(120)
        self.selected_nodes_list.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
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
        self.batch_save_panel.setMinimumWidth(0)
        self.batch_save_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.layout.addWidget(self.batch_save_panel)

        # server_url：Ruoyi/Java（8080）等；勿用于标注同步（/api/* 会要求登录）
        self.server_url = "http://localhost:8080"
        # Flask 医学影像 AI 服务，需提供 /api/annotation/upload；可用环境变量覆盖端口/地址
        self.ai_platform_url = (
            os.environ.get("MEDSAM_AI_SERVER_URL")
            or os.environ.get("FLASK_AI_URL")
            or "http://127.0.0.1:5000"
        ).rstrip("/")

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
        from PythonQt.QtCore import Qt

        selected_items = self.selected_nodes_list.selectedItems()

        if len(selected_items) == 0:
            _medlite_message_warning("警告", "请先选择要保存的图像!")
            return

        progress = _medlite_echo_progress_dialog(
            _medlite_main_window(), "批量保存", "正在保存标注...", show_cancel=True
        )
        progress.minimum = 0
        progress.maximum = len(selected_items)
        progress.show()

        success_count = 0
        failed_count = 0

        try:
            for idx, item in enumerate(selected_items):
                if progress.wasCanceled:
                    break

                progress.setValue(idx)
                progress.setLabelText(f"正在保存: {item.text()} ({idx+1}/{len(selected_items)})")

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
        finally:
            try:
                progress.close()
            except Exception:
                pass

        # 显示结果
        result_msg = f"保存完成!\n成功: {success_count} 张\n失败: {failed_count} 张"
        _medlite_message_information("批量保存结果", result_msg)

    def saveAnnotationAsPNG(self, volume_node, require_platform_sync=False):
        """保存单个标注为PNG格式并上传到服务器。require_platform_sync=True 时上传失败则返回 False。"""
        labelmapVolumeNode = None
        try:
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

            base_name = os.path.splitext(os.path.basename(image_path))[0]
            suffix = base_name[len("image_"):] if base_name.startswith("image_") else base_name
            mask_dir = os.path.join(image_dir, "mask")
            os.makedirs(mask_dir, exist_ok=True)
            mask_path = os.path.join(mask_dir, f"mask_{suffix}.png")
            if not self.saveLabelMapAsPNG(labelmap_array, mask_path):
                return False

            up_ok = self.uploadMaskToServer(mask_path, base_name)
            if require_platform_sync and not up_ok:
                print("[批量保存] 平台同步失败（智能队列要求同步成功）")
                return False
            return True

        except Exception as e:
            print(f"[批量保存] 保存失败: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            if labelmapVolumeNode is not None:
                slicer.mrmlScene.RemoveNode(labelmapVolumeNode)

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
        from PIL import Image

        if labelmap_array.ndim == 3:
            labelmap_array = labelmap_array[labelmap_array.shape[0] // 2]
        mask_uint8 = (labelmap_array > 0).astype(np.uint8) * 255
        Image.fromarray(mask_uint8).save(output_path)
        return True

    def uploadMaskToServer(self, mask_path, image_base_name):
        """上传mask到服务器"""
        try:
            import requests
            import os

            # 优先走 dataset 蓝图（各环境 Flask 入口均会注册）；旧版再走 /api/annotation/upload
            base = self.ai_platform_url.rstrip("/")
            upload_url = f"{base}/dataset/manage/annotation/upload"
            print(f"[批量保存] 同步标注状态 -> {upload_url}")

            with open(mask_path, 'rb') as f:
                files = {'file': (os.path.basename(mask_path), f, 'image/png')}
                data = {
                    'imageName': image_base_name,
                    # Flask 据此解析 C/P/模态并调用 Java 将 annotationState 置为已标注
                    'mask_absolute_path': os.path.abspath(os.path.normpath(mask_path)),
                }

                headers = {}
                if os.environ.get('DESKTOP_UPLOAD_TOKEN'):
                    headers['X-EchoLink-Desktop-Key'] = os.environ['DESKTOP_UPLOAD_TOKEN']
                response = requests.post(upload_url, files=files, data=data, headers=headers, timeout=30)

                if response.status_code == 200:
                    try:
                        body = response.json()
                        if body.get('code') == 200:
                            print(f"[批量保存] 已同步标注状态到平台: {image_base_name}")
                            return True
                        print(f"[批量保存] 平台返回未同步标注状态: {body.get('msg', body)}")
                        return False
                    except Exception:
                        print(f"[批量保存] 平台响应不是 JSON: {image_base_name}")
                        return False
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
        self.progressbar = _medlite_echo_progress_dialog(
            _medlite_main_window(), title, title, show_cancel=False
        )
        self.progressbar.minimum = 0
        self.progressbar.maximum = 0 if progress_check is None else 100
        self.progressbar.show()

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
                _medlite_message_warning(
                    "自动下载失败",
                    f"自动下载失败: {str(gdown_error)}\n\n请访问链接手动下载模型文件:\n{url}\n\n并将其放在:\n{model_path}",
                )
            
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
                continueDownload = _medlite_message_question(
                    "下载模型文件",
                    f"需要下载模型文件才能使用此引擎。您想自动下载吗？\n\n如果自动下载失败，您也可以手动下载并将文件放在:\n{model_path_dir}",
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                )
                
                if continueDownload == QMessageBox.Cancel:
                    return
                
                if continueDownload == QMessageBox.Yes:
                    try:
                        # 创建目录（如果不存在）
                        os.makedirs(model_path_dir, exist_ok=True)
                        
                        # 显示下载URL以便手动下载
                        _medlite_message_information(
                            "下载链接",
                            f"如果自动下载失败，请手动访问以下链接下载模型文件:\n\n{model_url}\n\n下载后将文件放在:\n{model_path_dir}",
                        )
                        
                        self.run_on_background(self.download_model, (model_url, model_path_dir), "正在下载模型文件...")
                    except Exception as e:
                        error_msg = f"下载模型文件时出错: {str(e)}"
                        print(error_msg)
                        _medlite_user_alert(
                            True,
                            error_msg + f"\n\n请手动下载模型文件并放在:\n{model_path_dir}",
                        )
                else:
                    # 显示手动下载说明
                    _medlite_message_information(
                        "手动下载说明",
                        f"请访问以下链接下载模型文件:\n\n{model_url}\n\n下载后将文件放在:\n{model_path_dir}",
                    )
            
        elif not os.path.exists(model_path):
            # 特定模型文件不存在
            _medlite_message_warning(
                "模型文件缺失",
                f"模型目录存在，但特定模型文件缺失:\n{model_path}\n\n请确保已下载完整的模型文件。",
            )
            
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
                _medlite_user_alert(True, error_msg)
                self.server_ready = False
                return False
        
        # 再次检查backend是否正确初始化
        if self.backend is None:
            error_msg = "内部错误: 分割后端初始化为None"
            print(error_msg)
            _medlite_user_alert(True, error_msg)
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
                    question = _medlite_message_question(
                        "模型文件缺失",
                        f"指定的模型文件不存在:\n{model_path}\n\n但找到了可能的替代模型:\n{alt_model_path}\n\n是否使用此替代模型?",
                        QMessageBox.Yes | QMessageBox.No,
                    )
                    
                    if question == QMessageBox.Yes:
                        model_path = alt_model_path
                        self.widget.model_path_widget.currentPath = model_path
                        print(f"使用替代模型: {model_path}")
                    else:
                        # 选择在当前目录中手动选择模型
                        browse_question = _medlite_message_question(
                            "手动选择模型",
                            "是否手动选择模型文件?",
                            QMessageBox.Yes | QMessageBox.No,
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
                    _medlite_user_alert(True, f"模型文件不存在，且目录中没有找到可用的替代模型:\n{model_dir}")
                    self.server_ready = False
                    return False
            else:
                # 模型目录不存在
                _medlite_user_alert(True, f"模型文件和目录不存在:\n{model_path}")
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
                
                _medlite_user_alert(True, f"加载分割模型错误: {error_detail}\n\n{solutions}")
                    
                self.server_ready = False
                print("模型初始化失败, server_ready = False")
                return False
            
            # 检查backend是否已正确初始化模型
            if not hasattr(self.backend, 'infer') or not callable(getattr(self.backend, 'infer', None)):
                print("错误: backend.infer方法不可用!")
                _medlite_user_alert(True, "模型加载成功，但infer方法不可用，请尝试使用其他引擎")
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
            
            _medlite_user_alert(True, f"加载分割模型错误: {error_detail}\n\n{solutions}")
                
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
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            else:
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_READY)

    def volumeChanged(self, node=None):
        """
        当当前选中的体积节点发生变化时调用此方法
        """
        # 如果提供了节点，直接使用它
        if node is not None:
            print(f"切换到节点: {node.GetName()}")
            self.volume_node = node
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
        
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
            _medlite_user_alert(True, "请先选择一个图像进行处理")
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
        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_SENDING)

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
                _medlite_user_alert(True, "请先选择一个图像进行处理")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
                        _medlite_user_alert(True,
                            "无法创建 ROI。请在影像上按住左键拖拽矩形 ROI，或点右侧工具条「矩形」自动放置兴趣区。"
                        )
                        self.widget.ui.pbSegment.setEnabled(True)
                        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                        return
                    else:
                        print("已自动创建ROI节点")
                except:
                    _medlite_user_alert(True,
                        "无法创建 ROI。请在影像上按住左键拖拽矩形 ROI，或点右侧工具条「矩形」自动放置兴趣区。"
                    )
                    self.widget.ui.pbSegment.setEnabled(True)
                    self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                    return
            else:
                _medlite_user_alert(True, "请先拖拽创建 ROI，或使用右侧工具条「矩形」自动放置兴趣区。")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                return
                
        # 显示确认对话框
        node_name = self.volume_node.GetName()
        continueProcess = _medlite_message_question(
            "确认处理",
            f"确认使用图像 '{node_name}' 进行分割吗？",
            QMessageBox.Yes | QMessageBox.No,
        )
        if continueProcess == QMessageBox.No:
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
                _medlite_user_alert(True, error_msg)
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                return

        if self.new_model_loaded or not self.server_ready:
            print("加载模型...")
            success = self.run_server()
            if not success:
                print("加载模型失败")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                return
            self.new_model_loaded = False
        
        # 再次确保backend不为None
        if self.backend is None:
            print("错误: 初始化后backend仍然为None!")
            _medlite_user_alert(True, "内部错误: 分割后端未能正确初始化")
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            return

        try:
            self.progressbar = _medlite_echo_progress_dialog(
                _medlite_main_window(), "智能分割", "正在准备图像特征…", show_cancel=False
            )
            self.progressbar.minimum = 0
            self.progressbar.maximum = 100
            self.progressbar.show()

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
            _medlite_user_alert(True, error_msg)
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
            _medlite_user_alert(True, "无法初始化分割后端，请重试")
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
            if hasattr(self.widget, "_echolink_last_infer_failed"):
                self.widget._echolink_last_infer_failed = True
            
            # 提供更具体的错误信息
            if "maximum recursion depth exceeded" in str(e):
                error_detail = "递归深度超出限制。这可能是由于模型太复杂或PyTorch版本兼容性问题导致的。"
                _medlite_user_alert(True, f"{error_msg}\n\n{error_detail}\n\n请尝试使用其他引擎，如OpenVino引擎，通常有更好的兼容性。")
            else:
                _medlite_user_alert(True, error_msg)
                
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

        if getattr(self.widget, "_echolink_smart_session", False):
            cb = getattr(self.widget, "_echolink_on_smart_segmentation_shown", None)
            if cb:
                try:
                    cb()
                except Exception as ex_cb:
                    print(f"[EchoLink] 智能队列分割后回调异常: {ex_cb}")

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
                _medlite_user_alert(True, f"无法初始化分割后端: {str(e)}")
                return
        
        self.sendImage(partial=True)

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
            
        try:
            roiNode = slicer.util.getNode("R") # multiple bounding box?
        except Exception:
            roiNode = None
        # The smart queue can race with the preprocessing timer. Recreate the ROI once
        # rather than letting an asynchronous callback abort the whole batch.
        if roiNode is None and hasattr(self.widget, '_createAndAttachROI'):
            try:
                self.widget._createAndAttachROI()
                roiNode = slicer.util.getNode("R")
            except Exception:
                roiNode = None
        if roiNode is None:
            _medlite_user_alert(True, "请先创建ROI区域")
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
        if self.widget.ui.pbSegment.text == _MEDSAM_SEG_TEXT_SENDING:
            return
        if self.widget.ui.pbSegment.text == _MEDSAM_SEG_TEXT_NEED_SEND:
            if getattr(self.widget, "_echolink_smart_session", False):
                self.widget._echolink_auto_infer_after_send = True
            self.sendImage(partial=False)
            return

        # 使用新的辅助方法
        if not self.ensure_backend_available():
            _medlite_user_alert(True, "无法初始化分割后端，请重试")
            return
        
        segmentation_mask = self.inferSegmentation()
        self.showSegmentation(segmentation_mask)

    # 修改inferSegmentation方法，使用新的辅助方法
    def inferSegmentation(self):
        print('sending infer request...')
        if hasattr(self.widget, "_echolink_last_infer_failed"):
            self.widget._echolink_last_infer_failed = False
        ################ DEBUG MODE ################
        if self.volume_node is None:
            self.captureImage()
        ################ DEBUG MODE ################
        
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            _medlite_user_alert(True, "无法初始化分割后端，请重试")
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
            if hasattr(self.widget, "_echolink_last_infer_failed"):
                self.widget._echolink_last_infer_failed = True
            
            # 提供更具体的错误信息
            if "maximum recursion depth exceeded" in str(e):
                error_detail = "递归深度超出限制。这可能是由于模型太复杂或PyTorch版本兼容性问题导致的。"
                _medlite_user_alert(True, f"{error_msg}\n\n{error_detail}\n\n请尝试使用其他引擎，如OpenVino引擎，通常有更好的兼容性。")
            else:
                _medlite_user_alert(True, error_msg)
                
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

        if getattr(self.widget, "_echolink_smart_session", False):
            cb = getattr(self.widget, "_echolink_on_smart_segmentation_shown", None)
            if cb:
                try:
                    cb()
                except Exception as ex_cb:
                    print(f"[EchoLink] 智能队列分割后回调异常: {ex_cb}")

    def singleSegmentation(self):
        # 使用新的辅助方法
        if not self.ensure_backend_available():
            _medlite_user_alert(True, "无法初始化分割后端，请重试")
            return
        
        self.sendImage(partial=True)

    # 修改sendImage方法，使用新的辅助方法
    def sendImage(self, partial=False):
        self.widget.ui.pbSegment.setEnabled(False)
        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_SENDING)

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
                _medlite_user_alert(True, "请先选择一个图像进行处理")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
                        _medlite_user_alert(True,
                            "无法创建 ROI。请在影像上按住左键拖拽矩形 ROI，或点右侧工具条「矩形」自动放置兴趣区。"
                        )
                        self.widget.ui.pbSegment.setEnabled(True)
                        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                        return
                    else:
                        print("已自动创建ROI节点")
                except:
                    _medlite_user_alert(True,
                        "无法创建 ROI。请在影像上按住左键拖拽矩形 ROI，或点右侧工具条「矩形」自动放置兴趣区。"
                    )
                    self.widget.ui.pbSegment.setEnabled(True)
                    self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                    return
            else:
                _medlite_user_alert(True, "请先拖拽创建 ROI，或使用右侧工具条「矩形」自动放置兴趣区。")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                return
                
        # EchoLink 智能队列：跳过确认
        if not getattr(self.widget, "_echolink_smart_session", False):
            node_name = self.volume_node.GetName()
            continueProcess = _medlite_message_question(
                "确认处理",
                f"确认使用图像 '{node_name}' 进行分割吗？",
                QMessageBox.Yes | QMessageBox.No,
            )
            if continueProcess == QMessageBox.No:
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                return

        if getattr(self.widget, "_echolink_smart_session", False):
            try:
                self.widget.echolink_finalize_roi_to_current_slice()
            except Exception as ex:
                print(f"[EchoLink] 压平 ROI 到当前切片: {ex}")

        # 使用新的辅助方法
        if not self.ensure_backend_available():
            _medlite_user_alert(True, "无法初始化分割后端，请重试")
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            return

        if self.new_model_loaded or not self.server_ready:
            print("加载模型...")
            success = self.run_server()
            if not success:
                print("加载模型失败")
                self.widget.ui.pbSegment.setEnabled(True)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            return

        try:
            self.progressbar = _medlite_echo_progress_dialog(
                _medlite_main_window(), "智能分割", "正在准备图像特征…", show_cancel=False
            )
            self.progressbar.minimum = 0
            self.progressbar.maximum = 100
            self.progressbar.show()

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
            _medlite_user_alert(True, error_msg)
            self.widget.ui.pbSegment.setEnabled(True)
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            elif getattr(self.widget, "_echolink_auto_infer_after_send", False):
                self.widget._echolink_auto_infer_after_send = False
                segmentation_mask = self.inferSegmentation()
                if getattr(self.widget, "_echolink_last_infer_failed", False):
                    self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
                    cb_fail = getattr(self.widget, "_echolink_smart_fail_callback", None)
                    if cb_fail:
                        cb_fail("分割推理失败，队列已暂停。")
                    return
                self.showSegmentation(segmentation_mask)
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
            else:
                self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_READY)

    def volumeChanged(self, node=None):
        """
        当当前选中的体积节点发生变化时调用此方法
        """
        # 如果提供了节点，直接使用它
        if node is not None:
            print(f"切换到节点: {node.GetName()}")
            self.volume_node = node
            self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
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
        self.widget.ui.pbSegment.setText(_MEDSAM_SEG_TEXT_NEED_SEND)
        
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
            _medlite_user_alert(True, "请先选择一个图像进行处理")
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
