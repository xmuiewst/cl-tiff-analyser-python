from __future__ import annotations
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
from .widgets import ImageView


class MapPanel(QWidget):
    mappingRequested = pyqtSignal(str)
    fwhmChanged = pyqtSignal(str)
    activated = pyqtSignal()
    pixelClicked = pyqtSignal(int, int)
    roiCornerPicked = pyqtSignal(int, int)
    roiConfirmed = pyqtSignal(int, int, int, int)
    roiCancelled = pyqtSignal()
    lineScanCompleted = pyqtSignal(int, int, int, int)
    measurePicked = pyqtSignal(int, int)
    measureCompleted = pyqtSignal(int, int, int, int)

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.export_payload: dict | None = None
        self.colormap_key = 'parula'
        self.mapping_key_value = 'intensity'
        self.fwhm_key_value = 'fwhm'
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
        self.view.roiConfirmed.connect(self.roiConfirmed)
        self.view.roiCancelled.connect(self.roiCancelled)
        self.view.lineScanCompleted.connect(self.lineScanCompleted)
        self.view.measurePicked.connect(self.measurePicked)
        self.view.measureCompleted.connect(self.measureCompleted)
        self.view.activated.connect(self.activated)
        root.addWidget(self.view, 1)

    def set_selected(self, on: bool) -> None:
        self.setProperty('selected', on)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_active_mapping(self, key: str) -> None:
        self.mapping_key_value = key

    def set_colormap(self, key: str) -> None:
        self.colormap_key = key

    def set_fwhm_method(self, key: str) -> None:
        self.fwhm_key_value = key

    def set_caption(self, text: str) -> None:
        self.title_label.setText(text)

    def mapping_key(self) -> str:
        return getattr(self, 'mapping_key_value', '')
