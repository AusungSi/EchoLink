"""
EchoLink 超声影像智能标注平台 — 3D Slicer 插件
完全按照设计稿重新设计
- 首页: 全屏欢迎页(无导航栏)
- 主界面: 顶部栏 + 左侧边栏
- 使用真实logo图片和庞门正道字体
"""

import os
import sys
import qt
import slicer
import webbrowser
import threading
import json
import html
import time
import logging
from datetime import datetime
from slicer.ScriptedLoadableModule import *

try:
    import requests
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except ImportError:
    requests = None

_ECHOLINK_DIALOG_TITLE = "可聆 Echolink"
_echolink_product_icon_cached = None
# 资源约定（与插件 .py 同目录）：
# - qa_ling_avatar.png：必须为你的正式 Logo、透明底；仅用于顶栏、智能问答小聆头像（代码只读此名做 UI）。
# - qa_ling_avatar_window.png：可选；浅色系统标题栏时可作回退（建议 256×256、Logo 带纯色底）。
#   深色自定义壳为主时优先透明底；若 window 版放错请删以免花屏。
_ECHOLINK_WINDOW_ICON_NAMES = ("qa_ling_avatar.png", "qa_ling_avatar_window.png")


def _echolink_icon_from_png_file(path):
    """多尺寸 QIcon，避免 Windows 把单张 PNG 粗暴缩成糊条。"""
    try:
        pm = qt.QPixmap(path)
        if pm.isNull():
            return qt.QIcon()
        ic = qt.QIcon()
        for sz in (16, 24, 32, 48, 64, 128, 256):
            sq = pm.scaled(
                sz, sz, qt.Qt.KeepAspectRatio, qt.Qt.SmoothTransformation
            )
            ic.addPixmap(sq)
        return ic if not ic.isNull() else qt.QIcon()
    except Exception:
        return qt.QIcon()


def _echolink_product_icon():
    """弹窗、进度条、Loading 窗：深色 UI 优先透明底 Logo，否则 window 版。"""
    global _echolink_product_icon_cached
    if _echolink_product_icon_cached is not None:
        return _echolink_product_icon_cached
    base = os.path.dirname(__file__)
    for name in _ECHOLINK_WINDOW_ICON_NAMES:
        try:
            p = os.path.join(base, name)
            if os.path.isfile(p):
                ic = _echolink_icon_from_png_file(p)
                if not ic.isNull():
                    _echolink_product_icon_cached = ic
                    return ic
        except Exception:
            pass
    _echolink_product_icon_cached = qt.QIcon()
    return _echolink_product_icon_cached


def _echolink_brand_loading_top_level_windows():
    """Slicer loadVolume 等进度窗：补窗口图标（标题含 Loading / 或 Progress 类对话框）。"""
    app = qt.QApplication.instance()
    if app is None:
        return
    ic = _echolink_product_icon()
    if ic is None or ic.isNull():
        return

    def _cls_name(obj):
        try:
            mo = obj.metaObject()
            if mo:
                return str(mo.className() or "")
        except Exception:
            pass
        return ""

    seen = set()
    candidates = []
    try:
        candidates.extend(list(app.topLevelWidgets()))
    except Exception:
        pass
    try:
        candidates.extend(list(app.findChildren(qt.QDialog)))
    except Exception:
        pass
    try:
        fw = app.focusWindow()
        if fw is not None:
            candidates.append(fw)
    except Exception:
        pass
    try:
        mw = slicer.util.mainWindow()
        if mw is not None:
            for c in mw.findChildren(qt.QWidget):
                try:
                    if c.isWindow():
                        candidates.append(c)
                except Exception:
                    pass
    except Exception:
        pass

    try:
        mw = slicer.util.mainWindow()
    except Exception:
        mw = None

    for w in candidates:
        if w is None:
            continue
        wid = id(w)
        if wid in seen:
            continue
        seen.add(wid)
        try:
            if not w.isWindow():
                continue
        except Exception:
            continue
        try:
            ttl = w.windowTitle()
        except Exception:
            ttl = ""
        s = str(ttl or "")
        slow = s.lower()
        cls = _cls_name(w)
        cl = cls.lower()
        looks_progress = any(
            x in cl
            for x in (
                "progress",
                "ctkprogress",
                "qslicer",
                "ctksimpleprogress",
                "imageread",
                "ioreport",
            )
        )
        looks_loading_title = (
            "loading" in slow
            or "加载" in s
            or ("load" in slow and "file" in slow)
            or s.strip().startswith("Load")
        )
        has_progress_bar = False
        try:
            has_progress_bar = len(w.findChildren(qt.QProgressBar)) > 0
        except Exception:
            pass
        looks_like_load_dialog = looks_loading_title or (
            has_progress_bar
            and mw is not None
            and w is not mw
            and (
                looks_progress
                or not s.strip()
                or "load" in slow
                or "file" in slow
            )
        )
        if not (looks_like_load_dialog or looks_progress):
            continue
        try:
            vis = w.isVisible()
        except Exception:
            vis = False
        # 标题已明确为 Loading 时尽早 setWindowIcon；其余匹配依赖类名/进度条时避免误伤不可见内部窗体
        if not vis and not looks_loading_title:
            continue
        try:
            w.setWindowIcon(ic)
        except Exception:
            pass
        # 「Loading file …」等读片窗：客户区尽量刷深（标题栏仍多为系统浅色）
        if looks_loading_title:
            _echolink_apply_loading_dark_theme(w)
        try:
            if slow.strip() == "slicer" or s.strip() in ("Slicer", "3D Slicer"):
                w.setWindowTitle(_ECHOLINK_DIALOG_TITLE)
        except Exception:
            pass


# Slicer 原生「Loading file …」等：尽量统一为深色，与 MedSAMLite 进度壳同系
_ECHOLINK_LOADING_DIALOG_QSS = """
QDialog {
  background-color: #0c1824;
  color: #eceff1;
}
QLabel {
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
  color: #eceff1;
  font-size: 12px;
}
QProgressBar::chunk {
  background-color: #18c2c3;
  border-radius: 5px;
}
QPushButton {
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
"""


def _echolink_apply_loading_dark_theme(w):
    """QSS 对部分 CTK 对话框不完整生效时，用调色板刷客户区（标题栏仍可能为系统浅色）。"""
    try:
        w.setStyleSheet(_ECHOLINK_LOADING_DIALOG_QSS)
    except Exception:
        pass
    try:
        wf = w.windowFlags()
        nwf = wf & ~qt.Qt.WindowContextHelpButtonHint
        if nwf != wf:
            w.setWindowFlags(nwf)
    except Exception:
        pass
    pal = None
    try:
        pal = qt.QPalette()
        pal.setColor(qt.QPalette.Window, qt.QColor("#0c1824"))
        pal.setColor(qt.QPalette.Button, qt.QColor("#0a141d"))
        pal.setColor(qt.QPalette.ButtonText, qt.QColor("#9ee5e8"))
        pal.setColor(qt.QPalette.Text, qt.QColor("#eceff1"))
        pal.setColor(qt.QPalette.WindowText, qt.QColor("#eceff1"))
        pal.setColor(qt.QPalette.Base, qt.QColor("#0a141d"))
        w.setPalette(pal)
        w.setAutoFillBackground(True)
    except Exception:
        pal = None
    if pal is None:
        return
    try:
        for ch in w.findChildren(qt.QWidget):
            try:
                mo = ch.metaObject()
                cn = str(mo.className() if mo else "")
                if any(
                    x in cn
                    for x in (
                        "QLabel",
                        "QProgressBar",
                        "QPushButton",
                        "QFrame",
                        "ctk",
                        "CTK",
                    )
                ):
                    ch.setPalette(pal)
                    ch.setAutoFillBackground(True)
            except Exception:
                pass
    except Exception:
        pass


class _EcholinkEchoTitleBar(qt.QWidget):
    """拖动无边框对话框。"""

    def __init__(self, dialog):
        super().__init__()
        self._dialog = dialog
        self._drag_pos = None

    def mousePressEvent(self, event):
        try:
            if event.button() == qt.Qt.LeftButton:
                self._drag_pos = event.globalPos() - self._dialog.frameGeometry().topLeft()
        except Exception:
            self._drag_pos = None

    def mouseMoveEvent(self, event):
        try:
            if self._drag_pos is not None and event.buttons() & qt.Qt.LeftButton:
                self._dialog.move(event.globalPos() - self._drag_pos)
        except Exception:
            pass

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


class EcholinkEchoShellDialog(qt.QDialog):
    """与 MedSAMLite 一致的无边框问答/消息壳（无系统大图标、无浅色标题栏）。"""

    _BTN_ORDER = (
        (qt.QMessageBox.Cancel, "取消"),
        (qt.QMessageBox.No, "否"),
        (qt.QMessageBox.Yes, "是"),
        (qt.QMessageBox.Ok, "确定"),
        (qt.QMessageBox.Save, "保存"),
        (qt.QMessageBox.Discard, "放弃"),
        (qt.QMessageBox.Abort, "中止"),
        (qt.QMessageBox.Retry, "重试"),
        (qt.QMessageBox.Ignore, "忽略"),
    )

    def __init__(
        self,
        parent,
        title,
        text,
        button_flags,
        default_btn=qt.QMessageBox.NoButton,
        accent="info",
    ):
        super().__init__(parent)
        self._button_flags = int(button_flags)
        self._default_btn = default_btn
        self._accent = accent
        try:
            self.setObjectName("EcholinkEchoShellDialog")
            self.setWindowFlags(qt.Qt.Dialog | qt.Qt.FramelessWindowHint)
            self.setModal(True)
            self.setAttribute(qt.Qt.WA_DeleteOnClose, False)
        except Exception:
            pass

        _echolink_apply_dialog_branding(self, title)

        specs = []
        for code, label in self._BTN_ORDER:
            if self._button_flags & code:
                specs.append((code, label))

        single_ok = len(specs) == 1 and specs[0][0] == qt.QMessageBox.Ok
        _codes = {c for c, _ in specs}
        pair_yes_no = len(specs) == 2 and _codes == {
            qt.QMessageBox.Yes,
            qt.QMessageBox.No,
        }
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

        outer = qt.QFrame()
        outer.setObjectName("echolinkEchoShellOuter")
        root = qt.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(outer)

        v = qt.QVBoxLayout(outer)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        title_bar = _EcholinkEchoTitleBar(self)
        title_bar.setObjectName("echolinkEchoTitleBar")
        th = qt.QHBoxLayout(title_bar)
        th.setContentsMargins(14, 10, 8, 10)
        th.setSpacing(10)

        icon_lbl = qt.QLabel()
        try:
            ic = _echolink_product_icon()
            if ic is not None and not ic.isNull():
                pm = ic.pixmap(24, 24)
                if pm is not None and not pm.isNull():
                    icon_lbl.setPixmap(pm)
        except Exception:
            pass
        icon_lbl.setFixedSize(28, 28)

        title_lbl = qt.QLabel(str(title))
        title_lbl.setObjectName("echolinkEchoShellTitle")

        close_btn = qt.QPushButton("×")
        close_btn.setObjectName("echolinkEchoShellClose")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(qt.Qt.PointingHandCursor)

        def _close_action():
            self.done(self._reject_result_code())

        close_btn.clicked.connect(_close_action)

        th.addWidget(icon_lbl, 0, qt.Qt.AlignVCenter)
        th.addWidget(title_lbl, 1, qt.Qt.AlignVCenter)
        th.addWidget(close_btn, 0, qt.Qt.AlignTop)

        line = qt.QFrame()
        line.setObjectName("echolinkEchoShellLine")
        line.setFrameShape(qt.QFrame.HLine)
        line.setFixedHeight(1)

        body = qt.QLabel(str(text))
        body.setObjectName(
            "echolinkEchoShellBodyCompact" if single_ok else "echolinkEchoShellBody"
        )
        body.setWordWrap(True)
        try:
            body.setTextFormat(qt.Qt.PlainText)
        except Exception:
            pass
        try:
            body.setTextInteractionFlags(qt.Qt.TextSelectableByMouse)
        except Exception:
            pass
        if single_ok:
            try:
                body.setAlignment(qt.Qt.AlignHCenter | qt.Qt.AlignTop)
            except Exception:
                pass

        affirm_last = None
        for code, _ in specs:
            if code in (
                qt.QMessageBox.Yes,
                qt.QMessageBox.Ok,
                qt.QMessageBox.Save,
                qt.QMessageBox.Retry,
                qt.QMessageBox.Ignore,
            ):
                affirm_last = code

        if default_btn == qt.QMessageBox.NoButton:
            primary_code = (
                affirm_last
                if affirm_last is not None
                else (specs[-1][0] if specs else qt.QMessageBox.Ok)
            )
        else:
            primary_code = default_btn

        btn_widgets = []
        for code, label in specs:
            is_primary = code == primary_code
            b = qt.QPushButton(label)
            if single_ok or pair_yes_no:
                b.setObjectName(
                    "echolinkEchoShellBtnPrimaryCompact"
                    if is_primary
                    else "echolinkEchoShellBtnSecondaryCompact"
                )
            else:
                b.setObjectName(
                    "echolinkEchoShellBtnPrimary"
                    if is_primary
                    else "echolinkEchoShellBtnSecondary"
                )
            b.setCursor(qt.Qt.PointingHandCursor)
            b.setAutoDefault(False)
            b.setDefault(False)
            b.clicked.connect(lambda checked=False, c=code: self.done(c))
            btn_widgets.append(b)

        btn_row = qt.QWidget()
        btn_layout = qt.QHBoxLayout(btn_row)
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

        content = qt.QWidget()
        cv = qt.QVBoxLayout(content)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(4 if single_ok else 6)
        if single_ok:
            cv.addWidget(body, 0, qt.Qt.AlignHCenter)
            cv.addWidget(btn_row, 0, qt.Qt.AlignHCenter)
        elif pair_yes_no:
            cv.addWidget(body)
            cv.addWidget(btn_row, 0, qt.Qt.AlignHCenter)
        else:
            cv.addWidget(body)
            cv.addWidget(btn_row)

        v.addWidget(title_bar)
        v.addWidget(line)
        v.addWidget(content, 1)

        accent_border = (
            "rgba(255, 120, 100, 0.35)"
            if accent == "error"
            else (
                "rgba(255, 200, 100, 0.28)"
                if accent == "warn"
                else "rgba(0, 255, 194, 0.12)"
            )
        )
        self.setStyleSheet(
            """
            QDialog#EcholinkEchoShellDialog {
              background-color: #0c1824;
            }
            QFrame#echolinkEchoShellOuter {
              background-color: #0c1824;
              border: 1px solid %s;
              border-radius: 10px;
            }
            QWidget#echolinkEchoTitleBar {
              background-color: #0c1824;
              border: none;
            }
            QLabel#echolinkEchoShellTitle {
              color: #ffffff;
              font-size: 15px;
              font-weight: 600;
              background: transparent;
            }
            QPushButton#echolinkEchoShellClose {
              background: transparent;
              border: none;
              color: #9ee5e8;
              font-size: 20px;
              font-weight: 400;
              border-radius: 6px;
            }
            QPushButton#echolinkEchoShellClose:hover {
              color: #1cfeff;
              background-color: rgba(0, 255, 200, 0.08);
            }
            QFrame#echolinkEchoShellLine {
              background-color: rgba(100, 210, 215, 0.14);
              max-height: 1px;
              min-height: 1px;
              border: none;
            }
            QLabel#echolinkEchoShellBody {
              color: #eceff1;
              font-size: 13px;
              background-color: transparent;
              padding: 16px 20px 4px 20px;
            }
            QLabel#echolinkEchoShellBodyCompact {
              color: #eceff1;
              font-size: 12px;
              background-color: transparent;
              padding: 10px 12px 0px 12px;
            }
            QPushButton#echolinkEchoShellBtnPrimaryCompact {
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
            QPushButton#echolinkEchoShellBtnPrimaryCompact:hover {
              background-color: #1cfeff;
              border-color: #1cfeff;
            }
            QPushButton#echolinkEchoShellBtnPrimaryCompact:pressed {
              background-color: #14a8a9;
              border-color: #14a8a9;
            }
            QPushButton#echolinkEchoShellBtnSecondaryCompact {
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
            QPushButton#echolinkEchoShellBtnSecondaryCompact:hover {
              background-color: #143a48;
              border-color: rgba(0, 255, 200, 0.35);
              color: #eceff1;
            }
            QPushButton#echolinkEchoShellBtnPrimary {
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
            QPushButton#echolinkEchoShellBtnPrimary:hover {
              background-color: #1cfeff;
              border-color: #1cfeff;
            }
            QPushButton#echolinkEchoShellBtnPrimary:pressed {
              background-color: #14a8a9;
              border-color: #14a8a9;
            }
            QPushButton#echolinkEchoShellBtnSecondary {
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
            QPushButton#echolinkEchoShellBtnSecondary:hover {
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
            if fl & qt.QMessageBox.Cancel:
                return qt.QMessageBox.Cancel
            if fl & qt.QMessageBox.No:
                return qt.QMessageBox.No
            if fl & qt.QMessageBox.Ok:
                return qt.QMessageBox.Ok
        except Exception:
            pass
        return qt.QMessageBox.Cancel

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
            if event.key() == qt.Qt.Key_Escape:
                self.done(self._reject_result_code())
                return
        except Exception:
            pass
        try:
            super().keyPressEvent(event)
        except Exception:
            pass


def _echolink_echo_shell_exec(
    parent,
    title,
    text,
    button_flags,
    default_btn=qt.QMessageBox.NoButton,
    accent="info",
):
    d = EcholinkEchoShellDialog(parent, title, text, button_flags, default_btn, accent)
    try:
        return int(d.exec_())
    except Exception:
        try:
            return int(d.exec())
        except Exception:
            return qt.QMessageBox.Cancel


def _echolink_dialog_parent():
    try:
        return slicer.util.mainWindow()
    except Exception:
        return None


def _echolink_apply_dialog_branding(widget, title=_ECHOLINK_DIALOG_TITLE):
    """弹窗使用产品图标与标题（录屏友好）。"""
    if widget is None:
        return
    try:
        ic = _echolink_product_icon()
        widget.setWindowIcon(ic if not ic.isNull() else qt.QIcon())
    except Exception:
        pass
    try:
        if title:
            widget.setWindowTitle(title)
    except Exception:
        pass


def _echolink_user_alert(is_error, message, title=_ECHOLINK_DIALOG_TITLE):
    p = _echolink_dialog_parent()
    m = qt.QMessageBox(p)
    m.setIcon(qt.QMessageBox.Critical if is_error else qt.QMessageBox.Warning)
    m.setWindowTitle(title)
    m.setText(str(message))
    m.setStandardButtons(qt.QMessageBox.Ok)
    _echolink_apply_dialog_branding(m, title)
    try:
        m.exec_()
    except Exception:
        try:
            m.exec()
        except Exception:
            pass


def _echolink_message_warning(parent, title, text):
    p = parent or _echolink_dialog_parent()
    m = qt.QMessageBox(p)
    m.setIcon(qt.QMessageBox.Warning)
    m.setWindowTitle(title)
    m.setText(text)
    m.setStandardButtons(qt.QMessageBox.Ok)
    _echolink_apply_dialog_branding(m, title)
    try:
        m.exec_()
    except Exception:
        try:
            m.exec()
        except Exception:
            pass


def _echolink_message_information(parent, title, text):
    p = parent or _echolink_dialog_parent()
    m = qt.QMessageBox(p)
    m.setIcon(qt.QMessageBox.Information)
    m.setWindowTitle(title)
    m.setText(text)
    m.setStandardButtons(qt.QMessageBox.Ok)
    _echolink_apply_dialog_branding(m, title)
    try:
        m.exec_()
    except Exception:
        try:
            m.exec()
        except Exception:
            pass


def _echolink_message_question(parent, title, text, buttons, default_button=qt.QMessageBox.Yes):
    p = parent or _echolink_dialog_parent()
    return _echolink_echo_shell_exec(
        p, title, text, int(buttons), default_button, accent="info"
    )


def _pythonqt_accessor(obj, name):
    """
    PythonQt（Slicer）里不少无参 Qt 访问器被暴露为「属性」而非方法：
    用 obj.foo() 会得到 foo 本体再被 () 调用，从而报错 object is not callable。
    PyQt 下则为方法，需加 ()。统一：callable 则调用，否则直接返回值。
    """
    if obj is None:
        return None
    x = getattr(obj, name, None)
    if x is None:
        return None
    return x() if callable(x) else x


def _pythonqt_wh(obj):
    """PythonQt：QWidget.width/height 常为整型属性，调用 () 会报错。"""
    if obj is None:
        return 0, 0
    ww = getattr(obj, "width", None)
    hh = getattr(obj, "height", None)
    pw = ww() if callable(ww) else (ww if ww is not None else 0)
    ph = hh() if callable(hh) else (hh if hh is not None else 0)
    try:
        return int(pw), int(ph)
    except (TypeError, ValueError):
        return 0, 0


def _welcome_effective_wh(page):
    """欢迎页布局用宽高：多屏下 page 可能上报极大尺寸，按主窗口钳制，避免按钮被算到屏外。"""
    pw, ph = _pythonqt_wh(page)
    try:
        mw = slicer.util.mainWindow()
        if mw is not None:
            ww, wh = _pythonqt_wh(mw)
            if ww > 200 and wh > 200 and (pw > ww * 2 or ph > wh * 2):
                pw, ph = ww, wh
    except Exception:
        pass
    return pw, ph


class _WelcomePageResizeWatcher(qt.QObject):
    def __init__(self, callback, parent=None):
        qt.QObject.__init__(self, parent)
        self._cb = callback

    def eventFilter(self, obj, event):
        et = getattr(event, "type", None)
        t = et() if callable(et) else et
        if t == qt.QEvent.Resize:
            try:
                self._cb()
            except Exception:
                pass
        return False


def _qa_label_set_richtext(label, html_src):
    """PythonQt 的 QLabel 常无 setHtml，用 RichText + setText。"""
    if label is None:
        return
    tf = getattr(label, "setTextFormat", None)
    if callable(tf):
        tf(qt.Qt.RichText)
    sh = getattr(label, "setHtml", None)
    if callable(sh):
        sh(html_src)
        return
    st = getattr(label, "setText", None)
    if callable(st):
        st(html_src)


def _qa_te_set_html(text_edit, html_src):
    """QTextEdit.setHtml 在部分绑定下存在；否则退回 setText。"""
    if text_edit is None:
        return
    sh = getattr(text_edit, "setHtml", None)
    if callable(sh):
        sh(html_src)
        return
    st = getattr(text_edit, "setText", None)
    if callable(st):
        st(html_src)


def _echolink_collect_slicer_icon_dirs():
    """Segment Editor / Markups 等模块下的 Icons 目录（用于工具条小图标）。"""
    roots = []
    seen = set()

    def _add(p):
        if not p or p in seen:
            return
        try:
            if os.path.isdir(p):
                seen.add(p)
                roots.append(p)
        except Exception:
            pass

    try:
        for name in dir(slicer.modules):
            if not name or name.startswith("_"):
                continue
            try:
                mod = getattr(slicer.modules, name)
            except Exception:
                continue
            mp = getattr(mod, "path", None)
            if not mp:
                continue
            base = os.path.dirname(mp)
            for sub in (
                os.path.join("Resources", "Icons"),
                os.path.join("Qt", "Resources", "Icons"),
                "Icons",
            ):
                _add(os.path.normpath(os.path.join(base, sub)))
    except Exception:
        pass
    return roots


def _echolink_find_slicer_icon_file(candidate_basenames):
    """在已收集目录中按文件名（可带扩展名）查找第一个存在的文件。"""
    if not candidate_basenames:
        return None
    for d in _echolink_collect_slicer_icon_dirs():
        for base in candidate_basenames:
            names = [base]
            low = base.lower()
            if not (low.endswith(".png") or low.endswith(".svg")):
                names.extend([base + ".png", base + ".svg"])
            for name in names:
                p = os.path.join(d, name)
                try:
                    if os.path.isfile(p):
                        return p
                except Exception:
                    continue
    return None


def _echolink_rail_icon_pixmap(tool_id, size, fg_hex, bg_hex):
    """Slicer 图标缺失时，用极简矢量风占位图（与主题色一致）。"""
    pm = qt.QPixmap(int(size), int(size))
    pm.fill(qt.QColor(bg_hex))
    painter = qt.QPainter(pm)
    try:
        painter.setRenderHint(qt.QPainter.Antialiasing, True)
    except Exception:
        pass
    pen = qt.QPen(qt.QColor(fg_hex))
    pen.setWidth(2)
    painter.setPen(pen)
    # PythonQt：setBrush 需要 QBrush，不能传 Qt.NoBrush 整型 0
    painter.setBrush(qt.QBrush(qt.Qt.NoBrush))
    m = 4
    w, h = int(size) - 2 * m, int(size) - 2 * m
    cx, cy = int(size) // 2, int(size) // 2

    def line(x1, y1, x2, y2):
        painter.drawLine(x1, y1, x2, y2)

    if tool_id == "ruler":
        line(m + 2, int(size) - m - 2, int(size) - m - 2, m + 4)
        painter.drawLine(int(size) - m - 6, m + 2, int(size) - m - 2, m + 6)
    elif tool_id == "ellipse":
        painter.drawEllipse(m, m + 2, w, h - 4)
    elif tool_id == "concentric":
        painter.drawEllipse(m + 2, m + 2, w - 4, h - 4)
        painter.drawEllipse(m + 6, m + 6, w - 12, h - 12)
    elif tool_id == "angle":
        line(m + 2, int(size) - m - 2, cx, m + 4)
        line(cx, m + 4, int(size) - m - 2, int(size) - m - 4)
    elif tool_id == "keypoint":
        painter.setBrush(qt.QBrush(qt.QColor(fg_hex)))
        painter.drawEllipse(cx - 3, cy - 3, 6, 6)
    elif tool_id == "rect_auto_roi":
        painter.drawRect(m + 2, m + 4, w - 4, h - 8)
    elif tool_id == "label":
        painter.drawRect(m + 2, cy - 4, w - 4, 10)
        line(cx - 4, cy + 8, cx + 4, cy + 8)
    elif tool_id == "timeline":
        line(m + 2, cy, int(size) - m - 2, cy)
        painter.drawEllipse(int(size) - m - 8, cy - 3, 6, 6)
    elif tool_id == "bbox3d":
        painter.drawRect(m + 3, m + 5, w - 6, h - 10)
        line(m + 3, m + 5, cx - 2, m)
        line(int(size) - m - 3, m + 5, cx + 2, m)
    elif tool_id == "slice":
        line(cx, m + 2, cx, int(size) - m - 2)
        painter.drawLine(cx - 5, cy, cx + 5, cy)
    elif tool_id == "contour":
        path = qt.QPainterPath()
        path.moveTo(m + 2, cy)
        path.cubicTo(cx - 4, m + 2, cx + 4, int(size) - m - 2, int(size) - m - 2, cy)
        painter.drawPath(path)
    else:
        painter.drawRect(m + 4, m + 4, w - 8, h - 8)
    painter.end()
    return pm


def _echolink_tool_icon(tool_id, candidate_files, size, fg_hex, bg_hex):
    path = _echolink_find_slicer_icon_file(candidate_files)
    if path:
        ic = qt.QIcon(path)
        if not ic.isNull():
            return ic
    return qt.QIcon(_echolink_rail_icon_pixmap(tool_id, size, fg_hex, bg_hex))


def _echolink_qinvoke(obj, method_name):
    """PythonQt：方法可能是 callable，也可能是已绑定的无参属性。"""
    if obj is None:
        return None
    m = getattr(obj, method_name, None)
    if m is None:
        return None
    try:
        return m() if callable(m) else m
    except TypeError:
        return m


def _echolink_qlist_to_pylist(qlist):
    """把 PythonQt 的 QList 转成 Python 列表（registeredEffects 等）。"""
    if qlist is None:
        return []
    out = []
    try:
        n = len(qlist)
        for i in range(int(n)):
            out.append(qlist[i])
        return out
    except Exception:
        pass
    try:
        sz = qlist.size
        n = sz() if callable(sz) else sz
        n = int(n)
        at = getattr(qlist, "at", None)
        if callable(at):
            for i in range(n):
                out.append(at(i))
        else:
            for i in range(n):
                out.append(qlist[i])
        return out
    except Exception:
        pass
    try:
        for x in qlist:
            out.append(x)
        return out
    except Exception:
        pass
    return []


def _echolink_segment_editor_icons_base_dirs():
    """Segment Editor 效果 PNG 所在目录（安装树多种布局）。"""
    roots = []
    seen = set()

    def add(p):
        if not p:
            return
        try:
            pp = os.path.normpath(p)
            if pp in seen or not os.path.isdir(pp):
                return
            seen.add(pp)
            roots.append(pp)
        except Exception:
            pass

    try:
        m = slicer.util.getModule("SegmentEditor")
        if m and getattr(m, "path", None):
            base = os.path.dirname(m.path)
            add(os.path.join(base, "SegmentEditorEffects", "Resources", "Icons"))
    except Exception:
        pass
    try:
        home = slicer.app.slicerHome
        if home:
            import glob

            lib = os.path.join(home, "lib")
            if os.path.isdir(lib):
                for slicer_lib in glob.glob(os.path.join(lib, "Slicer-*")):
                    p = os.path.join(
                        slicer_lib,
                        "qt-scripted-modules",
                        "SegmentEditor",
                        "SegmentEditorEffects",
                        "Resources",
                        "Icons",
                    )
                    add(p)
    except Exception:
        pass
    try:
        for attr in dir(slicer.modules):
            if attr.startswith("_"):
                continue
            try:
                mod = getattr(slicer.modules, attr)
            except Exception:
                continue
            mp = getattr(mod, "path", None)
            if not mp:
                continue
            base = os.path.dirname(mp)
            add(os.path.join(base, "SegmentEditorEffects", "Resources", "Icons"))
    except Exception:
        pass
    return roots


def _echolink_segmentations_widgets_icon_dirs():
    """Segmentations 模块自带 UI 图标（Add、Help、Edit 等），用于兴趣区与辅助按钮。"""
    roots = []
    seen = set()

    def add(p):
        if not p:
            return
        try:
            pp = os.path.normpath(p)
            if pp in seen or not os.path.isdir(pp):
                return
            seen.add(pp)
            roots.append(pp)
        except Exception:
            pass

    try:
        m = slicer.util.getModule("Segmentations")
        if m and getattr(m, "path", None):
            b = os.path.dirname(m.path)
            add(os.path.join(b, "Widgets", "Resources", "Icons"))
            add(os.path.normpath(os.path.join(b, "..", "Widgets", "Resources", "Icons")))
    except Exception:
        pass
    try:
        import glob

        home = slicer.app.slicerHome
        if home:
            for slicer_lib in glob.glob(os.path.join(home, "lib", "Slicer-*")):
                for rel in (
                    ("qt-loadable-modules", "Segmentations", "Widgets", "Resources", "Icons"),
                    ("qt-scripted-modules", "Segmentations", "Widgets", "Resources", "Icons"),
                ):
                    add(os.path.join(slicer_lib, *rel))
    except Exception:
        pass
    return roots


def _echolink_find_png_in_dirs(candidate_basenames, dirs):
    for d in dirs:
        if not d or not os.path.isdir(d):
            continue
        for base in candidate_basenames:
            names = [base]
            low = base.lower()
            if not (low.endswith(".png") or low.endswith(".svg")):
                names.extend([base + ".png", base + ".svg"])
            for name in names:
                p = os.path.join(d, name)
                try:
                    if os.path.isfile(p):
                        return p
                except Exception:
                    continue
    return None


def _echolink_icon_from_dirs(candidate_basenames, dirs):
    p = _echolink_find_png_in_dirs(candidate_basenames, dirs)
    if p:
        ic = qt.QIcon(p)
        if not ic.isNull():
            return ic
    return qt.QIcon()


def _echolink_interest_zone_official_icon(seg_ui_dirs, effects_list):
    """
    兴趣区首键：只使用 Slicer 安装内真实 PNG / 已加载效果图标，避免自绘青色方框。
    """
    # 不含 Draw：避免与「绘制/Paint」画笔撞脸；Draw 仅在最后从效果列表借用
    candidates = (
        "SegmentGeometry",
        "Add",
        "ROI",
        "RectangleROI",
        "Rectangle",
        "Square",
        "Box",
        "Select",
        "Edit",
        "Present",
        "Source",
        "Margin",
        "Hollow",
    )
    for c in candidates:
        ic = _echolink_icon_from_dirs([c], seg_ui_dirs)
        if not ic.isNull():
            return ic
    for d in _echolink_collect_slicer_icon_dirs():
        for c in candidates:
            ic = _echolink_icon_from_dirs([c], [d])
            if not ic.isNull():
                return ic
    for c in candidates:
        p = _echolink_find_slicer_icon_file([c])
        if p:
            ic = qt.QIcon(p)
            if not ic.isNull():
                return ic
    for prefer in ("Margin", "Hollow", "Threshold", "Scissors", "Draw"):
        for e in effects_list or []:
            if e.get("name") == prefer and e.get("icon") and not e["icon"].isNull():
                return e["icon"]
    return qt.QIcon()


def _echolink_rail_icon_in_cell(ic, cell_px):
    """
    右侧分割工具条：在 cell_px 方格内居中显示图标（逻辑像素，与 setIconSize 一致）。
    - 原图小于格子：不放大（避免糊），透明底居中。
    - 原图大于格子：缩小装入（只缩小不放大）。
    """
    if ic is None or ic.isNull():
        return ic
    cell_px = int(cell_px)
    if cell_px < 16:
        return ic
    pm = None
    try:
        sizes = list(ic.availableSizes() or [])
        sizes.sort(key=lambda z: z.width() * z.height(), reverse=True)
        for s in sizes:
            pm = ic.pixmap(s)
            if pm is not None and not pm.isNull():
                break
    except Exception:
        pm = None
    if pm is None or pm.isNull():
        pm = ic.pixmap(qt.QSize(128, 128))
    if pm is None or pm.isNull():
        return ic
    try:
        w, h = int(pm.width()), int(pm.height())
    except Exception:
        return ic
    if w <= 0 or h <= 0:
        return ic
    max_edge = max(w, h)
    if max_edge > cell_px:
        try:
            pm = pm.scaled(cell_px, cell_px, qt.Qt.KeepAspectRatio, qt.Qt.SmoothTransformation)
            w, h = int(pm.width()), int(pm.height())
        except Exception:
            pass
    canvas = qt.QPixmap(cell_px, cell_px)
    canvas.fill(qt.QColor(0, 0, 0, 0))
    painter = qt.QPainter(canvas)
    if not painter.isActive():
        return ic
    painter.setRenderHint(qt.QPainter.SmoothPixmapTransform, False)
    painter.drawPixmap((cell_px - w) // 2, (cell_px - h) // 2, pm)
    painter.end()
    out = qt.QIcon()
    out.addPixmap(canvas)
    return out


def _echolink_icon_for_segment_effect_name(internal_name):
    """按效果内部名（如 Paint、Draw）在安装目录找同名 PNG。"""
    if not internal_name:
        return qt.QIcon()
    for d in _echolink_segment_editor_icons_base_dirs():
        p = os.path.join(d, str(internal_name) + ".png")
        try:
            if os.path.isfile(p):
                ic = qt.QIcon(p)
                if not ic.isNull():
                    return ic
        except Exception:
            continue
    return qt.QIcon()


def _echolink_effects_from_disk_only():
    """工厂列表拿不到时，直接扫描 SegmentEditorEffects/Resources/Icons/*.png。"""
    entries = []
    for d in _echolink_segment_editor_icons_base_dirs():
        try:
            for fn in sorted(os.listdir(d)):
                if not fn.lower().endswith(".png"):
                    continue
                name = os.path.splitext(fn)[0]
                p = os.path.join(d, fn)
                ic = qt.QIcon(p)
                if ic.isNull():
                    continue
                entries.append({"name": name, "title": name, "icon": ic})
        except Exception:
            continue
    seen = set()
    out = []
    for e in entries:
        if e["name"] in seen:
            continue
        seen.add(e["name"])
        out.append(e)
    return out


def _echolink_segment_editor_factory_effects():
    """
    与 Segment Editor 工具条同源：qSlicerSegmentEditorEffectFactory.registeredEffects()
    返回 [{ 'name': str, 'title': str, 'icon': QIcon }, ...]
    """
    out = []
    try:
        fac = slicer.qSlicerSegmentEditorEffectFactory.instance()
        effects = fac.registeredEffects()
        elist = _echolink_qlist_to_pylist(effects)
        for eff in elist:
            if eff is None:
                continue
            name = _echolink_qinvoke(eff, "name")
            if not name:
                continue
            name = str(name)
            title = _echolink_qinvoke(eff, "title")
            title = str(title) if title else name
            icon = _echolink_qinvoke(eff, "icon")
            if icon is None or icon.isNull():
                icon = _echolink_icon_for_segment_effect_name(name)
            if icon is None or icon.isNull():
                p = _echolink_find_slicer_icon_file([name])
                if p:
                    icon = qt.QIcon(p)
            if icon is None or icon.isNull():
                continue
            out.append({"name": name, "title": title, "icon": icon})
    except Exception:
        pass
    return out


def _echolink_segment_editor_effects_for_rail():
    """
    合并三类来源，尽量凑齐与 Segment Editor 一致的效果列表：
    1) EffectFactory.registeredEffects
    2) 磁盘 SegmentEditorEffects/Resources/Icons/*.png
    3) qMRMLSegmentEditorWidget.availableEffectNames + effectByName（补全 C++ 效果如图标）
    4) effectByIndex(0..) 遍历编辑器内全部效果（与左侧列表一致）
    """
    by_name = {}

    def put(e):
        if e and e.get("name"):
            by_name[str(e["name"])] = e

    for e in _echolink_segment_editor_factory_effects():
        put(e)
    for e in _echolink_effects_from_disk_only():
        if e["name"] not in by_name:
            put(e)

    ed = _echolink_resolve_segment_editor_widget()
    if ed is not None:
        try:
            names = _echolink_qlist_to_pylist(ed.availableEffectNames())
            for n in names:
                n = str(n)
                if n in by_name:
                    continue
                eff = None
                try:
                    eff = ed.effectByName(n)
                except Exception:
                    eff = None
                title = n
                ic = qt.QIcon()
                if eff is not None:
                    t = _echolink_qinvoke(eff, "title")
                    if t:
                        title = str(t)
                    ic = _echolink_qinvoke(eff, "icon") or qt.QIcon()
                if ic is None or ic.isNull():
                    ic = _echolink_icon_for_segment_effect_name(n)
                if ic is None or ic.isNull():
                    p = _echolink_find_slicer_icon_file([n])
                    if p:
                        ic = qt.QIcon(p)
                if ic is None or ic.isNull():
                    continue
                put({"name": n, "title": title, "icon": ic})
        except Exception:
            pass

        try:
            i = 0
            while i < 256:
                eff = None
                try:
                    eff = ed.effectByIndex(i)
                except Exception:
                    eff = None
                if eff is None:
                    break
                name = _echolink_qinvoke(eff, "name")
                if not name:
                    i += 1
                    continue
                name = str(name)
                if name in by_name:
                    i += 1
                    continue
                title = _echolink_qinvoke(eff, "title")
                title = str(title) if title else name
                ic = _echolink_qinvoke(eff, "icon") or qt.QIcon()
                if ic.isNull():
                    ic = _echolink_icon_for_segment_effect_name(name)
                if ic.isNull():
                    p = _echolink_find_slicer_icon_file([name])
                    if p:
                        ic = qt.QIcon(p)
                if ic.isNull():
                    i += 1
                    continue
                put({"name": name, "title": title, "icon": ic})
                i += 1
        except Exception:
            pass

    return _echolink_sort_segment_editor_effects(list(by_name.values()))


# 与官方 Segment Editor 默认顺序接近（其余按名称排在后面）
_ECHOLINK_SE_EFFECT_ORDER = (
    "Paint",
    "Draw",
    "Erase",
    "Scissors",
    "Islands",
    "Island",
    "LevelTracing",
    "GrowFromSeeds",
    "FillBetweenSlices",
    "Threshold",
    "Margin",
    "Hollow",
    "Smoothing",
    "Logical",
    "LogicalOperators",
    "Erode",
    "Dilate",
    "MaskVolume",
)


def _echolink_sort_segment_editor_effects(entries):
    def _key(e):
        n = e["name"]
        try:
            return (_ECHOLINK_SE_EFFECT_ORDER.index(n), n.lower())
        except ValueError:
            return (900, n.lower())

    return sorted(entries, key=_key)


def _echolink_resolve_segment_editor_widget():
    """任意已创建的 qMRMLSegmentEditorWidget（模块面板或嵌入布局）。"""
    try:
        mwid = slicer.util.getModuleWidget("SegmentEditor")
        if mwid is not None:
            ed = getattr(mwid, "editor", None)
            if ed is not None:
                return ed
    except Exception:
        pass
    try:
        import qSlicerSegmentationsModuleWidgetsPythonQt as _sew

        cls = _sew.qMRMLSegmentEditorWidget
        mw = slicer.util.mainWindow()
        if mw is not None:
            found = mw.findChildren(cls)
            if found:
                return found[0]
    except Exception:
        pass
    return None


# ──────────────────────────────────────────
# Dify AI 问答核心类
# ──────────────────────────────────────────

class _EcholinkSignalEmitter(qt.QObject):
    """线程安全信号发射器 - 使用 Qt 原生 Signal（Slicer 的 qt 绑定只支持单参数 Signal）
    queryCompleted 传递 JSON 字符串: {"answer": "...", "cid": "..."}"""
    queryCompleted = qt.Signal(str)   # JSON-encoded {"answer":..., "cid":...}
    queryFailed    = qt.Signal(str)   # error_msg

    def __init__(self):
        super().__init__()


class _EcholinkDifyThread(threading.Thread):
    """后台线程：调用 Dify API（非流式，更稳定）"""

    def __init__(self, api_key, app_id, query, conversation_id, emitter, endpoint="https://api.dify.ai/v1"):
        super().__init__(daemon=True)
        self.api_key = api_key
        self.app_id = app_id
        self.query = query
        self.conversation_id = conversation_id
        self.emitter = emitter
        self.endpoint = endpoint.rstrip('/')
        self._stop_event = threading.Event()

    def run(self):
        if requests is None:
            self.emitter.queryFailed.emit('requests 库未安装，请在 Slicer Python 控制台执行: pip install requests')
            return
        url = f"{self.endpoint}/chat-messages"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": {},
            "query": self.query,
            "response_mode": "blocking",   # 非流式，等待完整回复
            "conversation_id": self.conversation_id or "",
            "user": "echolink-user"
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
            if resp.status_code != 200:
                self.emitter.queryFailed.emit(f"HTTP {resp.status_code}: {resp.text[:300]}")
                return
            data = resp.json()
            answer = data.get('answer', '')
            new_cid = data.get('conversation_id', self.conversation_id or '')
            payload = json.dumps({"answer": answer, "cid": new_cid}, ensure_ascii=False)
            self.emitter.queryCompleted.emit(payload)
        except Exception as e:
            self.emitter.queryFailed.emit(str(e))

    def stop(self):
        self._stop_event.set()


# ──────────────────────────────────────────
# 1. 模块入口
# ──────────────────────────────────────────

class EcholinkPlatform(ScriptedLoadableModule):
    """插件元信息"""

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "可聆 Echolink"
        self.parent.categories = ["Medical Platform"]
        self.parent.dependencies = []
        self.parent.contributors = ["超声影像智能标注团队"]
        self.parent.helpText = "可聆 Echolink — 超声影像智能标注平台"
        print("[Echolink] 模块已注册")
        # TODO: 开发完成后重新启用自动激活
        # qt.QTimer.singleShot(1, self._auto_activate)

    @staticmethod
    def _auto_activate():
        """自动激活"""
        try:
            mgr = slicer.app.moduleManager()
            if mgr:
                mgr.setCurrentModule("EcholinkPlatform")
                print("[Echolink] ✅ 自动激活成功")
        except Exception as e:
            print(f"[Echolink] 激活失败: {e}")


# ──────────────────────────────────────────
# 2. 主界面 Widget
# ──────────────────────────────────────────


class _EmbedResizeFilter(qt.QObject):
    """事件过滤器：在嵌入容器 resize 时通知 widget 调整 webview 窗口大小"""
    def __init__(self, widget, embed_host):
        super(_EmbedResizeFilter, self).__init__()
        self._widget = widget
        self._embed_host = embed_host

    def eventFilter(self, obj, event):
        if obj == self._embed_host and event.type() == qt.QEvent.Resize:
            if hasattr(self._widget, '_on_embed_host_resize'):
                self._widget._on_embed_host_resize(event)
        return False


class EcholinkPlatformWidget(ScriptedLoadableModuleWidget):
    """
    两种模式:
    1. 欢迎模式: 全屏欢迎页(无导航)
    2. 工作模式: 顶部栏 + 侧边栏 + 内容区
    """

    # ── 主题色板（与 ruoyi EchoLink：深蓝底 + 深色容器 + 亮青细边）──
    C = {
        'bg_dark': '#050b16',
        'bg_main': '#0c1824',
        'bg_card': '#0a141d',
        'cyan_bright': '#1cfeff',
        'cyan_normal': '#00ffc2',
        'cyan_glow': '#14c9b3',
        'text_white': '#ffffff',
        'text_light': '#eceff1',
        'text_normal': '#9ee5e8',
        'text_dim': '#5c726f',
        'border_normal': '#1f5c58',
        'border_cyan': '#18c2c3',
        'line_muted': 'rgba(100, 210, 215, 0.14)',
        'line_accent': 'rgba(0, 255, 220, 0.32)',
        'outline_soft': 'rgba(0, 255, 194, 0.12)',
        'splitter_line': 'rgba(0, 255, 194, 0.08)',
        'input_border': 'rgba(0, 255, 200, 0.22)',
        'primary': '#18c2c3',
        'primary_hover': '#1cfeff',
    }

    # 智能问答助手显示名（可聆 Echolink 超声影像智能标注平台）
    QA_ASSISTANT_NAME = "小聆"

    def __init__(self, parent=None):
        # pywebview 窗口句柄（用于嵌入）
        self.webview_hwnd = None
        # 共享 WebView：仅在「从智能分析回到数据管理」时写 nav 文件，避免 Vue 已改地址栏后再次 load 入口 URL 造成闪屏
        self._echolink_vue_nav_is_analysis = False

        self.mode = 'welcome'  # 'welcome' 或 'main'
        self.current_page = 'data'
        self.main_stack = None
        self.main_nav_buttons = {}
        self.root_stack = None
        self.custom_font_family = None
        self.embed_host = None

        # 批量标注相关属性
        import queue
        self.annotation_request_queue = queue.Queue()
        self.pending_requests = []
        self.batch_load_flag = False  # 批量加载标志
        # EchoLink 智能标注队列（数据管理批量发来后自动预处理 → ROI → 一键分割 → 保存 → 延迟切下一张）
        self._annotation_smart_queue = None
        self._annotation_smart_idx = 0
        self.ANNOTATION_SMART_DELAY_MS = 1500
        self._annotation_embed_status_timer = None

        ScriptedLoadableModuleWidget.__init__(self, parent)

    def setup(self):
        ScriptedLoadableModuleWidget.setup(self)
        print("🚀 [Echolink] 正在加载界面...")

        # 启动HTTP监听服务
        print("[Echolink] 启动HTTP监听服务...")
        self.startAnnotationListener()

        # 启动队列处理定时器
        self.main_thread_timer = qt.QTimer()
        self.main_thread_timer.timeout.connect(self.processAnnotationRequestQueue)
        self.main_thread_timer.start(100)  # 每100ms检查一次队列
        print("[Echolink] 队列处理定时器已启动")

        mainWin = slicer.util.mainWindow()
        if not mainWin:
            print("[Echolink] 无法获取主窗口")
            return

        try:
            # 第一步：设置窗口标题和加载字体
            print("[Echolink] 设置标题和字体...")
            mainWin.setWindowTitle("可聆 Echolink — 超声影像智能标注平台")
            self._load_custom_font()

            # 第二步：构建根容器（只显示欢迎页）
            print("[Echolink] 构建欢迎页...")
            root = qt.QWidget()
            root.setStyleSheet(f"background-color: {self.C['bg_dark']};")
            root_layout = qt.QVBoxLayout(root)
            root_layout.setContentsMargins(0, 0, 0, 0)
            root_layout.setSpacing(0)

            self.root_stack = qt.QStackedWidget()
            # 先只添加欢迎页
            self.root_stack.addWidget(self._build_welcome_page())
            root_layout.addWidget(self.root_stack)

            # 第三步：替换 centralWidget，保留原始 Slicer 视图控件供标注页使用
            print("[Echolink] 替换 centralWidget...")
            original = mainWin.centralWidget()
            if original:
                original.setParent(None)
                original.setVisible(False)
                self._original_slicer_widget = original  # 保持引用防止被GC
            mainWin.setCentralWidget(root)

            # 第四步：延迟构建主界面
            print("[Echolink] 延迟加载主界面...")
            qt.QTimer.singleShot(500, self._delayed_build_main_interface)
            # 提前预启动数据管理 / 智能分析 WebView（欢迎页期间静默加载）
            qt.QTimer.singleShot(600, self._pre_start_webview_process)

            print("✅ [Echolink] 基础界面加载完成!")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            print("[Echolink] setup 异常:", tb)
            self._show_setup_error(str(e), tb)

    def _delayed_build_main_interface(self):
        """延迟构建主界面，避免阻塞启动"""
        try:
            print("[Echolink] 开始构建主界面...")
            qt.QApplication.processEvents()

            print("[Echolink] -> 调用 _build_main_interface()")
            main_page = self._build_main_interface()
            qt.QApplication.processEvents()

            print("[Echolink] -> 添加到 root_stack")
            self.root_stack.addWidget(main_page)
            qt.QApplication.processEvents()

            print("✅ [Echolink] 主界面构建完成!")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            print("[Echolink] 主界面构建异常:", tb)
            self._show_setup_error("主界面加载失败", tb)

    def _show_setup_error(self, message, detail=None):
        """出错时弹窗显示，便于在没有 Python 控制台时也能看到原因"""
        try:
            msg = qt.QMessageBox()
            msg.setIcon(qt.QMessageBox.Critical)
            msg.setWindowTitle("Echolink 加载失败")
            msg.setText(
                "界面加载时发生错误。\n\n"
                "查看完整报错可打开: 菜单 View → Python Interactor（或 Window → Python Interactor）。"
            )
            msg.setInformativeText(str(message))
            if detail:
                msg.setDetailedText(detail)
            msg.setTextInteractionFlags(qt.Qt.TextSelectableByMouse)
            _echolink_apply_dialog_branding(msg, "Echolink 加载失败")
            msg.exec_()
        except Exception:
            print("[Echolink] 错误详情:", message, detail)

    def _load_custom_font(self):
        """加载庞门正道字体"""
        try:
            font_path = os.path.join(os.path.dirname(__file__), "PangMen.ttf")
            if os.path.exists(font_path):
                font_id = qt.QFontDatabase.addApplicationFont(font_path)
                if font_id != -1:
                    families = qt.QFontDatabase.applicationFontFamilies(font_id)
                    if families:
                        self.custom_font_family = families[0]
                        print(f"✅ [Echolink] 字体加载成功: {self.custom_font_family}")
                    else:
                        print("⚠️ [Echolink] 字体加载失败: 无法获取字体族")
                else:
                    print("⚠️ [Echolink] 字体加载失败: 无效的字体ID")
            else:
                print(f"⚠️ [Echolink] 字体文件不存在: {font_path}")
        except Exception as e:
            print(f"⚠️ [Echolink] 字体加载异常: {e}")

    # ══════════════════════════════════════
    # ── 欢迎页(全屏,无导航) ──
    # ══════════════════════════════════════

    def _build_welcome_page(self):
        """全屏欢迎页：background.png 按 0330-2 方式单次缩放到标签区（IgnoreAspectRatio+SmoothTransformation，减少发糊）；无图时用布局。"""
        page = qt.QWidget()
        page.setObjectName("welcomePage")
        page.setStyleSheet(f"QWidget#welcomePage {{ background: {self.C['bg_dark']}; }}")

        bg_path = os.path.join(os.path.dirname(__file__), "background.png")
        orig_pixmap = None
        if os.path.exists(bg_path):
            pm = qt.QPixmap(bg_path)
            if pm is not None and not pm.isNull():
                orig_pixmap = pm
            else:
                print(f"[Echolink] background.png 无法解码: {bg_path}")
        else:
            print(f"[Echolink] 未找到背景图，请放置: {bg_path}")

        # 无背景图：用布局保证标题、三行说明与「进入首页」始终可见（与当前设计文案一致）
        if orig_pixmap is None:
            root = qt.QVBoxLayout(page)
            root.setContentsMargins(40, 36, 40, 36)
            root.setSpacing(0)
            lw = qt.QWidget()
            lw.setStyleSheet("background: transparent;")
            lw.setLayout(self._build_welcome_left_panel(stretch_bottom=False))
            root.addWidget(lw, 0, qt.Qt.AlignLeft | qt.Qt.AlignTop)
            root.addStretch(1)
            return page

        bg_label = qt.QLabel(page)
        bg_label.setObjectName("welcomeBackground")
        bg_label.setAlignment(qt.Qt.AlignCenter)
        bg_label.setStyleSheet("background: transparent;")
        bg_label.setSizePolicy(qt.QSizePolicy.Expanding, qt.QSizePolicy.Expanding)
        msm = getattr(bg_label, "setMinimumSize", None)
        if callable(msm):
            msm(0, 0)
        bg_label.setPixmap(orig_pixmap)

        main_layout = qt.QVBoxLayout(page)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(bg_label, 1)

        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        enter_btn = qt.QPushButton("进入首页", page)
        enter_btn.setFixedSize(300, 78)
        enter_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #00c4c8;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                font-size: 46px;
                font-weight: bold;
                {font_style}
            }}
            QPushButton:hover {{
                background-color: #00dde2;
            }}
            QPushButton:pressed {{
                background-color: #009fa3;
            }}
        """)
        enter_btn.clicked.connect(self._enter_main_interface)
        # 设计稿 1366×768：X=125；Y 在 0330-2 的 460 基础上略下移（508）
        enter_btn.move(125, 508)
        enter_btn.raise_()

        def relayout_welcome():
            lw, lh = _pythonqt_wh(bg_label)
            pw, ph = _welcome_effective_wh(page)
            if lw > 30 and lh > 30:
                # 与 EcholinkPlatform (0330-2) 一致：一次缩放到目标矩形，铺满无黑边，避免 cover+裁剪二次处理发糊
                sharp = orig_pixmap.scaled(
                    lw, lh,
                    qt.Qt.IgnoreAspectRatio,
                    qt.Qt.SmoothTransformation,
                )
                bg_label.setPixmap(sharp)
                bg_label.setScaledContents(False)
            if pw > 20 and ph > 20:
                bw, bh = _pythonqt_wh(enter_btn)
                if bw < 10 or bh < 10:
                    bw, bh = 300, 78
                bx = max(16, min(int(pw * 125 / 1366), pw - bw - 16))
                by = max(16, min(int(ph * 508 / 768), ph - bh - 16))
                enter_btn.move(bx, by)
                enter_btn.raise_()

        page.installEventFilter(_WelcomePageResizeWatcher(relayout_welcome, page))
        qt.QTimer.singleShot(0, relayout_welcome)
        qt.QTimer.singleShot(200, relayout_welcome)
        qt.QTimer.singleShot(600, relayout_welcome)

        return page

    def _build_welcome_top_bar(self):
        """欢迎页顶部栏"""
        top_bar = qt.QWidget()
        top_bar.setFixedHeight(60)
        top_bar.setStyleSheet(f"""
            QWidget {{
                background-color: transparent;
            }}
        """)

        layout = qt.QHBoxLayout(top_bar)
        layout.setContentsMargins(30, 0, 30, 0)
        layout.setSpacing(16)

        # Logo图标(真实图片)
        logo_label = qt.QLabel()
        logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
        if os.path.exists(logo_path):
            logo_pixmap = qt.QPixmap(logo_path)
            logo_label.setPixmap(logo_pixmap.scaled(
                40, 40,
                qt.Qt.KeepAspectRatio,
                qt.Qt.SmoothTransformation
            ))
        else:
            # 备用: 简化图标
            logo_label.setText("◆")
            logo_label.setAlignment(qt.Qt.AlignCenter)
            logo_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.C['cyan_bright']};
                    font-size: 24px;
                    min-width: 40px;
                    min-height: 40px;
                }}
            """)
        layout.addWidget(logo_label)

        # "可聆"文字和横线的容器
        title_container = qt.QWidget()
        title_layout = qt.QVBoxLayout(title_container)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(2)  # 从8减少到2，让文字和横线更紧密

        # "可聆"文字
        title = qt.QLabel("可聆")
        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.C['cyan_bright']};
                font-size: 20px;
                {font_style}
                font-weight: bold;
                letter-spacing: 2px;
            }}
        """)
        title_layout.addWidget(title)

        # 横线（只从"可聆"下方延伸到中间）
        line = qt.QFrame()
        line.setFrameShape(qt.QFrame.HLine)
        line.setFixedWidth(600)  # 横线长度从400增加到600
        line.setStyleSheet(f"""
            QFrame {{
                background-color: {self.C['border_cyan']};
                max-height: 1px;
                border: none;
            }}
        """)
        title_layout.addWidget(line)

        layout.addWidget(title_container)

        # 中间占位文字(XXXX XXXX)
        center_text = qt.QLabel("XXXX    XXXX")
        center_text.setStyleSheet(f"""
            QLabel {{
                color: {self.C['text_normal']};
                font-size: 14px;
            }}
        """)
        layout.addWidget(center_text)

        layout.addStretch()

        # 右侧用户图标
        user_btn = qt.QPushButton("👤")
        user_btn.setFixedSize(40, 40)
        user_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.C['cyan_bright']};
                color: {self.C['bg_dark']};
                border: none;
                border-radius: 20px;
                font-size: 18px;
            }}
            QPushButton:hover {{
                background-color: {self.C['cyan_glow']};
            }}
        """)
        layout.addWidget(user_btn)

        return top_bar

    def _build_welcome_left_panel(self, stretch_bottom=True):
        """欢迎页左侧文字区。stretch_bottom=False 用于无背景图时的紧凑布局（按钮紧跟末行文案）。"""
        left_panel = qt.QVBoxLayout()
        left_panel.setSpacing(24)

        # "可聆 Echolink"大标题
        title = qt.QLabel("可聆\nEcholink")
        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.C['cyan_bright']};
                font-size: 90px;
                {font_style}
                font-weight: bold;
                letter-spacing: 3px;
                line-height: 1.2;
            }}
        """)
        left_panel.addWidget(title)

        left_panel.addSpacing(16)

        # 功能描述(3行) — 与设计稿/截图一致
        descriptions = [
            "在这里",
            "每一次点击都连接着专业守护",
            "每一步操作都关乎您的健康安心",
        ]

        for desc in descriptions:
            label = qt.QLabel(desc)
            label.setWordWrap(True)
            font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
            label.setStyleSheet(f"""
                QLabel {{
                    color: {self.C['text_light']};
                    font-size: 16px;
                    {font_style}
                    line-height: 1.8;
                }}
            """)
            left_panel.addWidget(label)

        left_panel.addSpacing(40)

        # "进入首页"按钮
        enter_btn = qt.QPushButton("进入首页")
        enter_btn.setFixedSize(260, 60)  # 按钮稍微增大
        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        enter_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self.C['cyan_bright']},
                    stop:1 {self.C['cyan_normal']}
                );
                color: {self.C['bg_dark']};
                border: none;
                border-radius: 30px;
                font-size: 26px;
                {font_style}
                font-weight: bold;
                letter-spacing: 2px;
            }}
            QPushButton:hover {{
                background: {self.C['cyan_glow']};
            }}
            QPushButton:pressed {{
                padding-top: 2px;
            }}
        """)
        enter_btn.clicked.connect(self._enter_main_interface)
        left_panel.addWidget(enter_btn)

        if stretch_bottom:
            left_panel.addStretch()

        return left_panel

    def _build_welcome_right_panel(self):
        """欢迎页右侧大脑图区"""
        right_panel = qt.QWidget()
        right_panel.setFixedSize(645, 575)

        brain_path = os.path.join(os.path.dirname(__file__), "brain_hologram.png")

        print(f"[Echolink] 尝试加载大脑图: {brain_path}")
        print(f"[Echolink] 文件是否存在: {os.path.exists(brain_path)}")
        print(f"[Echolink] 当前目录: {os.path.dirname(__file__)}")
        print(f"[Echolink] 目录中的文件: {os.listdir(os.path.dirname(__file__)) if os.path.dirname(__file__) else 'N/A'}")

        layout = qt.QVBoxLayout(right_panel)
        layout.setContentsMargins(0, -30, 0, 0)
        layout.setAlignment(qt.Qt.AlignTop | qt.Qt.AlignHCenter)

        if os.path.exists(brain_path):
            try:
                brain_label = qt.QLabel()
                brain_pixmap = qt.QPixmap(brain_path)

                if not brain_pixmap.isNull():
                    scaled_pixmap = brain_pixmap.scaled(
                        645, 575,
                        qt.Qt.KeepAspectRatio,
                        qt.Qt.SmoothTransformation
                    )
                    brain_label.setPixmap(scaled_pixmap)
                    brain_label.setAlignment(qt.Qt.AlignCenter)
                    layout.addWidget(brain_label)
                    bw, bh = _pythonqt_wh(brain_pixmap)
                    print(f"✅ [Echolink] 大脑图加载成功! 原始尺寸: {bw}x{bh}")
                else:
                    print(f"⚠️ [Echolink] QPixmap加载失败,图片可能损坏")
                    self._add_brain_placeholder(layout)
            except Exception as e:
                print(f"❌ [Echolink] 大脑图加载异常: {e}")
                self._add_brain_placeholder(layout)
        else:
            print(f"⚠️ [Echolink] brain_hologram.png 文件不存在")
            self._add_brain_placeholder(layout)

        return right_panel

    def _add_brain_placeholder(self, layout):
        """添加大脑图占位符"""
        brain_icon = qt.QLabel("🧠")
        brain_icon.setAlignment(qt.Qt.AlignCenter)
        brain_icon.setStyleSheet(f"""
            QLabel {{
                color: {self.C['cyan_bright']};
                font-size: 120px;
            }}
        """)
        layout.addWidget(brain_icon)

        brain_text = qt.QLabel("全息大脑图\n(请将 brain_hologram.png 放在插件目录)")
        brain_text.setAlignment(qt.Qt.AlignCenter)
        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        brain_text.setStyleSheet(f"""
            QLabel {{
                color: {self.C['text_light']};
                font-size: 14px;
                {font_style}
                margin-top: 20px;
            }}
        """)
        layout.addWidget(brain_text)

    def _create_wave_pixmap(self, w, h):
        """用QPainter绘制科技感波浪装饰（替代background.png）"""
        pixmap = qt.QPixmap(w, h)
        pixmap.fill(qt.Qt.transparent)

        painter = qt.QPainter(pixmap)
        painter.setRenderHint(qt.QPainter.Antialiasing, True)

        # 波浪曲线路径（从左到右平滑起伏，参考设计图）
        path = qt.QPainterPath()
        path.moveTo(0, h * 0.55)
        path.cubicTo(w * 0.12, h * 0.80,
                     w * 0.28, h * 0.85,
                     w * 0.42, h * 0.65)
        path.cubicTo(w * 0.56, h * 0.45,
                     w * 0.72, h * 0.30,
                     w * 1.00, h * 0.20)
        path.lineTo(w, h)
        path.lineTo(0, h)
        path.closeSubpath()

        # 波浪区域渐变填充（顶部透明 → 底部深色）
        grad = qt.QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, qt.QColor(8, 20, 45,   0))
        grad.setColorAt(0.4, qt.QColor(8, 20, 45, 120))
        grad.setColorAt(1.0, qt.QColor(5, 14, 30, 210))
        painter.fillPath(path, qt.QBrush(grad))

        # 波浪轮廓线路径（只画边线，不封闭）
        line = qt.QPainterPath()
        line.moveTo(0, h * 0.55)
        line.cubicTo(w * 0.12, h * 0.80,
                     w * 0.28, h * 0.85,
                     w * 0.42, h * 0.65)
        line.cubicTo(w * 0.56, h * 0.45,
                     w * 0.72, h * 0.30,
                     w * 1.00, h * 0.20)

        # 青色发光描边（多层叠加，外层宽透明 → 内层细亮）
        glow_layers = [
            (qt.QColor(0, 212, 216, 18),  14.0),
            (qt.QColor(0, 212, 216, 40),   9.0),
            (qt.QColor(0, 212, 216, 90),   5.0),
            (qt.QColor(0, 212, 216, 170),  2.5),
            (qt.QColor(180, 255, 255, 220), 1.0),
        ]
        for color, width in glow_layers:
            pen = qt.QPen(color)
            pen.setWidthF(width)
            pen.setCapStyle(qt.Qt.RoundCap)
            pen.setJoinStyle(qt.Qt.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(qt.QBrush())
            painter.drawPath(line)

        painter.end()
        return pixmap

    def _enter_main_interface(self):
        """进入主界面"""
        if not getattr(self, "root_stack", None):
            return
        n = self.root_stack.count
        cnt = n() if callable(n) else n
        if cnt is None or cnt < 2:
            print("[Echolink] 主界面尚未加入 stack，跳过切换")
            return
        if self.mode == "main":
            return
        sci = getattr(self.root_stack, "setCurrentIndex", None)
        if callable(sci):
            sci(1)
        self.mode = "main"
        print("✅ [Echolink] 切换到主界面")

        # Prefer Slicer's own WebWidget. It stays inside Qt and avoids Win32 HWND reparenting.
        if self.current_page == 'data':
            qt.QTimer.singleShot(100, lambda: self._create_native_slicer_webview(
                self.embed_host, self.VUE_URL, '_native_data_webview'))

    # ══════════════════════════════════════
    # ── 主界面(顶栏含模块导航 + 全宽内容区) ──
    # ══════════════════════════════════════

    def _main_nav_items(self):
        """顶栏模块顺序（纯文字，与文档站导航一致，无前置图标）。"""
        return [
            ('data', '数据管理'),
            ('annotation', '智能标注'),
            ('analysis', '智能分析'),
            ('qa', '智能问答'),
        ]

    def _build_main_interface(self):
        """主界面: 顶栏（含右侧模块切换）+ 全宽内容区"""
        print("[Echolink] _build_main_interface: 开始...")
        main = qt.QWidget()
        layout = qt.QVBoxLayout(main)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 顶部栏（含模块导航）
        print("[Echolink] -> 构建顶部栏...")
        qt.QApplication.processEvents()
        header = self._build_main_header()
        layout.addWidget(header)

        # 主体：仅内容区
        print("[Echolink] -> 构建主体...")
        qt.QApplication.processEvents()
        body = qt.QWidget()
        body_layout = qt.QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        print("[Echolink] -> 构建内容区...")
        qt.QApplication.processEvents()
        content = self._build_content_area()
        body_layout.addWidget(content, 1)

        layout.addWidget(body, 1)

        print("[Echolink] _build_main_interface: 完成!")
        return main

    def _ui_device_pixel_ratio(self):
        """主窗口或应用的 devicePixelRatio，用于高分屏下小图标按物理像素缩放。"""
        try:
            mw = slicer.util.mainWindow()
            if mw is not None:
                v = _pythonqt_accessor(mw, "devicePixelRatio")
                if v is not None:
                    return max(1.0, float(v))
        except Exception:
            pass
        try:
            app = qt.QApplication.instance()
            if app is not None:
                v = _pythonqt_accessor(app, "devicePixelRatio")
                if v is not None:
                    return max(1.0, float(v))
        except Exception:
            pass
        return 1.0

    def _scale_header_logo_pixmap(self, pixmap, logical_side):
        """
        将大图（如 1024²）缩到顶栏逻辑边长。高分屏下先按 dpr 放大目标像素再 setDevicePixelRatio，
        避免只生成 38px 位图再被系统拉伸发糊。
        """
        if pixmap is None:
            return None
        is_null = getattr(pixmap, "isNull", None)
        if callable(is_null) and is_null():
            return pixmap
        dpr = self._ui_device_pixel_ratio()
        px = max(1, int(round(logical_side * dpr)))
        scaled = pixmap.scaled(px, px, qt.Qt.KeepAspectRatio, qt.Qt.SmoothTransformation)
        spm = getattr(scaled, "setDevicePixelRatio", None)
        if callable(spm):
            try:
                spm(dpr)
            except Exception:
                pass
        return scaled

    def _build_main_header(self):
        """主界面顶栏：参考文档站（NumPy/pandas）— 左 Logo +「可聆 Echolink」；右为纯文字链，选中为字色+底边线。"""
        header = qt.QWidget()
        header.setFixedHeight(54)
        header.setStyleSheet(f"""
            QWidget {{
                background-color: {self.C['bg_main']};
                border: none;
                border-bottom: 1px solid {self.C['line_muted']};
            }}
        """)

        layout = qt.QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 24, 0)
        layout.setSpacing(0)

        cb = self.C['cyan_bright']
        ff = self.custom_font_family or ""
        ff_rule = ('font-family: "' + ff + '";') if ff else ""

        # ── 左侧：Logo + 可聆 Echolink（与品牌图一致的一行）──
        brand_row = qt.QWidget()
        brand_row.setStyleSheet("background: transparent; border: none;")
        bh = qt.QHBoxLayout(brand_row)
        bh.setContentsMargins(0, 0, 0, 0)
        bh.setSpacing(10)

        logo_side = 40
        logo_label = qt.QLabel()
        logo_label.setStyleSheet("background: transparent; border: none; padding: 0;")
        logo_label.setFixedSize(logo_side, logo_side)
        logo_label.setScaledContents(False)
        logo_label.setAlignment(qt.Qt.AlignCenter)
        base_dir = os.path.dirname(__file__)
        for logo_name in ("qa_ling_avatar.png", "logo.png"):
            logo_path = os.path.join(base_dir, logo_name)
            if os.path.exists(logo_path):
                logo_pixmap = qt.QPixmap(logo_path)
                if logo_pixmap is not None and not logo_pixmap.isNull():
                    logo_label.setPixmap(self._scale_header_logo_pixmap(logo_pixmap, logo_side))
                    break
        else:
            logo_label.setText("◆")
            logo_label.setStyleSheet(f"background: transparent; border: none; color: {cb}; font-size: 22px;")
        bh.addWidget(logo_label, 0, qt.Qt.AlignVCenter)

        # 两字距收紧：两个 QLabel + 小间距，避免整串 letter-spacing 拉大中间空白
        brand_text = qt.QWidget()
        brand_text.setStyleSheet("background: transparent; border: none;")
        bth = qt.QHBoxLayout(brand_text)
        bth.setContentsMargins(0, 0, 0, 0)
        bth.setSpacing(4)
        lbl_style = f"""
            QLabel {{
                color: {cb};
                font-size: 18px;
                font-weight: bold;
                letter-spacing: 0.02em;
                background: transparent;
                border: none;
                padding: 0;
                {ff_rule}
            }}
        """
        lbl_cn = qt.QLabel("可聆")
        lbl_cn.setStyleSheet(lbl_style)
        lbl_en = qt.QLabel("Echolink")
        lbl_en.setStyleSheet(lbl_style)
        bth.addWidget(lbl_cn, 0, qt.Qt.AlignVCenter)
        bth.addWidget(lbl_en, 0, qt.Qt.AlignVCenter)
        bh.addWidget(brand_text, 0, qt.Qt.AlignVCenter)

        layout.addWidget(brand_row, 0, qt.Qt.AlignVCenter)
        layout.addStretch(1)

        # ── 右侧：纯文字导航，项间距略放大（文档站风格）──
        self.main_nav_buttons = {}
        nav_bar = qt.QWidget()
        nav_bar.setStyleSheet("background: transparent;")
        nav_layout = qt.QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(2)
        for page_id, text in self._main_nav_items():
            btn = self._create_main_nav_button(page_id, text)
            self.main_nav_buttons[page_id] = btn
            nav_layout.addWidget(btn)
        layout.addWidget(nav_bar, 0, qt.Qt.AlignVCenter)

        return header

    def _create_main_nav_button(self, page_id, text):
        """顶栏模块：仅文字，扁平；选中态由 _update_main_nav_button_style 绘底边线。"""
        btn = qt.QPushButton(text)
        btn.setFixedHeight(44)
        btn.setMinimumWidth(72)
        btn.setCursor(qt.Qt.PointingHandCursor)
        btn.setProperty("page_id", page_id)
        btn.setCheckable(True)
        btn.setChecked(page_id == self.current_page)
        btn.clicked.connect(lambda checked, pid=page_id: self._switch_page(pid))
        self._update_main_nav_button_style(btn)
        return btn

    def _update_main_nav_button_style(self, btn):
        """文档式导航：透明底；当前项主题色 + 下划线；未选中性灰，悬停提亮。"""
        is_active = btn.isChecked()
        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        cb = self.C['cyan_bright']

        if is_active:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {cb};
                    border: none;
                    border-bottom: 2px solid {cb};
                    border-radius: 0;
                    margin-top: 2px;
                    padding: 10px 14px 8px 14px;
                    font-size: 14px;
                    {font_style}
                    font-weight: bold;
                }}
            """)
        else:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {self.C['text_normal']};
                    border: none;
                    border-bottom: none;
                    border-radius: 0;
                    margin-top: 2px;
                    padding: 10px 14px 10px 14px;
                    font-size: 14px;
                    {font_style}
                }}
                QPushButton:hover {{
                    color: {cb};
                }}
            """)

    def _build_content_area(self):
        """主内容区"""
        print("[Echolink] _build_content_area: 开始...")
        container = qt.QWidget()
        layout = qt.QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)

        self.main_stack = qt.QStackedWidget()

        print("[Echolink] -> 构建数据管理页...")
        qt.QApplication.processEvents()
        self.main_stack.addWidget(self._page_data())        # 0 - 数据管理

        print("[Echolink] -> 构建智能标注页...")
        qt.QApplication.processEvents()
        self.main_stack.addWidget(self._page_annotation())  # 1 - 智能标注

        print("[Echolink] -> 构建智能分析页...")
        qt.QApplication.processEvents()
        self.main_stack.addWidget(self._page_analysis())    # 2 - 智能分析

        print("[Echolink] -> 构建智能问答页...")
        qt.QApplication.processEvents()
        self.main_stack.addWidget(self._page_qa())          # 3 - 智能问答

        layout.addWidget(self.main_stack, 1)
        print("[Echolink] _build_content_area: 完成!")

        return container

    def _create_native_slicer_webview(self, host, url, slot_name):
        """Use Slicer's own qSlicerWebWidget instead of embedding an external HWND."""
        if os.environ.get('ECHOLINK_DISABLE_NATIVE_WEBVIEW') == '1':
            return False
        try:
            web = getattr(self, slot_name, None)
            if web is None:
                web = slicer.qSlicerWebWidget()
                web.setSizePolicy(qt.QSizePolicy.Expanding, qt.QSizePolicy.Expanding)
                host.layout().addWidget(web)
                setattr(self, slot_name, web)
            web.url = qt.QUrl(url) if hasattr(qt, 'QUrl') else url
            web.show()
            print(f'[Echolink] Slicer 原生 WebWidget 已加载: {url}')
            return True
        except Exception as exc:
            print(f'[Echolink] Slicer 原生 WebWidget 加载失败: {exc}')
            return False

    def _native_webview_for_page(self, page_id):
        if page_id == 'data':
            return getattr(self, '_native_data_webview', None)
        if page_id == 'analysis':
            return getattr(self, '_native_analysis_webview', None)
        return None

    def _sync_webview_visibility(self, page_id):
        """Win32 控制 WebView 窗口显示/隐藏"""
        try:
            import ctypes
            SW_SHOW = 5
            SW_HIDE = 0
            user32 = ctypes.windll.user32
            if hasattr(self, 'webview_hwnd') and self.webview_hwnd:
                show_vue = page_id in ('data', 'analysis')
                user32.ShowWindow(self.webview_hwnd, SW_SHOW if show_vue else SW_HIDE)
        except Exception as e:
            print(f"[Echolink] 同步 WebView 可见性失败: {e}")

    def _switch_page(self, page_id):
        """切换页面"""
        if self.current_page == page_id:
            return

        for pid, btn in self.main_nav_buttons.items():
            btn.setChecked(pid == page_id)
            self._update_main_nav_button_style(btn)

        page_map = {
            'data': 0, 'annotation': 1, 'analysis': 2, 'qa': 3
        }
        self.main_stack.setCurrentIndex(page_map.get(page_id, 0))
        self.current_page = page_id

        # Native Qt WebWidget visibility/navigation.
        for native_page in ('data', 'analysis'):
            widget = self._native_webview_for_page(native_page)
            if widget:
                widget.setVisible(native_page == page_id)
        if page_id == 'analysis':
            qt.QTimer.singleShot(60, lambda: self._create_native_slicer_webview(
                self.embed_host_analysis, self.ANALYSIS_URL, '_native_analysis_webview'))

        # Legacy external-window path is retained as an explicit fallback.
        self._sync_webview_visibility(page_id)

        if page_id == 'data' and getattr(self, 'webview_hwnd', None):
            qt.QTimer.singleShot(40, lambda: self._echolink_reparent_shared_webview('data'))
        elif page_id == 'analysis' and getattr(self, 'webview_hwnd', None):
            qt.QTimer.singleShot(40, lambda: self._echolink_reparent_shared_webview('analysis'))

        # 智能标注页：首次切换时嵌入 Slicer 视图区
        if page_id == 'annotation':
            qt.QTimer.singleShot(100, self._init_annotation_views)
            # 每次进入标注页再刷 MedSAMLite 字色（嵌入容器下 Inactive/主题会盖回深字）
            self._echolink_schedule_medsam_restyle()

    # ══════════════════════════════════════
    # ── 各个页面 ──
    # ══════════════════════════════════════

    # Vue网页URL（可配置）
    WEB_BASE_URL = os.environ.get("ECHOLINK_WEB_URL", "http://127.0.0.1:18001").rstrip("/")
    VUE_URL = f"{WEB_BASE_URL}/?showSide=false"
    ANALYSIS_URL = f"{WEB_BASE_URL}/?showSide=false&page=feature/view"

    def _page_data(self):
        """数据管理页 - 自动嵌入 Vue 网页"""
        print("[Echolink] _page_data: 开始...")
        page = qt.QWidget()
        layout = qt.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        # 嵌入容器 - 占满整个页面（与 testvue 版本1 一致：Expanding + MinimumSize）
        self.embed_host = qt.QWidget()
        self.embed_host.setMinimumSize(0, 0)
        self.embed_host.setSizePolicy(qt.QSizePolicy.Expanding, qt.QSizePolicy.Expanding)
        self.embed_host.setStyleSheet(f"""
            QWidget {{
                background-color: {self.C['bg_dark']};
            }}
        """)

        embed_layout = qt.QVBoxLayout(self.embed_host)
        embed_layout.setContentsMargins(0, 0, 0, 0)

        url = self.VUE_URL
        print(f"[Echolink] 网页 URL: {url}")

        layout.addWidget(self.embed_host, 1)

        # 不在此处触发嵌入，由 _enter_main_interface() 在主窗口显示后调用
        print("[Echolink] 数据管理页已创建（等待主窗口显示后嵌入）")

        print("[Echolink] _page_data: 完成!")
        return page

    def _open_url_in_browser(self, url):
        """在外部浏览器中打开 URL"""
        print(f"[Echolink] 打开浏览器: {url}")
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception as e:
            print(f"[Echolink] 打开浏览器失败: {e}")

    def _on_embed_host_resize(self, event):
        """当嵌入容器大小变化时，调整webview窗口大小（优先用 main_stack 尺寸铺满内容区）"""
        if hasattr(self, 'webview_hwnd') and self.webview_hwnd:
            try:
                import ctypes
                user32 = ctypes.windll.user32
                SetWindowPos = user32.SetWindowPos
                SWP_NOZORDER = 0x0004
                SWP_NOACTIVATE = 0x0010
                if hasattr(self, 'main_stack') and self.main_stack and self.main_stack.width > 0 and self.main_stack.height > 0:
                    width = self.main_stack.width
                    height = self.main_stack.height
                else:
                    width = self.embed_host.width
                    height = self.embed_host.height
                SetWindowPos(self.webview_hwnd, 0, 0, 0, width, height, SWP_NOZORDER | SWP_NOACTIVATE)
            except Exception as e:
                print(f"[Echolink] 调整窗口大小时出错: {e}")

    SYSTEM_PYTHON_PATH = os.environ.get('ECHOLINK_WEBVIEW_PYTHON', '')

    def _webview_environment(self):
        env = os.environ.copy()
        for key in ('PYTHONHOME', 'PYTHONPATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM_PLUGIN_PATH',
                    'ITK_AUTOLOAD_PATH', 'SSL_CERT_FILE', 'DESKTOP_UPLOAD_TOKEN', 'DIFY_API_KEY'):
            env.pop(key, None)
        home = env.pop('SLICER_HOME', '')
        if home:
            base = os.path.normcase(os.path.abspath(home)) + os.sep
            env['PATH'] = os.pathsep.join(item for item in env.get('PATH', '').split(os.pathsep)
                                          if not os.path.normcase(os.path.abspath(item)).startswith(base))
        env['PATH'] = os.path.dirname(self.SYSTEM_PYTHON_PATH) + os.pathsep + env.get('PATH', '')
        return env

    def _echolink_hwnd_uint(self, h):
        """统一 HWND 数值，避免 ctypes/GetParent 与 Qt winId 符号不一致导致误判。"""
        if h is None:
            return 0
        try:
            v = int(h)
        except (TypeError, ValueError):
            return 0
        if v < 0:
            v = v & 0xFFFFFFFFFFFFFFFF
        return v

    def _echolink_resolve_embed_parent_hwnd(self, container_qwidget):
        """
        解析可供 SetParent 使用的原生 HWND。
        Slicer/PythonQt 下 QStackedWidget.winId() 常与真实父子链不一致，故对容器强制 WA_NativeWindow，
        并优先 effectiveWinId（若存在）。
        """
        if container_qwidget is None:
            return 0
        try:
            # PythonQt 可能未导出 WA_NativeWindow，Qt5 枚举值一般为 18
            wa_native = getattr(qt.Qt, "WA_NativeWindow", 18)
            container_qwidget.setAttribute(wa_native, True)
        except Exception:
            pass
        try:
            qt.QApplication.processEvents()
            container_qwidget.updateGeometry()
            _ = container_qwidget.winId()
            qt.QApplication.processEvents()
        except Exception:
            pass
        wid = None
        try:
            if hasattr(container_qwidget, "effectiveWinId"):
                wid = container_qwidget.effectiveWinId()
        except Exception:
            wid = None
        if wid is None:
            try:
                wid = container_qwidget.winId()
            except Exception:
                return 0
        try:
            return int(wid)
        except Exception:
            return 0

    def _echolink_pack_gwl_style_for_child_embed(self, style_from_getlong):
        """
        将 GetWindowLongW(GWL_STYLE) 的样式改为可嵌入子窗口，并压成 SetWindowLongW 可接受的 32 位有符号 LONG。
        注意：Python 里 ~0x80000000 会得到无限延伸的负整数，与 style 按位与后可能远超 32 位，触发 ctypes OverflowError。
        """
        WS_CHILD = 0x40000000
        WS_CLIPSIBLINGS = 0x04000000
        WS_POPUP = 0x80000000
        dw = int(style_from_getlong) & 0xFFFFFFFF
        dw = (dw | WS_CHILD | WS_CLIPSIBLINGS) & (0xFFFFFFFF ^ WS_POPUP)
        dw &= 0xFFFFFFFF
        if dw >= 0x80000000:
            return dw - 0x100000000
        return dw

    _ECHOLINK_VUE_NAV_BASENAME = "echolink_vue_nav.url"

    def _echolink_app_data_root(self):
        """与旧版 Qt 默认用户目录思路一致：勿用系统 Temp，避免清理临时文件后丢失登录 Cookie。"""
        if os.environ.get('ECHOLINK_WEBVIEW_DATA_DIR'):
            return os.environ['ECHOLINK_WEBVIEW_DATA_DIR']
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("USERPROFILE")
        if not base:
            import tempfile
            base = tempfile.gettempdir()
        return os.path.join(base, "Echolink")

    def _echolink_ensure_app_data_root(self):
        root = self._echolink_app_data_root()
        try:
            os.makedirs(root, exist_ok=True)
        except OSError:
            pass
        return root

    def _echolink_ruoyi_webengine_persist_dir(self):
        return os.path.join(self._echolink_ensure_app_data_root(), "RuoYiWebEngine")

    def _echolink_vue_nav_path(self):
        return os.path.join(self._echolink_ensure_app_data_root(), self._ECHOLINK_VUE_NAV_BASENAME)

    def _echolink_write_vue_nav_url(self, url):
        try:
            u = (url or "").strip()
            p = self._echolink_vue_nav_path()
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as rf:
                        if rf.read().strip() == u:
                            return
                except OSError:
                    pass
            with open(p, "w", encoding="utf-8") as f:
                f.write(u)
        except Exception as e:
            print(f"[Echolink] 写入导航 URL 失败: {e}")

    def _echolink_reparent_shared_webview(self, which):
        """数据管理 / 智能分析共用同一 PyQt WebEngine：换 Win32 父窗口并通过 nav 文件切换路由（Cookie 一致）。"""
        hwnd = getattr(self, "webview_hwnd", None)
        if not hwnd:
            print(f"[Echolink] reparent({which}): 尚无 webview_hwnd")
            return
        if which == "data":
            host = getattr(self, "embed_host", None)
            url = self.VUE_URL
            self.container_widget = host
        elif which == "analysis":
            host = getattr(self, "embed_host_analysis", None)
            url = self.ANALYSIS_URL
            self.container_widget = host
        else:
            return
        if not host:
            print(f"[Echolink] reparent({which}): 无容器 widget")
            return
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_SHOWWINDOW = 0x0040
            container_winid = self._echolink_resolve_embed_parent_hwnd(host)
            if not container_winid and hasattr(self, "main_stack") and self.main_stack:
                container_winid = self._echolink_resolve_embed_parent_hwnd(self.main_stack)
            if not container_winid:
                print(f"[Echolink] reparent({which}): 无法解析容器 HWND")
                return
            user32.SetParent(hwnd, container_winid)
            rect = wintypes.RECT()
            user32.GetWindowRect(container_winid, ctypes.byref(rect))
            w = rect.right - rect.left
            h = rect.bottom - rect.top
            if w > 0 and h > 0:
                user32.SetWindowPos(hwnd, 0, 0, 0, w, h, SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
            self._embed_parent_hwnd_data = container_winid
            user32.ShowWindow(hwnd, 5)
            if which == "analysis":
                self._echolink_write_vue_nav_url(url)
                self._echolink_vue_nav_is_analysis = True
                print(f"[Echolink] 共享 WebView → 智能分析，已写 nav: {url}")
            elif which == "data":
                if getattr(self, "_echolink_vue_nav_is_analysis", False):
                    self._echolink_write_vue_nav_url(url)
                    self._echolink_vue_nav_is_analysis = False
                    print(f"[Echolink] 共享 WebView → 数据管理，已从分析切回并写 nav: {url}")
            qt.QTimer.singleShot(120, self._performFullResize)
            qt.QTimer.singleShot(450, self._performFullResize)
        except Exception as e:
            print(f"[Echolink] reparent({which}) 异常: {e}")
            import traceback
            traceback.print_exc()

    def _pre_start_webview_process(self):
        """提前预启动数据管理 WebView 进程，让 Vue 在欢迎页期间静默加载"""
        try:
            if getattr(self, "webview_process", None) and self.webview_process.poll() is None:
                print("[Echolink] 数据WebView已在运行，跳过重复预启动")
                return
            import subprocess, tempfile, os
            if not os.path.isfile(self.SYSTEM_PYTHON_PATH):
                print('[Echolink] 未配置内嵌网页 Python；保留外部浏览器入口')
                return
            url = self.VUE_URL
            temp_dir = tempfile.gettempdir()
            script_path = os.path.join(temp_dir, "echolink_vue_embedded.py")
            script_content = self._createPyQtWebViewScript("Echolink-Vue-Embedded")
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(script_content)
            env = self._webview_environment()
            self.webview_process = subprocess.Popen(
                [self.SYSTEM_PYTHON_PATH, script_path, url],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding='utf-8', errors='replace', env=env,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.SW_HIDE)
            self._webview_process_start_time = time.time()
            print(f"[Echolink] 数据WebView预启动 PID={self.webview_process.pid}")
        except Exception as e:
            print(f"[Echolink] 预启动数据WebView失败: {e}")

    def _pre_start_webview_process_analysis(self):
        """已废弃：智能分析与数据管理共用单进程 WebEngine，不再单独预启动。"""
        return

    def _embed_vue_page(self, url="http://localhost/?showSide=false"):
        """嵌入Vue网页 - 使用版本1的PyQt5+独立进程方式"""
        print(f"[Echolink] _embed_vue_page 被调用，URL: {url}")

        if not hasattr(self, 'embed_host') or not self.embed_host:
            print("[Echolink] embed_host 不存在")
            webbrowser.open(url)
            return

        self.container_widget = self.embed_host
        self._current_embed_url = url

        # 如果进程已预启动，计算已等待时间
        if hasattr(self, 'webview_process') and self.webview_process and \
                self.webview_process.poll() is None:
            elapsed_ms = int((time.time() - getattr(self, '_webview_process_start_time', 0)) * 1000)
            wait_ms = max(200, 3000 - elapsed_ms)
            print(f"[Echolink] WebView已预启动 {elapsed_ms}ms，再等 {wait_ms}ms")
            qt.QTimer.singleShot(wait_ms, self._findAndEmbedPyQtWindow)
            return

        if not os.path.isfile(self.SYSTEM_PYTHON_PATH):
            webbrowser.open(url)
            return
        print("[Echolink] 启动独立WebView进程...")
        try:
            import subprocess, tempfile
            temp_dir = tempfile.gettempdir()
            script_path = os.path.join(temp_dir, "echolink_vue_embedded.py")
            script_content = self._createPyQtWebViewScript("Echolink-Vue-Embedded")
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(script_content)
            print(f"[Echolink] 创建脚本: {script_path}")
            env = self._webview_environment()
            self.webview_process = subprocess.Popen(
                [self.SYSTEM_PYTHON_PATH, script_path, url],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding='utf-8', errors='replace', env=env,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.SW_HIDE)
            print(f"[Echolink] WebView进程已启动 (PID: {self.webview_process.pid})")
            qt.QTimer.singleShot(3000, self._findAndEmbedPyQtWindow)
        except Exception as e:
            print(f"[Echolink] 启动WebView进程失败: {e}")
            import traceback
            traceback.print_exc()
            webbrowser.open(url)

    def _createPyQtWebViewScript(self, window_title="Echolink-Vue-Embedded"):
        """创建PyQt5 WebView脚本"""
        import json
        _persist_q = json.dumps(self._echolink_ruoyi_webengine_persist_dir())
        _nav_q = json.dumps(self._echolink_vue_nav_path())
        return f'''
import sys
import os

os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')

try:
    from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineProfile
    from PyQt5.QtCore import QUrl, Qt
except ImportError as e:
    print(f"[WebView] PyQt5导入失败: {{e}}")
    sys.exit(1)

class EmbeddedWebViewWindow(QWidget):
    def __init__(self, url):
        super().__init__()
        self.setWindowTitle("{window_title}")
        self.resize(1280, 960)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        profile = QWebEngineProfile("EcholinkProfile", self)
        profile.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
        _persist = {_persist_q}
        try:
            os.makedirs(_persist, exist_ok=True)
            profile.setPersistentStoragePath(_persist)
            profile.setCachePath(os.path.join(_persist, "cache"))
        except Exception:
            pass

        from PyQt5.QtWebEngineWidgets import QWebEnginePage
        page = QWebEnginePage(profile, self)
        self.webview = QWebEngineView()
        self.webview.setPage(page)
        layout.addWidget(self.webview)
        # 嵌入 Slicer 时视口物理像素与 Chrome 不同，整页缩放与浏览器观感对齐（可用环境变量微调）
        try:
            _echolink_z = float(os.environ.get("ECHOLINK_WEBVIEW_ZOOM", "1.32"))
        except ValueError:
            _echolink_z = 1.32
        self.webview.setZoomFactor(_echolink_z)

        def _echolink_reapply_zoom(ok):
            if ok:
                try:
                    self.webview.setZoomFactor(_echolink_z)
                except Exception:
                    pass

        def _echolink_report_loaded(ok):
            marker = os.environ.get('ECHOLINK_WEBVIEW_READY_FILE')
            if marker:
                import json
                with open(marker, 'w', encoding='utf-8') as stream:
                    json.dump(dict(loaded=bool(ok), url=self.webview.url().toString()), stream)

        page.loadFinished.connect(_echolink_reapply_zoom)
        page.loadFinished.connect(_echolink_report_loaded)
        self.webview.load(QUrl(url))

        self._nav_path = {_nav_q}
        # 不在此预写 nav：由 Slicer 仅在「数据↔智能分析」切换时写入，避免与 Vue 当前 URL 不一致触发多余 load
        try:
            self._nav_mtime = os.path.getmtime(self._nav_path) if os.path.isfile(self._nav_path) else 0
        except Exception:
            self._nav_mtime = 0

        from PyQt5.QtCore import QTimer
        self._nav_timer = QTimer(self)
        self._nav_timer.timeout.connect(self._echolink_poll_nav_url)
        self._nav_timer.start(400)

        # 先 show() 使 HWND 创建并被 EnumWindows 可见，但坐标在任何屏幕之外
        # Slicer 端嵌入时会先 Hide 再设置正确尺寸后 Show
        self.move(-20000, -20000)
        self.show()
        print(f"[WebView] 窗口已创建（屏外），加载: {{url}}")

    def _echolink_poll_nav_url(self):
        try:
            if not os.path.isfile(self._nav_path):
                return
            m = os.path.getmtime(self._nav_path)
            if m <= self._nav_mtime:
                return
            self._nav_mtime = m
            with open(self._nav_path, "r", encoding="utf-8") as _nfp:
                raw = _nfp.read().strip()
            line = raw.splitlines()[0].strip() if raw else ""
            if not line:
                return
            _cur = self.webview.url().toString()
            if line.rstrip("/") == _cur.rstrip("/"):
                return
            self.webview.load(QUrl(line))
            print(f"[WebView] 导航: {{line}}")
        except Exception as _err:
            print(f"[WebView] poll nav: {{_err}}")

def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:80"
    print(f"[WebView] 启动 URL: {{url}}")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    window = EmbeddedWebViewWindow(url)
    print("[WebView] 进入事件循环...")

    try:
        app.exec_()
    except:
        pass

if __name__ == "__main__":
    main()
'''

    def _findAndEmbedPyQtWindow(self):
        """查找PyQt窗口并嵌入"""
        print("[Echolink] 查找PyQt窗口...")

        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

            found_hwnd = [None]

            def enum_callback(hwnd, lParam):
                if not user32.IsWindow(hwnd):
                    return True

                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buffer, length + 1)
                    title = buffer.value

                    if "Echolink-Vue-Embedded" in title:
                        # 验证进程ID
                        process_id = wintypes.DWORD()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))

                        if self.webview_process and hasattr(self.webview_process, 'pid') and process_id.value == self.webview_process.pid:
                            print(f"[Echolink] 找到窗口: {title}, HWND: {hwnd}")
                            found_hwnd[0] = hwnd
                            return False
                return True

            user32.EnumWindows(WNDENUMPROC(enum_callback), 0)

            if found_hwnd[0]:
                self._embedPyQtWindow(found_hwnd[0])
            else:
                print("[Echolink] 未找到PyQt窗口，2秒后重试...")
                qt.QTimer.singleShot(2000, self._findAndEmbedPyQtWindow)

        except Exception as e:
            print(f"[Echolink] 查找窗口失败: {e}")
            import webbrowser
            webbrowser.open(self._current_embed_url)

    def _embedPyQtWindow(self, hwnd):
        """嵌入PyQt窗口到容器（优先 embed_host 独立原生 HWND，避免 QStackedWidget 代理句柄与 GetParent 不一致）"""
        print(f"[Echolink] 嵌入窗口 {hwnd}...")

        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.IsChild.argtypes = [wintypes.HWND, wintypes.HWND]
            user32.IsChild.restype = wintypes.BOOL

            container_qtw = getattr(self, "container_widget", None)
            container_winid = self._echolink_resolve_embed_parent_hwnd(container_qtw)
            container_label = "embed_host"
            if not container_winid and hasattr(self, "main_stack") and self.main_stack:
                container_winid = self._echolink_resolve_embed_parent_hwnd(self.main_stack)
                container_label = "main_stack"
            print(f"[Echolink] 容器HWND({container_label}): {container_winid}")

            # 先获取容器相对于屏幕的位置和尺寸
            container_rect = wintypes.RECT()
            user32.GetWindowRect(container_winid, ctypes.byref(container_rect))
            container_x = container_rect.left
            container_y = container_rect.top
            container_w = container_rect.right - container_rect.left
            container_h = container_rect.bottom - container_rect.top
            print(f"[Echolink] 容器屏幕位置: ({container_x}, {container_y}), 尺寸: {container_w}x{container_h}")

            GWL_STYLE = -16
            SWP_NOZORDER   = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_NOMOVE     = 0x0002
            SWP_NOSIZE     = 0x0001
            SWP_HIDEWINDOW = 0x0080
            SWP_SHOWWINDOW = 0x0040

            # ① 用 SWP_HIDEWINDOW 彻底隐藏（比 ShowWindow 更可靠，不发 WM_SHOWWINDOW）
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                                SWP_NOMOVE | SWP_NOSIZE | SWP_HIDEWINDOW | SWP_NOZORDER)

            # ② 修改样式为子窗口（GWL 值必须在 32 位内；禁止用 ~WS_POPUP 以免 Python int 溢出 ctypes）
            style = user32.GetWindowLongW(hwnd, GWL_STYLE)
            new_style = self._echolink_pack_gwl_style_for_child_embed(style)
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)

            # ③ 嵌入
            user32.SetParent(hwnd, container_winid)
            gp = user32.GetParent(hwnd)
            gp_u = self._echolink_hwnd_uint(gp)
            ct_u = self._echolink_hwnd_uint(container_winid)
            is_ch = bool(user32.IsChild(container_winid, hwnd))
            embedded_ok = (ct_u != 0) and (is_ch or gp_u == ct_u)
            print(f"[Echolink] SetParent 后 GetParent={gp_u} 容器={ct_u} IsChild={is_ch} => ok={embedded_ok}")

            if embedded_ok:
                self._embed_parent_hwnd_data = container_winid
                self.webview_hwnd = hwnd
                # 勿在此处写 nav：子进程已从 argv 加载 VUE_URL，再写文件会触发轮询误判整页 reload 闪屏

                # ④ 设置正确尺寸（窗口仍隐藏）
                user32.SetWindowPos(hwnd, 0, 0, 0, container_w, container_h,
                                    SWP_NOZORDER | SWP_NOACTIVATE)

                # ⑤ 尺寸正确后用 SWP_SHOWWINDOW 一步显示，不经过任何中间状态
                if container_w > 100 and container_h > 100:
                    user32.SetWindowPos(hwnd, 0, 0, 0, container_w, container_h,
                                        SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW)
                    print(f"[Echolink] 首次显示 {container_w}x{container_h}")
                else:
                    print(f"[Echolink] 尺寸为0，等 _performFullResize 显示")

                qt.QTimer.singleShot(300, self._performFullResize)
                qt.QTimer.singleShot(800, self._performFullResize)
                qt.QTimer.singleShot(1500, self._performFullResize)
            else:
                print("[Echolink] 嵌入失败（IsChild/GetParent 均表明未挂到容器上）")
                self._embed_parent_hwnd_data = None

        except Exception as e:
            print(f"[Echolink] 嵌入异常: {e}")
            import traceback
            traceback.print_exc()

    def _performFullResize(self):
        """执行完整的窗口大小调整 - 使用 GetWindowRect 获取容器实际尺寸"""
        if not hasattr(self, 'webview_hwnd') or not self.webview_hwnd:
            return

        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            hwnd = self.webview_hwnd

            # 强制 Qt 布局更新
            qt.QApplication.processEvents()
            if hasattr(self, 'main_stack') and self.main_stack:
                self.main_stack.updateGeometry()
            if hasattr(self, 'container_widget') and self.container_widget:
                self.container_widget.updateGeometry()
            qt.QApplication.processEvents()

            # 使用 Windows API GetWindowRect 获取嵌入容器在屏幕上的实际尺寸
            rect_hwnd = getattr(self, "_embed_parent_hwnd_data", None)
            if not rect_hwnd and hasattr(self, "main_stack") and self.main_stack:
                rect_hwnd = int(self.main_stack.winId())
            if rect_hwnd:
                main_stack_rect = wintypes.RECT()
                user32.GetWindowRect(rect_hwnd, ctypes.byref(main_stack_rect))
                container_width = main_stack_rect.right - main_stack_rect.left
                container_height = main_stack_rect.bottom - main_stack_rect.top
                container_x = main_stack_rect.left
                container_y = main_stack_rect.top
                print(f"[Echolink] 容器实际尺寸(Windows): {container_width}x{container_height} 位置: ({container_x}, {container_y})")
            else:
                container_width = self.container_widget.width
                container_height = self.container_widget.height
                container_x = 0
                container_y = 0
                print(f"[Echolink] 容器尺寸: {container_width}x{container_height}")

            # 子窗口坐标相对于父窗口客户区，必须用 (0,0)
            SWP_FRAMECHANGED = 0x0020
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            # 不用 SWP_SHOWWINDOW，由 ShowWindow 统一控制，避免在错误尺寸时显示
            SWP_FLAGS = SWP_FRAMECHANGED | SWP_NOZORDER | SWP_NOACTIVATE

            user32.SetWindowPos(hwnd, 0, 0, 0, container_width, container_height, SWP_FLAGS)
            user32.MoveWindow(hwnd, 0, 0, container_width, container_height, True)
            user32.SetWindowPos(hwnd, 0, 0, 0, container_width, container_height, SWP_FLAGS)

            # 确认尺寸正确后再显示（消除左上角闪烁）
            if container_width > 100 and container_height > 100:
                user32.ShowWindow(hwnd, 5)  # SW_SHOW
            print(f"[Echolink] 调整完成: {container_width}x{container_height}")
            user32.InvalidateRect(hwnd, None, True)
            user32.UpdateWindow(hwnd)
            user32.BringWindowToTop(hwnd)
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)  # 0 = HWND_TOP

            # 发送WM_SIZE消息 - 包含正确的尺寸参数
            WM_SIZE = 0x0005
            size_lparam = (container_height << 16) | container_width
            user32.SendMessageW(hwnd, WM_SIZE, 0, size_lparam)
            print(f"[Echolink] WM_SIZE消息已发送: {container_width}x{container_height}")

            # 打印实际窗口位置和大小
            rect = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            x = rect.left
            y = rect.top
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            print(f"[Echolink] 嵌入后窗口实际位置: ({x}, {y}), 大小: {width}x{height}")

            # 启动持续监控
            self._startEmbedResizeTimer()

        except Exception as e:
            print(f"[Echolink] 调整大小异常: {e}")
            import traceback
            traceback.print_exc()

    def _startEmbedResizeTimer(self):
        """启动定时器调整嵌入窗口大小"""
        if hasattr(self, '_embed_resize_timer') and self._embed_resize_timer:
            self._embed_resize_timer.stop()

        self._embed_resize_timer = qt.QTimer()
        self._embed_resize_timer.timeout.connect(self._resizeEmbedWindow)
        self._embed_resize_timer.start(500)  # 每500ms调整一次

    def _resizeEmbedWindow(self):
        """调整嵌入窗口大小 - 使用 GetWindowRect 获取实际尺寸"""
        if not hasattr(self, 'webview_hwnd') or not self.webview_hwnd:
            return

        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            SWP_NOZORDER = 0x0004

            # 子窗口位置相对父窗口客户区，始终为 (0,0)；只取容器尺寸
            rect_hwnd = getattr(self, "_embed_parent_hwnd_data", None)
            if not rect_hwnd and hasattr(self, "main_stack") and self.main_stack:
                rect_hwnd = int(self.main_stack.winId())
            if rect_hwnd:
                main_stack_rect = wintypes.RECT()
                user32.GetWindowRect(rect_hwnd, ctypes.byref(main_stack_rect))
                width = main_stack_rect.right - main_stack_rect.left
                height = main_stack_rect.bottom - main_stack_rect.top
            elif hasattr(self, 'container_widget') and self.container_widget:
                width = self.container_widget.width
                height = self.container_widget.height
            else:
                width = height = 0

            if width > 0 and height > 0:
                user32.SetWindowPos(self.webview_hwnd, 0, 0, 0, width, height, SWP_NOZORDER)
                # 第一次调整后停止定时器，避免频繁调整
                if hasattr(self, '_embed_resize_timer') and self._embed_resize_timer:
                    self._embed_resize_timer.stop()
                    print(f"[Echolink] 窗口大小已调整: {width}x{height} 位置: (0, 0)")
        except Exception as e:
            pass  # 忽略调整大小的错误

    def _embed_vue_page_analysis(self, url=None):
        """与数据页共用单 WebView 进程；保留接口供旧调用，实际由 _echolink_reparent_shared_webview 处理。"""
        u = url or self.ANALYSIS_URL
        print(f"[Echolink] _embed_vue_page_analysis(共享进程): {u}")
        self._current_embed_url_analysis = u
        if getattr(self, "webview_hwnd", None):
            qt.QTimer.singleShot(30, lambda: self._echolink_reparent_shared_webview("analysis"))
        else:
            print("[Echolink] 共享 WebView 尚未就绪，稍后在「智能分析」页将自动 reparent")

    def _perform_embed(self):
        """在主线程中执行嵌入操作"""
        print("[Echolink] _perform_embed: 开始执行嵌入...")

        hwnd = getattr(self, '_pending_webview_hwnd', None)
        if not hwnd:
            print("[Echolink] _perform_embed: 没有待嵌入的 hwnd")
            return

        # 转换为整数
        try:
            if isinstance(hwnd, int):
                hwnd_int = hwnd
            elif hasattr(hwnd, 'ToInt32'):  # IntPtr
                hwnd_int = hwnd.ToInt32()
            else:
                hwnd_int = int(hwnd)
        except (ValueError, TypeError) as e:
            print(f"[Echolink] _perform_embed: 转换 hwnd 失败: {e}")
            return

        if not hwnd_int:
            print("[Echolink] _perform_embed: hwnd_int 为空")
            return

        print(f"[Echolink] _perform_embed 正在嵌入窗口 HWND={hwnd_int}...")
        self.webview_hwnd = hwnd_int

        # 获取容器尺寸（PythonQt 下多为 width/height 属性）
        container_w, container_h = _pythonqt_wh(self.embed_host)
        print(f"[Echolink] _perform_embed 容器尺寸: {container_w}x{container_h}")

        # 获取保存的 WinAPI 函数和常量
        SetParent = self._winapi_SetParent
        GetParent = self._winapi_GetParent
        SetWindowPos = self._winapi_SetWindowPos
        GetWindowLong = self._winapi_GetWindowLong
        SetWindowLong = self._winapi_SetWindowLong
        WS_CHILD = self._winapi_WS_CHILD
        WS_VISIBLE = self._winapi_WS_VISIBLE
        SWP_NOZORDER = self._winapi_SWP_NOZORDER
        SWP_SHOWWINDOW = self._winapi_SWP_SHOWWINDOW
        SWP_FRAMECHANGED = self._winapi_SWP_FRAMECHANGED
        GWL_STYLE = self._winapi_GWL_STYLE

        parent_hwnd = self._embed_parent_hwnd

        try:
            result = SetParent(hwnd_int, parent_hwnd)
            print(f"[Echolink] SetParent 返回: {result}")

            # 强制 Qt 更新布局
            qt.QApplication.processEvents()

            # 验证窗口是否真的成为子窗口
            parent = GetParent(hwnd_int)
            print(f"[Echolink] 窗口新父窗口: {parent}")
        except Exception as e:
            print(f"[Echolink] SetParent 失败: {e}")
            import traceback
            traceback.print_exc()
            return

        style = GetWindowLong(hwnd_int, GWL_STYLE)
        SetWindowLong(hwnd_int, GWL_STYLE, style | WS_CHILD | WS_VISIBLE)

        # 立即铺满 - 使用多个标志确保生效
        SetWindowPos(hwnd_int, 0, 0, 0, container_w, container_h,
                     SWP_NOZORDER | SWP_SHOWWINDOW | SWP_FRAMECHANGED)

        # 再连续铺满多次（同步），确保尺寸生效
        import time
        for i in range(5):
            time.sleep(0.05)
            SetWindowPos(hwnd_int, 0, 0, 0, container_w, container_h,
                         SWP_NOZORDER | SWP_SHOWWINDOW | SWP_FRAMECHANGED)

        if getattr(self, 'embed_placeholder', None):
            self.embed_placeholder.hide()

        # 安装 resize 过滤器（在主线程里）
        if not getattr(self, '_embed_resize_filter_installed', False):
            try:
                self._embed_resize_filter = _EmbedResizeFilter(self, self.embed_host)
                self.embed_host.installEventFilter(self._embed_resize_filter)
                self._embed_resize_filter_installed = True
                print("[Echolink] 已安装嵌入区 resize 事件过滤")
            except Exception as ex:
                print(f"[Echolink] 安装 resize 过滤失败（可忽略）: {ex}")

        qt.QApplication.processEvents()
        print("[Echolink] ✅ Vue网页嵌入成功!")

    def _echolink_medsam_container_qss(self):
        """MedSAMLite 嵌入容器级联 QSS：#echolink_medsam_embed 提高优先级，避免 Slicer/EchoLink 深底深字。"""
        bg = self.C["bg_card"]
        return (
            f"#echolink_medsam_embed {{ background-color: {bg}; }}\n"
            "#echolink_medsam_embed QWidget { color: #f2f6fa; }\n"
            "#echolink_medsam_embed QLabel { color: #f2f6fa; }\n"
            "#echolink_medsam_embed QPushButton {\n"
            "  color: #ffffff;\n"
            "  background-color: #3d4d62;\n"
            "  border: 1px solid #5a6f88;\n"
            "  border-radius: 4px;\n"
            "  padding: 6px 12px;\n"
            "  font-weight: 600;\n"
            "  min-height: 22px;\n"
            "}\n"
            "#echolink_medsam_embed QPushButton:hover { background-color: #485a6e; color: #ffffff; }\n"
            "#echolink_medsam_embed QLabel {\n"
            "  color: #dce4ec;\n"
            "  background-color: transparent;\n"
            "  border: none;\n"
            "}\n"
            "#echolink_medsam_embed qMRMLNodeComboBox QLabel {\n"
            "  background-color: transparent;\n"
            "  border: none;\n"
            "}\n"
            "#echolink_medsam_embed QFrame#frmPreprocess, #echolink_medsam_embed QFrame#frmRoiAttach {\n"
            "  background-color: rgba(36, 44, 56, 0.55);\n"
            "  border: 1px solid #3d4d5e;\n"
            "  border-radius: 6px;\n"
            "  padding: 6px;\n"
            "}\n"
            "#echolink_medsam_embed QWidget#medliteVolumeBar {\n"
            "  background-color: rgba(36, 44, 56, 0.55);\n"
            "  border: 1px solid #3d4d5e;\n"
            "  border-radius: 6px;\n"
            "}\n"
            "#echolink_medsam_embed QWidget#medliteVolumeBar QLabel { background-color: transparent; border: none; }\n"
            "#echolink_medsam_embed QPushButton#pbApplyPrep, #echolink_medsam_embed QPushButton#pbAttach, #echolink_medsam_embed QPushButton#pbSegment {\n"
            "  background-color: #455468;\n"
            "  border: 1px solid #5a6d82;\n"
            "}\n"
            "#echolink_medsam_embed ctkCollapsibleButton {\n"
            "  color: #e8eef2;\n"
            "  background-color: #343e4c;\n"
            "  border: 1px solid #455060;\n"
            "  border-radius: 6px;\n"
            "  padding: 8px 10px;\n"
            "  font-weight: 600;\n"
            "  text-align: left;\n"
            "}\n"
            "#echolink_medsam_embed ctkCollapsibleButton:hover {\n"
            "  background-color: #3d4858;\n"
            "  color: #ffffff;\n"
            "}\n"
            "#echolink_medsam_embed QAbstractButton { color: #ffffff; font-weight: 600; }\n"
            "#echolink_medsam_embed QToolButton {\n"
            "  color: #ffffff;\n"
            "  background-color: #3d4d62;\n"
            "  border: 1px solid #5a6f88;\n"
            "  padding: 4px 8px;\n"
            "}\n"
            "#echolink_medsam_embed QComboBox {\n"
            "  color: #f2f6fa;\n"
            "  background-color: #263041;\n"
            "  border: 1px solid #3d4f63;\n"
            "  padding: 2px 8px;\n"
            "}\n"
            "#echolink_medsam_embed QComboBox QAbstractItemView {\n"
            "  color: #f2f6fa;\n"
            "  background-color: #1a2330;\n"
            "  selection-background-color: #2d4a66;\n"
            "}\n"
            "#echolink_medsam_embed QLineEdit, #echolink_medsam_embed QTextEdit {\n"
            "  color: #f2f6fa;\n"
            "  background-color: #1a2330;\n"
            "  border: 1px solid #3d4f63;\n"
            "}\n"
            "#echolink_medsam_embed QGroupBox { color: #ffffff; font-weight: 600; border: 1px solid #3d4f63; margin-top: 10px; }\n"
            "#echolink_medsam_embed QCheckBox, #echolink_medsam_embed QRadioButton { color: #f2f6fa; }\n"
            "#echolink_medsam_embed QListWidget {\n"
            "  color: #f2f6fa;\n"
            "  background-color: #1a2330;\n"
            "  border: 1px solid #3d4f63;\n"
            "}\n"
            "#echolink_medsam_embed qMRMLNodeComboBox { color: #f2f6fa; }\n"
            "#echolink_medsam_embed qMRMLNodeComboBox QLabel { color: #f2f6fa; }\n"
            "#echolink_medsam_embed qMRMLWidget { color: #f2f6fa; }\n"
            "#echolink_medsam_embed qMRMLSegmentEditorWidget QLabel { color: #f2f6fa; }\n"
            "#echolink_medsam_embed qMRMLSegmentEditorWidget QPushButton {\n"
            "  color: #ffffff;\n"
            "  background-color: #3d4d62;\n"
            "  border: 1px solid #5a6f88;\n"
            "}\n"
        )

    def _echolink_polish_widget_tree(self, root):
        try:
            app = qt.QApplication.instance()
            st = app.style()
            chain = [root]
            chain.extend(root.findChildren(qt.QWidget))
            for ww in chain:
                try:
                    st.unpolish(ww)
                    st.polish(ww)
                except Exception:
                    pass
            root.update()
        except Exception:
            pass

    def _echolink_apply_medsam_embed_styles(self):
        try:
            cont = getattr(self, "_echolink_medsam_container", None)
            if cont is not None:
                cont.setStyleSheet(self._echolink_medsam_container_qss())
                self._echolink_polish_widget_tree(cont)
            m = slicer.modules.medsamlite
            w = getattr(m, "widget", None)
            if w is not None and hasattr(w, "restyle_panel_for_dark_ui"):
                w.restyle_panel_for_dark_ui()
                self._echolink_polish_widget_tree(w)
        except Exception as ex:
            logging.warning("[Echolink] MedSAMLite 嵌入样式刷新失败: %s", ex)

    def _echolink_schedule_medsam_restyle(self):
        for ms in (0, 80, 250, 800, 2000):
            qt.QTimer.singleShot(ms, self._echolink_apply_medsam_embed_styles)

    def _annotation_embed_status_idle_text(self):
        return "就绪 · 智能标注"

    def _annotation_embed_status_clear(self):
        lbl = getattr(self, "_annotation_embed_status_label", None)
        if not lbl:
            return
        try:
            lbl.setText(self._annotation_embed_status_idle_text())
            lbl.setToolTip("")
        except Exception:
            pass

    def echoLinkAnnotationStatus(self, message, duration_ms=4000):
        """同步 Slicer 底部状态栏与智能标注页右侧内嵌状态条。"""
        msg = str(message)
        d = int(duration_ms) if duration_ms is not None else 4000
        try:
            if d > 0:
                slicer.util.showStatusMessage(msg, d)
            else:
                slicer.util.showStatusMessage(msg)
        except Exception:
            try:
                slicer.util.showStatusMessage(msg)
            except Exception:
                pass
        lbl = getattr(self, "_annotation_embed_status_label", None)
        if lbl is not None:
            try:
                lbl.setText(msg)
                lbl.setToolTip(msg)
            except Exception:
                pass
        if self._annotation_embed_status_timer is None:
            self._annotation_embed_status_timer = qt.QTimer()
            self._annotation_embed_status_timer.setSingleShot(True)
            self._annotation_embed_status_timer.timeout.connect(self._annotation_embed_status_clear)
        self._annotation_embed_status_timer.stop()
        if d > 0:
            self._annotation_embed_status_timer.start(d)

    def _on_annotation_rail_action(self, action_id):
        """右侧栏保留的 EchoLink 专用动作（兴趣区）；分割效果见 _on_annotation_segment_effect_click。"""
        w = self._echolink_medsam_python_widget()
        if action_id == "rect_auto_roi":
            if w:
                try:
                    w._createAndAttachROI()
                    self.echoLinkAnnotationStatus("已自动放置兴趣区，可在切片上拖动边/角微调。", 6000)
                except Exception as ex:
                    self.echoLinkAnnotationStatus(f"自动放置兴趣区失败：{ex}", 6000)
            else:
                self.echoLinkAnnotationStatus("MedSAMLite 未就绪，无法自动放置兴趣区。", 5000)
            return
        self.echoLinkAnnotationStatus("该工具未实现。", 3000)

    def _on_annotation_segment_effect_click(self, effect_internal_name):
        """与左侧 Segment Editor 相同：激活已注册的分割效果（官方图标 + 官方逻辑）。"""
        name = str(effect_internal_name)
        ed = _echolink_resolve_segment_editor_widget()
        if ed is None:
            self.echoLinkAnnotationStatus(
                "未找到 Segment Editor 界面：请从模块列表打开一次「Segment Editor」，或确认左侧已显示分割编辑器。",
                8000,
            )
            return
        try:
            node = _echolink_qinvoke(ed, "mrmlSegmentEditorNode")
            if node is None:
                self.echoLinkAnnotationStatus(
                    "分割编辑器尚未初始化：请先点击左侧 Segment Editor 面板（或打开该模块）以创建参数节点。",
                    8000,
                )
                return
            ed.setActiveEffectByName(name)
            self.echoLinkAnnotationStatus(f"已激活分割效果：{name}", 4500)
        except Exception as ex:
            self.echoLinkAnnotationStatus(f"切换分割效果失败：{ex}", 6000)

    def _echolink_populate_annotation_rail_effects(self):
        """填充右侧分割工具竖条：Segment Editor 效果 + 兴趣区；按钮顶部密排，底部 stretch 占剩余高度。"""
        vlay = getattr(self, "_annotation_rail_vlayout", None)
        if vlay is None:
            return
        C = self.C
        fg = getattr(self, "_annotation_rail_fg", C.get("cyan_bright", C["text_light"]))
        bg_tile = getattr(self, "_annotation_rail_bg_tile", C["bg_card"])
        icon_px = int(getattr(self, "_annotation_rail_icon_px", 48))
        btn_sz = int(getattr(self, "_annotation_rail_btn_sz", 54))

        while vlay.count():
            it = vlay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        effects = _echolink_segment_editor_effects_for_rail()
        seg_ui_dirs = _echolink_segmentations_widgets_icon_dirs()

        # 兴趣区：优先官方资源；仅当全盘找不到任何 PNG 时才用自绘兜底
        roi_icon = _echolink_interest_zone_official_icon(seg_ui_dirs, effects)
        if roi_icon.isNull():
            roi_icon = _echolink_tool_icon("rect_auto_roi", [], icon_px + 8, fg, bg_tile)
        roi_icon = _echolink_rail_icon_in_cell(roi_icon, icon_px)

        def add_btn(ic, tip, slot):
            tb = qt.QToolButton()
            tb.setToolTip(tip)
            tb.setToolButtonStyle(qt.Qt.ToolButtonIconOnly)
            tb.setAutoRaise(True)
            tb.setFixedSize(btn_sz, btn_sz)
            tb.setSizePolicy(qt.QSizePolicy.Fixed, qt.QSizePolicy.Fixed)
            ic2 = _echolink_rail_icon_in_cell(ic, icon_px)
            tb.setIcon(ic2)
            tb.setIconSize(qt.QSize(icon_px, icon_px))
            tb.clicked.connect(slot)
            vlay.addWidget(tb, 0)
            try:
                vlay.setAlignment(tb, qt.Qt.AlignHCenter)
            except Exception:
                pass

        add_btn(
            roi_icon,
            "自动贴合兴趣区（可再拖动调整），供 MedSAM 使用",
            lambda checked=False: self._on_annotation_rail_action("rect_auto_roi"),
        )

        if not effects:
            hint = qt.QLabel(
                "仍未发现分割效果图标。\n"
                "请从模块列表进入一次「Segment Editor」；若仍无图标，请确认 Slicer 为官方完整安装。"
            )
            hint.setAlignment(qt.Qt.AlignCenter)
            hint.setWordWrap(True)
            hint.setStyleSheet(f"color: {C['text_dim']}; font-size: 9px;")
            hint.setSizePolicy(qt.QSizePolicy.Fixed, qt.QSizePolicy.Preferred)
            vlay.addWidget(hint, 0)
            try:
                vlay.setAlignment(hint, qt.Qt.AlignHCenter)
            except Exception:
                pass
            vlay.addStretch(1)
        else:
            for e in effects:
                ename = e["name"]
                add_btn(
                    e["icon"],
                    f"{e['title']}（Segment Editor · {ename}）",
                    lambda checked=False, n=ename: self._on_annotation_segment_effect_click(n),
                )
            vlay.addStretch(1)

    def _build_annotation_tool_rail(self):
        """右侧栏：单列竖向工具条，Segment Editor 同源效果 + 合并补全 + 延迟刷新。"""
        C = self.C
        fg = C.get("cyan_bright", C["text_light"])
        bg_tile = C["bg_card"]
        icon_px = 48
        btn_sz = 54
        rail = qt.QWidget()
        rail.setObjectName("echolink_annotation_tool_rail")
        rail.setFixedWidth(btn_sz + 6)
        rail.setSizePolicy(qt.QSizePolicy.Fixed, qt.QSizePolicy.Expanding)
        rail.setStyleSheet(
            f"QWidget#echolink_annotation_tool_rail {{ background-color: {C['bg_card']}; "
            f"border-left: 1px solid {C['line_accent']}; }}"
            f"QWidget#echolink_annotation_tool_rail QToolButton {{ border: none; border-radius: 4px; "
            f"padding: 3px; margin: 0px; background: transparent; }}"
            f"QWidget#echolink_annotation_tool_rail QToolButton:hover {{ background: {C['outline_soft']}; }}"
        )
        outer = qt.QVBoxLayout(rail)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        cap = qt.QLabel("分割工具")
        cap.setAlignment(qt.Qt.AlignCenter)
        cap.setStyleSheet(f"color: {C['text_dim']}; font-size: 10px; padding: 4px 0px 2px 0px;")
        outer.addWidget(cap)
        inner = qt.QWidget()
        inner.setStyleSheet("background: transparent;")
        inner.setSizePolicy(qt.QSizePolicy.Fixed, qt.QSizePolicy.Expanding)
        vlay = qt.QVBoxLayout(inner)
        vlay.setContentsMargins(2, 2, 2, 2)
        vlay.setSpacing(0)

        self._annotation_rail_vlayout = vlay
        self._annotation_rail_icon_px = icon_px
        self._annotation_rail_btn_sz = btn_sz
        self._annotation_rail_fg = fg
        self._annotation_rail_bg_tile = bg_tile

        self._echolink_populate_annotation_rail_effects()
        for ms in (0, 200, 800, 2000):
            qt.QTimer.singleShot(ms, self._echolink_populate_annotation_rail_effects)

        outer.addWidget(inner, 1)
        return rail

    def _page_annotation(self):
        """智能标注页 - 左：MedSAMLite控制面板，右：Slicer视图区"""
        print("[Echolink] _page_annotation: 开始...")
        page = qt.QWidget()
        page.setStyleSheet(f"background-color: {self.C['bg_dark']};")
        main_layout = qt.QVBoxLayout(page)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        splitter = qt.QSplitter(qt.Qt.Horizontal)
        splitter.setHandleWidth(3)
        splitter.setStyleSheet(f"QSplitter::handle {{ background: {self.C['splitter_line']}; }}")

        # ── 左侧：MedSAMLite 控制面板 ──
        medsam_container = qt.QWidget()
        medsam_container.setObjectName("echolink_medsam_embed")
        medsam_container.setMinimumWidth(280)
        medsam_container.setMaximumWidth(500)
        medsam_layout = qt.QVBoxLayout(medsam_container)
        medsam_layout.setContentsMargins(0, 0, 0, 0)

        medsam_widget = None
        try:
            medsam_module = slicer.modules.medsamlite
            if medsam_module:
                medsam_widget = medsam_module.widgetRepresentation()
                if medsam_widget:
                    medsam_layout.addWidget(medsam_widget)
                    print("[Echolink] MedSAMLite widget已嵌入")
                else:
                    medsam_layout.addWidget(qt.QLabel("正在加载MedSAMLite..."))
            else:
                medsam_layout.addWidget(qt.QLabel("MedSAMLite未找到，请确保已安装"))
        except Exception as e:
            print(f"[Echolink] 嵌入MedSAMLite失败: {e}")
            import traceback
            traceback.print_exc()
            medsam_layout.addWidget(qt.QLabel(f"加载失败: {e}"))

        self._echolink_medsam_container = medsam_container
        medsam_container.setStyleSheet(self._echolink_medsam_container_qss())
        if medsam_widget is not None:
            self._echolink_schedule_medsam_restyle()
            qt.QTimer.singleShot(0, self._echolink_bind_medsam_host)
            qt.QTimer.singleShot(400, self._echolink_bind_medsam_host)

        splitter.addWidget(medsam_container)

        # ── 右侧：Slicer 视图区容器（懒加载）──
        self._slicer_viewport_host = qt.QWidget()
        self._slicer_viewport_host.setStyleSheet(f"background: {self.C['bg_dark']};")
        vp_layout = qt.QVBoxLayout(self._slicer_viewport_host)
        vp_layout.setContentsMargins(0, 0, 0, 0)
        vp_layout.setSpacing(0)

        # 内嵌状态条（录屏可裁掉 Slicer 底栏时，进程信息仍留在主画面内）
        status_frame = qt.QFrame()
        status_frame.setObjectName("echolink_annotation_status_bar")
        status_frame.setMinimumHeight(30)
        status_frame.setMaximumHeight(72)
        status_frame.setStyleSheet(
            f"QFrame#echolink_annotation_status_bar {{ background-color: {self.C['bg_card']}; "
            f"border-bottom: 1px solid {self.C['line_accent']}; }}"
        )
        sf_layout = qt.QHBoxLayout(status_frame)
        sf_layout.setContentsMargins(12, 4, 12, 4)
        self._annotation_embed_status_label = qt.QLabel("就绪 · 智能标注")
        self._annotation_embed_status_label.setWordWrap(True)
        self._annotation_embed_status_label.setStyleSheet(
            f"color: {self.C['text_light']}; font-size: 13px; background: transparent;"
        )
        sf_layout.addWidget(self._annotation_embed_status_label, 1)
        self._annotation_embed_status_frame = status_frame
        vp_layout.addWidget(status_frame)

        self._slicer_viewport_content = qt.QWidget()
        self._slicer_viewport_content.setStyleSheet(f"background: {self.C['bg_dark']};")
        vp_inner = qt.QVBoxLayout(self._slicer_viewport_content)
        vp_inner.setContentsMargins(0, 0, 0, 0)
        self._viewport_placeholder = qt.QLabel("正在加载影像视图...")
        self._viewport_placeholder.setAlignment(qt.Qt.AlignCenter)
        self._viewport_placeholder.setStyleSheet(f"color: {self.C['text_dim']}; font-size: 14px;")
        vp_inner.addWidget(self._viewport_placeholder)
        vp_layout.addWidget(self._slicer_viewport_content, 1)

        right_split_wrap = qt.QWidget()
        right_split_wrap.setStyleSheet(f"background: {self.C['bg_dark']};")
        rsl = qt.QHBoxLayout(right_split_wrap)
        rsl.setContentsMargins(0, 0, 0, 0)
        rsl.setSpacing(0)
        rsl.addWidget(self._slicer_viewport_host, 1)
        self._annotation_tool_rail = self._build_annotation_tool_rail()
        rsl.addWidget(self._annotation_tool_rail, 0)
        splitter.addWidget(right_split_wrap)

        splitter.setSizes([340, 1200])
        main_layout.addWidget(splitter, 1)

        print("[Echolink] _page_annotation: 完成!")
        return page

    def _init_annotation_views(self):
        """首次进入标注页时，将 Slicer 视图区嵌入右侧容器（懒加载）"""
        if getattr(self, '_annotation_views_initialized', False):
            return
        try:
            lm = slicer.app.layoutManager()
            viewport = lm.viewport()
            if viewport and hasattr(self, '_slicer_viewport_host'):
                if hasattr(self, '_viewport_placeholder') and self._viewport_placeholder:
                    self._viewport_placeholder.setVisible(False)
                content = getattr(self, "_slicer_viewport_content", None) or self._slicer_viewport_host
                viewport.setParent(content)
                content.layout().addWidget(viewport)
                viewport.show()
                # 切换为单视图（红色切片），适合二维影像
                lm.setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutOneUpRedSliceView)
                slicer.app.processEvents()
                self._annotation_views_initialized = True
                self._echolink_bind_medsam_host()
                qt.QTimer.singleShot(100, self._echolink_populate_annotation_rail_effects)
                print("[Echolink] Slicer视图区已嵌入标注页（单视图模式）")
            else:
                print("[Echolink] 无法获取Slicer视图区")
        except Exception as e:
            print(f"[Echolink] 嵌入Slicer视图失败: {e}")
            import traceback
            traceback.print_exc()

    def _page_analysis(self):
        """智能分析页 - 嵌入 Vue 数据分析页面"""
        print("[Echolink] _page_analysis: 开始...")
        page = qt.QWidget()
        layout = qt.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)

        self.embed_host_analysis = qt.QWidget()
        self.embed_host_analysis.setMinimumSize(0, 0)
        self.embed_host_analysis.setSizePolicy(qt.QSizePolicy.Expanding, qt.QSizePolicy.Expanding)
        self.embed_host_analysis.setStyleSheet(f"QWidget {{ background-color: {self.C['bg_dark']}; }}")
        embed_layout = qt.QVBoxLayout(self.embed_host_analysis)
        embed_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.embed_host_analysis, 1)
        try:
            self.embed_host_analysis.installEventFilter(
                _EmbedResizeFilter(self, self.embed_host_analysis))
        except Exception:
            pass

        print("[Echolink] _page_analysis: 完成!")
        return page

    # Dify API 配置（与 MedicalRAG 插件保持一致）
    DIFY_API_KEY = os.environ.get('DIFY_API_KEY', '')
    DIFY_APP_ID = os.environ.get('DIFY_APP_ID', '')
    DIFY_API_ENDPOINT = os.environ.get('DIFY_API_ENDPOINT', 'https://api.dify.ai/v1')

    def _qa_scrollbar_qss(self):
        """智能问答区纵向滚动条：圆角滑块、无箭头，贴近浅色「胶囊」风格并适配深色底。"""
        return """
            QScrollBar:vertical {
                border: none;
                background: rgba(255, 255, 255, 0.05);
                width: 8px;
                margin: 6px 2px 6px 0px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: rgba(160, 210, 215, 0.42);
                min-height: 36px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(190, 235, 240, 0.55);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                width: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """

    def _page_qa(self):
        """智能问答页 - Dify 驱动的聊天界面"""
        self._qa_conversation_id = ""
        self._qa_current_thread = None

        page = qt.QWidget()
        page.setStyleSheet(f"background-color: {self.C['bg_dark']};")
        layout = qt.QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        sb_qss = self._qa_scrollbar_qss()

        # ── 无第二道顶栏：主界面已选「智能问答」，助手名在气泡旁展示即可 ──

        # ── 消息显示区：ScrollArea + 控件行（用户气泡用 QFrame+QSS，圆角在 Qt 中可靠；QTextEdit 富文本常不画 border-radius）──
        self._qa_scroll = qt.QScrollArea()
        self._qa_scroll.setWidgetResizable(True)
        self._qa_scroll.setFrameShape(qt.QFrame.NoFrame)
        self._qa_scroll.setHorizontalScrollBarPolicy(qt.Qt.ScrollBarAlwaysOff)
        self._qa_scroll.setStyleSheet(f"""
            QScrollArea {{ border: none; background-color: {self.C['bg_main']}; }}
            QScrollArea > QWidget > QWidget {{ background-color: {self.C['bg_main']}; }}
            {sb_qss}
        """)

        self._qa_chat_root = qt.QWidget()
        self._qa_chat_root.setStyleSheet(f"background-color: {self.C['bg_main']};")
        root_v = qt.QVBoxLayout(self._qa_chat_root)
        root_v.setContentsMargins(16, 16, 16, 16)
        root_v.setSpacing(0)

        self._qa_welcome_label = qt.QLabel()
        self._qa_welcome_label.setWordWrap(True)
        self._qa_welcome_label.setAlignment(qt.Qt.AlignCenter)
        self._qa_welcome_label.setTextFormat(qt.Qt.RichText)
        self._qa_welcome_label.setStyleSheet(f"background: transparent; padding: 20px; {font_style}")

        self._qa_messages_inner = qt.QWidget()
        self._qa_messages_inner.setStyleSheet("background: transparent;")
        self._qa_messages_layout = qt.QVBoxLayout(self._qa_messages_inner)
        self._qa_messages_layout.setContentsMargins(0, 0, 0, 0)
        self._qa_messages_layout.setSpacing(4)

        root_v.addWidget(self._qa_welcome_label)
        root_v.addWidget(self._qa_messages_inner, 1)

        self._qa_scroll.setWidget(self._qa_chat_root)

        self._qa_messages = []
        self._qa_stream_browser = None
        self._qa_cleared_hint = False
        self._qa_full_rebuild_chat()
        layout.addWidget(self._qa_scroll, 1)

        # ── 状态栏 ──
        self._qa_status = qt.QLabel("")
        self._qa_status.setFixedHeight(24)
        self._qa_status.setStyleSheet(f"color:{self.C['text_dim']}; font-size:12px; {font_style} padding: 0 24px;")
        layout.addWidget(self._qa_status)

        # ── 输入区：左侧「清空对话」（无单独副标题栏，避免与主顶栏重复）──
        input_bar = qt.QWidget()
        input_bar.setFixedHeight(72)
        input_bar.setStyleSheet(f"background-color: {self.C['bg_card']}; border-top: 1px solid {self.C['line_muted']};")
        ib_layout = qt.QHBoxLayout(input_bar)
        ib_layout.setContentsMargins(16, 12, 16, 12)
        ib_layout.setSpacing(12)

        clear_btn = qt.QPushButton("清空对话")
        clear_btn.setToolTip("清空当前聊天记录并重新开始提问（等同新建对话）")
        clear_btn.setFixedSize(96, 48)
        clear_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.06);
                color: {self.C['text_light']};
                border: 1px solid {self.C['outline_soft']};
                border-radius: 8px;
                padding: 0 10px;
                font-size: 12px; {font_style}
            }}
            QPushButton:hover {{
                color: {self.C['cyan_bright']};
                border-color: {self.C['line_accent']};
                background: rgba(28, 254, 255, 0.08);
            }}
        """)
        clear_btn.clicked.connect(self._qa_clear)
        ib_layout.addWidget(clear_btn, 0, qt.Qt.AlignVCenter)

        self._qa_input = qt.QLineEdit()
        self._qa_input.setFixedHeight(48)
        self._qa_input.setPlaceholderText("输入医学问题，按 Enter 发送...")
        self._qa_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.C['bg_main']};
                color: {self.C['text_white']};
                border: 1px solid {self.C['input_border']};
                border-radius: 8px;
                padding: 0 14px;
                font-size: 14px;
                {font_style}
            }}
            QLineEdit:focus {{ border-color: {self.C['line_accent']}; }}
        """)
        self._qa_input.returnPressed.connect(self._qa_send)
        ib_layout.addWidget(self._qa_input, 1)

        self._qa_send_btn = qt.QPushButton("发送")
        self._qa_send_btn.setFixedSize(80, 48)
        self._qa_send_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {self.C['cyan_normal']}, stop:1 {self.C['cyan_bright']});
                color: {self.C['bg_dark']};
                border: none;
                border-radius: 8px;
                font-size: 14px; {font_style} font-weight: bold;
            }}
            QPushButton:hover {{ background: {self.C['cyan_glow']}; }}
            QPushButton:disabled {{ background: rgba(12, 137, 122, 0.28); color: {self.C['text_dim']}; }}
        """)
        # lambda 吸收 clicked(bool) 参数，防止 bool 传入 _qa_send 导致报错
        self._qa_send_btn.clicked.connect(lambda checked=False: self._qa_send())
        ib_layout.addWidget(self._qa_send_btn)
        layout.addWidget(input_bar)

        return page

    def _qa_html_body(self, text):
        """纯文本转 QTextEdit 可用的 HTML 片段（换行保留）。"""
        return html.escape(str(text), quote=False).replace("\n", "<br/>")

    def _qa_plugin_dir(self):
        return os.path.dirname(os.path.abspath(__file__))

    def _qa_load_avatar_pixmap(self, logical_size):
        """助手头像：qa_ling_avatar.png 优先；按 devicePixelRatio 缩放，与主顶栏 Logo 一致避免糊。"""
        base = self._qa_plugin_dir()
        for name in ("qa_ling_avatar.png", "logo.png"):
            fp = os.path.join(base, name)
            if not os.path.isfile(fp):
                continue
            pm = qt.QPixmap(fp)
            if pm is None:
                continue
            is_null = getattr(pm, "isNull", None)
            if callable(is_null) and is_null():
                continue
            return self._scale_header_logo_pixmap(pm, logical_size)
        return None

    def _qa_welcome_html(self, cleared=False):
        """无消息时中央区：仅提示语（助手名在每条回复气泡旁展示）。"""
        _an = self.QA_ASSISTANT_NAME
        _dim = self.C["text_dim"]
        _lg = self.C["text_light"]
        sub = (
            f"聊天记录已清空，请继续向{_an}提问。"
            if cleared
            else "您好！请输入您的医学或影像相关问题，按 Enter 或点击发送。"
        )
        return f"""
            <div style='margin:36px 28px; text-align:center;'>
                <div style='font-size:14px; color:{_lg}; line-height:1.65;'>{sub}</div>
                <div style='font-size:12px; color:{_dim}; margin-top:14px;'>提示：输入栏左侧「清空对话」可清除记录并开始新话题。</div>
            </div>
        """

    def _qa_assistant_inner_html(self, text_plain, streaming=False):
        """助手气泡内 HTML（用于 QTextEdit）。"""
        dim = self.C["text_dim"]
        lg = self.C["text_light"]
        raw = (text_plain or "").strip()
        if not raw and streaming:
            inner = f'<span style="color:{dim};font-size:13px;font-style:italic;">正在生成…</span>'
        else:
            inner = self._qa_html_body(text_plain) if (text_plain or "") != "" else ""
        cursor = f'<span style="color:{dim};">▍</span>' if streaming else ""
        return f'<div style="color:{lg}; font-size:14px; line-height:1.65;">{inner}{cursor}</div>'

    def _qa_fit_assistant_text_height(self, te):
        """只读 QTextEdit 按内容撑开高度，避免大块空白或裁切。"""
        try:
            doc = te.document()
            vp = te.viewport()
            w, _ = _pythonqt_wh(vp) if vp is not None else (0, 0)
            if w < 80:
                swv, _ = _pythonqt_wh(getattr(self, "_qa_scroll", None))
                w = max(280, swv - 120) if swv > 200 else 400
            stw = getattr(doc, "setTextWidth", None)
            if callable(stw):
                stw(float(w))
            sz_m = getattr(doc, "size", None)
            sz = sz_m() if callable(sz_m) else sz_m
            if sz is None:
                h = 80
            else:
                gh = getattr(sz, "height", None)
                h = int(gh() if callable(gh) else gh) + 24
            fh = getattr(te, "setFixedHeight", None)
            if callable(fh):
                fh(max(52, min(h, 4000)))
        except Exception:
            mh = getattr(te, "setMinimumHeight", None)
            if callable(mh):
                mh(80)

    def _qa_scroll_area_to_bottom(self):
        if not hasattr(self, "_qa_scroll"):
            return
        sb = self._qa_scroll.verticalScrollBar()
        if sb is None:
            return
        mx = getattr(sb, "maximum", None)
        v = mx() if callable(mx) else mx
        sv = getattr(sb, "setValue", None)
        if callable(sv):
            sv(v)

    def _qa_clear_messages_layout(self):
        if not hasattr(self, "_qa_messages_layout"):
            return
        lay = self._qa_messages_layout
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _qa_make_user_message_widget(self, text_plain):
        """用户消息：QFrame + QSS 分别设置四角半径（右上小、其余大）。"""
        row = qt.QWidget()
        row.setStyleSheet("background: transparent;")
        hl = qt.QHBoxLayout(row)
        hl.setContentsMargins(0, 6, 0, 6)
        hl.addStretch(1)
        col = qt.QWidget()
        col.setStyleSheet("background: transparent;")
        col_layout = qt.QVBoxLayout(col)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_layout.setSpacing(4)
        lbl_you = qt.QLabel("您")
        lbl_you.setAlignment(qt.Qt.AlignRight)
        lbl_you.setStyleSheet(f"color: {self.C['text_dim']}; font-size: 11px;")
        frame = qt.QFrame()
        frame.setObjectName("qaUserBubble")
        ff = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        frame.setStyleSheet(
            f"""
            QFrame#qaUserBubble {{
                background-color: #eef2f6;
                border: 1px solid rgba(0,0,0,0.06);
                border-top-left-radius: 20px;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 20px;
                border-bottom-left-radius: 20px;
            }}
            QFrame#qaUserBubble QLabel {{
                background: transparent;
                color: #25282e;
                font-size: 14px;
                {ff}
            }}
            """
        )
        fl = qt.QVBoxLayout(frame)
        fl.setContentsMargins(14, 12, 14, 12)
        body = qt.QLabel(str(text_plain))
        body.setWordWrap(True)
        body.setTextInteractionFlags(qt.Qt.TextSelectableByMouse)
        fl.addWidget(body)
        col_layout.addWidget(lbl_you)
        inner_h = qt.QHBoxLayout()
        inner_h.setContentsMargins(0, 0, 0, 0)
        inner_h.addStretch(1)
        inner_h.addWidget(frame, 0)
        col_layout.addLayout(inner_h)
        hl.addWidget(col, 0)
        return row

    def _qa_make_assistant_message_widget(self, text_plain, streaming=False):
        """助手消息：头像 + 只读 QTextEdit（HTML）。"""
        row = qt.QWidget()
        row.setStyleSheet("background: transparent;")
        hl = qt.QHBoxLayout(row)
        hl.setContentsMargins(0, 6, 0, 6)
        hl.setSpacing(10)
        av_side = 40
        av = qt.QLabel()
        av.setFixedSize(av_side, av_side)
        av.setScaledContents(False)
        pm = self._qa_load_avatar_pixmap(av_side)
        if pm is not None:
            av.setPixmap(pm)
        av.setAlignment(qt.Qt.AlignTop | qt.Qt.AlignHCenter)
        av.setStyleSheet("background: transparent; border: none;")
        hl.addWidget(av, 0, qt.Qt.AlignTop)
        col = qt.QWidget()
        col.setStyleSheet("background: transparent;")
        vl = qt.QVBoxLayout(col)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(6)
        name = qt.QLabel(self.QA_ASSISTANT_NAME)
        ff = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""
        name.setStyleSheet(f"color: {self.C['text_dim']}; font-size: 11px; {ff}")
        browser = qt.QTextEdit()
        browser.setReadOnly(True)
        browser.setFrameShape(qt.QFrame.NoFrame)
        browser.setObjectName("qaAssistantBody")
        browser.setHorizontalScrollBarPolicy(qt.Qt.ScrollBarAlwaysOff)
        browser.setVerticalScrollBarPolicy(qt.Qt.ScrollBarAsNeeded)
        try:
            browser.setLineWrapMode(qt.QTextEdit.WidgetWidth)
        except Exception:
            pass
        lg = self.C["text_light"]
        browser.setStyleSheet(
            f"""
            QTextEdit#qaAssistantBody {{
                background: transparent;
                color: {lg};
                border: none;
                font-size: 14px;
                {ff}
            }}
            QTextEdit#qaAssistantBody QScrollBar:vertical {{
                border: none;
                background: rgba(255, 255, 255, 0.06);
                width: 7px;
                margin: 4px 0px 4px 2px;
                border-radius: 3px;
            }}
            QTextEdit#qaAssistantBody QScrollBar::handle:vertical {{
                background: rgba(160, 210, 215, 0.4);
                min-height: 28px;
                border-radius: 3px;
            }}
            QTextEdit#qaAssistantBody QScrollBar::handle:vertical:hover {{
                background: rgba(190, 235, 240, 0.52);
            }}
            QTextEdit#qaAssistantBody QScrollBar::add-line:vertical,
            QTextEdit#qaAssistantBody QScrollBar::sub-line:vertical {{
                height: 0px; width: 0px;
            }}
            QTextEdit#qaAssistantBody QScrollBar::add-page:vertical,
            QTextEdit#qaAssistantBody QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
            """
        )
        _qa_te_set_html(browser, self._qa_assistant_inner_html(text_plain, streaming))
        self._qa_fit_assistant_text_height(browser)
        vl.addWidget(name)
        vl.addWidget(browser)
        hl.addWidget(col, 1)
        return row, browser

    def _qa_full_rebuild_chat(self):
        """根据 _qa_messages 重建全部消息控件。"""
        self._qa_stream_browser = None
        cleared = getattr(self, "_qa_cleared_hint", False)
        self._qa_cleared_hint = False
        if not hasattr(self, "_qa_messages_layout"):
            return
        self._qa_clear_messages_layout()
        if not self._qa_messages:
            _qa_label_set_richtext(self._qa_welcome_label, self._qa_welcome_html(cleared=cleared))
            self._qa_welcome_label.setVisible(True)
            self._qa_messages_inner.setVisible(False)
            self._qa_scroll_area_to_bottom()
            return
        self._qa_welcome_label.setVisible(False)
        self._qa_messages_inner.setVisible(True)
        n = len(self._qa_messages)
        for i, m in enumerate(self._qa_messages):
            if m.get("role") == "user":
                w = self._qa_make_user_message_widget(m.get("text", ""))
                self._qa_messages_layout.addWidget(w)
            else:
                w, br = self._qa_make_assistant_message_widget(
                    m.get("text", ""), m.get("streaming", False)
                )
                self._qa_messages_layout.addWidget(w)
                if m.get("streaming") and i == n - 1:
                    self._qa_stream_browser = br
        self._qa_messages_layout.addStretch(1)
        self._qa_scroll_area_to_bottom()
        qt.QTimer.singleShot(0, self._qa_scroll_area_to_bottom)

    def _qa_refresh_chat(self):
        """兼容旧调用：整页重建。"""
        self._qa_full_rebuild_chat()

    def _qa_add_message(self, role, text):
        """追加一条已完成的消息（非流式），并重绘会话。"""
        if not hasattr(self, "_qa_messages"):
            self._qa_messages = []
        self._qa_messages.append({"role": role, "text": text})
        self._qa_refresh_chat()

    def _qa_send(self):
        """发送问题 - 使用轮询方案，完全不依赖 Qt Signal / clicked(bool) 问题"""
        print("[QA] _qa_send 被调用")
        if not hasattr(self, '_qa_input'):
            print("[QA] _qa_input 不存在")
            return
        query = str(self._qa_input.text).strip()
        print(f"[QA] 问题: {repr(query)}")
        if not query:
            return

        self._qa_input.clear()
        self._qa_send_btn.setEnabled(False)
        # 进度改由对话内「正在生成…」展示，底部状态栏保持空白
        self._qa_status.setText("")
        if not hasattr(self, "_qa_messages"):
            self._qa_messages = []
        self._qa_messages.append({"role": "user", "text": query})
        self._qa_messages.append({"role": "assistant", "text": "", "streaming": True})
        self._qa_refresh_chat()

        # 用共享字典传递结果；accum 供流式刷新，后台线程写、主线程轮询
        result = {"done": False, "answer": None, "error": None, "cid": "", "accum": ""}

        api_key      = self.DIFY_API_KEY
        app_id       = self.DIFY_APP_ID
        endpoint     = self.DIFY_API_ENDPOINT
        conv_id      = self._qa_conversation_id

        def do_request():
            try:
                if not api_key:
                    result['error'] = '请配置 DIFY_API_KEY 后再使用问答功能'
                    result['done'] = True
                    return
                if requests is None:
                    result['error'] = 'requests 未安装'
                    result['done'] = True
                    return
                url = f"{endpoint.rstrip('/')}/chat-messages"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "inputs": {}, "query": query,
                    "response_mode": "streaming",
                    "conversation_id": conv_id or "",
                    "user": "slicer_user"
                }
                print(f"[QA] 请求 Dify (streaming): {url}")
                # connect 10s 超时，每次 read 60s（Agent 流式响应可能很长）
                resp = requests.post(url, headers=headers, json=payload,
                                     timeout=(10, 180), stream=True)
                print(f"[QA] 响应状态: {resp.status_code}")
                if resp.status_code != 200:
                    result['error'] = f"HTTP {resp.status_code}: {resp.text[:300]}"
                    result['done'] = True
                    return
                # 解析 SSE 流，累积 answer
                full_answer = ""
                new_cid = conv_id or ""
                chunk_count = 0
                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.decode('utf-8') if isinstance(raw_line, bytes) else raw_line
                    if not line.startswith('data: '):
                        continue
                    data_str = line[6:].strip()
                    if data_str == '[DONE]':
                        break
                    try:
                        data = json.loads(data_str)
                        event = data.get('event', '')
                        if event in ('message', 'agent_message', 'text_chunk'):
                            chunk = data.get('answer', '') or data.get('text', '')
                            if chunk:
                                full_answer += chunk
                                result['accum'] = full_answer
                                chunk_count += 1
                                if chunk_count % 10 == 1:
                                    print(f"[QA] 已接收 {chunk_count} 片段, 当前长度: {len(full_answer)}")
                        elif event == 'message_end':
                            new_cid = data.get('conversation_id', new_cid)
                            break   # 收到结束事件立即退出，不等 TCP 关闭
                        elif event == 'error':
                            result['error'] = data.get('message', '未知错误')
                            result['done'] = True
                            return
                    except Exception:
                        pass
                result['answer'] = full_answer
                result['accum'] = full_answer
                result['cid'] = new_cid
                result['done'] = True
                print(f"[QA] 回复完成，总长度: {len(full_answer)}, 共 {chunk_count} 片段")
            except Exception as e:
                print(f"[QA] 请求异常: {e}")
                result['error'] = str(e)
                result['done']  = True

        t = threading.Thread(target=do_request, daemon=True)
        t.start()

        # 主线程轮询：未完成时每 ~90ms 刷新流式正文；完成时收尾
        def poll():
            if not result["done"]:
                acc = result.get("accum") or ""
                if self._qa_messages and self._qa_messages[-1].get("streaming"):
                    last = self._qa_messages[-1]
                    if last.get("text") != acc:
                        last["text"] = acc
                        br = getattr(self, "_qa_stream_browser", None)
                        if br is not None:
                            _qa_te_set_html(br, self._qa_assistant_inner_html(acc, True))
                            self._qa_fit_assistant_text_height(br)

                            def _after_stream(b=br):
                                self._qa_fit_assistant_text_height(b)
                                self._qa_scroll_area_to_bottom()

                            qt.QTimer.singleShot(0, _after_stream)
                        else:
                            self._qa_refresh_chat()
                qt.QTimer.singleShot(90, poll)
                return
            self._qa_send_btn.setEnabled(True)
            self._qa_status.setText("")
            if self._qa_messages and self._qa_messages[-1].get("streaming"):
                self._qa_messages[-1]["streaming"] = False
            if result["error"]:
                if self._qa_messages and self._qa_messages[-1].get("role") == "assistant":
                    self._qa_messages[-1]["text"] = f"请求失败：{result['error']}"
                else:
                    self._qa_messages.append({"role": "assistant", "text": f"请求失败：{result['error']}"})
            else:
                self._qa_conversation_id = result["cid"] or self._qa_conversation_id
                final_txt = result.get("answer") or result.get("accum") or ""
                if not final_txt:
                    final_txt = "（未收到回复）"
                if self._qa_messages and self._qa_messages[-1].get("role") == "assistant":
                    self._qa_messages[-1]["text"] = final_txt
                else:
                    self._qa_messages.append({"role": "assistant", "text": final_txt})
            self._qa_refresh_chat()

        qt.QTimer.singleShot(90, poll)

    def _qa_clear(self):
        """清空聊天记录"""
        self._qa_conversation_id = ""
        self._qa_messages = []
        self._qa_cleared_hint = True
        if hasattr(self, "_qa_full_rebuild_chat"):
            self._qa_full_rebuild_chat()

    # ═══════════════════════════════════════════════════════
    # HTTP 监听服务 - 用于接收 Vue 网页的批量标注请求
    # ═══════════════════════════════════════════════════════

    def startAnnotationListener(self):
        """启动标注请求监听服务"""
        try:
            import threading
            from http.server import HTTPServer, BaseHTTPRequestHandler
            import json

            class AnnotationRequestHandler(BaseHTTPRequestHandler):
                def __init__(self, widget, *args, **kwargs):
                    self.widget = widget
                    super().__init__(*args, **kwargs)

                def do_OPTIONS(self):
                    """处理 CORS 预检请求"""
                    self.send_response(200)
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
                    self.send_header('Access-Control-Allow-Headers', 'Content-Type')
                    self.end_headers()

                def do_POST(self):
                    if self.path == '/api/annotation/batch':
                        import hmac
                        token = os.environ.get('DESKTOP_UPLOAD_TOKEN')
                        if token and not hmac.compare_digest(token.encode(), self.headers.get('X-EchoLink-Desktop-Key', '').encode()):
                            self.send_error(403)
                            return
                        try:
                            print("[Echolink] 收到批量标注请求")
                            content_length = int(self.headers['Content-Length'])
                            if not 0 < content_length <= 100_000:
                                self.send_error(413)
                                return
                            post_data = self.rfile.read(content_length)
                            request_data = json.loads(post_data.decode('utf-8'))

                            items = request_data.get('items') or []
                            dataset_id = request_data.get('dataset_id')

                            if not isinstance(items, list) or len(items) == 0:
                                raise ValueError("items为空或不是数组")

                            image_paths = []
                            for item in items:
                                image_path = item.get('image_path')
                                if image_path:
                                    image_paths.append({
                                        'path': image_path,
                                        'case_id': item.get('case_id'),
                                        'dataset_id': dataset_id or item.get('dataset_id')
                                    })

                            print(f"[Echolink] 批量标注: {len(image_paths)} 张图像")

                            self.widget.annotation_request_queue.put({
                                'type': 'batch',
                                'items': image_paths,
                                'dataset_id': dataset_id
                            })

                            self.send_response(200)
                            self.send_header('Content-type', 'application/json')
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
                            self.end_headers()

                            response = {"success": True, "message": f"收到 {len(image_paths)} 张图像的批量标注请求"}
                            self.wfile.write(json.dumps(response).encode('utf-8'))

                        except Exception as e:
                            print(f"[Echolink] 处理批量标注请求失败: {e}")
                            self.send_response(500)
                            self.send_header('Content-type', 'application/json')
                            self.end_headers()
                            self.wfile.write(json.dumps({"success": False, "message": str(e)}).encode('utf-8'))
                    else:
                        self.send_response(404)
                        self.end_headers()

                def log_message(self, format, *args):
                    pass

            # 启动服务器线程
            def run_server():
                try:
                    server = HTTPServer(('127.0.0.1', 5555), lambda *args, **kwargs: AnnotationRequestHandler(self, *args, **kwargs))
                    print(f"[Echolink] HTTP监听服务已启动: http://127.0.0.1:5555")
                    server.serve_forever()
                except Exception as e:
                    print(f"[Echolink] HTTP服务器启动失败: {e}")

            thread = threading.Thread(target=run_server, daemon=True)
            thread.start()
            print("[Echolink] HTTP监听线程已启动")

        except Exception as e:
            print(f"[Echolink] 启动监听服务失败: {e}")
            import traceback
            traceback.print_exc()

    def processAnnotationRequestQueue(self):
        """处理队列中的标注请求"""
        try:
            # A later request must not replace the currently interactive ROI queue.
            if self._annotation_smart_queue or self.batch_load_flag or self.annotation_request_queue.empty():
                return
            request = self.annotation_request_queue.get_nowait()
            if request.get('type') == 'batch':
                items = request.get('items', [])
                print(f"[Echolink] 处理批量标注请求: {len(items)} 张图像")
                self.batch_load_flag = True
                try:
                    self.handleBatchAnnotation(items, request.get('dataset_id'))
                finally:
                    self.batch_load_flag = False
            else:
                print(f"[Echolink] 未知请求类型: {request.get('type')}")

        except Exception as e:
            print(f"[Echolink] 处理队列异常: {e}")

    def handleBatchAnnotation(self, items, dataset_id):
        """处理批量标注 - 加载图像到MedSAMLite"""
        try:
            if not items:
                print("[Echolink] 没有图像需要加载")
                return

            print(f"[Echolink] 开始批量加载 {len(items)} 张图像...")

            # 切换到智能标注页面
            self._switch_page('annotation')

            loaded_nodes = []

            # 用 BatchProcessState 抑制每次 loadVolume 后的视图自动更新
            # 避免影像依次闪过的现象，加载完成后统一更新一次
            brand_timer = qt.QTimer()
            brand_timer.setInterval(40)
            brand_timer.timeout.connect(_echolink_brand_loading_top_level_windows)
            brand_timer.start()
            try:
                slicer.mrmlScene.StartState(slicer.vtkMRMLScene.BatchProcessState)
                try:
                    for idx, item in enumerate(items):
                        image_path = item.get('path')
                        if not image_path:
                            continue
                        print(f"[Echolink] 加载图像 {idx+1}/{len(items)}: {image_path}")
                        try:
                            _echolink_brand_loading_top_level_windows()
                            qt.QApplication.processEvents()
                            volume_node = slicer.util.loadVolume(image_path, properties={"singleFile": True})
                            if volume_node:
                                try:
                                    volume_node.SetAttribute("OriginalImagePath", image_path)
                                except Exception:
                                    pass
                                loaded_nodes.append({
                                    'node': volume_node,
                                    'path': image_path,
                                    'case_id': item.get('case_id'),
                                    'dataset_id': item.get('dataset_id')
                                })
                                print(f"[Echolink] ✓ 成功加载: {volume_node.GetName()}")
                        except Exception as e:
                            print(f"[Echolink] ✗ 加载失败: {image_path}, 错误: {e}")
                finally:
                    slicer.mrmlScene.EndState(slicer.vtkMRMLScene.BatchProcessState)
            finally:
                try:
                    brand_timer.stop()
                except Exception:
                    pass

            print(f"[Echolink] 成功加载 {len(loaded_nodes)} 张图像")

            # 立即将视图设为第一张影像，再启动智能标注队列
            if loaded_nodes:
                first_node = loaded_nodes[0]['node']
                try:
                    slicer.util.setSliceViewerLayers(background=first_node)
                except Exception:
                    pass
                print(f"[Echolink] 设置第一张图像: {first_node.GetName()}")
                self._annotation_smart_queue = loaded_nodes
                self._annotation_smart_idx = 0
                qt.QTimer.singleShot(500, lambda: self._annotation_smart_after_volume_ready(first_node))

            print("[Echolink] 批量加载完成!")
            print("[Echolink] 智能标注队列已启动：自动预处理 → 交互 ROI → 侧栏点「分割」→ 保存后自动下一张")

        except Exception as e:
            print(f"[Echolink] 批量加载图像失败: {e}")
            import traceback
            traceback.print_exc()

    def _echolink_medsam_python_widget(self):
        """MedSAMLite 模块的 Python Widget（非 Qt wrapper）。"""
        try:
            mod = slicer.modules.medsamlite
            if not mod:
                return None
            rep = mod.widgetRepresentation()
            if rep is None:
                return None
            return rep.self() if hasattr(rep, "self") else None
        except Exception:
            return None

    def _echolink_bind_medsam_host(self):
        """MedSAMLite 经 _echolink_host 将状态同步到内嵌条（含非队列的手动标注）。"""
        w = self._echolink_medsam_python_widget()
        if w:
            try:
                w._echolink_host = self
                if hasattr(w, "echolink_set_embedded_panel_mode"):
                    w.echolink_set_embedded_panel_mode(True)
            except Exception:
                pass

    def _echolink_batch_save_all_via_medsam_panels(self):
        """刷新侧栏「批量保存」列表、全选并执行与按钮相同的批量 PNG 导出。"""
        w = self._echolink_medsam_python_widget()
        if not w:
            try:
                _echolink_message_warning(
                    slicer.util.mainWindow(),
                    _ECHOLINK_DIALOG_TITLE,
                    "未找到 MedSAMLite 模块，无法批量保存。",
                )
            except Exception:
                pass
            return
        try:
            w.refreshAnnotatedImagesList()
        except Exception as ex:
            try:
                _echolink_message_warning(
                    slicer.util.mainWindow(),
                    _ECHOLINK_DIALOG_TITLE,
                    f"刷新已标注列表失败：{ex}",
                )
            except Exception:
                pass
            return
        try:
            cnt = w.selected_nodes_list.count
        except Exception:
            cnt = 0
        if not cnt:
            try:
                _echolink_message_information(
                    slicer.util.mainWindow(),
                    _ECHOLINK_DIALOG_TITLE,
                    "当前场景中没有可批量保存的已标注图像（列表为空）。",
                )
            except Exception:
                pass
            return
        try:
            w.selectAllAnnotatedImages()
            w.batchSaveAnnotations()
        except Exception as ex:
            try:
                _echolink_message_warning(
                    slicer.util.mainWindow(),
                    _ECHOLINK_DIALOG_TITLE,
                    f"批量保存过程异常：{ex}",
                )
            except Exception:
                pass

    def _annotation_smart_show_completion_dialog(self):
        """智能标注队列全部成功走完后：提示并可一键触发侧栏批量保存。"""
        try:
            mw = slicer.util.mainWindow()
            rb = _echolink_message_question(
                mw,
                "智能标注完成",
                "队列中的影像已全部处理完成。\n\n"
                "是否立即在左侧「批量保存标注结果」中全选并导出全部已标注为 PNG？\n"
                "（与「批量保存选中的标注 (PNG)」按钮效果相同。）\n\n"
                "选择「否」可稍后自行勾选部分图像再保存。",
                qt.QMessageBox.Yes | qt.QMessageBox.No,
                qt.QMessageBox.Yes,
            )
            if rb == qt.QMessageBox.Yes:
                self._echolink_batch_save_all_via_medsam_panels()
        except Exception:
            print("[Echolink] 智能标注队列已全部处理完成。")

    def _annotation_smart_after_volume_ready(self, volume_node):
        """批量加载后：同步 MedSAMLite 当前卷并进入当前队列项。"""
        self.setMedSAMLiteCurrentVolume(volume_node)
        qt.QTimer.singleShot(400, self._annotation_smart_begin_current)

    def _annotation_smart_reset_flags(self):
        w = self._echolink_medsam_python_widget()
        if not w:
            return
        for attr in (
            "_echolink_smart_session",
            "_echolink_auto_infer_after_send",
            "_echolink_on_smart_segmentation_shown",
            "_echolink_smart_fail_callback",
            "_echolink_skip_us_comparison",
        ):
            if hasattr(w, attr):
                try:
                    delattr(w, attr)
                except Exception:
                    setattr(w, attr, None)
        try:
            w.echolink_restore_standard_panel_widgets()
        except Exception:
            pass

    def _annotation_smart_fail(self, message):
        """失败停住（规格）：提示并结束智能会话。"""
        self._annotation_smart_reset_flags()
        self._annotation_smart_queue = None
        self._annotation_smart_idx = 0
        try:
            _echolink_user_alert(True, str(message))
        except Exception:
            print(f"[Echolink] 智能标注已暂停: {message}")

    def _annotation_smart_begin_current(self):
        """对队列中当前张：静默预处理 → 交互 ROI → 注册分割完成回调。"""
        q = self._annotation_smart_queue
        if not q:
            return
        idx = self._annotation_smart_idx
        if idx >= len(q):
            self._annotation_smart_reset_flags()
            self._annotation_smart_queue = None
            self._annotation_smart_idx = 0
            self._annotation_smart_show_completion_dialog()
            return

        entry = q[idx]
        vol = entry.get("node")
        if vol is None or not slicer.mrmlScene.IsNodePresent(vol):
            self._annotation_smart_fail(f"队列第 {idx + 1} 张影像节点无效，已暂停。")
            return

        w = self._echolink_medsam_python_widget()
        if not w:
            self._annotation_smart_fail("未找到 MedSAMLite 模块，无法继续智能标注。")
            return

        w._echolink_host = self
        w._echolink_smart_session = True
        w._echolink_skip_us_comparison = True
        w._echolink_auto_infer_after_send = False

        def _fail_cb(msg):
            self._annotation_smart_fail(msg)

        w._echolink_smart_fail_callback = _fail_cb

        def _on_shown():
            w._echolink_on_smart_segmentation_shown = None
            try:
                cur = w.qNodeSelect.currentNode() if w.qNodeSelect else None
                if not cur:
                    self._annotation_smart_fail("保存失败：当前无选中体积。")
                    return
                ok = w.saveAnnotationAsPNG(cur, require_platform_sync=True)
                if not ok:
                    self._annotation_smart_fail("保存标注或同步到平台失败，队列已暂停。请检查磁盘路径与 AI 服务。")
                    return
                n = len(self._annotation_smart_queue or [])
                try:
                    self.echoLinkAnnotationStatus(
                        f"已保存 ({self._annotation_smart_idx + 1}/{n})，{self.ANNOTATION_SMART_DELAY_MS // 1000}s 后切换下一张…",
                        2500,
                    )
                except Exception:
                    pass
                qt.QTimer.singleShot(self.ANNOTATION_SMART_DELAY_MS, self._annotation_smart_advance)
            except Exception as ex:
                self._annotation_smart_fail(f"保存或后续流程异常: {ex}")

        w._echolink_on_smart_segmentation_shown = _on_shown

        try:
            w.ui.pbApplyPrep.setVisible(False)
            if hasattr(w.ui, "frmPreprocess"):
                w.ui.frmPreprocess.setVisible(False)
            if hasattr(w.ui, "frmRoiAttach"):
                w.ui.frmRoiAttach.setVisible(False)
            else:
                w.ui.pbAttach.setVisible(False)
        except Exception:
            pass

        self.setMedSAMLiteCurrentVolume(vol)
        try:
            self.echoLinkAnnotationStatus(
                f"智能标注 {idx + 1}/{len(q)}：正在预处理…", 4000
            )
        except Exception:
            pass

        try:
            w.applyPreprocessQuiet()
        except Exception as ex:
            self._annotation_smart_fail(f"预处理失败: {ex}")
            return

        try:
            self.echoLinkAnnotationStatus(
                "预处理完成。请在影像上交互放置 ROI，然后在侧栏点击「发送图像（准备分割）」同一按钮完成分割（一次点击即可）。",
                10000,
            )
        except Exception:
            pass

        try:
            w.startInteractiveRoiPlacement()
        except Exception as ex:
            self._annotation_smart_fail(f"进入 ROI 交互模式失败: {ex}")

    def _annotation_smart_advance(self):
        """下一张队列影像。"""
        q = self._annotation_smart_queue
        if not q:
            return
        self._annotation_smart_idx = int(self._annotation_smart_idx) + 1
        if self._annotation_smart_idx >= len(q):
            self._annotation_smart_reset_flags()
            self._annotation_smart_queue = None
            self._annotation_smart_idx = 0
            self._annotation_smart_show_completion_dialog()
            return
        nxt = q[self._annotation_smart_idx]["node"]
        try:
            slicer.util.setSliceViewerLayers(background=nxt, fit=True)
        except Exception:
            pass
        self._annotation_smart_after_volume_ready(nxt)

    def _find_medsam_volume_node_combo(self, medsam_widget):
        """获取 MedSAMLite「选择图像」下拉。新版 Slicer 为 qMRMLNodeComboBox，且模块在 Python 侧持有 self.qNodeSelect。"""
        try:
            py = medsam_widget.self() if hasattr(medsam_widget, "self") else None
            if py is not None:
                qns = getattr(py, "qNodeSelect", None)
                if qns is not None and hasattr(qns, "setCurrentNode"):
                    return qns
        except Exception:
            pass
        for cls_name in ("qMRMLNodeComboBox", "qSlicerNodeComboBox"):
            cls = getattr(slicer, cls_name, None)
            if cls is None:
                continue
            try:
                w = medsam_widget.findChild(cls, "qNodeSelect")
                if w:
                    return w
            except Exception:
                continue
        try:
            for c in medsam_widget.findChildren(qt.QWidget):
                oname = c.objectName
                if oname == "qNodeSelect" and hasattr(c, "setCurrentNode"):
                    return c
        except Exception:
            pass
        return None

    def setMedSAMLiteCurrentVolume(self, volume_node):
        """设置MedSAMLite的当前图像"""
        try:
            medsam_module = slicer.modules.medsamlite
            if not medsam_module:
                print("[MedSAMLite] 模块未加载")
                return False

            medsam_widget = medsam_module.widgetRepresentation()
            if not medsam_widget:
                print("[MedSAMLite] widget未加载")
                return False

            qNodeSelect = self._find_medsam_volume_node_combo(medsam_widget)
            if not qNodeSelect:
                print("[MedSAMLite] 未找到图像选择控件 qNodeSelect")
                return False

            qNodeSelect.setCurrentNode(volume_node)
            print(f"[MedSAMLite] 已设置当前节点: {volume_node.GetName()}")

            # 触发 MedSAMLite 完整更新
            try:
                medsam_widget.self().onVolumeNodeChanged(volume_node)
                print("[MedSAMLite] onVolumeNodeChanged 已调用")
            except Exception as e2:
                print(f"[MedSAMLite] onVolumeNodeChanged 调用失败（可忽略）: {e2}")

            return True

        except Exception as e:
            print(f"[MedSAMLite] 设置当前图像失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _create_placeholder_page(self, title_text, subtitle_text):
        """创建空白占位页面"""
        page = qt.QWidget()
        layout = qt.QVBoxLayout(page)
        layout.setAlignment(qt.Qt.AlignCenter)

        font_style = f'font-family: "{self.custom_font_family}";' if self.custom_font_family else ""

        icon = qt.QLabel("⚙️")
        icon.setAlignment(qt.Qt.AlignCenter)
        icon.setStyleSheet(f"font-size: 80px;")
        layout.addWidget(icon)

        title = qt.QLabel(title_text)
        title.setAlignment(qt.Qt.AlignCenter)
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.C['cyan_bright']};
                font-size: 28px;
                {font_style}
                font-weight: bold;
                margin-top: 20px;
            }}
        """)
        layout.addWidget(title)

        subtitle = qt.QLabel(subtitle_text)
        subtitle.setAlignment(qt.Qt.AlignCenter)
        subtitle.setStyleSheet(f"""
            QLabel {{
                color: {self.C['text_normal']};
                font-size: 16px;
                {font_style}
                margin-top: 12px;
            }}
        """)
        layout.addWidget(subtitle)

        return page


# ──────────────────────────────────────────
# 3. Logic (占位)
# ──────────────────────────────────────────

class EcholinkPlatformLogic(ScriptedLoadableModuleLogic):
    def __init__(self, parent=None):
        super().__init__(parent)


# ═══════════════════════════════════════════════════════
# 测试函数 - 可以在Slicer的Python控制台调用
# ═══════════════════════════════════════════════════════

def test_annotation_listener():
    """测试HTTP监听服务是否正常工作"""
    import requests
    try:
        response = requests.post(
            'http://127.0.0.1:5555/api/annotation/batch',
            json={
                'items': [
                    {'image_path': 'test1.nii.gz', 'case_id': 'test001'},
                    {'image_path': 'test2.nii.gz', 'case_id': 'test002'}
                ],
                'dataset_id': 'test_dataset'
            }
        )
        print(f"响应状态: {response.status_code}")
        print(f"响应内容: {response.json()}")
    except Exception as e:
        print(f"测试失败: {e}")