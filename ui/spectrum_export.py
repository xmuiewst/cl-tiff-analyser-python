from __future__ import annotations

import numpy as np
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                             QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel,
                             QPushButton, QSpinBox, QVBoxLayout)

from core import export_preset
from .annotation_drag import LabelDragger
from .peak_labels import PALETTE, PLATE_ALPHA, label_height_units, peak_label_anchors
from .widgets import PlotCanvas


EXPORT_COLORS = {
    'dark': {'accent': '#4c8dff', 'raw': '#8c98a6', 'fit': '#dce5ee', 'plate': '#0b1016'},
    'light': {'accent': '#1a6ee0', 'raw': '#8c98a6', 'fit': '#4a5a6b', 'plate': '#ffffff'},
}


class SpectrumPlot:
    """Data behind a spectrum figure: the panel, the ROI average and the export share it."""

    def __init__(self, x, y, fit=None, band=None, raw=None, title='',
                 xlabel='Wavelength (nm)', ylabel='Intensity'):
        self.x = np.asarray(x, dtype=float)
        self.y = np.asarray(y, dtype=float)
        self.fit = fit
        self.band = band
        self.raw = raw
        self.title = title
        self.xlabel = xlabel
        self.ylabel = ylabel


def _bounds(plot):
    x, y = plot.x, plot.y
    base = float(np.min(y))
    high = float(np.max(y))
    ceiling = None
    if plot.band is not None:
        ceiling = np.asarray(plot.band[1], dtype=float)
        if ceiling.size:
            high = max(high, float(np.max(ceiling)))
    return base, high, max(high - base, 1.0), float(np.max(x) - np.min(x)), ceiling


def default_labels(axes, plot, size):
    fit = plot.fit
    if fit is None or not getattr(fit, 'valid', False):
        return []
    base, _high, height, span, ceiling = _bounds(plot)
    step = label_height_units(axes, size)
    centres = sorted(fit.peaks, key=lambda p: p.centre)
    anchors = peak_label_anchors(plot.x, plot.y, centres, fit.baseline, span, base,
                                 height, ceiling=ceiling, step=step)
    return [{'text': f'{peak.centre:.1f} nm\nFWHM {peak.fwhm:.1f}',
             'x': anchor[0], 'y': anchor[1],
             'color': PALETTE[index % len(PALETTE)], 'size': int(size)}
            for index, (peak, anchor) in enumerate(zip(centres, anchors))]


def labels_from_axes(axes):
    """Read the peak labels already on screen so a dialog starts from them."""
    found = []
    for text in axes.texts:
        if getattr(text, 'xy', None) is None or not text.get_text().strip():
            continue
        position = getattr(text, 'xyann', None)
        if position is None or len(position) != 2:
            position = text.xy
        found.append({'text': text.get_text(), 'x': float(position[0]),
                      'y': float(position[1]), 'color': text.get_color(), 'size': None})
    return found


def draw_spectrum(axes, plot, labels, style):
    """Draw a spectrum the way the export shows it; returns the labels used."""
    kind = 'dark' if style.get('background') == 'dark' else 'light'
    colors = EXPORT_COLORS[kind]
    x, y = plot.x, plot.y
    fit = plot.fit
    valid = fit is not None and bool(getattr(fit, 'valid', False))
    base, high, height, span, ceiling = _bounds(plot)
    if plot.band is not None and style.get('band', True):
        axes.fill_between(x, np.asarray(plot.band[0], dtype=float),
                          np.asarray(plot.band[1], dtype=float),
                          color=colors['raw'], alpha=0.25, label='min-max band')
    mean_label = 'ROI mean' if plot.band is not None else (
        'Processed' if plot.raw is not None else 'Measured')
    if plot.raw is not None and not valid:
        axes.plot(plot.raw[0], plot.raw[1], ':', color=colors['raw'], linewidth=1.2,
                  label='Raw (before processing)')
    axes.plot(x, y, color=colors['accent'], linewidth=1.8, label=mean_label)
    axes.set_xlim(float(x.min()), float(x.max()))
    axes.set_ylim(base, base + height * 1.14)
    if valid:
        axes.plot(x, fit.fitted, '--', color=colors['fit'], linewidth=1.3,
                  label=f'fit ({len(fit.peaks)} peaks, R2 {fit.rsquare:.4f})')
        centres = sorted(fit.peaks, key=lambda p: p.centre)
        if labels is None:
            labels = default_labels(axes, plot, max(4, int(style.get('font_size', 10)) - 3))
        labels = list(labels)
        if labels:
            step = label_height_units(axes, max(int(item['size']) for item in labels))
            top_needed = max(float(item['y']) for item in labels) + step * 1.6
            low, top = axes.get_ylim()
            if top_needed > top:
                axes.set_ylim(low, top_needed)
        for index, peak in enumerate(centres):
            colour = labels[index]['color'] if index < len(labels)                 else PALETTE[index % len(PALETTE)]
            sigma = peak.fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
            if sigma > 0:
                component = peak.amplitude * np.exp(
                    -((x - peak.centre) ** 2) / (2.0 * sigma ** 2)) + fit.baseline
                axes.plot(x, component, ':', color=colour, linewidth=1.0,
                          label=f'P{index + 1} {peak.centre:.0f} nm')
        for peak in centres:
            axes.plot([peak.centre, peak.centre], [base, peak.amplitude + fit.baseline],
                      ':', color=colors['raw'], linewidth=0.9)
        plate = colors['plate'] if style.get('label_plate', True) else None
        family = style.get('font_family') or None
        weight = 'bold' if style.get('bold') else 'normal'
        for index, item in enumerate(labels):
            box = None
            if plate is not None:
                box = dict(boxstyle='round,pad=0.2', facecolor=plate,
                           edgecolor=item['color'], alpha=PLATE_ALPHA)
            artist = axes.annotate(item['text'], xy=(float(item['x']), float(item['y'])),
                                   fontsize=int(item['size']), color=item['color'],
                                   fontweight=weight, ha='center', va='bottom', bbox=box)
            if family:
                artist.set_fontfamily(family)
            artist._label_index = index
        axes.set_title(plot.title or f'{len(fit.peaks)} peaks, R2 = {fit.rsquare:.4f}')
    else:
        if fit is not None:
            axes.set_title('Fit failed')
        else:
            axes.set_title(plot.title)
    axes.set_xlabel(plot.xlabel)
    axes.set_ylabel(plot.ylabel)
    handles, _ = axes.get_legend_handles_labels()
    if len(handles) >= 2:
        loc, anchor = export_preset.legend_anchor(style)
        axes.legend(loc=loc, bbox_to_anchor=anchor, fontsize=7)
    return labels or []


class SpectrumExportDialog(QDialog):
    """Preview the spectrum exactly as it exports, and arrange the peak labels."""

    def __init__(self, parent, plot, labels=None, filename='spectrum.png'):
        super().__init__(parent)
        self.setWindowTitle('Export spectrum figure')
        self.resize(1120, 800)
        self._plot = plot
        self._filename = filename
        self._preset = export_preset.load()
        self._style = export_preset.spectrum_style(self._preset)
        self._labels = self._normalise(labels)
        self._current = 0
        self._busy = False
        self._dragger = None

        root = QVBoxLayout(self)
        hint = QLabel('Click a label in the preview or pick one below; drag it to move it, '
                      'or set its colour, size and position here. The preview matches the export.')
        hint.setObjectName('statusHint')
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.canvas = PlotCanvas(self, height=380)
        root.addWidget(self.canvas, 1)

        row = QHBoxLayout()
        row.addWidget(QLabel('Label'))
        self.label_combo = QComboBox()
        self.label_combo.setMinimumWidth(168)
        row.addWidget(self.label_combo)
        self.colour_button = QPushButton('Colour...')
        row.addWidget(self.colour_button)
        row.addWidget(QLabel('Size'))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(4, 48)
        self.size_spin.setSuffix(' pt')
        row.addWidget(self.size_spin)
        row.addWidget(QLabel('X'))
        self.x_spin = QDoubleSpinBox()
        self.y_spin = QDoubleSpinBox()
        for spin in (self.x_spin, self.y_spin):
            spin.setDecimals(2)
            spin.setRange(-1e9, 1e9)
            spin.setMinimumWidth(96)
        row.addWidget(self.x_spin)
        row.addWidget(QLabel('Y'))
        row.addWidget(self.y_spin)
        self.reset_button = QPushButton('Reset labels')
        row.addWidget(self.reset_button)
        row.addStretch(1)
        root.addLayout(row)

        self.status = QLabel('')
        self.status.setObjectName('statusHint')
        root.addWidget(self.status)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        save = QPushButton('Save figure...')
        save.clicked.connect(self._save)
        buttons.addButton(save, QDialogButtonBox.ButtonRole.ActionRole)
        root.addWidget(buttons)

        self.label_combo.currentIndexChanged.connect(self._select)
        self.colour_button.clicked.connect(self._pick_colour)
        self.size_spin.valueChanged.connect(self._spin_changed)
        self.x_spin.valueChanged.connect(self._spin_changed)
        self.y_spin.valueChanged.connect(self._spin_changed)
        self.reset_button.clicked.connect(self._reset)

        self._render()

    def _normalise(self, labels):
        if labels is None:
            return None
        size_default = max(4, int(self._style.get('font_size', 10)) - 3)
        out = []
        for item in labels:
            entry = dict(item)
            entry['size'] = int(entry.get('size') or size_default)
            out.append(entry)
        return out

    def _render(self) -> None:
        figure = self.canvas.figure
        figure.clear()
        axes = figure.add_subplot(111)
        self._labels = draw_spectrum(axes, self._plot, self._labels, self._style)
        export_preset.apply_spectrum_style(figure, {'spectrum': self._style}, labels=False)
        self.canvas.redraw(keep_background=True)
        axes = self.canvas.figure.axes[0]
        if self._dragger is None:
            self._dragger = LabelDragger(self.canvas, axes, on_move=self._moved)
            self.canvas.mpl_connect('button_press_event', self._press)
        else:
            self._dragger.axes = axes
        self._fill_combo()

    def _fill_combo(self) -> None:
        self._busy = True
        self.label_combo.clear()
        for index, item in enumerate(self._labels):
            first = item['text'].split('\n')[0]
            self.label_combo.addItem(f'P{index + 1}  {first}', index)
        if self._labels:
            self._current = min(self._current, len(self._labels) - 1)
            self.label_combo.setCurrentIndex(self._current)
        self._busy = False
        self._sync_controls()

    def _sync_controls(self) -> None:
        has = bool(self._labels)
        for widget in (self.label_combo, self.colour_button, self.size_spin,
                       self.x_spin, self.y_spin):
            widget.setEnabled(has)
        self.reset_button.setEnabled(has)
        if not has:
            return
        item = self._labels[self._current]
        self._busy = True
        self.label_combo.setCurrentIndex(self._current)
        self.colour_button.setText(f'Colour  {item["color"]}')
        self.size_spin.setValue(int(item['size']))
        self.x_spin.setValue(float(item['x']))
        self.y_spin.setValue(float(item['y']))
        self._busy = False

    def _select(self, index: int) -> None:
        if self._busy or index < 0 or index >= len(self._labels):
            return
        self._current = index
        self._sync_controls()

    def _press(self, event) -> None:
        if self._dragger is None or not self._dragger.press(event):
            return
        index = getattr(self._dragger.active, '_label_index', None)
        if index is not None and index != self._current:
            self._current = index
            self._sync_controls()

    def _moved(self, text) -> None:
        index = getattr(text, '_label_index', None)
        if index is None or index >= len(self._labels):
            return
        self._labels[index]['x'] = float(text.xy[0])
        self._labels[index]['y'] = float(text.xy[1])
        self.status.setText(f'P{index + 1}: x {text.xy[0]:.2f}, y {text.xy[1]:.2f}')
        if index == self._current and not self._busy:
            self._busy = True
            self.x_spin.setValue(float(text.xy[0]))
            self.y_spin.setValue(float(text.xy[1]))
            self._busy = False

    def _spin_changed(self, *_args) -> None:
        if self._busy or not self._labels:
            return
        item = self._labels[self._current]
        item['size'] = int(self.size_spin.value())
        item['x'] = float(self.x_spin.value())
        item['y'] = float(self.y_spin.value())
        self._render()

    def _pick_colour(self) -> None:
        if not self._labels:
            return
        item = self._labels[self._current]
        chosen = QColorDialog.getColor(QColor(item['color']), self, 'Label colour')
        if chosen.isValid():
            item['color'] = chosen.name()
            self._render()

    def _reset(self) -> None:
        self._labels = None
        self._current = 0
        self._render()
        self.status.setText('Peak labels back on automatic placement.')

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, 'Save spectrum figure', self._filename,
            'PNG (*.png);;PDF (*.pdf);;TIFF (*.tif)')
        if not path:
            return
        figure = self.canvas.figure
        try:
            figure.savefig(path, dpi=self._style.get('dpi', 300),
                           facecolor=figure.get_facecolor(), bbox_inches='tight',
                           transparent=bool(self._style.get('transparent')))
        except Exception as error:
            self.status.setText(f'Save failed: {error}')
            return
        self.status.setText(f'Saved: {path}')
