from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import threading
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                             QHBoxLayout, QLabel, QProgressBar, QTextBrowser,
                             QVBoxLayout)

from core import updater


def _clean_notes(text: str) -> str:
    """Drop the HTML GitHub renders but a QTextBrowser does not."""
    text = re.sub(r'<p[^>]*>', '', text)
    text = re.sub(r'</p>', chr(10) * 2, text)
    text = re.sub(r'<br\s*/?>', chr(10), text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)', '', text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    text = re.sub(r'\n{3,}', chr(10) * 2, text)
    return text.strip()


class UpdateDialog(QDialog):
    def __init__(self, info: dict, current: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Update available')
        self.resize(620, 480)
        self._info = info
        self.updated = False

        root = QVBoxLayout(self)

        title = QLabel(f"Version {info['tag']} is available")
        title.setObjectName('sectionTitle')
        root.addWidget(title)

        subtitle = QLabel(f'You are running {current}')
        subtitle.setObjectName('statusHint')
        root.addWidget(subtitle)

        notes = QTextBrowser()
        notes.setOpenExternalLinks(True)
        notes.setMarkdown(_clean_notes(info.get('notes') or 'No release notes provided.'))
        root.addWidget(notes, 1)

        skip_row = QHBoxLayout()
        self.skip_check = QCheckBox('Do not remind me for')
        self.skip_combo = QComboBox()
        for key, days, label in updater.SNOOZE_OPTIONS:
            self.skip_combo.addItem(label, days)
        self.skip_combo.setCurrentIndex(1)
        self.skip_combo.setEnabled(False)
        self.skip_check.toggled.connect(self.skip_combo.setEnabled)
        skip_row.addWidget(self.skip_check)
        skip_row.addWidget(self.skip_combo)
        skip_row.addStretch(1)
        root.addLayout(skip_row)

        self.status = QLabel('')
        self.status.setObjectName('statusHint')
        root.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.buttons = QDialogButtonBox()
        self.update_button = self.buttons.addButton(
            'Download and install', QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.addButton('Later', QDialogButtonBox.ButtonRole.RejectRole)
        self.update_button.clicked.connect(self._start_update)
        self.buttons.rejected.connect(self._on_later)
        root.addWidget(self.buttons)

    def _on_later(self) -> None:
        if self.skip_check.isChecked():
            updater.snooze(int(self.skip_combo.currentData()))
        self.reject()

    def _start_update(self) -> None:
        url = self._info.get('asset')
        if not url:
            self.status.setText('This release has no installer attached.')
            return
        if not updater.is_frozen():
            self.status.setText('Running from source; use git pull instead.')
            return

        self.update_button.setEnabled(False)
        self.progress.setVisible(True)
        self.status.setText('Downloading...')

        target = Path(tempfile.gettempdir()) / (url.rsplit('/', 1)[-1]
                                                 or 'odemis_setup.exe')

        candidates = [url]
        for extra in (self._info.get('asset_fallbacks') or []):
            if extra not in candidates:
                candidates.append(extra)

        def worker():
            last = None
            for candidate in candidates:
                try:
                    if target.exists():
                        target.unlink()
                    updater.download(candidate, target, self._record_progress)
                    self._result = target
                    return
                except Exception as error:
                    last = error
            self._result = last if last is not None else RuntimeError('no asset url')

        self._result = None
        self._progress_state = (0, 0)
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

        def poll():
            if not self.isVisible():
                return
            done, total = self._progress_state
            if total > 0:
                self.progress.setMaximum(total)
                self.progress.setValue(done)
                self.status.setText(
                    f'{done / 1048576:.1f} / {total / 1048576:.1f} MB')
            if thread.is_alive():
                QTimer.singleShot(200, poll)
                return
            if isinstance(self._result, Exception):
                self.status.setText(f'Download failed: {self._result}')
                self.update_button.setEnabled(True)
                self.progress.setVisible(False)
                return
            self._install(self._result)

        QTimer.singleShot(200, poll)

    def _record_progress(self, done: int, total: int) -> None:
        self._progress_state = (done, total)

    def _install(self, archive: Path) -> None:
        self.status.setText('Installing, the application will restart...')
        QTimer.singleShot(400, lambda: self._do_install(archive))

    def _do_install(self, archive: Path) -> None:
        try:
            updater.apply_update(archive)
            self.updated = True
        except Exception as error:
            self.status.setText(f'Could not start the updater: {error}')
            self.update_button.setEnabled(True)
            return
        self.accept()
