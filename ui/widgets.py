from __future__ import annotations
import numpy as np
from PyQt6.QtCore import QPointF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QImage, QMouseEvent, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib import colormaps
from matplotlib.figure import Figure
from .theme import plot_background

_LUT_CACHE: dict[str, np.ndarray] = {}

def _colormap_lut(colormap: str) -> np.ndarray:
    cached = _LUT_CACHE.get(colormap)
    if cached is not None:
        return cached
    key = 'viridis' if colormap == 'parula' else colormap
    try:
        cmap = colormaps[key]
    except KeyError:
        cmap = colormaps['gray']
    lut = (np.asarray(cmap(np.linspace(0.0, 1.0, 256)))[:, :3] * 255.0).astype(np.uint8)
    _LUT_CACHE[colormap] = lut
    return lut

def render_scalar(values: np.ndarray, colormap: str = 'gray') -> np.ndarray:
    data = np.asarray(values, dtype=float)
    if not np.isfinite(data).all():
        data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
    low = float(data.min())
    high = float(data.max())
    if high > low:
        scaled = (data - low) * (255.0 / (high - low))
    else:
        scaled = np.zeros_like(data)
    indices = np.clip(scaled, 0.0, 255.0).astype(np.uint8)
    return _colormap_lut(colormap)[indices]

def _short(value: float) -> str:
    magnitude = abs(value)
    if magnitude >= 1e6:
        return f'{value / 1e6:.2f}M'
    if magnitude >= 1e3:
        return f'{value / 1e3:.1f}k'
    if magnitude >= 100:
        return f'{value:.0f}'
    if magnitude >= 1:
        return f'{value:.2f}'
    return f'{value:.3g}'

class ImageView(QWidget):
    pixelClicked = pyqtSignal(int, int)
    roiCornerPicked = pyqtSignal(int, int)
    measurePicked = pyqtSignal(int, int)
    measureCompleted = pyqtSignal(int, int, int, int)
    activated = pyqtSignal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._shape = (0, 0)
        self._marker = None
        self._roi = None
        self._pending_corner = None
        self._pick_mode = 'pixel'
        self._origin = QPointF(0, 0)
        self._scale = 1.0
        self._vmin = 0.0
        self._vmax = 1.0
        self._colormap = 'gray'
        self._show_bar = True
        self._scan_line = None
        self._measures: list = []
        self._drag_start = None
        self._drag_current = None
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setMinimumSize(220, 180)
        self._label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)
    def set_pick_mode(self, mode: str) -> None:
        self._pick_mode = mode

    def set_colour_bar_visible(self, on: bool) -> None:
        self._show_bar = on
    def clear(self, placeholder: str = '') -> None:
        self._pixmap = None
        self._shape = (0, 0)
        self._marker = None
        self._roi = None
        self._pending_corner = None
        self._scan_line = None
        self._measures = []
        self._drag_start = None
        self._drag_current = None
        self._label.clear()
        if placeholder:
            self._label.setText(placeholder)
            self._label.setStyleSheet(
                'color: palette(mid); font-size: 11pt; padding: 20px;')
    def set_roi(self, bounds) -> None:
        if bounds is None:
            self._roi = None
        elif hasattr(bounds, 'row_start'):
            self._roi = ((bounds.row_start, bounds.col_start),
                         (bounds.row_end, bounds.col_end))
        else:
            self._roi = ((bounds[0], bounds[1]), (bounds[2], bounds[3]))
        self._redraw()
    def set_pending_corner(self, row: int | None, col: int | None) -> None:
        self._pending_corner = None if row is None else (row, col)
        self._redraw()
    def set_scan_line(self, start=None, end=None) -> None:
        if start is None:
            self._scan_line = None
        elif end is None:
            self._scan_line = (start, start)
        else:
            self._scan_line = (start, end)
        self._redraw()
    def set_marker(self, row: int | None, col: int | None) -> None:
        self._marker = None if row is None else (row, col)
        self._redraw()

    def set_measures(self, items) -> None:
        self._measures = list(items)
        self._redraw()

    def set_measure(self, start=None, end=None, label: str = '') -> None:
        if start is None:
            self._measures = []
        elif end is None:
            self._measures = [{'start': start, 'end': start, 'label': '', 'color': '#06d6a0'}]
        else:
            self._measures = [{'start': start, 'end': end, 'label': label, 'color': '#06d6a0'}]
        self._redraw()
    def image_shape(self) -> tuple[int, int]:
        return self._shape
    def set_image(self, array: np.ndarray, colormap: str = 'gray') -> None:
        data = np.asarray(array)
        if data.ndim == 3 and data.shape[2] == 3:
            rgb = np.clip(data, 0, 255).astype(np.uint8)
            self._show_bar = False
        elif data.ndim == 2:
            rgb = render_scalar(data, colormap)
            finite = data[np.isfinite(data)]
            if finite.size:
                self._vmin = float(finite.min())
                self._vmax = float(finite.max())
            self._colormap = colormap
            self._show_bar = True
        else:
            return
        height, width = rgb.shape[:2]
        self._shape = (height, width)
        rgb = np.ascontiguousarray(rgb)
        image = QImage(rgb.data, width, height, 3 * width,
                       QImage.Format.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(image)
        self._redraw()
    def _redraw(self) -> None:
        if self._pixmap is None:
            return
        label_size = self._label.size()
        if label_size.width() < 4 or label_size.height() < 4:
            return
        bar_width = 58 if self._show_bar else 0
        usable = label_size
        if bar_width:
            usable = QSize(max(4, label_size.width() - bar_width),
                           label_size.height())
        scaled = self._pixmap.scaled(usable,
                                     Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        self._scale = scaled.width() / max(1, self._pixmap.width())
        self._origin = QPointF((usable.width() - scaled.width()) / 2.0,
                               (usable.height() - scaled.height()) / 2.0)
        canvas = QPixmap(label_size)
        canvas.fill(QColor(plot_background()))
        painter = QPainter(canvas)
        painter.drawPixmap(int(self._origin.x()), int(self._origin.y()), scaled)
        sx = scaled.width() / max(1, self._shape[1])
        sy = scaled.height() / max(1, self._shape[0])
        def to_screen(row: float, col: float) -> QPointF:
            return QPointF(self._origin.x() + (col - 0.5) * sx,
                           self._origin.y() + (row - 0.5) * sy)
        if self._roi is not None:
            (r0, c0), (r1, c1) = self._roi
            top_left = to_screen(min(r0, r1), min(c0, c1))
            bottom_right = to_screen(max(r0, r1) + 1, max(c0, c1) + 1)
            pen = QPen(QColor('#ffd166'))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(int(top_left.x()), int(top_left.y()),
                             int(bottom_right.x() - top_left.x()),
                             int(bottom_right.y() - top_left.y()))
        if self._pending_corner is not None:
            row, col = self._pending_corner
            centre = to_screen(row, col)
            pen = QPen(QColor('#8be9fd'))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawEllipse(int(centre.x() - 5), int(centre.y() - 5), 10, 10)
        if self._scan_line is not None:
            start, end = self._scan_line
            p0 = to_screen(start[0], start[1])
            p1 = to_screen(end[0], end[1])
            if start != end:
                pen = QPen(QColor('#8be9fd'))
                pen.setWidth(2)
                pen.setStyle(Qt.PenStyle.SolidLine)
                painter.setPen(pen)
                painter.drawLine(int(p0.x()), int(p0.y()), int(p1.x()), int(p1.y()))
            pen = QPen(QColor('#8be9fd'))
            pen.setWidth(2)
            painter.setPen(pen)
            for point in {start, end}:
                centre = to_screen(point[0], point[1])
                painter.drawEllipse(int(centre.x() - 5), int(centre.y() - 5), 10, 10)
        def draw_measure(start, end, label, colour, alpha=255):
            p0 = to_screen(start[0], start[1])
            p1 = to_screen(end[0], end[1])
            colour.setAlpha(alpha)
            pen = QPen(colour)
            pen.setWidth(2)
            painter.setPen(pen)
            if start != end:
                painter.drawLine(int(p0.x()), int(p0.y()), int(p1.x()), int(p1.y()))
            for point in {start, end}:
                centre = to_screen(point[0], point[1])
                painter.drawEllipse(int(centre.x() - 4), int(centre.y() - 4), 8, 8)
            if label and start != end:
                mid = QPointF((p0.x() + p1.x()) / 2, (p0.y() + p1.y()) / 2)
                painter.setPen(QPen(colour))
                painter.drawText(QPointF(mid.x() + 6, mid.y() - 6), label)

        for item in self._measures:
            draw_measure(item['start'], item['end'], item.get('label', ''),
                         QColor(item.get('color', '#06d6a0')))
        if self._drag_start is not None and self._drag_current is not None:
            draw_measure(self._drag_start, self._drag_current, 'dragging...',
                         QColor('#06d6a0'), 160)
        if self._marker is not None:
            row, col = self._marker
            centre = to_screen(row, col)
            pen = QPen(QColor('#ff5c5c'))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawRect(int(centre.x() - sx / 2), int(centre.y() - sy / 2),
                             max(3, int(sx)), max(3, int(sy)))
        if self._show_bar and scaled.height() > 30:
            bar_x = int(self._origin.x() + scaled.width() + 12)
            bar_top = int(self._origin.y())
            bar_height = int(scaled.height())
            bar_w = 14
            gradient = self._bar_brush(bar_w, bar_height)
            painter.fillRect(bar_x, bar_top, bar_w, bar_height, gradient)
            pen = QPen(QColor('#3a4a5c'))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawRect(bar_x, bar_top, bar_w, bar_height)
            painter.setPen(QColor('#aab8c8'))
            painter.drawText(bar_x + bar_w + 4, bar_top + 9,
                             _short(self._vmax))
            painter.drawText(bar_x + bar_w + 4, bar_top + bar_height,
                             _short(self._vmin))
        painter.end()
        self._label.setPixmap(canvas)
    def _bar_brush(self, width: int, height: int):
        from matplotlib import colormaps as mpl_colormaps
        from PyQt6.QtGui import QLinearGradient
        key = 'viridis' if self._colormap == 'parula' else self._colormap
        try:
            cmap = mpl_colormaps[key]
        except KeyError:
            cmap = mpl_colormaps['gray']
        gradient = QLinearGradient(0, 0, 0, height)
        for step in range(11):
            t = step / 10.0
            r, g, b, _ = cmap(t)
            gradient.setColorAt(1.0 - t, QColor(int(r * 255), int(g * 255), int(b * 255)))
        return gradient
    def _image_point(self, event: QMouseEvent):
        if self._pixmap is None or self._scale <= 0:
            return None
        position = event.position()
        col = int((position.x() - self._origin.x()) / self._scale) + 1
        row = int((position.y() - self._origin.y()) / self._scale) + 1
        rows, cols = self._shape
        if not (1 <= row <= rows and 1 <= col <= cols):
            return None
        return row, col

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit()
        if self._pixmap is None or event.button() != Qt.MouseButton.LeftButton:
            return
        if self._pick_mode == 'measure':
            point = self._image_point(event)
            if point is None:
                return
            self._drag_start = point
            self._drag_current = point
            self._redraw()
            return
        position = event.position()
        if self._scale <= 0:
            return
        col = int((position.x() - self._origin.x()) / self._scale) + 1
        row = int((position.y() - self._origin.y()) / self._scale) + 1
        rows, cols = self._shape
        if not (1 <= row <= rows and 1 <= col <= cols):
            return
        if self._pick_mode == 'off':
            return
        if self._pick_mode == 'roi':
            self.roiCornerPicked.emit(row, col)
        elif self._pick_mode == 'linescan':
            self.roiCornerPicked.emit(row, col)
        elif self._pick_mode == 'measure':
            self.measurePicked.emit(row, col)
        else:
            self.pixelClicked.emit(row, col)
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_start is None:
            return
        point = self._image_point(event)
        if point is None:
            return
        self._drag_current = point
        self._redraw()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_start is None or event.button() != Qt.MouseButton.LeftButton:
            return
        end = self._drag_current or self._drag_start
        start = self._drag_start
        self._drag_start = None
        self._drag_current = None
        if start != end:
            self.measureCompleted.emit(start[0], start[1], end[0], end[1])
        self._redraw()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._redraw()

class PlotCanvas(FigureCanvasQTAgg):
    activated = pyqtSignal()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit()
        super().mousePressEvent(event)

    def __init__(self, parent=None, height: int = 240):
        self._figure = Figure(figsize=(5, 3), dpi=100, facecolor=plot_background())
        super().__init__(self._figure)
        self.setParent(parent)
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    @property
    def axes(self):
        if self._figure.axes:
            return self._figure.axes[0]
        return self._figure.add_subplot(111)
    def redraw(self, keep_background: bool = False) -> None:
        if not keep_background:
            self._figure.set_facecolor(plot_background())
        self._figure.tight_layout()
        self.draw_idle()

class MetricLabel(QLabel):
    def __init__(self, text: str = '', parent=None):
        super().__init__(text, parent)
        self.setObjectName('statusHint')
        self.setWordWrap(True)

def colormap_preview(name: str, width: int = 72, height: int = 14) -> QPixmap:
    pixmap = QPixmap(width, height)
    painter = QPainter(pixmap)
    lut = _colormap_lut(name)
    for x in range(width):
        index = int(round(x * 255 / max(1, width - 1)))
        r, g, b = (int(v) for v in lut[index])
        painter.setPen(QColor(r, g, b))
        painter.drawLine(x, 0, x, height)
    painter.end()
    return pixmap


def colormap_combo_entries(combo, options) -> None:
    combo.setIconSize(QSize(72, 14))
    for key, label in options:
        combo.addItem(QIcon(colormap_preview(key)), label, key)

