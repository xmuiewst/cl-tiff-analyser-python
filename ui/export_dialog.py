from __future__ import annotations

from PyQt6.QtWidgets import (QButtonGroup, QDialog, QDialogButtonBox, QLabel,
                             QRadioButton, QVBoxLayout)


def _size_hint(rows: int, cols: int, bands: int) -> str:
    pages = bands + 3
    raw = rows * cols * bands * 2
    return f'{rows} x {cols} x {bands}, {pages} pages, at least {raw / 1024 / 1024:.1f} MB'


class OmeExportDialog(QDialog):
    def __init__(self, full_shape, roi_shape, has_roi: bool, has_sem: bool, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Export as OME-TIFF')
        self.resize(560, 340)
        self.choice = 'full'

        root = QVBoxLayout(self)
        title = QLabel('What should the file contain?')
        title.setObjectName('sectionTitle')
        root.addWidget(title)

        self._group = QButtonGroup(self)

        full = QRadioButton('Full acquisition - preview, SEM survey, concurrent and every band')
        full.setChecked(True)
        self._group.addButton(full)
        root.addWidget(full)
        root.addWidget(self._hint(_size_hint(*full_shape)))

        roi = QRadioButton('ROI only, keeping the SEM layers - ODEMIS shows the map in place')
        roi.setEnabled(has_roi and has_sem)
        self._group.addButton(roi)
        root.addWidget(roi)
        hint = _size_hint(*roi_shape) if has_roi else 'Select an ROI on the main map first'
        if has_roi and not has_sem:
            hint = 'This file has no SEM survey image'
        root.addWidget(self._hint(hint))

        cube = QRadioButton('ROI spectrum only - smallest file, no SEM layers')
        cube.setEnabled(has_roi)
        self._group.addButton(cube)
        root.addWidget(cube)
        root.addWidget(self._hint(_size_hint(*(roi_shape if has_roi else full_shape))))

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._buttons.accepted.connect(self._accept)
        self._buttons.rejected.connect(self.reject)
        root.addStretch(1)
        root.addWidget(self._buttons)

        self._buttons_full = full
        self._buttons_roi = roi
        self._buttons_cube = cube

    def _hint(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName('statusHint')
        label.setContentsMargins(24, 0, 0, 8)
        return label

    def _accept(self) -> None:
        if self._buttons_full.isChecked():
            self.choice = 'full'
        elif self._buttons_roi.isChecked():
            self.choice = 'roi'
        else:
            self.choice = 'cube'
        self.accept()
