from __future__ import annotations
import contextlib
import sys
import threading
import traceback
from pathlib import Path
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox
from ui import APP_STYLESHEET, apply_dark_plot_style
from ui.main_window import MainWindow

APP_VERSION = '1.0'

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
        if thread.is_alive():
            QTimer.singleShot(400, poll)
            return
        if not found:
            return
        tag, url = found[0]
        answer = QMessageBox.question(
            window, 'Update available',
            f'A newer release {tag} is available.\n\n'
            f'Current version {APP_VERSION}.\n\n'
            'Open the download page?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer == QMessageBox.StandardButton.Yes:
            from PyQt6.QtGui import QDesktopServices
            from PyQt6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl(url))

    QTimer.singleShot(400, poll)

def main() -> int:
    _install_exception_hook()
    app = QApplication(sys.argv)
    app.setOrganizationName('XMU')
    app.setApplicationName('ODEMIS TIFF Analyser')
    app.setApplicationVersion(APP_VERSION)
    icon = _icon_path()
    if icon:
        app.setWindowIcon(QIcon(icon))
    app.setStyle('Fusion')
    app.setStyleSheet(APP_STYLESHEET)
    apply_dark_plot_style()
    window = MainWindow()
    if icon:
        window.setWindowIcon(QIcon(icon))
    window.show()
    QTimer.singleShot(2500, lambda: _check_updates(window))
    return app.exec()

if __name__ == '__main__':
    raise SystemExit(main())
