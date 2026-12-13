from __future__ import annotations
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from core.mappings import FWHM_METHODS, MAPPING_MODES
from .widgets import ImageView


class MapPanel(QWidget):
    mappingRequested = pyqtSignal(str)
    fwhmChanged = pyqtSignal(str)
    activated = pyqtSignal()
    pixelClicked = pyqtSignal(int, int)
    roiCornerPicked = pyqtSignal(int, int)
    measurePicked = pyqtSignal(int, int)

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.export_payload: dict | None = None
        self.colormap_key = 'parula'
        self._buttons: dict[str, QPushButton] = {}
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty('selected', False)
        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)
        self.title_label = QLabel(title)
        self.title_label.setObjectName('sectionTitle')
        root.addWidget(self.title_label)
        self.view = ImageView()
        self.view.pixelClicked.connect(self.pixelClicked)
        self.view.roiCornerPicked.connect(self.roiCornerPicked)
        self.view.measurePicked.connect(self.measurePicked)
        self.view.activated.connect(self.activated)
        root.addWidget(self.view, 1)
        button_grid = QGridLayout()
        button_grid.setSpacing(4)
        for index, (key, label) in enumerate(MAPPING_MODES):
            button = QPushButton(label)
            button.setMinimumHeight(26)
            button.clicked.connect(lambda _=False, k=key: self.mappingRequested.emit(k))
            button_grid.addWidget(button, index // 4, index % 4)
            self._buttons[key] = button
        self.fwhm_combo = QComboBox()
        for key, label in FWHM_METHODS:
            self.fwhm_combo.addItem(label, key)
        self.fwhm_combo.activated.connect(
            lambda _: self.fwhmChanged.emit(self.fwhm_combo.currentData()))
        button_grid.addWidget(self.fwhm_combo, 1, 3)
        root.addLayout(button_grid)

    def set_selected(self, on: bool) -> None:
        self.setProperty('selected', on)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_active_mapping(self, key: str) -> None:
        for name, button in self._buttons.items():
            button.setProperty('active', name == key)
            button.style().unpolish(button)
            button.style().polish(button)

    def set_colormap(self, key: str) -> None:
        self.colormap_key = key

    def set_fwhm_method(self, key: str) -> None:
        index = self.fwhm_combo.findData(key)
        if index >= 0:
            self.fwhm_combo.setCurrentIndex(index)

    def set_caption(self, text: str) -> None:
        self.title_label.setText(text)

    def mapping_key(self) -> str:
        for key, button in self._buttons.items():
            if button.property('active'):
                return key
        return ''
