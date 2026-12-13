from __future__ import annotations

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                             QDoubleSpinBox, QFormLayout, QSpinBox, QVBoxLayout,
                             QWidget)

from core import export_preset
from .widgets import PlotCanvas


def _sample_values() -> np.ndarray:
    rows = np.linspace(-2.2, 2.2, 96)
    cols = np.linspace(-2.2, 2.2, 96)
    grid_r, grid_c = np.meshgrid(rows, cols, indexing='ij')
    blob = np.exp(-((grid_r - 0.4) ** 2 + (grid_c + 0.3) ** 2) / 0.6)
    second = 0.6 * np.exp(-((grid_r + 0.8) ** 2 + (grid_c - 0.9) ** 2) / 0.9)
    return blob + second


class ExportPresetDialog(QDialog):
    def __init__(self, preset: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Export image settings')
        self.resize(760, 620)
        self._preset = dict(preset)

        root = QVBoxLayout(self)

        form_host = QWidget()
        form = QFormLayout(form_host)
        form.setSpacing(8)

        self.background_combo = QComboBox()
        for key, label in export_preset.BACKGROUNDS:
            self.background_combo.addItem(label, key)
        form.addRow('Background', self.background_combo)

        self.transparent_check = QCheckBox('Transparent background')
        form.addRow('', self.transparent_check)

        self.font_combo = QComboBox()
        self.font_combo.addItem('Default (app font)', '')
        for family in export_preset.available_fonts():
            self.font_combo.addItem(family, family)
        form.addRow('Font', self.font_combo)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(4, 48)
        self.size_spin.setSuffix(' pt')
        form.addRow('Font size', self.size_spin)

        self.bold_check = QCheckBox('Bold text')
        form.addRow('', self.bold_check)

        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 1200)
        self.dpi_spin.setSingleStep(50)
        self.dpi_spin.setSuffix(' dpi')
        form.addRow('Resolution', self.dpi_spin)

        self.grid_check = QCheckBox('Grid lines')
        form.addRow('', self.grid_check)

        root.addWidget(form_host)

        self.preview = PlotCanvas(self, height=300)
        root.addWidget(self.preview, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        load_button = buttons.addButton('Import...', QDialogButtonBox.ButtonRole.ActionRole)
        load_button.setToolTip('Load a preset saved on disk')
        load_button.clicked.connect(self._import_preset)
        save_button = buttons.addButton('Export...', QDialogButtonBox.ButtonRole.ActionRole)
        save_button.setToolTip('Save this preset so it can be reused elsewhere')
        save_button.clicked.connect(self._export_preset)
        reset = buttons.addButton('Reset', QDialogButtonBox.ButtonRole.ResetRole)
        reset.clicked.connect(self._reset)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._load(preset)
        for widget in (self.background_combo, self.font_combo):
            widget.currentIndexChanged.connect(self._refresh_preview)
        self.transparent_check.toggled.connect(self._refresh_preview)
        self.bold_check.toggled.connect(self._refresh_preview)
        self.grid_check.toggled.connect(self._refresh_preview)
        self.size_spin.valueChanged.connect(self._refresh_preview)
        self.dpi_spin.valueChanged.connect(self._refresh_preview)
        self._refresh_preview()

    def _load(self, preset: dict) -> None:
        index = self.background_combo.findData(preset.get('background', 'dark'))
        self.background_combo.setCurrentIndex(max(0, index))
        self.transparent_check.setChecked(bool(preset.get('transparent')))
        family = preset.get('font_family', '')
        font_index = self.font_combo.findData(family)
        self.font_combo.setCurrentIndex(max(0, font_index))
        self.size_spin.setValue(int(preset.get('font_size', 10)))
        self.bold_check.setChecked(bool(preset.get('bold')))
        self.dpi_spin.setValue(int(preset.get('dpi', 300)))
        self.grid_check.setChecked(bool(preset.get('grid', True)))

    def _reset(self) -> None:
        self._load(export_preset.DEFAULTS)
        self._refresh_preview()

    def _import_preset(self) -> None:
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        path, _ = QFileDialog.getOpenFileName(
            self, 'Import image preset', '', 'Preset files (*.json);;All files (*)')
        if not path:
            return
        try:
            preset = export_preset.from_file(path)
        except Exception as error:
            QMessageBox.critical(self, 'Import failed',
                                 f'{path}\n\n{error}')
            return
        self._load(preset)
        self._refresh_preview()

    def _export_preset(self) -> None:
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        path, _ = QFileDialog.getSaveFileName(
            self, 'Export image preset', 'image-preset.json',
            'Preset files (*.json)')
        if not path:
            return
        if not path.lower().endswith('.json'):
            path += '.json'
        try:
            export_preset.to_file(self.preset(), path)
        except Exception as error:
            QMessageBox.critical(self, 'Export failed', str(error))
            return
        QMessageBox.information(self, 'Preset saved', path)

    def preset(self) -> dict:
        return {
            'background': self.background_combo.currentData(),
            'transparent': self.transparent_check.isChecked(),
            'font_family': self.font_combo.currentData() or '',
            'font_size': self.size_spin.value(),
            'bold': self.bold_check.isChecked(),
            'dpi': self.dpi_spin.value(),
            'grid': self.grid_check.isChecked(),
        }

    def _refresh_preview(self) -> None:
        preset = self.preset()
        fig = self.preview.figure
        fig.clear()
        background = export_preset.resolve_background(preset)
        foreground = export_preset.resolve_foreground(preset)
        fig.set_facecolor(background if background != 'none' else 'none')
        axes = fig.add_subplot(111)
        axes.set_facecolor('none' if preset.get('transparent') else background)
        data = _sample_values()
        image = axes.imshow(data, cmap='viridis', interpolation='nearest')
        bar = fig.colorbar(image, ax=axes, fraction=0.046, pad=0.03)
        bar.outline.set_edgecolor(foreground)
        family = preset.get('font_family') or None
        weight = 'bold' if preset.get('bold') else 'normal'
        size = preset.get('font_size', 10)
        for label in (axes.xaxis.label, axes.yaxis.label, axes.title,
                      bar.ax.yaxis.label):
            label.set_fontsize(size)
            label.set_fontweight(weight)
            label.set_color(foreground)
            if family:
                label.set_fontfamily(family)
        axes.set_title('Peak Wavelength (sample)', color=foreground)
        axes.set_xlabel('x (µm)')
        axes.set_ylabel('y (µm)')
        bar.set_label('nm')
        for tick in list(axes.get_xticklabels()) + list(axes.get_yticklabels()) + \
                list(bar.ax.get_yticklabels()):
            tick.set_fontsize(max(4, size - 1))
            tick.set_fontweight(weight)
            tick.set_color(foreground)
            if family:
                tick.set_fontfamily(family)
        axes.tick_params(colors=foreground)
        for spine in axes.spines.values():
            spine.set_color(foreground)
        if preset.get('grid'):
            axes.grid(True, color=foreground, alpha=0.25, linewidth=0.5)
        else:
            axes.grid(False)
        axes.set_axisbelow(True)
        self.preview.redraw(keep_background=True)
