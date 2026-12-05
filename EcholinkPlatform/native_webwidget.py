"""Native Slicer WebWidget lifecycle and navigation adapter.

This module intentionally contains no application-specific routing.  It keeps the
large Slicer widget focused on page composition while centralising the fragile
qSlicerWebWidget/PythonQt compatibility code.
"""
from __future__ import annotations


class NativeWebWidgetManager:
    """Create, cache, navigate and dispose Slicer-native web widgets."""

    def __init__(self, owner, qt_module, slicer_module):
        self.owner = owner
        self.qt = qt_module
        self.slicer = slicer_module
        self._widgets = {}
        self._urls = {}
        self._load_signal_bound = set()
        self._retry_counts = {}

    @staticmethod
    def _call(obj, name, *args):
        method = getattr(obj, name, None)
        if callable(method):
            return method(*args)
        return None

    def _to_url(self, url):
        qurl = getattr(self.qt, "QUrl", None)
        if qurl is None:
            return url
        try:
            return qurl(str(url))
        except Exception:
            return url

    def _bind_diagnostics(self, slot_name, web):
        if slot_name in self._load_signal_bound:
            return
        signal = getattr(web, "loadFinished", None)
        connect = getattr(signal, "connect", None)
        if not callable(connect):
            return

        def _on_finished(ok):
            target = self._urls.get(slot_name, "")
            print("[Echolink] Slicer WebWidget loadFinished slot=%s ok=%s url=%s" %
                  (slot_name, bool(ok), target))
            if ok:
                self._retry_counts[slot_name] = 0
                return
            # Local dev servers and the Slicer event loop can race during startup.
            # Retry once without creating another widget or a second browser process.
            attempts = self._retry_counts.get(slot_name, 0)
            if attempts >= 1 or not target:
                return
            self._retry_counts[slot_name] = attempts + 1
            timer_cls = getattr(self.qt, "QTimer", None)
            if timer_cls is not None and hasattr(timer_cls, "singleShot"):
                def _retry():
                    widget = self.widget(slot_name)
                    reload_page = getattr(widget, "reload", None) if widget is not None else None
                    if callable(reload_page):
                        reload_page()
                    else:
                        self._urls.pop(slot_name, None)
                        self.create_or_navigate(
                            getattr(self.owner, "embed_host", None) if slot_name == "_native_data_webview"
                            else getattr(self.owner, "embed_host_analysis", None), target, slot_name)
                timer_cls.singleShot(800, _retry)

        try:
            connect(_on_finished)
            self._load_signal_bound.add(slot_name)
        except Exception:
            # PythonQt signal signatures differ slightly between Slicer builds.
            pass

    def create_or_navigate(self, host, url, slot_name):
        if host is None:
            return False
        factory = getattr(self.slicer, "qSlicerWebWidget", None)
        if not callable(factory):
            return False

        web = self._widgets.get(slot_name)
        if web is None:
            web = getattr(self.owner, slot_name, None)
        if web is None:
            try:
                web = factory()
                size_policy = getattr(self.qt, "QSizePolicy", None)
                if size_policy is not None:
                    self._call(web, "setSizePolicy", size_policy.Expanding, size_policy.Expanding)
                layout = getattr(host, "layout", lambda: None)()
                if layout is None:
                    layout_cls = getattr(self.qt, "QVBoxLayout", None)
                    if layout_cls is not None:
                        layout = layout_cls(host)
                        self._call(layout, "setContentsMargins", 0, 0, 0, 0)
                if layout is None:
                    return False
                self._call(layout, "addWidget", web)
                self._widgets[slot_name] = web
                setattr(self.owner, slot_name, web)
            except Exception as exc:
                print("[Echolink] 创建 Slicer 原生 WebWidget 失败: %s" % exc)
                return False

        target = str(url)
        try:
            if self._urls.get(slot_name) != target:
                setter = getattr(web, "setUrl", None)
                if callable(setter):
                    try:
                        # Slicer 5.12 PythonQt exposes setUrl(QString), while
                        # some Qt builds expose setUrl(QUrl). Prefer QString for
                        # the native qSlicerWebWidget binding and fall back to QUrl.
                        setter(target)
                    except Exception:
                        setter(self._to_url(target))
                else:
                    qurl = self._to_url(target)
                    try:
                        web.url = qurl
                    except Exception:
                        web.url = target
                self._urls[slot_name] = target
            self._call(web, "setVisible", True)
            self._call(web, "show")
            self._bind_diagnostics(slot_name, web)
            print("[Echolink] Slicer 原生 WebWidget 已就绪 slot=%s url=%s" % (slot_name, target))
            return True
        except Exception as exc:
            print("[Echolink] Slicer 原生 WebWidget 导航失败 slot=%s: %s" % (slot_name, exc))
            return False

    def widget(self, slot_name):
        return self._widgets.get(slot_name) or getattr(self.owner, slot_name, None)

    def show_only(self, slot_name):
        for name, widget in list(self._widgets.items()):
            self._call(widget, "setVisible", name == slot_name)

    def dispose(self):
        for name, widget in list(self._widgets.items()):
            try:
                self._call(widget, "stop")
                self._call(widget, "setVisible", False)
                delete_later = getattr(widget, "deleteLater", None)
                if callable(delete_later):
                    delete_later()
            except Exception as exc:
                print("[Echolink] 释放 WebWidget 失败 slot=%s: %s" % (name, exc))
        self._widgets.clear()
        self._urls.clear()
        self._load_signal_bound.clear()
        self._retry_counts.clear()
