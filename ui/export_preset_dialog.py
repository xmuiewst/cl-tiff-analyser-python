from __future__ import annotations

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog,
                             QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                             QFrame, QHBoxLayout, QLabel, QPushButton,
                             QScrollArea, QSpinBox, QTabWidget, QVBoxLayout,
                             QWidget)

from core import export_preset
from .peak_labels import (PALETTE, PLATE, PLATE_ALPHA, label_height_units,
                          peak_label_anchors)
from .widgets import PlotCanvas


SAMPLE_WIDTH_NM = 1500.0


def _sample_values() -> np.ndarray:
    rows = np.linspace(-2.2, 2.2, 96)
    cols = np.linspace(-2.2, 2.2, 96)
    grid_r, grid_c = np.meshgrid(rows, cols, indexing='ij')
    blob = np.exp(-((grid_r - 0.4) ** 2 + (grid_c + 0.3) ** 2) / 0.6)
    second = 0.6 * np.exp(-((grid_r + 0.8) ** 2 + (grid_c - 0.9) ** 2) / 0.9)
    return blob + second


class _Peak:
    def __init__(self, centre: float, fwhm: float, amplitude: float):
        self.centre = centre
        self.fwhm = fwhm
        self.amplitude = amplitude


def _sample_spectrum():
    """Four peaks, one of them low and broad."""
    x = np.linspace(320.0, 700.0, 420)
    peaks = [_Peak(350.0, 22.0, 90.0), _Peak(392.0, 16.0, 55.0),
             _Peak(444.0, 26.0, 500.0), _Peak(512.0, 90.0, 30.0)]
    base = 240.0
    y = np.full_like(x, base)
    for peak in peaks:
        sigma = peak.fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
        y = y + peak.amplitude * np.exp(-((x - peak.centre) ** 2) / (2.0 * sigma ** 2))
    low = base + (y - base) * 0.55
    high = base + (y - base) * 1.22
    fitted = base + (y - base) * 0.985
    return x, y, low, high, peaks, fitted


class SpectrumPresetPage(QWidget):
    """Form and live preview for the spectrum-export preset."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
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
        self.font_combo.setEditable(True)
        self.font_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.font_combo.addItem('Default (app font)', '')
        for family in export_preset.available_fonts():
            self.font_combo.addItem(family, family)
        self.font_combo.lineEdit().setPlaceholderText('type to search...')
        completer = self.font_combo.completer()
        if completer is not None:
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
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

        self.band_check = QCheckBox('Min-max band (ROI average)')
        self.band_check.setToolTip(
            'Keep the shaded minimum-maximum range behind the ROI mean curve.')
        form.addRow('', self.band_check)

        self.plate_check = QCheckBox('Plate behind peak labels')
        self.plate_check.setToolTip(
            'A translucent plate keeps the FWHM label readable, but it can hide the curve; '
            'turn it off for bare text.')
        form.addRow('', self.plate_check)

        self.legend_frame_check = QCheckBox('Legend frame and background')
        self.legend_frame_check.setToolTip(
            'Off draws the legend as bare text over the plot - no border, no box.')
        form.addRow('', self.legend_frame_check)

        self.legend_position_combo = QComboBox()
        for key, label in export_preset.LEGEND_POSITIONS:
            self.legend_position_combo.addItem(label, key)
        form.addRow('Legend position', self.legend_position_combo)

        nudge_host = QWidget()
        nudge_row = QHBoxLayout(nudge_host)
        nudge_row.setContentsMargins(0, 0, 0, 0)
        nudge_row.setSpacing(4)
        self._legend_offset = [0.0, 0.0]
        self.legend_nudge_label = QLabel('0, 0')
        self.legend_nudge_label.setObjectName('statusHint')
        self.legend_nudge_label.setMinimumWidth(64)
        for text, delta, tip in (('←', (-0.02, 0.0), 'move left'),
                                 ('→', (0.02, 0.0), 'move right'),
                                 ('↑', (0.0, 0.02), 'move up'),
                                 ('↓', (0.0, -0.02), 'move down')):
            button = QPushButton(text)
            button.setFixedWidth(30)
            button.setToolTip(tip)
            button.clicked.connect(lambda _=False, d=delta: self._nudge_legend(*d))
            nudge_row.addWidget(button)
        nudge_row.addWidget(self.legend_nudge_label)
        reset_nudge = QPushButton('Center')
        reset_nudge.clicked.connect(self._nudge_legend_reset)
        nudge_row.addWidget(reset_nudge)
        nudge_row.addStretch(1)
        form.addRow('Nudge legend', nudge_host)

        scroller = QScrollArea()
        scroller.setWidget(form_host)
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QFrame.Shape.NoFrame)
        scroller.setMinimumWidth(430)
        root.addWidget(scroller, 0)

        self.preview = PlotCanvas(self, height=300)
        root.addWidget(self.preview, 1)

        for widget in (self.background_combo, self.font_combo):
            widget.currentIndexChanged.connect(self.refresh)
        for widget in (self.transparent_check, self.bold_check, self.grid_check,
                       self.band_check, self.plate_check, self.legend_frame_check):
            widget.toggled.connect(self.refresh)
        self.legend_position_combo.currentIndexChanged.connect(self.refresh)
        self.size_spin.valueChanged.connect(self.refresh)
        self.dpi_spin.valueChanged.connect(self.refresh)

    def values(self) -> dict:
        return {
            'font_family': self.font_combo.currentData() or '',
            'font_size': self.size_spin.value(),
            'bold': self.bold_check.isChecked(),
            'dpi': self.dpi_spin.value(),
            'background': self.background_combo.currentData(),
            'transparent': self.transparent_check.isChecked(),
            'grid': self.grid_check.isChecked(),
            'band': self.band_check.isChecked(),
            'label_plate': self.plate_check.isChecked(),
            'legend_frame': self.legend_frame_check.isChecked(),
            'legend_position': self.legend_position_combo.currentData(),
            'legend_offset': [float(self._legend_offset[0]),
                              float(self._legend_offset[1])],
        }

    def _nudge_legend(self, dx: float, dy: float) -> None:
        self._legend_offset = [max(-0.45, min(0.45, self._legend_offset[0] + dx)),
                               max(-0.45, min(0.45, self._legend_offset[1] + dy))]
        self._sync_legend_nudge()
        self.refresh()

    def _nudge_legend_reset(self) -> None:
        self._legend_offset = [0.0, 0.0]
        self._sync_legend_nudge()
        self.refresh()

    def _sync_legend_nudge(self) -> None:
        self.legend_nudge_label.setText(
            f'{self._legend_offset[0] * 100:+.0f}%, {self._legend_offset[1] * 100:+.0f}%')

    def load(self, style: dict | None) -> None:
        style = dict(export_preset.SPECTRUM_DEFAULTS, **(style or {}))
        index = self.background_combo.findData(style.get('background', 'dark'))
        self.background_combo.setCurrentIndex(max(0, index))
        self.transparent_check.setChecked(bool(style.get('transparent')))
        font_index = self.font_combo.findData(style.get('font_family', ''))
        self.font_combo.setCurrentIndex(max(0, font_index))
        self.size_spin.setValue(int(style.get('font_size', 10)))
        self.bold_check.setChecked(bool(style.get('bold')))
        self.dpi_spin.setValue(int(style.get('dpi', 300)))
        self.grid_check.setChecked(bool(style.get('grid', True)))
        self.band_check.setChecked(bool(style.get('band', True)))
        self.plate_check.setChecked(bool(style.get('label_plate', True)))
        self.legend_frame_check.setChecked(bool(style.get('legend_frame', True)))
        index = self.legend_position_combo.findData(style.get('legend_position', 'ur'))
        self.legend_position_combo.setCurrentIndex(max(0, index))
        offset = style.get('legend_offset') or [0.0, 0.0]
        try:
            self._legend_offset = [float(offset[0]), float(offset[1])]
        except (TypeError, ValueError, IndexError):
            self._legend_offset = [0.0, 0.0]
        self._sync_legend_nudge()

    def refresh(self) -> None:
        style = self.values()
        x, y, low, high, peaks, fitted = _sample_spectrum()
        fig = self.preview.figure
        fig.clear()
        axes = fig.add_subplot(111)
        if style.get('band'):
            axes.fill_between(x, low, high, color='#8c98a6', alpha=0.25, label='min-max band')
        axes.plot(x, y, color='#4c8dff', linewidth=1.8, label='ROI mean')
        axes.plot(x, fitted, '--', color='#dce5ee', linewidth=1.3,
                  label='fit (4 peaks, R2 0.9612)')
        base = float(y.min())
        ceiling = high if style.get('band') else None
        top = float(high.max()) if ceiling is not None else float(y.max())
        height = max(top - base, 1.0)
        span = float(x.max() - x.min())
        axes.set_xlim(float(x.min()), float(x.max()))
        axes.set_ylim(base, base + height * 1.14)
        label_size = max(4, int(style.get('font_size', 10)) - 3)
        step = label_height_units(axes, label_size)
        anchors = peak_label_anchors(x, y, peaks, 0.0, span, base, height,
                                     ceiling=ceiling, step=step)
        if anchors:
            needed = max(item[1] for item in anchors) + step * 1.6
            low, top_now = axes.get_ylim()
            if needed > top_now:
                axes.set_ylim(low, needed)
        for index, (peak, (_px, y_position)) in enumerate(zip(peaks, anchors)):
            colour = PALETTE[index % len(PALETTE)]
            sigma = peak.fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
            component = base + peak.amplitude * np.exp(
                -((x - peak.centre) ** 2) / (2.0 * sigma ** 2))
            axes.plot(x, component, ':', color=colour, linewidth=1.0,
                      label=f'P{index + 1} {peak.centre:.0f} nm')
            axes.annotate(f'{peak.centre:.1f} nm\nFWHM {peak.fwhm:.1f}',
                          xy=(peak.centre, y_position), fontsize=7, color=colour,
                          ha='center', va='bottom',
                          bbox=dict(boxstyle='round,pad=0.2', facecolor=PLATE,
                                    edgecolor=colour, alpha=PLATE_ALPHA))
        axes.set_title('4 peaks, R2 = 0.9612')
        axes.set_xlabel('Wavelength (nm)')
        axes.set_ylabel('Intensity')
        loc, anchor = export_preset.legend_anchor(style)
        axes.legend(loc=loc, bbox_to_anchor=anchor, fontsize=7)
        export_preset.apply_spectrum_style(fig, {'spectrum': style})
        self.preview.redraw(keep_background=True)


class ExportPresetDialog(QDialog):
    def __init__(self, preset: dict, parent=None, sample: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle('Export image settings')
        self.resize(1180, 720)
        self._preset = dict(preset)

        root = QVBoxLayout(self)
        body = QHBoxLayout()
        body.setSpacing(12)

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
        self.font_combo.setEditable(True)
        self.font_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.font_combo.addItem('Default (app font)', '')
        for family in export_preset.available_fonts():
            self.font_combo.addItem(family, family)
        self.font_combo.lineEdit().setPlaceholderText('type to search...')
        completer = self.font_combo.completer()
        if completer is not None:
            completer.setFilterMode(Qt.MatchFlag.MatchContains)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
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

        self.legend_frame_check = QCheckBox('Legend frame and background')
        self.legend_frame_check.setToolTip(
            'Applies to legends on line-scan figures: off draws the legend as bare text - no border, no box.')
        form.addRow('', self.legend_frame_check)

        self.scale_check = QCheckBox('Scale bar')
        form.addRow('', self.scale_check)

        self.scale_backdrop_check = QCheckBox('Plate behind the bar label')
        self.scale_backdrop_check.setToolTip(
            'A translucent plate keeps the label readable over busy data; turn it off for bare text.')
        form.addRow('', self.scale_backdrop_check)

        self.ruler_backdrop_check = QCheckBox('Plate behind ruler labels')
        self.ruler_backdrop_check.setToolTip(
            'Same trade-off as the scale bar: readable over data, or bare text.')
        form.addRow('', self.ruler_backdrop_check)

        self.ruler_check = QCheckBox('Measurement rulers')
        self.ruler_check.setToolTip(
            'Draw the rulers on exported maps. A ruler outside the region is skipped.')
        form.addRow('', self.ruler_check)

        self.ruler_colour_button = QPushButton('Ruler colour')
        self.ruler_colour_button.clicked.connect(self._pick_ruler_colour)
        form.addRow('', self.ruler_colour_button)
        self._ruler_colour = ''

        self.ruler_font_spin = QSpinBox()
        self.ruler_font_spin.setRange(4, 48)
        self.ruler_font_spin.setSuffix(' pt')
        form.addRow('Ruler label size', self.ruler_font_spin)

        self.ruler_width_spin = QDoubleSpinBox()
        self.ruler_width_spin.setRange(0.5, 12.0)
        self.ruler_width_spin.setSingleStep(0.5)
        self.ruler_width_spin.setDecimals(1)
        self.ruler_width_spin.setSuffix(' pt')
        form.addRow('Ruler thickness', self.ruler_width_spin)

        self.scale_length_spin = QSpinBox()
        self.scale_length_spin.setRange(1, 100000)
        self.scale_length_spin.setSingleStep(50)
        self.scale_length_spin.setSuffix(' nm')
        form.addRow('Bar length', self.scale_length_spin)

        self.scale_position_combo = QComboBox()
        for key, label in export_preset.SCALE_POSITIONS:
            self.scale_position_combo.addItem(label, key)
        form.addRow('Bar position', self.scale_position_combo)

        nudge_host = QWidget()
        nudge_row = QHBoxLayout(nudge_host)
        nudge_row.setContentsMargins(0, 0, 0, 0)
        nudge_row.setSpacing(4)
        self._offset = [0.0, 0.0]
        self.nudge_label = QLabel('0, 0')
        self.nudge_label.setObjectName('statusHint')
        self.nudge_label.setMinimumWidth(64)
        for text, delta, tip in (('←', (-0.02, 0.0), 'move left'),
                                 ('→', (0.02, 0.0), 'move right'),
                                 ('↑', (0.0, 0.02), 'move up'),
                                 ('↓', (0.0, -0.02), 'move down')):
            button = QPushButton(text)
            button.setFixedWidth(30)
            button.setToolTip(tip)
            button.clicked.connect(lambda _=False, d=delta: self._nudge(*d))
            nudge_row.addWidget(button)
        nudge_row.addWidget(self.nudge_label)
        reset_nudge = QPushButton('Center')
        reset_nudge.clicked.connect(self._nudge_reset)
        nudge_row.addWidget(reset_nudge)
        nudge_row.addStretch(1)
        form.addRow('Nudge bar', nudge_host)

        self.scale_colour_button = QPushButton('Bar colour')
        self.scale_colour_button.clicked.connect(self._pick_scale_colour)
        form.addRow('', self.scale_colour_button)
        self._scale_colour = ''
        self._sample = sample

        self.scale_width_spin = QDoubleSpinBox()
        self.scale_width_spin.setRange(0.5, 20.0)
        self.scale_width_spin.setSingleStep(0.5)
        self.scale_width_spin.setDecimals(1)
        self.scale_width_spin.setSuffix(' pt')
        form.addRow('Bar thickness', self.scale_width_spin)

        self.scale_font_spin = QSpinBox()
        self.scale_font_spin.setRange(4, 48)
        self.scale_font_spin.setSuffix(' pt')
        form.addRow('Bar label size', self.scale_font_spin)

        scroller = QScrollArea()
        scroller.setWidget(form_host)
        scroller.setWidgetResizable(True)
        scroller.setFrameShape(QFrame.Shape.NoFrame)
        scroller.setMinimumWidth(430)
        body.addWidget(scroller, 0)

        self.preview = PlotCanvas(self, height=300)
        body.addWidget(self.preview, 1)

        map_page = QWidget()
        map_layout = QVBoxLayout(map_page)
        map_layout.setContentsMargins(0, 0, 0, 0)
        map_layout.addLayout(body)
        self.spectrum_page = SpectrumPresetPage(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(map_page, 'Map image')
        self.tabs.addTab(self.spectrum_page, 'Spectrum')
        root.addWidget(self.tabs, 1)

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
        self.legend_frame_check.toggled.connect(self._refresh_preview)
        self.size_spin.valueChanged.connect(self._refresh_preview)
        self.dpi_spin.valueChanged.connect(self._refresh_preview)
        self.scale_check.toggled.connect(self._refresh_preview)
        self.scale_backdrop_check.toggled.connect(self._refresh_preview)
        self.ruler_backdrop_check.toggled.connect(self._refresh_preview)
        self.scale_length_spin.valueChanged.connect(self._refresh_preview)
        self.scale_position_combo.currentIndexChanged.connect(self._refresh_preview)
        self.scale_width_spin.valueChanged.connect(self._refresh_preview)
        self.scale_font_spin.valueChanged.connect(self._refresh_preview)
        self.ruler_check.toggled.connect(self._refresh_preview)
        self.ruler_font_spin.valueChanged.connect(self._refresh_preview)
        self.ruler_width_spin.valueChanged.connect(self._refresh_preview)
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
        self.legend_frame_check.setChecked(bool(preset.get('legend_frame', True)))
        bar = preset.get('scale_bar') or {}
        self.scale_check.setChecked(bool(bar.get('enabled')))
        self.scale_backdrop_check.setChecked(bool(bar.get('backdrop', True)))
        try:
            self.scale_length_spin.setValue(int(float(bar.get('length_nm', 500))))
        except (TypeError, ValueError):
            self.scale_length_spin.setValue(500)
        index = self.scale_position_combo.findData(bar.get('position', 'br'))
        self.scale_position_combo.setCurrentIndex(max(0, index))
        self._scale_colour = str(bar.get('color') or '')
        self._update_scale_colour_button()
        offset = bar.get('offset') or [0.0, 0.0]
        self._offset = [float(offset[0]), float(offset[1])]
        self._sync_nudge_label()
        self.scale_width_spin.setValue(float(bar.get('line_width', 2.0)))
        self.scale_font_spin.setValue(int(bar.get('font_size', 10)))
        ruler = preset.get('ruler') or {}
        self.ruler_check.setChecked(bool(ruler.get('enabled', True)))
        self.ruler_backdrop_check.setChecked(bool(ruler.get('backdrop', True)))
        self._ruler_colour = str(ruler.get('color') or '')
        self._update_ruler_colour_button()
        self.ruler_font_spin.setValue(int(ruler.get('font_size', 9)))
        self.ruler_width_spin.setValue(float(ruler.get('line_width', 1.8)))
        self.spectrum_page.load(preset.get('spectrum'))

    def _update_scale_colour_button(self) -> None:
        if self._scale_colour:
            self.scale_colour_button.setText(f'Bar colour  {self._scale_colour}')
        else:
            self.scale_colour_button.setText('Bar colour  (follows text)')

    def _nudge(self, dx: float, dy: float) -> None:
        self._offset = [max(-0.40, min(0.40, self._offset[0] + dx)),
                        max(-0.40, min(0.40, self._offset[1] + dy))]
        self._sync_nudge_label()
        self._refresh_preview()

    def _nudge_reset(self) -> None:
        self._offset = [0.0, 0.0]
        self._sync_nudge_label()
        self._refresh_preview()

    def _sync_nudge_label(self) -> None:
        self.nudge_label.setText(
            f'{self._offset[0] * 100:+.0f}%, {self._offset[1] * 100:+.0f}%')

    def _update_ruler_colour_button(self) -> None:
        if self._ruler_colour:
            self.ruler_colour_button.setText(f'Ruler colour  {self._ruler_colour}')
        else:
            self.ruler_colour_button.setText('Ruler colour  (follows text)')

    def _pick_ruler_colour(self) -> None:
        fallback = export_preset.resolve_foreground(self.preset())
        chosen = QColorDialog.getColor(QColor(self._ruler_colour or fallback),
                                       self, 'Ruler colour')
        if chosen.isValid():
            self._ruler_colour = chosen.name()
            self._update_ruler_colour_button()
            self._refresh_preview()

    def _pick_scale_colour(self) -> None:
        fallback = export_preset.resolve_foreground(self.preset())
        initial = self._scale_colour or fallback
        chosen = QColorDialog.getColor(QColor(initial), self, 'Scale bar colour')
        if chosen.isValid():
            self._scale_colour = chosen.name()
            self._update_scale_colour_button()
            self._refresh_preview()

    def _reset(self) -> None:
        self._load(export_preset.defaults())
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
            'legend_frame': self.legend_frame_check.isChecked(),
            'scale_bar': {
                'enabled': self.scale_check.isChecked(),
                'length_nm': float(self.scale_length_spin.value()),
                'position': self.scale_position_combo.currentData(),
                'color': self._scale_colour,
                'line_width': float(self.scale_width_spin.value()),
                'font_size': self.scale_font_spin.value(),
                'backdrop': self.scale_backdrop_check.isChecked(),
                'offset': [float(self._offset[0]), float(self._offset[1])],
            },
            'ruler': {
                'enabled': self.ruler_check.isChecked(),
                'color': self._ruler_colour,
                'font_size': self.ruler_font_spin.value(),
                'line_width': float(self.ruler_width_spin.value()),
                'backdrop': self.ruler_backdrop_check.isChecked(),
            },
            'spectrum': self.spectrum_page.values(),
        }

    def _refresh_preview(self) -> None:
        self.spectrum_page.refresh()
        preset = self.preset()
        fig = self.preview.figure
        fig.clear()
        background = export_preset.resolve_background(preset)
        foreground = export_preset.resolve_foreground(preset)
        fig.set_facecolor(background if background != 'none' else 'none')
        axes = fig.add_subplot(111)
        axes.set_facecolor('none' if preset.get('transparent') else background)
        if self._sample is not None:
            real = np.asarray(self._sample.get('values'), dtype=float)
            if not np.isfinite(real).all():
                real = np.nan_to_num(real, nan=0.0, posinf=0.0, neginf=0.0)
            data = real if real.ndim == 2 else _sample_values()
            caption = self._sample.get('caption') or 'Preview'
            units = self._sample.get('units') or 'Intensity'
            unit_name = 'µm'
            limits = self._sample.get('range')
            cmap_name = self._sample.get('colormap') or 'viridis'
            cmap_name = 'viridis' if cmap_name == 'parula' else cmap_name
            pixel = float(self._sample.get('pixel_um') or 0.0)
        else:
            data = _sample_values()
            caption = 'Peak Wavelength (sample)'
            units = 'nm'
            unit_name = 'µm'
            limits = None
            cmap_name = 'viridis'
            pixel = SAMPLE_WIDTH_NM / 1000.0 / data.shape[1]
        width_um = data.shape[1] * pixel if pixel > 0 else 1.0
        extent = [0, width_um, data.shape[0] * pixel if pixel > 0 else 1.0, 0]
        image = axes.imshow(
            data, cmap=cmap_name, interpolation='nearest', extent=extent,
            vmin=(limits[0] if limits else None),
            vmax=(limits[1] if limits else None))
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
        axes.set_title(caption, color=foreground)
        axes.set_xlabel(f'x ({unit_name})')
        axes.set_ylabel(f'y ({unit_name})')
        bar.set_label(units)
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
            axes.grid(True, color=foreground, alpha=0.55, linewidth=0.6,
                      zorder=5)
            axes.set_axisbelow(False)
        else:
            axes.grid(False)
            axes.set_axisbelow(True)
        bar_preset = dict(preset)
        bar_preset['scale_bar'] = dict(preset.get('scale_bar') or {},
                                       color=export_preset.scale_bar_color(preset))
        export_preset.draw_scale_bar(axes, bar_preset, width_um)
        self.preview.redraw(keep_background=True)
