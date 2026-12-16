from __future__ import annotations
import contextlib
import os
import sys
import threading
import traceback
from pathlib import Path
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox
from ui import theme
from ui.main_window import MainWindow

APP_VERSION = '5.21'

CHECKS: list = []

def _register(name, fn):
    CHECKS.append((name, fn))

def _check_numpy(sample=None):
    import numpy as np
    a = np.arange(9, dtype=np.uint16).reshape(3, 3)
    assert a.sum() == 36
    return 'numpy ' + np.__version__

def _check_scipy(sample=None):
    import numpy as np
    from scipy.signal import savgol_filter
    from scipy.optimize import curve_fit
    savgol_filter(np.arange(20, dtype=float), 5, 2)
    curve_fit(lambda x, a, b: a * x + b, np.arange(10.0), np.arange(10.0) * 2 + 1)
    return 'scipy ok'

def _check_tifffile(sample=None):
    import tifffile
    return 'tifffile ' + tifffile.__version__

def _check_imagecodecs(sample=None):
    import imagecodecs
    return 'imagecodecs ' + imagecodecs.__version__

def _check_lzw(sample=None):
    import os
    import tempfile
    import numpy as np
    import tifffile
    data = (np.arange(64, dtype=np.uint16).reshape(8, 8) * 7)
    path = os.path.join(tempfile.gettempdir(), '_cl_lzw.tif')
    tifffile.imwrite(path, data, compression='lzw')
    back = tifffile.imread(path)
    os.remove(path)
    assert np.array_equal(data, back), 'round-trip mismatch'
    return 'LZW write and read ok'

def _check_matplotlib(sample=None):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    figure = Figure()
    figure.add_subplot(111).plot([1, 2, 3], [1, 4, 9])
    figure.canvas.draw()
    return 'matplotlib ' + matplotlib.__version__

def _check_pillow(sample=None):
    from PIL import Image
    Image.new('RGB', (4, 4), (1, 2, 3))
    return 'Pillow ok'

def _check_read(sample=None):
    if not sample:
        return 'skipped, no file given'
    import tifffile
    with tifffile.TiffFile(sample) as handle:
        return f'{len(handle.pages)} pages, {len(handle.series)} series'

def _register_all() -> None:
    CHECKS.clear()
    _register('numpy', _check_numpy)
    _register('scipy', _check_scipy)
    _register('tifffile', _check_tifffile)
    _register('imagecodecs', _check_imagecodecs)
    _register('LZW write and read', _check_lzw)
    _register('matplotlib', _check_matplotlib)
    _register('Pillow', _check_pillow)
    _register('read sample file', _check_read)

def _run_checks(sample):
    results = []
    for name, fn in CHECKS:
        try:
            results.append((name, True, fn(sample) or ''))
        except Exception as error:
            results.append((name, False, f'{type(error).__name__}: {error}'))
    return results

def _format(results) -> str:
    lines = []
    for name, ok, detail in results:
        lines.append(('OK   ' if ok else 'FAIL ') + name + ('   ' + detail if detail else ''))
    passed = sum(1 for _, ok, _ in results if ok)
    lines.append('')
    lines.append(f'passed {passed}/{len(results)}')
    return chr(10).join(lines)

def _icon_path() -> str | None:
    base = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(__file__).resolve().parent
    for name in ('assets/app.ico', 'assets/icon-256.png'):
        candidate = base / name
        if candidate.exists():
            return str(candidate)
    return None

def _install_exception_hook() -> None:
    def hook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        detail = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
        print(detail, file=sys.stderr)
        with contextlib.suppress(Exception):
            QMessageBox.critical(None, 'Unexpected error', detail[-1500:])
    sys.excepthook = hook

def _run_selftest() -> int:
    sample = None
    args = sys.argv[1:]
    if '--selftest' in args:
        index = args.index('--selftest')
        if index + 1 < len(args):
            candidate = args[index + 1]
            if Path(candidate).exists():
                sample = candidate
    headless = os.environ.get('QT_QPA_PLATFORM') == 'offscreen'
    QApplication.instance() or QApplication(sys.argv)
    _register_all()
    results = _run_checks(sample)
    report = _format(results)
    out = Path.cwd() / 'selftest-report.txt'
    try:
        out.write_text(report, encoding='utf-8')
    except Exception:
        out = None
    print(report)
    text = report + ((chr(10) * 2 + 'Saved to ' + str(out)) if out else '')
    if not headless:
        QMessageBox.information(None, 'Self test', text)
    return 0 if all(ok for _, ok, _ in results) else 1

_last_scheme = {'value': None}


def _on_scheme_change(window) -> None:
    if not window.isVisible():
        return
    if theme.saved_theme() != theme.THEME_FOLLOW:
        return
    scheme = theme.system_scheme()
    if scheme == _last_scheme['value']:
        return
    _last_scheme['value'] = scheme
    theme.apply_plot_style(theme.THEME_FOLLOW)
    app = QApplication.instance()
    if app is not None:
        app.setStyleSheet(theme.build_stylesheet(theme.THEME_FOLLOW))
    window._repaint_theme()


def _watch_scheme(window) -> None:
    """Qt signals can stay silent under some styles, so poll as well."""
    timer = QTimer(window)
    timer.setInterval(3000)
    timer.timeout.connect(lambda: _on_scheme_change(window))
    timer.start()
    window._scheme_timer = timer


def _check_updates(window) -> None:
    found: list = []
    def worker():
        with contextlib.suppress(Exception):
            from core.updater import check
            result = check(APP_VERSION)
            if result:
                found.append(result)
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    def poll():
        if not window.isVisible():
            return
        if thread.is_alive():
            QTimer.singleShot(400, poll)
            return
        if not found:
            return
        from ui.update_dialog import UpdateDialog
        dialog = UpdateDialog(found[0], APP_VERSION, window)
        dialog.exec()
        if dialog.updated:
            window.prepare_for_update()
            window.close()
            QApplication.instance().quit()
    QTimer.singleShot(400, poll)

def _run_mcp() -> int:
    if os.name == 'nt':
        try:
            sys.stdin = open(0, 'r', encoding='utf-8', errors='replace', closefd=False)
        except Exception:
            pass
        try:
            sys.stdout = open(1, 'w', encoding='utf-8', newline='\n', closefd=False)
        except Exception:
            pass
    if sys.stdin is None or sys.stdout is None:
        return 1
    from mcp_server import main as mcp_main
    return mcp_main([arg for arg in sys.argv[1:] if arg != '--mcp'])

def main() -> int:
    if '--mcp' in sys.argv:
        return _run_mcp()
    if '--selftest' in sys.argv:
        return _run_selftest()
    _install_exception_hook()
    app = QApplication(sys.argv)
    app.setOrganizationName('XMU')
    app.setApplicationName('CL TIFF Analyser')
    app.setApplicationVersion(APP_VERSION)
    icon = _icon_path()
    if icon:
        app.setWindowIcon(QIcon(icon))
    app.setStyle('Fusion')
    chosen = theme.saved_theme()
    theme.apply_plot_style(chosen)
    app.setStyleSheet(theme.build_stylesheet(chosen))
    window = MainWindow()
    if icon:
        window.setWindowIcon(QIcon(icon))
    window.show()
    _last_scheme['value'] = theme.system_scheme()
    app.styleHints().colorSchemeChanged.connect(
        lambda _scheme: _on_scheme_change(window))
    _watch_scheme(window)
    QTimer.singleShot(2500, lambda: _check_updates(window))
    return app.exec()

if __name__ == '__main__':
    raise SystemExit(main())