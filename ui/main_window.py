from __future__ import annotations
from pathlib import Path
import numpy as np
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QGridLayout,
                             QGroupBox, QHBoxLayout, QLabel, QMainWindow, QMenu,
                             QMessageBox, QProgressDialog, QPushButton,
                             QScrollArea, QSplitter, QToolBar, QToolButton,
                             QVBoxLayout, QWidget)
from core.colormaps import COLORMAP_OPTIONS, visible_rgb
from core.fitting import fit_multi_peak
from core.geometry import clamp_bounds, crop_cube, line_scan_profile
from core.mappings import (FWHM_METHODS, MAPPING_MODES, OperationCancelled,
                           build_band_cumsum, compute_mapping, is_band_dependent,
                           is_fwhm_mode)
from core.processing import (DENOISE_OPTIONS, SMOOTHING_OPTIONS, apply_denoise,
                             denoise_statistics, hann_smooth)
from core.reader import OdemisError, read_odemis_tiff
from core.writer import write_full_odemis_tiff
from .result_dialogs import LineScanDialog, RoiAverageDialog
from .map_panel import MapPanel
from .spectrum_panel import SpectrumPanel
from .trend_dialog import TrendDialog
from . import theme
from .widgets import (BandSlider, MetricLabel, RangeSlider,
                      colormap_combo_entries)
DISPLAY_MODES = [
    ('clband', 'CL Band Intensity'),
    ('survey', 'SEM Survey (as acquired)'),
    ('concurrent', 'SEM Concurrent'),
    ('composited', 'Composited Preview'),
]
ANALYSIS_OPTIONS = [
    ('roiaverage', 'ROI average spectrum'),
    ('linescan', 'Line scan'),
    ('trend', 'Trend / fit panel'),
]

SLOW_MODES = {'fwhm', 'fwhm_gauss', 'fwhm_lorentz', 'fit_rsquare'}


def _domain_changed(before: tuple, after: tuple) -> bool:
    for a, b in zip(before, after):
        if abs(a - b) > 1e-6 * max(1.0, abs(a), abs(b)):
            return True
    return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('CL TIFF Analyser')
        self.resize(1500, 900)
        self.data = None
        self.denoised_cube = None
        self.denoise_mode = 'off'
        self.smooth_window = 1
        self.selected_pixel = (1, 1)
        self.roi_points: list[tuple[int, int]] = []
        self.total_view = 'mapping'
        self.total_mapping = 'intensity'
        self.total_fwhm = 'fwhm'
        self.total_colormap = 'parula'
        self.roi_mapping = 'intensity'
        self.roi_fwhm = 'fwhm'
        self.roi_colormap = 'parula'
        self.picking_mode = 'pixel'
        self.line_scan_points: list[tuple[int, int]] = []
        self.roi_selected_pixel: tuple[int, int] | None = None
        self.selected_area = 'total_map'
        self.measures: list[dict] = []
        self.total_range: tuple | None = None
        self.roi_range: tuple | None = None
        self._total_domain: tuple | None = None
        self._roi_domain: tuple | None = None
        self._cumsum_cache: np.ndarray | None = None
        self._cumsum_source: int | None = None
        self._trend_dialog = None
        self._roi_cache = None
        self._band_timer = QTimer(self)
        self._band_timer.setSingleShot(True)
        self._band_timer.setInterval(16)
        self._band_timer.timeout.connect(self._refresh_band_maps)
        self._build_ui()
        self._build_menu()
        self._build_toolbar()
        self._connect_signals()
        self._show_empty_state()

    def _open_url(self, url: str) -> None:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))

    def _show_shortcuts(self) -> None:
        QMessageBox.information(
            self, 'Keyboard shortcuts',
            'Ctrl+O   Import an ODEMIS TIFF\n'
            'Ctrl+E   Export the selected area as an image\n'
            'Ctrl+Q   Quit\n\n'
            'Click a panel first so Export knows what to act on.\n'
            'Click a spectrum plot to toggle the peak fit.')


    def _mcp_launch(self) -> tuple:
        import sys as _sys
        from pathlib import Path as _Path
        if getattr(_sys, 'frozen', False):
            return _sys.executable, ['--mcp']
        root = _Path(__file__).resolve().parent.parent
        return _sys.executable, [str(root / 'mcp_server.py')]

    def _mcp_config_text(self) -> str:
        import json as _json
        command, args = self._mcp_launch()
        return _json.dumps({'mcpServers': {'cl-tiff-analyser': {
            'command': command, 'args': args}}}, indent=2, ensure_ascii=False)

    def _copy_mcp_config(self) -> None:
        QApplication.clipboard().setText(self._mcp_config_text())
        self._status('MCP client configuration copied to the clipboard.')

    def _show_mcp_info(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle('MCP For AI')
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(
            'CL TIFF Analyser ships a headless MCP server (Model Context Protocol,\n'
            'JSON-RPC over stdio) so an AI agent can read TIFFs, compute mappings,\n'
            'take spectra, fit peaks and export figures without opening the window.\n\n'
            'Point your MCP client (Claude Desktop, Cursor, DSH, ...) at the launch\n'
            'command below - the installed build needs no Python.\n\n'
            'Tools: read_tiff, compute_mapping, get_spectrum, fit_spectrum,\n'
            'fit_trend, denoise, export_ome_tiff, get_preset.\n\n'
            'Agent Skill (SKILL.md for AI agents):\n'
            'https://github.com/xmuiewst/cl-tiff-analyser-skill')
        box.setInformativeText(self._mcp_config_text())
        copy_button = box.addButton('Copy configuration', QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is copy_button:
            QApplication.clipboard().setText(self._mcp_config_text())
            self._status('MCP client configuration copied to the clipboard.')
    def _show_about(self) -> None:
        version = QApplication.applicationVersion()
        QMessageBox.about(
            self, 'About CL TIFF Analyser',
            f'<b>CL TIFF Analyser</b><br>Version {version}<br><br>'
            'Reads, explores, analyses and writes back ODEMIS / Delmic SPARC<br>'
            'cathodoluminescence spectral TIFF files.<br><br>'
            'Author: Wang Sentong, Xiamen University<br>'
            'MIT licence. Built with PyQt6, numpy, scipy, tifffile and matplotlib.')

    def _toggle_colourbar(self, on: bool) -> None:
        for panel in (self.total_map, self.roi_map):
            panel.view.set_colour_bar_visible(on)
            panel.view.update()

    def _area_panels(self) -> dict:
        return {'total_map': self.total_map, 'total_spectrum': self.total_spectrum,
                'roi_map': self.roi_map, 'roi_spectrum': self.roi_spectrum}

    def _area_label(self, name: str) -> str:
        return {'total_map': 'Total map', 'total_spectrum': 'Total spectrum',
                'roi_map': 'ROI map', 'roi_spectrum': 'ROI spectrum'}.get(name, name)

    def _start_measure(self) -> None:
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        if not self._ensure_mapping_view():
            return
        if self.data.pixel_size_um > 0:
            self.measure_label.setText('Drag on the map to add a ruler')
        else:
            self.measure_label.setText(
                'No spatial calibration in this file - rulers will read in pixels')
        self.total_map.view.set_pick_mode('measure')
        self.roi_map.view.set_pick_mode('measure')
        self._status('Measure: drag across the feature')

    def _measure_completed(self, r0: int, c0: int, r1: int, c1: int,
                           source: str = 'total') -> None:
        if self.data is None:
            return
        if source == 'roi':
            if len(self.roi_points) != 2:
                return
            cube = self._working_cube()
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  cube.shape[0], cube.shape[1])
            if not bounds.valid:
                return
            r0 = bounds.row_start + r0 - 1
            c0 = bounds.col_start + c0 - 1
            r1 = bounds.row_start + r1 - 1
            c1 = bounds.col_start + c1 - 1
        pixel = self.data.pixel_size_um
        calibrated = pixel > 0
        d_row = float(r1 - r0)
        d_col = float(c1 - c0)
        steps = float(np.hypot(d_row, d_col))
        if calibrated:
            dr = d_row * pixel * 1000.0
            dc = d_col * pixel * 1000.0
            distance = float(np.hypot(dr, dc))
            angle = float(np.degrees(np.arctan2(dr, dc)))
            label = f'{distance:.1f} nm'
            detail = f'dRow {dr:.1f}, dCol {dc:.1f} nm, {angle:.0f} deg'
        else:
            label = f'{steps:.1f} px'
            detail = 'no spatial calibration in this file'
        palette = ('#06d6a0', '#ffd166', '#ef476f', '#118ab2', '#c77dff')
        colour = palette[len(self.measures) % len(palette)]
        self.measures.append({
            'start': (r0, c0), 'end': (r1, c1),
            'label': label, 'detail': detail, 'color': colour,
            'calibrated': calibrated,
        })
        self._refresh_measures()
        self._status(f'Ruler {len(self.measures)}: {label}  ({detail})')

    def _refresh_measures(self) -> None:
        self.total_map.view.set_measures(self.measures)
        self.roi_map.view.set_measures(self._roi_local_measures())
        while self.measure_list.count():
            item = self.measure_list.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if not self.measures:
            empty = QLabel('No rulers yet - press Measure and drag')
            empty.setObjectName('statusHint')
            self.measure_list.addWidget(empty)
            self.measure_label.setText('Press Measure, then drag across a feature')
            return
        self.measure_label.setText(
            f'{len(self.measures)} ruler(s) - click one: drag by its line or label, Ctrl+R rotate, Del delete')
        for index, item in enumerate(self.measures):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)
            dot = QLabel()
            dot.setFixedSize(10, 10)
            dot.setStyleSheet(f'background: {item["color"]}; border-radius: 5px;')
            row_layout.addWidget(dot)
            text = QLabel(item['label'])
            row_layout.addWidget(text, 1)
            text.setToolTip(item.get('detail', ''))
            if not item.get('calibrated', True):
                text.setText(f"{item['label']} (uncalibrated)")
            remove = QPushButton('x')
            remove.setFixedSize(22, 22)
            remove.setToolTip('Delete this ruler')
            remove.clicked.connect(lambda _=False, i=index: self._remove_measure(i))
            row_layout.addWidget(remove)
            self.measure_list.addWidget(row)

    def _roi_bounds(self):
        if self.data is None or len(self.roi_points) != 2:
            return None
        cube = self._working_cube()
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              cube.shape[0], cube.shape[1])
        return bounds if bounds.valid else None

    def _roi_local_measures(self) -> list:
        bounds = self._roi_bounds()
        if bounds is None:
            return []
        out = []
        for index, item in enumerate(self.measures):
            (r0, c0), (r1, c1) = item['start'], item['end']
            local = ((r0 - bounds.row_start + 1, c0 - bounds.col_start + 1),
                     (r1 - bounds.row_start + 1, c1 - bounds.col_start + 1))
            inside = all(1 <= r <= bounds.rows and 1 <= c <= bounds.cols
                         for r, c in local)
            if inside:
                out.append({**item, 'start': local[0], 'end': local[1], '_source': index})
        return out

    def _measure_global_index(self, index: int, source: str = 'total'):
        if source == 'roi':
            local = self._roi_local_measures()
            if 0 <= index < len(local):
                return local[index].get('_source')
            return None
        return index if 0 <= index < len(self.measures) else None

    def _measure_deleted(self, index: int, source: str = 'total') -> None:
        gi = self._measure_global_index(index, source)
        if gi is None:
            return
        self.measures.pop(gi)
        self._refresh_measures()
        self._status(f'Ruler deleted - {len(self.measures)} left')

    def _measure_moved(self, index: int, r0: int, c0: int, r1: int, c1: int,
                       source: str = 'total') -> None:
        gi = self._measure_global_index(index, source)
        if gi is None:
            return
        if source == 'roi':
            bounds = self._roi_bounds()
            if bounds is None:
                return
            r0 = bounds.row_start + int(r0) - 1
            c0 = bounds.col_start + int(c0) - 1
            r1 = bounds.row_start + int(r1) - 1
            c1 = bounds.col_start + int(c1) - 1
        self.measures[gi]['start'] = (int(r0), int(c0))
        self.measures[gi]['end'] = (int(r1), int(c1))
        self._refresh_measures()

    def _measure_rotated(self, index: int, delta: int, source: str = 'total') -> None:
        gi = self._measure_global_index(index, source)
        if gi is None:
            return
        item = self.measures[gi]
        item['label_rotation'] = (int(item.get('label_rotation', 0) or 0) + int(delta)) % 360
        self._refresh_measures()

    def _measure_label_moved(self, index: int, dx: float, dy: float,
                             source: str = 'total') -> None:
        gi = self._measure_global_index(index, source)
        if gi is None:
            return
        self.measures[gi]['label_offset'] = (float(dx), float(dy))
        self._refresh_measures()

    def _remove_measure(self, index: int) -> None:
        if 0 <= index < len(self.measures):
            self.measures.pop(index)
            self._refresh_measures()

    def _reset_label_positions(self) -> None:
        for item in self.measures:
            item.pop('label_offset', None)
        self._refresh_measures()
        self._status('Ruler labels moved back beside their lines')

    def _clear_measures(self) -> None:
        self.measures = []
        self._refresh_measures()
    def _build_toolbar(self) -> None:
        bar = QToolBar('Tools', self)
        bar.setMovable(False)
        bar.setIconSize(QSize(18, 18))
        actions = (
            ('Select pixel', self._start_pick, 'Click a pixel to read its spectrum'),
            ('Select ROI', self._start_roi, 'Drag a box, adjust it, then press Enter'),
            ('Line scan', self._run_analysis_linescan, 'Drag along a line (arrow shows its direction)'),
            ('Measure', self._start_measure, 'Click two points to read the distance'),
        )
        for label, slot, tip in actions:
            action = QAction(label, self)
            action.setToolTip(tip)
            action.triggered.connect(slot)
            bar.addAction(action)
        bar.addSeparator()
        colour_label = QLabel('Colour axis')
        colour_label.setObjectName('statusHint')
        bar.addWidget(colour_label)
        self.toolbar_colormap_combo = QComboBox()
        colormap_combo_entries(self.toolbar_colormap_combo, COLORMAP_OPTIONS)
        self.toolbar_colormap_combo.setToolTip(
            'Colour axis for the selected map - same as the Colour axis box')
        self.toolbar_colormap_combo.activated.connect(self._on_toolbar_colormap_chosen)
        bar.addWidget(self.toolbar_colormap_combo)
        bar.addSeparator()
        export_button = QToolButton()
        export_button.setText('Export')
        export_button.setToolTip('Export the selected area: image PNG, data CSV, OME-TIFF')
        export_menu = QMenu(export_button)
        for action in (self.export_image_action, self.export_data_action,
                       self.export_ome_action):
            export_menu.addAction(action)
        export_button.setMenu(export_menu)
        export_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        bar.addWidget(export_button)
        bar.addSeparator()
        file_host = QWidget()
        file_row = QHBoxLayout(file_host)
        file_row.setContentsMargins(6, 0, 6, 0)
        file_row.setSpacing(10)
        self.file_name_label = QLabel('No file loaded')
        self.file_name_label.setObjectName('sectionTitle')
        self.file_name_label.setFixedWidth(200)
        self.file_name_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        file_row.addWidget(self.file_name_label)
        self.file_detail_label = QLabel('')
        self.file_detail_label.setObjectName('statusHint')
        self.file_detail_label.setFixedWidth(330)
        self.file_detail_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        file_row.addWidget(self.file_detail_label)
        bar.addWidget(file_host)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        self.toolbar = bar

    def _start_pick(self) -> None:
        if self.data is None:
            return
        self.picking_mode = 'pixel'
        self.total_map.view.set_pick_mode('pixel')
        self.roi_map.view.set_pick_mode('pixel')
        self._status('Click a pixel on either map')

    def _run_analysis_linescan(self) -> None:
        if self.data is None:
            return
        self._ensure_mapping_view()
        self.picking_mode = 'linescan'
        self.line_scan_points = []
        self.total_map.view.set_pick_mode('linescan')
        self.roi_map.view.set_pick_mode('linescan')
        self._status('Line scan: drag from the start point to the end point (the arrow shows the direction)')

    def _set_selected_area(self, name: str) -> None:
        self.selected_area = name
        for key, panel in self._area_panels().items():
            panel.set_selected(key == name)
        is_map = name in ('total_map', 'roi_map')
        self.export_data_action.setText('Data...' if is_map else 'Data (CSV)...')
        self.export_ome_action.setEnabled(is_map)
        self.colormap_combo.setEnabled(is_map)
        self.toolbar_colormap_combo.setEnabled(is_map)
        self.colormap_label.setText(
            f'Colour axis - {self._area_label(name)}' if is_map
            else 'Colour axis - maps only')
        if is_map:
            key = self.total_colormap if name == 'total_map' else self.roi_colormap
            self._sync_colour_combos(key)
        self._sync_mapping_controls()
        self._status(f'Selected: {self._area_label(name)}')

    def _mapping_button(self, key: str) -> None:
        if self.data is None:
            return
        if self.selected_area not in ('total_map', 'roi_map'):
            self._status('Select a map first to change its mapping')
            return
        which = 'total' if self.selected_area == 'total_map' else 'roi'
        self._set_mapping(which, key)

    def _fwhm_chosen(self, _index: int) -> None:
        if self.data is None:
            return
        if self.selected_area not in ('total_map', 'roi_map'):
            return
        which = 'total' if self.selected_area == 'total_map' else 'roi'
        self._set_mapping(which, self.fwhm_combo.currentData())

    def _sync_mapping_controls(self) -> None:
        is_map = self.selected_area in ('total_map', 'roi_map')
        which = 'total' if self.selected_area == 'total_map' else 'roi'
        self.mapping_target_label.setText(
            f'Applies to: {self._area_label(self.selected_area)}' if is_map
            else 'Select a map to change its mapping')
        for button in self.mapping_buttons.values():
            button.setEnabled(is_map)
        self.fwhm_combo.setEnabled(is_map)
        if not is_map:
            return
        active = self.total_mapping if which == 'total' else self.roi_mapping
        fwhm = self.total_fwhm if which == 'total' else self.roi_fwhm
        for key, button in self.mapping_buttons.items():
            button.setProperty('active', key == active)
            button.style().unpolish(button)
            button.style().polish(button)
        index = self.fwhm_combo.findData(fwhm)
        if index >= 0:
            self.fwhm_combo.setCurrentIndex(index)

    def _on_colormap_chosen(self, _index: int) -> None:
        key = self.colormap_combo.currentData()
        which = 'total' if self.selected_area == 'total_map' else 'roi'
        self._set_colormap(which, key)

    def _on_toolbar_colormap_chosen(self, _index: int) -> None:
        key = self.toolbar_colormap_combo.currentData()
        index = self.colormap_combo.findData(key)
        if index >= 0:
            self.colormap_combo.blockSignals(True)
            self.colormap_combo.setCurrentIndex(index)
            self.colormap_combo.blockSignals(False)
        self._on_colormap_chosen(index)

    def _sync_colour_combos(self, key: str) -> None:
        for combo in (getattr(self, 'colormap_combo', None),
                      getattr(self, 'toolbar_colormap_combo', None)):
            if combo is None:
                continue
            index = combo.findData(key)
            if index >= 0:
                combo.blockSignals(True)
                combo.setCurrentIndex(index)
                combo.blockSignals(False)

    def _build_menu(self) -> None:
        bar = self.menuBar()
        file_menu = bar.addMenu('&File')
        import_action = QAction('Import TIFF...', self)
        import_action.setShortcut('Ctrl+O')
        import_action.triggered.connect(self._import)
        file_menu.addAction(import_action)
        file_menu.addSeparator()
        export_menu = file_menu.addMenu('Export selected area')
        self.export_image_action = QAction('Image (PNG)...', self)
        self.export_image_action.setShortcut('Ctrl+E')
        self.export_image_action.triggered.connect(lambda: self._export_selected('image'))
        export_menu.addAction(self.export_image_action)
        self.export_data_action = QAction('Data (CSV)...', self)
        self.export_data_action.triggered.connect(lambda: self._export_selected('data'))
        export_menu.addAction(self.export_data_action)
        self.export_ome_action = QAction('OME-TIFF...', self)
        self.export_ome_action.triggered.connect(lambda: self._export_selected('ome'))
        export_menu.addAction(self.export_ome_action)
        file_menu.addSeparator()
        quit_action = QAction('Quit', self)
        quit_action.setShortcut('Ctrl+Q')
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        view = bar.addMenu('&View')
        sub = view.addMenu('Theme')
        group = QActionGroup(self)
        group.setExclusive(True)
        current = theme.saved_theme()
        for key, label in (('dark', 'Dark'), ('light', 'Light'),
                           (theme.THEME_FOLLOW, 'Follow system')):
            action = QAction(label, self, checkable=True)
            action.setChecked(key == current)
            action.triggered.connect(lambda _checked, k=key: self._apply_theme(k))
            group.addAction(action)
            sub.addAction(action)
        view.addSeparator()
        self.colourbar_action = QAction('Colour bar on maps', self, checkable=True)
        self.colourbar_action.setChecked(True)
        self.colourbar_action.toggled.connect(self._toggle_colourbar)
        view.addAction(self.colourbar_action)

        preset_menu = bar.addMenu('&Image Preset')
        edit_action = QAction('Edit preset...', self)
        edit_action.triggered.connect(self._edit_export_preset)
        preset_menu.addAction(edit_action)
        reset_action = QAction('Reset to defaults', self)
        reset_action.triggered.connect(self._reset_export_preset)
        preset_menu.addAction(reset_action)

        help_menu = bar.addMenu('&Help')
        docs = QAction('Documentation', self)
        docs.triggered.connect(lambda: self._open_url(
            'https://github.com/xmuiewst/cl-tiff-analyser-install#readme'))
        help_menu.addAction(docs)
        shortcuts = QAction('Keyboard shortcuts', self)
        shortcuts.triggered.connect(self._show_shortcuts)
        help_menu.addAction(shortcuts)
        issues = QAction('Report an issue', self)
        issues.triggered.connect(lambda: self._open_url(
            'https://github.com/xmuiewst/cl-tiff-analyser-install/issues'))
        help_menu.addAction(issues)
        help_menu.addSeparator()
        updates = QAction('Check for updates', self)
        updates.triggered.connect(lambda: self._open_url(
            'https://github.com/xmuiewst/cl-tiff-analyser-install/releases/latest'))
        help_menu.addAction(updates)
        about = QAction('About', self)
        about.triggered.connect(self._show_about)
        help_menu.addAction(about)

        mcp_menu = bar.addMenu('&MCP For AI')
        mcp_info = QAction('What is MCP for AI?', self)
        mcp_info.triggered.connect(self._show_mcp_info)
        mcp_menu.addAction(mcp_info)
        mcp_copy = QAction('Copy MCP client configuration', self)
        mcp_copy.triggered.connect(self._copy_mcp_config)
        mcp_menu.addAction(mcp_copy)
        mcp_skill = QAction('Agent Skill on GitHub', self)
        mcp_skill.triggered.connect(
            lambda: self._open_url('https://github.com/xmuiewst/cl-tiff-analyser-skill'))
        mcp_menu.addAction(mcp_skill)

    def _apply_theme(self, name: str) -> None:
        theme.set_theme(name)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.build_stylesheet(name))
        self._repaint_theme()
        self._status(f'Theme: {name}')

    def _repaint_theme(self) -> None:
        for panel in (self.total_map, self.roi_map):
            panel.view.update()
        for panel in (self.total_spectrum, self.roi_spectrum):
            if getattr(panel, '_wavelengths', None) is not None:
                panel._render()
            else:
                panel.canvas.redraw()
        if self.data is not None:
            self._refresh_all()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(10)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        grid_host = QWidget()
        grid = QGridLayout(grid_host)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)
        self.total_map = MapPanel('Total / Import Intensity Mapping')
        self.total_spectrum = SpectrumPanel('Total / Import Spectrum')
        self.roi_map = MapPanel('ROI Mapping')
        self.roi_spectrum = SpectrumPanel('ROI Spectrum')
        grid.addWidget(self.total_map, 0, 0)
        grid.addWidget(self.total_spectrum, 0, 1)
        grid.addWidget(self.roi_map, 1, 0)
        grid.addWidget(self.roi_spectrum, 1, 1)
        grid.setRowStretch(0, 1)
        grid.setRowStretch(1, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        splitter.addWidget(grid_host)
        splitter.addWidget(self._build_control_column())
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)
        outer.addWidget(splitter)
        self.status_label = QLabel('Ready. Import an ODEMIS TIFF to begin.')
        self.statusBar().addWidget(self.status_label, 1)
    def _build_control_column(self) -> QWidget:
        host = QWidget()
        column = QVBoxLayout(host)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        display_box = QGroupBox('Visualization Options')
        display_layout = QVBoxLayout(display_box)
        display_layout.setSpacing(6)
        display_layout.addWidget(QLabel('Display Mode'))
        self.display_combo = QComboBox()
        for key, label in DISPLAY_MODES:
            self.display_combo.addItem(label, key)
        display_layout.addWidget(self.display_combo)

        self.range_label = QLabel('Display range - total')
        self.range_label.setObjectName('statusHint')
        self.range_label.setVisible(False)
        display_layout.addWidget(self.range_label)
        self.range_slider = RangeSlider()
        self.range_slider.setVisible(False)
        self.range_slider.valuesChanged.connect(self._on_range_changed)
        display_layout.addWidget(self.range_slider)

        self.roi_range_label = QLabel('Display range - ROI')
        self.roi_range_label.setObjectName('statusHint')
        self.roi_range_label.setVisible(False)
        display_layout.addWidget(self.roi_range_label)
        self.roi_range_slider = RangeSlider()
        self.roi_range_slider.setVisible(False)
        self.roi_range_slider.valuesChanged.connect(self._on_roi_range_changed)
        display_layout.addWidget(self.roi_range_slider)
        self.wl_label = QLabel('Wavelength band')
        self.wl_label.setObjectName('statusHint')
        display_layout.addWidget(self.wl_label)
        self.wl_slider = BandSlider()
        self.wl_slider.setRange(200, 800)
        self.wl_slider.setValues(200, 800)
        self.wl_slider.valuesChanged.connect(self._on_band_slider)
        display_layout.addWidget(self.wl_slider)
        self.colormap_label = QLabel('Colour axis - Total map')
        self.colormap_label.setObjectName('statusHint')
        display_layout.addWidget(self.colormap_label)
        self.colormap_combo = QComboBox()
        colormap_combo_entries(self.colormap_combo, COLORMAP_OPTIONS)
        self.colormap_combo.activated.connect(self._on_colormap_chosen)
        display_layout.addWidget(self.colormap_combo)
        self.roi_button = QPushButton('Select ROI')
        self.roi_button.setObjectName('primaryButton')
        display_layout.addWidget(self.roi_button)
        self.roi_status = MetricLabel('ROI: not set')
        display_layout.addWidget(self.roi_status)
        display_layout.addStretch(1)
        column.addWidget(display_box)
        mapping_box = QGroupBox('Mapping')
        mapping_layout = QVBoxLayout(mapping_box)
        mapping_layout.setSpacing(6)
        self.mapping_target_label = QLabel('Applies to: Total map')
        self.mapping_target_label.setObjectName('statusHint')
        mapping_layout.addWidget(self.mapping_target_label)
        grid = QGridLayout()
        grid.setSpacing(4)
        self.mapping_buttons = {}
        for index, (key, label) in enumerate(MAPPING_MODES):
            button = QPushButton(label)
            button.setMinimumHeight(26)
            button.clicked.connect(lambda _=False, k=key: self._mapping_button(k))
            grid.addWidget(button, index // 2, index % 2)
            self.mapping_buttons[key] = button
        mapping_layout.addLayout(grid)
        self.fwhm_combo = QComboBox()
        for key, label in FWHM_METHODS:
            self.fwhm_combo.addItem(label, key)
        self.fwhm_combo.activated.connect(self._fwhm_chosen)
        self.fwhm_combo.setMinimumHeight(26)
        grid.addWidget(self.fwhm_combo, len(MAPPING_MODES) // 2, len(MAPPING_MODES) % 2)
        column.addWidget(mapping_box)
        measure_box = QGroupBox('Measurement')
        measure_layout = QVBoxLayout(measure_box)
        measure_layout.setSpacing(6)
        self.measure_label = QLabel('Press Measure, then drag across a feature')
        self.measure_label.setObjectName('statusHint')
        self.measure_label.setWordWrap(True)
        measure_layout.addWidget(self.measure_label)
        self.measure_list = QVBoxLayout()
        self.measure_list.setSpacing(3)
        measure_layout.addLayout(self.measure_list)
        column.addWidget(measure_box)
        analysis_box = QGroupBox('Analysis')
        analysis_layout = QVBoxLayout(analysis_box)
        analysis_layout.setSpacing(6)
        analysis_layout.addWidget(QLabel('Smoothing'))
        self.smooth_combo = QComboBox()
        for window, label in SMOOTHING_OPTIONS:
            self.smooth_combo.addItem(label, window)
        analysis_layout.addWidget(self.smooth_combo)
        analysis_layout.addWidget(QLabel('Denoise'))
        self.denoise_combo = QComboBox()
        for key, label in DENOISE_OPTIONS:
            self.denoise_combo.addItem(label, key)
        analysis_layout.addWidget(self.denoise_combo)
        self.analysis_combo = QComboBox()
        for key, label in ANALYSIS_OPTIONS:
            self.analysis_combo.addItem(label, key)
        analysis_layout.addWidget(self.analysis_combo)
        self.analysis_button = QPushButton('Open')
        analysis_layout.addWidget(self.analysis_button)
        self.analysis_export_combo = QComboBox()
        self.analysis_export_combo.addItem('Analysis report (CSV)', 'report')
        self.analysis_export_combo.addItem('Publication figure', 'figure')
        analysis_layout.addWidget(self.analysis_export_combo)
        self.export_button = QPushButton('Export')
        analysis_layout.addWidget(self.export_button)
        self.metrics_label = MetricLabel('')
        analysis_layout.addWidget(self.metrics_label)
        column.addWidget(analysis_box)
        column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(host)
        scroll.setMinimumWidth(330)
        scroll.setMaximumWidth(380)
        return scroll

    def _connect_signals(self) -> None:
        self.total_map.mappingRequested.connect(
            lambda key: self._set_mapping('total', key))
        self.total_map.fwhmChanged.connect(lambda key: self._set_mapping('total', key))
        self.total_map.pixelClicked.connect(lambda r, c: self._pick_pixel(r, c, 'total'))
        self.total_map.roiCornerPicked.connect(lambda r, c: self._on_view_corner(r, c, 'total'))
        self.total_map.roiConfirmed.connect(self._confirm_roi_box)
        self.total_map.roiCancelled.connect(self._roi_selection_cancelled)
        self.total_map.lineScanCompleted.connect(lambda a, b, c, d: self._line_scan_drawn(a, b, c, d, 'total'))
        self.roi_map.lineScanCompleted.connect(lambda a, b, c, d: self._line_scan_drawn(a, b, c, d, 'roi'))
        self.roi_map.mappingRequested.connect(lambda key: self._set_mapping('roi', key))
        self.roi_map.fwhmChanged.connect(lambda key: self._set_mapping('roi', key))
        self.roi_map.pixelClicked.connect(lambda r, c: self._pick_pixel(r, c, 'roi'))
        self.roi_map.roiCornerPicked.connect(lambda r, c: self._on_view_corner(r, c, 'roi'))
        self.total_map.activated.connect(lambda: self._set_selected_area('total_map'))
        self.roi_map.activated.connect(lambda: self._set_selected_area('roi_map'))
        self.total_map.measureCompleted.connect(
            lambda a, b, c, d: self._measure_completed(a, b, c, d, 'total'))
        self.roi_map.measureCompleted.connect(
            lambda a, b, c, d: self._measure_completed(a, b, c, d, 'roi'))
        for view, source in ((self.total_map.view, 'total'), (self.roi_map.view, 'roi')):
            view.measureDeleted.connect(lambda i, s=source: self._measure_deleted(i, s))
            view.measureMoved.connect(
                lambda i, r0, c0, r1, c1, s=source: self._measure_moved(i, r0, c0, r1, c1, s))
            view.measureRotated.connect(lambda i, d, s=source: self._measure_rotated(i, d, s))
            view.measureLabelMoved.connect(
                lambda i, dx, dy, s=source: self._measure_label_moved(i, dx, dy, s))
        self.total_spectrum.activated.connect(
            lambda: self._set_selected_area('total_spectrum'))
        self.roi_spectrum.activated.connect(
            lambda: self._set_selected_area('roi_spectrum'))

        self.display_combo.activated.connect(lambda _: self._on_display_mode())
        self.smooth_combo.activated.connect(lambda _: self._on_smoothing())
        self.denoise_combo.activated.connect(lambda _: self._on_denoise())
        self.roi_button.clicked.connect(self._start_roi)
        self.analysis_button.clicked.connect(self._run_analysis)
        self.export_button.clicked.connect(self._run_export)

    def closeEvent(self, event):
        for timer in (self._band_timer, getattr(self, '_scheme_timer', None)):
            if timer is not None:
                timer.stop()
                timer.timeout.disconnect()
        if getattr(self, '_trend_dialog', None) is not None:
            self._trend_dialog.close()
        super().closeEvent(event)

    def prepare_for_update(self) -> None:
        for timer in (self._band_timer, getattr(self, '_scheme_timer', None)):
            if timer is not None:
                timer.stop()
        self.setEnabled(False)

    def _status(self, text: str) -> None:
        self.status_label.setText(text)
    def _band(self) -> tuple[float, float]:
        low, high = self.wl_slider.values()
        low = float(low)
        high = float(high)
        if low >= high:
            high = low + 1.0
        return low, high
    def _working_cube(self) -> np.ndarray:
        if self.denoised_cube is not None:
            return self.denoised_cube
        return self.data.spectral_cube

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, 'Select ODEMIS TIFF', '',
            'TIFF files (*.tif *.tiff *.ome.tiff);;All files (*)')
        if not path:
            return
        try:
            data = read_odemis_tiff(path)
        except OdemisError as error:
            QMessageBox.critical(self, 'Import failed', str(error))
            return
        except Exception as error:
            QMessageBox.critical(self, 'Import failed', f'{type(error).__name__}: {error}')
            return
        self.data = data
        self.denoised_cube = None
        self.denoise_mode = 'off'
        self.roi_points = []
        self._roi_cache = None
        self.selected_pixel = (1, 1)
        self.total_view = 'mapping'
        self.total_mapping = 'intensity'
        self.roi_mapping = 'intensity'
        self.denoise_combo.setCurrentIndex(0)
        self.smooth_combo.setCurrentIndex(0)
        self.smooth_window = 1
        low = int(np.floor(float(data.wavelengths.min())))
        high = int(np.ceil(float(data.wavelengths.max())))
        if high <= low:
            high = low + 1
        self.wl_slider.blockSignals(True)
        self.wl_slider.setRange(low, high)
        self.wl_slider.setValues(low, high)
        self.wl_slider.blockSignals(False)
        self._update_band_preview()
        self.total_range = None
        self.roi_range = None
        self._total_domain = None
        self._roi_domain = None
        self.total_map.view.set_roi(None)
        self.roi_map.view.set_roi(None)
        self.roi_status.setText('ROI: not set')
        self._update_file_info()
        self.total_map.view.clear()
        self.roi_map.view.clear()
        self.roi_spectrum.clear_spectrum()
        self._refresh_all()
        message = (f"Imported {len(data.page_names)} pages, {data.num_wavelengths} bands "
                   f"({data.wavelengths.min():.1f}-{data.wavelengths.max():.1f} nm).")
        if data.warnings:
            message += ' ' + ' '.join(data.warnings)
        message += ' Any previous ROI was cleared.'
        self._status(message)

    def _refresh_all(self) -> None:
        if self.data is None:
            self._show_empty_state()
            return
        self._render_total()
        self._render_point_spectrum()
        self._render_roi()
        self._update_metrics()
    def _update_file_info(self) -> None:
        if self.data is None:
            self.file_name_label.setText('No file loaded')
            self.file_name_label.setToolTip('')
            self.file_detail_label.setText('')
            self.setWindowTitle('CL TIFF Analyser')
            return
        name = self.data.fullpath.name
        folder = str(self.data.fullpath.parent)
        rows, cols, bands = self.data.spectral_cube.shape
        pixel = self.data.pixel_size_um
        pixel_text = f'{pixel:.4g} \u00b5m/px' if pixel > 0 else 'no spatial calibration'
        low = float(self.data.wavelengths.min())
        high = float(self.data.wavelengths.max())
        if self.data.axis_is_wavelength:
            axis_text = f'{low:.1f}-{high:.1f} nm'
        else:
            axis_text = f'channels 0-{bands - 1}'
        elided_name = self.file_name_label.fontMetrics().elidedText(
            name, Qt.TextElideMode.ElideMiddle, 194)
        self.file_name_label.setText(elided_name)
        self.file_name_label.setToolTip(f'{name}\n{folder}')
        detail_text = f'{rows} x {cols}, {bands} bands | {axis_text} | {pixel_text}'
        elided_detail = self.file_detail_label.fontMetrics().elidedText(
            detail_text, Qt.TextElideMode.ElideRight, 324)
        self.file_detail_label.setText(elided_detail)
        self.file_detail_label.setToolTip(detail_text)
        self.setWindowTitle(f'CL TIFF Analyser - {name}')

    def _show_empty_state(self) -> None:
        self.total_map.view.clear(
            'Open a TIFF from File - Import TIFF\n'
            'to see the intensity map here')
        self.total_spectrum.clear_spectrum(
            'Click a pixel on the map to see its spectrum')
        self.roi_map.view.clear(
            'Press Select ROI, drag a box on the\n'
            'main map, then press Enter to confirm')
        self.roi_spectrum.clear_spectrum(
            'Frame an ROI to see its average spectrum')

    def _render_total(self) -> None:
        if self.data is None:
            return
        if self.total_view == 'raw':
            self._render_raw_total()
            return
        mode = self.total_fwhm if is_fwhm_mode(self.total_mapping) else self.total_mapping
        cube = self._working_cube()
        cropped = self._with_cube(self.data, cube)
        result = self._compute_mapping(cropped, mode, self._band())
        if result is None:
            return
        values, info = result
        self._apply_map(self.total_map, values, info, self.total_colormap, mode)
        self.total_map.set_active_mapping(self.total_mapping)
        self.total_map.set_fwhm_method(self.total_fwhm)
    def _band_cumsum(self) -> np.ndarray:
        """Cached running sum so slider moves cost a subtraction, not a rescan."""
        cube = self._working_cube()
        source = id(cube)
        if self._cumsum_source != source:
            self._cumsum_cache = build_band_cumsum(cube)
            self._cumsum_source = source
        return self._cumsum_cache

    def _compute_mapping(self, data, mode: str, band, cumsum=None):
        if mode not in SLOW_MODES:
            if cumsum is None and mode in ('intensity', 'band_ratio'):
                cube = self._working_cube()
                if data.spectral_cube is cube:
                    cumsum = self._band_cumsum()
            return compute_mapping(data, mode, band, smooth_window=self.smooth_window,
                                   cumsum=cumsum)
        import time
        dialog = QProgressDialog('Preparing FWHM fit...', 'Cancel', 0, 100, self)
        dialog.setWindowTitle('FWHM mapping')
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setMinimumDuration(250)
        dialog.setAutoClose(False)
        dialog.setAutoReset(False)
        dialog.setValue(0)
        started = time.perf_counter()
        def progress(done: int, total: int) -> bool:
            dialog.setMaximum(total)
            dialog.setValue(done)
            elapsed = time.perf_counter() - started
            if done > 2:
                remaining = elapsed / done * (total - done)
                text = (f'Fitting {mode}: {done}/{total} rows\n'
                        f'{elapsed:.0f} s elapsed, about {remaining:.0f} s left')
            else:
                text = f'Fitting {mode}: {done}/{total} rows'
            dialog.setLabelText(text)
            QApplication.processEvents()
            return dialog.wasCanceled()
        try:
            return compute_mapping(data, mode, band,
                                   smooth_window=self.smooth_window,
                                   progress=progress)
        except OperationCancelled:
            self._status('FWHM mapping cancelled.')
            return None
        finally:
            dialog.close()
    def _sem_colormap(self) -> str:
        if self.total_colormap != 'visible':
            return self.total_colormap
        self.total_colormap = 'gray'
        self.total_map.set_colormap('gray')
        if self.selected_area == 'total_map':
            self._sync_colour_combos('gray')
        return 'gray'
    def _render_raw_total(self) -> None:
        layer = self.display_combo.currentData()
        view = self.total_map.view
        if layer == 'clband':
            view.set_pick_mode('pixel')
            if len(self.roi_points) == 2:
                cube = self._working_cube()
                bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                      cube.shape[0], cube.shape[1])
                view.set_roi(bounds if bounds.valid else None)
            else:
                view.set_roi(None)
            values = self._working_cube().sum(axis=2, dtype=np.float64)
            low, high = self._band()
            caption = f'Band Intensity ({round(low)}-{round(high)} nm)'
            self._show_scalar(self.total_map, values, self.total_colormap,
                              caption, 'counts')
            return
        if layer in ('survey', 'concurrent', 'composited'):
            view.set_roi(None)
            view.set_marker(None, None)
            view.set_pending_corner(None, None)
            view.set_scan_line(None)
            view.set_measures([])
            view.set_pick_mode('off')
        if layer == 'survey' and self.data.survey_map is not None:
            self._show_scalar(self.total_map, self.data.survey_map,
                              self._sem_colormap(),
                              'SEM Survey (as acquired)', 'counts')
            return
        if layer == 'concurrent' and self.data.concurrent_map is not None:
            self._show_scalar(self.total_map, self.data.concurrent_map,
                              self._sem_colormap(),
                              'SEM Concurrent', 'counts')
            return
        if layer == 'composited' and self.data.preview_image is not None:
            preview = self.data.preview_image
            if preview.ndim == 3:
                self.total_map.view.set_image(preview)
            else:
                self._show_scalar(self.total_map, preview, 'gray',
                                  'Composited Preview', '')
            self.total_map.title_label.setText('Composited Preview')
            return
        self._show_scalar(self.total_map, self._working_cube().sum(axis=2, dtype=np.float64),
                          self.total_colormap, 'Layer not available in this file', 'counts')
    def _render_roi(self, refresh_spectrum: bool = True) -> None:
        self._roi_cache = None
        if self.data is None or len(self.roi_points) != 2:
            hint = ('Import a TIFF, then press Select ROI\n'
                    'and drag a box on the main map') \
                if self.data is None else \
                ('Press Select ROI, drag a box on the\n'
                 'main map, then press Enter to confirm')
            self.roi_map.view.clear(hint)
            self.roi_map.title_label.setText('ROI Mapping')
            self.roi_spectrum.clear_spectrum('Frame an ROI to see its average spectrum')
            return
        cube = self._working_cube()
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              cube.shape[0], cube.shape[1])
        if not bounds.valid:
            self.roi_map.view.clear()
            self.roi_map.title_label.setText('ROI outside image - please reselect')
            return
        sub = crop_cube(cube, bounds)
        cropped = self._with_cube(self.data, sub)
        cropped.wavelengths = self.data.wavelengths
        mode = self.roi_fwhm if is_fwhm_mode(self.roi_mapping) else self.roi_mapping
        cumsum = None
        if mode in ('intensity', 'band_ratio'):
            full = self._band_cumsum()
            cumsum = full[bounds.row_start - 1:bounds.row_end,
                          bounds.col_start - 1:bounds.col_end, :]
        result = self._compute_mapping(cropped, mode, self._band(), cumsum)
        if result is None:
            return
        values, info = result
        self._roi_cache = (values, info, mode)
        self._apply_map(self.roi_map, values, info, self.roi_colormap, mode)
        self.roi_map.set_active_mapping(self.roi_mapping)
        self.roi_map.set_fwhm_method(self.roi_fwhm)
        self.roi_map.view.set_roi(None)
        if refresh_spectrum:
            self._render_roi_spectrum(bounds)
    def _render_roi_spectrum(self, bounds) -> None:
        cube = self._working_cube()
        sub = crop_cube(cube, bounds)
        if sub.size == 0:
            return
        average = sub.mean(axis=(0, 1), dtype=np.float64)
        suffix = ''
        if self.smooth_window > 1:
            suffix += f' | smoothed {self.smooth_window} pt'
        if self.denoise_mode != 'off':
            suffix += ' | denoised'
        if self.roi_selected_pixel is None:
            spectrum = average
            raw = None
            if self.data is not None and (self.smooth_window > 1 or self.denoise_mode != 'off'):
                raw_sub = self.data.spectral_cube[bounds.row_start - 1:bounds.row_end,
                                                  bounds.col_start - 1:bounds.col_end, :]
                raw = (self.data.wavelengths,
                       raw_sub.mean(axis=(0, 1), dtype=np.float64))
            caption = f'ROI Average Spectrum{suffix}'
        else:
            local_row, local_col = self.roi_selected_pixel
            local_row = max(1, min(sub.shape[0], local_row))
            local_col = max(1, min(sub.shape[1], local_col))
            self.roi_selected_pixel = (local_row, local_col)
            spectrum = sub[local_row - 1, local_col - 1, :].astype(np.float64)
            raw = None
            if self.data is not None and (self.smooth_window > 1 or self.denoise_mode != 'off'):
                raw = (self.data.wavelengths,
                       self.data.spectral_cube[bounds.row_start - 1 + local_row - 1,
                                               bounds.col_start - 1 + local_col - 1,
                                               :].astype(np.float64))
            if self.smooth_window > 1:
                spectrum = hann_smooth(spectrum, self.smooth_window)
            caption = f'ROI pixel [{local_row}, {local_col}]{suffix}'
        self.roi_spectrum.set_spectrum(self.data.wavelengths, spectrum, raw,
                                       caption=caption)
    def _render_point_spectrum(self) -> None:
        if self.data is None:
            return
        row, col = self.selected_pixel
        cube = self._working_cube()
        row = max(1, min(cube.shape[0], row))
        col = max(1, min(cube.shape[1], col))
        self.selected_pixel = (row, col)
        spectrum = cube[row - 1, col - 1, :].astype(np.float64)
        raw = None
        if self.smooth_window > 1 or self.denoise_mode != 'off':
            raw = (self.data.wavelengths,
                   self.data.spectral_cube[row - 1, col - 1, :].astype(np.float64))
        if self.smooth_window > 1:
            spectrum = hann_smooth(spectrum, self.smooth_window)
        suffix = ''
        if self.smooth_window > 1:
            suffix += f' | smoothed {self.smooth_window} pt'
        if self.denoise_mode != 'off':
            suffix += ' | denoised'
        self.total_spectrum.set_spectrum(self.data.wavelengths, spectrum, raw,
                                         caption=f'Spectrum at pixel [{row}, {col}]{suffix}')
        self.total_map.view.set_marker(row, col)
    def _with_cube(self, data, cube):
        clone = type(data)(**{**data.__dict__})
        clone.spectral_cube = cube
        return clone
    def _apply_map(self, panel: MapPanel, values: np.ndarray, info, colormap: str,
                   mode: str) -> None:
        if colormap == 'visible' and info.kind == 'peak_wl' and self.data.axis_is_wavelength:
            rgb, counts = visible_rgb(values)
            panel.view.set_image(rgb)
            caption = info.label
            if counts['uv'] or counts['ir']:
                caption += (f" | out of 380-780 nm: {counts['uv']} UV px, "
                            f"{counts['ir']} IR px")
            panel.set_caption(caption)
            self._sync_panel_colormap(panel, 'visible')
            panel.export_payload = {'values': rgb, 'colormap': 'visible',
                                    'caption': caption, 'units': ''}
            return
        resolved = colormap
        if colormap == 'visible':
            resolved = 'turbo' if not self.data.axis_is_wavelength else 'gray'
            self._sync_panel_colormap(panel, resolved)
        self._show_scalar(panel, values, resolved, info.label, info.units)
    def _sync_panel_colormap(self, panel: MapPanel, key: str) -> None:
        panel.set_colormap(key)
        if panel is self.total_map:
            self.total_colormap = key
            selected = self.selected_area == 'total_map'
        elif panel is self.roi_map:
            self.roi_colormap = key
            selected = self.selected_area == 'roi_map'
        else:
            return
        if not selected:
            return
        self._sync_colour_combos(key)
    def _show_scalar(self, panel: MapPanel, values: np.ndarray, colormap: str,
                     caption: str, units: str) -> None:
        finite = values[np.isfinite(values)]
        data_low = float(finite.min()) if finite.size else 0.0
        data_high = float(finite.max()) if finite.size else 1.0
        domain = (data_low, data_high)
        if panel is self.total_map:
            previous = self._total_domain
            self._total_domain = domain
            if previous is None or _domain_changed(previous, domain):
                self.total_range = None
            chosen = self.total_range
        else:
            previous = self._roi_domain
            self._roi_domain = domain
            if previous is None or _domain_changed(previous, domain):
                self.roi_range = None
            chosen = self.roi_range
        if chosen is not None:
            chosen = (max(data_low, min(data_high, chosen[0])),
                      max(data_low, min(data_high, chosen[1])))
            if chosen[1] <= chosen[0]:
                chosen = None
            elif panel is self.total_map:
                self.total_range = chosen
            else:
                self.roi_range = chosen
        low = data_low if chosen is None else chosen[0]
        high = data_high if chosen is None else chosen[1]
        panel.view.set_image(values, colormap, low, high)
        self._push_scale_bar(panel)
        panel.set_caption(caption)
        self._sync_panel_colormap(panel, colormap)
        panel.export_payload = {'values': values, 'colormap': colormap,
                                'caption': caption, 'units': units,
                                'range': (low, high)}
        if panel is self.total_map:
            self._sync_range_slider(self.range_slider, self.range_label,
                                    data_low, data_high, (low, high), colormap, values)
        else:
            self._sync_range_slider(self.roi_range_slider, self.roi_range_label,
                                    data_low, data_high, (low, high), colormap, values)

    def _push_scale_bar(self, panel) -> None:
        from core import export_preset
        preset = export_preset.load()
        bar = dict(preset.get('scale_bar') or {})
        bar['color'] = export_preset.scale_bar_color(preset)
        pixel = self.data.pixel_size_um if self.data is not None else 0.0
        panel.view.set_scale_bar(bar, pixel)

    def _refresh_scale_bars(self) -> None:
        if self.data is None:
            return
        self._push_scale_bar(self.total_map)
        self._push_scale_bar(self.roi_map)

    def _sync_range_slider(self, slider, label, data_low: float,
                           data_high: float, chosen: tuple,
                           colormap: str, values=None) -> None:
        slider.blockSignals(True)
        slider.set_colormap(colormap)
        slider.setRange(data_low, data_high)
        slider.setValues(chosen[0], chosen[1])
        slider.set_histogram(values)
        slider.blockSignals(False)
        usable = data_high > data_low
        label.setVisible(usable)
        slider.setVisible(usable)

    def _on_range_changed(self, low: float, high: float) -> None:
        if self.data is None:
            return
        self.total_range = (float(low), float(high))
        self._render_total()

    def _on_roi_range_changed(self, low: float, high: float) -> None:
        if self.data is None:
            return
        self.roi_range = (float(low), float(high))
        if self._roi_cache is not None:
            values, info, mode = self._roi_cache
            self._apply_map(self.roi_map, values, info, self.roi_colormap, mode)
            return
        self._render_roi()

    def _set_mapping(self, which: str, key: str) -> None:
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        if which == 'total':
            if is_fwhm_mode(key):
                self.total_fwhm = key
                self.total_mapping = key
            else:
                self.total_mapping = key
            self.total_view = 'mapping'
            self._render_total()
        else:
            if len(self.roi_points) != 2:
                QMessageBox.information(
                    self, 'No ROI',
                    'Select an ROI first (Select ROI, then two clicks on the main map).')
                return
            if is_fwhm_mode(key):
                self.roi_fwhm = key
                self.roi_mapping = key
            else:
                self.roi_mapping = key
            self._render_roi()
    def _set_colormap(self, which: str, key: str) -> None:
        if key == 'visible':
            if self.data is not None and not self.data.axis_is_wavelength:
                self._status('Visible colour needs wavelengths; use Turbo instead')
                return
            if which == 'total' and self.total_mapping != 'peak_wl':
                self.total_mapping = 'peak_wl'
                self._status('Visible colour maps Peak WL, so the mapping switched')
            elif which == 'roi' and self.roi_mapping != 'peak_wl':
                self.roi_mapping = 'peak_wl'
                self._status('Visible colour maps Peak WL, so the mapping switched')
        if which == 'total':
            self.total_colormap = key
            if self.total_view == 'mapping':
                self._render_total()
            else:
                self._render_raw_total()
        else:
            self.roi_colormap = key
            self._render_roi()
    def _pick_pixel(self, row: int, col: int, which: str) -> None:
        if self.data is None:
            return
        cube = self._working_cube()
        if which == 'roi':
            if len(self.roi_points) != 2:
                return
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  cube.shape[0], cube.shape[1])
            if not bounds.valid:
                return
            row = max(1, min(bounds.rows, row))
            col = max(1, min(bounds.cols, col))
            self.roi_selected_pixel = (row, col)
            self.roi_map.view.set_marker(row, col)
            self._render_roi_spectrum(bounds)
            global_row = bounds.row_start + row - 1
            global_col = bounds.col_start + col - 1
            self._status(f'ROI pixel [{row}, {col}] -> image [{global_row}, {global_col}]')
            return
        row = max(1, min(cube.shape[0], row))
        col = max(1, min(cube.shape[1], col))
        self.selected_pixel = (row, col)
        self.total_map.view.set_marker(row, col)
        self._render_point_spectrum()
        self._update_metrics()
    def _ensure_mapping_view(self) -> bool:
        changed = self.total_view != 'mapping'
        if self.display_combo.currentData() == 'clband' and self.total_view == 'mapping':
            return True
        index = self.display_combo.findData('clband')
        if index < 0:
            return False
        self.display_combo.blockSignals(True)
        self.display_combo.setCurrentIndex(index)
        self.display_combo.blockSignals(False)
        self.total_view = 'mapping'
        self._render_total()
        self.total_map.view.set_pick_mode('pixel')
        if changed:
            self._refresh_measures()
        return True

    def _start_roi(self) -> None:
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        if self.total_view != 'mapping' and self.display_combo.currentData() != 'clband':
            self.total_view = 'mapping'
            self._render_total()
        self.roi_points = []
        self._ensure_mapping_view()
        self.picking_mode = 'roi'
        self.total_map.view.set_pending_corner(None, None)
        self.total_map.view.clear_pending_roi()
        self.total_map.view.set_pick_mode('roi')
        self.total_map.view.set_roi(None)
        self.roi_map.view.clear()
        self.roi_spectrum.clear_spectrum()
        self.roi_status.setText('ROI: drag a box on the main map, Enter to confirm')
        self._status('Select ROI: drag a box on the main map; drag inside to move, handles to resize, Enter to confirm, Esc to cancel.')
    def _on_view_corner(self, row: int, col: int, which: str = 'total') -> None:
        if self.picking_mode != 'linescan':
            if which == 'total':
                self._roi_corner(row, col)
            return
        if which == 'roi':
            if len(self.roi_points) != 2:
                return
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  self._working_cube().shape[0],
                                  self._working_cube().shape[1])
            if not bounds.valid:
                return
            row = bounds.row_start + row - 1
            col = bounds.col_start + col - 1
        self._line_scan_corner(row, col)
    def _line_scan_corner(self, row: int, col: int) -> None:
        self.line_scan_points.append((row, col))
        if len(self.line_scan_points) > 2:
            self.line_scan_points = self.line_scan_points[-2:]
        if len(self.line_scan_points) == 1:
            self.total_map.view.set_pending_corner(row, col)
            self.total_map.view.set_scan_line((row, col))
            self.roi_map.view.set_scan_line(self._to_roi_point(row, col))
            self._status('Line scan: start (' + str(row) + ', ' + str(col) + '). Click the end point.')
            return
        self._finish_line_scan()

    def _line_scan_drawn(self, row0: int, col0: int, row1: int, col1: int,
                         which: str = 'total') -> None:
        if self.picking_mode != 'linescan':
            return
        if which == 'roi':
            if len(self.roi_points) != 2:
                return
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  self._working_cube().shape[0],
                                  self._working_cube().shape[1])
            if not bounds.valid:
                return
            row0 = bounds.row_start + row0 - 1
            col0 = bounds.col_start + col0 - 1
            row1 = bounds.row_start + row1 - 1
            col1 = bounds.col_start + col1 - 1
        self.line_scan_points = [(int(row0), int(col0)), (int(row1), int(col1))]
        self._finish_line_scan()

    def _finish_line_scan(self) -> None:
        self.picking_mode = 'pixel'
        self.total_map.view.set_pick_mode('pixel')
        self.roi_map.view.set_pick_mode('pixel')
        self.total_map.view.set_pending_corner(None, None)
        start, end = self.line_scan_points
        self.line_scan_points = []
        self.total_map.view.set_scan_line(start, end)
        self.roi_map.view.set_scan_line(self._to_roi_point(*start),
                                        self._to_roi_point(*end))
        try:
            profile = line_scan_profile(self.data, start, end, samples=200)
        except Exception as error:
            QMessageBox.warning(self, 'Line scan failed', str(error))
            return
        self._status('Line scan ' + str(start) + ' -> ' + str(end) +
                     ': length ' + format(profile['length'], '.1f') + ' nm')
        LineScanDialog(profile, self).exec()
    def _to_roi_point(self, row: int, col: int):
        if len(self.roi_points) != 2:
            return None
        cube = self._working_cube()
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              cube.shape[0], cube.shape[1])
        if not bounds.valid:
            return None
        if not (bounds.row_start <= row <= bounds.row_end and
                bounds.col_start <= col <= bounds.col_end):
            return None
        return (row - bounds.row_start + 1, col - bounds.col_start + 1)
    def _roi_corner(self, row: int, col: int) -> None:
        self.roi_points.append((row, col))
        if len(self.roi_points) > 2:
            self.roi_points = self.roi_points[-2:]
        if len(self.roi_points) == 1:
            self.total_map.view.set_pending_corner(row, col)
            self.roi_status.setText(f'ROI: first corner ({row}, {col}) - click the opposite corner')
            self._status(f'First corner ({row}, {col}). Click the opposite corner.')
            return
        self.picking_mode = 'pixel'
        self.total_map.view.set_pick_mode('pixel')
        self.total_map.view.set_pending_corner(None, None)
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              self._working_cube().shape[0], self._working_cube().shape[1])
        if not bounds.valid:
            self.roi_status.setText('ROI: invalid, please reselect')
            return
        self.roi_selected_pixel = None
        self.roi_map.view.set_marker(None, None)
        self.roi_status.setText(f'ROI: {bounds.rows} x {bounds.cols} px')
        self.total_map.view.set_roi(bounds)
        self._render_roi()
        self._status(f'ROI set: {bounds.rows} x {bounds.cols} pixels.')

    def _confirm_roi_box(self, row0: int, col0: int, row1: int, col1: int) -> None:
        if self.data is None:
            return
        self.roi_points = [(int(row0), int(col0)), (int(row1), int(col1))]
        self.picking_mode = 'pixel'
        self.total_map.view.set_pending_corner(None, None)
        self.total_map.view.clear_pending_roi()
        self.total_map.view.set_pick_mode('pixel')
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              self._working_cube().shape[0], self._working_cube().shape[1])
        if not bounds.valid:
            self.roi_status.setText('ROI: invalid, please reselect')
            return
        self.roi_selected_pixel = None
        self.roi_map.view.set_marker(None, None)
        self.roi_status.setText(f'ROI: {bounds.rows} x {bounds.cols} px')
        self.total_map.view.set_roi(bounds)
        self._render_roi()
        self._status(f'ROI set: {bounds.rows} x {bounds.cols} pixels.')

    def _roi_selection_cancelled(self) -> None:
        if self.picking_mode != 'roi':
            return
        self.roi_status.setText('ROI: drag a box on the main map, Enter to confirm')
        self._status('ROI selection cancelled. Drag a box again, or press Select ROI to restart.')

    def _on_display_mode(self) -> None:
        if self.data is None:
            return
        self.total_view = 'raw'
        self._render_raw_total()
    def _on_smoothing(self) -> None:
        window = self.smooth_combo.currentData()
        self.smooth_window = int(window) if window else 1
        if self.data is None:
            return
        self._refresh_all()
        self._update_band_preview()
        self._status('Smoothing off' if self.smooth_window <= 1 else
                     f'Smoothing {self.smooth_window} pt applied to displayed spectra '
                     f'and to FWHM/R2 fits')
    def _on_denoise(self) -> None:
        mode = self.denoise_combo.currentData()
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        if mode == 'off':
            self.denoised_cube = None
            self.denoise_mode = 'off'
            self._refresh_all()
            self._update_band_preview()
            self._status('Denoise off')
            return
        self._status('Denoising...')
        QApplication_process = None
        try:
            from PyQt6.QtWidgets import QApplication
            QApplication.processEvents()
            cube, label, explained = apply_denoise(self.data.spectral_cube, mode)
        except Exception as error:
            QMessageBox.critical(self, 'Denoise failed', str(error))
            return
        stats = denoise_statistics(self.data.spectral_cube, cube)
        self.denoised_cube = cube
        self.denoise_mode = mode
        self._refresh_all()
        self._update_band_preview()
        self._status(
            f'Denoise {label}: mean change {stats["mean_delta"]:.2f} counts, '
            f'max {stats["max_delta"]:.0f}, {stats["changed_pct"]:.1f}% of samples altered')
    def _on_band_slider(self, low: float, high: float) -> None:
        if self.data is None:
            return
        if not self._band_timer.isActive():
            self._band_timer.start()

    def _update_band_preview(self) -> None:
        if self.data is None:
            return
        cube = self._working_cube()
        spectrum = cube.mean(axis=(0, 1), dtype=np.float64)
        if self.smooth_window > 1:
            spectrum = hann_smooth(spectrum, self.smooth_window)
        self.wl_slider.set_spectrum(self.data.wavelengths, spectrum)
    def _refresh_band_maps(self) -> None:
        if self.data is None:
            return
        if is_band_dependent(self.total_mapping) or self.total_view == 'raw':
            if self.total_view == 'mapping' and is_band_dependent(self.total_mapping):
                self._render_total()
            elif self.total_view == 'raw' and self.display_combo.currentData() == 'clband':
                self._render_raw_total()
        if len(self.roi_points) == 2 and is_band_dependent(self.roi_mapping):
            self._render_roi(refresh_spectrum=False)
    def _update_metrics(self) -> None:
        if self.data is None:
            return
        row, col = self.selected_pixel
        cube = self._working_cube()
        row = max(1, min(cube.shape[0], row))
        col = max(1, min(cube.shape[1], col))
        spectrum = cube[row - 1, col - 1, :].astype(np.float64)
        fit = fit_multi_peak(self.data.wavelengths, spectrum, 'gaussian', 4)
        if fit.valid and fit.peaks:
            main = max(fit.peaks, key=lambda p: p.amplitude)
            text = (f'pixel [{row}, {col}]  '
                    f'peak {main.centre:.1f} nm  FWHM {main.fwhm:.1f} nm  '
                    f'R2 {fit.rsquare:.3f}')
        else:
            peak = float(self.data.wavelengths[int(np.argmax(spectrum))])
            text = f'pixel [{row}, {col}]  raw peak {peak:.1f} nm  (fit failed)'
        self.metrics_label.setText(text)

    def _edit_export_preset(self) -> None:
        from core import export_preset
        from .export_preset_dialog import ExportPresetDialog
        sample = None
        payload = getattr(self.total_map, 'export_payload', None)
        if payload is not None and self.data is not None:
            sample = dict(payload)
            sample['pixel_um'] = self.data.pixel_size_um
        dialog = ExportPresetDialog(export_preset.load(), self, sample)
        if dialog.exec():
            export_preset.save(dialog.preset())
            self._refresh_scale_bars()
            self._status('Export image settings saved')

    def _reset_export_preset(self) -> None:
        from core import export_preset
        export_preset.save(export_preset.defaults())
        self._status('Image preset reset to defaults')

    def _export_selected(self, fmt: str) -> None:
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        area = self.selected_area
        if area in ('total_map', 'roi_map'):
            which = 'total' if area == 'total_map' else 'roi'
            if fmt == 'image':
                self._export(which, 'imagedata')
            elif fmt == 'ome':
                self._export(which, 'odemistiff')
            else:
                QMessageBox.information(
                    self, 'Not available',
                    'CSV applies to a spectrum. Click a spectrum panel first.')
            return
        which = 'total' if area == 'total_spectrum' else 'roi'
        if fmt == 'image':
            self._export_spectrum(which, 'image')
        elif fmt == 'data':
            self._export_spectrum(which, 'excel')
        else:
            QMessageBox.information(
                self, 'Not available',
                'OME-TIFF applies to a map. Click a map panel first.')

    def _export(self, which: str, key: str) -> None:
        if self.data is None:
            return
        if key == 'imagedata':
            self._export_image(self.total_map if which == 'total' else self.roi_map,
                               which)
            return
        cube = self._working_cube()
        bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                              cube.shape[0], cube.shape[1]) if len(self.roi_points) == 2 \
            else clamp_bounds((1, 1), (cube.shape[0], cube.shape[1]),
                              cube.shape[0], cube.shape[1])
        if key == 'odemistiff':
            from .export_dialog import OmeExportDialog
            has_roi = bool(len(self.roi_points) == 2 and bounds.valid)
            roi_shape = (bounds.rows, bounds.cols, cube.shape[2]) if has_roi \
                else (cube.shape[0], cube.shape[1], cube.shape[2])
            dialog = OmeExportDialog(
                (cube.shape[0], cube.shape[1], cube.shape[2]),
                roi_shape, has_roi, self.data.survey_map is not None, self)
            if not dialog.exec():
                return
            choice = dialog.choice
            if choice == 'full':
                default = self.data.fullpath.with_name(
                    f'{self.data.fullpath.stem}_export.ome.tiff')
            else:
                default = self.data.fullpath.with_name(
                    f'{self.data.fullpath.stem}_roi_{bounds.rows}x{bounds.cols}.ome.tiff')
            path, _ = QFileDialog.getSaveFileName(
                self, 'Export as OME-TIFF', str(default), 'TIFF files (*.tif *.tiff)')
            if not path:
                return
            try:
                if choice == 'full':
                    summary = write_full_odemis_tiff(
                        path, cube, self.data.wavelengths,
                        survey=self.data.survey_map,
                        concurrent=self.data.concurrent_map,
                        preview=self.data.preview_image,
                        pixel_size_um=self.data.pixel_size_um,
                        acquisition_date=self.data.acquisition_date,
                        instrument_xml=self.data.instrument_xml,
                        extra_settings=self.data.extra_settings,
                        geometry=self.data.layer_geometry)
                    note = 'Full acquisition, every layer.'
                else:
                    masked = np.zeros_like(cube)
                    masked[bounds.row_start - 1:bounds.row_end,
                           bounds.col_start - 1:bounds.col_end, :] = \
                        cube[bounds.row_start - 1:bounds.row_end,
                             bounds.col_start - 1:bounds.col_end, :]
                    summary = write_full_odemis_tiff(
                        path, masked, self.data.wavelengths,
                        survey=self.data.survey_map,
                        concurrent=self.data.concurrent_map,
                        preview=self.data.preview_image,
                        pixel_size_um=self.data.pixel_size_um,
                        acquisition_date=self.data.acquisition_date,
                        instrument_xml=self.data.instrument_xml,
                        extra_settings=self.data.extra_settings,
                        geometry=self.data.layer_geometry)
                    note = ('SEM layers complete, spectrum zeroed outside the ROI. '
                            'renders it with the geometry of the source file.')
            except Exception as error:
                QMessageBox.critical(self, 'Export failed', str(error))
                return
            QMessageBox.information(
                self, 'Saved',
                f'{summary.pages} pages, '
                f'{summary.size_bytes / 1024 / 1024:.2f} MB\n{path}\n\n' + note)
            self._status(f'OME-TIFF saved: {path}')
            return
    def _export_image(self, panel: MapPanel, which: str) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, 'Export image',
            str(self.data.fullpath.with_name(f'{which}_map.png')),
            'PNG (*.png);;TIFF (*.tif);;PDF (*.pdf)')
        if not path:
            return
        payload = getattr(panel, 'export_payload', None)
        if payload is None:
            if panel.view._pixmap is not None:
                panel.view._pixmap.save(path)
                self._status(f'Image saved: {path}')
            return
        if self.selected_area == 'roi_map':
            rulers = self._roi_local_measures()
        else:
            rulers = list(self.measures)
        try:
            self._render_map_figure(payload, path, rulers)
        except Exception as error:
            QMessageBox.critical(self, 'Export failed', str(error))
            return
        self._status(f'Image saved: {path}')
    def _draw_rulers(self, axes, rulers: list, preset: dict,
                     shape: tuple, foreground: str,
                     pixel_um: float = 0.0) -> None:
        style = preset.get('ruler') or {}
        if not style.get('enabled', True) or not rulers:
            return
        from core.export_preset import ruler_color
        colour = ruler_color(preset)
        family = (preset.get('font_family') or None)
        size = int(style.get('font_size', 9))
        width = float(style.get('line_width', 1.8))
        weight = 'bold' if preset.get('bold') else 'normal'
        rows, cols = shape
        step = float(pixel_um) if pixel_um and pixel_um > 0 else 1.0
        font_backdrop = '#ffffff' if str(foreground).lower() != '#ffffff' else '#0f141b'
        for item in rulers:
            (r0, c0), (r1, c1) = item['start'], item['end']
            if not all(1 <= r <= rows and 1 <= c <= cols
                       for r, c in ((r0, c0), (r1, c1))):
                continue
            line = colour
            x0, y0 = (c0 - 0.5) * step, (r0 - 0.5) * step
            x1, y1 = (c1 - 0.5) * step, (r1 - 0.5) * step
            axes.plot([x0, x1], [y0, y1], color=line, linewidth=width,
                      solid_capstyle='round', zorder=15)
            for x, y in ((x0, y0), (x1, y1)):
                axes.plot([x], [y], marker='o', markersize=width * 2.2,
                          markerfacecolor=line, markeredgecolor=line, zorder=16)
            label = item.get('label') or ''
            shift = item.get('label_offset') or (2.0, -1.5)
            if label:
                label_x = (x0 + x1) / 2 + shift[0] * step
                label_y = (y0 + y1) / 2 + shift[1] * step
                x_lo, x_hi = sorted(axes.get_xlim())
                y_lo, y_hi = sorted(axes.get_ylim())
                pad_x = (x_hi - x_lo) * 0.04
                pad_y = (y_hi - y_lo) * 0.06
                label_x = max(x_lo + pad_x, min(x_hi - pad_x, label_x))
                label_y = max(y_lo + pad_y, min(y_hi - pad_y, label_y))
                axes.text(label_x, label_y, label,
                          color=line, fontsize=size, fontweight=weight,
                          fontfamily=family, ha='center', va='bottom',
                          rotation=float(item.get('label_rotation', 0) or 0),
                          zorder=17,
                          bbox=(dict(boxstyle='round,pad=0.25',
                                     facecolor=font_backdrop, edgecolor='none',
                                     alpha=0.75)
                                if style.get('backdrop', True) else None))

    def _render_map_figure(self, payload: dict, path: str,
                           rulers: list | None = None) -> None:
        import matplotlib
        matplotlib.use('Agg')
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure
        values = np.asarray(payload['values'])
        caption = payload.get('caption') or ''
        units = payload.get('units') or ''
        colormap = payload.get('colormap') or 'viridis'
        from core import export_preset
        preset = export_preset.load()
        background = export_preset.resolve_background(preset)
        foreground = export_preset.resolve_foreground(preset)
        family = preset.get('font_family') or None
        weight = 'bold' if preset.get('bold') else 'normal'
        font_size = preset.get('font_size', 10)
        dpi = preset.get('dpi', 300)
        face = 'none' if background == 'none' else background
        pixel = self.data.pixel_size_um if self.data else 0.0
        fig = Figure(figsize=(6.6, 5.8), dpi=dpi)
        FigureCanvasAgg(fig)
        fig.set_facecolor(face)
        ax = fig.add_subplot(111)
        if values.ndim == 3 and values.shape[2] == 3:
            rows, cols = values.shape[:2]
            extent = [0, cols * pixel, rows * pixel, 0]
            ax.imshow(np.clip(values, 0, 255).astype(np.uint8), extent=extent)
        else:
            rows, cols = values.shape[:2]
            extent = [0, cols * pixel, rows * pixel, 0]
            cmap_name = 'viridis' if colormap == 'parula' else colormap
            try:
                from matplotlib import colormaps
                cmap = colormaps[cmap_name]
            except KeyError:
                cmap = colormaps['viridis']
            shown = np.asarray(values, dtype=float)
            if not np.isfinite(shown).all():
                shown = np.nan_to_num(shown, nan=0.0, posinf=0.0, neginf=0.0)
            limits = payload.get('range')
            image = ax.imshow(shown, cmap=cmap, extent=extent,
                              interpolation='nearest',
                              vmin=(limits[0] if limits else None),
                              vmax=(limits[1] if limits else None))
            bar = fig.colorbar(image, ax=ax, fraction=0.046, pad=0.03)
            bar.set_label(units or 'Intensity', fontsize=font_size,
                          fontweight=weight, color=foreground,
                          family=family or None)
            bar.ax.tick_params(labelsize=max(4, font_size - 1),
                               colors=foreground)
            for label in bar.ax.get_yticklabels():
                label.set_fontweight(weight)
                label.set_color(foreground)
                if family:
                    label.set_fontfamily(family)
            for axis in (bar.ax.xaxis, bar.ax.yaxis):
                offset = axis.get_offset_text()
                if offset is not None:
                    offset.set_color(foreground)
                    offset.set_fontsize(max(4, font_size - 1))
                    offset.set_fontweight(weight)
                    if family:
                        offset.set_fontfamily(family)
            bar.outline.set_edgecolor(foreground)
        ax.set_facecolor(face)
        ax.set_xlabel('x (\u00b5m)', fontsize=font_size, fontweight=weight,
                      color=foreground, family=family or None)
        ax.set_ylabel('y (\u00b5m)', fontsize=font_size, fontweight=weight,
                      color=foreground, family=family or None)
        ax.set_title(caption or 'Mapping', fontsize=font_size + 1,
                     fontweight=weight, color=foreground, family=family or None)
        ax.tick_params(labelsize=max(4, font_size - 1), colors=foreground)
        for axis in (ax.xaxis, ax.yaxis):
            offset = axis.get_offset_text()
            if offset is not None:
                offset.set_color(foreground)
                offset.set_fontsize(max(4, font_size - 1))
                offset.set_fontweight(weight)
                if family:
                    offset.set_fontfamily(family)
        for label in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
            label.set_fontweight(weight)
            if family:
                label.set_fontfamily(family)
        for spine in ax.spines.values():
            spine.set_color(foreground)
        if preset.get('grid'):
            ax.grid(True, color=foreground, alpha=0.55, linewidth=0.6,
                    zorder=5)
            ax.set_axisbelow(False)
        else:
            ax.grid(False)
            ax.set_axisbelow(True)
        bar_preset = dict(preset)
        bar_preset['scale_bar'] = dict(preset.get('scale_bar') or {},
                                       color=export_preset.scale_bar_color(preset))
        export_preset.draw_scale_bar(ax, bar_preset, extent[1] - extent[0])
        self._draw_rulers(ax, rulers or [], preset, (rows, cols), foreground,
                          pixel)
        fig.tight_layout()
        fig.savefig(path, dpi=dpi, facecolor=face, bbox_inches='tight',
                    transparent=(background == 'none'))
    def _export_spectrum(self, which: str, key: str) -> None:
        if self.data is None:
            return
        panel = self.total_spectrum if which == 'total' else self.roi_spectrum
        if key == 'image':
            from .spectrum_export import SpectrumExportDialog, labels_from_axes
            plot = panel.export_plot()
            if plot is None:
                return
            labels = labels_from_axes(panel.canvas.axes) if panel.fit_mode else []
            SpectrumExportDialog(self, plot, labels,
                                 filename=f'{which}_spectrum.png').exec()
            return
        path, _ = QFileDialog.getSaveFileName(
            self, 'Export spectrum',
            str(self.data.fullpath.with_name(f'{which}_spectrum.csv')),
            'CSV (*.csv)')
        if not path:
            return
        wavelengths = panel._wavelengths
        intensities = panel._intensities
        if wavelengths is None:
            return
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('wavelength_nm,intensity\n')
            for x, y in zip(wavelengths, intensities):
                handle.write(f'{x:.4f},{y:.6f}\n')
        self._status(f'Spectrum saved: {path}')

    def _run_analysis(self) -> None:
        key = self.analysis_combo.currentData()
        if key == 'trend':
            if self._trend_dialog is None:
                self._trend_dialog = TrendDialog(self)
            self._trend_dialog.show()
            self._trend_dialog.raise_()
            self._trend_dialog.activateWindow()
            return
        if key == 'roiaverage':
            if len(self.roi_points) != 2:
                QMessageBox.information(self, 'No ROI', 'Select an ROI first.')
                return
            cube = self._working_cube()
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  cube.shape[0], cube.shape[1])
            if not bounds.valid:
                QMessageBox.warning(self, 'Invalid ROI', 'The ROI lies outside the image.')
                return
            sub = crop_cube(cube, bounds).astype(np.float64)
            mean_spectrum = sub.mean(axis=(0, 1))
            min_spectrum = sub.min(axis=(0, 1))
            max_spectrum = sub.max(axis=(0, 1))
            RoiAverageDialog(self.data.wavelengths, mean_spectrum,
                             min_spectrum, max_spectrum, bounds,
                             self.data.axis_label, self).exec()
            return
            cube = self._working_cube()
            bounds = clamp_bounds(self.roi_points[0], self.roi_points[1],
                                  cube.shape[0], cube.shape[1])
            sub = crop_cube(cube, bounds).astype(np.float64)
            mean_spectrum = sub.mean(axis=(0, 1))
            fit = fit_multi_peak(self.data.wavelengths, mean_spectrum, 'gaussian', 4)
            lines = [f'ROI {bounds.rows} x {bounds.cols} px',
                     f'Bands: {self.data.num_wavelengths}',
                     f'Axis: {self.data.wavelengths.min():.2f} - '
                     f'{self.data.wavelengths.max():.2f} nm']
            if fit.valid:
                lines.append(f'Fit: {len(fit.peaks)} peaks, R2 {fit.rsquare:.4f}')
                for index, peak in enumerate(fit.peaks):
                    lines.append(f'  P{index + 1}: {peak.centre:.1f} nm, '
                                 f'FWHM {peak.fwhm:.1f} nm, amp {peak.amplitude:.0f}')
            else:
                lines.append('Fit failed for this spectrum.')
            QMessageBox.information(self, 'ROI average spectrum', '\n'.join(lines))
            return
        if key == 'linescan':
            if self.data is None:
                QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
                return
            self._ensure_mapping_view()
            self.picking_mode = 'linescan'
            self.line_scan_points = []
            self.total_map.view.set_scan_line(None)
            self.roi_map.view.set_scan_line(None)
            self.total_map.view.set_pick_mode('linescan')
            self.roi_map.view.set_pick_mode('linescan')
            self.total_map.view.set_pending_corner(None, None)
            self.roi_status.setText('Line scan: drag a line on either map (arrow = direction)')
            self._status('Line scan: drag from the start point to the end point (the arrow shows the direction).')
    def _run_export(self) -> None:
        key = self.analysis_export_combo.currentData()
        if self.data is None:
            QMessageBox.information(self, 'No data', 'Import a TIFF file first.')
            return
        if key == 'report':
            path, _ = QFileDialog.getSaveFileName(
                self, 'Save analysis report',
                str(self.data.fullpath.with_name('analysis_report.csv')),
                'CSV (*.csv)')
            if not path:
                return
            wavelengths = self.data.wavelengths
            cube = self._working_cube()
            row, col = self.selected_pixel
            spectrum = cube[row - 1, col - 1, :].astype(np.float64)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('# CL TIFF Analyser report\n')
                handle.write(f'# source,{self.data.fullpath}\n')
                handle.write(f'# axis,{self.data.axis_label}\n')
                handle.write(f'# bands,{self.data.num_wavelengths}\n')
                handle.write(f'# pixel_size_um,{self.data.pixel_size_um}\n')
                handle.write('wavelength_nm,intensity\n')
                for x, y in zip(wavelengths, spectrum):
                    handle.write(f'{x:.4f},{y:.6f}\n')
            self._status(f'Report saved: {path}')
            return
        from .spectrum_export import SpectrumExportDialog, labels_from_axes
        panel = self.total_spectrum
        plot = panel.export_plot()
        if plot is None:
            return
        labels = labels_from_axes(panel.canvas.axes) if panel.fit_mode else []
        SpectrumExportDialog(self, plot, labels, filename='figure.png').exec()
