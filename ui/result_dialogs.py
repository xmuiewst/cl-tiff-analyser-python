from __future__ import annotations
from pathlib import Path
import numpy as np
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox,
                             QPlainTextEdit, QPushButton, QVBoxLayout)
from core import export_preset
from core.fitting import fit_multi_peak
from .annotation_drag import LabelDragger
from .peak_labels import PALETTE, PLATE, PLATE_ALPHA, peak_label_anchors
from .theme import plot_accent, plot_raw
from .widgets import PlotCanvas

def _decode_axis_label(axis_label: str) -> tuple[str, str]:
    if 'channel' in axis_label.lower():
        return axis_label, 'Intensity'
    return axis_label, 'Intensity'

class RoiAverageDialog(QDialog):
    def __init__(self, wavelengths, mean_spectrum, min_spectrum, max_spectrum,
                 bounds, axis_label, parent=None):
        super().__init__(parent)
        self.setWindowTitle('ROI average spectrum')
        self.resize(900, 700)
        self._preview_snapshot = None
        layout = QVBoxLayout(self)
        header = QLabel(f'ROI {bounds.rows} x {bounds.cols} px   |   '
                        f'{len(wavelengths)} bands')
        header.setObjectName('sectionTitle')
        layout.addWidget(header)
        self.canvas = PlotCanvas(self, height=380)
        layout.addWidget(self.canvas, 3)
        x = np.asarray(wavelengths, dtype=float)
        y = np.asarray(mean_spectrum, dtype=float)
        axes = self.canvas.axes
        style = export_preset.spectrum_style(export_preset.load())
        if style.get('band', True):
            axes.fill_between(x, np.asarray(min_spectrum, dtype=float),
                              np.asarray(max_spectrum, dtype=float),
                              color=plot_raw(), alpha=0.25, label='min-max band')
        axes.plot(x, y, color=plot_accent(), linewidth=1.8, label='ROI mean')
        fit = fit_multi_peak(x, y, 'gaussian', 4)
        lines: list[str] = [f'ROI {bounds.rows} x {bounds.cols} px',
                            f'Bands: {len(x)}',
                            f'Axis: {x.min():.2f} - {x.max():.2f}']
        base = float(y.min())
        band = np.asarray(max_spectrum, dtype=float) if style.get('band', True) else None
        top = float(y.max())
        if band is not None and band.size:
            top = max(top, float(band.max()))
        height = max(top - base, 1.0)
        span = float(x.max() - x.min())
        if fit.valid:
            axes.plot(x, fit.fitted, '--', color='#dce5ee', linewidth=1.3,
                      label=f'fit ({len(fit.peaks)} peaks, R2 {fit.rsquare:.4f})')
            centres = sorted(fit.peaks, key=lambda p: p.centre)
            anchors = peak_label_anchors(x, y, centres, fit.baseline, span, base, height,
                                         ceiling=band)
            for index, (peak, (_px, y_position)) in enumerate(zip(centres, anchors)):
                colour = PALETTE[index % len(PALETTE)]
                sigma = peak.fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
                if sigma > 0:
                    component = peak.amplitude * np.exp(
                        -((x - peak.centre) ** 2) / (2.0 * sigma ** 2)) + fit.baseline
                    axes.plot(x, component, ':', color=colour, linewidth=1.0,
                              label=f'P{index + 1} {peak.centre:.0f} nm')
                peak_height = peak.amplitude + fit.baseline
                axes.plot([peak.centre, peak.centre], [base, peak_height], ':',
                          color=colour, linewidth=0.9)
                label = axes.annotate(f'{peak.centre:.1f} nm\nFWHM {peak.fwhm:.1f}',
                                      xy=(peak.centre, y_position),
                                      fontsize=7, color=colour, ha='center', va='bottom',
                                      bbox=dict(boxstyle='round,pad=0.2', facecolor=PLATE,
                                                edgecolor=colour, alpha=PLATE_ALPHA))
                label._home_xy = (peak.centre, y_position)
                lines.append(f'  P{index + 1}: {peak.centre:.1f} nm, '
                             f'FWHM {peak.fwhm:.1f} nm, amp {peak.amplitude:.0f}')
            lines.insert(3, f'Fit: {len(fit.peaks)} peaks, R2 {fit.rsquare:.4f}')
            axes.set_title(f'{len(fit.peaks)} peaks, R2 = {fit.rsquare:.4f}',
                           color=plot_accent())
        else:
            lines.insert(3, 'Fit failed for this spectrum.')
            axes.set_title('Fit failed', color='#ff8a8a')
        centroid = float(np.sum(x * y) / np.sum(y)) if np.sum(y) > 0 else float('nan')
        peak_axis = float(x[int(np.argmax(y))])
        lines.insert(2, f'Centroid: {centroid:.2f}')
        lines.insert(3, f'Peak: {peak_axis:.2f}')
        axes.set_xlabel(axis_label)
        axes.set_ylabel('Intensity')
        axes.set_xlim(float(x.min()), float(x.max()))
        axes.set_ylim(base, base + height * 1.14)
        axes.legend(loc='upper right', fontsize=7)
        self.canvas.redraw()
        self._dragger = LabelDragger(self.canvas, axes)
        self.canvas.mpl_connect('button_press_event', self._press)
        hint = QLabel('Drag a peak label to move it' if fit.valid else '')
        hint.setObjectName('statusHint')
        layout.addWidget(hint)
        info = QPlainTextEdit()
        info.setReadOnly(True)
        info.setPlainText('\n'.join(lines))
        info.setMinimumHeight(160)
        layout.addWidget(info, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        reset = QPushButton('Reset labels')
        reset.setToolTip('Put every peak label back where it started')
        reset.clicked.connect(lambda: self._dragger.reset())
        buttons.addButton(reset, QDialogButtonBox.ButtonRole.ActionRole)
        preview = QPushButton('Preview export')
        preview.setCheckable(True)
        preview.setToolTip('Show the figure exactly as the spectrum preset will export it')
        preview.toggled.connect(self._toggle_preview)
        buttons.addButton(preview, QDialogButtonBox.ButtonRole.ActionRole)
        save = QPushButton('Save figure...')
        save.clicked.connect(self._save)
        buttons.addButton(save, QDialogButtonBox.ButtonRole.ActionRole)
        layout.addWidget(buttons)
    def _press(self, event) -> None:
        self._dragger.press(event)
    def _toggle_preview(self, on: bool) -> None:
        figure = self.canvas.figure
        if on:
            self._preview_snapshot = export_preset.snapshot_figure(figure)
            export_preset.apply_spectrum_style(figure, export_preset.load())
            self.canvas.redraw(keep_background=True)
        else:
            if self._preview_snapshot is not None:
                export_preset.restore_figure(figure, self._preview_snapshot)
                self._preview_snapshot = None
            self.canvas.redraw()
    def _save(self) -> None:
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, 'Save ROI average', 'roi_average.png',
            'PNG (*.png);;PDF (*.pdf);;TIFF (*.tif)')
        if not path:
            return
        export_preset.save_spectrum_figure(self.canvas.figure, path)

class LineScanDialog(QDialog):
    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Line scan')
        self.resize(980, 820)
        self._profile = profile
        layout = QVBoxLayout(self)
        if profile.get('calibrated', True):
            length_text = f"Length {profile['length']:.1f} nm"
        else:
            length_text = (f"Length {profile['length']:.1f} px "
                           f"(no spatial calibration in file)")
        header = QLabel(f"{length_text}   |   "
                        f"{profile['profiles'].shape[0]} samples")
        header.setObjectName('sectionTitle')
        layout.addWidget(header)
        distance = profile['distance']
        axis = profile['axis']
        distance_label = (f"Distance ({profile.get('length_unit', 'nm')})")
        trace_canvas = PlotCanvas(self, height=260)
        axes = trace_canvas.axes
        axes.plot(distance, profile['total'], color=plot_accent(), linewidth=1.6)
        axes.set_xlabel(distance_label)
        axes.set_ylabel('Integrated intensity')
        axes.set_title('Intensity along the line', color=plot_accent())
        trace_canvas.redraw()
        layout.addWidget(trace_canvas, 2)
        peak_canvas = PlotCanvas(self, height=260)
        axes2 = peak_canvas.axes
        axes2.plot(distance, profile['peak_axis'], color='#ffd166', linewidth=1.5,
                   label='peak')
        axes2.plot(distance, profile['centroid'], ':', color='#06d6a0', linewidth=1.4,
                   label='centroid')
        axes2.set_xlabel(distance_label)
        axes2.set_ylabel(profile['axis_label'])
        axes2.set_title('Peak and centroid drift', color=plot_accent())
        axes2.legend(loc='best', fontsize=8)
        peak_canvas.redraw()
        layout.addWidget(peak_canvas, 2)
        water_canvas = PlotCanvas(self, height=260)
        axes3 = water_canvas.axes
        mesh = axes3.pcolormesh(distance, axis, profile['profiles'].T,
                                shading='auto', cmap='turbo')
        axes3.set_xlabel(distance_label)
        axes3.set_ylabel(profile['axis_label'])
        axes3.set_title('Spectral waterfall', color=plot_accent())
        water_canvas.figure.colorbar(mesh, ax=axes3, label='Intensity')
        water_canvas.redraw()
        layout.addWidget(water_canvas, 3)
        self._canvases = [trace_canvas, peak_canvas, water_canvas]
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        save = QPushButton('Save figure...')
        save.clicked.connect(self._save)
        buttons.addButton(save, QDialogButtonBox.ButtonRole.ActionRole)
        layout.addWidget(buttons)
    def _save(self) -> None:
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, 'Save line scan figures', 'line_scan.png',
            'PNG (*.png);;PDF (*.pdf);;TIFF (*.tif)')
        if not path:
            return
        base = Path(path)
        suffix = base.suffix or '.png'
        labels = ('intensity', 'peak_centroid', 'waterfall')
        saved = []
        from core.export_preset import save_figure
        for canvas, label in zip(self._canvases, labels):
            target = base.with_name(f'{base.stem}_{label}{suffix}')
            try:
                save_figure(canvas.figure, target)
            except Exception as error:
                QMessageBox.critical(self, 'Save failed', f'{target.name}: {error}')
                return
            saved.append(target.name)
        QMessageBox.information(
            self, 'Saved',
            f'{len(saved)} figures written next to {base.name}:\n\n' +
            chr(10).join(saved))