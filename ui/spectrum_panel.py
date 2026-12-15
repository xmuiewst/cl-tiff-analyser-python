from __future__ import annotations
import numpy as np
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from core.fitting import fit_multi_peak
from .annotation_drag import LabelDragger
from .peak_labels import (PALETTE, PLATE, PLATE_ALPHA, label_height_units,
                          peak_label_anchors)
from .theme import plot_accent, plot_raw
from .widgets import PlotCanvas

class SpectrumPanel(QWidget):
    fitModeChanged = pyqtSignal(bool)
    activated = pyqtSignal()

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setProperty('selected', False)
        self._wavelengths: np.ndarray | None = None
        self._intensities: np.ndarray | None = None
        self._raw: tuple[np.ndarray, np.ndarray] | None = None
        self._fit_mode = False
        self._fit = None
        self._max_peaks = 4
        self._caption = title
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)
        self.title_label = QLabel(title)
        self.title_label.setObjectName('sectionTitle')
        root.addWidget(self.title_label)
        self.canvas = PlotCanvas(self, height=240)
        self._dragger = LabelDragger(self.canvas, self.canvas.axes)
        self.canvas.mpl_connect('button_press_event', self._on_click)
        self.canvas.activated.connect(self.activated)
        root.addWidget(self.canvas, 1)
        bottom = QHBoxLayout()
        self.hint_label = QLabel('Click the plot to toggle fitting')
        self.hint_label.setObjectName('statusHint')
        bottom.addWidget(self.hint_label, 1)
        root.addLayout(bottom)

    def set_selected(self, on: bool) -> None:
        self.setProperty('selected', on)
        self.style().unpolish(self)
        self.style().polish(self)
    @property
    def fit_mode(self) -> bool:
        return self._fit_mode
    def set_max_peaks(self, count: int) -> None:
        self._max_peaks = max(1, int(count))
    def set_spectrum(self, wavelengths: np.ndarray, intensities: np.ndarray,
                     raw: tuple[np.ndarray, np.ndarray] | None = None,
                     caption: str = '') -> None:
        self._wavelengths = np.asarray(wavelengths, dtype=float)
        self._intensities = np.asarray(intensities, dtype=float)
        self._raw = raw
        if caption:
            self._caption = caption
        self._render()
    def clear_spectrum(self, placeholder: str = 'No data') -> None:
        self._wavelengths = None
        self._intensities = None
        self._raw = None
        axes = self.canvas.axes
        axes.clear()
        axes.set_axis_off()
        axes.set_title('')
        axes.text(0.5, 0.5, placeholder, ha='center', va='center',
                  transform=axes.transAxes, color=plot_raw(), fontsize=11,
                  wrap=True)
        self.canvas.redraw()
    def _render(self) -> None:
        if self._wavelengths is None or self._intensities is None:
            return
        axes = self.canvas.axes
        axes.clear()
        if not axes.axison:
            axes.set_axis_on()
        if self._fit_mode:
            self._render_fit(axes)
        else:
            if self._raw is not None:
                axes.plot(self._raw[0], self._raw[1], ':', color=plot_raw(),
                          linewidth=1.2, label='Raw (before processing)')
            axes.plot(self._wavelengths, self._intensities, color=plot_accent(),
                      linewidth=1.8, label='Processed' if self._raw is not None else 'Measured')
            axes.set_title(self._caption, color=plot_accent())
            if self._raw is not None:
                axes.legend(loc='best', fontsize=8)
        axes.set_xlabel('Wavelength (nm)')
        axes.set_ylabel('Intensity')
        axes.set_xlim(float(self._wavelengths.min()), float(self._wavelengths.max()))
        self.canvas.redraw()
    def _render_fit(self, axes) -> None:
        fit = fit_multi_peak(self._wavelengths, self._intensities, 'gaussian',
                             self._max_peaks)
        self._fit = fit
        axes.plot(self._wavelengths, self._intensities, color=plot_accent(),
                  linewidth=1.8, label='Measured')
        if not fit.valid:
            axes.set_title('Fit failed for this spectrum', color='#ff8a8a')
            return
        axes.plot(self._wavelengths, fit.fitted, '--', color='#dce5ee',
                  linewidth=1.4,
                  label=f'fit ({len(fit.peaks)} peaks, R2 {fit.rsquare:.3f})')
        span = float(self._wavelengths.max() - self._wavelengths.min())
        top = float(self._intensities.max())
        base = float(self._intensities.min())
        height = max(top - base, 1.0)
        axes.set_ylim(base, base + height * 1.14)
        step = label_height_units(axes, 7)
        centres = sorted(fit.peaks, key=lambda p: p.centre)
        anchors = peak_label_anchors(self._wavelengths, self._intensities, centres,
                                     fit.baseline, span, base, height, step=step)
        if anchors:
            needed = max(item[1] for item in anchors) + step * 1.6
            low, high = axes.get_ylim()
            if needed > high:
                axes.set_ylim(low, needed)
        for index, (peak, (_x, y_position)) in enumerate(zip(centres, anchors)):
            colour = PALETTE[index % len(PALETTE)]
            sigma = peak.fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
            if sigma > 0:
                component = peak.amplitude * np.exp(
                    -((self._wavelengths - peak.centre) ** 2) / (2.0 * sigma ** 2)) + fit.baseline
                axes.plot(self._wavelengths, component, ':', color=colour,
                          linewidth=1.0, label=f'P{index + 1} {peak.centre:.0f} nm')
            peak_height = peak.amplitude + fit.baseline
            axes.plot([peak.centre, peak.centre], [base, peak_height], ':',
                      color=colour, linewidth=0.9)
            label = axes.annotate(f'{peak.centre:.1f} nm\nFWHM {peak.fwhm:.1f}',
                                  xy=(peak.centre, y_position),
                                  fontsize=7, color=colour, ha='center', va='bottom',
                                  bbox=dict(boxstyle='round,pad=0.2', facecolor=PLATE,
                                            edgecolor=colour, alpha=PLATE_ALPHA))
            label._home_xy = (peak.centre, y_position)
        axes.set_title(f'{len(fit.peaks)} peaks, R2 = {fit.rsquare:.4f}', color=plot_accent())
        axes.legend(loc='upper right', fontsize=7)
    def export_plot(self):
        from .spectrum_export import SpectrumPlot
        if self._wavelengths is None:
            return None
        if self._fit_mode and self._fit is not None:
            fit = self._fit
            title = (f'{len(fit.peaks)} peaks, R2 = {fit.rsquare:.4f}'
                     if fit.valid else 'Fit failed for this spectrum')
            return SpectrumPlot(self._wavelengths, self._intensities, fit=fit,
                                title=title, xlabel='Wavelength (nm)')
        return SpectrumPlot(self._wavelengths, self._intensities, raw=self._raw,
                            title=self._caption, xlabel='Wavelength (nm)')
    def _on_click(self, event) -> None:
        if self._wavelengths is None:
            return
        if event.inaxes is None:
            return
        if self._fit_mode and self._dragger.press(event):
            return
        self._fit_mode = not self._fit_mode
        self.hint_label.setText('Fit mode ON - drag a label to move it, click the plot to stop'
                                if self._fit_mode else 'Click the plot to toggle fitting')
        self.fitModeChanged.emit(self._fit_mode)
        self._render()
