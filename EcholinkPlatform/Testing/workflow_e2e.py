"""Drive only the synthetic workflow cases in a real Slicer session."""
import json
import os
import runpy
import sys
import time
import traceback
from pathlib import Path

import qt
import slicer

root = Path(os.environ['ECHOLINK_TEST_ROOT'])
expected = int(os.environ['ECHOLINK_TEST_IMAGE_COUNT'])
case_prefix = os.environ['ECHOLINK_TEST_CASE_PREFIX']
processed = []
finished = False
started = time.monotonic()
timer = qt.QTimer()


def finish(ok, error=''):
    global finished
    if finished:
        return
    finished = True
    timer.stop()
    (root / 'native-result.json').write_text(json.dumps({'passed': ok, 'processed': processed, 'error': error}), encoding='utf-8')
    process = getattr(globals().get('echo'), 'webview_process', None)
    if process and process.poll() is None:
        process.terminate()
    qt.QTimer.singleShot(100, lambda: slicer.app.exit(0 if ok else 1))


def tick():
    if finished:
        return
    try:
        if time.monotonic() - started > 170:
            return finish(False, 'Timed out waiting for the synthetic workflow')
        if echo.webview_hwnd:
            (root / 'webview-embedded.json').write_text(json.dumps({'attached': True}), encoding='utf-8')
        queue = echo._annotation_smart_queue
        if not queue or not getattr(med, '_echolink_smart_session', False) or not callable(getattr(med, '_echolink_on_smart_segmentation_shown', None)):
            return
        vol = queue[echo._annotation_smart_idx]['node']
        file = Path(vol.GetAttribute('OriginalImagePath'))
        case = file.parents[1].name
        image = case + '/' + file.name
        if not case.startswith(case_prefix):
            return finish(False, 'Refusing to annotate an image outside the synthetic test')
        if image in processed:
            return
        processed.append(image)
        med._createAndAttachROI()
        roi = slicer.util.getNode('R')
        a, b, c = roi.GetSize()
        roi.SetSize(a * .73, b * .73, c)
        med.logic.applySegmentation()
    except Exception:
        finish(False, traceback.format_exc())


try:
    qt.QApplication.instance().setQuitOnLastWindowClosed(False)
    slicer.util.mainWindow().hide()
    runpy.run_path(str(Path(__file__).resolve().parents[1] / 'load-echolink-slicer.py'))
    echo = slicer.modules.echolinkplatform.widgetRepresentation().self()
    med = slicer.modules.medsamlite.widgetRepresentation().self()
    med.ui.cmbEngine.setCurrentIndex(1)
    sys.modules[type(med).__module__]._medlite_user_alert = lambda is_error, message, *a, **k: finish(False, str(message)) if is_error else None
    echo._annotation_smart_fail = lambda msg: finish(False, str(msg))
    echo._annotation_smart_show_completion_dialog = lambda: finish(len(processed) == expected)
    def enter_main():
        try:
            echo._enter_main_interface()
        except Exception:
            pass
        if not finished and getattr(echo, 'mode', '') != 'main':
            qt.QTimer.singleShot(500, enter_main)
    qt.QTimer.singleShot(3000, enter_main)
    timer.timeout.connect(tick)
    timer.start(180)
    (root / 'native-ready.json').write_text(json.dumps({'slicer': slicer.app.applicationVersion, 'engine': med.ui.cmbEngine.currentText}), encoding='utf-8')
except Exception:
    finish(False, traceback.format_exc())
